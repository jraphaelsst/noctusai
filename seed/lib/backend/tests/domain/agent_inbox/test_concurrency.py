"""Two-session proofs on a REAL Postgres server (PGlite is one connection and cannot show them): copied from the event-store
concurrency suite -- `disposable_postgres`, one connection per session, the second session's wait observed on
`pg_stat_activity` (never a sleep). Skips VISIBLY when no server exists; under NOC_REQUIRE_REAL_PG=1 (CI) that is an error.

Proved here: finish vs sweep at expiry (both orders), two claimers on one inbox (fresh, expired lease, cap minus one), approval
decide vs expire (both orders), switch off vs finish(send) (both orders), timer cancel vs fire (both orders), same-key receives
and a receive during an open claim, and claim across inboxes (one open claim must not starve the others); and erasure of a person against a claim, a finish, a timer
fire and a receive (each in both orders).
"""
from __future__ import annotations

import json
import threading
import uuid
from datetime import datetime, timedelta, timezone

import pytest

from noctusai_lib.domain.agent_inbox import AgentInboxConfig, agent_inbox_migration
from noctusai_lib.testing.pglite import real_pg_required
from noctusai_lib.testing.pgserver import SUPABASE_ROLE_STUBS, disposable_postgres

psycopg2 = __import__("psycopg2") if real_pg_required() else pytest.importorskip("psycopg2")

S = "ain_conc"
T0 = datetime(2026, 12, 7, 12, 0, 0, tzinfo=timezone.utc)
AGENT = "watch"


def T(seconds: float) -> str:
    return (T0 + timedelta(seconds=seconds)).isoformat()


@pytest.fixture(scope="module")
def dsn():
    with disposable_postgres() as found:
        if found is None:
            pytest.skip("no Postgres server (set NOCTUS_TEST_PG_DSN or install initdb/pg_ctl) -- the two-session proofs did not run")
        setup = psycopg2.connect(found)
        setup.autocommit = True
        with setup.cursor() as c:
            c.execute(f"DROP SCHEMA IF EXISTS {S} CASCADE")
            c.execute(SUPABASE_ROLE_STUBS)
            c.execute(f"CREATE SCHEMA {S}")
            c.execute(agent_inbox_migration(AgentInboxConfig(schema=S)))
        setup.close()
        yield found


class Sessions:
    def __init__(self, dsn: str) -> None:
        self.dsn, self.org, self._open = dsn, str(uuid.uuid4()), []
        self.admin = self.conn(True)

    def conn(self, autocommit: bool = False):
        c = psycopg2.connect(self.dsn)
        c.autocommit = autocommit
        self._open.append(c)
        return c

    def close(self) -> None:
        for c in self._open:
            c.close()

    def rpc(self, conn, name: str, row: dict, org="__org__"):
        org = self.org if org == "__org__" else org
        with conn.cursor() as c:
            c.execute(f"SELECT {S}.ain_{name}(%s::uuid, %s::jsonb)", (org, json.dumps(row)))
            return c.fetchone()[0]

    def one(self, sql: str, *args):
        with self.admin.cursor() as c:
            c.execute(sql, args)
            return c.fetchone()[0]

    def count(self, table: str, where: str = "true") -> int:
        return self.one(f"SELECT count(*) FROM {S}.ain_{table} WHERE org_id = %s AND {where}", self.org)

    def threaded(self, conn, name: str, row: dict):
        box: dict = {}

        def run() -> None:
            try:
                box["out"] = self.rpc(conn, name, row)
            except Exception as exc:  # noqa: BLE001 - handed to the asserting thread below
                box["err"] = exc

        t = threading.Thread(target=run)
        t.start()
        return t, box

    def await_lock(self, conn, thread: threading.Thread) -> None:
        """Block until `conn`'s backend waits on a lock held by another session (observed, not slept)."""
        pid = conn.get_backend_pid()
        while thread.is_alive():
            if self.one("SELECT wait_event_type FROM pg_stat_activity WHERE pid = %s", pid) == "Lock":
                return
        pytest.fail("the second session finished without waiting: nothing serialized it")

    def finish_threaded(self, thread: threading.Thread) -> None:
        thread.join(15)
        assert not thread.is_alive(), "the waiting session never woke"

    # seeding (autocommit admin session) ------------------------------------------------------------------------------------
    def switch(self, enabled: bool = True, *, mode: str = "auto", at: float = 0, **kw) -> dict:
        return self.rpc(self.admin, "switch_set", {"agent_key": AGENT, "enabled": enabled, "actor": "u", "reason": "t", "now": T(at),
                                                    "send_mode": mode, **kw})

    def receive(self, sid: str, *, subject: str = "s1", at: float = 1, conn=None) -> dict:
        return self.rpc(conn or self.admin, "receive", {"agent_key": AGENT, "subject_key": subject, "kind": "alert", "source": "src",
                                                         "source_id": sid, "now": T(at), "max_hop": 3, "pepper": "test-pepper-0123456789"})

    def claim(self, worker: str = "w", *, at: float = 2, conn=None, **kw) -> dict:
        return self.rpc(conn or self.admin, "claim", {"worker_id": worker, "agent_key": AGENT, "now": T(at), "lease_s": 300,
                                                       "max_attempts": 3, "default_cap": 20, **kw})

    def finish(self, run: dict, outcome: str = "quiet", *, at: float = 3, conn=None, **kw) -> dict:
        return self.rpc(conn or self.admin, "finish", {"run_id": run["id"], "generation": run["generation"], "outcome": outcome,
                                                        "reason": "because", "now": T(at), **kw})


