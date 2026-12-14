"""Every proposal comes from a lead (owner 2026-12-11/12): the create command REQUIRES the lead's case and the link is written in the processo's
FIRST event (one append = one transaction); a request without it is a coded 422 and creates nothing. The lead's own rule (open case, approved
credit for a financed sale) is asked BEFORE the processo exists, and the lead's timeline mirrors the link idempotently."""
from __future__ import annotations

import uuid

from noctusai_lib.domain.event_store import NewEvent

from app.modules.processos.vinculo_lead import VinculoDoLead

from .conftest import CASO, CORRETOR_A, ORG, composicao_a_vista, proposta

STREAM = "processo_venda"


def _processos(mundo) -> list:
    return [e for e in mundo.es.read_all(limit=5000).events if e.stream_type == STREAM]


def test_sem_lead_e_422_lead_obrigatorio_e_nada_e_criado(mundo):
    corpo = proposta()
    corpo.pop("caso_id")
    r = mundo.post("", corpo, CORRETOR_A)
    assert r.status_code == 422
    assert r.json()["code"] == "lead_obrigatorio"
    assert _processos(mundo) == []


def test_lead_nulo_tambem_e_422_lead_obrigatorio(mundo):
    r = mundo.post("", proposta(caso_id=None), CORRETOR_A)
    assert r.status_code == 422
    assert r.json()["code"] == "lead_obrigatorio"


def test_lead_que_nao_existe_e_422_e_nada_e_criado(mundo):
    r = mundo.post("", proposta(caso_id=str(uuid.uuid4())), CORRETOR_A)
    assert r.status_code == 422
    assert r.json()["code"] == "lead_invalido"
    assert _processos(mundo) == []


def test_lead_de_outra_org_nao_serve(mundo):
    from .conftest import OUTRA_ORG

    cid = mundo.caso(org=OUTRA_ORG)
    r = mundo.post("", proposta(caso_id=cid), CORRETOR_A)
    assert r.status_code == 422
    assert r.json()["code"] == "lead_invalido"


def test_lead_encerrado_recusa_antes_de_criar(mundo):
    cid = mundo.caso()
    mundo.es.append(ORG, "pre_venda_caso", cid, [NewEvent("caso_encerrado", {"motivo_chave": "desistiu", "config_versao": 1})])
    r = mundo.post("", proposta(caso_id=cid), CORRETOR_A)
    assert r.status_code == 409
    assert r.json()["code"] == "transicao_invalida"
    assert _processos(mundo) == []


def test_financiado_sem_credito_aprovado_recusa_antes_de_criar(mundo):
    cid = mundo.caso(credito=False)
    r = mundo.post("", proposta(caso_id=cid), CORRETOR_A)
    assert r.status_code == 409
    assert r.json()["code"] == "credito_nao_aprovado"
    assert _processos(mundo) == []


def test_a_vista_sem_credito_vale(mundo):
    cid = mundo.caso(credito=False)
    r = mundo.post("", proposta(caso_id=cid, forma="a_vista", composicao=composicao_a_vista()), CORRETOR_A)
    assert r.status_code == 201, r.text
    assert mundo.processos_do_caso(cid) == [r.json()["data"]["processo_id"]]


def test_o_vinculo_esta_no_primeiro_evento_e_o_lead_espelha(mundo):
    pid = mundo.registrar()
    primeiro = mundo.es.load(ORG, STREAM, pid).events[0]
    assert primeiro.event_type == "proposta_registrada" and primeiro.data["caso_id"] == CASO
    assert mundo.servico.carregar(ORG, pid).caso_id == CASO
    caso = mundo.lead.carregar(ORG, CASO)
    assert caso.processos == [pid] and caso.situacao == "proposta"
    ligado = [e for e in mundo.es.load(ORG, "pre_venda_caso", CASO).events if e.event_type == "proposta_vinculada"]
    assert len(ligado) == 1 and ligado[0].metadata["causation_id"] == primeiro.event_id
    assert ligado[0].data["forma_pagamento"] == "financiado"


def test_o_mesmo_lead_tem_varias_propostas(mundo):
    p1 = mundo.registrar()
    p2 = mundo.registrar(imovel_codigo="AP002")
    assert mundo.processos_do_caso() == [p1, p2]


def test_repetir_o_mesmo_pedido_nao_liga_duas_vezes(mundo):
    chave = str(uuid.uuid4())
    corpo = proposta()
    a = mundo.post("", corpo, CORRETOR_A, chave=chave)
    b = mundo.post("", corpo, CORRETOR_A, chave=chave)
    assert a.status_code == b.status_code == 201
    assert a.json()["data"]["processo_id"] == b.json()["data"]["processo_id"]
    assert mundo.processos_do_caso() == [a.json()["data"]["processo_id"]]


class _LeadFalhaUmaVez:
    """The event store as the lead link sees it: the FIRST lead-side append is refused (a transient failure), everything else is the real Fake."""

    def __init__(self, es) -> None:
        self.es, self.falhou = es, False

    def load(self, *a, **k):
        return self.es.load(*a, **k)

    def append(self, org, stream_type, stream_id, eventos, **k):
        if stream_type == "pre_venda_caso" and not self.falhou:
            self.falhou = True
            from noctusai_lib.domain.event_store.types import AppendOutcome

            return AppendOutcome(status="refused", code="projection_failed")
        return self.es.append(org, stream_type, stream_id, eventos, **k)


def test_espelho_que_falha_e_503_e_o_mesmo_pedido_completa_sem_duplicar(mundo):
    mundo.servico.lead = VinculoDoLead(_LeadFalhaUmaVez(mundo.es), lambda org: 1)
    chave = str(uuid.uuid4())
    corpo = proposta()
    a = mundo.post("", corpo, CORRETOR_A, chave=chave)
    assert a.status_code == 503 and a.json()["code"] == "servico_indisponivel"
    assert mundo.processos_do_caso() == []                       # the processo exists and names its lead; the lead's mirror is still owed
    b = mundo.post("", corpo, CORRETOR_A, chave=chave)
    assert b.status_code == 201, b.text
    pid = b.json()["data"]["processo_id"]
    assert mundo.processos_do_caso() == [pid]
    assert [e.event_type for e in mundo.es.load(ORG, STREAM, pid).events].count("proposta_registrada") == 1
