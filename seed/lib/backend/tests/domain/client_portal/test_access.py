"""Invites, accounts, consent and the gates -- on the in-memory store and on real Postgres."""
from __future__ import annotations

import json
import secrets
import threading
from datetime import timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest

from noctusai_lib.domain.client_portal import PortalConflict, PortalIdentity, SupabasePortalAuthAdmin, Terms
from noctusai_lib.domain.client_portal.service import token_hash

from .conftest import MEMBER_ID, ORG_A, ORG_B, T0

CONFIRMED_ROUTES = [("GET", "/api/portal/consent", None), ("POST", "/api/portal/consent", {"version": "v1"})]
ALL_ROUTES = [("GET", "/api/portal/me", None), *CONFIRMED_ROUTES, ("POST", "/api/portal/invites/claim", {"token": "x"}),
              ("POST", "/api/portal/logout", {})]


def code(resp) -> str:
    return resp.json()["error"]["code"]


def who(**kw) -> PortalIdentity:
    base = dict(user_id=str(uuid4()), email=None, email_confirmed=True, created_at=T0 + timedelta(minutes=1), provider="email", providers=("email",),
                method="password")
    return PortalIdentity(**{**base, **kw})


@pytest.mark.parametrize("method,path,body", ALL_ROUTES)
def test_ac3_no_login_is_strictly_401(w, method, path, body):
    for headers in ({}, {"Authorization": "Bearer nobody"}):
        resp = w.http.request(method, path, json=body, headers=headers)
        assert resp.status_code == 401
        assert resp.headers["cache-control"] == "no-store" and resp.headers["referrer-policy"] == "no-referrer"
        assert resp.headers["content-security-policy"] == "default-src 'self'"


def test_a_login_older_than_seven_days_signs_in_again(w):
    w.linked("ana")
    w.clock.at += timedelta(days=6, hours=23)
    assert w.http.get("/api/portal/me", headers=w.h("ana")).status_code == 200
    w.clock.at += timedelta(hours=1)  # a refreshed token keeps the sign-in instant, so it does not help
    assert w.http.get("/api/portal/me", headers=w.h("ana")).status_code == 401


@pytest.mark.parametrize("method,path,body", [("GET", "/api/portal/me", None), *CONFIRMED_ROUTES])
def test_a_login_without_a_link_is_refused(w, method, path, body):
    w.login("ana")
    resp = w.http.request(method, path, json=body, headers=w.h("ana"))
    assert (resp.status_code, code(resp)) == (403, "SEM_VINCULO")


def test_ac4_an_invite_works_once_and_is_stored_only_as_a_hash(w):
    cid = w.client(name="Ana Souza")
    resp = w.staff.post(f"/api/portal-admin/clients/{cid}/invite", json={}, headers=w.h("admin"))
    assert resp.status_code == 201 and resp.headers["cache-control"] == "no-store"
    data = resp.json()["data"]
    assert data["url"].startswith("https://portal.example/convite#") and data["expires_at"] == "2026-12-24T09:00:00-03:00"
    token = data["url"].split("#")[1]
    assert len(token) == 43  # 256 bits
    [row] = w.store.select("portal_invites", eq={"org_id": ORG_A})
    assert row["token_hash"] == token_hash(token) and token not in json.dumps(row)
    assert w.http.post("/api/portal/invites/inspect", json={"token": token}).json()["data"] == {"status": "valido"}

    w.login("ana"), w.login("bia")
    first = w.claim("ana", token)
    assert first.status_code == 200 and first.json()["data"] == {"status": "aguardando_confirmacao"}
    # the same login repeating the same link gets the same answer; anybody else gets the one refusal
    assert w.claim("ana", token).json() == first.json()
    other = w.claim("bia", token)
    assert (other.status_code, code(other)) == (404, "CONVITE_INVALIDO")
    assert w.events() == ["convite_criado", "convite_usado"]
    [bell] = w.store.select("portal_notices", eq={"org_id": ORG_A})
    assert (bell["kind"], bell["bell_status"], bell["whatsapp_status"]) == ("conta_aguardando", "pendente", "pendente")


