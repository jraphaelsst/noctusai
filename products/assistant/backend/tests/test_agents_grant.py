"""The platform grant that wires an org to `agents` (KB § PATTERNS/backend/platform-grants.md): the receiver sink, the strict
auth boundary of the grant route, and the live reply reading the STORED grant (token + agent key) instead of env.
Fakes only: the seed Fake credential store, FakeAgentsClient, FakeWahaClient. The delivery token is a planted `AuthContext`."""
from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from noctusai_lib.api.auth.session import GRANT_RECEIVE_SCOPE, AuthContext, grant_agent_scope
from noctusai_lib.integrations.agents_channel import FakeAgentsClient, HttpAgentsClient
from noctusai_lib.testing.migrations import migration_sql

from app.auth_context import get_auth_context
from app.live import registro as r
from app.live.wiring import agents_for
from app.services import agents_grant
from app.services.agent_grant_store import FakeAgentGrantStore, SupabaseAgentGrantStore
from tests.live.test_resposta import NUMERO, Ctl, Reg, _build, _msg

ROOT = Path(__file__).resolve().parents[1]
ORG = uuid4()
OTHER_ORG = uuid4()
URL = "/api/platform/grants/agents"
AURL = f"{URL}?agent_key=assistente-pessoal"
BIA_URL = f"{URL}?agent_key=bia"
ASSISTENTE = agents_grant.AGENTE_ASSISTENTE_PESSOAL
BIA = "bia"
SECRET = "noc_" + "ab12cd34" * 8
BODY = {
    "credential": SECRET, "agent_id": str(uuid4()),
    "metadata": {"grant_id": str(uuid4()), "agent_key": "assistente-pessoal", "token_prefix": SECRET[:12],
                 "scopes": ["agents:channel-turn"], "expires_at": None},
}


def _delivery(agent_key=ASSISTENTE, **kw) -> AuthContext:
    """A delivery token as `agents` mints it: receive scope + the scope binding it to ONE agent."""
    scopes = [GRANT_RECEIVE_SCOPE] + ([grant_agent_scope(agent_key)] if agent_key else [])
    base = dict(org_id=ORG, caller_kind="product", user_id=None, scopes=scopes, raw_token="noc_deliver",
                api_token_id=uuid4(), issuer="agents")
    base.update(kw)
    return AuthContext(**base)


@pytest.fixture
def store():
    s = FakeAgentGrantStore()
    agents_grant.configure_grant_store(lambda: s)
    yield s
    agents_grant.configure_grant_store(None)


@pytest.fixture
def http(store):
    from app.main import app

    yield TestClient(app), app
    app.dependency_overrides.pop(get_auth_context, None)


def _as(app, ctx):
    app.dependency_overrides[get_auth_context] = lambda: ctx


def _forbidden(resp) -> str:
    """The machine reason of a 403 through the product app's seed error envelope (`http_exception_handler`)."""
    err = resp.json()["error"]
    assert err["code"] == "FORBIDDEN"
    return err["message"]


# ── the receiver: strict 401 without a valid delivery token, 403 for the wrong caller ─────────────────────────────
class TestBoundary:
    @pytest.mark.parametrize("method", ["put", "delete"])
    def test_no_credential_is_strict_401(self, http, store, method):
        client, _ = http
        kwargs = {"json": BODY} if method == "put" else {}
        assert getattr(client, method)(AURL, **kwargs).status_code == 401
        assert store.agent_keys(str(ORG)) == []

    @pytest.mark.parametrize("bearer", ["not-a-token", "eyJhbGciOiJIUzI1NiJ9.e30.sig", "noc_" + "0" * 64])
    def test_an_unknown_or_jwt_bearer_is_strict_401(self, http, store, bearer, monkeypatch):
        client, _ = http
        # an unknown `noc_` token reaches the resolver: make it answer "no such token" (no DB in unit tests)
        from app import auth_context

        class _Nobody:
            async def resolve(self, _secret):
                return None

        monkeypatch.setattr(auth_context, "_resolver", _Nobody())
        assert client.put(AURL, json=BODY, headers={"Authorization": f"Bearer {bearer}"}).status_code == 401
        assert store.agent_keys(str(ORG)) == []

    @pytest.mark.parametrize("ctx,code", [
        (_delivery(scopes=["agents:channel-turn"]), "scope_missing"),
        (_delivery(issuer="social-wiring"), "issuer_not_allowed"),
        (_delivery(caller_kind="user", user_id=uuid4()), "product_required"),
    ])
    def test_wrong_token_is_403_and_stores_nothing(self, http, store, ctx, code):
        client, app = http
        _as(app, ctx)
        for resp in (client.put(AURL, json=BODY), client.delete(AURL)):
            assert resp.status_code == 403 and code in resp.text
        assert store.agent_keys(str(ORG)) == []

    def test_another_issuer_in_the_path_is_403(self, http, store):
        client, app = http
        _as(app, _delivery())
        assert client.put("/api/platform/grants/social-wiring?agent_key=assistente-pessoal", json=BODY).status_code == 403

    def test_a_body_org_id_is_422_the_org_comes_from_the_token(self, http, store):
        client, app = http
        _as(app, _delivery())
        resp = client.put(AURL, json={**BODY, "org_id": str(OTHER_ORG)})
        assert resp.status_code == 422 and SECRET not in resp.text
        assert store.agent_keys(str(OTHER_ORG)) == [] and store.agent_keys(str(ORG)) == []


