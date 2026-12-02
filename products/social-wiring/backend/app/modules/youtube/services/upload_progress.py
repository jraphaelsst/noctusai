"""Per-job upload progress: stage, percent, throughput, ETA -- persisted for the UI to poll.

Owner ask (2026-12-01): "track the progress in the UI easily, visually ... how long until finished".

Two kinds of write, on purpose:

  * STAGE changes (``na_fila -> baixando -> classificando -> enviando -> finalizando -> publicado | falhou``)
    go through the seed transition log (aggregate ``upload_job``, rendered in migration 383): the
    ``upload_jobs.stage`` column moves and an append-only ``upload_job_events`` row records who/when/
    from->to in the same transaction. Measurable by design -- a stage is never only overwritten.
  * BYTE progress (``stage_bytes_done/total``, ``throughput_bps``, ``eta_seconds``, ``progress_percent``,
    ``progress_at``) is a plain row update, THROTTLED to at most one write per ``min_write_interval`` seconds
    per job (default 2.5 s) -- the chunk callbacks fire far more often than the UI needs.

``progress_at`` is the last sign of life; the UI shows "sem progresso há X min" when it is old, so a stuck
job LOOKS stuck instead of spinning forever. While a job waits in the queue its waiter keeps
``progress_at`` fresh (``queue_position``) at most once per ``alive_interval``.

The tracker never raises into the pipeline: a failed progress write is logged loudly and the upload goes on
(a missed progress write is degraded UX, not data loss).
"""
from __future__ import annotations

import logging
import threading
import time
from datetime import datetime, timezone
from typing import Any, Callable, Optional, Protocol

logger = logging.getLogger(__name__)

SCHEMA = "social_wiring"
AGGREGATE = "upload_job"

NA_FILA = "na_fila"
BAIXANDO = "baixando"
CLASSIFICANDO = "classificando"
ENVIANDO = "enviando"
FINALIZANDO = "finalizando"
PUBLICADO = "publicado"
FALHOU = "falhou"
STAGES: tuple[str, ...] = (NA_FILA, BAIXANDO, CLASSIFICANDO, ENVIANDO, FINALIZANDO, PUBLICADO, FALHOU)
TERMINAL_STAGES: frozenset[str] = frozenset({PUBLICADO, FALHOU})

#: The overall ``progress_percent`` band each stage occupies (bytes interpolate inside it).
BANDS: dict[str, tuple[int, int]] = {
    NA_FILA: (0, 0),
    BAIXANDO: (2, 30),
    CLASSIFICANDO: (32, 32),
    ENVIANDO: (35, 95),
    FINALIZANDO: (97, 99),
    PUBLICADO: (100, 100),
    FALHOU: (0, 100),  # unchanged (the bar freezes where it failed)
}

MIN_WRITE_INTERVAL_S = 2.5
ALIVE_INTERVAL_S = 60.0
_EMA_ALPHA = 0.3


def transition_log_config() -> Any:
    """The aggregate rendered in migration 383 (`upload_job_events` + RPCs)."""
    from noctusai_lib.domain.transition_log import TransitionLogConfig

    return TransitionLogConfig(schema=SCHEMA, aggregate=AGGREGATE, state_table="upload_jobs", state_column="stage",
                               actor_kinds=("user", "agent", "system"))


class StageLog(Protocol):
    def transition(self, org_id: str, key: Any, *, from_state: Any, to_state: Any, event_type: str = ...,
                   data: Any = ..., actor_id: Any = ..., actor_kind: str = ..., **kw: Any) -> Any: ...


def _iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def transition_stage(log: Optional[StageLog], *, org_id: Any, job_id: Any, de: str, para: str,
                     dados: Optional[dict] = None, actor_kind: str = "system", actor_id: Optional[str] = None) -> bool:
    """Move ``upload_jobs.stage`` ``de -> para`` through the transition log. On a stale ``de`` (the row moved
    meanwhile) retries ONCE from the state the log reports. Never raises; False = not recorded (logged)."""
    if log is None:
        logger.error("upload progress: no stage log wired -- stage %s->%s of job %s NOT recorded", de, para, job_id)
        return False
    if de == para:
        return True
    try:
        out = log.transition(str(org_id), str(job_id), from_state=de, to_state=para, event_type=f"etapa_{para}",
                             data={k: v for k, v in (dados or {}).items() if v is not None},
                             actor_kind=actor_kind, actor_id=actor_id)
        if not out.ok and out.code == "stale_state" and out.current_state not in (None, para):
            out = log.transition(str(org_id), str(job_id), from_state=out.current_state, to_state=para,
                                 event_type=f"etapa_{para}", data={**(dados or {}), "de_esperado": de},
                                 actor_kind=actor_kind, actor_id=actor_id)
        if out.ok or (out.code == "stale_state" and out.current_state == para):
            return True
        logger.error("upload progress: stage %s->%s refused for job %s (%s)", de, para, job_id, out.code)
    except Exception:
        logger.exception("upload progress: stage %s->%s failed for job %s", de, para, job_id)
    return False


