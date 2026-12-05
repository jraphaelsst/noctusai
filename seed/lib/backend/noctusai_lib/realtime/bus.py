"""Provider-neutral realtime event bus — the platform's first realtime
transport (`KB § PATTERNS/common/realtime-sse-bus.md`).

Any live surface (WhatsApp/Instagram DM inbox, in-app chat, presence,
notifications) publishes onto a `scope` string (an opaque per-consumer
channel key, e.g. `"wa:conn:{id}"`) and every subscriber for that scope
receives every event in order — including ones published while it was
disconnected, via `last_event_id` resume.

**Redis Streams, not bare pub/sub.** `RedisRealtimeBus` uses `XADD` /
`XREAD` against the SAME Redis the fleet already runs (chatbot buffer +
webhook dedup + rate limiter — see `noctusai_lib.domain.chatbot.buffer`
and `noctusai_lib.integrations.whatsapp.dedup`), not a second client
path. Bare Redis pub/sub drops every message published while a
subscriber is disconnected — that defeats the whole reconnect/resume
story an SSE inbox needs. A Stream is an append-only, ID-addressable log
`XREAD <id>` can resume from; `XADD ... MAXLEN ~ N` caps growth so a
scope with a permanently-absent subscriber can't grow it unbounded.

Mirrors `KB § PATTERNS/backend/seed-fake-real-adapter.md`: Protocol +
Fake + Real + factory, the same shape as `dedup.WebhookDedup` /
`buffer.RedisBufferClient`. `FakeRealtimeBus` is full-parity in-memory
(no network) — usable in tests without Redis, and exercised by the same
conformance suite as the Real bus (see `tests/realtime/test_bus.py`).
"""

from __future__ import annotations

import asyncio
import json
import time
from dataclasses import dataclass
import logging
from typing import Any, AsyncIterator, Callable, Iterable, Protocol, runtime_checkable

logger = logging.getLogger(__name__)

_DEFAULT_KEY_PREFIX = "rt:"
_DEFAULT_STREAM_MAXLEN = 1000
#: A retained event carries message text, so the window is also bounded in TIME when a consumer asks (`ttl_seconds`).
#: The stream only exists so a browser can resume after a reconnect: a day is generous for that and is the retention the
#: LGPD inventory states for the inbox stream (data-retention gap L4).
DEFAULT_INBOX_TTL_SECONDS = 24 * 60 * 60
_REDACT_SLACK = 200  # Redis approximate-MAXLEN overshoot allowance for `redact`
_DEFAULT_POLL_BLOCK_MS = 20_000  # XREAD BLOCK per poll — bounds the leaked
# background thread on disconnect (see RedisRealtimeBus docstring) while
# staying well under typical proxy/LB idle timeouts.


@dataclass(frozen=True)
class RealtimeEvent:
    """One event on the bus. `id` is monotonic + sortable within a scope,
    shaped `f"{unix_ms}-{seq}"` — identical in shape to a Redis Stream ID
    (Redis generates it natively via `XADD ... id="*"`; `FakeRealtimeBus`
    replicates the same `<ms>-<seq>` algorithm via `_MonotonicIdGenerator`
    so Fake and Real ids are indistinguishable in shape)."""

    id: str
    event: str
    payload: dict[str, Any]


