"""noctus.dev.process_cost - is the process paying its debt down or growing it?"""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import process_cost as pc  # noqa: E402

NOW = datetime(2026, 12, 7, tzinfo=timezone.utc)


def _f(found: str, closed: str = "", status: str = "open") -> dict:
    return {"found_at": found, "closed_at": closed, "status": status}


def _run(ledgers=None, commits=None, root=None, tmp=None):
    return pc.process_cost(now=NOW, ledgers=ledgers if ledgers is not None else {}, commits=commits or (lambda a, b: []),
                           root=root or tmp)


def test_opened_over_closed_per_ledger(tmp_path):
    rows = [_f("2026-12-01"), _f("2026-12-02", "2026-12-05", "fixed"), _f("2026-10-01", "2026-12-06", "fixed"),
            _f("2026-01-01")]
    out = _run({"g": lambda: rows}, tmp=tmp_path)["findings"]["g"]
    assert (out["opened"], out["closed"], out["open_now"], out["ratio"]) == (2, 2, 2, 1.0)
    assert out["verdict"] == "paying_down"


def test_growing_two_months_in_a_row_asks_for_action(tmp_path):
    rows = [_f("2026-12-01"), _f("2026-10-20"), _f("2026-10-21")]
    out = _run({"g": lambda: rows}, tmp=tmp_path)
    g = out["findings"]["g"]
    assert g["ratio"] is None and g["verdict"] == "growing" and g["two_months_in_a_row"] is True
    assert any("g" in a for a in out["act"])


def test_nothing_opened_or_closed_is_quiet(tmp_path):
    assert _run({"g": lambda: [_f("2026-01-01")]}, tmp=tmp_path)["findings"]["g"]["verdict"] == "quiet"


def test_an_unreadable_ledger_is_unmeasured_never_zero(tmp_path):
    def boom():
        raise OSError("store down")
    g = _run({"g": boom}, tmp=tmp_path)["findings"]["g"]
    assert g["verdict"] == "unmeasured" and "store down" in g["why"]


def test_rows_without_a_date_are_counted_as_unmeasured(tmp_path):
    g = _run({"g": lambda: [_f(""), _f("2026-12-01")]}, tmp=tmp_path)["findings"]["g"]
    assert g["undated"] == 1 and g["opened"] == 1


def test_wall_commits_share_and_direction(tmp_path):
    now_c = ["feat: a", "fix(ci): red tip", "chore: renumber migration 12", "feat: b"]
    before = ["feat: a", "feat: b", "chore(kb-counts): refresh derived counts after merge", "fix: c"]
    out = _run(commits=lambda a, b: now_c if b == NOW else before, tmp=tmp_path)["wall_commits"]
    assert (out["walls"], out["commits"], out["share"]) == (2, 4, 0.5)
    assert out["previous_share"] == 0.25 and out["direction"] == "rising"


def test_the_queues_own_automatic_commits_are_not_walls():
    assert not pc.is_wall("chore(kb-counts): regenerate derived counts at compose [auto]")
    assert not pc.is_wall("feat(ci): faster runs")
    assert not pc.is_wall("fix(hooks): a large staged set no longer skips the keepers as ledger-only")
    assert pc.is_wall("chore: bump ratchet baseline") and pc.is_wall("fix(ci): x")


def test_unreadable_history_is_unmeasured(tmp_path):
    def boom(a, b):
        raise RuntimeError("no origin/dev")
    out = _run(commits=boom, tmp=tmp_path)["wall_commits"]
    assert out["verdict"] == "unmeasured" and "no origin/dev" in out["why"]


def test_auto_loaded_context_against_the_keepers_caps(tmp_path):
    (tmp_path / "CLAUDE.md").write_text("# t\n## 1 · Rules\n- a → b\n- c → d\n## 2 · Map\n- not a rule\n")
    out = _run(tmp=tmp_path)["context"]
    assert out["rules"] == 2 and out["rules_cap"] >= 50 and out["words_cap"] >= 2000
    assert _run(tmp=tmp_path / "none")["context"]["verdict"] == "unmeasured"


def test_summary_is_plain_lines(tmp_path):
    lines = _run({"g": lambda: [_f("2026-12-01")]}, tmp=tmp_path)["summary"]
    assert any("g:" in ln and "1 opened" in ln for ln in lines)