def test_ac12_a_stranger_with_a_valid_link_sees_nothing_before_or_after(w):
    cid = w.linked("estranho", name="Ana Souza", phone="11999990000", confirm=False)
    me = w.http.get("/api/portal/me", headers=w.h("estranho"))
    assert me.json()["data"] == {"status": "aguardando_confirmacao"}
    for method, path, body in CONFIRMED_ROUTES:
        resp = w.http.request(method, path, json=body, headers=w.h("estranho"))
        assert (resp.status_code, code(resp)) == (403, "AGUARDANDO_CONFIRMACAO")
    card = w.staff.get(f"/api/portal-admin/clients/{cid}/access", headers=w.h("staff")).json()["data"]
    assert (card["state"], card["claimed_email"], card["claimed_at"]) == ("aguardando_confirmacao", "estranho@example.com", "2026-12-21T09:00:00-03:00")
    assert card["email"] is None and card["linked_at"] is None
    rejected = w.staff.post(f"/api/portal-admin/clients/{cid}/access/reject", json={}, headers=w.h("admin"))
    assert rejected.json()["data"]["state"] == "sem_acesso"
    after = w.http.get("/api/portal/me", headers=w.h("estranho"))
    assert (after.status_code, code(after)) == (403, "SEM_VINCULO")
    assert w.events().count("conta_rejeitada") == 1
    w.linked("ana", client=cid)  # a new invite works for the right person
    assert w.http.get("/api/portal/me", headers=w.h("ana")).json()["data"]["name"] == "Ana Souza"


def test_confirmation_opens_the_door(w):
    cid = w.linked("ana", name="Ana Souza", confirm=False)
    path = f"/api/portal-admin/clients/{cid}/access"
    assert w.staff.post(f"{path}/confirm", json={}, headers=w.h("admin")).json()["data"]["state"] == "ativa"
    assert w.http.get("/api/portal/me", headers=w.h("ana")).json()["data"] == {
        "status": "ativa", "name": "Ana Souza", "email": "ana@example.com", "phone": None, "birth_date": None, "photo_url": None, "closure_requested_at": None,
        "consent_pending": True, "clinic_name": "Clínica"}
    assert w.staff.post(f"{path}/confirm", json={}, headers=w.h("admin")).status_code == 200  # repeat: same state, no second event
    late = w.staff.post(f"{path}/reject", json={}, headers=w.h("admin"))
    assert (late.status_code, code(late)) == (409, "ESTADO_INVALIDO")
    assert w.events().count("conta_confirmada") == 1


def test_s11_the_fourth_confirmation_waits_for_the_approved_text(w):
    for name in ("a", "b", "c"):
        w.linked(name, consent=False)
    other_org = w.linked("z", ORG_B, consent=False)  # another org has its own cap
    fourth = w.linked("d", confirm=False)
    path = f"/api/portal-admin/clients/{fourth}/access/confirm"
    refused = w.staff.post(path, json={}, headers=w.h("admin"))
    assert (refused.status_code, code(refused)) == (409, "LIMITE_PILOTO")
    assert other_org and w.events().count("conta_confirmada") == 3
    w.svc.terms = Terms("v1", "Termo", "Texto do termo.", lawyer_approved=True)
    assert w.staff.post(path, json={}, headers=w.h("admin")).json()["data"]["state"] == "ativa"


def test_s11_two_simultaneous_confirmations_do_not_pass_the_cap(w):
    """Two active, two waiting: both confirmations saw room for one more, and the other one commits first."""
    for name in ("a", "b"):
        w.linked(name, consent=False)
    third, fourth = (w.linked(name, confirm=False) for name in ("c", "d"))
    real = w.svc.store
    w.svc.store = Interleaved(real, lambda: w.svc.confirm_access(ORG_A, third, actor=None))
    with pytest.raises(Exception) as err:
        w.svc.confirm_access(ORG_A, fourth, actor=None)
    assert err.value.code == "LIMITE_PILOTO"
    active = real.select("portal_accounts", eq={"org_id": ORG_A, "status": "ativa"})
    assert len(active) == 3 and fourth not in {str(a["client_id"]) for a in active}
    assert w.events().count("conta_confirmada") == 3


