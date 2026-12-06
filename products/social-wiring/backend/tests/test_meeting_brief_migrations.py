"""Migrations 390 (seed decisions organ) and 391 (meeting snapshots / feedback / config): current, tiered, append-only."""
from __future__ import annotations

from pathlib import Path

from noctusai_lib.testing.migrations import migration_path
from noctusai_lib.testing.organs import assert_organ_migration_current

PRODUCT_DIR = Path(__file__).resolve().parents[2]
SQL = migration_path(PRODUCT_DIR, "ads_meeting_brief").read_text()


def test_rendered_decisions_migration_is_the_generators_output():
    assert_organ_migration_current(PRODUCT_DIR, "decisions", schema="social_wiring")


def test_391_declares_tier_org_on_every_table_and_grants_no_update_or_delete():
    for table in ("ads_meeting_snapshots", "ads_meeting_feedback", "ads_meeting_configs"):
        assert f"COMMENT ON TABLE social_wiring.{table} IS 'tier:org'" in SQL, table
    assert "GRANT SELECT, INSERT" in SQL and "UPDATE" not in SQL.split("GRANT")[-1].split(";")[0]
    assert "ENABLE ROW LEVEL SECURITY" in SQL


def test_402_meeting_lifecycle_is_append_only_events_tiered_and_guarded():
    sql = migration_path(PRODUCT_DIR, "ads_meeting_lifecycle").read_text()
    assert "COMMENT ON TABLE social_wiring.ads_meeting_events IS 'tier:org'" in sql
    assert "GRANT SELECT, INSERT ON TABLE social_wiring.ads_meeting_events TO service_role" in sql
    assert "GRANT UPDATE" not in sql and "GRANT ALL" not in sql and "status" not in sql.split("CREATE TABLE")[1].split(");")[0].lower()
    assert "event_type IN ('closed', 'reopened')" in sql and "ENABLE ROW LEVEL SECURITY" in sql
    assert "ads_meeting_snapshots (migration 391)" in sql and "dec_sessions (migration 390)" in sql
    assert "NOC-REMEDIATE[decisions-session-lifecycle]" in sql
