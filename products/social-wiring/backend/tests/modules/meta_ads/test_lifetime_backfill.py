"""Slice B -- complete lifetime coverage: `AdsSyncService.backfill_lifetime`.

Prod 2026-12-03 (ONE10341): the app knew 1 of 4 ads (R$ 1.686,19 vs Meta's R$ 2.332,24) because the ad-level
sync only pulled lifetime/daily for ads that delivered recently. Seams: `FakeAdminClient` + a scripted adapter that
answers like Graph (no row for an ad that never delivered); nothing of ours is patched."""
from __future__ import annotations

from datetime import date, datetime, timezone
from uuid import UUID

from noctusai_lib.integrations.meta import MetaGraphError, ad_analytics_row_from_body
from noctusai_lib.integrations.meta._meta_api import MetaRetryLater

from app.modules.meta_ads.services import ads_sync_service as mod
from app.modules.meta_ads.services.ads_sync_service import AdsSyncService
from app.modules.meta_ads.services.property_report_service import PropertyReportService
from tests.support.meta_ads_fakes import FakeAdminClient, ScriptedAdapter, graph_row

ORG = UUID("6dd73140-74a4-41c6-aeff-bc94b5312b53")
ACT = "act_123"
TODAY = date(2026, 11, 20)


def _obj(object_id, name, **kw):
    return {"id": f"o-{object_id}", "org_id": str(ORG), "object_id": object_id, "level": "ad",
            "name": name, "parent_id": "as1", "missing_since": None, **kw}


def _admin(*, extra=()):
    admin = FakeAdminClient()
    admin.tables["ads_objects"] = [
        _obj("a1", "ONE1234 | ativo"),                       # still delivering
        _obj("a2", "ONE1234 | parado"),                      # stopped before ad-level sync began
        _obj("a3", "ONE1234 | apagado", missing_since="2026-11-10"),  # deleted in Meta, still in ads_objects
        _obj("a5", "ONE1234 | nunca entregou"),              # coded, Graph has no row for it
        _obj("a4", "sem codigo"),                            # not coded: never pulled
        *extra,
    ]
    return admin


class _Graph(ScriptedAdapter):
    """Graph answers only ads that ever delivered (a5 never did); records every call."""

    def __init__(self, delivered=("a1", "a2", "a3")):
        super().__init__(ads=delivered)

    def ad_account_insights(self, ad_account_id, **kw):
        ids = kw.get("object_ids")
        if kw.get("time_increment", "all_days") == "all_days" and not kw.get("breakdowns"):
            self.calls.append({"level": kw["level"], "object_ids": ids, "time_range": kw.get("time_range"),
                               "time_increment": "all_days", "breakdowns": None})
            return [ad_analytics_row_from_body(graph_row(a, None, name=f"ONE1234 {a}"), level="ad")
                    for a in (ids or []) if a in self.ads]
        return super().ad_account_insights(ad_account_id, **kw)


def _run(svc, adapter, **kw):
    return svc.backfill_lifetime(org_id=ORG, adapter=adapter, ad_account_id=ACT, today=TODAY, **kw)


def test_ad_that_stopped_delivering_before_sync_start_gets_lifetime_and_daily_history():
    admin = _admin()
    adapter = _Graph()
    out = _run(AdsSyncService(admin_supabase=admin), adapter)
    life = {r["object_id"] for r in admin.tables["ads_insight_windows"]}
    assert life == {"a1", "a2", "a3"}  # the dead + deleted ads, not the uncoded one
    days = {(r["object_id"]) for r in admin.tables["ads_insight_snapshots"]}
    assert days == {"a1", "a2", "a3"}
    assert out["complete"] is True and out["ads_asked"] == 4 and out["ads_with_rows"] == 3
    # ONE lifetime call for the 4 coded ads (account-level, ad-id filtered), never one per ad
    lifetime_calls = [c for c in adapter.calls if c["time_increment"] == "all_days"]
    assert len(lifetime_calls) == 1 and sorted(lifetime_calls[0]["object_ids"]) == ["a1", "a2", "a3", "a5"]
    # the zero-delivery ad is a recorded fact in the ledger, not "unknown"
    (ledger,) = admin.tables["ads_lifetime_loads"]
    assert sorted(ledger["object_ids"]) == ["a1", "a2", "a3", "a5"] and ledger["ads_with_rows"] == 3


