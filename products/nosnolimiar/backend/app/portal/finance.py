"""`GET /api/portal/finance`: what a patient paid and owes. Read only, and built field by field: no description, no id, no
account or category of the clinic's books reaches her."""
from __future__ import annotations

from typing import Callable, Optional

from fastapi import APIRouter, Depends

from noctusai_lib.api.access_tiers import make_router
from noctusai_lib.api.schemas import StrictHttpModel
from noctusai_lib.domain.client_portal import PORTAL_PREFIX, ClientPortalService, PatientContext, PatientGates
from noctusai_lib.primitives.responses import success_response

FINANCE_ROUTES = (("GET", f"{PORTAL_PREFIX}/finance"),)


class Charge(StrictHttpModel):
    session_starts_at: Optional[str]
    amount_cents: int
    settled_cents: int
    due_date: Optional[str]
    status: str
    overdue: bool


class Finance(StrictHttpModel):
    """`open_cents` includes `overdue_cents`."""

    paid_cents: int
    open_cents: int
    overdue_cents: int
    entries: list[Charge]


def finance_of(portal: ClientPortalService, ctx: PatientContext) -> Finance:
    money = portal.clients.client_finance(ctx.org_id, ctx.client_id)
    starts = {str(s["id"]): portal.local(s["starts_at"]) for s in portal.clients.store.sessions_of_clients(ctx.org_id, [ctx.client_id])}
    entries = [
        Charge(session_starts_at=starts.get(str(e["session_id"])), due_date=str(e["due_date"]) if e["due_date"] else None,
               **{k: e[k] for k in ("amount_cents", "settled_cents", "status", "overdue")})
        for e in money["entries"]
    ]
    entries.sort(key=lambda e: e.session_starts_at or e.due_date or "", reverse=True)
    return Finance(entries=entries, **{k: money[k] for k in ("paid_cents", "open_cents", "overdue_cents")})


def create_finance_router(*, gates: PatientGates, service_factory: Callable[[], ClientPortalService]) -> APIRouter:
    require_patient = gates.require_patient
    router = make_router(tier="org", guard=require_patient, prefix=f"{PORTAL_PREFIX}/finance", tags=["portal"])

    @router.get("", name="portal_finance")
    def finance_route(ctx: PatientContext = Depends(require_patient)) -> dict:
        return success_response(finance_of(service_factory(), ctx).model_dump(mode="json"))

    return router


__all__ = ["FINANCE_ROUTES", "create_finance_router", "finance_of"]
