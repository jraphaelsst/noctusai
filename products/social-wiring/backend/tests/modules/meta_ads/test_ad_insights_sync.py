"""S2b — ad-level daily insights + lifetime aggregates + stale-object marking.

Seams: `AdsSyncService(admin_supabase=FakeAdminClient(), row_ceiling=...)` (stateful, dedups on
the real `on_conflict` keys) and a scripted adapter that records each `ad_account_insights` call
(`level`, `time_range`, `time_increment`, `object_ids`) and answers with Graph-shaped rows mapped
by the seed's own `ad_analytics_row_from_body`. Nothing of ours is patched."""
from __future__ import annotations

from datetime import date, timedelta
from unittest.mock import MagicMock
from uuid import UUID

import pytest
from noctusai_lib.integrations.meta import Ad, AdCampaign, AdSet, MetaGraphError, ad_analytics_row_from_body

from app.modules.meta_ads import scheduler as sched
from app.modules.meta_ads.services import ads_sync_service as mod
from app.modules.meta_ads.services.ads_sync_service import AdsSyncService, AdsSyncServiceError
from tests.support.meta_ads_fakes import FakeAdminClient

ORG = UUID("6dd73140-74a4-41c6-aeff-bc94b5312b53")
ACT = "act_123"
TODAY = date(2026, 11, 20)


def _graph_row(ad_id: str, day: date | None, *, spend="10.00", impressions="1000",
               name="ONE1234 | carrossel") -> dict:
    row = {
        "ad_id": ad_id, "ad_name": name, "adset_id": "as1", "campaign_id": "c1",
        "spend": spend, "impressions": impressions, "reach": "800", "frequency": "1.25",
        "clicks": "12", "ctr": "1.2", "cpm": "10.0", "cpc": "0.83", "inline_link_clicks": "9",
        "actions": [{"action_type": "lead", "value": "2"}],
        "video_p25_watched_actions": [{"action_type": "video_view", "value": "300"}],
    }
    if day is not None:
        row["date_start"] = row["date_stop"] = day.isoformat()
    else:
        row["date_start"], row["date_stop"] = "2026-08-01", TODAY.isoformat()
    return row


class ScriptedAdapter:
    """Daily calls: one row per (ad, day) inside the asked range (or `daily_rows`).
    Lifetime calls (`time_increment='all_days'`): one row per asked ad."""

    def __init__(self, ads=("a1", "a2"), *, daily_rows=None):
        self.ads = ads
        self.calls: list[dict] = []
        self.daily_rows = daily_rows

    def ad_account_insights(self, ad_account_id, *, level, object_ids=None, time_range=None,
                            time_increment="all_days", **_k):
        self.calls.append({"level": level, "object_ids": object_ids, "time_range": time_range,
                           "time_increment": time_increment})
        if time_increment == "all_days":
            return [ad_analytics_row_from_body(_graph_row(a, None), level="ad") for a in (object_ids or [])]
        if self.daily_rows is not None:
            return self.daily_rows
        lo, hi = time_range
        out, d = [], lo
        while d <= hi:
            out += [ad_analytics_row_from_body(_graph_row(a, d), level="ad") for a in self.ads]
            d += timedelta(days=1)
        return out


def _daily_calls(adapter):
    return [c for c in adapter.calls if c["time_increment"] == 1]


def test_first_run_backfills_90_days_in_chunks_then_lifetime():
    admin = FakeAdminClient()
    adapter = ScriptedAdapter()
    out = AdsSyncService(admin_supabase=admin).sync_ad_insights(
        org_id=ORG, adapter=adapter, ad_account_id=ACT, today=TODAY,
    )
    assert out["backfill"] is True
    daily = _daily_calls(adapter)
    assert all(c["level"] == "ad" for c in daily)
    assert daily[0]["time_range"][0] == TODAY - timedelta(days=89)
    assert daily[-1]["time_range"][1] == TODAY
    assert all((c["time_range"][1] - c["time_range"][0]).days < mod.AD_BACKFILL_CHUNK_DAYS for c in daily)
    assert len(daily) == 9
    rows = admin.tables["ads_insight_snapshots"]
    assert len(rows) == 90 * 2 and {r["level"] for r in rows} == {"ad"}
    # The full Graph row is kept: the report feeds it to ads_kpis as is.
    assert rows[0]["raw"]["video_p25_watched_actions"][0]["value"] == "300"
    assert rows[0]["spend_cents"] == 1000
    life = admin.tables["ads_insight_windows"]
    assert sorted(r["object_id"] for r in life) == ["a1", "a2"]
    assert {r["window_kind"] for r in life} == {"lifetime"} and all(r["captured_at"] for r in life)
    # Multi-row upserts: 90 days of rows are a handful of requests, never one per row.
    assert len(admin.requests["ads_insight_snapshots"]) == len(daily)


