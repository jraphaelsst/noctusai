"""Production bindings of the Agent Studio seams (contract §J2; slice BE-RT).

The wave-1 routers declare four FAIL-CLOSED dependencies (503 until bound):
``get_eval_gate_dep`` / ``get_knowledge_catalog_dep`` (BE-DEF,
``studio_agents_router``) and ``get_eval_scheduler_dep`` /
``get_current_hash_dep`` (BE-KE, ``studio_evals_router``). :func:`install_studio_seams` binds them on the
product app through ``app.dependency_overrides`` — the seam those modules
document for exactly this — to:

* the gate → BE-KE's ``get_eval_gate`` (``SupabaseEvalGate``, or
  ``FakeEvalGate`` when no Supabase service-role key is configured);
* the catalog → :class:`~app.studio.catalog.StoreKnowledgeCatalog` over the
  SAME knowledge-store dependency the knowledge routes use;
* the run hash → ``get_compiled_hash_provider`` (the version compiled now);
* the scheduler → a closure that starts :class:`~app.studio.evals.EvalRunner`
  for the caller's org, built from the same dependency instances the route
  resolved, with its task strongly referenced on ``app.state``.

Every binding is itself a dependency graph over the product's other seams, so
a test that overrides a store/runtime/judge dependency reaches the bound
implementation too.
"""
from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import Depends, Request

from app.config import settings
from app.dependencies import (
    get_agent_runtime_dep,
    get_approval_broker_dep,
    get_llm_runtime_dep,
    require_admin,
    require_evals_run_access,
)
from app.routers.studio_agents_router import (
    get_compiled_hash_provider,
    get_compiled_partes_provider,
    get_consolidacao_store_dep,
    get_loop_service_dep,
    get_eval_gate_dep,
    get_knowledge_catalog_dep,
    get_studio_definition_store_dep,
)
from app.routers.studio_evals_router import (
    get_current_hash_dep,
    get_current_partes_dep,
    get_eval_scheduler_dep,
    get_eval_store_dep,
)
from app.routers.studio_knowledge_router import get_studio_knowledge_store_dep
from app.studio.bundles import configure_skill_refs_provider
from app.studio.catalog import StoreKnowledgeCatalog
from app.studio.spend import SpendSettlingRunWriter, get_spend_ceiling_dep
from noctusai_lib.api.auth.session import AuthContext

__all__ = [
    "get_eval_run_writer_dep",
    "get_eval_judge_dep",
    "studio_eval_gate",
    "studio_knowledge_catalog",
    "studio_eval_scheduler",
    "studio_seam_bindings",
    "install_studio_seams",
    "register_anthropic_credential_override",
]


def get_eval_run_writer_dep():
    """Seam over the eval-run writer (``app.stores.studio_eval_runs``)."""
    from app.stores.studio_eval_runs import get_eval_run_writer

    return get_eval_run_writer(settings)


def get_eval_judge_dep():
    """Seam over the eval judge — tests bind a deterministic fake."""
    from app.studio.evals import LlmJudge

    return LlmJudge()


def studio_eval_gate():
    """BE-KE's factory already returns ``FakeEvalGate`` without a service key."""
    from app.stores.studio_evals import get_eval_gate

    return get_eval_gate(settings)


def studio_knowledge_catalog(knowledge=Depends(get_studio_knowledge_store_dep)) -> StoreKnowledgeCatalog:
    return StoreKnowledgeCatalog(knowledge)


