-- 434 -- the EMPRESA box (its own cadastro, sócios and documents) and who takes part in which sale (owner decisions 2026-12-16).
-- Owner: "every document lives in ONE box by subject: PESSOA, IMÓVEL, NEGOCIAÇÃO, EMPRESA"; "empresas associated to each person, in their own
-- cadastro; empresa and sócios have their own documentation and document numbers"; "a person can be married to X in sale Z and to Y in sale W".
-- The company box already exists (167: `empresas`, `cliente_empresa_participacoes`, `empresa_documentos`): this migration completes it, never a
-- second one (decision D-sw-participantes-conjuges-empresas-001):
--   * `empresas.inscricao_estadual` / `inscricao_municipal` / `nire` -- the company's own document numbers (digits/letters only; the address
--     stays OUT by the owner's 2026-09-24 cut, twice confirmed);
--   * `cliente_empresa_participacoes.papeis` (sócio, administrador, representante legal; at least one) + `ate` (the link's end; `desde` exists);
--   * `empresa_documentos.tipo_documento` widened: contrato social, alteração contratual, certidões of the company, its procuração;
--   * `empresa_eventos` -- append-only (by PRIVILEGE): every change of a sócio / representante (`socio_vinculado`, `socio_alterado`,
--     `socio_desvinculado`), written by `empresa_socio_registrar` / `empresa_socio_desvincular` in the SAME transaction as the row;
--   * `processo_envolvidos` -- a SYNC projection of the `processo_venda` stream (es_append's transaction): one row per participant in force
--     (papel, pessoa|empresa, whose spouse / procurador / representante, side). The Python twin is
--     `app/modules/processos/envolvidos.aplicar_projecao` (`test_envolvidos::test_ac_ev7_*` feeds both the same events). Backfilled here from
--     the stream (the legacy `parte_vinculada_ao_lead` facts read as comprador / vendedor).
-- Safe order: apply BEFORE the image (the N-1 image never reads any of it; the new image reads `processo_envolvidos` only for the person's
-- history and the suggestions, an empty table reads "no other sale"). Additive only (columns with defaults, a widened CHECK, new tables,
-- functions, one projection registration). Idempotent.
-- access tier: every table `org` (the org's staff through the backend; never public). Writes only through the backend (service role).
-- measurable: "how many companies take part in sales, with which representatives", "sócio changes by who and when", "sales per person by role",
--   "spouses recorded per sale" (the projection), the funnel of the qualification stage.
SET search_path = social_wiring, public;
SET LOCAL lock_timeout = '5s';

DO $guard$
BEGIN
  IF to_regclass('social_wiring.empresas') IS NULL OR to_regclass('social_wiring.cliente_empresa_participacoes') IS NULL THEN
    RAISE EXCEPTION 'this migration requires 167 (empresas) -- apply it first';
  END IF;
  IF to_regprocedure('social_wiring.es_register_projection(text, text, text, text[], text)') IS NULL THEN
    RAISE EXCEPTION 'this migration requires 394 (event store) -- apply it first';
  END IF;
  IF to_regprocedure('public.current_org_id_for(text)') IS NULL THEN
    RAISE EXCEPTION 'this migration requires public.current_org_id_for(text) (core migration 070) -- apply core first';
  END IF;
END
$guard$;

-- ── 1. the company's own document numbers ──────────────────────────────────
ALTER TABLE social_wiring.empresas ADD COLUMN IF NOT EXISTS inscricao_estadual TEXT;
ALTER TABLE social_wiring.empresas ADD COLUMN IF NOT EXISTS inscricao_municipal TEXT;
ALTER TABLE social_wiring.empresas ADD COLUMN IF NOT EXISTS nire TEXT;
DO $ck$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'empresas_numeros_shape') THEN
    ALTER TABLE social_wiring.empresas ADD CONSTRAINT empresas_numeros_shape CHECK (
        (inscricao_estadual IS NULL OR inscricao_estadual ~ '^([0-9A-Z]{2,20}|ISENTO)$')
        AND (inscricao_municipal IS NULL OR inscricao_municipal ~ '^[0-9A-Z]{2,20}$')
        AND (nire IS NULL OR nire ~ '^[0-9]{11}$'));
  END IF;
END
$ck$;
COMMENT ON COLUMN social_wiring.empresas.inscricao_estadual IS 'IE, digits/letters only, or ISENTO. Shape-only CHECK; the backend validates.';
COMMENT ON COLUMN social_wiring.empresas.inscricao_municipal IS 'IM (CCM in São Paulo), digits/letters only.';
COMMENT ON COLUMN social_wiring.empresas.nire IS 'NIRE of the Junta Comercial (11 digits).';

-- ── 2. sócios / administradores / representantes: roles and the end of the link ──
ALTER TABLE social_wiring.cliente_empresa_participacoes ADD COLUMN IF NOT EXISTS papeis TEXT[] NOT NULL DEFAULT ARRAY['socio']::text[];
ALTER TABLE social_wiring.cliente_empresa_participacoes ADD COLUMN IF NOT EXISTS ate DATE;
DO $ck$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'cliente_empresa_participacoes_papeis_check') THEN
    ALTER TABLE social_wiring.cliente_empresa_participacoes ADD CONSTRAINT cliente_empresa_participacoes_papeis_check
        CHECK (cardinality(papeis) >= 1 AND papeis <@ ARRAY['socio', 'administrador', 'representante_legal']::text[]);
  END IF;
END
$ck$;
COMMENT ON COLUMN social_wiring.cliente_empresa_participacoes.papeis IS
    'What the person is in the company: socio, administrador, representante_legal (one or more). Changes are empresa_eventos.';
COMMENT ON COLUMN social_wiring.cliente_empresa_participacoes.ate IS 'When the link ended (NULL = in force).';

-- ── 3. the company's documents: its own box ────────────────────────────────
ALTER TABLE social_wiring.empresa_documentos DROP CONSTRAINT IF EXISTS empresa_documentos_tipo_documento_check;
ALTER TABLE social_wiring.empresa_documentos ADD CONSTRAINT empresa_documentos_tipo_documento_check
    CHECK (tipo_documento IN ('cartao_cnpj', 'contrato_social', 'alteracao_contratual', 'certidao_empresa', 'procuracao_empresa',
                              'ata_eleicao_administrador'));

-- ── 4. the company's events (append-only by privilege) ─────────────────────
CREATE TABLE IF NOT EXISTS social_wiring.empresa_eventos (
    id          UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id      UUID        NOT NULL,
    empresa_id  UUID        NOT NULL REFERENCES social_wiring.empresas (id) ON DELETE RESTRICT,
    evento      TEXT        NOT NULL CHECK (evento IN ('socio_vinculado', 'socio_alterado', 'socio_desvinculado')),
    cliente_id  UUID        REFERENCES social_wiring.clientes (id) ON DELETE RESTRICT,
    dados       JSONB       NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(dados) = 'object'),
    por         UUID,
    quando      TIMESTAMPTZ NOT NULL DEFAULT now()
);
COMMENT ON TABLE social_wiring.empresa_eventos IS 'tier:org';
COMMENT ON COLUMN social_wiring.empresa_eventos.dados IS 'Ids, enums, dates and the percentage only (papeis, participacao_pct, desde, ate): never free text.';
ALTER TABLE social_wiring.empresa_eventos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "empresa_eventos_select_own_org" ON social_wiring.empresa_eventos;
CREATE POLICY "empresa_eventos_select_own_org" ON social_wiring.empresa_eventos FOR SELECT TO authenticated
    USING (org_id = (SELECT public.current_org_id_for('social_wiring')));
