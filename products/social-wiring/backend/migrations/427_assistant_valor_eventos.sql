-- ============================================================================
-- Migration 427 · social_wiring: assistant_valor_eventos -- the Assistant's VALUE METRIC as recorded facts
-- ============================================================================
-- Owner decision 2026-12-11: "managed operation" (and later results-based pricing) is sold on these numbers, so they must exist as dated rows,
-- not be reconstructed from state: (1) lead_qualificado, (2) visita_confirmada, (3) primeira_resposta (time to first reply), the visit's
-- OUTCOME -- (4) visita_realizada / (5) visita_nao_realizada (a visit that actually happened, or did not and why) -- and the PROPOSTA lifecycle
-- the conversion funnel counts per proposta -- (6) proposta_criada / (7) proposta_aceita / (8) proposta_recusada. A closed deal (contract signed
-- + sinal paid) and its distrato are NOT recorded here: they are card_hub's deal-lifecycle events, read through one function of the service.
-- ATTRIBUTION is per stage and stamped at write time (owner 2026-12-11): each row names whoever owned THAT step -- the lead's corretor for lead
-- stages, the visit's responsible for visit stages, the proposta's corretores/author for proposta stages (`atribuicao` says which source).
-- Column meanings: app/services/assistant_valor_service.py (module docstring + VALOR_COLUMNS) and
-- project-history/plans/modelo-de-negocio/metrica-de-valor-assistant.md.
--
-- SHAPE: a seed APPEND-ONLY FACT LOG (`noctusai_lib.domain.fact_log`), rendered below from `assistant_valor_service.VALOR_LOG` +
-- `VALOR_COLUMNS` / `VALOR_CONSTRAINTS` (never hand-edit the render: change the config and render a new migration). It is NOT a transition
-- log: there is no state row these facts explain -- the facts are the record and the metric is computed from them. The render gives the
-- table, RLS + service-role-only grants (SELECT/INSERT), UPDATE/DELETE/TRUNCATE refused for everyone (service_role included), and the ONE
-- gated LGPD erasure `assistant_valor_eventos_erase_subject(org, {contato_id|lead_id}, reason)`, logged to `transition_log_erasures`.
-- One append-only table, tier:org. Events carry ids, enums and instants -- never message text, names or phones (no PII).
-- FORWARD-ONLY, IDEMPOTENT, backward-compatible with the previous image (only NEW objects). No backfill (owner: do not backfill prod).
-- measurable: this table IS the append-only fact log of the metric; `chave` makes every write idempotent (a replayed turn writes the row once).
-- NOC-REMEDIATE[valor-eventos-same-transaction]: the proposta / visit facts are written by the service right AFTER the owning module's state
-- write (a second PostgREST call), not in the same transaction; destination: per-entity transition logs over atendimento_propostas.status,
-- visitas.status and julia_visitas.status that carry these facts in their events (follow-up option C). -- 2026-12-12

-- fact-log-config: {"org_column":"org_id","probe_row":[["tipo","'lead_qualificado'"],["gatilho","'lead_pronto'"],["atribuicao","'lead'"],["ocorrido_em","now()"],["chave","'noc-probe-' || gen_random_uuid()::text"]],"schema":"social_wiring","subject":[{"name":"contato_id","type":"uuid"},{"name":"lead_id","type":"uuid"}],"table":"assistant_valor_eventos","tier":"org"}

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

