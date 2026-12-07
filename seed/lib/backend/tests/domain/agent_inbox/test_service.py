"""The agent-inbox contract -- every test runs against the Fake AND the Real ledger (the `env` fixture is parametrized).

Proofs: duplicate event, worker dying mid-run, two workers racing, a stale worker waking late, an event arriving mid-run, a missed
timer, two timer dispatchers, cancel vs fire, late / expired approval, quiet outcome, repeated run sends once, attempts exhausted,
hop limit, daily cap, switch off, tenant isolation. No patching of our own code: time is the injected clock, the sink and the
decider are the organ's own seams.
"""
from __future__ import annotations

import threading
from dataclasses import replace
from datetime import timedelta

import pytest

from noctusai_lib.domain.agent_inbox import (
    AgentInboxError,
    AgentInboxService,
    FakeSendDecider,
    HandlerResult,
    LeaseLost,
    LedgerInvalid,
    QuietSendDecider,
    RunAlreadyFinished,
    RunNotFound,
    SendDecision,
    SendNotAllowed,
    TimerCapReached,
    TimerNotFound,
    ApprovalNotFound,
    send_idem_key,
)

from .conftest import AGENT, ORG_A, ORG_B, SUBJECT, U1, Env


def log_events(env: Env, org: str = ORG_A, subject: str | None = SUBJECT) -> list[str]:
    return [e["event"] for e in env.svc.history(org, AGENT, subject)]


def claim(env: Env, worker: str = "w1", org: str | None = ORG_A):
    return env.svc.claim(org, worker, agent_key=AGENT)


# -- inbox: duplicates, hop, switch ----------------------------------------------------------------------------------------


def test_a_duplicate_event_is_stored_once_and_wakes_nothing_again(env):
    env.enable()
    first = env.receive("evt-1")
    again = env.svc.receive(ORG_A, AGENT, SUBJECT, kind="alert", source="platform", source_id="evt-1", payload={"n": 99})
    assert (first.created, first.wake) == (True, True)
    assert (again.created, again.wake) == (False, False)
    assert again.event["id"] == first.event["id"] and again.event["payload"] == first.event["payload"]  # the stored one, untouched
    assert len(env.svc.events(ORG_A, AGENT)) == 1
    assert log_events(env).count("event_received") == 1
    assert len(claim(env).events) == 1


def test_a_event_past_the_hop_limit_is_stored_refused_and_never_runs(env):
    env.enable()
    ok = env.receive("at-limit", hop=env.cfg.max_hop)
    over = env.receive("over-limit", hop=env.cfg.max_hop + 1)
    assert ok.wake is True and over.wake is False and over.created is True
    assert over.event["status"] == "refused" and over.event["refused_reason"] == "hop_limit"
    run = claim(env)
    assert [e.source_id for e in run.events] == ["at-limit"]
    env.svc.finish(run, SendDecision("quiet", "done"))
    assert claim(env, "w2") is None  # the refused event is not claimable
    assert [e["status"] for e in env.svc.events(ORG_A, AGENT) if e["source_id"] == "over-limit"] == ["refused"]
    assert "event_refused" in log_events(env)


def test_with_the_switch_off_events_are_stored_and_nothing_runs(env):
    env.receive("e1")
    assert env.svc.is_enabled(ORG_A, AGENT) is False  # default OFF
    assert claim(env) is None
    assert [e["status"] for e in env.svc.events(ORG_A, AGENT)] == ["pending"]
    env.enable()
    assert len(claim(env).events) == 1  # the stored event was waiting, not lost


def test_switching_off_stops_new_runs_and_every_change_is_recorded_with_actor_and_reason(env):
    env.enable()
    env.receive("e1")
    env.svc.set_switch(ORG_A, AGENT, False, actor=U1, reason="incident: stop it")
    assert claim(env) is None
    changes = env.svc.switch_history(ORG_A, AGENT)
    assert [(c["actor"], c["reason"], c["detail"]["to"]["enabled"]) for c in changes] == [(U1, "test", True), (U1, "incident: stop it", False)]
    assert changes[1]["detail"]["from"]["enabled"] is True
    assert env.svc.set_switch(ORG_A, AGENT, False, actor=U1, reason="again")["changed"] is False  # no change, no new row
    assert len(env.svc.switch_history(ORG_A, AGENT)) == 2


