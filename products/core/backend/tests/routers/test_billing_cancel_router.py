"""Customer cancel (`POST /api/billing/cancel`) through the managed billing service.

Same wiring as the admin router tests: FastAPI `dependency_overrides` for the
context / trusted DB / session user; role checks and services run for real.
Fake gateways record what was asked of them.
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from noctusai_lib.integrations.payments.types import GatewaySubscription

from app.main import app
from app.routers.billing import get_legacy_canceller
from app.services.billing_context import get_billing_context
from app.services.trusted_auth import get_session_user, get_trusted_db
from tests.billing_fakes import (
    MEMBER_USER,
    ORG_ID,
    OTHER_ORG_ID,
    OWNER_USER,
    PRODUCT_ID,
    legacy_subscription,
    make_ctx,
    managed_subscription,
    seed_catalog,
    seed_users,
)

SUB_ID = "66666666-6666-6666-6666-666666666666"
USERS = {"owner": OWNER_USER, "member": MEMBER_USER}


@pytest.fixture
def env():
    ctx, fakes = make_ctx()
    seed_catalog(fakes.db)
    seed_users(fakes.db)
    for table in ("subscriptions", "licenses", "audit_logs"):
        fakes.db.set_table_data(table, [])
    state = SimpleNamespace(ctx=ctx, fakes=fakes, user="owner", legacy_calls=[])

    async def session_user():
        return SimpleNamespace(id=USERS[state.user])

    def legacy_cancel(org_id, *, at_period_end):
        state.legacy_calls.append((org_id, at_period_end))
        return {"id": "77777777-7777-7777-7777-777777777777", "status": "active"}

    app.dependency_overrides[get_billing_context] = lambda: ctx
    app.dependency_overrides[get_trusted_db] = lambda: fakes.db
    app.dependency_overrides[get_session_user] = session_user
    app.dependency_overrides[get_legacy_canceller] = lambda: legacy_cancel
    state.client = TestClient(app)
    yield state
    app.dependency_overrides.clear()


def _license(sub_id: str = SUB_ID) -> dict:
    return {"id": "l1", "org_id": ORG_ID, "product_id": PRODUCT_ID, "status": "active",
            "source": "subscription", "subscription_id": sub_id}


def _register_gateway_sub(env, gateway: str, gateway_id: str) -> None:
    env.fakes.gateways[gateway].subscriptions[gateway_id] = GatewaySubscription(
        id_at_gateway=gateway_id, customer_id_at_gateway="c", external_reference=ORG_ID, status="active")


def _licenses(env) -> list[dict]:
    return env.fakes.db.table("licenses").select("*").execute().data


def test_no_token_is_strictly_401():
    ctx, fakes = make_ctx()
    app.dependency_overrides[get_billing_context] = lambda: ctx
    app.dependency_overrides[get_trusted_db] = lambda: fakes.db
    try:
        resp = TestClient(app).post("/api/billing/cancel", json={"at_period_end": True})
    finally:
        app.dependency_overrides.clear()
    assert resp.status_code == 401


def test_plain_member_is_403(env):
    env.user = "member"
    env.fakes.db.set_table_data("subscriptions", [managed_subscription()])
    resp = env.client.post("/api/billing/cancel", json={"at_period_end": False})
    assert resp.status_code == 403
    assert env.fakes.db.table("subscriptions").updated_payloads == []


def test_asaas_immediate_cancel_stops_gateway_and_revokes_license(env):
    env.fakes.db.set_table_data("subscriptions", [managed_subscription(gateway="asaas", gateway_subscription_id="sub_as")])
    env.fakes.db.set_table_data("licenses", [_license()])
    _register_gateway_sub(env, "asaas", "sub_as")
    resp = env.client.post("/api/billing/cancel", json={"at_period_end": False})
    assert resp.status_code == 200, resp.text
    assert resp.json()["data"]["status"] == "canceled"
    assert ("cancel_subscription", "sub_as") in env.fakes.gateways["asaas"].calls
    assert _licenses(env)[0]["status"] == "revoked"


def test_stripe_immediate_cancel_stops_gateway_and_revokes_license(env):
    env.fakes.db.set_table_data("subscriptions", [managed_subscription()])
    env.fakes.db.set_table_data("licenses", [_license()])
    _register_gateway_sub(env, "stripe", "sub_gw_1")
    resp = env.client.post("/api/billing/cancel", json={"at_period_end": False})
    assert resp.status_code == 200, resp.text
    assert resp.json()["data"]["status"] == "canceled"
    assert ("cancel_subscription", "sub_gw_1") in env.fakes.gateways["stripe"].calls
    assert _licenses(env)[0]["status"] == "revoked"
    # Status moved through the transition log: one intent-named event each, by the caller.
    (sub_event,) = env.fakes.subscription_log.of(SUB_ID)
    assert (sub_event["event_type"], sub_event["from_state"], sub_event["to_state"]) == ("cancelled", "active", "canceled")
    assert (sub_event["actor_kind"], sub_event["actor_id"]) == ("user", OWNER_USER)
    assert env.fakes.license_log.types("l1") == ["revoked"]


def test_stripe_end_of_period_schedules_and_keeps_the_license(env):
    env.fakes.db.set_table_data("subscriptions", [managed_subscription()])
    env.fakes.db.set_table_data("licenses", [_license()])
    resp = env.client.post("/api/billing/cancel", json={"at_period_end": True})
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    assert data["status"] == "active"
    assert data["cancel_at_period_end"] is True
    assert env.fakes.customer_billing.canceled("sub_gw_1") is True
    assert _licenses(env)[0]["status"] == "active"
    (sub_event,) = env.fakes.subscription_log.of(SUB_ID)
    assert (sub_event["event_type"], sub_event["from_state"], sub_event["to_state"]) == (
        "cancel_scheduled", "active", "active")
    assert env.fakes.license_log.events == []


def test_asaas_end_of_period_stops_the_gateway_now_and_keeps_access_until_the_sweep(env):
    env.fakes.db.set_table_data("subscriptions", [managed_subscription(gateway="asaas", gateway_subscription_id="sub_as")])
    env.fakes.db.set_table_data("licenses", [_license()])
    _register_gateway_sub(env, "asaas", "sub_as")
    resp = env.client.post("/api/billing/cancel", json={"at_period_end": True})
    assert resp.status_code == 200, resp.text
    assert resp.json()["data"]["cancel_at_period_end"] is True
    assert ("cancel_subscription", "sub_as") in env.fakes.gateways["asaas"].calls
    assert _licenses(env)[0]["status"] == "active"


def test_another_orgs_subscription_id_is_404_and_untouched(env):
    env.fakes.db.set_table_data("subscriptions", [managed_subscription(org_id=OTHER_ORG_ID)])
    resp = env.client.post("/api/billing/cancel", json={"at_period_end": False, "subscription_id": SUB_ID})
    assert resp.status_code == 404
    assert env.fakes.db.table("subscriptions").updated_payloads == []


def test_two_open_subscriptions_without_an_id_is_409(env):
    env.fakes.db.set_table_data("subscriptions", [
        managed_subscription(),
        managed_subscription(id="88888888-8888-8888-8888-888888888888"),
    ])
    resp = env.client.post("/api/billing/cancel", json={"at_period_end": False})
    assert resp.status_code == 409
    assert env.fakes.db.table("subscriptions").updated_payloads == []


def test_gateway_refusal_is_503_on_the_wire_with_a_code_and_the_row_is_not_cancelled(env):
    env.fakes.db.set_table_data("subscriptions", [managed_subscription()])
    env.fakes.customer_billing.fail_next("stripe down")
    resp = env.client.post("/api/billing/cancel", json={"at_period_end": True})
    assert resp.status_code == 503, resp.text  # handler is 502; the edge rewrites 502 to 503 so the body survives Cloudflare
    assert resp.json()["code"] == "upstream_error"
    assert "stripe down" not in resp.text  # the vendor's text never reaches the browser
    assert env.fakes.db.table("subscriptions").select("*").execute().data[0]["status"] == "active"


def test_a_pre_050_subscription_still_takes_the_legacy_path(env):
    env.fakes.db.set_table_data("subscriptions", [legacy_subscription()])
    resp = env.client.post("/api/billing/cancel", json={"at_period_end": True})
    assert resp.status_code == 200, resp.text
    assert env.legacy_calls == [(ORG_ID, True)]


def test_unknown_body_field_is_422(env):
    """The strict-HTTP rule (w3a): the cancel body refuses a misspelt/extra field."""
    resp = env.client.post("/api/billing/cancel", json={"at_period_end": True, "definitely_not_a_field": "trojan"})
    assert resp.status_code == 422, resp.text
    assert "definitely_not_a_field" in str(resp.json())
