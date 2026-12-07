"""Schemas of the shared-thread / controls API (Julia v2, contract §5 / §8.2).

Request bodies are :class:`~noctusai_lib.api.StrictHttpModel` (``extra="forbid"``): an
unknown field is a 422, never a silently dropped write.
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

from noctusai_lib.api import StrictHttpModel

__all__ = [
    "AutorMensagem",
    "AvaliacaoResolvidoOut",
    "ControleOut",
    "ControleUpdateRequest",
    "DrenagemOut",
    "HandoffAceiteRequest",
    "HandoffDestinoOut",
    "HandoffOut",
    "LeadConsentOut",
    "OptInRequest",
    "OptOutEventoOut",
    "OptOutEventosPage",
    "OptOutOut",
    "OptOutRequest",
    "NotificarOptOutRequest",
    "ReativarOut",
    "ReativarRequest",
    "MensagemThreadOut",
    "ParticipanteEstadoRequest",
    "ParticipanteOut",
    "StudioParticipanteEstadoRequest",
    "ThreadMensagemOut",
    "ThreadMensagemRequest",
    "ThreadOut",
    "AtendimentoOut",
    "AtendimentosOut",
]


class ParticipanteOut(BaseModel):
    agent_key: str
    agent_nome: str
    estado: str
    entrou_em: datetime
    saiu_em: datetime | None
    motivo: str | None
    ultimo_turno_em: datetime | None
    #: A timed pause: past this instant the agent counts as active again.
    pausado_ate: datetime | None = None


class AtendimentoOut(BaseModel):
    """One service (atendimento) of the lead in this thread, derived from the participant events."""

    numero: int
    inicio: datetime
    fim: datetime | None = None
    #: ``novo_lead`` or the state the participant was reopened out of (``encerrado`` / ``concluido`` / ``transferido`` / ``pausado``).
    abertura: str
    #: The recorded reason it ended (a code: ``qualificacao_concluida``, ``pedido_humano``, ``atendente_assumiu`` ...).
    motivo_fim: str | None = None
    estado_fim: str | None = None


class AtendimentosOut(BaseModel):
    thread_id: UUID
    atendimentos: list[AtendimentoOut]
    #: Who holds the conversation now: ``agente`` | ``equipe`` (handed over) | ``pausa_manual`` (a person paused her) |
    #: ``ninguem`` (ended) | ``nenhum`` (the agent never took part).
    retido_por: Literal["agente", "equipe", "pausa_manual", "ninguem", "nenhum"]


class HandoffDestinoOut(BaseModel):
    tipo: Literal["agente", "humano", "papel"]
    agent_key: str | None = None
    user_id: UUID | None = None
    papel: str | None = None


class HandoffOut(BaseModel):
    """The hand-off note SW renders (and notifies the human operator with). ``identificacao_mascarada``
    holds MASKED fields only -- the raw documents never leave the encrypted identity store."""

    id: UUID
    thread_id: UUID
    lead_ref: str | None
    de_agent_key: str
    para: HandoffDestinoOut
    motivo_codigo: str
    resumo: str
    perfil: dict
    identificacao_completa: bool
    identificacao_mascarada: dict
    perguntas_abertas: list
    compromissos: list
    created_at: datetime
    aceito_em: datetime | None
    aceito_por: UUID | None


class HandoffAceiteRequest(StrictHttpModel):
    user_id: UUID


class OptInRequest(StrictHttpModel):
    origem: Literal["lead_iniciou", "formulario_meta", "campanha_ctwa", "importado"]
    em: datetime | None = None


class OptOutRequest(StrictHttpModel):
    em: datetime | None = None
    #: Who is recording it. social-wiring leaves the default; an operator action says ``operador`` (+ ``ator_user_id``).
    origem: Literal["agente", "operador", "integracao"] = "integracao"
    #: Why, in the actor's words (capped 500). Blank = recorded as ``nao_informado``.
    motivo: str | None = Field(default=None, max_length=500)
    #: The lead's own message that triggered it (capped 1000).
    mensagem_lead: str | None = Field(default=None, max_length=1000)
    ator_user_id: UUID | None = None


class OptOutEventoOut(BaseModel):
    """One opt-out that took effect: who, why, what the lead said, and whether the owner was told."""

    id: UUID
    lead_ref: str | None
    lead_nome: str | None
    lead_telefone: str | None
    thread_id: UUID | None
    agent_id: UUID | None
    agent_key: str | None
    agent_nome: str | None
    ator_user_id: UUID | None
    #: ``opt_out`` (the lead asked to stop) or ``reativacao`` (an operator lifted it).
    tipo: Literal["opt_out", "reativacao"]
    origem: Literal["agente", "operador", "integracao"]
    #: ``nao_informado`` when nobody gave a reason.
    motivo: str
    mensagem_lead: str | None
    em: datetime
    participantes_encerrados: int
    notificacao_status: Literal["pendente", "enviada", "falhou"]
    notificacao_erro: str | None
    notificado_em: datetime | None


class OptOutEventosPage(BaseModel):
    """``GET /api/channels/opt-outs``: opt-outs and reactivations, newest first; pass ``next_cursor`` back as ``cursor`` for the next page."""

    items: list[OptOutEventoOut]
    next_cursor: str | None


class LeadConsentOut(BaseModel):
    lead_ref: str
    opt_in_em: datetime | None
    opt_in_origem: str | None
    opt_out_em: datetime | None
    #: The lead asked to stop and has not opted in again since: SW sends nothing.
    opt_out_ativo: bool
    #: The latest recorded opt-out (who / why / what the lead said / notification state); ``None`` = none yet.
    opt_out_evento: OptOutEventoOut | None = None


class ReativarRequest(StrictHttpModel):
    """``POST /api/channels/leads/{ref}/reativar``: an operator puts the lead back into the agents flow."""

    #: The signed-in social-wiring user who did it (agents has no session of its own here).
    ator_user_id: UUID
    #: Why, in the operator's words (the owner's record + the notice carry it).
    motivo: str = Field(min_length=1, max_length=500)

    @field_validator("motivo")
    @classmethod
    def _motivo_nao_vazio(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("motivo must not be blank")
        return v


class NotificarOptOutRequest(StrictHttpModel):
    """``POST /api/channels/opt-outs/{evento_id}/notificar``: who asked for the re-send."""

    ator_user_id: UUID


class ReativarOut(LeadConsentOut):
    """The lead's consent state after the reactivation, plus the ``reativacao`` event it recorded."""

    evento: OptOutEventoOut


