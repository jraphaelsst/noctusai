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
from noctusai_lib.domain.notification_catalog.owner_line import REASON_NO_EMAIL_TRANSPORT, REASON_NOT_INSTALLED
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


class _TrimQuery:
    def __init__(self, query) -> None:
        self._q, self._cols = query, None

    def select(self, cols="*", *a, **k):
        self._cols = None if cols.strip() == "*" else {c.strip() for c in cols.split(",")}
        self._q = self._q.select(cols, *a, **k)
        return self

    def execute(self):
        res = self._q.execute()
        if self._cols is not None and res.data is not None:
            res.data = [{k: v for k, v in row.items() if k in self._cols} for row in res.data]
        return res

    def __getattr__(self, name):
        attr = getattr(self._q, name)
        if not callable(attr):
            return attr

        def chained(*a, **k):
            out = attr(*a, **k)
            return self if out is self._q else out
        return chained


class TrimDB:
    """The mock database, but a `select(cols)` returns only `cols` -- as PostgREST does. The plain mock returns whole rows, which hid a
    column the code forgot to select (the watch read `status` it never asked for, so on the real database it saw no failure at all)."""

    def __init__(self, inner: MockSupabaseClient) -> None:
        self._inner = inner

    def table(self, name):
        return _TrimQuery(self._inner.table(name))

    def __getattr__(self, name):
        return getattr(self._inner, name)


class World:
    """A Fake host + Fake transports + a mock database, with the knobs a scenario turns."""

    def __init__(self, mode: str = "auto", *, enabled: bool = True, notify=None) -> None:
        self.clock = Clock()
        self.db = TrimDB(MockSupabaseClient())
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
    stopped = sources.stopped_product_events(missing, NOW)
    assert len(missing) == 3 and [c.subject for c in stopped] == ["produto:social-wiring"]
    assert sources.stopped_product_events(missing[:2], NOW) == []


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


def test_a_switch_row_that_is_off_skips_and_never_needs_a_pepper():
    db = MockSupabaseClient()
    db.set_table_data("ain_switches", [{"org_id": wiring.host_org_id(AGENT_KEY), "agent_key": AGENT_KEY, "enabled": False, "send_mode": "quiet"}])
    with pytest.raises(SkipRun):                                              # a row that exists but is off is off, not "on with no pepper"
        asyncio.run(run_tick(db=db, pepper="", clock=Clock()))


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


def _file_event_directly(w, job="sw_tick", sid="social-wiring:sw_tick:erro:20261208T18", kind="erro"):
    """An event for a subject that was already told, filed past the collection's own filter (an event that was pending before the mail left)."""
    w.host.inbox.receive(w.host.org_id, AGENT_KEY, f"rotina:social-wiring:{job}", kind="alert", source="scheduler_runs", source_id=sid,
                         payload={"kind": kind, "product": "social-wiring", "job": job, "since": w.clock.t.isoformat(), "error_class": ""})


def test_one_subject_is_told_at_most_once_in_24h():
    w = World(mode="auto")
    w.fail_one()
    w.confirm()
    w.clock.advance(hours=1)                                                  # a NEW hour of the same failure
    w.fail_one()
    w.confirm()
    assert len(w.mail.sent) == 1
    assert len([e for e in w.host.inbox.events(w.host.org_id, AGENT_KEY, limit=50) if e["kind"] != "timer"]) == 1  # F5: no new event is filed


def test_a_pending_event_of_a_subject_told_meanwhile_ends_ja_avisado():
    w = World(mode="auto")
    w.fail_one()
    w.confirm()
    _file_event_directly(w)
    w.tick()
    w.clock.advance(minutes=16)
    w.tick()
    assert len(w.mail.sent) == 1 and "ja_avisado" in w.reasons()


def test_the_24h_rule_also_counts_in_quiet_mode():
    w = World(mode="quiet")
    w.fail_one()
    w.confirm()
    _file_event_directly(w)
    w.tick()
    w.clock.advance(minutes=16)
    w.tick()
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
    assert len(w.mail.sent) == 5


