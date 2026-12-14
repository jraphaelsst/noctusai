"""The Assistant's conversion funnel (migration 427): the proposta writers and their per-stage attribution, the two-part funnel (leads, then
propostas -- the unit boundary), the furthest-stage rule that keeps every step rate <= 100% (property test), per-stage attribution of the
splits, the ONE closed-deal interface and the drill-down list. Seams: the mock DB and the `fonte_negocios` / `negocios` parameters; nothing
of ours is patched."""
from __future__ import annotations

import itertools
import random
from datetime import date
from uuid import uuid4

import pytest

from noctusai_lib.testing import MockSupabaseClient

from app.services import assistant_valor_service as svc

ORG = str(uuid4())
LEAD, LEAD2, LEAD3 = str(uuid4()), str(uuid4()), str(uuid4())
ATD, ATD2, ATD_SEM_LEAD = str(uuid4()), str(uuid4()), str(uuid4())
OR_PORTAL, OR_SOCIAL = str(uuid4()), str(uuid4())
COR_A, COR_B, COR_C = str(uuid4()), str(uuid4()), str(uuid4())
USER, AUTOR = str(uuid4()), str(uuid4())


def _db() -> MockSupabaseClient:
    db = MockSupabaseClient()
    db.set_table_data("atendimentos", [
        {"id": ATD, "org_id": ORG, "lead_id": LEAD, "cliente_id": "cli1"}, {"id": ATD_SEM_LEAD, "org_id": ORG, "lead_id": None, "cliente_id": None}])
    db.set_table_data("leads", [
        {"id": LEAD, "org_id": ORG, "origem_id": OR_PORTAL, "corretor_id": COR_A, "codigo_imovel": "AP1", "data_entrada": "2026-12-02"},
        {"id": LEAD2, "org_id": ORG, "origem_id": OR_PORTAL, "corretor_id": COR_B, "codigo_imovel": "AP2", "data_entrada": "2026-12-03"},
        {"id": LEAD3, "org_id": ORG, "origem_id": OR_SOCIAL, "corretor_id": None, "codigo_imovel": None, "data_entrada": "2026-12-04"},
        {"id": str(uuid4()), "org_id": ORG, "origem_id": OR_SOCIAL, "corretor_id": None, "codigo_imovel": None, "data_entrada": "2026-11-01"},  # outside
    ])
    db.set_table_data("lead_sources", [
        {"id": OR_PORTAL, "org_id": ORG, "label": "ZAP", "categoria": "portal"}, {"id": OR_SOCIAL, "org_id": ORG, "label": "Instagram", "categoria": "social"}])
    db.set_table_data("lead_corretores", [{"id": COR_A, "org_id": ORG, "nome": "Ana"}, {"id": COR_B, "org_id": ORG, "nome": "Bia"},
                                          {"id": COR_C, "org_id": ORG, "nome": "Caio"}])
    db.set_table_data("atendimento_propostas", [
        {"id": "P1", "org_id": ORG, "atendimento_id": ATD, "imovel_codigo": "AP9", "created_por": AUTOR,
         "intermediarios": [{"nome": "Caio", "corretor_id": COR_C}, {"nome": "Externo", "corretor_id": None}]},
        {"id": "P-SL", "org_id": ORG, "atendimento_id": ATD_SEM_LEAD, "imovel_codigo": "AP8", "created_por": AUTOR, "intermediarios": []},
    ])
    db.set_table_data(svc.TABLE, [])
    return db


def _eventos(db):
    return db.table(svc.TABLE).select("*").execute().data


