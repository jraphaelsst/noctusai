"""Launch the two real FastAPI apps (social-wiring :8011, assistant :8021 serving the built SPA) on the world seeded by seed_world.py.

No code of ours is patched: the apps boot from their own `app.main:app` with env from `world.json` (test-only keys, local
Supabase). The assistant talks to social-wiring over HTTP with the real two-hop door (platform token + signed assertion).
Usage: `launch.py up <run_dir>` (waits for both /api/health, writes pids) | `launch.py down <run_dir>`.
"""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
BASE_ENV = {"NOCTUS_SETTINGS_NO_ENV_FILE": "1", "PYTHONUNBUFFERED": "1", "LOG_LEVEL": "INFO"}
PYPATH = os.pathsep.join(str(REPO / "seed" / p) for p in ("lib/backend", "framework/backend"))


def _spawn(name: str, product: str, port: int, env: dict, run: Path) -> subprocess.Popen:
    from cryptography.fernet import Fernet
    # real Redis (CI starts redis-server) holds the sessions; its at-rest key is generated per run, never a fixed secret
    e = {**os.environ, **BASE_ENV, "REDIS_SESSION_ENCRYPTION_KEY": Fernet.generate_key().decode(), **env, "PYTHONPATH": PYPATH + os.pathsep + os.environ.get("PYTHONPATH", "")}
    log = open(run / f"{name}.log", "w")
    return subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port),
         "--app-dir", str(REPO / "products" / product / "backend")],
        env=e, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)


def _wait(url: str, proc: subprocess.Popen, name: str, run: Path, timeout: float = 120) -> None:
    t0 = time.time()
    while time.time() - t0 < timeout:
        if proc.poll() is not None:
            sys.exit(f"{name} exited early (code {proc.returncode}):\n" + (run / f"{name}.log").read_text()[-4000:])
        try:
            with urllib.request.urlopen(url, timeout=3) as r:
                if r.status == 200:
                    print(f"{name} healthy after {time.time() - t0:.0f}s")
                    return
        except Exception:
            time.sleep(1)
    sys.exit(f"{name} not healthy in {timeout}s:\n" + (run / f"{name}.log").read_text()[-4000:])


def up(run: Path) -> None:
    world = json.loads((run / "world.json").read_text())
    dist = REPO / "products" / "assistant" / "frontend" / "dist"
    core = _spawn("core", "core", 8000, world["core_env"], run)   # the real SSO bridge: the browser enters products through it
    sw = _spawn("social-wiring", "social-wiring", 8011, world["sw_env"], run)
    asst = _spawn("assistant", "assistant", 8021, {**world["assistant_env"], "SERVE_SPA_DIR": str(dist)}, run)
    (run / "pids.json").write_text(json.dumps({"core": core.pid, "social-wiring": sw.pid, "assistant": asst.pid}))
    _wait("http://127.0.0.1:8000/api/health", core, "core", run)
    _wait("http://127.0.0.1:8011/api/health", sw, "social-wiring", run)
    _wait("http://127.0.0.1:8021/api/health", asst, "assistant", run)


def down(run: Path) -> None:
    try:
        pids = json.loads((run / "pids.json").read_text())
    except FileNotFoundError:
        return
    for pid in pids.values():
        try:
            os.killpg(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass


if __name__ == "__main__":
    cmd, run_dir = sys.argv[1], Path(sys.argv[2])
    {"up": up, "down": down}[cmd](run_dir)
