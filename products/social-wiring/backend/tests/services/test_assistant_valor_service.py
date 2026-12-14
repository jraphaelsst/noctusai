"""The Assistant's value metric (migration 427): the two clocks, the three writers (idempotent, first-episode only), the hook points that
fire them, the fold into per-org numbers, and the migration's own guarantees. Seams: the mock DB; nothing of ours is patched."""
from __future__ import annotations

from datetime import date, datetime, time, timezone

import pytest

from noctusai_lib.testing.migrations import migration_path

from app.services import assistant_valor_service as svc
from app.services import julia_contatos_service as contatos
from app.services import julia_envio_service as envio

from tests.support.julia_world import CONNECTION_ID, LEAD_CHAT, ORG_ID, OTHER_ORG_ID, World

SP = svc.FUSO


def sp(y, mo, d, h=0, mi=0):
    return datetime(y, mo, d, h, mi, tzinfo=SP)


@pytest.fixture
def world() -> World:
    w = World()
    w.seed_connection()
    w.seed_chat()
    for t in ("julia_reengajamento_config", "julia_envio_regras", "julia_envio_politicas", "julia_envio_entregas", "leads", "julia_capi_eventos",
              "visitas", "roteiros", "cliente_membros", "atendimentos"):
        w.sw.set_table_data(t, [])
    return w


def _contato(world: World, chat: str = LEAD_CHAT) -> dict:
    return contatos.obter_ou_criar_contato(world.sw, org_id=ORG_ID, connection_id=CONNECTION_ID, chat_id=chat, telefone_e164="+5511988887777")


# ── the two clocks ──────────────────────────────────────────────────────────
class TestRelogios:
    def test_corrido_is_plain_elapsed_and_never_negative(self):
        assert svc.segundos_corridos(sp(2026, 12, 7, 10), sp(2026, 12, 7, 10, 5)) == 300
        assert svc.segundos_corridos(sp(2026, 12, 7, 10, 5), sp(2026, 12, 7, 10)) == 0

    def test_util_inside_the_window_equals_corrido(self):
        assert svc.segundos_uteis(sp(2026, 12, 7, 10), sp(2026, 12, 7, 10, 5), time(8), time(20), range(1, 8)) == 300

    def test_util_skips_the_night(self):
        # Mon 19:30 -> Tue 08:30: 30 min before closing + 30 min after opening
        assert svc.segundos_uteis(sp(2026, 12, 7, 19, 30), sp(2026, 12, 8, 8, 30), time(8), time(20), range(1, 8)) == 3600

    def test_util_skips_unserved_weekdays(self):
        # Fri 19:00 -> Mon 09:00 with Mon-Fri served: 1h Friday + 1h Monday
        assert svc.segundos_uteis(sp(2026, 12, 11, 19), sp(2026, 12, 14, 9), time(8), time(20), [1, 2, 3, 4, 5]) == 7200

    def test_util_is_zero_when_all_of_it_is_outside_the_window(self):
        assert svc.segundos_uteis(sp(2026, 12, 7, 21), sp(2026, 12, 8, 7), time(8), time(20), range(1, 8)) == 0

    def test_closing_is_exclusive_and_the_clock_is_sao_paulo_not_utc(self):
        utc = datetime(2026, 12, 7, 22, 59, tzinfo=timezone.utc)  # 19:59 in Sao Paulo
        assert svc.segundos_uteis(utc, datetime(2026, 12, 7, 23, 10, tzinfo=timezone.utc), time(8), time(20), range(1, 8)) == 60

    def test_a_span_longer_than_the_cap_is_unprovable_not_guessed(self):
        assert svc.segundos_uteis(sp(2024, 1, 1), sp(2026, 1, 1), time(8), time(20), range(1, 8)) is None


