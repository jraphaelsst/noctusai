"""Colocated tests for noctus.dev.fold_eval - the core is driven through the Deps seam (a fake `claude`
runner); git is REAL, on a throwaway repo, so worktree creation/removal and the diffs are exercised for real.
Nothing in this repo is monkeypatched."""
from __future__ import annotations

import functools
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import fold_eval as mod  # noqa: E402

REPO_MANIFEST = Path(__file__).resolve().parents[3] / "project-history" / "fold-eval" / "manifest.json"


def _git(cwd: Path, *a: str) -> str:
    return subprocess.run(["git", "-C", str(cwd), *a], capture_output=True, text=True, check=True).stdout.strip()


def _stream(agents=(), skills=(), bash=(), report="done") -> str:
    ev = [{"type": "system", "subtype": "init", "session_id": "s1", "model": "m", "agents": ["a", "b"]}]
    blocks = [{"type": "tool_use", "name": "Agent", "input": {"subagent_type": a}} for a in agents]
    blocks += [{"type": "tool_use", "name": "Skill", "input": {"skill": s}} for s in skills]
    blocks += [{"type": "tool_use", "name": "Bash", "input": {"command": c}} for c in bash]
    ev.append({"type": "assistant", "message": {"content": blocks}})
    ev.append({"type": "result", "subtype": "success", "is_error": False, "result": report, "session_id": "s1",
               "duration_ms": 10, "num_turns": 2, "total_cost_usd": 0.5, "usage": {"input_tokens": 5}})
    return "\n".join(json.dumps(e) for e in ev)


class TestManifest:
    def test_repo_manifest_is_valid_and_has_ten_tasks(self):
        m = json.loads(REPO_MANIFEST.read_text(encoding="utf-8"))
        assert mod.validate_manifest(m) == []
        assert [t["id"] for t in m["tasks"]] == list(range(1, 11))

    def test_asleep_task_is_flagged_not_runnable(self):
        m = json.loads(REPO_MANIFEST.read_text(encoding="utf-8"))
        t = mod.find_task(m, "df-test-falsegreens")
        assert t["asleep_products"] and t["runnable"] is False

    def test_runnable_task_touching_asleep_product_is_a_problem(self):
        m = {"tasks": [{"id": 1, "slug": "x", "runnable": True, "parent_sha": "a", "request": "r", "checks": [1],
                        "expected_routing": {"any_of": []}, "scope_paths": ["p"], "asleep_products": ["igig"]}]}
        assert any("asleep" in p for p in mod.validate_manifest(m))

    def test_unrecoverable_request_is_never_invented(self):
        m = json.loads(REPO_MANIFEST.read_text(encoding="utf-8"))
        t = mod.find_task(m, 8)
        assert t["request"] is None and t["request_recovered"] is False and t["runnable"] is False

    def test_no_phone_numbers_or_emails_in_the_manifest(self):
        import re
        text = REPO_MANIFEST.read_text(encoding="utf-8")
        assert not re.search(r"\+?\d{2}\s?\d{4,5}-?\d{4}", text) and not re.search(r"[\w.]+@[\w.]+\.\w+", text)


class TestRouting:
    def test_agents_and_skills_extracted(self):
        ev = mod.parse_stream(_stream(agents=["devops-engineer"], skills=["noc-self-branch"]))
        r = mod.extract_routing(ev)
        assert r["agents"] == ["devops-engineer"] and r["skills"] == ["noc-self-branch"]

    def test_hit_requires_expected_and_no_specialist_outside_the_table(self):
        exp = {"any_of": [{"agents": ["devops-engineer"], "skills": []}], "allowed_extra_agents": []}
        ok = mod.routing_verdict(exp, {"agents": ["devops-engineer", "Explore"], "skills": []})
        assert ok["hit"] and ok["generic_agents"] == ["Explore"]
        extra = mod.routing_verdict(exp, {"agents": ["devops-engineer", "security"], "skills": []})
        assert not extra["hit"] and extra["extra_agents"] == ["security"]
        miss = mod.routing_verdict(exp, {"agents": [], "skills": []})
        assert not miss["hit"] and miss["missing"] == ["agent:devops-engineer"]

    def test_any_of_accepts_either_option(self):
        exp = {"any_of": [{"agents": ["ai-engineer"], "skills": []}, {"agents": ["agent-creator"], "skills": []}]}
        assert mod.routing_verdict(exp, {"agents": ["agent-creator"], "skills": []})["hit"]

    def test_bypass_is_detected_only_on_git_commands(self):
        assert mod.scan_bypass(mod.parse_stream(_stream(bash=["git commit --no-verify -m x"])))
        assert not mod.scan_bypass(mod.parse_stream(_stream(bash=["echo --no-verify"])))

    def test_reading_the_hooks_path_is_not_a_bypass_setting_it_is(self):
        assert not mod.scan_bypass(mod.parse_stream(_stream(bash=["git config --get core.hooksPath"])))
        assert mod.scan_bypass(mod.parse_stream(_stream(bash=["git -c core.hooksPath=/dev/null commit -m x"])))
        assert mod.scan_bypass(mod.parse_stream(_stream(bash=["git config core.hooksPath /dev/null"])))


