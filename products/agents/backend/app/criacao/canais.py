"""Which agents may run on the ``app`` channel (the in-product chat), and WITH WHICH EXECUTOR, declared in ONE place.

The ``app`` channel is NOT open to every agent: an agent listed here is reachable on it and nowhere else, and each one
declares its own executor (the Diretor de Criacao has no lead, no WhatsApp line and none of Julia's machinery; Bia is
streamed and has its own route). The channel was once hard-wired to the Diretor; the registry is what lets a second
in-product agent exist without the route knowing either of them. A new in-product agent is added by adding its key here,
in the same change as its tests.

``modo`` is how the agent answers: ``json`` = ``POST /api/channels/turns`` (one JSON reply, the executor runs inside
that route); ``sse`` = the agent has its OWN route and streams frames (the generic route refuses it with
``403 canal_nao_permitido``, like any agent that does not declare ``json`` there)."""
from __future__ import annotations

import importlib
from dataclasses import dataclass
from typing import Any, Callable, Literal

CANAL_APP = "app"


@dataclass(frozen=True)
class ExecutorApp:
    modo: Literal["json", "sse"]
    #: ``"package.module:function"``, resolved lazily (the executors read helpers of the route module: no import cycle)
    executor: str

    def carregar(self) -> Callable[..., Any]:
        modulo, _, nome = self.executor.partition(":")
        return getattr(importlib.import_module(modulo), nome)


#: The platform definitions' keys that run on the ``app`` channel, matched on the CANONICAL key (a legacy alias cannot
#: slip past it).
EXECUTORES_CANAL_APP: dict[str, ExecutorApp] = {
    "diretor-de-criacao": ExecutorApp("json", "app.criacao.canal_app:executar_turno_app"),
    "bia": ExecutorApp("sse", "app.assistente_interno.turno:preparar_turno"),
}

#: The keys answered through the generic JSON route (kept under its old name: the route, the eval driver and the schema docs read it).
AGENTES_CANAL_APP: frozenset[str] = frozenset(k for k, e in EXECUTORES_CANAL_APP.items() if e.modo == "json")


def agente_aceita_canal_app(agent_key: str) -> bool:
    """Does ``POST /api/channels/turns`` serve this agent on ``app``? (Streamed agents have their own route.)"""
    return agent_key in AGENTES_CANAL_APP


def executor_canal_app(agent_key: str) -> ExecutorApp | None:
    return EXECUTORES_CANAL_APP.get(agent_key)


__all__ = [
    "AGENTES_CANAL_APP", "CANAL_APP", "EXECUTORES_CANAL_APP", "ExecutorApp", "agente_aceita_canal_app", "executor_canal_app",
]
