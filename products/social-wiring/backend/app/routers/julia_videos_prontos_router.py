"""Julia "Vídeos Prontos" -- the submissions of the editor's WhatsApp group (project julia-videos-prontos-youtube, S2).

  GET  /api/julia/videos-prontos              org member   newest first (`?limite=`, 1..200, default 50)
  GET  /api/julia/videos-prontos/config       org member   the on/off switch + group + privacy (or `configurado:false`),
                                                           the org's lines and their stored WhatsApp groups
  PUT  /api/julia/videos-prontos/config       org admin    {connection_id, chat_id, privacy_status, ativo} upsert
                                                           (403 member; 422 conexao_invalida | grupo_invalido)
  POST /api/julia/videos-prontos/{id}/retry   org member   retry the FAILED videos of a `parcial` / `falhou`
                                                           submission now (404 nao_encontrada, 409 nao_retentavel)
  POST /api/julia/videos-prontos/{id}/corrigir org admin   undo a submission that published ANOTHER property's videos:
                                                           delete them from YouTube (private + `motivo:escopo` when
                                                           the channel grant cannot delete), restore the property
                                                           field, status `corrigida`; with `recuperar` also
                                                           release the sender's `incompleto` submissions of the
                                                           same burst (`liberadas`) and re-read the group
                                                           (404 nao_encontrada, 409 nao_corrigivel)
  POST /api/julia/videos-prontos/recuperar-grupo org admin read the group's last 50 messages back (after a line
                                                           outage) -> {lidas, novas, ignoradas, ja_vistas}

Envelope `{"data": ...}` (errors: `AppException` -> `{"error": {...}}`). The org is the session's selected org (auth
tuple), never a parameter; a submission of another org is a 404.
"""
# No `from __future__ import annotations`: FastAPI resolves the parameters from the real annotations.
from typing import Any, Literal
from uuid import UUID

from fastapi import Depends, Query, Request
from pydantic import Field

from noctusai_lib.api import StrictHttpModel
from noctusai_lib.api.access_tiers import make_router
from noctusai_lib.api.auth.session import require_org_admin_for
from noctusai_lib.primitives.exceptions import AppException

from app.dependencies import coerce_org_uuid, get_core_client, get_current_user_org
from app.routers.whatsapp_connections_router import get_connection_store
from app.services import julia_videos_prontos_config_service as cfg_svc
from app.services import julia_videos_prontos_service as svc

router = make_router(tier="org", guard=get_current_user_org, prefix="/api/julia/videos-prontos",
                     tags=["julia-videos-prontos"])


def get_videos_prontos_service() -> svc.JuliaVideosProntosService:
    """DI seam: the production service (tests override)."""
    return svc.build_service()


def get_videos_prontos_config_service(store: Any = Depends(get_connection_store)) -> cfg_svc.VideosProntosConfigService:
    """DI seam: the config service over the org's connection store (tests override)."""
    return cfg_svc.build_config_service(connection_store=store)


def get_videos_prontos_core() -> Any:
    """DI seam: the core client (the org-admin check)."""
    return get_core_client()


class ConfigIn(StrictHttpModel):
    connection_id: UUID
    chat_id: str = Field(min_length=6, max_length=120)
    privacy_status: Literal["public", "unlisted", "private"] = cfg_svc.PRIVACIDADE_PADRAO
    ativo: bool


@router.get("/config")
def ler_config(
    auth: tuple = Depends(get_current_user_org),
    service: cfg_svc.VideosProntosConfigService = Depends(get_videos_prontos_config_service),
) -> dict[str, Any]:
    return {"data": service.ler(coerce_org_uuid(auth[2]))}


@router.put("/config")
def salvar_config(
    corpo: ConfigIn,
    request: Request = None,
    auth: tuple = Depends(get_current_user_org),
    core: Any = Depends(get_videos_prontos_core),
    service: cfg_svc.VideosProntosConfigService = Depends(get_videos_prontos_config_service),
) -> dict[str, Any]:
    require_org_admin_for(core, auth, request, "A configuração dos Vídeos Prontos")
    try:
        out = service.salvar(coerce_org_uuid(auth[2]), ator_id=str(auth[0].id), connection_id=corpo.connection_id,
                             chat_id=corpo.chat_id, privacy_status=corpo.privacy_status, ativo=corpo.ativo)
    except cfg_svc.ConfigInvalida as exc:
        raise AppException(exc.motivo, exc.mensagem, status_code=422) from exc
    return {"data": out}


@router.get("")
def listar(
    limite: int = Query(50, ge=1, le=200),
    auth: tuple = Depends(get_current_user_org),
    service: svc.JuliaVideosProntosService = Depends(get_videos_prontos_service),
) -> dict[str, Any]:
    return {"data": service.listar(coerce_org_uuid(auth[2]), limite)}


@router.get("/ultima")
def ultima(
    auth: tuple = Depends(get_current_user_org),
    service: svc.JuliaVideosProntosService = Depends(get_videos_prontos_service),
) -> dict[str, Any]:
    """The latest submission of the org + its per-video upload progress (the Upload card polls this while active)."""
    return {"data": service.ultima(coerce_org_uuid(auth[2]))}


@router.post("/{submissao_id}/retry", status_code=202)
async def retry(
    submissao_id: UUID,
    auth: tuple = Depends(get_current_user_org),
    service: svc.JuliaVideosProntosService = Depends(get_videos_prontos_service),
) -> dict[str, Any]:
    try:
        out = await service.solicitar_retry(coerce_org_uuid(auth[2]), submissao_id, ator_id=str(auth[0].id))
    except svc.SubmissaoNaoEncontrada as exc:
        raise AppException("nao_encontrada", "Submissão não encontrada.", status_code=404) from exc
    except svc.RetryRecusado as exc:
        raise AppException("nao_retentavel", "Só dá para tentar de novo uma submissão que falhou (total ou em parte).",
                           status_code=409) from exc
    return {"data": out}


class CorrigirIn(StrictHttpModel):
    recuperar: bool = True  # re-read the group afterwards so the right pairs are processed through the normal path


@router.post("/{submissao_id}/corrigir")
async def corrigir(
    submissao_id: UUID,
    corpo: CorrigirIn,
    request: Request = None,
    auth: tuple = Depends(get_current_user_org),
    core: Any = Depends(get_videos_prontos_core),
    service: svc.JuliaVideosProntosService = Depends(get_videos_prontos_service),
) -> dict[str, Any]:
    require_org_admin_for(core, auth, request, "Corrigir uma submissão dos Vídeos Prontos")
    try:
        out = await service.corrigir(coerce_org_uuid(auth[2]), submissao_id, ator_id=str(auth[0].id),
                                     recuperar=corpo.recuperar)
    except svc.SubmissaoNaoEncontrada as exc:
        raise AppException("nao_encontrada", "Submissão não encontrada.", status_code=404) from exc
    except svc.CorrecaoRecusada as exc:
        raise AppException("nao_corrigivel", f"Esta submissão não pode ser corrigida (status {exc.status}).",
                           status_code=409) from exc
    return {"data": out}


@router.post("/recuperar-grupo")
async def recuperar_grupo(
    request: Request = None,
    auth: tuple = Depends(get_current_user_org),
    core: Any = Depends(get_videos_prontos_core),
    service: svc.JuliaVideosProntosService = Depends(get_videos_prontos_service),
) -> dict[str, Any]:
    require_org_admin_for(core, auth, request, "Reler o grupo dos Vídeos Prontos")
    return {"data": await service.recuperar_grupo(coerce_org_uuid(auth[2]), motivo="manual")}
