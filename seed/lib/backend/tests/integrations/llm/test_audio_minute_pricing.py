"""Speech-to-text is billed per audio minute, not per token — the ledger must price it that way.

Whisper returns no token counts, so a token-only catalog wrote every OpenAI transcription at $0 with a
catalog price_version (looked priced, was free). The catalog now carries ``cost_per_audio_minute`` and the
provider reports the billed seconds (``response.usage`` of type ``duration``). A per-minute model called
without a duration is ``unpriced`` (flagged), never a silent zero. No network: a recording fake client.
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from noctusai_lib.integrations import rate_limit
from noctusai_lib.integrations.llm import InMemoryUsageSink, LLMConfig, configure_llm, price_usage
from noctusai_lib.integrations.llm.client import _reset_for_testing
from noctusai_lib.integrations.llm.providers.openai_provider import OpenAIProvider

WHISPER_USD_PER_MIN = 0.006  # developers.openai.com/api/docs/pricing, "Whisper | Transcription | $0.006 / minute"


class _Transcriptions:
    def __init__(self, usage) -> None:
        self.usage = usage

    async def create(self, **kwargs):
        return SimpleNamespace(text=" ola ", usage=self.usage)


def _provider(usage) -> OpenAIProvider:
    p = OpenAIProvider()
    p._clients["k"] = SimpleNamespace(audio=SimpleNamespace(transcriptions=_Transcriptions(usage)))
    return p


@pytest.fixture(autouse=True)
def _virtual_time():
    rate_limit.set_default_clock(rate_limit.VirtualClock())
    rate_limit._reset_all_buckets()
    yield
    rate_limit.reset_default_clock()
    rate_limit._reset_all_buckets()


@pytest.fixture
def sink():
    s = InMemoryUsageSink()
    configure_llm(LLMConfig(key_provider=lambda p, org_id=None: "k", usage_sink=s))
    yield s
    _reset_for_testing()


def test_whisper_is_priced_per_audio_minute():
    cost, version = price_usage(
        provider="openai", model="whisper-1", prompt_tokens=None, completion_tokens=None, audio_seconds=90,
    )
    assert cost == pytest.approx(1.5 * WHISPER_USD_PER_MIN)
    assert version.startswith("catalog:")


def test_a_per_minute_model_without_a_duration_is_unpriced_not_free():
    assert price_usage(provider="openai", model="whisper-1", prompt_tokens=None, completion_tokens=None) == (
        0.0, "unpriced",
    )


@pytest.mark.asyncio
async def test_the_openai_transcription_records_its_billed_seconds(sink):
    text = await _provider(SimpleNamespace(type="duration", seconds=120.0)).transcribe_audio(
        b"audio", model="whisper-1", api_key="k",
    )
    assert text == "ola"
    ev = sink.events[-1]
    assert ev.operation == "audio"
    assert ev.cost_estimate_usd == pytest.approx(2 * WHISPER_USD_PER_MIN)
    assert ev.extra.get("audio_seconds") == 120.0


@pytest.mark.asyncio
async def test_a_transcription_with_no_usage_lands_unpriced(sink):
    await _provider(None).transcribe_audio(b"audio", model="whisper-1", api_key="k")
    ev = sink.events[-1]
    assert ev.cost_estimate_usd == 0.0
    assert ev.price_version == "unpriced"


@pytest.mark.asyncio
async def test_a_token_billed_transcription_records_its_tokens(sink):
    usage = SimpleNamespace(type="tokens", input_tokens=1000, output_tokens=200, total_tokens=1200)
    await _provider(usage).transcribe_audio(b"audio", model="whisper-1", api_key="k")
    ev = sink.events[-1]
    assert (ev.prompt_tokens, ev.completion_tokens, ev.total_tokens) == (1000, 200, 1200)
