"""release_notices: the requester is told, without anyone remembering to tell it, when its delivery LANDS on dev, is
DEPLOYED to prod, or FAILS.

WHY (2026-12-09). Session 865d53be had 24 requests, every one `landed` by `auto-reconcile`, none ever `deployed`,
several already live in prod, and nobody had told it. The rule ("message each requester at once, never batch") lived
only as instructions to follow, and the steward's own tools produced the outcomes silently. KB § PATTERNS/devops/
release-steward.md § 7c.

THE TRIAD (construction + backstop + telemetry, one change):
  CONSTRUCTION  every outcome the steward's tools produce (`ack`, `auto_reconcile`, `reconcile`, and `deploy_image`
                through `record_deploy_outcomes`) goes through ONE function that writes the outcome AND a notice row
                (`NoticeQueue.add`). There is no outcome without a notice.
  DELIVERY      this harness gives Python no way to message another session (SendMessage is a model tool, the
                sessions share no socket), so delivery is two PULLS the hooks run: the steward may not end a turn
                while an unsent notice exists (`claude-guard-steward-notices.py`, Stop), and the requester is told
                its own new outcomes on its next prompt or session start (same script). Either clears the notice.
  BACKSTOP      `deploy_audit`: a request `landed` with products for over N hours whose product's prod image already
                contains it but has no `deployed` row. Run by `release_steward action=notices op=audit`.
  TELEMETRY     `latency_report`: outcome -> sent/seen seconds per outcome, plus the notices still open.

Stdlib-only on purpose: the hook loads this file by path. Every function that needs git takes it as an argument.
"""
from __future__ import annotations

import contextlib
import fcntl
import json
import os
import subprocess
import time
from collections.abc import Callable, Iterator
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

NOTICES_NAME = "release-notices.ndjson"
#: outcomes that tell the requester something; `enqueued` is plumbing and says nothing it can act on
NOTIFY_OUTCOMES = ("landed", "deployed", "deploy_failed", "ejected", "needs_resync", "withdrawn")
#: a notice nobody sent and nobody saw stops blocking the steward after this long (a dead requester must not hold the
#: steward hostage); it stays in the telemetry as `expired_never_told`
EXPIRE_AFTER_S = 48 * 3600
#: the Stop hook blocks at most this many times per notice before letting the steward go (never an infinite loop)
MAX_NAGS = 5
#: the backstop's default grace between `landed` and "a deployed row is overdue"
AUDIT_AFTER_H = 6.0
#: N6: once the log passes this many bytes, notices that are sent / seen / expired AND older than ARCHIVE_AFTER_S move to
#: `release-notices.archive.ndjson` (append-only, kept for the telemetry) so the hot file the hooks read stays small
COMPACT_ABOVE_BYTES = 256 * 1024
ARCHIVE_AFTER_S = 14 * 24 * 3600
#: the REQUESTER's own hook shows an outcome until that session sees it, for this long - whether or not the steward
#: marked it `sent`. `sent` is the steward's attestation that it TRIED (a SendMessage to a dead session reaches nobody),
#: so it only clears the steward's Stop obligation, never the requester's view (2026-12-09: the steward marked a 201-line
#: first-deploy backlog sent with slug='*', which under the old rule hid every outcome from requesters that come back).
REQUESTER_KEEP_S = ARCHIVE_AFTER_S
#: an outcome for a request filed longer ago than this is BACKLOG: queued for the requester's hook only, never a Stop
#: obligation of the steward (a first deploy of a long-unshipped image records dozens of old requests at once, most
#: of them from sessions that are gone; a per-line send of those is noise, not a notice)
BACKLOG_AFTER_S = EXPIRE_AFTER_S


def _iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).isoformat(timespec="seconds")


def _parse(ts: str | None) -> float | None:
    try:
        return datetime.fromisoformat(str(ts)).timestamp()
    except (TypeError, ValueError):
        return None


def _requester(value: Any) -> dict[str, Any]:
    """A requester is a dict; a malformed row (a bare string, a list) is coerced, never allowed to crash the hook."""
    if isinstance(value, dict):
        return value
    return {"session_id": value} if isinstance(value, str) and value else {}


