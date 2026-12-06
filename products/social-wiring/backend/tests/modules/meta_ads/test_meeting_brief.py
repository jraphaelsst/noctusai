"""F1-C2 -- the weekly One x Senseys meeting: brief (AC1-AC7), meetings + decisions (AC8-AC14), exports (AC12), access tier.

Seams: ``FakeAdminClient`` (stored rows), the seed decisions organ over its Fake store, an injected clock. Nothing of ours is
patched. The week is Fri 2026-11-27 -> Thu 2026-12-03 and the clock reads Fri 2026-12-04."""
from __future__ import annotations

import contextlib
from datetime import date, datetime, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from noctusai_lib.domain.decisions import DecisionService, build_decisions_store

from app.modules.meta_ads.services.meeting_brief_service import WeekError
from app.modules.meta_ads.services.meeting_config import ConfigError
from app.modules.meta_ads.services.meeting_service import MeetingService
from app.modules.meta_ads.services.meeting_vocab import decisions_config
from tests.modules.meta_ads.test_property_report_router import ORG, OTHER, PESSOA, _chave
from tests.support.meta_ads_fakes import FakeAdminClient

WEEK = date(2026, 11, 27)
NOW = datetime(2026, 12, 4, 10, 0, tzinfo=timezone.utc)
BASE = "/api/meta/ads/meetings"


def _raw(ad_id, name, adset, camp, day, *, spend, leads, impressions=1000, views_3s=300, link_clicks=20):
    actions = [{"action_type": "video_view", "value": str(views_3s)}]
    if leads:
        actions.append({"action_type": "onsite_conversion.lead_grouped", "value": str(leads)})
    return {"ad_id": ad_id, "ad_name": name, "adset_id": adset, "campaign_id": camp, "spend": f"{spend:.2f}",
            "impressions": str(impressions), "reach": str(int(impressions * 0.9)), "inline_link_clicks": str(link_clicks),
            "actions": actions, "date_start": day, "date_stop": day}


def _days(start: date, n: int):
    return [date.fromordinal(start.toordinal() + i).isoformat() for i in range(n)]


def _daily(org, ad_id, name, adset, camp, day, **kw):
    raw = _raw(ad_id, name, adset, camp, day, **kw)
    return {"id": f"d-{ad_id}-{day}", "org_id": str(org), "object_id": ad_id, "level": "ad", "date": day, "breakdown_key": None,
            "spend_cents": int(round(kw["spend"] * 100)), "raw": raw}


def world(*, freq_a1=2.1) -> FakeAdminClient:
    admin = FakeAdminClient()
    t = admin.tables
    o = str(ORG)
    t["ads_accounts"] = [{"id": "ac1", "org_id": o, "act_id": "act_1", "timezone_name": "America/Sao_Paulo"}]
    t["ads_objects"] = [
        {"id": "o-c1", "org_id": o, "object_id": "c1", "level": "campaign", "name": "Leads Centro", "objective": "OUTCOME_LEADS", "raw": {}},
        {"id": "o-c2", "org_id": o, "object_id": "c2", "level": "campaign", "name": "Perfil", "objective": "OUTCOME_ENGAGEMENT", "raw": {}},
        {"id": "o-s1", "org_id": o, "object_id": "s1", "level": "adset", "parent_id": "c1", "name": "Grupo Centro", "raw": {}},
        {"id": "o-s2", "org_id": o, "object_id": "s2", "level": "adset", "parent_id": "c2", "name": "Grupo Perfil", "raw": {}},
        {"id": "o-a1", "org_id": o, "object_id": "a1", "level": "ad", "parent_id": "s1", "name": "ONE10341 | video", "raw": {}},
        {"id": "o-a2", "org_id": o, "object_id": "a2", "level": "ad", "parent_id": "s1", "name": "ONE10449 | video", "raw": {}},
        {"id": "o-a9", "org_id": o, "object_id": "a9", "level": "ad", "parent_id": "s1", "name": "criativo sem codigo", "raw": {}},
        {"id": "o-a4", "org_id": o, "object_id": "a4", "level": "ad", "parent_id": "s2", "name": "ONE10341 perfil", "raw": {}},
        {"id": "o-x", "org_id": str(OTHER), "object_id": "x1", "level": "ad", "parent_id": "s1", "name": "ONE99999 other org", "raw": {}},
    ]
    rows = []
    for d in _days(WEEK, 7):
        rows += [
            _daily(ORG, "a1", "ONE10341 | video", "s1", "c1", d, spend=30.0, leads=3),
            _daily(ORG, "a2", "ONE10449 | video", "s1", "c1", d, spend=10.0, leads=1, views_3s=100),
            _daily(ORG, "a9", "criativo sem codigo", "s1", "c1", d, spend=5.0, leads=0),
            _daily(ORG, "a4", "ONE10341 perfil", "s2", "c2", d, spend=4.0, leads=0),
        ]
    rows.append(_daily(ORG, "a1", "ONE10341 | video", "s1", "c1", "2026-11-10", spend=5.0, leads=1))
    rows.append(_daily(OTHER, "x1", "ONE99999 other org", "s1", "c1", "2026-11-28", spend=999.0, leads=9))
    t["ads_insight_snapshots"] = rows
    t["ads_history_loads"] = [{"id": "l1", "org_id": o, "level": "ad", "date_since": "2026-11-01", "date_until": "2026-12-03",
                               "object_ids": None, "rows_loaded": 1, "source": "backfill"}]
    t["ads_period_reach"] = [
        {"id": "r1", "org_id": o, "level": "ad", "object_id": "a1", "period_kind": "week", "date_start": "2026-11-27",
         "date_stop": "2026-12-03", "reach": 3000, "impressions": 7000, "frequency": freq_a1},
        {"id": "r2", "org_id": o, "level": "ad", "object_id": "a2", "period_kind": "week", "date_start": "2026-11-27",
         "date_stop": "2026-12-03", "reach": 5000, "impressions": 7000, "frequency": 1.4},
    ]
    return admin


