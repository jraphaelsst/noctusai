"""Harness of the client portal suite.

The SAME suite runs on both stores: `fake` (in memory) and `pg` -- the Real store against a real Postgres (PGlite) with
the organ's own rendered DDL, so every UNIQUE, CHECK, grant and the `portal_apply` transaction are the ones production
runs. The clock, the auth provider and the login
validator are the service's own injected seams; nothing of ours is patched.
"""
from __future__ import annotations

import base64
import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from typing import Any, Optional
from uuid import uuid4

import pytest
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.testclient import TestClient

from noctusai_lib.domain.client_portal import (
    PORTAL_TABLES, CalendarService, ClientPortalConfig, ClientPortalService, ClientSealer, FakePortalAuthAdmin, FakePortalStore, PhotoBox, PortalHeadersMiddleware, RescheduleService,
    SupabasePortalStore, Terms, client_portal_ddl, create_portal_access_admin_router, create_portal_identity_routers,
    create_portal_calendar_admin_router, create_portal_profile_router, create_portal_sessions_router,
    make_require_patient,
)
from noctusai_lib.domain.clients import (
    ClientsConfig, ClientsService, FakeClientsStore, SessionStatus, SupabaseClientsStore, clients_migration,
)
from noctusai_lib.domain.finance import FakeFinanceBooking
from noctusai_lib.integrations.storage import FakeStorageBackend
from noctusai_lib.primitives.exceptions import AppException, app_exception_handler, http_exception_handler, validation_exception_handler
from noctusai_lib.security.field_crypto import ChavesMestras, FakeKeyStore, FieldCrypto, gerar_arquivo_chaves
from noctusai_lib.testing.auth_schema import AUTH_LOGIN_TABLES_SQL
from noctusai_lib.testing.pglite import PgliteClient, PgliteRestClient, pglite_available

ORG_A = "5b0e8f7a-1c2d-4e3f-9a8b-7c6d5e4f3a2b"
ORG_B = "9c8d7e6f-5a4b-4c3d-8e2f-1a0b9c8d7e6f"
SCHEMA = "portalx"
TERMS = Terms("v1", "Termo", "Texto do termo.")
#: Monday 2026-12-21 12:00 UTC = 09:00 in São Paulo
T0 = datetime(2026, 12, 21, 12, 0, tzinfo=timezone.utc)
CLIENTS_CFG = ClientsConfig(
    noun_singular="Paciente", noun_plural="Pacientes", timezone="America/Sao_Paulo", horizon_weeks=1, schedule_min_lead_days=1,
    session_statuses=(
        SessionStatus("agendada", "Agendada", "primary"), SessionStatus("realizada", "Realizada", "success", billable=True),
        SessionStatus("falta", "Falta", "destructive", billable=True), SessionStatus("cancelada_paciente", "Cancelada", "muted"),
        SessionStatus("remarcada", "Remarcada", "warning"),
    ),
)


class Clock:
    def __init__(self) -> None:
        self.at = T0

    def __call__(self) -> datetime:
        return self.at


@pytest.fixture(scope="session")
def pg_db():
    if not pglite_available():
        pytest.skip("PGlite unavailable (npm ci in mcp/noctusai/node)")
    with PgliteClient(SCHEMA) as db:
        # the default privileges production has: a new table is born readable by every logged-in browser
        db.exec(f"""CREATE SCHEMA {SCHEMA};
            ALTER DEFAULT PRIVILEGES IN SCHEMA {SCHEMA} GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO authenticated;
            ALTER DEFAULT PRIVILEGES IN SCHEMA {SCHEMA} GRANT ALL ON TABLES TO service_role;
            ALTER DEFAULT PRIVILEGES IN SCHEMA {SCHEMA} GRANT ALL ON SEQUENCES TO authenticated;
            CREATE TABLE IF NOT EXISTS public.noctus_users (id uuid PRIMARY KEY);
            CREATE OR REPLACE FUNCTION public.current_org_id_for(text) RETURNS uuid LANGUAGE sql AS 'SELECT NULL::uuid';""")
        db.exec(AUTH_LOGIN_TABLES_SQL)
        db.exec(clients_migration(SCHEMA, CLIENTS_CFG))
        db.exec(client_portal_ddl(SCHEMA))
        yield db


@pytest.fixture(params=["fake", "pg"])
def store(request):
    if request.param == "fake":
        return FakePortalStore(FakeClientsStore())
    db = request.getfixturevalue("pg_db")
    db.exec("TRUNCATE " + ", ".join(f"{SCHEMA}.{t}" for t in (*PORTAL_TABLES, "clients", "client_events")) + " CASCADE")
    return SupabasePortalStore(PgliteRestClient(db))


@pytest.fixture
def clock() -> Clock:
    return Clock()


def jwt(sub: str, at: datetime, method: str = "password") -> str:
    """An (unsigned) access token as the auth provider would issue it; the validator seam already vouched for it."""
    claims = {"sub": sub, "session_id": str(uuid4()), "amr": [{"method": method, "timestamp": int(at.timestamp())}]}
    return "h." + base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=") + ".s"


