-- 406_jobs_lease_ownership.sql -- social_wiring: owner-checked job completion, failure and release
--
-- Instantiated from noctusai_lib/domain/jobs/migrations/jobs_lease_ownership.sql.template
-- (schema placeholder -> social_wiring), no other changes. FORWARD-ONLY. MIGRATION FILE ONLY -- not applied by this change.

-- ============================================================================
-- jobs lease ownership -- delta on top of jobs.sql.template
-- ============================================================================
--
-- Source: noctusai_lib/domain/jobs/migrations/jobs_lease_ownership.sql.template
--
-- Apply AFTER jobs.sql.template (a product that already carries the baseline
-- adds this as its next numbered migration; never edit the applied baseline).
--
-- Problem closed: `complete_job` / `fail_job` identified the job by id only. A
-- worker whose lease had expired (hung handler, failed heartbeat) and whose job
-- another worker had reclaimed could still finish the OTHER worker's running
-- job, or requeue it so a third worker ran it concurrently; `fail_job` could even
-- reopen a COMPLETED job. `p_worker_id` makes the statement owner-checked:
--   * given   -> only succeeds while status = 'running' AND worker_id matches
--                (complete_job: an already-completed job is still returned,
--                so a repeated complete stays idempotent). Zero rows = the
--                caller lost the lease (`LeaseLostError` in the repository).
--   * omitted -> legacy behaviour for callers without a worker identity
--                (admin / manual cancel / old application code), except that
--                `fail_job` no longer reopens a COMPLETED job.
--
-- Deploy order: this migration first, then the application code. It is also safe
-- the other way round (the repository falls back to the legacy call, loudly,
-- while the owner-checked RPC is not there yet) and old application code keeps
-- working against it (the new parameter defaults to NULL). The two legacy
-- signatures are dropped at the end so a call without `p_worker_id` resolves to
-- exactly one function.
--
-- Known limit: ownership is `worker_id`. Two live workers sharing one worker_id
-- cannot be told apart; a worker_id must be unique per process.
-- ============================================================================

SET search_path = social_wiring, public;

CREATE OR REPLACE FUNCTION social_wiring.complete_job(
    p_job_id    UUID,
    p_worker_id TEXT DEFAULT NULL
) RETURNS SETOF social_wiring.jobs
LANGUAGE plpgsql
SET search_path = social_wiring, public
AS $$
BEGIN
    RETURN QUERY
    UPDATE social_wiring.jobs
    SET status = 'completed',
        worker_id = NULL,
        lease_expires_at = NULL,
        updated_at = now()
    WHERE id = p_job_id
      AND status <> 'completed'
      AND (p_worker_id IS NULL OR (status = 'running' AND worker_id = p_worker_id))
    RETURNING *;

    IF NOT FOUND THEN
        RETURN QUERY
        SELECT * FROM social_wiring.jobs WHERE id = p_job_id AND status = 'completed';
    END IF;
END;
$$;


CREATE OR REPLACE FUNCTION social_wiring.fail_job(
    p_job_id              UUID,
    p_error               TEXT,
    p_max_retries         INT,
    p_backoff_seconds     NUMERIC,
    p_backoff_multiplier  NUMERIC,
    p_max_backoff_seconds NUMERIC,
    p_dead_letter         BOOLEAN DEFAULT FALSE,
    p_worker_id           TEXT DEFAULT NULL
) RETURNS SETOF social_wiring.jobs
LANGUAGE plpgsql
SET search_path = social_wiring, public
AS $$
DECLARE
    v_now TIMESTAMPTZ := now();
BEGIN
    RETURN QUERY
    UPDATE social_wiring.jobs
    SET status = CASE
            WHEN p_dead_letter OR retry_count >= p_max_retries THEN 'dead_letter'
            ELSE 'pending'
        END,
        retry_count = CASE
            WHEN p_dead_letter OR retry_count >= p_max_retries THEN retry_count
            ELSE retry_count + 1
        END,
        scheduled_for = CASE
            WHEN p_dead_letter OR retry_count >= p_max_retries THEN scheduled_for
            ELSE v_now + make_interval(
                secs => LEAST(
                    p_backoff_seconds * (p_backoff_multiplier ^ retry_count),
                    p_max_backoff_seconds
                )
            )
        END,
        last_error = p_error,
        worker_id = NULL,
        lease_expires_at = NULL,
        updated_at = v_now
    WHERE id = p_job_id
      AND (
            (p_worker_id IS NULL AND status <> 'completed')
            OR (status = 'running' AND worker_id = p_worker_id)
          )
    RETURNING *;

    -- Legacy (no worker) call on a COMPLETED job: leave it untouched and hand back
    -- the current row so the caller sees the real state; never reopen it.
    IF NOT FOUND AND p_worker_id IS NULL THEN
        RETURN QUERY
        SELECT * FROM social_wiring.jobs WHERE id = p_job_id AND status = 'completed';
    END IF;
END;
$$;


-- reschedule_job -- release a RUNNING job back to PENDING (not a failure; the
-- retry budget is untouched) in one owner-checked statement. Only the holder of
-- the lease may release it; zero rows = lease lost.
CREATE OR REPLACE FUNCTION social_wiring.reschedule_job(
    p_job_id        UUID,
    p_delay_seconds NUMERIC,
    p_worker_id     TEXT
) RETURNS SETOF social_wiring.jobs
LANGUAGE plpgsql
SET search_path = social_wiring, public
AS $$
BEGIN
    RETURN QUERY
    UPDATE social_wiring.jobs
    SET status = 'pending',
        scheduled_for = now() + make_interval(secs => p_delay_seconds),
        worker_id = NULL,
        lease_expires_at = NULL,
        updated_at = now()
    WHERE id = p_job_id AND status = 'running' AND worker_id = p_worker_id
    RETURNING *;
END;
$$;


-- The two legacy signatures are replaced by the ones above (new trailing parameter
-- with a default); drop them so a call without p_worker_id is not ambiguous.
DROP FUNCTION IF EXISTS social_wiring.complete_job(UUID);
DROP FUNCTION IF EXISTS social_wiring.fail_job(UUID, TEXT, INT, NUMERIC, NUMERIC, NUMERIC, BOOLEAN);

-- Queue RPCs are backend-only (service_role), same as the baseline's hardened copies.
REVOKE ALL ON FUNCTION social_wiring.complete_job(UUID, TEXT) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION social_wiring.fail_job(UUID, TEXT, INT, NUMERIC, NUMERIC, NUMERIC, BOOLEAN, TEXT) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION social_wiring.reschedule_job(UUID, NUMERIC, TEXT) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.complete_job(UUID, TEXT) TO service_role;
GRANT EXECUTE ON FUNCTION social_wiring.fail_job(UUID, TEXT, INT, NUMERIC, NUMERIC, NUMERIC, BOOLEAN, TEXT) TO service_role;
GRANT EXECUTE ON FUNCTION social_wiring.reschedule_job(UUID, NUMERIC, TEXT) TO service_role;