CREATE TABLE IF NOT EXISTS social_wiring.assistant_valor_eventos (
    id               uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id           uuid        NOT NULL,
    tipo text NOT NULL CHECK (tipo IN ('lead_qualificado', 'visita_confirmada', 'primeira_resposta', 'visita_realizada', 'visita_nao_realizada', 'proposta_criada', 'proposta_aceita', 'proposta_recusada')),
    contato_id uuid,
    lead_id uuid,
    gatilho text CHECK (gatilho IS NULL OR gatilho IN ('estagio_minimo', 'lead_pronto')),
    estagio text,
    por text CHECK (por IS NULL OR por IN ('agente', 'humano')),
    interacao_id uuid,
    visita_id uuid,
    nao_realizada_motivo text CHECK (nao_realizada_motivo IS NULL OR nao_realizada_motivo IN ('cliente_nao_compareceu', 'cliente_desistiu', 'imovel_indisponivel', 'outro')),
    agendada_para timestamptz,
    inicio_em timestamptz,
    ocorrido_em timestamptz NOT NULL,
    segundos_corridos integer CHECK (segundos_corridos IS NULL OR segundos_corridos >= 0),
    segundos_uteis integer CHECK (segundos_uteis IS NULL OR segundos_uteis >= 0),
    atribuicao text NOT NULL CHECK (atribuicao IN ('lead', 'visita_julia', 'visita_crm', 'proposta')),
    origem_id uuid,
    corretor_ids uuid[] NOT NULL DEFAULT '{}',
    responsavel_user_id uuid,
    imovel_codigo text,
    proposta_id uuid,
    atendimento_id uuid,
    chave text NOT NULL,
    created_at       timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT assistant_valor_eventos_forma CHECK ((tipo = 'primeira_resposta' AND contato_id IS NOT NULL AND por IS NOT NULL AND inicio_em IS NOT NULL AND segundos_corridos IS NOT NULL AND gatilho IS NULL AND nao_realizada_motivo IS NULL) OR (tipo = 'lead_qualificado' AND contato_id IS NOT NULL AND gatilho IS NOT NULL AND por IS NULL AND nao_realizada_motivo IS NULL) OR (tipo = 'visita_confirmada' AND contato_id IS NOT NULL AND visita_id IS NOT NULL AND por IS NULL AND gatilho IS NULL AND nao_realizada_motivo IS NULL) OR (tipo = 'visita_realizada' AND visita_id IS NOT NULL AND atendimento_id IS NOT NULL AND por IS NULL AND gatilho IS NULL AND nao_realizada_motivo IS NULL) OR (tipo = 'visita_nao_realizada' AND visita_id IS NOT NULL AND atendimento_id IS NOT NULL AND por IS NULL AND gatilho IS NULL AND nao_realizada_motivo IS NOT NULL) OR (tipo IN ('proposta_criada', 'proposta_aceita', 'proposta_recusada') AND proposta_id IS NOT NULL AND atendimento_id IS NOT NULL AND por IS NULL AND gatilho IS NULL AND nao_realizada_motivo IS NULL))
);
COMMENT ON TABLE social_wiring.assistant_valor_eventos IS 'tier:org';
ALTER TABLE social_wiring.assistant_valor_eventos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "assistant_valor_eventos_select_own_org" ON social_wiring.assistant_valor_eventos;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.assistant_valor_eventos;
CREATE POLICY "service_role_bypass" ON social_wiring.assistant_valor_eventos FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON social_wiring.assistant_valor_eventos FROM PUBLIC, anon, authenticated;
REVOKE UPDATE, DELETE, TRUNCATE ON social_wiring.assistant_valor_eventos FROM service_role;
GRANT SELECT, INSERT ON social_wiring.assistant_valor_eventos TO service_role;

-- Immutability: UPDATE always refused, DELETE only under noctus_fact.erase_assistant_valor_eventos (set by assistant_valor_eventos_erase_subject alone).
-- guc-carveout-guard: rendered by noctusai_lib.domain.sql_templates.guc_carveout_guard_sql
CREATE OR REPLACE FUNCTION social_wiring.guard_assistant_valor_eventos_append_only()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = social_wiring, public
AS $$
BEGIN
    IF TG_OP = 'DELETE' AND current_setting('noctus_fact.erase_assistant_valor_eventos', true) = 'on' THEN
        RETURN OLD;
    END IF;
    RAISE EXCEPTION 'assistant_valor_eventos is append-only' USING ERRCODE = 'TL001';
END;
$$;

REVOKE ALL ON FUNCTION social_wiring.guard_assistant_valor_eventos_append_only() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.guard_assistant_valor_eventos_append_only() TO service_role;

DROP TRIGGER IF EXISTS guard_assistant_valor_eventos_append_only ON social_wiring.assistant_valor_eventos;
CREATE TRIGGER guard_assistant_valor_eventos_append_only
    BEFORE UPDATE OR DELETE ON social_wiring.assistant_valor_eventos
    FOR EACH ROW EXECUTE FUNCTION social_wiring.guard_assistant_valor_eventos_append_only();

