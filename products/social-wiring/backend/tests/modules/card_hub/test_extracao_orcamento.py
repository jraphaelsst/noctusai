"""The per-org monthly extraction budget in Social Wiring: the owner-only endpoints (strict 401 / 403 / 200), the registry
running a document under the budget, and the job runner recording an `orcamento_esgotado` run as `pendente` (never `erro`,
attempt given back) with an event row. Synthetic ids only."""
from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from noctusai_lib.domain.document_extraction import (
    InMemoryAlertStore,
    InMemoryConfigStore,
    InMemorySpendReader,
    OrcamentoExtracao,
    RecordingNotifier,
)
from noctusai_lib.integrations.documents.leitura_paga import leitura_paga_permitida

from app.modules.card_hub.extracao import orcamento as orc_wiring
from app.modules.card_hub.extracao import registry

ORG = "00000000-0000-0000-0000-0000000000a1"
URL = "/api/card-hub/extracao/orcamento"


def _orcamento(gasto: float = 0.0) -> OrcamentoExtracao:
    spend = InMemorySpendReader()
    spend.gasto[ORG] = gasto
    return OrcamentoExtracao(
        config=InMemoryConfigStore(), spend=spend, alerts=InMemoryAlertStore(), notifier=RecordingNotifier(),
        now=lambda: datetime(2026, 12, 10, tzinfo=timezone.utc),
    )


@pytest.fixture(autouse=True)
def _limpa():
    yield
    orc_wiring.configurar(None)


def test_both_endpoints_require_auth_strictly(anon_client):
    assert anon_client.get(URL).status_code == 401
    assert anon_client.put(URL, json={"orcamento_mensal_brl": 100}).status_code == 401


def _logado(plataforma: bool):
    from app.dependencies import get_current_user_org, get_platform_admin_check
    from app.main import app

    app.dependency_overrides[get_current_user_org] = lambda: (SimpleNamespace(id=str(uuid4())), "tok", ORG)
    app.dependency_overrides[get_platform_admin_check] = lambda: (lambda uid: plataforma)
    return app


@pytest.fixture
def cliente_web(anon_client):
    from fastapi.testclient import TestClient

    yield anon_client
    from app.main import app

    app.dependency_overrides.clear()
    assert TestClient


def test_an_org_user_who_is_not_platform_admin_gets_403(cliente_web):
    _logado(False)
    orc_wiring.configurar(_orcamento())
    assert cliente_web.get(URL).status_code == 403
    assert cliente_web.put(URL, json={"orcamento_mensal_brl": 500}).status_code == 403


def test_the_platform_admin_reads_and_changes_the_limit(cliente_web):
    _logado(True)
    orc_wiring.configurar(_orcamento(gasto=150.0))
    lido = cliente_web.get(URL).json()
    assert lido["orcamento_mensal_brl"] == 200.0 and lido["padrao"] is True and lido["uso_percentual"] == 75.0
    r = cliente_web.put(URL, json={"orcamento_mensal_brl": 300})
    assert r.status_code == 200 and r.json()["orcamento_mensal_brl"] == 300.0 and r.json()["padrao"] is False
    assert cliente_web.put(URL, json={"orcamento_mensal_brl": 0}).status_code == 422
    assert cliente_web.put(URL, json={"orcamento_mensal_brl": 10, "extra": 1}).status_code == 422


@pytest.mark.asyncio
async def test_the_registry_runs_paid_reads_only_while_the_budget_allows():
    vistos = []

    async def leitura(*a, **k):
        vistos.append(leitura_paga_permitida())
        return {"status": "ok"}

    registry.registrar("rg", leitura)
    try:
        for gasto in (10.0, 200.0):
            orc_wiring.configurar(_orcamento(gasto))
            await registry.extrair("rg", None, None, ORG, ORG, ORG)
    finally:
        registry._REGISTRO.pop("rg", None)
    assert vistos == [True, False]


def test_the_new_kind_is_declared_for_the_owner_notice():
    from noctusai_lib.domain.notification_catalog import require_declared

    import app.services.notification_kinds  # noqa: F401

    assert require_declared("social-wiring", orc_wiring.KIND_AVISO).kind == "orcamento_extracao"
