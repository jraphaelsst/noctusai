-- 420 -- imobiliaria_parceira: the partner agencies whose properties we sell, and the property that says whose it is.
-- We sell a lot through partner agencies' properties that are not registered in the system. For the performance analysis the owner needs
-- "sold by us" vs "sold with a partner" and WHICH partner. Three things (EOA: the state row and its event in the SAME transaction):
--   * `imobiliaria_parceira` -- one dated row per partner agency of an org (name, `nome_norm` = the name folded to lower case without accents,
--     UNIQUE per org: "Casa & Cia" and "casa  e cia" cannot both exist), who created it and when;
--   * `imobiliaria_parceira_eventos` -- append-only (by PRIVILEGE): `parceira_cadastrada`, written by `imobiliaria_parceira_cadastrar`
--     in the same transaction as the row (never a row without its event);
--   * `imovel_captacao.parceira_id` (nullable) -- the manual property that belongs to a partner agency; `imoveis_catalogo` exposes
--     `parceira_id` / `parceira_nome` (NULL for a Vista property) so processos views and metrics can split own vs partner.
-- Safe order: apply BEFORE the image (an N-1 image never reads or writes any of it). Additive only (new tables + function + nullable column +
-- two trailing view columns). Idempotent. No backfill (every existing property stays "own").
-- access tier: both tables `org` (staff of the org through the backend; never public). Writes only through the backend (service role).
-- measurable: "how many partners did we register, who and when", "sales and value by partner" (join `imoveis_catalogo.parceira_id`).
SET search_path = social_wiring, public;
SET LOCAL lock_timeout = '5s';

DO $guard$
BEGIN
  IF to_regprocedure('public.current_org_id_for(text)') IS NULL THEN
    RAISE EXCEPTION 'this migration requires public.current_org_id_for(text) (core migration 070) -- apply core first';
  END IF;
  IF to_regclass('social_wiring.imovel_captacao') IS NULL THEN
    RAISE EXCEPTION 'this migration requires 226 (imovel_captacao / imoveis_catalogo) -- apply it first';
  END IF;
END
$guard$;

-- ── 1. the partner agency ──────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS social_wiring.imobiliaria_parceira (
    id         UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id     UUID        NOT NULL,
    nome       TEXT        NOT NULL CHECK (length(btrim(nome)) BETWEEN 1 AND 120),
    nome_norm  TEXT        NOT NULL CHECK (length(nome_norm) BETWEEN 1 AND 120),
    criado_por UUID,
    criado_em  TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (org_id, nome_norm),
    UNIQUE (org_id, id)
);
COMMENT ON TABLE social_wiring.imobiliaria_parceira IS 'tier:org';
ALTER TABLE social_wiring.imobiliaria_parceira ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "imobiliaria_parceira_select_own_org" ON social_wiring.imobiliaria_parceira;
CREATE POLICY "imobiliaria_parceira_select_own_org" ON social_wiring.imobiliaria_parceira FOR SELECT TO authenticated
    USING (org_id = (SELECT public.current_org_id_for('social_wiring')));
DROP POLICY IF EXISTS "imobiliaria_parceira_service_role" ON social_wiring.imobiliaria_parceira;
CREATE POLICY "imobiliaria_parceira_service_role" ON social_wiring.imobiliaria_parceira FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON social_wiring.imobiliaria_parceira FROM PUBLIC, anon;
REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON social_wiring.imobiliaria_parceira FROM authenticated;
GRANT SELECT ON social_wiring.imobiliaria_parceira TO authenticated;
GRANT ALL ON social_wiring.imobiliaria_parceira TO service_role;

-- ── 2. its events (append-only by privilege) ───────────────────────────────
CREATE TABLE IF NOT EXISTS social_wiring.imobiliaria_parceira_eventos (
    id          UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id      UUID        NOT NULL,
    parceira_id UUID        NOT NULL,
    evento      TEXT        NOT NULL CHECK (evento IN ('parceira_cadastrada')),
    por         UUID,
    quando      TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (org_id, parceira_id) REFERENCES social_wiring.imobiliaria_parceira (org_id, id)
);
COMMENT ON TABLE social_wiring.imobiliaria_parceira_eventos IS 'tier:org';
ALTER TABLE social_wiring.imobiliaria_parceira_eventos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "imobiliaria_parceira_eventos_select_own_org" ON social_wiring.imobiliaria_parceira_eventos;
CREATE POLICY "imobiliaria_parceira_eventos_select_own_org" ON social_wiring.imobiliaria_parceira_eventos FOR SELECT TO authenticated
    USING (org_id = (SELECT public.current_org_id_for('social_wiring')));
