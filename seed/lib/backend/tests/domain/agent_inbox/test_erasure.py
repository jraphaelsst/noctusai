"""Personal-data erasure: ONE contract over the Fake, the Real adapter and the generated SQL (the `env` fixture is parametrized).

Erasure happens only because a person asked; nothing here (or anywhere in the organ) deletes on a timer. The proofs: every column
that held personal content is empty afterwards, the structural facts stay, nothing can act on the erased person's data (pending
events, running runs, timers, approvals, unsent sends, a held outbox row), a late finish is fenced, a repeat erases what arrived since,
a new message opens a new inbox, a redelivered source id is not acted on again, the lifecycle log is append-only for everybody but this
one path, personal content never reaches the approvals mirror or the outbox, and the actor / reference / reason are codes.
"""
from __future__ import annotations

import json
from datetime import timedelta

import pytest

from noctusai_lib.domain.agent_inbox import AgentInboxError, ErasureReport, LeaseLost, LedgerInvalid, PepperRequired, SendDecision
from noctusai_lib.domain.agent_inbox.store import T_APPROVALS, T_EVENTS_IN, T_INBOXES, T_LOG, T_RUNS, T_TIMERS

import re
from datetime import datetime, timezone

from noctusai_lib.domain.agent_inbox.store import parse_ts, tombstone_digest
from noctusai_lib.domain.agent_inbox.types import SOURCE_PATTERN

from .conftest import AGENT, ORG_A, ORG_B, PEPPER, SUBJECT, U1, Env, build_env

OTHER = "customer-2"
REQ = "req-2026-0001"
CORR = "corr-secret-77"
PERSONAL = ("Maria Souza", "maria@example.test", "+5500000000000", "secret-note", "label-with-pii")


def erase(env: Env, subject: str = SUBJECT, **kw) -> ErasureReport:
    kw.setdefault("actor", U1)
    kw.setdefault("request_ref", REQ)
    return env.svc.erase_subject(ORG_A, subject, **kw)


def dump(env: Env, table: str, org: str = ORG_A) -> str:
    return json.dumps(env.svc._s.tables.select(table, org), default=str)


def everything(env: Env) -> str:
    return "\n".join(dump(env, t) for t in (T_INBOXES, T_EVENTS_IN, T_RUNS, T_APPROVALS, T_TIMERS, T_LOG))


def rows(env: Env, table: str, **eq):
    return env.svc._s.tables.select(table, ORG_A, eq=eq or None)


def populate(env: Env) -> dict:
    """One person with an event settled by a sent message, an open approval, a pending event, an active timer, a running run."""
    env.enable()
    env.svc.receive(ORG_A, AGENT, SUBJECT, kind="alert", source="platform", source_id="s1", correlation_id=CORR,
                    payload={"text": PERSONAL[0], "mail": PERSONAL[1]})
    env.decider._queue.append(SendDecision("send", f"told {PERSONAL[0]}", draft={"text": PERSONAL[2]}))
    sent = env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A)
    env.svc.receive(ORG_A, AGENT, SUBJECT, kind="alert", source="platform", source_id="s2", correlation_id=CORR, payload={"text": PERSONAL[3]})
    env.decider._queue.append(SendDecision("needs_approval", f"ask about {PERSONAL[0]}", draft={"text": PERSONAL[2]},
                                           summary={"who": PERSONAL[1]}))
    asked = env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A)
    env.svc.set_timer(ORG_A, AGENT, SUBJECT, PERSONAL[4], env.clock() + timedelta(hours=2), payload={"n": PERSONAL[1]}, actor=U1)
    env.receive("s3", payload={"text": PERSONAL[0]})
    running = env.svc.claim(ORG_A, "w2", agent_key=AGENT)
    env.svc.record_feedback(ORG_A, sent.run.run_id, "not_useful", actor=U1, reason=f"wrong, {PERSONAL[0]} complained")
    env.svc.receive(ORG_A, AGENT, OTHER, kind="alert", source="platform", source_id="o1", payload={"text": "keep me"})
    return {"sent": sent, "asked": asked, "running": running}


def test_nothing_personal_is_left_and_the_structure_is(env):
    ctx = populate(env)
    assert any(p in everything(env) for p in PERSONAL) and CORR in dump(env, T_EVENTS_IN)
    report = erase(env)
    left = everything(env)
    assert not [p for p in PERSONAL if p in left] and SUBJECT not in left and CORR not in left  # correlation ids too, in all four tables
    assert report.found and (report.inboxes, report.events, report.runs, report.approvals, report.timers) == (1, 3, 3, 1, 1)
    assert (report.runs_fenced, report.approvals_closed, report.timers_cancelled) == (1, 1, 1)
    run = {r["id"]: r for r in rows(env, T_RUNS)}[ctx["sent"].run.run_id]
    assert run["outcome"] == "send" and run["enqueued_at"] is not None and run["event_count"] == 1 and run["idem_key"]
    assert [e["status"] for e in rows(env, T_EVENTS_IN) if e["source"] == "platform" and e["subject_key"] != OTHER].count("erased") == 1
    assert [i["generation"] >= 1 for i in rows(env, T_INBOXES) if i["subject_key"].startswith("erased:")] == [True]
    (approval,) = rows(env, T_APPROVALS)
    assert approval["status"] == "expired" and approval["summary"] is None and approval["draft"] is None  # the open approval was closed and emptied


