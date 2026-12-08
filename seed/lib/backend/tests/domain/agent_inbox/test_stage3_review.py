"""Stage 3 (fixes before first adoption): a claim never waits on another dispatcher's lock and its errors are reported; an oversized
decision is judged after the switch, only on what is stored, with a couple of retries; a timer key that would swallow a real second
reminder says so; events held past their age limit are readable; the small ones (batch bytes, send age on the DB clock, the ask
step inside the try, a sweep that moves past stuck mirrors, the retry window, the strengthened read-window test)."""
from __future__ import annotations

import logging
from dataclasses import replace
from datetime import timedelta
from unittest.mock import patch

import pytest

from noctusai_lib.domain.agent_inbox import AgentInboxConfig, AgentInboxError, AgentInboxService, HandlerResult, SendDecision
from noctusai_lib.domain.agent_inbox.types import APPROVAL_SUBJECT_KIND

from .conftest import AGENT, ORG_A, SUBJECT, U1, Env
from .test_part2c_review import _close, _real_clock_env, boom
from .test_review_findings import approved_run, claim


class Faulty:
    """Forwards every call to `inner`; `fail` maps a method name to the exception it raises, or to a callable (same arguments) that
    returns the exception to raise -- or None to let the call through. A seam between the service and its store, not a patch."""

    def __init__(self, inner, faults: dict) -> None:
        # not named `fail`: the ledger has a method of that name, and an attribute here would shadow it instead of forwarding the call
        self._inner, self._faults = inner, faults

    def __getattr__(self, name):
        attr = getattr(self._inner, name)
        if not callable(attr):
            return attr

        def call(*a, **k):
            f = self._faults.get(name)
            exc = f(*a, **k) if callable(f) else f
            if exc is not None:
                raise exc
            return attr(*a, **k)

        return call


def faulty(env: Env, *, ledger: dict | None = None, tables: dict | None = None) -> AgentInboxService:
    """The env's service over the same data, with the named ledger / table-store calls failing."""
    store = env.svc._s
    return AgentInboxService(replace(store, ledger=Faulty(store.ledger, ledger or {}), tables=Faulty(store.tables, tables or {})), env.cfg,
                             approvals=env.approvals, decider=env.decider, sink=env.sink, clock=env.clock)


# -- B1: claim errors ---------------------------------------------------------------------------------------------------------


def test_b1_an_error_in_claim_is_reported_not_raised_and_stops_the_tick_without_losing_anything(make_env, caplog):
    env = make_env()
    env.enable()
    env.receive("e1")
    broken = faulty(env, ledger={"claim": RuntimeError("db down")})
    with caplog.at_level(logging.ERROR):
        report = broken.run_next(env.quiet_handler, "w1", org_id=ORG_A)
        tick = broken.tick(env.quiet_handler, "w1", org_id=ORG_A)
    assert (report.status, report.reason, report.run) == ("claim_failed", "claim_error:RuntimeError", None)
    assert [r.status for r in tick.runs] == ["claim_failed"]  # one report: the loop stops, it does not hammer a broken database
    assert "agent_inbox.claim_failed" in caplog.text
    assert env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A).status == "finished"  # the event was never touched


def test_n4_a_caller_bug_is_refused_before_anything_is_claimed(make_env):
    env = make_env()
    env.enable()
    env.receive("e1")
    with pytest.raises(ValueError):
        env.svc.run_next(env.quiet_handler, "w1", org_id="")  # "" is not "any org" (None is)
    with pytest.raises(ValueError):
        env.svc.run_next(env.quiet_handler, "", org_id=ORG_A)
    with pytest.raises(ValueError):
        env.svc.tick(env.quiet_handler, "w1", org_id="")
    assert env.svc.events(ORG_A, AGENT)[0]["status"] == "pending"  # nothing was touched


def test_n4_any_other_error_while_claiming_is_reported_not_raised(make_env):
    env = make_env()
    env.enable()
    env.receive("e1")
    # a ValueError from below (a JSON or validation error of the store) is an outage to report, not a caller bug
    report = faulty(env, ledger={"claim": ValueError("bad json from the database")}).run_next(env.quiet_handler, "w1", org_id=ORG_A)
    assert (report.status, report.reason) == ("claim_failed", "claim_error:ValueError")


