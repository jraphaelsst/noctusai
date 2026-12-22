"""Migration ``registros_excluidos`` on a REAL Postgres (PGlite): what is deleted stays on record.

The rule under test (owner, 2026-12-21): everything done on the platform stays traceable. Deleting a person took
their sales, documents and access logs with it and left nothing. Skips (visibly) when node / PGlite is missing; CI
sets NOC_REQUIRE_REAL_PG=1.
"""
from __future__ import annotations

import uuid
from pathlib import Path

import pytest
from noctusai_lib.domain.fact_log import configs_in_migration, fact_log_migration
from noctusai_lib.testing.migrations import migration_path
from noctusai_lib.testing.pglite import PgliteClient, PgliteError, pglite_available

from app.modules import historico_exclusoes as h

MIGRATION = migration_path(Path(__file__).resolve().parents[2], "registros_excluidos")
ORG = "00000000-0000-4000-8000-00000000000a"

# A slice of the real schema: a person, their sale (cascade), a document and its access log (cascade), a company
# whose sócio history pointed at it with RESTRICT, and a swap asset whose history was erased by CASCADE.
PRELUDE = """
CREATE SCHEMA IF NOT EXISTS social_wiring;
GRANT USAGE ON SCHEMA social_wiring TO service_role;
SET search_path = social_wiring, public;
CREATE TABLE social_wiring.clientes (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), org_id uuid NOT NULL,
  nome text NOT NULL, cpf text);
CREATE TABLE social_wiring.atendimentos (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), org_id uuid NOT NULL,
  cliente_id uuid REFERENCES social_wiring.clientes(id) ON DELETE CASCADE, etapa text);
CREATE TABLE social_wiring.atendimento_negociacao (org_id uuid NOT NULL,
  atendimento_id uuid PRIMARY KEY REFERENCES social_wiring.atendimentos(id) ON DELETE CASCADE, valor numeric);
CREATE TABLE social_wiring.cliente_documentos (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), org_id uuid NOT NULL,
  cliente_id uuid NOT NULL REFERENCES social_wiring.clientes(id) ON DELETE CASCADE, storage_path text);
CREATE TABLE social_wiring.cliente_documento_acessos (id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id uuid NOT NULL, documento_id uuid NOT NULL REFERENCES social_wiring.cliente_documentos(id) ON DELETE CASCADE,
  usuario_id uuid);
CREATE TABLE social_wiring.empresas (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), org_id uuid NOT NULL,
  razao_social text);
CREATE TABLE social_wiring.empresa_eventos (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), org_id uuid NOT NULL,
  empresa_id uuid NOT NULL REFERENCES social_wiring.empresas (id) ON DELETE RESTRICT,
  cliente_id uuid REFERENCES social_wiring.clientes (id) ON DELETE RESTRICT, evento text NOT NULL);
CREATE TABLE social_wiring.permuta_ativos (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), org_id uuid NOT NULL);
CREATE TABLE social_wiring.permuta_qualificacoes (id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id uuid NOT NULL, ativo_id uuid NOT NULL REFERENCES social_wiring.permuta_ativos(id) ON DELETE CASCADE);
CREATE TABLE social_wiring.permuta_qualificacao_eventos (id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id uuid NOT NULL,
  qualificacao_id uuid NOT NULL REFERENCES social_wiring.permuta_qualificacoes(id) ON DELETE CASCADE);
"""


@pytest.fixture(scope="module")
def db():
    if not pglite_available():
        pytest.skip("PGlite unavailable (needs `node` and mcp/noctusai/node/node_modules)")
    client = PgliteClient("social_wiring")
    client.exec(PRELUDE)
    sql = MIGRATION.read_text(encoding="utf-8")
    client.exec(sql)
    client.exec(sql)  # idempotent
    yield client
    client.close()


def _ins(db, tabela: str, **cols) -> str:
    rid = cols.pop("id", None) or str(uuid.uuid4())
    cols = {"id": rid, "org_id": ORG, **cols}
    nomes = ", ".join(cols)
    valores = ", ".join(f"'{v}'" for v in cols.values())
    db.exec(f"INSERT INTO social_wiring.{tabela} ({nomes}) VALUES ({valores})")
    return rid


def _pessoa_com_venda(db) -> dict:
    c = _ins(db, "clientes", nome="FULANO DE TAL", cpf="222.222.222-22")
    a = _ins(db, "atendimentos", cliente_id=c, etapa="proposta")
    db.exec(f"INSERT INTO social_wiring.atendimento_negociacao (org_id, atendimento_id, valor) "
            f"VALUES ('{ORG}', '{a}', 950000)")
    d = _ins(db, "cliente_documentos", cliente_id=c, storage_path="org/rg.pdf")
    x = _ins(db, "cliente_documento_acessos", documento_id=d, usuario_id=str(uuid.uuid4()))
    return {"cliente": c, "atendimento": a, "documento": d, "acesso": x}


def _excluidos(db, **filtro) -> list[dict]:
    where = " AND ".join(f"{k} = '{v}'" for k, v in filtro.items())
    return db.query(f"SELECT * FROM social_wiring.registros_excluidos WHERE {where} ORDER BY excluido_em, created_at")


