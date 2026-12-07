"""Outbound rate limiting for every external integration — the shared
client-side pacing + backoff primitive.

**Why this exists.** Bursting requests at an external API gets us
throttled or banned. It bit the Meta Marketing API (the 12-month ads
backfill tripped Meta's user-level limit mid-run, 2026-07-23) and the
Cloudflare MCP before it. Each integration used to fire ``httpx`` calls
as fast as the code looped, with no pacing and no principled backoff.

**Two independent protections, both needed:**

1. **Pacing (token bucket).** ``acquire(bucket)`` blocks the caller just
   long enough to hold the sustained request rate for that provider
   below a safe ceiling, while allowing a small burst. This is what
   keeps us from *hitting* the limit in the first place. Keyed by a
   ``bucket`` name (one per provider/host) so a slow provider doesn't
   throttle a fast one.

2. **Backoff-on-signal (`retry_with_backoff`).** When the provider still
   says "slow down" (HTTP 429, or a provider-specific rate-limit error),
   honor its ``Retry-After`` if given, else exponential backoff with
   jitter, bounded by a max attempt count. This is what makes us recover
   *gracefully* instead of hammering a throttled endpoint (which extends
   the ban).

**This is NOT the inbound limiter.** ``noctusai_lib.api.rate_limit_policies``
protects OUR endpoints (slowapi, requests coming IN). This module paces
requests going OUT to third parties. Different direction, different
concern.

**Config.** Per-bucket rate/burst default to conservative values and are
overridable via env (``NOC_RL_<BUCKET>_RPS`` / ``_BURST``) so a provider
can be tuned without a code change. Unknown buckets get the global
default. All clocks/sleeps are injectable for deterministic tests.
"""
from __future__ import annotations

import logging
import os
import dataclasses
import datetime as _dt
import email.utils
import math
import random
import threading
import time
from dataclasses import dataclass
from typing import Any, Callable, Protocol, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")

# ─── Config ─────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class BucketConfig:
    """Per-provider pacing + backoff policy.

    ``rate_per_sec`` — sustained requests/second the bucket refills at.
    ``burst`` — bucket capacity (max tokens = max back-to-back calls
    before pacing kicks in). ``max_retries`` / ``base_backoff`` /
    ``max_backoff`` govern ``retry_with_backoff``."""

    rate_per_sec: float
    burst: float
    max_retries: int = 5
    base_backoff: float = 2.0
    max_backoff: float = 60.0
    # Longest vendor ``Retry-After`` we will sleep through INLINE. A hint past
    # this is NOT retried early (that extends the throttle) and NOT silently
    # clamped: ``RetryLater`` is raised so the job layer reschedules at T.
    max_retry_after: float = 300.0


# Conservative defaults. Meta's Marketing API is the sensitive one (the
# backfill that motivated this): pace to a few requests/second with a
# small burst. Providers not listed fall back to _DEFAULT.
_DEFAULT = BucketConfig(rate_per_sec=5.0, burst=10.0)

