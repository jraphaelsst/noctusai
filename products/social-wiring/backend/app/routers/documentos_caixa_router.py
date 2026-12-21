"""Move documents stored outside their owner box into it (`app.services.documento_caixas_mover`).

  POST /api/documentos/caixas/mover   {cliente_ids?, imovel_codigos?, todos=false, dry_run=true, org_id?}
      -> {data: {confirmado, lote_id, contagens{documentos,novos,duplicados,pessoas,imoveis,movidos,sem_imovel},
                 cliente_ids, imovel_codigos, linhas, sem_imovel}}

Dry run by default (ZERO writes). A confirmed run of any scope moves (no staged gate, owner 2026-12-18) and is recorded
in `documento_caixa_lotes` as telemetry. Rows whose imóvel is not unambiguous come back under `sem_imovel`, unmoved.
Access tier: PLATFORM
(`require_platform_admin_or_service`; the `noctus.sw.documentos_para_caixa` MCP tool's route): strict 401 without a
credential, 403 for anyone who is not a platform admin or a platform service key. `org_id` defaults to the caller's org.
"""
# No `from __future__ import annotations`: FastAPI body models are resolved from the signature.
from typing import Any, Optional
from uuid import UUID

from fastapi import Depends
from pydantic import Field

from noctusai_lib.api import StrictHttpModel
from noctusai_lib.api.access_tiers import make_router
from noctusai_lib.integrations.storage import StorageBackend

from app.dependencies import caller_user_id, coerce_org_uuid, require_platform_admin_or_service
from app.modules.card_hub.deps import get_card_hub_client, get_storage_backend
from app.services import documento_caixas_mover as mover_svc

router = make_router(
    tier="platform", guard=require_platform_admin_or_service, prefix="/api/documentos/caixas",
    tags=["documentos-caixas"],
)


class MoverIn(StrictHttpModel):
    cliente_ids: list[UUID] = Field(default_factory=list, max_length=500)
    imovel_codigos: list[str] = Field(default_factory=list, max_length=500)
    todos: bool = False
    dry_run: bool = True
    org_id: Optional[UUID] = None


@router.post("/mover")
async def mover(corpo: MoverIn, auth: tuple = Depends(require_platform_admin_or_service),
                client: Any = Depends(get_card_hub_client),
                storage: StorageBackend = Depends(get_storage_backend)) -> dict[str, Any]:
    org_id = corpo.org_id or coerce_org_uuid(auth[2])
    dados = await mover_svc.mover(
        client, storage, org_id,
        cliente_ids=[str(c) for c in corpo.cliente_ids], imovel_codigos=corpo.imovel_codigos, todos=corpo.todos,
        confirmar=not corpo.dry_run, por=caller_user_id(auth),
    )
    return {"data": dados}


__all__ = ["router"]
