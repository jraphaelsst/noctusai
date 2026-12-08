-- ============================================================================
-- Migration 407 · social_wiring: pre_venda (lead-to-proposal cases, screen label "Atendimentos", flow v3) -- ships OFF
-- ============================================================================
-- Contract products/social-wiring/projects/pre-venda-CONTRACT.md. Needs 394 (event store). FORWARD-ONLY, IDEMPOTENT, backward-compatible with the
-- previous image (only NEW objects; nothing existing is altered; the existing `record_access` projection is NOT re-registered: es_register_projection
-- replaces `stream_types` on conflict, so reusing its name would drop `processo_venda`). Tier: every table is `tier:org`, RLS on, SERVICE-ROLE ONLY
-- (REVOKE from PUBLIC/anon/authenticated): the assistant BFF reaches it through /api/assistant/pre-venda (tier service).
--
-- Truth = the event store stream `pre_venda_caso/<id>`. Below: (a) two sync projections written INSIDE es_append (the case index and the
-- lead->case map), (b) mutable text/profile bodies (events carry ids, enums and dates, never free text or PII), (c) the append-only per-org
-- configuration (data: reasons, labels, intake switch), (d) role grants (coordenacao / gerencia), (e) the command idempotency ledger.
-- A case is "open" until it is closed; every open case but `novo` has a stored due day `volta_em` (a calendar day of America/Sao_Paulo; overdue =
-- before today, computed on read). The broker is a row of the existing lead broker roster (`lead_corretores`), never a user of this system.
-- One open case per person: partial unique index on (org_id, cliente_id) WHERE NOT terminal; a violation makes es_append refuse (projection_failed).
-- Metrics enabled: leads por fonte e dia · tempo ate o primeiro atendimento e ate agendar (event diffs) · onde acumula e ha quanto tempo
-- (situacao_desde) · visitas feitas e propostas por corretor · motivos de encerramento · quantos respondem depois de ficar sem resposta · reentradas.
-- measurable: pre_venda_casos is a projection of the event log (the log IS the append-only history); pre_venda_dossie/papeis are mutable bodies and
-- grants whose changes are events (text ids) or revoked_at rows; pre_venda_config and pre_venda_idempotencia are append-only.
SET search_path = social_wiring, public;

-- ── pre_venda_casos: sync projection (one row per case; enumerates the lists) ───────────────────────────────────────
CREATE TABLE IF NOT EXISTS social_wiring.pre_venda_casos (
    org_id           UUID        NOT NULL,
    caso_id          UUID        NOT NULL PRIMARY KEY,
    cliente_id       UUID,
    situacao         TEXT        NOT NULL CHECK (situacao IN ('novo','com_corretor','conversando','visita_marcada','visitou','sem_resposta','conferir','proposta','encerrado')),
    corretor_id      UUID,
    fonte            TEXT,
    imovel_codigo    TEXT,
    entrou_em        TIMESTAMPTZ NOT NULL,
    topo_em          TIMESTAMPTZ NOT NULL,
    situacao_desde   TIMESTAMPTZ NOT NULL,
    volta_em         DATE,
    visitas          INTEGER     NOT NULL DEFAULT 0,
    sem_resposta_n   INTEGER     NOT NULL DEFAULT 0,
    respondeu_n      INTEGER     NOT NULL DEFAULT 0,
    reentradas       INTEGER     NOT NULL DEFAULT 0,
    terminal         BOOLEAN     NOT NULL DEFAULT false,
    encerramento     TEXT CHECK (encerramento IS NULL OR encerramento IN ('descartado','unificado','pessoa_removida')),
    motivo_chave     TEXT,
    caso_anterior_id UUID,
    versao           INTEGER     NOT NULL DEFAULT 0,
    atualizado_em    TIMESTAMPTZ NOT NULL
);
COMMENT ON TABLE social_wiring.pre_venda_casos IS 'tier:org';
REVOKE ALL ON social_wiring.pre_venda_casos FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.pre_venda_casos TO service_role;
ALTER TABLE social_wiring.pre_venda_casos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.pre_venda_casos;
CREATE POLICY "service_role_bypass" ON social_wiring.pre_venda_casos FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE UNIQUE INDEX IF NOT EXISTS uq_pre_venda_casos_aberto_por_pessoa ON social_wiring.pre_venda_casos (org_id, cliente_id) WHERE NOT terminal AND cliente_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_pre_venda_casos_org_topo ON social_wiring.pre_venda_casos (org_id, topo_em DESC);
CREATE INDEX IF NOT EXISTS idx_pre_venda_casos_org_volta ON social_wiring.pre_venda_casos (org_id, volta_em) WHERE NOT terminal;
CREATE INDEX IF NOT EXISTS idx_pre_venda_casos_org_corretor ON social_wiring.pre_venda_casos (org_id, corretor_id) WHERE corretor_id IS NOT NULL;

