"""task_branch integrate/enqueue: an unscored engineer slice gets a PROVISIONAL row written by
construction (source auto-at-enqueue); it is refused only when that write fails."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_task_branch import FakeGit, FakePointerOps, _anc_pairs  # noqa: E402
from tools.noctus.dev import task_branch as T  # noqa: E402


def _fake():
    return FakeGit(refs={"origin/dev": "d0", "feat/x": "b0"}, anc=_anc_pairs([]),
                   logs={"d0..b0": "c1 x", "b0..d0": ""}, head_sha="b0")


def _ops(agent):
    return FakePointerOps(latest={"feat/x": {"status": "on_going", "commit": "p", "agent": agent}})


def _measure(branch, head, *, source, base="origin/dev", git=None):
    return {"model": "m", "q": {}, "branch": branch, "sha": head, "tokens": 10,
            "wall_s_measured": 60.0, "provisional": True, "source": source, "evidence": {}}


def test_engineer_slice_without_score_is_auto_scored_provisionally():
    calls: list = []
    res = T.task_branch(action="integrate", slug="x", confirm=True, run=_fake(),
                        pointer_ops=_ops("backend-engineer"), slice_scores_reader=lambda: [],
                        score_writer=_scorer(calls), slice_measurer=_measure)
    assert res["status"] == "integrated"
    assert res["slice_score"] == {"scored": ["x"], "provisional": True, "source": "auto-at-enqueue"}
    assert calls[0][0] == "x" and calls[0][1] == "backend-engineer"
    assert calls[0][3]["score"]["source"] == "auto-at-enqueue"


def test_unscored_slice_is_refused_only_when_the_auto_write_fails():
    fake = _fake()
    res = T.task_branch(action="integrate", slug="x", confirm=True, run=fake,
                        pointer_ops=_ops("backend-engineer"), slice_scores_reader=lambda: [],
                        score_writer=lambda *a, **k: {"ok": False, "error": "store down"},
                        slice_measurer=_measure)
    assert res["refused"] == "slice_unscored" and res["status"] == "blocked"
    assert res["unscored"] == [{"slug": "x", "agent": "backend-engineer"}]
    assert "dispatch_log_completion(slug='x'" in res["log_completion_calls"][0]
    assert "store down" in res["score_error"]
    assert fake.pushes() == []


def test_scored_engineer_slice_integrates():
    res = T.task_branch(action="integrate", slug="x", confirm=True, run=_fake(),
                        pointer_ops=_ops("backend-engineer"),
                        slice_scores_reader=lambda: [{"slug": "x"}])
    assert res["status"] == "integrated"


def test_inline_tech_lead_branch_is_exempt():
    res = T.task_branch(action="integrate", slug="x", confirm=True, run=_fake(),
                        pointer_ops=_ops("tech-lead"), slice_scores_reader=lambda: [])
    assert res["status"] == "integrated"


def test_missing_pointer_is_not_an_exemption():
    calls: list = []
    res = T.task_branch(action="integrate", slug="x", confirm=True, run=_fake(),
                        pointer_ops=FakePointerOps(), slice_scores_reader=lambda: [],
                        score_writer=_scorer(calls), slice_measurer=_measure)
    assert res["status"] == "integrated" and calls and calls[0][1] == "engineer"


def test_accept_unscored_needs_a_real_reason_and_is_recorded():
    kw = dict(action="integrate", slug="x", confirm=False, pointer_ops=_ops("frontend-engineer"),
              slice_scores_reader=lambda: [])
    short = T.task_branch(run=_fake(), accept_unscored="short", **kw)
    assert "accepted_unscored" not in short
    assert short["slice_score"] == {"would_auto_score": ["x"], "provisional": True}
    res = T.task_branch(run=_fake(), accept_unscored="engineer died before returning", **kw)
    assert res["status"] == "planned"
    assert res["accepted_unscored"]["slugs"] == ["x"]


def test_unreadable_ledger_blocks():
    def boom():
        raise RuntimeError("store down")
    res = T.task_branch(action="integrate", slug="x", confirm=True, run=_fake(),
                        pointer_ops=_ops("backend-engineer"), slice_scores_reader=boom)
    assert res["refused"] == "slice_scores_unreadable"


def test_train_checks_each_rider():
    ops = FakePointerOps(latest={
        "feat/a": {"agent": "backend-engineer"}, "feat/b": {"agent": "backend-engineer"}})
    missing = T.slice_unscored_riders(
        ["a", "b"], ops=ops, branch_prefix="feat/", reader=lambda: [{"slug": "a"}])
    assert missing == [{"slug": "b", "agent": "backend-engineer"}]


def test_no_pointer_ops_skips_gate():
    assert T.slice_unscored_riders(["a"], ops=None, branch_prefix="feat/", reader=lambda: []) == []


# -- score= writes the row itself (no refuse-and-ask) --------------------------------------
def _scorer(calls):
    def w(slug, agent, duration, **kw):
        calls.append((slug, agent, duration, kw))
        return {"ok": True}
    return w


def test_score_payload_is_written_by_integrate_instead_of_refusing():
    calls: list = []
    res = T.task_branch(action="integrate", slug="x", confirm=True, run=_fake(),
                        pointer_ops=_ops("backend-engineer"), slice_scores_reader=lambda: [],
                        score={"model": "m", "q": {"Q1": 3}, "duration_minutes": 12},
                        score_writer=_scorer(calls))
    assert res["status"] == "integrated"
    assert res["slice_score"] == {"scored": "x", "agent": "backend-engineer"}
    assert calls[0][0] == "x" and calls[0][2] == 12 and calls[0][3]["score"] == {"model": "m", "q": {"Q1": 3}}


def test_score_in_plan_mode_writes_nothing():
    calls: list = []
    res = T.task_branch(action="integrate", slug="x", confirm=False, run=_fake(),
                        pointer_ops=_ops("backend-engineer"), slice_scores_reader=lambda: [],
                        score={"model": "m", "q": {}}, score_writer=_scorer(calls))
    assert res["status"] == "planned" and res["slice_score"] == {"would_score": ["x"]}
    assert calls == []


def test_failed_score_write_still_refuses_with_the_reason():
    res = T.task_branch(action="integrate", slug="x", confirm=True, run=_fake(),
                        pointer_ops=_ops("backend-engineer"), slice_scores_reader=lambda: [],
                        score={"model": "m"}, score_writer=lambda *a, **k: {"ok": False, "error": "bad q"})
    assert res["refused"] == "slice_unscored" and res["score_error"] == "bad q"
