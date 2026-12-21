"""The notary's term to return the signed deed (Marina 2026-12-21: Carapicuíba takes 30 days or more): typed on the signing step, in days,
never a default; it becomes the deadline of the escritura track."""
from __future__ import annotations

from datetime import date, timedelta

import pytest

from .conftest import GILSON, ORG


def _ate_a_assinatura(m) -> str:
    pid = m.processo_em_andamento("a_vista")
    m.ok(pid, "subetapa_corrigida", {"trilha": "escritura", "subetapa": "data_agendada", "motivo": "teste"})
    return pid


def _escritura(m, pid):
    return next(t for t in m.get(f"/{pid}", GILSON).json()["data"]["trilhas"] if t["chave"] == "escritura")


def test_o_passo_pede_o_prazo_em_dias_sem_obrigar_nem_sugerir(mundo):
    pid = _ate_a_assinatura(mundo)
    passo = next(i for i in mundo.get(f"/{pid}", GILSON).json()["data"]["passos_possiveis"] if i["comando"] == "escritura_assinada")
    (campo,) = passo["pede"]
    assert (campo["chave"], campo["tipo"], campo["obrigatorio"]) == ("escritura_prazo_devolucao_dias", "inteiro", False) and "padrao" not in campo


def test_o_prazo_digitado_vira_a_data_da_etapa(mundo):
    pid = _ate_a_assinatura(mundo)
    mundo.ok(pid, "escritura_assinada", {"data": {"escritura_prazo_devolucao_dias": 45}})
    tr = mundo.servico.carregar(ORG, pid).trilhas["escritura"]
    assert tr.estado == "escritura_assinada" and tr.campos["escritura_prazo_devolucao_dias"] == 45
    assert date.fromisoformat(tr.proxima_acao["prazo"]) == mundo.servico.hoje() + timedelta(days=45)


def test_sem_prazo_a_escritura_e_assinada_do_mesmo_jeito(mundo):
    pid = _ate_a_assinatura(mundo)
    mundo.ok(pid, "escritura_assinada")
    assert mundo.servico.carregar(ORG, pid).trilhas["escritura"].estado == "escritura_assinada"


@pytest.mark.parametrize("dias", [0, -3, 366, "30"])
def test_prazo_invalido_e_recusado(mundo, dias):
    pid = _ate_a_assinatura(mundo)
    r = mundo.comando(pid, "escritura_assinada", {"data": {"escritura_prazo_devolucao_dias": dias}})
    assert r.status_code == 422
