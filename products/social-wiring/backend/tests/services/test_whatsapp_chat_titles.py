"""Chat title = the person's name, else the phone; never an id (JID / LID digits). Groups keep their subject."""
from __future__ import annotations

import sqlite3
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.services.whatsapp_chat_store import (
    SEM_NUMERO, ChatSummary, WhatsAppChatStore, display_title, is_unresolved_title,
)
from app.sqlite_client import SQLiteClient

ORG = UUID("00000000-0000-4000-8000-000000000a01")
CONN = UUID("00000000-0000-4000-8000-000000000a02")
PHONE_JID = "5511999998888@s.whatsapp.net"
LID = "98765432109876@lid"
GROUP = "120363000000000000@g.us"


@pytest.fixture
def db(tmp_path: Path) -> SQLiteClient:
    p = tmp_path / "t.sqlite3"
    with sqlite3.connect(p) as c:
        c.executescript("""
        CREATE TABLE conversation_messages (id TEXT PRIMARY KEY, org_id TEXT, connection_id TEXT, chat_id TEXT,
            ack INTEGER, acked_at TEXT, direction TEXT, body TEXT, created_at TEXT, raw_sender TEXT);
        CREATE TABLE whatsapp_chats (id TEXT, connection_id TEXT NOT NULL, chat_id TEXT NOT NULL, org_id TEXT NOT NULL,
            title TEXT, last_message_at TEXT, last_message_preview TEXT, last_direction TEXT,
            unread_count INTEGER NOT NULL DEFAULT 0, last_read_at TEXT, last_read_message_id TEXT,
            archived INTEGER NOT NULL DEFAULT 0, pinned INTEGER NOT NULL DEFAULT 0, agente_pausado INTEGER NOT NULL DEFAULT 0,
            synced_through TEXT, categoria TEXT, created_at TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now')), PRIMARY KEY (connection_id, chat_id));
        """)
    return SQLiteClient(p)


def _rec(store, chat_id, title=None, at="2026-11-28T10:00:00+00:00"):
    return store.record_message(connection_id=CONN, chat_id=chat_id, direction="inbound", body="oi",
                                created_at=at, title=title)


def test_new_chat_without_pushname_gets_the_phone_not_digits(db):
    assert _rec(WhatsAppChatStore(admin_supabase=db, org_id=ORG), PHONE_JID).title == "+5511999998888"


def test_new_lid_chat_never_shows_lid_digits(db):
    assert _rec(WhatsAppChatStore(admin_supabase=db, org_id=ORG), LID).title == SEM_NUMERO


def test_pushname_arriving_later_replaces_the_phone_fallback(db):
    store = WhatsAppChatStore(admin_supabase=db, org_id=ORG)
    _rec(store, PHONE_JID)
    assert _rec(store, PHONE_JID, title="Ana Souza", at="2026-11-28T10:01:00+00:00").title == "Ana Souza"


def test_legacy_digit_title_is_filled_by_a_pushname(db):
    db.table("whatsapp_chats").insert({"connection_id": str(CONN), "chat_id": PHONE_JID, "org_id": str(ORG),
                                       "title": "5511999998888"}).execute()
    assert _rec(WhatsAppChatStore(admin_supabase=db, org_id=ORG), PHONE_JID, title="Ana").title == "Ana"


def test_real_name_is_never_overwritten(db):
    store = WhatsAppChatStore(admin_supabase=db, org_id=ORG)
    _rec(store, PHONE_JID, title="Ana")
    assert _rec(store, PHONE_JID, title="Outro Nome", at="2026-11-28T10:05:00+00:00").title == "Ana"
    assert _rec(store, PHONE_JID, title=None, at="2026-11-28T10:06:00+00:00").title == "Ana"
    assert store.fill_title(connection_id=CONN, chat_id=PHONE_JID, name="Bia", phone="5511999998888") is False


def test_fill_title_resolves_lid_chat_to_phone_then_name(db):
    store = WhatsAppChatStore(admin_supabase=db, org_id=ORG)
    _rec(store, LID)
    assert store.fill_title(connection_id=CONN, chat_id=LID, name=None, phone="5511977776666") is True
    assert store.get_chat(connection_id=CONN, chat_id=LID).title == "+5511977776666"
    assert store.fill_title(connection_id=CONN, chat_id=LID, name="Carlos", phone="5511977776666") is True
    assert store.get_chat(connection_id=CONN, chat_id=LID).title == "Carlos"
    assert store.fill_title(connection_id=CONN, chat_id=LID, name="Carlos", phone="5511977776666") is False


def test_digits_pushname_is_not_a_name(db):
    assert _rec(WhatsAppChatStore(admin_supabase=db, org_id=ORG), PHONE_JID, title="5511999998888").title == "+5511999998888"


def test_group_keeps_its_subject_and_is_not_touched(db):
    store = WhatsAppChatStore(admin_supabase=db, org_id=ORG)
    assert _rec(store, GROUP, title="Corretores SP").title == "Corretores SP"
    assert store.fill_title(connection_id=CONN, chat_id=GROUP, name="X", phone="1") is False
    assert is_unresolved_title(GROUP, "120363000000000000") is False


def test_summary_never_renders_a_stored_lid_title():
    assert ChatSummary.from_row({"chat_id": LID, "title": "98765432109876"}).title == SEM_NUMERO
    assert display_title(PHONE_JID, "5511999998888") == "+5511999998888"
    assert display_title(PHONE_JID, "Ana") == "Ana"


def test_conversas_item_shows_name_else_phone_never_an_id():
    from app.services.julia_conversas_service import _nome_exibido

    c = {"chat_id": LID, "nome": "98765432109876", "telefone_e164": "+5511977776666"}
    assert _nome_exibido(c, {"title": "Carlos"}) == "Carlos"
    assert _nome_exibido(c, {"title": SEM_NUMERO}) == "+5511977776666"
    assert _nome_exibido({**c, "nome": "Ana"}, {"title": "Carlos"}) == "Ana"


@pytest.mark.asyncio
async def test_register_contact_bg_settles_the_chat_title():
    from app.routers import whatsapp_router as wr

    calls = []

    class _Store:
        def fill_title(self, **kw): calls.append(kw)

    class _Contacts:
        def upsert_whatsapp_contact(self, **kw): pass

    async def _ident(waha, sender):
        return SimpleNamespace(phone="5511977776666", name=None, lids=["1@lid"], jid="5511977776666@c.us")

    cid = uuid4()
    await wr._register_contact_bg(base_url="http://waha.invalid", api_key="k", session="s", sender="1@lid",
                                  push_name="Ana", org_id=str(uuid4()), connection_id=cid, chat_id="1@lid",
                                  resolver=_ident, chat_store=_Store(), contacts=_Contacts())
    assert calls == [{"connection_id": cid, "chat_id": "1@lid", "name": "Ana", "phone": "5511977776666"}]
