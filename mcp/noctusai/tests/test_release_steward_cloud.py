"""A steward request filed in a cloud session is refused out loud.

The steward's files live in ~/.noctus of ONE machine. A cloud container writes its own copy, nobody reads it, and the
container is deleted: the delivery used to be lost with a success message.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import release_steward as rs  # noqa: E402

CLOUD = {"CLAUDE_CODE_REMOTE": "true"}


@pytest.fixture()
def store(tmp_path):
    return rs.StewardStore(tmp_path, resolve_head=lambda b: "a" * 40)


@pytest.mark.parametrize("action", sorted(set(rs.ACTIONS) - {"status", "roles", "mine", "inbox", "deliverable", "verdicts"}))
def test_every_write_is_refused_in_the_cloud_and_nothing_is_written(store, tmp_path, action):
    res = rs.run_action(action, "s1", store=store, env=CLOUD, slug="x", branch="feat/x", name="n", reason="r")
    assert res["ok"] is False and res["status"] == "refused_cloud_session", res
    assert rs.cli_exit_code(res) == rs.EXIT_ERROR
    assert list(tmp_path.iterdir()) == []


def test_the_refusal_says_how_to_deliver_from_the_cloud(store):
    res = rs.run_action("request", "s1", store=store, env=CLOUD, slug="x", branch="feat/x")
    assert "feat/x" in res["error"] and "push" in res["error"] and "owner" in res["error"]


@pytest.mark.parametrize("action", ["status", "mine", "inbox", "roles"])
def test_reads_answer_but_say_the_view_is_empty_by_construction(store, action):
    res = rs.run_action(action, "s1", store=store, env=CLOUD)
    assert any("cloud" in w for w in res["warnings"]), res


@pytest.mark.parametrize("env", [{}, {"CLAUDE_CODE_REMOTE": ""}, {"CLAUDE_CODE_REMOTE": "false"}])
def test_a_local_session_files_as_before(store, env):
    res = rs.run_action("request", "s1", store=store, env=env, slug="x", head_sha="a1")
    assert res["ok"] is True, res