# ── the writers ─────────────────────────────────────────────────────────────
class TestEscritores:
    def test_lead_qualificado_is_written_once_per_contato_whatever_the_trigger(self, world):
        c = _contato(world)
        assert svc.registrar_lead_qualificado(world.sw, ORG_ID, c, gatilho="estagio_minimo", estagio="qualificado") is True
        assert svc.registrar_lead_qualificado(world.sw, ORG_ID, c, gatilho="lead_pronto", estagio="pronto") is False
        (ev,) = world.rows("assistant_valor_eventos")
        assert ev["tipo"] == "lead_qualificado" and ev["gatilho"] == "estagio_minimo" and ev["estagio"] == "qualificado"
        assert ev["org_id"] == ORG_ID and ev["contato_id"] == c["id"] and ev["chave"] == svc.chave_qualificado(c["id"])

    def test_an_unknown_trigger_or_kind_is_refused(self, world):
        with pytest.raises(ValueError):
            svc.registrar_lead_qualificado(world.sw, ORG_ID, _contato(world), gatilho="palpite")
        with pytest.raises(ValueError):
            svc.registrar_primeira_resposta(world.sw, ORG_ID, {"id": "i", "contato_id": "c"}, por="bot")

    def test_visita_confirmada_is_written_once_per_visit(self, world):
        c = _contato(world)
        visita = {"id": "00000000-0000-4000-8000-0000000000a1", "contato_id": c["id"], "inicio": "2026-12-14T13:00:00+00:00"}
        assert svc.registrar_visita_confirmada(world.sw, ORG_ID, visita, c) is True
        assert svc.registrar_visita_confirmada(world.sw, ORG_ID, visita, c) is False
        (ev,) = world.rows("assistant_valor_eventos")
        assert ev["tipo"] == "visita_confirmada" and ev["visita_id"] == visita["id"] and ev["agendada_para"] == visita["inicio"]

    def test_primeira_resposta_stores_the_raw_pair_and_both_clocks(self, world):
        c = _contato(world)
        contatos.abrir_interacao(world.sw, ORG_ID, c, agora=sp(2026, 12, 7, 19, 30))
        assert contatos.registrar_primeira_resposta(world.sw, ORG_ID, c["id"], por="agente", agora=sp(2026, 12, 8, 8, 30)) is True
        (ev,) = world.rows("assistant_valor_eventos")
        assert ev["tipo"] == "primeira_resposta" and ev["por"] == "agente"
        assert datetime.fromisoformat(ev["inicio_em"]) == sp(2026, 12, 7, 19, 30) and datetime.fromisoformat(ev["ocorrido_em"]) == sp(2026, 12, 8, 8, 30)
        assert ev["segundos_corridos"] == 13 * 3600 and ev["segundos_uteis"] == 3600  # default window 08:00-20:00, every day

    def test_the_orgs_own_hours_drive_the_util_clock(self, world):
        world.sw.set_table_data("julia_reengajamento_config", [
            {"org_id": ORG_ID, "horario_abertura": "09:00", "horario_fechamento": "18:00", "dias_atendimento": [1, 2, 3, 4, 5]}])
        c = _contato(world)
        contatos.abrir_interacao(world.sw, ORG_ID, c, agora=sp(2026, 12, 11, 17, 0))  # Friday 17:00
        contatos.registrar_primeira_resposta(world.sw, ORG_ID, c["id"], por="humano", agora=sp(2026, 12, 14, 10, 0))  # Monday 10:00
        (ev,) = world.rows("assistant_valor_eventos")
        assert ev["segundos_uteis"] == 2 * 3600  # 1h Friday + 1h Monday; the weekend does not count

    def test_only_the_first_episode_counts_and_each_kind_once(self, world):
        c = _contato(world)
        contatos.abrir_interacao(world.sw, ORG_ID, c, agora=sp(2026, 12, 1, 10))
        assert contatos.registrar_primeira_resposta(world.sw, ORG_ID, c["id"], por="agente", agora=sp(2026, 12, 1, 10, 1)) is True
        assert contatos.registrar_primeira_resposta(world.sw, ORG_ID, c["id"], por="agente", agora=sp(2026, 12, 1, 10, 2)) is False
        # the lead comes back a week later: a NEW episode, whose first reply is not "the first reply"
        world.sw.table("julia_interacoes").update({"encerrada_at": sp(2026, 12, 1, 11).isoformat()}).eq("contato_id", c["id"]).execute()
        contatos.abrir_interacao(world.sw, ORG_ID, c, agora=sp(2026, 12, 8, 10))
        assert contatos.registrar_primeira_resposta(world.sw, ORG_ID, c["id"], por="humano", agora=sp(2026, 12, 8, 10, 5)) is True  # the stamp
        assert [e["por"] for e in world.rows("assistant_valor_eventos")] == ["agente"]  # ...but no new metric fact

    def test_a_failing_write_never_raises_and_raises_the_visible_alert(self, world):
        class Quebrado:
            def __init__(self, inner):
                self._inner = inner

            def table(self, nome):
                if nome == svc.TABLE:
                    raise RuntimeError("db down")
                return self._inner.table(nome)

        assert svc.registrar_seguro(Quebrado(world.sw), ORG_ID, "assistant_valor_x", {"contato_id": "c"},
                                    lambda: svc.registrar_lead_qualificado(Quebrado(world.sw), ORG_ID, {"id": "c"}, gatilho="lead_pronto")) is False
        alertas = [e for e in world.rows("julia_eventos") if e["tipo"] == "supervisao_falha"]
        assert alertas and alertas[0]["payload"]["codigo"] == "assistant_valor_x"


