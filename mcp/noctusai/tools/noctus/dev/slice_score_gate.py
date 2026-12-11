"""The slice-score gate: ONE resolver shared by filing time and enqueue time.

An engineer slice must have a row in slice-scores.ndjson before it lands. Two callers judge that:

* `release_steward action=request|deliverable` - FILING time, delivery-contract item 6 `slice_scored`,
  so the requester sees `needs_resync` with the exact `dispatch_log_completion` call while it still
  owns the branch (shift-left, 2026-12-11);
* `task_branch enqueue|integrate` - the steward's backstop, same function.

Matching survives the normal re-push path. A rebased branch cannot be force-pushed in this harness,
so a delivery is re-pushed as `feat/<slug>-v2`; a row matches a delivery when, after stripping a
trailing `-vN` on BOTH sides, its slug or its branch's slug equals the request slug or the branch's
slug - or its recorded `sha` is the delivery head. (Patch-id matching was considered and left out:
it needs one `git patch-id` per ledger row per check, and the slug/`-vN` rules cover the observed
re-push path - see KB § PATTERNS/devops/release-steward.md.)

Stdlib-only at import: `release_steward` loads siblings by path from a hook. `tools.*` imports are lazy.
"""
from __future__ import annotations

import json
import logging
import re
from typing import Any, Callable, Iterable

logger = logging.getLogger(__name__)

#: Pointer agents that mean "no dispatched engineer" (tech-lead inline work). Any other pointer agent
#: (backend-engineer, ...) - or no pointer at all - is a dispatched engineer whose slice MUST be scored.
INLINE_POINTER_AGENTS = frozenset({"self-branch", "tech-lead", "orchestrator", "orchestrator-operator"})

ITEM_N, ITEM_NAME = 6, "slice_scored"
REFUSAL = "slice_unscored"
_VERSION_RE = re.compile(r"-v\d+$")


def norm(name: str | None) -> str:
    """`foo-v2` -> `foo`: a re-push under a `-vN` name is the same delivery."""
    return _VERSION_RE.sub("", str(name or "").strip())


def branch_slug(branch: str | None) -> str:
    """`feat/foo` -> `foo` (any `<kind>/` prefix; refs/heads/ dropped)."""
    b = str(branch or "").strip().removeprefix("refs/heads/")
    return b.split("/", 1)[1] if "/" in b else b


def delivery_keys(slug: str, branch: str | None = None, aliases: Iterable[str] = ()) -> set[str]:
    keys = {norm(slug), norm(branch_slug(branch))} | {norm(a) for a in aliases}
    return {k for k in keys if k}


def row_keys(row: dict[str, Any]) -> set[str]:
    keys = {norm(row.get("slug")), norm(branch_slug(row.get("branch")))}
    return {k for k in keys if k}


def is_scored(keys: set[str], rows: list[dict[str, Any]], head: str | None = None) -> bool:
    for r in rows:
        if keys & row_keys(r):
            return True
        sha = str(r.get("sha") or "")
        if head and len(sha) >= 7 and (head.startswith(sha) or sha.startswith(head)):
            return True
    return False


def default_reader() -> list[dict]:
    """Rows of slice-scores.ndjson (dev copy U origin/ledgers). Raises on a store error so an
    unreadable ledger is never read as 'nothing scored'."""
    from tools.noctus.dev._ledger_store import read_ledger_text
    from tools.noctus.dev.dispatch_token_log import _slice_scores_path
    path = _slice_scores_path()
    text, err = read_ledger_text(path.name, path)
    if err:
        raise RuntimeError(f"slice-scores ledger unreadable: {err}")
    rows: list[dict] = []
    for ln in text.splitlines():
        ln = ln.strip()
        if ln:
            try:
                rows.append(json.loads(ln))
            except json.JSONDecodeError:
                continue
    return rows


def default_pointer_agent(branch: str) -> str | None:
    """The branch-tree pointer's `agent` for `branch` (None = no pointer)."""
    from tools.noctus.dev import branch_pointer as bp
    return (bp._latest_per_branch(bp._read_dev_ledger()).get(branch) or {}).get("agent")


def _agent_for(s: str, *, pointer_agent: Callable[[str], str | None], branch_prefix: str,
               branch: str | None) -> str | None:
    """The pointer agent: the exact branch first, then `<prefix><slug>`, then the `-vN`-stripped
    original (a re-pushed `-v2` branch usually has no pointer of its own)."""
    tried: list[str] = []
    for b in (branch, f"{branch_prefix}{s}", f"{branch_prefix}{norm(s)}"):
        if not b or b in tried:
            continue
        tried.append(b)
        try:
            agent = pointer_agent(b)
        except Exception as e:  # noqa: BLE001 - unknown => not exempt
            logger.warning("slice-score gate: pointer read for %s failed: %s", b, e)
            continue
        if agent:
            return agent
    return None


