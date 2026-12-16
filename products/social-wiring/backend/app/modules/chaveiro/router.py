"""HTTP surface of the chaveiro (migration 432) -- tier:org: the router-level guard `get_current_user_org` (-> 401
without a token) pins every route to the member's org. Writing a key off (`chave_baixada`) is admin-only on the
trusted `public.noctus_users` row (`require_org_admin_for`).

A withdrawal / handover to the owner is the one async flow: the termo PDF is rendered (thread pool), stored in
the private bucket, THEN the event is written carrying its path + sha256. A refused transition deletes the PDF
just stored, so no orphan termo outlives a move that did not happen.

ROUTE ORDER: literals (`/buscar`, `/parceiros`, `/etiquetas.pdf`) precede `/{chave_ref}`.
"""
from __future__ import annotations

import hashlib
import uuid
from typing import Any, Callable, Optional

from fastapi import Depends, Query, Request
from fastapi.responses import Response
from starlette.concurrency import run_in_threadpool

from noctusai_lib.api.access_tiers import make_router
from noctusai_lib.api.auth.session import require_org_admin_for
from noctusai_lib.primitives.exceptions import NotFoundError

from app.dependencies import coerce_org_uuid, get_core_client, get_current_user_org
from app.modules.chaveiro import documentos as docs
from app.modules.chaveiro import service as svc
from app.modules.chaveiro.deps import TERMO_BUCKET, get_chaveiro_repo, get_chaveiro_storage, get_url_publica
from app.modules.chaveiro.schemas import (
    ChaveCriarBody,
    ChavePatchBody,
    MovimentoAssinadoBody,
    MovimentoSimplesBody,
    TermoPreviaBody,
)

router = make_router(tier="org", guard=get_current_user_org, prefix="/api/chaveiro", tags=["chaveiro"])

_STATUS = "^(no_escritorio|retirada|com_proprietario|perdida|baixada)$"
#: URL verb -> event type of the movements without a termo
_SIMPLES = {
    "devolver": "chave_devolvida",
    "receber": "chave_recebida_do_proprietario",
    "perder": "chave_perdida",
    "encontrar": "chave_encontrada",
}


def _parts(auth) -> tuple[Optional[str], str]:
    user, _token, raw_org = auth
    uid = getattr(user, "id", None)
    return (str(uid) if uid else None), str(coerce_org_uuid(raw_org))


def _pdf(data: bytes, nome: str) -> Response:
    return Response(content=data, media_type="application/pdf",
                    headers={"Content-Disposition": f'inline; filename="{nome}"', "Cache-Control": "no-store"})


@router.get("")
def listar_route(
    status: Optional[str] = Query(default=None, pattern=_STATUS),
    codigo_imovel: Optional[str] = Query(default=None, max_length=40),
    q: Optional[str] = Query(default=None, max_length=60),
    portador: Optional[str] = Query(default=None, max_length=120),
    auth=Depends(get_current_user_org),
    repo=Depends(get_chaveiro_repo),
) -> dict:
    _, org_id = _parts(auth)
    return svc.listar(repo, org_id, status=status, codigo_imovel=codigo_imovel, q=q, portador=portador)


@router.post("", status_code=201)
def criar_route(body: ChaveCriarBody, auth=Depends(get_current_user_org), repo=Depends(get_chaveiro_repo)) -> dict:
    user_id, org_id = _parts(auth)
    return svc.criar(repo, org_id, body, user_id)


@router.get("/buscar")
def buscar_route(q: str = Query(min_length=1, max_length=60), auth=Depends(get_current_user_org),
                 repo=Depends(get_chaveiro_repo)) -> dict:
    _, org_id = _parts(auth)
    return svc.buscar(repo, org_id, q)


@router.get("/parceiros")
def parceiros_route(auth=Depends(get_current_user_org), repo=Depends(get_chaveiro_repo)) -> dict:
    _, org_id = _parts(auth)
    return svc.listar_parceiros(repo, org_id)


@router.get("/etiquetas.pdf")
def etiquetas_route(
    ids: Optional[str] = Query(default=None, max_length=4000, description="chave ids or references, comma-separated"),
    codigo_imovel: Optional[str] = Query(default=None, max_length=40),
    formato: str = Query(default="a4", pattern="^(a4|rolo)$"),
    auth=Depends(get_current_user_org),
    repo=Depends(get_chaveiro_repo),
    resolver_url: Callable[[], str] = Depends(get_url_publica),
) -> Response:
    _, org_id = _parts(auth)
    lista = [i.strip() for i in (ids or "").split(",") if i.strip()]
    etiquetas = svc.etiquetas(repo, org_id, ids=lista, codigo_imovel=codigo_imovel, url_base=resolver_url())
    return _pdf(docs.etiquetas_pdf(etiquetas, formato=formato), "etiquetas-chaves.pdf")


