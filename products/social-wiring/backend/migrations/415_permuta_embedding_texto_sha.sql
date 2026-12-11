-- Fingerprint of the exact text each permuta vector was computed from.
--
-- Owner rule (2026-12-09): never pay for an embedding whose input text did not
-- change, never keep a vector whose input text did. "Done" used to mean "has a
-- vector", cleared by ANY edit to the row (billing a re-embed for a phone
-- change) while catalog / interest edits cleared nothing (stale vectors).
-- A row is now done iff sha256 of the CURRENT text matches the stored sha AND
-- embedding_provider/embedding_modelo match (seed primitive
-- noctusai_lib.primitives.input_fingerprint).
--
-- NULL on existing rows is correct: no recorded input = unidentifiable = redone
-- once. Backward-compatible with the previous image (nullable ADD COLUMN).
-- Idempotent.

SET search_path = social_wiring, public;

ALTER TABLE social_wiring.permuta_ativos
    ADD COLUMN IF NOT EXISTS embedding_texto_sha TEXT,
    ADD COLUMN IF NOT EXISTS embedding_interesses_texto_sha TEXT;

COMMENT ON COLUMN social_wiring.permuta_ativos.embedding_texto_sha IS
    'sha256 of the profile text the `embedding` vector was computed from. Mismatch with the current text = stale.';
COMMENT ON COLUMN social_wiring.permuta_ativos.embedding_interesses_texto_sha IS
    'sha256 of the interests text the `embedding_interesses` vector was computed from. Mismatch = stale.';
