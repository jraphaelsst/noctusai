"""Clients HTTP surface -- `create_clients_router(...)` at `/api/clients`.

    GET    /config                         -> {data: config}
    GET    ""  ?q=&status=&tag=&lead_id=&cursor=&limit=   -> {data: [client], next_cursor}   (name asc)
    GET    /tags                           -> {data: [tag]}
    POST   ""                              -> 201 {data: client}
    GET    /sessions ?from=&to=            -> {data: [session]}   (every client, starts_at asc, <= 62 days)
    GET    /summary ?month=YYYY-MM         -> {data: month summary}   (sessions by status, charged / received / open)
    PATCH  /sessions/{id} · DELETE /sessions/{id} (204; 409 SESSAO_COM_PAGAMENTO)
    POST   /sessions/{id}/reschedule       -> 201 {data: new session}  (the old one becomes `remarcada`)
    GET    /sessions/{id}/events           -> {data: [event]}          (the session's history, no note text)
    GET|PUT /sessions/{id}/clinical-note [therapist]  -> {data: {body, ...}}   (403 for any other role; 404 if the organ has it off)
    PATCH  /schedules/{id} · DELETE /schedules/{id} (204)
    GET    /{id} · PATCH /{id} · DELETE /{id} [admin] (204; 409 CLIENTE_COM_FINANCEIRO, or the host's `delete_guard`)
    GET    /{id}/sessions ?from=&to=&status=   -> {data: [session]}  (starts_at desc)
    POST   /{id}/sessions                  -> 201 {data: session}
    GET    /{id}/schedules · POST /{id}/schedules (201)
    GET    /{id}/events                    -> {data: [event]}
    GET    /{id}/finance                   -> {data: finance}
    POST   /{id}/payments [admin]          -> {data: {settlement_ids, finance}}

`get_current_user_org` is the product's license-gated auth dependency yielding `(user, token, org_id)` (an
`OrganAuth` carries `.is_admin`; absent => not admin, documents masked). Unauthenticated is a strict 401 (it lives in
that dependency). `admin_dependency` guards the [admin] routes (the finance-touching deletes/payments). Handlers are
plain `def` (the store does blocking IO), so FastAPI runs them in its threadpool. The fixed paths (`/config`, `/tags`,
`/sessions`, `/schedules/...`) are declared before `/{client_id}` so they are never read as an id.
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Any, Callable, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response

from noctusai_lib.domain.finance.booking import FinanceBooking
from noctusai_lib.primitives.responses import success_response

from .config import ClientsConfig
from .errors import FILTRO_INVALIDO, invalid
from .schemas import (
    ClientBody, ClientPatch, ClinicalNoteBody, PaymentBody, RescheduleBody, ScheduleBody, SchedulePatch, SessionBody, SessionPatch,
)
from .service import ClientsService, DeleteGuard
from .store import ClientFilters, ClientsStore
from noctusai_lib.api.access_tiers import access_tier

MAX_PAGE = 200


def create_clients_router(
    *,
    store_factory: Callable[[], ClientsStore],
    get_current_user_org: Callable[..., Any],
    admin_dependency: Callable[..., Any],
    config: ClientsConfig,
    booking_factory: Optional[Callable[[], FinanceBooking]] = None,
    clinical_dependency: Optional[Callable[..., Any]] = None,
    prefix: str = "/api/clients",
    tags: Optional[list[str]] = None,
    resolve_org_id: Callable[[Any], str] = str,
    clock: Optional[Callable[[], datetime]] = None,
    delete_guard: Optional[DeleteGuard] = None,
) -> APIRouter:
    router = APIRouter(prefix=prefix, tags=tags or ["clients"])
    # The clinical note is for the therapist ONLY: by default the org admin (`admin_dependency`); a host with a narrower
    # role passes its own dependency. It is a different gate from the rest of the surface on purpose.
    therapist_dependency = clinical_dependency or admin_dependency

    def _ctx(auth: Any) -> tuple:
        user, _token, raw_org = auth
        booking = booking_factory() if booking_factory else None
        # The clock is the service's seam; the router forwards it so a test can pin "now" (default: wall clock).
        service = ClientsService(store_factory(), config, booking, delete_guard=delete_guard, **({"clock": clock} if clock else {}))
        uid = str(getattr(user, "id", None) or "") or None
        return service, resolve_org_id(raw_org), uid, bool(getattr(auth, "is_admin", False))

    def svc(auth: Any = Depends(get_current_user_org)) -> tuple:
        return _ctx(auth)

    def admin_svc(auth: Any = Depends(admin_dependency)) -> tuple:
        return _ctx(auth)

    def therapist_svc(auth: Any = Depends(therapist_dependency)) -> tuple:
        return _ctx(auth)

    # -- fixed paths first ----------------------------------------------------------------------

    @router.get("/config", name="clients_config")
    def config_route(_auth: Any = Depends(get_current_user_org)) -> dict:
        return success_response(config.as_dict())

    @router.get("", name="clients_list")
    def list_route(
        q: Optional[str] = Query(None, max_length=100),
        status: Optional[str] = Query(None, max_length=60),
        tag: Optional[str] = Query(None, max_length=100),
        lead_id: Optional[UUID] = Query(None),
        limit: int = Query(50, ge=1, le=MAX_PAGE),
        cursor: Optional[str] = Query(None, max_length=20),
        ctx=Depends(svc),
    ) -> dict:
        service, org_id, _uid, is_admin = ctx
        try:
            offset = int(cursor) if cursor else 0
            if offset < 0:
                raise ValueError
        except ValueError:
            raise invalid("cursor", "Cursor inválido.", FILTRO_INVALIDO) from None
        f = ClientFilters(q=q, status=status, tag=tag, lead_id=str(lead_id) if lead_id else None)
        rows, nxt = service.list_clients(org_id, f, limit=limit, offset=offset, is_admin=is_admin)
        return {"data": rows, "next_cursor": str(nxt) if nxt is not None else None}

    @router.get("/tags", name="clients_tags")
    def tags_route(ctx=Depends(svc)) -> dict:
        service, org_id, _uid, _admin = ctx
        return success_response(service.tags(org_id))

    @router.post("", status_code=201, name="clients_create")
    def create_route(body: ClientBody, ctx=Depends(svc)) -> dict:
        service, org_id, uid, is_admin = ctx
        return success_response(service.create(org_id, body.model_dump(exclude_none=True), user_id=uid, is_admin=is_admin))

    @router.get("/sessions", name="clients_agenda")
    def agenda_route(
        frm: date = Query(..., alias="from"),
        to: date = Query(...),
        ctx=Depends(svc),
    ) -> dict:
        service, org_id, _uid, _admin = ctx
        return success_response(service.agenda(org_id, frm, to))

    @router.get("/summary", name="clients_month_summary")
    def month_summary_route(month: str = Query(..., pattern=r"^\d{4}-(0[1-9]|1[0-2])$"), ctx=Depends(svc)) -> dict:
        service, org_id, _uid, _admin = ctx
        year, mon = (int(x) for x in month.split("-"))
        return success_response(service.month_summary(org_id, year, mon))

    @router.patch("/sessions/{session_id}", name="clients_session_update")
    def session_update_route(session_id: UUID, body: SessionPatch, ctx=Depends(svc)) -> dict:
        service, org_id, uid, _admin = ctx
        return success_response(service.update_session(org_id, str(session_id), body.model_dump(exclude_unset=True), user_id=uid))

    @router.delete("/sessions/{session_id}", status_code=204, name="clients_session_delete")
    def session_delete_route(session_id: UUID, ctx=Depends(svc)) -> Response:
        service, org_id, uid, _admin = ctx
        service.delete_session(org_id, str(session_id), user_id=uid)
        return Response(status_code=204)

    @router.post("/sessions/{session_id}/reschedule", status_code=201, name="clients_session_reschedule")
    def session_reschedule_route(session_id: UUID, body: RescheduleBody, ctx=Depends(svc)) -> dict:
        service, org_id, uid, _admin = ctx
        return success_response(service.reschedule_session(org_id, str(session_id), body.starts_at, user_id=uid))

    @router.get("/sessions/{session_id}/events", name="clients_session_events")
    def session_events_route(session_id: UUID, ctx=Depends(svc)) -> dict:
        service, org_id, _uid, _admin = ctx
        return success_response(service.session_events(org_id, str(session_id)))

    @router.get("/sessions/{session_id}/clinical-note", name="clients_clinical_note_get")
    @access_tier('org', reason='therapist_svc: therapist-only (org admin by default) gate; LGPD art. 11 clinical data, org-scoped')
    def clinical_note_get_route(session_id: UUID, ctx=Depends(therapist_svc)) -> dict:
        service, org_id, _uid, _admin = ctx
        return success_response(service.get_clinical_note(org_id, str(session_id)))

    @router.put("/sessions/{session_id}/clinical-note", name="clients_clinical_note_put")
    @access_tier('org', reason='therapist_svc: therapist-only (org admin by default) gate; LGPD art. 11 clinical data, org-scoped')
    def clinical_note_put_route(session_id: UUID, body: ClinicalNoteBody, ctx=Depends(therapist_svc)) -> dict:
        service, org_id, uid, _admin = ctx
        return success_response(service.set_clinical_note(org_id, str(session_id), body.body, user_id=uid))

    @router.patch("/schedules/{schedule_id}", name="clients_schedule_update")
    def schedule_update_route(schedule_id: UUID, body: SchedulePatch, ctx=Depends(svc)) -> dict:
        service, org_id, uid, _admin = ctx
        data = body.model_dump(exclude_unset=True)
        apply = bool(data.pop("apply_to_existing", True))
        return success_response(service.update_schedule(org_id, str(schedule_id), data, user_id=uid, apply_to_existing=apply))

    @router.delete("/schedules/{schedule_id}", status_code=204, name="clients_schedule_delete")
    def schedule_delete_route(schedule_id: UUID, ctx=Depends(svc)) -> Response:
        service, org_id, uid, _admin = ctx
        service.delete_schedule(org_id, str(schedule_id), user_id=uid)
        return Response(status_code=204)

    # -- one client -------------------------------------------------------------------------------

    @router.get("/{client_id}", name="clients_get")
    def get_route(client_id: UUID, ctx=Depends(svc)) -> dict:
        service, org_id, _uid, is_admin = ctx
        return success_response(service.get(org_id, str(client_id), is_admin=is_admin))

    @router.patch("/{client_id}", name="clients_update")
    def update_route(client_id: UUID, body: ClientPatch, ctx=Depends(svc)) -> dict:
        service, org_id, _uid, is_admin = ctx
        return success_response(service.update(org_id, str(client_id), body.model_dump(exclude_unset=True), is_admin=is_admin))

    @router.delete("/{client_id}", status_code=204, name="clients_delete")
    @access_tier('org', reason='admin_svc: org-admin gate, org-scoped')
    def delete_route(client_id: UUID, ctx=Depends(admin_svc)) -> Response:
        service, org_id, _uid, _admin = ctx
        service.delete(org_id, str(client_id))
        return Response(status_code=204)

    @router.get("/{client_id}/sessions", name="clients_sessions")
    def sessions_route(
        client_id: UUID,
        frm: Optional[date] = Query(None, alias="from"),
        to: Optional[date] = Query(None),
        status: Optional[str] = Query(None, max_length=60),
        ctx=Depends(svc),
    ) -> dict:
        service, org_id, _uid, _admin = ctx
        return success_response(service.client_sessions(org_id, str(client_id), start=frm, end=to, status=status))

    @router.post("/{client_id}/sessions", status_code=201, name="clients_session_create")
    def session_create_route(client_id: UUID, body: SessionBody, ctx=Depends(svc)) -> dict:
        service, org_id, uid, _admin = ctx
        return success_response(service.create_session(org_id, str(client_id), body.model_dump(exclude_none=True), user_id=uid))

    @router.get("/{client_id}/schedules", name="clients_schedules")
    def schedules_route(client_id: UUID, ctx=Depends(svc)) -> dict:
        service, org_id, _uid, _admin = ctx
        return success_response(service.list_schedules(org_id, str(client_id)))

    @router.post("/{client_id}/schedules", status_code=201, name="clients_schedule_create")
    def schedule_create_route(client_id: UUID, body: ScheduleBody, ctx=Depends(svc)) -> dict:
        service, org_id, uid, _admin = ctx
        return success_response(service.create_schedule(org_id, str(client_id), body.model_dump(exclude_none=True), user_id=uid))

    @router.get("/{client_id}/events", name="clients_events")
    def events_route(client_id: UUID, ctx=Depends(svc)) -> dict:
        service, org_id, _uid, _admin = ctx
        return success_response(service.client_events(org_id, str(client_id)))

    @router.get("/{client_id}/finance", name="clients_finance")
    def finance_route(client_id: UUID, ctx=Depends(svc)) -> dict:
        service, org_id, _uid, _admin = ctx
        return success_response(service.client_finance(org_id, str(client_id)))

    @router.post("/{client_id}/payments", name="clients_payment")
    @access_tier('org', reason='admin_svc: org-admin gate, org-scoped')
    def payment_route(client_id: UUID, body: PaymentBody, ctx=Depends(admin_svc)) -> dict:
        service, org_id, uid, _admin = ctx
        return success_response(service.record_payment(org_id, str(client_id), body.model_dump(exclude_none=True), user_id=uid))

    return router


__all__ = ["MAX_PAGE", "create_clients_router"]
