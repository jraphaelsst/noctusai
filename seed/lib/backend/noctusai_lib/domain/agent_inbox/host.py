"""The always-on agent HOST: what a product needs to run ONE agent on the agent-inbox organ, lifted out of core so a second product
(and the third pilot) wires an agent instead of copying the host.

A product brings: its own `AgentRegistry` (`agent_key -> AgentSpec`), its schema, and the agent's parts (handler, send policy, provider).
The host brings: the fixed org per agent, the three organs (approvals, outbox, agent inbox) built in the one order that breaks their
cycle, the tombstone pepper rule, the SWITCH-FIRST read, the supported-modes refusal and the asleep-products helper.

* One fixed org per agent (`host_org_id`, a uuid5) by default, or a real org passed as `org_id`. It is a stable scope key, not a join
  to `organizations` (the organ SQL has no FK to it).
* The pepper is required to BUILD the host, and the host is built by the job each tick, never at boot: a missing or short value fails
  that job loudly (`PepperMissing`, naming the key, never a value) and the product keeps serving.
* `open_host` reads the switch FIRST. Off (or no row) returns `None` before the host is built, so an unconfigured pepper is silent while
  the agent is off. An unsupported send mode raises `UnsupportedSendMode` (loud, never a silent downgrade).
* Build order: empty `HandlerRegistry` -> `OutboxService` -> sink -> `AgentInboxService` -> register `AgentSendDelivery` (which needs
  the service) on the registry.

    registry = AgentRegistry(host_name="social-wiring")
    registry.register(AgentSpec(key="reminders", destino="whatsapp", operacao="avisar", config=CONFIG, build=build))
    host = open_host("reminders", registry=registry, schema="social_wiring", db=db, pepper=pepper,
                     supported_modes=("quiet", "auto"), agent_label="the reminders agent")
    if host is None:
        raise SkipRun("agent off")
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any, Callable, Iterable, Optional

from noctusai_lib.domain.approvals import ApprovalService, ApprovalsConfig, build_approvals_store
from noctusai_lib.domain.outbox import HandlerRegistry, OutboxConfig, OutboxService, build_outbox_store
from noctusai_lib.primitives.timeutil import now_utc

from .config import AgentInboxConfig
from .decider import SendDecider
from .delivery import AgentSendDelivery, Provider
from .service import AgentInboxService, Handler
from .sink import OutboxSendSink
from .store import T_SWITCHES, build_agent_inbox_store

PEPPER_ENV_KEY = "AGENT_INBOX_TOMBSTONE_PEPPER"
_NAMESPACE = uuid.UUID("6ba7b811-9dad-11d1-80b4-00c04fd430c8")  # uuid.NAMESPACE_URL


class UnknownAgent(KeyError):
    """The host was asked for an agent it does not host."""


class PepperMissing(RuntimeError):
    """The tombstone pepper is unset or shorter than the organ's minimum. Names the KEY only, never a value."""


class UnsupportedSendMode(RuntimeError):
    """The owner set a mode this agent does not have. Loud, never a silent downgrade."""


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
    #: `build(deps)`: `deps` is `HostDeps` (the db client, the clock, readers of the host's own state)
    build: Callable[[Any], AgentParts]


class AgentRegistry:
    """`agent_key -> AgentSpec`: the one place a product says which always-on agents it hosts and how each is built. An unknown key fails
    loudly (`UnknownAgent`), never to a default agent. The organ's `tick` takes ONE handler, decider and sink, so the host builds one
    service per agent from its spec."""

    def __init__(self, host_name: str = "this product") -> None:
        self._host_name = host_name
        self._specs: dict[str, AgentSpec] = {}

    def register(self, spec: AgentSpec) -> None:
        if spec.key in self._specs:
            raise ValueError(f"agent {spec.key!r} is already registered")
        self._specs[spec.key] = spec

    def get(self, key: str) -> AgentSpec:
        try:
            return self._specs[key]
        except KeyError:
            raise UnknownAgent(f"{self._host_name} does not host an agent named {key!r}") from None

    def keys(self) -> tuple[str, ...]:
        return tuple(sorted(self._specs))


def host_org_id(agent_key: str) -> str:
    """The fixed org the host files this agent's events under (a stable uuid5)."""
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


def read_switch(store: Any, org_id: str, agent_key: str) -> tuple[bool, str]:
    """(enabled, send_mode) in ONE read of the agent's switch row. No row = off, mode `quiet`."""
    rows = store.tables.select(T_SWITCHES, org_id, eq={"agent_key": agent_key})
    return (bool(rows[0]["enabled"]), str(rows[0]["send_mode"])) if rows else (False, "quiet")


def switch_state(db: Any, *, config: AgentInboxConfig, org_id: str, agent_key: str) -> tuple[bool, str]:
    """The agent's switch, read straight from the table (no pepper needed, no host built)."""
    return read_switch(build_agent_inbox_store(config, supabase_client=db), org_id, agent_key)


