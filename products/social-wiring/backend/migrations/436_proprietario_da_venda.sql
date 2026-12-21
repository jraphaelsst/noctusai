-- 436 -- the house's owner IS the seller's record (owner 2026-12-18: "o proprietário da casa precisa ter o vinculo com o registro do cliente
-- vendedor, pra que esteja linkado a hora que acontecerem as negociações").
-- ONE link, kept in both directions, no second owner store: `imovel_proprietarios` (183) stays the only place an imóvel's owner lives.
--   * `imovel_proprietarios.origem` learns `venda`: a seller (person or company) linked to a sale (`processo_venda`) that has an imóvel is
--     registered as that imóvel's owner, with the sale that established it (`processo_id`). A row of origem `venda` always names its sale and
--     no other origem does (CHECK `imovel_proprietarios_venda_com_processo`).
--   * every link and every removal is an event of the imóvel's action register (`imovel_historico`, 349): `proprietario_vinculado` /
--     `proprietario_desvinculado`, written by `imovel_proprietario_vincular` / `imovel_proprietario_desvincular` in the SAME transaction as the
--     row (ids and enums only in valor_novo / valor_anterior: never a name or a document number).
--   * taking a seller off a sale removes NOTHING (ownership is a fact about the imóvel); only the explicit removal (the person / company page,
--     `imovel_proprietario_desvincular`) does.
-- Backfill: the sellers in force today (`processo_envolvidos`, 434) x their sale's imóvel (`processo_indice`, 397) of OPEN sales only
-- (`terminal` false -- not concluded / cancelled / refused / withdrawn / superseded -- and not `arquivado`, 409): a seller of a closed sale
-- no longer owns the house. Only for a pair that has NO row at all (a human removal is never resurrected), each with its event (origem
-- `sistema`). The hand-over at closing (buyer becomes owner) is NOT modelled here.
-- Safe order: apply BEFORE the image (the N-1 image never writes `venda` and ignores the new column; the new image calls the functions).
-- Additive only (a column, widened CHECKs, a new CHECK that every existing row satisfies, two functions). Idempotent.
-- access tier: `imovel_proprietarios` and `imovel_historico` stay `org` (written only by the backend, service role); the functions are
--   executable by the service role only.
-- measurable: owners registered per origem (venda vs matrícula vs manual), how many sellers were already registered owners when the sale
--   opened (the suggestion's hit rate), owner removals by who and when (imovel_historico proprietario_*).
SET search_path = social_wiring, public;
SET LOCAL lock_timeout = '5s';

DO $guard$
BEGIN
  IF to_regclass('social_wiring.imovel_proprietarios') IS NULL OR to_regclass('social_wiring.imovel_historico') IS NULL THEN
    RAISE EXCEPTION 'this migration requires 183 (imovel_proprietarios) and 349 (imovel_historico) -- apply them first';
  END IF;
  IF to_regclass('social_wiring.processo_envolvidos') IS NULL OR to_regclass('social_wiring.processo_indice') IS NULL
     OR NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'social_wiring' AND table_name = 'processo_indice'
                    AND column_name = 'arquivado') THEN
    RAISE EXCEPTION 'this migration requires 397 + 409 (processo_indice with arquivado) and 434 (processo_envolvidos) -- apply them first';
  END IF;
END
$guard$;

-- ── 1. origem `venda`, and the sale that established it ────────────────────
ALTER TABLE social_wiring.imovel_proprietarios ADD COLUMN IF NOT EXISTS processo_id UUID;
COMMENT ON COLUMN social_wiring.imovel_proprietarios.processo_id IS
    'The sale (processo_venda stream id) whose seller link registered this owner; set iff origem = venda (migration 436).';

ALTER TABLE social_wiring.imovel_proprietarios DROP CONSTRAINT IF EXISTS imovel_proprietarios_origem_valida;
ALTER TABLE social_wiring.imovel_proprietarios ADD CONSTRAINT imovel_proprietarios_origem_valida
    CHECK (origem IN ('manual', 'matricula', 'atendimento', 'venda'));

DO $ck$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'imovel_proprietarios_venda_com_processo') THEN
    ALTER TABLE social_wiring.imovel_proprietarios ADD CONSTRAINT imovel_proprietarios_venda_com_processo
        CHECK ((origem = 'venda') = (processo_id IS NOT NULL));
  END IF;
END
$ck$;

COMMENT ON TABLE social_wiring.imovel_proprietarios IS 'tier:org';

