"""One conformance suite, two ledgers: the Fake and the Supabase ledger over the REAL RPCs (PGlite).

Every intent: the row change + its intent-named event in the same call; replays write NO event; refusals are data and leave
NO event; the projection invariant (`situacao == latest event's situacao_para`) holds after every step.
"""
from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from noctusai_lib.domain.work_queue import reconcile

from .conftest import demanda_row


def _ts(v) -> datetime:
    return v if isinstance(v, datetime) else datetime.fromisoformat(str(v).replace("Z", "+00:00"))


def _apply(env, org, evento, did, args=None, ator=("user", "u1")):
    return env.ledger.aplicar(org, evento, did, ator[0], ator[1], args or {})


def _assert_projection(env, org):
    assert reconcile(env.demandas(org), env.eventos(org)) == []


def test_full_lifecycle_writes_one_event_per_intent(ledger_env, org):
    env = ledger_env
    r = env.ledger.criar(org, demanda_row(), "agent", "julia")
    assert r["status"] == "ok" and r["demanda"]["situacao"] == "aberto"
    assert r["evento"]["evento"] == "criada" and r["evento"]["situacao_de"] is None and r["evento"]["ator_kind"] == "agent"
    did = r["demanda"]["id"]
    entrada = _ts(r["demanda"]["entrada_em"])
    assert _ts(r["demanda"]["prazo"]) == entrada + timedelta(hours=10)  # level 2 default

    steps = [
        ("atribuida", {"responsavel_kind": "user", "responsavel_id": "u2"}, "aberto"),
        ("triada", {"nivel": 1}, "aberto"),
        ("proxima_acao_definida", {"proxima_acao": "Enviar boleto"}, "aberto"),
        ("aguardando_terceiro", {}, "aguardando_terceiro"),
        ("retorno_cobrado", {}, "aguardando_terceiro"),
        ("retorno_registrado", {"retorno": "Cliente confirmou"}, "aberto"),
        ("reatribuida", {"responsavel_kind": "agent", "responsavel_id": "julia"}, "aberto"),
        ("concluida", {}, "concluido"),
        ("reaberta", {}, "aberto"),
        ("cancelada", {}, "cancelado"),
    ]
    for evento, args, situacao in steps:
        out = _apply(env, org, evento, did, args)
        assert out["status"] == "ok", (evento, out)
        assert out["demanda"]["situacao"] == situacao
        assert out["evento"]["evento"] == evento and out["evento"]["situacao_para"] == situacao
        _assert_projection(env, org)
        if evento == "triada":
            assert _ts(out["demanda"]["prazo"]) == entrada + timedelta(hours=2)  # nivel changed => default recomputed
            assert out["evento"]["dados"]["campos"] == ["nivel", "prazo"]
        if evento == "retorno_registrado":
            assert out["demanda"]["ultimo_retorno"] == "Cliente confirmou" and out["demanda"]["conferir_retorno_em"] is None
        if evento == "reatribuida":
            assert out["evento"]["dados"]["de"] == {"kind": "user", "id": "u2"}
            assert (out["demanda"]["responsavel_kind"], out["demanda"]["responsavel_id"]) == ("agent", "julia")
    assert [e["evento"] for e in env.eventos(org, did)] == ["criada", *(s[0] for s in steps)]


def test_replays_write_no_event(ledger_env, org):
    env = ledger_env
    did = env.ledger.criar(org, demanda_row(), "user", "u1")["demanda"]["id"]
    assert _apply(env, org, "atribuida", did, {"responsavel_kind": "user", "responsavel_id": "u2"})["status"] == "ok"
    before = len(env.eventos(org, did))
    for evento, args in [
        ("atribuida", {"responsavel_kind": "user", "responsavel_id": "u2"}),  # same principal
        ("reatribuida", {"responsavel_kind": "user", "responsavel_id": "u2"}),
        ("triada", {"nivel": 2}),  # nothing changes
        ("reaberta", {}),  # already open: reopening is a no-op, not an error
    ]:
        assert _apply(env, org, evento, did, args)["status"] == "replayed", evento
    assert _apply(env, org, "concluida", did)["status"] == "ok"
    assert _apply(env, org, "concluida", did)["status"] == "replayed"
    assert len(env.eventos(org, did)) == before + 1
    _assert_projection(env, org)


