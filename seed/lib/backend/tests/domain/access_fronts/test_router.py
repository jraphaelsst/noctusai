"""The HTTP surface + `require_front`: strict 401 on EVERY route, 403 on admin CRUD, strict 403 from `require_front`, envelopes."""
from __future__ import annotations

from types import SimpleNamespace
from typing import Optional

import pytest
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError

from noctusai_lib.domain.access_fronts import Principal, make_access_fronts_router, make_require_front
from noctusai_lib.primitives.exceptions import (
    AppException,
    app_exception_handler,
    http_exception_handler,
    validation_exception_handler,
)

from .conftest import ADMIN, ORG_A, U1, make_service


class Auth(tuple):
    """`(user, token, org_id)` + `.is_admin` + the caller kind, like `noctusai_seed.organ_auth.OrganAuth` over a host auth."""

    is_admin: bool
    agent_key: Optional[str]


def _auth(authorization: Optional[str] = Header(None)) -> Auth:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")
    kind, who, org, role = authorization.split(" ", 1)[1].split(":")  # "<user|agent|token>:<id>:<org>:<admin|member>"
    out = Auth((SimpleNamespace(id=who if kind == "user" else None), "tok", org))
    out.is_admin = role == "admin"
    out.agent_key = who if kind == "agent" else None
    return out


def _admin(auth: Auth = Depends(_auth)) -> Auth:
    if not auth.is_admin:
        raise HTTPException(status_code=403, detail="Admin only")
    return auth


def _principal(auth: Auth) -> Optional[Principal]:
    if auth.agent_key:
        return Principal("agent", auth.agent_key)
    uid = getattr(auth[0], "id", None)
    return Principal("user", str(uid), is_admin=auth.is_admin) if uid else None


def hdr(who: str = U1, kind: str = "user", role: str = "member", org: str = ORG_A) -> dict:
    return {"Authorization": f"Bearer {kind}:{who}:{org}:{role}"}


ADM = hdr(ADMIN, role="admin")
JULIA = hdr("julia", kind="agent")


@pytest.fixture
def api():
    svc = make_service("fake")
    router = make_access_fronts_router(_auth, _admin, get_service=lambda: svc, resolve_principal=_principal)
    require_front = make_require_front(_auth, get_service=lambda: svc, resolve_principal=_principal, catalog=svc.catalog)
    probe = FastAPI()

    @probe.get("/probe/permutas")
    def read_permutas(_d=Depends(require_front("permutas", "read"))) -> dict:
        return {"ok": True}

    @probe.post("/probe/permutas")
    def write_permutas(_d=Depends(require_front("permutas", "write"))) -> dict:
        return {"ok": True}

    app = FastAPI()
    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(ValidationError, validation_exception_handler)
    app.include_router(router)
    app.include_router(probe.router)
    return SimpleNamespace(svc=svc, client=TestClient(app), router=router, require_front=require_front)


ROUTES = [
    ("get", "/api/frentes/me", None),
    ("get", "/api/frentes/catalogo", None),
    ("put", "/api/frentes/catalogo/permutas", {"ativo": False}),
    ("get", "/api/frentes/perfis", None),
    ("post", "/api/frentes/perfis", {"key": "op", "label": "Op"}),
    ("put", "/api/frentes/perfis/op/frentes/permutas", {"nivel": "read"}),
    ("delete", "/api/frentes/perfis/op/frentes/permutas", None),
    ("get", "/api/frentes/principais", None),
    ("put", f"/api/frentes/principais/user/{U1}", {"profile_key": "op"}),
    ("delete", f"/api/frentes/principais/user/{U1}", None),
    ("get", "/api/frentes/config", None),
    ("put", "/api/frentes/config", {"modo": "observar"}),
    ("get", "/api/frentes/eventos", None),
]
ADMIN_ONLY = [r for r in ROUTES if r[1] != "/api/frentes/me"]


def _call(client, method, path, body, headers=None):
    return getattr(client, method)(path, headers=headers or {}, **({"json": body} if body is not None else {}))


@pytest.mark.parametrize(("method", "path", "body"), ROUTES, ids=[f"{m.upper()} {p[12:]}" for m, p, _ in ROUTES])
def test_every_route_is_unauthenticated_401_strictly(api, method, path, body):
    assert _call(api.client, method, path, body).status_code == 401


@pytest.mark.parametrize(("method", "path", "body"), ADMIN_ONLY, ids=[f"{m.upper()} {p[12:]}" for m, p, _ in ADMIN_ONLY])
def test_admin_crud_is_403_for_a_plain_member(api, method, path, body):
    assert _call(api.client, method, path, body, hdr()).status_code == 403