class TestEscritoresDeProposta:
    def test_proposta_event_is_attributed_to_the_propostas_own_corretores_and_author(self):
        db = _db()
        assert svc.registrar_proposta(db, ORG, svc.PROPOSTA_CRIADA, {"id": "P1", "atendimento_id": ATD}) is True
        assert svc.registrar_proposta(db, ORG, svc.PROPOSTA_CRIADA, {"id": "P1", "atendimento_id": ATD}) is False  # replay writes once
        (e,) = _eventos(db)
        assert (e["tipo"], e["lead_id"], e["proposta_id"], e["atendimento_id"], e["atribuicao"]) == ("proposta_criada", LEAD, "P1", ATD, "proposta")
        # the proposta's in-house intermediary and author -- NOT the lead's corretor (COR_A); origem stays the lead's
        assert (e["corretor_ids"], e["responsavel_user_id"], e["imovel_codigo"], e["origem_id"]) == ([COR_C], AUTOR, "AP9", OR_PORTAL)

    def test_each_kind_reads_the_stored_row_at_its_own_instant(self):
        db = _db()
        svc.registrar_proposta(db, ORG, svc.PROPOSTA_CRIADA, {"id": "P1", "atendimento_id": ATD})
        db.table("atendimento_propostas").update({"intermediarios": [{"corretor_id": COR_B}]}).eq("id", "P1").execute()
        svc.registrar_proposta(db, ORG, svc.PROPOSTA_ACEITA, {"id": "P1", "atendimento_id": ATD})
        criada, aceita = _eventos(db)
        assert criada["corretor_ids"] == [COR_C] and aceita["corretor_ids"] == [COR_B]

    def test_a_proposta_of_an_atendimento_without_lead_is_still_recorded(self):
        db = _db()
        assert svc.registrar_proposta(db, ORG, svc.PROPOSTA_RECUSADA, {"id": "P-SL", "atendimento_id": ATD_SEM_LEAD}) is True
        (e,) = _eventos(db)
        assert e["lead_id"] is None and e["atendimento_id"] == ATD_SEM_LEAD and e["origem_id"] is None

    def test_an_unknown_kind_is_refused_and_there_is_no_closing_event(self):
        with pytest.raises(ValueError):
            svc.registrar_proposta(_db(), ORG, "fechamento", {"id": "P1", "atendimento_id": ATD})
        assert "fechamento" not in svc.TIPOS and not hasattr(svc, "registrar_fechamento")


# ── the pure funnel ─────────────────────────────────────────────────────────
_T = itertools.count()  # unbounded: the property test builds many worlds


def _ev(tipo, lead, *, atribuicao=None, corretor_ids=(), resp=None, imovel=None, **kw):
    atrib = atribuicao or ("proposta" if tipo.startswith("proposta") else "visita_crm" if tipo.startswith("visita_") and tipo != "visita_confirmada"
                           else "visita_julia" if tipo == "visita_confirmada" else "lead")
    return {"tipo": tipo, "lead_id": lead, "ocorrido_em": f"2026-12-05T12:{next(_T) % 60:02d}:{next(_T) % 60:02d}+00:00", "atribuicao": atrib,
            "corretor_ids": list(corretor_ids), "responsavel_user_id": resp, "imovel_codigo": imovel, **kw}


LEADS = [
    {"id": LEAD, "origem_id": OR_PORTAL, "corretor_id": COR_A, "codigo_imovel": "AP1"},
    {"id": LEAD2, "origem_id": OR_PORTAL, "corretor_id": COR_B, "codigo_imovel": "AP2"},
    {"id": LEAD3, "origem_id": OR_SOCIAL, "corretor_id": None, "codigo_imovel": None},
]
ORIGENS = {OR_PORTAL: {"label": "ZAP", "categoria": "portal"}, OR_SOCIAL: {"label": "Instagram", "categoria": "social"}}
NOMES = {"origens": ORIGENS, "corretores": {COR_A: "Ana", COR_B: "Bia", COR_C: "Caio"}, "responsaveis": {USER: "Carla", AUTOR: "Duda"}}


def _cel(linha, etapa):
    return next(c for c in linha["etapas"] if c["etapa"] == etapa)


def _ns(linha):
    return [c["n"] for c in linha["etapas"]]


