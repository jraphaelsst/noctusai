"""Harness of the two apps: the REAL `build_portal_app` and the REAL staff routers, handed their collaborators through
`PortalWiring` (nothing of ours is patched). `p.http` is the patients' host, `p.staff` the clinic's.

Every test runs on both stores: in memory, and the Real one against a real Postgres (PGlite) with the product's own
DDL, so the constraints and the transactions are production's."""
from __future__ import annotations

import base64
import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Optional
from uuid import uuid4

import pytest
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.testclient import TestClient

from noctusai_lib.domain.client_portal import (
    PORTAL_TABLES, CalendarService, ClientPortalService, ClientSealer, FakePortalAuthAdmin, FakePortalStore, PhotoBox,
    RescheduleService, client_portal_ddl, make_require_patient,
)
from noctusai_lib.domain.clients import ClientsService, FakeClientsStore, SupabaseClientsStore, clients_migration, create_clients_router
from noctusai_lib.domain.finance import FakeFinanceBooking
from noctusai_lib.integrations.storage import FakeStorageBackend
from noctusai_lib.primitives.exceptions import AppException, app_exception_handler, http_exception_handler, validation_exception_handler
from noctusai_lib.security.field_crypto import ChavesMestras, FakeKeyStore, FieldCrypto, carregar_registro, gerar_arquivo_chaves
from noctusai_lib.testing.auth_schema import AUTH_LOGIN_TABLES_SQL
from noctusai_lib.testing.migrations import migration_path
from noctusai_lib.testing.pglite import PgliteClient, PgliteRestClient, pglite_available
from noctusai_seed.rate_limit import create_product_limiter

from app.config import settings
from app.crm import CLIENTS_CONFIG
from app.portal.diary import DiaryService
from app.portal.diary_sql import DIARY_TABLE
from app.portal.staff import build_staff_routers, client_delete_guard
from app.portal.terms import TERMS
from app.portal.wiring import PORTAL_CONFIG, SENSITIVE_COLUMNS, PortalWiring, portal_store
from app.services.clients_service import SCHEMA

ORG_A = "5b0e8f7a-1c2d-4e3f-9a8b-7c6d5e4f3a2b"
ORG_B = "9c8d7e6f-5a4b-4c3d-8e2f-1a0b9c8d7e6f"
#: Monday 2026-12-21 12:00 UTC = 09:00 in São Paulo
T0 = datetime(2026, 12, 21, 12, 0, tzinfo=timezone.utc)
ANY_ID = "6f1d9d0e-0000-4000-8000-000000000001"
MIGRATIONS = Path(__file__).resolve().parents[2] / "migrations"
#: name -> (id, home org, admin). `suporte` is NoctusAI: it reaches the clinic's org without belonging to it.
STAFF = {"monica": (str(uuid4()), ORG_A, True), "socia": (str(uuid4()), ORG_A, True), "secretaria": (str(uuid4()), ORG_A, False),
         "suporte": (str(uuid4()), ORG_B, True)}


class CoreDb:
    """The one read the staff gates make of the shared user table: whose home org is this?"""

    def table(self, name: str) -> "CoreDb":
        assert name == "noctus_users", name
        return CoreDb()

    def select(self, *_: Any) -> "CoreDb":
        return self

    def limit(self, _: int) -> "CoreDb":
        return self

    def eq(self, _: str, uid: str) -> "CoreDb":
        self._uid = uid
        return self

    def execute(self) -> Any:
        return SimpleNamespace(data=[{"org_id": org, "org_role": "admin", "role": None} for i, org, _ in STAFF.values() if i == self._uid])


def staff_auth(authorization: Optional[str] = Header(None)) -> tuple:
    who = STAFF.get((authorization or "").removeprefix("Bearer "))
    if who is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return SimpleNamespace(id=who[0], admin=who[2]), "tok", ORG_A


def staff_admin(a: tuple = Depends(staff_auth)) -> tuple:
    if not a[0].admin:
        raise HTTPException(status_code=403, detail="restrito a administradores")
    return a