def notice_text(outcome: str, slug: str, *, dev_sha: str | None = None, head_sha: str | None = None,
                prod_sha: str | None = None, note: str | None = None, final_at_landed: bool = False) -> str:
    """The exact one-line message the steward sends (and the requester's hook prints)."""
    if outcome == "landed":
        tail = " (no products declared on the request, so no prod deploy is tracked: tell the steward if it ships)" if final_at_landed else ""
        return " ".join(f"LANDED {slug} {(dev_sha or '')[:12]}{tail}".split())
    if outcome == "deployed":
        return f"DEPLOYED {slug} ({(head_sha or '')[:7]}) on prod {(prod_sha or '')[:12]}"
    if outcome == "deploy_failed":
        return f"FAILED {slug}: {(note or 'the prod deploy did not land').strip()}"[:300]
    return f"{outcome.upper()} {slug}: {(note or '').strip()}"[:300].rstrip(": ")


class NoticeQueue:
    """The append-only notice log under the steward root: `notice` / `sent` / `seen` / `nag` events, folded on read."""

    def __init__(self, root: Path, clock: Callable[[], float] = time.time, compact_above: int = COMPACT_ABOVE_BYTES) -> None:
        self.root = Path(root)
        self.clock = clock
        self.compact_above = compact_above

    @property
    def path(self) -> Path:
        return self.root / NOTICES_NAME

    @contextlib.contextmanager
    def _locked(self) -> Iterator[None]:
        self.root.mkdir(parents=True, exist_ok=True)
        with open(self.root / "release-notices.lock", "a+") as fh:
            fcntl.flock(fh, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(fh, fcntl.LOCK_UN)

    @property
    def archive_path(self) -> Path:
        return self.root / "release-notices.archive.ndjson"

    def _events(self, path: Path | None = None) -> list[dict[str, Any]]:
        try:
            text = (path or self.path).read_text(encoding="utf-8")
        except FileNotFoundError:
            return []
        rows: list[dict[str, Any]] = []
        for line in text.splitlines():
            with contextlib.suppress(ValueError):
                row = json.loads(line)
                if isinstance(row, dict):
                    rows.append(row)
        return rows

    def _append(self, row: dict[str, Any]) -> None:
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")

    def add(self, notice_id: str, slug: str, outcome: str, text: str, requester: dict[str, Any] | None,
            *, steward_owes: bool = True) -> bool:
        """Queue one notice; False when this id is already queued (idempotent: a re-judged row never notifies twice).
        `steward_owes=False` = backlog: the requester's hook still shows it, the steward's Stop hook never blocks on it."""
        with self._locked():
            if any(e.get("event") == "notice" and e.get("id") == notice_id for e in self._events()):
                return False
            self._append({"ts": _iso(self.clock()), "event": "notice", "id": notice_id, "slug": slug,
                          "outcome": outcome, "text": text, "requester": _requester(requester),
                          "steward_owes": bool(steward_owes)})
            try:
                if self.path.stat().st_size > self.compact_above:
                    self._compact_locked()
            except OSError:
                pass
        return True

    def _compact_locked(self) -> int:
        """Move every finished notice (told or expired) older than ARCHIVE_AFTER_S, with all its events, to the archive file.
        Caller holds the lock. Returns how many notices moved."""
        now = self.clock()
        done = set()
        for nid, n in self.state().items():
            created = _parse(n["created_at"])
            if created is None or now - created < ARCHIVE_AFTER_S:
                continue
            if n["sent_at"] or n["seen_at"] or now - created > EXPIRE_AFTER_S:
                done.add(nid)
        if not done:
            return 0
        keep, move = [], []
        for e in self._events():
            (move if e.get("id") in done else keep).append(json.dumps(e, ensure_ascii=False, default=str))
        with open(self.archive_path, "a", encoding="utf-8") as fh:
            fh.write("\n".join(move) + "\n")
        tmp = self.path.with_suffix(".ndjson.tmp")
        tmp.write_text(("\n".join(keep) + "\n") if keep else "", encoding="utf-8")
        tmp.replace(self.path)
        return len(done)

    def state(self, include_archive: bool = False) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for e in (self._events(self.archive_path) if include_archive else []) + self._events():
            nid = e.get("id")
            if not nid:
                continue
            kind = e.get("event")
            if kind == "notice":
                out[nid] = {"id": nid, "slug": e.get("slug"), "outcome": e.get("outcome"), "text": e.get("text"),
                            "requester": _requester(e.get("requester")), "created_at": e.get("ts"),
                            "sent_at": None, "seen_at": None, "sent_by": None, "nags": 0,
                            "steward_owes": e.get("steward_owes", True) is not False}
            elif nid in out and kind == "sent":
                out[nid].update(sent_at=e.get("ts"), sent_by=e.get("by"))
            elif nid in out and kind == "seen":
                out[nid]["seen_at"] = e.get("ts")
            elif nid in out and kind == "nag":
                out[nid]["nags"] += 1
        return out

    def _open(self, now: float) -> list[dict[str, Any]]:
        """What the steward still owes: notices it has not sent, the requester has not seen, not backlog, inside EXPIRE_AFTER_S."""
        rows = []
        for n in self.state().values():
            if n["sent_at"] or n["seen_at"] or not n["steward_owes"]:
                continue
            created = _parse(n["created_at"])
            if created is not None and now - created > EXPIRE_AFTER_S:
                continue
            rows.append(n)
        return sorted(rows, key=lambda n: n["created_at"] or "")

    def unsent(self) -> list[dict[str, Any]]:
        """What the steward still owes (the Stop hook's list)."""
        return self._open(self.clock())

    def for_requester(self, session_id: str | None) -> list[dict[str, Any]]:
        """What this session has not SEEN yet, inside REQUESTER_KEEP_S (the requester hook's list). A notice the steward
        marked `sent` still shows: `sent` attests an attempt, and a session that was closed received nothing. A live
        requester may read the line twice (the steward's message, then its hook): a repeat beats a silent loss."""
        if not session_id:
            return []
        now = self.clock()
        rows = []
        for n in self.state().values():
            if n["seen_at"] or n["requester"].get("session_id") != session_id:
                continue
            created = _parse(n["created_at"])
            if created is not None and now - created > REQUESTER_KEEP_S:
                continue
            rows.append(n)
        return sorted(rows, key=lambda n: n["created_at"] or "")

    def mark(self, kind: str, ids: list[str], by: str | None = None) -> list[str]:
        if kind not in ("sent", "seen"):
            raise ValueError(kind)
        done: list[str] = []
        with self._locked():
            known = self.state()
            for nid in ids:
                n = known.get(nid)
                if n is None or n[f"{kind}_at"]:
                    continue
                self._append({"ts": _iso(self.clock()), "event": kind, "id": nid, "by": by})
                done.append(nid)
        return done

    def nag(self, ids: list[str]) -> int:
        """Count one Stop-hook block against each id; returns the highest count reached."""
        top = 0
        with self._locked():
            known = self.state()
            for nid in ids:
                if nid in known:
                    self._append({"ts": _iso(self.clock()), "event": "nag", "id": nid})
                    top = max(top, known[nid]["nags"] + 1)
        return top

    def latency_report(self) -> dict[str, Any]:
        """Telemetry: seconds from the outcome to `sent` / `seen`, per outcome; plus what is still open or expired."""
        now = self.clock()
        per: dict[str, list[float]] = {}
        open_n = expired = 0
        for n in self.state(include_archive=True).values():  # the archive is kept FOR this telemetry
            created = _parse(n["created_at"])
            told = _parse(n["sent_at"]) or _parse(n["seen_at"])
            if created is not None and told is not None:
                per.setdefault(str(n["outcome"]), []).append(max(0.0, told - created))
            elif created is not None and now - created > (EXPIRE_AFTER_S if n["steward_owes"] else REQUESTER_KEEP_S):
                expired += 1
            else:
                open_n += 1
        by_outcome = {}
        for k, vals in per.items():
            vals.sort()
            by_outcome[k] = {"n": len(vals), "median_s": round(vals[len(vals) // 2], 1), "max_s": round(vals[-1], 1)}
        return {"by_outcome": by_outcome, "open": open_n, "expired_never_told": expired}


# -- construction: one function writes the outcome AND the notice -----------------------------------------------

def record_outcome(store: Any, slug: str, outcome: str, *, dev_sha: str | None = None, note: str | None = None,
                   acked_by: str | None = None, prod_sha: str | None = None,
                   only_if: Callable[[dict[str, Any]], bool] | None = None) -> dict[str, Any] | None:
    """Append the `ack` event (latest wins) and queue the notice for the requester. The ONLY place either happens, so
    an outcome without a notice cannot be written. Caller holds no lock (flock does not nest); `only_if` is judged on
    the current row INSIDE the lock. Returns the folded request, or None (no such request / `only_if` said no)."""
    with store._locked("ship-requests"):
        cur = store.requests().get(slug)
        if cur is None or (only_if is not None and not only_if(cur)):
            return None
        store._append_event({"ts": _iso(store.clock()), "event": "ack", "slug": slug, "outcome": outcome,
                             "dev_sha": dev_sha, "note": note, "acked_by": acked_by})
        after = store.requests()[slug]
    if outcome in NOTIFY_OUTCOMES:
        text = notice_text(outcome, slug, dev_sha=dev_sha or after.get("dev_sha"), head_sha=after.get("head_sha"),
                           prod_sha=prod_sha, note=note, final_at_landed=not after.get("products"))
        suffix = f":{(prod_sha or '')[:7]}" if outcome in ("deployed", "deploy_failed") else ""
        q = NoticeQueue(store.root, store.clock)
        nid = f"{slug}:r{after.get('revision', 1)}:{outcome}{suffix}"
        requester = _requester(after.get("requester"))
        filed = _parse(after.get("rerequested_at") or after.get("requested_at"))
        backlog = filed is not None and store.clock() - filed > BACKLOG_AFTER_S
        if q.add(nid, slug, outcome, text, requester, steward_owes=not backlog) and acked_by and requester.get("session_id") == acked_by:
            q.mark("seen", [nid], by=acked_by)  # the session that did it needs no telling (and must not hold the steward's Stop)
    return after


# NOC-REMEDIATE[notice-products-derive]: `products` on a request is the requester's own declaration, so a request that declared
# none is final at `landed`; derive it from the deliverable's CI scope (products / seed_fleet_wide) at request time. Destination:
# tooling-engineer slice "steward-products-from-scope" — 2026-12-09
# NOC-REMEDIATE[notice-sent-observed]: `op=sent` is attested by the steward, not observed; a PostToolUse hook on SendMessage could
# mark it from the message itself once a SendMessage recipient maps to a requester session_id. Destination: tooling-engineer slice
# "steward-sent-observed-hook" — 2026-12-09
def record_deploy_outcomes(store: Any, product: str, outcome: str, prod_sha: str | None, *,
                           contains: Callable[[dict[str, Any], str], bool | None], reason: str | None = None,
                           acked_by: str = "deploy_image", restored_sha: str | None = None) -> dict[str, Any]:
    """After a deploy attempt of `product` at `prod_sha`: every `landed` (or earlier `deploy_failed`) request listing
    that product whose delivery is inside `prod_sha` gets the outcome. `deployed` once EVERY product of the request
    has landed in prod (a partial deploy records the product and waits); `deploy_failed` at once. A request with no
    products is final at `landed` and never gets here. `contains(request, sha)` -> True/False/None (None = could not
    tell: reported, never guessed).

    ROLLBACK (`deploy_failed`): `prod_sha` is the FAILED revision and `restored_sha` the revision prod is back on. A
    request inside the failed revision is told FAILED only when the restored image does NOT already hold it; one the
    restored image holds is live from an earlier deploy and is recorded `deployed` at the restored sha (never FAILED:
    the 24-row backlog of 2026-12-09 would all have been told their working delivery failed). No `restored_sha` =
    cannot tell = reported under `unverified`. The caller passes `restored_sha` ONLY for a verified `rolled_back`: on
    `rollback_failed` prod is NOT known to be back on the old image, so nothing is recorded `deployed` (unverified)."""
    if outcome not in ("deployed", "deploy_failed"):
        return {"recorded": [], "partial": [], "unverified": [], "skipped": f"outcome {outcome!r} records nothing"}
    if not prod_sha:
        return {"recorded": [], "partial": [], "unverified": [],
                "error": "no prod revision on the deploy result: requests were NOT marked (name them by hand with "
                         "release_steward action=ack outcome=deployed prod_sha=<sha>)"}
    recorded: list[str] = []
    partial: list[str] = []
    unverified: list[dict[str, Any]] = []
    open_states = ("landed", "deploy_failed")
    for r in sorted(store.requests().values(), key=lambda x: x["requested_at"]):
        if r["status"] not in open_states or product not in (r.get("products") or []):
            continue
        try:
            inside, why = contains(r, prod_sha), "git could not tell"
            eff_outcome, eff_sha = outcome, prod_sha
            if inside and outcome == "deploy_failed":
                if not restored_sha:
                    inside, why = None, "the rollback result carries no restored revision to compare against"
                else:
                    live = contains(r, restored_sha)
                    if live is None:
                        inside, why = None, "git could not tell whether the restored image already holds it"
                    elif live:
                        eff_outcome, eff_sha = "deployed", restored_sha
        except Exception as exc:  # noqa: BLE001 - one unjudgeable request must not hide the others
            inside, why = None, f"{type(exc).__name__}: {exc}"[:120]
        if inside is None:
            unverified.append({"slug": r["slug"], "why": why})
            continue
        if not inside:
            continue
        rev = r.get("revision")  # N5: only the row that was JUDGED may be marked (a re-request in between is a new row)
        same_row = lambda cur, rev=rev: cur.get("revision") == rev and cur["status"] in open_states  # noqa: E731
        if eff_outcome == "deploy_failed":
            if record_outcome(store, r["slug"], "deploy_failed", note=f"{product}: {reason or 'rolled back'}",
                              acked_by=acked_by, prod_sha=prod_sha, only_if=same_row) is not None:
                recorded.append(r["slug"])
            continue
        with store._locked("ship-requests"):
            cur = store.requests().get(r["slug"])
            if cur is None or not same_row(cur):
                continue
            store._append_event({"ts": _iso(store.clock()), "event": "deploy_part", "slug": r["slug"],
                                 "product": product, "prod_sha": eff_sha, "acked_by": acked_by})
            parts = set(store.requests()[r["slug"]].get("deployed_products") or [])
        if set(r.get("products") or []) <= parts:
            if record_outcome(store, r["slug"], "deployed", note=f"prod {eff_sha[:12]}", acked_by=acked_by,
                              prod_sha=eff_sha, only_if=same_row) is not None:
                recorded.append(r["slug"])
        else:
            partial.append(r["slug"])
    return {"recorded": recorded, "partial": partial, "unverified": unverified}


# -- backstop ---------------------------------------------------------------------------------------------------

def deploy_audit(store: Any, *, prod_revision: Callable[[str], str | None],
                 contains: Callable[[dict[str, Any], str], bool | None], after_h: float = AUDIT_AFTER_H) -> dict[str, Any]:
    """Requests `landed` with products for over `after_h` hours whose product's prod image already holds them but
    that carry no `deployed` row: the deploy path did not record it (an older image, a deploy outside the tool, a
    tool bug). Each row names what to do. `unmeasured` = a product whose prod revision or containment was unreadable."""
    now = store.clock()
    overdue: list[dict[str, Any]] = []
    unmeasured: list[dict[str, Any]] = []
    for r in store.requests().values():
        prods = r.get("products") or []
        if r["status"] != "landed" or not prods:
            continue
        landed_at = _parse(r.get("acked_at"))
        if landed_at is None or now - landed_at < after_h * 3600:
            continue
        held: list[bool] = []
        for p in prods:
            rev = prod_revision(p)
            if not rev:
                unmeasured.append({"slug": r["slug"], "product": p, "why": "no prod revision on record"})
                break
            inside = contains(r, rev)
            if inside is None:
                unmeasured.append({"slug": r["slug"], "product": p, "why": "containment unjudgeable"})
                break
            held.append(bool(inside))
        else:
            if held and all(held):
                overdue.append({"slug": r["slug"], "products": prods, "landed_at": r.get("acked_at"),
                                "hours": round((now - landed_at) / 3600, 1),
                                "fix": f"release_steward action=ack slug={r['slug']} outcome=deployed prod_sha={rev} "
                                       "(after noctus.dev.deploy_verify), then the notice queue tells the requester"})
    return {"overdue": overdue, "unmeasured": unmeasured, "after_h": after_h, "ok": not overdue}


def prod_revision_from_ledger(rows_text: str) -> Callable[[str], str | None]:
    """Latest `deployed`/`up_to_date` revision per product from the deploys ledger text."""
    latest: dict[str, str] = {}
    for line in rows_text.splitlines():
        with contextlib.suppress(ValueError):
            row = json.loads(line)
            if isinstance(row, dict) and row.get("outcome") in ("deployed", "up_to_date") and row.get("revision"):
                latest[str(row.get("product"))] = str(row["revision"]).replace("_", "")
    return latest.get


def git_contains(cwd: str | Path | None = None, *, landed_check: Callable[[str, str | None], dict[str, Any]] | None = None,
                 ) -> Callable[[dict[str, Any], str], bool | None]:
    """Real seam for `contains(request, sha)`: is the delivery inside `sha`? Ancestry of its landed dev sha first,
    then the steward's own landed detector (content judged: the queue may rebase). A sha this clone lacks is fetched
    once; anything unresolved stays None."""
    def git(*a: str, timeout: int = 20) -> subprocess.CompletedProcess:
        return subprocess.run(["git", *a], cwd=str(cwd) if cwd else None, capture_output=True, text=True, timeout=timeout)

    def have(sha: str) -> bool:
        return git("cat-file", "-e", f"{sha}^{{commit}}").returncode == 0

    def check(request: dict[str, Any], sha: str) -> bool | None:
        try:
            if not have(sha) and (git("fetch", "--quiet", "origin", sha, timeout=60).returncode != 0 or not have(sha)):
                return None
            dev = request.get("dev_sha")
            if dev and have(dev) and git("merge-base", "--is-ancestor", dev, sha).returncode == 0:
                return True
            if landed_check is None:
                return False if dev else None
            names = request.get("branches") or [request.get("branch") or f"feat/{request['slug']}"]
            states = [landed_check(b, request.get("head_sha") if len(names) == 1 else None).get("state") for b in names]
            if all(s == "landed" for s in states):
                return True
            return False if all(s in ("pending", "landed") for s in states) else None
        except (OSError, subprocess.SubprocessError):
            return None
    return check


# -- stale filing: a request the steward has not enqueued is visible to nobody's memory, only to this ----------------
# WHY (2026-12-12). The steward read a filtered `inbox` and left 18 `queued_for_steward` requests from 4 sessions
# un-enqueued for hours: no refusal, no notice. "Read the full list" is memory again, so the rule is built in here:
#   * `stale_unenqueued` is a top-level key of `inbox` AND `status` (no filter or view can drop it);
#   * the steward's Stop hook refuses to end its turn while it is non-empty (`claude-guard-steward-notices.py`);
#   * each newly stale request queues a notice to its REQUESTER (its own hook shows it) and one telemetry event.
STALE_FILING_ENV = "NOCTUS_STEWARD_STALE_FILING_MIN"
STALE_FILING_DEFAULT_MIN = 60.0


def stale_filing_after_s(env: dict[str, str] | None = None) -> float:
    """Minutes a request may sit `queued_for_steward` before it is STALE (env NOCTUS_STEWARD_STALE_FILING_MIN, default 60).
    An unparseable or non-positive value falls back to the default (the threshold is never switched off by a typo)."""
    raw = (os.environ if env is None else env).get(STALE_FILING_ENV)
    try:
        minutes = float(raw) if raw else STALE_FILING_DEFAULT_MIN
    except ValueError:
        minutes = STALE_FILING_DEFAULT_MIN
    return (minutes if minutes > 0 else STALE_FILING_DEFAULT_MIN) * 60.0


def stale_fix(r: dict[str, Any]) -> list[str]:
    """The calls that clear one stale row: enqueue it (the enqueue acks the request itself), or answer it."""
    slug = r["slug"]
    branches = r.get("branches") or []
    if len(branches) > 1:
        names = ",".join(b.removeprefix("feat/") for b in branches)
        enqueue = (f"task_branch action=train slug=train-{slug} slugs=[{names}] confirm=True, then "
                   f"task_branch action=enqueue slug=train-{slug} confirm=True")
    else:
        enqueue = f"task_branch action=enqueue slug={slug} confirm=True"
    return [enqueue,
            f"release_steward action=ask slug={slug} question=<what it waits on> (restarts the clock)",
            f"release_steward action=decision slug={slug} notes=<the call and its reason> (final for this revision)"]


def stale_unenqueued(requests: dict[str, dict[str, Any]], events: list[dict[str, Any]], now: float,
                     after_s: float) -> list[dict[str, Any]]:
    """Every request still `queued_for_steward` (never enqueued, acked, withdrawn, landed, ejected or needs_resync) whose
    wait exceeds `after_s`. The wait starts when it first entered the queue (`queued_since`; a re-filing does not reset
    it) and restarts at the latest `ask` / `position` on the slug; a `decision` after it entered the queue clears it
    for that revision (the steward made the call). Oldest first. An unparseable timestamp is listed (age None), never
    dropped."""
    last_talk: dict[str, str] = {}
    decided: dict[str, str] = {}
    for e in events:
        slug, ts = e.get("slug"), str(e.get("ts") or "")
        if not slug:
            continue
        if e.get("event") in ("needs_info", "position"):
            last_talk[slug] = max(last_talk.get(slug, ""), ts)
        elif e.get("event") == "decision":
            decided[slug] = max(decided.get(slug, ""), ts)
    rows: list[dict[str, Any]] = []
    for r in requests.values():
        if r.get("status") != "queued_for_steward":
            continue
        slug = r["slug"]
        since_ts = str(r.get("queued_since") or r.get("requested_at") or "")
        if slug in decided and decided[slug] >= since_ts:
            continue
        clock_ts = max(since_ts, last_talk.get(slug, ""))
        start = _parse(clock_ts)
        age = None if start is None else now - start
        if age is not None and age < after_s:
            continue
        req = _requester(r.get("requester"))
        rows.append({"slug": slug, "branch": r.get("branch"), "head_sha": r.get("head_sha"), "revision": r.get("revision"),
                     "requester": {"session_id": req.get("session_id"), "name": req.get("name")},
                     "queued_since": since_ts, "age_min": None if age is None else round(age / 60, 1),
                     "fix": stale_fix(r)})
    return sorted(rows, key=lambda x: x["queued_since"])


def flag_stale(store: Any, *, steward_session: str | None = None, after_s: float | None = None,
               telemetry: Callable[[dict[str, Any]], None] | None = None) -> list[dict[str, Any]]:
    """`stale_unenqueued` over the store's outbox, plus the requester leg: each row's FIRST detection queues one notice
    to its requester (`<slug>:r<rev>:stale`, backlog-style: the requester's hook shows it, the steward is not asked to
    send it - the Stop hook already holds the steward on the row itself) and fires `telemetry(row)` once. A requester
    that IS the steward gets no notice. Returns the rows, each with `newly_stale`."""
    threshold = after_s if after_s is not None else stale_filing_after_s()
    rows = stale_unenqueued(store.requests(), store._events(), store.clock(), threshold)
    q = NoticeQueue(store.root, store.clock)
    for row in rows:
        sid = row["requester"].get("session_id")
        nid = f"{row['slug']}:r{row['revision'] or 1}:stale"
        text = (f"STALE {row['slug']}: filed {row['age_min']} min ago and not enqueued yet; the steward's Stop hook holds "
                "it until it is enqueued or answered (nothing to do on your side unless the steward asks)")
        row["newly_stale"] = False
        if sid and sid == steward_session:
            continue
        if q.add(nid, row["slug"], "stale", text, row["requester"], steward_owes=False):
            row["newly_stale"] = True
            if telemetry is not None:
                with contextlib.suppress(Exception):
                    telemetry(row)
    return rows


def stale_block_reason(rows: list[dict[str, Any]], after_s: float) -> str:
    lines = [f"- {r['slug']} (from {r['requester'].get('name') or r['requester'].get('session_id') or '?'}, waiting "
             f"{r['age_min']} min): {r['fix'][0]}  |  or {r['fix'][1]}  |  or {r['fix'][2]}" for r in rows]
    return (f"[noc-guard:steward-notices] You are the release steward and {len(rows)} filed request(s) have waited over "
            f"{round(after_s / 60)} min without being enqueued (stale_unenqueued in inbox/status). A filing is never left "
            "to memory: per slug, run ONE of the calls below. The hook re-checks on every stop.\n" + "\n".join(lines))


__all__ = ["NOTICES_NAME", "REQUESTER_KEEP_S", "BACKLOG_AFTER_S", "NOTIFY_OUTCOMES", "NoticeQueue", "notice_text", "record_outcome",
           "record_deploy_outcomes", "deploy_audit", "prod_revision_from_ledger", "git_contains",
           "STALE_FILING_ENV", "stale_filing_after_s", "stale_unenqueued", "flag_stale", "stale_block_reason"]
