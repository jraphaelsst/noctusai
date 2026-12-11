"""`GET /api/assistant/valor/resumo` -- the Assistant's value metric per org (feeds a future per-org panel; migration 422).

  ?desde=YYYY-MM-DD&ate=YYYY-MM-DD   America/Sao_Paulo calendar days, both inclusive; default = the last 30 days. Max 366 days.
  ?org_id=<uuid>                     required for the platform service key (it carries no org); a platform-admin PERSON may name any org;
                                     an org admin may only name their own selected org.
  -> {data: {org_id, desde, ate, fuso, leads_qualificados: {total, estagio_minimo, lead_pronto}, visitas_confirmadas: {total},
             tempo_primeira_resposta: {n, mediana_corrido_s, mediana_util_s, n_sem_util, por_agente, por_humano}}}

`GET /api/assistant/valor/funil?desde&ate&dimensao=origem|categoria_origem|corretor|responsavel|imovel|nenhuma` -- the CONVERSION FUNNEL of the
leads that entered in the period (cohort = `leads.data_entrada`), in two parts with an explicit unit boundary:
  leads     (unit = lead):     leads -> qualificados -> visita_marcada -> visita_realizada -> com_proposta (furthest-stage rule)
  propostas (unit = proposta): criadas -> aceitas -> fechadas (+ desfechos aberta / recusada / aceita / fechada / distratada)
Each stage cell = {etapa, n, avancaram, taxa}: taxa = avancaram / n, always <= 1 (null when n is 0 or the stage does not apply). Splits
attribute each stage to the owner of THAT stage. `propostas.fechamento_fonte` = "indisponivel" while the closed-deal source is not wired
(closing numbers null). Same auth/window rules; 422 `dimensao_invalida`.
  -> {data: {org_id, desde, ate, fuso, coorte, dimensao, leads: {unidade, etapas, total, linhas}, propostas: {unidade, etapas,
             fechamento_fonte, leads_com_proposta, total, linhas, negocios_sem_proposta}}}

`GET /api/assistant/valor/propostas?desde&ate&dimensao&chave&desfecho` -- the drill-down: the cohort's propostas one by one with their outcome
(newest first, max 500). `dimensao` + `chave` keep one row of the funnel split (`chave=sem_informacao` = no owner known); `desfecho` keeps
one outcome. 422 `dimensao_invalida` / `desfecho_invalido`.
  -> {data: {total, itens: [{proposta_id, lead_id, atendimento_id, imovel_codigo, desfecho, criada_em, aceita_em, recusada_em, fechado_em,
                              distratado_em, corretores: [{id, nome}], responsavel: {id, nome} | null}], fechamento_fonte}}

Definitions: `app/services/assistant_valor_service.py` and project-history/plans/modelo-de-negocio/metrica-de-valor-assistant.md.
Tier `org` (the org's own numbers): the org's admin/owner, a platform admin, or the platform service key; strict 401 without a credential,
403 for a non-admin person / a cross-org `org_id` / a product token that is not the platform key, 422 `janela_invertida` / `janela_longa_demais`.
"""
from __future__ import annotations

from datetime import date
from typing import Any, Optional
from uuid import UUID

from fastapi import Depends, HTTPException, Query, Request

from noctusai_lib.api.access_tiers import access_tier, make_router
from noctusai_lib.primitives.exceptions import AppException

from app.dependencies import (
    get_auth_context,
    get_core_client,
    get_org_admin_check,
    get_platform_admin_check,
    get_scoped_admin_client,
    require_org_admin_or_platform_service,
)
from app.services import assistant_valor_service as svc

_TIER_REASON = (
    "an org's own value numbers: admin of the selected org, a platform admin naming org_id, or the platform service key naming org_id"
)


def get_valor_client() -> Any:
    """DI seam: the schema-scoped service-role client (tests override)."""
    return get_scoped_admin_client("social_wiring")


