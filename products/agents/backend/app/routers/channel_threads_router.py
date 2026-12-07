"""The shared lead thread + the agent controls API (Julia v2, contract §5 / §6 / §8.2).

Two audiences, one service layer (:mod:`app.channels.thread_service`,
:mod:`app.channels.controles`):

* **social-wiring** (a ``pk_*`` channel token bound to the agent, org from the token only):

  * ``GET    /api/channels/threads`` (``?channel=&connection_id=&chat_id=`` or ``?lead_ref=``)
    and ``GET /api/channels/threads/{thread_id}`` (``agents:channel-status``) — the thread,
    its participants and their states;
  * ``POST   /api/channels/threads/{thread_id}/mensagens`` (``agents:channel-turn``) — append the
    lead's / a human attendant's message WITHOUT a turn (idempotent through ``channel_inbound``);
  * ``PATCH  /api/channels/threads/{thread_id}/participantes/{agent_key}`` (``agents:channel-turn``)
    — the per-conversation on/off (pause / resume), the actor recorded;
  * ``GET    /api/channels/agents/{agent_key}/controle`` (``agents:channel-status``) — the agent's
    mode + the drain progress (read-only for SW: SW never decides the mode);
  * ``DELETE /api/channels/leads/{ref}`` (``agents:channel-turn``) — LGPD delete-by-lead across
    every agent (§6.4), idempotent;
  * ``POST   /api/channels/leads/{ref}/opt-out`` (``agents:channel-turn``) — the lead asked to stop: the
    lead-level opt-out + its event (who / why / what the lead said) + the owner's in-app notice.

* **Agents Studio** (the signed-in user's JWT):

  * ``GET /api/studio/agents/{agent_key}/controle`` (member) and ``PUT`` (admin) — the
    ligado / drenando / desligado switch + the drain idle days;
  * ``PATCH /api/studio/threads/{thread_id}/participantes/{agent_key}`` (admin) — Studio's
    per-thread pause / resume;
  * ``GET /api/studio/opt-outs`` (member) — the org's opt-out events, newest first.

The TURN endpoint (``POST /api/channels/turns``) lives in ``channels_router`` and calls
:func:`app.channels.controles.aplicar_controles` under the turn lock — the controls are decided there,
never cached in SW (fail closed, D6).
"""
import anyio
# NOTE: deliberately NO `from __future__ import annotations` (same reason as
# channels_router): FastAPI must resolve the body/dependency types eagerly.

import logging
from datetime import datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status

from app.channels.atendimentos import derivar_atendimentos, entrega_a_equipe
from app.channels.controles import ControleIndisponivel
from app.channels.opt_out import OptOutService, evento_out, ultimo_evento_out
from app.channels.retention import ChannelRetention
from app.channels.thread_service import (
    IdempotencyConflict,
    MensagemEntrada,
    TransicaoInvalida,
    alterar_estado_humano,
    anexar_mensagens,
    apagar_lead,
    progresso_dreno,
)
from app.config import settings
from app.dependencies import (
    get_notification_sink_dep,
    get_thread_store_dep,
    get_channel_inbound_store_dep,
    get_channel_retention_dep,
    get_conversation_store_dep,
    get_message_store_dep,
    get_org_llm_key_resolver_dep,
    get_realtime_bus_dep,
    require_admin,
    require_platform_content_admin,
    require_channel_status,
    require_channel_turn,
    require_member,
)
from app.realtime import publish_event
from app.routers.conversations_router import INSTANCE_ID, _message_payload
from app.routers.studio_agents_router import get_knowledge_catalog_dep, get_studio_definition_store_dep
from app.schemas.channel_threads import (
    AtendimentoOut,
    AtendimentosOut,
    AvaliacaoResolvidoOut,
    ControleOut,
    ControleUpdateRequest,
    DrenagemOut,
    HandoffAceiteRequest,
    HandoffDestinoOut,
    HandoffOut,
    LeadConsentOut,
    MensagemThreadOut,
    OptInRequest,
    OptOutEventoOut,
    OptOutEventosPage,
    OptOutOut,
    ReativarOut,
    ReativarRequest,
    NotificarOptOutRequest,
    OptOutRequest,
    ParticipanteEstadoRequest,
    ParticipanteOut,
    StudioParticipanteEstadoRequest,
    ThreadMensagemOut,
    ThreadMensagemRequest,
    ThreadOut,
)
from app.routers.qualificacao_router import get_qualificacao_service_dep
from app.schemas.channels import ChannelRef
from app.stores._util import utcnow
from app.stores.agent_controles import get_agent_controle_store, normalizar_contatos, normalizar_usuarios
from app.stores.errors import Conflict, NotFound, TurnInProgress
from app.stores.threads import OutroAgenteAtivo, mapa_agentes
from app.studio.resolucao import conteudo_status, resolve_agent_for_org
from noctusai_lib.api.auth.session import AuthContext

logger = logging.getLogger(__name__)

__all__ = ["router", "get_thread_store_dep", "get_agent_controle_store_dep", "get_plataforma_controle_store_dep", "get_usuarios_avaliacao_dep"]

#: Only an agent on the provider-neutral runtime has the channel controls (same rule as the turn API).
_CHANNEL_RUNTIME = "llm"

router = APIRouter(tags=["channel-threads"])


# ── dependency seams (overridden in tests — never patched) ──────────────────


def get_agent_controle_store_dep():
    return get_agent_controle_store(settings)


def get_usuarios_avaliacao_dep():
    """DI seam over the noc user lookup used by the evaluation mode (Julia v3 §12.12)."""
    from app.stores.usuarios_avaliacao import get_usuarios_avaliacao

    return get_usuarios_avaliacao(settings)


def get_plataforma_controle_store_dep():
    """DI seam over the platform kill switch store (Julia v3 §12.1)."""
    from app.stores.plataforma_controles import get_plataforma_controle_store

    return get_plataforma_controle_store(settings)


def _err(status_code: int, code: str, detail: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail={"detail": detail, "code": code})


# ── agent / thread resolution ───────────────────────────────────────────────


def _canal_agent(agent: Any) -> bool:
    return (
        agent.definition_mode == "studio"
        and agent.runtime == _CHANNEL_RUNTIME
        and getattr(agent, "kind", "runtime") == "runtime"
    )


