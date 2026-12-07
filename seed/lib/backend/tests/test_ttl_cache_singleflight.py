"""TTLCache per-key single-flight, async variant and serve-stale-while-loading.

The concurrency tests fire in parallel for real (threads released together by a barrier / asyncio.gather) and
assert the LOADER COUNT: a stampede on one key must run the loader once (KB § PATTERNS/backend/request-path-latency.md).
"""
from __future__ import annotations

import asyncio
import threading
import time

import pytest

from noctusai_lib.primitives.ttl_cache import TTLCache

N = 16


class _Clock:
    def __init__(self) -> None:
        self.t = 1000.0

    def __call__(self) -> float:
        return self.t


def _run_threads(fn, n=N):
    barrier = threading.Barrier(n)
    out: list = [None] * n
    errs: list = []

    def work(i):
        barrier.wait()
        try:
            out[i] = fn(i)
        except BaseException as exc:  # noqa: BLE001 - surfaced to the test below
            errs.append(exc)

    ts = [threading.Thread(target=work, args=(i,)) for i in range(n)]
    for t in ts:
        t.start()
    for t in ts:
        t.join(10)
    return out, errs


def test_concurrent_misses_on_one_key_run_the_loader_once():
    cache: TTLCache[str, int] = TTLCache(30)
    calls = []

    def loader():
        calls.append(1)
        time.sleep(0.2)  # long enough that every thread arrives while it is in flight
        return 42

    out, errs = _run_threads(lambda i: cache.get("k", loader))
    assert not errs
    assert out == [42] * N
    assert len(calls) == 1
    assert cache.loader_runs == 1


def test_different_keys_load_concurrently_not_serialised():
    cache: TTLCache[str, int] = TTLCache(30)
    running = []
    peak = []
    lock = threading.Lock()

    def make(i):
        def loader():
            with lock:
                running.append(i)
                peak.append(len(running))
            time.sleep(0.2)
            with lock:
                running.remove(i)
            return i
        return loader

    out, errs = _run_threads(lambda i: cache.get(f"k{i}", make(i)), n=4)
    assert not errs
    assert out == [0, 1, 2, 3]
    assert max(peak) > 1  # one slow key never blocks another


def test_waiters_receive_the_loader_exception_and_nothing_is_cached():
    cache: TTLCache[str, int] = TTLCache(30)
    calls = []

    def boom():
        calls.append(1)
        time.sleep(0.2)
        raise RuntimeError("down")

    _, errs = _run_threads(lambda i: cache.get("k", boom))
    assert len(errs) == N and all(isinstance(e, RuntimeError) for e in errs)
    assert len(calls) == 1
    # a failure is never remembered: the next call retries
    assert cache.get("k", lambda: 5) == 5


def test_invalidate_during_flight_does_not_store_stale_value():
    cache: TTLCache[str, int] = TTLCache(30)
    started = threading.Event()
    release = threading.Event()

    def slow():
        started.set()
        release.wait(5)
        return 1

    t = threading.Thread(target=lambda: cache.get("k", slow))
    t.start()
    assert started.wait(5)
    cache.invalidate("k")
    release.set()
    t.join(5)
    assert cache.peek("k") is None  # epoch fence kept


def test_serve_stale_while_loading_returns_old_value_and_refreshes_once():
    clock = _Clock()
    cache: TTLCache[str, int] = TTLCache(30, clock=clock, stale_ttl_s=300)
    assert cache.get("k", lambda: 1) == 1
    clock.t += 31  # expired, but inside the stale window
    started = threading.Event()
    release = threading.Event()
    calls = []

    def refresh():
        calls.append(1)
        started.set()
        release.wait(5)
        return 2

    out, errs = _run_threads(lambda i: cache.get("k", refresh), n=8)
    # nobody waited for the refresh (it is still held): all got the stale value, loader started once
    assert started.wait(5)
    release.set()
    assert not errs
    assert out == [1] * 8
    deadline = time.time() + 5
    while cache.peek("k") != 2 and time.time() < deadline:
        time.sleep(0.01)
    assert cache.peek("k") == 2
    assert len(calls) == 1


