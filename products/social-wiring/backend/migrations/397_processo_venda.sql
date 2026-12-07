-- ============================================================================
-- Migration 397 · social_wiring: processo_venda aggregate (ONE sales processes, Wave 1b MVP)
-- ============================================================================
-- Spec project-history/one-processos-venda/SPEC.md (D1-D37) · contract products/social-wiring/projects/processos-venda-CONTRACT.md
-- Needs 394 (event store), 395 (record_access), 396 (read_cursor). FORWARD-ONLY, IDEMPOTENT, backward-compatible with the previous
-- image (only NEW objects; nothing existing is altered). Tier: every table is `tier:org`, RLS on, SERVICE-ROLE ONLY
-- (REVOKE from PUBLIC/anon/authenticated): the assistant BFF reaches it through /api/assistant/processos (tier service);
-- no browser/PostgREST path exists, so a corretor's JWT reads 0 rows of anything here.
--
-- Truth = the event store stream `processo_venda/<id>`. What is below is (a) a sync projection written INSIDE es_append,
-- (b) mutable text bodies (events carry ids, never free text / PII, LGPD), (c) the OWNER-ONLY financeiro (D30/D36/D37),
-- (d) the notice ledger and per-user notice preferences, (e) the command idempotency ledger.
-- Metrics enabled: processos por imovel/corretor (processo_indice) · tempo por etapa (event diffs) · avisos enviados/
-- silenciados/sem telefone (aviso_envios) · tempo ate visto (read_cursor advances) · quem mexeu em que e quando
-- (D37: every event carries its actor; processo_financeiro_historico for the owner-only side).
-- measurable: processo_indice is a projection of the event log (the log IS the append-only history); the others are
-- mutable bodies/settings whose changes are events (text ids) or rows of processo_financeiro_historico.
SET search_path = social_wiring, public;

-- ── processo_indice: sync projection (one row per process; enumerates the org's / a corretor's cases) ─────────────────
-- (sync projection of the processo_venda stream; enumeration only, the state is the fold of the log)
CREATE TABLE IF NOT EXISTS social_wiring.processo_indice (
    org_id           UUID        NOT NULL,
    processo_id      UUID        NOT NULL PRIMARY KEY,
    imovel_codigo    TEXT,
    corretor_user_id UUID,
    terminal         BOOLEAN     NOT NULL DEFAULT false,
    versao           INTEGER     NOT NULL DEFAULT 0,
    criado_em        TIMESTAMPTZ NOT NULL,
    atualizado_em    TIMESTAMPTZ NOT NULL
);
COMMENT ON TABLE social_wiring.processo_indice IS 'tier:org';
REVOKE ALL ON social_wiring.processo_indice FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.processo_indice TO service_role;
ALTER TABLE social_wiring.processo_indice ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.processo_indice;
CREATE POLICY "service_role_bypass" ON social_wiring.processo_indice FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE INDEX IF NOT EXISTS idx_processo_indice_org_atividade ON social_wiring.processo_indice (org_id, atualizado_em DESC);
CREATE INDEX IF NOT EXISTS idx_processo_indice_org_imovel ON social_wiring.processo_indice (org_id, imovel_codigo);

-- Sync projection handler: runs inside es_append's transaction. A malformed event raises -> es_append refuses the append.
CREATE OR REPLACE FUNCTION social_wiring.processo_indice_apply(p_events JSONB, p_target REGCLASS) RETURNS VOID
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_e RECORD;
    v_type TEXT;
BEGIN
    FOR v_e IN SELECT e FROM jsonb_array_elements(p_events) AS e ORDER BY (e->>'global_position')::bigint LOOP
        v_type := v_e.e->>'event_type';
        IF v_type = 'proposta_registrada' THEN
            EXECUTE format($q$INSERT INTO %s (org_id, processo_id, imovel_codigo, corretor_user_id, versao, criado_em, atualizado_em)
                VALUES ($1, $2, $3, $4, $5, $6, $6) ON CONFLICT (processo_id) DO NOTHING$q$, p_target)
            USING (v_e.e->>'org_id')::uuid, (v_e.e->>'stream_id')::uuid, v_e.e->'data'->>'imovel_codigo',
                  (v_e.e->'data'->>'corretor_user_id')::uuid, (v_e.e->>'version')::int, (v_e.e->>'occurred_at')::timestamptz;
        ELSE
            EXECUTE format($q$UPDATE %s SET versao = GREATEST(versao, $1), atualizado_em = $2,
                    terminal = CASE WHEN $3 = ANY (ARRAY['processo_encerrado','processo_cancelado','proposta_recusada','proposta_preterida']::text[]) THEN true
                                    WHEN $3 = 'processo_reaberto' THEN false ELSE terminal END
                 WHERE processo_id = $4$q$, p_target)
            USING (v_e.e->>'version')::int, (v_e.e->>'occurred_at')::timestamptz, v_type, (v_e.e->>'stream_id')::uuid;
        END IF;
    END LOOP;
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.processo_indice_apply(JSONB, REGCLASS) FROM PUBLIC, anon, authenticated;

