"""The release steward: ONE elected leader session per machine handles CI queueing AND deploy.

WHY THIS EXISTS
===============
2026-11-05: an agent had to be paused so it would not push to `dev` and get in
another agent's way. The CI merge queue serialises the MERGES but not the
SESSIONS - N sessions still raced to enqueue, bless, promote and deploy, and a
queue is not coordination. Gate<->methodology sync: the rule "one session owns
the shared lane" ships with its mechanism (this module), not as discipline.

THE MODEL (KB § PATTERNS/devops/release-steward.md)
===================================================
* ONE lease per machine (`~/.noctus/release-steward.json`, flock + atomic
  replace). Holder = a LEADER session (interactive, top-level), never a
  dispatched subagent. A steward's own subagents act under its lease.
* Steward-only: `task_branch enqueue|integrate|landed` (confirm), `release
  bless|promote|backmerge` (confirm), `deploy_pull` / `deploy_image` /
  `migrate_product` / `record_applied_migrations` / `vps recreate` (confirm),
  and `git push` to dev|main|prod|mq/*. Reads, dry-runs and
  `release_steward` itself stay open to everyone.
* Gated != blocked. A non-steward FILES its delivery in the shared outbox
  (`action=request`, non-blocking, latest head_sha wins) and KEEPS BUILDING.
  The steward drains the whole outbox at once (`inbox` -> batched enqueue ->
  `ack`) and reports LANDED / EJECTED / DEPLOYED back (SendMessage is sugar on
  top; the outbox + the hook are the record).

SESSION BINDING (how the tool knows who is calling)
===================================================
Claude Code starts ONE MCP server process per session and gives it
`CLAUDE_CODE_SESSION_ID` in its environment (verified 2026-11-05 on three
live servers: each value differs and matches its own session). So the tool
layer needs no hook cooperation: identity = that env var. The PreToolUse hook
gets the same id as `session_id` in its stdin JSON, so both ends compare the
SAME value against the lease. Via Bash (the CLI) the env var is in the Bash
environment too. A subagent shares its parent's server and session id - it
acts as the steward when the parent is the steward (intended).
After `/clear` the session id may change while the server env does not: the
old lease then no longer matches the hook's id; re-claim (a claim takes over
a same-process lease via `claude_pid`).

LEASE LIVENESS
==============
A lease is stale when its holder process (`claude_pid`) is gone, OR no
heartbeat for `ttl_s` (default 7200s: a steward's quiet stretch is a
merge-queue drain + a deploy - tens of minutes - and every steward call, plus
every steward-class call the hook lets through, refreshes the heartbeat; 2h
frees the lane the same working day after a forgotten session without ever
expiring under a live drain). Override per lease with `ttl_s=` or fleet-wide
with NOCTUS_STEWARD_TTL_S.

ESCAPE
======
`NOC_STEWARD_OVERRIDE=<reason >=10 chars>` (inline Bash prefix, or in the
hook/server environment). Never silent: recorded in
`~/.noctus/release-steward.ndjson`.

Stdlib-only at import (loaded BY PATH by the hook; `register()` is the only
place that touches the server). Every decision takes injected seams
(`store`, `env`, clock, pid probe) so tests never monkeypatch the guard.
"""
from __future__ import annotations

import contextlib
import fcntl
import functools
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterator, Mapping

KB_POINTER = "KB § PATTERNS/devops/release-steward.md"
OVERRIDE_ENV = "NOC_STEWARD_OVERRIDE"
OVERRIDE_MIN_CHARS = 10
SESSION_ENV = "CLAUDE_CODE_SESSION_ID"
DEFAULT_TTL_S = 7200
QUEUE_PREFIX = "mq/"
PROTECTED_BRANCHES = {"dev", "main", "prod", "prod-backup"}

#: The exact instruction every deny carries. Gated != blocked: never "wait".
REQUEST_CMD = "queue it with release_steward action=request slug=<slug> and keep building — do not wait"

_MCP_NAMES = {
    "mcp__noctusai__noctus_dev_task_branch": "noctus.dev.task_branch",
    "mcp__noctusai__noctus_dev_release": "noctus.dev.release",
    "mcp__noctusai__noctus_dev_deploy_pull": "noctus.dev.deploy_pull",
    "mcp__noctusai__noctus_dev_deploy_image": "noctus.dev.deploy_image",
    "mcp__noctusai__noctus_dev_migrate_product": "noctus.dev.migrate_product",
    "mcp__noctusai__noctus_dev_record_applied_migrations": "noctus.dev.record_applied_migrations",
    "mcp__noctusai__noctus_vps_recreate": "noctus.vps.recreate",
    "mcp__noctusai__noctus_dev_supabase_breaker": "noctus.dev.supabase_breaker",
    "mcp__noctusai__noctus_dev_release_steward": "noctus.dev.release_steward",
}
_TASK_BRANCH_GATED = {"enqueue", "integrate", "landed"}
_RELEASE_GATED = {"bless", "promote", "backmerge"}
#: `deploy_failed` (2026-12-09): the deploy of a landed request's product rolled back; written by `deploy_image` (or by hand)
OUTCOMES = ("enqueued", "landed", "ejected", "deployed", "withdrawn", "needs_resync", "deploy_failed")
NEEDS_INFO_DEFAULT_MIN = 30
_ADVANCED = {"enqueued", "landed", "deployed", "deploy_failed"}
#: a request is CLOSED once landed, deployed or withdrawn; every other status (queued_for_steward, and the outcomes a
#: delivery can be left at - enqueued, ejected, needs_resync) is OPEN and may already be in origin/dev. Derived from
#: OUTCOMES, never hand-listed: only the closed set is named (2026-11-10, rows stuck at `enqueued`/`ejected`).
_CLOSED = {"landed", "deployed", "withdrawn", "deploy_failed"}
_OPEN_STATUSES = {"queued_for_steward", *OUTCOMES} - _CLOSED


# -- time / ids -------------------------------------------------------------

def _iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).isoformat(timespec="seconds")


