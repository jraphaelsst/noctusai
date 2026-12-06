"""Read cursor -- "what is new for ME in this record", per (user, stream): `ultima_versao_vista`.

The cursor is NOT a domain event (an open-the-record click must not compete for the stream's `expected_version`);
every ADVANCE lands in an append-only table so "time until seen" is measurable. Compose with `record_access`: ask
`RecordAccess.can_access` before `unread` / `advance` (the RPCs are service-role only and trust their caller).

    sql = read_cursor_migration(ReadCursorConfig(schema="social_wiring"))       # after event_store_migration
    cur = make_read_cursor_store("supabase", client=db)                         # or ("fake", event_store=fake_es)
    cur.unread(org, user, "processo_venda", pid, event_types=audience_types)    # -> Unread(unread=3, ...)
    cur.advance(org, user, "processo_venda", pid, version=loaded.version)       # -> monotonic, clamped
    cur.unread_counts(org, user, "processo_venda", page_ids, event_types=...)   # the list screen, one call

Second consumer: the WhatsApp inbox keeps a TIMESTAMP cursor (`last_read_at`); its convergence is a named marker in
`integrations/whatsapp/inbox/store.py`.
"""
from .config import (
    DEFAULT_ADVANCES_TABLE,
    DEFAULT_CURSORS_TABLE,
    MAX_BULK_STREAMS,
    RPC_NAMES,
    ReadCursorConfig,
)
from .port import (
    CursorOutcome,
    FakeReadCursorStore,
    ReadCursorStore,
    RealSupabaseReadCursorStore,
    Unread,
    make_read_cursor_store,
    unread_events,
)
from .sql import MIGRATION_HEADER, read_cursor_migration

__all__ = [
    "CursorOutcome", "DEFAULT_ADVANCES_TABLE", "DEFAULT_CURSORS_TABLE", "FakeReadCursorStore", "MAX_BULK_STREAMS",
    "MIGRATION_HEADER", "RPC_NAMES", "ReadCursorConfig", "ReadCursorStore", "RealSupabaseReadCursorStore", "Unread",
    "make_read_cursor_store", "read_cursor_migration", "unread_events",
]
