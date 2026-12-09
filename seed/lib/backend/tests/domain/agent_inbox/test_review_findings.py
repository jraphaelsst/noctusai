"""Review findings, each with a test that fails before its fix (Fake, Real shim and the real SQL).

B1 the switch is read at finish(send) and at the hand-off to the outbox; B2 an approval is bound to what was approved (the
inbox, the time, the stored draft) and `receive` refuses the internal kinds and sources; B3 an empty org id is never "any org";
P1 the send mode per (org, agent): quiet | approval | auto, default quiet.
"""
from __future__ import annotations

import pytest

from noctusai_lib.domain.agent_inbox import AgentInboxError, SendDecision, SendNotAllowed

from .conftest import AGENT, ORG_A, ORG_B, SUBJECT, U1, Env


def claim(env: Env, worker: str = "w1", org: str | None = ORG_A):
    return env.svc.claim(org, worker, agent_key=AGENT)


def approved_run(env: Env, *, ttl: int = 3600, draft: dict | None = None, mode: str = "auto"):
    """A needs_approval run, decided `approved` in time, and the new run (batch = the approval event) claimed."""
    env.enable(send_mode=mode)
    env.receive("e1")
    env.decider._queue.append(SendDecision("needs_approval", "owner must OK", draft=draft or {"text": "approved text"},
                                           summary={"about": "x"}, approval_ttl_s=ttl))
    approval = env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A).finish.approval
    env.clock.advance(60)
    env.svc.decide_approval(ORG_A, approval["id"], approve=True, actor_id=U1)
    return approval, claim(env, "w2")


# -- B1 -----------------------------------------------------------------------------------------------------------------------


def test_b1_a_switch_turned_off_mid_run_refuses_the_send(env):
    env.enable()
    env.receive("e1")
    run = claim(env)
    env.svc.set_switch(ORG_A, AGENT, False, actor=U1, reason="incident")
    with pytest.raises(SendNotAllowed):
        env.svc.finish(run, SendDecision("send", "late", draft={"text": "x"}))
    assert env.sink.sent == {} and env.svc.runs(ORG_A, AGENT)[0]["status"] == "running"
    assert env.svc.finish(run, SendDecision("quiet", "stood down")).changed is True  # the run can still end quietly


def test_b1_retry_sends_does_not_send_while_the_switch_is_off(env):
    env.enable()
    env.receive("e1")
    env.sink._fail_times = 1
    env.decider._queue.append(SendDecision("send", "x", draft={"text": "hi"}))
    assert env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A).finish.enqueued is False
    env.svc.set_switch(ORG_A, AGENT, False, actor=U1, reason="incident")
    assert env.svc.retry_sends(ORG_A) == 0 and env.sink.sent == {}
    assert len(env.svc.pending_sends(ORG_A)) == 1  # kept, not lost
    env.svc.set_switch(ORG_A, AGENT, True, actor=U1, reason="back on")
    assert env.svc.retry_sends(ORG_A) == 1 and len(env.sink.sent) == 1


# -- B2 -----------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("bad", [dict(kind="approval"), dict(kind="timer"), dict(source="approval"), dict(source="timer")])
def test_b2_receive_refuses_the_internal_kinds_and_sources(env, bad):
    args = dict(kind="alert", source="platform", source_id="x") | bad
    with pytest.raises(AgentInboxError):
        env.svc.receive(ORG_A, AGENT, SUBJECT, **args)
    assert env.svc.events(ORG_A, AGENT) == []


def test_b2_a_send_after_the_approval_expired_is_refused(make_env):
    env = make_env(lease_s=3 * 86_400)  # the lease outlives the approval, so only the approval's own expiry can refuse
    _approval, run = approved_run(env, ttl=3600)
    env.clock.advance(3600)  # now past the approval's expiry
    with pytest.raises(SendNotAllowed):
        env.svc.finish(run, SendDecision("send", "far too late", draft={"text": "approved text"}))
    assert env.sink.sent == {}


