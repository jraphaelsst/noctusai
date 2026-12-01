"""Harness for the notification-dispatch suite. ONE contract, two ledgers: the Fake, and the Real one driven through an
RPC-shaped client answered by the Fake's logic (raising the SAME error text the SQL RPCs raise), so the Real adapter's
translation runs without Postgres; the SQL itself is replayed on a real Postgres in `test_sql.py`. Nothing is ever sent:
channels are Fakes, pacing is a recorder, the clock is a fixture. No monkeypatching -- every seam is the organ's own DI.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from noctusai_lib.domain.notification_catalog import FakeNotificationGate
from noctusai_lib.domain.notification_catalog.catalog import reset_declarations_for_tests
from noctusai_lib.domain.notification_dispatch import (
    CatalogoNotificacoes,
    FakeChannel,
    FakeRecipientPolicy,
    NotificationDispatchConfig,
    NotificationDispatcher,
    NotificationScheduler,
    SupabaseNotificationLedger,
    Template,
    TipoNotificacao,
    build_notification_store,
)
from noctusai_lib.domain.notification_dispatch.errors import InvalidState, LeaseLost, NotificationNotFound
from noctusai_lib.domain.notification_dispatch.sql import ERR_ESTADO, ERR_LEASE, ERR_NAO_ENCONTRADA

ORG_A = "5b0e8f7a-1c2d-4e3f-9a8b-7c6d5e4f3a2b"
ORG_B = "9c8d7e6f-5a4b-4c3d-8e2f-1a0b9c8d7e6f"
DONO = "11111111-1111-4111-8111-111111111111"
MEMBRO = "22222222-2222-4222-8222-222222222222"
PRODUCT = "ntf-test"
SCHEMA = "ntfx"
_TEXT = {InvalidState: ERR_ESTADO, NotificationNotFound: ERR_NAO_ENCONTRADA, LeaseLost: ERR_LEASE}

LEMBRETE = TipoNotificacao(
    tipo="agenda.lembrete", titulo="Lembrete de agenda", descricao="Avisa antes de um compromisso.",
    gatilho="X minutos antes do evento", canais_permitidos=("whatsapp", "email"),
    templates={"whatsapp": Template("Lembrete: {titulo} às {hora}."),
               "email": Template("Lembrete: {titulo} às {hora}.", assunto="Lembrete: {titulo}")},
)
DESLIGADO = TipoNotificacao(
    tipo="demanda.atribuida", titulo="Demanda atribuída", descricao="Uma demanda foi atribuída a você.",
    gatilho="ao atribuir", canais_permitidos=("whatsapp",), templates={"whatsapp": Template("Nova demanda: {titulo}.")},
    ativo_padrao=False,
)


class RpcClient:
    """`client.rpc("ntf_<x>", {...}).execute().data`, answered by the Fake ledger; refusals surface as the RPC's error text."""

    def __init__(self, fake) -> None:
        self._fake = fake

    def rpc(self, name: str, params: dict):
        op = name.removeprefix("ntf_")
        try:
            if op == "agendar":
                data = self._fake.agendar(params["p_org"], params["p_row"])
            elif op == "transicionar":
                data = self._fake.transicionar(params["p_org"], params["p_id"], de=params["p_de"], para=params["p_para"],
                                               patch=params["p_patch"], eventos=params["p_eventos"])
            elif op == "reivindicar":
                data = self._fake.reivindicar(params["p_worker"], params["p_limite"], params["p_lease_s"])
            elif op == "salvar_preferencias":
                data = self._fake.salvar_preferencias(params["p_org"], params["p_row"])
            elif op == "salvar_config":
                data = self._fake.salvar_config(params["p_org"], params["p_row"])
            else:
                raise AssertionError(name)
        except (InvalidState, NotificationNotFound, LeaseLost) as exc:
            raise RuntimeError('{"message":"%s"}' % _TEXT[type(exc)]) from exc
        return SimpleNamespace(execute=lambda: SimpleNamespace(data=data))


@dataclass
class Clock:
    now: datetime = field(default_factory=lambda: datetime(2026, 12, 1, 15, 0, tzinfo=timezone.utc))  # 12:00 in São Paulo

    def __call__(self) -> datetime:
        return self.now


@dataclass
class Harness:
    cfg: NotificationDispatchConfig
    catalogo: CatalogoNotificacoes
    store: object
    scheduler: NotificationScheduler
    dispatcher: NotificationDispatcher
    whatsapp: FakeChannel
    email: FakeChannel
    gate: FakeNotificationGate
    policy: FakeRecipientPolicy
    clock: Clock
    paced: list[str]


@pytest.fixture(params=["fake", "real"])
def h(request) -> Harness:
    reset_declarations_for_tests(PRODUCT)
    cfg = NotificationDispatchConfig(schema=SCHEMA, product=PRODUCT, sender_agent_key="notificacoes-test", backoff_base_s=60)
    catalogo = CatalogoNotificacoes(PRODUCT, [LEMBRETE, DESLIGADO])
    catalogo.declarar_no_core()
    clock = Clock()
    store = build_notification_store(cfg, use_fake=True, clock=clock)
    if request.param == "real":
        store = replace(store, ledger=SupabaseNotificationLedger(RpcClient(store.ledger), cfg))
    whatsapp, email = FakeChannel("whatsapp"), FakeChannel("email")
    gate = FakeNotificationGate(product=PRODUCT)
    policy = FakeRecipientPolicy({(ORG_A, DONO): "owner", (ORG_A, MEMBRO): "member", (ORG_B, DONO): "owner"})
    paced: list[str] = []

    async def pacer(bucket: str) -> float:
        paced.append(bucket)
        return 0.0

    dispatcher = NotificationDispatcher(cfg, catalogo, store, channels={"whatsapp": whatsapp, "email": email}, policy=policy,
                                        pacer=pacer, gate=lambda: gate, clock=clock, worker_id="w1")
    yield Harness(cfg, catalogo, store, NotificationScheduler(cfg, catalogo, store), dispatcher, whatsapp, email, gate, policy,
                  clock, paced)
    reset_declarations_for_tests(PRODUCT)
