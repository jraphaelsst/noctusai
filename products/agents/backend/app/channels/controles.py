"""Turn controls — the agent's ligado / drenando / desligado and the per-thread
pause, decided BEFORE anything is persisted or any model is called (Julia v2
contract §5, owner answers §0.3 Q3 / Q5).

Two layers:

* :func:`decidir` — a PURE function. Given the agent's mode, the thread, the
  agent's participant row, the trigger and "now" it returns a :class:`Decisao`: the
  response ``status``, whether the lead's inbound message is persisted into the
  shared thread, whether the model runs, and which state transition (if any) the
  decision implies. It implements EVERY row of the §5.2 decision table (exhaustively
  tested) and does no IO.
* :func:`aplicar_controles` — the service the channel turn route calls (A-RT, under
  the turn lock for an existing thread): reads the control + thread + participant
  FAIL CLOSED (any read failure -> :class:`ControleIndisponivel`, mapped to 503
  ``controle_indisponivel``: no reply is ever sent on an unreadable control), runs
  :func:`decidir`, creates the thread (``ligado`` + a brand-new lead) and applies the
  implied transition with a compare-and-set (a lost race re-reads and re-decides).

What the decision table does with the owner's rules:

* ``desligado`` replies to nobody; the lead's and the human attendant's messages are
  still appended to a thread that EXISTS (one end-to-end context, Q5) but a lead
  Julia never served is NEVER stored while off or draining;
* ``drenando`` keeps chatting in open threads and refuses new leads; an open thread
  idle for ``dreno_inatividade_dias`` (Q3, default 7) counts as closed — the
  participant moves to ``encerrado`` (``dreno_inativo``) and the message is only
  appended;
* a paused thread, a thread already handed to a broker (``concluido`` /
  ``transferido``) or owned by another agent is appended to, never answered;
* an ``encerrado`` participant is reopened by a new lead message while ``ligado``
  (``concluido`` / ``transferido`` never reopen: the broker owns the lead). The
  contract names "after >= 24 h" as the new-cycle mark; a lead who answers sooner
  than that is still answered (a conversation is not left unanswered because it
  ended minutes ago) and the decision says which case it is (``novo_ciclo``).
* re-engagement turns run only for an ``ativo`` participant while ``ligado`` /
  ``drenando`` (and, draining, only while the thread is not already idle past the
  drain window); anything else is ``reengajamento_ignorado`` — nothing is persisted;
* the follow-up cap (owner 2026-11-10): an eligible re-engagement turn is refused with ``limite_retomadas`` (no model,
  nothing persisted) once ``max_retomadas_seguidas`` follow-ups went out in a row with no reply from the lead. The
  opt-out check runs first and always wins; the limit is data of the qualification standard.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from typing import Any, Callable, Sequence
from uuid import UUID

from app.channels.atendimentos import (
    JANELA_EQUIPE_PADRAO,
    contexto_do_atendimento,
    derivar_atendimentos,
    entrega_a_equipe,
    motivo_do_reinicio,
)
from app.stores._util import utcnow
from app.stores.agent_controles import DRENO_DIAS_PADRAO, MODOS, normalizar_e164
from app.stores.conversations import ConversationRecord
from app.stores.threads import LeadRefRecord, OutroAgenteAtivo, ParticipanteRecord

logger = logging.getLogger(__name__)

__all__ = [
    "CICLO_NOVO_APOS",
    "REENGAJAR_APOS_ENTREGA",
    "JANELA_EQUIPE_PADRAO",
    "MAX_RETOMADAS_PADRAO",
    "GATILHOS",
    "STATUS_AGENTE_DESLIGADO",
    "STATUS_AGENTE_DESLIGADO_PLATAFORMA",
    "STATUS_CONTROLE_INDISPONIVEL",
    "STATUS_RESTRITO_AVALIACAO",
    "STATUS_CONVERSA_COM_OUTRO_AGENTE",
    "STATUS_CONVERSA_COM_OUTRO_RESPONSAVEL",
    "STATUS_CONVERSA_PAUSADA",
    "STATUS_LEAD_OPT_OUT",
    "STATUS_LIMITE_RETOMADAS",
    "STATUS_NORMAL",
    "STATUS_NOVO_LEAD_LIMITADO",
    "STATUS_NOVO_LEAD_RECUSADO",
    "STATUS_REENGAJAMENTO_IGNORADO",
    "ControleIndisponivel",
    "ControleResultado",
    "Decisao",
    "LeadIdentidade",
    "ParticipanteView",
    "ThreadView",
    "Transicao",
    "aplicar_controles",
    "numeros_de_avaliacao",
    "decidir",
]

GATILHOS = ("mensagem", "reengajamento")

#: ``Decisao.status`` values. ``normal`` is "the turn proceeds"; every other one is
#: the response ``status`` the turn route answers (nothing is sent to the lead).
STATUS_NORMAL = "normal"
STATUS_AGENTE_DESLIGADO = "agente_desligado"
#: The PLATFORM kill (Julia v3 §12.1): the agent is off for every org. Same effect as ``agente_desligado``.
STATUS_AGENTE_DESLIGADO_PLATAFORMA = "agente_desligado_plataforma"
#: Evaluation mode (Julia v3 §12.12): the agent is on but answers only the allow-listed numbers; this contact is not one.
STATUS_RESTRITO_AVALIACAO = "restrito_avaliacao"
STATUS_NOVO_LEAD_RECUSADO = "novo_lead_recusado"
#: The agent is on, but the new-lead admission limit (per hour / per day / the day's budget share) is spent:
#: SW routes the lead to a human queue, not to silence.
STATUS_NOVO_LEAD_LIMITADO = "novo_lead_limitado"
STATUS_CONVERSA_PAUSADA = "conversa_pausada"
STATUS_CONVERSA_COM_OUTRO_RESPONSAVEL = "conversa_com_outro_responsavel"
STATUS_CONVERSA_COM_OUTRO_AGENTE = "conversa_com_outro_agente"
STATUS_REENGAJAMENTO_IGNORADO = "reengajamento_ignorado"
STATUS_LEAD_OPT_OUT = "lead_opt_out"
#: The follow-up cap: this re-engagement would be one more in a row with no reply from the lead. SW ends that
#: contact's follow-up sequence (the lead is not opted out: a later reply starts over).
STATUS_LIMITE_RETOMADAS = "limite_retomadas"
#: Follow-ups in a row, with no lead reply, an agent may send (owner rule); the standard's ``max_retomadas_seguidas`` overrides.
MAX_RETOMADAS_PADRAO = 2
STATUS_CONTROLE_INDISPONIVEL = "controle_indisponivel"

#: An ``encerrado`` participant whose lead writes again after this long starts a NEW cycle.
CICLO_NOVO_APOS = timedelta(hours=24)

#: Owner rule 2026-12-07 (final wording): the team gets 24 h. The agent stays silent while less than 24 h have passed since
#: the LATER of the hand-off / takeover moment and the last team message in the thread; from 24 h on, the lead's next
#: message opens a new service and she answers (window: ``JANELA_EQUIPE_PADRAO``).
#:
#: She NEVER starts it: a conversation handed to the team, and a service reopened after a hand-off, get no re-engagement
#: follow-up -- only a lead message reopens. ONE switch, "ainda" (owner): set True to lift it.
REENGAJAR_APOS_ENTREGA = False

_MOTIVO_DRENO_INATIVO = "dreno_inativo"
_MOTIVO_NOVO_LEAD = "novo_lead"


class ControleIndisponivel(Exception):
    """The control (mode / thread / participant) could not be read or settled. The turn
    route answers 503 ``controle_indisponivel`` and sends nothing (fail closed)."""

    status_code = 503
    code = STATUS_CONTROLE_INDISPONIVEL
    detail = "Não foi possível verificar o controle do agente."

    def as_http_exception(self):
        """The ``HTTPException`` in agents' flat error shape (lazy import: this module stays pure)."""
        from fastapi import HTTPException

        return HTTPException(status_code=self.status_code, detail={"detail": self.detail, "code": self.code})


