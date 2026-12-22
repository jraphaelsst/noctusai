"""Harness of the patients' app: the REAL `build_portal_app` over in-memory stores, handed in through `PortalWiring`
(nothing of ours is patched). `p.http` is the patients' host."""
from __future__ import annotations

import base64
import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from typing import Any, Optional
from uuid import uuid4

import pytest
from fastapi import Header, HTTPException
from fastapi.testclient import TestClient

from noctusai_lib.domain.client_portal import (
    CalendarService, ClientPortalService, ClientSealer, FakePortalAuthAdmin, FakePortalStore, PhotoBox, RescheduleService,
    make_require_patient,
)
from noctusai_lib.domain.clients import ClientsService, FakeClientsStore
from noctusai_lib.domain.finance import FakeFinanceBooking
from noctusai_lib.integrations.storage import FakeStorageBackend
from noctusai_lib.security.field_crypto import ChavesMestras, FakeKeyStore, FieldCrypto, carregar_registro, gerar_arquivo_chaves

from app.crm import CLIENTS_CONFIG
from app.portal.terms import TERMS
from app.portal.wiring import PORTAL_CONFIG, SENSITIVE_COLUMNS, PortalWiring
from app.services.clients_service import SCHEMA

ORG_A = "5b0e8f7a-1c2d-4e3f-9a8b-7c6d5e4f3a2b"
ORG_B = "9c8d7e6f-5a4b-4c3d-8e2f-1a0b9c8d7e6f"
#: Monday 2026-12-21 12:00 UTC = 09:00 in São Paulo
T0 = datetime(2026, 12, 21, 12, 0, tzinfo=timezone.utc)


class Clock:
    def __init__(self) -> None:
        self.at = T0

    def __call__(self) -> datetime:
        return self.at


@dataclass
class Portal:
    clock: Clock
    store: FakePortalStore
    clients: ClientsService
    svc: ClientPortalService
    auth: FakePortalAuthAdmin
    wiring: PortalWiring
    users: dict = field(default_factory=dict)
    http: Optional[TestClient] = None

    def h(self, name: str) -> dict:
        return {"Authorization": f"Bearer {name}"}

    def login(self, name: str) -> str:
        uid = str(uuid4())
        claims = {"sub": uid, "amr": [{"method": "password", "timestamp": int(self.clock.at.timestamp())}]}
        token = "h." + base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=") + ".s"
        self.users[name] = (SimpleNamespace(
            id=uid, email=f"{name}@example.com", email_confirmed_at="2026-12-20T00:00:00Z",
            created_at=self.clock.at + timedelta(minutes=1), identities=[SimpleNamespace(provider="email")]), token)
        self.auth.emails[uid] = f"{name}@example.com"
        return uid

    def call(self, name: str, method: str, path: str, body: Any = None):
        return self.http.request(method, f"/api/portal{path}", json=body, headers=self.h(name))

    def patient(self, name: str, org: str = ORG_A, *, consent: bool = True, **data: Any) -> str:
        """A patient with a confirmed login; returns the client id."""
        cid = str(self.clients.create(org, {"name": name.title(), **data})["id"])
        token, _ = self.svc.create_invite(org, cid, actor=None)
        self.login(name)
        assert self.call(name, "POST", "/invites/claim", {"token": token}).status_code == 200
        self.svc.confirm_access(org, cid, actor=None)
        if consent:
            assert self.call(name, "POST", "/consent", {"version": TERMS.version}).status_code == 200
        return cid


@pytest.fixture
def p(tmp_path) -> Portal:
    from app.portal_main import build_portal_app

    (tmp_path / "index.html").write_text("<html></html>")
    clock = Clock()
    rows = FakeClientsStore()
    store = FakePortalStore(rows)
    clients = ClientsService(rows, CLIENTS_CONFIG, FakeFinanceBooking(), clock=clock)
    auth = FakePortalAuthAdmin()
    svc = ClientPortalService(store, clients, PORTAL_CONFIG, TERMS, auth, photos=PhotoBox(FakeStorageBackend(), "photos"), clock=clock)
    users: dict = {}

    def login_auth(authorization: Optional[str] = Header(None)) -> tuple:
        found = users.get((authorization or "").removeprefix("Bearer "))
        if found is None:
            raise HTTPException(status_code=401, detail="Not authenticated")
        return found

    crypto = FieldCrypto(FakeKeyStore(), ChavesMestras.from_value(gerar_arquivo_chaves()), registro=carregar_registro(SENSITIVE_COLUMNS))
    sealer = ClientSealer(lambda: crypto, SCHEMA)
    wiring = PortalWiring(service_factory=lambda: svc, gates=make_require_patient(login_auth, lambda: svc), portal_url="https://portal.example",
                          reschedule_factory=lambda: RescheduleService(CalendarService(svc), sealer), sealer=sealer)
    portal = Portal(clock, store, clients, svc, auth, wiring, users)
    portal.http = TestClient(build_portal_app(wiring, spa_dir=str(tmp_path)))
    return portal