def test_render_e_o_do_seed():
    sql = MIGRATION.read_text(encoding="utf-8")
    assert configs_in_migration(sql) == [h.EXCLUSOES_LOG]
    assert fact_log_migration(h.EXCLUSOES_LOG, columns=h.EXCLUSOES_COLUMNS, header=False) in sql
    for tabela in h.TABELAS:
        assert f"'{tabela}'" in sql
    for _, fk in h.FKS_DE_HISTORICO:
        assert f"DROP CONSTRAINT IF EXISTS {fk};" in sql


def test_excluir_pessoa_guarda_tudo_que_era_dela(db):
    """The incident: a deleted person took their sale, papers and access log with them, and nothing was left."""
    p = _pessoa_com_venda(db)
    db.exec(f"DELETE FROM social_wiring.clientes WHERE id = '{p['cliente']}'")
    assert db.query(f"SELECT 1 FROM social_wiring.atendimentos WHERE id = '{p['atendimento']}'") == []

    por_tabela = {r["tabela"]: r for r in _excluidos(db, org_id=ORG, cliente_id=p["cliente"])}
    assert set(por_tabela) == {"clientes", "atendimentos", "cliente_documentos"}
    assert por_tabela["clientes"]["dados"]["cpf"] == "222.222.222-22"
    assert por_tabela["clientes"]["registro_id"] == p["cliente"]
    assert por_tabela["atendimentos"]["dados"]["etapa"] == "proposta"

    [neg] = _excluidos(db, tabela="atendimento_negociacao", atendimento_id=p["atendimento"])
    assert (neg["registro_id"], float(neg["dados"]["valor"])) == (None, 950000.0)
    [acesso] = _excluidos(db, tabela="cliente_documento_acessos", registro_id=p["acesso"])
    assert acesso["dados"]["documento_id"] == p["documento"]


def test_empresa_com_historico_de_socio_pode_ser_excluida(db):
    """RESTRICT on the sócio history refused deleting the company (and the person) at all."""
    c = _ins(db, "clientes", nome="SOCIO")
    e = _ins(db, "empresas", razao_social="ACME LTDA")
    _ins(db, "empresa_eventos", empresa_id=e, cliente_id=c, evento="socio_vinculado")
    db.exec(f"DELETE FROM social_wiring.empresas WHERE id = '{e}'")
    db.exec(f"DELETE FROM social_wiring.clientes WHERE id = '{c}'")
    assert len(db.query(f"SELECT 1 FROM social_wiring.empresa_eventos WHERE empresa_id = '{e}'")) == 1
    [emp] = _excluidos(db, tabela="empresas", empresa_id=e)
    assert emp["dados"]["razao_social"] == "ACME LTDA"


def test_historico_da_permuta_sobrevive(db):
    a = _ins(db, "permuta_ativos")
    q = _ins(db, "permuta_qualificacoes", ativo_id=a)
    _ins(db, "permuta_qualificacao_eventos", qualificacao_id=q)
    db.exec(f"DELETE FROM social_wiring.permuta_ativos WHERE id = '{a}'")
    assert len(db.query(f"SELECT 1 FROM social_wiring.permuta_qualificacao_eventos WHERE qualificacao_id = '{q}'")) == 1
    assert [r["tabela"] for r in _excluidos(db, registro_id=q)] == ["permuta_qualificacoes"]


def test_apagar_a_pedido_lgpd_e_o_unico_caminho(db):
    p = _pessoa_com_venda(db)
    db.exec(f"DELETE FROM social_wiring.clientes WHERE id = '{p['cliente']}'")
    [r] = db.query(
        f"SELECT social_wiring.registros_excluidos_erase_subject('{ORG}', "
        f"'{{\"cliente_id\": \"{p['cliente']}\"}}'::jsonb, 'pedido do titular') AS r"
    )
    assert r["r"]["status"] == "ok" and r["r"]["deleted"] == 3
    assert _excluidos(db, cliente_id=p["cliente"]) == []


@pytest.mark.parametrize("sql", ["UPDATE social_wiring.registros_excluidos SET tabela = 'outra'",
                                 "DELETE FROM social_wiring.registros_excluidos",
                                 "TRUNCATE social_wiring.registros_excluidos"])
def test_registro_nao_se_edita_nem_se_apaga(db, sql):
    c = _ins(db, "clientes", nome="QUALQUER")
    db.exec(f"DELETE FROM social_wiring.clientes WHERE id = '{c}'")
    with pytest.raises(PgliteError, match="append-only"):
        db.exec(sql)


@pytest.mark.parametrize("coluna", ["empresa_id", "cliente_id"])
def test_evento_de_socio_ainda_exige_empresa_e_pessoa_que_existem(db, coluna):
    """The dropped keys also refused an event about nobody; the insert trigger keeps that."""
    e = _ins(db, "empresas", razao_social="BETA LTDA")
    c = _ins(db, "clientes", nome="SOCIA")
    cols = {"empresa_id": e, "cliente_id": c, coluna: str(uuid.uuid4())}
    with pytest.raises(PgliteError, match="does not exist"):
        _ins(db, "empresa_eventos", evento="socio_vinculado", **cols)
