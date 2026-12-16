"""Each party of the sale linked to its Social Wiring lead (owner decision 2026-12-16: SW is the source of truth for people).

AC-PL1 one search box finds a person by name (accents/case ignored), phone (typed any way), e-mail, CPF or RG; at most 10 options; masked.
AC-PL2 choosing an option links the person to a side as a FACT of the sale (ids/enums only, who/when); swap and unlink are corrections.
AC-PL3 a person of another org, a merged person, a person already on the sale, are refused by name; a broker cannot link.
AC-PL4 the files SW holds for a linked person (uploads, certidões) COUNT in the checklist and are listed, openable, from the sale.
AC-PL5 the buyer the proposal came from is SUGGESTED (never linked by itself).
All data is synthetic."""
from __future__ import annotations

import uuid
from datetime import date
from urllib.parse import quote

from app.modules.card_hub.contrato_gerador.dados import Certidao
from app.modules.processos.leads_das_partes import DocumentoSW, PessoaSW

from .conftest import CORRETOR_A, GILSON, ORG, OUTRA_ORG
from .test_documentos_do_card import CERTIDOES_DO_CHECKLIST, faltam, no_card, sem

FULANA = "11111111-1111-4111-8111-111111111111"
BELTRANO = "22222222-2222-4222-8222-222222222222"
SICRANO = "33333333-3333-4333-8333-333333333333"


def pessoa(mundo, cid=FULANA, org=ORG, **over):
    base = dict(cliente_id=cid, nome="Fulána de Exemplo", telefone="+5511987654321", email="fulana@exemplo.invalid", cpf="529.982.247-25",
                rg="12.345.678-9", lead_status="em_atendimento", corretor="Corretor A", lead_em="2026-12-01T10:00:00+00:00")
    base.update(over)
    return PessoaSW(**base)


def adicionar(mundo, cid=FULANA, org=ORG, *, arquivos=(), certidoes=(), **over):
    return mundo.leads_sw.adicionar(org, pessoa(mundo, cid, org, **over), arquivos=arquivos, certidoes=certidoes)


def busca(mundo, pid, q, user=GILSON):
    r = mundo.get(f"/{pid}/partes/leads/busca?q={quote(q)}", user)
    assert r.status_code == 200, r.text
    return r.json()["data"]["candidatos"]


def partes(mundo, pid):
    r = mundo.get(f"/{pid}/partes/leads")
    assert r.status_code == 200, r.text
    return r.json()["data"]


def ligar(mundo, pid, lado, cid, user=GILSON):
    return mundo.comando(pid, "parte_vinculada_ao_lead", {"lado": lado, "cliente_id": cid}, user)


def fatos(mundo, pid):
    return [e for e in mundo.servico.carregar(ORG, pid).eventos if e.tipo in ("parte_vinculada_ao_lead", "vinculo_da_parte_corrigido")]


# --------------------------------------------------------------------------- AC-PL1 search


def test_ac_pl1_search_finds_by_name_phone_email_cpf_and_rg_and_masks_every_number(mundo):
    adicionar(mundo)
    adicionar(mundo, BELTRANO, nome="Beltrano Outro", telefone="+5521911112222", email="beltrano@exemplo.invalid", cpf=None, rg=None)
    pid = mundo.registrar()
    for q in ("fulana", "FULÁNA de", "(11) 98765-4321", "fulana@exemplo", "52998224725", "529.982.247-25", "12345678"):
        achados = busca(mundo, pid, q)
        assert [c["cliente_id"] for c in achados] == [FULANA], q
    [c] = busca(mundo, pid, "fulana")
    assert c["cpf"] == "***.982.247-**" and c["telefone"] == "•••• 4321" and c["rg"] == "•••789" and c["email"] == "f•••@exemplo.invalid"
    assert c["lead_status"] == "em_atendimento" and c["corretor"] == "Corretor A" and c["lado_nesta_venda"] is None
    texto = str(achados)
    assert "52998224725" not in texto and "987654321" not in texto


