"""HTTP of the diary: the patient's own routes (portal app only) and the clinician's reading (staff app only)."""
from __future__ import annotations

from typing import Annotated, Any, Callable, Literal, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
from pydantic import AfterValidator, Field

from noctusai_lib.api.access_tiers import make_router
from noctusai_lib.api.schemas import StrictHttpModel
from noctusai_lib.domain._organ_common.ratelimit import RateLimit, apply_rate_limit
from noctusai_lib.domain.client_portal import PORTAL_ADMIN_PREFIX, PORTAL_PREFIX, PatientContext, PatientGates, staff_of
from noctusai_lib.primitives.responses import success_response

from app.portal.catalogo import Despertar, Emocao, Levar, Pergunta
from app.portal.diary import DiaryService

DIARY_ROUTES = (
    ("GET", f"{PORTAL_PREFIX}/diary"), ("POST", f"{PORTAL_PREFIX}/diary"), ("GET", f"{PORTAL_PREFIX}/diary/{{entry_id}}"),
    ("PATCH", f"{PORTAL_PREFIX}/diary/{{entry_id}}"), ("DELETE", f"{PORTAL_PREFIX}/diary/{{entry_id}}"),
    ("POST", f"{PORTAL_PREFIX}/diary/{{entry_id}}/conclude"), ("DELETE", f"{PORTAL_PREFIX}/diary/{{entry_id}}/pending"),
)
#: the page stores a draft a little after she stops typing: generous, and still a ceiling
WRITE_RATE_LIMIT = "120/minute"


def _unique(values: Optional[list]) -> Optional[list]:
    if values is not None and len(set(values)) != len(values):
        raise ValueError("repeated value")
    return values


Texto = Annotated[Optional[str], Field(max_length=1500)]


class EntryInput(StrictHttpModel):
    """Any part of an entry (the limits are the ones of `registro.v2.schema.json`)."""

    happened: Texto = None
    mind: Texto = None
    emotions: Annotated[Optional[list[Emocao]], AfterValidator(_unique)] = None
    did: Texto = None
    question_id: Optional[Pergunta] = None
    answer: Annotated[Optional[str], Field(max_length=2000)] = None
    awakened_ids: Annotated[Optional[list[Despertar]], AfterValidator(_unique)] = None
    extra: Texto = None
    bring: Optional[Levar] = None


class NoInput(StrictHttpModel):
    """`{}`"""


class PublishedEntry(StrictHttpModel):
    """What a clinician receives. It has no field for a pending edit, so one cannot leak through it."""

    id: str
    status: str
    session_id: Optional[str]
    happened: Optional[str]
    mind: Optional[str]
    emotions: list[str]
    did: Optional[str]
    question_id: Optional[str]
    question_text: Optional[str]
    answer: Optional[str]
    awakened_ids: list[str]
    extra: Optional[str]
    bring: Optional[str]
    created_at: str
    updated_at: str
    concluded_at: Optional[str]
    edited_at: Optional[str]


class Pending(StrictHttpModel):
    happened: Optional[str]
    mind: Optional[str]
    emotions: list[str]
    did: Optional[str]
    question_id: Optional[str]
    answer: Optional[str]
    awakened_ids: list[str]
    extra: Optional[str]
    bring: Optional[str]


class Entry(PublishedEntry):
    """What she receives."""

    pending: Optional[Pending]


class Change(StrictHttpModel):
    kind: Literal["editada", "apagada"]
    entry_id: str
    occurred_at: str


class StaffDiary(StrictHttpModel):
    entries: list[PublishedEntry]
    changes: list[Change]


def create_diary_router(*, gates: PatientGates, diary_factory: Callable[[], DiaryService], rate_limit: Optional[RateLimit] = None) -> APIRouter:
    require_patient = gates.require_patient
    router = make_router(tier="org", guard=require_patient, prefix=f"{PORTAL_PREFIX}/diary", tags=["portal"])

    def _entry(row: dict) -> dict:
        return success_response(Entry(**row).model_dump(mode="json"))

    @router.get("", name="portal_diary_list")
    def list_route(ctx: PatientContext = Depends(require_patient)) -> dict:
        return success_response([Entry(**r).model_dump(mode="json") for r in diary_factory().own(ctx)])

    @router.get("/{entry_id}", name="portal_diary_get")
    def get_route(entry_id: UUID, ctx: PatientContext = Depends(require_patient)) -> dict:
        return _entry(diary_factory().get(ctx, str(entry_id)))

    def create_route(request: Request, body: EntryInput, ctx: PatientContext = Depends(require_patient)) -> dict:
        return _entry(diary_factory().create(ctx, body.model_dump(mode="json", exclude_unset=True)))

    def edit_route(request: Request, entry_id: UUID, body: EntryInput, ctx: PatientContext = Depends(require_patient)) -> dict:
        return _entry(diary_factory().edit(ctx, str(entry_id), body.model_dump(mode="json", exclude_unset=True)))

    router.add_api_route("", apply_rate_limit(rate_limit, WRITE_RATE_LIMIT, create_route), methods=["POST"], status_code=201, name="portal_diary_create")
    router.add_api_route("/{entry_id}", apply_rate_limit(rate_limit, WRITE_RATE_LIMIT, edit_route), methods=["PATCH"], name="portal_diary_edit")

    @router.delete("/{entry_id}", status_code=204, name="portal_diary_delete")
    def delete_route(entry_id: UUID, ctx: PatientContext = Depends(require_patient)) -> Response:
        diary_factory().erase(ctx, str(entry_id))
        return Response(status_code=204)

    @router.post("/{entry_id}/conclude", name="portal_diary_conclude")
    def conclude_route(entry_id: UUID, body: Optional[NoInput] = None, ctx: PatientContext = Depends(require_patient)) -> dict:
        return _entry(diary_factory().conclude(ctx, str(entry_id)))

    @router.delete("/{entry_id}/pending", name="portal_diary_discard")
    def discard_route(entry_id: UUID, ctx: PatientContext = Depends(require_patient)) -> dict:
        return _entry(diary_factory().discard(ctx, str(entry_id)))

    return router


def create_diary_admin_router(*, diary_factory: Callable[[], DiaryService], require_clinician: Callable[..., Any]) -> APIRouter:
    router = make_router(tier="org", guard=require_clinician, prefix=PORTAL_ADMIN_PREFIX, tags=["portal-admin"])

    @router.get("/clients/{client_id}/diary", name="portal_admin_diary")
    def read_route(client_id: UUID, response: Response, auth: Any = Depends(require_clinician)) -> dict:
        org_id, uid = staff_of(auth)
        found = diary_factory().read_by_staff(org_id, str(client_id), actor=uid)
        response.headers["Cache-Control"] = "no-store"
        return success_response(StaffDiary(**found).model_dump(mode="json"))

    return router


__all__ = ["DIARY_ROUTES", "EntryInput", "create_diary_admin_router", "create_diary_router"]
