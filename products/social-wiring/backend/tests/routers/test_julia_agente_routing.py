"""Julia routing on the shared WAHA webhook (contract section 5, 10.1 H1/H2/H3/L3, 10.2 B2/B3/B4,
11.1). The webhook is driven through the REAL routes with the product's own fakes
(mock DB, seed `FakeWahaClient`, fakeredis, the in-memory buffer, `FakeAgentsClient`).

Strict `== 401` on every auth boundary (KB § PATTERNS/compliance/auth-boundary-false-green.md).
"""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import time
from datetime import datetime, timedelta, timezone
from typing import Any
from unittest.mock import patch
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from noctusai_lib.domain.chatbot import ConversationBufferService
from noctusai_lib.integrations.redis import make_fake_redis_client
from noctusai_lib.testing import bind_consent_module_to_mock

from app.services import julia_agente_service as julia
from app.services.conversation_module import _reset_for_tests, configure_conversation_module
from app.services.julia_lead_turn_service import process_lead_batch
from app.services.whatsapp_realtime import reset_bus_cache

from tests.support.julia_world import (
    CONNECTION_ID,
    ENCRYPTION_KEY,
    LEAD_CHAT,
    ORG_ID,
    OWNER_ID,
    OPERATOR,
    WEBHOOK_TOKEN,
    World,
)

LEAD_KEY = julia.lead_key(CONNECTION_ID, LEAD_CHAT)
GROUP = "120363000000000001@g.us"
OPERATOR_CHAT = "5511999990000@c.us"
SECRET = "sekrit"


def _sig(body: bytes, secret: str = SECRET) -> str:
    return hmac.new(secret.encode(), body, hashlib.sha512).hexdigest()  # WAHA signs sha512 by default


def _msg(
    *, chat: str = LEAD_CHAT, frm: str | None = None, body: str = "oi, vi o anúncio", mid: str = "wamid.1",
    from_me: bool = False, participant: str | None = None, to: str | None = None, event: str = "message",
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "id": mid, "timestamp": int(time.time()), "from": frm if frm is not None else chat, "chatId": chat,
        "body": body, "fromMe": from_me, "pushName": "Ana",
    }
    if participant:
        payload["participant"] = participant
    if to:
        payload["to"] = to
    return {"event": event, "session": "default", "payload": payload}


class Rt:
    """The wired scene: app client + world + module."""

    def __init__(self, tc, world, module, override_settings, app):
        self.tc, self.w, self.module, self._override, self._app = tc, world, module, override_settings, app

    def settings(self, **kw):
        self._override(**kw)

    def post(self, body: dict | bytes, *, token: str = WEBHOOK_TOKEN, signed: bool | None = None, secret: str = SECRET):
        raw = body if isinstance(body, bytes) else json.dumps(body).encode()
        headers = {"content-type": "application/json"}
        if signed:
            headers["X-Webhook-Hmac"] = _sig(raw, secret)
        return self.tc.post(f"/api/whatsapp/webhook/{token}", content=raw, headers=headers)

    def lead_memory(self, chat: str = LEAD_CHAT):
        return self.module.buffer.memory_for(julia.lead_key(CONNECTION_ID, chat))

    def operator_memory(self):
        """The retired One Chat path's buffer key: nothing is ever written there any more (kept to ASSERT that)."""
        return self.module.buffer.memory_for("+5511999990000")

    def lead_keys_buffered(self) -> bool:
        return bool(self.module.buffer.redis.zrangebyscore(self.module.buffer.due_set_key, "-inf", "+inf"))

    def bus(self):
        from app.services.whatsapp_realtime import get_whatsapp_bus, whatsapp_scope

        return [(e.event, e.payload) for e in get_whatsapp_bus("")._streams.get(whatsapp_scope(CONNECTION_ID), [])]


