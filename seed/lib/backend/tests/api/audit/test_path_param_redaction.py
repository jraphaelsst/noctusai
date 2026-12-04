"""A bearer token in a path (approval link, webhook routing token) never reaches the audit row (round 3, R4)."""
from __future__ import annotations

import re

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from noctusai_lib.api.audit.middleware import AuditMiddleware
from noctusai_lib.api.audit.sink import FakeAuditSink, _to_row
from noctusai_lib.api.audit.types import configure_audit_pii_key, redact_path_params, resolve_audit_pii_key
from noctusai_lib.api.token_link import token_fingerprint

RAW = "s3cr3t-approval-token-0123456789abcdef"


def _app(sink):
    app = FastAPI()
    app.add_middleware(AuditMiddleware, sink=sink, product_slug="p", enabled=True)

    @app.post("/api/content/approve/{token}")
    async def approve(token: str):
        return {"ok": True}

    @app.post("/api/things/{thing_id}")
    async def thing(thing_id: str):
        return {"ok": True}

    return app


def test_the_approve_route_row_has_no_raw_token():
    sink = FakeAuditSink()
    TestClient(_app(sink)).post(f"/api/content/approve/{RAW}")
    (entry,) = sink.entries
    row = _to_row(entry)
    assert RAW not in repr(entry) and RAW not in repr(row)
    assert row["path_params"] == {"token": token_fingerprint(RAW)}
    assert row["resource_id"] == token_fingerprint(RAW)


def test_ordinary_ids_are_recorded_as_before():
    sink = FakeAuditSink()
    TestClient(_app(sink)).post("/api/things/abc-123")
    assert _to_row(sink.entries[0])["resource_id"] == "abc-123"


def test_redaction_is_by_name_and_idempotent():
    out = redact_path_params({"token": RAW, "webhook_secret": "x", "api_key": "y", "signature": "z", "id": "7"})
    assert out["id"] == "7" and all(v.startswith("tok:") for k, v in out.items() if k != "id")
    assert redact_path_params(out) == out


def test_identifier_names_that_merely_contain_a_secret_word_stay_readable():
    """The match is on whole name segments, not substrings: an id OF a token/key/credential is an identifier, not a secret, and
    the audit trail must still say WHICH resource changed (feature_key, token_id, signup_id, assignments, sigla, keyword...)."""
    ids = {n: "v" for n in ("feature_key", "module_key", "period_key", "item_key", "key", "keyword", "token_id", "old_token_id",
                            "key_id", "credential_id", "signup_id", "sigla", "assignments", "assignee_id", "design_id")}
    assert redact_path_params(ids) == ids


def test_secret_shaped_names_are_redacted():
    names = ("token", "invite_token", "portal_token", "webhook_token", "access_token", "refresh_token", "secret", "app_secret",
             "webhook_secret", "signature", "sig", "hmac", "password", "api_key", "service_role_key", "secret_key", "private_key")
    out = redact_path_params({n: RAW for n in names})
    assert all(v == token_fingerprint(RAW) for v in out.values()), out


# ── a phone-derived chat id never reaches the audit row in clear (data-retention gap L5) ─────────────────────────────
# `audit_logs.path_params` is append-only and kept 400 days; a WhatsApp `chat_id` IS a phone number. It is stored as a KEYED
# hash: joinable for a security investigation (hash the id you are looking for with the same key), useless without the key.

PHONE_CHAT = "5511987654321@c.us"
DIGITS = "5511987654321"


@pytest.fixture(autouse=True)
def _pii_key():
    configure_audit_pii_key("k-one")
    yield
    configure_audit_pii_key(None)


def test_chat_id_is_stored_as_a_keyed_hash_not_in_clear():
    out = redact_path_params({"connection_id": "c-1", "chat_id": PHONE_CHAT})
    assert out["connection_id"] == "c-1"
    assert DIGITS not in out["chat_id"] and "@c.us" not in out["chat_id"]
    assert re.fullmatch(r"chat:[0-9a-f]{16}", out["chat_id"]), out


def test_the_chat_hash_is_stable_per_key_and_differs_per_key_and_per_chat():
    a = redact_path_params({"chat_id": PHONE_CHAT})["chat_id"]
    assert redact_path_params({"chat_id": PHONE_CHAT})["chat_id"] == a  # joinable: same chat, same key, same value
    assert redact_path_params({"chat_id": "5511900000000@c.us"})["chat_id"] != a
    configure_audit_pii_key("k-two")
    assert redact_path_params({"chat_id": PHONE_CHAT})["chat_id"] != a  # an unkeyed/guessed hash cannot match


def test_the_chat_hash_is_idempotent():
    once = redact_path_params({"chat_id": PHONE_CHAT})
    assert redact_path_params(once) == once


def test_other_phone_shaped_names_are_hashed_too():
    out = redact_path_params({"phone": "+5511987654321", "telefone": DIGITS, "chat_jid": PHONE_CHAT})
    assert all(v.startswith("chat:") for v in out.values()), out


def test_without_a_configured_key_the_chat_id_is_still_never_stored_in_clear():
    configure_audit_pii_key(None)
    out = redact_path_params({"chat_id": PHONE_CHAT})
    assert DIGITS not in repr(out) and out["chat_id"] == "chat:unkeyed"


def test_the_audit_row_of_a_chat_route_carries_no_phone():
    sink = FakeAuditSink()
    app = FastAPI()
    app.add_middleware(AuditMiddleware, sink=sink, product_slug="p", enabled=True)

    @app.post("/api/conexoes/{connection_id}/chats/{chat_id:path}/apagar-dados")
    async def erase(connection_id: str, chat_id: str):
        return {"ok": True}

    TestClient(app).post(f"/api/conexoes/c-1/chats/{PHONE_CHAT}/apagar-dados")
    (entry,) = sink.entries
    row = _to_row(entry)
    assert DIGITS not in repr(entry) and DIGITS not in repr(row)
    assert row["path_params"]["chat_id"].startswith("chat:")


def test_the_key_comes_from_settings_with_a_domain_separated_fallback():
    assert resolve_audit_pii_key(audit_pii_hash_key="explicit", jwt_secret="jwt") == "explicit"
    derived = resolve_audit_pii_key(audit_pii_hash_key="", jwt_secret="jwt")
    assert derived and derived != "jwt"  # never the signing secret itself
    assert resolve_audit_pii_key(audit_pii_hash_key="", jwt_secret="") is None
