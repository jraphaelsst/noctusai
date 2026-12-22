"""The credit stage of a lead (owner decision 2026-12-08): when the client wants the property and pays with financing, the credit is approved BEFORE the
proposal -- through the agency (`aprovar_credito`) or already approved in the client's own bank app (`credito_ja_aprovado`). A proposal is never
sent without approved credit, on the server too. Every approval is an immutable event with its origin and day (time in the column, approval rate)."""
from __future__ import annotations

import uuid

import pytest

from .conftest import BR_A, COORD, DONO, GERENTE, LEITOR
from .test_maquina import recusa

PROC = str(uuid.uuid4())


def _visitou(mundo) -> str:
    cid = mundo.caso()
    mundo.ate_corretor(cid, BR_A)
    mundo.ok(cid, "marcar_visita", {"data": mundo.dia(0)}, GERENTE)
    assert mundo.ok(cid, "visita_resultado", {"aconteceu": True}, GERENTE)["situacao"] == "visitou"
    return cid


# ---------------------------------------------------------------- the server rule


def test_proposta_financiada_sem_credito_e_recusada_no_servidor(mundo):
    cid = _visitou(mundo)
    recusa(mundo, cid, "registrar_proposta", {"processo_id": PROC, "forma_pagamento": "financiado"}, GERENTE, 409, "credito_nao_aprovado")
    recusa(mundo, cid, "registrar_proposta", {"processo_id": PROC}, GERENTE, 409, "credito_nao_aprovado")      # never said how: the credit comes first
    assert mundo.ler(cid)["situacao"] == "visitou" and mundo.ler(cid)["processos"] == []


def test_proposta_a_vista_segue_sem_credito(mundo):
    cid = _visitou(mundo)
    c = mundo.ok(cid, "registrar_proposta", {"processo_id": PROC, "forma_pagamento": "a_vista"}, GERENTE)
    assert c["situacao"] == "proposta" and c["forma_pagamento"] == "a_vista" and c["credito"]["aprovado"] is False


# ---------------------------------------------------------------- financed, not approved yet: waits in its own column


def test_pedir_credito_leva_o_lead_para_a_coluna_e_a_proposta_espera(mundo):
    cid = _visitou(mundo)
    c = mundo.ok(cid, "pedir_credito", {}, GERENTE)
    assert c["situacao"] == "credito" and c["rotulo"] == "Aprovação de crédito" and c["forma_pagamento"] == "financiado"
    assert c["volta_em"] == mundo.dia(1) and c["credito"] == {"aprovado": False, "origem": None, "aprovado_em": None, "recusas": 0, "banco": None, "usa_fgts": None, "clt": None}
    assert any(h["texto"].startswith("Crédito pedido") for h in c["historico"])
    comandos = [a["comando"] for a in mundo.ler(cid, GERENTE)["acoes"]]
    assert "aprovar_credito" in comandos and "recusar_credito" in comandos and "registrar_proposta" not in comandos
    recusa(mundo, cid, "registrar_proposta", {"processo_id": PROC, "forma_pagamento": "a_vista"}, GERENTE, 409, "credito_nao_aprovado")
    recusa(mundo, cid, "registrar_proposta", {"processo_id": PROC, "forma_pagamento": "financiado"}, GERENTE, 409, "credito_nao_aprovado")


def test_aprovar_credito_conosco_libera_a_proposta(mundo):
    cid = _visitou(mundo)
    mundo.ok(cid, "pedir_credito", {}, GERENTE)
    c = mundo.ok(cid, "aprovar_credito", {}, GERENTE)
    assert c["situacao"] == "credito" and c["credito"]["aprovado"] and c["credito"]["origem"] == "conosco" and c["credito"]["aprovado_em"] == mundo.dia(0)
    assert c["volta_em"] == mundo.dia(0)
    assert any("aprovado conosco" in h["texto"] for h in c["historico"])
    assert "registrar_proposta" in [a["comando"] for a in mundo.ler(cid, GERENTE)["acoes"]]
    assert "aprovar_credito" not in [a["comando"] for a in mundo.ler(cid, GERENTE)["acoes"]]       # already approved
    recusa(mundo, cid, "aprovar_credito", {}, GERENTE, 409, "transicao_invalida")
    p = mundo.ok(cid, "registrar_proposta", {"processo_id": PROC, "forma_pagamento": "financiado"}, GERENTE)
    assert p["situacao"] == "proposta" and p["forma_pagamento"] == "financiado" and p["credito"]["origem"] == "conosco"


def test_ja_aprovado_no_app_do_banco_nao_muda_de_coluna_e_segue_para_a_proposta(mundo):
    cid = _visitou(mundo)
    c = mundo.ok(cid, "credito_ja_aprovado", {}, GERENTE)
    assert c["situacao"] == "visitou" and c["credito"]["origem"] == "banco" and c["credito"]["aprovado_em"] == mundo.dia(0) and c["forma_pagamento"] == "financiado"
    assert any("app do banco" in h["texto"] for h in c["historico"])
    recusa(mundo, cid, "credito_ja_aprovado", {}, GERENTE, 409, "transicao_invalida")
    assert mundo.ok(cid, "registrar_proposta", {"processo_id": PROC}, GERENTE)["situacao"] == "proposta"