CREATE OR REPLACE FUNCTION social_wiring.assistant_valor_eventos_refuse_truncate() RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
BEGIN
    RAISE EXCEPTION 'assistant_valor_eventos is append-only (TRUNCATE refused)' USING ERRCODE = 'TL001';
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.assistant_valor_eventos_refuse_truncate() FROM PUBLIC, anon, authenticated;
DROP TRIGGER IF EXISTS assistant_valor_eventos_no_truncate ON social_wiring.assistant_valor_eventos;
CREATE TRIGGER assistant_valor_eventos_no_truncate BEFORE TRUNCATE ON social_wiring.assistant_valor_eventos
    FOR EACH STATEMENT EXECUTE FUNCTION social_wiring.assistant_valor_eventos_refuse_truncate();

-- The ONE gated delete of `assistant_valor_eventos` (LGPD erasure): the subject is any non-empty subset of ['contato_id', 'lead_id'].
CREATE OR REPLACE FUNCTION social_wiring.assistant_valor_eventos_erase_subject(p_org UUID, p_subject JSONB, p_reason TEXT, p_actor_id UUID DEFAULT NULL) RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_n INTEGER;
BEGIN
    IF p_org IS NULL OR p_subject IS NULL OR jsonb_typeof(p_subject) <> 'object' OR NOT (p_subject ?| ARRAY['contato_id', 'lead_id']::text[])
       OR EXISTS (SELECT 1 FROM jsonb_each(p_subject) j WHERE j.key <> ALL (ARRAY['contato_id', 'lead_id']::text[]) OR jsonb_typeof(j.value) = 'null') THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_key');
    END IF;
    IF p_reason IS NULL OR btrim(p_reason) = '' THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_reason');
    END IF;
    -- the flag is transaction-local and dropped again before anything else runs, error or not
    PERFORM set_config('noctus_fact.erase_assistant_valor_eventos', 'on', true);
    BEGIN
        DELETE FROM social_wiring.assistant_valor_eventos e WHERE e.org_id = p_org AND (NOT (p_subject ? 'contato_id') OR e.contato_id = (p_subject->>'contato_id')::uuid) AND (NOT (p_subject ? 'lead_id') OR e.lead_id = (p_subject->>'lead_id')::uuid);
        GET DIAGNOSTICS v_n = ROW_COUNT;
    EXCEPTION WHEN OTHERS THEN
        PERFORM set_config('noctus_fact.erase_assistant_valor_eventos', 'off', true);
        RAISE;
    END;
    PERFORM set_config('noctus_fact.erase_assistant_valor_eventos', 'off', true);
    INSERT INTO social_wiring.transition_log_erasures (org_id, aggregate, subject, events_deleted, reason, actor_id)
        VALUES (p_org, 'assistant_valor_eventos', p_subject, v_n, p_reason, p_actor_id);
    RETURN jsonb_build_object('status', 'ok', 'deleted', v_n);
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.assistant_valor_eventos_erase_subject(UUID, JSONB, TEXT, UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.assistant_valor_eventos_erase_subject(UUID, JSONB, TEXT, UUID) TO service_role;

-- The product's indexes (the render owns the table, its guards and its erasure; reads are the funnel's).
CREATE UNIQUE INDEX IF NOT EXISTS uq_assistant_valor_eventos_chave ON social_wiring.assistant_valor_eventos (org_id, chave);
CREATE INDEX IF NOT EXISTS idx_assistant_valor_eventos_org_tipo_em ON social_wiring.assistant_valor_eventos (org_id, tipo, ocorrido_em DESC);
CREATE INDEX IF NOT EXISTS idx_assistant_valor_eventos_lead ON social_wiring.assistant_valor_eventos (org_id, lead_id) WHERE lead_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_assistant_valor_eventos_proposta ON social_wiring.assistant_valor_eventos (org_id, proposta_id) WHERE proposta_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_assistant_valor_eventos_contato ON social_wiring.assistant_valor_eventos (contato_id);
