-- 405_processo_rev8_responsavel_padrao.sql -- social_wiring: processos de venda rev8.
-- Capabilities `processos.responsavel` (the one user responsible for every step of an accepted sale until the keys are handed over) and
-- `processos.pos_venda` (the one user responsible once the keys were handed over) in `processo_permissoes`; the case's corretor keeps the key
-- handover (2026-12-07). The row itself is DATA applied by the operator (an org-level
-- configuration, no user id in code); this file only widens the CHECK so the row can exist.
-- A WIDENING: the previous image keeps working (it never writes the new value and ignores the row). Same shape as 403: the CHECK is looked up by
-- what it constrains, dropped and re-added NOT VALID then VALIDATEd (no long scan lock).
-- measurable: no new business thing; the capability row carries who/when (granted_at) like the existing ones.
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
END $$;

ALTER TABLE social_wiring.processo_permissoes
    ADD CONSTRAINT processo_permissoes_permissao_check CHECK (permissao IN ('minuta.aprovar', 'processos.dono', 'processos.responsavel', 'processos.pos_venda')) NOT VALID;
ALTER TABLE social_wiring.processo_permissoes VALIDATE CONSTRAINT processo_permissoes_permissao_check;
