"""Migration ``certidao_eventos`` on a REAL Postgres (PGlite): the permanent history of every certidão.

The rule under test (owner, 2026-12-21): whatever is done to a certidão stays traceable -- who, when, whose --
even after the 30-day purge removes the row. Skips (visibly) when node / PGlite is missing; CI sets
NOC_REQUIRE_REAL_PG=1.
"""
from __future__ import annotations

import uuid
from pathlib import Path

import pytest
from noctusai_lib.domain.fact_log import configs_in_migration, fact_log_migration
from noctusai_lib.testing.migrations import migration_path
from noctusai_lib.testing.pglite import PgliteClient, PgliteError, pglite_available

from app.modules.certidoes import historico

MIGRATION = migration_path(Path(__file__).resolve().parents[3], "certidao_eventos")
ORG = "00000000-0000-4000-8000-00000000000a"
MARINA = "00000000-0000-4000-8000-0000000000f1"
OUTRA = "00000000-0000-4000-8000-0000000000f2"
ANTIGA = "00000000-0000-4000-8000-0000000000c0"
ANTIGA_R = "00000000-0000-4000-8000-0000000000d0"

PRELUDE = f"""
CREATE SCHEMA IF NOT EXISTS social_wiring;
GRANT USAGE ON SCHEMA social_wiring TO service_role;
SET search_path = social_wiring, public;
CREATE TABLE social_wiring.certidao_consultas (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), org_id uuid NOT NULL,
  created_by uuid NOT NULL, tipo_documento text NOT NULL DEFAULT 'cpf', documento text, nome text NOT NULL,
  status text NOT NULL DEFAULT 'pendente', total_certidoes integer NOT NULL DEFAULT 1,
  concluidas integer NOT NULL DEFAULT 0, origem text NOT NULL DEFAULT 'automatica', cliente_id uuid, empresa_id uuid,
  atendimento_parte_id uuid, situacao_cadastral text, excluida_em timestamptz, excluida_por uuid,
  created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE social_wiring.certidao_resultados (id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  consulta_id uuid NOT NULL REFERENCES social_wiring.certidao_consultas(id) ON DELETE CASCADE, org_id uuid NOT NULL,
  tipo text NOT NULL, status text NOT NULL DEFAULT 'pendente', resultado text, numero text, emitida_em date,
  validade_ate date, arquivo_url text, arquivo_nome text, erro_mensagem text, pedido_numero text,
  confirmado_por uuid, confirmado_em timestamptz, analise_ia text, excluida_em timestamptz, excluida_por uuid,
  created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now());
INSERT INTO social_wiring.certidao_consultas (id, org_id, created_by, nome, documento)
  VALUES ('{ANTIGA}', '{ORG}', '{MARINA}', 'PESSOA ANTIGA', '111.111.111-11');
INSERT INTO social_wiring.certidao_resultados (id, consulta_id, org_id, tipo)
  VALUES ('{ANTIGA_R}', '{ANTIGA}', '{ORG}', 'cnd_federal');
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


def _emitir(db) -> tuple[str, str]:
    cid, rid = str(uuid.uuid4()), str(uuid.uuid4())
    db.exec(f"INSERT INTO social_wiring.certidao_consultas (id, org_id, created_by, nome, documento) "
            f"VALUES ('{cid}', '{ORG}', '{MARINA}', 'FULANO DE TAL', '222.222.222-22')")
    db.exec(f"INSERT INTO social_wiring.certidao_resultados (id, consulta_id, org_id, tipo) "
            f"VALUES ('{rid}', '{cid}', '{ORG}', 'cnd_federal')")
    return cid, rid


def _eventos(db, cid: str, tipo: str | None = None) -> list[dict]:
    rows = db.query(f"SELECT * FROM social_wiring.certidao_eventos WHERE consulta_id = '{cid}' "
                    "ORDER BY ocorrido_em, created_at")
    return [r for r in rows if tipo is None or r["tipo_evento"] == tipo]


def _set(campos: dict) -> str:
    return ", ".join(f"{k} = " + ("NULL" if v is None else f"'{v}'") for k, v in campos.items())


def test_render_e_o_do_seed():
    sql = MIGRATION.read_text(encoding="utf-8")
    assert configs_in_migration(sql) == [historico.EVENTOS_LOG]
    assert fact_log_migration(historico.EVENTOS_LOG, columns=historico.EVENTOS_COLUMNS, header=False) in sql


def test_criacao_grava_quem_e_de_quem(db):
    cid, rid = _emitir(db)
    [c] = _eventos(db, cid, "consulta_criada")
    assert (c["nome"], c["documento"], c["por"], c["ator"]) == ("FULANO DE TAL", "222.222.222-22", MARINA, "usuario")
    [r] = _eventos(db, cid, "certidao_criada")
    assert (r["resultado_id"], r["tipo_certidao"], r["nome"], r["por"]) == (rid, "cnd_federal", "FULANO DE TAL", MARINA)


def test_historico_sobrevive_ao_expurgo(db):
    """The incident: 30 days after a delete nobody could say whose certidão it was, nor who deleted it."""
    cid, rid = _emitir(db)
    for tabela, chave, valor in (("certidao_consultas", "id", cid), ("certidao_resultados", "consulta_id", cid)):
        db.exec(f"UPDATE social_wiring.{tabela} SET excluida_em = now(), excluida_por = '{OUTRA}' "
                f"WHERE {chave} = '{valor}'")
    db.exec(f"DELETE FROM social_wiring.certidao_resultados WHERE consulta_id = '{cid}'")
    db.exec(f"DELETE FROM social_wiring.certidao_consultas WHERE id = '{cid}'")
    assert db.query(f"SELECT 1 FROM social_wiring.certidao_consultas WHERE id = '{cid}'") == []

    [exc] = _eventos(db, cid, "consulta_excluida")
    assert (exc["por"], exc["nome"], exc["documento"]) == (OUTRA, "FULANO DE TAL", "222.222.222-22")
    [exp] = _eventos(db, cid, "consulta_expurgada")
    assert (exp["ator"], exp["por"], exp["nome"]) == ("sistema", None, "FULANO DE TAL")
    assert exp["dados"]["excluida_por"] == OUTRA and exp["dados"]["criada_por"] == MARINA
    [cert] = _eventos(db, cid, "certidao_expurgada")
    assert (cert["resultado_id"], cert["tipo_certidao"], cert["nome"]) == (rid, "cnd_federal", "FULANO DE TAL")


def test_exclusao_definitiva_direta_em_cascata_tambem_fica_gravada(db):
    cid, rid = _emitir(db)
    db.exec(f"DELETE FROM social_wiring.certidao_consultas WHERE id = '{cid}'")
    assert _eventos(db, cid, "consulta_expurgada")[0]["nome"] == "FULANO DE TAL"
    assert _eventos(db, cid, "certidao_expurgada")[0]["resultado_id"] == rid


@pytest.mark.parametrize("acao,evento", [("cancelar", "certidao_cancelada"), ("reprocessar", "certidao_reprocessada")])
def test_acao_do_usuario_diz_quem(db, acao, evento):
    cid, rid = _emitir(db)
    novo = {"cancelar": "erro", "reprocessar": "na_fila"}[acao]
    db.exec(f"UPDATE social_wiring.certidao_resultados SET status = '{novo}', "
            f"{_set(historico.campos_acao(acao, OUTRA))} WHERE id = '{rid}'")
    [e] = _eventos(db, cid, evento)
    assert (e["por"], e["ator"]) == (OUTRA, "usuario")
    assert e["dados"]["status"] == {"de": "pendente", "para": novo}

    # The next write is the background worker's: it must not be blamed on the last person.
    db.exec(f"UPDATE social_wiring.certidao_resultados SET status = 'processando' WHERE id = '{rid}'")
    [s] = _eventos(db, cid, "certidao_status_alterado")
    assert (s["por"], s["ator"]) == (None, "sistema")


def test_restaurar_diz_quem(db):
    cid, _ = _emitir(db)
    campos = {"excluida_em": None, "excluida_por": None, **historico.campos_acao("restaurar", OUTRA)}
    for tabela, chave in (("certidao_consultas", "id"), ("certidao_resultados", "consulta_id")):
        db.exec(f"UPDATE social_wiring.{tabela} SET excluida_em = now(), excluida_por = '{MARINA}' WHERE {chave} = '{cid}'")
        db.exec(f"UPDATE social_wiring.{tabela} SET {_set(campos)} WHERE {chave} = '{cid}'")
    assert [_eventos(db, cid, t)[0]["por"] for t in ("consulta_restaurada", "certidao_restaurada")] == [OUTRA, OUTRA]


def test_escrita_que_nao_muda_nada_relevante_nao_gera_evento(db):
    cid, rid = _emitir(db)
    antes = len(_eventos(db, cid))
    db.exec(f"UPDATE social_wiring.certidao_resultados SET analise_ia = 'x' WHERE id = '{rid}'")
    db.exec(f"UPDATE social_wiring.certidao_consultas SET concluidas = 1 WHERE id = '{cid}'")
    assert len(_eventos(db, cid)) == antes


def test_o_que_ja_existia_entra_uma_vez(db):
    rows = _eventos(db, ANTIGA)
    assert [(r["tipo_evento"], r["resultado_id"]) for r in rows if r["resultado_id"] is None] == [("estado_inicial", None)]
    assert [(r["tipo_evento"], r["resultado_id"]) for r in rows if r["resultado_id"]] == [("estado_inicial", ANTIGA_R)]
    assert all(r["ator"] == "sistema" and r["dados"]["importado"] is True for r in rows)


@pytest.mark.parametrize("sql", ["UPDATE social_wiring.certidao_eventos SET nome = 'outro'",
                                 "DELETE FROM social_wiring.certidao_eventos",
                                 "TRUNCATE social_wiring.certidao_eventos"])
def test_historico_nao_se_edita_nem_se_apaga(db, sql):
    _emitir(db)
    with pytest.raises(PgliteError, match="append-only"):
        db.exec(sql)


def test_acao_desconhecida_e_recusada():
    with pytest.raises(ValueError):
        historico.campos_acao("sumir", MARINA)