@dataclass(frozen=True)
class ParticipanteView:
    """The agent's own participant row, as the decision needs it."""

    estado: str
    entrou_em: datetime
    saiu_em: datetime | None = None
    #: A timed pause: past this instant a ``pausado`` participant counts as ``ativo`` again.
    pausado_ate: datetime | None = None
    #: A ``pausado`` that is a HAND-OFF to the team (the agent handed over, the lead asked for a person, a person typed
    #: on the line) -- told by the recorded actor / motivo. ``False`` = a person's explicit pause (the toggle): silent
    #: until a person resumes. ``concluido`` / ``transferido`` are hand-offs by nature and ignore this flag.
    entrega_a_equipe: bool = False
    #: When the participant entered its current state (the hand-off moment): the team's 24 h run from the later of this
    #: and its last message.
    desde: datetime | None = None
    #: The current (``ativo``) service was reopened out of a hand-off: no re-engagement follow-up while
    #: :data:`REENGAJAR_APOS_ENTREGA` is off.
    reaberto_apos_entrega: bool = False
    #: Services (atendimentos) already served in this thread; a reopen opens number ``atendimentos + 1``.
    atendimentos: int = 0


@dataclass(frozen=True)
class ThreadView:
    """The thread, as the decision needs it."""

    #: The last LEAD message (``None`` when the lead never wrote).
    ultima_mensagem_lead_em: datetime | None = None
    #: Another agent (not the one deciding) is the ACTIVE participant.
    outro_agente_ativo: bool = False
    #: The lead asked to stop (``parar``) and has not opted in again: no agent talks to them.
    lead_opt_out: bool = False
    #: Follow-ups this agent sent in this thread after the lead's last message (``enviada`` events).
    retomadas_seguidas: int = 0
    #: The last message anyone from the TEAM (``role='humano'``) wrote in the thread; ``None`` = the team never wrote.
    ultima_mensagem_equipe_em: datetime | None = None


