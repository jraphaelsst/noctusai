-- ============================================================================
-- Migration 435 · social_wiring: every document lives in its OWNER BOX
-- ============================================================================
-- WHY
-- ---
-- Owner rule (2026-12-16): personal documents belong to the PERSON and every negotiation of that person reads the
-- same file; property documents belong to the IMÓVEL; only what exists because of ONE deal stays on the deal. The
-- catalog is code (`card_hub/proveniencia/fontes.py::CAIXA_DO_TIPO`); this migration gives the person box the
-- tipos the deal's financing tab used to hold, and records every store and every move as an event.
--
-- SHAPE
--   cliente_documento_tipos  + the 7 person tipos the financing tab held (certidao_casamento already exists).
--                            retencao_dias NULL ON PURPOSE: on the deal their clock ran from the deal's CLOSE
--                            (Lei 9.613/98 art. 10 III); an upload-anchored clock on the person could expire a file
--                            before 5 years after a later deal closes. No automatic expiry until a person-level
--                            policy exists (LGPD-WARNINGS.md entry of 2026-12-16).
--   cliente_documentos       + atendimento_origem_id (the deal a file came from: provenance, never the owner)
--                            + documento_origem_id   (the legacy atendimento_documentos row it was moved from;
--                                                     UNIQUE: one person row per legacy row = the move is idempotent)
--                            + origem_entrada 'movido' (the CHECK of 220 widened).
--   atendimento_documentos   + movido_para_documento_id, movido_em: a moved row is also soft-deleted
--                            (`delete_motivo='movido_para_pessoa'`) so every legacy reader stops listing it; never
--                            a hard delete, and the storage object is shared (the person row points at the same path).
--   documento_caixa_eventos  append-only, one row per stored or moved document: which box, which tipo, which
--                            subject. Telemetry of what lands where + the move's event (EOA).
--   imovel_documentos        + documento_origem_id / origem_tabela (the deal or person row it was moved from;
--                            UNIQUE: one imóvel row per legacy row) + atendimento_origem_id (provenance).
--   cliente_documentos /     + movido_para_imovel_documento_id, (cliente:) movido_em: an imóvel-tipo row stored on
--   atendimento_documentos     the person or the deal moves to the IMÓVEL box (owner 2026-12-18: "os documentos
--                              relativos ao imóvel também vão para o imóvel").
--   documento_caixa_lotes    append-only telemetry of the move tool's CONFIRMED runs (scope + counts). No gate.
--   documento_mover_para_pessoa(...) / documento_mover_para_imovel(...)  ONE transaction each: insert the box row
--                            (or link an existing duplicate), mark the legacy row moved, append the event.
--                            Idempotent.
--
-- Safe order: apply BEFORE the image (additive; the previous image never reads the new columns/tables; the widened
-- CHECK only adds a value). Idempotent. tier:org, service-role only.
-- ============================================================================

SET search_path = social_wiring, public;

-- ─── 1. The person box takes the person tipos of the financing tab ────────

INSERT INTO social_wiring.cliente_documento_tipos
    (tipo_documento, categoria_lgpd, retencao_dias, identidade, ativo, descricao)
VALUES
    ('escritura_pacto',             'identidade', NULL, false, true, 'Escritura do pacto antenupcial'),
    ('registro_pacto',              'identidade', NULL, false, true, 'Registro do pacto antenupcial'),
    ('comprovante_residencia',      'financeiro', NULL, false, true, 'Comprovante de residência (financiamento)'),
    ('imposto_renda_com_recibo',    'financeiro', NULL, false, true, 'Imposto de renda com recibo de entrega'),
    ('carteira_trabalho',           'financeiro', NULL, false, true, 'Carteira de trabalho'),
    ('extratos_fgts',               'financeiro', NULL, false, true, 'Extratos do FGTS'),
    ('comprovante_residencia_1ano', 'financeiro', NULL, false, true, 'Comprovante de residência de 1 ano (FGTS)')
ON CONFLICT (tipo_documento) DO NOTHING;

-- ─── 2. Provenance on the person row ─────────────────────────────────────

ALTER TABLE social_wiring.cliente_documentos
    ADD COLUMN IF NOT EXISTS atendimento_origem_id UUID
        REFERENCES social_wiring.atendimentos (id) ON DELETE SET NULL,
    ADD COLUMN IF NOT EXISTS documento_origem_id UUID;

CREATE UNIQUE INDEX IF NOT EXISTS uq_sw_cliente_documentos_documento_origem
    ON social_wiring.cliente_documentos (documento_origem_id)
    WHERE documento_origem_id IS NOT NULL;

COMMENT ON COLUMN social_wiring.cliente_documentos.atendimento_origem_id IS
    'The deal (atendimento) whose screen the file was uploaded on, or which held it before the move. Provenance '
    'only: the document belongs to the person. Migration 435.';
COMMENT ON COLUMN social_wiring.cliente_documentos.documento_origem_id IS
    'The atendimento_documentos row this one was moved from (documento_mover_para_pessoa). Unique. Migration 435.';

ALTER TABLE social_wiring.cliente_documentos
    DROP CONSTRAINT IF EXISTS cliente_documentos_origem_entrada_check;
ALTER TABLE social_wiring.cliente_documentos
    ADD CONSTRAINT cliente_documentos_origem_entrada_check
        CHECK (origem_entrada IN ('upload', 'whatsapp', 'movido'));

-- ─── 3. The legacy row says where it went ────────────────────────────────

ALTER TABLE social_wiring.atendimento_documentos
    ADD COLUMN IF NOT EXISTS movido_para_documento_id UUID
        REFERENCES social_wiring.cliente_documentos (id) ON DELETE SET NULL,
    ADD COLUMN IF NOT EXISTS movido_em TIMESTAMPTZ;

COMMENT ON COLUMN social_wiring.atendimento_documentos.movido_para_documento_id IS
    'The person row (cliente_documentos) this deal row was moved to. The row is soft-deleted with '
    'delete_motivo=''movido_para_pessoa''; its storage object is shared, never removed. Migration 435.';

-- ─── 3b. The imóvel box takes the imóvel tipos stored on a person or a deal ──
-- (owner 2026-12-18). Destination = the negotiation's imóvel; a row whose imóvel is not unambiguous is never moved.

ALTER TABLE social_wiring.imovel_documentos
    ADD COLUMN IF NOT EXISTS documento_origem_id UUID,
    ADD COLUMN IF NOT EXISTS origem_tabela TEXT,
    ADD COLUMN IF NOT EXISTS atendimento_origem_id UUID
        REFERENCES social_wiring.atendimentos (id) ON DELETE SET NULL;

CREATE UNIQUE INDEX IF NOT EXISTS uq_sw_imovel_documentos_documento_origem
    ON social_wiring.imovel_documentos (documento_origem_id)
    WHERE documento_origem_id IS NOT NULL;

COMMENT ON COLUMN social_wiring.imovel_documentos.documento_origem_id IS
    'The cliente_documentos / atendimento_documentos row this one was moved from (documento_mover_para_imovel; '
    'origem_tabela names which). Unique. Migration 435.';

ALTER TABLE social_wiring.cliente_documentos
    ADD COLUMN IF NOT EXISTS movido_para_imovel_documento_id UUID
        REFERENCES social_wiring.imovel_documentos (id) ON DELETE SET NULL,
    ADD COLUMN IF NOT EXISTS movido_em TIMESTAMPTZ;

ALTER TABLE social_wiring.atendimento_documentos
    ADD COLUMN IF NOT EXISTS movido_para_imovel_documento_id UUID
        REFERENCES social_wiring.imovel_documentos (id) ON DELETE SET NULL;

COMMENT ON COLUMN social_wiring.cliente_documentos.movido_para_imovel_documento_id IS
    'The imóvel row (imovel_documentos) this person row was moved to; the row is soft-deleted with '
    'delete_motivo=''movido_para_imovel'' and its storage object is shared, never removed. Migration 435.';

-- ─── 4. Events: what lands in which box ──────────────────────────────────
-- Append-only FACT log (seed `noctusai_lib.domain.fact_log`, config `app.services.documento_caixas.EVENTOS_LOG`):
-- one row per stored (documento_guardado) or moved (documento_movido) document. Render, never hand-edit.

-- fact-log-config: {"org_column":"org_id","probe_row":[["tipo_evento","'documento_guardado'"],["caixa","'pessoa'"],["tipo_documento","'rg'"],["tabela","'cliente_documentos'"],["documento_id","gen_random_uuid()"]],"schema":"social_wiring","subject":[{"name":"cliente_id","type":"uuid"},{"name":"por","type":"uuid"}],"table":"documento_caixa_eventos","tier":"org"}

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

CREATE TABLE IF NOT EXISTS social_wiring.documento_caixa_eventos (
    id               uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id           uuid        NOT NULL,
    tipo_evento text NOT NULL CONSTRAINT documento_caixa_eventos_tipo_evento_check CHECK (tipo_evento IN ('documento_guardado', 'documento_movido')),
    caixa text NOT NULL CONSTRAINT documento_caixa_eventos_caixa_check CHECK (caixa IN ('pessoa', 'empresa', 'imovel', 'negociacao')),
    tipo_documento text NOT NULL,
    tabela text NOT NULL,
    documento_id uuid NOT NULL,
    cliente_id uuid,
    empresa_id uuid,
    imovel_codigo text,
    atendimento_id uuid,
    origem_tabela text,
    origem_documento_id uuid,
    lote_id uuid,
    duplicado boolean NOT NULL DEFAULT false,
    por uuid,
    created_at       timestamptz NOT NULL DEFAULT now()
);
COMMENT ON TABLE social_wiring.documento_caixa_eventos IS 'tier:org';
ALTER TABLE social_wiring.documento_caixa_eventos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "documento_caixa_eventos_select_own_org" ON social_wiring.documento_caixa_eventos;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.documento_caixa_eventos;
CREATE POLICY "service_role_bypass" ON social_wiring.documento_caixa_eventos FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON social_wiring.documento_caixa_eventos FROM PUBLIC, anon, authenticated;
REVOKE UPDATE, DELETE, TRUNCATE ON social_wiring.documento_caixa_eventos FROM service_role;
GRANT SELECT, INSERT ON social_wiring.documento_caixa_eventos TO service_role;

-- Immutability: UPDATE always refused, DELETE only under noctus_fact.erase_documento_caixa_eventos (set by documento_caixa_eventos_erase_subject alone).
-- guc-carveout-guard: rendered by noctusai_lib.domain.sql_templates.guc_carveout_guard_sql
CREATE OR REPLACE FUNCTION social_wiring.guard_documento_caixa_eventos_append_only()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = social_wiring, public
AS $$
BEGIN
    IF TG_OP = 'DELETE' AND current_setting('noctus_fact.erase_documento_caixa_eventos', true) = 'on' THEN
        RETURN OLD;
    END IF;
    RAISE EXCEPTION 'documento_caixa_eventos is append-only' USING ERRCODE = 'TL001';
END;
$$;

REVOKE ALL ON FUNCTION social_wiring.guard_documento_caixa_eventos_append_only() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.guard_documento_caixa_eventos_append_only() TO service_role;

DROP TRIGGER IF EXISTS guard_documento_caixa_eventos_append_only ON social_wiring.documento_caixa_eventos;
CREATE TRIGGER guard_documento_caixa_eventos_append_only
    BEFORE UPDATE OR DELETE ON social_wiring.documento_caixa_eventos
    FOR EACH ROW EXECUTE FUNCTION social_wiring.guard_documento_caixa_eventos_append_only();

CREATE OR REPLACE FUNCTION social_wiring.documento_caixa_eventos_refuse_truncate() RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
BEGIN
    RAISE EXCEPTION 'documento_caixa_eventos is append-only (TRUNCATE refused)' USING ERRCODE = 'TL001';
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.documento_caixa_eventos_refuse_truncate() FROM PUBLIC, anon, authenticated;
DROP TRIGGER IF EXISTS documento_caixa_eventos_no_truncate ON social_wiring.documento_caixa_eventos;
CREATE TRIGGER documento_caixa_eventos_no_truncate BEFORE TRUNCATE ON social_wiring.documento_caixa_eventos
    FOR EACH STATEMENT EXECUTE FUNCTION social_wiring.documento_caixa_eventos_refuse_truncate();

-- The ONE gated delete of `documento_caixa_eventos` (LGPD erasure): the subject is any non-empty subset of ['cliente_id', 'por'].
CREATE OR REPLACE FUNCTION social_wiring.documento_caixa_eventos_erase_subject(p_org UUID, p_subject JSONB, p_reason TEXT, p_actor_id UUID DEFAULT NULL) RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_n INTEGER;
BEGIN
    IF p_org IS NULL OR p_subject IS NULL OR jsonb_typeof(p_subject) <> 'object' OR NOT (p_subject ?| ARRAY['cliente_id', 'por']::text[])
       OR EXISTS (SELECT 1 FROM jsonb_each(p_subject) j WHERE j.key <> ALL (ARRAY['cliente_id', 'por']::text[]) OR jsonb_typeof(j.value) = 'null') THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_key');
    END IF;
    IF p_reason IS NULL OR btrim(p_reason) = '' THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_reason');
    END IF;
    -- the flag is transaction-local and dropped again before anything else runs, error or not
    PERFORM set_config('noctus_fact.erase_documento_caixa_eventos', 'on', true);
    BEGIN
        DELETE FROM social_wiring.documento_caixa_eventos e WHERE e.org_id = p_org AND (NOT (p_subject ? 'cliente_id') OR e.cliente_id = (p_subject->>'cliente_id')::uuid) AND (NOT (p_subject ? 'por') OR e.por = (p_subject->>'por')::uuid);
        GET DIAGNOSTICS v_n = ROW_COUNT;
    EXCEPTION WHEN OTHERS THEN
        PERFORM set_config('noctus_fact.erase_documento_caixa_eventos', 'off', true);
        RAISE;
    END;
    PERFORM set_config('noctus_fact.erase_documento_caixa_eventos', 'off', true);
    INSERT INTO social_wiring.transition_log_erasures (org_id, aggregate, subject, events_deleted, reason, actor_id)
        VALUES (p_org, 'documento_caixa_eventos', p_subject, v_n, p_reason, p_actor_id);
    RETURN jsonb_build_object('status', 'ok', 'deleted', v_n);
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.documento_caixa_eventos_erase_subject(UUID, JSONB, TEXT, UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.documento_caixa_eventos_erase_subject(UUID, JSONB, TEXT, UUID) TO service_role;

CREATE INDEX IF NOT EXISTS idx_sw_documento_caixa_eventos_org_em
    ON social_wiring.documento_caixa_eventos (org_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_sw_documento_caixa_eventos_cliente
    ON social_wiring.documento_caixa_eventos (cliente_id) WHERE cliente_id IS NOT NULL;

-- ─── 5. The move tool's confirmed runs (telemetry) ───────────────────────
-- Append-only FACT log (config `app.services.documento_caixas.LOTES_LOG`): each confirmed run's scope and counts.
-- Nothing reads it to allow or refuse a run (owner 2026-12-18).

-- fact-log-config: {"org_column":"org_id","probe_row":[["pessoas","1"],["documentos_movidos","1"]],"schema":"social_wiring","subject":[{"name":"por","type":"uuid"}],"table":"documento_caixa_lotes","tier":"org"}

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

CREATE TABLE IF NOT EXISTS social_wiring.documento_caixa_lotes (
    id               uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id           uuid        NOT NULL,
    todos boolean NOT NULL DEFAULT false,
    cliente_ids uuid[] NOT NULL DEFAULT '{}',
    imovel_codigos text[] NOT NULL DEFAULT '{}',
    pessoas integer NOT NULL CONSTRAINT documento_caixa_lotes_pessoas_check CHECK (pessoas >= 0),
    documentos_movidos integer NOT NULL CONSTRAINT documento_caixa_lotes_movidos_check CHECK (documentos_movidos >= 0),
    duplicados integer NOT NULL DEFAULT 0 CONSTRAINT documento_caixa_lotes_duplicados_check CHECK (duplicados >= 0),
    sem_imovel integer NOT NULL DEFAULT 0 CONSTRAINT documento_caixa_lotes_sem_imovel_check CHECK (sem_imovel >= 0),
    por uuid,
    created_at       timestamptz NOT NULL DEFAULT now()
);
COMMENT ON TABLE social_wiring.documento_caixa_lotes IS 'tier:org';
ALTER TABLE social_wiring.documento_caixa_lotes ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "documento_caixa_lotes_select_own_org" ON social_wiring.documento_caixa_lotes;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.documento_caixa_lotes;
CREATE POLICY "service_role_bypass" ON social_wiring.documento_caixa_lotes FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON social_wiring.documento_caixa_lotes FROM PUBLIC, anon, authenticated;
REVOKE UPDATE, DELETE, TRUNCATE ON social_wiring.documento_caixa_lotes FROM service_role;
GRANT SELECT, INSERT ON social_wiring.documento_caixa_lotes TO service_role;

-- Immutability: UPDATE always refused, DELETE only under noctus_fact.erase_documento_caixa_lotes (set by documento_caixa_lotes_erase_subject alone).
-- guc-carveout-guard: rendered by noctusai_lib.domain.sql_templates.guc_carveout_guard_sql
CREATE OR REPLACE FUNCTION social_wiring.guard_documento_caixa_lotes_append_only()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = social_wiring, public
AS $$
BEGIN
    IF TG_OP = 'DELETE' AND current_setting('noctus_fact.erase_documento_caixa_lotes', true) = 'on' THEN
        RETURN OLD;
    END IF;
    RAISE EXCEPTION 'documento_caixa_lotes is append-only' USING ERRCODE = 'TL001';
END;
$$;

REVOKE ALL ON FUNCTION social_wiring.guard_documento_caixa_lotes_append_only() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.guard_documento_caixa_lotes_append_only() TO service_role;

DROP TRIGGER IF EXISTS guard_documento_caixa_lotes_append_only ON social_wiring.documento_caixa_lotes;
CREATE TRIGGER guard_documento_caixa_lotes_append_only
    BEFORE UPDATE OR DELETE ON social_wiring.documento_caixa_lotes
    FOR EACH ROW EXECUTE FUNCTION social_wiring.guard_documento_caixa_lotes_append_only();

CREATE OR REPLACE FUNCTION social_wiring.documento_caixa_lotes_refuse_truncate() RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
BEGIN
    RAISE EXCEPTION 'documento_caixa_lotes is append-only (TRUNCATE refused)' USING ERRCODE = 'TL001';
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.documento_caixa_lotes_refuse_truncate() FROM PUBLIC, anon, authenticated;
DROP TRIGGER IF EXISTS documento_caixa_lotes_no_truncate ON social_wiring.documento_caixa_lotes;
CREATE TRIGGER documento_caixa_lotes_no_truncate BEFORE TRUNCATE ON social_wiring.documento_caixa_lotes
    FOR EACH STATEMENT EXECUTE FUNCTION social_wiring.documento_caixa_lotes_refuse_truncate();

-- The ONE gated delete of `documento_caixa_lotes` (LGPD erasure): the subject is any non-empty subset of ['por'].
CREATE OR REPLACE FUNCTION social_wiring.documento_caixa_lotes_erase_subject(p_org UUID, p_subject JSONB, p_reason TEXT, p_actor_id UUID DEFAULT NULL) RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_n INTEGER;
BEGIN
    IF p_org IS NULL OR p_subject IS NULL OR jsonb_typeof(p_subject) <> 'object' OR NOT (p_subject ?| ARRAY['por']::text[])
       OR EXISTS (SELECT 1 FROM jsonb_each(p_subject) j WHERE j.key <> ALL (ARRAY['por']::text[]) OR jsonb_typeof(j.value) = 'null') THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_key');
    END IF;
    IF p_reason IS NULL OR btrim(p_reason) = '' THEN
        RETURN jsonb_build_object('status', 'refused', 'code', 'invalid_reason');
    END IF;
    -- the flag is transaction-local and dropped again before anything else runs, error or not
    PERFORM set_config('noctus_fact.erase_documento_caixa_lotes', 'on', true);
    BEGIN
        DELETE FROM social_wiring.documento_caixa_lotes e WHERE e.org_id = p_org AND (NOT (p_subject ? 'por') OR e.por = (p_subject->>'por')::uuid);
        GET DIAGNOSTICS v_n = ROW_COUNT;
    EXCEPTION WHEN OTHERS THEN
        PERFORM set_config('noctus_fact.erase_documento_caixa_lotes', 'off', true);
        RAISE;
    END;
    PERFORM set_config('noctus_fact.erase_documento_caixa_lotes', 'off', true);
    INSERT INTO social_wiring.transition_log_erasures (org_id, aggregate, subject, events_deleted, reason, actor_id)
        VALUES (p_org, 'documento_caixa_lotes', p_subject, v_n, p_reason, p_actor_id);
    RETURN jsonb_build_object('status', 'ok', 'deleted', v_n);
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.documento_caixa_lotes_erase_subject(UUID, JSONB, TEXT, UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.documento_caixa_lotes_erase_subject(UUID, JSONB, TEXT, UUID) TO service_role;

CREATE INDEX IF NOT EXISTS idx_sw_documento_caixa_lotes_org
    ON social_wiring.documento_caixa_lotes (org_id, created_at);

-- ─── 6. The move, in one transaction ─────────────────────────────────────
--
-- p_destino_existente: the person row that already holds the same file (same tipo + same storage path or same
-- sha256, decided by the caller): the legacy row is linked to it, no second row is created (`duplicado`).
-- Returns the person row id. A row already moved returns its destination and writes nothing (idempotent).

CREATE OR REPLACE FUNCTION social_wiring.documento_mover_para_pessoa(
    p_org UUID,
    p_origem UUID,
    p_cliente UUID,
    p_tipo TEXT,
    p_lote UUID,
    p_por UUID,
    p_destino_existente UUID DEFAULT NULL
) RETURNS UUID
LANGUAGE plpgsql
SET search_path = social_wiring, public
AS $$
DECLARE
    v_origem social_wiring.atendimento_documentos%ROWTYPE;
    v_categoria TEXT;
    v_destino UUID;
BEGIN
    SELECT * INTO v_origem FROM social_wiring.atendimento_documentos
     WHERE id = p_origem AND org_id = p_org FOR UPDATE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'documento % não encontrado nesta org', p_origem USING ERRCODE = 'P0002';
    END IF;
    IF v_origem.movido_para_documento_id IS NOT NULL THEN
        RETURN v_origem.movido_para_documento_id;
    END IF;
    IF v_origem.deleted_at IS NOT NULL THEN
        RAISE EXCEPTION 'documento % foi excluído: não é movido', p_origem USING ERRCODE = 'P0001';
    END IF;
    PERFORM 1 FROM social_wiring.clientes WHERE id = p_cliente AND org_id = p_org;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'pessoa % não encontrada nesta org', p_cliente USING ERRCODE = 'P0002';
    END IF;

    IF p_destino_existente IS NOT NULL THEN
        SELECT id INTO v_destino FROM social_wiring.cliente_documentos
         WHERE id = p_destino_existente AND org_id = p_org AND cliente_id = p_cliente
           AND tipo_documento = p_tipo AND deleted_at IS NULL;
        IF NOT FOUND THEN
            RAISE EXCEPTION 'destino % não é um documento vivo desta pessoa e deste tipo', p_destino_existente
                USING ERRCODE = 'P0001';
        END IF;
    ELSE
        SELECT categoria_lgpd INTO v_categoria FROM social_wiring.cliente_documento_tipos
         WHERE tipo_documento = p_tipo;
        IF NOT FOUND THEN
            RAISE EXCEPTION 'tipo % não existe na caixa da pessoa', p_tipo USING ERRCODE = 'P0001';
        END IF;
        INSERT INTO social_wiring.cliente_documentos (
            org_id, cliente_id, storage_path, nome_original, mime_type, tamanho_bytes, tipo_documento,
            categoria_lgpd, retencao_ate, enviado_por, created_at, origem_entrada, verificado,
            atendimento_origem_id, documento_origem_id)
        VALUES (
            p_org, p_cliente, v_origem.storage_path, v_origem.nome_original, v_origem.mime_type,
            v_origem.tamanho_bytes, p_tipo, v_categoria, NULL, v_origem.enviado_por, v_origem.created_at,
            'movido', true, v_origem.atendimento_id, v_origem.id)
        RETURNING id INTO v_destino;
    END IF;

    UPDATE social_wiring.atendimento_documentos
       SET movido_para_documento_id = v_destino,
           movido_em = now(),
           deleted_at = now(),
           delete_motivo = 'movido_para_pessoa',
           delete_solicitado_por = p_por
     WHERE id = p_origem;

    INSERT INTO social_wiring.documento_caixa_eventos (
        org_id, tipo_evento, caixa, tipo_documento, tabela, documento_id, cliente_id, atendimento_id,
        origem_tabela, origem_documento_id, lote_id, duplicado, por)
    VALUES (
        p_org, 'documento_movido', 'pessoa', p_tipo, 'cliente_documentos', v_destino, p_cliente,
        v_origem.atendimento_id, 'atendimento_documentos', v_origem.id, p_lote, p_destino_existente IS NOT NULL, p_por);

    RETURN v_destino;
END;
$$;

REVOKE ALL ON FUNCTION social_wiring.documento_mover_para_pessoa(UUID, UUID, UUID, TEXT, UUID, UUID, UUID) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION social_wiring.documento_mover_para_pessoa(UUID, UUID, UUID, TEXT, UUID, UUID, UUID)
    TO service_role;

-- ─── 7. The imóvel move, in one transaction ──────────────────────────────
--
-- p_origem_tabela: 'cliente_documentos' or 'atendimento_documentos'. p_codigo: the negotiation's imóvel (decided by
-- the caller; an ambiguous one is never sent). p_destino_existente: the imóvel row already holding the same file
-- (linked, not copied). Returns the imóvel row id; a row already moved returns its destination and writes nothing.
CREATE OR REPLACE FUNCTION social_wiring.documento_mover_para_imovel(
    p_org UUID,
    p_origem_tabela TEXT,
    p_origem UUID,
    p_codigo TEXT,
    p_tipo TEXT,
    p_lote UUID,
    p_por UUID,
    p_destino_existente UUID DEFAULT NULL
) RETURNS UUID
LANGUAGE plpgsql
SET search_path = social_wiring, public
AS $$
DECLARE
    v_origem RECORD;
    v_cliente UUID;
    v_atendimento UUID;
    v_destino UUID;
BEGIN
    IF p_origem_tabela = 'cliente_documentos' THEN
        SELECT id, storage_path, nome_original, mime_type, tamanho_bytes, retencao_ate, enviado_por, created_at,
               deleted_at, movido_para_imovel_documento_id AS movido, cliente_id, atendimento_origem_id AS atendimento_id
          INTO v_origem FROM social_wiring.cliente_documentos
         WHERE id = p_origem AND org_id = p_org FOR UPDATE;
    ELSIF p_origem_tabela = 'atendimento_documentos' THEN
        SELECT id, storage_path, nome_original, mime_type, tamanho_bytes, retencao_ate, enviado_por, created_at,
               deleted_at, movido_para_imovel_documento_id AS movido, NULL::uuid AS cliente_id, atendimento_id
          INTO v_origem FROM social_wiring.atendimento_documentos
         WHERE id = p_origem AND org_id = p_org FOR UPDATE;
    ELSE
        RAISE EXCEPTION 'origem % não é uma tabela de documentos movível', p_origem_tabela USING ERRCODE = 'P0001';
    END IF;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'documento % não encontrado nesta org', p_origem USING ERRCODE = 'P0002';
    END IF;
    IF v_origem.movido IS NOT NULL THEN
        RETURN v_origem.movido;
    END IF;
    IF v_origem.deleted_at IS NOT NULL THEN
        RAISE EXCEPTION 'documento % foi excluído: não é movido', p_origem USING ERRCODE = 'P0001';
    END IF;
    PERFORM 1 FROM social_wiring.imovel_registry WHERE org_id = p_org AND codigo_canonical = p_codigo;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'imóvel % não encontrado nesta org', p_codigo USING ERRCODE = 'P0002';
    END IF;
    v_cliente := v_origem.cliente_id;
    v_atendimento := v_origem.atendimento_id;
    IF p_destino_existente IS NOT NULL THEN
        SELECT id INTO v_destino FROM social_wiring.imovel_documentos
         WHERE id = p_destino_existente AND org_id = p_org AND codigo = p_codigo
           AND tipo_documento = p_tipo AND deleted_at IS NULL;
        IF NOT FOUND THEN
            RAISE EXCEPTION 'destino % não é um documento vivo deste imóvel e deste tipo', p_destino_existente
                USING ERRCODE = 'P0001';
        END IF;
    ELSE
        INSERT INTO social_wiring.imovel_documentos (
            org_id, codigo, storage_path, nome_original, mime_type, tamanho_bytes, tipo_documento, retencao_ate,
            enviado_por, created_at, documento_origem_id, origem_tabela, atendimento_origem_id)
        VALUES (
            p_org, p_codigo, v_origem.storage_path, v_origem.nome_original, v_origem.mime_type,
            v_origem.tamanho_bytes, p_tipo, v_origem.retencao_ate, v_origem.enviado_por, v_origem.created_at,
            v_origem.id, p_origem_tabela, v_atendimento)
        RETURNING id INTO v_destino;
    END IF;
    IF p_origem_tabela = 'cliente_documentos' THEN
        UPDATE social_wiring.cliente_documentos
           SET movido_para_imovel_documento_id = v_destino, movido_em = now(), deleted_at = now(),
               delete_motivo = 'movido_para_imovel', delete_solicitado_por = p_por
         WHERE id = p_origem;
    ELSE
        UPDATE social_wiring.atendimento_documentos
           SET movido_para_imovel_documento_id = v_destino, movido_em = now(), deleted_at = now(),
               delete_motivo = 'movido_para_imovel', delete_solicitado_por = p_por
         WHERE id = p_origem;
    END IF;
    INSERT INTO social_wiring.documento_caixa_eventos (
        org_id, tipo_evento, caixa, tipo_documento, tabela, documento_id, cliente_id, imovel_codigo, atendimento_id,
        origem_tabela, origem_documento_id, lote_id, duplicado, por)
    VALUES (
        p_org, 'documento_movido', 'imovel', p_tipo, 'imovel_documentos', v_destino, v_cliente, p_codigo,
        v_atendimento, p_origem_tabela, v_origem.id, p_lote, p_destino_existente IS NOT NULL, p_por);
    RETURN v_destino;
END;
$$;

REVOKE ALL ON FUNCTION social_wiring.documento_mover_para_imovel(UUID, TEXT, UUID, TEXT, TEXT, UUID, UUID, UUID)
    FROM PUBLIC;
GRANT EXECUTE ON FUNCTION social_wiring.documento_mover_para_imovel(UUID, TEXT, UUID, TEXT, TEXT, UUID, UUID, UUID)
    TO service_role;