@pytest.fixture
def ss(dsn):
    s = Sessions(dsn)
    yield s
    s.close()


# -- finish vs sweep at expiry ----------------------------------------------------------------------------------------------


def test_finish_in_time_beats_a_sweep_that_would_expire_the_run(ss):
    ss.switch()
    ss.receive("e1")
    run = ss.claim()["run"]
    a, b = ss.conn(), ss.conn()
    assert ss.finish(run, at=100, conn=a)["changed"] is True  # the lease was still live for the finisher's clock; A holds the locks
    swept = ss.rpc(b, "sweep", {"now": T(400), "max_attempts": 3})
    assert swept["expired_runs"] == 0  # the locked inbox is skipped, never half-expired
    a.commit()
    b.commit()
    assert ss.count("runs", "status = 'finished' AND outcome = 'quiet'") == 1 and ss.count("inbox_events", "status = 'done'") == 1
    assert ss.count("events", "event = 'run_expired'") == 0


def test_a_sweep_that_expired_the_run_first_makes_the_late_finish_stale(ss):
    ss.switch()
    ss.receive("e1")
    run = ss.claim()["run"]
    b, a = ss.conn(), ss.conn()
    assert ss.rpc(b, "sweep", {"now": T(400), "max_attempts": 3})["expired_runs"] == 1  # B holds the run and the inbox
    t, box = ss.threaded(a, "finish", {"run_id": run["id"], "generation": run["generation"], "outcome": "quiet", "reason": "r", "now": T(100)})
    ss.await_lock(a, t)
    b.commit()
    ss.finish_threaded(t)
    a.rollback()
    assert "ain_stale_lease" in str(box["err"])
    assert ss.count("runs", "status = 'expired'") == 1 and ss.count("inbox_events", "status = 'pending'") == 1  # released for the next run


# -- two claimers on one inbox ----------------------------------------------------------------------------------------------


def one_live_run(ss) -> None:
    assert ss.count("runs", "status = 'running'") == 1


def test_two_claimers_on_a_fresh_inbox_take_one_run(ss):
    ss.switch()
    ss.receive("e1")
    a, b = ss.conn(), ss.conn()
    assert ss.claim("wa", conn=a)["claimed"] is True
    assert ss.claim("wb", conn=b)["claimed"] is False  # the open claim holds the inbox row
    a.commit()
    b.commit()
    assert ss.claim("wc")["claimed"] is False
    one_live_run(ss)
    assert ss.count("runs") == 1


def test_two_claimers_on_an_expired_lease_take_one_new_generation(ss):
    ss.switch()
    ss.receive("e1")
    assert ss.claim("dead")["claimed"] is True
    a, b = ss.conn(), ss.conn()
    won = ss.claim("wa", at=400, conn=a)
    assert won["claimed"] is True and won["run"]["generation"] == 2
    assert ss.claim("wb", at=401, conn=b)["claimed"] is False
    a.commit()
    b.commit()
    one_live_run(ss)
    assert ss.count("runs", "status = 'expired'") == 1 and ss.count("runs") == 2


