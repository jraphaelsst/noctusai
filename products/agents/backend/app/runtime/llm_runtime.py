"""``LlmToolRuntime`` — the provider-neutral :class:`~app.runtime.types.AgentRuntime`
(Lais A1, contract ``julia-agent-contract.md`` §2 + §10.2).

Runs an agent whose ``agents.runtime`` is ``'llm'`` on the seed's single tool
loop (``noctusai_lib.integrations.llm.run_tool_loop`` over ``chat_with_tools``):
OpenAI today, Anthropic later, chosen per agent VERSION (``spec.provider``).
``'llm'`` is NOT ``'external'``: ``external`` means another product runs the
agent; ``llm`` means agents runs it on this loop.

Event vocabulary == :class:`~app.runtime.claude_runtime.ClaudeAgentSdkRuntime`'s
(the route's turn loop and the eval runner consume both identically):
``message.new`` · ``tool.started`` · ``tool.finished`` · a final
``session.status{status:"ociosa", sdk_session_id:None, custo_usd, tokens_entrada,
tokens_saida, tokens_cache_leitura}``. There is no SDK session, so
``sdk_session_id`` is ``None`` (the route only upserts the conversation when it
is truthy).

Memory (no SDK session): the compiled prompt (``spec.prompt_append``) as the
system message + the last N stored messages of the conversation + the new
prompt. Lead / user text is ALWAYS the ``user`` role (§10.1 M3) — contact names
and the like never enter the system prompt, which is exactly
``spec.prompt_append`` and nothing else.

B1 — org-only keys, fail closed: the provider key is resolved through the
injected ``key_resolver(provider, org_id)`` (production:
``app.credentials.org_keys.make_org_llm_key_resolver`` — this org's rows only)
and handed to the seed with ``require_explicit_key=True``, so the seed resolves
NOTHING itself (no tier-0 override, platform setting or env). No key ⇒
:class:`~app.runtime.errors.LlmNotConfiguredError` (424 ``llm_not_configured``).

Typed failures (``app.runtime.errors``): not configured → 424, budget
exhausted / limiter full → 429 ``capacidade``, provider failure → 502
``llm_upstream``. A channel caller (A2) calls :meth:`preflight` BEFORE it
persists anything (clean refusal, zero trace) and :meth:`try_reserve` for
capacity, then drives :meth:`run_turn` with a service-principal
``TurnContext.requested_by`` (:func:`service_principal_id`).
"""
from __future__ import annotations

import asyncio
import contextlib
import dataclasses
import functools
import inspect
import logging
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from noctusai_lib.integrations.llm import (
    ChatMessage,
    ChatToolsResponse,
    LLMAPIError,
    LLMBudgetExceeded,
    LLMBudgetUnverifiable,
    LLMNotConfigured,
    LLMUsage,
    ToolCall,
    ToolCallingNotImplemented,
    ToolResult,
    ToolSpec,
    chat_with_tools,
    enforce_budget,
    llm_usage_context,
    resolve_model,
    run_tool_loop,
    span,
    SpendCeilingExceeded,
    SpendCeilingUnverifiable,
)

from app.runtime.errors import (
    LlmCapacityError,
    LlmNotConfiguredError,
    LlmRuntimeError,
    LlmUpstreamError,
)
from app.runtime.types import AgentEvent, AgentSpec, ApprovalBroker, TurnContext

logger = logging.getLogger(__name__)

__all__ = [
    "LlmToolset",
    "LlmTurnLimiter",
    "LlmTurnSlot",
    "LlmToolRuntime",
    "make_budget_guard",
    "service_principal_id",
]

#: Structural stand-in for a failed tool when the agent's version carries no ``runtime.ferramenta_falhou``
#: text (JSON, not prose: there is no default sentence in code -- D2).
_TOOL_FAILED_JSON = '{"ok": false}'

KeyResolver = Callable[[str, UUID], "str | None"]
BudgetGuard = Callable[[UUID], Awaitable[None]]


