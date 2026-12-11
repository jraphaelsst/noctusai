"""The extraction event log -- one APPEND-ONLY row per state transition of a document's extraction (E1).

IDS AND ENUMS ONLY. A row carries who (org), which document (`alvo` + `documento_id`), the type, `de -> para`, the outcome,
the attempt, the cost and the duration -- never the document text, never a field value, never a person's data. `motivo` is a
short closed CODE (an error code, a stage name), truncated defensively; a free-text message must never be passed as one.

What this makes measurable (all `GROUP BY` over this table): success rate per document type, cost per document type and per
month, time to extract (`duracao_ms`), how many runs a document needed (`tentativa`), how often the budget deferred a read.

Seam: `EventLog` (Protocol) / `InMemoryEventLog` (Fake) / `TableEventLog` (Real: the product's own PostgREST client through a
`table(name)` callable) / `make_event_log`. `registrar` NEVER raises: an event that cannot be written is logged at WARNING
(with the ids) and returned as `False` -- losing a measurement must not fail the extraction it describes, and must not be silent.
"""
from __future__ import annotations

import logging
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Optional, Protocol
from uuid import uuid4

from .states import Estado, Resultado

logger = logging.getLogger(__name__)

__all__ = [
    "EVENTS_TABLE",
    "EventLog",
    "ExtractionEvent",
    "InMemoryEventLog",
    "MOTIVO_MAX",
    "TableEventLog",
    "make_event_log",
]

EVENTS_TABLE = "document_extraction_events"
MOTIVO_MAX = 64


def _agora() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class ExtractionEvent:
    org_id: str
    #: The product's documents table the row lives in (`cliente_documentos`, `processo_documentos`, ...): the target KIND.
    alvo: str
    documento_id: str
    para_estado: Estado
    resultado: Resultado
    tipo_documento: Optional[str] = None
    de_estado: Optional[Estado] = None
    tentativa: Optional[int] = None
    #: A closed code (error code / stage). Never free text.
    motivo: Optional[str] = None
    custo_usd: Optional[float] = None
    duracao_ms: Optional[int] = None
    id: str = field(default_factory=lambda: str(uuid4()))
    criado_em: str = field(default_factory=_agora)

    def to_row(self) -> dict[str, Any]:
        row = asdict(self)
        row["para_estado"] = self.para_estado.value
        row["resultado"] = self.resultado.value
        row["de_estado"] = self.de_estado.value if self.de_estado else None
        row["org_id"] = str(self.org_id)
        row["documento_id"] = str(self.documento_id)
        if self.motivo is not None:
            row["motivo"] = str(self.motivo)[:MOTIVO_MAX]
        if self.custo_usd is not None:
            row["custo_usd"] = round(float(self.custo_usd), 6)
        return row


class EventLog(Protocol):
    def registrar(self, evento: ExtractionEvent) -> bool:
        """Append the event. Never raises; `False` (and a WARNING) when it could not be written."""


class InMemoryEventLog:
    """Fake -- keeps the events in a list (`events`); `fail_with` forces a write failure."""

    def __init__(self) -> None:
        self.events: list[ExtractionEvent] = []
        self.fail_with: Optional[Exception] = None

    def registrar(self, evento: ExtractionEvent) -> bool:
        if self.fail_with is not None:
            logger.warning("document_extraction: event not recorded (%s) doc=%s", self.fail_with, evento.documento_id)
            return False
        self.events.append(evento)
        return True


class TableEventLog:
    """Real -- INSERT into `document_extraction_events` through the product's client (`table(name)` returns a builder)."""

    def __init__(self, table: Callable[[str], Any]) -> None:
        self._table = table

    def registrar(self, evento: ExtractionEvent) -> bool:
        try:
            self._table(EVENTS_TABLE).insert(evento.to_row()).execute()
        except Exception as exc:  # noqa: BLE001 - a measurement must never fail the extraction it describes
            logger.warning(
                "document_extraction: event not recorded org=%s doc=%s para=%s: %s",
                evento.org_id, evento.documento_id, evento.para_estado.value, exc,
            )
            return False
        return True


def make_event_log(kind: str = "table", *, table: Optional[Callable[[str], Any]] = None) -> EventLog:
    if kind == "memory":
        return InMemoryEventLog()
    if kind == "table":
        if table is None:
            raise ValueError("make_event_log('table') needs `table`")
        return TableEventLog(table)
    raise ValueError(f"unknown event log kind {kind!r}")
