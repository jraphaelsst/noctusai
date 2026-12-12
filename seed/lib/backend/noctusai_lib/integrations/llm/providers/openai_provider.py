"""
OpenAIProvider — real implementation backed by the `openai` Python SDK.

This provider is stateless: no API key is baked in. The high-level LLM entry
points in `noctusai_lib.llm.chat` / `embeddings` / `audio` / `vision` resolve
the key via `LLMConfig.key_provider("openai", org_id)` and pass it per call.

Client pooling: we keep **one** `AsyncOpenAI` client instance for cases where
no key is passed (unusual), and create per-call clients when a specific key
is supplied. Per-call clients let us serve multiple orgs concurrently with
different keys from a single process.

Errors from the SDK surface as `LLMAPIError`. Missing keys surface as
`LLMNotConfigured`.
"""
from __future__ import annotations

import json
import logging
from typing import Any, Optional, Sequence, Union

from openai import AsyncOpenAI
from openai import OpenAIError
import openai

from ..exceptions import LLMAPIError, LLMNotConfigured, ProviderQuotaExhausted
from ..registry import register
from ..stream_types import StreamOutcome
from ..tool_calling import (
    ChatMessage,
    ChatToolsResponse,
    ToolCall,
    ToolSpec,
    build_usage,
    parse_arguments,
)
from ..vision_types import VisionResult

logger = logging.getLogger(__name__)

_QUOTA_MARKERS = frozenset({"insufficient_quota", "credit_balance_exhausted"})


def is_quota_exhausted(exc: BaseException) -> bool:
    """True for OpenAI's billing 429 (`insufficient_quota` /
    `credit_balance_exhausted`) as opposed to a real `rate_limit_exceeded`."""
    if not isinstance(exc, openai.APIStatusError):
        return False
    if exc.status_code not in (400, 402, 429):
        return False
    body = exc.body if isinstance(exc.body, dict) else {}
    inner = body.get("error") if isinstance(body.get("error"), dict) else body
    candidates = {
        getattr(exc, "code", None), getattr(exc, "type", None),
        inner.get("code"), inner.get("type"),
    }
    return bool(_QUOTA_MARKERS & {c for c in candidates if isinstance(c, str)})


def _is_retryable(exc: BaseException) -> bool:
    """Transient failures only. Quota exhaustion is permanent -> never."""
    if is_quota_exhausted(exc):
        return False
    if isinstance(exc, (openai.RateLimitError, openai.APIConnectionError,
                        openai.InternalServerError)):
        return True
    return isinstance(exc, openai.APIStatusError) and exc.status_code in (408, 409)


def _retry_after(exc: BaseException) -> Optional[float]:
    from noctusai_lib.integrations import rate_limit

    response = getattr(exc, "response", None)
    headers = getattr(response, "headers", None)
    if headers is None:
        return None
    return rate_limit.parse_retry_after(headers.get("retry-after"))


async def _create_retrying(create, *args: Any, bucket: str = "default", **kwargs: Any):
    """Call an SDK `.create`, retrying only transient errors with backoff.

    The client is built with `max_retries=0` because the SDK's own retry loop
    treats EVERY 429 as retryable, including `insufficient_quota`.
    """
    from noctusai_lib.integrations import rate_limit

    try:
        return await rate_limit.retry_with_backoff_async(
            lambda: create(*args, **kwargs),
            bucket=bucket,
            is_retryable=_is_retryable,
            retry_after=_retry_after,
        )
    except rate_limit.RetryLater as later:
        # Provider asked for a wait past the inline max. Every caller maps
        # `OpenAIError` -> `LLMAPIError` (502); surface the ORIGINAL provider
        # error so that contract holds instead of leaking `RetryLater` as a 500.
        cause = later.__cause__
        if isinstance(cause, OpenAIError):
            raise cause from later
        raise


async def _create_chat(client: Any, **kwargs: Any):
    """`client.chat.completions.create` with `store=False` stated explicitly (data-retention gap L8): `store` asks OpenAI to keep
    the completion for distillation/evals; we never want that for a customer conversation, and we do not lean on the default.
    A caller that passes `store` itself keeps its value. Chat-completions only: the embeddings / audio endpoints have no such
    parameter and keep using `_create_retrying` directly."""
    return await _create_retrying(client.chat.completions.create, **{"store": False, **kwargs})


