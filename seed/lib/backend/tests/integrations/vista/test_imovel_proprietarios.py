"""`list_imovel_proprietarios` -- the owners of one listing (`proprietarios` relation of `/imoveis/detalhes`), read-only.

Vista answers the relation dict-keyed or as a list; "no owner" (`[]`) and "could not look" (unpublished / unknown) are different answers;
bank, password and credit fields are refused before any call. All people here are invented."""
from __future__ import annotations

import inspect
import json

import httpx
import pytest

from noctusai_lib.integrations.vista import FakeVistaAdapter, VistaNotFound, VistaRecordUnpublished, VistaRESTAdapter

DONA = {"Codigo": "901", "Nome": "Ana Exemplo", "FonePrincipal": "11999990001"}


def real(respostas: list[httpx.Response]) -> tuple[VistaRESTAdapter, list[httpx.Request]]:
    pedidos: list[httpx.Request] = []

    def handler(req: httpx.Request) -> httpx.Response:
        pedidos.append(req)
        return respostas[min(len(pedidos), len(respostas)) - 1]

    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return VistaRESTAdapter(base_url="https://t-rest.vistahost.com.br", api_key="0123456789abcdef0123456789ab644c", http_client=http), pedidos


@pytest.mark.asyncio
@pytest.mark.parametrize("relacao", [{"1": DONA}, [DONA]])
async def test_real_reads_the_relation_in_both_shapes(relacao):
    adapter, pedidos = real([httpx.Response(200, json={"Codigo": "CA0001", "proprietarios": relacao})])
    assert await adapter.list_imovel_proprietarios("CA0001", fields=["Nome", "FonePrincipal"]) == [DONA]
    campos = json.loads(pedidos[0].url.params["pesquisa"])["fields"]
    assert {"proprietarios": ["Codigo", "Nome", "FonePrincipal"]} in campos


@pytest.mark.asyncio
async def test_real_a_listing_without_owner_is_empty_and_an_unpublished_one_raises():
    vazio, _ = real([httpx.Response(200, json={"Codigo": "CA0001", "proprietarios": []})])
    assert await vazio.list_imovel_proprietarios("CA0001", fields=["Nome"]) == []
    oculto, _ = real([httpx.Response(200, json={"Corretor": {"1": {"Codigo": "1"}}})])
    with pytest.raises(VistaRecordUnpublished):
        await oculto.list_imovel_proprietarios("CA0002", fields=["Nome"])


@pytest.mark.asyncio
async def test_forbidden_fields_never_reach_vista():
    adapter, pedidos = real([httpx.Response(200, json={})])
    for a in (adapter, FakeVistaAdapter()):
        with pytest.raises(ValueError):
            await a.list_imovel_proprietarios("CA0001", fields=["Nome", "SenhaWeb"])
    assert pedidos == []


@pytest.mark.asyncio
async def test_fake_projects_the_fields_and_raises_the_seeded_error():
    fake = FakeVistaAdapter()
    fake.add_imovel_proprietarios("CA0001", [DONA])
    fake.add_imovel_proprietarios("CA0002", VistaRecordUnpublished("CA0002", "/imoveis/detalhes", ["Corretor"]))
    assert await fake.list_imovel_proprietarios("CA0001", fields=["Nome"]) == [{"Codigo": "901", "Nome": "Ana Exemplo"}]
    with pytest.raises(VistaRecordUnpublished):
        await fake.list_imovel_proprietarios("CA0002", fields=["Nome"])
    with pytest.raises(VistaNotFound):
        await fake.list_imovel_proprietarios("CA0009", fields=["Nome"])
    assert inspect.signature(FakeVistaAdapter.list_imovel_proprietarios) == inspect.signature(VistaRESTAdapter.list_imovel_proprietarios)
