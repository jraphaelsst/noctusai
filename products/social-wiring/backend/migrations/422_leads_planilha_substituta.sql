-- 422_leads_planilha_substituta.sql — the database replaces the "CONTROLE LEADS" spreadsheet (owner decisions 2026-12-11).
--
-- WHAT THIS ADDS (all additive, forward-only, idempotent; nothing is dropped):
--  1. `lead_atendentes` + `lead_atendente_aliases` — WHO made the first contact, a dimension like `lead_corretores`. Names are DATA
--     (rows written through the API), never seeded here.
--  2. `leads` gets `atendente_id/atendente_raw`, `transacao` (venda|locacao) and `temperatura` (frio|morno|quente); `anuncio_tier`
--     learns `triplo_destaque`. The CANAL is the existing `origem_id` -> `lead_sources` (the API names it `canal`).
--  3. Data fix: the paid-traffic canal. SENSEYS (the agency's paid Google/Instagram traffic) and the Meta lead-ads flow are ONE canal:
--     slug `meta-lead-ads`, label "Tráfego pago". Aliases and leads that pointed at `senseys` move to it (only in orgs that have both).
--  4. Reports as first-class dated rows: `lead_relatorios` (a run; payload FROZEN), `lead_relatorio_eventos` (append-only log),
--     `lead_relatorio_config` (per-org switches + recipients; ships OFF).
--  5. `lead_fechamento_referencia` — the hand-made FECHAMENTO / RESUMO figures read from the workbook, kept ONLY to reconcile the
--     computed closing against them (never a source of the reports).
--  6. Two read views: `vw_lead_processo_venda` (sale process -> case -> lead, folded from the event log) and `vw_lead_funil`
--     (one row per lead: visits, proposals, sales). Aggregation happens over these, in one paged read, not per-lead calls.
--
-- Measurable by design: a report run carries (kind, period, filters, generated_at, actor, origin) and its computed payload frozen;
-- every lifecycle change (generated, delivered per channel, delivery failed, config changed) is an append-only event row.
-- Access tier: every new table is `tier:org`, service-role only (the API is the door; nothing is exposed to `authenticated`).
SET search_path = social_wiring, public;

-- ── 1. atendentes ──────────────────────────────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS social_wiring.lead_atendentes (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id      UUID NOT NULL,
    nome        TEXT NOT NULL,
    nome_norm   TEXT NOT NULL,
    cor         TEXT,
    ativo       BOOLEAN NOT NULL DEFAULT true,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ,
    UNIQUE (org_id, nome_norm)
);
COMMENT ON TABLE social_wiring.lead_atendentes IS 'tier:org';

CREATE TABLE IF NOT EXISTS social_wiring.lead_atendente_aliases (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id        UUID NOT NULL,
    alias         TEXT NOT NULL,
    alias_norm    TEXT NOT NULL,
    atendente_id  UUID NOT NULL REFERENCES social_wiring.lead_atendentes(id) ON DELETE CASCADE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (org_id, alias_norm)
);
COMMENT ON TABLE social_wiring.lead_atendente_aliases IS 'tier:org';
CREATE INDEX IF NOT EXISTS idx_sw_lead_atendente_aliases_atendente
    ON social_wiring.lead_atendente_aliases (org_id, atendente_id);

-- ── 2. leads: the spreadsheet's new columns ────────────────────────────────────────────────────────────────────────────
ALTER TABLE social_wiring.leads
    ADD COLUMN IF NOT EXISTS atendente_id  UUID REFERENCES social_wiring.lead_atendentes(id) ON DELETE SET NULL,
    ADD COLUMN IF NOT EXISTS atendente_raw TEXT,
    ADD COLUMN IF NOT EXISTS transacao     TEXT,
    ADD COLUMN IF NOT EXISTS temperatura   TEXT;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'leads_transacao_check') THEN
        ALTER TABLE social_wiring.leads ADD CONSTRAINT leads_transacao_check
            CHECK (transacao IS NULL OR transacao IN ('venda', 'locacao'));
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'leads_temperatura_check') THEN
        ALTER TABLE social_wiring.leads ADD CONSTRAINT leads_temperatura_check
            CHECK (temperatura IS NULL OR temperatura IN ('frio', 'morno', 'quente'));
    END IF;
