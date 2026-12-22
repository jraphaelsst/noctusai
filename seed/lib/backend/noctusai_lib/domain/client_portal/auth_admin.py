"""`PortalAuthAdmin` -- the few things the portal asks of the auth provider about a login (Protocol + Fake + Real + factory)."""
from __future__ import annotations

import logging
import secrets
from dataclasses import dataclass, field
from typing import Any, Callable, Optional, Protocol

from .sql import RESET_RPC

logger = logging.getLogger(__name__)


class PortalAuthAdmin(Protocol):
    def is_staff_login(self, user_id: str) -> bool:
        """The login has a platform / clinic profile. Raises when it cannot tell (the caller must not guess)."""

    def reset_credentials(self, user_id: str, *, keep_provider: Optional[str]) -> None:
        """New random password, no identity but `keep_provider`, no session. Raises unless ALL of it happened."""

    def sign_out(self, token: str, *, scope: str) -> None:
        """End sessions of the token's login: `local` (this one), `others`, `global`."""

    def email_of(self, user_id: str) -> Optional[str]:
        """The login's e-mail, for display; None when the provider does not answer (logged)."""


@dataclass
class FakePortalAuthAdmin:
    staff: set[str] = field(default_factory=set)
    emails: dict[str, str] = field(default_factory=dict)
    resets: list[tuple[str, Optional[str]]] = field(default_factory=list)
    sign_outs: list[tuple[str, str]] = field(default_factory=list)

    def is_staff_login(self, user_id: str) -> bool:
        return user_id in self.staff

    def reset_credentials(self, user_id: str, *, keep_provider: Optional[str]) -> None:
        if user_id in self.staff:
            raise PermissionError("staff login")
        self.resets.append((user_id, keep_provider))

    def sign_out(self, token: str, *, scope: str) -> None:
        self.sign_outs.append((token, scope))

    def email_of(self, user_id: str) -> Optional[str]:
        return self.emails.get(user_id)


class SupabasePortalAuthAdmin:
    """`core` = a service-role client on `public`; `product` = the service-role client of the product schema."""

    def __init__(self, core: Callable[[], Any], product: Callable[[], Any]) -> None:
        self._core = core
        self._product = product

    def is_staff_login(self, user_id: str) -> bool:
        return bool(self._core().table("noctus_users").select("id").eq("id", user_id).limit(1).execute().data)

    def reset_credentials(self, user_id: str, *, keep_provider: Optional[str]) -> None:
        if self.is_staff_login(user_id):
            raise PermissionError("staff login")
        self._core().auth.admin.update_user_by_id(user_id, {"password": secrets.token_urlsafe(48)})
        self._product().rpc(RESET_RPC, {"p_user": user_id, "p_keep_provider": keep_provider}).execute()

    def sign_out(self, token: str, *, scope: str) -> None:
        self._core().auth.admin.sign_out(token, scope)

    def email_of(self, user_id: str) -> Optional[str]:
        try:
            return getattr(self._core().auth.admin.get_user_by_id(user_id).user, "email", None)
        except Exception as exc:  # noqa: BLE001 -- display only: the card still shows the account's state
            logger.warning("client portal: e-mail lookup of a linked login failed (%s)", type(exc).__name__)
            return None


def build_portal_auth_admin(core: Optional[Callable[[], Any]] = None, product: Optional[Callable[[], Any]] = None, *, fake: bool = False) -> PortalAuthAdmin:
    if fake:
        return FakePortalAuthAdmin()
    if core is None or product is None:
        raise ValueError("build_portal_auth_admin needs the core and product client factories (pass fake=True for tests)")
    return SupabasePortalAuthAdmin(core, product)


__all__ = ["FakePortalAuthAdmin", "PortalAuthAdmin", "SupabasePortalAuthAdmin", "build_portal_auth_admin"]