def test_a_switch_change_needs_a_reason(env):
    with pytest.raises(AgentInboxError) as exc:
        env.svc.set_switch(ORG_A, AGENT, True, actor=U1, reason="  ")
    assert exc.value.code == "motivo_obrigatorio"


@pytest.mark.parametrize("bad", [dict(agent_key="Bad Key"), dict(kind="nope"), dict(hop=-1), dict(source=""), dict(subject_key="")])
def test_receive_validates_its_input(env, bad):
    args = dict(agent_key=AGENT, subject_key=SUBJECT, kind="alert", source="platform", source_id="x", hop=0) | bad
    with pytest.raises(AgentInboxError):
        env.svc.receive(ORG_A, args.pop("agent_key"), args.pop("subject_key"), **args)


# -- runs: batching, one live run, leases, fencing -------------------------------------------------------------------------


def test_all_pending_events_of_an_inbox_become_one_batch_and_other_inboxes_are_separate(env):
    env.enable()
    for i in range(3):
        env.receive(f"a{i}")
    env.receive("b0", subject="customer-2")
    run = claim(env)
    assert [e.source_id for e in run.events] == ["a0", "a1", "a2"] and run.generation == 1
    other = claim(env, "w2")
    assert [e.source_id for e in other.events] == ["b0"] and other.subject_key == "customer-2"
    assert claim(env, "w3") is None


def test_at_most_one_live_run_per_inbox(env):
    env.enable()
    env.receive("e1")
    first = claim(env)
    env.receive("e2")
    assert claim(env, "w2") is None  # the inbox is leased: the new event waits
    assert [r["status"] for r in env.svc.runs(ORG_A, AGENT)] == ["running"] and first.generation == 1


def test_an_event_arriving_mid_run_waits_for_the_next_run_and_is_never_lost(env):
    env.enable()
    env.receive("e1")
    run = claim(env)
    late = env.receive("e2")
    assert late.wake is True
    report = env.svc.finish(run, SendDecision("quiet", "handled e1"))
    assert report.more_pending is True
    assert {e["source_id"]: e["status"] for e in env.svc.events(ORG_A, AGENT)} == {"e1": "done", "e2": "pending"}
    nxt = claim(env, "w2")
    assert [e.source_id for e in nxt.events] == ["e2"] and nxt.generation == 2


