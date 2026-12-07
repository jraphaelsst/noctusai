"""
Shared FastAPI application bootstrap for all NoctusAI backends.

Consolidates the duplicated Sentry init, CORS setup, exception handler
registration, middleware registration, and rate-limit handler into a
single configure_app() call.
"""
from __future__ import annotations

import logging
import os
from typing import Mapping, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from noctusai_lib.primitives.exceptions import (
    AppException,
    app_exception_handler,
    http_exception_handler,
    validation_exception_handler,
    request_validation_exception_handler,
    postgrest_exception_handler,
    generic_exception_handler,
)
from .request_memo import RequestMemoMiddleware
from .request_timing import RequestTimingMiddleware
from .supabase_source import SupabaseSourceMiddleware
from .security_headers import SecurityHeadersMiddleware
from .audit import AuditMiddleware, AuditSink
from noctusai_lib.integrations.llm.attribution import UsageAttributionMiddleware
from .middleware import (
    CorrelationIdMiddleware,
    DEFAULT_MAX_BODY_BYTES,
    EdgeSafeStatusMiddleware,
    MaxBodyOverrideValue,
    MaxBodySizeMiddleware,
    RequestLoggingMiddleware,
)

logger = logging.getLogger(__name__)

#: Request headers a cross-origin browser call may carry. Every header the seed
#: FE api client sends (`seed/lib/frontend/src/api.ts` `buildHeaders`) MUST be
#: here — a missing one fails the CORS preflight, `fetch` throws, and the FE
#: toasts "Servidor indisponivel". `X-Noctus-Client` was missing: every product's
#: `coreApi` call (`/api/me/consents`, `/api/admin/llm-spend/{org}` → Core) failed
#: on every page load until 2026-09-28. Pinned by
#: `tests/api/test_cors_allow_headers_cover_fe_client.py`.
DEFAULT_CORS_ALLOW_HEADERS: tuple[str, ...] = (
    "Authorization", "Content-Type", "Accept", "Origin",
    "X-Requested-With", "X-Correlation-ID", "X-Request-ID",
    "X-Noctus-Client",
    #: Org picker intent pin (staff with a live selection): the SPA sends the org it
    #: believes it is acting in on every call; the API 409s on a mismatch.
    "X-Noctus-Acting-Org",
)


