"""Global single-flight upload queue -- self-healing (leases), bounded waits.

Backs YouTube uploads with a Redis-backed FIFO queue + bounded-parallel
semantics: positions ``1..max_concurrent`` are "running", everyone else
waits their turn.

Why global single-flight (not per-conversation): YouTube's per-channel
upload limit is small and the daily quota (1600 units / upload) is the
dominant failure mode; serializing keeps the operator's schedule
predictable. Bounded parallel is a settings change (``upload_max_concurrent``).

Liveness -- the 2026-12-01 incident (ONE11175 stuck ``queued`` forever):
the old design judged a head "stale" by its ``enqueued_at`` age, and only
the async waiter ever checked it. A head entry left by a job killed on
2026-07-21 blocked every sync waiter for months. Now:

  - Every entry has a LEASE: the Redis key ``upload:queue:lease:<job_id>``
    with a TTL of ``LEASE_TTL_SECONDS``. ``enqueue`` sets it, the waiter
    renews it on every poll, and the running pipeline renews it from a
    heartbeat thread (:class:`LeaseHeartbeat`). A process that dies stops
    renewing; the lease expires; the next poll of ANY waiter drops the
    entry (:meth:`UploadQueue.prune`). No age heuristic, no wrong signal.
  - ``prune`` also accepts ``is_live_job`` -- the service passes a check
    against ``upload_jobs`` so an entry whose row is terminal or missing
    (a ghost) is dropped even while something still renews it.
  - Both the sync (thread) and the async wait go through the SAME tick
    (:meth:`UploadQueue._tick`) -- the old sync loop never pruned at all.
  - Waits are BOUNDED (``max_wait_seconds``): past it the wait raises
    :class:`QueueWaitTimeout` and the caller fails the job with an honest
    message instead of blocking a worker thread forever.

Process liveness (``upload:instance:<id>``): each process beats its own
instance key (:func:`beat_instance`); ``upload_jobs.worker_instance``
records which process owns a row, so the recovery sweeper
(``upload_recovery``) can tell a row of a dead process from a row whose
upload is merely waiting its turn.

Seed note: there is no Redis lease primitive in ``noctusai_lib`` (the
``domain.jobs`` leases are Postgres job-row leases, a different shape --
moving uploads onto seed jobs is the route not taken in this slice, see
the project notes). The lease here stays product-local until a second
consumer appears (recurrence rule).
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import socket
import threading
import time
import uuid
from typing import Any, Awaitable, Callable, Iterable, Protocol

logger = logging.getLogger(__name__)


_QUEUE_KEY = "upload:queue"
_LEASE_PREFIX = "upload:queue:lease:"
_INSTANCE_PREFIX = "upload:instance:"

#: An entry whose owner stopped renewing for this long is dead and is dropped.
LEASE_TTL_SECONDS = 120
#: How often the running pipeline / the process renews its lease (well under the TTL).
HEARTBEAT_SECONDS = 30.0
#: Default bound of a queue wait (a Vídeos Prontos folder of several videos queues them one by one).
DEFAULT_MAX_WAIT_SECONDS = 4 * 60 * 60
#: A running upload whose progress has not moved for this long stops renewing its queue lease, so a HUNG
#: (not dead) pipeline cannot hold the queue forever either. Longer than the YT processing wait (10 min).
STALL_RELEASE_SECONDS = 20 * 60
#: How often (in polls) a waiter asks ``is_live_job`` about the whole queue (it costs a database read).
DB_CHECK_EVERY_POLLS = 20


class QueueError(Exception):
    """Queue-side failure -- usually "job not in queue" or "Redis down"."""


class QueueWaitTimeout(QueueError):
    """The job waited ``max_wait_seconds`` without reaching the run band."""

    def __init__(self, job_id: str, waited_s: float, position: int):
        super().__init__(f"job {job_id} waited {waited_s:.0f}s in the upload queue (still at position {position})")
        self.job_id = job_id
        self.waited_s = waited_s
        self.position = position


class _RedisLike(Protocol):
    """The redis-py subset the queue uses (``redis.Redis`` satisfies it; tests pass an in-memory fake)."""

    def rpush(self, name: str, *values: str) -> int: ...

    def lrange(self, name: str, start: int, end: int) -> list[Any]: ...

    def lrem(self, name: str, count: int, value: str) -> int: ...

    def set(self, name: str, value: str, ex: int | None = None) -> Any: ...

    def exists(self, *names: str) -> int: ...

    def delete(self, *names: str) -> int: ...


# ─── process instance (who owns a row) ─────────────────────────────────────
_INSTANCE_ID = f"{socket.gethostname()}-{os.getpid()}-{uuid.uuid4().hex[:8]}"


def instance_id() -> str:
    """This process's id -- stable for its life, new on every restart (that is the point)."""
    return _INSTANCE_ID


