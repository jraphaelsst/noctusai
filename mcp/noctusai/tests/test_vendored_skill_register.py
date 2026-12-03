"""Colocated regression test for `check_vendored_skill_register` (meta-detector:
every keeper ships Test<CamelCase>). Fixtures are real trees under tmp_path."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev.compliance import check_vendored_skill_register  # noqa: E402

SHA = "4adeee6732a12d1540f49a4d50a38ce8c97f9a53"
REG = "KNOWLEDGE-BASE/CONTEXT/PATTERNS/common/vendored-skills.md"
EVALS = "| # | Scenario |\n|---|---|\n| 1 | a |\n| 2 | b |\n| 3 | c |\n"


def _register(root: Path, rows: str) -> None:
    p = root / REG
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        "## 6 · Register\n\n### 6a · Register\n\n"
        "| Skill | Origin @ SHA | SPDX | NOTICE | Verdict | Vetted | Re-check |\n"
        "|---|---|---|---|---|---|---|\n" + rows + "\n### 6d · Other\n\n| `ghost` | x | y | z | VENDOR | a | b |\n",
        encoding="utf-8")


def _skill(root: Path, name: str, comment: str | None, *, license_: bool = True, evals: str | None = EVALS) -> None:
    d = root / ".claude" / "skills" / name
    d.mkdir(parents=True, exist_ok=True)
    head = f"---\nname: {name}\ndescription: does x. Use when y.\n---\n"
    (d / "SKILL.md").write_text(head + (comment + "\n" if comment else "") + "body\n", encoding="utf-8")
    if license_:
        (d / "LICENSE").write_text("MIT\n", encoding="utf-8")
    if evals is not None:
        (d / "evals.md").write_text(evals, encoding="utf-8")


def _row(name: str, verdict: str = "VENDOR") -> str:
    return f"| `{name}` | github.com/o/r/tree/{SHA}/skills/{name} | MIT | n/a | {verdict} | skill-scout · 2026-12-03 | 12 months |\n"


def _comment(sha: str = SHA, spdx: str = "MIT") -> str:
    return f"<!-- vendored: github.com/o/r@{sha}/skills/x · {spdx} · adapted 2026-12-03 -->"


class TestVendoredSkillRegister:
    def test_clean_case_no_issues(self, tmp_path):
        _register(tmp_path, _row("good"))
        _skill(tmp_path, "good", _comment())
        _skill(tmp_path, "house-skill", None, license_=False, evals=None)
        assert check_vendored_skill_register(repo_root=tmp_path) == []

    def test_unpinned_origin_flagged(self, tmp_path):
        _register(tmp_path, _row("x"))
        _skill(tmp_path, "x", "<!-- vendored: github.com/o/r@main/skills/x · MIT · adapted 2026-12-03 -->")
        issues = check_vendored_skill_register(repo_root=tmp_path)
        assert [i["severity"] for i in issues] == ["high"] and "40-hex" in issues[0]["issue"]

    def test_missing_license_flagged_but_cc_by_exempt(self, tmp_path):
        _register(tmp_path, _row("x") + _row("doc"))
        _skill(tmp_path, "x", _comment(), license_=False)
        _skill(tmp_path, "doc", _comment(spdx="CC-BY-4.0"), license_=False)
        issues = check_vendored_skill_register(repo_root=tmp_path)
        assert len(issues) == 1 and "LICENSE" in issues[0]["issue"] and "/x/" in issues[0]["file"]

    def test_fewer_than_three_evals_flagged(self, tmp_path):
        _register(tmp_path, _row("x"))
        _skill(tmp_path, "x", _comment(), evals="| 1 | only one |\n")
        issues = check_vendored_skill_register(repo_root=tmp_path)
        assert len(issues) == 1 and "1 evaluation scenario" in issues[0]["issue"]

    def test_vendored_without_register_row_flagged(self, tmp_path):
        _register(tmp_path, _row("other", verdict="SKIP — covered"))
        _skill(tmp_path, "other", _comment())
        issues = check_vendored_skill_register(repo_root=tmp_path)
        assert len(issues) == 1 and "no VENDOR/VENDOR-PARTIAL row" in issues[0]["issue"]

    def test_register_row_without_skill_flagged_and_other_tables_ignored(self, tmp_path):
        _register(tmp_path, _row("vanished", verdict="VENDOR-PARTIAL — kept a.md"))
        issues = check_vendored_skill_register(repo_root=tmp_path)
        assert len(issues) == 1 and issues[0]["file"] == REG and "`vanished`" in issues[0]["issue"]

    def test_unrelated_staged_paths_skip(self, tmp_path):
        _register(tmp_path, _row("vanished"))
        assert check_vendored_skill_register(paths=[Path("products/x/a.py")], repo_root=tmp_path) == []
        assert check_vendored_skill_register(paths=[Path(REG)], repo_root=tmp_path) != []
