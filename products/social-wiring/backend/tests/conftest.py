"""
Pytest configuration and shared fixtures for Social Wiring backend tests.

The seed product uses the framework (noctusai_seed), so patches target
the framework's database module rather than product-level modules.
"""
import os as _os
import sys as _sys
from pathlib import Path as _Path

from cryptography.fernet import Fernet as _Fernet

# SEC-3 (erp-httponly-cookie-session-2026-07 roadmap) test-only key —
# `SocialWiringSettings.redis_url` defaults to a real, reachable local
# Redis, so `noctusai_seed.auth_router.get_session_store(settings)`
# (shared by `app.dependencies.get_auth_context` AND the promoted
# `/api/auth/{login,me,logout}` router — see `app/dependencies.py`'s
# `_get_session_store` docstring) calls
# `make_session_store(require_encryption=True)`, which REFUSES to boot
# a Redis-backed session store without
# `settings.redis_session_encryption_key` set — fail-loudly-on-
# misconfiguration is the intended SEC-3 behavior, NOT something to
# bypass. Setting a per-session-run Fernet key here (BEFORE
# `app.config`/`app.main` is first imported by any fixture/test) lets
# the suite exercise the REAL Redis-backed + encrypted session store
# (dev-prod parity — the roadmap's Slice 4 note warns "Fake store hides
# the exchange"; a live local Redis is already required by several
# OTHER redis-backed routers this suite exercises, so this doesn't add
# a new external dependency). `setdefault` so a real
# `REDIS_SESSION_ENCRYPTION_KEY` already exported in the environment
# wins.
_os.environ.setdefault(
    "REDIS_SESSION_ENCRYPTION_KEY", _Fernet.generate_key().decode()
)

_REPO = _Path(__file__).resolve().parents[4]
_LIB = _REPO / "seed" / "lib" / "backend"
_FRAMEWORK = _REPO / "seed" / "framework" / "backend"
# Add BOTH seed source roots to sys.path FIRST. `purge_shadowing_editable_finders`
# (called below) drops the `noctusai_seed` editable finder too (its mapping
# points at seed/framework/backend, outside `_LIB`), so without
# `_FRAMEWORK` on the path `import noctusai_seed` fails at collection. The
# `_LIB`-only shim the W0.3 scaffold/reference carried predates the
# separate-finders layout — this restores framework resolution by path.
# (Cross-product test-infra follow-up: fold `noctusai_seed` path-restore
# into the shared shim — out of this product's scope.)
for _p in (_FRAMEWORK, _LIB):
    if str(_p) not in _sys.path:
        _sys.path.insert(0, str(_p))
import importlib.util as _ilu  # noqa: E402
_spec = _ilu.spec_from_file_location(
    "_bootstrap_conftest_helpers",
    _LIB / "noctusai_lib" / "testing" / "conftest_helpers.py",
)
_mod = _ilu.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
_mod.purge_shadowing_editable_finders(_LIB)
import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient

from noctusai_lib.testing import (  # noqa: F401 — re-exported for test imports
    MockSupabaseResponse,
    MockSelectBuilder,
    MockFilterBuilder,
    MockQueryBuilder,
    MockRequestBuilder,
    MockSupabaseClient,
    MockUser,
    MockUserResponse,
    AuthClient,
    bind_consent_module_to_mock,
)
from noctusai_lib.testing.fixtures import reset_rate_limiter  # noqa: F401

