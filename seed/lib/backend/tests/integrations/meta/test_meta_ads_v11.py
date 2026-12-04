"""Meta ads analytics — contract v1.1 (2026-12-02, slice meta-ads-p2r-seed).

Pins: ad-set settings mapping + report section, data coverage, unique labels
+ delivery span, fatigue periods clamped to delivery (never overlapping),
per-window form leads + mixed-attribution note, why-null reasons, the
campaign scope, `diff_reports`, and non-silent Graph paging (typed
truncation, one retry layer). Fixture `ONE10449_live_2026_12_01` is a real
Graph v25 pull with synthetic ids (see the fixture's `_source`).
"""

from __future__ import annotations

import json
from datetime import date, datetime, timezone
from pathlib import Path
from unittest.mock import patch

import httpx
import pytest

from noctusai_lib.integrations.meta import (
    FakeMetaAdapter,
    MetaGraphError,
    MetaPagingTruncated,
    ad_analytics_row_from_body,
)
from noctusai_lib.integrations.meta import _meta_api
from noctusai_lib.integrations.meta import ads_kpis as K
from tests.integrations.meta._one_key import ONE_KEY
from noctusai_lib.integrations.meta.mappers import ad_set_from_body

FX = json.loads((Path(__file__).parents[2] / "fixtures" / "meta" / "ads_insights_golden.json").read_text())
LIVE = FX["ONE10449_live_2026_12_01"]
P49 = FX["ONE10449"]


def _report(**kw):
    args = dict(
        key_of=ONE_KEY, property_code="ONE10449", window_since="2026-11-01", window_until="2026-12-01",
        history_since=LIVE["history_since"], breakdown_rows=LIVE["breakdowns_window"],
        campaign_objectives=LIVE["campaign_objectives"], adsets=LIVE["adsets"],
        ad_statuses={a["id"]: a["effective_status"] for a in LIVE["ads"]},
    )
    args.update(kw)
    return K.build_property_report(LIVE["lifetime_ad"], LIVE["daily_ad"], **args)


def _day(d, ad="1", spend=10.0, impr=100, leads=0, adset="s1", camp="c1", name="ONE1001 A"):
    return {"ad_id": ad, "ad_name": name, "adset_id": adset, "campaign_id": camp,
            "date_start": d, "date_stop": d, "spend": str(spend), "impressions": str(impr),
            "reach": str(impr), "inline_link_clicks": "1",
            "actions": [{"action_type": K.LEAD_ACTION, "value": str(leads), "7d_click": str(leads)}] if leads else []}


# ─── item 1: ad-set settings ──────────────────────────────────────────────


class TestAdSetMapper:
    def test_live_lead_adset_settings(self):
        lead = next(s for s in LIVE["adsets"] if s["optimization_goal"] == "QUALITY_LEAD")
        a = ad_set_from_body(lead)
        assert a.destination_type == "ON_AD" and a.bid_strategy == "LOWEST_COST_WITHOUT_CAP"
        assert a.lifetime_budget is None  # Graph "0" = not set
        assert a.attribution_windows == ("1d_click",)
        assert a.learning_stage is not None and a.learning_stage.status is None  # v25 omits it here
        assert isinstance(a.learning_stage.last_significant_edit, datetime)
        assert a.placements.publisher_platforms == ("instagram",) and not a.placements.automatic
        assert a.audience.age_min == 25 and a.audience.age_max == 65
        assert "custom_locations" in a.audience.geo  # kinds + counts, never coordinates
        assert a.campaign.objective == "OUTCOME_LEADS" and a.campaign.cbo is False

    def test_cbo_and_genders(self):
        a = ad_set_from_body({"id": "1", "targeting": {"genders": [2]},
                              "campaign": {"id": "c", "daily_budget": "5000"}})
        assert a.campaign_id == "c" and a.campaign.cbo is True and a.audience.genders == "female"
        assert ad_set_from_body({"id": "1"}).campaign is None

    def test_report_adsets_section_and_stub_for_missing_settings(self):
        d = _report().to_dict()
        assert set(d["adsets"]) == {r["adset_id"] for r in LIVE["lifetime_ad"]}
        s = next(v for v in d["adsets"].values() if v["optimization_goal"] == "QUALITY_LEAD")
        assert s["settings_loaded"] and s["attribution"]["setting"] == "1d_click"
        assert s["campaign"]["cbo"] is False and s["daily_budget_minor"] == 8500
        d2 = _report(adsets=LIVE["adsets"][:1]).to_dict()
        missing = [k for k, v in d2["adsets"].items() if not v["settings_loaded"]]
        assert len(missing) == 1
        assert any(n["code"] == "adset_settings_missing" and n["adset_ids"] == missing for n in d2["notes"])