@dataclass(frozen=True)
class Transicao:
    """A participant state change a decision implies (applied by :func:`aplicar_controles`)."""

    de: tuple[str, ...]
    para: str
    motivo: str
    ator_tipo: str = "sistema"


@dataclass(frozen=True)
class Decisao:
    status: str
    #: Append the lead's inbound message(s) to the shared thread.
    persistir_inbound: bool
    #: Run the model (the turn proceeds).
    executar_llm: bool
    #: Create the thread + the active participant first (``ligado`` + a lead never served).
    criar_thread: bool = False
    transicao: Transicao | None = None
    #: A reopened ``encerrado`` thread whose lead came back after >= 24 h (a new cycle).
    novo_ciclo: bool = False
    #: The number of the service this decision OPENS (a reopen); ``None`` = the same service goes on / nothing opens.
    novo_atendimento: int | None = None
    #: The lead wrote while the thread is with the team (someone from it wrote inside the window): the agent stays
    #: silent and the responsible person must be told (once per team message, see ``aviso_equipe``).
    notificar_equipe: bool = False
    http_status: int = 200

    @property
    def normal(self) -> bool:
        return self.status == STATUS_NORMAL


def _recusa(status: str, *, persistir: bool, transicao: Transicao | None = None) -> Decisao:
    return Decisao(status=status, persistir_inbound=persistir, executar_llm=False, transicao=transicao)


def _ociosa(thread: ThreadView, participante: ParticipanteView, agora: datetime, dias: int) -> bool:
    """The drain clock: the thread's last LEAD message (the participant's entry when the lead
    never wrote) is ``dias`` days old or older."""
    desde = thread.ultima_mensagem_lead_em or participante.entrou_em
    return agora - desde >= timedelta(days=dias)


