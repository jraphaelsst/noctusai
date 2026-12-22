"""The portal's FastAPI gates.

    portal_identity       valid login, younger than `session_max_days` (401 otherwise) -- ONLY claim and logout, which have
                          no client yet: it says who signed in, never that she may see anything
    require_portal_link   + a link, confirmed or still waiting (403 SEM_VINCULO) -- `GET /me` only
    require_patient_link  + confirmed (403 AGUARDANDO_CONFIRMACAO) -- `/consent`
    require_patient       + the current consent (403 TERMO_PENDENTE) -- everything else
    require_clinician     staff side: a by-name grant to read what clients write (403 SOMENTE_TERAPEUTA)

The patient gates are built over the UNGATED token validator: a client belongs to no org, so the org licence gate would
refuse her; what authorizes her is the account row, read on every request.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Iterable

from fastapi import Depends, HTTPException, Request

from noctusai_lib.api.auth._blocking import run_blocking
from noctusai_lib.api.auth.effective_org import acting_header_of, resolve_effective_org_for_request
from noctusai_lib.api.auth.mfa.aal import read_sign_in
from noctusai_lib.domain.leads.store import as_dt

from .errors import somente_terapeuta
from .service import ClientPortalService, PatientContext, PortalIdentity


def _provider(method: Any, providers: tuple[str, ...]) -> Any:
    """The identity a sign-in method used. Two social identities are indistinguishable from the token: None."""
    if method != "oauth":
        return "email" if method else None
    social = [p for p in providers if p != "email"]
    return social[0] if len(social) == 1 else None


def identity_of(user: Any, token: str) -> tuple[PortalIdentity, Any]:
    """`(identity, signed_in_at)` of a login the auth provider just validated. `user_metadata` (user-writable) is never read."""
    method, epoch = read_sign_in(token, user_id=user.id)
    providers = tuple(sorted({str(p) for p in (getattr(i, "provider", None) for i in getattr(user, "identities", None) or []) if p}))
    who = PortalIdentity(
        user_id=str(user.id), email=getattr(user, "email", None), email_confirmed=bool(getattr(user, "email_confirmed_at", None)),
        created_at=as_dt(getattr(user, "created_at", None)), provider=_provider(method, providers), method=method, providers=providers, token=token,
    )
    return who, (datetime.fromtimestamp(epoch, timezone.utc) if epoch else None)


@dataclass(frozen=True)
class PatientGates:
    portal_identity: Callable[..., Any]
    require_portal_link: Callable[..., Any]
    require_patient_link: Callable[..., Any]
    require_patient: Callable[..., Any]


def make_require_patient(get_current_user_ungated: Callable[..., Any], service_factory: Callable[[], ClientPortalService]) -> PatientGates:
    async def portal_identity(auth: Any = Depends(get_current_user_ungated)) -> PortalIdentity:
        who, signed_in = identity_of(auth[0], auth[1])
        service = service_factory()
        # A refresh keeps the sign-in instant, so this bounds a forgotten session on a shared phone. Unknown = too old.
        if signed_in is None or (service.now() - signed_in).days >= service.config.session_max_days:
            raise HTTPException(status_code=401, detail="Sessão expirada. Entre de novo.")
        return who

    async def require_portal_link(who: PortalIdentity = Depends(portal_identity)) -> PatientContext:
        return await run_blocking(lambda: service_factory().context_for(who, consent=False, pending=True))

    async def require_patient_link(who: PortalIdentity = Depends(portal_identity)) -> PatientContext:
        return await run_blocking(lambda: service_factory().context_for(who, consent=False))

    async def require_patient(who: PortalIdentity = Depends(portal_identity)) -> PatientContext:
        return await run_blocking(lambda: service_factory().context_for(who))

    return PatientGates(portal_identity, require_portal_link, require_patient_link, require_patient)


def make_require_clinician(
    get_current_user_org: Callable[..., Any], get_core_client: Callable[[], Any], service_factory: Callable[[], ClientPortalService],
) -> Callable[..., Any]:
    """A staff member with her OWN grant, in her own org. An admin role alone, and platform support acting through the org
    picker, are refused: what a client writes is read by her therapist, by name."""

    def _check(request: Request, auth: Any) -> Any:
        user, token, org_id = auth
        refuse_acting(request, user, token, org_id, get_core_client)
        service_factory().require_clinician(str(org_id), str(getattr(user, "id", "") or "") or None)
        return auth

    async def require_clinician(request: Request, auth: Any = Depends(get_current_user_org)) -> Any:
        return await run_blocking(_check, request, auth)

    return require_clinician


def make_own_org_admin(admin_dependency: Callable[..., Any], get_core_client: Callable[[], Any]) -> Callable[..., Any]:
    """An org admin who is not platform support acting there: the only one who may say who reads."""

    async def require_own_org_admin(request: Request, auth: Any = Depends(admin_dependency)) -> Any:
        await run_blocking(refuse_acting, request, auth[0], auth[1], auth[2], get_core_client)
        return auth

    return require_own_org_admin


def refuse_acting(request: Any, user: Any, token: Any, org_id: Any, get_core_client: Callable[[], Any]) -> None:
    eff = resolve_effective_org_for_request(get_core_client(), getattr(user, "id", None), token=token, acting_header=acting_header_of(request))
    if eff is None or eff.acting or str(eff.org_id) != str(org_id):
        raise somente_terapeuta()


class PortalHeadersMiddleware:
    """Response headers of an app that shows health data on a phone somebody else may pick up (pure ASGI, outermost).

    * `Cache-Control: no-store` on EVERY response under `prefix`, refusals included;
    * the ENFORCED Content-Security-Policy and `Referrer-Policy: no-referrer` on everything (replacing the platform's
      report-only policy)."""

    def __init__(self, app: Any, *, prefix: str, csp: str) -> None:
        self.app = app
        self.prefix = prefix.rstrip("/")
        self.csp = csp.encode("latin-1")

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        path = scope.get("path", "")
        ours = {b"content-security-policy": self.csp, b"referrer-policy": b"no-referrer"}
        if path == self.prefix or path.startswith(self.prefix + "/"):
            ours[b"cache-control"] = b"no-store"
        dropped = {*ours, b"content-security-policy-report-only"}

        async def _send(message: Any) -> None:
            if message["type"] == "http.response.start":
                kept = [(k, v) for k, v in message.get("headers", []) if k.lower() not in dropped]
                message = {**message, "headers": [*kept, *ours.items()]}
            await send(message)

        await self.app(scope, receive, _send)


def assert_exact_routes(app: Any, allowed: Iterable[tuple[str, str]]) -> None:
    """Refuse to boot an app whose (method, path) table is not EXACTLY `allowed`. A router somebody adds, or one a factory
    starts adding by itself, must be a decision here and never a side effect."""
    from fastapi.routing import APIRoute
    from starlette.routing import Mount

    table: set[tuple[str, str]] = set()
    for route in app.routes:
        if isinstance(route, APIRoute):
            table |= {(m, route.path) for m in route.methods}
        elif isinstance(route, Mount):
            table.add(("MOUNT", route.path or "/"))
        else:
            table |= {(m, route.path) for m in (getattr(route, "methods", None) or {"?"}) if m != "HEAD"}
    allowed = set(allowed)
    if table != allowed:
        raise RuntimeError(f"route table differs from the allowlist: unexpected {sorted(table - allowed)}, missing {sorted(allowed - table)}")


__all__ = [
    "PatientGates", "PortalHeadersMiddleware", "assert_exact_routes", "identity_of", "make_own_org_admin", "make_require_clinician",
    "make_require_patient",
]