# ─── item 2: coverage ─────────────────────────────────────────────────────


class TestCoverage:
    rows = [_day("2026-11-10"), _day("2026-11-12")]

    def test_history_before_window_is_complete_and_fills_zero_days(self):
        rep = K.build_property_report(self.rows, self.rows, key_of=ONE_KEY, property_code="ONE1001", window_since="2026-11-09",
                                      window_until="2026-11-12", history_since="2026-11-01")
        assert rep.coverage.status == "complete" and rep.coverage.days_with_rows == 2
        assert [(p.date, p.has_rows) for p in rep.daily] == [
            ("2026-11-09", False), ("2026-11-10", True), ("2026-11-11", False), ("2026-11-12", True)]
        assert rep.objectives_window[0].coverage_status == "complete"

    def test_history_inside_window_is_partial(self):
        c = K.coverage(self.rows, window_since="2026-11-01", window_until="2026-11-12", history_since="2026-11-10")
        assert c.status == "partial" and c.covered_since == "2026-11-10" and c.window_days == 12

    def test_no_rows_is_not_loaded_never_zero(self):
        rep = K.build_property_report(self.rows, [], key_of=ONE_KEY, property_code="ONE1001", window_since="2026-11-01",
                                      window_until="2026-11-05")
        assert rep.coverage.status == "not_loaded"
        assert rep.objectives_window == () and rep.daily == ()
        assert any(n["code"] == "coverage_not_loaded" for n in rep.to_dict()["notes"])

    def test_gaps_without_history_since_are_partial(self):
        c = K.coverage(self.rows, window_since="2026-11-10", window_until="2026-11-12")
        assert c.status == "partial" and c.history_since is None
        assert K.coverage(self.rows, window_since="2026-11-10", window_until="2026-11-10").status == "complete"
        assert K.coverage(self.rows, window_since="2026-11-01", window_until="2026-11-05",
                          history_since="2026-12-01").status == "not_loaded"


# ─── item 3: duplicate names, delivery span ───────────────────────────────


class TestLabels:
    def test_live_duplicates_get_id_suffix_only_on_collision(self):
        d = _report().to_dict()
        labels = [a["label"] for a in d["ads"]]
        assert len(set(labels)) == len(labels) == 12
        by_id = {a["ad_id"]: a for a in d["ads"]}
        assert by_id["922041"]["label"] == "ONE10449 Host"  # unique name stays bare
        assert by_id["922051"]["label"].startswith("ONE10449 MESCLADO · ")  # case-insensitive clash
        assert any(n["code"] == "duplicate_ad_names" for n in d["notes"])

    def test_suffix_grows_until_unique(self):
        out = K.unique_labels([("1000001", "X"), ("2000001", "x"), ("3", None)])
        assert out["3"] == "3" and out["1000001"] != out["2000001"]

    def test_delivery_span_vs_query_range(self):
        a = next(x for x in _report().ads if x.ad_id == "922061")  # Host v2
        assert (a.first_delivery, a.last_delivery) == ("2026-11-23", "2026-11-25")
        assert a.query_since == a.date_start and a.query_until == a.date_stop
        assert a.query_since < a.first_delivery


# ─── item 4: fatigue periods ──────────────────────────────────────────────


class TestFatigueClamp:
    def test_host_v2_periods_never_overlap_nor_pass_delivery(self):
        # Bug: baseline 11-23..11-29 and recent 11-19..11-25 for 3 days of delivery.
        host_v2 = [r for r in P49["daily_ad"] if r["ad_name"] == "ONE10449 Host v2"]
        (f,) = K.fatigue(host_v2, until="2026-11-25")
        assert f.sufficient_history is False and f.signals == ()
        assert (f.baseline.start, f.baseline.end) == ("2026-11-23", "2026-11-25")
        assert f.recent.start is None and f.recent.end is None
        assert "3 day(s)" in f.reason and "no days left" in f.reason

    def test_partial_overlap_case_splits_after_baseline(self):
        rows = [_day(f"2026-11-{i:02d}") for i in range(1, 11)]
        (f,) = K.fatigue(rows)
        assert f.baseline.end == "2026-11-07" and f.recent.start == "2026-11-08"
        assert f.recent.end == "2026-11-10" and not f.sufficient_history

    def test_until_cuts_later_rows(self):
        rows = [_day(f"2026-11-{i:02d}") for i in range(1, 21)]
        (f,) = K.fatigue(rows, until="2026-11-14")
        assert f.last_delivery == "2026-11-14" and f.recent.end == "2026-11-14"
        assert f.sufficient_history is True


