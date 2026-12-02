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
from app.modules.meta_ads.services.history_coverage import DayRange
from tests.support.meta_ads_fakes import FakeAdminClient, ScriptedAdapter, graph_row as _graph_row

ORG = UUID("6dd73140-74a4-41c6-aeff-bc94b5312b53")
ACT = "act_123"
TODAY = date(2026, 11, 20)


def _daily_calls(adapter):
    return [c for c in adapter.calls if c["time_increment"] == 1]


def _ledger(admin):
    return sorted(
        ((r["date_since"], r["date_until"], r["source"]) for r in admin.tables.get("ads_history_loads", [])),
        reverse=True,
    )


def test_first_run_resyncs_then_backfills_newest_first_in_bounded_chunks():
    admin = FakeAdminClient()
    adapter = ScriptedAdapter()
    out = AdsSyncService(admin_supabase=admin).sync_ad_insights(
        org_id=ORG, adapter=adapter, ad_account_id=ACT, today=TODAY,
    )
    daily = _daily_calls(adapter)
    assert all(c["level"] == "ad" and c["object_ids"] is None for c in daily)
    # The resync first, then the history NEWEST first, capped per run.
    assert daily[0]["time_range"] == (TODAY - timedelta(days=2), TODAY)
    backfill = daily[1:]
    assert len(backfill) == mod.AD_BACKFILL_MAX_CHUNKS_PER_RUN
    assert backfill[0]["time_range"][1] == TODAY - timedelta(days=3)
    assert all(b["time_range"][1] < a["time_range"][0] for a, b in zip(backfill, backfill[1:]))
    assert all((c["time_range"][1] - c["time_range"][0]).days < mod.AD_BACKFILL_CHUNK_DAYS for c in backfill)
    loaded_days = 3 + mod.AD_BACKFILL_MAX_CHUNKS_PER_RUN * mod.AD_BACKFILL_CHUNK_DAYS
    assert out["backfill"] is True and out["backfill_chunks"] == mod.AD_BACKFILL_MAX_CHUNKS_PER_RUN
    assert out["backfill_days_pending"] == mod.AD_BACKFILL_DAYS - loaded_days
    assert out["history_since"] == (TODAY - timedelta(days=loaded_days - 1)).isoformat()
    # One ledger row per call that landed, account-wide (object_ids NULL).
    led = admin.tables["ads_history_loads"]
    assert len(led) == len(daily) and all(r["object_ids"] is None for r in led)
    assert {r["source"] for r in led} == {"daily_sync", "backfill"}
    rows = admin.tables["ads_insight_snapshots"]
    assert len(rows) == loaded_days * 2 and {r["level"] for r in rows} == {"ad"}
    # The full Graph row is kept: the report feeds it to ads_kpis as is.
    assert rows[0]["raw"]["video_p25_watched_actions"][0]["value"] == "300"
    assert rows[0]["spend_cents"] == 1000
    life = admin.tables["ads_insight_windows"]
    assert sorted(r["object_id"] for r in life) == ["a1", "a2"]
    assert {r["window_kind"] for r in life} == {"lifetime"} and all(r["captured_at"] for r in life)
    # Multi-row upserts: a chunk of rows is one request, never one per row.
    assert len(admin.requests["ads_insight_snapshots"]) == len(daily)


def test_backfill_resumes_across_runs_until_the_90_days_are_covered():
    admin = FakeAdminClient()
    svc = AdsSyncService(admin_supabase=admin)
    outs = [svc.sync_ad_insights(org_id=ORG, adapter=ScriptedAdapter(), ad_account_id=ACT, today=TODAY)
            for _ in range(3)]
    assert outs[-1]["backfill_days_pending"] == 0
    assert outs[-1]["history_since"] == (TODAY - timedelta(days=mod.AD_BACKFILL_DAYS - 1)).isoformat()
    adapter = ScriptedAdapter()
    out = svc.sync_ad_insights(org_id=ORG, adapter=adapter, ad_account_id=ACT, today=TODAY)
    assert out["backfill"] is False
    (call,) = _daily_calls(adapter)  # covered: only the attribution re-pull
    assert call["time_range"] == (TODAY - timedelta(days=2), TODAY)
    assert len(admin.tables["ads_insight_snapshots"]) == mod.AD_BACKFILL_DAYS * 2  # upserted over, never duplicated
    assert len(admin.tables["ads_insight_windows"]) == 2


