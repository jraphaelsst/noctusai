"""`fact_log_migration` render: the append-only fact table's shape, posture and marker (pure SQL text, no DB)."""
from __future__ import annotations

import pytest

from noctusai_lib.domain.fact_log import (
    CONFIG_MARKER,
    FactLogConfig,
    MIGRATION_HEADER,
    SubjectColumn,
    configs_in_migration,
    fact_log_guard_probes,
    fact_log_migration,
)
from noctusai_lib.domain.sql_templates import GUC_GUARD_MARKER

CFG = FactLogConfig(schema="demo", table="valor_eventos", subject=(SubjectColumn("contato_id"), SubjectColumn("lead_id")),
                    probe_row=(("tipo", "'x'"),))
COLS = ("tipo text NOT NULL", "contato_id uuid", "lead_id uuid")


def _sql(**kw) -> str:
    return fact_log_migration(CFG, columns=COLS, **kw)


def test_render_carries_header_marker_and_round_trips_the_config():
    sql = _sql()
    assert sql.startswith(MIGRATION_HEADER)
    assert configs_in_migration(sql) == [CFG]
    assert not _sql(header=False).startswith(MIGRATION_HEADER) and CONFIG_MARKER in _sql(header=False)


def test_immutability_comes_from_the_seed_guards_never_a_hand_written_copy():
    sql = _sql()
    assert GUC_GUARD_MARKER in sql
    assert "BEFORE UPDATE OR DELETE ON demo.valor_eventos" in sql
    assert "BEFORE TRUNCATE ON demo.valor_eventos" in sql
    assert "noctus_fact.erase_valor_eventos" in sql


def test_service_role_only_insert_and_read():
    sql = _sql()
    assert "REVOKE ALL ON demo.valor_eventos FROM PUBLIC, anon, authenticated;" in sql
    assert "REVOKE UPDATE, DELETE, TRUNCATE ON demo.valor_eventos FROM service_role;" in sql
    assert "GRANT SELECT, INSERT ON demo.valor_eventos TO service_role;" in sql
    assert "COMMENT ON TABLE demo.valor_eventos IS 'tier:org';" in sql
    assert "ENABLE ROW LEVEL SECURITY" in sql


def test_the_one_erasure_function_is_definer_revoked_and_logged():
    sql = _sql()
    assert "CREATE OR REPLACE FUNCTION demo.valor_eventos_erase_subject(" in sql
    assert "SECURITY DEFINER" in sql and "SET search_path = pg_catalog, demo, pg_temp" in sql
    assert "REVOKE ALL ON FUNCTION demo.valor_eventos_erase_subject(UUID, JSONB, TEXT, UUID) FROM PUBLIC, anon, authenticated;" in sql
    assert "INSERT INTO demo.transition_log_erasures" in sql


def test_probes_name_the_render_guards():
    names = {p.guard_name for p in fact_log_guard_probes(CFG)}
    assert names == {"guard_valor_eventos_append_only", "valor_eventos_refuse_truncate",
                     "transition_log_erasures_append_only", "transition_log_erasures_reason_present"}


@pytest.mark.parametrize("columns,match", [
    ((), "column lines"),
    (("id uuid", "contato_id uuid", "lead_id uuid"), "`id` is rendered"),
    (("org_id uuid", "contato_id uuid", "lead_id uuid"), "`org_id` is rendered"),
    (("contato_id uuid",), "subject column"),
    (("contato_id uuid; DROP TABLE x", "lead_id uuid"), "may not contain"),
])
def test_render_refuses_bad_columns(columns, match):
    with pytest.raises(ValueError, match=match):
        fact_log_migration(CFG, columns=columns)


@pytest.mark.parametrize("kw,match", [
    ({"subject": ()}, "at least one"),
    ({"subject": (SubjectColumn("org_id"),)}, "never the org column"),
    ({"table": "Bad-Name"}, "identifier"),
    ({"table": "x" * 41}, "longer than"),
    ({"tier": "public"}, "tier"),
    ({"probe_row": (("tipo", "1; DROP TABLE x"),)}, "single-line"),
    ({"probe_row": (("contato_id", "gen_random_uuid()"),)}, "subject/org"),
])
def test_config_refuses_bad_input(kw, match):
    base = {"schema": "demo", "table": "valor_eventos", "subject": (SubjectColumn("contato_id"),)}
    with pytest.raises(ValueError, match=match):
        FactLogConfig(**{**base, **kw})


def test_an_unparseable_marker_raises():
    with pytest.raises(ValueError, match="fact-log config marker"):
        configs_in_migration(CONFIG_MARKER + "{not json\n")
