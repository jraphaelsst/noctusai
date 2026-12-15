"""The budget's effects on the extraction flow: the shared job runner records a budget stop as `pendente` +
`orcamento_esgotado` (never `erro`, the consumed attempt given back, one event row), a normal run leaves dated event
rows with cost and duration, and the recovery sweep reads the documents parked by the old pause again whatever the org has
spent (it leaves them alone only while the spend cannot be read). Synthetic ids and values only."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from noctusai_lib.domain.document_extraction import (
    InMemoryAlertStore,
    InMemoryConfigStore,
    InMemorySpendReader,
    OrcamentoExtracao,
    RecordingNotifier,
)
from noctusai_lib.integrations.documents.leitura_paga import leitura_paga_permitida
from noctusai_lib.integrations.storage import FakeStorageBackend
from noctusai_lib.testing.mocks import MockSupabaseClient

from app.modules.card_hub import identidade_extracao_service as svc
from app.modules.card_hub.extracao import orcamento as orc_wiring
from app.modules.card_hub.extracao import registry
from app.services import extracao_job
from tests.modules.card_hub.conftest import ORG_ID, cliente_row

BUCKET = "test-bucket"
TABLE = "docs_teste"
EVENTOS = "document_extraction_events"


def _old(minutes: int) -> str:
    return (datetime.now(timezone.utc) - timedelta(minutes=minutes)).isoformat()


def _orcamento(org: str, gasto: float, falha: Exception | None = None) -> OrcamentoExtracao:
    spend = InMemorySpendReader()
    spend.fail_with = falha
    spend.gasto[org] = gasto
    return OrcamentoExtracao(
        config=InMemoryConfigStore(), spend=spend, alerts=InMemoryAlertStore(), notifier=RecordingNotifier(),
    )


@pytest.fixture(autouse=True)
def _limpa():
    yield
    orc_wiring.configurar(None)


# ── the shared job runner ────────────────────────────────────────────────────────────────────────────────────────


class _Leitura:
    def __init__(self, *, error=None, usd=None):
        self.error = error
        self.error_message = None
        self.source = "vision"
        self.roteamento = SimpleNamespace(usd_total=usd) if usd is not None else None


def _config(leitura, processar):
    async def _ler(blob: bytes, doc: dict):
        return leitura

    return extracao_job.ExtractionJobConfig(
        table=TABLE, bucket=BUCKET, deve_extrair=lambda tipo: True, ler=_ler,
        leitura_erro=lambda l: l.error, leitura_fonte=lambda l: l.source, processar=processar,
    )


async def _semear(tentativas: int = 0):
    client, storage = MockSupabaseClient(), FakeStorageBackend()
    org, doc = UUID(ORG_ID), uuid4()
    path = f"{ORG_ID}/{doc}"
    client.table(TABLE).insert({
        "id": str(doc), "org_id": ORG_ID, "tipo_documento": "alfa", "deleted_at": None, "storage_path": path,
        "extracao_status": "pendente", "extracao_tentativas": tentativas, "extracao_em": None, "extracao_erro": None,
    }).execute()
    await storage.put(bucket=BUCKET, key=path, data=b"bytes", content_type="application/pdf")
    return client, storage, org, doc


def _linha(client, doc) -> dict:
    return [r for r in client.table(TABLE).select("*").execute().data if r["id"] == str(doc)][0]


def _eventos(client) -> list[dict]:
    return client.table(EVENTOS).select("*").execute().data or []


@pytest.mark.asyncio
async def test_a_budget_stop_is_pending_not_an_error_and_gives_the_attempt_back():
    client, storage, org, doc = await _semear(tentativas=2)
    chamado = []

    async def processar(leitura, d):
        chamado.append(1)
        return {"status": extracao_job.OK}

    r = await extracao_job.executar(client, storage, org, doc, _config(_Leitura(error="orcamento_esgotado"), processar))
    linha = _linha(client, doc)
    assert r == {"status": "pendente", "erro": "orcamento_esgotado", "tentativas": 3}
    assert chamado == [], "nothing was applied from a read that never happened"
    assert linha["extracao_status"] == "pendente" and linha["extracao_erro"] == "orcamento_esgotado"
    assert linha["extracao_tentativas"] == 2, "the attempt the pause consumed is given back"
    ev = _eventos(client)
    assert [(e["para_estado"], e["resultado"]) for e in ev] == [("processando", "iniciada"), ("pendente", "orcamento_esgotado")]
    assert ev[-1]["motivo"] == "orcamento_esgotado"


@pytest.mark.asyncio
async def test_a_normal_run_leaves_dated_events_with_cost_and_duration():
    client, storage, org, doc = await _semear()

    async def processar(leitura, d):
        return {"status": extracao_job.OK}

    await extracao_job.executar(client, storage, org, doc, _config(_Leitura(usd=0.0123), processar))
    ev = _eventos(client)
    assert [(e["para_estado"], e["resultado"]) for e in ev] == [("processando", "iniciada"), ("concluida", "ok")]
    assert ev[0]["duracao_ms"] is None and ev[-1]["duracao_ms"] >= 0
    assert ev[-1]["custo_usd"] == pytest.approx(0.0123)
    assert all(e["criado_em"] for e in ev) and all(e["org_id"] == ORG_ID for e in ev)
    assert set(ev[-1]) <= {
        "id", "org_id", "alvo", "documento_id", "tipo_documento", "de_estado", "para_estado", "resultado", "tentativa",
        "motivo", "custo_usd", "duracao_ms", "criado_em",
    }, "ids, enums, cost and duration only -- no text column"


@pytest.mark.asyncio
async def test_a_failed_read_is_an_error_event_with_its_code():
    client, storage, org, doc = await _semear()

    async def processar(leitura, d):  # pragma: no cover - never reached
        return {"status": extracao_job.OK}

    await extracao_job.executar(client, storage, org, doc, _config(_Leitura(error="vision_failed"), processar))
    assert _linha(client, doc)["extracao_status"] == "erro"
    assert [(e["para_estado"], e["resultado"], e["motivo"]) for e in _eventos(client)][-1] == ("falhou", "erro", "vision_failed")


# ── the recovery sweep ───────────────────────────────────────────────────────────────────────────────────────────


async def _estacionar(scoped, *, minutos: int = 60):
    cid, did = str(uuid4()), str(uuid4())
    scoped.set_table_data("clientes", [cliente_row(cid)])
    scoped.set_table_data("cliente_documentos", [{
        "id": did, "org_id": ORG_ID, "cliente_id": cid, "storage_path": f"{ORG_ID}/clientes/{cid}/{did}",
        "tipo_documento": "rg", "deleted_at": None, "extracao_status": "pendente", "extracao_tentativas": 1,
        "extracao_erro": "orcamento_esgotado", "extracao_em": _old(minutos), "created_at": _old(minutos + 30),
    }])
    scoped.set_table_data("cliente_documento_acessos", [])
    return did


@pytest.fixture
def leitor_espiao():
    chamadas: list = []

    async def leitor(client, storage, org_id, cliente_id, documento_id, **kw):
        chamadas.append((str(documento_id), leitura_paga_permitida()))
        return {"status": "ok"}

    registry.registrar("rg", leitor)
    yield chamadas
    registry._REGISTRO.pop("rg", None)


@pytest.mark.asyncio
async def test_the_sweep_leaves_a_parked_document_alone_while_the_spend_cannot_be_read(scoped, leitor_espiao):
    did = await _estacionar(scoped)
    orc_wiring.configurar(_orcamento(ORG_ID, 0.0, RuntimeError("ledger down")))
    result = await svc.varrer_extracoes_pendentes(scoped, FakeStorageBackend())
    assert result["retomados"] == 0 and leitor_espiao == []
    linha = [r for r in scoped.table("cliente_documentos").select("*").execute().data if r["id"] == did][0]
    assert linha["extracao_status"] == "pendente" and linha["extracao_tentativas"] == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("gasto", [10.0, 200.0, 950.0])
async def test_the_sweep_reads_a_parked_document_again_with_paid_reading_on_even_past_the_limit(scoped, leitor_espiao, gasto):
    did = await _estacionar(scoped)
    orc_wiring.configurar(_orcamento(ORG_ID, gasto))
    result = await svc.varrer_extracoes_pendentes(scoped, FakeStorageBackend())
    assert result["retomados"] == 1 and leitor_espiao == [(did, True)]

