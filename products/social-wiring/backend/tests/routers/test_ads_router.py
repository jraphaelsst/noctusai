"""Tests for the Meta Ads console router (W3.2/W3.3) —
``/api/meta/ads/*``.

Coverage:
  - Auth boundary: strict ``== 401`` for every route with no session
    (never ``in (401, 404)`` — ``KB § PATTERNS/compliance/
    auth-boundary-false-green.md``)
  - Happy path per endpoint against a seeded ``FakeMetaAdapter`` +
    ``MockSupabaseClient``
  - Org-scoping: a session for org A never sees org B's persisted rows
  - 503 "not configured" when ``settings.meta_ad_account_id`` is empty

Adapter is injected via ``app.dependency_overrides`` on
``_resolve_ads_adapter`` (the router's own DI seam, mirroring
``get_account_adapter``'s override pattern in ``test_ig_insights.py`` —
``KB § PATTERNS/backend/di-test-seam.md``, Class-B) — auth-boundary
tests deliberately do NOT override it, so the real
``Depends(get_current_user_org)`` nested inside fires.
"""
from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from noctusai_lib.integrations.meta import (
    Ad,
    AdAccount,
    AdCampaign,
    AdSet,
    FacebookPage,
    FakeMetaAdapter,
    Lead,
    LeadFieldEntry,
    LeadgenForm,
    LeadgenQuestion,
    MetaGraphError,
)
from noctusai_lib.testing import handler_status, MockSupabaseClient, bind_consent_module_to_mock

from app.config import settings

_ORG_A = "00000000-0000-4000-8000-0000000000aa"
_ORG_B = "00000000-0000-4000-8000-0000000000bb"
_ACT_ID = "873947475957808"


# ─── Schema-caching client — same shape as test_ig_insights.py's
# _SchemaCachingClient (recurrence N=2 — flagged in the delivery footer
# as a candidate for a shared `noctusai_lib.testing` helper). ──────────
class _SchemaCachingClient:
    def __init__(self, root: MockSupabaseClient) -> None:
        self._root = root
        self._scoped: dict[str, Any] = {}

    def schema(self, name: str):
        if name not in self._scoped:
            self._scoped[name] = self._root.schema(name)
        return self._scoped[name]

    def __getattr__(self, item):
        return getattr(self._root, item)


def _account() -> AdAccount:
    return AdAccount(
        id=_ACT_ID, name="One Consultoria", currency="BRL",
        timezone_name="America/Sao_Paulo",
        amount_spent="674426", balance="12519", spend_cap="50000000",
        account_status=1,
    )


def _campaign(cid: str = "camp_1") -> AdCampaign:
    return AdCampaign(
        id=cid, name="SENSEYS", objective="OUTCOME_LEADS",
        status="ACTIVE", effective_status="ACTIVE",
    )


def _adset(aid: str = "adset_1", campaign_id: str = "camp_1") -> AdSet:
    return AdSet(
        id=aid, name="Adset 1", status="ACTIVE", effective_status="ACTIVE",
        campaign_id=campaign_id, daily_budget=5000,
    )


def _ad(ad_id: str = "ad_1", adset_id: str = "adset_1") -> Ad:
    return Ad(
        id=ad_id, name="Ad 1", status="ACTIVE", effective_status="ACTIVE",
        adset_id=adset_id, creative_id="creative_1",
    )


def _seeded_adapter() -> FakeMetaAdapter:
    adapter = FakeMetaAdapter()
    acct = f"act_{_ACT_ID}"
    adapter.seed(
        ad_accounts=[_account()],
        ad_campaigns_by_account={acct: [_campaign()]},
        ad_sets_by_account={acct: [_adset()]},
        ads_by_account={acct: [_ad()]},
    )
    return adapter


@pytest.fixture(autouse=True)
def _configure_ad_account():
    original = settings.meta_ad_account_id
    settings.meta_ad_account_id = _ACT_ID  # self-patch-ok: test config, not a guard
    yield
    settings.meta_ad_account_id = original


@pytest.fixture(autouse=True)
def _clear_dependency_overrides():
    yield
    from app.main import app

    app.dependency_overrides.clear()


@pytest.fixture
def client():
    mock_sb = MockSupabaseClient()
    caching = _SchemaCachingClient(mock_sb)

    with (
        patch("noctusai_seed.database.DatabaseModule.get_client", return_value=mock_sb),
        patch("noctusai_seed.database.DatabaseModule.get_core_client", return_value=mock_sb),
        patch("noctusai_seed.database.DatabaseModule.get_admin_client", return_value=caching),
    ):
        from app.main import app

        bind_consent_module_to_mock(mock_sb)
        tc = TestClient(app)
        yield tc, mock_sb, caching


def _override_adapter(org_id: str, adapter: FakeMetaAdapter) -> None:
    from app.main import app
    from app.modules.meta_ads.routers.ads_router import _resolve_ads_adapter

    app.dependency_overrides[_resolve_ads_adapter] = lambda: (org_id, adapter)


def _override_session_org(org_id: str) -> None:
    from app.dependencies import get_current_user_org
    from app.main import app

    app.dependency_overrides[get_current_user_org] = lambda: (
        object(), "test-token", org_id,
    )


# ─── Auth boundary — strict 401, never overridden ─────────────────────
class TestAuthBoundary:
    @pytest.mark.parametrize(
        "path",
        [
            "/api/meta/ads/accounts",
            "/api/meta/ads/campaigns",
            "/api/meta/ads/campaigns/camp_1/children?level=adset",
            "/api/meta/ads/insights/series?object_id=camp_1&level=campaign&since=2026-07-01&until=2026-07-02",
            "/api/meta/ads/insights/compare?object_id=camp_1&level=campaign&since=2026-07-01&until=2026-07-02",
            "/api/meta/ads/insights/account?since=2026-07-01&until=2026-07-02",
            "/api/meta/ads/insights/pacing",
            "/api/meta/ads/leads/forms",
            "/api/meta/ads/leads/records?form_id=f1",
            "/api/meta/ads/export?format=csv&since=2026-07-01&until=2026-07-02",
            "/api/meta/ads/activities?since=2026-07-01&until=2026-07-02",
            "/api/meta/ads/controle?since=2026-07-01&until=2026-07-02",
            "/api/meta/ads/controle/planilha?since=2026-07-01&until=2026-07-02",
        ],
    )
    def test_no_session_returns_strict_401(self, client, path):
        tc, _mock_sb, _caching = client
        resp = tc.get(path)
        assert resp.status_code == 401, resp.text

    def test_sync_no_session_returns_strict_401(self, client):
        tc, _mock_sb, _caching = client
        resp = tc.post("/api/meta/ads/sync", json={"mode": "incremental"})
        assert resp.status_code == 401, resp.text

    def test_lead_sync_no_session_returns_strict_401(self, client):
        tc, _mock_sb, _caching = client
        resp = tc.post("/api/meta/ads/leads/sync", json={})
        assert resp.status_code == 401, resp.text


