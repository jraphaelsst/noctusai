"""The sync projection (Python twin of the SQL handler) always agrees with the fold of the stream; registration touches only its own names."""
from __future__ import annotations

import uuid

from noctusai_lib.domain.event_store import FakeEventStore

from app.modules.pre_venda import catalogo as cat
from app.modules.pre_venda.projecoes import registrar_projecoes_fake

from .conftest import CORRETOR_A, COORD, ORG, PC


PROC = str(uuid.uuid4())


def confere(mundo, cid):
    caso = mundo.servico.carregar(ORG, cid)
    row = mundo.es.tables[cat.TABELA_CASOS][cid]
    esperado = {"etapa": caso.etapa, "com_quem": caso.com_quem, "corretor_user_id": caso.corretor_user_id, "tipo_contato": caso.tipo_contato,
                "temperatura": caso.temperatura, "terminal": caso.terminal, "encerramento": caso.encerramento, "reentradas": caso.reentradas,
                "cobranca_desde": caso.cobranca_desde, "versao": caso.versao, "cliente_id": caso.cliente_id, "descarte_pendente": caso.descarte is not None}
    assert {k: row[k] for k in esperado} == esperado


def test_projecao_igual_ao_fold_em_toda_a_jornada(mundo):
    cid = mundo.caso()
    confere(mundo, cid)
    passos = [("registrar_contato", {"canal": "whatsapp", "resultado": "respondeu"}, PC), ("classificar_contato", {"tipo_contato": "comprador"}, PC),
              ("encaminhar", {"proximo_passo": "x", "temperatura": "morno"}, PC), ("registrar_cobranca", {}, COORD),
              ("designar", {"user_id": CORRETOR_A}, COORD), ("aceitar", {}, CORRETOR_A), ("agendar_visita", {"data": "2026-12-20"}, CORRETOR_A),
              ("registrar_proposta", {"processo_id": PROC}, CORRETOR_A), ("proposta_desfeita", {"processo_id": PROC}, COORD),
              ("sugerir_descarte", {"motivo": "x"}, COORD),
              ("recusar_descarte", {}, COORD), ("devolver", {"motivo": "x"}, CORRETOR_A)]
    for cmd, corpo, quem in passos:
        mundo.ok(cid, cmd, corpo, quem)
        confere(mundo, cid)
    mundo.ok(cid, "sugerir_descarte", {"motivo": "x"}, COORD)
    mundo.ok(cid, "confirmar_descarte", {}, COORD)
    confere(mundo, cid)
    mundo.ok(cid, "reabrir", {"motivo": "x"}, COORD)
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
