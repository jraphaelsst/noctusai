"""predeploy_check takes GitHub's verdict for the heavy legs, only for the exact commit and only when the step ran."""
from __future__ import annotations

import contextlib
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import ci_verdict as cv  # noqa: E402
from tools.noctus.dev import predeploy_check as PC  # noqa: E402
from tools.noctus.dev import predeploy_ci_evidence as ev  # noqa: E402
from tools.noctus.dev.hw_admission import Admission  # noqa: E402

H = "a" * 40
HEAVY = {"backend_tests", "frontend_build"}
REPO = Path(__file__).resolve().parents[3]


def _jobs(slug="core", backend="success", build="success", job="success"):
    return [
        {"name": f"Product Backend Tests (pytest) ({slug})", "conclusion": job,
         "steps": [{"name": "Scope gate", "conclusion": "success"}, {"name": "Run tests", "conclusion": backend}]},
        {"name": f"Product Frontend Tests (vitest) ({slug})", "conclusion": job,
         "steps": [{"name": "Build (vite build)", "conclusion": build}]},
    ]


def _client(*runs, **jobs):
    c = cv.FakeGithubClient()
    for r in runs:
        c.runs[str(r["id"])] = r
    c.jobs_by_run.update({k.lstrip("r"): v for k, v in jobs.items()})
    return c


def _green(rid=1, at="2026-12-07T10:00:00Z", **kw):
    return cv.make_run(rid, kw.pop("head", H), conclusion=kw.pop("conclusion", "success"), created_at=at, **kw)


def _ask(client, product="core", head=H):
    return ev.evidence(product, head, client)


def test_a_green_run_on_the_same_sha_satisfies_both_heavy_legs():
    res = _ask(_client(_green(), r1=_jobs()))
    assert set(res["satisfied"]) == HEAVY
    assert res["satisfied"]["backend_tests"]["url"].endswith("/runs/1")


def test_a_job_that_passed_because_its_scope_gate_skipped_the_tests_is_not_evidence():
    res = _ask(_client(_green(), r1=_jobs(backend="skipped", build="skipped")))
    assert res["satisfied"] == {} and set(res["missing"]) == HEAVY


def test_each_leg_is_judged_by_its_own_step():
    assert set(_ask(_client(_green(), r1=_jobs(build="skipped")))["satisfied"]) == {"backend_tests"}


def test_an_older_full_run_fills_what_a_newer_scoped_run_skipped():
    c = _client(_green(2, "2026-12-07T12:00:00Z"), _green(1), r2=_jobs(backend="skipped", build="skipped"), r1=_jobs())
    assert set(_ask(c)["satisfied"]) == HEAVY


@pytest.mark.parametrize("bad", ["failure", "timed_out", "startup_failure", "action_required"])
def test_a_newer_red_run_on_the_same_sha_stops_the_search(bad):
    c = _client(_green(2, "2026-12-07T12:00:00Z", conclusion=bad), _green(1), r1=_jobs())
    assert _ask(c)["satisfied"] == {}


def test_a_cancelled_or_running_run_carries_no_verdict():
    c = _client(_green(3, "2026-12-07T13:00:00Z", status="in_progress", conclusion=None),
                _green(2, "2026-12-07T12:00:00Z", conclusion="cancelled"), _green(1), r1=_jobs())
    assert set(_ask(c)["satisfied"]) == HEAVY
    assert _ask(_client(_green(status="in_progress", conclusion=None), r1=_jobs()))["satisfied"] == {}


@pytest.mark.parametrize("run", [_green(head="b" * 40), _green(path=".github/workflows/other.yml"),
                                 _green(repo="someone/fork")])
def test_another_commit_workflow_or_repo_is_not_evidence(run):
    assert _ask(_client(run, r1=_jobs()))["satisfied"] == {}


def test_another_products_job_is_not_evidence():
    assert _ask(_client(_green(), r1=_jobs("social-wiring")))["satisfied"] == {}