def test_two_claimers_one_slot_under_the_cap_start_one_run(ss):
    ss.switch(daily_cap=2)
    ss.receive("e1")
    first = ss.claim()["run"]
    ss.finish(first)
    ss.receive("e2", at=10)
    a, b = ss.conn(), ss.conn()
    assert ss.claim("wa", at=11, conn=a)["claimed"] is True
    assert ss.claim("wb", at=12, conn=b)["claimed"] is False
    a.commit()
    b.commit()
    assert ss.count("runs") == 2  # cap minus one: exactly one more run, never two


def test_two_claimers_on_two_inboxes_of_one_agent_cannot_both_slip_under_the_agent_cap(ss):
    ss.switch(daily_cap=1)  # one run per day for the whole agent
    ss.receive("e1", subject="s1")
    ss.receive("e2", subject="s2")
    a, b = ss.conn(), ss.conn()
    assert ss.claim("wa", at=3, conn=a)["claimed"] is True
    thread, box = ss.threaded(b, "claim", {"worker_id": "wb", "agent_key": AGENT, "now": T(4), "lease_s": 300, "max_attempts": 3,
                                           "default_cap": 20})
    thread.join(10)
    try:
        assert not thread.is_alive(), "the second claimer waited on the agent lock instead of leaving the agent to its holder"
        assert box["out"]["claimed"] is False  # not claimed: the lock holder is counting; the next tick tries again
    finally:
        a.commit()
        b.commit()
    assert ss.count("runs") == 1  # the cap held


def test_a_claim_skipped_for_a_held_agent_lock_is_not_starved_and_never_overshoots_the_cap(ss):
    ss.switch(daily_cap=2)
    for n in range(3):
        ss.receive(f"e{n}", subject=f"s{n}")
    a, b = ss.conn(), ss.conn()
    with b.cursor() as c:
        c.execute("SET lock_timeout = '5s'")  # a claim that waits on the agent lock fails the test here instead of hanging it
    assert ss.claim("wa", at=3, conn=a)["claimed"] is True
    assert ss.claim("wb", at=4, conn=b)["claimed"] is False  # skipped while `a` holds the agent
    a.commit()
    assert ss.claim("wb", at=5, conn=b)["claimed"] is True  # the lock is free: the second slot of two
    b.commit()
    assert ss.claim("wc", at=6)["claimed"] is False and ss.count("runs") == 2  # a third would overshoot


def test_a_claim_never_waits_on_an_agent_lock_another_dispatcher_holds_even_with_two_agents(ss):
    ss.switch(daily_cap=5)
    ss.rpc(ss.admin, "switch_set", {"agent_key": "other", "enabled": True, "actor": "u", "reason": "t", "now": T(0), "send_mode": "auto",
                                    "daily_cap": 5})
    ss.receive("e1", subject="s1", at=1)  # the older work is the first agent's
    ss.rpc(ss.admin, "receive", {"agent_key": "other", "subject_key": "s2", "kind": "alert", "source": "src", "source_id": "e2",
                                 "now": T(2), "max_hop": 3})
    holder, claimer = ss.conn(), ss.conn()
    with holder.cursor() as c:  # another dispatcher is inside its claim of the first agent
        c.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (f"{ss.org}:{AGENT}",))
    row = {"worker_id": "wb", "now": T(3), "lease_s": 300, "max_attempts": 3, "default_cap": 20}  # any agent
    thread, box = ss.threaded(claimer, "claim", row)
    thread.join(10)
    try:
        assert not thread.is_alive(), "the claim waited for a lock held by another dispatcher (two agents, two dispatchers: a deadlock)"
        assert box["out"]["claimed"] is True and [e["source_id"] for e in box["out"]["events"]] == ["e2"]  # it went on to the free agent
    finally:
        holder.commit()
        claimer.commit()
    assert ss.claim("wc", at=5)["claimed"] is True  # and the skipped agent is claimable again once the holder is done


# -- approval decide vs expire ----------------------------------------------------------------------------------------------


