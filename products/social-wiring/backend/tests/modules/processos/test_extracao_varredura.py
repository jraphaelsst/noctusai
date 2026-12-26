"""The sale's documents are read at upload, and what the upload could not read is read again by itself (owner 2026-12-26: "gerar os contratos a
partir da extração e armazenagem de dados dos documentos no ato do upload"): the recovery sweep over the open sales' documents (the seed
organ's `varrer`, target `processo_documentos`), the person's card asked to read a file filed in its box, and the contract's readiness read by
the platform with nothing written. All data is synthetic."""
from __future__ import annotations

import asyncio
from datetime import timedelta

from noctusai_lib.integrations.documents import FakeIdentityExtractor, IdentityFields

from app.modules.processos import minuta_gerada
from app.modules.processos.extracao import ExtracaoServico, varrer_documentos

from .conftest import ORG
from .test_extracao_e_minuta_gerada import anexar, eventos


def servico(mundo) -> ExtracaoServico:
    return ExtracaoServico(mundo.servico, mundo.storage, mundo._extrator_para, orcamento=mundo.orcamento, eventos=mundo.eventos_extracao)


def varrer(mundo, *, horas: float = 1) -> dict:
    return asyncio.run(varrer_documentos(servico(mundo), agora=mundo.servico.clock() + timedelta(hours=horas)))


def situacoes(mundo, pid, doc):
    return [x["situacao"] for x in mundo.repo.listar_extracoes(ORG, pid, doc)]


def test_a_failed_reading_is_read_again_by_the_sweep_and_a_read_document_is_left_alone(mundo):
    pid = mundo.processo_em_andamento()
    bom = FakeIdentityExtractor()
    mundo.extrator = FakeIdentityExtractor(IdentityFields(kind="image", error="vision_failed", error_message="x"))
    doc, _ = anexar(mundo, pid)
    assert situacoes(mundo, pid, doc) == ["falhou"]
    assert varrer(mundo, horas=0)["encontrados"] == 0                       # a fresh failure is not raced
    mundo.extrator = bom
    t = varrer(mundo)
    assert t["retomados"] == 1 and situacoes(mundo, pid, doc) == ["falhou", "concluida"]
    pedido = eventos(mundo, pid, "documento_extracao_solicitada")[-1]
    assert pedido.ator_kind == "system"
    assert varrer(mundo)["encontrados"] == 0                                # read: nothing to do


def test_a_document_is_started_at_most_three_times(mundo):
    pid = mundo.processo_em_andamento()
    mundo.extrator = FakeIdentityExtractor(IdentityFields(kind="image", error="vision_failed", error_message="x"))
    doc, _ = anexar(mundo, pid)
    varrer(mundo), varrer(mundo, horas=2)
    assert len(eventos(mundo, pid, "documento_extracao_solicitada")) == 3 and situacoes(mundo, pid, doc) == ["falhou"] * 3
    assert varrer(mundo, horas=3)["encontrados"] == 0                       # 3 attempts: the last failure stays on screen, the team asks again


def test_a_deferred_reading_waits_while_the_spend_cannot_be_read_then_is_read(mundo):
    from .test_extracao_e_minuta_gerada import _LeitorQueRespeitaOOrcamento

    pid = mundo.processo_em_andamento()
    mundo.gasto.fail_with = RuntimeError("ledger down")
    mundo.extrator = _LeitorQueRespeitaOOrcamento()
    doc, _ = anexar(mundo, pid)
    assert situacoes(mundo, pid, doc) == ["adiada"]
    assert varrer(mundo)["adiados_orcamento"] == 1 and situacoes(mundo, pid, doc) == ["adiada"]
    mundo.gasto.fail_with = None
    assert varrer(mundo)["retomados"] == 1 and situacoes(mundo, pid, doc)[-1] == "concluida"


def test_an_archived_sale_is_not_swept(mundo):
    pid = mundo.processo_em_andamento()
    mundo.extrator = FakeIdentityExtractor(IdentityFields(kind="image", error="vision_failed", error_message="x"))
    anexar(mundo, pid)
    mundo.ok(pid, "processo_arquivado", {"motivo": "teste"})
    assert varrer(mundo)["encontrados"] == 0


def test_a_file_filed_in_a_persons_box_asks_that_persons_card_to_read_it(mundo):
    from app.modules.processos.leads_das_partes import PessoaSW

    pedidos: list[tuple] = []
    mundo.servico.ler_no_card = lambda *a: pedidos.append(a)
    pid = mundo.processo_em_andamento()
    cid = "00000000-0000-4000-8000-0000000000aa"
    mundo.leads_sw.adicionar(ORG, PessoaSW(cliente_id=cid, nome="Exemplo"))
    mundo.ok(pid, "parte_vinculada_ao_lead", {"lado": "comprador", "cliente_id": cid})
    anexar(mundo, pid, categoria="cpf_comprador")
    [(org, cliente, caixa_id, tipo)] = pedidos
    assert (org, cliente, tipo) == (ORG, cid, "cpf") and caixa_id == mundo.caixas.guardados[-1]["id"]
    mundo.servico.ler_no_card = lambda *a: (_ for _ in ()).throw(RuntimeError("card fora"))
    assert anexar(mundo, pid, categoria="identidade_comprador")[1].status_code == 200          # a card that cannot read never fails the upload


def test_the_contract_readiness_is_read_by_the_platform_and_writes_nothing(mundo):
    pid = mundo.processo_em_andamento(contrato_aberto=True)
    mundo.documentar(pid)
    v = mundo.servico.carregar(ORG, pid).versao
    lido = minuta_gerada.prontidao_da_minuta(ORG, pid, gerador=mundo.gerador)
    assert lido["pronto"] is False and {"partes.vendedores", "partes.compradores"} <= {f["campo"] for f in lido["faltando"]}
    assert lido == {**mundo.get(f"/{pid}/minuta/prontidao").json()["data"], "atendimento_vinculado": False}
    assert mundo.servico.carregar(ORG, pid).versao == v and not mundo.repo.minutas
    novo = mundo.registrar()
    assert minuta_gerada.prontidao_da_minuta(ORG, novo, gerador=mundo.gerador) == {"pronto": False, "motivo": "proposta_nao_aceita",
                                                                                 "atendimento_vinculado": False}