# ── the hook points ─────────────────────────────────────────────────────────
class TestPontosDeDisparo:
    @pytest.mark.asyncio
    async def test_the_stage_decision_records_lead_qualificado_with_the_right_trigger(self, world):
        envio.substituir_regras(world.sw, ORG_ID, False, [{"operacao": "ambas", "estagio_minimo": "qualificado"}])
        c = _contato(world)
        await envio.enviar_por_estagio(world.sw, ORG_ID, c, estagio="perfil_basico", ordem=("novo", "perfil_basico", "qualificado"))
        assert world.rows("assistant_valor_eventos") == []  # below the minimum: not qualified, nothing recorded
        await envio.enviar_por_estagio(world.sw, ORG_ID, c, estagio="qualificado", ordem=("novo", "perfil_basico", "qualificado"))
        await envio.enviar_por_estagio(world.sw, ORG_ID, c, estagio="qualificado", concluido=True)
        (ev,) = world.rows("assistant_valor_eventos")
        assert ev["tipo"] == "lead_qualificado" and ev["gatilho"] == "estagio_minimo" and ev["estagio"] == "qualificado"

    @pytest.mark.asyncio
    async def test_lead_pronto_qualifies_even_without_an_org_rule(self, world):
        c = _contato(world)
        await envio.enviar_por_estagio(world.sw, ORG_ID, c, estagio="pronto", concluido=True)
        (ev,) = world.rows("assistant_valor_eventos")
        assert ev["gatilho"] == "lead_pronto"


# ── the fold ────────────────────────────────────────────────────────────────
def _ev(tipo, contato, **kw):
    return {"tipo": tipo, "contato_id": contato, "ocorrido_em": kw.pop("ocorrido_em", "2026-12-07T15:00:00+00:00"), **kw}


