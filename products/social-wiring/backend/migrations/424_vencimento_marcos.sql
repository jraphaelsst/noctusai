-- ============================================================================
-- Migration 422 -- social_wiring: payment-due MARCOS (parcelas + termos deadlines)
-- ============================================================================
-- WHY: One's operator dates parcelas by EVENTS, not only by calendar dates:
-- "na apresentação do boleto do financiamento", "em 30 dias corridos da
-- assinatura do contrato particular", "na assinatura da escritura", "na
-- assinatura do contrato de financiamento". Until now that went into the free
-- text `evento` (not measurable, not validated). The owner also wants the SAME
-- vocabulary for the deal's financing deadline and escritura deadline, which
-- the termos did not carry at all.
--
-- ONE vocabulary (`app.modules.card_hub.marcos_prazo.MARCOS_PRAZO`):
--   data | apresentacao_boleto_financiamento | assinatura_contrato_particular
--   | assinatura_escritura | assinatura_contrato_financiamento
-- and the posse shape (`posse_prazo_dias` + `posse_marco`, migration 114):
-- `*_prazo_dias` = N dias corridos counted FROM the marco (null/0 = at the
-- marco itself). 'data' = a fixed date (parcelas keep `vencimento` +
-- `vencimento_precisao` dia|mes; termos carry `*_prazo_data`).
--
-- Like migration 294 (`vencimento_precisao`) there is NO DB CHECK on the
-- vocabulary: the closed set is enforced at the HTTP boundary (Literal) and in
-- the service (`marcos_prazo.validar`), the house precedent for these columns.
--
-- Backfill: a parcela that already has a calendar `vencimento` is a 'data'
-- marco. Readers also treat `vencimento_marco IS NULL AND vencimento IS NOT
-- NULL` as 'data' (machine writers predating this column).
-- Safe order: apply BEFORE the image (additive columns; the old image ignores
-- them). Idempotent.
-- measurable: how deals are scheduled (share of parcelas tied to the financing
-- / escritura / contract signing vs fixed dates); deadlines become queryable.
-- ============================================================================
SET search_path = social_wiring, public;
SET LOCAL lock_timeout = '5s';

ALTER TABLE social_wiring.atendimento_negociacao_parcelas
    ADD COLUMN IF NOT EXISTS vencimento_marco TEXT,
    ADD COLUMN IF NOT EXISTS vencimento_prazo_dias INTEGER;

UPDATE social_wiring.atendimento_negociacao_parcelas
   SET vencimento_marco = 'data'
 WHERE vencimento IS NOT NULL AND vencimento_marco IS NULL;

ALTER TABLE social_wiring.atendimento_negociacao_termos
    ADD COLUMN IF NOT EXISTS financiamento_prazo_marco TEXT,
    ADD COLUMN IF NOT EXISTS financiamento_prazo_dias INTEGER,
    ADD COLUMN IF NOT EXISTS financiamento_prazo_data DATE,
    ADD COLUMN IF NOT EXISTS escritura_prazo_marco TEXT,
    ADD COLUMN IF NOT EXISTS escritura_prazo_dias INTEGER,
    ADD COLUMN IF NOT EXISTS escritura_prazo_data DATE;

COMMENT ON COLUMN social_wiring.atendimento_negociacao_parcelas.vencimento_marco IS
    'marcos_prazo.MARCOS_PRAZO; data = vencimento/vencimento_precisao (migration 424)';
COMMENT ON COLUMN social_wiring.atendimento_negociacao_parcelas.vencimento_prazo_dias IS
    'dias corridos a contar do marco (null/0 = no próprio marco) (migration 424)';
COMMENT ON COLUMN social_wiring.atendimento_negociacao_termos.financiamento_prazo_marco IS
    'prazo para assinar o contrato de financiamento: marcos_prazo.MARCOS_PRAZO (migration 424)';
COMMENT ON COLUMN social_wiring.atendimento_negociacao_termos.escritura_prazo_marco IS
    'prazo para assinar a escritura: marcos_prazo.MARCOS_PRAZO (migration 424)';
