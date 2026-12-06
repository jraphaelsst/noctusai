"""Record access -- who may see ONE record (a stream), event-sourced (`acesso_concedido` / `acesso_revogado`).

Second consumer of the "participants of a stream" shape (first: `agents.thread_participantes` + `_eventos`, which holds
agent STATE per thread and keeps its own audit table); this organ is the user-grant version on the event store.

    cfg = RecordAccessConfig(schema="social_wiring", stream_types=("processo_venda",))
    sql = record_access_migration(cfg.schema)               # after event_store_migration; policies call has_record_access()
    sql += record_access_projection_sql(cfg)                # binds the sync projection to this product's streams
    register_projection(store, cfg)                         # sync projection (Fake: python twin; Real: the SQL handler)
    ra = RecordAccess(store, cfg)
    ra.grant(org, "processo_venda", pid, user, "corretor", actor_id=admin, command_id=req_id)
    ra.revoke(org, "processo_venda", pid, user, actor_id=admin)
"""
from .config import (
    ACCESS_EVENT_TYPES,
    ACESSO_CONCEDIDO,
    ACESSO_REVOGADO,
    DEFAULT_TABLE,
    HANDLER_NAME,
    HELPER_NAME,
    PAPEL_PATTERN,
    PROJECTION_NAME,
    RecordAccessConfig,
    valid_papel,
)
from .fold import Participant, apply_access_events, decide_grant, decide_revoke, fold_participants
from .service import RecordAccess, register_projection
from .sql import MIGRATION_HEADER, record_access_migration, record_access_projection_sql

__all__ = [
    "ACCESS_EVENT_TYPES", "ACESSO_CONCEDIDO", "ACESSO_REVOGADO", "DEFAULT_TABLE", "HANDLER_NAME", "HELPER_NAME",
    "MIGRATION_HEADER", "PAPEL_PATTERN", "PROJECTION_NAME", "Participant", "RecordAccess", "RecordAccessConfig",
    "apply_access_events", "decide_grant", "decide_revoke", "fold_participants", "record_access_migration",
    "record_access_projection_sql", "register_projection", "valid_papel",
]
