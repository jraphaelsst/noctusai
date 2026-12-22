"""The sale's link to its card_hub atendimento, and 'Gerar minuta' reading from it (owner decision 2026-12-14).

The link is a FACT of the sale (`atendimento_vinculado`, corrected by `vinculo_do_atendimento_corrigido`), made by itself only when exactly ONE
open atendimento of the lead is about the sale's property; otherwise the team picks. The card's data is read at generation time and only fills
what the sale lacks: the accepted composition is the price and the payment, what the team confirmed wins for the parties, and every difference
is shown. All data is synthetic."""
from __future__ import annotations

import uuid
from dataclasses import replace
from decimal import Decimal

import pytest
from noctusai_lib.integrations.docx_render import get_docx_render_adapter

from app.modules.processos.atendimentos import Atendimento, Conferencia, ContratoDoCard
from app.modules.processos.minuta_gerada import GeradorMinuta
from tests.modules.card_hub import contrato_gerador_fixtures as fx

from .conftest import CASO, CORRETOR_A, CORRETOR_B, GILSON, ORG, OUTRA_ORG, composicao_financiada, proposta

CONTRATO = "c0c0c0c0-0000-4000-8000-000000000001"


def lead(mundo, caso=CASO):
    c = mundo.lead.carregar(ORG, caso)
    return c.cliente_id, c.lead_ids[0]


def atendimento(mundo, *, imoveis=("AP001",), org=ORG, cliente=None, leads=(), contratos=(ContratoDoCard(CONTRATO, "Contrato"),), **over):
    a = Atendimento(id=over.pop("id", str(uuid.uuid4())), cliente_id=cliente or lead(mundo)[0], cliente_nome="Beltrana Exemplo", imoveis=tuple(imoveis),
                    contratos=tuple(contratos), criado_em="2026-11-01T10:00:00+00:00", **over)
    return mundo.atendimentos.adicionar(org, a, leads=leads)


def vinculos(mundo, pid):
    return [e for e in mundo.servico.carregar(ORG, pid).eventos if e.tipo in ("atendimento_vinculado", "vinculo_do_atendimento_corrigido")]


def tela(mundo, pid, q=""):
    r = mundo.get(f"/{pid}/atendimentos{q}")
    assert r.status_code == 200, r.text
    return r.json()["data"]


# --------------------------------------------------------------------------- by itself: exactly one


def test_one_open_atendimento_of_the_lead_about_the_property_is_linked_in_the_same_append(mundo):
    a = atendimento(mundo)
    atendimento(mundo, imoveis=("AP002",))                                        # the same person, another property: does not fit
    pid = mundo.registrar()
    [fato] = vinculos(mundo, pid)
    assert fato.tipo == "atendimento_vinculado" and fato.ator_id == CORRETOR_A
    assert fato.data == {"atendimento_id": a.id, "contrato_id": None, "como": "automatico", "anterior_atendimento_id": None}
    assert tela(mundo, pid)["vinculo"]["atendimento_id"] == a.id


def test_a_lead_row_finds_the_atendimento_too_and_the_answered_version_is_the_current_one(mundo):
    a = atendimento(mundo, cliente=str(uuid.uuid4()), leads=(lead(mundo)[1],), imoveis=("ap001 ",))
    r = mundo.post("", proposta(), CORRETOR_A)
    assert r.status_code == 201
    pid = r.json()["data"]["processo_id"]
    assert vinculos(mundo, pid)[0].data["atendimento_id"] == a.id
    assert r.json()["data"]["versao"] == mundo.servico.carregar(ORG, pid).versao


def test_a_merged_atendimento_is_answered_by_the_one_that_absorbed_it(mundo):
    vivo = atendimento(mundo, cliente=str(uuid.uuid4()))
    atendimento(mundo, substituida_por=vivo.id)
    assert vinculos(mundo, mundo.registrar())[0].data["atendimento_id"] == vivo.id


@pytest.mark.parametrize("cenario", ["nenhum", "dois", "outro_imovel", "negocia_outro_imovel", "arquivado", "de_outra_org"])
def test_zero_or_several_candidates_link_nothing(mundo, cenario):
    if cenario == "dois":
        atendimento(mundo), atendimento(mundo)
    elif cenario == "outro_imovel":
        atendimento(mundo, imoveis=("AP002",))
    elif cenario == "negocia_outro_imovel":
        atendimento(mundo, imoveis=("AP001", "AP002"), imovel_negociado="AP002")
    elif cenario == "arquivado":
        atendimento(mundo, arquivado=True)
    elif cenario == "de_outra_org":
        atendimento(mundo, org=OUTRA_ORG)
    pid = mundo.registrar()
    assert vinculos(mundo, pid) == [] and tela(mundo, pid)["vinculo"] is None


