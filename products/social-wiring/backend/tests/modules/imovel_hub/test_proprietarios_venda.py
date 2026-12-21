"""The imóvel side of "the house's owner IS the seller's record" (owner 2026-12-18; migration 436).

AC-PV6 every owner link and every removal is an event of the imóvel's register (`imovel_historico` `proprietario_vinculado` /
       `proprietario_desvinculado`), ids and enums only, and the imóvel's Histórico shows it with the owner's current name.
AC-PV7 a seller registered from a sale (origem `venda`) is listed on the imóvel and on the person, carries its sale, and can be removed by the
       explicit action (204 + event); the documents' origens still refuse removal.
AC-PV8 `vincular_da_venda` is idempotent and registers nothing for a código outside the org's catalog.
AC-PV9 the clientes sweep heal (`reconcile_de_vendas`) registers the sellers in force x their sale's imóvel for pairs with no row at all,
       never resurrecting a removed one -- and only for OPEN sales (`processo_indice.terminal` false and not `arquivado`): a seller of a
       closed sale no longer owns the house (AC-PV10, tech-lead review 2026-12-18).
All data is synthetic."""
from __future__ import annotations

from uuid import UUID, uuid4

import pytest

from app.modules.imovel_hub import proprietarios_service as svc
from app.services import imovel_historico_service as hist
from tests.modules.imovel_hub.conftest import ORG_ID, auth
from tests.modules.imovel_hub.relacionamentos_rows import cliente_row, espelho, proprietario, registro, seed_tabelas

ORG = UUID(ORG_ID)
VENDA = str(uuid4())


@pytest.fixture
def cenario(client, scoped):
    cliente = cliente_row(nome="Ana Exemplo")
    seed_tabelas(scoped, clientes=[cliente], empresas=[], imovel_registry=[registro("ONE1"), registro("ONE2")], imoveis=[espelho("ONE1")],
                 imovel_dados=[], imovel_proprietarios=[], imovel_historico=[])
    return {"cliente": cliente, "scoped": scoped}


def eventos(scoped):
    return [(r["acao"], r["codigo_canonical"], r["campo"]) for r in scoped.table("imovel_historico").select("*").execute().data]


def test_ac_pv6_a_manual_link_and_its_removal_are_events_of_the_imovel(client, cenario):
    url = f"/api/clientes/{cenario['cliente']['id']}/propriedades"
    item = client.post(url, json={"codigo": "ONE1"}, headers=auth()).json()
    assert client.delete(f"{url}/{item['id']}", headers=auth()).status_code == 204
    assert eventos(cenario["scoped"]) == [("proprietario_vinculado", "ONE1", "proprietario"), ("proprietario_desvinculado", "ONE1", "proprietario")]
    [vinc, desv] = cenario["scoped"].table("imovel_historico").select("*").execute().data
    assert vinc["valor_novo"] == {"proprietario_id": item["id"], "tipo": "pessoa", "cliente_id": cenario["cliente"]["id"], "empresa_id": None,
                                  "origem": "manual", "processo_id": None}
    assert "Ana" not in str(vinc) and desv["valor_anterior"]["proprietario_id"] == item["id"]


def test_ac_pv6_the_imoveis_historico_shows_the_owner_link_with_the_current_name(cenario):
    svc.vincular_da_venda(cenario["scoped"], ORG, codigo="one1", tipo="pessoa", id_=cenario["cliente"]["id"], processo_id=VENDA)
    cfg = hist.configuracao()
    cfg = type(cfg)(**{**cfg.__dict__, "actor_resolver": lambda ids: {}})
    itens = [i for i in hist.linha_do_tempo(cenario["scoped"], ORG, "ONE1", cfg=cfg)["items"] if i["kind"] == "proprietario"]
    assert [(i["payload"]["acao"], i["payload"]["nome"], i["payload"]["origem"], i["payload"]["processo_id"]) for i in itens] == [
        ("proprietario_vinculado", "Ana Exemplo", "venda", VENDA)]
    assert itens[0]["ator"]["tipo"] == "sistema"


def test_ac_pv7_a_sale_registered_owner_is_listed_carries_its_sale_and_can_be_removed_explicitly(client, cenario):
    assert svc.vincular_da_venda(cenario["scoped"], ORG, codigo="ONE1", tipo="pessoa", id_=cenario["cliente"]["id"], processo_id=VENDA) == (
        "proprietario_vinculado")
    [row] = cenario["scoped"].table("imovel_proprietarios").select("*").execute().data
    assert (row["origem"], row["processo_id"]) == ("venda", VENDA)
    no_imovel = client.get("/api/imoveis/ONE1/proprietarios", headers=auth()).json()["items"]
    assert [(i["cliente_id"], i["origem"]) for i in no_imovel] == [(cenario["cliente"]["id"], "venda")]
    url = f"/api/clientes/{cenario['cliente']['id']}/propriedades"
    assert [i["origem"] for i in client.get(url, headers=auth()).json()["items"]] == ["venda"]
    assert client.delete(f"{url}/{row['id']}", headers=auth()).status_code == 204
    assert client.get(url, headers=auth()).json()["total"] == 0
    assert [e[0] for e in eventos(cenario["scoped"])] == ["proprietario_vinculado", "proprietario_desvinculado"]


