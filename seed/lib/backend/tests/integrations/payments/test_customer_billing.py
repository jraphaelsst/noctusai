"""`CustomerBilling` — one contract suite run against the Fake AND the Real.

The Real runs the genuine Stripe SDK end to end: a custom `stripe.HTTPClient`
routes every request into an `httpx.MockTransport` that plays a small stateful
Stripe account, so what is asserted is the real wire (URL, verb, form fields,
`Authorization`, `Idempotency-Key`), not an SDK double. The same scenarios run
against `FakeCustomerBilling`; behaviour the Fake cannot show (wire details,
error translation) is asserted on the Real only, below the contract.
"""
from __future__ import annotations

import json
import urllib.parse
from typing import Any, Callable

import httpx
import pytest
import stripe

from noctusai_lib.integrations.payments.customer_billing import (
    CardOnFile,
    CustomerBilling,
    FakeCustomerBilling,
    GatewayInvoice,
    StripeCustomerBilling,
    make_customer_billing,
)
from noctusai_lib.integrations.payments.errors import PaymentGatewayError

KEY = "sk_test_contract"


# ── a tiny stateful Stripe account behind httpx.MockTransport ────────────


class _StripeAccount:
    def __init__(self) -> None:
        self.requests: list[dict[str, Any]] = []
        self.customers: dict[str, dict] = {}
        self.invoices: list[dict] = []
        self.upcoming: dict | None = None
        self.default_pm: dict[str, dict] = {}
        self.canceled: dict[str, dict] = {}
        self.fail_next: tuple[int, dict] | None = None
        self._n = 0

    def _id(self, p: str) -> str:
        self._n += 1
        return f"{p}_{self._n:03d}"

    @staticmethod
    def _flat(body: bytes) -> dict[str, str]:
        return {k: v[0] for k, v in urllib.parse.parse_qs(body.decode()).items()}

    def handle(self, request: httpx.Request) -> httpx.Response:
        form = self._flat(request.content)
        path = request.url.path
        self.requests.append(
            {
                "method": request.method,
                "path": path,
                "query": dict(request.url.params),
                "form": form,
                "auth": request.headers.get("Authorization"),
                "idem": request.headers.get("Idempotency-Key"),
            }
        )
        if self.fail_next is not None:
            status, err = self.fail_next
            self.fail_next = None
            return httpx.Response(status, json={"error": err})
        ok = lambda obj: httpx.Response(200, json=obj)  # noqa: E731
        if path == "/v1/customers" and request.method == "POST":
            cid = self._id("cus")
            self.customers[cid] = {
                "id": cid, "object": "customer", "email": form["email"], "name": form["name"],
                "metadata": {k[9:-1]: v for k, v in form.items() if k.startswith("metadata[")},
                "invoice_settings": {"default_payment_method": None},
            }
            return ok(self.customers[cid])
        if path.startswith("/v1/customers/") and request.method == "GET":
            cid = path.rsplit("/", 1)[1]
            cust = dict(self.customers[cid])
            pm = self.default_pm.get(cid)
            cust["invoice_settings"] = {"default_payment_method": pm["id"] if pm else None}
            return ok(cust)
        if path.startswith("/v1/payment_methods/"):
            pm = next(p for p in self.default_pm.values() if p["id"] == path.rsplit("/", 1)[1])
            return ok(pm)
        if path == "/v1/checkout/sessions":
            sid = self._id("cs")
            return ok({"id": sid, "object": "checkout.session", "url": f"https://checkout.stripe.test/{sid}"})
        if path == "/v1/billing_portal/sessions":
            sid = self._id("bps")
            return ok({"id": sid, "object": "billing_portal.session", "url": f"https://portal.stripe.test/{sid}"})
        if path.startswith("/v1/subscriptions/"):
            sub_id = path.rsplit("/", 1)[1]
            if request.method == "DELETE":
                self.canceled[sub_id] = {"now": True}
                return ok({"id": sub_id, "object": "subscription", "status": "canceled"})
            self.canceled[sub_id] = {"now": False, "cancel_at_period_end": form.get("cancel_at_period_end")}
            return ok({"id": sub_id, "object": "subscription", "status": "active", "cancel_at_period_end": True})
        if path == "/v1/invoices":
            lim = int(request.url.params.get("limit", "10"))
            return ok({"object": "list", "data": self.invoices[:lim], "has_more": False, "url": path})
        if path in ("/v1/invoices/create_preview", "/v1/invoices/upcoming"):
            if self.upcoming is None:
                return httpx.Response(
                    400,
                    json={"error": {"type": "invalid_request_error", "code": "invoice_upcoming_none",
                                    "message": "No upcoming invoices for customer"}},
                )
            return ok(self.upcoming)
        return httpx.Response(404, json={"error": {"type": "invalid_request_error", "message": f"no route {path}"}})


