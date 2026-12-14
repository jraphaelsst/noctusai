-- 426_processo_extracao_documentos.sql -- social_wiring: what was READ off a processo's documents and what the team CONFIRMED.
-- Each read runs through the seed document_extraction organ (per-org monthly budget, its transition log in
-- document_extraction_events, migration 421); the values read land here, never in an event: the processo_venda stream carries only
-- ids/enums (documento_extracao_solicitada|concluida|falhou|adiada, dados_da_parte_confirmados). `adiada` = the org's extraction
-- budget was spent: no paid read ran, the team asks for a new read later.
-- A confirmation/correction is a NEW row in processo_dados_confirmados: it never overwrites the extraction row (both append-only).
-- measurable: every extraction is dated (criada_em) with an enum outcome (situacao) and the model that read it; every confirmation
-- is dated (confirmado_em), attributed (confirmado_por) and says per field whether it was kept or corrected (origem).
SET search_path = social_wiring, public;

CREATE TABLE IF NOT EXISTS social_wiring.processo_documento_extracoes (
    extracao_id    UUID        PRIMARY KEY,
    org_id         UUID        NOT NULL,
    processo_id    UUID        NOT NULL,
    documento_id   UUID        NOT NULL,
    parte          TEXT        NOT NULL CHECK (parte IN ('comprador', 'vendedor')),
    categoria      TEXT        NOT NULL,
    tipo_documento TEXT        NOT NULL,
    situacao       TEXT        NOT NULL CHECK (situacao IN ('concluida', 'falhou', 'adiada')),
    campos         JSONB       NOT NULL DEFAULT '{}'::jsonb,
    modelo         TEXT,
    motivo_falha   TEXT        CHECK (motivo_falha IN ('arquivo_ausente', 'ilegivel', 'erro_do_leitor', 'orcamento_esgotado')),
    criada_em      TIMESTAMPTZ NOT NULL DEFAULT now()
);
COMMENT ON TABLE social_wiring.processo_documento_extracoes IS 'tier:org';
REVOKE ALL ON social_wiring.processo_documento_extracoes FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.processo_documento_extracoes TO service_role;
ALTER TABLE social_wiring.processo_documento_extracoes ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.processo_documento_extracoes;
CREATE POLICY "service_role_bypass" ON social_wiring.processo_documento_extracoes FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE UPDATE, DELETE, TRUNCATE ON social_wiring.processo_documento_extracoes FROM service_role;
CREATE INDEX IF NOT EXISTS idx_processo_documento_extracoes_doc ON social_wiring.processo_documento_extracoes (documento_id, criada_em DESC);

CREATE TABLE IF NOT EXISTS social_wiring.processo_dados_confirmados (
    confirmacao_id UUID        PRIMARY KEY,
    org_id         UUID        NOT NULL,
    processo_id    UUID        NOT NULL,
    parte          TEXT        NOT NULL CHECK (parte IN ('comprador', 'vendedor')),
    extracao_id    UUID        REFERENCES social_wiring.processo_documento_extracoes (extracao_id),
    campos         JSONB       NOT NULL,
    confirmado_por UUID        NOT NULL,
    confirmado_em  TIMESTAMPTZ NOT NULL DEFAULT now()
);
COMMENT ON TABLE social_wiring.processo_dados_confirmados IS 'tier:org';
REVOKE ALL ON social_wiring.processo_dados_confirmados FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.processo_dados_confirmados TO service_role;
ALTER TABLE social_wiring.processo_dados_confirmados ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.processo_dados_confirmados;
CREATE POLICY "service_role_bypass" ON social_wiring.processo_dados_confirmados FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE UPDATE, DELETE, TRUNCATE ON social_wiring.processo_dados_confirmados FROM service_role;
CREATE INDEX IF NOT EXISTS idx_processo_dados_confirmados_parte ON social_wiring.processo_dados_confirmados (processo_id, parte, confirmado_em);

-- Who should have collected each document of the SALE, who handed it over and how: the lead's vocabulary (423_pre_venda_documentos,
-- app.modules.documentos_coleta). Nullable: older rows and a file that is no checklist document (the contract the office drafted) have
-- none; a checklist upload always sends the type (service rule, tested).
-- measurable: per document, the expected collector (corretor|escritorio + broker) vs who delivered it and through which channel.
ALTER TABLE social_wiring.processo_documentos
    ADD COLUMN IF NOT EXISTS responsavel_coleta_tipo        TEXT CHECK (responsavel_coleta_tipo IN ('corretor', 'escritorio')),
    ADD COLUMN IF NOT EXISTS responsavel_coleta_corretor_id UUID,
    ADD COLUMN IF NOT EXISTS recebido_de_corretor_id        UUID,
    ADD COLUMN IF NOT EXISTS canal                          TEXT CHECK (canal IN ('whatsapp', 'email', 'presencial', 'sistema', 'outro'));