def test_ac_pl1_search_needs_three_letters_lists_at_most_ten_and_never_another_orgs_people(mundo):
    for i in range(12):
        adicionar(mundo, str(uuid.uuid4()), nome=f"Fulana {i:02d}")
    adicionar(mundo, str(uuid.uuid4()), OUTRA_ORG, nome="Fulana Lá Fora")
    pid = mundo.registrar()
    assert busca(mundo, pid, "fu") == []
    achados = busca(mundo, pid, "fulana")
    assert len(achados) == 10 and all("Lá Fora" not in c["nome"] for c in achados)


# --------------------------------------------------------------------------- AC-PL2 link, swap, unlink


def test_ac_pl2_choosing_an_option_links_the_person_as_a_fact_and_the_screen_shows_it_masked(mundo):
    adicionar(mundo)
    pid = mundo.registrar()
    r = ligar(mundo, pid, "vendedor", FULANA)
    assert r.status_code == 200, r.text
    [f] = fatos(mundo, pid)
    assert f.tipo == "parte_vinculada_ao_lead" and f.ator_id == GILSON
    assert f.data == {"lado": "vendedor", "cliente_id": FULANA, "lead_id": None, "como": "escolha_da_equipe"}   # ids and enums only
    d = partes(mundo, pid)
    [v] = d["vendedor"]
    assert v["cliente_id"] == FULANA and v["nome"] == "Fulána de Exemplo" and v["cpf"] == "***.982.247-**" and v["por"] == "Gilson" and v["em"]
    assert d["comprador"] == []
    assert busca(mundo, pid, "fulana")[0]["lado_nesta_venda"] == "vendedor"


def test_ac_pl2_a_person_is_swapped_or_taken_off_by_a_correction(mundo):
    adicionar(mundo)
    adicionar(mundo, BELTRANO, nome="Beltrano Outro")
    pid = mundo.registrar()
    mundo.ok(pid, "parte_vinculada_ao_lead", {"lado": "comprador", "cliente_id": FULANA})
    mundo.ok(pid, "vinculo_da_parte_corrigido", {"lado": "comprador", "cliente_id": FULANA, "novo_cliente_id": BELTRANO})
    assert [v["cliente_id"] for v in partes(mundo, pid)["comprador"]] == [BELTRANO]
    mundo.ok(pid, "vinculo_da_parte_corrigido", {"lado": "comprador", "cliente_id": BELTRANO})
    assert partes(mundo, pid)["comprador"] == []
    assert [f.tipo for f in fatos(mundo, pid)] == ["parte_vinculada_ao_lead", "vinculo_da_parte_corrigido", "vinculo_da_parte_corrigido"]


def test_ac_pl2_a_couple_is_two_people_on_the_same_side(mundo):
    adicionar(mundo)
    adicionar(mundo, BELTRANO, nome="Beltrano Outro")
    pid = mundo.registrar()
    mundo.ok(pid, "parte_vinculada_ao_lead", {"lado": "vendedor", "cliente_id": FULANA})
    mundo.ok(pid, "parte_vinculada_ao_lead", {"lado": "vendedor", "cliente_id": BELTRANO})
    assert [v["cliente_id"] for v in partes(mundo, pid)["vendedor"]] == [FULANA, BELTRANO]


# --------------------------------------------------------------------------- AC-PL3 refusals


def test_ac_pl3_refusals_are_named(mundo):
    adicionar(mundo)
    adicionar(mundo, SICRANO, OUTRA_ORG, nome="De Fora")
    adicionar(mundo, BELTRANO, nome="Unificado", unificado_para=FULANA)
    pid = mundo.registrar()
    assert ligar(mundo, pid, "vendedor", SICRANO).json()["code"] == "lead_nao_encontrado"            # another org's person: "not found"
    assert ligar(mundo, pid, "vendedor", str(uuid.uuid4())).json()["code"] == "lead_nao_encontrado"
    r = ligar(mundo, pid, "vendedor", BELTRANO)
    assert r.status_code == 422 and r.json()["code"] == "lead_unificado"
    mundo.ok(pid, "parte_vinculada_ao_lead", {"lado": "vendedor", "cliente_id": FULANA})
    r = ligar(mundo, pid, "comprador", FULANA)
    assert r.status_code == 409 and r.json()["code"] == "parte_ja_vinculada"
    r = mundo.comando(pid, "vinculo_da_parte_corrigido", {"lado": "comprador", "cliente_id": FULANA})
    assert r.status_code == 409 and r.json()["code"] == "parte_sem_vinculo"
    r = mundo.comando(pid, "parte_vinculada_ao_lead", {"lado": "terceiro", "cliente_id": FULANA})
    assert r.status_code == 422
    assert len(fatos(mundo, pid)) == 1