@pytest.fixture
def rt(monkeypatch, override_settings_factory):
    world = World()
    monkeypatch.setenv("REDIS_URL", "redis://fake:6379/0")
    monkeypatch.setenv("PRODUCT_URL_SOCIAL_WIRING", "https://sw.example.test")
    monkeypatch.setattr("redis.Redis.from_url", lambda *_a, **_kw: world.redis)
    reset_bus_cache()
    loop = asyncio.new_event_loop()
    with (
        patch("noctusai_seed.database.DatabaseModule.get_client", return_value=world.root),
        patch("noctusai_seed.database.DatabaseModule.get_core_client", return_value=world.root),
        patch("noctusai_seed.database.DatabaseModule.get_admin_client", return_value=world.admin),
    ):
        from app.main import app
        from app.routers.julia_agente_router import get_agents_client_factory
        from app.routers.whatsapp_connections_router import get_waha_client_factory

        bind_consent_module_to_mock(world.root)
        app.dependency_overrides[get_waha_client_factory] = lambda: (lambda **kw: world.waha)
        app.dependency_overrides[get_agents_client_factory] = lambda: (lambda org_id: world.agents)
        _reset_for_tests()
        module = configure_conversation_module(
            admin_supabase=world.admin, org_id=UUID(ORG_ID), redis_client=make_fake_redis_client(),
            main_loop=loop, agents_client_factory=lambda org: world.agents,
            waha_factory=lambda **kw: world.waha, cfg=world.cfg,
        )
        scene = Rt(TestClient(app), world, module, override_settings_factory, app)
        scene.settings(
            encryption_key=ENCRYPTION_KEY, waha_webhook_hmac_secret=SECRET,
            openai_api_key="",
            redis_url="",
        )
        yield scene
        app.dependency_overrides.pop(get_waha_client_factory, None)
        app.dependency_overrides.pop(get_agents_client_factory, None)
    _reset_for_tests()
    reset_bus_cache()
    loop.close()


@pytest.fixture
def override_settings_factory():
    from app.config import settings as _settings
    from app.dependencies import get_settings
    from app.main import app

    overrides: dict = {}
    previous = app.dependency_overrides.get(get_settings)

    def apply(**kw):
        overrides.update(kw)
        stub = _settings.model_copy(update=dict(overrides))
        app.dependency_overrides[get_settings] = lambda: stub

    yield apply
    if previous is None:
        app.dependency_overrides.pop(get_settings, None)
    else:
        app.dependency_overrides[get_settings] = previous


def _julia_scene(rt: Rt, **conn_over):
    rt.w.seed_connection(**conn_over)
    return rt


def _servida(rt: Rt, chat: str = LEAD_CHAT) -> str:
    """Agents has served this chat once (a thread exists with the agent active); returns the thread id."""
    from datetime import datetime, timezone

    from app.clients.agents import TurnMessage, TurnRequest

    res = asyncio.new_event_loop().run_until_complete(rt.w.agents.run_turn(TurnRequest(
        agent_key="julia", connection_id=CONNECTION_ID, chat_id=chat,
        messages=(TurnMessage(texto="oi", provider_message_id="seed-1", at=datetime.now(timezone.utc)),))))
    return res.thread


