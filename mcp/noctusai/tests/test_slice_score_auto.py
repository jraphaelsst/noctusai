"""Nobody has to remember to score a slice (owner, 2026-12-12): an unscored engineer slice gets a PROVISIONAL
slice-scores row written from measured data - at handback (SubagentStop hook), at filing (release_steward request)
or at enqueue (task_branch) - instead of a refusal. A `-vN` re-push reuses it; a judged row supersedes it."""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_task_branch import FakeGit, FakePointerOps, _anc_pairs  # noqa: E402
from tools.noctus.dev import dispatch_token_log as DTL  # noqa: E402
from tools.noctus.dev import release_steward as RS  # noqa: E402
from tools.noctus.dev import slice_score_gate as G  # noqa: E402
from tools.noctus.dev import slice_tokens as ST  # noqa: E402
from tools.noctus.dev import task_branch as T  # noqa: E402
from tools.noctus.team import agent_metrics as AM  # noqa: E402

ENG = {"agent": "backend-engineer", "status": "on_going", "commit": "p"}
SID = "44444444-dddd"
HOOK = Path(__file__).resolve().parents[3] / "scripts" / "hooks" / "claude-slice-score-at-handback.py"


class Writer:
    """Records what the gate would write (the `dispatch_token_log.log_completion` signature)."""

    def __init__(self):
        self.calls: list[tuple] = []

    def __call__(self, slug, agent, duration, **kw):
        self.calls.append((slug, agent, duration, kw))
        return {"ok": True}


def _measurer(branch, head, *, source, base="origin/dev", git=None):
    return {"model": "claude-opus-5-5", "q": dict(G.NEUTRAL_Q), "branch": branch, "sha": head, "tokens": 1200,
            "tool_uses": 40, "wall_s_measured": 600.0, "first_pass": True, "rework_commits": 0,
            "provisional": True, "source": source, "evidence": {"transcript": "transcript:1 agent(s)"}}


def _agent(table):
    return lambda b: (table.get(b) or {}).get("agent")


# -- filing: an unscored engineer slice is FILED with a provisional row -----------------------

def _store(tmp_path, rows, writer):
    def checks(slug, branch, head, score=None, auto=False):
        return [G.filing_item(slug, branch, head, pointer_agent=_agent({f"feat/{slug}": ENG}), reader=lambda: rows,
                              score=score, writer=writer, auto=auto, measurer=_measurer)]
    return RS.StewardStore(tmp_path, resolve_head=lambda b: "b0" * 20, filing_checks=checks,
                           deliverable_check=lambda b, h, v: {"ok": True, "verdict": "deliverable", "head_sha": h,
                                                              "failing": [], "items": []})


def test_filing_an_unscored_engineer_slice_writes_a_provisional_row_and_queues(tmp_path):
    w = Writer()
    r = _store(tmp_path, [], w).request(SID, "x", branch="feat/x")
    assert r["status"] == "queued_for_steward", r
    (slug, agent, duration, kw) = w.calls[0]
    assert (slug, agent, duration) == ("x", "backend-engineer", 10.0)
    sc = kw["score"]
    assert sc["provisional"] is True and sc["source"] == "auto-at-filing" and sc["sha"] == "b0" * 20
    assert sc["q"] == {f"Q{i}": None for i in range(1, 8)} and kw["estimated_tokens"] == 1200


def test_a_v2_repush_reuses_the_provisional_row(tmp_path):
    w = Writer()
    rows = [{"slug": "x", "branch": "feat/x", "provisional": True, "source": "auto-at-filing"}]
    r = _store(tmp_path, rows, w).request(SID, "x-v2", branch="feat/x-v2")
    assert r["status"] == "queued_for_steward" and w.calls == []


def test_a_judged_score_passed_at_filing_still_wins_over_the_automatic_one(tmp_path):
    w = Writer()
    r = _store(tmp_path, [], w).request(SID, "x", branch="feat/x", score={"model": "m", "q": {"Q1": 3}})
    assert r["status"] == "queued_for_steward"
    assert w.calls[0][3]["score"] == {"model": "m", "q": {"Q1": 3}}  # the judged payload, not a provisional one


def test_an_inline_branch_writes_nothing():
    w = Writer()
    item = G.filing_item("x", "feat/x", "b0", pointer_agent=_agent({"feat/x": {"agent": "self-branch"}}),
                         reader=lambda: [], writer=w, measurer=_measurer)
    assert item["ok"] and w.calls == []


# -- enqueue: the steward's backstop writes it too ---------------------------------------------

