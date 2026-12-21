"""The owner's map of which document is collected at which stage (2026-12-11): ONE catalog (`processos.documentos_etapas`) for the lead stages and
the sale stages. Pure functions, no IO: the lead checklist, the sale checklist after the move, the warning a step carries."""
from __future__ import annotations

from datetime import date
from types import SimpleNamespace

import pytest

from app.modules.processos import documentos_etapas as de

HOJE = date(2026, 12, 16)      # any day: these events carry no date, so no certidão here ages


BASICOS = {"identidade_comprador", "certidao_estado_civil_comprador", "pacto_antenupcial_comprador", "comprovante_endereco_comprador"}


def _lead(forma=None, eventos=(), dados=None, **credito):
    caso = de.CasoDosDocumentos(financiado=forma == "financiado", **credito)
    return de.checklist_lead([{"tipo": t, "data": d} for t, d in eventos], caso, dados or {}, hoje=HOJE)


def _chaves(linhas, etapa):
    return {i["chave"]: i for e in linhas if e["etapa"] == etapa for i in e["itens"]}


def _p(modalidade="financiado", eventos=()):
    return SimpleNamespace(modalidade=modalidade, eventos=[SimpleNamespace(tipo=t, data=d) for t, d in eventos])


def test_lead_stages_follow_the_owner_order():
    assert [e["etapa"] for e in _lead("financiado")] == ["primeiro_contato", "antes_da_visita", "credito", "proposta"]


def test_first_contact_is_data_only_name_phone_payment_and_optional_email():
    itens = _chaves(_lead(), "primeiro_contato")
    assert set(itens) == {"nome_comprador", "telefone_comprador", "modalidade", "email_comprador"}
    assert all(i["dado"] for i in itens.values())
    assert itens["email_comprador"]["opcional"] is True


def test_identity_of_the_main_buyer_comes_before_the_visit():
    assert set(_chaves(_lead(), "antes_da_visita")) == {"identidade_comprador"}


def _pedidos(linhas, etapa="credito"):
    """The rows the stage really owes (an optional one is shown, never owed)."""
    return {k for k, i in _chaves(linhas, etapa).items() if not i["opcional"]}


FGTS_OU_CAIXA = {"imposto_renda_comprador", "carteira_trabalho_comprador", "holerites_comprador", "comprovante_endereco_12m_comprador"}


@pytest.mark.parametrize("credito, pedidos", [
    ({"banco": "itau", "usa_fgts": False, "clt": True}, set()),                                                # not Caixa, no FGTS: the basic papers do
    ({"banco": "caixa", "usa_fgts": False, "clt": True}, FGTS_OU_CAIXA),                                       # Caixa: the FGTS list minus its statement
    ({"banco": "itau", "usa_fgts": True, "clt": True}, FGTS_OU_CAIXA | {"extrato_fgts_comprador"}),
    ({"banco": "caixa", "usa_fgts": True, "clt": False},
     (FGTS_OU_CAIXA - {"holerites_comprador"}) | {"extrato_fgts_comprador"}),                                  # not CLT: there are no payslips to ask
    ({"banco": "caixa", "usa_fgts": True, "clt": True, "conosco": False}, set()),                              # made elsewhere: nothing more is asked
])
def test_each_kind_of_financing_asks_its_own_documents(credito, pedidos):
    assert _pedidos(_lead("financiado", **credito)) == pedidos


def test_what_nobody_answered_yet_is_shown_but_owes_nothing():
    itens = _chaves(_lead("financiado"), "credito")
    assert set(itens) == FGTS_OU_CAIXA | {"extrato_fgts_comprador", "extrato_bancario_comprador", "ficha_banco_comprador"}
    assert all(i["opcional"] for i in itens.values())
    assert _chaves(_lead("a_vista"), "credito") == {} and _chaves(_lead(None), "credito") == {}


@pytest.mark.parametrize("forma", ["a_vista", "financiado"])
def test_the_buyers_basic_papers_come_with_the_proposal_however_it_is_paid(forma):
    itens = _chaves(_lead(forma), "proposta")
    assert set(itens) == {"email_comprador", "matricula", "iptu"} | (BASICOS - {"identidade_comprador"})
    assert itens["pacto_antenupcial_comprador"]["opcional"]
    assert itens["email_comprador"]["dado"] and not itens["email_comprador"]["opcional"]


