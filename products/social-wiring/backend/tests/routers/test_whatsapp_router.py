"""Tests for whatsapp_router.py — the WAHA webhook receiver.

Slice 4 (whatsapp-realtime-inbox, 2026-08-03) rewrote this router to make
Postgres the read source of truth for the chat inbox. Coverage:

  - HMAC signature verification (the 5-pin webhook_endpoint contract):
    valid → 200, tampered → 401, missing header → 401, unset secret →
    200 + WARNING bypass. Status-code-pinned per
    ``KB § PATTERNS/compliance/auth-boundary-false-green.md``.
  - Event dispatch: message.ack applied to the right row (+ unknown-id
    no-op), message.reaction acknowledged without erroring,
    session.status persisted + published.
  - message/message.any: chat_id populated, the realtime bus receives
    message.new with the exact MessageDTO contract shape.
  - Backfill-adjacent drift-found: the pre-existing contact
    auto-registration bug (``connection.encrypted_api_key`` — a field
    that never existed on ``WhatsAppConnectionRecord``) is exercised
    indirectly (it must no longer raise on every inbound).

MockSupabaseClient's ``upsert()`` does not propagate writes into the
shared row list (documented limitation in ``noctusai_lib/testing/mocks.py``
— "Upsert propagation is deferred to a follow-up project"), so
``WhatsAppChatStore.record_message`` cannot be round-tripped through the
mock. The chat.upsert test below substitutes a small recording fake for
``WhatsAppChatStore`` instead — it verifies THIS router calls the
collaborator with the right arguments, not the peer-owned store's
internals (that belongs in the peer's own test file). See the delivery
footer's ``drift-found:`` for the platform-wide implication.
"""
from __future__ import annotations

import hashlib
import hmac
from typing import Any
from unittest.mock import patch
from uuid import UUID, uuid4

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from noctusai_lib.realtime import FakeRealtimeBus
from noctusai_lib.testing import MockSupabaseClient, bind_consent_module_to_mock

from app.config import settings
from app.services.whatsapp_chat_store import ChatSummary
from app.services.whatsapp_realtime import (
    EVENT_CHAT_UPSERT,
    EVENT_MESSAGE_ACK,
    EVENT_MESSAGE_NEW,
    EVENT_SESSION_STATUS,
)

_ORG_ID = "00000000-0000-4000-8000-0000000000e1"
_USER_ID = "00000000-0000-4000-8000-0000000000e2"
_CONNECTION_ID = "00000000-0000-4000-8000-0000000000e3"
_WEBHOOK_TOKEN = "test-webhook-token-abc"
_AUTHORIZED_SENDER = "+5511999990000"
_CHAT_ID = "5511999990000@c.us"
_TOKEN_URL = f"/api/whatsapp/webhook/{_WEBHOOK_TOKEN}"


def _sig(body: bytes, secret: str) -> str:
    return hmac.new(secret.encode("utf-8"), body, hashlib.sha512).hexdigest()  # WAHA signs sha512 by default


def _message_payload(
    *,
    event: str = "message",
    chat_id: str = _CHAT_ID,
    body: str = "oi",
    msg_id: str = "msg-1",
    from_me: bool = False,
    ack: int | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "id": msg_id,
        "timestamp": 1722700000,
        "from": chat_id,
        "chatId": chat_id,
        "body": body,
        "fromMe": from_me,
    }
    if ack is not None:
        payload["ack"] = ack
    return {"event": event, "session": "default", "payload": payload}


def _session_status_payload(status: str = "WORKING") -> dict[str, Any]:
    return {
        "event": "session.status",
        "session": "default",
        "payload": {"status": status, "statuses": []},
    }


def _reaction_payload() -> dict[str, Any]:
    return {
        "event": "message.reaction",
        "session": "default",
        "payload": {
            "id": "reaction-evt-1",
            "from": _CHAT_ID,
            "fromMe": False,
            "reaction": {"text": "👍", "messageId": "msg-1"},
        },
    }


