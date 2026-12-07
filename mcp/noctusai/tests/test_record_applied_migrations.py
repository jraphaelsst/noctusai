"""Regression: relative worktree from task_branch must resolve against the primary root, not cwd."""
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev.record_applied_migrations import record_applied_migrations  # noqa: E402


def _fake_tb(primary: Path, calls: list):
    def tb(action, slug, **kw):
        calls.append(action)
        if action == "cleanup":
            return {"status": "cleaned"}
        if action == "start":
            be = primary / ".claude" / "worktrees" / slug / "products" / "x" / "backend"
            if not be.exists() and slug.endswith("-9"):
                be.mkdir(parents=True)
            return {"status": "started", "worktree": f".claude/worktrees/{slug}"}
        raise AssertionError(f"unexpected task_branch action {action}")
    return tb


def _filed(box: list | None = None, res: dict | None = None):
    """Stands in for the steward's request: the real one writes the machine's delivery inbox."""
    def file_request(**kw):
        if box is not None:
            box.append(kw)
        return res or {"ok": True, "status": "queued_for_steward"}
    return file_request


def test_relative_worktree_resolved_against_primary_not_cwd(tmp_path, monkeypatch):
    primary = tmp_path / "primary"
    be = primary / ".claude/worktrees/applied-record-x-1/products/x/backend"
    be.mkdir(parents=True)
    (be / "migrations-applied.json").write_text("{\"applied\": {}}")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    calls: list = []
    tb = _fake_tb(primary, calls)
    tb_wrapped = lambda **kw: tb(**kw)  # noqa: E731
    res = record_applied_migrations(
        "x", {"001_a.sql": "ab" * 32}, task_branch_fn=tb_wrapped,
        git_fn=lambda wt, *a: (0, "abc", ""), primary_root=str(primary), slug_suffix="1",
        file_request=_filed())
    assert res["status"] == "queued", res
    assert str(primary) in res["path"]
    assert "001_a.sql" in json.loads(Path(res["path"]).read_text())["applied"]


def test_failure_cleans_up_branch(tmp_path):
    primary = tmp_path / "primary"
    calls: list = []
    tb = _fake_tb(primary, calls)
    res = record_applied_migrations(
        "x", {"001_a.sql": "ab" * 32}, task_branch_fn=lambda **kw: tb(**kw),
        git_fn=lambda wt, *a: (1, "", "boom"), primary_root=str(primary), slug_suffix="2",
        file_request=_filed())
    assert res["status"] == "error"
    assert "cleanup" in calls


# -- the record lands through the CI merge queue (2026-12-07), never a local integrate ------
def _run(tmp_path, *, vcs=None, res=None, suffix="9"):
    primary, calls, gits, filed = tmp_path / "primary", [], [], []

    def default_vcs(wt, *a):
        gits.append(a)
        return 0, "abc", ""

    out = record_applied_migrations(
        "x", {"073_c.sql": "ab" * 32}, task_branch_fn=lambda **kw: _fake_tb(primary, calls)(**kw),
        git_fn=vcs or default_vcs, primary_root=str(primary), slug_suffix=suffix, file_request=_filed(filed, res))
    return out, calls, gits, filed


def test_the_record_is_pushed_and_filed_with_the_steward_not_integrated_locally(tmp_path):
    out, calls, gits, filed = _run(tmp_path)
    assert out["status"] == "queued", out
    assert calls == ["start"]  # no integrate: that ran the product's whole suite on this machine
    assert gits[-1] == ("push", "-q", "-u", "origin", "feat/applied-record-x-9")
    assert filed == [{"slug": "applied-record-x-9", "branch": "feat/applied-record-x-9", "products": ["x"],
                      "notes": filed[0]["notes"]}]
    assert out["error"] is None


def test_a_failed_push_is_reported_and_keeps_the_branch(tmp_path):
    out, calls, _g, filed = _run(
        tmp_path, vcs=lambda wt, *a: (1, "", "rejected") if a[0] == "push" else (0, "abc", ""))
    assert out["status"] == "error" and "rejected" in out["error"] and "feat/applied-record-x-9 kept" in out["error"]
    assert filed == [] and "cleanup" not in calls


def test_a_refused_filing_is_reported_and_keeps_the_pushed_branch(tmp_path):
    out, calls, _g, _f = _run(tmp_path, res={"ok": False, "error": "no gh"})
    assert out["status"] == "error" and "no gh" in out["error"] and "kept" in out["error"]
    assert "cleanup" not in calls


def test_a_filing_that_raises_keeps_the_pushed_branch(tmp_path):
    primary, calls = tmp_path / "primary", []

    def boom(**kw):
        raise OSError("inbox unwritable")
    out = record_applied_migrations(
        "x", {"073_c.sql": "ab" * 32}, task_branch_fn=lambda **kw: _fake_tb(primary, calls)(**kw),
        git_fn=lambda wt, *a: (0, "abc", ""), primary_root=str(primary), slug_suffix="9", file_request=boom)
    assert out["status"] == "error" and "inbox unwritable" in out["error"] and "kept" in out["error"]
    assert "cleanup" not in calls


def test_recording_rewrites_applied_md_heading_in_the_same_commit(tmp_path):
    primary = tmp_path / "primary"
    be = primary / ".claude/worktrees/applied-record-x-3/products/x/backend"
    (be / "migrations").mkdir(parents=True)
    (be / "migrations-applied.json").write_text("{\"applied\": {}}")
    md = be / "migrations" / "APPLIED.md"
    md.write_text("## 367 — pub — NOT APPLIED\n\nbody\n")
    staged: list = []

    def vcs(wt, *a):
        staged.append(a)
        return 0, "abc", ""

    res = record_applied_migrations(
        "x", {"367_pub.sql": "ab" * 32}, task_branch_fn=lambda **kw: _fake_tb(primary, [])(**kw),
        git_fn=vcs, primary_root=str(primary), slug_suffix="3", file_request=_filed())
    assert res["status"] == "queued", res
    assert res["applied_md_synced"] == [367]
    assert "## 367 — pub — APPLIED (recorded in migrations-applied.json)" in md.read_text()
    assert any(a[:2] == ("add", "--") and any(p.endswith("APPLIED.md") for p in a) for a in staged)
