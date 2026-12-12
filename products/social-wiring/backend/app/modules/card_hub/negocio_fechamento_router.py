"""`/api/clientes/{cliente_id}/negocio[...]` — deal closing, sinal payment confirmation/estorno and distrato
(migration `negocio_fechamento`). Included into `router.py`'s `router` with one line, like
`negociacao_estruturada_router.py`, so every path inherits `/api/clientes`.

* `GET  /{cliente_id}/negocio` — the derived state (`negocio_estado`), incl. the distrato's money preview;
* `POST /{cliente_id}/negocio/sinal-confirmacoes` — confirm a sinal parcela was paid;
* `POST /{cliente_id}/negocio/sinal-confirmacoes/{evento_id}/estorno` — revert one confirmation (a new fact);
* `POST /{cliente_id}/negocio/distrato` — cancel the closed deal (who gave up; the money is computed server-side).

Every write answers with the deal's state after it. Auth: strict 401, `test_negocio_fechamento.py`.
"""
from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends
from noctusai_lib.api.access_tiers import access_tier

from app.dependencies import get_current_user_org
from app.modules.card_hub import negocio_fechamento_service as svc
from app.modules.card_hub.auth import auth_parts
from app.modules.card_hub.deps import get_card_hub_client
from app.modules.card_hub.schemas import DistratoBody, SinalConfirmacaoBody, SinalEstornoBody

router = APIRouter()

_TIER = "org-scoped via get_current_user_org; the cliente's atendimento is resolved inside the org"


@router.get("/{cliente_id}/negocio")
@access_tier("org", reason=_TIER)
def get_negocio_route(
    cliente_id: UUID,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    _user, org_id = auth_parts(auth)
    return svc.estado(client, org_id, cliente_id)


@router.post("/{cliente_id}/negocio/sinal-confirmacoes", status_code=201)
@access_tier("org", reason=_TIER)
def post_sinal_confirmacao_route(
    cliente_id: UUID,
    body: SinalConfirmacaoBody,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    user, org_id = auth_parts(auth)
    return svc.confirmar_sinal(
        client, org_id, cliente_id, parcela_id=body.parcela_id, valor=body.valor, pago_em=body.pago_em,
        comprovante_documento_id=body.comprovante_documento_id, usuario_id=getattr(user, "id", None),
    )


@router.post("/{cliente_id}/negocio/sinal-confirmacoes/{evento_id}/estorno", status_code=201)
@access_tier("org", reason=_TIER)
def post_sinal_estorno_route(
    cliente_id: UUID,
    evento_id: UUID,
    body: SinalEstornoBody,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    user, org_id = auth_parts(auth)
    return svc.estornar_sinal(client, org_id, cliente_id, evento_id, motivo=body.motivo, usuario_id=getattr(user, "id", None))


@router.post("/{cliente_id}/negocio/distrato", status_code=201)
@access_tier("org", reason=_TIER)
def post_distrato_route(
    cliente_id: UUID,
    body: DistratoBody,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    user, org_id = auth_parts(auth)
    return svc.distratar(
        client, org_id, cliente_id, parte_desistente=body.parte_desistente, motivo=body.motivo,
        usuario_id=getattr(user, "id", None),
    )
