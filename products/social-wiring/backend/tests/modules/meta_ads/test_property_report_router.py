"""S2b — `GET /api/meta/ads/properties` and `GET /api/meta/ads/properties/{code}/report`.

Tier ORG (`require_org_admin_or_platform_service`): strict `== 401` without a credential (the REAL
chain), 403 for a non-admin person / a cross-org `org_id` / a product token without
`platform:admin` or minted by anyone but the platform; 422 for the service key without `org_id`;
200 for an org admin and for the service key naming the org.

Parity: the `report` is EXACTLY `ads_kpis.build_property_report(...).to_dict()` over the same stored
Graph rows (no KPI is computed in the app). Seams: the routes' own `Depends` (`get_auth_context`,
`get_org_admin_check`, `get_property_report_service`, `get_ads_owner_org`, `get_ads_live_source`,
`get_report_run_service`); nothing of ours is patched. The live source is either a recorder (what
the report asked Meta for) or the REAL `AdsLiveSource` over `AdsSyncService` + a scripted Graph."""
from __future__ import annotations

import contextlib
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from noctusai_lib.api.auth.session import PLATFORM_ADMIN_SCOPE, PLATFORM_TOKEN_ISSUER, AuthContext
from noctusai_lib.integrations.meta import AdSet
from noctusai_lib.integrations.meta.ads_kpis import build_property_report

from app.modules.meta_ads.services.ad_keys import ONE_KEY

from app.modules.meta_ads.services.ads_sync_service import AdsLiveSource, AdsSyncService
from app.modules.meta_ads.services.property_report_service import (
    BREAKDOWNS,
    REPORT_LOAD_MAX_DAYS,
    PropertyReportService,
)
from app.modules.meta_ads.services.report_runs_service import RUN_LOG, ReportRunService
from tests.support.meta_ads_fakes import BREAKDOWN_BUCKETS, FakeAdminClient, MirroredRunLog, ScriptedAdapter

ORG = UUID("6dd73140-74a4-41c6-aeff-bc94b5312b53")
OTHER = UUID("11111111-2222-4333-8444-555555555555")
BASE = "/api/meta/ads/properties"
REPORT = f"{BASE}/ONE1234/report?since=2026-11-01&until=2026-11-20"

PESSOA = AuthContext(org_id=ORG, caller_kind="user", user_id=UUID("00000000-0000-4000-8000-0000000000c1"),
                     scopes=[], raw_token="t", api_token_id=None)


def _chave(*, scopes=(PLATFORM_ADMIN_SCOPE,), issuer=PLATFORM_TOKEN_ISSUER) -> AuthContext:
    return AuthContext(org_id=None, caller_kind="product", user_id=None, scopes=list(scopes), raw_token="t",
                       api_token_id=uuid4(), issuer=issuer, label="mcp-tools")


def _graph(ad_id, name, *, day=None, spend="10.00", reach="800"):
    row = {"ad_id": ad_id, "ad_name": name, "adset_id": "s1", "campaign_id": "c1",
           "spend": spend, "impressions": "1000", "reach": reach, "frequency": "1.25",
           "clicks": "12", "inline_link_clicks": "9",
           "actions": [{"action_type": "lead", "value": "2"}],
           "video_thruplay_watched_actions": [{"action_type": "video_view", "value": "100"}]}
    if day:
        row["date_start"] = row["date_stop"] = day
    else:
        row["date_start"], row["date_stop"] = "2026-08-01", "2026-11-20"
    return row


ADS = [("a1", "ONE1234 | carrossel"), ("a2", "ONE1234 - video"), ("a3", "ONE9999 outro")]
DAYS = ["2026-10-30", "2026-11-05", "2026-11-06"]


#: Ledger: the account-wide history the daily sync loaded (covers the test window).
LOADED = {"id": "l1", "org_id": str(ORG), "level": "ad", "date_since": "2026-10-01", "date_until": "2026-11-20",
          "object_ids": None, "rows_loaded": 6, "source": "backfill"}


