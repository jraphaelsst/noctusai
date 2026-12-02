"""Stall detection for THIS session's RUNNING background agents (stdlib only).

Shared by the `claude-guard-background-agent-idle.py` hook (reports while the leader makes
tool calls) and `noctus.dev.agent_watch` (a bounded background poll that wakes a WAITING
leader). KB § PATTERNS/common/background-agent-lifecycle.md § Stall watch.

**Why (2026-12-02).** A background engineer died with "Agent stalled: no progress for 600s
(stream watchdog did not recover)" holding ~1,600 staged-but-uncommitted lines; the leader
learned 10+ minutes late, at the failure notification.

**Layout (verified on real session dirs 2026-12-02).** `<tasks dir>/<agentId>.output` ->
`subagents/agent-<agentId>.jsonl` + `agent-<agentId>.meta.json` (`finished: true` once the
run ended; a FAILED/stalled run has no such key, so "no finished" alone does not mean running:
the leader transcript's `<task-notification>` / `TaskStop` / hand-back line for the id, newer
than the agent's last write, does).

**Phase of a running agent** = a fold over its transcript tail:
  * `tool_running` - an assistant `tool_use` has no `tool_result` yet. Silence is legit up to
    max(the call's own timeout + TOOL_GRACE_S, TOOL_DEFAULT_S) - the harness is alive while a tool runs.
  * `turn_ended`   - the last assistant message ended its turn (`end_turn`): the agent waits for
    its own background children. Never a stall.
  * `generating`   - the model owes the next output (after a tool_result / message / `api-request`,
    or mid-message). Silence >= STALL_S is a suspect; a stream RETRY already happened (two
    `api-request` rows with no output between) => RETRY_STALL_S; a context >= COMPACT_CTX tokens is
    likely auto-compacting (minutes of legit silence) => COMPACT_STALL_S.
Thresholds were researched on 918 real subagent transcripts (2026-12-02): a successful
generation was silent at most ~330s (thinking / a 105KB Write); a gap after `api-request` that
ended in another `api-request` is the watchdog retrying a dead stream; ~30 silent gaps of 5-10 min
sat at a 345-367k-token context right before a compaction; Bash calls ran far past their own
timeout while hw-admission held them, so a running tool gets a generous floor (TOOL_DEFAULT_S).
"""
from __future__ import annotations

import glob
import json
import os
import re
import subprocess
import time
from datetime import datetime
from pathlib import Path


