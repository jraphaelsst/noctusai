"""`/api/assistant/pre-venda` -- the lead-to-proposal ("Atendimentos") API the assistant BFF drives. Tier `service`, behind the two-hop door.

Order of refusals: token 401 -> assertion 401 -> scope/issuer 403 -> inactive user 403 -> not visible 404 -> unknown command 404 -> module off 403 ->
role 403 -> idempotency -> body 422 -> version 409 -> state 409. Off by default: no configuration row means every command is 403 `modulo_desligado`.
"""
from __future__ import annotations

import json
import uuid
from typing import Any, Optional

from fastapi import Depends, Path, Query, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from noctusai_lib.api.access_tiers import access_tier, make_router

from .deps import ESCREVER, LER, get_documentos, get_servico, get_vendedores, guarda_hop1
from .documentos import DocumentoLeadServico
from .domain import Caller
from .errors import invalido, lista_422
from .service import PreVendaServico, Resultado, chave_efetiva, corpo_hash
from .vendedores import VendedoresDoLead

router = make_router(tier="service", guard=guarda_hop1, prefix="/api/assistant/pre-venda", tags=["assistant-pre-venda"])


def _chave(request: Request, caller: Caller) -> str:
    raw = request.headers.get("Idempotency-Key")
    try:
        return chave_efetiva(caller.org_id, caller.user_id, str(uuid.UUID(str(raw))))
    except (ValueError, TypeError):
        raise invalido("idempotency_key_obrigatoria") from None


async def _corpo(request: Request) -> dict[str, Any]:
    raw = await request.body()
    if not raw.strip():
        return {}
    try:
        corpo = json.loads(raw)
    except ValueError:
        raise lista_422([{"loc": ["body"], "msg": "JSON inválido", "type": "json_invalid"}]) from None
    if not isinstance(corpo, dict):
        raise lista_422([{"loc": ["body"], "msg": "Esperado um objeto JSON", "type": "dict_type"}])
    return corpo


def _resp(res: Resultado) -> JSONResponse:
    return JSONResponse({"data": res.data}, status_code=res.status, headers={"Idempotent-Replayed": "true"} if res.replayed else None)


@router.get("/eu")
@access_tier("service")
async def get_eu(caller: Caller = Depends(LER), svc: PreVendaServico = Depends(get_servico)) -> dict[str, Any]:
    return {"data": await run_in_threadpool(svc.eu, caller)}


@router.get("/configuracao")
@access_tier("service")
async def get_configuracao(caller: Caller = Depends(LER), svc: PreVendaServico = Depends(get_servico)) -> dict[str, Any]:
    return {"data": await run_in_threadpool(svc.ler_configuracao, caller)}


@router.put("/configuracao")
@access_tier("service")
async def put_configuracao(request: Request, caller: Caller = Depends(ESCREVER), svc: PreVendaServico = Depends(get_servico)) -> JSONResponse:
    chave, corpo = _chave(request, caller), await _corpo(request)
    return _resp(await run_in_threadpool(svc.publicar_configuracao, caller, corpo, chave, corpo_hash("PUT", request.url.path, corpo, caller.user_id)))


@router.get("/equipe")
@access_tier("service")
async def get_equipe(caller: Caller = Depends(LER), svc: PreVendaServico = Depends(get_servico)) -> dict[str, Any]:
    itens = await run_in_threadpool(svc.equipe, caller)
    return {"data": itens, "total": len(itens)}


@router.put("/equipe/{user_id}")
@access_tier("service")
async def put_equipe(user_id: str, request: Request, caller: Caller = Depends(ESCREVER), svc: PreVendaServico = Depends(get_servico)) -> JSONResponse:
    chave, corpo = _chave(request, caller), await _corpo(request)
    return _resp(await run_in_threadpool(svc.definir_papeis, caller, user_id, corpo, chave, corpo_hash("PUT", request.url.path, corpo, caller.user_id)))


