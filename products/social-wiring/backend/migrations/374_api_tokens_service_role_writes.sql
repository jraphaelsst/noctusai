-- ============================================================================
-- 374_api_tokens_service_role_writes.sql — Social Wiring (social_wiring)
--
-- api_tokens is written by the SERVICE ROLE only.
--
-- Why: 001 granted `authenticated` ALL on every social_wiring table and added two
-- RLS policies letting an org owner/admin INSERT and UPDATE their org's
-- api_tokens rows straight through PostgREST. Every legitimate write already goes
-- through the service role (the seed mint/rotate/revoke routes, the agents
-- control plane, `noctus.dev.platform_service_key`), so those grants were only
-- ever a bypass of the mint route's rules:
--   * an INSERT could set any scopes/issuer with a secret the caller chose —
--     incl. a platform service key (`platform:admin`, issuer `noctus-platform`),
--     which `require_platform_admin_or_service` accepts across orgs;
--   * an UPDATE could swap the `token_hash` of an existing key for one whose
--     secret the caller knows — hijacking it.
-- Reads stay as they were (org-scoped SELECT policy; the secret is stored only
-- as a SHA-256 digest).
--
-- Access tier: service (machine credentials; written by the service role only).
-- Forward-only + idempotent: REVOKE / DROP POLICY IF EXISTS replay safely, and
-- the running image (N-1) never wrote api_tokens with a user-scoped client.
-- KB § PATTERNS/security/access-tiers.md (row 6b).
-- ============================================================================

SET lock_timeout = '5s';

REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON social_wiring.api_tokens FROM authenticated, anon, PUBLIC;
GRANT ALL ON social_wiring.api_tokens TO service_role;

DROP POLICY IF EXISTS "api_tokens_insert_own_org_admin" ON social_wiring.api_tokens;
DROP POLICY IF EXISTS "api_tokens_update_own_org_admin" ON social_wiring.api_tokens;

COMMENT ON TABLE social_wiring.api_tokens IS 'tier:service';