def _pid_alive(pid: int | None) -> bool:
    if not pid:
        return True  # unknown pid: liveness falls back to the heartbeat TTL
    try:
        os.kill(int(pid), 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except (OSError, ValueError):
        return False
    return True


def _short(session_id: str | None) -> str:
    return (session_id or "?")[:8]


def default_root(env: dict[str, str] | None = None) -> Path:
    e = env if env is not None else os.environ
    return Path(e.get("NOCTUS_STEWARD_DIR") or Path.home() / ".noctus")


def default_ttl(env: dict[str, str] | None = None) -> int:
    e = env if env is not None else os.environ
    try:
        return max(60, int(e.get("NOCTUS_STEWARD_TTL_S") or DEFAULT_TTL_S))
    except ValueError:
        return DEFAULT_TTL_S


#: RUN budget override (seconds): how long the scoped check may RUN once it holds the heavy slot. Unset = derived from gate_budget.
SCOPED_DEADLINE_ENV = "NOCTUS_STEWARD_SCOPED_DEADLINE_S"
#: Run budget before the check has sized itself (= gate_budget.DEFAULT_OVERALL_CEILING_S); once the suites are selected the
#: check publishes the budget derived from gate_budget's per-stage / per-suite costs and that replaces it.
SCOPED_RUN_DEFAULT_S = 5400.0
#: QUEUE budget (seconds): how long the scoped check may WAIT, FIFO, for the machine-wide heavy slot. Waiting and running
#: have separate clocks: under load the wait used to eat the one shared deadline and the verdict came back UNMEASURED.
SCOPED_QUEUE_ENV = "NOCTUS_STEWARD_SCOPED_QUEUE_S"
SCOPED_QUEUE_DEFAULT_S = 10800.0
SCOPED_PROGRESS_EVERY_S = 60.0
#: How often the watchdog re-reads the phase (queued -> running) while the check works.
SCOPED_TICK_S = 2.0
#: Grace over the queue budget so hw_admission's own refusal (which names the holders) reports before our watchdog does.
SCOPED_QUEUE_GRACE_S = 60.0
#: `retry_after_s` hint on an UNMEASURED that ran out of a budget: a queue wait is retried after a heavy job has had time
#: to finish; a run overrun after the machine has had time to quiet down.
SCOPED_RETRY_AFTER_QUEUE_S = 900
SCOPED_RETRY_AFTER_RUN_S = 1800


def _stderr_progress(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def _env_seconds(name: str, env: dict[str, str] | None = None) -> float | None:
    raw = (env if env is not None else os.environ).get(name, "")
    try:
        v = float(raw)
    except ValueError:
        return None
    return v if v > 0 else None


def _scoped_deadline_s(env: dict[str, str] | None = None) -> float | None:
    """The explicit RUN budget override, or None (= derive it from gate_budget)."""
    return _env_seconds(SCOPED_DEADLINE_ENV, env)


def _scoped_queue_s(env: dict[str, str] | None = None) -> float:
    return _env_seconds(SCOPED_QUEUE_ENV, env) or SCOPED_QUEUE_DEFAULT_S


def _refusal_telemetry():
    """The gate_alignment module when importable (the steward hook loads this file by path with only the stdlib
    on sys.path), else None. Telemetry and the recurrence hook never change a verdict."""
    try:
        from tools.noctus.dev import gate_alignment as _ga
        return _ga
    except Exception:  # noqa: BLE001 - optional layer
        return None


def _failing_keys(items: list[dict[str, Any]], ga: Any = None) -> dict[str, str]:
    """{refusal-class key: item name} for every failing delivery-contract item (needs `gate_alignment.refusal_class`)."""
    ga = ga if ga is not None else _refusal_telemetry()
    build = getattr(ga, "refusal_class", None)
    if build is None:
        return {}
    out: dict[str, str] = {}
    for i in items:
        if i.get("ok"):
            continue
        with contextlib.suppress(Exception):
            out[str(build("deliverable", i.get("name") or "", str(i.get("detail") or "")))] = i.get("name") or ""
    return out


def refusal_recurrence_report(items: list[dict[str, Any]], *, ga: Any = None,
                              say: Callable[[str], None] | None = None) -> list[dict[str, Any]]:
    """`recurrence[]` for the failing items (14-day window) when slice C's `refusal_recurrence` exists, else [].
    Prints one line per class that keeps recurring with no open fix. Never raises."""
    ga = ga if ga is not None else _refusal_telemetry()
    fn = getattr(ga, "refusal_recurrence", None)
    if fn is None:
        return []
    try:
        keys = list(_failing_keys(items, ga))
        rows = list(fn(keys, window_days=14)) if keys else []
    except Exception:  # noqa: BLE001
        return []
    say = say or _stderr_progress
    for r in rows:
        if r.get("open_fix") is None and int(r.get("n_14d") or 0) >= 2:
            say(f"class {r.get('class')} has recurred {r.get('n_14d')} times across {r.get('sessions')} sessions "
                "with no open fix branch")
    return rows


def _record_failing_items(branch: str, items: list[dict[str, Any]], ga: Any = None, stage: str = "") -> None:
    """One gate event per failing delivery-contract item (so refusals are counted by class). `stage` = 'filing'
    (the requester's own check) | 'enqueue' (the steward's, late) feeds `gate_alignment.stage_split`. Never raises."""
    ga = ga if ga is not None else _refusal_telemetry()
    rec = getattr(ga, "record_event", None)
    if rec is None:
        return
    keys = {v: k for k, v in _failing_keys(items, ga).items()}
    for i in items:
        if i.get("ok"):
            continue
        key = keys.get(i.get("name") or "", "")
        kw: dict[str, Any] = {"kind": "release_steward", "target": branch, "source": key,
                              "reason": f"{i.get('name')}: {str(i.get('detail') or '')[:200]}"}
        with contextlib.suppress(Exception):
            try:
                rec("deliverable", "deny", class_key=key, **({"stage": stage} if stage else {}), **kw)
            except TypeError:  # an older record_event (no class_key / stage): `source` still carries the class
                rec("deliverable", "deny", **kw)


def _stale_filing_event(row: dict[str, Any], ga: Any = None) -> None:
    """One gate event per request the FIRST time it goes stale (`release_notices.flag_stale`): the stale-filing count per
    drain is `gate_alignment` rows with class `stale-filing` (same sink as the delivery-contract refusals). Never raises."""
    ga = ga if ga is not None else _refusal_telemetry()
    rec = getattr(ga, "record_event", None)
    if rec is None:
        return
    with contextlib.suppress(Exception):
        rec("steward-notices", "warn", kind="release_steward", target=str(row.get("slug") or ""), source="stale-filing",
            class_key="stale-filing",
            reason=f"stale-filing: {row.get('slug')} queued {row.get('age_min')} min, not enqueued")


def _err(msg: str) -> dict[str, Any]:
    return {"ok": False, "status": "error", "error": msg}


def _label(lease: dict[str, Any] | None) -> str:
    if not lease:
        return "nobody"
    return (f"{lease.get('session_name') or _short(lease.get('session_id'))} "
            f"(session {_short(lease.get('session_id'))}, since {lease.get('claimed_at')}, "
            f"last heartbeat {lease.get('heartbeat_at')})")


def _brief(lease: dict[str, Any] | None) -> dict[str, Any] | None:
    if not lease:
        return None
    return {k: lease.get(k) for k in ("session_id", "session_name", "claimed_at", "heartbeat_at")}


def _git_resolve_head(branch: str) -> str | None:
    """Best-effort head sha of a local branch (branches are shared across a clone's worktrees)."""
    try:
        out = subprocess.run(["git", "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"],
                             capture_output=True, text=True, timeout=10, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    sha = out.stdout.strip()
    if not (out.returncode == 0 and re.fullmatch(r"[0-9a-f]{7,40}", sha)):
        return None
    return _remote_head_if_ahead(branch, sha) or sha


def _remote_head_if_ahead(branch: str, local: str) -> str | None:
    """origin's head of `branch` when the local ref is a strict ancestor of it (an engineer pushed from an agent worktree)."""
    def git(*a: str) -> tuple[int, str, str]:
        r = subprocess.run(["git", *a], capture_output=True, text=True, timeout=30, check=False)
        return r.returncode, r.stdout, r.stderr
    try:
        rc, o, _e = git("ls-remote", "--heads", "origin", f"refs/heads/{branch}")
        remote_sha = o.split()[0] if rc == 0 and o.strip() else None
        if remote_sha and _strict_ancestor(git, local, remote_sha, "origin", branch):
            return remote_sha
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def git_landed_check(cwd: Path | str | None = None, base: str = "origin/dev") -> Callable[[str, str | None], dict[str, Any]]:
    """Real seam for `StewardStore.landed_check`: is a delivery already in `base`?

    Judges the request's `head_sha` when given (an unresolvable one is `unresolvable`, never another ref);
    without one, `refs/remotes/origin/<branch>` then the local `refs/heads/<branch>` LAST. A local ref
    that disagrees with the judged sha is reported as `stale_local_ref`, never decided from. The judged sha
    is checked with `git cherry <base> <ref>` - zero '+' lines means every commit is already
    in base (method=cherry). When cherry leaves commits unmatched, falls back to post-image blob equality
    (method=post_image), then a clean re-merge onto base that yields base's own tree (method=merge_tree),
    then `git range-diff` (method=range_diff); a partial match is state=uncertain with
    evidence, never landed. state: landed | pending | uncertain | unresolvable (never silent).
    `dev_sha` = the ref's own sha when it is an ancestor of base, else base's tip."""
    def _git(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run(["git", *args], capture_output=True, text=True, timeout=60, check=False,
                              cwd=str(cwd) if cwd else None)

    def _rev(ref: str) -> str | None:
        with contextlib.suppress(OSError, subprocess.SubprocessError):
            out = _git("rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
            sha = out.stdout.strip()
            if out.returncode == 0 and re.fullmatch(r"[0-9a-f]{7,40}", sha):
                return sha
        return None

    def _rev_tree(ref: str) -> str | None:
        out = _git("rev-parse", "--verify", "--quiet", f"{ref}^{{tree}}")
        return out.stdout.strip() if out.returncode == 0 and out.stdout.strip() else None

    def _blob(ref: str, path: str) -> str | None:
        out = _git("rev-parse", "--verify", "--quiet", f"{ref}:{path}")
        return out.stdout.strip() if out.returncode == 0 else None

    def _fallback(sha: str, base_tip: str) -> dict[str, Any]:
        """`git cherry` (patch-ids) missed it: a rebase with conflict resolution, a squash or a --no-ff train
        changes patch-ids while the CONTENT landed. Judge content: post-image blobs, then range-diff.
        Read-only plumbing; cwd is the git common dir, never the primary checkout's work tree."""
        mb = _git("merge-base", base_tip, sha).stdout.strip()
        if not mb:
            return {"state": "pending"}
        diff = _git("diff", "--no-renames", "--name-only", "-z", mb, sha)
        if diff.returncode != 0:
            return {"state": "unresolvable", "reason": (diff.stderr or "git diff failed").strip()[:200]}
        files = [f for f in diff.stdout.split("\0") if f]
        matched = [f for f in files if _blob(sha, f) == _blob(base_tip, f)]
        unmatched = [f for f in files if f not in set(matched)]
        if files and not unmatched:
            return {"state": "landed", "dev_sha": base_tip, "method": "post_image"}
        # A file the branch touched that base ALSO moved since (derived counters/indexes the queue regenerates:
        # 02-LANDSCAPE.md, INDEX.md) never blob-matches, though the branch's hunks are in base. Decide by the
        # whole tree: re-merge the branch onto base; if that merge is clean and yields base's own tree, the
        # branch adds nothing base lacks -> landed. Any conflict or any extra change -> fall through (never landed).
        mt = _git("merge-tree", "--write-tree", f"--merge-base={mb}", base_tip, sha)
        merged_tree = mt.stdout.splitlines()[0].strip() if mt.returncode == 0 and mt.stdout.strip() else ""
        base_tree = _rev_tree(base_tip)
        if merged_tree and base_tree and merged_tree == base_tree:
            return {"state": "landed", "dev_sha": base_tip, "method": "merge_tree",
                    "evidence": {"unmatched_files": unmatched[:50]}}
        rd = _git("range-diff", "--no-color", f"{mb}..{sha}", f"{mb}..{base_tip}")
        marks = []
        if rd.returncode == 0:
            for ln in rd.stdout.splitlines():
                m = re.match(r"^\s*(\d+|-):\s+\S+\s+([=!<>])\s+(\d+|-):", ln)
                if m and m.group(1) != "-":
                    marks.append(m.group(2))
        if marks and all(x == "=" for x in marks):
            return {"state": "landed", "dev_sha": base_tip, "method": "range_diff"}
        if matched or any(x in ("=", "!") for x in marks):
            return {"state": "uncertain", "method": "post_image",
                    "evidence": {"matched_files": matched[:50], "unmatched_files": unmatched[:50],
                                 "range_diff": "".join(marks)[:200] or "none"}}
        return {"state": "pending"}

    def check(branch: str, head_sha: str | None) -> dict[str, Any]:
        try:
            base_tip = _rev(base)
            if not base_tip:
                return {"state": "unresolvable", "reason": f"{base} not resolvable"}
            # The request's own evidence comes FIRST. A local `refs/heads/<branch>` is the LAST resort: it is
            # shared by every worktree of the clone and goes stale (a second worktree holds it at the dev tip
            # while the real work is pushed from another), and `git cherry` of a ref AT the tip is empty = a
            # false "landed" (2026-12-05, 4x in 12 h).
            local = _rev(f"refs/heads/{branch}")
            if head_sha:
                sha = _rev(head_sha)
                if not sha:
                    return {"state": "unresolvable",
                            "reason": f"head_sha {head_sha[:12]} does not resolve here (fetch it); not judging a different ref"}
            else:
                sha = _rev(f"refs/remotes/origin/{branch}") or local
            if not sha:
                return {"state": "unresolvable", "reason": f"neither {branch} nor head_sha resolve"}
            stale = {"local": local, "judged": sha} if local and local != sha else None
            cherry = _git("cherry", base, sha)
            if cherry.returncode != 0:
                return {"state": "unresolvable", "reason": (cherry.stderr or "git cherry failed").strip()[:200]}
            anc = _git("merge-base", "--is-ancestor", sha, base_tip)
            dev_sha = sha if anc.returncode == 0 else base_tip
            if any(ln.startswith("+") for ln in cherry.stdout.splitlines()):
                res = _fallback(sha, base_tip)
            else:
                res = {"state": "landed", "dev_sha": dev_sha, "method": "cherry"}
            if stale:
                res["stale_local_ref"] = stale   # reported, never decided from
            return res
        except (OSError, subprocess.SubprocessError) as exc:
            return {"state": "unresolvable", "reason": str(exc)[:200]}
    return check


_ROLE_RE = re.compile(r"[A-Za-z0-9._:/-]+")
_TOGETHER_RE = re.compile(r"\btogether\b|\btwo branches\b|\b2 branches\b", re.IGNORECASE)
_FEAT_RE = re.compile(r"feat/[A-Za-z0-9._/-]*[A-Za-z0-9_]")


# -- the store: lease + audit + outbox --------------------------------------

def git_in_prod(cwd: Path | str | None = None) -> Callable[[dict[str, Any], str], bool | None]:
    """Real seam for "is this request's delivery inside the prod image at `sha`?" (release_notices.git_contains): ancestry of
    its landed dev sha, then THIS module's landed detector with `sha` as the base (content, for a rebased landing)."""
    def contains(request: dict[str, Any], sha: str) -> bool | None:
        return _sibling("release_notices").git_contains(cwd, landed_check=git_landed_check(cwd, base=sha))(request, sha)
    return contains


class StewardStore:
    """Machine-wide lease, audit log and ship-request outbox.

    Mutations take an exclusive flock on a sibling `.lock` file and replace
    atomically (lease) or append (ndjson), so concurrent sessions never read a
    torn write. Seams: `clock`, `pid_alive`, `resolve_head`, `inline_gate`.
    """

    def __init__(self, root: Path | None = None, *, clock: Callable[[], float] = time.time,
                 pid_alive: Callable[[int | None], bool] = _pid_alive,
                 resolve_head: Callable[[str], str | None] | None = None,
                 default_ttl_s: int | None = None,
                 landed_check: Callable[[str, str | None], dict[str, Any]] | None = None,
                 inline_gate: Callable[[str, str | None, str | None], dict[str, Any]] | None = None,
                 deliverable_check: Callable[[str, str | None, str | None], dict[str, Any]] | None = None,
                 resolve_branch: Callable[[str], dict[str, Any]] | None = None,
                 scoped_check: Callable[[str, str], dict[str, Any]] | None = None,
                 repo_cwd: str | Path | None = None, scoped_deadline_s: float | None = None,
                 progress: Callable[[str], None] | None = None,
                 toolkit_check: Callable[[bool], dict[str, Any]] | None = None,
                 scoped_queue_s: float | None = None, scoped_queues: bool = False,
                 queue_grace_s: float = SCOPED_QUEUE_GRACE_S,
                 filing_checks: Callable[..., list[dict[str, Any]]] | None = None) -> None:
        # The toolkit CHECKOUT this steward runs from vs origin/dev (`toolkit_freshness.ensure_current`; the argument is
        # "fetch + fast-forward it"). Production runs the real one; an explicit-root store (tests) has none unless injected.
        self._toolkit_check = toolkit_check if toolkit_check is not None else (
            (lambda ff: _sibling("toolkit_freshness").ensure_current(fetch=ff)) if root is None else None)
        self.root = Path(root) if root is not None else default_root()
        # Two clocks: QUEUE (waiting for the heavy slot, FIFO through hw_admission) and RUN (holding it). The run budget is the
        # override when one is given (arg or NOCTUS_STEWARD_SCOPED_DEADLINE_S), else it starts at the ceiling and is
        # replaced by the budget derived from gate_budget once the check has selected its suites (`_on_sized`).
        override = scoped_deadline_s if scoped_deadline_s is not None else _scoped_deadline_s()
        self._run_budget_overridden = override is not None
        self.scoped_deadline_s = override if override is not None else SCOPED_RUN_DEFAULT_S
        self.scoped_queue_s = scoped_queue_s if scoped_queue_s is not None else _scoped_queue_s()
        self.queue_grace_s = queue_grace_s
        self._admitted_at: float | None = None
        self.progress = progress if progress is not None else _stderr_progress
        # Same posture as inline_gate/landed_check: production runs the real delivery-contract preflight
        # (`deliverable`) at filing; a store built on an explicit root (tests) skips it unless it injects one.
        self._deliverable_check = deliverable_check if deliverable_check is not None else (
            (lambda b, h, v: deliverable(b, head_sha=h, verdict_ref=v)) if root is None else None)
        self._resolve_branch = resolve_branch if resolve_branch is not None else (
            resolve_branch_name if root is None else None)
        # Items 6-7 (FILING_ITEMS: slice score, AC trace) - the requester-satisfiable checks enqueue also runs, judged
        # at filing. Production runs the real ones; an explicit-root store (tests) skips them unless it injects them.
        # A partial, not a lambda: it forwards every keyword the call site passes (`auto=` was dropped by a lambda once,
        # 2026-12-12, and every filing raised TypeError).
        self._filing_checks = filing_checks if filing_checks is not None else (
            functools.partial(filing_checks_default, cwd=repo_cwd) if root is None else None)
        self.repo_cwd = repo_cwd  # where the landed-by-branch-steward rule reads git (None = the process cwd)
        # `request(run_scoped=True)` runs the CI-parity check (minutes) and files with the ref it mints. Production runs
        # the real one; an explicit-root store (tests) has none unless it injects one - and then REFUSES the flag.
        self._scoped_queues = scoped_queues or (scoped_check is None and root is None)   # a check that queues reports `mark_admitted`
        self._scoped_check = scoped_check if scoped_check is not None else (
            self._parity_check() if root is None else None)
        # Production (root=None -> ~/.noctus) runs the real gate; a store built on an explicit root
        # (tests, tooling) opts out unless it injects one - the gate reads the shared pointer ledger.
        self._inline_gate = inline_gate if inline_gate is not None else (
            None if root is None else (lambda _b, _r, _n: {"applicable": False}))
        # Same posture as inline_gate: production runs the real `git cherry` check; an explicit-root
        # store (tests) reports "pending" (unmeasured) unless it injects one.
        self.landed_check = landed_check if landed_check is not None else (
            git_landed_check() if root is None else (lambda _b, _h: {"state": "pending"}))
        self.clock = clock
        self.pid_alive = pid_alive
        self.resolve_head = resolve_head if resolve_head is not None else _git_resolve_head
        self.default_ttl_s = default_ttl_s if default_ttl_s is not None else default_ttl()

    @property
    def lease_path(self) -> Path:
        return self.root / "release-steward.json"

    @property
    def audit_path(self) -> Path:
        return self.root / "release-steward.ndjson"

    @property
    def outbox_path(self) -> Path:
        return self.root / "ship-requests.ndjson"

    @property
    def roles_path(self) -> Path:
        return self.root / "release-steward-roles.json"

    @contextlib.contextmanager
    def _locked(self, name: str) -> Iterator[None]:
        self.root.mkdir(parents=True, exist_ok=True)
        with open(self.root / f"{name}.lock", "a+") as fh:
            fcntl.flock(fh, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(fh, fcntl.LOCK_UN)

    def audit(self, event: str, **fields: Any) -> None:
        row = {"ts": _iso(self.clock()), "event": event, **fields}
        with self._locked("release-steward-audit"), open(self.audit_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")

    # lease I/O (read-modify-write callers hold the "release-steward" lock)
    def _read_lease(self) -> dict[str, Any] | None:
        try:
            doc = json.loads(self.lease_path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return None
        except (OSError, ValueError):
            return {"corrupt": True}
        return doc if isinstance(doc, dict) and doc.get("session_id") else None

    def _write_lease(self, lease: dict[str, Any] | None) -> None:
        if lease is None:
            with contextlib.suppress(FileNotFoundError):
                self.lease_path.unlink()
            return
        tmp = self.lease_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(lease, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self.lease_path)

    def _state(self, lease: dict[str, Any] | None) -> str:
        if not lease:
            return "none"
        if lease.get("corrupt"):
            return "stale"  # an unreadable lease must not wedge the lane
        ttl = int(lease.get("ttl_s") or self.default_ttl_s)
        if self.clock() - float(lease.get("heartbeat_ts") or 0) > ttl:
            return "stale"
        if not self.pid_alive(lease.get("claude_pid")):
            return "stale"
        return "live"

    def holder(self) -> tuple[dict[str, Any] | None, str]:
        """(lease, state) with state in none|live|stale. Reads need no lock (atomic replace)."""
        lease = self._read_lease()
        return lease, self._state(lease)

    def public_holder(self) -> dict[str, Any] | None:
        lease, state = self.holder()
        if not lease or lease.get("corrupt"):
            return None
        return {
            "session_id": lease.get("session_id"), "session_name": lease.get("session_name"),
            "claimed_at": lease.get("claimed_at"), "heartbeat_at": lease.get("heartbeat_at"),
            "reason": lease.get("reason"), "ttl_s": lease.get("ttl_s"), "state": state,
            "handoff_to": lease.get("handoff_to"),
        }

    # lease actions
    def claim(self, session_id: str, name: str | None = None, reason: str | None = None,
              claude_pid: int | None = None, ttl_s: int | None = None,
              child_session: bool = False) -> dict[str, Any]:
        if not session_id:
            return _err(f"no session identity: run inside a Claude Code session ({SESSION_ENV} unset) "
                        "or pass --steward-session-id")
        now = self.clock()
        with self._locked("release-steward"):
            cur = self._read_lease()
            state = self._state(cur)
            how, previous = "claimed", None
            if state == "live" and cur is not None:
                offer = cur.get("handoff_to") or {}
                accepts_offer = bool(offer) and (offer.get("session_id") == session_id
                                                 or (offer.get("name") and offer.get("name") == name))
                same_process = bool(claude_pid) and cur.get("claude_pid") == claude_pid
                if cur.get("session_id") == session_id:
                    how = "already_steward"
                elif accepts_offer:
                    how, previous = "accepted_handoff", _brief(cur)
                elif same_process:
                    how, previous = "reclaimed_same_process", _brief(cur)
                else:
                    return {"ok": False, "status": "refused_steward_exists", "steward": self.public_holder(),
                            "error": (f"a live steward already holds the lane: {_label(cur)}. Run ListAgents, "
                                      "coordinate with them (SendMessage), and file your delivery with "
                                      f"release_steward action=request. Or ask them to hand off. {KB_POINTER}")}
            elif state == "stale" and cur is not None and not cur.get("corrupt"):
                how, previous = "took_over_stale", _brief(cur)
            keep = how == "already_steward"
            lease = {
                "session_id": session_id,
                "session_name": name or ((cur or {}).get("session_name") if keep else None) or _short(session_id),
                "claimed_at": (cur or {}).get("claimed_at") if keep else _iso(now),
                "heartbeat_at": _iso(now), "heartbeat_ts": now,
                "reason": reason or ((cur or {}).get("reason") if keep else None),
                "claude_pid": claude_pid, "ttl_s": int(ttl_s or (cur or {}).get("ttl_s") or self.default_ttl_s)
                if keep else int(ttl_s or self.default_ttl_s),
                "child_session": bool(child_session),
            }
            self._write_lease(lease)
        self.audit(how, session_id=session_id, name=lease["session_name"], reason=reason, previous=previous)
        out: dict[str, Any] = {
            "ok": True, "status": how, "steward": self.public_holder(),
            "next": ("ANNOUNCE yourself to every peer now: ListAgents, then SendMessage each session "
                     "'I am the release steward; queue deliveries with release_steward action=request slug=<slug> "
                     "and keep building; I reply LANDED <dev sha> / EJECTED <reason> / DEPLOYED'. "
                     "Then RE-MAP ROLES: ask each peer for its role and record it (release_steward action=role "
                     "role=<role> name=<session>; action=roles lists them and flags dead sessions) - session "
                     "names change on reboot, roles do not. Then drain release_steward action=inbox."),
        }
        if child_session:
            out["warning"] = ("this process looks like a dispatched subagent (CLAUDE_CODE_CHILD_SESSION=1); "
                              "the steward must be a leader session - hand off to your leader")
        return out

    def _require_holder(self, session_id: str | None, action: str) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
        cur = self._read_lease()
        state = self._state(cur)
        if state == "live" and cur is not None and session_id and cur.get("session_id") == session_id:
            return cur, None
        who = f"the steward is {_label(cur)}" if state == "live" and cur else "no live steward is elected"
        return None, {"ok": False, "status": "refused_not_steward", "steward": self.public_holder(),
                      "error": f"release_steward action={action} is steward-only; {who}. {KB_POINTER}"}

    def heartbeat(self, session_id: str | None) -> dict[str, Any]:
        with self._locked("release-steward"):
            cur, err = self._require_holder(session_id, "heartbeat")
            if err or cur is None:
                return err or _err("no lease")
            now = self.clock()
            cur["heartbeat_at"], cur["heartbeat_ts"] = _iso(now), now
            self._write_lease(cur)
        return {"ok": True, "status": "heartbeat", "steward": self.public_holder()}

    def release(self, session_id: str | None, note: str | None = None) -> dict[str, Any]:
        with self._locked("release-steward"):
            cur = self._read_lease()
            state = self._state(cur)
            if state == "none":
                return {"ok": True, "status": "no_steward", "steward": None}
            if state == "live" and cur is not None and (not session_id or cur.get("session_id") != session_id):
                return {"ok": False, "status": "refused_not_steward", "steward": self.public_holder(),
                        "error": f"only the steward ({_label(cur)}) can release the lane"}
            self._write_lease(None)
        self.audit("released", session_id=session_id, previous=_brief(cur), note=note, was=state)
        return {"ok": True, "status": "released",
                "next": "tell your peers the lane is open (SendMessage); the next leader claims it."}

    def handoff(self, session_id: str | None, to_session_id: str | None = None,
                to_name: str | None = None, note: str | None = None) -> dict[str, Any]:
        if not to_session_id and not to_name:
            return _err("handoff needs to_session_id and/or to_name")
        with self._locked("release-steward"):
            cur, err = self._require_holder(session_id, "handoff")
            if err or cur is None:
                return err or _err("no lease")
            now = self.clock()
            if to_session_id:
                cur.update(session_id=to_session_id, session_name=to_name or _short(to_session_id),
                           claimed_at=_iso(now), heartbeat_at=_iso(now), heartbeat_ts=now,
                           claude_pid=None, handoff_to=None, reason=note or cur.get("reason"))
                status = "handed_off"
            else:
                cur["handoff_to"] = {"name": to_name, "offered_at": _iso(now)}
                status = "handoff_offered"
            self._write_lease(cur)
        self.audit(status, session_id=session_id, to_session_id=to_session_id, to_name=to_name, note=note)
        nxt = ("the target must run release_steward action=claim to take the lane; you stay steward until they do"
               if status == "handoff_offered" else
               "tell the new steward (SendMessage) and ask it to run release_steward action=claim to bind its process")
        return {"ok": True, "status": status, "steward": self.public_holder(), "next": nxt}

    def touch(self, session_id: str | None) -> None:
        """Best-effort heartbeat (the hook calls it when the steward passes a steward-class call)."""
        with contextlib.suppress(Exception):
            self.heartbeat(session_id)

    # outbox
    def _events(self) -> list[dict[str, Any]]:
        try:
            text = self.outbox_path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return []
        rows: list[dict[str, Any]] = []
        for line in text.splitlines():
            with contextlib.suppress(ValueError):
                row = json.loads(line)
                if isinstance(row, dict):
                    rows.append(row)
        return rows

    def _append_event(self, row: dict[str, Any]) -> None:
        with open(self.outbox_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")

    def requests(self) -> dict[str, dict[str, Any]]:
        """Fold the append-only event log into the current state per slug (latest wins)."""
        state: dict[str, dict[str, Any]] = {}
        for ev in self._events():
            slug = ev.get("slug")
            if not slug:
                continue
            if ev.get("event") == "request":
                cur = state.get(slug)
                same_head = bool(cur) and bool(ev.get("head_sha")) and cur.get("head_sha") == ev.get("head_sha")
                # An auto-reconcile closure is a git-derived GUESS, not the steward's ack: a re-request at the same
                # head is evidence against it and re-opens (the steward's own ack of that head stays authoritative).
                guessed = bool(cur) and cur.get("acked_by") == "auto-reconcile"
                if cur and cur["status"] in _ADVANCED and same_head and not guessed:
                    cur["rerequested_at"] = ev["ts"]  # nothing new to ship
                    continue
                state[slug] = {
                    "slug": slug, "branch": ev.get("branch"), "head_sha": ev.get("head_sha"),
                    "branches": ev.get("branches") or [],
                    "products": ev.get("products") or [], "migrations": bool(ev.get("migrations")),
                    "notes": ev.get("notes"), "verdict_ref": ev.get("verdict_ref"), "requester": ev.get("requester") or {},
                    "requested_at": ev["ts"], "status": "queued_for_steward", "kind": "request",
                    "revision": (cur or {}).get("revision", 0) + 1, "dev_sha": None, "ack_note": None,
                    **({"supersedes": ev["supersedes"]} if ev.get("supersedes") else {}),
                    "requeued": bool(cur and cur["status"] != "queued_for_steward"),
                    # when it FIRST entered the queue: a re-filing while still waiting must not reset the stale clock
                    "queued_since": (cur.get("queued_since") or cur["requested_at"])
                    if cur and cur["status"] == "queued_for_steward" else ev["ts"],
                }
            elif ev.get("event") == "request_refused":
                cur = state.get(slug)
                if cur and cur["status"] in _ADVANCED and bool(ev.get("head_sha")) and cur.get("head_sha") == ev.get("head_sha"):
                    continue  # the same already-advanced head was re-filed: nothing new to refuse
                state[slug] = {
                    "slug": slug, "branch": ev.get("branch"), "head_sha": ev.get("head_sha"),
                    "branches": ev.get("branches") or [], "products": ev.get("products") or [],
                    "migrations": bool(ev.get("migrations")), "notes": ev.get("notes"),
                    "verdict_ref": ev.get("verdict_ref"), "requester": ev.get("requester") or {},
                    "requested_at": ev["ts"], "status": "needs_resync", "kind": "request",
                    "revision": (cur or {}).get("revision", 0) + 1, "dev_sha": None, "ack_note": None,
                    "requeued": False, "needs_resync": {"failing": ev.get("failing") or [], "items": ev.get("items") or []},
                }
            elif ev.get("event") == "ack" and slug in state:
                s = state[slug]
                s["status"], s["acked_at"], s["acked_by"] = ev["outcome"], ev["ts"], ev.get("acked_by")
                if ev.get("dev_sha"):
                    s["dev_sha"] = ev["dev_sha"]
                s["ack_note"] = ev.get("note")
            elif ev.get("event") == "deploy_part" and slug in state:
                # one product of a multi-product request reached prod; `deployed` waits for them all (release_notices)
                got = state[slug].setdefault("deployed_products", [])
                if ev.get("product") and ev["product"] not in got:
                    got.append(ev["product"])
        return state

    def request(self, session_id: str | None, slug: str, *, name: str | None = None,
                branch: str | None = None, head_sha: str | None = None,
                products: list[str] | None = None, migrations: bool = False,
                notes: str | None = None, inline_reason: str | None = None,
                inline_note: str | None = None, branches: list[str] | None = None,
                verdict_ref: str | None = None, run_scoped: bool = False,
                score: dict[str, Any] | None = None, supersedes: str | None = None) -> dict[str, Any]:
        """NON-BLOCKING: file a delivery for the steward and return at once.

        SUPERSEDE (2026-12-14): `supersedes=<older slug>` = this filing replaces an older delivery (a re-filed -v2,
        a split re-cut). Once THIS filing is accepted, the older request is closed as `withdrawn` with the note
        `superseded by <slug>` (and its requester notified) - no separate withdraw/ack, no error. Same authority as
        `withdraw` (the older request's requester or the steward); a refusal is reported under `superseded`, never
        fails the filing. `supersedes=<this slug>` is a no-op: a re-request of the same slug IS its new revision.

        DELIVERY CONTRACT: the filing first runs the read-only `deliverable(branch)` preflight; a branch that
        fails is NOT filed as pending - it is recorded as `needs_resync` (visible in `mine`) and the refusal
        names the failing item(s). No test run starts here: the merge queue's GitHub run judges it. `verdict_ref`
        (optional) = an existing verdict, judged by item 5 when given. Items 6-7 (`FILING_ITEMS`) are the checks the
        steward's enqueue would otherwise refuse late: 6 `slice_scored` (an engineer slice needs its slice-scores row:
        `score=` - the dispatch_log_completion payload - writes a JUDGED row in this call; without it a PROVISIONAL
        row is written automatically from measured data, so nobody has to remember) and 7 `ac_test_trace`.

        Inline-cutoff gate (shadow): an over-cutoff delivery by an inline agent wants an
        ``inline_reason``; its absence is a WARNING naming who to dispatch, never a refusal."""
        slug = (slug or "").strip()
        if not slug or not re.fullmatch(r"[A-Za-z0-9._/-]+", slug):
            return _err("request needs slug=<slug> (the feat/<slug> name; letters, digits, . _ / -)")
        branches = [b.strip() for b in (branches or []) if b and b.strip()]
        if branches and any(not re.fullmatch(r"[A-Za-z0-9._/-]+", b) for b in branches):
            return _err("branches=[...] entries must be branch names (letters, digits, . _ / -)")
        if not branch and not branches and self._resolve_branch is not None:
            res = self._resolve_branch(slug)
            if res.get("error"):
                return _err(res["error"])
            branch = res.get("branch")
        branch = branch or (branches[0] if branches else f"feat/{slug}")
        from tools.noctus.dev import spec_trace  # lazy: spec_trace -> decision_log; keeps this module's import light
        for _b in [branch, *branches]:
            _spike = spec_trace.spike_refusal(_b, "request")
            if _spike:
                return _err(_spike["error"])
        warnings: list[str] = []
        if not branches and notes and (_TOGETHER_RE.search(notes)
                                       or any(f != branch for f in _FEAT_RE.findall(notes))):
            warnings.append("notes suggest a split delivery (together / two branches / a second feat/ name) but "
                            "no branches=[...] was given: a split delivery filed as one branch lands half. "
                            "Re-request with branches=[feat/a, feat/b] (ordered) so the steward merges them "
                            "as ONE train and enqueues once")
        if not head_sha:
            head_sha = self.resolve_head(branch)
            if not head_sha:
                warnings.append(f"could not resolve {branch}'s head; pass head_sha=<sha> so the steward "
                                "enqueues the right commit")
        contract: dict[str, Any] | None = None
        scoped_run: dict[str, Any] | None = None
        # A filing starts NO test run (owner, 2026-12-08): the merge queue's GitHub run on the composed tree is the one CI
        # before dev. `run_scoped=true` stays as an explicit local opt-in.
        if run_scoped:
            # NEVER silently ignored: run it, or refuse with the reason.
            if branches and len(branches) > 1:
                return _err("run_scoped=true is per branch: file each branch of a split delivery with its own run_scoped request "
                            "(a verdict record judges ONE head), or run `release_steward action=deliverable run_scoped=true` per branch")
            if self._scoped_check is None:
                return _err("run_scoped=true: no CI-parity runner is configured on this store (refusing rather than ignoring the flag)")
            full_head = self.resolve_head(branch)
            if not full_head:
                return _err(f"run_scoped=true: cannot resolve {branch}'s head to judge (is the branch local?)")
            head_sha = full_head
            scoped_run = self._run_scoped(branch, full_head)
            if scoped_run.get("verdict_ref"):
                verdict_ref = scoped_run["verdict_ref"]  # green OR red: item 5 resolves the record and judges it
            else:  # UNMEASURED run: no record was minted - needs_resync naming item 5 with the reason
                contract = {"ok": False, "verdict": "needs_resync", "head_sha": full_head, "failing": ["scoped_green"],
                            "items": [{"n": 5, "name": "scoped_green", "ok": False, "detail": scoped_run.get("detail", "")}]}
        if contract is None and self._deliverable_check is not None:
            for b in (branches or [branch]):
                contract = self._deliverable_check(b, head_sha if b == branch else None, verdict_ref)
                if not contract.get("ok") and contract.get("verdict") != "pending_ci":
                    break   # a rider whose run is merely still running does not hide the next rider's verdict
        filing = self._filing_items(slug, branch, branches, head_sha, score, auto=True)
        if filing:
            contract = merge_filing_items(contract, filing, branch, head_sha)
        if contract is not None and contract.get("verdict") == "pending_ci":
            contract = {**contract, "ok": True}  # only item 5 is pending on a running GitHub run: filed, not refused
        if contract is not None and not contract.get("ok"):
            requester = {"session_id": session_id, "name": name or _short(session_id)}
            with self._locked("ship-requests"):
                self._append_event({
                    "ts": _iso(self.clock()), "event": "request_refused", "slug": slug, "branch": branch,
                    "head_sha": contract.get("head_sha") or head_sha, "products": products or [],
                    "migrations": bool(migrations), "notes": notes, "verdict_ref": verdict_ref,
                    "requester": requester, "branches": branches,
                    "failing": contract.get("failing") or [],
                    "items": [{k: i[k] for k in ("n", "name", "ok", "detail")} for i in contract.get("items", [])],
                })
                refused = self.requests()[slug]
            self.audit("request_refused", slug=slug, by=session_id, failing=contract.get("failing"))
            calls = [c for i in contract.get("items", []) if not i.get("ok") for c in i.get("log_completion_calls") or []]
            return {"ok": False, "status": "needs_resync", "request": refused, "deliverable": contract,
                    "failing": contract.get("failing") or [],
                    **({"log_completion_calls": calls,
                        "score_hint": ("item 6: score the slice (dispatch_log_completion, see log_completion_calls) or "
                                       f"re-request with score={{model, q:{{Q1..Q7}}, ...}} to write the row in this call")}
                       if calls else {}),
                    "recurrence": refusal_recurrence_report(contract.get("items") or []),
                    "error": f"{slug}: {deliverable_refusal(contract)}",
                    "next": ("fix the failing item(s) on the branch (you are its steward: the guardian never edits it), "
                             "push, and re-run release_steward action=request. release_steward action=deliverable "
                             f"slug={slug} re-checks read-only without filing.")}
        with self._locked("ship-requests"):
            before = self.requests().get(slug)
            self._append_event({
                "ts": _iso(self.clock()), "event": "request", "slug": slug, "branch": branch,
                "head_sha": head_sha, "products": products or [], "migrations": bool(migrations),
                "notes": notes, "verdict_ref": verdict_ref, "verdict_kind": verdict_kind(verdict_ref),
                "requester": {"session_id": session_id, "name": name or _short(session_id)},
                "branches": branches, **({"supersedes": supersedes.strip()} if (supersedes or "").strip() else {}),
            })
            after = self.requests()[slug]
        superseded = self._supersede(session_id, slug, supersedes) if (supersedes or "").strip() else None
        holder = self.public_holder()
        out: dict[str, Any] = {
            "ok": True, "status": "queued_for_steward", "request": after,
            "deliverable": ({"verdict": contract["verdict"], "items": [{k: i[k] for k in ("n", "name", "ok")} for i in contract["items"]]}
                            if contract else None),
            "scoped": ({"ok": scoped_run.get("ok"), "detail": scoped_run.get("detail"), "verdict_ref": scoped_run.get("verdict_ref")}
                       if scoped_run is not None else None),
            "updated_head": bool(before) and before.get("head_sha") != after.get("head_sha"),
            **({"superseded": superseded} if superseded is not None else {}),
            "steward": holder if holder and holder["state"] == "live" else None,
            "next": "KEEP BUILDING the remaining work; do not wait. release_steward action=mine shows the outcome.",
        }
        if before and before["status"] in _ADVANCED and not after["requeued"]:
            out["status"], out["unchanged"] = before["status"], True
        if out["steward"] is None:
            out["hint"] = ("no live steward yet - your request is safely in the outbox. If you are a LEADER "
                           "session with shipping work, run ListAgents then release_steward action=claim and "
                           "announce it; otherwise carry on, the next steward drains the outbox.")
        gate = self.inline_gate(branch, inline_reason, inline_note)
        if gate.get("applicable"):
            out["inline_cutoff"] = {k: v for k, v in gate.items() if k != "warnings"}
            warnings.extend(gate.get("warnings") or [])
        if warnings:
            out["warnings"] = warnings
        return out

    def landed_by_branch_steward(self, slug: str, branch_hint: str | None, session_id: str | None) -> tuple[bool, str]:
        """May a NON-lease session run `task_branch landed` for `slug`? Under the guardian spec the requester owns its worktree,
        so landed's post-landing tail (pointer, primary FF, worktree cleanup) is the BRANCH STEWARD's. Allowed only when ALL hold:
        the caller is the branch's requester / pointer session / worktree-claim holder, the branch's work is already on
        refs/remotes/origin/dev, and its worktree is clean. Fails closed (any probe error -> not allowed, with the reason)."""
        if not session_id or not slug:
            return False, "no session identity"
        try:
            git = _subprocess_git(self.repo_cwd)
            req = self.requests().get(slug) or {}
            branch = branch_hint or req.get("branch")
            if not branch:
                res = resolve_branch_name(slug, git=git)
                branch = res.get("branch")
            if not branch:
                return False, f"cannot resolve {slug!r} to a branch"
            wt = _worktree_of(git, branch)
            who = None
            if (req.get("requester") or {}).get("session_id") == session_id and (not req.get("branch") or req.get("branch") == branch):
                who = "requester"
            if who is None and wt:
                with contextlib.suppress(Exception):
                    pwg = _sibling("primary_write_guard")
                    rc, gd, _e = git("rev-parse", "--path-format=absolute", "--git-common-dir")
                    primary = os.path.dirname(gd.strip().splitlines()[0]) if rc == 0 and gd.strip() else ""
                    claim = pwg.read_claims(primary).get(session_id) if primary else None
                    if claim and os.path.realpath(str(claim.get("worktree", ""))) == os.path.realpath(wt):
                        who = "worktree claim holder"
            if who is None:
                with contextlib.suppress(Exception):
                    from tools.noctus.dev import branch_pointer as bp
                    ptr = bp._latest_per_branch(bp._read_dev_ledger()).get(branch) or {}
                    if ptr.get("session") == session_id:
                        who = "pointer session"
            if who is None:
                return False, f"{session_id[:12]} is not the branch's requester, pointer session or worktree claim holder for {branch}"
            rc, head, _e = git("rev-parse", "--verify", "--quiet", f"refs/heads/{branch}^{{commit}}")
            if rc != 0:
                return False, f"{branch} does not exist locally"
            state = git_landed_check(self.repo_cwd, base="refs/remotes/origin/dev")(branch, head.strip()).get("state")
            if state != "landed":
                return False, f"{branch}'s work is not on origin/dev yet (landed-check: {state}); the guardian runs landed after the queue lands it"
            if wt:
                rc, out, _e = git("--no-optional-locks", "status", "--porcelain", cwd=wt)
                if rc != 0:
                    return False, f"cannot read the worktree status of {wt}"
                _benign, real = _sibling("_benign_stash").classify_porcelain(out or "")
                if real:
                    return False, f"the worktree {wt} is dirty ({', '.join(real[:4])})"
            return True, f"{who} of {branch}, already on origin/dev, clean"
        except Exception as exc:  # noqa: BLE001 - fail closed, say why
            return False, f"could not verify ({type(exc).__name__}: {str(exc)[:120]})"

    def _parity_check(self) -> Callable[[str, str], dict[str, Any]]:
        return export_ci_parity_check(slot_wait_s=self.scoped_queue_s, progress=self.progress,
                                      on_admitted=self.mark_admitted, on_sized=self.size_run_budget)

    def mark_admitted(self) -> None:
        """The scoped check got the heavy slot: the QUEUE clock stops and the RUN clock starts."""
        self._admitted_at = time.monotonic()

    def size_run_budget(self, derived_s: float) -> None:
        """The check selected its suites: size the run budget from gate_budget's per-stage / per-suite costs (an explicit
        NOCTUS_STEWARD_SCOPED_DEADLINE_S override always wins)."""
        if not self._run_budget_overridden:
            self.scoped_deadline_s = max(float(derived_s), 1.0)

    def _budget_exhausted(self, phase: str, spent_s: float, started: float) -> dict[str, Any]:
        """UNMEASURED naming WHICH budget ran out, how much was spent, and when to retry; nothing is filed."""
        total = int(time.monotonic() - started)
        if phase == "queue":
            return {"ok": False, "timed_out": True, "budget_exhausted": "queue", "retry_after_s": SCOPED_RETRY_AFTER_QUEUE_S,
                    "detail": f"UNMEASURED: the QUEUE budget ran out - {int(spent_s)}s of {int(self.scoped_queue_s)}s waiting for the "
                              f"machine-wide heavy slot ({SCOPED_QUEUE_ENV} overrides); the run never started, nothing was judged and "
                              f"nothing was filed. Retry after ~{SCOPED_RETRY_AFTER_QUEUE_S}s (the queue is FIFO)"}
        return {"ok": False, "timed_out": True, "budget_exhausted": "run", "retry_after_s": SCOPED_RETRY_AFTER_RUN_S,
                "detail": f"UNMEASURED: the RUN budget ran out - {int(spent_s)}s of the {int(self.scoped_deadline_s)}s wall-clock "
                          f"deadline spent running after the slot was granted ({total}s since the request; "
                          f"{SCOPED_DEADLINE_ENV} overrides); nothing was filed. Retry after ~{SCOPED_RETRY_AFTER_RUN_S}s on a quieter machine"}

    def _run_scoped(self, branch: str, head: str) -> dict[str, Any]:
        """Run the scoped check under TWO wall-clock budgets with a progress line every minute: QUEUE (waiting for the
        machine-wide heavy slot, `scoped_queue_s`, default 3h) and RUN (once admitted, `scoped_deadline_s`). A check that
        does not report admission (an injected runner) is in the RUN phase from the start. A runner that raises or
        overruns yields an UNMEASURED result naming the budget that ran out, without a verdict_ref (the request is then
        refused loudly, never filed on nothing). The runner's own subprocess stages carry their per-stage budgets."""
        out: list[dict[str, Any]] = []
        err: list[BaseException] = []

        def work() -> None:
            try:
                out.append(self._scoped_check(branch, head))  # type: ignore[misc]
            except BaseException as exc:  # noqa: BLE001 - surfaced as UNMEASURED below
                err.append(exc)

        t = threading.Thread(target=work, name=f"scoped-{branch}", daemon=True)
        started = time.monotonic()
        self._admitted_at = None if self._scoped_queues else started
        self.progress(f"scoped check for {branch}@{head[:9]} started (CI-blocking keepers + real-tree tests + touched suites; "
                      f"queue budget {int(self.scoped_queue_s)}s, run budget {int(self.scoped_deadline_s)}s)")
        t.start()
        last_progress, announced = started, False
        while t.is_alive():
            now = time.monotonic()
            adm = self._admitted_at
            if adm is None:
                left = self.scoped_queue_s + self.queue_grace_s - (now - started)
                if left <= 0:
                    return self._budget_exhausted("queue", now - started, started)
            else:
                if not announced and adm > started and self._scoped_queues:
                    announced = True
                    self.progress(f"scoped check for {branch} got the heavy slot after {int(adm - started)}s queued; "
                                  f"running ({int(self.scoped_deadline_s)}s run budget)")
                left = self.scoped_deadline_s - (now - adm)
                if left <= 0:
                    return self._budget_exhausted("run", now - adm, started)
            t.join(min(left, SCOPED_TICK_S))
            if t.is_alive() and time.monotonic() - last_progress >= SCOPED_PROGRESS_EVERY_S:
                last_progress = time.monotonic()
                self.progress(f"scoped check for {branch} still {'running' if self._admitted_at is not None else 'queued'} "
                              f"({int(last_progress - started)}s elapsed)")
        if err:
            return {"ok": False, "detail": f"UNMEASURED: scoped check crashed: {type(err[0]).__name__}: {str(err[0])[:200]}"}
        res = out[0] if out else {"ok": False, "detail": "UNMEASURED: scoped check returned nothing"}
        self.progress(f"scoped check for {branch} finished in {int(time.monotonic() - started)}s "
                      f"({'green' if res.get('ok') else 'not green'})")
        return res

    def check_deliverable(self, slug: str | None = None, branch: str | None = None, head_sha: str | None = None,
                          verdict_ref: str | None = None, run_scoped: bool = False) -> dict[str, Any]:
        """READ-ONLY, open to every session: run the delivery contract on a branch without filing anything.
        The branch steward uses it to pre-check; the guardian re-runs it before it enqueues. A filed
        request for `slug` supplies the branch, the pinned head and the verdict_ref unless overridden."""
        slug = (slug or "").strip() or None
        req = self.requests().get(slug) if slug else None
        if not branch and req:
            branch = req.get("branch")
        if not branch and slug:
            res = (self._resolve_branch or (lambda s: {"branch": f"feat/{s}"}))(slug)
            if res.get("error"):
                return _err(res["error"])
            branch = res.get("branch")
        if not branch:
            return _err("deliverable needs slug=<slug> or branch=<branch>")
        # Head is pinned ONLY when the caller passes it. Otherwise judge the branch's CURRENT tip: a stored request head
        # that the branch has since moved past is a NOTE ("head moved since filing"), never a failure - and a stored
        # verdict is reused only when it judged this very tip.
        notes: list[str] = []
        tip = self.resolve_head(branch) if self.resolve_head else None
        stored_head = (req or {}).get("head_sha")
        if stored_head and tip and not tip.startswith(stored_head) and not stored_head.startswith(tip):
            notes.append(f"head moved since filing: the request recorded {stored_head[:9]}, {branch} is now at {tip[:9]} "
                         "(judging the current tip)")
        if not verdict_ref:
            stored_ref = ((req or {}).get("verdict_ref") or "").strip()
            m = _VERDICT_REF_RE.match(stored_ref)
            rec = read_verdict(self.root / VERDICT_STORE_NAME, m.group(1)) if m else None
            if stored_ref and tip and rec is not None and rec.get("head") != tip:
                notes.append(f"stored verdict {stored_ref} judged {str(rec.get('head'))[:9]}, not the current tip "
                             f"{tip[:9]}: not reused (re-run run_scoped=true)")
            elif stored_ref:
                verdict_ref = stored_ref
        if run_scoped:  # minutes: judge the head the way CI does (CI-blocking keepers + real-tree tests, env-scrubbed)
            res = deliverable(branch, head_sha=head_sha, verdict_ref=verdict_ref, scoped_check=export_ci_parity_check(
                slot_wait_s=self.scoped_queue_s, progress=self.progress))
        else:
            check = self._deliverable_check or (lambda b, h, v: deliverable(b, head_sha=h, verdict_ref=v))
            res = check(branch, head_sha, verdict_ref)
        filing = self._filing_items(slug or _sibling("slice_score_gate").branch_slug(branch), branch, [],
                                    head_sha or res.get("head_sha"), None, auto=False)
        if filing:
            res = merge_filing_items(res, filing, branch, head_sha)
        recurrence = refusal_recurrence_report(res.get("items") or []) if not res.get("ok") else []
        return {"ok": True, "status": res.get("verdict", "needs_resync"), "deliverable": res,
                "failing": res.get("failing") or [], "notes": notes, "recurrence": recurrence,
                "next": ("deliverable: the guardian can enqueue (pure push)" if res.get("ok")
                         else "needs_resync: the branch steward fixes the failing item(s) on the branch, pushes, re-requests")}

    def _filing_items(self, slug: str, branch: str, branches: list[str], head: str | None,
                      score: dict[str, Any] | None, *, auto: bool = False) -> list[dict[str, Any]]:
        """Items 6-7 for every branch of the delivery (a split delivery: each rider judged on its own slug; `score=`
        applies to the request's own branch). `auto=True` (the filing, never the read-only `deliverable`): an
        unscored engineer slice gets its PROVISIONAL row written here. [] when this store runs no filing checks."""
        if self._filing_checks is None:
            return []
        out: list[dict[str, Any]] = []
        for b in (branches or [branch]):
            own = b == branch
            h = head if own else (self.resolve_head(b) if self.resolve_head else None)
            sl = slug if own else _sibling("slice_score_gate").branch_slug(b)
            items = self._filing_checks(sl, b, h, score if own else None, auto=auto)
            if len(branches) > 1:
                items = [{**i, "detail": f"{b}: {i['detail']}"} for i in items]
            out.extend(items)
        return out

    def inline_gate(self, branch: str, inline_reason: str | None, inline_note: str | None) -> dict[str, Any]:
        """Injectable seam (tests assign ``store.inline_gate``): the real gate looks up the branch's
        pointer and measures its delivery. Never raises - a failure is a warning."""
        if self._inline_gate is not None:
            return self._inline_gate(branch, inline_reason, inline_note)
        try:
            from tools.noctus.dev import branch_pointer as bp
            from tools.noctus.dev import orchestrator_inline_cutoff as oic
            pointer = bp._latest_per_branch(bp._read_dev_ledger()).get(branch)
            return oic.gate_delivery(branch, pointer=pointer, inline_reason=inline_reason,
                                     inline_note=inline_note, root=Path(__file__).resolve().parents[5])
        except Exception as exc:  # noqa: BLE001 - shadow gate: loud, never a refusal
            return {"applicable": True, "warnings": [f"inline cutoff unmeasured: {exc}"]}

    def auto_reconcile(self) -> list[dict[str, Any]]:
        """Ack `landed` every open request whose head is already in origin/dev (the SAME `_partition` judgement as
        `reconcile`, so no second landed-detector). Runs at the top of every read path (inbox/status/mine) and the
        watch tick, so a done task never waits for the steward to remember. Needs no lease: the fact is derived from
        git, the ack is attributed `acked_by=auto-reconcile` and counted in the steward ndjson (`auto_reconcile`).
        Idempotent (a landed row is closed and never re-judged); `uncertain`/`unresolvable` rows are never acked."""
        open_rows = [r for r in self.requests().values() if r["status"] in _OPEN_STATUSES]
        if not open_rows:
            return []
        try:
            _todo, landed, _unres, _unsure = self._partition(sorted(open_rows, key=lambda r: r["requested_at"]))
        except Exception as exc:  # noqa: BLE001 - loud, never blocks a read path
            self.audit("auto_reconcile_error", error=str(exc)[:200])
            return []
        done: list[dict[str, Any]] = []
        notices = _sibling("release_notices")
        for r in landed:
            # the outcome AND its notice come from the one function (a silent `landed` was the 2026-12-09 failure)
            after = notices.record_outcome(
                self, r["slug"], "landed", dev_sha=r["landed_detected"], acked_by="auto-reconcile",
                note=f"auto-reconciled: already in origin/dev ({r['method']})",
                only_if=lambda cur: cur["status"] in _OPEN_STATUSES)
            if after is not None:
                done.append(r)
        if done:
            self.audit("auto_reconcile", count=len(done), slugs=[r["slug"] for r in done],
                       methods={r["slug"]: r["method"] for r in done})
        return done

    def mine(self, session_id: str | None, include_done: bool = False) -> dict[str, Any]:
        self.auto_reconcile()
        rows = [r for r in self.requests().values() if r["requester"].get("session_id") == session_id]
        if not include_done:
            rows = [r for r in rows if r["status"] not in ("deployed", "withdrawn")]
        ni = [n for n in self.needs_info() if n["state"] in ("open", "expired")
              and n["addressed_to"].get("session_id") == session_id]
        return {"ok": True, "status": "mine", "requests": sorted(rows, key=lambda r: r["requested_at"]),
                "needs_info": ni}

    def _classify(self, r: dict[str, Any]) -> dict[str, Any]:
        """landed | pending | unresolvable for one request (a train is landed only when ALL its branches are)."""
        names = r.get("branches") or [r.get("branch") or f"feat/{r['slug']}"]
        results = []
        for b in names:
            try:
                results.append(self.landed_check(b, r.get("head_sha") if len(names) == 1 else None))
            except Exception as exc:  # noqa: BLE001 - a failed probe is surfaced, never read as "landed"
                results.append({"state": "unresolvable", "reason": str(exc)[:200]})
        states = [x.get("state") for x in results]
        if "unresolvable" in states:
            return {"state": "unresolvable", "reason": next(x.get("reason") for x in results
                                                            if x.get("state") == "unresolvable")}
        if "uncertain" in states:
            return {"state": "uncertain", "evidence": [x.get("evidence") for x in results if x.get("state") == "uncertain"]}
        if all(st == "landed" for st in states):
            return {"state": "landed", "dev_sha": results[-1].get("dev_sha"),
                    "method": "+".join(sorted({str(x.get("method") or "cherry") for x in results}))}
        return {"state": "pending"}

    def _partition(self, pending: list[dict[str, Any]]) -> tuple[list, list, list, list]:
        todo, landed, unres, unsure = [], [], [], []
        for r in pending:
            c = self._classify(r)
            if c["state"] == "landed":
                landed.append({**r, "landed_detected": c.get("dev_sha") or "origin/dev",
                               "method": c.get("method") or "cherry"})
            else:
                todo.append(r)
                if c["state"] == "unresolvable":
                    unres.append({**r, "unresolvable_reason": c.get("reason")})
                elif c["state"] == "uncertain":
                    unsure.append({**r, "evidence": c.get("evidence")})
        return todo, landed, unres, unsure

    def stale_unenqueued(self) -> dict[str, Any]:
        """Requests `queued_for_steward` past the stale threshold (`release_notices.flag_stale`): top-level in `inbox` and
        `status` so no filtered view hides them, and the steward's Stop hook refuses while any exists. Each read with
        rows writes ONE audit row (`stale_unenqueued`: count + newly stale), the per-drain telemetry."""
        mod = _sibling("release_notices")
        after_s = mod.stale_filing_after_s()
        lease = self._read_lease() or {}
        rows = mod.flag_stale(self, steward_session=lease.get("session_id"), after_s=after_s, telemetry=_stale_filing_event)
        if rows:
            self.audit("stale_unenqueued", count=len(rows), newly=sum(1 for r in rows if r.get("newly_stale")),
                       slugs=[r["slug"] for r in rows], max_age_min=max((r["age_min"] or 0) for r in rows))
        return {"rows": rows, "after_min": round(after_s / 60, 1)}

    def _stale_next(self, stale: dict[str, Any]) -> str:
        rows = stale["rows"]
        return (f"STALE: {len(rows)} request(s) queued over {stale['after_min']} min and never enqueued "
                f"({', '.join(r['slug'] for r in rows)}): enqueue each, or ask/decision with a reason "
                "(stale_unenqueued[].fix); the steward's Stop hook refuses to end the turn until they are clear | ")

    def _auto_cut_held(self) -> dict[str, Any] | None:
        """The range the risk-judged cut is holding (`auto_cut.py` writes `auto-cut-state.json` beside the lease). A plain
        JSON read on purpose: importing `auto_cut` here would pull it into the guardian-protected set (release_steward is a root)."""
        try:
            held = json.loads((self.root / "auto-cut-state.json").read_text(encoding="utf-8")).get("held")
            return held if isinstance(held, dict) and held.get("line") else None
        except (OSError, ValueError, AttributeError):
            return None

    def inbox(self, include_done: bool = False) -> dict[str, Any]:
        auto_acked = self.auto_reconcile()
        stale = self.stale_unenqueued()
        rows = list(self.requests().values())
        open_rows = sorted((r for r in rows if r["status"] in _OPEN_STATUSES), key=lambda r: r["requested_at"])
        todo, already_landed, unresolvable, uncertain = self._partition(open_rows)
        # only never-enqueued requests drain; an `enqueued`/`ejected` row not yet in dev is the queue's, not the inbox's
        pending = [r for r in todo if r["status"] == "queued_for_steward"]
        unresolvable = [r for r in unresolvable if r["status"] == "queued_for_steward"]
        shown = sorted(rows, key=lambda r: r["requested_at"]) if include_done else pending
        grouped: dict[str, list[str]] = {}
        for r in shown:
            grouped.setdefault(r["requester"].get("name") or _short(r["requester"].get("session_id")), []).append(r["slug"])
        drain: list[str] = []
        for r in pending:
            if len(r.get("branches") or []) > 1:
                names = ",".join(b.removeprefix("feat/") for b in r["branches"])
                drain.append(f"task_branch action=train slug=train-{r['slug']} slugs=[{names}] confirm=True")
                drain.append(f"task_branch action=enqueue slug=train-{r['slug']} confirm=True")
                self.audit("train_drain", slug=r["slug"], branches=r["branches"])
            else:
                drain.append(f"task_branch action=enqueue slug={r['slug']} confirm=True")
        decided = {d["slug"] for d in self.decisions()}
        threads = [n for n in self.needs_info() if n["state"] in ("answered", "expired") and n["slug"] not in decided]
        escalate = [n for n in threads if n["state"] == "expired" and n.get("owner_fallback")]
        out: dict[str, Any] = {
            "ok": True, "status": "inbox", "pending": len(pending),
            "stale_unenqueued": stale["rows"], "stale_after_min": stale["after_min"], "by_requester": grouped,
            "needs_info": threads, "escalate_to_owner": escalate,
            "requests": shown, "already_landed": already_landed, "unresolvable": unresolvable,
            "auto_reconciled": [{"slug": r["slug"], "dev_sha": r["landed_detected"], "method": r["method"]} for r in auto_acked],
            "uncertain": uncertain,
            "drain": drain,
            "next": ("drain ALL pending in one pass (enqueue each so riders batch in the merge queue; a multi-branch "
                     "delivery is ONE train then ONE enqueue), ack each "
                     "as enqueued, ack landed/ejected as they resolve (deployed/deploy_failed are written by deploy_image itself). "
                     "Every outcome queues its own notice: send it at once, one per event, never batched "
                     "(action=notices)") if pending else "inbox empty",
        }
        held = self._auto_cut_held()
        if held:  # the risk-judged cut (auto_cut.py) holds a range for the owner: one line, here and in the owner digest
            out["auto_cut_held"] = held["line"]
            out["next"] += f" | {held['line']}"
        if auto_acked:
            out["next"] += (f" | AUTO-RECONCILED {len(auto_acked)} request(s) already in origin/dev as landed "
                            f"({', '.join(r['slug'] for r in auto_acked)}): each has a queued LANDED notice (action=notices)")
        if already_landed:
            out["next"] += (f" | {len(already_landed)} request(s) are ALREADY in origin/dev (method per row: cherry|post_image|range_diff): ack them "
                            "landed in one call with release_steward action=reconcile confirm=True")
        if uncertain:
            out["next"] = (f"UNCERTAIN: {len(uncertain)} request(s) are PARTIALLY in origin/dev (see `uncertain[].evidence`: "
                           "matched/unmatched files) - NEVER auto-acked; decide by hand (ask the requester / diff the "
                           "unmatched files) | ") + out["next"]
            self.audit("reconcile_uncertain", slugs=[r["slug"] for r in uncertain])
        if any(n["state"] == "answered" for n in threads):
            out["next"] += " | needs_info ANSWERED (see needs_info[]): read the answer, then act or action=decision"
        if escalate:
            out["next"] += (f" | escalate_to_owner: {len(escalate)} needs_info expired with no position "
                            f"({', '.join(n['id'] for n in escalate)}) - tell the owner; nothing was sent for you")
            self.audit("needs_info_escalate", ids=[n["id"] for n in escalate])
        if unresolvable:
            out["next"] += (f" | {len(unresolvable)} request(s) could not be resolved to a branch/sha: "
                            "ask the requester to re-request with head_sha=")
        if stale["rows"]:
            out["next"] = self._stale_next(stale) + out["next"]
        return out

    def reconcile(self, session_id: str | None, confirm: bool = False) -> dict[str, Any]:
        """Ack every request whose commits are already in origin/dev as `landed` (steward-only)."""
        with self._locked("release-steward"):
            _cur, err = self._require_holder(session_id, "reconcile")
        if err:
            return err
        open_rows = [r for r in self.requests().values() if r["status"] in _OPEN_STATUSES]
        _todo, landed, _unres, uncertain = self._partition(sorted(open_rows, key=lambda r: r["requested_at"]))
        slugs = [r["slug"] for r in landed]
        if not confirm:
            return {"ok": True, "status": "planned", "would_ack": slugs,
                    "methods": {r["slug"]: r["method"] for r in landed},
                    "uncertain": [{"slug": r["slug"], "evidence": r["evidence"]} for r in uncertain],
                    "next": "re-run with confirm=True to ack them landed" if slugs else "nothing already landed"}
        for r in landed:
            self.ack(session_id, r["slug"], "landed", dev_sha=r["landed_detected"], note=f"reconciled: already in origin/dev ({r['method']})")
        if slugs:
            self.audit("reconcile", session_id=session_id, slugs=slugs,
                       methods={r["slug"]: r["method"] for r in landed})
        return {"ok": True, "status": "reconciled", "acked": slugs,
                "uncertain": [{"slug": r["slug"], "evidence": r["evidence"]} for r in uncertain],
                "next": "each requester has a queued LANDED notice (release_steward action=notices)" if slugs else "nothing already landed"}

    # roles (durable ROLE -> session map: names change on reboot, roles do not)
    def _read_roles(self) -> dict[str, dict[str, Any]]:
        try:
            doc = json.loads(self.roles_path.read_text(encoding="utf-8"))
        except (FileNotFoundError, OSError, ValueError):
            return {}
        return doc if isinstance(doc, dict) else {}

    def _write_roles(self, roles: dict[str, dict[str, Any]]) -> None:
        tmp = self.roles_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(roles, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self.roles_path)

    def _role_state(self, row: dict[str, Any]) -> str:
        if self.clock() - float(row.get("heartbeat_ts") or 0) > self.default_ttl_s:
            return "stale"
        if not self.pid_alive(row.get("claude_pid")):
            return "stale"
        return "live"

    def role_set(self, session_id: str | None, role: str, name: str | None = None,
                 claude_pid: int | None = None, to_session_id: str | None = None) -> dict[str, Any]:
        role = (role or "").strip()
        if not role or not _ROLE_RE.fullmatch(role):
            return _err("role needs role=<role> (letters, digits, . _ : / -), e.g. agents | products/sw | "
                        "assistant | branch-steward:<branch>")
        if role == "dev-steward":
            return _err("dev-steward is derived from the steward lease (release_steward action=claim), not settable")
        if role.startswith("branch-steward:") and not role.split(":", 1)[1]:
            return _err("branch-steward needs a branch: role=branch-steward:<branch>")
        target = to_session_id or session_id
        if not target:
            return _err(f"no session identity ({SESSION_ENV} unset)")
        other = bool(to_session_id) and to_session_id != session_id
        if other:
            with self._locked("release-steward"):
                _cur, err = self._require_holder(session_id, "role (for another session)")
            if err:
                return err
        now = self.clock()
        row = {"session_id": target, "name": name or _short(target), "set_at": _iso(now), "heartbeat_ts": now,
               "set_by": session_id, "claude_pid": None if other else claude_pid}
        with self._locked("release-steward-roles"):
            roles = self._read_roles()
            previous = roles.get(role)
            roles[role] = row
            self._write_roles(roles)
        self.audit("role_set", role=role, session_id=target, name=row["name"], set_by=session_id,
                   previous=(previous or {}).get("name"))
        return {"ok": True, "status": "role_set", "role": {**row, "state": "live"}}

    def role_clear(self, session_id: str | None, role: str) -> dict[str, Any]:
        with self._locked("release-steward-roles"):
            roles = self._read_roles()
            row = roles.get(role)
            if row is None:
                return _err(f"no role {role!r} is registered")
            if row.get("session_id") != session_id:
                with self._locked("release-steward"):
                    _cur, err = self._require_holder(session_id, "role clear (someone else's)")
                if err:
                    return err
            roles.pop(role)
            self._write_roles(roles)
        self.audit("role_clear", role=role, session_id=session_id, was=row.get("name"))
        return {"ok": True, "status": "role_cleared", "role": role}

    # Refreshed between release_steward calls by scripts/hooks/claude-guard-session-heartbeat.py (SessionStart +
    # UserPromptSubmit; advisory, throttled, own-role-only).
    def role_touch(self, session_id: str | None, claude_pid: int | None = None) -> None:
        """Best-effort liveness refresh of the roles this session holds (every action calls it): the heartbeat
        and, when the caller's pid is known, the pid (a restart changes it; a stale pid must not read as dead)."""
        if not session_id:
            return
        with contextlib.suppress(Exception), self._locked("release-steward-roles"):
            roles = self._read_roles()
            hit = False
            for row in roles.values():
                if row.get("session_id") == session_id:
                    row["heartbeat_ts"], hit = self.clock(), True
                    if claude_pid:  # the caller's own pid, for a row that names the caller's session
                        row["claude_pid"] = claude_pid
            if hit:
                self._write_roles(roles)

    def session_state(self, session_id: str | None) -> str:
        """`live` | `dead` | `unknown` for a session, from the steward registry (role rows + the lease).

        `dead` is the claim that lets someone else's worktree be removed, so it needs BOTH signals: the recorded
        process is gone AND the heartbeat is older than the TTL (every action refreshes both - `role_touch` also
        re-records the caller's pid, which changes across /clear or a restart). A fresh heartbeat or a live pid
        is `live`. A stale heartbeat with no recorded pid is `unknown` (no evidence either way), and so is no
        record at all - callers that must not act on someone else's work treat `unknown` as live."""
        if not session_id:
            return "unknown"
        rows = [r for r in self._read_roles().values() if r.get("session_id") == session_id]
        lease = self._read_lease()
        if lease and lease.get("session_id") == session_id and not lease.get("corrupt"):
            rows.append(lease)
        if not rows:
            return "unknown"
        now, all_dead = self.clock(), True
        for r in rows:
            ttl = int(r.get("ttl_s") or self.default_ttl_s)
            if now - float(r.get("heartbeat_ts") or 0) <= ttl:
                return "live"
            pid = r.get("claude_pid")
            if pid and self.pid_alive(pid):
                return "live"
            if not pid:
                all_dead = False
        return "dead" if all_dead else "unknown"

    def roles(self) -> dict[str, Any]:
        out: dict[str, dict[str, Any]] = {}
        stale: list[str] = []
        lease, state = self.holder()
        if lease and not lease.get("corrupt"):
            out["dev-steward"] = {"session_id": lease.get("session_id"), "name": lease.get("session_name"),
                                  "derived": True, "state": state}
            if state != "live":
                stale.append("dev-steward")
        for role, row in sorted(self._read_roles().items()):
            st = self._role_state(row)
            out[role] = {**{k: v for k, v in row.items() if k != "heartbeat_ts"}, "state": st}
            if st != "live":
                stale.append(role)
        return {"ok": True, "status": "roles", "roles": out, "stale_roles": stale,
                "next": ("stale roles: the session is gone - ask who took it over (ListAgents) and re-map with "
                         "release_steward action=role") if stale else "all mapped roles live"}

    def ack(self, session_id: str | None, slug: str, outcome: str, dev_sha: str | None = None,
            note: str | None = None, prod_sha: str | None = None) -> dict[str, Any]:
        if outcome not in OUTCOMES:
            return _err(f"outcome must be one of {'|'.join(OUTCOMES)}")
        if outcome in ("deployed", "deploy_failed") and not (prod_sha or "").strip():
            return _err(f"outcome={outcome} needs prod_sha=<the prod revision> (the notice tells the requester which sha is live; "
                        "read it from noctus.dev.deploy_verify, never leave it empty)")
        if outcome in ("withdrawn", "needs_resync") and not (note or "").strip():
            return _err(f"outcome={outcome} needs notes=<the reason> (MCP notes= or reason=; CLI --steward-notes or "
                        "--steward-reason)")
        with self._locked("release-steward"):
            _cur, err = self._require_holder(session_id, "ack")
        if err:
            return err
        notices = _sibling("release_notices")
        after = notices.record_outcome(self, slug, outcome, dev_sha=dev_sha, note=note, acked_by=session_id,
                                       prod_sha=(prod_sha or "").strip() or None)
        if after is None:
            return _err(f"no request for slug {slug!r} in the outbox")
        self.touch(session_id)
        queued = [n for n in notices.NoticeQueue(self.root, self.clock).unsent() if n["slug"] == slug]
        line = queued[-1]["text"] if queued else f"{outcome.upper()} {slug}"
        return {"ok": True, "status": f"acked_{outcome}", "request": after, "notice": queued[-1] if queued else None,
                "next": (f"the notice for {after['requester'].get('name')} is queued and the Stop hook will not let you end the "
                         f"turn until it is sent: SendMessage it `{line}`, then release_steward action=notices op=sent slug={slug}")}

    def notices(self, session_id: str | None, op: str | None = None, slug: str | None = None, outcome: str | None = None,
                after_h: float | None = None, *, contains: Callable[[dict[str, Any], str], bool | None] | None = None,
                prod_revision: Callable[[str], str | None] | None = None) -> dict[str, Any]:
        """The notice queue (release_notices): `list` (default; what is owed + the latency telemetry) | `sent` slug=<slug|*>
        [outcome=] (the steward SendMessaged the requester: clears the Stop-hook block) | `audit` (the backstop: landed with
        products, prod image already holds it, no `deployed` row)."""
        mod = _sibling("release_notices")
        q = mod.NoticeQueue(self.root, self.clock)
        op = op or "list"
        if op == "list":
            owed = q.unsent()
            return {"ok": True, "status": "notices", "unsent": [{"id": n["id"], "to": n["requester"], "send": n["text"]} for n in owed],
                    "telemetry": q.latency_report(),
                    "next": ("SendMessage each `send` line to its `to` session (ListAgents maps session_id to the live peer; an offline "
                             "requester is told by its own hook on its next prompt), then action=notices op=sent slug=<slug>")
                    if owed else "no notice owed"}
        if op == "sent":
            if not slug:
                return _err("op=sent needs slug=<slug> (or slug='*' for every owed notice)")
            ids = [n["id"] for n in q.unsent() if slug in ("*", n["slug"]) and (not outcome or n["outcome"] == outcome)]
            done = q.mark("sent", ids, by=session_id)
            return {"ok": True, "status": "notices_sent", "marked": done,
                    "next": "queue clear" if not q.unsent() else f"{len(q.unsent())} notice(s) still owed"}
        if op == "audit":
            if contains is None:
                contains = git_in_prod(self.repo_cwd)
            if prod_revision is None:
                try:
                    from tools.noctus.dev import _deploy_ledger  # the package form: it has relative imports
                    text, _err_ = _deploy_ledger.read_rows_text()
                except Exception as exc:  # noqa: BLE001 - loud: an unreadable ledger is `unmeasured`, never a pass
                    return _err(f"audit unmeasured: the deploys ledger could not be read ({type(exc).__name__}: {exc})"[:300])
                prod_revision = mod.prod_revision_from_ledger(text)
            res = mod.deploy_audit(self, prod_revision=prod_revision, contains=contains,
                                   after_h=(after_h if after_h is not None else mod.AUDIT_AFTER_H))
            return {"ok": res["ok"], "status": "notices_audit_clean" if res["ok"] else "notices_audit_overdue", **res,
                    "telemetry": q.latency_report()}
        return _err("op must be list|sent|audit")

    def _supersede(self, session_id: str | None, slug: str, old: str | None) -> dict[str, Any]:
        """Close `old` because the accepted filing `slug` replaces it (see `request`). Never raises, never fails the filing."""
        old = (old or "").strip()
        if old == slug:
            return {"slug": old, "status": "revision",
                    "note": "a re-request of the same slug IS its new revision (latest head wins); nothing else to close"}
        cur = self.requests().get(old)
        if cur is None:
            return {"slug": old, "status": "not_found", "note": f"no request for {old!r} in the outbox: nothing to close"}
        if cur["status"] in _CLOSED:
            return {"slug": old, "status": f"already_{cur['status']}", "note": "already closed: left as it is"}
        with self._locked("release-steward"):
            _l, not_steward = self._require_holder(session_id, "supersede")
        if not session_id or ((cur.get("requester") or {}).get("session_id") != session_id and not_steward):
            return {"slug": old, "status": "refused_not_requester",
                    "note": f"only {old!r}'s requester or the steward may supersede it; ask them to withdraw it"}
        after = _sibling("release_notices").record_outcome(
            self, old, "withdrawn", note=f"superseded by {slug}", acked_by=session_id,
            only_if=lambda c: c["status"] not in _CLOSED)
        if after is None:
            return {"slug": old, "status": "unchanged", "note": "closed concurrently"}
        self.audit("supersede", slug=old, by=session_id, was=cur["status"], superseded_by=slug)
        return {"slug": old, "status": "superseded", "was": cur["status"], "superseded_by": slug}

    def withdraw(self, session_id: str | None, slug: str, note: str | None = None) -> dict[str, Any]:
        """The requesting session (or the steward) takes a request back; it leaves pending/drain."""
        with self._locked("ship-requests"):
            cur = self.requests().get(slug)
            if cur is None:
                return _err(f"no request for slug {slug!r} in the outbox")
            with self._locked("release-steward"):
                _l, not_steward = self._require_holder(session_id, "withdraw")
            if not session_id or (cur["requester"].get("session_id") != session_id and not_steward):
                return {"ok": False, "status": "refused_not_requester", "steward": self.public_holder(),
                        "error": f"only the requesting session or the steward may withdraw {slug!r}. {KB_POINTER}"}
            if cur["status"] == "withdrawn":
                return {"ok": True, "status": "withdrawn", "unchanged": True, "request": cur}
        # the outcome AND its notice come from the one function (flock does not nest: it re-takes the outbox lock itself)
        after = _sibling("release_notices").record_outcome(
            self, slug, "withdrawn", note=(note or "").strip() or "withdrawn by requester", acked_by=session_id,
            only_if=lambda c: c["status"] != "withdrawn")
        if after is None:
            return {"ok": True, "status": "withdrawn", "unchanged": True, "request": self.requests().get(slug)}
        self.audit("withdraw", slug=slug, by=session_id, was=cur["status"], note=after["ack_note"])
        return {"ok": True, "status": "withdrawn", "request": after,
                "next": "nothing more to do; request the slug again to re-open it as a new revision"}

    # -- steward<->requester exchange records (append-only, same outbox) --------
    def _kind_events(self, kind: str) -> list[dict[str, Any]]:
        return [e for e in self._events() if e.get("event") == kind]

    def decisions(self, slug: str | None = None) -> list[dict[str, Any]]:
        return [{**e, "kind": "decision"} for e in self._kind_events("decision") if slug in (None, e.get("slug"))]

    def needs_info(self, slug: str | None = None) -> list[dict[str, Any]]:
        """Fold needs_info + position rows into threads: open | answered | expired (answered wins)."""
        positions = self._kind_events("position")
        now = self.clock()
        out = []
        for e in self._kind_events("needs_info"):
            if slug not in (None, e.get("slug")):
                continue
            ans = next((p for p in positions if p.get("ref") == e["id"]), None)
            expired = now >= float(e.get("deadline_epoch") or 0)
            out.append({**e, "kind": "needs_info",
                        "state": "answered" if ans else ("expired" if expired else "open"),
                        "answer": ans.get("text") if ans else None, "answered_by": ans.get("by") if ans else None})
        return out

    def ask(self, session_id: str | None, slug: str, question: str, addressed_to: str | None = None,
            deadline_min: float | None = None) -> dict[str, Any]:
        """Steward-only: ONE bounded question about a slug (kind=needs_info)."""
        with self._locked("release-steward"):
            _cur, err = self._require_holder(session_id, "needs_info")
        if err:
            return err
        question = (question or "").strip()
        if not question:
            return _err("needs_info needs question=<one bounded question>")
        with self._locked("ship-requests"):
            req = self.requests().get(slug)
            if req is None:
                return _err(f"no request for slug {slug!r} in the outbox")
            target: dict[str, Any] = {"role": None, "session_id": req["requester"].get("session_id")}
            warn = None
            if addressed_to:
                row = self._read_roles().get(addressed_to)
                if addressed_to == "dev-steward":
                    row = self._read_lease()
                if row and row.get("session_id"):
                    target = {"role": addressed_to, "session_id": row["session_id"]}
                else:
                    warn = f"role {addressed_to!r} is not registered; addressed to the requester session instead"
            now = self.clock()
            minutes = float(deadline_min) if deadline_min else NEEDS_INFO_DEFAULT_MIN
            n = len(self._kind_events("needs_info")) + 1
            row = {"ts": _iso(now), "event": "needs_info", "id": f"ni-{n}", "slug": slug, "question": question,
                   "addressed_to": target, "asked_by": session_id, "deadline_ts": _iso(now + minutes * 60),
                   "deadline_epoch": now + minutes * 60, "owner_fallback": True}
            self._append_event(row)
        self.audit("needs_info", id=row["id"], slug=slug, by=session_id, addressed_to=target)
        out = {"ok": True, "status": "needs_info_asked", "needs_info": {**row, "kind": "needs_info", "state": "open"},
               "next": f"SendMessage the addressee: needs_info {row['id']} on {slug} (answer: action=position ref={row['id']})"}
        if warn:
            out["warnings"] = [warn]
        return out

    def position(self, session_id: str | None, slug: str, text: str, ref: str | None = None) -> dict[str, Any]:
        """A requester's answer to a needs_info, or any session's stance on a slug (kind=position)."""
        text = (text or "").strip()
        if not text:
            return _err("position needs notes=<your answer or stance>")
        if not session_id:
            return _err(f"no session identity ({SESSION_ENV} unset)")
        with self._locked("ship-requests"):
            if self.requests().get(slug) is None:
                return _err(f"no request for slug {slug!r} in the outbox")
            if ref is None:  # default: the latest unanswered needs_info on this slug addressed to me
                mine = [n for n in self.needs_info(slug) if n["state"] != "answered"
                        and n["addressed_to"].get("session_id") == session_id]
                ref = mine[-1]["id"] if mine else None
            elif not any(n["id"] == ref and n["slug"] == slug for n in self.needs_info()):
                return _err(f"no needs_info {ref!r} on slug {slug!r}")
            row = {"ts": _iso(self.clock()), "event": "position", "slug": slug, "ref": ref, "text": text, "by": session_id}
            self._append_event(row)
        self.audit("position", slug=slug, ref=ref, by=session_id)
        return {"ok": True, "status": "position_recorded", "position": {**row, "kind": "position"},
                "next": "KEEP BUILDING; the steward reads this from its inbox"}

    def decide(self, session_id: str | None, slug: str, text: str) -> dict[str, Any]:
        """Steward-only: the final call on a slug (kind=decision). Does not change the request's status."""
        with self._locked("release-steward"):
            _cur, err = self._require_holder(session_id, "decision")
        if err:
            return err
        text = (text or "").strip()
        if not text:
            return _err("decision needs notes=<the call>")
        with self._locked("ship-requests"):
            if self.requests().get(slug) is None:
                return _err(f"no request for slug {slug!r} in the outbox")
            row = {"ts": _iso(self.clock()), "event": "decision", "slug": slug, "text": text, "decided_by": session_id}
            self._append_event(row)
        self.audit("decision", slug=slug, by=session_id)
        return {"ok": True, "status": "decision_recorded", "decision": {**row, "kind": "decision"},
                "next": f"SendMessage the requester: DECISION on {slug}: {text}"}

    def status(self, session_id: str | None) -> dict[str, Any]:
        auto_acked = self.auto_reconcile()
        stale = self.stale_unenqueued()
        lease, state = self.holder()
        reqs = list(self.requests().values())
        queued = [r for r in reqs if r["status"] == "queued_for_steward"]
        _todo, landed, unres, unsure = self._partition([r for r in reqs if r["status"] in _OPEN_STATUSES])
        unres = [r for r in unres if r["status"] == "queued_for_steward"]
        roles = self.roles()
        return {
            "ok": True, "status": "status", "state": state, "steward": self.public_holder(),
            "stale_unenqueued": stale["rows"], "stale_after_min": stale["after_min"],
            "i_am_steward": bool(lease and state == "live" and session_id and lease.get("session_id") == session_id),
            "session_id": session_id, "ttl_default_s": self.default_ttl_s,
            "roles": roles["roles"], "stale_roles": roles["stale_roles"],
            "outbox": {"pending": len(queued) - sum(1 for r in landed if r["status"] == "queued_for_steward"),
                       "already_landed": len(landed), "auto_reconciled": len(auto_acked),
                       "unresolvable": len(unres), "uncertain": len(unsure),
                       "enqueued": sum(1 for r in reqs if r["status"] == "enqueued")},
            "mine": self.mine(session_id)["requests"],
            "next": (self._stale_next(stale) if stale["rows"] else "") + (
                    ("no live steward: ListAgents; the leader with shipping work claims + announces; everyone "
                     "else files deliveries with action=request and keeps building") if state != "live" else
                    "file deliveries with action=request; the steward drains the outbox"),
        }


# -- classification: what is a steward-class call? --------------------------

@dataclass(frozen=True)
class Gated:
    kind: str
    slug: str | None = None
    branch: str | None = None


def tool_key(tool_name: str) -> str | None:
    """Canonical dotted name for an MCP tool_name or an already-dotted one."""
    if tool_name in _MCP_NAMES:
        return _MCP_NAMES[tool_name]
    return tool_name if tool_name.startswith("noctus.") else None


def classify_tool(tool_name: str, tool_input: dict[str, Any] | None) -> Gated | None:
    """Is this MCP call (with these arguments) steward-only? Reads and dry-runs: None."""
    key = tool_key(tool_name)
    args = tool_input or {}
    if key is None or key == "noctus.dev.release_steward":
        return None
    confirm = bool(args.get("confirm", False))
    if key == "noctus.dev.task_branch":
        action = args.get("action") or "status"
        return (Gated(f"task_branch {action}", args.get("slug"), args.get("branch"))
                if action in _TASK_BRANCH_GATED and confirm else None)
    if key == "noctus.dev.release":
        stage = args.get("stage") or "status"
        return Gated(f"release {stage}") if stage in _RELEASE_GATED and confirm else None
    if key == "noctus.dev.record_applied_migrations":
        return Gated("record_applied_migrations")  # always a write (it pushes + files a delivery to dev)
    if key == "noctus.dev.supabase_breaker":
        # F11b (2026-11-10): re-arming/tripping the prod Supabase breaker - incl. the fleet key that stops every
        # product's background workers - is a prod mutation. Applied = guardian-only; status and plans stay open. The
        # urgent single-product case keeps the platform-admin route (AAL2), which already refuses source=fleet.
        action = args.get("action") or "status"
        return Gated(f"supabase_breaker {action}") if action in {"rearm", "trip"} and confirm else None
    if key in {"noctus.dev.deploy_pull", "noctus.dev.deploy_image", "noctus.dev.migrate_product", "noctus.vps.recreate"}:
        return Gated(key.removeprefix("noctus.").replace(".", " ")) if confirm else None
    return None


def _sibling(name: str):
    """Load a sibling guard module (works as a package member and when this file is loaded by path)."""
    mod = sys.modules.get(f"noc_{name}")
    if mod is not None:
        return mod
    path = Path(__file__).resolve().parent / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"noc_{name}", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


_OVERRIDE_INLINE = re.compile(rf"(?:^|[\s;&|(]){OVERRIDE_ENV}=('[^']*'|\"[^\"]*\"|[^\s;&|)]*)")
#: cli.py flag -> (allowed values or None, its confirm flag, label)
_CLI_GATES: dict[str, tuple[set[str] | None, str, str]] = {
    "--task-branch": (_TASK_BRANCH_GATED, "--task-branch-confirm", "task_branch"),
    "--release": (_RELEASE_GATED, "--release-confirm", "release"),
    "--deploy-pull": (None, "--deploy-confirm", "deploy_pull"),
    "--deploy-image": (None, "--deploy-image-confirm", "deploy_image"),
    "--migrate-product": (None, "--migrate-product-confirm", "migrate_product"),
    # F11b P1-3: the breaker's CLI is a bare switch; the action lives in its own flag (see _CLI_GATE_VALUE_FLAG)
    "--supabase-breaker": ({"rearm", "trip"}, "--supabase-breaker-confirm", "supabase_breaker"),
    # the inbox auto-drain pass enqueues + acks (steward_autodrain.py re-checks the lease itself)
    "--steward-feed": ({"autodrain"}, "--feed-confirm", "steward_feed_autodrain"),
}
#: gates whose gated VALUE is carried by a separate flag instead of the gate flag itself
_CLI_GATE_VALUE_FLAG = {"--supabase-breaker": "--supabase-breaker-action"}
#: every flag a CLI gate reads - an abbreviation of any of them is judged as the flag itself (argparse accepts
#: unambiguous prefixes unless allow_abbrev=False: `--deploy-image-conf` ran as --deploy-image-confirm, ungated,
#: 2026-11-10; cli.py now refuses abbreviations, and this backstop covers a checkout with an older cli.py)
_CLI_GATE_FLAGS = ({f for f in _CLI_GATES} | {c for _a, c, _l in _CLI_GATES.values()}
                   | set(_CLI_GATE_VALUE_FLAG.values()))


def _gate_flag_names(flag: str) -> set[str]:
    """`flag` itself when it is a gate flag, else every gate flag it abbreviates (over-gating is the safe side)."""
    if flag in _CLI_GATE_FLAGS or len(flag) < 4:
        return {flag}
    return {k for k in _CLI_GATE_FLAGS if k.startswith(flag)} or {flag}
_GIT_FLAGS_WITH_OPERAND = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"}
_PUSH_FLAGS_WITH_OPERAND = {"-o", "--push-option", "--repo", "--receive-pack", "--exec"}


def _push_dst(refspec: str) -> str:
    spec = refspec.lstrip("+")
    dst = spec.rsplit(":", 1)[1] if ":" in spec else spec
    return dst.removeprefix("refs/heads/")


def _remote_url(remote: str, cwd: str | None) -> str | None:
    """The URL a push to `remote` goes to: a URL/path as given, a remote NAME via `git remote get-url` in `cwd`."""
    if "/" in remote or ":" in remote:
        return remote
    try:
        r = subprocess.run(["git", "remote", "get-url", remote], cwd=cwd or None, capture_output=True, text=True,
                           timeout=10, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    return r.stdout.strip() or None


def _repo_identity(url: str | None) -> str | None:
    """`owner/name` of a git URL (https, ssh or scp-like), lowercased; None when it is not owner/name-shaped."""
    if not url:
        return None
    m = re.search(r"[:/]([^/:]+)/([^/:]+?)(?:\.git)?/?$", url.strip())
    return f"{m.group(1)}/{m.group(2)}".lower() if m else None


def push_remote_is_foreign(remote: str | None, cwd: str | None) -> bool:
    """True only when a push PROVABLY targets another repository than this one (e.g. the owner's private backup
    repo, whose branch is also called `main`). Anything unresolvable is NOT foreign, so it stays gated (fail closed).
    2026-12-10: the guard read `git push -u origin main` inside ~/.noctusai/private as noctusai's `main`."""
    if not remote:
        return False
    theirs = _repo_identity(_remote_url(remote, cwd))
    ours = _repo_identity(_remote_url("origin", _git_toplevel(Path(__file__).resolve().parent)))
    return bool(theirs and ours and theirs != ours)


def _git_push_gate(args: list[str], cwd: str | None = None,
                   foreign_remote: Callable[[str | None, str | None], bool] = push_remote_is_foreign) -> Gated | None:
    i = 0
    while i < len(args):  # find the subcommand, skipping git's global flags
        if args[i] == "-C" and i + 1 < len(args):  # `git -C <dir> push` runs in <dir>
            cwd = os.path.join(cwd or "", os.path.expanduser(args[i + 1]))
            i += 2
        elif args[i] in _GIT_FLAGS_WITH_OPERAND:
            i += 2
        elif args[i].startswith("-"):
            i += 1
        else:
            break
    if i >= len(args) or args[i] != "push":
        return None
    rest = args[i + 1:]
    if any(a in {"-n", "--dry-run"} for a in rest):
        return None
    if any(a in {"--all", "--mirror"} for a in rest):
        return Gated("git push --all/--mirror (includes dev)")
    pos: list[str] = []
    j = 0
    while j < len(rest):
        if rest[j] in _PUSH_FLAGS_WITH_OPERAND:
            j += 2
            continue
        if not rest[j].startswith("-"):
            pos.append(rest[j])
        j += 1
    for spec in pos[1:]:  # pos[0] is the remote
        dst = _push_dst(spec)
        if dst in PROTECTED_BRANCHES or dst.startswith(QUEUE_PREFIX):
            if foreign_remote(pos[0], cwd):  # another repository's `main` is not ours to steward
                return None
            return Gated(f"git push -> {dst}")
    return None


def _cli_gate(words: list[str]) -> Gated | None:
    if not any(os.path.basename(w) == "cli.py" for w in words[:4]):
        return None
    vals: dict[str, str | None] = {}
    flags: set[str] = set()
    value_flags = set(_CLI_GATE_VALUE_FLAG.values())
    for idx, w in enumerate(words):
        if not w.startswith("--"):
            continue
        raw, eq, val = w.partition("=")
        for flag in _gate_flag_names(raw):
            flags.add(flag)
            if flag in _CLI_GATES or flag in value_flags:
                nxt = words[idx + 1] if idx + 1 < len(words) else None
                vals[flag] = val if eq else (nxt if nxt and not nxt.startswith("--") else None)
    for flag, (allowed, confirm_flag, label) in _CLI_GATES.items():
        value_flag = _CLI_GATE_VALUE_FLAG.get(flag)
        if value_flag is not None and flag in flags:
            vals[flag] = vals.get(value_flag)
        if flag in vals and confirm_flag in flags and (allowed is None or vals[flag] in allowed):
            if flag == "--task-branch":  # carry the slug/branch so `landed` can be judged per branch (branch-steward rule)
                extra = {}
                for w in words:
                    k, eq, v = w.partition("=")
                    if k in ("--task-branch-slug", "--task-branch-branch") and eq:
                        extra[k] = v
                for idx, w in enumerate(words[:-1]):
                    if w in ("--task-branch-slug", "--task-branch-branch") and not words[idx + 1].startswith("--"):
                        extra[w] = words[idx + 1]
                return Gated(f"{label} {vals[flag]}", extra.get("--task-branch-slug"), extra.get("--task-branch-branch"))
            return Gated(f"{label} {vals[flag]}" if allowed else label)
    return None


def _scan_segments(command: str, found: list[Gated], depth: int = 0, state: dict[str, str] | None = None,
                   foreign_remote: Callable[[str | None, str | None], bool] = push_remote_is_foreign) -> None:
    """`state["cwd"]` carries the last `cd <dir>` across segments, so a push is judged in the repo it runs in."""
    h = _sibling("heavy_run_guard")
    state = {} if state is None else state
    for seg in h._segments(command):
        words, _env = h._strip_prefix(seg)
        if not words:
            continue
        cmd = os.path.basename(words[0])
        if cmd == "cd" and len(words) > 1:
            state["cwd"] = os.path.join(state.get("cwd", ""), os.path.expanduser(words[1]))
            continue
        if cmd in h._SHELLS and depth < 3 and "-c" in words:
            idx = words.index("-c")
            if idx + 1 < len(words):
                _scan_segments(words[idx + 1], found, depth + 1, state, foreign_remote)
            continue
        hit = (_git_push_gate(words[1:], state.get("cwd"), foreign_remote) if cmd == "git" else _cli_gate(words))
        if hit:
            found.append(hit)


def classify_bash(command: str, *,
                  foreign_remote: Callable[[str | None, str | None], bool] = push_remote_is_foreign) -> Gated | None:
    """First steward-class action in a Bash command, else None (false positives are the failure to avoid)."""
    if not command.strip():
        return None
    h = _sibling("heavy_run_guard")
    found: list[Gated] = []
    text, bodies = h._split_heredocs(command)
    try:
        state: dict[str, str] = {}
        for chunk in h._chunks(text):
            _scan_segments(chunk, found, state=state, foreign_remote=foreign_remote)
        for feeder, body in bodies:
            if h._feeds_a_shell(feeder):
                for chunk in h._chunks(body):
                    _scan_segments(chunk, found, state=dict(state), foreign_remote=foreign_remote)
    except ValueError:
        # unparseable: refuse only when the dangerous words are plainly there
        if re.search(r"git\s+push\b.*\b(dev|main|prod|mq/)", text) or re.search(
                r"--(task-branch[ =](enqueue|integrate|landed)|release[ =](bless|promote|backmerge)).*-confirm", text):
            found.append(Gated("unparseable steward-class command"))
    return found[0] if found else None


def is_claim_call(tool_name: str, tool_input: dict[str, Any] | None) -> bool:
    if tool_key(tool_name) == "noctus.dev.release_steward":
        return (tool_input or {}).get("action") == "claim"
    if tool_name == "Bash":
        return bool(re.search(r"--release-steward[ =]claim\b", (tool_input or {}).get("command") or ""))
    return False


# -- the ONE decision (hook end AND tool end) --------------------------------

def _override_reason(command: str | None, env: dict[str, str]) -> str:
    if command:
        for m in _OVERRIDE_INLINE.finditer(command):
            val = m.group(1).strip("'\"").strip()
            if val:
                return val
    return (env.get(OVERRIDE_ENV) or "").strip()


def decide_call(gated: Gated, session_id: str | None, *, store: StewardStore,
                env: dict[str, str] | None = None, command: str | None = None) -> dict[str, Any] | None:
    """None = allow; else `{"reason", "status": "refused_not_steward", "steward": ...}`."""
    env = env if env is not None else dict(os.environ)
    lease, state = store.holder()
    if state == "live" and lease and session_id and lease.get("session_id") == session_id:
        store.touch(session_id)
        return None
    branch_steward_note = ""
    if gated.kind == "task_branch landed" and gated.slug and session_id:
        ok, why = store.landed_by_branch_steward(gated.slug, gated.branch, session_id)
        if ok:
            store.audit("landed_by_branch_steward", session_id=session_id, slug=gated.slug, via=why)
            return None
        branch_steward_note = (" `landed` is the BRANCH STEWARD's post-landing tail once its work is on origin/dev, its worktree is "
                               f"clean and it is the branch's requester / pointer session / claim holder - not allowed here: {why}.")
    override = _override_reason(command, env)
    short_note = ""
    if override:
        if len(override) >= OVERRIDE_MIN_CHARS:
            store.audit("override", session_id=session_id, action=gated.kind, reason=override,
                        steward=_brief(lease) if state == "live" else None)
            sys.stderr.write(f"[noc-guard:release-steward] override accepted ({gated.kind}): {override!r}\n")
            return None
        short_note = f" {OVERRIDE_ENV} needs a written reason of at least {OVERRIDE_MIN_CHARS} chars (got {len(override)})."
    ask = REQUEST_CMD.replace("<slug>", gated.slug or "<slug>")
    escape = f"Override (recorded): prefix {OVERRIDE_ENV}=<reason of 10+ chars>.{short_note}"
    if state == "live" and lease:
        reason = (f"{gated.kind} is steward-only: ONE elected session handles CI queueing AND deploy, and that is "
                  f"{_label(lease)} - not you. Gated is not blocked: {ask}. "
                  f"Reads and dry-runs stay open.{branch_steward_note} {escape} {KB_POINTER}")
    else:
        why = "the previous steward's lease is stale" if state == "stale" else "no release steward is elected"
        reason = (f"{gated.kind} is steward-only and {why}. Run ListAgents and `release_steward action=status`; if you "
                  "are a LEADER session (interactive, top-level, not a dispatched subagent) with shipping work and no "
                  "other leader holds the lane, run `release_steward action=claim` and announce it to every peer with "
                  f"SendMessage. Otherwise {ask}.{branch_steward_note} {escape} {KB_POINTER}")
    return {"reason": reason, "status": "refused_not_steward", "steward": store.public_holder()}


def decide(payload: dict[str, Any], *, store: StewardStore | None = None,
           env: dict[str, str] | None = None) -> dict[str, Any] | None:
    """The PreToolUse verdict for one hook payload (None = allow)."""
    tool_name = payload.get("tool_name") or ""
    tool_input = payload.get("tool_input") or {}
    if not isinstance(tool_input, dict):
        return None
    env = env if env is not None else dict(os.environ)
    store = store or StewardStore()
    command = tool_input.get("command") if tool_name == "Bash" else None
    if is_claim_call(tool_name, tool_input) and payload.get("agent_id"):
        return {"reason": ("the release steward must be a LEADER session (interactive, top-level), never a "
                           "dispatched subagent - ask your leader to claim; its subagents act under its lease. "
                           f"{KB_POINTER}"), "status": "refused_subagent_claim", "steward": store.public_holder()}
    gated = classify_bash(command or "") if tool_name == "Bash" else classify_tool(tool_name, tool_input)
    if gated is None:
        return None
    return decide_call(gated, payload.get("session_id"), store=store, env=env, command=command)


def tool_refusal(tool_name: str, args: dict[str, Any], *, store: StewardStore | None = None,
                 env: dict[str, str] | None = None) -> dict[str, Any] | None:
    """Backstop at the MCP tool layer: the same decision, identity from the server's own env.

    Returns a tool-result dict (`ok: False, status: 'refused_not_steward'`) or None. A caller with
    NO session identity (CI, ops script, non-Claude client) is outside the steward protocol:
    allowed, but audited as `unattributed` - never silent.
    """
    gated = classify_tool(tool_name, args)
    if gated is None:
        return None
    env = env if env is not None else dict(os.environ)
    store = store or StewardStore()
    session_id = env.get(SESSION_ENV)
    if not session_id:
        store.audit("unattributed", action=gated.kind)
        return None
    verdict = decide_call(gated, session_id, store=store, env=env)
    if verdict is None:
        return None
    return {"ok": False, "status": "refused_not_steward", "exit_code": 1,
            "error": verdict["reason"], "steward": verdict["steward"]}


# -- the delivery contract: deliverable(branch) -----------------------------
#
# ONE read-only preflight (ratified guardian spec, 2026-11-10; KB § PATTERNS/devops/
# release-steward.md § Delivery contract). `request` runs it at filing, the guardian
# runs it again before it enqueues, and `task_branch enqueue` is then a PURE PUSH.
# It is the reason the guardian never has to edit, rebase, merge or renumber a
# delivery branch: a branch that fails goes BACK to its branch steward as
# `needs_resync`, naming the item.
#
# Read-only by construction: every git call goes through `_ReadOnlyGit` (a
# subcommand allowlist: no checkout/merge/rebase/commit/add/push, `worktree`
# only as `list`), `status` is run with --no-optional-locks (a plain `git
# status` refreshes the index of the worktree it reads), and the trial merge
# runs with its cwd INSIDE the git dir (merge drivers drop `.merge_file_*`
# scratch files in the process cwd). The only state it touches: `fetch` updates
# the remote-tracking refs of `origin/<dev>`, and `merge-tree` writes loose
# objects to the object database - never a work tree, an index, HEAD or a branch.

DELIVERABLE_ITEMS = ("head_pushed_clean", "merge_buildable", "migrations_free", "derived_current", "scoped_green",
                     "guide_cochange")
#: item number of `guide_cochange` (6-7 are the FILING_ITEMS, added later at filing time)
GUIDE_ITEM_N = 8
#: Requester-satisfiable checks task_branch enqueue ALSO runs (its backstop), evaluated at FILING time so the requester
#: hears them while it still owns the branch, never the steward later (shift-left, 2026-12-11): 6 = the slice-score
#: gate (`slice_score_gate`, the SAME resolver enqueue uses), 7 = the AC <-> test trace (`spec_trace.trace`).
FILING_ITEMS = ("slice_scored", "ac_test_trace")
BRANCH_PREFIXES = ("feat/", "fix/", "docs/", "chore/", "refactor/", "test/", "perf/", "ci/", "build/", "style/")
_READONLY_GIT = frozenset({"rev-parse", "ls-remote", "merge-base", "merge-tree", "rev-list", "diff", "log",
                           "ls-tree", "status", "worktree", "fetch", "cat-file", "show", "for-each-ref", "check-attr",
                           "grep"})
GitFn = Callable[..., "tuple[int, str, str]"]

#: Derived artifacts a delivery must carry up to date AT its head. Each is regenerated in `--check`
#: mode against an EXPORT of the head tree (never the branch's worktree). `{python}`/`{tree}` are
#: filled in; a non-zero exit = stale. Mirrors what the pre-commit hook / integrate regenerate
#: (propagate is deliberately absent: the hook runs it only when the seed is staged).
#: kb-counts is deliberately ABSENT too (2026-11-18, class `deliverable:derived_current:...-kb-counts`, 24x/6
#: sessions/14d): counts are a pure function of the WHOLE tree and dev moves constantly, so a branch head is
#: stale by definition - checking it there judges the wrong tree. The merge queue regenerates them on the
#: COMPOSED tree (`merge_queue.regen_and_commit_counts`, `[mq-kb-counts-regen]`), the merge driver resolves
#: count-only conflicts, and test.yml fails any mq-candidate/dev/main/prod run whose counts are stale.
#: KB § PATTERNS/common/auto-generated-merge-drivers.md
DERIVED_ARTIFACTS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("project-history", ("{python}", "{tree}/mcp/noctusai/cli.py", "--render-project-history", "--check", "--worktree-path", "{tree}")),
    ("promotions-index", ("{python}", "{tree}/mcp/noctusai/cli.py", "--gen-promotions-index", "--check", "--worktree-path", "{tree}")),
)


def _git_toplevel(cwd: str | Path | None) -> str | None:
    """The repository toplevel for `cwd` (None = the process cwd), or None outside a repository. Path arguments to
    git (`ls-tree <tree> <dir>/`, `archive`) are cwd-RELATIVE: from a subdirectory they silently match nothing or
    only that subdirectory, so every deliverable git call runs here (2026-11-10, the MCP fresh-subprocess cwd)."""
    try:
        r = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, timeout=30,
                           check=False, cwd=str(cwd) if cwd else None)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.strip() or None if r.returncode == 0 else None


def _subprocess_git(base_cwd: str | Path | None = None, timeout: int = 120) -> GitFn:
    base_cwd = _git_toplevel(base_cwd) or base_cwd

    def git(*args: str, cwd: str | Path | None = None) -> tuple[int, str, str]:
        try:
            r = subprocess.run(["git", *args], capture_output=True, text=True, timeout=timeout, check=False,
                               cwd=str(cwd or base_cwd) if (cwd or base_cwd) else None)
        except (OSError, subprocess.SubprocessError) as exc:
            return 127, "", f"git {args[:1]} failed to run: {exc}"
        return r.returncode, r.stdout or "", r.stderr or ""
    return git


class _ReadOnlyGit:
    """Wraps a git seam so `deliverable` is structurally unable to mutate a work tree."""

    def __init__(self, git: GitFn) -> None:
        self._git = git

    def __call__(self, *args: str, cwd: str | Path | None = None) -> tuple[int, str, str]:
        rest = [a for a in args if a != "--no-optional-locks" and not a.startswith("--attr-source=")]
        sub = rest[0] if rest else ""
        if sub not in _READONLY_GIT:
            raise ValueError(f"deliverable is read-only: git {sub!r} is not allowed ({sorted(_READONLY_GIT)})")
        if sub == "worktree" and rest[1:2] != ["list"]:
            raise ValueError("deliverable is read-only: only `git worktree list` is allowed")
        return self._git(*args, cwd=cwd)


def trial_merge_tree(git: GitFn, *args: str, attr_tree: str | None = None) -> tuple[int, str, str]:
    """`git merge-tree --write-tree <args>` run with cwd INSIDE the git dir, attributes taken from `attr_tree`.

    Why the cwd: when a merge driver runs it creates `.merge_file_*` scratch files in the PROCESS cwd; a work
    tree as cwd gets littered (2026-11-09: the primary, blamed on whichever session ran next). A cwd inside
    the git dir is a bare context. When the git dir cannot be resolved the probe is SKIPPED (rc 2).

    Why `attr_tree`: a bare context has no work tree and no index, so NOTHING reads `.gitattributes` - not
    `merge=union`, not the registered drivers (kb-counts, lgpd-warnings, gate-inventory) - and every append-only
    ledger or counts block becomes a text conflict. That forced "0 commits behind dev" (the livelock). Pass the
    tip of DEV and the attributes (and so the drivers) are read from dev's tree via `--attr-source`. Never pass the
    head: a branch must not be able to declare its own conflict away (`*.x merge=union`). The merge drivers then
    run with cwd = the git dir; `scripts/hooks/merge-kb-counts.sh` resolves the toolkit from the common dir."""
    rc, gd, _e = git("rev-parse", "--path-format=absolute", "--git-common-dir")
    gitdir = gd.strip().splitlines()[0] if rc == 0 and gd.strip() else ""
    if not gitdir or not os.path.isabs(gitdir):
        return 2, "", "git dir unresolved; trial merge skipped"
    pre = (f"--attr-source={attr_tree}",) if attr_tree else ()
    return git(*pre, "merge-tree", "--write-tree", *args, cwd=gitdir)


#: merge drivers the composed-tree probe can run in-process (the drivers' PURE cores), by the attribute value
#: `.gitattributes` gives the path. `git merge-tree` never runs an external driver, so without this a path with one is
#: reported as a conflict that a real `git merge` (and the queue) resolve - a false needs_resync (3+ times, 2026-11).
_DRIVER_RESOLVERS = ("gate-inventory", "ledger-render")


def _driver_merge(driver: str, rel: str, base: str, ours: str, theirs: str, root: str) -> tuple[str | None, str]:
    """`(merged text | None, note)`: None = the driver would exit 10 (a real conflict) or cannot derive it."""
    if driver == "gate-inventory":
        text, conflicted, notes = _sibling("gate_alignment").merge_inventory(base, ours, theirs)
        return (None if conflicted else text), "; ".join(notes)[:200]
    import tempfile
    with tempfile.TemporaryDirectory(prefix="noc-driver-") as d:
        files = []
        for name, body in (("base", base), ("ours", ours), ("theirs", theirs)):
            (Path(d) / name).write_text(body, encoding="utf-8")
            files.append(Path(d) / name)
        text, notes = _sibling("ledger_render_merge").merge_render(rel, *files, root=Path(root))
        return text, "; ".join(notes)[:200]


def _write_tree_with(gitdir: str, tree: str, entries: list[tuple[str, str, str]]) -> tuple[str | None, str]:
    """`tree` with `(mode, text, path)` entries replaced, through a throwaway index (nothing of the caller's is touched)."""
    import tempfile
    with tempfile.TemporaryDirectory(prefix="noc-idx-") as d:
        env = {**os.environ, "GIT_INDEX_FILE": str(Path(d) / "index")}

        def run(*args: str, stdin: str | None = None) -> tuple[int, str]:
            r = subprocess.run(["git", *args], cwd=gitdir, env=env, input=stdin, capture_output=True, text=True,
                               timeout=120, check=False)
            return r.returncode, (r.stdout if r.returncode == 0 else r.stderr).strip()
        rc, out = run("read-tree", tree)
        for mode, text, path in entries:
            if rc != 0:
                break
            rc, blob = run("hash-object", "-w", "--stdin", stdin=text)
            if rc != 0:
                return None, blob[:160]
            rc, out = run("update-index", "--add", "--cacheinfo", f"{mode},{blob},{path}")
        if rc != 0:
            return None, out[:160]
        rc, out = run("write-tree")
        return (out, "") if rc == 0 else (None, out[:160])


def compose_merge(git: GitFn, base_ref: str, head: str, *, attr_tree: str | None = None,
                  write_tree: Callable[[str, str, list[tuple[str, str, str]]], tuple[str | None, str]] = _write_tree_with
                  ) -> dict[str, Any]:
    """The tree of merging `head` into `base_ref`, the way a real `git merge` (and the queue) compose it.

    `git merge-tree --write-tree` never runs external merge drivers, so a path whose `.gitattributes` names a registered
    driver (`gate-inventory`, `ledger-render`) comes back as a conflict. For each conflicted path this reads the
    attribute (taken from `attr_tree`, never from the head), merges base/ours/theirs through the driver's pure core and
    counts the path a conflict only when the driver says so (exit 10 / not derivable) or it has no registered driver.
    Returns `{rc, tree, conflicts, resolved_by_driver: [{path, driver}], why}`: rc 0 = clean (possibly via drivers),
    1 = real conflicts in `conflicts`, other = the probe could not run."""
    rc, o, e = trial_merge_tree(git, "--name-only", base_ref, head, attr_tree=attr_tree)
    lines = (o or "").splitlines()
    out: dict[str, Any] = {"rc": rc, "tree": None, "conflicts": [], "resolved_by_driver": [], "why": ""}
    if rc == 0 and lines:
        out["tree"] = lines[0].strip()
        return out
    if rc != 1 or not lines:
        out["why"] = (e or o or "").strip()[:160]
        return out
    tree, files = lines[0].strip(), []
    for ln in lines[1:]:
        if not ln.strip():
            break
        files.append(ln.strip())
    rc_g, gd, _e = git("rev-parse", "--path-format=absolute", "--git-common-dir")
    gitdir = gd.strip().splitlines()[0] if rc_g == 0 and gd.strip() else ""
    rc_t, top, _e = git("rev-parse", "--show-toplevel")
    root = top.strip() if rc_t == 0 and top.strip() else gitdir
    rc_b, mb, _e = git("merge-base", base_ref, head)
    attr = f"--source={attr_tree}" if attr_tree else "--source=HEAD"
    resolved: list[dict[str, str]] = []
    entries: list[tuple[str, str, str]] = []
    remaining: list[str] = []
    for path in files:
        rc_a, ao, _e = git("check-attr", attr, "merge", "--", path)   # needs a work tree; --source reads dev's attributes
        driver = ao.strip().rsplit(": ", 1)[-1] if rc_a == 0 and ao.strip() else ""
        if driver not in _DRIVER_RESOLVERS or rc_b != 0 or not gitdir:
            remaining.append(path)
            continue
        blobs = []
        for rev in (mb.strip(), base_ref, head):
            rc_s, txt, _e = git("show", f"{rev}:{path}")
            blobs.append(txt if rc_s == 0 else "")
        try:
            merged, _note = _driver_merge(driver, path, blobs[0], blobs[1], blobs[2], root)
        except Exception:  # noqa: BLE001 - a driver core that cannot run is "not derivable" = the conflict stands
            merged = None
        if merged is None:
            remaining.append(path)
            continue
        rc_m, mo, _e = git("ls-tree", base_ref, "--", path)
        mode = mo.split()[0] if rc_m == 0 and mo.split() else "100644"
        entries.append((mode, merged, path))
        resolved.append({"path": path, "driver": driver})
    out["conflicts"], out["resolved_by_driver"] = remaining, resolved
    if remaining:
        return out
    new_tree, why = write_tree(gitdir, tree, entries)
    if new_tree is None:
        out.update(rc=2, why=f"drivers resolved {[r['path'] for r in resolved]} but the composed tree could not be written: {why}")
        return out
    out.update(rc=0, tree=new_tree)
    return out


def resolve_branch_name(slug: str, git: GitFn | None = None, explicit: str | None = None,
                        default_prefix: str = "feat/") -> dict[str, Any]:
    """Slug -> the real branch name. `explicit` wins. Otherwise the slug itself when it is already a
    branch name, else `<prefix><slug>` for the conventional prefixes (feat/ fix/ docs/ ...) that exist
    locally or on origin. Zero matches -> `<default_prefix><slug>` (a not-yet-created branch keeps the old
    behaviour); several -> `ambiguous` (the caller must pass branch=). Never raises."""
    if explicit:
        return {"branch": explicit, "source": "explicit", "candidates": [explicit]}
    git = git or _subprocess_git()
    found: list[str] = []
    with contextlib.suppress(OSError, subprocess.SubprocessError, ValueError):
        # ONE call: every local/remote ref ending in /<slug>, filtered to the conventional prefixes.
        rc, out, _e = git("for-each-ref", "--format=%(refname)", f"refs/heads/*/{slug}", f"refs/remotes/origin/*/{slug}")
        if rc == 0:
            for ref in out.split():
                name = ref.removeprefix("refs/heads/").removeprefix("refs/remotes/origin/")
                if name.endswith(f"/{slug}") and f"{name[:-len(slug)]}" in BRANCH_PREFIXES and name not in found:
                    found.append(name)
        if "/" in slug and slug not in found:  # the slug IS already a branch name (docs/x)
            for ref in (f"refs/heads/{slug}", f"refs/remotes/origin/{slug}"):
                if git("rev-parse", "--verify", "--quiet", ref)[0] == 0:
                    found.insert(0, slug)
                    break
    order = [default_prefix, *[p for p in BRANCH_PREFIXES if p != default_prefix]]
    found.sort(key=lambda n: (0 if n == slug else 1, next((i for i, p in enumerate(order) if n == f"{p}{slug}"), 99)))
    if len(found) == 1:
        return {"branch": found[0], "source": "resolved", "candidates": found}
    if not found:
        return {"branch": f"{default_prefix}{slug}", "source": "default", "candidates": []}
    # feat/<slug> existing next to a same-slug sibling is the common clash; never guess.
    return {"branch": None, "source": "ambiguous", "candidates": found,
            "error": f"slug {slug!r} matches several branches {found}; pass branch=<the one to deliver>"}


def _worktree_of(git: GitFn, branch: str) -> str | None:
    rc, out, _e = git("worktree", "list", "--porcelain")
    if rc != 0:
        return None
    path = None
    for line in out.splitlines():
        if line.startswith("worktree "):
            path = line[len("worktree "):].strip()
        elif line.strip() == f"branch refs/heads/{branch}":
            return path
    return None


def _item(n: int, name: str, ok: bool, detail: str, **extra: Any) -> dict[str, Any]:
    return {"n": n, "name": name, "ok": bool(ok), "detail": detail, **extra}


def _unmeasured(n: int, name: str, exc: BaseException) -> dict[str, Any]:
    return _item(n, name, False, f"UNMEASURED ({type(exc).__name__}: {str(exc)[:200]}) - not measured is never green")


def _export_tree(head: str, tree: str, cwd: str | Path | None, timeout: int) -> str | None:
    """`git archive <head>` into `tree` (no work tree, index or ref touched). Returns an error or None.

    The export must be EXACTLY the tree: `export-ignore` / `export-subst` attributes make `git archive` drop or
    rewrite files, and the checks would then judge a different tree. The extracted file list is compared with
    `git ls-tree -r <head>` (submodule entries aside); any difference is an error (UNMEASURED upstream).

    Every git call runs at the repository TOPLEVEL: from a subdirectory `git archive` and `git ls-tree` both see
    only that subdirectory, and agree with each other, so the export silently became `mcp/noctusai/` alone when the
    MCP fresh-subprocess fallback ran from there (2026-11-10, b5's false "regenerator missing at the head")."""
    top = _git_toplevel(cwd)
    if not top:
        return f"cannot resolve the repository toplevel to export {head[:9]} (cwd={cwd or os.getcwd()})"
    cwd = top
    arch = subprocess.Popen(["git", "archive", head], stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd)
    untar = subprocess.run(["tar", "-x", "-C", tree], stdin=arch.stdout, capture_output=True, timeout=timeout, check=False)
    if arch.stdout:
        arch.stdout.close()
    arch_err = (arch.stderr.read() if arch.stderr else b"").decode("utf-8", "replace")
    if arch.wait() != 0 or untar.returncode != 0:
        return f"could not export {head[:9]}: {(arch_err or untar.stderr.decode('utf-8', 'replace'))[:200]}"
    ls = subprocess.run(["git", "ls-tree", "-r", "-z", "--name-only", head], capture_output=True, text=True,
                        timeout=timeout, check=False, cwd=cwd)
    if ls.returncode != 0:
        return f"cannot list {head[:9]} to verify the export: {ls.stderr.strip()[:120]}"
    # submodule entries (mode 160000) are directories in the export, not files
    modes = subprocess.run(["git", "ls-tree", "-r", "-z", head], capture_output=True, text=True, timeout=timeout,
                           check=False, cwd=cwd).stdout
    submodules = {e.split("\t", 1)[1] for e in modes.split("\0") if e.startswith("160000") and "\t" in e}
    expected = {n for n in ls.stdout.split("\0") if n and n not in submodules}
    got: set[str] = set()
    for root, dirs, files in os.walk(tree):
        for name in [*files, *[d for d in dirs if os.path.islink(os.path.join(root, d))]]:
            got.add(os.path.relpath(os.path.join(root, name), tree).replace(os.sep, "/"))
    got.discard("pax_global_header")
    if got != expected:
        missing, extra = sorted(expected - got), sorted(got - expected)
        return (f"the export of {head[:9]} differs from the tree (export-ignore / export-subst?): "
                f"missing {missing[:5]}{' ...' if len(missing) > 5 else ''}, extra {extra[:5]}")
    return None


def seed_pythonpath(tree: str | Path) -> list[str]:
    """The seed packages the toolkit imports (noctusai_lib, noctusai_seed ...), as paths INSIDE the export:
    derived from the `-e <relpath>` lines of the head's own `mcp/noctusai/requirements.txt`, never hand-listed.
    Without them the venv's editable installs resolve to the PRIMARY checkout and the checks judge ITS seed lib."""
    req = Path(tree) / "mcp" / "noctusai" / "requirements.txt"
    out: list[str] = []
    try:
        lines = req.read_text(encoding="utf-8").splitlines()
    except OSError:
        return out
    for line in lines:
        m = re.match(r"^\s*(?:-e|--editable)\s+(\S+)", line)
        if m:
            path = (req.parent / m.group(1)).resolve()
            if path.is_dir() and str(path).startswith(str(Path(tree).resolve())):
                out.append(str(path))
    return out


def export_env(tree: str | Path, base_env: dict[str, str] | None, workflow_text: str = "") -> dict[str, str]:
    """The hermetic env (OS basics + the CI job's own env) PLUS `PYTHONPATH` = the head's seed packages."""
    env = hermetic_env(base_env, workflow_text)
    seeds = seed_pythonpath(tree)
    if seeds:
        env["PYTHONPATH"] = os.pathsep.join(seeds)
    return env


def seed_isolation_error(py: str, tree: str | Path, env: dict[str, str]) -> str | None:
    """Every seed package the HEAD ships must import from inside the export, else the checks would judge the primary's
    copy: each top-level package under every path the head's requirements name (`seed_pythonpath`), plus `noctusai_lib`
    and `noctusai_seed` whenever the head carries them (a head that ships one but does not put it on the path resolves
    to the venv's editable install = the primary checkout). Returns an UNMEASURED reason or None (None too when the head
    has no seed packages at all)."""
    root = Path(tree)
    names: list[str] = []
    for base in seed_pythonpath(root):
        names += sorted(d.name for d in Path(base).iterdir() if (d / "__init__.py").is_file())
    for pkg, rel in (("noctusai_lib", "seed/lib/backend"), ("noctusai_seed", "seed/framework/backend")):
        if (root / rel / pkg / "__init__.py").is_file():
            names.append(pkg)
    names = sorted(dict.fromkeys(names))
    if not names:
        return None
    probe = ("import importlib, sys\n"
             "for n in sys.argv[1:]:\n"
             "    m = importlib.import_module(n)\n"
             "    print(n + '\\t' + str(getattr(m, '__file__', '')))\n")
    r = subprocess.run([py, "-c", probe, *names], capture_output=True, text=True, timeout=120, check=False,
                       cwd=str(tree), env=env)
    if r.returncode != 0:
        return f"cannot import the head's seed packages {names} in the export: {r.stderr.strip()[-160:]}"
    base = os.path.realpath(str(tree))
    outside = [f"{n} -> {f}" for n, _, f in (ln.partition("\t") for ln in r.stdout.splitlines())
               if not f or not os.path.realpath(f).startswith(base)]
    if outside:
        return (f"seed package(s) resolve OUTSIDE the export ({'; '.join(outside)[:240]}): the checks would judge the "
                "primary's copy, not the head's")
    return None


CLI_REL = "mcp/noctusai/cli.py"


def _emit_gate_event(gate: str, outcome: str, target: str = "", reason: str = "") -> None:
    """One row in the SAME sink as every other gate event (gate_alignment.record_event). Never raises."""
    try:
        from tools.noctus.dev.gate_alignment import record_event
        record_event(gate, outcome, kind="deliverable", target=target[:200], reason=reason[:300], source="deliverable")
    except Exception:  # noqa: BLE001 - telemetry never changes a verdict
        pass


def export_cli_help_check(cwd: str | Path | None = None, *, python: str | None = None, timeout: int = 120,
                          base_env: dict[str, str] | None = None) -> Callable[[str], dict[str, Any]]:
    """`cli.py --help` of the HEAD, run in an export of the head (never the worktree) in the hermetic env with the head's
    seed packages. argparse %-formats every help string, so a literal `%A` (a merge-driver placeholder in a new --help text)
    crashes the whole CLI, and with it every `cli.py --<flag>` gate (merge-loss-gate was ejected on exactly that, 2026-11-10).
    A non-zero exit fails, naming the stderr tail."""
    py = python or sys.executable

    def check(head: str) -> dict[str, Any]:
        tree = tempfile.mkdtemp(prefix="noc-cli-help-")
        try:
            err = _export_tree(head, tree, cwd, timeout)
            if err:
                return {"ok": False, "measured": False, "detail": f"UNMEASURED: {err}"}
            cli = Path(tree) / CLI_REL
            if not cli.is_file():
                return {"ok": False, "measured": False, "detail": f"UNMEASURED: {CLI_REL} missing at the head"}
            wf = Path(tree) / CI_WORKFLOW_REL
            env = export_env(tree, base_env, wf.read_text(encoding="utf-8") if wf.is_file() else "")
            iso = seed_isolation_error(py, tree, env)
            if iso:
                return {"ok": False, "measured": False, "detail": f"UNMEASURED: {iso}"}
            r = subprocess.run([py, str(cli), "--help"], capture_output=True, text=True, timeout=timeout, check=False,
                               cwd=tree, env=env)
            if r.returncode != 0:
                tail = " ".join((r.stderr or r.stdout).strip().splitlines()[-2:])[:240]
                return {"ok": False, "measured": True, "detail": f"`cli.py --help` exits {r.returncode}: {tail}"}
            return {"ok": True, "measured": True, "detail": "`cli.py --help` exits 0"}
        except (OSError, subprocess.SubprocessError) as exc:
            return {"ok": False, "measured": False, "detail": f"UNMEASURED: {type(exc).__name__}: {exc}"[:240]}
        finally:
            shutil.rmtree(tree, ignore_errors=True)
    return check


def sandbox_env(env: dict[str, str], home: str | Path, ci_env: dict[str, str] | None = None) -> dict[str, str]:
    """`env` re-pointed into the throwaway `home`: HOME, no system/global git config (an EMPTY global file), and EVERY
    inherited `NOCTUS_*` key dropped unless the CI job's own env declares it (`ci_env` = `ci_job_env(workflow)`; derived,
    never a hand-kept list of state dirs). With HOME in the sandbox the toolkit's state defaults land there too.
    Raises OSError when the sandbox cannot be set up (-> UNMEASURED)."""
    h = Path(home)
    (h / ".noctus").mkdir(parents=True, exist_ok=True)
    gitconfig = h / "empty.gitconfig"
    gitconfig.write_text("", encoding="utf-8")
    out = dict(env)
    out["HOME"] = str(h)
    out["GIT_CONFIG_NOSYSTEM"] = "1"
    out["GIT_CONFIG_GLOBAL"] = str(gitconfig)
    declared = ci_env or {}
    for key in [k for k in out if k.startswith("NOCTUS_") and k not in declared]:
        out.pop(key)
    for key in [k for k in out if k.startswith(("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_", "GIT_CONFIG_COUNT"))]:
        out.pop(key)
    return out


# Residual (2026-11-10): the sandbox is environmental (HOME + state-dir overrides + no git config), not a kernel
# sandbox - macOS has no unprivileged FS sandbox, so a delivery hard-coding an absolute path can still write it.
# That is covered by the per-delivery review + the checks running in a `git archive` export, not by this leg.


def _missing_regenerator_diagnostics(tree: str, regenerator: str) -> dict[str, Any]:
    """Where item 4 looked when a regenerator was not a file, so the verdict diagnoses itself.

    2026-11-10: a guardian enqueue on the MCP fresh-subprocess path reported every regenerator "missing at the
    head" for a head that ships cli.py; from a shell the same check was green. The suspects are the process's
    cwd / TMPDIR, not the head, so record them with the export's real contents (read-only)."""
    probe = Path(regenerator)
    while not probe.exists() and probe != probe.parent:
        probe = probe.parent
    try:
        top = sorted(os.listdir(tree))
    except OSError as exc:
        top = [f"<unreadable: {type(exc).__name__}>"]
    return {"export_dir": tree, "export_dir_existed": os.path.isdir(tree), "expected": regenerator,
            "nearest_existing": str(probe), "cwd": os.getcwd(),
            "tmpdir": os.environ.get("TMPDIR", "") or tempfile.gettempdir(), "export_top": top[:40]}


def export_derived_check(cwd: str | Path | None = None, *, artifacts: tuple[tuple[str, tuple[str, ...]], ...] | None = None,
                         python: str | None = None, timeout: int = 300,
                         base_env: dict[str, str] | None = None) -> Callable[[str], dict[str, Any]]:
    """Real default for `deliverable(derived_check=)`: export the head tree (`git archive`, no work tree
    touched) into a temp dir and run each artifact's `--check` regenerator against the export. A missing
    regenerator or a timeout is UNMEASURED (fails), never skipped."""
    arts = artifacts if artifacts is not None else DERIVED_ARTIFACTS
    py = python or sys.executable

    def check(head: str) -> dict[str, Any]:
        tree = tempfile.mkdtemp(prefix="noc-deliverable-")
        sandbox = tempfile.mkdtemp(prefix="noc-sandbox-home-")
        results: list[dict[str, Any]] = []
        try:
            err = _export_tree(head, tree, cwd, timeout)
            if err:
                return {"ok": False, "measured": False, "results": [], "detail": f"UNMEASURED: {err}"}
            wf = Path(tree) / CI_WORKFLOW_REL
            try:
                wf_text = wf.read_text(encoding="utf-8") if wf.is_file() else ""
                env = sandbox_env(export_env(tree, base_env, wf_text), sandbox, ci_job_env(wf_text))
            except OSError as exc:
                return {"ok": False, "measured": False, "results": [], "detail": f"UNMEASURED: sandbox setup failed: {exc}"[:240]}
            err = seed_isolation_error(py, tree, env)
            if err:
                return {"ok": False, "measured": False, "results": [], "detail": f"UNMEASURED: {err}"}
            for name, template in arts:
                argv = [t.format(python=py, tree=tree) for t in template]
                regenerator = next((a for a in argv[1:] if a.startswith(tree) and a.endswith(".py")), None)
                if regenerator and not os.path.isfile(regenerator):
                    diag = _missing_regenerator_diagnostics(tree, regenerator)
                    results.append({"name": name, "ok": False, "measured": False, "diagnostics": diag,
                                    "detail": (f"regenerator missing at the head ({regenerator[len(tree) + 1:]}); "
                                               f"export={diag['export_dir']} existed={diag['export_dir_existed']} "
                                               f"nearest={diag['nearest_existing']} cwd={diag['cwd']} "
                                               f"tmpdir={diag['tmpdir']} top={','.join(diag['export_top'][:12])}")})
                    continue
                try:
                    r = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, check=False, cwd=tree, env=env)
                except (OSError, subprocess.SubprocessError) as exc:
                    results.append({"name": name, "ok": False, "measured": False, "detail": f"{type(exc).__name__}: {exc}"[:200]})
                    continue
                tail = " ".join((r.stdout or r.stderr or "").strip().splitlines()[-2:])[:200]
                results.append({"name": name, "ok": r.returncode == 0, "measured": True,
                                "detail": tail or ("up to date" if r.returncode == 0 else f"exit {r.returncode}")})
        finally:
            shutil.rmtree(tree, ignore_errors=True)
            shutil.rmtree(sandbox, ignore_errors=True)
        stale = [x["name"] for x in results if not x["ok"]]
        return {"ok": bool(results) and not stale, "measured": all(x["measured"] for x in results), "results": results,
                "detail": ("all derived artifacts current at the head" if results and not stale
                           else f"stale or unmeasured at the head: {', '.join(stale) or 'none ran'}")}
    return check


# -- item 5: scoped keepers/tests THE WAY CI JUDGES THEM ------------------------------------------
#
# 2026-11-10, merge-queue run 42753204233 (D1): a delivery that was green locally was ejected by CI.
# Two causes, both about WHAT item 5 ran, not whether it ran:
#   (a) keepers that only WARN in pre-commit but BLOCK in CI - the mcp-first-scripts manifest rows
#       (`check_new_script_lacks_mcp_analog`, asserted `== []` on the live tree by a CI-run test) and
#       `check_gate_triad`'s inventory row. CI blocks them because the sharded pytest job runs a
#       "real tree is clean" test for each, and because test.yml runs `cli.py --check-*` steps.
#   (b) a test that passed locally only because CLAUDE_CODE_SESSION_ID was set; CI runners have no
#       such variable.
# So the CI-blocking set is DERIVED from the head's own CI definition (never hand-listed), and the
# whole leg runs in a hermetic env built the way CI builds it.

CI_WORKFLOW_REL = ".github/workflows/test.yml"
CI_TOOLKIT_JOB = "mcp-toolkit-tests"
#: OS basics that survive the scrub. Everything else (CLAUDE_*, ANTHROPIC_*, OPENAI_*, SUPABASE_*, NOC*, ...)
#: is absent on a CI runner and is therefore absent here; the toolkit job's own `env:` is then layered on.
HERMETIC_BASE_ENV = ("PATH", "HOME", "USER", "LOGNAME", "LANG", "LC_ALL", "LC_CTYPE", "TMPDIR", "TERM", "SHELL",
                     "VIRTUAL_ENV", "SYSTEMROOT")
#: What a verdict RECORD asserts (set only by `export_ci_parity_check`): the run was env-scrubbed and covered the CI-blocking keepers.
VERDICT_MARKERS = ("env-scrubbed", "ci-keepers")


def _workflow_steps(text: str) -> list[str]:
    return [c for c in re.split(r"(?m)^\s*- (?=(?:name|uses|run|id|if|env):)", text)[1:]]


def ci_blocking_flags(workflow_text: str) -> list[str]:
    """Every `cli.py --check-*` keeper CI runs as a step of the workflow, in order: a step with
    `continue-on-error: true` does not block and is skipped; so is an invocation that needs a CI-resolved
    argument (`--doc-range ${{ ... }}`, `--actionlint-require`): it cannot be replayed locally."""
    out: list[str] = []
    for step in _workflow_steps(workflow_text):
        if re.search(r"continue-on-error:\s*true", step):
            continue
        for m in re.finditer(r"cli\.py\s+(--check-[a-z0-9-]+)([^\n]*)", step):
            if re.search(r"\s--[a-z]", m.group(2)) or "${{" in m.group(2):
                continue
            if m.group(1) not in out:
                out.append(m.group(1))
    return out


def ci_prime_flags(workflow_text: str) -> list[str]:
    """The `cli.py --<flag>` lines of CI's "Prime hermetic state" step (version stamp + structural caches):
    the generated state the suite's real-tree tests assert, which a fresh checkout lacks."""
    out: list[str] = []
    for step in _workflow_steps(workflow_text):
        if "Prime hermetic state" in step:
            out += [f for f in re.findall(r"python\s+cli\.py\s+(--[a-z0-9-]+)", step) if f not in out]
    return out


def ci_job_env(workflow_text: str, job: str = CI_TOOLKIT_JOB) -> dict[str, str]:
    """The `env:` mapping the toolkit job sets at JOB level (what every step of CI's run inherits)."""
    m = re.search(rf"(?ms)^  {re.escape(job)}:\n(.*?)(?=^  [A-Za-z0-9_-]+:\n|\Z)", workflow_text)
    env: dict[str, str] = {}
    if m:
        block = re.search(r"(?m)^    env:\n((?:      [A-Za-z0-9_]+:.*\n)+)", m.group(1))
        for line in (block.group(1).splitlines() if block else []):
            k, _, v = line.strip().partition(":")
            env[k.strip()] = v.strip().strip("\"'")
    return env


def hermetic_env(base: dict[str, str] | None = None, workflow_text: str = "") -> dict[str, str]:
    """The environment CI gives the toolkit suite: OS basics only + the job's own `env:` + CI=true."""
    base = os.environ if base is None else base
    env = {k: base[k] for k in HERMETIC_BASE_ENV if k in base}
    env.update(ci_job_env(workflow_text))
    env["CI"] = "true"
    return env


def ci_keeper_test_ids(tests_dir: str | Path) -> list[str]:
    """Pytest node ids (relative to the toolkit dir) of every test that asserts a `check_*` keeper returns
    `[]` on the live tree - the CI-blocking form of a keeper that is only `warning` in pre-commit.
    Derived by AST (`assert check_x(...) == []`, plain or `module.check_x`), never hand-listed."""
    import ast
    root = Path(tests_dir)
    ids: list[str] = []

    def callee(node: ast.AST) -> str:
        f = node.func if isinstance(node, ast.Call) else None
        return (f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else "") if f else ""

    def asserts_clean_keeper(fn: ast.AST) -> bool:
        for n in ast.walk(fn):
            if isinstance(n, ast.Assert) and isinstance(n.test, ast.Compare) and len(n.test.ops) == 1 \
                    and isinstance(n.test.ops[0], ast.Eq):
                sides = (n.test.left, n.test.comparators[0])
                for call, empty in (sides, sides[::-1]):
                    if callee(call).startswith("check_") and isinstance(empty, ast.List) and not empty.elts:
                        return True
        return False

    for path in sorted(root.glob("test_*.py")):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (OSError, SyntaxError, UnicodeDecodeError):
            continue
        rel = f"{root.name}/{path.name}"
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test") \
                    and asserts_clean_keeper(node):
                ids.append(f"{rel}::{node.name}")
            elif isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
                ids += [f"{rel}::{node.name}::{m.name}" for m in node.body
                        if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)) and m.name.startswith("test")
                        and asserts_clean_keeper(m)]
    return ids


# ─── item 5 runs the Python suites CI would run for this diff (owner decision 2026-11-11) ──────────────
# Three deliveries went 5/5 and were ejected by the merge queue on suites the DIFF selected in CI but item 5
# never ran: test_all_products_compliant[core] (a seeded product icon), the seed backend suite + test_vps_exec
# (a seed read_only_lines change), a product's FE vitest. The owner chose "run CI's suites" over a fast proxy.
# So the scope is CI's own classifier (`ci_scope`, which the workflow's `changes` job also calls), the suite
# lists come from the head's workflow matrices. NARROWED the same day (owner, after a 2h04m local measurement
# vs ~15-25 min in CI's parallel jobs). SUPERSEDED 2026-11-12 by `select_ci_suites` below (one selector, a budget
# that names what it skipped): the narrowing let every toolkit/fan-out red through (185 verdicts, 1 ran a suite).
# NOC-REMEDIATE[scoped-green-fe-and-tooling]: FE vitest (product-frontend-tests / seed-frontend-tests) and the
# bespoke tooling-tests job are still CI-judged only - the export has no node_modules and tooling-tests renders
# a template in bash. Destination: the item-5 section of KB § PATTERNS/devops/release-steward.md (tooling steward).

@dataclass(frozen=True)
class CiSuite:
    label: str
    cwd: str            # relative to the export root
    argv: tuple[str, ...]  # after the interpreter: `python <argv...>`
    env: tuple[tuple[str, str], ...] = ()


#: Migration -> DB-guard edge (owner-approved speedup 1, 2026-11-11): a toolkit-only red stalled the queue 2h
#: (agents 079 added DB guards; mcp test_verify_db_guards::TestAgentsStudioProbes failed). A diff that adds or edits
#: `products/<p>/backend/migrations/*.sql` also runs the DB-guard suite + that product's PGlite replay tests.
_MIGRATION_RE = re.compile(r"^products/([^/]+)/backend/migrations/[^/]+\.sql$")
DB_GUARDS_TEST = "mcp/noctusai/tests/test_verify_db_guards.py"
#: replay-test filename prefix per product slug, where it is not the slug itself (`test_<prefix>_..._on_replay.py`)
_REPLAY_PREFIX = {"social-wiring": "sw", "erp-imobiliario": "erp"}
PGLITE_NODE_DIR = "mcp/noctusai/node"


def migration_guard_suite(tree: str | Path, changed: list[str]) -> CiSuite | None:
    """The DB-guard suite for a diff that touches product migrations: `test_verify_db_guards.py` + the replay tests
    of each touched product (`test_<prefix>_*on_replay*.py`) + the generic `test_migration_*replay*` ones. None when
    no migration is touched. Run from the repo root, like CI's toolkit job. Needs PGlite (`needs_pglite`)."""
    root = Path(tree)
    products = sorted({m.group(1) for c in changed if (m := _MIGRATION_RE.match(c))})
    if not products:
        return None
    tests_dir = root / "mcp" / "noctusai" / "tests"
    replay = sorted(p.name for p in tests_dir.glob("test_*replay*.py"))
    prefixes = {_REPLAY_PREFIX.get(p, p.replace("-", "_")) for p in products} | {"migration"}
    mine = [f"mcp/noctusai/tests/{n}" for n in replay if any(n.startswith(f"test_{x}_") for x in prefixes)]
    files = ([DB_GUARDS_TEST] if (root / DB_GUARDS_TEST).is_file() else []) + mine
    if not files:
        return None
    return CiSuite(f"db-guards:{','.join(products)}", ".", ("-m", "pytest", "-q", "-p", "no:cacheprovider", *files))


def suite_needs_pglite(tree: str | Path, suite: CiSuite) -> bool:
    """True when any test FILE named on the suite's argv takes the `pglite` fixture (needs node_modules PGlite).
    By construction the scoped toolkit suite (`mcp_toolkit_tests:scoped`) is wired like `db-guards:*`: link PGlite,
    never exclude the tests (an exclusion leaves them unmeasured)."""
    import ast
    base = Path(tree) / suite.cwd
    for a in suite.argv:
        p = base / a.split("::")[0]
        if p.suffix != ".py" or not p.is_file():
            continue
        try:
            mod = ast.parse(p.read_text(encoding="utf-8"))
        except (OSError, SyntaxError, UnicodeDecodeError):
            continue
        if any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and any(x.arg == "pglite" for x in n.args.args)
               for n in ast.walk(mod)):
            return True
    return False


def link_pglite(tree: str | Path, source_repo: str | Path) -> str:
    """Give the export the SAME PGlite CI installs (`npm ci` in mcp/noctusai/node): symlink the source checkout's
    node_modules ONLY when its package-lock.json is byte-identical to the export's. Returns "" on success, else why.
    In the export CI=true, so a missing PGlite FAILS the replay tests - a false red; mismatch = UNMEASURED instead."""
    import sys
    _toolkit = str(Path(__file__).resolve().parents[3])
    if _toolkit not in sys.path:
        sys.path.insert(0, _toolkit)
    import node_toolchain
    # The source checkout is the repository TOPLEVEL, never the cwd: from `mcp/noctusai` the node dir resolved to
    # `<repo>/mcp/noctusai/mcp/noctusai/node` and the scoped run came back UNMEASURED (2026-11-15).
    source_repo = _git_toplevel(source_repo) or source_repo
    tc = node_toolchain.resolve(tree, require=("@electric-sql/pglite",), sources=[source_repo])
    return "" if tc.ok else tc.reason


# ─── ONE selector (2026-11-12): item 5 asks gate_sweep what the diff can break ─────────────────────────────
# Item 5 used to run a SECOND selector (`ci_scope` + `local_suites`) and went green on every ejected entry while
# running 0 suites (185 verdicts, 1 ran a suite; today a merge_queue.py change broke the guardian snapshot test and
# nothing selected it). `select_ci_suites` reuses gate_sweep's own derivation (`_derive_scope` + `_build_gate_specs`:
# product/seed fan-out, CONTRACT_OF cross-product consumers, toolkit importers of a changed module), keeps the Python
# (pytest) gates, and adds the toolkit tests that READ THE LIVE REPO TREE (`live_tree_test_ids`). Anything it cannot
# run in the export is NAMED in `skipped`, never dropped; anything over the wall-clock budget likewise.
#: wall-clock budget (seconds) for the selected suites of one verdict; override NOC_ITEM5_SUITE_BUDGET_S
SUITE_BUDGET_ENV, SUITE_BUDGET_DEFAULT_S = "NOC_ITEM5_SUITE_BUDGET_S", 1800
#: gates gate_sweep builds that item 5 cannot run in the export: FE (no node_modules) and non-pytest drivers
_NODE_GATE_RE = re.compile(r"^(vitest|vite_build|e2e)\b")


def live_tree_test_ids(tests_dir: str | Path) -> list[str]:
    """Pytest node ids (relative to the toolkit dir) of every toolkit test that READS THE LIVE REPO TREE: a test
    function (or `Test*` method) whose body names a module-level constant bound to a path derived from `__file__`
    (`REPO = Path(__file__).resolve().parents[3]`). Superset of `ci_keeper_test_ids` (which only finds
    `check_x() == []`): it also catches invariants like `assert not unmarked` over a walk of the tree
    (test_product_scope::test_every_products_walk_declares_its_scope). Derived by AST, never hand-listed."""
    import ast
    root = Path(tests_dir)
    ids: list[str] = []
    for path in sorted(root.glob("test_*.py")):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (OSError, SyntaxError, UnicodeDecodeError):
            continue
        roots: set[str] = set()
        for node in tree.body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                src = ast.dump(node.value)
                if "__file__" in src and ("parents" in src or "'parent'" in src):
                    roots.add(node.targets[0].id)
        if not roots:
            continue

        def reads(fn: ast.AST) -> bool:
            # A test taking the `pglite` fixture needs PGlite (node_modules) - absent in the hermetic export, so it would
            # ERROR on the SETUP, not judge the code (harness-invalid). Those run via `migration_guard_suite` (which links
            # PGlite) when the diff touches migrations; CI judges them otherwise.
            if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)) and any(a.arg == "pglite" for a in fn.args.args):
                return False
            return any(isinstance(n, ast.Name) and n.id in roots for n in ast.walk(fn))

        rel = f"{root.name}/{path.name}"
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test") and reads(node):
                ids.append(f"{rel}::{node.name}")
            elif isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
                ids += [f"{rel}::{node.name}::{m.name}" for m in node.body
                        if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)) and m.name.startswith("test") and reads(m)]
    return ids


