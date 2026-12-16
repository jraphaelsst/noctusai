-- ============================================================================
-- Migration 432 · social_wiring: Chaveiro -- custody of the keys owners leave with the office
-- ============================================================================
-- WHY
-- ---
-- Property owners leave keys with the office; corretores, partner corretores and owners take them out and bring
-- them back. Until now nobody could answer "where is the key of ONE10520 right now, who has it, since when"
-- (owner, 2026-12-16). Each physical key becomes a first-class row, every movement an intent-named event.
--
-- SHAPE
--   chaves            one row per PHYSICAL key (an imóvel may have several: portão, apartamento, controle...).
--                     `numero` (global sequence) -> `referencia` 'CH-000123', the human id printed on the label
--                     (with a QR that opens the key's page). Linked to the imóvel through the registry
--                     (org_id, codigo_imovel) -> imovel_registry(org_id, codigo_canonical): a sold / delisted
--                     imóvel keeps its keys' history. `status` (enum) is the CURRENT custody state:
--                       no_escritorio | retirada | com_proprietario | perdida | baixada
--   chave_events      the seed transition_log primitive over chaves.status (rendered below, never hand-edited):
--                     append-only, seq per key, who (actor_id) and when (occurred_at). The status row and its
--                     event are written in ONE transaction by the RPCs. Event types (closed vocabulary, CHECK
--                     `chave_events_tipo_valido` added AFTER the render):
--                       created                          (= chave_cadastrada; reserved name of the primitive)
--                       chave_retirada                   no_escritorio -> retirada      data: portador + termo
--                       chave_devolvida                  retirada -> no_escritorio      data: quem devolveu
--                       chave_entregue_ao_proprietario   no_escritorio|retirada -> com_proprietario
--                       chave_recebida_do_proprietario   com_proprietario -> no_escritorio
--                       chave_perdida                    any open state -> perdida
--                       chave_encontrada                 perdida -> no_escritorio
--                       chave_baixada                    no_escritorio|com_proprietario|perdida -> baixada
--                     A withdrawal's data carries `prazo_devolucao` (NULL today: no deadline yet -- the shape is
--                     ready for one) and the signed termo (storage path + sha256 + signed-at + signer name).
--   corretores_parceiros  PARTNER corretores (outside the house) as their OWN SW object (owner, 2026-12-16): the
--                     team registers them once on the "Parceiros" page; the chaveiro (and later other modules)
--                     references them by id. nome, CPF (unique per org), RG, e-mail, telefone, CRECI and the agency
--                     they represent -- the existing `imobiliaria_parceira` (migration 420), referenced, never copied
--                     (+ the declared CNPJ). Archivable. Owners / new owners are SW `clientes` (the source of truth
--                     for people; an owner is the imóvel's `imovel_proprietarios` row, migration 183) and an event
--                     names them by `cliente_id`; internal corretores are `lead_corretores`. Kept OUT of the
--                     append-only log so the partner's personal data (CPF, RG, e-mail, telefone) stays erasable
--                     (LGPD) -- an event carries `parceiro_id` + a non-sensitive snapshot (tipo + nome).
--
-- Records -> metrics (measurement-by-design): keys per imóvel / per status, withdrawals per corretor / per
-- holder tipo / per month, time out of the office per withdrawal (retirada -> devolvida occurred_at), keys
-- lost, keys handed back to owners, keys still out after N days (a future deadline alert reads the same rows); partners registered per agency /
-- per month (created_at, criado_por) and archived (arquivado_em, arquivado_por).
--
-- VISIBILITY: status_pagina 'chaveiro' and 'parceiros' seeded 'desenvolvimento' (the owner releases them).
-- tier:org on every table (service-role only; the API is the only reader/writer; no browser grant).
-- LGPD: corretores_parceiros.cpf / rg / email / telefone are personal data -- masked in every list, flagged in LGPD-WARNINGS.md;
-- the signed termo PDF carries the signer's CPF and lives in the private `social-wiring-documentos` bucket.
-- Backward compatible with the previous image (N-1): new tables only. FORWARD-ONLY, IDEMPOTENT. NOT applied by
-- the author.
-- GuardProbes: _SW_432_PROBES in mcp/noctusai/tools/noctus/dev/verify_db_guards.py (+ the transition-log guard
-- probes derived from the config marker below).
-- ============================================================================

SET search_path = social_wiring, public;

DO $guard$
BEGIN
  IF to_regclass('social_wiring.imovel_registry') IS NULL THEN
    RAISE EXCEPTION 'Migration 432 requires social_wiring.imovel_registry (migration 063) -- apply it first';
  END IF;
  IF to_regclass('social_wiring.lead_corretores') IS NULL THEN
    RAISE EXCEPTION 'Migration 432 requires social_wiring.lead_corretores (migration 025) -- apply it first';
  END IF;
  IF to_regclass('social_wiring.imobiliaria_parceira') IS NULL THEN
    RAISE EXCEPTION 'Migration 432 requires social_wiring.imobiliaria_parceira (migration 420) -- apply it first';
  END IF;
  IF to_regclass('social_wiring.status_pagina') IS NULL THEN
    RAISE EXCEPTION 'Migration 432 requires social_wiring.status_pagina (migration 001) -- apply it first';
  END IF;
END
$guard$;

-- ----- 1. chaves (the state table) ----------------------------------------------------------------------------
CREATE SEQUENCE IF NOT EXISTS social_wiring.chaves_numero_seq;
REVOKE ALL ON SEQUENCE social_wiring.chaves_numero_seq FROM PUBLIC, anon, authenticated;
GRANT USAGE, SELECT ON SEQUENCE social_wiring.chaves_numero_seq TO service_role;

CREATE TABLE IF NOT EXISTS social_wiring.chaves (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id         UUID NOT NULL REFERENCES public.organizations (id) ON DELETE CASCADE,
    numero         BIGINT NOT NULL DEFAULT nextval('social_wiring.chaves_numero_seq'),
    -- the label id: 'CH-' + 6 digits (more digits once the sequence passes 999999)
    referencia     TEXT GENERATED ALWAYS AS ('CH-' || lpad(numero::text, 6, '0')) STORED,
    codigo_imovel  TEXT NOT NULL,
    tipo           TEXT NOT NULL DEFAULT 'outra'
                       CONSTRAINT chaves_tipo_valido CHECK (tipo IN (
                           'porta', 'portao', 'apartamento', 'controle_remoto', 'cadeado', 'tag', 'outra')),
    descricao      TEXT CONSTRAINT chaves_descricao_tamanho CHECK (descricao IS NULL OR char_length(descricao) <= 200),
    status         TEXT NOT NULL DEFAULT 'no_escritorio'
                       CONSTRAINT chaves_status_valido CHECK (status IN (
                           'no_escritorio', 'retirada', 'com_proprietario', 'perdida', 'baixada')),
    criada_por     UUID,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT chaves_numero_unico UNIQUE (numero),
    CONSTRAINT chaves_imovel_fk FOREIGN KEY (org_id, codigo_imovel)
        REFERENCES social_wiring.imovel_registry (org_id, codigo_canonical) ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS chaves_org_imovel_idx ON social_wiring.chaves (org_id, codigo_imovel);
CREATE INDEX IF NOT EXISTS chaves_org_status_idx ON social_wiring.chaves (org_id, status);

ALTER TABLE social_wiring.chaves ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "chaves_service_role" ON social_wiring.chaves;
CREATE POLICY "chaves_service_role" ON social_wiring.chaves
    FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE social_wiring.chaves FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT, INSERT, UPDATE ON TABLE social_wiring.chaves TO service_role;
COMMENT ON TABLE social_wiring.chaves IS 'tier:org';

-- ----- 2. corretores_parceiros (the SW object for partner corretores; the chaveiro and other modules reference it) --
-- A partner corretor is registered ONCE on the platform (page "Parceiros") and referenced by id. The agency they
-- represent is the existing `imobiliaria_parceira` (migration 420): referenced by (org_id, imobiliaria_parceira_id),
-- never copied; `imobiliaria_cnpj` is what the partner declared for it (nullable). Archived = `arquivado_em` set:
-- kept (history keeps naming them) but out of every picker.
CREATE TABLE IF NOT EXISTS social_wiring.corretores_parceiros (
    id                       UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id                   UUID NOT NULL REFERENCES public.organizations (id) ON DELETE CASCADE,
    nome                     TEXT NOT NULL
                                 CONSTRAINT corretores_parceiros_nome_tamanho CHECK (char_length(btrim(nome)) BETWEEN 2 AND 120),
    -- 11 digits, no punctuation (the API normalizes with the seed check-digit rule); NULL once anonymized
    cpf                      TEXT CONSTRAINT corretores_parceiros_cpf_formato CHECK (cpf IS NULL OR cpf ~ '^[0-9]{11}$'),
    rg                       TEXT CONSTRAINT corretores_parceiros_rg_tamanho CHECK (rg IS NULL OR char_length(rg) <= 20),
    email                    TEXT CONSTRAINT corretores_parceiros_email_formato
                                 CHECK (email IS NULL OR (char_length(email) <= 254 AND email ~ '^[^@[:space:]]+@[^@[:space:]]+\.[^@[:space:]]+$')),
    telefone                 TEXT CONSTRAINT corretores_parceiros_telefone_tamanho CHECK (telefone IS NULL OR char_length(telefone) <= 32),
    creci                    TEXT CONSTRAINT corretores_parceiros_creci_tamanho CHECK (creci IS NULL OR char_length(creci) <= 30),
    imobiliaria_parceira_id  UUID,
    -- 14 characters (numeric or the 2026 alphanumeric CNPJ), no punctuation
    imobiliaria_cnpj         TEXT CONSTRAINT corretores_parceiros_cnpj_formato
                                 CHECK (imobiliaria_cnpj IS NULL OR imobiliaria_cnpj ~ '^[0-9A-Z]{12}[0-9]{2}$'),
    criado_por               UUID,
    arquivado_em             TIMESTAMPTZ,
    arquivado_por            UUID,
    anonimizado_em           TIMESTAMPTZ,
    created_at               TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at               TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT corretores_parceiros_imobiliaria_fk FOREIGN KEY (org_id, imobiliaria_parceira_id)
        REFERENCES social_wiring.imobiliaria_parceira (org_id, id) ON DELETE RESTRICT
);
-- one row per person per org: the same CPF is the same person (archived ones included: reactivate, never duplicate)
CREATE UNIQUE INDEX IF NOT EXISTS corretores_parceiros_cpf_uq
    ON social_wiring.corretores_parceiros (org_id, cpf) WHERE cpf IS NOT NULL;
CREATE INDEX IF NOT EXISTS corretores_parceiros_org_nome_idx
    ON social_wiring.corretores_parceiros (org_id, lower(nome));
CREATE INDEX IF NOT EXISTS corretores_parceiros_imobiliaria_idx
    ON social_wiring.corretores_parceiros (org_id, imobiliaria_parceira_id) WHERE imobiliaria_parceira_id IS NOT NULL;

CREATE OR REPLACE FUNCTION social_wiring.corretores_parceiros_touch() RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
BEGIN
    NEW.updated_at := now();
    RETURN NEW;
END;
$fn$;
DROP TRIGGER IF EXISTS corretores_parceiros_touch ON social_wiring.corretores_parceiros;
CREATE TRIGGER corretores_parceiros_touch BEFORE UPDATE ON social_wiring.corretores_parceiros
    FOR EACH ROW EXECUTE FUNCTION social_wiring.corretores_parceiros_touch();
REVOKE ALL ON FUNCTION social_wiring.corretores_parceiros_touch() FROM PUBLIC, anon, authenticated;

ALTER TABLE social_wiring.corretores_parceiros ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "corretores_parceiros_service_role" ON social_wiring.corretores_parceiros;
CREATE POLICY "corretores_parceiros_service_role" ON social_wiring.corretores_parceiros
    FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE social_wiring.corretores_parceiros FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT, INSERT, UPDATE ON TABLE social_wiring.corretores_parceiros TO service_role;
COMMENT ON TABLE social_wiring.corretores_parceiros IS 'tier:org';
COMMENT ON COLUMN social_wiring.corretores_parceiros.cpf IS
    'Personal data (LGPD). Masked in every list; NULL after anonimizado_em.';
COMMENT ON COLUMN social_wiring.corretores_parceiros.rg IS
    'Personal data (LGPD). Shown only on the partner''s own edit form; NULL after anonimizado_em.';

-- ----- 3. chave_events: the seed transition_log primitive on chaves.status ------------------------------------------
-- Rendered by noctusai_lib.domain.transition_log (never hand-edit the render -- re-render).
-- Transition log -- generated by noctusai_lib.domain.transition_log.sql (do not hand-edit)

-- transition-log-config: {"actor_kinds":["user","system"],"aggregate":"chave","foreign_key":true,"key":[{"name":"entity_id","state_column":"id","type":"uuid"}],"schema":"social_wiring","state_column":"status","state_created_at_column":"created_at","state_org_column":"org_id","state_table":"chaves","state_type":"text","state_updated_at_column":"updated_at"}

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

-- Events of `chave` (state truth: social_wiring.chaves.status). Append-only; seq 1 is always the creation event.
CREATE TABLE IF NOT EXISTS social_wiring.chave_events (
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
    CONSTRAINT chave_events_seq_positive CHECK (seq >= 1),
    CONSTRAINT chave_events_creation_first CHECK ((seq = 1) = (event_type IN ('created', 'imported_initial_state')) AND (event_type NOT IN ('created', 'imported_initial_state') OR from_state IS NULL)),
    CONSTRAINT chave_events_event_type_shape CHECK (event_type ~ '^[a-z][a-z0-9_.]*$'),
    CONSTRAINT chave_events_data_object CHECK (jsonb_typeof(data) = 'object'),
    CONSTRAINT chave_events_actor_kind CHECK (actor_kind IN ('user', 'system', 'synthetic'))
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_chave_events_entity_seq ON social_wiring.chave_events (entity_id, seq);
CREATE INDEX IF NOT EXISTS idx_chave_events_org_entity_seq ON social_wiring.chave_events (org_id, entity_id, seq);
CREATE INDEX IF NOT EXISTS idx_chave_events_correlation ON social_wiring.chave_events (org_id, correlation_id) WHERE correlation_id IS NOT NULL;
DO $do$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'chave_events_entity_fk' AND conrelid = 'social_wiring.chave_events'::regclass) THEN
        ALTER TABLE social_wiring.chave_events ADD CONSTRAINT chave_events_entity_fk FOREIGN KEY (entity_id)
            REFERENCES social_wiring.chaves (id) ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY IMMEDIATE;
    END IF;
END
$do$;
ALTER TABLE social_wiring.chave_events ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "chave_events_select_own_org" ON social_wiring.chave_events;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.chave_events;
CREATE POLICY "service_role_bypass" ON social_wiring.chave_events FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON social_wiring.chave_events FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.chave_events TO service_role;
COMMENT ON TABLE social_wiring.chave_events IS 'tier:org';

-- Immutability: UPDATE always refused, DELETE only under noctus_tl.erase_chave (set by chave_erase_subject alone).
-- guc-carveout-guard: rendered by noctusai_lib.domain.sql_templates.guc_carveout_guard_sql
CREATE OR REPLACE FUNCTION social_wiring.guard_chave_events_append_only()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = social_wiring, public
AS $$
BEGIN
    IF TG_OP = 'DELETE' AND current_setting('noctus_tl.erase_chave', true) = 'on' THEN
        RETURN OLD;
    END IF;
    RAISE EXCEPTION 'chave_events is append-only' USING ERRCODE = 'TL001';
END;
$$;

REVOKE ALL ON FUNCTION social_wiring.guard_chave_events_append_only() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.guard_chave_events_append_only() TO service_role;

DROP TRIGGER IF EXISTS guard_chave_events_append_only ON social_wiring.chave_events;
CREATE TRIGGER guard_chave_events_append_only
    BEFORE UPDATE OR DELETE ON social_wiring.chave_events
    FOR EACH ROW EXECUTE FUNCTION social_wiring.guard_chave_events_append_only();

CREATE OR REPLACE FUNCTION social_wiring.chave_events_refuse_truncate() RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
BEGIN
    RAISE EXCEPTION 'chave_events is append-only (TRUNCATE refused)' USING ERRCODE = 'TL001';
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.chave_events_refuse_truncate() FROM PUBLIC, anon, authenticated;
DROP TRIGGER IF EXISTS chave_events_no_truncate ON social_wiring.chave_events;
CREATE TRIGGER chave_events_no_truncate BEFORE TRUNCATE ON social_wiring.chave_events
    FOR EACH STATEMENT EXECUTE FUNCTION social_wiring.chave_events_refuse_truncate();

-- Row-locked RPCs of `chave`: lock the state row, compare-and-set, write state + event in ONE transaction.

CREATE OR REPLACE FUNCTION social_wiring.chave_create(p_org UUID, p_row JSONB, p_data JSONB DEFAULT '{}'::jsonb, p_actor_id UUID DEFAULT NULL, p_actor_kind TEXT DEFAULT 'user', p_correlation_id UUID DEFAULT NULL, p_event_id UUID DEFAULT NULL, p_occurred_at TIMESTAMPTZ DEFAULT NULL) RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_row  JSONB;
    v_cols TEXT;
    v_ins  JSONB;
    v_key  JSONB;
    v_prev social_wiring.chave_events%ROWTYPE;
    v_ev   social_wiring.chave_events%ROWTYPE;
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
        SELECT * INTO v_prev FROM social_wiring.chave_events WHERE id = p_event_id;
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
                       'social_wiring', 'chaves', v_cols, v_cols, 'social_wiring', 'chaves')
            INTO v_ins USING v_row;
        v_key := jsonb_build_object('entity_id', v_ins->'id');
        INSERT INTO social_wiring.chave_events (id, org_id, entity_id, seq, from_state, to_state, event_type, data, actor_id, actor_kind, correlation_id, occurred_at)
        VALUES (COALESCE(p_event_id, gen_random_uuid()), p_org, (v_key->>'entity_id')::uuid, 1, NULL, (v_ins->>'status')::text, 'created', p_data, p_actor_id, p_actor_kind, p_correlation_id, COALESCE(p_occurred_at, now())) RETURNING * INTO v_ev;
    EXCEPTION
        WHEN unique_violation THEN
            IF p_event_id IS NOT NULL THEN
                SELECT * INTO v_prev FROM social_wiring.chave_events WHERE id = p_event_id;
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
REVOKE ALL ON FUNCTION social_wiring.chave_create(UUID, JSONB, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.chave_create(UUID, JSONB, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) TO service_role;

CREATE OR REPLACE FUNCTION social_wiring.chave_record_created(p_org UUID, p_key JSONB, p_data JSONB DEFAULT '{}'::jsonb, p_actor_id UUID DEFAULT NULL, p_actor_kind TEXT DEFAULT 'user', p_correlation_id UUID DEFAULT NULL, p_event_id UUID DEFAULT NULL, p_occurred_at TIMESTAMPTZ DEFAULT NULL) RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_cur     text;
    v_created TIMESTAMPTZ;
    v_seq     INTEGER;
    v_prev    social_wiring.chave_events%ROWTYPE;
    v_ev      social_wiring.chave_events%ROWTYPE;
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
    SELECT s.status, s.created_at INTO v_cur, v_created FROM social_wiring.chaves s
        WHERE s.id = (p_key->>'entity_id')::uuid AND s.org_id = p_org FOR UPDATE;
    IF NOT FOUND THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'not_found');
    END IF;
    IF p_event_id IS NOT NULL THEN
        SELECT * INTO v_prev FROM social_wiring.chave_events WHERE id = p_event_id;
        IF FOUND THEN
            IF v_prev.org_id = p_org AND v_prev.entity_id = (p_key->>'entity_id')::uuid AND v_prev.event_type = 'created' THEN
                RETURN jsonb_build_object('status', 'replayed', 'event', to_jsonb(v_prev));
            END IF;
            RETURN jsonb_build_object('status', 'refused', 'code', 'idempotency_conflict');
        END IF;
    END IF;
    IF EXISTS (SELECT 1 FROM social_wiring.chave_events e WHERE e.entity_id = (p_key->>'entity_id')::uuid) THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'history_exists');
    END IF;
    INSERT INTO social_wiring.chave_events (id, org_id, entity_id, seq, from_state, to_state, event_type, data, actor_id, actor_kind, correlation_id, occurred_at)
        VALUES (COALESCE(p_event_id, gen_random_uuid()), p_org, (p_key->>'entity_id')::uuid, 1, NULL, v_cur, 'created', p_data, p_actor_id, p_actor_kind, p_correlation_id, COALESCE(p_occurred_at, now())) RETURNING * INTO v_ev;
    RETURN jsonb_build_object('status', 'ok', 'event', to_jsonb(v_ev));
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.chave_record_created(UUID, JSONB, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.chave_record_created(UUID, JSONB, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) TO service_role;

CREATE OR REPLACE FUNCTION social_wiring.chave_transition(p_org UUID, p_key JSONB, p_from text, p_to text, p_event_type TEXT DEFAULT 'transitioned', p_data JSONB DEFAULT '{}'::jsonb, p_actor_id UUID DEFAULT NULL, p_actor_kind TEXT DEFAULT 'user', p_correlation_id UUID DEFAULT NULL, p_event_id UUID DEFAULT NULL, p_occurred_at TIMESTAMPTZ DEFAULT NULL) RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_cur     text;
    v_created TIMESTAMPTZ;
    v_seq     INTEGER;
    v_prev    social_wiring.chave_events%ROWTYPE;
    v_ev      social_wiring.chave_events%ROWTYPE;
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
    SELECT s.status, s.created_at INTO v_cur, v_created FROM social_wiring.chaves s
        WHERE s.id = (p_key->>'entity_id')::uuid AND s.org_id = p_org FOR UPDATE;
    IF NOT FOUND THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'not_found');
    END IF;
    IF p_event_id IS NOT NULL THEN
        SELECT * INTO v_prev FROM social_wiring.chave_events WHERE id = p_event_id;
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
    SELECT COALESCE(max(e.seq), 0) INTO v_seq FROM social_wiring.chave_events e WHERE e.entity_id = (p_key->>'entity_id')::uuid;
    IF v_seq = 0 THEN
        -- No history yet (an entity older than its log): its initial state becomes a synthetic seq 1 first.
        INSERT INTO social_wiring.chave_events (id, org_id, entity_id, seq, from_state, to_state, event_type, data, actor_id, actor_kind, correlation_id, occurred_at)
        VALUES (gen_random_uuid(), p_org, (p_key->>'entity_id')::uuid, 1, NULL, v_cur, 'imported_initial_state', jsonb_build_object('synthetic', true, 'source', 'lazy_first_transition'), NULL, 'synthetic', p_correlation_id, COALESCE(v_created, now()));
        v_seq := 1;
    END IF;
    UPDATE social_wiring.chaves s SET status = p_to, updated_at = now() WHERE s.id = (p_key->>'entity_id')::uuid AND s.org_id = p_org;
    INSERT INTO social_wiring.chave_events (id, org_id, entity_id, seq, from_state, to_state, event_type, data, actor_id, actor_kind, correlation_id, occurred_at)
        VALUES (COALESCE(p_event_id, gen_random_uuid()), p_org, (p_key->>'entity_id')::uuid, v_seq + 1, v_cur, p_to, p_event_type, p_data, p_actor_id, p_actor_kind, p_correlation_id, COALESCE(p_occurred_at, now())) RETURNING * INTO v_ev;
    RETURN jsonb_build_object('status', 'ok', 'event', to_jsonb(v_ev));
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.chave_transition(UUID, JSONB, text, text, TEXT, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.chave_transition(UUID, JSONB, text, text, TEXT, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) TO service_role;

CREATE OR REPLACE FUNCTION social_wiring.chave_history(p_org UUID, p_key JSONB) RETURNS JSONB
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
        (SELECT jsonb_agg(to_jsonb(e) ORDER BY e.seq) FROM social_wiring.chave_events e WHERE e.org_id = p_org AND e.entity_id = (p_key->>'entity_id')::uuid),
        '[]'::jsonb));
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.chave_history(UUID, JSONB) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.chave_history(UUID, JSONB) TO service_role;