class TestCalcular:
    def test_counts_and_medians(self):
        evs = [
            _ev("lead_qualificado", "a", gatilho="estagio_minimo"), _ev("lead_qualificado", "b", gatilho="lead_pronto"),
            _ev("lead_qualificado", "c", gatilho="lead_pronto"),
            _ev("visita_confirmada", "a"),
            _ev("primeira_resposta", "a", por="agente", segundos_corridos=60, segundos_uteis=60),
            _ev("primeira_resposta", "b", por="agente", segundos_corridos=600, segundos_uteis=0),
            _ev("primeira_resposta", "c", por="humano", segundos_corridos=3600, segundos_uteis=None),
        ]
        r = svc.calcular(evs)
        assert r["leads_qualificados"] == {"total": 3, "estagio_minimo": 1, "lead_pronto": 2}
        assert r["visitas_confirmadas"] == {"total": 1}
        assert r["tempo_primeira_resposta"] == {"n": 3, "mediana_corrido_s": 600, "mediana_util_s": 30, "n_sem_util": 1, "por_agente": 2, "por_humano": 1}

    def test_the_first_reply_of_a_contato_is_the_earliest_of_either_kind(self):
        evs = [
            _ev("primeira_resposta", "a", por="humano", segundos_corridos=900, segundos_uteis=900, ocorrido_em="2026-12-07T15:15:00+00:00"),
            _ev("primeira_resposta", "a", por="agente", segundos_corridos=30, segundos_uteis=30, ocorrido_em="2026-12-07T15:00:30+00:00"),
        ]
        t = svc.calcular(evs)["tempo_primeira_resposta"]
        assert t["n"] == 1 and t["mediana_corrido_s"] == 30 and t["por_agente"] == 1 and t["por_humano"] == 0

    def test_empty_is_zero_and_null_not_a_fake_number(self):
        r = svc.calcular([])
        assert r["leads_qualificados"]["total"] == 0 and r["tempo_primeira_resposta"]["mediana_corrido_s"] is None

    def test_resumo_is_org_scoped_and_windowed_in_sao_paulo_days(self, world):
        def row(org, tipo, quando, **kw):
            return {"id": f"{tipo}{quando}{org}", "org_id": org, "tipo": tipo, "contato_id": "c", "ocorrido_em": quando, "chave": f"{tipo}{quando}{org}", **kw}

        world.sw.set_table_data(svc.TABLE, [
            row(ORG_ID, "lead_qualificado", "2026-12-01T02:59:00+00:00", gatilho="lead_pronto"),   # Nov 30 23:59 SP: before the window
            row(ORG_ID, "lead_qualificado", "2026-12-01T03:00:00+00:00", gatilho="lead_pronto"),   # Dec 1 00:00 SP: in
            row(ORG_ID, "lead_qualificado", "2026-12-08T02:59:00+00:00", gatilho="lead_pronto"),   # Dec 7 23:59 SP: in (ate inclusive)
            row(ORG_ID, "lead_qualificado", "2026-12-08T03:00:00+00:00", gatilho="lead_pronto"),   # Dec 8 00:00 SP: out
            row(OTHER_ORG_ID, "lead_qualificado", "2026-12-05T12:00:00+00:00", gatilho="lead_pronto"),
        ])
        r = svc.resumo(world.sw, ORG_ID, date(2026, 12, 1), date(2026, 12, 7))
        assert r["leads_qualificados"]["total"] == 2 and r["org_id"] == ORG_ID and r["fuso"] == "America/Sao_Paulo"

    def test_the_window_defaults_and_limits(self):
        assert svc.janela(None, None, hoje=date(2026, 12, 11)) == (date(2026, 11, 12), date(2026, 12, 11))
        with pytest.raises(ValueError, match="janela_invertida"):
            svc.janela(date(2026, 12, 2), date(2026, 12, 1))
        with pytest.raises(ValueError, match="janela_longa_demais"):
            svc.janela(date(2025, 1, 1), date(2026, 12, 1))


# ── the visit OUTCOME (realizada / nao_realizada) and the attendance rate ───
LEAD = "00000000-0000-4000-8000-00000000000a"
LEAD2 = "00000000-0000-4000-8000-00000000000b"


def _conf(lead, quando, **kw):
    return _ev("visita_confirmada", "c-" + str(lead), lead_id=lead, ocorrido_em=quando, **kw)


def _des(tipo, lead, quando, motivo=None):
    return _ev(tipo, None, lead_id=lead, ocorrido_em=quando, nao_realizada_motivo=motivo)