def test_the_link_is_tried_again_when_the_property_arrives_and_when_the_proposal_is_accepted(mundo):
    sem_imovel = mundo.registrar(imovel_codigo=None)
    tarde = mundo.registrar(imovel_codigo="AP002")
    a1, a2 = atendimento(mundo), atendimento(mundo, imoveis=("AP002",))
    mundo.ok(sem_imovel, "imovel_vinculado", {"imovel_codigo": "AP001"})
    assert vinculos(mundo, sem_imovel)[0].data["atendimento_id"] == a1.id
    mundo.aceitar(tarde)
    assert vinculos(mundo, tarde)[0].data["atendimento_id"] == a2.id


def test_a_card_hub_that_does_not_answer_never_blocks_the_sale(mundo, caplog):
    mundo.atendimentos.falha = RuntimeError("fora do ar")
    pid = mundo.registrar()
    assert vinculos(mundo, pid) == [] and "atendimento" in caplog.text


def test_the_same_create_sent_twice_links_once(mundo):
    atendimento(mundo)
    corpo, chave = proposta(), str(uuid.uuid4())
    r1 = mundo.post("", corpo, CORRETOR_A, chave=chave)
    mundo.repo.idem.clear()                                               # the answer was lost after the append
    atendimento(mundo)                                                            # and meanwhile a second one fits
    r2 = mundo.post("", corpo, CORRETOR_A, chave=chave)
    assert (r1.status_code, r2.status_code) == (201, 201), r2.text
    assert len(vinculos(mundo, r1.json()["data"]["processo_id"])) == 1


# --------------------------------------------------------------------------- the team picks, and corrects


def test_the_team_sees_the_candidates_and_picks_one(mundo):
    a, b = atendimento(mundo), atendimento(mundo)
    fora = atendimento(mundo, imoveis=("AP002",), imovel_negociado="AP002")
    so_do_imovel = atendimento(mundo, cliente=str(uuid.uuid4()))
    atendimento(mundo, org=OUTRA_ORG)
    pid = mundo.registrar()
    c = {x["atendimento_id"]: x for x in tela(mundo, pid)["candidatos"]}
    assert set(c) == {a.id, b.id, fora.id, so_do_imovel.id}
    assert c[a.id]["cliente_nome"] == "Beltrana Exemplo" and c[a.id]["do_lead"] and c[a.id]["pode_escolher"]
    assert not c[so_do_imovel.id]["do_lead"] and c[so_do_imovel.id]["pode_escolher"]
    assert not c[fora.id]["pode_escolher"] and c[fora.id]["imovel_codigo"] == "AP002"
    mundo.ok(pid, "atendimento_vinculado", {"atendimento_id": b.id})
    [fato] = vinculos(mundo, pid)
    assert fato.data == {"atendimento_id": b.id, "contrato_id": None, "como": "escolha_da_equipe", "anterior_atendimento_id": None}
    v = tela(mundo, pid)["vinculo"]
    assert (v["atendimento_id"], v["como"], v["por"]) == (b.id, "escolha_da_equipe", "Gilson")
    assert mundo.comando(pid, "atendimento_vinculado", {"atendimento_id": a.id}).json()["code"] == "atendimento_ja_vinculado"


def test_an_old_sale_without_a_lead_is_linked_by_the_same_action(mundo):
    from noctusai_lib.domain.event_store import NewEvent

    modelo = mundo.servico.carregar(ORG, mundo.registrar()).eventos[0].data
    pid = str(uuid.uuid4())
    antigo = {k: v for k, v in modelo.items() if k != "caso_id"}
    assert mundo.es.append(ORG, "processo_venda", pid, [NewEvent("proposta_registrada", antigo, metadata={"actor_id": GILSON})], expected_version=0).ok
    a = atendimento(mundo, cliente=str(uuid.uuid4()))
    assert [x["atendimento_id"] for x in tela(mundo, pid)["candidatos"]] == [a.id]
    mundo.ok(pid, "atendimento_vinculado", {"atendimento_id": a.id})
    assert tela(mundo, pid)["vinculo"]["atendimento_id"] == a.id