# ─── GET /accounts ────────────────────────────────────────────────────
class TestListAccounts:
    def test_returns_cents_shape(self, client):
        tc, _mock_sb, _caching = client
        _override_adapter(_ORG_A, _seeded_adapter())
        resp = tc.get("/api/meta/ads/accounts")
        assert resp.status_code == 200, resp.text
        data = resp.json()["data"]
        assert len(data) == 1
        assert data[0]["act_id"] == _ACT_ID
        assert data[0]["amount_spent_cents"] == 674426
        assert data[0]["currency"] == "BRL"

    def test_meta_graph_error_maps_to_uniform_gate(self, client):
        """A `MetaGraphError` from the adapter must never surface as a
        raw unhandled 500 — the shared `handle_meta_graph_error` gate
        maps it to a structured 200 (`requires_app_review`/
        `requires_setup`) or a structured 502, per
        `app.routers._meta_common`."""
        tc, _mock_sb, _caching = client

        class _Raising(FakeMetaAdapter):
            def list_ad_accounts(self):
                raise MetaGraphError(
                    "simulated graph failure", code=1, http_status=400,
                )

        _override_adapter(_ORG_A, _Raising())

        resp = tc.get("/api/meta/ads/accounts")
        assert handler_status(resp) in (200, 502), resp.text


# ─── GET /campaigns ───────────────────────────────────────────────────
class TestListCampaigns:
    def test_returns_campaigns_with_latest_none_when_no_snapshot(self, client):
        tc, mock_sb, caching = client
        _override_adapter(_ORG_A, _seeded_adapter())
        caching.schema("social_wiring").set_table_data("ads_insight_snapshots", [])

        resp = tc.get("/api/meta/ads/campaigns")
        assert resp.status_code == 200, resp.text
        data = resp.json()["data"]
        assert len(data) == 1
        assert data[0]["object_id"] == "camp_1"
        assert data[0]["latest"] is None

    def test_returns_latest_snapshot_when_present(self, client):
        tc, mock_sb, caching = client
        _override_adapter(_ORG_A, _seeded_adapter())
        caching.schema("social_wiring").set_table_data(
            "ads_insight_snapshots",
            [
                {
                    "org_id": _ORG_A,
                    "object_id": "camp_1", "date": "2026-07-01",
                    "spend_cents": 38050, "impressions": 1000,
                    "clicks": 42, "reach": 800,
                    "actions": {"lead": 12.0},
                }
            ],
        )

        resp = tc.get("/api/meta/ads/campaigns")
        assert resp.status_code == 200, resp.text
        latest = resp.json()["data"][0]["latest"]
        assert latest["spend_cents"] == 38050
        assert latest["leads"] == 12.0

    def test_latest_snapshot_counts_onsite_conversion_lead_key(self, client):
        """REGRESSION: `_campaign_out` only read `actions["lead"]` — a
        campaign latest-snapshot tile for the live pilot account (which
        uses `onsite_conversion.lead`) showed `leads: null` (rendered as
        "—", i.e. "no lead data") even though the row DID carry leads."""
        tc, mock_sb, caching = client
        _override_adapter(_ORG_A, _seeded_adapter())
        caching.schema("social_wiring").set_table_data(
            "ads_insight_snapshots",
            [
                {
                    "org_id": _ORG_A,
                    "object_id": "camp_1", "date": "2026-07-01",
                    "spend_cents": 38050, "impressions": 1000,
                    "clicks": 42, "reach": 800,
                    "actions": {"onsite_conversion.lead": 9.0},
                }
            ],
        )
        resp = tc.get("/api/meta/ads/campaigns")
        assert resp.status_code == 200, resp.text
        latest = resp.json()["data"][0]["latest"]
        assert latest["leads"] == 9.0

    def test_latest_snapshot_leads_none_when_no_lead_key_at_all(self, client):
        """A row with NO lead action key (neither `lead` nor
        `onsite_conversion.lead`) must stay `None` ("—" in the UI) — never
        a fabricated `0.0` that would misrepresent "no data" as "zero
        leads"."""
        tc, mock_sb, caching = client
        _override_adapter(_ORG_A, _seeded_adapter())
        caching.schema("social_wiring").set_table_data(
            "ads_insight_snapshots",
            [
                {
                    "org_id": _ORG_A,
                    "object_id": "camp_1", "date": "2026-07-01",
                    "spend_cents": 38050, "impressions": 1000,
                    "clicks": 42, "reach": 800,
                    "actions": {"link_click": 15.0},
                }
            ],
        )
        resp = tc.get("/api/meta/ads/campaigns")
        assert resp.status_code == 200, resp.text
        latest = resp.json()["data"][0]["latest"]
        assert latest["leads"] is None

    def test_status_filter(self, client):
        tc, _mock_sb, caching = client
        adapter = FakeMetaAdapter()
        acct = f"act_{_ACT_ID}"
        adapter.seed(
            ad_campaigns_by_account={
                acct: [
                    _campaign("camp_active"),
                    AdCampaign(id="camp_paused", status="PAUSED", effective_status="PAUSED"),
                ]
            }
        )
        _override_adapter(_ORG_A, adapter)
        caching.schema("social_wiring").set_table_data("ads_insight_snapshots", [])

        resp = tc.get("/api/meta/ads/campaigns?status=PAUSED")
        assert resp.status_code == 200, resp.text
        data = resp.json()["data"]
        assert [c["object_id"] for c in data] == ["camp_paused"]

    def test_not_configured_returns_503(self, client):
        tc, _mock_sb, _caching = client
        _override_adapter(_ORG_A, _seeded_adapter())
        settings.meta_ad_account_id = ""  # self-patch-ok: test config gap
        resp = tc.get("/api/meta/ads/campaigns")
        assert resp.status_code == 503, resp.text


# ─── GET /insights/account ────────────────────────────────────────────
class TestAccountInsights:
    def test_sums_campaigns_server_side(self, client):
        tc, _mock_sb, caching = client
        _override_adapter(_ORG_A, _seeded_adapter())
        # Two campaigns, overlapping day 07-01 + camp_1 also on 07-02.
        caching.schema("social_wiring").set_table_data(
            "ads_insight_snapshots",
            [
                {"org_id": _ORG_A, "object_id": "camp_1", "level": "campaign",
                 "date": "2026-07-01", "breakdown_key": None,
                 "spend_cents": 10000, "impressions": 500, "reach": 400,
                 "clicks": 20, "actions": {"lead": 5.0, "link_click": 15.0}},
                {"org_id": _ORG_A, "object_id": "camp_2", "level": "campaign",
                 "date": "2026-07-01", "breakdown_key": None,
                 "spend_cents": 5000, "impressions": 250, "reach": 200,
                 "clicks": 10, "actions": {"lead": 3.0}},
                {"org_id": _ORG_A, "object_id": "camp_1", "level": "campaign",
                 "date": "2026-07-02", "breakdown_key": None,
                 "spend_cents": 8000, "impressions": 300, "reach": 250,
                 "clicks": 12, "actions": {"lead": 4.0}},
            ],
        )

        resp = tc.get("/api/meta/ads/insights/account?since=2026-07-01&until=2026-07-02")
        assert resp.status_code == 200, resp.text
        body = resp.json()
        # Totals summed across both campaigns + both days.
        assert body["totals"]["spend_cents"] == 23000
        assert body["totals"]["leads"] == 12.0
        assert body["actions"]["lead"] == 12.0
        assert body["actions"]["link_click"] == 15.0
        # Daily series merged by date: 07-01 sums camp_1 + camp_2.
        by_date = {d["date"]: d for d in body["daily"]}
        assert by_date["2026-07-01"]["spend_cents"] == 15000
        assert by_date["2026-07-01"]["leads"] == 8.0
        assert by_date["2026-07-02"]["spend_cents"] == 8000

    def test_empty_is_zeros_not_error(self, client):
        tc, _mock_sb, caching = client
        _override_adapter(_ORG_A, _seeded_adapter())
        caching.schema("social_wiring").set_table_data("ads_insight_snapshots", [])
        resp = tc.get("/api/meta/ads/insights/account?since=2026-07-01&until=2026-07-02")
        assert resp.status_code == 200, resp.text
        assert resp.json()["totals"]["spend_cents"] == 0
        assert resp.json()["daily"] == []

    def test_counts_onsite_conversion_lead_key(self, client):
        """REGRESSION: `_aggregate_account_snapshots` only read
        `actions["lead"]` — the overview tiles for the live pilot account
        (which uses `onsite_conversion.lead`) showed `leads: 0`."""
        tc, _mock_sb, caching = client
        _override_adapter(_ORG_A, _seeded_adapter())
        caching.schema("social_wiring").set_table_data(
            "ads_insight_snapshots",
            [{"org_id": _ORG_A, "object_id": "camp_1", "level": "campaign",
              "date": "2026-07-01", "breakdown_key": None,
              "spend_cents": 10000, "impressions": 500, "reach": 400,
              "clicks": 20, "actions": {"onsite_conversion.lead": 6.0}}],
        )
        resp = tc.get("/api/meta/ads/insights/account?since=2026-07-01&until=2026-07-01")
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["totals"]["leads"] == 6.0
        by_date = {d["date"]: d for d in body["daily"]}
        assert by_date["2026-07-01"]["leads"] == 6.0
        # The raw per-action-type breakdown was already correct pre-fix
        # (a straight passthrough) — pin it stays that way.
        assert body["actions"]["onsite_conversion.lead"] == 6.0