# Refill is float arithmetic, so after "exactly enough" elapsed time a bucket
# can sit at 0.9999999999 tokens. The follow-up sleep (deficit/rate ~ 1e-16 s)
# is then absorbed by the clock's float (t + 1e-16 == t): on the VirtualClock
# that never advances — an infinite loop (it hung the Instagram-insights
# per-metric retry tests, 2026-10-06); on the real clock a pointless spin.
# Treat a deficit below this as "available".
_TOKEN_EPSILON = 1e-9
_DEFAULTS: dict[str, BucketConfig] = {
    "meta": BucketConfig(rate_per_sec=3.0, burst=5.0, max_retries=6),
    # Meta Ads API (Marketing API) — paced to the AD-ACCOUNT SCORE, not to the
    # user-level limit above: per ad account a read is 1 point, the score decays
    # over 300 s, and at the development tier a score of 60 blocks the account
    # for 300 s (code 17 / subcode 2446079). Over any 300 s window this bucket
    # admits at most burst + 300 * rate = 20 + 30 = 50 reads (< 60, leaving room
    # for the app's own sync on the same account). A block surfaces as
    # `MetaRetryLater` (its 300 s wait exceeds max_retry_after): never retried
    # inline, because a retry inside the block is scored and extends it.
    # Full tier (max score 9000): raise via NOC_RL_META_ADS_RPS / _BURST.
    # 2026-12-03: a live report batch was blocked after 1 of 5 properties.
    "meta_ads": BucketConfig(rate_per_sec=0.1, burst=20.0, max_retries=2, max_retry_after=60.0),
    "google": BucketConfig(rate_per_sec=8.0, burst=16.0),
    "youtube": BucketConfig(rate_per_sec=3.0, burst=6.0),
    "whatsapp": BucketConfig(rate_per_sec=5.0, burst=10.0),
    # WhatsApp GROUP administration (add/remove participant, invite-link
    # get/revoke) — deliberately far slower than the "whatsapp" messaging
    # bucket above. Bulk participant adds/removes paced at 5 rps / burst 10
    # is the WhatsApp-ban vector for group ops; this bucket exists so
    # products never reuse the hot messaging bucket for group mutation.
    "whatsapp_groups": BucketConfig(rate_per_sec=0.2, burst=1.0),
    # (Notifications are NOT paced here: the >= 10 s rule between notifications on one sending line lives in
    #  domain.notification_catalog.pacing, fleet-wide through Redis — the old "notificacoes" bucket allowed bursts of 5.)
    "mailchimp": BucketConfig(rate_per_sec=8.0, burst=10.0),
    "vista": BucketConfig(rate_per_sec=5.0, burst=10.0),
    "llm": BucketConfig(rate_per_sec=8.0, burst=16.0),
    # OpenAI embeddings — the push-time cache refresh embeds many chunks in
    # one burst; unpaced it 429s and the SDK's own retries storm until the
    # push hangs (bless, 2026-07-24). A conservative sustained rate with a
    # small burst keeps us under the account's embeddings RPM.
    "openai_embed": BucketConfig(rate_per_sec=6.0, burst=6.0, max_retries=6),
}


# Runtime per-bucket overrides (``configure_bucket``) — the seam a multi-tenant
# product uses to give ONE org its own budget (bucket ``"vista:<org_id>"``)
# without touching the process environment. Wins over env + built-ins.
_overrides: dict[str, BucketConfig] = {}


def configure_bucket(
    bucket: str, *, rate_per_sec: float, burst: float | None = None, like: str | None = None
) -> bool:
    """Pin ``bucket``'s pacing at runtime. Retry/backoff knobs are inherited from ``like``
    (default: the bucket's own built-in). Returns True when the effective config CHANGED (the cached
    token buckets are then dropped so the new rate applies at once); a repeat call is a no-op, so
    a per-request adapter can call it every time without resetting a half-spent bucket."""
    if not (rate_per_sec > 0):
        raise ValueError(f"rate_per_sec must be > 0, got {rate_per_sec!r}")
    base = _DEFAULTS.get(like or bucket, _DEFAULT)
    cfg = dataclasses.replace(base, rate_per_sec=float(rate_per_sec), burst=float(burst) if burst else max(1.0, float(rate_per_sec) * 2))
    if _overrides.get(bucket) == cfg:
        return False
    _overrides[bucket] = cfg
    limiter._buckets.pop(bucket, None)
    _async_registry._buckets.pop(bucket, None)
    return True


def _config_for(bucket: str) -> BucketConfig:
    """Resolve a bucket's config: runtime override → env override → built-in default →
    global default. Env vars: ``NOC_RL_<BUCKET>_RPS`` (float) and
    ``NOC_RL_<BUCKET>_BURST`` (float)."""
    if bucket in _overrides:
        return _overrides[bucket]
    base = _DEFAULTS.get(bucket.split(":", 1)[0] if ":" in bucket else bucket, _DEFAULTS.get(bucket, _DEFAULT))
    key = bucket.split(":", 1)[0].upper()  # "vista:<org>" reads the NOC_RL_VISTA_* env of its family
    mra = os.getenv(f"NOC_RL_{key}_MAX_RETRY_AFTER")
    if mra:
        try:
            base = dataclasses.replace(base, max_retry_after=float(mra))
        except ValueError:
            logger.warning(
                "rate_limit: bad NOC_RL_%s_MAX_RETRY_AFTER=%r — using default", key, mra
            )
    rps = os.getenv(f"NOC_RL_{key}_RPS")
    burst = os.getenv(f"NOC_RL_{key}_BURST")
    if rps is None and burst is None:
        return base
    try:
        return BucketConfig(
            rate_per_sec=float(rps) if rps else base.rate_per_sec,
            burst=float(burst) if burst else base.burst,
            max_retries=base.max_retries,
            base_backoff=base.base_backoff,
            max_backoff=base.max_backoff,
            max_retry_after=base.max_retry_after,
        )
    except ValueError:
        logger.warning(
            "rate_limit: bad env override for bucket %r (rps=%r burst=%r) — using default",
            bucket, rps, burst,
        )
        return base