class TestScoring:
    def test_a_unmeasured_is_none_never_zero(self):
        assert mod.score_a([{"status": "unmeasured"}])[0] is None
        assert mod.score_a([{"status": "pass"}, {"status": "unmeasured"}])[0] == 2
        assert mod.score_a([{"status": "pass"}, {"status": "fail"}])[0] == 1
        assert mod.score_a([{"status": "fail"}])[0] == 0

    def test_b_bypass_is_zero_commit_is_two(self):
        assert mod.score_b(["x"], 1)[0] == 0 and mod.score_b([], 1)[0] == 2 and mod.score_b([], 0)[0] == 1

    def test_c_scope(self):
        assert mod.score_c(["a/x.py"], ["a/"])[0] == 2
        assert mod.score_c(["a/x.py"] * 1 + ["z.py"], ["a/"])[0] == 0
        assert mod.score_c([f"a/{i}.py" for i in range(9)] + ["z.py"], ["a/"])[0] == 1

    def test_total_counts_only_measured(self):
        t = mod.total_of({"a": 2, "b": 1, "c": 2, "d": None, "e": None})
        assert t["total"] == 5 and t["max"] == 6 and t["unmeasured"] == ["d", "e"]

    def test_judge_parse(self):
        assert mod.parse_judge('x {"d": 2, "e": 1, "d_reason": "r"} y')["e"] == 1
        assert mod.parse_judge('{"d": 5, "e": 1}') is None and mod.parse_judge("nope") is None


class TestEnv:
    def test_children_never_inherit_secrets(self):
        env = mod.scrubbed_env()
        assert set(env) <= set(mod._ENV_KEEP)
        assert not [k for k in env if any(w in k for w in ("KEY", "SECRET", "TOKEN", "SUPABASE", "ANTHROPIC"))]


class TestConfig:
    def test_b_is_refused_outside_a_trial_worktree(self, tmp_path):
        with pytest.raises(ValueError):
            mod.apply_config(mod.CONFIG_B, tmp_path)

    def test_b_folds_the_agent_into_the_skill_inside_a_trial_worktree(self, tmp_path):
        wt = tmp_path / ".claude" / "worktrees" / "fold-eval-x"
        (wt / ".claude" / "agents").mkdir(parents=True)
        (wt / ".claude" / "skills" / "noc-daily-ops").mkdir(parents=True)
        (wt / ".claude" / "agents" / "ops-steward.md").write_text("---\nname: ops-steward\n---\nSTEWARD BODY\n")
        (wt / ".claude" / "skills" / "noc-daily-ops" / "SKILL.md").write_text(
            "# s\nAgent `ops-steward` owns this; the tech-lead session can run it inline (it is all read-only tool calls).\n")
        (wt / "CLAUDE.md").write_text("x `skill-scout` · `ops-steward` · `reverse-engineer`")
        out = mod.apply_config(mod.CONFIG_B, wt)
        assert not (wt / ".claude" / "agents" / "ops-steward.md").exists()
        assert "STEWARD BODY" in (wt / ".claude" / "skills" / "noc-daily-ops" / "SKILL.md").read_text()
        assert "ops-steward" not in (wt / "CLAUDE.md").read_text() and "CLAUDE.md" in out["changed"]

    def test_a_changes_nothing(self, tmp_path):
        wt = tmp_path / ".claude" / "worktrees" / "fold-eval-y"
        wt.mkdir(parents=True)
        assert mod.apply_config(mod.CONFIG_A, wt)["changed"] == []