def _agente_por_chave(studio_store: Any, org_id: UUID, agent_key: str) -> Any:
    """The ``llm`` studio agent ``agent_key`` of THIS org; anything else is a 404 (no probing)."""
    try:
        agent = studio_store.get_agent(org_id, agent_key)
    except NotFound as exc:
        raise _err(404, "agent_not_found", "Agente não encontrado.") from exc
    if not _canal_agent(agent):
        raise _err(404, "agent_not_found", "Agente não encontrado.")
    return agent


def _agente_do_token(studio_store: Any, ctx: AuthContext, agent_key: str) -> Any:
    """:func:`_agente_por_chave`, and the token must be bound to that very agent (403 otherwise)."""
    agent = _agente_por_chave(studio_store, ctx.org_id, agent_key)
    if ctx.principal_agent_id is None or ctx.principal_agent_id != agent.id:
        raise _err(403, "agent_not_allowed", "O token não pertence a este agente.")
    return agent


def _thread_do_token(ctx: AuthContext, conv_store: Any, threads: Any, thread_id: UUID) -> Any:
    """The thread, if it exists in this org and the token's agent takes part in it (or opened it).
    Anything else is a 404 ``thread_not_found`` — no existence oracle across agents or orgs."""
    try:
        thread = conv_store.get(ctx.org_id, thread_id)
    except NotFound as exc:
        raise _err(404, "thread_not_found", "Conversa não encontrada.") from exc
    if thread.tipo != "thread_lead" or ctx.principal_agent_id is None:
        raise _err(404, "thread_not_found", "Conversa não encontrada.")
    participa = threads.get_participante(ctx.org_id, thread.id, ctx.principal_agent_id) is not None
    if not participa and thread.agent_id != ctx.principal_agent_id:
        raise _err(404, "thread_not_found", "Conversa não encontrada.")
    return thread


def _handoff_out(handoff: Any, agentes: dict, lead_externa: str | None) -> HandoffOut:
    para = handoff.para
    return HandoffOut(
        id=handoff.id, thread_id=handoff.thread_id, lead_ref=lead_externa,
        de_agent_key=agentes.get(handoff.de_agent_id, ("", ""))[0],
        para=HandoffDestinoOut(
            tipo=para.tipo, agent_key=agentes.get(para.agent_id, ("", ""))[0] if para.agent_id else None,
            user_id=para.user_id, papel=para.papel,
        ),
        motivo_codigo=handoff.motivo_codigo, resumo=handoff.resumo, perfil=handoff.perfil,
        identificacao_completa=handoff.identificacao_completa,
        identificacao_mascarada=handoff.identificacao_mascarada, perguntas_abertas=handoff.perguntas_abertas,
        compromissos=handoff.compromissos, created_at=handoff.created_at,
        aceito_em=handoff.aceito_em, aceito_por=handoff.aceito_por,
    )


def _supressao(lead: Any, propria: Any, agora: datetime) -> str | None:
    """Why SW must not send scheduled follow-ups (``None`` = it may). Mirrors the decision table: a
    re-engagement runs only for an ACTIVE participant (a timed pause that ran out counts as active)."""
    if lead is not None and lead.opt_out_ativo:
        return "opt_out"
    if propria is None:
        return "sem_participacao"
    if propria.estado == "pausado" and propria.pausado_ate is not None and agora >= propria.pausado_ate:
        return None
    return None if propria.estado == "ativo" else propria.estado


def _thread_out(
    org_id: UUID, thread: Any, threads: Any, studio_store: Any, *, agent_id: UUID | None = None
) -> ThreadOut:
    agentes = mapa_agentes(studio_store, org_id)
    participantes = threads.list_participantes(org_id, thread.id)
    lead = threads.get_lead_ref(org_id, thread.lead_ref_id) if thread.lead_ref_id else None
    turnos = [p.ultimo_turno_em for p in participantes if p.ultimo_turno_em is not None]
    propria = next((p for p in participantes if p.agent_id == agent_id), None) if agent_id else None
    motivo = _supressao(lead, propria, utcnow()) if agent_id else ("opt_out" if lead is not None and lead.opt_out_ativo else None)
    ultimo = threads.ultimo_handoff(org_id, thread.id)
    return ThreadOut(
        thread_id=thread.id,
        channel=thread.channel or "",
        lead_ref=lead.ref_externa if lead is not None else None,
        participantes=[
            ParticipanteOut(
                agent_key=agentes.get(p.agent_id, ("", ""))[0], agent_nome=agentes.get(p.agent_id, ("", ""))[1],
                estado=p.estado, entrou_em=p.entrou_em, saiu_em=p.saiu_em, motivo=p.motivo,
                ultimo_turno_em=p.ultimo_turno_em, pausado_ate=p.pausado_ate,
            )
            for p in participantes
        ],
        ultimo_turno_em=max(turnos) if turnos else None,
        ultima_mensagem_lead_em=thread.ultima_mensagem_lead_em,
        criado_em=thread.created_at,
        opt_in_em=lead.opt_in_em if lead else None,
        opt_in_origem=lead.opt_in_origem if lead else None,
        opt_out_em=lead.opt_out_em if lead else None,
        opt_out_evento=ultimo_evento_out(org_id, lead, threads, agentes),
        reengajamento_suprimido=motivo is not None,
        reengajamento_suprimido_motivo=motivo,
        ultimo_handoff=_handoff_out(ultimo, agentes, lead.ref_externa if lead else None) if ultimo else None,
    )


def _participante_out(org_id: UUID, agent: Any, rec: Any) -> ParticipanteOut:
    return ParticipanteOut(
        agent_key=agent.key, agent_nome=agent.nome, estado=rec.estado, entrou_em=rec.entrou_em,
        saiu_em=rec.saiu_em, motivo=rec.motivo, ultimo_turno_em=rec.ultimo_turno_em, pausado_ate=rec.pausado_ate,
    )


def _validar_ate(estado: str, ate: datetime | None) -> None:
    """``ate`` (pause until) only makes sense on a pause, and must be in the future."""
    if ate is None:
        return
    if estado != "pausado" or ate <= utcnow():
        raise _err(422, "invalid_field", "Campo inválido: ate")


def _estado_http(exc: Exception) -> HTTPException:
    """The store / service errors of a participant change as agents' flat error shape."""
    if isinstance(exc, NotFound):
        return _err(404, "participante_not_found", "O agente não participa desta conversa.")
    if isinstance(exc, TransicaoInvalida):
        return _err(409, "transicao_invalida", f"Não é possível mudar de {exc.de} para {exc.para}.")
    if isinstance(exc, OutroAgenteAtivo):
        return _err(409, "outro_agente_ativo", "Outro agente está ativo nesta conversa.")
    raise exc  # pragma: no cover — only the three above are raised by alterar_estado_humano


