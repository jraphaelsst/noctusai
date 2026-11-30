-- ============================================================================
-- Migration 378 · social_wiring: the WhatsApp chat window (slice sw-whatsapp-chat-janela, project one-agentic-ops)
-- ============================================================================
-- WHY
-- ---
-- A WhatsApp icon next to any lead / cliente / corretor opens a floating chat with that person: the history and the
-- composer live inside the platform. Messages keep using the EXISTING storage (`conversation_messages` +
-- `whatsapp_chats`); this migration adds only what the window needs on top of it:
--
--   1. `whatsapp_linhas` -- the LINE RESOLVER's data, per org: which WhatsApp line a principal (a platform user)
--      sends on. One row per (org, user): the team container (`waha-equipe`) + its session (`one-juridico`,
--      `one-adm`, ...) and the `whatsapp_connections` row that holds its credentials. `ativo` defaults to FALSE and
--      NO row is seeded: until a row is switched on (and its session is WORKING) every send falls back to the org's
--      main SDR line (Julia's). `saude` is the last health probe of the session (`desconhecida` | `working` |
--      `indisponivel`), `saude_status` the raw WAHA session status it read. `frente` places the line's INBOX page
--      ("Conversas — Jurídico" = the lines with frente `juridico`): a new row is a new inbox, no code.
--   2. `whatsapp_linha_events` -- the seed transition log over `whatsapp_linhas.saude`: who changed a line's config,
--      and every health transition (append-only, the seed guard + the one gated LGPD erasure).
--   3. `whatsapp_chat_envios` -- append-only: one row per send attempt from the window (who, to which subject by
--      id, which frente, which line and why, the outcome). NO message content and NO phone number: the message
--      itself is the `conversation_messages` row (`mensagem_id`), behind the one storage seam.
--   4. three inbox pages in `status_pagina` (Conversas — Jurídico / Administrativo / Marketing).
--
-- Metrics enabled (measurement-by-design): sends per frente / per user / per day, the fallback rate per reason
-- (how often the team line is not WORKING), opt-out refusals, WAHA failures, how often a human send paused Julia.
--
-- Access tier: org data, service role only (the API is the only reader/writer; no browser grant).
-- ============================================================================
SET search_path = social_wiring, public;

DO $guard$
BEGIN
  IF to_regclass('social_wiring.whatsapp_connections') IS NULL THEN
    RAISE EXCEPTION 'Migration 378 requires social_wiring.whatsapp_connections (migration 004) -- apply it first';
  END IF;
  IF to_regclass('social_wiring.status_pagina') IS NULL THEN
    RAISE EXCEPTION 'Migration 378 requires social_wiring.status_pagina (migration 001) -- apply it first';
  END IF;
END
$guard$;

-- ----- 1. whatsapp_linhas ------------------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS social_wiring.whatsapp_linhas (
    id                   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id               UUID NOT NULL REFERENCES public.organizations (id) ON DELETE CASCADE,
    -- the principal: the platform user (core noctus_users.id) whose sends go out on this line
    user_id              UUID NOT NULL,
    -- the WAHA container (deploy/fleet/waha-instances.yml name) and the session on it
    container            TEXT NOT NULL CONSTRAINT whatsapp_linhas_container_valido CHECK (container ~ '^[a-z0-9][a-z0-9-]{0,62}$'),
    session              TEXT NOT NULL CONSTRAINT whatsapp_linhas_session_valida CHECK (session ~ '^[A-Za-z0-9][A-Za-z0-9_-]{0,62}$'),
    -- the connection row holding the line's credentials (NULL until the session is provisioned)
    connection_id        UUID REFERENCES social_wiring.whatsapp_connections (id) ON DELETE SET NULL,
    rotulo               TEXT CONSTRAINT whatsapp_linhas_rotulo_tamanho CHECK (rotulo IS NULL OR char_length(rotulo) <= 80),
    frente               TEXT CONSTRAINT whatsapp_linhas_frente_valida CHECK (frente IS NULL OR frente IN ('leads_followup', 'agenda', 'central_demandas', 'publicacao_imoveis', 'manutencao_carteira', 'permutas', 'campanhas', 'redes_sociais', 'juridico', 'sistemas_controle')),
    ativo                BOOLEAN NOT NULL DEFAULT false,
    saude                TEXT NOT NULL DEFAULT 'desconhecida'
                             CONSTRAINT whatsapp_linhas_saude_valida CHECK (saude IN ('desconhecida', 'working', 'indisponivel')),
    saude_status         TEXT CONSTRAINT whatsapp_linhas_saude_status_tamanho CHECK (saude_status IS NULL OR char_length(saude_status) <= 40),
    saude_verificada_em  TIMESTAMPTZ,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT whatsapp_linhas_um_por_usuario UNIQUE (org_id, user_id)
);
CREATE INDEX IF NOT EXISTS whatsapp_linhas_frente_idx
    ON social_wiring.whatsapp_linhas (org_id, frente);
