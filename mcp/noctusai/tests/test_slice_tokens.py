"""Tokens of a slice, read from the transcripts of the subagents that pushed its branch."""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import slice_tokens as st  # noqa: E402


def _msg(mid: str, *, inp=0, out=0, write=0, read=0, cmd: str | None = None) -> str:
    content = [{"type": "tool_use", "name": "Bash", "input": {"command": cmd}}] if cmd else []
    return json.dumps({"type": "assistant", "message": {"id": mid, "content": content, "usage": {
        "input_tokens": inp, "output_tokens": out, "cache_creation_input_tokens": write,
        "cache_read_input_tokens": read}}})


def _agent(root: Path, aid: str, *lines: str, age_days: float = 0) -> Path:
    p = root / "proj" / "sess" / "subagents" / f"agent-{aid}.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(lines) + "\n")
    t = time.time() - age_days * 86400
    os.utime(p, (t, t))
    return p


PUSH = "cd wt && git push -u origin feat/x 2>&1 | tail -3"


def test_sums_new_tokens_once_per_message_and_leaves_cache_reads_out(tmp_path):
    _agent(tmp_path, "a1", _msg("m1", inp=10, out=5, write=100, read=9999, cmd=PUSH),
           _msg("m1", inp=10, out=5, write=100), _msg("m2", inp=1, out=2))
    res = st.slice_tokens("feat/x", root=tmp_path)
    assert res["tokens"] == 118 and res["agents"] == ["a1"] and res["source"] == "transcript:1 agent(s)"


def test_two_agents_on_one_branch_add_up(tmp_path):
    _agent(tmp_path, "a1", _msg("m1", out=5, cmd=PUSH))
    _agent(tmp_path, "a2", _msg("m2", out=7, cmd="git push origin HEAD:refs/heads/feat/x"))
    assert st.slice_tokens("feat/x", root=tmp_path)["tokens"] == 12


def test_an_agent_counts_for_the_branch_it_pushed_most_only(tmp_path):
    _agent(tmp_path, "a1", _msg("m1", out=5, cmd=PUSH), _msg("m2", out=5, cmd="git push origin feat/other"),
           _msg("m3", out=5, cmd="git push origin feat/other"))
    assert st.slice_tokens("feat/x", root=tmp_path)["tokens"] is None
    assert st.slice_tokens("feat/other", root=tmp_path)["tokens"] == 15


@pytest.mark.parametrize("cmd", ["git log feat/x", "echo push feat/x", "git push origin --delete feat/x",
                                 "git push origin feat/x-two", "git push origin feat/y; git log feat/x"])
def test_reading_deleting_or_a_longer_name_is_not_ownership(tmp_path, cmd):
    _agent(tmp_path, "a1", _msg("m1", out=5, cmd=cmd))
    res = st.slice_tokens("feat/x", root=tmp_path)
    assert res["tokens"] is None and res["source"].startswith("unmeasured")


def test_old_transcripts_are_out_of_the_window(tmp_path):
    _agent(tmp_path, "a1", _msg("m1", out=5, cmd=PUSH), age_days=30)
    assert st.slice_tokens("feat/x", root=tmp_path)["tokens"] is None


def test_no_transcripts_folder_is_unmeasured(tmp_path):
    assert st.slice_tokens("feat/x", root=tmp_path / "none")["tokens"] is None
