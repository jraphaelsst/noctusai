"""Second review round, each with a test that fails before its fix (Fake, Real shim and the real SQL).

R1 an approval asked without a draft cannot let the next run send any text: needs_approval requires a draft object and a send
released by an approval uses only the stored draft; R2 the hand-over of a held send follows the mode now (approval mode: only
what an approval still in time released) and a held send stays visible; R3 a decider that says send in a mode that forbids it
ends the run quiet (`send_not_allowed`), it does not kill the tick; R4 an approval event is claimed as its own batch; R5 the
draft picked among equal decision times is the same in the Fake and the SQL.
"""
from __future__ import annotations

import pytest

from noctusai_lib.domain.agent_inbox import AgentInboxError, SendDecision
from noctusai_lib.domain.agent_inbox.store import T_EVENTS_IN

from .conftest import AGENT, ORG_A, U1, Env
from .test_review_findings import approved_run, claim


def ask(env: Env, draft: dict, *, sid: str, ttl: int = 3600):
    env.receive(sid)
    env.decider._queue.append(SendDecision("needs_approval", "ask", draft=draft, summary={"about": sid}, approval_ttl_s=ttl))
    return env.svc.run_next(env.quiet_handler, "w", org_id=ORG_A).finish.approval


# -- R1 -----------------------------------------------------------------------------------------------------------------------


def test_r1_needs_approval_without_a_draft_is_refused(env):
    env.enable()
    env.receive("e1")
    run = claim(env)
    with pytest.raises(ValueError):  # the decision cannot be built; the ledger's own refusal is the next test
        env.svc.finish(run, SendDecision("needs_approval", "ask", summary={"about": "a price"}))
    assert env.svc.runs(ORG_A, AGENT)[0]["status"] == "running"


def test_r1_needs_approval_without_a_draft_is_refused_by_the_ledger_itself(env):
    env.enable()
    env.receive("e1")
    run = claim(env)
    row = {"run_id": run.run_id, "generation": run.generation, "outcome": "needs_approval", "reason": "ask", "summary": {"a": 1},
           "now": env.svc._row()["now"]}
    with pytest.raises(Exception) as exc:
        env.svc._s.ledger.finish(ORG_A, row)
    assert "draft" in str(exc.value).lower()


# -- R2 -----------------------------------------------------------------------------------------------------------------------


def held_auto_send(env: Env):
    """An auto-mode send that did not reach the sink (it failed once): a held draft with no approval behind it."""
    env.enable()
    env.receive("e1")
    env.sink._fail_times = 1
    env.decider._queue.append(SendDecision("send", "x", draft={"text": "hi"}))
    assert env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A).finish.enqueued is False


def test_r2_a_draft_held_in_auto_mode_is_not_handed_over_after_the_owner_moves_to_approval_mode(env):
    held_auto_send(env)
    env.svc.set_switch(ORG_A, AGENT, True, actor=U1, reason="stricter", send_mode="approval")
    assert env.svc.retry_sends(ORG_A) == 0 and env.sink.sent == {}
    assert len(env.svc.pending_sends(ORG_A)) == 1 and len(env.svc.held_sends(ORG_A)) == 1  # kept and visible, not lost
    env.svc.set_switch(ORG_A, AGENT, True, actor=U1, reason="back", send_mode="auto")
    assert env.svc.held_sends(ORG_A) == [] and env.svc.retry_sends(ORG_A) == 1 and len(env.sink.sent) == 1


def test_r2_an_approved_draft_is_not_handed_over_in_approval_mode_after_the_approval_expired(env):
    approval, run = approved_run(env, ttl=3600, mode="approval")
    env.sink._fail_times = 1
    assert env.svc.finish(run, SendDecision("send", "released", draft={"text": "ignored"})).enqueued is False
    env.clock.advance(7200)  # past the approval's expiry
    assert env.svc.retry_sends(ORG_A) == 0 and env.sink.sent == {}
    assert len(env.svc.held_sends(ORG_A)) == 1


def test_r2_an_approved_draft_still_in_time_is_handed_over_in_approval_mode(env):
    approval, run = approved_run(env, ttl=3600, mode="approval")
    env.sink._fail_times = 1
    assert env.svc.finish(run, SendDecision("send", "released", draft={"text": "ignored"})).enqueued is False
    assert env.svc.held_sends(ORG_A) == [] and env.svc.retry_sends(ORG_A) == 1
    assert env.svc.resolve_send(ORG_A, list(env.sink.sent.values())[0]["run_id"]).draft["text"] == "approved text"


