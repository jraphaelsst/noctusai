"""Colocated tests for noctus.dev.deploy_image (C2 atomic image rollback).

Zero real SSH / waiting — run_remote + sleep are injected. The FakeDocker is a
small state machine (tags → ids, a running image, a scripted active-probe
sequence). Covers planned / up_to_date / deployed / rolled_back /
rollback_failed / error, the fail-safe snapshot-verify (refuse to deploy with
no confirmed rollback target), the active health probe, the safe docker+compose
allowlists, and the invariant that a confirmed deploy never emits a destructive
docker token.

Born hardened: an earlier version FALSELY reported `rolled_back` while prod was
left on the broken image (caught by a live validation that took social-wiring
down). These tests pin the fixes — snapshot-verify, rollback-verify,
--force-recreate, and the loud rollback_failed status.
"""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import build_scope as BS  # noqa: E402
from tools.noctus.dev import deploy_image as DI  # noqa: E402


def _now():
    return dt.datetime(2026, 5, 22, 12, 0, 0)


class FakeDocker:
    IMG = "ghcr.io/jraphaelsst/noctus-core"

    def __init__(self, running="G0", latest="NEW", health=("up",), snapshot_sticks=True,
                 pull_rc=0, up_rc=0, container_found=True, image_present=True, port="8000",
                 tunnel_restart_rc=0, revision="ABCDEF123456789012", prod_ancestor=True,
                 fetch_rc=0, prod_ref_rc=0, simulate_silent_noop_recreate=False,
                 smoke_rc=0):
        self.running = running
        self.tags = {f"{self.IMG}:latest": latest}
        self.health = list(health)
        self._h = 0
        self.snapshot_sticks = snapshot_sticks
        self.pull_rc, self.up_rc = pull_rc, up_rc
        self.container_found, self.image_present, self.port = container_found, image_present, port
        self.tunnel_restart_rc = tunnel_restart_rc
        self._acquired_ref: str | None = None  # last non-:previous `docker image inspect` ref
        # 2026-08-13 phantom-deploy fake: `compose up -d --force-recreate`
        # returns rc=0 (as it did in the real incident) but the container is
        # NEVER actually recreated — `.State`/health keep answering as the
        # OLD container. This is the exact shape the swap-verify guard exists
        # to catch (a healthy probe that is lying about which container it is).
        self.simulate_silent_noop_recreate = simulate_silent_noop_recreate
        # PROD-PIN ancestry guard fakes — default models the SAFE/happy path
        # (a properly-promoted image) so pre-existing tests exercise the full
        # code path unmodified; dedicated tests below flip these to exercise
        # each refusal branch.
        self.revision = revision            # None => no OCI revision label
        self.prod_ancestor = prod_ancestor  # False => revision NOT an ancestor of origin/prod
        self.fetch_rc = fetch_rc            # non-zero => git fetch fails (unverifiable)
        self.prod_ref_rc = prod_ref_rc      # non-zero => origin/prod unresolvable (unverifiable)
        self.smoke_rc = smoke_rc            # non-zero => in-image boot smoke fails
        self.log_text = "boot line\n"
        self.compose_rc, self.compose_text = 0, f"services:\n  core:\n    image: {self.IMG}:latest\n"
        self.head_rc = 0                    # non-zero => VPS `git rev-parse HEAD` fails
        self.calls: list[list[str]] = []

    def _id_of(self, ref_or_id):
        return self.tags.get(ref_or_id, ref_or_id)

    def __call__(self, cmd):
        self.calls.append(cmd)
        if cmd[0] == "cat" and cmd[1].endswith("docker-compose.prod.yml"):
            return (self.compose_rc, self.compose_text, "" if self.compose_rc == 0 else "No such file")
        if cmd[0] in ("test", "grep", "cat"):  # Redis-auth override/marker probe: no lockdown on this fake host
            return (1, "", "")
        if cmd[:2] == ["docker", "inspect"]:
            tmpl = cmd[3]
            if ".Image" in tmpl:
                return (1, "", "No such object") if not self.container_found else (0, self.running + "\n", "")
            if "Labels" in tmpl:  # PROD-PIN revision label lookup
                return (0, (self.revision + "\n") if self.revision else "<no value>\n", "")
            if "Healthcheck" in tmpl:  # _container_port prefers the healthcheck test
                return (0, f'["CMD","curl","-fsS","http://localhost:{self.port}/api/health"]\n'
                        if self.port else "", "")
            if "ExposedPorts" in tmpl:
                return (0, (self.port + "/tcp ") if self.port else "", "")
            return (0, "running\n", "")  # .State.Status
        if cmd[0] == "git":  # PROD-PIN ancestor check: ["git", "-C", repo_dir, <sub>, ...]
            sub = cmd[3] if len(cmd) > 3 else ""
            if sub == "fetch":
                return (self.fetch_rc, "", "" if self.fetch_rc == 0 else "network unreachable")
            if sub == "rev-parse" and cmd[4:5] == ["HEAD"]:
                return (self.head_rc, "" if self.head_rc else "VPSHEAD111\n", "" if self.head_rc == 0 else "not a repo")
            if sub == "rev-parse":
                return (self.prod_ref_rc, "" if self.prod_ref_rc else "PRODSHA123\n",
                        "" if self.prod_ref_rc == 0 else "unknown revision")
            if sub == "merge-base":
                return (0 if self.prod_ancestor else 1, "", "")
            return (0, "", "")
        if cmd[:2] == ["docker", "run"]:  # in-image boot smoke
            if self.smoke_rc == 0:
                return (0, "IMAGE BOOT SMOKE: ok — app imported, /api/health 200\n", "")
            return (self.smoke_rc, "", "ModuleNotFoundError: No module named 'multipart'\n"
                    "IMAGE BOOT SMOKE: FAILED — the app does not import/construct in this image.")
        if cmd[:2] == ["docker", "logs"]:  # failed-container log capture
            return (0, self.log_text, "")
        if cmd[:2] == ["docker", "restart"]:  # tunnel restart
            return (self.tunnel_restart_rc, "", "" if self.tunnel_restart_rc == 0 else "no such container")
        if cmd[:2] == ["docker", "commit"]:  # snapshot: commit container → :previous
            if not self.snapshot_sticks:
                return (1, "", "commit failed")
            self.tags[cmd[3]] = "COMMITTED"
            return (0, "", "")
        if cmd[:3] == ["docker", "image", "inspect"]:
            ref = cmd[5]  # docker image inspect -f {{.Id}} <ref>
            tag = ref.rsplit(":", 1)[1]
            if tag == "previous":
                return (0, self.tags[ref] + "\n", "") if ref in self.tags else (1, "", "No such image")
            if tag == "latest" and not self.image_present:
                return (1, "", "No such image")
            self._acquired_ref = ref  # the ref `up` is about to recreate the container onto
            return (0, self.tags.get(ref, "") + "\n", "")
        if cmd[:2] == ["docker", "tag"]:
            self.tags[cmd[3]] = self._id_of(cmd[2])
            return (0, "", "")
        if cmd[:2] == ["docker", "exec"]:  # active /api/health probe
            r = self.health[self._h] if self._h < len(self.health) else self.health[-1]
            self._h += 1
            return (0, "", "") if r == "up" else (1, "", "curl: connection refused")
        if cmd[:3] == ["docker", "compose", "-f"]:
            action = cmd[4]
            if action == "pull":
                return (self.pull_rc, "", "" if self.pull_rc == 0 else "manifest unknown")
            if action == "up":
                if self.up_rc != 0:
                    return (self.up_rc, "", "no such image")
                if self.simulate_silent_noop_recreate:
                    return (0, "", "")  # rc=0, but `self.running` never moves — the incident
                # recreate on whatever ref was just acquired (deploy) or retagged
                # (rollback) — NOT hardcoded to :latest, so a pinned tag=<sha>
                # deploy is modeled correctly (this is what the swap-verify guard
                # actually checks: the container must land on THAT id).
                target_ref = self._acquired_ref or f"{self.IMG}:latest"
                self.running = self.tags.get(target_ref, "")
                return (0, "", "")
        return (0, "", "")

    def flat(self):
        return " ".join(" ".join(c) for c in self.calls)

    def count(self, action):
        return sum(1 for c in self.calls if c[:3] == ["docker", "compose", "-f"] and c[4] == action)