def pending_approval(ss) -> dict:
    ss.switch()
    ss.receive("e1")
    run = ss.claim()["run"]
    return ss.finish(run, "needs_approval", at=10, draft={"text": "x"}, summary={"a": 1}, approval_ttl_s=60)["approval"]  # expires T(70)


def test_a_decision_in_time_wins_over_a_sweep_that_would_expire_it(ss):
    approval = pending_approval(ss)
    a, b = ss.conn(), ss.conn()
    out = ss.rpc(a, "approval_decide", {"approval_id": approval["id"], "decision": "approved", "actor": "u", "now": T(30), "max_hop": 3})
    assert out["accepted"] is True
    assert ss.rpc(b, "sweep", {"now": T(100), "max_attempts": 3})["expired_approvals"] == 0  # the decided row is skipped
    a.commit()
    b.commit()
    assert ss.count("approvals", "status = 'decided'") == 1 and ss.count("inbox_events", "kind = 'approval'") == 1


def test_a_sweep_that_expired_the_approval_first_makes_the_decision_late(ss):
    approval = pending_approval(ss)
    b, a = ss.conn(), ss.conn()
    assert ss.rpc(b, "sweep", {"now": T(100), "max_attempts": 3})["expired_approvals"] == 1
    t, box = ss.threaded(a, "approval_decide", {"approval_id": approval["id"], "decision": "approved", "actor": "u", "now": T(30), "max_hop": 3})
    ss.await_lock(a, t)
    b.commit()
    ss.finish_threaded(t)
    a.commit()
    assert box["out"]["accepted"] is False and box["out"]["status"] == "expired"
    assert ss.count("inbox_events", "kind = 'approval'") == 0  # a late decision leaves no event, so no send


# -- switch off vs finish(send) ---------------------------------------------------------------------------------------------


def test_a_send_finished_before_the_switch_went_off_stands(ss):
    ss.switch()
    ss.receive("e1")
    run = ss.claim()["run"]
    a, b = ss.conn(), ss.conn()
    assert ss.finish(run, "send", at=10, conn=a, draft={"text": "x"})["changed"] is True  # holds the switch row FOR SHARE
    t, box = ss.threaded(b, "switch_set", {"agent_key": AGENT, "enabled": False, "actor": "u", "reason": "stop", "now": T(11)})
    ss.await_lock(b, t)
    a.commit()
    ss.finish_threaded(t)
    b.commit()
    assert ss.count("runs", "outcome = 'send'") == 1 and ss.one(f"SELECT enabled FROM {S}.ain_switches WHERE org_id = %s", ss.org) is False


def test_a_switch_turned_off_first_refuses_the_waiting_send(ss):
    ss.switch()
    ss.receive("e1")
    run = ss.claim()["run"]
    b, a = ss.conn(), ss.conn()
    assert ss.rpc(b, "switch_set", {"agent_key": AGENT, "enabled": False, "actor": "u", "reason": "stop", "now": T(5)})["changed"] is True
    t, box = ss.threaded(a, "finish", {"run_id": run["id"], "generation": run["generation"], "outcome": "send", "reason": "r",
                                        "draft": {"text": "x"}, "now": T(10)})
    ss.await_lock(a, t)
    b.commit()
    ss.finish_threaded(t)
    a.rollback()
    assert "ain_switch_off" in str(box["err"]) and ss.count("runs", "outcome = 'send'") == 0


# -- timer cancel vs fire ---------------------------------------------------------------------------------------------------


def set_timer(ss) -> str:
    return ss.rpc(ss.admin, "timer_set", {"agent_key": AGENT, "subject_key": "s1", "label": "t", "due_at": T(10), "now": T(1),
                                           "max_timers": 5})["timer"]["id"]


def test_a_cancel_that_holds_the_timer_makes_the_fire_skip_it(ss):
    tid = set_timer(ss)
    a, b = ss.conn(), ss.conn()
    assert ss.rpc(a, "timer_cancel", {"timer_id": tid, "actor": "u", "now": T(5)})["changed"] is True
    assert ss.rpc(b, "timers_fire", {"now": T(20), "max_hop": 3})["fired"] == 0
    a.commit()
    b.commit()
    assert ss.count("timers", "status = 'cancelled'") == 1 and ss.count("inbox_events") == 0