def service_principal_id(agent_id: UUID) -> UUID:
    """The actor id for a turn with no human behind it (a channel
    conversation): the AGENT's own id — the same value an api token minted for
    the agent carries as ``principal_agent_id``. ``TurnContext.requested_by``
    is non-null by contract; a user turn passes the user's id instead."""
    return agent_id


@dataclass(frozen=True)
class LlmToolset:
    """The tools one turn may call. ``handler`` may be sync or async and must
    return a :class:`ToolResult`; an exception it raises becomes an error
    result (logged, the text never shown). The registry is the caller's (A2
    brings ``handoff``); the runtime knows no tool by name."""

    tools: tuple[ToolSpec, ...]
    handler: Callable[[ToolCall], "ToolResult | Awaitable[ToolResult]"]
    #: One-liner for ``tool.started.resumo`` (the admin timeline); default is the tool name.
    resumo: Callable[[str, dict[str, Any]], str] | None = None
    #: The toolset asks the loop to stop (a safety budget ran out): the next model call is answered with
    #: an empty reply WITHOUT reaching the provider, so the loop ends cleanly and its usage is kept.
    should_stop: Callable[[], bool] | None = None
    #: The agent version's ``runtime.ferramenta_falhou`` text, returned to the model when a handler raises.
    falha: str = ""


ToolsFactory = Callable[[AgentSpec, TurnContext], "LlmToolset | None"]


class LlmTurnSlot:
    """A leased concurrency permit. ``release()`` is async and idempotent (the
    same contract as :class:`~app.runtime.slots.TurnSlot`, which the route and
    the eval runner call)."""

    def __init__(self, limiter: "LlmTurnLimiter") -> None:
        self._limiter = limiter
        self._released = False

    async def release(self) -> None:
        if not self._released:
            self._released = True
            self._limiter._release()


class LlmTurnLimiter:
    """In-process cap on concurrent LLM turns. There is no subprocess to
    isolate (unlike the Bia CLI :class:`~app.runtime.slots.SlotPool`), so a
    counter is the whole mechanism. ``try_reserve`` is synchronous and
    race-free for the same reason the slot pool's is (single worker, no
    ``await`` between check and take)."""

    def __init__(self, capacity: int) -> None:
        self._capacity = max(1, int(capacity))
        self._busy = 0

    def try_reserve(self) -> LlmTurnSlot | None:
        if self._busy >= self._capacity:
            return None
        self._busy += 1
        return LlmTurnSlot(self)

    def _release(self) -> None:
        self._busy = max(0, self._busy - 1)

    def health(self) -> dict[str, int]:
        return {"total": self._capacity, "busy": self._busy, "free": self._capacity - self._busy}


def make_budget_guard(
    *,
    messages: Any | None = None,
    daily_cap_usd: float = 0.0,
    monthly: Callable[[str | None], Awaitable[None]] = enforce_budget,
    now: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
) -> BudgetGuard:
    """The per-org pre-turn budget check (§10.1 M4, agents side).

    Two layers, both the seed's data: the seed's monthly BRL budget
    (``enforce_budget`` → ``org_settings.monthly_llm_budget_brl``) and — when
    ``daily_cap_usd > 0`` — a per-org DAILY cap over the turn costs already
    stamped on ``agents.messages`` (``messages.sum_cost_usd_since``). Either
    exhausted ⇒ :class:`LlmCapacityError` (429 ``capacidade``). The monthly
    layer is LOUD on a failed read (seed `budget.py`: one retry, the fresh last-known verdict, else
    ``LLMBudgetUnverifiable`` → 429 ``capacidade``, retried by the channel); the daily one reads agents' own table."""

    async def _guard(org_id: UUID) -> None:
        try:
            await monthly(str(org_id))
        except LLMBudgetExceeded as exc:
            raise LlmCapacityError("Orçamento de IA da organização esgotado.", retry_after_seconds=3600) from exc
        except LLMBudgetUnverifiable as exc:
            # The seed's budget guard could not read (loud, after a retry + last-known; core budget.py): a
            # capacity answer the channel retries, never a raw 503 mid-conversation.
            raise LlmCapacityError(
                "Não foi possível verificar o orçamento de IA agora.", retry_after_seconds=60) from exc
        if daily_cap_usd > 0 and messages is not None:
            current = now()
            midnight = current.replace(hour=0, minute=0, second=0, microsecond=0)
            spent = await asyncio.to_thread(messages.sum_cost_usd_since, org_id, midnight)
            if spent >= daily_cap_usd:
                retry = max(60, int((midnight + timedelta(days=1) - current).total_seconds()))
                raise LlmCapacityError(
                    "Limite diário de IA da organização atingido.", retry_after_seconds=retry
                )

    return _guard