def _run(fake, **kw):
    kw.setdefault("startup_grace", 0)  # tests: a failing probe → unhealthy immediately
    kw.setdefault("poll_interval", 5)
    # Zero real catalog I/O by default — "core" is always in-scope via
    # _catalog_scope_guard's ALWAYS_BUILD passthrough regardless of what this
    # returns, but injecting it keeps every pre-existing test from touching
    # the real Supabase catalog / build-scope.txt fallback file.
    kw.setdefault("live_products_fn", lambda: [])
    # No real local git I/O: default = no deploy/fleet/ drift between VPS HEAD and image.
    kw.setdefault("local_diff", lambda old, new: (True, [], ""))
    return DI.deploy_image("core", run_remote=fake, sleep=lambda s: None, now=_now, **kw)


# ── status paths ─────────────────────────────────────────────────
def test_dry_run_is_read_only():
    f = FakeDocker()
    r = _run(f, confirm=False)
    assert r["status"] == "planned" and r["current_image_id"] == "G0"
    assert "tag" not in f.flat() and f.count("pull") == 0 and f.count("up") == 0


def test_deployed_when_healthy():
    f = FakeDocker(running="G0", latest="NEW", health=("up",))
    r = _run(f, confirm=True)
    assert r["status"] == "deployed" and r["exit_code"] == 0
    assert r["new_image_id"] == "NEW" and r["health"] == "healthy"
    # snapshot via commit + verified, recreated exactly once (no rollback), force-recreate used
    assert ["docker", "commit", "noctus-core", "ghcr.io/jraphaelsst/noctus-core:previous"] in f.calls
    assert r["snapshot_id"] == "COMMITTED"
    assert f.count("up") == 1 and "--force-recreate" in f.flat()


# ── swap-verify (2026-08-13 phantom-deploy guard) ──────────────────
def test_deployed_records_landed_revision_and_running_image_id():
    """The success path also carries the proof, not just the claim."""
    f = FakeDocker(running="G0", latest="NEW", health=("up",))
    r = _run(f, confirm=True)
    assert r["status"] == "deployed"
    assert r["running_image_id"] == "NEW"
    assert r["landed_revision"] == "ABCDEF123456789012"


def test_swap_unverified_when_container_never_recreates():
    """The exact 2026-08-13 shape: `compose up` returns success, the health
    probe answers 'healthy' — because it's still the OLD container answering
    — and nothing but this guard would have caught it."""
    f = FakeDocker(running="OLD_ID", latest="NEW", health=("up",),
                   simulate_silent_noop_recreate=True)
    r = _run(f, confirm=True)
    assert r["status"] == "swap_unverified" and r["exit_code"] == 1
    assert r["running_image_id"] == "OLD_ID" and r["new_image_id"] == "NEW"
    assert "phantom-deploy" in r["reason"]
    assert "deploy_verify" in r["reason"]
    # never claims success, and never guesses a rollback either
    assert f.count("tag") == 0  # no retag attempted — no auto-rollback


def test_swap_unverified_never_restarts_the_tunnel():
    """Restarting cloudflared implies 'a real deploy just landed' — must not
    fire on an unverified swap."""
    f = FakeDocker(running="OLD_ID", latest="NEW", health=("up",),
                   simulate_silent_noop_recreate=True)
    r = _run(f, confirm=True)
    assert r["status"] == "swap_unverified"
    assert not any(c[:2] == ["docker", "restart"] for c in f.calls)


def test_up_to_date_when_pulled_equals_running():
    f = FakeDocker(running="SAME", latest="SAME")
    r = _run(f, confirm=True)
    assert r["status"] == "up_to_date" and f.count("up") == 0


