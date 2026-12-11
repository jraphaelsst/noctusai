"""auto_cut: the steward's risk-judged cut - tier `auto` reaches prod without waiting for the owner's ask.

WHY (2026-12-11). Landed -> deployed took a median 26.8 h (p90 106.8 h); the prod build takes 10-15 min. The owner
(2026-12-11): "not whatever, brother. but we have enough knowledge to judge on the process... im not loosening the leash, im
just impatient with rookie decisions freezing the process that is much bigger." Mechanism: on the steward's tick, classify
the landed range `prod..<candidate>` (`release_risk`); tier `auto` + a clean predeploy_check per changed product => bless,
promote, then (when the prod image is built) `deploy_image` per changed product, whose auto-rollback is the net and whose
`record_deploy_outcomes` queues the existing DEPLOYED notices. Tier `owner` HOLDS the range: one line in the inbox/digest and
one escalation row. Main is linear: a held range blocks the later auto ranges behind it and the held line says so.

A TWO-PHASE state machine across ticks (the prod image is built by CI after `promote`, so a tick cannot do it all):
  idle     -> evaluate (rate limit, bless plan, classify, predeploy) -> cut: bless + promote -> building
  building -> the prod build is green? deploy the changed products in order -> idle (or `paused` on a failed deploy)

The leash: a kill switch (`NOCTUS_AUTO_CUT=off` or the file `auto-cut.off`), a rate limit (one cut per 30 min; commits
that land meanwhile batch into the next), steward-lease only, DRY unless confirm, and `paused` after any failed deploy until
the owner (or steward) runs `--auto-cut resume`. Nothing here edits a guard or an allowlist.

Seams (never patched): git, release_fn, predeploy_fn, deploy_fn, build_fn, is_steward_fn, notify_fn, clock, state_path.
KB: PATTERNS/devops/release-steward.md § 10.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from . import release_escalations as _esc
from . import release_risk as _risk

MIN_GAP_S = 30 * 60
BUILD_TIMEOUT_S = 90 * 60
STATE_FILE = "auto-cut-state.json"
OFF_FILE = "auto-cut.off"
_CLI = Path(__file__).resolve().parents[3] / "cli.py"

GitFn = Callable[..., tuple[int, str, str]]


def steward_dir(env: dict[str, str] | None = None) -> Path:
    e = env if env is not None else os.environ
    return Path(e.get("NOCTUS_STEWARD_DIR") or Path.home() / ".noctus")


# -- the pure decision --------------------------------------------------------------------------------------------
@dataclass
class Decision:
    action: str  # cut | hold | wait | idle
    reasons: list[str] = field(default_factory=list)
    category: str | None = None


def decide(*, verdict: dict[str, Any] | None, predeploy: dict[str, str], products: list[str],
           since_last_cut_s: float | None, min_gap_s: float = MIN_GAP_S) -> Decision:
    """Pure: cut only when the range is tier `auto` AND every changed product's predeploy_check is `ready` AND the rate
    limit allows. An unmeasured input (no verdict, a product with no predeploy result) is a HOLD, never a cut."""
    if since_last_cut_s is not None and since_last_cut_s < min_gap_s:
        return Decision("wait", [f"rate limit: last cut {int(since_last_cut_s // 60)} min ago (min {int(min_gap_s // 60)}); "
                                 "commits landing meanwhile batch into the next cut"])
    if verdict is None:
        return Decision("hold", ["no risk verdict (unmeasured is never auto)"], "unclassified")
    if verdict.get("tier") != _risk.AUTO:
        cats = sorted({r["category"] for r in verdict.get("reasons", [])}) or ["unclassified"]
        return Decision("hold", [r["code"] for r in verdict.get("reasons", [])][:5], cats[0])
    bad = [f"{p}={predeploy.get(p, 'unmeasured')}" for p in products if predeploy.get(p) != "ready"]
    if bad:
        return Decision("hold", [f"predeploy_check not clean: {', '.join(bad)}"], "predeploy_not_clean")
    return Decision("cut", [f"tier auto, {len(products)} product(s): {', '.join(products) or 'none (no image changes)'}"])


# -- state --------------------------------------------------------------------------------------------------------
class State:
    def __init__(self, path: Path) -> None:
        self.path = path

    def load(self) -> dict[str, Any]:
        try:
            d = json.loads(self.path.read_text(encoding="utf-8"))
            return d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            return {}

    def save(self, d: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(d, sort_keys=True, indent=1), encoding="utf-8")
        os.replace(tmp, self.path)


def held_state(path: Path | None = None) -> dict[str, Any] | None:
    """The currently held range (what the owner digest / inbox show), or None."""
    d = State(path or steward_dir() / STATE_FILE).load()
    return d.get("held") or None


class AutoCut:
    def __init__(self, *, git: GitFn, release_fn: Callable[..., dict[str, Any]],
                 predeploy_fn: Callable[[str], dict[str, Any]], deploy_fn: Callable[[str], dict[str, Any]],
                 build_fn: Callable[[str], str], is_steward_fn: Callable[[], bool],
                 ctx_fn: Callable[[], _risk.Context] | None = None, state_path: Path | None = None,
                 escalations_file: Path | None = None, clock: Callable[[], float] = time.time,
                 emit: Callable[[str], None] = lambda line: print(line, flush=True),
                 env: dict[str, str] | None = None, min_gap_s: float = MIN_GAP_S) -> None:
        self.git, self.release_fn, self.predeploy_fn, self.deploy_fn = git, release_fn, predeploy_fn, deploy_fn
        self.build_fn, self.is_steward_fn, self.clock, self.emit = build_fn, is_steward_fn, clock, emit
        self.env = env if env is not None else os.environ
        self.state = State(state_path or steward_dir(self.env) / STATE_FILE)
        self.esc_file, self.min_gap_s = escalations_file, min_gap_s
        self.ctx_fn = ctx_fn or (lambda: _risk.derive_context(added=_risk.git_added_lines(git)))

    # -- switches ------------------------------------------------------------------------------------------------
    def disabled(self) -> str | None:
        if str(self.env.get("NOCTUS_AUTO_CUT", "")).lower() in ("off", "0", "false", "no"):
            return "NOCTUS_AUTO_CUT=off"
        if (steward_dir(self.env) / OFF_FILE).exists():
            return f"{OFF_FILE} present"
        return None

    # -- one tick ------------------------------------------------------------------------------------------------
    def tick(self, confirm: bool = False) -> dict[str, Any]:
        """One pass. Without `confirm` nothing is pushed or deployed: the result says what WOULD happen."""
        off = self.disabled()
        if off:
            return {"state": "disabled", "detail": off}
        st = self.state.load()
        if st.get("paused"):
            return {"state": "paused", "detail": st["paused"], "next": "owner/steward: `--auto-cut resume` after reading why"}
        if confirm and not self.is_steward_fn():
            return {"state": "not_steward", "detail": "only the lease-holding steward acts; a dry pass is open to all"}
        if st.get("phase") == "building":
            return self._advance_build(st, confirm)
        return self._evaluate(st, confirm)

    def _since_last(self, st: dict[str, Any]) -> float | None:
        t = st.get("last_cut_ts")
        return None if t is None else self.clock() - float(t)

    def _evaluate(self, st: dict[str, Any], confirm: bool) -> dict[str, Any]:
        gap = self._since_last(st)
        if gap is not None and gap < self.min_gap_s:
            return {"state": "wait", **vars(decide(verdict=None, predeploy={}, products=[], since_last_cut_s=gap,
                                                   min_gap_s=self.min_gap_s))}
        plan = self.release_fn("bless", False)
        main, prod = plan.get("main_sha"), plan.get("prod_sha")
        if plan.get("status") == "planned" and plan.get("blessed_sha"):
            cand, need_bless = plan["blessed_sha"], True
        else:
            cand, need_bless = main, False
        if not (cand and prod) or cand == prod:
            self._clear_held(st)
            return {"state": "idle", "detail": plan.get("status") or "nothing to cut", "main": main, "prod": prod}
        verdict = _risk.classify_range(self.git, prod, cand, self.ctx_fn())
        products = list(verdict.get("products") or [])
        predeploy: dict[str, str] = {}
        if verdict.get("tier") == _risk.AUTO:
            for p in products:
                try:
                    predeploy[p] = str(self.predeploy_fn(p).get("status") or "unmeasured")
                except Exception as exc:  # noqa: BLE001 - an unmeasurable predeploy is a hold
                    predeploy[p] = f"unmeasured:{type(exc).__name__}"
        d = decide(verdict=verdict, predeploy=predeploy, products=products, since_last_cut_s=None)
        out = {"state": d.action, "candidate": cand, "prod": prod, "tier": verdict.get("tier"), "products": products,
               "reasons": d.reasons}
        if d.action == "hold":
            return {**out, **self._hold(st, prod, cand, verdict, d, predeploy)}
        self._clear_held(st)
        if not confirm:
            return {**out, "state": "would_cut", "need_bless": need_bless}
        return {**out, **self._cut(st, prod, cand, need_bless, products)}

    # -- hold ---------------------------------------------------------------------------------------------------
    def _hold(self, st: dict[str, Any], prod: str, cand: str, verdict: dict[str, Any], d: Decision,
              predeploy: dict[str, str]) -> dict[str, Any]:
        v = _risk.Verdict(tier=_risk.OWNER, reasons=verdict.get("reasons") or [], commits=verdict.get("commits") or [],
                          products=verdict.get("products") or [], held_at=verdict.get("held_at"),
                          blocked_auto_behind=int(verdict.get("blocked_auto_behind") or 0))
        if d.category == "predeploy_not_clean":
            v.reasons = [*v.reasons, {"code": "predeploy_not_clean", "category": "predeploy_not_clean",
                                      "detail": ", ".join(f"{k}={x}" for k, x in predeploy.items() if x != "ready")}]
        line = _risk.held_line(prod, cand, v)
        prev = st.get("held") or {}
        first_time = prev.get("candidate") != cand or prev.get("line") != line
        st["held"] = {"candidate": cand, "prod": prod, "line": line, "category": d.category, "since": prev.get("since") if not first_time else self.clock()}
        self.state.save(st)
        if first_time:  # one row and one line per distinct hold, never one per tick
            self.emit(f"AUTO-CUT-HELD {line}")
            _esc.record("hold", d.category or "unclassified", line, source="auto_cut", file=self.esc_file, clock=self.clock)
        return {"held_line": line, "category": d.category}

    def _clear_held(self, st: dict[str, Any]) -> None:
        if st.get("held"):
            st.pop("held")
            self.state.save(st)

    # -- cut ----------------------------------------------------------------------------------------------------
    def _cut(self, st: dict[str, Any], prod: str, cand: str, need_bless: bool, products: list[str]) -> dict[str, Any]:
        if need_bless:
            b = self.release_fn("bless", True)
            if b.get("status") != "blessed" or b.get("blessed_sha") != cand:
                # bless picks its own target at confirm time: if dev moved, `main` may now hold a range nobody judged.
                # Do NOT promote; the next tick re-classifies prod..main from scratch.
                self.emit(f"AUTO-CUT-ABORTED bless did not land the judged sha {cand[:9]} ({b.get('status')}); re-judging next tick")
                return {"state": "aborted", "detail": b.get("error") or b.get("reason") or b.get("status")}
        pr = self.release_fn("promote", True, sha=cand)
        if pr.get("status") not in ("promoted", "up_to_date"):
            self.emit(f"AUTO-CUT-ABORTED promote {cand[:9]}: {pr.get('status')} {pr.get('error') or pr.get('reason') or ''}".rstrip())
            return {"state": "aborted", "detail": pr.get("error") or pr.get("reason") or pr.get("status")}
        now = self.clock()
        st.update({"phase": "building", "prod_sha": cand, "products": products, "started_at": now, "last_cut_ts": now,
                   "deployed": []})
        self.state.save(st)
        self.emit(f"AUTO-CUT {prod[:9]}..{cand[:9]} promoted; products to deploy once the image is built: {', '.join(products) or 'none'}")
        return {"state": "building", "prod_sha": cand, "products": products}

    # -- phase 2 ------------------------------------------------------------------------------------------------
    def _advance_build(self, st: dict[str, Any], confirm: bool) -> dict[str, Any]:
        sha, products = st["prod_sha"], list(st.get("products") or [])
        if not products:
            return self._finish(st, "no image changes")
        verdict = self.build_fn(sha)
        if verdict == "pending" or verdict == "unavailable":
            if self.clock() - float(st.get("started_at") or 0) > BUILD_TIMEOUT_S:
                return self._pause(st, f"prod build for {sha[:9]} not done after {BUILD_TIMEOUT_S // 60} min ({verdict})", "process")
            return {"state": "building", "detail": f"build {verdict}", "prod_sha": sha}
        if verdict != "ready":
            return self._pause(st, f"prod build for {sha[:9]} {verdict}", "process")
        if not confirm:
            return {"state": "would_deploy", "prod_sha": sha, "products": [p for p in products if p not in st.get("deployed", [])]}
        for p in products:
            if p in st.get("deployed", []):
                continue
            res = self.deploy_fn(p)
            status = str(res.get("status") or "unknown")
            if status in ("deployed", "up_to_date"):
                st.setdefault("deployed", []).append(p)
                self.state.save(st)
                self.emit(f"AUTO-CUT-DEPLOYED {p} {status} {sha[:9]}")
                continue
            return self._pause(st, f"deploy_image {p} -> {status} (auto-rollback is the net; DEPLOY_FAILED notices are queued by deploy_image)",
                               "process")
        return self._finish(st, "all products deployed")

    def _finish(self, st: dict[str, Any], why: str) -> dict[str, Any]:
        sha = st.get("prod_sha", "")
        for k in ("phase", "prod_sha", "products", "started_at", "deployed"):
            st.pop(k, None)
        self.state.save(st)
        self.emit(f"AUTO-CUT-DONE {sha[:9]} ({why})")
        return {"state": "done", "detail": why, "prod_sha": sha}

    def _pause(self, st: dict[str, Any], why: str, category: str) -> dict[str, Any]:
        st["paused"] = why
        for k in ("phase", "products", "started_at"):
            st.pop(k, None)
        self.state.save(st)
        self.emit(f"AUTO-CUT-PAUSED {why}")
        _esc.record("hold", category, f"auto-cut paused: {why}", source="auto_cut", file=self.esc_file, clock=self.clock)
        return {"state": "paused", "detail": why}

    def resume(self) -> dict[str, Any]:
        st = self.state.load()
        was = st.pop("paused", None)
        self.state.save(st)
        return {"ok": True, "state": "resumed" if was else "not_paused", "was": was}


# -- Real wiring (subprocess seams; argv lists only; the CLI is always fresh code) ------------------------------
def _cli_json(args: list[str], cwd: str | None, timeout: int = 1800) -> dict[str, Any]:
    r = subprocess.run([sys.executable, str(_CLI), *args], cwd=cwd, capture_output=True, text=True,  # noqa: S603
                       timeout=timeout, check=False)
    try:
        d = json.loads(r.stdout[r.stdout.index("{"):r.stdout.rindex("}") + 1])
    except ValueError:
        return {"status": "error", "error": f"unparseable cli output rc={r.returncode}: {(r.stderr or r.stdout)[-200:]}"}
    return d if isinstance(d, dict) else {"status": "error", "error": "cli output is not an object"}


def real_autocut(cwd: str | None = None) -> AutoCut:
    """The live wiring. `build_fn` reads the `build-and-push.yml` run for the prod sha through release's own `_ci_verdict`."""
    from . import release as _rel

    def git(*a: str, env_extra=None, stdin=None):  # noqa: ARG001
        r = subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, check=False)  # noqa: S603
        return r.returncode, r.stdout, r.stderr

    def runner(cmd: list[str]):
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)  # noqa: S603
        return r.returncode, r.stdout, r.stderr

    def release_fn(stage: str, confirm: bool, sha: str | None = None) -> dict[str, Any]:
        args = ["--release", stage, *(["--release-confirm"] if confirm else []), *(["--release-sha", sha] if sha else [])]
        return _cli_json(args, cwd)

    def build_fn(sha: str) -> str:
        v = _rel._ci_verdict(runner, sha, "build-and-push.yml").get("verdict")
        return {"green": "ready", "pending": "pending", "red": "failed"}.get(str(v), "unavailable")

    def is_steward() -> bool:
        from .release_steward import SESSION_ENV, StewardStore
        return bool(StewardStore().heartbeat(os.environ.get(SESSION_ENV)).get("ok"))

    return AutoCut(git=git, release_fn=release_fn,
                   predeploy_fn=lambda p: _cli_json(["--predeploy-check", p], cwd, 3600),
                   deploy_fn=lambda p: _cli_json(["--deploy-image", p, "--deploy-image-confirm"], cwd),
                   build_fn=build_fn, is_steward_fn=is_steward)