@runtime_checkable
class RealtimeBus(Protocol):
    """The provider-neutral realtime transport seam. Every live surface —
    WhatsApp DMs, Instagram DMs, in-app chat, presence — publishes onto a
    `scope` and every subscriber to that `scope` sees every event, in
    order, including a `subscribe(..., last_event_id=...)` resume across
    a disconnect. The seed does NOT know what a `scope` means (a WAHA
    connection id, a conversation id, a user id) — that's the consumer's
    concern; the bus only orders + delivers.
    """

    async def publish(self, scope: str, event: str, payload: dict[str, Any]) -> str:
        """Append an event to `scope`. Returns the assigned event id."""
        ...

    def subscribe(
        self, scope: str, *, last_event_id: str | None = None
    ) -> AsyncIterator[RealtimeEvent]:
        """Yield every event for `scope`, in order, forever (until the
        caller stops iterating / closes the generator).

        `last_event_id=None` → live-tail only: catch every event
        published *after* the subscribe call, nothing buffered before it
        (the "$": Redis's own "only new" cursor).

        `last_event_id=<id>` → resume: first replays every buffered event
        with `id > last_event_id` (the reconnect gap), then continues
        live. No duplicates, no loss, as long as the gap is still inside
        the stream's `maxlen` window.
        """
        ...

    async def redact(
        self, scope: str, predicate: Callable[["RealtimeEvent"], bool]
    ) -> int:
        """Remove from `scope`'s RETAINED window every event for which
        `predicate(event)` is true; returns how many were removed.

        Purpose: data minimisation after the fact (a value that must not
        stay replayable, e.g. an identity number the lead typed before it
        was registered). Semantics, identical in Fake and Real:

        - **Delete, not rewrite.** A stream cannot edit an entry in place,
          and re-appending a masked copy would give it a NEW id: a client
          that already holds the original would see a duplicate, and a
          resuming client would see it out of order. A resuming subscriber
          therefore simply never receives a removed event (the cursor is an
          id; `id > cursor` stays correct, no gap in ordering of the rest).
          Callers must treat the bus as supplementary: the persisted row is
          the source of truth and is re-fetched on reconnect.
        - **Bounded.** Only the retained window (at most `maxlen` plus
          Redis's approximate-trim slack) is inspected. Never an unbounded scan.
        - **Idempotent.** A second call with the same predicate removes 0.
        - Events a live subscriber already received are not recalled.
        """
        ...


def _parse_event_id(event_id: str) -> tuple[int, int]:
    ms_str, _, seq_str = event_id.partition("-")
    return int(ms_str), int(seq_str or "0")


def _event_id_gt(candidate: str, cursor: str | None) -> bool:
    """True when `candidate` is strictly newer than `cursor`. `cursor is
    None` means "everything is newer" (used for the live-tail-from-start
    case where no cursor has been established yet)."""
    if cursor is None:
        return True
    return _parse_event_id(candidate) > _parse_event_id(cursor)


class _MonotonicIdGenerator:
    """Redis-Stream-style `<ms>-<seq>` id generator: monotonic within one
    generator instance, sequence resets when the millisecond advances,
    increments when two ids would otherwise collide within the same
    millisecond. Mirrors Redis's own `XADD ... id="*"` algorithm so
    `FakeRealtimeBus` ids are shape-identical to `RedisRealtimeBus` ids —
    required for Fake/Real parity tests to assert on id ORDERING, not
    just id presence."""

    def __init__(self, clock: Callable[[], float] = time.time) -> None:
        self._last_ms = 0
        self._last_seq = -1
        self._clock = clock

    def next_id(self) -> str:
        ms = int(self._clock() * 1000)
        if ms > self._last_ms:
            self._last_ms = ms
            self._last_seq = 0
        else:
            self._last_seq += 1
        return f"{self._last_ms}-{self._last_seq}"