def test_twelve_failures_at_once_send_exactly_five():
    """F2: one tick judges up to 20 inboxes BEFORE the drain delivers any, so the limit must count sends that are decided but not delivered."""
    w = World(mode="auto")
    jobs = [f"job{i}" for i in range(12)]
    w.errors([err_row(job=j, rid=i, when=w.clock.t) for i, j in enumerate(jobs)])
    w.live = {j: "error" for j in jobs}
    w.confirm()
    assert len(w.mail.sent) == 5 and w.reasons().count("limite_diario") == 7


def test_a_send_that_ended_dead_is_given_back_to_the_count():
    """A message that went `morta` never left: it must not use up the day's five (but one still waiting for the drain does)."""
    w = World(mode="auto", notify=lambda *a, **k: SimpleNamespace(status="suppressed", reason="x"))   # refused for good: dead letter
    jobs = [f"job{i}" for i in range(7)]
    w.errors([err_row(job=j, rid=i, when=w.clock.t) for i, j in enumerate(jobs)])
    w.live = {j: "error" for j in jobs}
    w.confirm()
    # the first five are decided sends that die in the drain; the sixth and seventh were judged while those were still waiting
    assert w.mail.sent == [] and w.reasons().count("limite_diario") == 2
    w.tick()                                                                  # once the dead letters are given back, the day's count is free again
    w.errors([err_row(job="job9", rid=99, when=w.clock.t)])
    w.live["job9"] = "error"
    w.confirm()
    assert "job9" in repr(w.runs()) and w.reasons().count("limite_diario") == 2


def test_two_ticks_at_once_send_once():
    """Forced overlap: the first tick is parked INSIDE the handler while a second tick runs to the end. What keeps the second out is the
    organ's EVENT CLAIM (the first tick's events are already `claimed`, so the second finds nothing pending) with the unique live-run key
    `uq_ain_runs_live` behind it; the inbox lease alone does NOT (removing only the lease check changes nothing, measured on a scratch copy
    of the organ). One handler call, one e-mail. The parking makes the overlap certain instead of hoping the OS scheduler produces it."""
    import threading

    w = World(mode="auto")
    w.fail_one()
    w.tick()
    w.clock.advance(minutes=16)
    inside, release, calls = threading.Event(), threading.Event(), []
    real = w.host.handler

    def parked(ctx):
        calls.append(ctx.run.run_id)
        inside.set()
        release.wait(5)
        return real(ctx)

    w.host.handler = parked
    first = threading.Thread(target=lambda: asyncio.run(run_tick(db=w.db, pepper=PEPPER, clock=w.clock, host=w.host)))
    first.start()
    assert inside.wait(5)                                                     # the first tick is inside the handler, its events claimed
    asyncio.run(run_tick(db=w.db, pepper=PEPPER, clock=w.clock, host=w.host))  # the second tick, entirely, meanwhile
    release.set()
    first.join(10)
    asyncio.run(run_tick(db=w.db, pepper=PEPPER, clock=w.clock, host=w.host))
    assert len(calls) == 1 and len(w.mail.sent) == 1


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
    assert list(inspect.signature(make_owner_provider).parameters) == ["notify", "asleep"]   # never a recipient


