"""Companion containers: services that run another product's image move, verify and roll back WITH it.

`Box` is a small docker host: it keeps which image every container runs and what each tag points at, so the tests ask what
is left running, not which commands were sent.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_deploy_verify as TDV  # noqa: E402
from test_deploy_image import FakeDocker, _now  # noqa: E402
from tools.noctus.dev import _companions as CO  # noqa: E402
from tools.noctus.dev import deploy_image as DI  # noqa: E402
from tools.noctus.dev import vps as V  # noqa: E402

REPO = Path(__file__).resolve().parents[3]
IMG = FakeDocker.IMG
COMPOSE = f"""
services:
  core:
    image: {IMG}:${{TAG:-latest}}
  core-door:
    image: {IMG}:${{TAG:-latest}}
    container_name: noctus-core-door
  core-worker:
    image: {IMG}:${{TAG:-latest}}
  other:
    image: ghcr.io/jraphaelsst/noctus-core-other:latest
"""


class Box(FakeDocker):
    """`containers`: name -> image id. `sick`: names that never become healthy on the NEW image. `checked`: with a
    healthcheck. A commit makes an image of its own (`snap:<container>`)."""

    def __init__(self, containers: dict[str, str], *, sick=(), restarts=(), commit_fails=(), stuck=(), checked=("noctus-core", "noctus-core-door")):
        super().__init__(latest="NEW")
        self.compose_text = COMPOSE
        self.containers, self.sick, self.restarts = dict(containers), set(sick), set(restarts)
        self.commit_fails, self.stuck, self.checked = set(commit_fails), set(stuck), set(checked)

    def __call__(self, cmd):
        name = cmd[-1]
        if cmd[:2] == ["docker", "inspect"] and name.startswith("noctus-"):
            self.calls.append(cmd)
            if name not in self.containers:
                return (1, "", f"Error: No such object: {name}")
            tmpl, on_new = cmd[3], self.containers[name] == "NEW"
            if ".Image" in tmpl:
                return (0, self.containers[name] + "\n", "")
            if "RestartCount" in tmpl:
                return (0, f"running {3 if name in self.restarts and on_new else 0}\n", "")
            if "Healthcheck" in tmpl:
                return (0, '["CMD","curl","-fsS","http://localhost:8000/api/health"]\n' if name in self.checked else "", "")
            if ".State.Health" in tmpl and "checked" in tmpl:
                return (0, "checked\n" if name in self.checked else "\n", "")
            if "ExposedPorts" in tmpl:
                return (0, "8000/tcp ", "")
            if "Labels" in tmpl:
                return super().__call__(cmd)
            return (0, ("unhealthy" if name in self.sick and on_new else "running") + "\n", "")
        if cmd[:2] == ["docker", "commit"]:
            self.calls.append(cmd)
            if cmd[2] in self.commit_fails:
                return (1, "", "no space left on device")
            self.tags[cmd[3]] = f"snap:{cmd[2]}"
            return (0, "", "")
        if cmd[:3] == ["docker", "image", "inspect"]:
            self.calls.append(cmd)
            return (0, self.tags[cmd[5]] + "\n", "") if cmd[5] in self.tags else (1, "", "No such image")
        if cmd[:2] == ["docker", "exec"]:
            self.calls.append(cmd)
            container = next(a for a in cmd if a.startswith("noctus-"))
            down = container in self.sick and self.containers.get(container) == "NEW"
            return (1, "", "connection refused") if down else (0, "", "")
        if cmd[:3] == ["docker", "compose", "-f"] and "up" in cmd:
            self.calls.append(cmd)
            gone = {cmd[i + 1].split("=")[0] for i, a in enumerate(cmd) if a == "--scale"}
            for service in [a for a in cmd if a in ("core", "core-door", "core-worker")]:
                container = f"noctus-{service}"
                if service in gone:
                    self.containers.pop(container, None)
                elif container not in self.stuck:
                    self.containers[container] = self.tags[f"{IMG}:latest"]
            return (0, "", "")
        return super().__call__(cmd)


OLD = {"noctus-core": "G0", "noctus-core-door": "G0", "noctus-core-worker": "G0"}


def _deploy(box, **kw):
    return DI.deploy_image("core", run_remote=box, sleep=lambda s: None, now=_now, startup_grace=0, poll_interval=5,
                           live_products_fn=lambda: [], local_diff=lambda a, b: (True, [], ""), **{"confirm": True, **kw})


# ── who is a companion ──────────────────────────────────────────────────────────────────────────────────────────────────


def test_derived_from_the_image_not_from_the_name():
    assert [c.service for c in CO.companions_of(COMPOSE, "core")] == ["core-door", "core-worker"]
    assert CO.companions_of(COMPOSE, "core")[1].container == "noctus-core-worker"
    assert CO.companions_of(COMPOSE, "other") == []


@pytest.mark.parametrize("text", ["", "services:\n", "a: [", "services: {}\n"])
def test_an_unreadable_roster_is_not_an_empty_one(text):
    with pytest.raises(ValueError):
        CO.companions_of(text, "core")


def test_the_real_fleet_file():
    text = (REPO / "deploy/fleet/docker-compose.prod.yml").read_text(encoding="utf-8")
    assert "social-wiring-criacao" in [c.service for c in CO.companions_of(text, "social-wiring")]


# ── deploy ──────────────────────────────────────────────────────────────────────────────────────────────────────────────


def test_every_container_of_the_image_lands_together():
    box = Box(OLD)
    r = _deploy(box)
    assert r["status"] == "deployed", r
    assert set(box.containers.values()) == {"NEW"}
    assert {c["service"]: c["running_image_id"] for c in r["companions"]} == {"core-door": "NEW", "core-worker": "NEW"}
    assert box.count("up") == 1


def test_a_companion_left_behind_is_not_up_to_date():
    box = Box({**OLD, "noctus-core": "NEW"})
    assert _deploy(box)["status"] == "deployed" and set(box.containers.values()) == {"NEW"}


def test_up_to_date_only_when_all_are():
    box = Box({k: "NEW" for k in OLD})
    assert _deploy(box)["status"] == "up_to_date" and box.count("up") == 0


def test_the_plan_names_them():
    r = _deploy(Box(OLD), confirm=False)
    assert r["status"] == "planned" and [c["service"] for c in r["companions"]] == ["core-door", "core-worker"]


@pytest.mark.parametrize("sick", ["noctus-core", "noctus-core-door"])
def test_one_that_fails_takes_all_back_each_on_its_own_snapshot(sick):
    """Its OWN: a commit keeps the container's variables, so the product's snapshot would hand its secrets to the companion."""
    box = Box(OLD, sick=[sick])
    r = _deploy(box)
    assert r["status"] == "rolled_back", r
    assert box.containers == {name: f"snap:{name}" for name in OLD}
    assert box.tags[f"{IMG}:latest"] == "snap:noctus-core"


def test_a_worker_that_crash_loops_is_not_healthy():
    box = Box(OLD, restarts=["noctus-core-worker"])
    r = _deploy(box)
    assert r["status"] == "rolled_back" and r["failed_companion"] == "core-worker"


def test_a_companion_that_did_not_exist_is_taken_away_again():
    box = Box({"noctus-core": "G0", "noctus-core-worker": "G0"}, sick=["noctus-core-door"])
    r = _deploy(box)
    assert r["status"] == "rolled_back", r
    assert "noctus-core-door" not in box.containers and box.containers["noctus-core"] == "snap:noctus-core"


def test_no_snapshot_of_one_means_no_deploy():
    box = Box(OLD, commit_fails=["noctus-core-door"])
    r = _deploy(box)
    assert r["status"] == "error" and "core-door" in r["reason"] and box.containers == OLD


def test_an_unreadable_compose_file_refuses():
    box = Box(OLD)
    box.compose_rc = 1
    r = _deploy(box)
    assert r["status"] == "error" and "companion" in r["error"] and box.containers == OLD


def test_a_companion_that_does_not_move_is_never_deployed():
    box = Box(OLD, stuck=["noctus-core-door"])
    r = _deploy(box)
    assert r["status"] == "swap_unverified" and "core-door" in r["reason"]


# ── recreate, verify ────────────────────────────────────────────────────────────────────────────────────────────────────


def test_recreate_takes_them_along():
    box = Box(OLD)
    r = V.recreate("core", confirm=True, run_remote=box)
    assert r["services"] == ["core", "core-door", "core-worker"] and set(box.containers.values()) == {"NEW"}


def test_recreate_refuses_without_the_roster():
    box = Box(OLD)
    box.compose_rc = 1
    assert V.recreate("core", confirm=True, run_remote=box)["ok"] is False and box.containers == OLD


VERIFY = """
services:
  igig:
    image: x/noctus-igig:latest
    container_name: noctus-igig
    expose: ["8006"]
  igig-door:
    image: x/noctus-igig:latest
    container_name: noctus-igig-door
    expose: ["8007"]
