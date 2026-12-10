-- 412_aviso_implantacao.sql -- social_wiring: implantacao mode of the processo_venda notices. Whoever holds the `processos.avisos_implantacao` grant
-- (processo_permissoes) receives every notice; the ledger keeps who it was really for. Additive + idempotent; no new table, no policy change.
SET search_path = social_wiring, public;
SET LOCAL lock_timeout = '5s';

ALTER TABLE social_wiring.aviso_envios ADD COLUMN IF NOT EXISTS destinatario_original_user_id UUID;
ALTER TABLE social_wiring.aviso_envios ADD COLUMN IF NOT EXISTS redirecionado BOOLEAN NOT NULL DEFAULT false;
COMMENT ON COLUMN social_wiring.aviso_envios.destinatario_original_user_id IS 'implantacao mode: the single intended recipient (NULL = several, or not redirected)';

-- The grant `processos.avisos_implantacao` is org-level configuration DATA (a row applied by the operator); widen the CHECK so the row can exist
-- (same shape as 405: look the CHECK up by what it constrains, drop, re-add NOT VALID, VALIDATE).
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
    ADD CONSTRAINT processo_permissoes_permissao_check CHECK (permissao IN ('minuta.aprovar', 'processos.dono', 'processos.responsavel', 'processos.pos_venda', 'processos.avisos_implantacao')) NOT VALID;
ALTER TABLE social_wiring.processo_permissoes VALIDATE CONSTRAINT processo_permissoes_permissao_check;
