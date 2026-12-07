"""`CustomerBilling` — the Stripe account-side calls a billing page needs.

`PaymentGateway` is deliberately recurring-billing-only and vendor-neutral
(customer / subscription / fees). A product's billing PAGE needs a second set
of Stripe-account operations that no other gateway has an analogue for: open
the hosted Customer Portal, list a customer's invoices, preview the next
invoice, read the card on file, schedule a cancel at period end, and the
legacy plain-customer + Checkout-Session-by-price flow.

This module is that seam (Protocol + Fake + Real + factory), added so
`products/core`'s billing stops importing the `stripe` SDK directly. It keeps
the legacy wire shape on purpose (a plain `Customer.create` with the caller's
metadata, no `Customer.search`; Checkout Session without extra fields) so the
swap is behaviour-identical on the live money path. The key is passed per
call (`api_key=`), never written to the module-global `stripe.api_key`, so two
keys (test/live) can coexist in one process.

Stripe-only by nature: the factory refuses any other provider.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Optional, Protocol, Union, runtime_checkable

from ._stripe_fields import stripe_field
from .errors import PaymentGatewayError
from .real_stripe import StripePaymentGateway
from .types import GatewayCustomer

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class HostedSession:
    """A Stripe-hosted page (Checkout Session or Portal Session)."""

    id_at_gateway: str
    url: str


@dataclass(frozen=True)
class GatewayInvoice:
    """One invoice, as the billing page renders it. Timestamps stay Unix
    epochs (what Stripe reports); the consumer formats them."""

    id: str
    number: Optional[str]
    status: Optional[str]
    amount_due: int
    amount_paid: int
    currency: str
    period_start: Optional[int]
    period_end: Optional[int]
    hosted_invoice_url: Optional[str]
    invoice_pdf: Optional[str]
    created: Optional[int]
    next_payment_attempt: Optional[int] = None


@dataclass(frozen=True)
class CardOnFile:
    brand: str
    last4: str
    exp_month: int
    exp_year: int


@runtime_checkable
class CustomerBilling(Protocol):
    """Account-side Stripe operations behind a billing page."""

    def create_customer(
        self, *, email: str, name: str, metadata: Optional[dict] = None
    ) -> GatewayCustomer: ...

    def create_subscription_checkout(
        self,
        *,
        customer_id: str,
        price_id: str,
        success_url: str,
        cancel_url: str,
        metadata: Optional[dict] = None,
    ) -> HostedSession: ...

    def create_portal_session(self, *, customer_id: str, return_url: str) -> HostedSession: ...

    def cancel_subscription(self, subscription_id: str, *, at_period_end: bool = True) -> None:
        """At period end by default; `at_period_end=False` cancels now."""
        ...

    def list_invoices(self, customer_id: str, *, limit: int = 24) -> list[GatewayInvoice]: ...

    def get_upcoming_invoice(self, customer_id: str) -> Optional[GatewayInvoice]:
        """None when the customer has nothing upcoming (no active sub)."""
        ...

    def get_default_card(self, customer_id: str) -> Optional[CardOnFile]:
        """The customer's default payment method when it is a card, else None."""
        ...


# ── Fake ─────────────────────────────────────────────────────────────────


