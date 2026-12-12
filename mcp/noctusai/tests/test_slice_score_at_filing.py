"""Slice-score gate shifted LEFT (2026-12-11): the requester hears `slice_scored` at FILING time
(`release_steward request|deliverable`, contract item 6), with the exact dispatch_log_completion call,
and the steward's enqueue uses the SAME resolver - which survives a `-vN` re-push and a request slug
that differs from the branch slug."""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_task_branch import FakeGit, FakePointerOps, _anc_pairs  # noqa: E402
from tools.noctus.dev import gate_alignment as GA  # noqa: E402
from tools.noctus.dev import release_steward as RS  # noqa: E402
from tools.noctus.dev import slice_score_gate as G  # noqa: E402
from tools.noctus.dev import task_branch as T  # noqa: E402

ENG = {"agent": "backend-engineer", "status": "on_going", "commit": "p"}
SID = "33333333-cccc"


def _agent(table):
    return lambda b: (table.get(b) or {}).get("agent")


# -- the resolver ---------------------------------------------------------------------------

def test_v2_repush_keeps_the_original_score():
    miss = G.unscored(["agents-opus-only-v2"], pointer_agent=_agent({"feat/agents-opus-only": ENG}),
                      branch_prefix="feat/", reader=lambda: [{"slug": "agents-opus-only"}],
                      branch="feat/agents-opus-only-v2")
    assert miss == []


def test_v2_row_matches_a_v3_repush_and_a_branch_only_row():
    rows = [{"slug": "other", "branch": "feat/suporte-tickets-v1-v2"}]
    assert G.unscored(["suporte-tickets-v1-v3"], pointer_agent=_agent({}), branch_prefix="feat/",
                      reader=lambda: rows) == []


def test_request_slug_alias_matches_a_differently_named_branch():
    miss = G.unscored(["tickets-rework"], pointer_agent=_agent({}), branch_prefix="feat/",
                      reader=lambda: [{"slug": "suporte-tickets"}], branch="feat/tickets-rework",
                      aliases=["suporte-tickets"])
    assert miss == []


def test_head_sha_row_matches():
    assert G.unscored(["y"], pointer_agent=_agent({}), branch_prefix="feat/",
                      reader=lambda: [{"slug": "z", "sha": "abcdef1"}], head="abcdef1234") == []


def test_a_different_slice_is_still_unscored_and_unknown_author_is_not_exempt():
    miss = G.unscored(["foo"], pointer_agent=_agent({}), branch_prefix="feat/", reader=lambda: [{"slug": "bar"}])
    assert miss == [{"slug": "foo", "agent": "unknown"}]


# -- filing time: item 6 -------------------------------------------------------------------

def _ok(branch, head, ref):
    return {"ok": True, "verdict": "deliverable", "head_sha": head, "failing": [],
            "items": [{"n": 5, "name": "scoped_green", "ok": True, "detail": "x"}]}


def _failing_writer(*_a, **_kw):
    return {"ok": False, "error": "ledger store down"}


def _measurer(branch, head, *, source, base="origin/dev", git=None):
    return {"model": "m", "q": dict(G.NEUTRAL_Q), "branch": branch, "sha": head, "provisional": True,
            "source": source, "evidence": {"transcript": "unmeasured: test"}}


def _store(tmp_path, *, rows, writer=None, agent=None):
    def checks(slug, branch, head, score=None, auto=False):
        return [G.filing_item(slug, branch, head, pointer_agent=_agent(agent or {f"feat/{slug}": ENG}),
                              reader=lambda: rows, score=score, writer=writer, auto=auto, measurer=_measurer)]
    return RS.StewardStore(tmp_path, resolve_head=lambda b: "b0" * 20, deliverable_check=_ok,
                           filing_checks=checks)


def test_filing_time_refusal_only_when_the_automatic_row_cannot_be_written(tmp_path, monkeypatch):
    monkeypatch.setenv("NOCTUS_GUARD_EVENT_LOG", str(tmp_path / "events.ndjson"))
    r = _store(tmp_path, rows=[], writer=_failing_writer).request(SID, "x", branch="feat/x")
    assert r["status"] == "needs_resync" and r["failing"] == ["slice_scored"]
    assert "dispatch_log_completion(slug='x', agent='backend-engineer'" in r["log_completion_calls"][0]
    assert "item 6 slice_scored" in r["error"] and "score=" in r["score_hint"]
    # telemetry: the catch is recorded as a FILING-stage refusal (the late-refusal rate's numerator stays 0)
    ev = [json.loads(ln) for ln in (tmp_path / "events.ndjson").read_text().splitlines()]
    assert any(e.get("stage") == "filing" and "slice_scored" in str(e.get("class")) for e in ev)


def test_deliverable_is_read_only_and_reports_the_automatic_row_to_come(tmp_path):
    calls: list = []
    r = _store(tmp_path, rows=[], writer=lambda *a, **kw: calls.append(a) or {"ok": True}).check_deliverable(
        "x", "feat/x")
    item = r["deliverable"]["items"][-1]
    assert r["status"] == "deliverable" and item["n"] == 6 and item["ok"] and item["would_auto_score"] == ["x"]
    assert calls == []  # read-only: nothing written


