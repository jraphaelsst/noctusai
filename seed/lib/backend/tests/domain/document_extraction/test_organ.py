"""State machine, registry, Fonte catalog, event log, trigger, sweep, runner, ladder gate and migration of the
document-extraction organ. Synthetic data only."""
from __future__ import annotations

import logging
from datetime import datetime, timezone

import pytest

from noctusai_lib.domain.document_extraction import (
    MAQUINA,
    MIGRATION_HEADER,
    VOCABULARIO_PADRAO,
    Estado,
    ExtractionEvent,
    ExtratorRegistry,
    FakeEnqueuer,
    Fonte,
    InMemoryAlertStore,
    InMemoryConfigStore,
    InMemoryEventLog,
    InMemorySpendReader,
    OrcamentoExtracao,
    PoliticaVarredura,
    RecordingNotifier,
    Resultado,
    TableEventLog,
    TipoNaoExtraivel,
    catalogo_por_tipo,
    disparar_apos_upload,
    document_extraction_migration,
    executar_sob_orcamento,
    mesclar_candidatos,
    tipos_extraiveis,
    tipos_leitura_integral,
    varrer,
)
from noctusai_lib.integrations.documents.ladder import DocumentTextLadder
from noctusai_lib.integrations.documents.leitura_paga import (
    ERRO_ORCAMENTO_ESGOTADO,
    leitura_paga_permitida,
    sem_leitura_paga,
)
from noctusai_lib.integrations.documents.types import TextSource

ORG = "00000000-0000-0000-0000-0000000000a1"
DOC = "00000000-0000-0000-0000-0000000000d1"


# ── state machine ────────────────────────────────────────────────────────────────────────────────────────────────

def test_the_lifecycle_is_declared_once():
    assert MAQUINA.apply(Estado.PENDENTE, "iniciar") == "processando"
    assert MAQUINA.apply(Estado.PROCESSANDO, "concluir") == "concluida"
    assert MAQUINA.apply(Estado.PROCESSANDO, "falhar") == "falhou"
    assert MAQUINA.apply(Estado.PROCESSANDO, "adiar") == "pendente"
    assert MAQUINA.apply(Estado.FALHOU, "reiniciar") == "processando"
    assert not MAQUINA.can_transition(Estado.CONCLUIDA, "falhar")
    assert not MAQUINA.can_transition(Estado.DESCARTADA, "iniciar")


def test_the_product_vocabulary_maps_to_states_and_back():
    v = VOCABULARIO_PADRAO
    assert v.estado("ok") is Estado.CONCLUIDA and v.resultado("ok") is Resultado.OK
    assert v.estado("sem_dados") is Estado.CONCLUIDA and v.resultado("sem_dados") is Resultado.SEM_DADOS
    assert v.estado("erro") is Estado.FALHOU
    assert v.estado(None) is None and v.estado("outra_coisa") is None
    assert v.coluna(Estado.CONCLUIDA, Resultado.SEM_DADOS) == "sem_dados"
    assert v.coluna(Estado.PENDENTE) == "pendente"
    with pytest.raises(KeyError):
        v.coluna(Estado.DESCARTADA)


# ── registry ─────────────────────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_registry_default_override_and_refusal():
    async def padrao(*a, **k):
        return {"via": "padrao", "extractor": k["extractor"]}

    async def parser(*a, **k):
        return {"via": "parser"}

    reg = ExtratorRegistry(padrao=padrao, deve_extrair=lambda t: t in {"rg", "cnh"})
    assert reg.extrator_para("cnh") is padrao
    with pytest.raises(TipoNaoExtraivel):
        reg.extrator_para("outro")
    reg.registrar("rg", parser)
    assert reg.extrator_para("rg") is parser and reg.extrator_para("cnh") is padrao
    assert reg.deve_extrair("rg") and not reg.deve_extrair("outro")
    out = await reg.extrair("cnh", "client", "storage", extractor_factory=lambda org, tipo: f"{org}/{tipo}", org_id=ORG)
    assert out == {"via": "padrao", "extractor": f"{ORG}/cnh"}
    assert (await reg.extrair("rg", extractor_factory=None)) == {"via": "parser"}


# ── Fonte catalog ────────────────────────────────────────────────────────────────────────────────────────────────

def _fonte(tipo, dominio="cliente", integral=False):
    return Fonte(tipo, dominio, frozenset({"upload"}), "mod.fn", frozenset({tipo}), leitura_integral=integral)


def test_fonte_catalog_queries_and_duplicate_refusal():
    fontes = [_fonte("rg"), _fonte("certidao", integral=True), _fonte("matricula", dominio="imovel")]
    assert tipos_extraiveis(fontes, dominio="cliente") == {"rg", "certidao"}
    assert tipos_leitura_integral(fontes) == {"certidao"}
    assert set(catalogo_por_tipo(fontes)) == {"rg", "certidao", "matricula"}
    with pytest.raises(ValueError):
        catalogo_por_tipo([_fonte("rg"), _fonte("rg")])


# ── event log ────────────────────────────────────────────────────────────────────────────────────────────────────

