"""Harness for the decisions suite. ONE contract, two ledgers: the Fake, and the Real one driven through an RPC-shaped client.

The Real ledger only talks `client.rpc(name, params).execute().data`; `RpcClient` is that surface backed by the Fake's logic and
raising the SAME error text the SQL RPCs raise, so the Real adapter's translation is exercised without Postgres (the SQL itself is
replayed on a real Postgres in `test_sql.py`). The example config is a consumer's (an ads-meeting vocabulary): the seed never sees it.
"""
from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace

import pytest

from noctusai_lib.domain.decisions import (
    DecisionService,
    DecisionsConfig,
    FakeDecisionLedger,
    SupabaseDecisionLedger,
    build_decisions_store,
)
from noctusai_lib.domain.decisions.errors import AlreadyGraded, DecisionNotFound, NotDone, NotOpen
from noctusai_lib.domain.decisions.sql import ERR_ALREADY_GRADED, ERR_NOT_DONE, ERR_NOT_FOUND, ERR_NOT_OPEN

ORG_A = "5b0e8f7a-1c2d-4e3f-9a8b-7c6d5e4f3a2b"
ORG_B = "9c8d7e6f-5a4b-4c3d-8e2f-1a0b9c8d7e6f"
U1 = "11111111-1111-4111-8111-111111111111"
SCHEMA = "decx"

_TEXT = {DecisionNotFound: ERR_NOT_FOUND, NotOpen: ERR_NOT_OPEN, NotDone: ERR_NOT_DONE, AlreadyGraded: ERR_ALREADY_GRADED}


def example_config(**over) -> DecisionsConfig:
    """A tiny example of a consumer's vocabularies (what a real-estate ads host would declare)."""
    return DecisionsConfig(
        schema=SCHEMA,
        kinds=("manter", "trocar_imovel", "trocar_criativo", "pausar", "mudar_verba"),
        reasons=("frequencia", "custo", "vendido", "proposta", "teste"),
        parties=("agency", "client", "both"),
        metrics={"cpl": "lower", "leads": "higher"},
        subject_kinds=("property", "creative", "adset"),
        session_kinds=("weekly", "monthly"),
        **over,
    )


class RpcClient:
    """`client.rpc("dec_...", {...}).execute().data`, answered by the Fake ledger; refusals surface as the RPC's error text."""

    def __init__(self, fake: FakeDecisionLedger) -> None:
        self._fake = fake

    def rpc(self, name: str, params: dict):
        try:
            if name.endswith("open_session"):
                data = self._fake.open_session(params["p_org"], params["p_row"])
            else:
                assert name.endswith("dec_record"), name
                data = self._fake.record(params["p_org"], params["p_row"])
        except tuple(_TEXT) as exc:
            raise RuntimeError('{"message":"%s"}' % _TEXT[type(exc)]) from exc
        return SimpleNamespace(execute=lambda: SimpleNamespace(data=data))


@pytest.fixture(params=["fake", "real"])
def service(request) -> DecisionService:
    cfg = example_config()
    store = build_decisions_store(cfg, use_fake=True)
    if request.param == "real":
        store = replace(store, ledger=SupabaseDecisionLedger(RpcClient(store.ledger), cfg))
    return DecisionService(store, cfg)


@pytest.fixture
def session(service):
    return service.open_session(ORG_A, scope_kind="meta_ads_account", scope_ref="act_1", held_at="2026-12-03T14:00:00+00:00",
                                kind="weekly", participants=[{"role": "analyst", "party": "agency"}, {"role": "manager", "party": "client"}])
