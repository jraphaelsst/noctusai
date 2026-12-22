"""The client's own HTTP surface (`/api/portal`), mounted ONLY on the portal app.

    POST /invites/inspect [public]        {token} -> {status: "valido"}      (every bad link: 404 CONVITE_INVALIDO)
    POST /invites/claim   [login]         {token} -> {status: "aguardando_confirmacao"} · 409 REAUTENTICAR
    POST /logout          [login]         -> 204, ends this session
    GET  /me              [link]          -> {status} until the staff confirm, then Me
    GET · POST /consent   [confirmed]
    PATCH /me · PUT · DELETE /me/photo      [patient] -> Me
    POST  /me/closure-request               [patient] -> 204, asks the staff to close the account
    GET   /sessions · /reschedule/slots?session_id= · /reschedule                [patient]
    POST  /reschedule · /reschedule/{id}/accept · /reply · /cancel               [patient] -> Request

No route takes a client or org id: both come from the caller's account (`PatientContext`). Handlers are plain `def`
(blocking IO), so FastAPI runs them in its threadpool.
"""
from __future__ import annotations

from typing import Any, Callable, Mapping, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, File, Request, Response, UploadFile

from noctusai_lib.api.access_tiers import make_router
from noctusai_lib.domain._organ_common.ratelimit import RateLimit, apply_rate_limit
from noctusai_lib.primitives.responses import success_response

from .config import ClientPortalConfig
from .deps import PatientGates
from .schemas import Consent, ConsentBody, EmptyBody, Me, MePending, Offer, PortalSessions, ProfilePatch, RescheduleAsk, RescheduleRequest, TokenBody, Wish
from .reschedule import RescheduleService
from .service import ATIVA, ClientPortalService, PatientContext, PortalIdentity
from .sql import PHOTO_MAX_BYTES

PORTAL_PREFIX = "/api/portal"
#: (method, path) of this router set, for the app's boot-time allowlist
IDENTITY_ROUTES = (
    ("POST", f"{PORTAL_PREFIX}/invites/inspect"), ("POST", f"{PORTAL_PREFIX}/invites/claim"), ("POST", f"{PORTAL_PREFIX}/logout"),
    ("GET", f"{PORTAL_PREFIX}/me"), ("GET", f"{PORTAL_PREFIX}/consent"), ("POST", f"{PORTAL_PREFIX}/consent"),
)


PROFILE_ROUTES = (
    ("PATCH", f"{PORTAL_PREFIX}/me"), ("PUT", f"{PORTAL_PREFIX}/me/photo"), ("DELETE", f"{PORTAL_PREFIX}/me/photo"),
    ("POST", f"{PORTAL_PREFIX}/me/closure-request"),
)
#: the photo route's request cap, for `create_product_app(max_body_path_overrides=)`: the file plus its multipart envelope
PROFILE_BODY_LIMITS = {f"{PORTAL_PREFIX}/me/photo": PHOTO_MAX_BYTES + 64 * 1024}


SESSION_ROUTES = (
    ("GET", f"{PORTAL_PREFIX}/sessions"), ("GET", f"{PORTAL_PREFIX}/reschedule/slots"), ("GET", f"{PORTAL_PREFIX}/reschedule"),
    ("POST", f"{PORTAL_PREFIX}/reschedule"), ("POST", f"{PORTAL_PREFIX}/reschedule/{{request_id}}/accept"),
    ("POST", f"{PORTAL_PREFIX}/reschedule/{{request_id}}/reply"), ("POST", f"{PORTAL_PREFIX}/reschedule/{{request_id}}/cancel"),
)


def present_me(service: ClientPortalService, ctx: PatientContext, *, clinic_name: str) -> dict:
    if ctx.account["status"] != ATIVA:
        return MePending(status=ctx.account["status"]).model_dump(mode="json")
    row = service.client_row(ctx.org_id, ctx.client_id)
    birth = row.get("birth_date")
    return Me(
        status=ATIVA, name=row["name"], email=ctx.email, phone=row.get("phone"), birth_date=str(birth)[:10] if birth else None,
        photo_url=service.photo_url(ctx), consent_pending=service.accepted_at(ctx) is None,
        closure_requested_at=service.closure_asked_at(ctx.account), clinic_name=clinic_name,
    ).model_dump(mode="json")


