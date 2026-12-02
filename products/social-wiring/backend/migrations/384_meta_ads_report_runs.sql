-- ============================================================================
-- Migration 384 · social_wiring: Meta Ads report history + guaranteed ad-level coverage + window breakdowns
-- (roadmap meta-ads-analytics-2026-11, phase 2 refinement, slice meta-ads-p2r-app)
-- ============================================================================
-- WHY
-- ---
-- Prod comparison 2026-12-01 (ONE10449, window 2026-10-27..11-25): the app's window section was EMPTY with no
-- warning (zero ad-level daily rows: the 90-day backfill only ran inside the daily job, and the job's ad-insights
-- step timed out at Graph every run), its breakdowns were empty (never loaded), and nothing kept a report once
-- computed. This migration adds what the report needs to be honest about its data and to keep its history:
--
--   1. `ads_history_loads` -- APPEND-ONLY ledger: one row per ad-level daily range actually pulled from Meta and
--      stored in `ads_insight_snapshots` (who: the daily sync, its backfill, or a report's on-demand load; which
--      days; which ads -- NULL = every ad of the account; how many rows). "How far back is ad-level history
--      guaranteed" is DERIVED from it (the contiguous run of loaded days ending at the latest one), never a
--      hand-kept watermark. A range is recorded even when Meta returned zero rows (no delivery is a fact).
--   2. `ads_breakdown_windows` -- a refreshable cache of Meta's breakdown rows (age x gender, placement, region,
--      device, hourly) of ONE property's ads over ONE report window (6h TTL, refreshed by the report for the org
--      that owns the ad account only). `rows` = the Graph rows verbatim; the KPI engine buckets them.
--   3. `ads_report_runs` -- one IMMUTABLE row per report run (property today; `campaign` reserved for the
--      engine's campaign scope): the engine's output verbatim (`report` jsonb, schema `noctus.meta-ads-kpis/v1`),
--      the window, the coverage verdict, who asked. Created ONLY through the seed transition-log RPC
--      `ads_report_run_create` (section 4), which writes the run and its seq-1 `created` event in ONE transaction.
--   4. `ads_report_run_events` -- the seed transition log (`noctusai_lib.domain.transition_log`) over
--      `ads_report_runs.coverage_status`: the creation event of every run (intent in `data.intent` =
--      `ads_report_run_recorded`, with scope/window/source), append-only, the one gated LGPD erasure.
--
-- Records -> metrics: report runs per property / per week / per requester; coverage verdict mix (how often a
-- report was served on partial history); run-over-run KPI deltas (seed `ads_kpis.diff_reports`, pending);
-- history loads per day by source (daily vs backfill vs on-demand), rows per load, how far back coverage reaches
-- over time; breakdown cache freshness (captured_at age).
-- measurable[ads_breakdown_windows]: a refreshable cache of Meta's own breakdown aggregate for one window; the run that used it is ads_report_runs (immutable) + its event
--
-- No lead PII anywhere: Meta insights / breakdowns are aggregates; the report carries ad / ad-set / campaign ids
-- and names only.
--
-- tier:org (service-role only: the API reads/writes through the service-role client after the caller's org is
-- resolved; `authenticated` / `anon` get nothing).
-- Backward compatible with the previous image (N-1): three NEW tables + one new event table the previous image
-- never reads nor writes. FORWARD-ONLY, IDEMPOTENT. NOT applied by the author.
-- ============================================================================

SET search_path = social_wiring, public;

DO $guard$
BEGIN
  IF to_regclass('social_wiring.ads_insight_windows') IS NULL THEN
    RAISE EXCEPTION 'Migration 384 requires social_wiring.ads_insight_windows (migration 382) -- apply it first';
  END IF;
END
$guard$;

-- ----------------------------------------------------------------------------
-- 1. ads_history_loads (append-only: which ad-level days were pulled from Meta)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS social_wiring.ads_history_loads (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id        UUID NOT NULL,
    level         TEXT NOT NULL CONSTRAINT ads_history_loads_level_valido CHECK (level IN ('ad')),
    date_since    DATE NOT NULL,
    date_until    DATE NOT NULL,
    CONSTRAINT ads_history_loads_intervalo_valido CHECK (date_until >= date_since),
    -- the ads the pull was filtered to (`ad.id IN [...]`); NULL = every ad of the account
    object_ids    TEXT[],
    rows_loaded   INTEGER NOT NULL CONSTRAINT ads_history_loads_rows_nao_negativo CHECK (rows_loaded >= 0),
    source        TEXT NOT NULL
                      CONSTRAINT ads_history_loads_source_valido CHECK (source IN ('daily_sync', 'backfill', 'report_window')),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_sw_ads_history_loads_org_level_until
    ON social_wiring.ads_history_loads (org_id, level, date_until DESC);

CREATE OR REPLACE FUNCTION social_wiring.ads_history_loads_append_only() RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
BEGIN
    RAISE EXCEPTION 'ads_history_loads is append-only (% refused)', TG_OP;
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.ads_history_loads_append_only() FROM PUBLIC, anon, authenticated;
DROP TRIGGER IF EXISTS ads_history_loads_append_only ON social_wiring.ads_history_loads;
CREATE TRIGGER ads_history_loads_append_only BEFORE UPDATE OR DELETE ON social_wiring.ads_history_loads
    FOR EACH ROW EXECUTE FUNCTION social_wiring.ads_history_loads_append_only();

ALTER TABLE social_wiring.ads_history_loads ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "ads_history_loads_service_role" ON social_wiring.ads_history_loads;
CREATE POLICY "ads_history_loads_service_role" ON social_wiring.ads_history_loads
    FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE social_wiring.ads_history_loads FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT, INSERT ON TABLE social_wiring.ads_history_loads TO service_role;
COMMENT ON TABLE social_wiring.ads_history_loads IS 'tier:org';

-- ----------------------------------------------------------------------------
-- 2. ads_breakdown_windows (cache: one property's breakdown rows over one window)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS social_wiring.ads_breakdown_windows (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id        UUID NOT NULL,
    scope_key     TEXT NOT NULL CONSTRAINT ads_breakdown_windows_scope_valido CHECK (scope_key ~ '^ONE[0-9]{3,6}$'),
    dims          TEXT NOT NULL CONSTRAINT ads_breakdown_windows_dims_valido CHECK (dims IN (
                      'age,gender', 'publisher_platform,platform_position', 'region', 'device_platform',
                      'hourly_stats_aggregated_by_advertiser_time_zone')),
    date_since    DATE NOT NULL,
    date_until    DATE NOT NULL,
    CONSTRAINT ads_breakdown_windows_intervalo_valido CHECK (date_until >= date_since),
    -- the ads the pull was filtered to (the property's ads at capture time)
    object_ids    TEXT[] NOT NULL,
    rows          JSONB NOT NULL CONSTRAINT ads_breakdown_windows_rows_array CHECK (jsonb_typeof(rows) = 'array'),
    captured_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT ads_breakdown_windows_unico UNIQUE (org_id, scope_key, dims, date_since, date_until)
);

ALTER TABLE social_wiring.ads_breakdown_windows ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "ads_breakdown_windows_service_role" ON social_wiring.ads_breakdown_windows;
CREATE POLICY "ads_breakdown_windows_service_role" ON social_wiring.ads_breakdown_windows
    FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE social_wiring.ads_breakdown_windows FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT, INSERT, UPDATE ON TABLE social_wiring.ads_breakdown_windows TO service_role;
COMMENT ON TABLE social_wiring.ads_breakdown_windows IS 'tier:org';

-- ----------------------------------------------------------------------------
-- 3. ads_report_runs (immutable: one row per report run)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS social_wiring.ads_report_runs (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id           UUID NOT NULL,
    scope_kind       TEXT NOT NULL CONSTRAINT ads_report_runs_scope_kind_valido CHECK (scope_kind IN ('property', 'campaign')),
    scope_key        TEXT NOT NULL CONSTRAINT ads_report_runs_scope_key_tamanho CHECK (char_length(scope_key) BETWEEN 1 AND 40),
    window_since     DATE NOT NULL,
    window_until     DATE NOT NULL,
    CONSTRAINT ads_report_runs_janela_valida CHECK (window_until >= window_since),
    -- the engine's output schema (`report.schema`, e.g. noctus.meta-ads-kpis/v1)
    schema_version   TEXT NOT NULL CONSTRAINT ads_report_runs_schema_tamanho CHECK (char_length(schema_version) BETWEEN 1 AND 80),
    source           TEXT NOT NULL CONSTRAINT ads_report_runs_source_valido CHECK (source IN ('app')),
    -- complete: every window day of every ad is in the loaded history; partial: some are not; no_history: none
    coverage_status  TEXT NOT NULL
                         CONSTRAINT ads_report_runs_coverage_valido CHECK (coverage_status IN ('complete', 'partial', 'no_history')),
    -- the first day ad-level daily history is guaranteed for this scope at run time (NULL = none)
    history_since    DATE,
    -- {report, activity, adsets, captured_at, coverage}: the API payload verbatim (no lead PII: aggregates + ids)
    report           JSONB NOT NULL CONSTRAINT ads_report_runs_report_objeto CHECK (jsonb_typeof(report) = 'object'),
    created_by       UUID,
    created_by_kind  TEXT NOT NULL
                         CONSTRAINT ads_report_runs_created_by_kind_valido CHECK (created_by_kind IN ('user', 'integration', 'system')),
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_sw_ads_report_runs_org_scope_created
    ON social_wiring.ads_report_runs (org_id, scope_kind, scope_key, created_at DESC);

CREATE OR REPLACE FUNCTION social_wiring.ads_report_runs_immutable() RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
BEGIN
    RAISE EXCEPTION 'ads_report_runs is immutable (% refused)', TG_OP;
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.ads_report_runs_immutable() FROM PUBLIC, anon, authenticated;
DROP TRIGGER IF EXISTS ads_report_runs_immutable ON social_wiring.ads_report_runs;
CREATE TRIGGER ads_report_runs_immutable BEFORE UPDATE OR DELETE ON social_wiring.ads_report_runs
    FOR EACH ROW EXECUTE FUNCTION social_wiring.ads_report_runs_immutable();

ALTER TABLE social_wiring.ads_report_runs ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "ads_report_runs_service_role" ON social_wiring.ads_report_runs;
CREATE POLICY "ads_report_runs_service_role" ON social_wiring.ads_report_runs
    FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE social_wiring.ads_report_runs FROM PUBLIC, anon, authenticated, service_role;
-- SELECT only: a run is written exclusively by the SECURITY DEFINER `ads_report_run_create` below (run + event, one tx)
GRANT SELECT ON TABLE social_wiring.ads_report_runs TO service_role;
COMMENT ON TABLE social_wiring.ads_report_runs IS 'tier:org';

-- ----------------------------------------------------------------------------
-- 4. the run's event: the seed transition_log primitive over `ads_report_runs.coverage_status`
-- ----------------------------------------------------------------------------
-- Rendered by noctusai_lib.domain.transition_log (never hand-edit the render -- re-render). The app only ever
-- calls `ads_report_run_create` (state row + seq-1 `created` event, one transaction; `data.intent` =
-- `ads_report_run_recorded`). A run never transitions (the state table refuses UPDATE).
-- Transition log -- generated by noctusai_lib.domain.transition_log.sql (do not hand-edit)

-- transition-log-config: {"actor_kinds":["user","integration","system"],"aggregate":"ads_report_run","foreign_key":true,"key":[{"name":"entity_id","state_column":"id","type":"uuid"}],"schema":"social_wiring","state_column":"coverage_status","state_created_at_column":"created_at","state_org_column":"org_id","state_table":"ads_report_runs","state_type":"text","state_updated_at_column":null}

SET search_path = social_wiring, public;

-- The schema's erasure log (shared by every transition-log aggregate): who erased which subject's history, when,
-- why, how many rows. Ids and counts only -- never the erased payload. Append-only, no carve-out.
CREATE TABLE IF NOT EXISTS social_wiring.transition_log_erasures (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id          UUID NOT NULL,
    aggregate       TEXT NOT NULL,
    subject         JSONB NOT NULL,
    events_deleted  INTEGER NOT NULL,
    reason          TEXT NOT NULL,
    actor_id        UUID,
    erased_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT transition_log_erasures_reason_present CHECK (btrim(reason) <> '')
);
CREATE INDEX IF NOT EXISTS idx_transition_log_erasures_org ON social_wiring.transition_log_erasures (org_id, aggregate, erased_at);
ALTER TABLE social_wiring.transition_log_erasures ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "transition_log_erasures_select_own_org" ON social_wiring.transition_log_erasures;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.transition_log_erasures;
CREATE POLICY "service_role_bypass" ON social_wiring.transition_log_erasures FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON social_wiring.transition_log_erasures FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.transition_log_erasures TO service_role;
COMMENT ON TABLE social_wiring.transition_log_erasures IS 'tier:org';
CREATE OR REPLACE FUNCTION social_wiring.transition_log_erasures_append_only() RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
BEGIN
    RAISE EXCEPTION 'transition_log_erasures is append-only (% refused)', TG_OP USING ERRCODE = 'TL001';
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.transition_log_erasures_append_only() FROM PUBLIC, anon, authenticated;
DROP TRIGGER IF EXISTS transition_log_erasures_no_update_delete ON social_wiring.transition_log_erasures;
CREATE TRIGGER transition_log_erasures_no_update_delete BEFORE UPDATE OR DELETE ON social_wiring.transition_log_erasures
    FOR EACH ROW EXECUTE FUNCTION social_wiring.transition_log_erasures_append_only();
DROP TRIGGER IF EXISTS transition_log_erasures_no_truncate ON social_wiring.transition_log_erasures;
CREATE TRIGGER transition_log_erasures_no_truncate BEFORE TRUNCATE ON social_wiring.transition_log_erasures
    FOR EACH STATEMENT EXECUTE FUNCTION social_wiring.transition_log_erasures_append_only();

-- Events of `ads_report_run` (state truth: social_wiring.ads_report_runs.coverage_status). Append-only; seq 1 is always the creation event.
CREATE TABLE IF NOT EXISTS social_wiring.ads_report_run_events (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id          UUID NOT NULL,
    entity_id       UUID NOT NULL,
    seq             INTEGER NOT NULL,
    from_state      TEXT,
    to_state        TEXT,
    event_type      TEXT NOT NULL,
    data            JSONB NOT NULL DEFAULT '{}'::jsonb,
    actor_id        UUID,
    actor_kind      TEXT NOT NULL,
    correlation_id  UUID,
    occurred_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    recorded_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT ads_report_run_events_seq_positive CHECK (seq >= 1),
    CONSTRAINT ads_report_run_events_creation_first CHECK ((seq = 1) = (event_type IN ('created', 'imported_initial_state')) AND (event_type NOT IN ('created', 'imported_initial_state') OR from_state IS NULL)),
    CONSTRAINT ads_report_run_events_event_type_shape CHECK (event_type ~ '^[a-z][a-z0-9_.]*$'),
    CONSTRAINT ads_report_run_events_data_object CHECK (jsonb_typeof(data) = 'object'),
    CONSTRAINT ads_report_run_events_actor_kind CHECK (actor_kind IN ('user', 'integration', 'system', 'synthetic'))
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_ads_report_run_events_entity_seq ON social_wiring.ads_report_run_events (entity_id, seq);
CREATE INDEX IF NOT EXISTS idx_ads_report_run_events_org_entity_seq ON social_wiring.ads_report_run_events (org_id, entity_id, seq);
CREATE INDEX IF NOT EXISTS idx_ads_report_run_events_correlation ON social_wiring.ads_report_run_events (org_id, correlation_id) WHERE correlation_id IS NOT NULL;
DO $do$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'ads_report_run_events_entity_fk' AND conrelid = 'social_wiring.ads_report_run_events'::regclass) THEN
        ALTER TABLE social_wiring.ads_report_run_events ADD CONSTRAINT ads_report_run_events_entity_fk FOREIGN KEY (entity_id)
            REFERENCES social_wiring.ads_report_runs (id) ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY IMMEDIATE;
    END IF;
END
$do$;
ALTER TABLE social_wiring.ads_report_run_events ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "ads_report_run_events_select_own_org" ON social_wiring.ads_report_run_events;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.ads_report_run_events;
CREATE POLICY "service_role_bypass" ON social_wiring.ads_report_run_events FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON social_wiring.ads_report_run_events FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.ads_report_run_events TO service_role;
COMMENT ON TABLE social_wiring.ads_report_run_events IS 'tier:org';

-- Immutability: UPDATE always refused, DELETE only under noctus_tl.erase_ads_report_run (set by ads_report_run_erase_subject alone).
-- guc-carveout-guard: rendered by noctusai_lib.domain.sql_templates.guc_carveout_guard_sql
CREATE OR REPLACE FUNCTION social_wiring.guard_ads_report_run_events_append_only()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = social_wiring, public
AS $$
BEGIN
    IF TG_OP = 'DELETE' AND current_setting('noctus_tl.erase_ads_report_run', true) = 'on' THEN
        RETURN OLD;
    END IF;
    RAISE EXCEPTION 'ads_report_run_events is append-only' USING ERRCODE = 'TL001';
END;
$$;

REVOKE ALL ON FUNCTION social_wiring.guard_ads_report_run_events_append_only() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.guard_ads_report_run_events_append_only() TO service_role;

DROP TRIGGER IF EXISTS guard_ads_report_run_events_append_only ON social_wiring.ads_report_run_events;
CREATE TRIGGER guard_ads_report_run_events_append_only
    BEFORE UPDATE OR DELETE ON social_wiring.ads_report_run_events
    FOR EACH ROW EXECUTE FUNCTION social_wiring.guard_ads_report_run_events_append_only();

CREATE OR REPLACE FUNCTION social_wiring.ads_report_run_events_refuse_truncate() RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
BEGIN
    RAISE EXCEPTION 'ads_report_run_events is append-only (TRUNCATE refused)' USING ERRCODE = 'TL001';
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.ads_report_run_events_refuse_truncate() FROM PUBLIC, anon, authenticated;
DROP TRIGGER IF EXISTS ads_report_run_events_no_truncate ON social_wiring.ads_report_run_events;
CREATE TRIGGER ads_report_run_events_no_truncate BEFORE TRUNCATE ON social_wiring.ads_report_run_events
    FOR EACH STATEMENT EXECUTE FUNCTION social_wiring.ads_report_run_events_refuse_truncate();

-- Row-locked RPCs of `ads_report_run`: lock the state row, compare-and-set, write state + event in ONE transaction.

CREATE OR REPLACE FUNCTION social_wiring.ads_report_run_create(p_org UUID, p_row JSONB, p_data JSONB DEFAULT '{}'::jsonb, p_actor_id UUID DEFAULT NULL, p_actor_kind TEXT DEFAULT 'user', p_correlation_id UUID DEFAULT NULL, p_event_id UUID DEFAULT NULL, p_occurred_at TIMESTAMPTZ DEFAULT NULL) RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_row  JSONB;
    v_cols TEXT;
    v_ins  JSONB;
    v_key  JSONB;
    v_prev social_wiring.ads_report_run_events%ROWTYPE;
    v_ev   social_wiring.ads_report_run_events%ROWTYPE;
BEGIN
    IF p_row IS NULL OR jsonb_typeof(p_row) <> 'object' THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_row');
    END IF;
    p_data := COALESCE(p_data, '{}'::jsonb);
    IF jsonb_typeof(p_data) <> 'object' THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_data');
    END IF;
    IF p_actor_kind IS NULL OR p_actor_kind <> ALL (ARRAY['user', 'integration', 'system']::text[]) THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_actor_kind');
    END IF;
    IF p_event_id IS NOT NULL THEN
        SELECT * INTO v_prev FROM social_wiring.ads_report_run_events WHERE id = p_event_id;
        IF FOUND THEN
            IF v_prev.org_id = p_org AND v_prev.event_type = 'created' THEN
                RETURN jsonb_build_object('status', 'replayed', 'event', to_jsonb(v_prev));
            END IF;
            RETURN jsonb_build_object('status', 'refused', 'code', 'idempotency_conflict');
        END IF;
    END IF;
    v_row := p_row || jsonb_build_object('org_id', p_org);
    SELECT string_agg(quote_ident(k), ', ') INTO v_cols FROM jsonb_object_keys(v_row) AS k;
    BEGIN
        EXECUTE format('INSERT INTO %I.%I AS x (%s) SELECT %s FROM jsonb_populate_record(NULL::%I.%I, $1) RETURNING to_jsonb(x.*)',
                       'social_wiring', 'ads_report_runs', v_cols, v_cols, 'social_wiring', 'ads_report_runs')
            INTO v_ins USING v_row;
        v_key := jsonb_build_object('entity_id', v_ins->'id');
        INSERT INTO social_wiring.ads_report_run_events (id, org_id, entity_id, seq, from_state, to_state, event_type, data, actor_id, actor_kind, correlation_id, occurred_at)
        VALUES (COALESCE(p_event_id, gen_random_uuid()), p_org, (v_key->>'entity_id')::uuid, 1, NULL, (v_ins->>'coverage_status')::text, 'created', p_data, p_actor_id, p_actor_kind, p_correlation_id, COALESCE(p_occurred_at, now())) RETURNING * INTO v_ev;
    EXCEPTION
        WHEN unique_violation THEN
            IF p_event_id IS NOT NULL THEN
                SELECT * INTO v_prev FROM social_wiring.ads_report_run_events WHERE id = p_event_id;
                IF FOUND AND v_prev.org_id = p_org AND v_prev.event_type = 'created' THEN
                    RETURN jsonb_build_object('status', 'replayed', 'event', to_jsonb(v_prev));
                END IF;
            END IF;
            RETURN jsonb_build_object('status', 'refused', 'code', 'duplicate', 'detail', SQLERRM);
        WHEN undefined_column OR not_null_violation OR check_violation OR foreign_key_violation
             OR invalid_text_representation OR datatype_mismatch OR invalid_datetime_format THEN
            RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_row', 'detail', SQLERRM);
    END;
    RETURN jsonb_build_object('status', 'ok', 'event', to_jsonb(v_ev));
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.ads_report_run_create(UUID, JSONB, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.ads_report_run_create(UUID, JSONB, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) TO service_role;

CREATE OR REPLACE FUNCTION social_wiring.ads_report_run_record_created(p_org UUID, p_key JSONB, p_data JSONB DEFAULT '{}'::jsonb, p_actor_id UUID DEFAULT NULL, p_actor_kind TEXT DEFAULT 'user', p_correlation_id UUID DEFAULT NULL, p_event_id UUID DEFAULT NULL, p_occurred_at TIMESTAMPTZ DEFAULT NULL) RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_cur     text;
    v_created TIMESTAMPTZ;
    v_seq     INTEGER;
    v_prev    social_wiring.ads_report_run_events%ROWTYPE;
    v_ev      social_wiring.ads_report_run_events%ROWTYPE;
BEGIN
    IF p_key IS NULL OR jsonb_typeof(p_key) <> 'object' OR (p_key->>'entity_id') IS NULL THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_key');
    END IF;
    p_data := COALESCE(p_data, '{}'::jsonb);
    IF jsonb_typeof(p_data) <> 'object' THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_data');
    END IF;
    IF p_actor_kind IS NULL OR p_actor_kind <> ALL (ARRAY['user', 'integration', 'system']::text[]) THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_actor_kind');
    END IF;
    SELECT s.coverage_status, s.created_at INTO v_cur, v_created FROM social_wiring.ads_report_runs s
        WHERE s.id = (p_key->>'entity_id')::uuid AND s.org_id = p_org FOR UPDATE;
    IF NOT FOUND THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'not_found');
    END IF;
    IF p_event_id IS NOT NULL THEN
        SELECT * INTO v_prev FROM social_wiring.ads_report_run_events WHERE id = p_event_id;
        IF FOUND THEN
            IF v_prev.org_id = p_org AND v_prev.entity_id = (p_key->>'entity_id')::uuid AND v_prev.event_type = 'created' THEN
                RETURN jsonb_build_object('status', 'replayed', 'event', to_jsonb(v_prev));
            END IF;
            RETURN jsonb_build_object('status', 'refused', 'code', 'idempotency_conflict');
        END IF;
    END IF;
    IF EXISTS (SELECT 1 FROM social_wiring.ads_report_run_events e WHERE e.entity_id = (p_key->>'entity_id')::uuid) THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'history_exists');
    END IF;
    INSERT INTO social_wiring.ads_report_run_events (id, org_id, entity_id, seq, from_state, to_state, event_type, data, actor_id, actor_kind, correlation_id, occurred_at)
        VALUES (COALESCE(p_event_id, gen_random_uuid()), p_org, (p_key->>'entity_id')::uuid, 1, NULL, v_cur, 'created', p_data, p_actor_id, p_actor_kind, p_correlation_id, COALESCE(p_occurred_at, now())) RETURNING * INTO v_ev;
    RETURN jsonb_build_object('status', 'ok', 'event', to_jsonb(v_ev));
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.ads_report_run_record_created(UUID, JSONB, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.ads_report_run_record_created(UUID, JSONB, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) TO service_role;

CREATE OR REPLACE FUNCTION social_wiring.ads_report_run_transition(p_org UUID, p_key JSONB, p_from text, p_to text, p_event_type TEXT DEFAULT 'transitioned', p_data JSONB DEFAULT '{}'::jsonb, p_actor_id UUID DEFAULT NULL, p_actor_kind TEXT DEFAULT 'user', p_correlation_id UUID DEFAULT NULL, p_event_id UUID DEFAULT NULL, p_occurred_at TIMESTAMPTZ DEFAULT NULL) RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_cur     text;
    v_created TIMESTAMPTZ;
    v_seq     INTEGER;
    v_prev    social_wiring.ads_report_run_events%ROWTYPE;
    v_ev      social_wiring.ads_report_run_events%ROWTYPE;
BEGIN
    IF p_key IS NULL OR jsonb_typeof(p_key) <> 'object' OR (p_key->>'entity_id') IS NULL THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_key');
    END IF;
    p_data := COALESCE(p_data, '{}'::jsonb);
    IF jsonb_typeof(p_data) <> 'object' THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_data');
    END IF;
    IF p_actor_kind IS NULL OR p_actor_kind <> ALL (ARRAY['user', 'integration', 'system']::text[]) THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_actor_kind');
    END IF;
    IF p_event_type IS NULL OR p_event_type !~ '^[a-z][a-z0-9_.]*$' THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_event_type');
    END IF;
    IF p_event_type IN ('created', 'imported_initial_state') THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'reserved_event_type');
    END IF;
    SELECT s.coverage_status, s.created_at INTO v_cur, v_created FROM social_wiring.ads_report_runs s
        WHERE s.id = (p_key->>'entity_id')::uuid AND s.org_id = p_org FOR UPDATE;
    IF NOT FOUND THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'not_found');
    END IF;
    IF p_event_id IS NOT NULL THEN
        SELECT * INTO v_prev FROM social_wiring.ads_report_run_events WHERE id = p_event_id;
        IF FOUND THEN
            IF v_prev.org_id = p_org AND v_prev.entity_id = (p_key->>'entity_id')::uuid AND v_prev.event_type = p_event_type AND v_prev.to_state IS NOT DISTINCT FROM p_to THEN
                RETURN jsonb_build_object('status', 'replayed', 'event', to_jsonb(v_prev));
            END IF;
            RETURN jsonb_build_object('status', 'refused', 'code', 'idempotency_conflict');
        END IF;
    END IF;
    IF v_cur IS DISTINCT FROM p_from THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'stale_state', 'current_state', v_cur);
    END IF;
    SELECT COALESCE(max(e.seq), 0) INTO v_seq FROM social_wiring.ads_report_run_events e WHERE e.entity_id = (p_key->>'entity_id')::uuid;
    IF v_seq = 0 THEN
        -- No history yet (an entity older than its log): its initial state becomes a synthetic seq 1 first.
        INSERT INTO social_wiring.ads_report_run_events (id, org_id, entity_id, seq, from_state, to_state, event_type, data, actor_id, actor_kind, correlation_id, occurred_at)
        VALUES (gen_random_uuid(), p_org, (p_key->>'entity_id')::uuid, 1, NULL, v_cur, 'imported_initial_state', jsonb_build_object('synthetic', true, 'source', 'lazy_first_transition'), NULL, 'synthetic', p_correlation_id, COALESCE(v_created, now()));
        v_seq := 1;
    END IF;
    UPDATE social_wiring.ads_report_runs s SET coverage_status = p_to WHERE s.id = (p_key->>'entity_id')::uuid AND s.org_id = p_org;
    INSERT INTO social_wiring.ads_report_run_events (id, org_id, entity_id, seq, from_state, to_state, event_type, data, actor_id, actor_kind, correlation_id, occurred_at)
        VALUES (COALESCE(p_event_id, gen_random_uuid()), p_org, (p_key->>'entity_id')::uuid, v_seq + 1, v_cur, p_to, p_event_type, p_data, p_actor_id, p_actor_kind, p_correlation_id, COALESCE(p_occurred_at, now())) RETURNING * INTO v_ev;
    RETURN jsonb_build_object('status', 'ok', 'event', to_jsonb(v_ev));
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.ads_report_run_transition(UUID, JSONB, text, text, TEXT, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.ads_report_run_transition(UUID, JSONB, text, text, TEXT, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) TO service_role;

CREATE OR REPLACE FUNCTION social_wiring.ads_report_run_history(p_org UUID, p_key JSONB) RETURNS JSONB
LANGUAGE plpgsql
STABLE
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
BEGIN
    IF p_key IS NULL OR jsonb_typeof(p_key) <> 'object' OR (p_key->>'entity_id') IS NULL THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_key');
    END IF;
    RETURN jsonb_build_object('status', 'ok', 'events', COALESCE(
        (SELECT jsonb_agg(to_jsonb(e) ORDER BY e.seq) FROM social_wiring.ads_report_run_events e WHERE e.org_id = p_org AND e.entity_id = (p_key->>'entity_id')::uuid),
        '[]'::jsonb));
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.ads_report_run_history(UUID, JSONB) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.ads_report_run_history(UUID, JSONB) TO service_role;

CREATE OR REPLACE FUNCTION social_wiring.ads_report_run_erase_subject(p_org UUID, p_subject JSONB, p_reason TEXT, p_actor_id UUID DEFAULT NULL) RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_n INTEGER;
BEGIN
    IF p_org IS NULL OR p_subject IS NULL OR jsonb_typeof(p_subject) <> 'object' OR NOT (p_subject ?| ARRAY['entity_id']::text[])
       OR EXISTS (SELECT 1 FROM jsonb_each(p_subject) j WHERE j.key <> ALL (ARRAY['entity_id']::text[]) OR jsonb_typeof(j.value) = 'null') THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_key');
    END IF;
    IF p_reason IS NULL OR btrim(p_reason) = '' THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_reason');
    END IF;
    -- The ONE gated delete (LGPD erasure, owner decision 2026-11-07): the flag is transaction-local and is
    -- dropped again before anything else runs, error or not.
    PERFORM set_config('noctus_tl.erase_ads_report_run', 'on', true);
    BEGIN
        DELETE FROM social_wiring.ads_report_run_events e WHERE e.org_id = p_org AND (NOT (p_subject ? 'entity_id') OR e.entity_id = (p_subject->>'entity_id')::uuid);
        GET DIAGNOSTICS v_n = ROW_COUNT;
    EXCEPTION WHEN OTHERS THEN
        PERFORM set_config('noctus_tl.erase_ads_report_run', 'off', true);
        RAISE;
    END;
    PERFORM set_config('noctus_tl.erase_ads_report_run', 'off', true);
    INSERT INTO social_wiring.transition_log_erasures (org_id, aggregate, subject, events_deleted, reason, actor_id)
        VALUES (p_org, 'ads_report_run', p_subject, v_n, p_reason, p_actor_id);
    RETURN jsonb_build_object('status', 'ok', 'deleted', v_n);
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.ads_report_run_erase_subject(UUID, JSONB, TEXT, UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.ads_report_run_erase_subject(UUID, JSONB, TEXT, UUID) TO service_role;

CREATE OR REPLACE FUNCTION social_wiring.ads_report_run_backfill_initial_state(p_org UUID DEFAULT NULL) RETURNS INTEGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_n INTEGER;
BEGIN
    INSERT INTO social_wiring.ads_report_run_events (org_id, entity_id, seq, from_state, to_state, event_type, data, actor_kind, occurred_at)
    SELECT s.org_id, s.id, 1, NULL, s.coverage_status, 'imported_initial_state',
           jsonb_build_object('synthetic', true, 'source', 'transition_log_backfill'), 'synthetic', COALESCE(s.created_at, now())
      FROM social_wiring.ads_report_runs s
     WHERE (p_org IS NULL OR s.org_id = p_org)
       AND NOT EXISTS (SELECT 1 FROM social_wiring.ads_report_run_events e WHERE e.entity_id = s.id)
    ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS v_n = ROW_COUNT;
    RETURN v_n;
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.ads_report_run_backfill_initial_state(UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.ads_report_run_backfill_initial_state(UUID) TO service_role;