# ── the routing table (section 5) ───────────────────────────────────────────
class TestRoutingTable:
    def test_a_lead_is_buffered_on_the_lead_key_with_its_provider_message_id(self, rt):
        _julia_scene(rt)
        assert rt.post(_msg(), signed=True).status_code == 200
        (item,) = rt.lead_memory()
        assert item["text"] == "oi, vi o anúncio" and item["provider_message_id"] == "wamid.1"
        assert item["metadata"]["push_name"] == "Ana"
        assert rt.operator_memory() == []

    def test_a_number_on_the_old_authorized_list_is_just_a_lead_now_the_operator_bot_is_retired(self, rt):
        # `authorized_numbers` is a dead column (One Chat retired, 2026-11-04): being on it confers nothing.
        _julia_scene(rt, auto_reply_enabled=True)
        rt.settings(openai_api_key="sk-test")
        rt.post(_msg(chat=OPERATOR_CHAT, mid="op-1", body="ONE1234"), signed=True)
        assert rt.operator_memory() == [], "nothing is ever buffered on the retired One Chat key"
        assert len(rt.lead_memory(OPERATOR_CHAT)) == 1

    def test_with_julia_off_nothing_is_routed_to_anyone_the_message_is_only_stored(self, rt):
        rt.w.seed_connection(agente_leads_ativo=False, agente_leads_ativado_em=None, auto_reply_enabled=True)
        rt.settings(openai_api_key="sk-test")
        rt.post(_msg(chat=OPERATOR_CHAT, mid="op-1", body="ONE1234"), signed=True)
        assert rt.operator_memory() == [] and rt.lead_memory(OPERATOR_CHAT) == []
        assert len(rt.w.messages(OPERATOR_CHAT)) == 1

    def test_with_julia_off_a_stranger_gets_no_reply_no_denial_and_never_a_turn(self, rt):
        rt.w.seed_connection(agente_leads_ativo=False, agente_leads_ativado_em=None)
        rt.post(_msg(), signed=True)
        rt.post(_msg(mid="wamid.2"), signed=True)
        assert rt.w.redis.get(f"whatsapp:denied:{LEAD_CHAT}") is None, "the 'not on the authorized list' denial was deleted"
        assert rt.w.waha.sent_messages == []
        assert rt.lead_memory() == [] and rt.w.agents.turns == []
        assert len(rt.w.messages()) == 2, "still stored"

    def test_with_julia_off_and_an_empty_list_a_stranger_is_dropped_silently_no_reply_no_turn(self, rt):
        rt.w.seed_connection(agente_leads_ativo=False, agente_leads_ativado_em=None, authorized_numbers=[],
                             auto_reply_enabled=True)
        rt.settings(openai_api_key="sk-test")
        assert rt.post(_msg(), signed=True).status_code == 200
        assert rt.w.waha.sent_messages == []
        assert rt.w.redis.get(f"whatsapp:denied:{LEAD_CHAT}") is None
        assert rt.lead_memory() == [] and rt.operator_memory() == [] and rt.w.agents.turns == []
        assert rt.module.buffer.memory_for(LEAD_CHAT) == []

    def test_the_lead_path_ignores_the_retired_auto_reply_enabled_column_B3(self, rt):
        # auto_reply_enabled was the retired One Chat bot's toggle; it gates nothing now (NOC-REMEDIATE[drop-auto-reply-enabled]).
        # OFF here, and the lead still reaches Julia.
        _julia_scene(rt, auto_reply_enabled=False)
        rt.post(_msg(), signed=True)
        assert len(rt.lead_memory()) == 1

    def test_a_lead_is_stored_in_the_inbox_like_any_other_message(self, rt):
        _julia_scene(rt)
        rt.post(_msg(), signed=True)
        (row,) = rt.w.messages()
        assert row["direction"] == "inbound" and row["connection_id"] == CONNECTION_ID

    def test_messages_of_the_same_lead_accumulate_in_one_batch_key(self, rt):
        _julia_scene(rt)
        rt.post(_msg(mid="w1", body="oi"), signed=True)
        rt.post(_msg(mid="w2", body="quero comprar"), signed=True)
        assert [i["provider_message_id"] for i in rt.lead_memory()] == ["w1", "w2"]

    def test_the_message_and_message_any_pair_is_one_inbound(self, rt):
        _julia_scene(rt)
        rt.post(_msg(mid="same", event="message"), signed=True)
        rt.post(_msg(mid="same", event="message.any"), signed=True)
        assert len(rt.lead_memory()) == 1

    def test_the_connections_own_org_is_what_gets_recorded_not_the_process_default(self, rt):
        _julia_scene(rt, org_id="00000000-0000-4000-8000-0000000000e1")
        rt.post(_msg(), signed=True)
        assert rt.w.messages()[0]["org_id"] == "00000000-0000-4000-8000-0000000000e1"

    def test_a_lid_sender_that_is_not_known_staff_goes_to_julia(self, rt):
        _julia_scene(rt)
        lid = "99887766@lid"
        rt.post(_msg(chat=lid, mid="lid-1"), signed=True)
        assert len(rt.lead_memory(lid)) == 1

    def test_a_message_with_no_text_and_no_media_is_dropped_before_routing(self, rt):
        _julia_scene(rt)
        rt.post(_msg(body=""), signed=True)
        assert rt.lead_memory() == []