# ── GET /api/channels/threads[/{id}] ────────────────────────────────────────


@router.get("/api/channels/threads", response_model=ThreadOut)
def find_thread(
    channel: str | None = Query(default=None, min_length=1, max_length=64),
    connection_id: UUID | None = Query(default=None),
    chat_id: str | None = Query(default=None, min_length=1, max_length=256),
    lead_ref: str | None = Query(default=None, min_length=1, max_length=256),
    ctx: AuthContext = Depends(require_channel_status),
    studio_store=Depends(get_studio_definition_store_dep),
    conv_store=Depends(get_conversation_store_dep),
    threads=Depends(get_thread_store_dep),
) -> ThreadOut:
    """Look a thread up by its channel identity (``channel`` + ``connection_id`` + ``chat_id``) or by
    the lead (``lead_ref`` = SW ``julia_contatos.id``; the most recently active thread of the lead the
    token's agent takes part in)."""
    by_channel = channel is not None and connection_id is not None and chat_id is not None
    if by_channel == (lead_ref is not None):
        raise _err(422, "invalid_field", "Informe channel+connection_id+chat_id OU lead_ref.")
    found = None
    if by_channel:
        found = conv_store.find_thread(
            ctx.org_id, channel, ChannelRef(connection_id=connection_id, chat_id=chat_id).canonical()
        )
    else:
        lead = threads.get_lead_ref_by_externa(ctx.org_id, lead_ref)
        if lead is not None:
            candidates = conv_store.list_threads_for_lead(ctx.org_id, lead.id)
            # an archived thread (a restarted test) never wins over the live one
            candidates.sort(key=lambda t: (t.status == "ativa", t.last_message_at or t.created_at), reverse=True)
            found = candidates[0] if candidates else None
    if found is None:
        raise _err(404, "thread_not_found", "Conversa não encontrada.")
    thread = _thread_do_token(ctx, conv_store, threads, found.id)
    return _thread_out(ctx.org_id, thread, threads, studio_store, agent_id=ctx.principal_agent_id)


@router.get("/api/channels/threads/{thread_id}", response_model=ThreadOut)
def get_thread(
    thread_id: UUID,
    ctx: AuthContext = Depends(require_channel_status),
    studio_store=Depends(get_studio_definition_store_dep),
    conv_store=Depends(get_conversation_store_dep),
    threads=Depends(get_thread_store_dep),
) -> ThreadOut:
    thread = _thread_do_token(ctx, conv_store, threads, thread_id)
    return _thread_out(ctx.org_id, thread, threads, studio_store, agent_id=ctx.principal_agent_id)


@router.get("/api/channels/threads/{thread_id}/atendimentos", response_model=AtendimentosOut)
def get_thread_atendimentos(
    thread_id: UUID,
    ctx: AuthContext = Depends(require_channel_status),
    conv_store=Depends(get_conversation_store_dep),
    threads=Depends(get_thread_store_dep),
) -> AtendimentosOut:
    """The numbered services (atendimentos) the token's agent served the lead in this thread, derived from the participant
    event log (nothing new is stored), and who holds the conversation now. Conversas draws a divider at each start."""
    thread = _thread_do_token(ctx, conv_store, threads, thread_id)
    agent_id = ctx.principal_agent_id
    eventos = [e for e in threads.list_eventos(ctx.org_id, thread.id) if e.agent_id == agent_id]
    propria = threads.get_participante(ctx.org_id, thread.id, agent_id)
    ultimo = eventos[-1] if eventos else None
    if propria is None:
        retido = "nenhum"
    elif propria.estado == "ativo":
        retido = "agente"
    elif propria.estado == "encerrado":
        retido = "ninguem"
    elif propria.estado == "pausado" and not (
            ultimo is not None and ultimo.para == "pausado" and entrega_a_equipe(ultimo.ator_tipo, ultimo.motivo)):
        retido = "pausa_manual"
    else:
        retido = "equipe"
    return AtendimentosOut(
        thread_id=thread.id, retido_por=retido,
        atendimentos=[AtendimentoOut(**a.para_dict()) for a in derivar_atendimentos(eventos, agent_id)],
    )


# ── POST /api/channels/threads/{id}/mensagens ───────────────────────────────


@router.post("/api/channels/threads/{thread_id}/mensagens", response_model=ThreadMensagemOut)
async def append_thread_message(
    thread_id: UUID,
    payload: ThreadMensagemRequest,
    ctx: AuthContext = Depends(require_channel_turn),
    conv_store=Depends(get_conversation_store_dep),
    msg_store=Depends(get_message_store_dep),
    inbound=Depends(get_channel_inbound_store_dep),
    threads=Depends(get_thread_store_dep),
    bus=Depends(get_realtime_bus_dep),
) -> ThreadMensagemOut:
    """Append one message to the shared thread without a turn (no reply, no model): a human attendant's
    message (``role='humano'``, ``autor_user_id`` required) or a lead message that is not answered.
    Idempotent: a retried ``provider_message_id`` appends nothing (``duplicado=true``); the same id with
    other text is a 409 ``idempotency_conflict``. Takes the thread's turn lock, so it never interleaves
    with a running turn (409 ``turn_in_progress`` — the caller retries)."""
    if payload.role == "humano" and payload.autor_user_id is None:
        raise _err(422, "invalid_field", "Campo inválido: autor_user_id")
    thread = _thread_do_token(ctx, conv_store, threads, thread_id)
    if not (await anyio.to_thread.run_sync(lambda: conv_store.try_acquire_turn(ctx.org_id, thread.id, INSTANCE_ID, settings.turn_lock_ttl_seconds))):
        raise _err(409, "turn_in_progress", "Já existe um turno em andamento.")
    try:
        try:
            result = anexar_mensagens(
                org_id=ctx.org_id, thread=thread, conversations=conv_store, messages=msg_store, inbound=inbound,
                mensagens=[MensagemEntrada(
                    texto=payload.texto, provider_message_id=payload.provider_message_id,
                    role=payload.role, autor_user_id=payload.autor_user_id,
                    autor_nome=payload.autor.nome if payload.autor else None,
                    autor_papel=payload.autor.papel if payload.autor else None,
                )],
            )
        except IdempotencyConflict as exc:
            raise _err(409, "idempotency_conflict", "Este provider_message_id já foi recebido com outro conteúdo.") from exc
        except Conflict as exc:  # the ledger unique index lost a race to a concurrent append
            raise _err(409, "turn_in_progress", "Já existe um turno em andamento.") from exc
        except ValueError as exc:
            raise _err(422, "invalid_field", "Conversa sem connection_id.") from exc
        for record in result.novas:
            await publish_event(thread.id, "message.new", _message_payload(record), bus=bus)
    finally:
        (await anyio.to_thread.run_sync(lambda: conv_store.release_turn(ctx.org_id, thread.id, INSTANCE_ID)))
    return ThreadMensagemOut(
        message_id=result.novas[0].id if result.novas else None, duplicado=not result.novas
    )