def test_a_confirmed_lead_upload_counts_as_received():
    linhas = _lead("financiado", [("documento_anexado", {"categoria": "identidade_comprador", "parte": "comprador", "documento_id": "d1"})])
    item = _chaves(linhas, "antes_da_visita")["identidade_comprador"]
    assert item["situacao"] == "recebido" and item["documento_ids"] == ["d1"]
    assert next(e for e in linhas if e["etapa"] == "antes_da_visita")["faltando"] == 0


def test_data_items_come_from_the_record_not_from_typing():
    itens = _chaves(_lead("financiado", dados={"nome_comprador": True, "telefone_comprador": True, "modalidade": True}), "primeiro_contato")
    assert {k: v["situacao"] for k, v in itens.items()} == {"nome_comprador": "recebido", "telefone_comprador": "recebido", "modalidade": "recebido",
                                                             "email_comprador": "falta"}


def test_stage_of_a_lead_by_situation():
    assert de.etapa_do_lead("novo", None) == "primeiro_contato"
    assert de.etapa_do_lead("visita_marcada", None) == "antes_da_visita"
    assert de.etapa_do_lead("visitou", "financiado") == "credito"
    assert de.etapa_do_lead("visitou", "a_vista") == "proposta"
    assert de.etapa_do_lead("credito", "financiado") == "credito"
    assert de.etapa_do_lead("encerrado", None) is None


def test_missing_documents_warn_on_the_lead_step_never_block():
    avisos = de.avisos_lead(_lead("financiado", banco="caixa", usa_fgts=True, clt=True))
    assert "Documento de identidade do comprador (RG e CPF, CNH ou CIN)" in avisos["visita_resultado"]
    assert "Matrícula do imóvel" in avisos["registrar_proposta"]
    assert "Três últimos holerites do comprador" in avisos["aprovar_credito"]
    assert "E-mail do comprador (se tiver)" not in sum(avisos.values(), [])          # optional rows never warn


def test_lead_upload_categories_are_the_file_rows_of_the_lead_stages():
    cats = de.categorias_do_lead()
    assert set(cats) == BASICOS | FGTS_OU_CAIXA | {"ficha_banco_comprador", "extrato_fgts_comprador", "extrato_bancario_comprador", "matricula", "iptu",
                                                   "matricula_permuta", "iptu_permuta"}
    assert set(cats) <= de.todas_as_chaves()
    assert cats["matricula"]["parte"] == "imovel" and cats["identidade_comprador"]["parte"] == "comprador"


# ----------------------------------------------------------------------------- the sale's checklist after the move


def test_registry_and_tax_moved_from_accepted_proposal_to_the_proposal():
    neg = _chaves(de.checklist(_p(), hoje=HOJE), "em_negociacao")
    nova = _chaves(de.checklist(_p(), hoje=HOJE), "nova")
    assert "matricula" not in neg and "iptu" not in neg
    assert "matricula" in nova and "iptu" in nova and "email_comprador" in nova


def _venda(modalidade="financiado", forma=None, eventos=(), **comp):
    return SimpleNamespace(modalidade=modalidade, forma=forma, rodadas=[], composicao_final=comp, eventos=[SimpleNamespace(tipo=t, data=d) for t, d in eventos])


def test_the_sale_asks_the_buyer_with_the_proposal_and_the_seller_once_it_is_accepted():
    linhas = de.checklist(_p(), hoje=HOJE)
    assert BASICOS <= set(_chaves(linhas, "nova"))
    assert set(_chaves(linhas, "em_negociacao")) == {k.replace("comprador", "vendedor") for k in BASICOS}
    assert not set(_chaves(linhas, "nova")) & set(_chaves(linhas, "em_negociacao"))          # no row is asked twice


def test_a_cash_sale_asks_the_buyer_nothing_but_the_basic_papers():
    nova = _chaves(de.checklist(_p("a_vista"), hoje=HOJE), "nova")
    assert set(nova) == BASICOS | {"email_comprador", "matricula", "iptu"}


@pytest.mark.parametrize("comp, conosco", [
    ({"credito_aprovado_origem": "com_a_one"}, True), ({"credito_aprovado_origem": "app_do_banco"}, False),
    ({"credito_aprovado_origem": "app_do_banco", "origem_financiamento": "vai_fazer_com_a_one"}, True), ({}, None)])
def test_who_runs_the_financing_is_read_from_the_terms(comp, conosco):
    assert de.caso_da_venda(_venda(**comp)).conosco is conosco