def test_n4_a_failed_sweep_keeps_its_normal_keys(make_env):
    env = make_env()
    env.enable()
    normal = set(env.svc.sweep(ORG_A))
    tick = faulty(env, ledger={"sweep": RuntimeError("b")}).tick(env.quiet_handler, "w1", org_id=ORG_A)
    assert tick.errors == ("sweep:RuntimeError",) and set(tick.sweep) == normal


def test_f5_tick_survives_and_reports_every_step_that_fails(make_env, caplog):
    env = make_env()
    env.enable()
    env.receive("e1")
    broken = faulty(env, ledger={"timers_fire": RuntimeError("a"), "sweep": RuntimeError("b"), "sends_pending": RuntimeError("c")})
    with caplog.at_level(logging.ERROR):
        tick = broken.tick(env.quiet_handler, "w1", org_id=ORG_A)
    assert tick.errors == ("fire_due_timers:RuntimeError", "sweep:RuntimeError", "retry_sends:RuntimeError")
    assert [r.status for r in tick.runs] == ["finished"]  # the rest of the pass still ran
    assert "agent_inbox.tick_step_failed" in caplog.text


# -- B2: an oversized decision --------------------------------------------------------------------------------------------------


def test_b2_an_oversized_decision_is_judged_after_the_switch(make_env):
    env = make_env(max_payload_bytes=400)
    env.enable(send_mode="approval")
    env.receive("e1")

    def switch_off_mid_run(ctx) -> HandlerResult:
        env.svc.set_switch(ORG_A, AGENT, False, actor=U1, reason="incident")
        return HandlerResult(text="x")

    env.decider._queue.append(SendDecision("needs_approval", "ok?", draft={"text": "x" * 300}, summary={"a": 1}, approval_ttl_s=60))
    report = env.svc.run_next(switch_off_mid_run, "w1", org_id=ORG_A)
    assert (report.status, report.reason) == ("held", "switch_off")  # the owner's switch decides first; the batch waits, attempt refunded


def test_b2_a_draft_that_a_send_ignores_is_never_size_checked(make_env):
    env = make_env(max_payload_bytes=400)
    approval, run = approved_run(env, mode="approval", draft={"text": "approved"})
    out = env.svc.finish(run, SendDecision("send", "go", draft={"text": "x" * 300}))  # the stored, approved draft is what goes
    assert out.run["draft"] == {"text": "approved"} and out.changed is True


def test_f3_ten_events_with_one_oversized_decision_are_isolated_before_any_dies(make_env):
    env = make_env(max_payload_bytes=400, max_attempts=4)
    env.enable(send_mode="approval")
    for i in range(10):
        env.receive(f"e{i}")

    def decide(run, result):  # whatever batch holds e5 makes a decision too large to store
        if any(e.source_id == "e5" for e in run.events):
            return SendDecision("needs_approval", "ok?", draft={"text": "x" * 300}, summary={"a": 1}, approval_ttl_s=60)
        return SendDecision("quiet", "fine")

    env.decider.decide = decide
    for n in range(30):
        if env.svc.run_next(env.quiet_handler, f"w{n}", org_id=ORG_A) is None:
            break
    assert [d["source_id"] for d in env.svc.dead_events(ORG_A)] == ["e5"]  # the culprit alone; the nine others were run on their own
    assert sorted(e["status"] for e in env.svc.events(ORG_A, AGENT)) == ["dead"] + ["done"] * 9
    assert env.svc.pending_approvals(ORG_A) == []  # nothing oversized was ever stored


def test_f3_attempts_spent_on_an_outage_do_not_count_against_one_oversized_decision(make_env):
    env = make_env(max_payload_bytes=400)  # six attempts
    env.enable(send_mode="approval")
    env.receive("e1")
    for n in range(2):
        assert env.svc.run_next(boom, f"w{n}", org_id=ORG_A).status == "failed"
    env.decider._queue.append(SendDecision("needs_approval", "ok?", draft={"text": "x" * 300}, summary={"a": 1}, approval_ttl_s=60))
    report = env.svc.run_next(env.quiet_handler, "w3", org_id=ORG_A)
    assert (report.status, report.reason) == ("failed", "finish_error:PayloadTooLarge")
    assert env.svc.dead_events(ORG_A) == [] and env.svc.events(ORG_A, AGENT)[0]["status"] == "pending"


