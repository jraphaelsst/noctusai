"""The platform watch end to end on Fakes: what it collects, what it decides, and what can (not) leave.

The organs run on their Fake stores and `notify_owner` runs for real on Fake transports, so a test that says "nothing was sent" is
looking at the transports, not at a mock of our own code.
"""
from __future__ import annotations

import asyncio
import inspect
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from functools import partial
from types import SimpleNamespace

import pytest

from noctusai_lib.api.scheduler import SkipRun
from noctusai_lib.domain.agent_inbox import ProviderNotSent, ProviderRefused, ProviderUncertain, ResolvedSend
from noctusai_lib.domain.notification_catalog import (
    FakeNotificationGate, FakeOwnerEmailTransport, FakeOwnerLineTransport, FakeOwnerRecipientSource, OwnerRecipient, notify_owner,
)
from noctusai_lib.domain.notification_catalog.owner_line import REASON_NOT_INSTALLED
from noctusai_lib.testing import MockSupabaseClient

from app import notification_kinds as kinds
from app.services.agent_host import wiring
from app.services.platform_watch import sources, spec as watch_spec
from app.services.platform_watch.job import run_tick
from app.services.platform_watch.owner_provider import make_owner_provider
from app.services.platform_watch.rules import DAILY_LIMIT
from app.services.platform_watch.sources import AGENT_KEY, Candidate

PEPPER = "p" * 20
NOW = datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)
OWNER_EMAIL = "dono@example.test"


class Clock:
    def __init__(self, start: datetime = NOW) -> None:
        self.t = start

    def __call__(self) -> datetime:
        return self.t

    def advance(self, **kw) -> None:
        self.t += timedelta(**kw)


def err_row(job="sw_tick", product="social-wiring", ago=timedelta(minutes=3), when=None, rid=1, error="RuntimeError: boom"):
    return {"id": rid, "product": product, "job": job, "status": "error", "error": error,
            "started_at": ((when or NOW) - ago).isoformat()}


def routine(job="sw_tick", product="social-wiring", status="error", last=timedelta(minutes=3), interval=300, seen=timedelta(days=3), at=NOW):
    return {"product": product, "job": job, "cron": None, "interval_seconds": interval, "timezone": "America/Sao_Paulo",
            "misfire_grace_time": 30, "last_seen_at": (at - seen).isoformat(), "last_started_at": (at - last).isoformat(), "last_status": status}


class World:
    """A Fake host + Fake transports + a mock database, with the knobs a scenario turns."""

    def __init__(self, mode: str = "auto", *, enabled: bool = True, notify=None) -> None:
        self.clock = Clock()
        self.db = MockSupabaseClient()
        self.db.set_table_data("products", [{"slug": "social-wiring", "ativo": True}, {"slug": "erp-imobiliario", "ativo": False}])
        self.db.set_table_data("scheduler_runs", [])
        self.live: dict[str, str] = {}   # job -> status of its latest run; a live routine keeps running on its interval
        self.mail, self.line = FakeOwnerEmailTransport(), FakeOwnerLineTransport()
        self.notify = notify or partial(
            notify_owner, gate=FakeNotificationGate("core"), recipients=FakeOwnerRecipientSource([OwnerRecipient("+5511900000000", email=OWNER_EMAIL)]),
            transport=self.line, email_transport=self.mail)
        # `lease_clock="host"`: the Fake store judges timers on OUR clock (production leaves the database clock in charge)
        self.host = wiring.build_host(AGENT_KEY, db=self.db, pepper=PEPPER, use_fake=True, clock=self.clock, spec=watch_spec.make_spec(self.notify),
                                      config=replace(watch_spec.CONFIG, lease_clock="host"))
        if enabled:
            self.host.inbox.set_switch(self.host.org_id, AGENT_KEY, True, actor="owner-test", reason="test", send_mode=mode)

    def set_routines(self, rows) -> None:
        self.live = {}
        self.db.set_rpc_data("platform_watch_routines", rows)

    def errors(self, rows) -> None:
        self.db.set_table_data("scheduler_runs", rows)

    def tick(self) -> dict:
        if self.live:  # re-stamp against the clock: a routine that is merely failing keeps running on its interval
            self.db.set_rpc_data("platform_watch_routines", [routine(job=j, status=st, at=self.clock.t) for j, st in self.live.items()])
        return asyncio.run(run_tick(db=self.db, pepper=PEPPER, clock=self.clock, host=self.host))

    def runs(self, subject=None):
        return self.host.inbox.runs(self.host.org_id, AGENT_KEY, subject, limit=200)

    def reasons(self):
        return sorted(str(r.get("reason")) for r in self.runs() if r.get("outcome"))

    def fail_one(self, job="sw_tick", status="error") -> None:
        self.errors([err_row(job=job, when=self.clock.t)])
        self.live[job] = status

    def confirm(self) -> dict:
        """First tick files the event (the watch waits); sixteen minutes later the timer fires and the verdict is reached."""
        self.tick()
        self.clock.advance(minutes=16)
        return self.tick()


