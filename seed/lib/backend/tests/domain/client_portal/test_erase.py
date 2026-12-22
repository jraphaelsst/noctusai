"""S10 / AC16: erasing a client's texts, photo and access. Her record, her sessions and her money stay."""
from __future__ import annotations

from datetime import timedelta
from io import BytesIO

import pytest
from PIL import Image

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