# -- B3: a timer key must not swallow a real second reminder ----------------------------------------------------------------------


def test_b3_the_same_label_with_another_due_time_in_one_run_is_refused_not_collapsed(make_env):
    env = make_env()
    env.enable()
    env.receive("e1")
    seen: dict = {}

    def handler(ctx) -> HandlerResult:
        first = ctx.set_timer("remind", env.clock.now + timedelta(hours=1))
        try:
            ctx.set_timer("remind", env.clock.now + timedelta(hours=2))  # a real second reminder under the same label
        except AgentInboxError as exc:
            seen["code"], seen["status"] = exc.code, exc.status_code
        again = ctx.set_timer("remind", env.clock.now + timedelta(hours=1))  # a replay with the same due time stays idempotent
        seen["same"] = again["id"] == first["id"]
        return HandlerResult(text="x")

    assert env.svc.run_next(handler, "w1", org_id=ORG_A).status == "finished"
    assert seen == {"code": "lembrete_repetido", "status": 409, "same": True}
    assert len(env.svc.timers(ORG_A, AGENT, SUBJECT)) == 1


def test_f1_a_handler_that_does_not_catch_the_label_refusal_never_finishes_on_any_attempt(make_env):
    env = make_env(max_attempts=5)
    env.enable()
    env.receive("e1")

    def handler(ctx) -> HandlerResult:
        ctx.set_timer("remind", env.clock.now + timedelta(hours=1))
        ctx.set_timer("remind", env.clock.now + timedelta(hours=2))  # a second reminder under the same label
        return HandlerResult(text="x")

    reports = [env.svc.run_next(handler, f"w{n}", org_id=ORG_A) for n in range(3)]  # attempt 1 and its retries
    assert all(r is not None for r in reports), "an attempt finished the event, so a later one found nothing to claim"
    assert [r.status for r in reports] != ["finished"] * 3 and all(r.status != "finished" for r in reports)
    assert [(r.status, r.reason) for r in reports] == [("failed", "handler_error:TimerLabelReused")] * 3
    assert len(env.svc.timers(ORG_A, AGENT, SUBJECT)) == 1  # the first reminder only, once


def test_f2_the_events_of_one_failed_batch_share_one_retry_time(make_env):
    env = make_env(retry_backoff_s=60.0, retry_max_backoff_s=3600.0, retry_jitter=True, max_attempts=5)
    env.enable()
    for i in range(6):
        env.receive(f"e{i}")
    assert env.svc.run_next(boom, "w1", org_id=ORG_A).status == "failed"
    pending = env.svc.events(ORG_A, AGENT, status="pending")
    assert len(pending) == 6 and len({e["retry_at"] for e in pending}) == 1  # they come back together, as the same batch


def test_f2_a_batch_that_later_runs_alone_finds_the_timer_its_batch_set_and_an_unrelated_run_does_not(make_env):
    env = make_env(max_attempts=3)
    env.enable()
    for i in range(3):
        env.receive(f"e{i}")

    def handler(ctx) -> HandlerResult:
        env.clock.advance(1)  # a later clock on every attempt: the due time differs each time
        ctx.set_timer("remind", env.clock.now + timedelta(hours=1))
        raise RuntimeError("broke after setting it")

    for n in range(10):  # the whole batch twice, then each event alone on its last attempt
        if env.svc.run_next(handler, f"w{n}", org_id=ORG_A) is None:
            break
    assert len(env.svc.timers(ORG_A, AGENT, SUBJECT)) == 1  # one reminder for the batch's trouble, not one per piece
    assert [e["status"] for e in env.svc.events(ORG_A, AGENT)] == ["dead"] * 3
    env.receive("later")  # an unrelated later run with the same label is a real new reminder

    def fine(ctx) -> HandlerResult:
        ctx.set_timer("remind", env.clock.now + timedelta(hours=5))
        return HandlerResult(text="x")

    assert env.svc.run_next(fine, "wz", org_id=ORG_A).status == "finished"
    assert len(env.svc.timers(ORG_A, AGENT, SUBJECT)) == 2


