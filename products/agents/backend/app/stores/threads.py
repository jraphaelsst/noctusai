"""Thread store — the SHARED lead thread's identity, participants and audit (Julia v2).

A lead's conversation is ONE ``agents.conversations`` row (``tipo='thread_lead'``,
see :mod:`app.stores.conversations`) shared by every agent that ever talks to the
lead; this module owns what hangs off it (migration 033, contract §6):

* ``lead_refs`` — the lead identity (SW ``julia_contatos.id`` is ``ref_externa``);
* ``thread_participantes`` — each agent's state in the thread
  (``ativo|pausado|concluido|encerrado|transferido``), at most ONE ``ativo`` per
  thread (a partial unique index — risk 11), moved only by a compare-and-set;
* ``thread_participante_eventos`` — the per-thread transition audit;
* ``thread_skill_aberturas`` — which skill was opened in the thread under which
  ``compiled_hash`` (the mandatory-skill gate, D7);
* the multi-agent history read (§6.3): :func:`historico_do_agente` /
  :func:`rotular_historico` — what THIS agent sees of a thread other agents and
  humans also wrote in, without repeating what was already said.

Seed IO shape: ``ThreadStore`` Protocol + ``FakeThreadStore`` +
``SupabaseThreadStore`` (Real) + ``get_thread_store(settings)`` factory. Every
method is org-scoped.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from typing import Any, Literal, Protocol
from uuid import UUID, uuid4

from app.stores._db_errors import exec_query, exec_rpc
from app.stores._util import db_ts, utcnow, utcnow_iso
from app.stores.errors import Conflict, NotFound

__all__ = [
    "ATOR_TIPOS",
    "ESTADOS",
    "PRODUTO_SW",
    "OPT_IN_ORIGENS",
    "OPT_OUT_ORIGENS",
    "NOTIFICACAO_STATUS",
    "PAPEL_DONO_ORG",
    "RETOMADA_RESULTADOS",
    "ContextoThread",
    "FakeThreadStore",
    "HandoffDestino",
    "HandoffRecord",
    "HistoricoItem",
    "LeadRefRecord",
    "OptOutEventoRecord",
    "OptOutResultado",
    "ReativacaoResultado",
    "OutroAgenteAtivo",
    "ParticipanteEvento",
    "ParticipanteRecord",
    "SupabaseThreadStore",
    "ThreadAberto",
    "ThreadStore",
    "contexto_thread",
    "get_thread_store",
    "historico_do_agente",
    "mapa_agentes",
    "rotular_historico",
]

_SCHEMA = "agents"
PRODUTO_SW = "social-wiring"

#: ``thread_participantes.estado`` CHECK (033).
ESTADOS = ("ativo", "pausado", "concluido", "encerrado", "transferido")
#: ``thread_participante_eventos.ator_tipo`` CHECK (033).
ATOR_TIPOS = ("agente", "usuario", "token", "sistema")
#: The states a hand-off may leave the giver in (``concluido``: the qualification finished -- 037).
HANDOFF_ESTADOS = ("transferido", "pausado", "concluido")
#: ``lead_refs.opt_in_origem`` CHECK (033): how the lead consented to be contacted.
#: ``thread_retomada_eventos.resultado`` (migration 080).
RETOMADA_RESULTADOS = ("enviada", "recusada_limite", "ignorada")
OPT_IN_ORIGENS = ("lead_iniciou", "formulario_meta", "campanha_ctwa", "importado")
#: ``lead_opt_out_eventos.origem`` CHECK (042): who recorded the opt-out.
OPT_OUT_ORIGENS = ("agente", "operador", "integracao")
#: ``lead_opt_out_eventos.tipo`` CHECK (043): an opt-out, or the operator lifting it.
OPT_OUT_TIPOS = ("opt_out", "reativacao")
#: ``lead_refs.opt_in_origem`` a manual reactivation stamps (043).
OPT_IN_ORIGEM_REATIVACAO = "reativacao_manual"
#: ``lead_opt_out_eventos.notificacao_status`` CHECK (042).
NOTIFICACAO_STATUS = ("pendente", "enviada", "falhou")
#: Caps mirrored from the 042 CHECKs (the RPC truncates to them).
OPT_OUT_MOTIVO_MAX = 500
OPT_OUT_MENSAGEM_MAX = 1000
#: What the RPC stores when the caller gives no reason (a code, not prose).
OPT_OUT_MOTIVO_PADRAO = "nao_informado"
#: The default hand-off target for now: the org owner, who redirects to a broker (owner requirement;
#: configurable per org later).
PAPEL_DONO_ORG = "dono_org"


def _dt(v: Any) -> datetime:
    """A PostgREST timestamptz (ISO string) or an already-parsed datetime, as an aware datetime."""
    parsed = db_ts(v)
    if parsed is None:
        raise ValueError("timestamptz obrigatorio veio vazio")
    return parsed


def _codificar_cursor(e: OptOutEventoRecord) -> str:
    """Opaque keyset cursor of the opt-out list: ``<em>|<id>``."""
    return f"{e.em.astimezone(timezone.utc).isoformat().replace('+00:00', 'Z')}|{e.id}"


def _decodificar_cursor(cursor: str) -> tuple[datetime, UUID]:
    try:
        em, _, ident = cursor.partition("|")
        return _dt(em), UUID(ident)
    except ValueError as exc:
        raise ValueError("invalid cursor") from exc


class OutroAgenteAtivo(Conflict):
    """Another agent is the ACTIVE participant of the thread (the one-active index)."""


@dataclass(frozen=True)
class LeadRefRecord:
    id: UUID
    org_id: UUID
    produto: str
    ref_externa: str
    crm_lead_id: UUID | None
    #: ``{nome, telefone_e164}`` — personal data; the only PII copy next to the qualification.
    contato: dict[str, Any] | None
    created_at: datetime
    updated_at: datetime
    #: Messaging-policy consent: when/how the lead opted in, and when they asked to stop.
    opt_in_em: datetime | None = None
    opt_in_origem: str | None = None
    opt_out_em: datetime | None = None

    @property
    def opt_out_ativo(self) -> bool:
        """The lead asked to stop and has not opted in again since."""
        if self.opt_out_em is None:
            return False
        return self.opt_in_em is None or self.opt_in_em < self.opt_out_em


@dataclass(frozen=True)
class OptOutEventoRecord:
    """One opt-out that took effect (``lead_opt_out_eventos``, 042): who, why, what the lead said, and whether
    the owner was told."""

    id: UUID
    org_id: UUID
    lead_ref_id: UUID
    em: datetime
    origem: str
    agent_id: UUID | None
    thread_id: UUID | None
    ator_user_id: UUID | None
    motivo: str
    mensagem_lead: str | None
    participantes_encerrados: int
    notificacao_status: str
    notificacao_erro: str | None
    notificado_em: datetime | None
    created_at: datetime
    #: ``opt_out`` or ``reativacao`` (043).
    tipo: str = "opt_out"


@dataclass(frozen=True)
class ReativacaoResultado:
    """What ``reativar_lead`` did. ``reativado`` is False when the lead had no active opt-out (nothing written)."""

    encontrado: bool
    reativado: bool
    evento: OptOutEventoRecord | None


@dataclass(frozen=True)
class OptOutResultado:
    """What ``registrar_opt_out_evento`` did. ``evento_novo`` is False when the opt-out was already in force
    (the existing event is returned and NOTHING is notified again)."""

    encontrado: bool
    participantes_encerrados: int
    evento: OptOutEventoRecord | None
    evento_novo: bool


@dataclass(frozen=True)
class ParticipanteRecord:
    thread_id: UUID
    agent_id: UUID
    org_id: UUID
    estado: str
    entrou_em: datetime
    saiu_em: datetime | None
    motivo: str | None
    ultimo_turno_em: datetime | None
    #: A timed pause: past this instant the participant counts as active again.
    pausado_ate: datetime | None = None
    #: Inactivity window in minutes (migration 079): the participant closes once ``conversations.last_message_at``
    #: is older than this. ``None`` = no window. NOC-REMEDIATE[inatividade-por-agente]: only the emergency alert sets
    #: it today (10 min); a per-agent configured window is the destination -- 2026-11-10
    fecha_inativo_min: int | None = None


@dataclass(frozen=True)
class ParticipanteEvento:
    id: UUID
    org_id: UUID
    thread_id: UUID
    agent_id: UUID
    de: str | None
    para: str
    ator_tipo: str
    ator_id: UUID | None
    motivo: str | None
    created_at: datetime
    ate: datetime | None = None


@dataclass(frozen=True)
class HandoffDestino:
    """To whom a hand-off goes: another agent, a human (user) or a role nobody holds yet."""

    tipo: str  # agente | humano | papel
    agent_id: UUID | None = None
    user_id: UUID | None = None
    papel: str | None = None

    def __post_init__(self) -> None:
        ok = {
            "agente": self.agent_id is not None and self.user_id is None and self.papel is None,
            "humano": self.user_id is not None and self.agent_id is None and self.papel is None,
            "papel": bool(self.papel) and self.agent_id is None and self.user_id is None,
        }.get(self.tipo)
        if not ok:
            raise ValueError(f"hand-off destination {self.tipo!r} needs exactly its own target")

    @classmethod
    def dono_da_org(cls) -> "HandoffDestino":
        """The default operator for now: the org owner (who redirects to a broker)."""
        return cls("papel", papel=PAPEL_DONO_ORG)


@dataclass(frozen=True)
class HandoffRecord:
    """The note that travels with a thread when an agent lets go: what the next operator (a human
    for now) reads first. ``identificacao_mascarada`` holds MASKED fields only; the raw documents
    live in the qualification slice's encrypted store and are merely referenced."""

    id: UUID
    org_id: UUID
    thread_id: UUID
    lead_ref_id: UUID | None
    de_agent_id: UUID
    para: HandoffDestino
    motivo_codigo: str
    resumo: str
    perfil: dict[str, Any]
    identificacao_completa: bool
    identificacao_mascarada: dict[str, Any]
    perguntas_abertas: list[Any]
    compromissos: list[Any]
    created_at: datetime
    aceito_em: datetime | None = None
    aceito_por: UUID | None = None


