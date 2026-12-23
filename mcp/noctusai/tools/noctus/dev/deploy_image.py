"""noctus.dev.deploy_image — atomic product-image redeploy with rollback (C2).

The §2a safety-net **C2**: a product-image deploy must never leave production on
a broken image. The live fleet runs GHCR-pulled images (`ghcr.io/jraphaelsst/
noctus-<slug>:<tag>`, compose project `noctusai-products-prod`) — the VPS never
builds; it `docker compose pull`s + `up -d`s (see the fleet README). This tool
wraps that update so it is atomic:

  1. SNAPSHOT — tag the currently-running image id as `:previous` (the pinned
     rollback target).
  2. PULL — `docker compose pull <product>` (the new image from GHCR). If the
     pulled image id == the running one, it's a no-op (status up_to_date).
  3. DEPLOY — `docker compose up -d <product>` (recreate on the new image).
  4. HEALTH-PROBE — poll the container health until healthy / unhealthy / timeout.
  5. SWAP-VERIFY — a healthy probe does NOT prove the swap landed (2026-08-13:
     a healthy OLD container, never actually recreated, would have satisfied
     every earlier step). Re-inspect the RUNNING container's own image id +
     baked revision label; refuse to report `deployed` if either doesn't
     verifiably match what was intended.
  6. ROLLBACK on health failure — retag the snapshot id back to `:<tag>` +
     `up -d` → production returns to the last-known-good image; re-probe to
     confirm.

DRY-RUN by default (read-only: reports the current image + the plan); pass
confirm=True to perform the swap (the 412-style production write gate). BY
CONSTRUCTION it only runs a safe docker allowlist — `inspect`/`image`/`tag`/`ps`
and `docker compose {pull,up}` — never `rmi`/`prune`/`down`/`rm`/`system`, so it
can neither delete the rollback image nor tear the fleet down (a colocated test
asserts no banned token is ever emitted).

CATALOG-SCOPE GUARD (2026-09-17 incident — see `_catalog_scope_guard.py`): the
very first thing this function does, before any SSH/docker call, is refuse
(`status='refused_catalog_scope'`, container untouched) unless `product` is
`ativo=true AND deploy_scope='live'` in the product catalog (or `core`, or a sanctioned non-product service listed in
`deploy/fleet/services.txt` such as `transcriber` — the allowlist IS the
sanction, no flag). This
closes the actual production incident — `deploy_image` reported `deployed` +
healthy + swap-verified for `erp-imobiliario`, which is `ativo=false,
deploy_scope='dev'`, because none of the OTHER gates below ask "should this be
touched at all?", only "did the touch land cleanly?". Escape hatch:
`allow_inactive=True` (deliberately waking a dormant product; almost always
wrong). The resolved `catalog_scope` verdict rides on every returned payload,
success or refusal alike — never silent.

IO is injectable (`run_remote`, `sleep`, `now`, `live_products_fn`) so the
colocated test drives every path — planned / up_to_date / deployed /
swap_unverified / rolled_back / refused_catalog_scope / error — with zero real
SSH and zero real waiting. `noctus.dev.deploy_verify` is the sibling
INDEPENDENT witness — callable standalone, with no dependency on this tool
having run at all (the exact property the 2026-08-13 incident was missing:
this tool timed out and disconnected mid-swap, and nothing but a manual
`docker inspect` caught it).

WHY THE STALE-GHCR SYMPTOM DOESN'T ALSO NEED A "revision == prod tip" CHECK:
the 2026-09-17 incident noted `erp-imobiliario`'s pulled `:latest` was built
from an older revision than `origin/prod`, because `build-scope.txt` derives
from `deploy_scope='live'` — an inactive product's image is BY CONSTRUCTION
never rebuilt at the prod tip. The existing PROD-PIN ancestry guard
(`_prod_ancestor_check`) already runs and stays exactly as scoped: it asserts
the baked revision is NOT AHEAD of `origin/prod` — it does not, and must not,
assert EQUALITY with the prod tip, because staleness-behind-tip is the
documented NORMAL steady state for a genuinely live product too (see
`deploy_verify.py`'s "raw sha inequality is the WRONG drift predicate";
`build-and-push.yml` only rebuilds a product's own image when ITS OWN files
or `seed/` changed). The CATALOG-SCOPE GUARD above is what actually closes
this: an `inativo`/`dev`-scope product can no longer reach this function's
deploy path at all, so its permanently-stale image can never be pulled onto
prod in the first place. No redundant second ancestry-style check was added.

DEPLOY LEDGER (2026-12-04): the public `deploy_image` appends one `deploys.ndjson` row per
confirmed run through `_deploy_ledger` (origin/ledgers) and returns `ledger_status`; a ledger
failure is reported there and never changes the deploy result. KB § PATTERNS/devops/sre-craft-canon.md §8.
"""
from __future__ import annotations

import contextvars
import datetime as _dt
import inspect
import re
import subprocess
import time as _time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable

from env_bootstrap import redact_secrets_in_text

from . import _catalog_scope_guard
from . import _deploy_ledger
from . import _http
from . import release_steward as _steward
from . import _companions
from . import _redis_auth_compose as _redis_auth
from . import toolkit_freshness as _toolkit_freshness
from ._vps_ssh import run_remote as _throttled_ssh

# Browser User-Agent — Cloudflare WAF blocks the default urllib signature
# (same rule as sso_smoke / Hostinger MCP; error 1010 without this).
_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

# Non-compose docker subcommands the tool may run. Excludes rmi/prune/rm/system
# (would destroy the rollback image) by omission. `exec` is read-only here (only
# curls the in-container /api/health for the active probe); `commit` snapshots
# the running container into the :previous rollback image (additive, never
# destructive).
_DOCKER_ALLOWED = frozenset({"inspect", "image", "tag", "ps", "exec", "commit", "restart", "run", "logs"})
# `docker compose` sub-actions the tool may run. Excludes down/rm/kill/stop.
_COMPOSE_ALLOWED = frozenset({"pull", "up"})
# Read-only git subcommands the PROD-PIN ancestry guard (below) may run on the
# VPS checkout — never reset/checkout/clean/push. Same allowlist shape as
# noctus.dev.release's `_git`, scoped to this tool's one read-only use.
_GIT_ALLOWED = frozenset({"fetch", "rev-parse", "merge-base"})
# Failed-container log capture (read-only `docker logs --tail`).
_FAILED_LOG_LINES = 80
_FAILED_LOG_LINE_MAX = 400
# Compose/fleet paths whose drift between the VPS checkout and the image revision
# makes the recreated container fail to boot (2026-10-21 julia-K vs bia-K tmpfs).
_COMPOSE_DRIFT_PATHS = ("deploy/fleet/",)
# Asserted-absent by the colocated safety test (defense in depth beyond the
# allowlists): the tool must never emit any of these, across BOTH the docker
# and the git command surfaces.
_BANNED_TOKENS = ("rmi", "prune", "system", "down", "kill", "volume", "stop",
                  "reset", "checkout", "restore", "clean")

DEFAULT_COMPOSE = "deploy/fleet/docker-compose.prod.yml"
DEFAULT_IMAGE_REPO = "ghcr.io/jraphaelsst"
DEFAULT_REPO_DIR = "/opt/noctus/noctusai"

# The OCI label build-and-push.sh bakes into every image (`git rev-parse HEAD`
# at build time) — how the PROD-PIN ancestry guard learns which commit a
# pulled `:latest` actually came from, since a floating tag carries no git
# identity on its own.
_REVISION_LABEL = "org.opencontainers.image.revision"

# Container health classes (Go-template returns Health.Status, else State.Status).
_GOOD = frozenset({"healthy", "running"})
_BAD = frozenset({"unhealthy", "exited", "dead"})


def _run_remote_default(ssh_host: str, cmd: list[str]) -> tuple[int, str, str]:
    # Routed through the shared throttled + circuit-broken SSH chokepoint so a
    # transient edge blip can never escalate into a fail2ban ban (`_vps_ssh`).
    return _throttled_ssh(ssh_host, cmd)


# Markers of an SSH TRANSPORT failure (the link to the box, not the command run
# on it). Deliberately ssh-specific: a container's own stderr can say "Network
# is unreachable" (the boot smoke runs `--network none`) or "Permission denied",
# and that is a REAL image verdict, so only ssh-client phrasing counts, plus
# ssh's own exit 255 (also what the throttle's open-circuit fast-fail returns).
_TRANSPORT_MARKERS = (
    "ssh: connect to host",
    "ssh: could not resolve",
    "mux_client_request_session",
    "control master",
    "controlmaster",
    "broken pipe",
    "kex_exchange_identification",
    "during banner exchange",
    "connection reset by",
    "connection closed by",
    "ssh circuit open",
)