def test_enqueue_of_an_unscored_slice_writes_the_row_and_goes_on(tmp_path):
    w = Writer()
    fake = FakeGit(refs={"origin/dev": "d0", "feat/x": "b0"}, anc=_anc_pairs([]),
                   logs={"d0..b0": "c1 x", "b0..d0": ""}, head_sha="b0")
    res = T.task_branch(action="enqueue", slug="x", confirm=True, run=fake,
                        pointer_ops=FakePointerOps(latest={"feat/x": ENG}), slice_scores_reader=lambda: [],
                        score_writer=w, slice_measurer=_measurer,
                        recurrence_fn=lambda keys, *, window_days=14: [
                            {"class": "k", "n_14d": 4, "sessions": 2, "open_fix": None}],
                        andon_today=dt.date(2026, 12, 12))
    assert res["refused"] == "refusal_recurrence"  # the gate AFTER the slice gate: the slice gate passed
    assert w.calls and w.calls[0][3]["score"]["source"] == "auto-at-enqueue"


def test_enqueue_plan_writes_nothing_and_says_so():
    w = Writer()
    refusal, accepted, scored = T._slice_score_gate(
        lambda *a: (0, "", ""), slug="x", branch="feat/x", branch_prefix="feat/", dev="d0", head="b0",
        pointer_fn=FakePointerOps(latest={"feat/x": ENG}), accept_unscored=None,
        slice_scores_reader=lambda: [], score_writer=w, slice_measurer=_measurer, confirm=False)
    assert refusal is None and accepted is None and scored == {"would_auto_score": ["x"], "provisional": True}
    assert w.calls == []


# -- the measurement --------------------------------------------------------------------------

def test_measure_reads_git_and_the_transcript_and_leaves_the_rubric_unjudged():
    def git(*args):
        if args[0] == "log":
            return 0, "feat: a\nfixup! feat: a\nRevert \"x\"\ntest: b\n", ""
        return 0, "mcp/noctusai/tools/x.py\nmcp/noctusai/tests/test_x.py\n", ""

    def transcript(branch):
        return {"tokens": 500, "tool_uses": 12, "wall_s": 90.0, "model": "claude-opus-5-5",
                "handback": None, "source": "transcript:1 agent(s)"}
    p = G.measure("feat/x", "b0", source=G.AUTO_HANDBACK, git=git, transcript=transcript)
    assert p["q"] == G.NEUTRAL_Q and p["provisional"] and p["source"] == "auto-at-handback"
    assert (p["tokens"], p["tool_uses"], p["wall_s_measured"], p["model"]) == (500, 12, 90.0, "claude-opus-5-5")
    assert p["rework_commits"] == 2 and p["first_pass"] is False
    ev = p["evidence"]
    assert ev["commits"] == 4 and ev["changed_files"] == 2 and ev["tests_changed"] == 1
    assert ev["red_evidence"].startswith("unmeasured")


def test_measure_names_an_unreadable_git_never_a_zero():
    p = G.measure("feat/x", None, source=G.AUTO_FILING, git=lambda *a: (128, "", "bad ref"),
                  transcript=lambda b: {"source": "unmeasured: none"})
    assert p["evidence"]["git"].startswith("unavailable") and "commits" not in p["evidence"]
    assert p["model"] == "unknown" and p["tokens"] is None


def test_the_row_carries_provenance_and_nulls_the_weighted_score():
    built = DTL.build_score_row("x", "backend-engineer", _measurer("feat/x", "b0", source="auto-at-filing"))
    row = built["row"]
    assert row["provisional"] is True and row["source"] == "auto-at-filing" and row["q_weighted"] is None
    judged = DTL.build_score_row("x", "backend-engineer", {"model": "m", "q": {"Q1": 3}})["row"]
    assert judged["provisional"] is False and judged["source"] == "judged"


# -- latest wins + telemetry -----------------------------------------------------------------

def test_a_judged_row_supersedes_the_provisional_one_and_provenance_counts_both():
    rows = [{"slug": "x", "sha": "b0", "ts": "2026-12-12T10:00", "provisional": True, "source": "auto-at-filing"},
            {"slug": "x-v2", "sha": None, "ts": "2026-12-12T11:00", "q_weighted": 3.1},
            {"slug": "y", "sha": "c0", "ts": "2026-12-12T10:00", "provisional": True, "source": "auto-at-handback"}]
    kept = AM.supersede_provisional(rows)
    assert [r["slug"] for r in kept] == ["x-v2", "y"]
    prov = AM.provenance(kept)
    assert prov == {"judged": 1, "provisional": 1, "provisional_by_source": {"auto-at-handback": 1},
                    "judged_ratio": 0.5}
    assert AM.provenance([])["judged_ratio"] is None


def test_a_provisional_row_after_a_judged_one_does_not_hide_it():
    rows = [{"slug": "x", "ts": "2026-12-12T09:00", "q_weighted": 2.0},
            {"slug": "x", "sha": "b1", "ts": "2026-12-12T10:00", "provisional": True, "source": "auto-at-enqueue"}]
    assert len(AM.supersede_provisional(rows)) == 2


# -- the tool (what the SubagentStop hook runs) ----------------------------------------------