class OptOutOut(LeadConsentOut):
    #: How many agent participations the opt-out ended (every thread of the lead, every agent).
    participantes_encerrados: int
    #: The event this call recorded -- or the one already in force (an idempotent repeat records no second).
    evento_id: UUID | None = None


class ThreadOut(BaseModel):
    """``GET /api/channels/threads[/{id}]``. The lead's contact is NOT part of it (SW owns it)."""

    thread_id: UUID
    channel: str
    #: SW ``julia_contatos.id`` once the thread is linked to its lead (``None`` before).
    lead_ref: str | None
    participantes: list[ParticipanteOut]
    ultimo_turno_em: datetime | None
    ultima_mensagem_lead_em: datetime | None
    criado_em: datetime
    #: Messaging-policy consent of the lead (None until SW reports an opt-in).
    opt_in_em: datetime | None = None
    opt_in_origem: str | None = None
    opt_out_em: datetime | None = None
    opt_out_evento: OptOutEventoOut | None = None
    #: SW must NOT send scheduled follow-ups: the lead opted out, or the token's agent is not an active
    #: participant (paused -- unless the timed pause ran out --, ended, concluded or transferred).
    reengajamento_suprimido: bool = False
    reengajamento_suprimido_motivo: str | None = None
    ultimo_handoff: HandoffOut | None = None


class ParticipanteEstadoRequest(StrictHttpModel):
    """``PATCH /api/channels/threads/{id}/participantes/{agent_key}`` (SW toggle). The actor is
    the SW user who clicked: it is recorded in the participant event and the audit log."""

    estado: Literal["pausado", "ativo"]
    motivo: str | None = Field(default=None, max_length=300)
    ator_user_id: UUID
    #: Pause until this instant (only with ``estado='pausado'``; must be in the future).
    ate: datetime | None = None


class StudioParticipanteEstadoRequest(StrictHttpModel):
    """Studio variant: the actor is the signed-in admin (from the JWT), never the body."""

    estado: Literal["pausado", "ativo"]
    motivo: str | None = Field(default=None, max_length=300)
    ate: datetime | None = None


class AutorMensagem(StrictHttpModel):
    """The staff identity of a human line, as social-wiring registered it (the org's staff list and their roles).
    Only SW sets it, only on the staff route: agents never infers staff from text."""

    nome: str = Field(..., min_length=1, max_length=120)
    papel: str | None = Field(default=None, max_length=60)