def _world(*, captured_at=None, loads=(LOADED,), breakdowns_captured_at=None) -> FakeAdminClient:
    captured_at = captured_at or datetime.now(timezone.utc).isoformat()
    admin = FakeAdminClient()
    t = admin.tables
    t["ads_objects"] = [
        {"id": "o-c1", "org_id": str(ORG), "object_id": "c1", "level": "campaign", "name": "Camp",
         "objective": "OUTCOME_LEADS", "effective_status": "ACTIVE", "raw": {}},
        {"id": "o-s1", "org_id": str(ORG), "object_id": "s1", "level": "adset", "parent_id": "c1",
         "name": "Conjunto", "effective_status": "ACTIVE",
         "raw": asdict(AdSet(id="s1", name="Conjunto", status="ACTIVE", effective_status="ACTIVE",
                             campaign_id="c1", daily_budget=5000))},
        *[{"id": f"o-{a}", "org_id": str(ORG), "object_id": a, "level": "ad", "parent_id": "s1",
           "name": n, "effective_status": "ACTIVE", "raw": {}} for a, n in ADS],
        {"id": "o-x", "org_id": str(OTHER), "object_id": "x9", "level": "ad", "parent_id": "s1",
         "name": "ONE1234 other org", "effective_status": "ACTIVE", "raw": {}},
    ]
    t["ads_insight_snapshots"] = [
        {"id": f"d-{a}-{d}", "org_id": str(ORG), "object_id": a, "level": "ad", "date": d,
         "breakdown_key": None, "spend_cents": 1000, "raw": _graph(a, n, day=d)}
        for a, n in ADS for d in DAYS
    ]
    t["ads_insight_windows"] = [
        {"id": f"w-{a}", "org_id": str(ORG), "object_id": a, "level": "ad", "window_kind": "lifetime",
         "captured_at": captured_at, "raw": _graph(a, n, spend="30.00", reach="1500")}
        for a, n in ADS
    ]
    t["ads_history_loads"] = [dict(r) for r in loads]
    t["ads_breakdown_windows"] = [
        {"id": f"b-{dims}", "org_id": str(ORG), "scope_key": "ONE1234", "dims": dims,
         "date_since": "2026-11-01", "date_until": "2026-11-20", "object_ids": ["a1", "a2"],
         "rows": [{**_graph(a, n), **BREAKDOWN_BUCKETS[dims]} for a, n in ADS[:2]],
         "captured_at": breakdowns_captured_at or datetime.now(timezone.utc).isoformat()}
        for dims in BREAKDOWNS
    ]
    t["ads_activity_events"] = [
        {"id": "e1", "org_id": str(ORG), "event_key": "s1:1:update_ad_set_budget", "object_id": "s1",
         "object_level": "ad_set", "event_type": "update_ad_set_budget",
         "occurred_at": "2026-11-05T10:00:00+00:00", "raw": {}},
        {"id": "e2", "org_id": str(ORG), "event_key": "a3:1:x", "object_id": "a3", "object_level": "ad",
         "event_type": "update_ad_run_status", "occurred_at": "2026-11-05T10:00:00+00:00", "raw": {}},
        {"id": "e3", "org_id": str(ORG), "event_key": "a1:old", "object_id": "a1", "object_level": "ad",
         "event_type": "create_ad", "occurred_at": "2026-09-01T10:00:00+00:00", "raw": {}},
        # prod 2026-12-01: the campaign-level run-status flip was missing from the app (27 vs 28 live)
        {"id": "e4", "org_id": str(ORG), "event_key": "c1:1:update_campaign_run_status", "object_id": "c1",
         "object_level": "CAMPAIGN_GROUP", "event_type": "update_campaign_run_status",
         "occurred_at": "2026-11-18T10:00:00+00:00", "raw": {}},
        # an ad Meta no longer lists, matched by its object_name (the live tool's rule)
        {"id": "e5", "org_id": str(ORG), "event_key": "gone:1:delete_ad", "object_id": "gone",
         "object_level": "ad", "event_type": "delete_ad", "occurred_at": "2026-11-19T10:00:00+00:00",
         "raw": {"object_name": "ONE1234 antigo"}},
        {"id": "e6", "org_id": str(OTHER), "event_key": "c1:other", "object_id": "c1",
         "object_level": "CAMPAIGN_GROUP", "event_type": "update_campaign_run_status",
         "occurred_at": "2026-11-18T10:00:00+00:00", "raw": {}},
    ]
    return admin