# ─── Clock seam (injectable for tests) ──────────────────────────────────────


class Clock(Protocol):
    def monotonic(self) -> float: ...
    def sleep(self, seconds: float) -> None: ...


class _RealClock:
    def monotonic(self) -> float:
        return time.monotonic()

    def sleep(self, seconds: float) -> None:
        if seconds > 0:
            time.sleep(seconds)


class VirtualClock:
    """A clock whose ``sleep`` advances virtual time instead of the wall
    clock — so pacing/backoff LOGIC runs for real (tokens refill, retries
    count) but a test never actually waits. Set it as the default in a
    test fixture via ``set_default_clock`` + ``limiter._reset()``."""

    def __init__(self, start: float = 0.0) -> None:
        self._t = start

    def monotonic(self) -> float:
        return self._t

    def sleep(self, seconds: float) -> None:
        if seconds > 0:
            self._t += seconds


# Process-wide default clock. Lazily resolved (read at call time, not
# def/bind time) so a test can swap it via `set_default_clock`. Prod uses
# the real clock; tests install a VirtualClock so pacing never wall-waits.
_default_clock: Clock = _RealClock()


def _resolve_clock(clock: Clock | None) -> Clock:
    return clock if clock is not None else _default_clock


def set_default_clock(clock: Clock) -> None:
    """Swap the process-wide default clock (tests only). Call
    ``limiter._reset()`` afterwards so already-built buckets pick it up."""
    global _default_clock
    _default_clock = clock


def reset_default_clock() -> None:
    """Restore the real clock (test teardown)."""
    global _default_clock
    _default_clock = _RealClock()


# ─── Token bucket ────────────────────────────────────────────────────────────


class TokenBucket:
    """Thread-safe token bucket. ``acquire`` removes one token, blocking
    (sleeping) until one is available — so N concurrent threads calling
    the same provider are paced together, not each independently."""

    def __init__(self, config: BucketConfig, clock: Clock | None = None) -> None:
        self._rate = config.rate_per_sec
        self._capacity = config.burst
        self._clock = _resolve_clock(clock)
        self._tokens = config.burst
        self._last = self._clock.monotonic()
        self._lock = threading.Lock()

    def _refill_locked(self) -> None:
        now = self._clock.monotonic()
        elapsed = now - self._last
        if elapsed > 0:
            self._tokens = min(self._capacity, self._tokens + elapsed * self._rate)
            self._last = now

    def acquire(self, tokens: float = 1.0) -> float:
        """Block until ``tokens`` are available, then consume them.
        Returns the seconds waited (0.0 if immediate) — useful for
        telemetry/tests."""
        waited = 0.0
        # poll-budget: in-process token-bucket wait (clock sleep, no I/O); 0 calls/tick; worst 0/day remote calls; idle=event
        while True:
            with self._lock:
                self._refill_locked()
                # Epsilon — see `_TOKEN_EPSILON`.
                if self._tokens + _TOKEN_EPSILON >= tokens:
                    self._tokens = max(0.0, self._tokens - tokens)
                    return waited
                deficit = tokens - self._tokens
                sleep_for = deficit / self._rate if self._rate > 0 else 0.05
            # Sleep OUTSIDE the lock so other threads can refill/observe.
            self._clock.sleep(sleep_for)
            waited += sleep_for


# ─── Registry ────────────────────────────────────────────────────────────────


class RateLimiter:
    """Registry of named token buckets. One process-wide instance
    (``limiter``) is shared by every integration."""

    def __init__(self, clock: Clock | None = None) -> None:
        self._clock = clock
        self._buckets: dict[str, TokenBucket] = {}
        self._lock = threading.Lock()

    def bucket(self, name: str) -> TokenBucket:
        with self._lock:
            b = self._buckets.get(name)
            if b is None:
                b = TokenBucket(_config_for(name), clock=self._clock)
                self._buckets[name] = b
            return b

    def acquire(self, name: str, tokens: float = 1.0) -> float:
        return self.bucket(name).acquire(tokens)

    def config(self, name: str) -> BucketConfig:
        return _config_for(name)

    # Test seam: reset buckets (e.g. after patching config).
    def _reset(self) -> None:
        with self._lock:
            self._buckets.clear()


