"""Harness for the Suporte organ: DI seams only (auth dependency, the Fake store) -- nothing is monkeypatched."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional
from uuid import uuid4

import pytest
from fastapi import FastAPI, Header, HTTPException
from fastapi.testclient import TestClient

from noctusai_lib.domain.suporte import (
    FakeSuporteStore, Perfil, create_suporte_router, create_suporte_triagem_router,
)
from noctusai_lib.primitives.exceptions import AppException, app_exception_handler, http_exception_handler

ORG_A, ORG_B = str(uuid4()), str(uuid4())
MEMBRO_A, COLEGA_A, ADMIN_A, MEMBRO_B, EQUIPE = (str(uuid4()) for _ in range(5))

#: bearer token -> (user_id, org_id). The platform-admin token is separate (its own gate).
TOKENS = {"membro-a": (MEMBRO_A, ORG_A), "colega-a": (COLEGA_A, ORG_A), "admin-a": (ADMIN_A, ORG_A), "membro-b": (MEMBRO_B, ORG_B)}
ADMIN_TOKENS = {"equipe": (EQUIPE, ORG_A)}


def hdr(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _auth(authorization: Optional[str] = Header(None)):
    token = (authorization or "").removeprefix("Bearer ").strip()
    if token not in TOKENS:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return TOKENS[token]


def _platform_admin(authorization: Optional[str] = Header(None)):
    token = (authorization or "").removeprefix("Bearer ").strip()
    if token in TOKENS:
        raise HTTPException(status_code=403, detail="Restrito a administradores da plataforma NoctusAI")
    if token not in ADMIN_TOKENS:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return ADMIN_TOKENS[token]


@dataclass
class Harness:
    client: TestClient
    store: FakeSuporteStore


@pytest.fixture
def harness() -> Harness:
    store = FakeSuporteStore()
    for uid, org, nome, role in ((MEMBRO_A, ORG_A, "Ana", "member"), (COLEGA_A, ORG_A, "Caio", "member"),
                                 (ADMIN_A, ORG_A, "Dona A", "owner"), (MEMBRO_B, ORG_B, "Bia", "member"),
                                 (EQUIPE, ORG_A, "Equipe Noctus", "owner")):
        store.add_perfil(Perfil(user_id=uid, org_id=org, nome=nome, email=f"{nome.split()[0].lower()}@x.com", org_role=role))
    store.admins = [EQUIPE]
    app = FastAPI()
    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.include_router(create_suporte_router(
        product_slug="core", store=store, auth_dependency=_auth,
        org_id_from_auth=lambda a: a[1], user_id_from_auth=lambda a: a[0]))
    app.include_router(create_suporte_triagem_router(
        product_slug="core", store=store, platform_admin_dependency=_platform_admin, user_id_from_auth=lambda a: a[0]))
    return Harness(TestClient(app), store)


def abrir(h: Harness, token: str = "membro-a", **extra) -> dict:
    body = {"titulo": "Não consigo salvar", "descricao": "Ao clicar em salvar nada acontece.", **extra}
    r = h.client.post("/api/suporte/chamados", json=body, headers=hdr(token))
    assert r.status_code == 201, r.text
    return r.json()["data"]
