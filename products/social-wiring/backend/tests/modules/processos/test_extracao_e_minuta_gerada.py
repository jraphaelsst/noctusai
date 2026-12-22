"""Extraction on upload + confirmation of the read data + 'Gerar minuta' (owner goal 2026-12-11).

Nobody types the parties' data: confirming a document of an extractable category reads it in the background through the card_hub's
extractor seam (here the seed's Fake), the reading lands in a tenant table, the stream carries ids/enums only, the team confirms or
corrects (a new row, never an overwrite), and 'Gerar minuta' runs the card_hub contract generator over the processo's data: a named
pt-BR list of what is missing, or the next version (origem gerada), editable and approved as today.
"""
from __future__ import annotations

from noctusai_lib.domain.document_extraction import Estado, Resultado
from noctusai_lib.integrations.docx_render import get_docx_render_adapter
from noctusai_lib.integrations.documents.leitura_paga import ERRO_ORCAMENTO_ESGOTADO, leitura_paga_permitida
from noctusai_lib.integrations.documents import FakeIdentityExtractor, IdentityFields

from app.modules.processos import minuta_gerada
from app.modules.processos.extracao import dados_confirmados
from app.modules.processos.minuta_gerada import GeradorMinuta
from tests.modules.card_hub import contrato_gerador_fixtures as fx

from .conftest import CORRETOR_A, GILSON, ORG

BYTES = b"%PDF-1.4 rg do comprador"
CPF_LIDO = "412.954.238-98"            # what the seed FakeIdentityExtractor reads


def anexar(mundo, pid, categoria="identidade_comprador", parte="comprador", user=GILSON):
    r = mundo.post(f"/{pid}/documentos/uploads", {"parte": parte, "tipo": "pessoal", "nome": "doc.pdf", "mime": "application/pdf",
                                                  "tamanho_bytes": len(BYTES), "categoria": categoria,
                                                  "responsavel_coleta_tipo": "escritorio"}, user)
    assert r.status_code == 201, r.text
    doc = r.json()["data"]["documento_id"]
    assert mundo.chamar("PUT", f"/{pid}/documentos/{doc}/conteudo", user, raw=BYTES, headers={"Content-Type": "application/pdf"}).status_code == 200
    return doc, mundo.post(f"/{pid}/documentos/{doc}/confirmar", {}, user)


def eventos(mundo, pid, tipo):
    return [e for e in mundo.servico.carregar(ORG, pid).eventos if e.tipo == tipo]


# --------------------------------------------------------------------------- extraction on confirm


def test_confirming_an_identity_document_reads_it_through_the_card_extractor_and_records_the_outcome(mundo):
    pid = mundo.processo_em_andamento()
    doc, r = anexar(mundo, pid)
    assert r.status_code == 200 and r.json()["data"]["extracao"] == "em_andamento"
    assert mundo.extrator_pedidos == [(ORG, "rg")]                                   # the card's identity factory, per org
    assert mundo.extrator.tipos_documento == [None]                                  # one slot for RG/CNH/CIN: the seed classifies
    [row] = mundo.repo.listar_extracoes(ORG, pid, doc)
    assert row["situacao"] == "concluida" and row["parte"] == "comprador"
    assert row["campos"]["cpf"]["valor"] == CPF_LIDO and row["campos"]["nome_oficial"]["confianca"] == "alta"
    [pedido], [feito] = eventos(mundo, pid, "documento_extracao_solicitada"), eventos(mundo, pid, "documento_extracao_concluida")
    assert pedido.data["extracao_id"] == feito.data["extracao_id"] == row["extracao_id"]
    assert feito.data["campos"]["cpf"] == "alta"
    assert CPF_LIDO not in str(feito.data) and "FULANO" not in str(feito.data) and "FULANO" not in str(pedido.data)    # LGPD: no value in a fact
    tela = mundo.get(f"/{pid}/documentos/{doc}/extracao").json()["data"]
    assert tela["situacao"] == "concluida" and tela["parte"] == "comprador"
    cpf = next(c for c in tela["campos"] if c["campo"] == "cpf")
    assert cpf == {"campo": "cpf", "rotulo": "CPF", "valor_lido": CPF_LIDO, "confianca": "alta", "valor_confirmado": None, "origem": None}
    again = mundo.post(f"/{pid}/documentos/{doc}/confirmar", {})                      # a double click reads nothing twice
    assert again.status_code == 200 and again.json()["data"]["extracao"] is None
    assert len(mundo.repo.listar_extracoes(ORG, pid, doc)) == 1 and len(mundo.extrator_pedidos) == 1


