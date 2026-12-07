-- 403_processo_rev6_dono_e_contrato.sql -- social_wiring: processos de venda rev6 (live fix).
--  1. Capability `processos.dono` in `processo_permissoes`: an org admin HOLDING it is `dono` in the processos module (identidade.resolver_papel).
--     The grants themselves are DATA, applied by the operator; this file only widens the CHECK so the row can exist.
--  2. `processo_documentos.tipo` gains 'contrato': the contract is FILES now (each confirmed file becomes a version, `contrato_versao_gerada`).
-- Both are WIDENINGS (the previous image keeps working: it never writes the new values). The CHECK names are looked up by what they
-- constrain (an inline column CHECK is auto-named; never guessed), dropped and re-added NOT VALID then VALIDATEd (no long table scan lock).
-- measurable: no new business thing; the new capability row carries who/when (granted_at) like the existing ones.
SET search_path = social_wiring, public;
SET LOCAL lock_timeout = '5s';

DO $$
DECLARE c record;
BEGIN
    FOR c IN SELECT conname FROM pg_constraint
             WHERE conrelid = 'social_wiring.processo_permissoes'::regclass AND contype = 'c' AND pg_get_constraintdef(oid) ILIKE '%minuta.aprovar%'
    LOOP
        EXECUTE format('ALTER TABLE social_wiring.processo_permissoes DROP CONSTRAINT %I', c.conname);
    END LOOP;
    FOR c IN SELECT conname FROM pg_constraint
             WHERE conrelid = 'social_wiring.processo_documentos'::regclass AND contype = 'c' AND pg_get_constraintdef(oid) ILIKE '%pessoal%'
    LOOP
        EXECUTE format('ALTER TABLE social_wiring.processo_documentos DROP CONSTRAINT %I', c.conname);
    END LOOP;
END $$;

ALTER TABLE social_wiring.processo_permissoes
    ADD CONSTRAINT processo_permissoes_permissao_check CHECK (permissao IN ('minuta.aprovar', 'processos.dono')) NOT VALID;
ALTER TABLE social_wiring.processo_permissoes VALIDATE CONSTRAINT processo_permissoes_permissao_check;

ALTER TABLE social_wiring.processo_documentos
    ADD CONSTRAINT processo_documentos_tipo_check CHECK (tipo IN ('pessoal', 'certidao', 'contrato')) NOT VALID;
ALTER TABLE social_wiring.processo_documentos VALIDATE CONSTRAINT processo_documentos_tipo_check;
