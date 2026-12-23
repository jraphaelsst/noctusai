"""Raises the whole world, runs a command in it, and takes everything down whatever happens.

    python subir.py [--sem-build] -- npx playwright test
    python subir.py --aberto            (stays up until Ctrl-C, to look around by hand)

REAL: Postgres 16 with the core and nosnolimiar migration chains; `app.main:app` and `app.portal_main:app` under uvicorn, booted
from their own code with no patch and their production wiring; both `vite build` bundles, served by those apps.
The team comes in through the real core backend (its SSO bridge), as in production; only core's own login page is not opened.
REPLACED: Supabase's HTTP face (`supabase_local.py`) and WhatsApp (no line configured, so each notice is recorded as not sent). Every outgoing connection of the apps is pointed at a dead
proxy, so nothing can leave this machine.
"""
from __future__ import annotations

import argparse
import json
import os
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

E2E = Path(__file__).resolve().parents[1]
REPO = E2E.parents[2]
PYPATH = [str(REPO / "seed" / "lib" / "backend"), str(REPO / "seed" / "framework" / "backend")]
sys.path[:0] = PYPATH

import uvicorn  # noqa: E402
from cryptography.fernet import Fernet  # noqa: E402

import banco  # noqa: E402
import mundo  # noqa: E402
from noctusai_lib.security.field_crypto.chaves import gerar_arquivo_chaves, gravar_arquivo_chaves  # noqa: E402
from noctusai_lib.testing.pgserver import disposable_postgres  # noqa: E402
from supabase_local import criar  # noqa: E402

RUN = E2E / ".run"
PORTS = {"supabase": 18054, "core": 18000, "clinica": 18020, "paciente": 18021}
URL = {k: f"http://localhost:{p}" for k, p in PORTS.items()}
PUBLISHABLE = "sb_publishable_local_e2e"  # baked in the bundles; opens nothing but the anonymous role of this local server
SCHEMAS = ("public", "nosnolimiar")


def construir() -> None:
    front = E2E.parent / "frontend"
    env = {**os.environ, "VITE_SUPABASE_URL": URL["supabase"], "VITE_SUPABASE_PUBLISHABLE_KEY": PUBLISHABLE, "VITE_SAME_ORIGIN": "1",
           "VITE_CORE_URL": URL["core"], "VITE_CORE_API_URL": URL["core"], "VITE_PRODUCT_SLUG": "nosnolimiar"}
    for name, extra in (("clinica", []), ("paciente", ["--config", "vite.portal.config.ts"])):
        with open(RUN / f"build-{name}.log", "w") as log:
            done = subprocess.run(["npx", "vite", "build", *extra, "--outDir", str(RUN / f"site-{name}"), "--emptyOutDir"], cwd=front, env=env, stdout=log, stderr=subprocess.STDOUT)
        if done.returncode:
            sys.exit(f"vite build ({name}) failed:\n" + (RUN / f"build-{name}.log").read_text()[-3000:])
        print(f"  built: {name}")


def _wait(url: str, name: str, proc: subprocess.Popen | None = None, timeout: float = 90) -> None:
    end = time.time() + timeout
    while time.time() < end:
        if proc and proc.poll() is not None:
            break
        try:
            with urllib.request.urlopen(url, timeout=3) as r:
                if r.status == 200:
                    return
        except OSError:
            time.sleep(0.3)
    log = RUN / f"{name}.log"
    sys.exit(f"{name} is not healthy:\n" + (log.read_text()[-4000:] if log.exists() else ""))


def _app(name: str, target: str, env: dict, product: str = "nosnolimiar") -> subprocess.Popen:
    return subprocess.Popen([sys.executable, "-m", "uvicorn", target, "--host", "localhost", "--port", str(PORTS[name]), "--app-dir", str(REPO / "products" / product / "backend")],
                            env=env, stdout=open(RUN / f"{name}.log", "w"), stderr=subprocess.STDOUT, start_new_session=True)


def _environment(auth: object) -> dict:
    keys = RUN / "chaves.json"
    gravar_arquivo_chaves(str(keys), gerar_arquivo_chaves())
    dead = "http://127.0.0.1:9"
    # a fresh environment, not a copy of the shell's: a real credential exported there must not reach these processes
    return {
        "PATH": os.environ["PATH"], "HOME": str(RUN), "LANG": "en_US.UTF-8", "PYTHONUNBUFFERED": "1", "PYTHONPATH": os.pathsep.join(PYPATH),
        "NOCTUS_SETTINGS_NO_ENV_FILE": "1", "LOG_LEVEL": "INFO", "HTTP_PROXY": dead, "HTTPS_PROXY": dead, "ALL_PROXY": dead, "NO_PROXY": "localhost,127.0.0.1",
        "SUPABASE_URL": URL["supabase"], "SUPABASE_ANON_KEY": auth.key("anon"), "SUPABASE_SERVICE_ROLE_KEY": auth.key("service_role"),
        "JWT_SECRET": secrets.token_hex(24), "SSO_JWT_SECRET": secrets.token_hex(24), "ENCRYPTION_KEY": Fernet.generate_key().decode(),
        "NOCTUS_FIELD_CRYPTO_KEYS_FILE": str(keys), "NOSNOLIMIAR_PORTAL_URL": URL["paciente"], "NOSNOLIMIAR_INBOX_REALTIME_IN_PROCESS": "true",
        "CORS_ORIGINS": f"{URL['clinica']},{URL['paciente']}", "CORE_API_URL": URL["core"], "PRODUCT_URL_CORE": URL["core"],
        "PRODUCT_URL_NOSNOLIMIAR": URL["clinica"], 
    }


