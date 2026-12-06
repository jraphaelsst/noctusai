-- 399_processo_minuta.sql -- social_wiring: the TEXT of the contract (minuta) versions of a processo de venda (SPEC D25/D33).
-- The versions themselves (number, timestamp, who, which one the approval points at) live in the processo_venda event stream
-- (contrato_versao_gerada / minuta_aprovada{versao_n}); this table only holds the clause text (never in an event). All versions kept (no DELETE).
-- measurable: every version is dated (criada_em) and attributed (redigida_por); the stream carries the matching event.
SET search_path = social_wiring, public;

CREATE TABLE IF NOT EXISTS social_wiring.processo_minuta_versoes (
    org_id       UUID        NOT NULL,
    processo_id  UUID        NOT NULL,
    versao_n     INTEGER     NOT NULL CHECK (versao_n >= 1),
    clausulas    JSONB       NOT NULL,
    redigida_por UUID        NOT NULL,
    criada_em    TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (processo_id, versao_n)
);
COMMENT ON TABLE social_wiring.processo_minuta_versoes IS 'tier:org';
REVOKE ALL ON social_wiring.processo_minuta_versoes FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.processo_minuta_versoes TO service_role;
ALTER TABLE social_wiring.processo_minuta_versoes ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.processo_minuta_versoes;
CREATE POLICY "service_role_bypass" ON social_wiring.processo_minuta_versoes FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE DELETE, TRUNCATE ON social_wiring.processo_minuta_versoes FROM service_role;   -- versions are never deleted (an orphan row is overwritten by the next try)
