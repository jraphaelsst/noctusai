"""The owner's map of which document is collected at which stage (2026-12-11): ONE catalog (`processos.documentos_etapas`) for the lead stages and
the sale stages. Pure functions, no IO: the lead checklist, the sale checklist after the move, the warning a step carries."""
from __future__ import annotations

from datetime import date
from types import SimpleNamespace

from app.modules.processos import documentos_etapas as de

HOJE = date(2026, 12, 16)      # any day: these events carry no date, so no certidão here ages


def _lead(forma=None, eventos=(), dados=None):
    return de.checklist_lead([{"tipo": t, "data": d} for t, d in eventos], forma, dados or {}, hoje=HOJE)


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


def test_credit_documents_only_for_a_financed_lead():
    credito = {"ficha_banco_comprador", "comprovante_renda_comprador", "extrato_fgts_comprador", "comprovante_endereco_comprador"}
    assert set(_chaves(_lead("financiado"), "credito")) == credito
    assert _chaves(_lead("a_vista"), "credito") == {}
    assert _chaves(_lead(None), "credito") == {}


def test_proposal_asks_email_and_the_property_registry_and_tax():
    itens = _chaves(_lead("a_vista"), "proposta")
    assert set(itens) == {"email_comprador", "matricula", "iptu"}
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
    avisos = de.avisos_lead(_lead("financiado"))
    assert "Documento de identidade do comprador (RG e CPF, CNH ou CIN)" in avisos["visita_resultado"]
    assert "Matrícula do imóvel" in avisos["registrar_proposta"]
    assert "Comprovante de renda do comprador" in avisos["aprovar_credito"]
    assert "E-mail do comprador (se tiver)" not in sum(avisos.values(), [])          # optional rows never warn


def test_lead_upload_categories_are_the_file_rows_of_the_lead_stages():
    cats = de.categorias_do_lead()
    assert set(cats) == {"identidade_comprador", "ficha_banco_comprador", "comprovante_renda_comprador", "extrato_fgts_comprador",
                         "comprovante_endereco_comprador", "matricula", "iptu"}
    assert set(cats) <= de.todas_as_chaves()
    assert cats["matricula"]["parte"] == "imovel" and cats["identidade_comprador"]["parte"] == "comprador"


# ----------------------------------------------------------------------------- the sale's checklist after the move


def test_registry_and_tax_moved_from_accepted_proposal_to_the_proposal():
    neg = _chaves(de.checklist(_p(), hoje=HOJE), "em_negociacao")
    nova = _chaves(de.checklist(_p(), hoje=HOJE), "nova")
    assert "matricula" not in neg and "iptu" not in neg
    assert "matricula" in nova and "iptu" in nova and "email_comprador" in nova


def test_the_proposal_stage_of_a_sale_does_not_repeat_what_the_accepted_proposal_asks():
    nova = _chaves(de.checklist(_p(), hoje=HOJE), "nova")
    assert "identidade_comprador" not in nova and "comprovante_endereco_comprador" not in nova
    assert {"ficha_banco_comprador", "comprovante_renda_comprador", "extrato_fgts_comprador"} <= set(nova)
    assert not ({"ficha_banco_comprador", "comprovante_renda_comprador"} & set(_chaves(de.checklist(_p("a_vista"), hoje=HOJE), "nova")))


def test_accepted_proposal_asks_every_party_identity_marriage_and_address():
    neg = _chaves(de.checklist(_p(), hoje=HOJE), "em_negociacao")
    for parte in ("comprador", "vendedor"):
        for base in ("identidade", "certidao_estado_civil", "pacto_antenupcial", "comprovante_endereco"):
            assert f"{base}_{parte}" in neg


def test_an_old_cpf_upload_still_satisfies_the_buyer_identity():
    p = _p(eventos=[("documento_anexado", {"categoria": "cpf_comprador", "parte": "comprador", "documento_id": "d0"})])
    assert _chaves(de.checklist(p, hoje=HOJE), "em_negociacao")["identidade_comprador"]["situacao"] == "recebido"


def test_cash_deed_asks_the_itbi_and_the_scanned_deed():
    esc = _chaves(de.checklist(_p("a_vista"), hoje=HOJE), "escritura")
    assert {"guia_itbi", "comprovante_itbi", "escritura_digitalizada"} <= set(esc)
    assert _chaves(de.checklist(_p("financiado"), hoje=HOJE), "escritura") == {}


def test_one_catalog_the_sale_stage_rows_are_drawn_from_the_lead_stage_rows():
    cat = de.catalogo()
    lead = {i["chave"]: i for e in ("antes_da_visita", "credito", "proposta") for i in cat[e]}
    for i in cat["nova"]:
        assert lead[i["chave"]] == i                                   # the same row object shape, never a second hand-kept copy