def test_a_fired_timers_event_and_a_decided_approval_lose_their_text_too(env):
    env.enable()
    env.receive("a1")
    run = env.svc.claim(ORG_A, "w1", agent_key=AGENT)
    env.svc.finish(run, SendDecision("needs_approval", "ask", draft={"text": PERSONAL[2]}, summary={"w": PERSONAL[1]}))
    approval = rows(env, T_APPROVALS)[0]
    result = env.svc.decide_approval(ORG_A, approval["id"], approve=False, actor_id=U1, reason=f"no, {PERSONAL[0]} is a competitor")
    assert result.accepted and PERSONAL[0] in dump(env, T_APPROVALS)
    env.svc.set_timer(ORG_A, AGENT, SUBJECT, "soon", env.clock() + timedelta(seconds=30), payload={"x": PERSONAL[3]}, actor=U1)
    env.clock.advance(60)
    assert len(env.svc.fire_due_timers(ORG_A)) == 1 and PERSONAL[3] in dump(env, T_EVENTS_IN)
    erase(env)
    left = everything(env)
    assert PERSONAL[0] not in left and PERSONAL[3] not in left and PERSONAL[1] not in left
    assert [a["status"] for a in rows(env, T_APPROVALS)] == ["decided"]  # a decided approval stays decided, its text is gone
    assert rows(env, T_APPROVALS)[0]["decided_reason"] is None and rows(env, T_APPROVALS)[0]["decided_by"] == U1


def test_the_approvals_mirror_and_the_outbox_never_hold_the_persons_content(env):
    env.enable()
    env.svc.receive(ORG_A, AGENT, SUBJECT, kind="alert", source="platform", source_id="m1", payload={"text": PERSONAL[0]})
    env.decider._queue.append(SendDecision("needs_approval", f"ask about {PERSONAL[0]}", draft={"text": PERSONAL[2]}, summary={"w": PERSONAL[1]}))
    approval = env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A).finish.approval
    env.svc.decide_approval(ORG_A, approval["id"], approve=False, actor_id=U1, reason=f"no, {PERSONAL[0]}")
    mirror = json.dumps(env.approvals.history(ORG_A, "agent_inbox", approval["id"]), default=str)
    assert mirror and not [p for p in PERSONAL if p in mirror] and SUBJECT not in mirror


def test_the_outbox_resolves_the_content_at_delivery_and_it_is_recorded(env):
    env.enable()
    env.receive("e1")
    env.decider._queue.append(SendDecision("send", "told", draft={"text": PERSONAL[2]}))
    sent = env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A)
    (queued,) = env.sink.sent.values()
    assert set(queued) == {"agent_key", "run_id", "hop"}  # a reference: no subject, no draft, no correlation id
    assert PERSONAL[2] not in json.dumps(queued) and SUBJECT not in json.dumps(queued)
    resolved = env.svc.resolve_send(ORG_A, sent.run.run_id)
    assert resolved is not None and resolved.draft == {"text": PERSONAL[2]} and resolved.subject_key == SUBJECT
    assert [l["event"] for l in rows(env, T_LOG)].count("send_resolved") == 1  # the durable record that the content was handed over
    env.svc.set_switch(ORG_A, AGENT, False, actor=U1, reason="stop")
    assert env.svc.resolve_send(ORG_A, sent.run.run_id) is None  # the switch counts at the last moment too


def test_a_held_or_retried_outbox_row_is_refused_at_delivery_after_the_erasure(env):
    env.enable()
    env.receive("e1", payload={"x": PERSONAL[0]})
    env.decider._queue.append(SendDecision("send", "told", draft={"text": PERSONAL[2]}))
    env.sink._fail_times = 0
    sent = env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A)
    assert env.sink.sent  # the row IS in the outbox (held / retrying there)
    erase(env)
    assert env.svc.resolve_send(ORG_A, sent.run.run_id) is None  # erased: nothing of the person leaves
    assert PERSONAL[2] not in everything(env)


def test_an_expired_send_is_refused_at_delivery(env):
    from noctusai_lib.domain.agent_inbox import FakeSendSink

    env.enable()
    env.receive("e1")
    env.svc._sink = FakeSendSink(fail_times=1)  # the outbox is down: the send stays unsent, then expires
    env.decider._queue.append(SendDecision("send", "told", draft={"text": PERSONAL[2]}))
    sent = env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A)
    env.svc._s.ledger.send_expire(ORG_A, env.svc._row(run_id=sent.run.run_id, reason="send_too_old"))
    assert env.svc.resolve_send(ORG_A, sent.run.run_id) is None


def test_the_stand_in_key_is_random_per_inbox_and_not_derived_from_the_subject(env):
    env.enable()
    env.svc.set_switch(ORG_A, "other", True, actor=U1, reason="t", send_mode="auto")
    env.receive("a")
    env.receive("c", agent="other")
    erase(env)
    keys = [i["subject_key"] for i in rows(env, T_INBOXES)]
    assert len(keys) == 2 and len(set(keys)) == 2 and all(k.startswith("erased:") for k in keys)  # one per inbox, never the same twice
    assert SUBJECT not in "".join(keys)
    env.receive("a2")
    erase(env)  # the same subject again: a different stand-in, nothing to link them
    assert len({i["subject_key"] for i in rows(env, T_INBOXES)}) == 3


