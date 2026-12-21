"""`VistaDeliveryHandler` over the Fake adapter -- and end to end through the outbox organ (enqueue -> drain -> Vista)."""
from __future__ import annotations

import random

import pytest

from noctusai_lib.domain.outbox import HandlerRegistry, OutboxConfig, OutboxService, build_outbox_store
from noctusai_lib.domain.outbox.types import Mensagem
from noctusai_lib.domain.real_estate import Imovel
from noctusai_lib.integrations import rate_limit
from noctusai_lib.integrations.vista import VistaNotFound, VistaPermissionDenied
from noctusai_lib.integrations.vista.client import VistaRateLimited, VistaTimeout, VistaUpstreamError
from noctusai_lib.integrations.vista.fake_adapter import FakeVistaAdapter
from noctusai_lib.integrations.vista.outbox_handler import OPERACOES, VistaDeliveryHandler, classificar_leitura, vista_outbox_handler

ORG = "5b0e8f7a-1c2d-4e3f-9a8b-7c6d5e4f3a2b"


@pytest.fixture
def fake() -> FakeVistaAdapter:
    f = FakeVistaAdapter(imoveis={"CA1": Imovel(codigo="CA1")},
                         clientes=[{"Codigo": "501", "Nome": "Ana", "EmailResidencial": "ana@x.com", "Celular": "(51) 99999-0001"}])
    f.set_registro("CA1", {"ValorVenda": "900", "ObsVenda": ""})
    return f


@pytest.fixture
def handler(fake) -> VistaDeliveryHandler:
    return vista_outbox_handler(lambda org: fake)


def msg(operacao: str, payload: dict, **kw) -> Mensagem:
    return Mensagem(id="m1", org_id=ORG, destino="vista", operacao=operacao, payload=payload, idem_key="k", motivo="proprietário confirmou",
                    autor="Julia", status="pendente", tentativas=1, **kw)


def test_supported_operations_and_agenda_is_not(handler):
    assert set(OPERACOES) == {"imoveis.atualizar", "imoveis.fotos", "lead.enviar", "clientes.atualizar", "cliente.criar", "cliente.criar_via_lead"}
    assert all(handler.suporta(op) for op in OPERACOES)
    assert not handler.suporta("agenda.criar") and not handler.suporta("imoveis.excluir")


@pytest.mark.asyncio
async def test_unsupported_at_delivery_is_nao_suportado(handler):
    assert (await handler.entregar(msg("agenda.criar", {}))).resultado == "nao_suportado"


@pytest.mark.asyncio
async def test_imoveis_atualizar_writes_with_motivo_and_a_dated_note(handler, fake):
    r = await handler.entregar(msg("imoveis.atualizar", {"codigo": "CA1", "campos": {"ValorVenda": "850000"}, "canal": "WhatsApp"}))
    assert r.resultado == "entregue"
    [(cod, campos)] = fake.atualizacoes
    assert cod == "CA1" and campos["ValorVenda"] == "850000"
    assert campos["ObsVenda"] == r.resposta["nota"] and "proprietário confirmou" in r.resposta["nota"] and "Julia" in r.resposta["nota"]


@pytest.mark.asyncio
async def test_imoveis_atualizar_on_locacao_notes_obslocacao(handler, fake):
    r = await handler.entregar(msg("imoveis.atualizar", {"codigo": "CA1", "campos": {"ValorLocacao": "3000"}, "finalidade": "locacao"}))
    assert r.resultado == "entregue" and "ObsLocacao" in fake.atualizacoes[-1][1]


@pytest.mark.asyncio
async def test_a_payload_missing_what_the_operation_needs_is_definitive(handler, fake):
    r = await handler.entregar(msg("imoveis.atualizar", {"campos": {"ValorVenda": "1"}}))
    assert r.resultado == "definitivo" and "codigo" in r.erro and fake.atualizacoes == []


@pytest.mark.asyncio
async def test_fotos_full_partial_and_none(handler, fake):
    fotos = {"f1": "https://img/1.jpg", "f2": "https://img/2.jpg"}
    ok = await handler.entregar(msg("imoveis.fotos", {"codigo": "CA1", "fotos": fotos}))
    assert ok.resultado == "entregue" and set(ok.resposta["fotos"]) == {"f1", "f2"} and ok.resposta["nota"]
    fake.falhar_fotos(["f2"])
    parcial = await handler.entregar(msg("imoveis.fotos", {"codigo": "CA1", "fotos": fotos}))
    assert parcial.resultado == "entregue" and set(parcial.resposta["falhas"]) == {"f2"}
    fake.falhar_fotos(["f1", "f2"])
    nenhuma = await handler.entregar(msg("imoveis.fotos", {"codigo": "CA1", "fotos": fotos}))
    assert nenhuma.resultado == "definitivo"


@pytest.mark.asyncio
async def test_fotos_that_landed_without_their_note_are_delivered_with_a_warning_never_resent(handler, fake):
    fake.falhar_escrita("anotar_fotos", VistaUpstreamError(500, "boom", "/imoveis/detalhes"))
    r = await handler.entregar(msg("imoveis.fotos", {"codigo": "CA1", "fotos": {"f1": "https://img/1.jpg"}}))
    assert r.resultado == "entregue" and r.resposta["aviso"].startswith("nota_nao_gravada")
    assert len(fake.fotos_cadastradas) == 1