def service(admin=None, *, now=NOW, decisions=None) -> MeetingService:
    cfg = decisions_config()
    return MeetingService(admin_supabase=admin or world(), now=lambda: now,
                          decisions=decisions or DecisionService(build_decisions_store(cfg, use_fake=True), cfg))


def row(brief, code, group=None):
    (r,) = [p for p in brief["properties"] if p["property_code"] == code and (group is None or p["group"]["adset_id"] == group)]
    return r


def codes(r):
    return {a["code"]: a for a in r["alerts"]}


# ─── the brief (AC1-AC7) ─────────────────────────────────────────────────────


def test_ac1_one_row_per_property_in_group_with_spend_other_org_never_leaks():
    b = service().brief(org_id=ORG, week_start=WEEK)
    assert b["schema"] == "noctus.meta-ads-meeting-brief/v1"
    assert b["week"]["start"] == "2026-11-27" and b["week"]["end"] == "2026-12-03" and b["week"]["timezone"] == "America/Sao_Paulo"
    assert [(p["property_code"], p["group"]["adset_id"]) for p in b["properties"]] == [("ONE10341", "s1"), ("ONE10449", "s1")]
    assert "ONE99999" not in str(b)


def test_week_numbers_group_share_and_life_in_group():
    r = row(service().brief(org_id=ORG, week_start=WEEK), "ONE10341")
    assert r["week"]["spend_cents"] == 21000 and r["week"]["leads"] == 21 and r["week"]["cpl_cents"] == 1000
    assert r["week"]["link_ctr_pct"] == 2.0 and r["week"]["hook_rate_pct"] == 30.0 and r["week"]["days_with_data"] == 7
    assert r["group"]["adset_name"] == "Grupo Centro" and r["group"]["campaign_name"] == "Leads Centro"
    assert r["group_spend_cents"] == 31500 and r["group_spend_share_pct"] == 66.67
    assert r["first_day_in_group"] == "2026-11-10" and r["days_in_group"] == 24
    assert r["life_in_group"]["spend_cents"] == 21500 and r["life_in_group"]["leads"] == 22
    assert r["metrics"]["cpl_cents"] == 1000 and r["metrics"]["leads"] == 21


def test_period_frequency_is_the_unique_reach_number_never_the_daily_average():
    b = service().brief(org_id=ORG, week_start=WEEK)
    r = row(b, "ONE10341")
    assert r["frequency_period"] == 2.1 and r["frequency"]["basis"] == "ad" and r["frequency"]["reason"] is None
    a = codes(r)["rotation_frequency"]
    assert a["severity"] == "red" and a["numbers"]["frequency_period"] == 2.1 and a["numbers"]["red"] == 2.0
    assert "rotation_frequency" not in codes(row(b, "ONE10449"))  # 1.4: below the warn line


@pytest.mark.parametrize("freq,severity", [(1.8, "warn"), (1.95, "warn"), (2.0, "red")])
def test_frequency_thresholds_warn_from_1_8_red_from_2_0(freq, severity):
    r = row(service(world(freq_a1=freq)).brief(org_id=ORG, week_start=WEEK), "ONE10341")
    assert codes(r)["rotation_frequency"]["severity"] == severity


def test_missing_period_reach_is_null_with_a_reason_never_a_daily_average():
    admin = world()
    admin.tables["ads_period_reach"] = []
    r = row(service(admin).brief(org_id=ORG, week_start=WEEK), "ONE10341")
    assert r["frequency_period"] is None and r["frequency"]["reason"] == "period_reach_not_loaded"
    assert "rotation_frequency" not in codes(r)