def test_an_address_proof_reads_only_the_address_and_other_categories_are_not_read(mundo):
    pid = mundo.processo_em_andamento()
    _, r = anexar(mundo, pid, categoria="comprovante_sinal", parte="venda")
    assert r.json()["data"]["extracao"] is None and mundo.extrator_pedidos == []
    doc, _ = anexar(mundo, pid, categoria="comprovante_endereco_vendedor", parte="vendedor")
    assert mundo.extrator_pedidos == [(ORG, "comprovante_endereco")]
    [row] = mundo.repo.listar_extracoes(ORG, pid, doc)
    assert row["parte"] == "vendedor" and not set(row["campos"]) - {f"endereco_{k}" for k in ("logradouro", "numero", "complemento", "bairro", "cidade", "uf", "cep")}


def test_a_failed_reading_is_recorded_never_silent_and_can_be_read_again(mundo):
    pid = mundo.processo_em_andamento()
    mundo.extrator = FakeIdentityExtractor(IdentityFields(kind="image", error="vision_failed", error_message="x"))
    doc, _ = anexar(mundo, pid)
    [falha] = eventos(mundo, pid, "documento_extracao_falhou")
    assert falha.data["motivo"] == "erro_do_leitor"
    assert mundo.get(f"/{pid}/documentos/{doc}/extracao").json()["data"]["situacao"] == "falhou"
    mundo.extrator = FakeIdentityExtractor()
    r = mundo.post(f"/{pid}/documentos/{doc}/extracao", {})
    assert r.status_code == 202 and r.json()["data"]["situacao"] == "em_andamento"
    rows = mundo.repo.listar_extracoes(ORG, pid, doc)
    assert [x["situacao"] for x in rows] == ["falhou", "concluida"] and rows[0]["extracao_id"] != rows[1]["extracao_id"]
    assert mundo.get(f"/{pid}/documentos/{doc}/extracao").json()["data"]["situacao"] == "concluida"


class _LeitorQueRespeitaOOrcamento(FakeIdentityExtractor):
    """The seed ladder's behaviour under `sem_leitura_paga()`: no paid read, the error `orcamento_esgotado` as a VALUE."""

    async def extract(self, content, **kw):
        if not leitura_paga_permitida():
            return IdentityFields(kind="pdf", error=ERRO_ORCAMENTO_ESGOTADO, error_message="orcamento")
        return await super().extract(content, **kw)


def test_every_reading_runs_through_the_document_extraction_organ_and_logs_its_transitions(mundo):
    pid = mundo.processo_em_andamento()
    doc, _ = anexar(mundo, pid)
    log = mundo.eventos_extracao.events
    assert [(e.de_estado, e.para_estado, e.resultado) for e in log] == [
        (Estado.PENDENTE, Estado.PROCESSANDO, Resultado.INICIADA), (Estado.PROCESSANDO, Estado.CONCLUIDA, Resultado.OK)]
    assert {e.alvo for e in log} == {"processo_documentos"} and {e.documento_id for e in log} == {doc}
    assert {e.org_id for e in log} == {ORG} and {e.tipo_documento for e in log} == {"rg"}
    assert log[1].duracao_ms is not None and CPF_LIDO not in str(log)                # ids + enums + duration, never a value
    assert mundo.gasto.reads >= 1                                                    # the org's budget was asked before the read


