"""The outbound worker on the seed scheduler: turn captures into messages, then send the due ones."""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any, Optional

from noctusai_lib.api import scheduler as seed_scheduler

from app.modules.vista_saida import comparacao, registro

logger = logging.getLogger(__name__)

JOB, CRON = "vista_saida", "*/5 * * * *"
#: 07:10 in São Paulo, before the team starts
JOB_COMPARACAO, CRON_COMPARACAO = "vista_saida_comparacao", "10 10 * * *"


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
        inicio = registro.agora()
        feito.update(asyncio.run(ponte.drenar()))
        feito.update(ponte.conferir([o for o, modo in ativas.items() if modo == registro.LIGADA], inicio))
    if feito:
        logger.info("vista saida: %s", feito)
    return feito


def comparar(ponte: Any = None) -> dict[str, dict]:
    """The daily read-only comparison, for the orgs whose switch is not `desligada`. It never writes in Vista."""
    # poll-budget: cron once a day; 1 call when no org is active (the default); per active org ~4 reads + ~4 Vista reads per new lead, max 100 leads; idle=cron
    client = ponte.client if ponte is not None else _client()
    ativas = registro.orgs_ativas(client)
    if not ativas:
        return {}
    if ponte is None:
        from app.modules.vista_saida.deps import montar_ponte

        ponte = montar_ponte(client)
    feito: dict[str, dict] = {}
    for org_id in ativas:
        try:
            feito[org_id] = ponte.comparar(org_id, limite=comparacao.LIMITE_DIARIO)
        except Exception as exc:  # noqa: BLE001 -- one org's failure must not stop the others
            logger.error("vista saida comparacao: org %s failed: %s", org_id, type(exc).__name__, exc_info=True)
    logger.info("vista saida comparacao: %s", feito)
    return feito


def _client() -> Any:
    from app.dependencies import get_scoped_admin_client

    return get_scoped_admin_client(registro.SCHEMA)


async def _job() -> None:
    try:
        await asyncio.to_thread(run)
    except Exception as exc:  # noqa: BLE001 -- logged loud; the next tick retries
        logger.error("vista saida: the worker failed: %s", type(exc).__name__, exc_info=True)


async def _job_comparacao() -> None:
    try:
        await asyncio.to_thread(comparar)
    except Exception as exc:  # noqa: BLE001 -- logged loud; the next day retries
        logger.error("vista saida comparacao: the job failed: %s", type(exc).__name__, exc_info=True)


def configure() -> None:
    # poll-budget: cron 300s; 1 calls/tick when idle; worst 288/day; idle=cron (see `run`)
    seed_scheduler.register(JOB, _job, cron=CRON)
    # poll-budget: cron once a day; 1 call/tick when idle; worst 1/day idle; idle=cron (see `comparar`)
    seed_scheduler.register(JOB_COMPARACAO, _job_comparacao, cron=CRON_COMPARACAO)
