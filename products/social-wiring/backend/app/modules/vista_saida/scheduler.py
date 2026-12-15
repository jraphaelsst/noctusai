"""The outbound worker on the seed scheduler: turn captures into messages, then send the due ones."""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any, Optional

from noctusai_lib.api import scheduler as seed_scheduler

from app.modules.vista_saida import registro

logger = logging.getLogger(__name__)

JOB, CRON = "vista_saida", "*/5 * * * *"


def run(ponte: Any = None, *, agora: Optional[datetime] = None) -> dict[str, int]:
    # poll-budget: cron poll every 300s; 1 calls/tick while no org sends (select of active orgs); worst 288/day idle; with one active org and nothing to do 3 calls/tick (864/day); per captured change ~5 calls, per message ~10 up to 20/tick; idle=cron
    client = ponte.client if ponte is not None else _client()
    ativas = registro.orgs_ativas(client)
    if not ativas:
        return {}
    if ponte is None:
        from app.modules.vista_saida.deps import montar_ponte

        ponte = montar_ponte(client)
    feito = ponte.planejar(ativas)
    if ponte.ha_vencidas(ativas, agora or datetime.now(timezone.utc)):
        feito.update(asyncio.run(ponte.drenar()))
    if feito:
        logger.info("vista saida: %s", feito)
    return feito


def _client() -> Any:
    from app.dependencies import get_scoped_admin_client

    return get_scoped_admin_client(registro.SCHEMA)


async def _job() -> None:
    try:
        await asyncio.to_thread(run)
    except Exception as exc:  # noqa: BLE001 -- logged loud; the next tick retries
        logger.error("vista saida: the worker failed: %s", type(exc).__name__, exc_info=True)


def configure() -> None:
    # poll-budget: cron 300s; 1 calls/tick when idle; worst 288/day; idle=cron (see `run`)
    seed_scheduler.register(JOB, _job, cron=CRON)