class TestFunilDeLeads:
    def test_a_realised_visit_without_a_confirmation_never_exceeds_100_percent(self):
        """The owner's case: a visit realised with no recorded confirmation (and no recorded qualification) counts at every earlier stage."""
        t = svc.funil_calcular(LEADS, [_ev("visita_realizada", LEAD, corretor_ids=[COR_A])], "nenhuma")["leads"]["total"]
        assert _ns(t) == [3, 1, 1, 1, 0]
        assert [c["taxa"] for c in t["etapas"]] == [round(1 / 3, 4), 1.0, 1.0, 0.0, None]
        assert [c["implicitos"] for c in t["etapas"]] == [0, 1, 1, 0, 0]

    def test_step_rate_is_reached_next_among_reached_this(self):
        evs = [_ev("lead_qualificado", LEAD), _ev("lead_qualificado", LEAD2), _ev("visita_confirmada", LEAD, resp=USER),
               _ev("visita_nao_realizada", LEAD2), _ev("proposta_criada", LEAD, proposta_id="P1", atendimento_id=ATD)]
        t = svc.funil_calcular(LEADS, evs, "nenhuma")["leads"]["total"]
        # LEAD2's visit did not happen: it was marked (stage 2) and stops there; LEAD's proposta implies its visit happened
        assert _ns(t) == [3, 2, 2, 1, 1] and [c["avancaram"] for c in t["etapas"]] == [2, 2, 1, 1, None]
        assert t["taxa_total"] == round(1 / 3, 4)

    def test_no_entity_at_a_stage_is_a_null_rate_never_zero(self):
        t = svc.funil_calcular([], [], "nenhuma")["leads"]["total"]
        assert all(c["taxa"] is None for c in t["etapas"]) and t["taxa_total"] is None

    def test_each_stage_is_attributed_to_whoever_owned_that_step(self):
        """Lead stages -> the lead's corretor; the CRM visit -> the card's brokers; the proposta stage -> the proposta's corretor."""
        evs = [_ev("lead_qualificado", LEAD, corretor_ids=[COR_A]), _ev("visita_realizada", LEAD, corretor_ids=[COR_B], resp=USER),
               _ev("proposta_criada", LEAD, corretor_ids=[COR_C], resp=AUTOR, proposta_id="P1", atendimento_id=ATD)]
        por = {l["rotulo"]: l for l in svc.funil_calcular(LEADS, evs, "corretor", **NOMES)["leads"]["linhas"]}
        assert _ns(por["Ana"])[:2] == [1, 1] and _ns(por["Ana"])[2:] == [0, 0, 0]
        assert _cel(por["Ana"], "qualificados")["taxa"] == 1.0  # of Ana's qualified leads, 100% went on (whoever ran the visit)
        assert _ns(por["Bia"]) == [1, 0, 1, 1, 0]  # Bia: LEAD2 entered with her (stage 0) + LEAD's visit (marked implied by realised, realised)
        assert _cel(por["Bia"], "leads")["taxa"] == 0.0 and _cel(por["Bia"], "visita_realizada")["taxa"] == 1.0
        assert _ns(por["Caio"]) == [0, 0, 0, 0, 1]
        assert _ns(por["(sem informação)"])[0] == 1  # LEAD3 has no corretor

    def test_responsavel_does_not_apply_to_lead_stages_and_a_julia_visit_has_no_broker(self):
        evs = [_ev("visita_confirmada", LEAD, resp=USER)]
        resp = {l["rotulo"]: l for l in svc.funil_calcular(LEADS, evs, "responsavel", **NOMES)["leads"]["linhas"]}
        assert _ns(resp["Carla"]) == [None, None, 1, 0, 0] and set(resp) == {"Carla"}
        cor = {l["rotulo"]: l for l in svc.funil_calcular(LEADS, evs, "corretor", **NOMES)["leads"]["linhas"]}
        assert _cel(cor["(sem informação)"], "visita_marcada")["n"] == 1  # the Julia visit names a user, not a broker

    def test_origem_is_the_leads_on_every_stage_and_imovel_is_each_steps_own(self):
        evs = [_ev("visita_realizada", LEAD, imovel="AP7"), _ev("proposta_criada", LEAD, imovel="AP9", proposta_id="P1", atendimento_id=ATD)]
        org = {l["rotulo"]: l for l in svc.funil_calcular(LEADS, evs, "origem", **NOMES)["leads"]["linhas"]}
        assert _ns(org["ZAP"]) == [2, 1, 1, 1, 1] and org["ZAP"]["categoria"] == "portal" and _ns(org["Instagram"]) == [1, 0, 0, 0, 0]
        cat = {l["chave"]: _ns(l)[0] for l in svc.funil_calcular(LEADS, evs, "categoria_origem", **NOMES)["leads"]["linhas"]}
        assert cat == {"portal": 2, "social": 1}
        imo = {l["rotulo"]: l for l in svc.funil_calcular(LEADS, evs, "imovel", **NOMES)["leads"]["linhas"]}
        assert _ns(imo["AP1"])[:2] == [1, 1] and _ns(imo["AP7"]) == [0, 0, 1, 1, 0] and _ns(imo["AP9"]) == [0, 0, 0, 0, 1]

    def test_a_parceria_credits_each_broker(self):
        evs = [_ev("visita_realizada", LEAD, corretor_ids=[COR_A, COR_B])]
        por = {l["rotulo"]: l for l in svc.funil_calcular(LEADS, evs, "corretor", **NOMES)["leads"]["linhas"]}
        assert _cel(por["Ana"], "visita_realizada")["n"] == 1 and _cel(por["Bia"], "visita_realizada")["n"] == 1

    def test_unknown_dimension_is_refused(self):
        with pytest.raises(ValueError, match="dimensao_invalida"):
            svc.funil_calcular(LEADS, [], "cor")


