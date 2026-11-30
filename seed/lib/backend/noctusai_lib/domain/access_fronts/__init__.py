"""Access fronts -- WHO (a user or an agent) may open WHICH front (a business area: follow-up, permutas, jurídico) of an org, at
which level (read | write). Profiles are business data, never org roles: owner/admin always pass; agents are deny-by-default.

The org's mode moves the rollout: `desligado` (nothing changes for users), `observar` (users are let through, every would-deny
is recorded as `negacao_observada` -- the evidence), `aplicar` (enforced). Every change is an intent-named event in `af_events`
written by its own RPC in the same transaction as the state row.

    cfg = AccessFrontsConfig(schema="social_wiring")
    sql = access_fronts_migration(cfg)                               # -> migrations/0NN_access_fronts.sql (render_organ_migration)
    svc = AccessFrontsService(build_access_fronts_store(cfg, supabase_client=admin), cfg, catalog=CATALOG)   # CATALOG: FrontSpec...
    require_front = make_require_front(auth, get_service=lambda: svc, resolve_principal=..., catalog=CATALOG)
    @router.get("/permutas", dependencies=[Depends(require_front("permutas", "read"))])
    sql += restrictive_front_policy_sql("social_wiring", "permutas", "permutas")   # optional DB backstop (RLS)

Hosts mount it with `noctusai_seed.organs.mount_access_fronts(...)`.
"""
from .config import AccessFrontsConfig
from .decision import Decision, decide
from .errors import FRENTE_INEXISTENTE, FRENTE_NEGADA, PERFIL_INEXISTENTE, AccessFrontsError, LedgerRefusal
from .guards import access_fronts_guard_probes
from .router import PrincipalResolver, make_access_fronts_router, make_require_front
from .service import AccessFrontsService
from .sql import (
    ACCESS_FRONTS_MIGRATION_HEADER,
    ACCESS_FRONTS_TABLES,
    APPEND_ONLY_TABLES,
    access_fronts_migration,
    restrictive_front_policy_sql,
)
from .store import (
    AccessFrontsLedger,
    AccessFrontsStore,
    FakeAccessFrontsLedger,
    SupabaseAccessFrontsLedger,
    build_access_fronts_store,
    table_specs,
)
from .types import EVENT_KINDS, MODOS, NIVEIS, PRINCIPAL_KINDS, FrontSpec, Principal, validate_catalog

__all__ = [
    "ACCESS_FRONTS_MIGRATION_HEADER", "ACCESS_FRONTS_TABLES", "APPEND_ONLY_TABLES", "AccessFrontsConfig", "AccessFrontsError",
    "AccessFrontsLedger", "AccessFrontsService", "AccessFrontsStore", "Decision", "EVENT_KINDS", "FRENTE_INEXISTENTE",
    "FRENTE_NEGADA", "FakeAccessFrontsLedger", "FrontSpec", "LedgerRefusal", "MODOS", "NIVEIS", "PERFIL_INEXISTENTE",
    "PRINCIPAL_KINDS", "Principal", "PrincipalResolver", "SupabaseAccessFrontsLedger", "access_fronts_guard_probes",
    "access_fronts_migration", "build_access_fronts_store", "decide", "make_access_fronts_router", "make_require_front",
    "restrictive_front_policy_sql", "table_specs", "validate_catalog",
]
