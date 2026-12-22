-- 444 — social-wiring: clients who RETURN to the agency become leads too (owner 2026-12-22). READ-ONLY on Vista.
--
-- `app/modules/leads/services/vista_leads_leitura.py`. A client registered long ago keeps the old `DataCadastro`; the new contact is a
-- "Novo atendimento" entry in the client's history. Each (client, entry date) is ONE more lead of the same person and ONE fact:
--   vista_leads_eventos.tipo   gains 'retorno_lido' (one per org + Vista code + entry date; 'cliente_lido' stays one per org + code).
--   vista_leads_eventos_retorno  a return fact names the client, its date and what became of it.
-- Measures: returning clients per channel, how many returns carry no channel, the share of leads that are returns.
-- The table is re-rendered from the seed (no-op where 441 already ran) and the tipo CHECK is swapped in place.
-- Access: tier org, service-role only (unchanged). Safe order: apply BEFORE the image (additive, idempotent; old code never writes the new tipo).

-- fact-log-config: {"org_column":"org_id","probe_row":[["tipo","'rodada'"]],"schema":"social_wiring","subject":[{"name":"cliente_id","type":"uuid"},{"name":"lead_id","type":"uuid"}],"table":"vista_leads_eventos","tier":"org"}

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

CREATE TABLE IF NOT EXISTS social_wiring.vista_leads_eventos (
    id               uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id           uuid        NOT NULL,
    tipo text NOT NULL CHECK (tipo IN ('cliente_lido', 'rodada', 'config_alterada', 'retorno_lido')),
    vista_codigo text,
    vista_data date,
    resultado text CHECK (resultado IS NULL OR resultado IN ('importado', 'senseys_ja_aqui', 'senseys_perdido', 'criado_por_nos', 'teste', 'so_proprietario', 'excluido_aqui')),
    lead_id uuid,
    cliente_id uuid,
    veiculo text,
    fonte text,
    contato_invalido boolean NOT NULL DEFAULT false,
    ambiguo boolean NOT NULL DEFAULT false,
    ativa boolean,
    desde date,
    ator_id uuid,
    resumo jsonb NOT NULL DEFAULT '{}'::jsonb,
    ocorrido_em timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT vista_leads_eventos_lido CHECK (tipo <> 'cliente_lido' OR (vista_codigo IS NOT NULL AND resultado IS NOT NULL)),
    CONSTRAINT vista_leads_eventos_retorno CHECK (tipo <> 'retorno_lido' OR (vista_codigo IS NOT NULL AND vista_data IS NOT NULL AND resultado IS NOT NULL)),
    created_at       timestamptz NOT NULL DEFAULT now()
);
COMMENT ON TABLE social_wiring.vista_leads_eventos IS 'tier:org';
ALTER TABLE social_wiring.vista_leads_eventos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "vista_leads_eventos_select_own_org" ON social_wiring.vista_leads_eventos;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.vista_leads_eventos;
CREATE POLICY "service_role_bypass" ON social_wiring.vista_leads_eventos FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON social_wiring.vista_leads_eventos FROM PUBLIC, anon, authenticated;
REVOKE UPDATE, DELETE, TRUNCATE ON social_wiring.vista_leads_eventos FROM service_role;
GRANT SELECT, INSERT ON social_wiring.vista_leads_eventos TO service_role;

-- Immutability: UPDATE always refused, DELETE only under noctus_fact.erase_vista_leads_eventos (set by vista_leads_eventos_erase_subject alone).
-- guc-carveout-guard: rendered by noctusai_lib.domain.sql_templates.guc_carveout_guard_sql
CREATE OR REPLACE FUNCTION social_wiring.guard_vista_leads_eventos_append_only()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = social_wiring, public
AS $$
BEGIN
    IF TG_OP = 'DELETE' AND current_setting('noctus_fact.erase_vista_leads_eventos', true) = 'on' THEN
        RETURN OLD;
    END IF;
    RAISE EXCEPTION 'vista_leads_eventos is append-only' USING ERRCODE = 'TL001';
END;
$$;

REVOKE ALL ON FUNCTION social_wiring.guard_vista_leads_eventos_append_only() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.guard_vista_leads_eventos_append_only() TO service_role;

