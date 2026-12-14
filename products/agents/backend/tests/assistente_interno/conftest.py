"""Fixtures of the Bia turn suite: the real product app, the shared Fake stores, a published Bia, and Fakes for every seam
(repository, BFF callback, security events). The guards under test (token scope, grant, agent binding, owner, lock, cap)
run for real."""
from __future__ import annotations

from typing import Any
from uuid import UUID

import pytest
from noctusai_lib.integrations.llm import FakeProvider

from app.assistente_interno.cliente_ferramentas import FakeClienteFerramentas
from app.assistente_interno.ferramentas import FakeEventosSeguranca
from app.assistente_interno.repositorio import FakeBiaRepositorio
from app.routers.bia_turno_router import get_bia_cliente_dep, get_bia_eventos_dep, get_bia_repositorio_dep
from app.studio.catalog import StoreKnowledgeCatalog
from tests.assistente_interno.mundo import BIA_KEY, corpo, montar_bia, quadros_de
from tests.channels.conftest import ChannelHarness, chan  # noqa: F401 -- fixture
from tests.routers.conftest import DEFAULT_USER_ID, agents_client  # noqa: F401 -- fixture (chan builds on it; `client` comes from tests/conftest.py)
from tests.studio.rt.conftest import rt  # noqa: F401 -- fixture

_MISSING = object()


class BiaHarness:
    def __init__(self, chan_: ChannelHarness) -> None:
        self.c = chan_
        self.org_id: UUID = chan_.org_id
        self.repo = FakeBiaRepositorio(ligada=True)
        self.cliente = FakeClienteFerramentas()
        self.eventos = FakeEventosSeguranca()
        self.agent: Any = None

    def seed(self, **kw: Any) -> Any:
        self.agent = self.c.agent = montar_bia(
            self.c.rt.studio, StoreKnowledgeCatalog(self.c.rt.knowledge), self.org_id, DEFAULT_USER_ID,
            self.c.controles, **kw)
        return self.agent

    def provider(self, p: FakeProvider) -> None:
        self.c.use_provider(p)

    def post(self, body: dict[str, Any] | None = None, *, header_turn: bool = True, **kw: Any):
        b = body if body is not None else corpo(self.org_id)
        headers = {"X-Turn-Id": b["turn_id"]} if header_turn else {}
        with self.c.as_token(**kw):
            return self.c.request("POST", "/api/channels/bia/turnos", json=b, headers=headers)

    def turno(self, body: dict[str, Any] | None = None, **kw: Any) -> list[tuple[str, dict[str, Any]]]:
        r = self.post(body, **kw)
        assert r.status_code == 200, r.text
        return quadros_de(r.text)


def _ligar(chan, **seed_kw):  # noqa: F811
    from app.main import app

    h = BiaHarness(chan)
    h.seed(**seed_kw)
    bindings = {
        get_bia_repositorio_dep: lambda: h.repo,
        get_bia_cliente_dep: lambda: h.cliente,
        get_bia_eventos_dep: lambda: h.eventos,
    }
    saved = {k: app.dependency_overrides.get(k, _MISSING) for k in bindings}
    app.dependency_overrides.update(bindings)
    chan.use_provider(FakeProvider(tool_responses=["Resposta da Bia."]))
    try:
        yield h
    finally:
        for k, v in saved.items():
            if v is _MISSING:
                app.dependency_overrides.pop(k, None)
            else:
                app.dependency_overrides[k] = v


@pytest.fixture
def bia(chan):  # noqa: F811
    yield from _ligar(chan)


@pytest.fixture
def bia_sem_regra(chan):  # noqa: F811
    """A Bia whose published version lacks one row the turn reads (the S10 content was not authored)."""
    yield from _ligar(chan, sem_texto="bia.regra_dados_externos")


__all__ = ["BIA_KEY", "BiaHarness", "bia"]