def test_several_delivering_ads_report_the_worst_ad_and_list_each():
    admin = world()
    admin.tables["ads_objects"].append({"id": "o-a5", "org_id": str(ORG), "object_id": "a5", "level": "ad", "parent_id": "s1",
                                        "name": "ONE10341 | carrossel", "raw": {}})
    admin.tables["ads_insight_snapshots"] += [_daily(ORG, "a5", "ONE10341 | carrossel", "s1", "c1", d, spend=2.0, leads=0)
                                              for d in _days(WEEK, 7)]
    admin.tables["ads_period_reach"].append({"id": "r5", "org_id": str(ORG), "level": "ad", "object_id": "a5", "period_kind": "week",
                                             "date_start": "2026-11-27", "date_stop": "2026-12-03", "reach": 100,
                                             "impressions": 150, "frequency": 1.5})
    f = row(service(admin).brief(org_id=ORG, week_start=WEEK), "ONE10341")["frequency"]
    assert f["basis"] == "worst_ad" and f["value"] == 2.1
    assert {a["ad_id"]: a["frequency_period"] for a in f["ads"]} == {"a1": 2.1, "a5": 1.5}


def test_still_running_week_uses_the_partial_reach_row_and_says_so():
    admin = world()
    admin.tables["ads_period_reach"][0].update(date_stop="2026-12-01", period_kind="partial_week")
    f = row(service(admin).brief(org_id=ORG, week_start=WEEK), "ONE10341")["frequency"]
    assert f["value"] == 2.1 and f["partial_window"] is True


def test_ac3_days_in_group_and_concentration_alerts_carry_their_numbers():
    b = service().brief(org_id=ORG, week_start=WEEK)
    a = codes(row(b, "ONE10341"))
    assert a["days_in_group"]["numbers"] == {"days_in_group": 24, "warn_days": 14}
    assert a["spend_concentration"]["numbers"]["group_spend_share_pct"] == 66.67
    assert a["spend_concentration"]["numbers"]["limit_pct"] == 60.0
    assert "days_in_group" not in codes(row(b, "ONE10449"))


def test_concentration_needs_two_properties_in_the_group():
    admin = world()
    admin.tables["ads_insight_snapshots"] = [r for r in admin.tables["ads_insight_snapshots"] if r["object_id"] != "a2"]
    assert "spend_concentration" not in codes(row(service(admin).brief(org_id=ORG, week_start=WEEK), "ONE10341"))


def test_hook_below_20_alerts_and_never_counts_non_video_rows():
    b = service().brief(org_id=ORG, week_start=WEEK)
    a = codes(row(b, "ONE10449"))["hook_low"]
    assert a["numbers"] == {"hook_rate_pct": 10.0, "min_pct": 20.0}
    assert "hook_low" not in codes(row(b, "ONE10341"))


def test_ac4_no_chance_yet_guard_under_r20_suppresses_the_performance_alerts():
    admin = world()
    admin.tables["ads_insight_snapshots"] = [r for r in admin.tables["ads_insight_snapshots"] if r["object_id"] != "a2"] + [
        _daily(ORG, "a2", "ONE10449 | video", "s1", "c1", "2026-12-03", spend=19.99, leads=0, views_3s=1)]
    r = row(service(admin).brief(org_id=ORG, week_start=WEEK), "ONE10449")
    assert r["guard"]["no_chance_yet"] is True and r["week"]["spend_cents"] == 1999
    assert codes(r)["no_chance_yet"]["numbers"]["min_spend_cents"] == 2000
    assert not {"hook_low", "rotation_frequency", "cpl_above_band"} & set(codes(r))


def test_cpl_alert_reads_the_per_org_target_and_is_off_without_one():
    svc = service()
    assert "cpl_above_band" not in codes(row(svc.brief(org_id=ORG, week_start=WEEK), "ONE10449"))
    svc.brief_service._config_store.append(ORG, {"cpl_target_by_code": {"ONE10449": 500}}, created_by=None)
    r = row(svc.brief(org_id=ORG, week_start=WEEK), "ONE10449")
    assert codes(r)["cpl_above_band"]["numbers"] == {"cpl_cents": 1000, "target_cents": 500, "leads": 7}


