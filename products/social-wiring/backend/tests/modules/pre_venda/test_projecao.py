"""The sync projection (Python twin of the SQL handler) always agrees with the fold of the stream; registration touches only its own names."""
from __future__ import annotations

import uuid

from noctusai_lib.domain.event_store import FakeEventStore

from app.modules.pre_venda import catalogo as cat
from app.modules.pre_venda.projecoes import registrar_projecoes_fake

from .conftest import BR_A, BR_B, COORD, GERENTE, ORG


PROC = str(uuid.uuid4())


def confere(mundo, cid):
    caso = mundo.servico.carregar(ORG, cid)
    row = mundo.es.tables[cat.TABELA_CASOS][cid]
    esperado = {"situacao": caso.situacao, "corretor_id": caso.corretor_id, "terminal": caso.terminal, "encerramento": caso.encerramento, "reentradas": caso.reentradas,
                "visitas": caso.visitas, "volta_em": caso.volta_em, "sem_resposta_n": caso.sem_resposta_n, "respondeu_n": caso.respondeu_n, "versao": caso.versao,
                "cliente_id": caso.cliente_id}
    assert {k: (str(row[k]) if k == "volta_em" and row[k] is not None else row[k]) for k in esperado} == {k: (str(v) if k == "volta_em" and v is not None else v) for k, v in esperado.items()}


def test_projecao_igual_ao_fold_em_toda_a_jornada(mundo):
    cid = mundo.caso()
    confere(mundo, cid)
    passos = [("designar", {"corretor_id": BR_A}, COORD), ("marcar_visita", {"data": mundo.dia(2)}, GERENTE), ("visita_resultado", {"aconteceu": True}, GERENTE),
              ("continuar_conversa", {"proximo_passo": "x", "volta_em": mundo.dia(3)}, GERENTE), ("marcar_sem_resposta", {}, GERENTE),
              ("cliente_respondeu", {}, GERENTE), ("tentar_depois", {"volta_em": mundo.dia(6)}, GERENTE), ("designar", {"corretor_id": BR_B}, COORD),
              ("encerrar", {"motivo": "x"}, GERENTE), ("reabrir", {}, GERENTE), ("registrar_proposta", {"processo_id": PROC, "forma_pagamento": "a_vista"}, GERENTE)]
    for cmd, corpo, quem in passos:
        mundo.ok(cid, cmd, corpo, quem)
        confere(mundo, cid)


def test_mapa_lead_caso(mundo):
    cid = mundo.caso()
    lead = mundo.fontes.leads[0]
    assert mundo.repo.caso_do_lead(ORG, lead["id"]) == cid
    assert mundo.repo.caso_do_lead(ORG, str(uuid.uuid4())) is None


def test_registro_so_toca_nomes_proprios():
    store = FakeEventStore()
    registrar_projecoes_fake(store)
    assert set(store.projections) == {cat.PROJECAO_CASOS, cat.PROJECAO_LEADS}
    assert all(p["stream_types"] == (cat.STREAM,) or tuple(p["stream_types"]) == (cat.STREAM,) for p in store.projections.values())
    assert "record_access" not in store.projections
