"""The outbox contract -- every test runs against the Fake AND the Real ledger (the `env` fixture is parametrized)."""
from __future__ import annotations

from datetime import datetime

import pytest

from noctusai_lib.domain.outbox import DeliveryResult, OutboxConfig, OutboxError, OutboxService, build_outbox_store, HandlerRegistry
from noctusai_lib.domain.outbox import FakeDeliveryHandler

from .conftest import ORG_A, ORG_B

PAYLOAD = {"codigo": "CA2830", "campos": {"ValorVenda": "850000"}}


def enq(env, idem="imovel:1:v1", *, org=ORG_A, operacao="imoveis.atualizar", payload=None, motivo="proprietário confirmou"):
    return env.svc.enfileirar(org, destino="vista", operacao=operacao, payload=payload if payload is not None else PAYLOAD,
                              idem_key=idem, motivo=motivo, autor="Julia", origem_evento_ref="imovel_historico:9")


def kinds(env, m, org=ORG_A):
    return [e["evento"] for e in env.svc.eventos(org, m.id)]


# -- enqueue -------------------------------------------------------------------------------------------------------------

def test_enqueue_is_pending_with_its_why_and_one_event(env):
    out = enq(env)
    m = out.mensagem
    assert out.criada and m.status == "pendente" and m.tentativas == 0
    assert (m.motivo, m.autor, m.origem_evento_ref) == ("proprietário confirmou", "Julia", "imovel_historico:9")
    assert kinds(env, m) == ["enfileirada"]


def test_enqueue_is_idempotent_and_a_diverging_replay_is_refused(env):
    first = enq(env).mensagem
    again = enq(env)
    assert not again.criada and again.mensagem.id == first.id
    assert kinds(env, first) == ["enfileirada"]  # a replay writes nothing
    with pytest.raises(OutboxError) as err:
        enq(env, payload={"codigo": "CA2830", "campos": {"ValorVenda": "1"}})
    assert (err.value.code, err.value.status_code) == ("idem_key_divergente", 409)
    other_org = enq(env, org=ORG_B)  # the key is per org
    assert other_org.criada and other_org.mensagem.id != first.id


@pytest.mark.parametrize("field,kw,code", [
    ("motivo", {"motivo": "  "}, "motivo_obrigatorio"),
    ("autor", {"autor": ""}, "autor_obrigatorio"),
    ("idem_key", {"idem_key": " "}, "idem_key_obrigatoria"),
    ("destino", {"destino": "nope"}, "destino_desconhecido"),
    ("destino", {"destino": "Vista!"}, "invalid"),
    ("operacao", {"operacao": "imoveis/atualizar"}, "invalid"),
])
def test_enqueue_refuses_what_it_cannot_audit_or_route(env, field, kw, code):
    args = dict(destino="vista", operacao="imoveis.atualizar", payload=PAYLOAD, idem_key="k", motivo="m", autor="a")
    args.update(kw)
    with pytest.raises(OutboxError) as err:
        env.svc.enfileirar(ORG_A, **args)
    assert err.value.code == code
    assert env.svc.listar(ORG_A) == []  # a refusal leaves nothing behind


def test_switch_off_holds_the_message_and_liberar_releases_it(env):
    env.switch.off(ORG_A)
    m = enq(env).mensagem
    assert m.status == "retido" and kinds(env, m) == ["enfileirada", "retida"]
    assert env.svc.liberar_retidas(ORG_A, "vista", autor="admin") == 0  # still off: nothing moves
    env.switch.on(ORG_A)
    assert env.svc.liberar_retidas(ORG_A, "vista", autor="admin") == 1
    assert env.svc.obter(ORG_A, m.id).status == "pendente"
    assert kinds(env, m)[-1] == "liberada"


def test_no_switch_wired_means_everything_is_held(env):
    svc = OutboxService(env.store, env.cfg, HandlerRegistry([FakeDeliveryHandler("vista", {"lead.enviar"})]))
    m = svc.enfileirar(ORG_A, destino="vista", operacao="lead.enviar", payload={}, idem_key="x", motivo="m", autor="a").mensagem
    assert m.status == "retido"  # the safe default: an unconfigured outbox writes nothing


def test_operacoes_permitidas_is_part_of_the_switch(env):
    env.switch.only(ORG_A, {"lead.enviar"})
    assert enq(env, "a").mensagem.status == "retido"
    assert enq(env, "b", operacao="lead.enviar", payload={"lead": {}}).mensagem.status == "pendente"