def _prop(tipo, lead, pid, *, atd=ATD, corretor_ids=(), resp=None, imovel=None):
    return _ev(tipo, lead, proposta_id=pid, atendimento_id=atd, corretor_ids=corretor_ids, resp=resp, imovel=imovel)


class TestFunilDePropostas:
    EVS = [
        _prop("proposta_criada", LEAD, "P1", corretor_ids=[COR_C], resp=AUTOR), _prop("proposta_recusada", LEAD, "P1", corretor_ids=[COR_C]),
        _prop("proposta_criada", LEAD, "P2", corretor_ids=[COR_A]), _prop("proposta_aceita", LEAD, "P2", corretor_ids=[COR_A]),
        _prop("proposta_criada", LEAD2, "P3", atd=ATD2, corretor_ids=[COR_B]), _prop("proposta_aceita", LEAD2, "P3", atd=ATD2, corretor_ids=[COR_B]),
        _prop("proposta_criada", LEAD2, "P4", atd=ATD2),
        _prop("proposta_criada", str(uuid4()), "PX"),  # a lead outside the cohort: not counted
    ]

    def test_the_unit_switches_to_the_proposta_and_closing_is_unknown_without_the_source(self):
        r = svc.funil_calcular(LEADS, self.EVS, "nenhuma")
        assert _cel(r["leads"]["total"], "com_proposta")["n"] == 2  # two LEADS have propostas ...
        p = r["propostas"]
        assert p["unidade"] == "proposta" and p["leads_com_proposta"] == 2 and p["fechamento_fonte"] == "indisponivel"
        assert _ns(p["total"]) == [4, 2, None]  # ... they made FOUR propostas; closed deals are unknown, never a fake zero
        assert _cel(p["total"], "criadas")["taxa"] == 0.5 and _cel(p["total"], "aceitas")["taxa"] is None
        assert p["total"]["desfechos"] == {"aberta": 1, "recusada": 1, "aceita": 2, "fechada": None, "distratada": None}
        assert p["negocios_sem_proposta"] is None

    def test_closed_means_closed_and_not_distratado_and_distratos_are_their_own_number(self):
        negocios = [svc.NegocioFechado(atendimento_id=ATD, fechado_em="2026-12-10", corretor_ids=(COR_B,), responsavel_user_id=USER),
                    svc.NegocioFechado(atendimento_id=ATD2, proposta_id="P3", fechado_em="2026-12-11", distratado_em="2026-12-12")]
        p = svc.funil_calcular(LEADS, self.EVS, "nenhuma", negocios=negocios)["propostas"]
        assert p["fechamento_fonte"] == "disponivel"
        assert _ns(p["total"]) == [4, 2, 1] and [c["taxa"] for c in p["total"]["etapas"]] == [0.5, 0.5, None]
        assert p["total"]["desfechos"] == {"aberta": 1, "recusada": 1, "aceita": 0, "fechada": 1, "distratada": 1}
        assert p["negocios_sem_proposta"] == 0

    def test_a_deal_with_no_accepted_proposta_is_reported_not_forced_into_the_funnel(self):
        negocios = [svc.NegocioFechado(atendimento_id=ATD2, fechado_em="2026-12-10")]
        evs = [e for e in self.EVS if e.get("proposta_id") != "P3"]
        p = svc.funil_calcular(LEADS, evs, "nenhuma", negocios=negocios)["propostas"]
        assert _ns(p["total"])[2] == 0 and p["negocios_sem_proposta"] == 1

    def test_splits_attribute_propostas_to_their_own_corretor_and_closing_to_the_deals(self):
        negocios = [svc.NegocioFechado(atendimento_id=ATD, fechado_em="2026-12-10", corretor_ids=(COR_B,))]
        por = {l["rotulo"]: l for l in svc.funil_calcular(LEADS, self.EVS, "corretor", negocios=negocios, **NOMES)["propostas"]["linhas"]}
        assert _ns(por["Caio"]) == [1, 0, 0] and por["Caio"]["desfechos"]["recusada"] == 1
        assert _ns(por["Ana"]) == [1, 1, 0] and _cel(por["Ana"], "aceitas")["taxa"] == 1.0  # Ana's accepted proposta closed (by Bia's deal)
        assert _ns(por["Bia"]) == [1, 1, 1] and por["Bia"]["desfechos"]["fechada"] == 1
        assert _ns(por["(sem informação)"]) == [1, 0, 0]