def select_ci_suites(tree: str | Path, changed: list[str], py: str) -> dict[str, Any]:
    """What gate_sweep selects for `changed`, as runnable pytest suites in the export `tree`.

    Returns `{"suites": [CiSuite], "skipped": [{"label", "reason"}], "scope": <gate_sweep scope summary>}`.
    FE gates (vitest / vite_build / e2e) and non-pytest drivers are `skipped` with the reason, and so is the FULL
    toolkit suite (`mcp_toolkit_tests`, selected when a core toolkit file changes: CI shards it - 2h locally)."""
    from tools.noctus.dev import gate_sweep as gs  # lazy: the steward PreToolUse hook loads this module stdlib-only
    root = Path(tree)
    scope = gs._derive_scope(sorted(changed))
    scope["base_ref"], scope["changed_files"] = "origin/dev", sorted(changed)
    if scope["mcp"]:
        scope["mcp_diffs"] = {}  # no per-symbol narrowing here: import scoping (a superset, never a narrower guess)
    specs = gs._build_gate_specs(root, scope)
    scope.pop("mcp_diffs", None)
    suites: list[CiSuite] = []
    skipped: list[dict[str, str]] = []
    for sp in specs:
        argv = list(sp.argv)
        if _NODE_GATE_RE.match(sp.gate):
            skipped.append({"label": sp.gate, "reason": "frontend gate: no node_modules in the export, CI-judged"})
            continue
        if "pytest" not in argv:
            skipped.append({"label": sp.gate, "reason": "not a pytest suite (judged by CI / its own gate)"})
            continue
        if sp.gate == "mcp_toolkit_tests":
            skipped.append({"label": sp.gate, "reason": "full toolkit suite (a core toolkit file changed): CI shards it, "
                                                        "2h locally - judged by the merge queue"})
            continue
        with contextlib.suppress(ValueError):
            cwd = str(Path(sp.cwd).resolve().relative_to(root.resolve())) or "."
            suites.append(CiSuite(sp.gate, cwd, tuple(argv[1:])))
            continue
        skipped.append({"label": sp.gate, "reason": "its cwd is outside the export"})
    summary = {k: scope.get(k) for k in ("products", "seed_fleet_wide", "mcp", "doc_only", "migration_files")}
    summary.update({"seed_fanout": (scope.get("seed_fanout") or {}).get("mode"),
                    "contract_consumers": sorted(scope.get("contract_consumers") or {}),
                    "mcp_untested_modules": scope.get("mcp_untested_modules") or [],
                    "unmapped_files": len(scope.get("unmapped_files") or [])})
    return {"suites": suites, "skipped": skipped, "scope": summary}


