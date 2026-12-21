"""Leads born in Vista -> here, read-only on Vista (`vista_leads_leitura`) — /api/leads/vista-leads/*.

  POST /executar  org admin  · ONE run now; dry_run=true by default (reads Vista, writes nothing, returns counts). `desde` only in a dry run.
                               A real run is refused (409) while the reading is off.
  GET  /resumo    org member · the switch and the last runs (counts)
  PUT  /config    org admin  · {ativa, desde?}: off by default

Mounted under `/api/leads` BEFORE `leads.router`'s catch-all `/{lead_id}` (see `app/modules/leads/__init__.py`).
"""
from __future__ import annotations

from datetime import date
from typing import Any, Callable, Optional

from fastapi import APIRouter, Depends, Query, Request

from noctusai_lib.api import StrictHttpModel
from noctusai_lib.api.auth.session import require_org_admin_for
from noctusai_lib.primitives.exceptions import AppException
from noctusai_lib.primitives.responses import success_response

from app.dependencies import coerce_org_uuid, get_current_user_org_unified
from app.modules.leads.deps import get_leads_client
from app.modules.leads.routers.vista_clientes import get_vista_adapter_factory, get_vista_clientes_core
from app.modules.leads.services import vista_leads_leitura as svc
from app.modules.leads.services.vista_clientes_sync import estado_da_org

router = APIRouter(prefix="/api/leads/vista-leads", tags=["leads-vista-leads"])


class ConfigIn(StrictHttpModel):
    ativa: bool
    desde: Optional[date] = None


@router.post("/executar", status_code=200)
def executar(
    request: Request,
    dry_run: bool = Query(default=True),
    desde: Optional[date] = Query(default=None),
    limite: int = Query(default=svc.LIMITE_PADRAO, ge=1, le=svc.LIMITE_MAX),
    auth: tuple = Depends(get_current_user_org_unified),
    client: Any = Depends(get_leads_client),
    core: Any = Depends(get_vista_clientes_core),
    fabrica_vista: Callable[..., Any] = Depends(get_vista_adapter_factory),
) -> dict:
    require_org_admin_for(core, auth, request, "A leitura dos leads do Vista")
    org_id = coerce_org_uuid(auth[2])
    if not dry_run and not svc.ler_config(client, org_id)["ativa"]:
        raise AppException("leitura_desligada", "A leitura dos leads do Vista está desligada para esta empresa.", status_code=409)
    adapter = fabrica_vista(org_id, rate_per_sec=estado_da_org(client, org_id)["vista_rps"])
    return success_response(svc.executar(client, adapter, org_id, dry_run=dry_run, desde=desde, limite=limite))


@router.get("/resumo")
def resumo(auth: tuple = Depends(get_current_user_org_unified), client: Any = Depends(get_leads_client)) -> dict:
    return success_response(svc.resumo(client, coerce_org_uuid(auth[2])))


# NOC-REMEDIATE[config-sem-tela]: turned on once by the operator after the dry run; tracked: projects/ad-lead-intake-CONTRACT.md § 9 -- 2026-12-21
@router.put("/config")
def put_config(
    body: ConfigIn, request: Request, auth: tuple = Depends(get_current_user_org_unified), client: Any = Depends(get_leads_client),
    core: Any = Depends(get_vista_clientes_core),
) -> dict:
    require_org_admin_for(core, auth, request, "A leitura dos leads do Vista")
    try:
        cfg = svc.salvar_config(client, coerce_org_uuid(auth[2]), ativa=body.ativa, desde=body.desde, ator_id=getattr(auth[0], "id", None))
    except ValueError as exc:
        raise AppException("desde_invalido", f"A data inicial deve estar nos últimos {svc.DIAS_MAX} dias.", status_code=422) from exc
    return success_response(cfg)


__all__ = ["router"]
