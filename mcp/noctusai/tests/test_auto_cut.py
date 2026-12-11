"""auto_cut - the steward's risk-judged cut, driven through its seams (no real bless, promote or deploy)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import auto_cut as ac  # noqa: E402
from tools.noctus.dev import release_escalations as esc  # noqa: E402
from tools.noctus.dev import release_risk as rr  # noqa: E402
from tools.noctus.dev import steward_feed as sf  # noqa: E402
from tools.noctus.dev.access_tier_guard import _ROUTE_RE  # noqa: E402

PROD, CAND = "p" * 40, "c" * 40
AWAKE = frozenset({"core", "agents", "social-wiring", "seed"})
LIVE = ("core", "agents", "social-wiring")


def _ctx() -> rr.Context:
    return rr.Context(awake=AWAKE, live=LIVE, exposure_paths=frozenset({"deploy/fleet/docker-compose.prod.yml"}),
                      registry_paths=("seed/lib/backend/noctusai_lib/api/access_tiers.py",), route_re=_ROUTE_RE)


def _log(*commits: tuple[str, str, list[str]]) -> str:
    """The shape of `git log --reverse --first-parent -m --name-status --format=%x1e%H%x1f%s%x1f%b%x1f`."""
    return "".join(f"\x1e{sha}\x1f{subj}\x1f\x1f\n\n" + "".join(f"M\t{f}\n" for f in files) for sha, subj, files in commits)


class Env:
    """Fakes for every seam, recording what was called."""

    def __init__(self, tmp_path: Path, log: str, predeploy: dict[str, str] | None = None, *, steward: bool = True) -> None:
        self.calls: list[tuple] = []
        self.now = 1_000_000.0
        self.lines: list[str] = []
        self.log, self.predeploy, self.steward = log, predeploy or {}, steward
        self.bless_plan = {"status": "planned", "blessed_sha": CAND, "main_sha": "m" * 40, "prod_sha": PROD}
        self.bless_confirm = {"status": "blessed", "blessed_sha": CAND}
        self.build = "ready"
        self.deploy_status = "deployed"
        self.esc_file = tmp_path / "esc.ndjson"
        self.cut = ac.AutoCut(git=self.git, release_fn=self.release, predeploy_fn=self.pre, deploy_fn=self.deploy,
                              build_fn=lambda sha: self.build, is_steward_fn=lambda: self.steward, ctx_fn=_ctx,
                              state_path=tmp_path / "state.json", escalations_file=self.esc_file, clock=lambda: self.now,
                              emit=self.lines.append, env={"NOCTUS_STEWARD_DIR": str(tmp_path)})

    def git(self, *a, env_extra=None, stdin=None):
        return (0, self.log, "") if "log" in a else (0, "", "")

    def release(self, stage, confirm, sha=None):
        self.calls.append(("release", stage, confirm, sha))
        if stage == "bless":
            return self.bless_confirm if confirm else self.bless_plan
        return {"status": "promoted"}

    def pre(self, product):
        self.calls.append(("predeploy", product))
        r = self.predeploy.get(product, "ready")
        if isinstance(r, Exception):
            raise r
        return {"status": r}

    def deploy(self, product):
        self.calls.append(("deploy", product))
        return {"status": self.deploy_status}

    def confirmed(self, what: str) -> list[tuple]:
        return [c for c in self.calls if c[0] == what and (what != "release" or c[2])]


AUTO_LOG = _log(("a" * 40, "feat(agents): thread list", ["products/agents/frontend/src/pages/Threads.tsx"]),
                ("b" * 40, "docs: note", ["KNOWLEDGE-BASE/CONTEXT/PATTERNS/x.md"]))
OWNER_LOG = _log(("a" * 40, "feat(sw): leads table", ["products/social-wiring/backend/migrations/323_leads.sql"]),
                 ("b" * 40, "feat(agents): ui", ["products/agents/frontend/src/pages/Threads.tsx"]))


# -- the pure decision --------------------------------------------------------------------------------------------
def test_decide_cuts_only_auto_with_clean_predeploy():
    auto = {"tier": "auto", "reasons": []}
    assert ac.decide(verdict=auto, predeploy={"agents": "ready"}, products=["agents"], since_last_cut_s=None).action == "cut"
    assert ac.decide(verdict=auto, predeploy={}, products=[], since_last_cut_s=None).action == "cut"  # docs-only: no image
    d = ac.decide(verdict=auto, predeploy={"agents": "blocked"}, products=["agents"], since_last_cut_s=None)
    assert (d.action, d.category) == ("hold", "predeploy_not_clean")
    assert ac.decide(verdict=auto, predeploy={}, products=["agents"], since_last_cut_s=None).action == "hold"  # unmeasured
    assert ac.decide(verdict=None, predeploy={}, products=[], since_last_cut_s=None).action == "hold"
    owner = {"tier": "owner", "reasons": [{"code": "migration", "category": "prod_schema_data"}]}
    assert ac.decide(verdict=owner, predeploy={}, products=[], since_last_cut_s=None).category == "prod_schema_data"
    assert ac.decide(verdict=auto, predeploy={"agents": "ready"}, products=["agents"], since_last_cut_s=60).action == "wait"


# -- tick: idle -> cut --------------------------------------------------------------------------------------------
def test_auto_range_is_blessed_promoted_then_deployed_when_the_build_is_green(tmp_path):
    e = Env(tmp_path, AUTO_LOG)
    r = e.cut.tick(confirm=True)
    assert r["state"] == "building" and r["products"] == ["agents"]
    assert e.confirmed("release") == [("release", "bless", True, None), ("release", "promote", True, CAND)]
    assert ("predeploy", "agents") in e.calls and not e.confirmed("deploy")
    assert any(ln.startswith("AUTO-CUT ") for ln in e.lines)
    # the prod image is building: nothing is deployed yet
    e.build = "pending"
    assert e.cut.tick(confirm=True)["state"] == "building" and not e.confirmed("deploy")
    e.build = "ready"
    assert e.cut.tick(confirm=True)["state"] == "done"
    assert e.confirmed("deploy") == [("deploy", "agents")]
    assert "AUTO-CUT-DEPLOYED agents deployed " + CAND[:9] in e.lines


def test_dry_tick_never_pushes_or_deploys(tmp_path):
    e = Env(tmp_path, AUTO_LOG)
    assert e.cut.tick(confirm=False)["state"] == "would_cut"
    assert not e.confirmed("release") and not e.confirmed("deploy")


def test_non_steward_cannot_confirm_and_kill_switch_disables(tmp_path):
    e = Env(tmp_path, AUTO_LOG, steward=False)
    assert e.cut.tick(confirm=True)["state"] == "not_steward" and not e.confirmed("release")
    (tmp_path / ac.OFF_FILE).write_text("owner switch")
    assert Env(tmp_path, AUTO_LOG).cut.tick(confirm=True)["state"] == "disabled"


# -- tick: hold ---------------------------------------------------------------------------------------------------
def test_owner_tier_range_is_held_with_one_line_and_one_escalation_row(tmp_path):
    e = Env(tmp_path, OWNER_LOG)
    r = e.cut.tick(confirm=True)
    assert r["state"] == "hold" and r["category"] == "prod_schema_data"
    assert not e.confirmed("release")
    assert ("predeploy", "agents") not in e.calls  # a held range never spends a predeploy
    assert "main is linear: 1 later auto-tier commit(s) wait behind" in r["held_line"]
    assert ac.held_state(tmp_path / "state.json")["line"] == r["held_line"]
    e.cut.tick(confirm=True)  # the same hold again: no second line, no second row
    assert len([ln for ln in e.lines if ln.startswith("AUTO-CUT-HELD")]) == 1
    rows = esc.read(e.esc_file)
    assert len(rows) == 1 and rows[0]["kind"] == "hold" and rows[0]["category"] == "prod_schema_data" and rows[0]["rubric_owner"]


def test_dirty_or_unmeasurable_predeploy_holds(tmp_path):
    e = Env(tmp_path, AUTO_LOG, {"agents": "blocked"})
    r = e.cut.tick(confirm=True)
    assert r["state"] == "hold" and r["category"] == "predeploy_not_clean" and not e.confirmed("release")
    (tmp_path / "x").mkdir()
    e2 = Env(tmp_path / "x", AUTO_LOG, {"agents": RuntimeError("boom")})
    assert e2.cut.tick(confirm=True)["state"] == "hold"


def test_a_hold_clears_when_the_range_becomes_auto(tmp_path):
    e = Env(tmp_path, OWNER_LOG)
    e.cut.tick(confirm=True)
    assert ac.held_state(tmp_path / "state.json")
    e.log = AUTO_LOG
    e.cut.tick(confirm=False)
    assert ac.held_state(tmp_path / "state.json") is None


def test_unreadable_git_range_is_held_fail_closed(tmp_path):
    e = Env(tmp_path, "")
    e.git = lambda *a, **k: (128, "", "bad revision")
    e.cut.git = e.git
    e.cut.ctx_fn = _ctx
    assert e.cut.tick(confirm=True)["state"] == "hold" and not e.confirmed("release")


# -- rate limit, abort, pause --------------------------------------------------------------------------------------
def test_rate_limit_batches_then_allows(tmp_path):
    e = Env(tmp_path, AUTO_LOG)
    e.cut.tick(confirm=True)
    e.build = "ready"
    e.cut.tick(confirm=True)  # deploy -> done
    assert e.cut.tick(confirm=True)["state"] == "wait"
    e.now += ac.MIN_GAP_S + 1
    assert e.cut.tick(confirm=False)["state"] == "would_cut"


def test_bless_that_lands_a_different_sha_is_never_promoted(tmp_path):
    e = Env(tmp_path, AUTO_LOG)
    e.bless_confirm = {"status": "blessed", "blessed_sha": "d" * 40}  # dev moved between plan and push
    assert e.cut.tick(confirm=True)["state"] == "aborted"
    assert ("release", "promote", True, CAND) not in e.calls and any("AUTO-CUT-ABORTED" in ln for ln in e.lines)


def test_failed_deploy_pauses_until_resumed(tmp_path):
    e = Env(tmp_path, AUTO_LOG)
    e.cut.tick(confirm=True)
    e.deploy_status = "rolled_back"
    assert e.cut.tick(confirm=True)["state"] == "paused"
    assert e.cut.tick(confirm=True)["state"] == "paused" and len(e.confirmed("deploy")) == 1
    assert e.cut.resume()["state"] == "resumed"
    e.now += ac.MIN_GAP_S + 1
    assert e.cut.tick(confirm=False)["state"] in ("would_cut", "idle")
    assert [r["category"] for r in esc.read(e.esc_file)] == ["process"]


def test_stalled_build_pauses(tmp_path):
    e = Env(tmp_path, AUTO_LOG)
    e.cut.tick(confirm=True)
    e.build = "pending"
    e.now += ac.BUILD_TIMEOUT_S + 1
    assert e.cut.tick(confirm=True)["state"] == "paused"


# -- escalation telemetry -----------------------------------------------------------------------------------------
def test_escalation_record_enum_and_report(tmp_path):
    f = tmp_path / "e.ndjson"
    assert not esc.record("question", "vibes", "x", file=f)["ok"]
    assert not esc.record("question", "money", "  ", file=f)["ok"]
    assert esc.record("question", "money", "price change on the credits pack", slug="s1", file=f)["row"]["rubric_owner"] is True
    assert esc.record("question", "other", "which test runner to use", slug="s2", file=f)["row"]["rubric_owner"] is False
    rep = esc.report(f)
    assert rep["total"] == 2 and [r["slug"] for r in rep["not_rubric_questions"]] == ["s2"]
    assert rep["by_category"]["money"] == {"question": 1}


# -- the steward's tick -------------------------------------------------------------------------------------------
def test_steward_feed_tick_runs_the_autocut_fn_and_survives_its_failure(tmp_path):
    calls: list[int] = []
    out: list[str] = []

    def boom() -> None:
        calls.append(1)
        raise RuntimeError("tick failed")
    feed = sf.StewardFeed(sf.HandedRuns(tmp_path / "r.ndjson"), None, enqueue_fn=lambda s, r: {}, landed_fn=lambda s: {},
                          heartbeat_fn=lambda: {"ok": True}, superseded_fn=lambda s: None, autocut_fn=boom, emit=out.append)
    feed.tick()
    assert calls == [1] and any(ln.startswith("AUTO-CUT-ERROR RuntimeError") for ln in out)


def test_background_autocut_spawns_one_child_and_prints_its_lines(tmp_path):
    spawned: list[list[str]] = []
    out: list[str] = []
    now = [0.0]

    class Proc:
        done = False

        def poll(self):
            return 0 if self.done else None
    proc = Proc()

    def spawn(argv, log):
        spawned.append(argv)
        log.write_text("noise\nAUTO-CUT-HELD HELD x..y tier=owner\n" + json.dumps({"ok": True}) + "\n")
        return proc
    bg = sf.BackgroundAutoCut(str(tmp_path), gap_s=300, spawn=spawn, clock=lambda: now[0], emit=out.append, log=tmp_path / "l.log")
    bg()
    bg()  # a child is still running: no second spawn
    assert len(spawned) == 1 and spawned[0][-3:] == ["--auto-cut", "tick", "--auto-cut-confirm"][-3:] and out == []
    proc.done = True
    now[0] = 400
    bg()  # reaped: its AUTO-CUT lines are printed, and the gap allows the next child
    assert out == ["AUTO-CUT-HELD HELD x..y tier=owner"] and len(spawned) == 2
