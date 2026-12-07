"""Harness for the agent-inbox suite. ONE contract, two ledgers: the Fake, and the Real one driven through an RPC-shaped client.

The Real ledger only talks `client.rpc(name, params).execute().data`; `RpcClient` is that surface backed by the Fake's logic and
raising the SAME error text the SQL RPCs raise, so the Real adapter's error translation is exercised without Postgres (the SQL
itself is replayed on a real Postgres in `test_sql.py`). Time is data: every call carries the test's `Clock`, nothing is patched.
"""
from __future__ import annotations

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
    ApprovalNotFound, LedgerInvalid, RunAlreadyFinished, RunNotFound, SendNotAllowed, TimerCapReached, TimerNotFound,
)
from noctusai_lib.domain.agent_inbox import sql as S
from noctusai_lib.domain.approvals import ApprovalService, ApprovalsConfig, build_approvals_store

ORG_A = "5b0e8f7a-1c2d-4e3f-9a8b-7c6d5e4f3a2b"
ORG_B = "9c8d7e6f-5a4b-4c3d-8e2f-1a0b9c8d7e6f"
U1 = "11111111-1111-4111-8111-111111111111"
AGENT = "watch"
SUBJECT = "customer-1"
SCHEMA = "ainx"

_TEXT = {
    "LeaseLost": S.ERR_STALE_LEASE, "RunNotFound": S.ERR_RUN_NOT_FOUND, "RunAlreadyFinished": S.ERR_ALREADY_FINISHED,
    "TimerCapReached": S.ERR_TIMER_CAP, "TimerNotFound": S.ERR_TIMER_NOT_FOUND, "ApprovalNotFound": S.ERR_APPROVAL_NOT_FOUND,
    "SendNotAllowed": S.ERR_SEND_NOT_ALLOWED, "LedgerInvalid": S.ERR_INVALID,
}
_ERRORS = (LeaseLost, RunNotFound, RunAlreadyFinished, TimerCapReached, TimerNotFound, ApprovalNotFound, SendNotAllowed, LedgerInvalid)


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

    def enable(self, org: str = ORG_A, agent: str = AGENT, **kw: Any) -> None:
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


def build_env(*, fake: bool, **cfg_kw: Any) -> Env:
    cfg = AgentInboxConfig(schema=SCHEMA, **cfg_kw)
    store = build_agent_inbox_store(cfg, use_fake=True)
    if not fake:
        store = replace(store, ledger=SupabaseInboxLedger(RpcClient(store.ledger), cfg))
    clock, sink, decider = Clock(), FakeSendSink(), FakeSendDecider()
    acfg = ApprovalsConfig(schema="aprx")
    approvals = ApprovalService(build_approvals_store(acfg, use_fake=True), acfg)
    svc = AgentInboxService(store, cfg, approvals=approvals, decider=decider, sink=sink, clock=clock)
    return Env(svc, cfg, clock, approvals, sink, decider)


@pytest.fixture(params=["fake", "real"])
def kind(request) -> str:
    return request.param


@pytest.fixture
def env(kind) -> Env:
    return build_env(fake=kind == "fake")


@pytest.fixture
def make_env(kind):
    """`make_env(max_attempts=2, ...)` -- the same pair of ledgers with other limits."""
    return lambda **cfg_kw: build_env(fake=kind == "fake", **cfg_kw)
