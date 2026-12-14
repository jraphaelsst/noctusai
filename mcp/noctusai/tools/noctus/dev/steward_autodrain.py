"""steward_autodrain: the lease-holding steward's watch drains the inbox itself; the manual drain is the fallback.

WHY (2026-12-12). The owner (2026-12-11): "n aguento mais cair nos frozen dessa fila" and "most of these questions the
queue stopped for could have being answered without me". The steward session missed 10 filed requests for hours: the
inbox drained only when a human-paced session remembered to read it. Since filing now runs every check enqueue can refuse
on (`task_branch.ENQUEUE_REFUSALS`, `release_steward.FILING_ITEMS` at `request`), a request filed `deliverable`
is enqueueable by construction, so nothing is left for memory.

One PASS (`AutoDrain.__call__`, run by the merge-queue watch as a detached `cli --steward-feed autodrain --feed-confirm`
child at most once a minute, see `steward_feed.real_autodrain_fn`):
  * only the session holding the LIVE steward lease drains (anyone else: `not_steward`, nothing touched);
  * candidates = requests still `queued_for_steward`, priority notes first (`MQ-Priority` / "priority"), then filing order;
    a request git already shows in origin/dev is left to auto-reconcile, an `uncertain`/`unresolvable` one to the steward;
  * at most `max_per_pass` enqueues (the queue's batch size, `merge_queue.DEFAULT_BATCH`), the rest wait for the next pass;
  * per request: re-read it (a re-filing since the pass began skips it - the next pass judges the new head), heartbeat the
    lease, then ONE `task_branch enqueue confirm` (or `train` then `enqueue` for a `branches=[...]` delivery) - the enqueue
    IS the judgement (it re-runs the whole contract at the request's filed head and pushes exactly that sha, never a moved
    one: item 1 refuses a branch that moved past its filed head);
  * `queued` -> the enqueue's own `enqueued` ack (task_branch._ack_enqueued), else ack it here (only when the queued
    sha is still the filed head); a delivery-class refusal -> ack
    `needs_resync` with the reason, which queues the requester's notice (release_notices) - and the pass STOPS there;
    an infrastructure refusal (`ENQUEUE_REFUSALS` exempt classes) stops the pass without an ack (the next pass retries);
  * one `auto_drain` row in release-steward.ndjson per pass that judged anything: judged / enqueued / refused (reason) /
    skipped, plus `filing_to_enqueue_s` per enqueued request (the latency this exists to drop).

Idempotent: an acked request leaves `queued_for_steward`; a crash between push and ack re-runs the enqueue next pass,
which pushes the same sha to the same queue ref (a no-op) and acks. Seams (never patched): store, enqueue_fn, train_fn,
heartbeat_fn, session_id, emit, clock. KB § PATTERNS/devops/release-steward.md § 7f.
"""
from __future__ import annotations

import re
import time
from typing import Any, Callable

DEFAULT_MAX_PER_PASS = 4   # = merge_queue.DEFAULT_BATCH (asserted by the test; not imported: merge_queue is heavy)
PRIORITY_RE = re.compile(r"MQ-Priority|\bpriority\b|\bprioridade\b", re.I)
#: enqueue outcomes that are the DELIVERY's to fix (the requester gets a needs_resync notice). Anything else that is not
#: queued/up_to_date/pending_ci is the steward's machine (no ack; the pass stops and the next one retries).
DELIVERY_REFUSALS = frozenset({"deliverable", "slice_unscored", "ac_test_trace", "push_rejected"})
TRAIN_REQUESTER_STATUSES = frozenset({"conflict", "refused"})


def _ts(value: Any) -> float | None:
    from datetime import datetime
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).timestamp()
    except (TypeError, ValueError):
        return None


def is_priority(request: dict[str, Any]) -> bool:
    return bool(PRIORITY_RE.search(str(request.get("notes") or "")))


