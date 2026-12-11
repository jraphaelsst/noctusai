"""Lead reports — pure computation + period math. Synthetic ids/labels only (no customer or staff data)."""
from __future__ import annotations

from datetime import date

from app.modules.leads.relatorios import periodos
from app.modules.leads.relatorios.calculo import PAYLOAD_VERSAO, calcular

C1, C2 = "canal-1", "canal-2"
K1, K2 = "corretor-1", "corretor-2"
A1 = "atendente-1"
DIMS = {
    "canais": {C1: {"label": "Canal Um", "slug": "um"}, C2: {"label": "Canal Dois", "slug": "dois"}},
    "corretores": {K1: "Corretor Um", K2: "Corretor Dois"},
    "atendentes": {A1: "Atendente Um"},
}


def _lead(i, canal=C1, corretor=K1, **kw):
    return {
        "lead_id": f"l{i}", "origem_id": canal, "corretor_id": corretor, "atendente_id": kw.pop("atendente_id", None),
        "tipo_lead": kw.pop("tipo_lead", "novo"), "transacao": kw.pop("transacao", "venda"), "temperatura": kw.pop("temperatura", None),
        "anuncio_tier": kw.pop("anuncio_tier", None), "codigo_imovel": kw.pop("codigo_imovel", "IM1"), "data_entrada": "2026-11-10",
        "visitou": kw.pop("visitou", False), "propostas": kw.pop("propostas", 0), "vendas": kw.pop("vendas", 0), **kw,
    }


def _venda(i, valor, canal=C1, corretor=K1, entrada="2026-10-30", **kw):
    return {
        "processo_id": f"p{i}", "lead_id": f"l{i}", "encerrado_em": "2026-11-20T12:00:00+00:00", "valor_centavos": valor,
        "imovel_codigo": kw.pop("imovel_codigo", f"IM{i}"), "origem_id": canal, "corretor_id": corretor, "atendente_id": None,
        "transacao": kw.pop("transacao", "venda"), "data_entrada": entrada, "fonte": kw.pop("fonte", "processo"), **kw,
    }


def _run(leads=(), anterior=(), ano=(), vendas=(), v_ant=(), v_ano=(), campanhas=(), **kw):
    return calcular(
        kind="mensal", de=date(2026, 11, 1), ate=date(2026, 11, 30), rotulo="Novembro de 2026", filtros={}, dims=DIMS,
        leads=list(leads), leads_anterior=list(anterior), leads_ano_anterior=list(ano), vendas=list(vendas),
        vendas_anterior=list(v_ant), vendas_ano_anterior=list(v_ano), campanhas=list(campanhas),
        comparativos={"anterior": {"de": "2026-10-01", "ate": "2026-10-31"}, "ano_anterior": {"de": "2025-11-01", "ate": "2025-11-30"}}, **kw,
    )


class TestPeriodos:
    def test_semana_anterior_is_monday_to_sunday(self):
        assert periodos.semana_anterior(date(2026, 12, 14)) == (date(2026, 12, 7), date(2026, 12, 13))  # a Monday
        assert periodos.semana_anterior(date(2026, 12, 11)) == (date(2026, 11, 30), date(2026, 12, 6))  # a Friday

    def test_mes_anterior_crosses_the_year(self):
        assert periodos.mes_anterior(date(2027, 1, 1)) == (date(2026, 12, 1), date(2026, 12, 31))

    def test_periodo_anterior_of_a_full_month_is_the_previous_month(self):
        assert periodos.periodo_anterior(date(2026, 3, 1), date(2026, 3, 31)) == (date(2026, 2, 1), date(2026, 2, 28))

    def test_periodo_anterior_of_a_window_is_an_equal_window(self):
        assert periodos.periodo_anterior(date(2026, 3, 10), date(2026, 3, 16)) == (date(2026, 3, 3), date(2026, 3, 9))

    def test_same_period_last_year_handles_leap_day(self):
        assert periodos.mesmo_periodo_ano_anterior(date(2028, 2, 1), date(2028, 2, 29)) == (date(2027, 2, 1), date(2027, 2, 28))

    def test_hoje_sp_uses_the_org_timezone(self):
        from datetime import datetime, timezone

        # 02:00 UTC on the 11th is still the 10th in Sao Paulo
        assert periodos.hoje_sp(datetime(2026, 12, 11, 2, 0, tzinfo=timezone.utc)) == date(2026, 12, 10)


