"""Durable persistence + idempotency for WhatsApp / chat messages.

Mirrors the whatsapp-scheduling pattern: every inbound + outbound is
persisted to `social_wiring.conversation_messages` with
``UNIQUE(provider_message_id)`` driving dedup. The duplicate-INSERT
attempt trips the unique constraint and the caller treats the
exception as "already processed" — atomic across the
``message`` + ``message.any`` race that WAHA subscribes us to.

The Redis-backed memory list under ``whatsapp:chatbot:{session_id}``
stays the runtime-fast recall layer the chatbot reads to build its
OpenAI messages; this store is the durable audit log.

Per-connection chat queries (014_whatsapp_chat_per_connection.sql):
  - ``list_chats(connection_id)`` — grouped inbox summary, last_message_at
    DESC.
  - ``list_messages(connection_id, raw_sender, limit, before)`` — thread
    for one chat, oldest-first with optional cursor.

Historical rows (pre-2026-06-22) have ``connection_id = NULL`` and do not
surface in the per-connection inbox — documented in the migration comment.
"""
from __future__ import annotations

import json
import logging
import uuid as _uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

logger = logging.getLogger(__name__)

_SCHEMA = "social_wiring"
_TABLE = "conversation_messages"


ORIGENS = ("lead", "julia", "humano", "interno")


class DuplicateMessage(Exception):
    """Raised when a record with the same ``provider_message_id`` already
    exists. Webhook handlers catch this and return 200 OK without further
    processing — the inbound is being delivered a second time by WAHA."""


@dataclass(frozen=True)
class StoredMessage:
    id: UUID
    session_id: str
    direction: str
    body: str
    provider_message_id: str | None
    authorized: bool
    connection_id: UUID | None = None
    # 042_whatsapp_inbox_realtime_schema — realtime-inbox fields. ``chat_id``
    # mirrors ``whatsapp_chats.chat_id``; ``ack``/``acked_at`` are NULL until
    # a ``message.ack`` webhook lands (see ``apply_ack``); ``created_at`` and
    # ``structured_payload`` round-trip the row as written so callers can
    # build the realtime ``MessageDTO`` without a second read.
    chat_id: str | None = None
    ack: int | None = None
    acked_at: str | None = None
    created_at: str | None = None
    structured_payload: dict[str, Any] | None = None
    # Migration 318: who produced the message (lead | julia | humano | interno); None = written before origin stamping.
    origem: str | None = None

    def as_message_dto(self) -> dict[str, Any]:
        """The realtime-bus ``MessageDTO`` shape (contract appendix, W4.4):
        ``{id, provider_message_id, chat_id, direction, body, ack, acked_at,
        created_at, structured_payload}``. Field names/order are the wire
        contract — the FE reducer matches them exactly."""
        return {
            "id": str(self.id),
            "provider_message_id": self.provider_message_id,
            "chat_id": self.chat_id,
            "direction": self.direction,
            "body": self.body,
            "ack": self.ack,
            "acked_at": self.acked_at,
            "created_at": self.created_at,
            "structured_payload": self.structured_payload,
        }


