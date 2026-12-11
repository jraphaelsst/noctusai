"""The Assistant's conversion funnel (migration 420, stages proposta_* / fechamento): the four deal-stage writers, the pure funnel fold and the
cohort read. Seam: the mock DB; nothing of ours is patched."""
from __future__ import annotations

from datetime import date
from uuid import uuid4

from noctusai_lib.testing import MockSupabaseClient

from app.services import assistant_valor_service as svc

ORG = str(uuid4())
LEAD, LEAD2, LEAD3 = str(uuid4()), str(uuid4()), str(uuid4())
ATD, ATD_SEM_LEAD = str(uuid4()), str(uuid4())
OR_PORTAL, OR_SOCIAL, COR_A, COR_B, USER = str(uuid4()), str(uuid4()), str(uuid4()), str(uuid4()), str(uuid4())


def _db() -> MockSupabaseClient:
    db = MockSupabaseClient()
    db.set_table_data("atendimentos", [{"id": ATD, "org_id": ORG, "lead_id": LEAD}, {"id": ATD_SEM_LEAD, "org_id": ORG, "lead_id": None}])
    db.set_table_data("leads", [
        {"id": LEAD, "org_id": ORG, "origem_id": OR_PORTAL, "corretor_id": COR_A, "codigo_imovel": "AP1", "data_entrada": "2026-12-02"},
        {"id": LEAD2, "org_id": ORG, "origem_id": OR_PORTAL, "corretor_id": COR_B, "codigo_imovel": "AP2", "data_entrada": "2026-12-03"},
        {"id": LEAD3, "org_id": ORG, "origem_id": OR_SOCIAL, "corretor_id": None, "codigo_imovel": None, "data_entrada": "2026-12-04"},
        {"id": str(uuid4()), "org_id": ORG, "origem_id": OR_SOCIAL, "corretor_id": None, "codigo_imovel": None, "data_entrada": "2026-11-01"},  # outside
    ])
    db.set_table_data("lead_sources", [
        {"id": OR_PORTAL, "org_id": ORG, "label": "ZAP", "categoria": "portal"}, {"id": OR_SOCIAL, "org_id": ORG, "label": "Instagram", "categoria": "social"}])
    db.set_table_data("lead_corretores", [{"id": COR_A, "org_id": ORG, "nome": "Ana"}, {"id": COR_B, "org_id": ORG, "nome": "Bia"}])
    db.set_table_data("pipeline_stages", [
        {"id": "S-FECHADO", "org_id": ORG, "pipeline": "funil", "papel": "final"}, {"id": "S-NEG", "org_id": ORG, "pipeline": "funil", "papel": None}])
    db.set_table_data("atendimento_propostas", [])
    db.set_table_data(svc.TABLE, [])
    return db


PROP = {"id": str(uuid4()), "atendimento_id": ATD, "imovel_codigo": "AP1", "visita_id": None}


def _eventos(db):
    return db.table(svc.TABLE).select("*").execute().data


class TestEscritores:
    def test_proposta_events_are_stamped_with_the_cut_keys_and_written_once(self):
        db = _db()
        assert svc.registrar_proposta(db, ORG, svc.PROPOSTA_CRIADA, PROP) is True
        assert svc.registrar_proposta(db, ORG, svc.PROPOSTA_CRIADA, PROP) is False  # replay: the first occurrence stands
        (e,) = _eventos(db)
        assert (e["tipo"], e["lead_id"], e["proposta_id"], e["atendimento_id"]) == ("proposta_criada", LEAD, PROP["id"], ATD)
        assert (e["origem_id"], e["corretor_id"], e["imovel_codigo"]) == (OR_PORTAL, COR_A, "AP1")

    def test_each_proposta_kind_is_its_own_fact(self):
        db = _db()
        for t in svc.EVENTOS_PROPOSTA:
            assert svc.registrar_proposta(db, ORG, t, PROP) is True
        assert len(_eventos(db)) == 3

    def test_an_atendimento_without_lead_records_nothing(self):
        db = _db()
        assert svc.registrar_proposta(db, ORG, svc.PROPOSTA_ACEITA, {**PROP, "atendimento_id": ATD_SEM_LEAD}) is False
        assert svc.registrar_fechamento(db, ORG, ATD_SEM_LEAD, "S-FECHADO") is False
        assert _eventos(db) == []

    def test_fechamento_only_for_a_final_stage_and_first_entry_stands(self):
        db = _db()
        assert svc.registrar_fechamento(db, ORG, ATD, "S-NEG") is False
        assert svc.registrar_fechamento(db, ORG, ATD, "S-FECHADO") is True
        assert svc.registrar_fechamento(db, ORG, ATD, "S-FECHADO") is False
        (e,) = _eventos(db)
        assert (e["tipo"], e["lead_id"], e["atendimento_id"]) == ("fechamento", LEAD, ATD)

    def test_fechamento_carries_the_accepted_proposta(self):
        db = _db()
        db.set_table_data("atendimento_propostas", [{"id": "P9", "org_id": ORG, "atendimento_id": ATD, "status": "aceita", "imovel_codigo": "AP9"}])
        svc.registrar_fechamento(db, ORG, ATD, "S-FECHADO")
        e = _eventos(db)[0]
        assert (e["proposta_id"], e["imovel_codigo"]) == ("P9", "AP9")


def _ev(tipo, lead, **kw):
    return {"tipo": tipo, "lead_id": lead, "ocorrido_em": "2026-12-05T12:00:00+00:00", **kw}


