"""A sale's own next step: `proxima_acao_definida` with a `texto` is a per-sale wording (`livre`), a standard step of the track takes it back.

The command already existed (REV6 § 5); this proves the screen's two icons can rely on it: the date and the text change independently, only that sale
changes, the standard steps stay the same, and clearing the text restores the standard wording. Real service, router and domain.
"""
from __future__ import annotations

from datetime import timedelta

from .test_rev8_metricas import GILSON, mundo_com_responsavel


def _principal(m, pid):
    f = m.get(f"/{pid}", GILSON).json()["data"]
    return f, f["trilhas"][f["etapa_principal"]["trilha"]]["proxima_acao"]


def test_texto_livre_e_data_mudam_so_aquela_venda_e_nao_mexem_nos_passos_padrao():
    m = mundo_com_responsavel()
    a, b = m.processo_em_andamento(imovel_codigo="AP001"), m.processo_em_andamento(imovel_codigo="AP003")
    f, _ = _principal(m, a)
    trilha = f["etapa_principal"]["trilha"]
    padrao = [(p["comando"], p["rotulo"], p["tipo"]) for p in f["passos_possiveis"]]

    m.ok(a, "proxima_acao_definida", {"trilha": trilha, "prazo": "2026-12-12", "texto": "Mandar a planta pelo WhatsApp do corretor"})
    f2, pa = _principal(m, a)
    assert pa["texto"] == "Mandar a planta pelo WhatsApp do corretor" and pa["prazo"] == "2026-12-12" and pa["livre"] is True
    assert [(p["comando"], p["rotulo"], p["tipo"]) for p in f2["passos_possiveis"]] == padrao           # the standard steps are the same for everyone
    assert f2["etapa_principal"] == f["etapa_principal"]                                                  # the text moves nothing

    _, outra = _principal(m, b)
    assert not outra or not outra.get("livre")                                                           # only that sale changed

    m.ok(a, "proxima_acao_definida", {"trilha": trilha, "prazo": "2026-12-14", "texto": "Mandar a planta pelo WhatsApp do corretor"})   # only the date
    assert _principal(m, a)[1]["prazo"] == "2026-12-14"


def test_limpar_o_texto_volta_ao_padrao_e_o_texto_vazio_nao_e_livre():
    m = mundo_com_responsavel()
    pid = m.processo_em_andamento(imovel_codigo="AP001")
    trilha = _principal(m, pid)[0]["etapa_principal"]["trilha"]
    m.ok(pid, "proxima_acao_definida", {"trilha": trilha, "prazo": "2026-12-12", "texto": "Ligar para o banco"})
    assert _principal(m, pid)[1]["livre"] is True
    m.ok(pid, "proxima_acao_definida", {"trilha": trilha, "prazo": "2026-12-12"})
    pa = _principal(m, pid)[1]
    assert "livre" not in pa and pa["texto"] != "Ligar para o banco" and pa["prazo"] == "2026-12-12"


def test_texto_longo_demais_e_recusado():
    m = mundo_com_responsavel()
    pid = m.processo_em_andamento(imovel_codigo="AP001")
    trilha = _principal(m, pid)[0]["etapa_principal"]["trilha"]
    r = m.comando(pid, "proxima_acao_definida", {"trilha": trilha, "prazo": "2026-12-12", "texto": "x" * 301})
    assert r.status_code == 422


def test_um_passo_padrao_devolve_o_texto_padrao_e_mantem_a_data():
    m = mundo_com_responsavel()
    pid = m.processo_em_andamento(imovel_codigo="AP001")
    f, _ = _principal(m, pid)
    trilha = f["etapa_principal"]["trilha"]
    m.ok(pid, "proxima_acao_definida", {"trilha": trilha, "prazo": "2026-12-12", "texto": "Combinar com a assessoria"})
    m.ok(pid, "sinal_pago")        # the standard step of the track (`sinal`)
    f2 = m.get(f"/{pid}", GILSON).json()["data"]
    pa = f2["trilhas"][trilha]["proxima_acao"]
    assert pa and "livre" not in pa and pa["prazo"] == "2026-12-12" and pa["texto"] != "Combinar com a assessoria"


def test_so_o_texto_muda_e_a_data_vencida_continua_a_mesma():
    m = mundo_com_responsavel()
    pid = m.processo_em_andamento(imovel_codigo="AP001")
    trilha = _principal(m, pid)[0]["etapa_principal"]["trilha"]
    m.ok(pid, "proxima_acao_definida", {"trilha": trilha, "prazo": "2026-12-08", "texto": "Ligar para o banco"})
    inicio = m.servico.clock()
    m.servico.clock = lambda: inicio + timedelta(days=5)                                      # the world's day moves on: the date is now in the past
    m.ok(pid, "proxima_acao_definida", {"trilha": trilha, "prazo": "2026-12-08", "texto": "Ligar para o banco de novo"})
    pa = _principal(m, pid)[1]
    assert pa["texto"] == "Ligar para o banco de novo" and pa["prazo"] == "2026-12-08" and pa["livre"] is True
    r = m.comando(pid, "proxima_acao_definida", {"trilha": trilha, "prazo": "2026-12-09", "texto": "x"})   # a different past date is still refused
    assert r.status_code == 422