def test_a_fire_that_holds_the_timer_makes_the_cancel_report_it_fired(ss):
    tid = set_timer(ss)
    b, a = ss.conn(), ss.conn()
    assert ss.rpc(b, "timers_fire", {"now": T(20), "max_hop": 3})["fired"] == 1
    t, box = ss.threaded(a, "timer_cancel", {"timer_id": tid, "actor": "u", "now": T(21)})
    ss.await_lock(a, t)
    b.commit()
    ss.finish_threaded(t)
    a.commit()
    assert box["out"]["changed"] is False and box["out"]["timer"]["status"] == "fired"
    assert ss.count("inbox_events", "kind = 'timer'") == 1


# -- receives ---------------------------------------------------------------------------------------------------------------


def test_two_receives_of_one_key_store_one_event(ss):
    a, b = ss.conn(), ss.conn()
    first = ss.receive("same", conn=a)
    t, box = ss.threaded(b, "receive", {"agent_key": AGENT, "subject_key": "s1", "kind": "alert", "source": "src", "source_id": "same",
                                         "now": T(2), "max_hop": 3})
    ss.await_lock(b, t)
    a.commit()
    ss.finish_threaded(t)
    b.commit()
    assert first["created"] is True and box["out"]["created"] is False
    assert ss.count("inbox_events") == 1 and ss.count("events", "event = 'event_received'") == 1


def test_a_receive_during_an_open_claim_waits_for_the_next_run(ss):
    ss.switch()
    ss.receive("e1")
    a, b = ss.conn(), ss.conn()
    run = ss.claim("wa", conn=a)
    t, box = ss.threaded(b, "receive", {"agent_key": AGENT, "subject_key": "s1", "kind": "alert", "source": "src", "source_id": "e2",
                                         "now": T(3), "max_hop": 3})
    ss.finish_threaded(t)  # the claim does not block a new event
    assert box["out"]["created"] is True
    a.commit()
    b.commit()
    assert [e["source_id"] for e in run["events"]] == ["e1"]
    ss.finish(run["run"], at=4)
    nxt = ss.claim("wb", at=5)
    assert nxt["claimed"] is True and [e["source_id"] for e in nxt["events"]] == ["e2"]


# -- claim across inboxes ---------------------------------------------------------------------------------------------------


def test_one_open_claim_does_not_starve_the_other_inboxes(ss):
    ss.switch()
    for i in range(4):
        ss.receive(f"e{i}", subject=f"s{i}", at=1 + i)
    sessions = [ss.conn() for _ in range(3)]
    claimed = [ss.claim(f"w{i}", at=10, conn=c) for i, c in enumerate(sessions)]  # all three open at once
    assert [c["claimed"] for c in claimed] == [True, True, True], "an open claim locked inboxes it did not take"
    assert len({c["run"]["inbox_id"] for c in claimed}) == 3
    for c in sessions:
        c.commit()
    assert ss.count("runs", "status = 'running'") == 3


# -- erasure of a person vs everything that may be touching their rows -----------------------------------------------------------


def erase_row(at: float, subject: str = "s1") -> dict:
    return {"subject_key": subject, "actor": "u", "request_ref": "req-1", "now": T(at), "pepper": "test-pepper-0123456789"}


def test_an_erasure_waits_for_a_claim_in_flight_and_then_fences_the_run_it_started(ss):
    ss.switch()
    ss.receive("e1")
    a, b = ss.conn(), ss.conn()
    run = ss.rpc(a, "claim", {"worker_id": "w", "agent_key": AGENT, "now": T(2), "lease_s": 300, "max_attempts": 3, "default_cap": 20})["run"]
    t, box = ss.threaded(b, "erase_subject", erase_row(5))
    ss.await_lock(b, t)
    a.commit()
    ss.finish_threaded(t)
    b.commit()
    assert box["out"]["runs_fenced"] == 1
    assert ss.one(f"SELECT status FROM {S}.ain_runs WHERE id = %s", run["id"]) == "failed"
    assert ss.count("inbox_events", "status = 'erased'") == 1 and ss.count("inboxes", "current_run_id IS NOT NULL") == 0
    with pytest.raises(Exception, match="ain_stale_lease"):  # the worker that started it wakes late: nothing is written, nothing sent
        ss.finish(run, "send", at=6, draft={"text": "x"})
    assert ss.count("runs", "outcome = 'send'") == 0


