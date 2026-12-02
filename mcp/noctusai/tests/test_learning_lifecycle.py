"""Learning lifecycle (confidence · decay · expiry · revival) for the auto-improvement ledger.

Red/green fixtures for `_learning_lifecycle` + `auto_improvement.sweep_learnings`.
KB § PATTERNS/common/methodology-codification-pipeline.md (Stage 2 lifecycle).
"""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import _learning_lifecycle as ll  # noqa: E402
from tools.noctus.dev import auto_improvement as ai  # noqa: E402

NOW = datetime(2026, 11, 28, tzinfo=timezone.utc)


@pytest.fixture
def tmp_repo(tmp_path, monkeypatch):
    monkeypatch.setattr(ai, "CACHE_DIR", tmp_path / ".claude" / "cache")
    monkeypatch.setattr(ai, "CACHE_PATH", tmp_path / ".claude" / "cache" / "auto-improvement.sqlite")
    monkeypatch.setattr(ai, "LEDGER_PATH", tmp_path / "project-history" / "auto-improvement.ndjson")
    monkeypatch.setattr(ai, "REPO_ROOT", tmp_path)
    return tmp_path


def _row(days_ago, target="t", desc="d", **kw):
    r = {"ts": (NOW - timedelta(days=days_ago)).isoformat(), "agent": "a", "scope": "scoped",
         "kind": "improvement", "target": target, "description": desc, "status": "s1-emergent",
         "source_ref": None}
    r.update(kw)
    return r


def _write(rows):
    ai.LEDGER_PATH.parent.mkdir(parents=True, exist_ok=True)
    ai.LEDGER_PATH.write_text("".join(json.dumps(r) + "\n" for r in rows))


def _all():
    return [json.loads(x) for x in ai.LEDGER_PATH.read_text().splitlines() if x.strip()]


class TestConfidence:
    def test_fresh_singleton_is_base_and_decays_weekly(self):
        assert ll.confidence(0, NOW, NOW) == 0.5
        assert ll.confidence(0, NOW - timedelta(weeks=5), NOW) == 0.4

    def test_floor_is_040_singleton_expires_after_five_weeks(self):
        assert ll.FLOOR == 0.40
        assert ll.decide_expiry(ll.confidence(0, NOW - timedelta(days=30), NOW), NOW - timedelta(days=30), NOW) is None
        old = NOW - timedelta(days=36)
        assert ll.decide_expiry(ll.confidence(0, old, NOW), old, NOW) == "below_confidence_floor"

    def test_each_confirmation_adds_and_caps(self):
        assert ll.confidence(2, NOW, NOW) == 0.7
        assert ll.confidence(50, NOW, NOW) == ll.CAP

    def test_grouping_masks_shas_and_counts_but_not_targets(self):
        a = {"target": "x", "description": "fail at abc1234def run 12"}
        b = {"target": "x", "description": "fail at 9999999aaa run 7"}
        c = {"target": "y", "description": "fail at abc1234def run 12"}
        assert ll.group_key(a) == ll.group_key(b) != ll.group_key(c)


class TestFold:
    def test_recurrence_is_confirmation_never_self_rated(self):
        rows = [_row(40, desc="same"), _row(2, desc="same"), _row(30, desc="other")]
        g = ll.fold(rows, NOW)
        k = ll.group_key(rows[0])
        assert g[k]["confirmations"] == 1
        assert g[k]["last_confirmed"] == NOW - timedelta(days=2)
        assert g[ll.group_key(rows[2])]["confirmations"] == 0

    def test_machine_resolvable_and_promoted_rows_are_exempt(self):
        rows = [_row(200, desc="m", kind="drift", resolve_when="keeper:x"),
                _row(200, desc="s2", status="s2-memory"),
                _row(200, desc="manual", kind="drift", resolve_when="manual:why")]
        g = ll.fold(rows, NOW)
        states = {r["description"]: g[ll.group_key(r)]["state"] for r in rows}
        assert states == {"m": "exempt", "s2": "exempt", "manual": "live"}
        assert g[ll.group_key(rows[2])]["expire_reason"] == "max_age"


