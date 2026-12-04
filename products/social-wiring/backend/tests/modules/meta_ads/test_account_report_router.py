"""Slice A — `GET /api/meta/ads/account/report` and `POST /api/meta/ads/account/runs` (the weekly brief).

Tier ORG like the property report (`require_org_admin_or_platform_service`): strict `== 401` without a
credential (the REAL chain), 403 for a non-admin person / a cross-org `org_id` / a non-platform product token,
422 for the service key without `org_id`. The `report` is EXACTLY `ads_kpis.build_account_report(...)` over the
same stored Graph rows (no KPI is computed in the app); a run keeps it immutable with its `created` event
(`scope_kind='account'`, migration 386). No actor (a person) ever appears in the account report."""
from __future__ import annotations

import contextlib
import json
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from noctusai_lib.integrations.meta.ads_kpis import build_account_report

from app.modules.meta_ads.services.ad_keys import ONE_KEY, ONE_KEY_LABEL

from app.modules.meta_ads.services.account_report_service import AccountReportService
from app.modules.meta_ads.services.report_runs_service import RUN_LOG, ReportRunService
from tests.modules.meta_ads.test_property_report_router import ADS, ORG, OTHER, PESSOA, _chave, _world
from tests.support.meta_ads_fakes import MirroredRunLog

BASE = "/api/meta/ads/account"
REPORT = f"{BASE}/report?since=2026-11-01&until=2026-11-20"
RUNS = f"{BASE}/runs"
WINDOW = {"since": "2026-11-01", "until": "2026-11-20"}


@contextlib.contextmanager
def _como(ctx, *, admin=None, is_admin=True, run_log=None):
    from app.dependencies import get_auth_context, get_org_admin_check
    from app.main import app
    from app.modules.meta_ads.routers import ads_router as r

    admin = admin or _world()
    log = run_log or MirroredRunLog(RUN_LOG, admin)
    ov = {
        get_org_admin_check: lambda: (lambda _ctx, _req: is_admin),
        r.get_account_report_service: lambda: AccountReportService(admin_supabase=admin),
        r.get_report_run_service: lambda: ReportRunService(admin_supabase=admin, log=log),
    }
    if ctx is not None:
        ov[get_auth_context] = lambda: ctx
    app.dependency_overrides.update(ov)
    try:
        yield TestClient(app)
    finally:
        for k in ov:
            app.dependency_overrides.pop(k, None)


def _world_with_actor():
    admin = _world()
    for e in admin.tables["ads_activity_events"]:
        if e["event_key"] == "c1:1:update_campaign_run_status":
            e.update(actor_name="Fulana Gestora", actor_id="778899", old_value="ACTIVE", new_value="PAUSED")
    for o in admin.tables["ads_objects"]:
        if o["object_id"] == "c1":
            o["effective_status"] = "PAUSED"
    return admin


# ─── access tier ─────────────────────────────────────────────────────────


@pytest.mark.parametrize("method,url", [("get", REPORT), ("post", RUNS)])
def test_no_credential_is_401(anon_client, method, url):
    resp = anon_client.post(url, json=WINDOW) if method == "post" else anon_client.get(url)
    assert resp.status_code == 401


@pytest.mark.parametrize("method,url", [("get", REPORT), ("post", RUNS)])
def test_person_not_org_admin_is_403(method, url):
    with _como(PESSOA, is_admin=False) as c:
        resp = c.post(url, json=WINDOW) if method == "post" else c.get(url)
    assert resp.status_code == 403


def test_person_naming_another_org_is_403():
    with _como(PESSOA) as c:
        assert c.get(f"{REPORT}&org_id={OTHER}").status_code == 403


@pytest.mark.parametrize("ctx", [_chave(scopes=()), _chave(issuer="someone-else")])
def test_product_token_that_is_not_the_platform_key_is_403(ctx):
    with _como(ctx) as c:
        assert c.get(f"{REPORT}&org_id={ORG}").status_code == 403


def test_service_key_without_org_id_is_422_and_with_it_is_admitted():
    with _como(_chave()) as c:
        assert c.get(REPORT).status_code == 422
        assert c.get(f"{REPORT}&org_id={ORG}").status_code == 200


def test_window_is_validated():
    with _como(PESSOA) as c:
        assert c.get(f"{BASE}/report").status_code == 422
        assert c.get(f"{BASE}/report?since=2026-11-20&until=2026-11-01").status_code == 422


# ─── GET /account/report ─────────────────────────────────────────────────


def test_report_is_the_seed_engine_output_over_the_same_rows():
    admin = _world_with_actor()
    with _como(PESSOA, admin=admin) as c:
        resp = c.get(REPORT)
    assert resp.status_code == 200
    body = resp.json()
    t = admin.tables
    day = [d["raw"] for d in t["ads_insight_snapshots"] if "2026-11-01" <= d["date"] <= "2026-11-20"]
    expected = build_account_report(
        [w["raw"] for w in t["ads_insight_windows"]], day,
        key_of=ONE_KEY, key_label=ONE_KEY_LABEL,
        window_since="2026-11-01", window_until="2026-11-20", history_since="2026-10-01",
        campaign_objectives={"c1": "OUTCOME_LEADS"},
        campaigns=[{"id": "c1", "name": "Camp", "objective": "OUTCOME_LEADS", "effective_status": "PAUSED"}],
        activities=body_activities(admin),
        object_names={o["object_id"]: o["name"] for o in t["ads_objects"] if o.get("name")},
    )
    assert body["report"] == expected
    r = body["report"]
    assert r["schema"] == "noctus.meta-ads-account/v1"
    assert {p["property_code"] for p in r["properties"]} == {"ONE1234", "ONE9999"}  # the other org never leaks
    assert r["totals"]["campaigns"] == 1 and r["totals"]["active_campaigns"] == 0
    assert [f["code"] for f in r["flags"]][0] == "all_campaigns_paused"
    assert body["captured_at"]
    assert body["coverage"] == {"status": "complete", "history_since": "2026-10-01", "window_missing": [],
                                "window_missing_days": 0, "live_source": False}


