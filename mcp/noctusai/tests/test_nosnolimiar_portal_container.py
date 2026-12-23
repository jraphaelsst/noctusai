"""The patients' container of Nós no Limiar (Entre Sessões, contract S3): what it receives, and what it must never receive.

The service is reviewed before it is live: until the owner's consent is recorded its block waits in
`deploy/fleet/pending/nosnolimiar-portal.yml`. These tests judge the fleet file WITH the block in place, wherever it is, so
nothing changes for them on the day it moves. The running processes are proved in the product's own suite
(`products/nosnolimiar/backend/tests/portal/test_container.py`).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import _companions  # noqa: E402
from tools.noctus.dev import compliance as C  # noqa: E402
from tools.noctus.dev import propagate as P  # noqa: E402

REPO = Path(__file__).resolve().parents[3]
FLEET = REPO / "deploy" / "fleet"
COMPOSE = (FLEET / "docker-compose.prod.yml").read_text(encoding="utf-8")
PENDING = FLEET / "pending" / "nosnolimiar-portal.yml"
STAFF, PORTAL, HOST = "nosnolimiar", "nosnolimiar-portal", "entresessoes.noctusai.com"
IS_LIVE = PORTAL in yaml.safe_load(COMPOSE)["services"]


def _with_portal() -> str:
    if IS_LIVE:
        return COMPOSE
    head, tail = COMPOSE.split("\nnetworks:\n", 1)
    return f"{head}\n{PENDING.read_text(encoding='utf-8')}\nnetworks:\n{tail}"


MERGED = _with_portal()
SERVICES = yaml.safe_load(MERGED)["services"]
portal, staff = SERVICES[PORTAL], SERVICES[STAFF]

#: Spelled out on purpose: a new variable in the patients' container is a decision, and this is where it is taken.
ALLOWED = {
    "APP_ENV", "DEBUG", "CORS_ORIGINS", "NOSNOLIMIAR_PORTAL_URL", "NOSNOLIMIAR_PORTAL_SPA_DIR", "NOCTUS_FIELD_CRYPTO_KEYS_FILE",
    "SUPABASE_URL", "SUPABASE_ANON_KEY", "SUPABASE_SERVICE_ROLE_KEY", "JWT_SECRET", "REDIS_URL", "REDIS_SESSION_ENCRYPTION_KEY",
    "NOCTUS_BREAKER_REDIS_URL", "RESEND_API_KEY", "NOCTUS_BREAKER_ALERT_EMAIL",
}


def test_the_block_is_in_exactly_one_place():
    assert IS_LIVE != PENDING.exists()


def test_nothing_is_public_before_the_service_is_live():
    if IS_LIVE:
        pytest.skip("live: check_prod_exposure_consent owns this from here on")
    assert not (REPO / "deploy/consent" / f"{PORTAL}.prod.yml").exists()
    for name in ("ingress.yml", "config.yml.template"):
        assert HOST not in (REPO / "deploy/tunnel" / name).read_text(encoding="utf-8"), name


def test_the_pending_block_cannot_run_by_itself():
    if IS_LIVE:
        pytest.skip("live")
    with pytest.raises(yaml.YAMLError):
        yaml.safe_load(PENDING.read_text(encoding="utf-8"))


# ── variables ───────────────────────────────────────────────────────────────────────────────────────────────────────────


def test_the_patients_container_receives_exactly_the_named_variables():
    assert "env_file" not in portal
    assert set(portal["environment"]) == ALLOWED


@pytest.mark.parametrize("name", ["ENCRYPTION_KEY", "NOCTUS_SCHEDULERS_ENABLED", "NOSNOLIMIAR_NOTICE_PHONE", "SSO_JWT_SECRET",
                                  "NOCTUS_CACHE_POSTGRES_DSN", "ANTHROPIC_API_KEY", "OPENAI_API_KEY"])
def test_a_staff_variable_is_absent(name):
    assert name not in portal["environment"]


def test_no_whatsapp_variable_by_name_or_by_value():
    assert not [k for k, v in portal["environment"].items() if "WAHA" in f"{k}={v}".upper()]


def test_no_value_that_looks_like_a_secret_is_written_in_the_file():
    for name, value in portal["environment"].items():
        if re.search(r"(_KEY|_TOKEN|_SECRET|_PASSWORD)$", name) or name.endswith("REDIS_URL"):
            assert re.fullmatch(r"\$\{[A-Z0-9_]+(:-)?\}", str(value)), name


def test_it_does_not_hold_the_two_secrets_that_open_staff_sessions():
    env = portal["environment"]
    assert "${JWT_SECRET" not in env["JWT_SECRET"] and "${REDIS_SESSION_ENCRYPTION_KEY" not in env["REDIS_SESSION_ENCRYPTION_KEY"]


def test_debug_is_off_and_it_knows_it_is_production():
    assert (portal["environment"]["DEBUG"], portal["environment"]["APP_ENV"]) == ("false", "production")


def test_a_missing_value_is_never_a_silent_empty_secret():
    names = {n for n in C._parse_compose_interpolated_vars(MERGED)}
    issues = _manifest_issues(names)
    assert issues == [], issues


def _manifest_issues(names) -> list[dict]:
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        fleet = Path(tmp) / "deploy" / "fleet"
        fleet.mkdir(parents=True)
        (fleet / "docker-compose.prod.yml").write_text(MERGED, encoding="utf-8")
        (fleet / "env.fleet.keys").write_text("\n".join(sorted(names)) + "\n", encoding="utf-8")
        return C.check_prod_compose_env_manifest_sync(Path(tmp))


def test_the_staff_container_has_what_its_half_needs():
    env = staff["environment"]
    assert env["NOSNOLIMIAR_PORTAL_URL"] == portal["environment"]["NOSNOLIMIAR_PORTAL_URL"] == f"https://{HOST}"
    assert env["NOCTUS_FIELD_CRYPTO_KEYS_FILE"] == portal["environment"]["NOCTUS_FIELD_CRYPTO_KEYS_FILE"]
    assert env["NOCTUS_SCHEDULERS_ENABLED"] == "1"


def test_the_clinic_phone_arrives_with_the_patients_container_and_only_for_the_staff():
    # Listed in env.fleet.keys while the server has no value, it would make predeploy_check refuse every product's deploy.
    name = "NOSNOLIMIAR_NOTICE_PHONE"
    holders = [n for n, s in SERVICES.items() if name in (s.get("environment") or {})]
    keys = (FLEET / "env.fleet.keys").read_text(encoding="utf-8").splitlines()
    assert holders == ([STAFF] if IS_LIVE else [])
    assert (name in keys) is IS_LIVE
    if not IS_LIVE:
        assert f"{name}: ${{{name}:-}}" in PENDING.read_text(encoding="utf-8")


# ── the key file ────────────────────────────────────────────────────────────────────────────────────────────────────────


def test_both_read_the_same_key_file_read_only_and_nobody_else_does():
    mounts = {n: v for n, s in SERVICES.items() for v in s.get("volumes") or [] if "field-crypto" in str(v)}
    assert set(mounts) == {STAFF, PORTAL} and mounts[STAFF] == mounts[PORTAL]
    mount = mounts[PORTAL]
    assert mount["read_only"] is True and mount["source"].startswith("/opt/noctus/secrets/")
    assert portal["environment"]["NOCTUS_FIELD_CRYPTO_KEYS_FILE"].startswith(mount["target"] + "/")


def test_a_host_without_the_key_yet_still_starts_the_staff_container():
    # compose refuses to create a container whose bind source is missing: the CRM would go down on an unrelated deploy
    assert all(s["volumes"][0]["bind"]["create_host_path"] is True for s in (staff, portal))


# ── the container ───────────────────────────────────────────────────────────────────────────────────────────────────────


def test_same_image_other_process():
    assert portal["image"] == staff["image"]
    assert "app.portal_main:app" in portal["command"] and "app.main:app" not in portal["command"]
    assert _companions.companions_of(MERGED, STAFF) == [_companions.Companion(PORTAL, "noctus-nosnolimiar-portal")]


def test_one_port_of_its_own_everywhere():
    port = portal["command"][portal["command"].index("--port") + 1]
    assert portal["expose"] == [port] and f"localhost:{port}/api/health" in portal["healthcheck"]["test"][-1]
    others = {p for n, s in SERVICES.items() if n != PORTAL for p in s.get("expose") or []}
    assert port not in others and "ports" not in portal


def test_hardened_like_the_staff_container_and_with_limits():
    for key in ("cap_drop", "security_opt", "read_only", "tmpfs", "restart", "logging", "networks"):
        assert portal[key] == staff[key], key
    assert portal["mem_limit"] == portal["memswap_limit"] and portal["pids_limit"]


# ── the image ───────────────────────────────────────────────────────────────────────────────────────────────────────────

DOCKERFILE = (REPO / "products/nosnolimiar/backend/Dockerfile").read_text(encoding="utf-8")


def test_the_image_carries_both_sites_and_the_default_one_is_the_staff_s():
    front = "/app/products/nosnolimiar/frontend"
    assert DOCKERFILE.index("RUN npm run build ") < DOCKERFILE.index("RUN npm run build:portal ") < DOCKERFILE.index(" AS runtime\n")
    assert f"COPY --from=frontend-build {front}/dist-portal ./products/nosnolimiar/frontend/dist-portal\n" in DOCKERFILE
    assert portal["environment"]["NOSNOLIMIAR_PORTAL_SPA_DIR"] == f"{front}/dist-portal"
    assert f"ENV SERVE_SPA_DIR={front}/dist\n" in DOCKERFILE


def test_only_public_values_can_enter_the_build():
    names = set(re.findall(r"^ARG ([A-Z0-9_]+)", DOCKERFILE, flags=re.M))
    assert names == {"GIT_SHA", "NODE_VERSION", "NPM_RETRY", "VITE_SUPABASE_URL", "VITE_SUPABASE_PUBLISHABLE_KEY", "VITE_CORE_URL",
                     "VITE_PORTAL_GOOGLE", "VITE_PORTAL_IDLE_MINUTES"}


def test_google_is_off_and_only_a_reviewed_change_turns_it_on():
    assert "\nARG VITE_PORTAL_GOOGLE=\n" in DOCKERFILE and "\nARG VITE_PORTAL_IDLE_MINUTES=15\n" in DOCKERFILE
    for passes_args in ("scripts/infra/build-and-push.sh", ".github/workflows/build-and-push.yml"):
        assert "VITE_PORTAL_" not in (REPO / passes_args).read_text(encoding="utf-8"), passes_args


def test_the_generator_refuses_to_lose_the_second_site():
    canonical = (REPO / "products/seed/backend/Dockerfile").read_text(encoding="utf-8")
    assert P._render_dockerfile(canonical, STAFF, "8020") == DOCKERFILE
    with pytest.raises(ValueError, match="anchor"):
        P._render_dockerfile(canonical.replace("RUN npm run build ", "RUN npm run  build "), STAFF, "8020")