def test_the_router_declares_the_org_tier(api):
    assert api.router.access_tier == "org"


def test_me_returns_the_documented_shape(api):
    out = api.client.get("/api/frentes/me", headers=hdr())
    assert out.status_code == 200
    data = out.json()["data"]
    assert set(data) == {"modo", "frentes", "is_admin"}
    assert data["modo"] == "desligado" and data["is_admin"] is False
    assert set(data["frentes"][0]) == {"key", "label", "nivel"}
    assert api.client.get("/api/frentes/me", headers=ADM).json()["data"]["is_admin"] is True
    assert api.client.get("/api/frentes/me", headers=JULIA).json()["data"]["frentes"] == []


def test_an_admin_configures_the_whole_model_end_to_end(api):
    c = api.client
    assert c.post("/api/frentes/perfis", json={"key": "operacoes", "label": "Operações"}, headers=ADM).status_code == 201
    assert c.put("/api/frentes/perfis/operacoes/frentes/permutas", json={"nivel": "read"}, headers=ADM).status_code == 200
    assert c.put(f"/api/frentes/principais/user/{U1}", json={"profile_key": "operacoes"}, headers=ADM).status_code == 200
    assert c.put("/api/frentes/config", json={"modo": "aplicar"}, headers=ADM).json()["data"]["modo"] == "aplicar"
    assert c.get("/api/frentes/me", headers=hdr()).json()["data"]["frentes"] == [{"key": "permutas", "label": "Permutas", "nivel": "read"}]
    assert [p["key"] for p in c.get("/api/frentes/perfis", headers=ADM).json()["data"]] == ["operacoes"]
    assert c.get("/api/frentes/principais", headers=ADM).json()["data"][0]["profile_key"] == "operacoes"
    assert c.get("/api/frentes/eventos", headers=ADM).json()["data"][-1]["event"] == "modo_alterado"
    assert c.delete("/api/frentes/perfis/operacoes/frentes/permutas", headers=ADM).status_code == 204
    assert c.delete(f"/api/frentes/principais/user/{U1}", headers=ADM).status_code == 204


def test_bodies_are_strict(api):
    assert api.client.put("/api/frentes/config", json={"modo": "aplicar", "x": 1}, headers=ADM).status_code == 422
    assert api.client.put("/api/frentes/config", json={"modo": "ligado"}, headers=ADM).status_code == 422
    assert api.client.put("/api/frentes/principais/robot/x", json={"profile_key": "op"}, headers=ADM).status_code == 422


# -- require_front ---------------------------------------------------------------------------------------------------


def test_require_front_is_401_strictly_without_credentials(api):
    assert api.client.get("/probe/permutas").status_code == 401
    assert api.client.post("/probe/permutas").status_code == 401


def test_require_front_lets_users_through_while_the_mode_is_off(api):
    assert api.client.post("/probe/permutas", headers=hdr()).status_code == 200


def test_require_front_denies_an_agent_with_no_profile_403_even_while_the_mode_is_off(api):
    resp = api.client.get("/probe/permutas", headers=JULIA)
    assert resp.status_code == 403
    assert resp.json()["error"]["code"] == "frente_negada"


def test_require_front_is_403_for_an_authenticated_caller_with_no_principal(api):
    assert api.client.get("/probe/permutas", headers=hdr("x", kind="token")).status_code == 403


def test_require_front_enforces_the_level_in_aplicar(api):
    svc = api.svc
    adm = Principal("user", ADMIN, is_admin=True)
    svc.seed_catalog(ORG_A, actor=adm)
    svc.create_profile(ORG_A, "op", "Op", actor=adm)
    svc.grant(ORG_A, "op", "permutas", "read", actor=adm)
    svc.link_principal(ORG_A, Principal("user", U1), "op", actor=adm)
    svc.link_principal(ORG_A, Principal("agent", "julia"), "op", actor=adm)
    svc.set_modo(ORG_A, "aplicar", actor=adm)
    assert api.client.get("/probe/permutas", headers=hdr()).status_code == 200
    assert api.client.post("/probe/permutas", headers=hdr()).status_code == 403
    assert api.client.get("/probe/permutas", headers=JULIA).status_code == 200
    assert api.client.post("/probe/permutas", headers=JULIA).status_code == 403
    assert api.client.post("/probe/permutas", headers=ADM).status_code == 200


def test_require_front_refuses_a_front_outside_the_catalog_at_mount_time(api):
    with pytest.raises(ValueError, match="catalog"):
        api.require_front("nao_existe", "read")
    with pytest.raises(ValueError):
        api.require_front("permutas", "admin")