class RecordingLive:
    """A `PropertyLiveSource` that records what the report asked Meta for and writes nothing."""

    def __init__(self, calls: list):
        self.calls = calls

    def refresh_lifetime(self, ad_ids):
        self.calls.append(("lifetime", sorted(ad_ids)))
        return 0

    def load_daily(self, ad_ids, span):
        self.calls.append(("daily", sorted(ad_ids), span.since.isoformat(), span.until.isoformat()))
        return 0

    def load_breakdowns(self, scope_key, ad_ids, dims, span):
        self.calls.append(("breakdown", dims))
        return 0


def _real_live(admin, adapter):
    """The production `AdsLiveSource` over the same fake store and a scripted Graph."""
    return lambda org_id: AdsLiveSource(sync=AdsSyncService(admin_supabase=admin), org_id=org_id,
                                        ad_account_id="act_1", adapter_factory=lambda: adapter)


@contextlib.contextmanager
def _como(ctx, *, admin=None, is_admin=True, owner=ORG, calls=None, live=None, run_log=None):
    from app.dependencies import get_auth_context, get_org_admin_check
    from app.main import app
    from app.modules.meta_ads.routers import ads_router as r

    admin = admin or _world()
    make_live = live or (lambda _org: RecordingLive(calls if calls is not None else []))
    log = run_log or MirroredRunLog(RUN_LOG, admin)

    ov = {
        get_org_admin_check: lambda: (lambda _ctx, _req: is_admin),
        r.get_property_report_service: lambda: PropertyReportService(admin_supabase=admin),
        r.get_report_run_service: lambda: ReportRunService(admin_supabase=admin, log=log),
        r.get_ads_owner_org: lambda: owner,
        r.get_ads_live_source: lambda: make_live,
    }
    if ctx is not None:
        ov[get_auth_context] = lambda: ctx
    app.dependency_overrides.update(ov)
    try:
        yield TestClient(app)
    finally:
        for k in ov:
            app.dependency_overrides.pop(k, None)


# ─── access tier ─────────────────────────────────────────────────────────


@pytest.mark.parametrize("url", [BASE, REPORT])
def test_no_credential_is_401(anon_client, url):
    assert anon_client.get(url).status_code == 401


@pytest.mark.parametrize("url", [BASE, REPORT])
def test_person_not_org_admin_is_403(url):
    with _como(PESSOA, is_admin=False) as c:
        assert c.get(url).status_code == 403


@pytest.mark.parametrize("url", [BASE, REPORT])
def test_person_naming_another_org_is_403(url):
    sep = "&" if "?" in url else "?"
    with _como(PESSOA) as c:
        assert c.get(f"{url}{sep}org_id={OTHER}").status_code == 403


@pytest.mark.parametrize("ctx", [_chave(scopes=()), _chave(issuer="someone-else")])
def test_product_token_that_is_not_the_platform_key_is_403(ctx):
    with _como(ctx) as c:
        assert c.get(f"{BASE}?org_id={ORG}").status_code == 403


def test_service_key_without_org_id_is_422():
    with _como(_chave()) as c:
        assert c.get(BASE).status_code == 422


def test_org_admin_and_service_key_are_admitted():
    with _como(PESSOA) as c:
        assert c.get(BASE).status_code == 200
    with _como(_chave()) as c:
        assert c.get(f"{BASE}?org_id={ORG}").status_code == 200
        assert c.get(f"{REPORT}&org_id={ORG}").status_code == 200


# ─── GET /properties ─────────────────────────────────────────────────────


