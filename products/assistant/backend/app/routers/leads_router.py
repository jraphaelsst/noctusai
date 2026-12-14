"""Leads table + Relatórios BFF (tier `org`): the browser's ONLY door to the leads spreadsheet that became a database.

``/api/leads/{path}`` -> SW ``/api/assistant/leads/{path}`` (`products/social-wiring/projects/leads-relatorios-CONTRACT.md`). Same two-hop door as
`pre_venda_router.py`: the user is authenticated first (Supabase JWT, strict 401), then SW is called with the platform token + a signed assertion that
carries the user and the org, never a role: SW decides who is of the team (403) and who is the owner (report config, canais, atendentes). SW's status
and ``{detail, code, campo}`` body pass through verbatim; SW's own 401 means the BFF credentials are wrong, so it becomes a 503. One browser request
costs ONE SW call. Closed list of (method, path): what the screens do not use (lead delete, reconciliation, import) is a 404 here.

The export is the one answer that is a file: its bytes, type and name are handed over as they came.
"""
from __future__ import annotations

import re
from typing import Any

from fastapi import Depends, HTTPException, Request
from fastapi.responses import JSONResponse, Response

from noctusai_lib.api.access_tiers import make_router

from app.dependencies import get_current_user_org
from app.processos.client import SW_LEADS_BASE_PATH, SwCall, SwClient, get_sw_client

router = make_router(tier="org", guard=get_current_user_org, prefix="/api/leads", tags=["Leads (planilha e relatórios)"])

_UUID = r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
_CADASTRO = "(?:canais|atendentes)"
_EXPORTAR = re.compile(f"^relatorios/{_UUID}/exportar$")
_ALLOWED: dict[str, re.Pattern[str]] = {
    metodo: re.compile(f"^(?:{'|'.join(caminhos)})$")
    for metodo, caminhos in {
        "GET": ("", "opcoes", "relatorios", "relatorios/configuracao", f"relatorios/{_UUID}", f"relatorios/{_UUID}/exportar", _CADASTRO),
        "POST": ("", "relatorios", _CADASTRO, f"{_CADASTRO}/apelidos"),
        "PUT": ("relatorios/configuracao",),
        "PATCH": (_UUID, f"{_CADASTRO}/{_UUID}"),
        "DELETE": (f"{_CADASTRO}/apelidos/{_UUID}",),
    }.items()
}
_MAX_BODY = 100_000


@router.api_route("/{path:path}", methods=sorted(_ALLOWED))
async def proxy(request: Request, path: str, auth: Any = Depends(get_current_user_org), sw: SwClient = Depends(get_sw_client)) -> Response:
    path = path.strip("/")
    if not _ALLOWED[request.method].match(path):
        raise HTTPException(status_code=404, detail={"detail": "Não encontrado.", "code": "rota_desconhecida"})
    grande = HTTPException(status_code=413, detail={"detail": "Conteúdo grande demais.", "code": "conteudo_grande"})
    declared = request.headers.get("content-length", "")
    if declared.isdigit() and int(declared) > _MAX_BODY:  # refuse before reading it into memory
        raise grande
    body = await request.body()
    if len(body) > _MAX_BODY:
        raise grande
    user, org_id = auth[0], auth[2]
    resp = await sw.call(SwCall(
        user_id=str(getattr(user, "id", "")), org_id=str(org_id), method=request.method, path=path, query=request.url.query, body=body,
        base=SW_LEADS_BASE_PATH, arquivo=bool(_EXPORTAR.match(path)),
    ))
    if resp.status == 401:
        raise HTTPException(status_code=503, detail={
            "detail": "Não foi possível falar com o serviço de leads. Avise o suporte.", "code": "bff_credencial_invalida"})
    if resp.content is not None:
        return Response(status_code=resp.status, content=resp.content, media_type=resp.media_type, headers=resp.headers)
    return JSONResponse(status_code=resp.status, content=resp.body if resp.body is not None else {}, headers=resp.headers)
