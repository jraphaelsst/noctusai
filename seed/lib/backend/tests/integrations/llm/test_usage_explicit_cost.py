"""`record_usage(cost_usd=..., price_version=...)` + `record_usage_sync` — the way a call
priced per image / per credit (not per token) reaches the central ledger."""
from __future__ import annotations

import asyncio

from noctusai_lib.integrations.llm.attribution import llm_usage_context
from noctusai_lib.integrations.llm.usage import coletar_uso, record_usage, record_usage_sync


def test_explicit_cost_is_recorded_with_its_rate_label() -> None:
    with coletar_uso() as eventos, llm_usage_context(feature="x.tts"):
        asyncio.run(record_usage(
            provider="elevenlabs", model="eleven_multilingual_v2", operation="tts",
            prompt_tokens=None, completion_tokens=None, total_tokens=None,
            cost_usd=0.0123, price_version="vendor:credits", extra={"characters": 120},
        ))
    (ev,) = eventos
    assert ev.cost_estimate_usd == 0.0123 and ev.price_version == "vendor:credits"
    assert ev.extra == {"characters": 120} and ev.feature == "x.tts"


def test_unknown_model_without_explicit_cost_is_flagged_unpriced_never_invented() -> None:
    with coletar_uso() as eventos:
        asyncio.run(record_usage(
            provider="gemini", model="imagen-3.0-generate-001", operation="image",
            prompt_tokens=None, completion_tokens=None, total_tokens=None,
        ))
    (ev,) = eventos
    assert ev.cost_estimate_usd == 0.0 and ev.price_version == "unpriced"


def test_record_usage_sync_runs_without_a_loop_and_inside_one() -> None:
    kw = dict(provider="gemini", model="imagen-3.0-generate-001", operation="image",
              prompt_tokens=None, completion_tokens=None, total_tokens=None)
    with coletar_uso() as eventos:
        record_usage_sync(**kw)
    assert len(eventos) == 1

    async def inside() -> int:
        with coletar_uso() as ev:
            record_usage_sync(**kw)
            await asyncio.sleep(0)
            await asyncio.sleep(0)
            return len(ev)

    assert asyncio.run(inside()) == 1
