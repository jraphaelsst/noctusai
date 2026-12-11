"""`/api/assistant/leads` — the Leads table, quick add and Relatórios the assistant BFF drives. Tier `service`, behind the two-hop door
(same door as pre-venda: product token hop 1, signed user assertion hop 2). Contract: `products/social-wiring/projects/leads-relatorios-CONTRACT.md`.

Reads need the `read` door, commands the `write` door; the report CONFIG (who gets what, the e-mail list) is owner-only.
"""
from __future__ import annotations

from datetime import date
from typing import Any, Literal, Optional
from uuid import UUID

from fastapi import Depends, Query
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response
from pydantic import BaseModel, Field

from noctusai_lib.api.access_tiers import access_tier, make_router
from noctusai_lib.primitives.exceptions import ValidationError_

from app.modules.leads.deps import get_leads_client
from app.modules.leads.relatorios import exportar, periodos, servico
from app.modules.leads.relatorios.fonte import FiltrosRelatorio, FonteSupabase
from app.modules.leads.schemas import LeadCreate, LeadOut
from app.modules.leads.services import leads_service
from app.modules.leads.services.lead_entrada import criar_lead_manual, janela, listar_tabela
from app.modules.leads.services.query import LeadFilters
from app.modules.pre_venda.deps import ESCREVER, LER, guarda_hop1
from app.modules.pre_venda.domain import Caller
from app.modules.pre_venda.errors import erro as DomainError

router = make_router(tier="service", guard=guarda_hop1, prefix="/api/assistant/leads", tags=["assistant-leads"])


def _org(caller: Caller) -> UUID:
    return UUID(str(caller.org_id))


class FiltrosIn(BaseModel):
    canal_id: list[str] = Field(default_factory=list, max_length=50)
    atendente_id: list[str] = Field(default_factory=list, max_length=50)
    corretor_id: list[str] = Field(default_factory=list, max_length=50)
    transacao: Optional[Literal["venda", "locacao"]] = None
    tipo_lead: Optional[Literal["novo", "retorno"]] = None
    temperatura: Optional[Literal["frio", "morno", "quente"]] = None
    plano: Optional[Literal["simples", "destaque", "super_destaque", "triplo_destaque"]] = None
    imovel: list[str] = Field(default_factory=list, max_length=50)


class RelatorioPersonalizado(BaseModel):
    de: date
    ate: date
    filtros: FiltrosIn = Field(default_factory=FiltrosIn)


class ConfigIn(BaseModel):
    semanal_ativo: Optional[bool] = None
    mensal_ativo: Optional[bool] = None
    entregar_whatsapp: Optional[bool] = None
    entregar_email: Optional[bool] = None
    emails: Optional[list[str]] = None


def _flat(fn, *args, **kw):
    """Run a service call; a refused input becomes the BFF's flat `{detail, code}` 422 (not the web door's `{error:{...}}` shape)."""
    try:
        return fn(*args, **kw)
    except ValidationError_ as exc:
        raise DomainError(422, "campo_invalido", exc.message, campo=(exc.details or {}).get("field")) from None


def _so_dono(caller: Caller) -> None:
    if not caller.is_dono:
        raise DomainError(403, "papel_insuficiente")


# ------------------------------------------------------------------------------------------------------------------ the table
@router.get("")
@access_tier("service")
async def tabela(
    caller: Caller = Depends(LER), client: Any = Depends(get_leads_client),
    visao: Literal["mes", "semana", "livre"] = Query("mes"), ref: Optional[date] = None, de: Optional[date] = None, ate: Optional[date] = None,
    origem_id: list[str] = Query(default=[]), atendente_id: list[str] = Query(default=[]), corretor_id: list[str] = Query(default=[]),
    transacao: Optional[Literal["venda", "locacao"]] = None, temperatura: Optional[Literal["frio", "morno", "quente"]] = None,
    imovel: list[str] = Query(default=[]), q: Optional[str] = None, page: int = Query(1, ge=1), page_size: int = Query(50, ge=1, le=200),
) -> dict[str, Any]:
    """The spreadsheet tab as a query: a month, a week or a free period, newest first, with the table filters. `origem` = canal."""
    if visao == "livre" and not (de and ate):
        raise DomainError(422, "campo_invalido", "Informe de e ate para a visão livre.")
    inicio, fim = janela(visao, ref or periodos.hoje_sp(), de, ate)
    base = LeadFilters(q=q, origem_id=[UUID(v) for v in origem_id], corretor_id=[UUID(v) for v in corretor_id])

    def _ler() -> dict[str, Any]:
        rows, total, refs = listar_tabela(
            client, _org(caller), inicio, fim, base=base, atendente_id=atendente_id or None, transacao=transacao,
            temperatura=temperatura, imovel=imovel or None, page=page, page_size=page_size,
        )
        data = [LeadOut.model_validate(leads_service.resolve_lead_out(r, refs)).model_dump(mode="json") for r in rows]
        return {"data": data, "total": total, "page": page, "page_size": page_size, "periodo": {"de": inicio.isoformat(), "ate": fim.isoformat()}}

    return await run_in_threadpool(_ler)