def body_activities(admin):
    """What the service feeds the engine: the org's own change-log rows of the window (engine filters)."""
    svc = AccountReportService(admin_supabase=admin)
    from datetime import date
    return svc._activity_dicts(svc._activity_rows(ORG, date(2026, 11, 1), date(2026, 11, 20)))


def test_status_changes_carry_no_actor_and_only_the_org_s_flips():
    with _como(PESSOA, admin=_world_with_actor()) as c:
        r = c.get(REPORT).json()["report"]
    changes = r["status_changes"]
    assert [(x["event_type"], x["old_value"], x["new_value"]) for x in changes if x["object_id"] == "c1"] == [
        ("update_campaign_run_status", "ACTIVE", "PAUSED")]
    assert all("run_status" in x["event_type"] for x in changes)
    blob = json.dumps(r)
    assert "Fulana" not in blob and "778899" not in blob and "actor" not in blob


def test_unloaded_window_is_reported_never_silent_zeros():
    with _como(PESSOA, admin=_world(loads=())) as c:
        body = c.get(REPORT).json()
    assert body["coverage"]["status"] == "no_history" and body["coverage"]["window_missing_days"] == 20
    assert body["report"]["coverage"]["status"] == "partial"  # rows exist on some days, history unknown
    assert [f["code"] for f in body["report"]["flags"] if f["code"] == "coverage_incomplete"]


def test_org_without_ads_gets_an_empty_report_not_an_error():
    other = AuthContextFor(OTHER)
    with _como(other) as c:
        resp = c.get(REPORT)
    assert resp.status_code == 200
    rep = resp.json()["report"]
    assert rep["properties"] == [] and rep["totals"]["spend"] == 0 and rep["totals"]["leads_objective"] is None


def AuthContextFor(org):
    from noctusai_lib.api.auth.session import AuthContext

    return AuthContext(org_id=org, caller_kind="user", user_id=UUID("00000000-0000-4000-8000-0000000000c9"),
                       scopes=[], raw_token="t", api_token_id=None)


# ─── POST /account/runs ──────────────────────────────────────────────────


def test_create_run_stores_the_report_as_served_with_its_created_event():
    admin = _world()
    log = MirroredRunLog(RUN_LOG, admin)
    with _como(PESSOA, admin=admin, run_log=log) as c:
        served = c.get(REPORT).json()
        resp = c.post(RUNS, json=WINDOW)
    assert resp.status_code == 201
    run = resp.json()
    assert run["scope_kind"] == "account" and run["scope_key"] == "account" and run["replayed"] is False
    assert (run["window_since"], run["window_until"]) == ("2026-11-01", "2026-11-20")
    assert run["schema_version"] == "noctus.meta-ads-account/v1" and run["source"] == "app"
    assert run["coverage_status"] == "complete" and run["created_by_kind"] == "user"
    assert run["report"] == served
    (ev,) = log.history(str(ORG), run["id"])
    assert ev["event_type"] == "created" and ev["data"]["intent"] == "ads_report_run_recorded"
    assert ev["data"]["scope_kind"] == "account"


def test_service_key_run_is_attributed_to_the_integration_and_listed_as_account_scope():
    key = _chave()
    with _como(key) as c:
        run = c.post(f"{RUNS}?org_id={ORG}", json=WINDOW).json()
        listed = c.get(f"/api/meta/ads/runs?scope_kind=account&scope_key=account&org_id={ORG}").json()["data"]
    assert run["created_by_kind"] == "integration" and run["created_by"] == str(key.api_token_id)
    assert [r["id"] for r in listed] == [run["id"]] and "report" not in listed[0]


def test_create_run_is_idempotent_and_body_is_strict():
    admin = _world()
    key = str(uuid4())
    with _como(PESSOA, admin=admin) as c:
        a = c.post(RUNS, json={**WINDOW, "client_event_id": key}).json()
        b = c.post(RUNS, json={**WINDOW, "client_event_id": key})
        assert b.status_code == 201 and b.json()["id"] == a["id"] and b.json()["replayed"] is True
        assert c.post(RUNS, json={**WINDOW, "sincee": "2026-11-01"}).status_code == 422
        assert c.post(RUNS, json={"since": "2026-11-20", "until": "2026-11-01"}).status_code == 422
    assert len(admin.tables["ads_report_runs"]) == 1


def test_engine_diff_reads_two_stored_account_runs():
    from noctusai_lib.integrations.meta.ads_kpis import diff_account_reports

    with _como(PESSOA) as c:
        first = c.post(RUNS, json=WINDOW).json()
        second = c.post(RUNS, json={**WINDOW, "until": "2026-11-19"}).json()
    d = diff_account_reports(first["report"]["report"], second["report"]["report"])
    assert d["schema"] == "noctus.meta-ads-account-diff/v1"
    assert ADS and any(n["code"] == "window_length_differs" for n in d["notes"])