# ── PATCH .../participantes/{agent_key} (the per-conversation on/off) ───────


@router.patch(
    "/api/channels/threads/{thread_id}/participantes/{agent_key}", response_model=ParticipanteOut
)
def set_participant_state(
    thread_id: UUID,
    agent_key: str,
    payload: ParticipanteEstadoRequest,
    ctx: AuthContext = Depends(require_channel_turn),
    studio_store=Depends(get_studio_definition_store_dep),
    conv_store=Depends(get_conversation_store_dep),
    threads=Depends(get_thread_store_dep),
) -> ParticipanteOut:
    """Pause / resume the agent in ONE conversation (SW's per-conversation toggle). The token must be
    bound to ``agent_key``; the actor (``ator_user_id``) lands in the participant event and the agent
    audit log. Idempotent when already in the requested state."""
    agent = _agente_do_token(studio_store, ctx, agent_key)
    thread = _thread_do_token(ctx, conv_store, threads, thread_id)
    _validar_ate(payload.estado, payload.ate)
    try:
        rec = alterar_estado_humano(
            org_id=ctx.org_id, thread_id=thread.id, agent_id=agent.id, para=payload.estado,
            ator_user_id=payload.ator_user_id, motivo=payload.motivo, threads=threads, ate=payload.ate,
        )
    except (NotFound, TransicaoInvalida, OutroAgenteAtivo) as exc:
        raise _estado_http(exc) from exc
    return _participante_out(ctx.org_id, agent, rec)


@router.patch(
    "/api/studio/threads/{thread_id}/participantes/{agent_key}", response_model=ParticipanteOut
)
def studio_set_participant_state(
    thread_id: UUID,
    agent_key: str,
    payload: StudioParticipanteEstadoRequest,
    ctx: AuthContext = Depends(require_admin),
    studio_store=Depends(get_studio_definition_store_dep),
    conv_store=Depends(get_conversation_store_dep),
    threads=Depends(get_thread_store_dep),
) -> ParticipanteOut:
    """Studio's per-thread pause / resume: same service, the actor is the signed-in admin."""
    agent = _agente_por_chave(studio_store, ctx.org_id, agent_key)
    try:
        thread = conv_store.get(ctx.org_id, thread_id)
    except NotFound as exc:
        raise _err(404, "thread_not_found", "Conversa não encontrada.") from exc
    if thread.tipo != "thread_lead":
        raise _err(404, "thread_not_found", "Conversa não encontrada.")
    _validar_ate(payload.estado, payload.ate)
    try:
        rec = alterar_estado_humano(
            org_id=ctx.org_id, thread_id=thread.id, agent_id=agent.id, para=payload.estado,
            ator_user_id=ctx.user_id, motivo=payload.motivo, threads=threads, ate=payload.ate,
        )
    except (NotFound, TransicaoInvalida, OutroAgenteAtivo) as exc:
        raise _estado_http(exc) from exc
    return _participante_out(ctx.org_id, agent, rec)


# ── the agent's controls (mode + drain progress) ────────────────────────────


def mascarar_telefone(telefone: str | None) -> str | None:
    """``+5511999993365`` -> ``+55 11 *****-3365`` (country, area code and the last four digits only)."""
    if not telefone:
        return None
    d = "".join(ch for ch in telefone if ch.isdigit())
    return f"+{d[:2]} {d[2:4]} *****-{d[-4:]}" if len(d) >= 8 else "*****"


def _resolvidos(org_id: UUID, ids: list[UUID], usuarios: Any, *, admin: bool) -> tuple[list[AvaliacaoResolvidoOut], bool]:
    """The allow-list users resolved from noc. A failed lookup never fails the read: every id comes back with
    ``nome``/``telefone`` null and the error flag set. The full phone goes to org admins only."""
    if not ids:
        return [], False
    try:
        achados = usuarios.da_org(org_id, ids)
    except Exception:
        logger.exception("agents.controle.avaliacao_resolucao_falhou org_id=%s", org_id)
        return [AvaliacaoResolvidoOut(usuario_id=u) for u in ids], True
    out = []
    for u in ids:
        a = achados.get(u)
        tel = (a.telefone or None) if a is not None else None
        out.append(AvaliacaoResolvidoOut(
            usuario_id=u, nome=a.nome if a is not None else None, telefone=tel if admin else mascarar_telefone(tel)))
    return out, False


def _controle_out(
    org_id: UUID, agent: Any, controles: Any, threads: Any, *,
    usuarios: Any = None, admin: bool = False, ocultar_herdada: bool = False,
) -> ControleOut:
    """``ocultar_herdada``: the Studio view of an INSTANCE shows the core's switch as a read-only flag but NOT the evaluators' list
    (it belongs to NoctusAI); the channel read (SW) is not hidden: SW needs the ids to gate."""
    controle = controles.get(org_id, agent.id)
    drenagem = progresso_dreno(
        threads.list_abertos(org_id, agent.id), controle.dreno_inatividade_dias, utcnow()
    )
    fora = threads.contar_fora_do_ar(org_id, agent.id)
    ids = [] if (ocultar_herdada and controle.avaliacao_herdada) else list(controle.avaliacao_usuarios)
    resolvidos, erro = _resolvidos(org_id, ids, usuarios, admin=admin) if usuarios is not None else ([], False)
    return ControleOut(
        agent_key=agent.key,
        modo=controle.modo,
        aceita_novos_leads=controle.aceita_novos_leads,
        dreno_inatividade_dias=controle.dreno_inatividade_dias,
        modo_avaliacao=controle.modo_avaliacao,
        avaliacao_usuarios=ids,
        avaliacao_herdada=controle.avaliacao_herdada,
        avaliacao_resolvidos=resolvidos,
        avaliacao_resolucao_erro=erro,
        # The Studio read hands the full numbers to an org admin only (members see them masked, like the evaluators' phones);
        # the channel read (a service token, no user resolver) needs them whole: the consumer's send guard compares them.
        contatos_permitidos=[
            (mascarar_telefone(n) or "") if (usuarios is not None and not admin) else n for n in controle.contatos_permitidos
        ],
        threads_abertas=drenagem["abertas"],
        threads_pausadas=fora["pausado"],
        threads_concluidas=fora["concluido"] + fora["transferido"],
        drenagem=DrenagemOut(**drenagem),
    )


