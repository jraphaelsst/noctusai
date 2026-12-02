-- ============================================================================
-- Migration 383 · social_wiring: upload progress (stage, bytes, ETA) + restart recovery on `upload_jobs`
-- ============================================================================
-- WHY
-- ---
-- 2026-12-01: a container restart left an upload `processing` with its Redis queue entry at the head; every later
-- upload (ONE11175) waited forever and the owner had no way to see it. Two things land here:
--
--   1. PROGRESS the Upload page polls (owner: "how the process is going and how long until finished"):
--        stage            -- na_fila -> baixando -> classificando -> enviando -> finalizando -> publicado | falhou
--                            (every change is an event in `upload_job_events`, section 2 -- never only overwritten)
--        stage_bytes_done / stage_bytes_total -- bytes of the CURRENT stage (Drive download, YouTube resumable upload)
--        throughput_bps / eta_seconds         -- measured (EMA over chunk callbacks), never guessed
--        queue_position   -- while waiting in the shared queue (1 = next)
--        progress_at      -- the last sign of life; the UI shows "sem progresso há X min" when it is old
--        stage_started_at -- when the current stage began
--      Byte progress is written at most once per ~2.5 s per job (throttled in upload_progress.ProgressTracker).
--   2. RECOVERY: `worker_instance` names the process that owns the row; a non-terminal row whose process stopped
--      beating in Redis is failed by the sweeper ("interrompido por reinício", upload_recovery).
--
-- measurable[upload_jobs]: stage history = the seed transition log upload_job_events rendered in section 2; metrics
-- enabled: time per stage (download / upload / YouTube processing), throughput per job, restart-interrupted rate
-- (event etapa_falhou with dados.motivo = interrompido_por_reinicio), queue wait (na_fila -> baixando|enviando).
-- ============================================================================

SET search_path = social_wiring, public;

-- ============================================================================
-- 1. The progress + ownership columns
-- ============================================================================
ALTER TABLE social_wiring.upload_jobs ADD COLUMN IF NOT EXISTS stage TEXT NOT NULL DEFAULT 'na_fila';
ALTER TABLE social_wiring.upload_jobs ADD COLUMN IF NOT EXISTS stage_bytes_done BIGINT;
ALTER TABLE social_wiring.upload_jobs ADD COLUMN IF NOT EXISTS stage_bytes_total BIGINT;
ALTER TABLE social_wiring.upload_jobs ADD COLUMN IF NOT EXISTS throughput_bps BIGINT;
ALTER TABLE social_wiring.upload_jobs ADD COLUMN IF NOT EXISTS eta_seconds INTEGER;
ALTER TABLE social_wiring.upload_jobs ADD COLUMN IF NOT EXISTS queue_position INTEGER;
ALTER TABLE social_wiring.upload_jobs ADD COLUMN IF NOT EXISTS progress_at TIMESTAMPTZ;
ALTER TABLE social_wiring.upload_jobs ADD COLUMN IF NOT EXISTS stage_started_at TIMESTAMPTZ;
ALTER TABLE social_wiring.upload_jobs ADD COLUMN IF NOT EXISTS worker_instance TEXT;

-- the existing rows: the stage their status already says (a terminal row never moves again)
UPDATE social_wiring.upload_jobs SET stage = CASE status
        WHEN 'queued' THEN 'na_fila'
        WHEN 'downloading' THEN 'baixando'
        WHEN 'uploading' THEN 'enviando'
        WHEN 'processing' THEN 'finalizando'
        WHEN 'published' THEN 'publicado'
        WHEN 'notified' THEN 'publicado'
        WHEN 'failed' THEN 'falhou'
        ELSE 'na_fila' END
 WHERE stage = 'na_fila' AND status <> 'queued';

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'upload_jobs_stage_valido') THEN
        ALTER TABLE social_wiring.upload_jobs ADD CONSTRAINT upload_jobs_stage_valido CHECK (stage IN (
            'na_fila', 'baixando', 'classificando', 'enviando', 'finalizando', 'publicado', 'falhou'));
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'upload_jobs_progress_nao_negativo') THEN
        ALTER TABLE social_wiring.upload_jobs ADD CONSTRAINT upload_jobs_progress_nao_negativo CHECK (
            coalesce(stage_bytes_done, 0) >= 0 AND coalesce(stage_bytes_total, 0) >= 0
            AND coalesce(throughput_bps, 0) >= 0 AND coalesce(eta_seconds, 0) >= 0
            AND coalesce(queue_position, 1) >= 1);
    END IF;
END $$;