# ─── Schema-caching client — recurrence N=3 with test_ads_router.py /
# test_ig_insights.py's copy of the same shape (their own delivery
# footers already flagged N=2; this makes it 3 — MUST-formalize
# territory, see the scoped-improvement below). Needed here because the
# plain `client` fixture's `mock_sb.schema(...)` builds a FRESH scoped
# client on every call (verified empirically), so writes from one
# request are invisible to a later request/read without this cache. ────
class _SchemaCachingClient:
    def __init__(self, root: MockSupabaseClient) -> None:
        self._root = root
        self._scoped: dict[str, Any] = {}

    def schema(self, name: str):
        if name not in self._scoped:
            self._scoped[name] = self._root.schema(name)
        return self._scoped[name]

    def __getattr__(self, item):
        return getattr(self._root, item)


@pytest.fixture
def client():
    mock_sb = MockSupabaseClient()
    caching = _SchemaCachingClient(mock_sb)

    with (
        patch("noctusai_seed.database.DatabaseModule.get_client", return_value=mock_sb),
        patch("noctusai_seed.database.DatabaseModule.get_core_client", return_value=mock_sb),
        patch("noctusai_seed.database.DatabaseModule.get_admin_client", return_value=caching),
    ):
        from app.main import app

        bind_consent_module_to_mock(mock_sb)
        tc = TestClient(app)
        yield tc, mock_sb, caching


#: The encryption key this module runs under. Owned here rather than read
#: back from ``settings`` — the tests drive config through the DI seam now,
#: so the singleton is NOT mutated and would still hold the ambient ``""``.
_TEST_ENCRYPTION_KEY = Fernet.generate_key().decode()


@pytest.fixture(autouse=True)
def _webhook_settings(override_settings):
    """Deterministic settings for every test in this module — independent
    of whatever the developer's/CI's root .env carries.

    A valid ``encryption_key`` is required for the token-scoped route's
    ``get_token_webhook_store`` DI seam to resolve at all (an unset key
    → 404, per the router's own config-gap handling); everything else
    steers the message/message.any flow to the cheap
    ``intake.handle_message`` no-reply path so tests don't depend on
    OpenAI/YouTube/CRM credentials.

    Goes through the production ``Depends(get_settings)`` seam via
    conftest's ``override_settings`` — NOT ``monkeypatch.setattr`` on the
    ``app.config.settings`` singleton. Patching our own config is what
    `social-wiring-settings-di-rewrite` drove 43→0 and ratcheted to
    `high`; this module had regressed to 16. Overrides are additive, so a
    test can layer `override_settings(waha_webhook_hmac_secret="sekrit")`
    on top of this baseline. → KB § PATTERNS/backend/di-test-seam.md
    """
    override_settings(
        encryption_key=_TEST_ENCRYPTION_KEY,
        waha_webhook_hmac_secret="",
        openai_api_key="",
    )


@pytest.fixture(autouse=True)
def _hermetic_redis(monkeypatch):
    """Pin every ``redis.from_url`` in this module to ONE in-process fake.

    🔴 Without this the module reaches a REAL Redis at ``settings.redis_url``
    (``redis://noctus-redis:6379/0`` — a docker-internal hostname unreachable
    from the host or CI). It appeared green only because running the FULL suite
    let another module's patching land first; run this file alone and 5 tests
    failed with ``ConnectionError``. Caught by `predeploy_check`, which runs
    the suite differently — a test that passes only in a particular ordering is
    not passing.

    One shared instance so the route's writer and the test's reader observe the
    same keyspace, exactly as a real deployment would.
    """
    import fakeredis

    shared = fakeredis.FakeRedis(decode_responses=True)
    monkeypatch.setattr(
        "redis.Redis.from_url",
        lambda *_a, **_kw: shared,
    )
    yield shared
    shared.flushall()


def _seed_connection(
    db,
    *,
    connection_id: str = _CONNECTION_ID,
    org_id: str = _ORG_ID,
    user_id: str = _USER_ID,
    token: str = _WEBHOOK_TOKEN,
    authorized_numbers: list[str] | None = None,
    bound_chats: list[dict] | None = None,
    auto_reply_enabled: bool = False,
    base_url: str = "https://waha.example.com",
) -> None:
    fernet = Fernet(_TEST_ENCRYPTION_KEY.encode("utf-8"))
    encrypted = fernet.encrypt(b"fake-waha-api-key").decode("ascii")
    db.schema("social_wiring").set_table_data(
        "whatsapp_connections",
        [
            {
                "id": connection_id,
                "org_id": org_id,
                "user_id": user_id,
                "label": "Test line",
                "base_url": base_url,
                "session_name": "default",
                "encrypted_api_key": encrypted,
                "webhook_url": None,
                "webhook_token": token,
                "auto_reply_enabled": auto_reply_enabled,
                "authorized_numbers": authorized_numbers or [],
                "bound_chats": bound_chats or [],
                "marca_id": None,
                "created_at": "2026-08-01T00:00:00Z",
                "updated_at": "2026-08-01T00:00:00Z",
            }
        ],
    )


