"""`/api/clientes/...` — the card's data surface (lead-card-hub Phase 2).

Contract: `products/social-wiring/projects/lead-card-hub-p2-PROJECT.md` §3.
Envelope conventions (house, contract §3): list responses are
`{"items": [...], "total": n}`; errors go through `AppException` ->
`{"error": {"code", "message"}}`, never `{"detail": ...}`. All routes are
org-scoped (`Depends(get_current_user_org)`) and auth-required.

🔴 ROUTE-ORDERING HAZARD, cross-router (mirrors
`app/routers/clientes_router.py`'s own `/revisao`-before-`/{cliente_id}`
note, generalised across routers): `GET/POST /api/clientes/tags` is a
literal 1-segment path structurally identical to `clientes_router.py`'s
bare `/{cliente_id}` — FastAPI/Starlette match routes by PATH SHAPE
first (plain-string param converters, no automatic UUID regex), so
whichever router mounts FIRST in `app/main.py`'s `MODULES` assembly
order wins that shape for EVERY request matching it. `app/main.py`
places `_card_hub` BEFORE `_register_media_wiring` for exactly this
reason — see that file's comment. Every other path in this router is
disambiguated by segment COUNT or a distinct 2nd-segment literal
(`/{id}/timeline`, `/{id}/notas`, `/documentos/tipos`, ...), so no other
ordering constraint applies within this file.
"""
from __future__ import annotations
import anyio

import logging
from typing import Any, Optional
from uuid import UUID

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    Response,
    UploadFile,
)

from starlette.concurrency import run_in_threadpool

from noctusai_lib.api.access_tiers import access_tier
from noctusai_lib.api.auth.session import is_org_admin_for, require_org_admin_for
from noctusai_lib.domain.card_hub import CardHubContext, card_hub_routers

from app.dependencies import get_core_client, get_current_user_org

from app.modules.card_hub import agendamentos_service as agenda_svc
from app.modules.card_hub import certidoes_matriz_service as certidoes_matriz_svc
from app.modules.card_hub import certidoes_matriz_linhas_service as certidoes_matriz_linhas_svc
from app.modules.card_hub import compradores_service as compradores_svc
from app.modules.card_hub import conjuge_da_certidao_service as conjuge_certidao_svc
from app.modules.card_hub import contratos_service as contratos_svc
from app.modules.card_hub import documento_checklist_service as doc_checklist_svc
from app.modules.card_hub import documentos_service as docs_svc
from app.modules.card_hub import empresas_service as empresas_svc
from app.modules.card_hub import financiamento_service as financiamento_svc
from app.modules.card_hub import identidade_extracao_service as identidade_svc
from app.modules.card_hub.extracao import registry as extracao_registry
from app.modules.card_hub.conversa_router import router as conversa_router
from app.modules.card_hub import negociacao_estruturada_service as neg_estruturada_svc
from app.modules.card_hub import negociacao_extracao_service as negociacao_extracao_svc
from app.modules.card_hub import negociacao_service as negociacao_svc
from app.modules.card_hub.assinatura_router import router as assinatura_router
from app.modules.card_hub.auth import auth_parts
from app.modules.card_hub.contrato_aditivo.router import router as contrato_aditivo_router
from app.modules.card_hub.contrato_gerador.router import (
    router as contrato_gerador_router,
)
from app.modules.card_hub.certidoes_partes_router import (
    router as certidoes_partes_router,
)
from app.modules.card_hub.roteiros_router import router as roteiros_feedback_router
from app.modules.card_hub.antigos_proprietarios_router import (
    router as antigos_proprietarios_router,
)
from app.modules.card_hub.partes_router import router as partes_router
from app.modules.card_hub.contrato_imobiliaria_router import (
    router as contrato_imobiliaria_router,
)
from app.modules.card_hub.propostas.router import router as propostas_router
from app.modules.card_hub.contrato_testemunhas_router import (
    router as contrato_testemunhas_router,
)
from app.modules.card_hub.negociacao_estruturada_router import (
    router as negociacao_estruturada_router,
)
from app.modules.card_hub.negocio_fechamento_router import router as negocio_fechamento_router
from app.modules.card_hub.partes_schemas import ConjugeDaCertidaoBody, ParteCreateBody
from app.modules.card_hub import roteiro_erros
from app.modules.card_hub.roteiro_schemas import (
    RoteiroCreateBodyV2,
    RoteiroPatchBodyV2,
    VisitaReagendarBody,
)
from app.modules.card_hub.roteiros_papeis import Ator, ator_da_requisicao
from app.modules.card_hub.proveniencia.router import router as proveniencia_router
from app.modules.card_hub import roteiro_pdf_service as roteiro_pdf_svc
from app.modules.imovel_hub import campos_extraidos_service as campos_extraidos_svc
from app.modules.card_hub import roteiros_service as roteiros_svc
from app.modules.card_hub import services as svc
from app.modules.card_hub.config import CARD_HUB
from app.modules.card_hub.deps import (
    get_card_hub_client,
    get_cep_lookup_adapter,
    get_conflict_notification_service,
    get_identity_extractor_factory,
    get_storage_backend,
)
from app.modules.empresas.deps import (
    BUCKET as _EMPRESAS_BUCKET,
    get_storage_backend as get_empresas_storage_backend,
)
from app.modules.card_hub.schemas import (
    ContratoPatchBody,
    EmpresaManualCreateBody,
    EmpresaParticipacaoDecisaoBody,
    EmpresaParticipacaoEditBody,
    FinanciamentoPatchBody,
    LinhaMatrizCreateBody,
    LinhaMatrizPatchBody,
    NegociacaoDefaultsPatchBody,
    NegociacaoPatchBody,
    AgendamentoCreateBody,
    AgendamentoPatchBody,
    DecidirConflitoBody,
    DocumentoChecklistPatchBody,
    ExtracaoSugestaoBody,
    ParteContratoPatchBody,
    PartePapelPatchBody,
    EspecificacoesBody,
    ProcessoLegadoBody,
    ResolverConflitoNegociacaoBody,
    RoteiroOrdemBody,
    VisitaCreateBody,
    VisitaPatchBody,
    VisitaPropostaBody,
)

router = APIRouter(prefix="/api/clientes", tags=["card_hub"])
logger = logging.getLogger(__name__)

# 🔴 THE ONE INCLUDE LINE — migration 108's parcelas/favorecidos/
# intermediários routes. See `negociacao_estruturada_router.py`'s own
# docstring for why they live in a separate file rather than growing this
# already-1300-line one, and why this is additive (no other line in this
# file changes for it).
router.include_router(negociacao_estruturada_router)
# Deal closing, sinal payment confirm/estorno, distrato (migration negocio_fechamento) — .../negocio[...].
router.include_router(negocio_fechamento_router)
# F5 — contract generation (GET .../contratos/{id}/geracao, POST .../gerar).
router.include_router(contrato_gerador_router)
# Aditivos (migration 193) — .../contratos/{id}/aditivos[...].
router.include_router(contrato_aditivo_router)
# Contract signing (migration 134) — .../contratos/{id}/assinatura[/cancelar].
# The webhook (§3.4) is NOT here — see `assinatura_router.py`'s own docstring.
router.include_router(assinatura_router)
# Per-contract witness selection (migration 168) — .../contratos/{id}/testemunhas.
router.include_router(contrato_testemunhas_router)
# Per-contract signing-company choice (migration 215) — .../contratos/{id}/imobiliaria.
router.include_router(contrato_imobiliaria_router)
router.include_router(propostas_router)
# atendimento-partes-imoveis (CONTRACT §10): all-parties surface
# (`.../partes`, `.../partes/lookup`) and per-party certidões
# (`.../certidoes/partes…`). Literal ≥3-segment paths with a distinct 2nd
# segment — no collision with `/{cliente_id}` or `/tags`.
router.include_router(partes_router)
router.include_router(certidoes_partes_router)
router.include_router(antigos_proprietarios_router)
# WhatsApp conversation + document request/triage (CONTRACT §2) — .../conversa[...], .../documentos/a-classificar.
router.include_router(conversa_router)
# Roteiro feedback (migration 219) — .../roteiros/{id}/feedback|visitadas.
router.include_router(roteiros_feedback_router)

#: Shared with the included routers — see `card_hub/auth.py`.
_auth_parts = auth_parts


# ─── The seed card hub (`noctusai_lib.domain.card_hub`) ─────────────────
#
# The card's generic routes (tags, tipos, timeline, notas, cliente<->tags,
# membros, checklist extras, checklists, documentos, acessos, card) are the
# seed router factory's, bound to `CARD_HUB`. They arrive as two routers
# (collection = literal paths, entity = `/{cliente_id}/...`), but this
# product's own routes sit BETWEEN them — so rather than mounting the two
# wholesale (which would reorder the `/api/clientes*` route table), each
# factory route is `_splice`d into `router` at the exact position its
# hand-written predecessor held. Route order, names, operation ids, paths,
# methods and status codes are therefore unchanged.
#
# 🔴 NOT spliced: the factory's `upload_documento_route`. This product's
# upload does two things the factory's cannot: it enforces
# `documentos_service.MAX_UPLOAD_BYTES` read at CALL time (the shim passes it
# as `max_bytes=`), and it queues the identity extraction with the
# per-request, DI-overridable extractor factory. It stays below, local.
# Every other factory route MUST be spliced — `_assert_all_spliced()` at the
# bottom of this file refuses an import that dropped one.


