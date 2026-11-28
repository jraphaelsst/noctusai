"""``create_auth_router(deps, settings)`` — the seed cookie-session router.

Promotes the Wave-2 unified auth surface out of the ``social-wiring`` fork
(``products/social-wiring/backend/app/routers/auth.py``) into the seed, per
Slice 1b of ``project-history/roadmaps/erp-httponly-cookie-session-2026-07.md``:

  - ``POST /api/auth/login`` — email/password → Supabase sign-in →
    server-mints opaque session → ``Set-Cookie: nai_session=...``.
  - ``GET /api/auth/me`` — returns the resolved ``AuthContext``
    projection for the current request (cookie only — see
    "Scope" below).
  - ``POST /api/auth/logout`` — revokes the session upstream at GoTrue
    (SEC-4) THEN drops the session row + clears the cookie.
  - ``POST /api/settings/api-tokens`` — mint a new ``pk_*`` automation
    token (trusted-DB owner/admin only). Returns the raw secret ONCE.
  - ``GET /api/settings/api-tokens`` — list the caller's org's tokens.
  - ``DELETE /api/settings/api-tokens/{token_id}`` — soft-revoke a token.

Two sub-routers ship (``/api/auth`` + ``/api/settings/api-tokens``) composed
into the ONE ``APIRouter`` this factory returns, so ``"auth"`` stays a
single entry in ``noctusai_seed.routers._STANDARD_ROUTERS``.

**Decoupling.** This module imports NOTHING from ``app.*`` — every product
using ``standard_routers=["auth", ...]`` gets it via ``deps`` (the seed's
``ProductDependencies``, built once by ``create_product_app``) + the
product's own ``settings`` (``ProductSettings`` — ``supabase_url`` /
``supabase_anon_key`` / ``redis_url`` / ``redis_session_encryption_key`` all live
there already).

**Scope — what this router's OWN ``get_auth_context`` resolves.** The 5
routes above authenticate via the cookie session by default (+ the
seed's ``FakeApiTokenResolver`` for ``pk_*`` bearers when the caller
doesn't supply one). A product with a REAL ``ApiTokenResolver`` and/or
its own legacy-JWT bridge (e.g. a pre-existing ``app.dependencies.
get_auth_context`` composition) passes them through the
``api_token_resolver`` / ``legacy_jwt_resolver`` kwargs below — this is
the seam a consumer wires its real adapters through instead of
inheriting the Fake silently. Products that don't pass anything get the
"pure new-scheme, cookie-only" default this docstring described
originally. Both compositions share the SAME ``SessionStore`` instance
(see ``get_session_store`` below), so a cookie minted by THIS router's
``/login`` is visible to a lookup running through EITHER composition.

SEC-4 (upstream revoke): ``session_revoke.SessionRevoker`` — see
``KB § PATTERNS/backend/seed-fake-real-adapter.md`` for the Protocol+Fake+
Real+factory shape this whole module composes.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Optional
from uuid import UUID, uuid4

from fastapi import APIRouter, Cookie, Depends, Header, HTTPException, Request, Response, status
from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from noctusai_lib.api.auth import _resolve_trusted_membership
from noctusai_lib.api.auth._blocking import run_blocking
from noctusai_lib.api.auth.effective_org import acting_header_of
from noctusai_lib.domain.licensing import enforce_license
from noctusai_lib.primitives.roles import is_customer_role
from noctusai_lib.api.auth.session.session_revoke import jwt_session_id
from noctusai_lib.api.auth.session.cookie import clear_session_cookie, set_session_cookie
from noctusai_lib.api.auth.session import (
    ADMIN_ORG_ROLES,
    ApiTokenResolver,
    AuthContext,
    LegacyJwtResolver,
    MfaRequiredError,
    MintPolicy,
    PLATFORM_TOKEN_ISSUER,
    RESERVED_TOKEN_SCOPES,
    TOKEN_SCOPES,
    TokenScopeAllowList,
    UnknownTokenScopeError,
    SessionRevoker,
    SessionStore,
    build_api_token_row,
    make_api_token_resolver,
    make_get_auth_context,
    make_session_revoker,
    make_session_store,
    mint_token_secret,
    resolve_org_membership,
)
from noctusai_lib.api.access_tiers import access_tier

_API_TOKEN_MAX_EXPIRY_DAYS = 90

logger = logging.getLogger(__name__)

_SESSION_COOKIE = "nai_session"
_SESSION_TTL_SECONDS = 86400  # 24h
_TOKENS_TABLE = "api_tokens"


# ─── Shared session infra — process-local singletons keyed by settings ────
#
# `get_session_store` / `get_session_revoker` are the ONE place a process
# builds these adapters. A product's own auth composition (e.g.
# `app/dependencies.py::_get_session_store`) MUST delegate here rather than
# calling `make_session_store(...)` a second time — for the Redis-backed
# Real adapter two separate Python objects are behaviourally identical (the
# shared Redis IS the state), but for the in-memory Fake (dev without Redis)
# a second instance is a SEPARATE empty dict: a session created by this
# router's `/login` would be invisible to a lookup running against the
# product's own second Fake instance. Centralizing construction here closes
# that hazard by construction instead of by convention.

_session_store: Optional[SessionStore] = None
_session_store_settings_id: Optional[int] = None
_session_revoker: Optional[SessionRevoker] = None
_session_revoker_settings_id: Optional[int] = None


def get_session_store(settings) -> SessionStore:
    """Process-local ``SessionStore`` singleton for ``settings``.

    Redis-backed (SEC-3 encrypted-at-rest) when ``settings.redis_url`` is
    set; the in-memory ``FakeSessionStore`` otherwise (dev / no Redis
    configured). ``require_encryption=True`` unconditionally — refuses to
    build a plaintext-Redis store even if a caller forgets
    ``redis_session_encryption_key`` (fails loudly at boot per SEC-3, matching
    ``make_session_store``'s documented production-wiring recommendation).

    Keyed by ``id(settings)`` (not memoized forever) so per-product test
    suites that construct a fresh ``Settings()`` per test get an isolated
    store instead of leaking session state across tests.
    """
    global _session_store, _session_store_settings_id
    if _session_store is None or _session_store_settings_id != id(settings):
        raw_key = getattr(settings, "redis_session_encryption_key", "") or ""
        encryption_key = raw_key.encode() if raw_key else None
        _session_store = make_session_store(
            redis_url=getattr(settings, "redis_url", None),
            encryption_key=encryption_key,
            require_encryption=True,
        )
        _session_store_settings_id = id(settings)
    return _session_store


def get_session_revoker(settings) -> SessionRevoker:
    """Process-local ``SessionRevoker`` singleton for ``settings`` (SEC-4).

    Real (``SupabaseSessionRevoker``, throwaway-anon-client sign-out) when
    both ``supabase_url`` + ``supabase_anon_key`` are set; the in-memory
    ``FakeSessionRevoker`` otherwise (dev / tests).
    """
    global _session_revoker, _session_revoker_settings_id
    if _session_revoker is None or _session_revoker_settings_id != id(settings):
        _session_revoker = make_session_revoker(
            supabase_url=getattr(settings, "supabase_url", None) or None,
            supabase_anon_key=getattr(settings, "supabase_anon_key", None) or None,
        )
        _session_revoker_settings_id = id(settings)
    return _session_revoker


# ─── Request / response schemas (unchanged shape from the fork) ───────────


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class LoginUserDTO(BaseModel):
    id: str
    email: str | None = None


class LoginOrgDTO(BaseModel):
    id: str
    name: str | None = None


class LoginResponse(BaseModel):
    user: LoginUserDTO
    org: LoginOrgDTO


class MeResponse(BaseModel):
    user: LoginUserDTO | None = None
    org: LoginOrgDTO
    caller_kind: str
    scopes: list[str] = Field(default_factory=list)


class ApiTokenCreateRequest(BaseModel):
    label: str = Field(min_length=1, max_length=120)
    scopes: list[str] = Field(default_factory=list)
    # SEED-1 (contract §B.0): required — a product token with no expiry
    # is the class of finding that motivated this field. Validated
    # against "now + 90 days" in `create_api_token` (a Pydantic Field
    # constraint can't see the current time at declaration time).
    # ``None`` only with ``no_expiry=True`` (an explicit, audited choice —
    # revocation and ``last_used_at`` still apply).
    expires_at: Optional[datetime] = None
    no_expiry: bool = False
    # SEED-1: the automation principal this token acts on behalf of
    # (e.g. an `agents` product agent id) — `None` for an ordinary
    # integration token with no bound principal.
    principal_agent_id: Optional[UUID] = None
    # SEED-1: flags a human's PERSONAL automation token (contract §B.0
    # — needs no `X-Approval-Assertion`, writes attribute to the human
    # via `minted_by`) rather than a control-plane token acting for an
    # agent. Defaults False (an ordinary integration/agent token).
    human_personal: bool = False
    # The non-human principal ("noc-agent") this token belongs to. Needs the
    # product to wire ``service_account_check``; refused (422) otherwise.
    service_account_id: Optional[UUID] = None

    @field_validator("expires_at")
    @classmethod
    def _expires_at_within_90_days(cls, value: Optional[datetime]) -> Optional[datetime]:
        if value is None:
            return value
        limit = datetime.now(timezone.utc) + timedelta(
            days=_API_TOKEN_MAX_EXPIRY_DAYS
        )
        # A naive `value` (no tzinfo) compares unsafely against the
        # aware `limit` — coerce to UTC rather than raise, matching the
        # platform's general laissez-faire treatment of naive
        # timestamps from client JSON.
        compare = value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)
        if compare > limit:
            raise ValueError(
                f"expires_at must be at most {_API_TOKEN_MAX_EXPIRY_DAYS} days "
                "from now"
            )
        return value

    @model_validator(mode="after")
    def _expiry_xor_no_expiry(self) -> "ApiTokenCreateRequest":
        if self.no_expiry == (self.expires_at is not None):
            raise ValueError("set exactly one of expires_at or no_expiry=true")
        return self


class ApiTokenCreatedDTO(BaseModel):
    """Returned ONCE at mint time — caller MUST persist the secret."""

    id: str
    label: str
    token: str  # the raw noc_* secret, shown exactly once
    prefix: str
    scopes: list[str]
    created_at: str
    expires_at: str | None = None
    principal_agent_id: str | None = None
    human_personal: bool = False
    service_account_id: str | None = None


class TokenScopesDTO(BaseModel):
    """The server-side scope allow-list a mint UI offers as choices."""

    scopes: list[str]
    strict: bool


class ApiTokenListItem(BaseModel):
    id: str
    label: str
    prefix: str
    scopes: list[str]
    created_at: str
    last_used_at: str | None = None
    revoked_at: str | None = None
    expires_at: str | None = None
    # Only products that opt into service accounts (``service_account_check``)
    # select this column; ``None`` everywhere else.
    service_account_id: str | None = None


# ─── Helpers ───────────────────────────────────────────────────────────────


def _mint_secret() -> tuple[str, str]:
    """Return ``(raw_secret, prefix)`` for a fresh ``pk_*`` token.

    Delegates to ``noctusai_lib.api.auth.session.mint_token_secret`` — the
    single source shared with the service-side ``ProductTokenAdmin`` (a
    control plane renewing a token it holds for another product)."""
    return mint_token_secret()


def _coerce_org_uuid(raw_org: Any) -> UUID:
    """Coerce the auth-side org_id (string or UUID) into a UUID.

    Recurs verbatim (N=5: daily-life / knowledge-extractor / orbity /
    products/seed / social-wiring each carry a private copy) — flagged as
    a `scoped-improvement:` seed-absorption candidate in this delivery's
    footer rather than absorbed here (out of this slice's file-disjoint
    scope; a fleet-wide `noctusai_lib.primitives` lift touches every
    product's `dependencies.py`, not just this router).
    """
    try:
        return UUID(str(raw_org))
    except (ValueError, TypeError):
        import uuid as _uuid

        return _uuid.uuid5(_uuid.NAMESPACE_OID, str(raw_org))


def _require_org_admin(core_client: Any, ctx: AuthContext, request: Any = None) -> None:
    """403 unless ``ctx.user_id`` has owner/admin ``org_role`` on the
    TRUSTED ``public.noctus_users`` row.

    Trusted-DB read — SEC follow-up from the 2026-07-14 role-cascade audit
    (auto-improvement ts=2026-07-14T21:47:53+00:00, target
    ``products/social-wiring/backend/app/routers/auth.py``): the fork's
    ``_require_admin_role`` read ``user_metadata.org_role``/``role``
    directly (a user can rewrite their own metadata via
    ``auth.updateUser({data})`` — the same spoof class the org_id +
    platform-role trusted-DB fixes closed elsewhere, cf69ab2f / 0411ff2a).
    It was ALSO dead code (auto-improvement ts=2026-07-06T18:29:10+00:00 —
    no call sites; the two real gates ran their own inline
    ``noctus_users`` query instead). This helper is the single trusted-DB
    gate BOTH ``create_api_token`` and ``revoke_api_token`` call, closing
    the N=2 duplication that same 2026-07-06 entry flagged.

    ``core_client`` MUST be a ``public``-schema-scoped client
    (``deps.get_core_client()``) — ``noctus_users`` lives in ``public``,
    NOT the product's own schema; a product-schema-scoped client 500s with
    PGRST205 (see ``feedback_product_client_schema_scoping_public_tables``
    memory entry).
    """
    # Trusted-DB read via ``resolve_org_membership`` (same source as
    # ``is_org_admin`` / ``require_scopes``).
    # SEC hotfix 2026-10-06: also pin the context org to the TRUSTED org —
    # a minted token / revoke is scoped by ``ctx.org_id``, which must never be
    # an org the caller is not actually an admin of.
    try:
        membership = resolve_org_membership(
            core_client, ctx.user_id, token=ctx.raw_token,
            acting_header=acting_header_of(request),
        )
    except HTTPException:
        raise
    except Exception:
        logger.error("org_admin_lookup_error user_id=%s", ctx.user_id, exc_info=True)
        raise HTTPException(
            status_code=503, detail="Falha ao resolver organizacao do usuario"
        )
    if (
        membership is None
        or membership.get("org_role") not in ADMIN_ORG_ROLES
        or str(membership.get("org_id")) != str(ctx.org_id)
    ):
        raise HTTPException(
            status_code=403,
            detail="API-token management restricted to owner/admin roles",
        )


def _parse_ts(value: Any) -> Optional[datetime]:
    """An ``api_tokens`` timestamp column (ISO string or ``None``) as a datetime."""
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))


def create_auth_router(
    deps,
    settings,
    *,
    api_token_resolver: Optional[ApiTokenResolver] = None,
    legacy_jwt_resolver: Optional[LegacyJwtResolver] = None,
    allow_customer: bool = False,
    scope_allow_list: Optional[TokenScopeAllowList] = None,
    mint_policy: Optional[MintPolicy] = None,
    service_account_check: Optional[Callable[[UUID], bool]] = None,
    get_auth_context: Optional[Callable[..., Any]] = None,
    include_session_routes: bool = True,
) -> APIRouter:
    """Build the combined ``/api/auth`` + ``/api/settings/api-tokens`` router.

    Args:
        deps: A ``noctusai_seed.dependencies.ProductDependencies`` instance
            (or anything exposing the same ``get_admin_client()`` /
            ``get_core_client()`` surface). ``get_admin_client()`` returns
            a client already scoped to the PRODUCT's own schema (the
            ``api_tokens`` table lives there); ``get_core_client()``
            returns a ``public``-scoped client (``noctus_users`` lives
            there).
        settings: The product's ``ProductSettings`` instance —
            ``supabase_url`` / ``supabase_anon_key`` (login + SEC-4
            revoke) and ``redis_url`` / ``redis_session_encryption_key`` (the
            session store, SEC-3) are read off it.
        api_token_resolver: Optional REAL ``ApiTokenResolver`` (e.g. a
            product's DB-backed ``SupabaseApiTokenResolver``). Defaults
            to the seed's ``FakeApiTokenResolver()`` (always-empty — no
            ``pk_*`` bearer resolves) when omitted. A product whose
            ``pk_*`` tokens must resolve through THIS router's ``/me``
            or api-token endpoints MUST pass its real resolver here —
            inheriting the Fake default silently is the regression this
            kwarg exists to prevent (no Real ``DBApiTokenResolver``
            ships in the seed itself yet; each product's table lives in
            its own schema, so the seed has no generic one to default
            to — see the ``api_tokens`` module docstring, "Wave 2").
        legacy_jwt_resolver: Optional async ``Callable[[str],
            Awaitable[AuthContext | None]]`` bridging a raw Supabase-JWT
            bearer (the pre-cookie-session auth style) to an
            ``AuthContext``. Defaults to ``None`` (pure new-scheme,
            cookie + ``pk_*``-only) — pass a product's existing bridge
            (e.g. its ``app.dependencies._legacy_jwt_resolver``) to keep
            legacy-JWT callers of ``/me``/``/logout``/the api-token
            endpoints working across the migration window.

        scope_allow_list: server-side registry a minted token's scopes must
            belong to (422 otherwise). Defaults to the process-global
            ``TOKEN_SCOPES`` (permissive until a product ``.enforce()``s it).
        mint_policy: ``MintPolicy`` — ``require_mfa(ctx) -> bool`` decides
            per request whether minting needs an ``aal2`` caller (403
            ``mfa_required``). Default: MFA NOT required.
        service_account_check: ``(service_account_id) -> bool`` — True when the
            service account exists and is active. Wiring it opts the product's
            ``api_tokens`` table into the nullable ``service_account_id`` column
            (list selects it, mint/rotate write it). Omitted: a mint naming a
            service account is refused (422 ``service_accounts_unsupported``).
        get_auth_context: the product's ONE auth-context dependency. Passing it
            makes every route here authenticate through it (instead of a private
            composition), so the product has a single resolver.
        include_session_routes: ``False`` mounts ONLY the api-token routes — for a
            product that already owns ``/api/auth/login|me|logout`` (core).
        allow_customer: ``False`` (default) — ``/login`` refuses a customer
            ``org_role`` (403), like ``make_get_current_user_org``.

    Returns:
        One ``APIRouter`` combining both prefixes — register it under the
        seed's ``"auth"`` standard-router name (a single registry entry;
        see ``noctusai_seed.routers._STANDARD_ROUTERS``) OR call this
        factory directly (bypassing the registry) when a product needs
        the ``api_token_resolver`` / ``legacy_jwt_resolver`` kwargs — the
        registry's ``_build_auth_router(deps, settings, product_name,
        version)`` builder has a fixed 4-arg signature shared by every
        standard router and has no seam to thread per-product overrides
        through, so a product with real adapters to wire calls
        ``create_auth_router(...)`` directly from its own module-
        registration seam instead of opting into ``standard_routers=
        ["auth"]``.
    """
    mint_gate = mint_policy or MintPolicy()
    scopes_allowed = scope_allow_list if scope_allow_list is not None else TOKEN_SCOPES
    session_store = get_session_store(settings) if include_session_routes else None
    session_revoker = get_session_revoker(settings) if include_session_routes else None

    # This router's OWN identity resolver — cookie sessions + `pk_*` bearer
    # (Fake by default; Real when the caller passes one) + an optional
    # legacy-JWT bridge. See the kwarg docstrings above for the by-
    # construction reasoning; the bare default (no overrides) stays the
    # "pure new-scheme, cookie-only" shape this router shipped with.
    if get_auth_context is None:
        get_auth_context = make_get_auth_context(
            session_store=session_store or get_session_store(settings),
            api_token_resolver=(
                api_token_resolver if api_token_resolver is not None else make_api_token_resolver()
            ),
            legacy_jwt_resolver=legacy_jwt_resolver,
            session_cookie_name=_SESSION_COOKIE,
        )

    list_columns = "id, label, token_prefix, scopes, created_at, last_used_at, revoked_at, expires_at"
    if service_account_check is not None:
        list_columns += ", service_account_id"

    def _check_service_account(service_account_id: Optional[UUID]) -> None:
        if service_account_id is None:
            return
        if service_account_check is None:
            raise HTTPException(status_code=422, detail="service_accounts_unsupported")
        if not service_account_check(service_account_id):
            raise HTTPException(status_code=422, detail="service_account_not_found")

    auth_router = APIRouter(prefix="/api/auth", tags=["auth"])
    api_tokens_router = APIRouter(prefix="/api/settings/api-tokens", tags=["auth"])

    # ── Session lifecycle ──────────────────────────────────────────────

    @auth_router.post("/login", response_model=LoginResponse)
    @access_tier('public', reason='email/password login', category='auth')
    async def login(body: LoginRequest, response: Response) -> LoginResponse:
        """Authenticate against Supabase, mint a server-side session, set
        the HttpOnly cookie. The browser never sees the JWT or refresh
        token — only the opaque session id.

        SEC-1: the sign-in runs on a THROWAWAY ``create_client(url,
        anon_key)`` — never the shared admin singleton (the 2026-05-23
        core prod outage class).
        """
        from supabase import create_client

        client = create_client(settings.supabase_url, settings.supabase_anon_key)
        try:
            auth_response = await run_blocking(
                client.auth.sign_in_with_password,
                {"email": body.email, "password": body.password},
            )
        except Exception as exc:
            # Supabase auth errors come through as gotrue exceptions; log
            # them but don't leak detail to the caller (timing-safe error).
            logger.info(
                "login_failed email=%s err_type=%s", body.email, type(exc).__name__
            )
            raise HTTPException(status_code=401, detail="Invalid email or password")

        user = getattr(auth_response, "user", None)
        session = getattr(auth_response, "session", None)
        if user is None or session is None:
            raise HTTPException(status_code=401, detail="Invalid email or password")

        # SEC hotfix 2026-10-06: the org comes from the TRUSTED
        # `public.noctus_users` row — `user_metadata.org_id` is user-writable.
        def _resolve_org():
            try:
                membership = _resolve_trusted_membership(deps.get_core_client, user.id)
            except Exception:
                logger.error("login_trusted_org_lookup_error user_id=%s", user.id, exc_info=True)
                raise HTTPException(
                    status_code=503, detail="Falha ao resolver organizacao do usuario"
                )
            raw_org = membership.get("org_id") if membership else None
            if not raw_org:
                raise HTTPException(
                    status_code=403,
                    detail="User has no organisation — contact your administrator",
                )
            if not allow_customer and is_customer_role(membership.get("org_role")):
                raise HTTPException(status_code=403, detail="Área restrita à equipe.")
            # Round-2 license gate on the effective org (core + unconfigured exempt).
            enforce_license(raw_org, membership.get("org_role"), allow_customer=allow_customer)
            org_id = _coerce_org_uuid(raw_org)
            return org_id

        org_id = await run_blocking(_resolve_org)

        try:
            user_id = UUID(str(user.id))
        except (ValueError, TypeError) as exc:
            logger.warning("login_user_id_non_uuid id=%r err=%s", user.id, exc)
            raise HTTPException(status_code=500, detail="User id shape unexpected")

        refresh_token = getattr(session, "refresh_token", "") or ""
        session_id = await session_store.create(
            user_id=user_id,
            org_id=org_id,
            supabase_refresh_token=refresh_token,
            ttl_seconds=_SESSION_TTL_SECONDS,
        )

        set_session_cookie(response, _SESSION_COOKIE, session_id, _SESSION_TTL_SECONDS)

        # display-only (never authorization): the org label shown after login
        org_name = (getattr(user, "user_metadata", None) or {}).get("org_name")  # display-only
        return LoginResponse(
            user=LoginUserDTO(id=str(user.id), email=getattr(user, "email", None)),
            org=LoginOrgDTO(id=str(org_id), name=org_name),
        )

    @auth_router.get("/me", response_model=MeResponse)
    async def me(ctx: AuthContext = Depends(get_auth_context)) -> MeResponse:
        """Return a lightweight projection of the current ``AuthContext``."""
        user_dto: LoginUserDTO | None
        if ctx.user_id is not None:
            user_dto = LoginUserDTO(id=str(ctx.user_id), email=None)
        else:
            user_dto = None
        return MeResponse(
            user=user_dto,
            org=LoginOrgDTO(id=str(ctx.org_id), name=None),
            caller_kind=ctx.caller_kind,
            scopes=list(ctx.scopes),
        )

    @auth_router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
    async def logout(
        response: Response,
        ctx: AuthContext = Depends(get_auth_context),
        session_cookie: str | None = Cookie(None, alias=_SESSION_COOKIE),
        x_keep_session: str | None = Header(None, alias="X-Keep-Session"),
    ) -> Response:
        """Revoke the session upstream (SEC-4) THEN delete the local
        session row + clear the cookie. No-op when the caller
        authenticated via bearer (no session to delete/revoke).

        SEC-4: the upstream revoke is best-effort-but-logged — it never
        raises into this handler (``SessionRevoker.revoke`` swallows +
        logs), so a GoTrue outage never blocks a user's ability to clear
        their local session + cookie.
        """
        if session_cookie:
            tokens = await session_store.read_tokens(session_cookie)
            if tokens is not None and tokens.refresh_token:
                if x_keep_session and jwt_session_id(tokens.access_token) == x_keep_session:
                    # The browser SPA is still using THIS GoTrue session (same
                    # session_id): revoking it upstream would sign the SPA out.
                    logger.info("logout: cookie session shares the SPA's GoTrue session; skipping upstream revoke")
                else:
                    await session_revoker.revoke(tokens.refresh_token)
            await session_store.delete(session_cookie)
        clear_session_cookie(response, _SESSION_COOKIE)
        response.status_code = status.HTTP_204_NO_CONTENT
        return response

    # ── API-token management ────────────────────────────────────────────

    @api_tokens_router.post(
        "", response_model=ApiTokenCreatedDTO, status_code=status.HTTP_201_CREATED
    )
    def create_api_token(
        body: ApiTokenCreateRequest,
        ctx: AuthContext = Depends(get_auth_context),
        request: Request = None,
    ) -> ApiTokenCreatedDTO:
        """Mint a new ``pk_*`` token. Trusted-DB owner/admin only. The raw
        secret is returned exactly once — the caller MUST persist it."""
        # API tokens cannot be minted BY automation — only humans. A
        # token-authenticated caller minting a new token is a credential-
        # escalation shape the platform refuses.
        if ctx.caller_kind != "user":
            raise HTTPException(
                status_code=403,
                detail="Only human users can mint API tokens",
            )

        _require_org_admin(deps.get_core_client(), ctx, request)
        try:
            mint_gate.enforce(ctx)
        except MfaRequiredError:
            raise HTTPException(status_code=403, detail="mfa_required")

        raw_secret, prefix = _mint_secret()
        token_id = uuid4()
        now = datetime.now(timezone.utc)
        now_iso = now.isoformat()
        expires_at_iso = body.expires_at.isoformat() if body.expires_at else None
        reserved = sorted(set(body.scopes or []) & RESERVED_TOKEN_SCOPES)
        if reserved:
            # A platform service key is minted only server-side by the operator
            # (`noctus.dev.platform_service_key`), never by an org admin here.
            raise HTTPException(
                status_code=422,
                detail=f"reserved token scopes (operator mint only): {', '.join(reserved)}",
            )
        try:
            scopes = scopes_allowed.validate(body.scopes or [])
        except UnknownTokenScopeError as exc:
            raise HTTPException(status_code=422, detail=str(exc))  # detail-safe: UnknownTokenScopeError is authored text naming only the caller's own scope
        _check_service_account(body.service_account_id)

        sb = deps.get_admin_client()
        # SEED-1 (contract §B.0) — every new token gets an expiry;
        # `minted_by` records the human who minted it regardless of
        # whether the token is later used for `human_personal` or
        # agent-principal writes. Row shape single-sourced with the
        # service-side `ProductTokenAdmin` (`build_api_token_row`).
        insert_payload = build_api_token_row(
            token_id=token_id,
            raw_secret=raw_secret,
            org_id=ctx.org_id,
            label=body.label,
            scopes=scopes,
            expires_at=body.expires_at,
            created_at=now,
            principal_agent_id=body.principal_agent_id,
            human_personal=body.human_personal,
            minted_by=ctx.user_id,
            service_account_id=body.service_account_id,
        )
        try:
            sb.table(_TOKENS_TABLE).insert(insert_payload).execute()
        except Exception as exc:
            logger.exception(
                "api_token_insert_failed org=%s err=%s", ctx.org_id, type(exc).__name__
            )
            raise HTTPException(status_code=500, detail="Failed to mint API token")

        return ApiTokenCreatedDTO(
            id=str(token_id),
            label=body.label,
            token=raw_secret,
            prefix=prefix,
            scopes=list(body.scopes or []),
            created_at=now_iso,
            expires_at=expires_at_iso,
            principal_agent_id=(
                str(body.principal_agent_id) if body.principal_agent_id else None
            ),
            human_personal=body.human_personal,
            service_account_id=(
                str(body.service_account_id) if body.service_account_id else None
            ),
        )

    @api_tokens_router.get("/scopes", response_model=TokenScopesDTO)
    def list_token_scopes(
        ctx: AuthContext = Depends(get_auth_context),
    ) -> TokenScopesDTO:
        """The scopes a token may carry (the server-side allow-list) — a mint UI
        offers these as choices, never free text."""
        if ctx.caller_kind != "user":
            raise HTTPException(status_code=403, detail="Restricted to human users")
        return TokenScopesDTO(scopes=scopes_allowed.scopes(), strict=scopes_allowed.strict)

    @api_tokens_router.get("", response_model=list[ApiTokenListItem])
    def list_api_tokens(
        ctx: AuthContext = Depends(get_auth_context),
    ) -> list[ApiTokenListItem]:
        """List tokens for the caller's org. Hashes / secrets never returned."""
        if ctx.caller_kind != "user":
            # Automation tokens can't introspect the token pool.
            raise HTTPException(status_code=403, detail="Restricted to human users")

        sb = deps.get_admin_client()
        response = (
            sb.table(_TOKENS_TABLE)
            .select(list_columns)
            .eq("org_id", str(ctx.org_id))
            .order("created_at", desc=True)
            .execute()
        )
        rows = response.data or []
        return [
            ApiTokenListItem(
                id=str(r["id"]),
                label=r.get("label") or "",
                prefix=r.get("token_prefix") or "",
                scopes=list(r.get("scopes") or []),
                created_at=str(r.get("created_at") or ""),
                last_used_at=str(r["last_used_at"]) if r.get("last_used_at") else None,
                revoked_at=str(r["revoked_at"]) if r.get("revoked_at") else None,
                expires_at=str(r["expires_at"]) if r.get("expires_at") else None,
                service_account_id=(
                    str(r["service_account_id"]) if r.get("service_account_id") else None
                ),
            )
            for r in rows
        ]

    @api_tokens_router.post(
        "/{token_id}/rotate",
        response_model=ApiTokenCreatedDTO,
        status_code=status.HTTP_201_CREATED,
    )
    def rotate_api_token(
        token_id: UUID,
        ctx: AuthContext = Depends(get_auth_context),
        request: Request = None,
    ) -> ApiTokenCreatedDTO:
        """Replace a live token: mint a successor with the same label / scopes /
        expiry / principal / service account, then revoke the old one. The new
        raw secret is returned once. Same gates as mint (human owner/admin,
        MFA policy); a failed revoke un-mints the successor, so a rotation never
        leaves two live tokens."""
        if ctx.caller_kind != "user":
            raise HTTPException(status_code=403, detail="Only human users can rotate API tokens")
        _require_org_admin(deps.get_core_client(), ctx, request)
        try:
            mint_gate.enforce(ctx)
        except MfaRequiredError:
            raise HTTPException(status_code=403, detail="mfa_required")

        sb = deps.get_admin_client()
        found = (
            sb.table(_TOKENS_TABLE)
            .select("*")
            .eq("id", str(token_id))
            .eq("org_id", str(ctx.org_id))
            .execute()
        )
        old = (found.data or [None])[0]
        if old is None or old.get("revoked_at"):
            raise HTTPException(status_code=404, detail="Token not found")
        if old.get("issuer") == PLATFORM_TOKEN_ISSUER:
            # Re-minting a platform-issued token here would hand an org admin a
            # fresh platform credential; the operator rotates it server-side.
            raise HTTPException(
                status_code=403,
                detail={"detail": "Platform-issued tokens rotate server-side only", "code": "rotation_operator_only"},
            )

        raw_secret, prefix = _mint_secret()
        new_id = uuid4()
        now = datetime.now(timezone.utc)
        principal = old.get("principal_agent_id")
        sa_id = old.get("service_account_id")
        payload = build_api_token_row(
            token_id=new_id,
            raw_secret=raw_secret,
            org_id=ctx.org_id,
            label=old.get("label") or "",
            scopes=list(old.get("scopes") or []),
            expires_at=_parse_ts(old.get("expires_at")),
            created_at=now,
            principal_agent_id=UUID(str(principal)) if principal else None,
            human_personal=bool(old.get("human_personal")),
            minted_by=ctx.user_id,
            issuer=old.get("issuer"),
            service_account_id=UUID(str(sa_id)) if sa_id else None,
        )
        try:
            sb.table(_TOKENS_TABLE).insert(payload).execute()
        except Exception as exc:
            logger.exception("api_token_rotate_insert_failed org=%s err=%s", ctx.org_id, type(exc).__name__)
            raise HTTPException(status_code=500, detail="Failed to rotate API token")
        try:
            revoked = (
                sb.table(_TOKENS_TABLE)
                .update({"revoked_at": now.isoformat()})
                .eq("id", str(token_id))
                .eq("org_id", str(ctx.org_id))
                .execute()
            )
            if not (revoked.data or []):
                raise RuntimeError("old token not revoked")
        except Exception as exc:
            logger.exception("api_token_rotate_revoke_failed org=%s err=%s", ctx.org_id, type(exc).__name__)
            sb.table(_TOKENS_TABLE).update({"revoked_at": now.isoformat()}).eq(
                "id", str(new_id)
            ).execute()
            raise HTTPException(status_code=500, detail="Failed to rotate API token")

        return ApiTokenCreatedDTO(
            id=str(new_id),
            label=payload["label"],
            token=raw_secret,
            prefix=prefix,
            scopes=list(payload["scopes"]),
            created_at=now.isoformat(),
            expires_at=payload["expires_at"],
            principal_agent_id=str(principal) if principal else None,
            human_personal=payload["human_personal"],
            service_account_id=str(sa_id) if sa_id else None,
        )

    @api_tokens_router.delete("/{token_id}", status_code=status.HTTP_204_NO_CONTENT)
    def revoke_api_token(
        token_id: UUID,
        ctx: AuthContext = Depends(get_auth_context),
        request: Request = None,
    ) -> Response:
        """Soft-revoke a token by stamping ``revoked_at = now()``.
        Trusted-DB owner/admin only; cross-org revocation refused at the
        DB level by the ``org_id =`` filter."""
        if ctx.caller_kind != "user":
            raise HTTPException(status_code=403, detail="Restricted to human users")

        _require_org_admin(deps.get_core_client(), ctx, request)

        now_iso = datetime.now(timezone.utc).isoformat()
        sb = deps.get_admin_client()
        update_response = (
            sb.table(_TOKENS_TABLE)
            .update({"revoked_at": now_iso})
            .eq("id", str(token_id))
            .eq("org_id", str(ctx.org_id))
            .execute()
        )
        affected = update_response.data or []
        if not affected:
            raise HTTPException(status_code=404, detail="Token not found")

        return Response(status_code=status.HTTP_204_NO_CONTENT)

    router = APIRouter()
    if include_session_routes:
        router.include_router(auth_router)
    router.include_router(api_tokens_router)
    return router


__all__ = [
    "create_auth_router",
    "get_session_store",
    "get_session_revoker",
]
