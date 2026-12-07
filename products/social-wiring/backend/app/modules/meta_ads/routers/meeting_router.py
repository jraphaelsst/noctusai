"""Weekly One x Senseys meeting -- router (roadmap meta-ads-intelligence, F1-C2; contract:
``products/social-wiring/projects/meta-ads-meeting-brief-CONTRACT.md``).

Prefix ``/api/meta/ads/meetings``. EVERY route is tier ``org``: an admin of the selected org, or the platform service key naming
``org_id`` (``require_org_admin_or_platform_service``, the gate the sibling Ads reports use). Nothing is public: Senseys has no
page access, it only receives the TEXT exports (``agenda.txt`` / ``recap.txt``). The brief reads STORED data only (no Graph call).
Free text a person types (a decision's ``text``) is theirs to keep free of lead data; the numbers here never carry any.
"""
from __future__ import annotations

from datetime import date
from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import PlainTextResponse
from pydantic import Field

from noctusai_lib.api import StrictHttpModel
from noctusai_lib.api.access_tiers import access_tier

from app.dependencies import AuthContext, get_admin_client, get_auth_context, require_org_admin_or_platform_service
from app.modules.meta_ads.services.meeting_brief_service import WeekError
from app.modules.meta_ads.services.meeting_config import ConfigError
from app.modules.meta_ads.services.meeting_service import NOTE_MAX, MeetingService

router = APIRouter(prefix="/api/meta/ads/meetings", tags=["meta-ads-meetings"])

_TIER_REASON = (
    "an org's own ad data and decisions: admin of the selected org, or the platform service key naming org_id "
    "(require_org_admin_or_platform_service); the agency gets text exports only, no page access"
)
_TEXT = "text/plain; charset=utf-8"


def get_meeting_service() -> MeetingService:
    """Seam (Class-B): the meeting service over the admin client (stored data only)."""
    return MeetingService(admin_supabase=get_admin_client())


def _actor(ctx: AuthContext) -> UUID | None:
    return ctx.user_id if ctx.caller_kind == "user" else None


def _week(call: Any) -> Any:
    try:
        return call()
    except WeekError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=exc.public) from exc  # detail-safe: author-written validation text (date/weekday or field name), no infra text


# ─── request bodies ──────────────────────────────────────────────────────


class ParticipantIn(StrictHttpModel):
    role: str = Field(min_length=1, max_length=40)
    party: Literal["senseys", "one", "ambos"] | None = None


class OpenMeetingIn(StrictHttpModel):
    week_start: date
    participants: list[ParticipantIn] = Field(default_factory=list, max_length=20)


class DecisionIn(StrictHttpModel):
    kind: str = Field(min_length=1, max_length=40)
    reason_code: str = Field(min_length=1, max_length=40)
    owner_party: Literal["senseys", "one", "ambos"]
    owner_role: str | None = Field(default=None, max_length=40)
    property_code: str | None = Field(default=None, max_length=20)
    group_id: str | None = Field(default=None, max_length=64)
    due_on: date | None = None
    text: str | None = Field(default=None, max_length=NOTE_MAX)
    trigger_metric: str | None = Field(default=None, max_length=40)


class OutcomeIn(StrictHttpModel):
    outcome: Literal["done", "not_done", "cancelled"]
    note: str | None = Field(default=None, max_length=NOTE_MAX)


class FeedbackIn(StrictHttpModel):
    property_code: str = Field(min_length=1, max_length=20)
    quality: Literal["bom", "misto", "ruim"]
    reason: str = Field(min_length=1, max_length=40)


class ConfigIn(StrictHttpModel):
    overrides: dict[str, Any]


# ─── read ────────────────────────────────────────────────────────────────


@router.get("/brief")
@access_tier("org", reason=_TIER_REASON)
def get_brief(
    week_start: date = Query(..., description="Friday that starts the week (YYYY-MM-DD)"),
    org_id: UUID = Depends(require_org_admin_or_platform_service),
    service: MeetingService = Depends(get_meeting_service),
) -> dict[str, Any]:
    """The week's brief from STORED data (frozen snapshot when the meeting was opened)."""
    return _week(lambda: service.brief(org_id=org_id, week_start=week_start))


@router.get("/config")
@access_tier("org", reason=_TIER_REASON)
def get_config(
    org_id: UUID = Depends(require_org_admin_or_platform_service),
    service: MeetingService = Depends(get_meeting_service),
) -> dict[str, Any]:
    cfg, version = service.brief_service.config_for(org_id)
    return {"version": version, "fingerprint": cfg.fingerprint(), "thresholds": cfg.to_dict()}


@router.put("/config")
@access_tier("org", reason=_TIER_REASON)
def put_config(
    body: ConfigIn,
    org_id: UUID = Depends(require_org_admin_or_platform_service),
    ctx: AuthContext = Depends(get_auth_context),
    service: MeetingService = Depends(get_meeting_service),
) -> dict[str, Any]:
    """Append the next config version (append-only; the latest wins). Unknown / invalid field -> 422."""
    try:
        cfg, version = service.brief_service._config_store.append(org_id, body.overrides, created_by=_actor(ctx))
    except ConfigError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=exc.public) from exc  # detail-safe: author-written validation text (date/weekday or field name), no infra text
    return {"version": version, "fingerprint": cfg.fingerprint(), "thresholds": cfg.to_dict()}


@router.get("/agenda.txt", response_class=PlainTextResponse)
@access_tier("org", reason=_TIER_REASON)
def get_agenda(
    week_start: date = Query(..., description="Friday that starts the week (YYYY-MM-DD)"),
    org_id: UUID = Depends(require_org_admin_or_platform_service),
    service: MeetingService = Depends(get_meeting_service),
) -> PlainTextResponse:
    """The agenda as plain text (alerts + pending decisions) -- what Senseys receives before the meeting."""
    return PlainTextResponse(_week(lambda: service.agenda_text(org_id=org_id, week_start=week_start)), media_type=_TEXT)