def register(server) -> None:
    @server.tool(
        name="noctus.dev.auto_cut",
        description=(
            "The steward's risk-judged cut (KB release-steward.md § 10). action=status (state, held range line) | tick "
            "(evaluate once: classify prod..candidate, predeploy, bless+promote, then deploy changed products when the prod "
            "image is built; DRY unless confirm=True; confirm needs the steward lease) | resume (clear `paused` after a failed "
            "deploy). Tier `owner` holds the range (one line in the inbox/digest). Kill switch: NOCTUS_AUTO_CUT=off or the "
            "file ~/.noctus/auto-cut.off. CLI: --auto-cut. Never run a confirm tick from a non-steward session."
        ),
    )
    def _auto_cut(action: str = "status", confirm: bool = False, worktree_path: str | None = None) -> dict:
        if action == "status":
            st = State(steward_dir() / STATE_FILE).load()
            return {"ok": True, "state": st, "disabled": real_autocut(worktree_path).disabled()}
        ac = real_autocut(worktree_path)
        if action == "tick":
            return {"ok": True, **ac.tick(confirm=confirm)}
        if action == "resume":
            return ac.resume()
        return {"ok": False, "status": "error", "error": f"unknown action {action!r} (status|tick|resume)"}


__all__ = ["AutoCut", "Decision", "State", "decide", "held_state", "real_autocut", "register", "steward_dir"]