def test_a_failed_job_is_not_evidence_even_if_the_step_passed():
    assert _ask(_client(_green(), r1=_jobs(job="failure")))["satisfied"] == {}


def test_github_unreachable_means_no_evidence_and_says_why():
    c = _client(_green(), r1=_jobs())
    c.fail = "gh is down"
    res = _ask(c)
    assert res["satisfied"] == {} and "gh is down" in res["missing"]["backend_tests"]


def test_no_full_sha_means_no_evidence():
    assert _ask(_client(_green(), r1=_jobs()), head=None)["satisfied"] == {}


def test_an_uncommitted_change_means_the_tree_is_not_what_github_tested(tmp_path):
    def git(*a):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=tmp_path, check=True,
                       capture_output=True)
    git("init", "-q")
    (tmp_path / "x.py").write_text("1")
    git("add", ".")
    git("commit", "-qm", "x")
    assert ev.tree_is_clean(tmp_path) is True
    (tmp_path / "project-history").mkdir()
    (tmp_path / "project-history" / "l.ndjson").write_text("{}")
    assert ev.tree_is_clean(tmp_path) is True  # ledger rows are not code
    (tmp_path / "x.py").write_text("2")
    assert ev.tree_is_clean(tmp_path) is False
    assert ev.tree_is_clean(tmp_path / "nowhere") is False  # unmeasurable is not clean
    assert ev.for_tree(tmp_path, "core", H, client=_client(_green(), r1=_jobs()))["satisfied"] == {}


def test_test_yml_still_has_the_jobs_and_steps_the_evidence_reads():
    jobs = yaml.safe_load((REPO / ".github/workflows/test.yml").read_text())["jobs"]
    for job_name, step in ev.LEGS.values():
        job = next(j for j in jobs.values() if j.get("name") == job_name)
        hit = next(s for s in job["steps"] if s.get("name") == step)
        assert hit["if"] == "steps.gate.outputs.run == 'true'" and not hit.get("continue-on-error")


# -- predeploy_check wiring ---------------------------------------------------------------
def _predeploy(satisfied, **kw):
    ran, admitted = [], []

    @contextlib.contextmanager
    def admit(job):
        admitted.append(job)
        yield Admission(job, True, "admitted")

    ans = {"satisfied": {c: {"url": f"u/{c}"} for c in satisfied}, "missing": {}, "sha": H}
    r = PC.predeploy_check("core", run_check=lambda c, p, root: ran.append(c) or (True, "ok"), repo_root="/tmp",
                           admit=admit, tree_probe=lambda root: {"head": H, "behind_origin_dev": 0},
                           ci_evidence=lambda root, product, head: ans, **kw)
    return r, ran, admitted


def test_satisfied_legs_do_not_run_and_take_no_heavy_slot():
    r, ran, admitted = _predeploy(HEAVY)
    assert r["status"] == "ready" and admitted == []
    assert set(ran) == set(PC.DEFAULT_CHECKS) - HEAVY  # every production check still ran
    got = {c["check"]: c for c in r["checks"]}
    assert set(got) == set(PC.DEFAULT_CHECKS)
    assert got["backend_tests"]["source"] == "github_ci" and got["backend_tests"]["url"] == "u/backend_tests"
    assert "source" not in got["schema_drift"]


def test_a_leg_without_evidence_runs_here_in_the_heavy_slot():
    _r, ran, admitted = _predeploy({"backend_tests"})
    assert "frontend_build" in ran and "backend_tests" not in ran and admitted == ["predeploy:core"]


def test_auto_fix_edits_the_tree_so_it_never_uses_ci_evidence():
    _r, ran, admitted = _predeploy(HEAVY, auto_fix=True)
    assert set(ran) == set(PC.DEFAULT_CHECKS) and admitted


def test_evidence_cannot_stand_in_for_a_production_check():
    _r, ran, _a = _predeploy(HEAVY | {"schema_drift"})
    assert "schema_drift" in ran