def _leituras(env: dict) -> list[str]:
    """Every GET route of the clinic's app, from the app itself: the isolation journey tries them all with a patient's token."""
    code = ("import json; from app.main import app; print('ROTAS ' + json.dumps(sorted({r.path for r in app.routes "
            "if 'GET' in (getattr(r, 'methods', None) or ()) and r.path.startswith('/api/')})))")
    done = subprocess.run([sys.executable, "-c", code], cwd=E2E.parent / "backend", env=env, capture_output=True, text=True, timeout=120)
    found = [line for line in done.stdout.splitlines() if line.startswith("ROTAS ")]
    if not found:
        raise RuntimeError(f"could not list the clinic's routes: {done.stderr[-800:]}")
    return json.loads(found[0][6:])


def mundo_de_pe(command: list[str] | None) -> int:
    procs: list[subprocess.Popen] = []
    with disposable_postgres() as raw:
        if raw is None:
            sys.exit("no Postgres server on this machine (initdb / pg_ctl): install it or set NOCTUS_TEST_PG_BIN")
        dsn, tally = banco.montar(raw)
        print(f"  database: {tally['applied']} migrations applied, {tally['tolerated']} declared core residue, skipped {tally['skipped']}")
        files = RUN / "arquivos"
        shutil.rmtree(files, ignore_errors=True)
        app = criar(dsn, secrets.token_hex(32), URL["supabase"], PUBLISHABLE, files, SCHEMAS)
        server = uvicorn.Server(uvicorn.Config(app, host="localhost", port=PORTS["supabase"], log_level="warning"))
        threading.Thread(target=server.run, daemon=True).start()
        try:
            _wait(f"{URL['supabase']}/_saude", "supabase")
            env = _environment(app.state.auth)
            world = {**mundo.povoar(URL["supabase"], env["SUPABASE_SERVICE_ROLE_KEY"]), "url": URL, "dsn": dsn, "publishable": PUBLISHABLE, "leituras_clinica": _leituras(env)}
            (RUN / "mundo.json").write_text(json.dumps(world))
            procs.append(_app("clinica", "app.main:app", {**env, "SERVE_SPA_DIR": str(RUN / "site-clinica"), "NOCTUS_SCHEDULERS_ENABLED": "1"}))
            procs.append(_app("core", "app.main:app", env, "core"))  # the real sign-in bridge the team comes through
            # the patients' process gets the STAFF bundle in SERVE_SPA_DIR, as the image does: it must ignore it
            # and, as its container does, none of the staff's own variables: with one of them it refuses to start
            hers = {k: v for k, v in env.items() if k != "ENCRYPTION_KEY"}
            procs.append(_app("paciente", "app.portal_main:app", {**hers, "SERVE_SPA_DIR": str(RUN / "site-clinica"), "NOSNOLIMIAR_PORTAL_SPA_DIR": str(RUN / "site-paciente")}))
            for proc, name in zip(procs, ("clinica", "core", "paciente")):
                _wait(f"{URL[name]}/api/health", name, proc)
            print(f"  up: clinic {URL['clinica']} | patient {URL['paciente']}")
            if command is None:
                print("  team: " + json.dumps(world["equipe"], ensure_ascii=False))
                signal.pause()
            code = subprocess.run(command, cwd=E2E, env={**os.environ, "MUNDO": str(RUN / "mundo.json")}).returncode
            with urllib.request.urlopen(f"{URL['supabase']}/_relatorio") as r:
                unknown = sorted(set(json.load(r)))
            print("  requests the local Supabase did not know: " + ("none" if not unknown else "\n    " + "\n    ".join(unknown)))
            return code
        finally:
            for p in procs:
                if p.poll() is None:
                    os.killpg(p.pid, signal.SIGTERM)
            for p in procs:
                try:
                    p.wait(10)
                except subprocess.TimeoutExpired:
                    os.killpg(p.pid, signal.SIGKILL)
            server.should_exit = True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sem-build", action="store_true", help="reuse the bundles of the last run")
    ap.add_argument("--aberto", action="store_true", help="stay up instead of running a command")
    ap.add_argument("command", nargs="*")
    a = ap.parse_args()
    if not a.aberto and not a.command:
        ap.error("give a command after --, or --aberto")
    RUN.mkdir(exist_ok=True)
    for name, port in PORTS.items():
        with socket.socket() as s:
            if s.connect_ex(("localhost", port)) == 0:
                sys.exit(f"port {port} ({name}) is taken: another run is still up")
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    if not a.sem_build:
        construir()
    try:
        return mundo_de_pe(None if a.aberto else a.command)
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
