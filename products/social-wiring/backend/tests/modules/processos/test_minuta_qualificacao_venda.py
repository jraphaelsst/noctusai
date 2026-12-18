"""The generated minuta qualifies the parties from the SALE's envolvidos (owner 2026-12-16: the spouse is per negotiation).

AC-QV1 a spouse recorded IN THIS SALE (`conjuge_vinculado`) is the one the contract qualifies, with the sale's regime de bens and wedding date
       when the fact carries them; the card's other spouse leaves the contract and the swap is shown as a difference.
AC-QV2 no spouse fact yet: the card's spouse stays, and the readiness says so (`conjuges[].origem == "atendimento"`); never silent.
AC-QV3 a procurador of a party, a company party (with its CNPJ) and its representante legal recorded on the sale enter the contract's data.
AC-QV4 someone the sale names who cannot be read stops the contract by name: nobody is left out in silence.
All data is synthetic."""
from __future__ import annotations

from dataclasses import replace
from datetime import date

from app.modules.card_hub.contrato_gerador.dados import ParteJuridica
from app.modules.processos import envolvidos as env
from app.modules.processos import qualificacao_minuta as qm
from app.modules.processos.leads_das_partes import EmpresaSW
from tests.modules.card_hub import contrato_gerador_fixtures as fx

from .conftest import ORG
from .test_envolvidos import ANA, BRUNO, CARLA, DIEGO, ELISA, FIRMA, CNPJ_VALIDO, conjuge, gente, ligar, participante
from .test_vinculo_atendimento import card_v1, gerar, prontidao, venda

CASAMENTO_CARD = date(2005, 6, 1)


def card_casado():
    """Variant 1 with the seller (BRUNO) married to ELISA ON THE CARD, the buyer is ANA."""
    card = card_v1()
    v = replace(card.vendedores[0], cliente_id=BRUNO, estado_civil="casado", regime_bens="comunhao_parcial", conjuge_cliente_id=ELISA,
                data_casamento=CASAMENTO_CARD)
    elisa = replace(fx.pessoa(ELISA, "vendedor", "conjuge", "Elisa Do Card", "Feminino", "111222333", "55.555.555-5"),
                    estado_civil="casado", regime_bens="comunhao_parcial", conjuge_cliente_id=BRUNO, data_casamento=CASAMENTO_CARD)
    return replace(card, vendedores=[v, elisa], compradores=[replace(card.compradores[0], cliente_id=ANA)], cliente_id=ANA)


def carla():
    return replace(fx.pessoa(CARLA, "", "", "Carla Da Venda", "Feminino", "444555666", "77.777.777-7"), estado_civil="casado")


def venda_casada(mundo, card=None):
    gente(mundo, ANA, BRUNO, CARLA, DIEGO, ELISA)
    pid = venda(mundo, card or card_casado())
    assert ligar(mundo, pid, "comprador", ANA).status_code == 200
    assert ligar(mundo, pid, "vendedor", BRUNO).status_code == 200
    return pid


def texto(mundo, pid):
    r = gerar(mundo, pid)
    assert r.status_code == 201, r.text
    return " ".join(c["texto"] for c in mundo.get(f"/{pid}/minuta/versoes/1").json()["data"]["clausulas"]).upper()


# --------------------------------------------------------------------------- AC-QV1 the sale's spouse


def test_ac_qv1_the_spouse_of_the_sale_is_the_one_qualified_and_the_cards_leaves(mundo):
    pid = venda_casada(mundo)
    mundo.atendimentos.qualificados[CARLA] = carla()
    assert conjuge(mundo, pid, BRUNO, CARLA, data_casamento="2010-02-03").status_code == 200
    d = prontidao(mundo, pid)
    assert d["conjuges"] == [{"lado": "vendedor", "cliente_id": BRUNO, "nome": "Fulano de Tal", "conjuge_cliente_id": CARLA,
                              "conjuge_nome": "Carla Da Venda", "origem": "venda", "regime_de_bens": "comunhao_parcial",
                              "data_casamento": "2010-02-03"}]
    assert {(x["parte"], x["campo"]): (x["venda"], x["atendimento"]) for x in d["diferencas"]}[("vendedor", "conjuge")] == \
        ("Carla Da Venda", "Elisa Do Card")
    assert d["pronto"], d
    t = texto(mundo, pid)
    assert "CARLA DA VENDA" in t and "ELISA DO CARD" not in t


