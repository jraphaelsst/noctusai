"""`usa_fgts`: "FGTS: Sim" without an amount survives saving and reads back on the case; old compositions (no key) still load unchanged."""
from __future__ import annotations

from app.modules.processos import domain

from .conftest import CORRETOR_A, composicao_financiada, proposta


def _financiada_sem_fgts(**over):
    return composicao_financiada(fgts_centavos=0, entradas=[{"valor_centavos": 20_000_000, "marco": "na_assinatura"}],
                                 saldo={"valor_centavos": 75_000_000, "via": "financiamento_bancario"}, **over)


def test_sim_sem_valor_e_gravado_e_aparece_na_ficha(mundo):
    r = mundo.post("", proposta(composicao=_financiada_sem_fgts(usa_fgts=True)), CORRETOR_A)
    assert r.status_code == 201, r.text
    pid = r.json()["data"]["processo_id"]
    comp = mundo.get(f"/{pid}").json()["data"]["proposta"]["ultima"]["composicao"]
    assert comp["usa_fgts"] is True and comp["fgts_centavos"] == 0
    assert domain.usa_fgts(comp)


def test_nao_ou_ausente_nao_grava_a_chave_e_o_historico_antigo_segue_igual(mundo):
    for extra in ({}, {"usa_fgts": False}):
        r = mundo.post("", proposta(composicao=_financiada_sem_fgts(**extra)), CORRETOR_A)
        assert r.status_code == 201, r.text
        comp = mundo.get(f"/{r.json()['data']['processo_id']}").json()["data"]["proposta"]["ultima"]["composicao"]
        assert "usa_fgts" not in comp and not domain.usa_fgts(comp)


def test_com_valor_o_valor_basta_e_a_chave_nao_e_gravada(mundo):
    r = mundo.post("", proposta(composicao=composicao_financiada(usa_fgts=True)), CORRETOR_A)
    assert r.status_code == 201, r.text
    comp = mundo.get(f"/{r.json()['data']['processo_id']}").json()["data"]["proposta"]["ultima"]["composicao"]
    assert comp["fgts_centavos"] == 5_000_000 and "usa_fgts" not in comp and domain.usa_fgts(comp)


def test_valor_que_nao_e_booleano_e_recusado(mundo):
    assert mundo.post("", proposta(composicao=_financiada_sem_fgts(usa_fgts="sim")), CORRETOR_A).status_code == 422
