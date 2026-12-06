"""Anthropic price card + error classification, checked against the public docs.

Sources (platform.claude.com/docs, read 2026-12-05):
- about-claude/pricing: model table, "Cache hits and refreshes" multiplier per
  model (0.025x Fable 5.2/5.1, 0.05x Opus 5.5 / Sonnet 5.5, 0.1x the rest),
  Haiku 5.5 long-context step (prompt > 100,000 tokens, cache reads and writes
  count towards the prompt length).
- api/errors + api/rate-limits: the tier spend-cap 429 carries
  `error.details.error_code == "enforced_spend_limit_reached"` and NO
  `retry-after`; an ordinary 429 is retryable; a self-set spend limit is a 400
  `invalid_request_error` "You have reached your specified API usage limits";
  529 is `overloaded_error`.

Pure DI stubs (a fake SDK client) — nothing of ours is monkeypatched.
"""
from __future__ import annotations

import httpx
import pytest
from anthropic import APIStatusError, BadRequestError, RateLimitError

from noctusai_lib.integrations.llm import LLMAPIError, ProviderQuotaExhausted
from noctusai_lib.integrations.llm.exceptions import (
    OrgSpendLimitReached,
    ProviderOverloaded,
    ProviderRateLimited,
    ProviderSpendCapReached,
)
from noctusai_lib.integrations.llm.providers.anthropic_provider import AnthropicProvider
from noctusai_lib.integrations.llm.tool_calling import ChatMessage
from noctusai_lib.integrations.llm.usage import price_usage

_REQUEST = httpx.Request("POST", "https://api.anthropic.com/v1/messages")


def _cost(model, **kw):
    return price_usage(provider="anthropic", model=model, **kw)


# ── 1/2: catalog + per-model cache multipliers ───────────────────────────


def test_fable_5_2_is_priced_not_unpriced():
    cost, version = _cost("claude-fable-5-2", prompt_tokens=1_000_000, completion_tokens=1_000_000)
    assert version != "unpriced"
    assert cost == pytest.approx(8.0 + 40.0)


@pytest.mark.parametrize(
    "model, read_per_mtok, write_per_mtok",
    [
        ("claude-fable-5-2", 0.20, 10.0),
        ("claude-fable-5-1", 0.25, 12.5),
        ("claude-opus-5-5", 0.20, 5.0),
        ("claude-sonnet-5-5", 0.10, 2.5),
        ("claude-opus-5", 0.50, 6.25),
        ("claude-sonnet-5", 0.20, 2.5),
        ("claude-sonnet-4-6", 0.30, 3.75),
        ("claude-haiku-4-5", 0.10, 1.25),
        ("claude-haiku-5-5", 0.01, 0.125),
    ],
)
def test_cache_read_and_write_follow_the_model_entry(model, read_per_mtok, write_per_mtok):
    # 100k tokens: at the Haiku 5.5 threshold (not over it), so the base card applies there too.
    read, _ = _cost(model, prompt_tokens=0, completion_tokens=0, cache_read_input_tokens=100_000)
    write, _ = _cost(model, prompt_tokens=0, completion_tokens=0, cache_creation_input_tokens=100_000)
    assert read == pytest.approx(read_per_mtok / 10)
    assert write == pytest.approx(write_per_mtok / 10)


def test_opus_4_7_matches_the_published_price():
    cost, _ = _cost("claude-opus-4-7", prompt_tokens=1_000_000, completion_tokens=1_000_000)
    assert cost == pytest.approx(5.0 + 25.0)


def test_haiku_5_5_short_prompt_uses_the_base_rate():
    cost, _ = _cost("claude-haiku-5-5", prompt_tokens=100_000, completion_tokens=1_000_000)
    assert cost == pytest.approx(100_000 * 0.10 / 1e6 + 0.50)


def test_haiku_5_5_over_100k_prompt_steps_up_every_leg():
    # 90k uncached + 20k cache read = 110k prompt -> the whole request is on the higher card.
    cost, _ = _cost(
        "claude-haiku-5-5", prompt_tokens=90_000, completion_tokens=1_000_000, cache_read_input_tokens=20_000
    )
    expected = (90_000 * 0.50 + 1_000_000 * 2.50 + 20_000 * 0.50 * 0.1) / 1e6
    assert cost == pytest.approx(expected)


def test_haiku_5_5_cache_write_counts_towards_the_threshold():
    cost, _ = _cost(
        "claude-haiku-5-5", prompt_tokens=0, completion_tokens=0, cache_creation_input_tokens=100_001
    )
    assert cost == pytest.approx(100_001 * 0.625 / 1e6)


