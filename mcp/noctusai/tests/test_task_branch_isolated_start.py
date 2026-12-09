"""task_branch start from inside a harness-isolated agent worktree renames in place (no second worktree),
and enqueue judges the steward request's filed head instead of the slug's (possibly stale) local ref.

2026-12-05: a second worktree on `feat/<slug>` left the local ref parked at the dev tip while the agent pushed
from its own worktree; reconcile + enqueue then read the stale ref (4 false `landed`, 3 false `up_to_date`).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_task_branch import FakeGit, _anc_pairs  # noqa: E402

from tools.noctus.dev import task_branch as T  # noqa: E402

AGENT_WT = "/repo/.claude/worktrees/agent-abc123"
PORCELAIN = (
    "worktree /repo\nHEAD d0\nbranch refs/heads/dev\n\n"
    f"worktree {AGENT_WT}\nHEAD d0\nbranch refs/heads/worktree-agent-abc123\n\n"
)


class Ptr:
    def __init__(self):
        self.appends = []

    def latest(self, branch):
        return None

    def append(self, **kw):
        self.appends.append(kw)
        return {"ok": True, "row": {"project": "p"}, "push": {"ok": True}}


def _fake(**kw):
    return FakeGit(refs={"origin/dev": "d0", "HEAD": "d0"}, anc=_anc_pairs([]), porcelain=PORCELAIN, **kw)


def test_start_in_isolated_agent_renames_in_place_without_a_second_worktree():
    fake, ptr, events = _fake(), Ptr(), []
    res = T.task_branch(action="start", slug="x", confirm=True, run=fake, pointer_ops=ptr,
                        worktree_path=AGENT_WT, event_fn=lambda *a, **k: events.append((a, k)))
    assert res["status"] == "started" and res["renamed_in_place"] is True
    assert res["worktree"] == AGENT_WT and res["previous_branch"] == "worktree-agent-abc123"
    assert not fake.ran("worktree add")
    assert fake.ran("branch -m feat/x")
    assert any(c[:3] == ["git", "branch", "-m"] and cwd == AGENT_WT for c, cwd in fake.calls)
    assert ptr.appends[0]["branch"] == "feat/x" and ptr.appends[0]["worktree"] == AGENT_WT
    assert events and events[0][0][0] == "task-branch-isolated-start" and events[0][1]["target"] == "x"


def test_start_in_isolated_agent_dry_run_changes_nothing():
    fake = _fake()
    res = T.task_branch(action="start", slug="x", confirm=False, run=fake, worktree_path=AGENT_WT)
    assert res["status"] == "planned" and res["renamed_in_place"] is True
    assert not fake.ran("branch -m") and not fake.ran("worktree add")


def test_start_in_isolated_agent_refuses_an_existing_target_branch():
    fake = FakeGit(refs={"origin/dev": "d0", "HEAD": "d0", "feat/x": "d0"}, anc=_anc_pairs([]), porcelain=PORCELAIN)
    res = T.task_branch(action="start", slug="x", confirm=True, run=fake, worktree_path=AGENT_WT)
    assert res["status"] == "error" and "already exists" in res["error"]
    assert not fake.ran("branch -m")


def test_start_from_a_normal_worktree_still_creates_one():
    fake = _fake()
    res = T.task_branch(action="start", slug="x", confirm=True, run=fake, worktree_path="/repo/.claude/worktrees/other")
    assert res["status"] == "started" and "renamed_in_place" not in res
    assert fake.ran("worktree add .claude/worktrees/x -b feat/x origin/dev")


class Store:
    def __init__(self, req):
        self._req = req

    def requests(self):
        return {"x": self._req}


def test_enqueue_judges_the_requests_head_not_a_stale_local_ref():
    """Local feat/x-impl sits AT the dev tip; the request's head carries real work: never `up_to_date`."""
    fake = FakeGit(refs={"origin/dev": "d0", "feat/x-impl": "d0", "r1^{commit}": "r1"}, anc=_anc_pairs([("d0", "r1")]),
                   logs={"d0..r1": "r1 work\n"})
    res = T.task_branch(action="enqueue", slug="x", confirm=False, run=fake,
                        steward_store=Store({"branch": "feat/x-impl", "head_sha": "r1", "status": "queued_for_steward"}))
    assert res["status"] != "up_to_date"
    assert res["branch"] == "feat/x-impl" and res["stale_local_ref"] == {"local": "d0", "judged": "r1"}


def test_enqueue_refuses_when_the_requests_head_does_not_resolve():
    fake = FakeGit(refs={"origin/dev": "d0", "feat/x": "d0"}, anc=_anc_pairs([]))
    res = T.task_branch(action="enqueue", slug="x", confirm=False, run=fake,
                        steward_store=Store({"branch": "feat/x", "head_sha": "ffff", "status": "queued_for_steward"}))
    assert res["status"] == "error" and "head_sha" in res["error"]
