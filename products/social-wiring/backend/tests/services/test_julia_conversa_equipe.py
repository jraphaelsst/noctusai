"""A lead who writes into a conversation owned by the team is never a black hole (2026-12-05): agents refuses the turn
(`conversa_pausada` / `conversa_com_outro_responsavel`), SW tells the person in charge -- in-app and over the staff WhatsApp --
once per conversation per window."""
from __future__ import annotations

import pytest

from app.clients.agents import FakeAgentsClient, TurnResult
from app.services import julia_conversa_equipe_service as equipe
from app.services.julia_lead_turn_service import process_lead_batch
from tests.support.julia_world import CONNECTION_ID, LEAD_CHAT, ORG_ID, OWNER_ID, World, buffer_lead

pytestmark = pytest.mark.asyncio
CONV = "11111111-1111-4111-8111-111111111111"
DESTINO_CHAT = "5511900001111@c.us"


@pytest.fixture(autouse=True)
def _public_url(monkeypatch):
    monkeypatch.setenv("PRODUCT_URL_SOCIAL_WIRING", "https://sw.example.test")


@pytest.fixture
def world() -> World:
    w = World()
    w.seed_connection()
    w.seed_chat()
    w.sw.set_table_data("julia_staff", [])
    w.seed_destino()
    return w


def _recusa(status: str) -> TurnResult:
    return TurnResult(conversation_id=CONV, partes=(), status=status)


async def _run(world: World, status: str, msg_id: str):
    world.agents = FakeAgentsClient([_recusa(status)])
    k = buffer_lead(world, LEAD_CHAT, ["oi, alguém aí?"], ids=[msg_id])
    await process_lead_batch(k, world.buffer.memory_for(k), deps=world.deps())


def _avisos(world: World):
    return [n for n in world.notifications() if (n.get("metadata") or {}).get("tipo") == equipe.KIND]


def _para_destino(world: World) -> list[str]:
    return [m["text"] for m in world.waha.sent_messages if m["chatId"] == DESTINO_CHAT]


@pytest.mark.parametrize("status", equipe.STATUS_CONVERSA_COM_EQUIPE)
async def test_a_refused_turn_with_the_team_notifies_in_app_with_a_deep_link_and_records_the_event(world, status):
    await _run(world, status, "m1")
    [aviso] = _avisos(world)
    assert aviso["user_id"] == OWNER_ID and "não responde" in aviso["message"]
    assert aviso["metadata"]["link"].startswith("/julia/conversas?chat=") and aviso["metadata"]["motivo_codigo"] == status
    [ev] = world.rows("julia_eventos", tipo="lead_sem_resposta_equipe")
    assert ev["payload"] == {"status": status, "notificado_in_app": True, "enviado_whatsapp": True, "throttled": False}
    assert [m for m in world.waha.sent_messages if m["chatId"] == LEAD_CHAT] == []  # the lead still gets nothing from Julia


async def test_it_is_also_sent_over_the_staff_whatsapp_through_the_existing_line(world):
    await _run(world, "conversa_pausada", "m1")
    [texto] = _para_destino(world)
    assert "escreveu" in texto and "https://sw.example.test/julia/conversas?chat=" in texto and "+55" not in texto


async def test_without_a_staff_phone_the_in_app_notice_still_goes_and_nothing_is_sent(world):
    world.sw.set_table_data("julia_relatorio_destino", [])
    await _run(world, "conversa_pausada", "m1")
    assert len(_avisos(world)) == 1 and _para_destino(world) == []
    [ev] = world.rows("julia_eventos", tipo="lead_sem_resposta_equipe")
    assert ev["payload"]["notificado_in_app"] is True and ev["payload"]["enviado_whatsapp"] is False


async def test_a_burst_is_one_notice_per_conversation_per_window(world):
    await _run(world, "conversa_pausada", "m1")
    await _run(world, "conversa_pausada", "m2")
    await _run(world, "conversa_com_outro_responsavel", "m3")
    assert len(_avisos(world)) == 1 and len(_para_destino(world)) == 1
    eventos = world.rows("julia_eventos", tipo="lead_sem_resposta_equipe")
    assert [e["payload"]["throttled"] for e in eventos] == [False, True, True]


async def test_after_the_window_the_next_message_is_announced_again(world):
    await _run(world, "conversa_pausada", "m1")
    for k in list(world.redis.scan_iter("julia:equipe_aviso:*")):
        world.redis.delete(k)
    await _run(world, "conversa_pausada", "m2")
    assert len(_avisos(world)) == 2


async def test_the_responsavel_is_told_instead_of_the_owner(world):
    resp = "00000000-0000-4000-8000-0000000000c1"
    world.core.set_table_data("noctus_users", [*world.core.table("noctus_users").select("*").execute().data,
                                               {"id": resp, "org_id": ORG_ID, "org_role": "member"}])
    await _run(world, "conversa_pausada", "m1")
    world.sw.table("julia_contatos").update({"responsavel_user_id": resp}).eq("org_id", ORG_ID).execute()
    for k in list(world.redis.scan_iter("julia:equipe_aviso:*")):
        world.redis.delete(k)
    await _run(world, "conversa_pausada", "m2")
    assert [a["user_id"] for a in _avisos(world)] == [OWNER_ID, resp]


async def test_other_refusals_do_not_use_this_notice(world):
    await _run(world, "agente_desligado", "m1")
    assert _avisos(world) == []