def test_score_on_request_writes_the_row_and_files(tmp_path):
    calls: list = []

    def writer(slug, agent, duration, **kw):
        calls.append((slug, agent, duration, kw))
        return {"ok": True}
    r = _store(tmp_path, rows=[], writer=writer).request(
        SID, "x", branch="feat/x", score={"model": "m", "q": {"Q1": 3}, "duration_minutes": 9})
    assert r["status"] == "queued_for_steward", r
    assert calls[0][0] == "x" and calls[0][2] == 9 and calls[0][3]["score"] == {"model": "m", "q": {"Q1": 3}}


def test_v2_request_passes_at_filing(tmp_path):
    r = _store(tmp_path, rows=[{"slug": "x", "branch": "feat/x"}], agent={"feat/x": ENG}).request(
        SID, "x-v2", branch="feat/x-v2")
    assert r["status"] == "queued_for_steward", r


def test_score_param_crosses_the_fresh_subprocess_hop():
    from tools.noctus.dev import toolkit_freshness as TF
    assert "score" in TF._MAPPED_PARAMS["release_steward"]
    argv = TF._tool_cli_argv("release_steward", {"action": "request", "slug": "x", "score": {"model": "m"}})
    assert '--steward-score={"model": "m"}' in argv


# -- enqueue time: the SAME resolver --------------------------------------------------------

def _enqueue(rows, *, slug="x-v2", writer=None):
    fake = FakeGit(refs={"origin/dev": "d0", f"feat/{slug}": "b0"}, anc=_anc_pairs([]),
                   logs={"d0..b0": "c1 x", "b0..d0": ""}, head_sha="b0")
    # a refusing andon AFTER the gate: reaching it proves the slice gate passed
    return T.task_branch(action="enqueue", slug=slug, confirm=True, run=fake,
                         pointer_ops=FakePointerOps(latest={"feat/x": ENG}), slice_scores_reader=lambda: rows,
                         score_writer=writer, slice_measurer=_measurer,
                         recurrence_fn=lambda keys, *, window_days=14: [
                             {"class": "k", "n_14d": 4, "sessions": 2, "open_fix": None}],
                         andon_today=dt.date(2026, 12, 11))


def test_steward_enqueue_uses_the_same_resolver_for_a_v2_repush():
    assert T._slice_unscored_refusal is G.refusal and T._record_score_now is G.record_score_now
    assert _enqueue([{"slug": "x", "branch": "feat/x"}])["refused"] == "refusal_recurrence"


def test_steward_enqueue_refuses_only_when_the_automatic_row_cannot_be_written(tmp_path, monkeypatch):
    monkeypatch.setenv("NOCTUS_GUARD_EVENT_LOG", str(tmp_path / "events.ndjson"))
    res = _enqueue([], writer=_failing_writer)
    assert res["refused"] == "slice_unscored" and "ledger store down" in res["score_error"]
    ev = [json.loads(ln) for ln in (tmp_path / "events.ndjson").read_text().splitlines()]
    late = [e for e in ev if e.get("stage") == "enqueue"]
    assert late and "slice_scored" in str(late[0].get("class"))
    split = GA.stage_split(ev)
    assert split["enqueue"] == 1 and split["late_rate"] == 1.0


def test_stage_split_is_none_when_nothing_measured():
    assert GA.stage_split([])["late_rate"] is None


# -- co-change at start: the guard-probe registry is claimed with a migration slice --------

def test_migration_paths_claim_the_guard_probe_registry():
    co = T.co_change_paths(["products/social-wiring/backend/migrations/"], None)
    assert [c["path"] for c in co] == ["mcp/noctusai/tools/noctus/dev/verify_db_guards.py"]
    assert "check_migration_guard_has_probe" in co[0]["why"]


def test_brief_mention_claims_it_and_an_already_claimed_path_is_not_repeated():
    assert T.co_change_paths([], "add a migration with a UNIQUE guard")[0]["because"] == "brief"
    assert T.co_change_paths(["products/x/backend/migrations/1.sql",
                              "mcp/noctusai/tools/noctus/dev/verify_db_guards.py"], None) == []
    assert T.co_change_paths(["KNOWLEDGE-BASE/CONTEXT/PATTERNS/backend/migration-chain-replay.md"], "docs") == []


def test_start_with_a_migration_path_claims_and_reports_the_co_change():
    fake = FakeGit(refs={"origin/dev": "d0"}, anc=_anc_pairs([]))
    ops = FakePointerOps()
    res = T.task_branch(action="start", slug="x", confirm=True, run=fake, pointer_ops=ops,
                        paths=["products/social-wiring/backend/migrations/"], wire_env=False)
    assert res["status"] == "started"
    assert res["co_change"][0]["path"] == "mcp/noctusai/tools/noctus/dev/verify_db_guards.py"
    (a,) = ops.appends
    assert "mcp/noctusai/tools/noctus/dev/verify_db_guards.py" in a["paths"]