# ─── GET /insights/pacing ─────────────────────────────────────────────
class TestBudgetPacingHelper:
    """Pure rollup logic — no HTTP, no adapter."""

    def test_cbo_uses_campaign_budget(self):
        from app.modules.meta_ads.routers.ads_router import _effective_daily_budget

        camp = AdCampaign(id="c", effective_status="ACTIVE", daily_budget=15000)
        assert _effective_daily_budget(camp, {}) == (15000, "campaign")

    def test_abo_sums_active_adset_budgets(self):
        from app.modules.meta_ads.routers.ads_router import _effective_daily_budget

        camp = AdCampaign(id="c", effective_status="ACTIVE")  # no campaign budget
        sets = {
            "c": [
                AdSet(id="a1", effective_status="ACTIVE", campaign_id="c", daily_budget=3000),
                AdSet(id="a2", effective_status="ACTIVE", campaign_id="c", daily_budget=2000),
                # paused ad set — must NOT count toward the daily pace
                AdSet(id="a3", effective_status="PAUSED", campaign_id="c", daily_budget=9999),
            ]
        }
        assert _effective_daily_budget(camp, sets) == (5000, "adset_rollup")

    def test_unbudgeted_campaign_excluded(self):
        from app.modules.meta_ads.routers.ads_router import _effective_daily_budget

        camp = AdCampaign(id="c", effective_status="ACTIVE")
        # only a paused ad set with a budget → no active pacing target
        sets = {"c": [AdSet(id="a", effective_status="PAUSED", campaign_id="c", daily_budget=1000)]}
        assert _effective_daily_budget(camp, sets) is None


class TestBudgetPacingEndpoint:
    def test_abo_rollup_populates_pacing(self, client):
        """The real-estate account shape: campaigns budget at the ad-set
        level (ABO), so the pacing card must roll ad-set budgets up per
        campaign — the gap the campaign-level-only read left empty."""
        tc, _mock_sb, caching = client
        adapter = FakeMetaAdapter()
        acct = f"act_{_ACT_ID}"
        adapter.seed(
            ad_accounts=[_account()],
            ad_campaigns_by_account={acct: [_campaign("camp_1")]},  # no campaign budget
            ad_sets_by_account={
                acct: [
                    AdSet(id="s1", effective_status="ACTIVE", campaign_id="camp_1", daily_budget=3000),
                    AdSet(id="s2", effective_status="ACTIVE", campaign_id="camp_1", daily_budget=2000),
                ]
            },
        )
        _override_adapter(_ORG_A, adapter)
        caching.schema("social_wiring").set_table_data(
            "ads_insight_snapshots",
            [{
                "org_id": _ORG_A, "object_id": "camp_1", "date": "2026-07-20",
                "spend_cents": 4200, "impressions": 500, "clicks": 20, "reach": 400,
                "actions": {"lead": 3.0},
            }],
        )
        resp = tc.get("/api/meta/ads/insights/pacing")
        assert resp.status_code == 200, resp.text
        rows = resp.json()["data"]
        assert len(rows) == 1
        row = rows[0]
        assert row["object_id"] == "camp_1"
        assert row["effective_daily_budget_cents"] == 5000
        assert row["budget_source"] == "adset_rollup"
        assert row["latest_spend_cents"] == 4200

    def test_cbo_skips_adset_rollup(self, client):
        tc, _mock_sb, caching = client
        adapter = FakeMetaAdapter()
        acct = f"act_{_ACT_ID}"
        adapter.seed(
            ad_accounts=[_account()],
            ad_campaigns_by_account={
                acct: [AdCampaign(
                    id="cbo_1", name="CBO", effective_status="ACTIVE", daily_budget=25000,
                )]
            },
        )
        _override_adapter(_ORG_A, adapter)
        caching.schema("social_wiring").set_table_data("ads_insight_snapshots", [])
        resp = tc.get("/api/meta/ads/insights/pacing")
        assert resp.status_code == 200, resp.text
        rows = resp.json()["data"]
        assert rows[0]["effective_daily_budget_cents"] == 25000
        assert rows[0]["budget_source"] == "campaign"

    def test_unbudgeted_account_returns_empty(self, client):
        tc, _mock_sb, caching = client
        adapter = FakeMetaAdapter()
        acct = f"act_{_ACT_ID}"
        adapter.seed(
            ad_accounts=[_account()],
            ad_campaigns_by_account={acct: [_campaign("camp_1")]},
            ad_sets_by_account={acct: []},  # no ad-set budgets anywhere
        )
        _override_adapter(_ORG_A, adapter)
        caching.schema("social_wiring").set_table_data("ads_insight_snapshots", [])
        resp = tc.get("/api/meta/ads/insights/pacing")
        assert resp.status_code == 200, resp.text
        assert resp.json()["data"] == []


# ─── GET /leads/forms · GET /leads/records ────────────────────────────
_PAGE_ID = "test-page-0000001"