def test_ac13_an_older_login_loses_every_other_way_in(w):
    """Somebody prepared an account with her address before the invite; she arrives by Google."""
    cid = w.client()
    token, _ = w.svc.create_invite(ORG_A, cid, actor=None)
    uid = w.login("ana", created=T0 - timedelta(days=30), method="oauth", providers=("email", "google"))
    first = w.claim("ana", token)
    assert (first.status_code, code(first)) == (409, "REAUTENTICAR")
    assert w.auth.resets == [(uid, "google")]
    # the link is kept, still waiting for the staff; signing in again answers normally and resets nothing more
    w.login("ana", created=T0 - timedelta(days=30), method="oauth", providers=("google",))
    assert w.claim("ana", token).json()["data"] == {"status": "aguardando_confirmacao"}
    assert len(w.auth.resets) == 1


@pytest.mark.parametrize("kw,keep", [
    (dict(created_at=T0 - timedelta(seconds=1)), "email"),                       # older than the invite
    (dict(created_at=None), "email"),                                            # age unknown: not trusted
    (dict(providers=("email", "google"), provider="google", method="oauth"), "google"),          # newer, but with a second way in
    (dict(provider=None, providers=("azure", "google"), method="oauth"), None),                  # cannot tell which one she used
])
def test_ac13_when_credentials_are_replaced(w, kw, keep):
    token, _ = w.svc.create_invite(ORG_A, w.client(), actor=None)
    ident = who(**kw)
    with pytest.raises(Exception) as err:
        w.svc.claim(ident, token)
    assert err.value.code == "REAUTENTICAR" and w.auth.resets == [(ident.user_id, keep)]


#: what the auth provider writes in a session that no password opened (confirming the address, a reset link, a magic link)
@pytest.mark.parametrize("method", ["otp", "recovery", "email/signup", "magiclink", "invite", "sso/saml", ""])
@pytest.mark.parametrize("created", [timedelta(minutes=1), -timedelta(days=30)], ids=["newer", "older"])
def test_ac21_an_email_login_claims_only_after_typing_its_password(w, method, created):
    """Somebody else may have chosen the password of this address; whoever only opened a link has not proved it is hers."""
    cid = w.client()
    token, _ = w.svc.create_invite(ORG_A, cid, actor=None)
    w.login("ana", method=method, created=T0 + created)
    refused = w.claim("ana", token)
    assert (refused.status_code, code(refused)) == (409, "ENTRE_COM_SENHA")
    assert w.store.select("portal_accounts", eq={"client_id": cid}) == [] and w.auth.resets == w.auth.sign_outs == []
    assert w.events() == ["convite_criado"]
    w.login("ana", method="password")  # the same link still works, once she signed in with her password
    assert w.claim("ana", token).status_code == 200


def test_ac13_a_fresh_login_only_ends_its_other_sessions(w):
    token, _ = w.svc.create_invite(ORG_A, w.client(), actor=None)
    w.svc.claim(who(token="t1"), token)
    assert w.auth.resets == [] and w.auth.sign_outs == [("t1", "others")]


def test_ac13_a_staff_login_is_refused_and_untouched(w):
    token, _ = w.svc.create_invite(ORG_A, w.client(), actor=None)
    uid = w.login("monica", created=T0 - timedelta(days=90))
    w.auth.staff.add(uid)
    resp = w.claim("monica", token)
    assert (resp.status_code, code(resp)) == (409, "CONTA_DE_EQUIPE")
    assert w.auth.resets == [] and w.auth.sign_outs == []
    assert w.http.post("/api/portal/invites/inspect", json={"token": token}).status_code == 200


def test_a_failed_reset_links_nothing(w):
    class Broken(type(w.auth)):
        def reset_credentials(self, user_id, *, keep_provider):
            raise RuntimeError("auth provider down")

    w.svc.auth = Broken()
    cid = w.client()
    token, _ = w.svc.create_invite(ORG_A, cid, actor=None)
    with pytest.raises(RuntimeError):
        w.svc.claim(who(created_at=None), token)
    assert w.store.select("portal_accounts", eq={"client_id": cid}) == []
    assert w.http.post("/api/portal/invites/inspect", json={"token": token}).status_code == 200


