"""rev8: the status + progress on every list row, and `GET /metricas` (the sales dashboard, from the event log).

The world is a fixed clock (2026-12-07 12:00 Sao Paulo) and cases whose events are DATED by hand (`datar`): the Fake store stamps "now", so the
dates the metrics read are rewritten after the commands ran. Everything else is the real service, router and domain.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import pytest

from app.modules.processos import catalog, metricas
from app.modules.processos.repo import SupabaseProcessoRepo

from .conftest import CORRETOR_A, CORRETOR_B, GILSON, MARINA, ORG, Mundo, composicao_a_vista, composicao_financiada
from .jornada import Jornada
from .test_rev7_lista import _contar

CONTRACT_OF = ("products/social-wiring/projects/processos-venda-REV6.md",)       # § rev8: status, progresso, GET /metricas

AGORA = datetime(2026, 12, 7, 15, 0, tzinfo=timezone.utc)                         # 12:00 in Sao Paulo
Z = "T13:00:00+00:00"


def mundo_fixo() -> Mundo:
    m = Mundo(clock=lambda: AGORA)
    for cod, valor in (("AP003", 100_000_000), ("AP004", 125_000_000), ("AP005", 100_000_000), ("AP006", 100_000_000), ("AP007", 100_000_000),
                       ("AP008", 125_000_000)):
        m.imoveis.append({"org_id": ORG, "codigo": cod, "titulo": f"Imovel {cod}", "bairro": "Centro", "valor_tabela_centavos": valor, "corretor_principal": None})
    m.imoveis[0]["valor_tabela_centavos"] = 125_000_000          # AP001
    return m


def datar(m: Mundo, pid: str, por_tipo: dict[str, str]) -> None:
    """Rewrite when each event of the case happened: the types named take their date, every other event keeps the date of the one before."""
    atual = por_tipo["proposta_registrada"]
    for i, e in enumerate(list(m.es._events)):
        if e.stream_id != pid:
            continue
        atual = por_tipo.get(e.event_type, atual)
        novo = replace(e, occurred_at=atual)
        m.es._events[i] = novo
        m.es._by_id[e.event_id] = novo
    linha = m.es.tables["processo_indice"][pid]
    linha["criado_em"], linha["atualizado_em"] = por_tipo["proposta_registrada"], atual


def cenario() -> dict[str, Any]:
    """A closed sale, a refusal, a cancel AFTER the acceptance, a cancel then REOPEN, and two open ones at the day boundary of the 30d window."""
    m = mundo_fixo()
    ids: dict[str, str] = {}
    ids["A"] = m.registrar(CORRETOR_A, imovel_codigo="AP001", comprador_nome="Comprador A")
    m.aceitar(ids["A"])
    Jornada(m, ids["A"]).ate_encerrar()
    ids["B"] = m.registrar(CORRETOR_B, imovel_codigo="AP005", comprador_nome="Comprador B")
    m.ok(ids["B"], "proposta_recusada", {"motivo": "Valor baixo"})
    ids["C"] = m.registrar(CORRETOR_A, imovel_codigo="AP003", comprador_nome="Comprador C")
    m.aceitar(ids["C"])
    m.ok(ids["C"], "processo_cancelado", {"motivo": "Desistiram"})
    ids["D"] = m.registrar(CORRETOR_B, imovel_codigo="AP004", comprador_nome="Comprador D")
    m.aceitar(ids["D"])
    m.ok(ids["D"], "processo_cancelado", {"motivo": "Erro"})
    m.ok(ids["D"], "processo_reaberto", {"motivo": "Voltou"})
    ids["E"] = m.registrar(CORRETOR_A, imovel_codigo="AP006", comprador_nome="Comprador E")     # 23:30 of 7 Nov in Sao Paulo: OUT of the 30d window
    ids["F"] = m.registrar(CORRETOR_B, imovel_codigo="AP007", comprador_nome="Comprador F")     # 00:00 of 8 Nov in Sao Paulo: IN
    datar(m, ids["A"], {"proposta_registrada": "2026-11-10" + Z, "proposta_aceita": "2026-11-12" + Z, "documentos_aprovados_pelo_juridico": "2026-11-15" + Z,
                        "ccv_assinado": "2026-11-20" + Z, "processo_encerrado": "2026-12-01" + Z})
    datar(m, ids["B"], {"proposta_registrada": "2026-12-01" + Z, "proposta_recusada": "2026-12-03" + Z})
    datar(m, ids["C"], {"proposta_registrada": "2026-12-02" + Z, "proposta_aceita": "2026-12-04" + Z, "processo_cancelado": "2026-12-05" + Z})
    datar(m, ids["D"], {"proposta_registrada": "2026-12-02" + Z, "proposta_aceita": "2026-12-03" + Z, "processo_cancelado": "2026-12-04" + Z,
                        "processo_reaberto": "2026-12-06" + Z})
    datar(m, ids["E"], {"proposta_registrada": "2026-11-08T02:30:00+00:00"})
    datar(m, ids["F"], {"proposta_registrada": "2026-11-08T03:00:00+00:00"})
    return {"m": m, "ids": ids}


@pytest.fixture(scope="module")
def mundo_metricas() -> dict[str, Any]:
    return cenario()


def metricas_de(m: Mundo, periodo: Optional[str] = None, user: str = GILSON) -> dict[str, Any]:
    r = m.get("/metricas" + (f"?periodo={periodo}" if periodo else ""), user)
    assert r.status_code == 200, r.text
    return r.json()["data"]


def r_(corpo: dict[str, Any], chave: str) -> Any:
    return corpo["resumo"][chave]


# --------------------------------------------------------------------------- the status enum + progress on the rows


@pytest.mark.parametrize("estado,etapa,codigo", [
    ("recebida", None, "nova"), ("em_avaliacao", None, "em_avaliacao"), ("devolvida_ao_corretor", None, "devolvida"),
    ("em_negociacao", None, "em_negociacao"), ("contraproposta", None, "em_negociacao"), ("expirada", None, "expirada"),
    ("em_andamento", "documentos", "documentos"), ("em_andamento", "contrato", "contrato"), ("em_andamento", "sinal", "sinal"),
    ("em_andamento", "financiamento", "financiamento"), ("em_andamento", "escritura", "escritura"), ("em_andamento", "registro", "registro"),
    ("em_andamento", "encerramento", "encerramento"), ("encerrado", "encerramento", "concluida"), ("recusada", None, "recusada"),
    ("desistida", None, "desistida"), ("preterida", None, "preterida"), ("cancelado", "contrato", "cancelada"),
])
def test_every_state_maps_to_one_status_of_the_closed_enum(estado, etapa, codigo):
    s = catalog.status_do(estado, etapa)
    assert s == {"codigo": codigo, "rotulo": catalog.STATUS_ROTULO[codigo]}
    assert codigo in [c for c, _ in catalog.STATUS] and len(catalog.STATUS) == 17


def test_every_state_of_the_pack_has_a_status_and_the_catalog_serves_the_legend():
    from app.modules.processos.catalog import _FASE_DO_ESTADO
    for estado in _FASE_DO_ESTADO:
        assert catalog.status_do(estado, "contrato") is not None, estado
    m = mundo_fixo()
    for user in (GILSON, CORRETOR_A):
        leg = m.get("/catalogo", user).json()["data"]["status"]
        assert [x["codigo"] for x in leg] == [c for c, _ in catalog.STATUS] and all(x["rotulo"] for x in leg)


def test_list_rows_carry_status_progress_value_and_phase_for_both_roles(mundo_metricas):
    m, ids = mundo_metricas["m"], mundo_metricas["ids"]
    por_id = lambda user: {i["processo_id"]: i for i in m.get("?situacao=todos&limit=100", user).json()["data"]}     # noqa: E731
    staff = por_id(GILSON)
    assert staff[ids["B"]]["status"] == {"codigo": "recusada", "rotulo": "Recusada"} and staff[ids["B"]]["progresso"] is None
    assert staff[ids["C"]]["status"]["codigo"] == "cancelada" and staff[ids["C"]]["progresso"]["feitas"] == 0
    assert staff[ids["E"]]["status"]["codigo"] == "nova" and staff[ids["E"]]["valor_proposto_centavos"] == 100_000_000
    assert staff[ids["A"]]["status"]["codigo"] == "concluida" and staff[ids["A"]]["fase"] == "encerrado" and staff[ids["A"]]["imovel"]["codigo"] == "AP001"
    d = staff[ids["D"]]
    assert d["status"]["codigo"] == d["etapa_principal"]["trilha"] and d["fase"] == "em_andamento"            # a running sale takes its stage's code
    prog = d["progresso"]
    assert prog["total"] == len(prog["etapas"]) > 0 and prog["feitas"] == sum(e["estado"] == "concluida" for e in prog["etapas"])
    assert all(set(e) == {"trilha", "rotulo", "estado"} for e in prog["etapas"])
    corr = por_id(CORRETOR_A)
    assert set(corr) == {ids["A"], ids["C"], ids["E"]}                                       # his own cases only
    for i in corr.values():
        assert i["status"]["codigo"] and "fase" in i and "valor_proposto_centavos" in i and "progresso" in i
        assert "comprador_nome" not in i and "corretor" not in i                           # the allow-list is intact
    assert corr[ids["A"]]["progresso"]["etapas"][0]["rotulo"] in {"Documentos", "Contrato", "Sinal", "Financiamento", "Escritura", "Registro", "Encerramento"}
    assert m.get(f"/{ids['D']}", GILSON).json()["data"]["status"]["codigo"] == d["status"]["codigo"]       # the ficha too


# --------------------------------------------------------------------------- access


def test_metricas_is_staff_only_and_refuses_strictly(mundo_metricas):
    m = mundo_metricas["m"]
    assert m.get("/metricas", GILSON).status_code == 200 and m.get("/metricas", MARINA).status_code == 200
    r = m.get("/metricas", CORRETOR_A)
    assert r.status_code == 403 and r.json()["code"] == "papel_insuficiente"
    assert m.get("/metricas?periodo=coisa", CORRETOR_A).status_code == 403            # the role is refused BEFORE the parameter is judged
    assert m.chamar("GET", "/metricas", GILSON, token=None).status_code == 401
    assert m.chamar("GET", "/metricas", GILSON, assertion=None).status_code == 401
    bad = m.get("/metricas?periodo=coisa", GILSON)
    assert bad.status_code == 422 and bad.json()["code"] == "filtro_invalido"


def test_the_metrics_never_carry_a_commission_or_financeiro_figure(mundo_metricas):
    texto = str(metricas_de(mundo_metricas["m"]))
    assert "comissao" not in texto and "liquido" not in texto and "imposto" not in texto


# --------------------------------------------------------------------------- the numbers (30d window: 8 Nov .. 7 Dec, Sao Paulo days)


def test_30d_resumo_and_the_day_boundary_of_sao_paulo(mundo_metricas):
    c = metricas_de(mundo_metricas["m"], "30d")
    assert c["periodo"] == {"chave": "30d", "de": "2026-11-08", "ate": "2026-12-07"} and c["anterior"] == {"de": "2026-10-09", "ate": "2026-11-07"}
    # received in the window: A B C D F (E is 23:30 of 7 Nov in Sao Paulo = 02:30 UTC of the 8th: the day is the LOCAL one, so OUT)
    assert r_(c, "propostas_recebidas") == {"valor": 5, "anterior": 1}
    assert r_(c, "propostas_aceitas")["valor"] == 3                                      # A, C (accepted, cancelled later), D (accepted, cancelled, reopened)
    assert r_(c, "taxa_aceite_bps")["valor"] == 6000 and r_(c, "taxa_aceite_bps")["anterior"] == 0
    assert r_(c, "valor_em_negociacao_centavos") == {"valor": 200_000_000, "anterior": 100_000_000}          # E + F now; E alone at the start of 8 Nov
    assert r_(c, "valor_em_vendas_centavos") == {"valor": 100_000_000, "anterior": 0}                      # only D runs (the reopened one)
    assert r_(c, "vendas_concluidas")["valor"] == 1 and r_(c, "valor_vendido_centavos") == {"valor": 100_000_000, "anterior": None}
    assert r_(c, "dias_ate_aceite_mediana") == {"valor": 2.0, "anterior": None}              # A 2d, C 2d, D 1d
    assert r_(c, "dias_ate_conclusao_mediana")["valor"] == 19.0                              # A: accepted 12 Nov, concluded 1 Dec
    assert r_(c, "rodadas_mediana")["valor"] == 1.0
    assert r_(c, "desconto_sobre_tabela_bps_mediana")["valor"] == 2000                   # A on 1.25M (20%), C on 1.0M (0), D on 1.25M (20%)


def test_funnel_is_a_cohort_and_each_case_counts_in_every_step_it_reached(mundo_metricas):
    f = {x["codigo"]: x for x in metricas_de(mundo_metricas["m"], "30d")["funil"]}
    assert list(f) == ["propostas", "em_negociacao", "aceitas", "contrato_assinado", "concluidas"]
    assert [f[k]["quantidade"] for k in f] == [5, 3, 3, 1, 1]
    assert f["propostas"]["valor_centavos"] == 500_000_000 and f["concluidas"]["valor_centavos"] == 100_000_000
    assert all(x["rotulo"] for x in f.values())


def test_open_cases_by_status_lines_losses_and_stalled(mundo_metricas):
    m, ids = mundo_metricas["m"], mundo_metricas["ids"]
    c = metricas_de(m, "30d")
    ps = {x["codigo"]: x for x in c["por_status"]}
    assert list(ps) == list(catalog.STATUS_ABERTOS)                                        # the legend of the open ones, zeros included
    assert ps["nova"]["quantidade"] == 2 and ps["nova"]["valor_centavos"] == 200_000_000
    assert sum(x["quantidade"] for x in ps.values()) == 3                               # E, F and the reopened D; the three closed ones are not here
    assert {x["codigo"]: x["quantidade"] for x in c["perdas"]} == {"recusada": 1, "desistida": 0, "preterida": 0, "cancelada": 1}   # C is lost; D was reopened
    assert [(x["processo_id"], x["dias_sem_movimento"]) for x in c["parados"]] == [(ids["E"], 30), (ids["F"], 29)]
    assert c["parados"][0]["comprador_nome"] == "Comprador E" and c["parados"][0]["status"]["codigo"] == "nova"
    assert c["parados"][0]["imovel_titulo"] == "Imovel AP006"


def test_months_stages_and_brokers(mundo_metricas):
    ids = mundo_metricas["ids"]
    c = metricas_de(mundo_metricas["m"], "30d")
    assert c["por_mes"] == [
        {"mes": "2026-11", "recebidas": 2, "aceitas": 1, "concluidas": 0, "valor_aceito_centavos": 100_000_000},
        {"mes": "2026-12", "recebidas": 3, "aceitas": 2, "concluidas": 1, "valor_aceito_centavos": 200_000_000}]
    assert sum(x["recebidas"] for x in c["por_mes"]) == r_(c, "propostas_recebidas")["valor"]
    assert sum(x["aceitas"] for x in c["por_mes"]) == r_(c, "propostas_aceitas")["valor"]
    et = {x["trilha"]: x for x in c["etapas"]}
    assert list(et)[0] == "proposta" and et["proposta"]["dias_mediana"] == 2.0 and et["proposta"]["em_andamento"] == 2        # E, F wait
    assert et["documentos"]["dias_mediana"] == 3.0 and et["contrato"]["dias_mediana"] == 8.0      # A: accepted 12 Nov; docs 15 Nov; contract signed 20 Nov
    assert et["documentos"]["em_andamento"] == 1 and et["sinal"]["dias_mediana"] == 0.0            # only D runs documentos; A's sinal events carry the acceptance day (the fixture dates only the named events)
    assert [x["user_id"] for x in c["corretores"]] == [CORRETOR_A, CORRETOR_B]                       # by value accepted
    a, b = c["corretores"]
    assert (a["propostas"], a["aceitas"], a["taxa_aceite_bps"], a["valor_aceito_centavos"], a["nome"]) == (2, 2, 10000, 200_000_000, "Corretor A")
    assert (b["propostas"], b["aceitas"], b["taxa_aceite_bps"], b["valor_aceito_centavos"]) == (3, 1, 3333, 100_000_000)
    assert ids["D"]                                                                              # (D is B's accepted one)


def test_the_other_periods(mundo_metricas):
    m = mundo_metricas["m"]
    t = metricas_de(m, "tudo")
    assert t["anterior"] is None and t["periodo"]["de"] == "2026-11-07" and r_(t, "propostas_recebidas") == {"valor": 6, "anterior": None}
    d90 = metricas_de(m)                                                                      # the default is 90d
    assert d90["periodo"] == {"chave": "90d", "de": "2026-09-09", "ate": "2026-12-07"} and r_(d90, "propostas_recebidas")["valor"] == 6
    a12 = metricas_de(m, "12m")
    assert a12["periodo"]["de"] == "2026-01-01" and a12["anterior"] == {"de": "2025-01-01", "ate": "2025-12-31"}
    assert len(a12["por_mes"]) == 12 and r_(a12, "propostas_recebidas") == {"valor": 6, "anterior": None}      # nothing existed in 2025: unknown, not 0


def test_an_empty_org_answers_null_never_zero_and_never_divides_by_zero():
    m = mundo_fixo()
    c = metricas_de(m, "30d")
    assert all(v == {"valor": None, "anterior": None} for v in c["resumo"].values()), c["resumo"]
    assert [x["quantidade"] for x in c["funil"]] == [0] * 5 and c["corretores"] == [] and c["parados"] == []
    assert all(x["quantidade"] == 0 for x in c["por_status"]) and all(x["quantidade"] == 0 for x in c["perdas"])
    assert len(c["por_mes"]) == 2 and all(x["dias_mediana"] is None for x in c["etapas"])
    assert c["meta"] == {"casos_analisados": 0, "teto": metricas.TETO_CASOS, "truncado": False, "gerado_em": AGORA.isoformat()}
    assert metricas_de(m, "tudo")["periodo"] == {"chave": "tudo", "de": "2026-12-07", "ate": "2026-12-07"}


def test_a_case_with_no_accepted_value_does_not_break_the_medians():
    m = mundo_fixo()
    m.registrar(CORRETOR_A, imovel_codigo="AP001")
    c = metricas_de(m, "30d")
    assert r_(c, "propostas_recebidas")["valor"] == 1 and r_(c, "taxa_aceite_bps")["valor"] == 0
    assert r_(c, "dias_ate_aceite_mediana")["valor"] is None and r_(c, "desconto_sobre_tabela_bps_mediana")["valor"] is None


# --------------------------------------------------------------------------- bounded reads, and the ceiling is never silent


def test_the_call_count_is_constant_whatever_the_number_of_cases():
    def chamadas(n: int) -> Counter:
        m = mundo_fixo()
        for i in range(n):
            pid = m.registrar(CORRETOR_A if i % 2 else CORRETOR_B, imovel_codigo="AP001" if i % 2 else "AP002", comprador_nome=f"Comprador {i}")
            if i % 3 == 0:
                m.ok(pid, "proposta_recusada", {"motivo": "x"})
        c = _contar(m)
        assert m.get("/metricas", GILSON).status_code == 200
        return Counter(c)

    c1, c2 = chamadas(3), chamadas(24)
    assert sum(c1.values()) == sum(c2.values()), (dict(c1), dict(c2))
    assert c2["store.load"] == 0 and c2["repo.ler_imovel"] == 0 and c2["repo.carregar_streams"] == 1 and c2["repo.listar_indice_metricas"] == 1
    assert sum(c2.values()) <= 8, dict(c2)


def test_past_the_ceiling_the_answer_says_it_is_truncated_and_keeps_the_newest():
    m = mundo_fixo()
    m.servico.teto_metricas = 3
    ids = [m.registrar(CORRETOR_A, imovel_codigo="AP001", comprador_nome=f"Comprador {i}") for i in range(5)]
    c = metricas_de(m, "30d")
    assert c["meta"]["truncado"] is True and c["meta"]["casos_analisados"] == 3 and c["meta"]["teto"] == 3 and ids
    m.servico.teto_metricas = 5
    assert metricas_de(m, "30d")["meta"] == {"casos_analisados": 5, "teto": 5, "truncado": False, "gerado_em": AGORA.isoformat()}


def test_the_supabase_index_read_pages_filters_closed_old_cases_and_flags_the_overflow():
    paginas: list[tuple[int, int]] = []
    filtros: list[str] = []
    linhas = [{"processo_id": f"00000000-0000-4000-8000-{n:012d}", "org_id": ORG} for n in range(7)]

    class Q:
        def select(self, *_): return self
        def eq(self, *_): return self
        def or_(self, f): filtros.append(f); return self
        def order(self, *_, **__): return self
        def range(self, a, b): paginas.append((a, b)); self.a, self.b = a, b; return self
        def execute(self): return type("R", (), {"data": linhas[self.a:self.b + 1]})()

    class Client:
        def table(self, _): return Q()

    repo = SupabaseProcessoRepo(Client())
    rows, truncado = repo.listar_indice_metricas(ORG, desde="2026-10-09T00:00:00-03:00", teto=5)
    assert len(rows) == 5 and truncado is True and paginas == [(0, 999)]                      # one page of 1 000, never one read per case
    assert filtros == ['terminal.eq.false,atualizado_em.gte."2026-10-09T00:00:00-03:00"']        # open ones always, closed ones only if they moved
    rows, truncado = repo.listar_indice_metricas(ORG, desde=None, teto=7)
    assert len(rows) == 7 and truncado is False and len(filtros) == 1                       # no `desde` (tudo): no filter at all


def test_estado_em_reads_the_state_at_the_start_of_a_day(mundo_metricas):
    m, ids = mundo_metricas["m"], mundo_metricas["ids"]
    from datetime import date
    d = m.servico.carregar(ORG, ids["D"])
    assert metricas.estado_em(d, None)[0] == "em_andamento"                                  # reopened: running again
    assert metricas.estado_em(d, date(2026, 12, 5))[0] == "cancelado"                        # at the start of 5 Dec it had been cancelled the day before
    assert metricas.estado_em(d, date(2026, 12, 3))[0] == "em_negociacao"                    # accepted ON the 3rd: not yet at its start
    assert metricas.estado_em(d, date(2026, 12, 2)) == (None, None)


# --------------------------------------------------------------------------- default order, status/pessoa filters, facets, "definir responsavel e prazo"

JOSI_ = "33333333-3333-4333-8333-333333333333"


def mundo_de_ordem() -> dict[str, Any]:
    relogio = [AGORA]
    m = Mundo(clock=lambda: relogio[0])
    prazo = lambda pid, quem, dia: m.ok(pid, "proxima_acao_definida", {"trilha": "proposta", "responsavel_user_id": quem, "prazo": dia, "texto": "Ligar"})   # noqa: E731
    ids: dict[str, str] = {k: m.registrar(CORRETOR_A, imovel_codigo="AP001", comprador_nome=f"Comprador {k}") for k in ("A1", "A2", "A3", "A4", "A5", "A6")}
    prazo(ids["A1"], MARINA, "2026-12-12")
    prazo(ids["A2"], JOSI_, "2026-12-08")
    prazo(ids["A5"], JOSI_, "2026-12-08")                       # same deadline as A2 but moved later: it comes first
    m.ok(ids["A3"], "proxima_acao_removida", {"trilha": "proposta"})        # A3: no deadline (registering a case sets one for the dono)
    m.ok(ids["A4"], "proposta_recusada", {"motivo": "x"})
    m.ok(ids["A6"], "proposta_recusada", {"motivo": "y"})        # ended after A4: it comes first among the ended
    relogio[0] = AGORA + timedelta(days=3)                      # 10 Dec: A2/A5 are now overdue
    return {"m": m, "ids": ids}


def _ids(m: Mundo, q: str, user: str = GILSON) -> list[str]:
    r = m.get(q, user)
    assert r.status_code == 200, r.text
    return [i["processo_id"] for i in r.json()["data"]]


def test_default_order_overdue_first_then_no_deadline_then_ended_across_pages():
    w = mundo_de_ordem()
    m, i = w["m"], w["ids"]
    esperado = [i["A5"], i["A2"], i["A1"], i["A3"], i["A6"], i["A4"]]
    assert _ids(m, "?situacao=todos&limit=100") == esperado
    paginas, cursor = [], ""
    while True:
        r = m.get(f"?situacao=todos&limit=2{cursor}").json()
        paginas.append([x["processo_id"] for x in r["data"]])
        assert r["total"] == 6
        if not r["meta"]["proximo_cursor"]:
            break
        cursor = "&cursor=" + r["meta"]["proximo_cursor"]
    assert paginas == [esperado[0:2], esperado[2:4], esperado[4:6]]
    assert _ids(m, "?limit=100") == esperado[:4]                  # the default list still hides the ended ones
    assert [x["agora"]["prazo"] for x in m.get("?situacao=todos").json()["data"]][:3] == ["2026-12-08", "2026-12-08", "2026-12-12"]


def test_filters_by_status_and_pessoa_combine_before_paging_and_facets_leave_their_own_filter_out():
    w = mundo_de_ordem()
    m, i = w["m"], w["ids"]
    r = m.get(f"?situacao=todos&limit=1&pessoa={JOSI_}").json()
    assert r["total"] == 2 and len(r["data"]) == 1 and r["meta"]["proximo_cursor"]            # the total is the filtered one, not the page's
    assert {x["processo_id"] for x in m.get(f"?situacao=todos&pessoa={JOSI_}").json()["data"]} == {i["A2"], i["A5"]}
    assert _ids(m, f"?situacao=todos&pessoa={CORRETOR_A}") == [i["A3"]]                       # an open case with no next action -> its corretor
    assert _ids(m, f"?situacao=todos&pessoa={GILSON}") == [i["A6"], i["A4"]]                  # every ended case -> the post-sale responsible
    assert _ids(m, "?situacao=todos&status=recusada") == [i["A6"], i["A4"]]
    assert _ids(m, "?situacao=todos&status=recusada,desistida") == [i["A6"], i["A4"]]
    assert _ids(m, f"?situacao=todos&status=nova&pessoa={MARINA}") == [i["A1"]]
    sem = m.get("?situacao=todos").json()["facetas"]
    assert [(x["codigo"], x["quantidade"]) for x in sem["status"]] == [("nova", 4), ("recusada", 2)]
    assert {x["user_id"]: x["quantidade"] for x in sem["pessoas"]} == {JOSI_: 2, MARINA: 1, CORRETOR_A: 1, GILSON: 2} and sem["pessoas"][0]["quantidade"] == 2
    assert {x["user_id"]: x["nome"] for x in sem["pessoas"]}[JOSI_] == "Josi"
    por_status = m.get("?situacao=todos&status=recusada").json()["facetas"]
    assert [(x["codigo"], x["quantidade"]) for x in por_status["status"]] == [("nova", 4), ("recusada", 2)]     # its own filter is not applied to it
    assert {x["user_id"]: x["quantidade"] for x in por_status["pessoas"]} == {GILSON: 2}                  # the other one is
    por_pessoa = m.get(f"?situacao=todos&pessoa={JOSI_}").json()["facetas"]
    assert [(x["codigo"], x["quantidade"]) for x in por_pessoa["status"]] == [("nova", 2)]
    assert {x["user_id"]: x["quantidade"] for x in por_pessoa["pessoas"]} == {JOSI_: 2, MARINA: 1, CORRETOR_A: 1, GILSON: 2}


def test_bad_filters_and_the_corretor_has_no_pessoa_filter_or_facet():
    w = mundo_de_ordem()
    m = w["m"]
    for q in ("?status=nao_existe", "?status=nova,nao_existe", "?status=", "?pessoa=nao-e-uuid"):
        r = m.get(q)
        assert r.status_code == 422 and r.json()["code"] == "filtro_invalido", q
    r = m.get(f"?pessoa={JOSI_}", CORRETOR_A)
    assert r.status_code == 422 and r.json()["code"] == "filtro_invalido"
    f = m.get("?situacao=todos&status=nova", CORRETOR_A).json()
    assert "pessoas" not in f["facetas"] and [x["codigo"] for x in f["facetas"]["status"]] == ["nova", "recusada"] and f["total"] == 4


def mundo_com_responsavel_e_prazo(vazio: bool = False) -> Mundo:
    """An org with the default responsible configured (and, unless `vazio`, nothing else): the golden of an empty dashboard."""
    return mundo_com_responsavel()


def mundo_com_responsavel() -> Mundo:
    m = mundo_fixo()
    m.repo.permissoes[(ORG, MARINA)] = {"minuta.aprovar", "processos.responsavel"}
    return m


def test_staff_sets_only_the_deadline_after_the_acceptance_and_the_responsible_is_the_orgs():
    m = mundo_com_responsavel()
    pid = m.processo_em_andamento(imovel_codigo="AP001")
    f = m.get(f"/{pid}", GILSON).json()["data"]
    assert f["pode"]["definir_responsavel_prazo"] is True and f["agora"]["com_quem"]["user_id"] == MARINA
    corpo = {"trilha": f["etapa_principal"]["trilha"], "prazo": "2026-12-09"}
    assert m.comando(pid, "proxima_acao_definida", corpo, CORRETOR_A).status_code == 403
    com_resp = m.comando(pid, "proxima_acao_definida", {**corpo, "responsavel_user_id": JOSI_})
    assert com_resp.status_code == 422 and com_resp.json()["chave"] == "responsavel_user_id"
    m.ok(pid, "proxima_acao_definida", corpo)
    item = m.get("").json()["data"][0]
    assert item["agora"]["prazo"] == "2026-12-09" and item["agora"]["com_quem"]["user_id"] == MARINA == item["com_quem"]["user_id"]
    assert item["proxima_acao"]["responsavel"]["user_id"] == MARINA and item["proxima_acao"]["prazo"] == "2026-12-09"
    m.ok(pid, "processo_cancelado", {"motivo": "x"})
    assert m.get(f"/{pid}", GILSON).json()["data"]["pode"]["definir_responsavel_prazo"] is False
    assert m.comando(pid, "proxima_acao_definida", corpo).status_code == 409


def test_a_missing_or_invalid_setting_is_loud_and_no_case_is_left_without_a_person():
    m = mundo_fixo()
    pid = m.processo_em_andamento(imovel_codigo="AP001")
    assert m.get("/configuracao").json()["data"]["validos"] is True and m.get("").json()["meta"]["responsaveis_validos"] is True
    assert m.get("/configuracao", CORRETOR_A).status_code == 403
    m.repo.permissoes[(ORG, MARINA)].discard("processos.responsavel")                      # nobody is the default responsible any more
    cfg = m.get("/configuracao").json()["data"]
    assert cfg["validos"] is False and cfg["responsavel_padrao"]["problema"] == "nao_configurado" and cfg["responsavel_pos_venda"]["problema"] is None
    r = m.get("").json()
    assert r["meta"]["responsaveis_validos"] is False and r["data"][0]["com_quem"]["user_id"] == GILSON      # never null: the chain ends in the post-sale one
    outro = m.registrar(CORRETOR_A, imovel_codigo="AP002")
    r = m.comando(outro, "proposta_aceita", {"modalidade": "financiado", "composicao": None})
    assert r.status_code == 409 and r.json()["code"] == "responsaveis_nao_configurados" and r.json()["faltando"] == ["responsavel_padrao"]
    m.repo.permissoes[(ORG, MARINA)] = {"processos.responsavel"}
    m.repo.permissoes[(ORG, JOSI_)] = {"processos.responsavel"}                          # two holders: ambiguous, never a silent pick
    assert m.get("/configuracao").json()["data"]["responsavel_padrao"]["problema"] == "mais_de_um_titular"
    m.repo.permissoes.pop((ORG, JOSI_), None)
    m.identidade.orgs[ORG][MARINA]["ativo"] = False                                      # she left: the sale falls through to the post-sale responsible
    assert m.get("/configuracao").json()["data"]["responsavel_padrao"]["problema"] == "inativo"
    assert m.get(f"/{pid}", GILSON).json()["data"]["agora"]["com_quem"]["user_id"] == GILSON
    m.repo.permissoes[(ORG, GILSON)] = set()                                           # no post-sale responsible: ending a case is refused
    r = m.comando(outro, "proposta_recusada", {"motivo": "x"})
    assert r.status_code == 409 and r.json()["faltando"] == ["responsavel_pos_venda"]


def test_the_key_handover_belongs_to_the_corretor_then_it_returns_to_the_default():
    from app.modules.processos import domain
    from app.modules.processos.domain import Processo, TrilhaEstado
    from noctusai_lib.domain.real_estate import processo_venda as pack

    from app.modules.processos.domain import EventoVisto

    def sale(estado_encerramento: str, *, chaves: bool = False, nota: bool = False) -> Processo:
        p = Processo(id="p", org_id=ORG, versao=3, estado="em_andamento", corretor_user_id=CORRETOR_A, padrao=MARINA, pos_venda=GILSON)
        for flag, tipo in ((chaves, "chaves_entregues"), (nota, "nota_fiscal_emitida")):
            if flag:
                p.eventos.append(EventoVisto(len(p.eventos) + 1, tipo, "2026-12-01T12:00:00+00:00", None, "user", {}))
        for t in pack.TRILHAS:
            if t.chave == "encerramento":
                p.trilhas[t.chave] = TrilhaEstado(t.chave, estado_encerramento)
            elif t.chave in ("documentos", "contrato", "sinal"):
                p.trilhas[t.chave] = TrilhaEstado(t.chave, sorted(t.estados_finais)[0])
        return p

    assert domain.etapa_principal(sale("vendedor_pago"))["trilha"] == "encerramento"
    for sub, quem in (("pagamento_aguardando_liberacao", MARINA), ("vendedor_pago", CORRETOR_A), ("chaves_agendadas", CORRETOR_A)):
        assert domain.responsavel_atual(sale(sub)) == quem, sub
    for sub in ("chaves_entregues", "nota_fiscal_a_emitir"):                                 # keys delivered, invoice pending: back to the default responsible
        assert domain.responsavel_atual(sale(sub, chaves=True)) == MARINA, sub
    assert domain.responsavel_atual(sale("nota_fiscal_emitida", chaves=True, nota=True)) == GILSON      # invoice issued after the keys: post-sale
    assert domain.responsavel_atual(sale("nota_fiscal_emitida", chaves=True, nota=True)) == GILSON
    assert domain.responsavel_atual(sale("nota_fiscal_emitida", nota=True)) == MARINA                     # invoice BEFORE the keys: the default responsible until the handover...
    assert domain.responsavel_atual(sale("vendedor_pago", nota=True)) == CORRETOR_A                       # ...the handover is the corretor's...
    assert domain.responsavel_atual(sale("chaves_entregues", chaves=True, nota=True)) == GILSON            # ...then the post-sale responsible
    assert domain.responsavel_atual(replace(sale("vendedor_pago"), ativos=frozenset({MARINA, GILSON}))) == GILSON      # the corretor left: post-sale
    assert domain.responsavel_atual(replace(sale("chaves_entregues", chaves=True, nota=True), pos_venda=None)) is None   # misconfigured: None (the commands refuse it)
    assert domain.responsavel_atual(Processo(id="x", org_id=ORG, versao=1, estado="recusada", padrao=MARINA)) is None


def _ate_aguardar_aprovacao(m: Mundo, imovel: str = "AP001", user: str = GILSON) -> tuple[str, Jornada]:
    pid = m.processo_em_andamento(imovel_codigo=imovel)
    j = Jornada(m, pid)
    while m.servico.carregar(ORG, pid).trilhas["contrato"].estado != "aguardando_aprovacao":
        assert j.um_passo_feliz(user) is not None
    return pid, j


def test_minhas_tarefas_is_the_viewer_current_step_and_a_contract_awaiting_approval_goes_to_every_approver():
    m = mundo_com_responsavel()                                  # the default responsible who also holds `minuta.aprovar`; the dono approves too
    pid = m.processo_em_andamento(imovel_codigo="AP001")
    j = Jornada(m, pid)
    comigo = lambda user: _ids(m, "?filtro=comigo", user)                            # noqa: E731
    assert comigo(MARINA) == [pid] and comigo(GILSON) == [] and comigo(JOSI_) == []          # the step is the default responsible's own
    while m.servico.carregar(ORG, pid).trilhas["contrato"].estado != "aguardando_aprovacao":
        assert j.um_passo_feliz() is not None
    assert comigo(GILSON) == [pid] and comigo(MARINA) == [pid] and comigo(JOSI_) == []      # either approver sees it; a plain admin does not
    assert m.get("?filtro=comigo", GILSON).json()["total"] == 1 and m.get("", MARINA).json()["meta"]["contadores"]["comigo"] == 1
    m.repo.permissoes[(ORG, MARINA)] = {"processos.responsavel"}                          # revoked: not an approver, still the responsible
    assert comigo(MARINA) == [] and comigo(GILSON) == [pid]
    assert m.get(f"/{pid}", GILSON).json()["data"]["agora"]["com_quem"]["user_id"] == MARINA     # who the case is with never changes


def test_an_admin_with_minuta_aprovar_approves_with_aal2_but_never_sees_financeiro_and_revocation_takes_it_back():
    m = mundo_com_responsavel()
    pid, j = _ate_aguardar_aprovacao(m)
    sem_aal2 = m.post(f"/{pid}/comandos/minuta_aprovada", {"expected_version": m.servico.carregar(ORG, pid).versao}, MARINA)
    assert sem_aal2.status_code == 403 and sem_aal2.json()["code"] == "aal2_obrigatorio"       # AAL2 stays: the grant alone is not enough
    assert m.get(f"/{pid}/financeiro", MARINA).status_code == 403                                # not `processos.dono`: no financeiro
    assert m.get("/financeiro/aliquota", MARINA).status_code == 403
    r = j.enviar("minuta_aprovada", MARINA, trilha="contrato")
    assert r.status_code == 200, r.text
    assert m.servico.carregar(ORG, pid).trilhas["contrato"].estado == "aprovado"
    assert m.get(f"/{pid}/financeiro", MARINA).status_code == 403
    # revocation: a second sale awaiting approval -> the revoked approver neither gets the task nor can approve
    m.repo.permissoes[(ORG, MARINA)] = {"processos.responsavel"}
    pid2, j2 = _ate_aguardar_aprovacao(m, "AP002")
    tarefas = _ids(m, "?filtro=comigo", MARINA)
    assert pid2 not in tarefas and tarefas == [pid]             # the first sale's next step is hers as the responsible; the contract she cannot approve is not
    r = m.post(f"/{pid2}/comandos/minuta_aprovada", {"expected_version": m.servico.carregar(ORG, pid2).versao}, MARINA, aal2=True)
    assert r.status_code == 403 and r.json()["code"] == "papel_insuficiente"
    assert all(i["comando"] != "minuta_aprovada" for i in j2.passos(MARINA))


def test_every_approver_is_told_a_contract_waits_for_approval():
    m = mundo_com_responsavel()
    _ate_aguardar_aprovacao(m, user=JOSI_)                      # sent by a plain admin: the sender is never told about his own action
    quem = {e["destinatario_user_id"] for e in m.repo.envios if e["chave"] == "minuta_enviada"}
    assert {GILSON, MARINA} <= quem and JOSI_ not in quem


def test_stage_first_then_deadline_then_no_deadline_across_a_page_boundary():
    m = mundo_com_responsavel()
    nova_sem_prazo = m.registrar(CORRETOR_A, imovel_codigo="AP001")
    m.ok(nova_sem_prazo, "proxima_acao_removida", {"trilha": "proposta"})        # registering sets a next action for the dono: take it away
    nova_com_prazo = m.registrar(CORRETOR_A, imovel_codigo="AP001")
    m.ok(nova_com_prazo, "proxima_acao_definida", {"trilha": "proposta", "responsavel_user_id": JOSI_, "prazo": "2026-12-30", "texto": "Ligar"})
    avaliando = m.registrar(CORRETOR_A, imovel_codigo="AP001")
    m.ok(avaliando, "proposta_avaliacao_iniciada")
    venda = m.processo_em_andamento(imovel_codigo="AP002")
    m.ok(venda, "proxima_acao_definida", {"trilha": m.get(f"/{venda}").json()["data"]["etapa_principal"]["trilha"], "prazo": "2026-12-08"})
    recusada = m.registrar(CORRETOR_A, imovel_codigo="AP001")
    m.ok(recusada, "proposta_recusada", {"motivo": "x"})
    # nova (with deadline first), nova (none), em_avaliacao, then the running sale (its stage heading comes after), ended last
    esperado = [nova_com_prazo, nova_sem_prazo, avaliando, venda, recusada]
    assert _ids(m, "?situacao=todos&limit=100") == esperado
    vistos, cursor = [], ""
    while True:
        r = m.get(f"?situacao=todos&limit=2{cursor}").json()
        vistos += [(x["processo_id"], x["status"]["codigo"]) for x in r["data"]]
        if not r["meta"]["proximo_cursor"]:
            break
        cursor = "&cursor=" + r["meta"]["proximo_cursor"]
    assert [v[0] for v in vistos] == esperado
    codigos = [v[1] for v in vistos]
    assert codigos[:3] == ["nova", "nova", "em_avaliacao"] and codigos[-1] == "recusada" and codigos[3] in catalog.STATUS_ABERTOS[5:]
    assert [c for c in codigos if c in catalog.STATUS_ABERTOS] == sorted((c for c in codigos if c in catalog.STATUS_ABERTOS), key=catalog.STATUS_ABERTOS.index)


# --------------------------------------------------------------------------- NO ORPHAN CASE: every status, every step


def _casos_de_todos_os_estados():
    """A case in EVERY process state and, for a running sale, in EVERY sub-state of EVERY track (keys done or not), with the corretor active or
    not. A new state of the pack or a new status lands here by itself (the walk reads the pack), so one without a responsible fails."""
    from app.modules.processos import domain
    from app.modules.processos.domain import EventoVisto, Processo, TrilhaEstado
    from noctusai_lib.domain.real_estate import processo_venda as pack

    pessoas = {"corretor": CORRETOR_A, "padrao": MARINA, "pos": GILSON}
    for corretor_ativo in (True, False):
        ativos = frozenset({MARINA, GILSON} | ({CORRETOR_A} if corretor_ativo else set()))
        base = dict(id="p", org_id=ORG, versao=3, corretor_user_id=CORRETOR_A, padrao=MARINA, pos_venda=GILSON, ativos=ativos)
        for estado in catalog._FASE_DO_ESTADO:
            if estado != "em_andamento":
                p = Processo(estado=estado, **base)
                yield f"{estado}/corretor_ativo={corretor_ativo}", p
        for t in pack.TRILHAS:
            for sub in t.machine.states:
                for chaves, nota in ((False, False), (True, False), (False, True), (True, True)):
                    p = Processo(estado="em_andamento", **base)
                    for o in pack.TRILHAS:
                        p.trilhas[o.chave] = TrilhaEstado(o.chave, o.estado_inicial if o.chave == t.chave else sorted(o.estados_finais)[0])
                    p.trilhas[t.chave].estado = sub
                    for flag, tipo in ((chaves, "chaves_entregues"), (nota, "nota_fiscal_emitida")):
                        if flag:
                            p.eventos.append(EventoVisto(len(p.eventos) + 1, tipo, "2026-12-01T12:00:00+00:00", None, "user", {}))
                    yield f"em_andamento/{t.chave}/{sub}/chaves={chaves}/nota={nota}/corretor_ativo={corretor_ativo}", p
    assert domain


CASOS = list(_casos_de_todos_os_estados())


@pytest.mark.parametrize("nome,p", CASOS, ids=[n for n, _ in CASOS])
def test_every_case_in_every_status_and_step_has_an_active_responsible(nome, p):
    from app.modules.processos import domain, views
    quem = domain.responsavel_atual(p)
    assert quem is not None and quem in p.ativos, nome
    assert views.status_do(p) is not None, nome                                            # and it has a status of the closed enum


def test_the_walk_reaches_every_status_so_a_new_one_cannot_hide():
    from app.modules.processos import views
    vistos = {views.status_do(p)["codigo"] for _, p in CASOS}
    assert vistos == {c for c, _ in catalog.STATUS}, set(c for c, _ in catalog.STATUS) ^ vistos


def test_ended_and_reopened_cases_belong_to_the_post_sale_responsible_in_every_surface():
    m = mundo_fixo()
    recusada = m.registrar(CORRETOR_A, imovel_codigo="AP001")
    m.ok(recusada, "proposta_recusada", {"motivo": "x"})
    venda = m.processo_em_andamento(imovel_codigo="AP002")
    m.ok(venda, "processo_cancelado", {"motivo": "y"})
    rows = {i["processo_id"]: i for i in m.get("?situacao=todos").json()["data"]}
    for pid in (recusada, venda):
        assert rows[pid]["com_quem"]["user_id"] == GILSON and rows[pid]["agora"]["com_quem"]["user_id"] == GILSON and rows[pid]["agora"]["prazo"] is None
        assert m.get(f"/{pid}", GILSON).json()["data"]["agora"]["com_quem"]["user_id"] == GILSON
    assert {i["processo_id"] for i in m.get(f"?situacao=todos&pessoa={GILSON}").json()["data"]} == {recusada, venda}
    fac = m.get("?situacao=todos").json()["facetas"]["pessoas"]
    assert [(x["user_id"], x["quantidade"]) for x in fac] == [(GILSON, 2)]
    assert _ids(m, "?situacao=todos&filtro=comigo", GILSON) == [] and m.get("?situacao=todos").json()["meta"]["contadores"]["comigo"] == 0   # not "to do"
    m.ok(venda, "processo_reaberto", {"motivo": "voltou"})                              # reopening restores the normal rule
    assert m.get(f"/{venda}", GILSON).json()["data"]["agora"]["com_quem"]["user_id"] == MARINA


def test_migration_rev8_check_lists_exactly_the_capabilities_the_module_writes():
    """Pins the vocabulary-only CHECK widened by 405 to the code constants (the guard-probe allowlist leans on this)."""
    import re
    from pathlib import Path
    from noctusai_lib.testing.migrations import migration_sql
    from app.modules.processos import domain, identidade
    sql = migration_sql(Path(__file__).resolve().parents[3], "processo_rev8_responsavel_padrao")
    m = re.search(r"CHECK \(permissao IN \(([^)]*)\)\)", sql)
    assert m, "the migration must re-create the permissao CHECK"
    valores = set(re.findall(r"'([^']+)'", m.group(1)))
    assert valores == set(identidade.CAPACIDADES) | domain.GRANTS_DE_CONFIGURACAO


# --------------------------------------------------------------------------- per-person deadline buckets (`prazos_das_pessoas`)


def test_the_deadline_buckets_per_person_cover_every_open_case_and_match_the_lists_own_counters():
    relogio = [AGORA]
    m = Mundo(clock=lambda: relogio[0])
    prazo = lambda pid, quem, dia: m.ok(pid, "proxima_acao_definida", {"trilha": "proposta", "responsavel_user_id": quem, "prazo": dia, "texto": "Ligar"})   # noqa: E731
    atrasado, hoje, proximo, depois, sem, encerrado = (m.registrar(CORRETOR_A, imovel_codigo="AP001", comprador_nome=f"C{i}") for i in range(6))
    prazo(atrasado, MARINA, "2026-12-08")
    prazo(hoje, MARINA, "2026-12-10")
    prazo(proximo, JOSI_, "2026-12-17")                            # 7 days after the 10th: still "proximos"
    prazo(depois, JOSI_, "2026-12-30")
    m.ok(sem, "proxima_acao_removida", {"trilha": "proposta"})
    m.ok(encerrado, "proposta_recusada", {"motivo": "x"})
    relogio[0] = AGORA + timedelta(days=3)                          # 10 Dec in Sao Paulo
    linhas = metricas_de(m)["prazos_das_pessoas"]
    por = {x["user_id"]: x for x in linhas}
    chaves = ("atrasados", "hoje", "proximos", "depois", "sem_prazo", "total")
    assert {k: por[MARINA][k] for k in chaves} == dict(atrasados=1, hoje=1, proximos=0, depois=0, sem_prazo=0, total=2)
    assert {k: por[JOSI_][k] for k in chaves} == dict(atrasados=0, hoje=0, proximos=1, depois=1, sem_prazo=0, total=2)
    assert sum(x["sem_prazo"] for x in linhas) == 1                  # the case with no deadline sits with whoever is responsible for it
    assert all(x["nome"] for x in linhas)
    assert all(x["total"] == sum(x[k] for k in chaves[:-1]) for x in linhas)
    # the ended case belongs to nobody's table; the table equals the open cases, and the list's counters agree
    assert sum(x["total"] for x in linhas) == 5
    lista = m.get("?situacao=todos").json()
    assert sum(x["atrasados"] for x in linhas) == lista["meta"]["contadores"]["atrasados"] == 1
    abertas = m.get("?situacao=abertos").json()
    assert sum(x["total"] for x in linhas) == abertas["total"]
    assert {x["user_id"]: x["quantidade"] for x in abertas["facetas"]["pessoas"]} == {x["user_id"]: x["total"] for x in linhas}


def test_the_deadline_table_is_org_wide_not_a_page_and_costs_no_extra_store_call():
    def chamadas(n: int) -> Counter:
        m = mundo_fixo()
        for _ in range(n):
            m.registrar(CORRETOR_A, imovel_codigo="AP001")
        c = _contar(m)
        assert sum(x["total"] for x in metricas_de(m)["prazos_das_pessoas"]) == n
        return Counter(c)
    assert sum(chamadas(3).values()) == sum(chamadas(12).values())


# --------------------------------------------------------------------------- the proposal's bank on the corretor's status view


def test_the_corretor_sees_the_proposals_bank_on_his_own_case_only_and_cash_has_none():
    m = mundo_fixo()
    financiado = m.registrar(CORRETOR_A, imovel_codigo="AP001", composicao=composicao_financiada(banco="outro", banco_texto="Banco Pequeno S.A."))
    caixa = m.registrar(CORRETOR_A, imovel_codigo="AP003", composicao=composicao_financiada())
    a_vista = m.registrar(CORRETOR_A, imovel_codigo="AP004", forma="a_vista", composicao=composicao_a_vista())
    s = m.get(f"/{financiado}/status", CORRETOR_A).json()["data"]
    assert s["propostas"][0]["banco"] == "outro" and s["propostas"][0]["banco_texto"] == "Banco Pequeno S.A."
    assert s["valores"]["banco"] == "outro" and s["valores"]["banco_texto"] == "Banco Pequeno S.A."
    s = m.get(f"/{caixa}/status", CORRETOR_A).json()["data"]
    assert s["propostas"][0]["banco"] == "caixa" and "banco_texto" not in s["propostas"][0] and "banco_texto" not in s["valores"]
    s = m.get(f"/{a_vista}/status", CORRETOR_A).json()["data"]
    assert "banco" not in s["propostas"][0] and "banco_texto" not in s["propostas"][0] and "banco" not in s["valores"]
    # another corretor, on a case that is not his: nothing, no oracle
    r = m.get(f"/{financiado}/status", CORRETOR_B)
    assert r.status_code == 403 and r.json()["code"] == "sem_acesso"
    assert "Banco Pequeno" not in r.text
    lista = m.get("", CORRETOR_B).json()
    assert "Banco Pequeno" not in str(lista) and lista["total"] == 0


def test_the_banks_text_follows_the_offer_through_counter_offers_and_the_acceptance():
    m = mundo_fixo()
    pid = m.registrar(CORRETOR_A, imovel_codigo="AP001", composicao=composicao_financiada(banco="outro", banco_texto="Banco Um"))
    m.ok(pid, "proposta_avaliacao_iniciada")
    m.ok(pid, "proposta_avaliada")
    m.ok(pid, "contraproposta_do_vendedor_registrada", {"lado": "vendedor", "forma": "financiado", "composicao": composicao_financiada(banco="outro", banco_texto="Banco Dois")})
    s = m.get(f"/{pid}/status", CORRETOR_A).json()["data"]
    assert [p["banco_texto"] for p in s["propostas"]] == ["Banco Um", "Banco Dois"] and s["valores"]["banco_texto"] == "Banco Dois"
    m.ok(pid, "proposta_aceita", {"modalidade": "financiado", "composicao": composicao_financiada(banco="outro", banco_texto="Banco Tres")})
    assert m.get(f"/{pid}/status", CORRETOR_A).json()["data"]["valores"]["banco_texto"] == "Banco Tres"


def test_staff_read_the_banks_name_inside_every_composition_and_the_accepted_one():
    m = mundo_fixo()
    pid = m.registrar(CORRETOR_A, imovel_codigo="AP001", composicao=composicao_financiada(banco="outro", banco_texto="Banco Um"))
    m.ok(pid, "proposta_avaliacao_iniciada")
    m.ok(pid, "proposta_avaliada")
    m.ok(pid, "contraproposta_do_vendedor_registrada", {"lado": "vendedor", "forma": "financiado", "composicao": composicao_financiada(banco="outro", banco_texto="Banco Dois")})
    caixa = m.registrar(CORRETOR_B, imovel_codigo="AP003", composicao=composicao_financiada())
    for quem in (GILSON, MARINA):
        f = m.get(f"/{pid}", quem).json()["data"]["proposta"]
        assert [r["composicao"]["banco_texto"] for r in f["rodadas"]] == ["Banco Um", "Banco Dois"] and f["ultima"]["composicao"]["banco_texto"] == "Banco Dois"
        assert [r["composicao"]["banco_texto"] for r in m.get(f"/{pid}/propostas", quem).json()["data"]] == ["Banco Um", "Banco Dois"]
    m.ok(pid, "proposta_aceita", {"modalidade": "financiado", "composicao": composicao_financiada(banco="outro", banco_texto="Banco Tres")})
    assert m.get(f"/{pid}").json()["data"]["proposta"]["composicao_aceita"]["banco_texto"] == "Banco Tres"
    assert "banco_texto" not in m.get(f"/{caixa}").json()["data"]["proposta"]["ultima"]["composicao"]
