"""The lead's person + intention + stage — /api/leads/{lead_id}/funil (owner decision 2026-12-16, migration 433).

Tier: org (staff of the lead's org; `get_current_user_org_unified` is the router guard, the same gate as the rest of /api/leads). Reads the
lead row (org-scoped) for its funil and person, and the transition log for the dated history; the two writes are compare-and-set moves
through `lead_funil` (one immutable event each, in the same transaction as the state change). A stale screen gets 409 `estagio_mudou` with
the current value; a move the rules refuse gets 422 with its code.
"""
from __future__ import annotations

from typing import Any, Literal
from uuid import UUID

from fastapi import Depends
from pydantic import BaseModel, ConfigDict, Field

from noctusai_lib.api.access_tiers import make_router
from noctusai_lib.primitives.exceptions import AppException, NotFoundError
from noctusai_lib.primitives.responses import success_response

from app.dependencies import coerce_org_uuid, get_current_user_org_unified
from app.modules.leads.deps import get_lead_funil_log, get_leads_client
from app.modules.leads.services import lead_funil as lf

router = make_router(tier="org", guard=get_current_user_org_unified, prefix="/api/leads", tags=["leads"])


class EstagioIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    de: str = Field(..., max_length=40, description="The funil the screen saw ('<intencao>:<estagio>').")
    para: str = Field(..., max_length=30)


class IntencaoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    de: str = Field(..., max_length=40)
    para: Literal["comprar", "vender"]


def _lead(client: Any, org_id: UUID, lead_id: UUID) -> dict:
    rows = (client.table("leads").select("id,org_id,funil,cliente_id").eq("org_id", str(org_id)).eq("id", str(lead_id))
            .limit(1).execute().data) or []
    if not rows:
        raise NotFoundError("lead", str(lead_id))
    return rows[0]


def _pessoa(client: Any, org_id: UUID, cliente_id: Any) -> dict | None:
    if not cliente_id:
        return None
    rows = (client.table("clientes").select("id,nome").eq("org_id", str(org_id)).eq("id", str(cliente_id)).limit(1)
            .execute().data) or []
    return {"id": rows[0]["id"], "nome": rows[0].get("nome")} if rows else None


def _visao(client: Any, log: Any, org_id: UUID, lead: dict) -> dict:
    funil = lead.get("funil") or lf.PADRAO
    intencao, estagio = lf.separar(funil)
    return {
        "lead_id": lead["id"],
        "funil": funil,
        "intencao": intencao,
        "estagio": estagio,
        "terminal": estagio in lf.TERMINAIS.get(intencao, ()),
        "intencoes": [{"valor": i, "rotulo": lf.ROTULOS[i]} for i in lf.INTENCOES],
        "estagios": [{"valor": e, "rotulo": lf.ROTULOS[e]} for e in lf.ESTAGIOS.get(intencao, ())],
        "pessoa": _pessoa(client, org_id, lead.get("cliente_id")),
        "historico": lf.historico(log, str(org_id), str(lead["id"])),
    }


def _recusa(exc: lf.FunilRecusado) -> AppException:
    if exc.codigo == "estagio_mudou":
        return AppException("estagio_mudou", "O lead mudou de etapa enquanto a tela estava aberta.", 409, {"atual": exc.atual})
    if exc.codigo == "lead_nao_encontrado":
        return NotFoundError("lead", "")
    return AppException(exc.codigo, "Mudança de etapa recusada.", 422, {"atual": exc.atual})


def _user_id(user: Any) -> str | None:
    uid = user.get("id") if isinstance(user, dict) else getattr(user, "id", None)
    return str(uid) if uid else None


@router.get("/{lead_id}/funil")
def ler_funil(
    lead_id: UUID,
    auth: tuple = Depends(get_current_user_org_unified),
    client: Any = Depends(get_leads_client),
    log: Any = Depends(get_lead_funil_log),
) -> dict:
    org_id = coerce_org_uuid(auth[2])
    return success_response(_visao(client, log, org_id, _lead(client, org_id, lead_id)))


@router.post("/{lead_id}/funil/estagio")
def mudar_estagio(
    lead_id: UUID,
    body: EstagioIn,
    auth: tuple = Depends(get_current_user_org_unified),
    client: Any = Depends(get_leads_client),
    log: Any = Depends(get_lead_funil_log),
) -> dict:
    org_id = coerce_org_uuid(auth[2])
    _lead(client, org_id, lead_id)
    try:
        lf.mudar_estagio(log, str(org_id), str(lead_id), atual=body.de, para=body.para, ator=lf.Ator(_user_id(auth[0])))
    except lf.FunilRecusado as exc:
        raise _recusa(exc) from exc
    return success_response(_visao(client, log, org_id, _lead(client, org_id, lead_id)))


@router.post("/{lead_id}/funil/intencao")
def mudar_intencao(
    lead_id: UUID,
    body: IntencaoIn,
    auth: tuple = Depends(get_current_user_org_unified),
    client: Any = Depends(get_leads_client),
    log: Any = Depends(get_lead_funil_log),
) -> dict:
    org_id = coerce_org_uuid(auth[2])
    _lead(client, org_id, lead_id)
    try:
        lf.mudar_intencao(log, str(org_id), str(lead_id), atual=body.de, para_intencao=body.para, ator=lf.Ator(_user_id(auth[0])))
    except lf.FunilRecusado as exc:
        raise _recusa(exc) from exc
    return success_response(_visao(client, log, org_id, _lead(client, org_id, lead_id)))


__all__ = ["router"]
