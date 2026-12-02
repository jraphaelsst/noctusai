"""noctus.dev.agent_watch - wake a WAITING leader when one of ITS background agents stalls.

READ-ONLY. The `claude-guard-background-agent-idle.py` hook reports stall suspects only while the
leader makes tool calls; a leader that dispatched and is waiting never sees it. This poll closes
that gap: the leader launches it in the background right after a dispatch
(`python mcp/noctusai/cli.py --agent-watch`, Bash run_in_background) and it EXITS - which wakes
the leader through the background-task notification - on the first stall suspect, when every
watched agent finished, or at `max_runtime_s` (relaunch to keep watching). One scan per
`poll_s` (sleep between, never a busy loop). Detection core = `scripts/hooks/_agent_stall.py`
(stdlib, shared with the hook): phase-aware thresholds researched on real transcripts.

Statuses: stall_suspect | all_finished | timeout | running (once=True snapshot) |
nothing_to_watch (ok=False: no running agent in that session) | not_configured (no session id).

KB § PATTERNS/common/background-agent-lifecycle.md § Stall watch
"""
from __future__ import annotations

import os
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

_HOOKS = Path(__file__).resolve().parents[5] / "scripts" / "hooks"
if str(_HOOKS) not in sys.path:
    sys.path.insert(0, str(_HOOKS))

import _agent_stall as core  # noqa: E402  (stdlib-only module shared with the advisory hook)

POLL_MIN_S, POLL_MAX_S = 5.0, 300.0
RUNTIME_MAX_S = 4 * 3600.0


def _default_scan(session_id: str, stall_s: float | None, agent_ids: list[str] | None) -> dict:
    return core.scan(session_id, None, stall_s=stall_s, agent_ids=agent_ids)


def _brief(rows: list[dict]) -> list[dict]:
    keep = ("agent_id", "agent_type", "description", "phase", "silent_s", "threshold_s", "retries",
            "last_tool", "pending_tool", "worktree", "dirty")
    return [{k: r.get(k) for k in keep if k in r} for r in rows]


def agent_watch(
    *,
    session_id: str | None = None,
    agent_ids: list[str] | None = None,
    poll_s: float = 30.0,
    max_runtime_s: float = 3600.0,
    stall_s: float | None = None,
    once: bool = False,
    scan: Callable[..., dict] | None = None,
    sleep: Callable[[float], Any] | None = None,
    clock: Callable[[], float] | None = None,
) -> dict[str, Any]:
    """Poll THIS session's running background agents until a stall suspect / all finished / timeout."""
    sid = session_id or os.environ.get("CLAUDE_CODE_SESSION_ID")
    if not sid:
        return {"ok": False, "status": "not_configured",
                "error": "no session id: pass session_id or run inside a Claude Code session (CLAUDE_CODE_SESSION_ID)."}
    run_scan = scan or _default_scan
    nap = sleep or time.sleep
    now = clock or time.monotonic
    poll = min(max(float(poll_s), POLL_MIN_S), POLL_MAX_S)
    budget = min(max(float(max_runtime_s), poll), RUNTIME_MAX_S)
    started = now()
    watched: set[str] = set(agent_ids or [])
    polls = 0
    while True:
        res = run_scan(sid, stall_s, agent_ids)
        polls += 1
        running, suspects = res.get("running") or [], res.get("suspects") or []
        live = {r["agent_id"] for r in running}
        watched |= live
        base = {"session_id": sid, "polls": polls, "elapsed_s": int(now() - started),
                "watched": sorted(watched), "running": _brief(running)}
        if suspects:
            return {"ok": True, "status": "stall_suspect", **base, "suspects": _brief(suspects),
                    "report": core.format_stall_report(suspects, "agent-watch")}
        if once:
            return {"ok": True, "status": "running" if live else "nothing_to_watch", **base}
        if not watched:
            return {"ok": False, "status": "nothing_to_watch", **base,
                    "error": f"no running background agent in session {sid}"
                             + (f" among {sorted(agent_ids)}" if agent_ids else "")
                             + " - dispatch first, or pass the right session_id / agent_ids."}
        if not (watched & live):
            return {"ok": True, "status": "all_finished", **base,
                    "report": f"[noc-guard:agent-watch] every watched agent ({', '.join(sorted(watched))}) "
                              "finished or stopped - read the hand-backs, salvage, TaskStop."}
        if now() - started + poll > budget:
            return {"ok": True, "status": "timeout", **base,
                    "report": f"[noc-guard:agent-watch] still running after {int(budget)}s, no stall seen - "
                              "relaunch the watch to keep watching."}
        nap(poll)


def register(server) -> None:
    @server.tool(
        name="noctus.dev.agent_watch",
        description=(
            "Wake a WAITING leader when one of THIS session's background agents stalls (model stream silent "
            "past its phase budget: generating >=240s, 120s after a stream retry, 600s when likely compacting; "
            "a running tool >=900s; an agent waiting on its own children is never flagged). READ-ONLY. Polls every "
            "poll_s and EXITS on the first stall suspect (report names agent, last tool, worktree uncommitted "
            "size, the WIP-commit salvage and the SendMessage resume), when all watched agents finished, or at "
            "max_runtime_s. Launch it in the BACKGROUND right after dispatch via the CLI "
            "(`python mcp/noctusai/cli.py --agent-watch`, Bash run_in_background) so its exit wakes you; this "
            "MCP form defaults to once=True (one snapshot). Returns {ok, status: stall_suspect|all_finished|"
            "timeout|running|nothing_to_watch|not_configured, running, suspects?, report?}. "
            "KB § PATTERNS/common/background-agent-lifecycle.md"
        ),
    )
    def _agent_watch(
        session_id: str | None = None,
        agent_ids: list[str] | None = None,
        poll_s: float = 30.0,
        max_runtime_s: float = 600.0,
        stall_s: float | None = None,
        once: bool = True,
    ) -> dict:
        return agent_watch(session_id=session_id, agent_ids=agent_ids, poll_s=poll_s,
                           max_runtime_s=max_runtime_s, stall_s=stall_s, once=once)


__all__ = ["agent_watch", "register"]