def _find_message(db, provider_message_id: str) -> dict[str, Any] | None:
    resp = (
        db.schema("social_wiring")
        .table("conversation_messages")
        .select("*")
        .eq("provider_message_id", provider_message_id)
        .execute()
    )
    rows = resp.data or []
    return rows[0] if rows else None


class _RecordingChatStore:
    """Stand-in for WhatsAppChatStore — see the module docstring for why
    the real store can't round-trip through MockSupabaseClient. Verifies
    whatsapp_router calls ``record_message`` with the right arguments and
    returns a real ``ChatSummary`` so the chat.upsert bus-publish path is
    exercised end-to-end too."""

    calls: list[dict[str, Any]] = []

    def __init__(self, *, admin_supabase, org_id):
        self.org_id = org_id

    def record_message(self, **kwargs):
        _RecordingChatStore.calls.append(kwargs)
        return ChatSummary(
            chat_id=kwargs["chat_id"],
            title=kwargs.get("title") or kwargs["chat_id"],
            last_message_at=kwargs["created_at"],
            last_message_preview=(kwargs.get("body") or "")[:140],
            last_direction=kwargs["direction"],
            unread_count=1,
            last_read_at=None,
            archived=False,
            pinned=False,
        )


@pytest.fixture(autouse=True)
def _reset_recording_chat_store():
    _RecordingChatStore.calls = []
    yield
    _RecordingChatStore.calls = []


# ── Signature verification (the per-connection token route; the legacy global /webhook was deleted) ───────────────────────────

