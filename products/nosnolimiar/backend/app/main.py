"""
Nós no Limiar -- CRM of Mônica Tangerino's psychoanalysis practice (future ERP).

Run with: uvicorn app.main:app --reload --port 8020

Everything domain-shaped is a SEED organ mounted here, no product-local re-implementation:

* leads (`mount_leads`)            -- funnel + list, stages/origins from `app/crm.py`
* WhatsApp connections + inbox     -- `app/routers/whatsapp_router.py` (QR lines, conversations, webhook);
                                       each new inbound number becomes a lead, every message refreshes its card
* contexto                         -- `app/routers/contexto_router.py`, proxy to the agents org specs
* finance (`mount_finance`)        -- the future ERP side (hidden behind `status_pagina`)
* clients (`mount_clients`)        -- patients: sessions, weekly slots, charges booked into finance, manual
                                       payments; a lead entering `fechado` becomes a patient (`app/crm.py`);
                                       the weekly slots roll forward daily (`app/scheduler.py`, one week ahead)
"""
from noctusai_lib.integrations.whatsapp import parse_line_policy, register_line_policy
from noctusai_seed import create_product_app
from noctusai_seed.organ_auth import make_organ_auth
from noctusai_seed.organs import mount_clients, mount_finance, mount_leads
from app.config import settings
from app.dependencies import _db, get_admin_client, get_current_user_org
from app.crm import CLIENTS_CONFIG, LEADS_CONFIG
from app.portal.staff import build_staff_routers, client_delete_guard
from app.portal.wiring import production_wiring
from app.rate_limit import limiter
from app.routers.contexto_router import router as contexto_router
from app.routers.whatsapp_router import router as whatsapp_router
from app.scheduler import configure as configure_scheduler, startup as scheduler_startup, stop_scheduler

# Line policy v1: declare Nós no Limiar's own line (`NOSNOLIMIAR_WAHA_LINE_POLICY`, from waha-instances.yml). A malformed value
# fails the boot; an absent one leaves the line undeclared => the seed refuses its writes (fail-closed).
if settings.nosnolimiar_waha_base_url and settings.nosnolimiar_waha_line_policy:
    register_line_policy(
        settings.nosnolimiar_waha_base_url,
        parse_line_policy(settings.nosnolimiar_waha_line_policy),
        session=settings.nosnolimiar_waha_session,
    )

# Register the daily session-materialization job at import time, before `scheduler_startup()` fires in the lifespan.
configure_scheduler()

_portal_auth = make_organ_auth(get_current_user_org, lambda: _db.get_core_client(), context="Acesso da paciente")

_PORTAL = production_wiring()

app = create_product_app(
    name="Nós no Limiar",
    schema="nosnolimiar",
    settings=settings,
    version="0.1.0",
    limiter=limiter,
    standard_routers=["health", "notificacoes", "team"],
    # Fail the boot in a deploy without the Fernet key: the WhatsApp connections store refuses to persist
    # a WAHA api key in the clear (503), so the QR page would be dead.
    required_prod_config=["ENCRYPTION_KEY"],
    routers=[
        whatsapp_router,
        contexto_router,
        # Staff side of the patients' app (Entre Sessões): invites, access. The patients' own routes live ONLY in
        # `app.portal_main:app`.
        *build_staff_routers(
            _PORTAL, auth=_portal_auth.auth, admin=_portal_auth.admin, get_core_client=lambda: _db.get_core_client(),
        ),
    ],
    # Finance organ (accounts, entries, DRE, reconciliation): one-call seed mount. Tables `fin_*` are
    # rendered by `noctus.dev.render_organ_migration` (migrations/012_finance.sql). Gateway sync stays
    # 503-not-configured until a product supplies `get_charge_operations`.
    organs=[
        mount_finance(
            schema="nosnolimiar",
            auth_dependency=get_current_user_org,
            get_admin_client=get_admin_client,
            get_core_client=lambda: _db.get_core_client(),
        ),
        mount_leads(auth_dependency=get_current_user_org, get_admin_client=get_admin_client, config=LEADS_CONFIG),
        # Patients (`/api/clients`): tables rendered by `noctus.dev.render_organ_migration` (018_clients.sql);
        # charged sessions are booked into the finance organ above.
        mount_clients(
            schema="nosnolimiar",
            auth_dependency=get_current_user_org,
            get_admin_client=get_admin_client,
            get_core_client=lambda: _db.get_core_client(),
            config=CLIENTS_CONFIG,
            delete_guard=client_delete_guard(_PORTAL),
        ),
    ],
    lifespan_startup=scheduler_startup,
    lifespan_shutdown=stop_scheduler,
    # Uncomment when this product registers AI features in
    # `app/services/ai_consent_features.py` (each product owns its
    # consent catalog — see KB § PATTERNS/lgpd.md § 9):
    # consent_features="app.services.ai_consent_features",
)
