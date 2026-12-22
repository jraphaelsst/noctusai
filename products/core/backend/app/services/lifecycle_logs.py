"""Subscription and license lifecycle history — the seed transition log (migration 132).

The state row is the truth (`subscriptions.status`, `licenses.status`); the
`<aggregate>_events` table, rendered by `noctusai_lib.domain.transition_log`,
explains how it got there: who moved it, from what, to what, when. The state
column and its event are written by ONE row-locked RPC (`<aggregate>_transition`),
so a status change without its event cannot happen on these paths.

These two configs are the source the migration is rendered from; change one
only by re-rendering a new migration (never hand-edit the render).

KB § PATTERNS/backend/transition-log.md · KB § PATTERNS/architect/event-oriented-architecture.md
"""
from __future__ import annotations

from typing import Any, Optional

from noctusai_lib.domain.transition_log import (
    TransitionLog,
    TransitionLogConfig,
    TransitionOutcome,
    make_transition_log,
)

SUBSCRIPTION_LOG = TransitionLogConfig(
    schema="public",
    aggregate="subscription",
    state_table="subscriptions",
    state_column="status",
)

LICENSE_LOG = TransitionLogConfig(
    schema="public",
    aggregate="license",
    state_table="licenses",
    state_column="status",
    # `licenses` has no updated_at column (core 001).
    state_updated_at_column=None,
)

#: One row per sign-up attempt (migration 136). `org_id` is the id RESERVED for the organization the
#: confirmation creates -- the row exists before the organization does.
SIGNUP_REQUEST_LOG = TransitionLogConfig(
    schema="public",
    aggregate="signup_request",
    state_table="signup_requests",
    state_column="status",
)

#: The intent name of a subscription status move — the one place it is decided.
_SUBSCRIPTION_EVENT: dict[str, str] = {
    "trial": "trial_started",
    "past_due": "past_due",
    "grace": "grace_started",
    "canceled": "cancelled",
    "expired": "expired",
}

#: Same-state subscription events (the state column does not move).
CANCEL_SCHEDULED = "cancel_scheduled"

LICENSE_REVOKED = "revoked"


def subscription_event_type(from_state: Optional[str], to_state: str) -> str:
    if to_state == "active":
        return "reactivated" if from_state in ("past_due", "grace") else "activated"
    return _SUBSCRIPTION_EVENT.get(to_state, "transitioned")


def subscription_event_data(row: dict[str, Any]) -> dict[str, Any]:
    """What every subscription event carries (ids + money, no personal data)."""
    return {
        "plan_id": row.get("plan_id"),
        "gateway": row.get("gateway"),
        "billing_cycle": row.get("billing_cycle"),
        "amount_cents": row.get("amount_cents"),
        "currency": row.get("currency"),
    }


def license_event_data(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "product_id": row.get("product_id"),
        "source": row.get("source"),
        "subscription_id": row.get("subscription_id"),
    }


def subscription_log(db: Any) -> TransitionLog:
    """Production subscription history over the service-role (public schema) client."""
    return make_transition_log("supabase", cfg=SUBSCRIPTION_LOG, client=db)


def license_log(db: Any) -> TransitionLog:
    """Production license history over the service-role (public schema) client."""
    return make_transition_log("supabase", cfg=LICENSE_LOG, client=db)


def signup_request_log(db: Any) -> TransitionLog:
    """Production sign-up request history over the service-role (public schema) client."""
    return make_transition_log("supabase", cfg=SIGNUP_REQUEST_LOG, client=db)


class LifecycleWriteRefused(RuntimeError):
    """The transition log refused a write (stale state, not found, invalid input)."""

    def __init__(self, aggregate: str, entity_id: Any, outcome: TransitionOutcome) -> None:
        super().__init__(
            f"{aggregate} {entity_id}: transition refused ({outcome.code}; current_state={outcome.current_state!r})"
        )
        self.code = outcome.code
        self.current_state = outcome.current_state


def require_ok(aggregate: str, entity_id: Any, outcome: TransitionOutcome) -> TransitionOutcome:
    if not outcome.ok:
        raise LifecycleWriteRefused(aggregate, entity_id, outcome)
    return outcome


__all__ = [
    "CANCEL_SCHEDULED",
    "LICENSE_LOG",
    "LICENSE_REVOKED",
    "LifecycleWriteRefused",
    "SIGNUP_REQUEST_LOG",
    "SUBSCRIPTION_LOG",
    "license_event_data",
    "license_log",
    "require_ok",
    "signup_request_log",
    "subscription_event_data",
    "subscription_event_type",
    "subscription_log",
]
