"""F1-C1 -- append-only structure history (`ads_object_observations`) and period reach (`ads_period_reach`).

Seams: `FakeAdminClient` + scripted adapters; nothing of ours is patched."""
from __future__ import annotations

from datetime import date, datetime
from uuid import UUID
from zoneinfo import ZoneInfo

import pytest

from noctusai_lib.integrations.meta import Ad, AdCampaign, AdSet, MetaGraphError
from noctusai_lib.integrations.meta._meta_api import MetaRetryLater

from app.modules.meta_ads.services.ads_sync_service import AdsSyncService, AdsSyncServiceError, closed_weeks
from tests.support.meta_ads_fakes import FakeAdminClient

ORG = UUID("6dd73140-74a4-41c6-aeff-bc94b5312b53")
ACT = "act_123"


class _Hier:
    def __init__(self, *, camp_budget=1000, adset_budget=500, name="ONE1234 | a", creative="cr1", status="ACTIVE"):
        self.camp_budget, self.adset_budget, self.name, self.creative, self.status = (
            camp_budget, adset_budget, name, creative, status)

    def list_ad_campaigns(self, _a):
        return [AdCampaign(id="c1", name="camp", objective="OUTCOME_LEADS", status="ACTIVE",
                           effective_status="ACTIVE", daily_budget=self.camp_budget)]

    def list_ad_sets(self, _a):
        return [AdSet(id="as1", name="set", status="ACTIVE", effective_status="ACTIVE", campaign_id="c1",
                      daily_budget=self.adset_budget, optimization_goal="LEAD_GENERATION",
                      bid_strategy="LOWEST_COST_WITHOUT_CAP")]

    def list_ads(self, _a):
        return [Ad(id="a1", name=self.name, status=self.status, effective_status=self.status, adset_id="as1",
                   creative_id=self.creative,
                   creative_object_story_spec={"video_data": {"video_id": "v9"}})]


def _sync(svc, hier):
    return svc.sync_hierarchy(org_id=ORG, adapter=hier, ad_account_id=ACT)


def _obs(admin, object_id):
    return [r for r in admin.tables["ads_object_observations"] if r["object_id"] == object_id]


def test_first_sync_writes_a_baseline_observation_per_object_with_budgets_and_video():
    admin = FakeAdminClient()
    _sync(AdsSyncService(admin_supabase=admin), _Hier())
    assert {r["object_id"] for r in admin.tables["ads_object_observations"]} == {"c1", "as1", "a1"}
    (camp,) = _obs(admin, "c1")
    assert camp["daily_budget_cents"] == 1000 and camp["level"] == "campaign"  # CBO budget at campaign level
    (aset,) = _obs(admin, "as1")
    assert aset["bid_strategy"] == "LOWEST_COST_WITHOUT_CAP" and aset["optimization_goal"] == "LEAD_GENERATION"
    assert aset["parent_id"] == "c1"
    (ad,) = _obs(admin, "a1")
    assert ad["creative_id"] == "cr1" and ad["video_id"] == "v9" and ad["parent_id"] == "as1"
    assert ad["content_hash"] and ad["observed_at"]


def test_unchanged_resync_appends_nothing():
    admin = FakeAdminClient()
    svc = AdsSyncService(admin_supabase=admin)
    _sync(svc, _Hier())
    n = len(admin.tables["ads_object_observations"])
    _sync(svc, _Hier())
    assert len(admin.tables["ads_object_observations"]) == n


def test_a_change_appends_a_row_and_keeps_the_old_one():
    admin = FakeAdminClient()
    svc = AdsSyncService(admin_supabase=admin)
    _sync(svc, _Hier())
    _sync(svc, _Hier(creative="cr2", adset_budget=800))
    assert [r["creative_id"] for r in _obs(admin, "a1")] == ["cr1", "cr2"]
    assert [r["daily_budget_cents"] for r in _obs(admin, "as1")] == [500, 800]
    assert len(_obs(admin, "c1")) == 1  # campaign untouched
    _sync(svc, _Hier(creative="cr1", adset_budget=500))  # a revert is history too
    assert [r["creative_id"] for r in _obs(admin, "a1")] == ["cr1", "cr2", "cr1"]


