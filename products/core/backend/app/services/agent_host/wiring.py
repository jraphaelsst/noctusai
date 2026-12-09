"""Core as the host of always-on agents: the seed's host (`noctusai_lib.domain.agent_inbox.host`) bound to core's registry and its
`public` schema. The mechanism (one fixed org per agent, the three organs, the pepper rule) lives in the seed; this file only fixes
what is core's: the schema and the registry."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Callable, Optional

from noctusai_lib.domain.agent_inbox import AgentInboxConfig
from noctusai_lib.domain.agent_inbox.host import (
    PEPPER_ENV_KEY, AgentHost, AgentSpec, HostDeps, PepperMissing, host_org_id, require_pepper,
)
from noctusai_lib.domain.agent_inbox.host import build_host as _build_host

from .registry import REGISTRY

SCHEMA = "public"


def build_host(agent_key: str, *, db: Any, pepper: Optional[str], use_fake: bool = False, clock: Optional[Callable[[], datetime]] = None,
               config: Optional[AgentInboxConfig] = None, spec: Optional[AgentSpec] = None) -> AgentHost:
    """`spec` is the test seam (an agent wired with other providers); production resolves it from core's registry."""
    return _build_host(agent_key, registry=REGISTRY, schema=SCHEMA, db=db, pepper=pepper, use_fake=use_fake, clock=clock, config=config, spec=spec)


__all__ = ["PEPPER_ENV_KEY", "SCHEMA", "AgentHost", "HostDeps", "PepperMissing", "build_host", "host_org_id", "require_pepper"]