def _is_transport_failure(rc: int, stderr: str, stdout: str = "") -> bool:
    """True when (rc, output) shows the SSH LINK failed rather than the remote
    command: ssh exit 255, or ssh-client transport phrasing in the output. The
    ONE classifier every SSH leg shares - a transport failure means 'not
    measured', never a verdict about the image/container."""
    if rc == 255:
        return True
    low = f"{stderr or ''}\n{stdout or ''}".lower()
    return any(m in low for m in _TRANSPORT_MARKERS)


def _fmt_failure(rc: int, out: str, err: str) -> str:
    """Never-empty failure description: rc + stdout + stderr, plus an explicit
    SSH-transport label when that is what it was."""
    parts = [f"rc={rc}"]
    if (out or "").strip():
        parts.append(f"stdout={out.strip()[-400:]!r}")
    if (err or "").strip():
        parts.append(f"stderr={err.strip()[-400:]!r}")
    msg = " ".join(parts)
    if _is_transport_failure(rc, err, out):
        msg += " [SSH TRANSPORT failure - could not reach/keep the connection to the host]"
    return msg


def _docker(runner, *args) -> tuple[int, str, str]:
    """Run a non-compose docker command — only if on the safe allowlist."""
    sub = args[0] if args else ""
    if sub not in _DOCKER_ALLOWED:
        raise ValueError(f"deploy_image: docker '{sub}' not on the safe allowlist {sorted(_DOCKER_ALLOWED)}")
    return runner(["docker", *args])


def _git(runner, repo_dir: str, *args) -> tuple[int, str, str]:
    """Run a read-only git subcommand against the VPS checkout at `repo_dir` —
    only if on the safe allowlist (fetch / rev-parse / merge-base). Used
    exclusively by the PROD-PIN ancestry guard; never reset/checkout/push."""
    sub = args[0] if args else ""
    if sub not in _GIT_ALLOWED:
        raise ValueError(f"deploy_image: git '{sub}' not on the safe allowlist {sorted(_GIT_ALLOWED)}")
    return runner(["git", "-C", repo_dir, *args])


def _image_revision(runner, image_ref: str) -> str | None:
    """The git sha baked into `image_ref`'s `org.opencontainers.image.revision`
    OCI label (set by build-and-push.sh at build time, per commit), or None
    when the label is absent/empty — e.g. an image built before this guard
    existed, or built by a path other than build-and-push.sh."""
    rc, out, _e = _docker(runner, "inspect", "-f",
                          f'{{{{ index .Config.Labels "{_REVISION_LABEL}" }}}}', image_ref)
    val = (out or "").strip()
    return val if rc == 0 and val and val != "<no value>" else None


def _prod_ancestor_check(runner, repo_dir: str, sha: str,
                         prod_ref: str = "origin/prod") -> tuple[bool | None, str]:
    """True/False whether `sha` is an ancestor of (or equal to) `prod_ref` on
    the VPS git checkout at `repo_dir`. Returns (None, detail) — UNVERIFIABLE,
    never a guess — when the fetch or the ref itself can't be resolved; the
    caller treats None the same as a hard refusal (fail-closed, no silent
    errors: 'couldn't check' is not 'checked and it's fine')."""
    rc_f, _of, err_f = _git(runner, repo_dir, "fetch", "origin", "--quiet")
    if rc_f != 0:
        return None, f"git fetch failed on the VPS checkout at {repo_dir}: {err_f.strip()}"
    rc_p, out_p, err_p = _git(runner, repo_dir, "rev-parse", "--verify", "--quiet", prod_ref)
    if rc_p != 0 or not out_p.strip():
        return None, f"cannot resolve '{prod_ref}' on the VPS checkout: {err_p.strip() or out_p.strip()}"
    rc_a, _oa, err_a = _git(runner, repo_dir, "merge-base", "--is-ancestor", sha, prod_ref)
    if rc_a not in (0, 1):
        return None, f"'git merge-base --is-ancestor {sha} {prod_ref}' errored unexpectedly (rc={rc_a}): {err_a.strip()}"
    is_ancestor = rc_a == 0
    return is_ancestor, (
        f"{sha[:12]} is {'an ancestor of' if is_ancestor else 'NOT an ancestor of'} {prod_ref}"
    )


# The in-image boot smoke build-and-push.sh runs before a GHCR push
# (scripts/infra/image_boot_smoke.py). deploy_image re-runs it on the VPS
# against the EXACT image id it is about to swap in, because an image that never
# went through build-and-push (source='local' build-on-VPS, or an old pinned tag
# that predates the push-time smoke) was otherwise never boot-checked before it
# replaced a healthy container.
_REPO_ROOT = Path(__file__).resolve().parents[5]
_BOOT_SMOKE_SCRIPT = _REPO_ROOT / "scripts" / "infra" / "image_boot_smoke.py"


def _is_product_backend(product: str) -> bool:
    """A product with a FastAPI backend in this repo (the smoke's precondition).
    Non-product services (deploy/fleet/services.txt, e.g. `transcriber`) have no
    `products/<slug>/backend/app/main.py` and are not boot-smoked."""
    return (_REPO_ROOT / "products" / product / "backend" / "app" / "main.py").is_file()


def _failed_container_logs(runner, container: str) -> list[str]:
    """Last ~80 lines of the (new, failing) container's logs, each truncated and
    passed through the toolkit secret redactor. Best-effort: [] on any failure
    (a missing log must never mask the rollback)."""
    try:
        rc, out, err = _docker(runner, "logs", "--tail", str(_FAILED_LOG_LINES), container)
    except Exception:  # noqa: BLE001 - diagnostics must never break the rollback
        return []
    text = (out or "") + (("\n" + err) if err else "")
    lines = [ln for ln in text.splitlines() if ln.strip()][-_FAILED_LOG_LINES:]
    return [redact_secrets_in_text(ln[:_FAILED_LOG_LINE_MAX]) for ln in lines]


