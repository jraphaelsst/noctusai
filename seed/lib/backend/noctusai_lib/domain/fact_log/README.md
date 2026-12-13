# fact_log — append-only fact tables (seed render)

Rows that record what happened, with **no state row they explain**: a value metric, a measurement log, a policy-event
sink, evaluation labels. When an entity moves through states, use `transition_log` instead.

```python
from noctusai_lib.domain.fact_log import FactLogConfig, SubjectColumn, fact_log_migration

CFG = FactLogConfig(
    schema="social_wiring", table="assistant_valor_eventos",
    subject=(SubjectColumn("contato_id"), SubjectColumn("lead_id")),          # what an LGPD erasure may name
    probe_row=(("tipo", "'lead_qualificado'"), ("ocorrido_em", "now()")),     # one valid row for the guard probes
)
sql = fact_log_migration(CFG, columns=[...], constraints=[...], header=False)  # + the product's own indexes
```

The render owns: `id` / org column / `created_at`; RLS + service-role SELECT/INSERT only (`tier:` comment);
UPDATE/DELETE/TRUNCATE refused for everyone (`guc_carveout_guard_sql` + `truncate_guard_sql`, SQLSTATE `TL001`); the
ONE gated delete `<table>_erase_subject(org, subject jsonb, reason, actor)` logged to the schema's
`transition_log_erasures`; a `-- fact-log-config:` marker from which `noctus.dev.verify_db_guards` derives every guard
probe (`fact_log_guard_probes`, `erasure_probe_parts`). Keep the config in the product's code and re-render (never
hand-edit) — pin it with a test that the committed migration contains the render.

Tests: `seed/lib/backend/tests/domain/fact_log/` (render + real Postgres via PGlite) and
`mcp/noctusai/tests/test_fact_log_probes.py` (probe completeness, derivation, PGlite behaviour, keepers).
KB § PATTERNS/backend/transition-log.md § 1a.