def test_ac5_key_from_the_roster_first_the_name_is_a_flagged_fallback_and_codeless_spend_is_listed():
    admin = world()
    o = str(ORG)
    admin.tables["imovel_registry"] = [{"id": "reg1", "org_id": o, "codigo_canonical": "ONE10555"}]
    admin.tables["campanhas"] = [{"id": "k1", "org_id": o, "deleted_at": None}]
    admin.tables["campanha_imoveis"] = [{"campanha_id": "k1", "org_id": o, "imovel_ref_id": "reg1"}]
    admin.tables["campanha_veiculacoes"] = [{"id": "v1", "org_id": o, "campanha_id": "k1", "canal": "meta_ads", "nivel": "ad",
                                             "ref_codigo": "a9", "imovel_ref_id": None}]
    b = service(admin).brief(org_id=ORG, week_start=WEEK)
    assert row(b, "ONE10555")["key_source"] == "roster" and row(b, "ONE10555")["week"]["spend_cents"] == 3500
    assert row(b, "ONE10341")["key_source"] == "ad_name" and row(b, "ONE10341")["key_flags"] == ["key_from_ad_name"]
    assert b["unattributed"]["spend_cents"] == 0
    # no roster at all: the codeless ad is listed, its spend never lost
    b2 = service().brief(org_id=ORG, week_start=WEEK)
    assert b2["unattributed"]["spend_cents"] == 3500 and b2["unattributed"]["ads"][0]["ad_id"] == "a9"


def test_roster_wins_over_a_wrong_name_and_an_ambiguous_campanha_falls_back_to_the_name():
    admin = world()
    o = str(ORG)
    admin.tables["imovel_registry"] = [{"id": "reg1", "org_id": o, "codigo_canonical": "ONE10777"},
                                       {"id": "reg2", "org_id": o, "codigo_canonical": "ONE10888"}]
    admin.tables["campanhas"] = [{"id": "k1", "org_id": o, "deleted_at": None}]
    admin.tables["campanha_imoveis"] = [{"campanha_id": "k1", "org_id": o, "imovel_ref_id": "reg1"},
                                        {"campanha_id": "k1", "org_id": o, "imovel_ref_id": "reg2"}]
    admin.tables["campanha_veiculacoes"] = [
        {"id": "v1", "org_id": o, "campanha_id": "k1", "canal": "meta_ads", "nivel": "ad", "ref_codigo": "a1", "imovel_ref_id": "reg1"},
        {"id": "v2", "org_id": o, "campanha_id": "k1", "canal": "meta_ads", "nivel": "ad", "ref_codigo": "a2", "imovel_ref_id": None},
    ]
    b = service(admin).brief(org_id=ORG, week_start=WEEK)
    assert row(b, "ONE10777")["key_source"] == "roster"  # a1 is named ONE10341 but registered on ONE10777
    r2 = row(b, "ONE10449")  # a2: the campanha names two imoveis, the name picks neither -> name fallback, flagged
    assert r2["key_source"] == "ad_name" and "roster_ambiguous" in r2["key_flags"]


def test_ac6_other_objectives_are_a_separate_block_never_blended_into_cpl():
    b = service().brief(org_id=ORG, week_start=WEEK)
    (o,) = b["other_objectives"]
    assert o["property_code"] == "ONE10341" and o["objective"] == "OUTCOME_ENGAGEMENT" and o["spend_cents"] == 2800
    assert b["totals"]["cpl_cents"] == 1000


def test_ac7_coverage_says_when_days_are_missing():
    admin = world()
    admin.tables["ads_history_loads"][0]["date_until"] = "2026-12-01"
    b = service(admin).brief(org_id=ORG, week_start=WEEK)
    assert b["coverage"]["status"] == "partial"


def test_week_must_start_on_the_configured_weekday_and_not_in_the_future():
    svc = service()
    with pytest.raises(WeekError):
        svc.brief(org_id=ORG, week_start=date(2026, 11, 28))
    with pytest.raises(WeekError):
        svc.brief(org_id=ORG, week_start=date(2026, 12, 11))


def test_brief_never_writes():
    admin = world()
    service(admin).brief(org_id=ORG, week_start=WEEK)
    assert not admin.tables.get("ads_meeting_snapshots")


# ─── meetings: snapshot, decisions, outcomes, grading (AC8-AC14) ──────────────


def open_week(svc, week=WEEK):
    return svc.open_meeting(org_id=ORG, week_start=week, participants=[{"role": "gestor_trafego", "party": "senseys"}])


def test_ac10_opening_freezes_the_brief_once_and_the_brief_then_serves_the_snapshot():
    admin = world()
    svc = service(admin)
    meeting = open_week(svc)["meeting"]
    (snap,) = admin.tables["ads_meeting_snapshots"]
    assert snap["session_id"] == meeting["id"] and snap["week_start"] == "2026-11-27"
    assert snap["config_fingerprint"] == meeting["config_fingerprint"] and snap["brief"]["properties"]
    with pytest.raises(Exception) as e:
        open_week(svc)
    assert getattr(e.value, "status_code", None) == 409
    admin.tables["ads_insight_snapshots"] = []  # stored data moves; the meeting still shows what it saw
    again = svc.brief(org_id=ORG, week_start=WEEK)
    assert again["meeting"]["snapshot"] is True and row(again, "ONE10341")["week"]["spend_cents"] == 21000