def test_unsupported_operation_is_nao_suportado_and_opens_a_demand_once(env):
    m = enq(env, "agenda:1", operacao="agenda.criar", payload={"x": 1}).mensagem
    assert m.status == "nao_suportado" and "não suporta" in m.ultimo_erro
    assert [d.id for d in env.demandas] == [m.id]
    ev = env.svc.eventos(ORG_A, m.id)
    assert [e["evento"] for e in ev] == ["enfileirada", "nao_suportada", "demanda_criada"]
    assert ev[-1]["nota"] == "demanda:1"
    enq(env, "agenda:1", operacao="agenda.criar", payload={"x": 1})  # replay: no second demand
    assert len(env.demandas) == 1


def test_a_failing_demand_callback_is_recorded_and_reprocessed(env):
    calls = {"n": 0}

    def flaky(m):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("work_queue down")
        return "demanda:ok"

    svc = OutboxService(env.store, env.cfg, HandlerRegistry([env.handler]), switch=env.switch, on_nao_suportado=flaky, clock=env.clock)
    m = svc.enfileirar(ORG_A, destino="vista", operacao="agenda.criar", payload={}, idem_key="ag", motivo="m", autor="a").mensagem
    assert [e["evento"] for e in svc.eventos(ORG_A, m.id)][-1] == "demanda_falhou"
    assert svc.reprocessar_nao_suportadas(ORG_A) == 1
    assert svc.reprocessar_nao_suportadas(ORG_A) == 0
    assert [e["evento"] for e in svc.eventos(ORG_A, m.id)][-1] == "demanda_criada"


# -- drain ---------------------------------------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_drain_delivers_and_records_the_reply(env):
    env.handler.script("imoveis.atualizar", DeliveryResult.entregue({"nota": "30/11/26 ..."}))
    m = enq(env).mensagem
    report = await env.svc.drenar()
    assert (report.reservadas, report.entregues) == (1, 1)
    got = env.svc.obter(ORG_A, m.id)
    assert got.status == "entregue" and got.resposta == {"nota": "30/11/26 ..."} and got.tentativas == 1
    assert kinds(env, m) == ["enfileirada", "tentativa", "entregue"]
    assert (await env.svc.drenar()).reservadas == 0  # delivered once, never again


@pytest.mark.asyncio
async def test_drain_is_cross_org_and_respects_the_limit(env):
    enq(env, "a")
    enq(env, "b", org=ORG_B)
    enq(env, "c")
    first = await env.svc.drenar(limite=2)
    second = await env.svc.drenar(limite=2)
    assert (first.entregues, second.entregues) == (2, 1)
    assert {m.org_id for m in env.handler.entregues} == {ORG_A, ORG_B}


@pytest.mark.asyncio
async def test_transient_failures_back_off_then_die_after_max_attempts(env):
    env.handler.script("imoveis.atualizar", DeliveryResult.transitorio("VistaTimeout"))
    m = enq(env).mensagem
    await env.svc.drenar()
    got = env.svc.obter(ORG_A, m.id)
    assert got.status == "falhou" and got.ultimo_erro == "VistaTimeout"
    assert (await env.svc.drenar()).reservadas == 0  # not due yet
    nxt = datetime.fromisoformat(got.proxima_tentativa_em)
    assert nxt > env.clock.now
    for _ in range(2):  # attempts 2 and 3 (max_tentativas=3)
        env.clock.advance(4000)
        await env.svc.drenar()
    got = env.svc.obter(ORG_A, m.id)
    assert got.status == "morta" and got.tentativas == 3 and got.ultimo_erro.startswith("tentativas_esgotadas")
    assert [d.id for d in env.mortas] == [m.id]
    assert kinds(env, m).count("tentativa") == 3 and kinds(env, m)[-1] == "morta"


@pytest.mark.asyncio
async def test_retry_after_is_honoured(env):
    env.handler.script("imoveis.atualizar", DeliveryResult.transitorio("429", retry_after_s=1800))
    m = enq(env).mensagem
    await env.svc.drenar()
    nxt = datetime.fromisoformat(env.svc.obter(ORG_A, m.id).proxima_tentativa_em)
    assert (nxt - env.clock.now).total_seconds() >= 1800


