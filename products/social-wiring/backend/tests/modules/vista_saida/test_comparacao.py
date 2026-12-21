"""The read-only comparison: what Vista holds for the leads that reached us. It works with the sending off and writes nothing in Vista."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from noctusai_lib.integrations.vista import FakeVistaAdapter
from noctusai_lib.integrations.vista.client import VistaTimeout
from noctusai_lib.primitives.timeutil import platform_tz

from app.modules.vista_saida import scheduler

from .apoio import ORG, SITE, Cena

FONE = "11 98888.0002"
AGORA = datetime.now(timezone.utc)
CHEGOU = AGORA - timedelta(hours=5)


def _vista(**kw) -> dict:
    return {"Codigo": "500", "Nome": "Caio Lima", "FonePrincipal": FONE, "VeiculoCaptacao": "[Senseys] ONE100", "DataCadastro": "2026-12-21",
            "CorretorCliente": {"59": {"Codigo": "59"}}, **kw}


def _historico(minutos: int, **kw) -> dict:
    em = (CHEGOU + timedelta(minutes=minutos)).astimezone(platform_tz())
    return {"1": {"Codigo": "1", "Data": em.strftime("%Y-%m-%d"), "Hora": em.strftime("%H:%M:%S"), **kw}}


def _comparar(vista: list[dict], modo=None, **lead) -> tuple[dict, dict | None, Cena]:
    cena = Cena(modo=modo, vista=vista)
    cena.lead(created_at=CHEGOU.isoformat(), **lead)
    r = cena.ponte.comparar(ORG)
    fatos = cena.linhas("vista_saida_verificacoes")
    assert (cena.vista.clientes_criados, cena.vista.leads, cena.vista.clientes_atualizados) == ([], [], []), "never writes in Vista"
    return r, (fatos[0] if fatos else None), cena


def test_a_lead_senseys_already_created_is_found_with_the_switch_off():
    r, fato, cena = _comparar([_vista()])
    assert (r["comparados"], r["encontrados"], r["por_origem"], r["por_corretor"], r["imovel_igual"]) == (1, 1, {"senseys": 1}, {"59": 1}, 1)
    assert (fato["vista_codigo"], fato["imovel_vista"], fato["vista_data"], fato.get("minutos_diferenca")) == ("500", "ONE100", "2026-12-21", None)
    assert fato["rota_prevista"] == "POST /clientes/detalhes" and "FonePrincipal" in fato["campos_previstos"]
    assert "Caio" not in str(fato) and "8888" not in str(fato), "no personal value is recorded"
    resumo = cena.ponte.resumo(ORG)
    assert resumo["modo"] == "desligada" and (resumo["comparacao"]["leads"], resumo["comparacao"]["encontrados"]) == (1, 1)


def test_the_history_of_a_lais_lead_gives_the_minutes_in_our_timezone():
    vista = _vista(VeiculoCaptacao="Site", historicos=_historico(7, VeiculodeCaptacao="GrupoZapLais", Referenciaimovel="ONE999"))
    r, fato, _ = _comparar([vista])
    assert (fato["origem_vista"], fato["minutos_diferenca"], fato["imovel_vista"]) == ("lais", 7, "ONE999")
    assert (r["minutos_mediana"], r["imovel_diferente"]) == (7, 1)


def test_an_old_contact_of_the_same_person_is_not_this_leads_arrival():
    r, fato, _ = _comparar([_vista(historicos=_historico(-60 * 24 * 30, VeiculodeCaptacao="GrupoZapLais"))])
    assert (r["com_hora"], fato["origem_vista"]) == (0, "senseys")


@pytest.mark.parametrize("vista, resultado", [
    ([], "nao_encontrado"), ([_vista(Nome="Rita Melo")], "duvidoso"), ([_vista(FonePrincipal="21 98888.0002")], "nao_encontrado"),
    ([_vista(Codigo="1", Nome="Rita Melo", DataCadastro="2026-12-22"), _vista()], "encontrado"),
])
def test_only_the_whole_phone_and_a_compatible_name_count_as_found(vista, resultado):
    _, fato, _ = _comparar(vista)
    assert fato["resultado"] == resultado


def test_a_lead_we_would_not_send_is_counted_with_its_reason_and_costs_no_vista_read():
    r, fato, cena = _comparar([_vista()], origem_id=SITE)
    assert r["fora"] == {"canal_alimenta_vista": 1} and fato is None


def test_a_lead_born_in_vista_is_left_out_of_the_comparison_and_the_others_stay():
    cena = Cena(modo=None, vista=[_vista()])
    cena.lead(created_at=CHEGOU.isoformat(), external_source="vista")
    for fonte in (None, "meta-lead-ads"):
        cena.lead(created_at=CHEGOU.isoformat(), external_source=fonte)
    r = cena.ponte.comparar(ORG)
    assert (r["comparados"], r["fora"]) == (2, {}), "not read at all: the 1000-lead read is for the leads that reached us first"


def test_a_found_lead_is_not_asked_about_again_and_a_missing_one_is_after_a_while():
    _, _, cena = _comparar([])
    assert cena.ponte.comparar(ORG)["fora"] == {"ja_comparado": 1}
    cena.relogio[0] += timedelta(hours=13)
    cena.vista.add_cliente(_vista())
    assert cena.ponte.comparar(ORG)["encontrados"] == 1
    cena.relogio[0] += timedelta(hours=13)
    assert cena.ponte.comparar(ORG)["fora"] == {"ja_comparado": 1}
    assert cena.ponte.resumo(ORG)["comparacao"]["encontrados"] == 1, "the latest answer per lead counts, not every try"


def test_the_batch_is_bounded_and_stops_when_vista_is_down():
    cena = Cena(modo=None, vista=[])
    for i in range(6):
        cena.lead(created_at=CHEGOU.isoformat(), contato_norm=f"+551198888100{i}")
    r = cena.ponte.comparar(ORG, limite=2)
    assert (r["comparados"], r["restantes"]) == (2, 4)
    cena.vista.falhar_escrita("buscar_clientes", VistaTimeout("/clientes/listar"))
    r = cena.ponte.comparar(ORG)
    assert (r["comparados"], r["erros"], r["restantes"]) == (0, {"VistaTimeout": 3}, 4)


def test_the_daily_job_does_nothing_while_every_org_is_off():
    cena = Cena(modo=None, vista=[_vista()])
    cena.lead(created_at=CHEGOU.isoformat())
    assert scheduler.comparar(cena.ponte) == {} and cena.pedidos_de_adapter == []
    cena.db.set_table_data("vista_saida_config", [{"org_id": ORG, "modo": "simulacao"}])
    assert scheduler.comparar(cena.ponte)[ORG]["encontrados"] == 1


def test_the_simulated_item_shows_what_vista_already_has():
    from app.modules.vista_saida import registro

    cena = Cena(modo="simulacao", vista=[_vista()])
    registro.registrar_lead(cena.db, ORG, cena.lead(created_at=CHEGOU.isoformat()), None, porta=registro.PORTA_META)
    cena.tick()
    cena.ponte.comparar(ORG)
    [item] = cena.itens()
    assert (item["situacao"], item["comparacao"]["origem"], item["comparacao"]["corretores"], item["comparacao"]["imovel_confere"]) == ("simulado", "senseys", ["59"], True)
    assert isinstance(cena.vista, FakeVistaAdapter) and cena.vista.clientes_criados == []
