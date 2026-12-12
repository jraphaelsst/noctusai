"""Help chat — the reusable "AI specialist bubble" seam.

A single opt-in router factory (`create_help_chat_router`) that any product
mounts to get a floating, always-available chat where the signed-in user
talks to an AI specialist scoped to THAT product's own knowledge — nothing
else (no customer-data access; knowledge-only). A product enables it with
one `app.include_router(create_help_chat_router(...))` call plus a
knowledge markdown file; the frontend counterpart is
`@noctusai/lib`'s `HelpChatBubble` organ
(`seed/lib/frontend/src/components/help-chat/`).

See `seed/lib/backend/noctusai_lib/domain/help_chat/README.md` for the full
usage guide (knowledge-file format, streaming/error contract, budget +
rate-limit behaviour).
"""
from .contexto_tela import (
    ERROR_TELA_INVALIDA,
    TELA_TIPOS,
    ContextoTela,
    TelaInvalida,
    TelaRef,
    estado_contexto,
    nota_de_contexto,
    rotulo_tela,
    validar_tela,
)
from .frames import (
    FRAME_TIPOS,
    FRAMES_SO_AGENTS,
    FrameGramaticaInvalida,
    formatar_frame,
    validar_gramatica,
)
from .router import HelpChatStreamFn, create_help_chat_router
from .schemas import HelpChatAvaliacaoRequest, HelpChatMessage, HelpChatRequest
from .service import (
    ERROR_IA_INDISPONIVEL,
    ERROR_IA_NAO_CONFIGURADA,
    ERROR_LIMITE_DE_MENSAGENS,
    ERROR_ORCAMENTO_IA_EXCEDIDO,
    HelpChatKnowledgeMissing,
    HelpChatPromptInvalido,
    HelpChatRateLimiter,
    MARCADOR_CONCLUSAO,
    MarcadorFilter,
    build_conversation_messages,
    build_system_prompt,
    load_knowledge,
    render_system_prompt,
)
from .store import (
    FakeHelpChatStore,
    HelpChatConversaAlheia,
    HelpChatStore,
    HelpChatStoreError,
    SupabaseHelpChatStore,
    make_help_chat_store,
)

__all__ = [
    "ERROR_TELA_INVALIDA",
    "TELA_TIPOS",
    "ContextoTela",
    "TelaInvalida",
    "TelaRef",
    "estado_contexto",
    "nota_de_contexto",
    "rotulo_tela",
    "validar_tela",
    "FRAME_TIPOS",
    "FRAMES_SO_AGENTS",
    "FrameGramaticaInvalida",
    "formatar_frame",
    "validar_gramatica",
    "FakeHelpChatStore",
    "HelpChatAvaliacaoRequest",
    "HelpChatConversaAlheia",
    "HelpChatStore",
    "HelpChatStoreError",
    "MARCADOR_CONCLUSAO",
    "MarcadorFilter",
    "SupabaseHelpChatStore",
    "make_help_chat_store",
    "create_help_chat_router",
    "HelpChatStreamFn",
    "HelpChatMessage",
    "HelpChatRequest",
    "HelpChatKnowledgeMissing",
    "HelpChatRateLimiter",
    "build_conversation_messages",
    "build_system_prompt",
    "render_system_prompt",
    "HelpChatPromptInvalido",
    "load_knowledge",
    "ERROR_IA_INDISPONIVEL",
    "ERROR_IA_NAO_CONFIGURADA",
    "ERROR_LIMITE_DE_MENSAGENS",
    "ERROR_ORCAMENTO_IA_EXCEDIDO",
]