def test_the_form_of_the_proposal_counts_before_it_is_accepted():
    caso = de.caso_da_venda(_venda(None, "financiado", banco="caixa", credito_aprovado_origem="com_a_one", comprador_clt=False))
    assert caso == de.CasoDosDocumentos(financiado=True, conosco=True, banco="caixa", usa_fgts=False, clt=False)


# ----------------------------------------------------------------------------- the swap: each side is buyer AND seller


@pytest.mark.parametrize("p", [_venda("a_vista", tem_permuta=True), _venda("a_vista", permuta_centavos=30_000_000), _venda("permuta")])
def test_in_a_swap_the_buyer_owes_the_sellers_certidoes_and_the_papers_of_the_property_given(p):
    linhas = de.checklist(p, hoje=HOJE)
    contrato = _chaves(linhas, "contrato")
    do_vendedor = {k for k, i in contrato.items() if i["parte"] == "vendedor" and not i["opcional"]}
    assert do_vendedor and {f"{k}_comprador" for k in do_vendedor} == {k for k, i in contrato.items() if i["parte"] == "comprador"}
    assert {"cnd_iptu_permuta", "cnd_condominio_permuta"} <= set(contrato)
    assert {"matricula_permuta", "iptu_permuta"} <= set(_chaves(linhas, "nova"))
    assert {"guia_itbi", "guia_itbi_permuta", "comprovante_itbi_permuta"} <= set(_chaves(linhas, "escritura"))      # two transfers, two taxes


def test_without_a_swap_nothing_of_it_is_asked():
    for modalidade in ("a_vista", "financiado"):
        chaves = {i["chave"] for e in de.checklist(_venda(modalidade), hoje=HOJE) for i in e["itens"]}
        assert not [c for c in chaves if c.endswith("_permuta") or (c.startswith("certidao_") and c.endswith("_comprador") and "estado_civil" not in c)]


def test_what_was_sent_as_proof_of_income_still_answers_the_payslips():
    anexo = [("documento_anexado", {"categoria": "comprovante_renda_comprador", "parte": "comprador", "documento_id": "d9"})]
    p = _venda(banco="caixa", credito_aprovado_origem="com_a_one", eventos=anexo)
    assert _chaves(de.checklist(p, hoje=HOJE), "nova")["holerites_comprador"]["situacao"] == "recebido"


def test_an_old_cpf_upload_still_satisfies_the_buyer_identity():
    p = _p(eventos=[("documento_anexado", {"categoria": "cpf_comprador", "parte": "comprador", "documento_id": "d0"})])
    assert _chaves(de.checklist(p, hoje=HOJE), "nova")["identidade_comprador"]["situacao"] == "recebido"


def test_cash_deed_asks_the_itbi_and_the_scanned_deed():
    esc = _chaves(de.checklist(_p("a_vista"), hoje=HOJE), "escritura")
    assert {"guia_itbi", "comprovante_itbi", "escritura_digitalizada"} <= set(esc)
    assert _chaves(de.checklist(_p("financiado"), hoje=HOJE), "escritura") == {}


def test_one_catalog_the_sale_stage_rows_are_drawn_from_the_lead_stage_rows():
    cat = de.catalogo()
    lead = {i["chave"]: i for e in ("antes_da_visita", "credito", "proposta") for i in cat[e]}
    for i in cat["nova"]:
        assert lead[i["chave"]] == i                                   # the same row object shape, never a second hand-kept copy


def test_contrato_pede_todas_as_certidoes_do_vendedor_e_fgts_so_de_empresa():
    """The SW matrix (sellers' tab) row by row; the FGTS regularity is a company's paper: one optional row, never asked of a person."""
    from app.modules.certidoes import registry
    from app.modules.processos import documentos_etapas as de

    chaves = [i["chave"] for i in de._certidoes()]
    esperadas = {f"certidao_{m['tipo']}" for m in registry.MATRIZ_LINHAS} - {"certidao_serasa", "certidao_fgts_regularidade"}
    assert set(chaves) == esperadas and len(chaves) == len(esperadas) == 10     # + Serasa Crednet = the 11 of a person
    assert de.CATEGORIAS_EQUIVALENTES["fgts_regularidade"] == ("fgts_regularidade", "certidao_fgts_regularidade")
    assert "certidao_fgts_regularidade" in de.todas_as_chaves()                 # what was sent under the old row still counts
