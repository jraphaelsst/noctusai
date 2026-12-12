"""Migration 422's report event log IS the seed fact-log render of `servico.EVENTOS_LOG` (+ its columns).

`lead_relatorio_eventos` is an append-only FACT log (`noctusai_lib.domain.fact_log`): no hand-written immutability trigger,
the ONE gated LGPD erasure, guard probes derived from the marker. Changing the config without rendering a new migration
(or hand-editing the render) fails here.
"""
from __future__ import annotations

from pathlib import Path

from noctusai_lib.domain.fact_log import configs_in_migration, fact_log_migration
from noctusai_lib.testing.migrations import migration_path

from app.modules.leads.relatorios import servico

MIGRATION = migration_path(Path(__file__).resolve().parents[3], "leads_planilha_substituta")


def test_the_committed_migration_contains_the_current_render():
    sql = MIGRATION.read_text(encoding="utf-8")
    render = fact_log_migration(servico.EVENTOS_LOG, columns=servico.EVENTOS_COLUMNS, header=False)
    assert render in sql
    assert configs_in_migration(sql) == [servico.EVENTOS_LOG]


def test_no_hand_written_immutability_trigger_remains():
    sql = MIGRATION.read_text(encoding="utf-8")
    assert "lead_relatorio_eventos_append_only()" not in sql.replace("guard_lead_relatorio_eventos_append_only()", "")
    assert "GRANT ALL ON social_wiring.lead_relatorio_eventos" not in sql  # the render grants SELECT/INSERT only


def test_every_written_column_exists_in_the_table():
    declared = {c.split()[0] for c in servico.EVENTOS_COLUMNS} | {"id", "org_id", "created_at"}
    for col, _ in servico.EVENTOS_LOG.probe_row:
        assert col in declared
    assert set(servico.EVENTOS_LOG.subject_names) <= declared
    written = {"id", "org_id", "run_id", "event_type", "canal", "resultado", "actor_kind", "actor_id", "data", "occurred_at"}
    assert written <= declared