def test_an_erasure_that_holds_the_inbox_first_means_the_claim_finds_nothing_and_never_resurrects_it(ss):
    ss.switch()
    ss.receive("e1")
    b, a = ss.conn(), ss.conn()
    assert ss.rpc(b, "erase_subject", erase_row(2))["inboxes"] == 1
    got = ss.rpc(a, "claim", {"worker_id": "w", "agent_key": AGENT, "now": T(3), "lease_s": 300, "max_attempts": 3, "default_cap": 20})
    assert got.get("run") is None  # never waits behind the erasure (SKIP LOCKED) and finds nothing to claim
    b.commit()
    a.commit()
    assert ss.rpc(ss.admin, "claim", {"worker_id": "w", "agent_key": AGENT, "now": T(4), "lease_s": 300, "max_attempts": 3,
                                       "default_cap": 20}).get("run") is None
    assert ss.count("runs") == 0


def test_a_finish_that_holds_the_inbox_first_is_erased_after_it_and_the_unsent_send_is_stopped(ss):
    ss.switch()
    ss.receive("e1")
    run = ss.claim()["run"]
    a, b = ss.conn(), ss.conn()
    assert ss.finish(run, "send", at=10, conn=a, draft={"text": "secret"})["changed"] is True
    t, box = ss.threaded(b, "erase_subject", erase_row(11))
    ss.await_lock(b, t)
    a.commit()
    ss.finish_threaded(t)
    b.commit()
    assert box["out"]["sends_stopped"] == 1 and box["out"]["found"] is True
    assert ss.count("runs", "send_expired_at IS NOT NULL AND enqueued_at IS NULL AND draft = '{\"erased\": true}'::jsonb") == 1
    chk = ss.rpc(ss.admin, "send_check", {"run_id": run["id"], "now": T(12)})
    assert chk["allowed"] is False  # and a host retry is told no


def test_an_erasure_that_holds_the_inbox_first_makes_the_late_finish_a_stale_lease_that_sends_nothing(ss):
    ss.switch()
    ss.receive("e1")
    run = ss.claim()["run"]
    b, a = ss.conn(), ss.conn()
    assert ss.rpc(b, "erase_subject", erase_row(5))["runs_fenced"] == 1
    t, box = ss.threaded(a, "finish", {"run_id": run["id"], "generation": run["generation"], "outcome": "send", "reason": "r",
                                        "draft": {"text": "secret"}, "now": T(6)})
    ss.await_lock(a, t)
    b.commit()
    ss.finish_threaded(t)
    a.rollback()
    assert "ain_stale_lease" in str(box["err"])
    assert ss.count("runs", "outcome = 'send'") == 0 and ss.count("runs", "draft IS NOT NULL") == 0


def test_a_timer_fire_that_holds_the_timer_first_has_its_event_erased_after_it(ss):
    set_timer(ss)
    a, b = ss.conn(), ss.conn()
    assert ss.rpc(a, "timers_fire", {"now": T(20), "max_hop": 3})["fired"] == 1
    t, box = ss.threaded(b, "erase_subject", erase_row(21))
    ss.await_lock(b, t)
    a.commit()
    ss.finish_threaded(t)
    b.commit()
    assert box["out"]["events"] == 1 and ss.count("inbox_events", "status = 'erased' AND payload = '{}'::jsonb") == 1
    assert ss.count("inbox_events", "status = 'pending'") == 0


def test_an_erasure_that_holds_the_timer_first_means_the_fire_skips_it(ss):
    set_timer(ss)
    b, a = ss.conn(), ss.conn()
    assert ss.rpc(b, "erase_subject", erase_row(5))["timers_cancelled"] == 1
    assert ss.rpc(a, "timers_fire", {"now": T(20), "max_hop": 3})["fired"] == 0  # SKIP LOCKED: never waits, never fires a doomed timer
    b.commit()
    a.commit()
    assert ss.rpc(ss.admin, "timers_fire", {"now": T(30), "max_hop": 3})["fired"] == 0
    assert ss.count("inbox_events") == 0 and ss.count("timers", "status = 'cancelled' AND label = 'erased'") == 1


