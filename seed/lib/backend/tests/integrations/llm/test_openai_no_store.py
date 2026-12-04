"""Every OpenAI chat-completions request says `store=False` explicitly (data-retention gap L8).

`store` is a parameter of the chat-completions endpoint the provider uses (`client.chat.completions.create`): it asks OpenAI to
keep the output for distillation/evals. We do not rely on the default; the payload says it. The embeddings and audio endpoints
have no such parameter and must NOT receive it. No network: a recording fake client.
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from noctusai_lib.integrations import rate_limit
from noctusai_lib.integrations.llm.providers.openai_provider import OpenAIProvider, build_openai_request
from noctusai_lib.integrations.llm.tool_calling import ChatMessage, ToolSpec


class _Completions:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        if kwargs.get("stream"):
            async def _gen():
                yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content="x"))], usage=None, model="m")
            return _gen()
        message = SimpleNamespace(content='{"a": 1}', tool_calls=None, refusal=None)
        return SimpleNamespace(choices=[SimpleNamespace(message=message, finish_reason="stop")], usage=None, model="m")


class _Embeddings:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(data=[SimpleNamespace(index=0, embedding=[0.5])], usage=None, model="m")


def _provider() -> tuple[OpenAIProvider, _Completions, _Embeddings]:
    comp, emb = _Completions(), _Embeddings()
    p = OpenAIProvider()
    p._clients["k"] = SimpleNamespace(chat=SimpleNamespace(completions=comp), embeddings=emb)
    return p, comp, emb


@pytest.fixture(autouse=True)
def _virtual_time():
    rate_limit.set_default_clock(rate_limit.VirtualClock())
    rate_limit._reset_all_buckets()
    yield
    rate_limit.reset_default_clock()
    rate_limit._reset_all_buckets()


def test_the_tool_calling_request_builder_says_store_false():
    assert build_openai_request([ChatMessage.user("oi")], [], model="m")["store"] is False


@pytest.mark.asyncio
async def test_chat_completion_sends_store_false():
    p, comp, _ = _provider()
    await p.chat_completion([{"role": "user", "content": "oi"}], model="m", api_key="k")
    assert comp.calls[0]["store"] is False


@pytest.mark.asyncio
async def test_chat_with_tools_sends_store_false():
    p, comp, _ = _provider()
    spec = ToolSpec("t", "d", {"type": "object", "properties": {}})
    await p.chat_with_tools([ChatMessage.user("oi")], [spec], model="m", api_key="k")
    assert comp.calls[0]["store"] is False


@pytest.mark.asyncio
async def test_vision_sends_store_false():
    p, comp, _ = _provider()
    await p.analyze_image(b"\xff\xd8\xff", "descreva", model="m", api_key="k")
    assert comp.calls[0]["store"] is False


@pytest.mark.asyncio
async def test_streaming_sends_store_false():
    p, comp, _ = _provider()
    async for _chunk in p.chat_completion_stream([{"role": "user", "content": "oi"}], model="m", api_key="k"):
        pass
    assert comp.calls[0]["store"] is False


@pytest.mark.asyncio
async def test_a_caller_that_passes_store_explicitly_keeps_its_value():
    p, comp, _ = _provider()
    await p.chat_completion([{"role": "user", "content": "oi"}], model="m", api_key="k", store=True)
    assert comp.calls[0]["store"] is True


@pytest.mark.asyncio
async def test_embeddings_do_not_get_a_store_parameter():
    p, _, emb = _provider()
    await p.generate_embedding("a", model="m", api_key="k")
    assert "store" not in emb.calls[0]