-- ============================================================================
-- 1b. A Drive-folder fan-out child is RE-FETCHABLE (root cause 5, 2026-12-02): its file is staged in the
--     container's tmp, which every restart/deploy wipes, so a retry failed "browser-uploaded file missing" in 2 s.
--     It now carries its own source_type; the worker re-downloads that one file by `source_file_id` when the
--     staged copy is gone. A genuine browser upload that is missing still fails honestly.
-- ============================================================================
DO $$
DECLARE r record;
BEGIN
    FOR r IN SELECT conname FROM pg_constraint
              WHERE conrelid = 'social_wiring.upload_jobs'::regclass AND contype = 'c'
                AND pg_get_constraintdef(oid) ILIKE '%source_type%'
                AND conname <> 'upload_jobs_source_type_valido'
    LOOP
        EXECUTE format('ALTER TABLE social_wiring.upload_jobs DROP CONSTRAINT %I', r.conname);
    END LOOP;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'upload_jobs_source_type_valido') THEN
        ALTER TABLE social_wiring.upload_jobs ADD CONSTRAINT upload_jobs_source_type_valido
            CHECK (source_type IN ('browser', 'gdrive', 'gdrive_folder_file'));
    END IF;
END $$;

-- the existing fan-out children (batch + Drive file id): re-fetchable from now on
UPDATE social_wiring.upload_jobs SET source_type = 'gdrive_folder_file'
 WHERE source_type = 'browser' AND batch_id IS NOT NULL AND source_file_id IS NOT NULL;

-- the recovery sweep (every 10 min): the in-flight rows only
CREATE INDEX IF NOT EXISTS upload_jobs_em_andamento_idx
    ON social_wiring.upload_jobs (status) WHERE status IN ('queued', 'downloading', 'uploading', 'processing');

-- ============================================================================
-- 2. The stage history: the seed transition_log primitive (rendered by noctusai_lib.domain.transition_log; never
--    hand-edit the render -- re-render)
-- ============================================================================
-- Transition log -- generated by noctusai_lib.domain.transition_log.sql (do not hand-edit)

-- transition-log-config: {"actor_kinds":["user","agent","system"],"aggregate":"upload_job","foreign_key":true,"key":[{"name":"entity_id","state_column":"id","type":"uuid"}],"schema":"social_wiring","state_column":"stage","state_created_at_column":"created_at","state_org_column":"org_id","state_table":"upload_jobs","state_type":"text","state_updated_at_column":"updated_at"}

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

-- Events of `upload_job` (state truth: social_wiring.upload_jobs.stage). Append-only; seq 1 is always the creation event.
CREATE TABLE IF NOT EXISTS social_wiring.upload_job_events (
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
    CONSTRAINT upload_job_events_seq_positive CHECK (seq >= 1),
    CONSTRAINT upload_job_events_creation_first CHECK ((seq = 1) = (event_type IN ('created', 'imported_initial_state')) AND (event_type NOT IN ('created', 'imported_initial_state') OR from_state IS NULL)),
    CONSTRAINT upload_job_events_event_type_shape CHECK (event_type ~ '^[a-z][a-z0-9_.]*$'),
    CONSTRAINT upload_job_events_data_object CHECK (jsonb_typeof(data) = 'object'),
    CONSTRAINT upload_job_events_actor_kind CHECK (actor_kind IN ('user', 'agent', 'system', 'synthetic'))
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_upload_job_events_entity_seq ON social_wiring.upload_job_events (entity_id, seq);
CREATE INDEX IF NOT EXISTS idx_upload_job_events_org_entity_seq ON social_wiring.upload_job_events (org_id, entity_id, seq);
CREATE INDEX IF NOT EXISTS idx_upload_job_events_correlation ON social_wiring.upload_job_events (org_id, correlation_id) WHERE correlation_id IS NOT NULL;
DO $do$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'upload_job_events_entity_fk' AND conrelid = 'social_wiring.upload_job_events'::regclass) THEN
        ALTER TABLE social_wiring.upload_job_events ADD CONSTRAINT upload_job_events_entity_fk FOREIGN KEY (entity_id)
            REFERENCES social_wiring.upload_jobs (id) ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY IMMEDIATE;
    END IF;
END
$do$;
ALTER TABLE social_wiring.upload_job_events ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "upload_job_events_select_own_org" ON social_wiring.upload_job_events;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.upload_job_events;
CREATE POLICY "service_role_bypass" ON social_wiring.upload_job_events FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON social_wiring.upload_job_events FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.upload_job_events TO service_role;
COMMENT ON TABLE social_wiring.upload_job_events IS 'tier:org';

