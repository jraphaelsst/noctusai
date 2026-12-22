"""Bodies of the client portal. Requests are `StrictHttpModel` (an unknown key is a 422 -- `client_id` / `org_id`
included); what a client receives is a model built field by field, never a row or another organ's dict."""
from __future__ import annotations

import datetime as dt
from datetime import date, datetime, time
from typing import Literal, Optional
from uuid import UUID

from pydantic import Field, model_validator

from noctusai_lib.api.schemas import StrictHttpModel


class TokenBody(StrictHttpModel):
    token: str = Field(min_length=1, max_length=100)


class ConsentBody(StrictHttpModel):
    version: str = Field(min_length=1, max_length=40)


class EmptyBody(StrictHttpModel):
    """`{}` -- an action with no input; any key is refused."""


class ProfilePatch(StrictHttpModel):
    """What she may change herself. The e-mail is her login, so it is not a field here."""

    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    phone: Optional[str] = Field(default=None, max_length=40)
    birth_date: Optional[date] = None


class MePending(StrictHttpModel):
    """All a login may see before the staff confirm it: nothing of the client's record."""

    status: str


class Me(StrictHttpModel):
    status: str
    name: str
    email: Optional[str]
    phone: Optional[str]
    birth_date: Optional[str]
    photo_url: Optional[str]
    consent_pending: bool
    #: she asked for her account to be closed and the staff have not done it yet
    closure_requested_at: Optional[str]
    clinic_name: str


class Wish(StrictHttpModel):
    """When she wants the session: one of the hours offered to her, or in her own words. Exactly one."""

    starts_at: Optional[datetime] = None
    preference_text: Optional[str] = Field(default=None, min_length=1, max_length=500)

    @model_validator(mode="after")
    def _one(self) -> "Wish":
        text = (self.preference_text or "").strip() or None
        if (self.starts_at is None) == (text is None):
            raise ValueError("envie starts_at ou preference_text, um dos dois")
        self.preference_text = text
        return self


class RescheduleAsk(Wish):
    session_id: UUID


class PortalSession(StrictHttpModel):
    id: str
    starts_at: str
    duration_min: int
    status: str
    status_label: str
    open_request_id: Optional[str]
    entries_count: int


class PortalSessions(StrictHttpModel):
    next: Optional[PortalSession]
    past: list[PortalSession]


class Offer(StrictHttpModel):
    starts_at: str
    duration_min: int


class RescheduleRequest(StrictHttpModel):
    id: str
    session_id: str
    session_starts_at: str
    status: str
    requested_starts_at: Optional[str]
    preference_text: Optional[str]
    proposed_starts_at: Optional[str]
    reply_text: Optional[str]
    created_at: str
    updated_at: str


# -- staff bodies --------------------------------------------------------------------------------------------------------

Recurrence = Literal["semanal", "unica"]
Scope = Literal["esta", "esta_e_seguintes", "todas"]
_MINUTES = dict(ge=5, le=720)
_CENTS = dict(ge=0, le=100_000_00)


class SlotCreate(StrictHttpModel):
    recurrence: Recurrence
    date: dt.date
    start_time: time
    duration_min: int = Field(**_MINUTES)
    ends_on: Optional[dt.date] = None


class SlotPatch(StrictHttpModel):
    scope: Scope
    start_time: Optional[time] = None
    duration_min: Optional[int] = Field(default=None, **_MINUTES)
    date: Optional[dt.date] = None
    ends_on: Optional[dt.date] = None
    #: which occurrence `esta` / `esta_e_seguintes` start from; absent = `date` is that occurrence and the day does not move
    occurrence_date: Optional[dt.date] = None


class SlotFill(StrictHttpModel):
    client_id: UUID
    mode: Recurrence
    date: dt.date
    price_cents: Optional[int] = Field(default=None, **_CENTS)


class EventCreate(StrictHttpModel):
    client_id: UUID
    recurrence: Recurrence
    date: dt.date
    start_time: time
    duration_min: int = Field(**_MINUTES)
    price_cents: Optional[int] = Field(default=None, **_CENTS)


class RescheduleConfirm(StrictHttpModel):
    starts_at: Optional[datetime] = None


class RescheduleDecline(StrictHttpModel):
    reply_text: Optional[str] = Field(default=None, max_length=500)


class ReschedulePropose(RescheduleDecline):
    starts_at: datetime


class Consent(StrictHttpModel):
    version: str
    title: str
    body_md: str
    accepted_at: Optional[str]


__all__ = [
    "Consent", "ConsentBody", "EmptyBody", "EventCreate", "Me", "MePending", "Offer", "PortalSession", "PortalSessions", "ProfilePatch",
    "Recurrence", "RescheduleAsk", "RescheduleConfirm", "RescheduleDecline", "ReschedulePropose", "RescheduleRequest", "Scope",
    "SlotCreate", "SlotFill", "SlotPatch", "TokenBody", "Wish",
]
