"""Suporte + Assistente de ajuda de Social Wiring — the help bubble's chat and the support tickets (seed organs).

  /api/ajuda/*     help-chat organ (prompt + model: registry row `suporte.ajuda_chat`; SSE answer from `app/knowledge/guia-social-wiring.md`; platform AI key, billed to the org's credits)
  /api/suporte/*   tickets organ (tier org): open / follow / rate; an org admin only VIEWS colleagues' tickets
The triage of every org's tickets is Core's (`/api/admin/suporte`); a ticket opened here carries produto='social-wiring'.
Contract: project-history/plans/suporte/CONTRACT-suporte-chamados.md. A missing guide fails startup.
"""
from pathlib import Path

from noctusai_lib.domain.help_chat import create_help_chat_router, make_help_chat_store
from noctusai_lib.domain.suporte import create_suporte_router, make_suporte_store

from app.dependencies import get_current_user_org, get_core_client

GUIA_PATH = Path(__file__).resolve().parent / "knowledge" / "guia-social-wiring.md"

# (user, token, org_id) -- the product's trusted-org dependency.
_user_id = lambda auth: str(auth[0].id)  # noqa: E731
_org_id = lambda auth: str(auth[2])  # noqa: E731

ajuda_router = create_help_chat_router(
    product_name="Social Wiring",
    product_slug="social-wiring",
    knowledge_path=GUIA_PATH,
    store=make_help_chat_store(client_fn=lambda: get_core_client()),
    auth_dependency=get_current_user_org,
    org_id_from_auth=_org_id,
    user_id_from_auth=_user_id,
    chave="suporte.ajuda_chat",  # prompt + model live in the registry (public.plataforma_agentes) (seed row: pending core migration)
    usage_feature="suporte.chat",
    platform_key=True,
)

suporte_router = create_suporte_router(
    product_slug="social-wiring",
    store=make_suporte_store(client_fn=lambda: get_core_client()),
    auth_dependency=get_current_user_org,
    org_id_from_auth=_org_id,
    user_id_from_auth=_user_id,
)