@pytest.mark.asyncio
async def test_lead_enviar_returns_the_client_code(handler, fake):
    r = await handler.entregar(msg("lead.enviar", {"lead": {"nome": "Bia", "email": "bia@x.com", "mensagem": "quero visitar", "veiculo": "Site"}}))
    assert r.resultado == "entregue" and r.resposta["cliente_codigo"] and r.resposta["existente"] is False
    assert fake.leads[-1]["email"] == "bia@x.com"


@pytest.mark.asyncio
async def test_clientes_atualizar_writes_with_a_dated_observacoes_note(handler, fake):
    r = await handler.entregar(msg("clientes.atualizar", {"codigo": "501", "campos": {"Profissao": "médica"}}))
    assert r.resultado == "entregue"
    [(cod, campos)] = fake.clientes_atualizados
    assert cod == "501" and campos["Profissao"] == "médica" and campos["Observacoes"] == r.resposta["nota"]
    refused = await handler.entregar(msg("clientes.atualizar", {"codigo": "501", "campos": {"Observacoes": "x"}}))
    assert refused.resultado == "definitivo"  # the note is ours to compose, never set directly
    missing = await handler.entregar(msg("clientes.atualizar", {"codigo": "999", "campos": {"Profissao": "x"}}))
    assert missing.resultado == "definitivo"


@pytest.mark.asyncio
async def test_cliente_criar_creates_once_and_names_the_client_that_already_has_the_phone(handler, fake):
    campos = {"Nome": "Caio", "FonePrincipal": "51 98888.7777", "Interesse": "Venda", "VeiculoCaptacao": "NoctusAI"}
    novo = await handler.entregar(msg("cliente.criar", {"campos": campos}))
    assert novo.resultado == "entregue" and novo.resposta["existente"] is False
    de_novo = await handler.entregar(msg("cliente.criar", {"campos": campos}))
    assert de_novo.resposta == {"cliente_codigo": novo.resposta["cliente_codigo"], "existente": True} and len(fake.clientes_criados) == 1
    sem_fone = await handler.entregar(msg("cliente.criar", {"campos": {**campos, "FonePrincipal": ""}}))
    assert sem_fone.resultado == "definitivo" and "FonePrincipal" in sem_fone.erro
    fake.falhar_escrita("criar_cliente", VistaTimeout("/clientes/detalhes"))
    assert (await handler.entregar(msg("cliente.criar", {"campos": campos}))).resultado == "transitorio"  # a re-send cannot duplicate


@pytest.mark.asyncio
async def test_criar_via_lead_creates_or_finds_and_returns_the_code(handler, fake):
    novo = await handler.entregar(msg("cliente.criar_via_lead",
                                      {"nome": "Caio", "fone": "51988887777", "mensagem": "cadastro", "veiculo": "NoctusAI", "lixo": "x"}))
    assert novo.resultado == "entregue" and novo.resposta["resolvido_por"] == "resposta" and novo.resposta["existente"] is False
    assert "lixo" not in fake.leads[-1]  # only the lead keys are forwarded
    achado = await handler.entregar(msg("cliente.criar_via_lead",
                                        {"nome": "Ana", "email": "ana@x.com", "mensagem": "cadastro", "veiculo": "NoctusAI"}))
    assert achado.resposta["cliente_codigo"] == "501" and achado.resposta["existente"] is True


@pytest.mark.asyncio
async def test_criar_via_lead_falls_back_to_search_and_is_incerto_when_unresolved(handler, fake):
    fake.lead_sem_codigo()
    r = await handler.entregar(msg("cliente.criar_via_lead", {"nome": "Ana", "email": "ana@x.com", "mensagem": "m", "veiculo": "v"}))
    assert r.resultado == "entregue" and r.resposta == {**r.resposta, "cliente_codigo": "501", "resolvido_por": "busca"}
    fake.falhar_escrita("buscar_clientes", None)
    r2 = await handler.entregar(msg("cliente.criar_via_lead", {"nome": "Zé", "email": "ze@x.com", "mensagem": "m", "veiculo": "v"}))
    # the Fake created the client but did not echo it; search finds it -> resolved. An unknown contact cannot be resolved:
    assert r2.resultado == "entregue"
    vazio = FakeVistaAdapter()
    vazio.lead_sem_codigo()
    vazio.falhar_escrita("enviar_lead", None)
    h = VistaDeliveryHandler(lambda org: _SemBusca(vazio))
    r3 = await h.entregar(msg("cliente.criar_via_lead", {"nome": "X", "email": "x@x.com", "mensagem": "m", "veiculo": "v"}))
    assert r3.resultado == "incerto" and "não foi resolvido" in r3.erro


class _SemBusca:
    """The Fake, whose search finds nothing (models Vista not having indexed the new client yet)."""

    def __init__(self, inner: FakeVistaAdapter) -> None:
        self._inner = inner

    async def enviar_lead(self, lead):
        return await self._inner.enviar_lead(lead)

    async def buscar_clientes(self, **kw):
        return []