class TestDesfechosDaVisita:
    def test_the_motivo_of_each_status(self):
        assert svc.motivo_do_status("nao_compareceu", None) == "cliente_nao_compareceu"
        assert svc.motivo_do_status("cancelada", "imovel_indisponivel") == "imovel_indisponivel"
        assert svc.motivo_do_status("cancelada", "algo_fora_da_lista") == "outro"
        assert svc.motivo_do_status("realizada", None) is None and svc.motivo_do_status("reagendada", None) is None

    def test_realizada_and_nao_realizada_are_written_with_the_lead_and_the_motivo(self, world):
        world.sw.set_table_data("atendimentos", [{"id": "at1", "org_id": ORG_ID, "lead_id": LEAD}])
        assert svc.registrar_desfecho_visita(world.sw, ORG_ID, "v1", "at1", "realizada") is True
        assert svc.registrar_desfecho_visita(world.sw, ORG_ID, "v2", "at1", "cancelada", cancelada_motivo="cliente_desistiu") is True
        assert svc.registrar_desfecho_visita(world.sw, ORG_ID, "v3", "at1", "nao_compareceu") is True
        a, b, c = world.rows("assistant_valor_eventos")
        assert (a["tipo"], a["lead_id"], a["nao_realizada_motivo"]) == ("visita_realizada", LEAD, None)
        assert (b["tipo"], b["nao_realizada_motivo"]) == ("visita_nao_realizada", "cliente_desistiu")
        assert c["nao_realizada_motivo"] == "cliente_nao_compareceu"

    def test_one_outcome_per_visit_the_first_stands(self, world):
        world.sw.set_table_data("atendimentos", [{"id": "at1", "org_id": ORG_ID, "lead_id": LEAD}])
        assert svc.registrar_desfecho_visita(world.sw, ORG_ID, "v1", "at1", "realizada") is True
        assert svc.registrar_desfecho_visita(world.sw, ORG_ID, "v1", "at1", "realizada") is False
        assert svc.registrar_desfecho_visita(world.sw, ORG_ID, "v1", "at1", "nao_compareceu") is False  # a correction is not a second event
        assert len(world.rows("assistant_valor_eventos")) == 1

    def test_pendente_and_reagendada_record_nothing_and_a_leadless_atendimento_is_still_a_fact(self, world):
        world.sw.set_table_data("atendimentos", [{"id": "at1", "org_id": ORG_ID, "lead_id": LEAD}, {"id": "at2", "org_id": ORG_ID, "lead_id": None}])
        assert svc.registrar_desfecho_visita(world.sw, ORG_ID, "v1", "at1", "pendente") is False
        assert svc.registrar_desfecho_visita(world.sw, ORG_ID, "v1", "at1", "reagendada") is False
        assert world.rows("assistant_valor_eventos") == []
        assert svc.registrar_desfecho_visita(world.sw, ORG_ID, "v2", "at2", "realizada") is True
        (e,) = world.rows("assistant_valor_eventos")
        assert e["lead_id"] is None and e["atendimento_id"] == "at2"

    def test_the_cohort_resolves_each_confirmation_by_lead_and_leaves_the_rest_pending(self):
        evs = [
            _conf(LEAD, "2026-12-02T12:00:00+00:00"), _conf(LEAD2, "2026-12-03T12:00:00+00:00"), _conf(None, "2026-12-04T12:00:00+00:00"),
            _conf(LEAD, "2026-12-05T12:00:00+00:00"),
        ]
        des = [_des("visita_realizada", LEAD, "2026-12-04T12:00:00+00:00"), _des("visita_nao_realizada", LEAD2, "2026-12-09T12:00:00+00:00", "cliente_nao_compareceu")]
        r = svc.calcular(evs, des)["visitas_resultado"]
        # LEAD's single outcome resolves its FIRST confirmation only (an outcome is never counted twice); the second is pending; no-lead is pending
        assert r["confirmadas"] == 4 and r["realizadas"] == 1 and r["pendentes"] == 2
        assert r["nao_realizadas"]["total"] == 1 and r["nao_realizadas"]["por_motivo"]["cliente_nao_compareceu"] == 1
        assert r["taxa_comparecimento"] == 0.25

    def test_an_outcome_before_the_confirmation_does_not_resolve_it(self):
        r = svc.calcular([_conf(LEAD, "2026-12-05T12:00:00+00:00")], [_des("visita_realizada", LEAD, "2026-12-01T12:00:00+00:00")])["visitas_resultado"]
        assert r["realizadas"] == 0 and r["pendentes"] == 1 and r["taxa_comparecimento"] == 0.0

    def test_no_confirmation_has_no_rate_not_a_fake_zero(self):
        r = svc.calcular([])["visitas_resultado"]
        assert r["confirmadas"] == 0 and r["taxa_comparecimento"] is None
        assert all(v == 0 for v in r["nao_realizadas"]["por_motivo"].values())

    def test_the_period_totals_count_outcomes_recorded_in_the_period(self):
        evs = [_des("visita_realizada", LEAD, "2026-12-04T12:00:00+00:00"), _des("visita_nao_realizada", LEAD2, "2026-12-05T12:00:00+00:00", "outro")]
        r = svc.calcular(evs)["visitas_desfechos_no_periodo"]
        assert r["realizadas"] == 1 and r["nao_realizadas"] == {"total": 1, "por_motivo": {"cliente_nao_compareceu": 0, "cliente_desistiu": 0, "imovel_indisponivel": 0, "outro": 1}}

    def test_resumo_resolves_a_confirmation_by_an_outcome_after_the_window(self, world):
        def row(tipo, quando, **kw):
            return {"id": f"{tipo}{quando}", "org_id": ORG_ID, "tipo": tipo, "contato_id": None, "ocorrido_em": quando, "chave": f"{tipo}{quando}", **kw}

        world.sw.set_table_data(svc.TABLE, [
            row("visita_confirmada", "2026-12-05T12:00:00+00:00", contato_id="c", lead_id=LEAD, visita_id="j1"),
            row("visita_realizada", "2026-12-09T12:00:00+00:00", lead_id=LEAD, visita_id="v1"),   # AFTER the window (ate = Dec 7)
        ])
        r = svc.resumo(world.sw, ORG_ID, date(2026, 12, 1), date(2026, 12, 7))
        assert r["visitas_resultado"]["realizadas"] == 1 and r["visitas_resultado"]["taxa_comparecimento"] == 1.0
        assert r["visitas_desfechos_no_periodo"]["realizadas"] == 0  # the outcome itself happened outside the window


