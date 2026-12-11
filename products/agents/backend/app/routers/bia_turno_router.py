"""``POST /api/channels/bia/turnos`` -- the streamed ``app`` turn of Bia (Assistant's internal agent), CONTRACT §5.1.

Tier ``service``: a channel token of the grant (org, bia). Anything else is refused BEFORE the stream opens, as an ordinary
``{detail, code}`` error: a token of another agent (``403 agent_not_allowed``), a channel other than ``app``
(``403 canal_nao_permitido`` -- the generic ``/api/channels/turns`` refuses Bia on every channel, and this route IS the app
channel), the switch off (``503 bia_desligada``), a conversation of another user (``404 conversa_nao_encontrada``), a second
turn (``409 turno_em_andamento``), the monthly cap (``429 limite_mensal_bia``), an unverifiable cap
(``503 orcamento_nao_verificavel``)."""
from __future__ import annotations

from typing import Any

from fastapi import Depends, Header
from fastapi.responses import StreamingResponse
from noctusai_lib.api.access_tiers import make_router
from noctusai_lib.api.auth.session import AuthContext

from app.assistente_interno import quadros as Q
from app.assistente_interno.cliente_ferramentas import ClienteFerramentas, get_cliente_ferramentas
from app.assistente_interno.custos import BiaRecusa
from app.assistente_interno.ferramentas import EventosSeguranca, LogEventosSeguranca
from app.assistente_interno.modelo import ModeloSeed
from app.assistente_interno.repositorio import BiaRepositorio, get_bia_repositorio
from app.assistente_interno.turno import DepsBia, preparar_turno
from app.channels import turno as turno_mod
from app.config import settings
from app.dependencies import (
    get_channel_llm_runtime_dep,
    get_conformidade_store_dep,
    get_conversation_store_dep,
    get_message_store_dep,
    get_notification_sink_dep,
    require_channel_turn,
)
from app.routers.channels_router import CHANNEL_STUDIO_RUNTIME, _ChannelRoute, _err, _resolve_channel_agent
from app.routers.conversations_router import INSTANCE_ID
from app.routers.studio_agents_router import get_knowledge_catalog_dep, get_studio_definition_store_dep
from app.schemas.channels import BiaTurnoRequest

__all__ = ["router", "get_bia_repositorio_dep", "get_bia_eventos_dep", "get_bia_cliente_dep", "get_bia_provider_dep"]

router = make_router(
    tier="service", guard=require_channel_turn, prefix="/api/channels/bia", tags=["bia"], route_class=_ChannelRoute)


def get_bia_repositorio_dep(conv_store=Depends(get_conversation_store_dep)) -> BiaRepositorio:
    return get_bia_repositorio(settings, conv_store)


def get_bia_eventos_dep() -> EventosSeguranca:
    return LogEventosSeguranca()


def get_bia_cliente_dep() -> ClienteFerramentas:
    return get_cliente_ferramentas(settings)


def get_bia_provider_dep(runtime: Any = Depends(get_channel_llm_runtime_dep)) -> Any | None:
    """The seed provider seam of the runtime (``None`` in production; a ``FakeProvider`` in the mechanism suite)."""
    return runtime.provider_impl


@router.post("/turnos")
async def turno_bia(
    payload: BiaTurnoRequest,
    ctx: AuthContext = Depends(require_channel_turn),
    x_turn_id: str | None = Header(default=None),
    studio_store=Depends(get_studio_definition_store_dep),
    catalog=Depends(get_knowledge_catalog_dep),
    conv_store=Depends(get_conversation_store_dep),
    msg_store=Depends(get_message_store_dep),
    conformidade=Depends(get_conformidade_store_dep),
    runtime: Any = Depends(get_channel_llm_runtime_dep),
    sink=Depends(get_notification_sink_dep),
    repo: BiaRepositorio = Depends(get_bia_repositorio_dep),
    eventos: EventosSeguranca = Depends(get_bia_eventos_dep),
    cliente: ClienteFerramentas = Depends(get_bia_cliente_dep),
    provider_impl: Any = Depends(get_bia_provider_dep),
) -> StreamingResponse:
    agent = _resolve_channel_agent(studio_store, ctx, "bia")  # 404 agent_not_found / 403 agent_not_allowed (another agent's token)
    svc = turno_mod.ServicosCanal(
        studio_store=studio_store, catalog=catalog, conversations=conv_store, messages=msg_store, threads=None,
        controles=None, conformidade=conformidade, qual=None, padroes=None, ident=None, sw=None)  # no SW client: by construction

    def _modelo(prep: Any, req: BiaTurnoRequest):
        return ModeloSeed(
            org_id=req.org_id, provider=prep.spec.provider, model=prep.spec.model, chave=runtime.resolver_chave,
            provider_impl=provider_impl, temperatura=prep.spec.temperature if prep.spec.temperature is not None else 0.3,
            usuario_id=req.usuario_id, conversa_id=req.conversa_id, produto=ctx.issuer or "assistant")

    deps = DepsBia(
        repo=repo, svc=svc, runtime=runtime, eventos=eventos, sink=sink, modelo_factory=_modelo, cliente=cliente,
        instancia=INSTANCE_ID, teto_usd=float(settings.bia_teto_mensal_usd))
    try:
        turno = await preparar_turno(payload, org_id=ctx.org_id, agent=agent, deps=deps, x_turn_id=x_turn_id)
    except BiaRecusa as exc:
        raise _err(exc.status, exc.codigo, exc.detalhe, headers=exc.headers) from exc
    return StreamingResponse(turno.quadros(), media_type="text/event-stream; charset=utf-8", headers={
        k: v for k, v in Q.CABECALHOS_SSE.items() if k.lower() != "content-type"})