@pytest.mark.parametrize("status,reason,expected", [
    ("sent", None, None), ("partial", None, None),
    ("suppressed", "desligado pelo dono", ProviderRefused), ("no_recipient", "x", ProviderRefused),
    ("failed", REASON_NOT_INSTALLED, ProviderNotSent), ("failed", "leitura falhou: Boom", ProviderNotSent),
    ("failed", REASON_NO_EMAIL_TRANSPORT, ProviderNotSent),                   # no e-mail transport installed: nothing was handed to anybody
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


# -- F1: every read is judged through a reader that returns only the selected columns ------------------------------------------
def test_every_collection_read_survives_a_reader_that_returns_only_the_selected_columns():
    w = World(mode="auto")
    w.fail_one()
    w.set_routines([routine(job="late", status="ok", last=timedelta(hours=3))])
    got = sources.collect(sources.SupabaseWatchReader(w.db), NOW)
    assert {c.payload["kind"] for c in got} == {"erro", "faltou"}


# -- F3: a verdict that is lost, capped or quiet must not silence a routine that STAYS stopped ---------------------------------
def test_a_still_stopped_routine_is_a_new_event_in_the_next_bucket_and_the_same_one_inside_a_bucket():
    late = [routine(status="ok", last=timedelta(hours=40))]
    a = sources.missing_routine_events(late, AWAKE, NOW)
    b = sources.missing_routine_events(late, AWAKE, NOW + timedelta(minutes=5))
    c = sources.missing_routine_events(late, AWAKE, NOW + timedelta(hours=7))
    assert a[0].source_id == b[0].source_id != c[0].source_id


def test_a_routine_that_stays_stopped_is_told_once_the_transport_works_again():
    transport_up = {"on": False}
    real = partial(notify_owner, gate=FakeNotificationGate("core"), recipients=FakeOwnerRecipientSource([OwnerRecipient("+5511900000000", email=OWNER_EMAIL)]),
                   transport=FakeOwnerLineTransport(), email_transport=FakeOwnerEmailTransport())
    mail = FakeOwnerEmailTransport()
    real = partial(notify_owner, gate=FakeNotificationGate("core"), recipients=FakeOwnerRecipientSource([OwnerRecipient("+5511900000000", email=OWNER_EMAIL)]),
                   transport=FakeOwnerLineTransport(), email_transport=mail)

    def notify(*a, **k):
        return real(*a, **k) if transport_up["on"] else SimpleNamespace(status="failed", reason=REASON_NO_EMAIL_TRANSPORT)

    w = World(mode="auto", notify=notify)
    w.set_routines([routine(status="ok", last=timedelta(hours=3))])
    w.live = {}
    for _ in range(12 * 3):                                                   # three hours with no way to send: every attempt is "not sent"
        w.tick()
        w.clock.advance(minutes=5)
    assert mail.sent == []
    transport_up["on"] = True
    for _ in range(12 * 14):                                                  # the transport is back; the routine is still stopped
        w.db.set_rpc_data("platform_watch_routines", [routine(status="ok", last=timedelta(hours=3), at=NOW)])
        w.tick()
        w.clock.advance(minutes=5)
    assert len(mail.sent) >= 1


def test_a_quiet_week_followed_by_auto_still_tells_a_routine_that_stays_stopped():
    w = World(mode="quiet")
    stopped = lambda: w.db.set_rpc_data("platform_watch_routines", [routine(status="ok", last=timedelta(hours=3), at=NOW)])
    for _ in range(12 * 8):
        stopped()
        w.tick()
        w.clock.advance(minutes=5)
    assert w.mail.sent == [] and any(r.startswith("avisaria:") for r in w.reasons())
    w.host.inbox.set_switch(w.host.org_id, AGENT_KEY, True, actor="owner-test", reason="go live", send_mode="auto")
    for _ in range(12 * 8):
        stopped()
        w.tick()
        w.clock.advance(minutes=5)
    assert len(w.mail.sent) >= 1


# -- F4: no free text of an error reaches an event, a timer, a draft or an e-mail ---------------------------------------------
PLANTED = ["ZZTOKEN99887", "5511912345678", "123.456.789-09", "Maria Souza"]


def _everything_stored(w) -> str:
    from noctusai_lib.domain.agent_inbox.store import T_TIMERS

    parts = [repr(w.host.inbox.events(w.host.org_id, AGENT_KEY, limit=200)), repr(w.runs()), repr(w.mail.sent),
             repr(w.host.store.tables.select(T_TIMERS, w.host.org_id)), repr(w.host.outbox.listar(w.host.org_id, limit=100))]
    return " ".join(parts)


def test_no_part_of_an_error_text_reaches_an_event_a_timer_a_draft_or_an_email():
    w = World(mode="auto")
    text = f"ValueError: access_token={PLANTED[0]} falhou para {PLANTED[1]} ({PLANTED[3]}, CPF {PLANTED[2]})"
    w.errors([err_row(when=w.clock.t, error=text)])
    w.live["sw_tick"] = "error"
    w.confirm()
    assert len(w.mail.sent) == 1
    stored = _everything_stored(w)
    for secret in PLANTED + ["falhou para"]:
        assert secret not in stored
    assert "ValueError" in w.mail.sent[0][2]                                  # the class name is all that is kept


@pytest.mark.parametrize("text,expected", [
    ("RuntimeError: boom", "RuntimeError"), ("httpx.HTTPStatusError: Client error", "httpx.HTTPStatusError"),
    ("falhou para 5511912345678", ""), ("5511912345678Error: x", ""), ("some text ValueError: late in the line", ""), ("", ""), (None, ""),
])
def test_only_a_strictly_matched_exception_class_is_kept(text, expected):
    assert sources.error_class(text) == expected


# -- F5: the agent's run budget is not used up by subjects that were already answered ---------------------------------------
def test_chronic_failures_do_not_use_the_run_budget_and_a_new_one_is_judged_when_the_day_frees():
    w = World(mode="auto")
    w.clock.t = NOW.replace(hour=0, minute=0)
    jobs = [f"job{i}" for i in range(6)]
    for step in range(12 * 30):
        js = jobs + (["novo"] if step >= 12 * 10 else [])
        w.errors([err_row(job=j, rid=i, when=w.clock.t, ago=timedelta(minutes=1)) for i, j in enumerate(js)])
        w.live = {j: "error" for j in js}
        w.tick()
        w.clock.advance(minutes=5)
    assert len(w.runs()) < 60                                                 # six chronic failures for 30 h
    assert len(w.mail.sent) >= 6                                              # the sixth and the new one were judged once the limit freed up


# -- F6: approval mode is refused loudly -------------------------------------------------------------------------------------
def test_approval_mode_is_refused_loudly_and_nothing_is_collected():
    from app.services.platform_watch.job import UnsupportedSendMode

    w = World(mode="approval")
    w.fail_one()
    reads = []
    real = w.db.table
    w.db.table = lambda name: (reads.append(name), real(name))[1]
    with pytest.raises(UnsupportedSendMode):
        w.tick()
    assert reads == [] and w.mail.sent == [] and w.host.inbox.events(w.host.org_id, AGENT_KEY, limit=50) == []


# -- F8: a batch with a fired timer AND a new alert judges every one --------------------------------------------------------
def test_a_new_alert_in_the_batch_of_a_fired_timer_gets_its_own_wait_and_both_are_judged():
    w = World(mode="auto")
    w.fail_one()
    w.tick()                                                                  # event A, its timer is due in 15 minutes
    w.clock.advance(minutes=14)
    w.errors([])                                                              # nothing new from the collection: the second alert is filed by hand
    _file_event_directly(w, sid="social-wiring:sw_tick:erro:20261208T13")    # the SAME subject gets a NEW alert
    w.clock.advance(minutes=2)                                                # A's timer fires; the new alert is in the same batch
    w.tick()
    assert len(w.mail.sent) == 1                                              # A was judged and sent
    timers_after = [t for t in w.host.inbox.events(w.host.org_id, AGENT_KEY, "rotina:social-wiring:sw_tick", limit=50) if t["kind"] != "timer"]
    assert len(timers_after) == 2
    from noctusai_lib.domain.agent_inbox.store import T_TIMERS
    pending = [t for t in w.host.store.tables.select(T_TIMERS, w.host.org_id) if t.get("status") == "active"]
    assert len(pending) == 1 and "erro:20261208T13" in repr(pending[0])         # the new alert waits its own fifteen minutes


# -- F9: asleep is re-checked at delivery --------------------------------------------------------------------------------------
def test_the_provider_refuses_a_product_that_fell_asleep_after_the_verdict():
    got = []
    send = ResolvedSend("r1", AGENT_KEY, "s", {"assunto": "A", "texto": "T", "produto": "erp-imobiliario"}, 0, None, "k")
    provider = make_owner_provider(lambda *a, **k: got.append(1) or SimpleNamespace(status="sent"), asleep=lambda p: p == "erp-imobiliario")
    with pytest.raises(ProviderRefused):
        provider(send, "k")
    assert got == []                                                          # notify was never reached
    provider2 = make_owner_provider(lambda *a, **k: got.append(1) or SimpleNamespace(status="sent"), asleep=lambda p: (_ for _ in ()).throw(RuntimeError("db down")))
    with pytest.raises(ProviderNotSent):
        provider2(send, "k")
    assert got == []


def test_a_product_put_to_sleep_between_the_verdict_and_the_delivery_gets_no_mail():
    w = World(mode="auto", notify=None)
    w.fail_one()
    w.tick()
    w.clock.advance(minutes=16)
    real_drain = w.host.outbox.drenar

    async def asleep_then_drain():
        w.db.set_table_data("products", [{"slug": "social-wiring", "ativo": False}])   # after the judgment, before the delivery
        return await real_drain()

    w.host.outbox.drenar = asleep_then_drain
    w.tick()
    assert w.mail.sent == []


@pytest.mark.parametrize("order", [("erro", "faltou"), ("faltou", "erro")])
def test_every_fired_timer_of_a_batch_is_judged_not_only_the_last(order):
    """Two alerts of one subject whose timers fire together: the one still failing (an error) must be e-mailed whichever of the two the
    organ lists last; the other (a missed run, which did not happen) is recovered. Both orders, because the organ's order is its own."""
    w = World(mode="auto")
    w.live = {"sw_tick": "error"}                                             # it keeps running, and the latest run is an error
    ids = {"erro": "social-wiring:sw_tick:erro:20261208T11", "faltou": "social-wiring:sw_tick:faltou:20261208T1100:20261208b1"}
    for kind in order:
        _file_event_directly(w, sid=ids[kind], kind=kind)
        w.clock.advance(seconds=1)
    w.tick()
    w.clock.advance(minutes=16)
    w.tick()
    assert len(w.mail.sent) == 1


def test_a_judgment_reads_the_counts_once():
    """N5: the told count and the day's count come from ONE read of the runs per judgment (the handler used to read them twice)."""
    from app.services.platform_watch.rules import DbFacts

    w = World(mode="auto")
    w.live = {"sw_tick": "error"}                                             # failing, but nothing for the COLLECTION to file
    _file_event_directly(w)
    w.tick()
    w.clock.advance(minutes=16)
    calls = []
    real = DbFacts._counted
    DbFacts._counted = lambda self: (calls.append(1), real(self))[1]
    try:
        w.tick()
    finally:
        DbFacts._counted = real
    assert len(w.mail.sent) == 1 and len(calls) == 1


def test_an_unsupported_send_mode_is_refused_by_the_validator_the_admin_write_must_call():
    from app.services.platform_watch.job import UnsupportedSendMode, check_send_mode

    check_send_mode("quiet")
    check_send_mode("auto")
    with pytest.raises(UnsupportedSendMode):
        check_send_mode("approval")


def test_a_missing_email_transport_is_retried_not_declared_dead():
    """N2: the transport is down for the FIRST attempt only. 'Not sent' is retried by the outbox, so the mail leaves within the hour; read as
    'uncertain' it would be a dead letter and nothing would be sent until the next six-hour bucket."""
    mail = FakeOwnerEmailTransport()
    real = partial(notify_owner, gate=FakeNotificationGate("core"), recipients=FakeOwnerRecipientSource([OwnerRecipient("+5511900000000", email=OWNER_EMAIL)]),
                   transport=FakeOwnerLineTransport(), email_transport=mail)
    calls = []

    def notify(*a, **k):
        calls.append(1)
        return SimpleNamespace(status="failed", reason=REASON_NO_EMAIL_TRANSPORT) if len(calls) == 1 else real(*a, **k)

    w = World(mode="auto", notify=notify)
    w.fail_one()
    w.confirm()
    for _ in range(12 * 2):                                                   # two hours of ticks after the verdict
        w.tick()
        w.clock.advance(minutes=5)
    assert len(mail.sent) == 1 and len(calls) == 2
