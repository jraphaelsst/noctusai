"""Paid calls that used to bypass the central AI-usage ledger (public.ai_usage)
now land in it, attributed to a named process:

* CoreStudio post image (Gemini/Imagen)      -> feature ``corestudio.post_image``
* ElevenLabs reel voice-over (TTS)           -> feature ``corestudio.reel_voiceover``
* the API-key "Testar" button                -> feature ``settings.api_key_test``
"""
from __future__ import annotations

import asyncio

import httpx
from noctusai_lib.integrations.image_gen import GeneratedImage
from noctusai_lib.integrations.llm.usage import coletar_uso

from app.modules.media_creation.services.generation_service import GenerationService
from app.routers.settings_router import _registrar_uso_do_teste


class _GeminiLikeAdapter:
    """DI stand-in for the Gemini adapter (backend label + a served model)."""

    backend = "gemini"

    def __init__(self, fail: bool = False) -> None:
        self.fail = fail

    def generate(self, prompt, *, org_id=None):
        if self.fail:
            raise RuntimeError("boom")
        return GeneratedImage(image_url="data:x", renderer=prompt.renderer,
                              model="imagen-3.0-generate-001", latency_ms=5, raw={})


def _svc(adapter) -> GenerationService:
    return GenerationService(db=None, org_id="org-1", image_gen_adapter=adapter)


def _prompt():
    from noctusai_lib.integrations.image_gen import ImagePromptInput

    return ImagePromptInput(prompt="a condo", renderer="nano_banana", aspect_ratio="4:5")


def test_post_image_is_recorded_as_corestudio_post_image_unpriced_not_invented() -> None:
    with coletar_uso() as eventos:
        _svc(_GeminiLikeAdapter())._generate_slide_image(_GeminiLikeAdapter(), _prompt())
    (ev,) = eventos
    assert (ev.provider, ev.model, ev.operation, ev.status) == ("gemini", "imagen-3.0-generate-001", "image", "ok")
    assert ev.feature == "corestudio.post_image" and ev.org_id == "org-1"
    assert ev.price_version == "unpriced" and ev.cost_estimate_usd == 0.0
    assert ev.extra["images"] == 1


def test_a_failed_image_call_is_an_error_row_and_still_raises() -> None:
    import pytest

    with coletar_uso() as eventos:
        with pytest.raises(RuntimeError):
            _svc(None)._generate_slide_image(_GeminiLikeAdapter(fail=True), _prompt())
    (ev,) = eventos
    assert ev.status == "error" and ev.feature == "corestudio.post_image"


def test_api_key_test_records_the_vendors_own_usage_block() -> None:
    resp = httpx.Response(200, json={"usage": {"prompt_tokens": 8, "completion_tokens": 1}})
    with coletar_uso() as eventos:
        asyncio.run(_registrar_uso_do_teste(
            resp, provider="openai", model="gpt-4o-mini", operation="chat",
            tokens_in="prompt_tokens", tokens_out="completion_tokens", spec_name="openai_api_key",
        ))
    (ev,) = eventos
    assert (ev.feature, ev.purpose) == ("settings.api_key_test", "openai_api_key")
    assert (ev.prompt_tokens, ev.completion_tokens, ev.total_tokens) == (8, 1, 9)
    assert ev.cost_estimate_usd > 0


def test_api_key_test_that_failed_auth_is_not_a_billed_call() -> None:
    with coletar_uso() as eventos:
        asyncio.run(_registrar_uso_do_teste(
            httpx.Response(401, json={}), provider="openai", model="gpt-4o-mini", operation="chat",
            tokens_in="prompt_tokens", tokens_out="completion_tokens", spec_name="openai_api_key",
        ))
    assert eventos == []
