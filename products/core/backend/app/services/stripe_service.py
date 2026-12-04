"""
NoctusAI Core — Stripe wrapper over the seed `CustomerBilling` seam.

Thin abstraction: every function here maps to a single Stripe operation so
the billing service (and tests) never import the vendor SDK. The SDK lives
behind `noctusai_lib.integrations.payments.customer_billing`; this module
only resolves the configured key, builds the seam, and translates its
`PaymentGatewayError` into the HTTP errors the routers already return.

Webhook signature verification is NOT here: it is the seed's
`parse_webhook_event` (see `app/services/billing_webhooks.py`).
"""
import logging
from typing import Callable, List, Optional

from fastapi import HTTPException
from noctusai_lib.integrations.payments.customer_billing import (
    CardOnFile,
    CustomerBilling,
    GatewayInvoice,
    HostedSession,
    make_customer_billing,
)
from noctusai_lib.integrations.payments.errors import PaymentGatewayError
from noctusai_lib.integrations.payments.types import GatewayCustomer

from app.config import settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Seam resolution — the key is read lazily so tests can override settings.
# `set_billing_factory` is the DI seam tests use to hand in the Fake.
# ---------------------------------------------------------------------------

_billing_factory: Optional[Callable[[], CustomerBilling]] = None


def _default_billing() -> CustomerBilling:
    """Production: the Real Stripe adapter for the configured key (503 if none)."""
    if not settings.stripe_secret_key:
        raise HTTPException(
            status_code=503,
            detail="Serviço de pagamento indisponível. Configure STRIPE_SECRET_KEY.",
        )
    return make_customer_billing(stripe_api_key=settings.stripe_secret_key)


def set_billing_factory(
    factory: Optional[Callable[[], CustomerBilling]],
) -> Optional[Callable[[], CustomerBilling]]:
    """Install a `() -> CustomerBilling` factory (None = production default).
    Returns the previous one so a test fixture can restore it."""
    global _billing_factory
    previous, _billing_factory = _billing_factory, factory
    return previous


def is_configured() -> bool:
    """True when a Stripe key resolves (or a factory was injected)."""
    return _billing_factory is not None or bool(settings.stripe_secret_key)


def _billing() -> CustomerBilling:
    return (_billing_factory or _default_billing)()


# ---------------------------------------------------------------------------
# Customers
# ---------------------------------------------------------------------------

def create_customer(
    *,
    email: str,
    name: str,
    metadata: Optional[dict] = None,
) -> GatewayCustomer:
    """Create a Stripe Customer; `.id_at_gateway` is the Stripe id."""
    billing = _billing()
    try:
        customer = billing.create_customer(email=email, name=name, metadata=metadata)
        logger.info("Stripe customer created: %s", customer.id_at_gateway)
        return customer
    except PaymentGatewayError as exc:
        logger.error("Stripe create_customer error: %s", exc)
        raise HTTPException(
            status_code=502,
            detail="Erro ao criar cliente no Stripe.",
        ) from exc


# ---------------------------------------------------------------------------
# Checkout Sessions
# ---------------------------------------------------------------------------

def create_checkout_session(
    *,
    customer_id: str,
    price_id: str,
    success_url: str,
    cancel_url: str,
    metadata: Optional[dict] = None,
) -> HostedSession:
    """Create a Stripe Checkout Session in subscription mode."""
    billing = _billing()
    try:
        session = billing.create_subscription_checkout(
            customer_id=customer_id,
            price_id=price_id,
            success_url=success_url,
            cancel_url=cancel_url,
            metadata=metadata,
        )
        logger.info("Checkout session created: %s for customer %s", session.id_at_gateway, customer_id)
        return session
    except PaymentGatewayError as exc:
        logger.error("Stripe create_checkout_session error: %s", exc)
        raise HTTPException(
            status_code=502,
            detail="Erro ao criar sessão de checkout.",
        ) from exc


# ---------------------------------------------------------------------------
# Customer Portal Sessions
# ---------------------------------------------------------------------------

def create_portal_session(
    *,
    customer_id: str,
    return_url: str,
) -> HostedSession:
    """Create a Stripe Customer Portal session so the customer can manage billing."""
    billing = _billing()
    try:
        session = billing.create_portal_session(customer_id=customer_id, return_url=return_url)
        logger.info("Portal session created for customer %s", customer_id)
        return session
    except PaymentGatewayError as exc:
        logger.error("Stripe create_portal_session error: %s", exc)
        raise HTTPException(
            status_code=502,
            detail="Erro ao criar portal de gerenciamento.",
        ) from exc


# ---------------------------------------------------------------------------
# Subscription cancellation
# ---------------------------------------------------------------------------

def cancel_subscription(
    stripe_subscription_id: str,
    *,
    at_period_end: bool = True,
) -> None:
    """Cancel a Stripe Subscription (at period end by default)."""
    billing = _billing()
    try:
        billing.cancel_subscription(stripe_subscription_id, at_period_end=at_period_end)
        logger.info(
            "Stripe subscription %s canceled (at_period_end=%s)",
            stripe_subscription_id, at_period_end,
        )
    except PaymentGatewayError as exc:
        logger.error("Stripe cancel_subscription error: %s", exc)
        raise HTTPException(
            status_code=502,
            detail="Erro ao cancelar assinatura no Stripe.",
        ) from exc


# ---------------------------------------------------------------------------
# Invoices, upcoming invoice, card on file
# ---------------------------------------------------------------------------

def get_invoices(
    customer_id: str,
    *,
    limit: int = 24,
) -> List[GatewayInvoice]:
    """Return recent invoices for a Stripe customer."""
    billing = _billing()
    try:
        return billing.list_invoices(customer_id, limit=limit)
    except PaymentGatewayError as exc:
        logger.error("Stripe get_invoices error: %s", exc)
        raise HTTPException(
            status_code=502,
            detail="Erro ao buscar faturas.",
        ) from exc


def get_upcoming_invoice(customer_id: str) -> Optional[GatewayInvoice]:
    """The customer's next invoice, or None when there is nothing upcoming."""
    billing = _billing()
    try:
        return billing.get_upcoming_invoice(customer_id)
    except PaymentGatewayError as exc:
        logger.error("Stripe get_upcoming_invoice error: %s", exc)
        raise HTTPException(status_code=502, detail="Erro ao buscar próxima fatura.") from exc


def get_default_card(customer_id: str) -> Optional[CardOnFile]:
    """The customer's default card, or None."""
    billing = _billing()
    try:
        return billing.get_default_card(customer_id)
    except PaymentGatewayError as exc:
        logger.error("Stripe get_default_card error: %s", exc)
        raise HTTPException(status_code=502, detail="Erro ao buscar método de pagamento.") from exc
