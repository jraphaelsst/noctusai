"""Suporte (chamados) — Core's mounting of the seed organ `noctusai_lib.domain.suporte`.

  /api/suporte/*        tier org      — a member opens / follows their tickets; an org admin views the org's
  /api/admin/suporte/*  tier platform — the NoctusAI team's triage of every org's tickets (Core only)

Contract: project-history/plans/suporte/CONTRACT-suporte-chamados.md. Everything behavioural lives in the seed.
"""
from __future__ import annotations

from noctusai_lib.domain.suporte import create_suporte_router, create_suporte_triagem_router, make_suporte_store

from app import database
from app.services.trusted_auth import get_trusted_auth, require_platform_admin_dep

store = make_suporte_store(client_fn=lambda: database.get_admin_client())

router = create_suporte_router(
    product_slug="core",
    store=store,
    auth_dependency=get_trusted_auth,
    org_id_from_auth=lambda ctx: ctx.org_id,
    user_id_from_auth=lambda ctx: ctx.user_id,
)

triagem_router = create_suporte_triagem_router(
    product_slug="core",
    store=store,
    platform_admin_dependency=require_platform_admin_dep,
    user_id_from_auth=lambda ctx: ctx.user_id,
)