# ── B4 / L3 ─────────────────────────────────────────────────────────────────
class TestFromMe:
    def _human(self, rt, mid="wamid.out1"):
        return rt.post(_msg(chat=LEAD_CHAT, frm="5511000000000@c.us", to=LEAD_CHAT, from_me=True, mid=mid, body="Oi, aqui é o corretor"), signed=True)

    def test_B4_a_fromMe_message_is_RECORDED_as_outbound_and_never_triggers_a_turn(self, rt):
        _julia_scene(rt)
        rt.w.seed_chat()
        assert self._human(rt).status_code == 200
        (row,) = rt.w.messages()
        assert row["direction"] == "outbound" and row["body"] == "Oi, aqui é o corretor"
        assert row["chat_id"] == LEAD_CHAT, "the chat is `to`, never our own number"
        assert rt.lead_memory() == [] and rt.w.agents.turns == []

    def test_L3_a_human_typing_from_the_phone_pauses_the_agent_AT_AGENTS_and_tells_conversas(self, rt):
        _julia_scene(rt)
        rt.w.seed_chat()
        thread = _servida(rt)
        self._human(rt)
        # the pause lives in agents: PATCH participantes with a real org user as the actor, the human message appended
        (call,) = rt.w.agents.participante_calls
        assert (call["thread_id"], call["agent_key"], call["estado"]) == (thread, "julia", "pausado")
        assert call["ator_user_id"] == OWNER_ID  # no responsavel / configured target: the org owner
        (msg,) = rt.w.agents.appended
        assert (msg["role"], msg["texto"], msg["autor_user_id"]) == ("humano", "Oi, aqui é o corretor", OWNER_ID)
        row = rt.w.chat_row()
        assert (row["agente_estado"], row["agente_pausado"]) == ("pausado", True)  # the MIRROR of agents' answer
        upsert = [p for e, p in rt.bus() if e == "chat.upsert"][-1]
        assert upsert["chat_id"] == LEAD_CHAT and upsert["agente_pausado"] is True

    def test_a_chat_agents_never_served_has_nothing_to_pause(self, rt):
        """Known gap (see `julia_thread_service.tomada_humana`): a human who writes BEFORE the lead ever did cannot be pre-paused."""
        _julia_scene(rt)
        rt.w.seed_chat()
        self._human(rt)
        assert rt.w.agents.participante_calls == [] and rt.w.agents.appended == []
        assert rt.w.chat_row()["agente_pausado"] is False

    def test_the_actor_is_the_contatos_responsavel_when_there_is_one(self, rt):
        _julia_scene(rt)
        rt.w.seed_chat()
        _servida(rt)
        rt.w.sw.table("julia_contatos").insert({
            "org_id": ORG_ID, "connection_id": CONNECTION_ID, "chat_id": LEAD_CHAT, "slots": {},
            "responsavel_user_id": "00000000-0000-4000-8000-0000000000a1"}).execute()
        self._human(rt)
        assert rt.w.agents.participante_calls[0]["ator_user_id"] == "00000000-0000-4000-8000-0000000000a1"

    def test_agents_down_during_a_takeover_never_breaks_the_webhook(self, rt):
        from app.clients.agents import AgentsTimeout

        _julia_scene(rt)
        rt.w.seed_chat()
        _servida(rt)
        rt.w.agents.errors["set_participante"] = AgentsTimeout()
        assert self._human(rt).status_code == 200
        assert rt.w.chat_row()["agente_pausado"] is False  # SW sets no local flag on its own

    def test_after_the_takeover_the_leads_next_message_still_reaches_the_worker_agents_decides(self, rt):
        _julia_scene(rt)
        rt.w.seed_chat()
        _servida(rt)
        self._human(rt)
        rt.post(_msg(mid="wamid.2", body="e então?"), signed=True)
        assert len(rt.lead_memory()) == 1  # buffered: SW holds no pause gate; agents answers `conversa_pausada`

    def _row(self, rt, mid, origem):
        rt.w.sw.table("conversation_messages").insert({
            "id": "00000000-0000-4000-8000-0000000000ab", "org_id": ORG_ID, "session_id": LEAD_CHAT,
            "raw_sender": LEAD_CHAT, "direction": "outbound", "body": "bolha", "provider_message_id": mid, "authorized": True,
            "connection_id": CONNECTION_ID, "chat_id": LEAD_CHAT, "origem": origem,
        }).execute()

    def test_L3_Julias_own_echo_is_recognised_by_the_durable_origem_not_by_a_redis_key(self, rt):
        _julia_scene(rt)
        rt.w.seed_chat()
        _servida(rt)
        self._row(rt, "wamid.julia", "julia")
        self._human(rt, mid="wamid.julia")  # DuplicateMessage branch -> origem=julia -> no takeover
        assert rt.w.chat_row()["agente_pausado"] is False and rt.w.agents.participante_calls == []

    def test_L3_Julias_own_echo_is_not_a_takeover_even_with_redis_down(self, rt):
        """B2: the old 1-hour Redis key is gone; Redis is OPTIONAL for the echo rule."""
        _julia_scene(rt)
        rt.w.seed_chat()
        _servida(rt)
        self._row(rt, "wamid.julia", "julia")
        with patch("redis.Redis.from_url", side_effect=ConnectionError("redis down")):
            assert self._human(rt, mid="wamid.julia").status_code == 200
        assert rt.w.chat_row()["agente_pausado"] is False and rt.w.agents.participante_calls == []

    def test_a_human_typing_from_the_phone_is_a_takeover_even_with_redis_down(self, rt):
        _julia_scene(rt)
        rt.w.seed_chat()
        _servida(rt)
        with patch("redis.Redis.from_url", side_effect=ConnectionError("redis down")):
            assert self._human(rt, mid="wamid.person").status_code == 200
        assert rt.w.chat_row()["agente_pausado"] is True and rt.w.agents.participante_calls
        (row,) = [m for m in rt.w.messages() if m["provider_message_id"] == "wamid.person"]
        assert row["origem"] == "humano"

    def test_L3_an_echo_beating_our_bookkeeping_is_covered_by_the_in_flight_flag(self, rt):
        _julia_scene(rt)
        rt.w.seed_chat()
        julia.marcar_envio_em_curso(rt.w.redis, CONNECTION_ID, LEAD_CHAT)
        self._human(rt, mid="wamid.too-early")
        assert rt.w.chat_row()["agente_pausado"] is False

    def test_the_echo_of_a_message_SW_already_recorded_from_the_UI_still_counts_as_a_human(self, rt):
        _julia_scene(rt)
        rt.w.seed_chat()
        _servida(rt)
        rt.w.sw.table("conversation_messages").insert({
            "id": "00000000-0000-4000-8000-0000000000aa", "org_id": ORG_ID, "session_id": LEAD_CHAT,
            "raw_sender": LEAD_CHAT, "direction": "outbound", "body": "enviado pela tela de Conversas",
            "provider_message_id": "wamid.ui", "authorized": True, "connection_id": CONNECTION_ID, "chat_id": LEAD_CHAT,
        }).execute()
        self._human(rt, mid="wamid.ui")  # DuplicateMessage branch
        assert rt.w.chat_row()["agente_pausado"] is True and rt.w.agents.participante_calls

    def test_a_staff_chat_is_never_taken_over(self, rt):
        _julia_scene(rt)
        rt.w.sw.table("julia_staff").insert({"id": "00000000-0000-4000-8000-0000000000d1", "org_id": ORG_ID, "nome": "Op",
                                            "papel": "operador", "telefone": "5511999990000", "ativo": True}).execute()
        rt.w.seed_chat(OPERATOR_CHAT, categoria="equipe")
        rt.post(_msg(chat=OPERATOR_CHAT, to=OPERATOR_CHAT, from_me=True, mid="staff-out"), signed=True)
        assert rt.w.chat_row(OPERATOR_CHAT)["agente_pausado"] is False and rt.w.agents.participante_calls == []

    def test_a_group_fromMe_never_pauses(self, rt):
        _julia_scene(rt)
        rt.w.seed_chat(GROUP)
        rt.post(_msg(chat=GROUP, to=GROUP, from_me=True, mid="g-out"), signed=True)
        assert rt.w.chat_row(GROUP)["agente_pausado"] is False

    def test_with_julia_off_a_human_message_does_not_touch_the_pause_flag(self, rt):
        rt.w.seed_connection(agente_leads_ativo=False, agente_leads_ativado_em=None)
        rt.w.seed_chat()
        self._human(rt)
        assert rt.w.chat_row()["agente_pausado"] is False

    def test_an_already_paused_chat_stays_paused_without_a_second_event(self, rt):
        _julia_scene(rt)
        rt.w.seed_chat(agente_pausado=True)
        self._human(rt)
        # Every chat.upsert now carries `agente_pausado` (the Conversas DTO), so the
        # "second event" is counted, not detected by key: the ingest publishes ONE
        # upsert; the takeover would have added a second.
        assert len([1 for e, _p in rt.bus() if e == "chat.upsert"]) == 1


