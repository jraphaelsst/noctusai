-- ============================================================================
-- Migration 375 · social_wiring: Meta Ads per-property report (roadmap meta-ads-analytics-2026-11, slice S2b)
-- ============================================================================
-- WHY
-- ---
-- The per-property report is computed by the seed engine `noctusai_lib.integrations.meta.ads_kpis`
-- (`build_property_report(lifetime_rows, daily_rows, ...)`). It needs TWO kinds of ad-level rows:
--
--   * daily rows (`time_increment=1`) -- additive metrics per ad per Meta day. These fit the existing
--     `ads_insight_snapshots` (level 'ad', `date` = the Meta day, `raw` = the full Graph row) and need no DDL.
--   * the LIFETIME row per ad (`date_preset=maximum`, `time_increment=all_days`) -- reach, frequency, the
--     video retention curve and the watch averages are NOT additive, so they cannot be summed from daily rows;
--     Meta computes them over the whole span. A lifetime aggregate has no single Meta day, so it cannot live in
--     `ads_insight_snapshots` (`date NOT NULL` = the day the row measures; folding it in would make every
--     "sum the ad's rows" reader double count). It gets its own table, `ads_insight_windows`.
--
--   1. `ads_insight_windows` -- one row per (org, object, window_kind). `window_kind` is a CHECK enum; today only
--      'lifetime'. `raw` keeps the full Graph row so the engine is fed straight from storage; `captured_at` says
--      how fresh Meta's aggregate is (the report refreshes it when stale and serves `captured_at`).
--   2. `ads_objects.missing_since` -- the first sync run that no longer saw the object in Meta's listing
--      (S2a open risk 3: an ad Meta stops returning stayed in `ads_objects` forever, indistinguishable from a
--      live one). Marked, never deleted (its insight history stays joinable); cleared when Meta returns it again.
--
-- Records -> metrics: per ad, Meta's lifetime reach / frequency / retention curve at each capture; refresh
-- freshness (captured_at age); objects that disappeared from Meta per day (missing_since) and how long the
-- console showed them as live before this marker existed (synced_at vs missing_since).
-- measurable[ads_insight_windows]: a refreshable cache of Meta's own non-additive aggregate; the dated per-day history is ads_insight_snapshots
-- measurable: ads_objects.missing_since is a sync-observed mark; the object's own lifecycle history is ads_activity_events (Meta's change log)
--
-- tier:org (service-role only: the API reads/writes through the service-role client after the caller's org is
-- resolved; `authenticated` / `anon` get nothing).
-- Backward compatible with the previous image (N-1): one NEW table and one NULLABLE column the previous image
-- never writes nor reads. FORWARD-ONLY, IDEMPOTENT. NOT applied by the author.
-- ============================================================================

SET search_path = social_wiring, public;

DO $guard$
BEGIN
  IF to_regclass('social_wiring.ads_objects') IS NULL THEN
    RAISE EXCEPTION 'Migration 375 requires social_wiring.ads_objects (migration 030) -- apply it first';
  END IF;
END
$guard$;

SET LOCAL lock_timeout = '5s';

-- ----------------------------------------------------------------------------
-- 1. ads_insight_windows (Meta's non-additive window aggregates, per object)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS social_wiring.ads_insight_windows (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id        UUID NOT NULL,
    object_id     TEXT NOT NULL,
    level         TEXT NOT NULL CONSTRAINT ads_insight_windows_level_valido CHECK (level IN ('campaign', 'adset', 'ad')),
    window_kind   TEXT NOT NULL CONSTRAINT ads_insight_windows_kind_valido CHECK (window_kind IN ('lifetime')),
    -- Meta's own span for the aggregate (`date_start` / `date_stop` of the Graph row)
    date_start    DATE,
    date_stop     DATE,
    raw           JSONB NOT NULL,
    captured_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT ads_insight_windows_unico UNIQUE (org_id, object_id, window_kind)
);

ALTER TABLE social_wiring.ads_insight_windows ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "ads_insight_windows_service_role" ON social_wiring.ads_insight_windows;
CREATE POLICY "ads_insight_windows_service_role" ON social_wiring.ads_insight_windows
    FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE social_wiring.ads_insight_windows FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE social_wiring.ads_insight_windows TO service_role;
COMMENT ON TABLE social_wiring.ads_insight_windows IS 'tier:org';

-- ----------------------------------------------------------------------------
-- 2. ads_objects.missing_since (stale objects are marked, never deleted)
-- ----------------------------------------------------------------------------
ALTER TABLE social_wiring.ads_objects ADD COLUMN IF NOT EXISTS missing_since TIMESTAMPTZ;
