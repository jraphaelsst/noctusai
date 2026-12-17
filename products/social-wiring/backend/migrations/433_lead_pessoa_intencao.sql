-- ============================================================================
-- Migration 433 · social_wiring: the lead points to its PERSON and carries an INTENTION with dated stages
-- ============================================================================
-- Owner decision 2026-12-16: a PERSON is one `clientes` row (CPF, documents, certidões); buyer and seller are ROLES in a sale. A LEAD is
-- each time the person contacts us: it points to the person, keeps its origin and carries an intention (`comprar` | `vender`) whose
-- stages are recorded as immutable events. Code: `app/modules/leads/services/lead_funil.py` (the stage lists and the CHECK come from it).
--
--   1. `leads.cliente_id` -> clientes(id) ON DELETE SET NULL, indexed (org_id, cliente_id). Org-scoped by the guard trigger
--      `guard_leads_cliente_mesma_org` (a lead can only point to a person of its own org).
--   2. Backfill from the bridge `atendimentos(lead_id, cliente_id)`: set ONLY where exactly one distinct person of the lead's org maps to
--      the lead (an ambiguous lead stays NULL; a human resolves it). Same rule, going forward, in the AFTER trigger
--      `trg_leads_cliente_do_atendimento` on `atendimentos`: every path that links an atendimento to a person (manual lead, ad intake,
--      Julia, the clientes sweep, a merge's repoint) sets the lead's person by construction, in the same transaction.
--   3. `leads.funil` = '<intencao>:<estagio>' (CHECK `leads_funil_valido`, default 'comprar:chegou'); `leads.intencao` / `leads.estagio`
--      are GENERATED from it (reads, reports, indexes). One column = an intention switch and its stage reset are one compare-and-set.
--   4. The seed transition log over `leads.funil` (aggregate `lead_funil`, rendered below by noctusai_lib.domain.transition_log; never
--      hand-edit the render): `lead_funil_events` + the `lead_funil_*` RPCs. No eager backfill: a lead's first move writes its synthetic
--      `imported_initial_state` (dated by `leads.created_at`), so history is exact from the cutover only.
--
-- Tier: `leads` stays as it was (tier:org); `lead_funil_events` is tier:org, service-role only (the render). Backward compatible with the
-- previous image (new nullable / defaulted columns, generated columns no old code writes, a trigger that only fills a NULL-able column).
-- Metrics enabled: leads per intention x stage x origin x period; time between stages (event diffs); comprar->fechado and
-- vender->vendido conversion; losses (`perdido` / `desistiu`) and intention switches; leads per person (repeat contact).
-- FORWARD-ONLY, IDEMPOTENT. NOT applied by the author.
SET search_path = social_wiring, public;

-- ── 1. the lead's person ────────────────────────────────────────────────────────────────────────────────────────────
ALTER TABLE social_wiring.leads ADD COLUMN IF NOT EXISTS cliente_id UUID REFERENCES social_wiring.clientes(id) ON DELETE SET NULL;
CREATE INDEX IF NOT EXISTS idx_sw_leads_org_cliente ON social_wiring.leads (org_id, cliente_id) WHERE cliente_id IS NOT NULL;

CREATE OR REPLACE FUNCTION social_wiring.guard_leads_cliente_mesma_org() RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
BEGIN
    IF NEW.cliente_id IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM social_wiring.clientes c WHERE c.id = NEW.cliente_id AND c.org_id = NEW.org_id) THEN
        RAISE EXCEPTION 'leads.cliente_id: a pessoa nao pertence a org do lead' USING ERRCODE = 'check_violation';
    END IF;
    RETURN NEW;
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.guard_leads_cliente_mesma_org() FROM PUBLIC, anon, authenticated;
DROP TRIGGER IF EXISTS trg_guard_leads_cliente_mesma_org ON social_wiring.leads;
CREATE TRIGGER trg_guard_leads_cliente_mesma_org
    BEFORE INSERT OR UPDATE OF cliente_id, org_id ON social_wiring.leads
    FOR EACH ROW EXECUTE FUNCTION social_wiring.guard_leads_cliente_mesma_org();