class TestAtribuicao:
    """Migration 427: each event is attributed, at write time, to whoever owned THAT step (never to the lead's first visit for every stage)."""

    ORIGEM, CORRETOR, RESP, MEMBRO_A, MEMBRO_B, DONO = ("0000000%d-0000-4000-8000-000000000000" % i for i in (1, 2, 3, 4, 5, 6))

    def _lead(self, world):
        world.sw.set_table_data("leads", [{"id": LEAD, "org_id": ORG_ID, "origem_id": self.ORIGEM, "corretor_id": self.CORRETOR, "codigo_imovel": "ONE1"}])

    def test_lead_stages_carry_the_leads_corretor_origem_and_imovel(self, world):
        self._lead(world)
        c = {**_contato(world), "lead_id": LEAD}
        svc.registrar_lead_qualificado(world.sw, ORG_ID, c, gatilho="lead_pronto")
        (a,) = world.rows("assistant_valor_eventos")
        assert (a["atribuicao"], a["origem_id"], a["corretor_ids"], a["imovel_codigo"], a["responsavel_user_id"]) == (
            "lead", self.ORIGEM, [self.CORRETOR], "ONE1", None)

    def test_a_julia_visit_is_attributed_to_its_responsible_not_to_the_leads_corretor(self, world):
        self._lead(world)
        c = {**_contato(world), "lead_id": LEAD}
        svc.registrar_visita_confirmada(world.sw, ORG_ID, {"id": "00000000-0000-4000-8000-0000000000a1", "contato_id": c["id"], "codigo_imovel": "ONE9",
                                                          "responsavel_user_id": self.RESP, "inicio": "2026-12-14T13:00:00+00:00"}, c)
        (b,) = world.rows("assistant_valor_eventos")
        assert (b["atribuicao"], b["responsavel_user_id"], b["corretor_ids"], b["imovel_codigo"], b["origem_id"]) == (
            "visita_julia", self.RESP, [], "ONE9", self.ORIGEM)

    def _crm(self, world, *, lead=LEAD, membros=True):
        world.sw.set_table_data("atendimentos", [{"id": "at1", "org_id": ORG_ID, "lead_id": lead, "cliente_id": "cli1"}])
        world.sw.set_table_data("visitas", [{"id": "v1", "org_id": ORG_ID, "codigo": "ONE7", "roteiro_id": "r1"}])
        world.sw.set_table_data("roteiros", [{"id": "r1", "org_id": ORG_ID, "gerado_por": self.DONO, "criado_por": self.RESP}])
        world.sw.set_table_data("cliente_membros", [
            {"org_id": ORG_ID, "cliente_id": "cli1", "lead_corretor_id": self.MEMBRO_A},
            {"org_id": ORG_ID, "cliente_id": "cli1", "lead_corretor_id": self.MEMBRO_B}] if membros else [])

    def test_a_crm_visit_outcome_is_attributed_to_the_cards_brokers_and_the_roteiros_owner(self, world):
        self._lead(world)
        self._crm(world)
        svc.registrar_desfecho_visita(world.sw, ORG_ID, "v1", "at1", "realizada")
        (e,) = world.rows("assistant_valor_eventos")
        assert (e["atribuicao"], e["corretor_ids"], e["responsavel_user_id"], e["imovel_codigo"], e["origem_id"], e["atendimento_id"]) == (
            "visita_crm", [self.MEMBRO_A, self.MEMBRO_B], self.DONO, "ONE7", self.ORIGEM, "at1")
        assert self.CORRETOR not in e["corretor_ids"] and e.get("proposta_id") is None

    def test_a_crm_visit_without_lead_or_members_is_recorded_with_what_is_known(self, world):
        self._crm(world, lead=None, membros=False)
        assert svc.registrar_desfecho_visita(world.sw, ORG_ID, "v1", "at1", "nao_compareceu") is True
        (e,) = world.rows("assistant_valor_eventos")
        assert e["lead_id"] is None and e["corretor_ids"] == [] and e["responsavel_user_id"] == self.DONO and e["origem_id"] is None

    def test_unknown_lead_leaves_the_keys_empty(self, world):
        c = {**_contato(world), "lead_id": None}
        svc.registrar_lead_qualificado(world.sw, ORG_ID, c, gatilho="lead_pronto")
        (e,) = world.rows("assistant_valor_eventos")
        assert e["origem_id"] is None and e["corretor_ids"] == [] and e["imovel_codigo"] is None


