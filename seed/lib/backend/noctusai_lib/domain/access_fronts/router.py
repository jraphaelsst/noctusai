"""Access-fronts HTTP surface -- `make_access_fronts_router(...)` at `/api/frentes` (access tier `org`, service-role store) and
`make_require_front(...)`, the per-route gate.

    GET    /me                                     {modo, frentes:[{key,label,nivel}], is_admin}     (any org member / agent)
    GET    /catalogo · PUT /catalogo/{key}          the org's fronts (label / ativo)                  (org owner/admin)
    GET    /perfis · POST /perfis                   profiles with their fronts                        (org owner/admin)
    PUT    /perfis/{key}/frentes/{front} · DELETE   grant (nivel read|write) / revoke                 (org owner/admin)
    GET    /principais · PUT|DELETE /principais/{kind}/{id}   bind a user / agent to ONE profile      (org owner/admin)
    GET    /config · PUT /config                    the org's mode (desligado | observar | aplicar)   (org owner/admin)
    GET    /eventos                                 the access model's history                        (org owner/admin)

`auth_dependency` yields `(user, token, org_id)` + `.is_admin` (`make_organ_auth`); unauthenticated is a strict 401 there and
`make_router(tier="org", guard=auth_dependency)` makes it router-level. `resolve_principal(auth) -> Principal | None` is the
host's seam that says WHO the caller is (a user by id, or an agent by the agent_key its token carries); None = an authenticated
caller with no identity, which `require_front` refuses (403) and `/me` answers with no fronts.
"""
from __future__ import annotations

from typing import Any, Callable, Literal, Optional, Sequence

from fastapi import Depends, Path, Query, Response

from noctusai_lib.api.access_tiers import make_router
from noctusai_lib.primitives.responses import success_response

from .decision import Decision
from .errors import FRENTE_NEGADA, AccessFrontsError
from .schemas import ConfigBody, FrontPatch, GrantBody, PrincipalBody, ProfileBody
from .service import MAX_EVENTS, AccessFrontsService
from .types import KEY_PATTERN, NIVEIS, PRINCIPAL_ID_MAX, FrontSpec, Principal, is_key

PrincipalResolver = Callable[[Any], Optional[Principal]]


def _org(auth: Any) -> str:
    return str(auth[2])


