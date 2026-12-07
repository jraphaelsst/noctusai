"""Persistent webhook deduplication — Redis SETNX pre-filter.

Reconciled to the live-validated `noctusai-youtube-crawler` workspace
(workspace commits `f9839d4` "real multimodal bot" + `fedd4cf` "WAHA
media URL rewrite + early dedup"). See the in-home handoff note
`SESSION-NOTES_chatbot-multichannel-2026-05-12.md` §4.1 for the
production race this closes.

The race (production-observed, durable)
---------------------------------------
WAHA subscribes the webhook URL to BOTH ``message`` AND ``message.any``
for every inbound. The platform receives the *same* ``provider_message_id``
twice, in two HTTP calls arriving within milliseconds. Without dedup
EVERY chatbot invocation runs twice — once per event — and OpenAI cost
+ latency double silently (~$0.001 + 1-2s each).

Two-layer dedup (validated in production)
-----------------------------------------
1. **Redis SETNX pre-filter** (THIS module) — at the TOP of the webhook
   handler, before parsing / media download / OpenAI. ``SET <key>
   <ts> NX EX <ttl>`` returns truthy only for the FIRST event with a
   given ``provider_message_id``; the duplicate gets a falsy result and
   the handler returns 200 in ~25ms without touching OpenAI. Fast,
   cheap, covers the millisecond-apart race.
2. **DB ``UNIQUE(provider_message_id)`` backstop** — owned by the
   chatbot ``message_store`` seam (Engineer CHATBOT, `noctusai_lib.
   domain.chatbot`). Survives process/Redis restart: the second INSERT
   trips an ``IntegrityError`` the consumer catches. THIS module does
   NOT own the DB side — it exposes the SETNX seam and a ``WebhookDedup``
   Protocol; the consumer composes the SETNX pre-filter with the
   message-store's persistence-on-IntegrityError backstop.

The SETNX TTL is intentionally short (default 1h): it only needs to
outlive WAHA's duplicate-delivery window (milliseconds) plus a generous
margin for retries. Restart-survival is the DB backstop's job, not the
pre-filter's. A SETNX miss after Redis eviction simply falls through to
the DB UNIQUE constraint — fail-safe, never fail-open.

Mirrors `KB § PATTERNS/seed-fake-real-adapter.md`: Protocol + Fake +
Real + factory. The Fake is an in-process dict (deterministic, no
network); the Real is Redis SETNX. `redis.Redis` and the in-memory
`fakeredis.FakeStrictRedis` (via
`noctusai_lib.integrations.redis.make_fake_redis_client`) both satisfy
the `SetnxRedis` Protocol naturally.
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable
from uuid import uuid4

_DEFAULT_KEY_PREFIX = "wa:dedup:"
_DEFAULT_TTL_SECONDS = 3600  # 1h — outlives WAHA dup-delivery + retries.


@runtime_checkable
class SetnxRedis(Protocol):
    """The minimal Redis surface the SETNX pre-filter needs.

    `redis.Redis` from `redis-py` satisfies this naturally; tests use
    `fakeredis.FakeStrictRedis` via
    `noctusai_lib.integrations.redis.make_fake_redis_client()`.

    `@runtime_checkable` so consumers can `isinstance(client, SetnxRedis)`
    — matches the `RedisBufferClient` / `WhatsAppClient` convention per
    `KB § PATTERNS/seed-fake-real-adapter.md`.
    """

    def set(  # noqa: A003 - mirrors redis-py's method name
        self,
        name: str,
        value: str,
        *,
        nx: bool = False,
        ex: int | None = None,
    ) -> bool | None: ...

    def delete(self, *names: str) -> int: ...


@runtime_checkable
class WebhookDedup(Protocol):
    """First-seen check for a webhook ``provider_message_id``.

    ``claim(message_id)`` returns ``True`` the FIRST time a given id is
    seen and ``False`` for every subsequent call within the TTL window.
    Both `RedisWebhookDedup` (real) and `InMemoryWebhookDedup` (fake)
    satisfy this Protocol. The consumer composes this fast pre-filter
    with the chatbot ``message_store`` DB ``UNIQUE`` backstop for
    restart-survival.
    """

    def claim(self, message_id: str) -> bool: ...

    def release(self, message_id: str) -> None:
        """Forget a claim so the vendor's retry of `message_id` is processed
        (call when the handler failed AFTER a successful `claim`)."""
        ...


class InMemoryWebhookDedup:
    """Deterministic in-process dedup (no network).

    The Fake half of the Fake+Real pair. Used in tests and as the
    dev/local fallback when no Redis client is configured. NOT
    restart-safe and NOT shared across processes — that is the DB
    UNIQUE backstop's job, exactly as in production (the SETNX
    pre-filter is also process-bounded across Redis eviction).
    """

    def __init__(self) -> None:
        self._seen: set[str] = set()

    def claim(self, message_id: str) -> bool:
        if message_id in self._seen:
            return False
        self._seen.add(message_id)
        return True

    def release(self, message_id: str) -> None:
        self._seen.discard(message_id)

    def clear(self) -> None:
        """Reset between test cases."""
        self._seen.clear()


class RedisWebhookDedup:
    """Redis SETNX-backed first-seen check.

    The Real half of the Fake+Real pair. ``SET <prefix><id> 1 NX EX
    <ttl>`` is atomic: only the first caller for a given id gets a
    truthy reply. A falsy reply (key already existed) ⇒ duplicate.
    Redis returning ``None`` for an NX collision is normalized to
    ``False``.
    """

    def __init__(
        self,
        redis_client: SetnxRedis,
        *,
        key_prefix: str = _DEFAULT_KEY_PREFIX,
        ttl_seconds: int = _DEFAULT_TTL_SECONDS,
    ) -> None:
        self._redis = redis_client
        self._prefix = key_prefix
        self._ttl = ttl_seconds

    def _key(self, message_id: str) -> str:
        return f"{self._prefix}{message_id}"

    def claim(self, message_id: str) -> bool:
        # redis-py SET ... NX returns True on set, None on NX-collision.
        result = self._redis.set(
            self._key(message_id), "1", nx=True, ex=self._ttl
        )
        return bool(result)

    def release(self, message_id: str) -> None:
        self._redis.delete(self._key(message_id))


def get_webhook_dedup(
    *,
    redis_client: SetnxRedis | None = None,
    key_prefix: str = _DEFAULT_KEY_PREFIX,
    ttl_seconds: int = _DEFAULT_TTL_SECONDS,
) -> WebhookDedup:
    """Return `RedisWebhookDedup` when a Redis client is supplied;
    `InMemoryWebhookDedup` otherwise.

    Mirrors `get_whatsapp_client()` / `get_lid_phone_cache()` factory
    shape per `KB § PATTERNS/seed-fake-real-adapter.md`. The presence
    of a Redis client is the configured-vs-not signal.
    """
    if redis_client is None:
        return InMemoryWebhookDedup()
    return RedisWebhookDedup(
        redis_client, key_prefix=key_prefix, ttl_seconds=ttl_seconds
    )


# ── Processing lease: drop a duplicate only once the first delivery FINISHED ──
#
# ``claim`` above answers "was this id seen?", so a handler that dies between the claim and its durable write turns the
# vendor's own retry into a "duplicate" and the message is gone. The lease answers the question that matters instead:
# was it FINISHED? An unfinished one is either still running (ask the vendor to come back) or abandoned (take it over).

LEASE_ACQUIRED = "acquired"  #: the caller owns the message: process it, then `complete` (or `release` on failure)
LEASE_BUSY = "busy"  #: another delivery is processing it now: answer 5xx so the vendor retries
LEASE_DONE = "done"  #: already fully processed: acknowledge and drop

_DONE = "done"
_DEFAULT_LEASE_SECONDS = 15


@runtime_checkable
class WebhookLease(Protocol):
    """One delivery's right to process one webhook message. Build one per delivery (it holds the owner token).

    ``acquire`` returns :data:`LEASE_ACQUIRED`, :data:`LEASE_BUSY` or :data:`LEASE_DONE`. While working, call ``renew``
    well inside ``lease_seconds``: a process that dies stops renewing, so the next retry gets the message."""

    lease_seconds: int

    def acquire(self) -> str: ...

    def renew(self) -> bool: ...

    def complete(self) -> bool: ...

    def release(self) -> bool: ...


class InMemoryWebhookLease:
    """The Fake: same states over a shared dict, no expiry (delete the key to simulate one)."""

    def __init__(self, store: dict[str, str], message_id: str, *, lease_seconds: int = _DEFAULT_LEASE_SECONDS) -> None:
        self._store, self._id, self._token = store, message_id, uuid4().hex
        self.lease_seconds = lease_seconds

    def acquire(self) -> str:
        current = self._store.setdefault(self._id, self._token)
        if current == self._token:
            return LEASE_ACQUIRED
        return LEASE_DONE if current == _DONE else LEASE_BUSY

    def _owned(self) -> bool:
        return self._store.get(self._id) == self._token

    def renew(self) -> bool:
        return self._owned()

    def complete(self) -> bool:
        self._store[self._id] = _DONE
        return True

    def release(self) -> bool:
        if not self._owned():
            return False
        del self._store[self._id]
        return True


class RedisWebhookLease:
    """The Real: ``SET key <token> NX EX <lease>``, then token-checked renew / release."""

    def __init__(
        self, redis_client: Any, message_id: str, *, key_prefix: str = _DEFAULT_KEY_PREFIX,
        lease_seconds: int = _DEFAULT_LEASE_SECONDS, done_ttl_seconds: int = _DEFAULT_TTL_SECONDS,
    ) -> None:
        self._redis, self._key, self._token = redis_client, f"{key_prefix}{message_id}", uuid4().hex
        self.lease_seconds, self._done_ttl = lease_seconds, done_ttl_seconds

    def acquire(self) -> str:
        if self._redis.set(self._key, self._token, nx=True, ex=self.lease_seconds):
            return LEASE_ACQUIRED
        current = self._redis.get(self._key)
        if isinstance(current, bytes):
            current = current.decode()
        # "1" is what the plain `claim` wrote: a key left by the previous release means "seen", as it did then.
        return LEASE_DONE if current in (_DONE, "1") else LEASE_BUSY

    def _owned(self) -> bool:
        current = self._redis.get(self._key)
        return (current.decode() if isinstance(current, bytes) else current) == self._token

    # Read-then-act, not atomic, on purpose: the worst case of the race (our lease expired in between) is one extra
    # processing of the same id, which the consumer's UNIQUE / processed markers already absorb. Never a lost message.
    def renew(self) -> bool:
        return self._owned() and bool(self._redis.expire(self._key, self.lease_seconds))

    def complete(self) -> bool:
        # Unconditional: the work IS done, whoever holds the lease by now.
        return bool(self._redis.set(self._key, _DONE, ex=self._done_ttl))

    def release(self) -> bool:
        return self._owned() and bool(self._redis.delete(self._key))


_memory_leases: dict[str, str] = {}


def get_webhook_lease(
    message_id: str, *, redis_client: Any = None, key_prefix: str = _DEFAULT_KEY_PREFIX,
    lease_seconds: int = _DEFAULT_LEASE_SECONDS, done_ttl_seconds: int = _DEFAULT_TTL_SECONDS,
) -> WebhookLease:
    """`RedisWebhookLease` when a Redis client is supplied, the process-local Fake otherwise (dev / tests)."""
    if redis_client is None:
        return InMemoryWebhookLease(_memory_leases, f"{key_prefix}{message_id}", lease_seconds=lease_seconds)
    return RedisWebhookLease(
        redis_client, message_id, key_prefix=key_prefix, lease_seconds=lease_seconds, done_ttl_seconds=done_ttl_seconds,
    )