def test_every_agent_of_the_org_is_erased_and_other_subjects_and_orgs_are_not(env):
    env.enable()
    env.svc.set_switch(ORG_A, "other", True, actor=U1, reason="t", send_mode="auto")
    env.svc.set_switch(ORG_B, AGENT, True, actor=U1, reason="t", send_mode="auto")
    env.receive("a1", payload={"x": PERSONAL[0]})
    env.receive("a2", agent="other", payload={"x": PERSONAL[0]})
    env.receive("k1", subject=OTHER, payload={"x": "keep"})
    env.receive("b1", org=ORG_B, payload={"x": "keep-b"})
    report = erase(env)
    assert report.inboxes == 2 and report.events == 2 and set(report.by_agent) == {AGENT, "other"}
    assert PERSONAL[0] not in everything(env)
    assert [e["payload"] for e in rows(env, T_EVENTS_IN, subject_key=OTHER)] == [{"x": "keep"}]
    assert "keep-b" in dump(env, T_EVENTS_IN, ORG_B)
    assert env.svc.inbox(ORG_A, AGENT, OTHER) is not None


def test_nothing_acts_on_the_erased_data_afterwards(env):
    ctx = populate(env)
    erase(env)
    stand_ins = {i["subject_key"] for i in rows(env, T_INBOXES) if i["subject_key"].startswith("erased:")}
    run = env.svc.claim(ORG_A, "w3", agent_key=AGENT)
    assert run is None or run.subject_key == OTHER  # the other person may run; the erased one never does
    assert not [e for e in rows(env, T_EVENTS_IN) if e["subject_key"] in stand_ins and e["status"] in ("pending", "claimed")]
    assert env.svc.pending_approvals(ORG_A, AGENT) == []
    assert [t["status"] for t in rows(env, T_TIMERS) if t["subject_key"] in stand_ins] == ["cancelled"]
    env.clock.advance(hours=3)
    assert env.svc.fire_due_timers(ORG_A) == []  # the active timer was cancelled, not fired
    result = env.svc.decide_approval(ORG_A, ctx["asked"].finish.approval["id"], approve=True, actor_id=U1)
    assert result.accepted is False  # an open approval is closed, so a late "yes" starts nothing
    assert env.sink.calls == 1  # only the message sent BEFORE the request


def test_a_run_in_progress_is_fenced_so_a_late_finish_writes_and_sends_nothing(env):
    env.enable()
    env.receive("e1", payload={"x": PERSONAL[0]})
    run = env.svc.claim(ORG_A, "w1", agent_key=AGENT)
    report = erase(env)
    assert report.runs_fenced == 1
    with pytest.raises(LeaseLost):
        env.svc.finish(run, SendDecision("send", f"to {PERSONAL[0]}", draft={"text": PERSONAL[2]}))
    with pytest.raises(LeaseLost):
        env.svc.heartbeat(run)
    assert env.sink.sent == {} and PERSONAL[0] not in everything(env) and PERSONAL[2] not in everything(env)
    assert [r["status"] for r in rows(env, T_RUNS)] == ["failed"]


def test_an_unsent_send_is_stopped_and_never_enqueued(make_env):
    from noctusai_lib.domain.agent_inbox import FakeSendSink

    env = make_env()
    env.enable()
    env.receive("e1", payload={"x": PERSONAL[0]})
    run = env.svc.claim(ORG_A, "w1", agent_key=AGENT)
    env.svc._sink = FakeSendSink(fail_times=1)  # the outbox is down: the finished send waits in the ledger for a retry
    done = env.svc.finish(run, SendDecision("send", "told them", draft={"text": PERSONAL[2]}))
    assert done.enqueued is False and [r["enqueued_at"] for r in rows(env, T_RUNS)] == [None]
    report = erase(env)
    assert report.sends_stopped == 1
    stored = rows(env, T_RUNS)[0]
    assert stored["send_expired_at"] is not None and stored["draft"] == {"erased": True} and stored["enqueued_at"] is None
    assert env.svc.pending_sends(ORG_A) == [] and env.svc.retry_sends(ORG_A) == 0 and env.svc._sink.sent == {}
    assert PERSONAL[2] not in everything(env)


def test_mark_enqueued_on_an_erased_run_records_nothing_as_sent(make_env):
    from noctusai_lib.domain.agent_inbox import FakeSendSink

    env = make_env()
    env.enable()
    env.receive("e1")
    run = env.svc.claim(ORG_A, "w1", agent_key=AGENT)
    env.svc._sink = FakeSendSink(fail_times=1)
    env.svc.finish(run, SendDecision("send", "told", draft={"text": PERSONAL[2]}))
    erase(env)
    out = env.svc._s.ledger.mark_enqueued(ORG_A, env.svc._row(run_id=run.run_id))
    assert out["changed"] is False and out["erased"] is True
    assert rows(env, T_RUNS)[0]["enqueued_at"] is None and "send_enqueued" not in [l["event"] for l in rows(env, T_LOG)]


