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

NOBODY HAS TO REMEMBER (2026-12-12, owner: "agents never remember"). An unscored engineer slice is no longer
refused: the row is WRITTEN from measured data - `auto_score_now` - at the first of three moments that sees it:

* `auto-at-handback` - the SubagentStop hook (`scripts/hooks/claude-slice-score-at-handback.py`) when the engineer
  hands back a branch it pushed;
* `auto-at-filing`   - `release_steward request` (contract item 6);
* `auto-at-enqueue`  - `task_branch enqueue|integrate` (the backstop).

The row is `provisional: true` with `source` naming the moment. Measured: tokens / tool uses / wall time / model /
the handback text from the subagent transcript (`slice_tokens.slice_measure`), commits and rework commits and the
changed files (tests included) from the branch diff, and the red-evidence status when a handback text exists. The
rubric Q1..Q7 is the NEUTRAL DEFAULT `null` = unjudged: `compute_q_weighted` gives None, so a provisional row never
moves `mean_q_weighted` (a made-up 2.0 would). A judged `dispatch_log_completion(score=...)` row for the same slice
SUPERSEDES it (latest wins; `agent_metrics.load_rows`), and `agent_metrics` counts judged vs provisional rows so a
decay of judged scoring shows. A write that FAILS still refuses: not measured is never green.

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
AUTO_HANDBACK, AUTO_FILING, AUTO_ENQUEUE = "auto-at-handback", "auto-at-filing", "auto-at-enqueue"
AUTO_SOURCES = (AUTO_HANDBACK, AUTO_FILING, AUTO_ENQUEUE)
#: The neutral rubric default of a provisional row: every criterion unjudged (null), never a made-up number.
NEUTRAL_Q: dict[str, None] = {f"Q{i}": None for i in range(1, 8)}
#: A commit that reworks the slice's own earlier commits (first_pass is False when any exists).
REWORK_RE = re.compile(r"^(fixup!|squash!|amend!|Revert\b)|\b(rework|address(?:es|ed)? review)\b", re.IGNORECASE)
_TEST_PATH_RE = re.compile(r"(^|/)(tests?|__tests__|e2e)/|(^|/)test_[^/]+\.py$|\.(test|spec)\.[jt]sx?$")
REFINE_HINT = ("provisional score written automatically (Q1..Q7 unjudged); refine with "
               "dispatch_log_completion(score={model, q:{Q1..Q7}, ...}) when you judge it - the judged row supersedes it")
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


def _default_git():
    from tools.noctus.dev.dispatch_token_log import _subprocess_git  # noqa: PLC0415
    return _subprocess_git


def _git_evidence(git, base: str, tip: str) -> dict[str, Any]:
    """Commits / rework commits / changed files of `base..tip`; a git failure is NAMED, never a zero."""
    rc, out, err = git("log", "--no-merges", f"{base}..{tip}", "--format=%s")
    if rc != 0:
        return {"git": f"unavailable: git log rc={rc}: {(err or '').strip()[:120]}"}
    subjects = [ln.strip() for ln in out.splitlines() if ln.strip()]
    ev: dict[str, Any] = {"git": "ok", "commits": len(subjects),
                          "rework_commits": sum(1 for x in subjects if REWORK_RE.search(x))}
    rc, out, err = git("diff", "--name-only", f"{base}...{tip}")
    if rc == 0:
        files = [ln.strip() for ln in out.splitlines() if ln.strip()]
        ev.update(changed_files=len(files), tests_changed=sum(1 for f in files if _TEST_PATH_RE.search(f)),
                  _files=files)
    else:
        ev["changed_files"] = f"unavailable: git diff rc={rc}"
    return ev


def measure(branch: str, head: str | None, *, source: str, base: str = "origin/dev", git=None,
            transcript: Callable[[str], dict[str, Any]] | None = None) -> dict[str, Any]:
    """The `score=` payload of a PROVISIONAL row for `branch`, from measured data only (never raises: each
    unmeasurable leg is named in `evidence`). Q1..Q7 = NEUTRAL_Q."""
    try:
        if transcript is None:
            from tools.noctus.dev.slice_tokens import slice_measure as transcript  # noqa: PLC0415
        tm = transcript(branch)
    except Exception as e:  # noqa: BLE001 - telemetry: named, never blocks the row
        tm = {"source": f"unmeasured: {type(e).__name__}: {e}"[:200]}
    try:
        ev = _git_evidence(git or _default_git(), base, head or branch)
    except Exception as e:  # noqa: BLE001
        ev = {"git": f"unavailable: {type(e).__name__}: {e}"[:160]}
    files = ev.pop("_files", None)
    red = "unmeasured: no engineer return in the transcript"
    handback = tm.get("handback")
    if handback:
        try:
            from tools.noctus.dev.engineer_output_linter import lint_return  # noqa: PLC0415
            red = (lint_return(handback, changed_files=files).get("red_evidence") or {}).get("status") or red
        except Exception as e:  # noqa: BLE001
            red = f"unmeasured: {type(e).__name__}"
    rework = ev.get("rework_commits")
    payload: dict[str, Any] = {
        "model": tm.get("model") or "unknown", "rubric_version": "v1", "q": dict(NEUTRAL_Q),
        "branch": branch, "sha": head, "tokens": tm.get("tokens"), "tool_uses": tm.get("tool_uses"),
        "wall_s_measured": tm.get("wall_s"), "first_pass": rework == 0, "rework_commits": rework or 0,
        "provisional": True, "source": source,
        "evidence": {**ev, "red_evidence": red, "transcript": tm.get("source")},
        "notes": REFINE_HINT,
    }
    if handback:
        from tools.noctus.dev.dispatch_token_log import how_it_works_now  # noqa: PLC0415
        payload["how_it_works_now"] = how_it_works_now(handback)
    return payload