def merge_tree_sha(head: str, cwd: str | Path | None, base: str = "origin/dev") -> tuple[str | None, str]:
    """The tree of `git merge-tree --write-tree <base> <head>` - what the merge queue's candidate will be (item 5
    judges the MERGE, not the head: a keeper baseline that misses dev's newer migration cost 5h on 2026-11-11).
    Returns `(tree_sha, "")`, or `(None, why)` on a conflict / a git without `--write-tree`."""
    cm = compose_merge(_subprocess_git(cwd), base, head, attr_tree=base)
    if cm["rc"] == 0 and cm["tree"] and _FULL_SHA_RE.match(cm["tree"]):
        return cm["tree"], ""
    if cm["conflicts"]:
        return None, f"merge conflicts in {', '.join(cm['conflicts'][:6])}"
    return None, cm["why"] or f"git merge-tree exited {cm['rc']}"


def _pytest_counts(text: str | None) -> int:
    """Tests executed, from pytest's own summary line (`3 failed, 120 passed, 2 skipped in 4s`): passed+failed+errors."""
    n = 0
    for m in re.finditer(r"(\d+) (passed|failed|error|errors)\b", text or ""):
        n += int(m.group(1))
    return n


def verdict_report(store: str | Path | None, events: list[dict[str, Any]], *, since: str | None = None) -> dict[str, Any]:
    """Join item-5 verdict records to drain outcomes (by request verdict_ref, else by head sha) and report how often
    a GREEN verdict was followed by an eject (`false_green_rate`) - split by whether any suite ran - plus the rejection
    rate per requester. `events` is the outbox (`ship-requests.ndjson`) in order; `since` is an ISO prefix filter."""
    path = Path(store) if store is not None else default_verdict_store()
    recs: dict[str, dict[str, Any]] = {}
    by_head: dict[str, list[dict[str, Any]]] = {}
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            with contextlib.suppress(ValueError):
                r = json.loads(line)
                if isinstance(r, dict) and r.get("id") and (not since or str(r.get("ts", "")) >= since):
                    recs[r["id"]] = r
                    by_head.setdefault(str(r.get("head")), []).append(r)
    except OSError:
        pass

    def find(ev: dict[str, Any]) -> dict[str, Any] | None:
        m = _VERDICT_REF_RE.match(str(ev.get("verdict_ref") or ""))
        if m and m.group(1) in recs:
            return recs[m.group(1)]
        h = str(ev.get("head_sha") or "")
        if len(h) >= 7:
            for full, rs in by_head.items():
                if full.startswith(h):
                    return rs[-1]
        return None

    cur: dict[str, dict[str, Any]] = {}
    joined: list[dict[str, Any]] = []
    per_req: dict[str, dict[str, int]] = {}

    def who(ev: dict[str, Any]) -> str:
        rq = ev.get("requester") or {}
        return str(rq.get("name") or rq.get("session_id") or "unknown")

    for ev in events:
        if since and str(ev.get("ts", "")) < since:
            continue
        slug, kind = ev.get("slug"), ev.get("event")
        if not slug:
            continue
        if kind in ("request", "request_refused"):
            cur[slug] = {"ev": ev, "rec": find(ev), "who": who(ev)}
            row = per_req.setdefault(cur[slug]["who"], {"requests": 0, "refused": 0, "ejected": 0, "landed": 0})
            row["requests"] += 1
            if kind == "request_refused":
                row["refused"] += 1
        elif kind == "ack" and slug in cur and ev.get("outcome") in ("ejected", "landed"):
            c = cur[slug]
            per_req.setdefault(c["who"], {"requests": 0, "refused": 0, "ejected": 0, "landed": 0})[ev["outcome"]] += 1
            rec = c["rec"]
            joined.append({"slug": slug, "outcome": ev["outcome"], "verdict_id": rec.get("id") if rec else None,
                           "verdict_ok": bool(rec.get("ok")) if rec else None,
                           "suites_ran": len(rec.get("suites_ran") or []) if rec and "suites_ran" in rec else None,
                           "requester": c["who"]})
    kinds: dict[str, int] = {}
    for c in cur.values():
        k = c["ev"].get("verdict_kind") or verdict_kind(c["ev"].get("verdict_ref")) or "none"
        kinds[k] = kinds.get(k, 0) + 1
    green = [j for j in joined if j["verdict_ok"]]
    false_green = [j for j in green if j["outcome"] == "ejected"]
    zero = [j for j in green if j["suites_ran"] == 0]
    zero_bad = [j for j in zero if j["outcome"] == "ejected"]
    unlinked = [j for j in joined if j["verdict_id"] is None]
    for row in per_req.values():
        done = row["ejected"] + row["landed"]
        row["rejection_rate"] = round((row["ejected"] + row["refused"]) / max(1, done + row["refused"]), 3)
    return {"ok": True, "status": "report", "by_verdict_kind": kinds, "verdicts": len(recs), "joined": len(joined), "unlinked_outcomes": len(unlinked),
            "green_then_ejected": len(false_green), "green_then_landed": len(green) - len(false_green),
            "false_green_rate": round(len(false_green) / len(green), 3) if green else None,
            "zero_suite_green": len(zero), "zero_suite_green_ejected": len(zero_bad),
            "zero_suite_false_green_rate": round(len(zero_bad) / len(zero), 3) if zero else None,
            "red_without_test_ids": [{"id": r.get("id"), "head": str(r.get("head"))[:12], "stage_errors": r["stage_errors"]}
                                     for r in recs.values() if r.get("stage_errors")][-5:],
            "legacy_verdicts_without_suites_ran": sum(1 for r in recs.values() if "suites_ran" not in r),
            "by_requester": dict(sorted(per_req.items(), key=lambda kv: -kv[1]["ejected"])), "kb": KB_POINTER}