def test_a_name_finds_an_atendimento_that_has_neither_the_lead_nor_the_property(mundo):
    solto = atendimento(mundo, cliente=str(uuid.uuid4()), imoveis=())
    mundo.atendimentos.adicionar(ORG, replace(solto, cliente_nome="José D'Ávila"))
    pid = mundo.registrar()
    assert tela(mundo, pid)["candidatos"] == [] and tela(mundo, pid, "?q=jo")["candidatos"] == []
    assert [x["atendimento_id"] for x in tela(mundo, pid, "?q=jose%20d")["candidatos"]] == [solto.id]
    mundo.ok(pid, "atendimento_vinculado", {"atendimento_id": solto.id})


def test_a_correction_is_another_event_and_the_first_one_stays(mundo):
    errado = atendimento(mundo)
    pid = mundo.registrar()
    certo = atendimento(mundo)
    assert mundo.comando(pid, "vinculo_do_atendimento_corrigido", {"atendimento_id": errado.id}).json()["code"] == "atendimento_ja_vinculado"
    mundo.ok(pid, "vinculo_do_atendimento_corrigido", {"atendimento_id": certo.id, "contrato_id": CONTRATO})
    primeiro, segundo = vinculos(mundo, pid)
    assert primeiro.data["atendimento_id"] == errado.id
    assert segundo.data == {"atendimento_id": certo.id, "contrato_id": CONTRATO, "como": "escolha_da_equipe", "anterior_atendimento_id": errado.id}
    assert tela(mundo, pid)["vinculo"]["atendimento_id"] == certo.id


def test_the_team_can_take_the_link_off_and_it_never_comes_back_by_itself(mundo):
    atendimento(mundo)
    pid = mundo.registrar()
    mundo.ok(pid, "vinculo_do_atendimento_corrigido", {"atendimento_id": None})
    assert tela(mundo, pid)["vinculo"] is None
    mundo.aceitar(pid)
    assert len(vinculos(mundo, pid)) == 2 and tela(mundo, pid)["vinculo"] is None


def test_an_atendimento_of_another_org_is_refused_as_unknown(mundo):
    de_fora = atendimento(mundo, org=OUTRA_ORG)
    pid = mundo.registrar()
    r = mundo.comando(pid, "atendimento_vinculado", {"atendimento_id": de_fora.id})
    nunca = mundo.comando(pid, "atendimento_vinculado", {"atendimento_id": str(uuid.uuid4())})
    assert r.status_code == nunca.status_code == 422 and r.json() == nunca.json() and r.json()["code"] == "atendimento_nao_encontrado"
    assert vinculos(mundo, pid) == []


def test_what_cannot_be_picked_is_refused_with_its_reason(mundo):
    outro = atendimento(mundo, imoveis=("AP002",), imovel_negociado="AP002")
    vivo = atendimento(mundo)
    junto = atendimento(mundo, substituida_por=vivo.id)
    atendimento(mundo)
    pid = mundo.registrar()

    def codigo(corpo):
        r = mundo.comando(pid, "atendimento_vinculado", corpo)
        return r.status_code, r.json()["code"]

    assert codigo({"atendimento_id": outro.id}) == (422, "atendimento_de_outro_imovel")
    assert codigo({"atendimento_id": junto.id}) == (422, "atendimento_unificado")
    assert codigo({"atendimento_id": vivo.id, "contrato_id": str(uuid.uuid4())}) == (422, "contrato_fora_do_atendimento")
    assert codigo({}) == (422, "atendimento_nao_encontrado")
    assert mundo.comando(pid, "vinculo_do_atendimento_corrigido", {"atendimento_id": vivo.id}).json()["code"] == "atendimento_sem_vinculo"


def test_only_the_staff_sees_and_changes_the_link(mundo):
    a = atendimento(mundo)
    atendimento(mundo)
    pid = mundo.registrar()
    for quem, code in ((CORRETOR_A, "papel_insuficiente"), (CORRETOR_B, "sem_acesso")):
        r = mundo.get(f"/{pid}/atendimentos", quem)
        assert r.status_code == 403 and r.json()["code"] == code
    assert mundo.comando(pid, "atendimento_vinculado", {"atendimento_id": a.id}, user=CORRETOR_A).status_code == 403
    assert mundo.chamar("GET", f"/{pid}/atendimentos", token=None).status_code == 401