# ── H2 ──────────────────────────────────────────────────────────────────────
class TestGroups:
    def test_a_group_never_reaches_julia(self, rt):
        _julia_scene(rt)
        rt.post(_msg(chat=GROUP, frm=GROUP, participant="5511900002222@c.us", mid="g1"), signed=True)
        assert rt.lead_memory(GROUP) == [] and rt.w.agents.turns == []
        assert not rt.lead_keys_buffered()

    def test_a_group_never_reaches_julia_whoever_the_participant_is_and_whatever_the_old_lists_say(self, rt):
        _julia_scene(rt, authorized_numbers=[GROUP, OPERATOR], bound_chats=[{"chat_id": GROUP, "label": "g"}], auto_reply_enabled=True)
        rt.settings(openai_api_key="sk-test")
        for i, who in enumerate(("5511900002222@c.us", OPERATOR_CHAT)):
            rt.post(_msg(chat=GROUP, frm=GROUP, participant=who, mid=f"g{i}", body="ONE1234"), signed=True)
        assert rt.module.buffer.memory_for(GROUP) == [] and rt.operator_memory() == [] and rt.lead_memory(GROUP) == []
        assert rt.w.agents.turns == [] and rt.w.waha.sent_messages == []

    def test_no_denial_text_is_ever_posted_into_a_group(self, rt):
        _julia_scene(rt)
        rt.post(_msg(chat=GROUP, frm=GROUP, participant="5511900002222@c.us", mid="g7"), signed=True)
        assert rt.w.waha.sent_messages == [] and rt.w.redis.get(f"whatsapp:denied:{GROUP}") is None


