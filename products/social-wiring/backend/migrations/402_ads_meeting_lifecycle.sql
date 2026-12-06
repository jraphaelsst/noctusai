-- ============================================================================
-- Migration 402 -- weekly One x Senseys meeting: close / reopen lifecycle (roadmap meta-ads-intelligence).
-- A meeting is opened by its snapshot row (391); this table holds what happens to it AFTERWARDS: `closed` (the owner ends the
-- meeting; new decisions and quality feedback are refused) and `reopened` (an org admin undoes a mistaken close). The CURRENT
-- state is DERIVED from the latest event (no status column to UPDATE); close and reopen both stay in the history.
-- Grading the OUTCOME of past decisions is NOT blocked by a closed meeting (it happens in later meetings).
--
-- ads_meeting_events -- APPEND-ONLY by GRANT (SELECT, INSERT only); who (actor_id) and when (created_at) for every transition.
--
-- Records -> metrics: meetings closed / week, time from open to close, reopen rate (closed by mistake), decisions + feedback
--   refused because the meeting was closed (API log), who closes.
--
-- measurable[ads_meeting_events]: append-only lifecycle rows; the history IS the table.
-- tier:org (service-role only; the API checks the caller). Backward compatible with N-1: a NEW table N-1 never reads
-- (a meeting with no event is "aberta").
-- NOC-REMEDIATE[decisions-session-lifecycle]: close/reopen is generic to any meeting-shaped decisions session; lift it into the
--   seed decisions organ (service + store + organ migration) when a second consumer needs it -- 2026-12-06.
-- FORWARD-ONLY, IDEMPOTENT. NOT applied by the author.
-- ============================================================================

SET search_path = social_wiring, public;

DO $guard$
BEGIN
  IF to_regclass('social_wiring.dec_sessions') IS NULL THEN
    RAISE EXCEPTION 'Migration 402 requires social_wiring.dec_sessions (migration 390) -- apply it first';
  END IF;
  IF to_regclass('social_wiring.ads_meeting_snapshots') IS NULL THEN
    RAISE EXCEPTION 'Migration 402 requires social_wiring.ads_meeting_snapshots (migration 391) -- apply it first';
  END IF;
END
$guard$;

CREATE TABLE IF NOT EXISTS social_wiring.ads_meeting_events (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id     UUID NOT NULL,
    session_id UUID NOT NULL REFERENCES social_wiring.dec_sessions (id) ON DELETE RESTRICT,
    event_type TEXT NOT NULL,
    actor_id   UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT ads_meeting_events_type CHECK (event_type IN ('closed', 'reopened'))
);
CREATE INDEX IF NOT EXISTS idx_sw_ads_meeting_events_session
    ON social_wiring.ads_meeting_events (org_id, session_id, created_at DESC);

ALTER TABLE social_wiring.ads_meeting_events ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "ads_meeting_events_service_role" ON social_wiring.ads_meeting_events;
CREATE POLICY "ads_meeting_events_service_role" ON social_wiring.ads_meeting_events
    FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE social_wiring.ads_meeting_events FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT, INSERT ON TABLE social_wiring.ads_meeting_events TO service_role;
COMMENT ON TABLE social_wiring.ads_meeting_events IS 'tier:org';
