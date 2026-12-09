"""Dragging a sale's card on the board (`etapa_movida_manualmente`): it moves ONLY the card.

AC1 forward move, no reason, recorded as one immutable event · AC2 going back needs a reason · AC3 a corretor is refused with a strict 403 ·
AC4 a drop on a stage that has its own command (closed, cancelled) or does not exist for the sale is refused · AC5 no track, no task and no
notice changes (the real stage stays, the missing-documents notice keeps showing) · AC6 the shown stage holds until the real stage changes
or the card is moved again, then the real one comes back · AC7 list, ficha, status and metrics agree on the shown stage.
"""
from __future__ import annotations

import pytest

from app.modules.processos import domain

from .conftest import CORRETOR_A, GILSON, MARINA, ORG, Mundo

EVENTO = "etapa_movida_manualmente"


def andamento(m: Mundo, modalidade: str = "financiado") -> str:
    return m.processo_em_andamento(modalidade)


def mover(m: Mundo, pid: str, etapa: str, user: str = GILSON, **corpo):
    return m.comando(pid, EVENTO, {"etapa": etapa, **corpo}, user)


def status_da_lista(m: Mundo, pid: str, user: str = GILSON) -> str:
    itens = m.get("/?filtro=todos", user).json()["data"]
    return next(x for x in itens if x["processo_id"] == pid)["status"]["codigo"]


def test_ac1_a_forward_move_needs_no_reason_and_records_one_intent_named_event(mundo):
    pid = andamento(mundo)
    antes = mundo.servico.carregar(ORG, pid)
    real = antes.trilhas
    r = mover(mundo, pid, "registro", MARINA)
    assert r.status_code == 200, r.text
    ficha = r.json()["data"]["ficha"]
    assert ficha["status"]["codigo"] == "registro"
    p = mundo.servico.carregar(ORG, pid)
    movidos = [e for e in p.eventos if e.tipo == EVENTO]
    assert len(movidos) == 1 and p.versao == antes.versao + 1
    d = movidos[0].data
    assert d["de_etapa"] == "sinal" and d["para_etapa"] == "registro" and d["por"] == MARINA and "motivo_texto_id" not in d
    assert movidos[0].ator_id == MARINA
    assert {k: (t.estado, t.campos) for k, t in p.trilhas.items()} == {k: (t.estado, t.campos) for k, t in real.items()}   # no track lies


def test_ac2_going_back_requires_a_reason_and_keeps_it(mundo):
    pid = andamento(mundo)
    assert mover(mundo, pid, "registro").status_code == 200
    for corpo in ({}, {"motivo": "   "}):
        r = mover(mundo, pid, "documentos", **corpo)
        assert r.status_code == 422 and r.json()["code"] == "motivo_obrigatorio", r.text
    assert status_da_lista(mundo, pid) == "registro"
    r = mover(mundo, pid, "contrato", motivo="O comprador pediu para rever o contrato")
    assert r.status_code == 200, r.text
    ficha = r.json()["data"]["ficha"]
    assert ficha["status"]["codigo"] == "contrato"
    assert ficha["etapa_manual"]["motivo"] == "O comprador pediu para rever o contrato"
    assert ficha["etapa_manual"]["por"]["nome"] == "Gilson" and ficha["etapa_manual"]["de"]["codigo"] == "registro"
    h = mundo.get(f"/{pid}/historico").json()["data"]
    assert h[0]["evento"] == EVENTO and h[0]["motivo"] == "O comprador pediu para rever o contrato"


def test_ac3_a_corretor_is_refused_with_a_strict_403_even_on_his_own_case(mundo):
    pid = mundo.processo_em_andamento("financiado")
    assert mundo.servico.carregar(ORG, pid).eh_participante(CORRETOR_A)
    r = mover(mundo, pid, "registro", CORRETOR_A)
    assert r.status_code == 403 and r.json()["code"] == "papel_insuficiente", r.text
    assert not [e for e in mundo.servico.carregar(ORG, pid).eventos if e.tipo == EVENTO]
    assert mover(mundo, pid, "registro", CORRETOR_A, motivo="x").status_code == 403


@pytest.mark.parametrize("destino,comando", [("concluida", "processo_encerrado"), ("cancelada", "processo_cancelado"), ("recusada", "processo_cancelado"),
                                             ("desistida", "processo_cancelado"), ("preterida", "processo_cancelado")])
def test_ac4_a_drop_on_a_stage_with_its_own_command_is_refused_and_names_that_command(mundo, destino, comando):
    pid = andamento(mundo)
    v = mundo.servico.carregar(ORG, pid).versao
    r = mover(mundo, pid, destino)
    assert r.status_code == 422 and r.json()["code"] == "etapa_so_por_comando" and r.json()["comando"] == comando, r.text
    assert mundo.servico.carregar(ORG, pid).versao == v


