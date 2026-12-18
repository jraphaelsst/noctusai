"""Migration ``documentos_caixa`` on a REAL Postgres (PGlite): the moves into the person box and the imóvel box.

One transaction writes the box row, marks the source row moved (soft-deleted, never removed) and appends the event;
running it again moves nothing; a duplicate is linked, not copied; an imóvel absent from the registry is refused; both
logs are append-only and the run log refuses nothing but negative counts (no staged gate, owner 2026-12-18). Skips (visibly) when node /
the PGlite install is missing -- a skip is not a pass (CI sets NOC_REQUIRE_REAL_PG=1).
"""
from __future__ import annotations

import uuid
from pathlib import Path

import pytest
from noctusai_lib.testing.migrations import migration_path
from noctusai_lib.testing.pglite import PgliteClient, PgliteError, pglite_available

MIGRATION = migration_path(Path(__file__).resolve().parents[3], "documentos_caixa")
ORG = "00000000-0000-4000-8000-00000000000a"
OUTRA_ORG = "00000000-0000-4000-8000-00000000000b"
PESSOA = "00000000-0000-4000-8000-0000000000c1"
ATEND = "00000000-0000-4000-8000-0000000000a1"
USER = "00000000-0000-4000-8000-0000000000f1"
IMOVEL = "ONE100"

