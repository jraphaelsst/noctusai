"""Atendimentos (pre-venda) BFF (tier `org`): the browser's ONLY door to the social-wiring `pre_venda` aggregate.

``/api/pre-venda/{path}`` -> SW ``/api/assistant/pre-venda/{path}`` (`products/social-wiring/projects/pre-venda-CONTRACT.md`). Same two-hop door as
the processos BFF: the user is authenticated first (Supabase JWT, strict 401 before anything else), then SW is called with hop 1 (the platform ``noc_``
token, server-side only) + hop 2 (a <=60 s Ed25519 assertion bound to this one request, carrying the user id + org, never a role: SW resolves the role
itself). SW's status and ``{detail, code}`` body pass through verbatim (a 404 for a member without a role, a 403 ``papel_insuficiente``, ...).
The path is allow-listed segment by segment so the proxy cannot be steered to another SW route; SW's own 401 means the BFF credentials are wrong, so it
is re-mapped to a 503 (a server misconfiguration must not log the user out). One browser request costs exactly ONE SW call (no fan-out here).
"""
from __future__ import annotations

import re
from typing import Any

from fastapi import Depends, HTTPException, Request
from fastapi.responses import JSONResponse

from noctusai_lib.api.access_tiers import make_router

from app.dependencies import get_current_user_org
from app.processos.client import SW_PRE_VENDA_BASE_PATH, SwCall, SwClient, get_sw_client

router = make_router(tier="org", guard=get_current_user_org, prefix="/api/pre-venda", tags=["Atendimentos"])

_UUID = r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
_WORD = r"[a-z][a-z0-9_]{0,63}"
# Closed grammar of every SW route (contract § 4, relative to the base path). Anything else is a 404 here.
_ALLOWED = re.compile(
    "^(?:"
    r"eu|configuracao|equipe|corretores|numeros|origens|leads"
    f"|equipe/{_UUID}"
    r"|imoveis/[A-Za-z0-9._\-]{1,40}"
    f"|{_UUID}"
    f"|{_UUID}/comandos/{_WORD}"
    r"|documentos/responsabilidades"
    f"|{_UUID}/documentos|{_UUID}/documentos/uploads"
    f"|{_UUID}/documentos/{_UUID}/(?:conteudo|confirmar|acesso)"
    f"|{_UUID}/vendedores|{_UUID}/vendedores/importar"
    f"|{_UUID}/vendedores/{_UUID}|{_UUID}/vendedores/{_UUID}/desvincular"
    ")$"
)
_MAX_BODY = 100_000  # a note or a next step is at most a few hundred characters; bigger than this is not this API
_UPLOAD = re.compile(f"^{_UUID}/documentos/{_UUID}/conteudo$")   # the ONLY route that carries file bytes (a lead's document, <= 50 MB)
_MAX_UPLOAD = 50 * 1024 * 1024
_METHODS = ["GET", "POST", "PUT"]


@router.api_route("/{path:path}", methods=_METHODS)
async def proxy(request: Request, path: str, auth: Any = Depends(get_current_user_org), sw: SwClient = Depends(get_sw_client)) -> JSONResponse:
    path = path.strip("/")
    if path and not _ALLOWED.match(path):
        raise HTTPException(status_code=404, detail={"detail": "Não encontrado.", "code": "rota_desconhecida"})
    upload = bool(_UPLOAD.match(path))
    limite = _MAX_UPLOAD if upload else _MAX_BODY
    declared = request.headers.get("content-length", "")
    if declared.isdigit() and int(declared) > limite:  # refuse before reading it into memory
        raise HTTPException(status_code=413, detail={"detail": "Conteúdo grande demais.", "code": "conteudo_grande"})
    body = await request.body()
    if len(body) > limite:
        raise HTTPException(status_code=413, detail={"detail": "Conteúdo grande demais.", "code": "conteudo_grande"})
    user, org_id = auth[0], auth[2]
    resp = await sw.call(SwCall(
        user_id=str(getattr(user, "id", "")),
        org_id=str(org_id),
        method=request.method,
        path=path,
        query=request.url.query,
        body=body,
        idempotency_key=request.headers.get("idempotency-key"),
        base=SW_PRE_VENDA_BASE_PATH,
        content_type=request.headers.get("content-type") if upload else None,
    ))
    if resp.status == 401:
        raise HTTPException(status_code=503, detail={
            "detail": "Não foi possível falar com o serviço de atendimentos. Avise o suporte.", "code": "bff_credencial_invalida"})
    payload = resp.body if resp.body is not None else {}
    return JSONResponse(status_code=resp.status, content=payload, headers=resp.headers)
