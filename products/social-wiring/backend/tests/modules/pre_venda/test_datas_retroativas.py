"""Back-filling a late case: a visit marked on a PAST day (and hour), a visit that happened in the past, a lead that arrived in the past.

Event-oriented: the real moment is the event's `occurred_at` (and the domain's "when" field: `entrou_em`, `leads.data_entrada`); `recorded_at`
stays the server's now. Every read that means "when it happened" (situation since, list order, history, the lead's arrival day) reads the real
moment; the follow-up dates are counted from the day it was RECORDED, so a back-filled case is not born overdue. Clock: 2026-12-07 12:00 UTC
(09:00 in America/Sao_Paulo)."""
from __future__ import annotations

from datetime import datetime, timezone

from app.modules.pre_venda import catalogo as cat

from .conftest import AGORA, BR_A, COORD, DONO, GERENTE, ORG

AGORA_ISO = AGORA.isoformat()


def eventos(mundo, cid):
    return mundo.es.load(ORG, cat.STREAM, cid).events


def instante(v: str) -> datetime:
    return datetime.fromisoformat(v.replace("Z", "+00:00"))


def com_corretor(mundo) -> str:
    cid = mundo.caso()
    mundo.ate_corretor(cid, BR_A)
    return cid


# ----------------------------------------------------------------------------- "Visita marcada" accepts a past day (and an hour)

def test_visita_marcada_aceita_dia_passado_com_hora(mundo):
    cid = com_corretor(mundo)
    c = mundo.ok(cid, "marcar_visita", {"data": "2026-12-02", "hora": "15:00"}, GERENTE)
    assert c["situacao"] == "visita_marcada" and c["visita_em"] == "2026-12-02" and c["visita_hora"] == "15:00"
    # the next question ("A visita aconteceu?") is due on the day it was recorded, never born overdue
    assert c["volta_em"] == mundo.dia(0) and c["atrasado_dias"] == 0
    assert c["historico"][0]["texto"] == "Visita marcada para 02/12 às 15:00"


def test_visita_marcada_futura_continua_como_hoje(mundo):
    cid = com_corretor(mundo)
    c = mundo.ok(cid, "marcar_visita", {"data": mundo.dia(3)}, GERENTE)
    assert c["visita_em"] == mundo.dia(3) and c["visita_hora"] is None and c["volta_em"] == mundo.dia(4)


def test_visita_marcada_de_mais_de_um_ano_e_recusada(mundo):
    cid = com_corretor(mundo)
    r = mundo.comando(cid, "marcar_visita", {"data": mundo.dia(-366)}, GERENTE)
    assert r.status_code == 422 and r.json()["campos"][0]["chave"] == "data"


# ----------------------------------------------------------------------------- "A visita aconteceu" at the real moment

def test_visita_aconteceu_no_momento_marcado_quando_ja_passou(mundo):
    cid = com_corretor(mundo)
    mundo.ok(cid, "marcar_visita", {"data": "2026-12-02", "hora": "15:00"}, GERENTE)
    c = mundo.ok(cid, "visita_resultado", {"aconteceu": True}, GERENTE)
    ev = eventos(mundo, cid)[-1]
    assert ev.event_type == "visita_feita"
    assert instante(ev.occurred_at) == datetime(2026, 12, 2, 18, 0, tzinfo=timezone.utc)      # 15:00 in Sao Paulo
    assert instante(ev.recorded_at) == AGORA                                                  # recorded_at untouched: the server's now
    assert c["situacao"] == "visitou" and instante(c["situacao_desde"]) == datetime(2026, 12, 2, 18, 0, tzinfo=timezone.utc)
    assert c["volta_em"] == mundo.dia(0) and c["atrasado_dias"] == 0
    topo = c["historico"][0]
    assert topo["texto"] == "A visita aconteceu" and instante(topo["quando"]) == datetime(2026, 12, 2, 18, 0, tzinfo=timezone.utc)
    assert instante(topo["registrado_em"]) == AGORA


def test_visita_aconteceu_em_momento_escolhido(mundo):
    cid = com_corretor(mundo)
    mundo.ok(cid, "marcar_visita", {"data": "2026-12-02"}, GERENTE)
    mundo.ok(cid, "visita_resultado", {"aconteceu": True, "realizada_em": "2026-12-03T10:30:00-03:00"}, GERENTE)
    ev = eventos(mundo, cid)[-1]
    assert instante(ev.occurred_at) == datetime(2026, 12, 3, 13, 30, tzinfo=timezone.utc) and instante(ev.recorded_at) == AGORA


def test_visita_passada_sem_hora_pede_o_momento(mundo):
    cid = com_corretor(mundo)
    mundo.ok(cid, "marcar_visita", {"data": "2026-12-02"}, GERENTE)
    r = mundo.comando(cid, "visita_resultado", {"aconteceu": True}, GERENTE)
    assert r.status_code == 422 and r.json()["campos"][0]["chave"] == "realizada_em"


def test_visita_de_hoje_sem_momento_e_agora(mundo):
    cid = com_corretor(mundo)
    mundo.ok(cid, "marcar_visita", {"data": mundo.dia(0)}, GERENTE)
    mundo.ok(cid, "visita_resultado", {"aconteceu": True}, GERENTE)
    ev = eventos(mundo, cid)[-1]
    assert instante(ev.occurred_at) == AGORA and instante(ev.recorded_at) == AGORA
    assert mundo.ler(cid)["historico"][0]["registrado_em"] is None                      # same moment: nothing extra to say


