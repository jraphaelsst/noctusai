"""Every 30 minutes: the leads born in Vista, for each org that turned the reading on (`vista_leads_leitura`). Read-only on Vista, silent here."""
from __future__ import annotations

import asyncio
import logging
from typing import Any
from uuid import UUID

from noctusai_lib.api import scheduler as seed_scheduler

from app.modules.leads.services import vista_leads_leitura as leitura

logger = logging.getLogger(__name__)

JOB, CRON = "vista_leads_leitura", "7,37 * * * *"
LEASE_TTL_S = 1500


def run(*, client: Any = None, adapter_factory: Any = None, lease_fn: Any = None) -> dict[str, Any]:
    from app.dependencies import get_admin_client, get_scoped_admin_client
    from app.services import sync_lease, vista_credenciais

    # poll-budget: cron 1800s; 1 calls/tick while no org is on; worst 48/day idle; with one active org ~2 Vista pages for new clients + ~2 for returns + ~15 reads/tick, +~10 calls per new lead (max 100 leads/tick, returns included); idle=cron
    client = client or get_scoped_admin_client()
    relatorio: dict[str, Any] = {}
    for org in leitura.orgs_ativas(client):
        try:
            with (lease_fn or (lambda nome: sync_lease.lease(get_admin_client(), nome, ttl_seconds=LEASE_TTL_S)))(f"{JOB}:{org}") as got:
                if not got:
                    relatorio[org] = {"pulado": "lease_ocupada"}
                    continue
                adapter = (adapter_factory or vista_credenciais.adapter_ou_none)(org)
                if adapter is None:
                    logger.error("%s: org %s is on but has no usable Vista credential", JOB, org)
                    relatorio[org] = {"pulado": "sem_credencial"}
                    continue
                relatorio[org] = leitura.executar(client, adapter, UUID(org), dry_run=False)
        except Exception as exc:  # noqa: BLE001 -- isolated per org, loud; the cursor did not move, the next tick reads again
            logger.error("%s: org %s failed: %s", JOB, org, type(exc).__name__, exc_info=True)
            relatorio[org] = {"erro": type(exc).__name__}
    return relatorio


async def _job() -> None:
    try:
        await asyncio.to_thread(run)
    except Exception as exc:  # noqa: BLE001 -- logged loud; the next tick retries
        logger.error("%s: the job failed: %s", JOB, type(exc).__name__, exc_info=True)


def configure() -> None:
    # poll-budget: cron 1800s; 1 calls/tick when idle; worst 48/day; idle=cron (see `run`)
    seed_scheduler.register(JOB, _job, cron=CRON)


__all__ = ["JOB", "configure", "run"]