def test_properties_lists_codes_with_spend_and_last_delivery():
    with _como(PESSOA) as c:
        data = c.get(BASE).json()["data"]
    by = {p["property_code"]: p for p in data}
    assert set(by) == {"ONE1234", "ONE9999"}  # the other org's ad never leaks
    assert by["ONE1234"]["ads"] == 2 and by["ONE1234"]["spend_cents"] == 2 * 3 * 1000
    assert by["ONE1234"]["last_delivery_date"] == "2026-11-06"
    assert by["ONE9999"]["spend_cents"] == 3000


# ─── GET /properties/{code}/report ───────────────────────────────────────


def test_report_is_the_seed_engine_output_over_the_same_rows():
    admin = _world()
    with _como(PESSOA, admin=admin) as c:
        resp = c.get(REPORT)
    assert resp.status_code == 200
    body = resp.json()
    t = admin.tables
    ours = {"a1", "a2"}
    expected = build_property_report(
        [w["raw"] for w in t["ads_insight_windows"] if w["object_id"] in ours],
        # the property's WHOLE stored daily history (the engine cuts the window; fatigue reads the first days)
        [d["raw"] for d in t["ads_insight_snapshots"] if d["object_id"] in ours],
        property_code="ONE1234", key_of=ONE_KEY, window_since="2026-11-01", window_until="2026-11-20",
        breakdown_rows={b["dims"]: b["rows"] for b in t["ads_breakdown_windows"]},
        adset_siblings={"s1": [{"name": n, "effective_status": "ACTIVE"} for _a, n in ADS]},
        campaign_objectives={"c1": "OUTCOME_LEADS"},
    ).to_dict()
    assert body["report"] == expected
    assert body["report"]["property_code"] == "ONE1234"
    assert set(body["report"]["breakdowns"]) == set(BREAKDOWNS) and all(body["report"]["breakdowns"].values())
    # The property's ads, ad sets AND campaigns inside the window, plus a gone ad named with the code.
    assert [e["id"] for e in body["activity"]] == [
        "s1:1:update_ad_set_budget", "c1:1:update_campaign_run_status", "gone:1:delete_ad"]
    assert [s["id"] for s in body["adsets"]] == ["s1"] and body["adsets"][0]["daily_budget"] == 5000
    assert body["captured_at"]
    assert body["coverage"] == {
        "status": "complete", "history_since": "2026-10-01", "window_missing": [], "window_missing_days": 0,
        "days_loaded_now": 0, "breakdowns_missing": [], "live_source": True,
        "lifetime": {"status": "not_loaded", "ads_total": 2, "ads_missing": 2},
    }


def test_report_code_is_case_insensitive_and_unknown_code_is_404():
    with _como(PESSOA) as c:
        assert c.get("/api/meta/ads/properties/one1234/report?since=2026-11-01&until=2026-11-20").status_code == 200
        assert c.get("/api/meta/ads/properties/ONE5555/report?since=2026-11-01").status_code == 404
        assert c.get("/api/meta/ads/properties/XYZ/report?since=2026-11-01").status_code == 422
        assert c.get(f"{BASE}/ONE1234/report?since=2026-11-10&until=2026-11-01").status_code == 422


def test_stale_lifetime_is_refreshed_only_for_the_owning_org():
    old = (datetime.now(timezone.utc) - timedelta(hours=7)).isoformat()
    calls: list = []
    with _como(PESSOA, admin=_world(captured_at=old), calls=calls) as c:
        assert c.get(REPORT).status_code == 200
    assert calls == [("lifetime", ["a1", "a2"])]
    calls.clear()
    with _como(PESSOA, admin=_world(captured_at=old), owner=OTHER, calls=calls) as c:
        assert c.get(REPORT).status_code == 200
    assert calls == []  # never pull the operator's ads into a different org


def test_fresh_lifetime_breakdowns_and_loaded_window_pull_nothing():
    calls: list = []
    with _como(PESSOA, calls=calls) as c:
        assert c.get(REPORT).status_code == 200
    assert calls == []


