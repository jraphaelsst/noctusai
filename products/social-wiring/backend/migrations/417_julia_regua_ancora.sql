-- ============================================================================
-- Migration 417 -- social_wiring: regua tentativas get an ANCHOR and a "next business day at HH:MM" wait
-- ============================================================================
-- WHY
-- ---
-- Owner follow-up cadence (2026-12): at most 3 follow-ups while there is no reply -- touch 1 is 30 min after the
-- FIRST message, touch 2 is 4 h after the FIRST message (not after touch 1), touch 3 is 12:30 of the next BUSINESS
-- day. The regua so far only waited "N unit after the previous attempt". This adds:
--   ancora   'primeiro_envio' | 'tentativa_anterior' (default 'tentativa_anterior': every existing regua keeps
--            its behaviour byte for byte)
--   espera_unidade += 'dia_util_seguinte' (the first business day after the anchor's day) with `horario` (time of day,
--            required for that unit, forbidden otherwise); `espera_valor` is then 1 and unused.
-- The date math lives in the seed primitive noctusai_lib.primitives.cadencia (no SQL date logic here).
--
-- BACKWARD-COMPATIBLE with the previous image (new column has a default; old code never writes the new unit).
-- No policy / table / grant changes: the existing RLS on julia_regua_tentativas covers the new columns.
-- FORWARD-ONLY, IDEMPOTENT. PREREQUISITE: 271 + 287 (the julia_ rename).
-- ============================================================================

SET search_path = social_wiring, public;
SET LOCAL lock_timeout = '5s';

ALTER TABLE social_wiring.julia_regua_tentativas
    ADD COLUMN IF NOT EXISTS ancora  text NOT NULL DEFAULT 'tentativa_anterior',
    ADD COLUMN IF NOT EXISTS horario time;

ALTER TABLE social_wiring.julia_regua_tentativas DROP CONSTRAINT IF EXISTS julia_regua_tentativas_ancora_valida;
ALTER TABLE social_wiring.julia_regua_tentativas
    ADD CONSTRAINT julia_regua_tentativas_ancora_valida CHECK (ancora IN ('primeiro_envio', 'tentativa_anterior'));

ALTER TABLE social_wiring.julia_regua_tentativas DROP CONSTRAINT IF EXISTS julia_regua_tentativas_unidade_valida;
ALTER TABLE social_wiring.julia_regua_tentativas
    ADD CONSTRAINT julia_regua_tentativas_unidade_valida
    CHECK (espera_unidade IN ('minutos', 'horas', 'dias', 'dia_util_seguinte'));

ALTER TABLE social_wiring.julia_regua_tentativas DROP CONSTRAINT IF EXISTS julia_regua_tentativas_horario_valido;
ALTER TABLE social_wiring.julia_regua_tentativas
    ADD CONSTRAINT julia_regua_tentativas_horario_valido
    CHECK ((espera_unidade = 'dia_util_seguinte') = (horario IS NOT NULL));

COMMENT ON COLUMN social_wiring.julia_regua_tentativas.ancora IS
    'Migration 417: what the wait counts from -- the FIRST outbound of the cycle or the previous attempt.';
COMMENT ON COLUMN social_wiring.julia_regua_tentativas.horario IS
    'Migration 417: time of day (America/Sao_Paulo) for espera_unidade = dia_util_seguinte; NULL otherwise.';