def auto_score_now(missing: list[dict[str, str]], *, source: str, branch: str | None = None,
                   head: str | None = None, branch_prefix: str = "feat/", base: str = "origin/dev", git=None,
                   measurer: Callable[..., dict[str, Any]] | None = None, writer=None) -> dict[str, Any]:
    """WRITE a provisional row for every unscored slice (one delivery: `branch`/`head`; a train's riders:
    `<prefix><slug>`). Returns {ok, scored:[...], source, errors:[...]}; never raises. A write that fails is an
    error - the caller refuses (not measured is never green)."""
    if source not in AUTO_SOURCES:
        return {"ok": False, "scored": [], "errors": [f"unknown auto source {source!r}"]}
    scored, errors = [], []
    for m in missing:
        b = branch if (branch and len(missing) == 1) else f"{branch_prefix}{m['slug']}"
        h = head if len(missing) == 1 else None
        agent = m["agent"] if m.get("agent") not in (None, "", "unknown") else "engineer"
        try:
            payload = (measurer or measure)(b, h, source=source, base=base, git=git)
            if writer is None:
                from tools.noctus.dev.dispatch_token_log import log_completion as writer  # noqa: PLC0415
            wall = payload.get("wall_s_measured")
            tsrc = (payload.get("evidence") or {}).get("transcript") or "unmeasured"
            res = writer(m["slug"], agent, round(float(wall) / 60, 1) if wall else 0, outcome="landed",
                         notes=f"{source}: provisional", score=payload, estimated_tokens=payload.get("tokens"),
                         token_lookup=lambda _b, _s=tsrc: {"tokens": None, "source": _s})
        except Exception as e:  # noqa: BLE001 - reported, never a crash
            res = {"ok": False, "error": f"{type(e).__name__}: {e}"[:300]}
        if res.get("ok"):
            scored.append(m["slug"])
        else:
            errors.append(f"{m['slug']}: {str(res.get('error', 'score write failed'))[:200]}")
    return {"ok": not errors, "scored": scored, "source": source, "provisional": True, "errors": errors}


def missing_item(missing: list[dict[str, str]]) -> dict[str, Any]:
    """The failing item 6 - ONE shape for the filing-time item and the enqueue-time refusal's telemetry,
    so both count under the same refusal class (`deliverable:slice_scored:...`)."""
    calls = log_completion_calls(missing)
    return {"n": ITEM_N, "name": ITEM_NAME, "ok": False, "unscored": missing, "log_completion_calls": calls,
            "detail": "engineer slice has no slice-scores row - score it, or re-request with score={...}: " + calls[0]}


def filing_item(slug: str, branch: str, head: str | None, *,
                pointer_agent: Callable[[str], str | None] | None = None,
                reader: Callable[[], list[dict]] | None = None,
                score: dict[str, Any] | None = None, writer=None, auto: bool = True,
                measurer: Callable[..., dict[str, Any]] | None = None, git=None) -> dict[str, Any]:
    """Delivery-contract item 6 `slice_scored` for a filing. With `score=` an unscored slice is scored HERE with the
    judged payload; without it (`auto=True`, the filing) a PROVISIONAL row is written from measured data
    (`auto_score_now`, source auto-at-filing) - either way the item passes. `auto=False` (the read-only
    `deliverable` check) writes nothing and passes with `would_auto_score`. Only a failed write fails the item.
    Never raises: an unreadable store fails as UNMEASURED."""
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
    if missing and not auto:
        return {"n": ITEM_N, "name": ITEM_NAME, "ok": True, "would_auto_score": [m["slug"] for m in missing],
                "detail": "unscored: the filing (request) writes a provisional row automatically - nothing to remember"}
    if missing:
        done = auto_score_now(missing, source=AUTO_FILING, branch=branch, head=head, branch_prefix=prefix,
                              git=git, measurer=measurer, writer=writer)
        if not done["ok"]:
            return {"n": ITEM_N, "name": ITEM_NAME, "ok": False, "unscored": missing,
                    "log_completion_calls": log_completion_calls(missing),
                    "detail": ("engineer slice has no slice-scores row and the automatic provisional row could not "
                               f"be written: {'; '.join(done['errors'])}")}
        return {"n": ITEM_N, "name": ITEM_NAME, "ok": True, "scored_now": done["scored"][0], "provisional": True,
                "source": AUTO_FILING, "detail": f"scored now: {REFINE_HINT}"}
    item: dict[str, Any] = {"n": ITEM_N, "name": ITEM_NAME, "ok": True,
                            "detail": (f"scored now ({scored_now['agent']})" if scored_now
                                       else "scored (or an inline / tech-lead branch)")}
    if scored_now:
        item["scored_now"] = scored_now["slug"]
    return item