VERDICT_STORE_NAME = "deliverable-verdicts.ndjson"
_VERDICT_REF_RE = re.compile(r"^ci-parity:([0-9a-f]{32})$")
_FULL_SHA_RE = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
_GH_RUN_RE = re.compile(r"^gh-run:\d+$")
QUEUE_JUDGES = "no branch verdict filed: the merge queue's GitHub CI run judges it, composed on dev"


def verdict_kind(ref: str | None) -> str | None:
    """Which kind of verdict a filing used (telemetry: `verdicts` splits on it): gh-run | ci-parity | None."""
    ref = (ref or "").strip()
    return "gh-run" if _GH_RUN_RE.match(ref) else "ci-parity" if _VERDICT_REF_RE.match(ref) else None


def default_verdict_store(env: dict[str, str] | None = None) -> Path:
    return default_root(env) / VERDICT_STORE_NAME


#: append-only per-STAGE wall-clock of the CI-parity run (one row per suite stage that produced a verdict or timed out):
#: the measured evidence `gate_budget.p90_per_file_s` sizes the per-file-derived suite budgets from (never a guess).
STAGE_TIMING_STORE_NAME = "ci-stage-timings.ndjson"


def default_stage_timing_store(env: dict[str, str] | None = None) -> Path:
    return default_root(env) / STAGE_TIMING_STORE_NAME


