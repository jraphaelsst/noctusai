"""Notification pacing — the seed rule that every notification on one sending line leaves >= 10 s after the previous one.

THE RULE (owner, 2026-11-30): "multiple notifications must be dispatched at least 10 s apart" — no WhatsApp bursts from a
line, whatever product sends and however many recipients a notice has. It is a SEED rule, not a per-product sleep:
every notification send path calls ``pace_notification(key)`` (sync) / ``pace_notification_async(key)`` right before
handing one message to a transport, with ``key`` naming the SENDING line + channel (``owner_line:whatsapp``,
``org:<org_id>:whatsapp``, ...). Two sends with the same key are at least ``NOTIFICATION_MIN_GAP_SECONDS`` apart.

Shapes (Fake + Real + factory, `KB § PATTERNS/backend/seed-fake-real-adapter.md`):

* ``InProcessNotificationPacer`` — per-key next-free time in this process (clock + sleep injectable). The fallback when
  no Redis is configured; correct for a single process only.
* ``RedisNotificationPacer`` — the fleet-wide one: a send claims ``noc:notif_pace:<key>`` with ``SET NX PX <gap>``; a
  claim that fails sleeps for the key's remaining TTL and retries. Every process sharing the Redis therefore respects
  the same 10 s, which matters because the owner line is used by core, agents and social-wiring at once. A Redis error
  is logged ERROR and that send falls back to the in-process pacer (pacing degrades to per-process; nothing is skipped).
* ``make_notification_pacer(redis_client_factory)`` — Redis when a factory is given, else in-process (logged).

The seed framework installs the process pacer at startup (``configure_notification_pacer``). Under pytest an
unconfigured process gets a zero-gap pacer (``running_under_pytest``), so product suites never sleep; the pacer's own
tests build explicit pacers.
"""
from __future__ import annotations

import asyncio
import logging
import sys
import threading
import time
from typing import Any, Callable, Optional, Protocol

logger = logging.getLogger(__name__)

NOTIFICATION_MIN_GAP_SECONDS = 10.0
#: The longest a single send waits for its turn before it is sent anyway and the wait is logged ERROR (a stuck key must
#: never silence a warning; 10 min = 60 notifications queued on one line).
MAX_WAIT_SECONDS = 600.0
REDIS_KEY_PREFIX = "noc:notif_pace:"


class NotificationPacer(Protocol):
    min_gap: float

    def wait_turn(self, key: str) -> float:
        """Block until a send on ``key`` may leave; return the seconds waited."""
        ...