@dataclass
class World:
    store: Any
    clock: Clock
    clients: ClientsService
    svc: ClientPortalService
    auth: FakePortalAuthAdmin
    storage: FakeStorageBackend
    res: RescheduleService
    #: login name -> (user, token)
    users: dict = field(default_factory=dict)
    http: Optional[TestClient] = None
    staff: Optional[TestClient] = None

    def client(self, org: str = ORG_A, name: str = "Ana", **data: Any) -> str:
        return str(self.clients.create(org, {"name": name, **data})["id"])

    def login(self, name: str, *, confirmed: bool = True, created: Optional[datetime] = None, method: str = "password",
              providers: tuple[str, ...] = ("email",)) -> str:
        """A login of the auth provider, created a minute from now unless said otherwise (i.e. after any invite)."""
        uid = self.users[name][0].id if name in self.users else str(uuid4())
        self.auth.emails[uid] = f"{name}@example.com"
        self.users[name] = (SimpleNamespace(
            id=uid, email=f"{name}@example.com", email_confirmed_at="2026-12-20T00:00:00Z" if confirmed else None,
            created_at=created or self.clock.at + timedelta(minutes=1), identities=[SimpleNamespace(provider=p) for p in providers],
        ), jwt(uid, self.clock.at, method))
        return uid

    def portal_local(self, value: Any) -> Optional[str]:
        return self.svc.local(value)

    def h(self, name: str) -> dict:
        return {"Authorization": f"Bearer {name}"}

    def claim(self, name: str, token: str):
        return self.http.post("/api/portal/invites/claim", json={"token": token}, headers=self.h(name))

    def linked(self, login: str, org: str = ORG_A, *, confirm: bool = True, consent: bool = True, client: Optional[str] = None, **data: Any) -> str:
        """A client with a linked login, through the real invite + claim + confirmation; returns the client id."""
        cid = client or self.client(org, name=data.pop("name", login.title()), **data)
        invite, _ = self.svc.create_invite(org, cid, actor=None)
        self.login(login)
        assert self.claim(login, invite).status_code == 200
        if confirm:
            self.svc.confirm_access(org, cid, actor=None)
            if consent:
                assert self.http.post("/api/portal/consent", json={"version": "v1"}, headers=self.h(login)).status_code == 200
        return cid

    def events(self, org: str = ORG_A) -> list[str]:
        """The kinds recorded, sorted (the test clock stands still, so there is no order in time to read)."""
        return sorted(r["kind"] for r in self.store.select("portal_events", eq={"org_id": org}))


def handlers(app: FastAPI) -> FastAPI:
    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    return app


STAFF_ID, MEMBER_ID = str(uuid4()), str(uuid4())


def staff_auth(authorization: Optional[str] = Header(None)) -> tuple:
    if authorization not in ("Bearer staff", "Bearer admin", "Bearer admin-b", "Bearer support"):
        raise HTTPException(status_code=401, detail="Not authenticated")
    return SimpleNamespace(id=STAFF_ID, role=authorization), "tok", ORG_B if authorization.endswith("-b") else ORG_A


def staff_admin(a: tuple = Depends(staff_auth)) -> tuple:
    if a[0].role == "Bearer staff":
        raise HTTPException(status_code=403, detail="restrito a administradores")
    return a


def own_org_admin(a: tuple = Depends(staff_admin)) -> tuple:
    if a[0].role == "Bearer support":
        raise HTTPException(status_code=403, detail="suporte")
    return a


@pytest.fixture
def w(store, clock) -> World:
    # the clients organ on the SAME database as the portal: a batch of ours writes its rows too
    rows = store.clients if isinstance(store, FakePortalStore) else SupabaseClientsStore(store._client, CLIENTS_CFG)
    clients = ClientsService(rows, CLIENTS_CFG, FakeFinanceBooking(), clock=clock,
                             delete_guard=lambda org_id, client_id: svc.refuse_client_delete(org_id, client_id, sealer))
    auth, storage = FakePortalAuthAdmin(), FakeStorageBackend()
    svc = ClientPortalService(store, clients, ClientPortalConfig(), TERMS, auth, photos=PhotoBox(storage, "photos"), clock=clock)
    crypto = FieldCrypto(FakeKeyStore(), ChavesMestras.from_value(gerar_arquivo_chaves()))
    sealer = ClientSealer(lambda: crypto, SCHEMA)

    def reschedule() -> RescheduleService:  # as production does: one per request, over whatever store `svc` has now
        return RescheduleService(CalendarService(svc), sealer)

    world = World(store, clock, clients, svc, auth, storage, reschedule())

    def login_auth(authorization: Optional[str] = Header(None)) -> tuple:
        found = world.users.get((authorization or "").removeprefix("Bearer "))
        if found is None:
            raise HTTPException(status_code=401, detail="Not authenticated")
        return found

    gates = make_require_patient(login_auth, lambda: svc)
    app = handlers(FastAPI())
    for r in create_portal_identity_routers(gates=gates, service_factory=lambda: svc, config=svc.config, clinic_name="Clínica"):
        app.include_router(r)
    app.include_router(create_portal_profile_router(gates=gates, service_factory=lambda: svc, config=svc.config, clinic_name="Clínica"))
    app.include_router(create_portal_sessions_router(gates=gates, reschedule_factory=reschedule, config=svc.config))
    app.add_middleware(PortalHeadersMiddleware, prefix="/api/portal", csp="default-src 'self'")
    world.http = TestClient(app)
    admin_app = handlers(FastAPI())
    admin_app.include_router(create_portal_access_admin_router(
        service_factory=lambda: svc, get_current_user_org=staff_auth, require_org_admin_dep=staff_admin,
        require_own_org_admin=own_org_admin, is_member=lambda org, uid: (org, uid) == (ORG_A, MEMBER_ID),
        portal_url="https://portal.example/", sealer=sealer))
    admin_app.include_router(create_portal_calendar_admin_router(
        reschedule_factory=reschedule, get_current_user_org=staff_auth, require_org_admin_dep=staff_admin))
    world.staff = TestClient(admin_app)
    return world