CREATE INDEX IF NOT EXISTS whatsapp_linhas_conexao_idx
    ON social_wiring.whatsapp_linhas (connection_id) WHERE connection_id IS NOT NULL;

CREATE OR REPLACE FUNCTION social_wiring.whatsapp_linhas_touch() RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
BEGIN
    NEW.updated_at := now();
    RETURN NEW;
END;
$fn$;
DROP TRIGGER IF EXISTS whatsapp_linhas_touch ON social_wiring.whatsapp_linhas;
CREATE TRIGGER whatsapp_linhas_touch BEFORE UPDATE ON social_wiring.whatsapp_linhas
    FOR EACH ROW EXECUTE FUNCTION social_wiring.whatsapp_linhas_touch();

ALTER TABLE social_wiring.whatsapp_linhas ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "whatsapp_linhas_service_role" ON social_wiring.whatsapp_linhas;
CREATE POLICY "whatsapp_linhas_service_role" ON social_wiring.whatsapp_linhas
    FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE social_wiring.whatsapp_linhas FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT, INSERT, UPDATE ON TABLE social_wiring.whatsapp_linhas TO service_role;
COMMENT ON TABLE social_wiring.whatsapp_linhas IS 'tier:org';

-- ----- 2. the line history: the seed transition_log primitive on `whatsapp_linhas.saude` ---------------------
-- Rendered by noctusai_lib.domain.transition_log (never hand-edit the render -- re-render). Event types written by
-- the app: `linha_configurada` / `linha_ativada` / `linha_desativada` (who changed the config; the health resets
-- to `desconhecida`) and `saude_alterada` (a probe moved the health; actor `system`).
-- Transition log -- generated by noctusai_lib.domain.transition_log.sql (do not hand-edit)

-- transition-log-config: {"actor_kinds":["user","system"],"aggregate":"whatsapp_linha","foreign_key":true,"key":[{"name":"entity_id","state_column":"id","type":"uuid"}],"schema":"social_wiring","state_column":"saude","state_created_at_column":"created_at","state_org_column":"org_id","state_table":"whatsapp_linhas","state_type":"text","state_updated_at_column":"updated_at"}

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

-- Events of `whatsapp_linha` (state truth: social_wiring.whatsapp_linhas.saude). Append-only; seq 1 is always the creation event.
CREATE TABLE IF NOT EXISTS social_wiring.whatsapp_linha_events (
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
    CONSTRAINT whatsapp_linha_events_seq_positive CHECK (seq >= 1),
    CONSTRAINT whatsapp_linha_events_creation_first CHECK ((seq = 1) = (event_type IN ('created', 'imported_initial_state')) AND (event_type NOT IN ('created', 'imported_initial_state') OR from_state IS NULL)),
    CONSTRAINT whatsapp_linha_events_event_type_shape CHECK (event_type ~ '^[a-z][a-z0-9_.]*$'),
    CONSTRAINT whatsapp_linha_events_data_object CHECK (jsonb_typeof(data) = 'object'),
    CONSTRAINT whatsapp_linha_events_actor_kind CHECK (actor_kind IN ('user', 'system', 'synthetic'))
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_whatsapp_linha_events_entity_seq ON social_wiring.whatsapp_linha_events (entity_id, seq);
CREATE INDEX IF NOT EXISTS idx_whatsapp_linha_events_org_entity_seq ON social_wiring.whatsapp_linha_events (org_id, entity_id, seq);
CREATE INDEX IF NOT EXISTS idx_whatsapp_linha_events_correlation ON social_wiring.whatsapp_linha_events (org_id, correlation_id) WHERE correlation_id IS NOT NULL;
DO $do$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'whatsapp_linha_events_entity_fk' AND conrelid = 'social_wiring.whatsapp_linha_events'::regclass) THEN
        ALTER TABLE social_wiring.whatsapp_linha_events ADD CONSTRAINT whatsapp_linha_events_entity_fk FOREIGN KEY (entity_id)
            REFERENCES social_wiring.whatsapp_linhas (id) ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY IMMEDIATE;
    END IF;
