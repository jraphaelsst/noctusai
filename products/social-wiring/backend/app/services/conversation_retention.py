"""Time-based retention of WhatsApp conversations (gap L1): social-wiring's side of the seed organ
`noctusai_lib.integrations.whatsapp.inbox.retention`.

The published Julia privacy notice promises 180 days (`julia_aviso_service.RETENCAO_DIAS`). This module supplies the
three product seams the organ needs:

* `SwChatRetentionSource` -- chats of `whatsapp_chats` idle past the cutoff (last message, else creation) and whether each
  is tied to a card: the stored `cliente_id` (migration 220) OR a cliente whose canonical phone is the chat's (the link is
  stored lazily, so a not-yet-stored link must still protect the chat). A lookup failure raises -- an unknown link is
  never read as "not linked";
* the eraser -- `julia_agente_service.apagar_dados_do_chat`, the SAME function the operator's "apagar-dados" route runs
  (messages, WhatsApp contact, inbox row, Julia rows, agents' lead). Not re-implemented here;
* `SwRetentionEventSink` -- append-only rows in `conversation_retention_events` (migration 392): counts and opaque refs.

`RETENTION_PURGE_MODE` (settings `retention_purge_mode`) = `off | dry_run | delete`, default `dry_run`. Nothing in the
product sets `delete`; moving to it is the owner's explicit, separate decision after reading the dry-run numbers.
"""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Iterator, Optional
from uuid import UUID

from noctusai_lib.integrations.whatsapp.inbox.retention import (
    ChatEraser,
    IdleChat,
    RetentionEvent,
    RetentionRunReport,
    run_conversation_retention,
)

from app.services import chat_cliente_link

logger = logging.getLogger(__name__)

EVENTS_TABLE = "conversation_retention_events"
CHATS_TABLE = "whatsapp_chats"
#: PostgREST caps a response at 1 000 rows; the read pages by this size.
_PAGE = 1000
_MAX_PAGES = 10_000  # 10M chats: a runaway pager is an error, never a silent truncation


def _parse_ts(value: Any) -> Optional[datetime]:
    if not value:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


class SwChatRetentionSource:
    """Real `RetentionSource` over `social_wiring.whatsapp_chats` (a scoped admin client)."""

    def __init__(self, client: Any) -> None:
        self._client = client

    def _pages(self, build: Any) -> Iterator[dict]:
        for page in range(_MAX_PAGES):
            start = page * _PAGE
            rows = (
                build(self._client.table(CHATS_TABLE).select("org_id,connection_id,chat_id,last_message_at,created_at,cliente_id"))
                .order("connection_id").order("chat_id").range(start, start + _PAGE - 1).execute().data or []
            )
            yield from rows
            if len(rows) < _PAGE:
                return
        raise RuntimeError(f"conversation retention: more than {_MAX_PAGES * _PAGE} chats -- refusing to truncate silently")

    def idle_chats(self, cutoff: datetime) -> list[IdleChat]:
        iso = cutoff.isoformat()
        rows = [
            *self._pages(lambda q: q.lt("last_message_at", iso)),
            *self._pages(lambda q: q.is_("last_message_at", "null").lt("created_at", iso)),
        ]
        idle: list[tuple[dict, datetime]] = []
        for row in rows:
            # The DB filter is the efficient pass; this re-check is the authoritative one (the cutoff rule lives HERE).
            last = _parse_ts(row.get("last_message_at")) or _parse_ts(row.get("created_at"))
            if last is not None and last < cutoff:
                idle.append((row, last))
        # Stored link first; the phone-derived link only for the not-yet-linked, one batched lookup per org.
        derived: dict[tuple[str, str], bool] = {}
        by_org: dict[str, list[str]] = {}
        for row, _ in idle:
            if not row.get("cliente_id"):
                by_org.setdefault(str(row["org_id"]), []).append(str(row["chat_id"]))
        for org_id, chat_ids in by_org.items():
            found = chat_cliente_link.clientes_por_chat(self._client, UUID(org_id), chat_ids)
            for cid in found:
                derived[(org_id, cid)] = True
        return [
            IdleChat(
                org_id=UUID(str(row["org_id"])), connection_id=UUID(str(row["connection_id"])), chat_id=str(row["chat_id"]),
                last_activity_at=last,
                deal_linked=bool(row.get("cliente_id")) or derived.get((str(row["org_id"]), str(row["chat_id"])), False),
            )
            for row, last in idle
        ]

    def still_purgeable(self, chat: IdleChat, cutoff: datetime) -> bool:
        rows = (
            self._client.table(CHATS_TABLE).select("org_id,connection_id,chat_id,last_message_at,created_at,cliente_id")
            .eq("connection_id", str(chat.connection_id)).eq("chat_id", chat.chat_id).execute().data or []
        )
        if not rows:
            return False  # already gone
        row = rows[0]
        last = _parse_ts(row.get("last_message_at")) or _parse_ts(row.get("created_at"))
        if row.get("cliente_id") or last is None or last >= cutoff:
            return False
        return not chat_cliente_link.clientes_por_chat(self._client, chat.org_id, [chat.chat_id])


