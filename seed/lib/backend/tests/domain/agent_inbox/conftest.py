"""Harness for the agent-inbox suite. ONE contract, three ledgers:

* `fake`  -- the in-memory ledger;
* `real`  -- the Supabase adapter over an RPC-shaped client backed by the Fake's logic (exercises the adapter's error translation);
* `sql`   -- the Supabase adapter over the REAL `ain_*` SQL on PGlite (`PgliteClient.rpc`), reads included: the service contract
  runs against the generated database objects themselves, not against a second implementation of them.

Time is data: every call carries the test's `Clock`, nothing is patched.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from typing import Any, Optional

import pytest

from noctusai_lib.domain.agent_inbox import (
    AgentInboxConfig,
    AgentInboxService,
    FakeSendDecider,
    FakeSendSink,
    HandlerResult,
    LeaseLost,
    SupabaseInboxLedger,
    build_agent_inbox_store,
)
from noctusai_lib.domain.agent_inbox.errors import (
    ApprovalNotFound, HopLimitReached, LedgerInvalid, PepperRequired, RunAlreadyFinished, SourceConflict, RunNotFound, SendNotAllowed, TimerCapReached, TimerNotFound,
)
from noctusai_lib.domain.agent_inbox import sql as S
from noctusai_lib.domain.agent_inbox.store import AgentInboxStore
from noctusai_lib.domain.agent_inbox.sql import agent_inbox_migration
from noctusai_lib.domain.approvals import ApprovalService, ApprovalsConfig, build_approvals_store
from noctusai_lib.testing.pglite import PgliteClient, pglite_available

ORG_A = "5b0e8f7a-1c2d-4e3f-9a8b-7c6d5e4f3a2b"
ORG_B = "9c8d7e6f-5a4b-4c3d-8e2f-1a0b9c8d7e6f"
U1 = "11111111-1111-4111-8111-111111111111"
AGENT = "watch"
SUBJECT = "customer-1"
PEPPER = "test-pepper-0123456789"
SCHEMA = "ainx"

_TEXT = {
    "LeaseLost": S.ERR_STALE_LEASE, "RunNotFound": S.ERR_RUN_NOT_FOUND, "RunAlreadyFinished": S.ERR_ALREADY_FINISHED,
    "TimerCapReached": S.ERR_TIMER_CAP, "TimerNotFound": S.ERR_TIMER_NOT_FOUND, "ApprovalNotFound": S.ERR_APPROVAL_NOT_FOUND,
    "SendNotAllowed": S.ERR_SEND_NOT_ALLOWED, "SwitchOff": S.ERR_SWITCH_OFF, "LedgerInvalid": S.ERR_INVALID,
    "SourceConflict": S.ERR_SOURCE_CONFLICT, "PepperRequired": S.ERR_PEPPER, "HopLimitReached": S.ERR_HOP_LIMIT,
}
_ERRORS = (LeaseLost, RunNotFound, RunAlreadyFinished, TimerCapReached, TimerNotFound, ApprovalNotFound, SendNotAllowed, LedgerInvalid, SourceConflict, HopLimitReached, PepperRequired)


class RpcClient:
    """`client.rpc("ain_x", {"p_org", "p_row"}).execute().data`, answered by the Fake ledger; refusals surface as the RPC's error text."""

    def __init__(self, fake: Any) -> None:
        self._fake = fake

    def rpc(self, name: str, params: dict):
        method = getattr(self._fake, name.removeprefix("ain_"))
        try:
            data = method(params["p_org"], params["p_row"])
        except _ERRORS as exc:
            raise RuntimeError('{"message":"%s"}' % (str(exc) or _TEXT[type(exc).__name__])) from exc
        return SimpleNamespace(execute=lambda: SimpleNamespace(data=data))


class Clock:
    def __init__(self) -> None:
        self.now = datetime(2026, 12, 7, 12, 0, 0, tzinfo=timezone.utc)

    def __call__(self) -> datetime:
        return self.now

    def advance(self, seconds: float = 0, **kw: float) -> datetime:
        self.now += timedelta(seconds=seconds, **kw)
        return self.now


@dataclass
class Env:
    svc: AgentInboxService
    cfg: AgentInboxConfig
    clock: Clock
    approvals: ApprovalService
    sink: FakeSendSink
    decider: FakeSendDecider
    _n: int = field(default=0)
    pg: Any = None

    def enable(self, org: str = ORG_A, agent: str = AGENT, **kw: Any) -> None:
        kw.setdefault("send_mode", "auto")  # the contract tests exercise sending; the default mode (quiet) has its own tests
        self.svc.set_switch(org, agent, True, actor=U1, reason="test", **kw)

    def receive(self, source_id: Optional[str] = None, *, org: str = ORG_A, agent: str = AGENT, subject: str = SUBJECT, kind: str = "alert",
                source: str = "platform", hop: int = 0, payload: Optional[dict] = None):
        """Receive one event; the clock moves one second first so batch order is deterministic."""
        self.clock.advance(1)
        self._n += 1
        return self.svc.receive(org, agent, subject, kind=kind, source=source, source_id=source_id or f"e{self._n}", hop=hop,
                                payload=payload or {"n": self._n})

    def quiet_handler(self, ctx) -> HandlerResult:
        return HandlerResult(text="looked, nothing to say")


