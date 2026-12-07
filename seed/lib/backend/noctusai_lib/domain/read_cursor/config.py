"""`ReadCursorConfig` + fixed vocabulary of the read-cursor organ."""
from __future__ import annotations

import re
from dataclasses import dataclass

from noctusai_lib.domain.event_store.config import NAME_PATTERN

_IDENT_RE = re.compile(r"^[a-z_][a-z0-9_]{0,62}$")
_NAME_RE = re.compile(NAME_PATTERN)

DEFAULT_CURSORS_TABLE = "read_cursors"
DEFAULT_ADVANCES_TABLE = "read_cursor_avancos"
RPC_NAMES: tuple[str, ...] = ("read_cursor_advance", "read_cursor_unread", "read_cursor_unread_counts")
#: A bulk unread query is bounded (the list screen shows a page, never the whole table).
MAX_BULK_STREAMS = 200


@dataclass(frozen=True)
class ReadCursorConfig:
    """`schema` = the product schema, the one that holds the event store (`es_events`/`es_streams`)."""

    schema: str
    cursors_table: str = DEFAULT_CURSORS_TABLE
    advances_table: str = DEFAULT_ADVANCES_TABLE

    def __post_init__(self) -> None:
        for what, v in (("schema", self.schema), ("cursors_table", self.cursors_table), ("advances_table", self.advances_table)):
            if not _IDENT_RE.match(v or ""):
                raise ValueError(f"invalid {what} {v!r}")
        if self.cursors_table == self.advances_table:
            raise ValueError("cursors_table and advances_table must differ")


def valid_stream_type(value: object) -> bool:
    return isinstance(value, str) and bool(_NAME_RE.match(value))


__all__ = ["DEFAULT_ADVANCES_TABLE", "DEFAULT_CURSORS_TABLE", "MAX_BULK_STREAMS", "RPC_NAMES", "ReadCursorConfig",
           "valid_stream_type"]