@dataclass(frozen=True)
class ThreadAberto:
    """One open thread of an agent (the drain progress): its ACTIVE participant
    plus the last LEAD message (``None`` when the lead never wrote)."""

    thread_id: UUID
    agent_id: UUID
    entrou_em: datetime
    ultima_mensagem_lead_em: datetime | None


class ThreadStore(Protocol):
    # ── lead identity ────────────────────────────────────────────────────
    def upsert_lead_ref(
        self, org_id: UUID, ref_externa: str, *, crm_lead_id: UUID | None = None,
        contato: dict[str, Any] | None = None, produto: str = PRODUTO_SW,
    ) -> LeadRefRecord:
        """Create the lead_ref, or refresh the one that exists: ``crm_lead_id`` /
        ``contato`` are written only when given (a later call with ``None`` never
        erases what an earlier one stored). A concurrent create returns the row that won."""
        ...

    def get_lead_ref(self, org_id: UUID, id: UUID) -> LeadRefRecord | None: ...

    def get_lead_ref_by_externa(
        self, org_id: UUID, ref_externa: str, *, produto: str = PRODUTO_SW
    ) -> LeadRefRecord | None: ...

    def registrar_opt_in(
        self, org_id: UUID, ref_externa: str, *, origem: str, em: datetime | None = None
    ) -> LeadRefRecord:
        """The lead consented to be contacted (``origem`` in :data:`OPT_IN_ORIGENS`). Creates the
        lead_ref when unknown. A LATER opt-in lifts an earlier opt-out."""
        ...

    def registrar_opt_out(self, org_id: UUID, ref_externa: str, *, em: datetime | None = None) -> int:
        """The lead asked to stop: stamp ``opt_out_em`` and end EVERY agent's participation in every
        thread of the lead (``ativo``/``pausado`` -> ``encerrado``, motivo ``opt_out``). Idempotent.
        Returns how many participants moved; ``-1`` when the lead is unknown."""
        ...

    def registrar_opt_out_evento(
        self, org_id: UUID, ref_externa: str, *, em: datetime | None = None, origem: str = "integracao",
        motivo: str | None = None, mensagem_lead: str | None = None, agent_id: UUID | None = None,
        thread_id: UUID | None = None, ator_user_id: UUID | None = None,
    ) -> OptOutResultado:
        """:meth:`registrar_opt_out` plus the audit event (who / why / what the lead said), written in the same
        transaction. Idempotent: an opt-out already in force records no second event (``evento_novo`` False)."""
        ...

    def reativar_lead(
        self, org_id: UUID, ref_externa: str, *, ator_user_id: UUID, motivo: str, em: datetime | None = None,
    ) -> ReativacaoResultado:
        """Lift the lead's active opt-out (``opt_in_em`` = now, ``opt_in_origem`` ``reativacao_manual``) and record
        the ``reativacao`` event (operator, who, why) in the same transaction. The lead's next message is then served
        by the agent that owns the line (an ``encerrado`` participant is reopened by it). No active opt-out ->
        ``reativado`` False, nothing written."""
        ...

    def get_opt_out_evento(self, org_id: UUID, evento_id: UUID) -> OptOutEventoRecord | None: ...

    def ultimo_opt_out_evento(self, org_id: UUID, lead_ref_id: UUID) -> OptOutEventoRecord | None:
        """The lead's latest consent-history event, of either ``tipo``."""
        ...

    def listar_opt_out_eventos(
        self, org_id: UUID, *, limit: int = 50, cursor: str | None = None, lead_ref_id: UUID | None = None,
    ) -> tuple[list[OptOutEventoRecord], str | None]:
        """The org's opt-out + reactivation events newest first (optionally one lead's), keyset-paged:
        ``(rows, next_cursor)`` (``None`` = last page)."""
        ...

    def marcar_notificacao_opt_out(
        self, org_id: UUID, evento_id: UUID, *, status: str, erro: str | None = None
    ) -> OptOutEventoRecord | None:
        """Record the outcome of telling the owner (``enviada`` / ``falhou`` + the error)."""
        ...

    # ── participants ─────────────────────────────────────────────────────
    def add_participante(
        self, org_id: UUID, thread_id: UUID, agent_id: UUID, *, motivo: str | None = None,
        ator_tipo: str = "sistema", ator_id: UUID | None = None,
    ) -> ParticipanteRecord:
        """Join the agent to the thread as ``ativo`` (+ an audit event). Idempotent:
        an agent that already participates is returned unchanged. Raises
        :class:`OutroAgenteAtivo` when ANOTHER agent is the active participant."""
        ...

    def get_participante(
        self, org_id: UUID, thread_id: UUID, agent_id: UUID
    ) -> ParticipanteRecord | None: ...

    def list_participantes(self, org_id: UUID, thread_id: UUID) -> list[ParticipanteRecord]: ...

    def transicionar(
        self, org_id: UUID, thread_id: UUID, agent_id: UUID, *, de: Sequence[str], para: str,
        ator_tipo: str, ator_id: UUID | None = None, motivo: str | None = None,
        ate: datetime | None = None,
    ) -> bool:
        """Compare-and-set the participant's state: ``True`` when it moved from one
        of ``de`` to ``para`` (the event row, and for a pause/resume the audit row,
        are written in the SAME transaction); ``False`` when it was not in ``de``
        (somebody else moved it first — the caller re-reads). Raises
        :class:`NotFound` (no such participant) and :class:`OutroAgenteAtivo`
        (``para='ativo'`` while another agent is active). ``ate`` (a pause only) is when it ends."""
        ...

    # ── hand-off ─────────────────────────────────────────────────────────
    def registrar_handoff(
        self, org_id: UUID, thread_id: UUID, de_agent_id: UUID, *, para: HandoffDestino, motivo_codigo: str,
        resumo: str, perfil: dict[str, Any] | None = None, identificacao_completa: bool = False,
        identificacao_mascarada: dict[str, Any] | None = None, perguntas_abertas: Sequence[Any] = (),
        compromissos: Sequence[Any] = (), para_estado: str = "transferido",
        de: Sequence[str] = ("ativo",), ator_tipo: str = "agente", ator_id: UUID | None = None,
    ) -> HandoffRecord:
        """Write the hand-off note AND move the giver (``ativo`` -> ``para_estado``: ``transferido``, ``concluido`` or
        ``pausado``) in ONE transaction: the note is written first and a refused move rolls it back, so a
        transferred thread never exists without its note. A hand-off to another AGENT also makes that agent
        the active participant. Raises :class:`NotFound` (the giver does not take part) and
        :class:`Conflict` (the giver was no longer in ``de``)."""
        ...

    def get_handoff(self, org_id: UUID, handoff_id: UUID) -> HandoffRecord | None: ...

    def list_handoffs(self, org_id: UUID, thread_id: UUID) -> list[HandoffRecord]:
        """The thread's hand-offs, oldest first."""
        ...

    def ultimo_handoff(
        self, org_id: UUID, thread_id: UUID, *, para_agent_id: UUID | None = None
    ) -> HandoffRecord | None:
        """The newest hand-off of the thread (to ``para_agent_id`` when given)."""
        ...

    def aceitar_handoff(self, org_id: UUID, handoff_id: UUID, user_id: UUID) -> HandoffRecord:
        """The receiving operator took it (``aceito_em`` / ``aceito_por``). Idempotent. Raises :class:`NotFound`."""
        ...

    def marcar_turno(self, org_id: UUID, thread_id: UUID, agent_id: UUID) -> None:
        """Stamp ``ultimo_turno_em = now`` (the agent just answered in the thread)."""
        ...

    def definir_janela_inatividade(
        self, org_id: UUID, thread_id: UUID, agent_id: UUID, minutos: int | None
    ) -> None:
        """Set (or clear, ``None``) the participant's inactivity window in minutes. The deadline is never stored:
        it is ``conversations.last_message_at + window``, so any message moves it."""
        ...

    def list_inativos_vencidos(self, agora: datetime) -> list[ParticipanteRecord]:
        """Active participants WITH a window whose deadline (``last_message_at`` -- ``created_at`` when the thread has
        no message yet -- plus the window) is at or before ``agora``. Platform-wide (the scheduler's read)."""
        ...

    def list_eventos(self, org_id: UUID, thread_id: UUID) -> list[ParticipanteEvento]:
        """The thread's transition audit, oldest first."""
        ...

    def list_abertos(self, org_id: UUID, agent_id: UUID) -> list[ThreadAberto]:
        """Every thread where ``agent_id`` is the ACTIVE participant (drain progress)."""
        ...

    def contar_fora_do_ar(self, org_id: UUID, agent_id: UUID) -> dict[str, int]:
        """How many threads the agent is NOT answering, by participant estado: ``{"pausado": n, "concluido": n, "transferido": n}``
        (the "N aberta(s)" counter only counts ``ativo``, which used to hide a paused / concluded test conversation)."""
        ...

    # ── the follow-up cap (migration 080) ────────────────────────────────
    def registrar_retomada(
        self, org_id: UUID, thread_id: UUID, agent_id: UUID, resultado: str, tier: str | None = None
    ) -> None:
        """Append ONE re-engagement outcome (``enviada`` | ``recusada_limite`` | ``ignorada``). Append-only."""
        ...

    def contar_retomadas_seguidas(
        self, org_id: UUID, thread_id: UUID, agent_id: UUID, desde: datetime | None
    ) -> int:
        """``enviada`` rows of this agent in the thread AFTER ``desde`` (the lead's last message; ``None`` = all):
        the follow-ups in a row with no reply. A lead reply moves ``desde`` forward, resetting the count with no write."""
        ...

    # ── mandatory skills (D7) ────────────────────────────────────────────
    def registrar_abertura_skill(
        self, org_id: UUID, thread_id: UUID, skill: str, compiled_hash: str
    ) -> None:
        """Record that ``skill`` was opened in this thread under ``compiled_hash``. Idempotent."""
        ...

    def skill_aberta(self, org_id: UUID, thread_id: UUID, skill: str, compiled_hash: str) -> bool: ...