def _lead_forms_adapter() -> FakeMetaAdapter:
    adapter = FakeMetaAdapter()
    adapter.seed(
        pages=[FacebookPage(id=_PAGE_ID, name="One Consultoria", access_token="PTOK")],
        leadgen_forms_by_page={
            _PAGE_ID: [
                LeadgenForm(
                    id="f1", name="[Senseys] ONE10023", status="ACTIVE",
                    locale="pt_BR", leads_count=83, page_id=_PAGE_ID,
                    questions=[
                        LeadgenQuestion(key="Até qual valor?", type="CUSTOM",
                                        options=[{"key": "A", "value": "Até R$700 Mil"}]),
                        LeadgenQuestion(key="full_name", label="Full name", type="FULL_NAME"),
                        LeadgenQuestion(key="phone_number", label="Phone", type="PHONE"),
                        LeadgenQuestion(key="email", label="Email", type="EMAIL"),
                    ],
                ),
                LeadgenForm(id="f2", name="Paused form", status="ARCHIVED",
                            leads_count=0, page_id=_PAGE_ID),
            ]
        },
        leads_by_form={
            "f1": [
                Lead(id="lead1", campaign_name="ONE10023", platform="fb",
                     field_data=[
                         LeadFieldEntry(name="full_name", values=["Maria Silva"]),
                         LeadFieldEntry(name="phone_number", values=["+5511999998888"]),
                         LeadFieldEntry(name="email", values=["maria@example.com"]),
                     ]),
            ]
        },
    )
    return adapter


class _GatedLeadsAdapter(FakeMetaAdapter):
    """Simulates the live token WITHOUT `leads_retrieval`: forms list fine,
    lead RECORDS raise the (#200) permission error."""

    def list_leads(self, form_id, *, page_id=None, limit=100):
        raise MetaGraphError("(#200) Requires leads_retrieval permission", code=200)


class TestLeadForms:
    def test_returns_inventory_schema_and_metrics(self, client):
        tc, _mock_sb, _caching = client
        _override_adapter(_ORG_A, _lead_forms_adapter())
        resp = tc.get("/api/meta/ads/leads/forms")
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["total_leads"] == 83
        assert body["forms_count"] == 2
        assert body["active_forms"] == 1
        assert body["forms_with_leads"] == 1
        assert body["pages"] == [{"id": _PAGE_ID, "name": "One Consultoria"}]
        # Fake is the "scope granted" path → records probe succeeds.
        assert body["records_available"] is True
        top = body["forms"][0]  # sorted by leads_count desc
        assert top["form_id"] == "f1"
        assert top["leads_count"] == 83
        assert [q["type"] for q in top["questions"]] == [
            "CUSTOM", "FULL_NAME", "PHONE", "EMAIL",
        ]
        assert top["questions"][0]["options"][0]["value"] == "Até R$700 Mil"

    def test_records_available_false_when_scope_gated(self, client):
        tc, _mock_sb, _caching = client
        gated = _GatedLeadsAdapter()
        gated.seed(
            pages=[FacebookPage(id=_PAGE_ID, name="One", access_token="PTOK")],
            leadgen_forms_by_page={
                _PAGE_ID: [LeadgenForm(id="f1", status="ACTIVE",
                                       leads_count=5, page_id=_PAGE_ID)]
            },
        )
        _override_adapter(_ORG_A, gated)
        resp = tc.get("/api/meta/ads/leads/forms")
        assert resp.status_code == 200, resp.text
        assert resp.json()["records_available"] is False


class TestLeadRecords:
    def test_returns_records_when_available(self, client):
        tc, _mock_sb, _caching = client
        _override_adapter(_ORG_A, _lead_forms_adapter())
        resp = tc.get(f"/api/meta/ads/leads/records?form_id=f1&page_id={_PAGE_ID}")
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["gated"] is False
        assert len(body["data"]) == 1
        fields = {f["name"]: f["values"] for f in body["data"][0]["field_data"]}
        assert fields["email"] == ["maria@example.com"]
        assert body["data"][0]["campaign_name"] == "ONE10023"

    def test_gated_returns_clean_200_not_error(self, client):
        tc, _mock_sb, _caching = client
        _override_adapter(_ORG_A, _GatedLeadsAdapter())
        resp = tc.get("/api/meta/ads/leads/records?form_id=f1")
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["gated"] is True
        assert body["data"] == []
        assert "leads_retrieval" in (body["reason"] or "")


# ─── DB-first persistence (migration 033) ─────────────────────────────
def _seed_stored_leads(caching) -> None:
    caching.schema("social_wiring").set_table_data(
        "meta_ads_lead_forms",
        [{
            "id": "f1", "org_id": _ORG_A, "page_id": "P1", "name": "Form A",
            "status": "ACTIVE", "locale": "pt_BR", "leads_count": 83,
            "questions": [{"key": "email", "label": "Email", "type": "EMAIL", "options": []}],
            "created_time": "2026-05-12T00:00:00+00:00",
            "synced_at": "2026-07-27T12:00:00+00:00",
        }],
    )
    caching.schema("social_wiring").set_table_data(
        "meta_ads_leads",
        [{
            "id": "l1", "org_id": _ORG_A, "form_id": "f1", "form_name": "Form A",
            "campaign_name": "C10023", "platform": "ig", "is_organic": False,
            "created_time": "2026-07-16T15:01:58+00:00",
            "full_name": "Maria", "email": "m@e.com", "phone": "+55",
            "answers": {"email": "m@e.com", "REF": "ONE10023"},
            "raw": [
                {"name": "email", "values": ["m@e.com"]},
                {"name": "REF", "values": ["ONE10023"]},
            ],
        }],
    )


class TestLeadsPersistence:
    def test_forms_served_from_db_when_synced(self, client):
        tc, _mock_sb, caching = client
        _override_adapter(_ORG_A, _lead_forms_adapter())  # live path must NOT win
        _seed_stored_leads(caching)
        resp = tc.get("/api/meta/ads/leads/forms")
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["source"] == "db"
        assert body["forms_count"] == 1
        assert body["total_leads"] == 83
        assert body["stored_leads"] == 1
        assert body["records_available"] is True
        assert body["last_synced_at"] == "2026-07-27T12:00:00+00:00"
        assert body["forms"][0]["questions"][0]["type"] == "EMAIL"

    def test_forms_live_fallback_before_first_sync(self, client):
        tc, _mock_sb, _caching = client
        _override_adapter(_ORG_A, _lead_forms_adapter())
        resp = tc.get("/api/meta/ads/leads/forms")  # DB empty → live
        assert resp.status_code == 200, resp.text
        assert resp.json()["source"] == "live"

    def test_records_served_from_db_when_stored(self, client):
        tc, _mock_sb, caching = client
        _override_adapter(_ORG_A, _GatedLeadsAdapter())  # live would gate; DB must win
        _seed_stored_leads(caching)
        resp = tc.get("/api/meta/ads/leads/records?form_id=f1")
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["source"] == "db"
        assert body["gated"] is False
        assert len(body["data"]) == 1
        fields = {f["name"]: f["values"] for f in body["data"][0]["field_data"]}
        assert fields["email"] == ["m@e.com"]
        assert fields["REF"] == ["ONE10023"]

    def test_sync_returns_202_and_job_id(self, client):
        tc, _mock_sb, _caching = client
        _override_adapter(_ORG_A, _lead_forms_adapter())
        resp = tc.post("/api/meta/ads/leads/sync", json={})
        assert resp.status_code == 202, resp.text
        assert resp.json()["job_id"]