PRELUDE = f"""
CREATE SCHEMA IF NOT EXISTS {SCHEMA};
CREATE OR REPLACE FUNCTION public.current_org_id_for(text) RETURNS uuid LANGUAGE sql STABLE AS $$ SELECT NULL::uuid $$;
"""


class LockedPglite(PgliteClient):
    """One PGlite connection shared by test threads: a request/response pair is atomic (the bridge pipe is not re-entrant)."""

    def __init__(self, schema: str) -> None:
        self._io = threading.RLock()
        super().__init__(schema)

    def _send(self, req: dict) -> Any:
        with self._io:
            return super()._send(req)


class SqlTables:
    """Read side of the contract over the real tables (the service only SELECTs; every write goes through an RPC)."""

    def __init__(self, client: PgliteClient, cfg: AgentInboxConfig) -> None:
        self._c, self._cfg = client, cfg

    def select(self, table: str, org_id: str, *, eq: Optional[dict] = None, in_: Optional[dict] = None, is_null=(), order=(),
               limit: Optional[int] = None, **unsupported: Any) -> list[dict]:
        assert not unsupported, f"SqlTables does not implement {sorted(unsupported)}"
        params: list[Any] = [str(org_id)]
        where = ["org_id = $1::uuid"]
        for col, val in (eq or {}).items():
            if val is None:
                where.append(f"{col} IS NULL")
            else:
                params.append(val)
                where.append(f"{col}::text = ${len(params)}::text")
        for col, vals in (in_ or {}).items():
            params.append([str(v) for v in vals])
            where.append(f"{col}::text = ANY(${len(params)}::text[])")
        where += [f"{col} IS NULL" for col in is_null]
        sql = f"SELECT * FROM {SCHEMA}.{self._cfg.table(table)} WHERE " + " AND ".join(where)
        if order:
            sql += " ORDER BY " + ", ".join(f"{c} {'DESC' if d else 'ASC'}" for c, d in order)
        if limit is not None:
            sql += f" LIMIT {int(limit)}"
        return self._c.query(sql, params)


def build_env(*, mode: str, **cfg_kw: Any) -> Env:
    cfg_kw.setdefault("lease_clock", "host")  # the tests drive a fake clock; the DB-clock default has its own test
    cfg_kw.setdefault("retry_backoff_s", 0.0)  # no backoff unless a test asks for it
    cfg = AgentInboxConfig(schema=SCHEMA, **({"tombstone_pepper": PEPPER} | cfg_kw))
    store = build_agent_inbox_store(cfg, use_fake=True)
    pg = None
    if mode == "real":
        store = replace(store, ledger=SupabaseInboxLedger(RpcClient(store.ledger), cfg))
    elif mode == "sql":
        if not pglite_available():
            pytest.skip("PGlite unavailable - the real-SQL contract did not run")
        pg = LockedPglite(SCHEMA)
        pg.exec(PRELUDE + agent_inbox_migration(cfg))
        store = AgentInboxStore(SqlTables(pg, cfg), SupabaseInboxLedger(pg, cfg))
    clock, sink, decider = Clock(), FakeSendSink(), FakeSendDecider()
    acfg = ApprovalsConfig(schema="aprx")
    approvals = ApprovalService(build_approvals_store(acfg, use_fake=True), acfg)
    svc = AgentInboxService(store, cfg, approvals=approvals, decider=decider, sink=sink, clock=clock)
    env = Env(svc, cfg, clock, approvals, sink, decider)
    env.pg = pg
    return env


@pytest.fixture(params=["fake", "real", "sql"])
def kind(request) -> str:
    return request.param


@pytest.fixture
def env(kind):
    made: list[Env] = []

    def build(**cfg_kw: Any) -> Env:
        made.append(build_env(mode=kind, **cfg_kw))
        return made[-1]

    yield build()
    for e in made:
        if e.pg is not None:
            e.pg.close()


@pytest.fixture
def make_env(kind):
    """`make_env(max_attempts=2, ...)` -- the same three ledgers with other limits."""
    made: list[Env] = []

    def build(**cfg_kw: Any) -> Env:
        made.append(build_env(mode=kind, **cfg_kw))
        return made[-1]

    yield build
    for e in made:
        if e.pg is not None:
            e.pg.close()