# --------------------------------------------------------------------------- the contract reads the card

COMPOSICAO_V1 = composicao_financiada(
    valor_proposto_centavos=50_000_000, sinal={"valor_centavos": 5_000_000, "vencimento": "ate_48h"},
    entradas=[{"valor_centavos": 5_000_000, "marco": "na_assinatura"}], fgts_centavos=0,
    saldo={"valor_centavos": 40_000_000, "via": "financiamento_bancario"})


def card_v1():
    """The complete variant 1 of the generator's fixtures, about THIS sale's property and with the same payment dates as the composition."""
    c = fx.variante(1)
    p1, p2, p3 = c.parcelas
    return replace(c, imovel=replace(c.imovel, codigo="AP001"), matricula=replace(c.matricula, codigo="AP001"),
                   parcelas=[replace(p1, evento="Em até 48 horas"), replace(p2, evento=None, vencimento_marco="assinatura_contrato_particular"), p3])


def venda(mundo, card=None, *, documentos=True, composicao=COMPOSICAO_V1, contratos=(ContratoDoCard(CONTRATO, "Contrato"),), dados_de=None, vinculo=None, **over):
    """An accepted sale with its contract open, linked by itself to an atendimento holding `card` (default: the complete variant 1)."""
    a = atendimento(mundo, contratos=contratos, **over)
    mundo.atendimentos.contratos_dados[(a.id, dados_de if dados_de is not None else (contratos[0].id if len(contratos) == 1 else None))] = card or card_v1()
    pid = mundo.registrar(composicao=composicao)
    mundo.ok(pid, "proposta_avaliacao_iniciada")
    mundo.ok(pid, "proposta_avaliada")
    mundo.ok(pid, "proposta_aceita", {"modalidade": "financiado", "composicao": composicao})
    mundo.abrir_contrato(pid)
    if documentos:
        mundo.documentar(pid)
    mundo.gerador = GeradorMinuta(mundo.servico, carregar_imovel=lambda *a: None, adapter=get_docx_render_adapter(real=True),
                                  politica=fx.politica_variante(1), hoje=lambda: fx.REFERENCIA)
    return pid


def prontidao(mundo, pid):
    r = mundo.get(f"/{pid}/minuta/prontidao")
    assert r.status_code == 200, r.text
    return r.json()["data"]


def confirmar(mundo, pid, parte, campos):
    r = mundo.post(f"/{pid}/partes/{parte}/dados", {"campos": campos})
    assert r.status_code in (200, 201), r.text


def gerar(mundo, pid):
    return mundo.post(f"/{pid}/minuta/gerar", {"expected_version": mundo.servico.carregar(ORG, pid).versao})


def campos_diferentes(d):
    return {(x["parte"], x["campo"]): (x["venda"], x["atendimento"]) for x in d["diferencas"]}


def test_a_complete_atendimento_makes_the_contract_ready_and_it_is_generated(mundo):
    pid = venda(mundo)
    d = prontidao(mundo, pid)
    assert d["pronto"], d
    assert d["diferencas"] == [] and d["atendimento"]["atendimento_id"] and d["atendimento"]["contrato_id"] == CONTRATO
    r = gerar(mundo, pid)
    assert r.status_code == 201, r.text
    texto = " ".join(c["texto"] for c in mundo.get(f"/{pid}/minuta/versoes/1").json()["data"]["clausulas"])
    assert "FULANO DE TAL" in texto.upper() and "BELTRANA EXEMPLO" in texto.upper() and "Testemunha Um".upper() in texto.upper()


def test_nothing_of_the_card_is_copied_into_the_sale(mundo):
    pid = venda(mundo)
    assert gerar(mundo, pid).status_code == 201
    fatos = str([e.data for e in mundo.servico.carregar(ORG, pid).eventos])
    assert "Fulano" not in fatos and "Beltrana" not in fatos and fx.vendedor().cpf not in fatos
    assert mundo.repo.listar_confirmacoes(ORG, pid) == []


def test_without_a_link_the_answer_is_the_same_as_before(mundo):
    pid = mundo.processo_em_andamento(contrato_aberto=True)
    d = prontidao(mundo, pid)
    assert d["atendimento"] is None and d["diferencas"] == [] and not d["pronto"]
    assert {"partes.vendedores", "partes.compradores"} <= {f["campo"] for f in d["faltando"]}


