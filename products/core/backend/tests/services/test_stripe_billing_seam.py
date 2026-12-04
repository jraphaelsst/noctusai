"""Core billing's Stripe calls, through the seed `CustomerBilling` seam.

Core imports no Stripe SDK: `stripe_service` / `billing_service` /
`billing_subscriptions` reach Stripe only via `CustomerBilling`. These tests
drive the Fake (the SDK wire itself is covered by the seed contract suite,
`seed/lib/backend/tests/integrations/payments/test_customer_billing.py`) and
pin every status code / message / payload shape the routers rely on.
"""
from __future__ import annotations

import ast
import pathlib

import pytest
from fastapi import HTTPException

from noctusai_lib.integrations.payments import PaymentGatewayError
from noctusai_lib.integrations.payments.customer_billing import (
    CardOnFile,
    FakeCustomerBilling,
    GatewayInvoice,
)
from noctusai_lib.testing import MockSupabaseClient

from app.config import settings
from app.services import billing_service, stripe_service
from app.services import billing_subscriptions as subs
from app.services.billing_config import GatewayNotConfigured
from tests.billing_fakes import make_ctx, managed_subscription

SERVICES = pathlib.Path(__file__).resolve().parents[2] / "app" / "services"


@pytest.fixture
def fake() -> FakeCustomerBilling:
    fake = FakeCustomerBilling()
    previous = stripe_service.set_billing_factory(lambda: fake)
    yield fake
    stripe_service.set_billing_factory(previous)


@pytest.fixture
def production_resolution():
    """No injected factory: the production path, in a test env with no key."""
    assert not settings.stripe_secret_key, "test env must not carry a Stripe key"
    previous = stripe_service.set_billing_factory(None)
    yield
    stripe_service.set_billing_factory(previous)


# -- the structural guarantee -------------------------------------------------


@pytest.mark.parametrize("name", ["stripe_service", "billing_service", "billing_subscriptions", "email_service"])
def test_core_billing_modules_import_no_vendor_sdk(name):
    tree = ast.parse((SERVICES / f"{name}.py").read_text())
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    assert not imported & {"stripe", "resend"}, f"{name}.py imports a vendor SDK directly"


# -- stripe_service: key gate + error mapping ---------------------------------

_CALLS = {
    "create_customer": (
        lambda: stripe_service.create_customer(email="a@b.co", name="A"),
        "Erro ao criar cliente no Stripe.",
    ),
    "create_checkout_session": (
        lambda: stripe_service.create_checkout_session(
            customer_id="c", price_id="p", success_url="s", cancel_url="c"),
        "Erro ao criar sessão de checkout.",
    ),
    "create_portal_session": (
        lambda: stripe_service.create_portal_session(customer_id="c", return_url="r"),
        "Erro ao criar portal de gerenciamento.",
    ),
    "cancel_subscription": (
        lambda: stripe_service.cancel_subscription("sub_1"),
        "Erro ao cancelar assinatura no Stripe.",
    ),
    "get_invoices": (lambda: stripe_service.get_invoices("c"), "Erro ao buscar faturas."),
}


@pytest.mark.parametrize("op", sorted(_CALLS))
def test_missing_key_is_503(production_resolution, op):
    assert stripe_service.is_configured() is False
    with pytest.raises(HTTPException) as exc:
        _CALLS[op][0]()
    assert exc.value.status_code == 503
    assert "STRIPE_SECRET_KEY" in exc.value.detail


@pytest.mark.parametrize("op", sorted(_CALLS))
def test_vendor_failure_is_502_with_the_same_message_as_before(fake, op):
    call, detail = _CALLS[op]
    fake.fail_next("stripe down", status=500)
    with pytest.raises(HTTPException) as exc:
        call()
    assert exc.value.status_code == 502
    assert exc.value.detail == detail


