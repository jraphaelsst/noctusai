"""Atendentes CRUD + alias map — /api/leads/atendentes/*. Same shape as ``routers/corretores.py`` (tier: org, staff of the org)."""
from __future__ import annotations

from typing import Any, Optional
from uuid import UUID

from fastapi import Depends, Query

from noctusai_lib.api.access_tiers import make_router
from noctusai_lib.primitives.exceptions import NotFoundError
from noctusai_lib.primitives.responses import deleted_response, success_response

from app.dependencies import coerce_org_uuid, get_current_user_org, get_current_user_org_unified
from app.modules.leads.deps import get_leads_client
from app.modules.leads.schemas import LeadAtendenteAliasCreate, LeadAtendenteCreate, LeadAtendenteUpdate
from app.modules.leads.services import atendentes_service

router = make_router(tier="org", guard=get_current_user_org, prefix="/api/leads/atendentes", tags=["leads-atendentes"])


def _org(auth: tuple) -> UUID:
    return coerce_org_uuid(auth[2])


@router.get("")
def list_atendentes(auth: tuple = Depends(get_current_user_org_unified), client: Any = Depends(get_leads_client)) -> dict:
    return success_response(atendentes_service.list_atendentes(client, _org(auth)))


@router.post("", status_code=201)
def create_atendente(
    body: LeadAtendenteCreate, auth: tuple = Depends(get_current_user_org_unified), client: Any = Depends(get_leads_client)
) -> dict:
    return success_response(atendentes_service.create_atendente(client, _org(auth), **body.model_dump(mode="json")))


# `/aliases*` before `/{atendente_id}` — route order matters (same footgun as the corretores router).
@router.get("/aliases")
def list_aliases(auth: tuple = Depends(get_current_user_org_unified), client: Any = Depends(get_leads_client)) -> dict:
    return success_response(atendentes_service.list_aliases(client, _org(auth)))


@router.post("/aliases", status_code=201)
def create_alias(
    body: LeadAtendenteAliasCreate, auth: tuple = Depends(get_current_user_org_unified), client: Any = Depends(get_leads_client)
) -> dict:
    return success_response(atendentes_service.create_alias(client, _org(auth), alias=body.alias, atendente_id=body.atendente_id))


@router.delete("/aliases/{alias_id}")
def delete_alias(alias_id: UUID, auth: tuple = Depends(get_current_user_org_unified), client: Any = Depends(get_leads_client)) -> dict:
    if not atendentes_service.delete_alias(client, _org(auth), alias_id):
        raise NotFoundError("lead_atendente_aliases", str(alias_id))
    return deleted_response("lead_atendente_alias", str(alias_id))


@router.patch("/{atendente_id}")
def update_atendente(
    atendente_id: UUID, body: LeadAtendenteUpdate, auth: tuple = Depends(get_current_user_org_unified),
    client: Any = Depends(get_leads_client),
) -> dict:
    row = atendentes_service.update_atendente(client, _org(auth), atendente_id, **body.model_dump(mode="json", exclude_unset=True))
    if row is None:
        raise NotFoundError("lead_atendentes", str(atendente_id))
    return success_response(row)


@router.delete("/{atendente_id}")
def delete_atendente(
    atendente_id: UUID, reassign_to: Optional[UUID] = Query(default=None), auth: tuple = Depends(get_current_user_org_unified),
    client: Any = Depends(get_leads_client),
) -> dict:
    if not atendentes_service.delete_atendente(client, _org(auth), atendente_id, reassign_to=reassign_to):
        raise NotFoundError("lead_atendentes", str(atendente_id))
    return deleted_response("lead_atendente", str(atendente_id))


__all__ = ["router"]
