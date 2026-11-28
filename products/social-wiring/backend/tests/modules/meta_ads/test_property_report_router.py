"""S2b — `GET /api/meta/ads/properties` and `GET /api/meta/ads/properties/{code}/report`.

Tier ORG (`require_org_admin_or_platform_service`): strict `== 401` without a credential (the REAL
chain), 403 for a non-admin person / a cross-org `org_id` / a product token without
`platform:admin` or minted by anyone but the platform; 422 for the service key without `org_id`;
200 for an org admin and for the service key naming the org.

Parity: the `report` is EXACTLY `ads_kpis.build_property_report(...).to_dict()` over the same stored
Graph rows (no KPI is computed in the app). Seams: the routes' own `Depends` (`get_auth_context`,
`get_org_admin_check`, `get_property_report_service`, `get_ads_owner_org`,
`get_ads_lifetime_refresher`); nothing of ours is patched."""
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

from app.modules.meta_ads.services.property_report_service import PropertyReportService
from tests.support.meta_ads_fakes import FakeAdminClient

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


def _world(*, captured_at=None) -> FakeAdminClient:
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
    t["ads_activity_events"] = [
        {"id": "e1", "org_id": str(ORG), "event_key": "s1:1:update_ad_set_budget", "object_id": "s1",
         "object_level": "ad_set", "event_type": "update_ad_set_budget",
         "occurred_at": "2026-11-05T10:00:00+00:00", "raw": {}},
        {"id": "e2", "org_id": str(ORG), "event_key": "a3:1:x", "object_id": "a3", "object_level": "ad",
         "event_type": "update_ad_run_status", "occurred_at": "2026-11-05T10:00:00+00:00", "raw": {}},
        {"id": "e3", "org_id": str(ORG), "event_key": "a1:old", "object_id": "a1", "object_level": "ad",
         "event_type": "create_ad", "occurred_at": "2026-09-01T10:00:00+00:00", "raw": {}},
    ]
    return admin


@contextlib.contextmanager
def _como(ctx, *, admin=None, is_admin=True, owner=ORG, refreshes=None):
    from app.dependencies import get_auth_context, get_org_admin_check
    from app.main import app
    from app.modules.meta_ads.routers import ads_router as r

    admin = admin or _world()

    def refresher(org_id, ids):
        (refreshes if refreshes is not None else []).append((org_id, sorted(ids)))
        return 0

    ov = {
        get_org_admin_check: lambda: (lambda _ctx, _req: is_admin),
        r.get_property_report_service: lambda: PropertyReportService(admin_supabase=admin),
        r.get_ads_owner_org: lambda: owner,
        r.get_ads_lifetime_refresher: lambda: refresher,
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
        [d["raw"] for d in t["ads_insight_snapshots"]
         if d["object_id"] in ours and "2026-11-01" <= d["date"] <= "2026-11-20"],
        property_code="ONE1234", window_since="2026-11-01", window_until="2026-11-20",
        adset_siblings={"s1": [{"name": n, "effective_status": "ACTIVE"} for _a, n in ADS]},
        campaign_objectives={"c1": "OUTCOME_LEADS"},
    ).to_dict()
    assert body["report"] == expected
    assert body["report"]["property_code"] == "ONE1234"
    # Scoped to the property's ads and ad sets, inside the window.
    assert [e["id"] for e in body["activity"]] == ["s1:1:update_ad_set_budget"]
    assert [s["id"] for s in body["adsets"]] == ["s1"] and body["adsets"][0]["daily_budget"] == 5000
    assert body["captured_at"]


def test_report_code_is_case_insensitive_and_unknown_code_is_404():
    with _como(PESSOA) as c:
        assert c.get("/api/meta/ads/properties/one1234/report?since=2026-11-01").status_code == 200
        assert c.get("/api/meta/ads/properties/ONE5555/report?since=2026-11-01").status_code == 404
        assert c.get("/api/meta/ads/properties/XYZ/report?since=2026-11-01").status_code == 422
        assert c.get(f"{BASE}/ONE1234/report?since=2026-11-10&until=2026-11-01").status_code == 422


def test_stale_lifetime_is_refreshed_only_for_the_owning_org():
    old = (datetime.now(timezone.utc) - timedelta(hours=7)).isoformat()
    calls: list = []
    with _como(PESSOA, admin=_world(captured_at=old), refreshes=calls) as c:
        assert c.get(REPORT).status_code == 200
    assert calls == [(ORG, ["a1", "a2"])]
    calls.clear()
    with _como(PESSOA, admin=_world(captured_at=old), owner=OTHER, refreshes=calls) as c:
        assert c.get(REPORT).status_code == 200
    assert calls == []  # never pull the operator's ads into a different org


def test_fresh_lifetime_is_not_refreshed():
    calls: list = []
    with _como(PESSOA, refreshes=calls) as c:
        assert c.get(REPORT).status_code == 200
    assert calls == []