def test_ac8_decision_trigger_is_captured_server_side_from_the_stored_brief():
    svc = service()
    m = open_week(svc)["meeting"]["id"]
    d = svc.record_decision(org_id=ORG, meeting_id=m, kind="trocar_criativo", reason_code="frequencia", owner_party="senseys",
                            owner_role="gestor_trafego", property_code="one10341", due_on=date(2026, 12, 10), text="trocar o video")
    assert d["status"] == "open" and d["owner_party"] == "senseys" and d["owner_role"] == "gestor_trafego"
    assert d["subjects"] == [{"kind": "imovel", "ref": "ONE10341"}, {"kind": "grupo", "ref": "s1"}]
    t = d["trigger"]
    assert (t["metric"], t["value"], t["window"], t["source"]) == ("frequency_period", 2.1, "week:2026-11-27..2026-12-03", "meeting_brief")
    assert t["captured_at"] and t["definition_version"].startswith("meeting-brief/v1;cfg:")
    assert d["review_on"]  # the organ derives the review date from the meeting date


def test_pedir_material_pedir_acesso_corrigir_cadastro_are_decision_kinds_not_tables():
    svc = service()
    m = open_week(svc)["meeting"]["id"]
    for kind in ("pedir_material", "pedir_acesso", "corrigir_cadastro"):
        d = svc.record_decision(org_id=ORG, meeting_id=m, kind=kind, reason_code="sem_material", owner_party="one",
                                property_code="ONE10449", due_on=date(2026, 12, 10))
        assert d["kind"] == kind and d["trigger"] is None  # sem_material names no trigger metric


def test_decision_vocabulary_and_party_are_closed_and_a_requested_metric_with_no_value_is_refused():
    svc = service()
    m = open_week(svc)["meeting"]["id"]
    with pytest.raises(Exception) as e:
        svc.record_decision(org_id=ORG, meeting_id=m, kind="inventado", reason_code="custo", owner_party="one")
    assert e.value.status_code == 422
    with pytest.raises(Exception) as e:
        svc.record_decision(org_id=ORG, meeting_id=m, kind="manter", reason_code="custo", owner_party="Fulano")
    assert e.value.status_code == 422
    with pytest.raises(Exception) as e:
        svc.record_decision(org_id=ORG, meeting_id=m, kind="manter", reason_code="outro", owner_party="one", property_code="ONE00000",
                            trigger_metric="cpl_cents")
    assert e.value.code == "gatilho_indisponivel"


def test_a_property_in_two_groups_needs_the_group():
    admin = world()
    o = str(ORG)
    admin.tables["ads_objects"] += [
        {"id": "o-s3", "org_id": o, "object_id": "s3", "level": "adset", "parent_id": "c1", "name": "Grupo Novo", "raw": {}},
        {"id": "o-a6", "org_id": o, "object_id": "a6", "level": "ad", "parent_id": "s3", "name": "ONE10341 novo", "raw": {}}]
    admin.tables["ads_insight_snapshots"] += [_daily(ORG, "a6", "ONE10341 novo", "s3", "c1", d, spend=3.0, leads=1) for d in _days(WEEK, 7)]
    svc = service(admin)
    m = open_week(svc)["meeting"]["id"]
    with pytest.raises(Exception) as e:
        svc.record_decision(org_id=ORG, meeting_id=m, kind="mover_grupo", reason_code="rodizio", owner_party="ambos",
                            property_code="ONE10341")
    assert e.value.code == "grupo_obrigatorio"
    d = svc.record_decision(org_id=ORG, meeting_id=m, kind="mover_grupo", reason_code="rodizio", owner_party="ambos",
                            property_code="ONE10341", group_id="s3")
    assert d["subjects"][1] == {"kind": "grupo", "ref": "s3"}


def test_ac13_outcomes_once_and_an_account_level_decision():
    svc = service()
    m = open_week(svc)["meeting"]["id"]
    d = svc.record_decision(org_id=ORG, meeting_id=m, kind="pausar", reason_code="custo", owner_party="one", property_code="ONE10449")
    assert svc.decision_outcome(org_id=ORG, decision_id=d["id"], outcome="done")["status"] == "done"
    with pytest.raises(Exception) as e:
        svc.decision_outcome(org_id=ORG, decision_id=d["id"], outcome="cancelled")
    assert e.value.status_code == 409
    d2 = svc.record_decision(org_id=ORG, meeting_id=m, kind="manter", reason_code="outro", owner_party="ambos")
    assert d2["subjects"][0]["kind"] == "conta"
    assert svc.decision_outcome(org_id=ORG, decision_id=d2["id"], outcome="not_done", note="sem tempo")["status"] == "not_done"