def _card_hub_context(auth: tuple, db: Any) -> CardHubContext:
    user, org_id = _auth_parts(auth)
    return CardHubContext(db=db, org_id=org_id, user_id=getattr(user, "id", None))


def _reverter_documento_removido(ctx: CardHubContext, cliente_id: UUID, documento_id: UUID) -> None:
    """F80 — deleting a document undoes the values its extraction wrote onto
    the cliente by machine (`identidade_svc.reverter_aplicados_do_documento`).
    Logged, never raised: the delete itself already succeeded and is the
    LGPD-relevant act; a failed revert must not turn it into a 500."""
    try:
        identidade_svc.reverter_aplicados_do_documento(
            ctx.db, ctx.org_id, cliente_id, documento_id
        )
    except Exception:
        logger.exception(
            "documento %s removido, mas reverter os valores que ele aplicou "
            "ao cliente %s falhou", documento_id, cliente_id,
        )


def _documento_delete_hook():
    return _reverter_documento_removido


_collection_router, _entity_router = card_hub_routers(
    CARD_HUB,
    auth_dependency=get_current_user_org,
    resolve_context=_card_hub_context,
    get_db=get_card_hub_client,
    get_storage=get_storage_backend,
    prefix="/api/clientes",
    tags=["card_hub"],
    documento_delete_hook=_documento_delete_hook,
)
_LOCAL_OVERRIDES = frozenset({"upload_documento_route"})
_factory_routes = {
    route.name: route
    for route in (*_collection_router.routes, *_entity_router.routes)
    if route.name not in _LOCAL_OVERRIDES
}


def _splice(*names: str) -> None:
    """Append these factory routes to `router`, in order, here."""
    for name in names:
        router.routes.append(_factory_routes.pop(name))


def _assert_all_spliced() -> None:
    if _factory_routes:
        raise RuntimeError(
            "card_hub router: seed factory routes never spliced into "
            f"/api/clientes: {sorted(_factory_routes)} — splice each one where "
            "it belongs, or declare it in _LOCAL_OVERRIDES with a reason."
        )


# ─── Tags · tipos · timeline · notas · cliente<->tags · membros (seed) ──
#
# `/tags` and `/documentos/tipos` are the literal paths — see the module
# docstring's route-ordering hazard; they stay FIRST among this file's own
# routes, exactly where they always were.

_splice(
    "list_tags_route",
    "create_tag_route",
    "update_tag_route",
    "delete_tag_route",
    "list_tipos_documento_route",
    "get_timeline_route",
    "create_nota_route",
    "update_nota_route",
    "delete_nota_route",
    "set_cliente_tags_route",
    "get_membros_route",
    "set_membros_route",
)


# ─── Documento checklist (migration 067) ────────────────────────────────
#
# The item LIST is canonical and lives in `documento_checklist_service.ITENS`;
# only the ticks are per-client. So there is no create/delete here — you cannot
# add an item to a checklist that is the same for everyone by definition. Two
# routes is the whole surface: read the six, toggle one.