# ---------------------------------------------------------------- refused credit: three ways forward


def test_credito_recusado_tentar_de_novo_fica_na_coluna_com_nova_data(mundo):
    cid = _visitou(mundo)
    mundo.ok(cid, "pedir_credito", {}, GERENTE)
    recusa(mundo, cid, "recusar_credito", {"proximo": "tentar_de_novo"}, GERENTE, 422)                      # the day is required
    recusa(mundo, cid, "recusar_credito", {"proximo": "tentar_de_novo", "volta_em": mundo.dia(0)}, GERENTE, 422)
    c = mundo.ok(cid, "recusar_credito", {"proximo": "tentar_de_novo", "volta_em": mundo.dia(5)}, GERENTE)
    assert c["situacao"] == "credito" and c["volta_em"] == mundo.dia(5) and c["credito"]["recusas"] == 1 and not c["credito"]["aprovado"]
    assert any(h["texto"].startswith("Crédito recusado. Vai tentar de novo") for h in c["historico"])


def test_credito_recusado_pagar_a_vista_volta_para_ja_visitou(mundo):
    cid = _visitou(mundo)
    mundo.ok(cid, "pedir_credito", {}, GERENTE)
    c = mundo.ok(cid, "recusar_credito", {"proximo": "pagar_a_vista"}, GERENTE)
    assert c["situacao"] == "visitou" and c["forma_pagamento"] == "a_vista" and c["volta_em"] == mundo.dia(0) and c["credito"]["recusas"] == 1
    assert mundo.ok(cid, "registrar_proposta", {"processo_id": PROC}, GERENTE)["situacao"] == "proposta"      # cash: no credit needed


def test_credito_recusado_encerrar_encerra_com_o_motivo(mundo):
    cid = _visitou(mundo)
    mundo.ok(cid, "pedir_credito", {}, GERENTE)
    c = mundo.ok(cid, "recusar_credito", {"proximo": "encerrar", "motivo": "Banco negou o financiamento"}, GERENTE)
    assert c["situacao"] == "encerrado" and c["terminal"] and c["credito"]["recusas"] == 1
    assert "Banco negou o financiamento" in (c["encerramento"]["motivo_texto"] or c["encerramento"]["motivo"] or "")


def test_recusar_credito_fora_da_coluna_e_recusado(mundo):
    cid = _visitou(mundo)
    recusa(mundo, cid, "recusar_credito", {"proximo": "pagar_a_vista"}, GERENTE, 409, "transicao_invalida")
    recusa(mundo, cid, "aprovar_credito", {}, GERENTE, 409, "transicao_invalida")


# ---------------------------------------------------------------- who, the task and the lists


@pytest.mark.parametrize("cmd", ["pedir_credito", "credito_ja_aprovado"])
def test_quem_pode_pedir_ou_registrar_o_credito(mundo, cmd):
    for quem, status in ((COORD, 403), (LEITOR, 403), (GERENTE, 200), (DONO, 200)):
        cid = _visitou(mundo)
        assert mundo.comando(cid, cmd, {}, quem).status_code == status, (cmd, quem)


def test_a_tarefa_da_coluna_e_a_proposta_quando_o_credito_foi_aprovado(mundo):
    cid = _visitou(mundo)
    mundo.ok(cid, "pedir_credito", {}, GERENTE)
    mundo.relogio.avancar(days=1)
    assert mundo.ler(cid)["tarefa"] == "Cuidar do crédito"
    mundo.ok(cid, "aprovar_credito", {}, GERENTE)
    assert mundo.ler(cid)["tarefa"] == "Fazer a proposta"
    itens = mundo.get("?aba=tarefas", GERENTE).json()["itens"]
    assert [i["tarefa"] for i in itens if i["id"] == cid] == ["Fazer a proposta"]
    contagens = mundo.get("?aba=todos", GERENTE).json()["contagens"]["situacoes"]
    assert contagens["credito"] == 1


def test_a_coluna_esta_nos_numeros_na_ordem_do_quadro(mundo):
    mundo.ok(_visitou(mundo), "pedir_credito", {}, GERENTE)
    por = [s["situacao"] for s in mundo.get("/numeros", DONO).json()["data"]["por_situacao"]]
    assert por.index("visitou") + 1 == por.index("credito") and por.index("credito") < por.index("proposta")


def test_um_lead_que_ja_e_proposta_continua_podendo_fazer_outra(mundo):
    cid = _visitou(mundo)
    mundo.ok(cid, "registrar_proposta", {"processo_id": PROC, "forma_pagamento": "a_vista"}, GERENTE)
    outro = str(uuid.uuid4())
    assert mundo.ok(cid, "registrar_proposta", {"processo_id": outro}, GERENTE)["processos"] == [PROC, outro]      # no second question
