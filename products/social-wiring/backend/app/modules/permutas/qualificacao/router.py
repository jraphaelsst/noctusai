"""HTTP surface for the permuta qualification registry (`/api/permuta-qualificacao`).

Separate prefix from `/api/permutas` on purpose: that router declares a 1-segment dynamic path (`/{ativo_id}`) at its root, so nesting under it
would depend on registration order. Tier `org` (a customer's own data), guarded by `get_current_user_org` at the router level.

    GET  /fila                                  ativos still to qualify, most matches unlocked first
    GET  /ativos/{ativo_id}                     the drawer: owner, ativo, attempts timeline, may-contact
    POST /ativos/{ativo_id}/iniciar             open a qualification (idempotent: returns the open one)
    POST /ativos/{ativo_id}/nao-contatar        one-click "do not contact" (ativo + owner), closes the qualification
    POST /{qualificacao_id}/tentativas          register a contact attempt (toque 0..3, canal, enviada_em)
    POST /{qualificacao_id}/respostas           register what the owner said (words verbatim + criteria, marked 'corretor')
    POST /{qualificacao_id}/concluir            conclude with a resultado
"""
from __future__ import annotations

from uuid import UUID

from fastapi import Depends

from noctusai_lib.api.access_tiers import make_router

from app.dependencies import coerce_org_uuid, get_current_user_org, get_user_client
from app.modules.permutas.qualificacao import service as svc
from app.modules.permutas.qualificacao.schemas import (
    ConcluirBody,
    IniciarBody,
    NaoContatarBody,
    RespostaBody,
    TentativaBody,
)

router = make_router(
    tier="org", guard=get_current_user_org, prefix="/api/permuta-qualificacao", tags=["permuta-qualificacao"]
)


def _parts(auth: tuple):
    user, token, raw_org = auth
    return user, get_user_client(token), coerce_org_uuid(raw_org)


def _uid(user):
    raw = getattr(user, "id", None)
    return UUID(str(raw)) if raw else None


def _nome(user, informado):
    """The operator's display name: what the caller sent, else the signed-in user's e-mail local part."""
    if informado and informado.strip():
        return informado.strip()
    email = getattr(user, "email", None) or ""
    return (email.split("@")[0] or "Equipe").strip() or "Equipe"


@router.get("/fila")
def fila_route(auth: tuple = Depends(get_current_user_org)) -> dict:
    _user, client, org_id = _parts(auth)
    return svc.listar_fila(client, org_id)


@router.get("/ativos/{ativo_id}")
def ficha_route(ativo_id: UUID, auth: tuple = Depends(get_current_user_org)) -> dict:
    _user, client, org_id = _parts(auth)
    return svc.obter_ficha(client, org_id, ativo_id)


@router.post("/ativos/{ativo_id}/iniciar", status_code=201)
def iniciar_route(ativo_id: UUID, body: IniciarBody, auth: tuple = Depends(get_current_user_org)) -> dict:
    user, client, org_id = _parts(auth)
    return svc.iniciar(
        client, org_id, ativo_id,
        operador_tipo=body.operador_tipo, operador_nome=_nome(user, body.operador_nome), user_id=_uid(user),
    )


@router.post("/ativos/{ativo_id}/nao-contatar")
def nao_contatar_route(ativo_id: UUID, body: NaoContatarBody, auth: tuple = Depends(get_current_user_org)) -> dict:
    user, client, org_id = _parts(auth)
    return svc.nao_contatar(
        client, org_id, ativo_id, motivo=body.motivo,
        operador_tipo=body.operador_tipo, operador_nome=_nome(user, body.operador_nome), user_id=_uid(user),
    )


@router.post("/{qualificacao_id}/tentativas", status_code=201)
def tentativa_route(qualificacao_id: UUID, body: TentativaBody, auth: tuple = Depends(get_current_user_org)) -> dict:
    user, client, org_id = _parts(auth)
    return svc.registrar_tentativa(
        client, org_id, qualificacao_id, toque=body.toque, canal=body.canal,
        enviada_em=body.enviada_em.isoformat() if body.enviada_em else None, user_id=_uid(user),
    )


@router.post("/{qualificacao_id}/respostas", status_code=201)
def resposta_route(qualificacao_id: UUID, body: RespostaBody, auth: tuple = Depends(get_current_user_org)) -> dict:
    user, client, org_id = _parts(auth)
    # exclude_unset: a criterion left out is left alone; one sent as null clears the column.
    criterios = body.criterios.model_dump(mode="json", exclude_unset=True) if body.criterios else None
    return svc.registrar_resposta(
        client, org_id, qualificacao_id, texto=body.texto, criterios=criterios, user_id=_uid(user),
    )


@router.post("/{qualificacao_id}/concluir")
def concluir_route(qualificacao_id: UUID, body: ConcluirBody, auth: tuple = Depends(get_current_user_org)) -> dict:
    user, client, org_id = _parts(auth)
    return svc.concluir(
        client, org_id, qualificacao_id, resultado=body.resultado, motivo=body.motivo, user_id=_uid(user),
    )


__all__ = ["router"]
