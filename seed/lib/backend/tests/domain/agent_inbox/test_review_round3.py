"""Third review round, each with a test that fails before its fix (Fake, Real shim and the real SQL).

R1 the owner switching the agent off mid-run does not lose the batch: the events go back to pending without counting the attempt
(an approved send survives too), other refusals still end quiet; in approval mode a `send` for something unapproved becomes a
`needs_approval` with that draft. R2/P7 no finish or sink error escapes `run_next`; a bad decision takes the failed-run path.
R3 the claim UPDATE can never mix an approval event with other work.
"""
from __future__ import annotations

from noctusai_lib.domain.agent_inbox import HandlerResult, SendDecision

from .conftest import AGENT, ORG_A, U1, Env
from .test_review_findings import claim
from .test_sql import sql


def switch_off_handler(env: Env):
    def handler(ctx) -> HandlerResult:
        env.svc.set_switch(ORG_A, AGENT, False, actor=U1, reason="incident")
        return HandlerResult(text="working")
    return handler


# -- R1 -----------------------------------------------------------------------------------------------------------------------


def test_r1_a_switch_off_mid_run_releases_the_batch_without_counting_the_attempt(make_env):
    env = make_env(max_attempts=1)  # one counted attempt would already make the event dead
    env.enable()
    env.receive("e1")
    env.decider._queue.append(SendDecision("send", "go", draft={"text": "hi"}))
    report = env.svc.run_next(switch_off_handler(env), "w1", org_id=ORG_A)
    assert report.status == "held" and report.reason == "switch_off" and env.sink.sent == {}
    (event,) = env.svc.events(ORG_A, AGENT)
    assert event["status"] == "pending" and event["attempts"] == 0  # not lost, not counted
    assert [r["reason"] for r in env.svc.runs(ORG_A, AGENT)] == ["switch_off"]
    env.svc.set_switch(ORG_A, AGENT, True, actor=U1, reason="back on", send_mode="auto")
    again = claim(env, "w2")
    assert [e.source_id for e in again.events] == ["e1"]
    assert env.svc.finish(again, SendDecision("send", "go", draft={"text": "hi"})).enqueued is True


def test_r1_an_approved_send_survives_a_switch_off(env):
    env.enable()
    env.receive("e1")
    env.decider._queue.append(SendDecision("needs_approval", "ask", draft={"text": "approved text"}, summary={"a": 1}))
    approval = env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A).finish.approval
    env.clock.advance(30)
    env.svc.decide_approval(ORG_A, approval["id"], approve=True, actor_id=U1)
    env.decider._queue.append(SendDecision("send", "released", draft={"text": "ignored"}))
    report = env.svc.run_next(switch_off_handler(env), "w2", org_id=ORG_A)
    assert report.status == "held" and env.sink.sent == {}
    assert [e["status"] for e in env.svc.events(ORG_A, AGENT, status="pending")] == ["pending"]  # the approval event is back
    env.svc.set_switch(ORG_A, AGENT, True, actor=U1, reason="back on", send_mode="auto")
    again = claim(env, "w3")
    assert [e.kind for e in again.events] == ["approval"]
    assert env.svc.finish(again, SendDecision("send", "released", draft={"text": "ignored"})).run["draft"] == {"text": "approved text"}


def test_r1_in_approval_mode_a_send_for_something_unapproved_becomes_a_request_for_approval(env):
    env.enable(send_mode="approval")
    env.receive("e1")
    env.decider._queue.append(SendDecision("send", "tell the client", draft={"text": "hello"}, summary={"about": "greeting"}))
    report = env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A)
    assert report.outcome == "needs_approval" and env.sink.sent == {}
    assert report.finish.approval["draft"] == {"text": "hello"} and report.finish.approval["status"] == "pending"


# -- R2 / P7 ------------------------------------------------------------------------------------------------------------------


def test_p7_a_decision_without_a_draft_takes_the_failed_run_path(env):
    env.enable()
    env.receive("e1")
    env.decider.decide = lambda run, result: SendDecision("send", "no draft")  # constructing it is the failure
    report = env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A)
    assert report.status == "failed" and report.reason == "handler_error:ValueError"
    assert [e["status"] for e in env.svc.events(ORG_A, AGENT)] == ["pending"]


def test_p7_a_sink_error_does_not_escape_run_next_and_the_send_stays_findable(env):
    env.enable()
    env.receive("e1")
    env.sink._fail_times = 1
    env.decider._queue.append(SendDecision("send", "x", draft={"text": "hi"}))
    report = env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A)
    assert report.status == "finished" and report.outcome == "send" and report.finish.enqueued is False
    assert len(env.svc.pending_sends(ORG_A)) == 1 and env.svc.retry_sends(ORG_A) == 1


def test_p7_a_finish_error_does_not_escape_run_next(env):
    env.enable()
    env.receive("e1")

    def decide(run, result):
        env.svc.finish(run, SendDecision("quiet", "ended it myself"))  # the decider ends the run, then asks for a send
        return SendDecision("send", "too late", draft={"text": "hi"})

    env.decider.decide = decide
    report = env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A)
    assert report.status in ("failed", "lease_lost") and env.sink.sent == {}


# -- R3 -----------------------------------------------------------------------------------------------------------------------


def test_r3_the_claim_update_excludes_approval_events_unless_it_is_the_chosen_one():
    # PREDICATE ONLY, on purpose: the race (an approval event committed between the choosing SELECT and the claiming UPDATE of the
    # same function) needs a commit between two statements of one plpgsql function, which two real Postgres sessions cannot be made
    # to hit deterministically. So this asserts that the UPDATE itself carries the exclusion; the sequential behaviour (an approval
    # event is claimed alone) is proven on real SQL in test_sql.py and test_review_round3.py.
    # the batch is cut from `cand`: an approval event is in it only when it is the chosen one (`e.id = v_one`); the last-attempt and
    # passed-over paths choose from the pending events only when NO approval is eligible (v_one is set first), so they cannot pick one
    assert "CASE WHEN v_one IS NULL THEN e.kind <> 'approval'" in sql() and "ELSE e.id = v_one END" in sql()