def check_send_mode(mode: str, supported: Iterable[str], agent_label: str) -> None:
    """Raise `UnsupportedSendMode` unless the agent has this mode. The job calls it on every tick; the admin write that sets the mode must
    call it BEFORE writing, so an unsupported mode can never be stored (the organ's own CHECK is shared by every agent)."""
    modes = tuple(supported)
    if mode not in modes:
        raise UnsupportedSendMode(f"send_mode {mode!r} is not supported by {agent_label} (supported: {', '.join(modes)})")


def build_host(agent_key: str, *, registry: AgentRegistry, schema: str, db: Any, pepper: Optional[str], use_fake: bool = False,
               clock: Optional[Callable[[], datetime]] = None, config: Optional[AgentInboxConfig] = None,
               spec: Optional[AgentSpec] = None, org_id: Optional[str] = None) -> AgentHost:
    """`spec` is the test seam (an agent wired with other providers); production resolves it from the registry. `org_id` is the host's org
    choice: omitted = the fixed uuid5 of the agent; pass a real org to file the agent's events under it."""
    spec = spec or registry.get(agent_key)  # an unknown agent is a loud error before anything is built
    secret = require_pepper(pepper)
    clock = clock or now_utc
    org = org_id or host_org_id(agent_key)
    cfg = replace(config or spec.config, schema=schema, tombstone_pepper=secret)

    approvals_cfg = ApprovalsConfig(schema=schema)
    approvals = ApprovalService(build_approvals_store(approvals_cfg, use_fake=use_fake, supabase_client=db), approvals_cfg)
    out_cfg = OutboxConfig(schema=schema)
    handlers = HandlerRegistry()
    holder: dict[str, Any] = {}
    # The outbox only releases a message while the agent's own switch is on; with no switch every message stays `retido`.
    outbox = OutboxService(build_outbox_store(out_cfg, use_fake=use_fake, supabase_client=db), out_cfg, handlers,
                           switch=lambda o, d, op: holder["inbox"].is_enabled(o, agent_key), clock=clock)
    sink = OutboxSendSink(outbox, destino=spec.destino, operacao=spec.operacao)
    store = build_agent_inbox_store(cfg, use_fake=use_fake, supabase_client=db)

    def send_mode() -> str:
        return read_switch(store, org, agent_key)[1]

    deps = HostDeps(db=db, org_id=org, clock=clock, get_inbox=lambda: holder["inbox"], get_outbox=lambda: outbox, send_mode=send_mode)
    parts = spec.build(deps)
    inbox = AgentInboxService(store, cfg, approvals=approvals, decider=parts.decider, sink=sink, clock=clock)
    holder["inbox"] = inbox
    handlers.register(AgentSendDelivery(inbox, parts.provider, destino=spec.destino, operacao=spec.operacao))
    return AgentHost(spec=spec, org_id=org, inbox=inbox, outbox=outbox, handler=parts.handler, store=store, send_mode=send_mode, admit=parts.admit)


def open_host(agent_key: str, *, registry: AgentRegistry, schema: str, db: Any, pepper: Optional[str], supported_modes: Iterable[str],
              agent_label: str, clock: Optional[Callable[[], datetime]] = None, host: Optional[AgentHost] = None,
              org_id: Optional[str] = None) -> Optional[AgentHost]:
    """The tick's entry, SWITCH FIRST: ONE read of the switch, and only when it is on is the host built (which needs the pepper).
    Returns `None` when the agent is off (the caller skips the run). An unsupported mode raises before anything else is done.
    `host` is for tests (a host already built on Fakes): its own store is read instead."""
    if host is None:
        org = org_id or host_org_id(agent_key)
        enabled, mode = switch_state(db, config=replace(registry.get(agent_key).config, schema=schema), org_id=org, agent_key=agent_key)
        if not enabled:
            return None
        host = build_host(agent_key, registry=registry, schema=schema, db=db, pepper=pepper, clock=clock, org_id=org)
    else:
        enabled, mode = read_switch(host.store, host.org_id, agent_key)
        if not enabled:
            return None
    check_send_mode(mode, supported_modes, agent_label)
    return host


def active_product_slugs(db: Any, *, host_slug: str, catalog_schema: Optional[str] = "public") -> set[str]:
    """Catalog-active products (`public.products.ativo`) plus the hosting product itself. An asleep product (`ativo=false`) is not in it:
    an agent that reads or reports on a product asks this first. The catalog lives in `public`: a product's admin client is usually pinned
    to its own schema, so the read is addressed to `catalog_schema` explicitly (`None` = use the client as given, for a client already on `public`)."""
    scoped = db.schema(catalog_schema) if catalog_schema else db
    rows = scoped.table("products").select("slug, ativo").execute().data or []
    return {str(r["slug"]) for r in rows if r.get("ativo") and r.get("slug")} | {host_slug}