class TestSweep:
    def test_dry_run_counts_and_never_writes(self, tmp_repo):
        _write([_row(60, desc="old"), _row(3, desc="young")])
        before = ai.LEDGER_PATH.read_text()
        r = ai.sweep_learnings(now=NOW)
        assert r["dry_run"] and r["expired"] == 1 and r["expired_by_reason"] == {"below_confidence_floor": 1}
        assert ai.LEDGER_PATH.read_text() == before

    def test_apply_appends_expired_event_with_reason_and_keeps_rows(self, tmp_repo):
        _write([_row(60, desc="old"), _row(3, desc="young")])
        r = ai.sweep_learnings(confirm=True, now=NOW)
        assert r["ok"] and r["expired"] == 1
        rows = _all()
        assert len(rows) == 3  # nothing deleted or edited
        ev = [x for x in rows if x["kind"] == "learning-event"][0]
        assert ev["status"] == "closed" and ev["learning_event"]["event"] == "expired"
        assert ev["learning_event"]["reason"] == "below_confidence_floor"
        assert [x for x in rows if x["description"] == "old"][0]["status"] == "s1-emergent"
        # idempotent: a second sweep appends nothing
        assert ai.sweep_learnings(confirm=True, now=NOW)["rows_to_append"] == 0

    def test_query_hides_expired_ranks_by_confidence_and_folds_duplicates(self, tmp_repo):
        _write([_row(60, desc="old"), _row(3, desc="young"),
                _row(20, desc="rec"), _row(1, desc="rec"), _row(0.5, desc="rec")])
        ai.sweep_learnings(confirm=True, now=NOW)
        got = ai.query(open_only=True, now=NOW, skip_reconcile=True)
        assert [r["description"] for r in got] == ["rec", "young"]
        assert got[0]["confirmations"] == 2 and got[0]["confidence"] > got[1]["confidence"]
        assert {r["description"] for r in ai.query(open_only=True, now=NOW, skip_reconcile=True,
                                                   include_expired=True)} == {"rec", "young", "old"}

    def test_recurrence_after_expiry_revives_and_sweep_persists_revived(self, tmp_repo):
        _write([_row(60, desc="again")])
        ai.sweep_learnings(confirm=True, now=NOW - timedelta(days=1))
        rows = _all()
        rows.append(_row(0, desc="again"))
        _write(rows)
        # read-time revival: visible before the event is persisted
        assert [r["description"] for r in ai.query(open_only=True, now=NOW, skip_reconcile=True)] == ["again"]
        r = ai.sweep_learnings(confirm=True, now=NOW)
        assert r["revived"] == 1 and r["expired"] == 0
        evs = [x["learning_event"]["event"] for x in _all() if x["kind"] == "learning-event"]
        assert evs == ["expired", "revived"]

    def test_manual_revive_requires_reason_and_expired_state(self, tmp_repo):
        _write([_row(60, desc="old")])
        ai.sweep_learnings(confirm=True, now=NOW)
        gk = ll.group_key(_row(60, desc="old"))
        assert ai.revive_learning(group_key=gk, reason="x", now=NOW)["refused"] == "reason_required"
        assert ai.revive_learning(group_key=gk, reason="still valid, owner says", confirm=True, now=NOW)["ok"]
        assert [r["description"] for r in ai.query(open_only=True, now=NOW, skip_reconcile=True)] == ["old"]
        assert not ai.revive_learning(group_key=gk, reason="already live, again", now=NOW)["ok"]

    def test_events_are_never_workable_and_telemetry_counts(self, tmp_repo):
        _write([_row(60, desc="old"), _row(3, desc="young")])
        ai.sweep_learnings(confirm=True, now=NOW)
        s = ai.summary(now=NOW)
        assert s["open"] == 1 and s["lifecycle"]["events"]["expired"] == 1
        assert s["lifecycle"]["expired_groups"] == 1 and s["lifecycle"]["live_groups"] == 1
        assert ai.stale_s1_rows(ai._load_entries(), now=NOW) == []  # the expired row left the decide-queue
