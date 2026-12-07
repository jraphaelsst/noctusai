-- ============================================================================
-- Migration 386 · social_wiring: ads_report_runs accepts scope_kind = 'account'
-- ============================================================================
-- WHY
-- ---
-- The account-level weekly brief (`noctus.meta-ads-account/v1`) is a report run like the property / campaign
-- ones: the same immutable row + `created` event written by the seed transition-log RPC
-- `ads_report_run_create` (384). 384's CHECK only knew 'property' | 'campaign'. The account run has
-- scope_key = 'account' (one scope per org; the org is the row's org_id).
--
-- HOW
-- ---
-- Drop + re-add the CHECK with the third value. Pure widening: every existing row satisfies it, the RPC
-- and the immutability trigger are untouched, and the previous image (which never writes 'account') is
-- unaffected. Idempotent. Apply BEFORE the image that serves POST /api/meta/ads/account/runs.
-- ============================================================================

SET search_path = social_wiring, public;
SET lock_timeout = '5s';

ALTER TABLE social_wiring.ads_report_runs DROP CONSTRAINT IF EXISTS ads_report_runs_scope_kind_valido;
ALTER TABLE social_wiring.ads_report_runs
    ADD CONSTRAINT ads_report_runs_scope_kind_valido CHECK (scope_kind IN ('property', 'campaign', 'account'));