def test_past_the_monthly_limit_the_document_is_still_read(mundo):
    pid = mundo.processo_em_andamento()
    mundo.gasto.gasto[ORG] = 10_000.0                                                # far past the org's monthly limit
    mundo.extrator = _LeitorQueRespeitaOOrcamento()
    doc, r = anexar(mundo, pid)
    assert r.status_code == 200
    assert [x["situacao"] for x in mundo.repo.listar_extracoes(ORG, pid, doc)] == ["concluida"]
    assert eventos(mundo, pid, "documento_extracao_adiada") == []


def test_an_unreadable_spend_defers_the_reading_without_a_paid_read_and_nothing_is_lost(mundo):
    pid = mundo.processo_em_andamento()
    mundo.gasto.fail_with = RuntimeError("ledger down")                              # the spend cannot be read: fail closed
    mundo.extrator = _LeitorQueRespeitaOOrcamento()
    doc, r = anexar(mundo, pid)
    assert r.status_code == 200                                                      # the upload itself is never refused
    [row] = mundo.repo.listar_extracoes(ORG, pid, doc)
    assert row["situacao"] == "adiada" and row["motivo_falha"] == "orcamento_esgotado" and row["campos"] == {}
    [adiada] = eventos(mundo, pid, "documento_extracao_adiada")
    assert adiada.data == {"documento_id": doc, "extracao_id": row["extracao_id"], "motivo": "orcamento_esgotado"}
    assert eventos(mundo, pid, "documento_extracao_falhou") == []
    assert mundo.eventos_extracao.events[-1].resultado is Resultado.ORCAMENTO_ESGOTADO
    assert mundo.eventos_extracao.events[-1].para_estado is Estado.PENDENTE
    tela = mundo.get(f"/{pid}/documentos/{doc}/extracao").json()["data"]
    assert tela["situacao"] == "adiada" and tela["motivo_falha"] == "orcamento_esgotado"
    mundo.gasto.fail_with = None                                                     # the spend can be read again
    assert mundo.post(f"/{pid}/documentos/{doc}/extracao", {}).status_code == 202
    assert [x["situacao"] for x in mundo.repo.listar_extracoes(ORG, pid, doc)] == ["adiada", "concluida"]


def test_a_marriage_certificate_is_read_with_the_partys_confirmed_identity_as_the_selector(mundo):
    pid = mundo.processo_em_andamento()
    doc, _ = anexar(mundo, pid)
    ext = mundo.repo.listar_extracoes(ORG, pid, doc)[0]
    assert mundo.post(f"/{pid}/partes/comprador/dados", {"extracao_id": ext["extracao_id"], "campos": {"nome_oficial": "FULANO DE TAL SILVA", "cpf": CPF_LIDO}}).status_code == 200
    anexar(mundo, pid, categoria="certidao_estado_civil_comprador")
    assert mundo.extrator_pedidos[-1] == (ORG, "certidao_casamento")
    titular = mundo.extrator.titulares[-1]
    assert titular.nome == "FULANO DE TAL SILVA" and titular.cpf == CPF_LIDO


# --------------------------------------------------------------------------- confirmation / correction