def _env_s(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return float(default)


STALL_S = _env_s("NOCTUS_AGENT_STALL_S", 240)            # generating, no output yet
RETRY_STALL_S = _env_s("NOCTUS_AGENT_RETRY_STALL_S", 120)  # generating after a stream retry
COMPACT_CTX = _env_s("NOCTUS_AGENT_COMPACT_CTX", 340_000)  # context size where auto-compaction runs
COMPACT_STALL_S = _env_s("NOCTUS_AGENT_COMPACT_STALL_S", 600)  # a compaction is silent for minutes
TOOL_GRACE_S = _env_s("NOCTUS_AGENT_TOOL_GRACE_S", 120)    # beyond a Bash call's own timeout
TOOL_DEFAULT_S = _env_s("NOCTUS_AGENT_TOOL_DEFAULT_S", 900)  # MCP / other tools (gate_sweep, pytest...)
BASH_DEFAULT_TIMEOUT_S = 120.0
MAX_SILENT_S = _env_s("NOCTUS_AGENT_STALL_MAX_SILENT_S", 3 * 3600)  # older silence = a dead leftover
TERMINAL_SLACK_S = 30.0   # a terminal mark this close before the last write still ends the run
TAIL_BYTES = 1 << 20
TAIL_MAX_BYTES = 8 << 20

_WT_RE = re.compile(r"(/[^\s'\"`;|&()<>]*?/\.claude/worktrees/[A-Za-z0-9._-]+)")
_RUN_ENDING_TOOLS = ("SubagentHandback",)
_TS_RE = re.compile(rb'"timestamp":\s*"([0-9T:.\-]+Z?)"')


def tasks_dirs(session_id: str) -> list[Path]:
    override = os.environ.get("NOCTUS_AGENT_TASKS_DIR")
    if override:
        return [Path(override)]
    uid = os.getuid()
    pats = [f"/private/tmp/claude-{uid}/*/{session_id}/tasks", f"/tmp/claude-{uid}/*/{session_id}/tasks"]
    seen: set[str] = set()
    out: list[Path] = []
    for pat in pats:  # /tmp and /private/tmp are one directory (macOS symlink): dedupe by realpath
        for p in sorted(glob.glob(pat)):
            rp = os.path.realpath(p)
            if rp not in seen:
                seen.add(rp)
                out.append(Path(p))
    return out


def iter_agents(session_id: str):
    """Yield (agent_id, transcript Path, meta dict) for every agent of the session."""
    for d in tasks_dirs(session_id):
        for out in sorted(d.glob("*.output")):
            try:
                jsonl = Path(os.path.realpath(out))
                if jsonl.suffix != ".jsonl":
                    continue  # a shell task's plain output file
                meta = jsonl.with_name(jsonl.name[: -len(".jsonl")] + ".meta.json")
                if not meta.is_file():
                    continue
                yield out.stem, jsonl, json.loads(meta.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue


def leader_transcript(session_id: str) -> str | None:
    """The leader's own transcript: `<project dir>/<session-id>.jsonl` beside `subagents/`."""
    for _aid, jsonl, _md in iter_agents(session_id):
        cand = jsonl.parent.parent.with_suffix(".jsonl")
        if cand.is_file():
            return str(cand)
    return None


def _ts(s: str | bytes | None) -> float | None:
    if not s:
        return None
    if isinstance(s, bytes):
        s = s.decode("ascii", "replace")
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


_TERMINAL_MARKS = (b"<task-notification>", b"TaskStop", b"No task found with ID", b"[Subagent hand-back]")


def terminal_marks(transcript_path: str | None, ids: list[str]) -> dict[str, float]:
    """Latest leader-transcript time an id was notified (stopped / failed / completed), stopped, or
    handed back. An agent whose last write is not newer than its mark is not running (a later
    SendMessage resume makes it write again, so the mark goes stale by itself)."""
    if not transcript_path or not ids:
        return {}
    out: dict[str, float] = {}
    try:
        with open(transcript_path, "rb") as fh:
            for line in fh:
                if not any(m in line for m in _TERMINAL_MARKS):
                    continue
                hit = [i for i in ids if i.encode() in line]
                if not hit:
                    continue
                m = _TS_RE.search(line)
                t = _ts(m.group(1)) if m else None
                for i in hit:
                    out[i] = max(out.get(i, 0.0), t if t is not None else float("inf"))
    except OSError:
        return {}
    return out


def tail_entries(path: Path) -> list[dict]:
    """Parsed complete JSON lines from the end of a transcript (grows the window until it holds a
    timestamped assistant entry or reaches TAIL_MAX_BYTES)."""
    try:
        size = path.stat().st_size
    except OSError:
        return []
    n = TAIL_BYTES
    while True:
        start = max(0, size - n)
        try:
            with open(path, "rb") as fh:
                fh.seek(start)
                raw = fh.read()
        except OSError:
            return []
        lines = raw.split(b"\n")
        if start > 0:
            lines = lines[1:]  # first line is cut
        ents = []
        for ln in lines:
            if not ln.strip():
                continue
            try:
                d = json.loads(ln)
            except ValueError:
                continue
            if isinstance(d, dict):
                ents.append(d)
        if start == 0 or n >= TAIL_MAX_BYTES or any(e.get("type") == "assistant" for e in ents):
            return ents
        n *= 4


def _tool_summary(name: str, inp: dict) -> str:
    inp = inp if isinstance(inp, dict) else {}
    for k in ("command", "file_path", "path", "action", "description", "pattern", "query"):
        v = inp.get(k)
        if isinstance(v, str) and v:
            v = " ".join(v.split())
            return f"{name}({v[:90]}{'...' if len(v) > 90 else ''})"
    return name


class Fold:
    """Incremental phase of one agent transcript (feed entries in file order)."""

    def __init__(self) -> None:
        self.pending: dict[str, dict] = {}
        self.phase = "unknown"
        self.retries = 0
        self.last_tool: str | None = None
        self.cwd: str | None = None
        self.worktree_hints: list[str] = []
        self.last_ts: float | None = None
        self.ctx_tokens = 0
        self.ended = False  # a run-ending call (hand-back) was made; only a new message restarts it

    def feed(self, d: dict) -> None:
        t = d.get("type")
        ts = _ts(d.get("timestamp"))
        if ts is not None:
            self.last_ts = ts
        if isinstance(d.get("cwd"), str):
            self.cwd = d["cwd"]
        msg = d.get("message") if isinstance(d.get("message"), dict) else {}
        content = msg.get("content")
        if t == "api-request":
            self.ended = False
            if self.phase == "generating_requested":
                self.retries += 1
            self.phase = "generating_requested"
        elif t == "assistant":
            self.retries = 0
            u = msg.get("usage") if isinstance(msg.get("usage"), dict) else {}
            ctx = sum(int(u.get(k) or 0) for k in ("input_tokens", "cache_read_input_tokens",
                                                   "cache_creation_input_tokens"))
            if ctx:
                self.ctx_tokens = ctx
            blocks = content if isinstance(content, list) else []
            tus = [b for b in blocks if isinstance(b, dict) and b.get("type") == "tool_use"]
            for b in tus:
                inp = b.get("input") if isinstance(b.get("input"), dict) else {}
                self.pending[str(b.get("id"))] = {"name": b.get("name"), "input": inp}
                self.last_tool = _tool_summary(str(b.get("name")), inp)
                self.worktree_hints.extend(_WT_RE.findall(json.dumps(inp)))
                slug = inp.get("slug") if "task_branch" in str(b.get("name")) else None
                if isinstance(slug, str) and slug:
                    self.worktree_hints.append(f"slug:{slug}")
            if any(b.get("name") in _RUN_ENDING_TOOLS for b in tus):
                self.pending.clear()
                self.ended = True
                self.phase = "turn_ended"  # the hand-back call ends the run
            elif tus:
                self.phase = "tool_running"
            elif msg.get("stop_reason") in ("end_turn", "stop_sequence"):
                self.phase = "turn_ended"
            else:
                self.phase = "generating"  # mid-message (thinking/text block, more to come)
        elif t == "user":
            blocks = content if isinstance(content, list) else []
            for b in blocks:
                if isinstance(b, dict) and b.get("type") == "tool_result":
                    self.pending.pop(str(b.get("tool_use_id")), None)
            results = any(isinstance(b, dict) and b.get("type") == "tool_result" for b in blocks)
            if self.ended and results:
                pass  # the hand-back's own result: the run is over
            elif not self.pending:
                self.ended = False
                self.phase = "generating"
        # attachments / system rows never change the phase (hook output, reminders)

    def snapshot(self) -> dict:
        phase = self.phase
        if self.pending:
            phase = "tool_running"
        elif phase == "generating_requested":
            phase = "generating"
        pend = None
        if phase == "tool_running" and self.pending:
            p = list(self.pending.values())[-1]
            pend = {"name": p["name"], "summary": _tool_summary(str(p["name"]), p["input"]),
                    "timeout_s": _tool_budget_base(p["name"], p["input"]),
                    "background": bool(p["input"].get("run_in_background"))}
        return {"phase": phase, "retries": self.retries, "pending_tool": pend,
                "last_tool": self.last_tool, "ctx_tokens": self.ctx_tokens, "cwd": self.cwd, "worktree_hints": list(self.worktree_hints)}


def _tool_budget_base(name, inp: dict) -> float:
    if name == "Bash":
        try:
            return float(inp.get("timeout") or BASH_DEFAULT_TIMEOUT_S * 1000) / 1000.0
        except (TypeError, ValueError):
            return BASH_DEFAULT_TIMEOUT_S
    return 0.0  # no declared timeout: the TOOL_DEFAULT_S floor in threshold_s is its budget


def threshold_s(snap: dict, stall_s: float | None = None) -> float | None:
    """Silence that makes a running agent a stall suspect, or None (never: its turn ended)."""
    phase = snap["phase"]
    if phase == "turn_ended":
        return None
    if phase == "tool_running":
        pend = snap.get("pending_tool") or {}
        if pend.get("background"):
            return stall_s or STALL_S
        # A tool call is the harness alive and working; on real transcripts Bash calls ran far past
        # their own timeout (hw-admission slot waits, PreToolUse rewrites), so a tool is only a
        # suspect past max(its timeout + grace, TOOL_DEFAULT_S).
        return max(float(pend.get("timeout_s") or 0.0) + TOOL_GRACE_S, TOOL_DEFAULT_S)
    base = stall_s or STALL_S
    if snap.get("retries"):
        return min(base, RETRY_STALL_S)
    if (snap.get("ctx_tokens") or 0) >= COMPACT_CTX:
        return max(base, COMPACT_STALL_S)  # likely auto-compacting (silent ~5-10 min on real transcripts)
    return base


def classify(path: Path) -> dict:
    f = Fold()
    for d in tail_entries(path):
        f.feed(d)
    return f.snapshot()


def resolve_worktree(meta: dict, snap: dict) -> str | None:
    wt = meta.get("worktreePath")
    if isinstance(wt, str) and os.path.isdir(wt):
        return wt
    cwd = snap.get("cwd")
    if isinstance(cwd, str):
        m = _WT_RE.search(cwd)
        if m and os.path.isdir(m.group(1)):
            return m.group(1)
    primary = None
    for h in reversed(snap.get("worktree_hints") or []):
        if h.startswith("slug:"):
            if primary is None and isinstance(cwd, str):
                primary = cwd.split("/.claude/worktrees/")[0]
            cand = os.path.join(primary or "", ".claude", "worktrees", h[5:])
            if primary and os.path.isdir(cand):
                return cand
        elif os.path.isdir(h):
            return h
    return None


def worktree_dirty(path: str, timeout: float = 2.0) -> dict | None:
    """{files, lines} uncommitted in a worktree (lines = added+removed vs HEAD), None if unknown."""
    try:
        st = subprocess.run(["git", "-C", path, "status", "--porcelain"], capture_output=True,
                            text=True, timeout=timeout)
        if st.returncode != 0:
            return None
        files = [ln for ln in st.stdout.splitlines() if ln.strip()]
        lines = 0
        ns = subprocess.run(["git", "-C", path, "diff", "HEAD", "--numstat"], capture_output=True,
                            text=True, timeout=timeout)
        for ln in ns.stdout.splitlines():
            a, _, rest = ln.partition("\t")
            r, _, _ = rest.partition("\t")
            lines += (int(a) if a.isdigit() else 0) + (int(r) if r.isdigit() else 0)
        return {"files": len(files), "lines": lines}
    except (OSError, subprocess.SubprocessError):
        return None


def last_wake() -> float:
    """Epoch of the machine's last wake from sleep (0.0 when unknown / not macOS): a laptop asleep
    is not an agent stalled, so silence is only counted from the wake. NOCTUS_AGENT_WAKE_EPOCH pins it."""
    pinned = os.environ.get("NOCTUS_AGENT_WAKE_EPOCH")
    if pinned:
        try:
            return float(pinned)
        except ValueError:
            pass
    try:
        out = subprocess.run(["sysctl", "-n", "kern.waketime"], capture_output=True, text=True, timeout=0.5).stdout
        m = re.search(r"sec = (\d+)", out)
        return float(m.group(1)) if m else 0.0
    except (OSError, subprocess.SubprocessError):
        return 0.0


def scan(session_id: str, transcript_path: str | None, now: float | None = None, *,
         stall_s: float | None = None, with_git: bool = True, agent_ids: list[str] | None = None,
         wake: float | None = None) -> dict:
    """{running: [...], suspects: [...]} for the session's running agents."""
    now = time.time() if now is None else now
    wake = last_wake() if wake is None else wake
    rows = []
    for aid, jsonl, md in iter_agents(session_id):
        if agent_ids and aid not in agent_ids:
            continue
        if md.get("finished") is True:
            continue
        try:
            mtime = jsonl.stat().st_mtime
        except OSError:
            continue
        if now - mtime > MAX_SILENT_S:
            continue
        rows.append((aid, jsonl, md, mtime))
    marks = terminal_marks(transcript_path or leader_transcript(session_id), [r[0] for r in rows])
    running, suspects = [], []
    for aid, jsonl, md, mtime in rows:
        silent = now - max(mtime, wake)
        if aid in marks and marks[aid] >= mtime - TERMINAL_SLACK_S:
            continue  # notified / stopped / handed back after its last write
        snap = classify(jsonl)
        thr = threshold_s(snap, stall_s)
        row = {"agent_id": aid, "agent_type": md.get("agentType"), "description": md.get("description"),
               "phase": snap["phase"], "silent_s": int(silent), "threshold_s": None if thr is None else int(thr),
               "retries": snap["retries"], "last_tool": snap["last_tool"],
               "pending_tool": (snap.get("pending_tool") or {}).get("summary")}
        running.append(row)
        if thr is not None and silent >= thr:
            wt = resolve_worktree(md, snap)
            row["worktree"] = wt
            row["dirty"] = worktree_dirty(wt) if (wt and with_git) else None
            suspects.append(row)
    return {"running": running, "suspects": suspects}


def _why(r: dict) -> str:
    if r["phase"] == "tool_running":
        return f"its tool call {r.get('pending_tool') or r.get('last_tool') or '?'} is past its own budget"
    retry = f", stream already retried {r['retries']}x" if r.get("retries") else ""
    return f"the model owes its next output{retry}; last tool {r.get('last_tool') or '-'}"


def format_stall_report(suspects: list[dict], guard: str = "background-agent-idle") -> str:
    parts = []
    for r in suspects[:6]:
        wt, dirty = r.get("worktree"), r.get("dirty")
        if wt and dirty and dirty.get("files"):
            work = (f"worktree {wt} holds {dirty['files']} uncommitted file(s) / {dirty['lines']} line(s) - "
                    f"SALVAGE now: `git -C {wt} add -A && git -C {wt} commit -m \"wip: salvage stalled agent {r['agent_id']}\"`")
        elif wt and dirty is not None:
            work = f"worktree {wt} is clean (nothing to salvage)"
        elif wt:
            work = f"worktree {wt} (status unknown - check it)"
        else:
            work = "worktree unresolved - find its tree before it fails"
        parts.append(
            f"{r['agent_id']} ({r.get('agent_type') or '?'}: {(r.get('description') or '')[:50]}) silent "
            f"{r['silent_s'] // 60}m{r['silent_s'] % 60:02d}s >= {r['threshold_s']}s - {_why(r)}; {work}"
        )
    return (
        f"[noc-guard:{guard}] STALL SUSPECT - {len(suspects)} running background agent(s) of THIS session made "
        "no progress: " + " | ".join(parts) + ". Then RESUME: `SendMessage` to the agent id ('you stalled; your work "
        "is WIP-committed as <sha>; continue from there, commit after each item'). If it already failed, the same "
        "SendMessage resumes it. Own dispatched agents ONLY. KB § PATTERNS/common/background-agent-lifecycle.md § Stall watch"
    )


__all__ = ["STALL_S", "RETRY_STALL_S", "TOOL_GRACE_S", "TOOL_DEFAULT_S", "Fold", "classify", "format_stall_report",
           "iter_agents", "leader_transcript", "resolve_worktree", "scan", "tail_entries", "tasks_dirs",
           "terminal_marks", "threshold_s", "last_wake", "worktree_dirty"]