def _next_week_world():
    admin = world()
    svc = service(admin)
    m = open_week(svc)["meeting"]["id"]
    return admin, svc, m


def _add_next_week(admin, freq):
    for day in _days(date(2026, 12, 4), 7):
        admin.tables["ads_insight_snapshots"].append(_daily(ORG, "a1", "ONE10341 | video", "s1", "c1", day, spend=30.0, leads=3))
    admin.tables["ads_period_reach"].append({"id": "r9", "org_id": str(ORG), "level": "ad", "object_id": "a1", "period_kind": "week",
                                             "date_start": "2026-12-04", "date_stop": "2026-12-10", "reach": 5000,
                                             "impressions": 6000, "frequency": freq})
    admin.tables["ads_history_loads"][0]["date_until"] = "2026-12-10"


def test_previous_decisions_are_graded_automatically_from_stored_metrics_when_the_next_meeting_opens():
    admin, svc, m = _next_week_world()
    d = svc.record_decision(org_id=ORG, meeting_id=m, kind="trocar_criativo", reason_code="frequencia", owner_party="senseys",
                            property_code="ONE10341", due_on=date(2026, 12, 8))
    svc.decision_outcome(org_id=ORG, decision_id=d["id"], outcome="done")
    _add_next_week(admin, 1.2)
    nxt = date(2026, 12, 4)
    later = service(admin, now=datetime(2026, 12, 11, 10, tzinfo=timezone.utc), decisions=svc._decisions)
    preview = later.brief(org_id=ORG, week_start=nxt)["decisions"]["items"][0]
    assert preview["due_for_review"] and preview["grade_preview"]["grade"] == "improved" and preview["grade"] is None
    res = later.open_meeting(org_id=ORG, week_start=nxt)
    assert res["housekeeping"]["graded"] == [d["id"]]
    after = later.meeting(org_id=ORG, meeting_id=m)["decisions"][0]
    assert after["status"] == "graded" and after["grade"]["grade"] == "improved" and after["grade"]["after_value"] == 1.2
    assert after["trigger"]["value"] == 2.1  # the trigger stays as seen
    brief2 = later.brief(org_id=ORG, week_start=nxt)
    assert brief2["previous_week_start"] == "2026-11-27"
    assert row(brief2, "ONE10341")["previous"]["frequency_period"] == 2.1  # compared with the previous meeting's snapshot


def test_ac14_overdue_decision_is_marked_in_the_brief_and_flagged_once_on_the_next_open():
    admin, svc, m = _next_week_world()
    d = svc.record_decision(org_id=ORG, meeting_id=m, kind="pedir_material", reason_code="sem_material", owner_party="one",
                            due_on=date(2026, 12, 8))
    _add_next_week(admin, 1.2)
    nxt = date(2026, 12, 4)
    later = service(admin, now=datetime(2026, 12, 11, 10, tzinfo=timezone.utc), decisions=svc._decisions)
    assert later.brief(org_id=ORG, week_start=nxt)["decisions"]["overdue"] == [d["id"]]
    assert later.open_meeting(org_id=ORG, week_start=nxt)["housekeeping"]["flagged_overdue"] == [d["id"]]
    assert later.meeting(org_id=ORG, meeting_id=m)["decisions"][0]["follow_up_flagged"] is True


# ─── quality feedback (AC11) ─────────────────────────────────────────────────


def test_ac11_feedback_is_enum_only_needs_a_lead_and_append_only_with_supersedes():
    admin = world()
    svc = service(admin)
    m = open_week(svc)["meeting"]["id"]
    a = svc.record_feedback(org_id=ORG, meeting_id=m, property_code="one10341", quality="ruim", reason="perfil_errado",
                            actor_id=PESSOA.user_id)
    assert a["supersedes_id"] is None
    b = svc.record_feedback(org_id=ORG, meeting_id=m, property_code="ONE10341", quality="misto", reason="so_pesquisando")
    assert b["supersedes_id"] == admin.tables["ads_meeting_feedback"][0]["id"]
    assert len(admin.tables["ads_meeting_feedback"]) == 2  # nothing updated
    assert svc.meeting(org_id=ORG, meeting_id=m)["feedback"]["ONE10341"]["quality"] == "misto"
    for q, r in (("otimo", "outro"), ("bom", "texto livre")):
        with pytest.raises(Exception) as e:
            svc.record_feedback(org_id=ORG, meeting_id=m, property_code="ONE10341", quality=q, reason=r)
        assert e.value.status_code == 422
    with pytest.raises(Exception) as e:
        svc.record_feedback(org_id=ORG, meeting_id=m, property_code="ONE00000", quality="bom", reason="agendou_visita")
    assert e.value.code == "sem_leads"


# ─── text exports (AC12, AC16) ───────────────────────────────────────────────


