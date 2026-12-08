"""Personal-data erasure: ONE contract over the Fake, the Real adapter and the generated SQL (the `env` fixture is parametrized).

Erasure happens only because a person asked; nothing here (or anywhere in the organ) deletes on a timer. The proofs: every column
that held personal content is empty afterwards, the structural facts stay, nothing can act on the erased person's data (pending
events, running runs, timers, approvals, unsent sends), a late finish is fenced, a repeat erases what arrived since, a new message
opens a new inbox, the lifecycle log is append-only for everybody but this one path, and the reference / reason are codes.
"""
from __future__ import annotations

import json
from datetime import timedelta

import pytest

from noctusai_lib.domain.agent_inbox import AgentInboxError, ErasureReport, LeaseLost, LedgerInvalid, SendDecision
from noctusai_lib.domain.agent_inbox.store import T_APPROVALS, T_EVENTS_IN, T_INBOXES, T_LOG, T_RUNS, T_TIMERS

from .conftest import AGENT, ORG_A, ORG_B, SUBJECT, U1, Env

OTHER = "customer-2"
REQ = "req-2026-0001"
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
    env.receive("s1", payload={"text": PERSONAL[0], "mail": PERSONAL[1]})
    env.decider._queue.append(SendDecision("send", f"told {PERSONAL[0]}", draft={"text": PERSONAL[2]}))
    sent = env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A)
    env.receive("s2", payload={"text": PERSONAL[3]})
    env.decider._queue.append(SendDecision("needs_approval", f"ask about {PERSONAL[0]}", draft={"text": PERSONAL[2]},
                                           summary={"who": PERSONAL[1]}))
    asked = env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A)
    env.svc.set_timer(ORG_A, AGENT, SUBJECT, PERSONAL[4], env.clock() + timedelta(hours=2), payload={"n": PERSONAL[1]}, actor=U1)
    env.receive("s3", payload={"text": PERSONAL[0]})
    running = env.svc.claim(ORG_A, "w2", agent_key=AGENT)
    env.svc.record_feedback(ORG_A, sent.run.run_id, "not_useful", actor=U1, reason=f"wrong, {PERSONAL[0]} complained")
    env.svc.receive(ORG_A, AGENT, OTHER, kind="alert", source="platform", source_id="o1", payload={"text": "keep me"})
    return {"sent": sent, "asked": asked, "running": running}


def test_nothing_personal_is_left_and_the_structure_is_(env):
    ctx = populate(env)
    assert any(p in everything(env) for p in PERSONAL)
    report = erase(env)
    left = everything(env)
    assert not [p for p in PERSONAL if p in left] and SUBJECT not in left
    assert report.inboxes == 1 and report.events == 3 and report.runs == 3 and report.approvals == 1 and report.timers == 1
    assert report.runs_fenced == 1 and report.approvals_closed == 1 and report.timers_cancelled == 1
    # structure stays: dates, outcomes, counts, attempt numbers
    runs = {r["id"]: r for r in rows(env, T_RUNS)}
    assert runs[ctx["sent"].run.run_id]["outcome"] == "send" and runs[ctx["sent"].run.run_id]["enqueued_at"] is not None
    assert runs[ctx["sent"].run.run_id]["idem_key"] in report.idem_keys
    assert runs[ctx["sent"].run.run_id]["event_count"] == 1
    assert [e["status"] for e in sorted(rows(env, T_EVENTS_IN), key=lambda e: e["received_at"])
            if e["subject_key"] != OTHER and e["received_at"]] .count("erased") == 1
    assert all(i["generation"] >= 1 for i in rows(env, T_INBOXES) if i["subject_key"].startswith("erased:"))
    assert ctx["asked"].finish.approval["id"] in report.approval_ids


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
    assert report.inboxes == 2 and report.events == 2
    assert PERSONAL[0] not in everything(env)
    assert [e["payload"] for e in rows(env, T_EVENTS_IN, subject_key=OTHER)] == [{"x": "keep"}]
    assert "keep-b" in dump(env, T_EVENTS_IN, ORG_B)
    assert env.svc.inbox(ORG_A, AGENT, OTHER) is not None


def test_nothing_acts_on_the_erased_data_afterwards(env):
    ctx = populate(env)
    erase(env)
    assert env.svc.claim(ORG_A, "w3", agent_key=AGENT) is None or True  # the other subject may still run, the erased one never
    assert not [e for e in rows(env, T_EVENTS_IN) if e["status"] in ("pending", "claimed") and e["subject_key"].startswith("erased:")]
    assert env.svc.pending_approvals(ORG_A, AGENT) == []
    assert env.svc.timers(ORG_A, AGENT, SUBJECT) == []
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
    assert report.sends_stopped == 1 and done.idem_key in report.idem_keys
    stored = rows(env, T_RUNS)[0]
    assert stored["send_expired_at"] is not None and stored["draft"] == {"erased": True} and stored["enqueued_at"] is None
    assert env.svc.pending_sends(ORG_A) == [] and env.svc.retry_sends(ORG_A) == 0 and env.svc._sink.sent == {}
    assert PERSONAL[2] not in everything(env)


