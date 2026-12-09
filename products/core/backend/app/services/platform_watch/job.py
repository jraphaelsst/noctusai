"""One tick of the platform watch, called by core's scheduler job `core_agent_inbox_tick` (every 5 minutes).

Order, and why:
1. SWITCH FIRST (one read: on/off AND the send mode; an `approval` mode is refused loudly). The agent ships OFF (no switch row exists until the owner turns it on). Off => `SkipRun`: nothing is collected, run or
   sent, and the host (which needs the tombstone pepper) is not even built -- so an unconfigured pepper is silent while the agent is
   off and LOUD (`PepperMissing`, an error run in the ledger) the moment the owner turns it on.
2. collect the awake products' failures and missing routines (3 reads), drop what is already told in 24 h (or all of it once the daily limit
   is reached: only when there are candidates) and `receive` each (idempotent: a repeat is no new event);
3. `tick` (timers, sweeps, one run per woken inbox) in a worker thread, then 4. drain the outbox (the only step that can e-mail).
An idle tick therefore costs: 1 switch read + 3 collection reads + the organ's own housekeeping + 1 drain.
"""
from __future__ import annotations

import asyncio
import logging
import uuid
from dataclasses import asdict
from datetime import datetime
from typing import Any, Callable, Optional

from noctusai_lib.api.scheduler import SkipRun
from noctusai_lib.domain.agent_inbox import build_agent_inbox_store
from noctusai_lib.domain.agent_inbox.store import T_SWITCHES
from noctusai_lib.primitives.timeutil import now_utc

from app.services.agent_host.registry import get_agent
from app.services.agent_host.wiring import AgentHost, build_host, host_org_id
from app.services.platform_watch.spec import ensure_registered
from app.services.platform_watch.sources import AGENT_KEY, SupabaseWatchReader, collect

logger = logging.getLogger(__name__)
_WORKER = f"core:{uuid.uuid4().hex[:8]}"
SUPPORTED_MODES = ("quiet", "auto")


class UnsupportedSendMode(RuntimeError):
    """The owner set a mode this agent does not have (it has `quiet` and `auto`). Loud, never a silent downgrade."""


def check_send_mode(mode: str) -> None:
    """Raise `UnsupportedSendMode` unless the agent has this mode. The job calls it on every tick; the admin write that sets the mode
    (S5) must call it BEFORE writing, so an unsupported mode can never be stored. (Migration 129's CHECK is the ORGAN's list, shared by
    every agent, and stays as it is.)"""
    if mode not in SUPPORTED_MODES:
        raise UnsupportedSendMode(f"send_mode {mode!r} is not supported by the platform watch (supported: {', '.join(SUPPORTED_MODES)})")


def read_switch(store: Any) -> tuple[bool, str]:
    """(enabled, send_mode) in ONE read of the agent's switch row. No row = off."""
    rows = store.tables.select(T_SWITCHES, host_org_id(AGENT_KEY), eq={"agent_key": AGENT_KEY})
    return (bool(rows[0]["enabled"]), str(rows[0]["send_mode"])) if rows else (False, "quiet")


def switch_state(db: Any) -> tuple[bool, str]:
    """The agent's switch, read straight from the table (no pepper needed)."""
    return read_switch(build_agent_inbox_store(get_agent(AGENT_KEY).config, supabase_client=db))


async def run_tick(*, db: Any, pepper: Optional[str], clock: Callable[[], datetime] = now_utc, host: Optional[AgentHost] = None) -> dict:
    """`host` is for tests (a host already built on Fakes); production builds its own after the switch check."""
    ensure_registered()
    if host is None:
        enabled, mode = await asyncio.to_thread(switch_state, db)
        if not enabled:
            raise SkipRun("vigia desligado")
        host = build_host(AGENT_KEY, db=db, pepper=pepper, clock=clock)
    else:
        enabled, mode = await asyncio.to_thread(read_switch, host.store)
        if not enabled:
            raise SkipRun("vigia desligado")
    check_send_mode(mode)  # before anything is collected: an `approval` mode would file events nobody can ever approve
    now = clock()
    candidates = await asyncio.to_thread(collect, SupabaseWatchReader(db), now)
    skipped = {"told": 0, "limit": 0}
    if host.admit is not None:
        candidates, skipped = await asyncio.to_thread(host.admit, candidates)
    created = 0
    for cand in candidates:
        res = await asyncio.to_thread(
            host.inbox.receive, host.org_id, AGENT_KEY, cand.subject, kind="alert", source=cand.source, source_id=cand.source_id,
            payload=dict(cand.payload))
        created += int(res.created)
    report = await asyncio.to_thread(host.inbox.tick, host.handler, _WORKER, org_id=host.org_id)
    drained = await host.outbox.drenar()
    if report.errors:  # an organ step failed: surfaced as an error run (the scheduler marks an ERROR log of this run), never swallowed
        logger.error("platform_watch tick: organ steps failed: %s", ",".join(report.errors))
    return {"candidates": len(candidates), "skipped": skipped, "events_created": created, "runs": len(report.runs), "drained": asdict(drained)}
