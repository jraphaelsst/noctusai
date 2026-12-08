"""Stage 2, part 2b: retry backoff and the last attempt alone (P3), batch / payload / age limits (P4), the sends dispatcher (P8), the one
approval door (P9), the per-agent daily cap (P10), DB-clock leases and bounded reads (P14). Each runs on the Fake, the Supabase ledger
shim and real SQL."""
from __future__ import annotations

from datetime import timedelta

import pytest

from noctusai_lib.domain.agent_inbox import AgentInboxConfig, AgentInboxError, HandlerResult, SendDecision

from .conftest import AGENT, ORG_A, ORG_B, SUBJECT, U1, Env
from .test_review_findings import claim


def boom(ctx) -> HandlerResult:
    raise RuntimeError("handler broke")


def test_p3_a_failed_event_waits_out_its_backoff_before_it_is_claimable_again(make_env):
    env = make_env(retry_backoff_s=60.0, retry_max_backoff_s=60.0, retry_jitter=False, max_attempts=5)
    env.enable()
    env.receive("e1")
    assert env.svc.run_next(boom, "w1", org_id=ORG_A).status == "failed"
    assert claim(env, "w2") is None  # inside the backoff window
    env.clock.advance(30)
    assert claim(env, "w2") is None
    env.clock.advance(31)
    assert [e.source_id for e in claim(env, "w3").events] == ["e1"]


def test_p3_the_backoff_grows_and_is_capped(make_env):
    env = make_env(retry_backoff_s=10.0, retry_multiplier=2.0, retry_max_backoff_s=25.0, retry_jitter=False, max_attempts=9)
    env.enable()
    env.receive("e1")
    waits = []
    for n in range(3):
        env.svc.run_next(boom, f"w{n}", org_id=ORG_A)
        ev = env.svc.events(ORG_A, AGENT, status="pending")[0]
        waits.append(round((_ts(ev["retry_at"]) - env.clock.now).total_seconds()))
        env.clock.advance(60)
    assert waits == [10, 20, 25]


def _ts(v):
    from noctusai_lib.domain.agent_inbox.store import parse_ts
    return parse_ts(v)


def test_p3_an_event_on_its_last_attempt_runs_alone_and_a_poison_one_goes_dead_without_its_neighbours(make_env):
    env = make_env(max_attempts=2)
    env.enable()
    env.receive("poison")
    assert env.svc.run_next(boom, "w1", org_id=ORG_A).status == "failed"  # attempt 1 of 2 used
    env.receive("healthy-1")
    env.receive("healthy-2")
    run = claim(env, "w2")
    assert [e.source_id for e in run.events] == ["poison"]  # its last attempt: alone
    env.svc.fail(run, "handler_error")
    assert [e["source_id"] for e in env.svc.dead_events(ORG_A)] == ["poison"]
    assert sorted(e.source_id for e in claim(env, "w3").events) == ["healthy-1", "healthy-2"]


def test_p3_the_report_counts_dead_events(make_env):
    env = make_env(max_attempts=1)
    env.enable()
    env.receive("e1")
    env.svc.run_next(boom, "w1", org_id=ORG_A)
    env.clock.advance(1)
    rep = env.svc.report(ORG_A, since=env.clock.now - timedelta(days=1), until=env.clock.now + timedelta(days=1))
    assert rep["agents"][0]["dead_events"] == 1


def test_p4_a_run_takes_at_most_max_batch_events(make_env):
    env = make_env(max_batch_events=3)
    env.enable()
    for i in range(5):
        env.receive(f"e{i}")
    assert [e.source_id for e in claim(env, "w1").events] == ["e0", "e1", "e2"]
    assert claim(env, "w2") is None  # the lease is held; the rest wait for the next run