class TestNuncaPassaDe100:
    """Property: whatever the events (missing stages, outcomes before confirmations, several propostas, deals, distratos), every step rate of
    every row is in [0, 1], `avancaram <= n`, and the total's counts never grow along the funnel."""

    TIPOS = ["lead_qualificado", "visita_confirmada", "visita_realizada", "visita_nao_realizada", "proposta_criada", "proposta_aceita", "proposta_recusada"]

    def _mundo(self, rnd: random.Random):
        cors = [COR_A, COR_B, COR_C]
        leads = [{"id": f"L{i}", "origem_id": rnd.choice([OR_PORTAL, OR_SOCIAL, None]), "corretor_id": rnd.choice(cors + [None]),
                  "codigo_imovel": rnd.choice(["AP1", "AP2", None])} for i in range(rnd.randint(0, 12))]
        evs, negocios = [], []
        for lead in leads:
            for _ in range(rnd.randint(0, 6)):
                tipo = rnd.choice(self.TIPOS)
                pid = f"{lead['id']}-P{rnd.randint(0, 2)}" if tipo.startswith("proposta") else None
                evs.append(_ev(tipo, lead["id"], proposta_id=pid, atendimento_id=f"A-{lead['id']}",
                               corretor_ids=rnd.sample(cors, rnd.randint(0, 2)), resp=rnd.choice([USER, AUTOR, None]),
                               imovel=rnd.choice(["AP7", None])))
            if rnd.random() < 0.3:
                negocios.append(svc.NegocioFechado(atendimento_id=f"A-{lead['id']}", fechado_em="2026-12-10",
                                                   proposta_id=rnd.choice([None, f"{lead['id']}-P0"]),
                                                   distratado_em=rnd.choice([None, "2026-12-11"]), corretor_ids=tuple(rnd.sample(cors, 1))))
        rnd.shuffle(evs)
        return leads, evs, rnd.choice([None, negocios])

    def test_property(self):
        rnd = random.Random(20261211)
        for _ in range(400):
            leads, evs, negocios = self._mundo(rnd)
            for dim in svc.DIMENSOES:
                r = svc.funil_calcular(leads, evs, dim, negocios=negocios, **NOMES)
                for parte in ("leads", "propostas"):
                    for linha in [r[parte]["total"], *r[parte]["linhas"]]:
                        for c in linha["etapas"]:
                            assert c["taxa"] is None or 0.0 <= c["taxa"] <= 1.0, (dim, parte, linha)
                            if c["n"] is not None and c["avancaram"] is not None:
                                assert c["avancaram"] <= c["n"]
                    ns = [c["n"] for c in r[parte]["total"]["etapas"] if c["n"] is not None]
                    assert ns == sorted(ns, reverse=True), (parte, ns)
                    for i in range(len(r[parte]["total"]["etapas"]) - 1):
                        cel, prox = r[parte]["total"]["etapas"][i], r[parte]["total"]["etapas"][i + 1]
                        if cel["avancaram"] is not None and prox["n"] is not None:
                            assert cel["avancaram"] == prox["n"]  # the total's "went on" IS the next stage


