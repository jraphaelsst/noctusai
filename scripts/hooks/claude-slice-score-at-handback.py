#!/usr/bin/env python3
"""SubagentStop hook - an engineer's slice gets its slice-scores row the moment the engineer hands back.

Owner mandate 2026-12-12: "agents never remember" to score a slice, and the steward refused five slices in one day
for the missing row. The row is now written by construction at three moments (KB § PATTERNS/devops/release-steward.md):
this hook (`auto-at-handback`), `release_steward request` (`auto-at-filing`) and `task_branch enqueue`
(`auto-at-enqueue`). This is the earliest one, so the row usually exists before anyone files.

What it does: reads the hook input (`agent_transcript_path`, else `<session dir>/subagents/agent-<agent_id>.jsonl`),
and when that transcript ran a `git push`, spawns `cli.py --slice-score-auto --slice-score-auto-transcript <path>
--slice-score-auto-confirm` DETACHED in the primary checkout. The child finds the branch the agent pushed, skips a
slice that is already scored or inline, and otherwise writes a PROVISIONAL row from measured data
(`slice_score_gate.score_unscored`). One JSON line per run lands in `<git-common-dir>/noc-slice-score-handback.log`.

UX over the gate, never a gate (KB § PATTERNS/common/harness-mods.md): it NEVER blocks or delays the handback -
always exits 0, prints nothing to stdout, failures go to stderr. Stdlib-only.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

LOG_NAME = "noc-slice-score-handback.log"
TIMEOUT_S = 300


def transcript_path(payload: dict) -> Path | None:
    """The subagent's own transcript (newer harnesses pass it; older ones: derive it from the session's)."""
    raw = payload.get("agent_transcript_path")
    if raw:
        return Path(raw)
    sess, aid = payload.get("transcript_path"), payload.get("agent_id")
    if sess and aid:
        p = Path(sess)
        return p.parent / p.stem / "subagents" / f"agent-{aid}.jsonl"
    return None


def pushed_anything(path: Path) -> bool:
    """Cheap pre-filter: only a transcript that ran `git push` can own a slice (advisors never spawn a child)."""
    try:
        data = path.read_bytes()
    except OSError:
        return False
    return b"git" in data and b" push" in data


def primary_root(start: Path) -> Path | None:
    r = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
                       cwd=str(start), capture_output=True, text=True)
    if r.returncode != 0 or not r.stdout.strip():
        return None
    return Path(r.stdout.strip()).parent


def python_for(root: Path) -> str:
    for cand in (root / "mcp" / "noctusai" / ".venv" / "bin" / "python", root / "venv" / "bin" / "python"):
        if cand.exists():
            return str(cand)
    return sys.executable


def command(root: Path, path: Path, agent: str | None) -> list[str]:
    cmd = [python_for(root), str(root / "mcp" / "noctusai" / "cli.py"), "--slice-score-auto",
           "--slice-score-auto-transcript", str(path), "--slice-score-auto-confirm"]
    if agent:
        cmd += ["--slice-score-auto-agent", agent]
    return cmd


def run_child(root: Path, cmd: list[str]) -> None:
    """Detached-child entry: run the scorer and append its one-line outcome to the log."""
    try:
        r = subprocess.run(cmd, cwd=str(root), capture_output=True, text=True, timeout=TIMEOUT_S)
        try:
            res = json.loads(r.stdout)
            line = {k: res.get(k) for k in ("status", "branch", "slug", "source", "error")}
        except ValueError:
            line = {"status": "error", "error": (r.stderr or r.stdout).strip()[-300:]}
    except (OSError, subprocess.SubprocessError) as exc:
        line = {"status": "error", "error": f"{type(exc).__name__}: {exc}"[:300]}
    line["transcript"] = cmd[cmd.index("--slice-score-auto-transcript") + 1]
    with (root / ".git" / LOG_NAME).open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(line) + "\n")


def spawn_detached(root: Path, cmd: list[str]) -> None:
    subprocess.Popen(
        [sys.executable, str(Path(__file__).resolve()), "--child", str(root), json.dumps(cmd)],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        start_new_session=True, close_fds=True)


def main(argv: list[str]) -> int:
    if len(argv) >= 4 and argv[1] == "--child":
        run_child(Path(argv[2]), json.loads(argv[3]))
        return 0
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        return 0
    path = transcript_path(payload if isinstance(payload, dict) else {})
    if path is None or not pushed_anything(path):
        return 0
    root = primary_root(Path(payload.get("cwd") or Path.cwd()))
    if root is None or not (root / "mcp" / "noctusai" / "cli.py").exists():
        print("[noc-slice-score] primary checkout not found; the filing will score the slice", file=sys.stderr)
        return 0
    spawn_detached(root, command(root, path, payload.get("agent_type")))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv))
    except Exception as exc:  # noqa: BLE001 - never blocks a handback; the filing scores the slice anyway
        print(f"[noc-slice-score] {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(0)
