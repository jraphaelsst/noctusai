"""In-process TTL cache + idle gate: the two seed answers to "this runs on every tick / request".

Born from the 2026-11-09 Supabase egress incident (``KB § PATTERNS/backend/polling-request-budget.md``): a
settings/config/credential read per request or per tick, and a periodic job that asks an EMPTY table "anything
for me?" every 30 s, spent a Free-plan quota on call volume alone. Both fixes are the same two ideas, so they live
here once instead of once per product:

* :class:`TTLCache` — read-through cache, ``ttl_s`` seconds (keep it <= 60 for settings / credentials), explicit
  ``invalidate`` for the write path of the SAME process, thread-safe (jobs run in worker threads), bounded.
  A loader that RAISES caches nothing (the next call retries): a failure is never remembered as an answer.
  Per-key single-flight (a stampede on one key loads once), an ``aget`` for async loaders and an opt-in
  serve-stale-while-loading.
* :class:`IdleGate` — a periodic job asks ``due()`` first; an empty tick calls ``idle()`` (next look in at most
  ``fallback_s``, or sooner when the caller knows the next due instant); a producer in the same process calls
  ``wake()`` so the work it just queued is picked up at once. The job stays registered at its cadence; only the
  DB call is skipped.

Pure stdlib, no IO: safe in the ``primitives`` layer. The clock is injectable so a test advances time
instead of sleeping.
"""
# NOC-REMEDIATE[ttl-cache-adopt]: hand-rolled TTL caches that should move onto TTLCache (epoch-fenced invalidation):
# api/auth/token_cache.py, domain/module_enablement/store.py, domain/licensing.py, api/auth/org_selection.py — 2026-11-10.
from __future__ import annotations

import asyncio
import logging
import threading
import time
from typing import Awaitable, Callable, Generic, Hashable, Optional, TypeVar

K = TypeVar("K", bound=Hashable)
V = TypeVar("V")

_MISSING = object()
_log = logging.getLogger(__name__)


class _Flight:
    """One in-progress load of one key. Waiters block on ``event`` and read ``value`` / ``exc`` after it fires."""

    __slots__ = ("event", "value", "exc")

    def __init__(self) -> None:
        self.event = threading.Event()
        self.value: object = _MISSING
        self.exc: Optional[BaseException] = None


class _AFlight:
    """The async twin of :class:`_Flight`: the load runs as its own task, so a cancelled caller never strands the
    others; ``waiters`` lets the last caller to leave cancel it."""

    __slots__ = ("loop", "task", "waiters")

    def __init__(self, loop: asyncio.AbstractEventLoop) -> None:
        self.loop = loop
        self.task: Optional["asyncio.Future[object]"] = None
        self.waiters = 0


