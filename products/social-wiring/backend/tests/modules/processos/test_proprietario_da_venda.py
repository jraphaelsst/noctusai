"""The house's owner is linked to the seller's record (owner 2026-12-18: "o proprietário da casa precisa ter o vinculo com o registro do
cliente vendedor, pra que esteja linkado a hora que acontecerem as negociações").

ONE link, kept in both directions, no second owner store (`imovel_proprietarios`, migration 183, origem `venda` from migration 436):

AC-PV1 a seller (person or company) linked to a sale that has an imóvel is registered as that imóvel's owner, origem `venda`, with the sale's
       id and ONE `proprietario_vinculado` event; a buyer is not.
AC-PV2 idempotent: the same seller linked again (in this or another sale of the same imóvel) registers nothing twice, no second event.
AC-PV3 taking the seller off the sale (or swapping it) does NOT remove the ownership: ownership is a fact about the imóvel; the swapped-in
       seller is registered too.
AC-PV4 a sale with no imóvel registers nothing; attaching the imóvel later registers the sellers it already has.
AC-PV10 only an OPEN sale (not ended -- concluded / cancelled / refused / withdrawn / superseded -- and not archived) registers its seller
       as owner: a seller of a closed sale no longer owns the house (tech-lead review 2026-12-18; the hand-over at closing is not this slice).
AC-PV5 the imóvel's registered owners not yet in the sale are SUGGESTED as sellers in the parties read (`sugestoes_de_vendedor`); nothing is
       linked by itself; once linked, or when the owner is the buyer of this sale, it is not suggested.
All data is synthetic."""
from __future__ import annotations

from app.modules.processos.leads_das_partes import EmpresaSW

from .conftest import ORG
from .test_envolvidos import ANA, BRUNO, CARLA, CNPJ_VALIDO, FIRMA, conjuge, envolvidos, gente, ligar, participante


def donos(mundo, codigo="AP001"):
    return sorted((d["tipo"], d["id"], d["origem"]) for d in mundo.leads_sw.proprietarios_do_imovel(ORG, codigo))


def eventos_de_dono(mundo):
    return [(e["evento"], e["codigo"], e["tipo"], e["id"]) for e in mundo.leads_sw.eventos_de_dono]


# --------------------------------------------------------------------------- AC-PV1


def test_ac_pv1_a_linked_seller_becomes_the_imoveis_owner_with_one_event_and_a_buyer_does_not(mundo):
    gente(mundo, ANA, BRUNO)
    mundo.leads_sw.adicionar_empresa(ORG, EmpresaSW(FIRMA, CNPJ_VALIDO, "Firma Exemplo Ltda", "Firma"))
    pid = mundo.registrar()
    assert ligar(mundo, pid, "vendedor", ANA).status_code == 200
    assert ligar(mundo, pid, "comprador", BRUNO).status_code == 200
    assert participante(mundo, pid, {"papel": "vendedor", "tipo": "empresa", "id": FIRMA}).status_code == 200
    assert donos(mundo) == sorted([("pessoa", ANA, "venda"), ("empresa", FIRMA, "venda")])
    assert eventos_de_dono(mundo) == [("proprietario_vinculado", "AP001", "pessoa", ANA), ("proprietario_vinculado", "AP001", "empresa", FIRMA)]
    [ana] = [d for d in mundo.leads_sw.proprietarios_do_imovel(ORG, "AP001") if d["id"] == ANA]
    assert ana["processo_id"] == pid


# --------------------------------------------------------------------------- AC-PV2


def test_ac_pv2_linking_the_same_seller_again_registers_nothing_twice(mundo):
    gente(mundo, ANA)
    z, w = mundo.registrar(), mundo.registrar()
    ligar(mundo, z, "vendedor", ANA)
    ligar(mundo, w, "vendedor", ANA)
    assert donos(mundo) == [("pessoa", ANA, "venda")]
    assert len(eventos_de_dono(mundo)) == 1


def test_ac_pv2_an_owner_already_registered_by_another_origin_keeps_it(mundo):
    gente(mundo, ANA)
    mundo.leads_sw.adicionar_dono(ORG, "AP001", "pessoa", ANA, origem="matricula")
    pid = mundo.registrar()
    ligar(mundo, pid, "vendedor", ANA)
    assert donos(mundo) == [("pessoa", ANA, "matricula")]
    assert eventos_de_dono(mundo) == []


# --------------------------------------------------------------------------- AC-PV3


def test_ac_pv3_taking_the_seller_off_keeps_the_ownership_and_the_swapped_in_seller_is_registered(mundo):
    gente(mundo, ANA, BRUNO, CARLA)
    pid = mundo.registrar()
    ligar(mundo, pid, "vendedor", ANA)
    mundo.ok(pid, "vinculo_da_parte_corrigido", {"lado": "vendedor", "cliente_id": ANA, "novo_cliente_id": BRUNO})
    mundo.ok(pid, "vinculo_da_parte_corrigido", {"lado": "vendedor", "cliente_id": BRUNO, "novo_cliente_id": None})
    assert donos(mundo) == sorted([("pessoa", ANA, "venda"), ("pessoa", BRUNO, "venda")])
    assert [e[0] for e in eventos_de_dono(mundo)] == ["proprietario_vinculado", "proprietario_vinculado"]


# --------------------------------------------------------------------------- AC-PV4