def record_stage_timing(store: str | Path | None, rec: dict[str, Any], clock: Callable[[], float] = time.time) -> None:
    """Append one stage-timing row. Best-effort telemetry: an unwritable store never changes a verdict."""
    path = Path(store) if store is not None else default_stage_timing_store()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as fh:
            fcntl.flock(fh, fcntl.LOCK_EX)
            fh.write(json.dumps({"ts": _iso(clock()), **rec}, ensure_ascii=False) + "\n")
    except OSError:
        pass


def read_stage_timings(store: str | Path | None) -> list[dict[str, Any]]:
    path = Path(store) if store is not None else default_stage_timing_store()
    out: list[dict[str, Any]] = []
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            with contextlib.suppress(ValueError):
                r = json.loads(line)
                if isinstance(r, dict):
                    out.append(r)
    except OSError:
        pass
    return out


_PYTEST_ITEM_RE = re.compile(r"^(\S+\.py::\S+)")
_PYTEST_RESULT_RE = re.compile(r"\b(PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS)\b")


def running_tests(partial: str | bytes | None, limit: int = 5) -> list[str]:
    """The pytest items IN FLIGHT when a stage was killed, from its partial `-v` output: `-v` prints `path::test ` BEFORE
    the test runs and the verdict after it, so a trailing item line with no verdict word is running. Empty when the
    output carries no such line (the caller says "unknown", never guesses)."""
    text = partial.decode("utf-8", "replace") if isinstance(partial, bytes) else (partial or "")
    lines = [ln for ln in text.splitlines() if ln.strip()]
    running: list[str] = []
    for ln in reversed(lines[-50:]):
        m = _PYTEST_ITEM_RE.match(ln)
        if m and not _PYTEST_RESULT_RE.search(ln):
            running.append(m.group(1))
        elif m:
            break
        if len(running) >= limit:
            break
    return list(reversed(running))


def record_verdict(store: str | Path | None, *, head: str, tree: str, workflow_blob: str, interpreter: str,
                   flags: list[str], tests: list[str], ok: bool, clock: Callable[[], float] = time.time,
                   telemetry: dict[str, Any] | None = None) -> str:
    """Append ONE verdict record to the append-only store and return its ref (`ci-parity:<id>`).

    Only `export_ci_parity_check` (a run that actually executed the CI-blocking keepers + real-tree keeper
    tests, env-scrubbed) writes these; the ref is the only thing a request may carry for item 5, because
    `validate_verdict_ref` resolves it to this record. A string a caller typed resolves to nothing."""
    path = Path(store) if store is not None else default_verdict_store()
    path.parent.mkdir(parents=True, exist_ok=True)
    rec = {"id": uuid.uuid4().hex, "ts": _iso(clock()), "head": head, "tree": tree, "workflow_blob": workflow_blob,
           "interpreter": interpreter, "flags": flags, "tests": tests, "ok": bool(ok),
           "env_scrubbed": True, "ci_keepers": True, **(telemetry or {})}
    with open(path, "a", encoding="utf-8") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return f"ci-parity:{rec['id']}"


def read_verdict(store: str | Path | None, vid: str) -> dict[str, Any] | None:
    path = Path(store) if store is not None else default_verdict_store()
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for line in reversed(lines):
        with contextlib.suppress(ValueError):
            rec = json.loads(line)
            if isinstance(rec, dict) and rec.get("id") == vid:
                return rec
    return None


def validate_verdict_ref(ref: str | None, head: str | None, store: str | Path | None = None,
                         tree: str | None = None, ci_client: Any = None) -> tuple[bool, str]:
    """No pointer passes item 5: the merge queue's CI is the one test before dev (owner, 2026-12-08). A pointer that IS
    filed must hold up - a red or forged one is refused: it counts only if it RESOLVES to a record in the verdict store written by a
    CI-parity run (`export_ci_parity_check`) for EXACTLY this head (full sha; the head tree too when known),
    with `ok` true and the env-scrubbed + CI-keeper markers set by that run. Free-form strings, short shas and
    substring markers are refused: they were forgeable (adversarial review, fix round 1)."""
    ref = (ref or "").strip()
    if not ref:
        return True, QUEUE_JUDGES
    if _GH_RUN_RE.match(ref):  # judged against GitHub itself (repo, workflow, full head sha, conclusion): not forgeable
        _state, detail = _sibling("ci_verdict").judge(ref, head, ci_client)
        return _state == "green", detail
    m = _VERDICT_REF_RE.match(ref)
    if not m:
        return False, (f"free-form verdict_ref {ref[:80]!r} refused: a verdict_ref is `ci-parity:<id>` minted by a "
                       "run_scoped=true run and resolved against the verdict record store")
    rec = read_verdict(store, m.group(1))
    if rec is None:
        return False, f"verdict record {ref} not found in the verdict store (never minted by a CI-parity run, or the store is unreadable)"
    if not head or not _FULL_SHA_RE.match(head) or rec.get("head") != head:
        return False, (f"verdict record {ref} judged head {str(rec.get('head'))[:9]}, not {str(head)[:9]}: "
                       "re-run run_scoped=true on this exact head (full-sha match required)")
    if tree and rec.get("tree") != tree:
        return False, f"verdict record {ref} judged tree {str(rec.get('tree'))[:9]}, not this head's tree {tree[:9]}"
    if not (rec.get("env_scrubbed") and rec.get("ci_keepers")):
        return False, f"verdict record {ref} does not record an env-scrubbed run with the CI-blocking keeper set"
    if not rec.get("ok"):
        return False, f"verdict record {ref} is RED ({len(rec.get('flags') or [])} keeper flag(s) + {len(rec.get('tests') or [])} test(s) ran, the result was not ok)"
    return True, (f"verdict record {ref}: head {head[:9]}, env-scrubbed, {len(rec.get('flags') or [])} CI-blocking keeper flag(s) "
                  f"+ {len(rec.get('tests') or [])} real-tree keeper test(s), green")


_ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
_NOISE_RE = re.compile(r"[\u2550-\u257f]|NoctusAI Dev Toolkit|\|\s*INFO\s*\||env_bootstrap")


def meaningful_tail(text: str | None, max_lines: int = 20) -> str:
    """The last `max_lines` MEANINGFUL lines of a command's output: ANSI escapes stripped, the toolkit banner (box-drawing
    lines + its title), INFO log lines and blank lines dropped. A failure used to report only the banner (the first live use:
    'UNMEASURED: prime step failed (<banner>)'), which names no cause."""
    lines = [_ANSI_RE.sub("", ln).rstrip() for ln in (text or "").splitlines()]
    keep = [ln for ln in lines if ln.strip() and not _NOISE_RE.search(ln)]
    return "\n".join(keep[-max_lines:])


STAGE_TAIL_LINES = 60


def stage_error_record(label: str, r: Any, export: str) -> dict[str, Any]:
    """What a red stage that names NO failing test must store so the red can be diagnosed from the verdict alone: its
    exit code (pytest 2 = collection/usage error, 4 = bad path, 5 = nothing collected), the last STAGE_TAIL_LINES lines of
    its output (stdout then stderr, ANSI stripped) and the hermetic export path it ran in (removed after the run)."""
    text = _ANSI_RE.sub("", (getattr(r, "stdout", "") or "") + "\n" + (getattr(r, "stderr", "") or ""))
    lines = [ln.rstrip() for ln in text.splitlines() if ln.strip()]
    return {"stage": label, "rc": getattr(r, "returncode", None), "export": str(export),
            "tail": "\n".join(lines[-STAGE_TAIL_LINES:])}


FAILURE_EXCERPT_LINES = 40     # per failing test: the LAST lines of its pytest block (the error sits at the end)
FAILURE_EXCERPT_CHARS = 4000
FAILURE_EXCERPT_MAX = 20       # failing tests excerpted per verdict; the rest keep their name in `failing_tests`
_PYTEST_HEADER_RE = re.compile(r"^_{3,} (.+?) _{3,}$")
_PYTEST_SECTION_RE = re.compile(r"^={3,}")
_PYTEST_PHASE_RE = re.compile(r"^ERROR at (?:setup|teardown|call) of ")


def failure_excerpts(stdout: str | None, names: list[str]) -> list[dict[str, str]]:
    """Per failing pytest node id, what a verdict must keep so a red can be diagnosed after the export is gone: the
    test's own block from the FAILURES / ERRORS section (last FAILURE_EXCERPT_LINES lines, ANSI stripped) and its
    `short test summary` line. A test whose block is absent (e.g. `--tb=no`) keeps its summary line and an empty
    output - never another test's text."""
    lines = _ANSI_RE.sub("", stdout or "").splitlines()
    blocks: dict[str, list[str]] = {}
    cur: list[str] | None = None
    for ln in lines:
        m = _PYTEST_HEADER_RE.match(ln.rstrip())
        if m:
            cur = blocks.setdefault(_PYTEST_PHASE_RE.sub("", m.group(1).strip()), [])
        elif _PYTEST_SECTION_RE.match(ln):
            cur = None
        elif cur is not None:
            cur.append(ln.rstrip())
    out: list[dict[str, str]] = []
    for name in names[:FAILURE_EXCERPT_MAX]:
        headline = ".".join(name.split("::")[1:]) or name
        block = blocks.get(headline) or blocks.get(headline.rsplit(".", 1)[-1]) or []
        text = "\n".join([b for b in block if b.strip()][-FAILURE_EXCERPT_LINES:])[-FAILURE_EXCERPT_CHARS:]
        summary = next((ln.strip() for ln in lines if re.match(rf"^(?:FAILED|ERROR) {re.escape(name)}(?:\s|$)", ln)), "")
        out.append({"test": name, "summary": summary[:400], "output": text})
    return out


_MISSING_MOD_RE = re.compile(r"No module named '([\w.]+)'|toolkit deps \((\w+)\) not importable")


def harness_missing_modules(text: str | None) -> set[str]:
    """Module names an interpreter could not import, read from a stage's output: the signature of an invalid harness
    (the interpreter is not the toolkit venv), which must read UNMEASURED, never red."""
    return {(a or b).split(".")[0] for a, b in _MISSING_MOD_RE.findall(text or "")}


def _last_line(text: str | None) -> str:
    tail = meaningful_tail(text, 1)
    return tail[:200]


def _git_init_export(tree: str | Path, head: str, timeout: int = 300) -> str | None:
    """CI runs in a CHECKOUT: `--stamp-seed-version` needs git ('git not available - skipping stamp', exit 1 in a bare export) and
    the keeper-mirror caches live under `<git-common-dir>`. Give the export a throwaway repository: a fresh `git init` of the
    export with one commit, in the temp dir (never the requester's worktree, never the real repository, so its caches stay
    the export's own). Global/system git config is ignored so no inherited hooks path or identity leaks in. Returns an error or None."""
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_AUTHOR_NAME": "noc-ci-parity", "GIT_AUTHOR_EMAIL": "noc-ci-parity@localhost",
           "GIT_COMMITTER_NAME": "noc-ci-parity", "GIT_COMMITTER_EMAIL": "noc-ci-parity@localhost"}
    for argv in (["git", "init", "-q", "-b", "dev"], ["git", "add", "-A"],
                 ["git", "commit", "-q", "-m", f"ci-parity export of {head[:12]}"]):
        r = subprocess.run(argv, cwd=str(tree), capture_output=True, text=True, timeout=timeout, check=False, env=env)
        if r.returncode != 0:
            return f"could not make the export a git checkout (`{' '.join(argv[:2])}`): {meaningful_tail(r.stderr or r.stdout, 5)}"
    return None


def _hw_slot(job: str, wait_s: float | None = None, progress: Callable[[str], None] | None = None):
    """Queue for the machine-wide heavy slot through hw_admission's own FIFO wait (no loop of ours), up to `wait_s`."""
    return _sibling("hw_admission").heavy_slot(job, wait_s=wait_s, progress=progress)


def slot_refusal_detail(adm: Any) -> str:
    """UNMEASURED text for a scoped run that never got the heavy slot: how long it waited and who held it."""
    held = "; ".join(getattr(adm, "blocked_by", None) or []) or "holders unknown"
    waited = int(getattr(adm, "waited_s", 0) or 0)
    return (f"UNMEASURED: no machine-wide heavy slot after queueing {waited}s ({getattr(adm, 'verdict', '?')}; {held}) - "
            "item 5 runs CI's suites and is never judged green unrun")


class _CiParityTimeout(Exception):
    """A CI-parity stage exhausted its budget and its one x1.5 retry: no verdict (UNMEASURED), never a pass. Carries the
    evidence a reader needs to fix the budget instead of guessing: wall-clock actually spent, the budget and where it came
    from, and which tests were still running when the stage was killed."""

    def __init__(self, gate: str, budgets: list[int], elapsed_s: float = 0.0, basis: str = "",
                 running: list[str] | None = None) -> None:
        self.gate, self.budgets, self.elapsed_s, self.basis, self.running = gate, budgets, elapsed_s, basis, running or []
        still = ("; still running when killed: " + ", ".join(self.running)) if self.running else \
                "; still running: unknown (no per-test output captured for this stage)"
        super().__init__(
            f"stage `{gate}` timed out after {budgets[0]}s and again after the x1.5 retry ({budgets[-1]}s); "
            f"{elapsed_s:.0f}s spent in total, budget {basis or 'declared row'}{still}; no verdict. Retry on a quieter machine, "
            "or set NOCTUS_GATE_BUDGETS_JSON='{\"%s\": <seconds>}'." % gate)