"""


def _verify(tmp_path, door: dict, igig: str = TDV._SHA, live=("igig",), products=None, **kw):
    (tmp_path / "compose.yml").write_text(VERIFY)
    r, _v, _g = TDV._run(products=products, live=live, repo_root=str(tmp_path), compose_file="compose.yml",
                         containers={"igig": {"revision": igig}, "igig-door": door, "core": {"revision": TDV._SHA},
                                     "transcriber": {"revision": TDV._SHA}}, **kw)
    return r, next((p for p in r["products"] if p["product"] == "igig-door"), None)


def test_verify_counts_a_companion_of_a_live_product(tmp_path):
    r, door = _verify(tmp_path, {"revision": TDV._SHA})
    assert door["actionable"] and door["verdict"] == "ok" and r["status"] == "verified"


def test_verify_two_versions_of_one_image_is_drift_even_if_harmless(tmp_path):
    r, door = _verify(tmp_path, {"revision": "OLD"}, known_commits={"OLD"}, diffs={"OLD": ["docs/x.md"]})
    assert door["verdict"] == "drift" and "igig-door" in r["drifted"] and "together" in door["note"]


def test_verify_a_missing_companion_is_a_finding(tmp_path):
    r, _ = _verify(tmp_path, {"found": False})
    assert r["missing"] == ["igig-door"]


def test_verify_by_name_brings_the_companion(tmp_path):
    _, door = _verify(tmp_path, {"revision": TDV._SHA}, products=["igig"])
    assert door is not None and door["actionable"]


def test_verify_leaves_the_companion_of_an_asleep_product_alone(tmp_path):
    r, door = _verify(tmp_path, {"found": False}, live=())
    assert r["missing"] == [] and door["actionable"] is False
