"""OAuth ``state`` is bound to the BROWSER that started the flow, single-use, short-lived (security audit 2026-11-30).

Covers the two org-level flows (``/api/calendar/oauth/*``, ``/api/youtube/auth-url`` + ``/api/youtube/oauth/callback``)
and the shared helper (``app.routers._oauth_state``); the 5 multi-account callbacks are covered in
``test_integration_account_router.py``. Every refusal is a STRICT ``== 400``: a 401/404/422/503 here would mean the
callback never reached its state check (``KB § PATTERNS/compliance/auth-boundary-false-green.md``).
"""
from __future__ import annotations

from unittest.mock import MagicMock, patch
from uuid import UUID

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from noctusai_lib.security.oauth import FakeOAuthStateStore
from noctusai_lib.testing import MockSupabaseClient, MockUser, MockUserResponse, bind_consent_module_to_mock

from app.config import settings
from app.routers._oauth_state import binding_cookie_name, consume_state, issue_oauth_state

_ORG_A = "00000000-0000-4000-8000-0000000000aa"
_ORG_B = "00000000-0000-4000-8000-0000000000bb"


@pytest.fixture
def client(oauth_states, monkeypatch):
    # self-patch-ok (x2): OAuth app config so calendar oauth/start does not 503 on missing config -- unrelated to the
    # state binding under test. Not a guard bypass.
    monkeypatch.setattr(settings, "google_oauth_client_id", "test-client-id")  # self-patch-ok: test OAuth config, not a guard
    monkeypatch.setattr(settings, "google_oauth_client_secret", "test-client-secret")  # self-patch-ok: test OAuth config, not a guard
    mock_sb = MockSupabaseClient()
    mock_sb.auth.get_user = MagicMock(return_value=MockUserResponse(MockUser(org_id=_ORG_A)))
    with (
        patch("noctusai_seed.database.DatabaseModule.get_client", return_value=mock_sb),
        patch("noctusai_seed.database.DatabaseModule.get_core_client", return_value=mock_sb),
        patch("noctusai_seed.database.DatabaseModule.get_admin_client", return_value=mock_sb),
    ):
        from app.main import app

        bind_consent_module_to_mock(mock_sb)
        yield TestClient(app)


_AUTH = {"Authorization": "Bearer test-token"}
_CALLBACKS = {
    "google_calendar": "/api/calendar/oauth/callback",
    "youtube_settings": "/api/youtube/oauth/callback",
}


# ─── the shared helper ────────────────────────────────────────────────────────────────────────────────────
def test_helper_consumes_once_with_the_right_binding_only():
    store = FakeOAuthStateStore()
    issued = issue_oauth_state(store, provider="gmail", org_id=UUID(_ORG_A), user_id="u", redirect_uri="r",
                               marca_id="m-1")
    assert consume_state(store, issued.state, provider="gmail", binding=issued.browser_nonce) == (UUID(_ORG_A), "m-1")
    with pytest.raises(HTTPException) as replay:
        consume_state(store, issued.state, provider="gmail", binding=issued.browser_nonce)
    assert replay.value.status_code == 400


@pytest.mark.parametrize("binding", [None, "", "someone-elses-nonce"])
def test_helper_refuses_absent_or_foreign_binding(binding):
    store = FakeOAuthStateStore()
    issued = issue_oauth_state(store, provider="meta", org_id=UUID(_ORG_A), user_id="u", redirect_uri="r")
    with pytest.raises(HTTPException) as refused:
        consume_state(store, issued.state, provider="meta", binding=binding)
    assert refused.value.status_code == 400
    with pytest.raises(HTTPException):  # the refused attempt burned it
        consume_state(store, issued.state, provider="meta", binding=issued.browser_nonce)


def test_helper_refuses_missing_state_and_other_provider():
    store = FakeOAuthStateStore()
    for state in (None, ""):
        with pytest.raises(HTTPException) as exc:
            consume_state(store, state, provider="meta", binding="x")
        assert exc.value.status_code == 400
    issued = issue_oauth_state(store, provider="meta", org_id=UUID(_ORG_A), user_id="u", redirect_uri="r")
    with pytest.raises(HTTPException) as exc:
        consume_state(store, issued.state, provider="instagram", binding=issued.browser_nonce)
    assert exc.value.status_code == 400


