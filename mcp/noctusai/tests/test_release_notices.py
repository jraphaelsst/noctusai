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
        text = _queue(store).unsent()[0]["text"]
        assert "no products declared" in text and "no prod deploy needed" not in text  # N1: not a claim about the delivery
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
        r = _deploy_with(store, TwoRevDocker(running="G0", latest="BROKEN", health=("down", "up")), contains=lambda r, s: s.startswith("ABCDEF"))
        assert r["status"] == "rolled_back"
        assert store.requests()["lead-manual"]["status"] == "deploy_failed"
        texts = [n["text"] for n in _queue(store).unsent()]
        assert any(t.startswith("FAILED lead-manual: core:") for t in texts)

    def test_a_deploy_failed_request_deploys_on_the_retry(self, store):
        _land(store, "lead-manual")
        _deploy_with(store, TwoRevDocker(running="G0", latest="BROKEN", health=("down", "up")), contains=lambda r, s: s.startswith("ABCDEF"))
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

    def test_one_message_per_requester_not_one_send_per_line(self, store):
        _land(store, "a")
        _land(store, "b")
        _land(store, "c", session=OTHER)
        reason = self._stop(store)["reason"]
        assert reason.count(f"to session {REQUESTER}") == 1 and reason.count(f"to session {OTHER}") == 1
        assert "LANDED a" in reason and "LANDED b" in reason and "LANDED c" in reason

    def test_an_outcome_for_an_old_request_is_backlog_for_the_requester_only(self, store, clock):
        """A first deploy of a long-unshipped image records many old requests at once: never a per-line Stop."""
        _file(store, "old")
        clock.t += rn.BACKLOG_AFTER_S + 60
        store.auto_reconcile()
        assert store.requests()["old"]["status"] == "landed"
        assert self._stop(store) is None and _queue(store).unsent() == []
        out = hook.decide({"hook_event_name": "UserPromptSubmit", "session_id": REQUESTER}, root=store.root, clock=store.clock)
        assert "LANDED old" in out["hookSpecificOutput"]["additionalContext"]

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

    def test_a_notice_the_steward_marked_sent_still_reaches_a_requester_that_was_offline(self, store):
        """`sent` attests an attempt; a closed session received nothing (2026-12-09: slug='*' on a 201-line backlog)."""
        _land(store, "lead-manual")
        store.notices(STEWARD, "sent", slug="*")
        ev = {"hook_event_name": "SessionStart", "session_id": REQUESTER}
        out = hook.decide(ev, root=store.root, clock=store.clock)
        assert f"LANDED lead-manual {DEV_SHA[:12]}" in out["hookSpecificOutput"]["additionalContext"]
        assert hook.decide(ev, root=store.root, clock=store.clock) is None  # seen: said once

    def test_the_requester_view_outlives_the_stewards_two_day_window_then_expires(self, store, clock):
        _land(store, "lead-manual")
        clock.t += rn.EXPIRE_AFTER_S + 60
        assert _queue(store).unsent() == []  # the steward is no longer held
        assert [n["slug"] for n in _queue(store).for_requester(REQUESTER)] == ["lead-manual"]
        clock.t += rn.REQUESTER_KEEP_S
        assert _queue(store).for_requester(REQUESTER) == []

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


class TwoRevDocker(FakeDocker):
    """FakeDocker whose `:previous` image (the rollback target) carries a different OCI revision than the pulled one."""

    def __init__(self, *a, previous_revision="OLDREV0000000000", **kw):
        super().__init__(*a, **kw)
        self.previous_revision = previous_revision

    def __call__(self, cmd):
        if cmd[:2] == ["docker", "inspect"] and "Labels" in " ".join(cmd) and cmd[-1].endswith(":previous"):
            return (0, (self.previous_revision + "\n") if self.previous_revision else "<no value>\n", "")
        return super().__call__(cmd)


def _deploy_with(store, fake, *, contains):
    return DI.deploy_image("core", run_remote=fake, sleep=lambda s: None, now=_now, confirm=True, startup_grace=0, poll_interval=5,
                           live_products_fn=lambda: [], local_diff=lambda o, n: (True, [], ""), ledger=_NullLedger(),
                           steward_store=store, steward_contains=contains)


