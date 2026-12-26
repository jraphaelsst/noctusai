"""
NoctusAI Social Wiring — media-wiring-into-one-place CMS.

A seed-factory product. The cross-product capabilities (chatbot,
WhatsApp, Google, Meta, multimodal, credential store) are inherited from
``noctusai_lib`` / ``noctusai_seed``; this app composes them into the
Social Wiring product surface.

Run with: uvicorn app.main:app --reload --port 8011

LLM access is inherited automatically — ``create_product_app()``
auto-wires credential resolution + the default multi-provider LLMConfig.

────────────────────────────────────────────────────────────────────────
MODULE-REGISTRATION SEAM (W2.1 contract — for W2.2 email_marketing /
W2.3 scheduling / Phase 8 youtube)
────────────────────────────────────────────────────────────────────────
``main.py`` does NOT hard-list routers. It iterates ``MODULES`` — a list
of zero-arg callables, one per product module, each returning a
``ModuleRegistration`` (its routers + the standard-router names it
needs). A new module is added by:

  1. Creating ``app/modules/<name>/__init__.py`` exporting a
     ``register() -> ModuleRegistration`` callable.
  2. Appending ``from app.modules.<name> import register as _<name>``
     + ``_<name>`` to ``MODULES`` below.

W2.2 / W2.3 / Phase 8 add their module WITHOUT editing the assembly
logic — only the ``MODULES`` list grows. Their migration tables go into
the single canonical ``migrations/001_social-wiring.sql`` under the
``-- W2.2 email_marketing`` / ``-- W2.3 scheduling`` section markers
already present in that file. The Phase 8 ``youtube`` module adds no new
DDL — it folds existing W2.1 tables (``video_cache``, ``upload_jobs``)
unchanged.

``ModuleRegistration``:
  - ``routers``: list[APIRouter] — included after the standard routers.
  - ``standard_routers``: tuple[str, ...] — names from the seed
    ``_STANDARD_ROUTERS`` registry this module needs (health /
    notificacoes / team / llm / ai_outputs / ai_feedback / scheduler);
    de-duplicated across modules.
  - ``startup`` / ``shutdown``: list of zero-arg async hooks (job workers);
    collected into ``STARTUP_HOOKS`` / ``SHUTDOWN_HOOKS`` below and run by
    ``app/lifespan.py``.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from noctusai_lib.config.credentials import register_credential_override
from noctusai_seed import TeamPolicy, create_product_app

# Declares every SW owner notification (core Notificações catalog) before the app's lifespan registers them.
import app.services.notification_kinds  # noqa: E402,F401
from noctusai_lib.api.auth.session import ApiTokenAuditMiddleware

from app.dependencies import LazyApiTokenAuditWriter, get_admin_client, get_core_client, get_current_user_org
from noctusai_seed.organs import mount_finance

from app.config import settings
from app.lifespan import on_shutdown, on_startup
from app.rate_limit import limiter
from app.relogio import exigir_relogio_seguro

# A test business clock (campo de provas) must never reach a deployed process: refuse to boot, before anything is built.
exigir_relogio_seguro(em_producao=settings.is_production)

# ─── Module-registration seam ────────────────────────────────────────


@dataclass
class ModuleRegistration:
    """What a product module contributes to the app.

    Returned by each module's ``register()`` callable; consumed by the
    assembly loop below. Adding a module never edits the loop — only
    ``MODULES`` grows.
    """

    routers: list = field(default_factory=list)
    standard_routers: tuple[str, ...] = ()
    #: Zero-argument ``async def`` hooks run by ``app/lifespan.py`` after the base wiring
    #: (``startup``, in ``MODULES`` order) and before it winds down (``shutdown``, reverse
    #: order). A job worker a module owns starts and stops here. Each hook is isolated: one
    #: that raises is logged at ERROR and never aborts startup / the other hooks -- a worker
    #: is a side effect, not a precondition for serving.
    startup: list = field(default_factory=list)
    shutdown: list = field(default_factory=list)


def _register_media_wiring() -> ModuleRegistration:
    """The W2.1 base module — chatbot / WhatsApp / Google / Meta /
    intake-monitor / non-youtube settings + the W2 auth-router pair
    (login/me/logout + api-token management).

    The auth-router pair is consumed directly from the seed's
    ``noctusai_seed.auth_router.create_auth_router(deps, settings)``
    factory (promoted from this product's own former
    ``app/routers/auth.py`` fork per the ``erp-httponly-cookie-session-
    2026-07`` roadmap, Slice 1b) — NOT via ``standard_routers=["auth"]``.
    The registry's ``_build_auth_router(deps, settings, product_name,
    version)`` builder has a fixed 4-arg signature shared by every
    standard router, with no seam to thread this product's REAL
    ``SupabaseApiTokenResolver`` / legacy-JWT bridge through; calling the
    factory directly here passes both, so ``pk_*`` bearer + legacy-JWT
    callers of ``/api/auth/me``, ``/logout``, and the api-token endpoints
    keep resolving exactly as they did under the fork (the bare registry
    entry defaults to the seed's always-empty ``FakeApiTokenResolver()``
    + no bridge — a real regression for THIS product, see
    ``create_auth_router``'s docstring).

    YouTube footprint (videos / upload / dashboard / YouTube tab + OAuth
    callback) moved to ``app.modules.youtube`` in Phase 8 and is
    registered as its own ``MODULES`` entry below."""
    from noctusai_seed.auth_router import create_auth_router

    from app.dependencies import (
        _LazyApiTokenResolver,
        _legacy_jwt_resolver,
        auth_router_deps,
        get_auth_context,
    )
    from app.routers.calendar_router import router as calendar_router
    from app.routers.chat_router import router as chat_router
    from app.routers.google_router import router as google_router
    from app.routers.intake_monitor_router import router as intake_monitor_router
    from app.routers.meta_comments_router import router as meta_comments_router
    from app.routers.meta_content_router import router as meta_content_router
    from app.routers.meta_context_router import router as meta_context_router
    from app.routers.meta_dms_router import router as meta_dms_router
    from app.routers.meta_insights_router import router as meta_insights_router
    from app.routers.assinatura_webhook_router import (
        router as assinatura_webhook_router,
    )
    from app.routers.julia_agente_router import router as julia_agente_router
    from app.services.julia_grant_sink import build_router as build_julia_grant_router
    from app.routers.julia_roteamento_router import router as julia_roteamento_router
    from app.routers.julia_ferramentas_router import router as julia_ferramentas_router
    from app.routers.criacao_ferramentas_router import router as criacao_ferramentas_router
    from app.routers.julia_onboarding_router import router as julia_onboarding_router
    from app.routers.julia_conhecimento_router import router as julia_conhecimento_router
    from app.routers.julia_perguntas_router import router as julia_perguntas_router
    from app.routers.julia_conversas_router import router as julia_conversas_router
    from app.routers.julia_relatorio_destino_router import router as julia_relatorio_destino_router
    from app.routers.julia_visitas_router import router as julia_visitas_router
    from app.routers.julia_notificacoes_router import router as julia_notificacoes_router
    from app.modules.notificacoes.router import router as notificacoes_envio_router
    from app.routers.julia_reengajamento_router import router as julia_reengajamento_router
    from app.routers.julia_videos_prontos_router import router as julia_videos_prontos_router
    from app.routers.julia_cloud_router import router as julia_cloud_router
    from app.routers.julia_painel_router import router as julia_painel_router
    from app.routers.julia_qualificacao_router import router as julia_qualificacao_router
    from app.routers.julia_envio_router import router as julia_envio_router
    from app.routers.julia_relatorios_router import router as julia_relatorios_router
    from app.routers.assistant_valor_router import router as assistant_valor_router
    from app.routers.julia_captacao_router import router as julia_captacao_router
    from app.routers.julia_equipes_router import router as julia_equipes_router
    from app.routers.julia_credito_router import router as julia_credito_router
    from app.routers.julia_avaliacoes_router import router as julia_avaliacoes_router
    from app.routers.julia_opt_outs_router import router as julia_opt_outs_router
    from app.routers.julia_post_instagram_router import router as julia_post_instagram_router
    from app.routers.julia_equipe_whatsapp_router import router as julia_equipe_whatsapp_router
    from app.routers.julia_protecao_router import router as julia_protecao_router
    from app.routers.julia_catalogo_router import router as julia_catalogo_router
    from app.routers.integracao_vista_router import router as integracao_vista_router
    from app.routers.imovel_divergencias_router import router as imovel_divergencias_router
    from app.routers.imovel_video_youtube_router import router as imovel_video_youtube_router
    from app.routers.imovel_videos_vista_import_router import router as imovel_videos_vista_import_router
    from app.routers.imovel_video_youtube_reenvio_router import router as imovel_video_youtube_reenvio_router
    from app.routers.documentos_caixa_router import router as documentos_caixa_router
    from app.routers.julia_especificacoes_router import router as julia_especificacoes_router
    from app.routers.julia_contatos_setoriais_router import router as julia_contatos_setoriais_router
    from app.routers.julia_conhecimento_editor_router import router as julia_conhecimento_editor_router
    from app.services import julia_reengajamento_worker
    from app.services import julia_videos_prontos_worker
    from app.modules.youtube.services import upload_recovery
    from app.routers.settings_router import router as settings_router
    from app.routers.limites_geracao_router import router as limites_geracao_router
    from app.routers.whatsapp_router import router as whatsapp_router
    from app.routers.whatsapp_connections_router import (
        router as whatsapp_connections_router,
    )

    from app.routers.integration_accounts_router import (
        router as integration_accounts_router,
    )
    from app.routers.marcas_router import (
        router as marcas_router,
    )
    from app.routers.imoveis_router import (
        router as imoveis_router,
    )
    from app.routers.vitrine_exclusivos_router import (
        router as vitrine_exclusivos_router,
    )
    from app.routers.campanhas_router import (
        router as campanhas_router,
    )
    from app.routers.campanhas_crud_router import (
        router as campanhas_crud_router,
    )
    from app.routers.portal_roi_router import (
        router as portal_roi_router,
    )
    from app.routers.clientes_router import (
        router as clientes_router,
    )
    from app.routers.painel_router import (
        router as painel_router,
    )
    from app.routers.identificadores_router import (
        router as identificadores_router,
    )
    from app.routers.custos_router import (
        router as custos_router,
    )
    from app.modules.leads.services import ad_lead_intake_retry_job, corretores_vista_job, vista_leads_leitura_job
    from app.services.meta import scheduler as meta_insights_scheduler
    from app.services import (
        clientes_backfill_job,
        clientes_inactivity_service,
        imoveis_sync_scheduler,
        whatsapp_backfill,
    )

    # Register the daily IG-snapshot job on the seed scheduler now (import
    # time) so it lands before `start_scheduler()` fires in app/lifespan.py
    # — mirrors `app.modules.email_marketing.register()`'s
    # `scheduler.configure()` call.
    meta_insights_scheduler.configure()
    # Same pattern for the WhatsApp inbox history backfill (W4.6,
    # whatsapp-realtime-inbox) — must be registered before
    # `start_scheduler()` fires or the job never runs.
    whatsapp_backfill.configure()
    # lead-card-hub Phase 1 steady state — attaches intake that landed after
    # the one-shot backfill to its cliente. Same import-time registration
    # rule as the two jobs above: before `start_scheduler()` in lifespan.
    clientes_backfill_job.configure()
    # lead-card-hub P1.5 (D16) — the 180-day inactivity sweep. Same
    # import-time registration rule; see
    # `app/services/clientes_inactivity_service.py`'s module docstring for
    # why `048` shipping the columns did NOT mean this was already wired.
    clientes_inactivity_service.configure()
    # Daily 00:05 America/Sao_Paulo refresh of the Vista catalog mirror.
    # Same import-time registration rule as the four jobs above. Until this
    # landed the mirror only moved when a human pressed the sync button —
    # it had gone 17 days stale.
    imoveis_sync_scheduler.configure()
    # Ad-lead intake: drains `pendente_retry` rows (Vista was down / not configured) with backoff.
    ad_lead_intake_retry_job.configure()
    # The notifications agent (`notificacoes-sw`): sends due agenda/task reminders to the org's staff.
    from app.modules.notificacoes import job as notificacoes_job

    notificacoes_job.configure()
    # In-house brokers refined from Vista's roster (daily; never deletes, warns on a missing/inactive broker).
    corretores_vista_job.configure()
    # Leads born in Vista (Laís, portals, Instagram, referrals), read-only; idle until an org turns it on.
    vista_leads_leitura_job.configure()
    # Recovers identity extractions stranded in `pendente`/`processando` by a
    # process that died mid-read (a deploy, an OOM kill). Same import-time
    # registration rule as the five jobs above — see the module docstring for
    # why an unregistered sweep is a silent error rather than a missing
    # nicety.
    from app.modules.card_hub import extracao_scheduler as card_hub_extracao_scheduler

    card_hub_extracao_scheduler.configure()

    # LGPD retention sweeps for imóvel documents + matrícula text (03:40) —
    # same import-time registration rule as the jobs above.
    from app.services import retention_sweep_scheduler

    retention_sweep_scheduler.configure()

    # LGPD conversation retention (03:50): idle >= 180 d and not card-linked. DRY-RUN by default
    # (RETENTION_PURGE_MODE) -- records what it would delete, deletes nothing.
    from app.services import conversation_retention_scheduler

    conversation_retention_scheduler.configure()

    # The WhatsApp line watchdog's backstop (every :00/:30): a dead WAHA line is restarted (never logged out) and the
    # Vídeos Prontos group read back; the primary trigger is the session.status webhook (julia_linha_vigia).
    from app.services import julia_linha_vigia

    julia_linha_vigia.configure()

    # ONE combined router (`/api/auth` + `/api/settings/api-tokens`) —
    # see the module docstring above for why this calls the factory
    # directly instead of opting into `standard_routers=["auth"]`.
    #
    # `_LazyApiTokenResolver()` (NOT `_get_api_token_resolver()` called
    # eagerly here) — the real resolver construction touches
    # `get_admin_client()` -> `DatabaseModule.get_admin_client()`, which
    # the test conftest only patches AFTER `app.main` starts importing
    # (`tests/conftest.py::client`'s `with patch(...)` wraps `from
    # app.main import app`). Building the real resolver at MODULE-IMPORT
    # time here (this function runs during that import, via the MODULES
    # assembly loop) would race that patch — resolving too early against
    # an unpatched `DatabaseModule`. The lazy proxy defers to
    # `_get_api_token_resolver()` on the FIRST per-request `.resolve()`
    # call instead, matching the same lazy-singleton shape
    # `app.dependencies.get_auth_context` already uses.
    auth_router = create_auth_router(
        auth_router_deps,
        settings,
        api_token_resolver=_LazyApiTokenResolver(),
        legacy_jwt_resolver=_legacy_jwt_resolver,
    )

    return ModuleRegistration(
        routers=[
            auth_router,
            settings_router,
            limites_geracao_router,  # GET/PUT /api/settings/limites-geracao (geracao-contract 9.4.1)
            julia_agente_router,
            build_julia_grant_router(get_auth_context),  # PUT/DELETE /api/platform/grants/agents (Julia-line D2-D5)
            julia_roteamento_router,
            julia_ferramentas_router,
            criacao_ferramentas_router,
            julia_onboarding_router,
            julia_conhecimento_router,
            julia_conversas_router,  # BEFORE julia_perguntas_router: `/contatos/{id}/notas` vs its `/contatos/{c}/{chat}`
            julia_relatorio_destino_router,  # BEFORE julia_perguntas_router: `/contatos/{id}/relatorios` vs its `/contatos/{c}/{chat}`
            julia_perguntas_router,
            julia_visitas_router,
            julia_notificacoes_router,
            notificacoes_envio_router,  # /api/notificacoes/envio/* (the seed inbox is /api/notificacoes)
            julia_reengajamento_router,
            julia_videos_prontos_router,
            julia_cloud_router,
            julia_painel_router,
            julia_qualificacao_router,
            julia_envio_router,
            julia_relatorios_router,
            assistant_valor_router,
            julia_captacao_router,
            julia_equipes_router,
            julia_credito_router,
            julia_avaliacoes_router,
            julia_opt_outs_router,
            julia_post_instagram_router,
            julia_equipe_whatsapp_router,
            julia_protecao_router,
            julia_catalogo_router,
            integracao_vista_router,
            imovel_divergencias_router,
            imovel_video_youtube_router,
            imovel_videos_vista_import_router,
            imovel_video_youtube_reenvio_router,
            documentos_caixa_router,
            julia_especificacoes_router,
            julia_contatos_setoriais_router,
            julia_conhecimento_editor_router,
            whatsapp_router,
            assinatura_webhook_router,
            whatsapp_connections_router,
            intake_monitor_router,
            chat_router,
            calendar_router,
            google_router,
            meta_insights_router,
            meta_context_router,
            meta_content_router,
            meta_comments_router,
            meta_dms_router,
            integration_accounts_router,
            marcas_router,
            imoveis_router,
            vitrine_exclusivos_router,
            campanhas_router,
            campanhas_crud_router,
            portal_roi_router,
            clientes_router,
            painel_router,
            identificadores_router,
            custos_router,
        ],
        standard_routers=("health", "notificacoes", "team"),
        startup=[julia_reengajamento_worker.startup_hook, julia_videos_prontos_worker.startup_hook,
                 upload_recovery.startup_hook],
        shutdown=[julia_reengajamento_worker.stop_worker, julia_videos_prontos_worker.stop_worker,
                  upload_recovery.shutdown_hook],
    )


from app.modules.card_hub import register as _card_hub
from app.modules.email_marketing import register as _register_email_marketing
from app.modules.imovel_hub import register as _imovel_hub
from app.modules.leads import register as _leads
from app.modules.mailchimp import register as _mailchimp
from app.modules.media_creation import register as _register_media_creation
from app.modules.meta_ads import register as _meta_ads
from app.modules.n8n import register as _n8n
from app.modules.pipeline import register as _pipeline
from app.modules.pre_venda import register as _pre_venda
from app.modules.processos import register as _processos
from app.modules.portal_leads import register as _portal_leads
from app.modules.scheduling import register as _scheduling
from app.modules.agentes_financeiros import register as _agentes_financeiros
from app.modules.permutas import register as _permutas
from app.modules.condominios import register as _condominios
from app.modules.certidoes import register as _certidoes
from app.modules.matriculas import register as _matriculas
from app.modules.youtube import register as _youtube
from app.modules.instagram import register as _instagram
from app.modules.simec import register as _simec
from app.modules.edicao_fotos import register as _edicao_fotos
from app.modules.imobshotai import register as _imobshotai
from app.modules.empresas import register as _empresas
from app.modules.transcricoes import register as _transcricoes
from app.modules.atendimento_blocos import register as _atendimento_blocos
from app.modules.supervisao import register as _supervisao
from app.modules.whatsapp_chat import register as _whatsapp_chat
from app.modules.agenda import register as _agenda
from app.modules.vista_saida import register as _vista_saida
from app.modules.chaveiro import register as _chaveiro
from app.modules.parceiros import register as _parceiros

# Append W2.2 (email_marketing) / W2.3 (scheduling) / W2.4 (media_creation)
# / Phase 8 (youtube) / Leads-module (leads) / Meta-Ads-console (meta_ads)
# module ``register`` callables here — the assembly loop below needs NO
# edit.
#
# 🔴 `_card_hub` is placed FIRST, deliberately BEFORE
# `_register_media_wiring` — route-ordering hazard, not an arbitrary
# choice. `_register_media_wiring`'s ``clientes_router`` declares a bare
# ``GET/PATCH /{cliente_id}`` (one path segment, plain-string matcher —
# FastAPI/Starlette do not auto-derive a UUID regex from the Python type
# hint). `card_hub`'s ``GET/POST /api/clientes/tags`` is a literal
# 1-segment path with the SAME shape, and Starlette matches the app's
# route table in REGISTRATION order across every mounted router, not
# just within one — the first structural match wins even if its own
# type coercion then 422s (this is exactly why ``clientes_router.py``
# itself declares ``/revisao`` before its own ``/{cliente_id}``; the
# same hazard now spans two routers, so it is resolved at the MODULES
# level instead of inside either router). Every other card_hub path is
# disambiguated by segment count or a distinct literal 2nd segment, so
# no other module needs reordering for this.
MODULES = [
    _card_hub,
    _register_media_wiring,
    _imovel_hub,
    _youtube,
    _register_email_marketing,
    _scheduling,
    _register_media_creation,
    _transcricoes,
    _mailchimp,
    _leads,
    _meta_ads,
    _pipeline,
    _processos,
    _pre_venda,
    _n8n,
    _portal_leads,
    # The two workflows retired out of the ERP (the `emissoes` wave). Both sit
    # LAST and their position is free — each owns a unique 2-segment literal
    # prefix (`/api/matriculas`, `/api/certidoes`) and neither declares a
    # 1-segment dynamic path at its prefix root, so neither can shadow nor be
    # shadowed by the `clientes_router` hazard documented above.
    #
    # Both `register()` calls configure a stranded-extraction / stale-resultado
    # sweep at import time, which is why they must be entries here rather than
    # lazy imports: registration has to precede `start_scheduler()` in
    # app/lifespan.py or the sweep silently never runs.
    _matriculas,
    _certidoes,
    # Position is free for the same reason the two above are: a unique
    # 2-segment literal prefix (`/api/agentes-financeiros`) with no 1-segment
    # dynamic path at its root, so it can neither shadow nor be shadowed by
    # the `clientes_router` hazard documented above. Declares no upload route,
    # so unlike `_matriculas` it needs no `_MAX_BODY_PATH_OVERRIDES` entry,
    # and schedules no sweep.
    _agentes_financeiros,
    # Same reasoning again: `/api/permutas` is a unique 2-segment literal
    # prefix. Its OWN internal order matters and is handled inside its router
    # (`/matches` and `/gerar` are declared before `/{ativo_id}`), not here.
    _permutas,
    # `/api/condominios` -- unique 2-segment literal prefix, no 1-segment dynamic
    # path at its root; its own `/sugerir` is declared before `/{id}`. No upload,
    # no sweep.
    _condominios,
    # Edição de Fotos (R1). `/api/edicao-fotos/<section>` is a unique literal
    # prefix with no 1-segment dynamic path at its root, so its position is
    # free. Declares one upload route (see `_MAX_BODY_PATH_OVERRIDES`),
    # registers its own two seed-scheduler jobs from `register()` (W8: daily
    # model notes + PTAX backfill), and its job worker starts from
    # app/lifespan.py (EDICAO_FOTOS_WORKER_ENABLED = kill switch; the live
    # pause is the `processamento_ativo` platform setting).
    _edicao_fotos,
    # ImobShotAI (IMOBSHOTAI-CONTRACT.md). `/api/imobshotai/{lotes,cards}` -- unique literal prefix, literal first
    # segments only, no upload route, no scheduler job. Position is free.
    _imobshotai,
    # P0c (`sw-drive-extraction`). `/api/empresas` is a unique literal
    # prefix — `{empresa_id}` is not a 1-segment path at the router's own
    # root the `clientes_router` hazard could shadow, so position is free.
    # Declares one upload route (see `_MAX_BODY_PATH_OVERRIDES`) and
    # registers its own Cartão CNPJ extraction recovery sweep from
    # `register()`. `GET/POST /api/clientes/{cliente_id}/empresas` (the
    # card's listing/manual-link routes) are spliced into `_card_hub`'s
    # router instead — see `card_hub/empresas_service.py`.
    _empresas,
    # Instagram insights (Instagram Business Login). `/api/instagram/accounts/...`
    # is a unique literal prefix with no 1-segment dynamic path at its root, so
    # its position is free. Registers the `instagram_daily_snapshot` job from
    # `register()` (must precede `start_scheduler()` in app/lifespan.py).
    _instagram,
    # SIMEC (marketing-intelligence P1). `/api/simec/...` is a unique literal
    # prefix with no 1-segment dynamic path at its root (`/accounts`,
    # `/config`, `/readouts/{id}` are all literal first segments), so its
    # position is free. No upload route, no scheduler job.
    _simec,
    # maya-blocks S2. `/api/atendimento-blocos` is a unique literal prefix with no 1-segment dynamic path at
    # its root, so its position is free. No upload route, no scheduler job; importing its router binds the
    # `novo_lead` -> sdr handoff sink on the Julia event bus.
    _atendimento_blocos,
    # Supervisão (Maya, maya-blocks S3). `/api/supervisao/...` is a unique literal
    # prefix with only literal 1st segments (`/scorecards`, `/handoffs`, `/config`),
    # so its position is free. No upload route. Registers its two seed-scheduler
    # jobs (07:00 SP scorecards + report, 15-min handoff sweep) from `register()`.
    _supervisao,
    # WhatsApp chat window (sw-whatsapp-chat-janela). `/api/whatsapp-chat/...` is a unique literal prefix with only
    # literal 1st segments (`/conversa`, `/enviar`, `/linhas`), so its position is free. No upload route, no job.
    _whatsapp_chat,
    # Agenda + Tarefas (one-agentic-ops, frente agenda). `/api/agenda/...` is a unique literal prefix; inside it
    # literal segments (`/tarefas/por-dia`, `/google/conexoes/adotar-org`) are declared before `{id}`. No upload
    # route. Registers its three seed-scheduler jobs (Google push 2 min, Google pull 10 min, reminders 03:10).
    _agenda,
    _vista_saida,
    # `/api/chaveiro` -- key custody (migration 432); unique literal prefix.
    _chaveiro,
    # `/api/parceiros` -- partner corretores as their own SW object (migration 432); unique literal prefix.
    _parceiros,
]

# ─── Assembly (module-agnostic — do not special-case modules here) ───

_routers: list = []
_standard: list[str] = []
#: Lifespan hooks contributed by modules (see ``ModuleRegistration.startup``); read by
#: ``app.lifespan`` at request time (late import -- ``app.main`` imports ``app.lifespan``).
STARTUP_HOOKS: list = []
SHUTDOWN_HOOKS: list = []
for _register in MODULES:
    _reg = _register()
    _routers.extend(_reg.routers)
    STARTUP_HOOKS.extend(_reg.startup)
    SHUTDOWN_HOOKS.extend(_reg.shutdown)
    for _name in _reg.standard_routers:
        if _name not in _standard:
            _standard.append(_name)

# Suporte: the help bubble's chat + support tickets (seed organs); triage is Core's.
from app.suporte_ajuda import ajuda_router, suporte_router  # noqa: E402

_routers.extend([ajuda_router, suporte_router])

# Static, keeper-auditable literal of the standard-router set the MODULES
# seam resolves at runtime. The MODULES registration stays the runtime
# source-of-truth; this asserts they agree (loud — no silent drift).
#
# NOTE: this is the MODULE-CONTRIBUTED base only. Product-GLOBAL standard
# routers (page-visibility, etc.) are NOT module-contributed — they are added
# on top in the create_product_app `standard_routers` literal below. So that
# opt-in list = _STANDARD_ROUTERS ∪ {product-global additions}; the two
# literals intentionally differ. The create_product_app call site remains a
# plain string-list literal so check_standard_routers_audit can parse it.
_STANDARD_ROUTERS = ["health", "notificacoes", "team", "ai_outputs", "ai_feedback"]
assert _standard == _STANDARD_ROUTERS, (
    f"standard_routers drift: MODULES resolved {_standard!r} but the "
    f"keeper-audited literal is {_STANDARD_ROUTERS!r}. Update _STANDARD_ROUTERS "
    f"to match the MODULES seam (and re-audit)."
)

# Per-route body-size cap. The app-wide default (`settings.max_body_bytes`,
# 1 MB — see `noctusai_seed.ProductSettings`) exists to DoS-guard inbound
# webhooks; browser uploads legitimately exceed it and need their own,
# larger, per-route ceiling instead of weakening the default everywhere.
# The longest matching prefix wins (see
# `noctusai_lib.api.middleware.MaxBodySizeMiddleware`).
_MAX_BODY_PATH_OVERRIDES = {
    # Browser drag-and-drop video upload (POST /api/videos/upload[/from-code]).
    # `stage_browser_upload` streams straight to disk (no full-body
    # buffering), so the ceiling only needs to bound worst-case disk use
    # per upload, not memory — 500 MB comfortably covers a phone/drone
    # property walkthrough video (typically 100-300 MB for a few minutes
    # of 1080p/4K) while still refusing an unbounded multi-GB stream.
    "/api/videos/upload": 500 * 1024 * 1024,  # 500 MB
    # Client document/photo upload (POST /api/clientes/{cliente_id}/documentos
    # — card_hub, lead-card-hub Phase 2, migration 057). `{cliente_id}` is a
    # dynamic UUID path param BEFORE the segment that needs the bigger cap,
    # so a plain prefix can't express this: `/api/clientes` alone would also
    # raise the cap on every JSON clientes route (list/create/tags/timeline/
    # notas/...), silently weakening the guard everywhere else under this
    # router. The `*` wildcard matches exactly that one dynamic segment and
    # nothing else (see `noctusai_lib.api.middleware.MaxBodySizeMiddleware`'s
    # docstring). Unlike the video path, `upload_documento_route` reads the
    # WHOLE file into memory (`await file.read()`) before handing it to
    # storage, so this ceiling bounds memory, not just disk — 30 MB covers a
    # phone photo (3-8 MB) and a larger HDR/RAW-derived export (brief:
    # "25 MB+") with headroom, while staying far below the video path's
    # disk-bound 500 MB. `documentos_service.MAX_UPLOAD_BYTES` (25 MB) is the
    # real business-policy limit and stays comfortably under this outer
    # bound — the middleware is the platform-wide safety net, not the policy.
    "/api/clientes/*/documentos": 30 * 1024 * 1024,  # 30 MB
    # Imóvel document upload (POST /api/imoveis/{codigo}/documentos —
    # imovel_hub, migration 075). Same `*` wildcard reasoning as the clientes
    # path above: `{codigo}` is a dynamic segment BEFORE the one that needs
    # the bigger cap, so a plain `/api/imoveis` prefix would also raise the
    # ceiling on every JSON imoveis route (list/filtros/caracteristicas/sync),
    # weakening the guard where it is doing real work.
    #
    # 50 MB rather than the clientes path's 30: a certidão de matrícula with
    # decades of averbações is routinely 20-40 pages of scan, where an RG is
    # one photo. `imovel_hub.documentos_service.MAX_UPLOAD_BYTES` (40 MB) is
    # the business-policy limit and stays under this outer bound — the
    # middleware is the platform-wide safety net, not the policy.
    "/api/imoveis/*/documentos": 50 * 1024 * 1024,  # 50 MB
    # Cartão CNPJ upload (POST /api/empresas/{empresa_id}/documentos —
    # migration 167, P0c). Same `*` wildcard reasoning as the clientes/
    # imoveis entries above: `{empresa_id}` is a dynamic segment before the
    # one that needs the bigger cap. 30 MB, same as the clientes path —
    # `empresas.documentos_service.MAX_UPLOAD_BYTES` (30 MB) is the
    # business-policy limit and stays at (not under) this outer bound, a
    # Cartão CNPJ being a one/two-page scan like an RG rather than a
    # multi-page matrícula.
    "/api/empresas/*/documentos": 30 * 1024 * 1024,  # 30 MB
    # Financiamento/escritura upload (POST
    # /api/clientes/{cliente_id}/financiamento/documentos — migration 078).
    # A SEPARATE entry from the `/api/clientes/*/documentos` one above even
    # though both sit under `/api/clientes/{id}`: the wildcard matches exactly
    # one dynamic segment, so `/api/clientes/*/documentos` does not cover
    # `/api/clientes/*/financiamento/documentos`. Without this line the
    # financing uploads would silently fall back to the platform default and
    # reject an ordinary imposto de renda PDF.
    #
    # 30 MB, same as the clientes path: `financiamento_service`'s own
    # MAX_UPLOAD_BYTES (25 MB) is the business-policy limit and stays under it.
    "/api/clientes/*/financiamento/documentos": 30 * 1024 * 1024,  # 30 MB
    # Contrato upload — create (POST /api/clientes/{cliente_id}/contratos)
    # and new version (POST /api/clientes/{cliente_id}/contratos/{contrato_id}
    # /versoes — migration 106). Two entries, one dynamic-segment-count each,
    # for the same reason the financiamento entry above is separate from the
    # plain clientes path: pattern keys match on exact segment shape.
    #
    # 30 MB, same as the other card_hub document surfaces:
    # `contratos_service.MAX_UPLOAD_BYTES` (25 MB) is the business-policy
    # limit and stays under this outer bound.
    "/api/clientes/*/contratos": 30 * 1024 * 1024,  # 30 MB
    "/api/clientes/*/contratos/*/versoes": 30 * 1024 * 1024,  # 30 MB
    # Migration 157 — the scanned signed PDF of a PHYSICAL contract
    # (POST .../contratos/{contrato_id}/assinatura-fisica), stored through
    # the same 25 MB-policy version store.
    "/api/clientes/*/contratos/*/assinatura-fisica": 30 * 1024 * 1024,  # 30 MB
    # Checklist-extra upload (POST
    # /api/clientes/{cliente_id}/checklist-extras/{extra_id}/documento —
    # card_hub, migration 083). A THIRD `/api/clientes` entry, for the same
    # reason the financiamento one is a second: pattern keys match on exact
    # segment count, so neither of the entries above covers this five-segment
    # shape. It routes through `documentos_service.upload_documento` — the same
    # 25 MB business-policy limit and the same whole-file-into-memory read — so
    # it gets the same 30 MB outer bound as the plain clientes path. Without
    # this line an operator attaching an ordinary phone photo (3-8 MB) to a
    # checklist line would get a 413 from the middleware, before the route that
    # would have accepted it ever ran.
    "/api/clientes/*/checklist-extras/*/documento": 30 * 1024 * 1024,  # 30 MB
    # Segundo Cérebro file import (POST
    # /api/media-creation/cerebro/brains/{brain_id}/imports/file —
    # `media_creation.routers.cerebro_fontes`). `{brain_id}` is a dynamic
    # segment, so the `*` wildcard. The handler reads the file into memory
    # (capped at `MAX_FILE_BYTES` = 20 MB, the business-policy limit) — this
    # outer bound adds 512 KB of multipart overhead. The module mirrors the
    # same entry in its own `MAX_BODY_PATH_OVERRIDES` (pinned by a test).
    "/api/media-creation/cerebro/brains/*/imports/file": 20 * 1024 * 1024 + 512 * 1024,
    # Esteira post card hub uploads (documentos + checklist-extra documento) — mirrored in
    # `media_creation.routers.esteira.MAX_BODY_PATH_OVERRIDES`; 30 MB like the other card hubs.
    "/api/media-creation/esteira/posts/*/documentos": 30 * 1024 * 1024,
    "/api/media-creation/esteira/posts/*/checklist-extras/*/documento": 30 * 1024 * 1024,
    # Voice transcription upload (POST /api/transcricoes — `transcricoes.router`)
    # and its Cérebro delegate (POST /api/media-creation/cerebro/brains/{brain_id}/
    # answers/{question_id}/audio — endpoint 13). The business cap is 15 MB
    # (`TranscriptionLimits.max_bytes`, enforced by the route's stream cut -> 413
    # `arquivo_grande`); this outer bound adds 512 KB of multipart framing. Both
    # modules mirror their entries in their own `MAX_BODY_PATH_OVERRIDES`.
    # Estruturas import (POST /api/media-creation/estruturas/importacoes -- `media_creation.routers.estruturas_importacao`,
    # EST-3). A platform-admin-only route that takes the parsed JSON document as the body: the reference file is ~2.9 MB
    # and the corpus grows, so the default 1 MB would silently cap it (contract 6.3). Declared up front by EST-1
    # (collision class C3) so the router slice only registers the route. Not a multipart upload: the boot-time
    # `UploadFile` derivation does not need it, `tests/test_max_body_path_overrides.py` pins it.
    "/api/media-creation/estruturas/importacoes": 16 * 1024 * 1024,  # 16 MiB
    "/api/transcricoes": 15 * 1024 * 1024 + 512 * 1024,
    # processo_venda documents: the assistant BFF streams the bytes (server to server), <= 50 MB per document (contract 5.9).
    "/api/assistant/processos/*/documentos/*/conteudo": 50 * 1024 * 1024 + 64 * 1024,
    # A lead's document (pre_venda), same BFF hop and the same 50 MB business bound (`pre_venda/documentos.py`).
    "/api/assistant/pre-venda/*/documentos/*/conteudo": 50 * 1024 * 1024 + 64 * 1024,
    "/api/media-creation/cerebro/brains/*/answers/*/audio": 15 * 1024 * 1024 + 512 * 1024,
    # Chatbot platform-chat file staging (POST /api/chat/upload-file —
    # `chat_router.stage_chat_file`). No dynamic segment, plain prefix.
    # `stage_browser_upload` streams straight to disk with
    # `shutil.copyfileobj` (no full-body buffering) — the SAME staging
    # helper `/api/videos/upload` above uses — and the asset being staged
    # is the same class (a video the chatbot's `prepare_upload_from_file`
    # tool later hands off to the YouTube upload pipeline), so this gets
    # the same 500 MB outer bound rather than a smaller, mismatched one.
    # There is no separate business-policy constant to derive from here —
    # `stage_chat_file` itself enforces no size cap — this bound is set by
    # analogy to `/api/videos/upload`'s reasoning above.
    "/api/chat/upload-file": 500 * 1024 * 1024,  # 500 MB
    # Chatbot message WITH an optional attachment (POST /api/chat/message —
    # `chat_router.chat_message`, `file: UploadFile | None = File(None)`).
    # A SEPARATE entry from `/api/chat/upload-file` above: pattern keys match
    # on exact segment count and this is a different path, so the sibling
    # entry does not cover it. It was missed when the fleet ceilings were
    # first declared and was caught by the boot-time derivation added in the
    # same wave — the optional `| None` form is easy to overlook by eye,
    # which is precisely why the derivation exists.
    #
    # Same 500 MB as `/api/chat/upload-file`: this route hands the attachment
    # to the SAME `stage_browser_upload` disk-streaming helper (no full-body
    # buffering), and explicitly branches on `video/*` to register the file
    # for the YouTube upload pipeline — so it carries the same asset class
    # and deserves the same outer bound, not a smaller mismatched one.
    "/api/chat/message": 500 * 1024 * 1024,  # 500 MB
    # Leads spreadsheet import — preview (dry-run parse, writes nothing)
    # and commit (parses + upserts), POST /api/leads/import/{preview,commit}
    # (`app/modules/leads/routers/imports.py`). Both plain prefixes, no
    # dynamic segment. Both read the whole uploaded workbook into memory
    # (`await file.read()`) before handing it to `import_service`, and
    # both accept the exact same upload shape, so they share one bound.
    # No business-policy byte limit exists in `import_service` /
    # `xlsx_reader` to derive from — this is a JUDGMENT call, not a
    # derived number: the source is the "CONTROLE LEADS" master
    # spreadsheet the leads module's docstring describes as having run
    # up to 29 sheets; XLSX's binary/compressed format keeps even a large
    # multi-sheet workbook well under this bound in practice, so 50 MB
    # gives comfortable headroom for the largest realistic historical
    # export without meaningfully weakening the platform-wide guard.
    "/api/leads/import/preview": 50 * 1024 * 1024,  # 50 MB
    "/api/leads/import/commit": 50 * 1024 * 1024,  # 50 MB
    # Matrícula PDF upload (POST /api/matriculas/extrair — the `matriculas`
    # module, ported from the ERP surface being retired). Plain prefix, no
    # dynamic segment. The handler reads the whole file into memory
    # (`await file.read()`) before handing the bytes to the seed transcriber,
    # so this ceiling bounds memory, not just disk. 20 MB matches
    # `app.modules.matriculas.router.MAX_FILE_SIZE`, which is the real
    # business-policy limit and the number the user-facing "Máximo: 20MB"
    # message is derived from; the middleware stays the outer safety net, not
    # the policy. A certidão de matrícula with decades of averbações is
    # routinely 20-40 pages of scan, which lands comfortably inside it.
    #
    # This key is declared BEFORE the module is appended to MODULES (the
    # module lands in a peer branch). That is deliberate and inert: the
    # middleware matches longest-prefix against the live route table, so
    # until a router serves this path the entry can never fire. Declaring it
    # first is what lets the module's own branch commit at all —
    # `check_upload_route_body_override` is a blocking pre-commit gate and
    # `noctusai_seed.upload_route_overrides` REFUSES TO BOOT an upload route
    # with no ceiling, so the alternative was an engineer bypassing a keeper.
    "/api/matriculas/extrair": 20 * 1024 * 1024,  # 20 MB
    # Manual certidão upload (POST /api/certidoes/resultados/{resultado_id}/upload
    # — the `certidoes` module, ported from the same ERP surface). The operator
    # uses this when automated issuance failed and they fetched the PDF by hand,
    # so it feeds the identical post-download pipeline.
    #
    # `{resultado_id}` is a dynamic segment BEFORE the one needing the ceiling,
    # so a plain prefix cannot express it: `/api/certidoes` alone would also
    # raise the cap on every JSON route under that router (consultas, tipos,
    # fila-tjsp), weakening the guard where it does real work. The `*` wildcard
    # matches exactly that one segment — the same reasoning the four
    # `/api/clientes/*/...` entries above document.
    #
    # `upload_certidao_manual` does `await file.read()`, so this bounds memory
    # rather than disk. 25 MB matches ERP's ceiling for the same route and
    # covers a multi-page scanned certidão.
    #
    # Declared ahead of the module for the same reason as the matrícula entry
    # above: inert until a router serves the path, and its absence is what
    # blocks the module's own branch from committing at all.
    "/api/certidoes/resultados/*/upload": 25 * 1024 * 1024,  # 25 MB
    # Edição de Fotos photo upload (POST /api/edicao-fotos/lotes/{lote_id}/fotos
    # — `app.modules.edicao_fotos.routers.lotes`). `{lote_id}` is a dynamic
    # segment before the one needing the ceiling, hence the `*`: a plain
    # `/api/edicao-fotos/lotes` prefix would also raise the cap on every JSON
    # batch route (create/submit/retry/vista).
    #
    # Derived, not guessed: the route accepts at most
    # `MAX_FILES_PER_REQUEST` (10) files per call, each capped by the
    # business limit of 25 MB (`noctusai_lib.domain.photo_editing.types.
    # MAX_BYTES_PER_PHOTO`, owner decision) → 250 MB of payload plus
    # multipart framing = `UPLOAD_ROUTE_MAX_BODY_BYTES` (256 MB). Starlette
    # spools each part to disk and the route reads one file at a time, so
    # memory stays bounded by one photo, not by this ceiling.
    "/api/edicao-fotos/lotes/*/fotos": 256 * 1024 * 1024,  # 256 MB
    # One resumable-upload PART (seed `resumable_uploads`: <= max_part_size 16 MiB + 64 KiB framing).
    "/api/edicao-fotos/uploads/*/parts/*": 16 * 1024 * 1024 + 64 * 1024,
    # Edição de Fotos reference-pair upload (POST /api/edicao-fotos/referencias
    # — contract §5, the before+after pair of the platform pool;
    # `app.modules.edicao_fotos.routers.referencias`). Derived: exactly two
    # files per call (`antes` + `depois`), each capped at
    # `MAX_BYTES_PER_SIDE` (25 MB, the photo business limit) → 50 MB of
    # payload plus multipart framing = `UPLOAD_ROUTE_MAX_BODY_BYTES` (52 MB).
    "/api/edicao-fotos/referencias": 52 * 1024 * 1024,  # 52 MB
}

# ─── Tier 0: the operator-entered, encrypted key store ───────────────
#
# `Configurações → Chaves de API` writes `openai_api_key` /
# `infosimples_token` / `infosimples_email_envio` into
# `social_wiring.credentials`, Fernet-encrypted. Reading them back is NOT
# automatic: the seed chain (`org_settings` → `platform_settings` → env)
# knows nothing about a product-local store, and the consumers do not all
# take the same road to a key —
#
#   * certidões' AI analysis goes through `chat_completion`, which resolves
#     via `LLMConfig.key_provider`;
#   * the matrícula transcriber calls `resolve_credential` DIRECTLY
#     (`documents/transcription.py::_get_analyze`).
#
# Wiring only `llm_config=` would therefore fix the first and leave the
# second blind — and it would ALSO discard what `create_product_app` builds
# into the default config from settings (the Redis response cache, the
# `<schema>.llm_usage` sink, and the budget guardrails that depend on it),
# because that parameter is an all-or-nothing replacement.
#
# So the override goes in at the root, where every consumer already looks.
# Registered BEFORE `create_product_app` so no request can race it.
#
# 🔴 The failure this closes is a FALSE GREEN, not a missing feature: the
# certidões pre-flight check reads the product store and passes, then the
# real call resolves through the seed chain and finds nothing. The operator
# would see "chave configurada" and a failed extraction at the same time.
def _local_api_key(key: str, org_id):
    """Tier-0 reader: this org's encrypted, operator-entered key or None.

    Deliberately store-ONLY. `api_keys_store.resolve_api_key` falls back to
    `resolve_credential`, so registering that here would recurse forever.
    Unmanaged keys short-circuit before any client is built, keeping this
    off the hot path for every other credential in the product.
    """
    from app.services.api_keys_store import (
        build_api_key_store,
        get_spec,
        read_local_api_key,
    )

    if org_id is None or get_spec(key) is None:
        return None
    stored = read_local_api_key(build_api_key_store(), str(org_id), key)
    return (stored.tokens or {}).get("value") if stored else None


register_credential_override(_local_api_key)

# Seed finance organ (`/api/finance/*`, `social_wiring.fin_*`). Unrelated to the `agentes_financeiros` module
# (a registry of financing banks, `/api/agentes-financeiros`).
finance_organ = mount_finance(
    schema="social_wiring",
    auth_dependency=get_current_user_org,
    get_admin_client=get_admin_client,
    get_core_client=get_core_client,
)

# Line policy v1: parse WAHA_LINE_POLICIES NOW so a malformed value fails the BOOT, not the first WhatsApp request
# (KB § CONTEXT/INTEGRATIONS/whatsapp.md § 6a).
from noctusai_lib.integrations.whatsapp import load_line_policies_from_env  # noqa: E402

load_line_policies_from_env()

app = create_product_app(
    name="Social Wiring",
    schema="social_wiring",
    settings=settings,
    # 🔴 Chave sem a qual este produto NÃO deve subir em produção. O guard de
    # boot aborta listando as faltantes, e `noctus.dev.predeploy_check` lê esta
    # mesma lista estaticamente — a lacuna aparece antes do deploy.
    #
    # ENCRYPTION_KEY: `app/services/credential_vault.py` RECUSA gravar sem ela
    # (`EncryptionNotConfigured` → 503) em vez de guardar token em claro. Sem a
    # chave, TODA integração deste produto — Google, Meta, Instagram, Gmail,
    # Mailchimp, WhatsApp — fica inoperante, e o sintoma aparece uma a uma, no
    # primeiro OAuth de cada uma, nunca no deploy.
    required_prod_config=["ENCRYPTION_KEY"],
    version="0.1.0",
    limiter=limiter,
    # Module-contributed base (_STANDARD_ROUTERS) + product-global "status_paginas".
    standard_routers=["health", "notificacoes", "team", "ai_outputs", "ai_feedback", "status_paginas"],
    # Roles are per MARKET (2026-11-08): social-wiring is the real-estate product, so
    # its Equipe offers the base roles + `corretor`. → KB § 03-SEED-ARCHITECTURE.md (team).
    team=TeamPolicy.for_market("real_estate"),
    routers=_routers,
    organs=[finance_organ],
    # Conversation buffer + worker — boots the seed-backed
    # ConversationBufferService and the polling worker that drains the
    # debounce queue. See app/lifespan.py for the contract.
    lifespan_startup=on_startup,
    lifespan_shutdown=on_shutdown,
    max_body_path_overrides=_MAX_BODY_PATH_OVERRIDES,
    # Uncomment when this product registers AI features in
    # `app/services/ai_consent_features.py`:
    # consent_features="app.services.ai_consent_features",
)

# Contract §B.0 / §E.6: audit every call resolved from a product token
# (`social_wiring.api_token_audit`, created by migration 105), best-effort and
# logged loudly on failure, never altering the response. Added after
# `create_product_app` so the middleware wraps the fully built app. The
# product-token surface here is Julia's read tools (`julia_ferramentas_router`) + the criacao tools (`criacao_ferramentas_router`).
app.add_middleware(ApiTokenAuditMiddleware, audit_writer=LazyApiTokenAuditWriter())

# Pre-rename Lais URLs keep working for one release (see the class docstring). Added LAST so it is the OUTERMOST
# layer: the path is rewritten before body-size / audit / routing look at it.
from app.middleware import LegacyLaisPathAlias  # noqa: E402

app.add_middleware(LegacyLaisPathAlias)
