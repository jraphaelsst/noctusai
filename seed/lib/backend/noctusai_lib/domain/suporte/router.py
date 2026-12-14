"""HTTP shells of the Suporte organ (contract `project-history/plans/suporte/CONTRACT-suporte-chamados.md`).

* `create_suporte_router(...)`        -- `/api/suporte/*`, tier `org`: opened by a member, listed by the author (or the org admin).
* `create_suporte_triagem_router(...)` -- `/api/admin/suporte/*`, tier `platform`: the NoctusAI team's triage (mounted by Core only).

Errors are `{"detail": {"detail": <pt-BR>, "code": <slug>}}`; a ticket outside the caller's reach is `404 chamado_nao_encontrado`.
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any, Callable, Optional

from fastapi import Depends, HTTPException, Query
from noctusai_lib.api.access_tiers import make_router

from . import config as cfg
from .lifecycle import ESTADOS, SuporteErro
from .schemas import AbrirChamado, Avaliacao, NovaMensagem
from .service import Ator, SuporteService
from .store import SuporteStore

logger = logging.getLogger(__name__)

_PRIVADOS = {"autor_email"}


def _http(exc: SuporteErro) -> HTTPException:
    return HTTPException(status_code=exc.status, detail={"detail": exc.mensagem, "code": exc.code})


def _publico(row: dict, *, equipe: bool = False) -> dict:
    return {k: v for k, v in row.items() if equipe or k not in _PRIVADOS}


async def _run(fn: Callable[[], Any]) -> Any:
    """The store is synchronous (PostgREST): run it off the event loop and map refusals to HTTP."""
    try:
        return await asyncio.to_thread(fn)
    except SuporteErro as exc:
        raise _http(exc) from exc


def _ator(store: SuporteStore, auth: Any, org_id_from_auth: Callable[[Any], str], user_id_from_auth: Callable[[Any], str]) -> Ator:
    raw_org = org_id_from_auth(auth)
    if not raw_org:
        raise SuporteErro(403, "sem_organizacao", "Seu usuário não tem organização associada.")
    user_id, org_id = str(user_id_from_auth(auth)), str(raw_org)
    perfil = store.perfil(user_id)
    # The role only counts for the org the profile belongs to (an acting platform admin is a plain member elsewhere).
    papel = perfil.org_role if perfil and str(perfil.org_id) == org_id else None
    return Ator(user_id=user_id, org_id=org_id, nome=(perfil.nome if perfil else ""),
                email=(perfil.email if perfil else None), org_role=papel)


def create_suporte_router(
    *, product_slug: str, store: SuporteStore, auth_dependency: Callable[..., Any],
    org_id_from_auth: Callable[[Any], str], user_id_from_auth: Callable[[Any], str], prefix: str = "/api/suporte",
):
    if not product_slug:
        raise ValueError("create_suporte_router needs product_slug (it is stamped on every ticket)")
    svc = SuporteService(store, produto=product_slug)
    router = make_router(tier="org", guard=auth_dependency, prefix=prefix, tags=["suporte"])

    async def ator_of(auth) -> Ator:
        return await _run(lambda: _ator(store, auth, org_id_from_auth, user_id_from_auth))

    @router.post("/chamados", status_code=201)
    async def abrir(body: AbrirChamado, auth=Depends(auth_dependency)):
        ator = await ator_of(auth)
        row = await _run(lambda: svc.abrir(
            ator, titulo=body.titulo, descricao=body.descricao, categoria=body.categoria, pagina_atual=body.pagina_atual,
            conversa_id=str(body.conversa_id) if body.conversa_id else None, origem=body.origem))
        return {"data": _publico(row)}

    @router.get("/chamados")
    async def listar(
        escopo: str = Query("meus", pattern="^(meus|org)$"), estado: Optional[str] = Query(None),
        limit: int = Query(cfg.LISTA_LIMITE_PADRAO, ge=1, le=cfg.LISTA_LIMITE_MAX), offset: int = Query(0, ge=0),
        auth=Depends(auth_dependency),
    ):
        if estado is not None and estado not in ESTADOS:
            raise _http(SuporteErro(422, "estado_invalido", "Estado inválido."))
        ator = await ator_of(auth)
        rows, total = await _run(lambda: svc.listar(ator, escopo=escopo, estado=estado, limit=limit, offset=offset))
        return {"data": [_publico(r) for r in rows], "total": total}

    @router.get("/chamados/{chamado_id}")
    async def detalhe(chamado_id: str, auth=Depends(auth_dependency)):
        ator = await ator_of(auth)
        return {"data": _publico(await _run(lambda: svc.detalhe(ator, chamado_id)))}

    @router.post("/chamados/{chamado_id}/mensagens", status_code=201)
    async def responder(chamado_id: str, body: NovaMensagem, auth=Depends(auth_dependency)):
        ator = await ator_of(auth)
        return {"data": await _run(lambda: svc.mensagem_do_cliente(ator, chamado_id, body.conteudo))}

    @router.post("/chamados/{chamado_id}/cancelar")
    async def cancelar(chamado_id: str, auth=Depends(auth_dependency)):
        ator = await ator_of(auth)
        return {"data": _publico(await _run(lambda: svc.cancelar(ator, chamado_id)))}

    @router.post("/chamados/{chamado_id}/reabrir")
    async def reabrir(chamado_id: str, auth=Depends(auth_dependency)):
        ator = await ator_of(auth)
        return {"data": _publico(await _run(lambda: svc.reabrir(ator, chamado_id)))}

    @router.post("/chamados/{chamado_id}/avaliacao")
    async def avaliar(chamado_id: str, body: Avaliacao, auth=Depends(auth_dependency)):
        ator = await ator_of(auth)
        return {"data": _publico(await _run(lambda: svc.avaliar(ator, chamado_id, nota=body.nota, comentario=body.comentario)))}

    return router
