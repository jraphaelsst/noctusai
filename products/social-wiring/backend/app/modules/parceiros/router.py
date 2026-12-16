"""HTTP surface of the partner corretores -- tier:org: the router-level guard `get_current_user_org` (-> 401 without
a token) pins every route to the member's org. Any member registers / edits (the chaveiro registers one inline);
archiving and reactivating are admin-only on the trusted `public.noctus_users` row (`require_org_admin_for`)."""
from __future__ import annotations

from typing import Optional

from fastapi import Depends, Query, Request

from noctusai_lib.api.access_tiers import make_router
from noctusai_lib.api.auth.session import require_org_admin_for

from app.dependencies import coerce_org_uuid, get_core_client, get_current_user_org
from app.modules.parceiros import service as svc
from app.modules.parceiros.deps import get_parceiros_repo
from app.modules.parceiros.schemas import ParceiroNovo, ParceiroPatch

router = make_router(tier="org", guard=get_current_user_org, prefix="/api/parceiros", tags=["parceiros"])


def _parts(auth) -> tuple[Optional[str], str]:
    user, _token, raw_org = auth
    uid = getattr(user, "id", None)
    return (str(uid) if uid else None), str(coerce_org_uuid(raw_org))


@router.get("")
def listar_route(arquivados: bool = Query(default=False), auth=Depends(get_current_user_org),
                 repo=Depends(get_parceiros_repo)) -> dict:
    _, org_id = _parts(auth)
    return svc.listar(repo, org_id, arquivados=arquivados)


@router.post("", status_code=201)
def criar_route(body: ParceiroNovo, auth=Depends(get_current_user_org), repo=Depends(get_parceiros_repo)) -> dict:
    user_id, org_id = _parts(auth)
    return svc.criar(repo, org_id, body, user_id)


@router.get("/{parceiro_id}")
def obter_route(parceiro_id: str, auth=Depends(get_current_user_org), repo=Depends(get_parceiros_repo)) -> dict:
    _, org_id = _parts(auth)
    return svc.obter(repo, org_id, parceiro_id)


@router.patch("/{parceiro_id}")
def editar_route(parceiro_id: str, body: ParceiroPatch, auth=Depends(get_current_user_org),
                 repo=Depends(get_parceiros_repo)) -> dict:
    user_id, org_id = _parts(auth)
    return svc.editar(repo, org_id, parceiro_id, body, user_id)


@router.post("/{parceiro_id}/arquivar")
def arquivar_route(parceiro_id: str, request: Request, auth=Depends(get_current_user_org),
                   repo=Depends(get_parceiros_repo)) -> dict:
    require_org_admin_for(get_core_client(), auth, request, "arquivar um corretor parceiro")
    user_id, org_id = _parts(auth)
    return svc.arquivar(repo, org_id, parceiro_id, user_id)


@router.post("/{parceiro_id}/reativar")
def reativar_route(parceiro_id: str, request: Request, auth=Depends(get_current_user_org),
                   repo=Depends(get_parceiros_repo)) -> dict:
    require_org_admin_for(get_core_client(), auth, request, "reativar um corretor parceiro")
    _, org_id = _parts(auth)
    return svc.reativar(repo, org_id, parceiro_id)