def test_an_erasure_waits_for_a_receive_in_flight_and_erases_it_too(ss):
    ss.switch()
    a, b = ss.conn(), ss.conn()
    ss.receive("e1", conn=a)
    t, box = ss.threaded(b, "erase_subject", erase_row(5))
    ss.await_lock(b, t)
    a.commit()
    ss.finish_threaded(t)
    b.commit()
    assert box["out"]["events"] == 1 and ss.count("inbox_events", "status = 'erased'") == 1


def test_a_receive_that_comes_during_an_erasure_waits_and_then_opens_a_new_inbox(ss):
    ss.switch()
    ss.receive("e1")
    b, a = ss.conn(), ss.conn()
    assert ss.rpc(b, "erase_subject", erase_row(2))["inboxes"] == 1
    t, box = ss.threaded(a, "receive", {"agent_key": AGENT, "subject_key": "s1", "kind": "alert", "source": "src", "source_id": "e2",
                                         "now": T(3), "max_hop": 3, "pepper": "test-pepper-0123456789"})
    ss.await_lock(a, t)
    b.commit()
    ss.finish_threaded(t)
    a.commit()
    assert "err" not in box and ss.count("inboxes") == 2 and ss.count("inboxes", "NOT erased AND subject_key = 's1'") == 1
    assert ss.count("inbox_events", "status = 'pending' AND subject_key = 's1'") == 1


def test_two_erasures_of_one_person_run_one_after_the_other_and_the_second_finds_nothing(ss):
    ss.switch()
    ss.receive("e1")
    a, b = ss.conn(), ss.conn()
    assert ss.rpc(a, "erase_subject", erase_row(2))["inboxes"] == 1
    t, box = ss.threaded(b, "erase_subject", erase_row(3))
    ss.await_lock(b, t)
    a.commit()
    ss.finish_threaded(t)
    b.commit()
    assert box["out"]["found"] is False and box["out"]["events"] == 0
    assert ss.count("events", "event = 'subject_erased'") == 1  # the second matched nothing: no record of an erasure


def test_public_anon_and_authenticated_execute_no_helper_and_service_role_runs_every_rpc(ss):
    from .test_sql import HELPER_LEAK_SQL, RPC_LEAK_SQL

    assert ss.one(HELPER_LEAK_SQL.replace("'ainx'", f"'{S}'")) == []
    assert ss.one(RPC_LEAK_SQL.replace("'ainx'", f"'{S}'")) == []


def test_a_resolve_that_holds_the_inbox_first_hands_the_content_over_and_the_erasure_waits_then_wipes_it(ss):
    ss.switch()
    ss.receive("e1")
    run = ss.claim()["run"]
    ss.finish(run, "send", at=10, draft={"text": "secret"})
    a, b = ss.conn(), ss.conn()
    got = ss.rpc(a, "send_check", {"run_id": run["id"], "now": T(11), "resolve": True})
    assert got["allowed"] is True and got["draft"] == {"text": "secret"}
    t, box = ss.threaded(b, "erase_subject", erase_row(12))
    ss.await_lock(b, t)  # the erasure cannot start while a delivery is reading the content
    a.commit()
    ss.finish_threaded(t)
    b.commit()
    assert ss.count("events", "event = 'send_resolved'") == 1  # the record of exactly when the content was handed over
    assert ss.rpc(ss.admin, "send_check", {"run_id": run["id"], "now": T(13), "resolve": True})["allowed"] is False


def test_an_erasure_that_holds_the_inbox_first_makes_the_resolve_refuse(ss):
    ss.switch()
    ss.receive("e1")
    run = ss.claim()["run"]
    ss.finish(run, "send", at=10, draft={"text": "secret"})
    b, a = ss.conn(), ss.conn()
    assert ss.rpc(b, "erase_subject", erase_row(11))["found"] is True
    t, box = ss.threaded(a, "send_check", {"run_id": run["id"], "now": T(12), "resolve": True})
    ss.await_lock(a, t)
    b.commit()
    ss.finish_threaded(t)
    a.commit()
    assert box["out"]["allowed"] is False and "draft" not in box["out"]


