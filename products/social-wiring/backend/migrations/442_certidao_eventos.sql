-- ============================================================================
-- Migration 442 · social_wiring: the permanent history of every certidão
-- ============================================================================
-- WHY
-- ---
-- Deleting a consulta is a soft-delete (161), but 30 days later the purge job removes the row, and with it whose
-- certidão it was. Nine consultas are gone that way or by the older hard delete, and nobody can say whose they
-- were. Owner, 2026-12-21: everything done on the platform must stay traceable.
--
-- SHAPE
--   certidao_eventos         append-only seed fact log (`app.modules.certidoes.historico.EVENTOS_LOG`). One row per
--                            event of a consulta or of one certidão, with a snapshot of name, document and type.
--                            No FK to the consulta ON PURPOSE: the history must outlive the row.
--   acao / acao_por / acao_em  on both tables: who cancelled, reprocessed or restored (the service-role client
--                            carries no user). Read only when `acao_em` changed in that same update.
--   certidao_*_registrar_evento  AFTER triggers: same transaction as the change, for every writer and the purge.
--   estado_inicial           one row per consulta and per certidão that already exists (idempotent).
--
-- The purge keeps deleting the row and the PDF after 30 days; only the history stays. LGPD erasure of the history:
-- `certidao_eventos_erase_subject`.
--
-- Apply BEFORE the image (the new code writes `acao*`). Additive, idempotent.
-- tier:org, service-role only.
-- ============================================================================

SET search_path = social_wiring, public;

ALTER TABLE social_wiring.certidao_consultas
    ADD COLUMN IF NOT EXISTS acao text,
    ADD COLUMN IF NOT EXISTS acao_por uuid,
    ADD COLUMN IF NOT EXISTS acao_em timestamptz;
ALTER TABLE social_wiring.certidao_resultados
    ADD COLUMN IF NOT EXISTS acao text,
    ADD COLUMN IF NOT EXISTS acao_por uuid,
    ADD COLUMN IF NOT EXISTS acao_em timestamptz;

-- fact-log-config: {"org_column":"org_id","probe_row":[["tipo_evento","'consulta_criada'"],["ator","'sistema'"]],"schema":"social_wiring","subject":[{"name":"consulta_id","type":"uuid"},{"name":"cliente_id","type":"uuid"},{"name":"documento","type":"text"}],"table":"certidao_eventos","tier":"org"}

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

CREATE TABLE IF NOT EXISTS social_wiring.certidao_eventos (
    id               uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id           uuid        NOT NULL,
    tipo_evento text NOT NULL CONSTRAINT certidao_eventos_tipo_evento_check CHECK (tipo_evento IN ('estado_inicial', 'consulta_criada', 'consulta_status_alterado', 'consulta_atualizada', 'consulta_excluida', 'consulta_restaurada', 'consulta_expurgada', 'certidao_criada', 'certidao_status_alterado', 'certidao_atualizada', 'certidao_cancelada', 'certidao_reprocessada', 'certidao_excluida', 'certidao_restaurada', 'certidao_expurgada')),
    consulta_id uuid NOT NULL,
    resultado_id uuid,
    nome text,
    documento text,
    cliente_id uuid,
    empresa_id uuid,
    atendimento_parte_id uuid,
    origem text,
    tipo_certidao text,
    status text,
    resultado text,
    por uuid,
    ator text NOT NULL CONSTRAINT certidao_eventos_ator_check CHECK (ator IN ('usuario', 'sistema')),
    dados jsonb NOT NULL DEFAULT '{}'::jsonb,
    ocorrido_em timestamptz NOT NULL DEFAULT now(),
    created_at       timestamptz NOT NULL DEFAULT now()
);
COMMENT ON TABLE social_wiring.certidao_eventos IS 'tier:org';
ALTER TABLE social_wiring.certidao_eventos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "certidao_eventos_select_own_org" ON social_wiring.certidao_eventos;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.certidao_eventos;
CREATE POLICY "service_role_bypass" ON social_wiring.certidao_eventos FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON social_wiring.certidao_eventos FROM PUBLIC, anon, authenticated;
REVOKE UPDATE, DELETE, TRUNCATE ON social_wiring.certidao_eventos FROM service_role;
GRANT SELECT, INSERT ON social_wiring.certidao_eventos TO service_role;

-- Immutability: UPDATE always refused, DELETE only under noctus_fact.erase_certidao_eventos (set by certidao_eventos_erase_subject alone).
-- guc-carveout-guard: rendered by noctusai_lib.domain.sql_templates.guc_carveout_guard_sql
CREATE OR REPLACE FUNCTION social_wiring.guard_certidao_eventos_append_only()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = social_wiring, public
AS $$
BEGIN
    IF TG_OP = 'DELETE' AND current_setting('noctus_fact.erase_certidao_eventos', true) = 'on' THEN
        RETURN OLD;
    END IF;
    RAISE EXCEPTION 'certidao_eventos is append-only' USING ERRCODE = 'TL001';