class _MockTransportHttpClient(stripe.HTTPClient):
    """The SDK's documented custom-HTTP-client seam, routed into httpx."""

    name = "mock-transport"

    def __init__(self, handler: Callable[[httpx.Request], httpx.Response]) -> None:
        super().__init__()
        self._client = httpx.Client(transport=httpx.MockTransport(handler))

    def request(self, method, url, headers, post_data=None, *, _usage=None):  # type: ignore[override]
        data = post_data if isinstance(post_data, (bytes, str)) or post_data is None else urllib.parse.urlencode(post_data)
        resp = self._client.request(method, url, headers=dict(headers), content=data)
        return resp.content, resp.status_code, resp.headers

    def request_stream(self, *a, **kw):  # pragma: no cover - unused
        raise NotImplementedError

    def close(self) -> None:
        self._client.close()


@pytest.fixture
def account() -> _StripeAccount:
    return _StripeAccount()


@pytest.fixture(params=["fake", "real"])
def billing(request, account, monkeypatch) -> tuple[CustomerBilling, Any]:
    """(adapter, driver). The driver arranges account state identically for both."""
    if request.param == "fake":
        fake = FakeCustomerBilling()
        return fake, ("fake", fake)
    # The SDK's own global is the external seam; monkeypatch restores it.
    monkeypatch.setattr(stripe, "default_http_client", _MockTransportHttpClient(account.handle))
    monkeypatch.setattr(stripe, "max_network_retries", 0)
    return make_customer_billing(stripe_api_key=KEY), ("real", account)


def _invoice(i: int) -> dict:
    return {
        "id": f"in_{i}", "object": "invoice", "number": f"N-{i}", "status": "paid",
        "amount_due": 1000 * i, "amount_paid": 1000 * i, "currency": "brl",
        "period_start": 1_700_000_000, "period_end": 1_702_592_000,
        "hosted_invoice_url": f"https://inv.test/{i}", "invoice_pdf": f"https://inv.test/{i}.pdf",
        "created": 1_700_000_100,
    }


def _seed_invoices(driver, customer_id: str, n: int) -> None:
    kind, d = driver
    if kind == "fake":
        for i in range(1, n + 1):
            d.add_invoice(customer_id, GatewayInvoice(
                id=f"in_{i}", number=f"N-{i}", status="paid", amount_due=1000 * i, amount_paid=1000 * i,
                currency="brl", period_start=1_700_000_000, period_end=1_702_592_000,
                hosted_invoice_url=f"https://inv.test/{i}", invoice_pdf=f"https://inv.test/{i}.pdf",
                created=1_700_000_100,
            ))
    else:
        d.invoices = [_invoice(i) for i in range(1, n + 1)]


# ── contract: identical expectations for Fake and Real ───────────────────


def test_satisfies_protocol(billing) -> None:
    adapter, _ = billing
    assert isinstance(adapter, CustomerBilling)


def test_create_customer_returns_id_email_name(billing) -> None:
    adapter, _ = billing
    c = adapter.create_customer(email="a@b.co", name="Acme", metadata={"org_id": "o1"})
    assert c.id_at_gateway and c.email == "a@b.co" and c.name == "Acme"


def test_checkout_and_portal_return_a_hosted_url(billing) -> None:
    adapter, _ = billing
    cust = adapter.create_customer(email="a@b.co", name="Acme").id_at_gateway
    co = adapter.create_subscription_checkout(
        customer_id=cust, price_id="price_1", success_url="https://s", cancel_url="https://c",
        metadata={"org_id": "o1"},
    )
    portal = adapter.create_portal_session(customer_id=cust, return_url="https://r")
    assert co.url.startswith("https://") and co.id_at_gateway
    assert portal.url.startswith("https://") and portal.id_at_gateway


