-- 429 — social-wiring -> Vista (`app/modules/vista_saida`): the per-org switch, the captured client/lead changes, the fact log.
--
-- Owner goal (2026-12-14): social-wiring is where data lives and keeps Vista up to date. The queue itself is migration 428 (outbox organ).
-- Additive: a table, a trigger that does nothing until an org turns the sending on, and an append-only log. No existing row changes.
-- The switch here governs PEOPLE only; `vista_divergencias_config.vista_escrita_ativa` keeps governing the imóvel writes, untouched.

SET search_path = social_wiring, public;

CREATE TABLE IF NOT EXISTS social_wiring.vista_saida_config (
    org_id      uuid        PRIMARY KEY,
    modo        text        NOT NULL DEFAULT 'desligada' CONSTRAINT vista_saida_config_modo CHECK (modo IN ('desligada', 'simulacao', 'ligada')),
    updated_by  uuid,
    created_at  timestamptz NOT NULL DEFAULT now(),
    updated_at  timestamptz NOT NULL DEFAULT now()
);
COMMENT ON TABLE social_wiring.vista_saida_config IS 'tier:org';
ALTER TABLE social_wiring.vista_saida_config ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.vista_saida_config;
CREATE POLICY "service_role_bypass" ON social_wiring.vista_saida_config FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON social_wiring.vista_saida_config FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.vista_saida_config TO service_role;

CREATE TABLE IF NOT EXISTS social_wiring.vista_saida_mudancas (
    id             uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id         uuid        NOT NULL,
    tipo           text        NOT NULL CHECK (tipo IN ('cliente', 'lead')),
    cliente_id     uuid        REFERENCES social_wiring.clientes(id) ON DELETE CASCADE,
    lead_id        uuid,
    -- the switch as it was when the change happened: turning it later never turns a simulated change into a real one
    modo           text        NOT NULL CHECK (modo IN ('simulacao', 'ligada')),
    campos         text[]      NOT NULL DEFAULT '{}',
    -- the values before the change (what we last knew), needed to notice that Vista moved meanwhile. Erased when processed.
    antes          jsonb       NOT NULL DEFAULT '{}'::jsonb,
    automatico     boolean     NOT NULL DEFAULT false,
    created_at     timestamptz NOT NULL DEFAULT now(),
    processada_em  timestamptz,
    resultado      text        CHECK (resultado IS NULL OR resultado IN ('enfileirada', 'simulada', 'sem_mudanca', 'veio_do_vista', 'origem_desconhecida', 'campo_vazio', 'valor_nao_enviavel', 'sem_vinculo', 'sem_canal', 'canal_alimenta_vista', 'sem_nome', 'sem_contato', 'registro_removido', 'envio_mudou')),
    detalhe        jsonb       NOT NULL DEFAULT '{}'::jsonb,
    CONSTRAINT vista_saida_mudancas_alvo CHECK ((tipo = 'cliente' AND cliente_id IS NOT NULL) OR (tipo = 'lead' AND lead_id IS NOT NULL)),
    CONSTRAINT vista_saida_mudancas_fechada CHECK ((processada_em IS NULL) = (resultado IS NULL) AND (processada_em IS NULL OR antes = '{}'::jsonb))
);
COMMENT ON TABLE social_wiring.vista_saida_mudancas IS 'tier:org';
CREATE UNIQUE INDEX IF NOT EXISTS uq_vista_saida_mudancas_lead ON social_wiring.vista_saida_mudancas (org_id, lead_id) WHERE tipo = 'lead';
CREATE INDEX IF NOT EXISTS idx_vista_saida_mudancas_abertas ON social_wiring.vista_saida_mudancas (created_at) WHERE processada_em IS NULL;
CREATE INDEX IF NOT EXISTS idx_vista_saida_mudancas_org ON social_wiring.vista_saida_mudancas (org_id, processada_em DESC);
CREATE INDEX IF NOT EXISTS idx_vista_saida_mudancas_cliente ON social_wiring.vista_saida_mudancas (cliente_id);
ALTER TABLE social_wiring.vista_saida_mudancas ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.vista_saida_mudancas;
CREATE POLICY "service_role_bypass" ON social_wiring.vista_saida_mudancas FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON social_wiring.vista_saida_mudancas FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.vista_saida_mudancas TO service_role;