def test_stale_breakdowns_are_refreshed_only_for_the_owning_org():
    old = (datetime.now(timezone.utc) - timedelta(hours=7)).isoformat()
    calls: list = []
    with _como(PESSOA, admin=_world(breakdowns_captured_at=old), calls=calls) as c:
        assert c.get(REPORT).status_code == 200
    assert calls == [("breakdown", d) for d in BREAKDOWNS]
    calls.clear()
    with _como(PESSOA, admin=_world(breakdowns_captured_at=old), owner=OTHER, calls=calls) as c:
        assert c.get(REPORT).status_code == 200
    assert calls == []


def test_unloaded_window_without_live_source_is_reported_never_silent_zeros():
    """Prod 2026-12-01: the window section was empty with no warning."""
    admin = _world(loads=())
    admin.tables["ads_breakdown_windows"] = []
    with _como(PESSOA, admin=admin, owner=OTHER) as c:
        body = c.get(REPORT).json()
    cov = body["coverage"]
    assert cov["status"] == "no_history" and cov["history_since"] is None
    assert cov["window_missing"] == [{"since": "2026-11-01", "until": "2026-11-20"}]
    assert cov["window_missing_days"] == 20 and cov["live_source"] is False
    assert cov["breakdowns_missing"] == sorted(BREAKDOWNS) and body["report"]["breakdowns"] == {}


def test_empty_window_is_loaded_on_demand_end_to_end_then_served_from_storage():
    """The owning org's report pulls the missing window days (ad-filtered, ledgered), the stale lifetime
    and the window breakdowns through the REAL AdsLiveSource; the second request pulls nothing."""
    admin = _world(loads=())
    t = admin.tables
    t["ads_insight_snapshots"], t["ads_insight_windows"], t["ads_breakdown_windows"] = [], [], []
    adapter = ScriptedAdapter(("a1", "a2"), names=dict(ADS))
    with _como(PESSOA, admin=admin, live=_real_live(admin, adapter)) as c:
        body = c.get(REPORT).json()
        first_calls = len(adapter.calls)
        again = c.get(REPORT).json()
    daily_calls = [x for x in adapter.calls if x["time_increment"] == 1]
    assert daily_calls and all(x["object_ids"] == ["a1", "a2"] for x in daily_calls)
    led = t["ads_history_loads"]
    assert {r["source"] for r in led} == {"report_window"} and all(r["object_ids"] == ["a1", "a2"] for r in led)
    assert body["coverage"]["status"] == "complete" and body["coverage"]["days_loaded_now"] == 20
    assert body["coverage"]["history_since"] == "2026-11-01"
    assert len(body["report"]["daily"]) == 20 and body["report"]["objectives_window"]
    assert set(body["report"]["breakdowns"]) == set(BREAKDOWNS) and all(body["report"]["breakdowns"].values())
    # served from storage the second time: same report, no Graph call
    assert len(adapter.calls) == first_calls and again["report"] == body["report"]
    assert again["coverage"]["days_loaded_now"] == 0


def test_on_demand_load_is_bounded_and_the_rest_is_reported():
    admin = _world(loads=())
    calls: list = []
    with _como(PESSOA, admin=admin, calls=calls) as c:
        body = c.get(f"{BASE}/ONE1234/report?since=2026-01-01&until=2026-11-20").json()
    (daily,) = [x for x in calls if x[0] == "daily"]
    assert daily[3] == "2026-11-20"  # newest days first
    assert body["coverage"]["days_loaded_now"] == REPORT_LOAD_MAX_DAYS


# ─── report runs (history) ───────────────────────────────────────────────

RUNS = f"{BASE}/ONE1234/runs"
WINDOW = {"since": "2026-11-01", "until": "2026-11-20"}


@pytest.mark.parametrize("method,url", [("post", RUNS), ("get", "/api/meta/ads/runs?scope_key=ONE1234"),
                                        ("get", f"/api/meta/ads/runs/{uuid4()}")])
def test_runs_without_credential_are_401(anon_client, method, url):
    resp = anon_client.post(url, json=WINDOW) if method == "post" else anon_client.get(url)
    assert resp.status_code == 401


