-- 418 -- permuta criteria read from the owner's free text, and the place gazetteer.
--
-- Owner (2026-12-11): the free text in permuta_ativos.observacoes ("aceito apto
-- na Granja Viana até 30% de volta") is worth more than the profile data, but the
-- scorer only saw structured fields. An LLM now reads the text ONCE per distinct
-- text (fingerprint below) and writes the structured criteria; the scorer uses
-- them. Extracted values are marked 'ia' per field; a human value ('corretor')
-- is NEVER overwritten.
--
-- NOTE ON `origem`: permuta_ativos.origem already exists and means the ROW's
-- provenance (manual / permutas_legacy / vista), so the per-field human-vs-AI
-- marker lives in `criterios_origem` (jsonb {campo: 'corretor'|'ia'}). A field
-- with a value and no entry is treated as human.
--
-- Backward compatible with the previous image (only nullable/defaulted ADD COLUMN
-- and a new table). Idempotent. The gazetteer is org data: read by org members
-- under RLS, written only by the API's admin client.

SET search_path = social_wiring, public;

ALTER TABLE social_wiring.permuta_ativos
    ADD COLUMN IF NOT EXISTS tipos_aceitos TEXT[] NOT NULL DEFAULT '{}',
    ADD COLUMN IF NOT EXISTS quartos_min INTEGER,
    ADD COLUMN IF NOT EXISTS vagas_min INTEGER,
    ADD COLUMN IF NOT EXISTS condominio_fechado BOOLEAN,
    ADD COLUMN IF NOT EXISTS aceita_planta BOOLEAN,
    ADD COLUMN IF NOT EXISTS outros_bens TEXT,
    ADD COLUMN IF NOT EXISTS outras_exigencias TEXT,
    ADD COLUMN IF NOT EXISTS criterios_origem JSONB NOT NULL DEFAULT '{}'::jsonb,
    ADD COLUMN IF NOT EXISTS criterios_confianca JSONB NOT NULL DEFAULT '{}'::jsonb,
    ADD COLUMN IF NOT EXISTS criterios_ia JSONB,
    ADD COLUMN IF NOT EXISTS criterios_texto_sha TEXT,
    ADD COLUMN IF NOT EXISTS criterios_aplicado_sha TEXT,
    ADD COLUMN IF NOT EXISTS criterios_escopo TEXT,
    ADD COLUMN IF NOT EXISTS criterios_extraidos_em TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS criterios_a_qualificar BOOLEAN NOT NULL DEFAULT false;

COMMENT ON COLUMN social_wiring.permuta_ativos.outras_exigencias IS
    'Limits on the property the owner accepts that have no column of their own (area, land size, "com renda"...). Free text for the broker; the scorer does not read it.';
COMMENT ON COLUMN social_wiring.permuta_ativos.criterios_origem IS
    'Per-field provenance of the structured criteria: {campo: "corretor"|"ia"}. A missing entry on a filled field = human. The extractor never overwrites a corretor field.';
COMMENT ON COLUMN social_wiring.permuta_ativos.criterios_confianca IS
    'Per-field confidence (0..1) the LLM reported for the fields it extracted from the text.';
COMMENT ON COLUMN social_wiring.permuta_ativos.criterios_texto_sha IS
    'sha256 of the owner text the criteria were extracted from (input_fingerprint). Same text + scope = no paid call.';
COMMENT ON COLUMN social_wiring.permuta_ativos.criterios_ia IS
    'The raw (paid) extraction the LLM returned for the text fingerprinted in criterios_texto_sha: {extraido, confianca}. Kept so applying it (or re-applying after a threshold change) never costs a second call; a dry-run stores it here without touching any applied column.';
COMMENT ON COLUMN social_wiring.permuta_ativos.criterios_aplicado_sha IS
    'criterios_texto_sha of the extraction last APPLIED to the structured columns. Differs from criterios_texto_sha = an extraction is waiting to be applied (free).';
COMMENT ON COLUMN social_wiring.permuta_ativos.criterios_escopo IS
    'provider|model|prompt_version the extraction ran under. A change redoes it once.';
COMMENT ON COLUMN social_wiring.permuta_ativos.criterios_a_qualificar IS
    'True when the text had criteria the extractor was not confident enough to apply: a broker should qualify this ativo.';

-- ── Place gazetteer: org-scoped DATA. The structure is generic; the rows are the org's. ──
-- A region key + aliases + cities + optional road-km range, read by the adapter
-- to turn an owner's stated places into a structured list.
CREATE TABLE IF NOT EXISTS social_wiring.permuta_regioes (
    id         UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id     UUID        NOT NULL,
    chave      TEXT        NOT NULL,
    nome       TEXT        NOT NULL,
    -- accent-folded lower-case spellings a listing or an owner may use
    aliases    TEXT[]      NOT NULL DEFAULT '{}',
    -- cities the region covers (matched against the listing's cidade)
    cidades    TEXT[]      NOT NULL DEFAULT '{}',
    -- a road-km range (e.g. a highway) matched against the "Km NN" marker in the bairro
    km_min     INTEGER,
    km_max     INTEGER,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT permuta_regioes_unica UNIQUE (org_id, chave)
);

ALTER TABLE social_wiring.permuta_regioes ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "permuta_regioes_select_own_org" ON social_wiring.permuta_regioes;
CREATE POLICY "permuta_regioes_select_own_org" ON social_wiring.permuta_regioes
    FOR SELECT TO authenticated
    USING (org_id = (SELECT public.current_org_id_for('social_wiring')));
DROP POLICY IF EXISTS "permuta_regioes_service_role" ON social_wiring.permuta_regioes;
CREATE POLICY "permuta_regioes_service_role" ON social_wiring.permuta_regioes
    FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON social_wiring.permuta_regioes FROM anon, authenticated;

COMMENT ON TABLE social_wiring.permuta_regioes IS 'tier:org';
