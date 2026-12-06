"""The notice outbox consumer as a seed-scheduler cron job (each run already sits under the Supabase request breaker's
`source_scope("job:<name>")`). The request path only enqueues (`AvisoService.preparar`); this is the ONLY sender.
"""
from __future__ import annotations

import logging

from noctusai_lib.api import scheduler as seed_scheduler

logger = logging.getLogger(__name__)

JOB_AVISOS, CRON_AVISOS = "processos_avisos_drenar", "* * * * *"


async def drenar_avisos() -> None:
    # poll-budget: cron poll every 60s; 1 calls/tick when idle (select of pending notices, partial index); worst 1440/day idle; per pending notice ~5 calls (claim, prefs, phone, send, ledger) up to 50 per tick; idle=cron
    from app.modules.processos.deps import get_servico

    try:
        tally = await get_servico().avisos.drenar(50)
    except Exception as exc:  # noqa: BLE001 -- logged loud; the next tick retries (rows stay pendente)
        logger.error("processos avisos: drain failed: %s", exc, exc_info=True)
        return
    if tally:
        logger.info("processos avisos: %s", tally)


def configure() -> None:
    seed_scheduler.register(JOB_AVISOS, drenar_avisos, cron=CRON_AVISOS)