def test_ac4_every_dead_invite_gives_the_same_answer(w):
    w.login("ana")
    expired, _ = w.svc.create_invite(ORG_A, w.client(), actor=None)
    revoked_client = w.client(name="Bia")
    revoked, _ = w.svc.create_invite(ORG_A, revoked_client, actor=None)
    assert w.staff.delete(f"/api/portal-admin/clients/{revoked_client}/invite", headers=w.h("admin")).status_code == 204
    w.clock.at += timedelta(hours=72)
    answers = set()
    for token in (expired, revoked, secrets.token_urlsafe(32), str(uuid4()), "nao-e-um-token"):
        for path, headers in (("inspect", {}), ("claim", w.h("ana"))):
            resp = w.http.post(f"/api/portal/invites/{path}", json={"token": token}, headers=headers)
            answers.add((resp.status_code, resp.text))
    assert len(answers) == 1, answers
    [(status, text)] = answers
    assert status == 404 and "CONVITE_INVALIDO" in text
    assert w.store.select("portal_accounts", eq={"org_id": ORG_A}) == []


def test_ac4_a_new_invite_kills_the_previous_one(w):
    cid = w.client()
    first, _ = w.svc.create_invite(ORG_A, cid, actor=None)
    second, _ = w.svc.create_invite(ORG_A, cid, actor=None)
    assert w.http.post("/api/portal/invites/inspect", json={"token": first}).status_code == 404
    assert w.http.post("/api/portal/invites/inspect", json={"token": second}).status_code == 200
    assert w.events() == ["convite_criado", "convite_criado", "convite_revogado"]


class Interleaved:
    """The store, with a competitor that runs once between this caller's reads and its first write."""

    def __init__(self, store, competitor) -> None:
        self.inner, self.competitor = store, competitor

    def select(self, *a, **k):
        return self.inner.select(*a, **k)

    def apply(self, ops):
        run, self.competitor = self.competitor, None
        if run:
            run()
        return self.inner.apply(ops)


def test_ac4_of_two_concurrent_claims_one_wins(w):
    """Both have read the invite as pending; the other login commits first."""
    cid = w.client()
    token, _ = w.svc.create_invite(ORG_A, cid, actor=None)
    ana, bia = who(), who()
    real = w.svc.store
    w.svc.store = Interleaved(real, lambda: w.svc.claim(bia, token))
    with pytest.raises(Exception) as err:
        w.svc.claim(ana, token)
    assert err.value.code == "CONVITE_INVALIDO"
    [account] = real.select("portal_accounts", eq={"client_id": cid})
    assert account["user_id"] == bia.user_id
    assert w.events().count("convite_usado") == 1


def test_ac4_an_invite_revoked_in_the_middle_of_a_claim_opens_nothing(w):
    """The claim has read the invite as pending; the staff revoke it before the claim writes."""
    cid = w.client()
    token, _ = w.svc.create_invite(ORG_A, cid, actor=None)
    real = w.svc.store
    w.svc.store = Interleaved(real, lambda: w.svc.revoke_invite(ORG_A, cid, actor=None))
    with pytest.raises(Exception) as err:
        w.svc.claim(who(), token)
    assert err.value.code == "CONVITE_INVALIDO"
    assert real.select("portal_accounts", eq={"client_id": cid}) == []
    [invite] = real.select("portal_invites", eq={"client_id": cid})
    assert (invite["status"], invite.get("used_by")) == ("revogado", None)
    assert w.events() == ["convite_criado", "convite_revogado"]


@pytest.mark.parametrize("store", ["fake"], indirect=True)  # PGlite has one connection: the interleaved test covers it
def test_ac4_concurrent_claims_in_threads_leave_one_account(w):
    cid = w.client()
    token, _ = w.svc.create_invite(ORG_A, cid, actor=None)
    gate, results = threading.Barrier(8), []

    def go() -> None:
        gate.wait()
        try:
            w.svc.claim(who(), token)
            results.append("ok")
        except Exception as exc:  # noqa: BLE001 -- the outcome is what the test compares
            results.append(getattr(exc, "code", repr(exc)))

    threads = [threading.Thread(target=go) for _ in range(8)]
    [t.start() for t in threads], [t.join() for t in threads]
    assert results.count("ok") == 1 and set(results) <= {"ok", "CONVITE_INVALIDO", "CONTA_JA_VINCULADA"}
    assert len(w.store.select("portal_accounts", eq={"client_id": cid})) == 1


