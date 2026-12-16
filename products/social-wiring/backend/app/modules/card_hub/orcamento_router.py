"""The org's monthly document-extraction budget -- owner-only read and write.

  GET /api/card-hub/extracao/orcamento   -> limit, spend this month, percent, thresholds, whether paid reads run (false only
                                             while the spend cannot be read)
  PUT /api/card-hub/extracao/orcamento   -> set the limit (BRL, > 0)

Reading and changing what the platform spends on a customer's behalf is the platform owner's call, so both routes need a
NoctusAI platform admin (router-level `require_platform_admin`) -- an org admin or operator gets 403, an anonymous caller
401. The rules live in the seed organ (`noctusai_lib.domain.document_extraction.budget`); the screen that edits this is the
"Orçamento de leitura de documentos" panel in Settings (frontend task, see the slice report).
"""
from __future__ import annotations

from fastapi import Depends, HTTPException
from pydantic import Field

from noctusai_lib.api import StrictHttpModel
from noctusai_lib.api.access_tiers import make_router

from app.dependencies import get_current_user_org, require_platform_admin
from app.modules.card_hub.extracao import orcamento as orcamento_wiring

router = make_router(tier="platform", guard=require_platform_admin, tags=["extracao-orcamento"])


class OrcamentoIn(StrictHttpModel):
    orcamento_mensal_brl: float = Field(gt=0, le=1_000_000)


@router.get("/api/card-hub/extracao/orcamento")
async def obter_orcamento_route(auth=Depends(get_current_user_org)) -> dict:
    return await orcamento_wiring.get_orcamento().estado(str(auth[2]))


@router.put("/api/card-hub/extracao/orcamento")
async def definir_orcamento_route(body: OrcamentoIn, auth=Depends(get_current_user_org)) -> dict:
    org_id = str(auth[2])
    try:
        await orcamento_wiring.get_orcamento().definir(org_id, body.orcamento_mensal_brl, por=str(auth[0].id))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Orçamento mensal inválido.") from exc
    return await orcamento_wiring.get_orcamento().estado(org_id)