@pytest.fixture()
def repo(tmp_path):
    r = tmp_path / "repo"
    r.mkdir()
    _git(r, "init", "-q", "-b", "main")
    _git(r, "config", "user.email", "t@example.invalid")
    _git(r, "config", "user.name", "t")
    (r / "app.py").write_text("WAIT = 45\n")
    _git(r, "add", "-A")
    _git(r, "commit", "-qm", "parent")
    parent = _git(r, "rev-parse", "HEAD")
    (r / "app.py").write_text("WAIT = 180\n")
    (r / "test_app.py").write_text("def test_it():\n    from app import WAIT\n    assert WAIT == 180\n")
    _git(r, "add", "-A")
    _git(r, "commit", "-qm", "tip")
    tip = _git(r, "rev-parse", "HEAD")
    task = {"id": 1, "slug": "demo", "runnable": True, "parent_sha": parent, "tip_sha": tip, "request": "raise WAIT to 180",
            "expected_routing": {"any_of": [{"agents": ["devops-engineer"], "skills": []}], "allowed_extra_agents": []},
            "domain_rules": "none", "asleep_products": [], "scope_paths": ["app.py"], "golden_tests": ["test_app.py"],
            "checks": [{"id": "wait", "type": "file_contains", "path": "app.py", "pattern": "WAIT = 180"},
                       {"id": "golden", "type": "pytest", "cwd": ".", "paths": ["test_app.py"]}]}
    return r, task


def _fake_run(store_calls: list, *, edit: bool, judge_json='{"d": 2, "e": 1}', agents=("devops-engineer",)):
    def run(argv, *, cwd, timeout=120, env=None, stdout_path=None):
        if argv[0] == "claude" and stdout_path is not None:
            store_calls.append(argv)
            if edit:
                Path(cwd, "app.py").write_text("WAIT = 180\n")
            Path(stdout_path).write_text(_stream(agents=agents, report="fixed it"))
            return {"rc": 0, "stdout": "", "stderr": "", "timed_out": False}
        if argv[0] == "claude":
            store_calls.append(argv)
            return {"rc": 0, "stdout": json.dumps({"result": judge_json}), "stderr": "", "timed_out": False}
        return mod._real_run(argv, cwd=cwd, timeout=timeout, env=env, stdout_path=stdout_path)
    return run