def test_ac_pv8_linking_again_registers_nothing_and_an_uncatalogued_codigo_registers_nothing(cenario):
    cid = cenario["cliente"]["id"]
    assert svc.vincular_da_venda(cenario["scoped"], ORG, codigo="ONE1", tipo="pessoa", id_=cid, processo_id=VENDA) == "proprietario_vinculado"
    assert svc.vincular_da_venda(cenario["scoped"], ORG, codigo="ONE1", tipo="pessoa", id_=cid, processo_id=str(uuid4())) is None
    assert svc.vincular_da_venda(cenario["scoped"], ORG, codigo="FORA9", tipo="pessoa", id_=cid, processo_id=VENDA) is None
    assert len(cenario["scoped"].table("imovel_proprietarios").select("*").execute().data) == 1
    assert len(eventos(cenario["scoped"])) == 1
    assert svc.donos_para_a_venda(cenario["scoped"], ORG, "one1") == [{"tipo": "pessoa", "id": cid, "origem": "venda", "processo_id": VENDA}]
    assert svc.donos_para_a_venda(cenario["scoped"], ORG, "FORA9") == []


def test_ac_pv9_the_sweep_registers_todays_sellers_and_never_resurrects_a_removed_owner(cenario):
    scoped, cid = cenario["scoped"], cenario["cliente"]["id"]
    outra = cliente_row(nome="Bruno Exemplo", celular="+5511999990002", chave_canonica="+5511999990002")
    scoped.set_table_data("clientes", [cenario["cliente"], outra])
    v1, v2 = str(uuid4()), str(uuid4())
    v3, v4 = str(uuid4()), str(uuid4())
    scoped.set_table_data("processo_indice", [
        {"org_id": ORG_ID, "processo_id": v1, "imovel_codigo": "one1", "terminal": False, "arquivado": False},
        {"org_id": ORG_ID, "processo_id": v2, "imovel_codigo": "ONE2", "terminal": False, "arquivado": False},
        {"org_id": ORG_ID, "processo_id": v3, "imovel_codigo": "ONE2", "terminal": True, "arquivado": False},   # concluded / cancelled
        {"org_id": ORG_ID, "processo_id": v4, "imovel_codigo": "ONE1", "terminal": False, "arquivado": True},   # archived
    ])
    scoped.set_table_data("processo_envolvidos", [
        {"org_id": ORG_ID, "processo_id": v1, "papel": "vendedor", "tipo": "pessoa", "envolvido_id": cid, "desde": "2026-12-01T00:00:00+00:00"},
        {"org_id": ORG_ID, "processo_id": v1, "papel": "comprador", "tipo": "pessoa", "envolvido_id": outra["id"], "desde": "2026-12-01T00:00:00+00:00"},
        {"org_id": ORG_ID, "processo_id": v2, "papel": "vendedor", "tipo": "pessoa", "envolvido_id": outra["id"], "desde": "2026-12-01T00:00:00+00:00"},
        {"org_id": ORG_ID, "processo_id": v3, "papel": "vendedor", "tipo": "pessoa", "envolvido_id": cid, "desde": "2026-11-01T00:00:00+00:00"},
        {"org_id": ORG_ID, "processo_id": v4, "papel": "vendedor", "tipo": "pessoa", "envolvido_id": outra["id"], "desde": "2026-11-01T00:00:00+00:00"},
    ])
    removida = proprietario("ONE2", cliente_id=outra["id"], origem="manual", deleted_at="2026-12-02T00:00:00+00:00")
    scoped.set_table_data("imovel_proprietarios", [removida])
    assert svc.reconcile_de_vendas(scoped, ORG) == {"criados": 1}
    vivos = [(r["codigo"], r["cliente_id"], r["origem"], r.get("processo_id")) for r in scoped.table("imovel_proprietarios").select("*").execute().data
             if r.get("deleted_at") is None]
    assert vivos == [("ONE1", cid, "venda", v1)]          # not (ONE2, Ana) from the closed v3, not (ONE1, Bruno) from the archived v4
    assert svc.reconcile_de_vendas(scoped, ORG) == {"criados": 0}
