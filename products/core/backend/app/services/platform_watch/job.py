"""One tick of the platform watch, called by core's scheduler job `core_agent_inbox_tick` (every 5 minutes).

Order, and why:
1. SWITCH FIRST. The agent ships OFF (no switch row exists until the owner turns it on). Off => `SkipRun`: nothing is collected, run or
   sent, and the host (which needs the tombstone pepper) is not even built -- so an unconfigured pepper is silent while the agent is
   off and LOUD (`PepperMissing`, an error run in the ledger) the moment the owner turns it on.
2. collect the awake products' failures and missing routines (3 reads) and `receive` each (idempotent: a repeat is no new event);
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


def switch_is_on(db: Any) -> bool:
    """The agent's switch, read straight from the table (no pepper needed). No row = off."""
    store = build_agent_inbox_store(get_agent(AGENT_KEY).config, supabase_client=db)
    rows = store.tables.select(T_SWITCHES, host_org_id(AGENT_KEY), eq={"agent_key": AGENT_KEY})
    return bool(rows and rows[0]["enabled"])


async def run_tick(*, db: Any, pepper: Optional[str], clock: Callable[[], datetime] = now_utc, host: Optional[AgentHost] = None) -> dict:
    """`host` is for tests (a host already built on Fakes); production builds its own after the switch check."""
    ensure_registered()
    if host is None:
        if not await asyncio.to_thread(switch_is_on, db):
            raise SkipRun("vigia desligado")
        host = build_host(AGENT_KEY, db=db, pepper=pepper, clock=clock)
    elif not host.inbox.is_enabled(host.org_id, AGENT_KEY):
        raise SkipRun("vigia desligado")
    now = clock()
    candidates = await asyncio.to_thread(collect, SupabaseWatchReader(db), now)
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
    return {"candidates": len(candidates), "events_created": created, "runs": len(report.runs), "drained": asdict(drained)}