def test_one_login_opens_one_client_and_one_client_has_one_login(w):
    cid = w.linked("ana")
    again = w.staff.post(f"/api/portal-admin/clients/{cid}/invite", json={}, headers=w.h("admin"))
    assert (again.status_code, code(again)) == (409, "CONTA_JA_VINCULADA")
    token, _ = w.svc.create_invite(ORG_A, w.client(name="Bia"), actor=None)
    second = w.claim("ana", token)
    assert (second.status_code, code(second)) == (409, "CONTA_JA_VINCULADA")
    # refused before anything was written: the invite still works for the person it was sent to
    assert w.http.post("/api/portal/invites/inspect", json={"token": token}).status_code == 200


def test_an_unconfirmed_email_cannot_claim(w):
    token, _ = w.svc.create_invite(ORG_A, w.client(), actor=None)
    w.login("ana", confirmed=False)
    resp = w.claim("ana", token)
    assert (resp.status_code, code(resp)) == (403, "EMAIL_NAO_CONFIRMADO")


def test_ac1_me_is_always_the_callers_own_client(w):
    w.linked("ana", name="Ana Souza"), w.linked("bia", ORG_B, name="Bia Lima")
    assert w.http.get("/api/portal/me", headers=w.h("ana")).json()["data"]["name"] == "Ana Souza"
    assert w.http.get("/api/portal/me", headers=w.h("bia")).json()["data"]["name"] == "Bia Lima"


@pytest.mark.parametrize("extra", [{"client_id": str(uuid4())}, {"org_id": ORG_B}])
def test_ac1_a_body_naming_a_client_or_an_org_is_refused(w, extra):
    w.linked("ana")
    resp = w.http.post("/api/portal/consent", json={"version": "v1", **extra}, headers=w.h("ana"))
    assert (resp.status_code, code(resp)) == (422, "VALIDATION_ERROR")


def test_consent_is_versioned_and_append_only(w):
    w.linked("ana", consent=False)
    terms = w.http.get("/api/portal/consent", headers=w.h("ana")).json()["data"]
    assert (terms["version"], terms["accepted_at"]) == ("v1", None)
    old = w.http.post("/api/portal/consent", json={"version": "v0"}, headers=w.h("ana"))
    assert (old.status_code, code(old)) == (409, "TERMO_DESATUALIZADO")
    for _ in range(2):  # accepting twice records it once
        me = w.http.post("/api/portal/consent", json={"version": "v1"}, headers=w.h("ana"))
        assert me.status_code == 200 and me.json()["data"]["consent_pending"] is False
    [row] = w.store.select("portal_consents", eq={"org_id": ORG_A})
    assert row["text_sha256"] == w.svc.terms.sha256
    assert w.events().count("termo_aceito") == 1


def test_ac5_an_edited_text_asks_again(w):
    w.linked("ana")
    ana = who(user_id=w.users["ana"][0].id)
    assert w.svc.context_for(ana).client_id
    w.svc.terms = Terms("v1", "Termo", "Texto do termo, mudado.")  # same version, other text
    with pytest.raises(Exception) as err:
        w.svc.context_for(ana)
    assert err.value.code == "TERMO_PENDENTE"


def test_suspension_takes_effect_at_once_and_is_reversible(w):
    cid = w.linked("ana")
    base = f"/api/portal-admin/clients/{cid}"
    assert w.staff.post(f"{base}/suspend", json={}, headers=w.h("admin")).json()["data"]["state"] == "suspensa"
    refused = w.http.get("/api/portal/me", headers=w.h("ana"))
    assert (refused.status_code, code(refused)) == (403, "CONTA_SUSPENSA")
    assert w.staff.post(f"{base}/reactivate", json={}, headers=w.h("admin")).json()["data"]["state"] == "ativa"
    assert w.http.get("/api/portal/me", headers=w.h("ana")).status_code == 200
    assert {"conta_suspensa", "conta_reativada"} <= set(w.events())


