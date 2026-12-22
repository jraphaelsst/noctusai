-- ============================================================================
-- Migration 443 · social_wiring: what was deleted stays on record
-- ============================================================================
-- WHY
-- ---
-- Deleting a cliente removed the person and, by cascade, every atendimento, contract, document, note and access
-- log hanging from them, with nothing left to say what had been there. The same for a lead, a company, a swap
-- asset and a property's papers. Owner, 2026-12-21: everything done on the platform must stay traceable.
--
-- SHAPE
--   registros_excluidos   append-only seed fact log (`app.modules.historico_exclusoes.EXCLUSOES_LOG`). One row per
--                         deleted row: its table, id, the whole row, and the cliente / atendimento / lead / empresa
--                         it belonged to. No FK to anything ON PURPOSE: it must outlive what it describes.
--   registrar_exclusao    AFTER DELETE trigger on every table of `TABELAS` that exists, same transaction as the
--                         delete; a cascade fires it on each child row.
--   history FKs dropped   `empresa_eventos` (RESTRICT: a company or person with a sócio event could not be deleted)
--                         and `permuta_qualificacao_eventos` (CASCADE: deleting a swap asset erased its history).
--
-- Who deleted is in public.audit_logs (same request). Not covered on purpose: tables purged for LGPD / retention.
-- LGPD erasure of a kept row: `registros_excluidos_erase_subject`.
--
-- Independent of the image. Additive, idempotent. tier:org, service-role only.
-- ============================================================================

-- fact-log-config: {"org_column":"org_id","probe_row":[["dados","'{}'::jsonb"]],"schema":"social_wiring","subject":[{"name":"cliente_id","type":"uuid"},{"name":"tabela","type":"text"},{"name":"registro_id","type":"uuid"},{"name":"lead_id","type":"uuid"},{"name":"empresa_id","type":"uuid"}],"table":"registros_excluidos","tier":"org"}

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

CREATE TABLE IF NOT EXISTS social_wiring.registros_excluidos (
    id               uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id           uuid        NOT NULL,
    tabela text NOT NULL,
    registro_id uuid,
    cliente_id uuid,
    atendimento_id uuid,
    lead_id uuid,
    empresa_id uuid,
    dados jsonb NOT NULL,
    excluido_em timestamptz NOT NULL DEFAULT now(),
    created_at       timestamptz NOT NULL DEFAULT now()
);
COMMENT ON TABLE social_wiring.registros_excluidos IS 'tier:org';
ALTER TABLE social_wiring.registros_excluidos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "registros_excluidos_select_own_org" ON social_wiring.registros_excluidos;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.registros_excluidos;
CREATE POLICY "service_role_bypass" ON social_wiring.registros_excluidos FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON social_wiring.registros_excluidos FROM PUBLIC, anon, authenticated;
REVOKE UPDATE, DELETE, TRUNCATE ON social_wiring.registros_excluidos FROM service_role;
GRANT SELECT, INSERT ON social_wiring.registros_excluidos TO service_role;

-- Immutability: UPDATE always refused, DELETE only under noctus_fact.erase_registros_excluidos (set by registros_excluidos_erase_subject alone).
-- guc-carveout-guard: rendered by noctusai_lib.domain.sql_templates.guc_carveout_guard_sql
CREATE OR REPLACE FUNCTION social_wiring.guard_registros_excluidos_append_only()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = social_wiring, public
AS $$
BEGIN
    IF TG_OP = 'DELETE' AND current_setting('noctus_fact.erase_registros_excluidos', true) = 'on' THEN
        RETURN OLD;
    END IF;
    RAISE EXCEPTION 'registros_excluidos is append-only' USING ERRCODE = 'TL001';
END;
$$;

REVOKE ALL ON FUNCTION social_wiring.guard_registros_excluidos_append_only() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.guard_registros_excluidos_append_only() TO service_role;

DROP TRIGGER IF EXISTS guard_registros_excluidos_append_only ON social_wiring.registros_excluidos;
CREATE TRIGGER guard_registros_excluidos_append_only
    BEFORE UPDATE OR DELETE ON social_wiring.registros_excluidos
    FOR EACH ROW EXECUTE FUNCTION social_wiring.guard_registros_excluidos_append_only();

CREATE OR REPLACE FUNCTION social_wiring.registros_excluidos_refuse_truncate() RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
BEGIN
    RAISE EXCEPTION 'registros_excluidos is append-only (TRUNCATE refused)' USING ERRCODE = 'TL001';
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.registros_excluidos_refuse_truncate() FROM PUBLIC, anon, authenticated;
DROP TRIGGER IF EXISTS registros_excluidos_no_truncate ON social_wiring.registros_excluidos;
CREATE TRIGGER registros_excluidos_no_truncate BEFORE TRUNCATE ON social_wiring.registros_excluidos
    FOR EACH STATEMENT EXECUTE FUNCTION social_wiring.registros_excluidos_refuse_truncate();