def test_rolled_back_on_unhealthy_and_verified_restored():
    # new image unhealthy; rollback re-probe healthy + running back on the snapshot
    f = FakeDocker(running="G0", latest="BROKEN", health=("down", "up"))
    r = _run(f, confirm=True)
    assert r["status"] == "rolled_back" and r["exit_code"] == 1
    assert r["health"] == "unhealthy" and r["rollback_health"] == "healthy"
    # rollback retags :latest from the committed :previous, then force-recreates
    assert ["docker", "tag", "ghcr.io/jraphaelsst/noctus-core:previous",
            "ghcr.io/jraphaelsst/noctus-core:latest"] in f.calls
    assert f.count("up") == 2  # deploy + rollback


def test_rollback_failed_is_loud_when_not_restored():
    # rollback re-probe still unhealthy → must NOT claim rolled_back
    f = FakeDocker(running="G0", latest="BROKEN", health=("down", "down"))
    r = _run(f, confirm=True)
    assert r["status"] == "rollback_failed" and r["exit_code"] == 1
    assert "MANUAL RECOVERY" in r["reason"]


def test_snapshot_failsafe_refuses_to_deploy():
    # snapshot tag does not stick (containerd GC class) → REFUSE, container untouched
    f = FakeDocker(snapshot_sticks=False)
    r = _run(f, confirm=True)
    assert r["status"] == "error" and "REFUSING" in r["reason"]
    assert f.count("pull") == 0 and f.count("up") == 0  # nothing deployed


def test_source_local_skips_pull():
    f = FakeDocker(running="G0", latest="LOCALBUILT", health=("up",))
    r = _run(f, confirm=True, source="local", skip_compose_drift_check=True)
    assert r["status"] == "deployed" and r["source"] == "local"
    assert f.count("pull") == 0 and f.count("up") == 1


def test_source_local_missing_image_errors():
    f = FakeDocker(image_present=False)
    r = _run(f, confirm=True, source="local")
    assert r["status"] == "error" and "no image" in r["reason"]
    assert f.count("up") == 0


def test_invalid_source_errors():
    r = DI.deploy_image("core", run_remote=FakeDocker(), source="bogus", confirm=True)
    assert r["status"] == "error" and "source" in r["error"]


def test_dry_run_reports_source():
    r = _run(FakeDocker(), confirm=False, source="local")
    assert r["status"] == "planned" and r["source"] == "local"
    assert "locally-built" in r["message"]


def test_error_when_container_not_found():
    f = FakeDocker(container_found=False)
    r = _run(f, confirm=True)
    assert r["status"] == "error" and "not found" in r["error"]
    assert f.count("up") == 0


def test_pull_failure_aborts_without_touching_container():
    f = FakeDocker(pull_rc=1)
    r = _run(f, confirm=True)
    assert r["status"] == "error" and "pull" in r["reason"]
    assert f.count("up") == 0


# ── CATALOG-SCOPE GUARD (2026-09-17 incident) ──────────────────────
# `_run()` injects `live_products_fn=lambda: []` by default — "core" is
# always in-scope via `_catalog_scope_guard`'s ALWAYS_BUILD passthrough
# regardless, so every test above this section exercises the real
# refusal-vs-proceed branch unaffected. These tests flip `live_products_fn`
# explicitly to exercise the guard itself, on a NON-core product (so
# ALWAYS_BUILD can't accidentally paper over a broken check).
def test_catalog_scope_refuses_when_product_not_in_live_set():
    """The exact incident shape: a product absent from the catalog's live
    set (ativo=false OR deploy_scope != 'live') must refuse before any
    SSH/docker call."""
    f = FakeDocker()
    r = DI.deploy_image("erp-imobiliario", run_remote=f, sleep=lambda s: None, now=_now,
                        confirm=True, live_products_fn=lambda: ["orbity", "core"])
    assert r["status"] == "refused_catalog_scope" and r["exit_code"] == 1
    assert r["catalog_scope"]["in_scope"] is False
    assert "erp-imobiliario" in r["error"]
    assert "2026-09-17" in r["error"]
    assert "allow_inactive" in r["error"]
    assert f.calls == []  # container untouched — no SSH/docker call at all


def test_catalog_scope_refuses_on_dry_run_too():
    """The refusal applies regardless of confirm — an out-of-scope product
    can't even be PLANNED, mirroring the stale-tree gate's own convention."""
    f = FakeDocker()
    r = DI.deploy_image("erp-imobiliario", run_remote=f, sleep=lambda s: None, now=_now,
                        confirm=False, live_products_fn=lambda: ["orbity"])
    assert r["status"] == "refused_catalog_scope"
    assert f.calls == []


def test_catalog_scope_proceeds_when_product_is_live():
    """"core" is unconditionally in-scope via ALWAYS_BUILD (see `_run()`'s
    default), so the normal happy path (already exercised by every other
    test above) also proves the guard doesn't get in the way of a live
    product — and the passing catalog_scope verdict rides on the result."""
    f = FakeDocker(running="G0", latest="NEW", health=("up",))
    r = _run(f, confirm=True)
    assert r["status"] == "deployed"
    assert r["catalog_scope"]["in_scope"] is True


def test_catalog_scope_allow_inactive_bypasses_and_records_finding(tmp_path, monkeypatch):
    """Force even "core" out of scope (an unresolvable catalog, so
    ALWAYS_BUILD's normal passthrough never fires) to prove allow_inactive
    genuinely bypasses the refusal rather than the test merely observing
    the always-in-scope default — and that the bypass is never silent."""
    monkeypatch.setattr(BS, "SCOPE_PATH", tmp_path / "nope.txt")

    def _boom():
        raise RuntimeError("no creds")

    f = FakeDocker(running="G0", latest="NEW", health=("up",))
    r = _run(f, confirm=True, live_products_fn=_boom, allow_inactive=True)
    assert r["status"] == "deployed"
    assert r["allow_inactive"] is True
    # The bypass is recorded, never silent.
    assert r["catalog_scope"]["in_scope"] is False
    assert r["catalog_scope"]["catalog_source"] == "unavailable"


