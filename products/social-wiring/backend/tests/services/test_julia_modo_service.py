"""The ONE rule for when SW may speak first (`julia_modo_service`, owner 2026-12-01): only a `ligado`, not platform-killed Julia
opens a conversation; anything else -- `drenando`, `desligado`, the platform kill, an unreadable status, an unknown mode -- is
refused, fail closed. The wiring into each opener is pinned in their own test files; this is the rule on its own."""
from __future__ import annotations

import asyncio

import pytest
from noctusai_lib.testing import MockSupabaseClient

from app.clients.agents import AgentsTimeout, AgentStatus, FakeAgentsClient
from app.services import julia_modo_service as modo

ORG = "00000000-0000-4000-8000-000000000001"


def _status(modo_, plataforma=None) -> AgentStatus:
    return AgentStatus(agent_key="julia", nome="Julia", ativo=True, versao_ativa=1, provider="openai", model="m",
                       llm_configurado=True, modo=modo_, desligado_plataforma=plataforma)


class TestRegraDoModo:
    @pytest.mark.parametrize("modo_,plataforma,esperado", [
        ("ligado", None, None), ("ligado", False, None),
        ("drenando", None, ("julia_nao_ligada", "drenando")), ("desligado", None, ("julia_nao_ligada", "desligado")),
        ("ligado", True, ("julia_nao_ligada", "desligado_plataforma")), ("drenando", True, ("julia_nao_ligada", "desligado_plataforma")),
        (None, None, ("julia_nao_ligada", "modo_desconhecido")), ("outro", None, ("julia_nao_ligada", "modo_desconhecido")),
    ])
    def test_only_ligado_and_not_killed_speaks_first(self, modo_, plataforma, esperado):
        r = modo.recusa_do_status(_status(modo_, plataforma))
        assert (None if r is None else (r.status, r.motivo)) == esperado

    def test_the_status_is_read_live_from_agents(self):
        agents = FakeAgentsClient(status=_status("ligado"))
        assert asyncio.run(modo.recusa_para_falar_primeiro(agents, "julia")) is None
        assert agents.status_calls == ["julia"]

    @pytest.mark.parametrize("agents", [None, FakeAgentsClient(status_error=AgentsTimeout("down"))])
    def test_no_client_or_an_unreadable_status_is_agents_indisponivel(self, agents):
        r = asyncio.run(modo.recusa_para_falar_primeiro(agents, "julia"))
        assert r is not None and r.status == "agents_indisponivel"

    def test_the_read_never_raises(self):
        class Quebrado:
            async def agent_status(self, k):
                raise RuntimeError("boom")

        assert asyncio.run(modo.recusa_para_falar_primeiro(Quebrado(), "julia")).status == "agents_indisponivel"


class TestJaRecusado:
    def _db(self, *eventos):
        db = MockSupabaseClient()
        db.set_table_data("julia_eventos", [])
        for status, lead_id, tipo in eventos:
            db.table("julia_eventos").insert({
                "org_id": ORG, "tipo": tipo, "payload": {"status": status, "origem_lead_id": lead_id}}).execute()
        return db

    @pytest.mark.parametrize("status", ["julia_nao_ligada", "agents_indisponivel"])
    def test_a_recorded_refusal_of_the_same_lead_is_found(self, status):
        db = self._db((status, "L1", "primeiro_contato_portal"))
        assert modo.ja_recusado(db, ORG, "primeiro_contato_portal", "L1") is True

    def test_other_leads_other_statuses_and_other_event_types_are_not_a_refusal(self):
        db = self._db(("enviado", "L1", "primeiro_contato_portal"), ("julia_nao_ligada", "L2", "primeiro_contato_portal"),
                      ("julia_nao_ligada", "L3", "primeiro_contato_meta"))
        assert modo.ja_recusado(db, ORG, "primeiro_contato_portal", "L1") is False
        assert modo.ja_recusado(db, ORG, "primeiro_contato_portal", "L3") is False
        assert modo.ja_recusado(db, ORG, "primeiro_contato_portal", None) is False

    def test_an_unreadable_history_does_not_raise(self):
        class Quebrado:
            def table(self, *_):
                raise RuntimeError("boom")

        assert modo.ja_recusado(Quebrado(), ORG, "primeiro_contato_portal", "L1") is False


class TestRecusaDaConexao:
    """The rule for a sender that only knows the org + the connection id (the review ask, the visit notice)."""

    def _db(self, **linha):
        db = MockSupabaseClient()
        db.set_table_data("whatsapp_connections", [{"id": "C1", "org_id": ORG, **linha}])
        return db

    def test_reads_the_lines_own_agent_key_live(self):
        agents = FakeAgentsClient(status=_status("ligado"))
        assert asyncio.run(modo.recusa_da_conexao(agents, self._db(agente_leads_key="maya"), ORG, "C1")) is None
        assert agents.status_calls == ["maya"]

    def test_a_line_without_a_key_uses_the_default_agent(self):
        agents = FakeAgentsClient(status=_status("ligado"))
        assert asyncio.run(modo.recusa_da_conexao(agents, self._db(), ORG, "C1")) is None
        assert agents.status_calls == ["julia"]

    def test_not_ligada_is_refused(self):
        r = asyncio.run(modo.recusa_da_conexao(FakeAgentsClient(status=_status("drenando")), self._db(), ORG, "C1"))
        assert (r.status, r.motivo) == ("julia_nao_ligada", "drenando")

    @pytest.mark.parametrize("conn", [None, "OUTRA"])
    def test_no_or_unknown_line_fails_closed(self, conn):
        agents = FakeAgentsClient(status=_status("ligado"))
        r = asyncio.run(modo.recusa_da_conexao(agents, self._db(), ORG, conn))
        assert r.status == "agents_indisponivel" and agents.status_calls == []

    def test_an_unreadable_connection_fails_closed(self):
        class Quebrado:
            def table(self, *_):
                raise RuntimeError("boom")

        r = asyncio.run(modo.recusa_da_conexao(FakeAgentsClient(status=_status("ligado")), Quebrado(), ORG, "C1"))
        assert r.status == "agents_indisponivel"