# -- S3: what is collected ---------------------------------------------------------------------------------------------------
AWAKE = {"social-wiring", "core"}


def test_the_same_failure_read_twice_or_by_overlapping_windows_is_one_event():
    rows = [err_row(rid=1), err_row(rid=2, ago=timedelta(minutes=2))]
    first = sources.failed_routine_events(rows, AWAKE, NOW - timedelta(hours=2))
    later = sources.failed_routine_events(rows, AWAKE, NOW - timedelta(hours=1, minutes=55))  # the next tick's overlapping window
    assert len(first) == 1 and [c.source_id for c in first] == [c.source_id for c in later]
    assert first[0].payload["since"] == min(r["started_at"] for r in rows) or first[0].payload["since"].startswith("2026-12-08T11:57")


def test_many_errors_in_one_hour_are_one_event_and_a_new_hour_is_a_new_one():
    same_hour = [err_row(rid=i, ago=timedelta(minutes=i)) for i in range(1, 6)]
    assert len(sources.failed_routine_events(same_hour, AWAKE, NOW - timedelta(hours=2))) == 1
    two_hours = same_hour + [err_row(rid=9, ago=timedelta(minutes=70))]
    assert len(sources.failed_routine_events(two_hours, AWAKE, NOW - timedelta(hours=2))) == 2


def test_an_asleep_product_is_never_collected():
    rows = [err_row(product="erp-imobiliario")]
    assert sources.failed_routine_events(rows, AWAKE, NOW - timedelta(hours=2)) == []
    assert sources.missing_routine_events([routine(product="erp-imobiliario", last=timedelta(days=2))], AWAKE, NOW) == []


def test_the_watchs_own_tick_job_is_never_collected():
    assert sources.failed_routine_events([err_row(product="core", job=sources.TICK_JOB)], AWAKE, NOW - timedelta(hours=2)) == []
    assert sources.missing_routine_events([routine(product="core", job=sources.TICK_JOB, last=timedelta(days=2))], AWAKE, NOW) == []


def test_a_routine_that_did_not_run_is_a_missing_event_with_a_stable_id():
    late = [routine(status="ok", last=timedelta(hours=3))]
    a = sources.missing_routine_events(late, AWAKE, NOW)
    b = sources.missing_routine_events(late, AWAKE, NOW + timedelta(minutes=5))
    assert len(a) == 1 and a[0].source_id == b[0].source_id and a[0].payload["kind"] == "faltou"


def test_three_missing_routines_of_one_product_add_one_product_event():
    late = [routine(job=f"j{i}", status="ok", last=timedelta(hours=3)) for i in range(3)]
    missing = sources.missing_routine_events(late, AWAKE, NOW)
    stopped = sources.stopped_product_events(missing)
    assert len(missing) == 3 and [c.subject for c in stopped] == ["produto:social-wiring"]
    assert sources.stopped_product_events(missing[:2]) == []


def test_the_collection_costs_three_reads():
    w = World()
    w.db.table_calls = []
    seen = []
    real = w.db.table
    w.db.table = lambda name: (seen.append(name), real(name))[1]
    sources.collect(sources.SupabaseWatchReader(w.db), NOW)
    assert seen == ["products", "scheduler_runs"] and [c[0] for c in w.db.rpc_calls] == ["platform_watch_routines"]


# -- the receive side: idempotent ----------------------------------------------------------------------------------------
def test_receiving_the_same_candidate_twice_makes_one_event():
    w = World()
    cand = Candidate("rotina:social-wiring:sw_tick", "scheduler_runs", "social-wiring:sw_tick:erro:20261208T11", {"kind": "erro", "product": "social-wiring", "job": "sw_tick", "since": NOW.isoformat(), "error": ""})
    kw = dict(kind="alert", source=cand.source, source_id=cand.source_id, payload=dict(cand.payload))
    one = w.host.inbox.receive(w.host.org_id, AGENT_KEY, cand.subject, **kw)
    two = w.host.inbox.receive(w.host.org_id, AGENT_KEY, cand.subject, **kw)
    assert one.created and not two.created
    assert len(w.host.inbox.events(w.host.org_id, AGENT_KEY, cand.subject, limit=50)) == 1