def _to_llm_error(exc: OpenAIError) -> LLMAPIError:
    if is_quota_exhausted(exc):
        return ProviderQuotaExhausted("openai", str(exc))
    return LLMAPIError("openai", str(exc))


# ── tool calling (chat_with_tools) — pure wire mapping ───────────────────────

_OPENAI_FINISH = {"stop": "stop", "tool_calls": "tool_calls", "function_call": "tool_calls", "length": "length"}


def to_openai_messages(messages: Sequence[ChatMessage]) -> list[dict[str, Any]]:
    """Normalized messages → OpenAI chat-completions `messages`."""
    out: list[dict[str, Any]] = []
    for m in messages:
        if m.role == "tool":
            out.append({"role": "tool", "tool_call_id": m.tool_call_id, "content": m.content or ""})
        elif m.role == "assistant" and m.tool_calls:
            out.append(
                {
                    "role": "assistant",
                    "content": m.content,
                    "tool_calls": [
                        {
                            "id": tc.call_id,
                            "type": "function",
                            "function": {
                                "name": tc.name,
                                "arguments": tc.raw_arguments
                                if tc.raw_arguments is not None
                                else json.dumps(tc.arguments, ensure_ascii=False),
                            },
                        }
                        for tc in m.tool_calls
                    ],
                }
            )
        else:
            out.append({"role": m.role, "content": m.content or ""})
    return out


def to_openai_tools(tools: Sequence[ToolSpec]) -> list[dict[str, Any]]:
    return [
        t.openai_raw
        if t.openai_raw is not None
        else {
            "type": "function",
            "function": {"name": t.name, "description": t.description, "parameters": t.parameters},
        }
        for t in tools
    ]


def _openai_tool_choice(tool_choice: str) -> Any:
    if tool_choice in ("auto", "none", "required"):
        return tool_choice
    return {"type": "function", "function": {"name": tool_choice}}


def build_openai_request(
    messages: Sequence[ChatMessage],
    tools: Sequence[ToolSpec],
    *,
    model: str,
    temperature: Optional[float] = 1.0,
    max_tokens: Optional[int] = None,
    tool_choice: str = "auto",
) -> dict[str, Any]:
    """The exact kwargs sent to `client.chat.completions.create`."""
    payload: dict[str, Any] = {"model": model, "messages": to_openai_messages(messages), "store": False}
    if temperature is not None:
        payload["temperature"] = temperature
    if max_tokens is not None:
        payload["max_tokens"] = max_tokens
    if tools:
        payload["tools"] = to_openai_tools(tools)
        if tool_choice != "auto":
            payload["tool_choice"] = _openai_tool_choice(tool_choice)
    return payload


def parse_openai_response(response: Any, *, model: str) -> ChatToolsResponse:
    """OpenAI chat-completion response (SDK object) → `ChatToolsResponse`."""
    choice = response.choices[0]
    message = choice.message
    calls = tuple(
        ToolCall(tc.id, tc.function.name, parse_arguments(tc.function.arguments), tc.function.arguments)
        for tc in (getattr(message, "tool_calls", None) or [])
    )
    raw = message.content
    usage = getattr(response, "usage", None)
    details = getattr(usage, "prompt_tokens_details", None)
    finish = _OPENAI_FINISH.get(getattr(choice, "finish_reason", None) or "stop", "other")
    if calls:
        finish = "tool_calls"
    return ChatToolsResponse(
        text=(raw or "").strip(),
        tool_calls=calls,
        usage=build_usage(
            "openai",
            model,
            prompt_tokens=getattr(usage, "prompt_tokens", None),
            completion_tokens=getattr(usage, "completion_tokens", None),
            cache_read_tokens=getattr(details, "cached_tokens", None),
        ),
        finish_reason=finish,
        model_version=getattr(response, "model", None),
        content_raw=raw,
    )