# ── Fake ────────────────────────────────────────────────────────────────────


class FakeThreadStore:
    """In-memory :class:`ThreadStore`. ``conversations`` (a ``ConversationStore``)
    is only needed by :meth:`list_abertos` (the last-lead-message clock)."""

    def __init__(self, conversations: Any = None) -> None:
        self._conversations = conversations
        self._leads: dict[UUID, LeadRefRecord] = {}
        self._participantes: dict[tuple[UUID, UUID], ParticipanteRecord] = {}
        self._eventos: list[ParticipanteEvento] = []
        self._skills: set[tuple[UUID, str, str]] = set()
        self._handoffs: dict[UUID, HandoffRecord] = {}
        self._opt_out_eventos: list[OptOutEventoRecord] = []
        self._retomadas: list[dict[str, Any]] = []

    # lead identity
    def upsert_lead_ref(
        self, org_id: UUID, ref_externa: str, *, crm_lead_id: UUID | None = None,
        contato: dict[str, Any] | None = None, produto: str = PRODUTO_SW,
    ) -> LeadRefRecord:
        now = utcnow()
        existing = self.get_lead_ref_by_externa(org_id, ref_externa, produto=produto)
        if existing is None:
            rec = LeadRefRecord(
                id=uuid4(), org_id=org_id, produto=produto, ref_externa=ref_externa,
                crm_lead_id=crm_lead_id, contato=dict(contato) if contato is not None else None,
                created_at=now, updated_at=now,
            )
        else:
            rec = replace(
                existing,
                crm_lead_id=crm_lead_id if crm_lead_id is not None else existing.crm_lead_id,
                contato=dict(contato) if contato is not None else existing.contato,
                updated_at=now,
            )
        self._leads[rec.id] = rec
        return rec

    def get_lead_ref(self, org_id: UUID, id: UUID) -> LeadRefRecord | None:
        rec = self._leads.get(id)
        return rec if rec is not None and rec.org_id == org_id else None

    def get_lead_ref_by_externa(
        self, org_id: UUID, ref_externa: str, *, produto: str = PRODUTO_SW
    ) -> LeadRefRecord | None:
        for rec in self._leads.values():
            if rec.org_id == org_id and rec.produto == produto and rec.ref_externa == ref_externa:
                return rec
        return None

    def registrar_opt_in(
        self, org_id: UUID, ref_externa: str, *, origem: str, em: datetime | None = None
    ) -> LeadRefRecord:
        if origem not in OPT_IN_ORIGENS:
            raise ValueError(f"origem must be one of {OPT_IN_ORIGENS}; got {origem!r}")
        lead = self.upsert_lead_ref(org_id, ref_externa)
        lead = replace(lead, opt_in_em=em or utcnow(), opt_in_origem=origem, updated_at=utcnow())
        self._leads[lead.id] = lead
        return lead

    def registrar_opt_out(self, org_id: UUID, ref_externa: str, *, em: datetime | None = None) -> int:
        r = self.registrar_opt_out_evento(org_id, ref_externa, em=em)
        return r.participantes_encerrados if r.encontrado else -1

    def registrar_opt_out_evento(
        self, org_id: UUID, ref_externa: str, *, em: datetime | None = None, origem: str = "integracao",
        motivo: str | None = None, mensagem_lead: str | None = None, agent_id: UUID | None = None,
        thread_id: UUID | None = None, ator_user_id: UUID | None = None,
    ) -> OptOutResultado:
        if origem not in OPT_OUT_ORIGENS:
            raise ValueError(f"origem must be one of {OPT_OUT_ORIGENS}; got {origem!r}")
        lead = self.get_lead_ref_by_externa(org_id, ref_externa)
        if lead is None:
            return OptOutResultado(False, 0, None, False)
        em = em or utcnow()
        ja_em_vigor = lead.opt_out_ativo
        if not ja_em_vigor:
            self._leads[lead.id] = replace(lead, opt_out_em=em, updated_at=utcnow())
        moved = self._encerrar_participacoes_do_lead(org_id, lead.id)
        existente = self._ultimo_opt_out_tipo(org_id, lead.id) if ja_em_vigor else None
        if existente is not None:
            return OptOutResultado(True, moved, existente, False)
        evento = OptOutEventoRecord(
            id=uuid4(), org_id=org_id, lead_ref_id=lead.id, em=em, origem=origem, agent_id=agent_id,
            thread_id=thread_id, ator_user_id=ator_user_id,
            motivo=(motivo or "").strip()[:OPT_OUT_MOTIVO_MAX] or OPT_OUT_MOTIVO_PADRAO,
            mensagem_lead=(mensagem_lead or None) and mensagem_lead[:OPT_OUT_MENSAGEM_MAX],
            participantes_encerrados=moved, notificacao_status="pendente", notificacao_erro=None,
            notificado_em=None, created_at=utcnow(),
        )
        self._opt_out_eventos.append(evento)
        return OptOutResultado(True, moved, evento, True)

    def _ultimo_opt_out_tipo(self, org_id: UUID, lead_ref_id: UUID) -> OptOutEventoRecord | None:
        do_lead = [
            e for e in self._opt_out_eventos
            if e.org_id == org_id and e.lead_ref_id == lead_ref_id and e.tipo == "opt_out"
        ]
        return max(do_lead, key=lambda e: (e.em, e.created_at)) if do_lead else None

    def reativar_lead(
        self, org_id: UUID, ref_externa: str, *, ator_user_id: UUID, motivo: str, em: datetime | None = None,
    ) -> ReativacaoResultado:
        lead = self.get_lead_ref_by_externa(org_id, ref_externa)
        if lead is None:
            return ReativacaoResultado(False, False, None)
        if not lead.opt_out_ativo:
            return ReativacaoResultado(True, False, None)
        em = max(em or utcnow(), lead.opt_out_em)
        self._leads[lead.id] = replace(
            lead, opt_in_em=em, opt_in_origem=OPT_IN_ORIGEM_REATIVACAO, updated_at=utcnow(),
        )
        evento = OptOutEventoRecord(
            id=uuid4(), org_id=org_id, lead_ref_id=lead.id, em=em, origem="operador", agent_id=None, thread_id=None,
            ator_user_id=ator_user_id, motivo=motivo.strip()[:OPT_OUT_MOTIVO_MAX], mensagem_lead=None,
            participantes_encerrados=0, notificacao_status="pendente", notificacao_erro=None, notificado_em=None,
            created_at=utcnow(), tipo="reativacao",
        )
        self._opt_out_eventos.append(evento)
        return ReativacaoResultado(True, True, evento)

    def get_opt_out_evento(self, org_id: UUID, evento_id: UUID) -> OptOutEventoRecord | None:
        return next((e for e in self._opt_out_eventos if e.id == evento_id and e.org_id == org_id), None)

    def ultimo_opt_out_evento(self, org_id: UUID, lead_ref_id: UUID) -> OptOutEventoRecord | None:
        do_lead = [e for e in self._opt_out_eventos if e.org_id == org_id and e.lead_ref_id == lead_ref_id]
        return max(do_lead, key=lambda e: (e.em, e.created_at)) if do_lead else None

    def listar_opt_out_eventos(
        self, org_id: UUID, *, limit: int = 50, cursor: str | None = None, lead_ref_id: UUID | None = None,
    ) -> tuple[list[OptOutEventoRecord], str | None]:
        rows = sorted(
            (e for e in self._opt_out_eventos if e.org_id == org_id and (lead_ref_id is None or e.lead_ref_id == lead_ref_id)),
            key=lambda e: (e.em, str(e.id)), reverse=True,
        )
        if cursor:
            c_em, c_id = _decodificar_cursor(cursor)
            rows = [e for e in rows if (e.em, str(e.id)) < (c_em, str(c_id))]
        page = rows[:limit]
        return page, (_codificar_cursor(page[-1]) if len(rows) > limit else None)

    def marcar_notificacao_opt_out(
        self, org_id: UUID, evento_id: UUID, *, status: str, erro: str | None = None
    ) -> OptOutEventoRecord | None:
        if status not in NOTIFICACAO_STATUS:
            raise ValueError(f"status must be one of {NOTIFICACAO_STATUS}; got {status!r}")
        atual = self.get_opt_out_evento(org_id, evento_id)
        if atual is None:
            return None
        novo = replace(
            atual, notificacao_status=status, notificacao_erro=(erro or None) if status == "falhou" else None,
            notificado_em=utcnow() if status == "enviada" else None,
        )
        self._opt_out_eventos[self._opt_out_eventos.index(atual)] = novo
        return novo

    def _encerrar_participacoes_do_lead(self, org_id: UUID, lead_id: UUID) -> int:
        moved = 0
        for key, p in list(self._participantes.items()):
            if p.org_id != org_id or p.estado not in ("ativo", "pausado"):
                continue
            conv = self._conversations.get(org_id, p.thread_id) if self._conversations is not None else None
            if conv is None or conv.lead_ref_id != lead_id:
                continue
            self._participantes[key] = replace(p, estado="encerrado", motivo="opt_out", saiu_em=utcnow(), pausado_ate=None)
            self._evento(org_id, p.thread_id, p.agent_id, p.estado, "encerrado", "sistema", None, "opt_out", None)
            moved += 1
        return moved

    # participants
    def _evento(
        self, org_id: UUID, thread_id: UUID, agent_id: UUID, de: str | None, para: str,
        ator_tipo: str, ator_id: UUID | None, motivo: str | None, ate: datetime | None = None,
    ) -> None:
        self._eventos.append(ParticipanteEvento(
            id=uuid4(), org_id=org_id, thread_id=thread_id, agent_id=agent_id, de=de, para=para,
            ator_tipo=ator_tipo, ator_id=ator_id, motivo=motivo, created_at=utcnow(), ate=ate,
        ))

    def _outro_ativo(self, org_id: UUID, thread_id: UUID, agent_id: UUID) -> bool:
        return any(
            p.thread_id == thread_id and p.org_id == org_id and p.agent_id != agent_id and p.estado == "ativo"
            for p in self._participantes.values()
        )

    def add_participante(
        self, org_id: UUID, thread_id: UUID, agent_id: UUID, *, motivo: str | None = None,
        ator_tipo: str = "sistema", ator_id: UUID | None = None,
    ) -> ParticipanteRecord:
        existing = self._participantes.get((thread_id, agent_id))
        if existing is not None and existing.org_id == org_id:
            return existing
        if self._outro_ativo(org_id, thread_id, agent_id):
            raise OutroAgenteAtivo("another agent is the active participant of this thread")
        rec = ParticipanteRecord(
            thread_id=thread_id, agent_id=agent_id, org_id=org_id, estado="ativo",
            entrou_em=utcnow(), saiu_em=None, motivo=motivo, ultimo_turno_em=None,
        )
        self._participantes[(thread_id, agent_id)] = rec
        self._evento(org_id, thread_id, agent_id, None, "ativo", ator_tipo, ator_id, motivo)
        return rec

    def get_participante(self, org_id: UUID, thread_id: UUID, agent_id: UUID) -> ParticipanteRecord | None:
        rec = self._participantes.get((thread_id, agent_id))
        return rec if rec is not None and rec.org_id == org_id else None

    def list_participantes(self, org_id: UUID, thread_id: UUID) -> list[ParticipanteRecord]:
        rows = [p for p in self._participantes.values() if p.org_id == org_id and p.thread_id == thread_id]
        rows.sort(key=lambda p: p.entrou_em)
        return rows

    def transicionar(
        self, org_id: UUID, thread_id: UUID, agent_id: UUID, *, de: Sequence[str], para: str,
        ator_tipo: str, ator_id: UUID | None = None, motivo: str | None = None,
        ate: datetime | None = None,
    ) -> bool:
        if para not in ESTADOS:
            raise ValueError(f"estado must be one of {ESTADOS}; got {para!r}")
        if ator_tipo not in ATOR_TIPOS:
            raise ValueError(f"ator_tipo must be one of {ATOR_TIPOS}; got {ator_tipo!r}")
        rec = self.get_participante(org_id, thread_id, agent_id)
        if rec is None:
            raise NotFound(f"participante {agent_id} not found in thread {thread_id}")
        if rec.estado not in de:
            return False
        if para == "ativo" and self._outro_ativo(org_id, thread_id, agent_id):
            raise OutroAgenteAtivo("another agent is the active participant of this thread")
        now = utcnow()
        saiu = None if para == "ativo" else (rec.saiu_em if para == "pausado" else now)
        self._participantes[(thread_id, agent_id)] = replace(
            rec, estado=para, motivo=motivo, saiu_em=saiu, pausado_ate=ate if para == "pausado" else None,
            fecha_inativo_min=None,  # a window belongs to the stretch it was set in: any move ends it
        )
        self._evento(org_id, thread_id, agent_id, rec.estado, para, ator_tipo, ator_id, motivo, ate)
        return True

    def registrar_handoff(
        self, org_id: UUID, thread_id: UUID, de_agent_id: UUID, *, para: HandoffDestino, motivo_codigo: str,
        resumo: str, perfil: dict[str, Any] | None = None, identificacao_completa: bool = False,
        identificacao_mascarada: dict[str, Any] | None = None, perguntas_abertas: Sequence[Any] = (),
        compromissos: Sequence[Any] = (), para_estado: str = "transferido",
        de: Sequence[str] = ("ativo",), ator_tipo: str = "agente", ator_id: UUID | None = None,
    ) -> HandoffRecord:
        if para_estado not in HANDOFF_ESTADOS:
            raise ValueError(f"para_estado must be one of {HANDOFF_ESTADOS}")
        if not motivo_codigo or not resumo:
            raise ValueError("a hand-off needs motivo_codigo and resumo")
        giver = self.get_participante(org_id, thread_id, de_agent_id)
        if giver is None:
            raise NotFound(f"participante {de_agent_id} not found in thread {thread_id}")
        if giver.estado not in de:
            raise Conflict("participante_estado_mudou")
        if para.tipo == "agente" and any(
            p.thread_id == thread_id and p.org_id == org_id and p.estado == "ativo"
            and p.agent_id not in (de_agent_id, para.agent_id)
            for p in self._participantes.values()
        ):
            raise OutroAgenteAtivo("another agent is the active participant of this thread")  # the giver leaves first
        lead_ref_id = None
        if self._conversations is not None:
            lead_ref_id = self._conversations.get(org_id, thread_id).lead_ref_id
        rec = HandoffRecord(
            id=uuid4(), org_id=org_id, thread_id=thread_id, lead_ref_id=lead_ref_id, de_agent_id=de_agent_id,
            para=para, motivo_codigo=motivo_codigo, resumo=resumo, perfil=dict(perfil or {}),
            identificacao_completa=identificacao_completa,
            identificacao_mascarada=dict(identificacao_mascarada or {}),
            perguntas_abertas=list(perguntas_abertas), compromissos=list(compromissos), created_at=utcnow(),
        )
        self._handoffs[rec.id] = rec  # the note first, then the move (one transaction in the Real store)
        self.transicionar(
            org_id, thread_id, de_agent_id, de=de, para=para_estado, ator_tipo=ator_tipo, ator_id=ator_id,
            motivo=motivo_codigo,
        )
        if para.tipo == "agente":
            now = utcnow()
            self._participantes[(thread_id, para.agent_id)] = ParticipanteRecord(
                thread_id=thread_id, agent_id=para.agent_id, org_id=org_id, estado="ativo", entrou_em=now,
                saiu_em=None, motivo=motivo_codigo, ultimo_turno_em=None,
            )
            self._evento(org_id, thread_id, para.agent_id, None, "ativo", ator_tipo, ator_id, motivo_codigo)
        return rec

    def get_handoff(self, org_id: UUID, handoff_id: UUID) -> HandoffRecord | None:
        rec = self._handoffs.get(handoff_id)
        return rec if rec is not None and rec.org_id == org_id else None

    def list_handoffs(self, org_id: UUID, thread_id: UUID) -> list[HandoffRecord]:
        rows = [h for h in self._handoffs.values() if h.org_id == org_id and h.thread_id == thread_id]
        rows.sort(key=lambda h: h.created_at)
        return rows

    def ultimo_handoff(
        self, org_id: UUID, thread_id: UUID, *, para_agent_id: UUID | None = None
    ) -> HandoffRecord | None:
        rows = [h for h in self.list_handoffs(org_id, thread_id)
                if para_agent_id is None or h.para.agent_id == para_agent_id]
        return rows[-1] if rows else None

    def aceitar_handoff(self, org_id: UUID, handoff_id: UUID, user_id: UUID) -> HandoffRecord:
        rec = self.get_handoff(org_id, handoff_id)
        if rec is None:
            raise NotFound(f"handoff {handoff_id} not found")
        if rec.aceito_em is None:
            rec = replace(rec, aceito_em=utcnow(), aceito_por=user_id)
            self._handoffs[rec.id] = rec
        return rec

    def marcar_turno(self, org_id: UUID, thread_id: UUID, agent_id: UUID) -> None:
        rec = self.get_participante(org_id, thread_id, agent_id)
        if rec is not None:
            self._participantes[(thread_id, agent_id)] = replace(rec, ultimo_turno_em=utcnow())

    def definir_janela_inatividade(self, org_id, thread_id, agent_id, minutos):
        rec = self.get_participante(org_id, thread_id, agent_id)
        if rec is None:
            raise NotFound(f"participante {agent_id} not found in thread {thread_id}")
        self._participantes[(thread_id, agent_id)] = replace(rec, fecha_inativo_min=minutos)

    def list_inativos_vencidos(self, agora: datetime) -> list[ParticipanteRecord]:
        out = []
        for p in self._participantes.values():
            if p.estado != "ativo" or p.fecha_inativo_min is None or self._conversations is None:
                continue
            try:
                conv = self._conversations.get(p.org_id, p.thread_id)
            except NotFound:
                continue
            ultima = conv.last_message_at or conv.created_at
            if ultima + timedelta(minutes=p.fecha_inativo_min) <= agora:
                out.append(p)
        return out

    def list_eventos(self, org_id: UUID, thread_id: UUID) -> list[ParticipanteEvento]:
        return [e for e in self._eventos if e.org_id == org_id and e.thread_id == thread_id]

    def list_abertos(self, org_id: UUID, agent_id: UUID) -> list[ThreadAberto]:
        out = []
        for p in self._participantes.values():
            if p.org_id != org_id or p.agent_id != agent_id or p.estado != "ativo":
                continue
            ultima = None
            if self._conversations is not None:
                try:
                    ultima = self._conversations.get(org_id, p.thread_id).ultima_mensagem_lead_em
                except NotFound:
                    continue  # the thread is gone (purged): not open
            out.append(ThreadAberto(p.thread_id, p.agent_id, p.entrou_em, ultima))
        return out

    def contar_fora_do_ar(self, org_id: UUID, agent_id: UUID) -> dict[str, int]:
        out = {"pausado": 0, "concluido": 0, "transferido": 0}
        for p in self._participantes.values():
            if p.org_id == org_id and p.agent_id == agent_id and p.estado in out:
                out[p.estado] += 1
        return out

    # the follow-up cap
    def registrar_retomada(
        self, org_id: UUID, thread_id: UUID, agent_id: UUID, resultado: str, tier: str | None = None
    ) -> None:
        if resultado not in RETOMADA_RESULTADOS:
            raise ValueError(f"resultado must be one of {RETOMADA_RESULTADOS}; got {resultado!r}")
        self._retomadas.append({
            "org_id": org_id, "thread_id": thread_id, "agent_id": agent_id, "resultado": resultado, "tier": tier,
            "created_at": utcnow(),
        })

    def contar_retomadas_seguidas(
        self, org_id: UUID, thread_id: UUID, agent_id: UUID, desde: datetime | None
    ) -> int:
        return sum(
            1 for r in self._retomadas
            if r["org_id"] == org_id and r["thread_id"] == thread_id and r["agent_id"] == agent_id
            and r["resultado"] == "enviada" and (desde is None or r["created_at"] > _dt(desde))
        )

    # skills
    def registrar_abertura_skill(self, org_id: UUID, thread_id: UUID, skill: str, compiled_hash: str) -> None:
        self._skills.add((thread_id, skill, compiled_hash))

    def skill_aberta(self, org_id: UUID, thread_id: UUID, skill: str, compiled_hash: str) -> bool:
        return (thread_id, skill, compiled_hash) in self._skills

    # test-double halves of the SQL cascades (the Real ones are FK cascades / agents.apagar_lead)
    def purge_thread(self, org_id: UUID, thread_id: UUID) -> None:
        """Participants, events and skill openings go with their thread."""
        for key in [k for k, p in self._participantes.items() if p.org_id == org_id and p.thread_id == thread_id]:
            del self._participantes[key]
        self._eventos = [e for e in self._eventos if not (e.org_id == org_id and e.thread_id == thread_id)]
        self._skills = {s for s in self._skills if s[0] != thread_id}
        self._retomadas = [r for r in self._retomadas if not (r["org_id"] == org_id and r["thread_id"] == thread_id)]
        self._handoffs = {k: h for k, h in self._handoffs.items() if not (h.org_id == org_id and h.thread_id == thread_id)}

    def purge_lead_ref(self, org_id: UUID, lead_ref_id: UUID) -> None:
        rec = self._leads.get(lead_ref_id)
        if rec is not None and rec.org_id == org_id:
            del self._leads[lead_ref_id]