@router.get("")
@access_tier("org", reason=_TIER_REASON)
def list_meetings(
    limit: int = Query(30, ge=1, le=100),
    org_id: UUID = Depends(require_org_admin_or_platform_service),
    service: MeetingService = Depends(get_meeting_service),
) -> dict[str, Any]:
    return {"data": service.list_meetings(org_id=org_id, limit=limit)}


@router.get("/{meeting_id}")
@access_tier("org", reason=_TIER_REASON)
def get_meeting(
    meeting_id: UUID,
    org_id: UUID = Depends(require_org_admin_or_platform_service),
    service: MeetingService = Depends(get_meeting_service),
) -> dict[str, Any]:
    return service.meeting(org_id=org_id, meeting_id=str(meeting_id))


@router.get("/{meeting_id}/recap.txt", response_class=PlainTextResponse)
@access_tier("org", reason=_TIER_REASON)
def get_recap(
    meeting_id: UUID,
    org_id: UUID = Depends(require_org_admin_or_platform_service),
    service: MeetingService = Depends(get_meeting_service),
) -> PlainTextResponse:
    """The "pingos nos is" as plain text: composition per group + the meeting's decisions."""
    return PlainTextResponse(service.recap_text(org_id=org_id, meeting_id=str(meeting_id)), media_type=_TEXT)


# ─── write ───────────────────────────────────────────────────────────────


@router.post("", status_code=status.HTTP_201_CREATED)
@access_tier("org", reason=_TIER_REASON)
def open_meeting(
    body: OpenMeetingIn,
    org_id: UUID = Depends(require_org_admin_or_platform_service),
    ctx: AuthContext = Depends(get_auth_context),
    service: MeetingService = Depends(get_meeting_service),
) -> dict[str, Any]:
    """Open the week's meeting: freezes the brief, grades due decisions, flags overdue ones. One per (org, week): 409 after."""
    return _week(lambda: service.open_meeting(
        org_id=org_id, week_start=body.week_start, participants=[p.model_dump() for p in body.participants], actor_id=_actor(ctx)))


@router.post("/{meeting_id}/close")
@access_tier("org", reason=_TIER_REASON)
def close_meeting(
    meeting_id: UUID,
    org_id: UUID = Depends(require_org_admin_or_platform_service),
    ctx: AuthContext = Depends(get_auth_context),
    service: MeetingService = Depends(get_meeting_service),
) -> dict[str, Any]:
    """Close the meeting (who + when recorded). While closed, new decisions and feedback are 409 ``reuniao_encerrada``;
    grading the outcome of past decisions stays open. Closing a closed meeting is 409 ``reuniao_ja_encerrada``."""
    return service.close_meeting(org_id=org_id, meeting_id=str(meeting_id), actor_id=_actor(ctx))


@router.post("/{meeting_id}/reopen")
@access_tier("org", reason=_TIER_REASON)
def reopen_meeting(
    meeting_id: UUID,
    org_id: UUID = Depends(require_org_admin_or_platform_service),
    ctx: AuthContext = Depends(get_auth_context),
    service: MeetingService = Depends(get_meeting_service),
) -> dict[str, Any]:
    """Reopen a closed meeting (closed by mistake). Reopening an open one is 409 ``reuniao_nao_encerrada``."""
    return service.reopen_meeting(org_id=org_id, meeting_id=str(meeting_id), actor_id=_actor(ctx))


@router.post("/{meeting_id}/decisions", status_code=status.HTTP_201_CREATED)
@access_tier("org", reason=_TIER_REASON)
def record_decision(
    meeting_id: UUID,
    body: DecisionIn,
    org_id: UUID = Depends(require_org_admin_or_platform_service),
    ctx: AuthContext = Depends(get_auth_context),
    service: MeetingService = Depends(get_meeting_service),
) -> dict[str, Any]:
    """Record a decision; its trigger snapshot is captured server-side from the meeting's stored brief."""
    return service.record_decision(org_id=org_id, meeting_id=str(meeting_id), actor_id=_actor(ctx), **body.model_dump())


@router.post("/decisions/{decision_id}/outcome")
@access_tier("org", reason=_TIER_REASON)
def decision_outcome(
    decision_id: UUID,
    body: OutcomeIn,
    org_id: UUID = Depends(require_org_admin_or_platform_service),
    ctx: AuthContext = Depends(get_auth_context),
    service: MeetingService = Depends(get_meeting_service),
) -> dict[str, Any]:
    """Mark a decision done / not done / cancelled (once; a second outcome is 409)."""
    return service.decision_outcome(org_id=org_id, decision_id=str(decision_id), outcome=body.outcome, note=body.note,
                                    actor_id=_actor(ctx))


@router.post("/{meeting_id}/feedback", status_code=status.HTTP_201_CREATED)
@access_tier("org", reason=_TIER_REASON)
def record_feedback(
    meeting_id: UUID,
    body: FeedbackIn,
    org_id: UUID = Depends(require_org_admin_or_platform_service),
    ctx: AuthContext = Depends(get_auth_context),
    service: MeetingService = Depends(get_meeting_service),
) -> dict[str, Any]:
    """One's lead-quality verdict for a property of the week (enum only, append-only; a repeat supersedes)."""
    return service.record_feedback(org_id=org_id, meeting_id=str(meeting_id), actor_id=_actor(ctx), **body.model_dump())


__all__ = ["get_meeting_service", "router"]