# ── the migration ───────────────────────────────────────────────────────────
class TestMigracao:
    def _sql(self) -> str:
        from pathlib import Path

        root = Path(__file__).resolve().parents[2]
        return migration_path(root, "assistant_valor_eventos").read_text()

    def test_tier_rls_grants_and_append_only(self):
        sql = self._sql()
        assert "COMMENT ON TABLE social_wiring.assistant_valor_eventos IS 'tier:org'" in sql
        assert "ENABLE ROW LEVEL SECURITY" in sql
        assert "REVOKE ALL ON social_wiring.assistant_valor_eventos FROM PUBLIC, anon, authenticated" in sql
        assert "BEFORE UPDATE OR DELETE ON social_wiring.assistant_valor_eventos" in sql
        assert "BEFORE TRUNCATE ON social_wiring.assistant_valor_eventos" in sql
        # the only definer functions are the seed fact-log render's guard + LGPD erasure, both revoked from the public roles
        assert "-- fact-log-config: " in sql
        assert "REVOKE ALL ON FUNCTION social_wiring.assistant_valor_eventos_erase_subject(UUID, JSONB, TEXT, UUID) FROM PUBLIC, anon, authenticated" in sql

    def test_the_closed_vocabularies_match_the_code(self):
        sql = self._sql()
        for tipo in svc.TIPOS:
            assert f"'{tipo}'" in sql
        for v in (*svc.GATILHOS, *svc.POR, *svc.MOTIVOS_NAO_REALIZADA):
            assert f"'{v}'" in sql
        for col in ("origem_id", "corretor_ids", "responsavel_user_id", "imovel_codigo", "proposta_id", "atendimento_id"):
            assert col in sql
        for a in svc.ATRIBUICOES:
            assert f"'{a}'" in sql
        assert "'fechamento'" not in sql  # a closed deal is card_hub's deal-lifecycle fact, not an event of this table
