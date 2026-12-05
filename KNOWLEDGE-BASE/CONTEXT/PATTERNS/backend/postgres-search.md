# Postgres search — the pt-BR ladder, climbed only as far as the data forces

> Written 2026-12-04. Text search over our own tables (names, addresses, free text) in Portuguese. Climb one rung at a time; each rung is a measured answer to a measured problem. Wording and rules are ours; the facts come from the PostgreSQL docs (ch. 12 Full Text Search, `pg_trgm`, `unaccent`) listed under Sources.

## The ladder

1. **`ILIKE '%term%'`.** Fine for a small table or a rarely-run admin filter. It cannot use a plain b-tree index, so cost grows with the table and it is accent-sensitive (`joao` misses `João`). Stay here while `EXPLAIN (ANALYZE, BUFFERS)` shows the scan is cheap (`postgres-craft.md`). Escape `%`, `_` and `\` in user input.
2. **`pg_trgm` + `unaccent`, GIN index.** For "contains" and typo-tolerant matching on short fields (a person's name, a street). A `gin (col gin_trgm_ops)` index serves `ILIKE`, `LIKE` and the `%` similarity operator. For accent-insensitive matching, index a normalised expression. Caution: `unaccent()` is **not marked IMMUTABLE**, so it cannot sit directly in an index expression. Wrap it in your own `IMMUTABLE` SQL function with a schema-qualified dictionary (the pattern the PostgreSQL docs and the extension page describe), or store a normalised column that a trigger or generated column keeps current. Query with the same expression, or the planner will not use the index.
3. **Generated `tsvector` column, `'portuguese'` configuration, GIN index.** For multi-word, stemmed, ranked search over longer text (descriptions, notes). Declare `search_tsv tsvector generated always as (to_tsvector('portuguese', coalesce(a,'') || ' ' || coalesce(b,''))) stored`, `create index ... using gin (search_tsv)`, query with `websearch_to_tsquery('portuguese', $1)` and `@@`, rank with `ts_rank`. Use the two-argument `to_tsvector` (named configuration): the one-argument form depends on a session setting and is not immutable, so it is rejected in generated columns and indexes. Weight fields with `setweight` when title should outrank body. Add `unaccent` to the text configuration if accent-insensitive matching is required.
4. **An external search engine, only as a projection.** When relevance tuning, facets or volume exceed what rung 3 does (measured, not assumed), run a search engine as a **read model fed by change data capture** from Postgres. Postgres stays the source of truth (`architect/event-oriented-architecture.md` rule 9); a lost or stale index is rebuilt from the tables and never decides anything that must be right. No dual-write from handlers (`backend-craft-canon.md` § 12 dual-write check).

## Rules

- **Org scope first.** Every search predicate also carries the org filter, and the org column is part of the index design (a composite or partial index), or a search leaks across tenants and scans all of them.
- **Create indexes the zero-downtime way** (`CONCURRENTLY`, `lock_timeout`; `postgres-craft.md`). A GIN build on a big table is slow.
- **Bound the result.** Search endpoints paginate and cap (`postgrest-row-cap.md`); similarity searches set an explicit `limit`.
- **Through PostgREST** the expression and operator support is limited: put the logic in a SQL function (RPC) or a view and call that, rather than building the query string in the client.
- **Measure before climbing.** Record the `EXPLAIN (ANALYZE, BUFFERS)` of the slow query, the row count and the p95 that justify the next rung. No measurement, no climb.

## Sources

- PostgreSQL docs, ch. 12 Full Text Search (tsvector, tsquery, configurations, GIN, generated columns): https://www.postgresql.org/docs/current/textsearch.html
- PostgreSQL docs, `pg_trgm` (trigram indexes, `gin_trgm_ops`, `%` operator): https://www.postgresql.org/docs/current/pgtrgm.html
- PostgreSQL docs, `unaccent` (dictionary; function volatility): https://www.postgresql.org/docs/current/unaccent.html
- Chris Richardson, *Transactional outbox* (publishing changes without dual write): https://microservices.io/patterns/data/transactional-outbox.html

Composes with `KB § PATTERNS/backend/postgres-craft.md` · `KB § PATTERNS/backend/postgrest-row-cap.md` · `KB § PATTERNS/backend/database-rls.md`.