DROP POLICY IF EXISTS "empresa_eventos_service_role" ON social_wiring.empresa_eventos;
CREATE POLICY "empresa_eventos_service_role" ON social_wiring.empresa_eventos FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON social_wiring.empresa_eventos FROM PUBLIC, anon;
REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON social_wiring.empresa_eventos FROM authenticated;
GRANT SELECT ON social_wiring.empresa_eventos TO authenticated;
GRANT ALL ON social_wiring.empresa_eventos TO service_role;
REVOKE UPDATE, DELETE, TRUNCATE ON social_wiring.empresa_eventos FROM service_role;
CREATE INDEX IF NOT EXISTS idx_empresa_eventos_empresa ON social_wiring.empresa_eventos (org_id, empresa_id, quando DESC);
CREATE INDEX IF NOT EXISTS idx_empresa_eventos_cliente ON social_wiring.empresa_eventos (cliente_id) WHERE cliente_id IS NOT NULL;

-- ── 5. a sócio / representante: the row and its event in one transaction ────
CREATE OR REPLACE FUNCTION social_wiring.empresa_socio_registrar(p_org UUID, p_empresa UUID, p_cliente UUID, p_papeis TEXT[], p_pct NUMERIC,
                                                                 p_desde TEXT, p_ate DATE, p_por UUID) RETURNS JSONB
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_atual RECORD;
    v_id UUID;
    v_evento TEXT;
