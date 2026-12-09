"""`agent_key -> AgentSpec`: the one place that says which always-on agents core hosts and how each is built.

An unknown key fails loudly (`UnknownAgent`), never to a default agent. The agent organ's `tick` takes ONE handler, decider and sink,
so the host builds one service per agent from its spec.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Optional

from noctusai_lib.domain.agent_inbox import AgentInboxConfig, Handler, SendDecider
from noctusai_lib.domain.agent_inbox.delivery import Provider


class UnknownAgent(KeyError):
    """The host was asked for an agent it does not host."""


@dataclass(frozen=True)
class AgentParts:
    """What an agent contributes: its handler, its send policy and the provider that delivers an approved send."""

    handler: Handler
    decider: SendDecider
    provider: Provider
    #: optional: `admit(candidates) -> (kept, skipped_counts)`, the agent's say over which collected events are filed at all
    admit: Optional[Callable[[Any], Any]] = None


@dataclass(frozen=True)
class AgentSpec:
    key: str
    destino: str          # the outbox destination its sends use
    operacao: str         # the outbox operation
    config: AgentInboxConfig
    #: `build(deps)`: `deps` is `agent_host.wiring.HostDeps` (the db client, the clock, readers of the host's own state)
    build: Callable[[Any], AgentParts]


_SPECS: dict[str, AgentSpec] = {}


def register_agent(spec: AgentSpec) -> None:
    if spec.key in _SPECS:
        raise ValueError(f"agent {spec.key!r} is already registered")
    _SPECS[spec.key] = spec


def get_agent(key: str) -> AgentSpec:
    try:
        return _SPECS[key]
    except KeyError:
        raise UnknownAgent(f"core does not host an agent named {key!r}") from None


def agent_keys() -> tuple[str, ...]:
    return tuple(sorted(_SPECS))
