"""An agent WITHOUT a qualification standard (a base layer): the eval path runs it (no qualification tools, no scoring);
a production channel turn still refuses it."""
from __future__ import annotations

import asyncio
from uuid import UUID

from noctusai_lib.integrations.llm import FakeProvider

from app.qualificacao.models import ID_PADRAO_NULO, e_padrao_nulo, padrao_nulo
from app.studio.catalog import StoreKnowledgeCatalog
from app.studio.eval_driver import ThreadState
from app.studio.eval_driver_live import LiveEvalTurnDriver
from tests.channels.conftest import ORG_KEY
from tests.channels.test_julia_v2_e2e import say


def _sem_padrao(chan, publish=False):
    chan.seed_agent(publish=publish)
    d = chan.rt.studio.get_platform_definition("julia")
    from dataclasses import replace

    store = chan.rt.studio
    store._agents[(d.org_id, "julia")] = replace(d, padrao_qualificacao=None)  # the Fake's row: the definition declares none
    return d


def _driver(chan, provider):
    return LiveEvalTurnDriver(
        studio_store=chan.rt.studio, catalog=StoreKnowledgeCatalog(chan.rt.knowledge), padroes=chan.padroes,
        agent_key="julia", key_resolver=lambda provider_name, org: ORG_KEY, provider_impl=provider)


class TestSemPadrao:
    def test_the_null_standard_is_empty_and_marked(self):
        p = padrao_nulo()
        assert e_padrao_nulo(p) and p.id == ID_PADRAO_NULO and p.criterios == () and [e.conclusivo for e in p.estagios] == [False]

    def test_the_eval_driver_runs_an_agent_that_declares_no_standard(self, chan):
        _sem_padrao(chan)
        provider = FakeProvider(tool_responses=[say("Olá, tudo bem?")])
        out = asyncio.run(_driver(chan, provider).executar_turno(ThreadState(), "oi"))
        assert out.bolhas == ("Olá, tudo bem?",)
        assert out.estado.estagio == "sem_qualificacao" and out.estado.criterios == {}
        oferecidas = {t["function"]["name"] if isinstance(t, dict) and "function" in t else getattr(t, "name", str(t))
                      for c in provider.calls if c["method"] == "chat_with_tools" for t in (c.get("tools") or [])}
        assert not {"registrar_perfil", "avaliar_lead", "concluir_qualificacao"} & oferecidas

    def test_a_production_channel_turn_still_refuses_it(self, chan):
        _sem_padrao(chan, publish=True)
        resp = chan.turn()
        assert resp.status_code == 409 and resp.json()["code"] == "qualificacao_indisponivel"


class TestRascunhosBloqueados:
    """The mechanism eval reads the text compliance blocked on each attempt; a live channel turn never keeps it."""

    LINK = "Veja https://site-externo-qualquer.example/oferta e me diga o bairro?"

    def test_the_eval_driver_reports_each_blocked_attempt_with_its_number_and_rule_codes(self, chan):
        _sem_padrao(chan)
        provider = FakeProvider(tool_responses=[say(self.LINK), say(self.LINK)])
        out = asyncio.run(_driver(chan, provider).executar_turno(ThreadState(), "oi"))
        assert [t["tentativa"] for t in out.tentativas_bloqueadas] == [1, 2]
        assert all(self.LINK in t["texto"] and t["regras"] for t in out.tentativas_bloqueadas)

    def test_a_live_channel_turn_never_persists_or_logs_the_blocked_text(self, chan, caplog):
        chan.seed_agent()
        chan.use_provider(FakeProvider(tool_responses=[say(self.LINK), say(self.LINK)]))
        body = chan.turn().json()
        assert body["status"] == "handoff"
        assert "site-externo-qualquer" not in repr(body)
        assert "site-externo-qualquer" not in caplog.text
        assert not any("site-externo-qualquer" in repr(v.detalhe) for v in chan.conformidade.listar_violacoes(chan.org_id, chan.agent.id))
        rows = chan.rt.stores.messages.list(chan.org_id, UUID(body["thread_id"]), limite=50)
        assert not any("site-externo-qualquer" in (m.texto or "") for m in rows)