class TestRollbackJudgesTheRestoredImage:
    """B1: a request already live from the image prod went back to must never be told FAILED."""

    def test_live_request_is_deployed_not_failed_and_only_the_new_one_fails(self, store):
        _land(store, "already-live")
        _land(store, "brand-new")

        def contains(r, sha):  # already-live is in BOTH images, brand-new only in the failed one
            return sha.startswith("ABCDEF") if r["slug"] == "brand-new" else sha.startswith(("ABCDEF", "OLDREV"))
        res = _deploy_with(store, TwoRevDocker(running="G0", latest="BROKEN", health=("down", "up")), contains=contains)
        assert res["status"] == "rolled_back" and res["restored_revision"] == "OLDREV0000000000"
        reqs = store.requests()
        assert reqs["already-live"]["status"] == "deployed" and reqs["brand-new"]["status"] == "deploy_failed"
        texts = [n["text"] for n in _queue(store).unsent()]
        assert any(t.startswith("DEPLOYED already-live") and t.endswith("OLDREV000000") for t in texts)
        assert not any(t.startswith("FAILED already-live") for t in texts)

    def test_an_unknown_restored_revision_is_reported_never_guessed(self, store):
        _land(store, "a")
        res = rn.record_deploy_outcomes(store, "core", "deploy_failed", "FAILEDREV111", contains=lambda r, s: True, restored_sha=None)
        assert res["recorded"] == [] and "restored" in res["unverified"][0]["why"]
        assert store.requests()["a"]["status"] == "landed"

    def test_unjudgeable_restored_containment_is_reported(self, store):
        _land(store, "a")
        res = rn.record_deploy_outcomes(store, "core", "deploy_failed", "FAILEDREV111",
                                        contains=lambda r, s: True if s == "FAILEDREV111" else None, restored_sha="OLD")
        assert res["unverified"] and store.requests()["a"]["status"] == "landed"

    def test_two_rollbacks_at_different_shas_give_two_failed_notices(self, store):
        """X5: the notice id carries the prod sha, so a second failure of the same request is not swallowed as a duplicate."""
        _land(store, "a")
        for sha in ("aaaaaaa1111111", "bbbbbbb2222222"):
            rn.record_deploy_outcomes(store, "core", "deploy_failed", sha, contains=lambda r, s, sha=sha: s == sha,
                                      restored_sha="old000", reason="health down")
        failed = [n for n in _queue(store).unsent() if n["outcome"] == "deploy_failed"]
        assert len(failed) == 2


class TestManualAckProdSha:
    """B2: the manual `deployed` ack is the remedy `deploy_audit` prescribes: it must carry the sha it announces."""

    def test_deployed_and_deploy_failed_are_refused_without_prod_sha(self, store):
        _land(store, "a")
        for outcome in ("deployed", "deploy_failed"):
            r = store.ack(STEWARD, "a", outcome)
            assert not r["ok"] and "prod_sha" in r["error"]
        assert store.requests()["a"]["status"] == "landed"

    def test_the_notice_names_the_sha(self, store):
        _land(store, "a")
        r = store.ack(STEWARD, "a", "deployed", prod_sha="f41b81ad245078cbe4b0")
        assert r["notice"]["text"] == "DEPLOYED a (abc1234) on prod f41b81ad2450"

    def test_prod_sha_reaches_ack_through_run_action_and_the_cli(self, store):
        _land(store, "a")
        r = rs.run_action("ack", STEWARD, store=store, slug="a", outcome="deployed", prod_sha="1234567890abcdef")
        assert r["ok"] and r["notice"]["text"].endswith("on prod 1234567890ab")
        cli = (REPO / "mcp/noctusai/cli.py").read_text()
        assert '"--steward-prod-sha"' in cli and "args.steward_prod_sha" in cli

    def test_the_audit_fix_line_names_prod_sha(self, store, clock):
        _land(store, "a")
        clock.t += 7 * 3600
        res = rn.deploy_audit(store, prod_revision=lambda p: PROD_SHA, contains=lambda r, s: True)
        assert f"prod_sha={PROD_SHA}" in res["overdue"][0]["fix"]

    def test_up_to_date_carries_the_running_revision_and_records_deployed(self, store):
        _land(store, "a")
        r = _deploy_with(store, FakeDocker(running="SAME", latest="SAME", health=("up",)), contains=lambda r, s: True)
        assert r["status"] == "up_to_date" and r["landed_revision"] == PROD_SHA
        assert store.requests()["a"]["status"] == "deployed" and r["steward_notices"]["recorded"] == ["a"]

    def test_no_revision_is_an_error_status_not_nothing_to_record(self, store):
        _land(store, "a")
        out = DI._record_steward_outcomes({"status": "deployed"}, "core", store=store, contains=lambda r, s: True)
        assert out["status"] == "error" and "prod_sha" in out["next"]
        assert store.requests()["a"]["status"] == "landed"