# 🔴 HAND-MAINTAINED — not derived from the migration files. `noctusai_lib.
# testing.mocks.ConditionalPresenceManifest` closes the gap
# `CheckManifest` (also hand-maintained, and unused fleet-wide before this)
# cannot express: a `_por_origem`-shaped CHECK, where a discriminant column
# (`origem`) decides whether OTHER columns must be NULL or NOT NULL, is
# cross-column — `CheckManifest`'s shape is "this column's value is one of
# these", a single column in isolation. This entry mirrors migrations
# 120 + 134's `atendimento_contrato_versoes_docx_por_origem` CHECK exactly
# (three branches, one per `origem`): `docx_storage_path`/
# `docx_tamanho_bytes` are required for 'gerado', forbidden for 'upload'
# and 'assinado'. Add a sibling entry here — never weaken the SQL — the
# next time a real per-origem CHECK ships without one; a mock that doesn't
# know about a CHECK constraint is a mock the CHECK cannot fail in, which is
# exactly how `contratos_service.nova_versao_gerada`'s insert-then-update
# shipped green while failing 500 in production on every real call
# (2026-09-22).
_ATENDIMENTO_CONTRATO_VERSOES_PRESENCE_MANIFEST = {
    "atendimento_contrato_versoes": [
        ("origem", "gerado", {"docx_storage_path": True, "docx_tamanho_bytes": True}),
        ("origem", "upload", {"docx_storage_path": False, "docx_tamanho_bytes": False}),
        ("origem", "assinado", {"docx_storage_path": False, "docx_tamanho_bytes": False}),
    ],
    # Migration 192's `atendimento_negociacao_parcelas_valor_fgts_check`: the
    # FGTS portion exists only on the financing parcela, so every OTHER tipo
    # forbids `valor_fgts` (financiamento leaves it optional, no entry).
    "atendimento_negociacao_parcelas": [
        (
            "tipo", tipo, {"valor_fgts": False},
        )
        for tipo in ("sinal", "intermediaria", "fgts", "saldo", "direta", "permuta")
    ],
    # Migration 210's `mc_brand_kits_primary_has_marca`: a primary kit must
    # belong to a marca (the org's identity). The `NOT is_template` half is a
    # value rule, not presence — the template already forbids a marca (204).
    "mc_brand_kits": [
        ("is_primary", True, {"marca_id": True}),
    ],
    # Migration 218's `campanha_veiculacoes_nivel_valido`: a Meta veiculação
    # names WHICH object `ref_codigo` is (nivel required); every other canal
    # has no levels (nivel NULL).
    "campanha_veiculacoes": [
        ("canal", "meta_ads", {"nivel": True}),
        *(
            ("canal", canal, {"nivel": False})
            for canal in ("email", "organico", "youtube", "portal")
        ),
    ],
    # Migration 229's `cs_biblioteca_referencias_modo_alvo`: a Minha Biblioteca
    # reference targets exactly one thing -- a profile (modo='perfil') XOR one
    # viral (modo='video'); the other target column must be NULL.
    "cs_biblioteca_referencias": [
        ("modo", "perfil", {"perfil_id": True, "viral_id": False}),
        ("modo", "video", {"viral_id": True, "perfil_id": False}),
    ],
}


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_call(item):
    """Re-applies the reset right before each test BODY. Function-scoped fixtures
    that build the app (``create_product_app``) re-run ``configure_credentials``
    after the autouse fixture below, so a fixture alone is not enough."""
    from noctusai_lib.config import credentials as seed_credentials

    seed_credentials._reset_for_testing()


@pytest.fixture(autouse=True)
def _hermetic_credential_tiers():
    """Tests never read the live ``platform_settings`` / ``org_settings`` tiers.

    ``create_product_app`` wires ``configure_credentials`` with whatever
    ``.env`` holds. CI has no ``.env``, so there the DB tiers simply miss. A
    developer or predeploy worktree symlinks the real ``.env``, so a bare
    ``resolve_credential`` then read PRODUCTION rows. On 2026-10-10 that made
    the transcription kill-switch tests fail as soon as prod's
    ``transcricao_habilitada`` was switched on. The seed's own reset hook
    drops the configured client, so every test sees CI's shape: tiers 1-2
    miss and the env tier answers. A test that needs a DB tier injects a
    resolver or calls ``configure_credentials`` itself.
    """
    from noctusai_lib.config import credentials as seed_credentials

    seed_credentials._reset_for_testing()
    yield
    seed_credentials._reset_for_testing()


@pytest.fixture(autouse=True)
def _reset_core_client_seams():
    """`julia_world.World` points the org-membership (handoffs) and notification-recipient seams at ITS core client;
    a test must never inherit the previous test's."""
    yield
    from app.modules.atendimento_blocos import handoffs
    from app.services import julia_notificacoes_service

    handoffs.registrar_core_provider(None)
    julia_notificacoes_service.registrar_core_provider(None)


@pytest.fixture(autouse=True)
def _reset_echo_window():
    """The Julia echo window (`julia.envio_em_curso`) is process-local; a send made by one test must not read as "Julia just
    sent here" in the next (it would swallow that test's takeover)."""
    from app.services import julia_agente_service as julia

    julia.reiniciar_janela_de_eco()
    yield
    julia.reiniciar_janela_de_eco()