@router.get("/corretores")
@access_tier("service")
async def get_corretores(caller: Caller = Depends(LER), svc: PreVendaServico = Depends(get_servico)) -> dict[str, Any]:
    itens = await run_in_threadpool(svc.corretores, caller)
    return {"data": itens, "total": len(itens)}


@router.get("/origens")
@access_tier("service")
async def get_origens(caller: Caller = Depends(LER), svc: PreVendaServico = Depends(get_servico)) -> dict[str, Any]:
    itens = await run_in_threadpool(svc.origens, caller)
    return {"data": itens, "total": len(itens)}


@router.post("/leads")
@access_tier("service")
async def post_lead(request: Request, caller: Caller = Depends(ESCREVER), svc: PreVendaServico = Depends(get_servico)) -> JSONResponse:
    chave, corpo = _chave(request, caller), await _corpo(request)
    return _resp(await run_in_threadpool(svc.criar_lead, caller, corpo, chave, corpo_hash("POST", request.url.path, corpo, caller.user_id)))


@router.get("/imoveis/{codigo}")
@access_tier("service")
async def get_imovel(codigo: str = Path(max_length=40, pattern=r"^[A-Za-z0-9._\-]+$"), caller: Caller = Depends(LER), svc: PreVendaServico = Depends(get_servico)) -> dict[str, Any]:
    return {"data": await run_in_threadpool(svc.imovel_ficha, caller, codigo)}


@router.get("/numeros")
@access_tier("service")
async def get_numeros(caller: Caller = Depends(LER), svc: PreVendaServico = Depends(get_servico)) -> dict[str, Any]:
    return {"data": await run_in_threadpool(svc.numeros, caller)}


@router.get("/documentos/responsabilidades")
@access_tier("service")
async def get_responsabilidades(caller: Caller = Depends(LER), docs: DocumentoLeadServico = Depends(get_documentos)) -> dict[str, Any]:
    """Staff only: per lead stage x document, files that were the broker's job vs the office's; per broker, should-have-collected vs handed-over."""
    return {"data": await run_in_threadpool(docs.responsabilidades, caller)}


@router.get("")
@router.get("/")
@access_tier("service")
async def get_lista(aba: str = Query("tarefas", max_length=20), q: Optional[str] = Query(None, max_length=200), situacao: Optional[str] = Query(None, max_length=40),
                    corretor: Optional[str] = Query(None, max_length=40), limit: int = Query(30, ge=1, le=100), cursor: Optional[str] = Query(None, max_length=200),
                    caller: Caller = Depends(LER), svc: PreVendaServico = Depends(get_servico)) -> dict[str, Any]:
    return await run_in_threadpool(lambda: svc.lista(caller, aba=aba, q=q, situacao=situacao, corretor=corretor, limite=limit, cursor=cursor))


@router.get("/{caso_id}")
@access_tier("service")
async def get_caso(caso_id: str, caller: Caller = Depends(LER), svc: PreVendaServico = Depends(get_servico)) -> dict[str, Any]:
    return {"data": await run_in_threadpool(svc.ler, caller, caso_id)}


@router.post("/{caso_id}/comandos/{comando}")
@access_tier("service")
async def post_comando(caso_id: str, comando: str, request: Request, caller: Caller = Depends(ESCREVER), svc: PreVendaServico = Depends(get_servico)) -> JSONResponse:
    chave, corpo = _chave(request, caller), await _corpo(request)
    return _resp(await run_in_threadpool(svc.comando, caller, caso_id, comando, corpo, chave, corpo_hash("POST", request.url.path, corpo, caller.user_id)))


# --------------------------------------------------------------------------- documents of a lead (stage map 2026-12-11)


@router.get("/{caso_id}/documentos")
@access_tier("service")
async def get_documentos_lead(caso_id: str, caller: Caller = Depends(LER), docs: DocumentoLeadServico = Depends(get_documentos)) -> dict[str, Any]:
    return {"data": await run_in_threadpool(docs.ler, caller, caso_id)}