def test_catalog_scope_lookup_failure_refuses_never_assumes_live(tmp_path, monkeypatch):
    """Fail-closed: neither the live catalog nor the build-scope.txt
    fallback can answer → refuse, never assume the product may proceed."""
    monkeypatch.setattr(BS, "SCOPE_PATH", tmp_path / "nope.txt")

    def _boom():
        raise RuntimeError("SUPABASE_URL / SUPABASE_SERVICE_ROLE_KEY are not set")

    f = FakeDocker()
    r = DI.deploy_image("erp-imobiliario", run_remote=f, sleep=lambda s: None, now=_now,
                        confirm=True, live_products_fn=_boom)
    assert r["status"] == "refused_catalog_scope"
    assert r["catalog_scope"]["catalog_source"] == "unavailable"
    assert f.calls == []


# ── PROD-PIN ancestry guard (2026-07-20) ──────────────────────────
# Default FakeDocker() already models the SAFE/happy path (revision present +
# an ancestor of origin/prod) — see test_deployed_when_healthy for the
# implicit regression coverage. These tests flip each fake exclusively to
# exercise one refusal branch, or the two documented bypass shapes.

def test_ancestry_guard_default_path_records_source_revision():
    f = FakeDocker(running="G0", latest="NEW", health=("up",))
    r = _run(f, confirm=True)
    assert r["status"] == "deployed"
    assert r["source_revision"] == "ABCDEF123456789012"


def test_ancestry_guard_refuses_when_image_has_no_revision_label():
    f = FakeDocker(running="G0", latest="NEW", health=("up",), revision=None)
    r = _run(f, confirm=True)
    assert r["status"] == "error" and r["exit_code"] == 1
    assert "PROD-PIN GUARD" in r["reason"] and "label" in r["reason"]
    assert f.count("up") == 0  # container untouched — never recreated


def test_ancestry_guard_refuses_when_not_ancestor_of_prod():
    f = FakeDocker(running="G0", latest="NEW", health=("up",), prod_ancestor=False)
    r = _run(f, confirm=True)
    assert r["status"] == "error" and r["exit_code"] == 1
    assert "PROD-PIN GUARD" in r["reason"] and "NOT an ancestor" in r["reason"]
    assert r["source_revision"] == "ABCDEF123456789012"
    assert f.count("up") == 0


def test_ancestry_guard_refuses_fail_closed_when_fetch_unverifiable():
    f = FakeDocker(running="G0", latest="NEW", health=("up",), fetch_rc=1)
    r = _run(f, confirm=True)
    assert r["status"] == "error" and r["exit_code"] == 1
    assert "PROD-PIN GUARD" in r["reason"] and "unverifiable" in r["reason"]
    assert f.count("up") == 0


def test_ancestry_guard_refuses_fail_closed_when_prod_ref_unresolvable():
    f = FakeDocker(running="G0", latest="NEW", health=("up",), prod_ref_rc=1)
    r = _run(f, confirm=True)
    assert r["status"] == "error" and r["exit_code"] == 1
    assert "PROD-PIN GUARD" in r["reason"] and "unverifiable" in r["reason"]
    assert f.count("up") == 0


def test_skip_ancestry_check_overrides_missing_label():
    f = FakeDocker(running="G0", latest="NEW", health=("up",), revision=None)
    r = _run(f, confirm=True, skip_ancestry_check=True, skip_compose_drift_check=True)
    assert r["status"] == "deployed"
    assert "source_revision" not in r


def test_skip_ancestry_check_overrides_non_ancestor():
    f = FakeDocker(running="G0", latest="NEW", health=("up",), prod_ancestor=False)
    r = _run(f, confirm=True, skip_ancestry_check=True)
    assert r["status"] == "deployed"


def test_ancestry_guard_skipped_when_source_is_local():
    # source='local' (build-on-VPS) is a deliberate on-box human action —
    # the guard only applies to the risky floating-tag GHCR-pull path.
    f = FakeDocker(running="G0", latest="LOCALBUILT", health=("up",), revision=None)
    r = _run(f, confirm=True, source="local", skip_compose_drift_check=True)
    assert r["status"] == "deployed"
    assert "source_revision" not in r


def test_ancestry_guard_skipped_when_tag_is_pinned_sha():
    # A pinned tag=<sha> deploy already carries verifiable identity in the
    # tag itself — no need to consult the OCI label or origin/prod at all.
    f = FakeDocker(running="G0", health=("up",), revision=None)
    f.tags[f"{FakeDocker.IMG}:abc123def456"] = "PINNEDID"
    r = _run(f, confirm=True, tag="abc123def456", skip_compose_drift_check=True)
    assert r["status"] == "deployed"
    assert "source_revision" not in r


def test_ancestry_guard_not_consulted_on_up_to_date():
    # Nothing to deploy => the guard (and its git calls) never even runs.
    f = FakeDocker(running="SAME", latest="SAME", revision=None)
    r = _run(f, confirm=True)
    assert r["status"] == "up_to_date"
    assert not any(c[0] == "git" for c in f.calls)


def test_git_allowlist_blocks_off_list_subcommand():
    calls = []
    try:
        DI._git(lambda cmd: calls.append(cmd) or (0, "", ""), "/opt/x", "push", "origin")
        assert False, "expected ValueError for git push"
    except ValueError as e:
        assert "allowlist" in str(e)
    assert calls == []


def test_image_revision_returns_none_on_no_value_placeholder():
    f = FakeDocker(revision=None)
    assert DI._image_revision(f, f"{FakeDocker.IMG}:latest") is None


def test_image_revision_returns_sha_when_labeled():
    f = FakeDocker(revision="DEADBEEF0000")
    assert DI._image_revision(f, f"{FakeDocker.IMG}:latest") == "DEADBEEF0000"


