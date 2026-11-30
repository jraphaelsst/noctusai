"""Harness for the access-fronts suite. ONE contract, two ledgers: the Fake, and the Real one driven through an RPC-shaped client.

The Real ledger only talks `client.rpc(name, params).execute().data`; `RpcClient` is that surface backed by the Fake's logic and
raising the SAME error text the SQL RPCs raise, so the Real adapter's translation is exercised without Postgres (the SQL itself
is replayed on a real Postgres in `test_sql.py`). No monkeypatching: every seam is the organ's own DI.
"""
from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace

import pytest

from noctusai_lib.domain.access_fronts import (
    AccessFrontsConfig,
    AccessFrontsService,
    FakeAccessFrontsLedger,
    FrontSpec,
    LedgerRefusal,
    SupabaseAccessFrontsLedger,
    build_access_fronts_store,
)
from noctusai_lib.domain.access_fronts.sql import DECIDE_RPC, INTENT_RPCS

ORG_A = "5b0e8f7a-1c2d-4e3f-9a8b-7c6d5e4f3a2b"
ORG_B = "9c8d7e6f-5a4b-4c3d-8e2f-1a0b9c8d7e6f"
U1 = "11111111-1111-4111-8111-111111111111"
U2 = "22222222-2222-4222-8222-222222222222"
ADMIN = "33333333-3333-4333-8333-333333333333"
SCHEMA = "afx"

CATALOG = (
    FrontSpec("leads_followup", "Follow-up de leads"),
    FrontSpec("permutas", "Permutas"),
    FrontSpec("juridico", "Jurídico"),
)


class RpcClient:
    """`client.rpc("af_<intent>" | "af_decidir", {...}).execute().data`, answered by the Fake ledger."""

    def __init__(self, fake: FakeAccessFrontsLedger) -> None:
        self._fake = fake
        self._by_rpc = {rpc: intent for intent, rpc in INTENT_RPCS.items()}
        self.calls: list[str] = []

    def rpc(self, name: str, params: dict):
        self.calls.append(name)
        try:
            if name == DECIDE_RPC:
                data = self._fake.decide(params["p_org"], params["p_kind"], params["p_id"], params["p_front"], params["p_nivel"],
                                         params["p_is_admin"])
            else:
                data = self._fake.record(params["p_org"], self._by_rpc[name], params["p_row"])
        except LedgerRefusal as exc:
            raise RuntimeError('{"message":"%s"}' % exc.code) from exc
        return SimpleNamespace(execute=lambda: SimpleNamespace(data=data))


def make_service(kind: str = "fake", catalog=CATALOG) -> AccessFrontsService:
    cfg = AccessFrontsConfig(schema=SCHEMA)
    store = build_access_fronts_store(cfg, use_fake=True)
    if kind == "real":
        store = replace(store, ledger=SupabaseAccessFrontsLedger(RpcClient(store.ledger), cfg))
    return AccessFrontsService(store, cfg, catalog=catalog)


@pytest.fixture(params=["fake", "real"])
def service(request) -> AccessFrontsService:
    return make_service(request.param)