@pytest.fixture(autouse=True)
def _simulate_product_rpcs(monkeypatch):
    """`MockSupabaseClient.rpc` cannot execute SQL; route the product RPCs the
    services call to their contract fakes (`tests/support/rpc_fakes.py`, each
    pinned against its migration by a `test_migration_<NNN>_*` file), every
    other name to the mock's own behaviour. Migrations 185 (CPF lookup) and
    195 (atomic parcela reorder), 224 (cs_brain_append), 225 (reservar_transcricao), 229 (reservar_transcricao_biblioteca),
    361 (cs_limite_geracao_definir), 434 (empresa sócios), 436 (imóvel owners)."""
    from tests.support import rpc_fakes

    fakes = {
        "clientes_por_cpf": rpc_fakes.clientes_por_cpf,
        "reordenar_negociacao_parcelas": rpc_fakes.reordenar_negociacao_parcelas,
        "cs_brain_append": rpc_fakes.cs_brain_append,
        "reservar_transcricao": rpc_fakes.reservar_transcricao,
        "reservar_transcricao_biblioteca": rpc_fakes.reservar_transcricao_biblioteca,
        "cs_limite_geracao_definir": rpc_fakes.cs_limite_geracao_definir,
        "empresa_socio_registrar": rpc_fakes.empresa_socio_registrar,
        "empresa_socio_desvincular": rpc_fakes.empresa_socio_desvincular,
        "imovel_proprietario_vincular": rpc_fakes.imovel_proprietario_vincular,
        "imovel_proprietario_desvincular": rpc_fakes.imovel_proprietario_desvincular,
    }
    original = MockSupabaseClient.rpc

    def rpc(self, name, params=None):
        fake = fakes.get(name)
        if fake is not None:
            return fake(self, params or {})
        return original(self, name, params)

    # The patched thing is the TEST DOUBLE, which cannot execute SQL: this
    # installs the contract fakes of the product's SQL functions on it (pinned
    # by their migration tests); no product logic is neutered. Seed follow-up:
    # a public `register_rpc_simulator` on the mock would make this a registration.
    monkeypatch.setattr(MockSupabaseClient, "rpc", rpc)  # self-patch-ok: test double cannot run SQL; contract fakes of migrations 185/195/224/225/434/436


def pytest_configure(config):
    config.addinivalue_line("markers", "realdb: tests that require a live Supabase instance")


# NOTE: the former `settings_override` fixture (raw setattr on the
# `app.config.settings` singleton) was removed by
# `social-wiring-settings-di-rewrite` P4. Production now reads config via
# the `Depends(get_settings)` DI seam, so tests override through
# `override_settings` below (`app.dependency_overrides`) — no singleton
# mutation, honest DI. Per KB § PATTERNS/di-test-seam.md (Class-A).


@pytest.fixture
def override_settings():
    """Production DI-seam settings override (`app.dependency_overrides`).

    The honest replacement for ``settings_override`` / raw
    ``monkeypatch.setattr(settings, "X", ...)``: routers depend on
    ``Depends(get_settings)`` (``app.dependencies.get_settings``); this
    fixture installs an ``app.dependency_overrides[get_settings]`` that
    returns a ``model_copy``-updated settings object, then tears the
    override down automatically. No production singleton mutation, no
    self-monkeypatch — per ``KB § PATTERNS/di-test-seam.md`` (Class-A,
    Pydantic-settings-via-Depends).

    Usage::

        def test_x(client, override_settings):
            override_settings(encryption_key="", youtube_client_id="cid")
            ...

    Multiple calls in one test are additive (later override wins). The
    ``client`` fixture must be requested too (it builds + binds the app).
    """
    from app.config import settings as _settings
    from app.dependencies import get_settings
    from app.main import app

    _overrides: dict = {}
    _prev = app.dependency_overrides.get(get_settings)

    def _apply(**overrides):
        _overrides.update(overrides)
        stub = _settings.model_copy(update=dict(_overrides))
        app.dependency_overrides[get_settings] = lambda: stub
        return stub

    yield _apply

    # Restore the prior override state (usually absent).
    if _prev is None:
        app.dependency_overrides.pop(get_settings, None)
    else:
        app.dependency_overrides[get_settings] = _prev