def derive_run_budget_s(budget: Callable[..., int], *, n_flags: int, n_prime: int, has_tests: bool, has_live: bool,
                        suites: list[tuple[str, Any]], suite_budget_s: float) -> float:
    """The wall-clock the scoped RUN may take once it holds the heavy slot, from the SAME per-stage budgets the stages
    use (`gate_budget`: declared rows, and for per-file suites the cost derived from the selected files): every stage
    may time out once and retry (first + x1.5 retry), the selected suites are bounded by the suite budget (a suite
    starting before it is spent still finishes). Pure: `budget(gate, files=None)` is the seam."""
    from tools.noctus.dev import gate_budget as gb

    def worst(gate: str, files: list[str] | None = None) -> float:
        first = budget(gate, files)
        return float(first + gb.retry_budget(first))

    total = worst("ci_parity:export") * 2   # the merge-tree export + the throwaway git init
    total += n_prime * worst("ci_parity:prime:x") + n_flags * worst("ci_parity:keeper:x")
    total += worst("ci_parity:pytest") if has_tests else 0.0
    total += worst("ci_parity:livetree") if has_live else 0.0
    costs = []
    for gate, suite in suites:
        files = gb.test_files([*getattr(suite, "argv", [])]) if gb.per_file_gate(gate) else None
        costs.append(worst(gate, files))
    total += min(sum(costs), float(suite_budget_s) + (max(costs) if costs else 0.0))
    return total


def export_ci_parity_check(cwd: str | Path | None = None, *, python: str | None = None, timeout: int | None = None,
                           base_env: dict[str, str] | None = None,
                           verdict_store: str | Path | None = None,
                           admit: Callable[[str], Any] | None = None,
                           timing_store: str | Path | None = None,
                           slot_wait_s: float | None = None,
                           progress: Callable[[str], None] | None = None,
                           on_admitted: Callable[[], None] | None = None,
                           on_sized: Callable[[float], None] | None = None) -> Callable[[str, str], dict[str, Any]]:
    """Real default for `deliverable(scoped_check=)`: judge the head the way CI does. Export it, prime the
    hermetic state CI primes, then - in a SCRUBBED environment - run (1) every `cli.py --check-*` keeper CI
    runs as a blocking step, (2) the real-tree keeper tests (`ci_keeper_test_ids`) and (3) the suites of the
    suites gate_sweep selects for the diff (`select_ci_suites`: the ONE selector) plus the toolkit tests that read the
    live tree (`live_tree_test_ids`), all against the tree of the MERGE of the head into origin/dev (`merge_tree_sha`),
    inside a wall-clock budget (what is skipped or over budget is named, never dropped). A ledger-only diff runs no suite. Everything is
    derived from the head's own workflow + tests. Runs inside ONE machine-wide heavy slot (`admit`, default
    hw_admission.heavy_slot); not admitted = UNMEASURED, never green. Minutes: the
    branch steward runs it once and files the `ci-parity:<id>` ref it returns; the run APPENDS a verdict record
    to the store (full head sha, head tree, test.yml blob, interpreter, flags, tests/suites, result) and the
    guardian only resolves the ref (`validate_verdict_ref`).

    Time limits are the SAME declared per-gate budgets the merged-tip gates use (`gate_budget`: `ci_parity:export`,
    `ci_parity:prime:<flag>`, `ci_parity:keeper:<flag>`, `ci_parity:pytest`, `ci_parity:suite:<label>`), each with ONE
    retry at x1.5 when it times out; a stage that times out twice is `UNMEASURED` naming the stage (never green).
    `timeout=` overrides every stage."""
    py = python or sys.executable
    slot = admit or (lambda job: _hw_slot(job, wait_s=slot_wait_s, progress=progress))
    cs = _sibling("ci_scope")
    if timing_store is None and verdict_store is not None:  # a hermetic verdict store gets a hermetic timing store beside it
        timing_store = Path(verdict_store).parent / STAGE_TIMING_STORE_NAME

    def budget(gate: str, files: list[str] | None = None) -> int:
        # Lazy, at RUN time: the steward PreToolUse hook loads this module by path with only the stdlib on sys.path and
        # builds this closure eagerly, so a `tools.` import here (or at module top) crashes every steward-class call closed.
        from tools.noctus.dev import gate_budget as _gate_budget
        if timeout is not None:
            return timeout
        measured = (_gate_budget.measured_file_costs(read_stage_timings(timing_store), gate[len("ci_parity:suite:"):])
                    if _gate_budget.per_file_gate(gate) else None)
        return _gate_budget.resolve_gate_budget(gate, files=files, measured=measured)

    def check(branch: str, head: str) -> dict[str, Any]:
        rc_d, diff_out, diff_err = _subprocess_git(cwd)("diff", "--name-only", f"origin/dev...{head}")
        if rc_d != 0:
            return {"ok": False, "detail": f"UNMEASURED: cannot list the paths the head changes vs origin/dev "
                                           f"(CI's suite selection depends on it): {_last_line(diff_err or '')}"}
        changed = diff_out.splitlines()
        scope = cs.classify(changed)
        mtree, why = merge_tree_sha(head, cwd)
        if mtree is None:
            return {"ok": False, "detail": f"UNMEASURED: cannot build the merge of {head[:9]} into origin/dev to judge it "
                                           f"(item 5 judges the MERGE, not the head): {why}"}
        with slot(f"deliverable:{branch}") as adm:
            if adm is not None and not getattr(adm, "admitted", True):
                return {"ok": False, "budget_exhausted": "queue", "retry_after_s": SCOPED_RETRY_AFTER_QUEUE_S,
                        "detail": slot_refusal_detail(adm)}
            if on_admitted is not None:
                on_admitted()   # the QUEUE clock stops here; the RUN clock starts
            return _parity_run(head, mtree, scope, changed)

    def _parity_run(head: str, mtree: str, scope: Any, changed: list[str]) -> dict[str, Any]:
        tree = tempfile.mkdtemp(prefix="noc-ci-parity-")
        sandbox = tempfile.mkdtemp(prefix="noc-sandbox-home-")
        try:
            err = _export_tree(mtree, tree, cwd, budget("ci_parity:export"))
            if err:
                return {"ok": False, "detail": f"UNMEASURED: {err}"}
            wf = Path(tree) / CI_WORKFLOW_REL
            if not wf.is_file():
                return {"ok": False, "detail": f"UNMEASURED: {CI_WORKFLOW_REL} missing at the head - the CI-blocking set cannot be derived"}
            text = wf.read_text(encoding="utf-8")
            try:
                env = sandbox_env(export_env(tree, base_env, text), sandbox, ci_job_env(text))
            except OSError as exc:
                return {"ok": False, "detail": f"UNMEASURED: sandbox setup failed: {exc}"[:240]}
            iso = seed_isolation_error(py, tree, env)
            if iso:
                return {"ok": False, "detail": f"UNMEASURED: {iso}"}
            gerr = _git_init_export(tree, head, budget("ci_parity:export"))
            if gerr:
                return {"ok": False, "detail": f"UNMEASURED: {gerr}"}
            flags, prime = ci_blocking_flags(text), ci_prime_flags(text)
            tool_dir = Path(tree) / "mcp" / "noctusai"
            failed: list[str] = []
            failed_items: list[str] = []   # keeper flags / suite labels that went red (recorded on the verdict)
            failed_tests: list[str] = []   # the failing pytest node ids
            excerpts: list[dict[str, str]] = []   # per failing id: its pytest block + summary line (failure_excerpts)
            missing_mods: set[str] = set()   # modules the INTERPRETER lacks: a harness problem, never a red on the code
            stage_errors: list[dict[str, Any]] = []   # a red stage that named NO failing test: rc + output tail + export
            unmeasured: list[str] = []   # real-Postgres proofs that SKIPPED (not run), named in the detail

            def run(gate: str, argv: list[str], where: Path,
                    extra: tuple[tuple[str, str], ...] = ()) -> subprocess.CompletedProcess:
                from tools.noctus.dev import gate_budget as _gate_budget
                files = _gate_budget.test_files(argv) if _gate_budget.per_file_gate(gate) else None
                first = budget(gate, files)
                budgets = [first, _gate_budget.retry_budget(first)]
                if files is not None:  # `-v` names the running tests of a killed stage; `--durations` measures each file
                    argv = [a for a in argv if a != "-q"] + ["-v", "--durations=0", "--durations-min=0.5"]
                basis = (f"derived ({_gate_budget.PER_FILE_FIXED_S}s + {_gate_budget.PER_FILE_HEADROOM} x measured seconds of "
                         f"{len(files)} selected files)" if files is not None and timeout is None else "declared row")
                spent, partial = 0.0, None
                for b in budgets:
                    t0 = time.monotonic()
                    try:
                        r = subprocess.run(argv, capture_output=True, text=True, timeout=b, check=False, cwd=str(where),
                                           env={**env, **dict(extra)})
                    except subprocess.TimeoutExpired as exc:
                        spent += time.monotonic() - t0
                        partial = exc.stdout if exc.stdout is not None else exc.output
                        continue
                    if files is not None:
                        record_stage_timing(timing_store, {"gate": gate[len("ci_parity:suite:"):], "files": len(files),
                                                           "elapsed_s": round(time.monotonic() - t0, 1), "budget_s": b,
                                                           "completed": True, "rc": r.returncode,
                                                           "file_s": _gate_budget.parse_file_durations(r.stdout)})
                    return r
                if files is not None:
                    record_stage_timing(timing_store, {"gate": gate[len("ci_parity:suite:"):], "files": len(files),
                                                       "elapsed_s": round(spent, 1), "budget_s": budgets[-1],
                                                       "completed": False, "rc": None})
                raise _CiParityTimeout(gate, budgets, spent, basis, running_tests(partial))

            def pytest_failures(r: subprocess.CompletedProcess, label: str) -> list[str]:
                names = re.findall(r"^(?:FAILED|ERROR) (\S+)", r.stdout or "", flags=re.M)  # ERROR = setup/collection error
                failed_items.append(label)
                failed_tests.extend(names)
                excerpts.extend(failure_excerpts(r.stdout, names))
                missing_mods.update(harness_missing_modules((r.stdout or "") + chr(10) + (r.stderr or "")))
                if not names:
                    stage_errors.append(stage_error_record(label, r, tree))
                return [f"{label} {n}" for n in names] or [f"{label} pytest exit {r.returncode}: {_last_line((r.stdout or '') + chr(10) + (r.stderr or ''))}"]

            for f in prime:
                r = run(f"ci_parity:prime:{f}", [py, "cli.py", f], tool_dir)
                if r.returncode != 0:
                    return {"ok": False, "detail": f"UNMEASURED: CI's prime step `cli.py {f}` failed in the hermetic export "
                                                   f"(exit {r.returncode}):\n{meaningful_tail((r.stdout or '') + chr(10) + (r.stderr or ''))}"}
            for f in flags:
                r = run(f"ci_parity:keeper:{f}", [py, "mcp/noctusai/cli.py", f], Path(tree))
                if r.returncode != 0:
                    failed.append(f"keeper {f}: {_last_line((r.stdout or '') + chr(10) + (r.stderr or ''))}")
                    failed_items.append(f)
            tests = ci_keeper_test_ids(tool_dir / "tests")
            n_executed = 0
            if tests:
                r = run("ci_parity:pytest", [py, "-m", "pytest", "-q", "-p", "no:cacheprovider", *tests], tool_dir)
                n_executed += _pytest_counts(r.stdout)
                if r.returncode != 0:
                    failed += pytest_failures(r, "test")
            sel = select_ci_suites(tree, changed, py)
            suites: list[CiSuite] = list(sel["suites"])
            skipped: list[dict[str, str]] = list(sel["skipped"])
            live = live_tree_test_ids(tool_dir / "tests") if scope.run_heavy else []
            guard = migration_guard_suite(tree, changed)
            if guard is not None:
                why = link_pglite(tree, cwd or Path.cwd())
                if why:
                    return {"ok": False, "detail": f"UNMEASURED: the diff touches migrations, so {guard.label} must run, "
                                                   f"but {why}"}
                suites = suites + [guard]
            elif any(suite_needs_pglite(tree, x) for x in suites):
                why = link_pglite(tree, cwd or Path.cwd())
                if why:
                    return {"ok": False, "detail": f"UNMEASURED: a selected suite has pglite-fixture tests, so PGlite must "
                                                   f"be wired in the export (ci_parity:link_pglite), but {why}"}
            if live:
                r = run("ci_parity:livetree", [py, "-m", "pytest", "-q", "-p", "no:cacheprovider", *live], tool_dir)
                n_executed += _pytest_counts(r.stdout)
                if r.returncode != 0:
                    failed += pytest_failures(r, "livetree")
            budget_s = int(os.environ.get(SUITE_BUDGET_ENV) or SUITE_BUDGET_DEFAULT_S)
            if on_sized is not None:   # size the RUN budget from the same declared / derived per-stage costs the stages use
                on_sized(derive_run_budget_s(
                    budget, n_flags=len(flags), n_prime=len(prime), has_tests=bool(tests), has_live=bool(live),
                    suites=[(f"ci_parity:suite:{x.label}", x) for x in suites], suite_budget_s=budget_s))
            started, ran_suites = time.monotonic(), []
            for s in suites:
                if time.monotonic() - started >= budget_s:
                    skipped.append({"label": s.label, "reason": f"over the {budget_s}s suite budget ({SUITE_BUDGET_ENV})"})
                    continue
                r = run(f"ci_parity:suite:{s.label}", [py, *s.argv], Path(tree) / s.cwd, s.env)
                ran_suites.append(s.label)
                n_executed += _pytest_counts(r.stdout)
                if r.returncode != 0:
                    failed += pytest_failures(r, s.label)
                m = re.search(r"^REAL-PG-UNMEASURED: (\d+) ", r.stdout or "", flags=re.M)
                if m:  # a skipped real-Postgres proof is not a pass (the queue hung on tests that never ran locally)
                    unmeasured.append(f"{s.label}: {m.group(1)} real-Postgres test(s) skipped")
            n_tests = len(tests)
            tests = tests + [f"livetree:{i}" for i in live] + ran_suites
            partial = [k for k in skipped if "budget" in k["reason"]]
            diff_scope = {"describe": cs.describe(scope), "run_heavy": bool(scope.run_heavy), "changed_files": len(changed),
                          **sel["scope"]}
            warnings: list[str] = []
            if scope.run_heavy and not ran_suites and not live:
                warnings.append("WARNING: heavy diff scope but 0 suites ran - the verdict judged only the keepers")
            ran = (f"{len(flags)} CI-blocking keeper flag(s) + {n_tests} real-tree keeper test(s) + {len(live)} live-tree "
                   f"toolkit test(s) + {len(ran_suites)} selected suite(s) [{n_executed} tests executed] "
                   f"({cs.describe(scope)}; merge of {head[:9]} into origin/dev), env-scrubbed")
            if skipped:
                ran += "; NOT RUN (" + "; ".join(f"{k['label']}: {k['reason']}" for k in skipped[:6]) + (" ..." if len(skipped) > 6 else "") + ")"
            if partial:
                ran += f"; PARTIAL: {len(partial)} suite(s) over the budget"
            ran += "".join(f"; {w}" for w in warnings)
            telemetry = {"suites_ran": ran_suites, "tests_ran": n_executed, "diff_scope": diff_scope,
                         "skipped": skipped, "partial": bool(partial), "warnings": warnings, "merge_tree": mtree,
                         "livetree_tests": len(live), "failing_items": list(failed_items),
                         "failing_tests": list(failed_tests), "failure_excerpts": excerpts[:FAILURE_EXCERPT_MAX],
                         "stage_errors": list(stage_errors)}
            git = _subprocess_git(cwd)
            rc_t, head_tree, _e = git("rev-parse", "--verify", "--quiet", f"{head}^{{tree}}")
            rc_b, wf_blob, _e = git("rev-parse", "--verify", "--quiet", f"{head}:{CI_WORKFLOW_REL}")
            if rc_t != 0 or rc_b != 0:
                return {"ok": False, "detail": "UNMEASURED: cannot resolve the head tree / test.yml blob to record the verdict"}
            ref = record_verdict(verdict_store, head=head, tree=head_tree.strip(), workflow_blob=wf_blob.strip(),
                                 interpreter=f"{py} {sys.version.split()[0]}", flags=flags, tests=tests, ok=not failed,
                                 telemetry=telemetry)
            if unmeasured:
                ran += f"; UNMEASURED (skipped, not green): {'; '.join(unmeasured)} -- CI runs them with NOC_REQUIRE_REAL_PG=1"
            if failed and missing_mods:
                return {"ok": False, "detail": f"UNMEASURED: the interpreter {py} lacks {sorted(missing_mods)}, so the red "
                                               f"judges the SETUP, not the code (run through the toolkit venv: "
                                               f"mcp/noctusai/.venv/bin/python, or install requirements.txt); {ran}",
                        "failed": failed, "missing_modules": sorted(missing_mods), "unmeasured": unmeasured, "verdict_ref": ref, **telemetry}
            if failed:
                return {"ok": False, "detail": f"{ran}; RED: {', '.join(failed[:8])}", "failed": failed,
                        "ran": {"flags": flags, "tests": tests}, "unmeasured": unmeasured, "verdict_ref": ref, **telemetry}
            return {"ok": True, "detail": f"{ran}; green", "ran": {"flags": flags, "tests": tests}, "unmeasured": unmeasured, "verdict_ref": ref, **telemetry}
        except _CiParityTimeout as exc:
            return {"ok": False, "detail": f"UNMEASURED: {exc}"}
        except (OSError, subprocess.SubprocessError) as exc:
            return {"ok": False, "detail": f"UNMEASURED: {type(exc).__name__}: {exc}"[:240]}
        finally:
            shutil.rmtree(tree, ignore_errors=True)
            shutil.rmtree(sandbox, ignore_errors=True)
    return check


def _strict_ancestor(git: GitFn, local: str, remote_sha: str, remote: str, branch: str, fetch: bool = True) -> bool:
    """True when `local` is a STRICT ancestor of `remote_sha` (nothing local-only). Fetches the remote object when absent."""
    if local == remote_sha:
        return False
    if git("cat-file", "-e", f"{remote_sha}^{{commit}}")[0] != 0:
        if not fetch or git("fetch", "--quiet", "--no-write-fetch-head", remote, f"refs/heads/{branch}")[0] != 0:
            return False
        if git("cat-file", "-e", f"{remote_sha}^{{commit}}")[0] != 0:
            return False
    return git("merge-base", "--is-ancestor", local, remote_sha)[0] == 0