def _evento(**kw):
    base = dict(org_id=ORG, alvo="cliente_documentos", documento_id=DOC, para_estado=Estado.CONCLUIDA, resultado=Resultado.OK)
    base.update(kw)
    return ExtractionEvent(**base)


def test_event_rows_hold_ids_enums_cost_and_duration_only():
    row = _evento(
        tipo_documento="rg", de_estado=Estado.PROCESSANDO, tentativa=1, custo_usd=0.0123456789, duracao_ms=900,
        motivo="x" * 200,
    ).to_row()
    assert set(row) == {
        "id", "org_id", "alvo", "documento_id", "tipo_documento", "de_estado", "para_estado", "resultado", "tentativa",
        "motivo", "custo_usd", "duracao_ms", "criado_em",
    }
    assert row["para_estado"] == "concluida" and row["de_estado"] == "processando" and row["resultado"] == "ok"
    assert len(row["motivo"]) == 64 and row["custo_usd"] == 0.012346


def test_the_real_event_log_never_raises_and_says_so(caplog):
    class _Quebrada:
        def __call__(self, nome):
            raise RuntimeError("db down")

    with caplog.at_level(logging.WARNING):
        assert TableEventLog(_Quebrada()).registrar(_evento()) is False
    assert any("event not recorded" in r.message for r in caplog.records)
    log = InMemoryEventLog()
    assert log.registrar(_evento()) and len(log.events) == 1


# ── trigger ──────────────────────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_trigger_enqueues_only_extractable_types():
    visto = []

    async def rodar(x, *, y):
        visto.append((x, y))

    fila = FakeEnqueuer()
    assert disparar_apos_upload(fila, deve_extrair=lambda t: t == "rg", tipo_documento="rg", documento_id=DOC,
                                rodar=rodar, args=(1,), kwargs={"y": 2})
    assert not disparar_apos_upload(fila, deve_extrair=lambda t: t == "rg", tipo_documento="outro", documento_id=DOC, rodar=rodar)
    assert len(fila.trabalhos) == 1 and visto == []
    await fila.drenar()
    assert visto == [(1, 2)]


# ── sweep ────────────────────────────────────────────────────────────────────────────────────────────────────────

def test_candidates_are_deduplicated_oldest_first_and_limited():
    a = {"id": "1", "extracao_em": "2026-12-02"}
    b = {"id": "2", "created_at": "2026-12-01"}
    out = mesclar_candidatos([[a, b], [dict(a)], [{"id": "3", "created_at": "2026-12-03"}]], 2)
    assert [r["id"] for r in out] == ["2", "1"]


class _Alvo:
    def __init__(self, rows):
        self.rows = rows
        self.esgotados, self.retomados = [], []

    def candidatos(self, limite):
        return self.rows[:limite]

    def marcar_esgotado(self, row, tentativas, limite_tentativas):
        self.esgotados.append((row["id"], tentativas, limite_tentativas))

    async def retomar(self, row):
        if row.get("quebra"):
            raise RuntimeError("boom")
        self.retomados.append(row["id"])

    def aguardando_orcamento(self, row):
        return row.get("erro") == "orcamento_esgotado"


def _orcamento_ilegivel():
    return _orcamento(0.0, falha=RuntimeError("ledger down"))


def _orcamento(gasto: float, falha=None):
    spend = InMemorySpendReader()
    spend.gasto[ORG] = gasto
    spend.fail_with = falha
    return OrcamentoExtracao(
        config=InMemoryConfigStore(), spend=spend, alerts=InMemoryAlertStore(), notifier=RecordingNotifier(),
        now=lambda: datetime(2026, 12, 10, tzinfo=timezone.utc),
    )


@pytest.mark.asyncio
async def test_sweep_retries_bounds_attempts_and_survives_one_bad_row():
    alvo = _Alvo([
        {"id": "a", "org_id": ORG, "extracao_tentativas": 1},
        {"id": "b", "org_id": ORG, "extracao_tentativas": 3},
        {"id": "c", "org_id": ORG, "quebra": True},
    ])
    res = await varrer(alvo, PoliticaVarredura())
    assert res == {"encontrados": 3, "retomados": 1, "esgotados": 1, "adiados_orcamento": 0, "falhas": 1}
    assert alvo.esgotados == [("b", 3, 3)] and alvo.retomados == ["a"]


@pytest.mark.asyncio
@pytest.mark.parametrize("gasto", [10.0, 200.0, 950.0])
async def test_sweep_reads_the_budget_parked_documents_again_whatever_the_org_has_spent(gasto):
    alvo = _Alvo([{"id": "p", "org_id": ORG, "erro": "orcamento_esgotado"}, {"id": "q", "org_id": ORG}])
    res = await varrer(alvo, orcamento=_orcamento(gasto))
    assert res["adiados_orcamento"] == 0 and alvo.retomados == ["p", "q"]


