"""Agenda background jobs on the seed scheduler (each run is already wrapped by the seed in the Supabase
request breaker's ``source_scope("job:<name>")`` — a runaway job is held and the owner warned).

- ``agenda_google_push``  (*/2 min) — drain the push outbox (``agenda_sync_pendencias``).
- ``agenda_google_pull``  (*/10 min) — incremental pull (syncToken) of every active mirror.
- ``agenda_lembretes_horizonte`` (03:10 daily) — re-plan reminders for the next 14 days (endless series).

NOC-REMEDIATE[agenda-google-watch]: replace the 10-min pull poll with Google push channels (events.watch →
a signed webhook that triggers the pull) — needs a public verified-domain webhook — 2026-11-30.
"""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any, Optional

from noctusai_lib.api import scheduler as seed_scheduler

logger = logging.getLogger(__name__)

JOB_PUSH, CRON_PUSH = "agenda_google_push", "*/2 * * * *"
JOB_PULL, CRON_PULL = "agenda_google_pull", "*/10 * * * *"
JOB_LEMBRETES, CRON_LEMBRETES = "agenda_lembretes_horizonte", "10 3 * * *"


def _svc(svc: Any = None):
    from app.modules.agenda.deps import get_agenda_service

    return svc or get_agenda_service()


def _sync(svc: Any, fabrica: Any = None):
    from app.modules.agenda.deps import get_sync_client_factory
    from app.modules.agenda.google_sync import GoogleSync

    return GoogleSync(svc, fabrica or get_sync_client_factory())


def run_push(svc: Any = None, fabrica: Any = None) -> dict[str, int]:
    # poll-budget: cron poll every 120s (no backoff needed: cron, not a loop); 1 calls/tick when idle (select of due outbox rows); worst 720/day idle; per due row ~4 calls (3 reads + 1 rpc) up to 50 rows/tick; idle=cron
    svc = _svc(svc)
    if not svc.repo.pendencias_vencidas(datetime.now(timezone.utc).isoformat(), 1):
        return {}
    tally = _sync(svc, fabrica).drenar()
    if any(tally.values()):
        logger.info("agenda push: %s", tally)
    return tally


def run_pull(svc: Any = None, fabrica: Any = None) -> dict[str, int]:
    # poll-budget: cron poll every 600s; 1 calls/tick when no mirror is active (select of active mirrors); worst 144/day idle; per active mirror 1 Google events.list + ~3 Supabase calls/tick (432/day per mirror) plus per changed item; idle=cron
    svc = _svc(svc)
    if not svc.repo.vinculos_ativos():
        return {"vinculos": 0, "aplicados": 0, "falhas": 0}
    tally = _sync(svc, fabrica).puxar_todos()
    logger.info("agenda pull: %s", tally)
    return tally


def run_lembretes(svc: Any = None, agora: Optional[datetime] = None) -> int:
    svc = _svc(svc)
    agora = agora or datetime.now(timezone.utc)
    n = 0
    for org, entidade, id_ in svc.repo.com_lembretes(agora.isoformat(), agora.date().isoformat()):
        svc.replanejar_lembretes(org, entidade, id_)
        n += 1
    logger.info("agenda lembretes: %d itens replanejados", n)
    return n


def _job(fn):
    async def _run() -> None:
        try:
            await asyncio.to_thread(fn)
        except Exception as exc:  # noqa: BLE001 — logged loud; the next tick retries
            logger.error("agenda scheduler: %s falhou: %s", fn.__name__, exc, exc_info=True)

    _run.__name__ = f"agenda_{fn.__name__}_job"
    return _run


def configure() -> None:
    seed_scheduler.register(JOB_PUSH, _job(run_push), cron=CRON_PUSH)
    seed_scheduler.register(JOB_PULL, _job(run_pull), cron=CRON_PULL)
    seed_scheduler.register(JOB_LEMBRETES, _job(run_lembretes), cron=CRON_LEMBRETES)


__all__ = ["configure", "run_lembretes", "run_pull", "run_push"]