def test_a_dead_event_stays_dead_for_the_period_report_but_is_never_requeued(make_env):
    env = make_env(max_attempts=1)
    env.enable()
    env.receive("e1", payload={"x": PERSONAL[0]})
    run = env.svc.claim(ORG_A, "w1", agent_key=AGENT)
    env.svc.fail(run, "boom")
    before = env.svc.report(ORG_A, since=env.clock() - timedelta(days=1), until=env.clock() + timedelta(days=1))["agents"][0]["dead_events"]
    (dead,) = rows(env, T_EVENTS_IN)
    assert dead["status"] == "dead" and before == 1
    erase(env)
    after = env.svc.report(ORG_A, since=env.clock() - timedelta(days=1), until=env.clock() + timedelta(days=1))["agents"][0]["dead_events"]
    assert after == 1  # measurement of past periods does not drop
    out = env.svc.requeue_dead(ORG_A, [dead["id"]], actor=U1, reason="try again")
    assert out == [] and rows(env, T_EVENTS_IN)[0]["status"] == "dead" and rows(env, T_EVENTS_IN)[0]["payload"] == {}


def test_system_run_reasons_stay_and_free_text_goes(make_env):
    env = make_env(max_attempts=3)
    env.enable()
    env.receive("e1")
    run = env.svc.claim(ORG_A, "w1", agent_key=AGENT)
    env.clock.advance(seconds=env.cfg.lease_s + 5)
    env.svc.sweep(ORG_A)  # the lease ran out: a system reason `lease_expired`
    env.receive("e2")
    done = env.svc.claim(ORG_A, "w2", agent_key=AGENT)
    env.svc.finish(done, SendDecision("quiet", f"nothing for {PERSONAL[0]}"))
    erase(env)
    assert sorted(r["reason"] for r in rows(env, T_RUNS)) == ["erased", "lease_expired"] and run is not None


def test_the_one_erasure_record_has_no_reference_no_counts_and_only_the_day(env):
    populate(env)
    env.clock.advance(3 * 3600 + 17)  # not midnight: the day truncation is what is measured
    report = erase(env)
    assert report.request_ref == REQ and report.events >= 1 and report.by_agent[AGENT]["inboxes"] == 1  # the CALLER gets them
    (ev,) = [l for l in rows(env, T_LOG) if l["event"] == "subject_erased"]
    assert ev["detail"] is None  # no reference, no count, no per-agent number
    assert (ev["actor"], ev["reason"], ev["inbox_id"], ev["run_id"], ev["subject_key"]) == (U1, "data_subject_request", None, None, None)
    assert parse_ts(ev["created_at"]).time().isoformat() == "00:00:00"
    assert REQ not in everything(env) and SUBJECT not in json.dumps(ev, default=str) and not [p for p in PERSONAL if p in json.dumps(ev, default=str)]


def test_a_subject_that_matches_nothing_is_reported_and_leaves_no_record(env):
    env.enable()
    report = erase(env, subject="nobody-here")
    assert report.found is False and report.inboxes == 0 and report.by_agent == {}
    assert [l for l in rows(env, T_LOG) if l["event"] == "subject_erased"] == []  # nothing that reads as a completed erasure
    env.receive("e1")
    assert erase(env).found is True
    again = erase(env)  # the stand-in key is all that is left under that subject now
    assert again.found is False and len([l for l in rows(env, T_LOG) if l["event"] == "subject_erased"]) == 1


def test_repeating_the_request_after_new_data_arrived_erases_the_new_data(env):
    env.enable()
    env.receive("e1", payload={"x": PERSONAL[0]})
    assert erase(env).events == 1
    env.receive("e2", payload={"x": PERSONAL[1]})
    third = erase(env)
    assert third.found and third.inboxes == 1 and third.events == 1 and PERSONAL[1] not in everything(env)


def test_a_new_message_from_the_same_person_is_a_new_inbox_but_a_redelivered_source_id_is_not_acted_on(env):
    env.enable()
    env.receive("e1")
    erase(env)
    again = env.receive("e1")  # the source redelivers the erased event: only a hash of its id was kept
    assert (again.created, again.wake) == (False, False) and again.event["status"] == "erased"
    assert len(rows(env, T_INBOXES)) == 1 and env.svc.claim(ORG_A, "w1", agent_key=AGENT) is None
    fresh = env.receive("e2")  # a genuinely new message opens a new inbox
    assert fresh.created is True and fresh.wake is True
    inboxes = rows(env, T_INBOXES)
    assert len(inboxes) == 2 and sorted(bool(i["erased"]) for i in inboxes) == [False, True]
    run = env.svc.claim(ORG_A, "w1", agent_key=AGENT)
    assert run is not None and run.subject_key == SUBJECT and [e.source_id for e in run.events] == ["e2"]


def test_the_erased_prefix_cannot_be_used_to_reach_or_forge_a_stand_in(env):
    env.enable()
    with pytest.raises(AgentInboxError):
        env.svc.receive(ORG_A, AGENT, "erased:abc", kind="alert", source="platform", source_id="x", payload={})
    with pytest.raises(AgentInboxError):
        env.svc.set_timer(ORG_A, AGENT, "erased:abc", "t", env.clock() + timedelta(hours=1), actor=U1)
    with pytest.raises(AgentInboxError):
        erase(env, subject="erased:abc")
    with pytest.raises(LedgerInvalid):  # the ledger refuses it too, bypassing the service
        env.svc._s.ledger.receive(ORG_A, {"agent_key": AGENT, "subject_key": "erased:abc", "kind": "alert", "source": "platform",
                                          "source_id": "x", "payload": {}, "now": env.clock().isoformat()})