# ── safety invariants ────────────────────────────────────────────
def test_never_emits_destructive_docker_tokens():
    f = FakeDocker(running="G0", latest="BROKEN", health=("down", "up"))
    _run(f, confirm=True)  # full deploy + rollback path
    flat = f.flat()
    for banned in DI._BANNED_TOKENS:
        assert banned not in flat, f"deploy_image emitted a banned token: {banned!r}"


def test_docker_allowlist_blocks_destructive():
    calls = []
    try:
        DI._docker(lambda cmd: calls.append(cmd) or (0, "", ""), "rmi", "x")
        assert False, "expected ValueError for docker rmi"
    except ValueError as e:
        assert "allowlist" in str(e)
    assert calls == []


def test_compose_allowlist_blocks_down():
    calls = []
    try:
        DI._compose(lambda cmd: calls.append(cmd) or (0, "", ""), "cf", "down")
        assert False, "expected ValueError for compose down"
    except ValueError as e:
        assert "allowlist" in str(e)
    assert calls == []


def test_active_probe_waits_through_startup_then_healthy():
    f = FakeDocker(health=("down", "down", "up"))
    naps = []
    status, states = DI._poll_health(f, lambda s: naps.append(s), "noctus-core",
                                     timeout=150, interval=5, port="8000", startup_grace=20)
    assert status == "healthy" and states[-1].startswith("up")
    assert len(naps) == 2  # waited through two 'down' probes within the grace window


def test_active_probe_unhealthy_past_grace():
    f = FakeDocker(health=("down",))
    status, _states = DI._poll_health(f, lambda s: None, "noctus-core",
                                      timeout=150, interval=5, port="8000", startup_grace=0)
    assert status == "unhealthy"  # past grace + still failing → fast rollback


def test_health_probe_path_comes_from_the_service_healthcheck():
    """2026-10-10: a hardcoded /api/health 404'd the healthy transcriber (/healthz)
    into a failed rollback. The probe path and grace come from its own HEALTHCHECK."""
    hc = ('{"Test":["CMD","curl","-fsS","http://localhost:9000/healthz"],'
          '"Interval":30000000000,"StartPeriod":120000000000}')
    runner = lambda cmd: (0, hc + "\n", "")
    assert DI._container_health_probe(runner, "noctus-transcriber") == ("/healthz", 120)


def test_health_probe_defaults_to_api_health_for_products():
    hc = '{"Test":["CMD","curl","-fsS","http://localhost:8000/api/health"]}'
    assert DI._container_health_probe(lambda cmd: (0, hc, ""), "noctus-core") == ("/api/health", 0)
    assert DI._container_health_probe(lambda cmd: (0, "", ""), "x") == ("/api/health", 0)


def test_active_probe_curls_the_given_path():
    f = FakeDocker(health=("up",))
    status, _ = DI._poll_health(f, lambda s: None, "noctus-transcriber",
                                timeout=30, interval=5, port="9000", path="/healthz")
    execs = [c for c in f.calls if c[:2] == ["docker", "exec"]]
    assert status == "healthy" and execs[-1][-1] == "http://localhost:9000/healthz"


def test_python_only_healthcheck_is_not_curl_probed():
    """The transcriber image has no curl; its HEALTHCHECK runs python. The active
    `docker exec curl` probe would never pass, so docker's own health is polled."""
    py = '["CMD","python","-c","import urllib.request; urllib.request.urlopen(\'http://localhost:9000/healthz\')"]'
    assert DI._healthcheck_uses_curl(lambda cmd: (0, py, ""), "noctus-transcriber") is False
    curl = '["CMD","curl","-fsS","http://localhost:8000/api/health"]'
    assert DI._healthcheck_uses_curl(lambda cmd: (0, curl, ""), "noctus-core") is True


def test_docker_health_status_is_polled_without_a_port():
    seq = iter(["running", "starting", "running", "healthy"])
    def runner(cmd):
        return (0, next(seq) + "\n", "")
    status, states = DI._poll_health(runner, lambda s: None, "noctus-transcriber",
                                     timeout=60, interval=5, port=None)
    assert status == "healthy" and states[-1] == "healthy"


def test_tool_registers_with_dotted_name():
    captured = {}

    class _Srv:
        def tool(self, name, description):
            captured["name"] = name
            return lambda fn: fn

    DI.register(_Srv())
    assert captured["name"] == "noctus.dev.deploy_image"


# ── tunnel-restart + edge-reachability legs ───────────────────────

def test_deployed_restarts_tunnel_on_success():
    """After a healthy deploy, noctus-tunnel must be restarted (leg a)."""
    f = FakeDocker(running="G0", latest="NEW", health=("up",))
    r = _run(f, confirm=True)
    assert r["status"] == "deployed"
    # restart should have been called on noctus-tunnel
    restart_calls = [c for c in f.calls if c[:2] == ["docker", "restart"]]
    assert restart_calls, "docker restart not called after successful deploy"
    assert restart_calls[0] == ["docker", "restart", "noctus-tunnel"]
    assert r["tunnel_restart"] is True
    assert "tunnel_msg" in r


def test_tunnel_restart_not_called_on_dry_run():
    """Dry-run must never restart the tunnel."""
    f = FakeDocker(running="G0", latest="NEW", health=("up",))
    r = _run(f, confirm=False)
    assert r["status"] == "planned"
    restart_calls = [c for c in f.calls if c[:2] == ["docker", "restart"]]
    assert not restart_calls, "docker restart emitted during dry-run"


def test_tunnel_restart_not_called_on_rollback():
    """Failed deploy that triggers rollback must NOT restart the tunnel."""
    f = FakeDocker(running="G0", latest="BROKEN", health=("down", "up"))
    r = _run(f, confirm=True)
    assert r["status"] == "rolled_back"
    restart_calls = [c for c in f.calls if c[:2] == ["docker", "restart"]]
    assert not restart_calls, "docker restart emitted after rolled_back"


