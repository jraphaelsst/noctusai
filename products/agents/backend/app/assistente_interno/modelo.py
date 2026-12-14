"""The model port of a Bia turn: one tool-calling step (and the cheap triage classifier) through the seed LLM entry points.

Every call goes through ``chat_with_tools`` (metered, attributed through ``llm_usage_context``, budget/spend guards on),
with the org's own key. ``provider_impl`` is the seed seam tests fill with ``FakeProvider``; in production it is ``None``
and the registry's real provider runs. The turn never names a vendor: provider and model come from the published version."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Protocol
from uuid import UUID

from noctusai_lib.integrations.llm import ChatMessage, ToolSpec
from noctusai_lib.integrations.llm.attribution import llm_usage_context
from noctusai_lib.integrations.llm.tool_calling import ChatToolsResponse, chat_with_tools

__all__ = ["ModeloPort", "ModeloSeed", "Passo"]


@dataclass(frozen=True)
class Passo:
    texto: str
    chamadas: tuple[Any, ...]  # ToolCall
    modelo: str
    tokens_entrada: int
    tokens_saida: int
    custo_usd: float | None
    assistente: ChatMessage


class ModeloPort(Protocol):
    async def passo(self, mensagens: list[ChatMessage], ferramentas: list[ToolSpec]) -> Passo: ...

    async def classificar(self, sistema: str, texto: str) -> Passo:
        """The cheap tier's answer to ``texto`` under ``sistema`` (the injection triage); the usage rides along."""
        ...


class ModeloSeed:
    def __init__(
        self, *, org_id: UUID, provider: str, model: str, chave: Callable[[str, UUID], str | None],
        provider_impl: Any | None = None, temperatura: float = 0.3, max_tokens: int = 2048,
        usuario_id: UUID | None = None, conversa_id: UUID | None = None, produto: str | None = None,
    ) -> None:
        self._produto = produto or "agents"  # billed to the CALLER (the channel token's issuer), like every channel turn
        self._org, self._provider, self._model = org_id, provider, model
        self._chave, self._impl = chave, provider_impl
        self._temp, self._max_tokens = temperatura, max_tokens
        self._usuario, self._conversa = usuario_id, conversa_id

    def _atribuicao(self, purpose: str):
        return llm_usage_context(
            product=self._produto, feature="bia", purpose=purpose, org_id=str(self._org),
            user_id=str(self._usuario) if self._usuario else None,
            conversation_id=str(self._conversa) if self._conversa else None, agent_key="bia")

    def _api_key(self) -> str:
        k = self._chave(self._provider, self._org)
        if not k:
            from app.runtime.errors import LlmNotConfiguredError

            raise LlmNotConfiguredError(self._provider)
        return k

    async def passo(self, mensagens: list[ChatMessage], ferramentas: list[ToolSpec]) -> Passo:
        with self._atribuicao("chat"):
            r: ChatToolsResponse = await chat_with_tools(
                mensagens, ferramentas, model=self._model, provider=self._provider, org_id=str(self._org),
                api_key=self._api_key(), require_explicit_key=True, temperature=self._temp, max_tokens=self._max_tokens,
                provider_impl=self._impl)
        return self._passo(r)

    def _passo(self, r: ChatToolsResponse) -> Passo:
        u = r.usage
        return Passo(
            texto=r.text or "", chamadas=tuple(r.tool_calls), modelo=r.model_version or self._model,
            tokens_entrada=int(u.prompt_tokens or 0), tokens_saida=int(u.completion_tokens or 0), custo_usd=u.cost_usd,
            assistente=r.message)

    async def classificar(self, sistema: str, texto: str) -> Passo:
        with self._atribuicao("classify"):
            r = await chat_with_tools(
                [ChatMessage.system(sistema), ChatMessage.user(texto)], [],
                model=None if self._impl is None else self._model, provider=self._provider, org_id=str(self._org),
                api_key=self._api_key(), require_explicit_key=True, temperature=0.0, max_tokens=64,
                provider_impl=self._impl, purpose="classify")
        return self._passo(r)