class OpenAIProvider:
    """Real OpenAI provider using the official `openai` SDK."""

    name = "openai"

    def __init__(self) -> None:
        # Per-key client cache so concurrent orgs share pools when they share a key.
        self._clients: dict[str, AsyncOpenAI] = {}

    def _client_for(self, api_key: str) -> AsyncOpenAI:
        if not api_key:
            raise LLMNotConfigured("openai")
        client = self._clients.get(api_key)
        if client is None:
            client = AsyncOpenAI(api_key=api_key, max_retries=0)
            self._clients[api_key] = client
        return client

    async def chat_completion(
        self,
        messages: list[dict],
        *,
        model: str,
        api_key: str,
        temperature: float = 1.0,
        max_tokens: Optional[int] = None,
        response_format: Optional[dict] = None,
        org_id: Optional[str] = None,
        effort: Optional[str] = None,  # accepted and ignored: no reasoning-effort mapping in this provider yet
        **kwargs: Any,
    ) -> str:
        from ..usage import record_usage

        client = self._client_for(api_key)
        try:
            payload: dict[str, Any] = {
                "model": model,
                "messages": messages,
                "temperature": temperature,
            }
            if max_tokens is not None:
                payload["max_tokens"] = max_tokens
            if response_format is not None:
                payload["response_format"] = response_format
            payload.update(kwargs)
            response = await _create_chat(client, **payload)
            content = response.choices[0].message.content or ""
            usage = getattr(response, "usage", None)
            await record_usage(
                provider="openai",
                model=model,
                operation="chat",
                org_id=org_id,
                prompt_tokens=getattr(usage, "prompt_tokens", None),
                completion_tokens=getattr(usage, "completion_tokens", None),
                total_tokens=getattr(usage, "total_tokens", None),
                model_version=getattr(response, "model", None),
            )
            return content.strip()
        except OpenAIError as exc:
            logger.error("OpenAI chat_completion failed: %s", exc)
            raise _to_llm_error(exc) from exc

    async def generate_embedding(
        self,
        text: str,
        *,
        model: str,
        api_key: str,
        org_id: Optional[str] = None,
        **kwargs: Any,
    ) -> list[float]:
        from ..usage import record_usage
        from noctusai_lib.integrations import rate_limit

        client = self._client_for(api_key)
        # Pace embeds through the shared "openai_embed" bucket so a
        # cache-refresh loop can't burst into OpenAI's 429s (the SDK's own
        # retries then storm until the caller hangs — the bless-hang of
        # 2026-07-24). Async-safe; never blocks the event loop.
        await rate_limit.acquire_async("openai_embed")
        try:
            response = await _create_retrying(client.embeddings.create, bucket="openai_embed",
                model=model,
                input=text,
                **kwargs,
            )
            usage = getattr(response, "usage", None)
            await record_usage(
                provider="openai",
                model=model,
                operation="embedding",
                org_id=org_id,
                prompt_tokens=getattr(usage, "prompt_tokens", None),
                completion_tokens=None,
                total_tokens=getattr(usage, "total_tokens", None),
                model_version=getattr(response, "model", None),
            )
            return response.data[0].embedding
        except OpenAIError as exc:
            logger.error("OpenAI generate_embedding failed: %s", exc)
            raise _to_llm_error(exc) from exc

    async def generate_embeddings_batch(
        self,
        texts: list[str],
        *,
        model: str,
        api_key: str,
        org_id: Optional[str] = None,
        **kwargs: Any,
    ) -> list[list[float]]:
        """Embed MANY texts in ONE OpenAI API call — the embeddings endpoint
        accepts an array ``input`` natively (up to 2048 items/request). This
        is the root fix for the 2026-08 pre-push retry-storm: the cache
        refresh loops used to call ``generate_embedding`` once PER CHUNK
        (508 chunks -> 508 requests, each independently paced+retried),
        which self-inflicted 429s even though the account and OpenAI itself
        were healthy throughout. One request for N chunks means N/batch_size
        requests instead of N — the caller (the embed-corpus refresh loops)
        owns the batch SIZE; this method just embeds whatever list it's
        given in a single round-trip.

        Order-preserving: OpenAI's ``/embeddings`` response is index-ordered
        to match the request's ``input`` array 1:1 (documented API
        contract) — sorted defensively here rather than trusted blindly.
        """
        from ..usage import record_usage
        from noctusai_lib.integrations import rate_limit

        if not texts:
            return []
        client = self._client_for(api_key)
        # ONE pacing token for the WHOLE batch — it is one HTTP request
        # regardless of how many texts ride inside it.
        await rate_limit.acquire_async("openai_embed")
        try:
            response = await _create_retrying(client.embeddings.create, bucket="openai_embed",
                model=model,
                input=texts,
                **kwargs,
            )
            usage = getattr(response, "usage", None)
            await record_usage(
                provider="openai",
                model=model,
                operation="embedding",
                org_id=org_id,
                prompt_tokens=getattr(usage, "prompt_tokens", None),
                completion_tokens=None,
                total_tokens=getattr(usage, "total_tokens", None),
                model_version=getattr(response, "model", None),
            )
            ordered = sorted(response.data, key=lambda d: d.index)
            return [d.embedding for d in ordered]
        except OpenAIError as exc:
            logger.error(
                "OpenAI generate_embeddings_batch failed (%d texts): %s",
                len(texts), exc,
            )
            raise _to_llm_error(exc) from exc

    async def transcribe_audio(
        self,
        audio: bytes,
        *,
        model: str,
        api_key: str,
        org_id: Optional[str] = None,
        **kwargs: Any,
    ) -> str:
        """Whisper transcription. `audio` is the raw bytes of an audio file.

        The SDK expects a file-like object; we wrap the bytes in a BytesIO
        and give it a name so the multipart upload works.
        """
        import io
        from ..usage import record_usage

        client = self._client_for(api_key)
        try:
            buf = io.BytesIO(audio)
            buf.name = kwargs.pop("filename", "audio.mp3")
            response = await _create_retrying(client.audio.transcriptions.create,
                model=model,
                file=buf,
                **kwargs,
            )
            # The billed usage: per-minute models (whisper-1) report `usage.type == "duration"` with the
            # input seconds; token-billed ones (gpt-4o-*-transcribe) report tokens. Absent => the row
            # lands `unpriced` (never a silent $0). `response.model` is absent on the basic format.
            usage = getattr(response, "usage", None)
            kind = getattr(usage, "type", None)
            await record_usage(
                provider="openai",
                model=model,
                operation="audio",
                org_id=org_id,
                prompt_tokens=getattr(usage, "input_tokens", None) if kind == "tokens" else None,
                completion_tokens=getattr(usage, "output_tokens", None) if kind == "tokens" else None,
                total_tokens=getattr(usage, "total_tokens", None) if kind == "tokens" else None,
                audio_seconds=getattr(usage, "seconds", None) if kind == "duration" else None,
                model_version=getattr(response, "model", None),
            )
            return (response.text or "").strip()
        except OpenAIError as exc:
            logger.error("OpenAI transcribe_audio failed: %s", exc)
            raise _to_llm_error(exc) from exc

    async def analyze_image(
        self,
        image: Union[bytes, str, Sequence[Union[bytes, str]]],
        prompt: str,
        *,
        model: str,
        api_key: str,
        org_id: Optional[str] = None,
        return_metadata: bool = False,
        **kwargs: Any,
    ) -> Union[str, VisionResult]:
        """Vision chat. `image` accepts either a URL string or raw bytes.

        Bytes are base64-encoded into a data URL. Uses the chat completions
        endpoint with a multi-modal user message per the OpenAI Vision spec.
        """
        import base64
        from ..usage import record_usage

        client = self._client_for(api_key)

        def _url(img: Union[bytes, str]) -> str:
            if isinstance(img, bytes):
                b64 = base64.b64encode(img).decode("ascii")
                return f"data:image/jpeg;base64,{b64}"
            return img

        # A list is one subject in order (the bands of one page —
        # `documents.vision_tiling`): labelled image parts, then the prompt.
        content: list[dict] = []
        if isinstance(image, (list, tuple)):
            for i, img in enumerate(image, 1):
                content.append({"type": "text", "text": f"Image {i}:"})
                content.append({"type": "image_url", "image_url": {"url": _url(img)}})
            content.append({"type": "text", "text": prompt})
        else:
            content = [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": _url(image)}},
            ]

        try:
            response = await _create_chat(client,
                model=model,
                messages=[{"role": "user", "content": content}],
                **kwargs,
            )
            usage = getattr(response, "usage", None)
            await record_usage(
                provider="openai",
                model=model,
                operation="vision",
                org_id=org_id,
                prompt_tokens=getattr(usage, "prompt_tokens", None),
                completion_tokens=getattr(usage, "completion_tokens", None),
                total_tokens=getattr(usage, "total_tokens", None),
                model_version=getattr(response, "model", None),
            )
            choice = response.choices[0]
            texto = (choice.message.content or "").strip()
            if return_metadata:
                finish_reason = getattr(choice, "finish_reason", None)
                return VisionResult(
                    text=texto,
                    truncated=finish_reason == "length",
                    stop_reason=finish_reason,
                )
            return texto
        except OpenAIError as exc:
            logger.error("OpenAI analyze_image failed: %s", exc)
            raise _to_llm_error(exc) from exc

    async def analyze_images(
        self,
        images: list[Union[bytes, str]],
        prompt: str,
        *,
        response_schema: dict,
        model: str,
        api_key: str,
        org_id: Optional[str] = None,
        **kwargs: Any,
    ) -> dict:
        """Multi-image vision analysis constrained to a strict JSON schema.

        Unblocks S3b (the image_edit organ) and structured cost accounting:
        callers get a parsed dict guaranteed to conform to `response_schema`
        instead of free text they'd have to parse/validate themselves. Each
        entry in `images` becomes its own `image_url` content block in ONE
        user message — the model reasons over the whole set together, which
        is the point (comparing/aligning several images), not N independent
        single-image calls.

        Uses OpenAI Structured Outputs (`response_format={"type":
        "json_schema", ...}` with `"strict": True`) rather than the looser
        `{"type": "json_object"}` mode used elsewhere in the fleet — strict
        mode has the SDK/model enforce the schema server-side instead of the
        caller hoping the model's free-form JSON happens to match.

        `response_schema` is the bare JSON Schema `schema` object (no outer
        `{"type": "json_schema", ...}` envelope — this method builds that).
        An optional `schema_name` kwarg (popped before forwarding the rest
        of `**kwargs` to the SDK) names it; defaults to "image_analysis".

        Raises:
            LLMAPIError: the SDK call failed, OR the model's response body
                wasn't valid JSON (structured-output mode should prevent
                the latter, but a caller must never trust that blindly).
        """
        import json

        from ..inputs import image_bytes_to_data_url
        from ..usage import record_usage

        client = self._client_for(api_key)
        schema_name = kwargs.pop("schema_name", "image_analysis")
        content: list[dict[str, Any]] = [{"type": "text", "text": prompt}]
        for image in images:
            if isinstance(image, bytes):
                image_url = image_bytes_to_data_url(image, "image/jpeg")
            else:
                image_url = image
            content.append({"type": "image_url", "image_url": {"url": image_url}})

        try:
            response = await _create_chat(client,
                model=model,
                messages=[{"role": "user", "content": content}],
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": schema_name,
                        "schema": response_schema,
                        "strict": True,
                    },
                },
                **kwargs,
            )
            usage = getattr(response, "usage", None)
            await record_usage(
                provider="openai",
                model=model,
                operation="vision",
                org_id=org_id,
                prompt_tokens=getattr(usage, "prompt_tokens", None),
                completion_tokens=getattr(usage, "completion_tokens", None),
                total_tokens=getattr(usage, "total_tokens", None),
                model_version=getattr(response, "model", None),
            )
        except OpenAIError as exc:
            logger.error(
                "OpenAI analyze_images failed (%d images): %s", len(images), exc,
            )
            raise _to_llm_error(exc) from exc

        raw = (response.choices[0].message.content or "").strip()
        try:
            return json.loads(raw)
        except (json.JSONDecodeError, ValueError) as exc:
            logger.error("OpenAI analyze_images returned invalid JSON: %s", exc)
            raise LLMAPIError(
                "openai", f"analyze_images returned invalid JSON: {exc}"
            ) from exc

    async def chat_completion_stream(
        self,
        messages: list[dict],
        *,
        model: str,
        api_key: str,
        temperature: float = 1.0,
        max_tokens: Optional[int] = None,
        response_format: Optional[dict] = None,
        org_id: Optional[str] = None,
        outcome: Optional[StreamOutcome] = None,
        **kwargs: Any,
    ):
        """Stream chat completion via the OpenAI `stream=True` mode.

        Yields text deltas as they arrive. Usage is still recorded at the end
        of the stream (the SDK exposes `response.usage` on the final chunk
        when `stream_options={"include_usage": True}` is set; we request it).
        """
        from ..usage import record_usage

        client = self._client_for(api_key)
        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "stream": True,
            "stream_options": {"include_usage": True},
        }
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        if response_format is not None:
            payload["response_format"] = response_format
        payload.update(kwargs)

        prompt_tokens = completion_tokens = total_tokens = None
        model_version = None
        try:
            stream = await _create_chat(client, **payload)
            async for chunk in stream:
                if chunk.choices:
                    delta = chunk.choices[0].delta.content
                    if delta:
                        yield delta
                    finish_reason = getattr(chunk.choices[0], "finish_reason", None)
                    if outcome is not None and finish_reason is not None:
                        outcome.stop_reason = finish_reason
                        outcome.truncated = finish_reason == "length"
                model_version = getattr(chunk, "model", None) or model_version
                usage = getattr(chunk, "usage", None)
                if usage is not None:
                    prompt_tokens = getattr(usage, "prompt_tokens", None)
                    completion_tokens = getattr(usage, "completion_tokens", None)
                    total_tokens = getattr(usage, "total_tokens", None)
        except OpenAIError as exc:
            logger.error("OpenAI chat_completion_stream failed: %s", exc)
            raise _to_llm_error(exc) from exc

        await record_usage(
            provider="openai",
            model=model,
            operation="chat",
            org_id=org_id,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            model_version=model_version,
        )

    async def chat_with_tools(
        self,
        messages: Sequence[ChatMessage],
        tools: Sequence[ToolSpec],
        *,
        model: str,
        api_key: str,
        temperature: float = 1.0,
        max_tokens: Optional[int] = None,
        tool_choice: str = "auto",
        org_id: Optional[str] = None,
    ) -> ChatToolsResponse:
        """One tool-calling turn (see `tool_calling.chat_with_tools`)."""
        from ..usage import record_usage

        client = self._client_for(api_key)
        payload = build_openai_request(
            messages, tools, model=model, temperature=temperature,
            max_tokens=max_tokens, tool_choice=tool_choice,
        )
        try:
            response = await _create_chat(client, **payload)
        except OpenAIError as exc:
            logger.error("OpenAI chat_with_tools failed: %s", exc)
            raise _to_llm_error(exc) from exc
        parsed = parse_openai_response(response, model=model)
        u = parsed.usage
        await record_usage(
            provider="openai",
            model=model,
            operation="chat",
            org_id=org_id,
            prompt_tokens=u.prompt_tokens,
            completion_tokens=u.completion_tokens,
            total_tokens=(u.prompt_tokens or 0) + (u.completion_tokens or 0)
            if u.prompt_tokens is not None or u.completion_tokens is not None else None,
            model_version=parsed.model_version,
        )
        return parsed

    async def close(self) -> None:
        """Close every cached AsyncOpenAI client. Called on app shutdown."""
        for client in self._clients.values():
            try:
                await client.close()
            except Exception as exc:  # pragma: no cover — best-effort cleanup
                logger.debug("Error closing OpenAI client: %s", exc)
        self._clients.clear()


