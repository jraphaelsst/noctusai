"""predeploy_ci_evidence: GitHub's verdict as the evidence for predeploy_check's two HEAVY legs.

WHY (owner, 2026-12-07): a release re-ran on the 8 GB laptop the very suites GitHub had just passed on the same commit.
`backend_tests` and `frontend_build` are therefore satisfied by a green test.yml run, under strict terms:

- the run judged EXACTLY this commit (full sha), this repo, this workflow, and the whole run is green;
- the product's own job is green AND the step that does the work SUCCEEDED. A scoped run's product job reports success
  with every step after its scope gate skipped, so a green job alone proves nothing;
- the local tree carries no uncommitted code (else GitHub tested something else).

Anything else (no run, red, unreadable GitHub) is "no evidence": predeploy_check then runs the leg here, as before.
No production check can be satisfied from here: LEGS is the closed list.

KB: PATTERNS/devops/predeploy-leg-verify-or-block.md (evidence from GitHub).
"""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

from . import ci_verdict as _cv

#: leg -> (test.yml job name, the step whose success IS the evidence). Pinned to test.yml by test_predeploy_ci_evidence.
LEGS: dict[str, tuple[str, str]] = {
    "backend_tests": ("Product Backend Tests (pytest)", "Run tests"),
    "frontend_build": ("Product Frontend Tests (vitest)", "Build (vite build)"),
}
#: Green runs on one sha whose jobs are read before giving up (a sha has a branch/queue run, a push run and a full run).
MAX_RUNS_READ = 5
_NOT_CODE = ("project-history/", "predeploy-reports/")


def _none(sha: str | None, why: str) -> dict[str, Any]:
    return {"sha": sha, "satisfied": {}, "missing": {leg: why for leg in LEGS}}


def _step_ran_green(jobs: list[dict[str, Any]], job_name: str, step_name: str) -> bool:
    return any(j.get("name") == job_name and j.get("conclusion") == "success"
               and any(s.get("name") == step_name and s.get("conclusion") == "success" for s in j.get("steps") or [])
               for j in jobs)


def evidence(product: str, head: str | None, client: _cv.GithubClient) -> dict[str, Any]:
    """`{sha, satisfied: {leg: {run_id, url}}, missing: {leg: why}}`. Never raises: unreadable is no evidence."""
    if not head or len(head) != 40:
        return _none(head, "the measured tree has no full commit sha")
    satisfied: dict[str, dict[str, Any]] = {}
    why = f"no green test.yml run on {head[:9]} where this product's step really ran"
    try:
        runs = sorted(client.runs_for_head(head), key=lambda r: str(r.get("created_at") or ""), reverse=True)
        read = 0
        for run in runs:
            if run.get("status") != "completed" or run.get("conclusion") in (None, "cancelled", "skipped", "neutral"):
                continue  # no verdict
            state, detail = _cv.judge(f"gh-run:{run['id']}", head, client)
            if state == _cv.INVALID:
                continue
            if state != _cv.GREEN:
                why = f"the newest verdict on this commit is not green: {detail}"
                break
            if read >= MAX_RUNS_READ:
                break
            read += 1
            jobs = client.jobs(str(run["id"]))
            for leg, (job, step) in LEGS.items():
                if leg not in satisfied and _step_ran_green(jobs, f"{job} ({product})", step):
                    satisfied[leg] = {"run_id": str(run["id"]), "url": run.get("html_url")}
            if len(satisfied) == len(LEGS):
                break
    except Exception as exc:  # noqa: BLE001 - unmeasurable is never evidence; the leg runs locally and the reason is shown
        return _none(head, f"GitHub could not be read ({type(exc).__name__}: {str(exc)[:200]})")
    return {"sha": head, "satisfied": satisfied, "missing": {leg: why for leg in LEGS if leg not in satisfied}}


def tree_is_clean(root: Path) -> bool:
    """No uncommitted or untracked file outside the ledgers. Unmeasurable is NOT clean."""
    try:
        p = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=str(root),
                           capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return p.returncode == 0 and all(
        ln[3:].strip('"').startswith(_NOT_CODE) for ln in p.stdout.splitlines() if ln.strip())


def for_tree(root: Path, product: str, head: str | None, client: _cv.GithubClient | None = None) -> dict[str, Any]:
    """predeploy_check's default evidence source: `evidence`, only for a tree that equals its commit."""
    if not tree_is_clean(root):
        return _none(head, "the tree has uncommitted changes, so it is not the code GitHub tested")
    return evidence(product, head, client or _cv.make_client(str(root)))
