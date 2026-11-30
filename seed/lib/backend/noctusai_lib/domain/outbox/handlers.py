"""`DeliveryHandler` -- the per-destination seam -- and the registry the service routes through.

A handler owns ONE destination (`vista`, later `portal`, `mailchimp` ...): it says which operations it supports and delivers one
message, translating the vendor's outcome into a `DeliveryResult`. It never raises for a vendor refusal (that is a verdict);
an exception escaping it is treated as a transient bug and retried, up to `max_tentativas`. The vendor adapter lives with the
vendor (`noctusai_lib.integrations.<vendor>.outbox_handler`); the organ never imports one.
"""
from __future__ import annotations

from typing import Iterable, Protocol, runtime_checkable

from .types import DeliveryResult, Mensagem


@runtime_checkable
class DeliveryHandler(Protocol):
    #: the destination key (`obx_mensagens.destino`)
    destino: str

    def suporta(self, operacao: str) -> bool:
        """False => the message is `nao_suportado` at enqueue time (never sent) and the consumer's callback opens a demand."""
        ...

    async def entregar(self, mensagem: Mensagem) -> DeliveryResult:
        ...


class HandlerRegistry:
    """destino -> handler. One handler per destination; registering a second one for the same destino is a wiring bug."""

    def __init__(self, handlers: Iterable[DeliveryHandler] = ()) -> None:
        self._by_destino: dict[str, DeliveryHandler] = {}
        for h in handlers:
            self.register(h)

    def register(self, handler: DeliveryHandler) -> None:
        destino = getattr(handler, "destino", None)
        if not isinstance(destino, str) or not destino:
            raise ValueError("a DeliveryHandler must declare a non-empty `destino`")
        if destino in self._by_destino:
            raise ValueError(f"destino {destino!r} already has a handler")
        self._by_destino[destino] = handler

    def get(self, destino: str) -> DeliveryHandler | None:
        return self._by_destino.get(destino)

    def destinos(self) -> tuple[str, ...]:
        return tuple(sorted(self._by_destino))


class FakeDeliveryHandler:
    """A scriptable handler for tests and dev: `supported` operations, and a queue of verdicts per operation (the last one
    repeats). Records every message it was asked to deliver in `entregues`."""

    def __init__(self, destino: str, supported: Iterable[str], verdicts: dict[str, list[DeliveryResult]] | None = None) -> None:
        self.destino = destino
        self._supported = set(supported)
        self._verdicts = {k: list(v) for k, v in (verdicts or {}).items()}
        self.entregues: list[Mensagem] = []

    def suporta(self, operacao: str) -> bool:
        return operacao in self._supported

    def script(self, operacao: str, *verdicts: DeliveryResult) -> None:
        self._verdicts[operacao] = list(verdicts)

    async def entregar(self, mensagem: Mensagem) -> DeliveryResult:
        self.entregues.append(mensagem)
        queue = self._verdicts.get(mensagem.operacao) or [DeliveryResult.entregue({"ok": True})]
        result = queue[0] if len(queue) == 1 else queue.pop(0)
        if isinstance(result, BaseException):  # scripted crash (the service must survive it)
            raise result
        return result


__all__ = ["DeliveryHandler", "FakeDeliveryHandler", "HandlerRegistry"]