def test_confirming_and_correcting_is_a_new_row_and_never_overwrites_the_reading(mundo):
    pid = mundo.processo_em_andamento()
    doc, _ = anexar(mundo, pid)
    ext = mundo.repo.listar_extracoes(ORG, pid, doc)[0]
    corpo = {"extracao_id": ext["extracao_id"], "campos": {"nome_oficial": "FULANO DE TAL SILVA", "cpf": "11144477735", "nome_mae": "MARIA DE TAL"}}
    r = mundo.post(f"/{pid}/partes/comprador/dados", corpo)
    assert r.status_code == 200, r.text
    origens = {c["campo"]: c["origem"] for c in r.json()["data"]["campos"]}
    assert origens == {"nome_oficial": "extraido", "cpf": "corrigido", "nome_mae": "manual"}
    assert mundo.repo.listar_extracoes(ORG, pid, doc)[0]["campos"]["cpf"]["valor"] == CPF_LIDO          # the reading is untouched
    [fato] = eventos(mundo, pid, "dados_da_parte_confirmados")
    assert fato.data["campos_corrigidos"] == ["cpf"] and fato.data["campos_confirmados"] == ["nome_oficial"]
    assert fato.data["campos_manuais"] == ["nome_mae"] and "11144477735" not in str(fato.data) and "MARIA" not in str(fato.data)
    dados = mundo.get(f"/{pid}/partes/dados").json()["data"]
    assert {c["campo"]: c["valor"] for c in dados["comprador"]}["cpf"] == "11144477735" and dados["vendedor"] == []
    tela = mundo.get(f"/{pid}/documentos/{doc}/extracao").json()["data"]
    assert next(c for c in tela["campos"] if c["campo"] == "cpf")["valor_confirmado"] == "11144477735"
    assert mundo.post(f"/{pid}/partes/comprador/dados", {"campos": {"cpf": None}}).status_code == 200     # a later row clears it
    assert "cpf" not in {c["campo"] for c in mundo.get(f"/{pid}/partes/dados").json()["data"]["comprador"]}


def test_confirmation_validates_its_fields_and_is_staff_only(mundo):
    pid = mundo.registrar(CORRETOR_A)
    r = mundo.post(f"/{pid}/partes/comprador/dados", {"campos": {"senha": "x"}})
    assert r.status_code == 422 and r.json()["code"] == "campo_invalido"
    assert mundo.post(f"/{pid}/partes/terceiro/dados", {"campos": {"cpf": "1"}}).status_code == 404
    assert mundo.post(f"/{pid}/partes/comprador/dados", {"campos": {}}).status_code == 422
    for r in (mundo.post(f"/{pid}/partes/comprador/dados", {"campos": {"cpf": CPF_LIDO}}, CORRETOR_A), mundo.get(f"/{pid}/partes/dados", CORRETOR_A),
              mundo.get(f"/{pid}/minuta/prontidao", CORRETOR_A), mundo.post(f"/{pid}/minuta/gerar", {"expected_version": 1}, CORRETOR_A)):
        assert r.status_code == 403 and r.json()["code"] == "papel_insuficiente"


def test_new_routes_refuse_a_missing_platform_token_with_401(mundo):
    pid = mundo.registrar()
    doc = "00000000-0000-4000-8000-00000000d0c1"
    for metodo, caminho in (("GET", f"/{pid}/documentos/{doc}/extracao"), ("POST", f"/{pid}/documentos/{doc}/extracao"),
                            ("GET", f"/{pid}/partes/dados"), ("POST", f"/{pid}/partes/comprador/dados"),
                            ("GET", f"/{pid}/minuta/prontidao"), ("POST", f"/{pid}/minuta/gerar")):
        assert mundo.chamar(metodo, caminho, token=None, corpo={}).status_code == 401


# --------------------------------------------------------------------------- the processo as DadosContrato


def test_the_accepted_composition_becomes_the_generators_parcelas_and_the_confirmed_data_its_parties(mundo):
    pid = mundo.processo_em_andamento()
    p = mundo.servico.carregar(ORG, pid)
    conf = dados_confirmados([{"parte": "comprador", "confirmado_em": "t", "campos": {"nome_oficial": {"valor": "Maria", "origem": "extraido"},
                                                                                     "cpf": {"valor": CPF_LIDO, "origem": "extraido"}}}])
    d = minuta_gerada.montar_dados(p, conf, None)
    assert [(x.tipo, str(x.valor)) for x in d.parcelas] == [("sinal", "50000"), ("intermediaria", "150000"), ("financiamento", "800000")]
    assert str(d.parcelas[2].valor_fgts) == "50000" and d.parcelas[0].evento == "Em até 48 horas" and d.parcelas[1].evento == "Na assinatura do contrato particular"
    assert str(d.valor_negociado) == "1000000" and d.financiamento.existe and d.financiamento.fgts and d.origem == "gerado"
    [c] = d.compradores
    assert (c.nome, c.cpf, c.lado, c.papel) == ("Maria", CPF_LIDO, "comprador", "comprador") and d.vendedores == []
    assert {"nacionalidade", "profissao", "estado_civil", "endereco"} <= set(c.faltando_qualificacao)