DROP POLICY IF EXISTS "imobiliaria_parceira_eventos_service_role" ON social_wiring.imobiliaria_parceira_eventos;
CREATE POLICY "imobiliaria_parceira_eventos_service_role" ON social_wiring.imobiliaria_parceira_eventos FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON social_wiring.imobiliaria_parceira_eventos FROM PUBLIC, anon;
REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON social_wiring.imobiliaria_parceira_eventos FROM authenticated;
GRANT SELECT ON social_wiring.imobiliaria_parceira_eventos TO authenticated;
GRANT ALL ON social_wiring.imobiliaria_parceira_eventos TO service_role;
REVOKE UPDATE, DELETE, TRUNCATE ON social_wiring.imobiliaria_parceira_eventos FROM service_role;
CREATE INDEX IF NOT EXISTS idx_imobiliaria_parceira_eventos_org ON social_wiring.imobiliaria_parceira_eventos (org_id, quando DESC);

-- ── 3. register a partner: the row and its event in one transaction; the same folded name answers with the existing one ──
CREATE OR REPLACE FUNCTION social_wiring.imobiliaria_parceira_cadastrar(p_org UUID, p_nome TEXT, p_nome_norm TEXT, p_por UUID) RETURNS JSONB
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_id UUID;
    v_nome TEXT;
    v_criada BOOLEAN := true;
BEGIN
    INSERT INTO social_wiring.imobiliaria_parceira (org_id, nome, nome_norm, criado_por)
        VALUES (p_org, btrim(p_nome), p_nome_norm, p_por)
        ON CONFLICT (org_id, nome_norm) DO NOTHING
        RETURNING id, nome INTO v_id, v_nome;
    IF v_id IS NULL THEN
        v_criada := false;
        SELECT id, nome INTO v_id, v_nome FROM social_wiring.imobiliaria_parceira WHERE org_id = p_org AND nome_norm = p_nome_norm;
    ELSE
        INSERT INTO social_wiring.imobiliaria_parceira_eventos (org_id, parceira_id, evento, por) VALUES (p_org, v_id, 'parceira_cadastrada', p_por);
    END IF;
    RETURN jsonb_build_object('id', v_id, 'nome', v_nome, 'criada', v_criada);
END
$fn$;
REVOKE ALL ON FUNCTION social_wiring.imobiliaria_parceira_cadastrar(UUID, TEXT, TEXT, UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.imobiliaria_parceira_cadastrar(UUID, TEXT, TEXT, UUID) TO service_role;

-- ── 4. the property that is a partner's ────────────────────────────────────
ALTER TABLE social_wiring.imovel_captacao ADD COLUMN IF NOT EXISTS parceira_id UUID;
DO $fk$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'imovel_captacao_parceira_fk') THEN
    ALTER TABLE social_wiring.imovel_captacao ADD CONSTRAINT imovel_captacao_parceira_fk
        FOREIGN KEY (org_id, parceira_id) REFERENCES social_wiring.imobiliaria_parceira (org_id, id);
  END IF;
END
$fk$;
CREATE INDEX IF NOT EXISTS idx_imovel_captacao_parceira ON social_wiring.imovel_captacao (org_id, parceira_id) WHERE parceira_id IS NOT NULL;
COMMENT ON COLUMN social_wiring.imovel_captacao.parceira_id IS
    'The partner agency this property belongs to (NULL = our own). Same-org by FK on (org_id, parceira_id).';