# ─── item 5: per-window leads, mixed attribution ──────────────────────────


class TestAttributionWindows:
    def test_form_leads_by_window_absent_is_zero(self):
        a = next(x for x in _report().ads if x.ad_id == "922071")  # v3 1 pessoal
        assert a.form_leads == 2.0
        assert a.form_leads_by_window == {"1d_click": 1.0, "7d_click": 1.0, "1d_view": 1.0}
        b = next(x for x in _report().ads if x.ad_id == "922101")
        assert b.form_leads_by_window == {"1d_click": 0.0, "7d_click": 0.0, "1d_view": 0.0}

    def test_mixed_attribution_note(self):
        sets = [dict(s) for s in LIVE["adsets"]]
        sets[0]["attribution_spec"] = [{"event_type": "CLICK_THROUGH", "window_days": 7},
                                       {"event_type": "VIEW_THROUGH", "window_days": 1}]
        notes = _report(adsets=sets).to_dict()["notes"]
        mixed = next(n for n in notes if n["code"] == "mixed_attribution")
        assert set(mixed["settings"]) == {"1d_click", "7d_click+1d_view"}
        assert not any(n["code"] == "mixed_attribution" for n in _report().to_dict()["notes"])


# ─── item 6: why a value is null ──────────────────────────────────────────


class TestUnavailable:
    def test_reasons_are_explicit_and_noted(self):
        d = _report().to_dict()
        traffic = next(a for a in d["ads"] if a["ad_id"] == "922011")
        assert traffic["result"] is not None and "result" not in traffic["unavailable"]
        lead = next(a for a in d["ads"] if a["ad_id"] == "922041")
        assert lead["outbound_clicks"] is None and lead["unavailable"]["outbound_clicks"] == "omitted_by_graph"
        assert lead["unavailable"]["result"] == "not_returned_by_graph"
        codes = {n["field"]: n["reason"] for n in d["notes"] if n["code"] == "field_unavailable"}
        assert codes["result"] == "not_returned_by_graph"
        assert set(K.UNAVAILABLE_REASONS) >= set(codes.values())


# ─── item 7: campaign scope ───────────────────────────────────────────────


class TestCampaignReport:
    def test_same_engine_cut_by_campaign(self):
        rep = K.build_campaign_report(LIVE["lifetime_ad"], LIVE["daily_ad"], key_of=ONE_KEY, campaign_id="920021",
                                      campaign_objectives=LIVE["campaign_objectives"], adsets=LIVE["adsets"],
                                      history_since=LIVE["history_since"], window_since="2026-11-01",
                                      window_until="2026-12-01")
        d = rep.to_dict()
        assert d["schema"] == K.SCHEMA and d["scope"] == {"kind": "campaign", "id": "920021"}
        assert len(d["ads"]) == 11 and {a["campaign_id"] for a in d["ads"]} == {"920021"}
        assert d["pools"] == {} and d["property_code"] is None
        assert [p["property_code"] for p in d["by_property"]] == ["ONE10449"]
        with pytest.raises(ValueError):
            K.build_campaign_report([], campaign_id="")


# ─── item 8: run-over-run diff ────────────────────────────────────────────