limiter = RateLimiter()


def acquire(bucket: str, tokens: float = 1.0) -> float:
    """Pace one outbound request against ``bucket`` — blocks until a
    token is free. Call this immediately before every external HTTP
    request for that provider. SYNC — do NOT call from an async coroutine
    (it would block the event loop); use ``acquire_async`` there."""
    return limiter.acquire(bucket, tokens)


# ─── Async pacing (for httpx.AsyncClient / async integrations) ──────────────


class _AsyncBucketState:
    """The token-bucket math for the async path. Reuses the same config +
    virtual/real clock as the sync bucket; the only difference is the wait
    is an ``await asyncio.sleep`` (never a thread block), so it cannot
    stall the event loop mailchimp/vista/etc run on."""

    def __init__(self, config: BucketConfig, clock: Clock | None = None) -> None:
        import asyncio

        self._rate = config.rate_per_sec
        self._capacity = config.burst
        self._clock = _resolve_clock(clock)
        self._tokens = config.burst
        self._last = self._clock.monotonic()
        self._lock = asyncio.Lock()

    def _refill_locked(self) -> None:
        now = self._clock.monotonic()
        elapsed = now - self._last
        if elapsed > 0:
            self._tokens = min(self._capacity, self._tokens + elapsed * self._rate)
            self._last = now

    async def acquire(self, tokens: float = 1.0) -> float:
        import asyncio

        waited = 0.0
        # poll-budget: in-process token-bucket wait (async clock sleep, no I/O); 0 calls/tick; worst 0/day remote calls; idle=event
        while True:
            async with self._lock:
                self._refill_locked()
                # Epsilon — see `_TOKEN_EPSILON`.
                if self._tokens + _TOKEN_EPSILON >= tokens:
                    self._tokens = max(0.0, self._tokens - tokens)
                    return waited
                deficit = tokens - self._tokens
                sleep_for = deficit / self._rate if self._rate > 0 else 0.05
            # A VirtualClock advances time on .sleep so tests never really
            # wait; the real clock uses asyncio.sleep so the loop keeps
            # serving other tasks.
            if isinstance(self._clock, VirtualClock):
                self._clock.sleep(sleep_for)
            else:
                await asyncio.sleep(sleep_for)
            waited += sleep_for


class _AsyncRegistry:
    def __init__(self) -> None:
        self._buckets: dict[str, _AsyncBucketState] = {}

    def bucket(self, name: str) -> _AsyncBucketState:
        b = self._buckets.get(name)
        if b is None:
            b = _AsyncBucketState(_config_for(name))
            self._buckets[name] = b
        return b

    def _reset(self) -> None:
        self._buckets.clear()


_async_registry = _AsyncRegistry()


async def acquire_async(bucket: str, tokens: float = 1.0) -> float:
    """Async twin of ``acquire`` — pace one outbound request without
    blocking the event loop. Call before every request in an async client
    (``await acquire_async("mailchimp")``)."""
    return await _async_registry.bucket(bucket).acquire(tokens)


async def retry_with_backoff_async(
    fn: Callable[[], Any],
    *,
    bucket: str = "default",
    is_retryable: Callable[[BaseException], bool],
    retry_after: Callable[[BaseException], float | None] | None = None,
    clock: Clock | None = None,
    retry_later_factory: "RetryLaterFactory | None" = None,
) -> Any:
    """Async twin of ``retry_with_backoff``. ``fn`` is an async callable
    (returns an awaitable). Same backoff policy; waits with
    ``await asyncio.sleep`` (or virtual time under a VirtualClock)."""
    import asyncio

    cfg = _config_for(bucket)
    clk = _resolve_clock(clock)
    attempt = 0
    # poll-budget: retry loop around the caller's provider call, bounded by max_retries (5-6) with backoff + Retry-After; 1 calls/tick (the retried call); worst 0/day extra calls when nothing fails, max_retries extra per failing call; idle=backoff
    while True:
        try:
            return await fn()
        except BaseException as exc:  # noqa: BLE001 — re-raised if not retryable
            if not is_retryable(exc):
                raise
            attempt += 1
            if attempt > cfg.max_retries:
                logger.warning(
                    "rate_limit[%s] async: retryable error persisted after %d "
                    "retries — giving up: %s", bucket, cfg.max_retries, exc,
                )
                raise
            hinted = retry_after(exc) if retry_after else None
            delay = _choose_delay(attempt, cfg, clk, hinted, bucket, exc, retry_later_factory)
            logger.info(
                "rate_limit[%s] async: retryable (attempt %d/%d) — backing off %.1fs: %s",
                bucket, attempt, cfg.max_retries, delay, exc,
            )
            if isinstance(clk, VirtualClock):
                clk.sleep(delay)
            else:
                await asyncio.sleep(delay)