def _validar_avaliacao(org_id: UUID, atual: Any, payload: ControleUpdateRequest, usuarios: Any) -> None:
    """Evaluation-mode rules of the controle PUT (nothing is written here):

    * the list is well formed (UUIDs, at most 20) -> 422 ``avaliacao_usuarios_invalido``;
    * every listed user belongs to this org -> 422 ``avaliacao_usuario_fora_da_org``;
    * turning the mode ON (or editing the list while it is on) needs >= 1 listed user WITH a phone in noc -> 422
      ``avaliacao_sem_telefone``, naming the users without one (so the owner sets the phone in noc, not here);
    * the user table cannot be read -> 503 ``controle_indisponivel`` (fail closed).
    """
    if payload.avaliacao_usuarios is not None:
        try:
            normalizar_usuarios(payload.avaliacao_usuarios)
        except ValueError as exc:
            raise _err(422, "avaliacao_usuarios_invalido", str(exc)) from exc
    pede_ligar = payload.modo_avaliacao is True
    if not pede_ligar and payload.avaliacao_usuarios is None:
        return  # turning it off / not touching the mode or the list: nothing to look up
    ligando = pede_ligar or (payload.modo_avaliacao is None and atual.modo_avaliacao)
    ids = list(normalizar_usuarios(payload.avaliacao_usuarios)) if payload.avaliacao_usuarios is not None \
        else list(atual.avaliacao_usuarios)
    try:
        achados = usuarios.da_org(org_id, ids) if ids else {}
    except Exception as exc:
        logger.exception("agents.controle.avaliacao_usuarios_ilegiveis org_id=%s", org_id)
        raise ControleIndisponivel().as_http_exception() from exc
    fora = [str(u) for u in ids if u not in achados]
    if fora:
        raise _err(422, "avaliacao_usuario_fora_da_org", "Usuários que não pertencem à organização: " + ", ".join(fora))
    if ligando:
        sem = [u.nome or str(u.id) for u in achados.values() if not (u.telefone or "").strip()]
        if not [u for u in achados.values() if (u.telefone or "").strip()]:
            raise _err(
                422, "avaliacao_sem_telefone",
                "Nenhum usuário da lista tem telefone cadastrado no noc"
                + (": " + ", ".join(sem) if sem else ". Adicione um usuário."))


def _e_admin_da_org(ctx: AuthContext, request: Request) -> bool:
    """Owner/admin of the selected org (or a platform admin). Fail closed: an unreadable role is NOT admin."""
    from app.routers.agente_painel_router import tier_do_chamador

    try:
        return tier_do_chamador(ctx, request) in ("plataforma", "org_admin")
    except Exception:
        logger.exception("agents.controle.papel_ilegivel org_id=%s", ctx.org_id)
        return False


def _aplicar_flags(controles: Any, ctx: AuthContext, agent: Any, payload: ControleUpdateRequest) -> None:
    """The non-mode switches of the controle PUT: the evaluation mode + allow-list (audited)."""
    if payload.modo_avaliacao is not None or payload.avaliacao_usuarios is not None:
        controles.set_avaliacao(
            ctx.org_id, agent.id, modo_avaliacao=payload.modo_avaliacao, usuarios=payload.avaliacao_usuarios,
            actor=ctx.user_id,
        )
    if payload.contatos_permitidos is not None:
        controles.set_contatos_permitidos(ctx.org_id, agent.id, numeros=payload.contatos_permitidos, actor=ctx.user_id)


@router.get("/api/channels/agents/{agent_key}/controle", response_model=ControleOut)
def channel_agent_controle(
    agent_key: str,
    ctx: AuthContext = Depends(require_channel_status),
    studio_store=Depends(get_studio_definition_store_dep),
    controles=Depends(get_agent_controle_store_dep),
    threads=Depends(get_thread_store_dep),
) -> ControleOut:
    """Read-only for SW: the mode, whether new leads are accepted and the drain progress, plus the evaluation mode switch and
    its list of noctus USER ids (never phones or names: the channel read passes no user resolver). SW uses the list ONLY to let
    a listed org member through its own staff (`equipe`) filter while testing; SW never decides the mode and never gates on a
    cached copy of this -- the turn endpoint decides (outsiders get `restrito_avaliacao` there)."""
    agent = _agente_do_token(studio_store, ctx, agent_key)
    try:
        return _controle_out(ctx.org_id, agent, controles, threads)
    except Exception as exc:  # any unreadable control (incl. Julia's core): 503, never a reply (fail closed)
        logger.exception("agents.controle.indisponivel org_id=%s agent=%s cause=%s", ctx.org_id, agent_key, type(exc).__name__)
        raise ControleIndisponivel().as_http_exception() from exc


@router.get("/api/studio/agents/{agent_key}/controle", response_model=ControleOut)
def studio_agent_controle(
    agent_key: str,
    request: Request,
    ctx: AuthContext = Depends(require_member),
    studio_store=Depends(get_studio_definition_store_dep),
    controles=Depends(get_agent_controle_store_dep),
    threads=Depends(get_thread_store_dep),
    usuarios=Depends(get_usuarios_avaliacao_dep),
) -> ControleOut:
    agent = _agente_por_chave(studio_store, ctx.org_id, agent_key)
    return _controle_out(
        ctx.org_id, agent, controles, threads, usuarios=usuarios, admin=_e_admin_da_org(ctx, request), ocultar_herdada=True)