def create_portal_identity_routers(
    *, gates: PatientGates, service_factory: Callable[[], ClientPortalService], config: ClientPortalConfig, clinic_name: str,
    rate_limit: Optional[RateLimit] = None, forget_token: Callable[[str], Any] = lambda token: None,
) -> list[APIRouter]:
    """`forget_token(token)`: drop the validator's cached verdict of a token whose session just ended."""
    portal_identity, require_portal_link, require_patient_link = gates.portal_identity, gates.require_portal_link, gates.require_patient_link
    prefix = PORTAL_PREFIX

    invites = make_router(tier="public", reason="the invite link is its own authorization; answers valid / invalid only",
                          category="token-link", prefix=f"{prefix}/invites", tags=["portal"])

    # The token travels in the BODY (never a path, which every access log keeps); `service.inspect_invite` resolves it
    # through `resolve_token_link`. Rate limited below.
    def inspect_route(request: Request, body: TokenBody) -> dict:
        return success_response(service_factory().inspect_invite(body.token))

    invites.add_api_route("/inspect", apply_rate_limit(rate_limit, config.invite_rate_limit, inspect_route), methods=["POST"],
                          name="portal_invite_inspect")

    login = make_router(tier="org", guard=portal_identity, prefix=prefix, tags=["portal"])

    def claim_route(request: Request, body: TokenBody, who: PortalIdentity = Depends(portal_identity)) -> dict:
        service = service_factory()
        return success_response(present_me(service, service.claim(who, body.token), clinic_name=clinic_name))

    login.add_api_route("/invites/claim", apply_rate_limit(rate_limit, config.invite_rate_limit, claim_route), methods=["POST"],
                        name="portal_invite_claim")

    @login.post("/logout", status_code=204, name="portal_logout")
    def logout_route(body: Optional[EmptyBody] = None, who: PortalIdentity = Depends(portal_identity)) -> Response:
        service_factory().auth.sign_out(who.token, scope="local")
        forget_token(who.token)
        return Response(status_code=204, headers={"Clear-Site-Data": '"cache", "cookies", "storage"'})

    waiting = make_router(tier="org", guard=require_portal_link, prefix=prefix, tags=["portal"])

    @waiting.get("/me", name="portal_me")
    def me_route(ctx: PatientContext = Depends(require_portal_link)) -> dict:
        service = service_factory()
        service.touch(ctx)
        return success_response(present_me(service, ctx, clinic_name=clinic_name))

    linked = make_router(tier="org", guard=require_patient_link, prefix=prefix, tags=["portal"])

    @linked.get("/consent", name="portal_consent")
    def consent_route(ctx: PatientContext = Depends(require_patient_link)) -> dict:
        return success_response(Consent(**service_factory().consent(ctx)).model_dump(mode="json"))

    @linked.post("/consent", name="portal_consent_accept")
    def consent_accept_route(body: ConsentBody, ctx: PatientContext = Depends(require_patient_link)) -> dict:
        service = service_factory()
        service.accept_terms(ctx, body.version)
        return success_response(present_me(service, ctx, clinic_name=clinic_name))

    return [invites, login, waiting, linked]


def create_portal_profile_router(
    *, gates: PatientGates, service_factory: Callable[[], ClientPortalService], config: ClientPortalConfig, clinic_name: str,
    rate_limit: Optional[RateLimit] = None,
) -> APIRouter:
    require_patient = gates.require_patient
    router = make_router(tier="org", guard=require_patient, prefix=f"{PORTAL_PREFIX}/me", tags=["portal"])

    @router.patch("", name="portal_me_update")
    def update_route(body: ProfilePatch, ctx: PatientContext = Depends(require_patient)) -> dict:
        service = service_factory()
        service.update_profile(ctx, body.model_dump(exclude_unset=True))
        return success_response(present_me(service, ctx, clinic_name=clinic_name))

    def photo_route(request: Request, file: UploadFile = File(...), ctx: PatientContext = Depends(require_patient)) -> dict:
        service = service_factory()
        # One byte past the limit is enough to refuse it; the route's body cap already stopped anything larger.
        ctx = service.set_photo(ctx, file.file.read(PHOTO_MAX_BYTES + 1))
        return success_response(present_me(service, ctx, clinic_name=clinic_name))

    router.add_api_route("/photo", apply_rate_limit(rate_limit, config.write_rate_limit, photo_route), methods=["PUT"], name="portal_photo_set")

    @router.delete("/photo", name="portal_photo_remove")
    def photo_remove_route(ctx: PatientContext = Depends(require_patient)) -> dict:
        service = service_factory()
        return success_response(present_me(service, service.set_photo(ctx, None), clinic_name=clinic_name))

    @router.post("/closure-request", status_code=204, name="portal_closure_ask")
    def closure_route(body: EmptyBody, ctx: PatientContext = Depends(require_patient)) -> Response:
        service_factory().ask_closure(ctx)
        return Response(status_code=204)

    return router


