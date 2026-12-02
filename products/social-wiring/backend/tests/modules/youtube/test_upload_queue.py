"""Unit tests for the global upload queue (leases, prune, bounded waits).

In-memory fake Redis with an injectable clock -- the queue's contract without a real Redis. The 2026-12-01
incident (ONE11175 stuck ``queued`` forever behind a 2026-07-21 head entry) is reproduced by
``test_sync_wait_drops_a_dead_head_*`` and ``test_a_long_wait_is_not_judged_stale_*``.
"""
from __future__ import annotations

import json

import pytest

from app.modules.youtube.services.upload_queue import (
    LEASE_TTL_SECONDS,
    LeaseHeartbeat,
    QueueError,
    QueueWaitTimeout,
    UploadQueue,
    beat_instance,
    instance_alive,
    instance_id,
)


class Clock:
    def __init__(self, t: float = 1_000_000.0):
        self.t = t

    def __call__(self) -> float:
        return self.t

    def advance(self, s: float) -> None:
        self.t += s


class FakeRedis:
    """The redis-py subset the queue uses: lists + string keys with a TTL on the shared clock."""

    def __init__(self, clock: Clock):
        self._clock = clock
        self._lists: dict[str, list[str]] = {}
        self._keys: dict[str, float | None] = {}

    def rpush(self, name, *values):
        bucket = self._lists.setdefault(name, [])
        bucket.extend(values)
        return len(bucket)

    def lrange(self, name, start, end):
        bucket = self._lists.get(name, [])
        return list(bucket[start:]) if end == -1 else list(bucket[start:end + 1])

    def lrem(self, name, count, value):
        bucket = self._lists.get(name, [])
        try:
            bucket.remove(value)
            return 1
        except ValueError:
            return 0

    def set(self, name, value, ex=None):
        self._keys[name] = None if ex is None else self._clock() + ex
        return True

    def exists(self, *names):
        n = 0
        for name in names:
            exp = self._keys.get(name, -1)
            if exp == -1:
                continue
            if exp is not None and exp <= self._clock():
                del self._keys[name]
                continue
            n += 1
        return n

    def delete(self, *names):
        return sum(1 for name in names if self._keys.pop(name, -1) != -1)


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def redis(clock) -> FakeRedis:
    return FakeRedis(clock)


@pytest.fixture
def queue(redis, clock) -> UploadQueue:
    return UploadQueue(redis, clock=clock)


def _sleeper(clock: Clock):
    def sleep(s: float) -> None:
        clock.advance(s)
    return sleep


# ─── basics ────────────────────────────────────────────────────────────
def test_enqueue_returns_increasing_positions(queue):
    assert queue.enqueue("job-a") == 1
    assert queue.enqueue("job-b") == 2
    assert queue.enqueue("job-c") == 3


def test_enqueue_is_idempotent_and_takes_the_lease(queue):
    queue.enqueue("job-a")
    queue.enqueue("job-b")
    assert queue.enqueue("job-a") == 1
    assert [queue.position(j) for j in ("job-a", "job-b")] == [1, 2]
    assert queue.has_lease("job-a")


def test_release_drops_entry_and_lease(queue):
    queue.enqueue("job-a")
    queue.enqueue("job-b")
    queue.release("job-a")
    assert queue.position("job-a") == 0
    assert not queue.has_lease("job-a")
    assert queue.position("job-b") == 1


def test_release_is_safe_when_absent(queue):
    queue.release("nope")
    assert queue.job_ids() == []


# ─── leases (root causes 1 + 2) ────────────────────────────────────────
def test_entry_without_a_lease_is_dropped(redis, queue):
    """A pre-lease entry (the 2026-07-21 ONE8553 head) has no lease key: prune drops it."""
    redis.rpush("upload:queue", json.dumps({"job_id": "ghost", "enqueued_at": 1.0}))
    queue.enqueue("fresh")
    assert queue.prune() == ["ghost"]
    assert queue.position("fresh") == 1


def test_lease_expires_when_its_owner_stops_renewing(queue, clock):
    queue.enqueue("dead")
    queue.enqueue("alive")
    clock.advance(LEASE_TTL_SECONDS + 1)
    queue.renew("alive")
    assert queue.prune() == ["dead"]
    assert queue.position("alive") == 1


def test_corrupt_entry_is_dropped(redis, queue):
    redis.rpush("upload:queue", "this-is-not-json")
    queue.enqueue("good")
    queue.prune()
    assert queue.position("good") == 1


def test_sync_wait_drops_a_dead_head_and_runs(redis, queue, clock):
    """Root cause 1: the blocking wait (the one `run_upload_job` uses) must prune; it used to poll forever."""
    redis.rpush("upload:queue", json.dumps({"job_id": "ghost", "enqueued_at": 1.0}))
    queue.enqueue("mine")
    pos = queue.wait_for_turn_blocking("mine", max_concurrent=1, poll_seconds=3, sleep=_sleeper(clock))
    assert pos == 1
    assert queue.job_ids() == ["mine"]


