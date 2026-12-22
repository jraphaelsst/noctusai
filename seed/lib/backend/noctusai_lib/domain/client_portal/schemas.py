"""Bodies of the client portal. Requests are `StrictHttpModel` (an unknown key is a 422 -- `client_id` / `org_id`
included); what a client receives is a model built field by field, never a row or another organ's dict."""
from __future__ import annotations

from datetime import date
from typing import Optional

from pydantic import Field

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
    clinic_name: str


class Consent(StrictHttpModel):
    version: str
    title: str
    body_md: str
    accepted_at: Optional[str]


__all__ = ["Consent", "ConsentBody", "EmptyBody", "Me", "MePending", "ProfilePatch", "TokenBody"]
