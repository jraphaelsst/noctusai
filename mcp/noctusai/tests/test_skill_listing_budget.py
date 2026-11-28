"""Regression tests for `check_skill_listing_budget` (harness listing-budget keeper).

Sibling of test_skill_format. A skill/command whose description overflows the
harness listing budget is listed name-only and cannot phrase-trigger.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import compliance  # noqa: E402
from tools.noctus.dev.compliance import check_skill_listing_budget  # noqa: E402


def _skill(root: Path, name: str, desc: str) -> None:
    d = root / ".claude" / "skills" / name
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {desc}\n---\n# B\n", encoding="utf-8")


def _command(root: Path, name: str, desc: str) -> None:
    d = root / ".claude" / "commands"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{name}.md").write_text(f"---\ndescription: {desc}\n---\n# B\n", encoding="utf-8")


class TestSkillListingBudget:
    def test_empty_tree_clean(self, tmp_path):
        assert check_skill_listing_budget(repo_root=tmp_path) == []

    def test_short_descriptions_clean(self, tmp_path):
        _skill(tmp_path, "noc-a", 'Use when "a", "b".')
        _command(tmp_path, "c", "Do the thing.")
        assert check_skill_listing_budget(repo_root=tmp_path) == []

    def test_over_item_cap_flagged_for_skill(self, tmp_path):
        _skill(tmp_path, "noc-long", "x" * (compliance.SKILL_LISTING_ITEM_CAP + 1))
        issues = check_skill_listing_budget(repo_root=tmp_path)
        assert len(issues) == 1
        assert issues[0]["severity"] == "warning"
        assert "noc-long" in issues[0]["file"]

    def test_over_item_cap_flagged_for_command(self, tmp_path):
        _command(tmp_path, "long", "y" * (compliance.SKILL_LISTING_ITEM_CAP + 1))
        issues = check_skill_listing_budget(repo_root=tmp_path)
        assert len(issues) == 1 and "commands/long.md" in issues[0]["file"]

    def test_exactly_at_cap_clean(self, tmp_path):
        _skill(tmp_path, "noc-edge", "z" * compliance.SKILL_LISTING_ITEM_CAP)
        assert check_skill_listing_budget(repo_root=tmp_path) == []

    def test_total_budget_exceeded_flagged(self, tmp_path):
        per = compliance.SKILL_LISTING_ITEM_CAP
        n = compliance.SKILL_LISTING_TOTAL_BUDGET // per + 2
        for i in range(n):
            _skill(tmp_path, f"noc-s{i}", "w" * per)
        issues = check_skill_listing_budget(repo_root=tmp_path)
        assert any("total description text" in i["issue"] for i in issues)

    def test_block_scalar_flagged_not_measured(self, tmp_path):
        d = tmp_path / ".claude" / "skills" / "noc-blk"
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text("---\nname: noc-blk\ndescription: >\n  folded\n---\n", encoding="utf-8")
        issues = check_skill_listing_budget(repo_root=tmp_path)
        assert len(issues) == 1 and "block scalar" in issues[0]["issue"]

    def test_real_repo_within_budget(self):
        """The committed skills/commands must themselves satisfy the budget."""
        assert check_skill_listing_budget() == []
