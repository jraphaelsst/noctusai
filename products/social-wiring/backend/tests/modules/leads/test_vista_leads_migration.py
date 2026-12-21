"""Migration 441 (`vista_leads_leitura`): the log is the seed render, and on a REAL Postgres (PGlite) a Vista lead opens no card, any other
lead still does, and a client is recorded once. A skip (no node / PGlite) is not a pass; CI requires it."""
from __future__ import annotations

import uuid
from pathlib import Path

import pytest
from noctusai_lib.domain.fact_log import configs_in_migration, fact_log_migration
from noctusai_lib.testing.migrations import migration_path
from noctusai_lib.testing.pglite import PgliteClient, PgliteError, pglite_available

from app.modules.leads.services import vista_leads_leitura as leitura

SQL = migration_path(Path(__file__).resolve().parents[3], "vista_leads_leitura").read_text(encoding="utf-8")
ORG = str(uuid.uuid4())


def test_the_log_is_the_seed_render_and_allows_every_outcome_the_code_writes():
    assert fact_log_migration(leitura.EVENTOS_LOG, columns=leitura.EVENTOS_COLUMNS, header=False).rstrip() in SQL
    assert configs_in_migration(SQL) == [leitura.EVENTOS_LOG]
    assert ", ".join(f"'{r}'" for r in leitura.RESULTADOS) in SQL and ", ".join(f"'{t}'" for t in leitura.TIPOS) in SQL


@pytest.fixture(scope="module")
def db():
    if not pglite_available():
        pytest.skip("PGlite unavailable (needs `node` and mcp/noctusai/node/node_modules)")
    c = PgliteClient("social_wiring")
    c.exec("""CREATE SCHEMA IF NOT EXISTS social_wiring; GRANT USAGE ON SCHEMA social_wiring TO service_role;
      CREATE TABLE social_wiring.leads (id uuid PRIMARY KEY, org_id uuid, external_source text);
      CREATE TABLE social_wiring.atendimentos (lead_id uuid);
      CREATE FUNCTION social_wiring.spawn_funil_card() RETURNS trigger LANGUAGE plpgsql AS
        $f$ BEGIN INSERT INTO social_wiring.atendimentos VALUES (NEW.id); RETURN NEW; END $f$;""")
    c.exec(SQL)
    c.exec(SQL)  # idempotent
    yield c
    c.close()


@pytest.mark.parametrize("fonte,cards", [("'vista'", 0), ("'meta-lead-ads'", 1), ("NULL", 1)])
def test_only_a_vista_lead_opens_no_card(db, fonte, cards):
    lead = str(uuid.uuid4())
    db.exec(f"INSERT INTO social_wiring.leads VALUES ('{lead}', '{ORG}', {fonte})")
    assert len(db.query("SELECT 1 FROM social_wiring.atendimentos WHERE lead_id = $1", [lead])) == cards


def test_a_client_is_recorded_once_and_a_run_many_times(db):
    lido = f"INSERT INTO social_wiring.vista_leads_eventos (org_id, tipo, vista_codigo, resultado) VALUES ('{ORG}', 'cliente_lido', '1', 'importado')"
    db.exec(lido)
    with pytest.raises(PgliteError, match="uq_vista_leads_cliente_lido"):
        db.exec(lido)
    for _ in range(2):
        db.exec(f"INSERT INTO social_wiring.vista_leads_eventos (org_id, tipo) VALUES ('{ORG}', 'rodada')")


@pytest.mark.parametrize("sql,guarda", [
    ("INSERT INTO social_wiring.vista_leads_config (org_id, ativa) VALUES (gen_random_uuid(), true)", "vista_leads_config_desde"),
    ("INSERT INTO social_wiring.vista_leads_eventos (org_id, tipo) VALUES (gen_random_uuid(), 'cliente_lido')", "vista_leads_eventos_lido")])
def test_the_checks_refuse_a_half_formed_row(db, sql, guarda):
    with pytest.raises(PgliteError, match=guarda):
        db.exec(sql)