# ── the sink: accept, replace, revoke ──────────────────────────────────────────────────────────────────────────
class TestSink:
    def test_put_stores_the_credential_for_the_token_org_with_its_metadata(self, http, store, caplog):
        client, app = http
        _as(app, _delivery())
        caplog.set_level(logging.DEBUG)
        resp = client.put(AURL, json=BODY)
        assert resp.status_code == 204 and resp.content == b""
        row = store.get(str(ORG), ASSISTENTE)
        assert row.tokens == {"value": SECRET}
        assert row.metadata["agent_key"] == "assistente-pessoal" and row.metadata["token_prefix"] == SECRET[:12]
        assert row.metadata["agent_id"] == BODY["agent_id"] and row.metadata["grant_id"] == BODY["metadata"]["grant_id"]
        assert SECRET not in json.dumps(row.metadata)  # the secret never rides in the plaintext metadata
        assert store.agent_keys(str(OTHER_ORG)) == []
        assert SECRET not in caplog.text and SECRET not in resp.text

    def test_a_regrant_replaces_the_credential(self, http, store):
        client, app = http
        _as(app, _delivery())
        client.put(AURL, json=BODY)
        new = "noc_" + "ef56" * 16
        assert client.put(AURL, json={**BODY, "credential": new}).status_code == 204
        assert store.get(str(ORG), ASSISTENTE).tokens == {"value": new}

    def test_delete_drops_it_and_is_idempotent(self, http, store):
        client, app = http
        _as(app, _delivery())
        client.put(AURL, json=BODY)
        assert client.delete(AURL).status_code == 204
        assert store.get(str(ORG), ASSISTENTE) is None
        assert client.delete(AURL).status_code == 204

    def test_a_store_failure_is_a_500_that_leaks_nothing(self, http, caplog):
        client, app = http

        class _Boom:
            def put(self, *a, **k):
                raise RuntimeError(f"db down {SECRET}")

        agents_grant.configure_grant_store(lambda: _Boom())
        try:
            _as(app, _delivery())
            resp = client.put(AURL, json=BODY)
        finally:
            agents_grant.configure_grant_store(None)
        assert resp.status_code == 500 and SECRET not in resp.text

    def test_the_real_store_is_the_fernet_store_on_agent_grants_keyed_per_agent(self, monkeypatch):
        from cryptography.fernet import Fernet

        monkeypatch.setattr(agents_grant.settings, "encryption_key", Fernet.generate_key().decode())
        monkeypatch.setattr("app.dependencies.get_admin_client", lambda: object())
        real = agents_grant._store()
        assert isinstance(real, SupabaseAgentGrantStore) and real._table == "agent_grants"

    def test_without_an_encryption_key_nothing_is_stored_in_plaintext(self, monkeypatch):
        from noctusai_lib.security.api_keys import EncryptionNotConfigured

        monkeypatch.setattr(agents_grant.settings, "encryption_key", "")
        with pytest.raises(EncryptionNotConfigured):
            agents_grant._store()


