-- ============================================================================
-- Migration 407 · social_wiring: pre_venda (lead-to-proposal cases, screen label "Atendimentos") -- ships OFF
-- ============================================================================
-- Contract products/social-wiring/projects/pre-venda-CONTRACT.md. Needs 394 (event store). FORWARD-ONLY, IDEMPOTENT, backward-compatible with the
-- previous image (only NEW objects; nothing existing is altered; the existing `record_access` projection is NOT re-registered: es_register_projection
-- replaces `stream_types` on conflict, so reusing its name would drop `processo_venda`). Tier: every table is `tier:org`, RLS on, SERVICE-ROLE ONLY
-- (REVOKE from PUBLIC/anon/authenticated): the assistant BFF reaches it through /api/assistant/pre-venda (tier service).
--
-- Truth = the event store stream `pre_venda_caso/<id>`. Below: (a) two sync projections written INSIDE es_append (the case index and the
-- lead->case map), (b) mutable text/criteria bodies (events carry ids and enums, never free text or PII), (c) the append-only per-org
-- configuration (data: scripts, deadlines, reasons, intake switch), (d) role grants, (e) the command idempotency ledger.
-- One open case per person: partial unique index on (org_id, cliente_id) WHERE NOT terminal; a violation makes es_append refuse (projection_failed).
-- Metrics enabled: leads por fonte e dia · tempo ate o primeiro contato · funil por etapa (event diffs) · taxa de resposta · devolucoes e recusas por
-- corretor · motivos de descarte · reentradas · cobrancas do cliente · casos por tipo de contato (fora do funil: fornecedor/outro).
-- measurable: pre_venda_casos is a projection of the event log (the log IS the append-only history); pre_venda_dossie/papeis are mutable bodies and
-- grants whose changes are events (text ids) or revoked_at rows; pre_venda_config and pre_venda_idempotencia are append-only.
SET search_path = social_wiring, public;