def test_ac_pv4_a_sale_without_imovel_registers_nothing_until_the_imovel_is_attached(mundo):
    gente(mundo, ANA)
    pid = mundo.registrar(imovel_codigo=None)
    ligar(mundo, pid, "vendedor", ANA)
    assert donos(mundo, "AP002") == [] and eventos_de_dono(mundo) == []
    mundo.ok(pid, "imovel_vinculado", {"imovel_codigo": "AP002"})
    assert donos(mundo, "AP002") == [("pessoa", ANA, "venda")]


# --------------------------------------------------------------------------- AC-PV5


def test_ac_pv5_registered_owners_are_suggested_as_sellers_never_linked_by_themselves(mundo):
    gente(mundo, ANA, BRUNO, CARLA)
    mundo.leads_sw.adicionar_empresa(ORG, EmpresaSW(FIRMA, CNPJ_VALIDO, "Firma Exemplo Ltda", "Firma"))
    mundo.leads_sw.adicionar_dono(ORG, "AP001", "pessoa", ANA, origem="matricula")
    mundo.leads_sw.adicionar_dono(ORG, "AP001", "empresa", FIRMA, origem="manual")
    mundo.leads_sw.adicionar_dono(ORG, "AP001", "pessoa", CARLA, origem="manual")
    pid = mundo.registrar()
    ligar(mundo, pid, "comprador", CARLA)                       # the owner is the buyer here: not offered as seller
    d = envolvidos(mundo, pid)
    sugeridos = [(s["tipo"], s["id"], s["origem"], s["nome"]) for s in d["sugestoes_de_vendedor"]]
    assert sugeridos == [("pessoa", ANA, "matricula", "Ana Exemplo"), ("empresa", FIRMA, "manual", "Firma Exemplo Ltda")]
    assert d["lados"]["vendedor"] == []                          # nothing linked by itself
    assert CNPJ_VALIDO not in str(d["sugestoes_de_vendedor"])
    ligar(mundo, pid, "vendedor", ANA)
    assert [s["id"] for s in envolvidos(mundo, pid)["sugestoes_de_vendedor"]] == [FIRMA]


# --------------------------------------------------------------------------- AC-PV10


def test_ac_pv10_a_cancelled_sale_registers_no_owner(mundo):
    gente(mundo, ANA)
    pid = mundo.registrar()
    mundo.aceitar(pid)
    mundo.ok(pid, "processo_cancelado", {"motivo": "Desistiu"})
    assert ligar(mundo, pid, "vendedor", ANA).status_code == 409     # a closed sale takes no party
    assert donos(mundo) == [] and eventos_de_dono(mundo) == []


def test_ac_pv10_an_archived_sale_registers_no_owner_even_through_the_policy(mundo):
    """The policy itself refuses a closed or archived sale, so no future command (or a replay) can register through one."""
    from app.modules.processos.domain import Decisao

    gente(mundo, ANA)
    pid = mundo.registrar()
    mundo.ok(pid, "processo_arquivado", {"motivo": "Duplicada"})
    p = mundo.servico.carregar(ORG, pid)
    assert p.arquivado
    d = Decisao()
    d.eventos.append(("parte_vinculada_ao_lead", {"lado": "vendedor", "cliente_id": ANA}))
    mundo.servico._registrar_proprietarios(type("C", (), {"org_id": ORG, "user_id": None})(), p, d)
    assert donos(mundo) == [] and eventos_de_dono(mundo) == []


# --------------------------------------------------------------------------- the owner's spouse (owner 2026-12-21)


def test_the_suggested_owner_names_the_spouse_and_the_spouse_is_offered_once_the_owner_sells(mundo):
    gente(mundo, BRUNO)
    gente(mundo, ANA, over={ANA: {"conjuge_cliente_id": BRUNO}})
    mundo.leads_sw.adicionar_dono(ORG, "AP001", "pessoa", ANA, origem="vista")
    pid = mundo.registrar()
    [s] = envolvidos(mundo, pid)["sugestoes_de_vendedor"]
    assert (s["id"], s["origem"], s["conjuge"]["cliente_id"], s["conjuge"]["nome"]) == (ANA, "vista", BRUNO, "Bruno Exemplo")
    assert envolvidos(mundo, pid)["sugestoes_de_conjuge"] == []                    # nobody is a party yet
    ligar(mundo, pid, "vendedor", ANA)
    d = envolvidos(mundo, pid)
    assert [(x["cliente_id"], x["conjuge"]["cliente_id"], x["processo_id"]) for x in d["sugestoes_de_conjuge"]] == [(ANA, BRUNO, None)]
    assert d["lados"]["vendedor"][0]["conjuge"] is None                             # offered, never linked by itself


def test_the_same_spouse_known_from_another_sale_is_offered_once_with_the_regime(mundo):
    gente(mundo, BRUNO)
    gente(mundo, ANA, over={ANA: {"conjuge_cliente_id": BRUNO}})
    z, w = mundo.registrar(), mundo.registrar()
    ligar(mundo, z, "vendedor", ANA)
    conjuge(mundo, z, ANA, BRUNO, regime_de_bens="comunhao_parcial")
    ligar(mundo, w, "vendedor", ANA)
    assert [(x["conjuge"]["cliente_id"], x["processo_id"], x["regime_de_bens"]) for x in envolvidos(mundo, w)["sugestoes_de_conjuge"]] == [
        (BRUNO, z, "comunhao_parcial")]
