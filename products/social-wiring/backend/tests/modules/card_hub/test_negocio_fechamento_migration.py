"""Migration ``negocio_fechamento`` on a REAL Postgres (PGlite): the closure rule, the distrato's money, the estorno, the
contract-signature trigger, the backfill, append-only and the metrics projection.

A mock cannot show any of it: the closure is DERIVED inside the same transaction as the fact that triggers it, and that is
SQL. The prelude creates only the columns the migration reads. Skips (visibly) when node / the PGlite install is missing —
a skip is not a pass (CI sets NOC_REQUIRE_REAL_PG=1).
"""
from __future__ import annotations

import uuid
from pathlib import Path

import pytest
from noctusai_lib.testing.migrations import migration_path
from noctusai_lib.testing.pglite import PgliteClient, PgliteError, pglite_available

MIGRATION = migration_path(Path(__file__).resolve().parents[3], "negocio_fechamento")
ORG = "00000000-0000-4000-8000-00000000000a"
USER = "00000000-0000-4000-8000-0000000000a1"
CORRETOR = "00000000-0000-4000-8000-0000000000c1"
CONTRATO_ANTIGO = "00000000-0000-4000-8000-0000000000e1"
ATEND_ANTIGO = "00000000-0000-4000-8000-0000000000b0"