class InProcessNotificationPacer:
    """Per-key spacing inside this process. Thread-safe: each caller reserves its slot under the lock, then sleeps."""

    def __init__(
        self,
        min_gap: float = NOTIFICATION_MIN_GAP_SECONDS,
        *,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if min_gap < 0:
            raise ValueError("min_gap must be >= 0")
        self.min_gap = float(min_gap)
        self._clock = clock
        self._sleep = sleep
        self._next_free: dict[str, float] = {}
        self._lock = threading.Lock()

    def wait_turn(self, key: str) -> float:
        with self._lock:
            now = self._clock()
            slot = max(now, self._next_free.get(key, now))
            self._next_free[key] = slot + self.min_gap
        wait = slot - now
        if wait > 0:
            self._sleep(wait)
        return max(0.0, wait)


class RedisNotificationPacer:
    """Fleet-wide spacing through Redis ``SET NX PX``: the key exists for ``min_gap`` after each send."""

    def __init__(
        self,
        redis_client_factory: Callable[[], Any],
        min_gap: float = NOTIFICATION_MIN_GAP_SECONDS,
        *,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
        max_wait: float = MAX_WAIT_SECONDS,
        fallback: Optional[InProcessNotificationPacer] = None,
    ) -> None:
        self.min_gap = float(min_gap)
        self._redis = redis_client_factory
        self._clock = clock
        self._sleep = sleep
        self._max_wait = max_wait
        self._fallback = fallback or InProcessNotificationPacer(min_gap, clock=clock, sleep=sleep)

    def wait_turn(self, key: str) -> float:
        if self.min_gap <= 0:
            return 0.0
        rkey = REDIS_KEY_PREFIX + key
        started = self._clock()
        try:
            client = self._redis()
            while True:
                if client.set(rkey, "1", nx=True, px=int(self.min_gap * 1000)):
                    return self._clock() - started
                waited = self._clock() - started
                if waited >= self._max_wait:
                    logger.error("notification pacing: waited %.0fs for %s — sending anyway", waited, key)
                    return waited
                ttl_ms = client.pttl(rkey)
                # pttl -2 (gone) / -1 (no TTL: never set by us) => retry at once / after a short pause
                self._sleep(min(self.min_gap, max(0.05, (ttl_ms if ttl_ms and ttl_ms > 0 else 50) / 1000.0)))
        except Exception:  # noqa: BLE001 — loud; pacing degrades to this process, the send still happens
            logger.error("notification pacing: Redis unavailable for %s — pacing in-process only", key, exc_info=True)
            return self._fallback.wait_turn(key)


def org_line_key(org_id: Any, canal: str) -> str:
    """Pacing key of a client org's own sending line (its WhatsApp line / its mailbox)."""
    return f"org:{org_id}:{canal}"


def owner_line_key(canal: str) -> str:
    """Pacing key of NoctusAI's own line (owner line WhatsApp / the platform no-reply mailbox)."""
    return f"owner_line:{canal}"


def running_under_pytest() -> bool:
    """Same signal as the audit sink: ``pytest`` imported anywhere in the process (collection included)."""
    return "pytest" in sys.modules


def make_notification_pacer(
    redis_client_factory: Optional[Callable[[], Any]], *, min_gap: float = NOTIFICATION_MIN_GAP_SECONDS,
) -> NotificationPacer:
    """Redis-backed (fleet-wide) when a client factory is given; in-process otherwise (logged WARNING)."""
    if redis_client_factory is None:
        logger.warning("notification pacing: no Redis — notifications are spaced per process only")
        return InProcessNotificationPacer(min_gap)
    return RedisNotificationPacer(redis_client_factory, min_gap)


_pacer: Optional[NotificationPacer] = None
_default_lock = threading.Lock()


def configure_notification_pacer(pacer: Optional[NotificationPacer]) -> None:
    global _pacer
    _pacer = pacer


def get_notification_pacer() -> NotificationPacer:
    """The installed pacer; unconfigured => in-process 10 s (zero gap under pytest)."""
    global _pacer
    if _pacer is None:
        with _default_lock:
            if _pacer is None:
                _pacer = InProcessNotificationPacer(0.0 if running_under_pytest() else NOTIFICATION_MIN_GAP_SECONDS)
    return _pacer


def pace_notification(key: str, *, pacer: Optional[NotificationPacer] = None) -> float:
    """Block until a notification on ``key`` (sending line + channel) may leave. Never raises."""
    try:
        return (pacer or get_notification_pacer()).wait_turn(key)
    except Exception:  # noqa: BLE001 — pacing never blocks a warning from going out
        logger.error("notification pacing failed for %s — sending without the wait", key, exc_info=True)
        return 0.0


async def pace_notification_async(key: str, *, pacer: Optional[NotificationPacer] = None) -> float:
    """``pace_notification`` without blocking the event loop (the wait runs on a worker thread)."""
    return await asyncio.to_thread(pace_notification, key, pacer=pacer)


__all__ = [
    "MAX_WAIT_SECONDS",
    "NOTIFICATION_MIN_GAP_SECONDS",
    "InProcessNotificationPacer",
    "NotificationPacer",
    "RedisNotificationPacer",
    "configure_notification_pacer",
    "get_notification_pacer",
    "make_notification_pacer",
    "org_line_key",
    "owner_line_key",
    "pace_notification",
    "pace_notification_async",
    "running_under_pytest",
]
