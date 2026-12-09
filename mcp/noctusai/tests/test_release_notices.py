"""release_notices: a requester learns its delivery LANDED / was DEPLOYED / FAILED without anyone remembering to tell it.

One test class per leg of the triad (KB § PATTERNS/common/gate-methodology-sync.md): CONSTRUCTION (every outcome writes its
notice; `deploy_image` records the deploy outcome), DELIVERY (the Stop hook holds the steward, the requester hook tells the
requester), BACKSTOP + TELEMETRY (`deploy_audit`, `latency_report`). Nothing is monkeypatched: the store takes a clock, the
landed detector and the git-containment judge as seams; `deploy_image` takes the colocated FakeDocker + an injected store.
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_deploy_image import FakeDocker, _now  # noqa: E402
from tools.noctus.dev import deploy_image as DI  # noqa: E402
from tools.noctus.dev import release_notices as rn  # noqa: E402
from tools.noctus.dev import release_steward as rs  # noqa: E402

REPO = Path(__file__).resolve().parents[3]
HOOK = REPO / "scripts" / "hooks" / "claude-guard-steward-notices.py"
STEWARD, REQUESTER, OTHER = "11111111-aaaa", "865d53be-req", "33333333-ccc"
DEV_SHA = "d0d886796aabbccdd0011223344556677889900"
PROD_SHA = "ABCDEF123456789012"  # what FakeDocker's containers report as their revision


def _hook():
    spec = importlib.util.spec_from_file_location("steward_notices_hook", HOOK)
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
    st = rs.StewardStore(tmp_path / "steward", clock=clock, pid_alive=lambda pid: True, resolve_head=lambda b: None,
                         default_ttl_s=7200, landed_check=lambda b, h: {"state": "landed", "dev_sha": DEV_SHA, "method": "cherry"})
    assert st.claim(STEWARD, "Steward", claude_pid=100)["ok"]
    return st


def _file(store, slug, *, products=("core",), session=REQUESTER):
    assert store.request(session, slug, name="lead-session", head_sha="abc1234def5678", products=list(products))["ok"]


def _queue(store):
    return rn.NoticeQueue(store.root, store.clock)


def _land(store, slug, **kw):
    _file(store, slug, **kw)
    store.auto_reconcile()
    assert store.requests()[slug]["status"] == "landed"


def _deploy(store, *, contains=lambda r, sha: True, product="core", **fake):
    f = FakeDocker(**{"running": "G0", "latest": "NEW", "health": ("up",), **fake})
    return DI.deploy_image(product, run_remote=f, sleep=lambda s: None, now=_now, confirm=True, startup_grace=0,
                           poll_interval=5, live_products_fn=lambda: [], local_diff=lambda o, n: (True, [], ""),
                           ledger=_NullLedger(), steward_store=store, steward_contains=contains)


class _NullLedger:
    """The deploy ledger is not under test here: a store that accepts and forgets."""
    name = "deploys.ndjson"

    def read_text(self, *, fetch=False):
        return ""

    def append(self, lines, *, message, publish=True):
        return {"ok": True, "status": "written"}

    def update(self, transform, *, message):
        return {"ok": True, "status": "written"}


# ── CONSTRUCTION: no outcome without a notice ──────────────────────────────────────────────────────────────────
class TestConstruction:
    def test_auto_reconcile_landed_queues_the_exact_notice(self, store):
        _file(store, "lead-manual")
        assert [r["slug"] for r in store.auto_reconcile()] == ["lead-manual"]
        (n,) = _queue(store).unsent()
        assert n["text"] == f"LANDED lead-manual {DEV_SHA[:12]}"
        assert n["requester"]["session_id"] == REQUESTER and n["outcome"] == "landed"

    def test_auto_reconcile_is_idempotent_one_notice_not_two(self, store):
        _file(store, "a")
        store.auto_reconcile()
        store.auto_reconcile()
        assert len(_queue(store).unsent()) == 1

    def test_manual_ack_queues_the_notice_too(self, store):
        store.landed_check = lambda b, h: {"state": "pending"}
        _file(store, "a")
        r = store.ack(STEWARD, "a", "ejected", note="conflict in 06-AGENTS.md")
        assert r["ok"] and r["notice"]["text"] == "EJECTED a: conflict in 06-AGENTS.md"
        assert "Stop hook" in r["next"]

    def test_enqueued_says_nothing_to_the_requester(self, store):
        store.landed_check = lambda b, h: {"state": "pending"}
        _file(store, "a")
        store.ack(STEWARD, "a", "enqueued")
        assert _queue(store).unsent() == []

    def test_no_products_is_final_at_landed_and_says_so(self, store):
        _land(store, "docs-only", products=())
        assert _queue(store).unsent()[0]["text"].endswith("(no prod deploy needed)")
        _deploy(store)
        assert store.requests()["docs-only"]["status"] == "landed"

    def test_deploy_image_marks_deployed_with_prod_sha_and_queues_the_notice(self, store):
        _land(store, "lead-manual")
        _queue(store).mark("sent", [n["id"] for n in _queue(store).unsent()], by=STEWARD)
        r = _deploy(store)
        assert r["status"] == "deployed" and r["steward_notices"]["recorded"] == ["lead-manual"]
        req = store.requests()["lead-manual"]
        assert req["status"] == "deployed" and req["acked_by"] == "deploy_image"
        (n,) = _queue(store).unsent()
        assert n["text"] == f"DEPLOYED lead-manual (abc1234) on prod {PROD_SHA[:12]}"

    def test_request_not_inside_the_deployed_revision_is_left_alone(self, store):
        _land(store, "later")
        r = _deploy(store, contains=lambda req, sha: False)
        assert r["steward_notices"]["recorded"] == []
        assert store.requests()["later"]["status"] == "landed"

    def test_unjudgeable_containment_is_reported_never_guessed(self, store):
        _land(store, "unsure")
        r = _deploy(store, contains=lambda req, sha: None)
        assert r["steward_notices"]["unverified"][0]["slug"] == "unsure"
        assert store.requests()["unsure"]["status"] == "landed"

    def test_other_products_requests_are_not_touched(self, store):
        _land(store, "agents-only", products=("agents",))
        _deploy(store)
        assert store.requests()["agents-only"]["status"] == "landed"

    def test_rollback_records_deploy_failed_and_the_failed_notice(self, store):
        _land(store, "lead-manual")
        r = _deploy(store, latest="BROKEN", health=("down", "up"))
        assert r["status"] == "rolled_back"
        assert store.requests()["lead-manual"]["status"] == "deploy_failed"
        texts = [n["text"] for n in _queue(store).unsent()]
        assert any(t.startswith("FAILED lead-manual: core:") for t in texts)

    def test_a_deploy_failed_request_deploys_on_the_retry(self, store):
        _land(store, "lead-manual")
        _deploy(store, latest="BROKEN", health=("down", "up"))
        _deploy(store)
        assert store.requests()["lead-manual"]["status"] == "deployed"

    def test_multi_product_request_is_deployed_only_when_every_product_is(self, store):
        _land(store, "both", products=("core", "agents"))
        a = rn.record_deploy_outcomes(store, "core", "deployed", PROD_SHA, contains=lambda r, s: True)
        assert a["partial"] == ["both"] and store.requests()["both"]["status"] == "landed"
        b = rn.record_deploy_outcomes(store, "agents", "deployed", "FEDCBA987654321098", contains=lambda r, s: True)
        assert b["recorded"] == ["both"] and store.requests()["both"]["status"] == "deployed"

    def test_a_dry_run_records_nothing(self, store, tmp_path):
        _land(store, "a")
        f = FakeDocker(running="G0", latest="NEW", health=("up",))
        r = DI.deploy_image("core", run_remote=f, sleep=lambda s: None, now=_now, confirm=False, startup_grace=0,
                            poll_interval=5, live_products_fn=lambda: [], steward_store=store, steward_contains=lambda r, s: True)
        assert r["status"] == "planned" and "steward_notices" not in r
        assert store.requests()["a"]["status"] == "landed"

    def test_a_failure_in_the_recorder_shows_on_the_payload_and_never_fails_the_deploy(self, store):
        _land(store, "a")

        def boom(req, sha):
            raise RuntimeError("git exploded")
        r = _deploy(store, contains=boom)
        assert r["status"] == "deployed" and r["steward_notices"]["unverified"][0]["why"].startswith("RuntimeError")

    def test_no_prod_revision_marks_nothing_and_says_how_to_do_it_by_hand(self, store):
        _land(store, "a")
        res = rn.record_deploy_outcomes(store, "core", "deployed", None, contains=lambda r, s: True)
        assert res["recorded"] == [] and "by hand" in res["error"]

    def test_deploy_failed_is_closed_to_the_landed_reconciler(self, store):
        """auto_reconcile must not overwrite a `deploy_failed` row with `landed` (and queue a second notice)."""
        _land(store, "a")
        rn.record_outcome(store, "a", "deploy_failed", note="core: rolled back", acked_by="deploy_image", prod_sha=PROD_SHA)
        before = len(_queue(store).state())
        assert store.auto_reconcile() == []
        assert store.requests()["a"]["status"] == "deploy_failed" and len(_queue(store).state()) == before


# ── DELIVERY: the steward cannot forget, the requester is told on its next prompt ─────────────────────────────
class TestStopHook:
    def _stop(self, store, sid=STEWARD):
        return hook.decide({"hook_event_name": "Stop", "session_id": sid}, root=store.root, clock=store.clock)

    def test_steward_cannot_end_the_turn_while_a_notice_is_unsent_and_the_block_names_session_and_line(self, store):
        _land(store, "lead-manual")
        out = self._stop(store)
        assert out["decision"] == "block"
        assert REQUESTER in out["reason"] and f"LANDED lead-manual {DEV_SHA[:12]}" in out["reason"]
        assert "op=sent" in out["reason"]

    def test_sending_clears_the_block(self, store):
        _land(store, "lead-manual")
        store.notices(STEWARD, "sent", slug="lead-manual")
        assert self._stop(store) is None

    def test_only_the_lease_holder_is_held(self, store):
        _land(store, "lead-manual")
        assert self._stop(store, sid=OTHER) is None

    def test_a_requester_who_is_the_steward_has_nobody_to_tell(self, store):
        _land(store, "mine", session=STEWARD)
        assert self._stop(store) is None

    def test_the_block_is_bounded_never_an_infinite_loop(self, store):
        _land(store, "lead-manual")
        blocks = sum(1 for _ in range(rn.MAX_NAGS + 3) if self._stop(store))
        assert blocks == rn.MAX_NAGS

    def test_a_notice_older_than_two_days_stops_blocking_but_stays_in_the_telemetry(self, store, clock):
        _land(store, "lead-manual")
        clock.t += rn.EXPIRE_AFTER_S + 60
        q = rn.NoticeQueue(store.root, clock)
        assert q.unsent() == [] and q.latency_report()["expired_never_told"] == 1

    def test_real_subprocess_blocks_and_fails_open_on_garbage(self, store, tmp_path, clock):
        clock.t = __import__("time").time()  # the child process reads the real clock; a 3-week-old notice would be expired
        _land(store, "lead-manual")
        env = {"NOCTUS_STEWARD_DIR": str(store.root), "PATH": "/usr/bin:/bin", "NOCTUS_GUARD_EVENT_LOG": str(tmp_path / "g.ndjson")}
        run = lambda stdin: subprocess.run([sys.executable, str(HOOK)], input=stdin, capture_output=True, text=True, env=env)  # noqa: E731
        ok = run(json.dumps({"hook_event_name": "Stop", "session_id": STEWARD}))
        assert ok.returncode == 0 and json.loads(ok.stdout)["decision"] == "block"
        bad = run("not json")
        assert bad.returncode == 0 and bad.stdout == "" and "failed open" in bad.stderr


class TestRequesterHook:
    def test_the_requester_is_told_its_own_outcomes_once(self, store):
        _land(store, "lead-manual")
        ev = {"hook_event_name": "UserPromptSubmit", "session_id": REQUESTER}
        out = hook.decide(ev, root=store.root, clock=store.clock)
        ctx = out["hookSpecificOutput"]["additionalContext"]
        assert out["hookSpecificOutput"]["hookEventName"] == "UserPromptSubmit"
        assert f"LANDED lead-manual {DEV_SHA[:12]}" in ctx
        assert hook.decide(ev, root=store.root, clock=store.clock) is None  # seen: said once
        assert _queue(store).unsent() == []  # and the steward no longer owes it

    def test_a_session_start_after_an_offline_stretch_gets_the_backlog(self, store):
        _land(store, "a")
        _land(store, "b")
        out = hook.decide({"hook_event_name": "SessionStart", "session_id": REQUESTER}, root=store.root, clock=store.clock)
        assert "LANDED a" in out["hookSpecificOutput"]["additionalContext"] and "LANDED b" in out["hookSpecificOutput"]["additionalContext"]

    def test_another_session_hears_nothing_of_it(self, store):
        _land(store, "lead-manual")
        assert hook.decide({"hook_event_name": "UserPromptSubmit", "session_id": OTHER}, root=store.root, clock=store.clock) is None

    def test_the_steward_sent_it_so_the_requester_hook_stays_quiet(self, store):
        _land(store, "lead-manual")
        store.notices(STEWARD, "sent", slug="lead-manual")
        assert hook.decide({"hook_event_name": "UserPromptSubmit", "session_id": REQUESTER}, root=store.root, clock=store.clock) is None

    def test_the_hook_is_wired_for_all_three_events(self):
        s = json.loads((REPO / ".claude" / "settings.json").read_text())["hooks"]
        for ev in ("Stop", "SessionStart", "UserPromptSubmit"):
            cmds = [h["command"] for g in s[ev] for h in g["hooks"]]
            assert any("claude-guard-steward-notices.py" in c for c in cmds), ev

    def test_hook_root_matches_the_store_default_root(self, monkeypatch, tmp_path):
        monkeypatch.setenv("NOCTUS_STEWARD_DIR", str(tmp_path / "x"))
        assert hook._root() == rs.default_root()


# ── BACKSTOP + TELEMETRY ────────────────────────────────────────────────────────────────────────────────────
class TestBackstop:
    def _audit(self, store, **kw):
        kw.setdefault("prod_revision", lambda p: PROD_SHA)
        kw.setdefault("contains", lambda r, s: True)
        return rn.deploy_audit(store, **kw)

    def test_flags_a_landed_request_the_prod_image_already_holds_with_no_deployed_row(self, store, clock):
        _land(store, "lead-manual")
        clock.t += 7 * 3600
        res = self._audit(store)
        assert not res["ok"] and res["overdue"][0]["slug"] == "lead-manual"
        assert "outcome=deployed" in res["overdue"][0]["fix"]

    def test_inside_the_grace_window_is_not_flagged(self, store, clock):
        _land(store, "lead-manual")
        clock.t += 3600
        assert self._audit(store)["ok"]

    def test_not_in_prod_yet_is_not_flagged(self, store, clock):
        _land(store, "lead-manual")
        clock.t += 7 * 3600
        assert self._audit(store, contains=lambda r, s: False)["ok"]

    def test_a_recorded_deploy_is_not_flagged(self, store, clock):
        _land(store, "lead-manual")
        _deploy(store)
        clock.t += 7 * 3600
        assert self._audit(store)["ok"]

    def test_no_products_is_never_flagged(self, store, clock):
        _land(store, "docs-only", products=())
        clock.t += 99 * 3600
        assert self._audit(store)["ok"]

    def test_unreadable_prod_revision_is_unmeasured_not_green_not_red(self, store, clock):
        _land(store, "lead-manual")
        clock.t += 7 * 3600
        res = self._audit(store, prod_revision=lambda p: None)
        assert res["ok"] and res["unmeasured"][0]["slug"] == "lead-manual"

    def test_prod_revision_from_the_deploy_ledger_text(self):
        rows = "\n".join(json.dumps(r) for r in (
            {"product": "core", "outcome": "deployed", "revision": "aaa"},
            {"product": "core", "outcome": "rolled_back", "revision": "bbb"},
            {"product": "core", "outcome": "up_to_date", "revision": "cc_cc"},
            {"product": "agents", "outcome": "deployed", "revision": "ddd"}))
        get = rn.prod_revision_from_ledger(rows)
        assert get("core") == "cccc" and get("agents") == "ddd" and get("x") is None

    def test_notices_action_audit_list_and_sent_through_run_action(self, store, clock):
        _land(store, "lead-manual")
        listed = rs.run_action("notices", STEWARD, store=store)
        assert listed["unsent"][0]["send"].startswith("LANDED lead-manual")
        clock.t += 7 * 3600
        store.notices  # noqa: B018 - the seams are injected below; the action's own default is the real git judge
        aud = store.notices(STEWARD, "audit", contains=lambda r, s: True, prod_revision=lambda p: PROD_SHA)
        assert aud["status"] == "notices_audit_overdue"
        sent = rs.run_action("notices", STEWARD, store=store, op="sent", slug="*")
        assert sent["marked"] and sent["next"] == "queue clear"


class TestTelemetry:
    def test_latency_is_measured_from_outcome_to_sent_or_seen(self, store, clock):
        _land(store, "a")
        _land(store, "b")
        clock.t += 120
        store.notices(STEWARD, "sent", slug="a")
        clock.t += 480
        hook.decide({"hook_event_name": "UserPromptSubmit", "session_id": REQUESTER}, root=store.root, clock=store.clock)
        rep = rn.NoticeQueue(store.root, clock).latency_report()
        assert rep["by_outcome"]["landed"]["n"] == 2
        assert rep["by_outcome"]["landed"]["median_s"] in (120.0, 600.0) and rep["by_outcome"]["landed"]["max_s"] == 600.0
        assert rep["open"] == 0


def test_the_kb_no_longer_says_report_batched():
    kb = (REPO / "KNOWLEDGE-BASE/CONTEXT/PATTERNS/devops/release-steward.md").read_text()
    assert "batched, not per event" not in kb