-- ── 2. the two new actions of the imóvel's register ────────────────────────
ALTER TABLE social_wiring.imovel_historico DROP CONSTRAINT IF EXISTS imovel_historico_acao_check;
ALTER TABLE social_wiring.imovel_historico ADD CONSTRAINT imovel_historico_acao_check CHECK (acao IN (
    'campo_atualizado', 'vista_prevaleceu', 'enviado_ao_vista', 'envio_vista_falhou',
    'aprovacao_pendente', 'aprovacao_decidida', 'video_youtube_definido', 'video_youtube_removido',
    'envio_vista_reagendado', 'envio_vista_ignorado', 'proprietario_vinculado', 'proprietario_desvinculado'));

-- ── 3. register an owner: the row and its event in one transaction ─────────
-- p_reviver: a seller just linked IS a new fact (a soft-deleted pair comes back as `venda`); the backfill / sweep pass false (never resurrect).
-- Returns {id, evento}: evento NULL when an owner in force already existed (any origem: it is left as it is).
CREATE OR REPLACE FUNCTION social_wiring.imovel_proprietario_vincular(p_org UUID, p_codigo TEXT, p_cliente UUID, p_empresa UUID, p_origem TEXT,
                                                                      p_processo UUID, p_por UUID, p_reviver BOOLEAN) RETURNS JSONB
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_codigo TEXT := upper(btrim(p_codigo));
    v_vivo UUID;
    v_morto UUID;
    v_id UUID;
BEGIN
    IF num_nonnulls(p_cliente, p_empresa) <> 1 THEN
        RAISE EXCEPTION 'dono_pessoa_xor_empresa' USING ERRCODE = '22023';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM social_wiring.imovel_registry WHERE org_id = p_org AND codigo_canonical = v_codigo) THEN
        RAISE EXCEPTION 'imovel_nao_encontrado' USING ERRCODE = 'P0002';
    END IF;
    IF p_cliente IS NOT NULL AND NOT EXISTS (SELECT 1 FROM social_wiring.clientes WHERE id = p_cliente AND org_id = p_org) THEN
        RAISE EXCEPTION 'pessoa_nao_encontrada' USING ERRCODE = 'P0002';
    END IF;
    IF p_empresa IS NOT NULL AND NOT EXISTS (SELECT 1 FROM social_wiring.empresas WHERE id = p_empresa AND org_id = p_org) THEN
        RAISE EXCEPTION 'empresa_nao_encontrada' USING ERRCODE = 'P0002';
    END IF;
    PERFORM pg_advisory_xact_lock(hashtextextended('imovel_proprietario:' || p_org::text || ':' || v_codigo || ':'
                                                   || COALESCE(p_cliente, p_empresa)::text, 0));
    SELECT id INTO v_vivo FROM social_wiring.imovel_proprietarios
     WHERE org_id = p_org AND codigo = v_codigo AND cliente_id IS NOT DISTINCT FROM p_cliente AND empresa_id IS NOT DISTINCT FROM p_empresa
       AND deleted_at IS NULL LIMIT 1;
    IF v_vivo IS NOT NULL THEN
        RETURN jsonb_build_object('id', v_vivo, 'evento', NULL);
    END IF;
    SELECT id INTO v_morto FROM social_wiring.imovel_proprietarios
     WHERE org_id = p_org AND codigo = v_codigo AND cliente_id IS NOT DISTINCT FROM p_cliente AND empresa_id IS NOT DISTINCT FROM p_empresa
     ORDER BY created_at DESC LIMIT 1;
    IF v_morto IS NOT NULL AND NOT p_reviver THEN
        RETURN jsonb_build_object('id', NULL, 'evento', NULL);
    END IF;
    IF v_morto IS NOT NULL THEN
        UPDATE social_wiring.imovel_proprietarios
           SET deleted_at = NULL, origem = p_origem, processo_id = CASE WHEN p_origem = 'venda' THEN p_processo END, created_by = p_por
         WHERE id = v_morto;
        v_id := v_morto;
    ELSE
        INSERT INTO social_wiring.imovel_proprietarios (org_id, codigo, cliente_id, empresa_id, origem, processo_id, created_by)
            VALUES (p_org, v_codigo, p_cliente, p_empresa, p_origem, CASE WHEN p_origem = 'venda' THEN p_processo END, p_por)
            RETURNING id INTO v_id;
    END IF;
    INSERT INTO social_wiring.imovel_historico (org_id, codigo_canonical, origem, acao, campo, valor_novo, ator_user_id)
        VALUES (p_org, v_codigo, CASE WHEN p_por IS NULL THEN 'sistema' ELSE 'usuario' END, 'proprietario_vinculado', 'proprietario',
                jsonb_build_object('proprietario_id', v_id, 'tipo', CASE WHEN p_cliente IS NOT NULL THEN 'pessoa' ELSE 'empresa' END,
                                   'cliente_id', p_cliente, 'empresa_id', p_empresa, 'origem', p_origem, 'processo_id', p_processo),
                p_por);
    RETURN jsonb_build_object('id', v_id, 'evento', 'proprietario_vinculado');