@router.post("/{caso_id}/documentos/uploads")
@access_tier("service")
async def post_documento_upload(caso_id: str, request: Request, caller: Caller = Depends(ESCREVER),
                                docs: DocumentoLeadServico = Depends(get_documentos)) -> JSONResponse:
    chave, corpo = _chave(request, caller), await _corpo(request)
    return _resp(await run_in_threadpool(docs.iniciar, caller, caso_id, corpo, chave, corpo_hash("POST", request.url.path, corpo, caller.user_id)))


@router.put("/{caso_id}/documentos/{doc}/conteudo")
@access_tier("service")
async def put_documento_conteudo(caso_id: str, doc: str, request: Request, caller: Caller = Depends(ESCREVER),
                                 docs: DocumentoLeadServico = Depends(get_documentos)) -> dict[str, Any]:
    dados = await request.body()
    return {"data": await run_in_threadpool(docs.conteudo, caller, caso_id, doc, dados, request.headers.get("content-type"))}


@router.post("/{caso_id}/documentos/{doc}/confirmar")
@access_tier("service")
async def post_documento_confirmar(caso_id: str, doc: str, request: Request, caller: Caller = Depends(ESCREVER),
                                   docs: DocumentoLeadServico = Depends(get_documentos)) -> dict[str, Any]:
    chave = _chave(request, caller)
    return {"data": await run_in_threadpool(docs.confirmar, caller, caso_id, doc, chave)}


@router.post("/{caso_id}/documentos/{doc}/acesso")
@access_tier("service")
async def post_documento_acesso(caso_id: str, doc: str, caller: Caller = Depends(ESCREVER),
                                docs: DocumentoLeadServico = Depends(get_documentos)) -> dict[str, Any]:
    return {"data": await run_in_threadpool(docs.acesso, caller, caso_id, doc)}


# --------------------------------------------------------------------------- the sellers of a lead's imóvel (owner 2026-12-21)


@router.get("/{caso_id}/vendedores")
@access_tier("service")
async def get_vendedores_lead(caso_id: str, caller: Caller = Depends(LER), vend: VendedoresDoLead = Depends(get_vendedores)) -> dict[str, Any]:
    return {"data": await run_in_threadpool(vend.ler, caller, caso_id)}


@router.post("/{caso_id}/vendedores")
@access_tier("service")
async def post_vendedor(caso_id: str, request: Request, caller: Caller = Depends(ESCREVER), vend: VendedoresDoLead = Depends(get_vendedores)) -> JSONResponse:
    chave, corpo = _chave(request, caller), await _corpo(request)
    return _resp(await run_in_threadpool(vend.registrar, caller, caso_id, corpo, chave, corpo_hash("POST", request.url.path, corpo, caller.user_id)))


@router.post("/{caso_id}/vendedores/importar")
@access_tier("service")
async def post_vendedores_importar(caso_id: str, request: Request, caller: Caller = Depends(ESCREVER),
                                   vend: VendedoresDoLead = Depends(get_vendedores)) -> dict[str, Any]:
    _chave(request, caller)
    return {"data": await vend.importar(caller, caso_id)}


@router.put("/{caso_id}/vendedores/{vendedor_id}")
@access_tier("service")
async def put_vendedor(caso_id: str, vendedor_id: uuid.UUID, request: Request, caller: Caller = Depends(ESCREVER),
                       vend: VendedoresDoLead = Depends(get_vendedores)) -> JSONResponse:
    chave, corpo = _chave(request, caller), await _corpo(request)
    return _resp(await run_in_threadpool(vend.editar, caller, caso_id, vendedor_id, corpo, chave, corpo_hash("PUT", request.url.path, corpo, caller.user_id)))


@router.post("/{caso_id}/vendedores/{vendedor_id}/desvincular")
@access_tier("service")
async def post_vendedor_desvincular(caso_id: str, vendedor_id: uuid.UUID, request: Request, caller: Caller = Depends(ESCREVER),
                                    vend: VendedoresDoLead = Depends(get_vendedores)) -> JSONResponse:
    chave = _chave(request, caller)
    return _resp(await run_in_threadpool(vend.desvincular, caller, caso_id, vendedor_id, chave, corpo_hash("POST", request.url.path, {}, caller.user_id)))
