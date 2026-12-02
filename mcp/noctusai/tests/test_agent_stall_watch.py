"""Stall detection for RUNNING background agents (`scripts/hooks/_agent_stall.py`) and its two
surfaces: the background-agent-idle hook's stall leg and `noctus.dev.agent_watch`. Fixture
transcripts mirror the real shapes (verified on session dirs 2026-12-02): `api-request` rows,
split assistant blocks, tool_use/tool_result pairing, `SubagentHandback`, usage tokens.
Red + green per phase. KB § PATTERNS/common/background-agent-lifecycle.md § Stall watch."""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HOOKS = Path(__file__).resolve().parents[3] / "scripts" / "hooks"
sys.path.insert(0, str(HOOKS))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import _agent_stall as S  # noqa: E402
from tools.noctus.dev import agent_watch as W  # noqa: E402


def _load_hook():
    spec = importlib.util.spec_from_file_location(
        "bg_idle_hook", HOOKS / "claude-guard-background-agent-idle.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


IDLE = _load_hook()
SID = "sess-1"
T0 = "2026-12-02T14:00:00.000Z"


# ---- fixture builders ------------------------------------------------------------------------
def api():
    return {"type": "api-request", "timestamp": T0}


def asst(blocks, stop=None, ctx=0, cwd=None):
    d = {"type": "assistant", "timestamp": T0,
         "message": {"content": blocks, "stop_reason": stop,
                     "usage": {"input_tokens": 10, "cache_read_input_tokens": ctx}}}
    if cwd:
        d["cwd"] = cwd
    return d


def tool(tid, name="Bash", **inp):
    return asst([{"type": "tool_use", "id": tid, "name": name, "input": inp}], stop="tool_use")


def result(tid):
    return {"type": "user", "timestamp": T0,
            "message": {"content": [{"type": "tool_result", "tool_use_id": tid, "content": "ok"}]}}


def hook_att():
    return {"type": "attachment", "timestamp": T0, "attachment": {"type": "hook_success"}}


def snap(entries):
    f = S.Fold()
    for e in entries:
        f.feed(e)
    return f.snapshot()


def thr(entries, **kw):
    return S.threshold_s(snap(entries), **kw)


# ---- phase + threshold -----------------------------------------------------------------------
def test_generating_after_tool_result_uses_stall_s():
    s = snap([tool("t1", command="ls"), result("t1"), api()])
    assert s["phase"] == "generating" and s["retries"] == 0
    assert S.threshold_s(s) == S.STALL_S == 240


def test_mid_message_thinking_block_is_generating():
    """The giant-Write case: the thinking block landed, the tool_use is still streaming."""
    assert snap([api(), asst([{"type": "thinking", "thinking": ""}])])["phase"] == "generating"


def test_stream_retry_shortens_the_threshold():
    s = snap([result("x"), api(), api()])
    assert s["retries"] == 1
    assert S.threshold_s(s) == S.RETRY_STALL_S == 120


def test_running_tool_is_not_a_stall_within_its_budget():
    s = snap([api(), tool("t1", command="sleep 1100", timeout=1200000), hook_att()])
    assert s["phase"] == "tool_running"
    assert S.threshold_s(s) == 1320  # its own 1200s timeout + 120 grace
    assert thr([api(), tool("t2", command="ls")]) == S.TOOL_DEFAULT_S == 900  # generous floor
    assert thr([api(), tool("t3", name="mcp__noctusai__noctus_dev_gate_sweep")]) == 900


def test_turn_ended_waiting_on_children_is_never_a_stall():
    e = [api(), tool("t1", command="x", run_in_background=True), result("t1"), api(),
         asst([{"type": "text", "text": "waiting"}], stop="end_turn"), hook_att()]
    assert snap(e)["phase"] == "turn_ended"
    assert thr(e) is None


def test_handback_and_its_result_end_the_run():
    e = [api(), tool("h", name="SubagentHandback", message="done"), result("h")]
    assert snap(e)["phase"] == "turn_ended" and thr(e) is None
    # a resume (new message + request) makes it generating again
    e += [{"type": "user", "timestamp": T0, "message": {"content": "continue"}}, api()]
    assert snap(e)["phase"] == "generating"


def test_large_context_is_likely_compacting():
    e = [api(), asst([{"type": "text", "text": "x"}], stop="tool_use", ctx=360_000), result("z")]
    assert thr(e) == S.COMPACT_STALL_S == 600
    e += [api(), api()]  # a retry still wins: the stream already failed once
    assert thr(e) == S.RETRY_STALL_S


def test_stall_s_override():
    assert thr([result("x")], stall_s=60) == 60


# ---- scan over a fake session dir ------------------------------------------------------------
def _agent(tmp, aid, entries, age, finished=False, meta_extra=None):
    tasks, subs = tmp / "proj" / SID / "tasks", tmp / "proj" / SID / "subagents"
    tasks.mkdir(parents=True, exist_ok=True)
    subs.mkdir(parents=True, exist_ok=True)
    j = subs / f"agent-{aid}.jsonl"
    j.write_text("".join(json.dumps(e) + "\n" for e in entries))
    t = time.time() - age
    os.utime(j, (t, t))
    meta = {"agentType": "integrations-engineer", "description": f"desc {aid}"}
    if finished:
        meta["finished"] = True
    meta.update(meta_extra or {})
    (subs / f"agent-{aid}.meta.json").write_text(json.dumps(meta))
    (tasks / f"{aid}.output").symlink_to(j)
    return j


def _env(monkeypatch, tmp):
    monkeypatch.setenv("NOCTUS_AGENT_TASKS_DIR", str(tmp / "proj" / SID / "tasks"))
    monkeypatch.setenv("NOCTUS_BG_AGENT_STATE", str(tmp / "st.json"))
    monkeypatch.setenv("NOCTUS_GUARD_EVENT_LOG", str(tmp / "ev.ndjson"))
    monkeypatch.setenv("NOCTUS_AGENT_WAKE_EPOCH", "0")  # the host's real wake time must not move the fixtures


GEN = [tool("t1", command="ls"), result("t1"), api()]


def test_scan_flags_silent_generating_agent_only(tmp_path, monkeypatch):
    _env(monkeypatch, tmp_path)
    _agent(tmp_path, "stall", GEN, age=300)                       # red: silent 300s >= 240
    _agent(tmp_path, "fresh", GEN, age=60)                        # green: inside budget
    _agent(tmp_path, "tool", [api(), tool("t", command="x")], age=300)  # green: tool budget 900
    _agent(tmp_path, "done", GEN, age=300, finished=True)         # green: finished
    _agent(tmp_path, "old", GEN, age=S.MAX_SILENT_S + 60)         # green: dead leftover
    r = S.scan(SID, None, wake=0.0, with_git=False)
    assert sorted(x["agent_id"] for x in r["running"]) == ["fresh", "stall", "tool"]
    assert [x["agent_id"] for x in r["suspects"]] == ["stall"]
    assert r["suspects"][0]["last_tool"] == "Bash(ls)"


def test_scan_counts_silence_from_the_last_wake(tmp_path, monkeypatch):
    """A laptop asleep is not an agent stalled."""
    _env(monkeypatch, tmp_path)
    _agent(tmp_path, "stall", GEN, age=3000)
    assert S.scan(SID, None, wake=time.time() - 30, with_git=False)["suspects"] == []
    monkeypatch.setenv("NOCTUS_AGENT_WAKE_EPOCH", str(time.time() - 30))
    assert S.last_wake() > 0 and S.scan(SID, None, with_git=False)["suspects"] == []


def test_scan_skips_agent_notified_after_its_last_write_but_not_a_resumed_one(tmp_path, monkeypatch):
    _env(monkeypatch, tmp_path)
    _agent(tmp_path, "dead", GEN, age=900)
    _agent(tmp_path, "resumed", GEN, age=300)
    def ts(age):
        return time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(time.time() - age))
    leader = tmp_path / "leader.jsonl"
    leader.write_text("".join(json.dumps(x) + "\n" for x in [
        {"type": "user", "timestamp": ts(800),
         "message": {"content": "<task-notification>\n<task-id>dead</task-id>\n<status>failed</status>"}},
        {"type": "user", "timestamp": ts(1200),   # the failure was BEFORE the resumed agent's last write
         "message": {"content": "<task-notification>\n<task-id>resumed</task-id>\n<status>failed</status>"}},
    ]))
    r = S.scan(SID, str(leader), wake=0.0, with_git=False)
    assert [x["agent_id"] for x in r["running"]] == ["resumed"]
    assert [x["agent_id"] for x in r["suspects"]] == ["resumed"]