#: Output-token ceiling per model call when the caller sets none. The seed Anthropic provider falls back to 4096,
#: and a thinking model (Haiku 5.5 / Sonnet 5, adaptive thinking) can spend ALL of it on thinking and return
#: EMPTY text (finish_reason "length") -> a silent empty reply. Generous headroom + the loud check in `_chat`.
DEFAULT_MAX_OUTPUT_TOKENS = 16000


def _with_rolling_cache_breakpoint(msgs: Any) -> list[Any]:
    """A copy of ``msgs`` whose LAST message asks for a prompt-cache breakpoint (the loop's own list is untouched, so
    markers never pile up past Anthropic's 4): the next tool-loop iteration / next turn reads everything up to here at
    the cache price. The compiled prompt keeps its own breakpoint; OpenAI ignores the flag and caches the prefix."""
    out = list(msgs)
    if out and out[-1].role != "system":
        out[-1] = dataclasses.replace(out[-1], cache=True)
    return out


def _map_error(exc: BaseException, provider: str) -> BaseException:
    """Seed/vendor failures → the typed runtime errors. Anything else (a
    programming error) is returned unchanged so it surfaces as the bug it is."""
    if isinstance(exc, LlmRuntimeError):
        return exc
    if isinstance(exc, LLMNotConfigured):
        return LlmNotConfiguredError(provider)
    if isinstance(exc, LLMBudgetExceeded):
        return LlmCapacityError("Orçamento de IA da organização esgotado.", retry_after_seconds=3600)
    if isinstance(exc, SpendCeilingExceeded):  # the seed per-surface spend guard (llm/spend_guard.py, enforce mode)
        return LlmCapacityError("Limite de custo de IA atingido.", retry_after_seconds=3600)
    if isinstance(exc, (LLMBudgetUnverifiable, SpendCeilingUnverifiable)):
        return LlmCapacityError("Não foi possível verificar o limite de IA agora.", retry_after_seconds=60)
    if isinstance(exc, (LLMAPIError, ToolCallingNotImplemented)):
        return LlmUpstreamError(str(exc))
    return exc


