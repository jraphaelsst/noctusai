"""Fact log -- the seed render for APPEND-ONLY fact tables (rows that record what happened; no state row).

Reach for it when the rows ARE the record (a value metric, a policy-event sink, an evaluation label log); when
an entity moves through states use the transition log instead (KB § PATTERNS/backend/transition-log.md § 1).

    cfg = FactLogConfig(schema="social_wiring", table="assistant_valor_eventos",
                        subject=(SubjectColumn("contato_id"), SubjectColumn("lead_id")),
                        probe_row=(("tipo", "'lead_qualificado'"), ("ocorrido_em", "now()"), ...))
    sql = fact_log_migration(cfg, columns=[...], constraints=[...], header=False)
    # -> table + RLS/grants + UPDATE/DELETE/TRUNCATE refused + `<table>_erase_subject` + a config marker

Writes stay plain INSERTs from the product; the ONE delete is `<table>_erase_subject(org, subject, reason)`.
Guard probes are derived from the marker by `noctus.dev.verify_db_guards`.
"""
from .config import FactLogConfig, SubjectColumn
from .guards import erasure_probe_parts, fact_log_guard_probes
from .sql import CONFIG_MARKER, MIGRATION_HEADER, configs_in_migration, fact_log_migration

__all__ = [
    "CONFIG_MARKER",
    "FactLogConfig",
    "MIGRATION_HEADER",
    "SubjectColumn",
    "configs_in_migration",
    "erasure_probe_parts",
    "fact_log_guard_probes",
    "fact_log_migration",
]