def test_runs_for_a_non_admin_person_are_403():
    with _como(PESSOA, is_admin=False) as c:
        assert c.post(RUNS, json=WINDOW).status_code == 403
        assert c.get("/api/meta/ads/runs?scope_key=ONE1234").status_code == 403


def test_create_run_stores_the_report_as_served_with_its_created_event():
    admin = _world()
    log = MirroredRunLog(RUN_LOG, admin)
    with _como(PESSOA, admin=admin, run_log=log) as c:
        served = c.get(REPORT).json()
        resp = c.post(RUNS, json=WINDOW)
    assert resp.status_code == 201
    run = resp.json()
    assert run["scope_kind"] == "property" and run["scope_key"] == "ONE1234" and run["replayed"] is False
    assert (run["window_since"], run["window_until"]) == ("2026-11-01", "2026-11-20")
    assert run["schema_version"] == served["report"]["schema"] and run["source"] == "app"
    assert run["coverage_status"] == "complete" and run["history_since"] == "2026-10-01"
    assert run["created_by"] == str(PESSOA.user_id) and run["created_by_kind"] == "user"
    assert run["report"] == served
    (ev,) = log.history(str(ORG), run["id"])
    assert ev["event_type"] == "created" and ev["to_state"] == "complete" and ev["actor_kind"] == "user"
    assert ev["data"]["intent"] == "ads_report_run_recorded" and ev["data"]["scope_key"] == "ONE1234"


def test_service_key_run_is_attributed_to_the_integration():
    key = _chave()
    with _como(key) as c:
        run = c.post(f"{RUNS}?org_id={ORG}", json=WINDOW).json()
    assert run["created_by_kind"] == "integration" and run["created_by"] == str(key.api_token_id)


def test_runs_list_newest_first_without_the_body_and_get_one():
    with _como(PESSOA) as c:
        first = c.post(RUNS, json=WINDOW).json()
        second = c.post(RUNS, json={"since": "2026-11-05", "until": "2026-11-20"}).json()
        listed = c.get("/api/meta/ads/runs?scope_key=one1234").json()["data"]
        got = c.get(f"/api/meta/ads/runs/{first['id']}").json()
    assert [r["id"] for r in listed] == [second["id"], first["id"]]
    assert all("report" not in r for r in listed)
    assert got["id"] == first["id"] and got["report"] == first["report"]


def test_a_run_of_another_org_is_404():
    admin = _world()
    log = MirroredRunLog(RUN_LOG, admin)
    with _como(PESSOA, admin=admin, run_log=log) as c:
        run = c.post(RUNS, json=WINDOW).json()
    other = AuthContext(org_id=OTHER, caller_kind="user", user_id=UUID("00000000-0000-4000-8000-0000000000c2"),
                        scopes=[], raw_token="t", api_token_id=None)
    with _como(other, admin=admin, run_log=log) as c:
        assert c.get(f"/api/meta/ads/runs/{run['id']}").status_code == 404
        assert c.get("/api/meta/ads/runs?scope_key=ONE1234").json()["data"] == []


def test_create_run_is_idempotent_on_client_event_id():
    admin = _world()
    key = str(uuid4())
    with _como(PESSOA, admin=admin) as c:
        a = c.post(RUNS, json={**WINDOW, "client_event_id": key}).json()
        b = c.post(RUNS, json={**WINDOW, "client_event_id": key})
    assert b.status_code == 201 and b.json()["id"] == a["id"] and b.json()["replayed"] is True
    assert len(admin.tables["ads_report_runs"]) == 1


def test_create_run_body_is_strict_and_unknown_property_is_404():
    with _como(PESSOA) as c:
        assert c.post(RUNS, json={**WINDOW, "sincee": "2026-11-01"}).status_code == 422
        assert c.post(RUNS, json={"since": "2026-11-20", "until": "2026-11-01"}).status_code == 422
        assert c.post(f"{BASE}/ONE5555/runs", json=WINDOW).status_code == 404