@router.put("/api/studio/agents/{agent_key}/controle", response_model=ControleOut, include_in_schema=False)
def studio_set_agent_controle(
    agent_key: str,
    payload: ControleUpdateRequest,
    ctx: AuthContext = Depends(require_platform_content_admin),
    studio_store=Depends(get_studio_definition_store_dep),
    controles=Depends(get_agent_controle_store_dep),
    threads=Depends(get_thread_store_dep),
    key_resolver=Depends(get_org_llm_key_resolver_dep),
    catalog=Depends(get_knowledge_catalog_dep),
    usuarios=Depends(get_usuarios_avaliacao_dep),
) -> ControleOut:
    """Switch the agent ligado / drenando / desligado (and set the drain idle days). Turning it ON
    (``ligado`` / ``drenando``) needs a published version, a configured LLM key and complete content (every
    required org spec filled, no blocking compile warning) -- 409 otherwise;
    turning it OFF never needs anything. Audited with the actor (``modo_alterado``)."""
    agent = _agente_por_chave(studio_store, ctx.org_id, agent_key)
    try:
        atual = controles.get(ctx.org_id, agent.id)
    except NotFound as exc:
        raise _err(404, "agent_not_found", "Agente não encontrado.") from exc
    # Only the flags change (modo equal to the current one, no new drain days): no mode transition, so none of its
    # preconditions apply either. Covers the evaluation mode + allow-list.
    # The evaluation switch is ONE switch on Julia's core (owner 2026-11-05), editable only by NoctusAI platform admins (never by a
    # content token) and only on the core's own page: an instance refuses it.
    if payload.modo_avaliacao is not None or payload.avaliacao_usuarios is not None:
        if ctx.caller_kind == "product":
            raise _err(403, "platform_admin_required", "Somente um administrador da plataforma NoctusAI altera o modo de avaliação.")
        if atual.avaliacao_herdada:
            raise _err(409, "avaliacao_somente_no_nucleo",
                       "O modo de avaliação é um só, no núcleo da Julia (organização NoctusAI); ela vale para todas as empresas.")
    # The phone allow-list (085, owner 2026-11-12): per agent, never inherited, so an instance edits its own; a content token
    # never edits it (the owner decides who the agent talks to). Validated BEFORE any change lands.
    if payload.contatos_permitidos is not None:
        if ctx.caller_kind == "product":
            raise _err(403, "platform_admin_required", "Somente um administrador da plataforma NoctusAI altera os contatos permitidos.")
        try:
            normalizar_contatos(payload.contatos_permitidos)
        except ValueError as exc:
            raise _err(422, "contatos_permitidos_invalido", str(exc)) from exc
    # validate the evaluation allow-list BEFORE any change lands (a bad list must not half-apply)
    _validar_avaliacao(ctx.org_id, atual, payload, usuarios)
    tem_flags = any(
        v is not None for v in (payload.modo_avaliacao, payload.avaliacao_usuarios, payload.contatos_permitidos))
    so_flags = (
        tem_flags and payload.modo == atual.modo
        and payload.dreno_inatividade_dias in (None, atual.dreno_inatividade_dias)
    )
    try:
        if so_flags:
            _aplicar_flags(controles, ctx, agent, payload)
            return _controle_out(ctx.org_id, agent, controles, threads, usuarios=usuarios, admin=True)
    except ValueError as exc:
        raise _err(422, "avaliacao_usuarios_invalido", str(exc)) from exc
    if payload.modo != "desligado":
        # The agent resolves through its platform definition (A-CONT): the published version, the org's
        # specs and the compiled content decide whether it may take leads.
        try:
            resolvido = resolve_agent_for_org(studio_store, ctx.org_id, agent_key)
        except NotFound as exc:
            raise _err(404, "agent_not_found", "Agente não encontrado.") from exc
        if resolvido.versao is None:
            raise _err(409, "no_active_version", "O agente não tem versão publicada.")
        if not key_resolver(resolvido.versao.provider, ctx.org_id):
            raise _err(409, "llm_nao_configurado", "A chave do provedor de IA não está configurada.")
        status_conteudo = conteudo_status(studio_store, catalog, resolvido)
        if not status_conteudo.completo:
            raise _err(
                409, "conteudo_incompleto",
                "O conteúdo do agente está incompleto: " + ", ".join(
                    (*status_conteudo.specs_faltando, *status_conteudo.avisos_bloqueantes)
                ),
            )
    try:
        controles.set(
            ctx.org_id, agent.id, modo=payload.modo,
            dreno_inatividade_dias=payload.dreno_inatividade_dias, actor=ctx.user_id,
        )
        _aplicar_flags(controles, ctx, agent, payload)
    except ValueError as exc:
        raise _err(422, "avaliacao_usuarios_invalido", str(exc)) from exc
    except NotFound as exc:
        raise _err(404, "agent_not_found", "Agente não encontrado.") from exc
    return _controle_out(ctx.org_id, agent, controles, threads, usuarios=usuarios, admin=True)


# ── DELETE /api/channels/leads/{ref} (LGPD delete-by-lead) ──────────────────


@router.delete("/api/channels/leads/{ref}", status_code=status.HTTP_204_NO_CONTENT)
def delete_lead(
    ref: str,
    ctx: AuthContext = Depends(require_channel_turn),
    conv_store=Depends(get_conversation_store_dep),
    threads=Depends(get_thread_store_dep),
    retention: ChannelRetention = Depends(get_channel_retention_dep),
    qual=Depends(get_qualificacao_service_dep),
) -> Response:
    """"Apagar meus dados" for a LEAD: erase every thread of the lead across all agents — messages,
    idempotency rows, participants, the qualification and the lead itself — in one transaction.
    Idempotent: 204 whether or not the lead existed (no existence leak, a retry never fails). A running
    turn on any of the lead's threads blocks it (409 ``turn_in_progress``)."""
    _valida_ref(ref)
    try:
        apagar_lead(
            org_id=ctx.org_id, ref_externa=ref, threads=threads, conversations=conv_store,
            retention=retention, instance_id=INSTANCE_ID, ttl_seconds=settings.turn_lock_ttl_seconds,
            qualificacao=qual,
        )
    except TurnInProgress as exc:
        raise _err(409, "turn_in_progress", "Já existe um turno em andamento.") from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ── hand-offs (read for SW / the next operator) ─────────────────────────────


@router.get("/api/channels/threads/{thread_id}/handoffs", response_model=list[HandoffOut])
def list_thread_handoffs(
    thread_id: UUID,
    ctx: AuthContext = Depends(require_channel_status),
    studio_store=Depends(get_studio_definition_store_dep),
    conv_store=Depends(get_conversation_store_dep),
    threads=Depends(get_thread_store_dep),
) -> list[HandoffOut]:
    """The thread's hand-off notes, oldest first (the next agent reads the newest; SW renders it)."""
    thread = _thread_do_token(ctx, conv_store, threads, thread_id)
    agentes = mapa_agentes(studio_store, ctx.org_id)
    lead = threads.get_lead_ref(ctx.org_id, thread.lead_ref_id) if thread.lead_ref_id else None
    return [_handoff_out(h, agentes, lead.ref_externa if lead else None) for h in threads.list_handoffs(ctx.org_id, thread.id)]


