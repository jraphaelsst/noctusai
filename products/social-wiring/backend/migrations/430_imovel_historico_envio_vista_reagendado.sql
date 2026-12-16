-- ============================================================================
-- Migration 430 -- social_wiring: imovel_historico learns two Vista-send outcomes of the imóvel YouTube video
-- ============================================================================
-- WHY
-- ---
-- Owner 2026-12-15: every horizontal video Julia publishes must end up in BOTH Social Wiring and the Vista listing
-- (`VideoDestaque` + the `Video` relation). The send now has four outcomes (`imovel_video_youtube_service`):
--   enviado_ao_vista        Vista took it (existing action)
--   envio_vista_falhou      Vista refused it for good -- 4xx, an unpublished listing, or retries exhausted (existing)
--   envio_vista_reagendado  NEW: Vista was unavailable (5xx / timeout / connection); an automatic retry is queued
--   envio_vista_ignorado    NEW: Vista does not apply (the org has no Vista credential)
-- so the whole lifecycle stays measurable in the action register (no extra `_eventos` table).
-- measurable: lifecycle events land in social_wiring.imovel_historico (envio_vista_reagendado / envio_vista_ignorado)
--
-- FORWARD-ONLY, IDEMPOTENT. Backward-compatible with the previous image (a widened CHECK only).
-- ============================================================================

SET search_path = social_wiring, public;
SET lock_timeout = '5s';

ALTER TABLE social_wiring.imovel_historico DROP CONSTRAINT IF EXISTS imovel_historico_acao_check;
ALTER TABLE social_wiring.imovel_historico ADD CONSTRAINT imovel_historico_acao_check CHECK (acao IN (
    'campo_atualizado', 'vista_prevaleceu', 'enviado_ao_vista', 'envio_vista_falhou',
    'aprovacao_pendente', 'aprovacao_decidida', 'video_youtube_definido', 'video_youtube_removido',
    'envio_vista_reagendado', 'envio_vista_ignorado'));

RESET lock_timeout;
