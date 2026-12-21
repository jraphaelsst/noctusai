"""Migrations `outbox` and `vista_saida`: rendered, not hand-written, and the capture trigger proven on a REAL Postgres (PGlite)."""
from __future__ import annotations

import re
import uuid
from pathlib import Path

import pytest
from noctusai_lib.domain.fact_log import configs_in_migration, fact_log_migration
from noctusai_lib.testing.migrations import migration_path
from noctusai_lib.testing.organs import assert_organ_migration_current
from noctusai_lib.testing.pglite import PgliteClient, PgliteError, pglite_available

from app.modules.leads.services.vista_clientes_sync import CAMPOS_EXPORTAVEIS
from app.modules.vista_saida import registro

PRODUTO = Path(__file__).resolve().parents[4]
MIGRATION = migration_path(PRODUTO / "backend", "vista_saida")
SQL = MIGRATION.read_text(encoding="utf-8")
SQL_VALIDACAO = migration_path(PRODUTO / "backend", "vista_saida_validacao").read_text(encoding="utf-8")
ORG, OUTRA = str(uuid.uuid4()), str(uuid.uuid4())
COM_16, SEM_16 = str(uuid.uuid4()), str(uuid.uuid4())
COLUNAS = list(CAMPOS_EXPORTAVEIS)


def test_the_outbox_migration_is_the_current_organ_render():
    assert_organ_migration_current(PRODUTO, "outbox", schema="social_wiring")


def test_the_fact_log_is_the_seed_render():
    assert fact_log_migration(registro.EVENTOS_LOG, columns=registro.EVENTOS_COLUMNS, header=False) in SQL
    assert configs_in_migration(SQL) == [registro.EVENTOS_LOG]
    assert fact_log_migration(registro.VERIFICACOES_LOG, columns=registro.VERIFICACOES_COLUMNS, constraints=registro.VERIFICACOES_CONSTRAINTS, header=False) in SQL_VALIDACAO
    assert configs_in_migration(SQL_VALIDACAO) == [registro.VERIFICACOES_LOG]


def test_the_trigger_watches_exactly_the_outbound_allowlist():
    assert re.findall(r"OLD\.(\w+) IS DISTINCT FROM NEW\.\1", SQL) == COLUNAS
    [lista] = re.findall(r"unnest\(ARRAY\[(.*?)\]::text\[\]\)", SQL)
    assert re.findall(r"'(\w+)'", lista) == COLUNAS


def test_every_outcome_and_state_the_code_writes_is_allowed_by_the_database():
    for valores, sql in ((registro.MODOS, SQL), (registro.RESULTADOS, SQL_VALIDACAO), (registro.PORTAS, SQL_VALIDACAO), (registro.POLITICAS_CORRETOR, SQL_VALIDACAO)):
        assert ", ".join(f"'{v}'" for v in valores) in sql
    assert set(registro.INCOMPLETOS) <= set(registro.RESULTADOS)
    assert {registro.EV_MODO, registro.EV_DIVERGENCIA, registro.EV_DECISAO, registro.EV_REENVIO, registro.EV_VINCULO, registro.EV_VINCULO_CONFLITO} == set(
        re.findall(r"'(\w+)'", registro.EVENTOS_COLUMNS[0]))


@pytest.fixture(scope="module")
def db():
    if not pglite_available():
        pytest.skip("PGlite unavailable (needs `node` and mcp/noctusai/node/node_modules)")
    c = PgliteClient("social_wiring")
    c.exec(f"""CREATE SCHEMA IF NOT EXISTS social_wiring; GRANT USAGE ON SCHEMA social_wiring TO service_role;
      CREATE TABLE social_wiring.clientes (id uuid PRIMARY KEY, org_id uuid NOT NULL, cpf text, updated_at timestamptz DEFAULT now(),
        {", ".join(f"{n} {'date' if n == 'data_nascimento' else 'text'}" for n in COLUNAS)});
      CREATE TABLE social_wiring.vista_cliente_links (id uuid DEFAULT gen_random_uuid(), org_id uuid, cliente_id uuid, vista_codigo text);
      CREATE TABLE social_wiring.lead_corretores (id uuid DEFAULT gen_random_uuid(), org_id uuid, vista_codigo text);
      INSERT INTO social_wiring.lead_corretores (org_id, vista_codigo) VALUES ('{COM_16}', '16'), ('{COM_16}', '17'), ('{SEM_16}', '17');""")
    for sql in (SQL, SQL_VALIDACAO):
        c.exec(sql)
        c.exec(sql)  # idempotent
    yield c
    c.close()


def _cliente(db, org=ORG, *, ligado=True, modo="ligada") -> str:
    cid = str(uuid.uuid4())
    db.exec(f"INSERT INTO social_wiring.clientes (id, org_id, profissao, celular) VALUES ('{cid}', '{org}', 'A', '1');"
            f"INSERT INTO social_wiring.vista_saida_config (org_id, modo) VALUES ('{org}', '{modo}') ON CONFLICT (org_id) DO UPDATE SET modo = '{modo}';")
    if ligado:
        db.exec(f"INSERT INTO social_wiring.vista_cliente_links (org_id, cliente_id, vista_codigo) VALUES ('{org}', '{cid}', '1')")
    return cid


