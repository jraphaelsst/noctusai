"""Upload recovery: a container restart must never leave an upload ``queued``/``processing`` forever.

Incident 2026-12-01: a restart killed the thread running an upload; its ``upload_jobs`` row stayed
``processing`` and its Redis queue entry stayed at the head, so every later upload waited forever, and the
Vídeos Prontos submission that drove it stayed ``processando`` (its job was re-claimed and answered ``obsoleto``).

Liveness, measured -- never guessed from age:

  * every process that can run an upload beats ``upload:instance:<id>`` (TTL ``LEASE_TTL_SECONDS``) from an
    asyncio task (:func:`instance_heartbeat_loop`) -- in EVERY process, scheduler or not, because the API
    process runs dashboard uploads as BackgroundTasks;
  * ``upload_jobs.worker_instance`` names the process that owns the row (stamped at insert and at run start).

A non-terminal row whose instance stopped beating is dead: :func:`sweep_dead_jobs` fails it
("interrompido por reinício"), moves its stage to ``falhou`` (an event) and drops its Redis entry. Rows with no
``worker_instance`` predate this column (the pre-deploy image) and count as dead. Then the Vídeos Prontos
submissions left ``processando`` are closed through their own service (:meth:`recuperar_interrompida`, event
``upload_interrompido``, the automatic retry armed; a published video is never uploaded again).

The sweeper runs only where ``schedulers_enabled()`` holds (the deployed container), first after one lease TTL
(so the previous process's instance key has expired) and then every ``SWEEP_INTERVAL_S``.
"""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, Iterable, Optional

from app.modules.youtube.services import upload_progress as prog
from app.modules.youtube.services.upload_queue import (
    HEARTBEAT_SECONDS,
    LEASE_TTL_SECONDS,
    UploadQueue,
    beat_instance,
    instance_alive,
)

logger = logging.getLogger(__name__)

SCHEMA = "social_wiring"
TABLE = "upload_jobs"
#: The honest reason a restart-killed upload carries (pt-BR; shown on the Upload page and in the owner notice).
MSG_INTERROMPIDO = "Envio interrompido por reinício do servidor. Use \"Tentar de novo\" para reenviar."
IN_FLIGHT_STATUSES: tuple[str, ...] = ("queued", "downloading", "uploading", "processing")
#: First sweep: one lease TTL after boot (+ margin), so the dead process's instance key has expired.
FIRST_SWEEP_DELAY_S = LEASE_TTL_SECONDS + 15
SWEEP_INTERVAL_S = 600.0
#: A Vídeos Prontos submission still `processando` with NO batch yet is judged interrupted only after this quiet
#: period (its folder fan-out is short; a live one moves `updated_at` when it sets the batch).
SUBMISSAO_SEM_LOTE_PARADA_S = 30 * 60


def job_in_flight_alive(redis_client: Any, row: dict) -> bool:
    """A non-terminal row whose owning process still beats. False for a terminal row."""
    if row.get("status") not in IN_FLIGHT_STATUSES:
        return False
    if redis_client is None:
        return True  # cannot measure -> never judge a row dead (logged by the callers)
    try:
        return instance_alive(redis_client, row.get("worker_instance"))
    except Exception:
        logger.exception("upload recovery: instance liveness unreadable -- treating job %s as alive", row.get("id"))
        return True


def fail_dead_job(db: Any, redis_client: Any, stage_log: Any, row: dict, *, now_iso: Callable[[], str]) -> bool:
    """Fail ONE dead row (compare-and-set on its status + instance, so a row a live process just took is left
    alone), record ``stage -> falhou`` and drop its queue entry. True = this call failed it."""
    q = (db.schema(SCHEMA).table(TABLE)
         .update({"status": "failed", "error_message": MSG_INTERROMPIDO, "eta_seconds": None,
                  "updated_at": now_iso(), "progress_at": now_iso()})
         .eq("id", str(row["id"])).eq("status", row["status"]))
    q = q.eq("worker_instance", row["worker_instance"]) if row.get("worker_instance") else q.is_("worker_instance", "null")
    res = q.execute()
    if not (res.data or []):
        return False
    prog.transition_stage(stage_log, org_id=row["org_id"], job_id=row["id"], de=row.get("stage") or prog.NA_FILA,
                          para=prog.FALHOU, dados={"motivo": "interrompido_por_reinicio"})
    if redis_client is not None:
        try:
            UploadQueue(redis_client).release(str(row["id"]))
        except Exception:
            logger.exception("upload recovery: could not drop the queue entry of job %s", row["id"])
    return True


