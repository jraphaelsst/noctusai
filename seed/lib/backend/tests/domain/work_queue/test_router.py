"""The HTTP surface over the Fake store: strict 401 (no principal) / strict 403 (principal without the frente, or not admin),
404 for a foreign id, 422 for an unknown body field, the frente-filtered list + diary, and each intent as a POST action."""
from __future__ import annotations

from typing import Optional

import pytest
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError

from noctusai_lib.domain.work_queue import (
    FrontAccess,
    FrontSet,
    WorkQueueContext,
    WorkQueueService,
    build_work_queue_store,
    make_work_queue_router,
)
from noctusai_lib.primitives.exceptions import AppException, app_exception_handler, http_exception_handler, validation_exception_handler

from .conftest import CFG, ORG, OTHER_ORG, demanda_row, valid_principal

#: bearer token -> (org, principal kind, principal id, admin, frente grants or None = every frente)
TOKENS = {
    "admin": (ORG, "user", "u-admin", True, None),
    "juridico": (ORG, "user", "u-jur", False, {"juridico": "write", "sistemas_controle": "read"}),
    "leitor": (ORG, "user", "u-leitor", False, {"juridico": "read"}),
    "julia": (ORG, "agent", "julia", False, {"juridico": "write", "sistemas_controle": "write"}),
    "outra-org": (OTHER_ORG, "user", "u-x", True, None),
}


def _auth(authorization: Optional[str] = Header(None)) -> tuple:
    token = (authorization or "").removeprefix("Bearer ")
    if token not in TOKENS:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return TOKENS[token]


def _admin(auth: tuple = Depends(_auth)) -> tuple:
    if not auth[3]:
        raise HTTPException(status_code=403, detail="Admin only")
    return auth


def _fronts(auth: tuple = Depends(_auth)) -> FrontAccess:
    return FrontSet.from_grants(auth[4])


def _ctx(auth: tuple) -> WorkQueueContext:
    return WorkQueueContext(org_id=auth[0], ator_kind=auth[1], ator_id=auth[2], is_admin=auth[3])


@pytest.fixture
def client() -> TestClient:
    store = build_work_queue_store(CFG, use_fake=True)
    svc = WorkQueueService(store, CFG, principal_validator=valid_principal)
    app = FastAPI()
    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(ValidationError, validation_exception_handler)
    app.include_router(make_work_queue_router(CFG, _auth, _admin, front_access=_fronts, resolve_context=_ctx,
                                              get_service=lambda _ctx: svc))
    return TestClient(app)


