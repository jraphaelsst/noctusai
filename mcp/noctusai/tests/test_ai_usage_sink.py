"""The dev toolkit's seam into the central ledger `public.ai_usage` (product `dev-toolkit`).

Real seed pieces (CentralUsageSink, FakeProvider, price_usage); only the Supabase client is a recording fake.
"""
from __future__ import annotations

import asyncio
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from noctusai_lib.integrations.llm import FakeProvider, LLMConfig  # noqa: E402
from noctusai_lib.integrations.llm import client as llm_client  # noqa: E402
from noctusai_lib.integrations.llm import registry as llm_registry  # noqa: E402
from noctusai_lib.integrations.llm.attribution import current_attribution, set_default_product  # noqa: E402

from tools.noctus.dev import _ai_usage_sink as sink_mod  # noqa: E402
from tools.noctus.dev import _embedding_corpus as ec  # noqa: E402
from tools.noctus.dev import _llm_bootstrap as lb  # noqa: E402
from tools.noctus.dev import ai_brain  # noqa: E402
from tools.noctus.dev import vector_costs as vc  # noqa: E402


class _Query:
    def __init__(self, db, table):
        self.db, self.table, self.row = db, table, None

    def select(self, *_a):
        return self

    def eq(self, *_a):
        return self

    def order(self, *_a, **_k):
        return self

    def limit(self, *_a):
        return self

    def insert(self, row):
        self.row = row
        return self

    def execute(self):
        if self.db.fail:
            raise RuntimeError("ledger down")
        if self.db.delay:
            time.sleep(self.db.delay)
        if self.row is not None:
            self.db.rows.append(self.row)
        return type("R", (), {"data": []})()


class _Db:
    def __init__(self, fail=False, delay=0.0):
        self.rows, self.fail, self.delay = [], fail, delay

    def table(self, name):
        assert name in ("ai_usage", "fx_rates")
        return _Query(self, name)


@pytest.fixture
def real_sink_db():
    db = _Db()
    sink = sink_mod.make_dev_toolkit_usage_sink(lambda: db, force_real=True)
    assert sink is not None
    return db, sink


@pytest.fixture
def fake_llm(monkeypatch):
    """Seed LLM client wired to a FakeProvider that records usage, plus the toolkit sink on a recording db."""
    db = _Db()
    llm_registry._reset_for_testing()
    llm_client._reset_for_testing()
    provider = FakeProvider(usage_provider="openai", chat_usage=[(1000, 500)], chat_responses=["ok"])
    llm_registry.register("fake", lambda: provider)  # type: ignore[arg-type]
    llm_client.configure_llm(LLMConfig(
        key_provider=lambda p, org_id=None: "k", default_provider="fake",
        usage_sink=sink_mod.make_dev_toolkit_usage_sink(lambda: db, force_real=True),
    ))
    set_default_product(sink_mod.DEV_PRODUCT)
    monkeypatch.setattr(lb, "_LLM_CONFIGURED", True)
    monkeypatch.setattr(ai_brain, "_available", None)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    yield db
    set_default_product(None)
    llm_client._reset_for_testing()
    llm_registry._reset_for_testing()


def test_factory_is_off_under_pytest_unless_forced():
    assert sink_mod.make_dev_toolkit_usage_sink(lambda: _Db()) is None
    assert sink_mod.make_dev_toolkit_usage_sink(lambda: _Db(), force_real=True) is not None


def test_factory_off_switch(monkeypatch):
    monkeypatch.setenv(sink_mod.ENV_SWITCH, "off")
    assert sink_mod.make_dev_toolkit_usage_sink(lambda: _Db(), force_real=True) is None


def test_real_sink_writes_one_row_with_null_org(real_sink_db):
    from noctusai_lib.integrations.llm.usage import UsageEvent

    db, sink = real_sink_db
    asyncio.run(sink.record(UsageEvent(
        provider="openai", model="text-embedding-3-small", operation="embedding",
        prompt_tokens=300, total_tokens=300, cost_estimate_usd=0.000006,
        product="dev-toolkit", feature="dev.kb_embeddings_refresh", latency_ms=42,
    )))
    assert len(db.rows) == 1
    row = db.rows[0]
    assert (row["product"], row["feature"], row["org_id"]) == ("dev-toolkit", "dev.kb_embeddings_refresh", None)
    assert (row["operation"], row["input_tokens"], row["latency_ms"]) == ("embedding", 300, 42)


def test_fail_open_when_ledger_down():
    from noctusai_lib.integrations.llm.usage import UsageEvent

    sink = sink_mod.make_dev_toolkit_usage_sink(lambda: _Db(fail=True), force_real=True)
    asyncio.run(sink.record(UsageEvent(provider="openai", model="m", operation="chat")))  # must not raise


def test_deadline_bounds_a_stalled_ledger():
    from noctusai_lib.integrations.llm.usage import UsageEvent

    sink = sink_mod.make_dev_toolkit_usage_sink(lambda: _Db(delay=2.0), force_real=True)
    sink._deadline_s = 0.2
    t0 = time.monotonic()
    asyncio.run(sink.record(UsageEvent(provider="openai", model="m", operation="chat")))
    assert time.monotonic() - t0 < 1.5


def test_ai_brain_chat_goes_through_seed_and_lands_in_ledger(fake_llm):
    assert ai_brain.ask_ai("p", system="s", feature="dev.ai_brain.advisory") == "ok"
    assert len(fake_llm.rows) == 1
    row = fake_llm.rows[0]
    assert (row["product"], row["feature"], row["operation"]) == ("dev-toolkit", "dev.ai_brain.advisory", "chat")
    assert (row["input_tokens"], row["output_tokens"]) == (1000, 500)
    assert row["cost_usd"] > 0 and row["org_id"] is None


def test_embed_funnel_attributes_feature_inside_worker_thread(monkeypatch):
    """`run_coro_blocking` may run the coroutine in a thread that does not inherit contextvars."""
    import noctusai_lib.integrations.llm as llm_mod

    seen = []

    async def _spy(texts, **_k):
        a = current_attribution()
        seen.append((a.product, a.feature))
        return [[0.0] for _ in texts]

    monkeypatch.setattr(ec, "ensure_llm_configured", lambda: True)
    monkeypatch.setattr(ec, "_throttle_embed", lambda: None)
    monkeypatch.setattr(llm_mod, "generate_embeddings_batch", _spy)

    async def _in_loop():  # a running loop forces the worker-thread branch of run_coro_blocking
        ec.embed_batch_sync(["a"])
        restore = ec.install_capture_sink(ec.UsageAccumulator(), "dev.kb_embeddings_refresh")
        try:
            ec.embed_batch_sync(["b"])
        finally:
            restore()
        ec.embed_batch_sync(["c"])

    asyncio.run(_in_loop())
    assert seen == [
        ("dev-toolkit", "dev.query_embed"),
        ("dev-toolkit", "dev.kb_embeddings_refresh"),
        ("dev-toolkit", "dev.query_embed"),
    ]


def test_cost_spool_is_isolated_per_test():
    """Root cause of the 94 `provider: nostream` ledger rows (2026-08): the suite appended to the REAL spool."""
    real = Path(__file__).resolve().parents[3] / "project-history" / ".vector-costs-spool.ndjson"
    assert Path(vc.SPOOL_PATH).resolve() != real.resolve()
