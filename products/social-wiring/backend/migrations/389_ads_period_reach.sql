-- ============================================================================
-- Migration 389 -- ads_period_reach: unique reach per period (roadmap meta-ads-intelligence, F1-C1)
--
-- WHY. Reach is NOT additive: summing daily reach over a week (or the reach of two ads of one property) counts the same
-- person several times, so "frequency" derived from daily rows (impressions / sum of daily reach) is a daily average
-- (~1.0-1.3), never the Ads Manager frequency (~1.8-2 = rotate the creative). The only correct number is Meta's own
-- unique reach for the exact window, so it is stored AS a window.
--
-- Sibling table instead of widening `ads_insight_windows` (382): that table holds the lifetime `raw` aggregate keyed
-- (org, object, window_kind) with live readers/upserts on exactly that key; widening it means an expand/contract of its
-- unique constraint + CHECK under those readers. A sibling is expand-only, typed (reach / impressions / frequency are
-- first-class columns, not JSON), and its natural key (level, object, date_start, date_stop) covers the week (Fri -> Thu
-- in the ad account's timezone), the current partial week and any arbitrary since/until with one shape.
--
-- No CHECK/trigger guards (precedent: 387): level / period_kind / non-negative values are derived by the one writer
-- (`AdsSyncService.load_period_reach`), not user input.
--
-- Closed weeks are immutable once fetched; the partial week and a custom period are refreshed in place (upsert on the
-- natural key; `captured_at` says when Meta was asked).
--
-- Records -> metrics: unique reach and frequency per ad / week, rotation signal (frequency >= ~1.8), reach decay.
--
-- measurable[ads_period_reach]: a refreshable cache of Meta's own non-additive aggregate for one window; the dated daily
-- history is ads_insight_snapshots. tier:org (service-role only).
-- Backward compatible with the previous image (N-1): one NEW table nobody reads. FORWARD-ONLY, IDEMPOTENT.
-- NOT applied by the author.
-- ============================================================================

SET search_path = social_wiring, public;

DO $guard$
BEGIN
  IF to_regclass('social_wiring.ads_insight_windows') IS NULL THEN
    RAISE EXCEPTION 'Migration 389 requires social_wiring.ads_insight_windows (migration 382) -- apply it first';
  END IF;
END
$guard$;

CREATE TABLE IF NOT EXISTS social_wiring.ads_period_reach (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id        UUID NOT NULL,
    level         TEXT NOT NULL,
    object_id     TEXT NOT NULL,
    period_kind   TEXT NOT NULL,
    date_start    DATE NOT NULL,
    date_stop     DATE NOT NULL,
    timezone_name TEXT,
    reach         BIGINT NOT NULL,
    impressions   BIGINT NOT NULL,
    frequency     NUMERIC(10, 4),
    captured_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT ads_period_reach_unico UNIQUE (org_id, level, object_id, date_start, date_stop)
);
CREATE INDEX IF NOT EXISTS idx_sw_ads_period_reach_period ON social_wiring.ads_period_reach (org_id, level, date_start, date_stop);

ALTER TABLE social_wiring.ads_period_reach ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "ads_period_reach_service_role" ON social_wiring.ads_period_reach;
CREATE POLICY "ads_period_reach_service_role" ON social_wiring.ads_period_reach
    FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE social_wiring.ads_period_reach FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE social_wiring.ads_period_reach TO service_role;
COMMENT ON TABLE social_wiring.ads_period_reach IS 'tier:org';