class TestWebhookSignatureVerification:
    def test_valid_signature_returns_200(self, client, monkeypatch, override_settings):
        tc, _mock_sb, _db = client
        _seed_connection(_db)
        override_settings(waha_webhook_hmac_secret="sekrit")
        body = b'{"event":"session.status","session":"default","payload":{"status":"WORKING"}}'
        resp = tc.post(
            _TOKEN_URL,
            content=body,
            headers={
                "X-Webhook-Hmac": _sig(body, "sekrit"),
                "content-type": "application/json",
            },
        )
        assert resp.status_code == 200

    def test_tampered_body_returns_401(self, client, monkeypatch, override_settings):
        tc, _mock_sb, _db = client
        _seed_connection(_db)
        override_settings(waha_webhook_hmac_secret="sekrit")
        signed_body = b'{"event":"session.status","session":"default","payload":{"status":"A"}}'
        sig = _sig(signed_body, "sekrit")
        resp = tc.post(
            _TOKEN_URL,
            content=b'{"event":"session.status","session":"default","payload":{"status":"B"}}',
            headers={"X-Webhook-Hmac": sig, "content-type": "application/json"},
        )
        assert resp.status_code == 401

    def test_missing_signature_header_returns_401(self, client, monkeypatch, override_settings):
        tc, _mock_sb, _db = client
        _seed_connection(_db)
        override_settings(waha_webhook_hmac_secret="sekrit")
        resp = tc.post(
            _TOKEN_URL,
            content=b'{"event":"session.status","session":"default","payload":{}}',
            headers={"content-type": "application/json"},
        )
        assert resp.status_code == 401

    def test_production_with_a_secret_set_refuses_an_unsigned_webhook_strictly(self, client, monkeypatch, override_settings):
        monkeypatch.setenv("APP_ENV", "production")
        tc, _mock_sb, _db = client
        _seed_connection(_db)
        override_settings(waha_webhook_hmac_secret="sekrit")
        resp = tc.post(_TOKEN_URL, content=b'{"event":"session.status","session":"default","payload":{}}',
                       headers={"content-type": "application/json"})
        assert resp.status_code == 401

    def test_production_with_no_secret_still_accepts_but_loudly_once_and_flags_health(self, client, monkeypatch, override_settings, caplog):
        """L2 (2026-11-03): the shared WAHA does not sign yet -- refusing would make Julia and the inbox deaf. Accepted, NEVER silent."""
        import logging

        from app import webhook_hmac

        monkeypatch.setenv("APP_ENV", "production")
        webhook_hmac._resetar_para_testes()
        tc, _mock_sb, _db = client
        _seed_connection(_db)
        override_settings(waha_webhook_hmac_secret="")
        body = b'{"event":"session.status","session":"default","payload":{}}'
        with caplog.at_level(logging.ERROR):
            assert tc.post(_TOKEN_URL, content=body, headers={"content-type": "application/json"}).status_code == 200
            assert tc.post(_TOKEN_URL, content=body, headers={"content-type": "application/json"}).status_code == 200
        assert len([r for r in caplog.records if webhook_hmac.CODIGO in r.getMessage()]) == 1  # once per process
        from app.config import settings as _s

        with pytest.raises(webhook_hmac.WebhookHmacDesativado):
            webhook_hmac.sinalizar_na_saude(_s.model_copy(update={"waha_webhook_hmac_secret": ""}))
        webhook_hmac.sinalizar_na_saude(_s.model_copy(update={"waha_webhook_hmac_secret": "sekrit"}))  # secret set: healthy

    def test_unset_secret_bypasses_with_warning(self, client, monkeypatch, caplog, override_settings):
        import logging

        tc, _mock_sb, _db = client
        _seed_connection(_db)
        override_settings(waha_webhook_hmac_secret="")
        with caplog.at_level(logging.WARNING, logger="noctusai_lib.security.webhook_signatures"):
            resp = tc.post(
                _TOKEN_URL,
                content=b'{"event":"session.status","session":"default","payload":{}}',
                headers={"content-type": "application/json"},
            )
        assert resp.status_code == 200
        assert any(
            "bypass" in r.message.lower() or "unset" in r.message.lower()
            for r in caplog.records
        ), "expected the bypass WARNING in the log"

    def test_invalid_json_after_valid_signature_returns_200(self, client, monkeypatch, override_settings):
        """WAHA must never see a non-200 for a body it sent — even if the
        JSON is malformed post-verification, the router 200-acks and
        drops it (never retried forever)."""
        tc, _mock_sb, _db = client
        _seed_connection(_db)
        override_settings(waha_webhook_hmac_secret="sekrit")
        body = b"not-json{"
        resp = tc.post(
            _TOKEN_URL,
            content=body,
            headers={
                "X-Webhook-Hmac": _sig(body, "sekrit"),
                "content-type": "application/json",
            },
        )
        assert resp.status_code == 200


class TestTokenRouteResolution:
    def test_unknown_token_returns_404(self, client):
        tc, _mock_sb, _db = client
        resp = tc.post(
            "/api/whatsapp/webhook/unknown-token",
            content=b'{"event":"session.status","session":"default","payload":{}}',
            headers={"content-type": "application/json"},
        )
        assert resp.status_code == 404

    def test_known_token_valid_signature_returns_200(self, client, monkeypatch, override_settings):
        tc, _mock_sb, db = client
        _seed_connection(db)
        override_settings(waha_webhook_hmac_secret="sekrit")
        body = b'{"event":"session.status","session":"default","payload":{"status":"WORKING"}}'
        resp = tc.post(
            f"/api/whatsapp/webhook/{_WEBHOOK_TOKEN}",
            content=body,
            headers={
                "X-Webhook-Hmac": _sig(body, "sekrit"),
                "content-type": "application/json",
            },
        )
        assert resp.status_code == 200

    def test_known_token_tampered_body_returns_401(self, client, monkeypatch, override_settings):
        tc, _mock_sb, db = client
        _seed_connection(db)
        override_settings(waha_webhook_hmac_secret="sekrit")
        signed_body = b'{"event":"session.status","session":"default","payload":{"status":"A"}}'
        sig = _sig(signed_body, "sekrit")
        resp = tc.post(
            f"/api/whatsapp/webhook/{_WEBHOOK_TOKEN}",
            content=b'{"event":"session.status","session":"default","payload":{"status":"B"}}',
            headers={"X-Webhook-Hmac": sig, "content-type": "application/json"},
        )
        assert resp.status_code == 401