@router.post("", status_code=201)
@access_tier("service")
async def adicionar(body: LeadCreate, caller: Caller = Depends(ESCREVER), client: Any = Depends(get_leads_client)) -> dict[str, Any]:
    """Quick add. Same steps as `POST /api/leads`. The imóvel código is required (and must exist); every other field has a default."""

    def _criar() -> dict[str, Any]:
        row, vinculo = criar_lead_manual(client, _org(caller), body)
        refs = leads_service.build_refs(client, _org(caller))
        data = LeadOut.model_validate(leads_service.resolve_lead_out(row, refs)).model_dump(mode="json")
        return {**data, "atendimento_id": vinculo["atendimento_id"], "imoveis": vinculo["imoveis"]}

    return {"data": await run_in_threadpool(_criar)}


# ------------------------------------------------------------------------------------------------------------------ reports
def _fonte(client: Any) -> FonteSupabase:
    return FonteSupabase(client)


@router.get("/relatorios")
@access_tier("service")
async def listar_relatorios(
    caller: Caller = Depends(LER), client: Any = Depends(get_leads_client), kind: Optional[Literal["semanal", "mensal", "personalizado"]] = None,
    limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    rows, total = await run_in_threadpool(servico.listar, client, _org(caller), kind=kind, limit=limit, offset=offset)
    return {"data": rows, "total": total, "limit": limit, "offset": offset}


@router.post("/relatorios", status_code=201)
@access_tier("service")
async def gerar_personalizado(body: RelatorioPersonalizado, caller: Caller = Depends(ESCREVER), client: Any = Depends(get_leads_client)) -> dict[str, Any]:
    f = FiltrosRelatorio.from_json(body.filtros.model_dump(exclude_none=True))
    run, _ = await run_in_threadpool(
        _flat, servico.gerar, client, _fonte(client), _org(caller), "personalizado", body.de, body.ate, filtros=f, origem="manual", user_id=caller.user_id,
    )
    return {"data": run}


# static paths BEFORE `/relatorios/{run_id}`
@router.get("/relatorios/configuracao")
@access_tier("service")
async def ler_configuracao(caller: Caller = Depends(LER), client: Any = Depends(get_leads_client)) -> dict[str, Any]:
    _so_dono(caller)
    return {"data": await run_in_threadpool(servico.ler_config, client, _org(caller))}


# NOC-REMEDIATE[config-sem-tela]: the report-config screen is the frontend slice of leads-relatorios-CONTRACT.md section 9; tracked: the assistant frontend leads project -- 2026-12-11
@router.put("/relatorios/configuracao")
@access_tier("service")
async def gravar_configuracao(body: ConfigIn, caller: Caller = Depends(ESCREVER), client: Any = Depends(get_leads_client)) -> dict[str, Any]:
    _so_dono(caller)
    return {"data": await run_in_threadpool(_flat, servico.gravar_config, client, _org(caller), caller.user_id, body.model_dump(exclude_none=True))}


@router.get("/relatorios/reconciliacao")
@access_tier("service")
async def reconciliacao(
    caller: Caller = Depends(LER), client: Any = Depends(get_leads_client), de: str = Query(..., pattern=r"^\d{4}-\d{2}$"),
    ate: str = Query(..., pattern=r"^\d{4}-\d{2}$"),
) -> dict[str, Any]:
    """Computed closing vs the hand-made tabs for each month from `de` to `ate` (YYYY-MM). Owner-only: it exposes the sheet's figures."""
    _so_dono(caller)
    a0, m0, a1, m1 = int(de[:4]), int(de[5:]), int(ate[:4]), int(ate[5:])
    meses = [(a0 + (m0 - 1 + i) // 12, (m0 - 1 + i) % 12 + 1) for i in range((a1 - a0) * 12 + m1 - m0 + 1)]
    if not 1 <= len(meses) <= 36 or any(not 1 <= m <= 12 for _, m in meses):
        raise DomainError(422, "campo_invalido", "Intervalo de meses inválido (1 a 36 meses).")
    return {"data": await run_in_threadpool(servico.reconciliar, _fonte(client), _org(caller), meses)}


@router.get("/relatorios/{run_id}")
@access_tier("service")
async def obter_relatorio(run_id: UUID, caller: Caller = Depends(LER), client: Any = Depends(get_leads_client)) -> dict[str, Any]:
    run = await run_in_threadpool(servico.obter, client, _org(caller), str(run_id))
    if run is None:
        raise DomainError(404, "nao_encontrado", "Relatório não encontrado.")
    return {"data": run}


@router.get("/relatorios/{run_id}/exportar")
@access_tier("service")
async def exportar_relatorio(
    run_id: UUID, caller: Caller = Depends(LER), client: Any = Depends(get_leads_client), formato: Literal["xlsx", "pdf"] = Query("xlsx"),
) -> Response:
    run = await run_in_threadpool(servico.obter, client, _org(caller), str(run_id))
    if run is None:
        raise DomainError(404, "nao_encontrado", "Relatório não encontrado.")
    nome = f"leads-{run['kind']}-{run['periodo_inicio']}_{run['periodo_fim']}"
    if formato == "pdf":
        corpo, tipo = await run_in_threadpool(exportar.para_pdf, run), "application/pdf"
    else:
        corpo, tipo = await run_in_threadpool(exportar.para_xlsx, run), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return Response(content=corpo, media_type=tipo, headers={"Content-Disposition": f'attachment; filename="{nome}.{formato}"'})