def test_p4_the_rest_of_a_capped_batch_runs_next(make_env):
    env = make_env(max_batch_events=2)
    env.enable()
    for i in range(3):
        env.receive(f"e{i}")
    first = env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A)
    second = env.svc.run_next(env.quiet_handler, "w2", org_id=ORG_A)
    assert (len(first.run.events), len(second.run.events)) == (2, 1)


def test_p4_a_payload_over_the_limit_is_refused_by_receive_and_by_set_timer(make_env):
    env = make_env(max_payload_bytes=200)
    env.enable()
    with pytest.raises(AgentInboxError) as e:
        env.receive("big", payload={"blob": "x" * 500})
    assert e.value.code == "carga_grande_demais"
    assert env.svc.events(ORG_A, AGENT) == []
    with pytest.raises(AgentInboxError):
        env.svc.set_timer(ORG_A, AGENT, SUBJECT, "t", env.clock.now + timedelta(minutes=5), payload={"blob": "x" * 500})
    env.receive("small", payload={"a": 1})


def test_p4_a_pending_event_older_than_the_age_limit_goes_dead_and_is_not_run(make_env):
    env = make_env(max_event_age_s=3600)
    env.enable()
    env.receive("old")
    env.clock.advance(7200)
    env.receive("fresh")
    run = claim(env, "w1")
    assert [e.source_id for e in run.events] == ["fresh"]
    dead = env.svc.dead_events(ORG_A)
    assert [d["source_id"] for d in dead] == ["old"]
    assert [h["reason"] for h in env.svc.history(ORG_A, AGENT) if h["event"] == "event_dead"] == ["event_too_old"]


def _send(env: Env, source_id: str):
    env.receive(source_id)
    env.decider._queue.append(SendDecision("send", "tell them", draft={"text": f"hi {source_id}"}))


def test_p8_retry_sends_goes_row_by_row_across_all_orgs_and_one_bad_row_does_not_stop_the_rest(make_env):
    env = make_env()
    for org in (ORG_A, ORG_B):
        env.enable(org)
    real = env.sink.enqueue
    calls = []

    def flaky(*a, **kw):
        calls.append(kw.get("org_id") or a[0])
        if len(calls) == 1:
            raise RuntimeError("sink down")
        return real(*a, **kw)

    env.sink.enqueue = flaky
    for org in (ORG_A, ORG_B):
        env.clock.advance(1)
        env.svc.receive(org, AGENT, SUBJECT, kind="alert", source="platform", source_id=f"s-{org[:4]}")
        env.decider._queue.append(SendDecision("send", "x", draft={"text": "hi"}))
        env.svc.run_next(env.quiet_handler, "w1", org_id=org)
    env.sink.enqueue = real
    assert len(env.svc.pending_sends(ORG_A)) + len(env.svc.pending_sends(ORG_B)) >= 1
    assert env.svc.retry_sends() >= 1  # no org given: every org
    assert env.svc.pending_sends(ORG_A) == [] and env.svc.pending_sends(ORG_B) == []


def test_p8_a_held_send_older_than_the_limit_is_expired_never_sent_stale(make_env):
    env = make_env(send_max_age_s=3600)
    env.enable()
    env.receive("e1")
    env.decider._queue.append(SendDecision("send", "x", draft={"text": "hi"}))
    real = env.sink.enqueue
    env.sink.enqueue = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("down"))
    env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A)
    env.sink.enqueue = real
    env.clock.advance(7200)
    assert env.svc.retry_sends() == 0
    assert env.svc.pending_sends(ORG_A) == [] and env.sink.sent == {}
    assert "send_expired" in [h["event"] for h in env.svc.history(ORG_A, AGENT)]


def test_p9_a_decision_needs_an_actor(env):
    env.enable(send_mode="approval")
    env.receive("e1")
    env.decider._queue.append(SendDecision("needs_approval", "ok?", draft={"text": "t"}, summary={"a": 1}, approval_ttl_s=3600))
    approval = env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A).finish.approval
    for bad in ("", "  ", None):
        with pytest.raises(AgentInboxError):
            env.svc.decide_approval(ORG_A, approval["id"], approve=True, actor_id=bad)
    assert env.svc.decide_approval(ORG_A, approval["id"], approve=True, actor_id=U1) is not None