PRELUDE = f"""
CREATE SCHEMA IF NOT EXISTS social_wiring;
GRANT USAGE ON SCHEMA social_wiring TO service_role;
SET search_path = social_wiring, public;
CREATE TABLE social_wiring.leads (id uuid PRIMARY KEY, corretor_id uuid);
CREATE TABLE social_wiring.atendimentos (id uuid PRIMARY KEY, org_id uuid NOT NULL, cliente_id uuid, lead_id uuid);
CREATE TABLE social_wiring.cliente_membros (cliente_id uuid, lead_corretor_id uuid, org_id uuid, created_at timestamptz DEFAULT now());
CREATE TABLE social_wiring.atendimento_negociacao (atendimento_id uuid PRIMARY KEY, org_id uuid NOT NULL, valor_negociado numeric(14,2));
CREATE TABLE social_wiring.atendimento_negociacao_parcelas (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), org_id uuid NOT NULL, atendimento_id uuid NOT NULL, tipo text NOT NULL,
  valor numeric(14,2) NOT NULL, ordem integer NOT NULL DEFAULT 0, created_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE social_wiring.atendimento_contratos (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), org_id uuid NOT NULL, atendimento_id uuid NOT NULL,
  modelo text NOT NULL DEFAULT 'compra_venda', status text NOT NULL DEFAULT 'rascunho', status_em timestamptz, status_por uuid,
  deleted_at timestamptz, created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz);
CREATE TABLE social_wiring.atendimento_documentos (id uuid PRIMARY KEY, org_id uuid NOT NULL, atendimento_id uuid NOT NULL,
  deleted_at timestamptz);
CREATE TABLE social_wiring.atendimento_propostas (id uuid PRIMARY KEY, org_id uuid NOT NULL, atendimento_id uuid NOT NULL,
  status text NOT NULL, aceita_em timestamptz, created_at timestamptz NOT NULL DEFAULT now());
INSERT INTO social_wiring.atendimentos VALUES ('{ATEND_ANTIGO}', '{ORG}', NULL, NULL);
INSERT INTO social_wiring.atendimento_contratos (id, org_id, atendimento_id, status, status_em)
  VALUES ('{CONTRATO_ANTIGO}', '{ORG}', '{ATEND_ANTIGO}', 'assinado', '2026-01-05 10:00+00');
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


def _deal(db, *, sinais=(10000,), valor=500000, cliente=None, lead=None) -> tuple[str, list[str]]:
    aid = str(uuid.uuid4())
    db.exec(f"INSERT INTO social_wiring.atendimentos VALUES ('{aid}', '{ORG}', "
            f"{repr(cliente) if cliente else 'NULL'}, {repr(lead) if lead else 'NULL'});"
            f"INSERT INTO social_wiring.atendimento_negociacao VALUES ('{aid}', '{ORG}', {valor});")
    ids = []
    for i, v in enumerate(sinais):
        pid = str(uuid.uuid4())
        db.exec(f"INSERT INTO social_wiring.atendimento_negociacao_parcelas (id, org_id, atendimento_id, tipo, valor, ordem) "
                f"VALUES ('{pid}', '{ORG}', '{aid}', 'sinal', {v}, {i})")
        ids.append(pid)
    return aid, ids


def _contrato(db, aid, *, modelo="compra_venda", status="rascunho") -> str:
    cid = str(uuid.uuid4())
    db.exec(f"INSERT INTO social_wiring.atendimento_contratos (id, org_id, atendimento_id, modelo, status, status_por) "
            f"VALUES ('{cid}', '{ORG}', '{aid}', '{modelo}', '{status}', '{USER}')")
    return cid


def _assinar(db, cid):
    db.exec(f"UPDATE social_wiring.atendimento_contratos SET status = 'assinado', status_em = now(), status_por = '{USER}' "
            f"WHERE id = '{cid}'")


def _confirmar(db, aid, pid, valor=None, comprovante=None):
    return db.rpc("negocio_sinal_confirmar", {
        "p_org": ORG, "p_atendimento": aid, "p_parcela": pid, "p_valor": valor, "p_pago_em": "2026-12-01",
        "p_comprovante": comprovante, "p_por": USER}).execute().data


def _estornar(db, aid, evento_id, motivo="pix devolvido"):
    return db.rpc("negocio_sinal_estornar", {
        "p_org": ORG, "p_atendimento": aid, "p_evento": evento_id, "p_motivo": motivo, "p_por": USER}).execute().data


def _distratar(db, aid, parte):
    return db.rpc("negocio_distratar", {
        "p_org": ORG, "p_atendimento": aid, "p_parte": parte, "p_motivo": "desistiu", "p_por": USER}).execute().data


def _tipos(db, aid) -> list[str]:
    # PGlite's clock has millisecond precision, so an estorno and the reversal it causes can carry the same `quando`; the table is
    # append-only, so `ctid` is the insertion order.
    rows = db.query("SELECT tipo FROM social_wiring.atendimento_negocio_eventos WHERE atendimento_id = $1 ORDER BY quando, ctid",
                    [aid])
    return [r["tipo"] for r in rows]


def _codigo(exc: pytest.ExceptionInfo) -> str:
    return str(exc.value).split("negocio:")[1].split()[0].strip("\"'")


def test_backfill_records_the_contracts_already_signed_once(db):
    rows = db.query("SELECT origem, quando FROM social_wiring.atendimento_negocio_eventos WHERE contrato_id = $1",
                    [CONTRATO_ANTIGO])
    assert len(rows) == 1  # applied twice, written once
    assert rows[0]["origem"] == "backfill"
    # no closure is backfilled: no sinal was ever confirmed
    assert _tipos(db, ATEND_ANTIGO) == ["contrato_assinado"]


def test_signature_alone_does_not_close_and_sinal_alone_does_not_close(db):
    aid, (pid,) = _deal(db)
    estado = _confirmar(db, aid, pid)
    assert estado["fechado"] is False and estado["sinais_confirmados"] == 1
    aid2, _ = _deal(db)
    _assinar(db, _contrato(db, aid2))
    assert _tipos(db, aid2) == ["contrato_assinado"]


def test_both_facts_close_the_deal_in_the_signing_transaction(db):
    aid, (pid,) = _deal(db, valor=480000)
    _confirmar(db, aid, pid)
    cid = _contrato(db, aid)
    _assinar(db, cid)
    rows = db.query("SELECT tipo, origem, valor::float AS valor FROM social_wiring.atendimento_negocio_eventos "
                    "WHERE atendimento_id = $1 AND tipo = 'negocio_fechado'", [aid])
    assert rows == [{"tipo": "negocio_fechado", "origem": "derivado", "valor": 480000.0}]
    estado = db.rpc("negocio_estado", {"p_org": ORG, "p_atendimento": aid}).execute().data
    assert estado["fechado"] is True and estado["contrato_assinado"]["contrato_id"] == cid
    # signing again (assinado -> assinado) writes nothing; a second closure never follows the first
    _assinar(db, cid)
    assert _tipos(db, aid).count("contrato_assinado") == 1
    assert _tipos(db, aid).count("negocio_fechado") == 1


def test_every_sinal_parcela_must_be_confirmed(db):
    aid, (p1, p2) = _deal(db, sinais=(5000, 5000))
    _assinar(db, _contrato(db, aid))
    assert _confirmar(db, aid, p1)["fechado"] is False
    assert _confirmar(db, aid, p2)["fechado"] is True


def test_a_deal_with_no_sinal_parcela_never_closes(db):
    aid, _ = _deal(db, sinais=())
    _assinar(db, _contrato(db, aid))
    estado = db.rpc("negocio_estado", {"p_org": ORG, "p_atendimento": aid}).execute().data
    assert estado["condicoes_atendidas"] is False and estado["fechado"] is False


def test_an_outro_contract_is_not_the_purchase_contract(db):
    aid, (pid,) = _deal(db)
    _confirmar(db, aid, pid)
    _assinar(db, _contrato(db, aid, modelo="outro"))
    assert "contrato_assinado" not in _tipos(db, aid)


def test_estorno_reverts_the_closure_by_a_new_event_and_reconfirming_closes_again(db):
    aid, (pid,) = _deal(db)
    _assinar(db, _contrato(db, aid))
    conf = _confirmar(db, aid, pid)
    evento = conf["sinais"][0]["confirmacao"]["evento_id"]
    estado = _estornar(db, aid, evento)
    assert estado["fechado"] is False and estado["sinais"][0]["confirmacao"] is None
    assert _tipos(db, aid)[-1] == "negocio_fechamento_revertido"
    with pytest.raises(PgliteError) as e:
        _estornar(db, aid, evento)
    assert _codigo(e) == "ja_estornado"
    assert _confirmar(db, aid, pid)["fechado"] is True
    assert _tipos(db, aid).count("negocio_fechado") == 2
    # the reverted confirmation is still there, untouched
    assert _tipos(db, aid).count("sinal_pagamento_confirmado") == 2


def test_vendedor_distrato_returns_the_sinal_and_pays_a_multa_equal_to_it(db):
    aid, (pid,) = _deal(db, sinais=(12000,))
    _assinar(db, _contrato(db, aid))
    _confirmar(db, aid, pid)
    estado = _distratar(db, aid, "vendedor")
    d = estado["distrato"]
    assert d["parte_desistente"] == "vendedor" and d["sinal_retido"] is False
    assert float(d["sinal_valor"]) == 12000 and float(d["multa_valor"]) == 12000
    assert estado["fechado"] is False
    for chamada, codigo in ((lambda: _distratar(db, aid, "comprador"), "distratado"),
                            (lambda: _confirmar(db, aid, pid), "distratado")):
        with pytest.raises(PgliteError) as e:
            chamada()
        assert _codigo(e) == codigo


def test_comprador_distrato_loses_the_sinal_and_pays_no_multa(db):
    aid, (pid,) = _deal(db, sinais=(8000,))
    _assinar(db, _contrato(db, aid))
    _confirmar(db, aid, pid, valor=7500)  # what was actually paid is what is retained
    d = _distratar(db, aid, "comprador")["distrato"]
    assert d["sinal_retido"] is True and float(d["sinal_valor"]) == 7500 and float(d["multa_valor"]) == 0


def test_the_preview_is_the_same_arithmetic(db):
    aid, (pid,) = _deal(db, sinais=(9000,))
    estado = _confirmar(db, aid, pid)
    assert estado["distrato_previa"]["vendedor"] == {"sinal_valor": 9000, "sinal_retido": False, "multa_valor": 9000}
    assert estado["distrato_previa"]["comprador"] == {"sinal_valor": 9000, "sinal_retido": True, "multa_valor": 0}


@pytest.mark.parametrize("caso,codigo", [
    ("nao_fechado", "nao_fechado"),
    ("parte", "parte_invalida"),
    ("nao_sinal", "parcela_nao_e_sinal"),
    ("outra_parcela", "parcela_inexistente"),
    ("duplicada", "sinal_ja_confirmado"),
    ("comprovante", "comprovante_inexistente"),
    ("sem_motivo", "motivo_obrigatorio"),
])
def test_refusals_are_named(db, caso, codigo):
    aid, (pid,) = _deal(db)
    outro, (pid_outro,) = _deal(db)
    with pytest.raises(PgliteError) as e:
        if caso == "nao_fechado":
            _distratar(db, aid, "comprador")
        elif caso == "parte":
            _distratar(db, aid, "corretor")
        elif caso == "nao_sinal":
            nid = str(uuid.uuid4())
            db.exec(f"INSERT INTO social_wiring.atendimento_negociacao_parcelas (id, org_id, atendimento_id, tipo, valor) "
                    f"VALUES ('{nid}', '{ORG}', '{aid}', 'saldo', 1)")
            _confirmar(db, aid, nid)
        elif caso == "outra_parcela":
            _confirmar(db, aid, pid_outro)
        elif caso == "duplicada":
            _confirmar(db, aid, pid)
            _confirmar(db, aid, pid)
        elif caso == "comprovante":
            doc = str(uuid.uuid4())
            db.exec(f"INSERT INTO social_wiring.atendimento_documentos VALUES ('{doc}', '{ORG}', '{outro}', NULL)")
            _confirmar(db, aid, pid, comprovante=doc)
        elif caso == "sem_motivo":
            evento = _confirmar(db, aid, pid)["sinais"][0]["confirmacao"]["evento_id"]
            _estornar(db, aid, evento, motivo="  ")
    assert _codigo(e) == codigo


def test_the_comprovante_of_the_deal_is_recorded(db):
    aid, (pid,) = _deal(db)
    doc = str(uuid.uuid4())
    db.exec(f"INSERT INTO social_wiring.atendimento_documentos VALUES ('{doc}', '{ORG}', '{aid}', NULL)")
    assert _confirmar(db, aid, pid, comprovante=doc)["sinais"][0]["confirmacao"]["comprovante_documento_id"] == doc


def test_the_history_is_append_only_for_the_service_role(db):
    # the role CAN read and insert (so the refusals below are the privilege, not a missing grant)
    db.exec("SET ROLE service_role; SELECT count(*) FROM social_wiring.atendimento_negocio_eventos; RESET ROLE")
    for stmt in ("UPDATE social_wiring.atendimento_negocio_eventos SET motivo = 'x'",
                 "DELETE FROM social_wiring.atendimento_negocio_eventos"):
        with pytest.raises(PgliteError):
            db.exec(f"SET ROLE service_role; {stmt}")
        db.exec("RESET ROLE")


def test_the_metrics_projection(db):
    cliente = str(uuid.uuid4())
    lead = str(uuid.uuid4())
    db.exec(f"INSERT INTO social_wiring.leads VALUES ('{lead}', '{CORRETOR}')")
    aid, (pid,) = _deal(db, valor=650000, cliente=cliente, lead=lead)
    proposta = str(uuid.uuid4())
    db.exec(f"INSERT INTO social_wiring.atendimento_propostas (id, org_id, atendimento_id, status, aceita_em) "
            f"VALUES ('{proposta}', '{ORG}', '{aid}', 'aceita', now())")
    _assinar(db, _contrato(db, aid))
    _confirmar(db, aid, pid)
    _distratar(db, aid, "vendedor")
    rows = [r for r in db.query("SELECT evento, atendimento_id, proposta_id, corretor_ids, valor::float AS valor, fechado_atual, "
                                "parte_desistente, multa_valor::float AS multa FROM social_wiring.negocios_fechamentos($1, $2, $3)",
                                [ORG, None, None]) if r["atendimento_id"] == aid]
    assert [r["evento"] for r in rows] == ["fechamento", "distrato"]
    fech, dist = rows
    assert fech["proposta_id"] == proposta and fech["valor"] == 650000.0 and fech["fechado_atual"] is False
    assert list(fech["corretor_ids"]) == [CORRETOR]  # no card member -> the lead's corretor
    assert dist["parte_desistente"] == "vendedor" and dist["multa"] == 10000.0
    # the period is inclusive and bounds the event date
    assert db.query("SELECT count(*)::int AS n FROM social_wiring.negocios_fechamentos($1, $2, $3)",
                    [ORG, "2000-01-01", "2000-01-31"])[0]["n"] == 0