def test_ac12_recap_text_has_the_composition_per_group_and_the_decisions_and_no_personal_data():
    svc = service()
    m = open_week(svc)["meeting"]["id"]
    svc.record_decision(org_id=ORG, meeting_id=m, kind="trocar_criativo", reason_code="frequencia", owner_party="senseys",
                        owner_role="gestor_trafego", property_code="ONE10341", due_on=date(2026, 12, 10))
    svc.record_feedback(org_id=ORG, meeting_id=m, property_code="ONE10449", quality="bom", reason="agendou_visita")
    txt = svc.recap_text(org_id=ORG, meeting_id=m)
    assert txt.startswith("PINGOS NOS IS - semana 27/11 a 03/12")
    assert "- Grupo Centro (Leads Centro)" in txt
    assert "ONE10341: R$ 210,00 na semana (66.67% do grupo), 24 dias no grupo" in txt
    assert "ONE10449: R$ 70,00 na semana (22.22% do grupo), 7 dias no grupo" in txt
    assert "- trocar_criativo | ONE10341 | motivo: frequencia | responsável: senseys/gestor_trafego | prazo: 10/12" in txt
    assert "- ONE10449: bom (agendou_visita)" in txt


def test_agenda_text_lists_the_alerts_with_their_numbers_and_pending_decisions():
    txt = service().agenda_text(org_id=ORG, week_start=WEEK)
    assert txt.startswith("PAUTA - semana 27/11 a 03/12")
    assert "ONE10341 [red] rotation_frequency:" in txt and "frequency_period=2.1" in txt
    assert "ONE10449 [warn] hook_low: hook_rate_pct=10.0, min_pct=20.0" in txt
    assert "- nenhuma pendente" in txt


# ─── per-org versioned config ────────────────────────────────────────────────


def test_config_is_versioned_append_only_and_its_fingerprint_rides_on_the_snapshot():
    admin = world()
    svc = service(admin)
    base = svc.brief(org_id=ORG, week_start=WEEK)["config"]
    assert base["version"] == 0 and base["thresholds"]["frequency_warn"] == 1.8 and base["thresholds"]["days_in_group_warn"] == 14
    cfg, v = svc.brief_service._config_store.append(ORG, {"frequency_warn": 1.5, "frequency_red": 2.5}, created_by=None)
    assert v == 1 and cfg.fingerprint() != base["fingerprint"]
    r = row(svc.brief(org_id=ORG, week_start=WEEK), "ONE10341")
    assert codes(r)["rotation_frequency"]["severity"] == "warn"  # 2.1 < red 2.5 now
    _, v2 = svc.brief_service._config_store.append(ORG, {"hook_rate_min_pct": 5.0}, created_by=None)
    assert v2 == 2 and [c["version"] for c in admin.tables["ads_meeting_configs"]] == [1, 2]
    assert admin.tables["ads_meeting_configs"][1]["config"]["frequency_warn"] == 1.5  # a version is readable alone
    meeting = open_week(svc)["meeting"]
    assert meeting["config_version"] == 2
    assert admin.tables["ads_meeting_snapshots"][0]["config_fingerprint"] == meeting["config_fingerprint"]


@pytest.mark.parametrize("bad", [{"nope": 1}, {"frequency_warn": 3.0, "frequency_red": 2.0}, {"hook_rate_min_pct": 150},
                                 {"cpl_target_by_code": {"ONE1": -5}}, {"hook_rate_min_pct": "abc"}])
def test_config_refuses_unknown_and_invalid_values(bad):
    with pytest.raises(ConfigError):
        service().brief_service._config_store.append(ORG, bad, created_by=None)


# ─── the routes: access tier + contract ──────────────────────────────────────

URL_BRIEF = f"{BASE}/brief?week_start=2026-11-27"
SOME = str(uuid4())
ROUTES = [
    ("get", URL_BRIEF, None), ("get", f"{BASE}/config", None), ("put", f"{BASE}/config", {"overrides": {}}),
    ("get", f"{BASE}/agenda.txt?week_start=2026-11-27", None), ("get", BASE, None), ("get", f"{BASE}/{SOME}", None),
    ("get", f"{BASE}/{SOME}/recap.txt", None), ("post", BASE, {"week_start": "2026-11-27"}),
    ("post", f"{BASE}/{SOME}/decisions", {"kind": "manter", "reason_code": "outro", "owner_party": "one"}),
    ("post", f"{BASE}/decisions/{SOME}/outcome", {"outcome": "done"}),
    ("post", f"{BASE}/{SOME}/feedback", {"property_code": "ONE1", "quality": "bom", "reason": "outro"}),
    ("post", f"{BASE}/{SOME}/close", None), ("post", f"{BASE}/{SOME}/reopen", None),
]