def test_p9_an_expired_approval_is_closed_in_the_approvals_organ_by_the_sweep(env):
    env.enable(send_mode="approval")
    env.receive("e1")
    env.decider._queue.append(SendDecision("needs_approval", "ok?", draft={"text": "t"}, summary={"a": 1}, approval_ttl_s=60))
    approval = env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A).finish.approval
    env.clock.advance(120)
    out = env.svc.sweep(ORG_A)
    assert out["expired_approvals"] == 1
    from noctusai_lib.domain.agent_inbox.types import APPROVAL_SUBJECT_KIND
    assert env.approvals.state(ORG_A, APPROVAL_SUBJECT_KIND, approval["id"]).status == "rejected"


def test_p10_the_daily_cap_counts_per_org_and_agent_across_inboxes(make_env):
    env = make_env(daily_run_cap=10, agent_daily_run_cap=2)
    env.enable()
    for n, subject in enumerate(("s1", "s2", "s3")):
        env.clock.advance(1)
        env.svc.receive(ORG_A, AGENT, subject, kind="alert", source="platform", source_id=f"e{n}")
    ran = [env.svc.run_next(env.quiet_handler, f"w{n}", org_id=ORG_A) for n in range(3)]
    assert [r is not None for r in ran] == [True, True, False]
    env.clock.advance(13 * 3600)
    assert env.svc.run_next(env.quiet_handler, "w9", org_id=ORG_A) is not None


def test_p10_the_switch_sets_its_own_agent_cap(make_env):
    env = make_env(daily_run_cap=10, agent_daily_run_cap=100)
    env.enable(daily_cap=1)
    env.clock.advance(1)
    env.svc.receive(ORG_A, AGENT, "s1", kind="alert", source="platform", source_id="a")
    env.svc.receive(ORG_A, AGENT, "s2", kind="alert", source="platform", source_id="b")
    assert env.svc.run_next(env.quiet_handler, "w1", org_id=ORG_A) is not None
    assert env.svc.run_next(env.quiet_handler, "w2", org_id=ORG_A) is None


def test_p14_reads_are_bounded_and_a_limit_is_validated(make_env):
    env = make_env(read_limit=2, max_read_limit=3)
    env.enable()
    for i in range(4):
        env.receive(f"e{i}")
    assert len(env.svc.events(ORG_A, AGENT)) == 2
    assert len(env.svc.events(ORG_A, AGENT, limit=3)) == 3
    for bad in (0, 4, -1):
        with pytest.raises(AgentInboxError):
            env.svc.events(ORG_A, AGENT, limit=bad)


def test_p14_ledger_refusals_are_app_exceptions(env):
    from noctusai_lib.primitives.exceptions import AppException
    from noctusai_lib.domain.agent_inbox import LeaseLost, TimerNotFound
    assert issubclass(LeaseLost, AppException) and issubclass(TimerNotFound, AppException)
    with pytest.raises(AppException) as e:
        env.svc.cancel_timer(ORG_A, "00000000-0000-4000-8000-000000000000")
    assert e.value.status_code == 404


def test_p14_with_the_db_clock_the_host_clock_cannot_extend_a_lease(kind):
    from .conftest import build_env
    if kind == "fake":
        pytest.skip("the Fake has no database clock; the real SQL leg proves it")
    env = build_env(mode=kind, lease_clock="db", retry_backoff_s=0.0)
    env.enable()
    env.receive("e1")
    run = claim(env)
    assert run is not None
    env.clock.advance(10 * 365 * 86400)  # the host's clock jumps ten years: the lease still stands on the DB's
    assert claim(env, "w2") is None
    if env.pg is not None:
        env.pg.close()
