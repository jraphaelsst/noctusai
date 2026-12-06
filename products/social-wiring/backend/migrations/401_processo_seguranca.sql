-- 401_processo_seguranca.sql -- social_wiring: security review F1/F2 of the processo_venda API.
--  F1: the idempotency ledger is per USER ((org_id, user_id, chave)), so a key sent by one user can never replay another user's answer.
--      The ledger is a 24 h cache that no image has written yet (397 ships with this release), so it is emptied, not migrated.
--  F2: `minuta.aprovar` (and any future capability) is scoped to an ORG: `processo_permissoes`. The global
--      public.user_permission_grants has no org column, so it cannot say "in THIS org"; existing holders are carried over for the orgs
--      where they are ACTIVE members today (no change in who can approve, only that a future grant is org-bound).
-- measurable: processo_permissoes carries who/when (granted_at) of every capability.
SET search_path = social_wiring, public;
SET LOCAL lock_timeout = '5s';

DELETE FROM social_wiring.processo_idempotencia;
ALTER TABLE social_wiring.processo_idempotencia ADD COLUMN IF NOT EXISTS user_id UUID NOT NULL;
ALTER TABLE social_wiring.processo_idempotencia DROP CONSTRAINT IF EXISTS processo_idempotencia_pkey;
ALTER TABLE social_wiring.processo_idempotencia ADD PRIMARY KEY (org_id, user_id, chave);
CREATE INDEX IF NOT EXISTS idx_processo_idempotencia_criado ON social_wiring.processo_idempotencia (criado_em);

CREATE TABLE IF NOT EXISTS social_wiring.processo_permissoes (
    org_id     UUID        NOT NULL,
    user_id    UUID        NOT NULL,
    permissao  TEXT        NOT NULL CHECK (permissao IN ('minuta.aprovar')),
    granted_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (org_id, user_id, permissao)
);
COMMENT ON TABLE social_wiring.processo_permissoes IS 'tier:org';
REVOKE ALL ON social_wiring.processo_permissoes FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.processo_permissoes TO service_role;
ALTER TABLE social_wiring.processo_permissoes ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.processo_permissoes;
CREATE POLICY "service_role_bypass" ON social_wiring.processo_permissoes FOR ALL TO service_role USING (true) WITH CHECK (true);

INSERT INTO social_wiring.processo_permissoes (org_id, user_id, permissao)
SELECT m.org_id, g.user_id, 'minuta.aprovar'
FROM public.user_permission_grants g
JOIN public.org_memberships m ON m.user_id = g.user_id AND m.status = 'active'
WHERE g.permission = 'minuta.aprovar'
ON CONFLICT DO NOTHING;
