-- ============================================================================
-- Migration 393 · social_wiring: conversation retention events (sw-conversation-retention-dryrun, gap L1)
-- ============================================================================
-- The published Julia privacy notice promises 180 days of conversation data (julia_aviso_service.RETENCAO_DIAS); the
-- time-based purge (seed noctusai_lib.integrations.whatsapp.inbox.retention) records what it would delete (dry_run, the
-- DEFAULT) or deleted as APPEND-ONLY events here: counts + opaque chat refs (sha256 prefix), NO message content, NO
-- phone / raw chat id. `conversation_retention_events_runs` is the owner's read: one row per run.
-- Metrics enabled: idle chats / deal-linked exclusions / would-delete / erased / failed per run and per org.
-- Access tier: service (service role only; no browser grant). FORWARD-ONLY, IDEMPOTENT. NOT APPLIED by the author.
-- ============================================================================
-- measurable: this table IS the event record of a scheduled job (actor = the nightly retention job, no human); no actor column.
SET search_path = social_wiring, public;

-- transition-log-ok: conversation_retention_events run ledger of a scheduled job (counts per run/org), not the history of one state row; no state column to compare-and-set, so transition_log_migration does not fit
CREATE TABLE IF NOT EXISTS social_wiring.conversation_retention_events (
    id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    run_id                UUID NOT NULL,
    scope                 TEXT NOT NULL CHECK (scope IN ('org', 'run')),
    kind                  TEXT NOT NULL CHECK (kind IN ('retention_purge_simulated', 'retention_purge_executed')),
    mode                  TEXT NOT NULL CHECK (mode IN ('dry_run', 'delete')),
    org_id                UUID,
    retention_days        INTEGER NOT NULL CHECK (retention_days >= 1),
    cutoff                TIMESTAMPTZ NOT NULL,
    idle_count            INTEGER NOT NULL CHECK (idle_count >= 0),
    deal_linked_excluded  INTEGER NOT NULL CHECK (deal_linked_excluded >= 0),
    eligible_count        INTEGER NOT NULL CHECK (eligible_count >= 0),
    erased_count          INTEGER NOT NULL CHECK (erased_count >= 0),
    failed_count          INTEGER NOT NULL CHECK (failed_count >= 0),
    chat_refs             TEXT[] NOT NULL DEFAULT '{}',
    refs_truncated        BOOLEAN NOT NULL DEFAULT false,
    occurred_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK ((scope = 'run') = (org_id IS NULL)),
    CHECK (mode <> 'dry_run' OR erased_count = 0)
);
CREATE INDEX IF NOT EXISTS conversation_retention_events_run_idx ON social_wiring.conversation_retention_events (run_id, scope);
CREATE INDEX IF NOT EXISTS conversation_retention_events_time_idx ON social_wiring.conversation_retention_events (occurred_at DESC);
ALTER TABLE social_wiring.conversation_retention_events ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS service_role_select ON social_wiring.conversation_retention_events;
CREATE POLICY service_role_select ON social_wiring.conversation_retention_events FOR SELECT TO service_role USING (true);
DROP POLICY IF EXISTS service_role_insert ON social_wiring.conversation_retention_events;
CREATE POLICY service_role_insert ON social_wiring.conversation_retention_events FOR INSERT TO service_role WITH CHECK (true);
REVOKE ALL ON social_wiring.conversation_retention_events FROM PUBLIC, anon, authenticated;
REVOKE UPDATE, DELETE, TRUNCATE ON social_wiring.conversation_retention_events FROM service_role;
GRANT SELECT, INSERT ON social_wiring.conversation_retention_events TO service_role;
COMMENT ON TABLE social_wiring.conversation_retention_events IS 'tier:service';

CREATE OR REPLACE FUNCTION social_wiring.guard_conversation_retention_events_append_only()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = social_wiring, public
AS $$
BEGIN
    RAISE EXCEPTION 'append_only' USING ERRCODE = 'P0001';
END;
$$;
REVOKE ALL ON FUNCTION social_wiring.guard_conversation_retention_events_append_only() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.guard_conversation_retention_events_append_only() TO service_role;
DROP TRIGGER IF EXISTS guard_conversation_retention_events_append_only ON social_wiring.conversation_retention_events;
CREATE TRIGGER guard_conversation_retention_events_append_only
    BEFORE UPDATE OR DELETE ON social_wiring.conversation_retention_events
    FOR EACH ROW EXECUTE FUNCTION social_wiring.guard_conversation_retention_events_append_only();

-- The owner's read: one row per run, newest first (what a run found / erased, in counts).
CREATE OR REPLACE VIEW social_wiring.conversation_retention_events_runs WITH (security_invoker = true) AS
SELECT run_id, occurred_at, mode, retention_days, cutoff, idle_count, deal_linked_excluded,
       eligible_count, erased_count, failed_count
  FROM social_wiring.conversation_retention_events
 WHERE scope = 'run'
 ORDER BY occurred_at DESC;
REVOKE ALL ON social_wiring.conversation_retention_events_runs FROM PUBLIC, anon, authenticated;
GRANT SELECT ON social_wiring.conversation_retention_events_runs TO service_role;
COMMENT ON VIEW social_wiring.conversation_retention_events_runs IS 'tier:service';