# ── session.status ──────────────────────────────────────────────────────────

class TestSessionStatus:
    def test_the_legacy_global_route_is_gone(self, client):
        """CONTRACT julia-line B3: the global `/webhook` (no connection, no line) was deleted -- 404/405, never 200, signed or not."""
        tc, _mock_sb, _db = client
        resp = tc.post("/api/whatsapp/webhook", json=_session_status_payload("SCAN_QR_CODE"))
        assert resp.status_code in (404, 405)
        assert tc.post("/api/whatsapp/webhook", json=_reaction_payload()).status_code in (404, 405)

    def test_token_route_persists_and_publishes(self, client, monkeypatch):
        import redis as redis_lib

        tc, _mock_sb, db = client
        _seed_connection(db)
        fake_bus = FakeRealtimeBus()
        monkeypatch.setattr(
            "app.routers.whatsapp_router.get_whatsapp_bus", lambda _url: fake_bus
        )

        resp = tc.post(
            f"/api/whatsapp/webhook/{_WEBHOOK_TOKEN}",
            json=_session_status_payload("WORKING"),
        )
        assert resp.status_code == 200

        r = redis_lib.from_url(settings.redis_url, decode_responses=True)
        key = f"whatsapp:session_status:{_CONNECTION_ID}"
        try:
            assert r.get(key) == "WORKING"
        finally:
            r.delete(key)

        scope = f"wa:conn:{_CONNECTION_ID}"
        events = fake_bus._streams.get(scope, [])
        assert any(e.event == EVENT_SESSION_STATUS for e in events)
        published = next(e for e in events if e.event == EVENT_SESSION_STATUS)
        assert published.payload == {"status": "WORKING", "session": "default"}


