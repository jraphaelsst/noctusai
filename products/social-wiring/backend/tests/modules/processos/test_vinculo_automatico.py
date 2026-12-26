"""The links a sale makes BY ITSELF (owner 2026-12-26: "os links devem ser feitos ... tudo linkado à negociação, que tem os links com as pessoas e
imóveis envolvidos"): the card_hub atendimento about its property when the lead has none, the people who sign on each side of that card, and the
sweep that does both for the open sales nobody touched since. All data is synthetic."""
from __future__ import annotations

import uuid
from dataclasses import replace

from noctusai_lib.domain.event_store import NewEvent

from app.modules.processos import vinculo_automatico
from app.modules.processos.atendimentos import Atendimento, PessoaDoCard
from app.modules.processos.leads_das_partes import PessoaSW

from .conftest import GILSON, ORG, OUTRA_ORG

COMPRADORA, CONJUGE, VENDEDOR, HOMONIMO = (str(uuid.UUID(int=i)) for i in (11, 12, 13, 14))
CPF = "529.982.247-25"


def card(mundo, *, imoveis=("AP001",), org=ORG, comprador=(), vendedor=(), **over) -> Atendimento:
    a = Atendimento(id=str(uuid.uuid4()), cliente_id=str(uuid.uuid4()), cliente_nome="Pessoa Exemplo", imoveis=tuple(imoveis),
                    criado_em="2026-11-01T10:00:00+00:00", **over)
    mundo.atendimentos.adicionar(org, a)
    mundo.atendimentos.lados[a.id] = {k: list(v) for k, v in (("comprador", comprador), ("vendedor", vendedor)) if v}
    return a


def gente(mundo, *ids, org=ORG, **over) -> None:
    for cid in ids:
        mundo.leads_sw.adicionar(org, PessoaSW(cliente_id=cid, nome="Exemplo", **over))


def atendimento_de(mundo, pid):
    return mundo.servico.carregar(ORG, pid).atendimento


def partes(mundo, pid):
    return sorted((e["papel"], e["id"], e.get("como")) for e in mundo.servico.carregar(ORG, pid).envolvidos if e["papel"] in ("comprador", "vendedor"))


def venda_antiga(mundo, *, terminal_por=None) -> str:
    """A sale born before the lead was required: no `caso_id`, nothing fired for it since."""
    modelo = mundo.servico.carregar(ORG, mundo.registrar(imovel_codigo="AP002")).eventos[0].data
    pid = str(uuid.uuid4())
    antigo = {**{k: v for k, v in modelo.items() if k != "caso_id"}, "imovel_codigo": "AP001"}
    assert mundo.es.append(ORG, "processo_venda", pid, [NewEvent("proposta_registrada", antigo, metadata={"actor_id": GILSON})], expected_version=0).ok
    return pid


# --------------------------------------------------------------------------- rule 1: the atendimento


def test_a_lead_without_atendimento_takes_the_one_open_atendimento_about_the_property(mundo):
    a = card(mundo)
    card(mundo, imoveis=("AP002",))
    pid = mundo.registrar()
    v = atendimento_de(mundo, pid)
    assert (v["atendimento_id"], v["como"]) == (a.id, "automatico")


def test_two_atendimentos_about_the_property_or_a_lead_busy_elsewhere_link_nothing(mundo):
    card(mundo), card(mundo)
    assert atendimento_de(mundo, mundo.registrar()) is None
    mundo.atendimentos.linhas.clear()
    caso = mundo.caso()
    mundo.atendimentos.adicionar(ORG, Atendimento(id=str(uuid.uuid4()), cliente_id=mundo.lead.carregar(ORG, caso).cliente_id, cliente_nome="X",
                                                  imoveis=("AP002",)))
    card(mundo)                                                   # someone else's card about AP001: this lead's buyer is busy on another one
    assert atendimento_de(mundo, mundo.registrar(caso_id=caso)) is None


def test_an_archived_or_foreign_card_about_the_property_is_not_taken(mundo):
    card(mundo, arquivado=True), card(mundo, org=OUTRA_ORG)
    assert atendimento_de(mundo, mundo.registrar()) is None


# --------------------------------------------------------------------------- rule 2: the people


def test_the_card_people_are_linked_in_the_same_append_when_the_cpf_matches(mundo):
    gente(mundo, COMPRADORA, CONJUGE, VENDEDOR)
    card(mundo, comprador=[PessoaDoCard(COMPRADORA, cpf="52998224725"), PessoaDoCard(CONJUGE)], vendedor=[PessoaDoCard(VENDEDOR)])
    pid = mundo.registrar(comprador_documento=CPF)
    assert partes(mundo, pid) == [("comprador", COMPRADORA, "automatico"), ("comprador", CONJUGE, "automatico"), ("vendedor", VENDEDOR, "automatico")]
    p = mundo.servico.carregar(ORG, pid)
    feitos = [e for e in p.eventos if e.tipo in ("atendimento_vinculado", "parte_vinculada_ao_lead")]
    assert len(feitos) == 4 and {e.ator_kind for e in feitos} == {"user"}            # written by the create itself, not a later pass
    assert all(set(e.data) == {"lado", "cliente_id", "lead_id", "como"} for e in p.eventos if e.tipo == "parte_vinculada_ao_lead")