def test_a_long_wait_is_not_judged_stale_when_it_reaches_the_head(queue, clock):
    """Root cause 2: a job that waited >30 min in line is alive (it renews); age in line is not death."""
    queue.enqueue("running")
    queue.enqueue("waiting")
    for _ in range(20):  # 20 x 3 min: both owners keep renewing
        clock.advance(180)
        queue.renew("running")
        queue.renew("waiting")
    queue.release("running")
    assert queue.wait_for_turn_blocking("waiting", sleep=_sleeper(clock)) == 1


def test_running_head_with_a_live_lease_is_never_dropped(queue, clock):
    queue.enqueue("running")
    queue.enqueue("waiting")
    for _ in range(5):
        clock.advance(60)
        queue.renew("running")
        queue.renew("waiting")
        assert queue.prune() == []
    assert queue.position("running") == 1


def test_ghost_whose_row_is_terminal_is_dropped_even_with_a_lease(queue, clock):
    queue.enqueue("published-ghost")
    queue.enqueue("mine")
    pos = queue.wait_for_turn_blocking(
        "mine", is_live_job=lambda ids: {i for i in ids if i != "published-ghost"}, sleep=_sleeper(clock),
    )
    assert pos == 1
    assert queue.position("published-ghost") == 0


def test_live_job_check_never_drops_the_caller(queue, clock):
    queue.enqueue("mine")
    assert queue.wait_for_turn_blocking("mine", is_live_job=lambda ids: set(), sleep=_sleeper(clock)) == 1


# ─── bounded waits ─────────────────────────────────────────────────────
def test_sync_wait_is_bounded(queue, clock):
    queue.enqueue("running")
    queue.enqueue("waiting")

    def sleep(s):
        clock.advance(s)
        queue.renew("running")  # the head stays alive the whole time

    with pytest.raises(QueueWaitTimeout) as exc:
        queue.wait_for_turn_blocking("waiting", max_wait_seconds=60, poll_seconds=3, sleep=sleep)
    assert exc.value.position == 2


def test_sync_wait_raises_when_entry_vanished(queue, clock):
    with pytest.raises(QueueError):
        queue.wait_for_turn_blocking("never-enqueued", sleep=_sleeper(clock))


def test_on_poll_reports_the_position(queue, clock):
    queue.enqueue("running")
    queue.enqueue("waiting")
    seen: list[int] = []

    def sleep(s):
        clock.advance(s)
        queue.renew("running")
        if len(seen) >= 2:
            queue.release("running")

    queue.wait_for_turn_blocking("waiting", on_poll=seen.append, sleep=sleep)
    assert seen[:2] == [2, 2] and seen[-1] == 1


@pytest.mark.asyncio
async def test_async_wait_returns_immediately_at_head(queue):
    queue.enqueue("job-a")
    fired = []

    async def cb(pos):  # pragma: no cover -- must not be called
        fired.append(pos)

    await queue.wait_for_turn("job-a", on_position_change=cb, poll_seconds=0.001)
    assert fired == []


@pytest.mark.asyncio
async def test_async_wait_drops_a_dead_head(redis, queue):
    redis.rpush("upload:queue", json.dumps({"job_id": "ghost", "enqueued_at": 1.0}))
    queue.enqueue("mine")
    await queue.wait_for_turn("mine", poll_seconds=0.001)
    assert queue.job_ids() == ["mine"]


@pytest.mark.asyncio
async def test_async_wait_honors_max_concurrent_band(queue):
    queue.enqueue("job-a")
    queue.enqueue("job-b")
    await queue.wait_for_turn("job-b", max_concurrent=2, poll_seconds=0.001)


@pytest.mark.asyncio
async def test_async_wait_is_bounded(queue, clock):
    queue.enqueue("running")
    queue.enqueue("waiting")
    with pytest.raises(QueueWaitTimeout):
        await queue.wait_for_turn("waiting", max_wait_seconds=0, poll_seconds=0.001)


@pytest.mark.asyncio
async def test_async_wait_raises_when_not_in_queue(queue):
    with pytest.raises(QueueError):
        await queue.wait_for_turn("nonexistent", poll_seconds=0.001)


# ─── heartbeat ─────────────────────────────────────────────────────────
def test_heartbeat_renews_while_progress_moves(queue, clock):
    queue.enqueue("job")
    mono = Clock(0.0)
    hb = LeaseHeartbeat(queue, "job", last_activity=lambda: mono(), monotonic=mono, stall_after=600)
    clock.advance(LEASE_TTL_SECONDS - 1)
    mono.advance(100)
    assert hb.beat() is True
    clock.advance(LEASE_TTL_SECONDS - 1)
    assert queue.has_lease("job")


def test_heartbeat_stops_renewing_a_stalled_pipeline(queue, clock):
    queue.enqueue("hung")
    mono = Clock(0.0)
    last = 0.0
    hb = LeaseHeartbeat(queue, "hung", last_activity=lambda: last, monotonic=mono, stall_after=600)
    mono.advance(601)
    assert hb.beat() is False and hb.stalled
    clock.advance(LEASE_TTL_SECONDS + 1)
    assert queue.prune() == ["hung"]


# ─── process instances ─────────────────────────────────────────────────
def test_instance_liveness(redis, clock):
    assert not instance_alive(redis, "other")
    assert not instance_alive(redis, None)
    beat_instance(redis)
    assert instance_alive(redis, instance_id())
    clock.advance(LEASE_TTL_SECONDS + 1)
    assert not instance_alive(redis, instance_id())