def _marcas(db, cid) -> list[dict]:
    return db.query("SELECT modo, campos, antes, automatico FROM social_wiring.vista_saida_mudancas WHERE cliente_id = $1 ORDER BY created_at", [cid])


def test_an_edit_from_anywhere_is_captured_with_what_was_there_before(db):
    cid = _cliente(db)
    db.exec(f"UPDATE social_wiring.clientes SET profissao = 'B', celular = NULL, updated_at = now() + interval '1 s' WHERE id = '{cid}'")
    [m] = _marcas(db, cid)
    assert (m["modo"], sorted(m["campos"]), m["antes"], m["automatico"]) == ("ligada", ["celular", "profissao"], {"celular": "1", "profissao": "A"}, False)


def test_a_write_that_does_not_stamp_updated_at_is_marked_automatic(db):
    cid = _cliente(db)
    db.exec(f"UPDATE social_wiring.clientes SET email = 'x' WHERE id = '{cid}'")
    assert [m["automatico"] for m in _marcas(db, cid)] == [True]


@pytest.mark.parametrize("sql", ["cpf = '1'", "profissao = 'A'", "updated_at = now() + interval '1 s'"])
def test_identity_and_unchanged_values_are_not_captured(db, sql):
    cid = _cliente(db)
    db.exec(f"UPDATE social_wiring.clientes SET {sql} WHERE id = '{cid}'")
    assert _marcas(db, cid) == []


def test_off_or_unlinked_captures_nothing(db):
    org = str(uuid.uuid4())
    off, solto = _cliente(db, org, modo="desligada"), _cliente(db, OUTRA, ligado=False)
    db.exec(f"UPDATE social_wiring.clientes SET profissao = 'B' WHERE id IN ('{off}', '{solto}')")
    assert _marcas(db, off) == [] and _marcas(db, solto) == []


def test_a_closed_capture_may_not_keep_the_old_values(db):
    cid = _cliente(db)
    db.exec(f"UPDATE social_wiring.clientes SET profissao = 'B' WHERE id = '{cid}'")
    with pytest.raises(PgliteError, match="vista_saida_mudancas_fechada"):
        db.exec(f"UPDATE social_wiring.vista_saida_mudancas SET processada_em = now(), resultado = 'enfileirada' WHERE cliente_id = '{cid}'")
    db.exec(f"UPDATE social_wiring.vista_saida_mudancas SET processada_em = now(), resultado = 'enfileirada', antes = '{{}}' WHERE cliente_id = '{cid}'")


def test_a_lead_is_captured_once_and_a_client_takes_its_captures_along_when_deleted(db):
    lead = str(uuid.uuid4())
    ins = f"INSERT INTO social_wiring.vista_saida_mudancas (org_id, tipo, lead_id, modo) VALUES ('{ORG}', 'lead', '{lead}', 'ligada')"
    db.exec(ins)
    with pytest.raises(PgliteError, match="uq_vista_saida_mudancas_lead"):
        db.exec(ins)
    cid = _cliente(db)
    db.exec(f"UPDATE social_wiring.clientes SET profissao = 'B' WHERE id = '{cid}'; DELETE FROM social_wiring.clientes WHERE id = '{cid}'")
    assert _marcas(db, cid) == []


def test_the_validation_migration_sets_the_default_broker_and_turns_nothing_on(db):
    linhas = db.query("SELECT org_id::text AS org, modo, corretor_padrao_vista AS c, corretor_existente AS e FROM social_wiring.vista_saida_config "
                      "WHERE org_id IN ($1, $2)", [COM_16, SEM_16])
    assert linhas == [{"org": COM_16, "modo": "desligada", "c": "16", "e": "manter"}]


@pytest.mark.parametrize("sql, guarda", [
    (f"INSERT INTO social_wiring.vista_saida_config (org_id, corretor_existente) VALUES ('{uuid.uuid4()}', 'trocar')", "vista_saida_config_corretor_existente"),
    (f"INSERT INTO social_wiring.vista_saida_mudancas (org_id, tipo, lead_id, modo, porta) VALUES ('{ORG}', 'lead', '{uuid.uuid4()}', 'simulacao', 'portal')",
     "vista_saida_mudancas_porta"),
    (f"INSERT INTO social_wiring.vista_saida_verificacoes (org_id, momento, resultado) VALUES ('{ORG}', 'comparacao', 'encontrado')", "vista_saida_verificacoes_alvo"),
    (f"INSERT INTO social_wiring.vista_saida_verificacoes (org_id, momento, resultado, motivo) VALUES ('{ORG}', 'entrega', 'falhou', 'O telefone 11 9')",
     "vista_saida_verificacoes_motivo"),
])
def test_the_validation_guards_refuse(db, sql, guarda):
    with pytest.raises(PgliteError, match=guarda):
        db.exec(sql)


def test_what_was_found_in_vista_is_never_rewritten(db):
    db.exec(f"INSERT INTO social_wiring.vista_saida_verificacoes (org_id, momento, resultado) VALUES ('{ORG}', 'entrega', 'criado')")
    with pytest.raises(PgliteError, match="append-only"):
        db.exec("UPDATE social_wiring.vista_saida_verificacoes SET resultado = 'falhou'")