BEGIN
    IF NOT EXISTS (SELECT 1 FROM social_wiring.empresas WHERE id = p_empresa AND org_id = p_org) THEN
        RAISE EXCEPTION 'empresa_nao_encontrada' USING ERRCODE = 'P0002';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM social_wiring.clientes WHERE id = p_cliente AND org_id = p_org) THEN
        RAISE EXCEPTION 'pessoa_nao_encontrada' USING ERRCODE = 'P0002';
    END IF;
    SELECT * INTO v_atual FROM social_wiring.cliente_empresa_participacoes WHERE cliente_id = p_cliente AND empresa_id = p_empresa FOR UPDATE;
    IF NOT FOUND THEN
        INSERT INTO social_wiring.cliente_empresa_participacoes (org_id, cliente_id, empresa_id, participacao_pct, desde, origem, papeis, ate,
                                                                 confirmado_por, confirmado_em)
            VALUES (p_org, p_cliente, p_empresa, p_pct, p_desde, 'manual', p_papeis, p_ate, p_por, now())
            RETURNING id INTO v_id;
        v_evento := 'socio_vinculado';
    ELSE
        IF v_atual.org_id <> p_org THEN
            RAISE EXCEPTION 'empresa_nao_encontrada' USING ERRCODE = 'P0002';
        END IF;
        v_id := v_atual.id;
        IF v_atual.papeis = p_papeis AND v_atual.participacao_pct IS NOT DISTINCT FROM p_pct AND v_atual.desde IS NOT DISTINCT FROM p_desde
           AND v_atual.ate IS NOT DISTINCT FROM p_ate AND v_atual.descartado_em IS NULL THEN
            RETURN jsonb_build_object('id', v_id, 'evento', NULL);
        END IF;
        v_evento := CASE WHEN v_atual.descartado_em IS NOT NULL THEN 'socio_vinculado' ELSE 'socio_alterado' END;
        UPDATE social_wiring.cliente_empresa_participacoes
           SET papeis = p_papeis, participacao_pct = p_pct, desde = p_desde, ate = p_ate, descartado_por = NULL, descartado_em = NULL,
               confirmado_por = p_por, confirmado_em = now()
         WHERE id = v_id;
    END IF;
    INSERT INTO social_wiring.empresa_eventos (org_id, empresa_id, evento, cliente_id, dados, por)
        VALUES (p_org, p_empresa, v_evento, p_cliente,
                jsonb_build_object('papeis', to_jsonb(p_papeis), 'participacao_pct', p_pct, 'desde', p_desde, 'ate', p_ate), p_por);
    RETURN jsonb_build_object('id', v_id, 'evento', v_evento);