def test_observations_use_no_extra_graph_read():
    calls = []

    class _Counting(_Hier):
        def list_ads(self, a):
            calls.append("ads")
            return super().list_ads(a)

    _sync(AdsSyncService(admin_supabase=FakeAdminClient()), _Counting())
    assert calls == ["ads"]


def test_sync_hierarchy_returns_how_many_observations_it_appended():
    """2026-12-15: the run log never said how many structure-history rows a sync wrote, so a week of
    'unchanged' looked exactly like 'the step is broken'. The count rides on the returned counts."""
    admin = FakeAdminClient()
    svc = AdsSyncService(admin_supabase=admin)
    assert _sync(svc, _Hier())["observations"] == 3  # baseline: campaign + ad set + ad
    assert _sync(svc, _Hier())["observations"] == 0  # nothing changed
    assert _sync(svc, _Hier(status="PAUSED"))["observations"] == 1  # only the ad changed


# --- period reach ---------------------------------------------------------

def test_closed_weeks_are_friday_to_thursday_in_the_account_timezone():
    now = datetime(2026, 12, 4, 2, 30, tzinfo=ZoneInfo("UTC"))  # = Thu 2026-12-03 23:30 in Sao Paulo
    assert closed_weeks(now, "America/Sao_Paulo", 2) == [
        (date(2026, 11, 20), date(2026, 11, 26)), (date(2026, 11, 13), date(2026, 11, 19))]
    later = datetime(2026, 12, 4, 3, 30, tzinfo=ZoneInfo("UTC"))  # Friday locally: the week ending 12-03 closed
    assert closed_weeks(later, "America/Sao_Paulo", 1) == [(date(2026, 11, 27), date(2026, 12, 3))]


class _ReachAdapter:
    """Contract of the seed `MetaOAuthAdapter.ad_period_reach`."""

    def __init__(self, ads=("a1", "a2"), *, throttle_on_call=None):
        self.calls, self.ads, self.throttle_on_call = [], ads, throttle_on_call

    def ad_period_reach(self, ad_account_id, *, level, since, until, ids=None):
        # Same contract as the seed: ISO date STRINGS. `date.fromisoformat` raises TypeError on a `date`, exactly
        # like the seed's own range check (2026-12-06: a fake that accepted anything hid that bug from every test).
        since, until = date.fromisoformat(since), date.fromisoformat(until)
        self.calls.append({"level": level, "since": since, "until": until, "ids": ids})
        if self.throttle_on_call is not None and len(self.calls) == self.throttle_on_call:
            raise MetaRetryLater(MetaGraphError("rate limited", code=17), "meta_ads", 300.0)
        return [{"id": a, "level": level, "since": since.isoformat(), "until": until.isoformat(), "reach": 700, "impressions": 1400,
                 "frequency": 2.0} for a in self.ads]


NOW = datetime(2026, 12, 3, 12, 0, tzinfo=ZoneInfo("UTC"))  # Thu 12-03 09:00 Sao Paulo: week 11-27..12-03 still open


def _admin_with_tz():
    admin = FakeAdminClient()
    # `sync_accounts` stores the Graph account's BARE id (prod row: act_id='873947475957808'), while callers
    # pass the `act_`-prefixed one; the fixture keeps prod's shape (2026-12-05: a prefixed fixture hid the mismatch).
    admin.tables["ads_accounts"] = [{"org_id": str(ORG), "act_id": ACT.removeprefix("act_"),
                                     "timezone_name": "America/Sao_Paulo"}]
    return admin


def test_account_timezone_is_found_whether_the_caller_passes_the_bare_or_prefixed_id():
    svc = AdsSyncService(admin_supabase=_admin_with_tz())
    assert svc._account_timezone(org_id=ORG, ad_account_id=ACT) == "America/Sao_Paulo"
    assert svc._account_timezone(org_id=ORG, ad_account_id="123") == "America/Sao_Paulo"


