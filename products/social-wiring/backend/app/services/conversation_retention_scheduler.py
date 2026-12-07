"""Nightly job for the conversation retention purge (gap L1). Registered at 03:50 America/Sao_Paulo, off the :00/:30
marks and after the imovel/matricula sweep (03:40). Default mode is `dry_run` (settings `retention_purge_mode`,
env RETENTION_PURGE_MODE): the run records what it WOULD delete and deletes nothing. A bad mode value or any failure is
logged and the job simply does nothing that run -- it never falls through to `delete`.

Pattern: `products/agents/backend/app/scheduler.py` (`agents_channel_retention_purge`, 180 days idle).
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any

from noctusai_lib.api import scheduler as seed_scheduler

logger = logging.getLogger(__name__)

JOB_ID = "lgpd_conversation_retention_purge"
CRON = "50 3 * * *"


async def conversation_retention_job(*, run_fn: Any = None) -> None:
    """Scheduler entrypoint -- never raises (test seam: `run_fn`). The pass is synchronous IO: off the event loop."""
    from app.services.conversation_retention import run_conversation_retention_pass

    try:
        await asyncio.to_thread(run_fn or run_conversation_retention_pass)
    except Exception:
        logger.error("conversation retention purge failed (nothing was deleted by this failure path)", exc_info=True)


def configure() -> None:
    seed_scheduler.register(JOB_ID, conversation_retention_job, cron=CRON, misfire_grace_time=6 * 3600)
    logger.info("conversation retention purge configured: %s at cron %r", JOB_ID, CRON)


__all__ = ["CRON", "JOB_ID", "configure", "conversation_retention_job"]
