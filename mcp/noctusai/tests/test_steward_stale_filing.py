"""Stale filing: a request the steward has not enqueued past the threshold can no longer be forgotten.

Incident (2026-12-12): the steward read a filtered `inbox` view and left 18 `queued_for_steward` requests from 4 sessions
un-enqueued for hours (no refusal, no notice); its fix was "I'll read the full list" - memory. The triad, one class per leg:
DETECTION (top-level `stale_unenqueued` in inbox AND status, whatever the view), BACKSTOP (the steward's Stop hook refuses
while it is non-empty, names each slug + its fix, passes once enqueued/acked/decided), REQUESTER (a notice to the filer),
CONSTRUCTION (an enqueue acks its own request) and TELEMETRY (one audit row per drain, one gate event per newly stale row).
Nothing is monkeypatched: the store takes a clock; the hook takes root/clock seams; env is passed explicitly.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import release_notices as rn  # noqa: E402
from tools.noctus.dev import release_steward as rs  # noqa: E402
from tools.noctus.dev import task_branch as tb  # noqa: E402

REPO = Path(__file__).resolve().parents[3]
HOOK = REPO / "scripts" / "hooks" / "claude-guard-steward-notices.py"
STEWARD, REQ_A, REQ_B = "11111111-steward", "aaaaaaaa-req", "bbbbbbbb-req"
HOUR = 3600.0


def _hook():
    spec = importlib.util.spec_from_file_location("steward_notices_hook_stale", HOOK)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


hook = _hook()


class Clock:
    def __init__(self) -> None:
        self.t = 1_795_000_000.0

    def __call__(self) -> float:
        return self.t


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def store(tmp_path, clock):
    # `pending` landed check: nothing is in dev, so auto_reconcile never closes a row behind the test's back
    st = rs.StewardStore(tmp_path / "steward", clock=clock, pid_alive=lambda pid: True, resolve_head=lambda b: None,
                         default_ttl_s=7 * 24 * 3600, landed_check=lambda b, h: {"state": "pending"})
    assert st.claim(STEWARD, "Steward", claude_pid=100)["ok"]
    return st


def _file(store, slug, session=REQ_A, name="filer-a", **kw):
    assert store.request(session, slug, name=name, head_sha="abc1234def5678", **kw)["ok"]


def _stop(store, sid=STEWARD):
    return hook.decide({"hook_event_name": "Stop", "session_id": sid}, root=store.root, clock=store.clock)


def _slugs(rows):
    return [r["slug"] for r in rows]


class TestDetection:
    def test_threshold_default_and_env(self):
        assert rn.stale_filing_after_s({}) == 60 * 60
        assert rn.stale_filing_after_s({rn.STALE_FILING_ENV: "15"}) == 15 * 60
        assert rn.stale_filing_after_s({rn.STALE_FILING_ENV: "nope"}) == 60 * 60   # a typo never switches it off
        assert rn.stale_filing_after_s({rn.STALE_FILING_ENV: "0"}) == 60 * 60

    def test_fresh_request_is_not_stale(self, store, clock):
        _file(store, "fresh")
        clock.t += 30 * 60
        assert store.inbox()["stale_unenqueued"] == []

    def test_old_request_is_stale_in_inbox_and_status_top_level(self, store, clock):
        _file(store, "old-one")
        clock.t += 2 * HOUR
        inbox = store.inbox()
        assert _slugs(inbox["stale_unenqueued"]) == ["old-one"]
        row = inbox["stale_unenqueued"][0]
        assert row["requester"]["session_id"] == REQ_A and row["age_min"] == 120.0
        assert row["fix"][0] == "task_branch action=enqueue slug=old-one confirm=True"
        assert inbox["next"].startswith("STALE: 1 request(s)")
        status = store.status(STEWARD)
        assert _slugs(status["stale_unenqueued"]) == ["old-one"] and status["next"].startswith("STALE")

    def test_no_view_hides_it(self, store, clock):
        """include_done swaps `requests` for the full list; `stale_unenqueued` is the same either way."""
        _file(store, "s1")
        _file(store, "s2", session=REQ_B, name="filer-b")
        clock.t += 2 * HOUR
        a, b = store.inbox(), store.inbox(include_done=True)
        assert _slugs(a["stale_unenqueued"]) == _slugs(b["stale_unenqueued"]) == ["s1", "s2"]
        out = rs.run_action("inbox", STEWARD, store=store, env={}, include_done=True)
        assert _slugs(out["stale_unenqueued"]) == ["s1", "s2"]

    def test_a_refiling_does_not_reset_the_clock(self, store, clock):
        _file(store, "refiled")
        clock.t += 50 * 60
        _file(store, "refiled")
        clock.t += 20 * 60
        assert _slugs(store.inbox()["stale_unenqueued"]) == ["refiled"]

    def test_acked_withdrawn_and_resync_rows_are_never_stale(self, store, clock):
        for s in ("enq", "wd", "rs"):
            _file(store, s)
        clock.t += 2 * HOUR
        store.ack(STEWARD, "enq", "enqueued")
        store.withdraw(REQ_A, "wd", note="not needed")
        store.ack(STEWARD, "rs", "needs_resync", note="merge dev in")
        assert store.inbox()["stale_unenqueued"] == []

    def test_ask_restarts_the_clock_and_decision_clears_the_revision(self, store, clock):
        _file(store, "asked")
        _file(store, "decided")
        clock.t += 2 * HOUR
        assert store.ask(STEWARD, "asked", "is the migration renumbered?")["ok"]
        assert store.decide(STEWARD, "decided", "held until the core deploy, owner call")["ok"]
        assert store.inbox()["stale_unenqueued"] == []
        clock.t += 2 * HOUR
        assert _slugs(store.inbox()["stale_unenqueued"]) == ["asked"]   # an ask buys one window, not forever


class TestStopHook:
    def test_refuses_while_a_stale_request_exists_naming_slug_and_fix(self, store, clock):
        _file(store, "stuck")
        clock.t += 2 * HOUR
        out = _stop(store)
        assert out["decision"] == "block"
        assert "stuck" in out["reason"] and "task_branch action=enqueue slug=stuck confirm=True" in out["reason"]
        assert "action=decision slug=stuck" in out["reason"]

    def test_passes_once_acked_enqueued(self, store, clock):
        _file(store, "stuck", session=STEWARD)   # steward-filed: no notice owed, so only the stale leg can block
        clock.t += 2 * HOUR
        assert _stop(store)["decision"] == "block"
        store.ack(STEWARD, "stuck", "enqueued")
        assert _stop(store) is None

    def test_passes_once_the_enqueue_acks_it(self, store, clock):
        _file(store, "via-enqueue", session=STEWARD)
        clock.t += 2 * HOUR
        assert _stop(store)["decision"] == "block"
        ack = tb._ack_enqueued("via-enqueue", "mq/via-enqueue--abc1234", store)
        assert ack["status"] == "acked_enqueued"
        assert store.requests()["via-enqueue"]["status"] == "enqueued"
        assert _stop(store) is None

    def test_a_train_enqueue_acks_its_multi_branch_request(self, store, clock):
        _file(store, "pair", session=STEWARD, branches=["feat/pair-a", "feat/pair-b"])
        assert tb._ack_enqueued("train-pair", "mq/train-pair--abc1234", store)["status"] == "acked_enqueued"
        assert store.requests()["pair"]["status"] == "enqueued"

    def test_not_bounded_by_the_notice_nag_cap(self, store, clock):
        _file(store, "stuck", session=STEWARD)
        clock.t += 2 * HOUR
        assert all(_stop(store) for _ in range(rn.MAX_NAGS + 3))

    def test_only_the_lease_holder_is_held(self, store, clock):
        _file(store, "stuck")
        clock.t += 2 * HOUR
        assert _stop(store, sid=REQ_B) is None

    def test_a_broken_stale_read_fails_open_loudly_and_the_notices_leg_still_runs(self, store, clock, capsys):
        class Broken:
            class StewardStore:
                def __init__(self, *a, **k):
                    raise RuntimeError("outbox unreadable")
        _file(store, "stuck")
        clock.t += 2 * HOUR
        out = hook.decide({"hook_event_name": "Stop", "session_id": STEWARD}, root=store.root, clock=store.clock,
                          steward=Broken)
        assert out is None   # no notice owed here, and the stale leg failed open
        assert "stale-filing check failed open" in capsys.readouterr().err


class TestRequesterNotice:
    def test_the_filer_is_told_once(self, store, clock):
        _file(store, "late")
        clock.t += 2 * HOUR
        store.inbox()
        store.inbox()   # a second read queues nothing new
        q = rn.NoticeQueue(store.root, store.clock)
        mine = q.for_requester(REQ_A)
        assert [n["outcome"] for n in mine] == ["stale"] and "STALE late" in mine[0]["text"]
        assert q.unsent() == []   # backlog-style: the steward is held by the stale row itself, not asked to relay it
        out = hook.decide({"hook_event_name": "UserPromptSubmit", "session_id": REQ_A}, root=store.root, clock=store.clock)
        assert "STALE late" in out["hookSpecificOutput"]["additionalContext"]

    def test_a_steward_filed_request_queues_no_notice(self, store, clock):
        _file(store, "own", session=STEWARD)
        clock.t += 2 * HOUR
        store.inbox()
        assert rn.NoticeQueue(store.root, store.clock).for_requester(STEWARD) == []


class TestTelemetry:
    def test_one_audit_row_per_drain_read_and_one_event_per_newly_stale(self, store, clock, tmp_path):
        _file(store, "t1")
        _file(store, "t2", session=REQ_B, name="filer-b")
        clock.t += 2 * HOUR
        store.inbox()
        store.inbox()
        rows = [json.loads(line) for line in store.audit_path.read_text().splitlines()]
        stale = [r for r in rows if r.get("event") == "stale_unenqueued"]
        assert len(stale) == 2 and stale[0]["count"] == 2 and stale[0]["newly"] == 2 and stale[1]["newly"] == 0

        class GA:
            def __init__(self):
                self.calls = []

            def record_event(self, gate, outcome, **kw):
                self.calls.append((gate, outcome, kw))
        ga = GA()
        rs._stale_filing_event({"slug": "t1", "age_min": 120.0}, ga=ga)
        assert ga.calls[0][0] == "steward-notices" and ga.calls[0][2]["class_key"] == "stale-filing"
