"""``leads`` — social-wiring product module for the Leads surface.

Slice A of the Leads module (``leads-module-PROJECT.md``). Turns the
29-sheet "CONTROLE LEADS" spreadsheet import into a managed CRUD +
analytics + import surface at ``/api/leads/*``.

Seam contract
─────────────
``app/main.py`` iterates ``MODULES`` — a list of zero-arg callables each
returning a ``ModuleRegistration``. This module exposes :func:`register`.
Adding it to the app:

    from app.modules.leads import register as _leads
    MODULES = [..., _leads]

What ``register()`` does
─────────────────────────
Returns the six Leads routers (leads CRUD+facets, analytics, sources,
corretores, import, meta-ingest) under ``/api/leads/...``. No
``standard_routers`` needed beyond what the existing MODULES already
request.
"""
from __future__ import annotations

from typing import Any


def register() -> Any:
    """Return this module's :class:`~app.main.ModuleRegistration`."""
    from app.modules.leads.routers import (
        ad_lead_intake,
        analytics,
        atendentes,
        corretores,
        funil,
        imports,
        leads,
        meta_ingest,
        sources,
        vista_clientes,
        vista_leads,
    )
    from app.modules.leads.relatorios import cadastros_router as relatorios_cadastros_router
    from app.modules.leads.relatorios import router as relatorios_router
    from app.modules.leads.relatorios import scheduler as relatorios_scheduler
    from app.main import ModuleRegistration

    relatorios_scheduler.configure()
    return ModuleRegistration(
        # `leads.router` owns a catch-all `GET/PATCH/DELETE /{lead_id}`
        # under the SAME `/api/leads` prefix every other sub-router here
        # mounts under (`/api/leads/sources`, `/api/leads/analytics`,
        # `/api/leads/import`, `/api/leads/meta-ingest`) —
        # FastAPI/Starlette tries routers in registration order, so
        # `leads.router` MUST be listed LAST or e.g. `GET /api/leads/sources`
        # gets caught by `/{lead_id}` and 422s trying to parse "sources" as
        # a UUID (found exactly this way while building this module's test
        # suite).
        routers=[
            relatorios_router.router,
            relatorios_cadastros_router.router,
            ad_lead_intake.router,
            vista_clientes.router,
            vista_leads.router,
            analytics.router,
            sources.router,
            atendentes.router,
            corretores.router,
            imports.router,
            meta_ingest.router,
            funil.router,
            leads.router,
        ],
        standard_routers=(),
    )


__all__ = ["register"]