def decidir(
    modo: str | None,
    thread: ThreadView | None,
    participante: ParticipanteView | None,
    gatilho: str,
    agora: datetime,
    *,
    dreno_inatividade_dias: int = DRENO_DIAS_PADRAO,
    desligado_plataforma: bool | None = False,
    modo_avaliacao: bool | None = False,
    avaliacao_numeros: Sequence[str] = (),
    telefone_e164: str | None = None,
    max_retomadas_seguidas: int = MAX_RETOMADAS_PADRAO,
    contatos_permitidos: Sequence[str] | None = (),
    janela_equipe: timedelta = JANELA_EQUIPE_PADRAO,
) -> Decisao:
    """The §5.2 decision table (see the module docstring). Pure.

    ``janela_equipe``: a lead who writes to a conversation handed to the team (``concluido`` / ``transferido`` /
    a hand-off ``pausado``) is answered in a NEW service unless someone from the team wrote in the thread within this
    window (``thread.ultima_mensagem_equipe_em``): then the agent stays silent, the message is appended and the
    decision asks for the responsible person to be told (``notificar_equipe``). A person's explicit pause (the toggle)
    and the lead's opt-out never reopen.

    ``contatos_permitidos`` (084, the per-agent phone allow-list): EMPTY = every number is answered (Julia's rows are
    empty, so her table is unchanged); non-empty = ONLY these numbers, anyone else (or a contact without a valid phone)
    gets ``restrito_avaliacao`` with nothing stored, every trigger; ``None`` = unreadable -> 503.

    ``modo`` not one of :data:`MODOS` (the control could not be read) -> 503
    ``controle_indisponivel``: fail closed, whatever the trigger. ``participante`` is the deciding
    agent's own row in ``thread`` (``None`` when it never took part).
    """
    if gatilho not in GATILHOS:
        raise ValueError(f"gatilho must be one of {GATILHOS}; got {gatilho!r}")
    # The platform kill (Julia v3 §12.1) is decided FIRST, whatever the org's mode: ``True`` ->
    # ``agente_desligado_plataforma`` for every trigger (the lead's message is stored only when the thread exists;
    # never the model); ``None`` (the switch could not be read) -> 503, fail closed.
    if desligado_plataforma is None:
        return Decisao(
            status=STATUS_CONTROLE_INDISPONIVEL, persistir_inbound=False, executar_llm=False, http_status=503
        )
    if desligado_plataforma:
        return _recusa(STATUS_AGENTE_DESLIGADO_PLATAFORMA, persistir=thread is not None and gatilho == "mensagem")
    if modo not in MODOS:
        return Decisao(
            status=STATUS_CONTROLE_INDISPONIVEL, persistir_inbound=False, executar_llm=False, http_status=503
        )

    # ── evaluation mode (Julia v3 §12.12): on = answers ONLY the allow-listed numbers. Decided after the kill and the
    # mode (``desligado`` keeps its own status), before anything touches the thread: an outsider never opens a thread
    # or a participant and its message is NEVER stored (not even on an existing thread: it must not surface when testing ends), and a contact without a (valid) phone is refused too. Every trigger. ``None`` = unreadable. ──
    if modo != "desligado":
        if modo_avaliacao is None:
            return Decisao(
                status=STATUS_CONTROLE_INDISPONIVEL, persistir_inbound=False, executar_llm=False, http_status=503
            )
        if modo_avaliacao:
            numero = normalizar_e164(telefone_e164)
            if numero is None or numero not in {normalizar_e164(n) for n in avaliacao_numeros}:
                return _recusa(STATUS_RESTRITO_AVALIACAO, persistir=False)  # owner 2026-11-05: NEVER stored in her history
        # ── the per-agent phone allow-list (084, owner 2026-11-12): empty = everybody; non-empty = only these numbers. Same
        # refusal as the evaluation gate (nothing opened, nothing stored); every trigger. ``None`` = unreadable. ──
        if contatos_permitidos is None:
            return Decisao(
                status=STATUS_CONTROLE_INDISPONIVEL, persistir_inbound=False, executar_llm=False, http_status=503
            )
        if len(contatos_permitidos) > 0:
            numero = normalizar_e164(telefone_e164)
            if numero is None or numero not in {normalizar_e164(n) for n in contatos_permitidos}:
                return _recusa(STATUS_RESTRITO_AVALIACAO, persistir=False)

    # ── the lead withdrew consent: nobody answers, nobody follows up (an existing thread still records) ──
    if thread is not None and thread.lead_opt_out:
        return _recusa(
            STATUS_REENGAJAMENTO_IGNORADO if gatilho == "reengajamento" else STATUS_LEAD_OPT_OUT,
            persistir=gatilho == "mensagem",
        )

    # ── a timed pause that has run out: the participant is active again ──
    if (
        participante is not None and participante.estado == "pausado"
        and participante.pausado_ate is not None and agora >= participante.pausado_ate
    ):
        d = decidir(
            modo, thread, ParticipanteView("ativo", participante.entrou_em, participante.saiu_em),
            gatilho, agora, dreno_inatividade_dias=dreno_inatividade_dias,
            max_retomadas_seguidas=max_retomadas_seguidas, janela_equipe=janela_equipe,
        )
        if d.transicao is not None:  # e.g. the drain closes it: the row is still `pausado` in the database
            return replace(d, transicao=replace(d.transicao, de=("pausado",)))
        if d.executar_llm:
            return replace(d, transicao=Transicao(de=("pausado",), para="ativo", motivo="pausa_expirada"))
        return d

    # ── re-engagement: only an active participant, only while on / draining ──
    if gatilho == "reengajamento":
        if modo == "desligado" or thread is None or participante is None or participante.estado != "ativo":
            return _recusa(STATUS_REENGAJAMENTO_IGNORADO, persistir=False)
        if modo == "drenando" and _ociosa(thread, participante, agora, dreno_inatividade_dias):
            return _recusa(STATUS_REENGAJAMENTO_IGNORADO, persistir=False)
        if participante.reaberto_apos_entrega and not REENGAJAR_APOS_ENTREGA:
            return _recusa(STATUS_REENGAJAMENTO_IGNORADO, persistir=False)  # only a lead message reopens, never she
        if thread.retomadas_seguidas >= max_retomadas_seguidas:
            return _recusa(STATUS_LIMITE_RETOMADAS, persistir=False)
        return Decisao(status=STATUS_NORMAL, persistir_inbound=False, executar_llm=True)

    # ── a lead message ──
    if modo == "desligado":
        # Off replies to nobody. A thread that exists still receives the message (one context, Q5);
        # a lead never served is not stored.
        return _recusa(STATUS_AGENTE_DESLIGADO, persistir=thread is not None)

    if thread is None:
        if modo == "drenando":
            return _recusa(STATUS_NOVO_LEAD_RECUSADO, persistir=False)
        return Decisao(status=STATUS_NORMAL, persistir_inbound=True, executar_llm=True, criar_thread=True)

    if participante is None or participante.estado != "ativo":
        if thread.outro_agente_ativo:
            return _recusa(STATUS_CONVERSA_COM_OUTRO_AGENTE, persistir=True)

    if participante is None:
        if modo == "drenando":
            return _recusa(STATUS_NOVO_LEAD_RECUSADO, persistir=False)
        # The thread belongs to other agents that are done with it (the broker owns the lead).
        return _recusa(STATUS_CONVERSA_COM_OUTRO_RESPONSAVEL, persistir=True)

    estado = participante.estado
    if estado == "pausado" and not participante.entrega_a_equipe:
        return _recusa(STATUS_CONVERSA_PAUSADA, persistir=True)  # a person's explicit pause: silent until resumed
    if estado in ("pausado", "concluido", "transferido"):
        status = STATUS_CONVERSA_PAUSADA if estado == "pausado" else STATUS_CONVERSA_COM_OUTRO_RESPONSAVEL
        if modo == "drenando":
            return _recusa(status, persistir=True)  # a draining agent opens no new service
        equipe = thread.ultima_mensagem_equipe_em
        if participante.desde is not None:
            equipe = max(equipe, participante.desde) if equipe is not None else participante.desde
        if equipe is not None and agora - equipe < janela_equipe:
            return replace(_recusa(status, persistir=True), notificar_equipe=True)
        numero = participante.atendimentos + 1
        return Decisao(
            status=STATUS_NORMAL, persistir_inbound=True, executar_llm=True, novo_ciclo=True, novo_atendimento=numero,
            transicao=Transicao(de=(estado,), para="ativo", motivo=motivo_do_reinicio(numero, estado)),
        )
    if estado == "encerrado":
        if modo == "drenando":
            return _recusa(STATUS_NOVO_LEAD_RECUSADO, persistir=True)
        novo_ciclo = participante.saiu_em is None or agora - participante.saiu_em >= CICLO_NOVO_APOS
        numero = participante.atendimentos + 1
        return Decisao(
            status=STATUS_NORMAL, persistir_inbound=True, executar_llm=True, novo_ciclo=novo_ciclo,
            novo_atendimento=numero,
            transicao=Transicao(de=("encerrado",), para="ativo", motivo=motivo_do_reinicio(numero, "encerrado")),
        )
    if estado == "ativo":
        if modo == "drenando" and _ociosa(thread, participante, agora, dreno_inatividade_dias):
            return _recusa(
                STATUS_NOVO_LEAD_RECUSADO, persistir=True,
                transicao=Transicao(de=("ativo",), para="encerrado", motivo=_MOTIVO_DRENO_INATIVO),
            )
        return Decisao(status=STATUS_NORMAL, persistir_inbound=True, executar_llm=True)
    raise ValueError(f"unknown participant estado {estado!r}")