def _handoff_do_token(ctx: AuthContext, conv_store: Any, threads: Any, handoff_id: UUID) -> Any:
    handoff = threads.get_handoff(ctx.org_id, handoff_id)
    if handoff is None:
        raise _err(404, "handoff_not_found", "Handoff não encontrado.")
    _thread_do_token(ctx, conv_store, threads, handoff.thread_id)  # same visibility as the thread
    return handoff


@router.get("/api/channels/handoffs/{handoff_id}", response_model=HandoffOut)
def get_handoff(
    handoff_id: UUID,
    ctx: AuthContext = Depends(require_channel_status),
    studio_store=Depends(get_studio_definition_store_dep),
    conv_store=Depends(get_conversation_store_dep),
    threads=Depends(get_thread_store_dep),
) -> HandoffOut:
    handoff = _handoff_do_token(ctx, conv_store, threads, handoff_id)
    lead = threads.get_lead_ref(ctx.org_id, handoff.lead_ref_id) if handoff.lead_ref_id else None
    return _handoff_out(handoff, mapa_agentes(studio_store, ctx.org_id), lead.ref_externa if lead else None)


@router.post("/api/channels/handoffs/{handoff_id}/aceite", response_model=HandoffOut)
def accept_handoff(
    handoff_id: UUID,
    payload: HandoffAceiteRequest,
    ctx: AuthContext = Depends(require_channel_turn),
    studio_store=Depends(get_studio_definition_store_dep),
    conv_store=Depends(get_conversation_store_dep),
    threads=Depends(get_thread_store_dep),
) -> HandoffOut:
    """The human operator took it (idempotent: the first acceptance wins)."""
    handoff = _handoff_do_token(ctx, conv_store, threads, handoff_id)
    handoff = threads.aceitar_handoff(ctx.org_id, handoff.id, payload.user_id)
    lead = threads.get_lead_ref(ctx.org_id, handoff.lead_ref_id) if handoff.lead_ref_id else None
    return _handoff_out(handoff, mapa_agentes(studio_store, ctx.org_id), lead.ref_externa if lead else None)


# ── consent (WhatsApp Business messaging policy) ────────────────────────────


def _consent_out(lead: Any, evento: OptOutEventoOut | None = None, **extra: Any) -> dict:
    return dict(
        lead_ref=lead.ref_externa, opt_in_em=lead.opt_in_em, opt_in_origem=lead.opt_in_origem,
        opt_out_em=lead.opt_out_em, opt_out_ativo=lead.opt_out_ativo, opt_out_evento=evento, **extra,
    )


@router.put("/api/channels/leads/{ref}/opt-in", response_model=LeadConsentOut)
def lead_opt_in(
    ref: str,
    payload: OptInRequest,
    ctx: AuthContext = Depends(require_channel_turn),
    threads=Depends(get_thread_store_dep),
    studio_store=Depends(get_studio_definition_store_dep),
) -> LeadConsentOut:
    """Record how and when the lead consented to be contacted. A LATER opt-in lifts an earlier opt-out."""
    _valida_ref(ref)
    lead = threads.registrar_opt_in(ctx.org_id, ref, origem=payload.origem, em=payload.em)
    evento = ultimo_evento_out(ctx.org_id, lead, threads, mapa_agentes(studio_store, ctx.org_id))
    return LeadConsentOut(**_consent_out(lead, evento))


@router.get("/api/channels/leads/{ref}/consentimento", response_model=LeadConsentOut)
def lead_consentimento(
    ref: str,
    ctx: AuthContext = Depends(require_channel_status),
    threads=Depends(get_thread_store_dep),
    studio_store=Depends(get_studio_definition_store_dep),
) -> LeadConsentOut:
    """The lead's consent state (opt-in / opt-out) and its latest opt-out event, independent of any thread
    (a lead can be opted out before it ever had one). A lead has to exist to be read: the opt-out POST registers
    it even without a thread, so ``lead_desconhecido`` (404) means nothing was ever recorded for it."""
    _valida_ref(ref)
    lead = threads.get_lead_ref_by_externa(ctx.org_id, ref)
    if lead is None:
        raise _err(404, "lead_desconhecido", "Lead não encontrado.")
    evento = ultimo_evento_out(ctx.org_id, lead, threads, mapa_agentes(studio_store, ctx.org_id))
    return LeadConsentOut(**_consent_out(lead, evento))


@router.post("/api/channels/leads/{ref}/opt-out", response_model=OptOutOut)
def lead_opt_out(
    ref: str,
    payload: OptOutRequest,
    ctx: AuthContext = Depends(require_channel_turn),
    threads=Depends(get_thread_store_dep),
    studio_store=Depends(get_studio_definition_store_dep),
    sink=Depends(get_notification_sink_dep),
) -> OptOutOut:
    """The lead asked to stop ("parar"): every agent's participation in every thread of the lead ends
    (``encerrado``, motivo ``opt_out``), SW must suppress follow-ups, and the owner is TOLD: the event records who
    / why / what the lead said, and the org's owners/admins get an in-app notice (its outcome is on the event --
    a failed notice never undoes the opt-out). The lead is registered even when it has no thread yet, so a future
    thread respects the opt-out. Idempotent: a repeat while the opt-out is in force records no second event and
    notifies nobody again."""
    _valida_ref(ref)
    agentes = mapa_agentes(studio_store, ctx.org_id)
    service = OptOutService(threads, sink, agentes=lambda _org: agentes)
    res = service.registrar(
        ctx.org_id, ref, origem=payload.origem, motivo=payload.motivo, mensagem_lead=payload.mensagem_lead,
        agent_id=ctx.principal_agent_id if payload.origem == "agente" else None,
        ator_user_id=payload.ator_user_id, em=payload.em,
    )
    lead = threads.get_lead_ref_by_externa(ctx.org_id, ref)
    evento = evento_out(ctx.org_id, res.evento, threads, agentes, lead) if res.evento is not None else None
    return OptOutOut(**_consent_out(
        lead, evento, participantes_encerrados=res.participantes_encerrados,
        evento_id=res.evento.id if res.evento is not None else None))


