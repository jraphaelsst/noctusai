"""Spike track (Sandeco proposal 5): a `spike/<slug>` branch is never enqueued, integrated or trained.

Also the merge-path leg of the AC <-> test trace: enqueue REPORTS it (shadow) and still queues.
Real git throughout (the guardian's `World`); the only injection is the documented DI seams.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tests.test_guardian_pure_push_enqueue import _ENV as _WORLD_ENV, World, sh  # noqa: E402
from tests.test_task_branch import FakeGit, _anc_pairs  # noqa: E402
from tools.noctus.dev import release_steward as RS  # noqa: E402
from tools.noctus.dev import spec_trace as ST  # noqa: E402
from tools.noctus.dev import task_branch as T  # noqa: E402


@pytest.fixture()
def world(tmp_path):
    return World(tmp_path)


def _events() -> list[dict]:
    p = Path(os.environ["NOCTUS_GUARD_EVENT_LOG"])
    return [json.loads(ln) for ln in p.read_text().splitlines()] if p.exists() else []


def _spike(world: World, slug: str = "x") -> Path:
    wt = world.worktree(branch=f"spike/{slug}", name=f"spike-{slug}")
    (wt / "src" / "b.txt").write_text("b\n")
    world.set_counts(wt)
    world.commit(wt, "spike: try b")
    world.push(wt, f"spike/{slug}")
    return wt


def test_is_spike():
    assert ST.is_spike("spike/x") and ST.is_spike("refs/heads/spike/x") and ST.is_spike("origin/spike/x")
    assert not ST.is_spike("feat/spike-x") and not ST.is_spike("feat/spike/x") and not ST.is_spike(None)


@pytest.mark.parametrize("kw", [{"slug": "spike/x"}, {"slug": "x", "branch": "spike/x"}])
def test_enqueue_refuses_a_spike_and_pushes_nothing(world, kw):
    _spike(world)
    res = T.task_branch(action="enqueue", confirm=True, run=world.runner(), primary_root=str(world.repo), **kw)
    assert res["status"] == "refused" and res["exit_code"] == 1 and res["refused"] == "spike_track", res
    assert "learning note" in res["error"] and "spec draft" in res["error"]
    assert world.mq_refs() == []
    ev = [e for e in _events() if e["guard"] == ST.GATE_SPIKE]
    assert ev and ev[-1]["outcome"] == "deny"


def test_integrate_refuses_a_spike(world):
    _spike(world)
    before = sh(world.repo, "git", "rev-parse", "origin/dev")
    res = T.task_branch(action="integrate", slug="spike/x", confirm=True, run=world.runner(),
                        primary_root=str(world.repo))
    assert res["status"] == "refused" and res["refused"] == "spike_track", res
    sh(world.repo, "git", "fetch", "-q", "origin")
    assert sh(world.repo, "git", "rev-parse", "origin/dev") == before


def test_train_refuses_a_spike(world):
    _spike(world)
    res = T.task_branch(action="train", slugs=["x"], branch_prefix="spike/", confirm=True, run=world.runner(),
                        primary_root=str(world.repo), worktrees_dir=".claude/worktrees")
    assert res["status"] == "refused" and "spike" in res["message"], res


def test_steward_request_refuses_a_spike(tmp_path):
    store = RS.StewardStore(tmp_path, resolve_head=lambda b: "a" * 40)
    res = store.request("s1", "x", branch="spike/x")
    assert res.get("ok") is False and "spike" in res["error"], res


def test_start_creates_the_spike_branch_construction_leg():
    fake = FakeGit(refs={"origin/dev": "d0"}, anc=_anc_pairs([]))
    res = T.task_branch(action="start", slug="x", branch="spike/x", confirm=True, run=fake)
    assert res["status"] == "started" and res["branch"] == "spike/x", res
    assert fake.ran("worktree add .claude/worktrees/x -b spike/x origin/dev")
    assert "never enqueued" in res["spike_track"]


def test_start_ignores_a_non_spike_branch_argument_as_before():
    fake = FakeGit(refs={"origin/dev": "d0"}, anc=_anc_pairs([]))
    res = T.task_branch(action="start", slug="x", branch="fix/x", confirm=True, run=fake)
    assert res["branch"] == "feat/x" and "spike_track" not in res


def test_enqueue_reports_the_ac_trace_in_shadow_and_still_queues(world):
    wt = world.worktree()
    (wt / "specs").mkdir()
    (wt / "specs" / "s.md").write_text("# s\n## Acceptance criteria\n1. one\n2. two\n")
    (wt / "src" / "test_s.txt").write_text("test_ac1_one\n")
    world.set_counts(wt)
    world.commit(wt, "feat: s\n\nSpec: specs/s.md")
    head = world.push(wt, "feat/x")
    res = world.enqueue()
    assert res["status"] == "queued", res
    tr = res["ac_test_trace"]
    assert tr["mode"] == "warn" and tr["status"] == "missing" and tr["specs"][0]["missing"] == ["2"]
    assert res["enqueued_sha"] == head
    ev = [e for e in _events() if e["guard"] == ST.GATE_AC]
    assert ev and ev[-1]["outcome"] == "warn"


# -- discard: keep the learning, throw the code away (owner, 2026-12-07) ----------------------------------------

class _Pointers:
    """The PointerOps seam: an open pointer whose update succeeds or fails."""

    def __init__(self, ok: bool = True) -> None:
        self.ok, self.notes = ok, []

    def latest(self, branch):
        return {"branch": branch, "status": "on_going"}

    def latest_checked(self, branch):
        return self.latest(branch), {"store_ok": True}

    def update(self, **kw):
        self.notes.append(kw)
        return {"ok": self.ok, "row": {}, "push": {"ok": self.ok}, "error": "ledger down"}


def _discard(world, ops, *, confirm=True, branch="spike/x", slug="spike-x",
             spike_exit="learning: carousels need a template, see FINDINGS"):
    return T.task_branch(action="cleanup", slug=slug, branch=branch, confirm=confirm, run=world.runner(),
                         primary_root=str(world.repo), pointer_ops=ops, spike_exit=spike_exit)


def _refs(world) -> str:
    return sh(world.repo, "git", "for-each-ref") + sh(world.origin, "git", "for-each-ref")


def test_discard_saves_the_exit_then_removes_worktree_local_and_remote(world):
    wt, ops = _spike(world), _Pointers()
    (wt / "scratch.txt").write_text("uncommitted\n")
    res = _discard(world, ops)
    assert res["status"] == "cleaned", res
    assert not wt.exists() and "spike/x" not in _refs(world)
    assert ops.notes[0]["status"] == "canceled" and "carousels need a template" in ops.notes[0]["notes"]


@pytest.mark.parametrize("bad", [None, "", "done", "learning:", "learning: short"])
def test_discard_without_a_real_exit_deletes_nothing(world, bad):
    wt, ops = _spike(world), _Pointers()
    res = _discard(world, ops, spike_exit=bad)
    assert res["status"] == "blocked" and res["refused"] == "spike_exit", res
    assert wt.exists() and _refs(world).count("spike/x") == 3 and ops.notes == []


def test_discard_deletes_nothing_when_the_learning_was_not_saved(world):
    wt = _spike(world)
    res = _discard(world, _Pointers(ok=False))
    assert res["status"] == "blocked" and res["refused"] == "spike_exit_not_saved", res
    assert wt.exists() and _refs(world).count("spike/x") == 3


def test_discard_dry_run_deletes_nothing(world):
    wt, ops = _spike(world), _Pointers()
    res = _discard(world, ops, confirm=False)
    assert res["status"] == "planned" and wt.exists() and ops.notes == []


def test_spike_exit_never_unlocks_an_unmerged_normal_branch(world):
    wt = world.worktree()
    (wt / "src" / "b.txt").write_text("b\n")
    world.commit(wt, "feat: real work")
    res = _discard(world, _Pointers(), slug="x", branch="feat/x")
    assert res["status"] == "blocked" and wt.exists(), res


def _start_second(world):
    return T.task_branch(action="start", slug="y", branch="spike/y", confirm=False, run=world.runner(),
                         primary_root=str(world.repo), wire_env=False)


def test_start_is_blocked_while_a_spike_is_past_its_timebox(world, monkeypatch):
    monkeypatch.setitem(_WORLD_ENV, "GIT_COMMITTER_DATE", "2020-01-01T00:00:00+0000")
    _spike(world)
    res = _start_second(world)
    assert res["status"] == "blocked" and res["expired_spikes"][0]["branch"] == "spike/x", res


def test_start_is_allowed_while_the_other_spike_is_fresh(world):
    _spike(world)
    assert _start_second(world)["status"] == "planned"