# ── the service the turn route calls ────────────────────────────────────────


@dataclass(frozen=True)
class LeadIdentidade:
    """Who the lead is (the turn request's ``lead`` + ``contact``)."""

    #: SW ``julia_contatos.id`` — the authoritative lead identity.
    ref: str
    crm_lead_id: UUID | None = None
    #: ``{nome, telefone_e164}`` — stored on the lead_ref (personal data, 180-day retention).
    contato: dict[str, Any] | None = None


@dataclass(frozen=True)
class ControleResultado:
    decisao: Decisao
    modo: str
    #: The thread AFTER the decision was applied (created for a new lead). ``None`` when the
    #: lead has no thread (refused while off / draining).
    thread: ConversationRecord | None
    #: The deciding agent's participant row after the decision was applied.
    participante: ParticipanteRecord | None
    lead_ref: LeadRefRecord | None

    @property
    def status(self) -> str:
        return self.decisao.status

    @property
    def prosseguir(self) -> bool:
        """The turn proceeds (persist the inbound batch, run the model)."""
        return self.decisao.normal


def numeros_de_avaliacao(org_id: UUID, usuarios: Any, resolvedor: Any) -> tuple[str, ...]:
    """E.164 phones (from noc) of the allow-listed users of ``org_id`` that have one. A user of another org, one
    without a phone, or ANY failure to read them yields no number — the gate then refuses everyone (fail closed,
    logged), never opens to everyone."""
    ids = list(usuarios)
    if not ids:
        return ()
    if resolvedor is None:
        logger.error("agents.controles.avaliacao_sem_resolvedor org_id=%s", org_id)
        return ()
    try:
        achados = resolvedor.da_org(org_id, ids)
    except Exception as exc:
        logger.exception("agents.controles.avaliacao_telefones_ilegiveis org_id=%s cause=%s", org_id, type(exc).__name__)
        return ()
    return tuple(n for u in achados.values() if (n := normalizar_e164(u.telefone)) is not None)