def org_admin_ou_plataforma(
    request: Request,
    org_id: Optional[UUID] = Query(None, description="Required for the platform service key; a platform admin may name any org."),
    ctx: Any = Depends(get_auth_context),
    org_admin_check: Any = Depends(get_org_admin_check),
    platform_admin_check: Any = Depends(get_platform_admin_check),
) -> UUID:
    """The org this request reads: a platform-admin person (any org, default their own selected one), else the same rule as
    `require_org_admin_or_platform_service` (org admin of the selected org / the platform service key)."""
    if ctx.caller_kind != "product" and ctx.user_id is not None and platform_admin_check(str(ctx.user_id)):
        alvo = org_id or ctx.org_id
        if alvo is None:
            raise HTTPException(status_code=422, detail="org_id é obrigatório: nenhuma organização selecionada.")
        return UUID(str(alvo))
    return require_org_admin_or_platform_service(request, org_id, ctx, org_admin_check)


def get_valor_core_client() -> Any:
    """DI seam: the `public`-schema client (`noctus_users`, to name the responsável; tests override)."""
    return get_core_client()


router = make_router(tier="org", guard=org_admin_ou_plataforma, prefix="/api/assistant/valor", tags=["assistant-valor"])


@router.get("/resumo")
@access_tier("org", reason=_TIER_REASON)
def resumo(
    desde: Optional[date] = Query(None),
    ate: Optional[date] = Query(None),
    org_id: UUID = Depends(org_admin_ou_plataforma),
    client: Any = Depends(get_valor_client),
) -> dict[str, Any]:
    try:
        ini, fim = svc.janela(desde, ate)
    except ValueError as exc:
        msg = "A data inicial é posterior à final." if str(exc) == "janela_invertida" else "A janela pode ter no máximo 366 dias."
        raise AppException(str(exc), msg, status_code=422) from exc
    return {"data": svc.resumo(client, org_id, ini, fim)}


@router.get("/funil")
@access_tier("org", reason=_TIER_REASON)
def funil(
    desde: Optional[date] = Query(None),
    ate: Optional[date] = Query(None),
    dimensao: str = Query("nenhuma"),
    org_id: UUID = Depends(org_admin_ou_plataforma),
    client: Any = Depends(get_valor_client),
    core: Any = Depends(get_valor_core_client),
) -> dict[str, Any]:
    if dimensao not in svc.DIMENSOES:
        raise AppException("dimensao_invalida", f"Dimensão inválida. Use uma de: {', '.join(svc.DIMENSOES)}.", status_code=422)
    try:
        ini, fim = svc.janela(desde, ate)
    except ValueError as exc:
        msg = "A data inicial é posterior à final." if str(exc) == "janela_invertida" else "A janela pode ter no máximo 366 dias."
        raise AppException(str(exc), msg, status_code=422) from exc
    return {"data": svc.funil(client, org_id, ini, fim, dimensao, core=core)}


@router.get("/propostas")
@access_tier("org", reason=_TIER_REASON)
def propostas(
    desde: Optional[date] = Query(None),
    ate: Optional[date] = Query(None),
    dimensao: str = Query("nenhuma"),
    chave: Optional[str] = Query(None, max_length=200),
    desfecho: Optional[str] = Query(None),
    org_id: UUID = Depends(org_admin_ou_plataforma),
    client: Any = Depends(get_valor_client),
    core: Any = Depends(get_valor_core_client),
) -> dict[str, Any]:
    if dimensao not in svc.DIMENSOES:
        raise AppException("dimensao_invalida", f"Dimensão inválida. Use uma de: {', '.join(svc.DIMENSOES)}.", status_code=422)
    if desfecho is not None and desfecho not in svc.DESFECHOS_PROPOSTA:
        raise AppException("desfecho_invalido", f"Desfecho inválido. Use um de: {', '.join(svc.DESFECHOS_PROPOSTA)}.", status_code=422)
    try:
        ini, fim = svc.janela(desde, ate)
    except ValueError as exc:
        msg = "A data inicial é posterior à final." if str(exc) == "janela_invertida" else "A janela pode ter no máximo 366 dias."
        raise AppException(str(exc), msg, status_code=422) from exc
    return {"data": svc.propostas(client, org_id, ini, fim, dimensao=dimensao, chave=chave, desfecho=desfecho, core=core)}
