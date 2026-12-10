-- 413_processo_permissoes_eventos.sql -- social_wiring: processos de venda, the owner sets the module's org settings from a screen.
-- Until now the capability rows of `processo_permissoes` (default responsible, post-sale responsible, who approves the contract) were DATA
-- applied by the operator. The owner now sets them from the assistant "Configurações" screen (PUT /api/assistant/processos/configuracao), so
-- every change needs a who/when/what record (EOA: an intent-named event in the SAME transaction as the state change):
--   * `processo_permissoes_eventos` -- append-only (by PRIVILEGE, like `processo_financeiro_historico`): one row per capability granted or
--     revoked, naming the person, the capability, the action, who did it and when;
--   * `processo_permissoes_definir(org, permissao, users[], por)` -- sets the holders of ONE capability to exactly `users`, writing the
--     state rows AND their events in one transaction (never a state change without its event, never an event for a change that did not happen).
-- Safe order: apply BEFORE the image. Additive only (a new table + a new function); the previous image never calls either.
-- Idempotent. No backfill: the rows that exist today stay as they are (their `granted_at` is their who/when-less origin).
-- measurable: every change of who is responsible / who approves contracts becomes a dated row (who, what, when): "how often does the owner
-- move the responsible", "who approved contracts on a given day".
SET search_path = social_wiring, public;
SET LOCAL lock_timeout = '5s';

CREATE TABLE IF NOT EXISTS social_wiring.processo_permissoes_eventos (
    id         UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id     UUID        NOT NULL,
    user_id    UUID        NOT NULL,
    permissao  TEXT        NOT NULL,
    acao       TEXT        NOT NULL CHECK (acao IN ('permissao_concedida', 'permissao_revogada')),
    quem       UUID        NOT NULL,
    quando     TIMESTAMPTZ NOT NULL DEFAULT now()
);
COMMENT ON TABLE social_wiring.processo_permissoes_eventos IS 'tier:org';
REVOKE ALL ON social_wiring.processo_permissoes_eventos FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.processo_permissoes_eventos TO service_role;
ALTER TABLE social_wiring.processo_permissoes_eventos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.processo_permissoes_eventos;
CREATE POLICY "service_role_bypass" ON social_wiring.processo_permissoes_eventos FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE INDEX IF NOT EXISTS idx_processo_permissoes_eventos_org ON social_wiring.processo_permissoes_eventos (org_id, quando DESC);
-- Append-only by PRIVILEGE (no trigger): the service role may only INSERT and SELECT this history, never UPDATE/DELETE.
REVOKE UPDATE, DELETE, TRUNCATE ON social_wiring.processo_permissoes_eventos FROM service_role;

-- Sets the holders of ONE capability of an org to exactly `p_users` (an empty array = nobody). The CHECK of `processo_permissoes` still
-- decides which capabilities exist. Returns the number of changed rows (0 = nothing changed, no event written).
CREATE OR REPLACE FUNCTION social_wiring.processo_permissoes_definir(p_org UUID, p_permissao TEXT, p_users UUID[], p_por UUID) RETURNS INTEGER
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_revogados UUID[];
    v_concedidos UUID[];
BEGIN
    -- one writer per (org, capability) at a time: two owners saving at once cannot interleave their diffs
    PERFORM pg_advisory_xact_lock(hashtext('processo_permissoes:' || p_org::text || ':' || p_permissao));
    SELECT coalesce(array_agg(user_id), '{}') INTO v_revogados FROM social_wiring.processo_permissoes
        WHERE org_id = p_org AND permissao = p_permissao AND NOT (user_id = ANY (coalesce(p_users, '{}')));
    SELECT coalesce(array_agg(DISTINCT u), '{}') INTO v_concedidos FROM unnest(coalesce(p_users, '{}')) AS u
        WHERE NOT EXISTS (SELECT 1 FROM social_wiring.processo_permissoes p WHERE p.org_id = p_org AND p.permissao = p_permissao AND p.user_id = u);
    DELETE FROM social_wiring.processo_permissoes WHERE org_id = p_org AND permissao = p_permissao AND user_id = ANY (v_revogados);
    INSERT INTO social_wiring.processo_permissoes (org_id, user_id, permissao) SELECT p_org, u, p_permissao FROM unnest(v_concedidos) AS u;
    INSERT INTO social_wiring.processo_permissoes_eventos (org_id, user_id, permissao, acao, quem)
        SELECT p_org, u, p_permissao, 'permissao_revogada', p_por FROM unnest(v_revogados) AS u
        UNION ALL
        SELECT p_org, u, p_permissao, 'permissao_concedida', p_por FROM unnest(v_concedidos) AS u;
    RETURN cardinality(v_revogados) + cardinality(v_concedidos);
END
$fn$;
REVOKE ALL ON FUNCTION social_wiring.processo_permissoes_definir(UUID, TEXT, UUID[], UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.processo_permissoes_definir(UUID, TEXT, UUID[], UUID) TO service_role;