# ── 3: error classification ──────────────────────────────────────────────


def _status_error(cls, status, body, headers=None):
    response = httpx.Response(status, request=_REQUEST, headers=headers or {})
    return cls("msg", response=response, body=body)


def _spend_cap_429():
    body = {
        "type": "error",
        "error": {
            "type": "rate_limit_error",
            "message": "You have reached your API usage limits: ... You will regain access on 2026-09-01 at 00:00 UTC.",
            "details": {"error_code": "enforced_spend_limit_reached"},
        },
    }
    return _status_error(RateLimitError, 429, body)


def _rate_limit_429(retry_after="7"):
    body = {"type": "error", "error": {"type": "rate_limit_error", "message": "slow down"}}
    return _status_error(RateLimitError, 429, body, {"retry-after": retry_after})


def _ramp_429():
    body = {
        "type": "error",
        "error": {"type": "rate_limit_error", "message": "ramp", "details": {"error_code": "ramp_limit_exceeded"}},
    }
    return _status_error(RateLimitError, 429, body, {"retry-after": "3"})


def _own_limit_400(workspace=False):
    what = "workspace API usage limits" if workspace else "API usage limits"
    body = {
        "type": "error",
        "error": {
            "type": "invalid_request_error",
            "message": f"You have reached your specified {what}. You will regain access on 2026-12-01 at 00:00 UTC.",
        },
    }
    return _status_error(BadRequestError, 400, body)


def _overloaded_529():
    body = {"type": "error", "error": {"type": "overloaded_error", "message": "Overloaded"}}
    return _status_error(APIStatusError, 529, body)


class _Messages:
    def __init__(self, exc):
        self._exc = exc

    async def create(self, **_kwargs):
        raise self._exc


class _Client:
    def __init__(self, exc):
        self.messages = _Messages(exc)


def _provider(exc) -> AnthropicProvider:
    provider = AnthropicProvider()
    provider._clients["k"] = _Client(exc)  # the provider's own per-key client pool
    return provider


async def _raised(exc):
    with pytest.raises(LLMAPIError) as info:
        await _provider(exc).chat_with_tools([ChatMessage.user("oi")], [], model="m", api_key="k")
    return info.value


@pytest.mark.asyncio
async def test_spend_cap_429_is_its_own_non_retryable_error():
    err = await _raised(_spend_cap_429())
    assert isinstance(err, ProviderSpendCapReached)
    assert isinstance(err, ProviderQuotaExhausted)  # existing "never retry" handlers keep working
    assert err.retryable is False
    assert err.code == "LLM_SPEND_CAP_REACHED"


@pytest.mark.asyncio
async def test_own_spend_limit_400_is_its_own_non_retryable_error():
    for workspace in (False, True):
        err = await _raised(_own_limit_400(workspace))
        assert isinstance(err, OrgSpendLimitReached)
        assert not isinstance(err, ProviderSpendCapReached)
        assert err.retryable is False
        assert err.code == "LLM_ORG_SPEND_LIMIT_REACHED"


@pytest.mark.asyncio
async def test_ordinary_429_is_retryable_and_carries_retry_after():
    err = await _raised(_rate_limit_429("7"))
    assert isinstance(err, ProviderRateLimited)
    assert not isinstance(err, ProviderQuotaExhausted)
    assert err.retryable is True
    assert err.retry_after == 7.0
    assert err.status_code == 429


@pytest.mark.asyncio
async def test_ramp_limit_429_is_a_retryable_rate_limit():
    err = await _raised(_ramp_429())
    assert isinstance(err, ProviderRateLimited)
    assert err.retry_after == 3.0


@pytest.mark.asyncio
async def test_429_without_retry_after_or_code_is_retryable_with_no_hint():
    err = await _raised(_rate_limit_429(retry_after=""))
    assert isinstance(err, ProviderRateLimited)
    assert err.retry_after is None


@pytest.mark.asyncio
async def test_529_is_overloaded_and_retryable():
    err = await _raised(_overloaded_529())
    assert isinstance(err, ProviderOverloaded)
    assert err.retryable is True
    assert err.status_code == 503


@pytest.mark.asyncio
async def test_plain_bad_request_stays_a_plain_non_retryable_api_error():
    body = {"type": "error", "error": {"type": "invalid_request_error", "message": "bad tool schema"}}
    err = await _raised(_status_error(BadRequestError, 400, body))
    assert type(err) is LLMAPIError
    assert getattr(err, "retryable", False) is False