DROP TRIGGER IF EXISTS guard_vista_leads_eventos_append_only ON social_wiring.vista_leads_eventos;
CREATE TRIGGER guard_vista_leads_eventos_append_only
    BEFORE UPDATE OR DELETE ON social_wiring.vista_leads_eventos
    FOR EACH ROW EXECUTE FUNCTION social_wiring.guard_vista_leads_eventos_append_only();

CREATE OR REPLACE FUNCTION social_wiring.vista_leads_eventos_refuse_truncate() RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
BEGIN
    RAISE EXCEPTION 'vista_leads_eventos is append-only (TRUNCATE refused)' USING ERRCODE = 'TL001';
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.vista_leads_eventos_refuse_truncate() FROM PUBLIC, anon, authenticated;
DROP TRIGGER IF EXISTS vista_leads_eventos_no_truncate ON social_wiring.vista_leads_eventos;
CREATE TRIGGER vista_leads_eventos_no_truncate BEFORE TRUNCATE ON social_wiring.vista_leads_eventos
    FOR EACH STATEMENT EXECUTE FUNCTION social_wiring.vista_leads_eventos_refuse_truncate();

-- The ONE gated delete of `vista_leads_eventos` (LGPD erasure): the subject is any non-empty subset of ['cliente_id', 'lead_id'].
CREATE OR REPLACE FUNCTION social_wiring.vista_leads_eventos_erase_subject(p_org UUID, p_subject JSONB, p_reason TEXT, p_actor_id UUID DEFAULT NULL) RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_n INTEGER;
BEGIN
    IF p_org IS NULL OR p_subject IS NULL OR jsonb_typeof(p_subject) <> 'object' OR NOT (p_subject ?| ARRAY['cliente_id', 'lead_id']::text[])
       OR EXISTS (SELECT 1 FROM jsonb_each(p_subject) j WHERE j.key <> ALL (ARRAY['cliente_id', 'lead_id']::text[]) OR jsonb_typeof(j.value) = 'null') THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_key');
    END IF;
    IF p_reason IS NULL OR btrim(p_reason) = '' THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_reason');
    END IF;
    -- the flag is transaction-local and dropped again before anything else runs, error or not
    PERFORM set_config('noctus_fact.erase_vista_leads_eventos', 'on', true);
    BEGIN
        DELETE FROM social_wiring.vista_leads_eventos e WHERE e.org_id = p_org AND (NOT (p_subject ? 'cliente_id') OR e.cliente_id = (p_subject->>'cliente_id')::uuid) AND (NOT (p_subject ? 'lead_id') OR e.lead_id = (p_subject->>'lead_id')::uuid);
        GET DIAGNOSTICS v_n = ROW_COUNT;
    EXCEPTION WHEN OTHERS THEN
        PERFORM set_config('noctus_fact.erase_vista_leads_eventos', 'off', true);
        RAISE;
    END;
    PERFORM set_config('noctus_fact.erase_vista_leads_eventos', 'off', true);
    INSERT INTO social_wiring.transition_log_erasures (org_id, aggregate, subject, events_deleted, reason, actor_id)
        VALUES (p_org, 'vista_leads_eventos', p_subject, v_n, p_reason, p_actor_id);
    RETURN jsonb_build_object('status', 'ok', 'deleted', v_n);
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.vista_leads_eventos_erase_subject(UUID, JSONB, TEXT, UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.vista_leads_eventos_erase_subject(UUID, JSONB, TEXT, UUID) TO service_role;

-- the existing table: widen the tipo list, add the return shape, one fact per (client, date)
ALTER TABLE social_wiring.vista_leads_eventos DROP CONSTRAINT IF EXISTS vista_leads_eventos_tipo_check;
ALTER TABLE social_wiring.vista_leads_eventos
    ADD CONSTRAINT vista_leads_eventos_tipo_check CHECK (tipo IN ('cliente_lido', 'rodada', 'config_alterada', 'retorno_lido'));
ALTER TABLE social_wiring.vista_leads_eventos DROP CONSTRAINT IF EXISTS vista_leads_eventos_retorno;
ALTER TABLE social_wiring.vista_leads_eventos ADD CONSTRAINT vista_leads_eventos_retorno
    CHECK (tipo <> 'retorno_lido' OR (vista_codigo IS NOT NULL AND vista_data IS NOT NULL AND resultado IS NOT NULL));
CREATE UNIQUE INDEX IF NOT EXISTS uq_vista_leads_retorno_lido ON social_wiring.vista_leads_eventos (org_id, vista_codigo, vista_data)
    WHERE tipo = 'retorno_lido';