@router.get("/{cliente_id}/documento-checklist")
def list_documento_checklist_route(
    cliente_id: UUID,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    _user, org_id = _auth_parts(auth)
    return doc_checklist_svc.listar(client, org_id, cliente_id)


@router.patch("/{cliente_id}/documento-checklist/{item_key}")
def patch_documento_checklist_route(
    cliente_id: UUID,
    item_key: str,
    body: DocumentoChecklistPatchBody,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    user, org_id = _auth_parts(auth)
    try:
        return doc_checklist_svc.marcar(
            client,
            org_id,
            cliente_id,
            item_key,
            concluido=body.concluido,
            user_id=getattr(user, "id", None),
        )
    except KeyError:
        # An unknown key is a client bug, not a missing resource: the six are
        # a closed set the caller can read from the GET above.
        raise HTTPException(
            status_code=422,
            detail=(
                f"item_key must be one of {list(doc_checklist_svc.ITEM_KEYS)}, "
                f"got {item_key!r}"
            ),
        )


# ─── Contract completeness (migration 110) ───────────────────────────────
#
# A stricter question than the Documentos checklist above — see
# `documento_checklist_service.completude_contratual`'s own docstring for
# why it is a separate function rather than another checklist item. Read
# only: there is nothing to PATCH here, the missing fields are the same
# `clientes` / `documento-checklist` columns every other route already
# writes.


@router.get("/{cliente_id}/qualificacao-completude")
def get_qualificacao_completude_route(
    cliente_id: UUID,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    _user, org_id = _auth_parts(auth)
    return doc_checklist_svc.completude_contratual(client, org_id, cliente_id)


# ─── Checklist extras (migration 083) ───────────────────────────────────
#
# The OTHER half of the same on-screen surface. Where the block above has no
# create/delete — the mandatory list is the same for everyone and lives in code
# — these lines are authored per client and so carry the full CRUD the other
# half deliberately lacks. Two route groups rather than one polymorphic set,
# because the two are not variants of one resource: one is a tick against a
# code-owned definition, the other is a row somebody wrote.
#
# `tipo` mismatches come back as 422, matching
# `patch_documento_checklist_route`'s answer to an unknown `item_key` — the
# frontend drives both halves from one component and should not need two
# mappings for "you sent the wrong shape".


_splice(
    "list_checklist_extras_route",
    "create_checklist_extra_route",
    "patch_checklist_extra_route",
    "delete_checklist_extra_route",
    "upload_checklist_extra_documento_route",
    "delete_checklist_extra_documento_route",
)


# ─── Agendamentos (migration 061 — many per atendimento) ────────────────
#
# Mounted under `/api/clientes/{cliente_id}` even though an agendamento belongs
# to an ATENDIMENTO, because the card is the person and reads across all of
# their atendimentos. Every route proves the row belongs to this cliente before
# touching it — an id alone must never be enough to edit someone else's.


@router.get("/{cliente_id}/agendamentos")
def list_agendamentos_route(
    cliente_id: UUID,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    _user, org_id = _auth_parts(auth)
    return agenda_svc.listar(client, org_id, cliente_id)


@router.post("/{cliente_id}/agendamentos", status_code=201)
def create_agendamento_route(
    cliente_id: UUID,
    body: AgendamentoCreateBody,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    _user, org_id = _auth_parts(auth)
    # `AmbiguousAtendimento` is an AppException and carries its own 409 +
    # structured details, so there is nothing to translate here.
    return agenda_svc.criar(
        client,
        org_id,
        cliente_id,
        quando=body.quando,
        tipo=body.tipo,
        nota=body.nota,
        lembrete_minutos_antes=body.lembrete_minutos_antes,
        atendimento_id=body.atendimento_id,
    )


@router.patch("/{cliente_id}/agendamentos/{agendamento_id}")
def patch_agendamento_route(
    cliente_id: UUID,
    agendamento_id: UUID,
    body: AgendamentoPatchBody,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    _user, org_id = _auth_parts(auth)
    updates = body.model_dump(mode="json", exclude_unset=True)
    return agenda_svc.atualizar(
        client,
        org_id,
        cliente_id,
        agendamento_id,
        quando=updates.get("quando", ...),
        tipo=updates.get("tipo", ...),
        nota=updates.get("nota", ...),
        lembrete_minutos_antes=updates.get("lembrete_minutos_antes", ...),
    )


@router.delete("/{cliente_id}/agendamentos/{agendamento_id}", status_code=204)
def delete_agendamento_route(
    cliente_id: UUID,
    agendamento_id: UUID,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
):
    # No `-> None` annotation: FastAPI turns a return annotation into a
    # response model, and a 204 must not declare a body. Same shape as every
    # other 204 in this router.
    _user, org_id = _auth_parts(auth)
    agenda_svc.remover(client, org_id, cliente_id, agendamento_id)


# ─── Roteiros e visitas (migration 082) ─────────────────────────────────
#
# Mounted under `/api/clientes/{cliente_id}` for the same reason agendamentos
# are: a roteiro belongs to an ATENDIMENTO, but the card is the person and
# reads across all of their atendimentos. Every route proves the row belongs to
# this cliente before touching it — and a visita route proves BOTH legs, so
# reaching a visita through someone else's roteiro id fails exactly as reaching
# the roteiro itself would.


_ORG_TIER_ROTEIROS = "org-scoped via get_current_user_org; cliente ownership proven in the service"


def _ator_roteiros(client: Any, auth: tuple, org_id: UUID, request: Request) -> Ator:
    """The caller as the roteiro rules see it (CONTRACT roteiro-ciclo §2: `permissoes` is computed by the SERVER)."""
    return ator_da_requisicao(client, get_core_client(), auth, org_id, request)


@router.get("/{cliente_id}/roteiros")
@access_tier("org", reason=_ORG_TIER_ROTEIROS)
def list_roteiros_route(
    cliente_id: UUID,
    request: Request,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    _user, org_id = _auth_parts(auth)
    return roteiros_svc.listar(
        client, org_id, cliente_id, ator=_ator_roteiros(client, auth, org_id, request)
    )


@router.post("/{cliente_id}/roteiros", status_code=201)
@access_tier("org", reason=_ORG_TIER_ROTEIROS)
def create_roteiro_route(
    cliente_id: UUID,
    body: RoteiroCreateBodyV2,
    request: Request,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    """R2 — a DRAFT. No funil move (it moves on `.../gerar`)."""
    _user, org_id = _auth_parts(auth)
    # `AmbiguousAtendimento` is an AppException carrying its own 409, and an
    # unknown código raises `NotFoundError` from `ensure_imovel` — both already
    # structured, so there is nothing to translate here.
    return roteiros_svc.criar(
        client,
        org_id,
        cliente_id,
        imoveis=body.imoveis,
        titulo=body.titulo,
        atendimento_id=body.atendimento_id,
        data_visita=body.data_visita,
        usuario_id=getattr(_user, "id", None),
        hora_visita=body.hora_visita,
        ator=_ator_roteiros(client, auth, org_id, request),
    )


@router.patch("/{cliente_id}/roteiros/{roteiro_id}")
@access_tier("org", reason=_ORG_TIER_ROTEIROS)
def patch_roteiro_route(
    cliente_id: UUID,
    roteiro_id: UUID,
    body: RoteiroPatchBodyV2,
    request: Request,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    _user, org_id = _auth_parts(auth)
    updates = body.model_dump(mode="json", exclude_unset=True)
    return roteiros_svc.atualizar(
        client,
        org_id,
        cliente_id,
        roteiro_id,
        titulo=updates.get("titulo", ...),
        data_visita=updates.get("data_visita", ...),
        hora_visita=updates.get("hora_visita", ...),
        ator=_ator_roteiros(client, auth, org_id, request),
    )


@router.delete("/{cliente_id}/roteiros/{roteiro_id}", status_code=204)
@access_tier("org", reason=_ORG_TIER_ROTEIROS)
def delete_roteiro_route(
    cliente_id: UUID,
    roteiro_id: UUID,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
):
    user, org_id = _auth_parts(auth)
    # `usuario_id` is threaded because deleting a roteiro can WITHDRAW an
    # accepted proposta and clear the deal's imóvel — a provenance-bearing
    # write, not a bare tombstone.
    roteiros_svc.remover(
        client, org_id, cliente_id, roteiro_id, usuario_id=getattr(user, "id", None)
    )


@router.put("/{cliente_id}/roteiros/{roteiro_id}/ordem")
@access_tier("org", reason=_ORG_TIER_ROTEIROS)
def reorder_roteiro_route(
    cliente_id: UUID,
    roteiro_id: UUID,
    body: RoteiroOrdemBody,
    request: Request,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    _user, org_id = _auth_parts(auth)
    return roteiros_svc.reordenar(
        client, org_id, cliente_id, roteiro_id, body.visita_ids,
        ator=_ator_roteiros(client, auth, org_id, request),
    )


@router.post("/{cliente_id}/roteiros/{roteiro_id}/gerar")
@access_tier("org", reason=_ORG_TIER_ROTEIROS)
def gerar_roteiro_route(
    cliente_id: UUID,
    roteiro_id: UUID,
    request: Request,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    """R8 — draft -> gerado, atomically (status + lead link); the funil move rides along under `funil`."""
    user, org_id = _auth_parts(auth)
    return roteiros_svc.gerar(
        client, org_id, cliente_id, roteiro_id,
        usuario_id=getattr(user, "id", None),
        ator=_ator_roteiros(client, auth, org_id, request),
    )


@router.post("/{cliente_id}/roteiros/{roteiro_id}/reabrir")
@access_tier("org", reason=_ORG_TIER_ROTEIROS + "; reopen needs owner/admin/supervisor (403 sem_permissao_reabrir)")
def reabrir_roteiro_route(
    cliente_id: UUID,
    roteiro_id: UUID,
    request: Request,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    """R9 — gerado -> rascunho; supervisors, owners and admins, only while no visita has an outcome."""
    _user, org_id = _auth_parts(auth)
    return roteiros_svc.reabrir(
        client, get_core_client(), org_id, cliente_id, roteiro_id,
        ator=_ator_roteiros(client, auth, org_id, request),
    )


@router.get("/{cliente_id}/roteiros/{roteiro_id}/pdf")
@access_tier("org", reason=_ORG_TIER_ROTEIROS)
async def roteiro_pdf_route(
    cliente_id: UUID,
    roteiro_id: UUID,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> Response:
    """The cronograma, one imóvel per page, in visiting order.

    GERADO roteiros only (R10): a draft is 409 `roteiro_rascunho` — the FE never offers the button, the server
    refuses too. `Response` with explicit bytes rather than `StreamingResponse`: the whole
    document is built in memory anyway (it is a handful of text pages), so
    streaming would add a generator and remove the Content-Length.
    """
    _user, org_id = _auth_parts(auth)
    cliente = svc.ensure_cliente(client, org_id, cliente_id)
    roteiro = (await anyio.to_thread.run_sync(lambda: roteiros_svc.obter(client, org_id, cliente_id, roteiro_id)))
    if roteiro.get("status") != roteiros_svc.STATUS_GERADO:
        raise roteiro_erros.roteiro_rascunho_pdf()
    visitas = roteiro.get("visitas") or []
    # Photo download is blocking httpx I/O — off the event loop.
    fotos_por_codigo = await run_in_threadpool(
        roteiro_pdf_svc.carregar_fotos,
        [v["imovel"] for v in visitas if v.get("imovel")],
    )
    pdf = roteiro_pdf_svc.gerar(
        roteiro,
        cliente_nome=cliente.get("nome_oficial") or cliente.get("nome"),
        fotos_por_codigo=fotos_por_codigo,
    )
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="{roteiro_pdf_svc.nome_arquivo(roteiro)}"'
            )
        },
    )


@router.post("/{cliente_id}/roteiros/{roteiro_id}/visitas", status_code=201)
@access_tier("org", reason=_ORG_TIER_ROTEIROS)
def create_visita_route(
    cliente_id: UUID,
    roteiro_id: UUID,
    body: VisitaCreateBody,
    request: Request,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    _user, org_id = _auth_parts(auth)
    return roteiros_svc.adicionar_visita(
        client, org_id, cliente_id, roteiro_id, body.codigo,
        ator=_ator_roteiros(client, auth, org_id, request),
    )


@router.patch("/{cliente_id}/roteiros/{roteiro_id}/visitas/{visita_id}")
@access_tier("org", reason=_ORG_TIER_ROTEIROS)
def patch_visita_route(
    cliente_id: UUID,
    roteiro_id: UUID,
    visita_id: UUID,
    body: VisitaPatchBody,
    request: Request,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    """R11 — returns the full Roteiro."""
    user, org_id = _auth_parts(auth)
    updates = body.model_dump(mode="json", exclude_unset=True)
    return roteiros_svc.atualizar_visita(
        client,
        org_id,
        cliente_id,
        roteiro_id,
        visita_id,
        status=updates.get("status", ...),
        observacao=updates.get("observacao", ...),
        cancelada_por=updates.get("cancelada_por", ...),
        cancelada_motivo=updates.get("cancelada_motivo", ...),
        horario=updates.get("horario", ...),
        usuario_id=getattr(user, "id", None),
        ator=_ator_roteiros(client, auth, org_id, request),
    )


@router.post("/{cliente_id}/roteiros/{roteiro_id}/visitas/{visita_id}/reagendar", status_code=201)
@access_tier("org", reason=_ORG_TIER_ROTEIROS)
def reagendar_visita_route(
    cliente_id: UUID,
    roteiro_id: UUID,
    visita_id: UUID,
    body: VisitaReagendarBody,
    request: Request,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    """R12 — the visita becomes `reagendada` (neutral) and a NEW rascunho roteiro carries its imóvel."""
    user, org_id = _auth_parts(auth)
    return roteiros_svc.reagendar(
        client, org_id, cliente_id, roteiro_id, visita_id,
        data_visita=body.data_visita,
        hora_visita=body.hora_visita,
        usuario_id=getattr(user, "id", None),
        ator=_ator_roteiros(client, auth, org_id, request),
    )


@router.patch("/{cliente_id}/roteiros/{roteiro_id}/visitas/{visita_id}/proposta")
@access_tier("org", reason=_ORG_TIER_ROTEIROS)
def patch_visita_proposta_route(
    cliente_id: UUID,
    roteiro_id: UUID,
    visita_id: UUID,
    body: VisitaPropostaBody,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    """Record a proposta on a visita, and its acceptance.

    🔴 A SEPARATE ROUTE FROM THE VISITA PATCH, matching migration 104's
    separation of the two axes. Accepting here is what writes
    `atendimento_negociacao.imovel_codigo` — the property the contract
    automation is about — so it refuses rather than guesses when the deal
    already names a different imóvel, and unwinds the deal when an acceptance
    is undone. `roteiros_service.registrar_proposta` carries the rules (and R13:
    409 `roteiro_rascunho` on a draft).

    `model_dump(exclude_unset=True)` and the `...` sentinel: `false` is a real
    value (undo), so ABSENCE is the only thing that can mean "leave alone".
    """
    user, org_id = _auth_parts(auth)
    updates = body.model_dump(mode="json", exclude_unset=True)
    return roteiros_svc.registrar_proposta(
        client,
        org_id,
        cliente_id,
        roteiro_id,
        visita_id,
        proposta=updates.get("proposta", ...),
        aceita=updates.get("aceita", ...),
        usuario_id=getattr(user, "id", None),
    )


@router.delete("/{cliente_id}/roteiros/{roteiro_id}/visitas/{visita_id}")
@access_tier("org", reason=_ORG_TIER_ROTEIROS)
def delete_visita_route(
    cliente_id: UUID,
    roteiro_id: UUID,
    visita_id: UUID,
    request: Request,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    """R7 — 200 with the full Roteiro (every autosave answers with it)."""
    user, org_id = _auth_parts(auth)
    return roteiros_svc.remover_visita(
        client,
        org_id,
        cliente_id,
        roteiro_id,
        visita_id,
        usuario_id=getattr(user, "id", None),
        ator=_ator_roteiros(client, auth, org_id, request),
    )


# ─── Checklists ─────────────────────────────────────────────────────────


_splice(
    "list_checklists_route",
    "create_checklist_route",
    "update_checklist_route",
    "delete_checklist_route",
    "create_checklist_item_route",
    "update_checklist_item_route",
    "delete_checklist_item_route",
)


# ─── Documentos (LGPD) ──────────────────────────────────────────────────


_splice(
    "list_documentos_route",
)


# 🔴 Local, not the factory's — see `_LOCAL_OVERRIDES` above.
@router.post("/{cliente_id}/documentos", status_code=201)
async def upload_documento_route(
    cliente_id: UUID,
    background: BackgroundTasks,
    file: UploadFile = File(...),
    tipo_documento: str = Form(...),
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
    storage=Depends(get_storage_backend),
    extractor_factory=Depends(get_identity_extractor_factory),
    notification_service=Depends(get_conflict_notification_service),
    cep_lookup=Depends(get_cep_lookup_adapter),
) -> dict:
    user, org_id = _auth_parts(auth)
    data = await file.read()
    documento = await docs_svc.upload_documento(
        client,
        storage,
        org_id,
        cliente_id,
        filename=file.filename or "arquivo",
        content_type=file.content_type or "application/octet-stream",
        data=data,
        tipo_documento=tipo_documento,
        enviado_por=getattr(user, "id", None),
    )

    # An identity document gets its birthdate read AFTER the response. The
    # ladder's vision rung takes seconds to tens of seconds, so doing it inline
    # would make a successful upload feel broken and would couple it to an LLM
    # provider being reachable. The upload is already committed and stamped
    # `extracao_status='pendente'`; the job only ever moves that forward.
    if identidade_svc.deve_extrair(tipo_documento):
        # NOC-REMEDIATE[extracao-orcamento-cobertura]: direct background.add_task, not the seed organ's Enqueuer (disparar_apos_upload); the processos slice wires uploads through the Enqueuer — 2026-12-11
        background.add_task(
            extracao_registry.extrair,
            tipo_documento,
            client,
            storage,
            org_id,
            cliente_id,
            UUID(documento["id"]),
            extractor_factory=extractor_factory,
            notification_service=notification_service,
            cep_lookup=cep_lookup,
        )
    return documento


@router.post("/{cliente_id}/documentos/{documento_id}/extrair")
def reextrair_documento_route(
    cliente_id: UUID,
    documento_id: UUID,
    background: BackgroundTasks,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
    storage=Depends(get_storage_backend),
    extractor_factory=Depends(get_identity_extractor_factory),
    notification_service=Depends(get_conflict_notification_service),
    cep_lookup=Depends(get_cep_lookup_adapter),
) -> dict:
    """Re-queue extraction for a document that was never read, or whose
    reading ended in `erro`.

    See `documentos_service.reextrair_documento` for the full contract
    (refusals, and why `extracao_tentativas` is not reset). The background
    task scheduled below is the SAME call `upload_documento_route` schedules
    for a brand-new upload — this is a re-run of that job, not a second
    implementation of it.
    """
    _user, org_id = _auth_parts(auth)
    documento = docs_svc.reextrair_documento(client, org_id, cliente_id, documento_id)
    # NOC-REMEDIATE[extracao-orcamento-cobertura]: direct background.add_task, not the seed organ's Enqueuer (disparar_apos_upload); the processos slice wires uploads through the Enqueuer — 2026-12-11
    background.add_task(
        extracao_registry.extrair,
        documento["tipo_documento"],
        client,
        storage,
        org_id,
        cliente_id,
        documento_id,
        extractor_factory=extractor_factory,
        notification_service=notification_service,
        cep_lookup=cep_lookup,
    )
    return documento


_splice(
    "get_documento_url_route",
    "delete_documento_route",
)


# ─── Extraction suggestions (migration 069) ─────────────────────────────
#
# A low-confidence read is a QUESTION, not a fact, so both answers are explicit
# routes. There is deliberately no "apply all suggestions" convenience: the
# whole reason these values are not already on the record is that a person has
# to look at each one.


@router.post("/{cliente_id}/documentos/{documento_id}/extracao/confirmar")
def confirmar_extracao_route(
    cliente_id: UUID,
    documento_id: UUID,
    body: Optional[ExtracaoSugestaoBody] = None,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    """Accept a machine-read value onto the client record.

    422 when a first-writer-wins field is already filled — two operators on
    the same card otherwise race and the loser silently overwrites the winner.
    A document-owned field (`nome_oficial`) has no such conflict: the newer
    reading is meant to win, and the one it replaces is still on its own
    document row.
    """
    user, org_id = _auth_parts(auth)
    resultado = identidade_svc.confirmar_sugestao(
        client, org_id, cliente_id, documento_id,
        item_key=body.item_key if body else None,
        user_id=getattr(user, "id", None),
    )
    from app.services import documento_intake_service

    documento_intake_service.marcar_verificado(client, org_id, cliente_id, documento_id)  # a person vouched: no longer a bare WhatsApp read
    return resultado


@router.post("/{cliente_id}/documentos/{documento_id}/extracao/descartar")
def descartar_extracao_route(
    cliente_id: UUID,
    documento_id: UUID,
    body: Optional[ExtracaoSugestaoBody] = None,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    """Turn a suggestion down so the card stops offering it.

    The extracted value is kept — this records a judgement about the read, it
    does not erase what was read.

    Discarding is per DOCUMENT: it stops every field this document suggested,
    not just the one named. See `descartar_sugestao` for why that is the
    correct scope rather than an oversight.
    """
    user, org_id = _auth_parts(auth)
    return identidade_svc.descartar_sugestao(
        client, org_id, cliente_id, documento_id,
        item_key=body.item_key if body else None,
        user_id=getattr(user, "id", None),
    )


# ─── Admin-adjudicated field conflicts (migration 138) ─────────────────
#
# Any CAMPOS-driven extraction (identity documents here, matrícula
# qualification in `app.modules.matriculas`) that disagrees with an
# existing `clientes` value lands here instead of silently applying or
# silently skipping — see `identidade_extracao_service.aplicar_campos_ao
# _cliente` / `.resolver_conflito`.


@router.get("/conflitos")
def listar_conflitos_route(
    cliente_id: Optional[UUID] = Query(
        None,
        description=(
            "Scope to one person's pending conflicts (the card's own "
            "admin-confirmation notice — see `DadosPessoaisForm`). Omitted: "
            "every pending conflict in the org, the org-wide admin queue."
        ),
    ),
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> list:
    """Every pending field conflict in the org — the admin's queue. Each
    row carries `valor_anterior` (typed/prior) beside `valor_proposto`
    (extracted, or a human's edit of a document-sourced field — migration
    138's reverse direction, `clientes_service.update_cliente`'s
    admin-confirmation gate) plus `origem_proposto` — the comparison an
    admin needs to decide without opening anything else. Read-only; not
    admin-gated (same posture `documento-retencao`'s READ half takes —
    seeing what's pending is not the sensitive half, deciding it is).

    🔴 RESOLVE-ON-READ (owner directive, 2026-09-29 follow-up): before
    listing, every conflict in scope is re-consulted against `divergencia_
    resolucao` — a divergence the resolver can now settle (a policy that
    was thin-sampled/unmeasured when it first opened, a corroborating
    third document that has since landed) is applied and marked
    `resolvido_automatico` instead of sitting `pendente` forever waiting
    for a human who may never need to look at it. Never blocks the read on
    failure of an individual row — `backfill_resolver_conflitos_pendentes`
    itself already tolerates a still-ambiguous row by leaving it untouched."""
    _user, org_id = _auth_parts(auth)
    identidade_svc.backfill_resolver_conflitos_pendentes(client, org_id, cliente_id=cliente_id)
    return identidade_svc.conflitos_pendentes(client, org_id, cliente_id)


@router.post("/conflitos/resolver-automaticamente")
def backfill_resolver_conflitos_route(
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
    request: Request = None,
) -> dict:
    """Re-run the automatic divergence resolver over EVERY `pendente`
    conflict in the org — owner directive, 2026-09-29 follow-up: "a real
    trigger for the backfill so prod rows get resolved without ad-hoc
    scripts." The GET `/conflitos` read above already resolves-on-read
    per scope; this route is the ONE-SHOT, org-wide sweep the tech lead
    runs once through the API after a deploy that changed the policy
    table (`divergencia_resolucao.PRECISAO`) or the resolver's own rules —
    every conflict already `pendente` gets re-consulted, not only the ones
    a card happens to be opened for.

    🔴 Owner/admin only — same gate `decidir_conflito_route` uses: applying
    an automatic decision writes `clientes.<campo>` exactly like a manual
    accept does, just decided by policy instead of by a human's click."""
    user, org_id = _auth_parts(auth)
    if not is_org_admin_for(get_core_client(), auth, request):
        raise HTTPException(
            status_code=403,
            detail="Resolver conflitos automaticamente é restrito a administradores.",
        )
    resultado = identidade_svc.backfill_resolver_conflitos_pendentes(client, org_id)
    # The imóvel queue too (2026-10-03, `imovel_hub.conflito_resolucao`) —
    # additive key, the cliente keys above keep their shape.
    imoveis = campos_extraidos_svc.backfill_resolver_conflitos_pendentes(client, org_id)
    resultado["imoveis"] = {k: len(v) for k, v in imoveis.items()}
    # The deal queue (P5 audit F1/F3, 2026-10-03) — stored financing
    # readings re-applied (zero model calls) and every conflict against an
    # EMPTY deal field settled by filling it. Additive key.
    resultado["negociacao"] = negociacao_extracao_svc.backfill_negociacao(client, org_id)
    # F4 — a read certidão de nascimento with no marriage evidence records a
    # `solteiro` SUGGESTION on the document row (never written to the
    # cliente — owner rule 2026-10-10). Additive key = clientes with a
    # pending suggestion.
    resultado["solteiro_inferido"] = identidade_svc.backfill_solteiro_por_certidao_nascimento(
        client, org_id,
    )
    return resultado


@router.put("/conflitos/{conflito_id}/decidir")
def decidir_conflito_route(
    conflito_id: UUID,
    body: DecidirConflitoBody,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
    request: Request = None,
) -> dict:
    """Accept or reject a pending conflict. Accepting overwrites
    `clientes.<campo>` with the proposed value (the prior value stays on
    the conflict row); rejecting leaves `clientes` untouched. Refuses
    (422) a conflict that already has a decision — idempotent,
    first-decision-wins.

    🔴 Owner/admin only — the TRUSTED `public.noctus_users` row, never
    `user_metadata` (see `clientes_router._is_org_admin`'s own docstring
    for the exact spoof this closes). Deciding a conflict IS the
    "admin confirmation" the owner's provenance directive names; letting
    any authenticated org member decide would make that confirmation
    meaningless."""
    user, org_id = _auth_parts(auth)
    if not is_org_admin_for(get_core_client(), auth, request):
        raise HTTPException(
            status_code=403,
            detail="Decidir um conflito de dados é restrito a administradores.",
        )
    return identidade_svc.resolver_conflito(
        client,
        org_id,
        conflito_id,
        aceitar=body.aceitar,
        decidido_por=getattr(user, "id", None),
    )


_splice(
    "list_acessos_route",
)


# ─── Card summary ───────────────────────────────────────────────────────


_splice(
    "get_card_route",
)


# ─── Compradores / partes do atendimento (migration 073) ─────────────────────
#
# Mounted under `/api/clientes/{cliente_id}` rather than under the atendimento,
# following `agendamentos`: the CARD is the surface these are managed from, the
# card is a person, and making the frontend resolve an atendimento id before it
# can render a panel would push a decision the service already knows how to
# make out into every caller.


@router.get("/{cliente_id}/compradores")
def list_compradores_route(
    cliente_id: UUID,
    atendimento_id: Optional[UUID] = None,
    lado: Optional[str] = None,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    """Parties on one SIDE of this card's atendimento.

    🔴 ONE ENDPOINT PAIR SERVES BOTH TABS, selected by `?lado=`. The Vendedor
    tab is the Comprador tab reading different rows — same resolution, same
    linking rules, same person model (migration 098) — so a second
    `/vendedores` route would be the same handler twice, and the copy that
    stopped being edited would be the bug.

    The path keeps its `compradores` spelling: renaming it to `/partes` would
    break every client for a word, and `lado` already says which side.
    """
    _user, org_id = _auth_parts(auth)
    return compradores_svc.listar(
        client, org_id, cliente_id, atendimento_id=atendimento_id, lado=lado,
        incluir_antigos=False,
    )


@router.post("/{cliente_id}/compradores", status_code=201)
def create_comprador_route(
    cliente_id: UUID,
    body: ParteCreateBody,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    user, org_id = _auth_parts(auth)
    # `AmbiguousAtendimento` is an AppException carrying its own 409 + the
    # candidate ids, so it needs no translation here — same as agendamentos.
    return compradores_svc.adicionar(
        client,
        org_id,
        cliente_id,
        parte_cliente_id=body.cliente_id,
        nome=body.nome,
        celular=body.celular,
        # Left as None so the SERVICE picks the side's default — `comprador`
        # for the buyer side, `proprietario` for the seller's. Defaulting here
        # would hard-code the buyer's answer for both.
        papel=body.papel,
        observacao=body.observacao,
        atendimento_id=body.atendimento_id,
        lado=body.lado,
        user_id=getattr(user, "id", None),
        empresa_id=body.empresa_id,
        cnpj=body.cnpj,
        razao_social=body.razao_social,
        cpf=body.cpf,
    )


@router.get("/{cliente_id}/conjuge/sugerido")
def conjuge_sugerido_route(
    cliente_id: UUID,
    atendimento_id: Optional[UUID] = None,
    lado: Optional[str] = None,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    """The spouse a read certidão de casamento names who is not yet a party
    (`conjuge_da_certidao_service`) — empty when none."""
    _user, org_id = _auth_parts(auth)
    return conjuge_certidao_svc.sugerir(
        client, org_id, cliente_id, atendimento_id=atendimento_id, lado=lado
    )


@router.post("/{cliente_id}/conjuge/da-certidao", status_code=201)
def conjuge_da_certidao_route(
    cliente_id: UUID,
    body: ConjugeDaCertidaoBody,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    user, org_id = _auth_parts(auth)
    return conjuge_certidao_svc.adicionar(
        client, org_id, cliente_id,
        documento_id=body.documento_id,
        atendimento_id=body.atendimento_id,
        lado=body.lado,
        parte_cliente_id=body.cliente_id,
        criar_novo=body.criar_novo,
        user_id=getattr(user, "id", None),
    )


@router.patch("/{cliente_id}/compradores/{parte_id}")
def patch_comprador_route(
    cliente_id: UUID,
    parte_id: UUID,
    body: PartePapelPatchBody,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    """Correct a party's role — the only field on this edge worth changing.

    🔴 THE MISSING THIRD VERB. This block had `listar / adicionar / remover` and
    the add-dialog sends neither `papel` nor `lado`, so the side's default was
    the first and last word on every party ever created. The UI now edits the
    badge it was already showing.

    A 409 here is the spouse link refusing to overwrite a different spouse
    (`_recusar_conjuge_ocupado`), NOT a duplicate-party conflict — and it is
    raised before anything is written, so a refused request changed nothing.

    No `lado` in the body, on purpose: see `PartePapelPatchBody`.
    """
    _user, org_id = _auth_parts(auth)
    return compradores_svc.atualizar_papel(
        client, org_id, cliente_id, parte_id, papel=body.papel
    )


@router.patch("/{cliente_id}/compradores/{parte_id}/contrato")
def patch_comprador_contrato_route(
    cliente_id: UUID,
    parte_id: UUID,
    body: ParteContratoPatchBody,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    """[Migration 193] A party's contract-qualification fields: a company's
    NIRE + sede, a representante's link to the company it signs for. Only
    the keys sent are written (`exclude_unset`); `null` clears."""
    _user, org_id = _auth_parts(auth)
    return compradores_svc.atualizar_dados_contrato(
        client, org_id, cliente_id, parte_id,
        valores=body.model_dump(exclude_unset=True, mode="json"),
    )


@router.delete("/{cliente_id}/compradores/{parte_id}", status_code=204)
def delete_comprador_route(
    cliente_id: UUID,
    parte_id: UUID,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
):
    _user, org_id = _auth_parts(auth)
    compradores_svc.remover(client, org_id, cliente_id, parte_id)


# ─── Empresas (migration 167, P0c) ────────────────────────────────────────
#
# The company-graph panel: which PJs this card's people (titular + both
# sides' partes + every vendedor's registered spouse) are tied to, and
# whether the deal needs certidões for them. `empresa_documentos`/Cartão
# CNPJ upload lifecycle lives under `/api/empresas/*` instead
# (`app.modules.empresas.router`) — this pair only lists/links.


@router.get("/{cliente_id}/empresas")
def list_empresas_route(
    cliente_id: UUID,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    _user, org_id = _auth_parts(auth)
    return empresas_svc.listar(client, org_id, cliente_id)


@router.post("/{cliente_id}/empresas", status_code=201)
def create_empresa_route(
    cliente_id: UUID,
    body: EmpresaManualCreateBody,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    user, org_id = _auth_parts(auth)
    return empresas_svc.adicionar_manual(
        client, org_id, cliente_id,
        cnpj=body.cnpj,
        participante_cliente_id=body.participante_cliente_id,
        razao_social=body.razao_social,
        participacao_pct=body.participacao_pct,
        confirmado_por=getattr(user, "id", None),
    )


@router.patch("/{cliente_id}/empresas/{empresa_id}/participacao")
def decidir_participacao_empresa_route(
    cliente_id: UUID,
    empresa_id: UUID,
    body: EmpresaParticipacaoDecisaoBody,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    """Confirm / dismiss ("Não é do vendedor") / reopen a Serasa-Crednet
    participação of a person on this card (migration 299) — a confirmed one
    enters the generated contract with its company's certidões. Org-scoped
    like the sibling empresas routes; see `empresas_service.
    decidir_participacao`."""
    user, org_id = _auth_parts(auth)
    return empresas_svc.decidir_participacao(
        client, org_id, cliente_id, empresa_id,
        participante_cliente_id=body.participante_cliente_id,
        decisao=body.decisao,
        acting_user_id=getattr(user, "id", None),
    )


@router.patch("/{cliente_id}/empresas/{empresa_id}/participacao/dados")
def editar_participacao_empresa_route(
    cliente_id: UUID,
    empresa_id: UUID,
    body: EmpresaParticipacaoEditBody,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    """Type the participação % / "desde" of an existing link by hand — see
    `empresas_svc.editar_participacao`."""
    _user, org_id = _auth_parts(auth)
    updates = body.model_dump(mode="json", exclude_unset=True)
    updates.pop("participante_cliente_id", None)
    return empresas_svc.editar_participacao(
        client, org_id, cliente_id, empresa_id,
        participante_cliente_id=body.participante_cliente_id,
        updates=updates,
    )


@router.delete("/{cliente_id}/empresas/{empresa_id}")
async def delete_empresa_route(
    cliente_id: UUID,
    empresa_id: UUID,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
    storage=Depends(get_empresas_storage_backend),
    request: Request = None,
) -> dict:
    """Unlinks `empresa_id` from `cliente_id`; the `empresas` row (and its
    CASCADE-linked `empresa_documentos`) is hard-deleted, and its certidões
    soft-deleted through the audited certidões mechanism, only when this
    was the last participação — see `dados_service.remover_participacao`'s
    docstring. ADMIN/OWNER ONLY (same trusted-DB gate `excluir_cliente_
    route` uses, same reasoning: this can delete real rows + storage
    files, irreversibly, the moment the last link goes).

    Storage is deleted AFTER the DB rows are gone — same ordering
    `excluir_cliente_route` takes and for the same reason (a storage
    delete that ran first could leave a file gone with its row still
    pointing at it, if the DB call then failed). A failure here is
    reported in `storage_falhas`, never swallowed. Certidão FILES are
    NEVER touched here — the soft-delete this cascades into never removes
    a blob (owner rule: every deletion is recoverable + attributable); the
    already-existing 30-day `certidoes.service.purge_excluidas` scheduled
    job is the only thing that ever hard-deletes them."""
    user, org_id = _auth_parts(auth)
    require_org_admin_for(get_core_client(), auth, request, "Excluir empresa")

    resultado = (await anyio.to_thread.run_sync(lambda: empresas_svc.remover(
        client, org_id, cliente_id, empresa_id,
        acting_user_id=getattr(user, "id", None),
    )))

    storage_falhas: list[str] = []
    for documento in resultado["documentos"]:
        storage_path = documento.get("storage_path")
        if not storage_path:
            continue
        try:
            await storage.delete(bucket=_EMPRESAS_BUCKET, key=storage_path)
        except Exception:
            logger.exception(
                "delete_empresa_route: falha ao remover arquivo do storage "
                "empresa_id=%s storage_path=%s", empresa_id, storage_path,
            )
            storage_falhas.append(storage_path)

    return {
        "participacao_removida": resultado["participacao_removida"],
        "empresa_removida": resultado["empresa_removida"],
        "documentos_removidos": len(resultado["documentos"]),
        "certidoes_removidas": resultado["certidoes_removidas"],
        "storage_falhas": storage_falhas,
    }


# ─── Certidões — Levantamento matriz (Levantamento de Certidões.xlsx) ─────
#
# The "Certidões" card tab: every certidão type crossed with every vendedor
# party + their PJ-requiring empresas, aggregated server-side — see
# `certidoes_matriz_service`'s own module docstring.


@router.get("/{cliente_id}/certidoes/matriz")
def get_certidoes_matriz_route(
    cliente_id: UUID,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    _user, org_id = _auth_parts(auth)
    return certidoes_matriz_svc.montar_matriz(client, org_id, cliente_id)


@router.post("/{cliente_id}/certidoes/matriz/linhas", status_code=201)
def criar_linha_matriz_route(
    cliente_id: UUID,
    body: LinhaMatrizCreateBody,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    user, org_id = _auth_parts(auth)
    return certidoes_matriz_linhas_svc.criar(
        client, org_id, cliente_id, nome=body.nome, created_by=getattr(user, "id", None),
    )


@router.patch("/{cliente_id}/certidoes/matriz/linhas/{linha_id}")
def renomear_linha_matriz_route(
    cliente_id: UUID,
    linha_id: UUID,
    body: LinhaMatrizPatchBody,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    _user, org_id = _auth_parts(auth)
    return certidoes_matriz_linhas_svc.renomear(client, org_id, cliente_id, linha_id, nome=body.nome)


@router.delete("/{cliente_id}/certidoes/matriz/linhas/{linha_id}", status_code=204)
def remover_linha_matriz_route(
    cliente_id: UUID,
    linha_id: UUID,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> None:
    _user, org_id = _auth_parts(auth)
    certidoes_matriz_linhas_svc.remover(client, org_id, cliente_id, linha_id)


# ─── Negociação (migration 077) ─────────────────────────────────────────


@router.get("/{cliente_id}/negociacao")
def get_negociacao_route(
    cliente_id: UUID,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    _user, org_id = _auth_parts(auth)
    return negociacao_svc.obter(client, org_id, cliente_id)


@router.patch("/{cliente_id}/negociacao")
def patch_negociacao_route(
    cliente_id: UUID,
    body: NegociacaoPatchBody,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    user, org_id = _auth_parts(auth)
    # `model_fields_set`, NOT `exclude_none`: `None` is a real value here
    # (clearing a valor entered by mistake), so absence is the only thing
    # that can mean "leave alone".
    valores = {k: getattr(body, k) for k in body.model_fields_set}
    resultado = negociacao_svc.atualizar(
        client, org_id, cliente_id, valores=valores,
        usuario_id=getattr(user, "id", None),
    )
    # H4 — a `valor_negociado` PATCH is one of the derived intermediária
    # suggestion's inputs; recompute it here rather than inside
    # `negociacao_service`/`negociacao_estruturada_service` themselves,
    # which would need a cross-module import cycle (the ROUTER already
    # imports both services, so it is the natural orchestration point).
    if "valor_negociado" in valores:
        neg_estruturada_svc.sincronizar_parcela_intermediaria_derivada(
            client, org_id, cliente_id,
        )
    return resultado


# ─── Negociação — D2 conflitos (S2 contract §E5.4) ──────────────────────


@router.get("/{cliente_id}/negociacao/conflitos")
def list_negociacao_conflitos_route(
    cliente_id: UUID,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    """Every pending `atendimento_campo_conflitos` row for this deal — the
    admin's queue (house envelope: `{"items": [...]}`)."""
    _user, org_id = _auth_parts(auth)
    atendimento_id = UUID(str(svc.resolve_atendimento_id(client, org_id, cliente_id)))
    items = negociacao_extracao_svc.listar_conflitos(client, org_id, atendimento_id)
    return {"items": items, "total": len(items)}


@router.post("/{cliente_id}/negociacao/conflitos/{conflito_id}/resolver")
def resolver_negociacao_conflito_route(
    cliente_id: UUID,
    conflito_id: UUID,
    body: ResolverConflitoNegociacaoBody,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
    request: Request = None,
) -> dict:
    """Accept or reject a pending conflict — owner/admin only, same
    restriction `decidir_conflito_route` takes for migration 138: deciding a
    conflict IS the "admin confirmation" the D1/D2 contract names."""
    user, org_id = _auth_parts(auth)
    if not is_org_admin_for(get_core_client(), auth, request):
        raise HTTPException(
            status_code=403,
            detail="Decidir um conflito de dados é restrito a administradores.",
        )
    resultado = negociacao_extracao_svc.resolver_conflito(
        client, org_id, conflito_id,
        aceitar=body.decisao == "aceitar",
        decidido_por=getattr(user, "id", None),
    )
    # An accepted valor_negociado/parcela conflict is also an H4 input.
    neg_estruturada_svc.sincronizar_parcela_intermediaria_derivada(client, org_id, cliente_id)
    return resultado


# ─── Financiamento / Escritura (migration 078) ──────────────────────────


@router.get("/{cliente_id}/financiamento")
def get_financiamento_route(
    cliente_id: UUID,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    _user, org_id = _auth_parts(auth)
    return financiamento_svc.obter(client, org_id, cliente_id)


@router.patch("/{cliente_id}/financiamento")
def patch_financiamento_route(
    cliente_id: UUID,
    body: FinanciamentoPatchBody,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    user, org_id = _auth_parts(auth)
    valores = {k: getattr(body, k) for k in body.model_fields_set}
    return financiamento_svc.atualizar(
        client, org_id, cliente_id, valores=valores,
        usuario_id=getattr(user, "id", None),
    )


@router.post("/{cliente_id}/financiamento/documentos")
async def upload_financiamento_documento_route(
    cliente_id: UUID,
    background: BackgroundTasks,
    file: UploadFile = File(...),
    tipo_documento: str = Form(...),
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
    storage=Depends(get_storage_backend),
    extractor_factory=Depends(get_identity_extractor_factory),
) -> dict:
    user, org_id = _auth_parts(auth)
    data = await file.read()
    documento = await financiamento_svc.upload(
        client,
        storage,
        org_id,
        cliente_id,
        filename=file.filename or "arquivo",
        content_type=file.content_type or "application/octet-stream",
        data=data,
        tipo_documento=tipo_documento,
        enviado_por=getattr(user, "id", None),
    )
    # S2 contract §E1 — the extractor factory routes on `fontes.FONTES[tipo]
    # .extrator`, the same seam `deps._build_identity_extractor` already
    # uses for `serasa_crednet`/`cartao_cnpj` (widened here for `guia_itbi`/
    # `proposta_financiamento`/`contrato_financiamento`).
    if financiamento_svc.deve_extrair(tipo_documento):
        atendimento_id = UUID(str(svc.resolve_atendimento_id(client, org_id, cliente_id)))
        background.add_task(
            negociacao_extracao_svc.extrair,
            client, storage, org_id, atendimento_id, UUID(documento["id"]),
            extractor=extractor_factory(str(org_id), tipo_documento),
            # NOC-REMEDIATE[atendimento-conflito-notificacao] — no atendimento-
            # scoped notifier exists yet (`app/services/notification_service.py`
            # is outside this slice's file scope); `campo_conflitos.
            # notificar_conflitos` degrades to a WARNING log naming every
            # unannounced conflict, never a silent drop.
            notification_service=None,
        )
    return documento


@router.post("/{cliente_id}/financiamento/documentos/{documento_id}/extrair")
def reextrair_financiamento_documento_route(
    cliente_id: UUID,
    documento_id: UUID,
    background: BackgroundTasks,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
    storage=Depends(get_storage_backend),
    extractor_factory=Depends(get_identity_extractor_factory),
) -> dict:
    """Re-run extraction. Refused (422) while the document is already
    `pendente`/`processando` — same posture `empresas.router.
    reextrair_documento_route` takes (S2 contract §E5.1)."""
    from noctusai_lib.primitives.exceptions import ValidationError_

    _user, org_id = _auth_parts(auth)
    atendimento_id = UUID(str(svc.resolve_atendimento_id(client, org_id, cliente_id)))
    documento = financiamento_svc.STORE.exigir(client, org_id, atendimento_id, documento_id)
    if documento.get("extracao_status") in ("pendente", "processando"):
        raise ValidationError_(
            "Este documento já está em processamento.", field="extracao_status"
        )
    from app.services import table_reads as _table_reads

    _table_reads.table(client, financiamento_svc.DOCUMENTOS_TABLE).update(
        {"extracao_status": "pendente"}
    ).eq("id", str(documento_id)).execute()
    background.add_task(
        negociacao_extracao_svc.extrair,
        client, storage, org_id, atendimento_id, documento_id,
        extractor=extractor_factory(str(org_id), documento["tipo_documento"]),
        notification_service=None,
    )
    return {**documento, "extracao_status": "pendente"}


@router.post("/{cliente_id}/financiamento/documentos/{documento_id}/reler")
def reler_financiamento_documento_route(
    cliente_id: UUID,
    documento_id: UUID,
    background: BackgroundTasks,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
    storage=Depends(get_storage_backend),
    extractor_factory=Depends(get_identity_extractor_factory),
) -> dict:
    """Re-read the file already stored (no new object) — what `/extrair`
    cannot do while a read is pending, and the only way an `ok` reading
    reaches an improved reader. D1 unchanged (`negociacao_extracao_service.
    extrair`): confirmed values are kept, differences open conflicts. 404 for
    another org's document; 409 with no stored file / already processing."""
    user, org_id = _auth_parts(auth)
    atendimento_id = UUID(str(svc.resolve_atendimento_id(client, org_id, cliente_id)))
    documento = financiamento_svc.STORE.exigir(client, org_id, atendimento_id, documento_id)
    try:
        marcado = financiamento_svc.preparar_releitura(client, documento)
    except financiamento_svc.ReleituraRecusada as exc:
        raise HTTPException(status_code=409, detail=exc.mensagem) from exc
    background.add_task(
        negociacao_extracao_svc.extrair,
        client, storage, org_id, atendimento_id, documento_id,
        extractor=extractor_factory(str(org_id), documento["tipo_documento"]),
        notification_service=None,
    )
    logger.info(
        "financiamento: documento relido user_id=%s org_id=%s documento_id=%s tipo=%s",
        getattr(user, "id", None), org_id, documento_id, documento["tipo_documento"],
    )
    return marcado


@router.post("/{cliente_id}/negociacao/documentos/reler")
def reler_documentos_negociacao_route(
    cliente_id: UUID,
    background: BackgroundTasks,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
    storage=Depends(get_storage_backend),
    extractor_factory=Depends(get_identity_extractor_factory),
) -> dict:
    """`…/documentos/{id}/reler` for every extractable document of the card's
    open deal; counts come back now, the reads run as background jobs."""
    user, org_id = _auth_parts(auth)
    atendimento_id = UUID(str(svc.resolve_atendimento_id(client, org_id, cliente_id)))
    contagem, documentos = financiamento_svc.reler_documentos_do_card(
        client, org_id, atendimento_id,
    )
    for doc in documentos:
        background.add_task(
            negociacao_extracao_svc.extrair,
            client, storage, org_id, atendimento_id, UUID(str(doc["id"])),
            extractor=extractor_factory(str(org_id), doc["tipo_documento"]),
            notification_service=None,
        )
    logger.info(
        "financiamento: card relido user_id=%s org_id=%s cliente_id=%s %s",
        getattr(user, "id", None), org_id, cliente_id, contagem,
    )
    return contagem


@router.post("/{cliente_id}/financiamento/documentos/{documento_id}/extracao/confirmar")
def confirmar_financiamento_extracao_route(
    cliente_id: UUID,
    documento_id: UUID,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    """D2 — stamps `confirmado_por`/`confirmado_em` on every still-pending
    value whose `*_documento_id == documento_id` (S2 contract §E5.2)."""
    user, org_id = _auth_parts(auth)
    atendimento_id = UUID(str(svc.resolve_atendimento_id(client, org_id, cliente_id)))
    financiamento_svc.STORE.exigir(client, org_id, atendimento_id, documento_id)
    return negociacao_extracao_svc.confirmar_leitura(
        client, org_id, atendimento_id, documento_id,
        confirmado_por=getattr(user, "id", None),
    )


@router.post("/{cliente_id}/financiamento/documentos/{documento_id}/extracao/descartar")
def descartar_financiamento_extracao_route(
    cliente_id: UUID,
    documento_id: UUID,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    user, org_id = _auth_parts(auth)
    return financiamento_svc.descartar_extracao(
        client, org_id, cliente_id, documento_id, usuario_id=getattr(user, "id", None),
    )


@router.get("/{cliente_id}/financiamento/documentos/{documento_id}/url")
async def get_financiamento_documento_url_route(
    cliente_id: UUID,
    documento_id: UUID,
    intent: str = Query("view"),
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
    storage=Depends(get_storage_backend),
) -> dict:
    user, org_id = _auth_parts(auth)
    return await financiamento_svc.url_do_documento(
        client, storage, org_id, cliente_id, documento_id,
        usuario_id=getattr(user, "id", None), intent=intent,
    )


@router.get("/{cliente_id}/financiamento/documentos/{documento_id}/acessos")
def list_financiamento_acessos_route(
    cliente_id: UUID,
    documento_id: UUID,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    _user, org_id = _auth_parts(auth)
    return financiamento_svc.listar_acessos(client, org_id, cliente_id, documento_id)


@router.delete(
    "/{cliente_id}/financiamento/documentos/{documento_id}", status_code=204
)
def delete_financiamento_documento_route(
    cliente_id: UUID,
    documento_id: UUID,
    # A required query param, not a body — the seed `ApiClient.delete()` has
    # no body parameter. An LGPD delete without a recorded reason is not one.
    motivo: str = Query(..., min_length=1, max_length=500),
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
):
    user, org_id = _auth_parts(auth)
    financiamento_svc.remover(
        client, org_id, cliente_id, documento_id, motivo=motivo,
        usuario_id=getattr(user, "id", None),
    )


# ─── Contratos (migration 106) ───────────────────────────────────────────


@router.get("/{cliente_id}/contratos")
def list_contratos_route(
    cliente_id: UUID,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    _user, org_id = _auth_parts(auth)
    return contratos_svc.listar(client, org_id, cliente_id)


@router.post("/{cliente_id}/contratos", status_code=201)
async def create_contrato_route(
    cliente_id: UUID,
    file: UploadFile = File(...),
    titulo: str = Form(..., min_length=1, max_length=200),
    modelo: str = Form("compra_venda"),
    rotulo: Optional[str] = Form(None, max_length=120),
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
    storage=Depends(get_storage_backend),
) -> dict:
    user, org_id = _auth_parts(auth)
    data = await file.read()
    return await contratos_svc.criar(
        client,
        storage,
        org_id,
        cliente_id,
        titulo=titulo,
        modelo=modelo,
        rotulo=rotulo,
        filename=file.filename or "arquivo",
        content_type=file.content_type or "application/octet-stream",
        data=data,
        criado_por=getattr(user, "id", None),
    )


@router.post("/{cliente_id}/contratos/{contrato_id}/versoes", status_code=201)
async def create_contrato_versao_route(
    cliente_id: UUID,
    contrato_id: UUID,
    file: UploadFile = File(...),
    rotulo: Optional[str] = Form(None, max_length=120),
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
    storage=Depends(get_storage_backend),
) -> dict:
    user, org_id = _auth_parts(auth)
    data = await file.read()
    return await contratos_svc.nova_versao(
        client,
        storage,
        org_id,
        cliente_id,
        contrato_id,
        filename=file.filename or "arquivo",
        content_type=file.content_type or "application/octet-stream",
        data=data,
        rotulo=rotulo,
        usuario_id=getattr(user, "id", None),
    )


@router.patch("/{cliente_id}/contratos/{contrato_id}")
def patch_contrato_route(
    cliente_id: UUID,
    contrato_id: UUID,
    body: ContratoPatchBody,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    user, org_id = _auth_parts(auth)
    valores = {k: getattr(body, k) for k in body.model_fields_set}
    return contratos_svc.atualizar(
        client, org_id, cliente_id, contrato_id, valores=valores,
        usuario_id=getattr(user, "id", None),
    )


@router.put("/{cliente_id}/contratos/{contrato_id}/processo-legado")
def put_contrato_processo_legado_route(
    cliente_id: UUID,
    contrato_id: UUID,
    body: ProcessoLegadoBody,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
    request: Request = None,
) -> dict:
    """Migration 151. Owner directive, 2026-09-22: an EXPLICIT, admin-only,
    logged switch per contract — never an automatic date heuristic. When
    `ativo=True`, the contract gate's certidão TIME rules (emission age /
    validade) AND `CERTIDAO_EMITIDA_APOS_ASSINATURA` /
    `CERTIDAO_IMOVEL_EMITIDA_APOS_ASSINATURA` (owner directive 2026-10-05:
    the office re-emitted certidões after the original signing) become
    warnings instead of blocks for THIS deal, because it started before the
    platform (`contrato_gerador.derivacao._certidoes`).

    🔴 Owner/admin only — same TRUSTED `noctus_users` row (never
    `user_metadata`) `decidir_conflito_route` reads for migration 138; see
    that route's own docstring for the exact spoof this closes. Strict
    `== 401`/`== 403` per `KB § PATTERNS/compliance/auth-boundary-false-green.md`.
    """
    user, org_id = _auth_parts(auth)
    if not is_org_admin_for(get_core_client(), auth, request):
        raise HTTPException(
            status_code=403,
            detail="Marcar um contrato como processo anterior à plataforma "
            "é restrito a administradores.",
        )
    return contratos_svc.definir_processo_legado(
        client, org_id, cliente_id, contrato_id,
        ativo=body.ativo, motivo=body.motivo,
        usuario_id=getattr(user, "id", None),
    )


@router.put("/{cliente_id}/contratos/{contrato_id}/especificacoes")
def put_contrato_especificacoes_route(
    cliente_id: UUID,
    contrato_id: UUID,
    body: EspecificacoesBody,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    """Migration 308. The operator SELECTS the contract's specifications
    (owner direction 2026-10-24) — `{especificacoes: [str]}` →
    `{especificacoes, especificacoes_versao, modelo}`. Any org member (it is
    deal data, like the termos). 400 on an incoherent selection (unknown key,
    missing `requer`, exclusive pair), 404 for a foreign contract. See
    `projects/sw-lead-to-contract/CONTRACT.md` §10."""
    _user, org_id = _auth_parts(auth)
    return contratos_svc.definir_especificacoes(
        client, org_id, cliente_id, contrato_id, especificacoes=body.especificacoes,
    )


@router.get("/{cliente_id}/contratos/{contrato_id}/versoes/{versao_id}/url")
async def get_contrato_versao_url_route(
    cliente_id: UUID,
    contrato_id: UUID,
    versao_id: UUID,
    intent: str = Query("view"),
    formato: str = Query("pdf"),
    impressao: bool = Query(False),
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
    storage=Depends(get_storage_backend),
) -> dict:
    """`impressao=true` = "Baixar para impressão" — refused with 409
    `CONTRATO_AGUARDANDO_REVISAO_JURIDICA` while the version awaits the
    legal review (migration 177); a plain view/download never is."""
    user, org_id = _auth_parts(auth)
    return await contratos_svc.url_versao(
        client, storage, org_id, cliente_id, contrato_id, versao_id,
        usuario_id=getattr(user, "id", None), intent=intent, formato=formato,
        impressao=impressao,
    )


@router.delete(
    "/{cliente_id}/contratos/{contrato_id}/versoes/{versao_id}", status_code=204
)
def delete_contrato_versao_route(
    cliente_id: UUID,
    contrato_id: UUID,
    versao_id: UUID,
    motivo: str = Query(..., min_length=1, max_length=500),
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
):
    user, org_id = _auth_parts(auth)
    contratos_svc.remover_versao(
        client, org_id, cliente_id, contrato_id, versao_id, motivo=motivo,
        usuario_id=getattr(user, "id", None),
    )


@router.delete("/{cliente_id}/contratos/{contrato_id}", status_code=204)
def delete_contrato_route(
    cliente_id: UUID,
    contrato_id: UUID,
    motivo: str = Query(..., min_length=1, max_length=500),
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
):
    user, org_id = _auth_parts(auth)
    contratos_svc.remover_contrato(
        client, org_id, cliente_id, contrato_id, motivo=motivo,
        usuario_id=getattr(user, "id", None),
    )


_assert_all_spliced()


# ─── The org's split rule ────────────────────────────────────────────────
#
# 🔴 A SEPARATE ROUTER, on `/api/negociacao`, deliberately.
#
# These are ORG settings, not a cliente resource, and hanging them off
# `/api/clientes` would need a literal 1-segment path — which is exactly the
# shape that structurally collides with `clientes_router`'s bare
# `/{cliente_id}` (see this module's header for the `/tags` incident). A
# distinct prefix has no such shape to collide with, so no mount-order
# constraint applies to it at all.

defaults_router = APIRouter(prefix="/api/negociacao", tags=["negociacao"])


@defaults_router.get("/defaults")
def get_negociacao_defaults_route(
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    _user, org_id = _auth_parts(auth)
    return negociacao_svc.obter_defaults(client, org_id)


@defaults_router.patch("/defaults")
def patch_negociacao_defaults_route(
    body: NegociacaoDefaultsPatchBody,
    auth=Depends(get_current_user_org),
    client=Depends(get_card_hub_client),
) -> dict:
    user, org_id = _auth_parts(auth)
    valores = {k: getattr(body, k) for k in body.model_fields_set}
    return negociacao_svc.atualizar_defaults(
        client, org_id, valores=valores, usuario_id=getattr(user, "id", None)
    )


__all__ = ["defaults_router", "proveniencia_router", "router"]