# -- B4: events that age out are readable ------------------------------------------------------------------------------------------


def test_b4_events_about_to_age_out_and_those_that_did_are_readable_with_their_reason(make_env):
    env = make_env(max_event_age_s=3600)
    env.enable()
    env.receive("old")
    env.svc.set_switch(ORG_A, AGENT, False, actor=U1, reason="paused")
    env.clock.advance(7200)
    risk = env.svc.events_at_risk(ORG_A, AGENT)  # within_s=0: what the next claim would age out
    assert [(r["source_id"], r["reason"]) for r in risk] == [("old", "switch_off")]
    assert risk[0]["age_s"] >= 7200 and risk[0]["expires_in_s"] <= 0
    env.receive("young")
    assert [r["source_id"] for r in env.svc.events_at_risk(ORG_A, AGENT, within_s=3600)] == ["old", "young"]
    env.svc.set_switch(ORG_A, AGENT, True, actor=U1, reason="back on", send_mode="auto")
    run = claim(env, "w1")
    assert [e.source_id for e in run.events] == ["young"]
    gone = env.svc.aged_out_events(ORG_A, AGENT)
    assert [(g["source_id"], g["reason"]) for g in gone] == [("old", "event_too_old")] and gone[0]["age_s"] >= 7200
    assert env.svc.events_at_risk(ORG_A, AGENT) == []


# -- low: the batch never exceeds the byte budget ------------------------------------------------------------------------------------


def test_the_batch_stays_inside_the_byte_budget_except_for_its_first_event(make_env):
    env = make_env(max_batch_bytes=1100)
    env.enable()
    for i in range(4):
        env.receive(f"e{i}", payload={"b": "x" * 500})  # about 509 bytes each: two fit in 1100, three do not
    assert [e.source_id for e in claim(env, "w1").events] == ["e0", "e1"]


# -- low: send age on the DB clock ----------------------------------------------------------------------------------------------


def test_the_age_of_a_pending_send_is_judged_on_the_database_clock(kind):
    env = _real_clock_env(kind)
    try:
        env.svc.set_switch(ORG_A, AGENT, True, actor=U1, reason="t", send_mode="auto")
        env.svc.receive(ORG_A, AGENT, SUBJECT, kind="alert", source="platform", source_id="e1", payload={"n": 1})
        env.decider._queue.append(SendDecision("send", "x", draft={"text": "hi"}))
        with patch.object(env.sink, "enqueue", side_effect=RuntimeError("sink down")):
            env.svc.run_next(env.quiet_handler, "w", org_id=ORG_A)
        env.clock.advance(days=2)  # the host clock runs two days fast; the database knows the send is seconds old
        assert env.svc.retry_sends(ORG_A) == 1 and env.svc.pending_sends(ORG_A) == []
        assert [h for h in env.svc.history(ORG_A, AGENT) if h["event"] == "send_expired"] == []
    finally:
        _close(env)


# -- low: the ask step is inside the try ------------------------------------------------------------------------------------------


def test_an_error_while_turning_a_send_into_an_ask_is_a_failed_run_not_an_escaped_exception(make_env):
    env = make_env()
    env.enable(send_mode="approval")
    env.receive("e1")
    armed: list[int] = []

    def switches_down(table, org, **kw):
        return RuntimeError("db down") if armed and table == "switches" else None

    def decide(run, result):
        armed.append(1)  # from here on the switch read fails
        return SendDecision("send", "x", draft={"text": "hi"})

    env.decider.decide = decide
    report = faulty(env, tables={"select": switches_down}).run_next(env.quiet_handler, "w1", org_id=ORG_A)
    assert (report.status, report.reason) == ("failed", "finish_error:RuntimeError")
    assert env.svc.events(ORG_A, AGENT)[0]["status"] == "pending"  # released, not stuck behind a lease