END
$do$;
ALTER TABLE social_wiring.whatsapp_linha_events ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "whatsapp_linha_events_select_own_org" ON social_wiring.whatsapp_linha_events;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.whatsapp_linha_events;
CREATE POLICY "service_role_bypass" ON social_wiring.whatsapp_linha_events FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON social_wiring.whatsapp_linha_events FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.whatsapp_linha_events TO service_role;
COMMENT ON TABLE social_wiring.whatsapp_linha_events IS 'tier:org';

-- Immutability: UPDATE always refused, DELETE only under noctus_tl.erase_whatsapp_linha (set by whatsapp_linha_erase_subject alone).
-- guc-carveout-guard: rendered by noctusai_lib.domain.sql_templates.guc_carveout_guard_sql
CREATE OR REPLACE FUNCTION social_wiring.guard_whatsapp_linha_events_append_only()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = social_wiring, public
AS $$
BEGIN
    IF TG_OP = 'DELETE' AND current_setting('noctus_tl.erase_whatsapp_linha', true) = 'on' THEN
        RETURN OLD;
    END IF;
    RAISE EXCEPTION 'whatsapp_linha_events is append-only' USING ERRCODE = 'TL001';
END;
$$;

REVOKE ALL ON FUNCTION social_wiring.guard_whatsapp_linha_events_append_only() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.guard_whatsapp_linha_events_append_only() TO service_role;

DROP TRIGGER IF EXISTS guard_whatsapp_linha_events_append_only ON social_wiring.whatsapp_linha_events;
CREATE TRIGGER guard_whatsapp_linha_events_append_only
    BEFORE UPDATE OR DELETE ON social_wiring.whatsapp_linha_events
    FOR EACH ROW EXECUTE FUNCTION social_wiring.guard_whatsapp_linha_events_append_only();

CREATE OR REPLACE FUNCTION social_wiring.whatsapp_linha_events_refuse_truncate() RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
BEGIN
    RAISE EXCEPTION 'whatsapp_linha_events is append-only (TRUNCATE refused)' USING ERRCODE = 'TL001';
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.whatsapp_linha_events_refuse_truncate() FROM PUBLIC, anon, authenticated;
DROP TRIGGER IF EXISTS whatsapp_linha_events_no_truncate ON social_wiring.whatsapp_linha_events;
CREATE TRIGGER whatsapp_linha_events_no_truncate BEFORE TRUNCATE ON social_wiring.whatsapp_linha_events
    FOR EACH STATEMENT EXECUTE FUNCTION social_wiring.whatsapp_linha_events_refuse_truncate();

-- Row-locked RPCs of `whatsapp_linha`: lock the state row, compare-and-set, write state + event in ONE transaction.

CREATE OR REPLACE FUNCTION social_wiring.whatsapp_linha_create(p_org UUID, p_row JSONB, p_data JSONB DEFAULT '{}'::jsonb, p_actor_id UUID DEFAULT NULL, p_actor_kind TEXT DEFAULT 'user', p_correlation_id UUID DEFAULT NULL, p_event_id UUID DEFAULT NULL, p_occurred_at TIMESTAMPTZ DEFAULT NULL) RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_row  JSONB;
    v_cols TEXT;
    v_ins  JSONB;
    v_key  JSONB;
    v_prev social_wiring.whatsapp_linha_events%ROWTYPE;
    v_ev   social_wiring.whatsapp_linha_events%ROWTYPE;