-- ── 5. imoveis_catalogo: the two trailing columns (a Vista property is never a partner's) ──
CREATE OR REPLACE VIEW social_wiring.imoveis_catalogo
WITH (security_invoker = true) AS
SELECT
    i.org_id, i.codigo, i.codigo_imobiliaria, i.titulo, i.categoria, i.status,
    i.finalidades, i.cep, i.logradouro, i.numero, i.complemento, i.bairro,
    i.cidade, i.uf, i.empreendimento, i.latitude, i.longitude,
    i.valor_venda, i.valor_locacao, i.valor_condominio, i.valor_iptu,
    i.area_total, i.area_privativa, i.area_construida,
    i.dormitorios, i.suites, i.vagas, i.banheiro_social,
    i.foto_destaque, i.fotos, i.corretores, i.construtora,
    i.data_cadastro, i.data_atualizacao,
    i.caracteristicas, i.caracteristicas_raw, i.vista_raw,
    i.sincronizado_em, i.created_at, i.updated_at,
    i.descricao_web, i.observacoes,
    i.ano_construcao, i.situacao, i.ocupacao, i.pavimentos, i.posicao,
    i.elevador, i.portaria, i.exclusivo, i.aceita_permuta,
    i.aceita_financiamento, i.destaque_web, i.super_destaque_web,
    i.exibir_no_site, i.chave, i.zona, i.regiao,
    i.area_terreno, i.frente, i.fundos, i.closet,
    i.referencia, i.matricula_vista, i.inscricao_municipal,
    i.video_destaque, i.tour_360,
    i.codigo_norm,
    'vista'::text AS fonte,
    EXISTS (
        SELECT 1 FROM social_wiring.imovel_duplicata_candidatos dup
        WHERE dup.org_id = i.org_id AND dup.status = 'pendente'
          AND (dup.codigo_vista = i.codigo_norm OR dup.codigo_manual = i.codigo_norm)
    ) AS possivel_duplicado,
    NULL::uuid AS parceira_id,
    NULL::text AS parceira_nome
FROM social_wiring.imoveis i
UNION ALL
SELECT
    r.org_id,
    COALESCE(r.codigo_display, r.codigo_canonical),
    NULL::text,
    c.titulo, c.categoria, c.status,
    COALESCE(c.finalidades, '{}'::text[]),
    d.endereco_manual_cep, d.endereco_manual_logradouro, d.endereco_manual_numero,
    d.endereco_manual_complemento, d.endereco_manual_bairro,
    d.endereco_manual_cidade, d.endereco_manual_uf,
    d.empreendimento_manual,
    NULL::double precision, NULL::double precision,
    c.valor_venda, c.valor_locacao, c.valor_condominio, c.valor_iptu,
    c.area_total, c.area_privativa, c.area_construida,
    c.dormitorios, c.suites, c.vagas, NULL::boolean,
    NULL::text, '{}'::text[], '[]'::jsonb, NULL::text,
    COALESCE(c.created_at, r.created_at)::date,
    COALESCE(c.updated_at, r.updated_at, r.created_at)::date,
    '{}'::text[], '{}'::jsonb, '{}'::jsonb,
    NULL::timestamptz,
    COALESCE(c.created_at, r.created_at),
    COALESCE(c.updated_at, r.updated_at, r.created_at),
    c.descricao_web, c.observacoes,
    NULL::integer, NULL::text, NULL::text, NULL::integer, NULL::text,
    NULL::boolean, NULL::boolean, NULL::boolean, NULL::boolean,
    NULL::boolean, NULL::boolean, NULL::boolean,
    NULL::boolean, NULL::text, NULL::text, NULL::text,
    NULL::numeric(12, 2), NULL::numeric(12, 2), NULL::numeric(12, 2), NULL::integer,
    NULL::text, NULL::text, NULL::text,
    NULL::text, NULL::text,
    r.codigo_canonical,
    'manual'::text AS fonte,
    EXISTS (
        SELECT 1 FROM social_wiring.imovel_duplicata_candidatos dup
        WHERE dup.org_id = r.org_id AND dup.status = 'pendente'
          AND (dup.codigo_vista = r.codigo_canonical OR dup.codigo_manual = r.codigo_canonical)
    ) AS possivel_duplicado,
    c.parceira_id,
    p.nome AS parceira_nome
FROM social_wiring.imovel_registry r
LEFT JOIN social_wiring.imovel_captacao c
  ON c.org_id = r.org_id AND c.codigo_canonical = r.codigo_canonical
LEFT JOIN social_wiring.imobiliaria_parceira p
  ON p.org_id = c.org_id AND p.id = c.parceira_id
LEFT JOIN social_wiring.imovel_dados d
  ON d.org_id = r.org_id AND d.codigo = r.codigo_canonical
WHERE r.origem_descoberta = 'manual';

COMMENT ON VIEW social_wiring.imoveis_catalogo IS
    'Vista mirror ∪ manual captação, one row per imóvel, `fonte` = vista|manual, '
    '`possivel_duplicado` = a pendente duplicate pair involves the código, '
    '`parceira_id` / `parceira_nome` = the partner agency of a manual imóvel (NULL otherwise). '
    'The list route reads this so filters, count=exact, order and pages stay one exact PostgREST query. '
    'It deliberately carries NO negotiation flag: that is derived from processos at read time, for internal screens only.';

GRANT SELECT ON social_wiring.imoveis_catalogo TO authenticated, service_role;

NOTIFY pgrst, 'reload schema';