def test_ac_pl3_a_broker_cannot_link_nor_read_the_parties_leads(mundo):
    adicionar(mundo)
    pid = mundo.registrar()
    r = ligar(mundo, pid, "vendedor", FULANA, user=CORRETOR_A)
    assert r.status_code == 403
    assert mundo.get(f"/{pid}/partes/leads", CORRETOR_A).status_code == 403
    assert mundo.get(f"/{pid}/partes/leads/busca?q=fulana", CORRETOR_A).status_code == 403
    assert mundo.get(f"/{pid}/documentos-dos-leads", CORRETOR_A).status_code == 403


# --------------------------------------------------------------------------- AC-PL4 the lead's files count


def _certidao(tipo, rid):
    return Certidao(tipo=tipo, resultado="negativa", numero=None, emitida_em=date(2026, 12, 1), validade_ate=None, consulta_tipo_documento="cpf",
                    resultado_id=rid)


def test_ac_pl4_the_linked_sellers_files_and_certidoes_count_and_are_listed(mundo):
    certidao = next(c for c in CERTIDOES_DO_CHECKLIST if c != "certidao_certidao_unica_sp")
    tipo = certidao.removeprefix("certidao_")
    pid = sem(mundo, "identidade_vendedor", certidao, "comprovante_endereco_vendedor")
    no_card(mundo)                                                                   # the linked card holds nothing
    assert {"identidade_vendedor", certidao, "comprovante_endereco_vendedor"} <= set(faltam(mundo, pid))
    adicionar(mundo, arquivos=[DocumentoSW("cliente", "doc-cnh", FULANA, "cnh", "cnh.pdf"), DocumentoSW("certidao", "res-1", FULANA, tipo, "Certidão")],
              certidoes=[_certidao(tipo, "res-1")])
    mundo.ok(pid, "parte_vinculada_ao_lead", {"lado": "vendedor", "cliente_id": FULANA})
    falta = faltam(mundo, pid)
    assert "identidade_vendedor" not in falta and certidao not in falta and "comprovante_endereco_vendedor" in falta
    r = mundo.get(f"/{pid}/documentos-dos-leads")
    assert r.status_code == 200, r.text
    linhas = {x["chave"]: x for x in r.json()["data"]["linhas"]}
    assert linhas["identidade_vendedor"]["completo"] and linhas["identidade_vendedor"]["documentos"] == [
        {"origem": "cliente", "documento_id": "doc-cnh", "cliente_id": FULANA, "pessoa": "Fulána de Exemplo", "tipo": "cnh", "nome": "cnh.pdf", "criado_em": None}]
    assert linhas[certidao]["documento_ids"] == ["res-1"]


def test_ac_pl4_every_linked_person_of_the_side_must_hold_the_file(mundo):
    pid = sem(mundo, "identidade_vendedor")
    no_card(mundo)
    adicionar(mundo, arquivos=[DocumentoSW("cliente", "doc-rg", FULANA, "rg")])
    adicionar(mundo, BELTRANO, nome="Beltrano Outro")
    mundo.ok(pid, "parte_vinculada_ao_lead", {"lado": "vendedor", "cliente_id": FULANA})
    mundo.ok(pid, "parte_vinculada_ao_lead", {"lado": "vendedor", "cliente_id": BELTRANO})
    assert faltam(mundo, pid)["identidade_vendedor"]["falta_de"] == ["Beltrano Outro"]


