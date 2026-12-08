"""AC <-> test trace (shadow gate) on REAL git.

A branch whose commits carry `Spec: <path>` gets the spec's acceptance-criterion ids parsed by the SAME parser
`decision_log action=audit` uses (`spec_criteria`); every id must appear in a test file the branch changes, matched
by the regex of the KB grep (`KB § PATTERNS/architect/fe-be-contract-first-dispatch.md` § AC <-> test <-> commit).
Shadow: reported at `task_branch enqueue` + keeper `--check-ac-test-trace` (pre-push, WARN), never blocking.
Nothing of ours is monkeypatched: the repos are real, the git seam is the module's own subprocess runner.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import decision_log as DL  # noqa: E402
from tools.noctus.dev import spec_trace as ST  # noqa: E402
from tools.noctus.dev.compliance import check_ac_test_trace  # noqa: E402

_ENV = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}

SPEC = """# Spec: widgets

## Acceptance criteria
1. A widget can be created.
2. A widget can be renamed.

## Notes
3. not a criterion (outside the section)
"""


def sh(cwd: Path, *cmd: str) -> str:
    return subprocess.run(cmd, cwd=cwd, check=True, capture_output=True, text=True, env=_ENV).stdout.strip()


def _write(root: Path, rel: str, text: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _commit(root: Path, msg: str) -> str:
    sh(root, "git", "add", "-A")
    sh(root, "git", "commit", "-q", "-m", msg)
    return sh(root, "git", "rev-parse", "HEAD")


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    """`dev` (base) with an OLD test that already names ac1/ac2, then a `feat/x` branch on top."""
    r = tmp_path / "repo"
    r.mkdir()
    sh(r, "git", "init", "-q", "-b", "dev")
    _write(r, "README.md", "x\n")
    _write(r, "tests/test_old.py", "def test_ac1_old():\n    pass\n\ndef test_ac2_old():\n    pass\n")
    _commit(r, "init")
    sh(r, "git", "checkout", "-q", "-b", "feat/x")
    return r


SHADOW_DAY, BLOCK_DAY = dt.date(2026, 12, 10), dt.date(2026, 12, 11)


def _trace(r: Path, **kw):
    kw.setdefault("today", SHADOW_DAY)
    return ST.trace(ST.subprocess_git(r), base="dev", **kw)


class TestAcTestTrace:
    def test_no_spec_trailer_is_not_applicable_never_clear(self, repo):
        _write(repo, "src/a.py", "x = 1\n")
        _commit(repo, "feat: a")
        res = _trace(repo)
        assert res["status"] == "n/a" and res["mode"] == "warn"

    def test_every_criterion_named_in_a_changed_test_is_clear(self, repo):
        _write(repo, "specs/widgets.md", SPEC)
        _write(repo, "tests/test_widgets.py",
               "def test_ac1_create():\n    pass\n\n# AC-2: rename keeps the id\ndef test_rename():\n    pass\n")
        _commit(repo, "feat: widgets\n\nSpec: specs/widgets.md\nAC: 1, 2")
        res = _trace(repo)
        assert res["status"] == "clear", res
        assert res["specs"][0]["criteria"] == 2 and res["specs"][0]["missing"] == []

    def test_a_criterion_without_a_test_is_named(self, repo):
        _write(repo, "specs/widgets.md", SPEC)
        _write(repo, "tests/test_widgets.py", "def test_ac1_create():\n    pass\n")
        _commit(repo, "feat: widgets\n\nSpec: specs/widgets.md")
        res = _trace(repo)
        assert res["status"] == "missing" and res["specs"][0]["missing"] == ["2"]
        assert "test_ac2_" in res["fix"]
        assert res["blocking"] is False  # shadow: never blocks

    def test_only_test_files_the_branch_changes_count(self, repo):
        """`tests/test_old.py` on dev names ac1/ac2; an old test proves nothing about this slice."""
        _write(repo, "specs/widgets.md", SPEC)
        _write(repo, "src/widgets.py", "# ac1 ac2 in a non-test file does not count\n")
        _commit(repo, "feat: widgets\n\nSpec: specs/widgets.md")
        res = _trace(repo)
        assert res["status"] == "missing" and res["specs"][0]["missing"] == ["1", "2"]

    def test_regex_is_the_kb_grep_ac10_does_not_trace_ac1(self, repo):
        _write(repo, "specs/widgets.md", SPEC)
        _write(repo, "tests/test_widgets.py", "def test_ac10_x():\n    pass\n\ndef test_ac_02_y():\n    pass\n")
        _commit(repo, "feat: widgets\n\nSpec: specs/widgets.md")
        res = _trace(repo)
        assert res["specs"][0]["missing"] == ["1"]
        assert ST.ac_test_pattern("2") == "ac[-_ ]?0*2([^0-9]|$)"

    def test_frontend_spec_ts_files_count(self, repo):
        _write(repo, "specs/widgets.md", SPEC)
        _write(repo, "web/widgets.spec.ts", "it('AC-1 creates', () => {});\nit('ac2 renames', () => {});\n")
        _commit(repo, "feat: widgets\n\nSpec: specs/widgets.md")
        assert _trace(repo)["status"] == "clear"

    def test_labelled_ac_ids_reuse_the_audit_parser(self, repo):
        _write(repo, "specs/s.md", "# s\n- AC-login: user logs in\n")
        _write(repo, "tests/test_s.py", "def test_ac_login():\n    pass\n")
        _commit(repo, "feat: s\n\nSpec: specs/s.md")
        res = _trace(repo)
        assert set(DL.spec_criteria("- AC-login: user logs in\n")) == {"login"}
        assert res["status"] == "clear", res

    def test_spec_missing_at_head_is_inconclusive_never_clear(self, repo):
        _write(repo, "src/a.py", "x = 1\n")
        _commit(repo, "feat: a\n\nSpec: specs/nope.md")
        res = _trace(repo)
        assert res["status"] == "inconclusive" and "specs/nope.md" in res["specs"][0]["error"]

    def test_bad_base_is_inconclusive(self, repo):
        res = ST.trace(ST.subprocess_git(repo), base="no-such-ref")
        assert res["status"] == "inconclusive"

    def test_decision_log_tool_exposes_the_trace(self, repo):
        _write(repo, "specs/widgets.md", SPEC)
        _commit(repo, "feat: widgets\n\nSpec: specs/widgets.md")
        res = DL.run("ac_trace", worktree_path=str(repo), base="dev")
        assert res["status"] == "missing" and res["specs"][0]["missing"] == ["1", "2"]

    def test_record_writes_a_gate_event_for_the_shadow_record(self, repo, tmp_path):
        _write(repo, "specs/widgets.md", SPEC)
        _commit(repo, "feat: widgets\n\nSpec: specs/widgets.md")
        ST.record(_trace(repo), source="enqueue")
        log = Path(os.environ["NOCTUS_GUARD_EVENT_LOG"])
        rows = [json.loads(ln) for ln in log.read_text().splitlines()]
        assert rows[-1]["guard"] == ST.GATE_AC and rows[-1]["outcome"] == "warn"


def _spec_branch(repo: Path, trailers: str = "", files: dict[str, str] | None = None, tests: str = "ac1") -> None:
    _write(repo, "specs/widgets.md", SPEC)
    _write(repo, "tests/test_widgets.py", f"def test_{tests}_x():\n    pass\n")
    for rel, text in (files or {}).items():
        _write(repo, rel, text)
    _commit(repo, f"feat: widgets\n\nSpec: specs/widgets.md\n{trailers}")


class TestHardening:
    """After 7 shadow days a missing criterion blocks; the two known false alarms have a declared, checked exit."""

    def test_blocks_from_the_hardening_date_and_not_one_day_before(self, repo):
        _spec_branch(repo)
        before, after = _trace(repo), _trace(repo, today=BLOCK_DAY)
        assert (before["mode"], before["blocking"]) == ("warn", False)
        assert (after["mode"], after["blocking"], after["status"]) == ("block", True, "missing")
        assert (ST.AC_ENFORCE_FROM - dt.date.fromisoformat(ST.SHADOW_SINCE)).days >= 7

    def test_inconclusive_and_clear_never_block(self, repo):
        _commit_empty = ["git", "commit", "-q", "--allow-empty", "-m", "x\n\nSpec: specs/gone.md"]
        sh(repo, *_commit_empty)
        res = _trace(repo, today=BLOCK_DAY)
        assert res["status"] == "inconclusive" and res["blocking"] is False

    def test_split_spec_names_the_branch_that_delivers_the_rest(self, repo):
        sh(repo, "git", "branch", "feat/other-half", "dev")
        _spec_branch(repo, "AC-Elsewhere: 2 feat/other-half")
        res = _trace(repo, today=BLOCK_DAY)
        assert res["status"] == "clear" and res["blocking"] is False, res
        assert res["specs"][0]["exempt"] == {"2": "elsewhere: feat/other-half"}

    @pytest.mark.parametrize("where", ["feat/no-such-branch", "feat/x", "HEAD"])
    def test_split_spec_pointing_nowhere_or_at_itself_is_not_an_exit(self, repo, where):
        _spec_branch(repo, f"AC-Elsewhere: 2 {where}")
        res = _trace(repo, today=BLOCK_DAY)
        assert res["status"] == "missing" and res["blocking"] is True
        assert where in res["fix"]

    def test_configuration_only_names_the_changed_configuration_file(self, repo):
        _spec_branch(repo, "AC-Config: 2 deploy/app.yml", {"deploy/app.yml": "a: 1\n"})
        res = _trace(repo, today=BLOCK_DAY)
        assert res["status"] == "clear", res
        assert res["specs"][0]["exempt"] == {"2": "config: deploy/app.yml"}

    @pytest.mark.parametrize("path", ["deploy/unchanged.yml", "src/code.py", "tests/test_widgets.json"])
    def test_configuration_exit_refuses_unchanged_files_code_and_tests(self, repo, path):
        _spec_branch(repo, f"AC-Config: 2 {path}", {"src/code.py": "x = 1\n", "tests/test_widgets.json": "{}\n"})
        res = _trace(repo, today=BLOCK_DAY)
        assert res["status"] == "missing" and path in res["fix"]

    def test_one_trailer_may_exempt_several_ids_but_never_every_criterion(self, repo):
        sh(repo, "git", "branch", "feat/other-half", "dev")
        _spec_branch(repo, "AC-Elsewhere: 1, 2 feat/other-half", tests="nothing")
        res = _trace(repo, today=BLOCK_DAY)
        assert res["status"] == "missing" and "every criterion" in res["fix"]

    def test_with_two_specs_a_bare_id_is_ambiguous_and_the_spec_must_be_named(self, repo):
        _write(repo, "specs/b.md", SPEC)
        _write(repo, "deploy/app.yml", "a: 1\n")
        _spec_branch(repo, "Spec: specs/b.md\nAC-Config: 2 deploy/app.yml")
        res = _trace(repo, today=BLOCK_DAY)
        assert res["status"] == "missing" and "specs/b.md#2" in res["fix"]
        sh(repo, "git", "commit", "-q", "--allow-empty", "-m",
           "x\n\nAC-Config: specs/b.md#2, specs/widgets.md#2 deploy/app.yml")
        assert _trace(repo, today=BLOCK_DAY)["status"] == "clear"

    def test_a_block_is_recorded_as_a_refusal_with_its_class(self, repo):
        _spec_branch(repo)
        ST.record(_trace(repo, today=BLOCK_DAY), source="enqueue")
        row = json.loads(Path(os.environ["NOCTUS_GUARD_EVENT_LOG"]).read_text().splitlines()[-1])
        assert row["outcome"] == "deny" and row["class"] == f"{ST.GATE_AC}:missing"


class TestCheckAcTestTrace:
    """The keeper (`--check-ac-test-trace`, pre-push WARN shadow)."""

    def test_clear_branch_has_no_issues(self, repo):
        _write(repo, "specs/widgets.md", SPEC)
        _write(repo, "tests/test_widgets.py", "def test_ac1_a():\n    pass\n\ndef test_ac2_b():\n    pass\n")
        _commit(repo, "feat: widgets\n\nSpec: specs/widgets.md")
        assert check_ac_test_trace(repo_root=repo, base="dev") == []

    def test_missing_criterion_is_a_warning_issue(self, repo):
        _write(repo, "specs/widgets.md", SPEC)
        _commit(repo, "feat: widgets\n\nSpec: specs/widgets.md")
        issues = check_ac_test_trace(repo_root=repo, base="dev")
        assert [i["severity"] for i in issues] == ["warning"]
        assert "AC 1, 2" in issues[0]["issue"] and issues[0]["file"] == "specs/widgets.md"

    def test_inconclusive_is_reported_not_silent(self, repo):
        sh(repo, "git", "commit", "-q", "--allow-empty", "-m", "x\n\nSpec: specs/gone.md")
        issues = check_ac_test_trace(repo_root=repo, base="dev")
        assert issues and "unmeasurable" in issues[0]["issue"]

    def test_no_spec_is_clean(self, repo):
        _write(repo, "src/a.py", "x = 1\n")
        _commit(repo, "feat: a")
        assert check_ac_test_trace(repo_root=repo, base="dev") == []
