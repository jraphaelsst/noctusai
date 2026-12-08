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

import asyncio
import inspect
import re
from typing import Any, Awaitable, Callable, Optional, Union

from ..outbox.types import DeliveryResult, Mensagem
from .errors import RunNotFound
from .service import AgentInboxService, ResolvedSend

#: `provider(send, idem_key)`: deliver the draft (sync or async); return nothing. Raise `ProviderNotSent` when it is CERTAIN nothing went
#: out (retried), `ProviderRefused` when it was refused for good, `ProviderUncertain` or anything else when it may have gone out.
Provider = Callable[[ResolvedSend, str], Union[None, Awaitable[None]]]

#: the only shape a stored code may have: lowercase letters and underscores. Anything else (digits, spaces, a name, a phone number a
#: provider put in its message) is replaced by `provider_error`: a code can never carry a person's data into the outbox's rows.
_CODE = re.compile(r"^[a-z_]{1,40}$")


def _code(text: object, default: str = "provider_error") -> str:
    value = str(text)
    return value if _CODE.fullmatch(value) else default


class ProviderRefused(Exception):
    """The provider definitively refused this message (never retried)."""

    def __init__(self, code: str = "provider_refused") -> None:
        super().__init__(_code(code, "provider_refused"))
        self.code = _code(code, "provider_refused")


class ProviderUncertain(Exception):
    """The provider may or may not have sent it (a timeout after the request left): the outbox marks it uncertain and a person checks."""

    def __init__(self, code: str = "provider_uncertain") -> None:
        super().__init__(_code(code, "provider_uncertain"))
        self.code = _code(code, "provider_uncertain")


class ProviderNotSent(Exception):
    """It is CERTAIN nothing went out (connection refused before any byte, a rate limit answered before accepting): the ONLY exception the
    handler retries. Anything else raised by a provider is treated as uncertain, because a retry could message a person twice."""

    def __init__(self, code: str = "provider_not_sent") -> None:
        super().__init__(_code(code, "provider_not_sent"))
        self.code = _code(code, "provider_not_sent")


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
            # the organ and a sync provider are blocking calls: never on the event loop that drains the whole outbox
            res = await asyncio.to_thread(self._svc.resolve, mensagem.org_id, run_id)
        except RunNotFound:
            return DeliveryResult.definitivo("run_nao_encontrada")  # a reference to nothing never becomes a run
        except Exception as exc:  # noqa: BLE001 - the organ is unreachable: nothing was resolved, so nothing was sent: transient
            return DeliveryResult.transitorio(f"resolve_{_code(type(exc).__name__.lower(), 'error')}")
        if res.send is None:
            code = _code(res.reason or "recusado", "recusado")
            return DeliveryResult.definitivo(code) if res.permanent else DeliveryResult.transitorio(code)
        try:
            key = res.send.idem_key or mensagem.idem_key
            if inspect.iscoroutinefunction(self._provider):
                await self._provider(res.send, key)
            else:
                out: Optional[Any] = await asyncio.to_thread(self._provider, res.send, key)
                if inspect.isawaitable(out):
                    await out
        except ProviderNotSent as exc:
            return DeliveryResult.transitorio(exc.code)
        except ProviderRefused as exc:
            return DeliveryResult.definitivo(exc.code)
        except ProviderUncertain as exc:
            return DeliveryResult.incerto(exc.code)
        except Exception as exc:  # noqa: BLE001 - it may have gone out: UNCERTAIN, never retried blindly; only the type, never the message
            return DeliveryResult.incerto(f"provider_{_code(type(exc).__name__.lower(), 'error')}")
        return DeliveryResult.entregue({"ok": True})


__all__ = ["AgentSendDelivery", "Provider", "ProviderNotSent", "ProviderRefused", "ProviderUncertain"]