# ─── calendar start hands the nonce to the starting browser (both response shapes) ───────────────────────
def _binding_cookie(resp, provider):
    name = binding_cookie_name(provider)
    return next(h for h in resp.headers.get_list("set-cookie") if h.startswith(f"{name}="))


@pytest.mark.parametrize("redirect_to_consent", ["false", "true"])
def test_calendar_start_sets_a_host_only_httponly_binding_cookie(client, oauth_states, redirect_to_consent):
    resp = client.get(f"/api/calendar/oauth/start?redirect_to_consent={redirect_to_consent}", headers=_AUTH,
                      follow_redirects=False)
    assert resp.status_code == (200 if redirect_to_consent == "false" else 302), resp.text
    cookie = _binding_cookie(resp, "google_calendar")
    low = cookie.lower()
    assert cookie.startswith("__Host-") and "httponly" in low and "secure" in low and "samesite=lax" in low
    assert "path=/" in low and "domain" not in low and f"max-age={600}" in low


def test_calendar_start_state_completes_only_with_its_cookie(client, oauth_states):
    resp = client.get("/api/calendar/oauth/start?redirect_to_consent=false", headers=_AUTH)
    state = resp.json()["state"]
    nonce = oauth_states.nonce_from(resp, "google_calendar")
    record = oauth_states.store.consume(state, provider="google_calendar", binding=nonce)
    assert record is not None and record.org_id == _ORG_A and record.redirect_uri == settings.google_oauth_redirect_uri


# ─── org-level callbacks refuse every state the browser cannot prove it started ──────────────────────────
@pytest.mark.parametrize("provider", list(_CALLBACKS))
def test_callback_without_the_cookie_is_refused_and_burns_the_state(client, oauth_states, provider):
    state, ck = oauth_states.issue(_ORG_A, provider)
    url = f"{_CALLBACKS[provider]}?code=c&state={state}"
    assert client.get(url, follow_redirects=False).status_code == 400  # the victim's browser: no cookie
    assert client.get(url, headers=ck, follow_redirects=False).status_code == 400  # burned: not even its owner


@pytest.mark.parametrize("provider", list(_CALLBACKS))
def test_callback_with_another_browsers_cookie_is_refused(client, oauth_states, provider):
    victim_state, _ = oauth_states.issue(_ORG_A, provider, user_id="victim")
    _, attacker_ck = oauth_states.issue(_ORG_B, provider, user_id="attacker")
    resp = client.get(f"{_CALLBACKS[provider]}?code=c&state={victim_state}", headers=attacker_ck,
                      follow_redirects=False)
    assert resp.status_code == 400, resp.text


@pytest.mark.parametrize("provider", list(_CALLBACKS))
def test_callback_refuses_a_forged_or_legacy_hmac_state(client, oauth_states, provider):
    for state in (f"{_ORG_B}:nonce", f"{_ORG_B}:nonce:{'0' * 64}", "y" * 43):
        resp = client.get(f"{_CALLBACKS[provider]}?code=c&state={state}",
                          headers=oauth_states.cookie(provider, "attacker"), follow_redirects=False)
        assert resp.status_code == 400, (provider, state, resp.text)


def test_a_calendar_state_is_refused_at_the_youtube_settings_callback(client, oauth_states):
    state, _ = oauth_states.issue(_ORG_A, "google_calendar")
    resp = client.get(f"{_CALLBACKS['youtube_settings']}?code=c&state={state}",
                      headers=oauth_states.cookie("youtube_settings", "any"), follow_redirects=False)
    assert resp.status_code == 400, resp.text


def test_no_encryption_key_is_a_loud_503_not_a_silent_in_memory_store():
    from app.routers._oauth_state import get_oauth_state_store

    with pytest.raises(HTTPException) as exc:
        get_oauth_state_store(settings.model_copy(update={"encryption_key": ""}))
    assert exc.value.status_code == 503