class TestListaDePropostas:
    EVS = TestFunilDePropostas.EVS

    def test_lists_each_proposta_with_its_outcome_newest_first(self):
        r = svc.propostas_lista(LEADS, self.EVS, **NOMES)
        assert r["total"] == 4 and r["fechamento_fonte"] == "indisponivel"
        por = {i["proposta_id"]: i for i in r["itens"]}
        assert {k: v["desfecho"] for k, v in por.items()} == {"P1": "recusada", "P2": "aceita", "P3": "aceita", "P4": "aberta"}
        assert por["P1"]["corretores"] == [{"id": COR_C, "nome": "Caio"}] and por["P1"]["recusada_em"] and por["P2"]["aceita_em"]

    def test_filters_by_split_row_and_outcome(self):
        negocios = [svc.NegocioFechado(atendimento_id=ATD, fechado_em="2026-12-10", distratado_em="2026-12-20")]
        assert [i["proposta_id"] for i in svc.propostas_lista(LEADS, self.EVS, negocios=negocios, desfecho="distratada")["itens"]] == ["P2"]
        assert [i["proposta_id"] for i in svc.propostas_lista(LEADS, self.EVS, dimensao="corretor", chave=COR_B)["itens"]] == ["P3"]
        assert [i["proposta_id"] for i in svc.propostas_lista(LEADS, self.EVS, dimensao="corretor", chave=svc.SEM_VALOR_CHAVE)["itens"]] == ["P4"]
        with pytest.raises(ValueError, match="desfecho_invalido"):
            svc.propostas_lista(LEADS, self.EVS, desfecho="ganha")


class TestLeitura:
    def test_cohort_is_the_leads_of_the_period_later_events_count_and_the_closing_source_is_one_seam(self):
        db = _db()
        db.set_table_data(svc.TABLE, [
            {"id": str(uuid4()), "org_id": ORG, "tipo": "proposta_aceita", "lead_id": LEAD, "atendimento_id": ATD, "proposta_id": "P1",
             "atribuicao": "proposta", "corretor_ids": [COR_C], "ocorrido_em": "2026-12-20T10:00:00+00:00", "chave": "a"},
            {"id": str(uuid4()), "org_id": str(uuid4()), "tipo": "proposta_criada", "lead_id": LEAD2, "atendimento_id": ATD2, "proposta_id": "PZ",
             "atribuicao": "proposta", "corretor_ids": [], "ocorrido_em": "2026-12-20T10:00:00+00:00", "chave": "b"},  # another org
        ])
        vistos = []

        def fonte(client, org_id, atendimento_ids):
            vistos.append(list(atendimento_ids))
            return [svc.NegocioFechado(atendimento_id=ATD, fechado_em="2026-12-21")]

        r = svc.funil(db, ORG, date(2026, 12, 1), date(2026, 12, 7), "origem", fonte_negocios=fonte)
        assert _ns(r["leads"]["total"]) == [3, 1, 1, 1, 1] and _ns(r["propostas"]["total"]) == [1, 1, 1]
        assert vistos == [[ATD]]
        assert svc.funil(db, ORG, date(2026, 12, 1), date(2026, 12, 7), "nenhuma")["propostas"]["fechamento_fonte"] == "indisponivel"
        assert _ns(svc.funil(db, ORG, date(2025, 1, 1), date(2025, 1, 2), "nenhuma")["leads"]["total"])[0] == 0
        lista = svc.propostas(db, ORG, date(2026, 12, 1), date(2026, 12, 7))
        assert [i["proposta_id"] for i in lista["itens"]] == ["P1"] and lista["itens"][0]["corretores"] == [{"id": COR_C, "nome": "Caio"}]

    def test_the_default_closing_source_does_not_exist_yet(self):
        assert svc.negocios_fechados(_db(), ORG, [ATD]) is None


