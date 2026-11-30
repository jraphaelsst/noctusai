"""Shared fixtures of the work-queue organ tests.

`ledger_env` is parametrized: the SAME conformance tests run against the Fake ledger and against the Supabase ledger driving
the real RPCs on PGlite (PG16/WASM, the migration applied TWICE). The real leg skips visibly when node / the harness is
missing -- a skip is not a pass.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any, Callable

import pytest

from noctusai_lib.domain.work_queue import (
    FakeWorkQueueLedger,
    Principal,
    SupabaseWorkQueueLedger,
    WorkQueueConfig,
    WorkQueueService,
    build_work_queue_store,
    work_queue_migration,
)
from noctusai_lib.testing.pglite import PgliteClient, pglite_available

SCHEMA = "wqx"
CFG = WorkQueueConfig(schema=SCHEMA)
ORG = "5b0e8f7a-1c2d-4e3f-9a8b-7c6d5e4f3a2b"
OTHER_ORG = "9d1c2b3a-4e5f-4a6b-8c7d-0e1f2a3b4c5d"
USER = Principal("user", "11111111-1111-4111-8111-111111111111")
JULIA = Principal("agent", "julia")
GHOST = Principal("user", "not-a-member")

PRELUDE = (
    f"CREATE SCHEMA IF NOT EXISTS {SCHEMA};\n"
    "CREATE OR REPLACE FUNCTION public.current_org_id_for(text) RETURNS uuid LANGUAGE sql STABLE AS $$ SELECT NULL::uuid $$;"
)


def demanda_row(**over: Any) -> dict:
    return {"origem": "whatsapp", "solicitante_tipo": "cliente", "descricao": "Cliente pediu a 2a via do boleto",
            "frente": "sistemas_controle", "nivel": 2, **over}


def valid_principal(_org: str, p: Principal) -> bool:
    return p != GHOST


@dataclass
class LedgerEnv:
    kind: str
    ledger: Any
    demandas: Callable[[str], list[dict]]
    eventos: Callable[[str, str], list[dict]]
    db: Any = None


def _real_db() -> PgliteClient:
    db = PgliteClient(SCHEMA)
    db.exec(PRELUDE)
    sql = work_queue_migration(CFG, SCHEMA)
    db.exec(sql)
    db.exec(sql)  # forward-safe: a second apply is a no-op, never an error
    return db


@pytest.fixture(scope="module")
def real_db():
    if not pglite_available():
        pytest.skip("PGlite unavailable (node / mcp/noctusai/node/node_modules) - the real-Postgres leg did not run")
    db = _real_db()
    yield db
    db.close()


@pytest.fixture(params=["fake", "real"])
def ledger_env(request) -> LedgerEnv:
    if request.param == "fake":
        store = build_work_queue_store(CFG, use_fake=True)
        assert isinstance(store.ledger, FakeWorkQueueLedger)
        return LedgerEnv(
            "fake", store.ledger,
            demandas=lambda org: store.tables.select("demandas", org),
            eventos=lambda org, did=None: store.tables.select("events", org, eq={"demanda_id": did} if did else None,
                                                             order=[("seq", False)]),
        )
    db = request.getfixturevalue("real_db")

    def evs(org: str, did: str = None) -> list[dict]:
        where = f" AND demanda_id = '{did}'" if did else ""
        return db.query(f"SELECT * FROM {SCHEMA}.dem_events WHERE org_id = '{org}'{where} ORDER BY seq")

    return LedgerEnv(
        "real", SupabaseWorkQueueLedger(db, CFG),
        demandas=lambda org: db.query(f"SELECT * FROM {SCHEMA}.dem_demandas WHERE org_id = '{org}'"),
        eventos=evs, db=db,
    )


@pytest.fixture
def org() -> str:
    """A fresh org per test: the real database is shared by the module, so isolation is by org."""
    return str(uuid.uuid4())


@pytest.fixture
def fake_store():
    return build_work_queue_store(CFG, use_fake=True)


@pytest.fixture
def service(fake_store) -> WorkQueueService:
    return WorkQueueService(fake_store, CFG, principal_validator=valid_principal)
