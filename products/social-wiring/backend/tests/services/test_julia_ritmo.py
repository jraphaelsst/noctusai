"""Pacing of Julia's free-text sends to a lead (owner rule 2026-11-30): 4 s between blocks, 30 s between series.

Pinned against the Fakes the product ships (fakeredis, FakeWahaClient, the in-memory buffer, `FakeAgentsClient`) and the injected
`deps.sleep` / `deps.agora` clock -- nothing of ours is patched. The world's own settings zero the pacing (so the rest of the
suite stays instant); these tests set the owner's values explicitly, and one asserts the DEFAULTS are 4 and 30.
"""
from __future__ import annotations

import asyncio
import time

import pytest

from app.clients.agents import FakeAgentsClient, TurnResult
from app.config import SocialWiringSettings
from app.services import julia_agente_service as julia
from app.services import julia_envio_service as envio
from app.services import julia_portal_primeiro_contato_service as portal
from app.services import julia_ritmo_service as ritmo
from app.services.julia_lead_turn_service import process_lead_batch, unprocessed_run
from tests.services.test_julia_portal_primeiro_contato import DIA, TEL, Cena, _lead
from tests.support.julia_world import CONNECTION_ID, LEAD_CHAT, ORG_ID, THREAD_ID, World, buffer_lead


def _ok(*partes: str) -> TurnResult:
    return TurnResult(conversation_id=THREAD_ID, thread_id=THREAD_ID, partes=tuple(partes), status="respondido",
                      participante_estado="ativo")


class Relogio:
    def __init__(self, t: float = 1_000_000.0):
        self.t = t

    def __call__(self) -> float:
        return self.t


@pytest.fixture(autouse=True)
def _public_url(monkeypatch):
    monkeypatch.setenv("PRODUCT_URL_SOCIAL_WIRING", "https://sw.example.test")


@pytest.fixture
def world() -> World:
    w = World()
    w.seed_connection()
    w.seed_chat()
    for t in (envio.T_REGRAS, envio.T_POLITICAS, envio.T_ENTREGAS, "leads", "lead_sources", "lead_source_aliases",
              "cliente_notas", "clientes", "cliente_touches", "atendimentos",
              "julia_equipes", "julia_equipe_membros", "julia_distribuicao_cursor", "julia_atribuicoes", "ai_outputs"):
        w.sw.set_table_data(t, [])
    w.cfg = w.cfg.model_copy(update={"julia_intervalo_entre_blocos_s": 4.0, "julia_intervalo_entre_series_s": 30.0})
    return w


async def _rodar(world: World, key: str, relogio: Relogio):
    await process_lead_batch(key, world.buffer.memory_for(key), deps=world.deps(agora=relogio))


class TestDefaults:
    def test_the_owner_values_apply_with_no_org_config(self):
        cfg = SocialWiringSettings()
        assert (cfg.julia_intervalo_entre_blocos_s, cfg.julia_intervalo_entre_series_s) == (4.0, 30.0)
        assert (ritmo.intervalo_entre_blocos(cfg), ritmo.intervalo_entre_series(cfg)) == (4.0, 30.0)


@pytest.mark.asyncio
class TestBlocos:
    async def test_three_paragraphs_go_as_three_sends_four_seconds_apart(self, world):
        world.agents = FakeAgentsClient([_ok("um\n\ndois\n\ntres")])
        await _rodar(world, buffer_lead(world, LEAD_CHAT, ["oi"]), Relogio())
        textos = world.sent_texts()
        assert textos[-3:] == ["um", "dois", "tres"]
        assert world.slept == [4.0] * (len(textos) - 1)  # (disclosure +) 3 blocks => every gap is 4 s; 3 blocks alone = [4, 4]

    async def test_the_shared_loop_alone_gives_sleeps_of_four_and_four(self, world):
        enviados, dormiu = [], []

        async def um(b):
            enviados.append(b)

        async def sleep(s):
            dormiu.append(s)

        serie = await ritmo.enviar_serie(["a\n\nb\n\nc"], um, sleep=sleep, cfg=world.cfg)
        assert (enviados, dormiu, serie.enviadas, serie.erro) == (["a", "b", "c"], [4.0, 4.0], 3, None)

    def test_a_staff_notice_is_not_paced_by_the_lead_setting(self):
        from app.services import julia_relatorio_service as rel

        assert "julia_intervalo_entre_blocos_s" not in open(rel.__file__).read()
        assert "whatsapp_paragraph_delay_seconds" in open(rel.__file__).read()