def test_two_workers_racing_for_one_inbox_produce_one_run(env):
    env.enable()
    for i in range(3):
        env.receive(f"e{i}")
    start, results = threading.Barrier(8), []

    def worker(n: int) -> None:
        start.wait()
        results.append(env.svc.claim(ORG_A, f"w{n}", agent_key=AGENT))

    threads = [threading.Thread(target=worker, args=(n,)) for n in range(8)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    won = [r for r in results if r is not None]
    assert len(won) == 1 and len(won[0].events) == 3
    assert [r["status"] for r in env.svc.runs(ORG_A, AGENT)] == ["running"]


def test_a_worker_that_dies_mid_run_makes_its_events_claimable_again(env):
    env.enable()
    env.receive("e1")
    dead = claim(env, "dies")
    env.clock.advance(env.cfg.lease_s + 1)
    rescued = claim(env, "rescuer")
    assert rescued is not None and [e.source_id for e in rescued.events] == ["e1"] and rescued.generation == dead.generation + 1
    assert rescued.events[0].attempts == 2
    old = next(r for r in env.svc.runs(ORG_A, AGENT) if r["id"] == dead.run_id)
    assert (old["status"], old["outcome"], old["reason"]) == ("expired", "failed", "lease_expired")
    assert {"run_expired", "events_released"} <= set(log_events(env))


def test_a_stale_worker_waking_late_is_refused_everywhere(env):
    env.enable()
    env.receive("e1")
    stale = claim(env, "slow")
    env.clock.advance(env.cfg.lease_s + 1)
    fresh = claim(env, "fast")
    with pytest.raises(LeaseLost):
        env.svc.heartbeat(stale)
    with pytest.raises(LeaseLost):
        env.svc.finish(stale, SendDecision("send", "late", draft={"text": "x"}))
    with pytest.raises(LeaseLost):
        env.svc.fail(stale, "late")
    assert env.sink.sent == {}  # the stale send never reached the outbox
    assert env.svc.finish(fresh, SendDecision("quiet", "ok")).changed is True


def test_a_lease_that_expired_without_a_reclaim_cannot_finish_either(env):
    env.enable()
    env.receive("e1")
    run = claim(env)
    env.clock.advance(env.cfg.lease_s + 1)
    with pytest.raises(LeaseLost):
        env.svc.finish(run, SendDecision("quiet", "too late"))


def test_a_heartbeat_extends_the_lease(env):
    env.enable()
    env.receive("e1")
    run = claim(env)
    env.clock.advance(env.cfg.lease_s - 10)
    assert env.svc.heartbeat(run) > run.lease_expires_at
    env.clock.advance(20)  # past the ORIGINAL lease, inside the extended one
    assert claim(env, "w2") is None
    assert env.svc.finish(run, SendDecision("quiet", "ok")).changed is True


def test_events_go_dead_visibly_after_the_configured_attempts(make_env):
    env = make_env(max_attempts=2)
    env.enable()
    env.receive("poison")
    for _ in range(2):
        assert claim(env) is not None
        env.clock.advance(env.cfg.lease_s + 1)
    assert claim(env, "w3") is None  # the third claim finds the events dead, not pending
    assert [e["status"] for e in env.svc.events(ORG_A, AGENT)] == ["dead"]
    assert "event_dead" in log_events(env)


def test_the_sweep_marks_exhausted_events_dead_without_anyone_claiming(make_env):
    env = make_env(max_attempts=1)
    env.enable()
    env.receive("poison")
    claim(env)
    env.clock.advance(env.cfg.lease_s + 1)
    assert env.svc.sweep(ORG_A)["expired_runs"] == 1
    assert [e["status"] for e in env.svc.events(ORG_A, AGENT)] == ["dead"]


def test_a_failed_run_returns_its_events_for_a_retry(env):
    env.enable()
    env.receive("e1")
    run = claim(env)
    env.svc.fail(run, "model timeout")
    again = claim(env, "w2")
    assert [e.source_id for e in again.events] == ["e1"] and again.events[0].attempts == 2
    failed = next(r for r in env.svc.runs(ORG_A, AGENT) if r["id"] == run.run_id)
    assert (failed["outcome"], failed["reason"]) == ("failed", "model timeout")


def test_run_next_records_a_raising_handler_as_a_failed_run(env):
    env.enable()
    env.receive("e1")

    def boom(ctx):
        raise ValueError("bad model output")

    report = env.svc.run_next(boom, "w1", org_id=ORG_A)
    assert (report.status, report.outcome, report.reason) == ("failed", "failed", "handler_error:ValueError")
    assert [e["status"] for e in env.svc.events(ORG_A, AGENT)] == ["pending"]
    assert "run_failed" in log_events(env)


def test_a_handler_whose_lease_was_lost_stops_without_recording_a_failure(env):
    env.enable()
    env.receive("e1")

    def slow(ctx):
        env.clock.advance(env.cfg.lease_s + 1)
        assert claim(env, "other") is not None  # a newer generation takes the inbox
        ctx.heartbeat()  # -> LeaseLost: the handler stops here
        raise AssertionError("must not get here")

    report = env.svc.run_next(slow, "w1", org_id=ORG_A)
    assert report.status == "lease_lost"
    statuses = {r["generation"]: r["status"] for r in env.svc.runs(ORG_A, AGENT)}
    assert statuses == {1: "expired", 2: "running"}


# -- outcomes ----------------------------------------------------------------------------------------------------------------


def test_quiet_is_a_normal_success_and_the_default_decider_never_sends(env):
    env.enable()
    env.receive("e1")
    quiet_svc = AgentInboxService(env.svc._s, env.cfg, approvals=env.approvals, sink=env.sink, clock=env.clock)  # no decider injected
    assert isinstance(quiet_svc._decider, QuietSendDecider)
    report = quiet_svc.run_next(env.quiet_handler, "w1", org_id=ORG_A)
    assert (report.status, report.outcome) == ("finished", "quiet") and report.reason
    run = env.svc.runs(ORG_A, AGENT)[0]
    assert (run["status"], run["outcome"]) == ("finished", "quiet") and run["reason"]
    assert [e["status"] for e in env.svc.events(ORG_A, AGENT)] == ["done"]
    assert env.sink.sent == {} and "run_quiet" in log_events(env)


def test_every_finished_run_records_one_outcome_and_a_reason(env):
    env.enable()
    env.receive("e1")
    run = claim(env)
    with pytest.raises(ValueError):  # a decision without a reason cannot even be constructed
        SendDecision("quiet", "  ")
    with pytest.raises(LedgerInvalid):  # and the ledger refuses a blank reason on its own
        env.svc._s.ledger.finish(ORG_A, env.svc._run_row(run, outcome="quiet", reason=" "))


def test_send_hands_the_outbox_one_message_keyed_by_the_run(env):
    env.enable()
    env.receive("e1")
    env.decider._queue.append(SendDecision("send", "customer asked", draft={"text": "hello"}))
    report = env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A)
    key = send_idem_key(report.run.run_id)
    assert report.finish.idem_key == key and report.finish.enqueued is True
    assert list(env.sink.sent) == [f"{ORG_A}:{key}"] and env.sink.sent[f"{ORG_A}:{key}"]["draft"] == {"text": "hello"}
    stored = env.svc.runs(ORG_A, AGENT)[0]
    assert stored["enqueued_at"] is not None and stored["idem_key"] == key
    assert {"run_sent", "send_enqueued"} <= set(log_events(env))


