"""Request/response schemas for `app.routers.auth`."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import Field

from noctusai_lib.api import StrictHttpModel


class SignupRequest(StrictHttpModel):
    nome: str = Field(min_length=1, max_length=200)
    email: str
    password: str = Field(min_length=6, max_length=72)
    empresa: str = Field(min_length=1, max_length=200)  # Organization name
    org_type: Literal["individual", "company"] = Field(
        default="individual",
        description="Org type — 'individual' or 'company'. Drives slug prefix and number_of_users.",
    )
    number_of_users: int = Field(
        default=1,
        ge=1,
        description="Number of users — required (>=1) when org_type='company'.",
    )
    plan_price_id: Optional[str] = Field(
        default=None,
        description=(
            "Self-serve signup from the pricing page: the price the visitor chose. "
            "Validated BEFORE the account is created; the client then calls "
            "POST /api/billing/subscribe to reach the payment page."
        ),
    )
    # Where the person was going: carried through the confirmation link, which may open on another device.
    produto: Optional[str] = Field(default=None, max_length=64, description="Catalog slug (sso-entry contract).")
    next: Optional[str] = Field(default=None, max_length=512, description="Path inside `produto`.")
    convite: Optional[str] = Field(default=None, max_length=512, description="Invitation token the person is answering.")


class SignupConfirm(StrictHttpModel):
    """`password` becomes the account's password: only the mailbox's owner can send this."""

    password: str = Field(min_length=6, max_length=72)
    nome: Optional[str] = Field(default=None, max_length=200)
    empresa: Optional[str] = Field(default=None, max_length=200)


class LoginRequest(StrictHttpModel):
    email: str
    password: str


class ProfileUpdate(StrictHttpModel):
    nome: Optional[str] = None
    avatar_url: Optional[str] = None
    # WhatsApp number (any spelling; normalized to E.164 by the router). "" clears it.
    telefone: Optional[str] = None


class PasswordChange(StrictHttpModel):
    new_password: str


class RefreshRequest(StrictHttpModel):
    refresh_token: str
