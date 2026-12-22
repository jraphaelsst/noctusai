"""The staff side of the patients' access (`/api/portal-admin`), mounted by `app.main` only."""
from __future__ import annotations

from typing import Any, Callable

from noctusai_lib.domain.client_portal import (
    create_portal_access_admin_router, create_portal_calendar_admin_router, make_own_org_admin, make_require_clinician,
)
from noctusai_lib.domain.org_memberships import get_membership

from app.portal.diary_router import create_diary_admin_router
from app.portal.diary_sql import DIARY_TABLE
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
        create_diary_admin_router(
            diary_factory=wiring.diary_factory, require_clinician=make_require_clinician(auth, get_core_client, wiring.service_factory),
        ),
    ]


def client_delete_guard(wiring: PortalWiring) -> Callable[[str, str], None]:
    """The clients organ's `delete_guard`: a patient with an account, entries, a photo or a key is erased by "Apagar
    anotações e acesso" first (409 `TEM_DADOS_NO_PORTAL`)."""

    def guard(org_id: str, client_id: str) -> None:
        wiring.service_factory().refuse_client_delete(org_id, client_id, wiring.sealer, tables=(DIARY_TABLE,))

    return guard


__all__ = ["build_staff_routers", "client_delete_guard"]
