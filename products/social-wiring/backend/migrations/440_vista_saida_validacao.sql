-- 440 — social-wiring -> Vista: validate our side before anything is sent.
--
-- Owner 2026-12-21: Laís and Senseys already create the records in Vista, so nothing is sent yet. This adds what the validation needs: the
-- door a lead came through, since when the switch is in its present state, the broker a client we create should get, and an append-only log
-- of what was really found in Vista (after a delivery, and by the daily read-only comparison).
-- Additive. It turns nothing on: `modo` is never written here except as 'desligada' for an org that had no row.

SET search_path = social_wiring, public;

ALTER TABLE social_wiring.vista_saida_config ADD COLUMN IF NOT EXISTS modo_desde timestamptz;
ALTER TABLE social_wiring.vista_saida_config ADD COLUMN IF NOT EXISTS corretor_padrao_vista text;
ALTER TABLE social_wiring.vista_saida_config ADD COLUMN IF NOT EXISTS corretor_existente text NOT NULL DEFAULT 'manter';
ALTER TABLE social_wiring.vista_saida_config DROP CONSTRAINT IF EXISTS vista_saida_config_corretor_existente;
ALTER TABLE social_wiring.vista_saida_config ADD CONSTRAINT vista_saida_config_corretor_existente CHECK (corretor_existente IN ('manter'));
COMMENT ON COLUMN social_wiring.vista_saida_config.corretor_padrao_vista IS 'Vista code of the broker put on a client WE create there; NULL = none';
COMMENT ON COLUMN social_wiring.vista_saida_config.corretor_existente IS 'What to do with the brokers of a client Vista already had. Only manter (keep) until the owner decides otherwise';

-- The default broker chosen by the owner (Vista code 16), for the org that has that broker. An org without it gets nothing.
INSERT INTO social_wiring.vista_saida_config (org_id, corretor_padrao_vista)
SELECT DISTINCT org_id, '16' FROM social_wiring.lead_corretores WHERE vista_codigo = '16'
ON CONFLICT (org_id) DO UPDATE SET corretor_padrao_vista = COALESCE(social_wiring.vista_saida_config.corretor_padrao_vista, EXCLUDED.corretor_padrao_vista);

ALTER TABLE social_wiring.vista_saida_mudancas ADD COLUMN IF NOT EXISTS porta text;
ALTER TABLE social_wiring.vista_saida_mudancas ADD COLUMN IF NOT EXISTS reaberta_em timestamptz;
ALTER TABLE social_wiring.vista_saida_mudancas DROP CONSTRAINT IF EXISTS vista_saida_mudancas_porta;
ALTER TABLE social_wiring.vista_saida_mudancas ADD CONSTRAINT vista_saida_mudancas_porta CHECK (porta IS NULL OR porta IN ('digitado', 'venda', 'meta', 'julia'));
ALTER TABLE social_wiring.vista_saida_mudancas DROP CONSTRAINT IF EXISTS vista_saida_mudancas_resultado_check;
ALTER TABLE social_wiring.vista_saida_mudancas ADD CONSTRAINT vista_saida_mudancas_resultado_check CHECK (resultado IS NULL OR resultado IN ('enfileirada', 'simulada', 'sem_mudanca', 'veio_do_vista', 'origem_desconhecida', 'campo_vazio', 'valor_nao_enviavel', 'sem_vinculo', 'sem_canal', 'canal_alimenta_vista', 'sem_nome', 'sem_contato', 'registro_removido', 'envio_mudou', 'sem_telefone', 'nasceu_no_vista'));

-- fact-log-config: {"org_column":"org_id","probe_row":[["momento","'entrega'"],["resultado","'criado'"]],"schema":"social_wiring","subject":[{"name":"cliente_id","type":"uuid"},{"name":"lead_id","type":"uuid"}],"table":"vista_saida_verificacoes","tier":"org"}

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

CREATE TABLE IF NOT EXISTS social_wiring.vista_saida_verificacoes (
    id               uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id           uuid        NOT NULL,
    momento text NOT NULL CHECK (momento IN ('entrega', 'comparacao', 'decisao')),
    resultado text NOT NULL CHECK (resultado IN ('criado', 'ja_existia', 'falhou', 'duvidoso', 'encontrado', 'nao_encontrado', 'mesma_pessoa', 'outra_pessoa')),
    corretor text CHECK (corretor IS NULL OR corretor IN ('confirmado', 'nao_confirmado', 'mantido', 'sem_padrao')),
    motivo text,
    cliente_id uuid,
    lead_id uuid,
    mensagem_id uuid,
    ator_id uuid,
    vista_codigo text,
    origem_vista text CHECK (origem_vista IS NULL OR origem_vista IN ('nosso', 'senseys', 'lais', 'outro', 'sem_rotulo')),
    veiculo_vista text,
    corretores_vista text[] NOT NULL DEFAULT '{}',
    imovel_nosso text,
    imovel_vista text,
    chegou_em timestamptz,
    vista_em timestamptz,
    vista_data date,
    minutos_diferenca integer,
    rota_prevista text,
    campos_previstos text[] NOT NULL DEFAULT '{}',
    corretor_previsto text,
    ocorrido_em timestamptz NOT NULL DEFAULT now(),
    created_at       timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT vista_saida_verificacoes_alvo CHECK (momento <> 'comparacao' OR lead_id IS NOT NULL),
    CONSTRAINT vista_saida_verificacoes_motivo CHECK (motivo IS NULL OR motivo ~ '^[a-z_]{1,60}$')
);
COMMENT ON TABLE social_wiring.vista_saida_verificacoes IS 'tier:org';
ALTER TABLE social_wiring.vista_saida_verificacoes ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "vista_saida_verificacoes_select_own_org" ON social_wiring.vista_saida_verificacoes;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.vista_saida_verificacoes;
CREATE POLICY "service_role_bypass" ON social_wiring.vista_saida_verificacoes FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON social_wiring.vista_saida_verificacoes FROM PUBLIC, anon, authenticated;
REVOKE UPDATE, DELETE, TRUNCATE ON social_wiring.vista_saida_verificacoes FROM service_role;
GRANT SELECT, INSERT ON social_wiring.vista_saida_verificacoes TO service_role;