def test_tunnel_restart_not_called_on_up_to_date():
    """up_to_date (no recreate) must not restart the tunnel."""
    f = FakeDocker(running="SAME", latest="SAME")
    r = _run(f, confirm=True)
    assert r["status"] == "up_to_date"
    restart_calls = [c for c in f.calls if c[:2] == ["docker", "restart"]]
    assert not restart_calls, "docker restart emitted on up_to_date"


def test_tunnel_restart_failure_surfaces_warning():
    """If the tunnel restart fails, the deploy still reports deployed but
    includes tunnel_warning so the operator knows."""
    f = FakeDocker(running="G0", latest="NEW", health=("up",), tunnel_restart_rc=1)
    r = _run(f, confirm=True)
    assert r["status"] == "deployed"  # deploy itself succeeded
    assert r["tunnel_restart"] is False
    assert "tunnel_warning" in r


_EDGE_HOST = "https://edge.example.test"  # fake edge host; value irrelevant to the assertions


def test_edge_check_ok_when_hostname_provided_and_reachable():
    """When edge_hostname is provided and the fake http returns ok=True,
    edge_check is present in the result."""
    f = FakeDocker(running="G0", latest="NEW", health=("up",))

    def _fake_http(hostname):
        assert "https://" in hostname
        return True, "edge reachable: HTTP 200"

    r = DI.deploy_image(
        "core", run_remote=f, sleep=lambda s: None, now=_now,
        confirm=True, startup_grace=0, poll_interval=5,
        edge_hostname=_EDGE_HOST,
        http=_fake_http, local_diff=lambda o, n: (True, [], ""),
    )
    assert r["status"] == "deployed"
    assert r.get("edge_check") == "edge reachable: HTTP 200"
    assert "edge_warning" not in r


def test_edge_check_surfaces_warning_when_unreachable():
    """When edge_hostname is provided and the fake http returns ok=False,
    edge_warning must be present and contain a manual-fix hint."""
    f = FakeDocker(running="G0", latest="NEW", health=("up",))

    def _fake_http(hostname):
        return False, "edge timeout/unreachable after tunnel restart: timed out"

    r = DI.deploy_image(
        "core", run_remote=f, sleep=lambda s: None, now=_now,
        confirm=True, startup_grace=0, poll_interval=5,
        edge_hostname=_EDGE_HOST,
        http=_fake_http, local_diff=lambda o, n: (True, [], ""),
    )
    assert r["status"] == "deployed"  # still deployed; warning is advisory
    assert "edge_warning" in r
    assert "docker restart" in r["edge_warning"]
    assert "edge_check" not in r


def test_edge_check_skipped_when_no_hostname():
    """When edge_hostname is not provided, neither edge_check nor edge_warning
    should appear in the result."""
    f = FakeDocker(running="G0", latest="NEW", health=("up",))
    r = _run(f, confirm=True)
    assert r["status"] == "deployed"
    assert "edge_check" not in r
    assert "edge_warning" not in r


def test_restart_in_docker_allowlist():
    """'restart' must be in _DOCKER_ALLOWED so the tunnel restart doesn't raise."""
    assert "restart" in DI._DOCKER_ALLOWED


def test_curl_edge_returns_true_on_http_error_response():
    """_curl_edge returns ok=True for any HTTP status (including 4xx/5xx) —
    that proves CF forwarded to the origin. Only a connection error → ok=False."""
    import urllib.error
    import urllib.response
    import io

    # Simulate HTTP 403 (CF WAF block, but edge reached origin) — ok=True
    class _FakeSocket:
        def read(self, *a): return b""
        def readinto(self, buf): return 0
        def readline(self, *a): return b""

    # We test the exception branch directly via a fake HTTPError
    exc = urllib.error.HTTPError(
        url="https://core.example.com", code=403, msg="Forbidden",
        hdrs={}, fp=io.BytesIO(b""),
    )

    def _fake_urlopen(req, timeout):
        raise exc

    # Monkey-patch urllib.request.urlopen for this narrow test
    orig = urllib.request.urlopen
    urllib.request.urlopen = _fake_urlopen
    try:
        ok, detail = DI._curl_edge("https://core.example.com")
        assert ok is True
        assert "403" in detail
    finally:
        urllib.request.urlopen = orig


def test_curl_edge_returns_false_on_timeout():
    """_curl_edge returns ok=False for a connection timeout."""
    import urllib.request

    def _fake_urlopen(req, timeout):
        raise TimeoutError("timed out")

    orig = urllib.request.urlopen
    urllib.request.urlopen = _fake_urlopen
    try:
        ok, detail = DI._curl_edge("https://core.example.com")
        assert ok is False
        assert "unreachable" in detail
    finally:
        urllib.request.urlopen = orig


# ── SANCTIONED NON-PRODUCT SERVICE ALLOWLIST (deploy/fleet/services.txt) ──
def test_allowlisted_service_passes_the_catalog_scope_guard(tmp_path, monkeypatch):
    from tools.noctus.dev import build_scope as BS
    svc = tmp_path / "services.txt"
    svc.write_text("# c\ntranscriber\n")
    monkeypatch.setattr(BS, "SERVICES_PATH", svc)
    f = FakeDocker()
    r = DI.deploy_image("transcriber", run_remote=f, sleep=lambda s: None, now=_now,
                        confirm=False, live_products_fn=lambda: ["orbity"])
    assert r["status"] != "refused_catalog_scope"
    assert r["catalog_scope"]["in_scope"] is True
    assert r["catalog_scope"]["sanctioned_service"] is True


def test_non_allowlisted_inactive_product_still_refused_with_services_file(tmp_path, monkeypatch):
    from tools.noctus.dev import build_scope as BS
    svc = tmp_path / "services.txt"
    svc.write_text("transcriber\n")
    monkeypatch.setattr(BS, "SERVICES_PATH", svc)
    f = FakeDocker()
    r = DI.deploy_image("erp-imobiliario", run_remote=f, sleep=lambda s: None, now=_now,
                        confirm=True, live_products_fn=lambda: ["orbity"])
    assert r["status"] == "refused_catalog_scope"
    assert f.calls == []