@pytest.mark.parametrize("action", ["suspend", "reactivate"])
def test_an_unconfirmed_account_cannot_be_activated_by_the_suspension_routes(w, action):
    cid = w.linked("ana", confirm=False)
    resp = w.staff.post(f"/api/portal-admin/clients/{cid}/{action}", json={}, headers=w.h("admin"))
    assert (resp.status_code, code(resp)) == (409, "ESTADO_INVALIDO")


def test_logout_ends_this_session(w):
    w.linked("ana")
    w.auth.sign_outs.clear()
    resp = w.http.post("/api/portal/logout", json={}, headers=w.h("ana"))
    assert resp.status_code == 204 and "storage" in resp.headers["clear-site-data"]
    assert w.auth.sign_outs == [(w.users["ana"][1], "local")]


def test_access_card_states(w):
    cid = w.client()
    path = f"/api/portal-admin/clients/{cid}/access"
    get = lambda: w.staff.get(path, headers=w.h("staff")).json()["data"]  # noqa: E731
    assert get() == {"state": "sem_acesso", "invite_expires_at": None, "linked_at": None, "email": None, "last_seen_at": None,
                     "claimed_email": None, "claimed_at": None, "closure_requested_at": None}
    _token, expires = w.svc.create_invite(ORG_A, cid, actor=None)
    assert get()["state"] == "convidada" and get()["invite_expires_at"] == expires
    w.clock.at += timedelta(hours=72)
    assert get()["state"] == "sem_acesso"
    w.linked("ana", client=cid)
    w.http.get("/api/portal/me", headers=w.h("ana"))
    card = get()
    assert (card["state"], card["email"], card["claimed_email"]) == ("ativa", "ana@example.com", None)
    assert card["linked_at"] == card["last_seen_at"] == "2026-12-24T09:00:00-03:00"


STAFF_ROUTES = [("GET", "access"), ("POST", "invite"), ("DELETE", "invite"), ("POST", "suspend"), ("POST", "reactivate"),
                ("POST", "access/confirm"), ("POST", "access/reject")]


@pytest.mark.parametrize("method,suffix", STAFF_ROUTES)
def test_staff_routes_gates_and_org_scope(w, method, suffix):
    w.linked("ana")
    path = f"/api/portal-admin/clients/{w.client(name='Bia')}/{suffix}"
    body = {} if method == "POST" else None
    assert w.staff.request(method, path, json=body).status_code == 401
    assert w.staff.request(method, path, json=body, headers=w.h("ana")).status_code == 401  # a patient's login
    if suffix != "access":
        assert w.staff.request(method, path, json=body, headers=w.h("staff")).status_code == 403
    other = w.staff.request(method, path, json=body, headers=w.h("admin-b"))
    assert (other.status_code, code(other)) == (404, "NOT_FOUND")


@pytest.mark.parametrize("method,suffix", [r for r in STAFF_ROUTES if r[1] != "access"])
def test_ac23_platform_support_acting_in_the_clinic_cannot_open_or_close_the_door(w, method, suffix):
    waiting = suffix.startswith("access/")
    if suffix == "invite":
        cid = w.client()
        w.svc.create_invite(ORG_A, cid, actor=None)
    else:
        cid = w.linked("ana", confirm=not waiting)
    if suffix == "reactivate":
        w.svc.set_suspended(ORG_A, cid, True, actor=None)
    before = w.svc.access(ORG_A, cid), w.events()
    path, body = f"/api/portal-admin/clients/{cid}/{suffix}", {} if method == "POST" else None
    assert w.staff.request(method, path, json=body, headers=w.h("support")).status_code == 403
    assert (w.svc.access(ORG_A, cid), w.events()) == before
    assert w.staff.request(method, path, json=body, headers=w.h("admin")).status_code in (200, 201, 204)