def test_operations_forward_arguments_unchanged(fake):
    c = stripe_service.create_customer(email="a@b.co", name="Acme", metadata={"org_id": "o1"})
    stripe_service.create_checkout_session(
        customer_id=c.id_at_gateway, price_id="price_1", success_url="https://s", cancel_url="https://c",
        metadata={"org_id": "o1"},
    )
    stripe_service.create_portal_session(customer_id=c.id_at_gateway, return_url="https://r")
    stripe_service.cancel_subscription("sub_1", at_period_end=False)
    stripe_service.get_invoices(c.id_at_gateway, limit=7)
    ops = dict(fake.calls)
    assert ops["create_customer"] == {"email": "a@b.co", "name": "Acme", "metadata": {"org_id": "o1"}}
    assert ops["create_subscription_checkout"]["price_id"] == "price_1"
    assert ops["create_portal_session"]["return_url"] == "https://r"
    assert ops["cancel_subscription"] == {"subscription_id": "sub_1", "at_period_end": False}
    assert ops["list_invoices"]["limit"] == 7


# -- billing_service flows ----------------------------------------------------


@pytest.fixture
def db(monkeypatch):
    db = MockSupabaseClient()
    monkeypatch.setattr(billing_service, "get_admin_client", lambda: db)  # self-patch-ok: the module's own DB seam, same as conftest
    return db


def test_ensure_customer_creates_with_org_metadata(fake, db):
    db.set_table_data("organizations", {"id": "org-1", "nome": "Acme", "slug": "acme"})
    db.set_table_data(
        "subscriptions",
        [{"id": "sub-row", "org_id": "org-1", "status": "active", "stripe_customer_id": None}],
    )
    cid = billing_service.ensure_customer("org-1")
    assert cid.startswith("cus_")
    assert dict(fake.calls)["create_customer"] == {
        "email": "billing+acme@noctus.ai", "name": "Acme",
        "metadata": {"org_id": "org-1", "org_slug": "acme"},
    }


def test_ensure_customer_reuses_an_existing_id_without_calling_stripe(fake, db):
    db.set_table_data("organizations", {"id": "org-1", "nome": "Acme", "slug": "acme"})
    db.set_table_data(
        "subscriptions",
        [{"id": "s", "org_id": "org-1", "status": "active", "stripe_customer_id": "cus_existing"}],
    )
    assert billing_service.ensure_customer("org-1") == "cus_existing"
    assert fake.calls == []


def test_start_subscription_returns_the_checkout_url_with_default_urls(fake, db):
    db.set_table_data(
        "plans",
        {"id": "plan-1", "nome": "Pro", "stripe_price_id_monthly": "price_m", "stripe_price_id_yearly": "price_y"},
    )
    db.set_table_data("organizations", {"id": "org-1", "nome": "Acme", "slug": "acme"})
    db.set_table_data(
        "subscriptions",
        [{"id": "s", "org_id": "org-1", "status": "active", "stripe_customer_id": "cus_1"}],
    )
    url = billing_service.start_subscription(org_id="org-1", plan_id="plan-1", billing_cycle="yearly")
    assert url.startswith("https://checkout.fake.test/")
    co = dict(fake.calls)["create_subscription_checkout"]
    base = settings.app_base_url.rstrip("/")
    assert co["price_id"] == "price_y" and co["customer_id"] == "cus_1"
    assert co["success_url"] == base + "/billing/success?session_id={CHECKOUT_SESSION_ID}"
    assert co["cancel_url"] == base + "/billing/cancel"
    assert co["metadata"] == {"org_id": "org-1", "plan_id": "plan-1", "billing_cycle": "yearly"}


@pytest.mark.parametrize("at_period_end", [True, False])
def test_cancel_subscription_passes_the_mode(fake, db, at_period_end):
    db.set_table_data(
        "subscriptions",
        [{"id": "row-1", "org_id": "org-1", "status": "active", "stripe_subscription_id": "sub_9"}],
    )
    billing_service.cancel_subscription("org-1", at_period_end=at_period_end)
    assert fake.canceled("sub_9") is at_period_end


def _status_row():
    return {
        "id": "row-1", "org_id": "org-1", "status": "active", "stripe_customer_id": "cus_1",
        "stripe_subscription_id": "sub_1", "plans": {"nome": "Pro"},
    }