def test_allowlist_does_not_leak_into_migrate_product_guard(tmp_path, monkeypatch):
    from tools.noctus.dev import build_scope as BS
    from tools.noctus.dev import _catalog_scope_guard as G
    svc = tmp_path / "services.txt"
    svc.write_text("transcriber\n")
    monkeypatch.setattr(BS, "SERVICES_PATH", svc)
    assert G.check_catalog_scope("transcriber", lambda: ["orbity"])["in_scope"] is False


# ── BOOT SMOKE (2026-10-10): the exact image id is boot-checked before the swap ──
def _smoke_calls(f):
    return [c for c in f.calls if c[:2] == ["docker", "run"]]


def test_boot_smoke_runs_on_the_new_image_id_before_the_swap():
    f = FakeDocker(running="G0", latest="NEWID", health=("up",))
    r = _run(f, confirm=True)
    assert r["status"] == "deployed"
    assert r["boot_smoke"]["status"] == "passed"
    (smoke,) = _smoke_calls(f)
    assert smoke[smoke.index("--network") + 1] == "none"
    assert "REDIS_URL=" in smoke
    assert smoke[smoke.index("-w") + 1] == "/app/products/core/backend"
    assert smoke[smoke.index("-c") - 1] == "NEWID"  # the id, not a floating tag
    assert "def main()" in smoke[smoke.index("-c") + 1]  # the real payload script
    up_idx = next(i for i, c in enumerate(f.calls) if c[:3] == ["docker", "compose", "-f"] and c[4] == "up")
    assert f.calls.index(smoke) < up_idx


def test_boot_smoke_failure_refuses_and_leaves_container_untouched():
    f = FakeDocker(running="G0", latest="BROKEN", smoke_rc=1)
    r = _run(f, confirm=True)
    assert r["status"] == "error" and r["exit_code"] == 1
    assert "BOOT SMOKE" in r["reason"] and "multipart" in r["reason"]
    assert r["boot_smoke"]["status"] == "failed"
    assert f.count("up") == 0 and f.running == "G0"


def test_boot_smoke_covers_source_local():
    f = FakeDocker(running="G0", latest="LOCALBUILT", smoke_rc=1)
    r = _run(f, confirm=True, source="local")
    assert r["status"] == "error" and r["boot_smoke"]["status"] == "failed"
    assert f.count("pull") == 0 and f.count("up") == 0


def test_skip_boot_smoke_is_recorded_and_runs_nothing():
    f = FakeDocker(running="G0", latest="NEWID", smoke_rc=1)
    r = _run(f, confirm=True, skip_boot_smoke=True)
    assert r["status"] == "deployed"
    assert r["boot_smoke"]["status"] == "skipped"
    assert _smoke_calls(f) == []


def test_boot_smoke_not_applicable_without_a_product_backend():
    class _SvcDocker(FakeDocker):
        IMG = "ghcr.io/jraphaelsst/noctus-no-such-backend-svc"
    f = _SvcDocker(running="G0", latest="NEWID", health=("up",))
    r = DI.deploy_image("no-such-backend-svc", run_remote=f, sleep=lambda s: None, now=_now,
                        confirm=True, startup_grace=0, live_products_fn=lambda: ["no-such-backend-svc"],
                        local_diff=lambda o, n: (True, [], ""))
    assert r["boot_smoke"]["status"] == "not_applicable"
    assert _smoke_calls(f) == []


def test_boot_smoke_not_run_on_dry_run_or_up_to_date():
    f = FakeDocker(running="SAME", latest="SAME")
    _run(f, confirm=True)
    f2 = FakeDocker()
    _run(f2, confirm=False)
    assert _smoke_calls(f) == [] and _smoke_calls(f2) == []


# ── SSH TRANSPORT failures (2026-10-12): never an image/rollback verdict ──
_NET = "ssh: connect to host 72.61.28.36 port 22: Network is unreachable"
_MUX = ("mux_client_request_session: read from master failed: Broken pipe\n"
        "Failed to connect to new control master")


class _LinkDrop(FakeDocker):
    """FakeDocker whose SSH link fails on chosen legs: `drop` maps a leg name
    (smoke | commit | up) to (rc, stderr). `up_lands` = the recreate really
    happened despite the dropped `up` call."""

    def __init__(self, drop, up_lands=False, post_inspect_fails=False, **kw):
        super().__init__(**kw)
        self.drop, self.up_lands, self.post_inspect_fails = drop, up_lands, post_inspect_fails
        self._up_dropped = False

    def __call__(self, cmd):
        if cmd[:2] == ["docker", "run"] and "smoke" in self.drop:
            self.calls.append(cmd)
            return (self.drop["smoke"][0], "", self.drop["smoke"][1])
        if cmd[:2] == ["docker", "commit"] and "commit" in self.drop:
            self.calls.append(cmd)
            return (self.drop["commit"][0], "", self.drop["commit"][1])
        if cmd[:3] == ["docker", "compose", "-f"] and cmd[4] == "up" and "up" in self.drop \
                and not self._up_dropped:
            self.calls.append(cmd)
            self._up_dropped = True
            if self.up_lands:
                self.running = self.tags.get(f"{self.IMG}:latest", "")
            return (self.drop["up"][0], "", self.drop["up"][1])
        if self._up_dropped and self.post_inspect_fails and cmd[:2] == ["docker", "inspect"] \
                and ".Image" in cmd[3]:
            self.calls.append(cmd)
            return (255, "", _NET)
        return super().__call__(cmd)


def test_is_transport_failure_classifier():
    assert DI._is_transport_failure(255, "")
    assert DI._is_transport_failure(1, _NET)
    assert DI._is_transport_failure(1, _MUX)
    assert not DI._is_transport_failure(1, "ModuleNotFoundError: No module named 'multipart'")
    # an in-image "Network is unreachable" (boot smoke runs --network none) is a REAL verdict
    assert not DI._is_transport_failure(1, "OSError: [Errno 101] Network is unreachable")