-- Immutability: UPDATE always refused, DELETE only under noctus_tl.erase_upload_job (set by upload_job_erase_subject alone).
-- guc-carveout-guard: rendered by noctusai_lib.domain.sql_templates.guc_carveout_guard_sql
CREATE OR REPLACE FUNCTION social_wiring.guard_upload_job_events_append_only()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = social_wiring, public
AS $$
BEGIN
    IF TG_OP = 'DELETE' AND current_setting('noctus_tl.erase_upload_job', true) = 'on' THEN
        RETURN OLD;
    END IF;
    RAISE EXCEPTION 'upload_job_events is append-only' USING ERRCODE = 'TL001';
END;
$$;

REVOKE ALL ON FUNCTION social_wiring.guard_upload_job_events_append_only() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.guard_upload_job_events_append_only() TO service_role;

DROP TRIGGER IF EXISTS guard_upload_job_events_append_only ON social_wiring.upload_job_events;
CREATE TRIGGER guard_upload_job_events_append_only
    BEFORE UPDATE OR DELETE ON social_wiring.upload_job_events
    FOR EACH ROW EXECUTE FUNCTION social_wiring.guard_upload_job_events_append_only();

CREATE OR REPLACE FUNCTION social_wiring.upload_job_events_refuse_truncate() RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
BEGIN
    RAISE EXCEPTION 'upload_job_events is append-only (TRUNCATE refused)' USING ERRCODE = 'TL001';
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.upload_job_events_refuse_truncate() FROM PUBLIC, anon, authenticated;
DROP TRIGGER IF EXISTS upload_job_events_no_truncate ON social_wiring.upload_job_events;
CREATE TRIGGER upload_job_events_no_truncate BEFORE TRUNCATE ON social_wiring.upload_job_events
    FOR EACH STATEMENT EXECUTE FUNCTION social_wiring.upload_job_events_refuse_truncate();

-- Row-locked RPCs of `upload_job`: lock the state row, compare-and-set, write state + event in ONE transaction.

CREATE OR REPLACE FUNCTION social_wiring.upload_job_create(p_org UUID, p_row JSONB, p_data JSONB DEFAULT '{}'::jsonb, p_actor_id UUID DEFAULT NULL, p_actor_kind TEXT DEFAULT 'user', p_correlation_id UUID DEFAULT NULL, p_event_id UUID DEFAULT NULL, p_occurred_at TIMESTAMPTZ DEFAULT NULL) RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_row  JSONB;
    v_cols TEXT;
    v_ins  JSONB;
    v_key  JSONB;
    v_prev social_wiring.upload_job_events%ROWTYPE;
    v_ev   social_wiring.upload_job_events%ROWTYPE;