def test_what_the_atendimento_lacks_is_still_named_and_nothing_is_generated(mundo):
    pid = venda(mundo, fx.sem_termos(card_v1()))
    d = prontidao(mundo, pid)
    assert not d["pronto"] and any(f["campo"].startswith("negociacao.") for f in d["faltando"])
    r = gerar(mundo, pid)
    assert r.status_code == 422 and r.json()["code"] == "dados_faltando" and r.json()["faltando"] == d["faltando"]
    assert mundo.servico.carregar(ORG, pid).minuta_versoes == []


def test_the_confirmed_data_of_the_sale_wins_fills_stay_and_the_difference_is_shown(mundo):
    pid = venda(mundo)
    confirmar(mundo, pid, "vendedor", {"cpf": fx.vendedor().cpf, "profissao": "Engenheiro"})
    d = prontidao(mundo, pid)
    assert campos_diferentes(d) == {("vendedor", "profissao"): ("Engenheiro", "Analista")}
    assert d["pronto"], d                                                          # everything the team did not confirm came from the card
    assert gerar(mundo, pid).status_code == 201
    texto = " ".join(c["texto"] for c in mundo.get(f"/{pid}/minuta/versoes/1").json()["data"]["clausulas"]).lower()
    assert "engenheiro" in texto and "fulano de tal" in texto


def test_the_same_value_written_another_way_is_not_a_difference(mundo):
    pid = venda(mundo)
    confirmar(mundo, pid, "vendedor", {"cpf": "".join(ch for ch in fx.vendedor().cpf if ch.isdigit()), "nome_oficial": "FULANO  DE TAL"})
    assert prontidao(mundo, pid)["diferencas"] == []


def test_an_address_is_never_mixed_from_the_two_sides(mundo):
    pid = venda(mundo)
    confirmar(mundo, pid, "vendedor", {"cpf": fx.vendedor().cpf, "endereco_logradouro": "Avenida Outra", "endereco_numero": "999"})
    d = prontidao(mundo, pid)
    assert ("vendedor", "endereco") in campos_diferentes(d)
    assert not d["pronto"] and any("endere" in f["rotulo"].lower() for f in d["faltando"])      # half an address stays half: the card's city is not glued on


def test_a_confirmed_person_who_is_not_in_the_atendimento_stops_the_contract(mundo):
    pid = venda(mundo)
    confirmar(mundo, pid, "comprador", {"cpf": "529.982.247-25", "nome_oficial": "Outra Pessoa"})
    d = prontidao(mundo, pid)
    assert not d["pronto"] and "PESSOA_FORA_DO_ATENDIMENTO" in {b["codigo"] for b in d["bloqueios"]}
    r = gerar(mundo, pid)
    assert r.status_code == 422 and "PESSOA_FORA_DO_ATENDIMENTO" in {b["codigo"] for b in r.json()["bloqueios"]}


def test_the_accepted_composition_is_the_price_and_the_payment_and_the_card_difference_is_shown(mundo):
    card = card_v1()
    card = replace(card, valor_negociado=Decimal("520000.00"),
                   parcelas=[card.parcelas[0], replace(card.parcelas[1], valor=Decimal("70000.00")), card.parcelas[2]])
    pid = venda(mundo, card)
    d = prontidao(mundo, pid)
    dif = campos_diferentes(d)
    assert dif[("venda", "valor")] == ("R$ 500.000,00", "R$ 520.000,00") and ("venda", "pagamento") in dif
    assert d["pronto"], d
    assert gerar(mundo, pid).status_code == 201
    texto = " ".join(c["texto"] for c in mundo.get(f"/{pid}/minuta/versoes/1").json()["data"]["clausulas"])
    assert "500.000,00" in texto and "520.000,00" not in texto and "70.000,00" not in texto


def test_a_different_due_date_is_shown_and_the_sales_one_is_printed(mundo):
    from datetime import date

    card = card_v1()
    pid = venda(mundo, replace(card, parcelas=[card.parcelas[0], replace(card.parcelas[1], vencimento_marco=None, vencimento=date(2027, 3, 10)), card.parcelas[2]]))
    assert campos_diferentes(prontidao(mundo, pid)) == {("venda", "prazo_2"): ("Na assinatura do contrato particular", "10/03/2027")}


