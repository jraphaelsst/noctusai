"""task_branch cleanup: a Claude-Code-locked agent worktree is torn down, a foreign lock is refused,
and a worktree folder that is already gone is "already removed" (not a FileNotFoundError crash).

Real git against a local bare remote (same harness as the landed-equivalence tests)."""
from __future__ import annotations

import shutil

from tests.test_task_branch_landed_equivalence import _call, _land, _runner, _setup, _sh
from tools.noctus.dev import task_branch as T


def _cleanup(primary):
    return T.task_branch(
        action="cleanup", slug="x", confirm=True, primary_root=str(primary), run=_runner(primary),
        post_integrate=lambda *a: {"status": "skipped"},
    )


def test_claude_agent_lock_is_unlocked_and_removed(tmp_path):
    primary, wt = _setup(tmp_path)
    _sh(primary, "worktree", "lock", "--reason", "claude agent agent-a14cf1141d6083902 (pid 8958)", str(wt))
    _land(primary, wt, rebased=True)
    res = _call(primary)
    assert res["auto_cleanup"]["status"] == "cleaned", res["auto_cleanup"]
    assert not wt.exists()
    assert _sh(primary, "branch", "--list", "feat/x") == ""


def test_foreign_lock_is_refused_naming_the_reason(tmp_path):
    primary, wt = _setup(tmp_path)
    _sh(primary, "worktree", "lock", "--reason", "owner is debugging here", str(wt))
    _land(primary, wt, rebased=True)
    res = _call(primary)
    ac = res["auto_cleanup"]
    assert ac["status"] != "cleaned", ac
    assert "owner is debugging here" in ac["reason"], ac
    assert wt.exists()


def test_missing_worktree_folder_is_already_removed(tmp_path):
    primary, wt = _setup(tmp_path)
    _land(primary, wt, rebased=True)
    shutil.rmtree(wt)
    res = _cleanup(primary)
    assert res["status"] == "cleaned", res
    assert _sh(primary, "branch", "--list", "feat/x") == ""


def test_missing_worktree_unmerged_branch_is_refused(tmp_path):
    primary, wt = _setup(tmp_path)
    _land(primary, wt, rebased=False)
    shutil.rmtree(wt)
    res = _cleanup(primary)
    assert res["status"] == "blocked", res
    assert _sh(primary, "branch", "--list", "feat/x") != ""


def test_is_dirty_tolerates_missing_cwd(tmp_path):
    assert T._is_dirty_excluding_gitignored(_runner(tmp_path), str(tmp_path / "gone")) is False