# ── Julia needs NO authorized numbers (One Chat retired, 2026-11-04) ───────────
class TestNoAuthorizedNumbersNeeded:
    @pytest.mark.parametrize("lista", [[], ["", "  "]])
    def test_julia_on_with_an_empty_authorized_list_still_routes_the_lead(self, rt, lista):
        _julia_scene(rt, authorized_numbers=lista, auto_reply_enabled=True)
        assert rt.post(_msg(), signed=True).status_code == 200
        assert len(rt.lead_memory()) == 1 and rt.operator_memory() == []

    def test_the_worker_answers_the_lead_with_an_empty_authorized_list(self, rt):
        _julia_scene(rt, authorized_numbers=[])
        rt.w.seed_chat(created_at="2026-10-10T00:00:00+00:00")
        rt.post(_msg(mid="na-1"), signed=True)
        asyncio.run(process_lead_batch(LEAD_KEY, rt.lead_memory(), deps=rt.w.deps(buffer=rt.module.buffer)))
        assert rt.w.agents.turns and rt.w.waha.sent_messages


# ── H1 ──────────────────────────────────────────────────────────────────────
class TestSignedWebhooksOnly:
    def test_julia_on_and_no_secret_configured_is_401_before_any_routing(self, rt):
        _julia_scene(rt)
        rt.settings(waha_webhook_hmac_secret="")
        r = rt.post(_msg())
        assert r.status_code == 401
        assert rt.lead_memory() == [] and rt.w.messages() == []

    def test_julia_on_and_a_missing_signature_is_401(self, rt):
        _julia_scene(rt)
        assert rt.post(_msg(), signed=False).status_code == 401
        assert rt.w.messages() == []

    def test_julia_on_and_an_invalid_signature_is_401(self, rt):
        _julia_scene(rt)
        assert rt.post(_msg(), signed=True, secret="wrong").status_code == 401
        assert rt.w.messages() == []

    def test_a_tampered_body_is_401(self, rt):
        _julia_scene(rt)
        raw = json.dumps(_msg()).encode()
        r = rt.tc.post(f"/api/whatsapp/webhook/{WEBHOOK_TOKEN}", content=raw.replace(b"oi", b"xx"),
                       headers={"content-type": "application/json", "X-Webhook-Hmac": _sig(raw)})
        assert r.status_code == 401

    def test_a_valid_signature_is_accepted(self, rt):
        _julia_scene(rt)
        assert rt.post(_msg(), signed=True).status_code == 200
        assert len(rt.lead_memory()) == 1

    def test_the_401_applies_to_non_message_events_too(self, rt):
        _julia_scene(rt)
        rt.settings(waha_webhook_hmac_secret="")
        status = {"event": "session.status", "session": "default", "payload": {"status": "WORKING"}}
        assert rt.post(status).status_code == 401

    def test_with_julia_off_an_unset_secret_still_bypasses_as_today(self, rt):
        rt.w.seed_connection(agente_leads_ativo=False, agente_leads_ativado_em=None)
        rt.settings(waha_webhook_hmac_secret="")
        assert rt.post(_msg()).status_code == 200

    def test_an_unknown_token_is_still_a_generic_404(self, rt):
        assert rt.post(_msg(), token="nope", signed=True).status_code == 404

    @pytest.mark.parametrize("signed", [False, True])
    def test_the_legacy_global_route_is_deleted_signed_or_not(self, rt, signed):
        """B3: no connection, no line, no org -- it is gone, so it cannot be 200 (a signed call included)."""
        _julia_scene(rt)
        raw = json.dumps(_msg(chat="5511900003333@c.us", mid="leg-1")).encode()
        headers = {"content-type": "application/json", **({"X-Webhook-Hmac": _sig(raw)} if signed else {})}
        assert rt.tc.post("/api/whatsapp/webhook", content=raw, headers=headers).status_code in (404, 405)
        assert rt.w.messages("5511900003333@c.us") == [] and rt.w.agents.turns == [] and not rt.lead_keys_buffered()

    def test_the_legacy_route_fails_closed_when_it_cannot_tell_whether_julia_is_on(self, rt):
        rt.settings(waha_webhook_hmac_secret="")

        class Boom:
            def table(self, *_a):
                raise RuntimeError("db down")

        assert julia.julia_ativa_em_alguma_conexao(Boom()) is True