def test_ac_qv1_the_regime_and_date_of_the_fact_win_over_the_card(mundo):
    d = fx.variante(1)
    v = replace(d.vendedores[0], cliente_id=BRUNO, estado_civil="casado", regime_bens="comunhao_parcial", data_casamento=CASAMENTO_CARD)
    d = replace(d, vendedores=[v])
    envs: list = []
    env.aplicar(envs, env.PARTE_VINCULADA, {"lado": "vendedor", "cliente_id": BRUNO}, None, None)
    env.aplicar(envs, env.CONJUGE_VINCULADO, {"conjuge_de": BRUNO, "cliente_id": CARLA, "regime_de_bens": "comunhao_universal",
                                              "data_casamento": "1975-04-05"}, None, None)
    q = qm.qualificar(d, envs, lambda ids: {CARLA: carla()}, lambda ids: {})
    v2, c2 = q.dados.vendedores
    assert (v2.conjuge_cliente_id, v2.regime_bens, v2.data_casamento) == (CARLA, "comunhao_universal", date(1975, 4, 5))
    assert (c2.cliente_id, c2.papel, c2.lado, c2.conjuge_cliente_id, c2.regime_bens) == (CARLA, "conjuge", "vendedor", BRUNO, "comunhao_universal")
    assert q.conjuges[0]["origem"] == "venda" and q.bloqueios == []


def test_ac_qv1_a_sale_without_a_card_qualifies_its_confirmed_party_with_the_sales_spouse():
    """No linked card: the one confirmed person of a side IS the side's one linked person."""
    d = replace(fx.variante(1), vendedores=[replace(fx.vendedor(), cliente_id="processo-vendedor", estado_civil="casado")])
    envs: list = []
    env.aplicar(envs, env.PARTE_VINCULADA, {"lado": "vendedor", "cliente_id": BRUNO}, None, None)
    env.aplicar(envs, env.CONJUGE_VINCULADO, {"conjuge_de": BRUNO, "cliente_id": CARLA}, None, None)
    q = qm.qualificar(d, envs, lambda ids: {CARLA: carla()}, lambda ids: {})
    assert [(p.cliente_id, p.papel, p.conjuge_cliente_id) for p in q.dados.vendedores] == [
        ("processo-vendedor", "proprietario", CARLA), (CARLA, "conjuge", "processo-vendedor")]
    assert q.conjuges[0]["cliente_id"] == BRUNO and q.conjuges[0]["origem"] == "venda"


# --------------------------------------------------------------------------- AC-QV2 the card's spouse, said so


def test_ac_qv2_without_a_spouse_fact_the_cards_spouse_stays_and_is_marked(mundo):
    pid = venda_casada(mundo)
    d = prontidao(mundo, pid)
    assert d["conjuges"] == [{"lado": "vendedor", "cliente_id": BRUNO, "nome": "Fulano de Tal", "conjuge_cliente_id": ELISA,
                              "conjuge_nome": "Elisa Do Card", "origem": "atendimento", "regime_de_bens": "comunhao_parcial",
                              "data_casamento": "2005-06-01"}]
    assert d["pronto"], d
    assert "ELISA DO CARD" in texto(mundo, pid)


def test_ac_qv2_a_single_party_has_no_spouse_line(mundo):
    pid = venda(mundo)
    assert prontidao(mundo, pid)["conjuges"] == []


# --------------------------------------------------------------------------- AC-QV3 procurador, company, representante


def test_ac_qv3_a_procurador_of_a_party_enters_the_contract_data(mundo):
    pid = venda_casada(mundo)
    mundo.atendimentos.qualificados[DIEGO] = fx.pessoa(DIEGO, "", "", "Diego Procurador", "Masculino", "777888999", "88.888.888-8")
    r = participante(mundo, pid, {"papel": "procurador", "tipo": "pessoa", "id": DIEGO, "de_tipo": "pessoa", "de_id": BRUNO})
    assert r.status_code == 200, r.text
    d = prontidao(mundo, pid)
    assert "qualificacao.procurador" in {f["campo"] for f in d["faltando"]}          # the generator has no procuração wording: named, not dropped


