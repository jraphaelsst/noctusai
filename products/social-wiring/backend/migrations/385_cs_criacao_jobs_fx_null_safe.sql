-- ============================================================================
-- Migration 385 · social_wiring: cs_criacao_jobs_fx_check made NULL-safe
-- ============================================================================
-- WHY
-- ---
-- 363 declared `(custo_brl IS NULL OR fx_status = 'ok')`. With fx_status NULL and custo_brl = 1, `fx_status = 'ok'`
-- is NULL, so the CHECK passed (SQL three-valued logic: a CHECK only refuses FALSE): a BRL cost could be stored with
-- no exchange rate. Proven against prod by the db_guards probe sw363_job_brl_exige_fx_ok. The rule is "a BRL figure
-- needs an ok exchange rate", so the comparison must be NULL-safe: `fx_status IS NOT DISTINCT FROM 'ok'`.
--
-- HOW
-- ---
-- Drop + re-add the constraint NOT VALID (enforced for every new/updated row at once, no table scan under lock),
-- then VALIDATE only when no existing row violates it: existing data is never rewritten, and a violating row
-- leaves the constraint NOT VALID (still enforced going forward) for the owner to triage. Idempotent; backward
-- compatible with the previous image (it only refuses what 363 already meant to refuse).
-- ============================================================================

SET search_path = social_wiring, public;
SET lock_timeout = '5s';

ALTER TABLE social_wiring.cs_criacao_jobs DROP CONSTRAINT IF EXISTS cs_criacao_jobs_fx_check;
ALTER TABLE social_wiring.cs_criacao_jobs ADD CONSTRAINT cs_criacao_jobs_fx_check
  CHECK ((fx_status IS NULL OR fx_status IN ('ok', 'indisponivel', 'nao_aplicavel'))
         AND (custo_brl IS NULL OR fx_status IS NOT DISTINCT FROM 'ok')) NOT VALID;

DO $mig$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM social_wiring.cs_criacao_jobs
     WHERE NOT ((fx_status IS NULL OR fx_status IN ('ok', 'indisponivel', 'nao_aplicavel'))
                AND (custo_brl IS NULL OR fx_status IS NOT DISTINCT FROM 'ok'))
  ) THEN
    ALTER TABLE social_wiring.cs_criacao_jobs VALIDATE CONSTRAINT cs_criacao_jobs_fx_check;
  ELSE
    RAISE WARNING 'cs_criacao_jobs_fx_check left NOT VALID: existing rows store custo_brl without fx_status ok';
  END IF;
END
$mig$;