class TTLCache(Generic[K, V]):
    """Read-through TTL cache. ``get(key, loader)`` returns the cached value while it is younger than ``ttl_s``.

    **Single-flight per key.** Concurrent misses on the SAME key run the loader once; the other callers wait for
    its result (or its exception: a failed load is shared with the callers that were waiting, never cached).
    Different keys load in parallel: the lock is held only for bookkeeping, never across a loader. ``aget`` is
    the same contract for ``async`` loaders.

    **Serve-stale-while-loading (opt-in).** ``stale_ttl_s > 0`` keeps an expired value usable for that many extra
    seconds: the first caller after expiry starts ONE background refresh and every caller returns the stale value
    at once instead of waiting. A refresh that fails is logged and the stale value keeps being served until the
    window closes; past it the caller blocks for a fresh load as usual. Off by default, so existing users keep
    the strict TTL.

    ``invalidate`` bumps an epoch; a load that STARTED before it never writes its (stale) value back, so a write
    that invalidates while a read is in flight is not undone for the whole TTL. It also detaches the in-flight
    load, so a read issued AFTER the invalidate starts a fresh load instead of joining the pre-invalidate one. An
    async caller that cannot hand ``get`` a sync loader captures :attr:`epoch` before its read and passes it to
    :meth:`put` (or uses :meth:`aget`)."""

    def __init__(
        self,
        ttl_s: float,
        *,
        max_entries: int = 256,
        clock: Callable[[], float] = time.monotonic,
        stale_ttl_s: float = 0.0,
    ) -> None:
        if ttl_s <= 0:
            raise ValueError("ttl_s must be > 0")
        if stale_ttl_s < 0:
            raise ValueError("stale_ttl_s must be >= 0")
        self._ttl = float(ttl_s)
        self._stale = float(stale_ttl_s)
        self._max = max(1, int(max_entries))
        self._clock = clock
        self._lock = threading.Lock()
        self._items: dict[K, tuple[float, V]] = {}
        self._flights: dict[K, _Flight] = {}
        self._aflights: dict[K, _AFlight] = {}
        self._epoch = 0
        self.loader_runs = 0  # how many times a `get` loader ran to completion (tests and ops read it)

    def __len__(self) -> int:
        with self._lock:
            return len(self._items)

    @property
    def epoch(self) -> int:
        with self._lock:
            return self._epoch

    # ── lookup ────────────────────────────────────────────────────────────────

    def _lookup(self, key: K) -> tuple[object, object]:
        """``(fresh, stale)`` for ``key``, each ``_MISSING`` when not applicable. Caller holds the lock."""
        hit = self._items.get(key, _MISSING)
        if hit is _MISSING:
            return _MISSING, _MISSING
        age = self._clock() - hit[0]  # type: ignore[index]
        if age < self._ttl:
            return hit[1], _MISSING  # type: ignore[index]
        if self._stale and age < self._ttl + self._stale:
            return _MISSING, hit[1]  # type: ignore[index]
        return _MISSING, _MISSING

    def _store(self, key: K, value: V, epoch: Optional[int]) -> bool:
        """``put`` without taking the lock. Caller holds it."""
        if epoch is not None and epoch != self._epoch:
            return False
        if len(self._items) >= self._max and key not in self._items:
            self._items.pop(next(iter(self._items)))
        self._items[key] = (self._clock(), value)
        return True

    # ── sync ──────────────────────────────────────────────────────────────────

    def get(self, key: K, loader: Callable[[], V]) -> V:
        with self._lock:
            fresh, stale = self._lookup(key)
            if fresh is not _MISSING:
                return fresh  # type: ignore[return-value]
            flight = self._flights.get(key)
            leader = flight is None
            if flight is None:
                flight = self._flights[key] = _Flight()
            epoch = self._epoch
        if stale is not _MISSING:
            if leader:
                threading.Thread(
                    target=self._refresh_quietly,
                    args=(key, flight, loader, epoch),
                    daemon=True,
                    name="ttlcache-refresh",
                ).start()
            return stale  # type: ignore[return-value]
        if not leader:
            flight.event.wait()
            if flight.exc is not None:
                raise flight.exc
            return flight.value  # type: ignore[return-value]
        return self._lead(key, flight, loader, epoch)

    def _lead(self, key: K, flight: _Flight, loader: Callable[[], V], epoch: int) -> V:
        try:
            value = loader()  # outside the lock: a slow read must not serialise unrelated keys
        except BaseException as exc:
            flight.exc = exc
            self._land(key, flight)
            raise
        flight.value = value
        self._land(key, flight, store=(value, epoch))
        return value

    def _land(self, key: K, flight: _Flight, *, store: Optional[tuple[V, int]] = None) -> None:
        with self._lock:
            if store is not None:
                self.loader_runs += 1
                self._store(key, store[0], store[1])
            if self._flights.get(key) is flight:  # invalidate may already have detached it
                del self._flights[key]
        flight.event.set()

    def _refresh_quietly(self, key: K, flight: _Flight, loader: Callable[[], V], epoch: int) -> None:
        try:
            self._lead(key, flight, loader, epoch)
        except Exception:
            _log.warning(
                "ttl_cache: background refresh of %r failed; serving stale until the window closes", key, exc_info=True
            )

    # ── async ─────────────────────────────────────────────────────────────────

    async def aget(self, key: K, loader: Callable[[], Awaitable[V]]) -> V:
        """``get`` for an ``async`` loader: concurrent misses on one key await the SAME load.

        The load runs as its own task, so a cancelled caller does not fail the others; when the LAST caller
        leaves, the load is cancelled and the key is free for the next read. A flight started on another event
        loop is never joined (its task cannot be awaited here): that caller loads on its own."""
        loop = asyncio.get_running_loop()
        with self._lock:
            fresh, stale = self._lookup(key)
            if fresh is not _MISSING:
                return fresh  # type: ignore[return-value]
            flight = self._aflights.get(key)
            joinable = flight is None or flight.loop is loop
            leader = flight is None or not joinable
            if leader:
                flight = _AFlight(loop)
                if joinable:  # register only when no foreign-loop flight already owns the slot
                    self._aflights[key] = flight
            epoch = self._epoch
        assert flight is not None
        if leader:
            flight.task = asyncio.ensure_future(self._arun(key, flight, loader, epoch, quiet=stale is not _MISSING))
        if stale is not _MISSING:
            return stale  # type: ignore[return-value]
        assert flight.task is not None
        flight.waiters += 1
        try:
            return await asyncio.shield(flight.task)  # type: ignore[return-value]
        except asyncio.CancelledError:
            if flight.waiters <= 1 and not flight.task.done():
                self._detach_async(key, flight)
                flight.task.cancel()
            raise
        finally:
            flight.waiters -= 1

    async def _arun(
        self, key: K, flight: _AFlight, loader: Callable[[], Awaitable[V]], epoch: int, *, quiet: bool
    ) -> V:
        try:
            value = await loader()
        except asyncio.CancelledError:
            self._detach_async(key, flight)
            raise
        except Exception:
            self._detach_async(key, flight)
            if quiet:  # a background refresh has no caller to hand the error to
                _log.warning(
                    "ttl_cache: background refresh of %r failed; serving stale until the window closes",
                    key,
                    exc_info=True,
                )
                return None  # type: ignore[return-value]
            raise
        with self._lock:
            self.loader_runs += 1
            self._store(key, value, epoch)
            if self._aflights.get(key) is flight:
                del self._aflights[key]
        return value

    def _detach_async(self, key: K, flight: _AFlight) -> None:
        with self._lock:
            if self._aflights.get(key) is flight:
                del self._aflights[key]

    # ── plain API (unchanged) ─────────────────────────────────────────────────

    def peek(self, key: K, default: Optional[V] = None) -> Optional[V]:
        """The fresh cached value, or ``default``. For an async caller that cannot hand ``get`` a sync loader."""
        with self._lock:
            fresh, _ = self._lookup(key)
            return default if fresh is _MISSING else fresh  # type: ignore[return-value]

    def put(self, key: K, value: V, *, epoch: Optional[int] = None) -> bool:
        """Store ``value``. With ``epoch`` (captured before the read that produced it) the write is dropped when an
        ``invalidate`` happened since: returns whether it was stored."""
        with self._lock:
            return self._store(key, value, epoch)

    def invalidate(self, key: Optional[K] = None) -> None:
        """Drop one key, or everything (``key=None``), and fence every load already in flight."""
        with self._lock:
            self._epoch += 1
            if key is None:
                self._items.clear()
                self._flights.clear()
                self._aflights.clear()
            else:
                self._items.pop(key, None)
                self._flights.pop(key, None)
                self._aflights.pop(key, None)


