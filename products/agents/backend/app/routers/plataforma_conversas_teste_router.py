"""Test conversations of an agent in evaluation mode (owner 2026-12-05) -- see, resume, restart. Platform admin only.

CONTRACT (access tier ``platform``: ``require_platform_admin`` = 401 unauthenticated, 403 ``platform_admin_required`` for anyone else, a
content token included -- acting on a conversation is a human act; mutations are audited as participant events with the actor):

* ``GET  /api/studio/plataforma/agentes/{key}/conversas-de-teste`` -> ``{agent_key, numeros[], conversas[], resumo{}}``: every allow-listed
  number (evaluators + ``contatos_permitidos``) with its ACTIVE conversation per org (estado, motivo, since when, last message, plain-language
  meaning, whether Retomar / Reiniciar apply); a number with no conversation comes back once with ``thread_id`` null.
* ``POST .../conversas-de-teste/{thread_id}/retomar``   -> the participant goes back to ``ativo`` (event motivo ``teste_retomado``). 404 ``conversa_teste_nao_encontrada`` unless the
  thread's phone is in the allow-list (a real lead's thread is never actionable); 409 ``outro_agente_ativo``.
* ``POST .../conversas-de-teste/{thread_id}/reiniciar`` -> the participant closes (event ``teste_reiniciado``) and the thread is archived: the number's next
  message opens a FRESH thread. Same 404; 409 ``turn_in_progress``. Nothing is deleted; the lead's qualification profile (a property of the contact) is kept.

Seams: the stores of the channel threads router + ``get_org_directory_dep``.
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.channels import conversas_teste as svc
from app.config import settings
from app.dependencies import get_conversation_store_dep, get_org_directory_dep, require_platform_admin
from app.routers.channel_threads_router import (
    _agente_por_chave, _err, get_agent_controle_store_dep, get_thread_store_dep, get_usuarios_avaliacao_dep,
)
from app.routers.conversations_router import INSTANCE_ID
from app.routers.studio_agents_router import actor_id, get_studio_definition_store_dep
from app.stores.errors import NotFound, TurnInProgress
from app.stores.threads import OutroAgenteAtivo
from noctusai_lib.api.auth.session import AuthContext

logger = logging.getLogger(__name__)

router = APIRouter(tags=["plataforma-conversas-teste"], include_in_schema=False)

_BASE = "/api/studio/plataforma/agentes/{agent_key}/conversas-de-teste"


class NumeroTesteOut(BaseModel):
    numero: str
    nome: str | None = None
    origem: Literal["avaliador", "contato"]


class ConversaTesteOut(BaseModel):
    numero: str
    org_id: UUID
    org_nome: str | None = None
    thread_id: UUID | None = None
    nome: str | None = None
    estado: Literal["ativo", "pausado", "concluido", "encerrado", "transferido"] | None = None
    motivo: str | None = None
    motivo_rotulo: str | None = None
    desde: datetime | None = None
    pausado_ate: datetime | None = None
    ultima_mensagem_em: datetime | None = None
    significado: str
    pode_retomar: bool
    pode_reiniciar: bool


class ResumoTesteOut(BaseModel):
    abertas: int
    pausadas: int
    concluidas: int
    encerradas: int


class ConversasTesteOut(BaseModel):
    agent_key: str
    numeros: list[NumeroTesteOut]
    conversas: list[ConversaTesteOut]
    resumo: ResumoTesteOut


def _out(c: svc.ConversaTeste) -> ConversaTesteOut:
    return ConversaTesteOut(**c.__dict__)


def _deps(studio_store, controles, threads, usuarios, conversations) -> dict:
    return dict(
        controles=controles, usuarios=usuarios, conversations=conversations, threads=threads, studio_store=studio_store)


@router.get(_BASE, response_model=ConversasTesteOut)
def listar_conversas_de_teste(
    agent_key: str,
    ctx: AuthContext = Depends(require_platform_admin),
    studio_store=Depends(get_studio_definition_store_dep),
    controles=Depends(get_agent_controle_store_dep),
    threads=Depends(get_thread_store_dep),
    usuarios=Depends(get_usuarios_avaliacao_dep),
    conversations=Depends(get_conversation_store_dep),
    orgs=Depends(get_org_directory_dep),
) -> ConversasTesteOut:
    agent = _agente_por_chave(studio_store, ctx.org_id, agent_key)
    try:
        numeros, linhas, resumo = svc.listar(
            org_id=ctx.org_id, agent=agent, controles=controles, usuarios=usuarios, conversations=conversations,
            threads=threads, studio_store=studio_store, orgs=orgs)
    except NotFound as exc:
        raise _err(404, "agent_not_found", "Agente não encontrado.") from exc
    return ConversasTesteOut(
        agent_key=agent.key, numeros=[NumeroTesteOut(**n.__dict__) for n in numeros], conversas=[_out(c) for c in linhas],
        resumo=ResumoTesteOut(**resumo.__dict__))


@router.post(_BASE + "/{thread_id}/retomar", response_model=ConversasTesteOut)
def retomar_conversa_de_teste(
    agent_key: str,
    thread_id: UUID,
    ctx: AuthContext = Depends(require_platform_admin),
    studio_store=Depends(get_studio_definition_store_dep),
    controles=Depends(get_agent_controle_store_dep),
    threads=Depends(get_thread_store_dep),
    usuarios=Depends(get_usuarios_avaliacao_dep),
    conversations=Depends(get_conversation_store_dep),
    orgs=Depends(get_org_directory_dep),
) -> ConversasTesteOut:
    """Returns the refreshed panel."""
    agent = _agente_por_chave(studio_store, ctx.org_id, agent_key)
    try:
        svc.retomar(org_id=ctx.org_id, agent=agent, thread_id=thread_id, ator_user_id=actor_id(ctx),
                    **_deps(studio_store, controles, threads, usuarios, conversations))
    except svc.ConversaTesteInvalida as exc:
        raise _err(404, "conversa_teste_nao_encontrada", "Conversa de teste não encontrada.") from exc
    except OutroAgenteAtivo as exc:
        raise _err(409, "outro_agente_ativo", "Outro agente está ativo nesta conversa.") from exc
    return listar_conversas_de_teste(
        agent_key, ctx, studio_store, controles, threads, usuarios, conversations, orgs)


@router.post(_BASE + "/{thread_id}/reiniciar", response_model=ConversasTesteOut)
def reiniciar_conversa_de_teste(
    agent_key: str,
    thread_id: UUID,
    ctx: AuthContext = Depends(require_platform_admin),
    studio_store=Depends(get_studio_definition_store_dep),
    controles=Depends(get_agent_controle_store_dep),
    threads=Depends(get_thread_store_dep),
    usuarios=Depends(get_usuarios_avaliacao_dep),
    conversations=Depends(get_conversation_store_dep),
    orgs=Depends(get_org_directory_dep),
) -> ConversasTesteOut:
    """Returns the refreshed panel (the restarted number now reads "sem conversa")."""
    agent = _agente_por_chave(studio_store, ctx.org_id, agent_key)
    try:
        svc.reiniciar(org_id=ctx.org_id, agent=agent, thread_id=thread_id, ator_user_id=actor_id(ctx),
                      instance_id=INSTANCE_ID, ttl_seconds=settings.turn_lock_ttl_seconds,
                      **_deps(studio_store, controles, threads, usuarios, conversations))
    except svc.ConversaTesteInvalida as exc:
        raise _err(404, "conversa_teste_nao_encontrada", "Conversa de teste não encontrada.") from exc
    except TurnInProgress as exc:
        raise _err(409, "turn_in_progress", "A Julia está respondendo agora; tente de novo em instantes.") from exc
    return listar_conversas_de_teste(
        agent_key, ctx, studio_store, controles, threads, usuarios, conversations, orgs)
