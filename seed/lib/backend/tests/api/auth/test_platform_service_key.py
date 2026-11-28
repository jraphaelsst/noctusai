"""Platform service key — a ``noc_`` product token issued by ``noctus-platform`` with the
``platform:admin`` scope, accepted by ``require_platform_admin(service_scope=...)``.

Real ``make_get_auth_context`` + ``TestClient``; exact status codes (strict ``== 401`` for a
credential that does not resolve, ``== 403`` for a valid credential that is not allowed here).
No monkey-patching: the Fake resolver / session store / core client are DI seams.
"""

from __future__ import annotations

import asyncio
import logging
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from noctusai_lib.api.auth.platform import (
    require_platform_admin,
    require_platform_service_token,
    service_actor,
)
from noctusai_lib.api.auth.session import (
    PLATFORM_ADMIN_SCOPE,
    PLATFORM_TOKEN_ISSUER,
    AuthContext,
    FakeApiTokenResolver,
    FakeSessionStore,
    make_get_auth_context,
)
from noctusai_lib.testing import MockSupabaseClient

ORG = UUID("00000000-0000-4000-8000-0000000000aa")
SECRET = "noc_" + "a" * 64


class _Core:
    def __init__(self, rows):
        self._sb = MockSupabaseClient(rows, validate_schema=False, schema="public")

    def from_(self, name):
        return self._sb.from_(name)


def _app(*, service_scope, admin_id=None):
    store = FakeSessionStore()
    resolver = FakeApiTokenResolver()
    get_auth_context = make_get_auth_context(session_store=store, api_token_resolver=resolver)
    rows = [{"id": str(admin_id), "role": "admin", "org_role": "member", "org_id": str(ORG)}] if admin_id else []
    core = _Core(rows)
    guard = require_platform_admin(
        get_auth_context=get_auth_context, get_core_client=lambda: core, service_scope=service_scope,
    )
    app = FastAPI()

    @app.get("/p")
    async def _route(ctx: AuthContext = Depends(guard)):
        return {"caller_kind": ctx.caller_kind, "actor": service_actor(ctx)}

    return TestClient(app), resolver, store


def _bearer(secret=SECRET):
    return {"Authorization": f"Bearer {secret}"}


class TestServiceKeyOnAnOptedInRoute:
    def test_valid_platform_key_passes_and_is_attributable(self):
        client, resolver, _ = _app(service_scope=PLATFORM_ADMIN_SCOPE)
        resolver.register(SECRET, org_id=ORG, scopes=[PLATFORM_ADMIN_SCOPE], issuer=PLATFORM_TOKEN_ISSUER,
                          label="mcp-tools")
        resp = client.get("/p", headers=_bearer())
        assert resp.status_code == 200
        assert resp.json() == {"caller_kind": "product", "actor": "service:mcp-tools"}

    def test_unknown_secret_is_401(self):
        client, _, _ = _app(service_scope=PLATFORM_ADMIN_SCOPE)
        assert client.get("/p", headers=_bearer("noc_" + "b" * 64)).status_code == 401

    def test_revoked_key_is_401(self):
        client, resolver, _ = _app(service_scope=PLATFORM_ADMIN_SCOPE)
        resolver.register(SECRET, org_id=ORG, scopes=[PLATFORM_ADMIN_SCOPE], issuer=PLATFORM_TOKEN_ISSUER)
        resolver.revoke(SECRET)
        assert client.get("/p", headers=_bearer()).status_code == 401

    def test_key_without_the_scope_is_403_scope_missing(self):
        client, resolver, _ = _app(service_scope=PLATFORM_ADMIN_SCOPE)
        resolver.register(SECRET, org_id=ORG, scopes=["imoveis:read"], issuer=PLATFORM_TOKEN_ISSUER)
        resp = client.get("/p", headers=_bearer())
        assert resp.status_code == 403
        assert resp.json()["detail"]["code"] == "scope_missing"

    def test_org_minted_token_with_the_scope_is_403_issuer_not_allowed(self):
        """The HTTP mint route never sets an issuer: right scope, wrong minter -> refused."""
        client, resolver, _ = _app(service_scope=PLATFORM_ADMIN_SCOPE)
        resolver.register(SECRET, org_id=ORG, scopes=[PLATFORM_ADMIN_SCOPE], issuer=None)
        resp = client.get("/p", headers=_bearer())
        assert resp.status_code == 403
        assert resp.json()["detail"]["code"] == "issuer_not_allowed"

    def test_a_key_issued_by_another_control_plane_is_403(self):
        client, resolver, _ = _app(service_scope=PLATFORM_ADMIN_SCOPE)
        resolver.register(SECRET, org_id=ORG, scopes=[PLATFORM_ADMIN_SCOPE], issuer="agents")
        assert client.get("/p", headers=_bearer()).status_code == 403

    def test_the_secret_never_reaches_the_logs(self, caplog):
        client, resolver, _ = _app(service_scope=PLATFORM_ADMIN_SCOPE)
        resolver.register(SECRET, org_id=ORG, scopes=["x"], issuer=PLATFORM_TOKEN_ISSUER)
        with caplog.at_level(logging.DEBUG):
            client.get("/p", headers=_bearer())
            client.get("/p", headers=_bearer("noc_" + "c" * 64))
        assert SECRET not in caplog.text and "c" * 64 not in caplog.text


