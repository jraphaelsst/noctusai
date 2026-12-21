"""`/imoveis/listar` and unpublished listings: published-only by default, everything on request (`showInternal` + `showSuspended`)."""
from __future__ import annotations

import asyncio
import json
from datetime import date

import httpx
import pytest

from noctusai_lib.domain.real_estate import Imovel
from noctusai_lib.integrations.vista import FakeVistaAdapter
from noctusai_lib.integrations.vista.client import VistaClient, VistaNotFound
from noctusai_lib.integrations.vista.real import VistaRESTAdapter

LINHA = {"Codigo": "ONE1", "Status": "Venda", "DataAtualizacao": "2026-12-20", "ExibirNoSite": "Nao"}


def _real():
    vistos: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/imoveis/listar"):
            vistos.append(request)
            return httpx.Response(200, json={"1": LINHA, "total": 1, "paginas": 1, "pagina": 1, "quantidade": 1})
        return httpx.Response(200, json={})

    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return VistaClient("https://t-rest.vistahost.com.br", "k" * 8, http_client=http), vistos


def _flags(request: httpx.Request) -> tuple:
    return request.url.params.get("showInternal"), request.url.params.get("showSuspended")


def test_the_client_lists_published_only_unless_asked():
    client, vistos = _real()

    async def chamar():
        await client.listar_imoveis(fields=["Codigo"])
        await client.listar_imoveis(fields=["Codigo"], incluir_nao_publicados=True, filter_={"Status": ["Venda", "Aluguel"]})

    asyncio.run(chamar())
    assert [_flags(r) for r in vistos] == [(None, None), ("1", "1")]
    assert json.loads(vistos[1].url.params["pesquisa"])["filter"] == {"Status": ["Venda", "Aluguel"]}


def test_the_real_adapter_passes_the_flags_on_both_listing_reads_and_reads_exibir_no_site():
    client, vistos = _real()

    class _Real(VistaRESTAdapter):
        def _client(self) -> VistaClient:
            return client

    adapter = _Real(base_url="https://t-rest.vistahost.com.br", api_key="k" * 8)

    async def chamar():
        padrao = await adapter.list_imoveis()
        amplo = await adapter.list_imoveis(incluir_nao_publicados=True, filter_={"Codigo": ["ONE1"]})
        sinal = await adapter.list_changed_since(date(2026, 12, 1), incluir_nao_publicados=True)
        return padrao, amplo, sinal

    _, amplo, sinal = asyncio.run(chamar())
    assert [_flags(r) for r in vistos[-3:]] == [(None, None), ("1", "1"), ("1", "1")]
    assert amplo.items[0].exibir_no_site is False and sinal.items[0].exibir_no_site is False


def _fake() -> FakeVistaAdapter:
    a = FakeVistaAdapter()
    a.add_imovel(Imovel(codigo="P1", status="Venda", exibir_no_site=True, data_atualizacao=date(2026, 12, 20)))
    a.add_imovel(Imovel(codigo="N1", status="Aluguel", exibir_no_site=False, data_atualizacao=date(2026, 12, 20)))
    a.add_imovel(Imovel(codigo="V1", status="Vendido", exibir_no_site=False, data_atualizacao=date(2026, 12, 20)))
    return a


def test_the_fake_hides_unpublished_listings_unless_asked():
    a = _fake()

    def codigos(**kw):
        return [i.codigo for i in asyncio.run(a.list_imoveis(**kw)).items]

    assert codigos() == ["P1"]
    assert codigos(incluir_nao_publicados=True) == ["P1", "N1", "V1"]
    assert codigos(incluir_nao_publicados=True, filter_={"Status": ["Venda", "Aluguel", "Venda e Aluguel"]}) == ["P1", "N1"]
    assert codigos(incluir_nao_publicados=True, filter_={"Codigo": ["V1", "X9"]}) == ["V1"]
    with pytest.raises(VistaNotFound):
        codigos(incluir_nao_publicados=True, filter_={"Codigo": ["X9"]})


def test_the_fake_change_signal_follows_the_same_switch():
    a = _fake()
    assert [i.codigo for i in asyncio.run(a.list_changed_since(date(2026, 12, 1))).items] == ["P1"]
    assert len(asyncio.run(a.list_changed_since(date(2026, 12, 1), incluir_nao_publicados=True)).items) == 3