def test_ac_pl4_a_file_opens_only_when_it_belongs_to_a_person_linked_to_this_sale(mundo):
    adicionar(mundo, arquivos=[DocumentoSW("cliente", "doc-rg", FULANA, "rg")])
    adicionar(mundo, BELTRANO, nome="Beltrano Outro", arquivos=[DocumentoSW("cliente", "doc-alheio", BELTRANO, "rg")])
    pid = mundo.registrar()
    mundo.ok(pid, "parte_vinculada_ao_lead", {"lado": "vendedor", "cliente_id": FULANA})
    r = mundo.post(f"/{pid}/documentos-dos-leads/cliente/doc-rg/acesso", {})
    assert r.status_code == 200, r.text
    assert r.json()["data"]["url"].endswith("/cliente/doc-rg") and mundo.leads_sw.acessos == [(ORG, "cliente", "doc-rg")]
    r = mundo.post(f"/{pid}/documentos-dos-leads/cliente/doc-alheio/acesso", {})
    assert r.status_code == 404 and r.json()["code"] == "documento_do_lead_nao_encontrado"
    assert mundo.post(f"/{pid}/documentos-dos-leads/outra/doc-rg/acesso", {}).status_code == 404


# --------------------------------------------------------------------------- AC-PL5 the proposal's lead is suggested


def test_ac_pl5_the_person_the_proposal_came_from_is_suggested_never_linked_by_itself(mundo):
    pid = mundo.registrar()
    caso = mundo.lead.carregar(ORG, mundo.servico.carregar(ORG, pid).caso_id)
    adicionar(mundo, caso.cliente_id, nome="Compradora do Lead")
    d = partes(mundo, pid)
    assert d["comprador"] == [] and d["sugestao_comprador"]["cliente_id"] == caso.cliente_id and fatos(mundo, pid) == []
    mundo.ok(pid, "parte_vinculada_ao_lead", {"lado": "comprador", "cliente_id": caso.cliente_id})
    assert partes(mundo, pid)["sugestao_comprador"] is None


# --------------------------------------------------------------------------- AC-PL6 the lead travels with the link; the person's atendimentos


def _atendimento(mundo, cliente, imoveis=("AP001",), **over):
    from app.modules.processos.atendimentos import Atendimento

    return mundo.atendimentos.adicionar(ORG, Atendimento(id=str(uuid.uuid4()), cliente_id=cliente, cliente_nome="Fulána de Exemplo", imoveis=tuple(imoveis),
                                                         criado_em="2026-12-01T10:00:00+00:00", **over))


def test_ac_pl6_the_persons_lead_is_recorded_with_the_link_and_shown(mundo):
    adicionar(mundo, lead_id="44444444-4444-4444-8444-444444444444")
    pid = mundo.registrar()
    mundo.ok(pid, "parte_vinculada_ao_lead", {"lado": "comprador", "cliente_id": FULANA})
    [f] = fatos(mundo, pid)
    assert f.data["lead_id"] == "44444444-4444-4444-8444-444444444444"
    [v] = partes(mundo, pid)["comprador"]
    assert v["lead_vinculado_id"] == v["lead_id"] == "44444444-4444-4444-8444-444444444444"


def test_ac_pl6_each_option_shows_the_persons_atendimentos_and_whether_one_is_about_this_property(mundo):
    adicionar(mundo)
    adicionar(mundo, BELTRANO, nome="Fulána de Exemplo", cpf=None)                   # a homonym
    pid = mundo.registrar()
    _atendimento(mundo, FULANA)
    _atendimento(mundo, BELTRANO, imoveis=("AP777",))
    por_id = {c["cliente_id"]: c for c in busca(mundo, pid, "fulana")}
    assert por_id[FULANA]["atendimento_do_imovel"] and por_id[FULANA]["atendimentos"][0]["imoveis"] == ["AP001"]
    assert not por_id[BELTRANO]["atendimento_do_imovel"] and por_id[BELTRANO]["atendimentos"][0]["imoveis"] == ["AP777"]


def test_ac_pl6_the_one_atendimento_of_a_linked_person_on_this_property_is_suggested_never_linked(mundo):
    adicionar(mundo)
    pid = mundo.registrar()
    a = _atendimento(mundo, FULANA)
    assert partes(mundo, pid)["atendimento_sugerido"] is None                         # nobody linked yet
    mundo.ok(pid, "parte_vinculada_ao_lead", {"lado": "comprador", "cliente_id": FULANA})
    assert partes(mundo, pid)["atendimento_sugerido"]["atendimento_id"] == a.id
    assert mundo.servico.carregar(ORG, pid).atendimento is None
    _atendimento(mundo, FULANA)                                                       # two on the property: the team picks
    assert partes(mundo, pid)["atendimento_sugerido"] is None


