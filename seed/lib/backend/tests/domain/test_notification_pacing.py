"""Seed pacing rule: notifications on one sending line leave >= 10 s apart (owner rule 2026-11-30)."""
from __future__ import annotations

import logging
import threading

from noctusai_lib.domain.notification_catalog import (
    NOTIFICATION_MIN_GAP_SECONDS,
    InProcessNotificationPacer,
    RedisNotificationPacer,
    make_notification_pacer,
    org_line_key,
    owner_line_key,
    pace_notification,
)


class _Clock:
    def __init__(self):
        self.t = 1000.0
        self.slept: list[float] = []

    def now(self) -> float:
        return self.t

    def sleep(self, s: float) -> None:
        self.slept.append(s)
        self.t += s


def test_the_rule_is_ten_seconds():
    assert NOTIFICATION_MIN_GAP_SECONDS == 10.0


def test_in_process_spaces_same_key_and_not_other_keys():
    c = _Clock()
    p = InProcessNotificationPacer(clock=c.now, sleep=c.sleep)
    assert p.wait_turn("owner_line:whatsapp") == 0
    assert p.wait_turn("owner_line:whatsapp") == 10.0
    assert p.wait_turn("owner_line:whatsapp") == 10.0
    assert p.wait_turn("owner_line:email") == 0  # another line/channel is independent
    c.t += 25
    assert p.wait_turn("owner_line:whatsapp") == 0  # the gap already elapsed
    assert c.slept == [10.0, 10.0]


def test_in_process_concurrent_callers_each_get_their_own_slot():
    p = InProcessNotificationPacer(min_gap=10.0, clock=lambda: 0.0, sleep=lambda s: None)
    waits: list[float] = []
    lock = threading.Lock()

    def go():
        w = p.wait_turn("k")
        with lock:
            waits.append(w)

    ts = [threading.Thread(target=go) for _ in range(4)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    assert sorted(waits) == [0.0, 10.0, 20.0, 30.0]


class _FakeRedis:
    """SET NX PX + PTTL over a shared clock (the Redis boundary)."""

    def __init__(self, clock: _Clock):
        self.c, self.exp = clock, {}
        self.fail = False

    def set(self, key, value, nx=False, px=None):
        if self.fail:
            raise ConnectionError("redis down")
        if nx and key in self.exp and self.exp[key] > self.c.t:
            return None
        self.exp[key] = self.c.t + px / 1000.0
        return True

    def pttl(self, key):
        left = self.exp.get(key, 0) - self.c.t
        return int(left * 1000) if left > 0 else -2


def test_redis_pacer_holds_the_gap_across_processes():
    c = _Clock()
    r = _FakeRedis(c)
    a = RedisNotificationPacer(lambda: r, clock=c.now, sleep=c.sleep)
    b = RedisNotificationPacer(lambda: r, clock=c.now, sleep=c.sleep)  # a second process, same Redis
    assert a.wait_turn("org:o1:whatsapp") == 0
    assert b.wait_turn("org:o1:whatsapp") >= 10.0 - 1e-6
    assert set(r.exp) == {"noc:notif_pace:org:o1:whatsapp"}


def test_redis_down_falls_back_in_process_loudly(caplog):
    c = _Clock()
    r = _FakeRedis(c)
    r.fail = True
    p = RedisNotificationPacer(lambda: r, clock=c.now, sleep=c.sleep)
    with caplog.at_level(logging.ERROR):
        assert p.wait_turn("k") == 0
        assert p.wait_turn("k") == 10.0
    assert "Redis unavailable" in caplog.text


def test_factory_and_keys():
    assert isinstance(make_notification_pacer(None), InProcessNotificationPacer)
    assert isinstance(make_notification_pacer(lambda: object()), RedisNotificationPacer)
    assert org_line_key("o1", "whatsapp") == "org:o1:whatsapp"
    assert owner_line_key("email") == "owner_line:email"


def test_pace_notification_never_raises(caplog):
    class Boom:
        min_gap = 10.0

        def wait_turn(self, key):
            raise RuntimeError("x")

    with caplog.at_level(logging.ERROR):
        assert pace_notification("k", pacer=Boom()) == 0.0
    assert "pacing failed" in caplog.text
