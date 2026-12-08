"""Intake + ledger purge as seed-scheduler cron jobs (each run sits under the Supabase request breaker's `source_scope("job:<name>")`)."""
from __future__ import annotations

import asyncio
import logging

from noctusai_lib.api import scheduler as seed_scheduler

logger = logging.getLogger(__name__)

JOB_ENTRADA, CRON_ENTRADA = "pre_venda_entrada", "* * * * *"
JOB_PURGA, CRON_PURGA = "pre_venda_idempotencia_purgar", "23 3 * * *"


def _intake():
    from noctusai_lib.domain.event_store import make_event_store

    from app.dependencies import get_scoped_admin_client

    from app.relogio import relogio_do_ambiente

    from .fontes import SupabaseFontes
    from .intake import IntakeServico
    from .repo import SupabaseRepo

    client = get_scoped_admin_client("social_wiring")
    return IntakeServico(store=make_event_store("supabase", client=client), repo=SupabaseRepo(client), fontes=SupabaseFontes(client), clock=relogio_do_ambiente())


async def entrada() -> None:
    # poll-budget: cron poll every 60s; 1 calls/tick when idle (one RPC listing the latest configuration per org; orgs without an active configuration cost nothing more); worst 1440/day idle; per configured org ~3 calls (pending-leads RPC, + per new lead: person attach, one append); every 15th minute +2 per org (open cases, people check); idle=cron
    try:
        tally = await asyncio.to_thread(lambda: _intake().rodar())
    except Exception as exc:  # noqa: BLE001 -- logged loud; the next tick retries (intake is idempotent)
        logger.error("pre_venda intake: run failed: %s", exc, exc_info=True)
        return
    if tally.get("casos") or tally.get("reentradas") or tally.get("unificados") or tally.get("removidos"):
        logger.info("pre_venda intake: %s", tally)


async def purgar_idempotencia() -> None:
    # poll-budget: cron once a day (03:23); 1 calls/tick (one DELETE of ledger rows older than 24 h); worst 1/day; idle=cron
    try:
        from .deps import get_servico

        n = await asyncio.to_thread(get_servico().repo.purgar_idempotencia, 24)
    except Exception as exc:  # noqa: BLE001 -- logged loud; the next night retries
        logger.error("pre_venda idempotencia: purge failed: %s", exc, exc_info=True)
        return
    logger.info("pre_venda idempotencia: %d rows purged", n)


def configure() -> None:
    seed_scheduler.register(JOB_ENTRADA, entrada, cron=CRON_ENTRADA)
    seed_scheduler.register(JOB_PURGA, purgar_idempotencia, cron=CRON_PURGA)