-- Bind the two sync projections to the processo_venda stream (idempotent re-registration).
SELECT social_wiring.es_register_projection('processo_indice', 'processo_indice_apply', 'processo_indice', ARRAY['processo_venda']::text[], 'sync');
SELECT social_wiring.es_register_projection('record_access', 'record_access_apply', 'record_access_participantes', ARRAY['processo_venda']::text[], 'sync');

-- ── processo_textos: mutable bodies the events refer to by id (names, conditions, motives, phone, document) ───────────
CREATE TABLE IF NOT EXISTS social_wiring.processo_textos (
    id          UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id      UUID        NOT NULL,
    processo_id UUID        NOT NULL,
    tipo        TEXT        NOT NULL CHECK (tipo ~ '^[a-z][a-z0-9_]{0,40}$'),
    texto       TEXT        NOT NULL CHECK (char_length(texto) <= 4000),
    criado_por  UUID,
    criado_em   TIMESTAMPTZ NOT NULL DEFAULT now()
);
COMMENT ON TABLE social_wiring.processo_textos IS 'tier:org';
REVOKE ALL ON social_wiring.processo_textos FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.processo_textos TO service_role;
ALTER TABLE social_wiring.processo_textos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.processo_textos;
CREATE POLICY "service_role_bypass" ON social_wiring.processo_textos FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE INDEX IF NOT EXISTS idx_processo_textos_proc ON social_wiring.processo_textos (processo_id, tipo);

-- comment bodies (the event comentario_adicionado carries the id only)
CREATE TABLE IF NOT EXISTS social_wiring.processo_comentarios (
    comentario_id UUID        PRIMARY KEY,
    org_id        UUID        NOT NULL,
    processo_id   UUID        NOT NULL,
    trilha        TEXT,
    texto         TEXT        NOT NULL CHECK (char_length(texto) BETWEEN 1 AND 2000),
    visibilidade  TEXT        NOT NULL CHECK (visibilidade IN ('status', 'equipe')),
    autor_user_id UUID        NOT NULL,
    criado_em     TIMESTAMPTZ NOT NULL DEFAULT now()
);
COMMENT ON TABLE social_wiring.processo_comentarios IS 'tier:org';
REVOKE ALL ON social_wiring.processo_comentarios FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.processo_comentarios TO service_role;
ALTER TABLE social_wiring.processo_comentarios ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.processo_comentarios;
CREATE POLICY "service_role_bypass" ON social_wiring.processo_comentarios FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE INDEX IF NOT EXISTS idx_processo_comentarios_proc ON social_wiring.processo_comentarios (processo_id, criado_em);

-- ── command idempotency ledger (24 h replay of the ORIGINAL response) ────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS social_wiring.processo_idempotencia (
    org_id     UUID        NOT NULL,
    chave      UUID        NOT NULL,
    body_hash  TEXT        NOT NULL,
    status     INTEGER     NOT NULL,
    resposta   JSONB       NOT NULL,
    criado_em  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (org_id, chave)
);
COMMENT ON TABLE social_wiring.processo_idempotencia IS 'tier:org';
REVOKE ALL ON social_wiring.processo_idempotencia FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.processo_idempotencia TO service_role;
ALTER TABLE social_wiring.processo_idempotencia ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.processo_idempotencia;
CREATE POLICY "service_role_bypass" ON social_wiring.processo_idempotencia FOR ALL TO service_role USING (true) WITH CHECK (true);

-- ── OWNER-ONLY financeiro (D30/D36/D37): commissions of a processo; never in events/projections/exports ──────────────
CREATE TABLE IF NOT EXISTS social_wiring.processo_financeiro (
    org_id                            UUID        NOT NULL,
    processo_id                       UUID        NOT NULL PRIMARY KEY,
    comissao_venda_centavos           BIGINT      CHECK (comissao_venda_centavos IS NULL OR comissao_venda_centavos >= 0),
    comissao_venda_pct_bps            INTEGER     CHECK (comissao_venda_pct_bps IS NULL OR comissao_venda_pct_bps BETWEEN 0 AND 10000),
    comissao_financiamento_centavos   BIGINT      CHECK (comissao_financiamento_centavos IS NULL OR comissao_financiamento_centavos >= 0),
    outros_custos_centavos            BIGINT      CHECK (outros_custos_centavos IS NULL OR outros_custos_centavos >= 0),
    aliquota_nf_congelada_bps         INTEGER     CHECK (aliquota_nf_congelada_bps IS NULL OR aliquota_nf_congelada_bps BETWEEN 0 AND 10000),
    versao_financeiro                 INTEGER     NOT NULL DEFAULT 1,
    atualizado_em                     TIMESTAMPTZ NOT NULL DEFAULT now(),
    atualizado_por                    UUID        NOT NULL
);
COMMENT ON TABLE social_wiring.processo_financeiro IS 'tier:org';
REVOKE ALL ON social_wiring.processo_financeiro FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.processo_financeiro TO service_role;
ALTER TABLE social_wiring.processo_financeiro ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.processo_financeiro;
CREATE POLICY "service_role_bypass" ON social_wiring.processo_financeiro FOR ALL TO service_role USING (true) WITH CHECK (true);