def test_suspect_reports_worktree_dirt_salvage_and_resume(tmp_path, monkeypatch):
    _env(monkeypatch, tmp_path)
    wt = tmp_path / "repo" / ".claude" / "worktrees" / "slice-a"
    wt.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(wt)], check=True)
    subprocess.run(["git", "-C", str(wt), "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q",
                    "--allow-empty", "-m", "init"], check=True)
    (wt / "a.py").write_text("x = 1\n" * 30)
    subprocess.run(["git", "-C", str(wt), "add", "a.py"], check=True)  # staged, uncommitted: the incident
    entries = [api(), tool("t1", command=f"cd {wt} && pytest -q"), result("t1"), api()]
    _agent(tmp_path, "stall", entries, age=400)
    r = S.scan(SID, None, wake=0.0)
    (s,) = r["suspects"]
    assert s["worktree"] == str(wt)
    assert s["dirty"] == {"files": 1, "lines": 30}
    rep = S.format_stall_report(r["suspects"])
    assert rep.startswith("[noc-guard:background-agent-idle] STALL SUSPECT")
    assert f"git -C {wt} add -A && git -C {wt} commit" in rep and "SendMessage" in rep
    assert "--no-verify" not in rep


def test_worktree_from_meta_and_task_branch_slug(tmp_path):
    wt = tmp_path / "r" / ".claude" / "worktrees" / "s1"
    wt.mkdir(parents=True)
    assert S.resolve_worktree({"worktreePath": str(wt)}, {"cwd": None, "worktree_hints": []}) == str(wt)
    hint = {"cwd": str(tmp_path / "r"), "worktree_hints": ["slug:s1"]}
    assert S.resolve_worktree({}, hint) == str(wt)  # task_branch slug under the primary's worktrees/
    sn = snap([asst([], cwd=str(wt / "sub")), tool("t", name="mcp__noctusai__noctus_dev_task_branch",
                                                    action="start", slug="s1")])
    assert S.resolve_worktree({}, sn) == str(wt)


