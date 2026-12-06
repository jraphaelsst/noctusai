-- 398_processo_documentos.sql -- social_wiring: documents of a processo de venda (SPEC D14/D26).
-- The BYTES live in the existing private bucket `social-wiring-documentos` (key {org}/processos/{processo}/{documento});
-- these rows are the metadata, the event `documento_anexado` (processo_venda stream) is the fact. Every signed-URL issuance is logged.
-- measurable: processo_documentos.estado changes are mirrored by events (documento_anexado / documento_removido_a_pedido);
-- processo_documento_acessos is append-only (who/when/which document).
SET search_path = social_wiring, public;

CREATE TABLE IF NOT EXISTS social_wiring.processo_documentos (
    documento_id   UUID        PRIMARY KEY,
    org_id         UUID        NOT NULL,
    processo_id    UUID        NOT NULL,
    parte          TEXT        NOT NULL CHECK (parte IN ('comprador', 'vendedor', 'imovel', 'venda')),
    tipo           TEXT        NOT NULL CHECK (tipo IN ('pessoal', 'certidao')),
    categoria      TEXT,
    trilha         TEXT,
    subetapa       TEXT,
    evidencia      TEXT        CHECK (evidencia IN ('sinal_comprovante', 'laudo', 'contrato_banco', 'itbi_comprovante', 'matricula', 'outro')),
    nome           TEXT        NOT NULL CHECK (char_length(nome) BETWEEN 1 AND 200),
    mime           TEXT        NOT NULL,
    tamanho_bytes  BIGINT      NOT NULL CHECK (tamanho_bytes BETWEEN 1 AND 52428800),
    storage_key    TEXT        NOT NULL,
    estado         TEXT        NOT NULL DEFAULT 'pendente' CHECK (estado IN ('pendente', 'confirmado', 'removido')),
    enviado_por    UUID        NOT NULL,
    criado_em      TIMESTAMPTZ NOT NULL DEFAULT now(),
    confirmado_em  TIMESTAMPTZ
);
COMMENT ON TABLE social_wiring.processo_documentos IS 'tier:org';
REVOKE ALL ON social_wiring.processo_documentos FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.processo_documentos TO service_role;
ALTER TABLE social_wiring.processo_documentos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.processo_documentos;
CREATE POLICY "service_role_bypass" ON social_wiring.processo_documentos FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE INDEX IF NOT EXISTS idx_processo_documentos_proc ON social_wiring.processo_documentos (processo_id, criado_em);
CREATE TABLE IF NOT EXISTS social_wiring.processo_documento_acessos (
    id           UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id       UUID        NOT NULL,
    processo_id  UUID        NOT NULL,
    documento_id UUID        NOT NULL,
    user_id      UUID        NOT NULL,
    em           TIMESTAMPTZ NOT NULL DEFAULT now()
);
COMMENT ON TABLE social_wiring.processo_documento_acessos IS 'tier:org';
REVOKE ALL ON social_wiring.processo_documento_acessos FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.processo_documento_acessos TO service_role;
ALTER TABLE social_wiring.processo_documento_acessos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.processo_documento_acessos;
CREATE POLICY "service_role_bypass" ON social_wiring.processo_documento_acessos FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE UPDATE, DELETE, TRUNCATE ON social_wiring.processo_documento_acessos FROM service_role;
CREATE INDEX IF NOT EXISTS idx_processo_documento_acessos_doc ON social_wiring.processo_documento_acessos (documento_id, em DESC);