# -- low: the sweep moves past mirrors that cannot be closed ------------------------------------------------------------------


def test_the_sweep_moves_past_mirrors_that_stay_stuck(make_env):
    env = make_env(mirror_batch=2)
    env.enable(send_mode="approval")
    approvals = []
    for n in range(3):
        env.receive(f"e{n}", subject=f"s{n}")
        env.decider._queue.append(SendDecision("needs_approval", "ok?", draft={"text": "t"}, summary={"a": 1}, approval_ttl_s=60))
        approvals.append(env.svc.run_next(env.quiet_handler, f"w{n}", org_id=ORG_A).finish.approval)
        env.clock.advance(1)
    env.clock.advance(120)
    last, real = approvals[2], env.approvals.reject

    def reject(org, kind, subject_id, *a, **kw):
        if subject_id != last["id"]:
            raise RuntimeError("approvals organ rejects this one")
        return real(org, kind, subject_id, *a, **kw)

    with patch.object(env.approvals, "reject", side_effect=reject):
        env.svc.sweep(ORG_A)  # offers the two oldest; both stay stuck
        env.svc.sweep(ORG_A)  # must offer the third, not the same two again
    assert env.approvals.state(ORG_A, APPROVAL_SUBJECT_KIND, last["id"]).status == "rejected"


# -- low: the retry window ------------------------------------------------------------------------------------------------------------


def test_the_default_retries_cover_about_half_an_hour_not_a_few_hours():
    c = AgentInboxConfig(schema="x")
    assert c.max_retry_window_s == 60 + 120 + 240 + 480 + 960  # five retries, doubling from a minute: 31 minutes at the very most
    assert AgentInboxConfig(schema="x", max_attempts=2, retry_backoff_s=10.0).max_retry_window_s == 10.0


# -- low: L4, the read window of runs and history ---------------------------------------------------------------------------------------


def test_l4_runs_and_history_show_the_newest_window_oldest_first(make_env):
    env = make_env(read_limit=2, max_read_limit=5)
    env.enable()

    def slow(ctx) -> HandlerResult:
        env.clock.advance(5)  # the run's start and end never share a timestamp
        return HandlerResult(text="looked")

    for i in range(4):
        env.receive(f"e{i}")
        assert env.svc.run_next(slow, f"w{i}", org_id=ORG_A).status == "finished"
    assert [r["worker_id"] for r in env.svc.runs(ORG_A, AGENT)] == ["w2", "w3"]  # the newest two, oldest first
    last = env.svc.runs(ORG_A, AGENT)[-1]
    newest = env.svc.history(ORG_A, AGENT, limit=1)
    assert [(h["event"], h["run_id"]) for h in newest] == [("run_quiet", last["id"])]


def test_f5_an_event_that_died_twice_is_listed_once(make_env):
    env = make_env(max_event_age_s=3600)
    env.enable()
    env.receive("old")
    env.clock.advance(7200)
    assert env.svc.claim(ORG_A, "w1", agent_key=AGENT) is None  # the claim ages it out
    env.svc.requeue_dead(ORG_A, [env.svc.dead_events(ORG_A)[0]["id"]], actor=U1, reason="again")
    env.clock.advance(7200)
    assert env.svc.claim(ORG_A, "w2", agent_key=AGENT) is None  # and again
    assert [g["source_id"] for g in env.svc.aged_out_events(ORG_A, AGENT)] == ["old"]


def test_f5_the_aged_out_lookup_asks_for_events_in_bounded_chunks(make_env):
    env = make_env(max_event_age_s=3600)
    env.enable()
    for i in range(105):
        env.receive(f"e{i}", subject=f"s{i}")
    env.clock.advance(7200)
    assert env.svc.claim(ORG_A, "w1", agent_key=AGENT) is None
    sizes: list[int] = []

    def watch(table, org, **kw):
        sizes.append(len((kw.get("in_") or {}).get("id", ())))
        return None

    out = faulty(env, tables={"select": watch}).aged_out_events(ORG_A, AGENT)
    assert len(out) == 105 and max(sizes) <= 100


# -- N1: rescheduling inside one run -----------------------------------------------------------------------------------------------


