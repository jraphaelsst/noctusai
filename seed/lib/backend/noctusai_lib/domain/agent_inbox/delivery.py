"""`AgentSendDelivery` -- the ONE way an agent-inbox send leaves through the outbox organ.

The sink enqueues a REFERENCE (run id, agent, hop); this handler turns it into a delivery: it resolves the content at the last moment
(`AgentInboxService.resolve`), hands it to the host's `provider`, and returns CODES only. Three rules, each the reason this wrapper exists:

* nothing personal reaches the outbox: the outbox stores whatever a handler returns (`resposta`, `ultimo_erro`) in rows and an append-only
  event log it cannot take back, so this handler never returns the provider's reply or an exception message, only a fixed code;
* a refusal is never a false "delivered": erased / expired / too old / not a send is DEFINITIVE (the message dies, nothing is sent);
  switch off / quiet / approval missing is TRANSIENT (retried until it changes or the outbox gives up);
* the provider is told the run's idempotency key and MUST dedupe on it: resolving is not claiming (two deliveries of one run both
  resolve), so a retry after an uncertain provider call is only safe if the provider honours the key.

Hosts use this wrapper; a handler that calls `resolve_send` and returns the provider's answer breaks the first rule.
"""
from __future__ import annotations

import inspect
from typing import Any, Awaitable, Callable, Optional, Union

from ..outbox.types import DeliveryResult, Mensagem
from .service import AgentInboxService, ResolvedSend
from .errors import RunNotFound

#: `provider(send, idem_key)`: deliver the draft (sync or async); return nothing; raise `ProviderRefused` / `ProviderUncertain` or anything else
Provider = Callable[[ResolvedSend, str], Union[None, Awaitable[None]]]


class ProviderRefused(Exception):
    """The provider definitively refused this message (never retried). The code is stored in the outbox: a short token, never content."""

    def __init__(self, code: str = "provider_refused") -> None:
        super().__init__(code)
        self.code = _code(code)


class ProviderUncertain(Exception):
    """The provider may or may not have sent it (a timeout after the request left): the outbox marks it uncertain and a person checks."""

    def __init__(self, code: str = "provider_uncertain") -> None:
        super().__init__(code)
        self.code = _code(code)


def _code(text: str) -> str:
    keep = "".join(c for c in str(text).lower() if c.isalnum() or c == "_")[:40]
    return keep or "provider_error"


class AgentSendDelivery:
    """Outbox `DeliveryHandler` for the agent inbox: `destino` / `operacao` are the ones the `OutboxSendSink` was built with."""

    def __init__(self, service: AgentInboxService, provider: Provider, *, destino: str, operacao: str) -> None:
        self._svc, self._provider, self.destino, self._operacao = service, provider, destino, operacao

    def suporta(self, operacao: str) -> bool:
        return operacao == self._operacao

    async def entregar(self, mensagem: Mensagem) -> DeliveryResult:
        run_id = str((mensagem.payload or {}).get("run_id") or "")
        if not run_id:
            return DeliveryResult.definitivo("sem_referencia")
        try:
            res = self._svc.resolve(mensagem.org_id, run_id)
        except RunNotFound:
            return DeliveryResult.definitivo("run_nao_encontrada")  # a reference to nothing never becomes a run
        except Exception as exc:  # noqa: BLE001 - the organ is unreachable: transient, and only the type is recorded
            return DeliveryResult.transitorio(f"resolve_{_code(type(exc).__name__)}")
        if res.send is None:
            code = _code(res.reason or "recusado")
            return DeliveryResult.definitivo(code) if res.permanent else DeliveryResult.transitorio(code)
        try:
            out: Optional[Any] = self._provider(res.send, res.send.idem_key or mensagem.idem_key)
            if inspect.isawaitable(out):
                await out
        except ProviderRefused as exc:
            return DeliveryResult.definitivo(exc.code)
        except ProviderUncertain as exc:
            return DeliveryResult.incerto(exc.code)
        except Exception as exc:  # noqa: BLE001 - never the message of the error (it may quote the draft): the type only
            return DeliveryResult.transitorio(f"provider_{_code(type(exc).__name__)}")
        return DeliveryResult.entregue({"ok": True})


__all__ = ["AgentSendDelivery", "Provider", "ProviderRefused", "ProviderUncertain"]
