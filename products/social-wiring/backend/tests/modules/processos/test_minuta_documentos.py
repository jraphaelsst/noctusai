""""Gerar minuta" requires the DOCUMENTS of the sale in the system, not only its data (owner decision 2026-12-14).

The gate is the sale's own checklist up to the `contrato` stage. A file row needs a real confirmed file: a manual "recebido" still shows as received
on the checklist and still stops the generation. Every other step keeps only warning."""
from __future__ import annotations

import pytest
from noctusai_lib.domain.event_store import ANY_VERSION, NewEvent
from noctusai_lib.integrations.docx_render import get_docx_render_adapter

from app.modules.processos.documentos_etapas import checklist
from app.modules.processos.minuta_gerada import GeradorMinuta
from tests.modules.card_hub import contrato_gerador_fixtures as fx

from .conftest import GILSON, ORG


def venda(mundo, *, modalidade="financiado", menos=(), **over):
    """Complete DATA (the generator's fixture) and every document in the system but `menos`."""
    pid = mundo.processo_em_andamento(modalidade, contrato_aberto=True, **over)
    mundo.gerador = GeradorMinuta(mundo.servico, carregar_imovel=lambda *a: None, adapter=get_docx_render_adapter(real=True),
                                  politica=fx.politica_variante(1), hoje=lambda: fx.REFERENCIA, montar=lambda p, conf, imovel: fx.variante(1))
    mundo.documentar(pid, menos=menos)
    return pid


def prontidao(mundo, pid):
    return mundo.get(f"/{pid}/minuta/prontidao").json()["data"]


def gerar(mundo, pid):
    return mundo.post(f"/{pid}/minuta/gerar", {"expected_version": mundo.servico.carregar(ORG, pid).versao})


def marcar(mundo, pid, categoria, parte, situacao):
    r = mundo.es.append(ORG, "processo_venda", pid, [NewEvent("documento_marcado", {"categoria": categoria, "parte": parte, "situacao": situacao},
                                                             metadata={"actor_id": GILSON})], expected_version=ANY_VERSION)
    assert r.status == "ok"


def test_a_missing_document_only_warns_and_the_contract_is_generated(mundo):
    """Owner 2026-12-16 (reverses 2026-12-14): missing documents never stop the contract; the readiness still lists them."""
    pid = venda(mundo, menos=("matricula",))
    d = prontidao(mundo, pid)
    assert d["pronto"] and d["faltando"] == [] and d["documentacao_completa"] is False
    assert d["documentos_faltando"] == [{"chave": "matricula", "rotulo": "Matrícula do imóvel", "parte": "imovel", "etapa": "nova", "etapa_rotulo": "Nova",
                                         "motivo": "sem_arquivo", "falta_de": []}]
    assert gerar(mundo, pid).status_code == 201
    assert len(mundo.servico.carregar(ORG, pid).minuta_versoes) == 1


def test_everything_in_the_system_generates(mundo):
    pid = venda(mundo)
    d = prontidao(mundo, pid)
    assert d["pronto"] and d["documentos_faltando"] == [] and d["documentacao_completa"] is True
    assert gerar(mundo, pid).status_code == 201


def test_marked_received_without_a_file_is_still_listed_and_the_checklist_keeps_showing_it_received(mundo):
    pid = venda(mundo, menos=("iptu",))
    marcar(mundo, pid, "iptu", "imovel", "recebido")
    [falta] = prontidao(mundo, pid)["documentos_faltando"]
    assert (falta["chave"], falta["motivo"]) == ("iptu", "marcado_sem_arquivo")
    assert gerar(mundo, pid).status_code == 201                                     # listed as a warning, never a stop (2026-12-16)
    linha = next(i for e in checklist(mundo.servico.carregar(ORG, pid), hoje=mundo.servico.hoje()) for i in e["itens"] if i["chave"] == "iptu")
    assert linha["situacao"] == "recebido"


def test_a_row_that_does_not_apply_and_the_optional_rows_do_not_stop_it(mundo):
    pid = venda(mundo, menos=("cnd_condominio",))                               # `documentar` never files an optional row
    assert [f["chave"] for f in prontidao(mundo, pid)["documentos_faltando"]] == ["cnd_condominio"]
    marcar(mundo, pid, "cnd_condominio", "imovel", "nao_se_aplica")
    assert prontidao(mundo, pid)["pronto"] and gerar(mundo, pid).status_code == 201


def test_a_data_row_is_satisfied_by_its_mark(mundo):
    pid = venda(mundo, menos=("email_comprador",))
    [falta] = prontidao(mundo, pid)["documentos_faltando"]
    assert (falta["chave"], falta["motivo"]) == ("email_comprador", "sem_informacao")
    marcar(mundo, pid, "email_comprador", "comprador", "recebido")
    assert prontidao(mundo, pid)["documentos_faltando"] == []


@pytest.mark.parametrize("credito,pede", [("com_a_one", True), ("app_do_banco", False)])
def test_the_credit_papers_are_asked_only_when_the_agency_runs_the_financing(mundo, credito, pede):
    from .conftest import composicao_financiada

    papeis = ("imposto_renda_comprador", "holerites_comprador", "extrato_fgts_comprador")           # the default terms: Caixa, with FGTS
    pid = venda(mundo, menos=papeis, composicao=composicao_financiada(credito_aprovado_origem=credito))
    assert {f["chave"] for f in prontidao(mundo, pid)["documentos_faltando"]} == (set(papeis) if pede else set())


def test_documents_of_the_later_stages_do_not_stop_it(mundo):
    pid = venda(mundo)
    depois = [i["chave"] for e in checklist(mundo.servico.carregar(ORG, pid), hoje=mundo.servico.hoje()) if e["etapa"] in ("sinal", "financiamento") for i in e["itens"]
              if i["situacao"] == "falta"]
    assert "comprovante_sinal" in depois and "contrato_banco" in depois
    assert prontidao(mundo, pid)["documentos_faltando"] == []


def test_a_file_deleted_on_request_no_longer_counts(mundo):
    pid = venda(mundo)
    doc = next(i["documento_ids"][0] for e in checklist(mundo.servico.carregar(ORG, pid), hoje=mundo.servico.hoje()) for i in e["itens"] if i["chave"] == "matricula")
    mundo.es.append(ORG, "processo_venda", pid, [NewEvent("documento_removido_a_pedido", {"documento_id": doc})], expected_version=ANY_VERSION)
    assert [(f["chave"], f["motivo"]) for f in prontidao(mundo, pid)["documentos_faltando"]] == [("matricula", "sem_arquivo")]


def test_missing_documents_and_missing_data_are_two_lists(mundo):
    pid = mundo.processo_em_andamento(contrato_aberto=True)
    d = prontidao(mundo, pid)
    assert d["documentos_faltando"] and d["faltando"]
    r = gerar(mundo, pid).json()
    assert (r["code"], r["documentos_faltando"], r["faltando"]) == ("dados_faltando", d["documentos_faltando"], d["faltando"])
    mundo.documentar(pid)
    r = gerar(mundo, pid).json()
    assert r["code"] == "dados_faltando" and r["documentos_faltando"] == [] and r["faltando"]


def test_a_missing_document_still_only_warns_on_the_other_steps(mundo):
    pid = mundo.processo_em_andamento()
    assert "iptu" in {i["chave"] for e in checklist(mundo.servico.carregar(ORG, pid), hoje=mundo.servico.hoje()) for i in e["itens"] if i["situacao"] == "falta"}
    mundo.abrir_contrato(pid)                                                       # both steps of the contract track are accepted
