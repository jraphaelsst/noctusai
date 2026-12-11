"""help-chat default stream: `platform_key` resolves the provider key from the PLATFORM tiers only (never an org's own key)
while the call is still billed to the caller's org (`org_id` still flows to the budget guard and the ledger), and `usage_feature` stamps the ledger row. Real seams only: the seed
`FakeProvider` subclass behind the real registry and a recording `key_provider`."""
from __future__ import annotations

import pytest

from noctusai_lib.domain.help_chat.router import _make_default_stream_fn
from noctusai_lib.integrations.llm import InMemoryUsageSink, LLMConfig, StreamOutcome, configure_llm, register, set_default_product
from noctusai_lib.integrations.llm.attribution import current_attribution
from noctusai_lib.integrations.llm.client import _reset_for_testing
from noctusai_lib.integrations.llm.providers import FakeProvider

ORG = "11111111-1111-4111-8111-111111111111"


class _SeesAttribution(FakeProvider):
    """The seed FakeProvider that also records the usage attribution in force while it streams (what the ledger row would carry)."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.features: list = []

    async def chat_completion_stream(self, messages, **kw):
        self.features.append(current_attribution().feature)
        async for c in super().chat_completion_stream(messages, **kw):
            yield c


@pytest.fixture
def seams():
    asked: list[tuple[str, object]] = []
    sink = InMemoryUsageSink()

    def key_provider(provider, org_id=None):
        asked.append((provider, org_id))
        return "k"

    configure_llm(LLMConfig(key_provider=key_provider, usage_sink=sink))
    set_default_product("seed-test")
    provider = _SeesAttribution(stream_responses=[["Olá", "!"]])
    register("help-chat-test", lambda: provider)
    yield asked, provider
    set_default_product(None)
    _reset_for_testing()


async def _drain(fn):
    return [c async for c in fn([{"role": "user", "content": "oi"}], model="claude-haiku-4-5", provider="help-chat-test",
                                org_id=ORG, outcome=StreamOutcome())]


@pytest.mark.asyncio
async def test_platform_key_skips_the_org_override_but_bills_the_org(seams):
    asked, provider = seams
    assert "".join(await _drain(_make_default_stream_fn(usage_feature="suporte.chat", platform_key=True))) == "Olá!"
    assert asked == [("help-chat-test", None)]  # the org's own key was never consulted
    assert provider.features == ["suporte.chat"]  # and the call carries the organ's ledger feature


@pytest.mark.asyncio
async def test_default_keeps_the_org_override_and_no_feature_stamp(seams):
    asked, provider = seams
    await _drain(_make_default_stream_fn())
    assert asked == [("help-chat-test", ORG)]
    assert provider.features == [None]