-- append-only OWNER-ONLY history of the financeiro (who/what/when, D37)
CREATE TABLE IF NOT EXISTS social_wiring.processo_financeiro_historico (
    id            UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id        UUID        NOT NULL,
    processo_id   UUID,
    tipo          TEXT        NOT NULL CHECK (tipo IN ('financeiro_atualizado', 'aliquota_nf_definida', 'aliquota_nf_congelada')),
    antes         JSONB,
    depois        JSONB,
    versao        INTEGER,
    quem          UUID        NOT NULL,
    quando        TIMESTAMPTZ NOT NULL DEFAULT now()
);
COMMENT ON TABLE social_wiring.processo_financeiro_historico IS 'tier:org';
REVOKE ALL ON social_wiring.processo_financeiro_historico FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.processo_financeiro_historico TO service_role;
ALTER TABLE social_wiring.processo_financeiro_historico ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.processo_financeiro_historico;
CREATE POLICY "service_role_bypass" ON social_wiring.processo_financeiro_historico FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE INDEX IF NOT EXISTS idx_processo_financeiro_hist_proc ON social_wiring.processo_financeiro_historico (org_id, processo_id, quando DESC);

-- Append-only by PRIVILEGE (no trigger): the service role may only INSERT and SELECT this history, never UPDATE/DELETE.
REVOKE UPDATE, DELETE, TRUNCATE ON social_wiring.processo_financeiro_historico FROM service_role;

-- Org-level monthly rate of the NF tax (D36): ONE row per org, owner-only, set at the start of the month; no rate history.
CREATE TABLE IF NOT EXISTS social_wiring.financeiro_aliquota_nf (
    org_id          UUID        PRIMARY KEY,
    aliquota_bps    INTEGER     NOT NULL CHECK (aliquota_bps BETWEEN 0 AND 10000),
    competencia     DATE        NOT NULL CHECK (competencia = date_trunc('month', competencia)::date),
    atualizado_em   TIMESTAMPTZ NOT NULL DEFAULT now(),
    atualizado_por  UUID        NOT NULL
);
COMMENT ON TABLE social_wiring.financeiro_aliquota_nf IS 'tier:org';
REVOKE ALL ON social_wiring.financeiro_aliquota_nf FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.financeiro_aliquota_nf TO service_role;
ALTER TABLE social_wiring.financeiro_aliquota_nf ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.financeiro_aliquota_nf;
CREATE POLICY "service_role_bypass" ON social_wiring.financeiro_aliquota_nf FOR ALL TO service_role USING (true) WITH CHECK (true);

-- ── notices: append-only dispatch ledger (kind, recipient, channel, status; never text) ──────────────────────────────
-- transition-log-ok: one row per attempted delivery, not the history of one state row.
CREATE TABLE IF NOT EXISTS social_wiring.aviso_envios (
    id                   UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id               UUID        NOT NULL,
    processo_id          UUID,
    chave                TEXT        NOT NULL,
    destinatario_user_id UUID        NOT NULL,
    canal                TEXT        NOT NULL CHECK (canal IN ('whatsapp', 'in_app', 'email')),
    status               TEXT        NOT NULL CHECK (status IN ('enviado', 'silenciado', 'sem_telefone', 'simulado', 'falhou')),
    event_id             UUID        NOT NULL,
    criado_em            TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (event_id, chave, destinatario_user_id, canal)
);
COMMENT ON TABLE social_wiring.aviso_envios IS 'tier:org';
REVOKE ALL ON social_wiring.aviso_envios FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.aviso_envios TO service_role;
ALTER TABLE social_wiring.aviso_envios ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.aviso_envios;
CREATE POLICY "service_role_bypass" ON social_wiring.aviso_envios FOR ALL TO service_role USING (true) WITH CHECK (true);

-- per-user silenced notice kinds
CREATE TABLE IF NOT EXISTS social_wiring.aviso_preferencias (
    org_id        UUID        NOT NULL,
    user_id       UUID        NOT NULL,
    silenciados   TEXT[]      NOT NULL DEFAULT '{}'::text[],
    atualizado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (org_id, user_id)
);
COMMENT ON TABLE social_wiring.aviso_preferencias IS 'tier:org';
REVOKE ALL ON social_wiring.aviso_preferencias FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.aviso_preferencias TO service_role;
ALTER TABLE social_wiring.aviso_preferencias ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.aviso_preferencias;
CREATE POLICY "service_role_bypass" ON social_wiring.aviso_preferencias FOR ALL TO service_role USING (true) WITH CHECK (true);