def test_later_run_repulls_last_3_days_idempotently():
    admin = FakeAdminClient()
    svc = AdsSyncService(admin_supabase=admin)
    svc.sync_ad_insights(org_id=ORG, adapter=ScriptedAdapter(), ad_account_id=ACT, today=TODAY)
    adapter = ScriptedAdapter()
    out = svc.sync_ad_insights(org_id=ORG, adapter=adapter, ad_account_id=ACT, today=TODAY)
    assert out["backfill"] is False
    (call,) = _daily_calls(adapter)
    assert call["time_range"] == (TODAY - timedelta(days=2), TODAY)
    assert len(admin.tables["ads_insight_snapshots"]) == 90 * 2  # upserted over, not duplicated
    assert len(admin.tables["ads_insight_windows"]) == 2


def test_lifetime_only_for_ads_that_delivered_and_in_batches():
    ads = tuple(f"a{i}" for i in range(mod.LIFETIME_BATCH + 3))
    rows = [ad_analytics_row_from_body(_graph_row(a, TODAY), level="ad") for a in ads]
    rows.append(ad_analytics_row_from_body(_graph_row("idle", TODAY, spend="0", impressions="0"), level="ad"))
    adapter = ScriptedAdapter(ads, daily_rows=rows)
    AdsSyncService(admin_supabase=FakeAdminClient()).sync_ad_insights(
        org_id=ORG, adapter=adapter, ad_account_id=ACT, today=TODAY, force_backfill=True,
    )
    life_calls = [c for c in adapter.calls if c["time_increment"] == "all_days"]
    asked = [i for c in life_calls for i in c["object_ids"]]
    assert sorted(asked) == sorted(ads) and "idle" not in asked
    assert [len(c["object_ids"]) for c in life_calls] == [mod.LIFETIME_BATCH, 3]
    assert all(c["time_range"] is None for c in life_calls)  # no range = Meta's lifetime


def test_possibly_truncated_pull_is_refused():
    admin = FakeAdminClient()
    with pytest.raises(AdsSyncServiceError, match="truncated"):
        AdsSyncService(admin_supabase=admin, row_ceiling=3).sync_ad_insights(
            org_id=ORG, adapter=ScriptedAdapter(("a1", "a2")), ad_account_id=ACT, today=TODAY,
        )
    assert not admin.tables.get("ads_insight_snapshots")


def test_graph_error_propagates():
    adapter = MagicMock()
    adapter.ad_account_insights.side_effect = MetaGraphError("boom")
    with pytest.raises(MetaGraphError):
        AdsSyncService(admin_supabase=FakeAdminClient()).sync_ad_insights(
            org_id=ORG, adapter=adapter, ad_account_id=ACT, today=TODAY,
        )


def test_row_without_ad_id_is_refused():
    adapter = ScriptedAdapter(daily_rows=[ad_analytics_row_from_body({"date_start": "2026-11-20"}, level="ad")])
    with pytest.raises(AdsSyncServiceError, match="ad_id"):
        AdsSyncService(admin_supabase=FakeAdminClient()).sync_ad_insights(
            org_id=ORG, adapter=adapter, ad_account_id=ACT, today=TODAY,
        )


# ─── stale ads_objects: marked, never deleted ─────────────────────────────