PRELUDE = f"""
CREATE SCHEMA IF NOT EXISTS social_wiring;
GRANT USAGE ON SCHEMA social_wiring TO service_role;
CREATE OR REPLACE FUNCTION public.current_org_id_for(p_schema text) RETURNS uuid LANGUAGE sql STABLE AS $$ SELECT NULL::uuid $$;
SET search_path = social_wiring, public;
CREATE TABLE social_wiring.clientes (id uuid PRIMARY KEY, org_id uuid NOT NULL);
CREATE TABLE social_wiring.atendimentos (id uuid PRIMARY KEY, org_id uuid NOT NULL, cliente_id uuid);
CREATE TABLE social_wiring.cliente_documento_tipos (tipo_documento text PRIMARY KEY, categoria_lgpd text NOT NULL,
  retencao_dias integer, identidade boolean NOT NULL DEFAULT false, ativo boolean NOT NULL DEFAULT true, descricao text);
CREATE TABLE social_wiring.cliente_documentos (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), org_id uuid NOT NULL,
  cliente_id uuid NOT NULL REFERENCES social_wiring.clientes(id), storage_path text NOT NULL, nome_original text NOT NULL,
  mime_type text NOT NULL, tamanho_bytes bigint NOT NULL, tipo_documento text NOT NULL
  REFERENCES social_wiring.cliente_documento_tipos(tipo_documento), categoria_lgpd text NOT NULL, retencao_ate date,
  enviado_por uuid, deleted_at timestamptz, delete_motivo text, delete_solicitado_por uuid,
  created_at timestamptz NOT NULL DEFAULT now(), verificado boolean NOT NULL DEFAULT true,
  origem_entrada text NOT NULL DEFAULT 'upload' CHECK (origem_entrada IN ('upload', 'whatsapp')));
CREATE TABLE social_wiring.atendimento_documentos (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), org_id uuid NOT NULL,
  atendimento_id uuid NOT NULL REFERENCES social_wiring.atendimentos(id), storage_path text NOT NULL,
  nome_original text NOT NULL, mime_type text NOT NULL, tamanho_bytes bigint NOT NULL, tipo_documento text NOT NULL,
  categoria_lgpd text NOT NULL DEFAULT 'financeiro', retencao_ate date, enviado_por uuid, deleted_at timestamptz,
  delete_motivo text, delete_solicitado_por uuid, created_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE social_wiring.imovel_registry (org_id uuid NOT NULL, codigo_canonical text NOT NULL,
  PRIMARY KEY (org_id, codigo_canonical));
CREATE TABLE social_wiring.imovel_documentos (id uuid PRIMARY KEY DEFAULT gen_random_uuid(), org_id uuid NOT NULL,
  codigo text NOT NULL, storage_path text NOT NULL, nome_original text NOT NULL, mime_type text NOT NULL,
  tamanho_bytes bigint NOT NULL, tipo_documento text NOT NULL, retencao_ate date, enviado_por uuid,
  deleted_at timestamptz, delete_motivo text, delete_solicitado_por uuid, created_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY (org_id, codigo) REFERENCES social_wiring.imovel_registry (org_id, codigo_canonical));
INSERT INTO social_wiring.clientes VALUES ('{PESSOA}', '{ORG}');
INSERT INTO social_wiring.imovel_registry VALUES ('{ORG}', '{IMOVEL}');
INSERT INTO social_wiring.atendimentos VALUES ('{ATEND}', '{ORG}', '{PESSOA}');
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


def _legado(db, tipo: str = "extratos_fgts", path: str | None = None) -> str:
    did = str(uuid.uuid4())
    db.exec(f"INSERT INTO social_wiring.atendimento_documentos (id, org_id, atendimento_id, storage_path, nome_original, "
            f"mime_type, tamanho_bytes, tipo_documento) VALUES ('{did}', '{ORG}', '{ATEND}', "
            f"'{path or f'{ORG}/atendimentos/{ATEND}/{did}'}', 'arquivo.pdf', 'application/pdf', 10, '{tipo}')")
    return did


def _mover(db, origem: str, tipo: str = "extratos_fgts", destino: str | None = None) -> str:
    return db.rpc("documento_mover_para_pessoa", {
        "p_org": ORG, "p_origem": origem, "p_cliente": PESSOA, "p_tipo": tipo, "p_lote": None, "p_por": USER,
        "p_destino_existente": destino}).execute().data


def _da_pessoa(db, tipo: str = "foto_imovel") -> str:
    did = str(uuid.uuid4())
    db.exec(f"INSERT INTO social_wiring.cliente_documento_tipos (tipo_documento, categoria_lgpd) "
            f"VALUES ('{tipo}', 'imovel') ON CONFLICT DO NOTHING")
    db.exec(f"INSERT INTO social_wiring.cliente_documentos (id, org_id, cliente_id, storage_path, nome_original, "
            f"mime_type, tamanho_bytes, tipo_documento, categoria_lgpd, atendimento_origem_id) VALUES ('{did}', '{ORG}', "
            f"'{PESSOA}', '{ORG}/clientes/{PESSOA}/{did}', 'f.jpg', 'image/jpeg', 10, '{tipo}', 'imovel', '{ATEND}')")
    return did


def _para_imovel(db, tabela: str, origem: str, tipo: str, destino: str | None = None, codigo: str = IMOVEL) -> str:
    return db.rpc("documento_mover_para_imovel", {
        "p_org": ORG, "p_origem_tabela": tabela, "p_origem": origem, "p_codigo": codigo, "p_tipo": tipo,
        "p_lote": None, "p_por": USER, "p_destino_existente": destino}).execute().data


def test_person_tipos_are_registered(db) -> None:
    tipos = {r["tipo_documento"] for r in db.query("SELECT tipo_documento FROM social_wiring.cliente_documento_tipos")}
    assert {"extratos_fgts", "imposto_renda_com_recibo", "carteira_trabalho", "comprovante_residencia",
            "comprovante_residencia_1ano", "escritura_pacto", "registro_pacto"} <= tipos


def test_move_writes_person_row_marks_legacy_and_appends_event(db) -> None:
    origem = _legado(db)
    destino = _mover(db, origem)
    pessoa = db.query(f"SELECT * FROM social_wiring.cliente_documentos WHERE id = '{destino}'")[0]
    assert pessoa["cliente_id"] == PESSOA and pessoa["documento_origem_id"] == origem
    assert pessoa["atendimento_origem_id"] == ATEND and pessoa["origem_entrada"] == "movido"
    assert pessoa["storage_path"] == f"{ORG}/atendimentos/{ATEND}/{origem}"  # same object, no re-upload
    legado = db.query(f"SELECT * FROM social_wiring.atendimento_documentos WHERE id = '{origem}'")[0]
    assert legado["movido_para_documento_id"] == destino and legado["deleted_at"] is not None
    assert legado["delete_motivo"] == "movido_para_pessoa"
    eventos = db.query(f"SELECT * FROM social_wiring.documento_caixa_eventos WHERE origem_documento_id = '{origem}'")
    assert [(e["tipo_evento"], e["caixa"], e["duplicado"]) for e in eventos] == [("documento_movido", "pessoa", False)]


def test_move_is_idempotent(db) -> None:
    origem = _legado(db)
    primeiro = _mover(db, origem)
    assert _mover(db, origem) == primeiro
    n = db.query(f"SELECT count(*) AS n FROM social_wiring.cliente_documentos WHERE documento_origem_id = '{origem}'")
    assert n[0]["n"] == 1
    ev = db.query(f"SELECT count(*) AS n FROM social_wiring.documento_caixa_eventos WHERE origem_documento_id = '{origem}'")
    assert ev[0]["n"] == 1


def test_duplicate_is_linked_not_copied(db) -> None:
    primeiro = _mover(db, _legado(db, "carteira_trabalho"), "carteira_trabalho")
    origem = _legado(db, "carteira_trabalho")
    assert _mover(db, origem, "carteira_trabalho", destino=primeiro) == primeiro
    ev = db.query(f"SELECT duplicado FROM social_wiring.documento_caixa_eventos WHERE origem_documento_id = '{origem}'")
    assert ev == [{"duplicado": True}]


def test_other_org_document_is_refused(db) -> None:
    origem = _legado(db)
    with pytest.raises(PgliteError):
        db.rpc("documento_mover_para_pessoa", {"p_org": OUTRA_ORG, "p_origem": origem, "p_cliente": PESSOA,
                                                "p_tipo": "extratos_fgts", "p_lote": None, "p_por": USER,
                                                "p_destino_existente": None}).execute()


def test_the_logs_are_the_seed_fact_log_render() -> None:
    from noctusai_lib.domain.fact_log import fact_log_migration

    from app.services import documento_caixas as d

    sql = MIGRATION.read_text(encoding="utf-8")
    assert fact_log_migration(d.EVENTOS_LOG, columns=d.EVENTOS_COLUMNS, header=False) in sql
    assert fact_log_migration(d.LOTES_LOG, columns=d.LOTES_COLUMNS, header=False) in sql


def test_a_person_row_moves_to_the_imovel_in_one_transaction(db) -> None:
    origem = _da_pessoa(db)
    destino = _para_imovel(db, "cliente_documentos", origem, "foto_imovel")
    imovel = db.query(f"SELECT * FROM social_wiring.imovel_documentos WHERE id = '{destino}'")[0]
    assert (imovel["codigo"], imovel["documento_origem_id"], imovel["origem_tabela"], imovel["atendimento_origem_id"]) == (
        IMOVEL, origem, "cliente_documentos", ATEND)
    assert imovel["storage_path"] == f"{ORG}/clientes/{PESSOA}/{origem}"  # same object, no re-upload
    fonte = db.query(f"SELECT * FROM social_wiring.cliente_documentos WHERE id = '{origem}'")[0]
    assert fonte["movido_para_imovel_documento_id"] == destino and fonte["deleted_at"] is not None
    assert fonte["delete_motivo"] == "movido_para_imovel"
    ev = db.query(f"SELECT * FROM social_wiring.documento_caixa_eventos WHERE origem_documento_id = '{origem}'")
    assert [(e["caixa"], e["imovel_codigo"], e["cliente_id"], e["duplicado"]) for e in ev] == [
        ("imovel", IMOVEL, PESSOA, False)]
    assert _para_imovel(db, "cliente_documentos", origem, "foto_imovel") == destino  # idempotent
    n = db.query(f"SELECT count(*) AS n FROM social_wiring.imovel_documentos WHERE documento_origem_id = '{origem}'")
    assert n[0]["n"] == 1


def test_a_deal_row_moves_to_the_imovel_and_a_duplicate_is_linked(db) -> None:
    primeiro = _para_imovel(db, "atendimento_documentos", _legado(db, "matricula"), "matricula")
    origem = _legado(db, "matricula")
    assert _para_imovel(db, "atendimento_documentos", origem, "matricula", destino=primeiro) == primeiro
    fonte = db.query(f"SELECT * FROM social_wiring.atendimento_documentos WHERE id = '{origem}'")[0]
    assert fonte["movido_para_imovel_documento_id"] == primeiro and fonte["delete_motivo"] == "movido_para_imovel"
    ev = db.query(f"SELECT duplicado FROM social_wiring.documento_caixa_eventos WHERE origem_documento_id = '{origem}'")
    assert ev == [{"duplicado": True}]


@pytest.mark.parametrize("caso", ["imovel_fora_do_cadastro", "tabela_desconhecida", "outra_org"])
def test_an_imovel_move_outside_the_rules_is_refused(db, caso) -> None:
    origem = _legado(db, "matricula")
    params = {"p_org": ORG, "p_origem_tabela": "atendimento_documentos", "p_origem": origem, "p_codigo": IMOVEL,
              "p_tipo": "matricula", "p_lote": None, "p_por": USER, "p_destino_existente": None}
    params |= {"imovel_fora_do_cadastro": {"p_codigo": "ONE999"}, "tabela_desconhecida": {"p_origem_tabela": "clientes"},
               "outra_org": {"p_org": OUTRA_ORG}}[caso]
    with pytest.raises(PgliteError):
        db.rpc("documento_mover_para_imovel", params).execute()
    fonte = db.query(f"SELECT deleted_at, movido_para_imovel_documento_id AS m "
                     f"FROM social_wiring.atendimento_documentos WHERE id = '{origem}'")[0]
    assert fonte == {"deleted_at": None, "m": None}


def test_event_log_is_append_only(db) -> None:
    _mover(db, _legado(db))  # at least one event row (tests may run in any order)
    db.exec(f"INSERT INTO social_wiring.documento_caixa_lotes (org_id, pessoas, documentos_movidos) "
            f"VALUES ('{ORG}', 1, 1)")
    with pytest.raises(PgliteError):
        db.exec("UPDATE social_wiring.documento_caixa_eventos SET caixa = 'imovel'")
    with pytest.raises(PgliteError):
        db.exec("DELETE FROM social_wiring.documento_caixa_lotes")


def test_the_run_log_refuses_nothing_but_negative_counts(db) -> None:
    """No staged gate (owner 2026-12-18): any run is recorded -- people, imóveis or todos -- as telemetry."""
    db.exec(f"INSERT INTO social_wiring.documento_caixa_lotes (org_id, todos, pessoas, documentos_movidos, sem_imovel) "
            f"VALUES ('{ORG}', true, 0, 0, 2)")
    db.exec(f"INSERT INTO social_wiring.documento_caixa_lotes (org_id, imovel_codigos, pessoas, documentos_movidos) "
            f"VALUES ('{ORG}', ARRAY['{IMOVEL}'], 1, 3)")
    colunas = {r["column_name"] for r in db.query(
        "SELECT column_name FROM information_schema.columns WHERE table_schema = 'social_wiring' "
        "AND table_name = 'documento_caixa_lotes'")}
    assert "etapa" not in colunas
    with pytest.raises(PgliteError):
        db.exec(f"INSERT INTO social_wiring.documento_caixa_lotes (org_id, pessoas, documentos_movidos, sem_imovel) "
                f"VALUES ('{ORG}', 1, 0, -1)")
