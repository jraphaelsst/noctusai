-- ============================================================================
-- 437 — certidao_resultados: the PEDIDO of a two-step TJSP certidão
--
-- The TJSP does not hand the certidão back to the request: `pedido-certidao`
-- (e-SAJ) answers with a protocol, and the PDF is fetched later with it. These
-- columns hold that protocol and the state of the fetch, so an open pedido is
-- never made (and billed) twice and a restart loses nothing:
--   pedido_numero          the court's protocol; NULL = no pedido on this row
--   pedido_data            the date the court gave it (the fetch needs it)
--   pedido_solicitado_em   when WE called the source — the shared e-SAJ
--                          cooldown reads it (`api_requested_at` is also moved
--                          by a manual upload, so it cannot)
--   pedido_tentativas      fetch attempts made (bounded in the code)
--   pedido_proxima_em      when the sweep may try the fetch again; NULL = never
--
-- Must be applied BEFORE the code that reads it is deployed: every certidão
-- list selects these columns by name.
--
-- Forward-only, idempotent, no data touched. No CHECK/UNIQUE/trigger.
-- ============================================================================

SET search_path = social_wiring, public;

ALTER TABLE social_wiring.certidao_resultados
    ADD COLUMN IF NOT EXISTS pedido_numero text,
    ADD COLUMN IF NOT EXISTS pedido_data date,
    ADD COLUMN IF NOT EXISTS pedido_solicitado_em timestamptz,
    ADD COLUMN IF NOT EXISTS pedido_tentativas integer,
    ADD COLUMN IF NOT EXISTS pedido_proxima_em timestamptz;

COMMENT ON COLUMN social_wiring.certidao_resultados.pedido_numero IS
    'Protocol of the certidão request at the court (TJSP). A pedido is a receipt, never a certidão: the row is not sucesso until the PDF is stored.';
COMMENT ON COLUMN social_wiring.certidao_resultados.pedido_data IS
    'Date the court gave the pedido; required to fetch the PDF.';
COMMENT ON COLUMN social_wiring.certidao_resultados.pedido_solicitado_em IS
    'When the pedido call was made (also on a failed call): the source cooldown is measured from it.';
COMMENT ON COLUMN social_wiring.certidao_resultados.pedido_tentativas IS
    'Attempts made to fetch the PDF of pedido_numero.';
COMMENT ON COLUMN social_wiring.certidao_resultados.pedido_proxima_em IS
    'When the sweep may try to fetch the PDF again; NULL = no automatic fetch scheduled.';

-- The sweep reads only the rows with a fetch scheduled.
CREATE INDEX IF NOT EXISTS idx_certidao_resultados_pedido_proxima
    ON social_wiring.certidao_resultados (pedido_proxima_em)
    WHERE pedido_proxima_em IS NOT NULL;