END;
$$;

REVOKE ALL ON FUNCTION social_wiring.guard_certidao_eventos_append_only() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.guard_certidao_eventos_append_only() TO service_role;

DROP TRIGGER IF EXISTS guard_certidao_eventos_append_only ON social_wiring.certidao_eventos;
CREATE TRIGGER guard_certidao_eventos_append_only
    BEFORE UPDATE OR DELETE ON social_wiring.certidao_eventos
    FOR EACH ROW EXECUTE FUNCTION social_wiring.guard_certidao_eventos_append_only();

CREATE OR REPLACE FUNCTION social_wiring.certidao_eventos_refuse_truncate() RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
BEGIN
    RAISE EXCEPTION 'certidao_eventos is append-only (TRUNCATE refused)' USING ERRCODE = 'TL001';
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.certidao_eventos_refuse_truncate() FROM PUBLIC, anon, authenticated;
DROP TRIGGER IF EXISTS certidao_eventos_no_truncate ON social_wiring.certidao_eventos;
CREATE TRIGGER certidao_eventos_no_truncate BEFORE TRUNCATE ON social_wiring.certidao_eventos
    FOR EACH STATEMENT EXECUTE FUNCTION social_wiring.certidao_eventos_refuse_truncate();

-- The ONE gated delete of `certidao_eventos` (LGPD erasure): the subject is any non-empty subset of ['consulta_id', 'cliente_id', 'documento'].
CREATE OR REPLACE FUNCTION social_wiring.certidao_eventos_erase_subject(p_org UUID, p_subject JSONB, p_reason TEXT, p_actor_id UUID DEFAULT NULL) RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_n INTEGER;
BEGIN
    IF p_org IS NULL OR p_subject IS NULL OR jsonb_typeof(p_subject) <> 'object' OR NOT (p_subject ?| ARRAY['consulta_id', 'cliente_id', 'documento']::text[])
       OR EXISTS (SELECT 1 FROM jsonb_each(p_subject) j WHERE j.key <> ALL (ARRAY['consulta_id', 'cliente_id', 'documento']::text[]) OR jsonb_typeof(j.value) = 'null') THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_key');
    END IF;
    IF p_reason IS NULL OR btrim(p_reason) = '' THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_reason');
    END IF;
    -- the flag is transaction-local and dropped again before anything else runs, error or not
    PERFORM set_config('noctus_fact.erase_certidao_eventos', 'on', true);
    BEGIN
        DELETE FROM social_wiring.certidao_eventos e WHERE e.org_id = p_org AND (NOT (p_subject ? 'consulta_id') OR e.consulta_id = (p_subject->>'consulta_id')::uuid) AND (NOT (p_subject ? 'cliente_id') OR e.cliente_id = (p_subject->>'cliente_id')::uuid) AND (NOT (p_subject ? 'documento') OR e.documento = (p_subject->>'documento')::text);
        GET DIAGNOSTICS v_n = ROW_COUNT;
    EXCEPTION WHEN OTHERS THEN
        PERFORM set_config('noctus_fact.erase_certidao_eventos', 'off', true);
        RAISE;
    END;
    PERFORM set_config('noctus_fact.erase_certidao_eventos', 'off', true);
    INSERT INTO social_wiring.transition_log_erasures (org_id, aggregate, subject, events_deleted, reason, actor_id)
        VALUES (p_org, 'certidao_eventos', p_subject, v_n, p_reason, p_actor_id);
    RETURN jsonb_build_object('status', 'ok', 'deleted', v_n);
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.certidao_eventos_erase_subject(UUID, JSONB, TEXT, UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.certidao_eventos_erase_subject(UUID, JSONB, TEXT, UUID) TO service_role;

CREATE INDEX IF NOT EXISTS idx_certidao_eventos_consulta
    ON social_wiring.certidao_eventos (org_id, consulta_id, ocorrido_em);
CREATE INDEX IF NOT EXISTS idx_certidao_eventos_documento
    ON social_wiring.certidao_eventos (org_id, documento, ocorrido_em);
CREATE INDEX IF NOT EXISTS idx_certidao_eventos_recentes
    ON social_wiring.certidao_eventos (org_id, ocorrido_em DESC);

-- ─── The changed values of `p_campos`, as {campo: {de, para}} ─────────────

CREATE OR REPLACE FUNCTION social_wiring.certidao_eventos_diff(p_old jsonb, p_new jsonb, p_campos text[])
RETURNS jsonb
LANGUAGE sql IMMUTABLE
SET search_path = pg_catalog, pg_temp
AS $fn$
    SELECT COALESCE(jsonb_object_agg(c, jsonb_build_object('de', p_old -> c, 'para', p_new -> c)), '{}'::jsonb)
      FROM unnest(p_campos) AS c
     WHERE (p_old -> c) IS DISTINCT FROM (p_new -> c);
$fn$;
REVOKE ALL ON FUNCTION social_wiring.certidao_eventos_diff(jsonb, jsonb, text[]) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.certidao_eventos_diff(jsonb, jsonb, text[]) TO service_role;

-- ─── Consulta ────────────────────────────────────────────────────────────

CREATE OR REPLACE FUNCTION social_wiring.certidao_consultas_registrar_evento() RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_row   social_wiring.certidao_consultas;
    v_tipo  text;
    v_por   uuid;
    v_dados jsonb := '{}'::jsonb;
BEGIN
    IF TG_OP = 'INSERT' THEN
        v_row := NEW; v_tipo := 'consulta_criada'; v_por := NEW.created_by;
        v_dados := jsonb_build_object('total_certidoes', NEW.total_certidoes);
    ELSIF TG_OP = 'DELETE' THEN
        v_row := OLD; v_tipo := 'consulta_expurgada';
        v_dados := jsonb_build_object('criada_em', OLD.created_at, 'criada_por', OLD.created_by,
                                      'excluida_em', OLD.excluida_em, 'excluida_por', OLD.excluida_por);
    ELSE
        v_row := NEW;
        v_dados := social_wiring.certidao_eventos_diff(to_jsonb(OLD), to_jsonb(NEW), ARRAY[
            'status', 'nome', 'documento', 'tipo_documento', 'cliente_id', 'empresa_id', 'atendimento_parte_id',
            'situacao_cadastral', 'excluida_em']);
        IF v_dados = '{}'::jsonb THEN
            RETURN NULL;
        END IF;
        IF NEW.acao_em IS DISTINCT FROM OLD.acao_em THEN
            v_por := NEW.acao_por;
        END IF;
        IF OLD.excluida_em IS NULL AND NEW.excluida_em IS NOT NULL THEN
            v_tipo := 'consulta_excluida'; v_por := NEW.excluida_por;
        ELSIF OLD.excluida_em IS NOT NULL AND NEW.excluida_em IS NULL THEN
            v_tipo := 'consulta_restaurada';
        ELSIF v_dados ? 'status' THEN
            v_tipo := 'consulta_status_alterado';
        ELSE
            v_tipo := 'consulta_atualizada';
        END IF;
    END IF;

    INSERT INTO social_wiring.certidao_eventos
        (org_id, tipo_evento, consulta_id, nome, documento, cliente_id, empresa_id, atendimento_parte_id, origem,
         status, por, ator, dados)
    VALUES (v_row.org_id, v_tipo, v_row.id, v_row.nome, v_row.documento, v_row.cliente_id, v_row.empresa_id,
            v_row.atendimento_parte_id, v_row.origem, v_row.status, v_por,
            CASE WHEN v_por IS NULL THEN 'sistema' ELSE 'usuario' END, v_dados);
    RETURN NULL;
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.certidao_consultas_registrar_evento() FROM PUBLIC, anon, authenticated;

DROP TRIGGER IF EXISTS certidao_consultas_registrar_evento ON social_wiring.certidao_consultas;
CREATE TRIGGER certidao_consultas_registrar_evento
    AFTER INSERT OR UPDATE OR DELETE ON social_wiring.certidao_consultas
    FOR EACH ROW EXECUTE FUNCTION social_wiring.certidao_consultas_registrar_evento();

-- ─── One certidão of the consulta ────────────────────────────────────────

CREATE OR REPLACE FUNCTION social_wiring.certidao_resultados_registrar_evento() RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_row   social_wiring.certidao_resultados;
    v_dona  social_wiring.certidao_consultas;
    v_tipo  text;
    v_por   uuid;
    v_dados jsonb := '{}'::jsonb;
BEGIN
    v_row := CASE WHEN TG_OP = 'DELETE' THEN OLD ELSE NEW END;
    -- NULL when the consulta itself is being deleted (cascade): its own event carries the snapshot.
    SELECT * INTO v_dona FROM social_wiring.certidao_consultas c WHERE c.id = v_row.consulta_id;

    IF TG_OP = 'INSERT' THEN
        v_tipo := 'certidao_criada'; v_por := v_dona.created_by;
    ELSIF TG_OP = 'DELETE' THEN
        v_tipo := 'certidao_expurgada';
        v_dados := jsonb_build_object('arquivo_nome', OLD.arquivo_nome, 'numero', OLD.numero,
                                      'emitida_em', OLD.emitida_em, 'validade_ate', OLD.validade_ate,
                                      'excluida_em', OLD.excluida_em, 'excluida_por', OLD.excluida_por);
    ELSE
        v_dados := social_wiring.certidao_eventos_diff(to_jsonb(OLD), to_jsonb(NEW), ARRAY[
            'status', 'resultado', 'numero', 'emitida_em', 'validade_ate', 'arquivo_nome', 'arquivo_url',
            'erro_mensagem', 'pedido_numero', 'confirmado_por', 'confirmado_em', 'excluida_em']);
        IF v_dados = '{}'::jsonb THEN
            RETURN NULL;
        END IF;
        IF NEW.confirmado_em IS DISTINCT FROM OLD.confirmado_em THEN
            v_por := NEW.confirmado_por;
        END IF;
        IF OLD.excluida_em IS NULL AND NEW.excluida_em IS NOT NULL THEN
            v_tipo := 'certidao_excluida'; v_por := NEW.excluida_por;
        ELSIF NEW.acao_em IS DISTINCT FROM OLD.acao_em THEN
            v_por := NEW.acao_por;
            v_tipo := CASE NEW.acao WHEN 'cancelar' THEN 'certidao_cancelada'
                                    WHEN 'reprocessar' THEN 'certidao_reprocessada'
                                    WHEN 'restaurar' THEN 'certidao_restaurada' END;
        ELSIF OLD.excluida_em IS NOT NULL AND NEW.excluida_em IS NULL THEN
            v_tipo := 'certidao_restaurada';
        END IF;
        v_tipo := COALESCE(v_tipo, CASE WHEN v_dados ? 'status' THEN 'certidao_status_alterado'
                                        ELSE 'certidao_atualizada' END);
    END IF;

    INSERT INTO social_wiring.certidao_eventos
        (org_id, tipo_evento, consulta_id, resultado_id, nome, documento, cliente_id, empresa_id,
         atendimento_parte_id, origem, tipo_certidao, status, resultado, por, ator, dados)
    VALUES (v_row.org_id, v_tipo, v_row.consulta_id, v_row.id, v_dona.nome, v_dona.documento, v_dona.cliente_id,
            v_dona.empresa_id, v_dona.atendimento_parte_id, v_dona.origem, v_row.tipo, v_row.status, v_row.resultado,
            v_por, CASE WHEN v_por IS NULL THEN 'sistema' ELSE 'usuario' END, v_dados);
    RETURN NULL;
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.certidao_resultados_registrar_evento() FROM PUBLIC, anon, authenticated;

DROP TRIGGER IF EXISTS certidao_resultados_registrar_evento ON social_wiring.certidao_resultados;
CREATE TRIGGER certidao_resultados_registrar_evento
    AFTER INSERT OR UPDATE OR DELETE ON social_wiring.certidao_resultados
    FOR EACH ROW EXECUTE FUNCTION social_wiring.certidao_resultados_registrar_evento();

-- ─── What already exists enters the history once ─────────────────────────
-- `ator` = 'sistema' and `importado`: this is a snapshot of today's state, not a record of the original action.

INSERT INTO social_wiring.certidao_eventos
    (org_id, tipo_evento, consulta_id, nome, documento, cliente_id, empresa_id, atendimento_parte_id, origem, status,
     ator, dados)
SELECT c.org_id, 'estado_inicial', c.id, c.nome, c.documento, c.cliente_id, c.empresa_id, c.atendimento_parte_id,
       c.origem, c.status, 'sistema',
       jsonb_build_object('importado', true, 'criada_em', c.created_at, 'criada_por', c.created_by,
                          'excluida_em', c.excluida_em, 'excluida_por', c.excluida_por)
  FROM social_wiring.certidao_consultas c
 WHERE NOT EXISTS (SELECT 1 FROM social_wiring.certidao_eventos e
                    WHERE e.org_id = c.org_id AND e.consulta_id = c.id AND e.resultado_id IS NULL);

INSERT INTO social_wiring.certidao_eventos
    (org_id, tipo_evento, consulta_id, resultado_id, nome, documento, cliente_id, empresa_id, atendimento_parte_id,
     origem, tipo_certidao, status, resultado, ator, dados)
SELECT r.org_id, 'estado_inicial', r.consulta_id, r.id, c.nome, c.documento, c.cliente_id, c.empresa_id,
       c.atendimento_parte_id, c.origem, r.tipo, r.status, r.resultado, 'sistema',
       jsonb_build_object('importado', true, 'criada_em', r.created_at, 'arquivo_nome', r.arquivo_nome,
                          'emitida_em', r.emitida_em, 'excluida_em', r.excluida_em, 'excluida_por', r.excluida_por)
  FROM social_wiring.certidao_resultados r
  JOIN social_wiring.certidao_consultas c ON c.id = r.consulta_id
 WHERE NOT EXISTS (SELECT 1 FROM social_wiring.certidao_eventos e
                    WHERE e.org_id = r.org_id AND e.consulta_id = r.consulta_id AND e.resultado_id = r.id);