# ── what the live reply resolves from the grant ───────────────────────────────────────────────────────────────────
def _put(store, org=ORG, *, token=SECRET, agent_key=ASSISTENTE, expires_at=None):
    store.put(str(org), agent_key, {"value": token}, metadata={"agent_key": agent_key, "expires_at": expires_at})


class TestAcesso:
    @pytest.fixture(autouse=True)
    def _url(self, monkeypatch):
        monkeypatch.setenv("PRODUCT_URL_AGENTS", "https://agents.internal/")

    def test_a_live_grant_gives_a_real_client_with_the_stored_token_and_the_granted_agent(self, store):
        _put(store)
        acesso = agents_grant.acesso_do_org(ORG, ASSISTENTE)
        assert acesso.agent_key == "assistente-pessoal" and isinstance(acesso.client, HttpAgentsClient)
        assert acesso.client._token == SECRET and str(acesso.client._base_url).rstrip("/") == "https://agents.internal"

    def test_one_orgs_grant_never_answers_for_another(self, store):
        _put(store)
        assert agents_grant.acesso_do_org(OTHER_ORG, ASSISTENTE) is None

    @pytest.mark.parametrize("kw", [{"token": ""}, {"expires_at": "2020-01-01T00:00:00+00:00"},
                                    {"expires_at": "not-a-date"}])
    def test_an_unusable_grant_is_no_access(self, store, kw):
        _put(store, **kw)
        assert agents_grant.acesso_do_org(ORG, ASSISTENTE) is None

    def test_no_agents_url_is_no_access_never_a_fake(self, store, monkeypatch):
        monkeypatch.delenv("PRODUCT_URL_AGENTS")
        monkeypatch.delenv("PRODUCT_URL_PATTERN", raising=False)
        _put(store)
        assert agents_grant.acesso_do_org(ORG, ASSISTENTE) is None

    def test_an_unreadable_store_raises_it_is_not_no_grant(self):
        class _Boom:
            def get(self, *a):
                raise RuntimeError("decrypt")

        with pytest.raises(RuntimeError):
            agents_grant.acesso_do_org(ORG, ASSISTENTE, store=_Boom())


# ── the live reply uses the STORED grant ──────────────────────────────────────────────────────────────────────────
class TestLiveReplyUsesTheGrant:
    @pytest.fixture(autouse=True)
    def _url(self, monkeypatch):
        monkeypatch.setenv("PRODUCT_URL_AGENTS", "https://agents.internal")

    def _run(self, rep, msg):
        return asyncio.run(rep.responder(ORG, uuid4(), msg))

    def test_the_turn_carries_the_pinned_agent_key_and_is_sent_with_the_granted_token(self, store, monkeypatch, caplog):
        _put(store)
        made = []
        fake = Ctl(lista=[])

        def _make(*, token, base_url, allow_fake):
            made.append((token, base_url, allow_fake))
            return fake

        monkeypatch.setattr(agents_grant, "make_agents_client", _make)
        caplog.set_level(logging.DEBUG)
        rep, waha, reg = _build(None, agents_for=agents_for)
        assert self._run(rep, _msg()) == r.ENVIADA
        assert made == [(SECRET, "https://agents.internal", False)]  # allow_fake=False: never a scripted fake
        assert [t.agent_key for t in fake.turns] == [ASSISTENTE]
        assert fake.ctl_calls == 1 and len(waha.sent_messages) == 1
        assert SECRET not in caplog.text and SECRET not in json.dumps(reg.eventos, default=str)

    def test_an_org_without_a_grant_is_answered_by_nobody_one_declared_event(self, store, caplog):
        caplog.set_level(logging.DEBUG)
        rep, waha, reg = _build(None, agents_for=agents_for)
        assert self._run(rep, _msg()) == r.ERRO_TURNO
        assert waha.sent_messages == []
        assert [(e["desfecho"], e["motivo"]) for e in reg.eventos] == [(r.ERRO_TURNO, "sem_grant_agents")]

    def test_a_revoked_grant_stops_the_reply_at_once(self, store, monkeypatch):
        _put(store)
        monkeypatch.setattr(agents_grant, "make_agents_client", lambda **_: Ctl(lista=[]))
        rep, waha, reg = _build(None, agents_for=agents_for)
        assert self._run(rep, _msg()) == r.ENVIADA
        agents_grant.on_revoke(SimpleNamespace(org_id=ORG, issuer="agents", agent_key=ASSISTENTE))
        assert self._run(rep, _msg()) == r.ERRO_TURNO and len(waha.sent_messages) == 1
        assert reg.eventos[-1]["motivo"] == "sem_grant_agents"

    def test_an_unreadable_grant_is_an_error_event_not_a_silent_skip(self, monkeypatch):
        class _Boom:
            def get(self, *a):
                raise RuntimeError(f"decrypt {SECRET}")

        agents_grant.configure_grant_store(lambda: _Boom())
        try:
            rep, waha, reg = _build(None, agents_for=agents_for)
            assert self._run(rep, _msg()) == r.ERRO_TURNO
        finally:
            agents_grant.configure_grant_store(None)
        assert waha.sent_messages == [] and reg.eventos[-1]["motivo"].startswith("grant_ilegivel")
        assert SECRET not in json.dumps(reg.eventos, default=str)

    def test_the_owner_message_forwarder_needs_a_live_grant(self, store, monkeypatch, caplog):
        from app.services.humano_para_agente import build_human_forwarder

        class _Spy(FakeAgentsClient):
            called = False

            async def buscar_thread(self, **kw):
                _Spy.called = True
                return None

        monkeypatch.setattr(agents_grant, "make_agents_client", lambda **_: _Spy())
        fwd = build_human_forwarder(agents_for=agents_for, owner_user_id=lambda *_: "u1", identity_key=lambda: "k", enabled=lambda: True)
        msg = _msg(from_me=True)
        asyncio.run(fwd(ORG, uuid4(), SimpleNamespace(), msg))
        assert _Spy.called is False  # no grant: nothing is sent to agents
        _put(store)
        asyncio.run(fwd(ORG, uuid4(), SimpleNamespace(), msg))
        assert _Spy.called is True