BEGIN
    IF p_row IS NULL OR jsonb_typeof(p_row) <> 'object' THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_row');
    END IF;
    p_data := COALESCE(p_data, '{}'::jsonb);
    IF jsonb_typeof(p_data) <> 'object' THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_data');
    END IF;
    IF p_actor_kind IS NULL OR p_actor_kind <> ALL (ARRAY['user', 'agent', 'system']::text[]) THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_actor_kind');
    END IF;
    IF p_event_id IS NOT NULL THEN
        SELECT * INTO v_prev FROM social_wiring.upload_job_events WHERE id = p_event_id;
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
                       'social_wiring', 'upload_jobs', v_cols, v_cols, 'social_wiring', 'upload_jobs')
            INTO v_ins USING v_row;
        v_key := jsonb_build_object('entity_id', v_ins->'id');
        INSERT INTO social_wiring.upload_job_events (id, org_id, entity_id, seq, from_state, to_state, event_type, data, actor_id, actor_kind, correlation_id, occurred_at)
        VALUES (COALESCE(p_event_id, gen_random_uuid()), p_org, (v_key->>'entity_id')::uuid, 1, NULL, (v_ins->>'stage')::text, 'created', p_data, p_actor_id, p_actor_kind, p_correlation_id, COALESCE(p_occurred_at, now())) RETURNING * INTO v_ev;
    EXCEPTION
        WHEN unique_violation THEN
            IF p_event_id IS NOT NULL THEN
                SELECT * INTO v_prev FROM social_wiring.upload_job_events WHERE id = p_event_id;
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
REVOKE ALL ON FUNCTION social_wiring.upload_job_create(UUID, JSONB, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.upload_job_create(UUID, JSONB, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) TO service_role;

CREATE OR REPLACE FUNCTION social_wiring.upload_job_record_created(p_org UUID, p_key JSONB, p_data JSONB DEFAULT '{}'::jsonb, p_actor_id UUID DEFAULT NULL, p_actor_kind TEXT DEFAULT 'user', p_correlation_id UUID DEFAULT NULL, p_event_id UUID DEFAULT NULL, p_occurred_at TIMESTAMPTZ DEFAULT NULL) RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_cur     text;
    v_created TIMESTAMPTZ;
    v_seq     INTEGER;
    v_prev    social_wiring.upload_job_events%ROWTYPE;
    v_ev      social_wiring.upload_job_events%ROWTYPE;
BEGIN
    IF p_key IS NULL OR jsonb_typeof(p_key) <> 'object' OR (p_key->>'entity_id') IS NULL THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_key');
    END IF;
    p_data := COALESCE(p_data, '{}'::jsonb);
    IF jsonb_typeof(p_data) <> 'object' THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_data');
    END IF;
    IF p_actor_kind IS NULL OR p_actor_kind <> ALL (ARRAY['user', 'agent', 'system']::text[]) THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_actor_kind');
    END IF;
    SELECT s.stage, s.created_at INTO v_cur, v_created FROM social_wiring.upload_jobs s
        WHERE s.id = (p_key->>'entity_id')::uuid AND s.org_id = p_org FOR UPDATE;
    IF NOT FOUND THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'not_found');
    END IF;
    IF p_event_id IS NOT NULL THEN
        SELECT * INTO v_prev FROM social_wiring.upload_job_events WHERE id = p_event_id;
        IF FOUND THEN
            IF v_prev.org_id = p_org AND v_prev.entity_id = (p_key->>'entity_id')::uuid AND v_prev.event_type = 'created' THEN
                RETURN jsonb_build_object('status', 'replayed', 'event', to_jsonb(v_prev));
            END IF;
            RETURN jsonb_build_object('status', 'refused', 'code', 'idempotency_conflict');
        END IF;
    END IF;
    IF EXISTS (SELECT 1 FROM social_wiring.upload_job_events e WHERE e.entity_id = (p_key->>'entity_id')::uuid) THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'history_exists');
    END IF;
    INSERT INTO social_wiring.upload_job_events (id, org_id, entity_id, seq, from_state, to_state, event_type, data, actor_id, actor_kind, correlation_id, occurred_at)
        VALUES (COALESCE(p_event_id, gen_random_uuid()), p_org, (p_key->>'entity_id')::uuid, 1, NULL, v_cur, 'created', p_data, p_actor_id, p_actor_kind, p_correlation_id, COALESCE(p_occurred_at, now())) RETURNING * INTO v_ev;
    RETURN jsonb_build_object('status', 'ok', 'event', to_jsonb(v_ev));
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.upload_job_record_created(UUID, JSONB, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.upload_job_record_created(UUID, JSONB, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) TO service_role;

CREATE OR REPLACE FUNCTION social_wiring.upload_job_transition(p_org UUID, p_key JSONB, p_from text, p_to text, p_event_type TEXT DEFAULT 'transitioned', p_data JSONB DEFAULT '{}'::jsonb, p_actor_id UUID DEFAULT NULL, p_actor_kind TEXT DEFAULT 'user', p_correlation_id UUID DEFAULT NULL, p_event_id UUID DEFAULT NULL, p_occurred_at TIMESTAMPTZ DEFAULT NULL) RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_cur     text;
    v_created TIMESTAMPTZ;
    v_seq     INTEGER;
    v_prev    social_wiring.upload_job_events%ROWTYPE;
    v_ev      social_wiring.upload_job_events%ROWTYPE;
BEGIN
    IF p_key IS NULL OR jsonb_typeof(p_key) <> 'object' OR (p_key->>'entity_id') IS NULL THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_key');
    END IF;
    p_data := COALESCE(p_data, '{}'::jsonb);
    IF jsonb_typeof(p_data) <> 'object' THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_data');
    END IF;
    IF p_actor_kind IS NULL OR p_actor_kind <> ALL (ARRAY['user', 'agent', 'system']::text[]) THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_actor_kind');
    END IF;
    IF p_event_type IS NULL OR p_event_type !~ '^[a-z][a-z0-9_.]*$' THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_event_type');
    END IF;
    IF p_event_type IN ('created', 'imported_initial_state') THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'reserved_event_type');
    END IF;
    SELECT s.stage, s.created_at INTO v_cur, v_created FROM social_wiring.upload_jobs s
        WHERE s.id = (p_key->>'entity_id')::uuid AND s.org_id = p_org FOR UPDATE;
    IF NOT FOUND THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'not_found');
    END IF;
    IF p_event_id IS NOT NULL THEN
        SELECT * INTO v_prev FROM social_wiring.upload_job_events WHERE id = p_event_id;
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
    SELECT COALESCE(max(e.seq), 0) INTO v_seq FROM social_wiring.upload_job_events e WHERE e.entity_id = (p_key->>'entity_id')::uuid;
    IF v_seq = 0 THEN
        -- No history yet (an entity older than its log): its initial state becomes a synthetic seq 1 first.
        INSERT INTO social_wiring.upload_job_events (id, org_id, entity_id, seq, from_state, to_state, event_type, data, actor_id, actor_kind, correlation_id, occurred_at)
        VALUES (gen_random_uuid(), p_org, (p_key->>'entity_id')::uuid, 1, NULL, v_cur, 'imported_initial_state', jsonb_build_object('synthetic', true, 'source', 'lazy_first_transition'), NULL, 'synthetic', p_correlation_id, COALESCE(v_created, now()));
        v_seq := 1;
    END IF;
    UPDATE social_wiring.upload_jobs s SET stage = p_to, updated_at = now() WHERE s.id = (p_key->>'entity_id')::uuid AND s.org_id = p_org;
    INSERT INTO social_wiring.upload_job_events (id, org_id, entity_id, seq, from_state, to_state, event_type, data, actor_id, actor_kind, correlation_id, occurred_at)
        VALUES (COALESCE(p_event_id, gen_random_uuid()), p_org, (p_key->>'entity_id')::uuid, v_seq + 1, v_cur, p_to, p_event_type, p_data, p_actor_id, p_actor_kind, p_correlation_id, COALESCE(p_occurred_at, now())) RETURNING * INTO v_ev;
    RETURN jsonb_build_object('status', 'ok', 'event', to_jsonb(v_ev));
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.upload_job_transition(UUID, JSONB, text, text, TEXT, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.upload_job_transition(UUID, JSONB, text, text, TEXT, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) TO service_role;

CREATE OR REPLACE FUNCTION social_wiring.upload_job_history(p_org UUID, p_key JSONB) RETURNS JSONB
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
        (SELECT jsonb_agg(to_jsonb(e) ORDER BY e.seq) FROM social_wiring.upload_job_events e WHERE e.org_id = p_org AND e.entity_id = (p_key->>'entity_id')::uuid),
        '[]'::jsonb));
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.upload_job_history(UUID, JSONB) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.upload_job_history(UUID, JSONB) TO service_role;