@pytest.fixture
def override_upload_service():
    """Inject a fake :class:`UploadService` via the ``get_upload_service``
    DI seam (``app.dependency_overrides``).

    The honest replacement for ``patch.object(UploadService,
    "retry_failed_job", ...)``: the router resolves the service through
    ``Depends(get_upload_service)``; this fixture swaps it for a test
    double and tears the override down automatically. No self-monkeypatch
    of our own service method — per ``KB § PATTERNS/di-test-seam.md``
    (Class-B, service DI).
    """
    from app.main import app
    from app.modules.youtube.routers.upload import get_upload_service

    _prev = app.dependency_overrides.get(get_upload_service)

    def _apply(fake_service):
        app.dependency_overrides[get_upload_service] = lambda: fake_service
        return fake_service

    yield _apply

    if _prev is None:
        app.dependency_overrides.pop(get_upload_service, None)
    else:
        app.dependency_overrides[get_upload_service] = _prev


@pytest.fixture
def client():
    mock_sb = MockSupabaseClient(
        validate_schema_constraints=True,
        presence_manifest=_ATENDIMENTO_CONTRATO_VERSOES_PRESENCE_MANIFEST,
    )
    mock_sb.auth.get_user = MagicMock(return_value=MockUserResponse(
        MockUser(org_id="test-org-123")
    ))

    # Canonical seed-level patch (mirrors products/personal-finance
    # conftest). Class-level patch on DatabaseModule covers every
    # DatabaseModule instance — both app.database._db and the separate
    # instance dependencies.py builds — so we never resolve
    # `app.database._db` at collection time (which broke the older
    # product-level-patch shape the W0.3 scaffold/reference carried).
    with patch("noctusai_seed.database.DatabaseModule.get_client", return_value=mock_sb), \
         patch("noctusai_seed.database.DatabaseModule.get_core_client", return_value=mock_sb), \
         patch("noctusai_seed.database.DatabaseModule.get_admin_client", return_value=mock_sb):

        from app.main import app
        # Per-fixture re-bind of the seed's consent module to THIS test's
        # mock_sb. Idempotent — safe even if no consent features registered.
        # See KB § PATTERNS/testing.md § Consent-guard product conftest pattern.
        bind_consent_module_to_mock(mock_sb)

        tc = TestClient(app)
        yield AuthClient(tc, mock_sb)


@pytest.fixture
def isolate_meta_config_db(monkeypatch):
    """Force ENV-ONLY resolution of Meta app-config by making the
    app-config store unbuildable (the exact degrade precondition
    ``test_app_config_store`` exercises).

    ``resolve_meta_ads_config`` / ``resolve_meta_app_creds`` read the Meta
    System-User token + ad-account + org DB-first (prod reads its config
    from the shared ``app_integration_config``). But UNIT tests that assert
    adapter-SELECTION fallback (system_user → user_oauth → Fake) or
    scheduler org-gating with explicit ``settings`` must NOT read the
    AMBIENT shared DB — whose real config would override the test's intent
    (surfaced once the real token was stored: 12 such tests flipped).

    Apply with ``@pytest.mark.usefixtures("isolate_meta_config_db")`` on the
    class, or ``pytestmark = pytest.mark.usefixtures("isolate_meta_config_db")``
    at module scope. Prod behavior unchanged. self-patch-ok: substitutes the
    store SOURCE to isolate from the real DB; the env-fallback path under
    test is untouched. See feedback_dev_env_deprioritized_verify_prod_via_shared_db.
    """
    from app.config import settings as _default_settings
    from app.services.credential_vault import EncryptionNotConfigured

    def _no_ambient_store():
        raise EncryptionNotConfigured("unit test: no ambient DB read")

    monkeypatch.setattr(
        "app.services.app_config_store.build_app_config_store", _no_ambient_store
    )
    # Also clear the ENV-DEFAULT Meta config on the settings singleton:
    # the developer's / CI's root `.env` may carry a real
    # META_SYSTEM_USER_TOKEN (it does in this repo), which resolves via the
    # env-fallback even with the DB isolated — a test asserting the
    # "no connection" path (default_settings, no explicit token) would then
    # get a LIVE adapter. Tests that WANT a token pass an explicit settings
    # object (unaffected) or patch the field themselves AFTER this fixture.
    for _field in ("meta_system_user_token", "meta_ad_account_id", "meta_ads_org_id"):
        # Clears AMBIENT ENVIRONMENT, not our logic. These three fields are
        # populated from the developer's / CI's root `.env`, which in this repo
        # carries a REAL META_SYSTEM_USER_TOKEN; a test asserting the "not
        # connected" path would otherwise resolve a LIVE adapter through the
        # env-fallback. The resolution code under test is untouched — only the
        # environment it reads is neutralised. Tests that need a value pass an
        # explicit settings object through the `cfg` DI seam instead.
        monkeypatch.setattr(  # self-patch-ok: neutralises ambient .env, not our logic
            _default_settings, _field, "", raising=False
        )