class FakeRealtimeBus:
    """In-memory `RealtimeBus` — the Fake half. Deterministic, no
    network, full parity with `RedisRealtimeBus` (same id shape, same
    resume semantics, same `maxlen` cap). Used in tests and as the
    dev/local fallback when no Redis client is configured.

    One `asyncio.Condition` per scope: `publish` appends under the lock
    and `notify_all`s; `subscribe` waits on it when there's nothing new
    yet — no busy-polling, matching `RedisRealtimeBus`'s `XREAD BLOCK`
    behavior (which sleeps inside Redis rather than spinning)."""

    def __init__(
        self,
        *,
        maxlen: int = _DEFAULT_STREAM_MAXLEN,
        ttl_seconds: int | None = None,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._maxlen = maxlen
        self._ttl_seconds = ttl_seconds
        self._clock = clock
        self._streams: dict[str, list[RealtimeEvent]] = {}
        self._conditions: dict[str, asyncio.Condition] = {}
        self._id_generators: dict[str, _MonotonicIdGenerator] = {}

    @property
    def ttl_seconds(self) -> int | None:
        return self._ttl_seconds

    def _condition_for(self, scope: str) -> asyncio.Condition:
        cond = self._conditions.get(scope)
        if cond is None:
            cond = asyncio.Condition()
            self._conditions[scope] = cond
        return cond

    def _id_generator_for(self, scope: str) -> _MonotonicIdGenerator:
        gen = self._id_generators.get(scope)
        if gen is None:
            gen = _MonotonicIdGenerator(self._clock)
            self._id_generators[scope] = gen
        return gen

    async def publish(self, scope: str, event: str, payload: dict[str, Any]) -> str:
        cond = self._condition_for(scope)
        async with cond:
            event_id = self._id_generator_for(scope).next_id()
            record = RealtimeEvent(id=event_id, event=event, payload=payload)
            buf = self._streams.setdefault(scope, [])
            buf.append(record)
            if len(buf) > self._maxlen:
                del buf[: len(buf) - self._maxlen]
            if self._ttl_seconds is not None:
                horizon = int(self._clock() * 1000) - self._ttl_seconds * 1000
                buf[:] = [e for e in buf if _parse_event_id(e.id)[0] >= horizon]
            cond.notify_all()
        return event_id

    async def redact(
        self, scope: str, predicate: Callable[[RealtimeEvent], bool]
    ) -> int:
        cond = self._condition_for(scope)
        async with cond:
            buf = self._streams.get(scope)
            if not buf:
                return 0
            keep = [e for e in buf if not predicate(e)]
            removed = len(buf) - len(keep)
            if removed:
                self._streams[scope] = keep
            return removed

    async def subscribe(
        self, scope: str, *, last_event_id: str | None = None
    ) -> AsyncIterator[RealtimeEvent]:
        cond = self._condition_for(scope)
        async with cond:
            if last_event_id is not None:
                cursor: str | None = last_event_id
            else:
                buf = self._streams.get(scope, [])
                cursor = buf[-1].id if buf else None
        while True:
            async with cond:
                buf = self._streams.get(scope, ())
                pending = [e for e in buf if _event_id_gt(e.id, cursor)]
                if not pending:
                    await cond.wait()
                    continue
            for record in pending:
                cursor = record.id
                yield record


@runtime_checkable
class StreamRedis(Protocol):
    """The minimal (sync) redis-py surface `RedisRealtimeBus` needs —
    `XADD` / `XREAD`. `redis.Redis` from `redis-py` satisfies this
    naturally; tests use `noctusai_lib.integrations.redis.make_fake_redis_client()`
    (fakeredis), matching the `SetnxRedis` / `RedisBufferClient`
    convention per `KB § PATTERNS/backend/seed-fake-real-adapter.md`."""

    def xadd(
        self,
        name: str,
        fields: dict[str, str],
        id: str = "*",
        maxlen: int | None = None,
        approximate: bool = True,
        minid: str | None = None,
    ) -> Any: ...

    def expire(self, name: str, time: int) -> Any: ...

    def xtrim(self, name: str, maxlen: int | None = None, approximate: bool = True) -> Any: ...

    def xread(
        self,
        streams: dict[str, str],
        count: int | None = None,
        block: int | None = None,
    ) -> Any: ...

    def xrange(
        self, name: str, min: str = "-", max: str = "+", count: int | None = None
    ) -> Any: ...

    def xdel(self, name: str, *ids: str) -> Any: ...


def _decode(value: Any) -> str:
    """redis-py returns `str` when `decode_responses=True` (the seed's
    `make_redis_client` default) and `bytes` otherwise — normalize."""
    return value.decode() if isinstance(value, bytes) else value


class RedisRealtimeBus:
    """Redis-Streams-backed `RealtimeBus` — the Real half.

    Uses `XADD`/`XREAD` (never bare pub/sub — see module docstring) so
    `last_event_id` resume actually replays the reconnect gap.
    `XADD ... maxlen=N approximate=True` caps stream length so a scope
    with no active subscriber can't grow it unbounded.

    The underlying redis client is SYNC (`redis-py`'s default — the same
    client shape `dedup.RedisWebhookDedup` / `buffer.ConversationBufferService`
    already use against the ONE fleet Redis URL; this bus does not open a
    second client path). Every blocking call is dispatched via
    `asyncio.to_thread` so it never stalls the event loop; `XREAD
    BLOCK=<poll_block_ms>` itself sleeps efficiently inside Redis rather
    than busy-polling from our side.

    Trade-off, documented (not a silent gap): `asyncio.to_thread`
    schedules the blocking `XREAD` on a worker thread. If the awaiting
    task is cancelled (client disconnect) while that thread is mid-block,
    the OS thread cannot be preempted — it keeps blocking until Redis
    returns (bounded by `poll_block_ms`, default 20s) and its result is
    then simply discarded. No Redis-side subscription state is held
    (XREAD is a stateless poll, not a subscription) so nothing leaks past
    that bound.
    """

    def __init__(
        self,
        redis_client: StreamRedis,
        *,
        key_prefix: str = _DEFAULT_KEY_PREFIX,
        maxlen: int = _DEFAULT_STREAM_MAXLEN,
        poll_block_ms: int = _DEFAULT_POLL_BLOCK_MS,
        ttl_seconds: int | None = None,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._redis = redis_client
        self._prefix = key_prefix
        self._maxlen = maxlen
        self._poll_block_ms = poll_block_ms
        self._ttl_seconds = ttl_seconds
        self._clock = clock

    @property
    def ttl_seconds(self) -> int | None:
        """Retention of an event, in seconds; `None` = bounded by `maxlen` only."""
        return self._ttl_seconds

    def _key(self, scope: str) -> str:
        return f"{self._prefix}{scope}"

    async def publish(self, scope: str, event: str, payload: dict[str, Any]) -> str:
        fields = {
            "event": event,
            "payload": json.dumps(payload, separators=(",", ":"), default=str),
        }
        key = self._key(scope)
        extra: dict[str, Any] = {"maxlen": self._maxlen}
        if self._ttl_seconds is not None:
            # Time bound, two layers: every publish trims what is older than the ttl (MINID), and the key itself
            # expires `ttl` after its last event so an idle scope leaves nothing behind.
            # Redis refuses MAXLEN and MINID on one XADD, so the length cap moves to a follow-up XTRIM.
            extra.pop("maxlen")
            extra["minid"] = f"{int(self._clock() * 1000) - self._ttl_seconds * 1000}-0"
        raw_id = await asyncio.to_thread(
            self._redis.xadd,
            key,
            fields,
            id="*",
            approximate=True,
            **extra,
        )
        if self._ttl_seconds is not None:
            await asyncio.to_thread(self._redis.xtrim, key, maxlen=self._maxlen, approximate=True)
            await asyncio.to_thread(self._redis.expire, key, self._ttl_seconds)
        return _decode(raw_id)

    async def redact(
        self, scope: str, predicate: Callable[[RealtimeEvent], bool]
    ) -> int:
        key = self._key(scope)
        # Bounded: XADD MAXLEN ~ is approximate (trims by whole macro-nodes,
        # so the stream may overshoot `maxlen` slightly); read at most that
        # window plus slack, never the whole keyspace.
        entries = await asyncio.to_thread(
            self._redis.xrange, key, "-", "+", count=self._maxlen + _REDACT_SLACK
        )
        doomed: list[str] = []
        for raw_id, raw_fields in entries or []:
            fields = {_decode(k): _decode(v) for k, v in dict(raw_fields).items()}
            event = RealtimeEvent(
                id=_decode(raw_id),
                event=fields["event"],
                payload=json.loads(fields["payload"]),
            )
            if predicate(event):
                doomed.append(event.id)
        if not doomed:
            return 0
        removed = await asyncio.to_thread(self._redis.xdel, key, *doomed)
        return int(removed)

    async def subscribe(
        self, scope: str, *, last_event_id: str | None = None
    ) -> AsyncIterator[RealtimeEvent]:
        key = self._key(scope)
        cursor = last_event_id if last_event_id is not None else "$"
        while True:
            result = await asyncio.to_thread(
                self._redis.xread,
                {key: cursor},
                count=None,
                block=self._poll_block_ms,
            )
            if not result:
                # XREAD BLOCK timed out with nothing new — poll again.
                # "$" is safe to re-issue: it re-resolves to "current
                # stream tail" each call, so re-using it across empty
                # polls cannot skip anything that hasn't been consumed.
                continue
            for _stream_key, entries in result:
                for raw_id, raw_fields in entries:
                    event_id = _decode(raw_id)
                    fields = {_decode(k): _decode(v) for k, v in dict(raw_fields).items()}
                    cursor = event_id
                    yield RealtimeEvent(
                        id=event_id,
                        event=fields["event"],
                        payload=json.loads(fields["payload"]),
                    )


async def redact_values(
    bus: RealtimeBus,
    scope: str,
    valores: Iterable[str],
    *,
    where: Callable[[RealtimeEvent], bool] | None = None,
) -> int:
    """Remove from `scope`'s retained window every event whose payload
    carries any of the identity `valores` (see
    `noctusai_lib.primitives.identificador_redacao`), optionally limited
    to events passing `where`. Never raises: a failure is logged (type
    only, never payload text) and returns 0, so a redaction problem can
    never block a reply."""
    from noctusai_lib.primitives.identificador_redacao import contem_valores

    alvo = [v for v in valores if v]
    if not alvo:
        return 0

    def _predicate(event: RealtimeEvent) -> bool:
        if where is not None and not where(event):
            return False
        return contem_valores(event.payload, alvo)

    try:
        return await bus.redact(scope, _predicate)
    except Exception as exc:  # noqa: BLE001 -- best-effort by contract: seen (type only), never raised
        logger.error("realtime.redact_failed scope=%s erro=%s", scope, type(exc).__name__)
        return 0


def get_realtime_bus(
    redis_url: str | None = None,
    *,
    redis_client: StreamRedis | None = None,
    key_prefix: str = _DEFAULT_KEY_PREFIX,
    maxlen: int = _DEFAULT_STREAM_MAXLEN,
    poll_block_ms: int = _DEFAULT_POLL_BLOCK_MS,
    ttl_seconds: int | None = None,
) -> RealtimeBus:
    """Return `RedisRealtimeBus` when a Redis client/url is supplied;
    `FakeRealtimeBus` otherwise. Mirrors `get_webhook_dedup()`'s
    configured-vs-not factory shape per
    `KB § PATTERNS/backend/seed-fake-real-adapter.md`.

    Pass `redis_client` to reuse an already-constructed client — the
    fleet convention is ONE `redis.Redis` per process, shared across
    dedup / buffer / bus, built once via `make_redis_client(settings.redis_url)`
    in the product's `configure_*_module`. `redis_url` is a convenience
    for callers that don't already hold a client (constructs one lazily
    via the seed's own `noctusai_lib.integrations.redis.make_redis_client`
    — never a bespoke client path)."""
    client = redis_client
    if client is None and redis_url:
        from noctusai_lib.integrations.redis import make_redis_client

        client = make_redis_client(redis_url)
    if client is None:
        return FakeRealtimeBus(maxlen=maxlen, ttl_seconds=ttl_seconds)
    return RedisRealtimeBus(
        client, key_prefix=key_prefix, maxlen=maxlen, poll_block_ms=poll_block_ms, ttl_seconds=ttl_seconds
    )


_shared_buses: dict[str, RealtimeBus] = {}


def get_shared_realtime_bus(redis_url: str | None, *, label: str) -> RealtimeBus:
    """ONE process-wide bus per Redis URL (the third product copy of this cache —
    whatsapp, meta leads, job progress — so it lives here now).

    Falls back to `FakeRealtimeBus` when `redis_url` is empty and says so LOUDLY once: the Fake is
    per-process, so with >1 worker a publish in worker A is invisible to a subscriber in worker B.
    `label` names the surface in that warning."""
    key = redis_url or ""
    cached = _shared_buses.get(key)
    if cached is not None:
        return cached
    bus = get_realtime_bus(redis_url or None)
    if not redis_url:
        logger.warning(
            "%s realtime bus running in FAKE (in-process) mode — no redis_url configured. Events do NOT cross "
            "process boundaries; with >1 worker, subscribers miss events published by another worker.",
            label,
        )
    _shared_buses[key] = bus
    return bus


def reset_shared_realtime_buses() -> None:
    """Test seam: forget every cached shared bus."""
    _shared_buses.clear()