def test_score_unscored_from_a_transcript_writes_and_is_a_dry_run_by_default():
    w = Writer()
    kw = dict(transcript="/t.jsonl", agent="tooling-engineer", owner_of=lambda p: "feat/x",
              pointer_agent=lambda b: None, reader=lambda: [], git=lambda *a: (0, "b0\n", ""),
              measurer=_measurer, writer=w)
    plan = G.score_unscored(**kw)
    assert plan["status"] == "planned" and plan["would_auto_score"] == ["x"] and w.calls == []
    done = G.score_unscored(confirm=True, **kw)
    assert done["status"] == "scored" and w.calls[0][1] == "tooling-engineer"
    assert w.calls[0][3]["score"]["source"] == "auto-at-handback" and w.calls[0][3]["score"]["sha"] == "b0"


def test_score_unscored_skips_scored_inline_and_branchless_work():
    base = dict(pointer_agent=lambda b: None, measurer=_measurer, writer=Writer(), git=lambda *a: (1, "", ""))
    assert G.score_unscored(branch="feat/x", reader=lambda: [{"slug": "x"}], **base)["status"] == "already_scored"
    assert G.score_unscored(branch="feat/x", agent="self-branch", reader=lambda: [], **base)["status"] == "inline"
    nb = G.score_unscored(transcript="/t", owner_of=lambda p: None, reader=lambda: [], **base)
    assert nb["status"] == "no_branch" and nb["ok"] is False


def test_slice_measure_reads_tool_uses_wall_time_model_and_the_handback(tmp_path):
    p = tmp_path / "proj" / "sess" / "subagents" / "agent-a1.jsonl"
    p.parent.mkdir(parents=True)
    lines = [
        {"type": "user", "timestamp": "2026-12-12T10:00:00Z", "message": {"content": "go"}},
        {"type": "assistant", "timestamp": "2026-12-12T10:01:00Z", "message": {
            "id": "m1", "model": "claude-opus-5-5", "usage": {"input_tokens": 10, "output_tokens": 5},
            "content": [{"type": "tool_use", "id": "t1", "name": "Bash",
                         "input": {"command": "git push origin feat/x"}}]}},
        {"type": "assistant", "timestamp": "2026-12-12T10:05:30Z", "message": {
            "id": "m2", "model": "claude-opus-5-5", "usage": {"output_tokens": 7},
            "content": [{"type": "tool_use", "id": "t2", "name": "SubagentHandback",
                         "input": {"message": "done\nhow-it-works-now: the row writes itself"}}]}},
    ]
    p.write_text("\n".join(json.dumps(x) for x in lines) + "\n")
    m = ST.slice_measure("feat/x", root=tmp_path)
    assert (m["tokens"], m["tool_uses"], m["wall_s"], m["model"]) == (22, 2, 330.0, "claude-opus-5-5")
    assert m["handback"].startswith("done") and ST.owned_branch(p) == "feat/x"


# -- the SubagentStop hook --------------------------------------------------------------------

def _hook():
    spec = importlib.util.spec_from_file_location("_noc_slice_score_hook", HOOK)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_hook_finds_the_subagent_transcript_and_builds_a_confirming_command(tmp_path):
    h = _hook()
    assert h.transcript_path({"agent_transcript_path": "/a/b.jsonl"}) == Path("/a/b.jsonl")
    derived = h.transcript_path({"transcript_path": "/p/sess.jsonl", "agent_id": "a1"})
    assert derived == Path("/p/sess/subagents/agent-a1.jsonl")
    assert h.transcript_path({}) is None
    cmd = h.command(tmp_path, Path("/a/b.jsonl"), "backend-engineer")
    assert cmd[1].endswith("mcp/noctusai/cli.py") and "--slice-score-auto-confirm" in cmd
    assert cmd[cmd.index("--slice-score-auto-agent") + 1] == "backend-engineer"


def test_hook_skips_a_transcript_that_never_pushed(tmp_path):
    h = _hook()
    quiet = tmp_path / "a.jsonl"
    quiet.write_text('{"type": "assistant"}\n')
    pushed = tmp_path / "b.jsonl"
    pushed.write_text('{"command": "git push origin feat/x"}\n')
    assert not h.pushed_anything(quiet) and h.pushed_anything(pushed) and not h.pushed_anything(tmp_path / "none")


def test_hook_is_wired_on_subagent_stop():
    settings = json.loads((HOOK.parents[2] / ".claude" / "settings.json").read_text())
    cmds = [hk["command"] for e in settings["hooks"].get("SubagentStop", []) for hk in e["hooks"]]
    assert any("claude-slice-score-at-handback.py" in c for c in cmds)


def test_production_default_filing_checks_accept_every_call_site_keyword():
    # 2026-12-12: the production default was a lambda `(sl, b, h, sc=None)` while `_filing_items` passes `auto=`,
    # so EVERY `release_steward action=request` raised TypeError. Bind the real default (root=None) to the exact
    # call shape `_filing_items` uses - no call, no I/O.
    import inspect
    default = RS.StewardStore()._filing_checks
    assert default is not None
    inspect.signature(default).bind("slug", "feat/slug", "a" * 40, None, auto=True)
