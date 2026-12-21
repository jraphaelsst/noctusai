-- 439 -- the sellers of a lead's imóvel: the owner and the owner's spouse, brought from Vista or registered here (owner 2026-12-21: "traz do
-- Vista, mas adapta o nosso sistema para copiar o modelo de dados deles ... e já cria um mecanismo para a gente poder criar aqui dentro").
-- NO second owner store: `imovel_proprietarios` (183, 436) stays the only place an imóvel's owner lives and `clientes.conjuge_cliente_id` the
-- only marriage. This migration adds:
--   * `imovel_proprietarios.origem` learns `vista`: an owner read from the `proprietarios` relation of the listing.
--   * `proprietario_cadastro`: what Vista's owner record holds that `clientes` / `empresas` have no column for (the four other phones, the
--     business e-mail, CNH, RG issue date, how the listing was won, notes...), one row per owner, editable here. `vista_visto` keeps, per
--     Vista field, a digest of the value last SEEN there (never the value), so a later sync can tell which side changed.
--   * `imovel_vendedores_vista`: one row per imóvel saying what the last read of Vista answered, so the job never polls the same code again.
-- NEVER stored (nor requested): site password / login, bank data, credit analysis, income.
-- Safe order: apply BEFORE the image (additive: a widened CHECK and two new tables; the previous image never writes `vista`). Idempotent.
-- access tier: both tables are tier:org, service role only (personal data: read through the API, never through PostgREST).
-- measurable: imóveis with a known seller, where the owner came from (origem), Vista reads per outcome and attempts, owners without phone /
--   CPF / spouse. Every owner link and removal is already an event of the imóvel's register (`imovel_historico`, 436).
SET search_path = social_wiring, public;
SET LOCAL lock_timeout = '5s';

DO $guard$
BEGIN
  IF to_regprocedure('social_wiring.imovel_proprietario_vincular(uuid,text,uuid,uuid,text,uuid,uuid,boolean)') IS NULL THEN
    RAISE EXCEPTION 'this migration requires 436 (imovel_proprietario_vincular) -- apply it first';
  END IF;
END
$guard$;

ALTER TABLE social_wiring.imovel_proprietarios DROP CONSTRAINT IF EXISTS imovel_proprietarios_origem_valida;
ALTER TABLE social_wiring.imovel_proprietarios ADD CONSTRAINT imovel_proprietarios_origem_valida
    CHECK (origem IN ('manual', 'matricula', 'atendimento', 'venda', 'vista'));

CREATE TABLE IF NOT EXISTS social_wiring.proprietario_cadastro (
    id                     UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id                 UUID        NOT NULL,
    cliente_id             UUID        REFERENCES social_wiring.clientes (id) ON DELETE CASCADE,
    empresa_id             UUID        REFERENCES social_wiring.empresas (id) ON DELETE CASCADE,
    vista_codigo           TEXT,
    telefone_principal     TEXT,
    telefone_residencial   TEXT,
    telefone_comercial     TEXT,
    telefone_exterior      TEXT,
    email_comercial        TEXT,
    rg_expedido_em         DATE,
    cnh                    TEXT,
    veiculo_captacao       TEXT,
    interesse              TEXT,
    status_vista           TEXT,
    cadastrado_no_vista_em DATE,
    observacoes            TEXT,
    vista_visto            JSONB       NOT NULL DEFAULT '{}'::jsonb,
    vista_lido_em          TIMESTAMPTZ,
    criado_por             UUID,
    created_at             TIMESTAMPTZ NOT NULL DEFAULT now(),
    atualizado_por         UUID,
    updated_at             TIMESTAMPTZ,
    CONSTRAINT proprietario_cadastro_pessoa_xor_empresa CHECK (num_nonnulls(cliente_id, empresa_id) = 1)
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_sw_proprietario_cadastro_cliente
    ON social_wiring.proprietario_cadastro (org_id, cliente_id) WHERE cliente_id IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS uq_sw_proprietario_cadastro_empresa
    ON social_wiring.proprietario_cadastro (org_id, empresa_id) WHERE empresa_id IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS uq_sw_proprietario_cadastro_vista
    ON social_wiring.proprietario_cadastro (org_id, vista_codigo) WHERE vista_codigo IS NOT NULL;
COMMENT ON TABLE social_wiring.proprietario_cadastro IS 'tier:org';
COMMENT ON COLUMN social_wiring.proprietario_cadastro.vista_codigo IS
    'Codigo of the owner in Vista''s `proprietarios` family (NOT a `/clientes` code: `vista_cliente_links` holds those).';
COMMENT ON COLUMN social_wiring.proprietario_cadastro.vista_visto IS
    'Per Vista field, a digest of the value last seen there (never the value): the base of a three-way compare.';

CREATE TABLE IF NOT EXISTS social_wiring.imovel_vendedores_vista (
    org_id        UUID        NOT NULL,
    codigo        TEXT        NOT NULL,
    status        TEXT        NOT NULL,
    proprietarios INTEGER     NOT NULL DEFAULT 0,
    tentativas    INTEGER     NOT NULL DEFAULT 0,
    tentado_em    TIMESTAMPTZ NOT NULL DEFAULT now(),
    importado_em  TIMESTAMPTZ,
    erro          TEXT,
    PRIMARY KEY (org_id, codigo),
    CONSTRAINT imovel_vendedores_vista_status_valido CHECK (status IN (
        'lendo', 'ok', 'sem_proprietario', 'nao_publicado', 'nao_encontrado', 'ambiguo', 'incompleto', 'erro'))
);
COMMENT ON TABLE social_wiring.imovel_vendedores_vista IS 'tier:org';
COMMENT ON COLUMN social_wiring.imovel_vendedores_vista.status IS
    'What the last read of Vista answered. ambiguo = an owner matches several of our people (a notice is open); incompleto = Vista names a '
    'company without its CNPJ, or an owner without a name: a person registers it; erro = the read failed, retried with a growing wait.';

ALTER TABLE social_wiring.proprietario_cadastro ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS service_role_bypass ON social_wiring.proprietario_cadastro;
CREATE POLICY service_role_bypass ON social_wiring.proprietario_cadastro FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE social_wiring.proprietario_cadastro FROM PUBLIC, anon, authenticated;
GRANT ALL ON TABLE social_wiring.proprietario_cadastro TO service_role;

ALTER TABLE social_wiring.imovel_vendedores_vista ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS service_role_bypass ON social_wiring.imovel_vendedores_vista;
CREATE POLICY service_role_bypass ON social_wiring.imovel_vendedores_vista FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE social_wiring.imovel_vendedores_vista FROM PUBLIC, anon, authenticated;
GRANT ALL ON TABLE social_wiring.imovel_vendedores_vista TO service_role;

NOTIFY pgrst, 'reload schema';
