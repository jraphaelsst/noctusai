"""The owner's product switch is absolute: OFF means zero work (owner, 2026-12-08).

The rule was written in September and kept leaking because each surface judged itself. These tests check RESULTS: a
write is refused, a commit is refused, a session is never handed asleep work, and the jobs GitHub really started name
no asleep product.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import absorption_sources as a  # noqa: E402
from tools.noctus.dev import process_cost as pc  # noqa: E402
from tools.noctus.dev import product_scope as ps  # noqa: E402
from tools.noctus.dev.compliance import check_asleep_product_frozen  # noqa: E402

REPO = Path(__file__).resolve().parents[3]


def _git(root, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.hooksPath=/dev/null", *args],
                   cwd=root, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    for rel in ("scripts/hooks/claude-guard-absorption-source.py", "scripts/hooks/claude-inject-open-findings.py",
                "scripts/hooks/_guard_failclosed.py", "mcp/noctusai/tools/noctus/dev/absorption_sources.py",
                "mcp/noctusai/tools/noctus/dev/primary_write_guard.py"):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO / rel, root / rel)
    for slug in ("awake", "sleepy"):
        (root / "products" / slug).mkdir(parents=True)
        (root / "products" / slug / "a.py").write_text("x = 1\n")
    (root / "deploy/fleet").mkdir(parents=True)
    (root / "deploy/fleet/active-scope.txt").write_text("# c\nawake\n")
    ph = root / "project-history"
    ph.mkdir()
    (ph / "absorptions.ndjson").write_text("\n")
    rows = [{"key": f"{s}{i}", "id": f"{s}{i}", "scope": s, "status": "open", "severity": "high", "target": "t"}
            for s, n in (("sleepy", 9), ("awake", 2)) for i in range(n)]
    (ph / "f.ndjson").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (ph / "findings-ledgers.json").write_text(json.dumps({"ledgers": {"led": {"path": "project-history/f.ndjson", "summary": "S"}}}))
    _git(root, "init", "-q", "-b", "feat/x")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "i")
    _git(root, "update-ref", "refs/remotes/origin/dev", "HEAD")
    return root


def _hook(root, name, payload):
    p = subprocess.run([sys.executable, str(root / "scripts/hooks" / name)], input=json.dumps(payload), cwd=root,
                       capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout)["hookSpecificOutput"] if p.stdout.strip() else None


def _edit(root, rel):
    return _hook(root, "claude-guard-absorption-source.py",
                 {"tool_name": "Edit", "tool_input": {"file_path": str(root / rel)}, "cwd": str(root), "session_id": "s"})


# ── no edits ──
def test_editing_an_asleep_product_is_refused_and_says_the_owner_wakes_it(repo):
    out = _edit(repo, "products/sleepy/a.py")
    assert out["permissionDecision"] == "deny"
    assert "ASLEEP" in out["permissionDecisionReason"] and "owner" in out["permissionDecisionReason"]


def test_awake_products_and_brand_new_ones_are_editable(repo):
    assert _edit(repo, "products/awake/a.py") is None
    assert _edit(repo, "products/brand-new/a.py") is None  # not on dev yet: being scaffolded, not asleep


@pytest.mark.parametrize("branch", ["feat/absorb-sleepy-a5", "feat/absorb-other-a1", "feat/owner-sleepy-fix"])
def test_an_absorption_or_owner_ordered_branch_may_edit_it(repo, branch):
    _git(repo, "checkout", "-q", "-b", branch)
    assert _edit(repo, "products/sleepy/a.py") is None


def test_an_agent_cannot_wake_a_product_by_editing_the_list_locally(repo):
    (repo / "deploy/fleet/active-scope.txt").write_text("awake\nsleepy\n")
    assert _edit(repo, "products/sleepy/a.py")["permissionDecision"] == "deny"


def test_a_missing_list_freezes_nothing(repo):
    _git(repo, "rm", "-q", "deploy/fleet/active-scope.txt")
    _git(repo, "commit", "-q", "-m", "x")
    _git(repo, "update-ref", "refs/remotes/origin/dev", "HEAD")
    assert a.load_asleep(repo) == set()


class TestAsleepProductFrozen:
    def test_the_commit_is_refused_too_and_deletions_pass(self, repo):
        def k(st, p, br="feat/x"):
            return check_asleep_product_frozen(repo_root=repo, staged=[(st, p)], branch=br, record=False)
        assert k("M", "products/sleepy/a.py")[0]["severity"] == "high"
        assert k("A", "products/sleepy/new.py")
        assert k("D", "products/sleepy/a.py") == []
        assert k("M", "products/awake/a.py") == []
        assert k("M", "products/sleepy/a.py", "feat/owner-sleepy-fix") == []


def test_the_pre_commit_flag_runs_the_asleep_check():
    cli = (REPO / "mcp/noctusai/cli.py").read_text(encoding="utf-8")
    body = cli[cli.index("elif args.check_absorption_source_frozen:"):cli.index("elif args.check_absorption_pilot_is_canon:")]
    assert "check_asleep_product_frozen(" in body
    assert "--check-absorption-source-frozen" in (REPO / "scripts/hooks/pre-commit").read_text(encoding="utf-8")


# ── no attention ──
@pytest.mark.parametrize("event", ["SessionStart", "SubagentStart"])
def test_a_session_is_told_what_is_asleep_and_never_handed_its_findings(repo, event):
    text = _hook(repo, "claude-inject-open-findings.py", {"cwd": str(repo), "hook_event_name": event})["additionalContext"]
    assert "ASLEEP" in text and "sleepy" in text
    assert "sleepy 9" not in text and "[led] 2 open" in text


def test_the_cost_report_counts_no_asleep_findings():
    rows = [{"scope": "sleepy", "status": "open"}, {"scope": "awake", "status": "open"}]
    assert pc.awake_rows(rows, {"sleepy"}) == rows[1:]


# ── no machine time ──
def test_the_jobs_github_really_started_are_judged_by_name():
    jobs = [{"name": "Product Backend Tests (pytest) (sleepy)", "conclusion": "success"},
            {"name": "Product Backend Tests (pytest) (awake)", "conclusion": "success"},
            {"name": "Build (sleepy)", "conclusion": "skipped"}]
    assert ps.asleep_jobs(jobs, {"sleepy"}) == ["Product Backend Tests (pytest) (sleepy)"]


def test_no_workflow_job_works_on_an_asleep_product_without_asking_the_switch():
    asleep = a.load_asleep(REPO)
    bad = []
    for wf in sorted((REPO / ".github/workflows").glob("*.y*ml")):
        for name, job in (yaml.safe_load(wf.read_text(encoding="utf-8")).get("jobs") or {}).items():
            named = {s for s in asleep if re.search(rf"products/{re.escape(s)}(?![\w-])", json.dumps(job.get("steps") or []))}
            if named and "active_products" not in str(job.get("if", "")):
                bad.append(f"{wf.name}:{name}: {sorted(named)}")
    assert not bad, bad