_LANDING_PREFIXES = ("feat/", "fix/", "docs/", "chore/", "refactor/", "test/", "perf/", "ci/", "build/", "style/")


def _resolve_head(git, branch: str) -> str | None:
    for ref in (branch, f"origin/{branch}"):
        try:
            rc, out, _e = git("rev-parse", "--verify", "-q", ref)
        except Exception:  # noqa: BLE001 - unresolved => measured from the branch name
            return None
        if rc == 0 and out.strip():
            return out.strip().splitlines()[0]
    return None


def score_unscored(*, branch: str | None = None, transcript: str | None = None, agent: str | None = None,
                   source: str = AUTO_HANDBACK, confirm: bool = False,
                   pointer_agent: Callable[[str], str | None] | None = None,
                   reader: Callable[[], list[dict]] | None = None, git=None,
                   measurer: Callable[..., dict[str, Any]] | None = None, writer=None,
                   owner_of: Callable[[str], str | None] | None = None) -> dict[str, Any]:
    """`noctus.dev.slice_score_auto`: give an engineer slice its PROVISIONAL slice-scores row NOW, if it has none.
    The slice is `branch`, or the branch the subagent `transcript` pushed most (the SubagentStop hook's input).
    `agent` = the subagent type when the branch has no pointer. DRY-RUN unless confirm=True. Never raises.
    status: scored | planned | already_scored | inline | no_branch | refused (+ error)."""
    if branch is None and transcript:
        try:
            if owner_of is None:
                from tools.noctus.dev.slice_tokens import owned_branch as owner_of  # noqa: PLC0415
            branch = owner_of(transcript)
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "status": "refused", "error": f"transcript unreadable: {type(e).__name__}: {e}"[:300]}
    if not branch or not branch.startswith(_LANDING_PREFIXES):
        return {"ok": False, "status": "no_branch", "branch": branch,
                "error": "no landing branch (feat/, fix/, ...) to score: pass branch= or a transcript that pushed one"}
    slug = branch_slug(branch)
    prefix = branch[: -len(slug)]
    pa = pointer_agent or default_pointer_agent

    def _agent(b: str) -> str | None:
        found = pa(b)
        return found or agent
    try:
        missing = unscored([slug], pointer_agent=_agent, branch_prefix=prefix, reader=reader, branch=branch)
    except Exception as e:  # noqa: BLE001 - not measured is never green
        return {"ok": False, "status": "refused", "branch": branch,
                "error": f"slice-scores unreadable: {type(e).__name__}: {e}"[:300]}
    if not missing:
        resolved = _agent_for(slug, pointer_agent=_agent, branch_prefix=prefix, branch=branch)
        status = "inline" if resolved in INLINE_POINTER_AGENTS else "already_scored"
        return {"ok": True, "status": status, "branch": branch, "slug": slug}
    git = git or _default_git()
    head = _resolve_head(git, branch)
    if not confirm:
        return {"ok": True, "status": "planned", "branch": branch, "slug": slug, "head": head, "source": source,
                "would_auto_score": [m["slug"] for m in missing], "next": "confirm=True writes the provisional row"}
    done = auto_score_now(missing, source=source, branch=branch, head=head, branch_prefix=prefix, git=git,
                          measurer=measurer, writer=writer)
    if not done["ok"]:
        return {"ok": False, "status": "refused", "branch": branch, "error": "; ".join(done["errors"])}
    return {"ok": True, "status": "scored", "branch": branch, "slug": slug, "head": head, "source": source,
            "provisional": True, "note": REFINE_HINT}


def register(server) -> None:
    @server.tool(
        name="noctus.dev.slice_score_auto",
        description=(
            "Give an engineer slice its slice-scores.ndjson row NOW, from measured data, if it has none - nobody has "
            "to remember to score. branch=<feat/...> or transcript=<subagent .jsonl> (its most-pushed branch; what "
            "the SubagentStop hook passes). Writes a PROVISIONAL row: tokens/tool uses/wall time/model from the "
            "subagent transcript, commits + rework commits + changed files (tests) from the branch diff, red-evidence "
            "from the handback text; Q1..Q7 null (unjudged, never averaged); source=auto-at-handback|auto-at-filing|"
            "auto-at-enqueue. A judged dispatch_log_completion(score=...) row supersedes it. release_steward request "
            "and task_branch enqueue do the same on their own. DRY-RUN unless confirm=True. status: scored | planned "
            "| already_scored | inline | no_branch | refused. KB § PATTERNS/devops/release-steward.md."
        ),
    )
    def _auto(branch: str | None = None, transcript: str | None = None, agent: str | None = None,
              source: str = AUTO_HANDBACK, confirm: bool = False) -> dict:
        return score_unscored(branch=branch, transcript=transcript, agent=agent, source=source, confirm=confirm)
