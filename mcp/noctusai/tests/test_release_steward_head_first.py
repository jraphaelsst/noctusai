"""release_steward reconcile judges the request's HEAD first, never a stale local ref.

2026-12-05 (4 false `landed` in 12 h): a stale LOCAL `feat/x` ref sitting at the dev tip (the unused
worktree `task_branch start` made beside an isolated agent's own) was resolved before the request's
`head_sha`, so `git cherry` printed nothing and an unlanded delivery was acked `landed`.
Real git repos, no patching of the code under test.
"""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
TOOL = REPO / "mcp/noctusai/tools/noctus/dev/release_steward.py"
_spec = importlib.util.spec_from_file_location("release_steward_head_first_under_test", TOOL)
rs = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = rs
_spec.loader.exec_module(rs)

PEER, STEWARD = "22222222-bbbb", "11111111-aaaa"


class Clock:
    t = 1_800_000_000.0

    def __call__(self) -> float:
        return self.t


def _repo(tmp_path):
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

    def g(*a):
        return subprocess.run(["git", "-C", str(tmp_path), *a], check=True, capture_output=True,
                              text=True, env=env).stdout.strip()
    g("init", "-q", "-b", "dev")
    (tmp_path / "f").write_text("1"); g("add", "f"); g("commit", "-qm", "base")
    g("update-ref", "refs/remotes/origin/dev", "HEAD")
    g("branch", "feat/x")                        # the stale local ref: parked at the dev tip
    g("checkout", "-q", "--detach")
    (tmp_path / "g").write_text("2"); g("add", "g"); g("commit", "-qm", "the delivery")
    head = g("rev-parse", "HEAD")                # the real work lives only in head_sha / origin
    g("checkout", "-q", "dev")
    return g, head


def test_stale_local_ref_at_dev_tip_is_not_landed(tmp_path):
    _g, head = _repo(tmp_path)
    res = rs.git_landed_check(cwd=tmp_path)("feat/x", head)
    assert res["state"] == "pending"
    assert res["stale_local_ref"]["local"] != head


def test_stale_local_ref_loses_to_origin_branch_when_no_head_given(tmp_path):
    g, head = _repo(tmp_path)
    g("update-ref", "refs/remotes/origin/feat/x", head)
    res = rs.git_landed_check(cwd=tmp_path)("feat/x", None)
    assert res["state"] == "pending" and res["stale_local_ref"]["local"] != head


def test_unresolvable_head_never_falls_back_to_another_ref(tmp_path):
    _repo(tmp_path)
    res = rs.git_landed_check(cwd=tmp_path)("feat/x", "f" * 40)
    assert res["state"] == "unresolvable" and "head_sha" in res["reason"]


def test_landed_head_is_still_landed_despite_a_stale_local_ref(tmp_path):
    g, head = _repo(tmp_path)
    g("update-ref", "refs/remotes/origin/dev", head)
    res = rs.git_landed_check(cwd=tmp_path)("feat/x", head)
    assert res["state"] == "landed" and res["dev_sha"] == head


def test_auto_reconcile_does_not_close_a_request_whose_head_is_not_in_dev(tmp_path):
    (tmp_path / "r").mkdir()
    _g, head = _repo(tmp_path / "r")
    s = rs.StewardStore(tmp_path / "st", resolve_head=lambda b: None,
                        landed_check=rs.git_landed_check(cwd=tmp_path / "r"))
    s.request(PEER, "x", head_sha=head)
    assert s.auto_reconcile() == []
    assert s.requests()["x"]["status"] == "queued_for_steward"


def test_rerequest_reopens_a_request_auto_reconcile_closed_at_the_same_head(tmp_path):
    s = rs.StewardStore(tmp_path, clock=Clock(), resolve_head=lambda b: None, default_ttl_s=7200,
                        landed_check=lambda b, h: {"state": "landed", "dev_sha": "d" * 40})
    s.request(PEER, "x", head_sha="a" * 40)
    assert len(s.auto_reconcile()) == 1 and s.requests()["x"]["status"] == "landed"
    s.landed_check = lambda b, h: {"state": "pending"}           # the judgement was wrong
    out = s.request(PEER, "x", head_sha="a" * 40)
    assert out["status"] == "queued_for_steward" and "unchanged" not in out
    assert s.requests()["x"]["status"] == "queued_for_steward"


def test_rerequest_of_a_steward_acked_landed_stays_unchanged(tmp_path):
    s = rs.StewardStore(tmp_path, clock=Clock(), resolve_head=lambda b: None, default_ttl_s=7200)
    s.request(PEER, "x", head_sha="a" * 40)
    s.claim(STEWARD, name="lead", reason="t")
    s.ack(STEWARD, "x", "landed", dev_sha="d" * 40)
    assert s.request(PEER, "x", head_sha="a" * 40).get("unchanged") is True