def configure_app(
    app: FastAPI,
    settings,
    *,
    limiter=None,
    cors_allow_headers: list[str] | None = None,
    cors_expose_headers: list[str] | None = None,
    max_body_bytes: int | None = None,
    max_body_path_overrides: Mapping[str, MaxBodyOverrideValue] | None = None,
    allow_credentials: bool = True,
    product_name: str | None = None,
    product_slug: str | None = None,
    audit_sink: Optional[AuditSink] = None,
) -> Optional[Mapping[str, MaxBodyOverrideValue]]:
    """
    Apply shared configuration to a FastAPI app instance.

    This sets up:
    - Sentry error tracking (if settings.sentry_dsn is configured)
    - CORS middleware
    - Rate-limit exceeded handler (if limiter is provided)
    - Exception handlers (AppException, HTTPException, ValidationError,
      PostgREST APIError, and generic Exception)
    - CorrelationIdMiddleware, RequestLoggingMiddleware, MaxBodySizeMiddleware

    Args:
        app: The FastAPI application instance
        settings: Application settings (must have cors_origins_list,
                  sentry_dsn, is_production, debug attributes; optionally
                  max_body_bytes)
        limiter: Optional slowapi Limiter instance
        cors_allow_headers: Custom list of allowed CORS headers.
                            Defaults to standard set with correlation ID headers.
        cors_expose_headers: Custom list of exposed CORS headers.
                             Defaults to correlation ID and response time headers.
        max_body_bytes: Override the app-wide body-size cap (default 1 MB
                        or `settings.max_body_bytes` when present). Set to
                        a higher value for products that legitimately
                        receive large payloads (file-upload-via-webhook,
                        etc.). Keep the default low for webhook routes —
                        this is the DoS guard those routes rely on; use
                        `max_body_path_overrides` instead of raising this
                        for the routes that actually need more room.
        max_body_path_overrides: Per-route cap override (default `None` or
                        `settings.max_body_path_overrides` when present).
                        `{"<path-prefix>": <max-bytes>, ...}` — the longest
                        matching prefix of the request path wins; a path
                        matching no prefix uses `max_body_bytes`. Use this
                        for upload routes (documents/photos/video) that need
                        a bigger cap WITHOUT raising the app-wide default
                        that keeps webhook routes DoS-guarded. See
                        `noctusai_lib.api.middleware.MaxBodySizeMiddleware`.
        allow_credentials: Whether to send credentials in CORS responses.
                           Defaults to True. Mutually exclusive with a
                           wildcard `cors_origins='*'` — boot refuses the
                           combination (see CORS guard below).
        product_name: Optional product DISPLAY NAME surfaced in the CORS
                      guard error message only (e.g. "Social Wiring").
                      When None, falls back to `settings.product_name`
                      or '<unknown>'. NOT the same thing as
                      `product_slug` below — this one is prose, for a
                      human reading a boot-refusal error.
        product_slug: The product's CATALOG slug (e.g. "social-wiring"),
                      never the display name — becomes
                      `AuditEntry.product_slug` /
                      `public.audit_logs.product_slug` (migration 053).
                      `noctusai_seed.app.create_product_app` passes the
                      schema-derived slug (`schema.replace("_", "-")`,
                      the same derivation already used for
                      `configure_logging(app_name=...)`) — direct
                      `configure_app` callers that omit it fall back to
                      `settings.product_slug` (when a product's own
                      Settings declares one) or `"<unknown>"`.
        audit_sink: The `noctusai_lib.api.audit.AuditSink` to wire into
                      `AuditMiddleware`. `noctusai_seed.app.create_product_app`
                      builds this once (Real when `settings.audit_trail_enabled`
                      and a DB is available, Fake otherwise) and passes it
                      through. `None` (default — direct `configure_app`
                      callers that skip `create_product_app`) mounts the
                      middleware in its permanently-disabled state
                      (`enabled=False`, a `FakeAuditSink()` that is never
                      called) — no product using `configure_app` directly
                      is forced to also wire an audit sink.

    Returns:
        The EFFECTIVE `max_body_path_overrides` mapping actually wired
        into `MaxBodySizeMiddleware` — the `max_body_path_overrides`
        kwarg if given, else `settings.max_body_path_overrides`, else
        `None`. `noctusai_seed.app.create_product_app` captures this to
        feed `noctusai_seed.upload_route_overrides.enforce_upload_route_overrides`
        the SAME map the middleware is actually using — resolving the
        settings-vs-kwarg fallback twice, independently, would risk the
        boot-time check validating against a different map than the one
        the middleware runs with.

    Raises:
        RuntimeError: If `settings.cors_origins_list` contains '*' AND
                      `allow_credentials=True` AND the override env var
                      `NOCTUSAI_ALLOW_CORS_WILDCARD_WITH_CREDS` is unset.
                      Browsers reflect any Origin with credentials in
                      that combination — an auth-replay vulnerability.
    """
    # -----------------------------------------------------------------------
    # Sentry (optional)
    # -----------------------------------------------------------------------
    if settings.sentry_dsn:
        try:
            import sentry_sdk
            from noctusai_lib.api import sentry_scrub
            from sentry_sdk.integrations.fastapi import FastApiIntegration
            from sentry_sdk.integrations.starlette import StarletteIntegration

            sentry_sdk.init(
                dsn=settings.sentry_dsn,
                integrations=[
                    StarletteIntegration(transaction_style="endpoint"),
                    FastApiIntegration(transaction_style="endpoint"),
                ],
                traces_sample_rate=0.1 if settings.is_production else 1.0,
                profiles_sample_rate=0.1 if settings.is_production else 1.0,
                environment="production" if settings.is_production else "development",
                send_default_pii=False,
                max_request_body_size="never",
                include_local_variables=False,
                before_send=sentry_scrub.before_send,
                before_send_transaction=sentry_scrub.before_send_transaction,
            )
            logging.info("Sentry SDK initialized successfully")
        except ImportError:
            logging.warning("Sentry SDK not installed. Error tracking disabled.")

    # -----------------------------------------------------------------------
    # Rate limiting
    # -----------------------------------------------------------------------
    if limiter is not None:
        from slowapi.errors import RateLimitExceeded

        app.state.limiter = limiter

        @app.exception_handler(RateLimitExceeded)
        async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
            return JSONResponse(
                status_code=429,
                content={
                    "error": {
                        "code": "RATE_LIMITED",
                        "message": "Muitas requisições. Tente novamente em breve.",
                    }
                },
            )

    # -----------------------------------------------------------------------
    # CORS wildcard+credentials guard — auth-replay defense.
    #
    # Browsers reflect ANY Origin and forward credentials when both
    # `allow_origins=["*"]` and `allow_credentials=True` are mounted. That
    # permits cross-site auth-token replay by construction. Refuse to boot.
    #
    # Escape hatch for genuine dev scenarios (never in production):
    #   NOCTUSAI_ALLOW_CORS_WILDCARD_WITH_CREDS=1
    # Emits a LOUD warning when used.
    # -----------------------------------------------------------------------
    _cors_origins = settings.cors_origins_list
    if "*" in _cors_origins and allow_credentials:
        _override = os.environ.get(
            "NOCTUSAI_ALLOW_CORS_WILDCARD_WITH_CREDS", ""
        ).strip().lower() in ("1", "true", "yes")
        _product_label = product_name or getattr(
            settings, "product_name", "<unknown>"
        )
        if not _override:
            raise RuntimeError(
                "CORS misconfiguration: cors_origins='*' is incompatible with "
                "allow_credentials=True (auth-replay vulnerability). "
                "Enumerate cors_origins explicitly. "
                f"Product: {_product_label}. "
                "Override for local dev only via "
                "NOCTUSAI_ALLOW_CORS_WILDCARD_WITH_CREDS=1."
            )
        logger.warning(
            "CORS wildcard+credentials override ACTIVE for product=%s — "
            "NOCTUSAI_ALLOW_CORS_WILDCARD_WITH_CREDS=1 set. NEVER in production. "
            "Auth-replay risk: any origin can attach credentialed requests.",
            _product_label,
        )

    # -----------------------------------------------------------------------
    # CORS
    # -----------------------------------------------------------------------
    _allow_headers = cors_allow_headers or list(DEFAULT_CORS_ALLOW_HEADERS)
    _expose_headers = cors_expose_headers or [
        "X-Correlation-ID", "X-Response-Time-Ms", "Content-Disposition",
    ]

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=allow_credentials,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=_allow_headers,
        expose_headers=_expose_headers,
    )

    # -----------------------------------------------------------------------
    # Middleware (order matters: registered last runs first)
    #
    # Stack order on incoming requests:
    #   MaxBodySizeMiddleware → CorrelationIdMiddleware → RequestLoggingMiddleware → AuditMiddleware → handler
    #
    # Rationale: oversized bodies short-circuit before correlation/logging
    # do any work; correlation IDs must be set before request-logging emits
    # records. AuditMiddleware is registered ALONGSIDE RequestLoggingMiddleware
    # (both BEFORE CorrelationIdMiddleware) so it stays NESTED inside it —
    # `get_correlation_id()` reads a ContextVar that CorrelationIdMiddleware
    # resets in its own `finally` block once its `__call__` returns, which is
    # only after every middleware nested inside it (both of these) has
    # already returned. See `noctusai_lib.api.audit.middleware`'s docstring.
    # -----------------------------------------------------------------------
    if max_body_bytes is None:
        max_body_bytes = getattr(settings, "max_body_bytes", DEFAULT_MAX_BODY_BYTES)
    if max_body_path_overrides is None:
        max_body_path_overrides = getattr(settings, "max_body_path_overrides", None)
    _audit_enabled = bool(getattr(settings, "audit_trail_enabled", False))
    from .audit.types import configure_audit_pii_key, resolve_audit_pii_key

    configure_audit_pii_key(resolve_audit_pii_key(
        audit_pii_hash_key=str(getattr(settings, "audit_pii_hash_key", "") or ""),
        jwt_secret=str(getattr(settings, "jwt_secret", "") or ""),
    ))
    _product_slug = product_slug or getattr(settings, "product_slug", None) or "<unknown>"
    if audit_sink is None:
        from .audit import FakeAuditSink

        audit_sink = FakeAuditSink()
        _audit_enabled = False
    # Exposed so the admin-MFA gate (`noctusai_lib.api.auth.mfa.gate`) can write
    # its warn-mode audit row through the SAME sink/enabled flag.
    app.state.audit_sink = audit_sink
    app.state.audit_enabled = _audit_enabled
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(RequestMemoMiddleware)  # per-request memo (effective-org resolved once)
    app.add_middleware(RequestTimingMiddleware)  # Server-Timing + `req_timing` log line (latency_report)
    app.add_middleware(AuditMiddleware, sink=audit_sink, product_slug=_product_slug, enabled=_audit_enabled)
    # D25: every LLM call made while serving a request is attributed to the
    # caller the auth dependency resolved + the matched route (read lazily).
    app.add_middleware(UsageAttributionMiddleware)
    app.add_middleware(CorrelationIdMiddleware)
    app.add_middleware(
        MaxBodySizeMiddleware,
        max_bytes=max_body_bytes,
        path_overrides=max_body_path_overrides,
    )
    # Outermost: even 413s from MaxBodySizeMiddleware carry the security headers.
    app.add_middleware(SecurityHeadersMiddleware)
    # Outside everything that logs or times the request, so those still see
    # the handler's real 502/504; only the wire status becomes 503 — the one
    # CloudFlare passes through with our body intact. See its docstring.
    app.add_middleware(EdgeSafeStatusMiddleware)
    # THE outermost middleware (added LAST): every request-handler Supabase call is source `http` (alert-only), also
    # for what the middlewares inside it do (audit, auth, rate limit). Product middleware is added after create.
    app.add_middleware(SupabaseSourceMiddleware)

    # -----------------------------------------------------------------------
    # Exception handlers
    # -----------------------------------------------------------------------
    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(ValidationError, validation_exception_handler)
    # RequestValidationError — NOT a subclass of pydantic's ValidationError —
    # is what FastAPI actually raises for a request body/query/path failure;
    # unregistered, it fell through to FastAPI's own default handler, which
    # serves pydantic's raw English `msg` text. See its docstring.
    app.add_exception_handler(RequestValidationError, request_validation_exception_handler)

    # Handle PostgREST errors (e.g. .single() with 0 rows -> 404 instead of 500)
    try:
        from postgrest.exceptions import APIError as PostgRESTError
        app.add_exception_handler(PostgRESTError, postgrest_exception_handler)
    except ImportError:
        logger.warning("app_factory: postgrest not installed; PostgREST exception handler not registered")

    app.add_exception_handler(Exception, generic_exception_handler)

    return max_body_path_overrides