@router.post("/api/channels/leads/{ref}/reativar", response_model=ReativarOut)
def lead_reativar(
    ref: str,
    payload: ReativarRequest,
    ctx: AuthContext = Depends(require_channel_turn),
    threads=Depends(get_thread_store_dep),
    studio_store=Depends(get_studio_definition_store_dep),
    sink=Depends(get_notification_sink_dep),
) -> ReativarOut:
    """An operator puts the lead back into the agents flow ("reativar o atendimento"). The opt-out is lifted
    (``opt_in_em`` now, ``opt_in_origem`` ``reativacao_manual``) and a ``reativacao`` event (operator, who, why) is
    recorded in one transaction; the org's owners/admins are told (a failed notice is recorded on the event, never
    an undone reactivation). Nothing else moves: the lead's next message reopens the ``encerrado`` participation of
    the agent that owns the line (``controles.decidir``). ``404 lead_desconhecido``; ``409 sem_opt_out_ativo``
    when the lead has no opt-out to lift."""
    _valida_ref(ref)
    agentes = mapa_agentes(studio_store, ctx.org_id)
    service = OptOutService(threads, sink, agentes=lambda _org: agentes)
    res = service.reativar(ctx.org_id, ref, ator_user_id=payload.ator_user_id, motivo=payload.motivo)
    if not res.encontrado:
        raise _err(404, "lead_desconhecido", "Lead não encontrado.")
    if not res.reativado or res.evento is None:
        raise _err(409, "sem_opt_out_ativo", "O lead não tem opt-out ativo para reativar.")
    lead = threads.get_lead_ref_by_externa(ctx.org_id, ref)
    evento = evento_out(ctx.org_id, res.evento, threads, agentes, lead)
    return ReativarOut(**_consent_out(lead, evento), evento=evento)


@router.get("/api/channels/opt-outs", response_model=OptOutEventosPage)
def list_opt_outs(
    limit: int = Query(default=50, ge=1, le=100),
    cursor: str | None = Query(default=None, max_length=200),
    lead_ref: str | None = Query(default=None, max_length=256),
    ctx: AuthContext = Depends(require_channel_status),
    studio_store=Depends(get_studio_definition_store_dep),
    threads=Depends(get_thread_store_dep),
) -> OptOutEventosPage:
    """The org's consent history -- opt-outs AND reactivations (``tipo``) -- newest first, with who / why / what
    the lead said and whether the owner was notified. The org comes from the token. ``lead_ref`` narrows it to one
    lead (an unknown lead has no events: an empty page). This is what social-wiring's opt-out screen reads."""
    lead_id = None
    if lead_ref is not None:
        lead = threads.get_lead_ref_by_externa(ctx.org_id, lead_ref)
        if lead is None:
            return OptOutEventosPage(items=[], next_cursor=None)
        lead_id = lead.id
    try:
        rows, proximo = threads.listar_opt_out_eventos(ctx.org_id, limit=limit, cursor=cursor, lead_ref_id=lead_id)
    except ValueError as exc:
        raise _err(422, "invalid_cursor", "Cursor inválido.") from exc
    agentes = mapa_agentes(studio_store, ctx.org_id)
    return OptOutEventosPage(items=[evento_out(ctx.org_id, e, threads, agentes) for e in rows], next_cursor=proximo)


@router.post("/api/channels/opt-outs/{evento_id}/notificar", response_model=OptOutEventoOut)
def renotificar_opt_out(
    evento_id: UUID,
    payload: NotificarOptOutRequest,
    ctx: AuthContext = Depends(require_channel_turn),
    studio_store=Depends(get_studio_definition_store_dep),
    threads=Depends(get_thread_store_dep),
    sink=Depends(get_notification_sink_dep),
) -> OptOutEventoOut:
    """Re-send the owner's notice of an event whose notification did not go out (``falhou`` / ``pendente``) and
    record the new outcome on it. ``ator_user_id`` is the social-wiring user who asked (logged). Idempotent:
    recipients that already got the notice are skipped (dedup on the event), and an event already ``enviada`` is
    returned unchanged -- never a second notice. A failed re-send is a ``200`` with ``notificacao_status``
    ``falhou`` and the error, like the first attempt."""
    ev = threads.get_opt_out_evento(ctx.org_id, evento_id)
    if ev is None:
        raise _err(404, "opt_out_not_found", "Registro de opt-out não encontrado.")
    agentes = mapa_agentes(studio_store, ctx.org_id)
    lead = threads.get_lead_ref(ctx.org_id, ev.lead_ref_id)
    if ev.notificacao_status != "enviada" and lead is not None:
        logger.info(
            "agents.lead_opt_out.renotificar org_id=%s evento_id=%s ator_user_id=%s", ctx.org_id, ev.id, payload.ator_user_id,
        )
        ev = OptOutService(threads, sink, agentes=lambda _org: agentes).notificar(ctx.org_id, ev, lead.ref_externa)
    return evento_out(ctx.org_id, ev, threads, agentes, lead)


def _valida_ref(ref: str) -> None:
    if not ref.strip() or len(ref) > 256:
        raise _err(422, "invalid_field", "Campo inválido: ref")


# ── Studio: reading a thread (org admin) ────────────────────────────────────


@router.get("/api/studio/threads/{thread_id}/mensagens", response_model=list[MensagemThreadOut])
def studio_thread_messages(
    thread_id: UUID,
    limite: int = Query(default=50, ge=1, le=200),
    ctx: AuthContext = Depends(require_admin),
    studio_store=Depends(get_studio_definition_store_dep),
    conv_store=Depends(get_conversation_store_dep),
    msg_store=Depends(get_message_store_dep),
) -> list[MensagemThreadOut]:
    """The conversation of a lead thread for an org admin: lead, agent, human and event lines with the
    author labelled. System notices, tool calls / results, token usage and version stamps are stripped
    (they are prompt-side internals, not part of what an org sees)."""
    try:
        thread = conv_store.get(ctx.org_id, thread_id)
    except NotFound as exc:
        raise _err(404, "thread_not_found", "Conversa não encontrada.") from exc
    if thread.tipo != "thread_lead":
        raise _err(404, "thread_not_found", "Conversa não encontrada.")
    agentes = mapa_agentes(studio_store, ctx.org_id)
    out = []
    for r in msg_store.list(ctx.org_id, thread.id, limite=limite):
        if r.role == "system" or (r.role == "assistant" and not (r.texto or "").strip()):
            continue
        key, nome = agentes.get(r.agent_id, (None, None)) if r.agent_id else (None, None)
        out.append(MensagemThreadOut(
            id=r.id, role=r.role, texto=r.texto, agent_key=key, agent_nome=nome,
            autor_user_id=r.autor_user_id, created_at=r.created_at,
        ))
    return out
