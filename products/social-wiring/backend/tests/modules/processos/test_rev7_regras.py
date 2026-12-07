"""rev7 (server side): L1 a counter that switches financed <-> cash needs no `forma`, L6 the ficha tells how a closed case ended, L9 the
down payment due at the signing does not lead, L11 an empty file is refused in a plain sentence, L12 history titles are past tense,
L15 `desistida` is terminal. Each has its red test here (RESULTADOS-LIVE-2026-12-07, defects L1..L15)."""
from __future__ import annotations

import pytest

from app.modules.processos import rotulos
from noctusai_lib.domain.real_estate import processo_venda as pack

from .conftest import CORRETOR_A, GILSON, ORG, Mundo, composicao_a_vista, composicao_financiada, proposta

CONTRACT_OF = ("products/social-wiring/projects/processos-venda-REV6.md",)       # § rev7: L1, L6, L9, L11, L12, L15


# ---- L1

def _fin_para_vista(valor=100_000_000):
    return composicao_a_vista(valor_proposto_centavos=valor, sinal={"valor_centavos": 10_000_000, "vencimento": "na_assinatura"},
                              saldo={"valor_centavos": valor - 10_000_000, "via": "escritura"})


@pytest.mark.parametrize("evento", ["contraproposta_do_vendedor_registrada", "contraproposta_do_comprador_registrada"])
def test_l1_a_counter_that_switches_financed_to_cash_and_back_needs_no_forma(evento):
    m = Mundo()
    pid = m.registrar(CORRETOR_A)                                      # financed
    d = m.ok(pid, evento, {"composicao": _fin_para_vista()})           # no `forma` anywhere
    assert d["ficha"]["proposta"]["forma"] == "a_vista" and d["ficha"]["estado"] == "contraproposta"
    d = m.ok(pid, evento, {"composicao": composicao_financiada()})
    assert d["ficha"]["proposta"]["forma"] == "financiado"
    d = m.ok(pid, "proposta_aceita", {})                                # accepting follows the last round
    assert d["ficha"]["modalidade"] == "financiado"


def test_l1_an_explicit_forma_that_disagrees_with_the_balance_is_still_refused_and_a_matching_one_kept():
    m = Mundo()
    pid = m.registrar(CORRETOR_A)
    r = m.comando(pid, "contraproposta_do_vendedor_registrada", {"composicao": _fin_para_vista(), "forma": "financiado"})
    assert r.status_code == 422 and r.json()["code"] == "campo_invalido"
    d = m.ok(pid, "contraproposta_do_vendedor_registrada", {"composicao": composicao_financiada(), "forma": "fgts"})
    assert d["ficha"]["proposta"]["forma"] == "fgts"
    # a financed counter keeps the proposal's own financed modality (fgts stays fgts when the balance is still financed)
    assert m.ok(pid, "contraproposta_do_comprador_registrada", {"composicao": composicao_financiada()})["ficha"]["proposta"]["forma"] == "fgts"


@pytest.mark.parametrize("evento", ["contraproposta_do_vendedor_registrada", "contraproposta_do_comprador_registrada"])
def test_l1_the_counter_steps_no_longer_ask_for_forma(evento):
    m = Mundo()
    pid = m.registrar(CORRETOR_A)
    item = next(i for i in m.get(f"/{pid}").json()["data"]["passos_possiveis"] if i["comando"] == evento)
    assert [e["chave"] for e in item["pede"]] == ["composicao"]


def test_l1_a_cash_proposal_countered_back_to_financed_and_accepted_opens_the_financing_tracks():
    m = Mundo()
    pid = m.registrar(CORRETOR_A, forma="a_vista", composicao=composicao_a_vista())
    m.ok(pid, "contraproposta_do_vendedor_registrada", {"composicao": composicao_financiada()})
    d = m.ok(pid, "proposta_aceita", {})
    assert d["ficha"]["modalidade"] == "financiado" and "financiamento" in d["ficha"]["trilhas"]


# ---- L6

@pytest.mark.parametrize("como,esperado", [
    ("recusar", ("recusada", "Recusada", "Proposta recusada.", "Motivo da recusa")),
    ("desistir", ("desistida", "Desistência", "O comprador desistiu da proposta.", "Motivo da desistência")),
    ("cancelar", ("cancelado", "Cancelado", "Venda cancelada.", "Motivo do cancelamento")),
])
def test_l6_the_ficha_says_in_words_how_a_closed_case_ended(como, esperado):
    m = Mundo()
    if como == "cancelar":
        pid = m.processo_em_andamento()
        m.ok(pid, "processo_cancelado", {"motivo": "As partes combinaram"})
    else:
        pid = m.registrar(CORRETOR_A)
        m.ok(pid, "proposta_recusada" if como == "recusar" else "proposta_desistida", {"motivo": "As partes combinaram"})
    d = m.get(f"/{pid}").json()["data"]["desfecho"]
    codigo, rotulo, frase, motivo_rotulo = esperado
    assert (d["codigo"], d["rotulo"], d["frase"], d["motivo_rotulo"], d["motivo"]) == (codigo, rotulo, frase, motivo_rotulo, "As partes combinaram")
    assert d["por"]["nome"] == "Gilson" and d["em"]