PHONE_SUBJECT = "+5511999990000"
BAD = [
    ("customer-1", dict(actor=" ")), ("customer-1", dict(actor="")), ("customer-1", dict(request_ref="")),
    ("customer-1", dict(request_ref="Maria Souza")), ("customer-1", dict(request_ref="maria@example.test")),
    ("customer-1", dict(request_ref="11999990000")), ("customer-1", dict(request_ref="11-99999-0000")),
    ("customer-1", dict(request_ref="customer-1")), ("customer-1", dict(request_ref="req-CUSTOMER-1")),
    ("customer-1", dict(reason="Maria asked by phone")), ("customer-1", dict(reason="x" * 60)),
    ("customer-1", dict(actor="customer-1")), ("customer-1", dict(actor="Maria Souza")), ("customer-1", dict(actor="11-99999-0000")),
    ("customer_9", dict(reason="asked_by_customer_9")),
    (PHONE_SUBJECT, dict(request_ref="ticket-11-99999-0000")), (PHONE_SUBJECT, dict(request_ref="ticket-5511999990000")),
    (PHONE_SUBJECT, dict(actor="u-99999-0000")),
]


@pytest.mark.parametrize("subject,bad", BAD)
def test_the_actor_the_reference_and_the_reason_are_required_codes_never_prose_or_the_subject(env, subject, bad):
    env.enable()
    env.receive("e1", subject=subject, payload={"x": PERSONAL[0]})
    with pytest.raises(AgentInboxError):
        erase(env, subject, **bad)
    row = {"subject_key": subject, "actor": U1, "request_ref": REQ, "reason": "data_subject_request", "now": env.clock().isoformat()} | bad
    with pytest.raises(LedgerInvalid):  # and the ledger (the SQL function itself) refuses on its own, whoever calls it
        env.svc._s.ledger.erase_subject(ORG_A, row)
    assert PERSONAL[0] in everything(env)  # a refused request erased nothing


def test_the_log_keeps_actors_dates_and_system_reasons_and_loses_free_text(env):
    populate(env)
    before = {l["id"]: l for l in rows(env, T_LOG) if l["subject_key"] == SUBJECT}
    assert any(PERSONAL[0] in json.dumps(l, default=str) for l in before.values())
    erase(env)
    after = {l["id"]: l for l in rows(env, T_LOG) if l["id"] in before}
    assert set(after) == set(before)  # nothing deleted
    for i, l in before.items():
        a = after[i]
        assert (a["event"], a["actor"], a["created_at"], a["rating"], a["inbox_id"], a["run_id"]) == \
               (l["event"], l["actor"], l["created_at"], l["rating"], l["inbox_id"], l["run_id"])
        assert a["subject_key"].startswith("erased:") and (a["reason"] is None or a["reason"] == l["reason"])
    assert "label" not in json.dumps([a["detail"] for a in after.values()], default=str)


def test_after_the_erasure_feedback_and_a_late_decision_store_no_free_text(env):
    ctx = populate(env)
    erase(env)
    env.svc.record_feedback(ORG_A, ctx["sent"].run.run_id, "useful", actor=U1, reason=f"{PERSONAL[0]} was happy")
    late = env.svc.decide_approval(ORG_A, ctx["asked"].finish.approval["id"], approve=False, actor_id=U1, reason=f"no: {PERSONAL[1]}")
    assert late.accepted is False
    left = everything(env)
    assert not [p for p in PERSONAL if p in left] and SUBJECT not in left
    new = [l for l in rows(env, T_LOG) if l["event"] in ("run_feedback", "approval_late_ignored")]
    assert new and all(l["subject_key"].startswith("erased:") for l in new)


def test_repeating_a_request_is_safe_without_any_receipt(env):
    env.enable()
    env.receive("r1", payload={"x": 1})
    assert erase(env).found is True
    assert erase(env).found is False  # nothing left under that subject: nothing written, no second record
    assert len([l for l in rows(env, T_LOG) if l["event"] == "subject_erased"]) == 1
    env.receive("r2", payload={"x": 2})  # something that arrived since is erased by the repeat
    assert erase(env).found is True


def test_a_switch_off_does_not_pause_the_event_age_clock(make_env):
    """Owner decision 2026-12-08: the 24 h age limit keeps running while an agent is off; nothing pauses it."""
    env = make_env(max_event_age_s=3600)
    env.enable()
    env.receive("old")
    env.svc.set_switch(ORG_A, AGENT, False, actor=U1, reason="paused")
    env.clock.advance(7200)
    env.svc.set_switch(ORG_A, AGENT, True, actor=U1, reason="back", send_mode="auto")
    assert env.svc.claim(ORG_A, "w1", agent_key=AGENT) is None
    assert [d["source_id"] for d in env.svc.dead_events(ORG_A)] == ["old"]


# -- no instant of the erasure on a kept row -----------------------------------------------------------------------------------

_ISO = re.compile(r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d(?::?\d\d)?)?")


def instants(env: Env, *, skip_erasure_events: bool = True) -> set[datetime]:
    """Every instant written anywhere on the kept rows (any column, any jsonb), as UTC datetimes."""
    out: set[datetime] = set()
    for t in (T_INBOXES, T_EVENTS_IN, T_RUNS, T_APPROVALS, T_TIMERS, T_LOG):
        for r in env.svc._s.tables.select(t, ORG_A):
            if skip_erasure_events and r.get("event") == "subject_erased":
                continue
            for m in _ISO.findall(json.dumps(r, default=str)):
                d = parse_ts(m if m.endswith(("Z",)) or re.search(r"[+-]\d\d(:?\d\d)?$", m) else m + "+00:00")
                out.add(d)
            for v in r.values():
                if isinstance(v, datetime):
                    out.add(v if v.tzinfo else v.replace(tzinfo=timezone.utc))
    return out


