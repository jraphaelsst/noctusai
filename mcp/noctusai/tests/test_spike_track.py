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

from tests.test_guardian_pure_push_enqueue import World, sh  # noqa: E402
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
