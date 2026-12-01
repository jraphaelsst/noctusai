"""Materialized per-conversation state for the WhatsApp inbox.

WHY THIS EXISTS
---------------
``MessageStore.list_chats`` derives the inbox by SELECTing **every** message
row for a connection and grouping them in Python (``message_store.py:183``).
That is O(all messages) per page-load and gets slower every day the product is
used. It also cannot express read-state at all: its ``unread`` is the heuristic
"inbound messages newer than my last outbound", which is not what unread means
and which the WAHA-merge path discarded entirely (hardcoded ``0``).

This store replaces that with one row per conversation in
``social_wiring.whatsapp_chats`` (migration 040), so the chat list is a single
indexed read over ``(connection_id, archived, last_message_at DESC)`` — the
index exists precisely for this query — and read-state is a real cursor.

WRITE PATH vs READ PATH
-----------------------
- Ingest (webhook / backfill) calls :meth:`record_message` on every persisted
  message. That keeps ``last_message_*`` current and recounts unread.
- The read endpoints call :meth:`list_chats` / :meth:`get_chat`, which touch
  **only** this table — WAHA is never on the read path.
- :meth:`mark_read` advances the cursor and zeroes the counter.

UNREAD IS RECOUNTED, NOT INCREMENTED
------------------------------------
``record_message`` recomputes unread with a single indexed COUNT scoped to one
chat rather than doing read-modify-write on a counter. An increment would race
whenever WAHA delivers two messages for the same chat concurrently (it does —
``message`` and ``message.any`` fire for the same send), and the lost update
would be silent and permanent. A scoped COUNT over
``(connection_id, chat_id, created_at DESC)`` is cheap, and it is *derived*, so
it self-heals: a dropped webhook cannot leave the badge permanently wrong.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID

logger = logging.getLogger(__name__)

_SCHEMA = "social_wiring"
_CHATS = "whatsapp_chats"
_MESSAGES = "conversation_messages"

#: Preview text is truncated at write time so the list endpoint never has to
#: ship (or trim) a full message body per row.
_PREVIEW_MAX = 140


CATEGORIAS = ("lead", "equipe")


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _preview(body: str | None, *, has_media: bool = False) -> str:
    text = (body or "").strip()
    if not text:
        return "[mídia]" if has_media else ""
    if len(text) <= _PREVIEW_MAX:
        return text
    return text[: _PREVIEW_MAX - 1].rstrip() + "…"


@dataclass(frozen=True)
class ChatSummary:
    """One conversation, as the inbox renders it.

    Field names are the wire contract — they match ``ChatDTO`` in the
    initiative's contract appendix exactly. Renaming here is a contract bump.
    """

    chat_id: str
    title: str
    last_message_at: str | None
    last_message_preview: str
    last_direction: str | None
    unread_count: int
    last_read_at: str | None
    archived: bool
    pinned: bool
    # Julia (julia contract 11.4): True while a human has taken the chat over.
    agente_pausado: bool = False

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> ChatSummary:
        chat_id = row.get("chat_id") or ""
        return cls(
            chat_id=chat_id,
            # Never null: fall back to the phone digits, then the raw JID, so
            # the UI never has to render a blank thread header.
            title=display_title(chat_id, row.get("title")),
            last_message_at=row.get("last_message_at"),
            last_message_preview=row.get("last_message_preview") or "",
            last_direction=row.get("last_direction"),
            unread_count=int(row.get("unread_count") or 0),
            last_read_at=row.get("last_read_at"),
            archived=bool(row.get("archived")),
            pinned=bool(row.get("pinned")),
            agente_pausado=bool(row.get("agente_pausado")),
        )

    def as_dict(self) -> dict[str, Any]:
        return {
            "chat_id": self.chat_id,
            "title": self.title,
            "last_message_at": self.last_message_at,
            "last_message_preview": self.last_message_preview,
            "last_direction": self.last_direction,
            "unread_count": self.unread_count,
            "last_read_at": self.last_read_at,
            "archived": self.archived,
            "pinned": self.pinned,
            "agente_pausado": self.agente_pausado,
        }


def _display_from_jid(jid: str) -> str:
    """``5511999999999@c.us`` → ``5511999999999``. Never returns empty for a
    non-empty JID — a blank contact label is worse than a raw one."""
    return (
        jid.replace("@c.us", "")
        .replace("@s.whatsapp.net", "")
        .replace("@lid", "")
        .replace("@g.us", "")
    ) or jid


_PERSON_SUFFIXES = ("@c.us", "@s.whatsapp.net", "@lid")
_PHONE_SUFFIXES = ("@c.us", "@s.whatsapp.net")
#: What a 1:1 chat with an unknown-number LID shows until a name or phone resolves. Never the LID digits.
SEM_NUMERO = "Contato sem número"


def is_person_chat(chat_id: str) -> bool:
    """A 1:1 chat (phone JID or LID). Groups / broadcast / newsletter keep their own subject."""
    return (chat_id or "").strip().lower().endswith(_PERSON_SUFFIXES)


def phone_fallback_title(chat_id: str) -> str | None:
    """``5511999999999@s.whatsapp.net`` -> ``+5511999999999``; None for an @lid (its digits are not a phone)."""
    raw = (chat_id or "").strip().lower()
    for suffix in _PHONE_SUFFIXES:
        if raw.endswith(suffix):
            digits = raw[: -len(suffix)].lstrip("+")
            return f"+{digits}" if digits.isdigit() else None
    return None


def _looks_like_id(value: str | None) -> bool:
    """Empty, or nothing but digits (optionally ``+``-prefixed): an id / bare phone, never a person's name."""
    text = (value or "").strip()
    return not text or text.lstrip("+").isdigit() or text == SEM_NUMERO