class FakeCustomerBilling:
    """In-memory `CustomerBilling`. Records every call in `calls`; script
    state with `add_invoice` / `set_upcoming` / `set_card`; `fail_next(msg)`
    makes the next call raise `PaymentGatewayError` (as the Real does)."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self._invoices: dict[str, list[GatewayInvoice]] = {}
        self._upcoming: dict[str, GatewayInvoice] = {}
        self._cards: dict[str, CardOnFile] = {}
        self._canceled: dict[str, bool] = {}
        self._seq = 0
        self._fail: Optional[PaymentGatewayError] = None

    def fail_next(self, message: str = "boom", *, status: int = 500) -> None:
        self._fail = PaymentGatewayError("stripe", message, status=status, retryable=status >= 500)

    def _enter(self, op: str, **kw: Any) -> None:
        self.calls.append((op, kw))
        if self._fail is not None:
            err, self._fail = self._fail, None
            raise err

    def _id(self, prefix: str) -> str:
        self._seq += 1
        return f"{prefix}_{self._seq:03d}"

    def add_invoice(self, customer_id: str, invoice: GatewayInvoice) -> None:
        self._invoices.setdefault(customer_id, []).insert(0, invoice)

    def set_upcoming(self, customer_id: str, invoice: GatewayInvoice) -> None:
        self._upcoming[customer_id] = invoice

    def set_card(self, customer_id: str, card: CardOnFile) -> None:
        self._cards[customer_id] = card

    def canceled(self, subscription_id: str) -> Optional[bool]:
        """None if never canceled, else the `at_period_end` it was canceled with."""
        return self._canceled.get(subscription_id)

    def create_customer(self, *, email: str, name: str, metadata: Optional[dict] = None) -> GatewayCustomer:
        self._enter("create_customer", email=email, name=name, metadata=dict(metadata or {}))
        return GatewayCustomer(id_at_gateway=self._id("cus"), external_reference="", email=email, name=name)

    def create_subscription_checkout(
        self, *, customer_id: str, price_id: str, success_url: str, cancel_url: str,
        metadata: Optional[dict] = None,
    ) -> HostedSession:
        self._enter(
            "create_subscription_checkout", customer_id=customer_id, price_id=price_id,
            success_url=success_url, cancel_url=cancel_url, metadata=dict(metadata or {}),
        )
        sid = self._id("cs")
        return HostedSession(sid, f"https://checkout.fake.test/{sid}")

    def create_portal_session(self, *, customer_id: str, return_url: str) -> HostedSession:
        self._enter("create_portal_session", customer_id=customer_id, return_url=return_url)
        sid = self._id("bps")
        return HostedSession(sid, f"https://portal.fake.test/{sid}")

    def cancel_subscription(self, subscription_id: str, *, at_period_end: bool = True) -> None:
        self._enter("cancel_subscription", subscription_id=subscription_id, at_period_end=at_period_end)
        self._canceled[subscription_id] = at_period_end

    def list_invoices(self, customer_id: str, *, limit: int = 24) -> list[GatewayInvoice]:
        self._enter("list_invoices", customer_id=customer_id, limit=limit)
        return list(self._invoices.get(customer_id, []))[:limit]

    def get_upcoming_invoice(self, customer_id: str) -> Optional[GatewayInvoice]:
        self._enter("get_upcoming_invoice", customer_id=customer_id)
        return self._upcoming.get(customer_id)

    def get_default_card(self, customer_id: str) -> Optional[CardOnFile]:
        self._enter("get_default_card", customer_id=customer_id)
        return self._cards.get(customer_id)


# ── Real (Stripe SDK) ────────────────────────────────────────────────────


def _invoice_from(obj: Any) -> GatewayInvoice:
    def f(key: str) -> Any:
        return stripe_field(obj, key)

    return GatewayInvoice(
        id=f("id"),
        number=f("number"),
        status=f("status"),
        amount_due=int(f("amount_due") or 0),
        amount_paid=int(f("amount_paid") or 0),
        currency=f("currency"),
        period_start=f("period_start"),
        period_end=f("period_end"),
        hosted_invoice_url=f("hosted_invoice_url"),
        invoice_pdf=f("invoice_pdf"),
        created=f("created"),
        next_payment_attempt=f("next_payment_attempt"),
    )


class StripeCustomerBilling:
    """`CustomerBilling` over the Stripe SDK (lazy import, per-call key).

    Every `stripe.StripeError` is translated to `PaymentGatewayError` (via the
    composed `StripePaymentGateway._call`), so a consumer catches one type.
    """

    def __init__(self, *, api_key: str) -> None:
        if not api_key:
            raise ValueError("StripeCustomerBilling requires a non-empty api_key")
        self._api_key = api_key
        self._gateway = StripePaymentGateway(api_key=api_key)

    def _sdk(self) -> Any:
        import stripe  # local import — module stays importable without the SDK

        return stripe

    def create_customer(self, *, email: str, name: str, metadata: Optional[dict] = None) -> GatewayCustomer:
        stripe = self._sdk()
        created = self._gateway._call(
            lambda: stripe.Customer.create(
                email=email, name=name, metadata=metadata or {}, api_key=self._api_key
            )
        )
        return GatewayCustomer(
            id_at_gateway=created["id"], external_reference="", email=email, name=name
        )

    def create_subscription_checkout(
        self, *, customer_id: str, price_id: str, success_url: str, cancel_url: str,
        metadata: Optional[dict] = None,
    ) -> HostedSession:
        stripe = self._sdk()
        session = self._gateway._call(
            lambda: stripe.checkout.Session.create(
                customer=customer_id,
                mode="subscription",
                payment_method_types=["card"],
                line_items=[{"price": price_id, "quantity": 1}],
                success_url=success_url,
                cancel_url=cancel_url,
                metadata=metadata or {},
                api_key=self._api_key,
            )
        )
        return HostedSession(id_at_gateway=session["id"], url=session["url"])

    def create_portal_session(self, *, customer_id: str, return_url: str) -> HostedSession:
        stripe = self._sdk()
        session = self._gateway._call(
            lambda: stripe.billing_portal.Session.create(
                customer=customer_id, return_url=return_url, api_key=self._api_key
            )
        )
        return HostedSession(id_at_gateway=session["id"], url=session["url"])

    def cancel_subscription(self, subscription_id: str, *, at_period_end: bool = True) -> None:
        stripe = self._sdk()
        if at_period_end:
            self._gateway._call(
                lambda: stripe.Subscription.modify(
                    subscription_id, cancel_at_period_end=True, api_key=self._api_key
                )
            )
        else:
            self._gateway._call(
                lambda: stripe.Subscription.cancel(subscription_id, api_key=self._api_key)
            )

    def list_invoices(self, customer_id: str, *, limit: int = 24) -> list[GatewayInvoice]:
        stripe = self._sdk()
        page = self._gateway._call(
            lambda: stripe.Invoice.list(customer=customer_id, limit=limit, api_key=self._api_key)
        )
        return [_invoice_from(inv) for inv in page.data]

    def get_upcoming_invoice(self, customer_id: str) -> Optional[GatewayInvoice]:
        stripe = self._sdk()
        # `Invoice.upcoming` was removed from the SDK with API 2025-03 in
        # favour of `create_preview`; older SDKs only have `upcoming`.
        preview = getattr(stripe.Invoice, "create_preview", None) or stripe.Invoice.upcoming

        def call() -> Any:
            try:
                return preview(customer=customer_id, api_key=self._api_key)
            except stripe.InvalidRequestError as exc:
                # No upcoming invoice (free plan, no active sub) — a state, not a failure.
                logger.debug("no upcoming Stripe invoice for customer=%s (%s)", customer_id, exc)
                return None

        upcoming = self._gateway._call(call)
        return None if upcoming is None else _invoice_from(upcoming)

    def get_default_card(self, customer_id: str) -> Optional[CardOnFile]:
        stripe = self._sdk()
        customer = self._gateway._call(
            lambda: stripe.Customer.retrieve(customer_id, api_key=self._api_key)
        )
        pm_id = stripe_field(stripe_field(customer, "invoice_settings"), "default_payment_method")
        if not pm_id:
            return None
        pm = self._gateway._call(
            lambda: stripe.PaymentMethod.retrieve(pm_id, api_key=self._api_key)
        )
        card = stripe_field(pm, "card")
        if not card:
            return None
        return CardOnFile(
            brand=stripe_field(card, "brand"),
            last4=stripe_field(card, "last4"),
            exp_month=stripe_field(card, "exp_month"),
            exp_year=stripe_field(card, "exp_year"),
        )


def make_customer_billing(
    *, provider: str = "stripe", use_fake: bool = False, stripe_api_key: Optional[str] = None
) -> Union[FakeCustomerBilling, StripeCustomerBilling]:
    """Fake-or-refuse: a missing key raises `ValueError`, never a silent Fake."""
    if use_fake:
        return FakeCustomerBilling()
    if provider != "stripe":
        raise ValueError(f"make_customer_billing: only 'stripe' is supported, got {provider!r}")
    if not stripe_api_key:
        raise ValueError("make_customer_billing: stripe_api_key is required")
    return StripeCustomerBilling(api_key=stripe_api_key)


__all__ = [
    "CardOnFile",
    "CustomerBilling",
    "FakeCustomerBilling",
    "GatewayInvoice",
    "HostedSession",
    "StripeCustomerBilling",
    "make_customer_billing",
]