def test_no_kept_row_carries_the_instant_of_the_erasure(env):
    """The erasure instant lives only on the one `subject_erased` event: a join of any timestamp of a kept row against that event finds
    nothing, so a request reference cannot be led to the stand-in key and its timeline. Every instant on the kept rows after the call was
    already there before it."""
    populate(env)
    env.clock.advance(5000)
    before = instants(env)
    erased_at = env.clock()  # the REAL instant of the call (the event carries only its day)
    erase(env)
    (ev,) = [l for l in rows(env, T_LOG) if l["event"] == "subject_erased"]
    when = parse_ts(ev["created_at"]) if isinstance(ev["created_at"], str) else ev["created_at"]
    after = instants(env)
    assert erased_at not in after and erased_at not in before
    assert after <= before  # nothing newly written: no erasure-written time on any kept row
    assert not [i for i in rows(env, T_INBOXES) if "erased_at" in i]  # the inbox carries a flag, never a time


def test_a_redelivered_or_foreign_message_under_an_erased_source_id_is_counted_without_naming_anyone(env):
    env.enable()
    env.receive("e1", payload={"x": PERSONAL[0]})
    erase(env)
    again = env.svc.receive(ORG_A, AGENT, SUBJECT, kind="alert", source="platform", source_id="e1", payload={"x": "late"})
    other = env.svc.receive(ORG_A, AGENT, "someone-else", kind="alert", source="platform", source_id="e1", payload={"x": "other"})
    for r in (again, other):
        assert (r.created, r.wake) == (False, False) and "id" not in r.event and r.event["status"] == "erased"  # the dict names no row
    dropped = [l for l in rows(env, T_LOG) if l["event"] == "event_dropped_erased"]
    assert [(l["agent_key"], l["subject_key"], l["inbox_id"], l["run_id"]) for l in dropped] == [(AGENT, None, None, None)] * 2
    assert [l["detail"] for l in dropped] == [{"source": "platform"}] * 2 and "someone-else" not in json.dumps(dropped, default=str)
    assert len(rows(env, T_EVENTS_IN)) == 1  # neither was stored


def test_a_source_is_a_short_code_never_a_name_or_a_number(env):
    env.enable()
    for bad in ("Maria Souza", "5511999990000", "a b", "x" * 41, "A", "w|x", ""):
        with pytest.raises(AgentInboxError):
            env.svc.receive(ORG_A, AGENT, SUBJECT, kind="alert", source=bad, source_id="s", payload={})
    with pytest.raises(LedgerInvalid):
        env.svc._s.ledger.receive(ORG_A, {"agent_key": AGENT, "subject_key": SUBJECT, "kind": "alert", "source": "Maria Souza",
                                          "source_id": "s", "payload": {}, "now": env.clock().isoformat()})
    env.receive("ok", source="wa.inbound-1")
    assert re.fullmatch(SOURCE_PATTERN, "wa.inbound-1")


def test_the_tombstone_input_is_unambiguous_and_keyed_by_the_hosts_secret():
    a = tombstone_digest(PEPPER, "o", "ag", "ab", "c")
    assert a != tombstone_digest(PEPPER, "o", "ag", "a", "bc") and a != tombstone_digest(PEPPER, "o", "a", "gab", "c")
    assert tombstone_digest(PEPPER, "o", "ag", "w", "x|y") != tombstone_digest(PEPPER, "o", "ag", "w|x", "y")  # the old '|' join collided here
    assert a != tombstone_digest("another-secret-0123456789", "o", "ag", "ab", "c")  # without the secret, nobody can compute it


def test_erasing_needs_the_hosts_secret(make_env):
    env = make_env(tombstone_pepper="")
    env.enable()
    env.receive("e1", payload={"x": PERSONAL[0]})
    with pytest.raises(AgentInboxError):
        erase(env)
    assert PERSONAL[0] in everything(env)  # refused: nothing erased
    with pytest.raises(LedgerInvalid):  # and the ledger refuses it on its own
        env.svc._s.ledger.erase_subject(ORG_A, {"subject_key": SUBJECT, "actor": U1, "request_ref": REQ, "pepper": "short", "now": env.clock().isoformat()})


# -- SQL only: the tombstone, the log guard, the flag -----------------------------------------------------------------------------


@pytest.fixture
def sqlenv():
    e = build_env(mode="sql")
    yield e
    e.pg.close()


S = "ainx"


def sql_refused(pg, statement: str, role: str = "", flag: bool = True) -> str:
    """Run one statement in a transaction that is always rolled back; return the error text, or '' when it was ACCEPTED."""
    pre = (f"SET LOCAL ROLE {role}; " if role else "") + ("SET LOCAL noctus_ain.erase = 'on'; " if flag else "")
    try:
        pg.exec(f"BEGIN; {pre}{statement}; ROLLBACK;")
    except Exception as exc:  # noqa: BLE001
        try:
            pg.exec("ROLLBACK")
        except Exception:  # noqa: BLE001
            pass
        return str(exc)
    return ""