-- The producer of client changes. In the table, so every screen, the assistant and the document reading are covered by construction and the
-- capture commits or rolls back with the change. Columns = `CAMPOS_EXPORTAVEIS` (identity and financial data are not in it).
CREATE OR REPLACE FUNCTION social_wiring.vista_saida_capturar_cliente() RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_modo   text;
    v_old    jsonb := to_jsonb(OLD);
    v_new    jsonb := to_jsonb(NEW);
    v_campos text[];
    v_antes  jsonb;
BEGIN
    SELECT c.modo INTO v_modo FROM social_wiring.vista_saida_config c WHERE c.org_id = NEW.org_id AND c.modo <> 'desligada';
    IF v_modo IS NULL OR NOT EXISTS (
        SELECT 1 FROM social_wiring.vista_cliente_links l WHERE l.org_id = NEW.org_id AND l.cliente_id = NEW.id) THEN
        RETURN NULL;
    END IF;
    SELECT array_agg(col ORDER BY col), jsonb_object_agg(col, v_old -> col) INTO v_campos, v_antes
      FROM unnest(ARRAY['nome_completo', 'celular', 'email', 'data_nascimento', 'estado_civil', 'profissao', 'endereco_logradouro', 'endereco_numero', 'endereco_complemento', 'endereco_bairro', 'endereco_cidade', 'endereco_uf', 'endereco_cep']::text[]) AS col
     WHERE (v_old -> col) IS DISTINCT FROM (v_new -> col);
    IF v_campos IS NOT NULL THEN
        INSERT INTO social_wiring.vista_saida_mudancas (org_id, tipo, cliente_id, modo, campos, antes, automatico)
        VALUES (NEW.org_id, 'cliente', NEW.id, v_modo, v_campos, v_antes, NEW.updated_at IS NOT DISTINCT FROM OLD.updated_at);
    END IF;
    RETURN NULL;
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.vista_saida_capturar_cliente() FROM PUBLIC, anon, authenticated;
DROP TRIGGER IF EXISTS trg_vista_saida_capturar_cliente ON social_wiring.clientes;
CREATE TRIGGER trg_vista_saida_capturar_cliente
    AFTER UPDATE ON social_wiring.clientes
    FOR EACH ROW
    WHEN (
        OLD.nome_completo IS DISTINCT FROM NEW.nome_completo
        OR OLD.celular IS DISTINCT FROM NEW.celular
        OR OLD.email IS DISTINCT FROM NEW.email
        OR OLD.data_nascimento IS DISTINCT FROM NEW.data_nascimento
        OR OLD.estado_civil IS DISTINCT FROM NEW.estado_civil
        OR OLD.profissao IS DISTINCT FROM NEW.profissao
        OR OLD.endereco_logradouro IS DISTINCT FROM NEW.endereco_logradouro
        OR OLD.endereco_numero IS DISTINCT FROM NEW.endereco_numero
        OR OLD.endereco_complemento IS DISTINCT FROM NEW.endereco_complemento
        OR OLD.endereco_bairro IS DISTINCT FROM NEW.endereco_bairro
        OR OLD.endereco_cidade IS DISTINCT FROM NEW.endereco_cidade
        OR OLD.endereco_uf IS DISTINCT FROM NEW.endereco_uf
        OR OLD.endereco_cep IS DISTINCT FROM NEW.endereco_cep
    )
    EXECUTE FUNCTION social_wiring.vista_saida_capturar_cliente();

-- fact-log-config: {"org_column":"org_id","probe_row":[["tipo","'modo_alterado'"]],"schema":"social_wiring","subject":[{"name":"cliente_id","type":"uuid"},{"name":"lead_id","type":"uuid"}],"table":"vista_saida_eventos","tier":"org"}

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

CREATE TABLE IF NOT EXISTS social_wiring.vista_saida_eventos (
    id               uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id           uuid        NOT NULL,
    tipo text NOT NULL CHECK (tipo IN ('modo_alterado', 'divergencia_aberta', 'divergencia_decidida', 'reenvio_pedido', 'vinculo_criado', 'vinculo_em_conflito')),
    cliente_id uuid,
    lead_id uuid,
    mensagem_id uuid,
    ator_id uuid,
    modo_de text CHECK (modo_de IS NULL OR modo_de IN ('desligada', 'simulacao', 'ligada')),
    modo_para text CHECK (modo_para IS NULL OR modo_para IN ('desligada', 'simulacao', 'ligada')),
    escolha text CHECK (escolha IS NULL OR escolha IN ('enviar_nosso', 'manter_vista')),
    campos text[] NOT NULL DEFAULT '{}',
    ocorrido_em timestamptz NOT NULL DEFAULT now(),
    created_at       timestamptz NOT NULL DEFAULT now()
);
COMMENT ON TABLE social_wiring.vista_saida_eventos IS 'tier:org';
ALTER TABLE social_wiring.vista_saida_eventos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "vista_saida_eventos_select_own_org" ON social_wiring.vista_saida_eventos;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.vista_saida_eventos;
CREATE POLICY "service_role_bypass" ON social_wiring.vista_saida_eventos FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON social_wiring.vista_saida_eventos FROM PUBLIC, anon, authenticated;
REVOKE UPDATE, DELETE, TRUNCATE ON social_wiring.vista_saida_eventos FROM service_role;
GRANT SELECT, INSERT ON social_wiring.vista_saida_eventos TO service_role;