def test_a_decision_racing_an_erasure_stores_no_free_text(ss):
    approval = pending_approval(ss)
    a, b = ss.conn(), ss.conn()
    assert ss.rpc(a, "erase_subject", erase_row(20))["approvals_closed"] == 1
    t, box = ss.threaded(b, "approval_decide", {"approval_id": approval["id"], "decision": "rejected", "actor": "u", "reason": "Jane is rude",
                                                "now": T(21), "max_hop": 3})
    ss.await_lock(b, t)
    a.commit()
    ss.finish_threaded(t)
    b.commit()
    assert box["out"]["accepted"] is False
    assert ss.count("approvals", "decided_reason IS NOT NULL") == 0 and ss.count("events", "position('Jane' in coalesce(reason, '')) > 0") == 0


def dead_event(ss) -> str:
    ss.switch()
    ss.receive("e1")
    run = ss.claim(max_attempts=1)["run"]
    ss.rpc(ss.admin, "fail", {"run_id": run["id"], "generation": run["generation"], "reason": "boom", "max_attempts": 1, "now": T(3)})
    return ss.one(f"SELECT id::text FROM {S}.ain_inbox_events WHERE status = 'dead'")


def test_an_erasure_waits_for_a_requeue_in_flight_and_erases_what_it_revived(ss):
    ev = dead_event(ss)
    a, b = ss.conn(), ss.conn()
    assert ss.rpc(a, "requeue", {"event_ids": [ev], "actor": "u", "reason": "again", "now": T(10)})["requeued"] != []
    t, box = ss.threaded(b, "erase_subject", erase_row(11))
    ss.await_lock(b, t)  # the erasure cannot read the event while the requeue holds it
    a.commit()
    ss.finish_threaded(t)
    b.commit()
    assert box["out"]["found"] is True
    assert ss.count("inbox_events", "status = 'erased' AND payload = '{}'::jsonb") == 1 and ss.count("inbox_events", "status = 'pending'") == 0


def test_an_erasure_that_holds_the_inbox_first_makes_the_requeue_skip_the_dead_event(ss):
    ev = dead_event(ss)
    a, b = ss.conn(), ss.conn()
    assert ss.rpc(a, "erase_subject", erase_row(10))["found"] is True
    t, box = ss.threaded(b, "requeue", {"event_ids": [ev], "actor": "u", "reason": "again", "now": T(11)})
    ss.await_lock(b, t)
    a.commit()
    ss.finish_threaded(t)
    b.commit()
    assert box["out"]["requeued"] == [] and ss.count("inbox_events", "status = 'dead' AND payload = '{}'::jsonb") == 1  # dead stays dead, never revived


def finished_run(ss) -> dict:
    ss.switch()
    ss.receive("e1")
    run = ss.claim()["run"]
    ss.finish(run, "quiet", at=4)
    return run


def test_an_erasure_waits_for_a_feedback_in_flight_and_wipes_its_free_text(ss):
    run = finished_run(ss)
    a, b = ss.conn(), ss.conn()
    ss.rpc(a, "feedback", {"run_id": run["id"], "rating": "not_useful", "actor": "u", "reason": "Jane Roe was upset", "now": T(10)})
    t, box = ss.threaded(b, "erase_subject", erase_row(11))
    ss.await_lock(b, t)
    a.commit()
    ss.finish_threaded(t)
    b.commit()
    assert box["out"]["found"] is True and ss.count("events", "position('Jane' in coalesce(reason, '')) > 0") == 0
    assert ss.count("events", "event = 'run_feedback' AND left(subject_key, 7) = 'erased:'") == 1


def test_an_erasure_that_holds_the_inbox_first_makes_a_feedback_store_no_free_text(ss):
    run = finished_run(ss)
    a, b = ss.conn(), ss.conn()
    assert ss.rpc(a, "erase_subject", erase_row(10))["found"] is True
    t, box = ss.threaded(b, "feedback", {"run_id": run["id"], "rating": "useful", "actor": "u", "reason": "Jane Roe was happy", "now": T(11)})
    ss.await_lock(b, t)
    a.commit()
    ss.finish_threaded(t)
    b.commit()
    assert "err" not in box and ss.count("events", "position('Jane' in coalesce(reason, '')) > 0") == 0
    assert ss.count("events", "event = 'run_feedback' AND left(subject_key, 7) = 'erased:'") == 1