def is_unresolved_title(chat_id: str, title: str | None) -> bool:
    """True when a 1:1 chat's title is still a placeholder (null, the JID, bare digits or ``+digits``)
    that a real name — or at least the phone — may replace. A real name is never unresolved."""
    return is_person_chat(chat_id) and (_looks_like_id(title) or (title or "").strip() == chat_id)


def display_title(chat_id: str, title: str | None) -> str:
    """The title the inbox shows. Never a LID / JID for a person chat: name, else ``+phone``, else a plain label."""
    if is_person_chat(chat_id):
        text = (title or "").strip()
        local = chat_id.strip().lower().split("@", 1)[0].lstrip("+")
        # hidden: empty, the JID, or the chat's own id digits (a phone resolved from elsewhere is a valid title)
        if text and text != chat_id and text.lstrip("+") != local and text != SEM_NUMERO:
            return text
        return phone_fallback_title(chat_id) or SEM_NUMERO
    return title or _display_from_jid(chat_id)


class WhatsAppChatStore:
    """Per-request collaborator over ``social_wiring.whatsapp_chats``.

    Constructed from the **service-role** client: the webhook has no JWT
    context, and migration 040's RLS is authenticated-read / service-role-write
    exactly like every other table in this schema.
    """

    def __init__(self, *, admin_supabase, org_id: UUID):
        self._admin = admin_supabase
        self._org_id = org_id

    # ── read path (used by the chat endpoints) ─────────────────────────────

    def list_chats(
        self,
        *,
        connection_id: UUID,
        limit: int = 30,
        before: str | None = None,
        archived: bool | None = False,
    ) -> list[ChatSummary]:
        """Keyset-paginated inbox for one connection, newest first.

        ``before`` is the ``last_message_at`` of the last row the caller
        already has — keyset rather than OFFSET so paging stays O(limit) as
        history grows, and so a message arriving mid-scroll cannot shift the
        window and duplicate a row.

        ``archived=None`` returns both archived and active chats.
        """
        query = (
            self._admin.schema(_SCHEMA)
            .table(_CHATS)
            .select(
                "chat_id, title, last_message_at, last_message_preview, "
                "last_direction, unread_count, last_read_at, archived, pinned, agente_pausado"
            )
            .eq("connection_id", str(connection_id))
            .eq("org_id", str(self._org_id))
        )
        if archived is not None:
            query = query.eq("archived", archived)
        if before:
            query = query.lt("last_message_at", before)

        response = (
            query.order("last_message_at", desc=True)
            .limit(max(1, min(limit, 200)))
            .execute()
        )
        return [ChatSummary.from_row(row) for row in (response.data or [])]

    def list_group_chats(self, *, connection_id: UUID, limit: int = 200) -> list[dict[str, str]]:
        """The connection's GROUP conversations (`@g.us`), newest first, as ``{chat_id, title}`` -- the groups the
        line has stored messages from (a picker source; WAHA is never on this read path either)."""
        response = (
            self._admin.schema(_SCHEMA)
            .table(_CHATS)
            .select("chat_id, title, last_message_at")
            .eq("connection_id", str(connection_id))
            .eq("org_id", str(self._org_id))
            .like("chat_id", "%@g.us")
            .order("last_message_at", desc=True)
            .limit(max(1, min(limit, 500)))
            .execute()
        )
        return [
            {"chat_id": row["chat_id"], "title": display_title(row["chat_id"], row.get("title"))}
            for row in (response.data or [])
            if str(row.get("chat_id") or "").endswith("@g.us")
        ]

    def get_chat(self, *, connection_id: UUID, chat_id: str) -> ChatSummary | None:
        response = (
            self._admin.schema(_SCHEMA)
            .table(_CHATS)
            .select(
                "chat_id, title, last_message_at, last_message_preview, "
                "last_direction, unread_count, last_read_at, archived, pinned, agente_pausado"
            )
            .eq("connection_id", str(connection_id))
            .eq("org_id", str(self._org_id))
            .eq("chat_id", chat_id)
            .limit(1)
            .execute()
        )
        rows = response.data or []
        return ChatSummary.from_row(rows[0]) if rows else None

    # ── write path (used by ingest + backfill) ─────────────────────────────

    def record_message(
        self,
        *,
        connection_id: UUID,
        chat_id: str,
        direction: str,
        body: str | None,
        created_at: str,
        title: str | None = None,
        has_media: bool = False,
        categoria: str | None = None,
    ) -> ChatSummary:
        """Fold one persisted message into its conversation row.

        Idempotent by construction: every field written is derived from the
        message plus a recount, never from the row's previous value, so
        replaying the same webhook converges instead of drifting.

        ``last_message_*`` is only advanced when ``created_at`` is at least as
        new as what is stored — a backfill walking history backwards must not
        rewrite the header with an old message.
        """
        if not chat_id:
            raise ValueError("chat_id is required to record a chat message")

        existing = self.get_chat(connection_id=connection_id, chat_id=chat_id)
        is_newer = (
            existing is None
            or not existing.last_message_at
            or created_at >= existing.last_message_at
        )

        row: dict[str, Any] = {
            "connection_id": str(connection_id),
            "org_id": str(self._org_id),
            "chat_id": chat_id,
            "updated_at": _utc_now_iso(),
        }
        if is_newer:
            row["last_message_at"] = created_at
            row["last_message_preview"] = _preview(body, has_media=has_media)
            row["last_direction"] = direction
        # Only ever fill a title in; never overwrite a resolved contact name
        # with a worse one (a later webhook may carry no pushName at all).
        # `categoria` (migration 318) is only ever SET by a caller that decided it (staff -> 'equipe'); a plain message never resets
        # it, and the DB DEFAULT ('lead') covers a new chat.
        if categoria:
            if categoria not in CATEGORIAS:
                raise ValueError(f"invalid categoria: {categoria}")
            row["categoria"] = categoria
        if is_person_chat(chat_id):
            name = None if _looks_like_id(title) else (title or "").strip()
            if name and (existing is None or is_unresolved_title(chat_id, existing.title)):
                row["title"] = name
            elif existing is None or is_unresolved_title(chat_id, existing.title):
                # no name known: the phone (a placeholder a later name replaces); an @lid has no phone -> NULL
                row["title"] = phone_fallback_title(chat_id)
        elif title and (existing is None or not existing.title or existing.title == chat_id):
            row["title"] = title
        elif existing is None:
            row["title"] = _display_from_jid(chat_id)

        self._admin.schema(_SCHEMA).table(_CHATS).upsert(
            row, on_conflict="connection_id,chat_id"
        ).execute()

        # Recount rather than increment — see the module docstring.
        unread = self._recount_unread(
            connection_id=connection_id,
            chat_id=chat_id,
            last_read_at=(existing.last_read_at if existing else None),
        )
        self._admin.schema(_SCHEMA).table(_CHATS).update(
            {"unread_count": unread}
        ).eq("connection_id", str(connection_id)).eq("chat_id", chat_id).execute()

        refreshed = self.get_chat(connection_id=connection_id, chat_id=chat_id)
        if refreshed is None:  # pragma: no cover — upsert just wrote this row
            raise RuntimeError(
                f"whatsapp_chats row vanished immediately after upsert "
                f"(connection={connection_id}, chat={chat_id})"
            )
        return refreshed

    def fill_title(
        self, *, connection_id: UUID, chat_id: str, name: str | None = None, phone: str | None = None
    ) -> bool:
        """Resolve a still-unresolved 1:1 title from an identity looked up OFF the read path (the webhook's
        background contact registration): the person's name, else ``+phone``. Never overwrites a real name, never
        touches a group. Idempotent. Returns whether the row was written."""
        if not is_person_chat(chat_id):
            return False
        existing = self.get_chat(connection_id=connection_id, chat_id=chat_id)
        if existing is None:
            return False
        stored = existing.title
        if not is_unresolved_title(chat_id, stored):
            return False
        digits = "".join(c for c in (phone or "") if c.isdigit())
        candidate = (name or "").strip()
        if _looks_like_id(candidate):
            candidate = f"+{digits}" if digits else ""
        if not candidate or candidate == (stored or ""):
            return False
        self._admin.schema(_SCHEMA).table(_CHATS).update(
            {"title": candidate, "updated_at": _utc_now_iso()}
        ).eq("connection_id", str(connection_id)).eq("org_id", str(self._org_id)).eq("chat_id", chat_id).execute()
        return True

    def redigir_preview(self, *, connection_id: UUID, chat_id: str, textos: list[str]) -> bool:
        """GUARDRAILS B8.4: the chat's ``last_message_preview`` is a stored copy of the last message's text. When it is the
        preview of one of ``textos`` (the raw inbound texts of the turn just served) it is rewritten from the MASKED text
        (identity numbers -> ``***``, `identidade_mascara`); a preview that has moved on to another message is left alone,
        and so is every other chat. Idempotent (a masked preview no longer equals the preview of the raw text). Returns
        whether the row was rewritten."""
        from app.services.identidade_mascara import mascarar_identificadores

        chat = self.get_chat(connection_id=connection_id, chat_id=chat_id)
        if chat is None or not chat.last_message_preview:
            return False
        for texto in textos:
            mascarado = mascarar_identificadores(texto)
            if mascarado != texto and chat.last_message_preview == _preview(texto):
                self._admin.schema(_SCHEMA).table(_CHATS).update(
                    {"last_message_preview": _preview(mascarado), "updated_at": _utc_now_iso()}
                ).eq("connection_id", str(connection_id)).eq("org_id", str(self._org_id)).eq("chat_id", chat_id).execute()
                return True
        return False

    def mark_read(
        self,
        *,
        connection_id: UUID,
        chat_id: str,
        up_to_message_id: str | None = None,
        read_at: str | None = None,
    ) -> ChatSummary:
        """Advance the read cursor and zero the badge.

        Deliberately sets ``unread_count`` to 0 directly rather than
        recounting: the cursor moves to *now*, so a recount would return 0
        anyway, and doing it in one write keeps the endpoint fast enough to
        clear the badge optimistically.
        """
        stamp = read_at or _utc_now_iso()
        update: dict[str, Any] = {
            "last_read_at": stamp,
            "unread_count": 0,
            "updated_at": _utc_now_iso(),
        }
        if up_to_message_id:
            update["last_read_message_id"] = up_to_message_id

        self._admin.schema(_SCHEMA).table(_CHATS).update(update).eq(
            "connection_id", str(connection_id)
        ).eq("org_id", str(self._org_id)).eq("chat_id", chat_id).execute()

        refreshed = self.get_chat(connection_id=connection_id, chat_id=chat_id)
        if refreshed is None:
            raise ValueError(
                f"cannot mark unknown chat as read "
                f"(connection={connection_id}, chat={chat_id})"
            )
        return refreshed

    def set_synced_through(
        self, *, connection_id: UUID, chat_id: str, synced_through: str
    ) -> None:
        """Backfill watermark — how far back history has been pulled for this
        chat. The backfill job reads it to know where to resume, so a restart
        never re-walks history it already has."""
        self._admin.schema(_SCHEMA).table(_CHATS).update(
            {"synced_through": synced_through, "updated_at": _utc_now_iso()}
        ).eq("connection_id", str(connection_id)).eq("org_id", str(self._org_id)).eq(
            "chat_id", chat_id
        ).execute()

    def set_archived(
        self, *, connection_id: UUID, chat_id: str, archived: bool
    ) -> None:
        self._admin.schema(_SCHEMA).table(_CHATS).update(
            {"archived": archived, "updated_at": _utc_now_iso()}
        ).eq("connection_id", str(connection_id)).eq("org_id", str(self._org_id)).eq(
            "chat_id", chat_id
        ).execute()

    # ── Julia (lead agent) state — migration 258 ──────────────────────
    # Kept OUT of ChatSummary / the list SELECTs on purpose: those carry the
    # inbox wire contract and run against fixtures that predate the columns.

    def get_agente_state(self, *, connection_id: UUID, chat_id: str) -> dict[str, Any] | None:
        """``{"agente_pausado", "agente_conversation_id", "agente_thread_id", "agente_estado", "created_at"}`` of
        the chat row, or ``None`` when SW has no row for it. julia-v2: ``agente_thread_id`` / ``agente_estado`` /
        ``agente_pausado`` are a DISPLAY MIRROR of agents' participant state (written only from agents' answers);
        none of them is a gate -- agents decides on every turn."""
        response = (
            self._admin.schema(_SCHEMA)
            .table(_CHATS)
            .select("chat_id, created_at, agente_pausado, agente_conversation_id, agente_thread_id, agente_estado, categoria")
            .eq("connection_id", str(connection_id))
            .eq("org_id", str(self._org_id))
            .eq("chat_id", chat_id)
            .limit(1)
            .execute()
        )
        rows = response.data or []
        if not rows:
            return None
        row = rows[0]
        return {
            "agente_pausado": bool(row.get("agente_pausado")),
            "agente_conversation_id": row.get("agente_conversation_id"),
            "agente_thread_id": row.get("agente_thread_id"),
            "agente_estado": row.get("agente_estado"),
            "created_at": row.get("created_at"),
            "categoria": row.get("categoria") or "lead",
        }

    def set_agente_pausado(self, *, connection_id: UUID, chat_id: str, pausado: bool) -> bool:
        """Flip the per-chat pause. ``False`` when the chat row does not exist."""
        response = (
            self._admin.schema(_SCHEMA)
            .table(_CHATS)
            .update({"agente_pausado": pausado, "updated_at": _utc_now_iso()})
            .eq("connection_id", str(connection_id))
            .eq("org_id", str(self._org_id))
            .eq("chat_id", chat_id)
            .execute()
        )
        return bool(response.data)

    def set_agente_espelho(
        self, *, connection_id: UUID, chat_id: str, thread_id: Optional[str] = None, estado: Optional[str] = None,
    ) -> bool:
        """Write the julia-v2 MIRROR of agents' answer: the shared thread id (also the "disclosure already sent"
        marker, so ``agente_conversation_id`` follows it) and the participant state (``agente_pausado`` is
        ``estado == 'pausado'``). ``False`` when the chat row does not exist. Display only -- never a gate."""
        patch: dict[str, Any] = {"updated_at": _utc_now_iso()}
        if thread_id:
            patch["agente_thread_id"] = thread_id
            patch["agente_conversation_id"] = thread_id
        if estado:
            patch["agente_estado"] = estado
            patch["agente_estado_em"] = _utc_now_iso()
            patch["agente_pausado"] = estado == "pausado"
        response = (
            self._admin.schema(_SCHEMA).table(_CHATS).update(patch)
            .eq("connection_id", str(connection_id)).eq("org_id", str(self._org_id)).eq("chat_id", chat_id)
            .execute()
        )
        return bool(response.data)

    def set_agente_conversation(
        self, *, connection_id: UUID, chat_id: str, conversation_id: str
    ) -> None:
        self._admin.schema(_SCHEMA).table(_CHATS).update(
            {"agente_conversation_id": conversation_id, "updated_at": _utc_now_iso()}
        ).eq("connection_id", str(connection_id)).eq("org_id", str(self._org_id)).eq(
            "chat_id", chat_id
        ).execute()

    def delete_chat(self, *, connection_id: UUID, chat_id: str) -> None:
        """Drop the inbox row (deletion on request, contract 10.1 M5)."""
        self._admin.schema(_SCHEMA).table(_CHATS).delete().eq(
            "connection_id", str(connection_id)
        ).eq("org_id", str(self._org_id)).eq("chat_id", chat_id).execute()

    # ── internals ─────────────────────────────────────────────────────────

    def _recount_unread(
        self,
        *,
        connection_id: UUID,
        chat_id: str,
        last_read_at: str | None,
    ) -> int:
        """Count inbound messages newer than the read cursor.

        Rides ``idx_sw_conv_msgs_connection_chat_id (connection_id, chat_id,
        created_at DESC)`` from migration 040, so this is an index range scan
        over one conversation — not a table scan.
        """
        query = (
            self._admin.schema(_SCHEMA)
            .table(_MESSAGES)
            .select("id", count="exact")
            .eq("connection_id", str(connection_id))
            .eq("org_id", str(self._org_id))
            .eq("chat_id", chat_id)
            .eq("direction", "inbound")
        )
        if last_read_at:
            query = query.gt("created_at", last_read_at)

        response = query.execute()
        # Supabase returns the exact count out-of-band; fall back to the row
        # length only when the driver did not supply it. Never guess a number.
        count = getattr(response, "count", None)
        if count is None:
            count = len(response.data or [])
        return int(count)