def test_n1_a_reminder_can_be_rescheduled_inside_one_run(make_env):
    env = make_env()
    env.enable()
    env.receive("e1")
    base = env.clock.now

    def handler(ctx) -> HandlerResult:
        first = ctx.set_timer("remind", base + timedelta(hours=1))
        ctx.cancel_timer(first["id"])
        ctx.set_timer("remind", base + timedelta(hours=2))
        return HandlerResult(text="x")

    assert env.svc.run_next(handler, "w1", org_id=ORG_A).status == "finished"
    assert [t["label"] for t in env.svc.timers(ORG_A, AGENT, SUBJECT)] == ["remind"]
    assert len(env.svc.timers(ORG_A, AGENT, SUBJECT)) == 1


def test_n1_a_refused_first_set_does_not_claim_the_label(make_env):
    from noctusai_lib.domain.agent_inbox.errors import TimerCapReached

    env = make_env(max_active_timers=1)
    env.enable()
    env.receive("e1")
    base = env.clock.now
    blocker = env.svc.set_timer(ORG_A, AGENT, SUBJECT, "other", base + timedelta(hours=9))  # the cap is reached

    def handler(ctx) -> HandlerResult:
        try:
            ctx.set_timer("remind", base + timedelta(hours=1))
        except TimerCapReached:
            ctx.cancel_timer(blocker["id"])  # makes room
        ctx.set_timer("remind", base + timedelta(hours=2))  # the refused attempt did not use up the label
        return HandlerResult(text="x")

    assert env.svc.run_next(handler, "w1", org_id=ORG_A).status == "finished"
    assert [t["label"] for t in env.svc.timers(ORG_A, AGENT, SUBJECT)] == ["remind"]


