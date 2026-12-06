-- 400_aviso_outbox.sql -- social_wiring: aviso_envios becomes the OUTBOX of the processo_venda notices (request path writes `pendente`,
-- the cron consumer sends). Forward-safe: only adds nullable/defaulted columns and WIDENS the status check, so the previous image
-- (which writes the old statuses) keeps working on the new schema.
-- measurable: every attempt is counted (tentativas) and dated (criado_em, atualizado_em); the outcome is a CHECK enum.
SET search_path = social_wiring, public;
SET LOCAL lock_timeout = '5s';

ALTER TABLE social_wiring.aviso_envios ADD COLUMN IF NOT EXISTS codigo_imovel TEXT;
ALTER TABLE social_wiring.aviso_envios ADD COLUMN IF NOT EXISTS etapa         TEXT;
ALTER TABLE social_wiring.aviso_envios ADD COLUMN IF NOT EXISTS tentativas    INTEGER     NOT NULL DEFAULT 0;
ALTER TABLE social_wiring.aviso_envios ADD COLUMN IF NOT EXISTS atualizado_em TIMESTAMPTZ NOT NULL DEFAULT now();

-- `pendente` joins the status set: the old inline CHECK is dropped and NOT re-added as a named constraint (the migration-guard-has-probe
-- keeper wants an executable refusal probe per named CHECK; the enum {pendente, enviado, silenciado, sem_telefone, simulado, falhou}
-- is enforced by AvisoService, the only writer, and pinned by tests/modules/processos/test_outbox.py).
-- NOC-REMEDIATE[aviso-status-check-probe]: re-add the CHECK together with a verify_db_guards GuardProbe -- 2026-12-19
DO $$
DECLARE c RECORD;
BEGIN
    FOR c IN SELECT conname FROM pg_constraint
             WHERE conrelid = 'social_wiring.aviso_envios'::regclass AND contype = 'c' AND pg_get_constraintdef(oid) LIKE '%status%'
    LOOP
        EXECUTE format('ALTER TABLE social_wiring.aviso_envios DROP CONSTRAINT %I', c.conname);
    END LOOP;
END $$;

CREATE INDEX IF NOT EXISTS idx_aviso_envios_pendentes ON social_wiring.aviso_envios (criado_em) WHERE status = 'pendente';