-- ── pre_venda_leads: sync projection (lead -> case; the intake anti-join and its idempotence) ─────────────────────────
CREATE TABLE IF NOT EXISTS social_wiring.pre_venda_leads (
    org_id    UUID        NOT NULL,
    lead_id   UUID        NOT NULL,
    caso_id   UUID        NOT NULL,
    criado_em TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (org_id, lead_id)
);
COMMENT ON TABLE social_wiring.pre_venda_leads IS 'tier:org';
REVOKE ALL ON social_wiring.pre_venda_leads FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.pre_venda_leads TO service_role;
ALTER TABLE social_wiring.pre_venda_leads ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.pre_venda_leads;
CREATE POLICY "service_role_bypass" ON social_wiring.pre_venda_leads FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE INDEX IF NOT EXISTS idx_pre_venda_leads_caso ON social_wiring.pre_venda_leads (caso_id);

-- Sync handler of the case index: runs inside es_append's transaction. A raise (malformed event, the one-open-case-per-person index) refuses the append.
-- Every event that moves the situation names the new due day in its data (computed by the domain in America/Sao_Paulo), so no clock is read here.
CREATE OR REPLACE FUNCTION social_wiring.pre_venda_casos_apply(p_events JSONB, p_target REGCLASS) RETURNS VOID
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_e   RECORD;
    v_t   TEXT;
    v_d   JSONB;
    v_em  TIMESTAMPTZ;
    v_sid UUID;
    v_ver INTEGER;