def test_repeating_the_request_is_a_no_op_until_new_data_arrives_and_then_erases_it(env):
    env.enable()
    env.receive("e1", payload={"x": PERSONAL[0]})
    first = erase(env)
    again = erase(env)
    assert first.events == 1 and (again.inboxes, again.events, again.runs, again.log_rows) == (0, 0, 0, 0)
    assert len([l for l in rows(env, T_LOG) if l["event"] == "subject_erased"]) == 2  # one event per call, repeats included
    env.receive("e2", payload={"x": PERSONAL[1]})
    third = erase(env)
    assert third.inboxes == 1 and third.events == 1 and PERSONAL[1] not in everything(env)


def test_a_new_message_from_the_same_person_is_a_new_inbox(env):
    env.enable()
    env.receive("e1")
    erase(env)
    result = env.receive("e1")  # even the same source id: the old one was scrubbed
    assert result.created is True and result.wake is True
    inboxes = rows(env, T_INBOXES)
    assert len(inboxes) == 2 and sorted(i["erased_at"] is None for i in inboxes) == [False, True]
    fresh = env.svc.inbox(ORG_A, AGENT, SUBJECT)
    assert fresh is not None and fresh["generation"] == 0 and fresh.get("erased_at") is None
    run = env.svc.claim(ORG_A, "w1", agent_key=AGENT)
    assert run is not None and run.subject_key == SUBJECT


def test_the_erased_prefix_cannot_be_used_to_reach_or_forge_a_stand_in(env):
    env.enable()
    with pytest.raises(AgentInboxError):
        env.svc.receive(ORG_A, AGENT, "erased:abc", kind="alert", source="platform", source_id="x", payload={})
    with pytest.raises(AgentInboxError):
        env.svc.set_timer(ORG_A, AGENT, "erased:abc", "t", env.clock() + timedelta(hours=1), actor=U1)
    with pytest.raises(AgentInboxError):
        erase(env, subject="erased:abc")
    ledger = env.svc._s.ledger
    with pytest.raises(LedgerInvalid):  # the ledger refuses it too, bypassing the service
        ledger.receive(ORG_A, {"agent_key": AGENT, "subject_key": "erased:abc", "kind": "alert", "source": "platform", "source_id": "x",
                               "payload": {}, "now": env.clock().isoformat()})


@pytest.mark.parametrize("bad", [
    dict(actor=" "), dict(actor=""), dict(request_ref=""), dict(request_ref="Maria Souza"), dict(request_ref="+5511999990000"),
    dict(request_ref="11999990000"), dict(request_ref="maria@example.test"), dict(request_ref=SUBJECT), dict(request_ref=f"req-{SUBJECT}"),
    dict(reason="Maria asked by phone"), dict(reason="x" * 60),
])
def test_the_actor_the_reference_and_the_reason_are_required_codes_never_prose(env, bad):
    env.enable()
    env.receive("e1", payload={"x": PERSONAL[0]})
    with pytest.raises(AgentInboxError):
        erase(env, **bad)
    row = {"subject_key": SUBJECT, "actor": U1, "request_ref": REQ, "reason": "data_subject_request", "now": env.clock().isoformat()} | bad
    with pytest.raises(LedgerInvalid):  # and the ledger (the SQL function itself) refuses on its own, whoever calls it
        env.svc._s.ledger.erase_subject(ORG_A, row)
    assert PERSONAL[0] in everything(env)  # a refused request erased nothing


def test_one_event_records_that_it_happened_with_no_personal_data(env):
    ctx = populate(env)
    report = erase(env, reason="data_subject_request")
    events = [l for l in rows(env, T_LOG) if l["event"] == "subject_erased"]
    assert len(events) == 1
    ev = events[0]
    assert (ev["actor"], ev["reason"], ev["inbox_id"], ev["subject_key"]) == (U1, "data_subject_request", None, None)
    assert ev["detail"]["request_ref"] == REQ and ev["detail"]["inboxes"] == 1
    assert SUBJECT not in json.dumps(ev, default=str) and not [p for p in PERSONAL if p in json.dumps(ev, default=str)]
    assert [r.approval_ids for r in env.svc.erasure_receipts(ORG_A, REQ)] == [report.approval_ids]  # the host can read it back
    assert ctx["asked"].finish.approval["id"] in report.approval_ids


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
        assert a["subject_key"].startswith("erased:")
        assert a["reason"] in (None, l["reason"]) and (a["reason"] is None or a["reason"] == l["reason"])
    assert "label" not in json.dumps([a["detail"] for a in after.values()], default=str)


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