def test_ac4_a_stage_the_sale_does_not_have_or_that_does_not_exist_is_refused(mundo):
    pid = andamento(mundo, "a_vista")                    # a cash sale has no financing track
    r = mover(mundo, pid, "financiamento")
    assert r.status_code == 422 and r.json().get("code") == "etapa_indisponivel", r.text
    for destino, codigo in (("em_avaliacao", "etapa_indisponivel"), ("xyz", "etapa_indisponivel"), (domain.etapa_principal(mundo.servico.carregar(ORG, pid))["trilha"], "etapa_ja_atual")):   # a proposal-phase column is not a place for a running sale
        r = mover(mundo, pid, destino)
        assert r.status_code == 422 and r.json().get("code") == codigo, (destino, r.text)


def test_ac4_a_proposal_or_an_ended_sale_cannot_be_moved(mundo):
    proposta = mundo.registrar()
    assert mover(mundo, proposta, "contrato").status_code == 409
    fim = andamento(mundo)
    mundo.ok(fim, "processo_cancelado", {"motivo": "Comprador sem credito"})
    assert mover(mundo, fim, "contrato").status_code == 409


def test_ac5_the_tasks_of_skipped_stages_and_the_missing_documents_notice_stay_as_they_were(mundo):
    pid = andamento(mundo)
    antes = mundo.get(f"/{pid}").json()["data"]
    assert mover(mundo, pid, "registro").status_code == 200
    depois = mundo.get(f"/{pid}").json()["data"]
    assert depois["status"]["codigo"] == "registro" and depois["etapa_principal"] == antes["etapa_principal"]       # the real work is where it was
    assert depois["regua"] == antes["regua"] and depois["trilhas"] == antes["trilhas"]
    assert depois["documentos_por_etapa"] == antes["documentos_por_etapa"]
    assert depois["agora"] == antes["agora"]
    assert depois["etapa_manual"]["derivada"]["trilha"] == "sinal"


def test_ac6_the_shown_stage_holds_until_the_real_one_changes_or_the_card_moves_again(mundo):
    from .jornada import Jornada

    pid = andamento(mundo)
    j = Jornada(mundo, pid)
    assert mover(mundo, pid, "registro").status_code == 200
    shown = status_da_lista(mundo, pid)
    assert shown == "registro"
    mundo.comando(pid, "proxima_acao_definida", {"trilha": "documentos", "prazo": "2099-01-01"}, GILSON)
    assert status_da_lista(mundo, pid) == shown                          # a deadline or a comment is not progress
    # real progress: the first track finishes -> the real stage changes -> the manual position is released
    for _ in range(40):
        if mundo.servico.carregar(ORG, pid).etapa_manual is None:
            break
        assert j.um_passo_feliz() is not None
    p = mundo.servico.carregar(ORG, pid)
    assert p.etapa_manual is None
    assert status_da_lista(mundo, pid) == domain.etapa_principal(p)["trilha"] != shown
    assert mundo.get(f"/{pid}").json()["data"]["etapa_manual"] is None


def test_ac6b_moving_again_replaces_the_hold_and_a_terminal_state_releases_it(mundo):
    pid = andamento(mundo)
    mover(mundo, pid, "financiamento")
    mover(mundo, pid, "registro")
    assert mundo.get(f"/{pid}").json()["data"]["etapa_manual"]["de"]["codigo"] == "financiamento"
    mundo.ok(pid, "processo_cancelado", {"motivo": "Comprador sem credito"})
    assert mundo.servico.carregar(ORG, pid).etapa_manual is None
    assert mundo.get(f"/{pid}").json()["data"]["status"]["codigo"] == "cancelada"


def test_ac7_list_ficha_status_and_metrics_agree_on_the_shown_stage(mundo):
    pid = andamento(mundo)
    mover(mundo, pid, "registro")
    assert status_da_lista(mundo, pid) == "registro"
    lista = mundo.get("/?filtro=todos&status=registro").json()
    assert lista["total"] == 1 and {f["codigo"]: f["quantidade"] for f in lista["facetas"]["status"]}["registro"] == 1
    assert mundo.get("/?filtro=todos&etapa=registro").json()["total"] == 1
    assert mundo.get("/?filtro=todos&etapa=documentos").json()["total"] == 0
    assert mundo.get(f"/{pid}").json()["data"]["status"]["codigo"] == "registro"
    corretor = mundo.get(f"/{pid}/status", CORRETOR_A).json()["data"]
    assert "etapa_manual" not in corretor and "motivo" not in str(corretor.get("historico", ""))
    assert status_da_lista(mundo, pid, CORRETOR_A) == "registro"
    assert "etapa_movida_manualmente" not in str(mundo.get(f"/{pid}/status", CORRETOR_A).json())


def test_the_same_key_replays_and_a_stale_version_is_refused(mundo):
    pid = andamento(mundo)
    v = mundo.servico.carregar(ORG, pid).versao
    assert mundo.comando(pid, EVENTO, {"etapa": "registro"}, GILSON, versao=v - 1).status_code == 409
    assert mundo.comando(pid, EVENTO, {"etapa": "registro"}, GILSON, versao=v).status_code == 200