def test_visita_no_futuro_e_recusada(mundo):
    cid = com_corretor(mundo)
    mundo.ok(cid, "marcar_visita", {"data": mundo.dia(0)}, GERENTE)
    r = mundo.comando(cid, "visita_resultado", {"aconteceu": True, "realizada_em": "2026-12-07T15:00:00-03:00"}, GERENTE)
    assert r.status_code == 422
    campo = r.json()["campos"][0]
    assert campo["chave"] == "realizada_em" and "futuro" in campo["mensagem"]
    assert eventos(mundo, cid)[-1].event_type == "visita_marcada"                         # nothing written


def test_visita_marcada_para_mais_tarde_hoje_aconteceu_agora(mundo):
    cid = com_corretor(mundo)
    mundo.ok(cid, "marcar_visita", {"data": mundo.dia(0), "hora": "18:00"}, GERENTE)      # 18:00 today has not come yet: it happened now
    mundo.ok(cid, "visita_resultado", {"aconteceu": True}, GERENTE)
    assert instante(eventos(mundo, cid)[-1].occurred_at) == AGORA


def test_nao_aconteceu_nao_leva_momento(mundo):
    cid = com_corretor(mundo)
    mundo.ok(cid, "marcar_visita", {"data": mundo.dia(0)}, GERENTE)
    r = mundo.comando(cid, "visita_resultado", {"aconteceu": False, "realizada_em": "2026-12-03T10:30:00-03:00"}, GERENTE)
    assert r.status_code == 422 and r.json()["campos"][0]["chave"] == "realizada_em"


def test_visita_aconteceu_aceita_campo_novo_na_acao(mundo):
    cid = com_corretor(mundo)
    c = mundo.ok(cid, "marcar_visita", {"data": mundo.dia(0)}, GERENTE)
    acao = next(a for a in mundo.ler(cid, GERENTE)["acoes"] if a["comando"] == "visita_resultado")
    assert [x["chave"] for x in acao["campos"]] == ["aconteceu", "realizada_em"]
    marcar = next(a for a in c["acoes"] if a["comando"] == "marcar_visita")
    assert [x["chave"] for x in marcar["campos"]] == ["data", "hora", "imovel_codigo"]


# ----------------------------------------------------------------------------- "Chegou em" on a lead added by hand

CORPO = {"nome": "Cliente Atrasado", "telefone": "(11) 99999-0303", "origem": "zap"}


def test_lead_chegou_no_passado(mundo):
    mundo.configurar()
    r = mundo.chamar("POST", "/leads", COORD, {**CORPO, "chegou_em": "2026-11-28T14:20:00-03:00"})
    assert r.status_code == 201, r.text
    d = r.json()["data"]
    real = datetime(2026, 11, 28, 17, 20, tzinfo=timezone.utc)
    ev = eventos(mundo, d["caso_id"])[0]
    assert ev.event_type == "lead_recebido" and instante(ev.occurred_at) == real and instante(ev.data["entrou_em"]) == real
    assert instante(ev.recorded_at) == AGORA
    assert instante(d["caso"]["entrou_em"]) == real
    lead = next(x for x in mundo.fontes.leads if x["id"] == d["lead_id"])
    assert lead["data_entrada"].isoformat() == "2026-11-28"                                # every lead metric reads the real day
    assert lead["created_at"] == AGORA                                                     # the row's own recording time stays now
    # the coordination's task is today, not three weeks overdue
    assert d["caso"]["tarefa"] is not None and d["caso"]["atrasado_dias"] == 0
    # the list (newest arrival first) and the numbers read the real arrival
    lista = mundo.get("?aba=todos", DONO).json()["itens"]
    assert instante(next(i for i in lista if i["id"] == d["caso_id"])["entrou_em"]) == real


def test_lead_sem_chegou_em_e_agora(mundo):
    mundo.configurar()
    d = mundo.chamar("POST", "/leads", COORD, CORPO).json()["data"]
    ev = eventos(mundo, d["caso_id"])[0]
    assert instante(ev.occurred_at) == AGORA and instante(ev.data["entrou_em"]) == AGORA


def test_lead_no_futuro_e_recusado(mundo):
    mundo.configurar()
    r = mundo.chamar("POST", "/leads", COORD, {**CORPO, "chegou_em": "2026-12-07T12:00:00-03:00"})
    assert r.status_code == 422
    campo = r.json()["campos"][0]
    assert campo["chave"] == "chegou_em" and "futuro" in campo["mensagem"]
    assert not mundo.fontes.leads                                                          # nothing saved


def test_lead_de_mais_de_um_ano_e_recusado(mundo):
    mundo.configurar()
    r = mundo.chamar("POST", "/leads", COORD, {**CORPO, "chegou_em": "2025-11-01T10:00:00-03:00"})
    assert r.status_code == 422 and r.json()["campos"][0]["chave"] == "chegou_em"


def test_lead_relogio_um_pouco_adiantado_vale_agora(mundo):
    mundo.configurar()
    r = mundo.chamar("POST", "/leads", COORD, {**CORPO, "chegou_em": "2026-12-07T09:01:00-03:00"})   # one minute ahead of the server
    assert r.status_code == 201
    assert instante(eventos(mundo, r.json()["data"]["caso_id"])[0].occurred_at) == AGORA