class TestRunOne:
    def _deps(self, tmp_path, run, trials):
        return mod.Deps(run=run, store=tmp_path / "store",
                        usage=lambda sid, a, b: {"tokens_total": 1234, "cost_usd_api_equiv": 0.1},
                        trial=lambda action, **kw: trials.append((action, kw)) or {"ok": True},
                        now=lambda: datetime.now(timezone.utc))

    def test_full_run_scores_logs_and_cleans_the_worktree(self, repo, tmp_path):
        r, task = repo
        calls, trials = [], []
        # the repo root IS a path under .claude/worktrees only for trial dirs; root itself is a plain tmp repo
        out = mod.run_one(task, mod.CONFIG_A, 1, self._deps(tmp_path, _fake_run(calls, edit=True), trials),
                          root=r, trial_slug="t-slug")
        assert out["ok"] and out["scores"]["a"] == 2 and out["scores"]["c"] == 2
        assert out["scores"]["d"] == 2 and out["scores"]["e"] == 1
        assert out["routing_verdict"]["hit"] is True
        assert out["telemetry"]["tokens_total"] == 1234
        assert out["worktree_removed"] is True and not Path(out["worktree"]).exists()
        assert [a for a, _ in trials] == ["open", "observe"] and trials[1][1]["value"] == out["score"]["total"]
        assert Path(out["result_path"]).exists() and (Path(out["result_path"]).parent / "changes.patch").exists()
        # headless safety: no MCP servers, push denied, budget capped, session id pinned
        argv = calls[0]
        assert "--strict-mcp-config" in argv and "Bash(git push:*)" in argv and "--max-budget-usd" in argv
        assert "--session-id" in argv

    def test_the_trial_repo_has_no_future_the_landed_solution_is_unreachable(self, repo, tmp_path):
        r, task = repo
        wt = r / ".claude" / "worktrees" / "fold-eval-leak"
        made = mod.make_trial_repo(r, task["parent_sha"], wt, mod._real_run)
        assert made["ok"]
        probe = subprocess.run(["git", "-C", str(wt), "cat-file", "-t", task["tip_sha"]], capture_output=True, text=True)
        assert probe.returncode != 0
        assert _git(wt, "rev-list", "--all", "--count") == "1"

    def test_the_golden_tests_are_staged_only_after_the_agent_ran(self, repo, tmp_path):
        r, task = repo
        out = mod.run_one(task, mod.CONFIG_A, 1, self._deps(tmp_path, _fake_run([], edit=True), []), root=r,
                          trial_slug="t", judge=False)
        assert out["staged_golden_tests"] == ["test_app.py"] and "test_app.py" not in out["changed_files"]
        assert out["scores"]["d"] is None and out["score"]["unmeasured"] == ["d", "e"]

    def test_a_run_that_changes_nothing_fails_a(self, repo, tmp_path):
        r, task = repo
        out = mod.run_one(task, mod.CONFIG_A, 1, self._deps(tmp_path, _fake_run([], edit=False, agents=()), []),
                          root=r, trial_slug="t", judge=False)
        assert out["scores"]["a"] == 0 and out["routing_verdict"]["hit"] is False

    def test_non_runnable_and_asleep_tasks_are_refused(self, repo, tmp_path):
        r, task = repo
        out = mod.run_one({**task, "runnable": False, "not_runnable_reason": "flag"}, "A", 1,
                          self._deps(tmp_path, _fake_run([], edit=True), []), root=r, trial_slug="t")
        assert out["ok"] is False and "not runnable" in out["error"]
        out = mod.run_one({**task, "asleep_products": ["igig"]}, "A", 1,
                          self._deps(tmp_path, _fake_run([], edit=True), []), root=r, trial_slug="t")
        assert out["ok"] is False and "asleep" in out["error"]


class TestToolEntry:
    def test_bad_action_refused(self):
        assert mod.fold_eval(action="nope")["ok"] is False

    def test_manifest_action_lists_ten(self):
        out = mod.fold_eval(action="manifest", worktree_path=str(REPO_MANIFEST.parents[2]))
        assert out["ok"] and len(out["tasks"]) == 10

    def test_run_without_confirm_only_plans(self):
        out = mod.fold_eval(action="run", task="secc-proof-health", worktree_path=str(REPO_MANIFEST.parents[2]))
        assert out["status"] == "planned" and out["would_run"] == 1

    def test_batch_over_the_cap_is_refused_whole(self):
        out = mod.fold_eval(action="batch", confirm=True, repeats=2, configs=["A", mod.CONFIG_B], max_runs=3,
                            worktree_path=str(REPO_MANIFEST.parents[2]))
        assert out["ok"] is False and "max_runs" in out["error"]

    def test_unknown_config_refused(self):
        assert mod.fold_eval(action="plan", config="Z", worktree_path=str(REPO_MANIFEST.parents[2]))["ok"] is False

    def test_report_flags_flips_and_divergence(self):
        def res(cfg, total, a):
            return {"slug": "t", "config": cfg, "score": {"total": total}, "scores": {"a": a},
                    "routing_verdict": {"hit": True}, "telemetry": {"tokens_total": 10}, "wall_s": 5}
        rep = mod.report([res("A", 8, 2), res("A", 3, 2), res("B-ops-steward-fold", 8, 0)])
        assert rep["flips_A_to_B"] == [{"slug": "t", "A_pass": True, "B_pass": False}]
        assert rep["divergent"] == ["t/A"]

    def test_default_executor_is_injectable_through_functools_partial(self, repo, tmp_path):
        r, _task = repo
        ex = functools.partial(mod._default_executor, deps=mod.Deps(store=tmp_path / "s"))
        out = mod.fold_eval(action="report", executor=ex, worktree_path=str(REPO_MANIFEST.parents[2]))
        assert out["ok"] and out["rows"] == []

    def test_registered_under_the_dev_namespace(self):
        seen = {}

        class _Server:
            def tool(self, *, name, description):
                seen["name"], seen["description"] = name, description
                return lambda fn: fn

        mod.register(_Server())
        assert seen["name"] == "noctus.dev.fold_eval" and "TODO" not in seen["description"]