def create_portal_sessions_router(
    *, gates: PatientGates, reschedule_factory: Callable[[], RescheduleService], config: ClientPortalConfig,
    entries_of: Callable[[PatientContext], Mapping[str, int]] = lambda ctx: {}, rate_limit: Optional[RateLimit] = None,
) -> APIRouter:
    """`entries_of(ctx)`: `{session_id: how many diary entries}` of a product that has a diary."""
    require_patient = gates.require_patient
    router = make_router(tier="org", guard=require_patient, prefix=PORTAL_PREFIX, tags=["portal"])

    def _request(row: dict) -> dict:
        return success_response(RescheduleRequest(**row).model_dump())

    @router.get("/sessions", name="portal_sessions")
    def sessions_route(ctx: PatientContext = Depends(require_patient)) -> dict:
        return success_response(PortalSessions(**reschedule_factory().sessions(ctx, entries_of(ctx))).model_dump())

    @router.get("/reschedule/slots", name="portal_reschedule_slots")
    def slots_route(session_id: UUID, ctx: PatientContext = Depends(require_patient)) -> dict:
        return success_response([Offer(**s).model_dump() for s in reschedule_factory().slots(ctx, str(session_id))])

    @router.get("/reschedule", name="portal_reschedule_list")
    def list_route(ctx: PatientContext = Depends(require_patient)) -> dict:
        return success_response([RescheduleRequest(**r).model_dump() for r in reschedule_factory().own(ctx)])

    def ask_route(request: Request, body: RescheduleAsk, ctx: PatientContext = Depends(require_patient)) -> dict:
        return _request(reschedule_factory().ask(ctx, str(body.session_id), starts_at=body.starts_at, preference=body.preference_text))

    def reply_route(request: Request, request_id: UUID, body: Wish, ctx: PatientContext = Depends(require_patient)) -> dict:
        return _request(reschedule_factory().reply(ctx, str(request_id), starts_at=body.starts_at, preference=body.preference_text))

    def accept_route(request: Request, request_id: UUID, body: EmptyBody, ctx: PatientContext = Depends(require_patient)) -> dict:
        return _request(reschedule_factory().accept(ctx, str(request_id)))

    def cancel_route(request: Request, request_id: UUID, body: EmptyBody, ctx: PatientContext = Depends(require_patient)) -> dict:
        return _request(reschedule_factory().cancel(ctx, str(request_id)))

    for path, route, status, name in (
        ("/reschedule", ask_route, 201, "portal_reschedule_ask"), ("/reschedule/{request_id}/reply", reply_route, 200, "portal_reschedule_reply"),
        ("/reschedule/{request_id}/accept", accept_route, 200, "portal_reschedule_accept"),
        ("/reschedule/{request_id}/cancel", cancel_route, 200, "portal_reschedule_cancel"),
    ):
        router.add_api_route(path, apply_rate_limit(rate_limit, config.write_rate_limit, route), methods=["POST"], status_code=status, name=name)
    return router


__all__ = [
    "IDENTITY_ROUTES", "PORTAL_PREFIX", "PROFILE_BODY_LIMITS", "PROFILE_ROUTES", "SESSION_ROUTES", "create_portal_identity_routers",
    "create_portal_profile_router", "create_portal_sessions_router", "present_me",
]
