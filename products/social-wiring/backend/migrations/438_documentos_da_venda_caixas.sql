-- ============================================================================
-- Migration 438 · social_wiring: the sale's and the lead's checklist files live in their OWNER BOX
-- ============================================================================
-- WHY
-- ---
-- Owner rule (2026-12-16 / 2026-12-18): what is personal is kept with the PERSON, what is about the property with the
-- IMÓVEL, and the negotiation keeps only what is born of the negotiation. Migration 435 did it for the card hub; the
-- sale checklist (`processo_documentos`) and the lead's (`pre_venda_documentos`) still kept every file on the deal.
--
-- SHAPE
--   processo_documentos /    + caixa, caixa_documento_id, caixa_em: WHERE the file was filed (all three or none). The row
--   pre_venda_documentos       keeps `estado = 'confirmado'`: it is the receipt of the upload (who should have collected
--                              it, the reading, the access log), never a second copy -- the box row points at the SAME
--                              storage object. A row without a pointer whose tipo has a box is "sem dono definido".
--   processo_documentos.parte  the CHECK of 398 gains conjuge_comprador / conjuge_vendedor: the checklist asks the
--                              spouse's identity (2026-12-16) and the upload was refused by the database.
--   cliente_documentos         + origem_tabela (documento_origem_id may now name a row of the two tables above).
--   empresa_documentos         + documento_origem_id (UNIQUE: idempotent), origem_tabela.
--   cliente_documento_tipos    + the checklist's coarse person tipos. `ativo = false`: they are written by the checklist,
--                              never offered in the person's own upload list (which asks the precise tipo). retencao_dias
--                              NULL: the storage object is shared with the sale, whose clock is the sale's.
--   documento_da_venda_para_caixa(...)  ONE transaction: insert the box row by reference (or link the live one that
--                              already points at the same object), mark the origin, append the event. Idempotent. A
--                              person merged into another is answered by the survivor.
--
-- Safe order: apply BEFORE the image (additive; widened CHECK). Idempotent. tier:org, service-role only.
-- ============================================================================

SET search_path = social_wiring, public;

-- ─── 1. The checklist's coarse person tipos ──────────────────────────────

INSERT INTO social_wiring.cliente_documento_tipos
    (tipo_documento, categoria_lgpd, retencao_dias, identidade, ativo, descricao)
VALUES
    ('documento_identidade',   'identidade', NULL, false, false, 'Documento de identidade (RG e CPF, CNH ou CIN), enviado no checklist da venda'),
    ('certidao_estado_civil',  'identidade', NULL, false, false, 'Certidão de nascimento ou de casamento, enviada no checklist da venda'),
    ('comprovante_renda',      'financeiro', NULL, false, false, 'Comprovante de renda, enviado no checklist'),
    ('cnd_federal',            'financeiro', NULL, false, false, 'Certidão: Receita Federal'),
    ('trf3_sp',                'financeiro', NULL, false, false, 'Certidão: Justiça Federal, 1ª instância'),
    ('trf3',                   'financeiro', NULL, false, false, 'Certidão: Justiça Federal, 2ª instância'),
    ('trt2_digital',           'financeiro', NULL, false, false, 'Certidão: ação trabalhista digital'),
    ('trt2_fisico',            'financeiro', NULL, false, false, 'Certidão: ação trabalhista física'),
    ('cnd_trabalhista_tst',    'financeiro', NULL, false, false, 'Certidão: débito trabalhista (CNDT)'),
    ('tjsp_esaj',              'financeiro', NULL, false, false, 'Certidão: TJSP e-SAJ'),
    ('tjsp_eproc',             'financeiro', NULL, false, false, 'Certidão: TJSP e-Proc'),
    ('cenprot',                'financeiro', NULL, false, false, 'Certidão: CENPROT'),
    ('certidao_unica_sp',      'financeiro', NULL, false, false, 'Certidão Única de Débitos (SP)')
ON CONFLICT (tipo_documento) DO NOTHING;

-- ─── 2. The origin rows: the spouse's papers, and where each file was filed ─

