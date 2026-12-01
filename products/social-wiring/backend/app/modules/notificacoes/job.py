"""The notifications dispatcher job: every `TICK_S`, when the idle gate is due, claim + send due notifications.

Interval job on the seed scheduler (breaker source `scheduler:notificacoes_dispatcher`, automatic). Never re-raises into
APScheduler: a failed tick backs the gate off and is logged; a row that failed mid-send is reclaimed when its lease expires.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional

from noctusai_lib.api import scheduler as seed_scheduler

from app.modules.notificacoes.wake import GATE

logger = logging.getLogger(__name__)

JOB_NAME = "notificacoes_dispatcher"
TICK_S = 30


def _segundos_ate(proxima: Optional[str]) -> Optional[float]:
    if not proxima:
        return None
    try:
        quando = datetime.fromisoformat(str(proxima).replace("Z", "+00:00"))
    except ValueError:
        logger.warning("notificacoes: unreadable next due time %r -- using the fallback", proxima)
        return None
    return max(0.0, (quando - datetime.now(timezone.utc)).total_seconds())


async def dispatcher_job(dispatcher=None) -> None:
    if not GATE.due():
        return
    try:
        if dispatcher is None:
            from app.modules.notificacoes.servico import build_dispatcher

            dispatcher = build_dispatcher()
        rel = await dispatcher.processar()
    except Exception:  # noqa: BLE001 - logged with context, backs off; never kills the scheduler
        logger.exception("notificacoes: dispatcher tick failed -- backing off")
        GATE.failed(base_s=TICK_S)
        return
    if rel.reivindicadas:
        logger.info("notificacoes: dispatcher sent a batch %s", rel.resultados)
        GATE.busy()
    else:
        GATE.idle(next_due_in_s=_segundos_ate(rel.proxima))


def configure() -> None:
    """Register the job (idempotent). Called from `app.main` before the scheduler starts."""
    # poll-budget: 30s ticks; 0 calls/tick idle (gate), 1 RPC (ntf_reivindicar) when probing; worst 288/day idle (probe every 5 min or at the next due notification, scheduling wakes it), +3 reads per claimed notification while sending (config, preferences, membership); errors back off 30s..5min; max added delay 30s for an in-process scheduling, 300s for any other; idle=event
    seed_scheduler.register(JOB_NAME, dispatcher_job, seconds=TICK_S, misfire_grace_time=60)


__all__ = ["JOB_NAME", "TICK_S", "configure", "dispatcher_job"]
