-- 423_pre_venda_documentos.sql -- social_wiring: documents of a LEAD (pre_venda case), stage map of 2026-12-11.
-- The owner's map moves the first documents before the sale exists: the buyer's identity before the visit, the credit papers after it, the
-- property registry + IPTU before the proposal. A lead case has no processo yet, so its files get their own metadata table, mirroring
-- processo_documentos (398): BYTES in the existing private bucket `social-wiring-documentos` (key {org}/pre_venda/{caso}/{documento}); these
-- rows are the metadata; the event `documento_anexado` (pre_venda_caso stream) is the fact. When the lead becomes a sale, each confirmed row is
-- carried into processo_documentos BY REFERENCE (same storage_key, no byte copy) plus a `documento_anexado` on the sale's stream.
-- Every signed-URL issuance is logged (pre_venda_documento_acessos, append-only by privilege).
-- measurable: who should have collected each document (responsavel_coleta_*), who actually handed it over (recebido_de_corretor_id + canal),
-- at which catalog stage (etapa) and at which stage the lead was (etapa_do_caso) -- the per-category x stage responsibility map and the
-- per-broker "should have collected vs handed over" read (GET /api/assistant/pre-venda/documentos/responsabilidades).
-- Safe order: apply BEFORE the image (new objects only; the previous image never touches them). Idempotent. tier:org, service-role only.
SET search_path = social_wiring, public;

CREATE TABLE IF NOT EXISTS social_wiring.pre_venda_documentos (
    documento_id                  UUID        PRIMARY KEY,
    org_id                        UUID        NOT NULL,
    caso_id                       UUID        NOT NULL,
    parte                         TEXT        NOT NULL CHECK (parte IN ('comprador', 'vendedor', 'imovel', 'venda')),
    tipo                          TEXT        NOT NULL CHECK (tipo IN ('pessoal', 'certidao', 'contrato')),
    categoria                     TEXT        NOT NULL CHECK (char_length(categoria) BETWEEN 1 AND 60),
    etapa                         TEXT        NOT NULL CHECK (etapa IN ('primeiro_contato', 'antes_da_visita', 'credito', 'proposta')),
    etapa_do_caso                 TEXT        CHECK (etapa_do_caso IN ('primeiro_contato', 'antes_da_visita', 'credito', 'proposta')),
    nome                          TEXT        NOT NULL CHECK (char_length(nome) BETWEEN 1 AND 200),
    mime                          TEXT        NOT NULL,
    tamanho_bytes                 BIGINT      NOT NULL CHECK (tamanho_bytes BETWEEN 1 AND 52428800),
    storage_key                   TEXT        NOT NULL,
    estado                        TEXT        NOT NULL DEFAULT 'pendente' CHECK (estado IN ('pendente', 'confirmado', 'removido')),
    enviado_por                   UUID        NOT NULL,
    responsavel_coleta_tipo       TEXT        NOT NULL CHECK (responsavel_coleta_tipo IN ('corretor', 'escritorio')),
    responsavel_coleta_corretor_id UUID,
    recebido_de_corretor_id       UUID,
    canal                         TEXT        CHECK (canal IN ('whatsapp', 'email', 'presencial', 'sistema', 'outro')),
    criado_em                     TIMESTAMPTZ NOT NULL DEFAULT now(),
    confirmado_em                 TIMESTAMPTZ
    -- the corretor/escritorio <-> corretor_id coherence is the service's rule (DocumentoLeadIn + documentos.iniciar, tested), not a guard here
);
COMMENT ON TABLE social_wiring.pre_venda_documentos IS 'tier:org';
REVOKE ALL ON social_wiring.pre_venda_documentos FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.pre_venda_documentos TO service_role;
ALTER TABLE social_wiring.pre_venda_documentos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.pre_venda_documentos;
CREATE POLICY "service_role_bypass" ON social_wiring.pre_venda_documentos FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE INDEX IF NOT EXISTS idx_pre_venda_documentos_caso ON social_wiring.pre_venda_documentos (caso_id, criado_em);
CREATE INDEX IF NOT EXISTS idx_pre_venda_documentos_org_estado ON social_wiring.pre_venda_documentos (org_id, estado);

CREATE TABLE IF NOT EXISTS social_wiring.pre_venda_documento_acessos (
    id           UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id       UUID        NOT NULL,
    caso_id      UUID        NOT NULL,
    documento_id UUID        NOT NULL,
    user_id      UUID        NOT NULL,
    em           TIMESTAMPTZ NOT NULL DEFAULT now()
);
COMMENT ON TABLE social_wiring.pre_venda_documento_acessos IS 'tier:org';
REVOKE ALL ON social_wiring.pre_venda_documento_acessos FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.pre_venda_documento_acessos TO service_role;
ALTER TABLE social_wiring.pre_venda_documento_acessos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.pre_venda_documento_acessos;
CREATE POLICY "service_role_bypass" ON social_wiring.pre_venda_documento_acessos FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE UPDATE, DELETE, TRUNCATE ON social_wiring.pre_venda_documento_acessos FROM service_role;
CREATE INDEX IF NOT EXISTS idx_pre_venda_documento_acessos_doc ON social_wiring.pre_venda_documento_acessos (documento_id, em DESC);
