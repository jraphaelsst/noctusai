"""The staff's HTTP surface of the client portal (`/api/portal-admin`), mounted ONLY on the staff app.

    GET    /clients/{client_id}/access                          [staff]  -> access card
    POST   /clients/{client_id}/invite                          [own-org admin]  -> 201 {url, expires_at}  (the token is shown once)
    DELETE /clients/{client_id}/invite                          [own-org admin]  -> 204
    POST   /clients/{client_id}/access/confirm · /access/reject [own-org admin]  -> access card
    POST   /clients/{client_id}/suspend · /reactivate           [own-org admin]  -> access card
    DELETE /clients/{client_id}/portal-data                     [own-org admin] -> 204, erases texts, photo and access for good
    GET    /clinicians                                          [admin]  -> [{user_id, granted_at}]
    PUT · DELETE /clinicians/{user_id}                          [own-org admin] -> the list

`own-org admin` = an admin of the clinic itself. Platform support acting in its org can see that a client has access, and can
neither open, close nor confirm it, nor say who reads.
"""
from __future__ import annotations

from typing import Any, Callable, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Response

from noctusai_lib.api.access_tiers import make_router
from noctusai_lib.primitives.responses import success_response

from .errors import not_found
from .schemas import EmptyBody
from .sealer import ClientSealer
from .service import ClientPortalService

PORTAL_ADMIN_PREFIX = "/api/portal-admin"


def staff_of(auth: Any) -> tuple[str, Optional[str]]:
    """`(org_id, user_id)` of an `OrganAuth`."""
    user, _token, org_id = auth
    return str(org_id), (str(getattr(user, "id", None) or "") or None)


def create_portal_access_admin_router(
    *, service_factory: Callable[[], ClientPortalService], get_current_user_org: Callable[..., Any],
    require_org_admin_dep: Callable[..., Any], require_own_org_admin: Callable[..., Any], is_member: Callable[[str, str], bool],
    portal_url: str, sealer: ClientSealer,
) -> APIRouter:
    """`is_member(org_id, user_id)`: only an active member of the org can be granted the reading right."""
    router = make_router(tier="org", guard=get_current_user_org, prefix=PORTAL_ADMIN_PREFIX, tags=["portal-admin"])

    def _access(org_id: str, client_id: UUID) -> dict:
        return success_response(service_factory().access(org_id, str(client_id)))

    @router.get("/clients/{client_id}/access", name="portal_admin_access")
    def access_route(client_id: UUID, auth: Any = Depends(get_current_user_org)) -> dict:
        return _access(staff_of(auth)[0], client_id)

    @router.post("/clients/{client_id}/invite", status_code=201, name="portal_admin_invite")
    def invite_route(client_id: UUID, body: EmptyBody, response: Response, auth: Any = Depends(require_own_org_admin)) -> dict:
        org_id, uid = staff_of(auth)
        token, expires_at = service_factory().create_invite(org_id, str(client_id), actor=uid)
        response.headers["Cache-Control"] = "no-store"
        # A fragment never reaches a server, a proxy log or a Referer header.
        return success_response({"url": f"{portal_url.rstrip('/')}/convite#{token}", "expires_at": expires_at})

    @router.delete("/clients/{client_id}/invite", status_code=204, name="portal_admin_invite_revoke")
    def revoke_route(client_id: UUID, auth: Any = Depends(require_own_org_admin)) -> Response:
        org_id, uid = staff_of(auth)
        service_factory().revoke_invite(org_id, str(client_id), actor=uid)
        return Response(status_code=204)

    @router.post("/clients/{client_id}/access/confirm", name="portal_admin_confirm")
    def confirm_route(client_id: UUID, body: EmptyBody, auth: Any = Depends(require_own_org_admin)) -> dict:
        org_id, uid = staff_of(auth)
        service_factory().confirm_access(org_id, str(client_id), actor=uid)
        return _access(org_id, client_id)

    @router.post("/clients/{client_id}/access/reject", name="portal_admin_reject")
    def reject_route(client_id: UUID, body: EmptyBody, auth: Any = Depends(require_own_org_admin)) -> dict:
        org_id, uid = staff_of(auth)
        service_factory().reject_access(org_id, str(client_id), actor=uid)
        return _access(org_id, client_id)

    @router.post("/clients/{client_id}/suspend", name="portal_admin_suspend")
    def suspend_route(client_id: UUID, body: EmptyBody, auth: Any = Depends(require_own_org_admin)) -> dict:
        org_id, uid = staff_of(auth)
        service_factory().set_suspended(org_id, str(client_id), True, actor=uid)
        return _access(org_id, client_id)

    @router.post("/clients/{client_id}/reactivate", name="portal_admin_reactivate")
    def reactivate_route(client_id: UUID, body: EmptyBody, auth: Any = Depends(require_own_org_admin)) -> dict:
        org_id, uid = staff_of(auth)
        service_factory().set_suspended(org_id, str(client_id), False, actor=uid)
        return _access(org_id, client_id)

    @router.delete("/clients/{client_id}/portal-data", status_code=204, name="portal_admin_erase")
    def erase_route(client_id: UUID, auth: Any = Depends(require_own_org_admin)) -> Response:
        org_id, uid = staff_of(auth)
        service_factory().erase_client(org_id, str(client_id), sealer, actor=uid)
        return Response(status_code=204)

    @router.get("/clinicians", name="portal_admin_clinicians")
    def clinicians_route(auth: Any = Depends(require_org_admin_dep)) -> dict:
        return success_response(service_factory().clinicians(staff_of(auth)[0]))

    @router.put("/clinicians/{user_id}", name="portal_admin_clinician_grant")
    def grant_route(user_id: UUID, body: EmptyBody, auth: Any = Depends(require_own_org_admin)) -> dict:
        org_id, uid = staff_of(auth)
        if not is_member(org_id, str(user_id)):
            raise not_found("Pessoa da equipe")
        service = service_factory()
        service.grant_clinician(org_id, str(user_id), actor=uid)
        return success_response(service.clinicians(org_id))

    @router.delete("/clinicians/{user_id}", name="portal_admin_clinician_revoke")
    def ungrant_route(user_id: UUID, auth: Any = Depends(require_own_org_admin)) -> dict:
        org_id, uid = staff_of(auth)
        service = service_factory()
        service.revoke_clinician(org_id, str(user_id), actor=uid)
        return success_response(service.clinicians(org_id))

    return router


__all__ = ["PORTAL_ADMIN_PREFIX", "create_portal_access_admin_router", "staff_of"]
