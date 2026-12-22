"""`ClientPortalConfig` -- the knobs of a clinic/school/studio's client door. Everything here is DATA."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass


@dataclass(frozen=True)
class Terms:
    """The consent text in force. Consent is valid only for this exact `version` AND text (its sha256), so an edited
    text asks every client again even when somebody forgets to bump the version."""

    version: str
    title: str
    body_md: str
    #: a lawyer approved this version: the pilot cap (`ClientPortalConfig.max_active_accounts`) stops applying
    lawyer_approved: bool = False

    def __post_init__(self) -> None:
        for name in ("version", "title", "body_md"):
            if not getattr(self, name).strip():
                raise ValueError(f"Terms.{name} is empty")

    @property
    def sha256(self) -> str:
        return hashlib.sha256(f"{self.title}\n{self.body_md}".encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class ClientPortalConfig:
    """
    Attributes:
        invite_ttl_hours: an unused invite dies after this many hours.
        max_active_accounts: how many clients may be active until the consent text is approved by a lawyer.
        session_max_days: absolute age of a client's login; past it she signs in again (a refresh does not extend it).
        slot_min_lead_hours / slot_days: free hours are offered from `now + lead` through the next `slot_days` days.
        slots_max / slots_per_day: how many free hours a client is offered at once (total, per day): enough to choose,
            too few to read the professional's agenda from them.
        requests_per_day: reschedule requests one client may open in 24 hours.
        invite_rate_limit / write_rate_limit: limiter strings of the invite routes and of the reschedule writes.
    """

    invite_ttl_hours: int = 72
    max_active_accounts: int = 3
    session_max_days: int = 7
    slot_min_lead_hours: int = 24
    slot_days: int = 14
    slots_max: int = 6
    slots_per_day: int = 2
    requests_per_day: int = 5
    invite_rate_limit: str = "20/minute"
    write_rate_limit: str = "20/minute"

    def __post_init__(self) -> None:
        for name in ("invite_ttl_hours", "max_active_accounts", "session_max_days", "slot_days", "slots_max", "slots_per_day", "requests_per_day"):
            if getattr(self, name) < 1:
                raise ValueError(f"ClientPortalConfig.{name} must be >= 1")
        if self.slot_min_lead_hours < 0:
            raise ValueError("ClientPortalConfig.slot_min_lead_hours must be >= 0")


__all__ = ["ClientPortalConfig", "Terms"]