@pytest.mark.asyncio
class TestSerie:
    async def test_the_end_of_a_series_writes_the_mark_even_after_a_partial_failure(self, world):
        relogio = Relogio()
        world.agents = FakeAgentsClient([_ok("a\n\nb")])
        n = {"v": 0}
        original = world.waha.send_text

        async def falha_no_ultimo(chat_id, texto, *a, **k):
            n["v"] += 1
            if n["v"] == 3:  # disclosure, a, then b fails
                raise RuntimeError("waha down")
            return await original(chat_id, texto, *a, **k)

        world.waha.send_text = falha_no_ultimo  # the transport Fake failing (an external seam), not our guard
        await _rodar(world, buffer_lead(world, LEAD_CHAT, ["oi"]), relogio)
        assert ritmo.restante_da_serie(world.redis, CONNECTION_ID, LEAD_CHAT, cfg=world.cfg, agora=relogio) == 30.0

    async def test_a_second_batch_inside_30_s_is_requeued_for_the_remaining_time_and_runs_no_turn(self, world):
        relogio = Relogio()
        world.agents = FakeAgentsClient([_ok("oi!"), _ok("de novo")])
        key = buffer_lead(world, LEAD_CHAT, ["oi"], ids=["m1"])
        await _rodar(world, key, relogio)
        assert len(world.agents.turns) == 1
        relogio.t += 12
        buffer_lead(world, LEAD_CHAT, ["uma", "duas"], ids=["m2", "m3"], start=2)
        antes = len(world.sent_texts())
        await _rodar(world, key, relogio)
        assert len(world.agents.turns) == 1 and len(world.sent_texts()) == antes  # no turn, nothing sent
        due = world.buffer.redis.zscore(world.buffer.due_set_key, key)
        assert due == pytest.approx(time.time() + 18, abs=3)  # remaining = 30 - 12
        # nothing lost or double-processed: the run is still unprocessed and holds BOTH new messages
        assert [i["provider_message_id"] for i in unprocessed_run(world.buffer.memory_for(key))] == ["m2", "m3"]

    async def test_after_30_s_the_batch_runs_and_the_model_gets_every_message_together(self, world):
        relogio = Relogio()
        world.agents = FakeAgentsClient([_ok("oi!"), _ok("respondi tudo")])
        key = buffer_lead(world, LEAD_CHAT, ["oi"], ids=["m1"])
        await _rodar(world, key, relogio)
        relogio.t += 12
        buffer_lead(world, LEAD_CHAT, ["uma", "duas"], ids=["m2", "m3"], start=2)
        await _rodar(world, key, relogio)  # deferred
        relogio.t += 18.5
        await _rodar(world, key, relogio)
        assert len(world.agents.turns) == 2
        assert [m.provider_message_id for m in world.agents.turns[1].messages] == ["m2", "m3"]


class TestSaudacao:
    def test_the_portal_greeting_ignores_an_active_mark_but_spaces_its_blocks_and_writes_the_mark(self):
        cena = Cena(World())
        cena.w.seed_connection()
        cena.ligar()
        relogio, dormiu = Relogio(), []

        async def sleep(s):
            dormiu.append(s)

        cfg = cena.w.cfg.model_copy(update={"julia_intervalo_entre_blocos_s": 4.0, "julia_intervalo_entre_series_s": 30.0})
        chat = f"{TEL.lstrip('+')}@c.us"
        ritmo.marcar_fim_de_serie(cena.w.redis, CONNECTION_ID, chat, cfg=cfg, agora=relogio)  # a series ended just now
        r = asyncio.run(portal.iniciar(
            cena.w.sw, ORG_ID, _lead(), store=cena.store, transporte_factory=cena.factory,
            mensagem_inicial=lambda: "Oi, sou a assistente virtual.\n\nAviso de privacidade: https://x.example/p",
            message_store_factory=lambda org: cena.msgs, agents=FakeAgentsClient(), core=cena.w.core, agora=DIA,
            redis=cena.w.redis, cfg=cfg, sleep=sleep, relogio=relogio))
        assert r["status"] == "enviado"  # not delayed by the mark
        assert [m["text"] for m in cena.w.waha.sent_messages] == ["Oi, sou a assistente virtual.", "Aviso de privacidade: https://x.example/p"]
        assert dormiu == [4.0]
        relogio.t += 5
        assert ritmo.restante_da_serie(cena.w.redis, CONNECTION_ID, chat, cfg=cfg, agora=relogio) == 25.0
