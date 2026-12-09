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
from noctusai_lib.domain.agent_inbox.host import UnsupportedSendMode, open_host
from noctusai_lib.domain.agent_inbox.host import check_send_mode as seed_check_send_mode
from noctusai_lib.primitives.timeutil import now_utc

from app.services.agent_host.registry import REGISTRY
from app.services.agent_host.wiring import SCHEMA, AgentHost
from app.services.platform_watch.spec import ensure_registered
from app.services.platform_watch.sources import AGENT_KEY, SupabaseWatchReader, collect

logger = logging.getLogger(__name__)
_WORKER = f"core:{uuid.uuid4().hex[:8]}"
SUPPORTED_MODES = ("quiet", "auto")
__all__ = ["SUPPORTED_MODES", "UnsupportedSendMode", "check_send_mode", "run_tick"]  # UnsupportedSendMode: the job's public name


def check_send_mode(mode: str) -> None:
    """Raise `UnsupportedSendMode` unless the watch has this mode. The admin write that sets the mode (S5) must call it BEFORE writing,
    so an unsupported mode can never be stored. (Migration 129's CHECK is the ORGAN's list, shared by every agent, and stays as it is.)"""
    seed_check_send_mode(mode, SUPPORTED_MODES, "the platform watch")


async def run_tick(*, db: Any, pepper: Optional[str], clock: Callable[[], datetime] = now_utc, host: Optional[AgentHost] = None) -> dict:
    """`host` is for tests (a host already built on Fakes); production builds its own after the switch check."""
    ensure_registered()
    # SWITCH FIRST (the seed's `open_host`): off => no host is built and no pepper is read; an unsupported mode is refused before anything is collected
    opened = await asyncio.to_thread(
        open_host, AGENT_KEY, registry=REGISTRY, schema=SCHEMA, db=db, pepper=pepper, supported_modes=SUPPORTED_MODES,
        agent_label="the platform watch", clock=clock, host=host)
    if opened is None:
        raise SkipRun("vigia desligado")
    host = opened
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