class TestPayload:
    def test_counts_per_canal_corretor_atendente_with_comparatives(self):
        p = _run(
            leads=[_lead(1), _lead(2), _lead(3, canal=C2, corretor=K2, atendente_id=A1, tipo_lead="retorno")],
            anterior=[_lead(9)], ano=[_lead(8), _lead(7)],
        )
        assert p["versao"] == PAYLOAD_VERSAO
        assert p["leads"]["total"] == 3 and p["leads"]["novos"] == 2 and p["leads"]["retornos"] == 1
        canais = {i["label"]: i for i in p["leads"]["por_canal"]}
        assert canais["Canal Um"]["total"] == 2 and canais["Canal Um"]["anterior"] == 1 and canais["Canal Um"]["ano_anterior"] == 2
        assert canais["Canal Um"]["var_anterior_pct"] == 100.0
        assert {i["label"] for i in p["leads"]["por_atendente"]} >= {"Atendente Um"}
        assert p["leads"]["var_anterior_pct"] == 200.0

    def test_empty_previous_period_has_no_percentage_not_a_fake_zero(self):
        p = _run(leads=[_lead(1)])
        assert p["leads"]["var_anterior_pct"] is None

    def test_mix_blocks(self):
        p = _run(leads=[_lead(1, temperatura="quente", transacao="locacao", anuncio_tier="destaque"), _lead(2)])
        assert p["leads"]["temperatura"]["quente"] == 1 and p["leads"]["transacao"]["locacao"] == 1 and p["leads"]["plano"]["destaque"] == 1

    def test_top_imoveis(self):
        p = _run(leads=[_lead(1, codigo_imovel="AA"), _lead(2, codigo_imovel="AA"), _lead(3, codigo_imovel="BB")])
        assert p["leads"]["top_imoveis"][0] == {"codigo": "AA", "total": 2}

    def test_funil_conversion_is_over_the_leads_of_the_period(self):
        leads = [_lead(1, visitou=True, propostas=1, vendas=1), _lead(2, visitou=True), _lead(3), _lead(4)]
        p = _run(leads=leads)
        f = p["funil"]["por_canal"][0]
        assert (f["leads"], f["visitas"], f["propostas"], f["vendas"]) == (4, 2, 1, 1)
        assert f["conv_lead_venda_pct"] == 25.0


class TestFechamento:
    def test_sales_per_canal_and_corretor_with_value_and_properties(self):
        vendas = [_venda(1, 50_000_000), _venda(2, 30_000_000, canal=C2, corretor=K2), _venda(3, 20_000_000)]
        p = _run(vendas=vendas, v_ant=[_venda(4, 10_000_000)], v_ano=[_venda(5, 40_000_000)])
        v = p["vendas"]
        assert v["vendas"] == 3 and v["valor_centavos"] == 100_000_000
        por_canal = {i["label"]: i for i in v["por_canal"]}
        assert por_canal["Canal Um"]["vendas"] == 2 and por_canal["Canal Um"]["valor_centavos"] == 70_000_000
        assert sorted(por_canal["Canal Um"]["imoveis"]) == ["IM1", "IM3"]
        assert {i["label"]: i["vendas"] for i in v["por_corretor"]} == {"Corretor Um": 2, "Corretor Dois": 1}
        assert v["anterior"]["vendas"] == 1 and v["ano_anterior"]["valor_centavos"] == 40_000_000

    def test_time_from_lead_to_sale(self):
        # entered 2026-10-30, closed 2026-11-20 = 21 days
        p = _run(vendas=[_venda(1, 1)])
        assert p["vendas"]["dias_ate_venda"]["mediana"] == 21.0

    def test_historic_sales_are_flagged_by_source(self):
        p = _run(vendas=[_venda(1, 10, fonte="processo"), _venda(2, 10, fonte="historico")])
        assert p["vendas"]["por_fonte"] == {"processo": 1, "historico": 1}

    def test_own_vs_partner_comes_from_the_seam_and_is_null_without_it(self):
        sem = _run(vendas=[_venda(1, 10, imovel_codigo="AA")])
        assert sem["vendas"]["lista"][0]["imovel_origem"] is None
        com = _run(vendas=[_venda(1, 10, imovel_codigo="AA")], classificacao_imoveis={"AA": "parceira"})
        assert com["vendas"]["lista"][0]["imovel_origem"] == "parceira"

    def test_campaign_block_says_unavailable_instead_of_inventing(self):
        assert _run()["campanhas"]["disponivel"] is False

    def test_campaign_cpl_from_entered_spend(self):
        camp = [{"origem_id": C1, "investimento": 1000.0, "periodo_inicio": "2026-11-01", "periodo_fim": "2026-11-30"}]
        p = _run(leads=[_lead(1), _lead(2)], campanhas=camp)
        item = p["campanhas"]["por_canal"][0]
        assert p["campanhas"]["disponivel"] is True and item["leads"] == 2 and item["cpl_centavos"] == 50_000