ALTER TABLE social_wiring.processo_documentos DROP CONSTRAINT IF EXISTS processo_documentos_parte_check;
ALTER TABLE social_wiring.processo_documentos
    ADD CONSTRAINT processo_documentos_parte_check
        CHECK (parte IN ('comprador', 'vendedor', 'conjuge_comprador', 'conjuge_vendedor', 'imovel', 'venda'));

ALTER TABLE social_wiring.processo_documentos
    ADD COLUMN IF NOT EXISTS caixa TEXT,
    ADD COLUMN IF NOT EXISTS caixa_documento_id UUID,
    ADD COLUMN IF NOT EXISTS caixa_em TIMESTAMPTZ;
ALTER TABLE social_wiring.pre_venda_documentos
    ADD COLUMN IF NOT EXISTS caixa TEXT,
    ADD COLUMN IF NOT EXISTS caixa_documento_id UUID,
    ADD COLUMN IF NOT EXISTS caixa_em TIMESTAMPTZ;

ALTER TABLE social_wiring.processo_documentos DROP CONSTRAINT IF EXISTS processo_documentos_caixa_check;
ALTER TABLE social_wiring.processo_documentos
    ADD CONSTRAINT processo_documentos_caixa_check CHECK (
        (caixa IS NULL AND caixa_documento_id IS NULL AND caixa_em IS NULL)
        OR (caixa IS NOT NULL AND caixa IN ('pessoa', 'empresa', 'imovel') AND caixa_documento_id IS NOT NULL AND caixa_em IS NOT NULL));
ALTER TABLE social_wiring.pre_venda_documentos DROP CONSTRAINT IF EXISTS pre_venda_documentos_caixa_check;
ALTER TABLE social_wiring.pre_venda_documentos
    ADD CONSTRAINT pre_venda_documentos_caixa_check CHECK (
        (caixa IS NULL AND caixa_documento_id IS NULL AND caixa_em IS NULL)
        OR (caixa IS NOT NULL AND caixa IN ('pessoa', 'empresa', 'imovel') AND caixa_documento_id IS NOT NULL AND caixa_em IS NOT NULL));

COMMENT ON COLUMN social_wiring.processo_documentos.caixa_documento_id IS
    'The row of the owner box (cliente_documentos / empresa_documentos / imovel_documentos, by `caixa`) this file was '
    'filed in; same storage object. NULL + a tipo that has a box = sem dono definido. Migration 438.';
COMMENT ON COLUMN social_wiring.pre_venda_documentos.caixa_documento_id IS
    'The row of the owner box this file was filed in; same storage object. Migration 438.';

-- ─── 3. Provenance on the box rows ───────────────────────────────────────

ALTER TABLE social_wiring.cliente_documentos ADD COLUMN IF NOT EXISTS origem_tabela TEXT;
ALTER TABLE social_wiring.empresa_documentos
    ADD COLUMN IF NOT EXISTS documento_origem_id UUID,
    ADD COLUMN IF NOT EXISTS origem_tabela TEXT;
CREATE UNIQUE INDEX IF NOT EXISTS uq_sw_empresa_documentos_documento_origem
    ON social_wiring.empresa_documentos (documento_origem_id)
    WHERE documento_origem_id IS NOT NULL;
COMMENT ON COLUMN social_wiring.cliente_documentos.origem_tabela IS
    'The table `documento_origem_id` names; NULL = atendimento_documentos (migration 435). Migration 438.';

-- ─── 4. File one checklist document in its owner box ─────────────────────

CREATE OR REPLACE FUNCTION social_wiring.documento_da_venda_para_caixa(
    p_org UUID,
    p_origem_tabela TEXT,
    p_origem UUID,
    p_caixa TEXT,
    p_tipo TEXT,
    p_cliente UUID,
    p_empresa UUID,
    p_codigo TEXT,
    p_evento TEXT,
    p_por UUID
) RETURNS UUID
LANGUAGE plpgsql
SET search_path = social_wiring, public
AS $$
DECLARE
    v_o RECORD;
    v_cliente UUID := p_cliente;
    v_prox UUID;
    v_destino UUID;
    v_tabela TEXT;
    v_duplicado BOOLEAN := false;
