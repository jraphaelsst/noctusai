"""Resend to Vista a field video that was set but never reached it (`ImovelVideoYoutubeService.reenviar_ao_vista`).

  POST /api/imoveis/videos-youtube/reenviar-vista   {codigo, dry_run=true, org_id?} -> {data: {codigo, status, youtube_url, dry_run, vista, diferencas, leitura_vista}}

`status`: enviado | falhou | ja_enviado | enviaria (dry run) | sem_video | origem_vista. Idempotent: a video whose latest send outcome is
already `enviado_ao_vista` is never sent twice. Access tier: PLATFORM (`require_platform_admin_or_service`; the
`noctus.sw.imovel_video_youtube_reenviar` MCP tool's route): strict 401 without a credential, 403 for anyone who is not a platform
admin or a platform service key. `org_id` defaults to the caller's org. 404 an unknown código, 422 a bad body. Dry run by default.
"""
# No `from __future__ import annotations`: FastAPI body models are resolved from the signature.
from typing import Any, Optional
from uuid import UUID

from fastapi import Depends
from pydantic import Field

from noctusai_lib.api import StrictHttpModel
from noctusai_lib.api.access_tiers import make_router

from app.dependencies import coerce_org_uuid, require_platform_admin_or_service
from app.modules.imovel_hub.deps import get_imovel_hub_client
from app.services import imovel_video_youtube_service as svc_mod

router = make_router(
    tier="platform", guard=require_platform_admin_or_service, prefix="/api/imoveis/videos-youtube/reenviar-vista",
    tags=["imoveis-video-youtube-reenvio"],
)


def get_reenvio_service(client: Any = Depends(get_imovel_hub_client)) -> svc_mod.ImovelVideoYoutubeService:
    """DI seam: the service over the scoped client (tests build one on the seed Fakes)."""
    return svc_mod.build_imovel_video_youtube_service(client)


class ReenviarIn(StrictHttpModel):
    codigo: str = Field(min_length=1, max_length=40)
    dry_run: bool = True
    org_id: Optional[UUID] = None


@router.post("")
def reenviar(corpo: ReenviarIn, auth: tuple = Depends(require_platform_admin_or_service),
             svc: svc_mod.ImovelVideoYoutubeService = Depends(get_reenvio_service)) -> dict[str, Any]:
    org_id = corpo.org_id or coerce_org_uuid(auth[2])
    return {"data": svc.reenviar_ao_vista(org_id, corpo.codigo, dry_run=corpo.dry_run).para_api()}


__all__ = ["router", "get_reenvio_service"]