def _local_fleet_diff(old: str, new: str) -> tuple[bool | None, list[str], str]:
    """Files changed under deploy/fleet/ between two commits, computed in the
    LOCAL repo (read-only `git diff --name-only`). (None, [], detail) when a
    sha is unknown locally / git fails — unverifiable, never a guess."""
    try:
        p = subprocess.run(["git", "-C", str(_REPO_ROOT), "diff", "--name-only", old, new, "--",
                            *_COMPOSE_DRIFT_PATHS], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as exc:
        return None, [], f"local git diff could not run: {exc}"
    if p.returncode != 0:
        return None, [], f"local git diff {old[:12]}..{new[:12]} failed: {p.stderr.strip()}"
    return True, [ln for ln in p.stdout.splitlines() if ln.strip()], ""


def _compose_drift_check(runner, repo_dir: str, image_revision: str | None,
                         local_diff: Callable[[str, str], tuple[bool | None, list[str], str]]
                         ) -> tuple[str, str, list[str]]:
    """('ok'|'drift'|'unverified', detail, changed_files). The VPS checkout's
    compose files are what `compose up` recreates from; if the checkout lags the
    incoming image and deploy/fleet/ changed between them, the new container can
    boot against a stale compose (2026-10-21) — refuse before the swap."""
    if not image_revision:
        return "unverified", (f"incoming image carries no '{_REVISION_LABEL}' label, so the VPS "
                              "checkout cannot be compared to it"), []
    rc, out, err = _git(runner, repo_dir, "rev-parse", "HEAD")
    vps_head = out.strip()
    if rc != 0 or not vps_head:
        return "unverified", f"cannot read the VPS checkout HEAD at {repo_dir}: {err.strip() or out.strip()}", []
    if vps_head == image_revision:
        return "ok", "VPS checkout HEAD == image revision", []
    ok, files, detail = local_diff(vps_head, image_revision)
    if ok is None:
        return "unverified", detail, []
    if files:
        return "drift", (f"VPS checkout {vps_head[:12]} differs from image revision "
                         f"{image_revision[:12]} in {', '.join(files)}"), files
    return "ok", "no deploy/fleet/ changes between VPS checkout and image revision", []


def _boot_smoke(runner, product: str, image_id: str) -> tuple[str, str]:
    """Run the in-image boot smoke against `image_id` on the box.

    Same contract as build-and-push.sh's `boot_smoke`: `--network none`,
    `REDIS_URL=` (no Redis is reachable, say so), product backend as cwd, no
    lifespan. The payload goes as `python -c` because the SSH runner carries
    argv, not stdin. Returns (status, detail), status in passed | failed |
    unmeasured - `unmeasured` = the SSH link failed so the smoke never ran and
    the image was NOT judged."""
    try:
        source = _BOOT_SMOKE_SCRIPT.read_text()
    except OSError as exc:
        return "unmeasured", f"boot smoke payload unreadable ({_BOOT_SMOKE_SCRIPT}): {exc}"
    rc, out, err = _docker(
        runner, "run", "--rm", "--network", "none", "-e", "REDIS_URL=",
        "--entrypoint", "python", "-w", f"/app/products/{product}/backend",
        image_id, "-c", source,
    )
    if rc == 0:
        return "passed", out.strip().splitlines()[-1] if out.strip() else "ok"
    if _is_transport_failure(rc, err, out):
        return "unmeasured", _fmt_failure(rc, out, err)
    tail = "\n".join((err.strip() or out.strip()).splitlines()[-15:])
    return "failed", tail or f"exit {rc}"


def _compose(runner, compose_file: str, action: str, *rest, extra_files=()) -> tuple[int, str, str]:
    """Run `docker compose -f <file> [-f <override> ...] <action> ...` — only the safe actions.

    `extra_files` carries the Redis-auth override (`_redis_auth_compose.plan`): a recreate without it
    silently returns a locked product to the unauthenticated Redis, on deploy AND on rollback."""
    if action not in _COMPOSE_ALLOWED:
        raise ValueError(f"deploy_image: compose '{action}' not on the safe allowlist {sorted(_COMPOSE_ALLOWED)}")
    return runner(_redis_auth.compose_cmd(compose_file, list(extra_files), action, *rest))


def _container_port(runner, container: str) -> str | None:
    """The product's port for the active /api/health probe. Prefers the
    container's healthcheck test (compose always sets `curl …localhost:<port>/
    api/health` — present even on a broken container); falls back to the image's
    ExposedPorts. None ⇒ probe uses the docker healthcheck (slower)."""
    rc, out, _e = _docker(runner, "inspect", "-f",
                          "{{if .Config.Healthcheck}}{{json .Config.Healthcheck.Test}}{{end}}", container)
    m = re.search(r"localhost:(\d+)", out or "")
    if m:
        return m.group(1)
    rc2, out2, _e2 = _docker(runner, "inspect", "-f",
                             "{{range $p,$_ := .Config.ExposedPorts}}{{$p}} {{end}}", container)
    m2 = re.search(r"(\d+)", out2 or "")
    return m2.group(1) if m2 else None


def _container_health_probe(runner, container: str) -> tuple[str, int]:
    """(path, start_period_s) for the active probe, read from the container's OWN
    healthcheck test — never assumed. Products answer /api/health; a sanctioned
    non-product service (deploy/fleet/services.txt, e.g. `transcriber`) answers
    on its own path (/healthz). A hardcoded /api/health 404'd a healthy
    transcriber into a rollback (2026-10-10). Falls back to /api/health when the
    test carries no localhost URL; start_period is 0 when unset."""
    _rc, out, _e = _docker(runner, "inspect", "-f",
                           "{{if .Config.Healthcheck}}{{json .Config.Healthcheck}}{{end}}", container)
    m = re.search(r"localhost:\d+(/[^\s\"',\]]*)", out or "")
    path = m.group(1) if m else "/api/health"
    sp = re.search(r'"StartPeriod":\s*(\d+)', out or "")
    start_period_s = int(sp.group(1)) // 1_000_000_000 if sp else 0
    return path, start_period_s


def _healthcheck_uses_curl(runner, container: str) -> bool:
    """True when the container's HEALTHCHECK test runs `curl`, so `docker exec curl`
    is known to exist in the image. Otherwise (e.g. the transcriber's python-only
    image) the active curl probe would fail forever whatever the path, so the
    caller polls docker's own health status instead (2026-10-10, second cause)."""
    _rc, out, _e = _docker(runner, "inspect", "-f",
                           "{{if .Config.Healthcheck}}{{json .Config.Healthcheck.Test}}{{end}}", container)
    return "curl" in (out or "")


def _poll_health(runner, sleep, container: str, timeout: int, interval: int,
                 port: str | None = None, startup_grace: int = 30,
                 path: str = "/api/health") -> tuple[str, list[str]]:
    """Poll → 'healthy' | 'unhealthy' | 'timeout'. With a port: ACTIVE probe
    (`exec curl /api/health`) — fast healthy detection, and a curl that still
    fails *past startup_grace* ⇒ unhealthy (so a broken image rolls back in
    ~grace, not ~2 min). A container that exits/dies ⇒ immediate unhealthy.
    Without a port: falls back to the docker healthcheck / state."""
    states: list[str] = []
    waited = 0
    while waited <= timeout:
        _rc, st, _e = _docker(runner, "inspect", "-f", "{{.State.Status}}", container)
        st = (st or "").strip()
        if st in ("exited", "dead"):
            return "unhealthy", states + [f"state={st}@{waited}s"]
        if port:
            rc_c, _o, _ec = _docker(runner, "exec", container, "curl", "-fsS", "-m", "3",
                                    f"http://localhost:{port}{path}")
            if rc_c == 0:
                return "healthy", states + [f"up@{waited}s"]
            states.append(f"down@{waited}s")
            if waited >= startup_grace:  # past the startup window + still failing
                return "unhealthy", states
        else:
            _rc2, hs, _e2 = _docker(runner, "inspect", "-f",
                "{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}", container)
            hs = (hs or "").strip()
            states.append(hs)
            if hs in _GOOD:
                return "healthy", states
            if hs in _BAD:
                return "unhealthy", states
        sleep(interval)
        waited += interval
    return "timeout", states



def _probe_container(runner, sleep, container: str, *, health_timeout: int, interval: int,
                     startup_grace: int) -> tuple[str, list[str]]:
    """Health of a COMPANION container, by its own healthcheck. One without a healthcheck (a queue worker) has nothing to
    curl: it must be running, still be running two intervals later, and never have restarted -- `running` read once is
    also what a crash loop shows between two crashes."""
    port = _container_port(runner, container) if _healthcheck_uses_curl(runner, container) else None
    path, start_period_s = _container_health_probe(runner, container)
    health, states = _poll_health(runner, sleep, container, max(health_timeout, start_period_s + 90), interval, port=port,
                                  startup_grace=max(startup_grace, start_period_s), path=path)
    if health != "healthy" or port:
        return health, states
    _rc, test, _e = _docker(runner, "inspect", "-f", "{{if .State.Health}}checked{{end}}", container)
    if (test or "").strip() == "checked":
        return health, states
    sleep(interval * 2)
    rc, out, _e = _docker(runner, "inspect", "-f", "{{.State.Status}} {{.RestartCount}}", container)
    seen = (out or "").strip()
    return ("healthy" if rc == 0 and seen == "running 0" else "unhealthy"), states + [f"settled={seen or 'unreadable'}"]


# ── Tunnel name — the cloudflared container that routes the public hostname
#    to the product origin. One restart re-resolves all stale in-flight
#    connections from the pre-recreate container. ──
_TUNNEL_CONTAINER = "noctus-tunnel"


def _restart_tunnel(runner) -> tuple[bool, str]:
    """docker restart noctus-tunnel after a successful deploy so cloudflared
    drops its stale origin connection and picks up the new container.
    Returns (ok, msg). Idempotent — safe to call even if the tunnel is not
    running (returns ok=False with a warning; never raises)."""
    rc, _out, err = _docker(runner, "restart", _TUNNEL_CONTAINER)
    if rc == 0:
        return True, f"noctus-tunnel restarted (origin connection re-resolved)"
    return False, f"noctus-tunnel restart returned rc={rc}: {err.strip()!r} (tunnel may be down)"


def _curl_edge(hostname: str, timeout: int = 20) -> tuple[bool, str]:
    """GET the public hostname with a browser UA and assert a non-timeout
    response. CF WAF blocks non-browser UAs (error 1010), so _UA is mandatory.
    Returns (ok, detail). ok=True on any HTTP response (including 3xx/4xx/5xx)
    because those prove the CF edge reached the origin — only a timeout or
    connection error indicates a stale tunnel.
    Injectable via the `http` parameter of `deploy_image` (same signature:
    `(hostname: str) -> (bool, str)`)."""
    req = urllib.request.Request(
        hostname,
        headers={"User-Agent": _UA},
        method="GET",
    )
    try:
        resp = _http.urlopen_read(req, call_site="deploy_image._curl_edge", retries=0, read=timeout, total=timeout + 10)
        return True, f"edge reachable: HTTP {resp.status}"
    except urllib.error.HTTPError as exc:
        # Any HTTP status (incl. 4xx/5xx) proves the edge forwarded to the origin
        return True, f"edge reachable: HTTP {exc.code}"
    except Exception as exc:
        # Timeout or connection error — tunnel still stale
        return False, f"edge timeout/unreachable after tunnel restart: {exc}"


@_toolkit_freshness.refuse_gate("deploy_image")
def _deploy_image_impl(
    product: str,
    ssh_host: str = "noctus-vps",
    repo_dir: str = DEFAULT_REPO_DIR,
    compose_file: str = DEFAULT_COMPOSE,
    image_repo: str = DEFAULT_IMAGE_REPO,
    tag: str = "latest",
    source: str = "pull",
    confirm: bool = False,
    health_timeout: int = 120,
    poll_interval: int = 5,
    startup_grace: int = 40,
    run_remote: Callable[[list[str]], tuple[int, str, str]] | None = None,
    sleep: Callable[[float], None] | None = None,
    now: Callable[[], _dt.datetime] | None = None,
    edge_hostname: str | None = None,
    http: Callable | None = None,
    skip_ancestry_check: bool = False,
    skip_boot_smoke: bool = False,
    skip_compose_drift_check: bool = False,
    redis_auth: str = "auto",
    redis_auth_record: Callable[..., Any] | None = None,
    local_diff: Callable[[str, str], tuple[bool | None, list[str], str]] | None = None,
    allow_inactive: bool = False,
    live_products_fn: Callable[[], list[str]] | None = None,
) -> dict[str, Any]:
    """Atomic image redeploy of `product` with C2 rollback. Dry-run unless
    `confirm`. After a successful recreate, restarts noctus-tunnel so
    cloudflared re-resolves its origin connection (leg a). When
    `edge_hostname` is provided, also curls the public hostname with a
    browser UA to confirm CF-edge reachability (leg b).

    CATALOG-SCOPE GUARD (2026-09-17): before touching SSH/docker at all,
    REFUSES (`status='refused_catalog_scope'`, fail-closed, container
    untouched) unless `product` is listed in `deploy/fleet/services.txt` (the
    sanctioned non-product service allowlist, e.g. `transcriber`) or is
    `ativo=true AND deploy_scope='live'` in
    the product catalog (or `core`) — reusing
    `deploy_verify._resolve_live_products`'s catalog resolution (see
    `_catalog_scope_guard.py`), never a second hand-rolled catalog read.
    This is the incident: this exact function reported `status='deployed'`
    for `erp-imobiliario` (`ativo=false, deploy_scope='dev'`) and applied
    a migration to it, discovered only afterwards by `deploy_verify`'s
    `skipped_inactive` classification. `allow_inactive=True` is the
    documented escape hatch — legitimate ONLY for a deliberate, supervised
    reactivation of a dormant product, almost always wrong otherwise; the
    resolved `catalog_scope` verdict rides on the result either way, never
    silently. `live_products_fn` is a test-only injection seam (mirrors
    `deploy_verify`'s own parameter of the same name).

    PROD-PIN ancestry guard (2026-07-20): when `tag == 'latest'` and
    `source == 'pull'`, a `:latest` pull is a floating GHCR tag that moves on
    every `main` push — independent of the `prod` promote-gate
    (KB § GUIDES/production-deploy.md § 2b). Before recreating the container,
    this reads the pulled image's `org.opencontainers.image.revision` OCI
    label (baked by build-and-push.sh) and REFUSES to deploy — fail-closed,
    container untouched — unless that commit is a verified ancestor of
    `origin/prod` on the VPS checkout. An unlabeled image or an unresolvable
    `origin/prod` also refuses (unverifiable ≠ safe). Pass
    `skip_ancestry_check=True` to override deliberately (e.g. a pinned
    `tag=<sha>` deploy never needs it — the tag itself already IS the
    verifiable identity; source='local' also skips it — a build-on-VPS image
    is a deliberate human action taken right there on the box).

    BOOT SMOKE (2026-10-10): before the swap, the new image id runs
    `scripts/infra/image_boot_smoke.py` on the box (import `app.main` + GET
    /api/health, `--network none`, no lifespan) — the same check
    build-and-push.sh runs before a GHCR push. A failure REFUSES (status
    `error`, container untouched): it closes the gap for images that never
    went through build-and-push (source='local' build-on-VPS, or a pinned tag
    older than the push-time smoke). Applies to every product with a backend
    in this repo; non-product services (services.txt) are skipped and say so.
    `skip_boot_smoke=True` overrides deliberately (result records it).

    SWAP-VERIFY (2026-08-13): a healthy probe alone never proves the swap
    landed — the 2026-08-13 incident was a healthy OLD container that
    `compose up -d` silently never recreated. After a healthy probe, this
    re-inspects the RUNNING container's own image id + baked revision label
    (not the pulled image/tag) and REFUSES to report `deployed` — status
    `swap_unverified`, no auto-rollback (an unverified swap could equally be
    a transient inspect glitch on a genuinely-landed container; guessing at
    a correction here would be exactly the bug this guards against) — unless
    both verifiably match what was intended. `noctus.dev.deploy_verify` is
    the independent, standalone check for the same ground truth.

    COMPANIONS (2026-12-22): a compose service that runs THIS product's image under another name (`_companions.py`,
    derived from the compose file on the host) is recreated, health-probed, swap-verified and rolled back together with
    the product: never one of them on an old version. Each running companion gets its OWN snapshot
    (`:previous-<service>`), because `docker commit` bakes the container's environment into the image: restoring a
    companion from the product's snapshot would hand it the product's secrets. A companion that did not exist before a
    failed deploy is taken away again.

    status ∈ {planned, up_to_date, deployed, swap_unverified, unverified,
    rolled_back, refused_catalog_scope, error} — `unverified` = an SSH
    transport failure left the swap state unknown (no rollback; run
    noctus.dev.deploy_verify).
    Never raises on an operational failure — it returns it (no silent errors)."""
    if not product or not product.strip():
        return {"ok": False, "status": "error", "exit_code": 1, "error": "product required"}
    if source not in ("pull", "local"):
        return {"ok": False, "status": "error", "exit_code": 1,
                "error": f"source must be 'pull' (GHCR) or 'local' (build-on-VPS), got {source!r}"}

    # ── CATALOG-SCOPE GUARD (2026-09-17 incident) — the very first check,
    #    before any SSH/docker call: refuse a product the catalog does not
    #    say is ativo=true+deploy_scope='live' (or core). See
    #    _catalog_scope_guard.py for the full incident + reasoning. ──
    catalog_scope = _catalog_scope_guard.check_catalog_scope(
        product, live_products_fn, include_services=True,
    )
    if not catalog_scope["in_scope"] and not allow_inactive:
        return {
            "ok": False, "status": _catalog_scope_guard.REFUSED_STATUS, "exit_code": 1,
            "product": product, "catalog_scope": catalog_scope, "allow_inactive": allow_inactive,
            "error": _catalog_scope_guard.catalog_scope_refusal_reason(
                product, catalog_scope,
                action="deploy", escape_hatch="allow_inactive",
                untouched_clause="Container untouched — no SSH/docker command was run.",
            ),
        }

    runner = run_remote or (lambda cmd: _run_remote_default(ssh_host, cmd))
    napper = sleep or _time.sleep
    clock = now or _dt.datetime.utcnow
    container = f"noctus-{product}"
    image = f"{image_repo}/noctus-{product}"
    cf = f"{repo_dir}/{compose_file}"
    # P1-1 (security review r2): the Redis-auth override rides EVERY compose call (deploy + rollback) and a
    # listed service without its generated env refuses BEFORE any container is touched.
    ra_plan = _redis_auth.plan(runner, cf, product, redis_auth)
    _ra_meta = _RA_META.get()
    if _ra_meta is not None:
        _ra_meta.update({"mode": ra_plan["mode"], "files": ra_plan["files"], "cut_over": ra_plan["cut_over"],
                         "listed": ra_plan["listed"]})
        if redis_auth == "off" and confirm:
            # A deliberate hole in the guard: record WHICH override files it skipped, every time.
            probe = _redis_auth.plan(runner, cf, product, "auto")
            _ra_meta["skipped_files"] = probe["files"]
            _ra_meta["recorded"] = _redis_auth.record_off("deploy_image", product, probe["files"], record=redis_auth_record)
    if ra_plan["error"]:
        return {"ok": False, "status": "error", "exit_code": 1, "product": product, "error": ra_plan["error"],
                "redis_auth": {"mode": ra_plan["mode"], "files": ra_plan["files"], "cut_over": ra_plan["cut_over"],
                               "listed": ra_plan["listed"]}}
    ra_files = ra_plan["files"]

    # ── PRE-FLIGHT (read-only): the running image id ──
    rc, cur, err = _docker(runner, "inspect", "-f", "{{.Image}}", container)
    if rc != 0 or not cur.strip():
        return {
            "ok": False, "status": "error", "exit_code": 1, "product": product,
            "error": f"container '{container}' not found/running on '{ssh_host}': "
                     f"{err.strip() or cur.strip()} — is the product deployed?",
        }
    current_image_id = cur.strip()

    companions, companions_error = _companions.on_host(runner, cf, product)
    if companions_error:
        return {"ok": False, "status": "error", "exit_code": 1, "product": product,
                "error": f"companion containers of '{product}' unknown: {companions_error}. REFUSING (fail-closed): one of "
                         "them could stay on the old image. Container untouched."}
    companion_images: dict[str, str | None] = {}  # service -> running image id; None = no such container yet
    for c in companions:
        rc_c, img_c, err_c = _docker(runner, "inspect", "-f", "{{.Image}}", c.container)
        if rc_c != 0 and _is_transport_failure(rc_c, err_c, img_c):
            return {"ok": False, "status": "error", "exit_code": 1, "product": product, "transport_failure": True,
                    "error": f"could not inspect companion '{c.container}': {_fmt_failure(rc_c, img_c, err_c)}. "
                             "Container untouched."}
        companion_images[c.service] = img_c.strip() if rc_c == 0 and img_c.strip() else None
    services = [product, *(c.service for c in companions)]

    base: dict[str, Any] = {
        "ok": True, "product": product, "container": container, "ssh_host": ssh_host,
        **({"companions": [{"service": c.service, "container": c.container, "previous_image_id": companion_images[c.service]}
                           for c in companions]} if companions else {}),
        "image": f"{image}:{tag}", "source": source, "current_image_id": current_image_id,
        "previous_tag": f"{image}:previous",
        "catalog_scope": catalog_scope, "allow_inactive": allow_inactive,
    }

    acquire = (f"compose pull {product}" if source == "pull"
               else f"use the locally-built {image}:{tag}")

    # ── DRY-RUN: read-only plan, no snapshot/pull/up ──
    if not confirm:
        return {**base, "status": "planned", "exit_code": 0,
                "message": (
                    f"would: tag {current_image_id[:19]} as {image}:previous → {acquire} → "
                    f"up -d {' '.join(services)} → health-probe → rollback on failure. Pass confirm=True to deploy."
                )}

    prev = f"{image}:previous"

    def _companion_snapshot(service: str) -> str:
        return f"{image}:previous-{service}"

    def _rollback_companions() -> list[dict[str, Any]]:
        """Each companion back on ITS OWN snapshot (see COMPANIONS above); a new one is taken away. Leaves :tag on the
        product's snapshot."""
        out: list[dict[str, Any]] = []
        for c in companions:
            if companion_images[c.service] is None:
                _compose(runner, cf, "up", "-d", "--no-deps", "--scale", f"{c.service}=0", c.service, extra_files=ra_files)
                rc_g, _o, err_g = _docker(runner, "inspect", "-f", "{{.State.Status}}", c.container)
                gone = rc_g != 0 and not _is_transport_failure(rc_g, err_g)
                out.append({"service": c.service, "restored": gone, "state": "absent, as before" if gone else
                            f"STILL THERE on the new image: docker stop {c.container}"})
                continue
            _docker(runner, "tag", _companion_snapshot(c.service), f"{image}:{tag}")
            _compose(runner, cf, "up", "-d", "--force-recreate", "--no-deps", c.service, extra_files=ra_files)
            c_health, c_states = _probe_container(runner, napper, c.container, health_timeout=health_timeout,
                                                  interval=poll_interval, startup_grace=startup_grace)
            out.append({"service": c.service, "restored": c_health == "healthy", "state": c_health, "states": c_states})
        if companions:
            _docker(runner, "tag", prev, f"{image}:{tag}")
        return out

    def _rollback(reason_prefix: str, new_image_id: str | None, failed: str | None = None) -> dict[str, Any]:
        """Restore :tag from the verified :previous snapshot, force-recreate,
        re-probe, and VERIFY the container is actually back on the snapshot.
        Reports rollback_failed (loud, with a manual-recovery command) if not —
        never a false 'rolled_back'."""
        # Capture the FAILED container's logs BEFORE the recreate destroys them.
        failed_logs = _failed_container_logs(runner, failed or container)
        _docker(runner, "tag", prev, f"{image}:{tag}")  # retag :latest from the committed snapshot
        _compose(runner, cf, "up", "-d", "--force-recreate", product, extra_files=ra_files)
        rb_health, rb_states = _poll_health(runner, napper, container, probe_timeout,
                                            poll_interval, port=probe_port, startup_grace=probe_grace,
                                            path=health_path)
        _rcv, running_now, _ev = _docker(runner, "inspect", "-f", "{{.Image}}", container)
        running_now = running_now.strip()
        # Verify by HEALTH (robust): containerd digest forms make id-equality
        # unreliable, but the broken image is unhealthy and the restored snapshot
        # is healthy — so a healthy container after rollback == restored.
        back = _rollback_companions()
        stuck = [b for b in back if not b["restored"]]
        restored = rb_health == "healthy" and not stuck
        return {
            **base, "status": "rolled_back" if restored else "rollback_failed",
            "exit_code": 1,  # either way the deploy did NOT land (status distinguishes safe vs broken)
            "new_image_id": new_image_id,
            # the revision prod is (supposed to be) back on: the steward must not tell a request already live from it FAILED
            "restored_revision": _image_revision(runner, prev),
            "failed_container_logs": failed_logs,
            "rollback_health": rb_health, "rollback_health_states": rb_states,
            "running_after": running_now,
            **({"companions_after": back} if back else {}),
            "reason": (
                f"{reason_prefix} "
                + (f"Rolled back to the last-known-good image {current_image_id[:19]} (healthy)."
                   if restored else
                   f"⚠️ ROLLBACK FAILED — container is on {running_now[:19]} (health={rb_health}). "
                   f"MANUAL RECOVERY: docker tag {prev} {image}:{tag} && "
                   f"docker compose -f {cf} {' '.join('-f ' + f for f in ra_files)} up -d --force-recreate {product}"
                   + "".join(f" | companion {b['service']}: {b['state']} (its own snapshot is "
                             f"{_companion_snapshot(b['service'])})" for b in stuck))
            ),
        }

    # ── SNAPSHOT (C2 rollback target) via `docker commit` — reliable on the
    #    containerd manifest-list store, where tagging the container's .Image id
    #    is NOT (it can resolve to a stale digest — the root cause of the
    #    2026-05-22 social-wiring outage). Commit captures the running container
    #    as the :previous image. VERIFY it resolves — fail-safe: no confirmed
    #    rollback target ⇒ REFUSE to deploy (the container is untouched). ──
    rc_c, out_c, err_c = _docker(runner, "commit", container, prev)
    rc_s, snap_id, err_s = _docker(runner, "image", "inspect", "-f", "{{.Id}}", prev)
    snapshot_id = snap_id.strip()
    if rc_c != 0 or rc_s != 0 or not snapshot_id:
        failed_leg = (("commit", rc_c, out_c, err_c) if rc_c != 0
                      else ("image inspect", rc_s, snap_id, err_s))
        transport = _is_transport_failure(failed_leg[1], failed_leg[3], failed_leg[2])
        return {**base, "status": "error", "exit_code": 1,
                "transport_failure": transport,
                "reason": f"snapshot via `docker commit {container} {prev}` failed "
                          f"({failed_leg[0]}: {_fmt_failure(*failed_leg[1:])}); "
                          + ("the host could not be reached/kept over SSH - NOT an image "
                             "problem, retry. " if transport else "")
                          + "REFUSING to deploy without a confirmed rollback target "
                            "(fail-safe). Container untouched."}
    base["snapshot_id"] = snapshot_id
    for c in companions:
        if companion_images[c.service] is None:
            continue
        snap = _companion_snapshot(c.service)
        rc_cc, out_cc, err_cc = _docker(runner, "commit", c.container, snap)
        rc_ci, id_ci, err_ci = _docker(runner, "image", "inspect", "-f", "{{.Id}}", snap)
        if rc_cc != 0 or rc_ci != 0 or not id_ci.strip():
            why = _fmt_failure(rc_cc, out_cc, err_cc) if rc_cc != 0 else _fmt_failure(rc_ci, id_ci, err_ci)
            return {**base, "status": "error", "exit_code": 1,
                    "reason": f"snapshot of companion '{c.container}' as {snap} failed ({why}); REFUSING to deploy without "
                              "a confirmed rollback target for every container. Containers untouched."}

    # ── ACQUIRE the new image: pull from GHCR (source=pull, the live model) OR
    #    use an already-built local tag (source=local, the build-on-VPS model) ──
    if source == "pull":
        rc_p, out_p, err_p = _compose(runner, cf, "pull", product, extra_files=ra_files)
        if rc_p != 0:
            return {**base, "status": "error", "exit_code": 1,
                    "reason": f"`compose pull {product}` failed: {err_p.strip() or out_p.strip()}. "
                              "Container untouched (still on the current image)."}
    rc_n, new_id, err_n = _docker(runner, "image", "inspect", "-f", "{{.Id}}", f"{image}:{tag}")
    new_image_id = new_id.strip()
    if rc_n != 0 or not new_image_id:
        return {**base, "status": "error", "exit_code": 1,
                "reason": f"no image '{image}:{tag}' available to deploy (source={source}): "
                          f"{err_n.strip()}. For source=local, build + tag it on the box first."}
    if new_image_id == current_image_id and all(i == new_image_id for i in companion_images.values()):
        return {**base, "status": "up_to_date", "exit_code": 0, "new_image_id": new_image_id,
                "landed_revision": _image_revision(runner, f"{image}:{tag}"),  # what prod runs: lets the steward record `deployed`
                "message": f"image '{image}:{tag}' == running image; no redeploy needed."}

    # ── PROD-PIN ancestry guard — only the risky floating-tag pull path.
    #    A pinned tag=<sha> deploy already carries verifiable identity in the
    #    tag itself; source='local' is a deliberate on-box human action. ──
    if tag == "latest" and source == "pull" and not skip_ancestry_check:
        revision = _image_revision(runner, f"{image}:{tag}")
        if not revision:
            return {**base, "status": "error", "exit_code": 1, "new_image_id": new_image_id,
                    "reason": (
                        f"PROD-PIN GUARD: pulled '{image}:{tag}' carries no "
                        f"'{_REVISION_LABEL}' OCI label (image predates the guard, or "
                        "was built by a path other than build-and-push.sh) — cannot "
                        "verify its source commit is an ancestor of origin/prod. "
                        "REFUSING (fail-closed): a floating :latest can carry an "
                        "un-promoted main tip (KB § GUIDES/production-deploy.md § 2b). "
                        "Deploy a verified tag=<sha> instead, or pass "
                        "skip_ancestry_check=True to override deliberately. Container "
                        "untouched."
                    )}
        is_ancestor, detail = _prod_ancestor_check(runner, repo_dir, revision)
        if is_ancestor is None:
            return {**base, "status": "error", "exit_code": 1, "new_image_id": new_image_id,
                    "source_revision": revision,
                    "reason": f"PROD-PIN GUARD: ancestry unverifiable ({detail}) — REFUSING "
                              "(fail-closed; 'couldn't check' is not 'checked and it's fine'). "
                              "Container untouched. Pass skip_ancestry_check=True to override "
                              "deliberately."}
        if not is_ancestor:
            return {**base, "status": "error", "exit_code": 1, "new_image_id": new_image_id,
                    "source_revision": revision,
                    "reason": (
                        f"PROD-PIN GUARD: refusing to deploy — {detail}. The pulled "
                        f"':latest' image (commit {revision[:12]}) was built from a "
                        "commit not yet promoted to origin/prod — deploying it would be "
                        "exactly the 2026-07-16 PROD-PIN HOLE (KB § "
                        "GUIDES/production-deploy.md § 2b). Promote it first "
                        "(noctus.dev.release stage='promote'), or pass "
                        "skip_ancestry_check=True to override deliberately. Container "
                        "untouched."
                    )}
        base["source_revision"] = revision

    # ── COMPOSE-DRIFT guard (2026-10-21): the VPS checkout's compose is what
    #    `up` recreates from; refuse when it lags the incoming image on deploy/fleet/ ──
    if skip_compose_drift_check:
        base["compose_drift"] = {"status": "skipped", "reason": "skip_compose_drift_check=True"}
    else:
        incoming_rev = base.get("source_revision") or _image_revision(runner, f"{image}:{tag}")
        d_status, d_detail, d_files = _compose_drift_check(
            runner, repo_dir, incoming_rev, local_diff or _local_fleet_diff)
        base["compose_drift"] = {"status": d_status, "detail": d_detail, "changed_files": d_files}
        if d_status == "drift":
            return {**base, "ok": False, "status": "compose_drift", "exit_code": 1,
                    "new_image_id": new_image_id, "changed_files": d_files,
                    "reason": (f"COMPOSE DRIFT: {d_detail}. The recreated container would boot against "
                               "a stale compose file. Run noctus.dev.deploy_pull first (fast-forwards "
                               "the VPS checkout), then retry. Container untouched.")}
        if d_status == "unverified":
            return {**base, "ok": False, "status": "unverified", "exit_code": 1,
                    "new_image_id": new_image_id,
                    "reason": (f"COMPOSE DRIFT unverifiable: {d_detail} - REFUSING (fail-closed). "
                               "Run noctus.dev.deploy_pull, or pass skip_compose_drift_check=True "
                               "to override deliberately. Container untouched.")}

    # ── BOOT SMOKE the exact image id about to replace the running container ──
    if skip_boot_smoke:
        base["boot_smoke"] = {"status": "skipped", "reason": "skip_boot_smoke=True (deliberate override)"}
    elif not _is_product_backend(product):
        base["boot_smoke"] = {"status": "not_applicable",
                              "reason": f"no products/{product}/backend/app/main.py (non-product service)"}
    else:
        smoke_status, smoke_detail = _boot_smoke(runner, product, new_image_id)
        base["boot_smoke"] = {"status": smoke_status, "detail": smoke_detail}
        if smoke_status == "unmeasured":
            return {**base, "status": "error", "exit_code": 1, "new_image_id": new_image_id,
                    "transport_failure": True,
                    "reason": ("BOOT SMOKE UNMEASURED: could not reach the host to run the "
                               "boot smoke - the image was NOT judged; retry. Container "
                               f"untouched. Detail: {smoke_detail}")}
        if smoke_status != "passed":
            return {**base, "status": "error", "exit_code": 1, "new_image_id": new_image_id,
                    "reason": (f"BOOT SMOKE: image {new_image_id[:19]} cannot import its app / answer "
                               f"/api/health in-image — REFUSING the swap. Container untouched. Most "
                               f"often a runtime dep missing from products/{product}/backend/"
                               f"requirements.txt. Detail: {smoke_detail}")}

    port = _container_port(runner, container)
    health_path, start_period_s = _container_health_probe(runner, container)
    probe_grace = max(startup_grace, start_period_s)
    # No curl in the image ⇒ no active probe: poll docker's own health status,
    # and give it the whole StartPeriod plus a few check intervals.
    probe_port = port if _healthcheck_uses_curl(runner, container) else None
    probe_timeout = max(health_timeout, start_period_s + 90)

    # ── DEPLOY (force-recreate so the swap ALWAYS takes — `up -d` alone can skip
    #    recreation when only the tag target changed) ──
    rc_u, out_u, err_u = _compose(runner, cf, "up", "-d", "--force-recreate", *services, extra_files=ra_files)
    if rc_u != 0 and _is_transport_failure(rc_u, err_u, out_u):
        # The SSH link dropped mid-`up` (e.g. a broken mux master): the recreate
        # may well have landed. Re-check ONCE over a fresh connection before
        # judging - never roll back a possibly-healthy new image on transport alone.
        rc_i, now_id, err_i = _docker(runner, "inspect", "-f", "{{.Image}}", container)
        now_id = now_id.strip()
        if rc_i == 0 and now_id == new_image_id:
            base["transport_note"] = (
                f"`compose up` lost its SSH connection ({_fmt_failure(rc_u, out_u, err_u)}) "
                "but a fresh connection shows the new image running; health-probing it.")
        elif rc_i == 0 and now_id == current_image_id:
            return {**base, "status": "error", "exit_code": 1, "new_image_id": new_image_id,
                    "transport_failure": True, "running_image_id": now_id,
                    "reason": (f"`compose up -d {product}` lost its SSH connection "
                               f"({_fmt_failure(rc_u, out_u, err_u)}) and the swap did NOT land - "
                               "the container is still on the previous image. Retry.")}
        else:
            return {**base, "status": "unverified", "exit_code": 1, "new_image_id": new_image_id,
                    "transport_failure": True, "running_image_id": now_id or None,
                    "reason": (f"`compose up -d {product}` lost its SSH connection "
                               f"({_fmt_failure(rc_u, out_u, err_u)}) and the post-check could not "
                               f"determine the state (rc={rc_i} running={now_id[:19]!r} "
                               f"{err_i.strip()!r}). NOT rolled back. Run "
                               "`noctus.dev.deploy_verify` for ground truth before any retry.")}
    elif rc_u != 0:
        return _rollback(f"`compose up -d {product}` failed: {_fmt_failure(rc_u, out_u, err_u)}.",
                         new_image_id)

    # ── HEALTH-PROBE (active /api/health when the port is known) ──
    health, states = _poll_health(runner, napper, container, probe_timeout, poll_interval,
                                  port=probe_port, startup_grace=probe_grace, path=health_path)
    if health == "healthy":
        # ── SWAP-VERIFY (2026-08-13 phantom-deploy guard) — a HEALTHY probe
        #    only proves *some* container answers on that port; it does NOT
        #    prove the swap actually happened. The 2026-08-13 incident: the
        #    OLD container was healthy and "Up 2 days" — `compose up -d` had
        #    silently never recreated it, and this exact code path was about
        #    to return status='deployed' anyway. Re-inspect the RUNNING
        #    container (not the pulled image) for its actual id + its own
        #    baked revision label — the only two things that prove a
        #    recreate landed. `_image_revision` on a container name reads
        #    `.Config.Labels` off the CONTAINER's own inspect, same as it
        #    does for an image ref. ──
        rc_ri, running_image_id, _e_ri = _docker(runner, "inspect", "-f", "{{.Image}}", container)
        running_image_id = running_image_id.strip()
        landed_revision = _image_revision(runner, container)
        intended_revision = base.get("source_revision") or _image_revision(runner, f"{image}:{tag}")
        swap_landed = running_image_id == new_image_id
        revision_landed = intended_revision is None or landed_revision == intended_revision
        if not (swap_landed and revision_landed):
            # REFUSE to report success on an unverified swap (no silent
            # errors) — and do NOT auto-rollback: we cannot tell "the swap
            # silently no-op'd" from "a transient inspect glitch just
            # misread a genuinely-landed container", so guessing at a
            # corrective action here would be exactly as unsafe as the bug
            # this guards against. Report every observed fact and name the
            # independent witness that resolves it.
            return {
                **base, "status": "swap_unverified", "exit_code": 1,
                "new_image_id": new_image_id, "health": health, "health_states": states,
                "running_image_id": running_image_id, "landed_revision": landed_revision,
                "intended_revision": intended_revision,
                "reason": (
                    f"`compose up -d --force-recreate {product}` returned success and "
                    f"the health probe reports healthy, but the RUNNING container does "
                    f"not verifiably match what was deployed "
                    f"(running_image_id={running_image_id[:19]!r} vs "
                    f"intended={new_image_id[:19]!r}; landed_revision="
                    f"{(landed_revision or 'none')[:12]!r} vs intended_revision="
                    f"{(intended_revision or 'none')[:12]!r}). This is the exact "
                    "2026-08-13 phantom-deploy shape: a healthy container that is NOT "
                    "the one just deployed. REFUSING to report 'deployed'. Do NOT "
                    "assume this is safe or broken — run `noctus.dev.deploy_verify` "
                    "(independent of this call) to get ground truth, then decide "
                    "manually whether to retry the recreate or investigate."
                ),
            }
        base["running_image_id"] = running_image_id
        base["landed_revision"] = landed_revision
        landed_companions: list[dict[str, Any]] = []
        for c in companions:
            c_health, c_states = _probe_container(runner, napper, c.container, health_timeout=health_timeout,
                                                  interval=poll_interval, startup_grace=startup_grace)
            if c_health != "healthy":
                r = _rollback(f"Companion '{c.service}' was {c_health} on the new image {new_image_id[:19]}.",
                              new_image_id, failed=c.container)
                return {**r, "health": health, "health_states": states, "failed_companion": c.service,
                        "companion_health_states": c_states}
            _rc_cr, c_running, _e_cr = _docker(runner, "inspect", "-f", "{{.Image}}", c.container)
            landed_companions.append({"service": c.service, "container": c.container, "health": c_health,
                                      "previous_image_id": companion_images[c.service], "running_image_id": c_running.strip()})
        stale = [c["service"] for c in landed_companions if c["running_image_id"] != new_image_id]
        if stale:
            return {**base, "status": "swap_unverified", "exit_code": 1, "new_image_id": new_image_id, "health": health,
                    "companions": landed_companions,
                    "reason": f"'{product}' landed on {new_image_id[:19]} but companion(s) {stale} do not verifiably run it. "
                              "Run `noctus.dev.deploy_verify`, then retry."}
        if landed_companions:
            base["companions"] = landed_companions
        # ── LEG (a): tunnel re-resolve — restart cloudflared so the stale
        #    pre-recreate origin connection is dropped. Only on real deploys
        #    (confirm=True + a recreate actually happened). ──
        tunnel_ok, tunnel_msg = _restart_tunnel(runner)
        # ── LEG (b): edge reachability — curl the public hostname with a
        #    browser UA to assert CF edge → origin is live (not a 524-class
        #    timeout). Skip when edge_hostname is not provided. ──
        edge_ok: bool | None = None
        edge_detail: str | None = None
        if edge_hostname:
            edge_fn = http or _curl_edge
            edge_ok, edge_detail = edge_fn(edge_hostname)
        result: dict = {
            **base, "status": "deployed", "exit_code": 0,
            "new_image_id": new_image_id, "health": health, "health_states": states, "port": port,
            "tunnel_restart": tunnel_ok, "tunnel_msg": tunnel_msg,
            "message": f"deployed {' + '.join(services)} on {new_image_id[:19]} — healthy.",
        }
        if base.get("transport_note"):
            result["message"] += f" NOTE: {base['transport_note']}"
        if edge_ok is True:
            result["edge_check"] = edge_detail
        elif edge_ok is False:
            result["edge_warning"] = (
                f"edge still unreachable after tunnel restart — "  # noqa: ISC001
                f"{edge_detail}; manual fix: docker restart {_TUNNEL_CONTAINER}"
            )
        if not tunnel_ok:
            result["tunnel_warning"] = tunnel_msg
        return result

    # ── ROLLBACK (C2) ──
    r = _rollback(f"New image {new_image_id[:19]} was {health}.", new_image_id)
    r["health"] = health
    r["health_states"] = states
    return r


_RA_META: contextvars.ContextVar = contextvars.ContextVar("deploy_image_redis_auth_meta", default=None)


_IMPL_SIG = inspect.signature(_deploy_image_impl)


def _ledger_args(args: tuple, kwargs: dict) -> dict[str, Any]:
    """product/tag/source/confirm as the impl will see them (defaults applied)."""
    own = {k: v for k, v in kwargs.items() if k in _IMPL_SIG.parameters}
    try:
        bound = _IMPL_SIG.bind_partial(*args, **own)
        bound.apply_defaults()
        got = dict(bound.arguments)
    except TypeError:
        got = {}
    return {"product": got.get("product") or (args[0] if args else kwargs.get("product")),
            "tag": got.get("tag", "latest"), "source": got.get("source", "pull"),
            "confirm": bool(got.get("confirm", False))}


def _record_steward_outcomes(result: dict, product: str | None, *, tag: str = "", store=None, contains=None) -> dict[str, Any]:
    """CONSTRUCTION leg of the requester notice (release_notices): a confirmed deploy records `deployed` / `deploy_failed` on every
    landed request of `product` whose delivery is inside the revision that was (or was meant to be) deployed. The prod sha is the
    revision the container reports after the swap (or the image's, for a rollback / up_to_date). Never raises into the deploy;
    the outcome shows on the payload as `steward_notices`."""
    status = result.get("status")
    outcome = {"deployed": "deployed", "up_to_date": "deployed",
               "rolled_back": "deploy_failed", "rollback_failed": "deploy_failed"}.get(status or "")
    if outcome is None or not product:
        return {"status": "not_applicable", "why": f"deploy status {status!r} changes no request"}
    revision, _label = _deploy_ledger._revision(result, tag)
    try:
        st = store if store is not None else _steward.StewardStore()
        res = _steward._sibling("release_notices").record_deploy_outcomes(
            st, product, outcome, revision, contains=contains or _steward.git_in_prod(Path(__file__).resolve().parents[5]),
            reason=redact_secrets_in_text((result.get("reason") or status or "")[:200]),
            restored_sha=result.get("restored_revision") if status == "rolled_back" else None)  # rollback_failed: prod is NOT known restored
    except Exception as exc:  # noqa: BLE001 - a notice failure never changes the deploy; it shows, loudly, on the payload
        return {"status": "error", "error": f"{type(exc).__name__}: {exc}"[:300],
                "next": "mark the requests by hand: release_steward action=ack slug=<slug> outcome=deployed|deploy_failed"}
    if res.get("error"):  # e.g. no prod revision on the result: nothing was marked, and that is an ERROR, not "nothing to record"
        return {"status": "error", **res, "next": "mark the requests by hand: release_steward action=ack slug=<slug> "
                                                  "outcome=deployed prod_sha=<sha>"}
    return {"status": "recorded" if res.get("recorded") else "nothing_to_record", **res}


def deploy_image(*args, ledger=None, steward_store=None, steward_contains=None, **kwargs) -> dict:
    """Public entry (same parameters as `_deploy_image_impl`). Adds `redis_auth` (mode, override files, listed
    services, recorded-flag) to EVERY returned payload, success included, so an operator can always see which
    compose files the call used.

    DEPLOY LEDGER (2026-12-04): every confirmed run appends ONE row to `deploys.ndjson` on origin/ledgers
    (`_deploy_ledger`, outcome deployed|rolled_back|rollback_failed|up_to_date|refused|unverified) and the
    payload carries `ledger_status` + `ledger`. A ledger failure never changes the deploy result; it shows
    there. `ledger` is a test seam (a `_ledger_store.Ledger`); it is popped here, so the stale-toolkit gate
    never sees it."""
    meta: dict = {}
    started = _time.monotonic()
    token = _RA_META.set(meta)  # a ContextVar, NOT a kwarg: an injected kwarg reaches the stale-toolkit gate's
    try:                         # bound-arguments check and made every stale confirm=True refuse (queue RED, run 42908512292)
        result = _deploy_image_impl(*args, **kwargs)
    finally:
        _RA_META.reset(token)
    if isinstance(result, dict) and meta:
        result.setdefault("redis_auth", meta)
    if isinstance(result, dict):
        a = _ledger_args(args, kwargs)
        result.update(_deploy_ledger.record(
            result, product=a["product"], tag=a["tag"], source=a["source"], confirm=a["confirm"],
            duration_s=_time.monotonic() - started, ledger=ledger))
        if a["confirm"] and result.get("executed_via") != "fresh_subprocess":  # the subprocess hop recorded its own
            result["steward_notices"] = _record_steward_outcomes(result, a["product"], tag=a["tag"], store=steward_store,
                                                                 contains=steward_contains)
    return result


def register(server) -> None:
    @server.tool(
        name="noctus.dev.deploy_image",
        description=(
            "Atomic product-image redeploy with rollback — the §2a safety-net "
            "C2. For a deployed product (GHCR-pull model): snapshots the running "
            "image as :previous, `docker compose pull`s + `up -d`s the new image, "
            "health-probes the container, and ROLLS BACK to the snapshot on a "
            "health failure so prod is never left on a broken image. DRY-RUN by "
            "default (reports the current image + plan); pass confirm=True to "
            "perform the swap (production write gate). source='pull' (default, "
            "GHCR model §2 ①) compose-pulls the new image; source='local' "
            "(build-on-VPS model §2 ②) swaps an already-built local tag (no pull). "
            "BY CONSTRUCTION limited to a safe docker allowlist (inspect/image/tag/"
            "ps + compose pull/up) — never rmi/prune/down/rm. CATALOG-SCOPE GUARD "
            "(2026-09-17): REFUSES (status='refused_catalog_scope', fail-closed, "
            "container untouched) before any SSH/docker call unless the product is "
            "ativo=true AND deploy_scope='live' in the product catalog (or core) — "
            "reuses deploy_verify's catalog resolution. Closes the incident: this "
            "tool once deployed+migrated erp-imobiliario (ativo=false, "
            "deploy_scope='dev') and reported success. allow_inactive=True is the "
            "escape hatch for a deliberate, supervised reactivation — almost always "
            "wrong; the catalog_scope verdict rides on every returned payload. "
            "PROD-PIN ancestry guard "
            "(2026-07-20): a tag='latest' + source='pull' deploy REFUSES (fail-closed, "
            "container untouched) unless the pulled image's baked git revision is a "
            "verified ancestor of origin/prod — closes the hole where a floating "
            ":latest can carry an un-promoted main tip; pass skip_ancestry_check=True "
            "to override deliberately. BOOT SMOKE (2026-10-10): before the swap the new "
            "image id runs scripts/infra/image_boot_smoke.py on the box (import app + "
            "/api/health, --network none) — a failure REFUSES (status='error', container "
            "untouched); covers source='local' builds and old pinned tags that never went "
            "through build-and-push's push-time smoke. skip_boot_smoke=True overrides. "
            "COMPOSE-DRIFT guard (2026-10-21): before the swap, the VPS checkout HEAD is compared with the incoming image revision; if deploy/fleet/ differs between them it REFUSES status='compose_drift' (run noctus.dev.deploy_pull first), unreadable revisions -> 'unverified'; skip_compose_drift_check=True overrides. On rollback the failed container's last 80 log lines (redacted) ride on failed_container_logs. "
            "SWAP-VERIFY (2026-08-13): a healthy probe alone "
            "never proves the swap landed — after a healthy probe this re-inspects the "
            "RUNNING container's own image id + revision label (not the pulled tag) and "
            "REFUSES status='deployed' (returns 'swap_unverified' instead, no "
            "auto-rollback) unless both verifiably match. status: planned | up_to_date | "
            "deployed | swap_unverified | unverified | rolled_back | compose_drift | refused_catalog_scope | "
            "refused_stale_toolkit | error. "
            "Independent standalone witness for the same ground truth: "
            "noctus.dev.deploy_verify. TOOLKIT-STALENESS GUARD (2026-09-18; R4 "
            "fresh-subprocess fallback 2026-09-24): a confirm=True call on a "
            "STALE MCP server re-runs itself as a brand-new `python "
            "mcp/noctusai/cli.py --deploy-image ...` subprocess against the "
            "current on-disk code (status carries executed_via="
            "'fresh_subprocess') instead of refusing outright — swapping a "
            "running container on stale logic is the case that actually "
            "hurts, but the fix is fresh code, not a manual reconnect. It "
            "only REFUSES (status='refused_stale_toolkit', container "
            "untouched) when that fallback itself is impossible. A "
            "confirm=False plan call is only warned, never subprocessed. "
            "allow_stale_toolkit=True is the escape hatch (almost always "
            "wrong) that stays fully in-process. See "
            "noctus.dev.toolkit_freshness. "
            "DEPLOY LEDGER (2026-12-04): every confirm=True run appends ONE row to deploys.ndjson on "
            "origin/ledgers (outcome deployed | rolled_back | rollback_failed | up_to_date | refused | unverified; "
            "dry runs write none); the result carries ledger_status (written | pending | spooled | skipped | "
            "error | unknown) + ledger, and a ledger failure never changes the deploy result. DORA from the "
            "rows: noctus.dev.deploy_dora. "
            "See KB § GUIDES/production-deploy.md § 2a (C2) · "
            "KB § PATTERNS/architect/product-working-scope.md."
        ),
    )
    def _deploy_image(
        product: str,
        confirm: bool = False,
        tag: str = "latest",
        source: str = "pull",
        ssh_host: str = "noctus-vps",
        skip_ancestry_check: bool = False,
        skip_boot_smoke: bool = False,
        skip_compose_drift_check: bool = False,
        allow_inactive: bool = False,
        allow_stale_toolkit: bool = False,
    ) -> dict:
        refused = _steward.tool_refusal("noctus.dev.deploy_image", {"confirm": confirm})
        if refused is not None:
            return refused
        return deploy_image(product, ssh_host=ssh_host, tag=tag, source=source, confirm=confirm,
                            skip_ancestry_check=skip_ancestry_check, skip_boot_smoke=skip_boot_smoke,
                            skip_compose_drift_check=skip_compose_drift_check,
                            allow_inactive=allow_inactive,
                            allow_stale_toolkit=allow_stale_toolkit)


__all__ = ["deploy_image", "_poll_health", "_restart_tunnel", "_curl_edge", "_image_revision",
          "_prod_ancestor_check", "_git", "_DOCKER_ALLOWED", "_COMPOSE_ALLOWED", "_GIT_ALLOWED",
          "_BANNED_TOKENS", "_TUNNEL_CONTAINER", "register"]