LEADS = [
    {"id": LEAD, "origem_id": OR_PORTAL, "corretor_id": COR_A, "codigo_imovel": "AP1"},
    {"id": LEAD2, "origem_id": OR_PORTAL, "corretor_id": COR_B, "codigo_imovel": "AP2"},
    {"id": LEAD3, "origem_id": OR_SOCIAL, "corretor_id": None, "codigo_imovel": None},
]
EVENTOS = [
    _ev("lead_qualificado", LEAD), _ev("lead_qualificado", LEAD2),
    _ev("visita_confirmada", LEAD, responsavel_user_id=USER), _ev("visita_realizada", LEAD),
    _ev("proposta_criada", LEAD, proposta_id="P1"), _ev("proposta_criada", LEAD, proposta_id="P2"), _ev("proposta_recusada", LEAD, proposta_id="P1"),
    _ev("proposta_aceita", LEAD, proposta_id="P2"), _ev("fechamento", LEAD),
    _ev("proposta_criada", str(uuid4()), proposta_id="X"),  # a lead outside the cohort: ignored
]
ORIGENS = {OR_PORTAL: {"label": "ZAP", "categoria": "portal"}, OR_SOCIAL: {"label": "Instagram", "categoria": "social"}}


class TestFunilCalcular:
    def test_total_counts_distinct_leads_per_stage_and_rates(self):
        t = svc.funil_calcular(LEADS, EVENTOS, "nenhuma")["total"]
        assert (t["leads"], t["qualificados"], t["visitas_confirmadas"], t["visitas_realizadas"]) == (3, 2, 1, 1)
        assert (t["propostas"], t["propostas_aceitas"], t["fechamentos"], t["propostas_recusadas"], t["propostas_total"]) == (1, 1, 1, 1, 2)
        assert t["taxas"]["qualificacao"] == round(2 / 3, 4) and t["taxas"]["confirmacao"] == 0.5
        assert t["taxas"]["aceite"] == 1.0 and t["taxas"]["lead_fechamento"] == round(1 / 3, 4)

    def test_rates_are_null_never_zero_when_the_denominator_is_zero(self):
        t = svc.funil_calcular([LEADS[2]], [], "nenhuma")["total"]
        assert t["leads"] == 1 and t["taxas"]["qualificacao"] == 0.0 and t["taxas"]["confirmacao"] is None and t["taxas"]["lead_fechamento"] == 0.0
        assert svc.funil_calcular([], [], "nenhuma")["total"]["taxas"]["qualificacao"] is None

    def test_by_origem_resolves_labels_and_splits_the_cohort(self):
        r = svc.funil_calcular(LEADS, EVENTOS, "origem", origens=ORIGENS)
        por = {l["rotulo"]: l for l in r["linhas"]}
        assert por["ZAP"]["leads"] == 2 and por["ZAP"]["fechamentos"] == 1 and por["ZAP"]["categoria"] == "portal"
        assert por["Instagram"]["leads"] == 1 and por["Instagram"]["fechamentos"] == 0

    def test_by_categoria_corretor_imovel_and_responsavel(self):
        assert {l["chave"]: l["leads"] for l in svc.funil_calcular(LEADS, EVENTOS, "categoria_origem", origens=ORIGENS)["linhas"]} == {"portal": 2, "social": 1}
        cor = {l["rotulo"]: l for l in svc.funil_calcular(LEADS, EVENTOS, "corretor", corretores={COR_A: "Ana", COR_B: "Bia"})["linhas"]}
        assert cor["Ana"]["fechamentos"] == 1 and cor["Bia"]["leads"] == 1 and cor["(sem informação)"]["leads"] == 1
        assert {l["rotulo"] for l in svc.funil_calcular(LEADS, EVENTOS, "imovel")["linhas"]} == {"AP1", "AP2", "(sem informação)"}
        resp = {l["rotulo"]: l for l in svc.funil_calcular(LEADS, EVENTOS, "responsavel", responsaveis={USER: "Carla"})["linhas"]}
        assert resp["Carla"]["leads"] == 1 and resp["Carla"]["fechamentos"] == 1 and resp["(sem informação)"]["leads"] == 2

    def test_unknown_dimension_is_refused(self):
        try:
            svc.funil_calcular(LEADS, EVENTOS, "cor")
        except ValueError as exc:
            assert str(exc) == "dimensao_invalida"
        else:
            raise AssertionError("must refuse")


class TestFunilLeitura:
    def test_cohort_is_the_leads_of_the_period_and_later_events_still_count(self):
        db = _db()
        db.set_table_data(svc.TABLE, [
            {"id": str(uuid4()), "org_id": ORG, "tipo": "fechamento", "lead_id": LEAD, "atendimento_id": ATD, "ocorrido_em": "2026-12-20T10:00:00+00:00", "chave": "a"},
            {"id": str(uuid4()), "org_id": str(uuid4()), "tipo": "fechamento", "lead_id": LEAD2, "ocorrido_em": "2026-12-20T10:00:00+00:00", "chave": "b"},  # another org
        ])
        r = svc.funil(db, ORG, date(2026, 12, 1), date(2026, 12, 7), "origem")
        assert r["total"]["leads"] == 3 and r["total"]["fechamentos"] == 1
        assert {l["rotulo"]: l["fechamentos"] for l in r["linhas"]} == {"ZAP": 1, "Instagram": 0}
        assert svc.funil(db, ORG, date(2025, 1, 1), date(2025, 1, 2), "nenhuma")["total"]["leads"] == 0