@pytest.mark.parametrize("evento,args,ator,code", [
    ("retorno_cobrado", {}, ("user", "u1"), "transicao_invalida"),  # only while aguardando
    ("reatribuida", {"responsavel_kind": "user", "responsavel_id": "u2"}, ("user", "u1"), "sem_responsavel"),
    ("atribuida", {"responsavel_kind": "robot", "responsavel_id": "x"}, ("user", "u1"), "responsavel_invalido"),
    ("retorno_registrado", {"retorno": "  "}, ("user", "u1"), "texto_obrigatorio"),
    ("proxima_acao_definida", {}, ("user", "u1"), "texto_obrigatorio"),
    ("triada", {"nivel": 7}, ("user", "u1"), "nivel_invalido"),
    ("triada", {"frente": "Não Slug"}, ("user", "u1"), "frente_invalida"),
    ("proposta_agente", {"aprovacao_ref": "apr-1"}, ("user", "u1"), "ator_invalido"),  # only an agent proposes
    ("proposta_agente", {}, ("agent", "julia"), "aprovacao_obrigatoria"),
    ("concluida", {}, ("robot", "x"), "ator_invalido"),
])
def test_refusals_are_data_and_leave_no_event(ledger_env, org, evento, args, ator, code):
    env = ledger_env
    did = env.ledger.criar(org, demanda_row(), "user", "u1")["demanda"]["id"]
    out = _apply(env, org, evento, did, args, ator)
    assert out == {"status": "refused", "code": code} or (out["status"], out["code"]) == ("refused", code)
    assert [e["evento"] for e in env.eventos(org, did)] == ["criada"]


def test_atribuir_over_someone_else_is_refused(ledger_env, org):
    env = ledger_env
    did = env.ledger.criar(org, demanda_row(), "user", "u1")["demanda"]["id"]
    _apply(env, org, "atribuida", did, {"responsavel_kind": "user", "responsavel_id": "u2"})
    out = _apply(env, org, "atribuida", did, {"responsavel_kind": "user", "responsavel_id": "u3"})
    assert (out["status"], out["code"]) == ("refused", "ja_atribuida")


def test_agent_proposal_records_the_approval_ref(ledger_env, org):
    env = ledger_env
    did = env.ledger.criar(org, demanda_row(), "user", "u1")["demanda"]["id"]
    out = _apply(env, org, "proposta_agente", did, {"aprovacao_ref": "apr-1"}, ("agent", "julia"))
    assert out["status"] == "ok" and out["demanda"]["aprovacao_ref"] == "apr-1" and out["demanda"]["situacao"] == "aberto"
    assert _apply(env, org, "proposta_agente", did, {"aprovacao_ref": "apr-1"}, ("agent", "julia"))["status"] == "replayed"


@pytest.mark.parametrize("over,code", [
    ({"descricao": "  "}, "descricao_invalida"),
    ({"frente": "Juridico!"}, "frente_invalida"),
    ({"nivel": 5}, "nivel_invalido"),
    ({"origem": "pombo"}, "origem_invalida"),
    ({"solicitante_tipo": "alien"}, "solicitante_invalido"),
    ({"assunto_tipo": "nada"}, "assunto_invalido"),
])
def test_criar_refusals(ledger_env, org, over, code):
    out = ledger_env.ledger.criar(org, demanda_row(**over), "user", "u1")
    assert (out["status"], out["code"]) == ("refused", code)
    assert ledger_env.demandas(org) == []


def test_producer_key_is_idempotent_per_org(ledger_env, org):
    env = ledger_env
    first = env.ledger.criar(org, demanda_row(chave_origem="waha:msg-1"), "agent", "julia")
    again = env.ledger.criar(org, demanda_row(chave_origem="waha:msg-1", descricao="outro texto"), "agent", "julia")
    assert first["status"] == "ok" and again["status"] == "replayed"
    assert again["demanda"]["id"] == first["demanda"]["id"] and again["demanda"]["descricao"] == first["demanda"]["descricao"]
    assert len(env.demandas(org)) == 1 and len(env.eventos(org)) == 1


def test_another_org_cannot_touch_the_demand(ledger_env, org):
    env = ledger_env
    did = env.ledger.criar(org, demanda_row(), "user", "u1")["demanda"]["id"]
    other = "00000000-0000-4000-8000-0000000000aa"
    out = env.ledger.aplicar(other, "concluida", did, "user", "u1", {})
    assert (out["status"], out["code"]) == ("refused", "demanda_inexistente")
    assert env.demandas(org)[0]["situacao"] == "aberto"


def test_org_level_without_default_deadline(ledger_env, org):
    env = ledger_env
    env.ledger.semear_niveis(org, [{"nivel": 2, "rotulo": "No dia", "prazo_padrao_segundos": None}])
    out = env.ledger.criar(org, demanda_row(nivel=2), "user", "u1")
    assert out["status"] == "ok" and out["demanda"]["prazo"] is None
    # an explicit producer deadline always wins
    when = "2030-01-02T15:00:00+00:00"
    out = env.ledger.criar(org, demanda_row(nivel=2, prazo=when), "user", "u1")
    assert _ts(out["demanda"]["prazo"]) == _ts(when)