@pytest.mark.asyncio
async def test_definitive_and_unknown_outcomes_die_at_once_and_can_be_requeued(env):
    env.handler.script("imoveis.atualizar", DeliveryResult.definitivo("VistaPermissionDenied"))
    env.handler.script("lead.enviar", DeliveryResult.incerto("VistaTimeout"))
    a = enq(env, "a").mensagem
    b = enq(env, "b", operacao="lead.enviar", payload={"lead": {}}).mensagem
    report = await env.svc.drenar()
    assert report.mortas == 2
    assert env.svc.obter(ORG_A, a.id).ultimo_erro == "VistaPermissionDenied"
    assert env.svc.obter(ORG_A, b.id).ultimo_erro.startswith("resultado_incerto")  # never blindly retried
    with pytest.raises(OutboxError) as err:
        env.svc.reenfileirar(ORG_A, a.id, autor="Tami", motivo=" ")
    assert err.value.code == "motivo_obrigatorio"
    env.handler.script("imoveis.atualizar", DeliveryResult.entregue())
    again = env.svc.reenfileirar(ORG_A, a.id, autor="Tami", motivo="permissão concedida no Vista")
    assert again.status == "pendente" and again.tentativas == 0
    assert (await env.svc.drenar()).entregues == 1
    with pytest.raises(OutboxError) as err:  # a delivered message cannot be re-queued
        env.svc.reenfileirar(ORG_A, a.id, autor="Tami", motivo="de novo")
    assert err.value.code == "transicao_invalida"


@pytest.mark.asyncio
async def test_switch_turned_off_after_enqueue_holds_at_drain_time(env):
    m = enq(env).mensagem
    env.switch.off(ORG_A)
    report = await env.svc.drenar()
    assert report.retidas == 1 and env.handler.entregues == []
    got = env.svc.obter(ORG_A, m.id)
    assert got.status == "retido" and got.tentativas == 0  # the claim's attempt is given back


@pytest.mark.asyncio
async def test_handler_saying_nao_suportado_at_delivery_opens_a_demand(env):
    env.handler.script("lead.enviar", DeliveryResult.nao_suportado("rota ausente neste tenant"))
    m = enq(env, operacao="lead.enviar", payload={"lead": {}}).mensagem
    await env.svc.drenar()
    assert env.svc.obter(ORG_A, m.id).status == "nao_suportado"
    assert [d.id for d in env.demandas] == [m.id]


@pytest.mark.asyncio
async def test_a_crashing_handler_is_a_transient_failure_not_a_lost_message(env):
    env.handler.script("imoveis.atualizar", RuntimeError("bug"))  # type: ignore[arg-type]
    m = enq(env).mensagem
    report = await env.svc.drenar()
    assert report.erros == [m.id] and env.svc.obter(ORG_A, m.id).status == "falhou"


@pytest.mark.asyncio
async def test_a_message_moved_by_someone_else_mid_delivery_is_a_conflict_not_a_double_write(env):
    m = enq(env).mensagem
    [claimed] = env.store.ledger.reservar(env.clock.now, 10, env.cfg.lease_s)
    env.store.ledger.transicionar(ORG_A, m.id, {"de": "pendente", "para": "morta", "evento": "morta", "nota": "humano"})
    from noctusai_lib.domain.outbox.service import DrainReport
    from noctusai_lib.domain.outbox.types import Mensagem
    from noctusai_lib.domain.outbox.errors import StatusMismatch

    with pytest.raises(StatusMismatch):
        await env.svc._entregar_uma(Mensagem.from_row(claimed), DrainReport())


@pytest.mark.asyncio
async def test_a_crashed_drainer_s_lease_expires_and_the_message_comes_back(env):
    m = enq(env).mensagem
    env.store.ledger.reservar(env.clock.now, 10, env.cfg.lease_s)  # claimed, then the process died
    assert (await env.svc.drenar()).reservadas == 0  # leased
    env.clock.advance(env.cfg.lease_s + 1)
    assert (await env.svc.drenar()).entregues == 1
    assert env.svc.obter(ORG_A, m.id).tentativas == 2


def test_orgs_are_isolated_on_reads(env):
    m = enq(env).mensagem
    with pytest.raises(OutboxError) as err:
        env.svc.obter(ORG_B, m.id)
    assert err.value.status_code == 404
    assert env.svc.eventos(ORG_B, m.id) == []


def test_config_rejects_unsafe_values():
    for bad in ({"table_prefix": "A-"}, {"schema": "x; drop"}, {"max_tentativas": 0}, {"lease_s": 1}):
        with pytest.raises(ValueError):
            OutboxConfig(**{"schema": "obxx", **bad})


def test_a_real_store_without_a_client_is_a_loud_error():
    with pytest.raises(RuntimeError):
        build_outbox_store(OutboxConfig(schema="obxx"))
