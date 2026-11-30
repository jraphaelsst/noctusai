"""Work-queue organ (`dem_*`): the operational demand queue of an org -- ADR one-agentic-ops §B.

A demand is a dated first-class row owned by a PRINCIPAL (user | agent); every lifecycle change is ONE intent RPC that
updates the row and appends an immutable intent-named event in the SAME transaction (EOA). `situacao` is a projection of the
events (`projection.reconcile` / `sql.reconcile_sql`), the diário de bordo is the events grouped by local day (`dem_diario`).

Pieces:
    sql.work_queue_migration(cfg, schema)   the DDL + RPCs (tables service-only, tier:org)
    store.build_work_queue_store(cfg, ...)  Protocol + Fake + Supabase ledger + factory
    service.WorkQueueService                reads, intents, assignment seam (`ResponsavelResolver`), `on_event` hook
    producer.criar_demanda / emitir_periodica   the hook other modules and agents call
    router.make_work_queue_router(...)      `/api/demandas`, per-frente gated through an injected `FrontAccess` dependency
    guards.work_queue_guard_probes(schema)  behaviour probes of every emitted guard
"""
from .access import NIVEL_READ, NIVEL_WRITE, FrontAccess, FrontSet, allow_all_fronts
from .config import NIVEIS_PADRAO, NivelSpec, WorkQueueConfig, WorkQueueContext
from .errors import WorkQueueError
from .guards import work_queue_guard_probes
from .producer import PeriodicDemand, criar_demanda, emitir_periodica
from .projection import Drift, reconcile
from .router import make_work_queue_router
from .service import (
    AssignmentResponsavelResolver,
    ManualResponsavelResolver,
    Principal,
    ResponsavelResolver,
    WorkQueueService,
)
from .sql import WORK_QUEUE_MIGRATION_HEADER, reconcile_sql, work_queue_migration
from .store import FakeWorkQueueLedger, SupabaseWorkQueueLedger, WorkQueueLedger, WorkQueueStore, build_work_queue_store
from .types import EVENTOS, INTENTS, NIVEIS, SITUACOES

__all__ = [
    "AssignmentResponsavelResolver", "Drift", "EVENTOS", "FakeWorkQueueLedger", "FrontAccess", "FrontSet", "INTENTS",
    "ManualResponsavelResolver", "NIVEIS", "NIVEIS_PADRAO", "NIVEL_READ", "NIVEL_WRITE", "NivelSpec", "PeriodicDemand",
    "Principal", "ResponsavelResolver", "SITUACOES", "SupabaseWorkQueueLedger", "WORK_QUEUE_MIGRATION_HEADER",
    "WorkQueueConfig", "WorkQueueContext", "WorkQueueError", "WorkQueueLedger", "WorkQueueService", "WorkQueueStore",
    "allow_all_fronts", "build_work_queue_store", "criar_demanda", "emitir_periodica", "make_work_queue_router", "reconcile",
    "reconcile_sql", "work_queue_guard_probes", "work_queue_migration",
]