# -- ships OFF -------------------------------------------------------------------------------------------------------------
def test_off_collects_nothing_runs_nothing_and_sends_nothing():
    w = World(enabled=False)
    w.fail_one()
    reads = []
    real = w.db.table
    w.db.table = lambda name: (reads.append(name), real(name))[1]
    with pytest.raises(SkipRun):
        w.tick()
    w.clock.advance(minutes=20)
    with pytest.raises(SkipRun):
        w.tick()
    assert reads == [] and w.db.rpc_calls == []                              # not even a read of the ledger
    assert w.host.inbox.events(w.host.org_id, AGENT_KEY, limit=50) == [] and w.runs() == []
    assert w.mail.sent == [] and w.line.sent == []


def test_the_real_path_skips_before_it_needs_the_pepper_and_is_loud_once_on():
    db = MockSupabaseClient()
    db.set_table_data("ain_switches", [])
    with pytest.raises(SkipRun):                                              # off + no pepper: silent, the agent is not on
        asyncio.run(run_tick(db=db, pepper="", clock=Clock()))
    db.set_table_data("ain_switches", [{"org_id": wiring.host_org_id(AGENT_KEY), "agent_key": AGENT_KEY, "enabled": True, "send_mode": "quiet"}])
    with pytest.raises(wiring.PepperMissing) as err:                          # on + no pepper: loud, naming the key
        asyncio.run(run_tick(db=db, pepper="", clock=Clock()))
    assert "AGENT_INBOX_TOMBSTONE_PEPPER" in str(err.value)


# -- the verdicts ----------------------------------------------------------------------------------------------------------
def test_a_failure_that_persists_is_emailed_once_to_the_owner_only_by_email():
    w = World(mode="auto")
    w.fail_one()
    w.confirm()
    ((to, assunto, texto),) = w.mail.sent
    assert to == OWNER_EMAIL and "sw_tick" in assunto and "social-wiring" in texto
    assert w.line.sent == []                                                 # never WhatsApp


def test_a_recovery_within_fifteen_minutes_stays_quiet():
    w = World(mode="auto")
    w.fail_one()
    w.tick()
    w.live["sw_tick"] = "ok"                                                  # it ran fine in the meantime
    w.clock.advance(minutes=16)
    w.tick()
    assert w.mail.sent == [] and "recuperou" in w.reasons() and "aguardando_confirmacao" in w.reasons()


def test_the_event_waits_fifteen_minutes_before_anyone_is_told():
    w = World(mode="auto")
    w.fail_one()
    w.tick()
    w.clock.advance(minutes=10)
    w.tick()
    assert w.mail.sent == []


def test_quiet_mode_never_sends_and_records_what_it_would_have_sent():
    w = World(mode="quiet")
    w.fail_one()
    w.confirm()
    assert w.mail.sent == [] and w.line.sent == []
    assert "avisaria:ainda_falhando" in w.reasons()
    assert [m for m in w.host.outbox.listar(w.host.org_id, limit=50)] == []


def test_a_product_that_falls_asleep_before_the_verdict_gets_no_message():
    w = World(mode="auto")
    w.fail_one()
    w.tick()
    w.db.set_table_data("products", [{"slug": "social-wiring", "ativo": False}])
    w.clock.advance(minutes=16)
    w.tick()
    assert w.mail.sent == [] and "produto_adormecido" in w.reasons()


def test_one_subject_is_told_at_most_once_in_24h():
    w = World(mode="auto")
    w.fail_one()
    w.confirm()
    w.clock.advance(hours=1)                                                  # a NEW hour of the same failure: a new event
    w.fail_one()
    w.confirm()
    assert len(w.mail.sent) == 1 and "ja_avisado" in w.reasons()


def test_the_24h_rule_also_counts_in_quiet_mode():
    w = World(mode="quiet")
    w.fail_one()
    w.confirm()
    w.clock.advance(hours=1)
    w.fail_one()
    w.confirm()
    assert w.reasons().count("avisaria:ainda_falhando") == 1 and "ja_avisado" in w.reasons()


def test_a_lost_email_does_not_silence_the_next():
    calls = {"n": 0}
    real = partial(notify_owner, gate=FakeNotificationGate("core"), recipients=FakeOwnerRecipientSource([OwnerRecipient("+5511900000000", email=OWNER_EMAIL)]),
                   transport=FakeOwnerLineTransport(), email_transport=FakeOwnerEmailTransport())

    def flaky(*a, **k):
        calls["n"] += 1
        return SimpleNamespace(status="failed", reason="timeout") if calls["n"] == 1 else real(*a, **k)

    w = World(mode="auto", notify=flaky)
    w.fail_one()
    w.confirm()                                                               # the first attempt is lost (uncertain, dead)
    assert w.mail.sent == [] and calls["n"] == 1
    w.clock.advance(hours=1)
    w.fail_one()
    w.confirm()
    assert calls["n"] == 2 and "ja_avisado" not in w.reasons()                # the lost one did not count as "told"