@dataclass(frozen=True)
class _HistoricoDoEstado:
    """What the decision reads from the event log + the thread's messages about the participant's current stop."""

    atendimentos: int
    entrega_a_equipe: bool
    desde: datetime | None
    equipe_em: datetime | None


#: Participant states a lead message can meet where the service history / the team's last word matter.
_ESTADOS_COM_HISTORICO = ("pausado", "concluido", "transferido", "encerrado")


def _ler_historico_do_estado(
    threads: Any, messages: Any, org_id: UUID, thread: Any, agent_id: UUID, propria: Any,
) -> _HistoricoDoEstado | None:
    """Read (fail closed -- the caller maps any exception to :class:`ControleIndisponivel`) the services served so far,
    whether the current ``pausado`` is a hand-off, when the participant entered it and the team's last message.
    ``None`` = nothing to read (no thread / the participant is active or absent)."""
    if thread is None or propria is None or propria.estado not in _ESTADOS_COM_HISTORICO:
        return None
    eventos = [e for e in threads.list_eventos(org_id, thread.id) if e.agent_id == agent_id]
    atendimentos = len(derivar_atendimentos(eventos, agent_id))
    ultimo = eventos[-1] if eventos else None
    entrega = bool(
        propria.estado == "pausado" and ultimo is not None and ultimo.para == "pausado"
        and entrega_a_equipe(ultimo.ator_tipo, ultimo.motivo)
    )
    equipe_em = None
    if propria.estado in ("concluido", "transferido") or entrega:
        if messages is None:
            raise RuntimeError("the team's last message cannot be read: no message store")
        equipe_em = messages.ultima_humano_em(org_id, thread.id)
    return _HistoricoDoEstado(
        atendimentos=atendimentos, entrega_a_equipe=entrega,
        desde=ultimo.created_at if ultimo is not None else None, equipe_em=equipe_em,
    )


def _reaberto_apos_entrega(threads: Any, org_id: UUID, thread: Any, agent_id: UUID, propria: Any) -> bool:
    """Is the participant's CURRENT service one reopened out of a hand-off (read fail closed)?"""
    if thread is None or propria is None or propria.estado != "ativo":
        return False
    atual = contexto_do_atendimento(threads.list_eventos(org_id, thread.id), agent_id).atual
    return atual is not None and atual.abertura in ("concluido", "transferido", "pausado")


_MAX_TENTATIVAS = 3
#: decision status -> ``thread_retomada_eventos.resultado`` for a re-engagement that did not run.
_RESULTADO_RETOMADA = {STATUS_LIMITE_RETOMADAS: "recusada_limite", STATUS_REENGAJAMENTO_IGNORADO: "ignorada"}


