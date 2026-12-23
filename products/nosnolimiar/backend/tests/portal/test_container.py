"""The two processes as their containers start them: fresh interpreters that receive the variables the fleet file names, and
nothing else (contract S3). What the file itself may say is judged in `mcp/noctusai/tests/test_nosnolimiar_portal_container.py`.

Every value here is a throwaway made for the test."""
from __future__ import annotations

import base64
import dataclasses
import json
import re
import secrets
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from noctusai_lib.domain.client_portal import ClientSealer
from noctusai_lib.security.field_crypto import FakeKeyStore, FieldCrypto, carregar_chaves_mestras, carregar_registro, gerar_arquivo_chaves, gravar_arquivo_chaves
from noctusai_seed.rate_limit import create_product_limiter

from app.config import settings
from app.portal.container import forbidden_in
from app.portal.diary import DiaryService
from app.portal.wiring import SENSITIVE_COLUMNS
from app.portal_main import build_portal_app
from app.services.clients_service import SCHEMA

BACKEND = Path(__file__).resolve().parents[2]
REPO = BACKEND.parents[2]
FLEET = REPO / "deploy/fleet/docker-compose.prod.yml"
PENDING = REPO / "deploy/fleet/pending/nosnolimiar-portal.yml"

PROBE = """
import importlib, json, sys
from fastapi.testclient import TestClient
client = TestClient(importlib.import_module(sys.argv[1]).app)
print("ANSWERS" + json.dumps({path: client.get(path).status_code for path in sys.argv[2:]}))
"""


def _portal_environment() -> dict[str, str]:
    text = FLEET.read_text(encoding="utf-8")
    if "\n  nosnolimiar-portal:\n" not in text:  # waiting for the owner's consent
        head, tail = text.split("\nnetworks:\n", 1)
        text = f"{head}\n{PENDING.read_text(encoding='utf-8')}\nnetworks:\n{tail}"
    return yaml.safe_load(text)["services"]["nosnolimiar-portal"]["environment"]


def _throwaway(name: str) -> str:
    known = {"SUPABASE_URL": "http://127.0.0.1:9", "REDIS_URL": "redis://127.0.0.1:9/0", "NOCTUS_BREAKER_ALERT_EMAIL": "x@example.invalid",
             "REDIS_SESSION_ENCRYPTION_KEY": base64.urlsafe_b64encode(secrets.token_bytes(32)).decode()}
    return known.get(name, "a.b." + secrets.token_hex(16))


@pytest.fixture
def container(tmp_path) -> dict[str, str]:
    (tmp_path / "index.html").write_text("<html>Entre</html>")
    env = {name: ("" if str(value).endswith(":-}") else _throwaway(name)) if re.fullmatch(r"\$\{.*\}", str(value)) else str(value)
           for name, value in _portal_environment().items()}
    return {**env, "NOSNOLIMIAR_PORTAL_SPA_DIR": str(tmp_path), "NOCTUS_FIELD_CRYPTO_KEYS_FILE": str(tmp_path / "keys.json")}


def _start(entry: str, env: dict[str, str], *paths: str) -> subprocess.CompletedProcess:
    outside = {"PATH": "/usr/bin:/bin", "HOME": "/nonexistent", "NOCTUS_SETTINGS_NO_ENV_FILE": "1",  # no developer .env leaks in
               "PYTHONPATH": f"{REPO}/seed/lib/backend:{REPO}/seed/framework/backend"}
    return subprocess.run([sys.executable, "-c", PROBE, entry, *paths], cwd=BACKEND, env={**outside, **env}, capture_output=True, text=True, timeout=120)


def _answers(done: subprocess.CompletedProcess) -> dict[str, int]:
    assert done.returncode == 0, done.stderr[-2000:]
    return json.loads(next(line for line in done.stdout.splitlines() if line.startswith("ANSWERS"))[7:])


STAFF_ROUTES = ("/api/leads", "/api/clients", "/api/portal-admin/clinicians", "/api/whatsapp/connections", "/openapi.json")


def test_the_named_variables_are_enough_and_nothing_of_the_staff_is_there(container):
    assert forbidden_in(container) == []
    got = _answers(_start("app.portal_main", container, "/api/health", "/", "/api/portal/me", *STAFF_ROUTES))
    assert got == {"/api/health": 200, "/": 200, "/api/portal/me": 401, **dict.fromkeys(STAFF_ROUTES, 404)}


def test_the_staff_process_of_the_same_image_answers_its_own_routes_and_not_the_patients(container):
    got = _answers(_start("app.main", {**container, "SERVE_SPA_DIR": "", "ENCRYPTION_KEY": _throwaway("REDIS_SESSION_ENCRYPTION_KEY")},
                          "/api/health", "/api/clients", "/api/portal/me"))
    assert got == {"/api/health": 200, "/api/clients": 401, "/api/portal/me": 404}


@pytest.mark.parametrize("name", ["ENCRYPTION_KEY", "NOCTUS_SCHEDULERS_ENABLED", "WAHA_API_KEY", "NOSNOLIMIAR_WAHA_LINE_POLICY"])
def test_a_staff_variable_stops_the_boot_and_its_value_is_not_printed(container, name):
    done = _start("app.portal_main", {**container, name: "throwaway-value"}, "/api/health")
    assert done.returncode != 0 and name in done.stderr and "throwaway-value" not in done.stderr


@pytest.mark.parametrize("name", ["SUPABASE_URL", "SUPABASE_ANON_KEY", "SUPABASE_SERVICE_ROLE_KEY", "JWT_SECRET", "REDIS_SESSION_ENCRYPTION_KEY"])
def test_without_what_it_cannot_work_without_it_does_not_look_healthy(container, name):
    done = _start("app.portal_main", {**container, name: ""}, "/api/health")
    assert done.returncode != 0 and "MissingProdConfigError" in done.stderr and name in done.stderr


# ── the key file ────────────────────────────────────────────────────────────────────────────────────────────────────────


def test_without_the_key_the_app_runs_the_text_is_refused_and_it_works_once_the_file_arrives(p, tmp_path):
    """Fail-closed at USE, not at boot: no patient text is ever kept in the clear, and the rest of the site stays up."""
    keys = tmp_path / "keys.json"
    vaults = FakeKeyStore()
    sealer = ClientSealer(lambda: FieldCrypto(vaults, carregar_chaves_mestras(str(keys)), registro=carregar_registro(SENSITIVE_COLUMNS)), SCHEMA)
    wiring = dataclasses.replace(p.wiring, sealer=sealer, diary_factory=lambda: DiaryService(p.svc, sealer))
    p.http = TestClient(build_portal_app(wiring, spa_dir=str(tmp_path), rate_limiter=create_product_limiter(settings)), raise_server_exceptions=False)
    p.patient("ana")

    refused = p.call("ana", "POST", "/diary", {"happened": "Um texto."})
    assert (refused.status_code, refused.json()["error"]["code"]) == (503, "CIFRA_INDISPONIVEL")
    assert p.call("ana", "GET", "/me").status_code == 200 and p.http.get("/api/health").status_code == 200
    assert p.call("ana", "GET", "/diary").json()["data"] == []

    gravar_arquivo_chaves(str(keys), gerar_arquivo_chaves())
    assert p.call("ana", "POST", "/diary", {"happened": "Um texto."}).status_code in (200, 201)
