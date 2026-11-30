"""Work-queue HTTP surface -- `make_work_queue_router(cfg, auth_dependency, admin_dependency, front_access=..., ...)` at `/api/demandas`.

ACCESS TIER `org` (`make_router(tier="org", guard=auth_dependency)` + the module `ACCESS_TIER`): every route is org-scoped (a
foreign id is a 404) and FRENTE-gated: `front_access` is a FastAPI dependency the host builds over the access_fronts organ
(`require_front`); it resolves to a `FrontAccess` for the calling principal. Reads need `read` on the demand's frente, every
intent needs `write` (a triage that MOVES the demand needs `write` on both frentes); a list without a `frente` filter shows
only the frentes the caller may read. Unauthenticated is a strict 401 (the host's `auth_dependency`); a principal without the
frente is a strict 403 (`frente_negada`). The level settings' write additionally needs `admin_dependency`.

    GET   /niveis                    PATCH /niveis/{nivel} (admin)
    GET   /?frente=&situacao=&nivel=&responsavel_kind=&responsavel_id=&prazo_ate=&atrasadas=&page=&page_size=
    GET   /minhas                    the caller's own (same filters minus responsavel)
    GET   /diario?dia=YYYY-MM-DD     the diário de bordo of one local day (default: today)
    POST  /                          GET /{id}      GET /{id}/eventos
    POST  /{id}/triar | /atribuir | /reatribuir | /definir_proxima_acao | /aguardar_terceiro | /registrar_retorno
          | /cobrar_retorno | /concluir | /reabrir | /cancelar | /propor_agente

Envelopes `{"data": ...}` / `{"data": [...], "pagination": {"page", "page_size", "has_more"}}`. Handlers are plain `def`
(blocking PostgREST IO runs in the threadpool).
"""
from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any, Callable, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from noctusai_lib.api.access_tiers import make_router
from noctusai_lib.primitives.responses import success_response

from .access import NIVEL_READ, NIVEL_WRITE, FrontAccess
from .config import WorkQueueConfig, WorkQueueContext
from .errors import front_denied
from .schemas import (
    AtribuirBody,
    ConferirBody,
    DemandaBody,
    NivelPatch,
    PropostaBody,
    ProximaAcaoBody,
    RetornoBody,
    TriarBody,
)
from .service import MAX_PAGE, Principal, WorkQueueService

#: Every route is a customer's own org data, behind the host's license-gated `auth_dependency` (router-level guard).
ACCESS_TIER = "org"


def _gate(fa: FrontAccess, frente: str, nivel: str) -> None:
    if not fa.pode(frente, nivel):
        raise front_denied()


