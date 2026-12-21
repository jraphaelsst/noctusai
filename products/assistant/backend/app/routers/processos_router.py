"""Processos de venda BFF (tier `org`): the browser's ONLY door to the social-wiring `processo_venda` aggregate.

``/api/processos/{path}`` -> SW ``/api/assistant/processos/{path}`` (contract rev5). Per request the BFF
  * authenticates the user (Supabase JWT, strict 401 before anything else),
  * calls SW with hop 1 (the platform ``noc_`` token, server-side only) + hop 2 (a <=60 s Ed25519 assertion bound to this
    one request, carrying the user id + org -- never a role: SW resolves role/participation itself),
  * forwards the user's own JWT ONLY on AAL2-gated commands (``pasta/exportar``; contract approval no longer asks for it), where SW verifies it,
  * renames SW's 403 `aal2_obrigatorio` to the seed's `mfa_required` (the api client then runs the MFA dialog and retries),
  * passes SW's status + ``{detail, code}`` body through verbatim (the front branches on ``code``; a 403 ``org_sem_processos`` -- a valid
    assertion for an org the SW token does not serve -- reaches the browser as is, never as a 503),
The path is allow-listed segment by segment (uuid / numbers / lower-snake words) so the proxy cannot be steered to another
SW route; Triagem is not in this module and has no prefix here. SW's own 401 means the BFF credentials are wrong, so it is
re-mapped to a 503 (the platform shows gateway 502s as 503) (a server misconfiguration must not log the user out).
"""
from __future__ import annotations

import re
from typing import Any

from fastapi import Depends, HTTPException, Request
from fastapi.responses import JSONResponse

from noctusai_lib.api.access_tiers import make_router

from app.dependencies import get_current_user_org
from app.processos.client import SwCall, SwClient, get_sw_client

router = make_router(tier="org", guard=get_current_user_org, prefix="/api/processos", tags=["Processos de venda"])

_UUID = r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
_WORD = r"[a-z][a-z0-9_]{0,63}"
# Closed grammar of every route in contract § 5 (relative to the base path). Anything else is a 404 here.
_ALLOWED = re.compile(
    "^(?:"
    r"catalogo|eu|metricas|imoveis|imoveis/manuais|parceiras|equipe|configuracao|avisos/preferencias|avisos/resumo-diario|financeiro/aliquota"
    f"|{_UUID}"
    f"|{_UUID}/(?:status|historico|comentarios|visto|financeiro|financeiro/historico|propostas|participantes|minuta|documentos|atendimentos|documentos-do-atendimento|pasta/exportar)"
    f"|{_UUID}/propostas/\\d{{1,4}}"
    f"|{_UUID}/comandos/{_WORD}"
    f"|{_UUID}/minuta/(?:versoes|apontamentos|comparar|prontidao|gerar)"
    f"|{_UUID}/minuta/versoes/\\d{{1,4}}(?:/pdf)?"
    f"|{_UUID}/minuta/comandos/{_WORD}"
    f"|{_UUID}/documentos/(?:uploads|marcas|coleta)"
    f"|{_UUID}/documentos/{_UUID}/conteudo"
    f"|{_UUID}/documentos/{_UUID}(?:/(?:confirmar|acesso|vincular))?"
    f"|{_UUID}/documentos/{_UUID}/extracao"
    f"|{_UUID}/partes/dados"
    f"|{_UUID}/partes/leads(?:/busca|/cadastro|/certidoes-soltas)?"
    f"|{_UUID}/partes/leads/certidoes-soltas/{_UUID}/vincular"
    f"|{_UUID}/partes/envolvidos"
    f"|{_UUID}/partes/empresas/(?:busca|cadastro)"
    f"|{_UUID}/documentos-dos-leads"
    f"|{_UUID}/documentos-dos-leads/(?:cliente|certidao|imovel)/{_UUID}/acesso"
    f"|{_UUID}/partes/(?:comprador|vendedor)/dados"
    f"|{_UUID}/pasta/{_UUID}(?:/acesso)?"
    ")$"
)
# AAL2 step-up (contract § 2.4): the user's JWT travels to SW only for these.
_AAL2 = re.compile(f"^{_UUID}/pasta/exportar$")
_MAX_BODY = 1_000_000  # minuta clauses can be long (200 000 chars each); bigger than that is not this API
# The ONE route that carries raw bytes: the file of a document (contract § 5.9: <= 50 MB, SW enforces the mime allow-list + size).
_UPLOAD = re.compile(f"^{_UUID}/documentos/{_UUID}/conteudo$")
_MAX_UPLOAD = 50 * 1024 * 1024
_METHODS = ["GET", "POST", "PUT", "DELETE"]


def _bearer(request: Request) -> str | None:
    value = request.headers.get("authorization", "")
    return value[7:] if value.lower().startswith("bearer ") else None


@router.api_route("/{path:path}", methods=_METHODS)
async def proxy(request: Request, path: str, auth: Any = Depends(get_current_user_org),
                sw: SwClient = Depends(get_sw_client)) -> JSONResponse:
    path = path.strip("/")
    if path and not _ALLOWED.match(path):
        raise HTTPException(status_code=404, detail={"detail": "Não encontrado.", "code": "rota_desconhecida"})
    upload = bool(_UPLOAD.match(path))
    limite = _MAX_UPLOAD if upload else _MAX_BODY
    declared = request.headers.get("content-length", "")
    if declared.isdigit() and int(declared) > limite:  # refuse before reading it into memory
        raise HTTPException(status_code=413, detail={"detail": "Arquivo grande demais.", "code": "arquivo_grande"})
    body = await request.body()
    if len(body) > limite:
        raise HTTPException(status_code=413, detail={"detail": "Arquivo grande demais.", "code": "arquivo_grande"})
    user, token, org_id = auth[0], auth[1], auth[2]
    aal2 = bool(_AAL2.match(path))
    resp = await sw.call(SwCall(
        user_id=str(getattr(user, "id", "")),
        org_id=str(org_id),
        method=request.method,
        path=path,
        query=request.url.query,
        body=body,
        idempotency_key=request.headers.get("idempotency-key"),
        user_jwt=(token if isinstance(token, str) and token else _bearer(request)) if aal2 else None,
        aal=2 if aal2 else 1,
        content_type=request.headers.get("content-type") if upload else None,
    ))
    if resp.status == 401:
        raise HTTPException(status_code=503, detail={
            "detail": "Não foi possível falar com o serviço de processos. Avise o suporte.", "code": "bff_credencial_invalida"})
    body = resp.body if resp.body is not None else {}
    if resp.status == 403 and isinstance(body, dict) and body.get("code") == "aal2_obrigatorio":
        # The seed api client already runs the MFA dialog on `403 {code: "mfa_required"}` and retries with the fresh aal2
        # token: SW's own code is renamed so the browser needs no second step-up mechanism.
        body = {**body, "code": "mfa_required", "step_up": True}
    return JSONResponse(status_code=resp.status, content=body, headers=resp.headers)