@pytest.mark.asyncio
async def test_sweep_leaves_parked_documents_alone_while_the_meter_is_unreadable():
    alvo = _Alvo([{"id": "p", "org_id": ORG, "erro": "orcamento_esgotado"}, {"id": "q", "org_id": ORG}])
    res = await varrer(alvo, orcamento=_orcamento_ilegivel())
    assert res["adiados_orcamento"] == 1 and alvo.retomados == ["q"]


# ── runner + the ladder gate ─────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_runner_pays_at_and_above_the_limit_and_refuses_only_when_the_meter_is_unreadable():
    vistos = []

    async def rodar():
        vistos.append(leitura_paga_permitida())
        return "ok"

    await executar_sob_orcamento(_orcamento(10.0), ORG, rodar)
    await executar_sob_orcamento(_orcamento(200.0), ORG, rodar)
    await executar_sob_orcamento(_orcamento(950.0), ORG, rodar)
    await executar_sob_orcamento(_orcamento_ilegivel(), ORG, rodar)
    await executar_sob_orcamento(None, ORG, rodar)
    assert vistos == [True, True, True, False, True]
    assert leitura_paga_permitida() is True, "the refusal never leaks out of the run"


@pytest.mark.asyncio
async def test_the_ladder_serves_the_free_text_layer_but_refuses_a_paid_read_when_refused():
    class _NaoPode:
        async def resolve(self, media):  # pragma: no cover - must never be called
            raise AssertionError("a refused paid read must not reach the vision resolver")

    ladder = DocumentTextLadder(resolver=_NaoPode())
    with sem_leitura_paga():
        texto, fonte, erro = await ladder.to_text(b"\x89PNG\r\n\x1a\n....", "image/png", "foto.png")
    assert (texto, fonte) == ("", TextSource.NENHUMA)
    assert erro is not None and erro[0] == ERRO_ORCAMENTO_ESGOTADO

    fitz = pytest.importorskip("fitz")
    doc = fitz.open()
    doc.new_page().insert_textbox(fitz.Rect(20, 20, 500, 500), "TEXTO DA CAMADA GRATUITA " * 10, fontsize=10)
    pdf = doc.tobytes()
    doc.close()
    with sem_leitura_paga():
        texto, fonte, erro = await ladder.to_text(pdf, "application/pdf", "a.pdf")
    assert erro is None and fonte is TextSource.TEXT_LAYER and "CAMADA GRATUITA" in texto


# ── migration ────────────────────────────────────────────────────────────────────────────────────────────────────

def test_migration_declares_tier_org_revokes_and_is_append_only():
    sql = document_extraction_migration("social_wiring")
    assert sql.startswith(MIGRATION_HEADER)
    for t in ("document_extraction_events", "document_extraction_org_config", "document_extraction_budget_alerts"):
        assert f"COMMENT ON TABLE social_wiring.{t} IS 'tier:org';" in sql
        assert f"REVOKE ALL ON social_wiring.{t} FROM PUBLIC, anon, authenticated;" in sql
    assert "REVOKE UPDATE, DELETE, TRUNCATE ON social_wiring.document_extraction_events FROM service_role;" in sql
    assert "PRIMARY KEY (org_id, mes, limiar)" in sql
    assert "texto" not in sql.lower().replace("tipo_documento", "")  # no text column: ids and enums only
    assert all(r.value in sql for r in Resultado)


# ── async candidates + the Table alert store's claim ────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_a_target_may_answer_candidates_asynchronously():
    class _AlvoAsync(_Alvo):
        async def candidatos(self, limite):  # decides per org budget before answering
            return self.rows[:limite]

    alvo = _AlvoAsync([{"id": "a", "org_id": ORG}])
    res = await varrer(alvo)
    assert res["retomados"] == 1 and alvo.retomados == ["a"]


def test_the_table_alert_store_claims_once_and_releases():
    from datetime import date

    from noctusai_lib.domain.document_extraction import TableAlertStore

    linhas: set[tuple] = set()

    class _Builder:
        def __init__(self, op, payload=None):
            self.op, self.payload, self.filtros = op, payload, {}

        def eq(self, col, val):
            self.filtros[col] = val
            return self

        def execute(self):
            if self.op == "insert":
                chave = (self.payload["org_id"], self.payload["mes"], self.payload["limiar"])
                if chave in linhas:
                    raise RuntimeError('duplicate key value violates unique constraint (23505)')
                linhas.add(chave)
            else:
                linhas.discard((self.filtros["org_id"], self.filtros["mes"], self.filtros["limiar"]))

    class _Tabela:
        def insert(self, payload):
            return _Builder("insert", payload)

        def delete(self):
            return _Builder("delete")

    store = TableAlertStore(lambda nome: _Tabela())
    mes = date(2026, 12, 1)
    assert store.claim(ORG, mes, 80, 160.0, 200.0) is True
    assert store.claim(ORG, mes, 80, 161.0, 200.0) is False, "second claim for the same month and threshold"
    assert store.claim(ORG, mes, 90, 180.0, 200.0) is True
    store.release(ORG, mes, 80)
    assert store.claim(ORG, mes, 80, 162.0, 200.0) is True
    assert store.claim(ORG, date(2027, 1, 1), 80, 5.0, 200.0) is True, "a new month starts over"
