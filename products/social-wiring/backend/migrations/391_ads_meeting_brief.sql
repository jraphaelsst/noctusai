-- ============================================================================
-- Migration 391 -- weekly One x Senseys meeting: brief snapshot, quality feedback, versioned alert config
-- (roadmap meta-ads-intelligence, F1-C2). Sits on the seed `decisions` organ rendered by 390 (dec_sessions / dec_decisions /
-- dec_events); the three tables below are what the organ does not own.
--
-- ads_meeting_snapshots -- the brief AS SEEN when the meeting was opened (ADR-1: stored, never recomputed). One row per
--   meeting; one meeting per (org, week_start). It is the "previous meeting" a later brief compares against and the source of
--   every decision's trigger value. APPEND-ONLY by GRANT.
-- ads_meeting_feedback -- One's quality verdict per property per week (enum only, no free text: lead data never lands here).
--   APPEND-ONLY by GRANT; a correction is a new row with `supersedes_id`.
-- ads_meeting_configs -- the rotation / alert thresholds as a versioned per-org override of the shipped defaults.
--   APPEND-ONLY by GRANT; the latest `version` wins; `fingerprint` = sha256 of the resolved config (stamped on every snapshot).
--
-- Records -> metrics: meetings held / week, % of properties with feedback, feedback quality mix per reason, alert firings per
--   meeting (inside the snapshot), config changes over time.
--
-- measurable[ads_meeting_snapshots]: an immutable captured fact; it has no lifecycle of its own.
-- measurable[ads_meeting_feedback]: append-only verdict rows, the history IS the table.
-- measurable[ads_meeting_configs]: append-only version rows, the history IS the table.
-- tier:org (service-role only; the API checks the caller). Backward compatible with N-1: NEW tables nobody reads.
-- FORWARD-ONLY, IDEMPOTENT. NOT applied by the author.
-- ============================================================================

SET search_path = social_wiring, public;

DO $guard$
BEGIN
  IF to_regclass('social_wiring.dec_sessions') IS NULL THEN
    RAISE EXCEPTION 'Migration 391 requires social_wiring.dec_sessions (migration 390) -- apply it first';
  END IF;
END
$guard$;

CREATE TABLE IF NOT EXISTS social_wiring.ads_meeting_snapshots (
    id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id             UUID NOT NULL,
    session_id         UUID NOT NULL REFERENCES social_wiring.dec_sessions (id) ON DELETE RESTRICT,
    week_start         DATE NOT NULL,
    week_end           DATE NOT NULL,
    timezone_name      TEXT NOT NULL,
    config_version     INTEGER NOT NULL,
    config_fingerprint TEXT NOT NULL,
    brief              JSONB NOT NULL,
    captured_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT ads_meeting_snapshots_week UNIQUE (org_id, week_start),
    CONSTRAINT ads_meeting_snapshots_session UNIQUE (session_id)
);

CREATE TABLE IF NOT EXISTS social_wiring.ads_meeting_feedback (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id        UUID NOT NULL,
    session_id    UUID NOT NULL REFERENCES social_wiring.dec_sessions (id) ON DELETE RESTRICT,
    week_start    DATE NOT NULL,
    imovel_code   TEXT NOT NULL,
    quality       TEXT NOT NULL,
    reason        TEXT NOT NULL,
    supersedes_id UUID REFERENCES social_wiring.ads_meeting_feedback (id) ON DELETE RESTRICT,
    actor_id      UUID,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT ads_meeting_feedback_quality CHECK (quality IN ('bom', 'misto', 'ruim')),
    CONSTRAINT ads_meeting_feedback_reason CHECK (reason IN (
        'perfil_errado', 'mcmv_faixa', 'nao_responde', 'agendou_visita', 'so_pesquisando', 'sem_retorno', 'outro'))
);
CREATE INDEX IF NOT EXISTS idx_sw_ads_meeting_feedback_week
    ON social_wiring.ads_meeting_feedback (org_id, week_start, imovel_code, created_at DESC);

CREATE TABLE IF NOT EXISTS social_wiring.ads_meeting_configs (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id      UUID NOT NULL,
    version     INTEGER NOT NULL,
    config      JSONB NOT NULL,
    fingerprint TEXT NOT NULL,
    created_by  UUID,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT ads_meeting_configs_version UNIQUE (org_id, version),
    CONSTRAINT ads_meeting_configs_positive CHECK (version >= 1)
);

ALTER TABLE social_wiring.ads_meeting_snapshots ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "ads_meeting_snapshots_service_role" ON social_wiring.ads_meeting_snapshots;
CREATE POLICY "ads_meeting_snapshots_service_role" ON social_wiring.ads_meeting_snapshots
    FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE social_wiring.ads_meeting_snapshots FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT, INSERT ON TABLE social_wiring.ads_meeting_snapshots TO service_role;
COMMENT ON TABLE social_wiring.ads_meeting_snapshots IS 'tier:org';

ALTER TABLE social_wiring.ads_meeting_feedback ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "ads_meeting_feedback_service_role" ON social_wiring.ads_meeting_feedback;
CREATE POLICY "ads_meeting_feedback_service_role" ON social_wiring.ads_meeting_feedback
    FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE social_wiring.ads_meeting_feedback FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT, INSERT ON TABLE social_wiring.ads_meeting_feedback TO service_role;
COMMENT ON TABLE social_wiring.ads_meeting_feedback IS 'tier:org';

ALTER TABLE social_wiring.ads_meeting_configs ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "ads_meeting_configs_service_role" ON social_wiring.ads_meeting_configs;
CREATE POLICY "ads_meeting_configs_service_role" ON social_wiring.ads_meeting_configs
    FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE social_wiring.ads_meeting_configs FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT, INSERT ON TABLE social_wiring.ads_meeting_configs TO service_role;
COMMENT ON TABLE social_wiring.ads_meeting_configs IS 'tier:org';