def aplicar_controles(
    *,
    org_id: UUID,
    agent_id: UUID,
    gatilho: str,
    channel: str,
    channel_ref: dict[str, Any],
    controles: Any,
    conversations: Any,
    threads: Any,
    lead: LeadIdentidade | None = None,
    contact: dict[str, Any] | None = None,
    version_id: UUID | None = None,
    messages: Any = None,
    agora: datetime | None = None,
    admitir_novo_lead: Callable[[], bool] | None = None,
    plataforma: Any = None,
    agent_key: str | None = None,
    usuarios_avaliacao: Any = None,
    max_retomadas_seguidas: int = MAX_RETOMADAS_PADRAO,
    tier_retomada: str | None = None,
) -> ControleResultado:
    """Read the controls, decide, and apply what the decision implies.

    The channel turn route calls this BEFORE persisting the inbound batch or calling the model
    (A-RT; for an existing thread, under the turn lock — the participant transitions are
    compare-and-set, so a call without the lock is safe too, just not serialised with the turn).
    The caller then:

    * ``resultado.status == "normal"`` -> persist the batch (``decisao.persistir_inbound``) and run
      the model;
    * any other status -> persist the batch iff ``decisao.persistir_inbound`` (into
      ``resultado.thread``; use :func:`app.channels.thread_service.anexar_mensagens`) and answer the
      status without a reply;
    * :class:`ControleIndisponivel` -> 503, nothing persisted, nothing sent.

    ``controles`` is an ``AgentControleStore``, ``conversations`` a ``ConversationStore`` (channel
    half), ``threads`` a ``ThreadStore``; ``messages`` (a ``MessageStore``) is only needed to stamp
    ``lead_ref_id`` on the messages of a thread linked lazily. ``admitir_novo_lead`` is the new-lead admission
    gate (guardrails B5, :mod:`app.channels.admissao`): consulted ONLY when the decision would open a thread for a
    lead never served; ``False`` -> ``novo_lead_limitado``, nothing stored. A gate that raises fails closed
    (:class:`ControleIndisponivel`). ``lead`` is the turn's ``lead``
    block: it creates / refreshes the ``lead_refs`` row and links a thread that has none yet.

    Re-engagement only: ``max_retomadas_seguidas`` (the standard's limit) caps the follow-ups in a row; the count is read
    from ``threads`` (fail closed, like every control read) and a refusal / ignore is booked as ONE ``thread_retomada_eventos``
    row (``recusada_limite`` / ``ignorada``) tagged with ``tier_retomada``. The ``enviada`` row is written by the turn
    itself, right after the follow-up is stored.
    """
    agora = agora or utcnow()
    for _ in range(_MAX_TENTATIVAS):
        # 1. READ — fail closed: an unreadable control never becomes a reply.
        try:
            # The platform kill is read FIRST (Julia v3 §12.1); a caller without the store (the Studio eval
            # driver) is not subject to it.
            kill = bool(plataforma.get(agent_key).desligado) if plataforma is not None and agent_key else False
            controle = controles.get(org_id, agent_id)
            thread = conversations.find_thread(org_id, channel, channel_ref)
            participantes = threads.list_participantes(org_id, thread.id) if thread is not None else []
            lead_atual = (
                threads.get_lead_ref(org_id, thread.lead_ref_id)
                if thread is not None and thread.lead_ref_id is not None else None
            )
            seguidas = (
                threads.contar_retomadas_seguidas(org_id, thread.id, agent_id, thread.ultima_mensagem_lead_em)
                if thread is not None and gatilho == "reengajamento" else 0
            )
            # Services as data (derived from the participant events) and the team's last word: read ONLY when a lead
            # message meets a participant that is not active (the decision needs them); any failure fails closed.
            propria_lida = next((p for p in participantes if p.agent_id == agent_id), None)
            historico_estado = _ler_historico_do_estado(
                threads, messages, org_id, thread, agent_id, propria_lida) if gatilho == "mensagem" else None
            reaberto = (
                _reaberto_apos_entrega(threads, org_id, thread, agent_id, propria_lida)
                if gatilho == "reengajamento" else False)
        except Exception as exc:
            logger.exception(
                "agents.controles.read_failed org_id=%s agent_id=%s cause=%s", org_id, agent_id, type(exc).__name__
            )
            raise ControleIndisponivel() from exc

        # Evaluation mode: the allow-list is noc USERS; their phones are read now, for this turn only (never cached,
        # so a phone edited in noc applies on the next message). Unresolvable => nobody is allowed (fail closed).
        numeros_avaliacao = (
            numeros_de_avaliacao(controle.avaliacao_org_id or org_id, controle.avaliacao_usuarios, usuarios_avaliacao)  # the CORE's org
            if controle.modo_avaliacao else ()
        )
        propria = next((p for p in participantes if p.agent_id == agent_id), None)
        decisao = decidir(
            controle.modo,
            ThreadView(
                ultima_mensagem_lead_em=thread.ultima_mensagem_lead_em,
                outro_agente_ativo=any(p.agent_id != agent_id and p.estado == "ativo" for p in participantes),
                lead_opt_out=bool(lead_atual is not None and lead_atual.opt_out_ativo),
                retomadas_seguidas=seguidas,
                ultima_mensagem_equipe_em=historico_estado.equipe_em if historico_estado is not None else None,
            ) if thread is not None else None,
            ParticipanteView(
                propria.estado, propria.entrou_em, propria.saiu_em, propria.pausado_ate,
                entrega_a_equipe=historico_estado.entrega_a_equipe if historico_estado is not None else False,
                desde=historico_estado.desde if historico_estado is not None else None,
                atendimentos=historico_estado.atendimentos if historico_estado is not None else 0,
                reaberto_apos_entrega=reaberto,
            )
            if propria is not None else None,
            gatilho,
            agora,
            dreno_inatividade_dias=controle.dreno_inatividade_dias,
            desligado_plataforma=kill,
            modo_avaliacao=controle.modo_avaliacao,
            avaliacao_numeros=numeros_avaliacao,
            telefone_e164=(contact or {}).get("phone_e164"),
            max_retomadas_seguidas=max_retomadas_seguidas,
            contatos_permitidos=controle.contatos_permitidos,
        )
        if decisao.http_status == 503:
            raise ControleIndisponivel()
        if gatilho == "reengajamento" and thread is not None and decisao.status in _RESULTADO_RETOMADA:
            # One event per outcome (EOA). A refusal is not a turn: it is booked here, with the decision that made it.
            try:
                threads.registrar_retomada(
                    org_id, thread.id, agent_id, _RESULTADO_RETOMADA[decisao.status], tier_retomada)
            except Exception as exc:
                logger.exception(
                    "agents.controles.retomada_evento_nao_gravado org_id=%s status=%s cause=%s",
                    org_id, decisao.status, type(exc).__name__)
                raise ControleIndisponivel() from exc
        if decisao.criar_thread and admitir_novo_lead is not None:
            try:
                admitido = admitir_novo_lead()
            except Exception as exc:
                logger.exception("agents.controles.admissao_failed org_id=%s cause=%s", org_id, type(exc).__name__)
                raise ControleIndisponivel() from exc
            if not admitido:
                return ControleResultado(
                    decisao=_recusa(STATUS_NOVO_LEAD_LIMITADO, persistir=False), modo=controle.modo,
                    thread=None, participante=None, lead_ref=None)

        # 2. APPLY.
        lead_ref = None
        if lead is not None and (decisao.criar_thread or thread is not None):
            lead_ref = threads.upsert_lead_ref(
                org_id, lead.ref, crm_lead_id=lead.crm_lead_id, contato=lead.contato
            )

        if decisao.criar_thread:
            thread = conversations.create_channel(
                org_id, agent_id, channel, channel_ref, contact, version_id=version_id,
                lead_ref_id=lead_ref.id if lead_ref is not None else None,
            )
            try:
                propria = threads.add_participante(
                    org_id, thread.id, agent_id, motivo=_MOTIVO_NOVO_LEAD, ator_tipo="sistema"
                )
            except OutroAgenteAtivo:
                # Two agents raced to open the same thread: re-read and let the table decide.
                logger.info("agents.controles.open_race org_id=%s agent_id=%s", org_id, agent_id)
                continue
        elif decisao.transicao is not None and thread is not None:
            moved = threads.transicionar(
                org_id, thread.id, agent_id, de=decisao.transicao.de, para=decisao.transicao.para,
                ator_tipo=decisao.transicao.ator_tipo, motivo=decisao.transicao.motivo,
            )
            if not moved:
                continue  # somebody else moved the participant first: re-read, re-decide
            propria = threads.get_participante(org_id, thread.id, agent_id)

        # A thread that predates the lead_refs (or whose link has not run yet) links lazily.
        if thread is not None and lead_ref is not None and thread.lead_ref_id is None:
            thread = conversations.link_lead_ref(org_id, thread.id, lead_ref.id)
            if messages is not None:
                messages.link_thread_lead(org_id, thread.id, lead_ref.id)

        return ControleResultado(
            decisao=decisao, modo=controle.modo, thread=thread, participante=propria, lead_ref=lead_ref
        )

    logger.error("agents.controles.state_race org_id=%s agent_id=%s", org_id, agent_id)
    raise ControleIndisponivel()
