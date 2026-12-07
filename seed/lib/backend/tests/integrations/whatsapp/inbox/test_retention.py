"""Retention purge organ: mode switch, idle vs active, deal-linked excluded, dry_run erases nothing, delete erases the
eligible set only, events carry counts + opaque refs and never a raw chat id. Fakes only -- nothing patched."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest

from noctusai_lib.integrations.whatsapp.inbox import (
    FakeRetentionSource,
    IdleChat,
    InMemoryRetentionEventSink,
    RetentionMode,
    chat_ref,
    parse_retention_mode,
    retention_events_table_ddl,
    run_conversation_retention,
)

NOW = datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc)
ORG_A = UUID("00000000-0000-4000-8000-0000000000a1")
ORG_B = UUID("00000000-0000-4000-8000-0000000000b1")
CONN = UUID("00000000-0000-4000-8000-0000000000c1")
OLD = NOW - timedelta(days=200)
RECENT = NOW - timedelta(days=10)


def _chat(chat_id: str, last: datetime = OLD, *, org: UUID = ORG_A, linked: bool = False) -> IdleChat:
    return IdleChat(org_id=org, connection_id=CONN, chat_id=chat_id, last_activity_at=last, deal_linked=linked)


class _Erasures:
    def __init__(self, fail_on: str | None = None) -> None:
        self.done: list[str] = []
        self.fail_on = fail_on

    def __call__(self, chat: IdleChat) -> None:
        if chat.chat_id == self.fail_on:
            raise RuntimeError("boom")
        self.done.append(chat.chat_id)


def _run(chats, mode, erase=None, *, sink=None, **kw):
    sink = sink or InMemoryRetentionEventSink()
    erase = erase or _Erasures()
    report = run_conversation_retention(
        mode=mode, retention_days=180, source=FakeRetentionSource(chats), erase=erase, sink=sink, now=NOW, **kw
    )
    return report, erase, sink


class TestMode:
    def test_default_is_dry_run(self):
        assert parse_retention_mode(None) is RetentionMode.DRY_RUN
        assert parse_retention_mode("  ") is RetentionMode.DRY_RUN

    def test_names_parse_case_insensitively(self):
        assert [parse_retention_mode(v) for v in ("off", "DRY_RUN", "Delete")] == [
            RetentionMode.OFF, RetentionMode.DRY_RUN, RetentionMode.DELETE,
        ]

    def test_a_typo_raises_instead_of_guessing(self):
        with pytest.raises(ValueError):
            parse_retention_mode("deleet")

    def test_off_reads_nothing_and_records_nothing(self):
        report, erase, sink = _run([_chat("a@c.us")], "off")
        assert report.mode is RetentionMode.OFF and sink.events == [] and erase.done == []


class TestSelection:
    def test_idle_chat_is_eligible_and_active_chat_is_not_even_idle(self):
        report, _, _ = _run([_chat("old@c.us"), _chat("new@c.us", RECENT)], "dry_run")
        assert (report.idle_count, report.eligible_count) == (1, 1)

    def test_a_chat_exactly_at_the_cutoff_is_not_idle(self):
        report, _, _ = _run([_chat("edge@c.us", NOW - timedelta(days=180))], "dry_run")
        assert report.idle_count == 0

    def test_deal_linked_idle_chat_is_counted_but_excluded(self):
        report, erase, _ = _run([_chat("a@c.us"), _chat("b@c.us", linked=True)], "delete")
        assert (report.idle_count, report.deal_linked_excluded, report.eligible_count, report.erased_count) == (2, 1, 1, 1)
        assert erase.done == ["a@c.us"]


class TestDryRun:
    def test_erases_nothing_and_says_so(self):
        report, erase, sink = _run([_chat("a@c.us"), _chat("b@c.us")], "dry_run")
        assert erase.done == [] and report.erased_count == 0 and report.eligible_count == 2
        assert {e.kind for e in sink.events} == {"retention_purge_simulated"}
        assert all(e.erased_count == 0 for e in sink.events)

    def test_one_org_event_per_org_plus_one_run_total(self):
        chats = [_chat("a@c.us"), _chat("b@c.us", org=ORG_B), _chat("c@c.us", org=ORG_B, linked=True)]
        _, _, sink = _run(chats, "dry_run")
        orgs = {e.org_id: e for e in sink.events if e.scope == "org"}
        run = [e for e in sink.events if e.scope == "run"]
        assert (orgs[ORG_A].eligible_count, orgs[ORG_B].eligible_count, orgs[ORG_B].deal_linked_excluded) == (1, 1, 1)
        assert len(run) == 1 and run[0].org_id is None and (run[0].idle_count, run[0].eligible_count) == (3, 2)

    def test_events_hold_refs_never_the_chat_id(self):
        _, _, sink = _run([_chat("5511999990001@c.us")], "dry_run")
        flat = repr([e.as_row() for e in sink.events])
        assert "5511999990001" not in flat
        assert chat_ref(CONN, "5511999990001@c.us") in flat

    def test_refs_are_capped_but_the_count_is_exact(self):
        chats = [_chat(f"{i}@c.us") for i in range(5)]
        _, _, sink = _run(chats, "dry_run", max_refs=2)
        ev = next(e for e in sink.events if e.scope == "org")
        assert (ev.eligible_count, len(ev.chat_refs), ev.refs_truncated) == (5, 2, True)

    def test_nothing_idle_still_logs_a_zero_run(self):
        report, _, sink = _run([_chat("n@c.us", RECENT)], "dry_run")
        assert report.idle_count == 0 and sink.events[-1].scope == "run" and sink.events[-1].idle_count == 0


class TestDelete:
    def test_erases_exactly_the_eligible_set(self):
        chats = [_chat("a@c.us"), _chat("b@c.us", RECENT), _chat("c@c.us", linked=True)]
        report, erase, sink = _run(chats, "delete")
        assert erase.done == ["a@c.us"] and report.erased_count == 1
        assert {e.kind for e in sink.events} == {"retention_purge_executed"}

    def test_a_chat_that_changed_since_the_listing_is_skipped(self):
        src = FakeRetentionSource([_chat("a@c.us"), _chat("b@c.us")])
        src.changed.add((CONN, "a@c.us"))
        erase, sink = _Erasures(), InMemoryRetentionEventSink()
        report = run_conversation_retention(
            mode="delete", retention_days=180, source=src, erase=erase, sink=sink, now=NOW,
        )
        assert erase.done == ["b@c.us"] and report.skipped_changed_count == 1

    def test_one_failure_is_counted_and_the_walk_continues(self):
        report, erase, sink = _run([_chat("a@c.us"), _chat("b@c.us")], "delete", _Erasures(fail_on="a@c.us"))
        assert erase.done == ["b@c.us"] and (report.erased_count, report.failed_count) == (1, 1)
        assert next(e for e in sink.events if e.scope == "org").failed_count == 1

    def test_retention_days_must_be_positive(self):
        with pytest.raises(ValueError):
            run_conversation_retention(
                mode="dry_run", retention_days=0, source=FakeRetentionSource(), erase=_Erasures(),
                sink=InMemoryRetentionEventSink(),
            )


class TestDdl:
    def test_is_append_only_service_only_and_forbids_a_dry_run_erasure(self):
        sql = retention_events_table_ddl("some_schema")
        for needle in ("BEFORE UPDATE OR DELETE", "tier:service", "REVOKE UPDATE, DELETE, TRUNCATE",
                       "mode <> 'dry_run' OR erased_count = 0", "chat_refs"):
            assert needle in sql
        assert "body" not in sql and "message_text" not in sql  # no message content column, by construction

    def test_rejects_an_unsafe_identifier(self):
        with pytest.raises(ValueError):
            retention_events_table_ddl("x; DROP TABLE y")

    def test_run_ids_are_unique_per_pass(self):
        a, _, _ = _run([], "dry_run")
        b, _, _ = _run([], "dry_run")
        assert a.run_id != b.run_id and isinstance(a.run_id, UUID) and uuid4() != a.run_id
