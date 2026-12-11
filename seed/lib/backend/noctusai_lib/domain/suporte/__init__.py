"""Suporte -- support tickets ("chamados") opened from the in-app help bubble or directly (spec: Suporte v1).

Backend half of the organ; the frontend half is `components/suporte` in `@noctusai/lib`. Every product that has the
help-chat bubble mounts `create_suporte_router(...)` (tier `org`); Core also mounts `create_suporte_triagem_router(...)`
(tier `platform`) for the NoctusAI team. State + events: the seed `transition_log`. Contract:
`project-history/plans/suporte/CONTRACT-suporte-chamados.md`.
"""
from . import config
from .lifecycle import (
    ACTOR_KINDS, CATEGORIAS, ESTADOS, MOTIVOS_FECHAMENTO, MOTIVOS_RESOLUCAO, ORIGENS, PRIORIDADES, TRANSICOES, SuporteErro, pode_transicionar,
)
from .router import create_suporte_router
from .router_triagem import create_suporte_triagem_router
from .service import Ator, SuporteService
from .store import (
    CHAMADO_LOG, FakeSuporteStore, Perfil, SuporteStore, SupabaseSuporteStore, make_suporte_store,
)

__all__ = [
    "ACTOR_KINDS", "CATEGORIAS", "CHAMADO_LOG", "ESTADOS", "MOTIVOS_FECHAMENTO", "MOTIVOS_RESOLUCAO", "ORIGENS", "PRIORIDADES", "TRANSICOES",
    "Ator", "FakeSuporteStore", "Perfil", "SuporteErro", "SuporteService", "SuporteStore", "SupabaseSuporteStore", "config",
    "create_suporte_router", "create_suporte_triagem_router", "make_suporte_store", "pode_transicionar",
]
