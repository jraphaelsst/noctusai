"""`RecordAccessConfig` + the organ's fixed vocabulary (event names, table, role pattern).

One organ per product schema, riding the schema's event store (`event_store_migration` must be applied first).
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from noctusai_lib.domain.event_store.config import NAME_PATTERN

#: The two intent-named events. They live IN the record's own stream (`processo_venda/<id>`), next to its domain events.
ACESSO_CONCEDIDO = "acesso_concedido"
ACESSO_REVOGADO = "acesso_revogado"
ACCESS_EVENT_TYPES: tuple[str, ...] = (ACESSO_CONCEDIDO, ACESSO_REVOGADO)

#: `papel` is a machine name the product's pack declares (`corretor`, `gestor`): never free text (LGPD: events are immutable).
PAPEL_PATTERN = r"^[a-z][a-z0-9_]{0,40}$"
_PAPEL_RE = re.compile(PAPEL_PATTERN)
_IDENT_RE = re.compile(r"^[a-z_][a-z0-9_]{0,62}$")
_NAME_RE = re.compile(NAME_PATTERN)

#: The sync projection's name, handler and the helper function (fixed so tooling needs no per-product config).
PROJECTION_NAME = "record_access"
HANDLER_NAME = "record_access_apply"
HELPER_NAME = "has_record_access"
DEFAULT_TABLE = "record_access_participantes"


def valid_papel(papel: object) -> bool:
    return isinstance(papel, str) and bool(_PAPEL_RE.match(papel))


@dataclass(frozen=True)
class RecordAccessConfig:
    """`schema` = the product schema (same one as its event store); `stream_types` = the streams whose events this
    organ projects (`("processo_venda",)`): the projection only sees those."""

    schema: str
    stream_types: tuple[str, ...]
    table: str = DEFAULT_TABLE

    def __post_init__(self) -> None:
        if not _IDENT_RE.match(self.schema or ""):
            raise ValueError(f"invalid schema {self.schema!r}")
        if not _IDENT_RE.match(self.table or ""):
            raise ValueError(f"invalid table {self.table!r}")
        if not self.stream_types or any(not isinstance(t, str) or not _NAME_RE.match(t) for t in self.stream_types):
            raise ValueError("stream_types: a non-empty tuple of stream-type machine names")


__all__ = ["ACCESS_EVENT_TYPES", "ACESSO_CONCEDIDO", "ACESSO_REVOGADO", "DEFAULT_TABLE", "HANDLER_NAME", "HELPER_NAME",
           "PAPEL_PATTERN", "PROJECTION_NAME", "RecordAccessConfig", "valid_papel"]
