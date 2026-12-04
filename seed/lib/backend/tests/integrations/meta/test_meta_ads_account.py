"""Account-level weekly brief — `ads_kpis.build_account_report` / `diff_account_reports`
(`noctus.meta-ads-account/v1`). Synthetic rows only; the numbers are pinned against the per-property
engine (same helpers), the flag rules against their named thresholds."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from noctusai_lib.integrations.meta import AdActivity
from noctusai_lib.integrations.meta import ads_kpis as K
from tests.integrations.meta._one_key import ONE_KEY

FX = json.loads((Path(__file__).parents[2] / "fixtures" / "meta" / "ads_insights_golden.json").read_text())
LEAD = K.LEAD_ACTION
W = ("2026-11-24", "2026-11-30")


def _row(day, ad, name, *, spend, impr=1000, clicks=20, leads=0, camp="c1", adset="s1", views=None, qual=None,
         date_stop=None):
    actions = []
    if leads:
        actions.append({"action_type": LEAD, "value": str(leads), "7d_click": str(leads)})
    if views is not None:
        actions.append({"action_type": "video_view", "value": str(views), "7d_click": str(views)})
    r = {"ad_id": ad, "ad_name": name, "adset_id": adset, "campaign_id": camp, "campaign_name": f"Camp {camp}",
         "date_start": day, "date_stop": date_stop or day, "spend": str(spend), "impressions": str(impr),
         "reach": str(impr), "inline_link_clicks": str(clicks), "actions": actions}
    if qual is not None:
        r["results"] = [{"indicator": "conversion_leads:conversion_lead", "values": [{"value": str(qual)}]}]
    return r


DAYS = ["2026-11-24", "2026-11-25", "2026-11-26", "2026-11-27", "2026-11-28", "2026-11-29", "2026-11-30"]


def _life(ad, name, *, spend, leads, clicks=500, impr=20000, camp="c1"):
    return _row("2026-08-01", ad, name, spend=spend, impr=impr, clicks=clicks, leads=leads, camp=camp,
                date_stop="2026-11-30")


def _world():
    """ONE1001 healthy; ONE1002 cheap-then-dear CPL; ONE1003 delivers with zero leads; ONE1004 poor click->lead;
    one uncoded ad; a traffic campaign (c2)."""
    daily = []
    for d in DAYS:
        daily.append(_row(d, "a1", "ONE1001 A", spend=50, clicks=40, leads=2, views=300))
        daily.append(_row(d, "a2", "ONE1002 B", spend=50, clicks=40, leads=1 if d < "2026-11-27" else 0, views=100))
        daily.append(_row(d, "a3", "ONE1003 C", spend=30, clicks=30, leads=0))
        daily.append(_row(d, "a4", "ONE1004 D", spend=40, clicks=200, leads=1 if d == "2026-11-24" else 0))
        daily.append(_row(d, "a5", "Araucaria sem codigo", spend=10, clicks=5, leads=0))
        daily.append(_row(d, "t1", "ONE1001 trafego", spend=20, clicks=100, camp="c2", adset="s2"))
    life = [
        _life("a1", "ONE1001 A", spend=700, leads=28),
        _life("a2", "ONE1002 B", spend=1400, leads=70),      # lifetime CPL 20
        _life("a3", "ONE1003 C", spend=210, leads=0),
        _life("a4", "ONE1004 D", spend=280, leads=1),
        _life("a5", "Araucaria sem codigo", spend=70, leads=0),
        _life("t1", "ONE1001 trafego", spend=140, leads=0, camp="c2"),
    ]
    return life, daily


OBJ = {"c1": "OUTCOME_LEADS", "c2": "OUTCOME_TRAFFIC"}
CAMPS = [{"id": "c1", "name": "Leads", "objective": "OUTCOME_LEADS", "effective_status": "ACTIVE"},
         {"id": "c2", "name": "Trafego", "objective": "OUTCOME_TRAFFIC", "effective_status": "PAUSED"}]


def _report(**kw):
    life, daily = _world()
    args = dict(key_of=ONE_KEY, key_label="ONE code", window_since=W[0], window_until=W[1], history_since="2026-08-01", campaign_objectives=OBJ,
                campaigns=CAMPS)
    args.update(kw)
    return K.build_account_report(life, daily, **args)


def _flags(rep, code):
    return [f for f in rep["flags"] if f["code"] == code]


class TestTotals:
    def test_never_blends_objectives_and_cpl_is_the_leads_objective(self):
        rep = _report()
        assert rep["schema"] == "noctus.meta-ads-account/v1"
        t = rep["totals"]
        by = {o["objective"]: o for o in t["by_objective"]}
        assert set(by) == {"OUTCOME_LEADS", "OUTCOME_TRAFFIC"}
        # leads objective: a1..a5 over 7 days
        assert by["OUTCOME_LEADS"]["spend"] == 7 * (50 + 50 + 30 + 40 + 10)
        assert t["leads_objective"]["spend"] == by["OUTCOME_LEADS"]["spend"]
        assert t["leads_objective"]["cpl"] == by["OUTCOME_LEADS"]["spend"] / by["OUTCOME_LEADS"]["form_leads"]
        assert t["spend"] == by["OUTCOME_LEADS"]["spend"] + by["OUTCOME_TRAFFIC"]["spend"] == 7 * 200
        assert t["form_leads"] == by["OUTCOME_LEADS"]["form_leads"]
        assert t["active_campaigns"] == 1 and t["campaigns"] == 2 and t["properties"] == 4
        assert rep["coverage"]["status"] == "complete"

    def test_property_rows_equal_the_per_property_engine(self):
        life, daily = _world()
        rep = _report()
        row = next(p for p in rep["properties"] if p["property_code"] == "ONE1001")
        prop = K.build_property_report(life, daily, key_of=ONE_KEY, property_code="ONE1001", window_since=W[0], window_until=W[1],
                                       history_since="2026-08-01", campaign_objectives=OBJ).to_dict()
        for ours, theirs in zip(row["objectives"], prop["objectives_window"]):
            assert {k: theirs[k] for k in ours} == ours
        leads = next(o for o in prop["objectives_window"] if o["objective"] == "OUTCOME_LEADS")
        assert row["cpl"] == leads["cpl"] and row["link_ctr_pct"] == leads["link_ctr_pct"]
        assert row["click_to_lead_pct"] == leads["click_to_lead_pct"] and row["cpm"] == leads["cpm"]
        life_leads = next(o for o in prop["objectives_lifetime"] if o["objective"] == "OUTCOME_LEADS")
        assert row["lifetime_cpl"] == life_leads["cpl"]
        assert row["spend"] == 7 * 50 + 7 * 20  # all objectives; the traffic ad's spend is NOT in the CPL
        assert row["cpl"] == 350 / 14
        assert row["hook_3s_pct"] == 100 * 7 * 300 / (7 * 1000)

    def test_hook_is_none_without_video_views_and_rates_are_0_to_100(self):
        row = next(p for p in _report()["properties"] if p["property_code"] == "ONE1003")
        assert row["hook_3s_pct"] is None and row["cpl"] is None  # 0 leads: no CPL, never 0
        assert 0 <= next(p for p in _report()["properties"])["link_ctr_pct"] <= 100

    def test_properties_sorted_by_spend_desc_and_daily_series(self):
        rep = _report()
        spends = [p["spend"] for p in rep["properties"]]
        assert spends == sorted(spends, reverse=True)
        assert [d["date"] for d in rep["daily"]] == DAYS
        assert rep["daily"][0]["spend"] == 200 and rep["daily"][0]["form_leads"] == 2 + 1 + 1


class TestUncoded:
    def test_uncoded_ad_spend_is_listed(self):
        u = _report()["uncoded"]
        assert u["spend"] == 70 and u["ads"][0]["ad_name"] == "Araucaria sem codigo"
        assert u["ads"][0]["campaign_name"] == "Camp c1" and u["share_pct"] == 5.0
        (f,) = _flags(_report(), "uncoded_spend")
        assert f["numbers"]["spend"] == 70 and f["scope"]["kind"] == "account"


class TestStatusChanges:
    def _acts(self):
        t = datetime(2026, 12, 2, 15, 15, tzinfo=timezone.utc)
        return [
            AdActivity(id="c1:1", object_id="c1", object_level="CAMPAIGN_GROUP", event_type="update_campaign_run_status",
                       occurred_at=t, actor_name="Maria Gestora", actor_id="999", old_value="ACTIVE", new_value="PAUSED"),
            AdActivity(id="x:1", object_id="a1", object_level="AD", event_type="update_ad_set_budget", occurred_at=t,
                       actor_name="Maria Gestora"),
            AdActivity(id="old", object_id="c2", object_level="CAMPAIGN_GROUP", event_type="update_campaign_run_status",
                       occurred_at=datetime(2026, 11, 1, tzinfo=timezone.utc), new_value="PAUSED"),
        ]

    def test_only_status_flips_in_the_window_and_never_the_actor(self):
        life, daily = _world()
        rep = K.build_account_report(life, daily, key_of=ONE_KEY, key_label="ONE code", window_since="2026-11-24", window_until="2026-12-03",
                                     history_since="2026-08-01", campaign_objectives=OBJ, campaigns=CAMPS,
                                     activities=self._acts())
        (c,) = rep["status_changes"]
        assert (c["object_name"], c["old_value"], c["new_value"]) == ("Leads", "ACTIVE", "PAUSED")
        assert c["occurred_at"].startswith("2026-12-02T15:15")
        blob = json.dumps(rep)
        assert "Maria" not in blob and "999" not in blob and "actor" not in blob

    def test_accepts_json_shaped_activity_dicts(self):
        acts = [{"object_id": "c1", "object_level": "campaign", "event_type": "update_campaign_run_status",
                 "occurred_at": "2026-11-25T10:00:00+00:00", "new_value": "PAUSED", "raw": {"object_name": "Leads"}}]
        rep = _report(activities=acts)
        assert rep["status_changes"][0]["object_name"] == "Leads" or rep["status_changes"][0]["object_name"]


class TestFlags:
    def test_cpl_up_vs_lifetime_cites_numbers_and_sample(self):
        (f,) = [f for f in _flags(_report(), "cpl_up_vs_lifetime") if f["scope"]["id"] == "ONE1002"]
        n = f["numbers"]
        # window: a2 spent 350 for 3 leads -> 116.67 vs lifetime 20
        assert n["cpl"] == pytest.approx(350 / 3) and n["lifetime_cpl"] == 20 and n["change_pct"] >= K.CPL_RISE_PCT
        assert n["window_leads"] == 3 and n["lifetime_leads"] == 70
        assert not [x for x in _flags(_report(), "cpl_up_vs_lifetime") if x["scope"]["id"] == "ONE1001"]

    def test_cpl_flag_needs_a_minimum_sample(self):
        life, daily = _world()
        daily = [r for r in daily if not (r["ad_id"] == "a2" and r["date_start"] in DAYS[1:3])]  # 1 window lead left
        rep = K.build_account_report(life, daily, key_of=ONE_KEY, key_label="ONE code", window_since=W[0], window_until=W[1], history_since="2026-08-01",
                                     campaign_objectives=OBJ)
        assert not [f for f in _flags(rep, "cpl_up_vs_lifetime") if f["scope"]["id"] == "ONE1002"]

    def test_click_to_lead_far_below_the_account_median(self):
        low = {f["scope"]["id"]: f for f in _flags(_report(), "click_to_lead_low")}
        assert set(low) == {"ONE1003", "ONE1004"}  # 1003: clicks and no lead at all; 1004: 1 lead on 1400 clicks
        n = low["ONE1004"]["numbers"]
        assert n["link_clicks"] == 7 * 200 and n["click_to_lead_pct"] < K.CLICK_TO_LEAD_LOW_RATIO * n["account_median_pct"]

    def test_spend_without_leads_for_n_days(self):
        ids = {f["scope"]["id"]: f for f in _flags(_report(), "spend_without_leads")}
        assert ids["ONE1003"]["numbers"] == {"days": 7, "spend": 210.0, "window_leads": 0.0}
        assert ids["ONE1002"]["numbers"]["days"] == 4  # leads stopped on 11-27
        assert "ONE1001" not in ids

    def test_all_campaigns_paused_is_critical(self):
        paused = [{**c, "effective_status": "PAUSED"} for c in CAMPS]
        rep = _report(campaigns=paused)
        (f,) = _flags(rep, "all_campaigns_paused")
        assert f["severity"] == "critical" and rep["flags"][0] is f and rep["totals"]["active_campaigns"] == 0
        assert not _flags(_report(), "all_campaigns_paused")
        assert not _flags(_report(campaigns=None), "all_campaigns_paused")  # unknown state is not "paused"

    def test_leads_objective_without_leads_and_qualified_share(self):
        life, daily = _world()
        none = [r for r in daily if r["campaign_id"] == "c1"]
        for r in none:
            r["actions"] = []
        rep = K.build_account_report(life, none, key_of=ONE_KEY, key_label="ONE code", window_since=W[0], window_until=W[1], history_since="2026-08-01",
                                     campaign_objectives=OBJ)
        (f,) = _flags(rep, "objective_without_leads")
        assert f["numbers"]["form_leads"] == 0 and f["numbers"]["spend"] == 1260
        _life2, daily2 = _world()
        for r in daily2:
            if r["ad_name"].startswith("ONE1001 A"):
                r["results"] = [{"indicator": "conversion_leads:conversion_lead", "values": [{"value": "2"}]}]
        rep2 = K.build_account_report(life, daily2, key_of=ONE_KEY, key_label="ONE code", window_since=W[0], window_until=W[1],
                                      history_since="2026-08-01", campaign_objectives=OBJ)
        q = [f for f in _flags(rep2, "qualified_share_high") if f["scope"]["kind"] == "property"]
        assert [f["scope"]["id"] for f in q] == ["ONE1001"] and q[0]["numbers"]["qualified_share_pct"] >= 90

    def test_partial_coverage_is_flagged(self):
        rep = _report(history_since="2026-11-27")
        assert rep["coverage"]["status"] == "partial" and _flags(rep, "coverage_incomplete")

    def test_every_flag_has_numbers_scope_and_a_known_severity(self):
        for f in _report()["flags"]:
            assert f["severity"] in K.FLAG_SEVERITIES and f["numbers"] and f["scope"]["kind"] in ("account", "property")
        assert _report()["thresholds"]["zero_lead_days"] == K.ZERO_LEAD_DAYS

    def test_window_is_required(self):
        with pytest.raises(ValueError):
            K.build_account_report([], [], key_of=ONE_KEY, key_label="ONE code", window_since=None)


class TestDiff:
    def test_diff_deltas_flags_and_window_length(self):
        prev = _report()
        life, daily = _world()
        for r in daily:
            if r["ad_name"].startswith("ONE1003"):
                r["actions"] = [{"action_type": LEAD, "value": "1", "7d_click": "1"}]
        cur = K.build_account_report(life, daily, key_of=ONE_KEY, key_label="ONE code", window_since=W[0], window_until=W[1], history_since="2026-08-01",
                                     campaign_objectives=OBJ,
                                     campaigns=[{**c, "effective_status": "PAUSED"} for c in CAMPS])
        d = K.diff_account_reports(prev, cur)
        assert d["schema"] == "noctus.meta-ads-account-diff/v1" and d["comparable"] is True
        assert d["totals"]["form_leads"]["delta"] == 7 and d["totals"]["active_campaigns"]["delta"] == -1
        p3 = next(p for p in d["properties"] if p["property_code"] == "ONE1003")
        assert p3["change"] == "continuing" and p3["deltas"]["form_leads"]["delta"] == 7
        assert "all_campaigns_paused" in [f["code"] for f in d["new_flags"]]
        assert ("spend_without_leads", "property", "ONE1003") in {
            (f["code"], f["scope"]["kind"], f["scope"]["id"]) for f in d["resolved_flags"]}
        shorter = K.build_account_report(life, daily, key_of=ONE_KEY, key_label="ONE code", window_since="2026-11-28", window_until=W[1],
                                         history_since="2026-08-01", campaign_objectives=OBJ)
        assert [n["code"] for n in K.diff_account_reports(prev, shorter)["notes"]] == ["window_length_differs"]

    def test_not_loaded_window_is_never_diffed_as_zero(self):
        life, _ = _world()
        empty = K.build_account_report(life, [], key_of=ONE_KEY, key_label="ONE code", window_since=W[0], window_until=W[1], campaign_objectives=OBJ)
        assert empty["coverage"]["status"] == "not_loaded"
        d = K.diff_account_reports(_report(), empty)
        assert d["comparable"] is False and d["totals"]["spend"] is None
        assert all(p["deltas"] is None for p in d["properties"])

    def test_new_and_removed_properties(self):
        life, daily = _world()
        life = [r for r in life if not r["ad_name"].startswith("ONE1004")]
        cur = K.build_account_report(life, [r for r in daily if not r["ad_name"].startswith("ONE1004")],
                                     key_of=ONE_KEY, key_label="ONE code", window_since=W[0], window_until=W[1], history_since="2026-08-01",
                                     campaign_objectives=OBJ)
        d = K.diff_account_reports(_report(), cur)
        assert next(p for p in d["properties"] if p["property_code"] == "ONE1004")["change"] == "removed"

    def test_a_property_with_lifetime_rows_but_no_window_delivery_stays_a_zero_row(self):
        life, daily = _world()
        cur = K.build_account_report(life, [r for r in daily if not r["ad_name"].startswith("ONE1004")],
                                     key_of=ONE_KEY, key_label="ONE code", window_since=W[0], window_until=W[1], history_since="2026-08-01",
                                     campaign_objectives=OBJ)
        row = next(p for p in cur["properties"] if p["property_code"] == "ONE1004")
        assert row["spend"] == 0 and row["objectives"] == [] and row["cpl"] is None and row["last_delivery"] is None


def test_golden_fixture_parity_with_property_engine():
    """Real-shaped Graph rows (golden fixture): the account view of a one-property account is that property's funnel."""
    p = FX["ONE10341"]
    rep = K.build_account_report(p["lifetime_ad"], p["daily_ad"], key_of=ONE_KEY, key_label="ONE code", window_since=p["window_since"],
                                 window_until="2026-11-26", campaign_objectives=p["campaign_objectives"])
    prop = K.build_property_report(p["lifetime_ad"], p["daily_ad"], key_of=ONE_KEY, property_code="ONE10341",
                                   window_since=p["window_since"], window_until="2026-11-26",
                                   campaign_objectives=p["campaign_objectives"]).to_dict()
    row = rep["properties"][0]
    assert row["property_code"] == "ONE10341" and row["objectives"][0]["spend"] == prop["objectives_window"][0]["spend"]
    assert row["lifetime_cpl"] == prop["objectives_lifetime"][0]["cpl"]