-- The one rule (backfill + going forward): the lead's person = the single distinct person of ITS org its atendimentos point to.
-- Ambiguous (2+) or none: the lead keeps what it has. Never picks a person of another org (so the guard above never fires from here).
CREATE OR REPLACE FUNCTION social_wiring.leads_recalcular_cliente(p_org UUID, p_lead UUID) RETURNS VOID
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_ids UUID[];
BEGIN
    SELECT array_agg(DISTINCT a.cliente_id) INTO v_ids
      FROM social_wiring.atendimentos a
      JOIN social_wiring.clientes c ON c.id = a.cliente_id AND c.org_id = p_org
     WHERE a.org_id = p_org AND a.lead_id = p_lead;
    IF cardinality(v_ids) = 1 THEN
        UPDATE social_wiring.leads SET cliente_id = v_ids[1]
         WHERE id = p_lead AND org_id = p_org AND cliente_id IS DISTINCT FROM v_ids[1];
    END IF;
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.leads_recalcular_cliente(UUID, UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.leads_recalcular_cliente(UUID, UUID) TO service_role;

CREATE OR REPLACE FUNCTION social_wiring.leads_cliente_do_atendimento() RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
BEGIN
    IF NEW.lead_id IS NOT NULL THEN
        PERFORM social_wiring.leads_recalcular_cliente(NEW.org_id, NEW.lead_id);
    END IF;
    IF TG_OP = 'UPDATE' AND OLD.lead_id IS NOT NULL AND OLD.lead_id IS DISTINCT FROM NEW.lead_id THEN
        PERFORM social_wiring.leads_recalcular_cliente(OLD.org_id, OLD.lead_id);
    END IF;
    RETURN NULL;
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.leads_cliente_do_atendimento() FROM PUBLIC, anon, authenticated;
DROP TRIGGER IF EXISTS trg_leads_cliente_do_atendimento ON social_wiring.atendimentos;
CREATE TRIGGER trg_leads_cliente_do_atendimento
    AFTER INSERT OR UPDATE OF cliente_id, lead_id ON social_wiring.atendimentos
    FOR EACH ROW EXECUTE FUNCTION social_wiring.leads_cliente_do_atendimento();

-- Backfill (set-based, the same rule): only leads still without a person, only a single distinct same-org person.
UPDATE social_wiring.leads l
   SET cliente_id = m.cliente_id
  FROM (
    SELECT a.org_id, a.lead_id, (array_agg(DISTINCT a.cliente_id))[1] AS cliente_id
      FROM social_wiring.atendimentos a
      JOIN social_wiring.clientes c ON c.id = a.cliente_id AND c.org_id = a.org_id
     WHERE a.lead_id IS NOT NULL
     GROUP BY a.org_id, a.lead_id
    HAVING count(DISTINCT a.cliente_id) = 1
  ) m
 WHERE l.id = m.lead_id AND l.org_id = m.org_id AND l.cliente_id IS NULL;

-- ── 3. intention + stage ────────────────────────────────────────────────────────────────────────────────────────────
ALTER TABLE social_wiring.leads ADD COLUMN IF NOT EXISTS funil TEXT NOT NULL DEFAULT 'comprar:chegou';
ALTER TABLE social_wiring.leads DROP CONSTRAINT IF EXISTS leads_funil_valido;
ALTER TABLE social_wiring.leads ADD CONSTRAINT leads_funil_valido CHECK (funil IN ('comprar:chegou', 'comprar:qualificado', 'comprar:visita', 'comprar:proposta', 'comprar:negociacao', 'comprar:fechado', 'comprar:perdido', 'vender:chegou', 'vender:perfil_coletado', 'vender:documentos', 'vender:fotos', 'vender:anunciado', 'vender:vendido', 'vender:desistiu'));
ALTER TABLE social_wiring.leads ADD COLUMN IF NOT EXISTS intencao TEXT GENERATED ALWAYS AS (split_part(funil, ':', 1)) STORED;
ALTER TABLE social_wiring.leads ADD COLUMN IF NOT EXISTS estagio TEXT GENERATED ALWAYS AS (split_part(funil, ':', 2)) STORED;
CREATE INDEX IF NOT EXISTS idx_sw_leads_org_intencao_estagio ON social_wiring.leads (org_id, intencao, estagio);

-- ── 4. the seed transition log over leads.funil ─────────────────────────────────────────────────────────────────────

-- Transition log -- generated by noctusai_lib.domain.transition_log.sql (do not hand-edit)

-- transition-log-config: {"actor_kinds":["user","agent","system","integration"],"aggregate":"lead_funil","foreign_key":true,"key":[{"name":"entity_id","state_column":"id","type":"uuid"}],"schema":"social_wiring","state_column":"funil","state_created_at_column":"created_at","state_org_column":"org_id","state_table":"leads","state_type":"text","state_updated_at_column":"updated_at"}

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

-- Events of `lead_funil` (state truth: social_wiring.leads.funil). Append-only; seq 1 is always the creation event.
CREATE TABLE IF NOT EXISTS social_wiring.lead_funil_events (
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
    CONSTRAINT lead_funil_events_seq_positive CHECK (seq >= 1),
    CONSTRAINT lead_funil_events_creation_first CHECK ((seq = 1) = (event_type IN ('created', 'imported_initial_state')) AND (event_type NOT IN ('created', 'imported_initial_state') OR from_state IS NULL)),
    CONSTRAINT lead_funil_events_event_type_shape CHECK (event_type ~ '^[a-z][a-z0-9_.]*$'),
    CONSTRAINT lead_funil_events_data_object CHECK (jsonb_typeof(data) = 'object'),
    CONSTRAINT lead_funil_events_actor_kind CHECK (actor_kind IN ('user', 'agent', 'system', 'integration', 'synthetic'))
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_lead_funil_events_entity_seq ON social_wiring.lead_funil_events (entity_id, seq);
CREATE INDEX IF NOT EXISTS idx_lead_funil_events_org_entity_seq ON social_wiring.lead_funil_events (org_id, entity_id, seq);
CREATE INDEX IF NOT EXISTS idx_lead_funil_events_correlation ON social_wiring.lead_funil_events (org_id, correlation_id) WHERE correlation_id IS NOT NULL;
DO $do$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'lead_funil_events_entity_fk' AND conrelid = 'social_wiring.lead_funil_events'::regclass) THEN
        ALTER TABLE social_wiring.lead_funil_events ADD CONSTRAINT lead_funil_events_entity_fk FOREIGN KEY (entity_id)
            REFERENCES social_wiring.leads (id) ON DELETE NO ACTION ON UPDATE NO ACTION DEFERRABLE INITIALLY IMMEDIATE;
    END IF;
END
$do$;
ALTER TABLE social_wiring.lead_funil_events ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "lead_funil_events_select_own_org" ON social_wiring.lead_funil_events;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.lead_funil_events;
CREATE POLICY "service_role_bypass" ON social_wiring.lead_funil_events FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON social_wiring.lead_funil_events FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.lead_funil_events TO service_role;
COMMENT ON TABLE social_wiring.lead_funil_events IS 'tier:org';

-- Immutability: UPDATE always refused, DELETE only under noctus_tl.erase_lead_funil (set by lead_funil_erase_subject alone).
-- guc-carveout-guard: rendered by noctusai_lib.domain.sql_templates.guc_carveout_guard_sql
CREATE OR REPLACE FUNCTION social_wiring.guard_lead_funil_events_append_only()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = social_wiring, public
AS $$
BEGIN
    IF TG_OP = 'DELETE' AND current_setting('noctus_tl.erase_lead_funil', true) = 'on' THEN
        RETURN OLD;
    END IF;
    RAISE EXCEPTION 'lead_funil_events is append-only' USING ERRCODE = 'TL001';
END;
$$;

REVOKE ALL ON FUNCTION social_wiring.guard_lead_funil_events_append_only() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.guard_lead_funil_events_append_only() TO service_role;

DROP TRIGGER IF EXISTS guard_lead_funil_events_append_only ON social_wiring.lead_funil_events;
CREATE TRIGGER guard_lead_funil_events_append_only
    BEFORE UPDATE OR DELETE ON social_wiring.lead_funil_events
    FOR EACH ROW EXECUTE FUNCTION social_wiring.guard_lead_funil_events_append_only();

CREATE OR REPLACE FUNCTION social_wiring.lead_funil_events_refuse_truncate() RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
BEGIN
    RAISE EXCEPTION 'lead_funil_events is append-only (TRUNCATE refused)' USING ERRCODE = 'TL001';
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.lead_funil_events_refuse_truncate() FROM PUBLIC, anon, authenticated;
DROP TRIGGER IF EXISTS lead_funil_events_no_truncate ON social_wiring.lead_funil_events;
CREATE TRIGGER lead_funil_events_no_truncate BEFORE TRUNCATE ON social_wiring.lead_funil_events
    FOR EACH STATEMENT EXECUTE FUNCTION social_wiring.lead_funil_events_refuse_truncate();

-- Row-locked RPCs of `lead_funil`: lock the state row, compare-and-set, write state + event in ONE transaction.

CREATE OR REPLACE FUNCTION social_wiring.lead_funil_create(p_org UUID, p_row JSONB, p_data JSONB DEFAULT '{}'::jsonb, p_actor_id UUID DEFAULT NULL, p_actor_kind TEXT DEFAULT 'user', p_correlation_id UUID DEFAULT NULL, p_event_id UUID DEFAULT NULL, p_occurred_at TIMESTAMPTZ DEFAULT NULL) RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_row  JSONB;
    v_cols TEXT;
    v_ins  JSONB;
    v_key  JSONB;
    v_prev social_wiring.lead_funil_events%ROWTYPE;
    v_ev   social_wiring.lead_funil_events%ROWTYPE;
BEGIN
    IF p_row IS NULL OR jsonb_typeof(p_row) <> 'object' THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_row');
    END IF;
    p_data := COALESCE(p_data, '{}'::jsonb);
    IF jsonb_typeof(p_data) <> 'object' THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_data');
    END IF;
    IF p_actor_kind IS NULL OR p_actor_kind <> ALL (ARRAY['user', 'agent', 'system', 'integration']::text[]) THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_actor_kind');
    END IF;
    IF p_event_id IS NOT NULL THEN
        SELECT * INTO v_prev FROM social_wiring.lead_funil_events WHERE id = p_event_id;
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
                       'social_wiring', 'leads', v_cols, v_cols, 'social_wiring', 'leads')
            INTO v_ins USING v_row;
        v_key := jsonb_build_object('entity_id', v_ins->'id');
        INSERT INTO social_wiring.lead_funil_events (id, org_id, entity_id, seq, from_state, to_state, event_type, data, actor_id, actor_kind, correlation_id, occurred_at)
        VALUES (COALESCE(p_event_id, gen_random_uuid()), p_org, (v_key->>'entity_id')::uuid, 1, NULL, (v_ins->>'funil')::text, 'created', p_data, p_actor_id, p_actor_kind, p_correlation_id, COALESCE(p_occurred_at, now())) RETURNING * INTO v_ev;
    EXCEPTION
        WHEN unique_violation THEN
            IF p_event_id IS NOT NULL THEN
                SELECT * INTO v_prev FROM social_wiring.lead_funil_events WHERE id = p_event_id;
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
REVOKE ALL ON FUNCTION social_wiring.lead_funil_create(UUID, JSONB, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.lead_funil_create(UUID, JSONB, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) TO service_role;

CREATE OR REPLACE FUNCTION social_wiring.lead_funil_record_created(p_org UUID, p_key JSONB, p_data JSONB DEFAULT '{}'::jsonb, p_actor_id UUID DEFAULT NULL, p_actor_kind TEXT DEFAULT 'user', p_correlation_id UUID DEFAULT NULL, p_event_id UUID DEFAULT NULL, p_occurred_at TIMESTAMPTZ DEFAULT NULL) RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_cur     text;
    v_created TIMESTAMPTZ;
    v_seq     INTEGER;
    v_prev    social_wiring.lead_funil_events%ROWTYPE;
    v_ev      social_wiring.lead_funil_events%ROWTYPE;
BEGIN
    IF p_key IS NULL OR jsonb_typeof(p_key) <> 'object' OR (p_key->>'entity_id') IS NULL THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_key');
    END IF;
    p_data := COALESCE(p_data, '{}'::jsonb);
    IF jsonb_typeof(p_data) <> 'object' THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_data');
    END IF;
    IF p_actor_kind IS NULL OR p_actor_kind <> ALL (ARRAY['user', 'agent', 'system', 'integration']::text[]) THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_actor_kind');
    END IF;
    SELECT s.funil, s.created_at INTO v_cur, v_created FROM social_wiring.leads s
        WHERE s.id = (p_key->>'entity_id')::uuid AND s.org_id = p_org FOR UPDATE;
    IF NOT FOUND THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'not_found');
    END IF;
    IF p_event_id IS NOT NULL THEN
        SELECT * INTO v_prev FROM social_wiring.lead_funil_events WHERE id = p_event_id;
        IF FOUND THEN
            IF v_prev.org_id = p_org AND v_prev.entity_id = (p_key->>'entity_id')::uuid AND v_prev.event_type = 'created' THEN
                RETURN jsonb_build_object('status', 'replayed', 'event', to_jsonb(v_prev));
            END IF;
            RETURN jsonb_build_object('status', 'refused', 'code', 'idempotency_conflict');
        END IF;
    END IF;
    IF EXISTS (SELECT 1 FROM social_wiring.lead_funil_events e WHERE e.entity_id = (p_key->>'entity_id')::uuid) THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'history_exists');
    END IF;
    INSERT INTO social_wiring.lead_funil_events (id, org_id, entity_id, seq, from_state, to_state, event_type, data, actor_id, actor_kind, correlation_id, occurred_at)
        VALUES (COALESCE(p_event_id, gen_random_uuid()), p_org, (p_key->>'entity_id')::uuid, 1, NULL, v_cur, 'created', p_data, p_actor_id, p_actor_kind, p_correlation_id, COALESCE(p_occurred_at, now())) RETURNING * INTO v_ev;
    RETURN jsonb_build_object('status', 'ok', 'event', to_jsonb(v_ev));
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.lead_funil_record_created(UUID, JSONB, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.lead_funil_record_created(UUID, JSONB, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) TO service_role;

CREATE OR REPLACE FUNCTION social_wiring.lead_funil_transition(p_org UUID, p_key JSONB, p_from text, p_to text, p_event_type TEXT DEFAULT 'transitioned', p_data JSONB DEFAULT '{}'::jsonb, p_actor_id UUID DEFAULT NULL, p_actor_kind TEXT DEFAULT 'user', p_correlation_id UUID DEFAULT NULL, p_event_id UUID DEFAULT NULL, p_occurred_at TIMESTAMPTZ DEFAULT NULL) RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_cur     text;
    v_created TIMESTAMPTZ;
    v_seq     INTEGER;
    v_prev    social_wiring.lead_funil_events%ROWTYPE;
    v_ev      social_wiring.lead_funil_events%ROWTYPE;
BEGIN
    IF p_key IS NULL OR jsonb_typeof(p_key) <> 'object' OR (p_key->>'entity_id') IS NULL THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_key');
    END IF;
    p_data := COALESCE(p_data, '{}'::jsonb);
    IF jsonb_typeof(p_data) <> 'object' THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_data');
    END IF;
    IF p_actor_kind IS NULL OR p_actor_kind <> ALL (ARRAY['user', 'agent', 'system', 'integration']::text[]) THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_actor_kind');
    END IF;
    IF p_event_type IS NULL OR p_event_type !~ '^[a-z][a-z0-9_.]*$' THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_event_type');
    END IF;
    IF p_event_type IN ('created', 'imported_initial_state') THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'reserved_event_type');
    END IF;
    SELECT s.funil, s.created_at INTO v_cur, v_created FROM social_wiring.leads s
        WHERE s.id = (p_key->>'entity_id')::uuid AND s.org_id = p_org FOR UPDATE;
    IF NOT FOUND THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'not_found');
    END IF;
    IF p_event_id IS NOT NULL THEN
        SELECT * INTO v_prev FROM social_wiring.lead_funil_events WHERE id = p_event_id;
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
    SELECT COALESCE(max(e.seq), 0) INTO v_seq FROM social_wiring.lead_funil_events e WHERE e.entity_id = (p_key->>'entity_id')::uuid;
    IF v_seq = 0 THEN
        -- No history yet (an entity older than its log): its initial state becomes a synthetic seq 1 first.
        INSERT INTO social_wiring.lead_funil_events (id, org_id, entity_id, seq, from_state, to_state, event_type, data, actor_id, actor_kind, correlation_id, occurred_at)
        VALUES (gen_random_uuid(), p_org, (p_key->>'entity_id')::uuid, 1, NULL, v_cur, 'imported_initial_state', jsonb_build_object('synthetic', true, 'source', 'lazy_first_transition'), NULL, 'synthetic', p_correlation_id, COALESCE(v_created, now()));
        v_seq := 1;
    END IF;
    UPDATE social_wiring.leads s SET funil = p_to, updated_at = now() WHERE s.id = (p_key->>'entity_id')::uuid AND s.org_id = p_org;
    INSERT INTO social_wiring.lead_funil_events (id, org_id, entity_id, seq, from_state, to_state, event_type, data, actor_id, actor_kind, correlation_id, occurred_at)
        VALUES (COALESCE(p_event_id, gen_random_uuid()), p_org, (p_key->>'entity_id')::uuid, v_seq + 1, v_cur, p_to, p_event_type, p_data, p_actor_id, p_actor_kind, p_correlation_id, COALESCE(p_occurred_at, now())) RETURNING * INTO v_ev;
    RETURN jsonb_build_object('status', 'ok', 'event', to_jsonb(v_ev));
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.lead_funil_transition(UUID, JSONB, text, text, TEXT, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.lead_funil_transition(UUID, JSONB, text, text, TEXT, JSONB, UUID, TEXT, UUID, UUID, TIMESTAMPTZ) TO service_role;

CREATE OR REPLACE FUNCTION social_wiring.lead_funil_history(p_org UUID, p_key JSONB) RETURNS JSONB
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
        (SELECT jsonb_agg(to_jsonb(e) ORDER BY e.seq) FROM social_wiring.lead_funil_events e WHERE e.org_id = p_org AND e.entity_id = (p_key->>'entity_id')::uuid),
        '[]'::jsonb));
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.lead_funil_history(UUID, JSONB) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.lead_funil_history(UUID, JSONB) TO service_role;