def test_every_grant_of_the_reading_right_rings(w):
    for _ in range(2):
        w.svc.grant_clinician(ORG_A, MEMBER_ID, actor=None)  # the second one grants nothing
    w.svc.revoke_clinician(ORG_A, MEMBER_ID, actor=None)
    w.svc.grant_clinician(ORG_A, MEMBER_ID, actor=None)
    rung = w.store.select("portal_notices", eq={"org_id": ORG_A})
    assert [(n["kind"], n["client_id"], n["bell_status"], n["whatsapp_status"]) for n in rung] == [
        ("leitura_autorizada", None, "pendente", "pendente")] * 2


def test_ac14_reading_is_granted_by_name(w):
    path = f"/api/portal-admin/clinicians/{MEMBER_ID}"
    with pytest.raises(Exception) as err:
        w.svc.require_clinician(ORG_A, MEMBER_ID)
    assert err.value.code == "SOMENTE_TERAPEUTA"
    assert w.staff.put(path, json={}).status_code == 401
    assert w.staff.put(path, json={}, headers=w.h("staff")).status_code == 403
    assert w.staff.put(path, json={}, headers=w.h("support")).status_code == 403
    assert w.staff.put(f"/api/portal-admin/clinicians/{uuid4()}", json={}, headers=w.h("admin")).status_code == 404
    for _ in range(2):
        granted = w.staff.put(path, json={}, headers=w.h("admin"))
        assert [g["user_id"] for g in granted.json()["data"]] == [MEMBER_ID]
    w.svc.require_clinician(ORG_A, MEMBER_ID)
    with pytest.raises(Exception):
        w.svc.require_clinician(ORG_B, MEMBER_ID)  # the grant is of one org
    assert w.staff.delete(path, headers=w.h("admin")).json()["data"] == []
    with pytest.raises(Exception):
        w.svc.require_clinician(ORG_A, MEMBER_ID)
    assert w.events() == ["terapeuta_autorizada", "terapeuta_revogada"]


def test_a_failed_batch_stores_nothing(w):
    from noctusai_lib.domain.client_portal.store import insert, update

    with pytest.raises(PortalConflict):
        w.store.apply([
            insert("clinician_grants", {"org_id": ORG_A, "user_id": MEMBER_ID}),
            update("portal_accounts", {"org_id": ORG_A, "client_id": str(uuid4())}, {"photo_path": None}),
        ])
    assert w.store.select("clinician_grants", eq={"org_id": ORG_A}) == []


def test_ac11_no_name_or_token_in_events_or_logs(w, caplog):
    caplog.set_level("DEBUG")
    cid = w.client(name="Nome Secreto")
    token, _ = w.svc.create_invite(ORG_A, cid, actor=None)
    w.login("ana"), w.login("bia")
    w.claim("ana", token), w.claim("bia", token)
    w.svc.confirm_access(ORG_A, cid, actor=None)
    w.http.get("/api/portal/me", headers=w.h("ana"))
    kept = w.store.select("portal_events", eq={"org_id": ORG_A}) + w.store.select("portal_notices", eq={"org_id": ORG_A})
    seen = caplog.text + json.dumps(kept)
    assert not [s for s in (token, token_hash(token), "Nome Secreto", "ana@example.com") if s in seen]


@pytest.mark.parametrize("scope", ["global", "", "todos"])
def test_the_portal_can_never_end_every_session_of_a_login(scope):
    """The provider's own default ends the login's sessions in every product. No portal route needs that."""
    asked = []
    admin = SimpleNamespace(sign_out=lambda token, *, scope: asked.append((token, scope)))
    real = SupabasePortalAuthAdmin(lambda: SimpleNamespace(auth=SimpleNamespace(admin=admin)), lambda: None)
    for allowed in ("local", "others"):
        real.sign_out("t", scope=allowed)
    with pytest.raises(ValueError):
        real.sign_out("t", scope=scope)
    assert asked == [("t", "local"), ("t", "others")]


def test_a_staff_login_only_ever_ends_the_session_it_is_using_here(w):
    uid = w.login("monica")
    w.auth.staff.add(uid)
    token, _ = w.svc.create_invite(ORG_A, w.client(), actor=None)
    assert w.claim("monica", token).status_code == 409
    assert w.http.post("/api/portal/logout", json={}, headers=w.h("monica")).status_code == 204
    assert w.auth.sign_outs == [(w.users["monica"][1], "local")]