def test_billing_status_enriches_from_stripe(fake, db):
    db.set_table_data("subscriptions", [_status_row()])
    fake.set_upcoming("cus_1", GatewayInvoice(
        id="in_1", number=None, status="draft", amount_due=9900, amount_paid=0, currency="brl",
        period_start=1_700_000_000, period_end=1_702_592_000, hosted_invoice_url=None, invoice_pdf=None,
        created=None, next_payment_attempt=1_703_000_000,
    ))
    fake.set_card("cus_1", CardOnFile(brand="visa", last4="4242", exp_month=12, exp_year=2030))
    status = billing_service.get_billing_status("org-1")
    fmt = billing_service.format_stripe_timestamp
    assert status["next_invoice"] == {
        "amount_due": 9900, "currency": "brl",
        "period_start": fmt(1_700_000_000), "period_end": fmt(1_702_592_000),
        "next_payment_attempt": fmt(1_703_000_000),
    }
    assert status["payment_method"] == {"brand": "visa", "last4": "4242", "exp_month": 12, "exp_year": 2030}


def test_billing_status_with_nothing_upcoming_and_no_card_is_still_ok(fake, db):
    db.set_table_data("subscriptions", [_status_row()])
    status = billing_service.get_billing_status("org-1")
    assert status["next_invoice"] is None and status["payment_method"] is None


def test_billing_status_survives_a_stripe_outage(fake, db):
    db.set_table_data("subscriptions", [_status_row()])
    fake.fail_next("down", status=503)
    status = billing_service.get_billing_status("org-1")
    assert status["has_subscription"] is True and status["next_invoice"] is None


def test_billing_status_skips_stripe_when_unconfigured(production_resolution, db):
    db.set_table_data("subscriptions", [_status_row()])
    assert billing_service.get_billing_status("org-1")["next_invoice"] is None


# -- billing_subscriptions.schedule_stripe_cancel -----------------------------


def test_schedule_stripe_cancel_is_cancel_at_period_end():
    ctx, fakes = make_ctx()
    subs.schedule_stripe_cancel(ctx, "test", "sub_gw_1")
    assert fakes.customer_billing.canceled("sub_gw_1") is True


def test_schedule_stripe_cancel_surfaces_a_vendor_failure_as_payment_gateway_error():
    ctx, fakes = make_ctx()
    fakes.customer_billing.fail_next("rate limited", status=429)
    with pytest.raises(PaymentGatewayError) as exc:
        subs.schedule_stripe_cancel(ctx, "test", "sub_gw_1")
    assert exc.value.gateway == "stripe" and exc.value.status == 429


def test_default_context_refuses_when_no_key_is_configured_for_the_mode():
    ctx, _ = make_ctx(secrets={})
    ctx.customer_billing_factory = None
    with pytest.raises(GatewayNotConfigured) as exc:
        subs.schedule_stripe_cancel(ctx, "live", "sub_gw_1")
    assert "modo 'live'" in str(exc.value)


def test_cancel_at_period_end_on_a_stripe_row_schedules_through_the_seam():
    ctx, fakes = make_ctx()
    row = managed_subscription()
    fakes.db.set_table_data("subscriptions", [row])
    out = subs.cancel(ctx, row, at_period_end=True)
    assert fakes.customer_billing.canceled("sub_gw_1") is True
    assert out["cancel_at_period_end"] is True


def test_cancel_now_on_a_stripe_row_uses_the_payment_gateway_not_the_account_seam():
    ctx, fakes = make_ctx()
    row = managed_subscription()
    fakes.db.set_table_data("subscriptions", [row])
    gw = fakes.gateways["stripe"]
    from noctusai_lib.integrations.payments.types import GatewaySubscription
    gw.subscriptions["sub_gw_1"] = GatewaySubscription(
        id_at_gateway="sub_gw_1", customer_id_at_gateway="cus_gw_1", external_reference="x",
        status="active", current_period_end=None, latest_charge_id_at_gateway=None, raw={},
    )
    subs.cancel(ctx, row, at_period_end=False)
    assert ("cancel_subscription", "sub_gw_1") in gw.calls
    assert fakes.customer_billing.calls == []