@pytest.fixture
def anon_client():
    """A TestClient that sends NO Authorization header.

    The shared `client` fixture wraps the app in `AuthClient`, which attaches
    a bearer token to every request — correct for behaviour tests, useless
    for an auth boundary, because it can never produce a 401. This builds the
    same app with the same DB patches and then simply does not authenticate,
    so the guard is what decides the status code.

    Lives here rather than in one test module: it was written for
    `test_imoveis_router.py`, and `test_campanhas_router.py` needed the
    identical thing (N=2). Every auth-boundary suite needs it, and a copy
    per suite is how one of them quietly drifts into passing.
    → KB § PATTERNS/compliance/auth-boundary-false-green.md
    """
    from unittest.mock import MagicMock, patch

    from fastapi.testclient import TestClient

    mock_sb = MockSupabaseClient(
        validate_schema_constraints=True,
        presence_manifest=_ATENDIMENTO_CONTRATO_VERSOES_PRESENCE_MANIFEST,
    )
    mock_sb.auth.get_user = MagicMock(
        return_value=MockUserResponse(MockUser(org_id="test-org-123"))
    )
    with (
        patch("noctusai_seed.database.DatabaseModule.get_client", return_value=mock_sb),
        patch("noctusai_seed.database.DatabaseModule.get_core_client", return_value=mock_sb),
        patch("noctusai_seed.database.DatabaseModule.get_admin_client", return_value=mock_sb),
    ):
        from app.main import app

        bind_consent_module_to_mock(mock_sb)
        tc = TestClient(app)
        yield tc
        app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def _legacy_enabled_line_policy():
    """Prod sets `WAHA_LINE_POLICIES={"*": send enabled}` for this product (deploy/fleet/docker-compose.prod.yml): the
    tests declare the same process default through the PUBLIC registry. Fail-closed is covered in the seed lib suite."""
    from noctusai_lib.integrations.whatsapp import LinePolicy, clear_line_policies, register_line_policy

    clear_line_policies()
    register_line_policy("*", LinePolicy("enabled", True, True, True))
    yield
    clear_line_policies()


@pytest.fixture
def oauth_states():
    """The seed ``FakeOAuthStateStore`` behind the ``get_oauth_state_store`` DI seam (``app.dependency_overrides``).

    Every SW OAuth start issues a browser-bound, single-use state into it and every callback consumes from it.
    ``oauth_states.issue(org, provider, marca="")`` mints a state the way ``oauth/start`` does and returns
    ``(state, headers)`` -- ``headers`` carries THAT browser's binding cookie, so a test sends exactly what the
    starting browser would (and a request without it is the victim's browser).
    """
    from noctusai_lib.security.oauth import FakeOAuthStateStore

    from app.main import app
    from app.routers._oauth_state import binding_cookie_name, get_oauth_state_store

    store = FakeOAuthStateStore()
    prev = app.dependency_overrides.get(get_oauth_state_store)
    app.dependency_overrides[get_oauth_state_store] = lambda: store

    class _States:
        def __init__(self):
            self.store = store

        @staticmethod
        def cookie(provider: str, nonce: str) -> dict:
            return {"Cookie": f"{binding_cookie_name(provider)}={nonce}"}

        @staticmethod
        def nonce_from(resp, provider: str) -> str:
            """The binding nonce an `oauth/start` response handed the browser (its Set-Cookie)."""
            name = binding_cookie_name(provider)
            for header in resp.headers.get_list("set-cookie"):
                if header.startswith(f"{name}="):
                    return header.split(";", 1)[0].split("=", 1)[1]
            raise AssertionError(f"no {name} cookie on the start response")

        def issue(self, org_id, provider: str, marca_id: str = "", user_id: str = "test-user"):
            issued = store.issue(
                provider=provider, org_id=str(org_id), user_id=user_id, redirect_uri="https://sw.test/cb",
                code_verifier="", context=marca_id or "",
            )
            return issued.state, self.cookie(provider, issued.browser_nonce)

    yield _States()
    if prev is None:
        app.dependency_overrides.pop(get_oauth_state_store, None)
    else:
        app.dependency_overrides[get_oauth_state_store] = prev
