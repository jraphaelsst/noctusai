"""Build the always-on agent host: approvals + outbox + agent inbox on core's own database, for ONE hosted agent.

* One fixed org per agent (`host_org_id`): a stable scope key, not a join to `organizations` (the organ SQL has no FK to it).
* The pepper (`AGENT_INBOX_TOMBSTONE_PEPPER`) is required to BUILD the host, and the host is built by the job, never at boot: a missing
  or short value fails that job loudly (`PepperMissing`, naming the key, never a value) and core keeps serving.
* Build order breaks the organs' cycle: empty `HandlerRegistry` -> `OutboxService` -> sink -> `AgentInboxService` -> register
  `AgentSendDelivery` (which needs the service) on the registry.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any, Callable, Optional

from noctusai_lib.domain.agent_inbox import (
    AgentInboxConfig, AgentInboxService, AgentSendDelivery, OutboxSendSink, build_agent_inbox_store,
)
from noctusai_lib.domain.agent_inbox.store import T_SWITCHES
from noctusai_lib.domain.approvals import ApprovalService, ApprovalsConfig, build_approvals_store
from noctusai_lib.domain.outbox import HandlerRegistry, OutboxConfig, OutboxService, build_outbox_store
from noctusai_lib.primitives.timeutil import now_utc

from .registry import AgentSpec, get_agent

SCHEMA = "public"
PEPPER_ENV_KEY = "AGENT_INBOX_TOMBSTONE_PEPPER"
_NAMESPACE = uuid.UUID("6ba7b811-9dad-11d1-80b4-00c04fd430c8")  # uuid.NAMESPACE_URL


class PepperMissing(RuntimeError):
    """The tombstone pepper is unset or shorter than the organ's minimum. Names the KEY only, never a value."""


def host_org_id(agent_key: str) -> str:
    """The fixed org the host files this agent's events under (a stable uuid5, pinned by a test)."""
    return str(uuid.uuid5(_NAMESPACE, f"agents.noctusai.com/{agent_key}"))


def require_pepper(value: Optional[str]) -> str:
    pepper = (value or "").strip()
    if len(pepper) < 16:
        raise PepperMissing(f"{PEPPER_ENV_KEY} is not set (or is shorter than 16 characters): the agent host refuses to run without it")
    return pepper


@dataclass
class HostDeps:
    """What an agent's `build` may use. `inbox` / `outbox` / `send_mode` resolve once the host is built (the readers are lazy)."""

    db: Any
    org_id: str
    clock: Callable[[], datetime]
    get_inbox: Callable[[], AgentInboxService]
    get_outbox: Callable[[], OutboxService]
    send_mode: Callable[[], str]


@dataclass
class AgentHost:
    spec: AgentSpec
    org_id: str
    inbox: AgentInboxService
    outbox: OutboxService
    handler: Any
    store: Any
    send_mode: Callable[[], str]
    admit: Optional[Callable[[Any], Any]] = None


def build_host(agent_key: str, *, db: Any, pepper: Optional[str], use_fake: bool = False, clock: Optional[Callable[[], datetime]] = None,
               config: Optional[AgentInboxConfig] = None, spec: Optional[AgentSpec] = None) -> AgentHost:
    """`spec` is the test seam (an agent wired with other providers); production resolves it from the registry."""
    spec = spec or get_agent(agent_key)  # an unknown agent is a loud error before anything is built
    secret = require_pepper(pepper)
    clock = clock or now_utc
    org = host_org_id(agent_key)
    cfg = replace(config or spec.config, schema=SCHEMA, tombstone_pepper=secret)

    approvals = ApprovalService(build_approvals_store(ApprovalsConfig(schema=SCHEMA), use_fake=use_fake, supabase_client=db),
                                ApprovalsConfig(schema=SCHEMA))
    out_cfg = OutboxConfig(schema=SCHEMA)
    registry = HandlerRegistry()
    holder: dict[str, Any] = {}
    # The outbox only releases a message while the agent's own switch is on; with no switch every message stays `retido`.
    outbox = OutboxService(build_outbox_store(out_cfg, use_fake=use_fake, supabase_client=db), out_cfg, registry,
                           switch=lambda o, d, op: holder["inbox"].is_enabled(o, agent_key), clock=clock)
    sink = OutboxSendSink(outbox, destino=spec.destino, operacao=spec.operacao)
    store = build_agent_inbox_store(cfg, use_fake=use_fake, supabase_client=db)

    def send_mode() -> str:
        rows = store.tables.select(T_SWITCHES, org, eq={"agent_key": agent_key})
        return str(rows[0]["send_mode"]) if rows else "quiet"

    deps = HostDeps(db=db, org_id=org, clock=clock, get_inbox=lambda: holder["inbox"], get_outbox=lambda: outbox, send_mode=send_mode)
    parts = spec.build(deps)
    inbox = AgentInboxService(store, cfg, approvals=approvals, decider=parts.decider, sink=sink, clock=clock)
    holder["inbox"] = inbox
    registry.register(AgentSendDelivery(inbox, parts.provider, destino=spec.destino, operacao=spec.operacao))
    return AgentHost(spec=spec, org_id=org, inbox=inbox, outbox=outbox, handler=parts.handler, store=store, send_mode=send_mode, admit=parts.admit)