class TestHardening:
    def test_a_malformed_requester_row_does_not_disable_the_hook_for_everyone(self, store):
        """N2: a string where the requester dict belongs used to raise inside the hook, which then failed open for all."""
        _land(store, "good")
        with open(store.root / rn.NOTICES_NAME, "a") as fh:
            fh.write(json.dumps({"ts": "2026-12-09T00:00:00+00:00", "event": "notice", "id": "bad:r1:landed", "slug": "bad",
                                 "outcome": "landed", "text": "LANDED bad abc", "requester": "865d53be-req"}) + "\n")
        out = hook.decide({"hook_event_name": "Stop", "session_id": STEWARD}, root=store.root, clock=store.clock)
        assert out["decision"] == "block" and "LANDED good" in out["reason"] and "LANDED bad" in out["reason"]
        told = hook.decide({"hook_event_name": "UserPromptSubmit", "session_id": "865d53be-req"}, root=store.root, clock=store.clock)
        assert told is not None  # a bare-string requester is read as that session id

    def test_withdraw_queues_its_notice_too(self, store):
        """N3: every outcome writes a notice; `withdraw` wrote its own ack event and said nothing."""
        _file(store, "a")
        r = store.withdraw(STEWARD, "a", note="superseded by b")
        assert r["status"] == "withdrawn"
        (n,) = _queue(store).unsent()
        assert n["text"] == "WITHDRAWN a: superseded by b" and n["requester"]["session_id"] == REQUESTER

    def test_a_secret_in_the_rollback_reason_never_reaches_the_cross_session_notice(self, store):
        """N4"""
        _land(store, "a")
        DI._record_steward_outcomes(
            {"status": "rolled_back", "source_revision": "FAILEDREV111", "restored_revision": "OLD000",
             "reason": "compose up failed: ANTHROPIC_API_KEY=sk-ant-api03-AbCdEfGhIjKlMnOpQrStUvWxYz0123456789 not set"},
            "core", store=store, contains=lambda r, s: s == "FAILEDREV111")
        (n,) = [n for n in _queue(store).unsent() if n["outcome"] == "deploy_failed"]
        assert "sk-ant-api03" not in n["text"] and n["text"].startswith("FAILED a: core:")

    def test_a_re_request_between_judging_and_recording_is_not_marked_deployed(self, store):
        """N5: the judged row and the written row must be the same revision of the request."""
        _land(store, "a")

        def contains(r, sha):
            assert store.request(REQUESTER, "a", name="lead-session", head_sha="newhead9999999", products=["core"])["ok"]
            return True
        res = rn.record_deploy_outcomes(store, "core", "deployed", PROD_SHA, contains=contains)
        assert res["recorded"] == [] and store.requests()["a"]["status"] == "queued_for_steward"
        assert not [n for n in _queue(store).unsent() if n["outcome"] == "deployed"]

    def test_finished_notices_move_to_the_archive_and_the_hot_file_stays_small(self, store, clock):
        """N6"""
        q = rn.NoticeQueue(store.root, clock, compact_above=1)
        q.add("old:r1:landed", "old", "landed", "LANDED old x", {"session_id": REQUESTER})
        q.mark("sent", ["old:r1:landed"], by=STEWARD)
        clock.t += rn.ARCHIVE_AFTER_S + 60
        q.add("new:r1:landed", "new", "landed", "LANDED new y", {"session_id": REQUESTER})
        assert list(q.state()) == ["new:r1:landed"]
        archived = (store.root / "release-notices.archive.ndjson").read_text()
        assert "old:r1:landed" in archived and archived.count("\n") == 2  # the notice + its `sent`
        assert [n["slug"] for n in q.unsent()] == ["new"]


