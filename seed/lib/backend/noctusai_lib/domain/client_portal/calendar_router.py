"""The staff's calendar and reschedule surface (`/api/portal-admin`), mounted ONLY on the staff app.

    GET    /calendar?from=&to=                                [staff] -> [Event]  (both days included)
    POST   /calendar/slots                                    [admin] -> 201 Slot
    PATCH  /calendar/slots/{slot_id}                          [admin] -> Slot (the hour as changed: a new id when the series split)
    DELETE /calendar/slots/{slot_id}?scope=&date=             [admin] -> 204
    POST   /calendar/slots/{slot_id}/fill · /calendar/events  [admin] -> 201 {schedule_id, session_id}
    GET    /reschedule?status=open|all                        [staff] -> [Request + client_id, client_name]
    POST   /reschedule/{request_id}/confirm · /propose · /decline   [admin] -> the request
"""
from __future__ import annotations

from datetime import date
from typing import Any, Callable, Literal, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response

from noctusai_lib.api.access_tiers import make_router
from noctusai_lib.primitives.responses import success_response

from .admin_router import PORTAL_ADMIN_PREFIX, staff_of
from .calendar import CalendarService
from .reschedule import RescheduleService
from .schemas import EventCreate, RescheduleConfirm, RescheduleDecline, ReschedulePropose, Scope, SlotCreate, SlotFill, SlotPatch


def create_portal_calendar_admin_router(
    *, reschedule_factory: Callable[[], RescheduleService], get_current_user_org: Callable[..., Any], require_org_admin_dep: Callable[..., Any],
) -> APIRouter:
    router = make_router(tier="org", guard=get_current_user_org, prefix=PORTAL_ADMIN_PREFIX, tags=["portal-admin"])

    def calendar() -> CalendarService:
        return reschedule_factory().calendar

    @router.get("/calendar", name="portal_admin_calendar")
    def calendar_route(start: date = Query(alias="from"), end: date = Query(alias="to"), auth: Any = Depends(get_current_user_org)) -> dict:
        return success_response(calendar().events(staff_of(auth)[0], start, end))

    @router.post("/calendar/slots", status_code=201, name="portal_admin_slot_create")
    def slot_create_route(body: SlotCreate, auth: Any = Depends(require_org_admin_dep)) -> dict:
        org_id, uid = staff_of(auth)
        return success_response(calendar().create_slot(org_id, body.model_dump(), actor=uid))

    @router.patch("/calendar/slots/{slot_id}", name="portal_admin_slot_update")
    def slot_update_route(slot_id: UUID, body: SlotPatch, auth: Any = Depends(require_org_admin_dep)) -> dict:
        org_id, uid = staff_of(auth)
        return success_response(calendar().update_slot(org_id, str(slot_id), body.model_dump(exclude_unset=True), actor=uid))

    @router.delete("/calendar/slots/{slot_id}", status_code=204, name="portal_admin_slot_delete")
    def slot_delete_route(
        slot_id: UUID, scope: Scope, day: Optional[date] = Query(default=None, alias="date"), auth: Any = Depends(require_org_admin_dep),
    ) -> Response:
        org_id, uid = staff_of(auth)
        calendar().delete_slot(org_id, str(slot_id), scope=scope, day=day, actor=uid)
        return Response(status_code=204)

    @router.post("/calendar/slots/{slot_id}/fill", status_code=201, name="portal_admin_slot_fill")
    def slot_fill_route(slot_id: UUID, body: SlotFill, auth: Any = Depends(require_org_admin_dep)) -> dict:
        org_id, uid = staff_of(auth)
        return success_response(calendar().fill_slot(org_id, str(slot_id), {**body.model_dump(), "client_id": str(body.client_id)}, actor=uid))

    @router.post("/calendar/events", status_code=201, name="portal_admin_event_create")
    def event_create_route(body: EventCreate, auth: Any = Depends(require_org_admin_dep)) -> dict:
        org_id, uid = staff_of(auth)
        return success_response(calendar().create_event(org_id, {**body.model_dump(), "client_id": str(body.client_id)}, actor=uid))

    @router.get("/reschedule", name="portal_admin_reschedule_list")
    def requests_route(status: Literal["open", "all"] = "open", auth: Any = Depends(get_current_user_org)) -> dict:
        return success_response(reschedule_factory().listed(staff_of(auth)[0], only_open=status == "open"))

    @router.post("/reschedule/{request_id}/confirm", name="portal_admin_reschedule_confirm")
    def confirm_route(request_id: UUID, body: RescheduleConfirm, auth: Any = Depends(require_org_admin_dep)) -> dict:
        org_id, uid = staff_of(auth)
        return success_response(reschedule_factory().confirm(org_id, str(request_id), starts_at=body.starts_at, actor=uid))

    @router.post("/reschedule/{request_id}/propose", name="portal_admin_reschedule_propose")
    def propose_route(request_id: UUID, body: ReschedulePropose, auth: Any = Depends(require_org_admin_dep)) -> dict:
        org_id, uid = staff_of(auth)
        return success_response(reschedule_factory().propose(org_id, str(request_id), starts_at=body.starts_at, reply=body.reply_text, actor=uid))

    @router.post("/reschedule/{request_id}/decline", name="portal_admin_reschedule_decline")
    def decline_route(request_id: UUID, body: RescheduleDecline, auth: Any = Depends(require_org_admin_dep)) -> dict:
        org_id, uid = staff_of(auth)
        return success_response(reschedule_factory().decline(org_id, str(request_id), reply=body.reply_text, actor=uid))

    return router


__all__ = ["create_portal_calendar_admin_router"]