def order_candidates(requests: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Priority notes first, then filing order (oldest first). Pure."""
    open_ = [r for r in requests if r.get("status") == "queued_for_steward"]
    return sorted(open_, key=lambda r: (not is_priority(r), str(r.get("requested_at") or "")))


def refusal_class(res: dict[str, Any]) -> str:
    status = str(res.get("status") or "unknown")
    return str(res.get("refused") or ("deliverable" if status == "needs_resync" else status))


def refusal_reason(res: dict[str, Any]) -> str:
    for k in ("message", "error"):
        if res.get(k):
            return str(res[k])[:400]
    return f"{refusal_class(res)}: {', '.join(map(str, res.get('failing') or [])) or res.get('status')}"


class AutoDrain:
    def __init__(self, store: Any, *, enqueue_fn: Callable[[str], dict[str, Any]],
                 train_fn: Callable[[str, list[str]], dict[str, Any]],
                 heartbeat_fn: Callable[[], dict[str, Any]] | None = None,
                 session_id: str | None = None,
                 emit: Callable[[str], None] = lambda line: print(line, flush=True),
                 clock: Callable[[], float] = time.time,
                 max_per_pass: int = DEFAULT_MAX_PER_PASS) -> None:
        self.store, self.enqueue_fn, self.train_fn = store, enqueue_fn, train_fn
        self.heartbeat_fn = heartbeat_fn or (lambda: store.heartbeat(session_id))
        self.session_id, self.emit, self.clock, self.max_per_pass = session_id, emit, clock, max_per_pass

    def _is_steward(self) -> bool:
        lease, state = self.store.holder()
        return bool(self.session_id and lease and state == "live" and lease.get("session_id") == self.session_id)

    def plan(self) -> dict[str, Any]:
        """Read-only: what a pass would judge, in order (no enqueue, no ack, no audit row)."""
        order = [r["slug"] for r in order_candidates(list(self.store.requests().values()))]
        return {"ok": True, "status": "planned", "is_steward": self._is_steward(),
                "would_judge": order[:self.max_per_pass], "next_pass": order[self.max_per_pass:],
                "next": "the lease holder's watch runs it; by hand: --steward-feed autodrain --feed-confirm"}

    def __call__(self) -> dict[str, Any]:
        if not self._is_steward():
            return {"ok": True, "status": "not_steward", "judged": 0}
        cands = order_candidates(list(self.store.requests().values()))
        out: dict[str, Any] = {"ok": True, "status": "drained", "judged": 0, "enqueued": [], "refused": [],
                               "skipped": [], "filing_to_enqueue_s": {}}
        for r in cands:
            if len(out["enqueued"]) >= self.max_per_pass:
                out["skipped"].extend({"slug": x["slug"], "why": "batch limit"} for x in cands[cands.index(r):])
                break
            stop = self._one(r, out)
            if stop:
                out["status"] = "stopped"
                break
        if out["judged"] or out["refused"]:
            self.store.audit("auto_drain", session_id=self.session_id, judged=out["judged"],
                             enqueued=[e["slug"] for e in out["enqueued"]], refused=out["refused"],
                             skipped=out["skipped"], filing_to_enqueue_s=out["filing_to_enqueue_s"],
                             max_filing_to_enqueue_s=max(out["filing_to_enqueue_s"].values(), default=None),
                             status=out["status"])
        self.emit(f"AUTO-DRAIN judged={out['judged']} enqueued={len(out['enqueued'])} refused={len(out['refused'])} "
                  f"skipped={len(out['skipped'])} {out['status']}")
        return out

    def _one(self, r: dict[str, Any], out: dict[str, Any]) -> bool:
        """Judge + enqueue one request. True = stop the pass."""
        slug = r["slug"]
        cur = self.store.requests().get(slug) or {}
        if cur.get("status") != "queued_for_steward" or cur.get("head_sha") != r.get("head_sha"):
            out["skipped"].append({"slug": slug, "why": "re-filed or acked since the pass began"})
            return False
        try:
            c = self.store._classify(cur)
        except Exception as exc:  # noqa: BLE001 - unknown is never "go"
            c = {"state": "unresolvable", "reason": f"{type(exc).__name__}: {exc}"}
        if c.get("state") == "landed":
            out["skipped"].append({"slug": slug, "why": "already in origin/dev (auto-reconcile acks it)"})
            return False
        if c.get("state") in ("uncertain", "unresolvable"):
            out["skipped"].append({"slug": slug, "why": f"{c['state']}: the steward decides"})
            self.emit(f"AUTO-DRAIN-SKIP {slug} {c['state']} (left for the steward)")
            return False
        if not cur.get("head_sha"):
            return self._refuse(slug, "no_head", "the request names no head_sha: re-request with head_sha=<sha>", out,
                                notify=True)
        out["judged"] += 1
        try:
            hb = self.heartbeat_fn()
            if not hb.get("ok", True):
                self.emit(f"AUTO-DRAIN-HEARTBEAT-FAILED {slug}: {str(hb.get('error') or hb)[:160]}")
                return True   # the lease is not ours any more: never enqueue on a lapsed lease
        except Exception as exc:  # noqa: BLE001
            self.emit(f"AUTO-DRAIN-HEARTBEAT-FAILED {slug}: {type(exc).__name__}: {str(exc)[:160]}")
            return True
        target = slug
        branches = cur.get("branches") or []
        if len(branches) > 1:
            target = f"train-{slug}"
            riders = [b.removeprefix("feat/") for b in branches]
            try:
                tr = self.train_fn(target, riders)
            except Exception as exc:  # noqa: BLE001
                tr = {"status": "error", "error": f"{type(exc).__name__}: {exc}"}
            if tr.get("status") != "merged":
                why = str(tr.get("error") or tr.get("message") or tr.get("refused") or tr.get("status"))[:400]
                return self._refuse(slug, f"train_{tr.get('status')}", why, out,
                                    notify=tr.get("status") in TRAIN_REQUESTER_STATUSES)
        try:
            res = self.enqueue_fn(target)
        except Exception as exc:  # noqa: BLE001
            res = {"status": "error", "error": f"{type(exc).__name__}: {exc}"}
        status = str(res.get("status") or "unknown")
        if status in ("queued", "planned"):
            return self._enqueued(slug, cur, res, out)
        if status == "up_to_date":
            out["skipped"].append({"slug": slug, "why": "up_to_date: nothing origin/dev lacks (auto-reconcile acks it)"})
            return False
        if status == "pending_ci":
            out["skipped"].append({"slug": slug, "why": "pending_ci: its GitHub run is still going"})
            return False
        cls = refusal_class(res)
        return self._refuse(slug, cls, refusal_reason(res), out, notify=cls in DELIVERY_REFUSALS)

    def _enqueued(self, slug: str, cur: dict[str, Any], res: dict[str, Any], out: dict[str, Any]) -> bool:
        sha = str(res.get("enqueued_sha") or "")
        acked_by_enqueue = (res.get("request_ack") or {}).get("status") == "acked_enqueued"
        now_req = self.store.requests().get(slug) or {}
        one_branch = len(cur.get("branches") or []) <= 1   # a train queues the train's sha, never the filed head
        if (not acked_by_enqueue and one_branch and sha and now_req.get("head_sha")
                and not sha.startswith(str(now_req["head_sha"]))):
            # re-filed while the enqueue ran: the queued sha is not the filed head any more - never ack a moved head
            self.emit(f"AUTO-DRAIN-HEAD-MOVED {slug} queued {sha[:9]}, filed now {now_req['head_sha'][:9]} (steward decides)")
            out["skipped"].append({"slug": slug, "why": "head moved while enqueueing"})
            return True
        # the enqueue acks its own request (task_branch._ack_enqueued, 2026-12-12); ack here only when it reported none
        ack = {"ok": True} if acked_by_enqueue else self.store.ack(
            self.session_id, slug, "enqueued", note=f"auto-drain: {res.get('queue_ref') or ''} {sha[:9]}".strip())
        if not ack.get("ok"):
            self.emit(f"AUTO-DRAIN-ACK-FAILED {slug}: {str(ack.get('error'))[:160]}")
            return True
        filed = _ts(cur.get("rerequested_at") or cur.get("requested_at"))
        lat = round(self.clock() - filed, 1) if filed is not None else None
        out["enqueued"].append({"slug": slug, "sha": sha, "queue_ref": res.get("queue_ref")})
        if lat is not None:
            out["filing_to_enqueue_s"][slug] = lat
        self.emit(f"AUTO-DRAIN-ENQ {slug} -> queued {sha[:9]}" + (f" filed->enqueued {int(lat)}s" if lat is not None else ""))
        return False

    def _refuse(self, slug: str, cls: str, why: str, out: dict[str, Any], *, notify: bool) -> bool:
        out["refused"].append({"slug": slug, "class": cls, "reason": why[:300], "notified": notify})
        if notify:
            ack = self.store.ack(self.session_id, slug, "needs_resync", note=f"auto-drain refused ({cls}): {why}"[:900])
            if not ack.get("ok"):
                self.emit(f"AUTO-DRAIN-ACK-FAILED {slug}: {str(ack.get('error'))[:160]}")
        self.emit(f"AUTO-DRAIN-REFUSED {slug} {cls}: {why[:200]}" + (" (requester notified)" if notify else " (steward)"))
        return True


def real_autodrain(cwd: str, *, session_id: str | None = None) -> AutoDrain:
    """Production wiring: the real store and the CLI enqueue/train (subprocess, argv lists only)."""
    import os

    from tools.noctus.dev import steward_feed as sf
    from tools.noctus.dev.release_steward import SESSION_ENV, StewardStore
    store = StewardStore()
    sid = session_id or os.environ.get(SESSION_ENV)
    return AutoDrain(store, enqueue_fn=sf.real_enqueue_filed(cwd), train_fn=sf.real_train(cwd),
                     heartbeat_fn=lambda: store.heartbeat(sid), session_id=sid)
