"""Registers the platform watch with the agent host."""
from __future__ import annotations

from typing import Callable

from noctusai_lib.domain.agent_inbox import AgentInboxConfig
from noctusai_lib.domain.notification_catalog import notify_owner

from app.services.agent_host.registry import AgentParts, AgentSpec, agent_keys, register_agent
from app.services.agent_host.wiring import HostDeps
from app.services.platform_watch.owner_provider import make_owner_provider
from app.services.platform_watch.rules import DbFacts, PlatformWatchDecider, PlatformWatchHandler
from app.services.platform_watch.sources import AGENT_KEY, SupabaseWatchReader

DESTINO, OPERACAO = "dono", "avisar"
# 60 runs per subject a day, 100 for the agent. The collection files no event for a subject already told in 24 h (see `DbFacts.admit`),
# so a handful of chronic failures never uses the budget up.
CONFIG = AgentInboxConfig(schema="public", daily_run_cap=60, agent_daily_run_cap=100)


def make_spec(notify: Callable[..., object] = notify_owner) -> AgentSpec:
    """`notify` is the seam tests use to run the real `notify_owner` on Fakes; the default is the production one."""
    def build(deps: HostDeps) -> AgentParts:
        reader = SupabaseWatchReader(deps.db)
        facts = DbFacts(reader, deps.get_inbox, deps.get_outbox, deps.org_id, DESTINO, deps.clock, deps.send_mode)
        handler = PlatformWatchHandler(facts, deps.clock)
        return AgentParts(handler=handler, decider=PlatformWatchDecider(deps.send_mode),
                          provider=make_owner_provider(notify, asleep=facts.asleep), admit=handler.admit)
    return AgentSpec(key=AGENT_KEY, destino=DESTINO, operacao=OPERACAO, config=CONFIG, build=build)


SPEC = make_spec()


def ensure_registered() -> None:
    """Idempotent: the job (and the tests) may call it any number of times."""
    if AGENT_KEY not in agent_keys():
        register_agent(SPEC)