def test_ac_qv3_a_company_party_with_its_cnpj_and_its_representante():
    d = replace(fx.variante(1), compradores=[])
    envs: list = []
    env.aplicar(envs, env.PARTICIPANTE_VINCULADO, {"papel": "comprador", "tipo": "empresa", "id": FIRMA}, None, None)
    env.aplicar(envs, env.PARTICIPANTE_VINCULADO, {"papel": "representante_legal", "tipo": "pessoa", "id": DIEGO, "de_tipo": "empresa",
                                                   "de_id": FIRMA}, None, None)
    firma = ParteJuridica(parte_id="", empresa_id=FIRMA, lado="", papel="", razao_social="Firma Exemplo Ltda", cnpj=CNPJ_VALIDO, nire="123")
    diego = fx.pessoa(DIEGO, "", "", "Diego Socio", "Masculino", "777888999", "88.888.888-8")
    q = qm.qualificar(d, envs, lambda ids: {DIEGO: diego}, lambda ids: {FIRMA: firma})
    (pj,) = q.dados.partes_pj
    assert (pj.empresa_id, pj.cnpj, pj.lado, pj.papel) == (FIRMA, CNPJ_VALIDO, "comprador", "comprador")
    (rep,) = q.dados.compradores
    assert (rep.cliente_id, rep.papel, rep.lado, rep.representa_parte_id) == (DIEGO, "representante", "comprador", pj.parte_id)


def test_ac_qv3_a_company_already_on_the_card_keeps_its_party_and_gets_the_sales_representante():
    pj_card = ParteJuridica(parte_id="parte-firma", empresa_id=FIRMA, lado="comprador", papel="comprador", cnpj=CNPJ_VALIDO)
    d = replace(fx.variante(1), compradores=[], partes_pj=[pj_card])
    envs: list = []
    env.aplicar(envs, env.PARTICIPANTE_VINCULADO, {"papel": "comprador", "tipo": "empresa", "id": FIRMA}, None, None)
    env.aplicar(envs, env.PARTICIPANTE_VINCULADO, {"papel": "representante_legal", "tipo": "pessoa", "id": DIEGO, "de_tipo": "empresa",
                                                   "de_id": FIRMA}, None, None)
    q = qm.qualificar(d, envs, lambda ids: {DIEGO: fx.pessoa(DIEGO, "", "", "Diego", "Masculino", "777888999", "8")}, lambda ids: {})
    assert q.dados.partes_pj == [pj_card] and q.dados.compradores[0].representa_parte_id == "parte-firma"


def test_ac_qv3_the_company_box_reaches_the_screen_through_the_sale(mundo):
    pid = venda_casada(mundo)
    mundo.leads_sw.adicionar_empresa(ORG, EmpresaSW(FIRMA, CNPJ_VALIDO, "Firma Exemplo Ltda"))
    mundo.atendimentos.empresas[FIRMA] = ParteJuridica(parte_id="", empresa_id=FIRMA, lado="", papel="", razao_social="Firma Exemplo Ltda",
                                                       cnpj=CNPJ_VALIDO)
    mundo.atendimentos.qualificados[DIEGO] = fx.pessoa(DIEGO, "", "", "Diego Socio", "Masculino", "777888999", "88.888.888-8")
    assert participante(mundo, pid, {"papel": "comprador", "tipo": "empresa", "id": FIRMA}).status_code == 200
    assert participante(mundo, pid, {"papel": "representante_legal", "tipo": "pessoa", "id": DIEGO, "de_tipo": "empresa",
                                     "de_id": FIRMA}).status_code == 200
    d = prontidao(mundo, pid)
    campos = {f["campo"] for f in d["faltando"]}
    assert "partes.pj.sede_cep" in campos and "partes.pj.representante" not in campos   # the company is in; its sede is not known yet


# --------------------------------------------------------------------------- AC-QV4 never left out in silence


def test_ac_qv4_a_spouse_of_the_sale_that_cannot_be_read_stops_the_contract(mundo):
    pid = venda_casada(mundo)
    assert conjuge(mundo, pid, BRUNO, CARLA).status_code == 200                       # CARLA is not readable by the card's loader
    d = prontidao(mundo, pid)
    assert not d["pronto"] and "ENVOLVIDO_NAO_ENCONTRADO" in {b["codigo"] for b in d["bloqueios"]}
    assert gerar(mundo, pid).status_code == 422
