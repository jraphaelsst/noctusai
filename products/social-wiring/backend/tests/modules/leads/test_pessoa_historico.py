"""The person's history card (pessoa_historico.montar) over synthetic rows and events — no real data."""
from __future__ import annotations

from noctusai_lib.domain.event_store import StoredEvent

from app.modules.leads.services import pessoa_historico as ph

ORG, OUTRA = "00000000-0000-4000-8000-0000000000a1", "00000000-0000-4000-8000-0000000000b2"
PESSOA, OUTRA_PESSOA = "00000000-0000-4000-8000-00000000c001", "00000000-0000-4000-8000-00000000c002"
_n = 0


def ev(stream: str, tipo: str, data: dict, *, org: str = ORG, em: str = "2026-03-01T10:00:00+00:00") -> StoredEvent:
    global _n
    _n += 1
    return StoredEvent(event_id=f"e{_n}", global_position=_n, org_id=org, stream_type="processo_venda", stream_id=stream, version=_n,
                       event_type=tipo, schema_version=1, data=data, metadata={}, occurred_at=em, recorded_at=em, tx_id=_n)


def proposta(stream: str, *, imovel: str, caso: str | None = None, org: str = ORG, em: str = "2026-03-01T10:00:00+00:00") -> StoredEvent:
    return ev(stream, "proposta_registrada", {"para": "em_analise", "imovel_codigo": imovel, "corretor_user_id": None, "composicao": {},
                                              "caso_id": caso}, org=org, em=em)


def test_leads_carry_intention_stage_and_date():
    f = ph.FakeFontesHistorico(leads_rows=[
        {"id": "L1", "org_id": ORG, "cliente_id": PESSOA, "funil": "vender:fotos", "data_entrada": "2026-02-01", "origem": "Portal"},
        {"id": "L2", "org_id": OUTRA, "cliente_id": PESSOA, "funil": "comprar:chegou", "data_entrada": "2026-02-02"},
    ])
    out = ph.montar(f, ORG, PESSOA)
    assert out["leads"] == [{"lead_id": "L1", "intencao": "vender", "estagio": "fotos", "rotulo_estagio": ph.lf.ROTULOS["fotos"],
                             "origem": "Portal", "imovel_codigo": None, "data": "2026-02-01"}]


def test_buyer_from_the_pre_sale_case_and_seller_as_owner_of_the_property():
    f = ph.FakeFontesHistorico(
        casos_rows=[{"org_id": ORG, "caso_id": "caso-1", "cliente_id": PESSOA}],
        proprietarios_rows=[{"org_id": ORG, "codigo": "IMV2", "cliente_id": PESSOA}],
        eventos_rows=[proposta("p-compra", imovel="IMV1", caso="caso-1", em="2026-03-01T10:00:00+00:00"),
                      proposta("p-venda", imovel="IMV2", em="2026-04-01T10:00:00+00:00"),
                      proposta("p-alheio", imovel="IMV9")],
    )
    negs = {n["processo_id"]: n for n in ph.montar(f, ORG, PESSOA)["negociacoes"]}
    assert set(negs) == {"p-compra", "p-venda"}
    assert negs["p-compra"]["papeis"] == ["comprador"] and negs["p-compra"]["imovel_codigo"] == "IMV1"
    assert negs["p-venda"]["papeis"] == ["vendedor"]
    assert negs["p-venda"]["etapa"]  # the board's own label
    assert [n["processo_id"] for n in ph.montar(f, ORG, PESSOA)["negociacoes"]] == ["p-venda", "p-compra"]  # newest first


def test_party_link_facts_give_the_role_and_corrections_move_it():
    f = ph.FakeFontesHistorico(eventos_rows=[
        proposta("p1", imovel="IMV1"),
        ev("p1", "parte_vinculada_ao_lead", {"lado": "vendedor", "cliente_id": PESSOA}),
        proposta("p2", imovel="IMV2"),
        ev("p2", "parte_vinculada_ao_lead", {"lado": "comprador", "cliente_id": PESSOA}),
        ev("p2", "vinculo_da_parte_corrigido", {"lado": "comprador", "cliente_id": PESSOA, "novo_cliente_id": OUTRA_PESSOA}),
        proposta("p3", imovel="IMV3"),
        ev("p3", "parte_vinculada_ao_lead", {"lado": "comprador", "cliente_id": OUTRA_PESSOA}),
        ev("p3", "vinculo_da_parte_corrigido", {"lado": "comprador", "cliente_id": OUTRA_PESSOA, "novo_cliente_id": PESSOA}),
    ])
    negs = {n["processo_id"]: n["papeis"] for n in ph.montar(f, ORG, PESSOA)["negociacoes"]}
    assert negs == {"p1": ["vendedor"], "p3": ["comprador"]}


def test_streams_without_party_facts_are_read_without_error():
    assert ph.lados_vinculados([proposta("p1", imovel="IMV1")], PESSOA) == set()


def test_another_orgs_sales_never_show():
    f = ph.FakeFontesHistorico(
        casos_rows=[{"org_id": ORG, "caso_id": "caso-1", "cliente_id": PESSOA}],
        eventos_rows=[proposta("px", imovel="IMV1", caso="caso-1", org=OUTRA)],
    )
    assert ph.montar(f, ORG, PESSOA)["negociacoes"] == []


def test_ac_ev8_the_history_reads_every_role_from_the_one_envolvidos_fold():
    """Owner 2026-12-16 (retrofit): the card reads the sale's ONE participant fold, so a person who is the SPOUSE in one sale and the
    procurador in another shows those roles (a spouse is per sale), and a spouse taken off no longer shows that sale."""
    f = ph.FakeFontesHistorico(eventos_rows=[
        proposta("p1", imovel="IMV1"),
        ev("p1", "parte_vinculada_ao_lead", {"lado": "vendedor", "cliente_id": OUTRA_PESSOA}),
        ev("p1", "conjuge_vinculado", {"conjuge_de": OUTRA_PESSOA, "cliente_id": PESSOA, "regime_de_bens": "comunhao_parcial"}),
        proposta("p2", imovel="IMV2"),
        ev("p2", "parte_vinculada_ao_lead", {"lado": "comprador", "cliente_id": OUTRA_PESSOA}),
        ev("p2", "participante_vinculado", {"papel": "procurador", "tipo": "pessoa", "id": PESSOA, "de_tipo": "pessoa", "de_id": OUTRA_PESSOA}),
        proposta("p3", imovel="IMV3"),
        ev("p3", "parte_vinculada_ao_lead", {"lado": "vendedor", "cliente_id": OUTRA_PESSOA}),
        ev("p3", "conjuge_vinculado", {"conjuge_de": OUTRA_PESSOA, "cliente_id": PESSOA}),
        ev("p3", "vinculo_do_conjuge_corrigido", {"conjuge_de": OUTRA_PESSOA, "cliente_id": PESSOA, "novo_cliente_id": None}),
    ])
    negs = {n["processo_id"]: n["papeis"] for n in ph.montar(f, ORG, PESSOA)["negociacoes"]}
    assert negs == {"p1": ["conjuge"], "p2": ["procurador"]}