CREATE OR REPLACE FUNCTION social_wiring.chave_erase_subject(p_org UUID, p_subject JSONB, p_reason TEXT, p_actor_id UUID DEFAULT NULL) RETURNS JSONB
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
    PERFORM set_config('noctus_tl.erase_chave', 'on', true);
    BEGIN
        DELETE FROM social_wiring.chave_events e WHERE e.org_id = p_org AND (NOT (p_subject ? 'entity_id') OR e.entity_id = (p_subject->>'entity_id')::uuid);
        GET DIAGNOSTICS v_n = ROW_COUNT;
    EXCEPTION WHEN OTHERS THEN
        PERFORM set_config('noctus_tl.erase_chave', 'off', true);
        RAISE;
    END;
    PERFORM set_config('noctus_tl.erase_chave', 'off', true);
    INSERT INTO social_wiring.transition_log_erasures (org_id, aggregate, subject, events_deleted, reason, actor_id)
        VALUES (p_org, 'chave', p_subject, v_n, p_reason, p_actor_id);
    RETURN jsonb_build_object('status', 'ok', 'deleted', v_n);
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.chave_erase_subject(UUID, JSONB, TEXT, UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.chave_erase_subject(UUID, JSONB, TEXT, UUID) TO service_role;

CREATE OR REPLACE FUNCTION social_wiring.chave_backfill_initial_state(p_org UUID DEFAULT NULL) RETURNS INTEGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_n INTEGER;
BEGIN
    INSERT INTO social_wiring.chave_events (org_id, entity_id, seq, from_state, to_state, event_type, data, actor_kind, occurred_at)
    SELECT s.org_id, s.id, 1, NULL, s.status, 'imported_initial_state',
           jsonb_build_object('synthetic', true, 'source', 'transition_log_backfill'), 'synthetic', COALESCE(s.created_at, now())
      FROM social_wiring.chaves s
     WHERE (p_org IS NULL OR s.org_id = p_org)
       AND NOT EXISTS (SELECT 1 FROM social_wiring.chave_events e WHERE e.entity_id = s.id)
    ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS v_n = ROW_COUNT;
    RETURN v_n;
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.chave_backfill_initial_state(UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.chave_backfill_initial_state(UUID) TO service_role;

-- ----- 4. the closed event vocabulary (added after the render; the render leaves event_type open) ------------------
SET search_path = social_wiring, public;
ALTER TABLE social_wiring.chave_events DROP CONSTRAINT IF EXISTS chave_events_tipo_valido;
ALTER TABLE social_wiring.chave_events ADD CONSTRAINT chave_events_tipo_valido CHECK (event_type IN (
    'created', 'imported_initial_state',
    'chave_retirada', 'chave_devolvida', 'chave_entregue_ao_proprietario', 'chave_recebida_do_proprietario',
    'chave_perdida', 'chave_encontrada', 'chave_baixada'));

-- ----- 5. the page --------------------------------------------------------------------------------------------------
INSERT INTO social_wiring.status_pagina (nome_pagina, status, descricao) VALUES
    ('chaveiro', 'desenvolvimento', 'Chaveiro — custódia das chaves dos imóveis (retiradas, devoluções, termos e etiquetas)')
ON CONFLICT (nome_pagina) DO NOTHING;
INSERT INTO social_wiring.status_pagina (nome_pagina, status, descricao) VALUES
    ('parceiros', 'desenvolvimento', 'Parceiros — corretores parceiros (de outras imobiliárias) cadastrados uma vez e usados pelos módulos')
ON CONFLICT (nome_pagina) DO NOTHING;