def test_a_repeated_finish_of_the_same_run_cannot_send_twice(env):
    env.enable()
    env.receive("e1")
    run = claim(env)
    decision = SendDecision("send", "customer asked", draft={"text": "hello"})
    first = env.svc.finish(run, decision)
    second = env.svc.finish(run, decision)  # a retry after a lost response
    assert (first.changed, second.changed) == (True, False) and first.idem_key == second.idem_key
    assert len(env.sink.sent) == 1 and env.sink.calls == 1
    assert log_events(env).count("run_sent") == 1
    with pytest.raises(RunAlreadyFinished):  # the same run cannot also be recorded with another outcome
        env.svc.finish(run, SendDecision("quiet", "changed my mind"))


def test_a_send_without_a_draft_is_refused(env):
    env.enable()
    env.receive("e1")
    run = claim(env)
    with pytest.raises(AgentInboxError) as exc:
        env.svc.finish(run, SendDecision("send", "no draft"))
    assert exc.value.code == "rascunho_obrigatorio"


def test_a_send_decision_without_a_sink_fails_the_run_loudly(env):
    env.enable()
    env.receive("e1")
    decider = FakeSendDecider(SendDecision("send", "x", draft={"t": 1}))
    svc = AgentInboxService(env.svc._s, env.cfg, approvals=env.approvals, decider=decider, clock=env.clock)  # no sink
    report = svc.run_next(env.quiet_handler, "w1", org_id=ORG_A)
    assert report.status == "failed" and report.reason == "handler_error:RuntimeError"
    assert [r["outcome"] for r in env.svc.runs(ORG_A, AGENT)] == ["failed"]


def test_a_send_that_could_not_reach_the_outbox_is_found_and_retried_once(env):
    env.enable()
    env.receive("e1")
    env.sink._fail_times = 1
    env.decider._queue.append(SendDecision("send", "x", draft={"text": "hi"}))
    with pytest.raises(RuntimeError):
        env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A)
    assert len(env.svc.pending_sends(ORG_A)) == 1 and env.sink.sent == {}
    assert env.svc.retry_sends(ORG_A) == 1 and len(env.sink.sent) == 1
    assert env.svc.retry_sends(ORG_A) == 0 and env.svc.pending_sends(ORG_A) == []


# -- timers ------------------------------------------------------------------------------------------------------------------


def due_in(env: Env, seconds: float):
    return env.clock.now + timedelta(seconds=seconds)


def test_a_due_timer_becomes_an_inbox_event_keyed_by_timer_and_due_time(env):
    env.enable()
    timer = env.svc.set_timer(ORG_A, AGENT, SUBJECT, "follow up", due_in(env, 60), payload={"why": "no reply"}, actor=U1)
    assert env.svc.fire_due_timers(ORG_A) == []  # not due yet
    env.clock.advance(61)
    [ev] = env.svc.fire_due_timers(ORG_A)
    assert ev["kind"] == "timer" and ev["source_id"].startswith(f"{timer['id']}@") and ev["payload"]["label"] == "follow up"
    assert ev["payload"]["payload"] == {"why": "no reply"}
    run = claim(env)
    assert [e.kind for e in run.events] == ["timer"]
    assert {"timer_set", "timer_fired"} <= set(log_events(env))