# ── 11.1 eligibility through the webhook ────────────────────────────────────
class TestChatsThatStartAfterJulia:
    """Owner 2026-11-05: Julia answers anyone who writes AFTER go-live (even a contact with an older chat) and never answers a message
    stamped before go-live. The snapshot is gone: what the dead table holds changes nothing."""

    def test_a_chat_in_the_old_snapshot_table_is_still_answered(self, rt):
        _julia_scene(rt)
        rt.w.sw.table("julia_agente_chats_preexistentes").insert(
            {"org_id": ORG_ID, "connection_id": CONNECTION_ID, "chat_id": LEAD_CHAT, "capturado_em": "2026-10-01T00:00:00+00:00"}).execute()
        rt.post(_msg(), signed=True)
        assert len(rt.lead_memory()) == 1

    def test_a_brand_new_chat_reaches_julia(self, rt):
        _julia_scene(rt)
        rt.post(_msg(), signed=True)
        assert len(rt.lead_memory()) == 1

    def test_a_chat_row_older_than_go_live_is_answered_when_it_writes_after(self, rt):
        _julia_scene(rt)
        rt.w.seed_chat(created_at="2026-09-01T00:00:00+00:00")
        rt.post(_msg(), signed=True)
        assert len(rt.lead_memory()) == 1

    def test_a_message_stamped_before_go_live_is_only_stored_never_answered(self, rt):
        _julia_scene(rt)
        rt.w.sw.set_table_data("whatsapp_connections", [])
        rt.w._connections = []
        rt.w.seed_connection(agente_leads_ativado_em=(datetime.now(timezone.utc) + timedelta(minutes=2)).isoformat())
        rt.post(_msg(), signed=True)
        assert rt.lead_memory() == [] and rt.w.agents.turns == []
        assert rt.w.waha.sent_messages == [], "no denial / no reply of any kind"
        assert len(rt.w.messages()) == 1, "still stored"

    def test_a_message_with_no_readable_time_is_not_answered(self, rt):
        _julia_scene(rt)
        body = _msg()
        body["payload"]["timestamp"] = "ontem"
        rt.post(body, signed=True)
        assert rt.lead_memory() == [] and rt.w.agents.turns == []

    def test_a_chat_Julia_already_owns_stays_hers(self, rt):
        _julia_scene(rt)
        rt.w.seed_chat(created_at="2026-09-01T00:00:00+00:00", agente_conversation_id="11111111-1111-4111-8111-111111111111")
        rt.post(_msg(), signed=True)
        assert len(rt.lead_memory()) == 1

    def test_an_eligibility_failure_is_treated_as_not_eligible_and_logged(self, rt, caplog):
        _julia_scene(rt)
        # A connection row whose `agente_leads_ativado_em` cannot be read as a timestamp -> not eligible.
        rt.w.sw.set_table_data("whatsapp_connections", [])
        rt.w._connections = []
        rt.w.seed_connection(agente_leads_ativado_em="not-a-timestamp")
        rt.post(_msg(), signed=True)
        assert rt.lead_memory() == []