BEGIN
    FOR v_e IN SELECT e FROM jsonb_array_elements(p_events) AS e ORDER BY (e->>'global_position')::bigint LOOP
        v_t := v_e.e->>'event_type';
        v_d := COALESCE(v_e.e->'data', '{}'::jsonb);
        v_em := (v_e.e->>'occurred_at')::timestamptz;
        v_sid := (v_e.e->>'stream_id')::uuid;
        v_ver := (v_e.e->>'version')::int;
        IF v_t = 'lead_recebido' THEN
            EXECUTE format($q$INSERT INTO %s (org_id, caso_id, cliente_id, situacao, corretor_id, fonte, imovel_codigo, entrou_em, topo_em, situacao_desde, volta_em,
                                              caso_anterior_id, versao, atualizado_em)
                VALUES ($1, $2, $3, COALESCE(NULLIF($4, ''), 'novo'), $5, $6, $7, $8, $8, $9, NULLIF($10, '')::date, $11, $12, $9) ON CONFLICT (caso_id) DO NOTHING$q$, p_target)
            USING (v_e.e->>'org_id')::uuid, v_sid, NULLIF(v_d->>'cliente_id', '')::uuid, v_d->>'situacao_inicial', NULLIF(v_d->>'corretor_id', '')::uuid,
                  v_d->>'fonte', v_d->>'imovel_codigo', COALESCE(NULLIF(v_d->>'entrou_em', '')::timestamptz, v_em), v_em, v_d->>'volta_em',
                  NULLIF(v_d->>'caso_anterior_id', '')::uuid, v_ver;
        ELSIF v_t = 'reentrada_registrada' THEN
            EXECUTE format('UPDATE %s SET reentradas = reentradas + 1, topo_em = $1, versao = GREATEST(versao, $2), atualizado_em = $1 WHERE caso_id = $3', p_target)
            USING v_em, v_ver, v_sid;
        ELSE
            EXECUTE format('UPDATE %s SET versao = GREATEST(versao, $1), atualizado_em = $2 WHERE caso_id = $3', p_target) USING v_ver, v_em, v_sid;
            IF v_t = 'corretor_designado' THEN
                EXECUTE format($q$UPDATE %s SET corretor_id = $1::uuid,
                        situacao_desde = CASE WHEN $2 <> '' AND situacao <> 'com_corretor' THEN $3 ELSE situacao_desde END,
                        situacao = CASE WHEN $2 <> '' THEN 'com_corretor' ELSE situacao END,
                        volta_em = CASE WHEN $2 <> '' THEN $2::date ELSE volta_em END WHERE caso_id = $4$q$, p_target)
                USING v_d->>'corretor_id', COALESCE(v_d->>'volta_em', ''), v_em, v_sid;
            ELSIF v_t IN ('visita_marcada', 'visita_feita', 'visita_nao_aconteceu', 'conversa_continuada', 'cliente_sem_resposta', 'cliente_respondeu') THEN
                EXECUTE format($q$UPDATE %s SET situacao_desde = CASE WHEN situacao <> $1 THEN $2 ELSE situacao_desde END, situacao = $1, volta_em = ($3)::date,
                        visitas = visitas + CASE WHEN $4 = 'visita_feita' THEN 1 ELSE 0 END,
                        sem_resposta_n = sem_resposta_n + CASE WHEN $4 = 'cliente_sem_resposta' THEN 1 ELSE 0 END,
                        respondeu_n = respondeu_n + CASE WHEN $4 = 'cliente_respondeu' THEN 1 ELSE 0 END WHERE caso_id = $5$q$, p_target)
                USING CASE v_t WHEN 'visita_marcada' THEN 'visita_marcada' WHEN 'visita_feita' THEN 'visitou' WHEN 'visita_nao_aconteceu' THEN 'com_corretor'
                              WHEN 'conversa_continuada' THEN 'conversando' WHEN 'cliente_sem_resposta' THEN 'sem_resposta' ELSE 'com_corretor' END,
                      v_em, v_d->>'volta_em', v_t, v_sid;
            ELSIF v_t = 'adiado' THEN
                EXECUTE format('UPDATE %s SET volta_em = ($1)::date WHERE caso_id = $2', p_target) USING v_d->>'volta_em', v_sid;
            ELSIF v_t = 'situacao_conferida' THEN
                EXECUTE format($q$UPDATE %s SET situacao_desde = CASE WHEN situacao <> $1 THEN $2 ELSE situacao_desde END, situacao = $1,
                        volta_em = NULLIF($3, '')::date, visitas = visitas + CASE WHEN $1 = 'visitou' THEN 1 ELSE 0 END,
                        corretor_id = COALESCE(NULLIF($5, '')::uuid, corretor_id) WHERE caso_id = $4$q$, p_target)
                USING v_d->>'situacao', v_em, COALESCE(v_d->>'volta_em', ''), v_sid, COALESCE(v_d->>'corretor_id', '');
            ELSIF v_t = 'caso_encerrado' THEN
                EXECUTE format($q$UPDATE %s SET terminal = true, encerramento = 'descartado', motivo_chave = NULLIF($1, ''),
                        situacao_desde = CASE WHEN situacao <> 'encerrado' THEN $2 ELSE situacao_desde END, situacao = 'encerrado', volta_em = NULL WHERE caso_id = $3$q$, p_target)
                USING COALESCE(v_d->>'motivo_chave', ''), v_em, v_sid;
            ELSIF v_t = 'caso_reaberto' THEN
                EXECUTE format($q$UPDATE %s SET terminal = false, encerramento = NULL, motivo_chave = NULL,
                        situacao_desde = CASE WHEN situacao <> $1 THEN $2 ELSE situacao_desde END, situacao = $1, volta_em = NULLIF($3, '')::date WHERE caso_id = $4$q$, p_target)
                USING v_d->>'situacao', v_em, COALESCE(v_d->>'volta_em', ''), v_sid;
            ELSIF v_t = 'proposta_vinculada' THEN
                EXECUTE format($q$UPDATE %s SET situacao_desde = CASE WHEN situacao <> 'proposta' THEN $1 ELSE situacao_desde END, situacao = 'proposta', volta_em = NULL WHERE caso_id = $2$q$, p_target)
                USING v_em, v_sid;
            ELSIF v_t = 'cliente_unificado' THEN
                EXECUTE format($q$UPDATE %s SET cliente_id = COALESCE(NULLIF($1, '')::uuid, cliente_id),
                        terminal = terminal OR COALESCE(($2)::boolean, false),
                        encerramento = CASE WHEN COALESCE(($2)::boolean, false) THEN 'unificado' ELSE encerramento END,
                        situacao_desde = CASE WHEN COALESCE(($2)::boolean, false) AND situacao <> 'encerrado' THEN $3 ELSE situacao_desde END,
                        volta_em = CASE WHEN COALESCE(($2)::boolean, false) THEN NULL ELSE volta_em END,
                        situacao = CASE WHEN COALESCE(($2)::boolean, false) THEN 'encerrado' ELSE situacao END WHERE caso_id = $4$q$, p_target)
                USING v_d->>'para_cliente_id', v_d->>'encerrar', v_em, v_sid;
            ELSIF v_t = 'pessoa_removida' THEN
                EXECUTE format($q$UPDATE %s SET terminal = true, encerramento = 'pessoa_removida', volta_em = NULL,
                        situacao_desde = CASE WHEN situacao <> 'encerrado' THEN $1 ELSE situacao_desde END, situacao = 'encerrado' WHERE caso_id = $2$q$, p_target)
                USING v_em, v_sid;
            END IF;
        END IF;
    END LOOP;
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.pre_venda_casos_apply(JSONB, REGCLASS) FROM PUBLIC, anon, authenticated;