def test_two_dispatchers_firing_at_once_produce_one_event(env):
    env.enable()
    for i in range(5):
        env.svc.set_timer(ORG_A, AGENT, f"s{i}", "t", due_in(env, 10))
    env.clock.advance(11)
    start = threading.Barrier(2)

    def dispatcher() -> None:
        start.wait()
        env.svc.fire_due_timers(ORG_A)

    threads = [threading.Thread(target=dispatcher) for _ in range(2)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    events = env.svc.events(ORG_A, AGENT)
    assert len(events) == 5 and len({e["source_id"] for e in events}) == 5
    assert env.svc.fire_due_timers(ORG_A) == []  # a third dispatcher finds nothing


def test_a_timer_missed_during_downtime_fires_once_not_many_times(env):
    env.enable()
    env.svc.set_timer(ORG_A, AGENT, SUBJECT, "daily check", due_in(env, 3600))
    env.clock.advance(days=10)  # the dispatcher was down for ten days
    [ev] = env.svc.fire_due_timers(ORG_A)
    assert env.svc.fire_due_timers(ORG_A) == [] and ev["payload"]["late_by_s"] > 9 * 86_400
    assert len(env.svc.events(ORG_A, AGENT)) == 1


def test_a_cancelled_timer_never_fires(env):
    env.enable()
    timer = env.svc.set_timer(ORG_A, AGENT, SUBJECT, "t", due_in(env, 10))
    assert env.svc.cancel_timer(ORG_A, timer["id"], actor=U1)["changed"] is True
    env.clock.advance(60)
    assert env.svc.fire_due_timers(ORG_A) == [] and env.svc.events(ORG_A, AGENT) == []
    assert env.svc.timers(ORG_A, AGENT, SUBJECT) == [] and "timer_cancelled" in log_events(env)


def test_cancel_after_fire_reports_it_already_fired(env):
    env.enable()
    timer = env.svc.set_timer(ORG_A, AGENT, SUBJECT, "t", due_in(env, 10))
    env.clock.advance(11)
    env.svc.fire_due_timers(ORG_A)
    out = env.svc.cancel_timer(ORG_A, timer["id"], actor=U1)
    assert out["changed"] is False and out["timer"]["status"] == "fired"
    assert len(env.svc.events(ORG_A, AGENT)) == 1


def test_cancel_and_fire_racing_end_in_exactly_one_state(env):
    env.enable()
    timers = [env.svc.set_timer(ORG_A, AGENT, f"s{i}", "t", due_in(env, 10)) for i in range(6)]
    env.clock.advance(11)
    start = threading.Barrier(2)

    def fire() -> None:
        start.wait()
        env.svc.fire_due_timers(ORG_A)

    def cancel() -> None:
        start.wait()
        for t in timers:
            env.svc.cancel_timer(ORG_A, t["id"], actor=U1)

    threads = [threading.Thread(target=fire), threading.Thread(target=cancel)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    for t in timers:
        final = next(x for x in env.svc.timers(ORG_A, AGENT, t["subject_key"], active_only=False) if x["id"] == t["id"])
        fired_events = [e for e in env.svc.events(ORG_A, AGENT, t["subject_key"])]
        assert final["status"] in ("fired", "cancelled")
        assert len(fired_events) == (1 if final["status"] == "fired" else 0)  # a cancelled timer left no event behind


def test_active_timers_per_inbox_are_capped(make_env):
    env = make_env(max_active_timers=2)
    first = env.svc.set_timer(ORG_A, AGENT, SUBJECT, "a", due_in(env, 10))
    env.svc.set_timer(ORG_A, AGENT, SUBJECT, "b", due_in(env, 10))
    with pytest.raises(TimerCapReached):
        env.svc.set_timer(ORG_A, AGENT, SUBJECT, "c", due_in(env, 10))
    env.svc.set_timer(ORG_A, AGENT, "other-subject", "c", due_in(env, 10))  # the cap is per inbox
    env.svc.cancel_timer(ORG_A, first["id"])
    env.svc.set_timer(ORG_A, AGENT, SUBJECT, "c", due_in(env, 10))  # a cancelled timer frees its slot


def test_a_timer_set_inside_a_run_carries_hop_plus_one_so_timer_chains_stop(make_env):
    env = make_env(max_hop=1)
    env.enable()
    env.receive("e0", hop=1)

    def reschedule(ctx):
        ctx.set_timer("again", ctx.run.lease_expires_at.replace(year=2027))
        return HandlerResult(text="set a follow-up")

    env.svc.run_next(reschedule, "w1", org_id=ORG_A)
    env.clock.advance(days=400)
    [ev] = env.svc.fire_due_timers(ORG_A)
    assert ev["hop"] == 2 and ev["status"] == "refused" and ev["refused_reason"] == "hop_limit"
    assert claim(env, "w2") is None


# -- approvals ---------------------------------------------------------------------------------------------------------------


def ask_for_approval(env: Env, *, ttl: int | None = None):
    env.enable()
    env.receive("e1")
    env.decider._queue.append(SendDecision("needs_approval", "owner must OK a price change", draft={"text": "new price"},
                                           summary={"about": "price change"}, approval_ttl_s=ttl))
    return env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A)


def test_needs_approval_stores_what_it_was_about_with_an_expiry_and_ends_the_run(env):
    report = ask_for_approval(env, ttl=3600)
    approval = report.finish.approval
    assert report.outcome == "needs_approval" and approval["status"] == "pending" and approval["summary"] == {"about": "price change"}
    assert approval["draft"] == {"text": "new price"}
    assert env.svc.runs(ORG_A, AGENT)[0]["outcome"] == "needs_approval" and env.sink.sent == {}
    assert env.svc.pending_approvals(ORG_A, AGENT)[0]["id"] == approval["id"]
    assert env.approvals.state(ORG_A, "agent_inbox", approval["id"]).status == "pending"  # filed in the approvals organ
    assert claim(env, "w2") is None  # the run ended; nothing is waiting to run


def test_an_approval_in_time_comes_back_as_an_event_that_starts_a_new_run_which_may_send(env):
    approval = ask_for_approval(env).finish.approval
    env.clock.advance(600)
    result = env.svc.decide_approval(ORG_A, approval["id"], approve=True, actor_id=U1)
    assert result.accepted and result.event["kind"] == "approval" and result.event["hop"] == approval["hop"]
    assert env.approvals.is_approved(ORG_A, "agent_inbox", approval["id"]) is True
    env.decider._queue.append(SendDecision("send", "approved by the owner", draft={"text": "new price"}))
    report = env.svc.run_next(env.quiet_handler, "w2", org_id=ORG_A)
    assert report.outcome == "send" and report.run.events[0].payload["decision"] == "approved"
    assert len(env.sink.sent) == 1


def test_a_rejection_needs_a_reason_and_a_run_cannot_send_on_a_rejected_decision(env):
    approval = ask_for_approval(env).finish.approval
    with pytest.raises(AgentInboxError):
        env.svc.decide_approval(ORG_A, approval["id"], approve=False)
    env.svc.decide_approval(ORG_A, approval["id"], approve=False, actor_id=U1, reason="wrong price")
    assert env.approvals.state(ORG_A, "agent_inbox", approval["id"]).status == "rejected"
    run = claim(env, "w2")
    assert run.events[0].payload["decision"] == "rejected"
    with pytest.raises(SendNotAllowed):  # even a decider that insists cannot send on a rejection
        env.svc.finish(run, SendDecision("send", "insist", draft={"text": "x"}))
    assert env.sink.sent == {}


def test_a_late_decision_is_ignored_and_never_sends(env):
    approval = ask_for_approval(env, ttl=3600).finish.approval
    env.clock.advance(3601)
    result = env.svc.decide_approval(ORG_A, approval["id"], approve=True, actor_id=U1)
    assert (result.accepted, result.status, result.reason) == (False, "expired", "expired") and result.event is None
    assert claim(env, "w2") is None and env.sink.sent == {}  # no event, so no run, so no send
    assert env.approvals.is_approved(ORG_A, "agent_inbox", approval["id"]) is False
    assert {"approval_expired", "approval_late_ignored"} <= set(log_events(env))


def test_an_approval_that_expired_by_sweep_cannot_be_decided_later(env):
    approval = ask_for_approval(env, ttl=60).finish.approval
    env.clock.advance(120)
    assert env.svc.sweep(ORG_A)["expired_approvals"] == 1
    result = env.svc.decide_approval(ORG_A, approval["id"], approve=True, actor_id=U1)
    assert result.accepted is False and env.svc.events(ORG_A, AGENT, status="pending") == []
    assert env.svc.pending_approvals(ORG_A) == []


def test_a_repeated_decision_changes_nothing(env):
    approval = ask_for_approval(env).finish.approval
    first = env.svc.decide_approval(ORG_A, approval["id"], approve=True, actor_id=U1)
    again = env.svc.decide_approval(ORG_A, approval["id"], approve=False, actor_id=U1, reason="changed my mind")
    assert first.accepted and not again.accepted and again.reason == "already_decided"
    assert len(env.svc.events(ORG_A, AGENT, status="pending")) == 1  # one approval event, still the approved one
    assert env.approvals.state(ORG_A, "agent_inbox", approval["id"]).status == "approved"


def test_a_forged_approval_event_cannot_unlock_a_send(env):
    env.enable()
    env.svc.receive(ORG_A, AGENT, SUBJECT, kind="approval", source="approval", source_id="forged",
                    payload={"approval_id": "00000000-0000-4000-8000-000000000000", "decision": "approved"})
    run = claim(env)
    with pytest.raises(SendNotAllowed):
        env.svc.finish(run, SendDecision("send", "trust me", draft={"text": "x"}))
    assert env.sink.sent == {}


# -- caps --------------------------------------------------------------------------------------------------------------------


def test_the_daily_run_cap_holds_events_until_the_next_day(make_env):
    env = make_env(daily_run_cap=2)
    env.enable()
    for i in range(2):
        env.receive(f"e{i}")
        assert env.svc.run_next(env.quiet_handler, f"w{i}", org_id=ORG_A) is not None
    env.receive("e2")
    assert claim(env, "w9") is None  # the third wake is over the cap
    assert [e["status"] for e in env.svc.events(ORG_A, AGENT)] == ["done", "done", "pending"]
    assert claim(env, "w9") is None and log_events(env).count("daily_cap_reached") == 1  # recorded once, not per attempt
    env.clock.advance(hours=13)  # past midnight UTC
    assert [e.source_id for e in claim(env, "w10").events] == ["e2"]


def test_the_switch_can_set_its_own_cap(env):
    env.enable(daily_cap=1)
    env.receive("e1")
    env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A)
    env.receive("e2")
    assert claim(env, "w2") is None