# ── Real ────────────────────────────────────────────────────────────────────


class SupabaseThreadStore:
    """Real :class:`ThreadStore` — Postgres via the admin client (PostgREST)."""

    def __init__(self, client: Any) -> None:
        self._client = client

    def _t(self, table: str):
        return self._client.schema(_SCHEMA).table(table)

    # lead identity
    def upsert_lead_ref(
        self, org_id: UUID, ref_externa: str, *, crm_lead_id: UUID | None = None,
        contato: dict[str, Any] | None = None, produto: str = PRODUTO_SW,
    ) -> LeadRefRecord:
        existing = self.get_lead_ref_by_externa(org_id, ref_externa, produto=produto)
        patch: dict[str, Any] = {}
        if crm_lead_id is not None:
            patch["crm_lead_id"] = str(crm_lead_id)
        if contato is not None:
            patch["contato"] = contato
        if existing is not None:
            if not patch:
                return existing
            resp = (
                self._t("lead_refs").update(patch)
                .eq("id", str(existing.id)).eq("org_id", str(org_id)).execute()
            )
            rows = resp.data or []
            return self._lead(rows[0]) if rows else existing
        payload = {"org_id": str(org_id), "produto": produto, "ref_externa": ref_externa, **patch}
        try:
            resp = exec_query(self._t("lead_refs").insert(payload), unique_code="lead_ref_exists")
        except Conflict:
            # A concurrent first call of the same lead won the unique: reuse ITS row.
            winner = self.get_lead_ref_by_externa(org_id, ref_externa, produto=produto)
            if winner is None:  # pragma: no cover — the conflicting row vanished mid-flight
                raise
            return winner
        rows = resp.data or []
        return self._lead(rows[0])

    def get_lead_ref(self, org_id: UUID, id: UUID) -> LeadRefRecord | None:
        rows = (
            self._t("lead_refs").select("*").eq("id", str(id)).eq("org_id", str(org_id)).execute().data or []
        )
        return self._lead(rows[0]) if rows else None

    def get_lead_ref_by_externa(
        self, org_id: UUID, ref_externa: str, *, produto: str = PRODUTO_SW
    ) -> LeadRefRecord | None:
        rows = (
            self._t("lead_refs").select("*")
            .eq("org_id", str(org_id)).eq("produto", produto).eq("ref_externa", ref_externa)
            .limit(1).execute().data or []
        )
        return self._lead(rows[0]) if rows else None

    def registrar_opt_in(
        self, org_id: UUID, ref_externa: str, *, origem: str, em: datetime | None = None
    ) -> LeadRefRecord:
        if origem not in OPT_IN_ORIGENS:
            raise ValueError(f"origem must be one of {OPT_IN_ORIGENS}; got {origem!r}")
        lead = self.upsert_lead_ref(org_id, ref_externa)
        rows = (
            self._t("lead_refs")
            .update({"opt_in_em": (em or utcnow()).isoformat(), "opt_in_origem": origem})
            .eq("id", str(lead.id)).eq("org_id", str(org_id)).execute().data or []
        )
        return self._lead(rows[0]) if rows else lead

    def registrar_opt_out(self, org_id: UUID, ref_externa: str, *, em: datetime | None = None) -> int:
        r = self.registrar_opt_out_evento(org_id, ref_externa, em=em)
        return r.participantes_encerrados if r.encontrado else -1

    def registrar_opt_out_evento(
        self, org_id: UUID, ref_externa: str, *, em: datetime | None = None, origem: str = "integracao",
        motivo: str | None = None, mensagem_lead: str | None = None, agent_id: UUID | None = None,
        thread_id: UUID | None = None, ator_user_id: UUID | None = None,
    ) -> OptOutResultado:
        if origem not in OPT_OUT_ORIGENS:
            raise ValueError(f"origem must be one of {OPT_OUT_ORIGENS}; got {origem!r}")
        resp = exec_rpc(self._client, _SCHEMA, "registrar_opt_out", {
            "p_org_id": str(org_id), "p_produto": PRODUTO_SW, "p_ref_externa": ref_externa,
            "p_em": (em or utcnow()).isoformat(), "p_origem": origem, "p_motivo": motivo,
            "p_mensagem_lead": mensagem_lead,
            "p_agent_id": str(agent_id) if agent_id else None,
            "p_thread_id": str(thread_id) if thread_id else None,
            "p_ator_user_id": str(ator_user_id) if ator_user_id else None,
        })
        data = resp.data
        if isinstance(data, list):
            data = data[0] if data else None
        if not isinstance(data, dict):
            raise RuntimeError("registrar_opt_out returned no result")
        if not data.get("encontrado"):
            return OptOutResultado(False, 0, None, False)
        evento = self.get_opt_out_evento(org_id, UUID(str(data["evento_id"]))) if data.get("evento_id") else None
        return OptOutResultado(True, int(data.get("participantes_encerrados") or 0), evento, bool(data.get("evento_novo")))

    def reativar_lead(
        self, org_id: UUID, ref_externa: str, *, ator_user_id: UUID, motivo: str, em: datetime | None = None,
    ) -> ReativacaoResultado:
        resp = exec_rpc(self._client, _SCHEMA, "reativar_lead", {
            "p_org_id": str(org_id), "p_produto": PRODUTO_SW, "p_ref_externa": ref_externa,
            "p_ator_user_id": str(ator_user_id), "p_motivo": motivo,
            "p_em": em.isoformat() if em is not None else None,
        })
        data = resp.data
        if isinstance(data, list):
            data = data[0] if data else None
        if not isinstance(data, dict):
            raise RuntimeError("reativar_lead returned no result")
        if not data.get("encontrado"):
            return ReativacaoResultado(False, False, None)
        if not data.get("reativado"):
            return ReativacaoResultado(True, False, None)
        evento = self.get_opt_out_evento(org_id, UUID(str(data["evento_id"])))
        return ReativacaoResultado(True, True, evento)

    def get_opt_out_evento(self, org_id: UUID, evento_id: UUID) -> OptOutEventoRecord | None:
        rows = (
            self._t("lead_opt_out_eventos").select("*")
            .eq("org_id", str(org_id)).eq("id", str(evento_id)).limit(1).execute().data or []
        )
        return self._opt_out_evento(rows[0]) if rows else None

    def ultimo_opt_out_evento(self, org_id: UUID, lead_ref_id: UUID) -> OptOutEventoRecord | None:
        rows = (
            self._t("lead_opt_out_eventos").select("*")
            .eq("org_id", str(org_id)).eq("lead_ref_id", str(lead_ref_id))
            .order("em", desc=True).order("created_at", desc=True).limit(1).execute().data or []
        )
        return self._opt_out_evento(rows[0]) if rows else None

    def listar_opt_out_eventos(
        self, org_id: UUID, *, limit: int = 50, cursor: str | None = None, lead_ref_id: UUID | None = None,
    ) -> tuple[list[OptOutEventoRecord], str | None]:
        q = self._t("lead_opt_out_eventos").select("*").eq("org_id", str(org_id))
        if lead_ref_id is not None:
            q = q.eq("lead_ref_id", str(lead_ref_id))
        if cursor:
            c_em, c_id = _decodificar_cursor(cursor)
            em = c_em.isoformat().replace("+00:00", "Z")
            q = q.or_(f"em.lt.{em},and(em.eq.{em},id.lt.{c_id})")
        rows = q.order("em", desc=True).order("id", desc=True).limit(limit + 1).execute().data or []
        page = [self._opt_out_evento(r) for r in rows[:limit]]
        return page, (_codificar_cursor(page[-1]) if len(rows) > limit else None)

    def marcar_notificacao_opt_out(
        self, org_id: UUID, evento_id: UUID, *, status: str, erro: str | None = None
    ) -> OptOutEventoRecord | None:
        if status not in NOTIFICACAO_STATUS:
            raise ValueError(f"status must be one of {NOTIFICACAO_STATUS}; got {status!r}")
        patch = {
            "notificacao_status": status,
            "notificacao_erro": (erro or None) if status == "falhou" else None,
            "notificado_em": utcnow_iso() if status == "enviada" else None,
        }
        rows = (
            self._t("lead_opt_out_eventos").update(patch)
            .eq("org_id", str(org_id)).eq("id", str(evento_id)).execute().data or []
        )
        return self._opt_out_evento(rows[0]) if rows else None

    # participants
    def add_participante(
        self, org_id: UUID, thread_id: UUID, agent_id: UUID, *, motivo: str | None = None,
        ator_tipo: str = "sistema", ator_id: UUID | None = None,
    ) -> ParticipanteRecord:
        existing = self.get_participante(org_id, thread_id, agent_id)
        if existing is not None:
            return existing
        payload = {
            "thread_id": str(thread_id), "agent_id": str(agent_id), "org_id": str(org_id),
            "estado": "ativo", "motivo": motivo,
        }
        try:
            resp = exec_query(self._t("thread_participantes").insert(payload), unique_code="participante_exists")
        except Conflict as exc:
            # Either the (thread, agent) PK (a concurrent join of the SAME agent: reuse it) or
            # the one-active index (ANOTHER agent is active).
            winner = self.get_participante(org_id, thread_id, agent_id)
            if winner is not None:
                return winner
            raise OutroAgenteAtivo("another agent is the active participant of this thread") from exc
        rec = self._participante((resp.data or [payload])[0])
        exec_query(self._t("thread_participante_eventos").insert({
            "org_id": str(org_id), "thread_id": str(thread_id), "agent_id": str(agent_id),
            "de": None, "para": "ativo", "ator_tipo": ator_tipo,
            "ator_id": str(ator_id) if ator_id else None, "motivo": motivo,
        }))
        return rec

    def get_participante(self, org_id: UUID, thread_id: UUID, agent_id: UUID) -> ParticipanteRecord | None:
        rows = (
            self._t("thread_participantes").select("*")
            .eq("org_id", str(org_id)).eq("thread_id", str(thread_id)).eq("agent_id", str(agent_id))
            .limit(1).execute().data or []
        )
        return self._participante(rows[0]) if rows else None

    def list_participantes(self, org_id: UUID, thread_id: UUID) -> list[ParticipanteRecord]:
        rows = (
            self._t("thread_participantes").select("*")
            .eq("org_id", str(org_id)).eq("thread_id", str(thread_id))
            .order("entrou_em").limit(100).execute().data or []
        )
        return [self._participante(r) for r in rows]

    def transicionar(
        self, org_id: UUID, thread_id: UUID, agent_id: UUID, *, de: Sequence[str], para: str,
        ator_tipo: str, ator_id: UUID | None = None, motivo: str | None = None,
        ate: datetime | None = None,
    ) -> bool:
        if para not in ESTADOS:
            raise ValueError(f"estado must be one of {ESTADOS}; got {para!r}")
        if ator_tipo not in ATOR_TIPOS:
            raise ValueError(f"ator_tipo must be one of {ATOR_TIPOS}; got {ator_tipo!r}")
        try:
            resp = exec_rpc(self._client, _SCHEMA, "set_participante_estado", {
                "p_org_id": str(org_id), "p_thread_id": str(thread_id), "p_agent_id": str(agent_id),
                "p_de": list(de), "p_para": para, "p_ator_tipo": ator_tipo,
                "p_ator_id": str(ator_id) if ator_id else None, "p_motivo": motivo,
                "p_ate": ate.isoformat() if ate is not None else None,
            }, unique_code="outro_agente_ativo")
        except Conflict as exc:
            raise OutroAgenteAtivo("another agent is the active participant of this thread") from exc
        moved = bool(resp.data)
        if moved:
            # a window belongs to the stretch it was set in: any move ends it (a re-activated agent must not be
            # closed at once by a stale deadline). Idempotent, so a lost write is only a stale NULL-able column.
            (
                self._t("thread_participantes").update({"fecha_inativo_min": None})
                .eq("org_id", str(org_id)).eq("thread_id", str(thread_id)).eq("agent_id", str(agent_id))
                .not_.is_("fecha_inativo_min", "null").execute()
            )
        return moved

    def registrar_handoff(
        self, org_id: UUID, thread_id: UUID, de_agent_id: UUID, *, para: HandoffDestino, motivo_codigo: str,
        resumo: str, perfil: dict[str, Any] | None = None, identificacao_completa: bool = False,
        identificacao_mascarada: dict[str, Any] | None = None, perguntas_abertas: Sequence[Any] = (),
        compromissos: Sequence[Any] = (), para_estado: str = "transferido",
        de: Sequence[str] = ("ativo",), ator_tipo: str = "agente", ator_id: UUID | None = None,
    ) -> HandoffRecord:
        if not motivo_codigo or not resumo:
            raise ValueError("a hand-off needs motivo_codigo and resumo")
        if para_estado not in HANDOFF_ESTADOS:
            raise ValueError(f"para_estado must be one of {HANDOFF_ESTADOS}")
        if ator_tipo not in ATOR_TIPOS:
            raise ValueError(f"ator_tipo must be one of {ATOR_TIPOS}; got {ator_tipo!r}")
        try:
            resp = exec_rpc(self._client, _SCHEMA, "transferir_thread", {
                "p_org_id": str(org_id), "p_thread_id": str(thread_id), "p_de_agent_id": str(de_agent_id),
                "p_de": list(de), "p_para_estado": para_estado, "p_para_tipo": para.tipo,
                "p_para_agent_id": str(para.agent_id) if para.agent_id else None,
                "p_para_user_id": str(para.user_id) if para.user_id else None, "p_para_papel": para.papel,
                "p_motivo_codigo": motivo_codigo, "p_resumo": resumo,
                "p_perguntas": list(perguntas_abertas), "p_compromissos": list(compromissos),
                "p_ator_tipo": ator_tipo, "p_ator_id": str(ator_id) if ator_id else None,
                "p_perfil": perfil or {}, "p_identificacao_completa": identificacao_completa,
                "p_identificacao_mascarada": identificacao_mascarada or {},
            }, unique_code="outro_agente_ativo")
        except Conflict as exc:
            if getattr(exc, "code", None) == "outro_agente_ativo":
                raise OutroAgenteAtivo("another agent is the active participant of this thread") from exc
            raise  # participante_estado_mudou: the giver moved under us, the note was rolled back
        found = self.get_handoff(org_id, UUID(str(resp.data)))
        if found is None:  # pragma: no cover — the row the RPC just wrote vanished
            raise NotFound("handoff vanished after being written")
        return found

    def get_handoff(self, org_id: UUID, handoff_id: UUID) -> HandoffRecord | None:
        rows = (
            self._t("thread_handoffs").select("*")
            .eq("id", str(handoff_id)).eq("org_id", str(org_id)).limit(1).execute().data or []
        )
        return self._handoff(rows[0]) if rows else None

    def list_handoffs(self, org_id: UUID, thread_id: UUID) -> list[HandoffRecord]:
        rows = (
            self._t("thread_handoffs").select("*")
            .eq("org_id", str(org_id)).eq("thread_id", str(thread_id))
            .order("created_at").limit(200).execute().data or []
        )
        return [self._handoff(r) for r in rows]

    def ultimo_handoff(
        self, org_id: UUID, thread_id: UUID, *, para_agent_id: UUID | None = None
    ) -> HandoffRecord | None:
        q = self._t("thread_handoffs").select("*").eq("org_id", str(org_id)).eq("thread_id", str(thread_id))
        if para_agent_id is not None:
            q = q.eq("para_agent_id", str(para_agent_id))
        rows = q.order("created_at", desc=True).limit(1).execute().data or []
        return self._handoff(rows[0]) if rows else None

    def aceitar_handoff(self, org_id: UUID, handoff_id: UUID, user_id: UUID) -> HandoffRecord:
        # Conditional on `aceito_em IS NULL`: the first acceptance wins, a retry changes nothing.
        (
            self._t("thread_handoffs")
            .update({"aceito_em": utcnow_iso(), "aceito_por": str(user_id)})
            .eq("id", str(handoff_id)).eq("org_id", str(org_id)).is_("aceito_em", "null").execute()
        )
        found = self.get_handoff(org_id, handoff_id)
        if found is None:
            raise NotFound(f"handoff {handoff_id} not found")
        return found

    def marcar_turno(self, org_id: UUID, thread_id: UUID, agent_id: UUID) -> None:
        (
            self._t("thread_participantes").update({"ultimo_turno_em": utcnow_iso()})
            .eq("org_id", str(org_id)).eq("thread_id", str(thread_id)).eq("agent_id", str(agent_id))
            .execute()
        )

    def definir_janela_inatividade(self, org_id, thread_id, agent_id, minutos):
        (
            self._t("thread_participantes").update({"fecha_inativo_min": minutos})
            .eq("org_id", str(org_id)).eq("thread_id", str(thread_id)).eq("agent_id", str(agent_id))
            .execute()
        )

    def list_inativos_vencidos(self, agora: datetime) -> list[ParticipanteRecord]:
        # Only windowed ACTIVE rows (partial index idx_agents_thread_participantes_inatividade): a handful at any time.
        rows = (
            self._t("thread_participantes").select("*, conversations!inner(last_message_at, created_at)")
            .eq("estado", "ativo").not_.is_("fecha_inativo_min", "null").limit(1000).execute().data or []
        )
        out = []
        for r in rows:
            conv = r.get("conversations") or {}
            ultima = db_ts(conv.get("last_message_at") or conv["created_at"])
            if ultima + timedelta(minutes=int(r["fecha_inativo_min"])) <= agora:
                out.append(self._participante(r))
        return out

    def list_eventos(self, org_id: UUID, thread_id: UUID) -> list[ParticipanteEvento]:
        rows = (
            self._t("thread_participante_eventos").select("*")
            .eq("org_id", str(org_id)).eq("thread_id", str(thread_id))
            .order("created_at").limit(500).execute().data or []
        )
        return [self._evento_rec(r) for r in rows]

    def list_abertos(self, org_id: UUID, agent_id: UUID) -> list[ThreadAberto]:
        from noctusai_lib.integrations.persistence.paging import iter_paged_rows

        def _page(start: int, end: int):
            return (
                self._t("thread_participantes")
                .select("thread_id, agent_id, entrou_em, conversations!inner(ultima_mensagem_lead_em)")
                .eq("org_id", str(org_id)).eq("agent_id", str(agent_id)).eq("estado", "ativo")
                .order("thread_id").range(start, end).execute().data
            )

        out = []
        # One active participation per (agent, thread): thread_id is unique within this result set.
        for r in iter_paged_rows(_page, id_key="thread_id", label="threads abertos"):
            conv = r.get("conversations") or {}
            out.append(ThreadAberto(
                thread_id=UUID(str(r["thread_id"])), agent_id=UUID(str(r["agent_id"])),
                entrou_em=_dt(r["entrou_em"]), ultima_mensagem_lead_em=db_ts(conv.get("ultima_mensagem_lead_em")),
            ))
        return out

    def contar_fora_do_ar(self, org_id: UUID, agent_id: UUID) -> dict[str, int]:
        from noctusai_lib.integrations.persistence.paging import iter_paged_rows

        def _page(start: int, end: int):
            return (
                self._t("thread_participantes").select("thread_id, estado")
                .eq("org_id", str(org_id)).eq("agent_id", str(agent_id)).in_("estado", ["pausado", "concluido", "transferido"])
                .order("thread_id").range(start, end).execute().data
            )

        out = {"pausado": 0, "concluido": 0, "transferido": 0}
        for r in iter_paged_rows(_page, id_key="thread_id", label="threads fora do ar"):
            out[r["estado"]] += 1
        return out

    # the follow-up cap
    def registrar_retomada(
        self, org_id: UUID, thread_id: UUID, agent_id: UUID, resultado: str, tier: str | None = None
    ) -> None:
        exec_query(self._t("thread_retomada_eventos").insert({
            "org_id": str(org_id), "thread_id": str(thread_id), "agent_id": str(agent_id),
            "resultado": resultado, "tier": tier,
        }))

    def contar_retomadas_seguidas(
        self, org_id: UUID, thread_id: UUID, agent_id: UUID, desde: datetime | None
    ) -> int:
        q = (
            self._t("thread_retomada_eventos").select("id", count="exact")
            .eq("org_id", str(org_id)).eq("thread_id", str(thread_id)).eq("agent_id", str(agent_id))
            .eq("resultado", "enviada")
        )
        if desde is not None:
            q = q.gt("created_at", _dt(desde).isoformat())
        resp = exec_query(q.limit(1))
        return int(resp.count or 0)

    # skills
    def registrar_abertura_skill(self, org_id: UUID, thread_id: UUID, skill: str, compiled_hash: str) -> None:
        # The PK (thread, skill, hash) makes the second opening a no-op, not an error.
        self._t("thread_skill_aberturas").upsert(
            {"thread_id": str(thread_id), "org_id": str(org_id), "skill": skill, "compiled_hash": compiled_hash},
            on_conflict="thread_id,skill,compiled_hash", ignore_duplicates=True,
        ).execute()

    def skill_aberta(self, org_id: UUID, thread_id: UUID, skill: str, compiled_hash: str) -> bool:
        rows = (
            self._t("thread_skill_aberturas").select("thread_id")
            .eq("org_id", str(org_id)).eq("thread_id", str(thread_id))
            .eq("skill", skill).eq("compiled_hash", compiled_hash).limit(1).execute().data or []
        )
        return bool(rows)

    # row mappers
    @staticmethod
    def _lead(row: dict[str, Any]) -> LeadRefRecord:
        return LeadRefRecord(
            id=UUID(str(row["id"])), org_id=UUID(str(row["org_id"])), produto=row["produto"],
            ref_externa=row["ref_externa"],
            crm_lead_id=UUID(str(row["crm_lead_id"])) if row.get("crm_lead_id") else None,
            contato=row.get("contato"), created_at=_dt(row["created_at"]), updated_at=_dt(row["updated_at"]),
            opt_in_em=db_ts(row.get("opt_in_em")), opt_in_origem=row.get("opt_in_origem"), opt_out_em=db_ts(row.get("opt_out_em")),
        )

    @staticmethod
    def _opt_out_evento(row: dict[str, Any]) -> OptOutEventoRecord:
        def _u(v: Any) -> UUID | None:
            return UUID(str(v)) if v else None

        return OptOutEventoRecord(
            id=UUID(str(row["id"])), org_id=UUID(str(row["org_id"])), lead_ref_id=UUID(str(row["lead_ref_id"])),
            em=_dt(row["em"]), origem=row["origem"], agent_id=_u(row.get("agent_id")),
            thread_id=_u(row.get("thread_id")), ator_user_id=_u(row.get("ator_user_id")), motivo=row["motivo"],
            mensagem_lead=row.get("mensagem_lead"), participantes_encerrados=int(row.get("participantes_encerrados") or 0),
            notificacao_status=row["notificacao_status"], notificacao_erro=row.get("notificacao_erro"),
            notificado_em=_dt(row["notificado_em"]) if row.get("notificado_em") else None,
            created_at=_dt(row["created_at"]), tipo=row.get("tipo") or "opt_out",
        )

    @staticmethod
    def _participante(row: dict[str, Any]) -> ParticipanteRecord:
        return ParticipanteRecord(
            thread_id=UUID(str(row["thread_id"])), agent_id=UUID(str(row["agent_id"])),
            org_id=UUID(str(row["org_id"])), estado=row.get("estado", "ativo"),
            entrou_em=db_ts(row.get("entrou_em")) or utcnow(), saiu_em=db_ts(row.get("saiu_em")),
            motivo=row.get("motivo"), ultimo_turno_em=db_ts(row.get("ultimo_turno_em")),
            pausado_ate=db_ts(row.get("pausado_ate")), fecha_inativo_min=row.get("fecha_inativo_min"),
        )

    @staticmethod
    def _evento_rec(row: dict[str, Any]) -> ParticipanteEvento:
        return ParticipanteEvento(
            id=UUID(str(row["id"])), org_id=UUID(str(row["org_id"])), thread_id=UUID(str(row["thread_id"])),
            agent_id=UUID(str(row["agent_id"])), de=row.get("de"), para=row["para"],
            ator_tipo=row["ator_tipo"], ator_id=UUID(str(row["ator_id"])) if row.get("ator_id") else None,
            motivo=row.get("motivo"), created_at=_dt(row["created_at"]), ate=db_ts(row.get("ate")),
        )

    @staticmethod
    def _handoff(row: dict[str, Any]) -> HandoffRecord:
        def _u(v: Any) -> UUID | None:
            return UUID(str(v)) if v else None

        return HandoffRecord(
            id=UUID(str(row["id"])), org_id=UUID(str(row["org_id"])), thread_id=UUID(str(row["thread_id"])),
            lead_ref_id=_u(row.get("lead_ref_id")), de_agent_id=UUID(str(row["de_agent_id"])),
            para=HandoffDestino(
                tipo=row["para_tipo"], agent_id=_u(row.get("para_agent_id")),
                user_id=_u(row.get("para_user_id")), papel=row.get("para_papel"),
            ),
            motivo_codigo=row["motivo_codigo"], resumo=row["resumo"], perfil=row.get("perfil") or {},
            identificacao_completa=bool(row.get("identificacao_completa")),
            identificacao_mascarada=row.get("identificacao_mascarada") or {},
            perguntas_abertas=list(row.get("perguntas_abertas") or []),
            compromissos=list(row.get("compromissos") or []), created_at=_dt(row["created_at"]),
            aceito_em=db_ts(row.get("aceito_em")), aceito_por=_u(row.get("aceito_por")),
        )