class TestLineDownAlert:
    """A dropped line is never silent: one `linha_desconectada` event + one in-app alert per drop (not per WAHA retry)."""

    def _post(self, tc, status):
        return tc.post(f"/api/whatsapp/webhook/{_WEBHOOK_TOKEN}", json=_session_status_payload(status))

    def _seed(self, db, mock_sb, *, julia: bool, alvo: str | None = None):
        _seed_connection(db)
        row = db.schema("social_wiring").table("whatsapp_connections").select("*").execute().data[0]
        row["agente_leads_ativo"] = julia
        row["agente_handoff_notificar_user_id"] = alvo
        db.schema("social_wiring").set_table_data("whatsapp_connections", [row])

    def _alertas(self, mock_sb):
        return [r for r in (mock_sb.table("notifications").select("*").execute().data or []) if (r.get("metadata") or {}).get("tipo") == "julia_linha_desconectada"]

    def _eventos(self, db, tipo):
        return [r for r in (db.schema("social_wiring").table("julia_eventos").select("*").execute().data or []) if r.get("tipo") == tipo]

    def test_failed_alerts_once_even_when_waha_repeats_it(self, client):
        tc, mock_sb, db = client
        self._seed(db, mock_sb, julia=False)
        for _ in range(3):
            assert self._post(tc, "FAILED").status_code == 200
        alertas = self._alertas(mock_sb)
        assert len(alertas) == 1
        assert str(alertas[0]["user_id"]) == _USER_ID  # no hand-off target -> the line owner
        assert "Recuperar conexão" in alertas[0]["message"]
        assert "Julia não está respondendo" not in alertas[0]["message"]
        ev = self._eventos(db, "linha_desconectada")
        assert len(ev) == 1 and ev[0]["payload"]["status"] == "FAILED" and ev[0]["payload"]["julia_ativa"] is False

    def test_julia_on_says_leads_are_not_answered_and_goes_to_the_handoff_target(self, client):
        # Called through the service seam: a Julia-on line is a signed-webhook line (per-line HMAC), a different route concern.
        from types import SimpleNamespace

        from app.services import julia_notificacoes_service as notificacoes

        _tc, mock_sb, db = client
        alvo = uuid4()
        conn = SimpleNamespace(id=uuid4(), org_id=uuid4(), user_id=uuid4(), agente_leads_ativo=True, agente_handoff_notificar_user_id=alvo)
        assert notificacoes.avisar_linha_desconectada(db.schema("social_wiring"), mock_sb, conn, "FAILED") == 1
        (alerta,) = self._alertas(mock_sb)
        assert str(alerta["user_id"]) == str(alvo)
        assert "Julia não está respondendo os leads" in alerta["message"]
        (ev,) = self._eventos(db, "linha_desconectada")
        assert ev["payload"]["julia_ativa"] is True

    def test_a_new_drop_after_working_alerts_again_and_records_the_reconnect(self, client):
        tc, mock_sb, db = client
        self._seed(db, mock_sb, julia=False)
        self._post(tc, "FAILED")
        self._post(tc, "WORKING")
        self._post(tc, "FAILED")
        assert len(self._alertas(mock_sb)) == 2
        assert len(self._eventos(db, "linha_reconectada")) == 1

    def test_stopped_alerts_only_right_after_working(self, client):
        tc, mock_sb, db = client
        self._seed(db, mock_sb, julia=False)
        self._post(tc, "STOPPED")
        assert self._alertas(mock_sb) == []
        self._post(tc, "WORKING")
        self._post(tc, "STOPPED")
        assert len(self._alertas(mock_sb)) == 1

    def test_a_drop_queues_the_watchdog_job_once_per_outage_never_inline(self, client, monkeypatch):
        """The repair is a JOB (`julia_linha.religar`, deduped per connection + outage), never run in the webhook."""
        from app.services import julia_linha_vigia as vigia

        tc, mock_sb, db = client
        self._seed(db, mock_sb, julia=False)
        jobs: list[dict] = []

        class Jobs:
            async def enqueue(self, **kw):
                jobs.append(kw)

        monkeypatch.setattr("app.routers.whatsapp_router.get_linha_jobs", lambda: Jobs())
        self._post(tc, "WORKING")
        assert jobs == []
        self._post(tc, "FAILED")
        self._post(tc, "FAILED")
        assert [j["type"] for j in jobs] == [vigia.JOB_RELIGAR] * 2
        assert jobs[0]["dedupe_key"] == jobs[1]["dedupe_key"]  # the jobs organ keeps one
        assert jobs[0]["payload"] == {"connection_id": _CONNECTION_ID, "gatilho": "webhook:FAILED"}
        self._post(tc, "WORKING")
        assert jobs[-1]["dedupe_key"].startswith("jl:volta:")

    def test_healthy_statuses_never_alert(self, client):
        tc, mock_sb, db = client
        self._seed(db, mock_sb, julia=False)
        for st in ("STARTING", "SCAN_QR_CODE", "WORKING"):
            self._post(tc, st)
        assert self._alertas(mock_sb) == []
        assert self._eventos(db, "linha_desconectada") == []


# ── message.ack ──────────────────────────────────────────────────────────