-- The ONE gated delete of `registros_excluidos` (LGPD erasure): the subject is any non-empty subset of ['cliente_id', 'tabela', 'registro_id', 'lead_id', 'empresa_id'].
CREATE OR REPLACE FUNCTION social_wiring.registros_excluidos_erase_subject(p_org UUID, p_subject JSONB, p_reason TEXT, p_actor_id UUID DEFAULT NULL) RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_n INTEGER;
BEGIN
    IF p_org IS NULL OR p_subject IS NULL OR jsonb_typeof(p_subject) <> 'object' OR NOT (p_subject ?| ARRAY['cliente_id', 'tabela', 'registro_id', 'lead_id', 'empresa_id']::text[])
       OR EXISTS (SELECT 1 FROM jsonb_each(p_subject) j WHERE j.key <> ALL (ARRAY['cliente_id', 'tabela', 'registro_id', 'lead_id', 'empresa_id']::text[]) OR jsonb_typeof(j.value) = 'null') THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_key');
    END IF;
    IF p_reason IS NULL OR btrim(p_reason) = '' THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_reason');
    END IF;
    -- the flag is transaction-local and dropped again before anything else runs, error or not
    PERFORM set_config('noctus_fact.erase_registros_excluidos', 'on', true);
    BEGIN
        DELETE FROM social_wiring.registros_excluidos e WHERE e.org_id = p_org AND (NOT (p_subject ? 'cliente_id') OR e.cliente_id = (p_subject->>'cliente_id')::uuid) AND (NOT (p_subject ? 'tabela') OR e.tabela = (p_subject->>'tabela')::text) AND (NOT (p_subject ? 'registro_id') OR e.registro_id = (p_subject->>'registro_id')::uuid) AND (NOT (p_subject ? 'lead_id') OR e.lead_id = (p_subject->>'lead_id')::uuid) AND (NOT (p_subject ? 'empresa_id') OR e.empresa_id = (p_subject->>'empresa_id')::uuid);
        GET DIAGNOSTICS v_n = ROW_COUNT;
    EXCEPTION WHEN OTHERS THEN
        PERFORM set_config('noctus_fact.erase_registros_excluidos', 'off', true);
        RAISE;
    END;
    PERFORM set_config('noctus_fact.erase_registros_excluidos', 'off', true);
    INSERT INTO social_wiring.transition_log_erasures (org_id, aggregate, subject, events_deleted, reason, actor_id)
        VALUES (p_org, 'registros_excluidos', p_subject, v_n, p_reason, p_actor_id);
    RETURN jsonb_build_object('status', 'ok', 'deleted', v_n);
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.registros_excluidos_erase_subject(UUID, JSONB, TEXT, UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.registros_excluidos_erase_subject(UUID, JSONB, TEXT, UUID) TO service_role;

CREATE INDEX IF NOT EXISTS idx_registros_excluidos_cliente
    ON social_wiring.registros_excluidos (org_id, cliente_id, excluido_em) WHERE cliente_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_registros_excluidos_registro
    ON social_wiring.registros_excluidos (org_id, tabela, registro_id);
CREATE INDEX IF NOT EXISTS idx_registros_excluidos_recentes
    ON social_wiring.registros_excluidos (org_id, excluido_em DESC);

-- ─── The trigger: the deleted row, whole, in the same transaction ─────────

CREATE OR REPLACE FUNCTION social_wiring.registrar_exclusao() RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    j jsonb := to_jsonb(OLD);
BEGIN
    INSERT INTO social_wiring.registros_excluidos
        (org_id, tabela, registro_id, cliente_id, atendimento_id, lead_id, empresa_id, dados)
    VALUES (
        (j->>'org_id')::uuid,
        TG_TABLE_NAME,
        (j->>'id')::uuid,
        CASE TG_TABLE_NAME WHEN 'clientes' THEN (j->>'id')::uuid ELSE (j->>'cliente_id')::uuid END,
        CASE TG_TABLE_NAME WHEN 'atendimentos' THEN (j->>'id')::uuid ELSE (j->>'atendimento_id')::uuid END,
        CASE TG_TABLE_NAME WHEN 'leads' THEN (j->>'id')::uuid ELSE (j->>'lead_id')::uuid END,
        CASE TG_TABLE_NAME WHEN 'empresas' THEN (j->>'id')::uuid ELSE (j->>'empresa_id')::uuid END,
        j
    );
    RETURN OLD;
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.registrar_exclusao() FROM PUBLIC, anon, authenticated;

DO $do$
DECLARE
    t text;
BEGIN
    FOREACH t IN ARRAY ARRAY[
        'clientes',
        'cliente_campo_conflitos',
        'cliente_checklist_extras',
        'cliente_checklists',
        'cliente_checklist_itens',
        'cliente_documento_checklist',
        'cliente_documentos',
        'cliente_documento_acessos',
        'cliente_empresa_participacoes',
        'cliente_imovel_interesses',
        'cliente_lembretes',
        'cliente_membros',
        'cliente_notas',
        'cliente_tag_links',
        'cliente_touches',
        'cliente_origens_excluidas',
        'certidao_matriz_linhas_customizadas',
        'extracao_leitura_resultados',
        'imovel_proprietarios',
        'proprietario_cadastro',
        'vista_cliente_avisos',
        'vista_cliente_links',
        'vista_saida_mudancas',
        'leads',
        'lead_corretor_divergencias',
        'lead_imovel_intakes',
        'atendimentos',
        'atendimento_agendamentos',
        'atendimento_campo_conflitos',
        'atendimento_partes',
        'atendimento_imoveis',
        'atendimento_documentos',
        'atendimento_documento_acessos',
        'atendimento_favorecidos',
        'atendimento_intermediarios',
        'atendimento_financiamento',
        'atendimento_negociacao',
        'atendimento_negociacao_termos',
        'atendimento_negociacao_parcelas',
        'atendimento_parcela_favorecidos',
        'atendimento_parcela_permuta_ativos',
        'atendimento_propostas',
        'atendimento_contratos',
        'atendimento_contrato_versoes',
        'atendimento_contrato_versao_acessos',
        'atendimento_contrato_matricula_atos',
        'atendimento_contrato_aditivos',
        'atendimento_contrato_aditivo_parcelas',
        'atendimento_contrato_aditivo_versoes',
        'atendimento_contrato_aditivo_versao_acessos',
        'contrato_testemunhas',
        'processos_venda',
        'roteiros',
        'visitas',
        'empresas',
        'empresa_campo_conflitos',
        'empresa_documentos',
        'empresa_documento_acessos',
        'permuta_ativos',
        'permuta_interesses',
        'permuta_matches',
        'permuta_qualificacoes',
        'imovel_notas',
        'imovel_documentos',
        'imovel_documento_acessos',
        'imovel_certidoes_manuais',
        'julia_proprietarios_contatos',
        'contacts'
    ]::text[] LOOP
        IF to_regclass('social_wiring.' || t) IS NULL THEN
            RAISE NOTICE 'registrar_exclusao: social_wiring.% does not exist, skipped', t;
            CONTINUE;
        END IF;
        EXECUTE format('DROP TRIGGER IF EXISTS registrar_exclusao ON social_wiring.%I', t);
        EXECUTE format(
            'CREATE TRIGGER registrar_exclusao AFTER DELETE ON social_wiring.%I '
            'FOR EACH ROW EXECUTE FUNCTION social_wiring.registrar_exclusao()', t);
    END LOOP;
END;
$do$;

-- ─── Histories must outlive their subject ─────────────────────────────────

ALTER TABLE IF EXISTS social_wiring.empresa_eventos DROP CONSTRAINT IF EXISTS empresa_eventos_empresa_id_fkey;
ALTER TABLE IF EXISTS social_wiring.empresa_eventos DROP CONSTRAINT IF EXISTS empresa_eventos_cliente_id_fkey;
ALTER TABLE IF EXISTS social_wiring.permuta_qualificacao_eventos DROP CONSTRAINT IF EXISTS permuta_qualificacao_eventos_qualificacao_id_fkey;

-- A sócio event still names a company and a person that exist WHEN it is written (what the dropped keys checked);
-- deleting them later no longer touches the history.
CREATE OR REPLACE FUNCTION social_wiring.empresa_eventos_sujeito_existe() RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM social_wiring.empresas e WHERE e.id = NEW.empresa_id) THEN
        RAISE EXCEPTION 'empresa_eventos_sujeito_existe: company % does not exist', NEW.empresa_id
            USING ERRCODE = 'foreign_key_violation';
    END IF;
    IF NEW.cliente_id IS NOT NULL
       AND NOT EXISTS (SELECT 1 FROM social_wiring.clientes c WHERE c.id = NEW.cliente_id) THEN
        RAISE EXCEPTION 'empresa_eventos_sujeito_existe: person % does not exist', NEW.cliente_id
            USING ERRCODE = 'foreign_key_violation';
    END IF;
    RETURN NEW;
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.empresa_eventos_sujeito_existe() FROM PUBLIC, anon, authenticated;
DO $do$
BEGIN
    IF to_regclass('social_wiring.empresa_eventos') IS NOT NULL THEN
        DROP TRIGGER IF EXISTS empresa_eventos_sujeito_existe ON social_wiring.empresa_eventos;
        CREATE TRIGGER empresa_eventos_sujeito_existe BEFORE INSERT ON social_wiring.empresa_eventos
            FOR EACH ROW EXECUTE FUNCTION social_wiring.empresa_eventos_sujeito_existe();
    END IF;
END;
$do$;