def get_thread_store(settings: Any) -> ThreadStore:
    """Real when a Supabase service-role key is configured, Fake otherwise — same
    signal as :func:`app.stores.agents.get_agent_store`."""
    if not getattr(settings, "supabase_service_role_key", None):
        return FakeThreadStore()
    from app.database import get_admin_client

    return SupabaseThreadStore(get_admin_client())


# ── multi-agent history (contract §6.3) ─────────────────────────────────────

Origem = Literal["proprio", "lead", "outro_agente", "humano", "evento"]


@dataclass(frozen=True)
class HistoricoItem:
    """One message of a thread as ONE agent should read it."""

    origem: Origem
    texto: str
    created_at: datetime
    #: The AUTHOR agent's key / name (``outro_agente`` only).
    agent_key: str | None = None
    agent_nome: str | None = None
    autor_user_id: UUID | None = None
    #: The staff identity SW sent with a ``humano`` line (``messages.meta.autor``).
    autor_nome: str | None = None
    autor_papel: str | None = None
    #: The media a lead message carried (``messages.meta.midia``), rendered as a literal beside the text.
    midia: dict[str, Any] | None = None
    #: The lead's text was cut to the size cap (``messages.meta.truncado``).
    truncado: bool = False
    #: The lead FORWARDED it (``messages.meta.encaminhada``): rendered marked, never the lead's own words.
    encaminhada: bool = False