def _hier_adapter(*, campaigns, adsets, ads):
    a = MagicMock()
    a.list_ad_campaigns.return_value = [AdCampaign(id=c, name=c, objective="OUTCOME_LEADS",
                                                   status="ACTIVE", effective_status="ACTIVE") for c in campaigns]
    a.list_ad_sets.return_value = [AdSet(id=s, name=s, status="ACTIVE", effective_status="ACTIVE",
                                         campaign_id="c1") for s in adsets]
    a.list_ads.return_value = [Ad(id=x, name=x, status="ACTIVE", effective_status="ACTIVE",
                                  adset_id="s1") for x in ads]
    return a


def test_objects_meta_no_longer_returns_are_marked_missing_not_deleted():
    admin = FakeAdminClient()
    svc = AdsSyncService(admin_supabase=admin)
    svc.sync_hierarchy(org_id=ORG, adapter=_hier_adapter(campaigns=["c1", "c2"], adsets=["s1"], ads=["x1", "x2"]),
                       ad_account_id=ACT)
    counts = svc.sync_hierarchy(org_id=ORG, adapter=_hier_adapter(campaigns=["c1"], adsets=["s1"], ads=["x1"]),
                                ad_account_id=ACT)
    objs = {r["object_id"]: r for r in admin.tables["ads_objects"]}
    assert set(objs) == {"c1", "c2", "s1", "x1", "x2"}  # nothing deleted
    assert objs["c2"]["missing_since"] and objs["x2"]["missing_since"]
    assert objs["c1"]["missing_since"] is None and objs["x1"]["missing_since"] is None
    assert counts["campaigns_missing"] == 1 and counts["ads_missing"] == 1 and counts["adsets_missing"] == 0
    # Returned again -> the mark clears.
    svc.sync_hierarchy(org_id=ORG, adapter=_hier_adapter(campaigns=["c1", "c2"], adsets=["s1"], ads=["x1", "x2"]),
                       ad_account_id=ACT)
    objs = {r["object_id"]: r for r in admin.tables["ads_objects"]}
    assert objs["c2"]["missing_since"] is None and objs["x2"]["missing_since"] is None


# ─── scheduler wiring ─────────────────────────────────────────────────────


class _Cfg:
    meta_ads_org_id = str(ORG)
    meta_ad_account_id = ACT
    meta_system_user_token = "tok"


_AD_RESULT = {"backfill": False, "since": "x", "until": "y",
              "daily_rows": 1, "ads_delivered": 1, "lifetime_rows": 1}
_LEADS_RESULT = {"forms_upserted": 0, "leads_upserted": 0, "records_gated": False}


def _svc():
    svc = MagicMock()
    svc.snapshot_campaign_insights.return_value = 0
    svc.ingest_activities.return_value = 0
    svc.sync_ad_insights.return_value = _AD_RESULT
    return svc


def test_scheduler_runs_ad_insights_after_leads():
    svc, leads, order = _svc(), MagicMock(), []
    leads.sync_all.side_effect = lambda **_: (order.append("leads"), _LEADS_RESULT)[1]
    svc.sync_ad_insights.side_effect = lambda **_: (order.append("ad"), _AD_RESULT)[1]
    sched._sync_job_sync(cfg=_Cfg(), admin_client_factory=lambda: MagicMock(),
                         service_factory=lambda **_: svc, adapter_factory=lambda **_: MagicMock(),
                         leads_service_factory=lambda **_: leads)
    assert order == ["leads", "ad"]
    assert svc.sync_ad_insights.call_args.kwargs["org_id"] == ORG
    assert svc.sync_ad_insights.call_args.kwargs["ad_account_id"] == ACT


def test_scheduler_ad_insights_failure_is_logged(caplog):
    svc = _svc()
    svc.sync_ad_insights.side_effect = MetaGraphError("quota")
    leads = MagicMock()
    leads.sync_all.return_value = _LEADS_RESULT
    with caplog.at_level("WARNING", logger=sched.logger.name):
        sched._sync_job_sync(cfg=_Cfg(), admin_client_factory=lambda: MagicMock(),
                             service_factory=lambda **_: svc, adapter_factory=lambda **_: MagicMock(),
                             leads_service_factory=lambda **_: leads)
    assert any("ad insights FAILED" in r.getMessage() for r in caplog.records)
