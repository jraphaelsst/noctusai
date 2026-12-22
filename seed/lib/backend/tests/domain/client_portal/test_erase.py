"""S10 / AC16: erasing a client's texts, photo and access. Her record, her sessions and her money stay."""
from __future__ import annotations

from datetime import timedelta
from io import BytesIO

import pytest
from PIL import Image

from noctusai_lib.primitives.exceptions import AppException
from noctusai_lib.primitives.tasks import run_coro_sync
from noctusai_lib.security.field_crypto import AberturaFalhou, CofreFragmentado

from .conftest import ORG_A

REQUESTS = "/api/portal/reschedule"


def erase(w, cid: str, who: str = "admin"):
    return w.staff.delete(f"/api/portal-admin/clients/{cid}/portal-data", headers=w.h(who))


def photos(w, cid: str) -> list[str]:
    return run_coro_sync(lambda: w.storage.list_keys(bucket="photos", prefix=f"{ORG_A}/{cid}/"))


def busy_client(w, name: str = "ana") -> str:
    """A client with a photo, a charged session, a consent and an open request she wrote."""
    cid = w.linked(name)
    out = BytesIO()
    Image.new("RGB", (8, 8)).save(out, "PNG")
    assert w.http.put("/api/portal/me/photo", files={"file": ("f.png", out.getvalue(), "image/png")}, headers=w.h(name)).status_code == 200
    s = w.clients.create_session(ORG_A, cid, {"starts_at": w.clock.at + timedelta(days=3), "duration_min": 50, "price_cents": 20000})
    assert w.http.post(REQUESTS, json={"session_id": str(s["id"]), "preference_text": "à noite"}, headers=w.h(name)).status_code == 201
    return cid


def test_ac16_nothing_she_wrote_no_photo_and_no_link_remain(w):
    cid, other = busy_client(w), busy_client(w, "bia")
    [before] = w.store.select("reschedule_requests", eq={"org_id": ORG_A, "client_id": cid})
    user = w.users["ana"][0].id
    assert erase(w, cid).status_code == 204
    for table in ("portal_accounts", "portal_invites", "portal_notices"):
        assert w.store.select(table, eq={"org_id": ORG_A, "client_id": cid}) == [], table
        assert w.store.select(table, eq={"org_id": ORG_A, "client_id": other}), table
    assert photos(w, cid) == [] and len(photos(w, other)) == 1
    [request] = w.store.select("reschedule_requests", eq={"org_id": ORG_A, "client_id": cid})
    assert (request["status"], request["preference_text"]) == ("cancelada", None)
    [consent] = w.store.select("portal_consents", eq={"org_id": ORG_A, "client_id": cid})
    assert consent["user_id"] is None and consent["version"] == "v1"
    kept = w.store.select("portal_events", eq={"org_id": ORG_A, "client_id": cid})
    assert [e["kind"] for e in kept] == ["acesso_apagado"]
    everything = str([w.store.select(t, eq={"org_id": ORG_A}) for t in ("portal_events", "portal_consents", "portal_accounts", "portal_invites")])
    assert user not in everything
    refused = w.http.get("/api/portal/me", headers=w.h("ana"))
    assert (refused.status_code, refused.json()["error"]["code"]) == (403, "SEM_VINCULO")
    assert w.clients.get(ORG_A, cid)["name"] == "Ana" and len(w.clients.store.sessions_of_clients(ORG_A, [cid])) == 1
    with pytest.raises((AberturaFalhou, CofreFragmentado)):  # the token a backup still holds
        w.res.sealer.open(ORG_A, "reschedule_requests", str(before["id"]), "preference_text", before["preference_text"])


def test_erasing_again_is_harmless_and_she_can_be_invited_again(w):
    cid = busy_client(w)
    assert [erase(w, cid).status_code for _ in range(2)] == [204, 204]
    assert w.linked("ana2", client=cid) == cid


@pytest.mark.parametrize("who,status", [("staff", 403), ("support", 403), ("admin-b", 404), ("nobody", 401)])
def test_only_an_admin_of_her_clinic_erases(w, who, status):
    cid = busy_client(w)
    assert erase(w, cid, who).status_code == status
    assert w.store.select("portal_accounts", eq={"org_id": ORG_A, "client_id": cid})


# -- the ordinary delete (AC24) ----------------------------------------------------------------------


def refused(w, cid: str) -> None:
    with pytest.raises(AppException) as err:
        w.clients.delete(ORG_A, cid)
    assert (err.value.status_code, err.value.code) == (409, "TEM_DADOS_NO_PORTAL")
    assert "Apagar anotações e acesso" in err.value.message
    assert w.clients.get(ORG_A, cid)


def test_ac24_a_client_with_a_portal_is_not_deleted_before_her_data_is_erased(w):
    cid = busy_client(w)
    refused(w, cid)
    assert len(photos(w, cid)) == 1 and w.http.get("/api/portal/me", headers=w.h("ana")).status_code == 200
    assert erase(w, cid).status_code == 204
    [session] = w.clients.store.sessions_of_clients(ORG_A, [cid])
    assert session  # her record stays until the staff delete it as they always did
    w.clients.delete(ORG_A, cid)
    assert w.clients.store.get_client(ORG_A, cid) is None


@pytest.mark.parametrize("left", ["account", "photo", "vault"])
def test_ac24_any_one_of_them_is_enough(w, left):
    cid = w.client()
    if left == "account":
        w.linked("ana", client=cid, confirm=False)
    elif left == "photo":
        run_coro_sync(lambda: w.storage.put(bucket="photos", key=f"{ORG_A}/{cid}/old.png", data=b"x", content_type="image/png"))
    else:
        w.res.sealer.seal(ORG_A, cid, "reschedule_requests", cid, {"reply_text": "oi"})
    refused(w, cid)
    assert erase(w, cid).status_code == 204
    w.clients.delete(ORG_A, cid)


def test_ac24_a_client_who_never_had_a_portal_is_deleted_as_before(w):
    cid, other = w.client(), w.linked("bia")
    w.svc.create_invite(ORG_A, cid, actor=None)  # an unused link is not her data
    w.clients.delete(ORG_A, cid)
    assert w.clients.store.get_client(ORG_A, cid) is None and w.clients.get(ORG_A, other)


def test_ac24_the_vault_is_looked_up_without_the_master_keys(w):
    """An ordinary delete must not stop working because this server has no encryption keys."""
    from noctusai_lib.domain.client_portal import ClientSealer
    from noctusai_lib.security.field_crypto import ChavesIndisponiveis, FakeKeyStore

    def no_keys():
        raise ChavesIndisponiveis("no keys here")

    keys = FakeKeyStore()
    assert ClientSealer(no_keys, "x", key_store=lambda: keys).has_vault(ORG_A, w.client()) is False