# ── per-agent grants: a second agent never touches the WhatsApp assistant's grant ─────────────────────────────────
BIA_SECRET = "noc_" + "99ff" * 16
BIA_BODY = {**BODY, "credential": BIA_SECRET, "agent_id": str(uuid4()),
            "metadata": {**BODY["metadata"], "agent_key": BIA, "grant_id": str(uuid4())}}


class TestPerAgentGrants:
    @pytest.fixture(autouse=True)
    def _url(self, monkeypatch):
        monkeypatch.setenv("PRODUCT_URL_AGENTS", "https://agents.internal")

    def _both(self, http):
        client, app = http
        _as(app, _delivery(ASSISTENTE))
        assert client.put(AURL, json=BODY).status_code == 204
        _as(app, _delivery(BIA))
        assert client.put(BIA_URL, json=BIA_BODY).status_code == 204
        return client, app

    def test_granting_bia_leaves_the_whatsapp_assistant_row_unchanged(self, http, store):
        client, app = http
        _as(app, _delivery(ASSISTENTE))
        client.put(AURL, json=BODY)
        before = store.get(str(ORG), ASSISTENTE)
        _as(app, _delivery(BIA))
        assert client.put(BIA_URL, json=BIA_BODY).status_code == 204
        assert store.get(str(ORG), ASSISTENTE) == before  # same token, same metadata, untouched
        assert store.get(str(ORG), ASSISTENTE).tokens == {"value": SECRET}
        assert store.get(str(ORG), BIA).tokens == {"value": BIA_SECRET}
        assert store.agent_keys(str(ORG)) == sorted([ASSISTENTE, BIA])

    def test_revoking_bia_leaves_the_whatsapp_assistant_row_unchanged(self, http, store):
        client, app = self._both(http)
        before = store.get(str(ORG), ASSISTENTE)
        _as(app, _delivery(BIA))
        assert client.delete(BIA_URL).status_code == 204
        assert store.get(str(ORG), BIA) is None
        assert store.get(str(ORG), ASSISTENTE) == before

    def test_revoking_the_assistant_leaves_bia(self, http, store):
        client, app = self._both(http)
        before = store.get(str(ORG), BIA)
        _as(app, _delivery(ASSISTENTE))
        assert client.delete(AURL).status_code == 204
        assert store.get(str(ORG), ASSISTENTE) is None and store.get(str(ORG), BIA) == before

    def test_a_token_for_one_agent_used_for_the_other_is_strict_403(self, http, store):
        client, app = self._both(http)
        before = (store.get(str(ORG), ASSISTENTE), store.get(str(ORG), BIA))
        _as(app, _delivery(BIA))  # bia's token ...
        put = client.put(AURL, json={**BODY, "credential": "noc_" + "00aa" * 16})  # ... aimed at the assistant's row
        dele = client.delete(AURL)
        assert put.status_code == 403 and dele.status_code == 403
        # the product app renders a string `detail` in the seed error envelope: {"error": {"code", "message"}}
        assert _forbidden(put) == "agent_not_allowed" and _forbidden(dele) == "agent_not_allowed"
        _as(app, _delivery(ASSISTENTE))  # and the other way round
        assert client.put(BIA_URL, json=BIA_BODY).status_code == 403
        assert client.delete(BIA_URL).status_code == 403
        assert (store.get(str(ORG), ASSISTENTE), store.get(str(ORG), BIA)) == before

    def test_a_token_bound_to_no_agent_is_strict_403(self, http, store):
        client, app = http
        _as(app, _delivery(None))
        for resp in (client.put(AURL, json=BODY), client.delete(AURL)):
            assert resp.status_code == 403 and _forbidden(resp) == "agent_scope_missing"
        assert store.agent_keys(str(ORG)) == []

    def test_a_grant_that_names_no_agent_is_strict_422(self, http, store):
        client, app = http
        _as(app, _delivery(ASSISTENTE))
        body = {**BODY, "metadata": {k: v for k, v in BODY["metadata"].items() if k != "agent_key"}}
        assert client.put(URL, json=body).status_code == 422
        assert client.delete(URL).status_code == 422
        assert store.agent_keys(str(ORG)) == []

    def test_an_old_sender_that_only_sets_metadata_agent_key_still_lands_on_its_own_row(self, http, store):
        client, app = http
        _as(app, _delivery(ASSISTENTE))
        assert client.put(URL, json=BODY).status_code == 204  # no ?agent_key, metadata.agent_key == assistente-pessoal
        assert store.get(str(ORG), ASSISTENTE).tokens == {"value": SECRET}

    def test_acesso_do_org_requires_the_agent_key(self, store):
        with pytest.raises(TypeError):
            agents_grant.acesso_do_org(ORG)  # type: ignore[call-arg]

    def test_acesso_do_org_answers_per_agent_never_the_other_agents_grant(self, store):
        _put(store)
        _put(store, token=BIA_SECRET, agent_key=BIA)
        assert agents_grant.acesso_do_org(ORG, ASSISTENTE).client._token == SECRET
        assert agents_grant.acesso_do_org(ORG, BIA).client._token == BIA_SECRET
        assert agents_grant.acesso_do_org(ORG, "outro") is None

    def test_an_org_with_only_bias_grant_is_no_access_for_the_whatsapp_assistant(self, store):
        _put(store, token=BIA_SECRET, agent_key=BIA)
        assert agents_grant.acesso_do_org(ORG, ASSISTENTE) is None

    def test_the_live_path_pins_the_assistant_key_even_when_bia_is_granted(self, store, monkeypatch):
        _put(store)
        _put(store, token=BIA_SECRET, agent_key=BIA)
        made = []

        def _make(*, token, base_url, allow_fake):
            made.append(token)
            return Ctl(lista=[])

        monkeypatch.setattr(agents_grant, "make_agents_client", _make)
        rep, waha, _ = _build(None, agents_for=agents_for)
        assert asyncio.run(rep.responder(ORG, uuid4(), _msg())) == r.ENVIADA
        assert made == [SECRET]  # never bia's token

    def test_with_only_bia_granted_the_whatsapp_line_answers_nobody(self, store):
        _put(store, token=BIA_SECRET, agent_key=BIA)
        rep, waha, reg = _build(None, agents_for=agents_for)
        assert asyncio.run(rep.responder(ORG, uuid4(), _msg())) == r.ERRO_TURNO
        assert waha.sent_messages == [] and reg.eventos[-1]["motivo"] == "sem_grant_agents"

    def test_the_fake_store_upserts_per_agent_and_delete_is_idempotent(self):
        s = FakeAgentGrantStore()
        s.put("o", "a", {"value": "1"}, metadata={})
        s.put("o", "b", {"value": "2"}, metadata={})
        s.put("o", "a", {"value": "3"}, metadata={})
        assert s.get("o", "a").tokens == {"value": "3"} and s.get("o", "b").tokens == {"value": "2"}
        assert s.delete("o", "a") is True and s.delete("o", "a") is False and s.get("o", "b") is not None