# --------------------------------------------------------------------------- Gerar minuta


def test_gerar_minuta_with_missing_data_answers_the_named_pt_br_list_and_creates_nothing(mundo):
    pid = mundo.processo_em_andamento(contrato_aberto=True)
    mundo.documentar(pid)                                                        # only the DATA is missing here
    pronto = mundo.get(f"/{pid}/minuta/prontidao").json()["data"]
    assert pronto["pronto"] is False
    campos = {f["campo"] for f in pronto["faltando"]}
    assert {"partes.vendedores", "partes.compradores"} <= campos and all(f["rotulo"] for f in pronto["faltando"])
    v = mundo.servico.carregar(ORG, pid).versao
    r = mundo.post(f"/{pid}/minuta/gerar", {"expected_version": v})
    assert r.status_code == 422 and r.json()["code"] == "dados_faltando"
    assert {f["campo"] for f in r.json()["faltando"]} == campos
    p = mundo.servico.carregar(ORG, pid)
    assert p.minuta_versoes == [] and p.versao == v and not mundo.repo.minutas


def test_gerar_minuta_when_ready_stores_the_next_version_origem_gerada_editable_and_approvable(mundo):
    pid = mundo.processo_em_andamento(contrato_aberto=True)
    mundo.gerador = GeradorMinuta(mundo.servico, carregar_imovel=lambda *a: None, adapter=get_docx_render_adapter(real=True),
                                  politica=fx.politica_variante(1), hoje=lambda: fx.REFERENCIA, montar=lambda p, conf, imovel: fx.variante(1))
    mundo.documentar(pid)                                                        # the generation also needs the documents (2026-12-14)
    v = mundo.servico.carregar(ORG, pid).versao
    r = mundo.post(f"/{pid}/minuta/gerar", {"expected_version": v})
    assert r.status_code == 201, r.text
    assert r.json()["data"]["versao_n"] == 1 and r.json()["data"]["origem"] == "gerada"
    [fato] = eventos(mundo, pid, "contrato_versao_gerada")
    assert fato.data["origem"] == "gerada" and fato.data["versao_n"] == 1
    texto = mundo.get(f"/{pid}/minuta/versoes/1").json()["data"]
    assert len(texto["clausulas"]) > 10
    assert mundo.get(f"/{pid}/minuta/versoes").json()["data"][0]["origem"] == "gerada"
    ok = mundo.post(
        f"/{pid}/minuta/comandos/minuta_redigida", {"clausulas": [{"numero": "1", "texto": "Texto ajustado pela equipe."}],
                                                    "expected_version": mundo.servico.carregar(ORG, pid).versao})
    assert ok.status_code == 200 and ok.json()["data"]["versao_n"] == 2                      # the generated text stays editable


def test_gerar_minuta_needs_an_editable_contract_and_the_current_version(mundo):
    pid = mundo.processo_em_andamento()
    v = mundo.servico.carregar(ORG, pid).versao
    assert mundo.post(f"/{pid}/minuta/gerar", {}).json()["code"] == "expected_version_obrigatorio"
    assert mundo.post(f"/{pid}/minuta/gerar", {"expected_version": v - 1}).json()["code"] == "versao_desatualizada"
    r = mundo.post(f"/{pid}/minuta/gerar", {"expected_version": v})
    assert r.status_code == 409 and r.json()["code"] in ("minuta_travada", "transicao_invalida")
