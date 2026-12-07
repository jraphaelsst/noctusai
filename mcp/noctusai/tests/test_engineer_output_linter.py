"""Regression tests for engineer_output_linter."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import engineer_output_linter as eol  # noqa: E402


class TestLintReturn:
    def test_empty_input_fails(self):
        r = eol.lint_return("")
        assert r["ok"] is False
        assert set(r["missing"]) == {"drift-found", "scoped-improvement"}

    def test_both_legs_present_with_bullets(self):
        text = (
            "drift-found:\n"
            "  - the registration line got staged twice [fixed abc1234]\n"
            "\n"
            "scoped-improvement:\n"
            "  - extracted the helper to a constant\n"
        )
        r = eol.lint_return(text)
        assert r["ok"] is True
        assert r["missing"] == []
        assert r["empty"] == []

    def test_both_legs_present_with_sentinel(self):
        text = (
            "drift-found:\n  none\n\n"
            "scoped-improvement:\n  N/A\n"
        )
        r = eol.lint_return(text)
        assert r["ok"] is True
        assert r["empty"] == []

    def test_missing_drift_found(self):
        text = (
            "scoped-improvement:\n  - the change cleaned up a redundant import\n"
        )
        r = eol.lint_return(text)
        assert r["ok"] is False
        assert "drift-found" in r["missing"]
        assert "scoped-improvement" not in r["missing"]

    def test_missing_scoped_improvement(self):
        text = (
            "drift-found:\n  - leftover token in another file [fixed abc1234]\n"
        )
        r = eol.lint_return(text)
        assert r["ok"] is False
        assert "scoped-improvement" in r["missing"]

    def test_empty_section_flagged(self):
        text = (
            "drift-found:\n\n\n"
            "scoped-improvement:\n  - fixed inline\n"
        )
        r = eol.lint_return(text)
        # drift-found has no content + no sentinel → empty.
        assert "drift-found" in r["empty"] or r["ok"] is False

    def test_case_insensitive_headers(self):
        text = (
            "Drift-Found:\n  - X [fixed abc1234]\n\n"
            "Scoped-Improvement:\n  - Y\n"
        )
        r = eol.lint_return(text)
        assert r["ok"] is True

    def test_bold_wrapping_tolerated(self):
        text = (
            "**drift-found:**\n  - x [fixed abc1234]\n\n"
            "**scoped-improvement:**\n  - y\n"
        )
        r = eol.lint_return(text)
        assert r["ok"] is True

    def test_commit_msg_format_drift_warned(self):
        text = (
            "feat(foo): bar\n\nCo-Authored-By: somebody\n"
        )
        r = eol.lint_return(text)
        assert r["ok"] is False
        assert any("Co-Authored-By" in w for w in r["warnings"])


class TestSentinelDetection:
    @pytest.mark.parametrize("sentinel", ["none", "n/a", "(none)", "no drift", "nothing"])
    def test_sentinels_are_acceptable_empty(self, sentinel):
        text = (
            f"drift-found:\n  {sentinel}\n\n"
            f"scoped-improvement:\n  {sentinel}\n"
        )
        r = eol.lint_return(text)
        assert r["ok"] is True


class TestExtractSection:
    def test_extract_to_next_header(self):
        text = (
            "drift-found:\n  - first [fixed abc1234]\n  - second [fixed abc1234]\n\n"
            "scoped-improvement:\n  - third\n"
        )
        df_body = eol._extract_section(text, "drift-found")
        si_body = eol._extract_section(text, "scoped-improvement")
        assert "first" in df_body and "second" in df_body
        assert "third" not in df_body
        assert "third" in si_body

    def test_missing_section_returns_none(self):
        assert eol._extract_section("nothing here", "drift-found") is None


def _ft(bullets: str) -> str:
    return f"drift-found:\n{bullets}\n\nscoped-improvement:\n  - none\n"


class TestOutcomeTags:
    @pytest.mark.parametrize("tag", [
        "[fixed abc1234]",
        "[fixing \u2192 feat/fix-thing]",
        "[fixing -> feat/fix-thing]",
        "[deferred \u2192 NOC-REMEDIATE[tunnel-cli] because needs a CLI flag design]",
        "[deferred \u2192 project-history/roadmaps/x.md because multi-session work]",
        "[deferred \u2192 MEMORY-reminders because owner must approve spend]",
        "[deferred \u2192 owner-decision because pick a vendor first]",
    ])
    def test_valid_tag_forms(self, tag):
        r = eol.lint_return(_ft(f"  - something broke in a/b.py {tag}"))
        assert r["ok"] is True, r
        assert r["untagged"] == []

    @pytest.mark.parametrize("bullet", [
        "  - bare drift with no tag",
        "  - garbled [fixd abc1234]",
        "  - short sha [fixed ab]",
        "  - fixing no branch [fixing \u2192 somewhere]",
        "  - no destination [deferred because it is hard to do right now]",
        "  - unknown destination [deferred \u2192 later because it is hard to do]",
        "  - short reason [deferred \u2192 owner-decision because no]",
    ])
    def test_refused(self, bullet):
        r = eol.lint_return(_ft(bullet))
        assert r["ok"] is False
        assert len(r["untagged"]) == 1
        assert "expected_tag_shape" in r

    @pytest.mark.parametrize("bullet", [
        "  - [fixed a972dc780] docstring did not describe the lane",
        "  - [fixing \u2192 feat/x-y] the thing",
        "  - [deferred \u2192 NOC-REMEDIATE[mq-area-map-dedup] because it rides that follow-up] the docstring",
    ])
    def test_a_leading_tag_counts(self, bullet):
        assert eol.lint_return(_ft(bullet))["ok"] is True

    def test_the_refusal_says_where_the_tag_goes(self):
        assert "END" in eol.lint_return(_ft("  - bare"))["expected_tag_shape"]

    def test_none_allowed(self):
        assert eol.lint_return(_ft("  - none"))["ok"] is True

    def test_improvement_tag_optional(self):
        t = "drift-found:\n  - none\n\nscoped-improvement:\n  - did a thing\n"
        assert eol.lint_return(t)["ok"] is True

    def test_parse_outcome_tag_fields(self):
        t = eol.parse_outcome_tag("x [deferred \u2192 owner-decision because pick a vendor first]")
        assert t["outcome"] == "deferred" and t["reason"] == "pick a vendor first"
        assert eol.parse_outcome_tag("x [fixed abc1234]") == {"outcome": "fixed", "ref": "abc1234"}


# ── red-evidence leg (shadow gate, 2026-12-04) ───────────────────────────────
# methodology-execution-discipline.md §4: every AC / fix / guard gets a test seen
# red first, its red output quoted in the return's `red-evidence:` leg.

_FOOT = "drift-found:\n- none\nscoped-improvement: (none surfaced)\n"
_BEHAVIOUR = (
    "Status: ready\nCommits: abc1234 fix(sw): lead card shows the corretor\n"
    "Tests: pytest products/social-wiring/backend/tests/test_leads.py 12 passed\n"
)


def _read_events():
    import json as _json
    import os as _os
    p = Path(_os.environ["NOCTUS_GUARD_EVENT_LOG"])
    return [_json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []


class TestRedEvidenceTruePositives:
    def test_behaviour_return_without_the_leg_warns(self):
        r = eol.lint_return(_BEHAVIOUR + _FOOT)
        assert r["red_evidence"]["required"] is True
        assert r["red_evidence"]["status"] == "missing"
        assert any("red-evidence" in w for w in r["warnings"])

    def test_empty_leg_warns(self):
        r = eol.lint_return(_BEHAVIOUR + "red-evidence:\n" + _FOOT)
        assert r["red_evidence"]["status"] == "empty"

    def test_bare_na_without_reason_warns(self):
        r = eol.lint_return(_BEHAVIOUR + "red-evidence: n/a\n" + _FOOT)
        assert r["red_evidence"]["status"] == "n/a-without-reason"

    def test_a_claim_without_a_quoted_failure_warns(self):
        r = eol.lint_return(_BEHAVIOUR + "red-evidence: yes, I saw it red before the fix\n" + _FOOT)
        assert r["red_evidence"]["status"] == "unquoted"

    def test_changed_code_files_require_the_leg_even_when_the_text_says_nothing(self):
        r = eol.lint_return("Status: ready\n" + _FOOT, changed_files=["mcp/noctusai/tools/x.py"])
        assert r["red_evidence"]["required"] is True
        assert r["red_evidence"]["status"] == "missing"

    def test_a_live_fire_records_a_warn_event(self):
        eol.lint_return(_BEHAVIOUR + _FOOT)
        ev = [e for e in _read_events() if e.get("guard") == eol.RED_EVIDENCE_GATE]
        assert ev and ev[-1]["outcome"] == "warn"

    def test_shadow_never_changes_ok(self):
        assert eol.lint_return(_BEHAVIOUR + _FOOT)["ok"] is True


class TestRedEvidenceFalsePositives:
    def test_doc_only_return_does_not_require_the_leg(self):
        t = "Status: ready\nCommits: abc1234 docs(kb): clarify §4\n" + _FOOT
        r = eol.lint_return(t)
        assert r["red_evidence"]["required"] is False
        assert r["red_evidence"]["status"] == "not-required"
        assert not any("red-evidence" in w for w in r["warnings"])

    def test_doc_only_changed_files_do_not_require_it(self):
        r = eol.lint_return(_BEHAVIOUR + _FOOT, changed_files=["KNOWLEDGE-BASE/CONTEXT/x.md", "README.md"])
        assert r["red_evidence"]["required"] is False

    @pytest.mark.parametrize("leg", [
        "red-evidence: n/a - doc-only change, no behaviour",
        "red-evidence: n/a — pure refactor, behaviour unchanged (suite green before and after)",
        "**red-evidence:** N/A: configuration only, nothing to watch fail",
    ])
    def test_na_with_reason_is_accepted(self, leg):
        r = eol.lint_return(_BEHAVIOUR + leg + "\n" + _FOOT)
        assert r["red_evidence"]["status"] == "n/a"
        assert not any("red-evidence" in w for w in r["warnings"])

    @pytest.mark.parametrize("leg", [
        # pytest short summary
        "red-evidence:\n- AC1 FAILED tests/test_leads.py::test_card_shows_corretor - AssertionError: assert None == 'Ana'\n",
        # pytest long form, assert line on its own
        "red-evidence:\n  tests/test_x.py::test_refuses_empty\n  E   assert True is False\n",
        # vitest
        "red-evidence:\n- AC2 × LeadCard > renders the corretor badge\n  AssertionError: expected null to be 'Ana'\n",
        # inline, one line
        "red-evidence: FAILED mcp/noctusai/tests/test_a.py::test_b - assert 1 == 2\n",
    ])
    def test_quoted_red_is_accepted(self, leg):
        r = eol.lint_return(_BEHAVIOUR + leg + _FOOT)
        assert r["red_evidence"]["status"] == "present", r["red_evidence"]
        assert not any("red-evidence" in w for w in r["warnings"])

    def test_assertion_lines_do_not_end_the_leg_early(self):
        leg = "red-evidence:\n  E   AssertionError: assert 0 == 1\n  tests/test_y.py::test_z\n"
        assert eol.lint_return(_BEHAVIOUR + leg + _FOOT)["red_evidence"]["status"] == "present"

    def test_mentioning_the_rule_in_prose_is_not_the_leg(self):
        t = _BEHAVIOUR + "Note: the red-evidence: leg is new.\n" + _FOOT
        assert eol.lint_return(t)["red_evidence"]["status"] == "missing"

    def test_no_event_when_compliant(self):
        eol.lint_return(_BEHAVIOUR + "red-evidence: n/a - doc-only change, no behaviour\n" + _FOOT)
        assert not [e for e in _read_events() if e.get("guard") == eol.RED_EVIDENCE_GATE]

    def test_inline_scoped_improvement_counts_as_the_leg(self):
        # the product-engineer §4 template writes `scoped-improvement: (none surfaced)` inline
        assert "scoped-improvement" not in eol.lint_return(_BEHAVIOUR + _FOOT)["missing"]

    def test_a_scratch_path_outside_the_repo_is_not_behaviour(self):
        # calibration FP (2026-12-04): an ops delivery citing `/tmp/init-noctus-cache.sql`
        t = "Status: ready\nwrote SQL to /tmp/init-noctus-cache.sql on the VPS, then docker cp\n" + _FOOT
        assert eol.lint_return(t)["red_evidence"]["required"] is False
