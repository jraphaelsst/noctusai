"""The value-metric migration IS the seed fact-log render of `assistant_valor_service.VALOR_LOG` (+ its columns / constraints).

The table is an append-only FACT log (`noctusai_lib.domain.fact_log`): no hand-written immutability trigger, the ONE gated
LGPD erasure, guard probes derived from the marker. Changing the config without rendering a new migration (or hand-editing
the render) fails here.
"""
from __future__ import annotations

from pathlib import Path

from noctusai_lib.domain.fact_log import configs_in_migration, fact_log_migration
from noctusai_lib.testing.migrations import migration_path

from app.services import assistant_valor_service as valor

MIGRATION = migration_path(Path(__file__).resolve().parents[2], "assistant_valor_eventos")


def test_the_committed_migration_contains_the_current_render():
    sql = MIGRATION.read_text(encoding="utf-8")
    render = fact_log_migration(valor.VALOR_LOG, columns=valor.VALOR_COLUMNS, constraints=valor.VALOR_CONSTRAINTS, header=False)
    assert render in sql
    assert configs_in_migration(sql) == [valor.VALOR_LOG]


def test_no_hand_written_immutability_trigger_remains():
    sql = MIGRATION.read_text(encoding="utf-8")
    assert "assistant_valor_eventos_imutavel" not in sql
    assert "CREATE UNIQUE INDEX IF NOT EXISTS uq_assistant_valor_eventos_chave" in sql  # idempotency backstop stays the product's


def test_every_written_column_exists_in_the_table():
    declared = {c.split()[0] for c in valor.VALOR_COLUMNS} | {"id", "org_id", "created_at"}
    for col, _ in valor.VALOR_LOG.probe_row:
        assert col in declared
    assert set(valor.VALOR_LOG.subject_names) <= declared