def test_stale_beyond_window_blocks_for_the_fresh_value():
    clock = _Clock()
    cache: TTLCache[str, int] = TTLCache(30, clock=clock, stale_ttl_s=60)
    cache.get("k", lambda: 1)
    clock.t += 500
    assert cache.get("k", lambda: 9) == 9


def test_stale_refresh_failure_keeps_serving_stale_and_retries_later():
    clock = _Clock()
    cache: TTLCache[str, int] = TTLCache(30, clock=clock, stale_ttl_s=300)
    cache.get("k", lambda: 1)
    clock.t += 31

    def boom():
        raise RuntimeError("x")

    assert cache.get("k", boom) == 1  # stale served, failure not propagated to the reader
    # the background failure must not wedge the key: a later get refreshes
    deadline = time.time() + 5
    got = None
    while time.time() < deadline:
        got = cache.get("k", lambda: 3)
        if got == 3:
            break
        time.sleep(0.01)
    assert got == 3


def test_default_cache_never_serves_stale():
    clock = _Clock()
    cache: TTLCache[str, int] = TTLCache(30, clock=clock)
    cache.get("k", lambda: 1)
    clock.t += 31
    assert cache.get("k", lambda: 2) == 2


def test_async_concurrent_misses_run_the_loader_once():
    cache: TTLCache[str, int] = TTLCache(30)
    calls = []

    async def loader():
        calls.append(1)
        await asyncio.sleep(0.2)
        return 7

    async def main():
        return await asyncio.gather(*[cache.aget("k", loader) for _ in range(N)])

    assert asyncio.run(main()) == [7] * N
    assert len(calls) == 1
    assert cache.loader_runs == 1


def test_async_different_keys_run_concurrently():
    cache: TTLCache[str, int] = TTLCache(30)

    async def loader(i):
        await asyncio.sleep(0.3)
        return i

    async def main():
        t0 = time.monotonic()
        res = await asyncio.gather(*[cache.aget(f"k{i}", lambda i=i: loader(i)) for i in range(4)])
        return res, time.monotonic() - t0

    res, dt = asyncio.run(main())
    assert res == [0, 1, 2, 3]
    assert dt < 0.9  # ~0.3 in parallel, 1.2 if serialised


def test_async_waiters_get_exception_and_nothing_cached():
    cache: TTLCache[str, int] = TTLCache(30)
    calls = []

    async def boom():
        calls.append(1)
        await asyncio.sleep(0.1)
        raise RuntimeError("down")

    async def main():
        return await asyncio.gather(*[cache.aget("k", boom) for _ in range(8)], return_exceptions=True)

    res = asyncio.run(main())
    assert all(isinstance(r, RuntimeError) for r in res)
    assert len(calls) == 1
    assert cache.peek("k") is None


def test_async_cancelled_leader_does_not_wedge_the_key():
    cache: TTLCache[str, int] = TTLCache(30)

    async def slow():
        await asyncio.sleep(10)
        return 1

    async def main():
        t = asyncio.ensure_future(cache.aget("k", slow))
        await asyncio.sleep(0.05)
        t.cancel()
        with pytest.raises(asyncio.CancelledError):
            await t

        async def fast():
            return 2

        return await asyncio.wait_for(cache.aget("k", fast), 2)

    assert asyncio.run(main()) == 2


def test_async_serve_stale_while_loading():
    clock = _Clock()
    cache: TTLCache[str, int] = TTLCache(30, clock=clock, stale_ttl_s=300)
    calls = []

    async def first():
        return 1

    async def refresh():
        calls.append(1)
        await asyncio.sleep(0.2)
        return 2

    async def main():
        await cache.aget("k", first)
        clock.t += 31
        res = await asyncio.gather(*[cache.aget("k", refresh) for _ in range(8)])
        await asyncio.sleep(0.4)
        return res

    assert asyncio.run(main()) == [1] * 8
    assert len(calls) == 1
    assert cache.peek("k") == 2