CREATE OR REPLACE FUNCTION social_wiring.lead_funil_erase_subject(p_org UUID, p_subject JSONB, p_reason TEXT, p_actor_id UUID DEFAULT NULL) RETURNS JSONB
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
    PERFORM set_config('noctus_tl.erase_lead_funil', 'on', true);
    BEGIN
        DELETE FROM social_wiring.lead_funil_events e WHERE e.org_id = p_org AND (NOT (p_subject ? 'entity_id') OR e.entity_id = (p_subject->>'entity_id')::uuid);
        GET DIAGNOSTICS v_n = ROW_COUNT;
    EXCEPTION WHEN OTHERS THEN
        PERFORM set_config('noctus_tl.erase_lead_funil', 'off', true);
        RAISE;
    END;
    PERFORM set_config('noctus_tl.erase_lead_funil', 'off', true);
    INSERT INTO social_wiring.transition_log_erasures (org_id, aggregate, subject, events_deleted, reason, actor_id)
        VALUES (p_org, 'lead_funil', p_subject, v_n, p_reason, p_actor_id);
    RETURN jsonb_build_object('status', 'ok', 'deleted', v_n);
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.lead_funil_erase_subject(UUID, JSONB, TEXT, UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.lead_funil_erase_subject(UUID, JSONB, TEXT, UUID) TO service_role;

CREATE OR REPLACE FUNCTION social_wiring.lead_funil_backfill_initial_state(p_org UUID DEFAULT NULL) RETURNS INTEGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_n INTEGER;
BEGIN
    INSERT INTO social_wiring.lead_funil_events (org_id, entity_id, seq, from_state, to_state, event_type, data, actor_kind, occurred_at)
    SELECT s.org_id, s.id, 1, NULL, s.funil, 'imported_initial_state',
           jsonb_build_object('synthetic', true, 'source', 'transition_log_backfill'), 'synthetic', COALESCE(s.created_at, now())
      FROM social_wiring.leads s
     WHERE (p_org IS NULL OR s.org_id = p_org)
       AND NOT EXISTS (SELECT 1 FROM social_wiring.lead_funil_events e WHERE e.entity_id = s.id)
    ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS v_n = ROW_COUNT;
    RETURN v_n;
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.lead_funil_backfill_initial_state(UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.lead_funil_backfill_initial_state(UUID) TO service_role;