class TestMessageAck:
    def test_ack_applies_to_matching_row(self, client, monkeypatch):
        tc, _mock_sb, db = client
        _seed_connection(db, authorized_numbers=[])
        fake_bus = FakeRealtimeBus()
        monkeypatch.setattr(
            "app.routers.whatsapp_router.get_whatsapp_bus", lambda _url: fake_bus
        )
        monkeypatch.setattr(
            "app.routers.whatsapp_router.WhatsAppChatStore", _RecordingChatStore
        )

        # Unique per test run — the Redis SETNX dedup key this `message`
        # event sets carries a 5-minute TTL in REAL local Redis (this
        # suite's convention, per conftest.py), so a hardcoded literal id
        # re-used across two test runs within that window would make the
        # SECOND run's `message` event look like a duplicate and silently
        # skip the insert this test depends on.
        msg_id = f"ack-target-{uuid4().hex[:8]}"

        # First: an inbound message lands (creates the row the ack targets).
        resp = tc.post(
            f"/api/whatsapp/webhook/{_WEBHOOK_TOKEN}",
            json=_message_payload(msg_id=msg_id, body="oi"),
        )
        assert resp.status_code == 200
        assert _find_message(db, msg_id) is not None

        # Then: the ack for it.
        resp = tc.post(
            f"/api/whatsapp/webhook/{_WEBHOOK_TOKEN}",
            json=_message_payload(event="message.ack", msg_id=msg_id, ack=3),
        )
        assert resp.status_code == 200

        row = _find_message(db, msg_id)
        assert row is not None
        assert row["ack"] == 3
        assert row["acked_at"]

        scope = f"wa:conn:{_CONNECTION_ID}"
        events = fake_bus._streams.get(scope, [])
        ack_events = [e for e in events if e.event == EVENT_MESSAGE_ACK]
        assert len(ack_events) == 1
        assert ack_events[0].payload["provider_message_id"] == msg_id
        assert ack_events[0].payload["ack"] == 3
        assert ack_events[0].payload["chat_id"] == _CHAT_ID

    def test_ack_for_unknown_message_is_a_no_op(self, client, monkeypatch):
        tc, _mock_sb, db = client
        _seed_connection(db, authorized_numbers=[])
        fake_bus = FakeRealtimeBus()
        monkeypatch.setattr(
            "app.routers.whatsapp_router.get_whatsapp_bus", lambda _url: fake_bus
        )

        resp = tc.post(
            f"/api/whatsapp/webhook/{_WEBHOOK_TOKEN}",
            json=_message_payload(event="message.ack", msg_id="never-recorded", ack=1),
        )
        assert resp.status_code == 200

        scope = f"wa:conn:{_CONNECTION_ID}"
        events = fake_bus._streams.get(scope, [])
        assert not any(e.event == EVENT_MESSAGE_ACK for e in events)


# ── message.reaction ─────────────────────────────────────────────────────

class TestMessageReaction:
    def test_reaction_is_acknowledged_not_persisted(self, client):
        tc, _mock_sb, db = client
        _seed_connection(db)
        before = (
            db.schema("social_wiring").table("conversation_messages").select("*").execute()
        )
        resp = tc.post(_TOKEN_URL, json=_reaction_payload())
        assert resp.status_code == 200
        after = (
            db.schema("social_wiring").table("conversation_messages").select("*").execute()
        )
        assert len(after.data or []) == len(before.data or [])


# ── message / message.any ────────────────────────────────────────────────

class TestInboundMessage:
    def test_persists_with_chat_id_and_publishes_message_new(self, client, monkeypatch):
        tc, _mock_sb, db = client
        _seed_connection(db, authorized_numbers=[])
        fake_bus = FakeRealtimeBus()
        monkeypatch.setattr(
            "app.routers.whatsapp_router.get_whatsapp_bus", lambda _url: fake_bus
        )
        monkeypatch.setattr(
            "app.routers.whatsapp_router.WhatsAppChatStore", _RecordingChatStore
        )

        msg_id = f"new-msg-{uuid4().hex[:8]}"  # unique — see ack test's comment
        resp = tc.post(
            f"/api/whatsapp/webhook/{_WEBHOOK_TOKEN}",
            json=_message_payload(msg_id=msg_id, body="oi tudo bem"),
        )
        assert resp.status_code == 200

        row = _find_message(db, msg_id)
        assert row is not None
        assert row["chat_id"] == _CHAT_ID
        assert row["connection_id"] == _CONNECTION_ID

        # WhatsAppChatStore.record_message was called with the right shape.
        assert len(_RecordingChatStore.calls) == 1
        call = _RecordingChatStore.calls[0]
        assert call["chat_id"] == _CHAT_ID
        assert call["direction"] == "inbound"
        assert call["body"] == "oi tudo bem"
        assert call["connection_id"] == UUID(_CONNECTION_ID)

        scope = f"wa:conn:{_CONNECTION_ID}"
        events = fake_bus._streams.get(scope, [])
        new_events = [e for e in events if e.event == EVENT_MESSAGE_NEW]
        assert len(new_events) == 1
        dto = new_events[0].payload["message"]
        assert new_events[0].payload["chat_id"] == _CHAT_ID
        assert dto["provider_message_id"] == msg_id
        assert dto["chat_id"] == _CHAT_ID
        assert dto["direction"] == "inbound"
        assert dto["body"] == "oi tudo bem"
        assert set(dto.keys()) == {
            "id", "provider_message_id", "chat_id", "direction", "body",
            "ack", "acked_at", "created_at", "structured_payload",
        }

        upsert_events = [e for e in events if e.event == EVENT_CHAT_UPSERT]
        assert len(upsert_events) == 1
        assert upsert_events[0].payload["chat_id"] == _CHAT_ID

    def test_message_any_duplicate_of_message_is_dropped_via_setnx(self, client, monkeypatch):
        """The message/message.any race: WAHA fires both for the same
        send. The Redis SETNX pre-filter catches the second one before
        any DB work."""
        tc, _mock_sb, db = client
        _seed_connection(db, authorized_numbers=[])
        monkeypatch.setattr(
            "app.routers.whatsapp_router.WhatsAppChatStore", _RecordingChatStore
        )

        msg_id = f"race-msg-{uuid4().hex[:8]}"  # unique — see ack test's comment
        first = tc.post(
            f"/api/whatsapp/webhook/{_WEBHOOK_TOKEN}",
            json=_message_payload(event="message", msg_id=msg_id),
        )
        assert first.status_code == 200
        second = tc.post(
            f"/api/whatsapp/webhook/{_WEBHOOK_TOKEN}",
            json=_message_payload(event="message.any", msg_id=msg_id),
        )
        assert second.status_code == 200

        rows = (
            db.schema("social_wiring")
            .table("conversation_messages")
            .select("*")
            .eq("provider_message_id", msg_id)
            .execute()
        )
        assert len(rows.data or []) == 1

        import redis as redis_lib

        redis_lib.from_url(settings.redis_url, decode_responses=True).delete(
            f"whatsapp:msg_seen:{_CONNECTION_ID}:{msg_id}"
        )