def studio_eval_scheduler(
    request: Request,
    # Same guard as the route it serves (POST .../evals/runs): `require_evals_run_access` -- a platform
    # admin, the platform-issued `studio:evals-run` token, or a dev-advisor `studio:publish` token (the
    # route enforces the kind). Was `require_admin` (user-only), then `require_publish_write`: invisible
    # to tests that fake this seam, each refused a legitimate token in production (2026-10-04, 2026-12-03).
    ctx: AuthContext = Depends(require_evals_run_access),
    evals=Depends(get_eval_store_dep),
    runs=Depends(get_eval_run_writer_dep),
    ceiling=Depends(get_spend_ceiling_dep),
    definitions=Depends(get_studio_definition_store_dep),
    catalog=Depends(get_knowledge_catalog_dep),
    runtime=Depends(get_agent_runtime_dep),
    llm_runtime=Depends(get_llm_runtime_dep),
    broker=Depends(get_approval_broker_dep),
    judge=Depends(get_eval_judge_dep),
    consolidacao=Depends(get_consolidacao_store_dep),
    loops=Depends(get_loop_service_dep),
):
    """``scheduler(run_id)`` for ``POST .../evals/runs`` (§J2.2): starts the
    runner for the CALLER's org in the background. The run row was created
    by that same request, in that org, so the org scope is never taken from
    anything but the authenticated context."""
    from app.routers.conversations_router import INSTANCE_ID, _track_background_task
    from app.studio.eval_driver import get_eval_turn_driver
    from app.studio.evals import EvalRunner
    from app.studio.vazamento import chamador_e_admin_da_plataforma

    runner = EvalRunner(
        evals=evals,
        runs=SpendSettlingRunWriter(runs, ceiling),  # settles the shared daily-ceiling reservation at run end
        definitions=definitions,
        catalog=catalog,
        runtime=runtime,
        llm_runtime=llm_runtime,
        broker=broker,
        judge=judge,
        instance_id=INSTANCE_ID,
        turn_timeout_seconds=float(settings.turn_timeout_seconds),
        guardar_vazamento=not chamador_e_admin_da_plataforma(ctx),
        turn_driver_factory=get_eval_turn_driver,
        consolidacao=consolidacao,
        loops=loops,
    )
    app_state = request.app.state

    def _schedule(run_id: UUID) -> None:
        task = runner.schedule(ctx.org_id, run_id)
        _track_background_task(app_state, task)

    return _schedule


def studio_seam_bindings() -> dict[Any, Any]:
    return {
        get_eval_gate_dep: studio_eval_gate,
        get_knowledge_catalog_dep: studio_knowledge_catalog,
        get_eval_scheduler_dep: studio_eval_scheduler,
        # The hash a new eval run is stamped with = the version compiled NOW
        # by THE compiler (fail-closed 503 until bound).
        get_current_hash_dep: get_compiled_hash_provider,
        # eval consolidation: the per-part hashes of the same compile (what a default run compares per case)
        get_current_partes_dep: get_compiled_partes_provider,
    }


def register_anthropic_credential_override() -> None:
    """The eval judge calls ``noctusai_lib``'s ``chat_completion``, whose key
    resolves through the seed credential chain (``org_settings`` →
    ``platform_settings`` → env). This product's Anthropic key is DB-first on
    its own Credenciais store — without this tier-0 override the judge would
    read a stale env value (or none) while the runtime uses the rotated one:
    the split ``register_credential_override`` exists to close. Only
    ``anthropic_api_key`` is answered; everything else falls through."""
    from app.credentials.resolver import get_credential_resolver
    from noctusai_lib.config.credentials import register_credential_override

    def _agents_credentials(key: str, org_id: Any) -> str | None:
        if key != "anthropic_api_key":
            return None
        return get_credential_resolver(settings).anthropic_api_key()

    register_credential_override(_agents_credentials)


def _skills_runtime():
    """Per-call resolution of the shared skill library (Fake without a service key)."""
    from app.stores.skills_biblioteca import get_skills_store

    return get_skills_store(settings)

class _PadraoReaderLazy:
    """The standards store resolved at call time (``get_padrao_store`` needs a live client, absent at import)."""

    def obter_versao(self, versao_id: UUID):
        from app.qualificacao.store import get_padrao_store

        return get_padrao_store(settings).obter_versao(versao_id)

    def obter_versao_publicada(self, chave: str):
        from app.qualificacao.store import get_padrao_store

        return get_padrao_store(settings).obter_versao_publicada(chave)


def install_studio_seams(app: Any) -> None:
    app.dependency_overrides.update(studio_seam_bindings())
    # Julia v2 D7/D8: every compile site reads the version's pinned library skills through one slot.
    configure_skill_refs_provider(_skills_runtime)

    # The studio compile covers the pinned qualification standard (the hash a publish judges = the hash a turn runs).
    from app.studio.bundles import configure_padrao_reader

    configure_padrao_reader(_PadraoReaderLazy())
    # The mechanism-eval gate's turn driver: the LIVE adapter over the real channel turn path (A-RT2). It reports
    # `tipo='live'` only when no provider seam is injected (the real model produced the turns).
    from app.studio.eval_driver import configure_eval_turn_driver
    from app.studio.eval_driver_live import make_live_eval_driver_factory

    configure_eval_turn_driver(make_live_eval_driver_factory())