def mapa_agentes(studio_store: Any, org_id: UUID) -> dict[UUID, tuple[str, str]]:
    """``agent_id -> (key, nome)`` for every agent of the org — the name lookup the
    history needs to label another agent's lines."""
    return {a.id: (a.key, a.nome) for a in studio_store.list_agents(org_id)}


def historico_do_agente(
    messages: Any, agentes: Mapping[UUID, tuple[str, str]], org_id: UUID, thread_id: UUID,
    agent_id: UUID, *, limite: int,
) -> list[HistoricoItem]:
    """The last ``limite`` messages of the thread, classified for ``agent_id``:

    * its own ``assistant`` rows -> ``proprio`` (an unauthored legacy row — written
      before 033 stamped ``agent_id`` — is read as the thread opener's, i.e. own);
    * the lead's ``user`` rows -> ``lead``;
    * ANOTHER agent's ``assistant`` rows -> ``outro_agente`` (with its key / name);
    * ``humano`` / ``evento`` rows as such.

    ``system`` rows are route notices, never model input; empty assistant rows (the
    cost-booking rows of a silent turn) are skipped.
    """
    out: list[HistoricoItem] = []
    for r in messages.list(org_id, thread_id, limite=limite):
        meta = getattr(r, "meta", None) or {}
        if r.role == "user" and (r.texto or meta.get("midia")):
            out.append(HistoricoItem(
                "lead", r.texto, r.created_at, midia=meta.get("midia"), truncado=bool(meta.get("truncado")),
                encaminhada=bool(meta.get("encaminhada"))))
        elif r.role == "assistant" and r.texto and r.texto.strip():
            if r.agent_id is None or r.agent_id == agent_id:
                out.append(HistoricoItem("proprio", r.texto, r.created_at))
            else:
                key, nome = agentes.get(r.agent_id, (None, None))
                out.append(HistoricoItem("outro_agente", r.texto, r.created_at, agent_key=key, agent_nome=nome))
        elif r.role == "humano" and r.texto:
            autor = meta.get("autor") or {}
            out.append(HistoricoItem(
                "humano", r.texto, r.created_at, autor_user_id=r.autor_user_id,
                autor_nome=autor.get("nome"), autor_papel=autor.get("papel"),
            ))
        elif r.role == "evento" and r.texto:
            out.append(HistoricoItem("evento", r.texto, r.created_at))
    return out