class SwRetentionEventSink:
    """Real `RetentionEventSink`: one INSERT per event into the append-only table."""

    def __init__(self, client: Any) -> None:
        self._client = client

    def record(self, event: RetentionEvent) -> None:
        self._client.table(EVENTS_TABLE).insert(event.as_row()).execute()


@dataclass(frozen=True)
class _ConnectionRef:
    """What `apagar_dados_do_chat` reads of a connection (id + org) -- stands in when the connection row is gone."""

    id: UUID
    org_id: UUID


class AgentsHalfNotErased(RuntimeError):
    """`apagar_dados_do_chat` finished the SW half but not the agents half: counted as a failed erase."""


def make_chat_eraser(client: Any, *, store: Any, agents_client_factory: Any, buffer: Any = None) -> ChatEraser:
    """The eraser = the operator's deletion (`apagar_dados_do_chat`), run from the job's worker thread."""
    from app.services import julia_agente_service as julia

    def erase(chat: IdleChat) -> None:
        record = store.get_connection(connection_id=chat.connection_id, org_id=chat.org_id)
        connection: Any = record if record is not None else _ConnectionRef(chat.connection_id, chat.org_id)
        res = asyncio.run(julia.apagar_dados_do_chat(
            client=client, connection=connection, chat_id=chat.chat_id,
            agents_client=agents_client_factory(chat.org_id),
            agent_key=(getattr(record, "agente_leads_key", None) or julia.DEFAULT_AGENT_KEY),
            buffer=buffer,
        ))
        if not res.agents_ok:
            # SW's own rows are gone but the agents half (the lead) is NOT: that is a FAILED erase, never an erased one,
            # so the run's `failed_count` shows the owner exactly how many chats still hold data in agents.
            raise AgentsHalfNotErased(f"agents half not erased (org={chat.org_id})")

    return erase


def _lazy_eraser(client: Any, cfg: Any) -> ChatEraser:
    """Builds the delete-path collaborators only when the first chat is actually erased, so `dry_run` / `off` never
    need the encryption key, the agents link or the Redis buffer."""
    holder: dict[str, ChatEraser] = {}

    def erase(chat: IdleChat) -> None:
        if "fn" not in holder:
            from app.dependencies import get_admin_client
            from app.services import julia_agente_service as julia
            from app.services.conversation_module import get_conversation_module
            from app.services.whatsapp_connection_store import build_whatsapp_connection_store

            module = get_conversation_module()
            holder["fn"] = make_chat_eraser(
                client,
                store=build_whatsapp_connection_store(get_admin_client(), encryption_key=cfg.encryption_key),
                agents_client_factory=lambda org_id: julia.resolve_agents_client(org_id, cfg=cfg),
                buffer=module.buffer if module else None,
            )
        holder["fn"](chat)

    return erase


def run_conversation_retention_pass(
    *, client: Any = None, cfg: Any = None, mode: Any = None, now: Optional[datetime] = None,
    eraser: Optional[ChatEraser] = None, retention_days: Optional[int] = None,
) -> RetentionRunReport:
    """One pass of the nightly job (test seams: every argument). Mode and window come from settings."""
    if cfg is None:
        from app.config import settings as cfg
    if client is None:
        from app.modules.card_hub.deps import get_card_hub_client

        client = get_card_hub_client()
    return run_conversation_retention(
        mode=mode if mode is not None else cfg.retention_purge_mode,
        retention_days=retention_days if retention_days is not None else cfg.conversation_retention_days,
        source=SwChatRetentionSource(client), erase=eraser or _lazy_eraser(client, cfg),
        sink=SwRetentionEventSink(client), now=now,
    )


__all__ = [
    "EVENTS_TABLE", "SwChatRetentionSource", "SwRetentionEventSink", "make_chat_eraser", "run_conversation_retention_pass",
]
