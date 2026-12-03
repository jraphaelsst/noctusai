"""Regression test for `check_learning_ledger_lifecycle` (warn-first keeper).

Red: expirable groups pending and no / an old sweep event. Green: nothing pending, or a recent sweep.
"""
from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import _learning_lifecycle as ll  # noqa: E402
from tools.noctus.dev.compliance import check_learning_ledger_lifecycle  # noqa: E402

NOW = datetime(2026, 12, 2, tzinfo=timezone.utc)


def _row(days_ago, desc="d"):
    return {"ts": (NOW - timedelta(days=days_ago)).isoformat(), "agent": "a", "scope": "scoped",
            "kind": "improvement", "target": "t", "description": desc, "status": "s1-emergent"}


def _sweep_event(days_ago):
    return {"ts": (NOW - timedelta(days=days_ago)).isoformat(), "kind": ll.LIFECYCLE_KIND, "status": "closed",
            "target": "other", "description": "expired x: y",
            "learning_event": {"event": "expired", "group_key": "unrelated"}}


class TestLearningLedgerLifecycle:
    def test_nothing_pending_is_clean(self):
        assert check_learning_ledger_lifecycle(entries=[_row(3)], now=NOW) == []

    def test_pending_and_never_swept_is_flagged(self):
        issues = check_learning_ledger_lifecycle(entries=[_row(60)], now=NOW)
        assert len(issues) == 1 and issues[0]["severity"] == "warning" and "never" in issues[0]["issue"]

    def test_pending_and_stale_sweep_is_flagged(self):
        issues = check_learning_ledger_lifecycle(entries=[_row(60), _sweep_event(40)], now=NOW)
        assert len(issues) == 1 and "40 days ago" in issues[0]["issue"]

    def test_pending_but_recent_sweep_is_clean(self):
        assert check_learning_ledger_lifecycle(entries=[_row(60), _sweep_event(10)], now=NOW) == []
