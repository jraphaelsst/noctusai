"""Stage 2 review round: limits that hold under real use (defaults, reads, requeue age, timers keyed on their cause, size bounds at
finish, a fair send retry, one cap under concurrency, batch bytes, mirror healing, the DB clock inside a run, `tick`)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest

from noctusai_lib.domain.agent_inbox import AgentInboxConfig, AgentInboxError, HandlerResult, LeaseLost, SendDecision
from noctusai_lib.domain.agent_inbox.types import APPROVAL_SUBJECT_KIND

from .conftest import AGENT, ORG_A, ORG_B, SUBJECT, U1, Env, build_env
from .test_review_findings import claim


def boom(ctx) -> HandlerResult:
    raise RuntimeError("handler broke")


def _ts(v):
    from noctusai_lib.domain.agent_inbox.store import parse_ts
    return parse_ts(v)


def _real_clock_env(kind: str, **cfg):
    env = build_env(mode=kind, lease_clock="db", retry_backoff_s=0.0, **cfg)
    env.clock.now = datetime.now(timezone.utc)
    return env


def _close(env: Env) -> None:
    if env.pg is not None:
        env.pg.close()


# -- A1 / defaults -----------------------------------------------------------------------------------------------------------


def test_a1_the_defaults_survive_a_real_outage():
    c = AgentInboxConfig(schema="x")
    assert (c.max_attempts, c.retry_backoff_s, c.retry_max_backoff_s) == (6, 60.0, 3600.0)
    assert (c.max_batch_events, c.max_event_age_s, c.max_batch_bytes) == (10, 86_400, 262_144)


# -- L3 ----------------------------------------------------------------------------------------------------------------------


def test_l3_a_requeued_event_is_judged_by_its_requeue_not_by_its_first_arrival(make_env):
    env = make_env(max_event_age_s=3600)
    env.enable()
    env.receive("old")
    env.clock.advance(7200)
    env.receive("fresh")
    run = claim(env, "w1")
    assert [e.source_id for e in run.events] == ["fresh"]  # `old` went dead as too old
    env.svc.finish(run, SendDecision("quiet", "ok"))
    assert [d["source_id"] for d in env.svc.dead_events(ORG_A)] == ["old"]
    env.clock.advance(60)
    env.svc.requeue_dead(ORG_A, [env.svc.dead_events(ORG_A)[0]["id"]], actor=U1, reason="owner wants it handled")
    again = claim(env, "w2")
    assert again is not None and [e.source_id for e in again.events] == ["old"]
    assert env.svc.dead_events(ORG_A) == []


# -- L4 ----------------------------------------------------------------------------------------------------------------------


def test_l4_reads_show_the_newest_rows_still_oldest_first(make_env):
    env = make_env(read_limit=2, max_read_limit=5)
    env.enable()
    for i in range(4):
        env.receive(f"e{i}")
    assert [e["source_id"] for e in env.svc.events(ORG_A, AGENT)] == ["e2", "e3"]  # the latest window, in order
    for n in range(3):
        env.svc.run_next(env.quiet_handler, f"w{n}", org_id=ORG_A)
    assert env.svc.runs(ORG_A, AGENT)[-1]["worker_id"] == "w0"  # the single run took the whole batch; the latest row is there


def test_l4_switch_history_filters_in_the_query_so_a_later_change_is_never_cut_off(make_env):
    env = make_env(read_limit=3, max_read_limit=5)
    env.svc.set_switch(ORG_A, AGENT, True, actor=U1, reason="first", send_mode="auto")
    for i in range(4):
        env.receive(f"e{i}")
        env.svc.run_next(env.quiet_handler, f"w{i}", org_id=ORG_A)
    env.svc.set_switch(ORG_A, AGENT, False, actor=U1, reason="second")
    assert [h["reason"] for h in env.svc.switch_history(ORG_A, AGENT)] == ["first", "second"]


def test_a2_a_last_attempt_event_is_never_starved_one_fresh_batch_at_most_passes_it_over(make_env):
    env = make_env(max_attempts=2)
    env.enable()
    env.receive("poison")
    assert env.svc.run_next(boom, "w1", org_id=ORG_A).status == "failed"  # its last attempt is next
    env.receive("fresh-1")
    first = claim(env, "w2")
    assert [e.source_id for e in first.events] == ["fresh-1"]  # direction 1: fresh events do not wait behind it
    env.receive("fresh-2")  # more fresh work arrives while the first batch runs
    env.svc.finish(first, SendDecision("quiet", "ok"))
    second = claim(env, "w3")
    assert [e.source_id for e in second.events] == ["poison"]  # direction 2: it runs alone NOW, not after the stream dries up
    env.svc.finish(second, SendDecision("quiet", "handled"))
    assert env.svc.dead_events(ORG_A) == []
    assert [e.source_id for e in claim(env, "w4").events] == ["fresh-2"]


# -- A2 / A3 -----------------------------------------------------------------------------------------------------------------


def test_a3_a_retried_run_that_sets_the_same_follow_up_again_adds_no_second_timer(make_env):
    env = make_env(max_attempts=5)
    env.enable()
    env.receive("e1")

    def sets_then_breaks(ctx):
        ctx.set_timer("follow-up", env.clock.now + timedelta(hours=1))  # "now + 1 h" differs on every attempt
        raise RuntimeError("broke after setting it")

    assert env.svc.run_next(sets_then_breaks, "w1", org_id=ORG_A).status == "failed"
    env.clock.advance(30)
    assert env.svc.run_next(sets_then_breaks, "w2", org_id=ORG_A).status == "failed"
    assert len(env.svc.timers(ORG_A, AGENT, SUBJECT)) == 1


# -- A4 ----------------------------------------------------------------------------------------------------------------------


def test_a4_draft_and_summary_are_bounded_at_finish_so_the_decision_event_can_never_fail_on_size(make_env):
    env = make_env(max_payload_bytes=400)
    env.enable()
    env.receive("e1")
    run = claim(env)
    for decision in (SendDecision("send", "x", draft={"text": "x" * 300}),
                     SendDecision("needs_approval", "x", draft={"text": "x" * 300}, summary={"a": 1}),
                     SendDecision("needs_approval", "x", draft={"text": "ok"}, summary={"a": "y" * 300})):
        with pytest.raises(AgentInboxError) as e:
            env.svc.finish(run, decision)
        assert e.value.code == "carga_grande_demais"
    assert env.svc.finish(run, SendDecision("quiet", "fine")).run["outcome"] == "quiet"  # nothing was half-written


def test_a4_a_decision_reason_and_a_timer_label_are_bounded_in_the_database_too(env):
    env.enable(send_mode="approval")
    env.receive("e1")
    env.decider._queue.append(SendDecision("needs_approval", "ok?", draft={"text": "t"}, summary={"a": 1}, approval_ttl_s=3600))
    approval = env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A).finish.approval
    with pytest.raises(AgentInboxError):
        env.svc.decide_approval(ORG_A, approval["id"], approve=False, actor_id=U1, reason="r" * 3000)
    with pytest.raises(AgentInboxError):  # the ledger itself refuses it, not only the service
        env.svc._s.ledger.approval_decide(ORG_A, {"approval_id": approval["id"], "decision": "rejected", "actor": U1,
                                                  "reason": "r" * 3000, "now": env.clock.now.isoformat()})
    with pytest.raises(AgentInboxError) as e:
        env.svc.set_timer(ORG_A, AGENT, SUBJECT, "L" * 300, env.clock.now + timedelta(hours=1))
    assert e.value.status_code == 422


def test_a4_an_oversized_decision_on_the_run_path_fails_the_run_without_burning_retries(make_env):
    env = make_env(max_payload_bytes=400, max_attempts=6)
    env.enable(send_mode="approval")
    env.receive("e1")
    env.decider._queue.append(SendDecision("needs_approval", "ok?", draft={"text": "x" * 300}, summary={"a": 1}, approval_ttl_s=3600))
    report = env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A)
    assert (report.status, report.reason) == ("failed", "finish_error:PayloadTooLarge")
    assert env.svc.pending_approvals(ORG_A) == [] and env.sink.sent == {}  # nothing oversized was stored, no approval exists
    assert [e["source_id"] for e in env.svc.dead_events(ORG_A)] == ["e1"]  # visible and requeueable, not retried six times
    assert env.svc.runs(ORG_A, AGENT)[-1]["reason"] == "finish_error:PayloadTooLarge"


def test_an_approval_event_never_joins_a_batch_on_the_last_attempt_or_passed_over_paths(make_env):
    env = make_env(max_attempts=2)
    env.enable()
    env.receive("a")
    env.decider._queue.append(SendDecision("needs_approval", "ok?", draft={"text": "t"}, summary={"a": 1}, approval_ttl_s=3600))
    approval = env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A).finish.approval
    env.receive("poison")
    assert env.svc.run_next(boom, "w2", org_id=ORG_A).status == "failed"  # `poison` is on its last attempt
    env.receive("fresh")
    env.svc.decide_approval(ORG_A, approval["id"], approve=True, actor_id=U1)  # an approval event is now pending beside both
    batches = []
    for n in range(3):
        run = claim(env, f"c{n}")
        batches.append([(e.kind, e.source_id) for e in run.events])
        env.svc.finish(run, SendDecision("quiet", "ok"))
    assert batches[0] == [("approval", approval["id"])]  # alone, first
    assert [b for b in batches[1:] if any(k == "approval" for k, _ in b)] == []
    assert batches[1:] == [[("alert", "fresh")], [("alert", "poison")]]


# -- A5 ----------------------------------------------------------------------------------------------------------------------


def test_a5_one_orgs_held_sends_cannot_starve_another_orgs_send(make_env):
    env = make_env()
    for org in (ORG_A, ORG_B):
        env.enable(org)
    for n in range(3):
        _pending(env, ORG_A, f"a{n}", subject=f"s{n}")
    _pending(env, ORG_B, "b0")
    env.svc.set_switch(ORG_A, AGENT, True, actor=U1, reason="hold", send_mode="quiet")  # A's sends are now held
    assert env.svc.retry_sends(limit=2) == 1  # the two-row window still reaches B's send
    assert env.svc.pending_sends(ORG_B) == [] and len(env.svc.pending_sends(ORG_A)) == 3


def _pending(env: Env, org: str, source_id: str, *, subject: str = SUBJECT) -> None:
    env.clock.advance(1)
    env.svc.receive(org, AGENT, subject, kind="alert", source="platform", source_id=source_id, payload={"n": 1})
    env.decider._queue.append(SendDecision("send", "x", draft={"text": f"hi {source_id}"}))
    with patch.object(env.sink, "enqueue", side_effect=RuntimeError("sink down")):
        env.svc.run_next(env.quiet_handler, "w", org_id=org)


# -- A7 ----------------------------------------------------------------------------------------------------------------------


def test_a7_a_batch_stops_at_the_byte_budget_but_always_takes_one_event(make_env):
    env = make_env(max_batch_bytes=1000)
    env.enable()
    for i in range(4):
        env.receive(f"e{i}", payload={"b": "x" * 500})
    assert [e.source_id for e in claim(env, "w1").events] == ["e0", "e1"]


def test_a7_one_event_larger_than_the_budget_still_runs(make_env):
    env = make_env(max_batch_bytes=100)
    env.enable()
    env.receive("big", payload={"b": "x" * 500})
    assert [e.source_id for e in claim(env).events] == ["big"]


# -- A8 ----------------------------------------------------------------------------------------------------------------------


def _expired_approval(env: Env) -> dict:
    env.enable(send_mode="approval")
    env.receive("e1")
    env.decider._queue.append(SendDecision("needs_approval", "ok?", draft={"text": "t"}, summary={"a": 1}, approval_ttl_s=60))
    approval = env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A).finish.approval
    env.clock.advance(120)
    return approval


def test_a8_a_mirror_that_cannot_be_closed_never_breaks_the_sweep_and_is_closed_on_a_later_one(env):
    approval = _expired_approval(env)
    with patch.object(env.approvals, "reject", side_effect=RuntimeError("approvals organ down")):
        out = env.svc.sweep(ORG_A)  # must not raise
        assert out["expired_approvals"] == 1
        assert env.approvals.state(ORG_A, APPROVAL_SUBJECT_KIND, approval["id"]).status == "pending"
    env.svc.sweep(ORG_A)  # a later sweep heals it
    assert env.approvals.state(ORG_A, APPROVAL_SUBJECT_KIND, approval["id"]).status == "rejected"


def test_a8_a_late_decision_also_closes_the_mirror(env):
    approval = _expired_approval(env)
    out = env.svc.decide_approval(ORG_A, approval["id"], approve=True, actor_id=U1)
    assert out.accepted is False
    assert env.approvals.state(ORG_A, APPROVAL_SUBJECT_KIND, approval["id"]).status == "rejected"


# -- actor checks, each alone ------------------------------------------------------------------------------------------------


def test_a_blank_actor_is_refused_by_the_service_alone(env):
    approval = _expired_approval(env)
    env.clock.advance(-120)
    with pytest.raises(AgentInboxError):
        env.svc.decide_approval(ORG_A, approval["id"], approve=True, actor_id="   ")
    assert env.svc.pending_approvals(ORG_A)[0]["status"] == "pending"


def test_a_missing_actor_is_refused_by_the_ledger_alone(env):
    approval = _expired_approval(env)
    env.clock.advance(-120)
    with pytest.raises(AgentInboxError):
        env.svc._s.ledger.approval_decide(ORG_A, {"approval_id": approval["id"], "decision": "approved", "now": env.clock.now.isoformat()})
    assert env.svc.pending_approvals(ORG_A)[0]["status"] == "pending"


# -- retry cells -------------------------------------------------------------------------------------------------------------


def test_a_run_whose_lease_expired_gives_its_events_the_backoff_too(make_env):
    env = make_env(retry_backoff_s=60.0, retry_max_backoff_s=60.0, retry_jitter=False, max_attempts=5)
    env.enable()
    env.receive("e1")
    assert claim(env, "w1") is not None
    env.clock.advance(env.cfg.lease_s + 1)
    assert env.svc.sweep(ORG_A)["expired_runs"] == 1
    assert claim(env, "w2") is None  # backing off
    env.clock.advance(61)
    assert [e.source_id for e in claim(env, "w3").events] == ["e1"]


def test_the_jitter_spreads_the_retries_inside_the_ceiling(make_env):
    env = make_env(retry_backoff_s=100.0, retry_max_backoff_s=100.0, retry_jitter=True, max_attempts=5)
    env.enable()
    for i in range(8):
        env.clock.advance(1)
        env.svc.receive(ORG_A, AGENT, f"s{i}", kind="alert", source="platform", source_id=f"e{i}")
    for i in range(8):  # the clock stands still: a failed event is in backoff, so each run takes the next inbox
        assert env.svc.run_next(boom, f"w{i}", org_id=ORG_A).status == "failed"
    delays = [(_ts(e["retry_at"]) - env.clock.now).total_seconds() for e in env.svc.events(ORG_A, AGENT, status="pending")]
    assert len(delays) == 8 and all(d <= 100 for d in delays)
    assert len({round(d, 2) for d in delays}) > 1


def test_a_backing_off_event_does_not_hold_back_a_fresh_one(make_env):
    env = make_env(retry_backoff_s=60.0, retry_max_backoff_s=60.0, retry_jitter=False, max_attempts=5)
    env.enable()
    env.receive("slow")
    assert env.svc.run_next(boom, "w1", org_id=ORG_A).status == "failed"
    env.receive("fresh")
    run = claim(env, "w2")
    assert [e.source_id for e in run.events] == ["fresh"]
    env.svc.finish(run, SendDecision("quiet", "ok"))
    env.clock.advance(61)
    assert [e.source_id for e in claim(env, "w3").events] == ["slow"]


# -- A6: one agent cap under two sessions is in test_concurrency.py ---------------------------------------------------------


# -- A9 ----------------------------------------------------------------------------------------------------------------------


def test_a9_timers_set_and_cancelled_inside_a_run_judge_the_lease_on_the_db_clock(kind):
    env = _real_clock_env(kind)
    try:
        env.enable()
        env.receive("e1")
        run = claim(env)
        env.clock.advance(3600)  # the host clock is an hour ahead of the database's: the 300 s lease still stands on the DB's
        timer = env.svc.set_timer(ORG_A, AGENT, SUBJECT, "t", env.clock.now + timedelta(hours=2), from_run=run)
        assert env.svc.cancel_timer(ORG_A, timer["id"], from_run=run)["changed"] is True
    finally:
        _close(env)


def test_a9_an_approval_is_in_time_at_send_on_the_db_clock(kind):
    env = _real_clock_env(kind)
    try:
        env.enable(send_mode="approval")
        env.receive("e1")
        env.decider._queue.append(SendDecision("needs_approval", "ok?", draft={"text": "t"}, summary={"a": 1}, approval_ttl_s=3600))
        approval = env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A).finish.approval
        env.svc.decide_approval(ORG_A, approval["id"], approve=True, actor_id=U1)
        env.clock.advance(7200)  # the host clock says the hour is up; the database's says it is not
        env.decider._queue.append(SendDecision("send", "go", draft={"text": "t"}))
        report = env.svc.run_next(env.quiet_handler, "w2", org_id=ORG_A)
        assert report.outcome == "send"
        assert env.svc.pending_sends(ORG_A) == [] and len(env.sink.sent) == 1  # handed to the sink, not held on the host's reading
    finally:
        _close(env)


# -- A10: tick ---------------------------------------------------------------------------------------------------------------


def test_a10_tick_does_the_whole_pass_in_order_and_honours_max_runs(make_env):
    env = make_env()
    env.enable()
    _pending(env, ORG_A, "stuck-send", subject="s-send")  # a send the sink missed
    env.svc.set_timer(ORG_A, AGENT, "s-timer", "remind", env.clock.now + timedelta(seconds=5))
    env.receive("plain", payload={"n": 2})  # SUBJECT
    env.clock.advance(10)
    report = env.svc.tick(env.quiet_handler, "w1", org_id=ORG_A)
    assert (report.timers_fired, report.sends_enqueued, report.sends_expired) == (1, 1, 0)
    assert len(report.runs) == 2 and report.sweep["expired_runs"] == 0
    assert env.svc.pending_sends(ORG_A) == []
    env.receive("again", payload={"n": 3})
    env.svc.receive(ORG_A, AGENT, "s-other", kind="alert", source="platform", source_id="o", payload={})
    assert len(env.svc.tick(env.quiet_handler, "w2", org_id=ORG_A, max_runs=1).runs) == 1