class ProgressTracker:
    """One running job's progress. Thread-safe (chunk callbacks may come from a library thread)."""

    def __init__(
        self,
        *,
        job_id: Any,
        org_id: Any,
        write_row: Callable[[dict], None],
        stage_log: Optional[StageLog],
        initial_stage: str = NA_FILA,
        min_write_interval: float = MIN_WRITE_INTERVAL_S,
        alive_interval: float = ALIVE_INTERVAL_S,
        monotonic: Callable[[], float] = time.monotonic,
        now_iso: Callable[[], str] = _iso_now,
    ):
        self.job_id = str(job_id)
        self.org_id = str(org_id)
        self._write_row = write_row
        self._log = stage_log
        self._mono = monotonic
        self._now_iso = now_iso
        self._min_write = min_write_interval
        self._alive_interval = alive_interval
        self._lock = threading.Lock()
        self.stage = initial_stage if initial_stage in STAGES else NA_FILA
        self._last_write = float("-inf")
        self._last_activity = monotonic()
        self._queue_position: Optional[int] = None
        self._tp: Optional[float] = None
        self._last_sample: Optional[tuple[float, int]] = None
        self._pending: dict = {}
        self._extra_after: int = 0  # bytes still to move after the current stage (the ETA covers them too)

    # ─── reads ─────────────────────────────────────────────────────────
    def last_activity(self) -> float:
        return self._last_activity

    # ─── writes ────────────────────────────────────────────────────────
    def set_stage(self, para: str, *, dados: Optional[dict] = None, bytes_total: Optional[int] = None,
                  extra_bytes_after: int = 0, extra: Optional[dict] = None) -> None:
        """Enter a new stage: the transition (event) + an immediate progress row reset for that stage."""
        if para not in STAGES:
            raise ValueError(f"unknown upload stage {para!r}")
        with self._lock:
            de, self.stage = self.stage, para
            self._last_activity = self._mono()
            self._tp = None if para != FINALIZANDO else self._tp
            self._last_sample = None
            self._extra_after = max(0, int(extra_bytes_after))
        transition_stage(self._log, org_id=self.org_id, job_id=self.job_id, de=de, para=para, dados=dados)
        lo, _hi = BANDS[para]
        row: dict = {"stage_bytes_done": 0 if bytes_total is not None else None, "stage_bytes_total": bytes_total,
                     "eta_seconds": None, "throughput_bps": None, "queue_position": None,
                     "stage_started_at": self._now_iso(), "progress_at": self._now_iso()}
        if para != FALHOU:
            row["progress_percent"] = lo
        row.update(extra or {})
        self._flush(row, force=True)

    def bytes_progress(self, done: int, total: Optional[int]) -> None:
        """A chunk callback: bytes of the CURRENT stage. Throttled; computes throughput (EMA) + ETA."""
        now = self._mono()
        with self._lock:
            self._last_activity = now
            if self._last_sample is not None:
                t0, b0 = self._last_sample
                dt, db = now - t0, done - b0
                if dt >= 0.5 and db >= 0:
                    inst = db / dt
                    self._tp = inst if self._tp is None else (_EMA_ALPHA * inst + (1 - _EMA_ALPHA) * self._tp)
                    self._last_sample = (now, done)
            else:
                self._last_sample = (now, done)
            lo, hi = BANDS[self.stage]
            row: dict = {"stage_bytes_done": int(done), "stage_bytes_total": int(total) if total else None,
                         "progress_at": self._now_iso()}
            if total:
                frac = min(1.0, max(0.0, done / total))
                row["progress_percent"] = int(lo + (hi - lo) * frac)
            if self._tp and self._tp > 0:
                row["throughput_bps"] = int(self._tp)
                if total:
                    row["eta_seconds"] = int((max(0, total - done) + self._extra_after) / self._tp)
        self._flush(row)

    def touch(self) -> None:
        """A sign of life without byte progress (the YouTube processing poll). Throttled to ``alive_interval``."""
        with self._lock:
            self._last_activity = self._mono()
        self._flush({"progress_at": self._now_iso()}, min_interval=self._alive_interval)

    def queue_waiting(self, position: int) -> None:
        """The waiter's tick: position changes are written at once, a sign of life every ``alive_interval``."""
        with self._lock:
            self._last_activity = self._mono()
            changed = position != self._queue_position
            self._queue_position = position
        row = {"queue_position": int(position), "progress_at": self._now_iso()}
        if changed:
            self._flush(row, force=True)
        else:
            self._flush(row, min_interval=self._alive_interval)

    def flush(self) -> None:
        """Write whatever the throttle held back (call before a stage change / at the end)."""
        self._flush({}, force=True)

    def _flush(self, row: dict, *, force: bool = False, min_interval: Optional[float] = None) -> None:
        now = self._mono()
        with self._lock:
            self._pending.update(row)
            if not self._pending:
                return
            interval = self._min_write if min_interval is None else min_interval
            if not force and now - self._last_write < interval:
                return
            payload, self._pending = self._pending, {}
            self._last_write = now
        try:
            self._write_row(payload)
        except Exception:
            logger.exception("upload progress: progress write failed for job %s", self.job_id)


__all__ = [
    "AGGREGATE", "BAIXANDO", "BANDS", "CLASSIFICANDO", "ENVIANDO", "FALHOU", "FINALIZANDO", "NA_FILA",
    "PUBLICADO", "ProgressTracker", "STAGES", "TERMINAL_STAGES", "transition_log_config", "transition_stage",
]