def staff_app(wiring: PortalWiring, clients_store: Any) -> FastAPI:
    app = FastAPI()
    for exc, handler in ((AppException, app_exception_handler), (HTTPException, http_exception_handler),
                         (RequestValidationError, validation_exception_handler)):
        app.add_exception_handler(exc, handler)
    core = CoreDb()
    for r in build_staff_routers(wiring, auth=staff_auth, admin=staff_admin, get_core_client=lambda: core):
        app.include_router(r)
    app.include_router(create_clients_router(  # as `mount_clients` does in `app.main`
        store_factory=lambda: clients_store, get_current_user_org=staff_auth, admin_dependency=staff_admin, config=CLIENTS_CONFIG,
        delete_guard=client_delete_guard(wiring)))
    return app


@pytest.fixture(scope="session")
def pg_db():
    if not pglite_available():
        pytest.skip("PGlite unavailable (npm ci in mcp/noctusai/node)")
    with PgliteClient(SCHEMA) as db:
        db.exec(f"""CREATE SCHEMA {SCHEMA};
            ALTER DEFAULT PRIVILEGES IN SCHEMA {SCHEMA} GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO authenticated;
            ALTER DEFAULT PRIVILEGES IN SCHEMA {SCHEMA} GRANT ALL ON TABLES TO service_role;
            CREATE TABLE IF NOT EXISTS public.noctus_users (id uuid PRIMARY KEY);
            CREATE OR REPLACE FUNCTION public.current_org_id_for(text) RETURNS uuid LANGUAGE sql AS 'SELECT NULL::uuid';""")
        db.exec(AUTH_LOGIN_TABLES_SQL)
        db.exec(clients_migration(SCHEMA, CLIENTS_CONFIG))
        db.exec(client_portal_ddl(SCHEMA))
        diary = migration_path(MIGRATIONS, "diary").read_text(encoding="utf-8")
        db.exec(diary)
        db.exec(diary)  # a migration can be applied twice
        yield db


@pytest.fixture(params=["fake", "pg"])
def store(request):
    if request.param == "fake":
        return FakePortalStore(FakeClientsStore(), extra_tables=(DIARY_TABLE,))
    db = request.getfixturevalue("pg_db")
    db.exec("TRUNCATE " + ", ".join(f"{SCHEMA}.{t}" for t in (DIARY_TABLE, *PORTAL_TABLES, "clients", "client_events")) + " CASCADE")
    return portal_store(PgliteRestClient(db))


class Clock:
    def __init__(self) -> None:
        self.at = T0

    def __call__(self) -> datetime:
        return self.at


@dataclass
class Portal:
    clock: Clock
    store: Any
    clients: ClientsService
    svc: ClientPortalService
    auth: FakePortalAuthAdmin
    wiring: PortalWiring
    users: dict = field(default_factory=dict)
    http: Optional[TestClient] = None
    staff: Optional[TestClient] = None
    staff_ids: dict = field(default_factory=lambda: {n: v[0] for n, v in STAFF.items()})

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
def p(tmp_path, store) -> Portal:
    from app.portal_main import build_portal_app

    (tmp_path / "index.html").write_text("<html></html>")
    clock = Clock()
    rows = store.clients if isinstance(store, FakePortalStore) else SupabaseClientsStore(store._client, CLIENTS_CONFIG)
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
                          reschedule_factory=lambda: RescheduleService(CalendarService(svc), sealer),
                          diary_factory=lambda: DiaryService(svc, sealer), sealer=sealer)
    portal = Portal(clock, store, clients, svc, auth, wiring, users)
    portal.http = TestClient(build_portal_app(wiring, spa_dir=str(tmp_path), rate_limiter=create_product_limiter(settings)), raise_server_exceptions=False)
    portal.staff = TestClient(staff_app(wiring, rows), raise_server_exceptions=False)
    svc.grant_clinician(ORG_A, STAFF["monica"][0], actor=None)
    return portal
