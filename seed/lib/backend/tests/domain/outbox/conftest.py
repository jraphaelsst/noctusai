"""Harness for the outbox suite. ONE contract, two ledgers: the Fake, and the Real one driven through an RPC-shaped client.

The Real ledger only talks `client.rpc(name, params).execute().data`; `RpcClient` is that surface backed by the Fake's logic and
raising the SAME error text the SQL RPCs raise, so the Real adapter's translation is exercised without Postgres (the SQL itself
is replayed on a real Postgres in `test_sql.py`). No monkeypatching: every seam is the organ's own DI (store, clock, rng, switch).
"""
from __future__ import annotations

import random
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from noctusai_lib.domain.outbox import (
    FakeDeliveryHandler,
    FakeOutboxLedger,
    HandlerRegistry,
    OutboxConfig,
    OutboxService,
    SupabaseOutboxLedger,
    build_outbox_store,
)
from noctusai_lib.domain.outbox.errors import IllegalTransition, MessageNotFound, StatusMismatch
from noctusai_lib.domain.outbox.sql import ERR_ILLEGAL, ERR_MISMATCH, ERR_NOT_FOUND

ORG_A = "5b0e8f7a-1c2d-4e3f-9a8b-7c6d5e4f3a2b"
ORG_B = "9c8d7e6f-5a4b-4c3d-8e2f-1a0b9c8d7e6f"
SCHEMA = "obxx"

_TEXT = {MessageNotFound: ERR_NOT_FOUND, StatusMismatch: ERR_MISMATCH, IllegalTransition: ERR_ILLEGAL}


class RpcClient:
    """`client.rpc("obx_*", {...}).execute().data`, answered by the Fake ledger; refusals surface as the RPC's error text."""

    def __init__(self, fake: FakeOutboxLedger) -> None:
        self._fake = fake
        self.calls: list[str] = []

    def rpc(self, name: str, params: dict):
        self.calls.append(name)
        try:
            if name.endswith("obx_enfileirar"):
                data = self._fake.enfileirar(params["p_org"], params["p_row"])
            elif name.endswith("obx_transicionar"):
                data = self._fake.transicionar(params["p_org"], params["p_id"], params["p_row"])
            elif name.endswith("obx_reservar"):
                data = self._fake.reservar(datetime.fromisoformat(params["p_agora"]), params["p_limite"], params["p_lease_s"],
                                           params["p_destinos"])
            else:  # pragma: no cover - a typo in the ledger
                raise AssertionError(name)
        except (MessageNotFound, StatusMismatch, IllegalTransition) as exc:
            raise RuntimeError('{"message":"%s"}' % _TEXT[type(exc)]) from exc
        return SimpleNamespace(execute=lambda: SimpleNamespace(data=data))


class Clock:
    def __init__(self) -> None:
        self.now = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)

    def __call__(self) -> datetime:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += timedelta(seconds=seconds)


class Switch:
    """The destination switch: ON by default; `off(org)` / `only(org, ops)` model `vista_escrita_ativa` + `operacoes_permitidas`."""

    def __init__(self) -> None:
        self._off: set[str] = set()
        self._only: dict[str, set[str]] = {}

    def __call__(self, org: str, destino: str, operacao: str) -> bool:
        if org in self._off:
            return False
        return operacao in self._only[org] if org in self._only else True

    def off(self, org: str) -> None:
        self._off.add(org)

    def on(self, org: str) -> None:
        self._off.discard(org)

    def only(self, org: str, ops: set[str]) -> None:
        self._only[org] = ops


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def switch() -> Switch:
    return Switch()


@pytest.fixture
def handler() -> FakeDeliveryHandler:
    return FakeDeliveryHandler("vista", supported={"imoveis.atualizar", "lead.enviar"})


@pytest.fixture
def demandas() -> list:
    return []


@pytest.fixture
def mortas() -> list:
    return []


@pytest.fixture(params=["fake", "real"])
def env(request, clock, switch, handler, demandas, mortas):
    cfg = OutboxConfig(schema=SCHEMA, max_tentativas=3)
    store = build_outbox_store(cfg, use_fake=True)
    if request.param == "real":
        store = replace(store, ledger=SupabaseOutboxLedger(RpcClient(store.ledger), cfg))

    def abrir(m):
        demandas.append(m)
        return f"demanda:{len(demandas)}"

    svc = OutboxService(store, cfg, HandlerRegistry([handler]), switch=switch, on_nao_suportado=abrir, on_morta=mortas.append,
                        clock=clock, rng=random.Random(7))
    return SimpleNamespace(svc=svc, store=store, cfg=cfg, clock=clock, switch=switch, handler=handler, demandas=demandas,
                           mortas=mortas)