def deliverable(branch: str, *, git: GitFn | None = None, cwd: str | Path | None = None,
                remote: str = "origin", dev_branch: str = "dev", head_sha: str | None = None,
                verdict_ref: str | None = None, fetch: bool = True,
                derived_check: Callable[[str], dict[str, Any]] | None = None,
                scoped_check: Callable[[str, str], dict[str, Any]] | None = None,
                verdict_store: str | Path | None = None,
                cli_help_check: Callable[[str], dict[str, Any]] | None = None,
                ci_client: Any = None, stage: str = "filing") -> dict[str, Any]:
    """The delivery contract: six read-only checks, `verdict` deliverable | needs_resync.
    (Items 6-7 - `FILING_ITEMS` - are added by the steward store at filing time: `filing_checks`.)
    `stage` tags the refusal telemetry: 'filing' (request / deliverable) or 'enqueue' (task_branch's backstop).

    1 head_pushed_clean - local head == origin/<branch> AND the branch's worktree has no real dirt.
    2 merge_buildable   - origin/<dev> is an ancestor of the head OR `git merge-tree` against it is clean
                          (NOT strictly 0-behind: demanding that livelocks while dev moves).
    3 migrations_free   - no migration number the branch adds is claimed by a different file in the
                          composed tree (the head, or the merge-tree result when it is behind).
    4 derived_current   - the regenerated artifacts (project-history, promotions-index; NOT kb-counts: composed) are current AT the head.
    5 scoped_green      - passes with no verdict at all (the merge queue tests it on GitHub, 2026-12-08). When one IS given:
                          a `scoped_check(branch, head)` passes (`export_ci_parity_check`: the CI-blocking
                          keeper set + the real-tree keeper tests, env-scrubbed, both DERIVED from the head's
                          CI definition) OR the request's `verdict_ref` records exactly that run
                          (`validate_verdict_ref`: a `ci-parity:<id>` that resolves to a verdict record for this exact head).
    8 guide_cochange    - the help-chat guide co-change keeper on the COMPOSED range (the branch's commits as the queue
                          will replay them onto origin/<dev>: a guide is owed when it exists in dev or the commit's
                          parent), judged as ONE delivery (`compliance.judge_guide_cochange_delivery`, the SAME logic the
                          CI range leg runs). A miss names the guide(s) and the behaviour files; the fix is ONE more
                          commit updating the guide on the same branch (2026-12-14, the followup-cadencia ejection).

    Never raises (a probe that cannot run fails its item as UNMEASURED) and never writes a work tree."""
    git = _ReadOnlyGit(git or _subprocess_git(cwd))
    items: list[dict[str, Any]] = []
    out: dict[str, Any] = {"branch": branch, "head_sha": None, "dev_sha": None, "introduced_migrations": []}

    def local_ref(ref: str) -> str | None:
        rc, o, _e = git("rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
        return o.strip() if rc == 0 and o.strip() else None

    # -- 1. head pushed + tree clean ------------------------------------------------------------
    head = None
    try:
        head = local_ref(f"refs/heads/{branch}")
        out["head_sha"] = head
        problems: list[str] = []
        notes: list[str] = []
        if not head:
            problems.append(f"branch {branch} does not exist locally")
        else:
            rc, o, e = git("ls-remote", "--heads", remote, f"refs/heads/{branch}")
            remote_sha = o.split()[0] if rc == 0 and o.strip() else None
            behind_remote: str | None = None   # remote head when the local ref is a STRICT ancestor of it
            if rc != 0:
                problems.append(f"cannot read {remote}/{branch} ({(e or o).strip()[:120]})")
            elif not remote_sha:
                problems.append(f"{branch} is not pushed to {remote}")
            elif remote_sha != head:
                if _strict_ancestor(git, head, remote_sha, remote, branch, fetch):
                    behind_remote = remote_sha   # nothing local-only: judged below, once the worktree is known clean
                else:
                    problems.append(f"unpushed: local {branch} is {head[:9]}, {remote}/{branch} is {remote_sha[:9]}")
            wt = _worktree_of(git, branch)
            if wt:
                rc, o, e = git("--no-optional-locks", "status", "--porcelain", cwd=wt)
                if rc != 0:
                    problems.append(f"cannot read the worktree status of {wt} ({e.strip()[:120]})")
                else:
                    benign, real = _sibling("_benign_stash").classify_porcelain(o or "")
                    untracked = sum(1 for ln in (o or "").splitlines() if ln.startswith("??"))
                    if real:
                        problems.append(f"dirty tree in {wt}: {', '.join(real[:6])}{' ...' if len(real) > 6 else ''}")
                    else:
                        notes.append(f"worktree clean ({len(benign)} benign artifact(s), {untracked} untracked, none part of the head)")
            else:
                notes.append("no worktree holds the branch (nothing to dirty)")
            if behind_remote and not problems:
                # An engineer pushed `HEAD:<branch>` from an agent worktree; the start worktree's local ref is still at the
                # base. Nothing is local-only and the tree is clean, so origin's head IS the delivery: judge it (read-only).
                notes.append(f"local {branch} ({head[:9]}) is a strict ancestor of {remote}/{branch}: judging {remote}'s head")
                head = behind_remote
                out["head_sha"] = head
            elif behind_remote:
                problems.append(f"unpushed: local {branch} is {head[:9]}, {remote}/{branch} is {behind_remote[:9]} "
                                "(local is behind but the worktree is not clean)")
            if head_sha:
                # FULL-sha equality (an abbreviation is expanded first): a 7-char prefix is forgeable by grinding
                rc_h, full_h, _e = git("rev-parse", "--verify", "--quiet", f"{head_sha}^{{commit}}")
                if rc_h != 0 or full_h.strip() != head:
                    problems.append(f"the request names head {head_sha[:9]} but {branch} is at {head[:9]} (re-request)")
        items.append(_item(1, DELIVERABLE_ITEMS[0], not problems,
                           "; ".join(problems) if problems else f"{head[:9]} is pushed to {remote}; " + "; ".join(notes)))
    except Exception as exc:  # noqa: BLE001 - an unmeasurable item fails, loudly
        items.append(_unmeasured(1, DELIVERABLE_ITEMS[0], exc))

    # -- 2. merge-buildable -------------------------------------------------------------------
    composed_tree: str | None = None
    dev = None
    try:
        if fetch:
            git("fetch", "--quiet", "--no-write-fetch-head", remote, dev_branch)
        dev = local_ref(f"refs/remotes/{remote}/{dev_branch}")  # fully qualified: a branch/tag NAMED origin/dev must not win
        out["dev_sha"] = dev
        if not head or not dev:
            items.append(_item(2, DELIVERABLE_ITEMS[1], False,
                               f"cannot resolve {'the branch head' if not head else f'{remote}/{dev_branch}'}"))
        elif git("merge-base", "--is-ancestor", dev, head)[0] == 0:
            rc, o, _e = git("rev-parse", "--verify", "--quiet", f"{head}^{{tree}}")
            composed_tree = o.strip() if rc == 0 and o.strip() else None
            items.append(_item(2, DELIVERABLE_ITEMS[1], True, f"contains {remote}/{dev_branch} ({dev[:9]})"))
        else:
            rc, behind, _e = git("rev-list", "--count", f"{head}..{dev}")
            n_behind = behind.strip() if rc == 0 else "?"
            cm = compose_merge(git, dev, head, attr_tree=dev)
            drv = cm["resolved_by_driver"]
            names = ", ".join(r["path"] + " [" + r["driver"] + "]" for r in drv[:4])
            via = f"; {len(drv)} path(s) resolved by merge driver ({names})" if drv else ""
            if cm["rc"] == 0 and cm["tree"]:
                composed_tree = cm["tree"]
                items.append(_item(2, DELIVERABLE_ITEMS[1], True,
                                   f"{n_behind} behind {remote}/{dev_branch}, `git merge-tree` is clean (the queue composes it; no rebase needed){via}",
                                   resolved_by_driver=drv))
            elif cm["rc"] == 1:
                files = cm["conflicts"]
                items.append(_item(2, DELIVERABLE_ITEMS[1], False,
                                   f"{n_behind} behind {remote}/{dev_branch} and the merge CONFLICTS in "
                                   f"{', '.join(files[:8]) or '(see git merge-tree)'}: the branch steward must merge "
                                   f"{remote}/{dev_branch} into the branch, resolve, push, and re-request{via}",
                                   conflicts=files, resolved_by_driver=drv))
            else:
                items.append(_item(2, DELIVERABLE_ITEMS[1], False,
                                   f"UNMEASURED: merge-tree exit {cm['rc']}: {cm['why']}"))
    except Exception as exc:  # noqa: BLE001
        items.append(_unmeasured(2, DELIVERABLE_ITEMS[1], exc))

    # -- 3. migration numbers free -----------------------------------------------------------
    try:
        if not (head and dev and composed_tree):
            items.append(_item(3, DELIVERABLE_ITEMS[2], False, "not measurable: no composed tree (see merge_buildable)"))
        else:
            rc, mb, _e = git("merge-base", dev, head)
            base = mb.strip() if rc == 0 and mb.strip() else dev
            rc, o, e = git("diff", "--no-renames", "--name-only", "--diff-filter=A", base, head)
            if rc != 0:
                raise RuntimeError(f"git diff failed: {e.strip()[:120]}")
            introduced = sorted(p.strip() for p in o.splitlines()
                                if p.strip().endswith(".sql") and "/backend/migrations/" in p.strip())
            out["introduced_migrations"] = introduced
            if not introduced:
                items.append(_item(3, DELIVERABLE_ITEMS[2], True, "the branch adds no migration"))
            else:
                dirs = sorted({p.rsplit("/", 1)[0] for p in introduced})
                listing: dict[str, list[str]] = {d: [] for d in dirs}
                for d in dirs:
                    rc, o, e = git("ls-tree", "--name-only", composed_tree, f"{d}/")
                    if rc != 0:
                        raise RuntimeError(f"git ls-tree {d} failed: {e.strip()[:120]}")
                    listing[d] = [x.rsplit("/", 1)[-1] for x in o.splitlines() if x.strip()]
                from tools.noctus.dev.task_branch import migration_number_collisions
                clashes = migration_number_collisions(listing, introduced)
                if clashes:
                    items.append(_item(3, DELIVERABLE_ITEMS[2], False,
                                       "; ".join(f"{c['directory']}: number {c['number']} claimed by {', '.join(c['names'])}"
                                                 for c in clashes[:4])
                                       + f" - renumber the branch's own file(s) on top of {remote}/{dev_branch}, push, re-request",
                                       collisions=clashes))
                else:
                    items.append(_item(3, DELIVERABLE_ITEMS[2], True,
                                       f"{len(introduced)} added migration number(s) are free in the composed tree"))
    except Exception as exc:  # noqa: BLE001
        items.append(_unmeasured(3, DELIVERABLE_ITEMS[2], exc))

    # -- 4. derived files current at the head ------------------------------------------------
    try:
        if not head:
            items.append(_item(4, DELIVERABLE_ITEMS[3], False, "not measurable: the branch head does not resolve"))
        else:
            res = (derived_check or export_derived_check(cwd))(head)
            ok4 = bool(res.get("ok") and res.get("measured", True))
            detail4, arts4 = str(res.get("detail") or ""), list(res.get("results") or [])
            # 4b (folded in): when the delivery changes mcp/noctusai/cli.py, `cli.py --help` of the HEAD must exit 0
            rc_d, changed, _e = git("diff", "--name-only", f"{dev}...{head}") if dev else (1, "", "")
            if rc_d != 0 or CLI_REL in changed.splitlines():
                hres = (cli_help_check or export_cli_help_check(cwd))(head)
                hok = bool(hres.get("ok") and hres.get("measured", True))
                arts4.append({"name": "cli-help", "ok": hok, "measured": hres.get("measured", True), "skipped": False,
                              "detail": hres.get("detail", "")})
                _emit_gate_event("deliverable:cli-help", "pass" if hok else "deny", branch, hres.get("detail", ""))
                ok4 = ok4 and hok
                detail4 += f"; cli.py --help: {hres.get('detail', '')}" if not hok else "; cli.py --help: ok"
            else:
                arts4.append({"name": "cli-help", "ok": True, "measured": True, "skipped": True,
                              "detail": f"skipped: {CLI_REL} is not in the diff vs {remote}/{dev_branch}"})
                detail4 += f"; cli.py --help: skipped ({CLI_REL} not in the diff vs {remote}/{dev_branch})"
            items.append(_item(4, DELIVERABLE_ITEMS[3], ok4, detail4, artifacts=arts4))
    except Exception as exc:  # noqa: BLE001
        items.append(_unmeasured(4, DELIVERABLE_ITEMS[3], exc))

    # -- 5. scoped keepers/tests, judged the way CI judges them -------------------------------
    try:
        if scoped_check is not None and head:
            res = scoped_check(branch, head)
            items.append(_item(5, DELIVERABLE_ITEMS[4], bool(res.get("ok")), str(res.get("detail") or "scoped check ran"),
                               **({"verdict_ref": res["verdict_ref"]} if res.get("verdict_ref") else {})))
        else:
            tree5 = None
            if head:
                rc5, o5, _e5 = git("rev-parse", "--verify", "--quiet", f"{head}^{{tree}}")
                tree5 = o5.strip() if rc5 == 0 and o5.strip() else None
            ok5, why5 = validate_verdict_ref(verdict_ref, head, verdict_store, tree5, ci_client)
            items.append(_item(5, DELIVERABLE_ITEMS[4], ok5, why5,
                               **({"pending": True} if not ok5 and why5.startswith(_sibling("ci_verdict").PENDING_PREFIX) else {})))
    except Exception as exc:  # noqa: BLE001
        items.append(_unmeasured(5, DELIVERABLE_ITEMS[4], exc))

    # -- 8. help-chat guides co-change, on the COMPOSED range -------------------------------
    try:
        if not (head and dev and composed_tree):
            items.append(_item(GUIDE_ITEM_N, DELIVERABLE_ITEMS[5], False,
                               "not measurable: no composed tree (see merge_buildable)"))
        else:
            items.append(guide_cochange_item(git, dev, head, composed_tree, branch=branch, stage=stage))
    except Exception as exc:  # noqa: BLE001
        items.append(_unmeasured(GUIDE_ITEM_N, DELIVERABLE_ITEMS[5], exc))

    failing = [i["name"] for i in items if not i["ok"]]
    if failing:
        _record_failing_items(branch, items, stage=stage)
    pending_only = failing == [DELIVERABLE_ITEMS[4]] and any(i.get("pending") for i in items)
    return {**out, "ok": not failing,
            "verdict": "deliverable" if not failing else "pending_ci" if pending_only else "needs_resync",
            "items": items, "failing": failing, "kb": KB_POINTER}


def guide_cochange_commits(git: GitFn, base: str, head: str) -> list[tuple[str, list[str], str]]:
    """`(sha, files, message)` for every non-merge commit of `base..head`, oldest first (read-only git)."""
    rc, o, e = git("rev-list", "--reverse", "--no-merges", f"{base}..{head}")
    if rc != 0:
        raise RuntimeError(f"git rev-list {base[:9]}..{head[:9]} failed: {e.strip()[:120]}")
    commits = []
    for sha in o.split():
        rc_f, files, e_f = git("diff", "--no-renames", "--name-only", "--diff-filter=ACMRD", f"{sha}^", sha)
        rc_m, msg, e_m = git("log", "-1", "--format=%B", sha)
        if rc_f != 0 or rc_m != 0:
            raise RuntimeError(f"cannot read commit {sha[:9]}: {(e_f or e_m).strip()[:120]}")
        commits.append((sha, [f for f in files.splitlines() if f.strip()], msg))
    return commits


def _guide_event(outcome: str, branch: str, stage: str, reason: str = "") -> None:
    """Telemetry for item 8: class `guide-cochange-at-<stage>` (filing | enqueue), so the trend shows guide misses
    caught at filing instead of ejected by the queue. Never raises; never changes the verdict."""
    ga = _refusal_telemetry()
    rec = getattr(ga, "record_event", None)
    if rec is None:
        return
    st = stage or "filing"
    with contextlib.suppress(Exception):
        rec("guide-cochange", outcome, kind="deliverable", target=branch[:200], reason=reason[:300],
            source="deliverable", class_key=f"guide-cochange-at-{st}" if outcome == "deny" else "")


def guide_cochange_item(git: GitFn, dev: str, head: str, composed_tree: str, *, branch: str = "",
                        stage: str = "filing") -> dict[str, Any]:
    """Item 8 `guide_cochange`: the branch's commits judged as the queue will judge them AFTER composing them onto
    `dev` - a commit owes a guide that exists in dev or in its own parent, guides derived from the composed tree -
    as ONE delivery (`compliance.judge_guide_cochange_delivery`, never a copy of the keeper). Raises when unmeasurable
    (the caller turns that into an UNMEASURED item)."""
    from tools.noctus.dev import compliance
    name = DELIVERABLE_ITEMS[5]
    rc, mb, _e = git("merge-base", dev, head)
    base = mb.strip() if rc == 0 and mb.strip() else dev
    commits = guide_cochange_commits(git, base, head)
    if not commits:
        return _item(GUIDE_ITEM_N, name, True, "the branch adds no non-merge commit")
    derived = compliance.derive_help_chat_guides_at(Path("."), composed_tree, git=git)

    def existed(sha: str, guide: str) -> bool:
        return git("cat-file", "-e", f"{dev}:{guide}")[0] == 0 or git("cat-file", "-e", f"{sha}^:{guide}")[0] == 0

    issues = compliance.judge_guide_cochange_delivery(commits, existed=existed, derived=derived)
    owing = [i for i in issues if i.get("severity") == "high"]
    if owing:
        detail = " | ".join(i["issue"] for i in owing)
        _guide_event("deny", branch, stage, detail)
        return _item(GUIDE_ITEM_N, name, False, detail,
                     guides=[g for i in owing for g in i.get("missing", [])],
                     changed=[c for i in owing for c in i.get("changed", [])][:20])
    _guide_event("pass", branch, stage)
    warn = [i for i in issues if i.get("severity") != "high"]
    return _item(GUIDE_ITEM_N, name, True,
                 f"{len(commits)} commit(s) judged on the composed range: no help-chat guide owed"
                 + (f"; {len(warn)} warning(s): " + "; ".join(i["issue"][:120] for i in warn[:2]) if warn else ""))


def ac_trace_item(git: GitFn, head: str | None, *, remote: str = "origin", dev_branch: str = "dev",
                  today: Any = None, source: str = "filing") -> dict[str, Any]:
    """Item 7 `ac_test_trace`: the same `spec_trace.trace` task_branch enqueue runs, at filing. Fails only when the
    trace is BLOCKING (enforced mode + an untested acceptance criterion); inconclusive is reported, never a pass or fail
    the enqueue would not also make. Never raises."""
    n, name = 7, FILING_ITEMS[1]
    try:
        from tools.noctus.dev import spec_trace  # lazy: spec_trace -> decision_log
        if not head:
            return _item(n, name, False, "not measurable: the branch head does not resolve")
        rc, o, _e = git("rev-parse", "--verify", "--quiet", f"refs/remotes/{remote}/{dev_branch}^{{commit}}")
        dev = o.strip() if rc == 0 and o.strip() else None
        if not dev:
            return _item(n, name, False, f"not measurable: {remote}/{dev_branch} does not resolve")
        tr = spec_trace.trace(git, base=dev, head=head, today=today)
        spec_trace.record(tr, source=source)
    except Exception as exc:  # noqa: BLE001
        return _unmeasured(n, name, exc)
    if tr.get("blocking"):
        return _item(n, name, False, str(tr.get("fix") or "a cited spec has an untested acceptance criterion"))
    return _item(n, name, True, f"status={tr.get('status')} mode={tr.get('mode')}")


def filing_checks_default(slug: str, branch: str, head: str | None, score: dict[str, Any] | None = None, *,
                  auto: bool = False, git: GitFn | None = None, cwd: str | Path | None = None) -> list[dict[str, Any]]:
    """Items 6-7 for a filing (production default of `StewardStore(filing_checks=...)`). `auto=True` = a filing:
    an unscored engineer slice gets a provisional slice-scores row written (item 6 passes)."""
    gate = _sibling("slice_score_gate")
    return [gate.filing_item(slug, branch, head, score=score, auto=auto),
            ac_trace_item(_ReadOnlyGit(git or _subprocess_git(cwd)), head)]


def merge_filing_items(contract: dict[str, Any] | None, extra: list[dict[str, Any]], branch: str,
                       head: str | None = None) -> dict[str, Any]:
    """Append filing items 6-7 to a delivery contract and recompute ok / failing / verdict. Failing extras are recorded
    as FILING-stage refusals (telemetry: `gate_alignment.stage_split`)."""
    base = dict(contract) if contract is not None else {"branch": branch, "head_sha": head, "items": []}
    items = [*base.get("items", []), *extra]
    failing = [i["name"] for i in items if not i["ok"]]
    bad_extra = [i for i in extra if not i["ok"]]
    if bad_extra:
        _record_failing_items(branch, bad_extra, stage="filing")
    pending_only = failing == [DELIVERABLE_ITEMS[4]] and any(i.get("pending") for i in items)
    return {**base, "items": items, "failing": failing, "ok": not failing,
            "verdict": "deliverable" if not failing else "pending_ci" if pending_only else "needs_resync"}


def deliverable_refusal(result: dict[str, Any]) -> str:
    """One line naming every failing item and its detail (what a refusal message carries)."""
    bad = [i for i in result.get("items", []) if not i["ok"]]
    return "needs_resync - " + " | ".join(f"item {i['n']} {i['name']}: {i['detail']}" for i in bad)


# -- the MCP tool + CLI entry -----------------------------------------------

ACTIONS = ("status", "mine", "claim", "heartbeat", "handoff", "release", "request", "inbox", "ack",
           "role", "roles", "reconcile", "withdraw", "ask", "position", "decision", "deliverable", "verdicts", "notices")


EXIT_OK, EXIT_ERROR, EXIT_NEEDS_RESYNC = 0, 1, 3


def cli_exit_code(result: dict[str, Any]) -> int:
    """Process exit code for a steward result: 0 = done/filed, 3 = needs_resync (the delivery contract refused it: fix the
    named items on the branch and re-request), 1 = any other failure. A refusal must never read as success to a caller."""
    if result.get("status") == "needs_resync" or result.get("verdict") == "needs_resync":
        return EXIT_NEEDS_RESYNC
    return EXIT_OK if result.get("ok") else EXIT_ERROR


#: actions that run or judge with the toolkit and are refused (not just warned) when its checkout is far behind origin/dev
_TOOLKIT_GATED = frozenset({"claim", "ack", "reconcile", "handoff"})


def toolkit_gate(store: "StewardStore", action: str, run_scoped: bool = False) -> tuple[dict[str, Any] | None, str | None]:
    """`(refusal, warning)` for the toolkit checkout vs origin/dev. `claim` first FIXES it (fetch + fast-forward a clean
    checkout); the steward-class actions (`claim`, `ack`, `reconcile`, `handoff`, and a scoped run) are REFUSED with the
    exact fix command when it is >= 20 commits behind or any `mcp/noctusai/tools` file changed on origin/dev; every other
    action just carries the warning. An unreadable answer never refuses (unmeasurable is not red)."""
    check = getattr(store, "_toolkit_check", None)
    if check is None:
        return None, None
    try:
        v = check(action == "claim")
    except Exception as exc:  # noqa: BLE001 - a broken probe warns, never blocks
        return None, f"toolkit checkout vs origin/dev UNMEASURED ({type(exc).__name__}: {str(exc)[:120]})"
    msg = v.get("message") or None
    if v.get("fast_forwarded"):
        msg = f"steward toolkit fast-forwarded {v.get('fast_forwarded_commits')} commit(s) to origin/dev ({v.get('root')}); restart the MCP server to load it"
    gated = action in _TOOLKIT_GATED or (run_scoped and action in ("request", "deliverable"))
    if gated and v.get("refuse"):
        return {"ok": False, "status": "refused_toolkit_behind", "exit_code": 1, "toolkit": v, "error": msg}, msg
    return None, msg


#: The steward's files are per MACHINE. In a cloud session (Claude Code sets CLAUDE_CODE_REMOTE=true there) a write goes to
#: the container's own ~/.noctus, no steward reads it and it dies with the container: refused, never a false success.
CLOUD_ENV = "CLAUDE_CODE_REMOTE"
CLOUD_READS = frozenset({"status", "roles", "mine", "inbox", "deliverable", "verdicts"})
CLOUD_NOTE = "this is a cloud session: the steward's inbox is on the owner's machine, so what you see here is not it"


def cloud_refusal(action: str, branch: str | None, env: Mapping[str, str]) -> tuple[dict[str, Any] | None, str | None]:
    """`(refusal, warning)` when running in a cloud session; `(None, None)` on the owner's machine."""
    if (env.get(CLOUD_ENV) or "").strip().lower() != "true":
        return None, None
    if action in CLOUD_READS:
        return None, CLOUD_NOTE
    return {"ok": False, "status": "refused_cloud_session", "exit_code": 1, "error": (
        f"NOT FILED: {CLOUD_NOTE}; `{action}` here would be lost. Commit and push {branch or 'your branch'}, then tell the "
        "owner plainly that it still has to be filed: a session on the owner's machine runs release_steward action=request "
        f"slug=<slug> branch={branch or '<branch>'}.")}, None


def run_action(action: str, session_id: str | None, *, store: StewardStore | None = None,
               claude_pid: int | None = None, child_session: bool = False,
               env: Mapping[str, str] | None = None, **kw: Any) -> dict[str, Any]:
    cloud, cloud_warning = cloud_refusal(action, kw.get("branch") or (kw.get("branches") or [None])[0],
                                         os.environ if env is None else env)
    if cloud is not None:
        return cloud
    store = store or StewardStore()
    refusal, warning = toolkit_gate(store, action, bool(kw.get("run_scoped")))
    if refusal is not None:
        return refusal
    res = _run_action(action, session_id, store=store, claude_pid=claude_pid, child_session=child_session, **kw)
    for w in (warning, cloud_warning):
        if w and isinstance(res, dict):
            res.setdefault("warnings", []).append(w)
    return res


def _run_action(action: str, session_id: str | None, *, store: StewardStore,
                claude_pid: int | None = None, child_session: bool = False, **kw: Any) -> dict[str, Any]:
    if action != "status":
        store.role_touch(session_id, claude_pid)
    if action == "status":
        return store.status(session_id)
    if action == "mine":
        return store.mine(session_id, include_done=bool(kw.get("include_done")))
    if action == "claim":
        return store.claim(session_id or "", kw.get("name"), kw.get("reason"), claude_pid,
                           kw.get("ttl_s"), child_session)
    if action == "heartbeat":
        return store.heartbeat(session_id)
    if action == "handoff":
        return store.handoff(session_id, kw.get("to_session_id"), kw.get("to_name"), kw.get("notes"))
    if action == "release":
        return store.release(session_id, kw.get("notes"))
    if action == "request":
        return store.request(session_id, kw.get("slug") or "", name=kw.get("name"), branch=kw.get("branch"),
                             head_sha=kw.get("head_sha"), products=kw.get("products"),
                             migrations=bool(kw.get("migrations")), notes=kw.get("notes"),
                             inline_reason=kw.get("inline_reason"), inline_note=kw.get("inline_note"), branches=kw.get("branches"),
                             verdict_ref=kw.get("verdict_ref"), run_scoped=bool(kw.get("run_scoped")),
                             score=kw.get("score"), supersedes=kw.get("supersedes"))
    if action == "deliverable":
        return store.check_deliverable(kw.get("slug"), kw.get("branch"), kw.get("head_sha"), kw.get("verdict_ref"),
                                    run_scoped=bool(kw.get("run_scoped")))
    if action == "verdicts":
        return verdict_report(kw.get("verdict_store"), store._events(), since=kw.get("since"))
    if action == "notices":
        after_h = (kw["deadline_min"] / 60.0) if kw.get("deadline_min") is not None else None
        return store.notices(session_id, kw.get("op"), kw.get("slug"), kw.get("outcome"), after_h)
    if action == "inbox":
        return store.inbox(include_done=bool(kw.get("include_done")))
    if action == "roles":
        return store.roles()
    if action == "role":
        if (kw.get("op") or "set") == "clear":
            return store.role_clear(session_id, kw.get("role") or "")
        return store.role_set(session_id, kw.get("role") or "", name=kw.get("name"), claude_pid=claude_pid,
                              to_session_id=kw.get("to_session_id"))
    if action == "reconcile":
        return store.reconcile(session_id, confirm=bool(kw.get("confirm")))
    if action == "withdraw":
        # notes OR reason: the reason is the note (2026-12-14: `--steward-reason` on a withdraw was an error)
        return store.withdraw(session_id, kw.get("slug") or "", kw.get("notes") or kw.get("reason"))
    if action == "ask":
        return store.ask(session_id, kw.get("slug") or "", kw.get("question") or "", kw.get("addressed_to"),
                         kw.get("deadline_min"))
    if action == "position":
        return store.position(session_id, kw.get("slug") or "", kw.get("notes") or "", kw.get("ref"))
    if action == "decision":
        return store.decide(session_id, kw.get("slug") or "", kw.get("notes") or "")
    if action == "ack":
        # notes OR reason (2026-12-14: `ack --steward-outcome withdrawn --steward-reason "..."` on an ejected request
        # returned status=error "needs notes" - the reason was given, under the other name)
        return store.ack(session_id, kw.get("slug") or "", kw.get("outcome") or "", kw.get("dev_sha"),
                         kw.get("notes") or kw.get("reason"), prod_sha=kw.get("prod_sha"))
    return _err(f"unknown action {action!r} ({'|'.join(ACTIONS)})")


#: Actions a stale server may still answer in-process (pure reads of the lease/role files, warned). Everything else
#: judges or writes, so on a stale server it re-runs on the code on disk (`register`, toolkit_freshness R4).
STALE_IN_PROCESS_ACTIONS = frozenset({"status", "roles"})


def steward_call_is_write(args: dict[str, Any]) -> bool:
    return (args.get("action") or "status") not in STALE_IN_PROCESS_ACTIONS


def steward_call(action: str = "status", name: str | None = None, reason: str | None = None,
                 ttl_s: int | None = None, to_session_id: str | None = None,
                 to_name: str | None = None, slug: str | None = None, branch: str | None = None,
                 head_sha: str | None = None, products: list[str] | None = None,
                 migrations: bool = False, notes: str | None = None, outcome: str | None = None,
                 dev_sha: str | None = None, include_done: bool = False,
                 inline_reason: str | None = None, inline_note: str | None = None, branches: list[str] | None = None,
                 role: str | None = None, op: str | None = None, confirm: bool = False,
                 question: str | None = None, addressed_to: str | None = None,
                 deadline_min: float | None = None, ref: str | None = None,
                 verdict_ref: str | None = None, run_scoped: bool = False, since: str | None = None, prod_sha: str | None = None,
                 score: dict | None = None, supersedes: str | None = None) -> dict:
    """The MCP tool's body: this server's session + its Claude process (the parent) as the caller."""
    return run_action(
        action, os.environ.get(SESSION_ENV), claude_pid=os.getppid(),
        child_session=os.environ.get("CLAUDE_CODE_CHILD_SESSION") == "1",
        name=name, reason=reason, ttl_s=ttl_s, to_session_id=to_session_id, to_name=to_name, slug=slug,
        branch=branch, head_sha=head_sha, products=products, migrations=migrations, notes=notes,
        outcome=outcome, dev_sha=dev_sha, include_done=include_done,
        inline_reason=inline_reason, inline_note=inline_note, branches=branches,
        role=role, op=op, confirm=confirm, question=question, addressed_to=addressed_to,
        deadline_min=deadline_min, ref=ref, verdict_ref=verdict_ref, run_scoped=run_scoped, since=since, prod_sha=prod_sha,
        score=score, supersedes=supersedes)


_GATED_STEWARD_CALL: Callable[..., dict] | None = None


def gated_steward_call() -> Callable[..., dict]:
    """`steward_call` behind `toolkit_freshness.refuse_gate` (built once, lazily: this file is also loaded by path
    from the hooks, where the `tools` package is not importable and no MCP call is ever made).

    A STALE server judges with the code it loaded, not the code on disk (2026-11-26: the kb-counts item left the
    delivery contract on 2026-11-18, yet servers started before that kept refusing on it - 42x across 6 sessions,
    class `deliverable:derived_current:...-kb-counts`). Every judging or writing action therefore re-runs in a fresh
    `cli.py --release-steward` subprocess when this process is stale (toolkit_freshness R4, result
    `executed_via=fresh_subprocess`); only `STALE_IN_PROCESS_ACTIONS` stay in-process, with the stale warning."""
    global _GATED_STEWARD_CALL
    if _GATED_STEWARD_CALL is None:
        from tools.noctus.dev import toolkit_freshness as _tf
        _GATED_STEWARD_CALL = _tf.refuse_gate("release_steward", write_predicate=steward_call_is_write)(steward_call)
    return _GATED_STEWARD_CALL


def register(server) -> None:
    @server.tool(
        name="noctus.dev.release_steward",
        description=(
            "The release steward: ONE elected LEADER session per machine handles CI queueing AND deploy (enqueue, "
            "landed, bless, promote, deploy, prod migrations); everyone else files deliveries and KEEPS BUILDING. "
            "action=status (who is steward, am I, my requests) | claim name= reason= [ttl_s=] (refused while a live "
            "other holder exists; stale after ttl or dead process; then ANNOUNCE via ListAgents+SendMessage) | "
            "heartbeat | handoff to_session_id=|to_name= | release | request slug= [branch= head_sha= products=[] "
            "migrations= notes= verdict_ref= inline_reason= inline_note= score={model, q:{Q1..Q7}, ...} supersedes=<older slug>] (OPEN to every session, NON-BLOCKING, returns at once; "
            "supersedes= closes the older request as withdrawn 'superseded by <slug>' once this filing is accepted; "
            "an unscored engineer slice gets its slice-scores row written IN this call - JUDGED from score= (the dispatch_log_completion payload) or, "
            "without it, PROVISIONAL from measured data (transcript tokens/tool uses/wall time, rework commits, changed files, red-evidence; "
            "Q1..Q7 null, source=auto-at-filing; a later judged row supersedes it): nothing to remember; "
            "re-requesting a slug keeps the latest head_sha; an inline-agent delivery >=100 LoC or >=3 files wants "
            "inline_reason=orchestrator_owned|single_coherent_voice|shared_state|owner_directed + inline_note, else a "
            "warning names the specialists to dispatch) | mine (my requests' outcomes) | inbox [include_done] (pending, grouped by "
            "requester, with the batched drain list) | ack slug= outcome=enqueued|landed|ejected|deployed|deploy_failed|withdrawn|needs_resync [dev_sha= prod_sha= (REQUIRED for deployed|deploy_failed) "
            "notes= or reason= (required for withdrawn|needs_resync)] (steward) | deliverable slug=|branch= [head_sha= verdict_ref= run_scoped=true] (READ-ONLY, open to all: the DELIVERY CONTRACT - head pushed + tree clean, merge-buildable (contains origin/dev OR merge-tree clean), migration numbers free, derived files current at the head, no RED verdict filed, 6 slice_scored (an engineer slice has its slice-scores row: matched by request slug, branch slug or a -vN re-push name - the SAME resolver enqueue uses; deliverable is read-only and reports would_auto_score, request writes the provisional row; only a failed write refuses), 7 ac_test_trace (the enqueue's AC<->test trace, at filing), 8 guide_cochange (the help-chat guide keeper on the COMPOSED range, the one the queue judges: names the guide(s) to update; fix = one more commit, never a rewrite) (a filing starts NO test run: the merge queue's GitHub run is the one CI before dev; optional run_scoped=true = the local CI-parity run, `ci-parity:<id>`); verdict deliverable|needs_resync, failing items named; `request` runs it at filing and the guardian re-runs it before enqueue, which is then a pure push; the lease holder's merge-queue watch auto-drains the inbox every minute (steward_autodrain), the manual drain is the fallback) | withdraw slug= [notes=] (the requester or steward takes a request back) | ask slug= question= [addressed_to=<role> deadline_min=30] (steward: kind=needs_info, one bounded question; unanswered past the deadline = escalate_to_owner in inbox) | position slug= notes= [ref=<ni-id>] (answer / stance) | decision slug= notes= (steward's final call) | role role=<role> [name= op=set|clear to_session_id=] (durable ROLE->session map: dev-steward "
            "is derived from the lease, also branch-steward:<branch>, agents, products/sw, ...; any session sets its own, "
            "steward sets others') | verdicts [since=<ISO>] (READ-ONLY: joins item-5 verdict records to drain outcomes by head sha / verdict_ref - false-green rate (green then ejected), the zero-suite split, rejection rate per requester) | notices [op=list|sent|audit slug= outcome= deadline_min=] (every outcome - landed, deployed, deploy_failed, ejected - queues ONE notice for its requester; the steward's Stop hook refuses to end a turn while one is unsent, the requester's own hook shows it on its next prompt; op=sent slug=<slug|*> after you SendMessage it; op=audit = the backstop: landed with products, prod already holds it, no deployed row) | roles (the map, stale/dead sessions flagged) | reconcile [confirm=True] (steward: ack "
            "every inbox request already in origin/dev - `git cherry` - as landed; inbox/status list them as already_landed, "
            "not drain) ; request also takes branches=[feat/a, feat/b] (ordered; the drain emits ONE task_branch train + ONE "
            "enqueue, never separate enqueues for a split delivery). Identity = the server's CLAUDE_CODE_SESSION_ID (one MCP server per session). "
            "Files: ~/.noctus/release-steward.json|.ndjson, ship-requests.ndjson. The PreToolUse hook "
            "claude-guard-release-steward.py denies steward-class calls from non-holders and names the holder; the "
            "tools re-check (status refused_not_steward). Override: NOC_STEWARD_OVERRIDE=<reason of 10+ chars>, "
            f"recorded. {KB_POINTER}"
        ),
    )
    def _release_steward(action: str = "status", name: str | None = None, reason: str | None = None,
                         ttl_s: int | None = None, to_session_id: str | None = None,
                         to_name: str | None = None, slug: str | None = None, branch: str | None = None,
                         head_sha: str | None = None, products: list[str] | None = None,
                         migrations: bool = False, notes: str | None = None, outcome: str | None = None,
                         dev_sha: str | None = None, include_done: bool = False,
                         inline_reason: str | None = None, inline_note: str | None = None, branches: list[str] | None = None,
                         role: str | None = None, op: str | None = None, confirm: bool = False,
                         question: str | None = None, addressed_to: str | None = None,
                         deadline_min: float | None = None, ref: str | None = None,
                         verdict_ref: str | None = None, run_scoped: bool = False, since: str | None = None, prod_sha: str | None = None,
                         score: dict | None = None, supersedes: str | None = None) -> dict:
        return gated_steward_call()(
            action=action, name=name, reason=reason, ttl_s=ttl_s, to_session_id=to_session_id, to_name=to_name,
            slug=slug, branch=branch, head_sha=head_sha, products=products, migrations=migrations, notes=notes,
            outcome=outcome, dev_sha=dev_sha, include_done=include_done, inline_reason=inline_reason,
            inline_note=inline_note, branches=branches, role=role, op=op, confirm=confirm, question=question,
            addressed_to=addressed_to, deadline_min=deadline_min, ref=ref, verdict_ref=verdict_ref,
            run_scoped=run_scoped, since=since, prod_sha=prod_sha, score=score, supersedes=supersedes)


__all__ = ["deliverable", "export_derived_check", "export_ci_parity_check", "ci_blocking_flags", "ci_keeper_test_ids",
           "hermetic_env", "export_env", "export_cli_help_check", "meaningful_tail", "seed_pythonpath", "validate_verdict_ref", "select_ci_suites", "live_tree_test_ids", "merge_tree_sha", "verdict_report", "record_verdict", "read_verdict", "default_verdict_store", "resolve_branch_name", "trial_merge_tree", "StewardStore", "Gated", "classify_tool", "classify_bash", "decide", "decide_call",
           "tool_refusal", "run_action", "steward_call_is_write", "STALE_IN_PROCESS_ACTIONS", "steward_call", "gated_steward_call", "register", "REQUEST_CMD", "OVERRIDE_ENV"]