CREATE OR REPLACE FUNCTION social_wiring.upload_job_erase_subject(p_org UUID, p_subject JSONB, p_reason TEXT, p_actor_id UUID DEFAULT NULL) RETURNS JSONB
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
    PERFORM set_config('noctus_tl.erase_upload_job', 'on', true);
    BEGIN
        DELETE FROM social_wiring.upload_job_events e WHERE e.org_id = p_org AND (NOT (p_subject ? 'entity_id') OR e.entity_id = (p_subject->>'entity_id')::uuid);
        GET DIAGNOSTICS v_n = ROW_COUNT;
    EXCEPTION WHEN OTHERS THEN
        PERFORM set_config('noctus_tl.erase_upload_job', 'off', true);
        RAISE;
    END;
    PERFORM set_config('noctus_tl.erase_upload_job', 'off', true);
    INSERT INTO social_wiring.transition_log_erasures (org_id, aggregate, subject, events_deleted, reason, actor_id)
        VALUES (p_org, 'upload_job', p_subject, v_n, p_reason, p_actor_id);
    RETURN jsonb_build_object('status', 'ok', 'deleted', v_n);
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.upload_job_erase_subject(UUID, JSONB, TEXT, UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.upload_job_erase_subject(UUID, JSONB, TEXT, UUID) TO service_role;

CREATE OR REPLACE FUNCTION social_wiring.upload_job_backfill_initial_state(p_org UUID DEFAULT NULL) RETURNS INTEGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_n INTEGER;
BEGIN
    INSERT INTO social_wiring.upload_job_events (org_id, entity_id, seq, from_state, to_state, event_type, data, actor_kind, occurred_at)
    SELECT s.org_id, s.id, 1, NULL, s.stage, 'imported_initial_state',
           jsonb_build_object('synthetic', true, 'source', 'transition_log_backfill'), 'synthetic', COALESCE(s.created_at, now())
      FROM social_wiring.upload_jobs s
     WHERE (p_org IS NULL OR s.org_id = p_org)
       AND NOT EXISTS (SELECT 1 FROM social_wiring.upload_job_events e WHERE e.entity_id = s.id)
    ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS v_n = ROW_COUNT;
    RETURN v_n;
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.upload_job_backfill_initial_state(UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.upload_job_backfill_initial_state(UUID) TO service_role;
