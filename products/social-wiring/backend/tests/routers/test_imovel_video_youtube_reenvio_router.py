"""`POST /api/imoveis/videos-youtube/reenviar-vista`: resend to Vista a field video whose send never landed (the MCP tool's route).

Tier PLATFORM: strict `== 401` without a credential, 403 for an org owner who is not a platform admin or for a key without the
platform scope. Dry run by default (zero writes, zero Vista calls); `dry_run=false` sends once (idempotent: the second call says
`ja_enviado`). Seams: the route's own `Depends` (service built on the seed Fakes); nothing of ours is patched."""
from __future__ import annotations

import contextlib
from uuid import UUID, uuid4

import pytest
from noctusai_lib.api.auth.session import PLATFORM_ADMIN_SCOPE, PLATFORM_TOKEN_ISSUER, AuthContext
from noctusai_lib.domain.real_estate import Imovel
from noctusai_lib.integrations.vista import FakeVistaAdapter

from app.services import imovel_video_youtube_service as svc_mod
from tests.routers.test_julia_equipe_protecao import admin, override_settings_factory, platform  # noqa: F401
from tests.support.julia_world import ORG_ID

URL = "/api/imoveis/videos-youtube/reenviar-vista"
V1 = "dQw4w9WgXcQ"
PESSOA = AuthContext(org_id=UUID(ORG_ID), caller_kind="user", user_id=UUID("00000000-0000-4000-8000-0000000000c1"), scopes=[],
                     raw_token="test-token", api_token_id=None)


def _montar(scene, *, ctx=PESSOA):
    from app.dependencies import get_auth_context
    from app.main import app
    from app.routers.imovel_video_youtube_reenvio_router import get_reenvio_service

    sw = scene.w.sw
    sw.set_table_data("imovel_registry", [{"org_id": ORG_ID, "codigo_canonical": "CA0001", "codigo_display": "CA0001"}])
    sw.set_table_data("imovel_historico", [])
    sw.set_table_data("vista_divergencias_config", [{"org_id": ORG_ID, "ativa": True, "vista_escrita_ativa": False}])
    sw.set_table_data("imovel_video_youtube", [{"org_id": ORG_ID, "codigo": "CA0001", "youtube_video_id": V1, "origem": "julia"}])
    fake = FakeVistaAdapter(imoveis={"CA0001": Imovel(codigo="CA0001")})
    fake.set_registro("CA0001", {"VideoDestaque": "", "ObsVenda": "Lote 3"})
    ov = {get_reenvio_service: lambda: svc_mod.build_imovel_video_youtube_service(sw, vista_provider=lambda _org: fake)}
    if ctx is not None:
        ov[get_auth_context] = lambda: ctx
    app.dependency_overrides.update(ov)
    scene.vista = fake
    yield scene
    for k in ov:
        app.dependency_overrides.pop(k, None)


@pytest.fixture
def cena(platform):  # noqa: F811
    yield from _montar(platform)


@pytest.fixture
def cena_real(platform):  # noqa: F811 - the REAL, un-overridden credential chain (the strict-401 case)
    yield from _montar(platform, ctx=None)


@pytest.fixture
def cena_dono(admin):  # noqa: F811
    yield from _montar(admin)


@pytest.fixture
def cena_chave(admin):  # noqa: F811
    yield from _montar(admin, ctx=None)


def _chave(*, scopes=(PLATFORM_ADMIN_SCOPE,), issuer=PLATFORM_TOKEN_ISSUER) -> AuthContext:
    return AuthContext(org_id=UUID(ORG_ID), caller_kind="product", user_id=None, scopes=list(scopes), raw_token="t",
                       api_token_id=uuid4(), issuer=issuer, label="mcp-tools")


@contextlib.contextmanager
def _como(ctx):
    from app.dependencies import get_auth_context
    from app.main import app

    app.dependency_overrides[get_auth_context] = lambda: ctx
    try:
        yield
    finally:
        app.dependency_overrides.pop(get_auth_context, None)


def test_no_session_is_strictly_401(cena_real):
    assert cena_real.tc.post(URL, json={"codigo": "CA0001"}).status_code == 401


def test_an_org_owner_who_is_not_a_platform_admin_is_403(cena_dono):
    assert cena_dono.req("post", URL, {"codigo": "CA0001", "dry_run": False}).status_code == 403
    assert cena_dono.vista.atualizacoes == []


def test_dry_run_is_the_default_and_touches_nothing(cena):
    r = cena.req("post", URL, {"codigo": "ca0001"})
    assert r.status_code == 200
    assert r.json()["data"]["status"] == "enviaria" and r.json()["data"]["codigo"] == "CA0001" and r.json()["data"]["dry_run"] is True
    assert cena.vista.atualizacoes == [] and cena.w.sw.table("imovel_historico").select("*").execute().data == []


def test_a_real_resend_goes_to_vista_once_and_is_idempotent(cena):
    d = cena.req("post", URL, {"codigo": "CA0001", "dry_run": False}).json()["data"]
    assert d["status"] == "enviado" and d["youtube_url"] == svc_mod.url_de(V1) and d["dry_run"] is False
    [(cod, campos)] = cena.vista.atualizacoes
    assert cod == "CA0001" and campos["VideoDestaque"] == svc_mod.url_de(V1)
    assert cena.req("post", URL, {"codigo": "CA0001", "dry_run": False}).json()["data"]["status"] == "ja_enviado"
    assert len(cena.vista.atualizacoes) == 1


def test_an_unknown_codigo_is_404_and_a_bad_body_is_422(cena):
    assert cena.req("post", URL, {"codigo": "ZZ9999", "dry_run": False}).status_code == 404
    assert cena.req("post", URL, {}).status_code == 422
    assert cena.req("post", URL, {"codigo": "CA0001", "dry_run": "talvez"}).status_code == 422


def test_the_platform_key_resends_and_a_key_without_the_scope_is_403(cena_chave):
    with _como(_chave()):
        assert cena_chave.req("post", URL, {"codigo": "CA0001", "dry_run": False}).json()["data"]["status"] == "enviado"
    with _como(_chave(scopes=("imoveis:read",))):
        assert cena_chave.req("post", URL, {"codigo": "CA0001", "dry_run": False}).status_code == 403