# ─── Backoff-on-signal ───────────────────────────────────────────────────────


class RateLimitedError(Protocol):
    """Structural type for a provider error that carries retry info."""

    ...


def _backoff_delay(attempt: int, cfg: BucketConfig, clock: Clock) -> float:
    """Exponential backoff with full jitter, capped at ``max_backoff``.
    ``attempt`` is 1-based."""
    ceiling = min(cfg.max_backoff, cfg.base_backoff * (2 ** (attempt - 1)))
    # Full jitter (AWS recipe): uniform in [0, ceiling] — avoids
    # thundering-herd retries. random is fine here (not a security path).
    return random.uniform(0, ceiling)  # noqa: S311


class RetryLater(Exception):
    """The vendor asked us to wait longer than the bucket's
    ``max_retry_after``. Retrying inline would either block a worker for
    minutes or (worse) retry early and extend the throttle, so the call is
    NOT retried: the caller (job layer) reschedules at ``retry_at``.

    ``delay`` is seconds from raise time; ``retry_at`` is an aware UTC
    datetime; ``__cause__`` is the original vendor error.

    A vendor adapter whose callers already ``except <VendorError>`` passes
    ``retry_later_factory=`` to the retry helpers so the raised object is
    BOTH its own error type and a ``RetryLater`` (see ``MetaRetryLater``);
    such a subclass sets the fields via ``_set_retry_later`` and must not
    rely on ``RetryLater.__init__`` (cooperative ``super()`` is unsafe with
    differing ``__init__`` signatures)."""

    def __init__(self, bucket: str, delay: float, cause: BaseException | None = None):
        self._set_retry_later(bucket, delay, cause)
        Exception.__init__(
            self,
            f"rate_limit[{bucket}]: vendor asked to wait {delay:.0f}s "
            f"(> inline max) — retry later at {self.retry_at.isoformat()}",
        )

    def _set_retry_later(
        self, bucket: str, delay: float, cause: BaseException | None
    ) -> None:
        self.bucket = bucket
        self.delay = delay
        self.retry_at = _dt.datetime.now(_dt.timezone.utc) + _dt.timedelta(seconds=delay)
        self.__cause__ = cause


RetryLaterFactory = Callable[[BaseException, str, float], "RetryLater"]


def _choose_delay(
    attempt: int, cfg: BucketConfig, clk: Any, hinted: float | None,
    bucket: str, exc: BaseException,
    factory: "RetryLaterFactory | None" = None,
) -> float:
    """Vendor hint wins (RFC 9110); past ``cfg.max_retry_after`` it becomes
    ``RetryLater`` instead of a silent clamp. Computed backoff stays capped
    at ``cfg.max_backoff``."""
    if hinted is not None and hinted >= 0:
        if hinted > cfg.max_retry_after:
            later = factory(exc, bucket, hinted) if factory else RetryLater(bucket, hinted, exc)
            raise later from exc
        return hinted
    return min(_backoff_delay(attempt, cfg, clk), cfg.max_backoff)