# -- R3 -----------------------------------------------------------------------------------------------------------------------


def test_r3_a_send_the_mode_forbids_ends_the_run_quiet_and_the_tick_goes_on(env):
    env.svc.set_switch(ORG_A, AGENT, True, actor=U1, reason="pilot on")  # quiet mode
    env.receive("e1")
    env.decider._queue.append(SendDecision("send", "go", draft={"text": "hi"}))
    report = env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A)
    assert report.status == "finished" and report.outcome == "quiet" and report.reason == "send_not_allowed"
    assert env.sink.sent == {} and [e["status"] for e in env.svc.events(ORG_A, AGENT)] == ["done"]  # the event is not retried to death
    assert env.svc.runs(ORG_A, AGENT)[0]["outcome"] == "quiet"


def test_r3_a_needs_approval_the_mode_forbids_also_ends_quiet(env):
    env.svc.set_switch(ORG_A, AGENT, True, actor=U1, reason="pilot on")
    env.receive("e1")
    env.decider._queue.append(SendDecision("needs_approval", "ask", draft={"text": "hi"}))
    report = env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A)
    assert report.outcome == "quiet" and report.reason == "send_not_allowed"


# -- R4 -----------------------------------------------------------------------------------------------------------------------


def kinds(run) -> list[str]:
    return sorted(e.kind for e in run.events)


def test_r4_an_approval_event_is_claimed_as_its_own_batch(env):
    env.enable()
    approval = ask(env, {"text": "approved"}, sid="e1")
    env.receive("client-msg")  # a client message arrives while the approval is out
    env.svc.decide_approval(ORG_A, approval["id"], approve=True, actor_id=U1)
    first = claim(env, "w2")
    assert kinds(first) == ["approval"]  # alone: the client message is not folded into the approved send
    sent = env.svc.finish(first, SendDecision("send", "released", draft={"text": "x"}))
    assert sent.run["draft"] == {"text": "approved"}
    second = claim(env, "w3")
    assert kinds(second) == ["alert"]  # the message still has its own run, nothing was marked done unseen


def test_r4_two_approvals_are_two_runs(env):
    env.enable()
    a = ask(env, {"text": "A"}, sid="e1")
    b = ask(env, {"text": "B"}, sid="e2")
    env.svc.decide_approval(ORG_A, a["id"], approve=True, actor_id=U1)
    env.svc.decide_approval(ORG_A, b["id"], approve=True, actor_id=U1)
    one = claim(env, "w2")
    assert kinds(one) == ["approval"]
    env.svc.finish(one, SendDecision("send", "A", draft={"text": "ignored"}))
    two = claim(env, "w3")
    assert kinds(two) == ["approval"]
    env.svc.finish(two, SendDecision("send", "B", draft={"text": "ignored"}))
    assert sorted(env.svc.resolve_send(ORG_A, d["run_id"]).draft["text"] for d in env.sink.sent.values()) == ["A", "B"]


# -- R5 -----------------------------------------------------------------------------------------------------------------------


def test_r5_equal_decision_times_pick_the_same_draft_everywhere(env):
    env.enable()
    a = ask(env, {"text": "A"}, sid="e1")
    b = ask(env, {"text": "B"}, sid="e2")
    env.svc.decide_approval(ORG_A, a["id"], approve=True, actor_id=U1)  # same clock instant for both
    env.svc.decide_approval(ORG_A, b["id"], approve=True, actor_id=U1)
    one = claim(env, "w2")
    two_event = [e for e in env.svc.events(ORG_A, AGENT, status="pending") if e["kind"] == "approval"][0]
    # force both approval events into one batch (a batch the claim itself no longer builds)
    if env.pg is not None:
        env.pg.exec(f"UPDATE {env.cfg.schema}.{env.cfg.table(T_EVENTS_IN)} SET status = 'claimed', run_id = '{one.run_id}' WHERE id = '{two_event['id']}'")
    else:
        env.svc._s.tables.update(T_EVENTS_IN, ORG_A, two_event["id"], {"status": "claimed", "run_id": one.run_id})
    sent = env.svc.finish(one, SendDecision("send", "both", draft={"text": "ignored"}))
    expected = min((a, b), key=lambda x: x["id"])  # the latest decision; on a tie the smaller approval id
    assert sent.run["draft"] == expected["draft"]