def test_b2_the_send_carries_the_approved_draft_not_the_deciders(env):
    _approval, run = approved_run(env, draft={"text": "approved text"})
    report = env.svc.finish(run, SendDecision("send", "approved", draft={"text": "something else entirely"}))
    assert report.run["draft"] == {"text": "approved text"}
    assert [env.svc.resolve_send(ORG_A, v["run_id"]).draft for v in env.sink.sent.values()] == [{"text": "approved text"}]


# -- B3 -----------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("call", ["claim", "sweep", "fire"])
def test_b3_an_empty_org_id_is_not_any_org(env, call):
    env.enable(ORG_A)
    env.receive("a1", org=ORG_A)
    env.svc.set_timer(ORG_A, AGENT, SUBJECT, "t", env.clock.now)
    env.clock.advance(5)
    with pytest.raises(ValueError):
        {"claim": lambda: env.svc.claim("", "w", agent_key=AGENT), "sweep": lambda: env.svc.sweep(""),
         "fire": lambda: env.svc.fire_due_timers("")}[call]()
    assert [e["status"] for e in env.svc.events(ORG_A, AGENT)] == ["pending"]  # nothing was taken by the bad call


def test_b3_none_still_means_every_org(env):
    env.enable(ORG_A)
    env.receive("a1", org=ORG_A)
    assert env.svc.claim(None, "w", agent_key=AGENT).org_id == ORG_A


# -- P1 -----------------------------------------------------------------------------------------------------------------------


def test_p1_the_default_send_mode_is_quiet_and_only_quiet_finishes(env):
    env.svc.set_switch(ORG_A, AGENT, True, actor=U1, reason="pilot on")  # no mode given
    env.receive("e1")
    run = claim(env)
    with pytest.raises(SendNotAllowed):
        env.svc.finish(run, SendDecision("send", "x", draft={"text": "hi"}))
    with pytest.raises(SendNotAllowed):
        env.svc.finish(run, SendDecision("needs_approval", "x", draft={"text": "hi"}))
    assert env.svc.finish(run, SendDecision("quiet", "ok")).changed is True
    assert env.svc.switch_history(ORG_A, AGENT)[0]["detail"]["to"]["send_mode"] == "quiet"


def test_p1_approval_mode_sends_only_what_an_approved_decision_released(env):
    env.enable(send_mode="approval")
    env.receive("e1")
    run = claim(env)
    with pytest.raises(SendNotAllowed):
        env.svc.finish(run, SendDecision("send", "no approval", draft={"text": "hi"}))
    report = env.svc.finish(run, SendDecision("needs_approval", "ask", draft={"text": "hi"}, summary={"about": "x"}))
    env.clock.advance(10)
    env.svc.decide_approval(ORG_A, report.approval["id"], approve=True, actor_id=U1)
    sent = env.svc.finish(claim(env, "w2"), SendDecision("send", "released", draft={"text": "ignored"}))
    assert sent.run["draft"] == {"text": "hi"} and len(env.sink.sent) == 1


def test_p1_auto_mode_sends_directly(env):
    env.enable(send_mode="auto")
    env.receive("e1")
    assert env.svc.finish(claim(env), SendDecision("send", "go", draft={"text": "hi"})).enqueued is True


def test_p1_an_unknown_send_mode_is_refused(env):
    with pytest.raises(AgentInboxError):
        env.svc.set_switch(ORG_A, AGENT, True, actor=U1, reason="x", send_mode="yolo")


def test_p1_the_send_mode_is_per_org_and_agent(env):
    env.enable(ORG_A, send_mode="auto")
    env.enable(ORG_B, send_mode="quiet")
    env.receive("b1", org=ORG_B)
    with pytest.raises(SendNotAllowed):
        env.svc.finish(env.svc.claim(ORG_B, "w", agent_key=AGENT), SendDecision("send", "x", draft={"text": "hi"}))