def make_access_fronts_router(
    auth_dependency: Callable[..., Any],
    admin_dependency: Callable[..., Any],
    *,
    get_service: Callable[[], AccessFrontsService],
    resolve_principal: PrincipalResolver,
    prefix: str = "/api/frentes",
    tags: Optional[list[str]] = None,
) -> Any:
    router = make_router(tier="org", guard=auth_dependency, prefix=prefix, tags=tags or ["frentes"])

    def require_admin(auth: Any = Depends(admin_dependency)) -> tuple[AccessFrontsService, str, Optional[Principal]]:
        """Org owner/admin of the SELECTED org (403 otherwise, from `admin_dependency`)."""
        return get_service(), _org(auth), resolve_principal(auth)

    @router.get("/me", name="frentes_me")
    def me_route(auth: Any = Depends(auth_dependency)) -> dict:
        return success_response(get_service().me(_org(auth), resolve_principal(auth)))

    # -- catalog -------------------------------------------------------------------------------------------------------
    @router.get("/catalogo", name="frentes_catalogo")
    def catalog_route(c=Depends(require_admin)) -> dict:
        svc, org, actor = c
        return success_response(svc.seed_catalog(org, actor=actor))

    @router.put("/catalogo/{key}", name="frentes_catalogo_put")
    def catalog_put(body: FrontPatch, key: str = Path(..., pattern=KEY_PATTERN), c=Depends(require_admin)) -> dict:
        svc, org, actor = c
        return success_response(svc.update_front(org, key, label=body.label, ativo=body.ativo, actor=actor))

    # -- profiles ------------------------------------------------------------------------------------------------------
    @router.get("/perfis", name="frentes_perfis")
    def profiles_route(c=Depends(require_admin)) -> dict:
        svc, org, _actor = c
        return success_response(svc.list_profiles(org))

    @router.post("/perfis", status_code=201, name="frentes_perfil_create")
    def profile_create(body: ProfileBody, c=Depends(require_admin)) -> dict:
        svc, org, actor = c
        return success_response(svc.create_profile(org, body.key, body.label, actor=actor))

    @router.put("/perfis/{key}/frentes/{front_key}", name="frentes_conceder")
    def grant_route(body: GrantBody, key: str = Path(..., pattern=KEY_PATTERN), front_key: str = Path(..., pattern=KEY_PATTERN),
                    c=Depends(require_admin)) -> dict:
        svc, org, actor = c
        return success_response(svc.grant(org, key, front_key, body.nivel, actor=actor))

    @router.delete("/perfis/{key}/frentes/{front_key}", status_code=204, name="frentes_revogar")
    def revoke_route(key: str = Path(..., pattern=KEY_PATTERN), front_key: str = Path(..., pattern=KEY_PATTERN),
                     c=Depends(require_admin)) -> Response:
        svc, org, actor = c
        svc.revoke(org, key, front_key, actor=actor)
        return Response(status_code=204)

    # -- principals ----------------------------------------------------------------------------------------------------
    @router.get("/principais", name="frentes_principais")
    def principals_route(c=Depends(require_admin)) -> dict:
        svc, org, _actor = c
        return success_response(svc.list_principals(org))

    @router.put("/principais/{kind}/{principal_id}", name="frentes_vincular")
    def link_route(body: PrincipalBody, kind: Literal["user", "agent"],
                   principal_id: str = Path(..., min_length=1, max_length=PRINCIPAL_ID_MAX), c=Depends(require_admin)) -> dict:
        svc, org, actor = c
        return success_response(svc.link_principal(org, Principal(kind, principal_id), body.profile_key, actor=actor))

    @router.delete("/principais/{kind}/{principal_id}", status_code=204, name="frentes_desvincular")
    def unlink_route(kind: Literal["user", "agent"], principal_id: str = Path(..., min_length=1, max_length=PRINCIPAL_ID_MAX),
                     c=Depends(require_admin)) -> Response:
        svc, org, actor = c
        svc.unlink_principal(org, Principal(kind, principal_id), actor=actor)
        return Response(status_code=204)

    # -- mode + history ------------------------------------------------------------------------------------------------
    @router.get("/config", name="frentes_config")
    def config_route(c=Depends(require_admin)) -> dict:
        svc, org, _actor = c
        return success_response({"modo": svc.get_modo(org)})

    @router.put("/config", name="frentes_config_put")
    def config_put(body: ConfigBody, c=Depends(require_admin)) -> dict:
        svc, org, actor = c
        return success_response({"modo": svc.set_modo(org, body.modo, actor=actor)})

    @router.get("/eventos", name="frentes_eventos")
    def events_route(limit: int = Query(100, ge=1, le=MAX_EVENTS), offset: int = Query(0, ge=0, le=100000),
                     c=Depends(require_admin)) -> dict:
        svc, org, _actor = c
        return success_response(svc.events(org, limit=limit, offset=offset))

    return router


def make_require_front(
    auth_dependency: Callable[..., Any],
    *,
    get_service: Callable[[], AccessFrontsService],
    resolve_principal: PrincipalResolver,
    catalog: Sequence[FrontSpec] = (),
) -> Callable[..., Callable[..., Any]]:
    """`require_front(front, nivel="read")` -> a FastAPI dependency: 401 (strict, from `auth_dependency`) without credentials,
    403 `frente_negada` when the decision refuses, else the :class:`Decision`. The front must be in the host's catalog (checked at
    mount time: a typo is an import error, never a route that silently answers 403 forever)."""
    keys = {spec.key for spec in catalog}

    def require_front(front: str, nivel: str = "read") -> Callable[..., Any]:
        if not is_key(front) or (keys and front not in keys):
            raise ValueError(f"require_front: front {front!r} is not in the catalog {sorted(keys)}")
        if nivel not in NIVEIS:
            raise ValueError(f"require_front: nivel must be one of {NIVEIS}, got {nivel!r}")

        def dependency(auth: Any = Depends(auth_dependency)) -> Decision:
            decision = get_service().check(_org(auth), resolve_principal(auth), front, nivel)
            if not decision.permitido:
                raise AccessFrontsError(FRENTE_NEGADA, "Você não tem acesso a esta frente.", 403,
                                        details={"frente": front, "nivel": nivel, "motivo": decision.motivo})
            return decision

        dependency.__name__ = f"require_front_{front}_{nivel}"
        return dependency

    return require_front


__all__ = ["PrincipalResolver", "make_access_fronts_router", "make_require_front"]
