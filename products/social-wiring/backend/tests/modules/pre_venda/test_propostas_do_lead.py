"""One lead, SEVERAL proposals at the same time (owner decision 2026-12-11): every proposal comes from a lead and from a visit that happened, and the same
client may have more than one deal going in parallel, each one tied to its property. The lead keeps one `proposta_vinculada` event per process (append-only);
the visit records WHICH property it was about, so "Fazer proposta" is offered per visited property."""
from __future__ import annotations

import uuid

from .conftest import BR_A, GERENTE, ORG
from .test_maquina import recusa

P1, P2 = str(uuid.uuid4()), str(uuid.uuid4())


def _visita(mundo, cid: str, imovel=None, aconteceu: bool = True) -> dict:
    corpo = {"data": mundo.dia(0), **({"imovel_codigo": imovel} if imovel else {})}
    mundo.ok(cid, "marcar_visita", corpo, GERENTE)
    return mundo.ok(cid, "visita_resultado", {"aconteceu": aconteceu}, GERENTE)


def test_a_visita_guarda_o_imovel_e_so_conta_quando_aconteceu(mundo):
    mundo.fontes.adicionar_imovel(ORG, "AP002", "Casa com quintal", 70000000)
    cid = mundo.caso()
    mundo.ate_corretor(cid, BR_A)
    marcada = mundo.ok(cid, "marcar_visita", {"data": mundo.dia(0), "imovel_codigo": "ap002"}, GERENTE)
    assert marcada["visita_imovel"]["codigo"] == "AP002" and marcada["visitados"] == []       # booked, not happened yet: no proposal button for it
    feita = mundo.ok(cid, "visita_resultado", {"aconteceu": True}, GERENTE)
    assert [i["codigo"] for i in feita["visitados"]] == ["AP002"] and feita["visitados"][0]["titulo"] == "AP002 - Casa com quintal" and feita["visita_imovel"] is None


def test_visita_que_nao_aconteceu_nao_vira_imovel_visitado(mundo):
    cid = mundo.caso()
    mundo.ate_corretor(cid, BR_A)
    c = _visita(mundo, cid, "AP001", aconteceu=False)
    assert c["visitados"] == [] and c["visita_imovel"] is None


def test_visita_sem_imovel_continua_valendo_e_o_imovel_e_perguntado_na_proposta(mundo):
    cid = mundo.caso()
    mundo.ate_corretor(cid, BR_A)
    c = _visita(mundo, cid)
    assert c["situacao"] == "visitou" and c["visitados"] == [] and c["visitas"] == 1


def test_imovel_da_visita_desconhecido_e_recusado(mundo):
    cid = mundo.caso()
    mundo.ate_corretor(cid, BR_A)
    recusa(mundo, cid, "marcar_visita", {"data": mundo.dia(0), "imovel_codigo": "NAOEXISTE"}, GERENTE, 422, "imovel_invalido")


def test_dois_imoveis_visitados_sem_repetir(mundo):
    mundo.fontes.adicionar_imovel(ORG, "AP002", "Casa com quintal", 70000000)
    cid = mundo.caso()
    mundo.ate_corretor(cid, BR_A)
    _visita(mundo, cid, "AP001")
    mundo.ok(cid, "marcar_visita", {"data": mundo.dia(0), "imovel_codigo": "AP002"}, GERENTE)
    mundo.ok(cid, "visita_resultado", {"aconteceu": True}, GERENTE)
    mundo.ok(cid, "marcar_visita", {"data": mundo.dia(0), "imovel_codigo": "AP001"}, GERENTE)
    c = mundo.ok(cid, "visita_resultado", {"aconteceu": True}, GERENTE)
    assert [i["codigo"] for i in c["visitados"]] == ["AP001", "AP002"] and c["visitas"] == 3


def test_o_mesmo_cliente_tem_duas_propostas_ao_mesmo_tempo(mundo):
    cid = mundo.caso()
    mundo.ate_corretor(cid, BR_A)
    _visita(mundo, cid, "AP001")
    primeira = mundo.ok(cid, "registrar_proposta", {"processo_id": P1, "forma_pagamento": "a_vista"}, GERENTE)
    assert primeira["situacao"] == "proposta" and primeira["processos"] == [P1]
    # "Fazer outra proposta" stays offered while the lead is a proposal: the second deal does not wait for the first
    assert "registrar_proposta" in [a["comando"] for a in mundo.ler(cid, GERENTE)["acoes"]]
    segunda = mundo.ok(cid, "registrar_proposta", {"processo_id": P2, "forma_pagamento": "a_vista"}, GERENTE)
    assert segunda["situacao"] == "proposta" and segunda["processos"] == [P1, P2]
    # the events are the history: one `proposta_vinculada` per process, in order, never rewritten
    ligadas = [e for e in segunda["historico"] if e["texto"].startswith("Proposta feita")]
    assert len(ligadas) == 2


def test_o_mesmo_processo_nao_e_ligado_duas_vezes(mundo):
    cid = mundo.caso()
    mundo.ate_corretor(cid, BR_A)
    _visita(mundo, cid, "AP001")
    mundo.ok(cid, "registrar_proposta", {"processo_id": P1, "forma_pagamento": "a_vista"}, GERENTE)
    recusa(mundo, cid, "registrar_proposta", {"processo_id": P1, "forma_pagamento": "a_vista"}, GERENTE, 409, "transicao_invalida")
    assert mundo.ler(cid, GERENTE)["processos"] == [P1]
