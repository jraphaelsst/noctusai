"""What social-wiring sends to Vista -- the owner's switch and queue.

  GET  /api/vista-saida                                 owner  {data: {modo, alterado_em, contagem, nao_enviadas, aguardando_preparo, parcial}}
  PUT  /api/vista-saida/modo            {modo}          owner  {data: the summary after}
  GET  /api/vista-saida/itens?situacao&limit            owner  {data: {itens}}
  POST /api/vista-saida/itens/{id}/tentar-de-novo       owner  {data: item}   409 item_mudou
  POST /api/vista-saida/itens/{id}/decidir  {escolha}   owner  {data: item}   409 item_mudou | valor_do_vista_ilegivel

No session = strict 401; an admin or member = 403 `exclusivo_proprietario`. Nothing here calls Vista: sending is the worker's.
"""
# No `from __future__ import annotations`: FastAPI body/param models are resolved from the signature.
from typing import Any, Literal, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request

from noctusai_lib.api import StrictHttpModel

from app.dependencies import coerce_org_uuid, get_current_user_org
from app.modules.supervisao.router import exigir_dono
from app.modules.vista_saida.deps import get_ponte
from app.modules.vista_saida.servico import Ponte

router = APIRouter(prefix="/api/vista-saida", tags=["vista-saida"])

Situacao = Literal["simulado", "na_fila", "tentando_de_novo", "enviado", "parado", "esperando_pessoa", "falhou"]


class ModoIn(StrictHttpModel):
    modo: Literal["desligada", "simulacao", "ligada"]


class DecisaoIn(StrictHttpModel):
    escolha: Literal["enviar_nosso", "manter_vista"]


def _dono(auth: tuple, request: Optional[Request]) -> tuple[str, str]:
    """`(org_id, user_id)` of the owner of the session's selected org, or 403."""
    exigir_dono(auth, request, "O envio ao Vista")
    return str(coerce_org_uuid(auth[2])), str(auth[0].id)


@router.get("")
def resumo(request: Request = None, auth: tuple = Depends(get_current_user_org), ponte: Ponte = Depends(get_ponte)) -> dict[str, Any]:
    org, _ = _dono(auth, request)
    return {"data": ponte.resumo(org)}


@router.put("/modo")
def mudar_modo(body: ModoIn, request: Request = None, auth: tuple = Depends(get_current_user_org), ponte: Ponte = Depends(get_ponte)) -> dict[str, Any]:
    org, user = _dono(auth, request)
    ponte.mudar_modo(org, body.modo, user)
    return {"data": ponte.resumo(org)}


@router.get("/itens")
def itens(
    request: Request = None, situacao: Optional[Situacao] = None, limit: int = Query(50, ge=1, le=200),
    auth: tuple = Depends(get_current_user_org), ponte: Ponte = Depends(get_ponte),
) -> dict[str, Any]:
    org, _ = _dono(auth, request)
    return {"data": {"itens": ponte.itens(org, situacao, limit)}}


@router.post("/itens/{item_id}/tentar-de-novo")
def tentar_de_novo(item_id: UUID, request: Request = None, auth: tuple = Depends(get_current_user_org), ponte: Ponte = Depends(get_ponte)) -> dict[str, Any]:
    org, user = _dono(auth, request)
    return {"data": ponte.tentar_de_novo(org, str(item_id), user)}


@router.post("/itens/{item_id}/decidir")
def decidir(item_id: UUID, body: DecisaoIn, request: Request = None, auth: tuple = Depends(get_current_user_org), ponte: Ponte = Depends(get_ponte)) -> dict[str, Any]:
    org, user = _dono(auth, request)
    return {"data": ponte.decidir(org, str(item_id), body.escolha, user)}