@pytest.mark.asyncio
@pytest.mark.parametrize("op,payload", [
    ("imoveis.atualizar", {"codigo": "CA1", "campos": {"ValorVenda": "1"}}),
    ("lead.enviar", {"lead": {"nome": "Bia", "email": "b@x.com", "mensagem": "m", "veiculo": "v"}}),
])
@pytest.mark.parametrize("erro,esperado_imovel,esperado_lead", [
    (VistaRateLimited("slow down", "/x", retry_after=120), "transitorio", "transitorio"),
    (rate_limit.RetryLater("vista:org", 7.5), "transitorio", "transitorio"),
    (VistaTimeout("/x"), "incerto", "transitorio"),
    (VistaUpstreamError(503, "down", "/x"), "incerto", "transitorio"),
    (VistaUpstreamError(0, "connect reset", "/x"), "incerto", "transitorio"),
    (VistaPermissionDenied(401, "Permissão Negada", "/x"), "definitivo", "definitivo"),
    (VistaNotFound(404, "nope", "/x"), "definitivo", "definitivo"),
    (VistaUpstreamError(400, "formato", "/x"), "definitivo", "definitivo"),
])
async def test_retry_classes(fake, op, payload, erro, esperado_imovel, esperado_lead):
    alvo = _Explode(fake, erro)
    r = await VistaDeliveryHandler(lambda org: alvo).entregar(msg(op, payload))
    assert r.resultado == (esperado_imovel if op == "imoveis.atualizar" else esperado_lead)
    if isinstance(erro, VistaRateLimited):
        assert r.retry_after_s == 120
    if isinstance(erro, rate_limit.RetryLater):
        assert r.retry_after_s == pytest.approx(7.5)


class _Explode:
    def __init__(self, inner, erro) -> None:
        self._inner, self._erro = inner, erro

    async def atualizar_imovel(self, *a, **k):
        raise self._erro

    async def enviar_lead(self, *a, **k):
        raise self._erro


@pytest.mark.asyncio
async def test_end_to_end_through_the_outbox(fake):
    cfg = OutboxConfig(schema="obxx")
    demandas = []
    svc = OutboxService(build_outbox_store(cfg, use_fake=True), cfg, HandlerRegistry([vista_outbox_handler(lambda org: fake)]),
                        switch=lambda org, destino, op: True, on_nao_suportado=lambda m: demandas.append(m) or "wq:1",
                        rng=random.Random(1))
    upd = svc.enfileirar(ORG, destino="vista", operacao="imoveis.atualizar", payload={"codigo": "CA1", "campos": {"ValorVenda": "1"}},
                         idem_key="imovel:CA1:v2", motivo="proprietário confirmou", autor="Julia").mensagem
    cli = svc.enfileirar(ORG, destino="vista", operacao="cliente.criar_via_lead",
                         payload={"nome": "Caio", "email": "caio@x.com", "mensagem": "m", "veiculo": "NoctusAI"},
                         idem_key="pessoa:7:vista", motivo="lead novo", autor="Julia").mensagem
    ag = svc.enfileirar(ORG, destino="vista", operacao="agenda.criar", payload={"quando": "2026-12-01T10:00"},
                        idem_key="visita:3", motivo="visita marcada", autor="Julia").mensagem
    assert ag.status == "nao_suportado" and [d.id for d in demandas] == [ag.id]
    report = await svc.drenar()
    assert report.entregues == 2
    assert svc.obter(ORG, upd.id).status == "entregue" and len(fake.atualizacoes) == 1
    codigo = svc.obter(ORG, cli.id).resposta["cliente_codigo"]
    assert codigo  # the consumer writes vista_cliente_links from this
    assert (await svc.drenar()).reservadas == 0


@pytest.mark.asyncio
async def test_a_consumer_may_refuse_to_re_send_a_lead_whose_outcome_is_unknown(fake):
    h = vista_outbox_handler(lambda org: _Explode(fake, VistaTimeout("/lead")), retry_seguro=())
    lead = {"nome": "Bia", "email": "b@x.com", "mensagem": "m", "veiculo": "v"}
    assert (await h.entregar(msg("cliente.criar_via_lead", lead))).resultado == "incerto"
    lento = vista_outbox_handler(lambda org: _Explode(fake, VistaRateLimited("slow", "/lead", retry_after=9)), retry_seguro=())
    r = await lento.entregar(msg("cliente.criar_via_lead", lead))
    assert r.resultado == "transitorio" and r.retry_after_s == 9  # refused before processing: safe to send again


def test_a_failed_read_is_retryable_and_a_missing_client_is_not():
    assert classificar_leitura(VistaTimeout("/clientes/detalhes")).resultado == "transitorio"
    assert classificar_leitura(VistaUpstreamError(502, "x", "/clientes/detalhes")).resultado == "transitorio"
    assert classificar_leitura(VistaNotFound(404, "x", "/clientes/detalhes")).resultado == "definitivo"
