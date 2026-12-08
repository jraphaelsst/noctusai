"""Where a `send` outcome goes: a `SendSink`. The real one is the OUTBOX organ (delivery, idempotency, retry, per-org switch);
this organ never reimplements delivery."""
from __future__ import annotations

from typing import Any, Mapping, Optional, Protocol, runtime_checkable


@runtime_checkable
class SendSink(Protocol):
    """Put one run's draft on the outbound path. MUST be idempotent on `idem_key` (a repeat is not a second send)."""

    def enqueue(self, org_id: str, *, agent_key: str, subject_key: str, run_id: str, idem_key: str, draft: Mapping[str, Any],
                hop: int = 0, correlation_id: Optional[str] = None) -> None: ...


class OutboxSendSink:
    """`SendSink` over the outbox organ: one `enfileirar` per run, keyed by the run's idempotency key. The outbox's own per-org
    switch (default OFF) still decides whether the message leaves or stays `retido`."""

    def __init__(self, outbox: Any, *, destino: str, operacao: str, autor: str = "agent_inbox") -> None:
        self._outbox, self._destino, self._operacao, self._autor = outbox, destino, operacao, autor

    def enqueue(self, org_id: str, *, agent_key: str, subject_key: str, run_id: str, idem_key: str, draft: Mapping[str, Any],
                hop: int = 0, correlation_id: Optional[str] = None) -> None:
        self._outbox.enfileirar(
            org_id, destino=self._destino, operacao=self._operacao,
            payload={"agent_key": agent_key, "subject_key": subject_key, "draft": dict(draft), "hop": hop, "correlation_id": correlation_id},
            idem_key=idem_key, motivo=f"agent run {run_id}", autor=self._autor, origem_evento_ref=f"agent_inbox_run:{run_id}",
        )


class FakeSendSink:
    """Records what was enqueued; dedupes on `idem_key` like the outbox does."""

    def __init__(self, *, fail_times: int = 0) -> None:
        self.sent: dict[str, dict] = {}
        self.calls = 0
        self._fail_times = fail_times

    def enqueue(self, org_id: str, *, agent_key: str, subject_key: str, run_id: str, idem_key: str, draft: Mapping[str, Any],
                hop: int = 0, correlation_id: Optional[str] = None) -> None:
        self.calls += 1
        if self._fail_times > 0:
            self._fail_times -= 1
            raise RuntimeError("outbox unavailable")
        self.sent.setdefault(f"{org_id}:{idem_key}", {"agent_key": agent_key, "subject_key": subject_key, "run_id": run_id,
                                                       "draft": dict(draft), "hop": hop, "correlation_id": correlation_id})


__all__ = ["FakeSendSink", "OutboxSendSink", "SendSink"]