def beat_instance(redis_client: _RedisLike, iid: str | None = None) -> None:
    """Renew this process's liveness key (``upload:instance:<id>``, TTL ``LEASE_TTL_SECONDS``)."""
    redis_client.set(_INSTANCE_PREFIX + (iid or _INSTANCE_ID), "1", ex=LEASE_TTL_SECONDS)


def instance_alive(redis_client: _RedisLike, iid: str | None) -> bool:
    """Is process ``iid`` still beating? ``None`` / empty (a row of the pre-lease image) is never alive."""
    if not iid:
        return False
    return bool(redis_client.exists(_INSTANCE_PREFIX + iid))


def _decode(raw: Any) -> str:
    return raw.decode("utf-8") if isinstance(raw, bytes) else str(raw)


class UploadQueue:
    """Redis-backed bounded-parallel queue with per-entry leases.

    The queue does NOT own the Redis lifecycle -- callers share the
    connection used by the conversation buffer + intake state machine.
    Redis ops are atomic (``LREM`` by raw value), so concurrent waiters in
    several threads / processes prune the same dead entry safely.
    """

    def __init__(
        self,
        redis_client: _RedisLike,
        queue_key: str = _QUEUE_KEY,
        *,
        clock: Callable[[], float] = time.time,
    ):
        self._redis = redis_client
        self._queue_key = queue_key
        self._clock = clock

    # ─── Public API ────────────────────────────────────────────────────
    def enqueue(self, job_id: str) -> int:
        """Add ``job_id`` (idempotent) and take its lease. Returns the 1-based position."""
        self.renew(job_id)
        existing = self._position_of(job_id)
        if existing > 0:
            logger.debug("enqueue: job %s already in queue at position %d", job_id, existing)
            return existing
        entry = json.dumps({"job_id": job_id, "enqueued_at": self._clock(), "instance": instance_id()})
        self._redis.rpush(self._queue_key, entry)
        return self._position_of(job_id) or 1  # fall back to 1 on race

    def renew(self, job_id: str) -> None:
        """Push the entry's lease forward (``LEASE_TTL_SECONDS`` from now)."""
        self._redis.set(_LEASE_PREFIX + job_id, "1", ex=LEASE_TTL_SECONDS)

    def has_lease(self, job_id: str) -> bool:
        return bool(self._redis.exists(_LEASE_PREFIX + job_id))

    def release(self, job_id: str) -> None:
        """Remove ``job_id`` and its lease. Safe to call when absent."""
        for raw in self._entries():
            if self._job_of(raw) == job_id:
                self._redis.lrem(self._queue_key, 1, raw)
                break
        self._redis.delete(_LEASE_PREFIX + job_id)

    def position(self, job_id: str) -> int:
        """Public 1-based position lookup; 0 == not queued."""
        return self._position_of(job_id)

    def job_ids(self) -> list[str]:
        return [j for j in (self._job_of(raw) for raw in self._entries()) if j]

    def prune(self, is_live_job: Callable[[list[str]], Iterable[str]] | None = None) -> list[str]:
        """Drop every dead entry: corrupt, lease expired, or (when ``is_live_job`` is given) whose job the
        caller says is not live (``upload_jobs`` row terminal / missing). Returns the dropped job ids
        (a corrupt entry reports its raw value)."""
        entries = self._entries()
        live: set[str] | None = None
        if is_live_job is not None:
            ids = [j for j in (self._job_of(raw) for raw in entries) if j]
            live = set(is_live_job(ids)) if ids else set()
        dropped: list[str] = []
        for raw in entries:
            job = self._job_of(raw)
            if job is None:
                reason = "corrupt"
            elif not self.has_lease(job):
                reason = "lease_expired"
            elif live is not None and job not in live:
                reason = "job_not_live"
            else:
                continue
            if self._redis.lrem(self._queue_key, 1, raw):
                logger.warning("upload_queue: dropped dead entry job=%s (%s)", job or raw[:60], reason)
                dropped.append(job or raw)
            if job is not None:
                self._redis.delete(_LEASE_PREFIX + job)
        return dropped

    def wait_for_turn_blocking(
        self,
        job_id: str,
        *,
        max_concurrent: int = 1,
        max_wait_seconds: float = DEFAULT_MAX_WAIT_SECONDS,
        poll_seconds: float = 3.0,
        is_live_job: Callable[[list[str]], Iterable[str]] | None = None,
        on_poll: Callable[[int], None] | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> int:
        """Thread-blocking wait (``run_upload_job`` runs in a worker thread). Returns the run-band position.

        ``on_poll(position)`` fires on every tick (the caller persists the position / a sign of life; it is
        the caller's job to throttle its writes). Raises :class:`QueueError` when the entry vanished,
        :class:`QueueWaitTimeout` past ``max_wait_seconds``."""
        max_concurrent = max(1, max_concurrent)
        started = self._clock()
        polls = 0
        # poll-budget: poll_seconds (default 3s) while an upload waits its turn, bounded by max_wait_seconds (4h); 0 Supabase calls/tick (Redis only) + 1 upload_jobs read every DB_CHECK_EVERY_POLLS (~60s); worst 1440/day per waiter waiting nonstop; idle=fixed
        while True:
            pos = self._tick(job_id, is_live_job if polls % DB_CHECK_EVERY_POLLS == 0 else None)
            polls += 1
            if on_poll is not None:
                on_poll(pos)
            if pos <= max_concurrent:
                return pos
            waited = self._clock() - started
            if waited >= max_wait_seconds:
                raise QueueWaitTimeout(job_id, waited, pos)
            sleep(poll_seconds)

    async def wait_for_turn(
        self,
        job_id: str,
        *,
        max_concurrent: int = 1,
        on_position_change: Callable[[int], Awaitable[None]] | None = None,
        poll_seconds: float = 3.0,
        max_wait_seconds: float = DEFAULT_MAX_WAIT_SECONDS,
        is_live_job: Callable[[list[str]], Iterable[str]] | None = None,
    ) -> None:
        """Async twin of :meth:`wait_for_turn_blocking` (same tick, same bound).

        ``on_position_change`` fires whenever the WAITING position changes (suppressed in the run band)."""
        max_concurrent = max(1, max_concurrent)
        started = self._clock()
        last_position: int | None = None
        polls = 0
        # poll-budget: poll_seconds (default 3s) while a job waits its turn, bounded by max_wait_seconds (4h); 0 Supabase calls/tick (Redis only) + 1 upload_jobs read every DB_CHECK_EVERY_POLLS (~60s) when is_live_job is given; worst 1440/day per waiter; idle=fixed
        while True:
            pos = self._tick(job_id, is_live_job if polls % DB_CHECK_EVERY_POLLS == 0 else None)
            polls += 1
            if pos <= max_concurrent:
                return
            if on_position_change is not None and pos != last_position:
                try:
                    await on_position_change(pos)
                except Exception:
                    logger.exception("wait_for_turn: on_position_change callback failed (pos=%d)", pos)
            last_position = pos
            waited = self._clock() - started
            if waited >= max_wait_seconds:
                raise QueueWaitTimeout(job_id, waited, pos)
            await asyncio.sleep(poll_seconds)

    # ─── Internals ─────────────────────────────────────────────────────
    def _tick(self, job_id: str, is_live_job: Callable[[list[str]], Iterable[str]] | None) -> int:
        """ONE poll: renew our own lease FIRST (so we are never pruned as dead), prune, read our position."""
        self.renew(job_id)
        if is_live_job is not None:
            try:
                self.prune(lambda ids: set(is_live_job(ids)) | {job_id})
            except Exception:
                logger.exception("upload_queue: live-job check failed; pruning by lease only")
                self.prune()
        else:
            self.prune()
        pos = self._position_of(job_id)
        if pos == 0:
            raise QueueError(f"job {job_id} not in queue -- caller forgot to enqueue, or it was released")
        return pos

    def _entries(self) -> list[str]:
        raw = self._redis.lrange(self._queue_key, 0, -1) or []
        return [_decode(r) for r in raw]

    @staticmethod
    def _job_of(raw: str) -> str | None:
        try:
            parsed = json.loads(raw)
        except Exception:
            return None
        job = parsed.get("job_id") if isinstance(parsed, dict) else None
        return str(job) if job else None

    def _position_of(self, job_id: str) -> int:
        for idx, raw in enumerate(self._entries(), start=1):
            if self._job_of(raw) == job_id:
                return idx
        return 0


class LeaseHeartbeat:
    """Renews a running job's queue lease from a daemon thread while the pipeline runs.

    ``last_activity()`` (monotonic seconds) is the pipeline's last sign of progress: once it is older than
    ``stall_after`` the heartbeat STOPS renewing (logged), so a hung pipeline lets the queue move on. Use as a
    context manager around the pipeline; ``on_beat`` runs on every beat (the process instance key)."""

    def __init__(
        self,
        queue: UploadQueue,
        job_id: str,
        *,
        last_activity: Callable[[], float],
        interval: float = HEARTBEAT_SECONDS,
        stall_after: float = STALL_RELEASE_SECONDS,
        monotonic: Callable[[], float] = time.monotonic,
        on_beat: Callable[[], None] | None = None,
    ):
        self._queue = queue
        self._job_id = job_id
        self._last_activity = last_activity
        self._interval = interval
        self._stall_after = stall_after
        self._monotonic = monotonic
        self._on_beat = on_beat
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.stalled = False

    def beat(self) -> bool:
        """One beat. Returns False (and stops renewing) once the pipeline stalled."""
        if self._monotonic() - self._last_activity() > self._stall_after:
            if not self.stalled:
                logger.error("upload_queue: job %s made no progress for %.0fs -- lease no longer renewed",
                             self._job_id, self._stall_after)
            self.stalled = True
            return False
        try:
            self._queue.renew(self._job_id)
            if self._on_beat is not None:
                self._on_beat()
        except Exception:
            logger.exception("upload_queue: lease renew failed for job %s", self._job_id)
        return True

    def _run(self) -> None:
        # poll-budget: HEARTBEAT_SECONDS (30s) while one upload runs, ends with it; 0 Supabase calls/tick (Redis SET only); worst 2880/day per upload running nonstop; idle=event
        while not self._stop.wait(self._interval):
            if not self.beat():
                return

    def __enter__(self) -> "LeaseHeartbeat":
        self._thread = threading.Thread(target=self._run, name=f"upload-lease-{self._job_id[:8]}", daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *exc: Any) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)


__all__ = [
    "DEFAULT_MAX_WAIT_SECONDS",
    "HEARTBEAT_SECONDS",
    "LEASE_TTL_SECONDS",
    "LeaseHeartbeat",
    "QueueError",
    "QueueWaitTimeout",
    "STALL_RELEASE_SECONDS",
    "UploadQueue",
    "beat_instance",
    "instance_alive",
    "instance_id",
]