END $$;

-- `anuncio_tier` CHECK was declared inline (auto-named): find it by definition, replace it with the 4-plan vocabulary.
DO $$
DECLARE
    r RECORD;
BEGIN
    FOR r IN
        SELECT con.conname
        FROM pg_constraint con
        JOIN pg_class rel ON rel.oid = con.conrelid
        JOIN pg_namespace nsp ON nsp.oid = rel.relnamespace
        WHERE nsp.nspname = 'social_wiring' AND rel.relname = 'leads' AND con.contype = 'c'
          AND pg_get_constraintdef(con.oid) LIKE '%anuncio_tier%'
    LOOP
        EXECUTE format('ALTER TABLE social_wiring.leads DROP CONSTRAINT IF EXISTS %I', r.conname);
    END LOOP;
    ALTER TABLE social_wiring.leads ADD CONSTRAINT leads_anuncio_tier_check
        CHECK (anuncio_tier IS NULL OR anuncio_tier IN ('simples', 'destaque', 'super_destaque', 'triplo_destaque'));
END $$;

CREATE INDEX IF NOT EXISTS idx_sw_leads_org_atendente ON social_wiring.leads (org_id, atendente_id) WHERE atendente_id IS NOT NULL;
-- the importer's merge lookup: Meta/portal rows by phone (dedupe against a spreadsheet row, same phone +- 1 day)
CREATE INDEX IF NOT EXISTS idx_sw_leads_org_contato_norm_data
    ON social_wiring.leads (org_id, contato_norm, data_entrada) WHERE contato_norm IS NOT NULL;

-- ── 3. paid-traffic canal: SENSEYS + Meta lead ads are ONE canal ──────────────────────────────────────────────────────
UPDATE social_wiring.lead_sources SET label = 'Tráfego pago', categoria = 'social', updated_at = now()
 WHERE slug = 'meta-lead-ads' AND label <> 'Tráfego pago';

UPDATE social_wiring.lead_source_aliases a
   SET source_id = m.id
  FROM social_wiring.lead_sources s, social_wiring.lead_sources m
 WHERE a.source_id = s.id AND s.slug = 'senseys' AND m.org_id = s.org_id AND m.slug = 'meta-lead-ads';

UPDATE social_wiring.leads l
   SET origem_id = m.id
  FROM social_wiring.lead_sources s, social_wiring.lead_sources m
 WHERE l.origem_id = s.id AND s.slug = 'senseys' AND m.org_id = s.org_id AND m.slug = 'meta-lead-ads';

-- ── 4. reports ─────────────────────────────────────────────────────────────────────────────────────────────────────────
-- A report run is a dated fact. The payload is computed ONCE and frozen: a past report never changes when the leads or sales it
-- counted are later edited (the guard trigger below refuses the update).
CREATE TABLE IF NOT EXISTS social_wiring.lead_relatorios (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id          UUID NOT NULL,
    kind            TEXT NOT NULL CHECK (kind IN ('semanal', 'mensal', 'personalizado')),
    periodo_inicio  DATE NOT NULL,
    periodo_fim     DATE NOT NULL,
    filtros         JSONB NOT NULL DEFAULT '{}'::jsonb,
    payload         JSONB NOT NULL,
    payload_versao  INTEGER NOT NULL DEFAULT 1,
    origem          TEXT NOT NULL CHECK (origem IN ('agendado', 'manual')),
    gerado_por      UUID,
    gerado_em       TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT lead_relatorios_periodo_ordenado CHECK (periodo_fim >= periodo_inicio)
);
COMMENT ON TABLE social_wiring.lead_relatorios IS 'tier:org';
-- one scheduled run per org/kind/period: a re-fire of the job (restart, misfire) finds it and does nothing
CREATE UNIQUE INDEX IF NOT EXISTS uq_sw_lead_relatorios_agendado
    ON social_wiring.lead_relatorios (org_id, kind, periodo_inicio, periodo_fim) WHERE kind IN ('semanal', 'mensal');