def test_an_installment_in_running_days_keeps_its_number_of_days(mundo):
    comp = {**COMPOSICAO_V1, "entradas": [{"valor_centavos": 5_000_000, "marco": "dias_corridos", "dias": 30, "apos": "na_assinatura"}]}
    d = prontidao(mundo, venda(mundo, composicao=comp))
    assert campos_diferentes(d)[("venda", "prazo_2")][0] == "Em 30 dias corridos após a assinatura do contrato particular"


def test_a_marital_status_that_denies_the_cards_spouse_stops_the_contract(mundo):
    card = card_v1()
    v = replace(card.vendedores[0], estado_civil="casado", regime_bens="comunhao_parcial", conjuge_cliente_id="outra-pessoa")
    pid = venda(mundo, replace(card, vendedores=[v]))
    confirmar(mundo, pid, "vendedor", {"cpf": v.cpf, "estado_civil": "solteiro"})
    d = prontidao(mundo, pid)
    assert campos_diferentes(d)[("vendedor", "estado_civil")] == ("Solteiro(a)", "Casado(a)")
    assert not d["pronto"] and "CONJUGE_EM_CONFLITO" in {b["codigo"] for b in d["bloqueios"]}


@pytest.mark.parametrize("campo", ["imovel", "matricula"])
def test_card_data_read_for_another_property_is_refused_even_when_the_card_did_not_say_so(mundo, campo):
    card = card_v1()
    d = prontidao(mundo, venda(mundo, replace(card, **{campo: replace(getattr(card, campo), codigo="AP002")})))
    assert not d["pronto"] and "ATENDIMENTO_DE_OUTRO_IMOVEL" in {b["codigo"] for b in d["bloqueios"]}


def test_a_card_about_another_property_is_never_read(mundo):
    pid = venda(mundo)
    [(chave, a)] = list(mundo.atendimentos.linhas.items())
    mundo.atendimentos.linhas[chave] = replace(a, imovel_negociado="AP002")          # the card changed after the link
    d = prontidao(mundo, pid)
    assert not d["pronto"] and "ATENDIMENTO_DE_OUTRO_IMOVEL" in {b["codigo"] for b in d["bloqueios"]} and mundo.atendimentos.lidos == []


def test_a_linked_atendimento_that_was_merged_or_is_gone_asks_for_a_new_choice(mundo):
    pid = venda(mundo)
    [(chave, a)] = list(mundo.atendimentos.linhas.items())
    mundo.atendimentos.linhas[chave] = replace(a, substituida_por=str(uuid.uuid4()))
    assert "ATENDIMENTO_UNIFICADO" in {b["codigo"] for b in prontidao(mundo, pid)["bloqueios"]}
    del mundo.atendimentos.linhas[chave]
    assert "ATENDIMENTO_NAO_ENCONTRADO" in {b["codigo"] for b in prontidao(mundo, pid)["bloqueios"]}


def test_several_contracts_on_the_card_wait_for_the_team_to_say_which(mundo):
    outro = "c0c0c0c0-0000-4000-8000-000000000002"
    pid = venda(mundo, contratos=(ContratoDoCard(CONTRATO, "Um"), ContratoDoCard(outro, "Dois")))
    assert "CONTRATO_A_ESCOLHER" in {b["codigo"] for b in prontidao(mundo, pid)["bloqueios"]}
    aid = tela(mundo, pid)["vinculo"]["atendimento_id"]
    mundo.atendimentos.contratos_dados[(aid, outro)] = card_v1()
    mundo.ok(pid, "vinculo_do_atendimento_corrigido", {"atendimento_id": aid, "contrato_id": outro})
    d = prontidao(mundo, pid)
    assert d["pronto"] and d["atendimento"]["contrato_id"] == outro


def test_the_cards_own_check_is_asked_contradictions_stop_and_unseen_readings_are_listed(mundo):
    pid = venda(mundo)
    mundo.atendimentos.conferencia = Conferencia(a_conferir=("Vendedor — RG",))
    d = prontidao(mundo, pid)
    assert d["pronto"] and d["a_conferir"] == ["Vendedor — RG"]
    mundo.atendimentos.conferencia = Conferencia(conflitos=("Vendedor — CPF",))
    d = prontidao(mundo, pid)
    assert not d["pronto"] and any(b["codigo"] == "LEITURA_EM_CONFLITO" and "Vendedor — CPF" in b["mensagem"] for b in d["bloqueios"])
    assert gerar(mundo, pid).status_code == 422