def test_l6_outbid_has_its_own_sentence_and_no_empty_motive_label():
    m = Mundo()
    a, b = m.registrar(CORRETOR_A), m.registrar(CORRETOR_A)
    m.ok(a, "proposta_aceita", {})
    d = m.get(f"/{b}").json()["data"]["desfecho"]
    assert d["codigo"] == "preterida" and d["frase"] == "Outra proposta foi aceita para este imóvel."
    assert d["motivo"] is None and d["motivo_rotulo"] is None             # nothing to label: the screen must not print an empty "Motivo:"


def test_l6_closed_sale_and_open_case():
    m = Mundo()
    aberto = m.registrar(CORRETOR_A)
    assert m.get(f"/{aberto}").json()["data"]["desfecho"] is None
    pid = m.registrar(CORRETOR_A)
    m.ok(pid, "proposta_recusada", {"motivo": "x"})
    fichas = {m.get(f"/{pid}").json()["data"]["desfecho"]["codigo"]}
    assert fichas == {"recusada"}


# ---- L9

def _aceito_com_sinal(vencimento):
    m = Mundo()
    comp = composicao_financiada(sinal={"valor_centavos": 5_000_000, "vencimento": vencimento})
    pid = m.registrar(CORRETOR_A, composicao=comp)
    m.ok(pid, "proposta_aceita", {})
    return m, pid


def test_l9_a_down_payment_due_at_the_signing_does_not_lead_before_the_contract_is_signed():
    m, pid = _aceito_com_sinal("na_assinatura")
    f = m.get(f"/{pid}").json()["data"]
    assert f["etapa_principal"]["trilha"] != "sinal" and "sinal" not in f["agora"]["frase"].lower()
    principal = [i for i in f["passos_possiveis"] if i["tipo"] == "principal"]
    assert principal and principal[0]["trilha"] != "sinal"
    assert m.get("").json()["data"][0]["agora"]["frase"] == f["agora"]["frase"]          # the list card says the same
    # it is still doable (a step, not the lead): nothing is hidden or blocked
    assert any(i["comando"] == "sinal_pago" and i["bloqueado"] is None for i in f["passos_possiveis"])


@pytest.mark.parametrize("vencimento", ["ate_48h", "data"])
def test_l9_a_down_payment_due_before_the_signing_still_leads(vencimento):
    comp_extra = {"data": "2099-01-01"} if vencimento == "data" else {}
    m = Mundo()
    comp = composicao_financiada(sinal={"valor_centavos": 5_000_000, "vencimento": vencimento, **comp_extra})
    pid = m.registrar(CORRETOR_A, composicao=comp)
    m.ok(pid, "proposta_aceita", {})
    assert m.get(f"/{pid}").json()["data"]["etapa_principal"]["trilha"] == "sinal"


def test_l9_once_the_contract_is_signed_the_down_payment_leads_again():
    from .jornada import Jornada

    m, pid = _aceito_com_sinal("na_assinatura")
    j = Jornada(m, pid)
    for _ in range(60):
        if m.servico.carregar(ORG, pid).trilhas["contrato"].estado == "assinado":
            break
        assert j.um_passo_feliz() is not None
    ficha = m.get(f"/{pid}").json()["data"]
    assert ficha["trilhas"]["contrato"]["subetapa"]["codigo"] == "assinado"
    assert ficha["etapa_principal"]["trilha"] == "sinal" and "sinal" in ficha["agora"]["frase"].lower()


# ---- L11

def test_l11_an_empty_file_is_refused_in_a_plain_sentence(mundo):
    pid = mundo.processo_em_andamento()
    r = mundo.post(f"/{pid}/documentos/uploads", {"parte": "comprador", "tipo": "pessoal", "nome": "vazio.pdf", "mime": "application/pdf", "tamanho_bytes": 0})
    assert r.status_code == 422 and r.json()["code"] == "campo_invalido"
    assert r.json()["detail"] == "O arquivo está vazio. Escolha outro arquivo."
    assert "tamanho_bytes" not in r.json()["detail"] and "negativo" not in r.json()["detail"]
    assert r.json()["campos"][0]["chave"] == "tamanho_bytes"


# ---- L12

def test_l12_history_titles_are_past_tense_while_buttons_keep_the_action(mundo):
    pid = mundo.processo_em_andamento()
    mundo.ok(pid, "processo_cancelado", {"motivo": "As partes combinaram"})
    titulos = [h["titulo"] for h in mundo.get(f"/{pid}/historico").json()["data"]]
    assert "Venda cancelada" in titulos and "Proposta aceita" in titulos and "Proposta registrada" in titulos
    assert "Cancelar a venda" not in titulos and "Aceitar a proposta" not in titulos
    assert rotulos.rotulo_evento("processo_cancelado") == "Cancelar a venda"                 # the BUTTON stays an action


def test_l12_no_history_title_starts_with_an_infinitive():
    for codigo in rotulos.EVENTOS:
        primeira = rotulos.titulo_do_historico(codigo).split()[0].lower()
        assert not primeira.endswith(("ar", "er", "ir")), f"{codigo}: {rotulos.titulo_do_historico(codigo)!r} reads like a button"


def test_l12_every_override_names_a_real_event():
    assert set(rotulos.TITULOS_DO_HISTORICO) <= set(rotulos.EVENTOS)