CREATE INDEX IF NOT EXISTS idx_sw_lead_relatorios_org_gerado ON social_wiring.lead_relatorios (org_id, gerado_em DESC);

CREATE OR REPLACE FUNCTION social_wiring.lead_relatorios_congelado() RETURNS TRIGGER
LANGUAGE plpgsql SET search_path = pg_catalog, social_wiring, pg_temp AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'lead_relatorios: um relatório gerado não é apagado';
    END IF;
    RAISE EXCEPTION 'lead_relatorios: o conteúdo de um relatório gerado é congelado (gere outro)';
END $$;
DROP TRIGGER IF EXISTS trg_lead_relatorios_congelado ON social_wiring.lead_relatorios;
CREATE TRIGGER trg_lead_relatorios_congelado BEFORE UPDATE OR DELETE ON social_wiring.lead_relatorios
    FOR EACH ROW EXECUTE FUNCTION social_wiring.lead_relatorios_congelado();

-- Append-only log: generated, delivered per channel, delivery skipped/failed, config changed. `run_id` NULL = a config event.
CREATE TABLE IF NOT EXISTS social_wiring.lead_relatorio_eventos (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id       UUID NOT NULL,
    run_id       UUID REFERENCES social_wiring.lead_relatorios(id),
    event_type   TEXT NOT NULL CHECK (event_type IN (
                   'relatorio_gerado', 'entrega_whatsapp', 'entrega_email', 'entrega_ignorada', 'entrega_falhou', 'config_alterada')),
    canal        TEXT CHECK (canal IS NULL OR canal IN ('whatsapp', 'email')),
    resultado    TEXT,
    actor_kind   TEXT NOT NULL DEFAULT 'sistema' CHECK (actor_kind IN ('sistema', 'usuario')),
    actor_id     UUID,
    data         JSONB NOT NULL DEFAULT '{}'::jsonb,
    occurred_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
COMMENT ON TABLE social_wiring.lead_relatorio_eventos IS 'tier:org';
CREATE INDEX IF NOT EXISTS idx_sw_lead_relatorio_eventos_run ON social_wiring.lead_relatorio_eventos (run_id, occurred_at);
CREATE INDEX IF NOT EXISTS idx_sw_lead_relatorio_eventos_org ON social_wiring.lead_relatorio_eventos (org_id, occurred_at DESC);

CREATE OR REPLACE FUNCTION social_wiring.lead_relatorio_eventos_append_only() RETURNS TRIGGER
LANGUAGE plpgsql SET search_path = pg_catalog, social_wiring, pg_temp AS $$
BEGIN
    RAISE EXCEPTION 'lead_relatorio_eventos é append-only';
END $$;
DROP TRIGGER IF EXISTS trg_lead_relatorio_eventos_append_only ON social_wiring.lead_relatorio_eventos;
CREATE TRIGGER trg_lead_relatorio_eventos_append_only BEFORE UPDATE OR DELETE ON social_wiring.lead_relatorio_eventos
    FOR EACH ROW EXECUTE FUNCTION social_wiring.lead_relatorio_eventos_append_only();

CREATE TABLE IF NOT EXISTS social_wiring.lead_relatorio_config (
    org_id             UUID PRIMARY KEY,
    semanal_ativo      BOOLEAN NOT NULL DEFAULT false,
    mensal_ativo       BOOLEAN NOT NULL DEFAULT false,
    entregar_whatsapp  BOOLEAN NOT NULL DEFAULT true,
    entregar_email     BOOLEAN NOT NULL DEFAULT false,
    emails             TEXT[] NOT NULL DEFAULT '{}'::text[],
    atualizado_em      TIMESTAMPTZ NOT NULL DEFAULT now(),
    atualizado_por     UUID
);
COMMENT ON TABLE social_wiring.lead_relatorio_config IS 'tier:org';

-- ── 5. reference figures from the hand-made tabs (reconciliation only) ─────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS social_wiring.lead_fechamento_referencia (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id           UUID NOT NULL,
    ano              SMALLINT NOT NULL,
    mes              SMALLINT NOT NULL CHECK (mes BETWEEN 1 AND 12),
    tipo             TEXT NOT NULL CHECK (tipo IN ('leads', 'vendas')),
    origem_id        UUID REFERENCES social_wiring.lead_sources(id) ON DELETE SET NULL,
    origem_raw       TEXT NOT NULL,
    quantidade       INTEGER NOT NULL,
    source_sheet     TEXT NOT NULL,
    import_batch_id  UUID REFERENCES social_wiring.lead_import_batches(id) ON DELETE SET NULL,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (org_id, source_sheet, tipo, ano, mes, origem_raw)
);
COMMENT ON TABLE social_wiring.lead_fechamento_referencia IS 'tier:org';
CREATE INDEX IF NOT EXISTS idx_sw_lead_fechamento_ref_periodo ON social_wiring.lead_fechamento_referencia (org_id, ano, mes);

-- ── 6. read views ──────────────────────────────────────────────────────────────────────────────────────────────────────
-- Sale process -> case -> lead, folded from the event log (never a copy of it): the proposal event names the property and the value,
-- the case's `proposta_vinculada` event names the process, the LAST terminal-or-reopen event says whether the sale is concluded NOW.
-- A "sale" is a process concluded (`processo_encerrado`) and not reopened: the platform's own definition (processos/metricas.py).
CREATE OR REPLACE VIEW social_wiring.vw_lead_processo_venda WITH (security_invoker = true) AS
WITH vinc AS (
    SELECT DISTINCT ON (e.org_id, (e.data->>'processo_id'))
           e.org_id, e.stream_id AS caso_id, (e.data->>'processo_id')::uuid AS processo_id
      FROM social_wiring.es_events e
     WHERE e.stream_type = 'pre_venda_caso' AND e.event_type = 'proposta_vinculada' AND e.data ? 'processo_id'
     ORDER BY e.org_id, (e.data->>'processo_id'), e.version
), proc AS (
    SELECT e.org_id, e.stream_id AS processo_id,
           min(e.occurred_at) FILTER (WHERE e.event_type = 'proposta_registrada') AS proposta_em,
           (array_agg(e.data->>'imovel_codigo' ORDER BY e.version) FILTER (WHERE e.event_type = 'proposta_registrada'))[1] AS imovel_codigo,
           (array_agg((e.data->'composicao'->>'valor_proposto_centavos')::bigint ORDER BY e.version DESC)
              FILTER (WHERE jsonb_typeof(e.data->'composicao') = 'object' AND (e.data->'composicao') ? 'valor_proposto_centavos'))[1] AS valor_centavos
      FROM social_wiring.es_events e
     WHERE e.stream_type = 'processo_venda'
     GROUP BY e.org_id, e.stream_id
), ult AS (
    SELECT DISTINCT ON (e.org_id, e.stream_id) e.org_id, e.stream_id AS processo_id, e.event_type, e.occurred_at
      FROM social_wiring.es_events e
     WHERE e.stream_type = 'processo_venda'
       AND e.event_type IN ('processo_encerrado', 'processo_cancelado', 'proposta_recusada', 'proposta_desistida', 'proposta_preterida', 'processo_reaberto')
     ORDER BY e.org_id, e.stream_id, e.version DESC
), primeiro_lead AS (
    SELECT DISTINCT ON (pl.org_id, pl.caso_id) pl.org_id, pl.caso_id, pl.lead_id
      FROM social_wiring.pre_venda_leads pl
     ORDER BY pl.org_id, pl.caso_id, pl.criado_em
)
SELECT v.org_id, v.processo_id, v.caso_id, pl.lead_id, p.imovel_codigo, p.valor_centavos, p.proposta_em,
       CASE WHEN u.event_type = 'processo_encerrado' THEN u.occurred_at END AS encerrado_em
  FROM vinc v
  JOIN proc p ON p.org_id = v.org_id AND p.processo_id = v.processo_id
  LEFT JOIN ult u ON u.org_id = v.org_id AND u.processo_id = v.processo_id
  LEFT JOIN primeiro_lead pl ON pl.org_id = v.org_id AND pl.caso_id = v.caso_id;

-- One row per lead with how far it went. Progress (visits / proposals / sales) is carried by the FIRST lead of a case only, so a
-- person who came in twice is not counted twice down the funnel.
CREATE OR REPLACE VIEW social_wiring.vw_lead_funil WITH (security_invoker = true) AS
WITH primeiro_lead AS (
    SELECT DISTINCT ON (pl.org_id, pl.caso_id) pl.org_id, pl.caso_id, pl.lead_id
      FROM social_wiring.pre_venda_leads pl
     ORDER BY pl.org_id, pl.caso_id, pl.criado_em
), por_caso AS (
    SELECT org_id, caso_id, count(*)::int AS propostas, count(encerrado_em)::int AS vendas,
           min(encerrado_em) AS primeira_venda_em,
           COALESCE(sum(valor_centavos) FILTER (WHERE encerrado_em IS NOT NULL), 0)::bigint AS valor_vendido_centavos
      FROM social_wiring.vw_lead_processo_venda
     GROUP BY org_id, caso_id
)
SELECT l.org_id, l.id AS lead_id, l.data_entrada, l.origem_id, l.atendente_id, l.corretor_id, l.transacao, l.tipo_lead, l.temperatura,
       l.anuncio_tier, l.codigo_imovel,
       (c.visitas > 0) AS visitou, COALESCE(pc.propostas, 0) AS propostas, COALESCE(pc.vendas, 0) AS vendas,
       pc.primeira_venda_em, COALESCE(pc.valor_vendido_centavos, 0) AS valor_vendido_centavos
  FROM social_wiring.leads l
  LEFT JOIN primeiro_lead pl ON pl.org_id = l.org_id AND pl.lead_id = l.id
  LEFT JOIN social_wiring.pre_venda_casos c ON c.org_id = l.org_id AND c.caso_id = pl.caso_id
  LEFT JOIN por_caso pc ON pc.org_id = l.org_id AND pc.caso_id = pl.caso_id;

-- ── grants / RLS: service-role only (the API is the door) ──────────────────────────────────────────────────────────────
REVOKE ALL ON social_wiring.lead_atendentes FROM PUBLIC, anon, authenticated;
REVOKE ALL ON social_wiring.lead_atendente_aliases FROM PUBLIC, anon, authenticated;
REVOKE ALL ON social_wiring.lead_relatorios FROM PUBLIC, anon, authenticated;
REVOKE ALL ON social_wiring.lead_relatorio_eventos FROM PUBLIC, anon, authenticated;
REVOKE ALL ON social_wiring.lead_relatorio_config FROM PUBLIC, anon, authenticated;
REVOKE ALL ON social_wiring.lead_fechamento_referencia FROM PUBLIC, anon, authenticated;
REVOKE ALL ON social_wiring.vw_lead_processo_venda FROM PUBLIC, anon, authenticated;
REVOKE ALL ON social_wiring.vw_lead_funil FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.lead_atendentes TO service_role;
GRANT ALL ON social_wiring.lead_atendente_aliases TO service_role;
GRANT ALL ON social_wiring.lead_relatorios TO service_role;
GRANT ALL ON social_wiring.lead_relatorio_eventos TO service_role;
GRANT ALL ON social_wiring.lead_relatorio_config TO service_role;
GRANT ALL ON social_wiring.lead_fechamento_referencia TO service_role;
GRANT SELECT ON social_wiring.vw_lead_processo_venda TO service_role;
GRANT SELECT ON social_wiring.vw_lead_funil TO service_role;

DO $$
DECLARE t TEXT;
BEGIN
    FOREACH t IN ARRAY ARRAY['lead_atendentes', 'lead_atendente_aliases', 'lead_relatorios', 'lead_relatorio_eventos',
                             'lead_relatorio_config', 'lead_fechamento_referencia']
    LOOP
        EXECUTE format('ALTER TABLE social_wiring.%I ENABLE ROW LEVEL SECURITY', t);
        EXECUTE format('DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.%I', t);
        EXECUTE format('CREATE POLICY "service_role_bypass" ON social_wiring.%I FOR ALL TO service_role USING (true) WITH CHECK (true)', t);
    END LOOP;
END $$;