BEGIN
    IF p_row IS NULL OR jsonb_typeof(p_row) <> 'object' THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_row');
    END IF;
    p_data := COALESCE(p_data, '{}'::jsonb);
    IF jsonb_typeof(p_data) <> 'object' THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_data');
    END IF;
    IF p_actor_kind IS NULL OR p_actor_kind <> ALL (ARRAY['user', 'system']::text[]) THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_actor_kind');
    END IF;
    IF p_event_id IS NOT NULL THEN
        SELECT * INTO v_prev FROM social_wiring.whatsapp_linha_events WHERE id = p_event_id;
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
                       'social_wiring', 'whatsapp_linhas', v_cols, v_cols, 'social_wiring', 'whatsapp_linhas')
            INTO v_ins USING v_row;
        v_key := jsonb_build_object('entity_id', v_ins->'id');
        INSERT INTO social_wiring.whatsapp_linha_events (id, org_id, entity_id, seq, from_state, to_state, event_type, data, actor_id, actor_kind, correlation_id, occurred_at)
        VALUES (COALESCE(p_event_id, gen_random_uuid()), p_org, (v_key->>'entity_id')::uuid, 1, NULL, (v_ins->>'saude')::text, 'created', p_data, p_actor_id, p_actor_kind, p_correlation_id, COALESCE(p_occurred_at, now())) RETURNING * INTO v_ev;
    EXCEPTION
        WHEN unique_violation THEN
            IF p_event_id IS NOT NULL THEN
                SELECT * INTO v_prev FROM social_wiring.whatsapp_linha_events WHERE id = p_event_id;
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
REVOKE ALL ON FUNCTION social_wiring.whatsapp_linha_create(UUID, JSONB, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.whatsapp_linha_create(UUID, JSONB, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) TO service_role;

CREATE OR REPLACE FUNCTION social_wiring.whatsapp_linha_record_created(p_org UUID, p_key JSONB, p_data JSONB DEFAULT '{}'::jsonb, p_actor_id UUID DEFAULT NULL, p_actor_kind TEXT DEFAULT 'user', p_correlation_id UUID DEFAULT NULL, p_event_id UUID DEFAULT NULL, p_occurred_at TIMESTAMPTZ DEFAULT NULL) RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_cur     text;
    v_created TIMESTAMPTZ;
    v_seq     INTEGER;
    v_prev    social_wiring.whatsapp_linha_events%ROWTYPE;
    v_ev      social_wiring.whatsapp_linha_events%ROWTYPE;
BEGIN
    IF p_key IS NULL OR jsonb_typeof(p_key) <> 'object' OR (p_key->>'entity_id') IS NULL THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_key');
    END IF;
    p_data := COALESCE(p_data, '{}'::jsonb);
    IF jsonb_typeof(p_data) <> 'object' THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_data');
    END IF;
    IF p_actor_kind IS NULL OR p_actor_kind <> ALL (ARRAY['user', 'system']::text[]) THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_actor_kind');
    END IF;
    SELECT s.saude, s.created_at INTO v_cur, v_created FROM social_wiring.whatsapp_linhas s
        WHERE s.id = (p_key->>'entity_id')::uuid AND s.org_id = p_org FOR UPDATE;
    IF NOT FOUND THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'not_found');
    END IF;
    IF p_event_id IS NOT NULL THEN
        SELECT * INTO v_prev FROM social_wiring.whatsapp_linha_events WHERE id = p_event_id;
        IF FOUND THEN
            IF v_prev.org_id = p_org AND v_prev.entity_id = (p_key->>'entity_id')::uuid AND v_prev.event_type = 'created' THEN
                RETURN jsonb_build_object('status', 'replayed', 'event', to_jsonb(v_prev));
            END IF;
            RETURN jsonb_build_object('status', 'refused', 'code', 'idempotency_conflict');
        END IF;
    END IF;
    IF EXISTS (SELECT 1 FROM social_wiring.whatsapp_linha_events e WHERE e.entity_id = (p_key->>'entity_id')::uuid) THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'history_exists');
    END IF;
    INSERT INTO social_wiring.whatsapp_linha_events (id, org_id, entity_id, seq, from_state, to_state, event_type, data, actor_id, actor_kind, correlation_id, occurred_at)
        VALUES (COALESCE(p_event_id, gen_random_uuid()), p_org, (p_key->>'entity_id')::uuid, 1, NULL, v_cur, 'created', p_data, p_actor_id, p_actor_kind, p_correlation_id, COALESCE(p_occurred_at, now())) RETURNING * INTO v_ev;
    RETURN jsonb_build_object('status', 'ok', 'event', to_jsonb(v_ev));
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.whatsapp_linha_record_created(UUID, JSONB, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.whatsapp_linha_record_created(UUID, JSONB, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) TO service_role;

CREATE OR REPLACE FUNCTION social_wiring.whatsapp_linha_transition(p_org UUID, p_key JSONB, p_from text, p_to text, p_event_type TEXT DEFAULT 'transitioned', p_data JSONB DEFAULT '{}'::jsonb, p_actor_id UUID DEFAULT NULL, p_actor_kind TEXT DEFAULT 'user', p_correlation_id UUID DEFAULT NULL, p_event_id UUID DEFAULT NULL, p_occurred_at TIMESTAMPTZ DEFAULT NULL) RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_cur     text;
    v_created TIMESTAMPTZ;
    v_seq     INTEGER;
    v_prev    social_wiring.whatsapp_linha_events%ROWTYPE;
    v_ev      social_wiring.whatsapp_linha_events%ROWTYPE;
BEGIN
    IF p_key IS NULL OR jsonb_typeof(p_key) <> 'object' OR (p_key->>'entity_id') IS NULL THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_key');
    END IF;
    p_data := COALESCE(p_data, '{}'::jsonb);
    IF jsonb_typeof(p_data) <> 'object' THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_data');
    END IF;
    IF p_actor_kind IS NULL OR p_actor_kind <> ALL (ARRAY['user', 'system']::text[]) THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_actor_kind');
    END IF;
    IF p_event_type IS NULL OR p_event_type !~ '^[a-z][a-z0-9_.]*$' THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_event_type');
    END IF;
    IF p_event_type IN ('created', 'imported_initial_state') THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'reserved_event_type');
    END IF;
    SELECT s.saude, s.created_at INTO v_cur, v_created FROM social_wiring.whatsapp_linhas s
        WHERE s.id = (p_key->>'entity_id')::uuid AND s.org_id = p_org FOR UPDATE;
    IF NOT FOUND THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'not_found');
    END IF;
    IF p_event_id IS NOT NULL THEN
        SELECT * INTO v_prev FROM social_wiring.whatsapp_linha_events WHERE id = p_event_id;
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
    SELECT COALESCE(max(e.seq), 0) INTO v_seq FROM social_wiring.whatsapp_linha_events e WHERE e.entity_id = (p_key->>'entity_id')::uuid;
    IF v_seq = 0 THEN
        -- No history yet (an entity older than its log): its initial state becomes a synthetic seq 1 first.
        INSERT INTO social_wiring.whatsapp_linha_events (id, org_id, entity_id, seq, from_state, to_state, event_type, data, actor_id, actor_kind, correlation_id, occurred_at)
        VALUES (gen_random_uuid(), p_org, (p_key->>'entity_id')::uuid, 1, NULL, v_cur, 'imported_initial_state', jsonb_build_object('synthetic', true, 'source', 'lazy_first_transition'), NULL, 'synthetic', p_correlation_id, COALESCE(v_created, now()));
        v_seq := 1;
    END IF;
    UPDATE social_wiring.whatsapp_linhas s SET saude = p_to, updated_at = now() WHERE s.id = (p_key->>'entity_id')::uuid AND s.org_id = p_org;
    INSERT INTO social_wiring.whatsapp_linha_events (id, org_id, entity_id, seq, from_state, to_state, event_type, data, actor_id, actor_kind, correlation_id, occurred_at)
        VALUES (COALESCE(p_event_id, gen_random_uuid()), p_org, (p_key->>'entity_id')::uuid, v_seq + 1, v_cur, p_to, p_event_type, p_data, p_actor_id, p_actor_kind, p_correlation_id, COALESCE(p_occurred_at, now())) RETURNING * INTO v_ev;
    RETURN jsonb_build_object('status', 'ok', 'event', to_jsonb(v_ev));
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.whatsapp_linha_transition(UUID, JSONB, text, text, TEXT, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.whatsapp_linha_transition(UUID, JSONB, text, text, TEXT, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) TO service_role;

CREATE OR REPLACE FUNCTION social_wiring.whatsapp_linha_history(p_org UUID, p_key JSONB) RETURNS JSONB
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
        (SELECT jsonb_agg(to_jsonb(e) ORDER BY e.seq) FROM social_wiring.whatsapp_linha_events e WHERE e.org_id = p_org AND e.entity_id = (p_key->>'entity_id')::uuid),
        '[]'::jsonb));
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.whatsapp_linha_history(UUID, JSONB) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.whatsapp_linha_history(UUID, JSONB) TO service_role;