# ─── GET /campaigns/{id}/children ─────────────────────────────────────
class TestListChildren:
    def test_adset_level(self, client):
        tc, _mock_sb, _caching = client
        _override_adapter(_ORG_A, _seeded_adapter())
        resp = tc.get("/api/meta/ads/campaigns/camp_1/children?level=adset")
        assert resp.status_code == 200, resp.text
        data = resp.json()["data"]
        assert data[0]["object_id"] == "adset_1"
        assert data[0]["level"] == "adset"
        assert data[0]["daily_budget_cents"] == 5000

    def test_ad_level(self, client):
        tc, _mock_sb, _caching = client
        _override_adapter(_ORG_A, _seeded_adapter())
        resp = tc.get("/api/meta/ads/campaigns/adset_1/children?level=ad")
        assert resp.status_code == 200, resp.text
        data = resp.json()["data"]
        assert data[0]["object_id"] == "ad_1"
        assert data[0]["creative_id"] == "creative_1"

    def test_ad_status_filter_drops_paused_ads_server_side(self, client):
        """Owner bug: "Ativa" listed paused ads. The ad level now has its
        own server-side filter on the ad's OWN effective_status."""
        tc, _mock_sb, _caching = client
        adapter = FakeMetaAdapter()
        acct = f"act_{_ACT_ID}"
        paused = Ad(id="ad_p", name="Pausado", status="PAUSED",
                    effective_status="PAUSED", adset_id="adset_1")
        inherited = Ad(id="ad_c", name="Campanha pausada", status="ACTIVE",
                       effective_status="CAMPAIGN_PAUSED", adset_id="adset_1")
        adapter.seed(ads_by_account={acct: [_ad(), paused, inherited]})
        _override_adapter(_ORG_A, adapter)
        resp = tc.get("/api/meta/ads/campaigns/adset_1/children?level=ad&status=ativo")
        assert resp.status_code == 200, resp.text
        assert [d["object_id"] for d in resp.json()["data"]] == ["ad_1"]
        resp = tc.get("/api/meta/ads/campaigns/adset_1/children?level=ad&status=pausado")
        assert sorted(d["object_id"] for d in resp.json()["data"]) == ["ad_c", "ad_p"]
        resp = tc.get("/api/meta/ads/campaigns/adset_1/children?level=ad")
        assert len(resp.json()["data"]) == 3  # default "todos" keeps the old contract


# ─── GET /controle (campaign-control sheet) ───────────────────────────
_CAMP_ATIVA = "camp_a"
_CAMP_PAUSADA = "camp_p"
_C1 = "11111111-1111-4111-8111-111111111111"
_C2 = "22222222-2222-4222-8222-222222222222"
_C3 = "33333333-3333-4333-8333-333333333333"


def _seed_controle(caching, *, org: str = _ORG_A) -> None:
    sw = caching.schema("social_wiring")
    sw.set_table_data("ads_objects", [
        {"id": "o1", "org_id": org, "object_id": _CAMP_ATIVA, "level": "campaign",
         "parent_id": None, "name": "Lançamento Jardins", "effective_status": "ACTIVE",
         "daily_budget_cents": 10000, "lifetime_budget_cents": None,
         "synced_at": "2026-11-29T21:10:00+00:00"},
        {"id": "o2", "org_id": org, "object_id": _CAMP_PAUSADA, "level": "campaign",
         "parent_id": None, "name": "Campanha antiga", "effective_status": "PAUSED",
         "daily_budget_cents": None, "lifetime_budget_cents": None,
         "synced_at": "2026-11-29T21:10:00+00:00"},
        {"id": "o3", "org_id": org, "object_id": "as_a", "level": "adset",
         "parent_id": _CAMP_ATIVA, "name": "Conjunto", "effective_status": "ACTIVE",
         "daily_budget_cents": None},
        {"id": "o4", "org_id": org, "object_id": "as_p", "level": "adset",
         "parent_id": _CAMP_PAUSADA, "name": "Conjunto P",
         "effective_status": "CAMPAIGN_PAUSED", "daily_budget_cents": 3000},
        # Active campaign: AP100's ad runs, AP200's ad is paused.
        {"id": "o5", "org_id": org, "object_id": "ad_100", "level": "ad",
         "parent_id": "as_a", "name": "Anúncio AP100", "effective_status": "ACTIVE"},
        {"id": "o6", "org_id": org, "object_id": "ad_200", "level": "ad",
         "parent_id": "as_a", "name": "Anúncio AP200", "effective_status": "PAUSED"},
        {"id": "o7", "org_id": org, "object_id": "ad_300", "level": "ad",
         "parent_id": "as_p", "name": "Anúncio AP300", "effective_status": "CAMPAIGN_PAUSED"},
        # An active ad on NO registered object: never matched to an imóvel by name.
        {"id": "o8", "org_id": org, "object_id": "ad_x", "level": "ad",
         "parent_id": "as_a", "name": "AP999 sem vínculo", "effective_status": "ACTIVE"},
    ])
    sw.set_table_data("campanhas", [
        {"id": _C1, "org_id": org, "nome": "Jardins", "deleted_at": None,
         "created_at": "2026-11-01T00:00:00+00:00"},
        {"id": _C2, "org_id": org, "nome": "Jardins 2", "deleted_at": None,
         "created_at": "2026-11-01T00:00:00+00:00"},
        {"id": _C3, "org_id": org, "nome": "Antiga", "deleted_at": None,
         "created_at": "2026-10-01T00:00:00+00:00"},
    ])
    sw.set_table_data("campanha_veiculacoes", [
        {"id": "v1", "org_id": org, "campanha_id": _C1, "canal": "meta_ads",
         "nivel": "ad", "ref_codigo": "ad_100"},
        {"id": "v2", "org_id": org, "campanha_id": _C2, "canal": "meta_ads",
         "nivel": "ad", "ref_codigo": "ad_200"},
        {"id": "v3", "org_id": org, "campanha_id": _C3, "canal": "meta_ads",
         "nivel": "campaign", "ref_codigo": _CAMP_PAUSADA},
    ])
    sw.set_table_data("campanha_imoveis", [
        {"org_id": org, "campanha_id": _C1, "imovel_ref_id": "r100"},
        {"org_id": org, "campanha_id": _C2, "imovel_ref_id": "r200"},
        {"org_id": org, "campanha_id": _C3, "imovel_ref_id": "r300"},
    ])
    sw.set_table_data("imovel_registry", [
        {"id": "r100", "org_id": org, "codigo_canonical": "AP100",
         "codigo_display": "AP100", "snap_titulo": "Apto Jardins 100"},
        {"id": "r200", "org_id": org, "codigo_canonical": "AP200",
         "codigo_display": "AP200", "snap_titulo": "Apto Jardins 200"},
        {"id": "r300", "org_id": org, "codigo_canonical": "AP300",
         "codigo_display": "AP300", "snap_titulo": "Casa 300"},
    ])
    sw.set_table_data("ads_insight_snapshots", [
        {"id": "s1", "org_id": org, "object_id": _CAMP_ATIVA, "level": "campaign",
         "date": "2026-11-20", "breakdown_key": None, "spend_cents": 15000,
         "actions": {"onsite_conversion.lead": 3.0}},
        {"id": "s2", "org_id": org, "object_id": _CAMP_ATIVA, "level": "campaign",
         "date": "2026-11-21", "breakdown_key": None, "spend_cents": 5000,
         "actions": {"onsite_conversion.lead": 1.0}},
        {"id": "s0", "org_id": org, "object_id": _CAMP_ATIVA, "level": "campaign",
         "date": "2026-10-02", "breakdown_key": None, "spend_cents": 900,
         "actions": {}},
    ])
    sw.set_table_data("ads_activity_events", [
        {"id": "e1", "org_id": org, "object_id": "ad_200", "object_level": "ad",
         "event_type": "update_ad_run_status",
         "occurred_at": "2026-11-22T13:00:00+00:00", "actor_name": "Gestor",
         "old_value": "ACTIVE", "new_value": "PAUSED"},
    ])