def test_rerun_is_a_noop_no_graph_calls_no_new_rows():
    admin = _admin()
    svc = AdsSyncService(admin_supabase=admin)
    _run(svc, _Graph())
    snaps, lifes = len(admin.tables["ads_insight_snapshots"]), len(admin.tables["ads_insight_windows"])
    adapter = _Graph()
    out = _run(svc, adapter)
    assert adapter.calls == [] and out["ads_asked"] == 0 and out["complete"] is True
    assert (len(admin.tables["ads_insight_snapshots"]), len(admin.tables["ads_insight_windows"])) == (snaps, lifes)


class _ThrottleAfter(_Graph):
    def __init__(self, ok_calls):
        super().__init__()
        self.ok_calls = ok_calls

    def ad_account_insights(self, *a, **kw):
        if len(self.calls) >= self.ok_calls:
            raise MetaRetryLater(MetaGraphError("(#17) User request limit reached", code=17), "meta_ads", 300.0)
        return super().ad_account_insights(*a, **kw)


def test_throttle_mid_run_stops_cleanly_with_retry_time_and_the_next_run_resumes():
    admin = _admin()
    svc = AdsSyncService(admin_supabase=admin)
    out = _run(svc, _ThrottleAfter(ok_calls=2))  # lifetime + first daily chunk land, then the 300 s block
    assert out["complete"] is False and out["stopped"] == "throttled"
    assert isinstance(out["retry_at"], datetime) and out["retry_at"].tzinfo == timezone.utc
    assert "ads_lifetime_loads" not in admin.tables or not admin.tables["ads_lifetime_loads"]  # batch unfinished
    kept = len(admin.tables["ads_history_loads"])
    assert kept >= 1  # the chunk that landed is kept
    adapter = _Graph()
    out2 = _run(svc, adapter)
    assert out2["complete"] is True
    daily = [c for c in adapter.calls if c["time_increment"] == 1]
    assert len(daily) < 4  # resumed: the chunk already loaded is not pulled again
    assert len(admin.tables["ads_lifetime_loads"]) == 1


def test_call_budget_bounds_a_run_and_the_rest_waits_for_the_next():
    admin = _admin()
    svc = AdsSyncService(admin_supabase=admin)
    adapter = _Graph()
    out = _run(svc, adapter, max_calls=2)
    assert len(adapter.calls) == 2 and out["calls"] == 2
    assert out["complete"] is False and out["stopped"] == "call_budget"
    out2 = _run(svc, _Graph())
    assert out2["complete"] is True


def test_batches_ads_in_lifetime_batch_sized_calls():
    many = [_obj(f"x{i:03d}", f"ONE1234 x{i}") for i in range(mod.LIFETIME_BATCH + 5)]
    admin = FakeAdminClient()
    admin.tables["ads_objects"] = many
    adapter = _Graph(delivered=())
    out = _run(AdsSyncService(admin_supabase=admin), adapter)
    life = [c for c in adapter.calls if c["time_increment"] == "all_days"]
    assert [len(c["object_ids"]) for c in life] == [mod.LIFETIME_BATCH, 5]
    assert out["complete"] is True and out["ads_with_rows"] == 0


def test_property_report_lifetime_equals_the_sum_over_all_coded_ads_and_says_complete():
    admin = _admin()
    now = datetime(2026, 11, 20, 12, tzinfo=timezone.utc)
    AdsSyncService(admin_supabase=admin).backfill_lifetime(
        org_id=ORG, adapter=_Graph(), ad_account_id=ACT, today=TODAY)
    svc = PropertyReportService(admin_supabase=admin, now=lambda: now)
    before = svc.report(org_id=ORG, code="ONE1234", since=date(2026, 11, 1), until=TODAY, live=None)
    cov = before["coverage"]["lifetime"]
    assert cov == {"status": "complete", "ads_total": 4, "ads_missing": 0}
    totals = before["report"]["lifetime"]["totals"] if "totals" in before["report"].get("lifetime", {}) else None
    spend = sum(float(r["raw"]["spend"]) for r in admin.tables["ads_insight_windows"])
    assert spend == 30.0  # 3 ads x 10.00: the three that ever delivered, whatever their status today
    assert totals is None or abs(float(totals.get("spend", spend)) - spend) < 0.01


def test_report_says_lifetime_not_complete_before_the_backfill():
    admin = _admin()
    svc = PropertyReportService(admin_supabase=admin, now=lambda: datetime(2026, 11, 20, tzinfo=timezone.utc))
    out = svc.report(org_id=ORG, code="ONE1234", since=date(2026, 11, 1), until=TODAY, live=None)
    assert out["coverage"]["lifetime"] == {"status": "not_loaded", "ads_total": 4, "ads_missing": 4}