def sweep_dead_jobs(db: Any, redis_client: Any, stage_log: Any, *,
                    now_iso: Callable[[], str] = lambda: datetime.now(timezone.utc).isoformat()) -> list[str]:
    """Fail every non-terminal ``upload_jobs`` row whose process is dead. Returns the failed ids."""
    if redis_client is None:
        logger.error("upload recovery: no Redis -- process liveness cannot be measured, sweep skipped")
        return []
    res = (db.schema(SCHEMA).table(TABLE).select("id,org_id,status,stage,worker_instance")
           .in_("status", list(IN_FLIGHT_STATUSES)).execute())
    failed: list[str] = []
    for row in res.data or []:
        if job_in_flight_alive(redis_client, row):
            continue
        try:
            if fail_dead_job(db, redis_client, stage_log, row, now_iso=now_iso):
                failed.append(str(row["id"]))
        except Exception:
            logger.exception("upload recovery: could not fail dead job %s", row.get("id"))
    if failed:
        logger.warning("upload recovery: %d upload(s) interrupted by a restart marked failed: %s", len(failed), failed)
    return failed


async def recover_videos_prontos(service: Any) -> list[tuple[str, str]]:
    """Close every Vídeos Prontos submission left ``processando`` by a dead process (its own service decides)."""
    out: list[tuple[str, str]] = []
    for row in service.repo.processando():
        try:
            out.append((str(row["id"]), await service.recuperar_interrompida(row)))
        except Exception:
            logger.exception("upload recovery: could not recover submissao %s", row.get("id"))
    return out


async def sweep_once(db: Any, redis_client: Any, stage_log: Any,
                     vp_service_factory: Optional[Callable[[], Any]] = None) -> dict:
    failed = await asyncio.to_thread(sweep_dead_jobs, db, redis_client, stage_log)
    recovered: Iterable[tuple[str, str]] = []
    if vp_service_factory is not None:
        recovered = await recover_videos_prontos(vp_service_factory())
    return {"failed_jobs": failed, "submissoes": list(recovered)}


# ─── loops + lifecycle hooks ────────────────────────────────────────────────
async def instance_heartbeat_loop(redis_client: Any, *, interval: float = HEARTBEAT_SECONDS,
                                  sleep: Callable[[float], Awaitable[Any]] = asyncio.sleep) -> None:
    # poll-budget: Redis only (SET upload:instance:<id> EX 120) every 30 s per process; 0 Supabase calls; 2880/day/process
    while True:
        try:
            beat_instance(redis_client)
        except Exception:
            logger.exception("upload recovery: instance heartbeat failed (retrying)")
        await sleep(interval)


async def sweeper_loop(db: Any, redis_client: Any, stage_log: Any, vp_service_factory: Optional[Callable[[], Any]],
                       *, first_delay: float = FIRST_SWEEP_DELAY_S, interval: float = SWEEP_INTERVAL_S,
                       sleep: Callable[[float], Awaitable[Any]] = asyncio.sleep) -> None:
    await sleep(first_delay)
    # poll-budget: every 600 s; 2 calls/tick (in-flight upload_jobs + processando submissoes; +1 per dead row); worst 288/day; idle=fixed
    while True:
        try:
            await sweep_once(db, redis_client, stage_log, vp_service_factory)
        except Exception:
            logger.exception("upload recovery: sweep failed (next in %ss)", interval)
        await sleep(interval)


_tasks: list[asyncio.Task] = []


async def startup_hook() -> None:
    """`ModuleRegistration.startup`: never aborts startup (a failure is logged at ERROR)."""
    try:
        from noctusai_lib.api.scheduler import schedulers_enabled
        from noctusai_lib.integrations.redis import make_redis_client

        from app.config import settings

        redis_client = make_redis_client(settings.redis_url, decode_responses=True)
        redis_client.ping()
    except Exception as exc:
        logger.error("upload recovery: Redis unavailable (%s) -- no instance heartbeat, no sweep", type(exc).__name__)
        return
    _tasks.append(asyncio.create_task(instance_heartbeat_loop(redis_client), name="upload-instance-heartbeat"))
    if not schedulers_enabled():
        logger.info("upload recovery: sweeper off here (schedulers disabled); instance heartbeat on")
        return
    try:
        from noctusai_lib.domain.transition_log import make_transition_log

        from app.dependencies import get_admin_client
        from app.services import julia_videos_prontos_service as vp

        db = get_admin_client()
        stage_log = make_transition_log("supabase", cfg=prog.transition_log_config(), client=db.schema(SCHEMA))
    except Exception as exc:
        logger.error("upload recovery: sweeper NOT started (%s)", type(exc).__name__)
        return
    _tasks.append(asyncio.create_task(sweeper_loop(db, redis_client, stage_log, vp.build_service),
                                      name="upload-recovery-sweeper"))
    logger.info("upload recovery: sweeper started (first sweep in %ss)", FIRST_SWEEP_DELAY_S)


async def shutdown_hook() -> None:
    tasks, _tasks[:] = list(_tasks), []
    for t in tasks:
        t.cancel()
    for t in tasks:
        try:
            await t
        except asyncio.CancelledError:
            continue  # the cancel we just asked for
        except Exception:
            logger.exception("upload recovery: task %s ended with an error at shutdown", t.get_name())


__all__ = [
    "IN_FLIGHT_STATUSES", "MSG_INTERROMPIDO", "fail_dead_job", "instance_heartbeat_loop", "job_in_flight_alive",
    "recover_videos_prontos", "shutdown_hook", "startup_hook", "sweep_dead_jobs", "sweep_once", "sweeper_loop",
]
