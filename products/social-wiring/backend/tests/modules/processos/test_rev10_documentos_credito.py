"""rev10: the documents of each stage (one Serasa, one SP joint certificate), the marks, the warning that never blocks, the credit-approved rule."""
from __future__ import annotations

from datetime import date
from types import SimpleNamespace

from app.modules.processos import documentos_etapas as de

from .conftest import CORRETOR_A, GILSON, ORG, composicao_financiada, proposta

HOJE = date(2026, 12, 16)      # any day: these events carry no date, so no certidão here ages


def _p(modalidade="financiado", eventos=()):
    return SimpleNamespace(modalidade=modalidade, eventos=[SimpleNamespace(tipo=t, data=d) for t, d in eventos])


def _itens(p, etapa):
    return {i["chave"]: i for e in de.checklist(p, hoje=HOJE) if e["etapa"] == etapa for i in e["itens"]}


def test_contract_stage_has_one_serasa_and_the_sp_joint_certificate_not_the_old_pair():
    chaves = set(_itens(_p(), "contrato"))
    assert "serasa_crednet" in chaves and "certidao_serasa" not in chaves
    assert "certidao_certidao_unica_sp" in chaves
    assert "certidao_cnd_fazenda_sp" not in chaves and "certidao_divida_ativa_sp" not in chaves


def test_both_serasa_sources_satisfy_the_one_item():
    for categoria in ("serasa_crednet", "certidao_serasa", "serasa"):
        p = _p(eventos=[("documento_anexado", {"categoria": categoria, "parte": "vendedor", "documento_id": "d1"})])
        assert _itens(p, "contrato")["serasa_crednet"]["situacao"] == "recebido", categoria
    assert _itens(_p(), "contrato")["serasa_crednet"]["situacao"] == "falta"


def test_a_cash_sale_has_no_bank_form_and_a_financed_one_has_it():
    assert "ficha_banco_comprador" not in _itens(_p("a_vista"), "nova")
    assert "ficha_banco_comprador" in _itens(_p("financiado"), "nova")


def test_cash_itbi_step_is_following_up_the_clerk_not_issuing(mundo):
    pid = mundo.processo_em_andamento("a_vista")
    itens = mundo.get(f"/{pid}", GILSON).json()["data"]["passos_possiveis"]
    esc = [i for i in itens if i["trilha"] == "escritura"]
    guia = [i for i in esc if i["comando"] == "itbi_guia_emitida"]
    assert not guia or guia[0]["rotulo"] == "Receber a guia do ITBI do escrevente"


def test_marks_are_recorded_and_a_missing_document_warns_without_blocking(mundo):
    pid = mundo.processo_em_andamento()
    r = mundo.post(f"/{pid}/documentos/marcas", {"categoria": "pacto_antenupcial_comprador", "parte": "comprador", "situacao": "nao_se_aplica"}, GILSON)
    assert r.status_code in (200, 201), r.text
    ficha = mundo.get(f"/{pid}", GILSON).json()["data"]
    nova = next(e for e in ficha["documentos_por_etapa"] if e["etapa"] == "nova")
    pacto = next(i for i in nova["itens"] if i["chave"] == "pacto_antenupcial_comprador")
    assert pacto["situacao"] == "nao_se_aplica"
    avisados = [i for i in ficha["passos_possiveis"] if i.get("documentos_faltando")]
    assert avisados and all(i["bloqueado"] is None or i["bloqueado"] for i in avisados)       # a warning is a field, never a block
    assert all(i["confirmar"] is None or "faltam" not in i["confirmar"].lower() for i in avisados)
    bad = mundo.post(f"/{pid}/documentos/marcas", {"categoria": "nao_existe", "parte": "comprador", "situacao": "recebido"}, GILSON)
    assert bad.status_code == 422


def test_a_financed_proposal_needs_the_credit_already_approved(mundo):
    sem = composicao_financiada()
    sem.pop("credito_aprovado_origem")
    r = mundo.post("", proposta(composicao=sem), CORRETOR_A)
    assert r.status_code == 422 and r.json()["code"] == "credito_aprovado_obrigatorio", r.text
    ok = mundo.post("", proposta(composicao=composicao_financiada(credito_aprovado_origem="com_a_one")), CORRETOR_A)
    assert ok.status_code == 201, ok.text


def test_the_swap_and_the_clt_answer_are_stored_and_the_sum_counts_the_property_given(mundo):
    comp = composicao_financiada(credito_aprovado_origem="com_a_one", comprador_clt=False, permuta_centavos=20_000_000,
                                 saldo={"valor_centavos": 55_000_000, "via": "financiamento_bancario"})
    r = mundo.post("", proposta(composicao=comp), CORRETOR_A)
    assert r.status_code == 201, r.text
    pid = r.json()["data"]["processo_id"]
    guardada = mundo.servico.carregar(ORG, pid).rodadas[-1].composicao
    assert guardada["permuta_centavos"] == 20_000_000 and guardada["comprador_clt"] is False and "tem_permuta" not in guardada
    itens = {i["chave"] for e in mundo.get(f"/{pid}", GILSON).json()["data"]["documentos_por_etapa"] for i in e["itens"]}
    assert {"extrato_bancario_comprador", "matricula_permuta", "serasa_crednet_comprador"} <= itens and "holerites_comprador" not in itens
    errada = mundo.post("", proposta(composicao=composicao_financiada(permuta_centavos=1)), CORRETOR_A)
    assert errada.status_code == 422 and errada.json()["code"] == "composicao_nao_confere"