# ── Per-line instance secrets (S2 / P4): two orgs on two WAHA instances cannot sign for each other ───────────────────────────
class TestPerLineHmac:
    _BODY = b'{"event":"session.status","session":"default","payload":{"status":"WORKING"}}'

    @pytest.fixture
    def two_lines(self, client, monkeypatch):
        from app.main import app
        from app.waha_instances import WahaInstance, get_waha_instances

        tc, _sb, db = client
        monkeypatch.setenv("WAHA_SW_A_HMAC_SECRET", "secret-a")
        monkeypatch.setenv("WAHA_SW_B_HMAC_SECRET", "secret-b")
        app.dependency_overrides[get_waha_instances] = lambda: (
            WahaInstance("sw-a", "http://waha-sw-a:3000", "default", "WAHA_SW_A_API_KEY", "WAHA_SW_A_HMAC_SECRET"),
            WahaInstance("sw-b", "http://waha-sw-b:3000", "default", "WAHA_SW_B_API_KEY", "WAHA_SW_B_HMAC_SECRET"),
        )
        _seed_connection(db, base_url="http://waha-sw-a:3000")
        yield tc, db
        app.dependency_overrides.pop(get_waha_instances, None)

    def _post(self, tc, secret):
        return tc.post(_TOKEN_URL, content=self._BODY,
                       headers={"X-Webhook-Hmac": _sig(self._BODY, secret), "content-type": "application/json"})

    def test_a_line_accepts_its_own_instances_secret(self, two_lines):
        tc, _db = two_lines
        assert self._post(tc, "secret-a").status_code == 200

    def test_another_instances_secret_cannot_sign_for_this_line(self, two_lines):
        tc, _db = two_lines
        assert self._post(tc, "secret-b").status_code == 401

    def test_the_global_secret_cannot_sign_for_an_instance_line(self, two_lines, override_settings):
        override_settings(waha_webhook_hmac_secret="sekrit")
        tc, _db = two_lines
        assert self._post(tc, "sekrit").status_code == 401

    def test_an_instance_line_with_no_secret_configured_is_refused_unsigned(self, two_lines, monkeypatch):
        monkeypatch.delenv("WAHA_SW_A_HMAC_SECRET")
        tc, _db = two_lines
        resp = tc.post(_TOKEN_URL, content=self._BODY, headers={"content-type": "application/json"})
        assert resp.status_code == 401

    def test_a_legacy_line_still_uses_the_global_secret(self, client, override_settings):
        tc, _sb, db = client
        _seed_connection(db)  # base_url is no declared instance
        override_settings(waha_webhook_hmac_secret="sekrit")
        assert self._post(tc, "sekrit").status_code == 200
