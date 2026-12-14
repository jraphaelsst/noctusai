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
_TS_RE = re.compile(r'"timestamp"\s*:\s*"([^"]+)"')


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


def read_stats(path: Path) -> dict[str, Any]:
    """Everything one subagent transcript measures: `pushes` (Counter of branches), `tokens`, `tool_uses`, `wall_s`
    (first -> last timestamped line), `model` (the one most messages ran on) and `handback` (the text the agent handed
    back through SubagentHandback, None when it did not)."""
    pushes: Counter = Counter()
    usage: dict[str, int] = {}
    models: Counter = Counter()
    tool_ids: set[str] = set()
    first = last = None
    handback: str | None = None
    with path.open(encoding="utf-8", errors="replace") as fh:
        for n, line in enumerate(fh):
            if '"timestamp"' in line:
                m = _TS_RE.search(line)
                if m:
                    first = first or m.group(1)
                    last = m.group(1)
            if '"assistant"' not in line:
                continue
            try:
                msg = json.loads(line).get("message")
            except (json.JSONDecodeError, AttributeError):
                continue
            if not isinstance(msg, dict):
                continue
            if msg.get("model") and not str(msg["model"]).startswith("<"):
                models[str(msg["model"])] += 1
            for i, block in enumerate(msg.get("content") or []):
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    tool_ids.add(str(block.get("id") or f"{n}-{i}"))
                    inp = block.get("input") or {}
                    pushes.update(_pushed(str(inp.get("command") or "")))
                    if block.get("name") == "SubagentHandback" and inp.get("message"):
                        handback = str(inp["message"])
            u = msg.get("usage")
            if isinstance(u, dict):
                usage.setdefault(msg.get("id") or f"line-{n}", sum(
                    int(u.get(k) or 0) for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens")))
    return {"pushes": pushes, "tokens": sum(usage.values()), "tool_uses": len(tool_ids),
            "wall_s": _span_s(first, last), "model": models.most_common(1)[0][0] if models else None,
            "handback": handback}


def _span_s(first: str | None, last: str | None) -> float | None:
    try:
        a, b = (datetime.fromisoformat(str(x).replace("Z", "+00:00")) for x in (first, last))
    except (TypeError, ValueError):
        return None
    return max(0.0, round((b - a).total_seconds(), 1))


def _read(path: Path) -> tuple[Counter, int]:
    """`(pushes per branch, tokens)` of one transcript."""
    st = read_stats(path)
    return st["pushes"], st["tokens"]


def owned_branch(path: Path) -> str | None:
    """The branch a subagent transcript owns: the one its `git push` commands name most (None: it pushed nothing)."""
    pushes = read_stats(path)["pushes"]
    return pushes.most_common(1)[0][0] if pushes else None


def slice_measure(branch: str, *, root: Path | None = None, days: int = WINDOW_DAYS,
                  now: datetime | None = None) -> dict[str, Any]:
    """`{tokens, tool_uses, wall_s, model, handback, agents, source}` for `branch`, summed over the subagents that own
    it (wall time = the longest single agent; model / handback = the agent that spent the most). Nothing found is
    every measure None with the reason in `source`, never 0."""
    root = root or Path(os.environ.get(ROOT_ENV) or Path.home() / ".claude" / "projects")
    since = (now or datetime.now(timezone.utc)) - timedelta(days=days)
    needle, unreadable = branch.encode(), 0
    owned: list[tuple[str, dict[str, Any]]] = []
    for path, _project in transcript_files(root, since):
        if path.parent.name != "subagents":
            continue
        try:
            if needle not in path.read_bytes():
                continue
            st = read_stats(path)
        except OSError:
            unreadable += 1
            continue
        if st["pushes"] and st["pushes"].most_common(1)[0][0] == branch:
            owned.append((path.stem.removeprefix("agent-"), st))
    note = f"; {unreadable} unreadable" if unreadable else ""
    if not owned:
        return {"tokens": None, "tool_uses": None, "wall_s": None, "model": None, "handback": None, "agents": [],
                "source": f"unmeasured: no subagent transcript of the last {days} days pushed {branch}{note}"}
    main = max(owned, key=lambda a: a[1]["tokens"])[1]
    walls = [st["wall_s"] for _a, st in owned if st["wall_s"] is not None]
    return {"tokens": sum(st["tokens"] for _a, st in owned), "tool_uses": sum(st["tool_uses"] for _a, st in owned),
            "wall_s": max(walls) if walls else None, "model": main["model"], "handback": main["handback"],
            "agents": sorted(a for a, _st in owned), "source": f"transcript:{len(owned)} agent(s){note}"}


def slice_tokens(branch: str, *, root: Path | None = None, days: int = WINDOW_DAYS,
                 now: datetime | None = None) -> dict[str, Any]:
    """`{tokens, source, agents}` for `branch`."""
    m = slice_measure(branch, root=root, days=days, now=now)
    return {"tokens": m["tokens"], "agents": m["agents"], "source": m["source"]}


__all__ = ["owned_branch", "read_stats", "slice_measure", "slice_tokens"]
