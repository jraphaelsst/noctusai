-- Migration: platform_watch_routines_rpc
-- Schema: public (core)
--
-- WHAT: ONE read for the platform watch's "missing routine" check: every registered job (public.scheduler_jobs)
--   with its schedule and the start time + status of its latest run (public.scheduler_runs), in a single call.
--   The alternative (one "latest run" read per job, as `operations_service._latest_run` does) is N+1 calls on a
--   5-minute poll. The watch reads it and applies `operations_service.overdue_since` to each row in Python,
--   so the schedule rule lives in one place.
-- Reads only: no table is created or changed. SECURITY INVOKER (service_role already owns both tables);
--   no browser role may execute it (REVOKE in this file). Access tier: service.
-- Backward-compatible (a new function). Re-runnable (CREATE OR REPLACE).
SET search_path = public, public;

CREATE OR REPLACE FUNCTION public.platform_watch_routines()
RETURNS TABLE (
    product            TEXT,
    job                TEXT,
    cron               TEXT,
    interval_seconds   INTEGER,
    timezone           TEXT,
    misfire_grace_time INTEGER,
    last_seen_at       TIMESTAMPTZ,
    last_started_at    TIMESTAMPTZ,
    last_status        TEXT
)
LANGUAGE sql
STABLE
SET search_path = pg_catalog, public, pg_temp
AS $$
    SELECT j.product, j.job, j.cron, j.interval_seconds, j.timezone, j.misfire_grace_time, j.last_seen_at,
           l.started_at, l.status
      FROM public.scheduler_jobs j
      LEFT JOIN LATERAL (
          SELECT r.started_at, r.status
            FROM public.scheduler_runs r
           WHERE r.product = j.product AND r.job = j.job
           ORDER BY r.started_at DESC
           LIMIT 1
      ) l ON true
$$;

COMMENT ON FUNCTION public.platform_watch_routines() IS
    'tier:service. Platform watch: every registered routine with its latest run (one call). Reads scheduler_jobs + scheduler_runs.';

REVOKE EXECUTE ON FUNCTION public.platform_watch_routines() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.platform_watch_routines() TO service_role;