class OpenAIClientAdapter:
    """`chat_with_tools` over an SDK client the CALLER owns (sync or async).

    For callers that inject their own OpenAI-shaped client (`LLMDispatcher`,
    `OpenAIToolOrchestrator`, social-wiring `ChatbotService`): the wire call
    is the same `client.chat.completions.create(model, messages[, tools])`
    they always made — no temperature, no retry wrapper, no key resolution,
    no budget — only the loop that drives it is now the shared one. Pass it
    as `chat_with_tools(..., provider_impl=OpenAIClientAdapter(client))`.
    """

    name = "openai-client"

    def __init__(self, client: Any) -> None:
        self._client = client

    async def chat_with_tools(
        self,
        messages: Sequence[ChatMessage],
        tools: Sequence[ToolSpec],
        *,
        model: str,
        api_key: str = "",  # noqa: ARG002 — the client carries its own credential
        temperature: float = 1.0,  # noqa: ARG002
        max_tokens: Optional[int] = None,
        tool_choice: str = "auto",
        org_id: Optional[str] = None,  # noqa: ARG002
    ) -> ChatToolsResponse:
        import inspect

        payload = build_openai_request(
            messages, tools, model=model, temperature=None,
            max_tokens=max_tokens, tool_choice=tool_choice,
        )
        # The caller owns the client, not the error contract: an SDK error
        # leaving here raw skipped `ProviderQuotaExhausted` (503 + PT-BR
        # message) and reached social-wiring's chat as an opaque 502
        # (2026-10-26). Same translation as `OpenAIProvider.chat_with_tools`.
        try:
            response = self._client.chat.completions.create(**payload)
            if inspect.isawaitable(response):
                response = await response
        except OpenAIError as exc:
            logger.error("OpenAI chat_with_tools (caller client) failed: %s", exc)
            raise _to_llm_error(exc) from exc
        return parse_openai_response(response, model=model)


register("openai", OpenAIProvider)