def H(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _create(client, token="admin", **over) -> dict:
    r = client.post("/api/demandas", json=demanda_row(**over), headers=H(token))
    assert r.status_code == 201, r.text
    return r.json()["data"]


ROUTES = [
    ("get", "/api/demandas", None), ("get", "/api/demandas/minhas", None), ("get", "/api/demandas/diario", None),
    ("get", "/api/demandas/niveis", None), ("patch", "/api/demandas/niveis/1", {"rotulo": "Agora"}),
    ("post", "/api/demandas", demanda_row()), ("get", "/api/demandas/{id}", None), ("get", "/api/demandas/{id}/eventos", None),
    ("post", "/api/demandas/{id}/triar", {"nivel": 1}),
    ("post", "/api/demandas/{id}/atribuir", {"responsavel": {"kind": "user", "id": "u2"}}),
    ("post", "/api/demandas/{id}/reatribuir", {"responsavel": {"kind": "user", "id": "u2"}}),
    ("post", "/api/demandas/{id}/definir_proxima_acao", {"proxima_acao": "x"}),
    ("post", "/api/demandas/{id}/aguardar_terceiro", {}), ("post", "/api/demandas/{id}/registrar_retorno", {"retorno": "x"}),
    ("post", "/api/demandas/{id}/cobrar_retorno", {}), ("post", "/api/demandas/{id}/concluir", None),
    ("post", "/api/demandas/{id}/reabrir", None), ("post", "/api/demandas/{id}/cancelar", None),
    ("post", "/api/demandas/{id}/propor_agente", {"aprovacao_ref": "apr-1"}),
]


@pytest.mark.parametrize("method,path,body", ROUTES, ids=[f"{m} {p}" for m, p, _ in ROUTES])
@pytest.mark.parametrize("headers", [{}, H("forged")], ids=["no-token", "bad-token"])
def test_every_route_is_a_strict_401_without_a_principal(client, method, path, body, headers):
    did = _create(client)["id"]
    r = getattr(client, method)(path.format(id=did), headers=headers, **({"json": body} if body is not None else {}))
    assert r.status_code == 401


@pytest.mark.parametrize("method,path,body", [r for r in ROUTES if "{id}" in r[1]], ids=lambda v: str(v))
def test_a_principal_without_the_frente_is_a_strict_403(client, method, path, body):
    did = _create(client, frente="financeiro")["id"]  # nobody but the admin has `financeiro`
    r = getattr(client, method)(path.format(id=did), headers=H("juridico"), **({"json": body} if body is not None else {}))
    assert r.status_code == 403
    assert r.json()["error"]["code"] == "frente_negada"


def test_read_grant_reads_but_never_writes(client):
    did = _create(client, frente="juridico")["id"]
    assert client.get(f"/api/demandas/{did}", headers=H("leitor")).status_code == 200
    r = client.post(f"/api/demandas/{did}/concluir", headers=H("leitor"))
    assert r.status_code == 403 and r.json()["error"]["code"] == "frente_negada"
    r = client.post("/api/demandas", json=demanda_row(frente="juridico"), headers=H("leitor"))
    assert r.status_code == 403


def test_triage_into_a_frente_needs_write_there_too(client):
    did = _create(client, frente="juridico")["id"]
    r = client.post(f"/api/demandas/{did}/triar", json={"frente": "sistemas_controle"}, headers=H("juridico"))
    assert r.status_code == 403  # `juridico` may only READ sistemas_controle
    r = client.post(f"/api/demandas/{did}/triar", json={"frente": "sistemas_controle"}, headers=H("julia"))
    assert r.status_code == 200 and r.json()["data"]["frente"] == "sistemas_controle"


def test_the_level_settings_write_is_admin_only(client):
    assert client.patch("/api/demandas/niveis/1", json={"rotulo": "Agora"}, headers=H("juridico")).status_code == 403
    r = client.patch("/api/demandas/niveis/1", json={"rotulo": "Agora", "prazo_padrao_segundos": None}, headers=H("admin"))
    assert r.status_code == 200 and r.json()["data"]["rotulo"] == "Agora" and r.json()["data"]["prazo_padrao_segundos"] is None
    assert [n["nivel"] for n in client.get("/api/demandas/niveis", headers=H("juridico")).json()["data"]] == [1, 2, 3, 4]


def test_list_shows_only_readable_frentes_and_filters(client):
    a = _create(client, frente="juridico", nivel=1)
    _create(client, frente="sistemas_controle", nivel=2)
    _create(client, frente="financeiro", nivel=2)
    r = client.get("/api/demandas", headers=H("juridico"))
    assert r.status_code == 200 and {d["frente"] for d in r.json()["data"]} == {"juridico", "sistemas_controle"}
    assert len(client.get("/api/demandas", headers=H("admin")).json()["data"]) == 3
    r = client.get("/api/demandas", params={"frente": "juridico", "nivel": 1}, headers=H("juridico"))
    assert [d["id"] for d in r.json()["data"]] == [a["id"]]
    assert client.get("/api/demandas", params={"frente": "financeiro"}, headers=H("juridico")).status_code == 403
    assert client.get("/api/demandas", params={"situacao": "bogus"}, headers=H("admin")).status_code == 422


def test_responsavel_filter_mine_and_situacao(client):
    did = _create(client, frente="juridico")["id"]
    client.post(f"/api/demandas/{did}/atribuir", json={"responsavel": {"kind": "agent", "id": "julia"}}, headers=H("admin"))
    _create(client, frente="juridico")
    assert [d["id"] for d in client.get("/api/demandas/minhas", headers=H("julia")).json()["data"]] == [did]
    r = client.get("/api/demandas", params={"responsavel_kind": "agent", "responsavel_id": "julia"}, headers=H("admin"))
    assert [d["id"] for d in r.json()["data"]] == [did]
    client.post(f"/api/demandas/{did}/concluir", headers=H("julia"))
    assert client.get("/api/demandas/minhas", headers=H("julia")).json()["data"] == []
    r = client.get("/api/demandas/minhas", params={"situacao": "concluido"}, headers=H("julia"))
    assert [d["id"] for d in r.json()["data"]] == [did]


def test_overdue_filter(client):
    late = _create(client, prazo="2020-01-01T00:00:00Z")
    _create(client, prazo="2099-01-01T00:00:00Z")
    r = client.get("/api/demandas", params={"atrasadas": "true"}, headers=H("admin"))
    assert [d["id"] for d in r.json()["data"]] == [late["id"]]


def test_foreign_and_missing_ids_are_404(client):
    did = _create(client)["id"]
    assert client.get(f"/api/demandas/{did}", headers=H("outra-org")).status_code == 404
    assert client.post(f"/api/demandas/{did}/concluir", headers=H("outra-org")).status_code == 404
    assert client.get("/api/demandas/00000000-0000-4000-8000-000000000000", headers=H("admin")).status_code == 404


def test_strict_bodies_refuse_unknown_fields(client):
    r = client.post("/api/demandas", json={**demanda_row(), "situacao": "concluido"}, headers=H("admin"))
    assert r.status_code == 422
    did = _create(client)["id"]
    assert client.post(f"/api/demandas/{did}/triar", json={"situacao": "x"}, headers=H("admin")).status_code == 422


def test_intent_actions_map_refusals_onto_http(client):
    did = _create(client, frente="juridico")["id"]
    r = client.post(f"/api/demandas/{did}/cobrar_retorno", headers=H("julia"))
    assert r.status_code == 409 and r.json()["error"]["code"] == "transicao_invalida"
    r = client.post(f"/api/demandas/{did}/atribuir", json={"responsavel": {"kind": "user", "id": "not-a-member"}}, headers=H("julia"))
    assert r.status_code == 422 and r.json()["error"]["code"] == "responsavel_invalido"
    r = client.post(f"/api/demandas/{did}/propor_agente", json={"aprovacao_ref": "apr-1"}, headers=H("juridico"))
    assert r.status_code == 422 and r.json()["error"]["code"] == "ator_invalido"
    r = client.post(f"/api/demandas/{did}/propor_agente", json={"aprovacao_ref": "apr-1"}, headers=H("julia"))
    assert r.status_code == 200 and r.json()["data"]["aprovacao_ref"] == "apr-1"


def test_events_and_diary(client):
    did = _create(client, frente="juridico")["id"]
    client.post(f"/api/demandas/{did}/aguardar_terceiro", headers=H("julia"))
    client.post(f"/api/demandas/{did}/registrar_retorno", json={"retorno": "ok"}, headers=H("julia"))
    _create(client, frente="financeiro")
    evs = client.get(f"/api/demandas/{did}/eventos", headers=H("juridico")).json()["data"]
    assert [e["evento"] for e in evs] == ["criada", "aguardando_terceiro", "retorno_registrado"]
    assert evs[1]["ator_kind"] == "agent" and evs[1]["ator_id"] == "julia"
    diario = client.get("/api/demandas/diario", headers=H("juridico")).json()["data"]
    assert [e["evento"] for e in diario["eventos"]] == ["criada", "aguardando_terceiro", "retorno_registrado"]  # no financeiro
    assert len(client.get("/api/demandas/diario", headers=H("admin")).json()["data"]["eventos"]) == 4
    assert client.get("/api/demandas/diario", params={"dia": "2001-01-01"}, headers=H("admin")).json()["data"]["eventos"] == []


def test_the_router_refuses_to_build_without_a_frente_gate():
    with pytest.raises(ValueError, match="front_access"):
        make_work_queue_router(CFG, _auth, _admin, front_access=None, resolve_context=_ctx, get_service=lambda c: None)