CREATE OR REPLACE FUNCTION social_wiring.whatsapp_linha_erase_subject(p_org UUID, p_subject JSONB, p_reason TEXT, p_actor_id UUID DEFAULT NULL) RETURNS JSONB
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
    PERFORM set_config('noctus_tl.erase_whatsapp_linha', 'on', true);
    BEGIN
        DELETE FROM social_wiring.whatsapp_linha_events e WHERE e.org_id = p_org AND (NOT (p_subject ? 'entity_id') OR e.entity_id = (p_subject->>'entity_id')::uuid);
        GET DIAGNOSTICS v_n = ROW_COUNT;
    EXCEPTION WHEN OTHERS THEN
        PERFORM set_config('noctus_tl.erase_whatsapp_linha', 'off', true);
        RAISE;
    END;
    PERFORM set_config('noctus_tl.erase_whatsapp_linha', 'off', true);
    INSERT INTO social_wiring.transition_log_erasures (org_id, aggregate, subject, events_deleted, reason, actor_id)
        VALUES (p_org, 'whatsapp_linha', p_subject, v_n, p_reason, p_actor_id);
    RETURN jsonb_build_object('status', 'ok', 'deleted', v_n);
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.whatsapp_linha_erase_subject(UUID, JSONB, TEXT, UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.whatsapp_linha_erase_subject(UUID, JSONB, TEXT, UUID) TO service_role;

CREATE OR REPLACE FUNCTION social_wiring.whatsapp_linha_backfill_initial_state(p_org UUID DEFAULT NULL) RETURNS INTEGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_n INTEGER;
BEGIN
    INSERT INTO social_wiring.whatsapp_linha_events (org_id, entity_id, seq, from_state, to_state, event_type, data, actor_kind, occurred_at)
    SELECT s.org_id, s.id, 1, NULL, s.saude, 'imported_initial_state',
           jsonb_build_object('synthetic', true, 'source', 'transition_log_backfill'), 'synthetic', COALESCE(s.created_at, now())
      FROM social_wiring.whatsapp_linhas s
     WHERE (p_org IS NULL OR s.org_id = p_org)
       AND NOT EXISTS (SELECT 1 FROM social_wiring.whatsapp_linha_events e WHERE e.entity_id = s.id)
    ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS v_n = ROW_COUNT;
    RETURN v_n;
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.whatsapp_linha_backfill_initial_state(UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.whatsapp_linha_backfill_initial_state(UUID) TO service_role;

SET search_path = social_wiring, public;

-- ----- 3. whatsapp_chat_envios (append-only) -----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS social_wiring.whatsapp_chat_envios (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id         UUID NOT NULL REFERENCES public.organizations (id) ON DELETE CASCADE,
    user_id        UUID NOT NULL,
    -- the subject, by id only (LGPD): never the phone, never the text
    contato_tipo   TEXT NOT NULL CONSTRAINT whatsapp_chat_envios_tipo_valido CHECK (contato_tipo IN ('lead', 'cliente', 'corretor')),
    contato_ref    TEXT NOT NULL CONSTRAINT whatsapp_chat_envios_ref_tamanho CHECK (char_length(contato_ref) BETWEEN 1 AND 80),
    frente         TEXT NOT NULL CONSTRAINT whatsapp_chat_envios_frente_valida CHECK (frente IN ('leads_followup', 'agenda', 'central_demandas', 'publicacao_imoveis', 'manutencao_carteira', 'permutas', 'campanhas', 'redes_sociais', 'juridico', 'sistemas_controle')),
    -- which line went out and why: `propria` = the user's own session; `sdr` = the main SDR line (Julia's)
    linha          TEXT CONSTRAINT whatsapp_chat_envios_linha_valida CHECK (linha IS NULL OR linha IN ('propria', 'sdr')),
    motivo_linha   TEXT CONSTRAINT whatsapp_chat_envios_motivo_linha_valido CHECK (motivo_linha IS NULL OR motivo_linha IN (
                       'propria', 'sem_configuracao', 'inativa', 'sem_conexao', 'sessao_indisponivel', 'saude_nao_verificavel')),
    connection_id  UUID REFERENCES social_wiring.whatsapp_connections (id) ON DELETE SET NULL,
    resultado      TEXT NOT NULL CONSTRAINT whatsapp_chat_envios_resultado_valido CHECK (resultado IN (
                       'enviado', 'bloqueado_opt_out', 'falha_envio', 'sem_linha')),
    -- the stored message (conversation_messages.id) when `enviado`
    mensagem_id    UUID,
    -- whether this send paused Julia in that conversation (NULL = not on Julia's line / nothing to pause)
    julia_pausada  BOOLEAN,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS whatsapp_chat_envios_org_idx
    ON social_wiring.whatsapp_chat_envios (org_id, created_at DESC);
CREATE INDEX IF NOT EXISTS whatsapp_chat_envios_contato_idx
    ON social_wiring.whatsapp_chat_envios (org_id, contato_tipo, contato_ref, created_at DESC);
-- the inbox fallback list: "my conversations from this area that went out on the SDR line"
CREATE INDEX IF NOT EXISTS whatsapp_chat_envios_caixa_idx
    ON social_wiring.whatsapp_chat_envios (org_id, user_id, frente, created_at DESC) WHERE linha = 'sdr';

CREATE OR REPLACE FUNCTION social_wiring.whatsapp_chat_envios_append_only() RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
BEGIN
    RAISE EXCEPTION 'whatsapp_chat_envios is append-only (% refused)', TG_OP;
END;
$fn$;
DROP TRIGGER IF EXISTS whatsapp_chat_envios_append_only ON social_wiring.whatsapp_chat_envios;
CREATE TRIGGER whatsapp_chat_envios_append_only BEFORE UPDATE OR DELETE ON social_wiring.whatsapp_chat_envios
    FOR EACH ROW EXECUTE FUNCTION social_wiring.whatsapp_chat_envios_append_only();

ALTER TABLE social_wiring.whatsapp_chat_envios ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "whatsapp_chat_envios_service_role" ON social_wiring.whatsapp_chat_envios;
CREATE POLICY "whatsapp_chat_envios_service_role" ON social_wiring.whatsapp_chat_envios
    FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE social_wiring.whatsapp_chat_envios FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT, INSERT ON TABLE social_wiring.whatsapp_chat_envios TO service_role;
COMMENT ON TABLE social_wiring.whatsapp_chat_envios IS 'tier:org';

-- ----- 4. the inbox pages (status_pagina, seeded 'desenvolvimento' until the owner releases them) -----------------
INSERT INTO social_wiring.status_pagina (nome_pagina, status, descricao) VALUES
    ('conversas_juridico',       'desenvolvimento', 'Conversas — Jurídico (caixa da linha de WhatsApp do jurídico)'),
    ('conversas_administrativo', 'desenvolvimento', 'Conversas — Administrativo (caixa da linha de WhatsApp da central de demandas)'),
    ('conversas_marketing',      'desenvolvimento', 'Conversas — Marketing (caixa da linha de WhatsApp de redes sociais)')
ON CONFLICT (nome_pagina) DO NOTHING;
