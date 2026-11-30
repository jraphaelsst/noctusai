-- ============================================================================
-- Migration 380 -- social_wiring.oauth_states: browser-bound, single-use OAuth `state` (security audit 2026-11-30, P1-B)
-- ============================================================================
-- WHY
-- ---
-- The 7 SW OAuth callbacks (integrations youtube / gmail / google_drive / meta / instagram, /api/youtube, /api/calendar)
-- trusted an HMAC-signed `{org}:{nonce}[:{marca}]:{hmac}` state. That proves "this server issued it" -- nothing more:
-- whoever started a flow could hand the consent URL to a victim and the callback would store the VICTIM's grant under
-- the attacker's org (login-CSRF / account linking), and a state could be replayed until the code expired.
-- The seed `SupabaseOAuthStateStore` (noctusai_lib.security.oauth.state_store) closes both: the state is an opaque
-- 256-bit token stored as its SHA-256, bound to sha256(nonce) of a host-only HttpOnly cookie set on the starting
-- browser, consumed ONCE by an atomic DELETE ... RETURNING, expiring after 10 minutes.
-- This is that store's table (shape = the seed docstring + the optional `context` column, which carries the marca the
-- new account links to -- server-side, so the browser can neither read nor swap it).
--
-- measurable: a transient nonce ledger (rows live <= 10 min and are deleted on consume); the durable fact -- an
-- account connected -- is recorded by integration_accounts / the credential store, not here.
-- FORWARD-ONLY, IDEMPOTENT, no SECURITY DEFINER. Service role only (the backend admin client); no browser grant.
-- ============================================================================

SET search_path = social_wiring, public;

CREATE TABLE IF NOT EXISTS social_wiring.oauth_states (
    state_hash              TEXT PRIMARY KEY,
    binding_hash            TEXT NOT NULL,
    provider                TEXT NOT NULL,
    org_id                  TEXT NOT NULL,
    user_id                 TEXT NOT NULL,
    redirect_uri            TEXT NOT NULL,
    encrypted_code_verifier TEXT NOT NULL,
    context                 TEXT NOT NULL DEFAULT '',
    expires_at              TIMESTAMPTZ NOT NULL,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_sw_oauth_states_expires ON social_wiring.oauth_states (expires_at);
CREATE INDEX IF NOT EXISTS idx_sw_oauth_states_flow ON social_wiring.oauth_states (provider, org_id, user_id);

ALTER TABLE social_wiring.oauth_states ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.oauth_states;
CREATE POLICY "service_role_bypass" ON social_wiring.oauth_states FOR ALL TO service_role USING (true) WITH CHECK (true);

COMMENT ON TABLE social_wiring.oauth_states IS 'tier:org';
REVOKE ALL ON social_wiring.oauth_states FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.oauth_states TO service_role;