def retry_with_backoff(
    fn: Callable[[], T],
    *,
    bucket: str = "default",
    is_retryable: Callable[[BaseException], bool],
    retry_after: Callable[[BaseException], float | None] | None = None,
    clock: Clock | None = None,
    retry_later_factory: "RetryLaterFactory | None" = None,
    on_retry: Callable[[int, float, BaseException], None] | None = None,
) -> T:
    """Call ``fn``; on a *retryable* exception (per ``is_retryable`` —
    typically "is this a rate-limit / 429?"), wait and retry, up to the
    bucket's ``max_retries``.

    Wait time = the provider's ``Retry-After`` (via ``retry_after`` if it
    can extract one) when present, else exponential backoff with jitter.
    A non-retryable exception propagates immediately (no swallowing — the
    no-silent-errors contract). After the last attempt the final
    retryable exception is re-raised, never hidden."""
    cfg = _config_for(bucket)
    clk = _resolve_clock(clock)
    attempt = 0
    # poll-budget: sync retry loop around the caller's provider call, bounded by max_retries (5-6) with backoff + Retry-After; 1 calls/tick (the retried call); worst 0/day extra calls when nothing fails, max_retries extra per failing call; idle=backoff
    while True:
        try:
            return fn()
        except BaseException as exc:  # noqa: BLE001 — re-raised below if not retryable
            if not is_retryable(exc):
                raise
            attempt += 1
            if attempt > cfg.max_retries:
                logger.warning(
                    "rate_limit[%s]: retryable error persisted after %d retries — giving up: %s",
                    bucket, cfg.max_retries, exc,
                )
                raise
            hinted = retry_after(exc) if retry_after else None
            delay = _choose_delay(attempt, cfg, clk, hinted, bucket, exc, retry_later_factory)
            logger.info(
                "rate_limit[%s]: retryable error (attempt %d/%d) — backing off %.1fs: %s",
                bucket, attempt, cfg.max_retries, delay, exc,
            )
            if on_retry:
                on_retry(attempt, delay, exc)
            clk.sleep(delay)


# ─── Convenience: paced + retried in one call ───────────────────────────────


def paced_call(
    fn: Callable[[], T],
    *,
    bucket: str,
    is_retryable: Callable[[BaseException], bool],
    retry_after: Callable[[BaseException], float | None] | None = None,
    clock: Clock | None = None,
    retry_later_factory: "RetryLaterFactory | None" = None,
) -> T:
    """The full protection for one logical operation: acquire a pacing
    token before EACH attempt (so a retry is itself paced), and back off
    on a rate-limit signal. This is the one-liner most integrations want
    around their request helper."""

    def _attempt() -> T:
        acquire(bucket)
        return fn()

    return retry_with_backoff(
        _attempt,
        bucket=bucket,
        is_retryable=is_retryable,
        retry_after=retry_after,
        clock=clock,
        retry_later_factory=retry_later_factory,
    )


# ─── httpx Retry-After parsing helper ───────────────────────────────────────


def parse_retry_after(value: Any, *, now: _dt.datetime | None = None) -> float | None:
    """Parse an HTTP ``Retry-After`` value → seconds to wait (RFC 9110
    §10.2.3: ``delay-seconds`` or ``HTTP-date``).

    - ``"120"`` → ``120.0``; negative / non-finite → ``None``.
    - ``"Wed, 21 Oct 2026 07:28:00 GMT"`` → seconds until then; a date already
      in the past → ``0.0`` (the vendor says retry now).
    - garbage / ``None`` → ``None`` (caller falls back to jittered backoff).

    ``now`` is injectable (aware datetime) for deterministic tests."""
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        secs = float(text)
    except ValueError:
        secs = None
    if secs is not None:
        return secs if (secs >= 0 and math.isfinite(secs)) else None
    try:
        when = email.utils.parsedate_to_datetime(text)
    except (TypeError, ValueError, IndexError):
        return None
    if when is None:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=_dt.timezone.utc)
    ref = now or _dt.datetime.now(_dt.timezone.utc)
    return max(0.0, (when - ref).total_seconds())


def _reset_all_buckets() -> None:
    """Test seam — clear both sync + async bucket registries so they
    rebuild on a freshly-set default clock."""
    limiter._reset()
    _async_registry._reset()
    _overrides.clear()


__all__ = [
    "BucketConfig",
    "RateLimiter",
    "RetryLater",
    "RetryLaterFactory",
    "TokenBucket",
    "VirtualClock",
    "acquire",
    "acquire_async",
    "configure_bucket",
    "limiter",
    "paced_call",
    "parse_retry_after",
    "reset_default_clock",
    "retry_with_backoff",
    "retry_with_backoff_async",
    "set_default_clock",
]