class TestControle:
    _Q = "/api/meta/ads/controle?since=2026-11-01&until=2026-11-30"

    def test_default_ativa_ativo_hides_paused_ads_and_paused_campaigns(self, client):
        """RED-FIRST for the owner bug "filtering Ativa still shows paused
        ads": default = Campanha Ativo AND Anúncio Ativo, both server-side."""
        tc, _mock_sb, caching = client
        _override_session_org(_ORG_A)
        _seed_controle(caching)
        resp = tc.get(self._Q)
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert [c["object_id"] for c in body["campanhas"]] == [_CAMP_ATIVA]
        assert [(i["codigo"], i["status_anuncio"]) for i in body["imoveis"]] == [
            ("AP100", "ativo")
        ]
        camp = body["campanhas"][0]
        assert camp["anuncios_no_filtro"] == 2 and camp["anuncios_total"] == 3
        assert camp["imoveis"] == ["AP100", "AP200"]
        assert camp["gasto_cents"] == 20000 and camp["leads"] == 4.0
        assert camp["custo_por_lead_cents"] == 5000
        assert camp["orcamento_diario_cents"] == 10000
        assert body["imoveis"][0]["primeiro_gasto"] == "2026-10-02"

    def test_campaign_active_ad_paused(self, client):
        tc, _mock_sb, caching = client
        _override_session_org(_ORG_A)
        _seed_controle(caching)
        body = tc.get(self._Q + "&status_campanha=ativo&status_anuncio=pausado").json()
        assert [(i["codigo"], i["status_anuncio"]) for i in body["imoveis"]] == [
            ("AP200", "pausado")
        ]

    def test_paused_campaign_counts_inherited_ad_pause(self, client):
        tc, _mock_sb, caching = client
        _override_session_org(_ORG_A)
        _seed_controle(caching)
        body = tc.get(self._Q + "&status_campanha=pausado&status_anuncio=pausado").json()
        assert [c["object_id"] for c in body["campanhas"]] == [_CAMP_PAUSADA]
        assert [i["codigo"] for i in body["imoveis"]] == ["AP300"]
        # ABO rollup sums ACTIVE ad sets only: the paused one contributes nothing.
        assert body["campanhas"][0]["orcamento_diario_cents"] is None

    def test_unlinked_ad_is_never_guessed_from_its_name(self, client):
        tc, _mock_sb, caching = client
        _override_session_org(_ORG_A)
        _seed_controle(caching)
        body = tc.get(self._Q + "&status_campanha=todos&status_anuncio=todos").json()
        assert "AP999" not in {i["codigo"] for i in body["imoveis"]}

    def test_change_history_rolled_up_to_campaign(self, client):
        tc, _mock_sb, caching = client
        _override_session_org(_ORG_A)
        _seed_controle(caching)
        camp = tc.get(self._Q).json()["campanhas"][0]
        assert len(camp["alteracoes"]) == 1
        alt = camp["alteracoes"][0]
        assert (alt["o_que"], alt["de"], alt["para"]) == ("Status", "ACTIVE", "PAUSED")

    def test_search_matches_imovel_code(self, client):
        tc, _mock_sb, caching = client
        _override_session_org(_ORG_A)
        _seed_controle(caching)
        assert tc.get(self._Q + "&busca=ap100").json()["campanhas"]
        assert tc.get(self._Q + "&busca=nada-disso").json()["campanhas"] == []

    def test_gap_reported_when_campaign_has_no_imovel(self, client):
        tc, _mock_sb, caching = client
        _override_session_org(_ORG_A)
        _seed_controle(caching)
        caching.schema("social_wiring").set_table_data("campanha_veiculacoes", [])
        body = tc.get(self._Q).json()
        assert body["imoveis"] == []
        assert any("sem imóvel vinculado" in g for g in body["lacunas"])

    def test_org_scoped(self, client):
        tc, _mock_sb, caching = client
        _override_session_org(_ORG_B)
        _seed_controle(caching, org=_ORG_A)
        body = tc.get(self._Q + "&status_campanha=todos&status_anuncio=todos").json()
        assert body["campanhas"] == [] and body["imoveis"] == []

    def test_invalid_status_is_422(self, client):
        tc, _mock_sb, _caching = client
        _override_session_org(_ORG_A)
        assert tc.get(self._Q + "&status_campanha=ACTIVE").status_code == 422

    def test_planilha_xlsx_is_one_clean_sheet(self, client):
        from io import BytesIO

        from openpyxl import load_workbook

        tc, _mock_sb, caching = client
        _override_session_org(_ORG_A)
        _seed_controle(caching)
        resp = tc.get("/api/meta/ads/controle/planilha?since=2026-11-01&until=2026-11-30")
        assert resp.status_code == 200, resp.text
        assert "spreadsheetml" in resp.headers["content-type"]
        assert ".xlsx" in resp.headers["content-disposition"]
        wb = load_workbook(BytesIO(resp.content))
        assert wb.sheetnames == ["Controle"]
        cells = [
            c for row in wb["Controle"].iter_rows(values_only=True) for c in row
            if c is not None
        ]
        assert "Período: 01/11/2026 a 30/11/2026" in cells
        assert any(str(c).startswith("Gerado em: ") for c in cells)
        assert "Lançamento Jardins" in cells and "AP100" in cells
        assert "Apto Jardins 200" not in cells  # the paused ad's imóvel row is filtered out
        assert 200.0 in cells  # R$ 200,00 spend as a real number, not text

    def test_planilha_csv_fallback(self, client):
        tc, _mock_sb, caching = client
        _override_session_org(_ORG_A)
        _seed_controle(caching)
        resp = tc.get(
            "/api/meta/ads/controle/planilha?since=2026-11-01&until=2026-11-30&formato=csv"
        )
        assert resp.status_code == 200, resp.text
        assert "text/csv" in resp.headers["content-type"]
        assert "Lançamento Jardins;Ativo" in resp.text
        assert "AP100;Apto Jardins 100" in resp.text