def test_the_tombstone_table_holds_only_a_keyed_hash_that_matches_the_python_mirror(sqlenv):
    env = sqlenv
    env.enable()
    env.receive("e1", payload={"x": PERSONAL[0]})
    erase(env)
    cols = [c["column_name"] for c in env.pg.query(f"SELECT column_name FROM information_schema.columns WHERE table_schema = '{S}' AND table_name = 'ain_tombstones'")]
    assert sorted(cols) == ["digest", "org_id"]  # no time, no inbox, no subject
    (row,) = env.pg.query(f"SELECT digest FROM {S}.ain_tombstones")
    assert row["digest"] == tombstone_digest(PEPPER, ORG_A, AGENT, "platform", "e1")  # the Fake computes the same value
    assert row["digest"] != tombstone_digest("another-secret-0123456789", ORG_A, AGENT, "platform", "e1")


def test_the_log_is_append_only_for_service_role_even_with_the_erasure_flag_on(sqlenv):
    pg = sqlenv.pg
    sqlenv.enable()
    sqlenv.receive("e1")
    pg.exec(f"GRANT USAGE ON SCHEMA {S} TO service_role")
    for what, stmt in (("update", f"UPDATE {S}.ain_events SET reason = NULL"), ("delete", f"DELETE FROM {S}.ain_events"),
                       ("truncate", f"TRUNCATE {S}.ain_events")):
        assert "permission denied" in sql_refused(pg, stmt, role="service_role", flag=True), what
        assert "permission denied" in sql_refused(pg, stmt, role="service_role", flag=False), what
    assert sql_refused(pg, f"SELECT count(*) FROM {S}.ain_events", role="service_role", flag=True) == ""  # it can still read


def test_even_the_owner_cannot_delete_or_forge_a_log_row_under_the_flag(sqlenv):
    pg = sqlenv.pg
    sqlenv.enable()
    sqlenv.receive("e1")
    guard = "ain_events is append-only"
    assert guard in sql_refused(pg, f"DELETE FROM {S}.ain_events")
    assert guard in sql_refused(pg, f"UPDATE {S}.ain_events SET reason = 'forged' WHERE subject_key IS NOT NULL")
    assert guard in sql_refused(pg, f"UPDATE {S}.ain_events SET subject_key = 'erased:x', detail = '{{\"forged\": 1}}'::jsonb WHERE subject_key IS NOT NULL")
    assert guard in sql_refused(pg, f"UPDATE {S}.ain_events SET subject_key = 'plain-name' WHERE subject_key IS NOT NULL")
    assert guard in sql_refused(pg, f"UPDATE {S}.ain_events SET event = 'run_sent' WHERE subject_key IS NOT NULL")
    assert guard in sql_refused(pg, f"UPDATE {S}.ain_events SET reason = 'forged'", flag=False)  # and nothing at all without the flag
    # the control: the one transformation erasure writes IS accepted under the flag, so the refusals above are the guard, not a broken probe
    assert sql_refused(pg, f"UPDATE {S}.ain_events SET subject_key = 'erased:x', reason = NULL, detail = detail - 'label' WHERE subject_key IS NOT NULL") == ""


def test_the_flag_is_off_again_after_the_call_and_after_a_refused_one(sqlenv):
    env = sqlenv
    env.enable()
    env.receive("e1")
    erase(env)
    off = lambda: env.pg.query("SELECT coalesce(current_setting('noctus_ain.erase', true), 'off') AS v")[0]["v"] in ("off", "")  # noqa: E731
    assert off()
    with pytest.raises(AgentInboxError):
        erase(env, request_ref="Maria Souza")
    assert off()
    assert "ain_events is append-only" in sql_refused(env.pg, f"UPDATE {S}.ain_events SET reason = 'x'", flag=False)


def test_erasure_leaves_nothing_that_ties_a_reference_to_the_stand_in(env):
    """Several people with different histories, erased, a tick run and a late decision made: no instant, count or reference joins."""
    env.enable()
    refs, days = {}, {}
    for n, who in enumerate(("maria", "joao", "ana")):
        for k in range(n + 1):
            env.receive(f"{who}{k}", subject=who)
            env.decider._queue.append(SendDecision("quiet", "q"))
            env.svc.run_next(env.quiet_handler, "w", org_id=ORG_A)
        env.receive(f"{who}ap", subject=who)
        env.decider._queue.append(SendDecision("needs_approval", "a", draft={"t": 1}, summary={"a": 1}))
        env.svc.run_next(env.quiet_handler, "w", org_id=ORG_A)
    for who in ("maria", "joao", "ana"):
        env.clock.advance(5000)
        refs[who] = f"req-{who[::-1]}"
        days[who] = env.clock().date()
        erase(env, subject=who, request_ref=refs[who])
        env.svc.tick(env.quiet_handler, "w", org_id=ORG_A)
    blob = everything(env)
    assert not [r for r in refs.values() if r in blob]
    log = [l for l in rows(env, T_LOG) if l["event"] == "subject_erased"]
    assert len(log) == 3 and all(l["detail"] is None for l in log)
    assert sorted(parse_ts(l["created_at"]).date() for l in log) == sorted(days.values())  # the DAY of each erasure, whatever the clock did
    assert all(parse_ts(l["created_at"]).time().isoformat() == "00:00:00" for l in log)
    approvals = rows(env, T_APPROVALS)
    assert len(approvals) == 3 and all(ap["status"] == "expired" for ap in approvals)  # one open approval per erased person
    for ap in approvals:  # the mirror is not stamped before the original expiry, and then with that expiry
        assert ap["mirror_closed_at"] is None
        assert ap["mirror_offered_at"] in (None, ap["expires_at"])  # nor does the offer stamp carry the tick's time
    for ap in approvals:  # a late decision before the original expiry leaves the mirror open too
        out = env.svc.decide_approval(ORG_A, ap["id"], approve=True, actor_id="u2")
        assert out.accepted is False
    assert [ap["mirror_closed_at"] for ap in rows(env, T_APPROVALS)] == [None, None, None]
    env.clock.advance(10 * 24 * 3600)
    env.svc.sweep(ORG_A)
    after = rows(env, T_APPROVALS)
    assert len(after) == 3 and all(ap["mirror_closed_at"] == ap["expires_at"] for ap in after)
    assert all(ap["mirror_offered_at"] in (None, ap["expires_at"]) for ap in after)  # its own time: nothing of the erasure's tick