-- Immutability: UPDATE always refused, DELETE only under noctus_fact.erase_vista_saida_verificacoes (set by vista_saida_verificacoes_erase_subject alone).
-- guc-carveout-guard: rendered by noctusai_lib.domain.sql_templates.guc_carveout_guard_sql
CREATE OR REPLACE FUNCTION social_wiring.guard_vista_saida_verificacoes_append_only()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = social_wiring, public
AS $$
BEGIN
    IF TG_OP = 'DELETE' AND current_setting('noctus_fact.erase_vista_saida_verificacoes', true) = 'on' THEN
        RETURN OLD;
    END IF;
    RAISE EXCEPTION 'vista_saida_verificacoes is append-only' USING ERRCODE = 'TL001';
END;
$$;

REVOKE ALL ON FUNCTION social_wiring.guard_vista_saida_verificacoes_append_only() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.guard_vista_saida_verificacoes_append_only() TO service_role;

DROP TRIGGER IF EXISTS guard_vista_saida_verificacoes_append_only ON social_wiring.vista_saida_verificacoes;
CREATE TRIGGER guard_vista_saida_verificacoes_append_only
    BEFORE UPDATE OR DELETE ON social_wiring.vista_saida_verificacoes
    FOR EACH ROW EXECUTE FUNCTION social_wiring.guard_vista_saida_verificacoes_append_only();

CREATE OR REPLACE FUNCTION social_wiring.vista_saida_verificacoes_refuse_truncate() RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
BEGIN
    RAISE EXCEPTION 'vista_saida_verificacoes is append-only (TRUNCATE refused)' USING ERRCODE = 'TL001';
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.vista_saida_verificacoes_refuse_truncate() FROM PUBLIC, anon, authenticated;
DROP TRIGGER IF EXISTS vista_saida_verificacoes_no_truncate ON social_wiring.vista_saida_verificacoes;
CREATE TRIGGER vista_saida_verificacoes_no_truncate BEFORE TRUNCATE ON social_wiring.vista_saida_verificacoes
    FOR EACH STATEMENT EXECUTE FUNCTION social_wiring.vista_saida_verificacoes_refuse_truncate();

-- The ONE gated delete of `vista_saida_verificacoes` (LGPD erasure): the subject is any non-empty subset of ['cliente_id', 'lead_id'].
CREATE OR REPLACE FUNCTION social_wiring.vista_saida_verificacoes_erase_subject(p_org UUID, p_subject JSONB, p_reason TEXT, p_actor_id UUID DEFAULT NULL) RETURNS JSONB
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
    PERFORM set_config('noctus_fact.erase_vista_saida_verificacoes', 'on', true);
    BEGIN
        DELETE FROM social_wiring.vista_saida_verificacoes e WHERE e.org_id = p_org AND (NOT (p_subject ? 'cliente_id') OR e.cliente_id = (p_subject->>'cliente_id')::uuid) AND (NOT (p_subject ? 'lead_id') OR e.lead_id = (p_subject->>'lead_id')::uuid);
        GET DIAGNOSTICS v_n = ROW_COUNT;
    EXCEPTION WHEN OTHERS THEN
        PERFORM set_config('noctus_fact.erase_vista_saida_verificacoes', 'off', true);
        RAISE;
    END;
    PERFORM set_config('noctus_fact.erase_vista_saida_verificacoes', 'off', true);
    INSERT INTO social_wiring.transition_log_erasures (org_id, aggregate, subject, events_deleted, reason, actor_id)
        VALUES (p_org, 'vista_saida_verificacoes', p_subject, v_n, p_reason, p_actor_id);
    RETURN jsonb_build_object('status', 'ok', 'deleted', v_n);
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.vista_saida_verificacoes_erase_subject(UUID, JSONB, TEXT, UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.vista_saida_verificacoes_erase_subject(UUID, JSONB, TEXT, UUID) TO service_role;

CREATE INDEX IF NOT EXISTS idx_vista_saida_verificacoes_org ON social_wiring.vista_saida_verificacoes (org_id, momento, ocorrido_em DESC);
CREATE INDEX IF NOT EXISTS idx_vista_saida_verificacoes_mensagem ON social_wiring.vista_saida_verificacoes (mensagem_id) WHERE mensagem_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_vista_saida_verificacoes_lead ON social_wiring.vista_saida_verificacoes (org_id, lead_id);