class TestSupabaseAgentGrantStore:
    """The real store against a recording client: every call is scoped by (org, provider, agent_key)."""

    @pytest.fixture
    def real(self):
        from cryptography.fernet import Fernet

        calls = []

        class _Q:
            def __init__(self, op):
                self.op, self.payload, self.kw, self.filters = op, None, {}, []

            def select(self, *_):
                return self

            def eq(self, k, v):
                self.filters.append((k, v))
                return self

            def limit(self, *_):
                return self

            def delete(self):
                self.op = "delete"
                return self

            def upsert(self, payload, **kw):
                self.op, self.payload, self.kw = "upsert", payload, kw
                return self

            def execute(self):
                calls.append((self.op, self.payload, self.kw, tuple(self.filters)))
                return SimpleNamespace(data=[])

        class _Client:
            def table(self, name):
                return _Q("select")

        return SupabaseAgentGrantStore(_Client(), Fernet.generate_key(), table="agent_grants"), calls

    def test_put_upserts_on_the_per_agent_key_and_writes_the_agent_key_column(self, real):
        store, calls = real
        store.put("o1", BIA, {"value": BIA_SECRET}, metadata={"agent_key": BIA})
        op, payload, kw, _ = [c for c in calls if c[0] == "upsert"][0]
        assert kw == {"on_conflict": "org_id,provider,agent_key"}
        assert (payload["org_id"], payload["provider"], payload["agent_key"]) == ("o1", "agents", BIA)
        assert BIA_SECRET not in json.dumps(payload)  # encrypted at rest

    def test_get_and_delete_filter_by_agent_key(self, real):
        store, calls = real
        store.get("o1", BIA)
        store.delete("o1", BIA)
        assert len(calls) == 2
        for _op, _payload, _kw, f in calls:
            assert ("agent_key", BIA) in f and ("provider", "agents") in f and ("org_id", "o1") in f


