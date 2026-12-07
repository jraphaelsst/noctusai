"""Webhook dedup — SETNX pre-filter (Fake + Real) + factory.

Validates the reconcile of the WAHA duplicate-event race
(SESSION-NOTES §4.1): WAHA delivers the same provider_message_id twice
(``message`` + ``message.any``); the first ``claim`` wins, the second
is a duplicate.
"""

from noctusai_lib.integrations.redis import make_fake_redis_client
from noctusai_lib.integrations.whatsapp import (
    InMemoryWebhookDedup,
    RedisWebhookDedup,
    WebhookDedup,
    get_webhook_dedup,
)


def test_in_memory_dedup_claims_first_then_rejects_duplicate() -> None:
    dedup = InMemoryWebhookDedup()

    assert dedup.claim("msg-1") is True
    assert dedup.claim("msg-1") is False
    assert dedup.claim("msg-2") is True


def test_in_memory_dedup_clear_resets() -> None:
    dedup = InMemoryWebhookDedup()
    dedup.claim("msg-1")

    dedup.clear()

    assert dedup.claim("msg-1") is True


def test_redis_dedup_setnx_first_wins_duplicate_rejected() -> None:
    redis = make_fake_redis_client()
    dedup = RedisWebhookDedup(redis)

    assert dedup.claim("3EB0DUP") is True
    assert dedup.claim("3EB0DUP") is False
    assert dedup.claim("3EB0OTHER") is True


def test_redis_dedup_writes_namespaced_key_with_ttl() -> None:
    redis = make_fake_redis_client()
    dedup = RedisWebhookDedup(redis, key_prefix="wa:dedup:", ttl_seconds=120)

    dedup.claim("mid")

    assert redis.get("wa:dedup:mid") == "1"
    ttl = redis.ttl("wa:dedup:mid")
    assert 0 < ttl <= 120


def test_factory_returns_fake_without_redis_real_with_redis() -> None:
    assert isinstance(get_webhook_dedup(), InMemoryWebhookDedup)
    assert isinstance(
        get_webhook_dedup(redis_client=make_fake_redis_client()),
        RedisWebhookDedup,
    )


def test_both_satisfy_webhook_dedup_protocol() -> None:
    assert isinstance(InMemoryWebhookDedup(), WebhookDedup)
    assert isinstance(
        RedisWebhookDedup(make_fake_redis_client()), WebhookDedup
    )


def test_release_makes_the_retry_claimable_again():
    mem = InMemoryWebhookDedup()
    assert mem.claim("m") is True
    mem.release("m")
    assert mem.claim("m") is True
    redis = RedisWebhookDedup(make_fake_redis_client())
    assert redis.claim("m") is True
    redis.release("m")
    assert redis.claim("m") is True
    redis.release("never-claimed")  # idempotent


# ── processing lease: a duplicate is dropped only once the first delivery FINISHED ──
import pytest

from noctusai_lib.integrations.whatsapp.dedup import (
    LEASE_ACQUIRED,
    LEASE_BUSY,
    LEASE_DONE,
    InMemoryWebhookLease,
    WebhookLease,
    get_webhook_lease,
)


@pytest.fixture(params=["redis", "memory"])
def new_lease(request):
    if request.param == "memory":
        store: dict[str, str] = {}
        return lambda: InMemoryWebhookLease(store, "m1")
    redis = make_fake_redis_client()
    return lambda: get_webhook_lease("m1", redis_client=redis)


def test_lease_second_delivery_is_busy_until_the_first_completes(new_lease) -> None:
    first, second = new_lease(), new_lease()
    assert isinstance(first, WebhookLease)
    assert first.acquire() == LEASE_ACQUIRED
    assert second.acquire() == LEASE_BUSY
    assert first.renew() is True
    first.complete()
    assert second.acquire() == LEASE_DONE


def test_lease_released_after_a_failure_lets_the_retry_process(new_lease) -> None:
    first, retry = new_lease(), new_lease()
    first.acquire()
    assert first.release() is True
    assert retry.acquire() == LEASE_ACQUIRED


def test_lease_never_releases_or_renews_one_it_does_not_own(new_lease) -> None:
    first, second = new_lease(), new_lease()
    first.acquire()
    assert second.release() is False and second.renew() is False
    assert second.acquire() == LEASE_BUSY


def test_redis_lease_of_a_dead_process_expires_and_is_taken_over() -> None:
    redis = make_fake_redis_client()
    dead = get_webhook_lease("m1", redis_client=redis, key_prefix="p:", lease_seconds=15)
    dead.acquire()
    assert 0 < redis.ttl("p:m1") <= 15
    redis.delete("p:m1")  # what the expiry does
    heir = get_webhook_lease("m1", redis_client=redis, key_prefix="p:")
    assert heir.acquire() == LEASE_ACQUIRED
    assert dead.release() is False


def test_redis_lease_reads_a_plain_claim_key_as_done() -> None:
    redis = make_fake_redis_client()
    RedisWebhookDedup(redis, key_prefix="p:").claim("m1")
    assert get_webhook_lease("m1", redis_client=redis, key_prefix="p:").acquire() == LEASE_DONE