-- Immutability: UPDATE always refused, DELETE only under noctus_fact.erase_vista_saida_eventos (set by vista_saida_eventos_erase_subject alone).
-- guc-carveout-guard: rendered by noctusai_lib.domain.sql_templates.guc_carveout_guard_sql
CREATE OR REPLACE FUNCTION social_wiring.guard_vista_saida_eventos_append_only()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = social_wiring, public
AS $$
BEGIN
    IF TG_OP = 'DELETE' AND current_setting('noctus_fact.erase_vista_saida_eventos', true) = 'on' THEN
        RETURN OLD;
    END IF;
    RAISE EXCEPTION 'vista_saida_eventos is append-only' USING ERRCODE = 'TL001';
END;
$$;

REVOKE ALL ON FUNCTION social_wiring.guard_vista_saida_eventos_append_only() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.guard_vista_saida_eventos_append_only() TO service_role;

DROP TRIGGER IF EXISTS guard_vista_saida_eventos_append_only ON social_wiring.vista_saida_eventos;
CREATE TRIGGER guard_vista_saida_eventos_append_only
    BEFORE UPDATE OR DELETE ON social_wiring.vista_saida_eventos
    FOR EACH ROW EXECUTE FUNCTION social_wiring.guard_vista_saida_eventos_append_only();

CREATE OR REPLACE FUNCTION social_wiring.vista_saida_eventos_refuse_truncate() RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
BEGIN
    RAISE EXCEPTION 'vista_saida_eventos is append-only (TRUNCATE refused)' USING ERRCODE = 'TL001';
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.vista_saida_eventos_refuse_truncate() FROM PUBLIC, anon, authenticated;
DROP TRIGGER IF EXISTS vista_saida_eventos_no_truncate ON social_wiring.vista_saida_eventos;
CREATE TRIGGER vista_saida_eventos_no_truncate BEFORE TRUNCATE ON social_wiring.vista_saida_eventos
    FOR EACH STATEMENT EXECUTE FUNCTION social_wiring.vista_saida_eventos_refuse_truncate();

-- The ONE gated delete of `vista_saida_eventos` (LGPD erasure): the subject is any non-empty subset of ['cliente_id', 'lead_id'].
CREATE OR REPLACE FUNCTION social_wiring.vista_saida_eventos_erase_subject(p_org UUID, p_subject JSONB, p_reason TEXT, p_actor_id UUID DEFAULT NULL) RETURNS JSONB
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
    PERFORM set_config('noctus_fact.erase_vista_saida_eventos', 'on', true);
    BEGIN
        DELETE FROM social_wiring.vista_saida_eventos e WHERE e.org_id = p_org AND (NOT (p_subject ? 'cliente_id') OR e.cliente_id = (p_subject->>'cliente_id')::uuid) AND (NOT (p_subject ? 'lead_id') OR e.lead_id = (p_subject->>'lead_id')::uuid);
        GET DIAGNOSTICS v_n = ROW_COUNT;
    EXCEPTION WHEN OTHERS THEN
        PERFORM set_config('noctus_fact.erase_vista_saida_eventos', 'off', true);
        RAISE;
    END;
    PERFORM set_config('noctus_fact.erase_vista_saida_eventos', 'off', true);
    INSERT INTO social_wiring.transition_log_erasures (org_id, aggregate, subject, events_deleted, reason, actor_id)
        VALUES (p_org, 'vista_saida_eventos', p_subject, v_n, p_reason, p_actor_id);
    RETURN jsonb_build_object('status', 'ok', 'deleted', v_n);
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.vista_saida_eventos_erase_subject(UUID, JSONB, TEXT, UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.vista_saida_eventos_erase_subject(UUID, JSONB, TEXT, UUID) TO service_role;