class TestDiffReports:
    def _pair(self):
        prev = _report(window_since="2026-11-01", window_until="2026-11-29").to_dict()
        prev["ads"] = [a for a in prev["ads"] if a["ad_id"] not in ("922101", "922111")]
        for a in prev["ads"]:
            if a["ad_id"] == "922071":
                a["effective_status"] = "ACTIVE"
        return prev, _report().to_dict()

    def test_ad_deltas_new_and_paused(self):
        prev, cur = self._pair()
        prev_spend = next(a for a in prev["ads"] if a["ad_id"] == "922041")
        prev_spend["spend"] = prev_spend["spend"] - 10
        diff = K.diff_reports(prev, cur)
        assert diff["schema"] == K.DIFF_SCHEMA
        assert diff["new_ads"] == ["922101", "922111"] and diff["removed_ads"] == []
        assert diff["paused_ads"] == ["922071"]
        host = next(a for a in diff["ads"] if a["ad_id"] == "922041")
        assert host["change"] == "continuing" and host["deltas"]["spend"]["delta"] == pytest.approx(10)
        assert diff["objectives_window"][0]["comparable"] is True

    def test_not_loaded_window_is_never_diffed_as_zero(self):
        prev, cur = self._pair()
        prev["coverage"]["status"] = "not_loaded"
        diff = K.diff_reports(prev, cur)
        assert all(o["comparable"] is False and o["deltas"] is None for o in diff["objectives_window"])
        assert any(n["code"] == "window_not_comparable" for n in diff["notes"])
        prev.pop("coverage")  # a v1 report: unknown, still comparable but flagged
        diff = K.diff_reports(prev, cur)
        assert diff["previous"]["coverage_status"] == "unknown"
        assert diff["objectives_window"][0]["partial"] is True


# ─── item 9: paging is never silently truncated; one retry layer ──────────


class _Resp:
    def __init__(self, payload, status_code=200, headers=None):
        self._payload, self.status_code, self.headers = payload, status_code, headers or {}

    def json(self):
        return self._payload

    @property
    def text(self):
        return json.dumps(self._payload)


def _page(i, nxt=True):
    return _Resp({"data": [{"i": i}], "paging": {"next": f"https://graph.facebook.com/n{i}"} if nxt else {}})


class TestGraphPaged:
    def test_truncation_raises_typed_error(self):
        with patch.object(httpx, "get", side_effect=[_page(i) for i in range(5)]):
            with pytest.raises(MetaPagingTruncated) as ei:
                _meta_api.graph_paged("act_1/ads", access_token="x", max_pages=3)
        assert isinstance(ei.value, MetaGraphError)
        assert ei.value.pages == 3 and len(ei.value.rows) == 3

    def test_limit_stops_paging_without_error(self):
        with patch.object(httpx, "get", side_effect=[_page(i) for i in range(5)]) as g:
            rows = _meta_api.graph_paged("act_1/ads", access_token="x", max_pages=3, limit=2)
        assert rows == [{"i": 0}, {"i": 1}] and g.call_count == 2

    def test_throttled_next_page_retries_once_not_the_walk(self):
        throttle = _Resp({"error": {"message": "limit", "code": 80002}}, 400, headers={"Retry-After": "1"})
        seq = [_page(0), throttle, _page(1, nxt=False)]
        with patch.object(httpx, "get", side_effect=seq) as g:
            rows = _meta_api.graph_paged("act_1/ads", access_token="x")
        assert rows == [{"i": 0}, {"i": 1}] and g.call_count == 3

    def test_default_safety_is_far_above_any_report(self):
        assert _meta_api.MAX_PAGES_SAFETY >= 1000


# ─── fake adapter: granularity filters ────────────────────────────────────


class TestFakeGranularity:
    def test_daily_vs_aggregate_and_time_range(self):
        life = [ad_analytics_row_from_body(r, level="ad") for r in LIVE["lifetime_ad"]]
        daily = [ad_analytics_row_from_body(r, level="ad") for r in LIVE["daily_ad"]]
        fake = FakeMetaAdapter().seed(ad_account_insights={"act_1": life + daily})
        assert len(fake.ad_account_insights("1")) == 12
        got = fake.ad_account_insights("1", time_increment=1,
                                       time_range=(date(2026, 11, 23), date(2026, 11, 25)))
        assert got and all("2026-11-23" <= r.date_start <= "2026-11-25" for r in got)
        assert len(fake.ad_account_insights("1", time_increment=1)) == len(daily)

    def test_fake_serves_adset_settings(self):
        a = ad_set_from_body(LIVE["adsets"][0])
        fake = FakeMetaAdapter().seed(ad_sets_by_account={"act_1": [a]})
        got = fake.list_ad_sets("act_1")
        assert got[0].attribution_spec == a.attribution_spec and got[0].campaign == a.campaign

def test_learning_edit_is_utc():
    a = ad_set_from_body({"id": "1", "learning_stage_info": {"last_sig_edit_ts": 0}})
    assert a.learning_stage.last_significant_edit == datetime(1970, 1, 1, tzinfo=timezone.utc)