def test_list_invoices_respects_limit_and_maps_fields(billing) -> None:
    adapter, driver = billing
    cust = adapter.create_customer(email="a@b.co", name="Acme").id_at_gateway
    _seed_invoices(driver, cust, 3)
    got = adapter.list_invoices(cust, limit=2)
    assert len(got) == 2
    first = got[0]
    assert first.number.startswith("N-") and first.status == "paid"
    assert first.currency == "brl" and first.amount_paid == first.amount_due
    assert first.period_start == 1_700_000_000 and first.created == 1_700_000_100
    assert first.hosted_invoice_url.startswith("https://inv.test/")


def test_upcoming_invoice_is_none_when_nothing_upcoming(billing) -> None:
    adapter, _ = billing
    cust = adapter.create_customer(email="a@b.co", name="Acme").id_at_gateway
    assert adapter.get_upcoming_invoice(cust) is None


def test_upcoming_invoice_maps_when_present(billing) -> None:
    adapter, driver = billing
    cust = adapter.create_customer(email="a@b.co", name="Acme").id_at_gateway
    kind, d = driver
    inv = _invoice(5) | {"next_payment_attempt": 1_703_000_000}
    if kind == "fake":
        d.set_upcoming(cust, GatewayInvoice(
            id="in_5", number="N-5", status="paid", amount_due=5000, amount_paid=5000, currency="brl",
            period_start=1_700_000_000, period_end=1_702_592_000, hosted_invoice_url=None,
            invoice_pdf=None, created=1_700_000_100, next_payment_attempt=1_703_000_000,
        ))
    else:
        d.upcoming = inv
    got = adapter.get_upcoming_invoice(cust)
    assert got is not None and got.amount_due == 5000 and got.next_payment_attempt == 1_703_000_000


def test_default_card_none_then_card(billing) -> None:
    adapter, driver = billing
    cust = adapter.create_customer(email="a@b.co", name="Acme").id_at_gateway
    assert adapter.get_default_card(cust) is None
    kind, d = driver
    card = CardOnFile(brand="visa", last4="4242", exp_month=12, exp_year=2030)
    if kind == "fake":
        d.set_card(cust, card)
    else:
        d.default_pm[cust] = {"id": "pm_1", "object": "payment_method", "type": "card",
                              "card": {"brand": "visa", "last4": "4242", "exp_month": 12, "exp_year": 2030}}
    assert adapter.get_default_card(cust) == card


@pytest.mark.parametrize("at_period_end", [True, False])
def test_cancel_subscription_both_modes_return_none(billing, at_period_end) -> None:
    adapter, driver = billing
    assert adapter.cancel_subscription("sub_1", at_period_end=at_period_end) is None
    kind, d = driver
    if kind == "fake":
        assert d.canceled("sub_1") is at_period_end
    else:
        assert d.canceled["sub_1"]["now"] is (not at_period_end)


# ── Real-only: the wire, the key, the errors ─────────────────────────────


@pytest.fixture
def real(account, monkeypatch) -> tuple[StripeCustomerBilling, _StripeAccount]:
    monkeypatch.setattr(stripe, "default_http_client", _MockTransportHttpClient(account.handle))
    monkeypatch.setattr(stripe, "max_network_retries", 0)
    return StripeCustomerBilling(api_key=KEY), account


def test_wire_customer_create_is_a_plain_post_with_metadata_and_no_search(real) -> None:
    adapter, acct = real
    adapter.create_customer(email="a@b.co", name="Acme", metadata={"org_id": "o1", "org_slug": "acme"})
    (req,) = acct.requests
    assert (req["method"], req["path"]) == ("POST", "/v1/customers")
    assert req["form"] == {
        "email": "a@b.co", "name": "Acme", "metadata[org_id]": "o1", "metadata[org_slug]": "acme",
    }
    assert req["auth"] == f"Bearer {KEY}"
    assert req["idem"], "POSTs must carry an Idempotency-Key"


def test_wire_checkout_session_is_subscription_mode_by_price(real) -> None:
    adapter, acct = real
    adapter.create_subscription_checkout(
        customer_id="cus_1", price_id="price_9", success_url="https://s?x={CHECKOUT_SESSION_ID}",
        cancel_url="https://c", metadata={"org_id": "o1", "plan_id": "p1", "billing_cycle": "monthly"},
    )
    (req,) = acct.requests
    assert (req["method"], req["path"]) == ("POST", "/v1/checkout/sessions")
    assert req["form"] == {
        "customer": "cus_1", "mode": "subscription", "payment_method_types[0]": "card",
        "line_items[0][price]": "price_9", "line_items[0][quantity]": "1",
        "success_url": "https://s?x={CHECKOUT_SESSION_ID}", "cancel_url": "https://c",
        "metadata[org_id]": "o1", "metadata[plan_id]": "p1", "metadata[billing_cycle]": "monthly",
    }
    assert req["auth"] == f"Bearer {KEY}" and req["idem"]