def test_boot_smoke_transport_failure_is_unmeasured_not_a_dependency_verdict():
    f = _LinkDrop({"smoke": (255, _NET)}, running="G0", latest="NEWID")
    r = _run(f, confirm=True)
    assert r["status"] == "error" and r["exit_code"] == 1
    assert r["boot_smoke"]["status"] == "unmeasured"
    assert "NOT judged" in r["reason"] and "requirements.txt" not in r["reason"]
    assert r["transport_failure"] is True
    assert f.count("up") == 0 and f.running == "G0"


def test_snapshot_failure_reports_rc_and_stderr():
    f = FakeDocker(snapshot_sticks=False)
    r = _run(f, confirm=True)
    assert r["status"] == "error" and "rc=1" in r["reason"] and "commit failed" in r["reason"]
    assert r["transport_failure"] is False


def test_snapshot_transport_failure_with_empty_stderr_is_labelled():
    f = _LinkDrop({"commit": (255, "")}, running="G0", latest="NEWID")
    r = _run(f, confirm=True)
    assert r["status"] == "error" and r["transport_failure"] is True
    assert "rc=255" in r["reason"] and "SSH TRANSPORT" in r["reason"]


def test_compose_up_mux_drop_with_swap_landed_reports_deployed_not_rollback():
    f = _LinkDrop({"up": (255, _MUX)}, up_lands=True, running="G0", latest="NEWID", health=("up",))
    r = _run(f, confirm=True)
    assert r["status"] == "deployed" and r["exit_code"] == 0
    assert "SSH connection" in r["message"]
    assert f.count("up") == 1  # no rollback force-recreate


def test_compose_up_mux_drop_swap_not_landed_is_error_not_rolled_back():
    f = _LinkDrop({"up": (255, _MUX)}, up_lands=False, running="G0", latest="NEWID")
    r = _run(f, confirm=True)
    assert r["status"] == "error" and r["transport_failure"] is True
    assert "did NOT land" in r["reason"] and f.running == "G0"
    assert f.count("up") == 1


def test_compose_up_mux_drop_with_undeterminable_state_is_unverified():
    f = _LinkDrop({"up": (255, _MUX)}, up_lands=True, post_inspect_fails=True,
                  running="G0", latest="NEWID")
    r = _run(f, confirm=True)
    assert r["status"] == "unverified" and r["exit_code"] == 1
    assert "deploy_verify" in r["reason"]
    assert f.count("up") == 1  # NOT rolled back


def test_compose_up_real_failure_still_rolls_back():
    f = FakeDocker(running="G0", latest="NEWID", up_rc=1)
    r = _run(f, confirm=True)
    assert r["status"] in ("rolled_back", "rollback_failed")


# ── compose-drift guard + failed-container logs (2026-10-21) ──


def test_compose_drift_refuses_before_swap_and_names_files():
    f = FakeDocker(running="G0", latest="NEW", health=("up",))
    r = _run(f, confirm=True,
             local_diff=lambda o, n: (True, ["deploy/fleet/docker-compose.prod.yml"], ""))
    assert r["status"] == "compose_drift" and r["exit_code"] == 1 and r["ok"] is False
    assert r["changed_files"] == ["deploy/fleet/docker-compose.prod.yml"]
    assert "deploy_pull" in r["reason"]
    assert f.count("up") == 0  # never swapped


def test_compose_drift_ok_when_diff_empty_and_when_head_equals_revision():
    f = FakeDocker(running="G0", latest="NEW", health=("up",))
    assert _run(f, confirm=True)["status"] == "deployed"
    f2 = FakeDocker(running="G0", latest="NEW", health=("up",))
    boom = lambda o, n: (_ for _ in ()).throw(AssertionError("diff must not run"))
    # make HEAD equal the image revision
    f2.revision = "VPSHEAD111"
    r = _run(f2, confirm=True, skip_ancestry_check=True, local_diff=boom)
    assert r["status"] == "deployed"


def test_compose_drift_unverified_when_vps_head_unreadable():
    f = FakeDocker(running="G0", latest="NEW", health=("up",))
    f.head_rc = 1
    r = _run(f, confirm=True)
    assert r["status"] == "unverified" and f.count("up") == 0


def test_compose_drift_unverified_when_local_diff_cannot_run():
    f = FakeDocker(running="G0", latest="NEW", health=("up",))
    r = _run(f, confirm=True, local_diff=lambda o, n: (None, [], "unknown sha"))
    assert r["status"] == "unverified" and "unknown sha" in r["reason"] and f.count("up") == 0


def test_skip_compose_drift_check_is_recorded():
    f = FakeDocker(running="G0", latest="NEW", health=("up",))
    r = _run(f, confirm=True, skip_compose_drift_check=True,
             local_diff=lambda o, n: (True, ["deploy/fleet/x.yml"], ""))
    assert r["status"] == "deployed" and r["compose_drift"]["status"] == "skipped"


def test_rollback_returns_redacted_truncated_failed_logs_captured_before_recreate():
    f = FakeDocker(running="G0", latest="BROKEN", health=("down", "up"))
    f.log_text = "boot\n" + "x" * 900 + "\nkey sk-ant-api03-" + "A" * 40 + "\n"
    r = _run(f, confirm=True)
    assert r["status"] == "rolled_back"
    logs = r["failed_container_logs"]
    assert len(logs) == 3 and len(logs[1]) == 400
    assert "A" * 20 not in " ".join(logs)
    idx_logs = next(i for i, c in enumerate(f.calls) if c[:2] == ["docker", "logs"])
    idx_up2 = [i for i, c in enumerate(f.calls) if c[:3] == ["docker", "compose", "-f"] and c[4] == "up"][1]
    assert idx_logs < idx_up2