# ── the migration ─────────────────────────────────────────────────────────────────────────────────────────────────
def test_migration_023_is_service_role_only_encrypted_and_has_append_only_events():
    sql = migration_sql(ROOT, "agents_grant")
    for table in ("api_tokens", "agent_grants", "agent_grants_eventos"):
        assert f"COMMENT ON TABLE assistant.{table} IS 'tier:service';" in sql
        assert f"ALTER TABLE assistant.{table} ENABLE ROW LEVEL SECURITY;" in sql
        assert f"REVOKE ALL ON assistant.{table} FROM PUBLIC, anon, authenticated;" in sql
    assert "TO authenticated" not in sql
    assert "encrypted_tokens text NOT NULL" in sql and "provider = 'agents'" in sql
    assert "'concedido', 'rotacionado', 'revogado'" in sql
    assert "guard_agent_grants_eventos_append_only" in sql and "AFTER INSERT OR UPDATE OR DELETE ON assistant.agent_grants" in sql
    assert "expires_at          timestamptz," in sql  # a grant token may have no expiry


def test_the_agents_credential_is_not_env_config():
    from app.config import SeedSettings

    for gone in ("assistant_agents_token", "assistant_agent_key", "assistant_agents_base_url"):
        assert gone not in SeedSettings.model_fields


def test_migration_026_adds_the_agent_key_expand_only():
    sql = migration_sql(ROOT, "agent_grants_per_agent")
    assert "ADD COLUMN IF NOT EXISTS agent_key text" in sql
    assert "metadata ->> 'agent_key'" in sql and "RAISE EXCEPTION" in sql      # backfill refuses a row it cannot key
    assert "UNIQUE INDEX IF NOT EXISTS" in sql and "(org_id, provider, agent_key)" in sql
    assert "agente_alterado" in sql and "agent_key_anterior" in sql             # an agent change is its own event
    # expand only: the old primary key and the nullable column stay for the previous image (contract = a later deploy)
    assert "DROP CONSTRAINT" not in sql.replace("DROP CONSTRAINT IF EXISTS agent_grants_eventos_event_type_check", "")
    assert "SET NOT NULL" not in sql