def rotular_historico(
    itens: Sequence[HistoricoItem], *, tag: str, rotulo_midia: str | None = None, rotulo_truncado: str | None = None,
    rotulo_encaminhada: str | None = None,
) -> list[tuple[str, str]]:
    """Chat-history lines ``(role, texto)`` from classified items, by AUTHORSHIP (never by a typed prefix):

    * own -> ``assistant``; the lead -> ``user`` with the text EXACTLY as typed (a media object, when the message
      carried one, and a ``{"<rotulo_truncado>": true}`` literal when the text was cut to the size cap, rides after it as a labelled JSON literal -- ``rotulo_midia`` is the DB text; a lead line never
      starts with a template);
    * a human attendant, another agent and a thread event -> a ``system`` line holding ONE JSON envelope keyed with
      the turn's random ``tag`` (:func:`app.channels.proveniencia.envelope`). A lead cannot produce a ``system``
      message, and cannot guess the tag, so nothing it types becomes a staff / agent / event line.

    ``ValueError('rotulo_ausente: historico.rotulo_midia')`` when a lead line has media and the label is missing
    (the turn is refused, never answered with an invented label).
    """
    from app.channels.contexto import lit as lit_json  # lazy: channels imports this module
    from app.channels.proveniencia import envelope, literal_midia

    out: list[tuple[str, str]] = []
    for it in itens:
        em = it.created_at.isoformat() if it.created_at is not None else None
        if it.origem == "proprio":
            out.append(("assistant", it.texto))
        elif it.origem == "lead":
            partes = [it.texto] if it.texto else []
            if it.midia:
                if not rotulo_midia or not rotulo_midia.strip():
                    raise ValueError("rotulo_ausente: historico.rotulo_midia")
                partes.append(literal_midia(rotulo_midia, it.midia))
            if it.truncado:
                if not rotulo_truncado or not rotulo_truncado.strip():
                    raise ValueError("rotulo_ausente: historico.rotulo_truncado")
                partes.append(lit_json({rotulo_truncado.strip(): True}))
            if it.encaminhada:  # the DB label when filled, else the bare data key: a mark, never prose
                partes.append(lit_json({(rotulo_encaminhada or "").strip() or "encaminhada": True}))
            out.append(("user", "\n".join(partes)))
        elif it.origem == "humano":
            out.append(("system", envelope(tag, {
                "autor_tipo": "humano", "nome": it.autor_nome, "papel": it.autor_papel, "texto": it.texto, "em": em,
            })))
        elif it.origem == "outro_agente":
            out.append(("system", envelope(tag, {
                "autor_tipo": "agente", "agente": it.agent_key, "nome": it.agent_nome, "texto": it.texto, "em": em,
            })))
        else:  # evento: a code, never prose
            out.append(("system", envelope(tag, {"autor_tipo": "evento", "codigo": it.texto, "em": em})))
    return out