def test_receive_without_the_secret_is_refused_once_the_org_has_erased_ids(env):
    env.enable()
    env.receive("e1")
    erase(env)
    row = {"agent_key": AGENT, "subject_key": "other", "kind": "alert", "source": "platform", "source_id": "e1", "payload": {"t": 1},
           "now": env.clock().isoformat()}
    with pytest.raises(PepperRequired):  # the specific refusal: a missing host secret, not bad input
        env.svc._s.ledger.receive(ORG_A, row)
    assert not [r for r in rows(env, T_EVENTS_IN) if r["source_id"] == "e1" and r["subject_key"] == "other"]


def test_a_previous_secret_still_recognises_old_tombstones_during_rotation(env):
    env.enable()
    env.receive("e1")
    env.receive("e2")
    erase(env)  # both tombstones made under PEPPER
    base = {"agent_key": AGENT, "subject_key": SUBJECT, "kind": "alert", "source": "platform", "payload": {"t": 1},
            "now": env.clock().isoformat(), "pepper": "rotated-pepper-0123456789"}
    new_only = env.svc._s.ledger.receive(ORG_A, dict(base, source_id="e1"))
    assert new_only["created"] is True and new_only["wake"] is True  # the new secret alone does not know the old tombstone: stored
    with_prev = env.svc._s.ledger.receive(ORG_A, dict(base, source_id="e2", pepper_prev=PEPPER))
    assert with_prev["created"] is False and with_prev["wake"] is False and with_prev.get("erased") is True  # dropped as erased


def test_a_host_without_a_secret_is_told_about_the_secret_only_when_that_is_the_cause(make_env):
    env = make_env(tombstone_pepper="")
    env.enable()
    with pytest.raises(AgentInboxError) as bad:  # bad input is reported as bad input, never as a missing secret
        env.svc.receive(ORG_A, AGENT, SUBJECT, kind="alert", source="Bad Source!", source_id="x", payload={"t": 1})
    assert bad.value.code != "tombstone_pepper_ausente"
    env.svc.receive(ORG_A, AGENT, SUBJECT, kind="alert", source="platform", source_id="ok", payload={"t": 1})  # nothing erased yet: fine


def test_the_counts_come_back_to_the_caller_exactly(env):
    populate(env)
    report = erase(env)
    assert report.by_agent == {AGENT: {"inboxes": 1, "events_erased": 1, "runs_fenced": 1, "sends_stopped": 0, "approvals_closed": 1,
                                       "timers_cancelled": 1}}


def test_a_late_decision_before_the_original_expiry_leaves_the_mirror_submitted(env):
    env.enable()
    env.svc.receive(ORG_A, AGENT, SUBJECT, kind="alert", source="platform", source_id="m1", payload={"text": PERSONAL[0]})
    env.decider._queue.append(SendDecision("needs_approval", "ask", draft={"text": PERSONAL[2]}, summary={"w": PERSONAL[1]}))
    approval = env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A).finish.approval
    erase(env)
    out = env.svc.decide_approval(ORG_A, approval["id"], approve=True, actor_id=U1)
    assert out.accepted is False
    history = env.approvals.history(ORG_A, "agent_inbox", approval["id"])
    assert history and {json.dumps(h, default=str).count("rejected") for h in history} == {0}  # only the submission: nothing closed it early
    assert len(history) == 1


def test_the_transaction_id_join_finds_the_stand_ins_and_an_event_that_names_nothing(sqlenv):
    """`xmin` is shared by the erased rows and the one event: an administrator with direct access sees which stand-ins one erasure made. What
    the event holds must lead nowhere: no reference, no counts."""
    env, pg = sqlenv, sqlenv.pg
    env.enable()
    for n, who in enumerate(("maria", "joao")):
        for k in range(n + 1):
            env.receive(f"{who}{k}", subject=who)
        env.clock.advance(7000)
        erase(env, subject=who, request_ref=f"req-{who}-x")
        env.svc.tick(env.quiet_handler, "w", org_id=ORG_A)
    joined = pg.query(f"SELECT l.detail AS d, i.id FROM {S}.ain_events l JOIN {S}.ain_inboxes i ON i.xmin = l.xmin WHERE l.event = 'subject_erased'")
    assert joined and all(j["d"] is None for j in joined)
    every = "".join(r["t"] for t in ("ain_inboxes", "ain_inbox_events", "ain_runs", "ain_approvals", "ain_timers", "ain_events", "ain_tombstones")
                    for r in pg.query(f"SELECT row_to_json(x)::text AS t FROM {S}.{t} x"))
    assert "req-maria-x" not in every and "req-joao-x" not in every