-- ── pre_venda_casos: sync projection (one row per case; enumerates the queues) ───────────────────────────────────────
CREATE TABLE IF NOT EXISTS social_wiring.pre_venda_casos (
    org_id              UUID        NOT NULL,
    caso_id             UUID        NOT NULL PRIMARY KEY,
    cliente_id          UUID,
    etapa               TEXT        NOT NULL,
    com_quem            TEXT        NOT NULL,
    corretor_user_id    UUID,
    fonte               TEXT,
    imovel_codigo       TEXT,
    entrou_em           TIMESTAMPTZ NOT NULL,
    topo_em             TIMESTAMPTZ NOT NULL,
    etapa_desde         TIMESTAMPTZ NOT NULL,
    posse_desde         TIMESTAMPTZ NOT NULL,
    primeiro_contato_em TIMESTAMPTZ,
    tipo_contato        TEXT CHECK (tipo_contato IS NULL OR tipo_contato IN ('comprador','parceria','proprietario','fornecedor','outro')),
    temperatura         TEXT CHECK (temperatura IS NULL OR temperatura IN ('quente','morno','frio')),
    reentradas          INTEGER     NOT NULL DEFAULT 0,
    cobranca_desde      TIMESTAMPTZ,
    descarte_pendente   BOOLEAN     NOT NULL DEFAULT false,
    retorno_em          DATE,
    terminal            BOOLEAN     NOT NULL DEFAULT false,
    encerramento        TEXT CHECK (encerramento IS NULL OR encerramento IN ('descartado','nao_e_lead','unificado','pessoa_removida')),
    caso_anterior_id    UUID,
    versao              INTEGER     NOT NULL DEFAULT 0,
    atualizado_em       TIMESTAMPTZ NOT NULL
);
COMMENT ON TABLE social_wiring.pre_venda_casos IS 'tier:org';
REVOKE ALL ON social_wiring.pre_venda_casos FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.pre_venda_casos TO service_role;
ALTER TABLE social_wiring.pre_venda_casos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.pre_venda_casos;
CREATE POLICY "service_role_bypass" ON social_wiring.pre_venda_casos FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE UNIQUE INDEX IF NOT EXISTS uq_pre_venda_casos_aberto_por_pessoa ON social_wiring.pre_venda_casos (org_id, cliente_id) WHERE NOT terminal AND cliente_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_pre_venda_casos_org_topo ON social_wiring.pre_venda_casos (org_id, topo_em DESC);
CREATE INDEX IF NOT EXISTS idx_pre_venda_casos_org_corretor ON social_wiring.pre_venda_casos (org_id, corretor_user_id) WHERE corretor_user_id IS NOT NULL;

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
            EXECUTE format($q$INSERT INTO %s (org_id, caso_id, cliente_id, etapa, com_quem, fonte, imovel_codigo, entrou_em, topo_em, etapa_desde, posse_desde,
                                              caso_anterior_id, versao, atualizado_em)
                VALUES ($1, $2, $3, 'novo', 'primeiro_contato', $4, $5, $6, $6, $7, $7, $8, $9, $7) ON CONFLICT (caso_id) DO NOTHING$q$, p_target)
            USING (v_e.e->>'org_id')::uuid, v_sid, NULLIF(v_d->>'cliente_id', '')::uuid, v_d->>'fonte', v_d->>'imovel_codigo',
                  COALESCE(NULLIF(v_d->>'entrou_em', '')::timestamptz, v_em), v_em, NULLIF(v_d->>'caso_anterior_id', '')::uuid, v_ver;
        ELSIF v_t = 'reentrada_registrada' THEN
            EXECUTE format('UPDATE %s SET reentradas = reentradas + 1, topo_em = $1, versao = GREATEST(versao, $2), atualizado_em = $1 WHERE caso_id = $3', p_target)
            USING v_em, v_ver, v_sid;
        ELSE
            EXECUTE format('UPDATE %s SET versao = GREATEST(versao, $1), atualizado_em = $2 WHERE caso_id = $3', p_target) USING v_ver, v_em, v_sid;
            IF v_t = 'contato_registrado' THEN
                EXECUTE format($q$UPDATE %s SET primeiro_contato_em = COALESCE(primeiro_contato_em, $1), cobranca_desde = NULL,
                        etapa = CASE WHEN $2 = 'respondeu' AND etapa = 'novo' THEN 'em_conversa' ELSE etapa END,
                        etapa_desde = CASE WHEN $2 = 'respondeu' AND etapa = 'novo' THEN $1 ELSE etapa_desde END WHERE caso_id = $3$q$, p_target)
                USING v_em, v_d->>'resultado', v_sid;
            ELSIF v_t = 'etapa_definida' THEN
                EXECUTE format('UPDATE %s SET etapa = $1, etapa_desde = $2, retorno_em = NULLIF($3, '''')::date WHERE caso_id = $4', p_target)
                USING v_d->>'para', v_em, v_d->>'retorno_em', v_sid;
            ELSIF v_t = 'encaminhado_ao_coordenador' THEN
                EXECUTE format('UPDATE %s SET com_quem = ''coordenacao'', posse_desde = $1, temperatura = COALESCE(NULLIF($2, ''''), temperatura) WHERE caso_id = $3', p_target)
                USING v_em, v_d->>'temperatura', v_sid;
            ELSIF v_t = 'devolvido_ao_primeiro_contato' THEN
                EXECUTE format('UPDATE %s SET com_quem = ''primeiro_contato'', posse_desde = $1 WHERE caso_id = $2', p_target) USING v_em, v_sid;
            ELSIF v_t = 'corretor_designado' THEN
                EXECUTE format('UPDATE %s SET com_quem = ''corretor_pendente'', corretor_user_id = $1, posse_desde = $2, cobranca_desde = NULL WHERE caso_id = $3', p_target)
                USING (v_d->>'user_id')::uuid, v_em, v_sid;
            ELSIF v_t = 'corretor_aceitou' THEN
                EXECUTE format('UPDATE %s SET com_quem = ''corretor'', posse_desde = $1 WHERE caso_id = $2', p_target) USING v_em, v_sid;
            ELSIF v_t IN ('corretor_recusou', 'lead_devolvido') THEN
                EXECUTE format('UPDATE %s SET com_quem = ''coordenacao'', corretor_user_id = NULL, posse_desde = $1 WHERE caso_id = $2', p_target) USING v_em, v_sid;
            ELSIF v_t = 'visita_agendada' THEN
                EXECUTE format('UPDATE %s SET etapa = ''visitas'', etapa_desde = $1 WHERE caso_id = $2', p_target) USING v_em, v_sid;
            ELSIF v_t = 'descarte_sugerido' THEN
                EXECUTE format('UPDATE %s SET descarte_pendente = true WHERE caso_id = $1', p_target) USING v_sid;
            ELSIF v_t = 'descarte_recusado' THEN
                EXECUTE format('UPDATE %s SET descarte_pendente = false WHERE caso_id = $1', p_target) USING v_sid;
            ELSIF v_t = 'descarte_confirmado' THEN
                EXECUTE format($q$UPDATE %s SET terminal = true, encerramento = COALESCE(NULLIF($1, ''), 'descartado'), etapa = 'descartado', etapa_desde = $2,
                        descarte_pendente = false WHERE caso_id = $3$q$, p_target)
                USING v_d->>'desfecho', v_em, v_sid;
            ELSIF v_t = 'caso_reaberto' THEN
                EXECUTE format($q$UPDATE %s SET terminal = false, encerramento = NULL, etapa = 'em_conversa', etapa_desde = $1, com_quem = 'coordenacao',
                        posse_desde = $1 WHERE caso_id = $2$q$, p_target)
                USING v_em, v_sid;
            ELSIF v_t = 'proposta_vinculada' THEN
                EXECUTE format('UPDATE %s SET etapa = ''proposta'', etapa_desde = $1 WHERE caso_id = $2', p_target) USING v_em, v_sid;
            ELSIF v_t = 'proposta_desfeita' THEN
                EXECUTE format($q$UPDATE %s SET etapa = 'visitas', etapa_desde = $1 WHERE caso_id = $2 AND etapa = 'proposta' AND COALESCE(($3)::boolean, false)$q$, p_target)
                USING v_em, v_sid, v_d->>'ultimo';
            ELSIF v_t = 'contato_classificado' THEN
                EXECUTE format('UPDATE %s SET tipo_contato = $1 WHERE caso_id = $2', p_target) USING v_d->>'para', v_sid;
            ELSIF v_t = 'cliente_cobrou_retorno' THEN
                EXECUTE format('UPDATE %s SET cobranca_desde = $1 WHERE caso_id = $2', p_target) USING v_em, v_sid;
            ELSIF v_t = 'cliente_unificado' THEN
                EXECUTE format($q$UPDATE %s SET cliente_id = COALESCE(NULLIF($1, '')::uuid, cliente_id),
                        terminal = terminal OR COALESCE(($2)::boolean, false),
                        encerramento = CASE WHEN COALESCE(($2)::boolean, false) THEN 'unificado' ELSE encerramento END WHERE caso_id = $3$q$, p_target)
                USING v_d->>'para_cliente_id', v_d->>'encerrar', v_sid;
            ELSIF v_t = 'pessoa_removida' THEN
                EXECUTE format('UPDATE %s SET terminal = true, encerramento = ''pessoa_removida'' WHERE caso_id = $1', p_target) USING v_sid;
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

-- ── pre_venda_dossie: mutable bodies the events refer to by id (criteria, hand-off summary, reasons) ──────────────────
CREATE TABLE IF NOT EXISTS social_wiring.pre_venda_dossie (
    id            UUID        PRIMARY KEY,
    org_id        UUID        NOT NULL,
    caso_id       UUID        NOT NULL,
    tipo          TEXT        NOT NULL CHECK (tipo IN ('criterios','resumo','motivo')),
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

-- ── pre_venda_papeis: who plays which role of the module (primeiro_contato / coordenacao / gerencia); revoke = revoked_at ──
CREATE TABLE IF NOT EXISTS social_wiring.pre_venda_papeis (
    id          UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id      UUID        NOT NULL,
    user_id     UUID        NOT NULL,
    papel       TEXT        NOT NULL CHECK (papel IN ('primeiro_contato','coordenacao','gerencia')),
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