@contextlib.contextmanager
def como(ctx, *, svc=None, is_admin=True):
    from app.dependencies import get_auth_context, get_org_admin_check
    from app.main import app
    from app.modules.meta_ads.routers import meeting_router as r

    ov = {get_org_admin_check: lambda: (lambda _c, _r: is_admin), r.get_meeting_service: lambda: svc or service()}
    if ctx is not None:
        ov[get_auth_context] = lambda: ctx
    app.dependency_overrides.update(ov)
    try:
        yield TestClient(app)
    finally:
        for k in ov:
            app.dependency_overrides.pop(k, None)


def _call(c, method, url, body):
    return getattr(c, method)(url, **({"json": body} if body is not None else {}))


@pytest.mark.parametrize("method,url,body", ROUTES)
def test_every_route_without_a_credential_is_401(anon_client, method, url, body):
    assert _call(anon_client, method, url, body).status_code == 401


@pytest.mark.parametrize("method,url,body", ROUTES)
def test_a_person_who_is_not_org_admin_is_403(method, url, body):
    with como(PESSOA, is_admin=False) as c:
        assert _call(c, method, url, body).status_code == 403


def test_service_key_needs_org_id_and_a_person_cannot_name_another_org():
    with como(_chave()) as c:
        assert c.get(URL_BRIEF).status_code == 422
        assert c.get(f"{URL_BRIEF}&org_id={ORG}").status_code == 200
    with como(PESSOA) as c:
        assert c.get(f"{URL_BRIEF}&org_id={OTHER}").status_code == 403


def test_contract_flow_over_http():
    svc = service(world())
    with como(PESSOA, svc=svc) as c:
        brief = c.get(URL_BRIEF)
        assert brief.status_code == 200 and brief.json()["meeting"] is None
        assert c.get(f"{BASE}/brief?week_start=2026-11-28").status_code == 422  # not a Friday
        opened = c.post(BASE, json={"week_start": "2026-11-27", "participants": [{"role": "marketing", "party": "one"}]})
        assert opened.status_code == 201
        mid = opened.json()["meeting"]["id"]
        assert c.post(BASE, json={"week_start": "2026-11-27"}).status_code == 409
        dec = c.post(f"{BASE}/{mid}/decisions", json={"kind": "trocar_criativo", "reason_code": "frequencia", "owner_party": "senseys",
                                                      "property_code": "ONE10341", "due_on": "2026-12-10"})
        assert dec.status_code == 201 and dec.json()["trigger"]["value"] == 2.1
        assert c.post(f"{BASE}/{mid}/decisions", json={"kind": "manter", "reason_code": "custo", "owner_party": "one",
                                                       "trigger_value": 1}).status_code == 422  # the client cannot send the number
        assert c.post(f"{BASE}/{mid}/decisions", json={"kind": "manter", "reason_code": "custo", "owner_party": "Fulano"}).status_code == 422
        out = c.post(f"{BASE}/decisions/{dec.json()['id']}/outcome", json={"outcome": "done"})
        assert out.status_code == 200 and out.json()["status"] == "done"
        assert c.post(f"{BASE}/decisions/{dec.json()['id']}/outcome", json={"outcome": "cancelled"}).status_code == 409
        fb = c.post(f"{BASE}/{mid}/feedback", json={"property_code": "ONE10341", "quality": "ruim", "reason": "perfil_errado"})
        assert fb.status_code == 201
        assert c.post(f"{BASE}/{mid}/feedback", json={"property_code": "ONE10341", "quality": "ruim", "reason": "texto"}).status_code == 422
        recap = c.get(f"{BASE}/{mid}/recap.txt")
        assert recap.status_code == 200 and recap.headers["content-type"].startswith("text/plain") and "PINGOS NOS IS" in recap.text
        agenda = c.get(f"{BASE}/agenda.txt?week_start=2026-11-27")
        assert agenda.status_code == 200 and agenda.text.startswith("PAUTA")
        assert [m["week_start"] for m in c.get(BASE).json()["data"]] == ["2026-11-27"]
        detail = c.get(f"{BASE}/{mid}").json()
        assert detail["meeting"]["id"] == mid and len(detail["decisions"]) == 1 and detail["feedback"]["ONE10341"]["quality"] == "ruim"
        assert c.put(f"{BASE}/config", json={"overrides": {"frequency_warn": 1.6}}).json()["version"] == 1
        assert c.put(f"{BASE}/config", json={"overrides": {"bogus": 1}}).status_code == 422
        typed = c.put(f"{BASE}/config", json={"overrides": {"hook_rate_min_pct": "abc"}})
        assert typed.status_code == 422 and "a config value has the wrong type" in typed.text and "could not convert" not in typed.text
        assert c.get(f"{BASE}/config").json()["thresholds"]["frequency_warn"] == 1.6
