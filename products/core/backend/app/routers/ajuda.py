"""Assistente de ajuda do Core — the always-available help-chat bubble (seed organ `noctusai_lib.domain.help_chat`).

  POST /api/ajuda/chat        (SSE stream; auth required)
  POST /api/ajuda/avaliacao   (end-of-attendance rating 1-5, 204)

The knowledge file (`app/knowledge/guia-core.md`) is the assistant's ENTIRE knowledge: when a Core page or rule changes,
the guide changes in the same commit. A missing/empty file fails startup. The assistant's prompt template and model
are the prompt-registry row `suporte.ajuda_chat` (public.plataforma_agentes, seeded once by a core migration, edited in the UI). The AI call runs on the PLATFORM key and is
charged to the caller's org through `public.ai_usage` (feature `suporte.chat`); an unconfigured/exhausted budget answers
503/429 and the bubble then offers "Abrir chamado", which never calls AI.
"""
from pathlib import Path

from noctusai_lib.domain.help_chat import create_help_chat_router, make_help_chat_store

from app import database
from app.services.trusted_auth import get_trusted_auth

GUIA_PATH = Path(__file__).resolve().parent.parent / "knowledge" / "guia-core.md"

router = create_help_chat_router(
    product_name="Core",
    product_slug="core",
    knowledge_path=GUIA_PATH,
    store=make_help_chat_store(client_fn=lambda: database.get_admin_client()),
    auth_dependency=get_trusted_auth,
    org_id_from_auth=lambda ctx: str(ctx.org_id),
    user_id_from_auth=lambda ctx: str(ctx.user_id),
    chave="suporte.ajuda_chat",  # prompt + model live in the registry (public.plataforma_agentes) (seed row: pending core migration)
    usage_feature="suporte.chat",
    platform_key=True,
)