class TestRealGitSeam:
    """The shipped `git_contains` / `git_in_prod` against a real temp repo: ancestry, not-ancestor, and an unknown sha."""

    @staticmethod
    def _git(repo, *a):
        env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t",
               "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(repo)}
        return subprocess.run(["git", *a], cwd=repo, capture_output=True, text=True, env=env, check=True).stdout.strip()

    @pytest.fixture
    def repo(self, tmp_path):
        r = tmp_path / "repo"
        r.mkdir()
        self._git(r, "init", "-q", "-b", "main")
        self._git(r, "commit", "-q", "--allow-empty", "-m", "a")
        a = self._git(r, "rev-parse", "HEAD")
        self._git(r, "commit", "-q", "--allow-empty", "-m", "b")
        b = self._git(r, "rev-parse", "HEAD")
        self._git(r, "checkout", "-q", "-b", "side", a)
        self._git(r, "commit", "-q", "--allow-empty", "-m", "c")
        c = self._git(r, "rev-parse", "HEAD")
        return r, a, b, c

    def test_git_contains_ancestor_true_not_ancestor_false_unknown_none(self, repo):
        r, a, b, c = repo
        check = rn.git_contains(r)
        assert check({"slug": "x", "dev_sha": a}, b) is True
        assert check({"slug": "x", "dev_sha": c}, b) is False  # a real commit that is not in b
        assert check({"slug": "x", "dev_sha": None}, b) is None  # nothing to judge by
        assert check({"slug": "x", "dev_sha": a}, "f" * 40) is None  # a sha this clone lacks (no origin to fetch from)

    def test_git_in_prod_is_the_same_seam_with_the_landed_detector(self, repo):
        r, a, b, _c = repo
        assert rs.git_in_prod(r)({"slug": "x", "dev_sha": a}, b) is True


class TestFinalRound:
    def test_rollback_failed_never_records_deployed_at_the_restored_sha(self, store):
        """Prod is NOT known to be back on the old image after rollback_failed: a request the old image holds stays unverified."""
        _land(store, "a")
        out = DI._record_steward_outcomes(
            {"status": "rollback_failed", "source_revision": "FAILEDREV111", "restored_revision": "OLD000", "reason": "boom"},
            "core", store=store, contains=lambda r, s: True)
        assert out["unverified"][0]["slug"] == "a" and out["recorded"] == []
        assert store.requests()["a"]["status"] == "landed"

    def test_a_self_withdraw_does_not_hold_the_stewards_stop(self, store):
        """The requester who withdraws is told nothing it did not do itself; when it is the steward its own Stop must stay free."""
        _file(store, "mine", session=STEWARD)
        assert store.withdraw(STEWARD, "mine", note="changed my mind")["status"] == "withdrawn"
        assert _queue(store).unsent() == []
        assert hook.decide({"hook_event_name": "Stop", "session_id": STEWARD}, root=store.root, clock=store.clock) is None
        assert _queue(store).latency_report()["by_outcome"]["withdrawn"]["n"] == 1  # still measured (seen at once)

    def test_latency_report_folds_the_archive_in(self, store, clock):
        q = rn.NoticeQueue(store.root, clock, compact_above=1)
        q.add("old:r1:landed", "old", "landed", "LANDED old x", {"session_id": REQUESTER})
        clock.t += 90
        q.mark("sent", ["old:r1:landed"], by=STEWARD)
        clock.t += rn.ARCHIVE_AFTER_S + 60
        q.add("new:r1:landed", "new", "landed", "LANDED new y", {"session_id": REQUESTER})
        assert "old:r1:landed" not in q.state()  # archived
        rep = q.latency_report()
        assert rep["by_outcome"]["landed"]["n"] == 1 and rep["by_outcome"]["landed"]["max_s"] == 90.0 and rep["open"] == 1

    def test_the_two_deferrals_are_remediation_markers_with_destinations(self):
        src = (REPO / "mcp/noctusai/tools/noctus/dev/release_notices.py").read_text()
        for cls in ("notice-products-derive", "notice-sent-observed"):
            assert f"# NOC-REMEDIATE[{cls}]" in src and "Destination: tooling-engineer slice" in src


def test_the_kb_places_7d_before_related_and_has_no_duplicate_headings():
    kb = (REPO / "KNOWLEDGE-BASE/CONTEXT/PATTERNS/devops/release-steward.md").read_text()
    heads = [ln for ln in kb.splitlines() if ln.startswith("## ")]
    assert len(heads) == len(set(heads)), [h for h in heads if heads.count(h) > 1]  # N7: a duplicate "## 7b"
    assert kb.index("## 7d") < kb.index("## 9")


def test_daily_ops_runs_the_notices_audit():
    """B3: the KB says the audit runs in daily ops; the skill must actually say so."""
    skill = (REPO / ".claude/skills/noc-daily-ops/SKILL.md").read_text()
    assert "action=notices op=audit" in skill and "owner" in skill[skill.index("op=audit"):][:600]


def test_the_kb_no_longer_says_report_batched():
    kb = (REPO / "KNOWLEDGE-BASE/CONTEXT/PATTERNS/devops/release-steward.md").read_text()
    assert "batched, not per event" not in kb