# -- tenancy -----------------------------------------------------------------------------------------------------------------


def test_an_org_cannot_claim_or_touch_another_orgs_inbox(env):
    env.enable(ORG_A)
    env.enable(ORG_B)
    env.receive("a1", org=ORG_A)
    assert env.svc.claim(ORG_B, "w-b", agent_key=AGENT) is None  # org B has nothing, A's event is invisible to it
    assert env.svc.events(ORG_B, AGENT) == []
    run_a = env.svc.claim(ORG_A, "w-a", agent_key=AGENT)
    assert run_a.org_id == ORG_A
    with pytest.raises(RunNotFound):  # B cannot finish, fail or heartbeat A's run
        env.svc.finish(replace(run_a, org_id=ORG_B), SendDecision("quiet", "x"))
    with pytest.raises(RunNotFound):
        env.svc.heartbeat(replace(run_a, org_id=ORG_B))
    timer = env.svc.set_timer(ORG_A, AGENT, SUBJECT, "t", due_in(env, 5))
    with pytest.raises(TimerNotFound):
        env.svc.cancel_timer(ORG_B, timer["id"])
    env.clock.advance(10)
    assert env.svc.fire_due_timers(ORG_B) == [] and len(env.svc.fire_due_timers(ORG_A)) == 1


def test_an_org_cannot_decide_another_orgs_approval(env):
    approval = ask_for_approval(env).finish.approval
    with pytest.raises(ApprovalNotFound):
        env.svc.decide_approval(ORG_B, approval["id"], approve=True, actor_id=U1)
    assert env.svc.pending_approvals(ORG_B) == [] and len(env.svc.pending_approvals(ORG_A)) == 1


def test_a_cross_org_worker_serves_each_org_its_own_events_and_its_own_switch(env):
    env.enable(ORG_A)  # org B never enabled the agent
    env.receive("a1", org=ORG_A)
    env.receive("b1", org=ORG_B)
    run = env.svc.claim(None, "any-worker", agent_key=AGENT)
    assert run.org_id == ORG_A and [e.source_id for e in run.events] == ["a1"]
    env.svc.finish(run, SendDecision("quiet", "ok"))
    assert env.svc.claim(None, "any-worker", agent_key=AGENT) is None  # B's event waits for B's switch
    assert [e["status"] for e in env.svc.events(ORG_B, AGENT)] == ["pending"]
