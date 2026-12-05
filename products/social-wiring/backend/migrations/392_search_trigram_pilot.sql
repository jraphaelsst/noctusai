-- noc:no-transaction
-- Migration 392 -- search_trigram_pilot (postgres-search ladder, rung 2, pilot of two columns).
--
-- Two GIN trigram indexes so the two substring searches stop scanning their whole table:
--   * imoveis.titulo -- imovel_hub/busca_service._ilike_rows (`titulo ILIKE '%termo%'`)
--   * clientes.nome  -- services/clientes_service._ids_matching_termo + routers/clientes_router (`nome ILIKE '%termo%'`)
-- Both stay served by the EXISTING PostgREST `.ilike()` call: the index is on the raw column, so the predicate, the
-- accent behaviour (still accent-sensitive, see NOC-REMEDIATE[clientes-busca-accent-fold]) and the case folding
-- (ILIKE) are exactly what they were. App code does not change; results are identical, only the plan differs.
-- Terms shorter than 3 characters cannot use a trigram index and keep the sequential scan they have today.
-- (`imoveis.codigo` is deliberately NOT indexed: its `(org_id, codigo)` primary key already serves the scan, measured.)
--
-- ZERO table locks: CREATE INDEX CONCURRENTLY takes SHARE UPDATE EXCLUSIVE (reads and writes continue). It cannot run in
-- a transaction block, hence `noc:no-transaction` above: the runner sends each statement as its own bare request.
-- Each statement is idempotent. A failed concurrent build leaves an INVALID index; drop it and re-run:
--   DROP INDEX CONCURRENTLY IF EXISTS social_wiring.idx_sw_imoveis_titulo_trgm;
--   DROP INDEX CONCURRENTLY IF EXISTS social_wiring.idx_sw_clientes_nome_trgm;
--
-- The operator class is schema-qualified on purpose: pg_trgm lives in the `social_wiring` schema (migration 025 created
-- it under `SET search_path = social_wiring, public`) and a bare request carries no search_path of ours.
--
-- Backward compatible with the previous image (indexes only; no column or behaviour change). Rollback = the two DROPs.

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_sw_imoveis_titulo_trgm
    ON social_wiring.imoveis USING gin (titulo social_wiring.gin_trgm_ops);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_sw_clientes_nome_trgm
    ON social_wiring.clientes USING gin (nome social_wiring.gin_trgm_ops);