class TestAdaptadorDoCicloDoNegocio:
    """The deal-lifecycle contract (branch feat/sw-negocio-fechamento-e-marcos): `social_wiring.negocios_fechamentos(p_org, p_de, p_ate)`
    returns one row per event ('fechamento' | 'distrato'). `negocios_de_eventos` folds those rows into NegocioFechado -- pure, so it is
    tested now; `negocios_fechados` keeps returning None until that branch lands."""

    @staticmethod
    def _ev(evento, atd, quando, **kw):
        return {"evento": evento, "evento_id": str(uuid4()), "ocorrido_em": quando, "atendimento_id": atd, "cliente_id": "C",
                "proposta_id": kw.pop("proposta_id", None), "corretor_ids": kw.pop("corretor_ids", []), "valor": 100,
                "fechado_atual": kw.pop("fechado_atual", True), "parte_desistente": None, "sinal_valor": 10, "sinal_retido": None,
                "multa_valor": None, **kw}

    def test_a_fechamento_becomes_a_closed_deal_with_its_proposta_and_brokers(self):
        (n,) = svc.negocios_de_eventos([self._ev("fechamento", "A1", "2026-12-08T10:00:00+00:00", proposta_id="P1", corretor_ids=["K1", "K2"])],
                                       ["A1"])
        assert n == svc.NegocioFechado(atendimento_id="A1", fechado_em="2026-12-08T10:00:00+00:00", proposta_id="P1",
                                       distratado_em=None, corretor_ids=("K1", "K2"), responsavel_user_id=None)

    def test_a_distrato_marks_the_deal_it_follows(self):
        rows = [self._ev("distrato", "A1", "2026-12-20T10:00:00+00:00", fechado_atual=False),
                self._ev("fechamento", "A1", "2026-12-08T10:00:00+00:00", proposta_id="P1", fechado_atual=False)]
        (n,) = svc.negocios_de_eventos(rows, ["A1"])
        assert (n.fechado_em, n.distratado_em, n.proposta_id) == ("2026-12-08T10:00:00+00:00", "2026-12-20T10:00:00+00:00", "P1")

    def test_only_the_cohorts_atendimentos_are_kept(self):
        rows = [self._ev("fechamento", "A1", "2026-12-08T10:00:00+00:00"), self._ev("fechamento", "OUTRO", "2026-12-08T11:00:00+00:00")]
        assert [n.atendimento_id for n in svc.negocios_de_eventos(rows, ["A1"])] == ["A1"]

    def test_a_distrato_without_its_fechamento_or_an_unknown_event_is_refused_not_skipped(self):
        with pytest.raises(ValueError, match="distrato_sem_fechamento"):
            svc.negocios_de_eventos([self._ev("distrato", "A1", "2026-12-20T10:00:00+00:00")], ["A1"])
        with pytest.raises(ValueError, match="evento_desconhecido"):
            svc.negocios_de_eventos([self._ev("sinal", "A1", "2026-12-20T10:00:00+00:00")], ["A1"])

    def test_an_empty_cohort_keeps_nothing_and_the_source_stays_unwired(self):
        rows = [self._ev("fechamento", "A1", "2026-12-08T10:00:00+00:00", proposta_id="P1")]
        assert svc.negocios_de_eventos(rows, []) == []
        assert svc.negocios_fechados(object(), "org", ["A1"]) is None  # unwired until the deal-lifecycle branch lands