END
$fn$;
REVOKE ALL ON FUNCTION social_wiring.imovel_proprietario_vincular(UUID, TEXT, UUID, UUID, TEXT, UUID, UUID, BOOLEAN) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.imovel_proprietario_vincular(UUID, TEXT, UUID, UUID, TEXT, UUID, UUID, BOOLEAN) TO service_role;

-- ── 4. remove an owner (the explicit action): soft-delete + its event ──────
CREATE OR REPLACE FUNCTION social_wiring.imovel_proprietario_desvincular(p_org UUID, p_id UUID, p_por UUID) RETURNS JSONB
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_r RECORD;
BEGIN
    SELECT * INTO v_r FROM social_wiring.imovel_proprietarios WHERE id = p_id AND org_id = p_org AND deleted_at IS NULL FOR UPDATE;
    IF NOT FOUND THEN
        RETURN jsonb_build_object('id', NULL, 'evento', NULL);
    END IF;
    UPDATE social_wiring.imovel_proprietarios SET deleted_at = now() WHERE id = p_id;
    INSERT INTO social_wiring.imovel_historico (org_id, codigo_canonical, origem, acao, campo, valor_anterior, ator_user_id)
        VALUES (p_org, v_r.codigo, CASE WHEN p_por IS NULL THEN 'sistema' ELSE 'usuario' END, 'proprietario_desvinculado', 'proprietario',
                jsonb_build_object('proprietario_id', v_r.id, 'tipo', CASE WHEN v_r.cliente_id IS NOT NULL THEN 'pessoa' ELSE 'empresa' END,
                                   'cliente_id', v_r.cliente_id, 'empresa_id', v_r.empresa_id, 'origem', v_r.origem, 'processo_id', v_r.processo_id),
                p_por);
    RETURN jsonb_build_object('id', p_id, 'evento', 'proprietario_desvinculado');
END
$fn$;
REVOKE ALL ON FUNCTION social_wiring.imovel_proprietario_desvincular(UUID, UUID, UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.imovel_proprietario_desvincular(UUID, UUID, UUID) TO service_role;

-- ── 5. backfill: today's sellers x their sale's imóvel (pairs with no row at all) ──
SELECT social_wiring.imovel_proprietario_vincular(
           v.org_id, r.codigo_canonical,
           CASE WHEN v.tipo = 'pessoa' THEN v.envolvido_id END, CASE WHEN v.tipo = 'empresa' THEN v.envolvido_id END,
           'venda', v.processo_id, NULL, false)
  FROM (SELECT DISTINCT ON (e.org_id, upper(btrim(i.imovel_codigo)), e.tipo, e.envolvido_id)
               e.org_id, e.tipo, e.envolvido_id, e.processo_id, upper(btrim(i.imovel_codigo)) AS codigo
          FROM social_wiring.processo_envolvidos e
          JOIN social_wiring.processo_indice i ON i.processo_id = e.processo_id AND i.org_id = e.org_id
         WHERE e.papel = 'vendedor' AND btrim(COALESCE(i.imovel_codigo, '')) <> '' AND NOT i.terminal AND NOT i.arquivado
         ORDER BY e.org_id, upper(btrim(i.imovel_codigo)), e.tipo, e.envolvido_id, e.desde) v
  JOIN social_wiring.imovel_registry r ON r.org_id = v.org_id AND r.codigo_canonical = v.codigo
 WHERE (v.tipo = 'pessoa' AND EXISTS (SELECT 1 FROM social_wiring.clientes c WHERE c.id = v.envolvido_id AND c.org_id = v.org_id))
    OR (v.tipo = 'empresa' AND EXISTS (SELECT 1 FROM social_wiring.empresas x WHERE x.id = v.envolvido_id AND x.org_id = v.org_id));

NOTIFY pgrst, 'reload schema';
