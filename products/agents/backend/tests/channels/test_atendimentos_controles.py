"""Services (atendimentos) of one lead conversation: a lead who writes to a conversation handed to the team is answered
in a NEW service unless someone from the team wrote in the last 24 h. Real ``aplicar_controles`` over the Fake stores
(no patching of our own code) + the pure ``decidir`` decision table, exhaustive over state x team activity x trigger."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from itertools import product
from uuid import UUID, uuid4

import pytest

from app.channels.atendimentos import (
    JANELA_EQUIPE_PADRAO,
    derivar_atendimentos,
    entrega_a_equipe,
    motivo_do_reinicio,
)
from app.channels.controles import (
    ControleIndisponivel,
    LeadIdentidade,
    ParticipanteView,
    ThreadView,
    aplicar_controles,
    decidir,
)
from app.stores.agent_controles import FakeAgentControleStore
from app.stores.conversations import FakeConversationStore
from app.stores.messages import FakeMessageStore
from app.stores.threads import FakeThreadStore

ORG = UUID(int=1)
JULIA = UUID(int=11)
OUTRO = UUID(int=12)
REF = {"connection_id": str(UUID(int=77)), "chat_id": "chat-1"}
LEAD = LeadIdentidade(ref="contato-1")
AGORA = datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc)
#: The Fake stores stamp their events with the real clock: the end-to-end tests run "25 h after" it so the hand-off the
#: test makes is already older than the window, unless the test says otherwise.
T0 = datetime.now(timezone.utc)


class World:
    def __init__(self) -> None:
        self.controles = FakeAgentControleStore()
        self.conversations = FakeConversationStore()
        self.messages = FakeMessageStore()
        self.threads = FakeThreadStore(self.conversations)
        self.controles.set(ORG, JULIA, modo="ligado", dreno_inatividade_dias=None)
        self.agora = T0 + JANELA_EQUIPE_PADRAO + timedelta(hours=1)

    def thread(self):
        ref = self.threads.upsert_lead_ref(ORG, "contato-1").id
        t = self.conversations.create_channel(ORG, JULIA, "whatsapp", REF, None, lead_ref_id=ref)
        self.threads.add_participante(ORG, t.id, JULIA)
        return t

    def mover(self, t, para, *, ator="agente", motivo=None, de=("ativo",)):
        assert self.threads.transicionar(ORG, t.id, JULIA, de=de, para=para, ator_tipo=ator, motivo=motivo)

    def equipe_escreveu(self, t, *, ha: timedelta):
        rec = self.messages.add(ORG, t.id, "humano", "mensagem da equipe", autor_user_id=uuid4())
        self.messages._rows[(ORG, t.id)][-1]["created_at"] = self.agora - ha
        return rec

    def run(self, gatilho="mensagem", **kw):
        return aplicar_controles(
            org_id=ORG, agent_id=JULIA, gatilho=gatilho, channel="whatsapp", channel_ref=REF,
            controles=self.controles, conversations=self.conversations, threads=self.threads,
            lead=LEAD, messages=kw.pop("messages", self.messages), agora=kw.pop("agora", self.agora), **kw)


@pytest.fixture
def w() -> World:
    return World()


# ── the owner's rule, end to end ───────────────────────────────────────────


@pytest.mark.parametrize("estado,motivo", [("concluido", "qualificacao_concluida"), ("transferido", "pedido_humano")])
def test_handed_over_with_nobody_from_the_team_in_24h_opens_a_new_service_and_names_it(w, estado, motivo):
    t = w.thread()
    w.mover(t, estado, motivo=motivo)
    res = w.run()
    assert res.prosseguir and res.participante.estado == "ativo" and res.decisao.novo_atendimento == 2
    ev = w.threads.list_eventos(ORG, t.id)[-1]
    assert (ev.de, ev.para, ev.ator_tipo, ev.motivo) == (estado, "ativo", "sistema", f"novo_atendimento:2:{estado}")


def test_a_team_message_older_than_24h_does_not_hold_her_back(w):
    t = w.thread()
    w.mover(t, "concluido", motivo="qualificacao_concluida")
    w.equipe_escreveu(t, ha=JANELA_EQUIPE_PADRAO + timedelta(minutes=1))
    assert w.run().prosseguir


def test_the_hand_off_moment_is_one_of_the_two_clocks(w):
    t = w.thread()
    w.mover(t, "concluido", motivo="qualificacao_concluida")
    entrega = w.threads.list_eventos(ORG, t.id)[-1].created_at
    quase = w.run(agora=entrega + JANELA_EQUIPE_PADRAO - timedelta(minutes=1))
    assert not quase.prosseguir and quase.decisao.notificar_equipe
    assert w.run(agora=entrega + JANELA_EQUIPE_PADRAO).prosseguir  # exactly 24 h: the team's time is up


def test_the_last_team_message_is_the_other_clock_and_restarts_the_count(w):
    t = w.thread()
    w.mover(t, "concluido", motivo="qualificacao_concluida")
    entrega = w.threads.list_eventos(ORG, t.id)[-1].created_at
    w.agora = entrega + timedelta(hours=30)
    w.equipe_escreveu(t, ha=timedelta(hours=23, minutes=59))  # the team wrote at +6h01: its 24 h run to +30h01
    assert not w.run().prosseguir
    assert w.run(agora=entrega + timedelta(hours=6, minutes=1) + JANELA_EQUIPE_PADRAO).prosseguir  # exactly 24 h after it


def test_a_team_message_inside_24h_keeps_her_silent_stores_the_message_and_asks_to_notify(w):
    t = w.thread()
    w.mover(t, "concluido", motivo="qualificacao_concluida")
    w.equipe_escreveu(t, ha=JANELA_EQUIPE_PADRAO - timedelta(minutes=1))
    res = w.run()
    assert not res.prosseguir and res.status == "conversa_com_outro_responsavel"
    assert res.decisao.persistir_inbound and res.decisao.notificar_equipe
    assert res.participante.estado == "concluido" and len(w.threads.list_eventos(ORG, t.id)) == 2


def test_a_hand_off_pause_reopens_but_a_person_s_toggle_pause_never_does(w):
    t = w.thread()
    w.mover(t, "pausado", ator="agente", motivo="pedido_humano")
    res = w.run()
    assert res.prosseguir and res.decisao.transicao.de == ("pausado",)
    assert w.threads.list_eventos(ORG, t.id)[-1].motivo == "novo_atendimento:2:pausado"
    # now the SAME lead, a different conversation: the toggle
    w2 = World()
    t2 = w2.thread()
    w2.mover(t2, "pausado", ator="usuario", motivo="toggle_sw")
    res2 = w2.run()
    assert res2.status == "conversa_pausada" and not res2.decisao.notificar_equipe
    assert res2.participante.estado == "pausado"


def test_a_takeover_pause_counts_as_a_hand_off_and_notifies_when_the_team_is_active(w):
    t = w.thread()
    w.mover(t, "pausado", ator="usuario", motivo="atendente_assumiu")
    w.equipe_escreveu(t, ha=timedelta(hours=1))
    res = w.run()
    assert res.status == "conversa_pausada" and res.decisao.notificar_equipe


def test_a_security_hand_off_is_not_a_service_handed_to_the_team(w):
    t = w.thread()
    w.mover(t, "pausado", ator="agente", motivo="seguranca")
    assert w.run().status == "conversa_pausada"


def test_the_third_service_is_numbered_three(w):
    t = w.thread()
    w.mover(t, "concluido", motivo="qualificacao_concluida")
    assert w.run().decisao.novo_atendimento == 2
    w.mover(t, "encerrado", ator="sistema", motivo="inatividade")
    res = w.run()
    assert res.decisao.novo_atendimento == 3
    assert w.threads.list_eventos(ORG, t.id)[-1].motivo == "novo_atendimento:3:encerrado"


def test_an_unreadable_team_history_fails_closed(w):
    t = w.thread()
    w.mover(t, "concluido", motivo="qualificacao_concluida")

    class Quebrado(FakeMessageStore):
        def ultima_humano_em(self, org_id, conversation_id):
            raise RuntimeError("down")

    with pytest.raises(ControleIndisponivel):
        w.run(messages=Quebrado())
    with pytest.raises(ControleIndisponivel):  # no message store at all is just as unreadable
        w.run(messages=None)
    assert w.threads.get_participante(ORG, t.id, JULIA).estado == "concluido"


def test_the_lead_opt_out_beats_the_reopen(w):
    t = w.thread()
    w.mover(t, "concluido", motivo="qualificacao_concluida")
    w.threads.registrar_opt_out(ORG, "contato-1")
    assert w.run().status == "lead_opt_out"


def test_another_active_agent_beats_the_reopen(w):
    t = w.thread()
    w.mover(t, "transferido", motivo="pedido_humano")
    w.threads.add_participante(ORG, t.id, OUTRO)
    assert w.run().status == "conversa_com_outro_agente"


@pytest.mark.parametrize("modo,status", [("desligado", "agente_desligado"), ("drenando", "conversa_com_outro_responsavel")])
def test_off_and_draining_never_open_a_service(w, modo, status):
    t = w.thread()
    w.mover(t, "concluido", motivo="qualificacao_concluida")
    w.controles.set(ORG, JULIA, modo=modo, dreno_inatividade_dias=None)
    res = w.run()
    assert res.status == status and res.participante.estado == "concluido"


def test_testing_mode_keeps_precedence_over_the_reopen(w):
    t = w.thread()
    w.mover(t, "concluido", motivo="qualificacao_concluida")
    w.controles.set_contatos_permitidos(ORG, JULIA, numeros=["+5511900000000"])
    res = w.run(contact={"phone_e164": "+5511911111111"})
    assert res.status == "restrito_avaliacao" and res.participante.estado == "concluido"


# ── services derived from the events ───────────────────────────────────────


def test_services_are_derived_from_the_events_with_start_end_reason_and_number(w):
    t = w.thread()
    w.mover(t, "concluido", motivo="qualificacao_concluida")
    w.run()  # opens service 2
    w.mover(t, "pausado", ator="agente", motivo="pedido_humano")
    w.mover(t, "ativo", ator="usuario", motivo="toggle_sw", de=("pausado",))  # a person resumes: service 3
    svc = derivar_atendimentos(w.threads.list_eventos(ORG, t.id), JULIA)
    assert [(a.numero, a.abertura, a.motivo_fim, a.estado_fim) for a in svc] == [
        (1, "novo_lead", "qualificacao_concluida", "concluido"),
        (2, "concluido", "pedido_humano", "pausado"),
        (3, "pausado", None, None),
    ]
    assert svc[-1].fim is None and svc[0].fim is not None and svc[0].fim <= svc[1].inicio


def test_a_toggle_pause_inside_a_service_does_not_end_it(w):
    t = w.thread()
    w.mover(t, "pausado", ator="usuario", motivo="toggle_sw")
    w.mover(t, "ativo", ator="usuario", motivo="toggle_sw", de=("pausado",))
    svc = derivar_atendimentos(w.threads.list_eventos(ORG, t.id), JULIA)
    assert [(a.numero, a.fim) for a in svc] == [(1, None)]


def test_other_agents_events_are_not_this_agents_services(w):
    t = w.thread()
    w.threads.transicionar(ORG, t.id, JULIA, de=["ativo"], para="transferido", ator_tipo="agente", motivo="pedido_humano")
    w.threads.add_participante(ORG, t.id, OUTRO)
    assert len(derivar_atendimentos(w.threads.list_eventos(ORG, t.id), JULIA)) == 1
    assert len(derivar_atendimentos(w.threads.list_eventos(ORG, t.id), OUTRO)) == 1


@pytest.mark.parametrize("ator,motivo,esperado", [
    ("agente", "pedido_humano", True), ("agente", "qualificacao_concluida", True), ("agente", "seguranca", False),
    ("usuario", "atendente_assumiu", True), ("usuario", "toggle_sw", False), ("usuario", None, False),
    ("token", None, False), ("sistema", "inatividade", False),
])
def test_what_is_a_hand_off_pause_is_told_by_the_recorded_actor_and_motivo(ator, motivo, esperado):
    assert entrega_a_equipe(ator, motivo) is esperado


def test_the_reopen_motivo_names_service_and_previous_state():
    assert motivo_do_reinicio(4, "concluido") == "novo_atendimento:4:concluido"


# ── the pure decision table: every state x team activity x trigger x mode ──


EQUIPE = {"nunca": None, "recente": AGORA - timedelta(hours=2), "no_limite": AGORA - JANELA_EQUIPE_PADRAO,
          "antiga": AGORA - timedelta(days=3)}
ESTADOS = [
    ("ativo", False), ("pausado", False), ("pausado", True), ("concluido", False), ("transferido", False),
    ("encerrado", False),
]


@pytest.mark.parametrize(
    "modo,estado_entrega,equipe,gatilho",
    [(m, se, e, g) for m, se, e, g in product(
        ["ligado", "drenando", "desligado"], ESTADOS, EQUIPE, ["mensagem", "reengajamento"])],
)
def test_every_state_by_team_activity_by_trigger_row(modo, estado_entrega, equipe, gatilho):
    estado, entrega = estado_entrega
    thread = ThreadView(ultima_mensagem_lead_em=AGORA - timedelta(hours=1), ultima_mensagem_equipe_em=EQUIPE[equipe])
    part = ParticipanteView(estado, AGORA - timedelta(days=5), AGORA - timedelta(days=2) if estado != "ativo" else None,
                            entrega_a_equipe=entrega, atendimentos=1)
    d = decidir(modo, thread, part, gatilho, AGORA)
    if gatilho == "reengajamento":
        assert d.status == ("normal" if (estado == "ativo" and modo != "desligado") else "reengajamento_ignorado")
        assert not d.notificar_equipe and d.novo_atendimento is None
        return
    if modo == "desligado":
        assert (d.status, d.executar_llm, d.persistir_inbound, d.transicao) == ("agente_desligado", False, True, None)
        return
    entregue = estado in ("concluido", "transferido") or (estado == "pausado" and entrega)
    equipe_ativa = EQUIPE[equipe] is not None and AGORA - EQUIPE[equipe] < JANELA_EQUIPE_PADRAO
    if estado == "ativo":
        assert d.status == "normal" and d.transicao is None and d.novo_atendimento is None
    elif estado == "pausado" and not entrega:
        assert d.status == "conversa_pausada" and not d.executar_llm and not d.notificar_equipe and d.transicao is None
    elif modo == "drenando":
        assert not d.executar_llm and d.transicao is None and not d.notificar_equipe
    elif estado == "encerrado":
        assert d.status == "normal" and d.novo_atendimento == 2 and d.transicao.para == "ativo"
    elif entregue and equipe_ativa:
        assert not d.executar_llm and d.notificar_equipe and d.persistir_inbound and d.transicao is None
        assert d.status == ("conversa_pausada" if estado == "pausado" else "conversa_com_outro_responsavel")
    else:
        assert d.status == "normal" and d.executar_llm and d.novo_atendimento == 2
        assert d.transicao.de == (estado,) and d.transicao.motivo == f"novo_atendimento:2:{estado}"


def test_the_window_is_a_parameter_not_a_literal():
    thread = ThreadView(ultima_mensagem_lead_em=AGORA, ultima_mensagem_equipe_em=AGORA - timedelta(hours=30))
    part = ParticipanteView("concluido", AGORA - timedelta(days=5), AGORA - timedelta(days=2))
    assert decidir("ligado", thread, part, "mensagem", AGORA).executar_llm
    assert not decidir("ligado", thread, part, "mensagem", AGORA, janela_equipe=timedelta(hours=48)).executar_llm


def test_the_hand_off_moment_starts_the_teams_clock():
    thread = ThreadView(ultima_mensagem_lead_em=AGORA, ultima_mensagem_equipe_em=None)
    part = ParticipanteView("concluido", AGORA - timedelta(days=5), AGORA - timedelta(minutes=5),
                            desde=AGORA - timedelta(minutes=5))
    d = decidir("ligado", thread, part, "mensagem", AGORA)
    assert not d.executar_llm and d.notificar_equipe  # the hand-off moment starts the team's 24 h
    later = ParticipanteView("concluido", AGORA - timedelta(days=5), AGORA - timedelta(hours=25), desde=AGORA - timedelta(hours=25))
    assert decidir("ligado", thread, later, "mensagem", AGORA).executar_llm


def test_a_kill_switch_or_unreadable_flag_beats_everything():
    thread = ThreadView(ultima_mensagem_lead_em=AGORA)
    part = ParticipanteView("concluido", AGORA, AGORA)
    assert decidir("ligado", thread, part, "mensagem", AGORA, desligado_plataforma=True).status == "agente_desligado_plataforma"
    assert decidir("ligado", thread, part, "mensagem", AGORA, desligado_plataforma=None).http_status == 503
    assert decidir("ligado", thread, part, "mensagem", AGORA, modo_avaliacao=None).http_status == 503


# ── she never starts it: no re-engagement after a hand-off ─────────────────


def test_a_service_reopened_after_a_hand_off_gets_no_follow_up_but_a_never_handed_off_lead_still_does(w):
    t = w.thread()
    assert w.run("reengajamento").status == "normal"  # never handed off: follow-ups are as they were
    w.mover(t, "concluido", motivo="qualificacao_concluida")
    assert w.run("reengajamento").status == "reengajamento_ignorado"  # handed to the team: not active
    assert w.run().prosseguir  # the lead writes after the window: a new service opens, she answers
    assert w.threads.get_participante(ORG, t.id, JULIA).estado == "ativo"
    assert w.run("reengajamento").status == "reengajamento_ignorado"  # reopened after a hand-off: only the lead reopens


def test_a_service_reopened_out_of_an_ended_conversation_is_not_a_hand_off_and_keeps_its_follow_ups(w):
    t = w.thread()
    w.mover(t, "encerrado", ator="sistema", motivo="inatividade")
    assert w.run().prosseguir
    assert w.run("reengajamento").status == "normal"


def test_a_lead_handed_to_the_team_once_never_gets_a_follow_up_however_the_later_services_ended(w):
    t = w.thread()
    w.mover(t, "concluido", motivo="qualificacao_concluida")
    assert w.run().prosseguir  # service 2, reopened after the hand-off
    w.mover(t, "encerrado", ator="sistema", motivo="inatividade")
    assert w.run().prosseguir  # service 3, reopened out of `encerrado`: the hand-off of service 1 still counts
    assert w.run("reengajamento").status == "reengajamento_ignorado"


def test_a_hand_off_pause_somebody_resumed_still_blocks_the_follow_ups(w):
    t = w.thread()
    w.mover(t, "pausado", ator="usuario", motivo="atendente_assumiu")
    w.mover(t, "ativo", ator="usuario", motivo="retomado", de=("pausado",))
    assert w.run("reengajamento").status == "reengajamento_ignorado"


def test_an_expired_timed_pause_does_not_lift_the_follow_up_block():
    part = ParticipanteView("pausado", AGORA - timedelta(days=5), AGORA - timedelta(days=2),
                            AGORA - timedelta(hours=1), ja_entregue=True)
    thread = ThreadView(ultima_mensagem_lead_em=AGORA - timedelta(hours=2))
    assert decidir("ligado", thread, part, "reengajamento", AGORA).status == "reengajamento_ignorado"


def test_the_single_switch_lifts_it_later(monkeypatch):
    from app.channels import controles

    part = ParticipanteView("ativo", AGORA - timedelta(days=5), ja_entregue=True)
    thread = ThreadView(ultima_mensagem_lead_em=AGORA)
    assert decidir("ligado", thread, part, "reengajamento", AGORA).status == "reengajamento_ignorado"
    monkeypatch.setattr(controles, "REENGAJAR_APOS_ENTREGA", True)
    assert decidir("ligado", thread, part, "reengajamento", AGORA).status == "normal"