# ---- hook stall leg --------------------------------------------------------------------------
def test_hook_reports_stall_once_and_logs_telemetry(tmp_path, monkeypatch):
    _env(monkeypatch, tmp_path)
    _agent(tmp_path, "stall", GEN, age=300)
    now = time.time()
    payload = {"session_id": SID, "hook_event_name": "PostToolUse"}
    text = IDLE.run(payload, now=now)
    assert text and "STALL SUSPECT" in text and "stall" in text
    assert IDLE.run(payload, now=now + IDLE.SCAN_EVERY_S + 1) is None  # reminded later, not every scan
    ev = [json.loads(x) for x in (tmp_path / "ev.ndjson").read_text().splitlines()]
    assert [e.get("leg") for e in ev] == ["stall"]
    assert ev[0]["agent_id"] == "stall" and ev[0]["phase"] == "generating"


def test_hook_stall_leg_silent_for_healthy_agents(tmp_path, monkeypatch):
    _env(monkeypatch, tmp_path)
    _agent(tmp_path, "ok", GEN, age=30)
    assert IDLE.run({"session_id": SID}, now=time.time()) is None


# ---- noctus.dev.agent_watch ------------------------------------------------------------------
class _Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += s


def _scans(*results):
    it = iter(results)
    calls = []

    def scan(sid, stall_s, ids):
        calls.append((sid, stall_s, ids))
        return next(it)
    return scan, calls


RUN = {"agent_id": "a1", "phase": "generating", "silent_s": 10, "threshold_s": 240}


def test_watch_exits_on_first_suspect():
    sus = dict(RUN, silent_s=300, worktree=None, dirty=None, retries=0, last_tool="Bash(ls)")
    scan, calls = _scans({"running": [RUN], "suspects": []}, {"running": [sus], "suspects": [sus]})
    c = _Clock()
    r = W.agent_watch(session_id=SID, scan=scan, sleep=c.sleep, clock=c, poll_s=30)
    assert r["status"] == "stall_suspect" and r["polls"] == 2 and c.t == 30
    assert r["report"].startswith("[noc-guard:agent-watch] STALL SUSPECT")


def test_watch_exits_when_all_watched_finished():
    scan, _ = _scans({"running": [RUN], "suspects": []}, {"running": [], "suspects": []})
    c = _Clock()
    r = W.agent_watch(session_id=SID, scan=scan, sleep=c.sleep, clock=c)
    assert r["status"] == "all_finished" and r["ok"] is True and r["watched"] == ["a1"]


def test_watch_times_out_bounded():
    scan, calls = _scans(*[{"running": [RUN], "suspects": []}] * 100)
    c = _Clock()
    r = W.agent_watch(session_id=SID, scan=scan, sleep=c.sleep, clock=c, poll_s=30, max_runtime_s=95)
    assert r["status"] == "timeout" and len(calls) == 4 and c.t == 90


def test_watch_nothing_to_watch_is_not_ok_and_no_session_is_not_configured(monkeypatch):
    scan, _ = _scans({"running": [], "suspects": []})
    r = W.agent_watch(session_id=SID, scan=scan, sleep=lambda s: None)
    assert r["ok"] is False and r["status"] == "nothing_to_watch"
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
    assert W.agent_watch(scan=scan)["status"] == "not_configured"


def test_watch_once_is_a_snapshot_and_poll_is_clamped():
    scan, calls = _scans({"running": [RUN], "suspects": []})
    r = W.agent_watch(session_id=SID, scan=scan, once=True, stall_s=99, agent_ids=["a1"])
    assert r["status"] == "running" and calls == [(SID, 99, ["a1"])]
    scan2, calls2 = _scans(*[{"running": [RUN], "suspects": []}] * 10)
    c = _Clock()
    W.agent_watch(session_id=SID, scan=scan2, sleep=c.sleep, clock=c, poll_s=0.01, max_runtime_s=12)
    assert c.t == 10  # poll clamped to 5s: no busy loop