class ThreadMensagemRequest(StrictHttpModel):
    """``POST /api/channels/threads/{id}/mensagens`` — append without a turn (a human attendant's
    message, or a lead message that must not be answered)."""

    role: Literal["user", "humano"]
    texto: str = Field(..., min_length=1, max_length=8000)
    provider_message_id: str = Field(..., min_length=1, max_length=256)
    at: datetime | None = None
    autor_user_id: UUID | None = None
    #: Staff identity (``role='humano'`` only): rendered to the model inside a platform envelope.
    autor: AutorMensagem | None = None

    @model_validator(mode="after")
    def _autor_so_em_linha_humana(self) -> "ThreadMensagemRequest":
        if self.autor is not None and self.role != "humano":
            raise ValueError("autor is only valid on a humano line")
        return self


class ThreadMensagemOut(BaseModel):
    message_id: UUID | None
    #: ``True`` when ``provider_message_id`` was already in the ledger (a retry): nothing appended.
    duplicado: bool


class DrenagemOut(BaseModel):
    """Drain progress: how many threads are still open and how old they are."""

    abertas: int
    #: Open threads idle for ``dreno_inatividade_dias`` or more: they count as closed (Q3).
    ociosas: int
    #: Open and still active (``abertas - ociosas``) — the drain is done when this reaches 0.
    efetivas: int
    concluida: bool
    idade_max_dias: int
    #: Days since the last lead message per open thread, oldest first (capped at 200).
    idades_dias: list[int]


class AvaliacaoResolvidoOut(BaseModel):
    """One allow-listed user as noc knows them. ``telefone`` is the full E.164 for an org admin and a masked form
    (``+55 11 *****-3365``) for anyone else; ``None`` when noc has none (or could not be read)."""

    usuario_id: UUID
    nome: str | None = None
    telefone: str | None = None


class ControleOut(BaseModel):
    agent_key: str
    modo: Literal["ligado", "drenando", "desligado"]
    aceita_novos_leads: bool
    dreno_inatividade_dias: int
    #: Julia v3 §12.12 evaluation mode + its allow-list of noctus USER ids (never phones; Studio routes only, the
    #: channel token read returns the IDS only -- no phones, no names -- so SW can tell a listed member from other staff).
    modo_avaliacao: bool = False
    avaliacao_usuarios: list[UUID] = Field(default_factory=list)
    #: True on a company INSTANCE: the evaluation state above is Julia's CORE's (one testing switch for every company), read-only here.
    avaliacao_herdada: bool = False
    #: The same users resolved from noc (name + phone, masked unless the caller is an org admin).
    avaliacao_resolvidos: list[AvaliacaoResolvidoOut] = Field(default_factory=list)
    #: The lookup in noc failed: ``avaliacao_resolvidos`` carries ``nome``/``telefone`` null per id.
    avaliacao_resolucao_erro: bool = False
    #: 085 per-agent phone allow-list (E.164): empty = the agent answers every number; non-empty = ONLY these. The on/off is ``modo``.
    contatos_permitidos: list[str] = Field(default_factory=list)
    threads_abertas: int
    #: Conversations the agent is NOT answering (a paused one, one the agent concluded / handed off): kept apart from
    #: ``threads_abertas`` (active only) so a stuck conversation is never invisible.
    threads_pausadas: int = 0
    threads_concluidas: int = 0
    drenagem: DrenagemOut


class ControleUpdateRequest(StrictHttpModel):
    """``PUT /api/studio/agents/{key}/controle``."""

    modo: Literal["ligado", "drenando", "desligado"]
    dreno_inatividade_dias: int | None = Field(default=None, ge=1, le=365)
    #: Evaluation mode switch and its allow-list of noctus user ids (at most 20, each of this org; their phones come
    #: from noc at gate time). ``modo_avaliacao=true`` needs at least one listed user with a phone. Changing
    #: only these (``modo`` equal to the current one) applies no mode transition and none of its 409 preconditions.
    modo_avaliacao: bool | None = None
    avaliacao_usuarios: list[UUID] | None = Field(default=None, max_length=20)
    #: The phone allow-list (085; at most 100, any format -> stored E.164). ``[]`` = every number. Replaces the list; like the
    #: evaluation fields, changing only this (``modo`` equal to the current one) applies no mode transition and no 409 precondition.
    contatos_permitidos: list[str] | None = Field(default=None, max_length=100)


class MensagemThreadOut(BaseModel):
    """One message of a thread as an org ADMIN may read it: the conversation only. System notices, tool
    calls / results, token usage and the version stamps (prompt-side internals) are never part of it."""

    id: UUID
    role: Literal["user", "assistant", "humano", "evento"]
    texto: str
    agent_key: str | None = None
    agent_nome: str | None = None
    autor_user_id: UUID | None = None
    created_at: datetime