BEGIN
    IF p_origem_tabela = 'processo_documentos' THEN
        SELECT documento_id, storage_key, nome, mime, tamanho_bytes, enviado_por, criado_em, estado, caixa_documento_id
          INTO v_o FROM social_wiring.processo_documentos
         WHERE documento_id = p_origem AND org_id = p_org FOR UPDATE;
    ELSIF p_origem_tabela = 'pre_venda_documentos' THEN
        SELECT documento_id, storage_key, nome, mime, tamanho_bytes, enviado_por, criado_em, estado, caixa_documento_id
          INTO v_o FROM social_wiring.pre_venda_documentos
         WHERE documento_id = p_origem AND org_id = p_org FOR UPDATE;
    ELSE
        RAISE EXCEPTION 'origem % não é uma tabela de documentos do checklist', p_origem_tabela USING ERRCODE = 'P0001';
    END IF;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'documento % não encontrado nesta org', p_origem USING ERRCODE = 'P0002';
    END IF;
    IF v_o.caixa_documento_id IS NOT NULL THEN
        RETURN v_o.caixa_documento_id;
    END IF;
    IF v_o.estado <> 'confirmado' THEN
        RAISE EXCEPTION 'documento % não está confirmado', p_origem USING ERRCODE = 'P0001';
    END IF;

    IF p_caixa = 'pessoa' THEN
        v_tabela := 'cliente_documentos';
        FOR i IN 1..10 LOOP                              -- a merged person is answered by the survivor
            v_prox := NULL;
            SELECT cliente_id_sobrevivente INTO v_prox FROM social_wiring.cliente_merges
             WHERE org_id = p_org AND cliente_id_absorvido = v_cliente AND desfeito_em IS NULL
             ORDER BY created_at DESC LIMIT 1;
            EXIT WHEN v_prox IS NULL;
            v_cliente := v_prox;
        END LOOP;
        PERFORM 1 FROM social_wiring.clientes WHERE id = v_cliente AND org_id = p_org FOR SHARE;
        IF NOT FOUND THEN
            RAISE EXCEPTION 'pessoa % não encontrada nesta org', v_cliente USING ERRCODE = 'P0002';
        END IF;
        SELECT id INTO v_destino FROM social_wiring.cliente_documentos
         WHERE org_id = p_org AND cliente_id = v_cliente AND storage_path = v_o.storage_key
           AND tipo_documento = p_tipo AND deleted_at IS NULL LIMIT 1;
        v_duplicado := v_destino IS NOT NULL;
        IF NOT v_duplicado THEN
            INSERT INTO social_wiring.cliente_documentos (
                org_id, cliente_id, storage_path, nome_original, mime_type, tamanho_bytes, tipo_documento,
                categoria_lgpd, retencao_ate, enviado_por, created_at, origem_entrada, verificado,
                documento_origem_id, origem_tabela)
            SELECT p_org, v_cliente, v_o.storage_key, v_o.nome, v_o.mime, v_o.tamanho_bytes, t.tipo_documento,
                   t.categoria_lgpd, NULL, v_o.enviado_por, v_o.criado_em,
                   CASE WHEN p_evento = 'documento_movido' THEN 'movido' ELSE 'upload' END, true, v_o.documento_id, p_origem_tabela
              FROM social_wiring.cliente_documento_tipos t WHERE t.tipo_documento = p_tipo
            RETURNING id INTO v_destino;
            IF v_destino IS NULL THEN
                RAISE EXCEPTION 'tipo % não existe na caixa da pessoa', p_tipo USING ERRCODE = 'P0001';
            END IF;
        END IF;
    ELSIF p_caixa = 'imovel' THEN
        v_tabela := 'imovel_documentos';
        PERFORM 1 FROM social_wiring.imovel_registry WHERE org_id = p_org AND codigo_canonical = p_codigo FOR SHARE;
        IF NOT FOUND THEN
            RAISE EXCEPTION 'imóvel % não encontrado nesta org', p_codigo USING ERRCODE = 'P0002';
        END IF;
        SELECT id INTO v_destino FROM social_wiring.imovel_documentos
         WHERE org_id = p_org AND codigo = p_codigo AND storage_path = v_o.storage_key
           AND tipo_documento = p_tipo AND deleted_at IS NULL LIMIT 1;
        v_duplicado := v_destino IS NOT NULL;
        IF NOT v_duplicado THEN
            INSERT INTO social_wiring.imovel_documentos (
                org_id, codigo, storage_path, nome_original, mime_type, tamanho_bytes, tipo_documento, retencao_ate,
                enviado_por, created_at, documento_origem_id, origem_tabela)
            VALUES (p_org, p_codigo, v_o.storage_key, v_o.nome, v_o.mime, v_o.tamanho_bytes, p_tipo, NULL,
                    v_o.enviado_por, v_o.criado_em, v_o.documento_id, p_origem_tabela)
            RETURNING id INTO v_destino;
        END IF;
    ELSIF p_caixa = 'empresa' THEN
        v_tabela := 'empresa_documentos';
        PERFORM 1 FROM social_wiring.empresas WHERE id = p_empresa AND org_id = p_org FOR SHARE;
        IF NOT FOUND THEN
            RAISE EXCEPTION 'empresa % não encontrada nesta org', p_empresa USING ERRCODE = 'P0002';
        END IF;
        SELECT id INTO v_destino FROM social_wiring.empresa_documentos
         WHERE org_id = p_org AND empresa_id = p_empresa AND storage_path = v_o.storage_key
           AND tipo_documento = p_tipo AND deleted_at IS NULL LIMIT 1;
        v_duplicado := v_destino IS NOT NULL;
        IF NOT v_duplicado THEN
            INSERT INTO social_wiring.empresa_documentos (
                org_id, empresa_id, storage_path, nome_original, mime_type, tamanho_bytes, tipo_documento, retencao_ate,
                enviado_por, created_at, documento_origem_id, origem_tabela)
            VALUES (p_org, p_empresa, v_o.storage_key, v_o.nome, v_o.mime, v_o.tamanho_bytes, p_tipo, NULL,
                    v_o.enviado_por, v_o.criado_em, v_o.documento_id, p_origem_tabela)
            RETURNING id INTO v_destino;
        END IF;
    ELSE
        RAISE EXCEPTION 'caixa % não recebe documento do checklist', p_caixa USING ERRCODE = 'P0001';
    END IF;

    IF p_origem_tabela = 'processo_documentos' THEN
        UPDATE social_wiring.processo_documentos
           SET caixa = p_caixa, caixa_documento_id = v_destino, caixa_em = now() WHERE documento_id = p_origem;
    ELSE
        UPDATE social_wiring.pre_venda_documentos
           SET caixa = p_caixa, caixa_documento_id = v_destino, caixa_em = now() WHERE documento_id = p_origem;
    END IF;

    INSERT INTO social_wiring.documento_caixa_eventos (
        org_id, tipo_evento, caixa, tipo_documento, tabela, documento_id, cliente_id, empresa_id, imovel_codigo,
        origem_tabela, origem_documento_id, duplicado, por)
    VALUES (
        p_org, p_evento, p_caixa, p_tipo, v_tabela, v_destino,
        CASE WHEN p_caixa = 'pessoa' THEN v_cliente END, CASE WHEN p_caixa = 'empresa' THEN p_empresa END,
        CASE WHEN p_caixa = 'imovel' THEN p_codigo END, p_origem_tabela, v_o.documento_id, v_duplicado, p_por);
    RETURN v_destino;
END;
$$;

REVOKE ALL ON FUNCTION social_wiring.documento_da_venda_para_caixa(UUID, TEXT, UUID, TEXT, TEXT, UUID, UUID, TEXT, TEXT, UUID)
    FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.documento_da_venda_para_caixa(UUID, TEXT, UUID, TEXT, TEXT, UUID, UUID, TEXT, TEXT, UUID)
    TO service_role;
