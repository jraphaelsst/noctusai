"""Tokens spent on a slice, from the transcripts of the subagents that pushed its branch.

The join needs no hook: an agent owns the branch its own `git push` commands name most often (a transcript's `gitBranch`
field is the SESSION's branch, so it is not used). Several agents on one branch add up; an agent that pushed several
branches counts only for the one it pushed most, so no token is counted twice.

`tokens` = input + output + cache writes, once per message id. Cache READS are left out: they repeat the same context on
every turn. Nothing found is `tokens: None` with the reason in `source`, never 0.

KB § PATTERNS/common/dispatch-token-log.md
"""
from __future__ import annotations

import json
import os
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .usage_eval import transcript_files

ROOT_ENV = "NOCTUS_CLAUDE_PROJECTS_DIR"
WINDOW_DAYS = 14
_PUSH_RE = re.compile(r"\bgit\b[^\n;&|]*?\spush\b([^\n;&|]*)")
_BRANCH_RE = re.compile(r"[a-z]+/[\w./-]*\w")


def _pushed(command: str) -> list[str]:
    """The branches a shell command pushes (a deletion is not a push of work)."""
    out: list[str] = []
    for m in _PUSH_RE.finditer(command):
        if re.search(r"\s(--delete|-d)\b", m.group(1)):
            continue
        for word in m.group(1).split():
            dest = word.strip("\"'").rpartition(":")[2].removeprefix("refs/heads/")
            if not word.startswith("-") and _BRANCH_RE.fullmatch(dest):
                out.append(dest)
    return out


def _read(path: Path) -> tuple[Counter, int]:
    """`(pushes per branch, tokens)` of one transcript."""
    pushes: Counter = Counter()
    usage: dict[str, int] = {}
    with path.open(encoding="utf-8", errors="replace") as fh:
        for n, line in enumerate(fh):
            if '"assistant"' not in line:
                continue
            try:
                msg = json.loads(line).get("message")
            except (json.JSONDecodeError, AttributeError):
                continue
            if not isinstance(msg, dict):
                continue
            for block in msg.get("content") or []:
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    pushes.update(_pushed(str((block.get("input") or {}).get("command") or "")))
            u = msg.get("usage")
            if isinstance(u, dict):
                usage.setdefault(msg.get("id") or f"line-{n}", sum(
                    int(u.get(k) or 0) for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens")))
    return pushes, sum(usage.values())


def slice_tokens(branch: str, *, root: Path | None = None, days: int = WINDOW_DAYS,
                 now: datetime | None = None) -> dict[str, Any]:
    """`{tokens, source, agents}` for `branch`."""
    root = root or Path(os.environ.get(ROOT_ENV) or Path.home() / ".claude" / "projects")
    since = (now or datetime.now(timezone.utc)) - timedelta(days=days)
    needle, total, agents, unreadable = branch.encode(), 0, [], 0
    for path, _project in transcript_files(root, since):
        if path.parent.name != "subagents":
            continue
        try:
            if needle not in path.read_bytes():
                continue
            pushes, tokens = _read(path)
        except OSError:
            unreadable += 1
            continue
        if pushes and pushes.most_common(1)[0][0] == branch:
            total += tokens
            agents.append(path.stem.removeprefix("agent-"))
    note = f"; {unreadable} unreadable" if unreadable else ""
    if not agents:
        return {"tokens": None, "agents": [],
                "source": f"unmeasured: no subagent transcript of the last {days} days pushed {branch}{note}"}
    return {"tokens": total, "agents": sorted(agents), "source": f"transcript:{len(agents)} agent(s){note}"}


__all__ = ["slice_tokens"]