def test_at_most_five_emails_in_24h():
    w = World(mode="auto")
    for i in range(6):
        w.fail_one(job=f"job{i}")
        w.confirm()
    assert DAILY_LIMIT == 5                                                   # the owner's number, pinned here on purpose
    assert len(w.mail.sent) == 5 and "limite_diario" in w.reasons()


def test_two_ticks_at_once_send_once():
    w = World(mode="auto")
    w.fail_one()
    w.tick()
    w.clock.advance(minutes=16)

    async def both():
        return await asyncio.gather(run_tick(db=w.db, pepper=PEPPER, clock=w.clock, host=w.host),
                                    run_tick(db=w.db, pepper=PEPPER, clock=w.clock, host=w.host))

    asyncio.run(both())
    assert len(w.mail.sent) == 1


# -- the idle tick costs a bounded number of database calls ------------------------------------------------------------------
class _Count:
    def __init__(self, inner, bucket) -> None:
        self._inner, self._bucket = inner, bucket

    def __getattr__(self, name):
        attr = getattr(self._inner, name)
        if not callable(attr):
            return attr

        def counted(*a, **k):
            self._bucket.append(name)
            return attr(*a, **k)
        return counted


def test_an_idle_tick_makes_a_bounded_number_of_database_calls():
    w = World(mode="auto")
    organ_calls: list[str] = []
    for part in ("tables", "ledger"):  # the store is a frozen pair; count every call that goes through either half
        object.__setattr__(w.host.store, part, _Count(getattr(w.host.store, part), organ_calls))
    reads: list[str] = []
    real = w.db.table
    w.db.table = lambda name: (reads.append(name), real(name))[1]
    w.tick()                                                                  # idle: nothing failing, nothing due
    assert len(reads) + len(w.db.rpc_calls) == 3                              # exactly the collection
    # the organ's own housekeeping, pinned exactly: the switch read, timers, sweep, pending sends, one claim (the drain adds ~1 outbox call)
    assert organ_calls == ["select", "timers_fire", "sweep", "sends_pending", "claim"], organ_calls


# -- the provider: one way out, mapped statuses ------------------------------------------------------------------------------
def test_the_provider_takes_no_recipient():
    assert list(inspect.signature(make_owner_provider()).parameters) == ["send", "idem_key"]
    assert list(inspect.signature(make_owner_provider).parameters) == ["notify"]


@pytest.mark.parametrize("status,reason,expected", [
    ("sent", None, None), ("partial", None, None),
    ("suppressed", "desligado pelo dono", ProviderRefused), ("no_recipient", "x", ProviderRefused),
    ("failed", REASON_NOT_INSTALLED, ProviderNotSent), ("failed", "leitura falhou: Boom", ProviderNotSent),
    ("failed", "timeout no envio", ProviderUncertain),
])
def test_each_notify_status_maps_to_one_provider_result(status, reason, expected):
    got = []

    def notify(product, kind, texto, **kw):
        got.append((product, kind, kw))
        return SimpleNamespace(status=status, reason=reason)

    send = ResolvedSend("r1", AGENT_KEY, "s", {"assunto": "A", "texto": "T"}, 0, None, "k")
    provider = make_owner_provider(notify)
    if expected is None:
        provider(send, "k")
    else:
        with pytest.raises(expected):
            provider(send, "k")
    assert got == [("core", kinds.KIND_VIGIA_PLATAFORMA, {"assunto": "A"})]   # the declared internal kind, no recipient argument


def test_the_kind_is_declared_internal_and_email_only():
    from noctusai_lib.domain.notification_catalog import declared_kinds

    (k,) = [k for k in declared_kinds("core") if k.kind == kinds.KIND_VIGIA_PLATAFORMA]
    assert k.canais == ("email",) and k.audiencia == "interno"


# -- the scheduler job ----------------------------------------------------------------------------------------------------------
def test_the_job_is_registered_every_five_minutes_and_is_the_name_the_watch_excludes():
    from noctusai_lib.api.scheduler import job_specs

    from app import scheduler as core_scheduler

    core_scheduler.configure()
    (spec,) = [j for j in job_specs() if j.job == core_scheduler.AGENT_INBOX_TICK_JOB]
    assert spec.interval_seconds == 300
    assert core_scheduler.AGENT_INBOX_TICK_JOB == sources.TICK_JOB


def test_the_job_with_no_switch_row_skips_and_never_needs_a_pepper():
    from app import scheduler as core_scheduler

    db = MockSupabaseClient()
    db.set_table_data("ain_switches", [])
    with pytest.raises(SkipRun):
        asyncio.run(core_scheduler.agent_inbox_tick_job(db=db, pepper=""))
