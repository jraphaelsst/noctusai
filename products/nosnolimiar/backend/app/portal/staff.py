"""The staff side of the patients' access (`/api/portal-admin`), mounted by `app.main` only."""
from __future__ import annotations

from typing import Any, Callable

from noctusai_lib.domain.client_portal import (
    create_portal_access_admin_router, create_portal_calendar_admin_router, make_own_org_admin,
)
from noctusai_lib.domain.org_memberships import get_membership

from app.portal.wiring import PortalWiring


def build_staff_routers(wiring: PortalWiring, *, auth: Callable[..., Any], admin: Callable[..., Any], get_core_client: Callable[[], Any]) -> list:
    """`auth` = any member of the clinic's org; `admin` = its admins."""

    def is_member(org_id: str, user_id: str) -> bool:
        return (get_membership(get_core_client(), org_id, user_id) or {}).get("status") == "active"

    return [
        create_portal_access_admin_router(
            service_factory=wiring.service_factory, get_current_user_org=auth, require_org_admin_dep=admin,
            require_own_org_admin=make_own_org_admin(admin, get_core_client), is_member=is_member, portal_url=wiring.portal_url,
            sealer=wiring.sealer,
        ),
        create_portal_calendar_admin_router(reschedule_factory=wiring.reschedule_factory, get_current_user_org=auth, require_org_admin_dep=admin),
    ]


__all__ = ["build_staff_routers"]