CREATE OR REPLACE FUNCTION social_wiring.pre_venda_leads_apply(p_events JSONB, p_target REGCLASS) RETURNS VOID
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_e RECORD;
BEGIN
    FOR v_e IN SELECT e FROM jsonb_array_elements(p_events) AS e ORDER BY (e->>'global_position')::bigint LOOP
        IF v_e.e->>'event_type' IN ('lead_recebido', 'reentrada_registrada') AND COALESCE(v_e.e->'data'->>'lead_id', '') <> '' THEN
            EXECUTE format('INSERT INTO %s (org_id, lead_id, caso_id, criado_em) VALUES ($1, $2, $3, $4) ON CONFLICT (org_id, lead_id) DO NOTHING', p_target)
            USING (v_e.e->>'org_id')::uuid, (v_e.e->'data'->>'lead_id')::uuid, (v_e.e->>'stream_id')::uuid, (v_e.e->>'occurred_at')::timestamptz;
        END IF;
    END LOOP;
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.pre_venda_leads_apply(JSONB, REGCLASS) FROM PUBLIC, anon, authenticated;

-- Bind the two NEW sync projections to the pre_venda_caso stream. `record_access` is deliberately NOT touched.
SELECT social_wiring.es_register_projection('pre_venda_casos_idx', 'pre_venda_casos_apply', 'pre_venda_casos', ARRAY['pre_venda_caso']::text[], 'sync');
SELECT social_wiring.es_register_projection('pre_venda_leads_idx', 'pre_venda_leads_apply', 'pre_venda_leads', ARRAY['pre_venda_caso']::text[], 'sync');

-- ── pre_venda_dossie: mutable bodies the events refer to by id (profile, notes, next steps, reasons) ──────────────────
CREATE TABLE IF NOT EXISTS social_wiring.pre_venda_dossie (
    id            UUID        PRIMARY KEY,
    org_id        UUID        NOT NULL,
    caso_id       UUID        NOT NULL,
    tipo          TEXT        NOT NULL CHECK (tipo IN ('criterios','nota','passo','motivo')),
    corpo         JSONB       NOT NULL DEFAULT '{}'::jsonb CHECK (pg_column_size(corpo) <= 16000),
    criado_por    UUID,
    criado_em     TIMESTAMPTZ NOT NULL DEFAULT now(),
    atualizado_em TIMESTAMPTZ NOT NULL DEFAULT now()
);
COMMENT ON TABLE social_wiring.pre_venda_dossie IS 'tier:org';
REVOKE ALL ON social_wiring.pre_venda_dossie FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.pre_venda_dossie TO service_role;
ALTER TABLE social_wiring.pre_venda_dossie ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.pre_venda_dossie;
CREATE POLICY "service_role_bypass" ON social_wiring.pre_venda_dossie FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE INDEX IF NOT EXISTS idx_pre_venda_dossie_caso ON social_wiring.pre_venda_dossie (org_id, caso_id);

-- ── pre_venda_config: append-only per-org configuration (the latest version is the one in force; none = module OFF) ───
CREATE TABLE IF NOT EXISTS social_wiring.pre_venda_config (
    org_id         UUID        NOT NULL,
    versao         INTEGER     NOT NULL CHECK (versao >= 1),
    vigente_desde  TIMESTAMPTZ NOT NULL DEFAULT now(),
    conteudo       JSONB       NOT NULL CHECK (pg_column_size(conteudo) <= 200000),
    publicado_por  UUID,
    PRIMARY KEY (org_id, versao)
);
COMMENT ON TABLE social_wiring.pre_venda_config IS 'tier:org';
REVOKE ALL ON social_wiring.pre_venda_config FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT ON social_wiring.pre_venda_config TO service_role;
ALTER TABLE social_wiring.pre_venda_config ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.pre_venda_config;
CREATE POLICY "service_role_bypass" ON social_wiring.pre_venda_config FOR ALL TO service_role USING (true) WITH CHECK (true);