END
$fn$;
REVOKE ALL ON FUNCTION social_wiring.empresa_socio_registrar(UUID, UUID, UUID, TEXT[], NUMERIC, TEXT, DATE, UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.empresa_socio_registrar(UUID, UUID, UUID, TEXT[], NUMERIC, TEXT, DATE, UUID) TO service_role;

CREATE OR REPLACE FUNCTION social_wiring.empresa_socio_desvincular(p_org UUID, p_empresa UUID, p_cliente UUID, p_por UUID) RETURNS JSONB
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_id UUID;
BEGIN
    UPDATE social_wiring.cliente_empresa_participacoes SET descartado_por = p_por, descartado_em = now()
     WHERE org_id = p_org AND cliente_id = p_cliente AND empresa_id = p_empresa AND descartado_em IS NULL
     RETURNING id INTO v_id;
    IF v_id IS NULL THEN
        RETURN jsonb_build_object('id', NULL, 'evento', NULL);
    END IF;
    INSERT INTO social_wiring.empresa_eventos (org_id, empresa_id, evento, cliente_id, dados, por)
        VALUES (p_org, p_empresa, 'socio_desvinculado', p_cliente, '{}'::jsonb, p_por);
    RETURN jsonb_build_object('id', v_id, 'evento', 'socio_desvinculado');
END
$fn$;
REVOKE ALL ON FUNCTION social_wiring.empresa_socio_desvincular(UUID, UUID, UUID, UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.empresa_socio_desvincular(UUID, UUID, UUID, UUID) TO service_role;

-- ── 6. processo_envolvidos: who takes part in which sale (sync projection of processo_venda) ──
-- (sync projection of the processo_venda stream; the state is the fold of the log, this table only enumerates)
CREATE TABLE IF NOT EXISTS social_wiring.processo_envolvidos (
    org_id          UUID        NOT NULL,
    processo_id     UUID        NOT NULL,
    papel           TEXT        NOT NULL CHECK (papel IN ('comprador', 'vendedor', 'conjuge', 'procurador', 'anuente', 'interveniente',
                                                          'representante_legal')),
    tipo            TEXT        NOT NULL CHECK (tipo IN ('pessoa', 'empresa')),
    envolvido_id    UUID        NOT NULL,
    de_tipo         TEXT        CHECK (de_tipo IN ('pessoa', 'empresa')),
    de_id           UUID,
    de_chave        TEXT        NOT NULL GENERATED ALWAYS AS (COALESCE(de_id::text, '')) STORED,
    lado            TEXT        CHECK (lado IN ('comprador', 'vendedor')),
    regime_de_bens  TEXT        CHECK (regime_de_bens IN ('comunhao_parcial', 'comunhao_universal', 'separacao_total', 'separacao_obrigatoria',
                                                          'participacao_final_aquestos')),
    data_casamento  DATE,
    desde           TIMESTAMPTZ NOT NULL,
    CONSTRAINT processo_envolvidos_principal CHECK ((de_tipo IS NULL) = (de_id IS NULL)),
    PRIMARY KEY (processo_id, papel, tipo, envolvido_id, de_chave)
);
COMMENT ON TABLE social_wiring.processo_envolvidos IS 'tier:org';
REVOKE ALL ON social_wiring.processo_envolvidos FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.processo_envolvidos TO service_role;
ALTER TABLE social_wiring.processo_envolvidos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.processo_envolvidos;
CREATE POLICY "service_role_bypass" ON social_wiring.processo_envolvidos FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE INDEX IF NOT EXISTS idx_processo_envolvidos_quem ON social_wiring.processo_envolvidos (org_id, tipo, envolvido_id);
CREATE INDEX IF NOT EXISTS idx_processo_envolvidos_de ON social_wiring.processo_envolvidos (org_id, de_tipo, de_id) WHERE de_id IS NOT NULL;

-- Sync projection handler (inside es_append's transaction): the SAME rules as `envolvidos.aplicar_projecao`, row by row.
CREATE OR REPLACE FUNCTION social_wiring.processo_envolvidos_apply(p_events JSONB, p_target REGCLASS) RETURNS VOID
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_e RECORD;
    v_t TEXT;
    v_d JSONB;
    v_sid UUID;
    v_org UUID;
    v_em TIMESTAMPTZ;
    v_papel TEXT;
    v_tipo TEXT;
    v_id UUID;
    v_de_tipo TEXT;
    v_de UUID;
    v_novo UUID;
    v_lado TEXT;
    v_tirados INTEGER;
BEGIN
    FOR v_e IN SELECT e FROM jsonb_array_elements(p_events) AS e ORDER BY (e->>'global_position')::bigint LOOP
        v_t := v_e.e->>'event_type';
        CONTINUE WHEN v_t NOT IN ('parte_vinculada_ao_lead', 'vinculo_da_parte_corrigido', 'conjuge_vinculado', 'vinculo_do_conjuge_corrigido',
                                  'participante_vinculado', 'vinculo_do_participante_corrigido');
        v_d := v_e.e->'data';
        v_sid := (v_e.e->>'stream_id')::uuid;
        v_org := (v_e.e->>'org_id')::uuid;
        v_em := (v_e.e->>'occurred_at')::timestamptz;
        IF v_t IN ('parte_vinculada_ao_lead', 'vinculo_da_parte_corrigido') THEN
            v_papel := v_d->>'lado'; v_tipo := 'pessoa'; v_id := (v_d->>'cliente_id')::uuid; v_de_tipo := NULL; v_de := NULL;
            v_novo := CASE WHEN v_t = 'vinculo_da_parte_corrigido' THEN (v_d->>'novo_cliente_id')::uuid ELSE v_id END;
            v_lado := v_papel;
        ELSIF v_t IN ('conjuge_vinculado', 'vinculo_do_conjuge_corrigido') THEN
            v_papel := 'conjuge'; v_tipo := 'pessoa'; v_id := (v_d->>'cliente_id')::uuid; v_de_tipo := 'pessoa'; v_de := (v_d->>'conjuge_de')::uuid;
            v_novo := CASE WHEN v_t = 'vinculo_do_conjuge_corrigido' THEN (v_d->>'novo_cliente_id')::uuid ELSE v_id END;
            v_lado := NULL;
        ELSE
            v_papel := v_d->>'papel'; v_tipo := v_d->>'tipo'; v_id := (v_d->>'id')::uuid; v_de_tipo := v_d->>'de_tipo'; v_de := (v_d->>'de_id')::uuid;
            v_novo := CASE WHEN v_t = 'vinculo_do_participante_corrigido' THEN (v_d->>'novo_id')::uuid ELSE v_id END;
            v_lado := CASE WHEN v_papel IN ('comprador', 'vendedor') THEN v_papel WHEN v_de IS NULL THEN v_d->>'lado' ELSE NULL END;
        END IF;
        IF v_t IN ('vinculo_da_parte_corrigido', 'vinculo_do_conjuge_corrigido', 'vinculo_do_participante_corrigido') THEN
            EXECUTE format('DELETE FROM %s WHERE processo_id = $1 AND papel = $2 AND tipo = $3 AND envolvido_id = $4 AND de_chave = $5', p_target)
                USING v_sid, v_papel, v_tipo, v_id, COALESCE(v_de::text, '');
            GET DIAGNOSTICS v_tirados = ROW_COUNT;
            IF v_tirados > 0 AND v_papel IN ('comprador', 'vendedor') THEN      -- what hung on the party goes with it
                EXECUTE format('DELETE FROM %s WHERE processo_id = $1 AND de_tipo = $2 AND de_id = $3', p_target) USING v_sid, v_tipo, v_id;
            END IF;
        END IF;
        CONTINUE WHEN v_novo IS NULL;
        IF v_de IS NOT NULL THEN                                                -- a dependent takes its principal's side
            EXECUTE format('SELECT lado FROM %s WHERE processo_id = $1 AND papel IN (''comprador'', ''vendedor'') AND tipo = $2 AND envolvido_id = $3',
                           p_target) INTO v_lado USING v_sid, v_de_tipo, v_de;
        END IF;
        EXECUTE format($q$INSERT INTO %s (org_id, processo_id, papel, tipo, envolvido_id, de_tipo, de_id, lado, regime_de_bens, data_casamento, desde)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                ON CONFLICT (processo_id, papel, tipo, envolvido_id, de_chave) DO UPDATE SET lado = EXCLUDED.lado,
                    regime_de_bens = EXCLUDED.regime_de_bens, data_casamento = EXCLUDED.data_casamento, desde = EXCLUDED.desde$q$, p_target)
            USING v_org, v_sid, v_papel, v_tipo, v_novo, v_de_tipo, v_de, v_lado,
                  CASE WHEN v_papel = 'conjuge' THEN v_d->>'regime_de_bens' END, CASE WHEN v_papel = 'conjuge' THEN (v_d->>'data_casamento')::date END, v_em;
    END LOOP;
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.processo_envolvidos_apply(JSONB, REGCLASS) FROM PUBLIC, anon, authenticated;

SELECT social_wiring.es_register_projection('processo_envolvidos', 'processo_envolvidos_apply', 'processo_envolvidos', ARRAY['processo_venda']::text[], 'sync');

-- Backfill from the stream: every party fact recorded so far (only `parte_vinculada_ao_lead` / its correction exist before this migration).
DELETE FROM social_wiring.processo_envolvidos;
SELECT social_wiring.processo_envolvidos_apply(
    COALESCE((SELECT jsonb_agg(jsonb_build_object('global_position', e.global_position, 'org_id', e.org_id, 'stream_id', e.stream_id,
                                                  'event_type', e.event_type, 'data', e.data, 'occurred_at', e.occurred_at) ORDER BY e.global_position)
                FROM social_wiring.es_events e
               WHERE e.stream_type = 'processo_venda'
                 AND e.event_type IN ('parte_vinculada_ao_lead', 'vinculo_da_parte_corrigido', 'conjuge_vinculado', 'vinculo_do_conjuge_corrigido',
                                      'participante_vinculado', 'vinculo_do_participante_corrigido')), '[]'::jsonb),
    'social_wiring.processo_envolvidos'::regclass);