def test_n1_a_retry_that_replays_set_cancel_set_ends_with_one_active_timer(make_env):
    env = make_env(max_attempts=4)
    env.enable()
    env.receive("e1")
    base = env.clock.now
    attempts: list[int] = []

    def handler(ctx) -> HandlerResult:
        attempts.append(1)
        first = ctx.set_timer("remind", base + timedelta(hours=1))
        ctx.cancel_timer(first["id"])
        ctx.set_timer("remind", base + timedelta(hours=2))
        if len(attempts) == 1:
            raise RuntimeError("broke after rescheduling")
        return HandlerResult(text="x")

    assert env.svc.run_next(handler, "w1", org_id=ORG_A).status == "failed"
    assert env.svc.run_next(handler, "w2", org_id=ORG_A).status == "finished"
    active = env.svc.timers(ORG_A, AGENT, SUBJECT)
    assert len(active) == 1 and active[0]["due_at"].startswith((base + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%S"))


def test_f1_stays_closed_a_second_reminder_under_one_label_without_a_cancel_is_still_refused(make_env):
    env = make_env(max_attempts=3)
    env.enable()
    env.receive("e1")
    base = env.clock.now

    def handler(ctx) -> HandlerResult:
        ctx.set_timer("remind", base + timedelta(hours=1))
        ctx.set_timer("remind", base + timedelta(hours=2))
        return HandlerResult(text="x")

    assert [env.svc.run_next(handler, f"w{n}", org_id=ORG_A).reason for n in range(2)] == ["handler_error:TimerLabelReused"] * 2


# -- N2: a requeued event gets its reminder ----------------------------------------------------------------------------------------


def test_n2_a_requeued_event_is_not_matched_to_the_timer_it_set_before_it_died(make_env):
    env = make_env(max_attempts=2)
    env.enable()
    env.receive("e1")
    base = env.clock.now

    def sets_then_breaks(ctx) -> HandlerResult:
        ctx.set_timer("remind", base + timedelta(hours=1))
        raise RuntimeError("broke")

    for n in range(2):
        env.clock.advance(7200)
        env.svc.run_next(sets_then_breaks, f"w{n}", org_id=ORG_A)
    assert [e["status"] for e in [e for e in env.svc.events(ORG_A, AGENT) if e["source"] == "platform"]] == ["dead"]
    assert len(env.svc.timers(ORG_A, AGENT, SUBJECT)) == 1
    env.svc.fire_due_timers(ORG_A)  # the timer fired
    assert env.svc.timers(ORG_A, AGENT, SUBJECT) == []
    dead = [e for e in env.svc.events(ORG_A, AGENT) if e["status"] == "dead"]
    env.svc.requeue_dead(ORG_A, [e["id"] for e in dead], actor=U1, reason="try again")
    env.clock.advance(1)

    def fine(ctx) -> HandlerResult:
        ctx.set_timer("remind", env.clock.now + timedelta(hours=5))
        return HandlerResult(text="x")

    for n in range(3):  # the requeued event (and the timer's own event) get their run
        if env.svc.run_next(fine, f"v{n}", org_id=ORG_A) is None:
            break
    assert len(env.svc.timers(ORG_A, AGENT, SUBJECT)) == 1  # the new reminder exists, not a match to the fired one


# -- N4a: a reused timer gains the new run's events -----------------------------------------------------------------------------------


def test_n4_a_timer_reused_by_a_retried_batch_gains_the_events_that_joined_it(make_env):
    env = make_env(max_attempts=5)
    env.enable()
    env.receive("e0")
    env.receive("e1")
    base = env.clock.now
    calls: list[int] = []

    def handler(ctx) -> HandlerResult:
        calls.append(1)
        ctx.set_timer("remind", base + timedelta(hours=len(calls)))
        if len(calls) == 1:
            raise RuntimeError("broke")
        return HandlerResult(text="x")

    assert env.svc.run_next(handler, "w1", org_id=ORG_A).status == "failed"
    env.receive("e2")  # joins the retried batch
    assert env.svc.run_next(handler, "w2", org_id=ORG_A).status == "finished"
    timers = env.svc.timers(ORG_A, AGENT, SUBJECT)
    ids = {e["id"] for e in [e for e in env.svc.events(ORG_A, AGENT) if e["source"] == "platform"]}
    assert len(timers) == 1 and set(timers[0]["causation_ids"]) == ids and len(ids) == 3


# -- M1: a timer that already fired does not swallow the next reminder --------------------------------------------------------------


def _due(timer: dict) -> str:
    return str(timer["due_at"])[:19]


def test_m1_a_timer_that_fired_into_its_own_retry_does_not_swallow_the_next_reminder(make_env):
    env = make_env(max_attempts=4)
    env.enable()
    env.receive("e1")
    base = env.clock.now
    calls: list[int] = []

    def handler(ctx) -> HandlerResult:
        calls.append(1)
        ctx.set_timer("remind", base + timedelta(hours=10 * len(calls)))
        if len(calls) == 1:
            raise RuntimeError("broke")
        return HandlerResult(text="x")

    assert env.svc.run_next(handler, "w1", org_id=ORG_A).status == "failed"
    env.clock.advance(11 * 3600)  # the first reminder is due ...
    assert len(env.svc.fire_due_timers(ORG_A)) == 1  # ... and fires: its event joins e1's retry
    assert env.svc.run_next(handler, "w2", org_id=ORG_A).status == "finished"
    active = env.svc.timers(ORG_A, AGENT, SUBJECT)
    assert len(active) == 1 and _due(active[0]) == (base + timedelta(hours=20)).strftime("%Y-%m-%dT%H:%M:%S")


def test_m1_a_batch_that_lost_its_first_event_still_gets_the_timer_its_batch_made(make_env):
    env = make_env(max_attempts=3)
    env.enable()
    env.receive("e1")
    base = env.clock.now
    calls: list[int] = []

    def handler(ctx) -> HandlerResult:
        calls.append(1)
        ctx.set_timer("remind", base + timedelta(hours=10 * len(calls)))
        if any(e.source_id == "e1" for e in ctx.events):
            raise RuntimeError("e1 always breaks")
        return HandlerResult(text="x")

    assert env.svc.run_next(handler, "w1", org_id=ORG_A).status == "failed"
    env.clock.advance(11 * 3600)
    assert len(env.svc.fire_due_timers(ORG_A)) == 1
    env.receive("c")
    for n in range(8):  # [e1, timer event, c] fails; then the pieces: [timer event, c] without e1, and e1 alone
        if env.svc.run_next(handler, f"v{n}", org_id=ORG_A) is None:
            break
    assert len(env.svc.timers(ORG_A, AGENT, SUBJECT)) == 1  # the new reminder exists, and no piece of the batch added a second one


def test_m1_a_plain_retry_after_the_fire_still_finds_the_fired_timer(make_env):
    env = make_env(max_attempts=2)
    env.enable()
    env.receive("e1")
    base = env.clock.now
    calls: list[int] = []

    def handler(ctx) -> HandlerResult:
        calls.append(1)
        ctx.set_timer("remind", base + timedelta(hours=1))
        if len(calls) == 1:
            raise RuntimeError("broke")
        return HandlerResult(text="x")

    assert env.svc.run_next(handler, "w1", org_id=ORG_A).status == "failed"
    env.clock.advance(2 * 3600)
    assert len(env.svc.fire_due_timers(ORG_A)) == 1
    for n in range(4):  # the timer's event and e1 (on its last attempt) each get their run
        if env.svc.run_next(handler, f"v{n}", org_id=ORG_A) is None:
            break
    rows = env.svc.timers(ORG_A, AGENT, SUBJECT, active_only=False)
    assert len(rows) == 2  # the first (fired) one, and the one the timer's own run set; e1's retry added none


# -- M2: cancelling a timer that already fired --------------------------------------------------------------------------------------


def test_m2_a_timer_that_fired_before_the_cancel_does_not_swallow_the_reschedule(make_env):
    env = make_env()
    env.enable()
    env.receive("e1")
    base = env.clock.now

    def handler(ctx) -> HandlerResult:
        first = ctx.set_timer("remind", env.clock.now)  # due at once
        env.svc.fire_due_timers(ORG_A)  # fires before the handler cancels it
        assert ctx.cancel_timer(first["id"])["changed"] is False
        ctx.set_timer("remind", base + timedelta(hours=10))
        return HandlerResult(text="x")

    assert env.svc.run_next(handler, "w1", org_id=ORG_A).status == "finished"
    active = env.svc.timers(ORG_A, AGENT, SUBJECT)
    assert len(active) == 1 and _due(active[0]) == (base + timedelta(hours=10)).strftime("%Y-%m-%dT%H:%M:%S")


def test_m2_a_replay_of_set_cancel_set_after_the_first_timer_fired_ends_with_one_active_timer(make_env):
    env = make_env(max_attempts=4)
    env.enable()
    env.receive("e1")
    base = env.clock.now
    calls: list[int] = []
    batches: list[list[str]] = []

    def handler(ctx) -> HandlerResult:
        calls.append(1)
        batches.append(sorted(e.source_id for e in ctx.events))
        first = ctx.set_timer("remind", base)  # due at once
        if len(calls) == 1:
            env.svc.fire_due_timers(ORG_A)
        ctx.cancel_timer(first["id"])
        ctx.set_timer("remind", base + timedelta(hours=10))
        if len(calls) == 1:
            raise RuntimeError("broke after rescheduling")
        return HandlerResult(text="x")

    assert env.svc.run_next(handler, "w1", org_id=ORG_A).status == "failed"
    assert env.svc.run_next(handler, "w2", org_id=ORG_A).status == "finished"
    assert "e1" in batches[1] and len(batches[1]) == 2, batches  # a replay: e1 is in the retried batch (no backoff in this env), with the timer's event
    active = env.svc.timers(ORG_A, AGENT, SUBJECT)
    assert len(active) == 1 and _due(active[0]) == (base + timedelta(hours=10)).strftime("%Y-%m-%dT%H:%M:%S")


# -- M4: a requeue is stamped on the database clock when the lease clock is the database's --------------------------------------------


def test_m4_requeue_uses_the_database_clock_when_the_lease_clock_is_the_databases(make_env):
    env = make_env(lease_clock="db")
    seen: list[dict] = []

    def spy(org, row):
        seen.append(dict(row))
        return None

    faulty(env, ledger={"requeue": spy}).requeue_dead(ORG_A, [], actor=U1, reason="try again")
    assert len(seen) == 1 and "now" not in seen[0]