def unscored(slugs: list[str], *, pointer_agent: Callable[[str], str | None] | None, branch_prefix: str,
             reader: Callable[[], list[dict]] | None = None, branch: str | None = None,
             aliases: Iterable[str] = (), head: str | None = None) -> list[dict[str, str]]:
    """Slugs that are engineer slices with no slice-scores row. `pointer_agent is None` = no pointer store
    (an injected test runner): the gate is skipped. Refuse-not-null: no pointer is NOT an exemption.
    `branch`/`aliases`/`head` widen the match for a single delivery (the request slug, the real branch)."""
    if pointer_agent is None:
        return []
    single = len(slugs) == 1
    rows: list[dict] | None = None
    missing: list[dict[str, str]] = []
    for s in slugs:
        agent = _agent_for(s, pointer_agent=pointer_agent, branch_prefix=branch_prefix,
                           branch=branch if single else None)
        if agent in INLINE_POINTER_AGENTS:
            continue
        if rows is None:
            rows = (reader or default_reader)()
        keys = delivery_keys(s, branch if single else None, aliases if single else ())
        if not is_scored(keys, rows, head if single else None):
            missing.append({"slug": s, "agent": str(agent or "unknown")})
    return missing


def log_completion_calls(missing: list[dict[str, str]]) -> list[str]:
    return [f"noctus.dev.dispatch_log_completion(slug={m['slug']!r}, agent={m['agent']!r}, "
            f"duration_minutes=<n>, outcome='landed', score={{model, q:{{Q1..Q7}}, branch, sha, "
            f"first_pass, ...}}, engineer_return=<return text>)" for m in missing]


def refusal(missing: list[dict[str, str]]) -> dict[str, Any]:
    return {"status": "blocked", "exit_code": 1, "refused": REFUSAL,
            "unscored": missing, "log_completion_calls": log_completion_calls(missing),
            "error": ("engineer slice(s) have no row in slice-scores.ndjson: "
                      f"{[m['slug'] for m in missing]}. Score them via log_completion(score=...) "
                      "(see log_completion_calls), or pass accept_unscored='<reason>'.")}


def record_score_now(missing: list[dict[str, str]], score: dict[str, Any], writer=None) -> dict[str, Any]:
    """Write the slice-scores row for the ONE unscored slice from the caller's `score=` (the payload
    `dispatch_log_completion` takes). Returns {ok, ...}; never raises."""
    if len(missing) != 1:
        return {"ok": False, "error": ("score= carries one slice's score; "
                                       f"{[m['slug'] for m in missing]} are unscored - log each via "
                                       "dispatch_log_completion(score=...)")}
    m = missing[0]
    payload = dict(score)
    duration = payload.pop("duration_minutes", 0)
    agent = payload.pop("agent", None) or (m["agent"] if m["agent"] != "unknown" else "engineer")
    ret = payload.pop("engineer_return", None)
    notes = payload.pop("notes", None)
    try:
        if writer is None:
            from tools.noctus.dev.dispatch_token_log import log_completion as writer  # noqa: PLC0415
        res = writer(m["slug"], agent, duration, outcome="landed", notes=notes,
                     score=payload, engineer_return=ret)
    except Exception as e:  # noqa: BLE001 - reported as a refusal, never a crash
        return {"ok": False, "error": f"{type(e).__name__}: {e}"[:300]}
    if not res.get("ok"):
        return {"ok": False, "error": str(res.get("error", "score write failed"))[:300]}
    return {"ok": True, "slug": m["slug"], "agent": agent}


def missing_item(missing: list[dict[str, str]]) -> dict[str, Any]:
    """The failing item 6 - ONE shape for the filing-time item and the enqueue-time refusal's telemetry,
    so both count under the same refusal class (`deliverable:slice_scored:...`)."""
    calls = log_completion_calls(missing)
    return {"n": ITEM_N, "name": ITEM_NAME, "ok": False, "unscored": missing, "log_completion_calls": calls,
            "detail": "engineer slice has no slice-scores row - score it, or re-request with score={...}: " + calls[0]}


def filing_item(slug: str, branch: str, head: str | None, *,
                pointer_agent: Callable[[str], str | None] | None = None,
                reader: Callable[[], list[dict]] | None = None,
                score: dict[str, Any] | None = None, writer=None) -> dict[str, Any]:
    """Delivery-contract item 6 `slice_scored` for a filing. With `score=` an unscored slice is scored
    HERE (the row is written) and the item passes. Never raises: an unreadable store fails as UNMEASURED."""
    s = branch_slug(branch) or slug
    prefix = branch[:-len(s)] if branch.endswith(s) else "feat/"
    try:
        missing = unscored([s], pointer_agent=pointer_agent or default_pointer_agent, branch_prefix=prefix,
                           reader=reader, branch=branch, aliases=[slug], head=head)
    except Exception as e:  # noqa: BLE001 - not measured is never green
        return {"n": ITEM_N, "name": ITEM_NAME, "ok": False,
                "detail": (f"UNMEASURED (slice-scores unreadable: {type(e).__name__}: {str(e)[:160]}) "
                           "- not measured is never green")}
    scored_now = None
    if missing and score is not None:
        done = record_score_now(missing, score, writer)
        if not done["ok"]:
            return {"n": ITEM_N, "name": ITEM_NAME, "ok": False, "unscored": missing,
                    "log_completion_calls": log_completion_calls(missing),
                    "detail": f"engineer slice has no slice-scores row; score= could not be written: {done['error']}"}
        scored_now, missing = done, []
    if missing:
        return missing_item(missing)
    item: dict[str, Any] = {"n": ITEM_N, "name": ITEM_NAME, "ok": True,
                            "detail": (f"scored now ({scored_now['agent']})" if scored_now
                                       else "scored (or an inline / tech-lead branch)")}
    if scored_now:
        item["scored_now"] = scored_now["slug"]
    return item