def test_period_reach_one_account_level_ad_call_per_closed_week_and_typed_rows():
    admin = _admin_with_tz()
    adapter = _ReachAdapter()
    out = AdsSyncService(admin_supabase=admin).sync_period_reach(
        org_id=ORG, adapter=adapter, ad_account_id=ACT, now=NOW, weeks=2, max_calls=10)
    weekly = [c for c in adapter.calls if c["until"] <= date(2026, 11, 26)]
    assert len(weekly) == 2 and all(c["level"] == "ad" and c["ids"] is None for c in weekly)
    rows = [r for r in admin.tables["ads_period_reach"] if r["period_kind"] == "week"]
    assert len(rows) == 4 and {r["reach"] for r in rows} == {700} and rows[0]["frequency"] == 2.0
    assert rows[0]["timezone_name"] == "America/Sao_Paulo" and rows[0]["level"] == "ad"
    partial = [r for r in admin.tables["ads_period_reach"] if r["period_kind"] == "partial_week"]
    assert {(r["date_start"], r["date_stop"]) for r in partial} == {("2026-11-27", "2026-12-03")}
    assert out["calls"] == 3 and out["stopped"] is None


def test_closed_weeks_fetched_once_partial_week_once_per_day():
    admin = _admin_with_tz()
    svc = AdsSyncService(admin_supabase=admin)
    svc.sync_period_reach(org_id=ORG, adapter=_ReachAdapter(), ad_account_id=ACT, now=NOW, weeks=2)
    again = _ReachAdapter()
    svc.sync_period_reach(org_id=ORG, adapter=again, ad_account_id=ACT, now=NOW, weeks=2)
    assert again.calls == []  # closed weeks stored, partial week already refreshed today
    nxt = datetime(2026, 12, 4, 12, 0, tzinfo=ZoneInfo("UTC"))
    again2 = _ReachAdapter()
    svc.sync_period_reach(org_id=ORG, adapter=again2, ad_account_id=ACT, now=nxt, weeks=2)
    assert len(again2.calls) == 2  # the week that just closed + the new partial week


def test_throttle_stops_the_step_cleanly_and_keeps_what_was_stored():
    admin = _admin_with_tz()
    adapter = _ReachAdapter(throttle_on_call=2)
    out = AdsSyncService(admin_supabase=admin).sync_period_reach(
        org_id=ORG, adapter=adapter, ad_account_id=ACT, now=NOW, weeks=3, max_calls=10)
    assert out["stopped"] == "throttled" and out["retry_at"] and len(adapter.calls) == 2
    assert len(admin.tables["ads_period_reach"]) == 2  # the first call's two ads


def test_call_budget_bounds_the_step():
    adapter = _ReachAdapter()
    out = AdsSyncService(admin_supabase=_admin_with_tz()).sync_period_reach(
        org_id=ORG, adapter=adapter, ad_account_id=ACT, now=NOW, weeks=4, max_calls=2)
    assert len(adapter.calls) == 2 and out["stopped"] == "call_budget"


def test_missing_adapter_method_fails_loudly():
    class _Old:
        pass

    with pytest.raises(AdsSyncServiceError, match="ad_period_reach"):
        AdsSyncService(admin_supabase=_admin_with_tz()).sync_period_reach(
            org_id=ORG, adapter=_Old(), ad_account_id=ACT, now=NOW)


def test_arbitrary_period_is_stored_as_custom():
    admin = _admin_with_tz()
    adapter = _ReachAdapter(ads=("a1",))
    AdsSyncService(admin_supabase=admin).load_period_reach(
        org_id=ORG, adapter=adapter, ad_account_id=ACT, since=date(2026, 11, 1), until=date(2026, 11, 9), ids=["a1"])
    (row,) = admin.tables["ads_period_reach"]
    assert row["period_kind"] == "custom" and row["date_start"] == "2026-11-01" and row["object_id"] == "a1"
    assert adapter.calls[0]["ids"] == ["a1"]