-- The latest configuration of every org (intake loop).
CREATE OR REPLACE FUNCTION social_wiring.pre_venda_config_vigente() RETURNS TABLE (org_id UUID, versao INTEGER, conteudo JSONB)
LANGUAGE sql STABLE
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
    SELECT DISTINCT ON (c.org_id) c.org_id, c.versao, c.conteudo FROM social_wiring.pre_venda_config c ORDER BY c.org_id, c.versao DESC;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.pre_venda_config_vigente() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.pre_venda_config_vigente() TO service_role;

-- ── pre_venda_papeis: who plays which working role of the module (coordenacao / gerencia); revoke = revoked_at ──
CREATE TABLE IF NOT EXISTS social_wiring.pre_venda_papeis (
    id          UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id      UUID        NOT NULL,
    user_id     UUID        NOT NULL,
    papel       TEXT        NOT NULL CHECK (papel IN ('coordenacao','gerencia')),
    granted_by  UUID,
    granted_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    revoked_at  TIMESTAMPTZ
);
COMMENT ON TABLE social_wiring.pre_venda_papeis IS 'tier:org';
REVOKE ALL ON social_wiring.pre_venda_papeis FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.pre_venda_papeis TO service_role;
ALTER TABLE social_wiring.pre_venda_papeis ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.pre_venda_papeis;
CREATE POLICY "service_role_bypass" ON social_wiring.pre_venda_papeis FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE UNIQUE INDEX IF NOT EXISTS uq_pre_venda_papeis_ativo ON social_wiring.pre_venda_papeis (org_id, user_id, papel) WHERE revoked_at IS NULL;

-- ── command idempotency ledger (24 h replay of the ORIGINAL response) ─────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS social_wiring.pre_venda_idempotencia (
    org_id    UUID        NOT NULL,
    user_id   TEXT        NOT NULL,
    chave     TEXT        NOT NULL,
    body_hash TEXT        NOT NULL,
    status    INTEGER     NOT NULL,
    resposta  JSONB       NOT NULL,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (org_id, user_id, chave)
);
COMMENT ON TABLE social_wiring.pre_venda_idempotencia IS 'tier:org';
REVOKE ALL ON social_wiring.pre_venda_idempotencia FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.pre_venda_idempotencia TO service_role;
ALTER TABLE social_wiring.pre_venda_idempotencia ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.pre_venda_idempotencia;
CREATE POLICY "service_role_bypass" ON social_wiring.pre_venda_idempotencia FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE INDEX IF NOT EXISTS idx_pre_venda_idempotencia_criado ON social_wiring.pre_venda_idempotencia (criado_em);

-- ── intake read: leads of the configured sources with NO case yet. BOTH created_at AND data_entrada must be on/after p_desde
--    (a backfill writes old leads with today's created_at; data_entrada keeps the submission date) so an old lead never opens a case.
CREATE OR REPLACE FUNCTION social_wiring.pre_venda_leads_pendentes(p_org UUID, p_desde TIMESTAMPTZ, p_fontes TEXT[], p_limite INTEGER)
RETURNS SETOF JSONB
LANGUAGE sql STABLE
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
    SELECT to_jsonb(l) || jsonb_build_object('origem_slug', s.slug)
      FROM social_wiring.leads l
      JOIN social_wiring.lead_sources s ON s.id = l.origem_id AND s.org_id = l.org_id
     WHERE l.org_id = p_org
       AND s.slug = ANY (p_fontes)
       AND l.created_at >= p_desde
       AND l.data_entrada >= (p_desde AT TIME ZONE 'UTC')::date
       AND NOT EXISTS (SELECT 1 FROM social_wiring.pre_venda_leads pl WHERE pl.org_id = l.org_id AND pl.lead_id = l.id)
     ORDER BY l.created_at ASC
     LIMIT GREATEST(1, LEAST(p_limite, 200));
$fn$;
REVOKE ALL ON FUNCTION social_wiring.pre_venda_leads_pendentes(UUID, TIMESTAMPTZ, TEXT[], INTEGER) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.pre_venda_leads_pendentes(UUID, TIMESTAMPTZ, TEXT[], INTEGER) TO service_role;
