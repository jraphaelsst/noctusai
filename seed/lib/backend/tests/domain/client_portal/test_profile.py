"""Her own data: what she may change, what the staff learn about it, and the photo."""
from __future__ import annotations

import asyncio
import io

import pytest
from PIL import Image

from noctusai_lib.domain.client_portal import client_portal_migration, photo_bucket

from .conftest import ORG_A

ME, PHOTO = "/api/portal/me", "/api/portal/me/photo"


def picture(fmt: str = "JPEG", *, exif: bool = False) -> bytes:
    im, buf = Image.new("RGB", (8, 8), "red"), io.BytesIO()
    extra = {}
    if exif:
        tags = Image.Exif()
        tags[0x010E] = "rua da Ana, 10"
        extra["exif"] = tags
    im.save(buf, fmt, **extra)
    return buf.getvalue()


def send(w, raw: bytes, who: str = "ana"):
    return w.http.put(PHOTO, files={"file": ("x.bin", raw, "image/jpeg")}, headers=w.h(who))


def test_s7_a_profile_edit_says_which_fields_changed_and_tells_the_clinic(w):
    cid = w.linked("ana", name="Ana", phone="11999990000")
    r = w.http.patch(ME, json={"name": "Ana Maria", "phone": "(11) 98888-7777", "birth_date": "1990-05-04"}, headers=w.h("ana"))
    assert r.status_code == 200
    assert {k: r.json()["data"][k] for k in ("name", "phone", "birth_date")} == {"name": "Ana Maria", "phone": "+5511988887777", "birth_date": "1990-05-04"}
    assert w.clients.get(ORG_A, cid)["name"] == "Ana Maria"
    [ev] = w.store.select("portal_events", eq={"org_id": ORG_A, "kind": "perfil_alterado"})
    assert ev["data"] == {"campos": ["birth_date", "name", "phone"]}
    [told] = w.store.select("portal_notices", eq={"org_id": ORG_A, "kind": "perfil_alterado"})
    assert (told["bell_status"], told["whatsapp_status"]) == ("pendente", "nao_se_aplica")


def test_an_edit_that_changes_nothing_records_nothing(w):
    w.linked("ana", name="Ana", birth_date="1990-05-04")
    assert w.http.patch(ME, json={"name": "Ana", "birth_date": "1990-05-04"}, headers=w.h("ana")).status_code == 200
    assert "perfil_alterado" not in w.events()


@pytest.mark.parametrize("body", [
    {"email": "outra@example.com"}, {"notes": "x"}, {"client_id": "x"}, {"name": None}, {"name": "  "}, {"phone": "12"}, {"birth_date": "2030-01-01"},
])
def test_what_she_cannot_change(w, body):
    cid = w.linked("ana")
    before = w.clients.get(ORG_A, cid)
    assert w.http.patch(ME, json=body, headers=w.h("ana")).status_code == 422
    assert w.clients.get(ORG_A, cid) == before


def test_ac1_an_edit_reaches_only_her_own_record(w):
    w.linked("ana")
    bia = w.linked("bia")
    w.http.patch(ME, json={"name": "Outra"}, headers=w.h("ana"))
    assert w.clients.get(ORG_A, bia)["name"] == "Bia"


@pytest.mark.parametrize("method,path", [("PATCH", ME), ("PUT", PHOTO), ("DELETE", PHOTO), ("POST", ME + "/closure-request")])
def test_ac3_ac5_the_profile_needs_a_login_and_the_consent(w, method, path):
    body = {"files": {"file": ("x", picture())}} if method == "PUT" else {"json": {}}
    if method == "DELETE":
        body = {}
    assert w.http.request(method, path, **body).status_code == 401
    w.linked("ana", consent=False)
    r = w.http.request(method, path, headers=w.h("ana"), **body)
    assert (r.status_code, r.json()["error"]["code"]) == (403, "TERMO_PENDENTE")


def stored(w) -> dict:
    """path -> bytes of everything in the bucket."""
    async def read():
        keys = await w.storage.list_keys(bucket="photos")
        return {k: (await w.storage.get(bucket="photos", key=k)).data for k in keys}

    return asyncio.run(read())


@pytest.mark.parametrize("fmt,ext", [("JPEG", "jpg"), ("PNG", "png"), ("WEBP", "webp")])
def test_a_photo_is_stored_without_metadata_under_her_own_path(w, fmt, ext):
    cid = w.linked("ana")
    r = send(w, picture(fmt, exif=True))
    assert r.status_code == 200 and r.json()["data"]["photo_url"]
    [(path, blob)] = stored(w).items()
    assert path.startswith(f"{ORG_A}/{cid}/") and path.endswith(ext)
    assert b"rua da Ana" not in blob and not Image.open(io.BytesIO(blob)).getexif()


def test_a_new_photo_replaces_the_file_and_removing_it_leaves_nothing(w):
    w.linked("ana")
    send(w, picture())
    first = set(stored(w))
    send(w, picture("PNG"))
    assert len(stored(w)) == 1 and not first & set(stored(w))
    r = w.http.delete(PHOTO, headers=w.h("ana"))
    assert r.json()["data"]["photo_url"] is None and not stored(w)
    assert w.events().count("foto_alterada") == 3


@pytest.mark.parametrize("raw", [b"", b"GIF89a" + b"0" * 40, b"\xff\xd8\xff nao e foto", b"\xff\xd8\xff" + b"0" * (5 * 1024 * 1024)])
def test_what_is_not_a_photo_is_refused(w, raw):
    w.linked("ana")
    r = send(w, raw)
    assert (r.status_code, r.json()["error"]["code"]) == (422, "FOTO_INVALIDA")
    assert not stored(w)


def test_a_closure_request_is_recorded_once(w):
    cid = w.linked("ana")
    access = f"/api/portal-admin/clients/{cid}/access"
    assert w.staff.get(access, headers=w.h("staff")).json()["data"]["closure_requested_at"] is None
    assert w.http.get(ME, headers=w.h("ana")).json()["data"]["closure_requested_at"] is None
    for _ in range(2):
        assert w.http.post(ME + "/closure-request", json={}, headers=w.h("ana")).status_code == 204
    assert w.events().count("encerramento_pedido") == 1
    assert len(w.store.select("portal_notices", eq={"org_id": ORG_A, "kind": "encerramento_pedido"})) == 1
    assert w.staff.get(access, headers=w.h("staff")).json()["data"]["closure_requested_at"] == "2026-12-21T09:00:00-03:00"
    assert w.http.get(ME, headers=w.h("ana")).json()["data"]["closure_requested_at"] == "2026-12-21T09:00:00-03:00"


def test_the_photo_bucket_is_private():
    sql = client_portal_migration("clinica")
    assert f"VALUES ('{photo_bucket('clinica')}', '{photo_bucket('clinica')}', false)" in sql
