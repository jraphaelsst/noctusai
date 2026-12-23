"""
Entre Sessões -- the PATIENTS' app. A second ASGI app over the same image, product and schema as `app.main`.

Run with: uvicorn app.portal_main:app --reload --port 8022

It mounts `/api/portal/*` and the health probes, and nothing else: no staff router, no scheduler, no `team`, none of the
routers the factory adds by itself (`platform_routers=False`). The boot FAILS if the route table is not exactly
`PORTAL_ROUTES`, and in a deploy when the container holds a staff variable (`app/portal/container.py`) or lacks one it
cannot work without. Its container gets a named list of environment variables, never the platform's `.env`.
"""
from __future__ import annotations

import os
from typing import Any, Optional

from fastapi import FastAPI

from noctusai_lib.domain.client_portal import (
    IDENTITY_ROUTES, PORTAL_PREFIX, PROFILE_BODY_LIMITS, PROFILE_ROUTES, SESSION_ROUTES, PortalHeadersMiddleware, assert_exact_routes,
    create_portal_identity_routers, create_portal_profile_router, create_portal_sessions_router,
)
from noctusai_seed import create_product_app

from app.config import settings
from app.portal.container import refuse_staff_variables
from app.portal.diary_router import DIARY_ROUTES, create_diary_router
from app.portal.finance import FINANCE_ROUTES, create_finance_router
from app.portal.wiring import CLINIC_NAME, PORTAL_APP_NAME, PortalWiring, production_wiring
from app.rate_limit import limiter

HEALTH_ROUTES = (("GET", "/api/health"), ("GET", "/_health"), ("GET", "/_ready"), ("GET", "/_version"))
PORTAL_ROUTES = (*IDENTITY_ROUTES, *PROFILE_ROUTES, *SESSION_ROUTES, *DIARY_ROUTES, *FINANCE_ROUTES, *HEALTH_ROUTES, ("MOUNT", "/"))
#: FastAPI's own, only with DEBUG on
_DEBUG_ROUTES = (("GET", "/docs"), ("GET", "/docs/oauth2-redirect"), ("GET", "/redoc"), ("GET", "/openapi.json"))


def portal_csp(supabase_url: str) -> str:
    """ENFORCED. No inline script, no third party: the page talks to itself and to our auth / storage host only."""
    ours = supabase_url.rstrip("/")
    return "; ".join([
        "default-src 'self'", "script-src 'self'", "style-src 'self' 'unsafe-inline'", "font-src 'self' data:",
        f"img-src 'self' data: blob: {ours}", f"connect-src 'self' {ours}", "manifest-src 'self'", "frame-src 'none'",
        "frame-ancestors 'none'", "object-src 'none'", "base-uri 'none'", "form-action 'self'",
    ])


def build_portal_app(wiring: Optional[PortalWiring] = None, *, spa_dir: Optional[str] = None, rate_limiter: Any = limiter) -> FastAPI:
    """One `rate_limiter` per app: it counts by route name, so two apps sharing one would count every call twice."""
    w = wiring or production_wiring()
    common = dict(gates=w.gates, service_factory=w.service_factory, config=w.config, clinic_name=CLINIC_NAME, rate_limit=rate_limiter.limit)
    app = create_product_app(
        name=PORTAL_APP_NAME,
        schema="nosnolimiar",
        settings=settings,
        version="0.1.0",
        limiter=rate_limiter,
        standard_routers=["health"],
        platform_routers=False,
        # Without these the process still starts, answers /api/health with 200 and serves no patient.
        required_prod_config=["SUPABASE_URL", "SUPABASE_ANON_KEY", "SUPABASE_SERVICE_ROLE_KEY", "JWT_SECRET"],
        routers=[
            *create_portal_identity_routers(**common, forget_token=w.forget_token), create_portal_profile_router(**common),
            create_portal_sessions_router(gates=w.gates, reschedule_factory=w.reschedule_factory, config=w.config,
                                          entries_of=lambda ctx: w.diary_factory().per_session(ctx), rate_limit=rate_limiter.limit),
            create_diary_router(gates=w.gates, diary_factory=w.diary_factory, rate_limit=rate_limiter.limit),
            create_finance_router(gates=w.gates, service_factory=w.service_factory),
        ],
        max_body_path_overrides=PROFILE_BODY_LIMITS,
        # ALWAYS explicit: the image's SERVE_SPA_DIR points at the STAFF bundle, which must never be served here.
        serve_spa=spa_dir or settings.nosnolimiar_portal_spa_dir,
    )
    app.title = PORTAL_APP_NAME  # the factory brands it "NoctusAI ... API"
    app.add_middleware(PortalHeadersMiddleware, prefix=PORTAL_PREFIX, csp=portal_csp(settings.supabase_url))
    assert_exact_routes(app, (*PORTAL_ROUTES, *(_DEBUG_ROUTES if app.docs_url else ())))
    return app


refuse_staff_variables(os.environ)
app = build_portal_app()