class MessageStore:
    """Per-request collaborator. Constructed from the service-role client
    (the webhook has no JWT context) — RLS policy is service-role open
    for writes, authenticated-read for the operator UI."""

    def __init__(self, *, admin_supabase, org_id: UUID):
        self._admin = admin_supabase
        self._org_id = org_id

    def record(
        self,
        *,
        session_id: str,
        direction: str,
        body: str,
        provider_message_id: str | None = None,
        raw_sender: str | None = None,
        authorized: bool = True,
        structured_payload: dict[str, Any] | None = None,
        connection_id: UUID | None = None,
        created_at: str | None = None,
        chat_id: str | None = None,
        origem: str | None = None,
    ) -> StoredMessage:
        """Insert a row.

        Raises:
            DuplicateMessage: if ``provider_message_id`` already exists in
                the table. Webhook handlers catch this to drop duplicate
                WAHA deliveries (message + message.any for the same id).

        ``connection_id`` tags the message with the WhatsApp connection it
        arrived on. NULL for pre-014 messages or when the webhook fires
        via the legacy global route (no connection context).

        ``chat_id`` (042_whatsapp_inbox_realtime_schema) mirrors
        ``whatsapp_chats.chat_id`` so the thread query is a direct index
        scan. Optional + NULL-safe: pre-040 callers (outbound sends in
        ``whatsapp_intake_service.py`` / the manual-send endpoint) that
        don't pass it simply leave the column NULL, same treatment the
        migration gives historical rows — never backfilled, never guessed.
        """
        if direction not in {"inbound", "outbound"}:
            raise ValueError(f"invalid direction: {direction}")
        if origem is not None and origem not in ORIGENS:
            raise ValueError(f"invalid origem: {origem}")
        payload = {
            "id": str(_uuid.uuid4()),
            "org_id": str(self._org_id),
            "session_id": session_id,
            "raw_sender": raw_sender,
            "direction": direction,
            "provider_message_id": provider_message_id or None,
            "body": body,
            "authorized": authorized,
            "structured_payload": (
                json.dumps(structured_payload, separators=(",", ":"))
                if structured_payload
                else None
            ),
            "connection_id": str(connection_id) if connection_id else None,
        }
        # Explicit created_at preserves the ORIGINAL time for backfilled WAHA
        # history (else the DB default now() would stamp old messages as "now"
        # and wreck thread ordering). Omitted ⇒ DB default now() for live sends.
        if created_at:
            payload["created_at"] = created_at
        # chat_id is only added to the payload when a caller actually passes
        # one — unlike connection_id (a pre-existing column every caller's
        # mock/schema already knows about since migration 014), chat_id is
        # NEW (migration 040). Sending the key unconditionally as NULL broke
        # hand-maintained local SQLite test fixtures elsewhere in this suite
        # that predate that migration and don't have the column yet
        # (whatsapp_connections_router.py's /send path, exercised by
        # test_whatsapp_chat_router.py). Omitting the key when unset is
        # NULL-safe for every real backend (Postgres/MockSupabaseClient/the
        # product's own SQLiteClient) and keeps pre-040 callers working
        # unchanged until they're updated to pass chat_id themselves.
        if chat_id:
            payload["chat_id"] = chat_id
        # `origem` (migration 318) follows the same rule as chat_id: only sent when a caller stamps it, so a caller that predates
        # the column (and a fixture schema without it) keeps working; NULL = "before origin stamping".
        if origem:
            payload["origem"] = origem
        try:
            response = (
                self._admin
                .schema(_SCHEMA)
                .table(_TABLE)
                .insert(payload)
                .execute()
            )
        except Exception as exc:
            if provider_message_id and self._is_duplicate_error(exc, provider_message_id):
                raise DuplicateMessage(provider_message_id) from exc
            raise
        rows = response.data or []
        row = rows[0] if rows else payload
        return self._to_stored_message(row)

    def apply_ack(
        self, *, provider_message_id: str, ack: int, acked_at: str
    ) -> StoredMessage | None:
        """Update ``ack``/``acked_at`` on the row matching ``provider_message_id``.

        Scoped by ``provider_message_id`` alone — NOT ``org_id`` — because
        ``uq_conversation_messages_provider_message_id`` is a table-wide
        UNIQUE constraint (001_social-wiring.sql), so at most one row can
        ever match. This lets the webhook apply an ack without knowing
        which org/connection the original message belongs to (the ack
        event itself carries neither).

        Returns ``None`` when no row has that ``provider_message_id`` yet —
        WAHA can deliver an ack before our insert lands, or for an outbound
        message this store never recorded. Callers MUST treat that as a
        no-op, never an error (see ``whatsapp_router.py``'s ``message.ack``
        handling).
        """
        response = (
            self._admin
            .schema(_SCHEMA)
            .table(_TABLE)
            .update({"ack": ack, "acked_at": acked_at})
            .eq("provider_message_id", provider_message_id)
            .execute()
        )
        rows = response.data or []
        if not rows:
            return None
        return self._to_stored_message(rows[0])

    def redigir_identificacao(self, *, connection_id: UUID, chat_id: str, provider_message_ids: list[str]) -> int:
        """GUARDRAILS B8.4 (data minimisation): once the Julia agent has REGISTERED the lead's identification, the CPF / RG / CNH
        numbers the lead typed are masked (`***`) in the stored INBOUND text of those messages (`identidade_mascara`). Idempotent
        (a masked body is unchanged); returns how many rows were rewritten. Only the listed provider ids of this chat are touched,
        never an outbound row, never another chat."""
        from app.services.identidade_mascara import mascarar_identificadores

        ids = [str(i) for i in provider_message_ids if i]
        if not ids:
            return 0
        rows = (
            self._admin.schema(_SCHEMA).table(_TABLE).select("id, body")
            .eq("org_id", str(self._org_id)).eq("connection_id", str(connection_id)).eq("chat_id", chat_id)
            .eq("direction", "inbound").in_("provider_message_id", ids).execute().data or []
        )
        alterados = 0
        for row in rows:
            corpo = str(row.get("body") or "")
            novo = mascarar_identificadores(corpo)
            if novo != corpo:
                self._admin.schema(_SCHEMA).table(_TABLE).update({"body": novo}).eq("id", str(row["id"])).eq("org_id", str(self._org_id)).execute()
                alterados += 1
        return alterados

    @staticmethod
    def _to_stored_message(row: dict[str, Any]) -> StoredMessage:
        raw_cid = row.get("connection_id")
        sp = row.get("structured_payload")
        if isinstance(sp, str):
            try:
                sp = json.loads(sp)
            except Exception:
                sp = None
        raw_ack = row.get("ack")
        return StoredMessage(
            id=UUID(str(row["id"])),
            session_id=row["session_id"],
            direction=row["direction"],
            body=row["body"],
            provider_message_id=row.get("provider_message_id"),
            authorized=bool(row.get("authorized", False)),
            connection_id=UUID(str(raw_cid)) if raw_cid else None,
            chat_id=row.get("chat_id"),
            ack=int(raw_ack) if raw_ack is not None else None,
            acked_at=row.get("acked_at"),
            created_at=row.get("created_at"),
            structured_payload=sp if isinstance(sp, dict) else None,
            origem=row.get("origem") or None,
        )

    def origem_por_provider_id(self, provider_message_id: str | None) -> str | None:
        """The stored `origem` of the row with this `provider_message_id` (globally unique), or None when there is no such row or it
        predates origin stamping. The DURABLE answer to "is this `fromMe` echo a message SW itself wrote?" -- it survives a Redis
        outage and a restart, unlike the in-flight flag. A read failure RAISES (the caller decides; never a silent None)."""
        if not provider_message_id:
            return None
        rows = (
            self._admin.schema(_SCHEMA).table(_TABLE).select("origem")
            .eq("provider_message_id", provider_message_id).limit(1).execute().data or []
        )
        return (rows[0].get("origem") or None) if rows else None

    def entrada_gravada(self, *, connection_id: UUID, provider_message_id: str) -> StoredMessage | None:
        """The INBOUND row of this message on THIS line, or None. Scoped to the line: a group message has the same provider id on every
        line of the group, and another line's row is not ours. A read failure RAISES."""
        rows = (
            self._admin.schema(_SCHEMA).table(_TABLE).select("*")
            .eq("org_id", str(self._org_id)).eq("connection_id", str(connection_id)).eq("direction", "inbound")
            .eq("provider_message_id", provider_message_id).limit(1).execute().data or []
        )
        return self._to_stored_message(rows[0]) if rows else None

    def registrar_interno_enviado(
        self,
        *,
        connection_id: UUID,
        chat_id: str,
        body: str,
        provider_message_id: str | None,
        structured_payload: dict[str, Any] | None = None,
    ) -> StoredMessage | None:
        """Pre-write the outbound row of a SYSTEM-sent internal (staff) message, `origem='interno'`, keyed by the provider id WAHA
        returned from the send. WAHA's `fromMe` echo of that same send then trips UNIQUE(provider_message_id) and is dropped as a
        duplicate -- and `_apply_human_takeover` skips an `interno` row -- so a report/alert to a colleague is never mistaken for a
        person typing on Julia's line. Replaces the 1-hour Redis "own id" key.

        Also folds the send into the staff chat (`whatsapp_chats.categoria='equipe'`) so the thread shows it and the chat is never
        offered to Julia. Returns the stored row, or None when `provider_message_id` is empty (nothing to dedup on -- the echo cannot
        be matched, so nothing is written and the caller logs it). If the echo already won the race (its row exists with another
        origem) the row is PROMOTED to `interno` and returned. Raises only on a store failure other than a duplicate."""
        if not provider_message_id:
            logger.error("julia: internal send has no provider message id -- not recorded (its echo cannot be deduplicated)")
            return None
        try:
            stored = self.record(
                session_id=chat_id, raw_sender=chat_id, direction="outbound", body=body,
                provider_message_id=provider_message_id, authorized=True, structured_payload=structured_payload,
                connection_id=connection_id, chat_id=chat_id, origem="interno",
            )
        except DuplicateMessage:
            rows = (
                self._admin.schema(_SCHEMA).table(_TABLE).update({"origem": "interno"})
                .eq("provider_message_id", provider_message_id).execute().data or []
            )
            if not rows:
                return None
            stored = self._to_stored_message(rows[0])
        try:
            from app.services.whatsapp_chat_store import WhatsAppChatStore  # local: chat store imports nothing from here

            WhatsAppChatStore(admin_supabase=self._admin, org_id=self._org_id).record_message(
                connection_id=connection_id, chat_id=chat_id, direction="outbound", body=body,
                created_at=stored.created_at or datetime.now(timezone.utc).isoformat(), categoria="equipe",
            )
        except Exception as exc:
            logger.error("julia: staff chat row update failed conn=%s (%s)", connection_id, type(exc).__name__)
        return stored

    def _is_duplicate_error(self, exc: Exception, provider_message_id: str) -> bool:
        """Best-effort duplicate detection across backends.

        SQLite raises ``sqlite3.IntegrityError`` with ``UNIQUE constraint
        failed: conversation_messages.provider_message_id`` in the
        message. Postgres/PostgREST surfaces it as a structured error
        with code ``23505``. We sniff the message first (cheap) and
        fall back to a SELECT existence check (durable).
        """
        msg = str(exc).lower()
        if "unique" in msg and "provider_message_id" in msg:
            return True
        if "23505" in msg or "duplicate key" in msg:
            return True
        try:
            existing = (
                self._admin
                .schema(_SCHEMA)
                .table(_TABLE)
                .select("id")
                .eq("provider_message_id", provider_message_id)
                .limit(1)
                .execute()
            )
            return bool(existing.data)
        except Exception:
            return False

    def list_for_session(self, *, session_id: str, limit: int = 50) -> list[dict[str, Any]]:
        """Return recent messages for a session, oldest first. Used by
        the chatbot's history-load when Redis memory is cold (e.g. after
        a Redis restart) — falls back to the durable audit log."""
        response = (
            self._admin
            .schema(_SCHEMA)
            .table(_TABLE)
            .select("*")
            .eq("session_id", session_id)
            .order("created_at", desc=False)
            .limit(limit)
            .execute()
        )
        return list(response.data or [])

    # ── Per-connection chat inbox queries (014_whatsapp_chat_per_connection) ──

    def list_chats(self, *, connection_id: UUID) -> list[dict[str, Any]]:
        """Return chat-inbox summaries for one connection, ordered by
        last_message_at DESC.

        Each row groups all messages from the same ``raw_sender`` within
        this connection.  The summary shape mirrors the contract:

            {
                chat_id:          str          (= raw_sender JID)
                contact:          str          (display name best-effort)
                last_message:     str
                last_message_at:  str          (ISO 8601 UTC)
                last_direction:   "inbound"|"outbound"
                unread:           int          (inbound after last outbound)
            }

        Fetches the raw rows and aggregates in Python — keeps the query
        simple (no window functions required) for the modest message
        counts expected per connection per operator.

        ``contact`` is the phone digits extracted from the JID (e.g.
        ``55119...`` from ``55119...@c.us``) until a WAHA pushname
        surface is added.  Never null — falls back to the raw JID.
        """
        response = (
            self._admin
            .schema(_SCHEMA)
            .table(_TABLE)
            .select(
                "id, raw_sender, direction, body, created_at, "
                "provider_message_id, structured_payload"
            )
            .eq("connection_id", str(connection_id))
            .eq("org_id", str(self._org_id))
            .order("created_at", desc=False)
            .execute()
        )
        rows = list(response.data or [])

        # Group by raw_sender, building summary per contact.
        # We iterate once: the last row per sender is always up-to-date
        # because we ordered ASC (latest = last encountered).
        by_sender: dict[str, dict[str, Any]] = {}
        # Track last outbound per sender to compute unread count.
        last_outbound_at: dict[str, str | None] = {}

        for row in rows:
            sender = row.get("raw_sender") or ""
            if not sender:
                continue
            direction = row.get("direction", "inbound")
            created_at = row.get("created_at") or ""

            if sender not in by_sender:
                by_sender[sender] = {}
                last_outbound_at[sender] = None

            by_sender[sender] = {
                "last_message": row.get("body") or "",
                "last_message_at": created_at,
                "last_direction": direction,
            }
            if direction == "outbound":
                last_outbound_at[sender] = created_at

        # Compute unread: count inbound messages newer than last outbound.
        unread_counts: dict[str, int] = {s: 0 for s in by_sender}
        for row in rows:
            sender = row.get("raw_sender") or ""
            if not sender or sender not in by_sender:
                continue
            if row.get("direction") != "inbound":
                continue
            last_out = last_outbound_at.get(sender)
            if last_out is None or row.get("created_at", "") > last_out:
                unread_counts[sender] = unread_counts.get(sender, 0) + 1

        summaries = []
        for sender, data in by_sender.items():
            # Best-effort display name: strip JID suffix to get phone digits.
            contact = (
                sender
                .replace("@c.us", "")
                .replace("@s.whatsapp.net", "")
                .replace("@lid", "")
            ) or sender
            summaries.append({
                "chat_id": sender,
                "contact": contact,
                "last_message": data["last_message"],
                "last_message_at": data["last_message_at"],
                "last_direction": data["last_direction"],
                "unread": unread_counts.get(sender, 0),
            })

        # Sort by last_message_at DESC (ISO strings compare correctly).
        summaries.sort(key=lambda s: s["last_message_at"], reverse=True)
        return summaries

    def list_messages(
        self,
        *,
        connection_id: UUID,
        raw_sender: str,
        limit: int = 50,
        before: str | None = None,
    ) -> list[dict[str, Any]]:
        """Return messages for one chat thread, oldest-first.

        Filters by ``connection_id`` + ``raw_sender`` + ``org_id``.
        ``before`` is an ISO timestamp cursor — when set, only messages
        with ``created_at < before`` are returned (page-backwards).
        Returned rows carry: id, chat_id (= raw_sender), direction, body,
        created_at, provider_message_id, structured_payload.
        """
        q = (
            self._admin
            .schema(_SCHEMA)
            .table(_TABLE)
            .select(
                "id, raw_sender, direction, body, created_at, "
                "provider_message_id, structured_payload"
            )
            .eq("connection_id", str(connection_id))
            .eq("raw_sender", raw_sender)
            .eq("org_id", str(self._org_id))
        )
        if before:
            q = q.lt("created_at", before)

        response = (
            q
            .order("created_at", desc=False)
            .limit(limit)
            .execute()
        )
        rows = list(response.data or [])

        # Normalize to the contract shape.
        result = []
        for row in rows:
            sp = row.get("structured_payload")
            if isinstance(sp, str):
                try:
                    sp = json.loads(sp)
                except Exception:
                    sp = None
            result.append({
                "id": row.get("id"),
                "chat_id": row.get("raw_sender"),
                "direction": row.get("direction"),
                "body": row.get("body") or "",
                "created_at": row.get("created_at"),
                "provider_message_id": row.get("provider_message_id"),
                "structured_payload": sp,
            })
        return result


__all__ = ["DuplicateMessage", "MessageStore", "StoredMessage"]