# --------------------------------------------------------------------------- AC-PL7 nobody found: create the person in SW


def test_ac_pl7_a_person_nobody_found_is_created_in_sw_and_then_linked(mundo):
    pid = mundo.registrar()
    r = mundo.post(f"/{pid}/partes/leads/cadastro", {"nome": "Pessoa Nova Exemplo", "telefone": "(11) 90000-3333"})
    assert r.status_code == 201, r.text
    nova = r.json()["data"]
    assert nova["nome"] == "Pessoa Nova Exemplo" and nova["telefone"] == "•••• 3333" and nova["lead_id"]
    assert mundo.leads_sw.cadastros == [(ORG, "Pessoa Nova Exemplo", "(11) 90000-3333", "AP001")]   # about the sale's property
    mundo.ok(pid, "parte_vinculada_ao_lead", {"lado": "comprador", "cliente_id": nova["cliente_id"]})
    assert partes(mundo, pid)["comprador"][0]["cliente_id"] == nova["cliente_id"]


def test_ac_pl7_creating_needs_a_contact_and_staff(mundo):
    pid = mundo.registrar()
    r = mundo.post(f"/{pid}/partes/leads/cadastro", {"nome": "Pessoa Nova"})
    assert r.status_code == 422 and r.json()["code"] == "cadastro_sem_contato"
    assert mundo.post(f"/{pid}/partes/leads/cadastro", {"nome": "Pessoa Nova", "email": "p@exemplo.invalid"}, CORRETOR_A).status_code == 403
    assert mundo.leads_sw.cadastros == []


# --------------------------------------------------------------------------- AC-PL8 certidões emitted for nobody are offered to the person


def test_ac_pl8_consultas_attached_to_nobody_matching_a_linked_person_are_offered_and_attached_on_confirm(mundo):
    from app.modules.processos.leads_das_partes import ConsultaSolta

    adicionar(mundo)
    pid = mundo.registrar()
    hoje = mundo.servico.hoje().isoformat()
    mundo.leads_sw.soltas[ORG] = [ConsultaSolta("c-cpf", "OUTRO NOME", "52998224725", "cpf", hoje, 12),
                                  ConsultaSolta("c-nome", "FULANA DE EXEMPLO", "11144477735", "cpf", hoje, 12),
                                  ConsultaSolta("c-alheia", "Ninguem Daqui", "39053344705", "cpf", hoje, 12),
                                  ConsultaSolta("c-velha", "Fulana de Exemplo", None, "cpf", "2020-01-01T00:00:00+00:00", 3)]
    assert mundo.get(f"/{pid}/partes/leads/certidoes-soltas").json()["data"]["consultas"] == []      # nobody linked: nothing offered
    mundo.ok(pid, "parte_vinculada_ao_lead", {"lado": "vendedor", "cliente_id": FULANA})
    oferta = {o["consulta_id"]: o for o in mundo.get(f"/{pid}/partes/leads/certidoes-soltas").json()["data"]["consultas"]}
    assert set(oferta) == {"c-cpf", "c-nome"}
    assert oferta["c-cpf"]["motivo"] == "documento" and oferta["c-nome"]["motivo"] == "nome" and oferta["c-cpf"]["documento"] == "***.982.247-**"
    assert oferta["c-cpf"]["para"] == {"cliente_id": FULANA, "nome": "Fulána de Exemplo", "lado": "vendedor"}
    assert mundo.leads_sw.vinculadas == []                                            # offered, never attached by itself
    r = mundo.post(f"/{pid}/partes/leads/certidoes-soltas/c-cpf/vincular", {"cliente_id": FULANA})
    assert r.status_code == 200, r.text
    assert mundo.leads_sw.vinculadas == [(ORG, "c-cpf", FULANA)]
    r = mundo.post(f"/{pid}/partes/leads/certidoes-soltas/c-alheia/vincular", {"cliente_id": FULANA})
    assert r.status_code == 404 and r.json()["code"] == "certidao_solta_nao_encontrada"