@router.get("/{chave_ref}")
def obter_route(chave_ref: str, auth=Depends(get_current_user_org), repo=Depends(get_chaveiro_repo)) -> dict:
    _, org_id = _parts(auth)
    return svc.obter(repo, org_id, chave_ref)


@router.patch("/{chave_ref}")
def editar_route(chave_ref: str, body: ChavePatchBody, auth=Depends(get_current_user_org),
                 repo=Depends(get_chaveiro_repo)) -> dict:
    _, org_id = _parts(auth)
    return svc.editar(repo, org_id, chave_ref, body)


@router.post("/{chave_ref}/termo/previa")
def termo_previa_route(chave_ref: str, body: TermoPreviaBody, auth=Depends(get_current_user_org),
                       repo=Depends(get_chaveiro_repo)) -> dict:
    """The exact words the person will sign (nothing is written -- a new person is not created here)."""
    user_id, org_id = _parts(auth)
    prep = svc.preparar_termo(repo, org_id, chave_ref, body.acao, body.portador, body.finalidade, user_id,
                              criar_portador=False)
    return svc.previa_termo(prep)


async def _movimento_assinado(chave_ref: str, body: MovimentoAssinadoBody, acao: str, auth, repo, storage) -> dict:
    user_id, org_id = _parts(auth)
    png = docs.png_da_assinatura(body.assinatura_png)
    prep = svc.preparar_termo(repo, org_id, chave_ref, acao, body.portador, body.finalidade, user_id,
                              criar_portador=True)
    pdf = await run_in_threadpool(docs.termo_pdf, prep.dados_termo, png)
    event_id = str(uuid.uuid4())
    key = svc.termo_storage_key(org_id, prep.chave["id"], event_id)
    await storage.put(bucket=TERMO_BUCKET, key=key, data=pdf, content_type="application/pdf",
                      metadata={"chave": prep.chave["referencia"], "evento": event_id})
    try:
        return svc.registrar_movimento_assinado(
            repo, org_id, prep, event_id=event_id, termo_path=key, termo_sha256=hashlib.sha256(pdf).hexdigest(),
            observacao=body.observacao, actor_id=user_id)
    except Exception:
        await storage.delete(bucket=TERMO_BUCKET, key=key)  # no termo for a move that did not happen
        raise


@router.post("/{chave_ref}/retirar")
async def retirar_route(chave_ref: str, body: MovimentoAssinadoBody, auth=Depends(get_current_user_org),
                        repo=Depends(get_chaveiro_repo), storage=Depends(get_chaveiro_storage)) -> dict:
    return await _movimento_assinado(chave_ref, body, "retirar", auth, repo, storage)


@router.post("/{chave_ref}/entregar-proprietario")
async def entregar_route(chave_ref: str, body: MovimentoAssinadoBody, auth=Depends(get_current_user_org),
                         repo=Depends(get_chaveiro_repo), storage=Depends(get_chaveiro_storage)) -> dict:
    return await _movimento_assinado(chave_ref, body, "entregar_proprietario", auth, repo, storage)


@router.post("/{chave_ref}/baixar")
def baixar_route(chave_ref: str, request: Request, body: MovimentoSimplesBody, auth=Depends(get_current_user_org),
                 repo=Depends(get_chaveiro_repo)) -> dict:
    require_org_admin_for(get_core_client(), auth, request, "dar baixa em uma chave")
    user_id, org_id = _parts(auth)
    return svc.movimento_simples(repo, org_id, chave_ref, "chave_baixada", body.observacao, user_id)


@router.post("/{chave_ref}/{verbo}")
def movimento_route(chave_ref: str, verbo: str, body: MovimentoSimplesBody, auth=Depends(get_current_user_org),
                    repo=Depends(get_chaveiro_repo)) -> dict:
    tipo = _SIMPLES.get(verbo)
    if tipo is None:
        raise NotFoundError("Ação", verbo, feminino=True)
    user_id, org_id = _parts(auth)
    return svc.movimento_simples(repo, org_id, chave_ref, tipo, body.observacao, user_id)


@router.get("/{chave_ref}/termos/{event_id}.pdf")
async def termo_route(chave_ref: str, event_id: str, auth=Depends(get_current_user_org),
                      repo=Depends(get_chaveiro_repo), storage: Any = Depends(get_chaveiro_storage)) -> Response:
    _, org_id = _parts(auth)
    found = svc.termo_do_evento(repo, org_id, chave_ref, event_id)
    blob = await storage.get(bucket=TERMO_BUCKET, key=found["termo"]["path"])
    if blob is None:
        raise NotFoundError("Termo", event_id)
    return _pdf(blob.data, f"termo-{found['chave']['referencia']}.pdf")
