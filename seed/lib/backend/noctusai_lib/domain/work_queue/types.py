"""Work-queue vocabulary -- the closed enums of a demand and the ONE transition table both the SQL and the Fake obey.

A demand (`demanda`) is a unit of operational work: someone asked for something (`origem`, `solicitante_*`), about something
(`assunto_*`), on one front (`frente`, a key of the access_fronts catalog), at a level of urgency (`nivel` 1-4), owned by a
PRINCIPAL (`responsavel_kind` user|agent + `responsavel_id`). Its `situacao` is a projection of its events: every intent is one
immutable intent-named event (`KB § PATTERNS/architect/event-oriented-architecture.md`); the latest event's `situacao_para`
always equals the row's `situacao` (`projection.reconcile` proves it).

`INTENTS` is the single source of truth for what each intent may do to the situacao: `sql.py` generates one RPC per intent
from it and `store.FakeWorkQueueLedger` reads the very same table, so the two cannot drift on transitions.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Final, Optional

ORIGENS: Final[tuple[str, ...]] = ("whatsapp", "email", "plataforma", "sistema", "reuniao", "agente")
SOLICITANTE_TIPOS: Final[tuple[str, ...]] = ("corretor", "cliente", "proprietario", "condominio", "agencia", "interno")
ASSUNTO_TIPOS: Final[tuple[str, ...]] = ("imovel", "lead", "campanha", "outro")

NIVEL_IMEDIATO: Final = 1
NIVEL_NO_DIA: Final = 2
NIVEL_PROGRAMADO: Final = 3
NIVEL_PERIODICO: Final = 4
#: nivel -> its stable machine label (the org edits the display label and the default deadline in `dem_niveis`).
NIVEIS: Final[dict[int, str]] = {
    NIVEL_IMEDIATO: "imediato",
    NIVEL_NO_DIA: "no_dia",
    NIVEL_PROGRAMADO: "programado",
    NIVEL_PERIODICO: "periodico",
}

SITUACAO_ABERTO: Final = "aberto"
SITUACAO_AGUARDANDO: Final = "aguardando_terceiro"
SITUACAO_CONCLUIDO: Final = "concluido"
SITUACAO_CANCELADO: Final = "cancelado"
SITUACOES: Final[tuple[str, ...]] = (SITUACAO_ABERTO, SITUACAO_AGUARDANDO, SITUACAO_CONCLUIDO, SITUACAO_CANCELADO)
ABERTAS: Final[tuple[str, ...]] = (SITUACAO_ABERTO, SITUACAO_AGUARDANDO)
ENCERRADAS: Final[tuple[str, ...]] = (SITUACAO_CONCLUIDO, SITUACAO_CANCELADO)

#: A principal is whoever can own or act on a demand: a platform user or an agent (its `agent_key`).
PRINCIPAL_USER: Final = "user"
PRINCIPAL_AGENT: Final = "agent"
PRINCIPAL_KINDS: Final[tuple[str, ...]] = (PRINCIPAL_USER, PRINCIPAL_AGENT)
#: Who may be recorded as the ACTOR of an event: a principal, or an automation/integration (`sistema`).
ATOR_SISTEMA: Final = "sistema"
ATOR_KINDS: Final[tuple[str, ...]] = (*PRINCIPAL_KINDS, ATOR_SISTEMA)

EVENTO_CRIADA: Final = "criada"


@dataclass(frozen=True)
class IntentSpec:
    """One lifecycle intent: the event it appends, the RPC suffix, where it may start and where it leaves the demand.

    Order of evaluation (SQL and Fake alike): the demand is in `replay_em` => `replayed` (no event); it is not in `de` =>
    refused `transicao_invalida`; else the intent's own field rules run and the row moves to `para` (None = unchanged).
    """

    evento: str
    rpc: str
    de: tuple[str, ...]
    para: Optional[str] = None
    replay_em: tuple[str, ...] = ()


INTENTS: Final[dict[str, IntentSpec]] = {
    spec.evento: spec
    for spec in (
        IntentSpec("triada", "triar", ABERTAS),
        IntentSpec("atribuida", "atribuir", ABERTAS),
        IntentSpec("reatribuida", "reatribuir", ABERTAS),
        IntentSpec("proxima_acao_definida", "definir_proxima_acao", ABERTAS),
        IntentSpec("aguardando_terceiro", "aguardar_terceiro", (SITUACAO_ABERTO,), SITUACAO_AGUARDANDO, (SITUACAO_AGUARDANDO,)),
        IntentSpec("retorno_registrado", "registrar_retorno", ABERTAS, SITUACAO_ABERTO),
        IntentSpec("retorno_cobrado", "cobrar_retorno", (SITUACAO_AGUARDANDO,)),
        IntentSpec("concluida", "concluir", ABERTAS, SITUACAO_CONCLUIDO, (SITUACAO_CONCLUIDO,)),
        IntentSpec("reaberta", "reabrir", ENCERRADAS, SITUACAO_ABERTO, ABERTAS),
        IntentSpec("cancelada", "cancelar", ABERTAS, SITUACAO_CANCELADO, (SITUACAO_CANCELADO,)),
        IntentSpec("proposta_agente", "propor_agente", ABERTAS),
    )
}
EVENTOS: Final[tuple[str, ...]] = (EVENTO_CRIADA, *INTENTS)
#: RPC suffixes: `criar` + one per intent.
RPC_CRIAR: Final = "criar"
RPC_NAMES: Final[tuple[str, ...]] = (RPC_CRIAR, *(s.rpc for s in INTENTS.values()))

SLUG_RE: Final = re.compile(r"^[a-z][a-z0-9_]*$")

__all__ = [
    "ABERTAS", "ASSUNTO_TIPOS", "ATOR_KINDS", "ATOR_SISTEMA", "ENCERRADAS", "EVENTOS", "EVENTO_CRIADA", "INTENTS", "IntentSpec",
    "NIVEIS", "NIVEL_IMEDIATO", "NIVEL_NO_DIA", "NIVEL_PERIODICO", "NIVEL_PROGRAMADO", "ORIGENS", "PRINCIPAL_AGENT",
    "PRINCIPAL_KINDS", "PRINCIPAL_USER", "RPC_CRIAR", "RPC_NAMES", "SITUACAO_ABERTO", "SITUACAO_AGUARDANDO", "SITUACAO_CANCELADO",
    "SITUACAO_CONCLUIDO", "SITUACOES", "SLUG_RE", "SOLICITANTE_TIPOS",
]
