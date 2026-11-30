"""Quem recebe os avisos do dono — /api/admin/notifications/recipients + /owner-line.

Auth matrix is strict (401 without a token, 403 for non-platform-admins); the service runs for real against the
mock client (the event trigger is DB-side: covered by the migration shape test + the PGlite replay).
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.trusted_auth import get_session_user, get_trusted_db
from noctusai_lib.testing import MockSupabaseClient
from tests.billing_fakes import ADMIN_USER, MEMBER_USER, OWNER_USER, seed_users

USERS = {"admin": ADMIN_USER, "owner": OWNER_USER, "member": MEMBER_USER}
BASE = "/api/admin/notifications"
SOME_ID = "11111111-1111-1111-1111-111111111111"

ROUTES = [
    ("get", f"{BASE}/recipients", None),
    ("post", f"{BASE}/recipients", {"numero": "+5511999999999"}),
    ("patch", f"{BASE}/recipients/{SOME_ID}", {"ativo": False}),
    ("delete", f"{BASE}/recipients/{SOME_ID}", None),
    ("get", f"{BASE}/owner-line", None),
    ("put", f"{BASE}/recipients/{SOME_ID}/kinds/social-wiring/lead", {"canais": ["whatsapp"]}),
    ("delete", f"{BASE}/recipients/{SOME_ID}/kinds/social-wiring/lead", None),
]


def _call(client, method, url, body):
    return getattr(client, method)(url, json=body) if body is not None else getattr(client, method)(url)


@pytest.fixture
def env():
    db = MockSupabaseClient()
    seed_users(db)
    state = SimpleNamespace(db=db, user="admin")

    async def session_user():
        return SimpleNamespace(id=USERS[state.user])

    app.dependency_overrides[get_trusted_db] = lambda: db
    app.dependency_overrides[get_session_user] = session_user
    state.client = TestClient(app)
    yield state
    app.dependency_overrides.clear()


@pytest.fixture
def anon():
    app.dependency_overrides[get_trusted_db] = lambda: MockSupabaseClient()
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.mark.parametrize("method,url,body", ROUTES)
def test_no_token_is_401(anon, method, url, body):
    assert _call(anon, method, url, body).status_code == 401


@pytest.mark.parametrize("who", ["owner", "member"])
@pytest.mark.parametrize("method,url,body", ROUTES)
def test_non_platform_admins_are_403(env, who, method, url, body):
    env.user = who
    assert _call(env.client, method, url, body).status_code == 403
    assert env.db.table("notification_owner_recipients").select("*").execute().data in ([], None)


def test_add_normalizes_and_lists(env):
    r = env.client.post(f"{BASE}/recipients", json={"numero": "(11) 99999-9999", "nome": " Dono "})
    assert r.status_code == 201
    item = r.json()["data"]
    assert item["numero"] == "+5511999999999" and item["nome"] == "Dono" and item["ativo"] is True
    assert set(item) == {"id", "numero", "nome", "email", "canais_cliente", "canais_interno", "canais_por_tipo", "ativo",
                         "created_at"}
    assert item["canais_por_tipo"] == []
    assert item["canais_cliente"] == [] and item["canais_interno"] == []  # a new person starts with no channel
    stored = env.db.table("notification_owner_recipients").select("*").execute().data[0]
    assert stored["alterado_por"] == ADMIN_USER
    listing = env.client.get(f"{BASE}/recipients")
    assert listing.status_code == 200
    assert [i["numero"] for i in listing.json()["data"]["items"]] == ["+5511999999999"]


@pytest.mark.parametrize("bad", ["abc", "123", "+0000"])
def test_invalid_number_is_422(env, bad):
    r = env.client.post(f"{BASE}/recipients", json={"numero": bad})
    assert r.status_code == 422
    assert r.json()["code"] == "numero_invalido"


def test_duplicate_number_is_409_even_in_another_spelling(env):
    assert env.client.post(f"{BASE}/recipients", json={"numero": "+5511999999999"}).status_code == 201
    r = env.client.post(f"{BASE}/recipients", json={"numero": "11 99999-9999"})
    assert r.status_code == 409
    assert r.json()["code"] == "numero_duplicado"


def test_patch_passes_the_admin_through(env):
    rid = env.client.post(f"{BASE}/recipients", json={"numero": "+5511999999999"}).json()["data"]["id"]
    env.client.patch(f"{BASE}/recipients/{rid}", json={"ativo": False})
    assert env.db.table("notification_owner_recipients").select("*").execute().data[0]["alterado_por"] == ADMIN_USER


def test_patch_toggles_and_renames(env):
    rid = env.client.post(f"{BASE}/recipients", json={"numero": "+5511999999999"}).json()["data"]["id"]
    r = env.client.patch(f"{BASE}/recipients/{rid}", json={"ativo": False})
    assert r.status_code == 200 and r.json()["data"]["ativo"] is False
    r = env.client.patch(f"{BASE}/recipients/{rid}", json={"nome": "Sócio"})
    assert r.json()["data"]["nome"] == "Sócio" and r.json()["data"]["ativo"] is False


def test_patch_unknown_is_404(env):
    r = env.client.patch(f"{BASE}/recipients/{SOME_ID}", json={"ativo": True})
    assert r.status_code == 404
    assert r.json()["code"] == "destinatario_nao_encontrado"


def test_patch_rejects_unknown_fields(env):
    rid = env.client.post(f"{BASE}/recipients", json={"numero": "+5511999999999"}).json()["data"]["id"]
    assert env.client.patch(f"{BASE}/recipients/{rid}", json={"numero": "+5511888888888"}).status_code == 422


def test_delete_is_204_then_404_and_passes_the_admin_through(env):
    rid = env.client.post(f"{BASE}/recipients", json={"numero": "+5511999999999"}).json()["data"]["id"]
    env.db.set_rpc_data("remover_destinatario_dono", rid)
    resp = env.client.delete(f"{BASE}/recipients/{rid}")
    assert resp.status_code == 204 and resp.content == b""
    assert env.db.rpc_calls[-1] == ("remover_destinatario_dono", {"p_id": rid, "p_ator": ADMIN_USER})
    env.db.set_rpc_data("remover_destinatario_dono", None)
    again = env.client.delete(f"{BASE}/recipients/{rid}")
    assert again.status_code == 404
    assert again.json()["code"] == "destinatario_nao_encontrado"


def test_owner_line_unconfigured(env, monkeypatch):
    monkeypatch.delenv("NOC_OWNER_LINE_WAHA_URL", raising=False)
    r = env.client.get(f"{BASE}/owner-line")
    assert r.status_code == 200 and r.json() == {"data": {"configurada": False, "instancia": None}}


def test_owner_line_configured_shows_host_only(env, monkeypatch):
    monkeypatch.setenv("NOC_OWNER_LINE_WAHA_URL", "http://waha-noc:3000/some/path")
    assert env.client.get(f"{BASE}/owner-line").json() == {"data": {"configurada": True, "instancia": "waha-noc:3000"}}


def test_existing_switch_routes_still_resolve(env):
    # `recipients` / `owner-line` must not be swallowed by `/{product}` (and vice versa).
    assert env.client.get(f"{BASE}").status_code == 200


# ── shared list: e-mail + per-audience channels (owner request 2026-11-30) ──────────────────────────────────────────
def test_add_with_email_and_channels(env):
    r = env.client.post(f"{BASE}/recipients", json={
        "nome": "SAC", "numero": "+5511999990003", "email": " SAC@Example.test ",
        "canais_cliente": ["whatsapp"], "canais_interno": [],
    })
    assert r.status_code == 201
    item = r.json()["data"]
    assert item["email"] == "sac@example.test" and item["canais_cliente"] == ["whatsapp"]


def test_email_only_recipient_is_allowed_and_nothing_at_all_is_422(env):
    r = env.client.post(f"{BASE}/recipients", json={"email": "ops@example.test", "canais_interno": ["email"]})
    assert r.status_code == 201 and r.json()["data"]["numero"] is None
    r = env.client.post(f"{BASE}/recipients", json={"nome": "Ninguém"})
    assert r.status_code == 422 and r.json()["code"] == "contato_obrigatorio"


def test_internal_whatsapp_is_refused_at_the_boundary(env):
    r = env.client.post(f"{BASE}/recipients", json={"numero": "+5511999990003", "canais_interno": ["whatsapp"]})
    assert r.status_code == 422
    assert env.db.table("notification_owner_recipients").select("*").execute().data in ([], None)


def test_a_channel_without_its_address_is_422(env):
    r = env.client.post(f"{BASE}/recipients", json={"numero": "+5511999990003", "canais_cliente": ["email"]})
    assert r.status_code == 422 and r.json()["code"] == "canal_sem_endereco"


def test_patch_channels_and_email(env):
    rid = env.client.post(f"{BASE}/recipients", json={"numero": "+5511999999999"}).json()["data"]["id"]
    r = env.client.patch(f"{BASE}/recipients/{rid}", json={"email": "dono@example.test",
                                                          "canais_cliente": ["whatsapp"], "canais_interno": ["email"]})
    assert r.status_code == 200
    d = r.json()["data"]
    assert (d["email"], d["canais_cliente"], d["canais_interno"]) == ("dono@example.test", ["whatsapp"], ["email"])
    # dropping the e-mail takes its channel with it (one update; the trigger records both)
    r = env.client.patch(f"{BASE}/recipients/{rid}", json={"email": None})
    assert r.status_code == 200
    assert (r.json()["data"]["email"], r.json()["data"]["canais_interno"]) == (None, [])
    # sending an e-mail channel without an e-mail is still refused
    r = env.client.patch(f"{BASE}/recipients/{rid}", json={"canais_interno": ["email"]})
    assert r.status_code == 422 and r.json()["code"] == "canal_sem_endereco"


def test_duplicate_email_is_409(env):
    assert env.client.post(f"{BASE}/recipients", json={"email": "a@example.test"}).status_code == 201
    r = env.client.post(f"{BASE}/recipients", json={"email": "A@example.test"})
    assert r.status_code == 409 and r.json()["code"] == "email_duplicado"


def test_an_unrelated_switch_is_not_blocked_by_a_stored_channel_without_address(env):
    # the owner's row from before migration 125: interno default ['email'] but no e-mail yet
    rid = env.client.post(f"{BASE}/recipients", json={"numero": "+5511999999999"}).json()["data"]["id"]
    env.db.table("notification_owner_recipients").update({"canais_interno": ["email"]}).eq("id", rid).execute()
    r = env.client.patch(f"{BASE}/recipients/{rid}", json={"canais_cliente": ["whatsapp"]})
    assert r.status_code == 200 and r.json()["data"]["canais_cliente"] == ["whatsapp"]
    r = env.client.patch(f"{BASE}/recipients/{rid}", json={"nome": "Dono"})
    assert r.status_code == 200


# ── per-kind choices: recipient × kind × channel ───────────────────────────────────────────────────────────────────
def _kind(env, kind, audiencia):
    env.db.table("notification_kinds").insert({"product": "social-wiring", "kind": kind, "titulo": kind,
                                               "descricao": "d", "gatilho": "g", "audiencia": audiencia}).execute()


def _person(env, **body):
    return env.client.post(f"{BASE}/recipients", json={"numero": "+5511999990007", **body}).json()["data"]["id"]


def test_set_a_kind_choice_overrides_and_is_listed(env):
    _kind(env, "lead", "cliente")
    rid = _person(env, email="t@example.test", canais_cliente=["whatsapp"])
    r = env.client.put(f"{BASE}/recipients/{rid}/kinds/social-wiring/lead", json={"canais": ["email", "whatsapp"]})
    assert r.status_code == 200
    assert r.json()["data"]["canais_por_tipo"] == [
        {"product": "social-wiring", "kind": "lead", "canais": ["email", "whatsapp"]}]
    stored = env.db.table("notification_recipient_kind_canais").select("*").execute().data
    assert len(stored) == 1 and stored[0]["alterado_por"] == ADMIN_USER and stored[0]["recipient_id"] == rid
    r = env.client.put(f"{BASE}/recipients/{rid}/kinds/social-wiring/lead", json={"canais": []})
    assert r.status_code == 200
    listing = env.client.get(f"{BASE}/recipients").json()["data"]["items"]
    assert listing[0]["canais_por_tipo"] == [{"product": "social-wiring", "kind": "lead", "canais": []}]


def test_internal_kind_by_whatsapp_is_refused(env):
    _kind(env, "ops", "interno")
    rid = _person(env, email="t@example.test")
    r = env.client.put(f"{BASE}/recipients/{rid}/kinds/social-wiring/ops", json={"canais": ["whatsapp"]})
    assert r.status_code == 422 and r.json()["code"] == "canal_nao_permitido"
    assert env.db.table("notification_recipient_kind_canais").select("*").execute().data in ([], None)


def test_kind_choice_needs_the_address_and_a_known_classified_kind(env):
    _kind(env, "lead", "cliente")
    rid = _person(env)
    r = env.client.put(f"{BASE}/recipients/{rid}/kinds/social-wiring/lead", json={"canais": ["email"]})
    assert r.status_code == 422 and r.json()["code"] == "canal_sem_endereco"
    r = env.client.put(f"{BASE}/recipients/{rid}/kinds/social-wiring/nao_existe", json={"canais": ["whatsapp"]})
    assert r.status_code == 404 and r.json()["code"] == "tipo_nao_encontrado"
    env.db.table("notification_kinds").insert({"product": "social-wiring", "kind": "velho", "titulo": "v",
                                               "descricao": "d", "gatilho": "g", "audiencia": None}).execute()
    r = env.client.put(f"{BASE}/recipients/{rid}/kinds/social-wiring/velho", json={"canais": ["whatsapp"]})
    assert r.status_code == 409 and r.json()["code"] == "tipo_sem_audiencia"
    r = env.client.put(f"{BASE}/recipients/{SOME_ID}/kinds/social-wiring/lead", json={"canais": ["whatsapp"]})
    assert r.status_code == 404 and r.json()["code"] == "destinatario_nao_encontrado"


def test_kind_choice_rejects_unknown_channels_and_fields(env):
    _kind(env, "lead", "cliente")
    rid = _person(env)
    url = f"{BASE}/recipients/{rid}/kinds/social-wiring/lead"
    assert env.client.put(url, json={"canais": ["sms"]}).status_code == 422
    assert env.client.put(url, json={"canais": ["whatsapp"], "extra": 1}).status_code == 422


def test_clearing_a_kind_choice_goes_through_the_rpc_with_the_admin(env):
    _kind(env, "lead", "cliente")
    rid = _person(env)
    r = env.client.delete(f"{BASE}/recipients/{rid}/kinds/social-wiring/lead")
    assert r.status_code == 200
    assert env.db.rpc_calls[-1] == ("restaurar_canais_tipo_destinatario", {
        "p_recipient": rid, "p_product": "social-wiring", "p_kind": "lead", "p_ator": ADMIN_USER})
