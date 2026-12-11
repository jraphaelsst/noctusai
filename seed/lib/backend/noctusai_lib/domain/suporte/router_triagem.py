"""HTTP shell of the NoctusAI team's triage of every org's tickets (tier `platform`; Core mounts it).

`platform_admin_dependency` MUST be the product's platform-admin gate (Core: `require_platform_admin_dep`). Contract:
`project-history/plans/suporte/CONTRACT-suporte-chamados.md`. Own module so the static access-tier scan sees one tier per file.
"""
from __future__ import annotations

import asyncio
from typing import Any, Callable, Optional

from fastapi import Depends, Query
from noctusai_lib.api.access_tiers import make_router

from . import config as cfg
from .lifecycle import ESTADOS, SuporteErro
from .router import _http, _publico, _run
from .schemas import AguardarCliente, Fechar, MensagemEquipe, Resolver, Triar
from .service import Ator, SuporteService
from .store import SuporteStore


def create_suporte_triagem_router(
    *, product_slug: str, store: SuporteStore, platform_admin_dependency: Callable[..., Any],
    user_id_from_auth: Callable[[Any], str], prefix: str = "/api/admin/suporte",
):
    """The team's triage. `platform_admin_dependency` MUST be the product's platform-admin gate (Core: `get_current_admin`)."""
    svc = SuporteService(store, produto=product_slug)
    router = make_router(tier="platform", guard=platform_admin_dependency, prefix=prefix, tags=["suporte-triagem"])

    def equipe_of(auth) -> Ator:
        uid = str(user_id_from_auth(auth))
        perfil = store.perfil(uid)
        return Ator(user_id=uid, org_id=(perfil.org_id if perfil else ""), nome=(perfil.nome if perfil else ""),
                    email=(perfil.email if perfil else None), org_role=None)

    @router.get("/chamados")
    async def triagem_listar(
        estado: Optional[str] = None, produto: Optional[str] = None, categoria: Optional[str] = None,
        prioridade: Optional[str] = None, org_id: Optional[str] = None,
        limit: int = Query(cfg.LISTA_LIMITE_PADRAO, ge=1, le=cfg.LISTA_LIMITE_MAX), offset: int = Query(0, ge=0),
        auth=Depends(platform_admin_dependency),
    ):
        if estado is not None and estado not in ESTADOS:
            raise _http(SuporteErro(422, "estado_invalido", "Estado inválido."))
        rows, total = await _run(lambda: svc.equipe_listar(
            org_id=org_id, estado=estado, produto=produto, categoria=categoria, prioridade=prioridade, limit=limit, offset=offset))
        return {"data": [_publico(r, equipe=True) for r in rows], "total": total}

    @router.get("/chamados/{chamado_id}")
    async def triagem_detalhe(chamado_id: str, auth=Depends(platform_admin_dependency)):
        return {"data": _publico(await _run(lambda: svc.equipe_detalhe(chamado_id)), equipe=True)}

    @router.post("/chamados/{chamado_id}/assumir")
    async def assumir(chamado_id: str, auth=Depends(platform_admin_dependency)):
        uid = str(user_id_from_auth(auth))
        return {"data": _publico(await _run(lambda: svc.assumir(uid, chamado_id)), equipe=True)}

    @router.post("/chamados/{chamado_id}/mensagens", status_code=201)
    async def mensagem(chamado_id: str, body: MensagemEquipe, auth=Depends(platform_admin_dependency)):
        equipe = await asyncio.to_thread(equipe_of, auth)
        return {"data": await _run(lambda: svc.equipe_mensagem(equipe, chamado_id, conteudo=body.conteudo, interna=body.interna))}

    @router.post("/chamados/{chamado_id}/aguardar-cliente")
    async def aguardar(chamado_id: str, body: AguardarCliente, auth=Depends(platform_admin_dependency)):
        equipe = await asyncio.to_thread(equipe_of, auth)
        return {"data": _publico(await _run(lambda: svc.aguardar_cliente(equipe, chamado_id, body.conteudo)), equipe=True)}

    @router.post("/chamados/{chamado_id}/resolver")
    async def resolver(chamado_id: str, body: Resolver, auth=Depends(platform_admin_dependency)):
        equipe = await asyncio.to_thread(equipe_of, auth)
        return {"data": _publico(await _run(lambda: svc.resolver(
            equipe, chamado_id, motivo_resolucao=body.motivo_resolucao, conteudo=body.conteudo)), equipe=True)}

    @router.post("/chamados/{chamado_id}/fechar")
    async def fechar(chamado_id: str, body: Fechar, auth=Depends(platform_admin_dependency)):
        equipe = await asyncio.to_thread(equipe_of, auth)
        return {"data": _publico(await _run(lambda: svc.fechar(equipe, chamado_id, body.motivo_resolucao)), equipe=True)}

    @router.patch("/chamados/{chamado_id}")
    async def triar(chamado_id: str, body: Triar, auth=Depends(platform_admin_dependency)):
        equipe = await asyncio.to_thread(equipe_of, auth)
        return {"data": _publico(await _run(lambda: svc.triar(
            equipe, chamado_id, categoria=body.categoria, prioridade=body.prioridade)), equipe=True)}

    return router