def test_wire_portal_session(real) -> None:
    adapter, acct = real
    adapter.create_portal_session(customer_id="cus_1", return_url="https://r")
    (req,) = acct.requests
    assert (req["method"], req["path"]) == ("POST", "/v1/billing_portal/sessions")
    assert req["form"] == {"customer": "cus_1", "return_url": "https://r"}


def test_wire_cancel_at_period_end_is_a_modify_not_a_delete(real) -> None:
    adapter, acct = real
    adapter.cancel_subscription("sub_1", at_period_end=True)
    (req,) = acct.requests
    assert (req["method"], req["path"]) == ("POST", "/v1/subscriptions/sub_1")
    assert req["form"] == {"cancel_at_period_end": "true"}


def test_wire_cancel_now_is_a_delete(real) -> None:
    adapter, acct = real
    adapter.cancel_subscription("sub_1", at_period_end=False)
    (req,) = acct.requests
    assert (req["method"], req["path"]) == ("DELETE", "/v1/subscriptions/sub_1")


def test_wire_invoice_list_and_upcoming_are_gets_with_the_customer(real) -> None:
    adapter, acct = real
    acct.invoices = [_invoice(1)]
    adapter.list_invoices("cus_1", limit=24)
    adapter.get_upcoming_invoice("cus_1")
    listing, preview = acct.requests
    assert listing["method"] == "GET" and listing["path"] == "/v1/invoices"
    assert listing["query"] == {"customer": "cus_1", "limit": "24"}
    assert preview["path"] in ("/v1/invoices/create_preview", "/v1/invoices/upcoming")


def test_per_call_key_never_leaks_into_the_global(real) -> None:
    adapter, _ = real
    before = stripe.api_key
    adapter.create_portal_session(customer_id="cus_1", return_url="https://r")
    assert stripe.api_key == before


def test_each_adapter_uses_its_own_key_on_the_wire(account, monkeypatch) -> None:
    monkeypatch.setattr(stripe, "default_http_client", _MockTransportHttpClient(account.handle))
    monkeypatch.setattr(stripe, "max_network_retries", 0)
    StripeCustomerBilling(api_key="sk_test_A").create_portal_session(customer_id="c", return_url="https://r")
    StripeCustomerBilling(api_key="sk_live_B").create_portal_session(customer_id="c", return_url="https://r")
    assert [r["auth"] for r in account.requests] == ["Bearer sk_test_A", "Bearer sk_live_B"]


@pytest.mark.parametrize(
    "status,err,retryable",
    [
        (402, {"type": "card_error", "code": "card_declined", "message": "declined"}, False),
        (400, {"type": "invalid_request_error", "message": "bad"}, False),
        (429, {"type": "rate_limit_error", "message": "slow down"}, True),
        (500, {"type": "api_error", "message": "oops"}, True),
    ],
)
def test_vendor_errors_become_payment_gateway_error(real, status, err, retryable) -> None:
    adapter, acct = real
    acct.fail_next = (status, err)
    with pytest.raises(PaymentGatewayError) as exc:
        adapter.create_portal_session(customer_id="cus_1", return_url="https://r")
    assert exc.value.gateway == "stripe" and exc.value.status == status
    assert exc.value.retryable is retryable


def test_fake_fail_next_raises_the_same_error_type() -> None:
    fake = FakeCustomerBilling()
    fake.fail_next("down", status=503)
    with pytest.raises(PaymentGatewayError) as exc:
        fake.list_invoices("cus_1")
    assert exc.value.retryable is True
    assert fake.list_invoices("cus_1") == []  # one-shot


def test_factory_is_fake_or_refuse() -> None:
    assert isinstance(make_customer_billing(use_fake=True), FakeCustomerBilling)
    with pytest.raises(ValueError):
        make_customer_billing()
    with pytest.raises(ValueError):
        make_customer_billing(provider="asaas", stripe_api_key="k")
    with pytest.raises(ValueError):
        StripeCustomerBilling(api_key="")
