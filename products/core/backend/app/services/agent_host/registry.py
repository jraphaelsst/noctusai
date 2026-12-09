"""Core's registry of the always-on agents it hosts: one `AgentRegistry` (the seed's, `noctusai_lib.domain.agent_inbox.host`) holding
core's agents, and the three functions the rest of core calls. An unknown key fails loudly (`UnknownAgent`), never to a default agent."""
from __future__ import annotations

from noctusai_lib.domain.agent_inbox.host import AgentParts, AgentRegistry, AgentSpec, UnknownAgent

REGISTRY = AgentRegistry(host_name="core")


def register_agent(spec: AgentSpec) -> None:
    REGISTRY.register(spec)


def get_agent(key: str) -> AgentSpec:
    return REGISTRY.get(key)


def agent_keys() -> tuple[str, ...]:
    return REGISTRY.keys()


__all__ = ["AgentParts", "AgentSpec", "REGISTRY", "UnknownAgent", "agent_keys", "get_agent", "register_agent"]