def make_work_queue_router(
    cfg: WorkQueueConfig,
    auth_dependency: Callable[..., Any],
    admin_dependency: Callable[..., Any],
    *,
    front_access: Callable[..., FrontAccess],
    resolve_context: Callable[[Any], WorkQueueContext],
    get_service: Callable[[WorkQueueContext], WorkQueueService],
    prefix: str = "/api/demandas",
    tags: Optional[list[str]] = None,
) -> APIRouter:
    """Build the work-queue router.

    Args:
        auth_dependency: the product's license-gated principal dependency (401 / 403 live there).
        admin_dependency: the org-admin gate (raises 403 for staff); only the level settings' write uses it.
        front_access: FastAPI dependency -> `FrontAccess` of the caller (host wires it over access_fronts' `require_front`;
            `access.allow_all_fronts` is the explicit `desligado` mode). Required: an omitted gate is never a pass.
        resolve_context: `auth_value -> WorkQueueContext(org_id, ator_kind, ator_id, is_admin)`.
        get_service: `ctx -> WorkQueueService` (the host builds it over its schema-scoped service-role client).
    """
    if front_access is None:
        raise ValueError("make_work_queue_router: front_access is required (use access.allow_all_fronts for 'desligado')")
    router = make_router(tier="org", guard=auth_dependency, prefix=prefix, tags=tags or ["demandas"])

    def ctx_dep(auth=Depends(auth_dependency)) -> WorkQueueContext:
        return resolve_context(auth)

    ctx_d = Depends(ctx_dep)
    fronts_d = Depends(front_access)
    admin = Depends(admin_dependency)

    def ator(ctx: WorkQueueContext) -> Principal:
        return Principal(ctx.ator_kind, ctx.ator_id)

    def svc(ctx: WorkQueueContext) -> WorkQueueService:
        return get_service(ctx)

    # ── levels ──
    @router.get("/niveis", name="demandas_niveis")
    def niveis_route(ctx: WorkQueueContext = ctx_d) -> dict:
        return success_response(svc(ctx).list_niveis(ctx.org_id))

    @router.patch("/niveis/{nivel}", name="demandas_nivel_update")
    def nivel_update_route(nivel: int, body: NivelPatch, _a=admin, ctx: WorkQueueContext = ctx_d) -> dict:
        patch = body.model_dump(exclude_unset=True)
        kw: dict[str, Any] = {"rotulo": patch.get("rotulo")}
        if "prazo_padrao_segundos" in patch:
            kw["prazo_padrao_segundos"] = patch["prazo_padrao_segundos"]
        return success_response(svc(ctx).definir_nivel(ctx.org_id, nivel, **kw))

    # ── lists ──
    def _list(ctx: WorkQueueContext, fa: FrontAccess, responsavel: Optional[Principal], frente: Optional[list[str]], situacao: str,
              nivel: Optional[int], prazo_ate: Optional[datetime], atrasadas: bool, page: int, page_size: int) -> dict:
        if frente:
            for f in frente:
                _gate(fa, f, NIVEL_READ)
            frentes: Optional[list[str]] = list(frente)
        else:
            allowed = fa.frentes(NIVEL_READ)
            frentes = None if allowed is None else sorted(allowed)
        rows, has_more = svc(ctx).listar(
            ctx.org_id, frentes=frentes, situacao=situacao, nivel=nivel, responsavel=responsavel, prazo_ate=prazo_ate,
            atrasadas=atrasadas, page=page, page_size=page_size,
        )
        return {"data": rows, "pagination": {"page": page, "page_size": page_size, "has_more": has_more}}

    @router.get("", name="demandas_list")
    def list_route(
        frente: Optional[list[str]] = Query(None),
        situacao: str = Query("abertas"),
        nivel: Optional[int] = Query(None, ge=1, le=4),
        responsavel_kind: Optional[str] = Query(None),
        responsavel_id: Optional[str] = Query(None, max_length=120),
        prazo_ate: Optional[datetime] = Query(None),
        atrasadas: bool = Query(False),
        page: int = Query(1, ge=1),
        page_size: int = Query(50, ge=1, le=MAX_PAGE),
        ctx: WorkQueueContext = ctx_d,
        fa: FrontAccess = fronts_d,
    ) -> dict:
        resp = Principal(responsavel_kind, responsavel_id) if responsavel_kind and responsavel_id else None
        return _list(ctx, fa, resp, frente, situacao, nivel, prazo_ate, atrasadas, page, page_size)

    @router.get("/minhas", name="demandas_minhas")
    def mine_route(
        frente: Optional[list[str]] = Query(None),
        situacao: str = Query("abertas"),
        nivel: Optional[int] = Query(None, ge=1, le=4),
        prazo_ate: Optional[datetime] = Query(None),
        atrasadas: bool = Query(False),
        page: int = Query(1, ge=1),
        page_size: int = Query(50, ge=1, le=MAX_PAGE),
        ctx: WorkQueueContext = ctx_d,
        fa: FrontAccess = fronts_d,
    ) -> dict:
        return _list(ctx, fa, ator(ctx), frente, situacao, nivel, prazo_ate, atrasadas, page, page_size)

    @router.get("/diario", name="demandas_diario")
    def diario_route(dia: Optional[date] = Query(None), ctx: WorkQueueContext = ctx_d, fa: FrontAccess = fronts_d) -> dict:
        service = svc(ctx)
        the_day = dia or service.dia_local(datetime.now(timezone.utc))
        allowed = fa.frentes(NIVEL_READ)
        rows = service.diario(ctx.org_id, the_day, frentes=None if allowed is None else sorted(allowed))
        return success_response({"dia": the_day.isoformat(), "eventos": rows})

    # ── one demand ──
    @router.post("", status_code=201, name="demandas_create")
    def create_route(body: DemandaBody, ctx: WorkQueueContext = ctx_d, fa: FrontAccess = fronts_d) -> dict:
        _gate(fa, body.frente, NIVEL_WRITE)
        data = body.model_dump(exclude={"responsavel"})
        resp = Principal(body.responsavel.kind, body.responsavel.id) if body.responsavel else None
        return success_response(svc(ctx).criar(ctx.org_id, data, ator=ator(ctx), responsavel=resp))

    def _load(ctx: WorkQueueContext, fa: FrontAccess, demanda_id: UUID, nivel: str) -> tuple[WorkQueueService, dict]:
        service = svc(ctx)
        row = service.get(ctx.org_id, demanda_id)
        _gate(fa, row["frente"], nivel)
        return service, row

    @router.get("/{demanda_id}", name="demandas_get")
    def get_route(demanda_id: UUID, ctx: WorkQueueContext = ctx_d, fa: FrontAccess = fronts_d) -> dict:
        return success_response(_load(ctx, fa, demanda_id, NIVEL_READ)[1])

    @router.get("/{demanda_id}/eventos", name="demandas_eventos")
    def events_route(demanda_id: UUID, ctx: WorkQueueContext = ctx_d, fa: FrontAccess = fronts_d) -> dict:
        service, _row = _load(ctx, fa, demanda_id, NIVEL_READ)
        return success_response(service.eventos(ctx.org_id, demanda_id))

    def _act(ctx: WorkQueueContext, fa: FrontAccess, demanda_id: UUID, evento: str, args: Optional[dict] = None) -> dict:
        service, _row = _load(ctx, fa, demanda_id, NIVEL_WRITE)
        return success_response(service.aplicar(ctx.org_id, evento, demanda_id, ator=ator(ctx), args=args or {}))

    @router.post("/{demanda_id}/triar", name="demandas_triar")
    def triar_route(demanda_id: UUID, body: TriarBody, ctx: WorkQueueContext = ctx_d, fa: FrontAccess = fronts_d) -> dict:
        args = body.model_dump(exclude_unset=True)
        if args.get("frente"):
            _gate(fa, args["frente"], NIVEL_WRITE)  # moving a demand INTO a frente needs write there too
        return _act(ctx, fa, demanda_id, "triada", args)

    @router.post("/{demanda_id}/atribuir", name="demandas_atribuir")
    def atribuir_route(demanda_id: UUID, body: AtribuirBody, ctx: WorkQueueContext = ctx_d, fa: FrontAccess = fronts_d) -> dict:
        return _act(ctx, fa, demanda_id, "atribuida", {"responsavel_kind": body.responsavel.kind, "responsavel_id": body.responsavel.id})

    @router.post("/{demanda_id}/reatribuir", name="demandas_reatribuir")
    def reatribuir_route(demanda_id: UUID, body: AtribuirBody, ctx: WorkQueueContext = ctx_d, fa: FrontAccess = fronts_d) -> dict:
        return _act(ctx, fa, demanda_id, "reatribuida", {"responsavel_kind": body.responsavel.kind, "responsavel_id": body.responsavel.id})

    @router.post("/{demanda_id}/definir_proxima_acao", name="demandas_proxima_acao")
    def proxima_route(demanda_id: UUID, body: ProximaAcaoBody, ctx: WorkQueueContext = ctx_d, fa: FrontAccess = fronts_d) -> dict:
        return _act(ctx, fa, demanda_id, "proxima_acao_definida", body.model_dump(exclude_unset=True))

    @router.post("/{demanda_id}/aguardar_terceiro", name="demandas_aguardar_terceiro")
    def aguardar_route(demanda_id: UUID, body: Optional[ConferirBody] = None, ctx: WorkQueueContext = ctx_d,
                       fa: FrontAccess = fronts_d) -> dict:
        return _act(ctx, fa, demanda_id, "aguardando_terceiro", (body or ConferirBody()).model_dump(exclude_unset=True))

    @router.post("/{demanda_id}/registrar_retorno", name="demandas_registrar_retorno")
    def retorno_route(demanda_id: UUID, body: RetornoBody, ctx: WorkQueueContext = ctx_d, fa: FrontAccess = fronts_d) -> dict:
        return _act(ctx, fa, demanda_id, "retorno_registrado", {"retorno": body.retorno})

    @router.post("/{demanda_id}/cobrar_retorno", name="demandas_cobrar_retorno")
    def cobrar_route(demanda_id: UUID, body: Optional[ConferirBody] = None, ctx: WorkQueueContext = ctx_d,
                     fa: FrontAccess = fronts_d) -> dict:
        return _act(ctx, fa, demanda_id, "retorno_cobrado", (body or ConferirBody()).model_dump(exclude_unset=True))

    @router.post("/{demanda_id}/concluir", name="demandas_concluir")
    def concluir_route(demanda_id: UUID, ctx: WorkQueueContext = ctx_d, fa: FrontAccess = fronts_d) -> dict:
        return _act(ctx, fa, demanda_id, "concluida")

    @router.post("/{demanda_id}/reabrir", name="demandas_reabrir")
    def reabrir_route(demanda_id: UUID, ctx: WorkQueueContext = ctx_d, fa: FrontAccess = fronts_d) -> dict:
        return _act(ctx, fa, demanda_id, "reaberta")

    @router.post("/{demanda_id}/cancelar", name="demandas_cancelar")
    def cancelar_route(demanda_id: UUID, ctx: WorkQueueContext = ctx_d, fa: FrontAccess = fronts_d) -> dict:
        return _act(ctx, fa, demanda_id, "cancelada")

    @router.post("/{demanda_id}/propor_agente", name="demandas_propor_agente")
    def propor_route(demanda_id: UUID, body: PropostaBody, ctx: WorkQueueContext = ctx_d, fa: FrontAccess = fronts_d) -> dict:
        return _act(ctx, fa, demanda_id, "proposta_agente", {"aprovacao_ref": body.aprovacao_ref})

    return router


__all__ = ["ACCESS_TIER", "make_work_queue_router"]