class _TimesOutOnThirdBackfillCall(ScriptedAdapter):
    def ad_account_insights(self, ad_account_id, **kw):
        if kw.get("time_increment") == 1 and len(_daily_calls(self)) == 3:
            self.calls.append({"level": kw["level"], "object_ids": None, "time_range": kw["time_range"],
                               "time_increment": 1})
            raise MetaGraphError("Graph API request timed out")
        return super().ad_account_insights(ad_account_id, **kw)


def test_a_graph_timeout_mid_backfill_keeps_the_loaded_chunks_and_the_next_run_fills_the_gap():
    """Prod 2026-12-02: the one-shot backfill timed out at Graph every run and left nothing."""
    admin = FakeAdminClient()
    svc = AdsSyncService(admin_supabase=admin)
    with pytest.raises(MetaGraphError):
        svc.sync_ad_insights(org_id=ORG, adapter=_TimesOutOnThirdBackfillCall(), ad_account_id=ACT, today=TODAY)
    # resync + 2 backfill chunks landed and are recorded; the lifetime of the resync ads too.
    assert [s for *_x, s in _ledger(admin)] == ["daily_sync", "backfill", "backfill"]
    assert sorted(r["object_id"] for r in admin.tables["ads_insight_windows"]) == ["a1", "a2"]
    adapter = ScriptedAdapter()
    svc.sync_ad_insights(org_id=ORG, adapter=adapter, ad_account_id=ACT, today=TODAY)
    resumed = _daily_calls(adapter)[1]["time_range"]
    assert resumed[1] == TODAY - timedelta(days=3 + 2 * mod.AD_BACKFILL_CHUNK_DAYS)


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


def test_scheduler_runs_ad_insights_even_when_the_console_step_failed(caplog):
    """The console/leads block used to `return` on any failure, silently skipping the report's data."""
    svc = _svc()
    svc.sync_accounts.side_effect = MetaGraphError("Graph API request timed out")
    svc.sync_ad_insights.return_value = _AD_RESULT
    with caplog.at_level("WARNING", logger=sched.logger.name):
        sched._sync_job_sync(cfg=_Cfg(), admin_client_factory=lambda: MagicMock(),
                             service_factory=lambda **_: svc, adapter_factory=lambda **_: MagicMock(),
                             leads_service_factory=lambda **_: MagicMock())
    assert svc.sync_ad_insights.called
    assert any("sync FAILED" in r.getMessage() for r in caplog.records)


def test_load_breakdowns_caches_one_row_per_window_and_replaces_it():
    admin = FakeAdminClient()
    svc = AdsSyncService(admin_supabase=admin)
    span = DayRange(TODAY - timedelta(days=6), TODAY)
    for _ in range(2):
        n = svc.load_breakdowns(org_id=ORG, adapter=ScriptedAdapter(), ad_account_id=ACT, scope_key="ONE1234",
                                ad_ids=["a2", "a1"], dims="age,gender", span=span)
    assert n == 2
    (row,) = admin.tables["ads_breakdown_windows"]
    assert row["object_ids"] == ["a1", "a2"] and row["rows"][0]["age"] == "25-34" and row["captured_at"]


def test_hierarchy_upserts_are_multi_row():
    """Prod 2026-12-02: one request per object tripped the Supabase breaker (601 calls in 300s)."""
    admin = FakeAdminClient()
    ads = [f"x{i}" for i in range(40)]
    counts = AdsSyncService(admin_supabase=admin).sync_hierarchy(
        org_id=ORG, adapter=_hier_adapter(campaigns=["c1", "c2"], adsets=["s1"], ads=ads), ad_account_id=ACT)
    assert counts["campaigns"] == 2 and counts["adsets"] == 1 and counts["ads"] == 40
    assert len(admin.tables["ads_objects"]) == 43
    upserts = [r for r in admin.requests["ads_objects"] if r[0] == "upsert"]
    assert upserts == [("upsert", 2), ("upsert", 1), ("upsert", 40)]  # one per level, never one per object