# ── per-agent context (dossier is the qualification slice's; this is the thread half) ──


@dataclass(frozen=True)
class ContextoThread:
    """What ONE agent needs from a thread: the last N messages (labelled by author), the newest
    hand-off addressed to it and its OWN tool activity — not the full history."""

    mensagens: list[HistoricoItem]
    #: The newest hand-off to this agent; falls back to the thread's newest hand-off when none was
    #: addressed to an agent (a hand-off to a human / role is context for whoever speaks next).
    handoff: HandoffRecord | None
    #: The tool-call blocks of this agent's OWN assistant messages in the window (its private
    #: scratchpad): another agent's tool traffic is never shown to it.
    blocos_proprios: list[dict[str, Any]]


def contexto_thread(
    messages: Any, threads: Any, agentes: Mapping[UUID, tuple[str, str]], org_id: UUID, thread_id: UUID,
    agent_id: UUID, *, n: int,
) -> ContextoThread:
    """The per-agent context of a thread (see :class:`ContextoThread`). ``n`` is the version's
    ``historico_mensagens``. A function over the stores (not a store method) because it joins the
    message store and the thread store."""
    janela = messages.list(org_id, thread_id, limite=n)
    proprios: list[dict[str, Any]] = []
    for r in janela:
        if r.role == "assistant" and (r.agent_id is None or r.agent_id == agent_id):
            proprios.extend(b for b in (r.blocks or []) if isinstance(b, dict))
    handoff = threads.ultimo_handoff(org_id, thread_id, para_agent_id=agent_id) or threads.ultimo_handoff(
        org_id, thread_id
    )
    return ContextoThread(
        mensagens=historico_do_agente(messages, agentes, org_id, thread_id, agent_id, limite=n),
        handoff=handoff,
        blocos_proprios=proprios,
    )
