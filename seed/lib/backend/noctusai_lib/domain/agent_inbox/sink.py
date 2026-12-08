"""Where a `send` outcome goes: a `SendSink`. The real one is the OUTBOX organ (delivery, idempotency, retry, per-org switch);
this organ never reimplements delivery."""
from __future__ import annotations

from typing import Any, Mapping, Optional, Protocol, runtime_checkable


@runtime_checkable
class SendSink(Protocol):
    """Put one run's send on the outbound path BY REFERENCE: the run id, the idempotency key, the agent and the hop, and nothing else. No
    subject, no draft, no correlation id: the outbox must never hold personal content the organ cannot take back. The delivery handler
    asks the organ for the content at the last moment (`AgentInboxService.resolve_send`), which refuses a run that was erased or expired
    in the meantime. MUST be idempotent on `idem_key` (a repeat is not a second send)."""

    def enqueue(self, org_id: str, *, agent_key: str, run_id: str, idem_key: str, hop: int = 0) -> None: ...


class OutboxSendSink:
    """`SendSink` over the outbox organ: one `enfileirar` per run, keyed by the run's idempotency key, carrying a REFERENCE only
    (`run_id`, `agent_key`, `hop`). The outbox's own per-org switch (default OFF) still decides whether the message leaves or stays
    `retido`. Hosts register `AgentSendDelivery` (delivery.py) as the destination's outbox handler: it resolves the content at delivery, refuses an erased / expired / stale run for good, and returns codes only. Do not write a handler of your own around `resolve_send`."""

    def __init__(self, outbox: Any, *, destino: str, operacao: str, autor: str = "agent_inbox") -> None:
        self._outbox, self._destino, self._operacao, self._autor = outbox, destino, operacao, autor

    def enqueue(self, org_id: str, *, agent_key: str, run_id: str, idem_key: str, hop: int = 0) -> None:
        self._outbox.enfileirar(
            org_id, destino=self._destino, operacao=self._operacao,
            payload={"agent_key": agent_key, "run_id": run_id, "hop": hop},
            idem_key=idem_key, motivo="agent run", autor=self._autor, origem_evento_ref=f"agent_inbox_run:{run_id}",
        )


class FakeSendSink:
    """Records what was enqueued (the reference only); dedupes on `idem_key` like the outbox does."""

    def __init__(self, *, fail_times: int = 0) -> None:
        self.sent: dict[str, dict] = {}
        self.calls = 0
        self._fail_times = fail_times

    def enqueue(self, org_id: str, *, agent_key: str, run_id: str, idem_key: str, hop: int = 0) -> None:
        self.calls += 1
        if self._fail_times > 0:
            self._fail_times -= 1
            raise RuntimeError("outbox unavailable")
        self.sent.setdefault(f"{org_id}:{idem_key}", {"agent_key": agent_key, "run_id": run_id, "hop": hop})


__all__ = ["FakeSendSink", "OutboxSendSink", "SendSink"]