class IdleGate:
    """Skip-ticks gate for a periodic job: ``due()`` -> work or probe; ``idle()`` after an empty tick; ``wake()``
    from a producer. Starts due, so the first tick after boot always looks.

    A ``wake()`` that lands while a probe is in flight is never lost: ``due()`` records the epoch it saw and
    ``idle()`` only applies when no wake arrived since."""

    def __init__(self, fallback_s: float, *, clock: Callable[[], float] = time.monotonic) -> None:
        if fallback_s <= 0:
            raise ValueError("fallback_s must be > 0")
        self._fallback = float(fallback_s)
        self._clock = clock
        self._lock = threading.Lock()
        self._next_at = 0.0
        self._epoch = 0
        self._probe_epoch = 0
        self._failures = 0
        self.probes = 0  # ticks that did look (tests and ops read it)

    def due(self) -> bool:
        with self._lock:
            if self._clock() >= self._next_at:
                self.probes += 1
                self._probe_epoch = self._epoch
                return True
            return False

    def idle(self, *, next_due_in_s: Optional[float] = None) -> None:
        """The tick found nothing. Look again in ``fallback_s`` -- or sooner, when the caller knows work is due
        in ``next_due_in_s`` seconds (a campaign scheduled for later). Ignored when a ``wake()`` arrived while the
        probe ran: that producer's work is not covered by what the probe read."""
        delay = self._fallback if next_due_in_s is None else max(0.0, min(self._fallback, float(next_due_in_s)))
        with self._lock:
            self._failures = 0
            if self._epoch != self._probe_epoch:
                return
            self._next_at = self._clock() + delay

    def busy(self) -> None:
        """The tick found work (or failed): look again on the very next tick."""
        with self._lock:
            self._epoch += 1
            self._failures = 0
            self._next_at = 0.0

    wake = busy

    def failed(self, *, base_s: float = 30.0) -> None:
        """A tick FAILED (a 402 outage, a 5xx): retry with exponential backoff -- ``base_s``, 2x, 4x ... capped at
        ``fallback_s`` -- instead of at the tick rate. A success (``idle``/``busy``) resets it; a ``wake()`` that
        arrived during the probe still makes the next tick look."""
        with self._lock:
            self._failures += 1
            delay = min(self._fallback, float(base_s) * (2 ** (self._failures - 1)))
            if self._epoch != self._probe_epoch:
                return
            self._next_at = self._clock() + delay


__all__ = ["IdleGate", "TTLCache"]
