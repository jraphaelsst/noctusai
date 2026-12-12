"""Who should have collected a sale document, who handed it over and how (2026-12-11): the lead's vocabulary and rule
(`app.modules.documentos_coleta`) on the sale's checklist uploads, recorded on the row AND on `documento_anexado` (ids/enums only)."""
from __future__ import annotations

import pytest

from app.modules import documentos_coleta as coleta

from .conftest import CORRETOR_A, GILSON, ORG, ROSTER_A, ROSTER_B, ROSTER_FORA

BYTES = b"%PDF-1.4 certidao"


def _meta(**over):
    return {"parte": "comprador", "tipo": "pessoal", "nome": "rg.pdf", "mime": "application/pdf", "tamanho_bytes": len(BYTES),
            "categoria": "identidade_comprador", **over}


def _subir(mundo, pid, **over):
    r = mundo.post(f"/{pid}/documentos/uploads", _meta(**over))
    assert r.status_code == 201, r.text
    doc = r.json()["data"]["documento_id"]
    assert mundo.chamar("PUT", f"/{pid}/documentos/{doc}/conteudo", GILSON, raw=BYTES, headers={"Content-Type": "application/pdf"}).status_code == 200
    return doc, mundo.post(f"/{pid}/documentos/{doc}/confirmar", {})


def test_the_form_gets_the_roster_with_this_cases_broker_pre_selected_and_the_channels(mundo):
    pid = mundo.registrar(CORRETOR_A)
    d = mundo.get(f"/{pid}/documentos/coleta").json()["data"]
    assert d["corretor_id"] == ROSTER_A                                   # the case's corretor login -> its roster broker (one click)
    assert [(c["id"], c["ativo"]) for c in d["corretores"]] == [(ROSTER_A, True), (ROSTER_FORA, False), (ROSTER_B, True)]      # by name
    assert d["canais"] == ["whatsapp", "email", "presencial", "sistema", "outro"]


def test_a_case_whose_broker_has_no_roster_entry_pre_selects_nobody(mundo):
    pid = mundo.registrar(CORRETOR_A)
    mundo.corretores.logins.clear()
    assert mundo.get(f"/{pid}/documentos/coleta").json()["data"]["corretor_id"] is None


def test_a_checklist_upload_must_say_who_should_have_collected_it(mundo):
    pid = mundo.registrar(CORRETOR_A)
    r = mundo.post(f"/{pid}/documentos/uploads", _meta())
    assert r.status_code == 422 and r.json()["code"] == "campo_invalido"
    assert r.json()["campos"] == [{"chave": "responsavel_coleta_tipo", "mensagem": "Escolha o corretor ou o escritório."}]
    assert r.json()["detail"] == "Diga quem deveria ter coletado este documento."


@pytest.mark.parametrize("over,chave", [
    ({"responsavel_coleta_tipo": "corretor"}, "responsavel_coleta_corretor_id"),                                    # a broker, but which?
    ({"responsavel_coleta_tipo": "escritorio", "responsavel_coleta_corretor_id": ROSTER_A}, "responsavel_coleta_corretor_id"),
    ({"responsavel_coleta_tipo": "corretor", "responsavel_coleta_corretor_id": ROSTER_FORA}, "responsavel_coleta_corretor_id"),  # inactive
    ({"responsavel_coleta_tipo": "escritorio", "recebido_de_corretor_id": "00000000-0000-4000-8000-0000000000ff"}, "recebido_de_corretor_id"),
])
def test_the_broker_must_be_an_active_roster_broker(mundo, over, chave):
    pid = mundo.registrar(CORRETOR_A)
    r = mundo.post(f"/{pid}/documentos/uploads", _meta(**over))
    assert r.status_code == 422 and r.json()["code"] == "corretor_invalido" and r.json()["campos"][0]["chave"] == chave


def test_an_unknown_channel_is_refused(mundo):
    pid = mundo.registrar(CORRETOR_A)
    r = mundo.post(f"/{pid}/documentos/uploads", _meta(responsavel_coleta_tipo="escritorio", canal="pombo"))
    assert r.status_code == 422


def test_the_origin_is_recorded_on_the_row_and_on_the_fact(mundo):
    pid = mundo.registrar(CORRETOR_A)
    doc, r = _subir(mundo, pid, responsavel_coleta_tipo="corretor", responsavel_coleta_corretor_id=ROSTER_A,
                    recebido_de_corretor_id=ROSTER_B, canal="whatsapp")
    assert r.status_code == 200, r.text
    esperado = {"responsavel_coleta_tipo": "corretor", "responsavel_coleta_corretor_id": ROSTER_A, "recebido_de_corretor_id": ROSTER_B,
                "canal": "whatsapp"}
    assert coleta.campos_de(mundo.repo.ler_documento(ORG, pid, doc)) == esperado
    [fato] = [e for e in mundo.servico.carregar(ORG, pid).eventos if e.tipo == "documento_anexado"]
    assert coleta.campos_de(fato.data) == esperado
    assert coleta.campos_de(r.json()["data"]) == esperado
    [listado] = mundo.get(f"/{pid}/documentos").json()["data"]
    assert coleta.campos_de(listado) == esperado


def test_a_file_that_is_no_checklist_document_does_not_need_the_origin(mundo):
    """The contract the office drafted (no `categoria`) is no collected document: the type may be omitted, a sent value is still checked."""
    pid = mundo.registrar(CORRETOR_A)
    ok = mundo.post(f"/{pid}/documentos/uploads", {"parte": "venda", "tipo": "contrato", "nome": "c.pdf", "mime": "application/pdf", "tamanho_bytes": 10})
    assert ok.status_code == 201
    ruim = mundo.post(f"/{pid}/documentos/uploads", {"parte": "venda", "tipo": "contrato", "nome": "c.pdf", "mime": "application/pdf",
                                                     "tamanho_bytes": 10, "responsavel_coleta_corretor_id": ROSTER_FORA})
    assert ruim.status_code == 422 and ruim.json()["code"] == "corretor_invalido"


def test_the_form_read_is_staff_only_and_needs_the_platform_token(mundo):
    pid = mundo.registrar(CORRETOR_A)
    r = mundo.get(f"/{pid}/documentos/coleta", CORRETOR_A)
    assert r.status_code == 403 and r.json()["code"] == "papel_insuficiente"
    assert mundo.chamar("GET", f"/{pid}/documentos/coleta", token=None).status_code == 401


def test_the_shared_rule_is_the_leads_rule():
    """One rule for both flows: the same refusal codes and messages the lead's upload answers."""
    roster = {ROSTER_A}
    coleta.validar({"responsavel_coleta_tipo": "escritorio"}, roster)
    coleta.validar({"responsavel_coleta_tipo": "corretor", "responsavel_coleta_corretor_id": ROSTER_A, "canal": "email"}, roster)
    coleta.validar({}, roster, exige_responsavel=False)
    with pytest.raises(coleta.ColetaRecusada) as e:
        coleta.validar({}, roster)
    assert (e.value.codigo, e.value.mensagem) == ("campo_invalido", "Diga quem deveria ter coletado este documento.")
    assert coleta.do_corretor(ROSTER_A) == {"responsavel_coleta_tipo": "corretor", "responsavel_coleta_corretor_id": ROSTER_A,
                                            "recebido_de_corretor_id": ROSTER_A, "canal": "sistema"}