# ─── GET /insights/series ─────────────────────────────────────────────
class TestInsightsSeries:
    def test_campaign_level_reads_persisted_snapshots(self, client):
        tc, _mock_sb, caching = client
        _override_adapter(_ORG_A, _seeded_adapter())
        caching.schema("social_wiring").set_table_data(
            "ads_insight_snapshots",
            [
                {
                    "org_id": _ORG_A,
                    "object_id": "camp_1", "date": "2026-07-01",
                    "breakdown_key": None,
                    "spend_cents": 38050, "impressions": 1000, "reach": 800,
                    "clicks": 42, "cpc_cents": 906, "cpm_cents": 38050,
                    "ctr": 4.2, "actions": {"lead": 12.0}, "action_values": {},
                }
            ],
        )
        resp = tc.get(
            "/api/meta/ads/insights/series"
            "?object_id=camp_1&level=campaign&since=2026-07-01&until=2026-07-01"
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["object_id"] == "camp_1"
        assert len(body["rows"]) == 1
        assert body["rows"][0]["spend_cents"] == 38050
        assert body["rows"][0]["actions"] == {"lead": 12.0}

    def test_adset_level_reads_live_from_adapter(self, client):
        from noctusai_lib.integrations.meta import AdInsightsRow, AdInsightsSeries

        tc, _mock_sb, _caching = client
        adapter = _seeded_adapter()
        adapter.seed(
            ad_insights_series={
                "adset_1": AdInsightsSeries(
                    object_id="adset_1", level="adset",
                    rows=[
                        AdInsightsRow(
                            date_start="2026-07-01",
                            metrics={"spend": 100.0, "impressions": 500.0},
                            actions={"lead": 3.0},
                        )
                    ],
                )
            }
        )
        _override_adapter(_ORG_A, adapter)

        resp = tc.get(
            "/api/meta/ads/insights/series"
            "?object_id=adset_1&level=adset&since=2026-07-01&until=2026-07-01"
        )
        assert resp.status_code == 200, resp.text
        row = resp.json()["rows"][0]
        assert row["spend_cents"] == 10000
        assert row["actions"] == {"lead": 3.0}

    def test_campaign_breakdown_goes_live_not_snapshots(self, client):
        """A `breakdown=` request (placement-split chart) must fetch LIVE
        from the adapter EVEN at campaign level — the backfill stores only
        unbroken snapshots, so a breakdown read from the snapshot table
        would be empty. Assert the response carries the adapter's
        breakdown-split rows, not the (differing) snapshot."""
        from noctusai_lib.integrations.meta import AdInsightsRow, AdInsightsSeries

        tc, _mock_sb, caching = client
        adapter = _seeded_adapter()
        adapter.seed(
            ad_insights_series={
                "camp_1": AdInsightsSeries(
                    object_id="camp_1", level="campaign",
                    rows=[
                        AdInsightsRow(
                            date_start="2026-07-01",
                            metrics={"spend": 60.0},
                            breakdown={"publisher_platform": "instagram"},
                        ),
                        AdInsightsRow(
                            date_start="2026-07-01",
                            metrics={"spend": 40.0},
                            breakdown={"publisher_platform": "facebook"},
                        ),
                    ],
                )
            }
        )
        _override_adapter(_ORG_A, adapter)
        # A snapshot exists with DIFFERENT spend — if the code wrongly read
        # snapshots, we'd see 99999, not the live 6000/4000.
        caching.schema("social_wiring").set_table_data(
            "ads_insight_snapshots",
            [{"org_id": _ORG_A, "object_id": "camp_1", "date": "2026-07-01",
              "breakdown_key": None, "spend_cents": 99999, "actions": {}, "action_values": {}}],
        )

        resp = tc.get(
            "/api/meta/ads/insights/series?object_id=camp_1&level=campaign"
            "&since=2026-07-01&until=2026-07-01&breakdown=publisher_platform"
        )
        assert resp.status_code == 200, resp.text
        rows = resp.json()["rows"]
        by_plat = {r["breakdown"]["publisher_platform"]: r["spend_cents"] for r in rows}
        assert by_plat == {"instagram": 6000, "facebook": 4000}


# ─── GET /insights/compare ──────────────────────────────────────────────
class TestInsightsCompare:
    """Meta reports lead-gen conversions under `actions["lead"]` (off-
    Facebook pixel/CAPI) OR `actions["onsite_conversion.lead"]` (native
    Instant Form) — see `app.modules.meta_ads.services.leads` for the
    reconciliation. These tests pin `_sum_totals`/`leads_from_actions`
    against BOTH keys so a pilot account using only the onsite key (the
    live production account) is never silently reported as zero leads."""

    def test_counts_onsite_conversion_lead_key(self, client):
        """REGRESSION: before the fix, `_sum_totals` only read
        `actions["lead"]`, so an account whose rows carry ONLY
        `onsite_conversion.lead` (the live pilot account) reported
        `leads=0` here — this must FAIL against the pre-fix code and PASS
        after."""
        tc, _mock_sb, caching = client
        _override_adapter(_ORG_A, _seeded_adapter())
        caching.schema("social_wiring").set_table_data(
            "ads_insight_snapshots",
            [{"org_id": _ORG_A, "object_id": "camp_1", "level": "campaign",
              "date": "2026-07-01", "breakdown_key": None,
              "spend_cents": 10000, "impressions": 500, "reach": 400,
              "clicks": 20, "actions": {"onsite_conversion.lead": 7.0}}],
        )
        resp = tc.get(
            "/api/meta/ads/insights/compare"
            "?object_id=camp_1&level=campaign&since=2026-07-01&until=2026-07-01"
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["current"]["leads"] == 7.0
        assert body["deltas"]["leads"]["abs"] == 7.0

    def test_sums_both_lead_action_keys_on_the_same_row_without_double_counting(
        self, client
    ):
        """A row that legitimately carries BOTH keys (e.g. a campaign
        configured with "Website + Instant forms" conversion locations)
        represents leads captured through TWO distinct channels, not one
        physical lead double-tagged — Meta's `action_type` breakdown never
        tags a single conversion event under two types. The honest total
        is the SUM (5 + 3 = 8), not a `??` first-match (which would drop
        one channel's leads)."""
        tc, _mock_sb, caching = client
        _override_adapter(_ORG_A, _seeded_adapter())
        caching.schema("social_wiring").set_table_data(
            "ads_insight_snapshots",
            [{"org_id": _ORG_A, "object_id": "camp_1", "level": "campaign",
              "date": "2026-07-01", "breakdown_key": None,
              "spend_cents": 10000, "impressions": 500, "reach": 400,
              "clicks": 20,
              "actions": {"lead": 5.0, "onsite_conversion.lead": 3.0}}],
        )
        resp = tc.get(
            "/api/meta/ads/insights/compare"
            "?object_id=camp_1&level=campaign&since=2026-07-01&until=2026-07-01"
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["current"]["leads"] == 8.0

    def test_row_with_neither_lead_key_contributes_zero_not_error(self, client):
        tc, _mock_sb, caching = client
        _override_adapter(_ORG_A, _seeded_adapter())
        caching.schema("social_wiring").set_table_data(
            "ads_insight_snapshots",
            [{"org_id": _ORG_A, "object_id": "camp_1", "level": "campaign",
              "date": "2026-07-01", "breakdown_key": None,
              "spend_cents": 10000, "impressions": 500, "reach": 400,
              "clicks": 20, "actions": {"link_click": 15.0}}],
        )
        resp = tc.get(
            "/api/meta/ads/insights/compare"
            "?object_id=camp_1&level=campaign&since=2026-07-01&until=2026-07-01"
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["current"]["leads"] == 0.0


# ─── GET /export ──────────────────────────────────────────────────────
class TestExport:
    def _seed(self, caching):
        caching.schema("social_wiring").set_table_data(
            "ads_accounts",
            [{"org_id": _ORG_A, "name": "One Consultoria", "currency": "BRL"}],
        )
        caching.schema("social_wiring").set_table_data(
            "ads_objects",
            [{"org_id": _ORG_A, "object_id": "camp_1", "level": "campaign",
              "name": "Campanha Leads", "objective": "OUTCOME_LEADS",
              "effective_status": "ACTIVE"}],
        )
        caching.schema("social_wiring").set_table_data(
            "ads_insight_snapshots",
            [{"org_id": _ORG_A, "object_id": "camp_1", "level": "campaign",
              "date": "2026-07-01", "breakdown_key": None,
              "spend_cents": 50000, "impressions": 2000, "reach": 1500,
              "clicks": 80, "actions": {"lead": 20.0}, "action_values": {}}],
        )

    def test_csv_export(self, client):
        tc, _mock_sb, caching = client
        _override_adapter(_ORG_A, _seeded_adapter())
        self._seed(caching)
        resp = tc.get("/api/meta/ads/export?format=csv&since=2026-07-01&until=2026-07-01")
        assert resp.status_code == 200, resp.text
        assert "text/csv" in resp.headers["content-type"]
        assert "attachment" in resp.headers["content-disposition"]
        body = resp.text
        assert "Campanha Leads" in body
        assert "LEADS" in body  # objective stripped of OUTCOME_
        assert "500.00" in body  # 50000 cents → reais
        assert "TOTAL" in body

    def test_csv_export_counts_onsite_conversion_lead_key(self, client):
        """REGRESSION: the export aggregator only read `actions["lead"]`
        — a CSV/PDF report for the live pilot account (which uses
        `onsite_conversion.lead`) showed 0 leads and a blank Custo/lead."""
        tc, _mock_sb, caching = client
        _override_adapter(_ORG_A, _seeded_adapter())
        caching.schema("social_wiring").set_table_data(
            "ads_accounts",
            [{"org_id": _ORG_A, "name": "One Consultoria", "currency": "BRL"}],
        )
        caching.schema("social_wiring").set_table_data(
            "ads_objects",
            [{"org_id": _ORG_A, "object_id": "camp_1", "level": "campaign",
              "name": "Campanha Leads", "objective": "OUTCOME_LEADS",
              "effective_status": "ACTIVE"}],
        )
        caching.schema("social_wiring").set_table_data(
            "ads_insight_snapshots",
            [{"org_id": _ORG_A, "object_id": "camp_1", "level": "campaign",
              "date": "2026-07-01", "breakdown_key": None,
              "spend_cents": 50000, "impressions": 2000, "reach": 1500,
              "clicks": 80, "actions": {"onsite_conversion.lead": 20.0},
              "action_values": {}}],
        )
        resp = tc.get("/api/meta/ads/export?format=csv&since=2026-07-01&until=2026-07-01")
        assert resp.status_code == 200, resp.text
        body = resp.text
        # Leads column (20) + Custo/lead (round(50000/20)=2500 cents =
        # R$25.00) — both would be 0/blank pre-fix since only
        # `onsite_conversion.lead` is present on the row.
        assert "Campanha Leads,LEADS,ACTIVE,500.00,20,25.00,2000,1500,80" in body

    def test_pdf_export(self, client):
        tc, _mock_sb, caching = client
        _override_adapter(_ORG_A, _seeded_adapter())
        self._seed(caching)
        resp = tc.get("/api/meta/ads/export?format=pdf&since=2026-07-01&until=2026-07-01")
        assert resp.status_code == 200, resp.text
        assert resp.headers["content-type"] == "application/pdf"
        assert resp.content[:5] == b"%PDF-"  # a real PDF


# ─── GET /activities ──────────────────────────────────────────────────
class TestListActivities:
    def test_reads_persisted_events(self, client):
        tc, _mock_sb, caching = client
        _override_adapter(_ORG_A, _seeded_adapter())
        caching.schema("social_wiring").set_table_data(
            "ads_activity_events",
            [
                {
                    "org_id": _ORG_A,
                    "object_id": "camp_1", "object_level": "campaign",
                    "event_type": "update_ad_run_status",
                    "occurred_at": "2026-07-01T12:00:00+00:00",
                    "actor_name": "Leonardo Salomão",
                    "old_value": "PAUSED", "new_value": "ACTIVE",
                }
            ],
        )
        resp = tc.get(
            "/api/meta/ads/activities?since=2026-07-01&until=2026-07-02"
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()["data"]
        assert len(data) == 1
        assert data[0]["event_type"] == "update_ad_run_status"
        assert data[0]["new_value"] == "ACTIVE"


# ─── Org scoping ──────────────────────────────────────────────────────
class TestOrgScoping:
    def test_org_a_session_never_sees_org_b_activity_rows(self, client):
        """A session authenticated for org A must not see org B's
        persisted activity rows even though both exist in the same
        (mocked) table."""
        tc, _mock_sb, caching = client
        _override_session_org(_ORG_A)
        caching.schema("social_wiring").set_table_data(
            "ads_activity_events",
            [
                {
                    "org_id": _ORG_B, "object_id": "camp_b",
                    "object_level": "campaign", "event_type": "update",
                    "occurred_at": "2026-07-01T12:00:00+00:00",
                    "actor_name": "Org B Actor",
                    "old_value": None, "new_value": None,
                },
                {
                    "org_id": _ORG_A, "object_id": "camp_a",
                    "object_level": "campaign", "event_type": "update",
                    "occurred_at": "2026-07-01T12:00:00+00:00",
                    "actor_name": "Org A Actor",
                    "old_value": None, "new_value": None,
                },
            ],
        )
        resp = tc.get(
            "/api/meta/ads/activities?since=2026-07-01&until=2026-07-02"
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()["data"]
        assert len(data) == 1
        assert data[0]["object_id"] == "camp_a"


# ─── POST /sync · GET /sync/{job_id} ──────────────────────────────────
class TestSync:
    def test_start_sync_returns_202_with_job_id(self, client):
        tc, _mock_sb, _caching = client
        _override_adapter(_ORG_A, _seeded_adapter())
        resp = tc.post("/api/meta/ads/sync", json={"mode": "incremental"})
        assert resp.status_code == 202, resp.text
        assert "job_id" in resp.json()

    def test_sync_status_unknown_job_returns_404(self, client):
        tc, _mock_sb, _caching = client
        _override_session_org(_ORG_A)
        resp = tc.get("/api/meta/ads/sync/does-not-exist")
        assert resp.status_code == 404, resp.text

    def test_sync_status_reachable_after_start(self, client):
        tc, _mock_sb, _caching = client
        _override_adapter(_ORG_A, _seeded_adapter())
        _override_session_org(_ORG_A)
        started = tc.post("/api/meta/ads/sync", json={"mode": "incremental"})
        job_id = started.json()["job_id"]
        resp = tc.get(f"/api/meta/ads/sync/{job_id}")
        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] in ("running", "done", "error")

    def test_sync_status_of_another_orgs_job_is_404(self, client):
        """OWASP API1 BOLA: a job id is not a capability -- org B polling org A's job gets a 404."""
        tc, _mock_sb, _caching = client
        _override_adapter(_ORG_A, _seeded_adapter())
        _override_session_org(_ORG_A)
        job_id = tc.post("/api/meta/ads/sync", json={"mode": "incremental"}).json()["job_id"]
        _override_session_org(_ORG_B)
        assert tc.get(f"/api/meta/ads/sync/{job_id}").status_code == 404

    def test_sync_status_requires_a_session(self, client):
        tc, _mock_sb, _caching = client
        assert tc.get("/api/meta/ads/sync/any-job").status_code == 401