def test_the_exact_name_matches_when_there_is_no_cpf_and_a_shared_name_glues_nobody(mundo):
    gente(mundo, COMPRADORA, HOMONIMO, VENDEDOR)
    card(mundo, comprador=[PessoaDoCard(COMPRADORA, nome="Maria Compradora")], vendedor=[PessoaDoCard(VENDEDOR)])
    assert partes(mundo, mundo.registrar(comprador_nome="  maria  COMPRADORA ")) == [("comprador", COMPRADORA, "automatico"), ("vendedor", VENDEDOR, "automatico")]
    mundo.atendimentos.linhas.clear()
    card(mundo, comprador=[PessoaDoCard(COMPRADORA, nome="Maria Compradora"), PessoaDoCard(HOMONIMO, nome_cadastro="Maria Compradora")],
         vendedor=[PessoaDoCard(VENDEDOR)])
    assert partes(mundo, mundo.registrar(caso_id=mundo.caso())) == [("vendedor", VENDEDOR, "automatico")]


def test_a_buyer_the_card_does_not_know_is_left_for_the_team(mundo):
    gente(mundo, COMPRADORA)
    card(mundo, comprador=[PessoaDoCard(COMPRADORA, nome="Outra Pessoa", cpf="11144477735")])
    pid = mundo.registrar(comprador_documento=CPF)
    assert atendimento_de(mundo, pid) is not None and partes(mundo, pid) == []


def test_a_person_of_another_org_or_merged_is_never_linked(mundo):
    gente(mundo, VENDEDOR, org=OUTRA_ORG)
    gente(mundo, COMPRADORA, unificado_para=CONJUGE)
    card(mundo, comprador=[PessoaDoCard(COMPRADORA)], vendedor=[PessoaDoCard(VENDEDOR)])
    assert partes(mundo, mundo.registrar()) == []


def test_the_team_pick_brings_the_people_and_a_side_the_team_decided_stays(mundo):
    gente(mundo, COMPRADORA, VENDEDOR, HOMONIMO)
    a, b = card(mundo, comprador=[PessoaDoCard(COMPRADORA, nome="Maria Compradora")], vendedor=[PessoaDoCard(VENDEDOR)]), card(mundo)
    pid = mundo.registrar()
    assert atendimento_de(mundo, pid) is None
    mundo.ok(pid, "parte_vinculada_ao_lead", {"lado": "vendedor", "cliente_id": HOMONIMO})
    mundo.ok(pid, "atendimento_vinculado", {"atendimento_id": a.id})
    assert partes(mundo, pid) == [("comprador", COMPRADORA, "automatico"), ("vendedor", HOMONIMO, "escolha_da_equipe")]
    assert atendimento_de(mundo, pid)["atendimento_id"] == a.id != b.id


# --------------------------------------------------------------------------- the sweep


def test_the_sweep_links_an_old_sale_once_and_counts_what_it_did(mundo):
    gente(mundo, COMPRADORA, VENDEDOR)
    a = card(mundo, comprador=[PessoaDoCard(COMPRADORA)], vendedor=[PessoaDoCard(VENDEDOR)])
    pid = venda_antiga(mundo)
    assert atendimento_de(mundo, pid) is None
    t = vinculo_automatico.vincular_pendentes(mundo.servico)
    assert atendimento_de(mundo, pid)["atendimento_id"] == a.id and t["atendimentos"] >= 1 and t["partes"] >= 2 and t["falhas"] == 0
    p = mundo.servico.carregar(ORG, pid)
    assert all(e.ator_kind == "system" for e in p.eventos[1:])
    versao = p.versao
    again = vinculo_automatico.vincular_pendentes(mundo.servico)
    assert mundo.servico.carregar(ORG, pid).versao == versao and again["atendimentos"] == again["partes"] == 0


def test_the_sweep_leaves_archived_sales_and_orgs_it_was_not_asked_about(mundo):
    card(mundo)
    pid = venda_antiga(mundo)
    assert vinculo_automatico.vincular_pendentes(mundo.servico, [OUTRA_ORG])["vendas"] == 0
    mundo.ok(pid, "processo_arquivado", {"motivo": "teste"})
    vinculo_automatico.vincular_pendentes(mundo.servico)
    assert atendimento_de(mundo, pid) is None


def test_a_card_hub_down_during_the_sweep_never_raises_and_links_nothing(mundo):
    pid = mundo.registrar()
    card(mundo)
    mundo.atendimentos.falha = RuntimeError("fora do ar")
    t = vinculo_automatico.vincular_pendentes(mundo.servico)
    assert t["atendimentos"] == 0 and t["vendas"] >= 1 and atendimento_de(mundo, pid) is None


# --------------------------------------------------------------------------- the pure rule


def test_cpf_first_then_exact_name():
    a, b = PessoaDoCard("a", nome="Ana Souza", cpf="52998224725"), PessoaDoCard("b", nome="Ana Souza")
    assert vinculo_automatico.quem_assina(vinculo_automatico.Identidade(cpf=CPF), [a, b]) == ([a, b], None)
    assert vinculo_automatico.quem_assina(vinculo_automatico.Identidade(nome="ANA souza"), [a, b]) == ([], "nome_ambiguo")
    assert vinculo_automatico.quem_assina(vinculo_automatico.Identidade(cpf="111.444.777-35", nome="Ana Souza"), [a, b]) == ([a, b], None)
    assert vinculo_automatico.quem_assina(vinculo_automatico.Identidade(nome="Beto"), [a]) == ([], "sem_correspondencia")
    assert vinculo_automatico.quem_assina(None, [replace(a)]) == ([a], None)