class TestUserPathUnchanged:
    def test_platform_admin_user_still_passes(self):
        admin = uuid4()
        client, _, store = _app(service_scope=PLATFORM_ADMIN_SCOPE, admin_id=admin)
        sid = asyncio.new_event_loop().run_until_complete(
            store.create(user_id=admin, org_id=ORG, supabase_refresh_token="rt", ttl_seconds=60))
        resp = client.get("/p", cookies={"nai_session": sid})
        assert resp.status_code == 200 and resp.json() == {"caller_kind": "user", "actor": None}

    def test_non_admin_user_is_403(self):
        client, _, store = _app(service_scope=PLATFORM_ADMIN_SCOPE)
        sid = asyncio.new_event_loop().run_until_complete(
            store.create(user_id=uuid4(), org_id=ORG, supabase_refresh_token="rt", ttl_seconds=60))
        resp = client.get("/p", cookies={"nai_session": sid})
        assert resp.status_code == 403
        assert resp.json()["detail"]["code"] == "platform_admin_required"

    def test_no_credential_is_401(self):
        client, _, _ = _app(service_scope=PLATFORM_ADMIN_SCOPE)
        assert client.get("/p").status_code == 401


class TestDefaultStaysUserOnly:
    def test_platform_key_is_403_when_the_route_did_not_opt_in(self):
        client, resolver, _ = _app(service_scope=None)
        resolver.register(SECRET, org_id=ORG, scopes=[PLATFORM_ADMIN_SCOPE], issuer=PLATFORM_TOKEN_ISSUER)
        resp = client.get("/p", headers=_bearer())
        assert resp.status_code == 403
        assert resp.json()["detail"]["code"] == "platform_admin_required"


class TestHelpers:
    def _ctx(self, **kw):
        base = dict(org_id=ORG, caller_kind="product", user_id=None, scopes=[PLATFORM_ADMIN_SCOPE],
                    raw_token="t", api_token_id=uuid4(), issuer=PLATFORM_TOKEN_ISSUER)
        base.update(kw)
        return AuthContext(**base)

    def test_gate_returns_the_context(self):
        ctx = self._ctx()
        assert require_platform_service_token(ctx) is ctx

    def test_actor_falls_back_to_the_token_id_without_a_label(self):
        ctx = self._ctx()
        assert service_actor(ctx) == f"service:{ctx.api_token_id}"

    def test_actor_is_none_for_a_user(self):
        assert service_actor(self._ctx(caller_kind="user", user_id=uuid4(), api_token_id=None)) is None
