"""
NoctusAI Core — Main FastAPI application.

Migrated to the seed framework 2026-04-22 as part of the `core-seed-wiring`
project (closes the one documented violation of the "Seed First" rule).

Core opts into only `"health"` from the bundled standard routers because it
owns its own platform-level `notifications`, `team`, and `admin_llm_usage`
routers at `public` schema — seed's counterparts would collide. The standard
`/api/health` is inherited from the seed for uniformity with every other
product.
"""
from noctusai_seed import create_product_app
from noctusai_seed.organs import mount_finance

from app.config import settings

# Declares Core's owner notifications (Notificações catalog) before the app's lifespan registers them.
import app.notification_kinds  # noqa: E402,F401
from app.rate_limit import limiter
from app.database import _db, get_admin_client
from app.dependencies import get_platform_finance_auth
from app.scheduler import configure as configure_scheduler, start_scheduler, stop_scheduler
from app.routers import auth, organizations, products, licenses, sso, sso_public
from app.routers import plans, subscriptions, api_keys, test_accounts, billing
from app.routers import team, roles
from app.routers import onboarding, analytics, oauth
from app.routers import entitlements, webhooks, audit_logs, audit_digest
from app.routers import settings as settings_router
from app.routers import credentials as credentials_router
from app.routers import admin_cache as admin_cache_router
from app.routers import admin_llm_usage as admin_llm_usage_router
from app.routers import admin_usage as admin_usage_router
from app.routers import admin_ai_usage as admin_ai_usage_router
from app.routers import admin_llm_spend as admin_llm_spend_router
from app.routers import usage
from app.routers import users
from app.routers import templates
from app.routers import platform_templates as platform_templates_router
from app.routers import me_consents as me_consents_router
from app.routers import fleet_control as fleet_control_router
from app.routers import admin_operations as admin_operations_router
from app.routers import admin_notifications as admin_notifications_router
from app.routers import billing_admin as billing_admin_router
from app.routers import website_public as website_public_router
from app.routers import website_admin as website_admin_router
from app.routers.website_html import website_html_middleware
from app.noc_funnel import mount_noc_funnel
from app.routers import transcriptions as transcriptions_router
from app.routers import ajuda as ajuda_router
from app.routers import suporte as suporte_router
from app.routers import brand as brand_router
from app.routers import credits as credits_router
from app.routers import admin_tokens as admin_tokens_router
from app.auth_context import LazyAuditWriter, build_tokens_router
from noctusai_lib.api.auth.session import ApiTokenAuditMiddleware
from app.routers import admin_credits as admin_credits_router
from app.services.brand.wiring import start_brand_worker, stop_brand_worker
from app.services.transcription_api.errors import TranscricaoErro, transcricao_erro_handler
from app.services.transcription_api.wiring import (
    start_transcription_worker,
    stop_transcription_worker,
)
from noctusai_lib.api.access_tiers import access_tier

configure_scheduler()


async def _lifespan_startup() -> None:
    try:
        start_scheduler()
    finally:  # one failing hook must not keep the others from starting
        try:
            await start_transcription_worker()
        finally:
            await start_brand_worker()


async def _lifespan_shutdown() -> None:
    try:
        await stop_brand_worker()
    finally:
        try:
            await stop_transcription_worker()
        finally:
            stop_scheduler()


# NOC's own books (platform finances) -- the seed finance organ in the `public` schema (`fin_*` tables),
# platform admins only. Nothing feeds it yet.
# NOC-REMEDIATE[core-finance-billing-bridge]: feed fin_entries from core billing/licensing (paid subscription
# invoices -> receivable entries settled on the Stripe payout, infra costs -> payable recurrences) -- roadmap
# erp-seed-2026-10 E11 -- 2026-10-14.
finance_organ = mount_finance(
    schema="public",
    auth_dependency=get_platform_finance_auth,
    get_admin_client=get_admin_client,
    get_core_client=lambda: _db.get_core_client(),
)

app = create_product_app(
    name="Core",
    schema="public",
    settings=settings,
    version="1.0.0",
    limiter=limiter,
    lifespan_startup=_lifespan_startup,
    lifespan_shutdown=_lifespan_shutdown,
    max_body_path_overrides={
        "/api/transcriptions": transcriptions_router.BODY_LIMIT_BYTES,  # file cap + multipart slack
        # brand ingest (25 MB batch) + single asset (10 MB) — literal keys: the
        # upload-route keeper reads them statically; test_brand_router asserts parity.
        "/api/brand/identities/ingest": brand_router.BODY_LIMITS["/api/brand/identities/ingest"],
        "/api/brand/identities/*/assets": brand_router.BODY_LIMITS["/api/brand/identities/*/assets"],
    },
    standard_routers=["health", "notificacoes", "ai_feedback", "status_paginas"],
    consent_features="app.services.ai_consent_features",
    organs=[finance_organ],
    routers=[
        auth.router,
        organizations.router,
        products.router,
        licenses.router,
        sso.router,
        sso_public.router,
        plans.router,
        subscriptions.router,
        api_keys.router,
        test_accounts.router,
        billing.router,
        team.router,
        roles.router,
        onboarding.router,
        analytics.router,
        oauth.router,
        entitlements.router,
        webhooks.router,
        audit_logs.router,
        audit_digest.router,
        settings_router.router,
        credentials_router.router,
        admin_cache_router.router,
        admin_llm_usage_router.router,
        admin_usage_router.router,
        admin_ai_usage_router.router,
        admin_llm_spend_router.router,
        admin_llm_spend_router.org_router,
        usage.router,
        users.router,
        templates.router,
        platform_templates_router.router,
        me_consents_router.router,
        fleet_control_router.router,
        admin_operations_router.router,
        admin_notifications_router.router,
        billing_admin_router.router,
        website_public_router.router,
        website_admin_router.router,
        transcriptions_router.router,
        brand_router.router,
        credits_router.router,
        admin_credits_router.router,
        # M2M tokens: seed mint/list/revoke/rotate/scopes (platform admins) + the MFA switch.
        build_tokens_router(),
        admin_tokens_router.router,
        # Suporte: the help bubble (knowledge-only AI) + support tickets (member + platform triage).
        ajuda_router.router,
        suporte_router.router,
        suporte_router.triagem_router,
    ],
)

# Every resolved product-token call -> api_token_audit (best-effort, never alters the response).
app.add_middleware(ApiTokenAuditMiddleware, audit_writer=LazyAuditWriter())

app.add_exception_handler(TranscricaoErro, transcricao_erro_handler)

# NoctusAI's own sales funnel: the seed funnel organ on `website_leads` (platform tier, admin only).
mount_noc_funnel(app)

# Website host-split serving (contract §5) — registered as `http` middleware
# AFTER `create_product_app` returns, so it becomes the OUTERMOST layer of
# the ASGI middleware stack (Starlette's `add_middleware` prepends; the
# LAST one added runs FIRST on the way in). This intercepts a website-host
# request BEFORE it reaches any other middleware/route/the SPA mount —
# "registered before the SPA mount" in effect, since middleware wraps
# dispatch regardless of route registration order. A non-website-host
# request (e.g. `core.noctusai.com`) — or `site_enabled=false` — falls
# through to `call_next(request)` unchanged.
app.middleware("http")(website_html_middleware)


@app.get("/")
@access_tier('service', reason='liveness banner: static platform name/version, no data', category='health')
def root():
    return {
        "platform": "NoctusAI",
        "version": "1.0.0",
        "description": "AI-first ERP Platform",
    }
