"""Stage 2, part 2a (each test fails before its change; Fake, Real shim and the real SQL).

P5  a timer set at the hop limit is refused when it is set (loud), not stored to fire refused later; a batch holding a human
    message (hop 0) starts a new chain: its hop is 0.
P6  setting the same timer twice is one timer; a run sets and cancels timers only under its own run and generation, and only
    within its own inbox.
P11 the same (agent, source, source_id) on another subject is a conflict, never a silently dropped event.
P12 the hop and the correlation id travel through the timer, the approval event and the sink.
"""
from __future__ import annotations

from datetime import timedelta

import pytest

from noctusai_lib.domain.agent_inbox import AgentInboxError, HandlerResult, LeaseLost, SendDecision, TimerNotFound

from .conftest import AGENT, ORG_A, SUBJECT, U1, Env
from .test_review_findings import claim


def due_in(env: Env, seconds: float):
    return env.clock.now + timedelta(seconds=seconds)


# -- P11 ----------------------------------------------------------------------------------------------------------------------


def test_p11_the_same_source_id_on_another_subject_is_a_conflict_not_a_silent_repeat(env):
    env.enable()
    env.receive("dup", subject="s1")
    with pytest.raises(AgentInboxError) as err:
        env.receive("dup", subject="s2")
    assert err.value.code == "origem_em_conflito"
    assert env.svc.events(ORG_A, AGENT, "s2") == []
    again = env.receive("dup", subject="s1")  # a true repeat is still idempotent
    assert again.created is False and len(env.svc.events(ORG_A, AGENT)) == 1


# -- P12 ----------------------------------------------------------------------------------------------------------------------


def test_p12_hop_and_correlation_travel_through_timer_and_sink(env):
    env.enable()
    env.clock.advance(1)
    env.svc.receive(ORG_A, AGENT, SUBJECT, kind="alert", source="platform", source_id="a1", hop=1, correlation_id="corr-1")
    run = claim(env)
    assert run.correlation_id == "corr-1" and run.hop == 1
    timer = env.svc.set_timer(ORG_A, AGENT, SUBJECT, "later", due_in(env, 10), from_run=run)
    assert timer["hop"] == 2 and timer["correlation_id"] == "corr-1"
    env.svc.finish(run, SendDecision("send", "go", draft={"text": "hi"}))
    (sent,) = env.sink.sent.values()
    assert sent["hop"] == 1 and set(sent) == {"agent_key", "run_id", "hop"}  # the outbox holds a reference only
    assert env.svc.resolve_send(ORG_A, sent["run_id"]).correlation_id == "corr-1"  # the content is resolved at delivery
    env.clock.advance(11)
    [fired] = env.svc.fire_due_timers(ORG_A)
    assert fired["hop"] == 2 and fired["correlation_id"] == "corr-1"


def test_p12_the_approval_event_carries_hop_and_correlation(env):
    env.enable()
    env.clock.advance(1)
    env.svc.receive(ORG_A, AGENT, SUBJECT, kind="alert", source="platform", source_id="a1", hop=2, correlation_id="corr-2")
    run = claim(env)
    approval = env.svc.finish(run, SendDecision("needs_approval", "ask", draft={"text": "x"})).approval
    env.clock.advance(5)
    result = env.svc.decide_approval(ORG_A, approval["id"], approve=True, actor_id=U1)
    assert result.event["hop"] == 2 and result.event["correlation_id"] == "corr-2"


# -- P5 -----------------------------------------------------------------------------------------------------------------------


def test_p5_a_timer_at_the_hop_limit_is_refused_when_it_is_set(make_env):
    env = make_env(max_hop=1)
    env.enable()
    env.clock.advance(1)
    env.svc.receive(ORG_A, AGENT, SUBJECT, kind="alert", source="platform", source_id="a1", hop=1)
    run = claim(env)
    with pytest.raises(AgentInboxError) as err:
        env.svc.set_timer(ORG_A, AGENT, SUBJECT, "too deep", due_in(env, 10), from_run=run)
    assert err.value.code == "limite_de_saltos"
    assert env.svc.timers(ORG_A, AGENT, SUBJECT, active_only=False) == []


def test_p5_a_batch_with_a_human_message_starts_a_new_chain(env):
    env.enable()
    env.clock.advance(1)
    env.svc.receive(ORG_A, AGENT, SUBJECT, kind="alert", source="platform", source_id="a1", hop=3)
    env.receive("m1", kind="message", source="whatsapp", hop=0)
    run = claim(env)
    assert len(run.events) == 2 and run.hop == 0
    env.svc.finish(run, SendDecision("quiet", "ok"))
    env.clock.advance(1)
    env.svc.receive(ORG_A, AGENT, SUBJECT, kind="alert", source="platform", source_id="a2", hop=3)
    assert claim(env, "w2").hop == 3  # no human message in this batch: the chain goes on


# -- P6 -----------------------------------------------------------------------------------------------------------------------


def test_p6_setting_the_same_timer_twice_is_one_timer(env):
    env.enable()
    due = due_in(env, 60)
    first = env.svc.set_timer(ORG_A, AGENT, SUBJECT, "remind", due)
    second = env.svc.set_timer(ORG_A, AGENT, SUBJECT, "remind", due)
    assert first["id"] == second["id"] and len(env.svc.timers(ORG_A, AGENT, SUBJECT)) == 1
    assert [e["event"] for e in env.svc.history(ORG_A, AGENT) if e["event"] == "timer_set"] == ["timer_set"]


def test_p6_a_stale_run_cannot_set_or_cancel_timers(make_env):
    env = make_env(lease_s=60)
    env.enable()
    env.receive("e1")
    old = claim(env)
    timer = env.svc.set_timer(ORG_A, AGENT, SUBJECT, "mine", due_in(env, 600), from_run=old)
    env.clock.advance(120)
    env.svc.sweep(ORG_A)
    new = claim(env, "w2")
    assert new.generation > old.generation
    with pytest.raises(LeaseLost):
        env.svc.set_timer(ORG_A, AGENT, SUBJECT, "stale", due_in(env, 600), from_run=old)
    with pytest.raises(LeaseLost):
        env.svc.cancel_timer(ORG_A, timer["id"], from_run=old)
    assert env.svc.cancel_timer(ORG_A, timer["id"], from_run=new)["changed"] is True


def test_p6_a_run_cancels_only_timers_of_its_own_inbox(env):
    env.enable()
    other = env.svc.set_timer(ORG_A, AGENT, "other-subject", "theirs", due_in(env, 600))
    env.receive("e1")
    run = claim(env)
    with pytest.raises(TimerNotFound):
        env.svc.cancel_timer(ORG_A, other["id"], from_run=run)
    assert env.svc.timers(ORG_A, AGENT, "other-subject")[0]["status"] == "active"
