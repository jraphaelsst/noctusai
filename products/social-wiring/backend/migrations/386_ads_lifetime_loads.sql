-- ============================================================================
-- Migration 386 -- ads_lifetime_loads: the lifetime-backfill ledger (roadmap meta-ads-analytics-2026-11, slice B)
--
-- WHY. The ad-level sync pulled an ad's lifetime aggregate (`ads_insight_windows`, window_kind lifetime) only for ads
-- that DELIVERED in the last 3 days or fell inside the progressive 90-day daily backfill; an ad that stopped
-- delivering before ad-level sync began (S2b, ~2026-11-28) never got a lifetime row nor daily history, so the
-- property report was a silent floor (ONE10341: 1 ad / R$ 1.686,19 stored vs 4 ads / R$ 2.332,24 on Meta live).
--
-- ads_lifetime_loads -- APPEND-ONLY ledger, sibling of `ads_history_loads` (384): one row per Graph lifetime call of
-- the one-off backfill (`AdsSyncService.backfill_lifetime`): which ads were asked (`object_ids`), how many Meta
-- answered (`ads_with_rows`; Graph returns NO row for an ad that never delivered, so "asked, no row" is a recorded
-- fact, not unknown), and the daily rows loaded for them. "Which coded ads still need their lifetime?" is DERIVED
-- (ads in ads_objects minus the ads in any ledger row), never a hand-kept flag; a run that is blocked mid-way resumes
-- from the ledger.
--
-- Records -> metrics: ads backfilled per run, ads asked vs ads Meta had data for (dead-ad share), backfill progress
-- and duration (created_at), daily rows recovered per ad.
--
-- tier:org (service-role only). Backward compatible with the previous image (N-1): one NEW table nobody reads.
-- FORWARD-ONLY, IDEMPOTENT. NOT applied by the author.
-- ============================================================================

SET search_path = social_wiring, public;

DO $guard$
BEGIN
  IF to_regclass('social_wiring.ads_history_loads') IS NULL THEN
    RAISE EXCEPTION 'Migration 386 requires social_wiring.ads_history_loads (migration 384) -- apply it first';
  END IF;
END
$guard$;

-- Append-only by GRANT (service_role gets SELECT + INSERT only), like the rest of the module's ledgers that need no
-- trigger; no CHECK / trigger guards (the writer is one service method; the values are counts it derives).
CREATE TABLE IF NOT EXISTS social_wiring.ads_lifetime_loads (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id         UUID NOT NULL,
    object_ids     TEXT[] NOT NULL,
    ads_with_rows  INTEGER NOT NULL,
    daily_rows     INTEGER NOT NULL,
    source         TEXT NOT NULL,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_sw_ads_lifetime_loads_org ON social_wiring.ads_lifetime_loads (org_id, created_at DESC);

ALTER TABLE social_wiring.ads_lifetime_loads ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "ads_lifetime_loads_service_role" ON social_wiring.ads_lifetime_loads;
CREATE POLICY "ads_lifetime_loads_service_role" ON social_wiring.ads_lifetime_loads
    FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE social_wiring.ads_lifetime_loads FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT, INSERT ON TABLE social_wiring.ads_lifetime_loads TO service_role;
COMMENT ON TABLE social_wiring.ads_lifetime_loads IS 'tier:org';
