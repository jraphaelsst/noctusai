-- ============================================================================
-- Migration 388 -- ads_object_observations: append-only structure history (roadmap meta-ads-intelligence, F1-C1)
--
-- WHY. `ads_objects` is an UPSERT of the current state: name, status, budget, optimization goal, creative and parent
-- are overwritten on every sync, so "which creative ran on this ad in November", "when did the budget change" and the
-- structure on the day a decision was taken are lost for good. Every week without this table is history that cannot
-- be recovered (Meta's activity log covers only part of it and carries people's names).
--
-- ads_object_observations -- APPEND-ONLY: one row per campaign / ad set / ad whenever an observed attribute CHANGED
-- (the first sight of an object is its baseline row). `content_hash` is the sha256 of the attribute set, so the sync
-- skips an unchanged object by comparing with the latest hash of that object; a revert (A -> B -> A) is a new row
-- (history, not a set). Written by the existing hierarchy sync from the listings it ALREADY fetches: no Graph read.
--
-- Records -> metrics: structure changes per object / week, budget changes (daily, lifetime, CBO at campaign level),
-- creative swaps per ad and the creative running on a given day (the latest observation at or before it), time an
-- object stayed in a status, parent moves.
--
-- measurable[ads_object_observations]: this IS the dated history of ads_objects; no status of its own, nothing to log.
-- tier:org (service-role only). Append-only by GRANT (service_role: SELECT + INSERT, no UPDATE/DELETE).
-- Backward compatible with the previous image (N-1): one NEW table nobody reads. FORWARD-ONLY, IDEMPOTENT.
-- NOT applied by the author.
-- ============================================================================

SET search_path = social_wiring, public;

DO $guard$
BEGIN
  IF to_regclass('social_wiring.ads_objects') IS NULL THEN
    RAISE EXCEPTION 'Migration 388 requires social_wiring.ads_objects (migration 030) -- apply it first';
  END IF;
END
$guard$;

CREATE TABLE IF NOT EXISTS social_wiring.ads_object_observations (
    id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id                UUID NOT NULL,
    object_id             TEXT NOT NULL,
    level                 TEXT NOT NULL,
    observed_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    parent_id             TEXT,
    name                  TEXT,
    status                TEXT,
    effective_status      TEXT,
    daily_budget_cents    BIGINT,
    lifetime_budget_cents BIGINT,
    bid_strategy          TEXT,
    optimization_goal     TEXT,
    attribution_setting   TEXT,
    creative_id           TEXT,
    video_id              TEXT,
    content_hash          TEXT NOT NULL,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_sw_ads_object_observations_object
    ON social_wiring.ads_object_observations (org_id, object_id, observed_at DESC);

ALTER TABLE social_wiring.ads_object_observations ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "ads_object_observations_service_role" ON social_wiring.ads_object_observations;
CREATE POLICY "ads_object_observations_service_role" ON social_wiring.ads_object_observations
    FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE social_wiring.ads_object_observations FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT, INSERT ON TABLE social_wiring.ads_object_observations TO service_role;
COMMENT ON TABLE social_wiring.ads_object_observations IS 'tier:org';