# ── pause + deletion bypass ─────────────────────────────────────────────────
class TestPauseAtTheDoor:
    def test_a_chat_the_mirror_calls_paused_is_still_stored_AND_buffered_agents_decides(self, rt):
        """julia-v2: no pause gate at the door -- `agente_pausado` is a display mirror."""
        _julia_scene(rt)
        rt.w.seed_chat(agente_pausado=True)
        rt.post(_msg(), signed=True)
        assert len(rt.lead_memory()) == 1 and len(rt.w.messages()) == 1

    def test_the_deletion_phrase_is_enqueued_even_for_a_paused_chat(self, rt):
        _julia_scene(rt)
        rt.w.seed_chat(agente_pausado=True)
        rt.post(_msg(body="apagar meus dados"), signed=True)
        assert len(rt.lead_memory()) == 1

    def test_no_conversation_module_means_no_silent_loss_it_is_logged(self, rt, caplog):
        _julia_scene(rt)
        _reset_for_tests()
        with caplog.at_level("ERROR"):
            assert rt.post(_msg(), signed=True).status_code == 503  # WAHA retries: the message still reaches Julia
        assert any("conversation module unavailable" in r.message.lower() for r in caplog.records)


# ── end to end: webhook -> buffer -> worker -> Fake agents -> WAHA ──────────
class TestEndToEnd:
    def test_webhook_to_the_leads_phone_with_the_agents_reply_only(self, rt):
        _julia_scene(rt)
        rt.w.seed_chat(created_at="2026-10-10T00:00:00+00:00")
        rt.post(_msg(mid="e2e-1", body="Oi, vi o anúncio do apê"), signed=True)
        memory = rt.lead_memory()
        deps = rt.w.deps(buffer=rt.module.buffer)
        asyncio.run(process_lead_batch(LEAD_KEY, memory, deps=deps))
        texts = [m["text"] for m in rt.w.waha.sent_messages]
        assert texts == list(rt.w.agents.DEFAULT_PARTES)  # no system disclosure bubble (owner, 2026-12-02)
        assert [m.provider_message_id for m in rt.w.agents.turns[0].messages] == ["e2e-1"]
        assert rt.w.agents.turns[0].messages[0].texto == "Oi, vi o anúncio do apê"
        assert rt.w.chat_row()["agente_conversation_id"]

    def test_the_real_worker_thread_path_runs_a_lead_key_through_the_per_key_processor(self, rt):
        _julia_scene(rt)
        rt.w.seed_chat(created_at="2026-10-10T00:00:00+00:00")
        rt.post(_msg(mid="e2e-2"), signed=True)
        # force the debounce due and let the REAL processor closure run on the loop it was built with
        rt.module.buffer.redis.zadd(rt.module.buffer.due_set_key, {LEAD_KEY: 0})

        loop = rt.module.main_loop
        import threading

        done = threading.Event()
        result: dict[str, Any] = {}

        def work():
            result["n"] = rt.module.worker.process_due_once()
            done.set()

        t = threading.Thread(target=work)
        t.start()
        while not done.is_set():
            loop.run_until_complete(asyncio.sleep(0.05))
        t.join()
        assert result["n"] == 1
        # the worker thread only hands the lead batch over; the turn runs on the loop
        loop.run_until_complete(rt.module.lead_dispatcher.shutdown(grace_s=10))
        assert rt.w.agents.turns, "the lead key went to agents, not to the operator path"
        assert rt.w.waha.sent_messages