class LlmToolRuntime:
    """:class:`~app.runtime.types.AgentRuntime` over the seed tool loop."""

    def __init__(
        self,
        *,
        messages: Any,
        key_resolver: KeyResolver,
        limiter: LlmTurnLimiter,
        budget_guard: BudgetGuard | None = None,
        tools_factory: ToolsFactory | None = None,
        provider_impl: Any | None = None,
        history_messages: int = 20,
        max_iterations: int = 6,
        temperature: float = 1.0,
        max_tokens: int | None = None,
        bound_org_id: UUID | None = None,
    ) -> None:
        self._messages = messages
        self._key_resolver = key_resolver
        self._limiter = limiter
        self._budget_guard = budget_guard
        self._tools_factory = tools_factory
        #: Seed seam: a ready provider-like object (tests pass the seed's
        #: ``FakeProvider``). ``None`` ⇒ the registry's real provider.
        self._provider_impl = provider_impl
        self._history_messages = max(0, int(history_messages))
        self._max_iterations = max(1, int(max_iterations))
        self._temperature = temperature
        self._max_tokens = max_tokens if max_tokens is not None else DEFAULT_MAX_OUTPUT_TOKENS
        self._bound_org_id = bound_org_id

    # ── AgentRuntime ────────────────────────────────────────────────────

    @property
    def history_messages(self) -> int:
        """How many stored messages a turn reads as history (a channel turn reads this many of the shared
        thread through ``contexto_thread``)."""
        return self._history_messages

    @property
    def provider_impl(self) -> Any | None:
        """The seed provider seam (a ``FakeProvider`` in tests, ``None`` = the registry's real provider): a turn that
        drives the model itself (Bia's streamed turn) calls the seed entry points through the SAME seam."""
        return self._provider_impl

    def resolver_chave(self, provider: str, org_id: UUID) -> str | None:
        """THIS org's key for ``provider`` (``None`` = none): the same resolver ``preflight`` fails closed on."""
        return self._key_resolver(provider, org_id)

    def try_reserve(self) -> LlmTurnSlot | None:
        return self._limiter.try_reserve()

    async def preflight(self, provider: str, org_id: UUID) -> None:
        """Refuse BEFORE anything is persisted: no key for this org ⇒
        :class:`LlmNotConfiguredError`, budget exhausted ⇒
        :class:`LlmCapacityError`. :meth:`run_turn` re-checks (a caller that
        skips this still fails closed)."""
        self._resolve_key(provider, org_id)
        if self._budget_guard is not None:
            await self._budget_guard(org_id)

    async def run_turn(
        self,
        spec: AgentSpec,
        ctx: TurnContext,
        prompt: str,
        broker: ApprovalBroker,
        slot: Any | None = None,
    ) -> AsyncIterator[AgentEvent]:
        if self._bound_org_id is not None and ctx.org_id != self._bound_org_id:
            raise ValueError("this LlmToolRuntime was built for a different org")
        await self.preflight(spec.provider, ctx.org_id)
        api_key = self._resolve_key(spec.provider, ctx.org_id)

        toolset = self._tools_factory(spec, ctx) if self._tools_factory is not None else None
        queue: asyncio.Queue[tuple[str, Any]] = asyncio.Queue()
        #: per-turn speed meter (agents.turn_metrics): wall ms inside provider calls / inside tool handlers
        medida: dict[str, Any] = {"llm_ms": 0, "tool_ms": 0, "llm_calls": 0, "tools_ms": {}}

        async def _handler(call: ToolCall) -> ToolResult:
            assert toolset is not None
            t0 = time.perf_counter()
            queue.put_nowait(("event", {
                "event": "tool.started",
                "payload": {
                    "tool_use_id": call.call_id,
                    "tool_name": call.name,
                    "classe": "leitura",
                    "resumo": toolset.resumo(call.name, call.arguments) if toolset.resumo else call.name,
                },
            }))
            # One trace span per tool call (a child of the turn span; `public.ai_trace_spans`, core 116).
            async with span(call.name, kind="tool") as tool_span:
                try:
                    result = toolset.handler(call)
                    if inspect.isawaitable(result):
                        result = await result
                except Exception:
                    logger.exception(
                        "agents.llm.tool_failed org_id=%s conversation_id=%s tool=%s",
                        ctx.org_id, ctx.conversation_id, call.name,
                    )
                    result = ToolResult(call.call_id, toolset.falha or _TOOL_FAILED_JSON, is_error=True)
                if result.is_error:
                    tool_span.set(status="error")
            ms = int((time.perf_counter() - t0) * 1000)
            medida["tool_ms"] += ms
            medida["tools_ms"][call.name] = medida["tools_ms"].get(call.name, 0) + ms
            queue.put_nowait(("event", {
                "event": "tool.finished",
                "payload": {
                    "tool_use_id": call.call_id,
                    "tool_name": call.name,
                    "resultado": "erro" if result.is_error else "ok",
                },
            }))
            return result

        chat = functools.partial(
            chat_with_tools,
            model=spec.model,
            provider=spec.provider,
            org_id=str(ctx.org_id),
            api_key=api_key,
            require_explicit_key=True,
            temperature=spec.temperature if getattr(spec, "temperature", None) is not None else self._temperature,
            max_tokens=self._max_tokens,
            provider_impl=self._provider_impl,
        )
        if ctx.historico is not None:
            # ``system`` = a platform envelope (staff / other agent / event); ``user`` is ONLY the lead's own text.
            history = [
                ChatMessage.assistant(texto) if role == "assistant"
                else ChatMessage.system(texto) if role == "system"
                else ChatMessage.user(texto)
                for role, texto in ctx.historico
            ]
        else:
            history = self._history(ctx, prompt)
        messages: list[ChatMessage] = [ChatMessage.system(spec.prompt_append, cache=True)]
        if ctx.contexto_system is not None:
            # Dynamic per-turn section AFTER the cacheable compiled prompt (§2.1(b)); the route rendered
            # it from DB texts + the dossier.
            messages.append(ChatMessage.system(ctx.contexto_system))
        messages.extend(history)
        if ctx.mensagem_correcao:
            messages.append(ChatMessage.system(ctx.mensagem_correcao))
        if prompt:
            messages.append(ChatMessage.user(prompt))

        #: bytes of the FIRST request's messages (system + context + history + user): what the turn sent the model
        prompt_bytes = sum(len((m.content or "").encode("utf-8")) for m in messages)

        async def _chat(msgs: Any, specs_: Any) -> Any:
            if toolset is not None and toolset.should_stop is not None and toolset.should_stop():
                return ChatToolsResponse(text="", tool_calls=(), usage=LLMUsage(), finish_reason="stop")
            t0 = time.perf_counter()
            try:
                resp = await chat(_with_rolling_cache_breakpoint(msgs), specs_)
                if (
                    not (getattr(resp, "text", "") or "").strip()
                    and not getattr(resp, "tool_calls", ())
                    and getattr(resp, "finish_reason", None) == "length"
                ):
                    # Truncated before any answer (thinking ate the budget): a loud failure, never a silent empty reply.
                    raise LlmUpstreamError(
                        f"O modelo {spec.model} esgotou o limite de saída sem produzir texto (finish_reason=length)."
                    )
                return resp
            finally:
                medida["llm_ms"] += int((time.perf_counter() - t0) * 1000)
                medida["llm_calls"] += 1

        async def _run() -> None:
            try:
                # Cost per agent / per session: scope entered INSIDE this task (the context is copied at
                # create_task and the `with` opens and closes in the same task). An ephemeral (eval) turn has
                # no conversation row -> conversation_id stays null, never a throwaway id.
                with llm_usage_context(
                    product=ctx.caller_product or "agents",
                    agent_key=spec.key,
                    conversation_id=None if ctx.ephemeral else str(ctx.conversation_id),
                    org_id=str(ctx.org_id),
                    prompt_version=str(spec.version_id) if spec.version_id else None,
                ):
                    # ONE trace per turn: every LLM call (ai_usage row) and tool call below is a span of it.
                    async with span("agents.turn", kind="internal"):
                        result = await run_tool_loop(
                            messages,
                            list(toolset.tools) if toolset else [],
                            _handler if toolset else None,
                            chat=_chat,
                            max_iterations=min(self._max_iterations, max(1, spec.max_turns)),
                            fallback_reply=ctx.resposta_fallback,
                        )
            except asyncio.CancelledError:
                raise
            except BaseException as exc:  # noqa: BLE001 — handed to the generator, re-raised there
                queue.put_nowait(("error", exc))
            else:
                queue.put_nowait(("done", result))

        task = asyncio.create_task(_run(), name=f"llm-turn-{ctx.conversation_id}")
        try:
            while True:
                kind, value = await queue.get()
                if kind == "event":
                    yield value
                    continue
                if kind == "error":
                    mapped = _map_error(value, spec.provider)
                    if mapped is value:
                        raise value
                    raise mapped from value
                result = value
                break
        finally:
            if not task.done():
                task.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await task

        if result.text and result.text.strip():
            yield {
                "event": "message.new",
                "payload": {"role": "assistant", "texto": result.text, "blocks": []},
            }
        usage = result.usage
        yield {
            "event": "session.status",
            "payload": {
                "status": "ociosa",
                "sdk_session_id": None,
                "custo_usd": usage.cost_usd,
                "tokens_entrada": usage.prompt_tokens,
                "tokens_saida": usage.completion_tokens,
                "tokens_cache_leitura": usage.cache_read_tokens,
                "llm_ms": medida["llm_ms"], "tool_ms": medida["tool_ms"], "llm_calls": medida["llm_calls"],
                "tools_ms": dict(medida["tools_ms"]),
                "prompt_bytes": prompt_bytes,
                "esgotou_loop": bool(getattr(result, "exhausted", False)),
            },
        }

    async def structured_extract(
        self,
        *,
        provider: str,
        model: str,
        org_id: UUID,
        system: str,
        user: str,
        tool: ToolSpec,
        agent_key: str | None = None,
        conversation_id: UUID | None = None,
        purpose: str | None = None,
        product: str | None = None,
    ) -> tuple[dict[str, Any], Any]:
        """One structured-output call (Lais F-AG ``/resumo``): the model is
        FORCED to call ``tool`` (the provider-neutral structured-output path of
        the seed's tool calling), the call's arguments are returned with the
        turn's ``LLMUsage``. Same org-only key (B1) + budget guard as a turn;
        provider failures map to the typed runtime errors. No persistence here.

        ``purpose`` (``"summarize"`` / ``"extract"`` / ``"classify"`` ...): the seed's purpose policy picks the tier's
        model of the SAME provider (never another vendor — no silent failover) and it replaces ``model`` for this
        call; no routable model for the provider ⇒ ``model`` (the version's) stands. Omitted = ``model`` as before.
        Julia's main turn (``run_turn``) never passes a purpose: its per-version model is untouched."""
        await self.preflight(provider, org_id)
        api_key = self._resolve_key(provider, org_id)
        if purpose is not None:
            model = resolve_model(provider, purpose) or model
        try:
            with llm_usage_context(
                product=product or "agents", agent_key=agent_key,
                conversation_id=str(conversation_id) if conversation_id else None, org_id=str(org_id),
                purpose=purpose,
            ):
                response = await chat_with_tools(
                    [ChatMessage.system(system), ChatMessage.user(user)],
                    [tool],
                    model=model, provider=provider, org_id=str(org_id), api_key=api_key,
                    require_explicit_key=True, temperature=0.0, max_tokens=self._max_tokens,
                    tool_choice=tool.name, provider_impl=self._provider_impl,
                )
        except asyncio.CancelledError:
            raise
        except BaseException as exc:  # noqa: BLE001 — mapped to the typed error or re-raised
            mapped = _map_error(exc, provider)
            if mapped is exc:
                raise
            raise mapped from exc
        for call in response.tool_calls:
            if call.name == tool.name:
                return dict(call.arguments or {}), response.usage
        raise LlmUpstreamError("structured output: the model did not call the extraction tool")

    # ── internals ───────────────────────────────────────────────────────

    def _resolve_key(self, provider: str, org_id: UUID) -> str:
        key = self._key_resolver(provider, org_id)
        if not key:
            raise LlmNotConfiguredError(provider)
        return key

    def _history(self, ctx: TurnContext, prompt: str) -> list[ChatMessage]:
        """The conversation's last N stored messages as chat history.

        The route persists the user message BEFORE the turn runs, so the
        stored tail normally IS ``prompt``: that one trailing user row is
        dropped (the prompt is appended once, by the caller of this method).
        A caller that already stored the whole input and has no separate
        prompt passes ``prompt=""`` — nothing is dropped or appended then.
        An ephemeral context (an eval case) has no conversation rows."""
        if ctx.ephemeral or self._history_messages == 0:
            return []
        records = list(
            self._messages.list(ctx.org_id, ctx.conversation_id, limite=self._history_messages + 1)
        )
        if prompt:
            for i in range(len(records) - 1, -1, -1):
                if records[i].role == "user":
                    if records[i].texto == prompt:
                        del records[i]
                    break
        out: list[ChatMessage] = []
        for r in records[-self._history_messages:]:
            if r.role == "user" and r.texto:
                out.append(ChatMessage.user(r.texto))
            elif r.role == "assistant" and r.texto and r.texto.strip():
                out.append(ChatMessage.assistant(r.texto))
            # `system` rows are route notices ("O turno falhou."), never model input.
        return out
