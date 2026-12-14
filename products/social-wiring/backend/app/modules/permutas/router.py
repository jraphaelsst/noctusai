"""HTTP surface for property-swap matching.

Auth pattern: `Depends(get_current_user_org)` returning
`(user, token, raw_org_id)`, then `get_user_client(token)` inside the body —
the seed's `Depends(get_user_client)` shape does not chain because its
positional `token` argument becomes a required query parameter. See
`KB § PATTERNS/backend.md § Auth — canonical pattern`.

🔴 ROUTE ORDER: `/matches`, `/gerar` and `/motivos-rejeicao` are declared BEFORE `/{ativo_id}`.
FastAPI resolves in registration order, so a literal second segment must
precede the dynamic one or `/api/permutas/matches` binds to `/{ativo_id}` and
422s on "matches" not being a UUID — the same hazard `main.py` documents at the
MODULES level for `clientes_router`.
"""
from __future__ import annotations

import asyncio
import logging
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from noctusai_lib.api.integration_errors import integration_error
from noctusai_lib.integrations.llm.exceptions import LLMNotConfigured
from noctusai_lib.integrations.prompt_registry.types import RegistroIAIndisponivel

from app.dependencies import (
    coerce_org_uuid,
    get_current_user_org,
    get_scoped_admin_client,
    get_user_client,
    require_org_admin_or_platform_service,
)
from app.modules.permutas import criterios
from app.modules.permutas import embeddings as emb
from app.modules.permutas import service as svc
from app.modules.permutas.vista_sync import sincronizar_vista
from app.modules.permutas.schemas import (
    AtivoCreateBody,
    AtivoPatchBody,
    CriteriosExtrairBody,
    EmbutirBody,
    EtapaPatchBody,
    GerarMatchesBody,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/permutas", tags=["permutas"])


def _parts(auth: tuple):
    user, token, raw_org = auth
    return user, get_user_client(token), coerce_org_uuid(raw_org)


# ── Matches (literal paths first — see the module header) ───────────────────


@router.get("/matches")
def list_matches_route(
    etapa: Optional[str] = Query(default=None),
    ativo_id: Optional[UUID] = Query(default=None),
    score_minimo: Optional[float] = Query(default=None, ge=0, le=100),
    auth: tuple = Depends(get_current_user_org),
) -> dict:
    _user, client, org_id = _parts(auth)
    return svc.listar_matches(
        client, org_id, etapa=etapa, ativo_id=ativo_id, score_minimo=score_minimo
    )


@router.patch("/matches/{match_id}")
def patch_match_route(
    match_id: UUID,
    body: EtapaPatchBody,
    auth: tuple = Depends(get_current_user_org),
) -> dict:
    user, client, org_id = _parts(auth)
    return svc.atualizar_etapa(
        client,
        org_id,
        match_id,
        etapa=body.etapa,
        observacoes=body.observacoes,
        motivo_rejeicao=body.motivo_rejeicao,
        motivo_rejeicao_detalhe=body.motivo_rejeicao_detalhe,
        motivo_lado=body.motivo_lado,
        user_id=getattr(user, "id", None),
    )


@router.get("/motivos-rejeicao")
def motivos_rejeicao_route(auth: tuple = Depends(get_current_user_org)) -> dict:
    """The closed rejection vocabulary the funnel's reject dialog offers."""
    return {"items": [dict(m) for m in svc.MOTIVOS_REJEICAO]}


@router.post("/gerar")
async def gerar_route(
    body: GerarMatchesBody,
    auth: tuple = Depends(get_current_user_org),
) -> dict:
    _user, client, org_id = _parts(auth)
    kwargs = {"ativo_id": body.ativo_id}
    if body.score_minimo is not None:
        kwargs["score_minimo"] = body.score_minimo
    # A full run first brings the registry in step with Vista, so "Gerar" never scores a stale registry.
    # The Supabase client is blocking, so the sync parts run off the event loop; the provider calls are async.
    sincronizacao = None if body.ativo_id else await asyncio.to_thread(sincronizar_vista, client, org_id)
    # Then the owners' free text is read -- ONLY rows whose text (or the reader) changed (fingerprint); a
    # missing key is reported in `criterios.erro`, never blocks the scan.
    leitura = await criterios.extrair_antes_de_gerar(client, org_id, ativo_id=body.ativo_id)
    # Pending vectors are embedded before scoring so the semantic layer is current. A provider failure does
    # not stop matching — it is returned in `vetores` (disponivel=False + motivo) for the page to show.
    vetores = None if body.ativo_id else await emb.embutir_pendentes(client, org_id)
    resultado = await asyncio.to_thread(lambda: svc.gerar_matches(client, org_id, **kwargs))
    return {**resultado, "sincronizacao_vista": sincronizacao, "criterios": leitura, "vetores": vetores}


@router.post("/criterios/extrair")
async def extrair_criterios_route(
    body: CriteriosExtrairBody,
    org_id: UUID = Depends(require_org_admin_or_platform_service),
) -> dict:
    """Read the owners' free text into structured criteria. Admin tier (org admin or the platform service key).

    `dry_run=true` returns the readings without applying them (review ~20 before the first real run). Rows whose
    text did not change cost nothing: the response says `extraidos` (paid calls) vs `reaproveitados`.
    """
    client = get_scoped_admin_client("social_wiring")
    try:
        return await criterios.extrair_criterios(
            client, org_id, ativo_ids=body.ativo_ids, forcar=body.forcar,
            dry_run=body.dry_run, limite=body.limite,
        )
    except LLMNotConfigured as exc:
        # Fixed text + stable code: the exception's own text stays in the server log.
        logger.warning("permutas.criterios: chave de IA ausente org=%s (%s)", org_id, type(exc).__name__)
        raise HTTPException(
            status_code=422,
            detail={"detail": "Chave de IA não configurada. Configure a chave em Configurações → Chaves de API.",
                    "code": "llm_not_configured"},
        ) from exc
    except RegistroIAIndisponivel as exc:
        raise integration_error("service_unavailable", exc=exc, op="permutas.criterios") from exc


@router.post("/embeddings")
async def embutir_route(
    body: EmbutirBody,
    auth: tuple = Depends(get_current_user_org),
) -> dict:
    """Generate both vectors for the org's ativos.

    Async because the provider call is; everything else in this router is
    sync, which is correct — the Supabase client is blocking and marking those
    handlers async would only move the block onto the event loop.
    """
    _user, client, org_id = _parts(auth)
    try:
        return await emb.embutir_ativos(
            client,
            org_id,
            apenas_pendentes=body.apenas_pendentes,
            ativo_ids=body.ativo_ids,
        )
    except LLMNotConfigured as exc:
        # 🔴 THE TWO FAILURES THE OPERATOR CAUSES, AND THEY ARE NOT 500s.
        # Picking Gemini in Configurações before saving a Gemini key is
        # reachable in one click: `_resolve_provider_choice` validates the
        # OPTION, never that a key exists behind it. `api_keys_store
        # .resolve_api_key` states in its own docstring that raising this is
        # the store's job and answering it is the CALLER's — the mailing
        # siblings honour that; this route did not, so the one mistake an
        # operator can actually make came back as an opaque server error.
        raise HTTPException(
            status_code=422,
            detail=(
                f"{exc} Configure a chave em Configurações → Chaves de API, ou "
                f"troque o provedor dos vetores semânticos."
            ),
        ) from exc
    except ValueError as exc:
        # The width guard in `_conferir_dimensoes` and the unmapped-provider
        # guard. Both already carry an operator-readable message naming the
        # provider, the width and what to do — passed through verbatim rather
        # than replaced with a generic one.
        raise HTTPException(status_code=422, detail=str(exc)) from exc


# ── Registry ────────────────────────────────────────────────────────────────


@router.get("")
def list_ativos_route(
    natureza: Optional[str] = Query(default=None),
    corretor_id: Optional[UUID] = Query(default=None),
    incluir_inativos: bool = Query(default=False),
    auth: tuple = Depends(get_current_user_org),
) -> dict:
    _user, client, org_id = _parts(auth)
    return svc.listar_ativos(
        client,
        org_id,
        natureza=natureza,
        corretor_id=corretor_id,
        incluir_inativos=incluir_inativos,
    )


@router.post("", status_code=201)
def create_ativo_route(
    body: AtivoCreateBody,
    auth: tuple = Depends(get_current_user_org),
) -> dict:
    user, client, org_id = _parts(auth)
    return svc.criar_ativo(
        client,
        org_id,
        dados=_dump(body),
        user_id=getattr(user, "id", None),
    )


@router.get("/{ativo_id}")
def get_ativo_route(
    ativo_id: UUID,
    auth: tuple = Depends(get_current_user_org),
) -> dict:
    _user, client, org_id = _parts(auth)
    return svc.obter_ativo(client, org_id, ativo_id)


@router.patch("/{ativo_id}")
def patch_ativo_route(
    ativo_id: UUID,
    body: AtivoPatchBody,
    auth: tuple = Depends(get_current_user_org),
) -> dict:
    user, client, org_id = _parts(auth)
    return svc.atualizar_ativo(
        client,
        org_id,
        ativo_id,
        dados=_dump(body),
        user_id=getattr(user, "id", None),
    )


@router.delete("/{ativo_id}", status_code=204)
def delete_ativo_route(
    ativo_id: UUID,
    auth: tuple = Depends(get_current_user_org),
):
    # No return annotation: FastAPI reads `-> None` as a declared response
    # model and refuses it against 204, which must not carry a body.
    _user, client, org_id = _parts(auth)
    svc.remover_ativo(client, org_id, ativo_id)


def _dump(body) -> dict:
    """`exclude_unset` dict, with nested interests flattened to plain dicts.

    `exclude_unset` is what makes a PATCH a PATCH: an omitted field is left
    alone, an explicit null clears it. The nested models need the same
    treatment or the service receives `InteresseBody` instances and its
    `k in item` membership tests silently match nothing.
    """
    dados = body.model_dump(mode="json", exclude_unset=True)
    if dados.get("interesses") is not None:
        dados["interesses"] = [
            i if isinstance(i, dict) else i.model_dump(mode="json", exclude_unset=True)
            for i in dados["interesses"]
        ]
    # UUIDs go back out over PostgREST as JSON.
    if dados.get("corretor_id") is not None:
        dados["corretor_id"] = str(dados["corretor_id"])
    return dados


__all__ = ["router"]
