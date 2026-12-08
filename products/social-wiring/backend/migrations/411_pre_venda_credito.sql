-- ============================================================================
-- Migration 411 · social_wiring: pre_venda credit approval -- the "Aprovação de crédito" stage of a lead
-- ============================================================================
-- Contract products/social-wiring/projects/pre-venda-CONTRACT.md. Needs 407 + 410. FORWARD-ONLY, IDEMPOTENT. The operation's rule: when the client really
-- wants the property and will pay with financing, the credit is approved BEFORE the proposal (through the agency, or already approved in the client's own
-- bank app); a proposal is never sent without approved credit.
-- Changes: the case index may be in the new situation `credito` (the CHECK is widened), gets ONE nullable column (`credito_aprovado_origem`: banco | conosco,
-- NULL = not approved) and the sync handler (410's body) learns three NEW events. Old events fold exactly as before.
-- APPLY BEFORE the new image runs (the old image never emits these events; the new one appends them and the index must already know them).
--   credito_pedido      {volta_em}                        "Quer fazer proposta" -> financed -> not approved yet: the lead enters the credit column
--   credito_aprovado    {origem, aprovado_em, volta_em?}  origem banco = already approved in the client's bank app, conosco = approved through the agency
--   credito_recusado    {proximo, volta_em?}              proximo tentar_de_novo | pagar_a_vista | encerrar (an `encerrar` is followed by `caso_encerrado`)
-- Metrics enabled (event diffs, nothing else to store): time in the credit column (credito_pedido -> credito_aprovado | credito_recusado), approval rate
-- (aprovado / (aprovado + recusado)), approvals by origin, refusals by what came next, how long approval takes before a proposal follows.
SET search_path = social_wiring, public;

ALTER TABLE social_wiring.pre_venda_casos ADD COLUMN IF NOT EXISTS credito_aprovado_origem TEXT;
ALTER TABLE social_wiring.pre_venda_casos DROP CONSTRAINT IF EXISTS pre_venda_casos_situacao_check;
ALTER TABLE social_wiring.pre_venda_casos ADD CONSTRAINT pre_venda_casos_situacao_check
    CHECK (situacao IN ('novo','com_corretor','conversando','visita_marcada','visitou','credito','sem_resposta','conferir','proposta','encerrado'));
ALTER TABLE social_wiring.pre_venda_casos DROP CONSTRAINT IF EXISTS pre_venda_casos_credito_origem_check;
ALTER TABLE social_wiring.pre_venda_casos ADD CONSTRAINT pre_venda_casos_credito_origem_check
    CHECK (credito_aprovado_origem IS NULL OR credito_aprovado_origem IN ('banco','conosco'));

CREATE OR REPLACE FUNCTION social_wiring.pre_venda_casos_apply(p_events JSONB, p_target REGCLASS) RETURNS VOID
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_e   RECORD;
    v_t   TEXT;
    v_d   JSONB;
    v_em  TIMESTAMPTZ;
    v_sid UUID;
    v_ver INTEGER;
BEGIN
    FOR v_e IN SELECT e FROM jsonb_array_elements(p_events) AS e ORDER BY (e->>'global_position')::bigint LOOP
        v_t := v_e.e->>'event_type';
        v_d := COALESCE(v_e.e->'data', '{}'::jsonb);
        v_em := (v_e.e->>'occurred_at')::timestamptz;
        v_sid := (v_e.e->>'stream_id')::uuid;
        v_ver := (v_e.e->>'version')::int;
        IF v_t = 'lead_recebido' THEN
            EXECUTE format($q$INSERT INTO %s (org_id, caso_id, cliente_id, situacao, corretor_id, fonte, imovel_codigo, entrou_em, topo_em, situacao_desde, volta_em,
                                              caso_anterior_id, versao, atualizado_em)
                VALUES ($1, $2, $3, COALESCE(NULLIF($4, ''), 'novo'), $5, $6, $7, $8, $8, $9, NULLIF($10, '')::date, $11, $12, $9) ON CONFLICT (caso_id) DO NOTHING$q$, p_target)
            USING (v_e.e->>'org_id')::uuid, v_sid, NULLIF(v_d->>'cliente_id', '')::uuid, v_d->>'situacao_inicial', NULLIF(v_d->>'corretor_id', '')::uuid,
                  v_d->>'fonte', v_d->>'imovel_codigo', COALESCE(NULLIF(v_d->>'entrou_em', '')::timestamptz, v_em), v_em, v_d->>'volta_em',
                  NULLIF(v_d->>'caso_anterior_id', '')::uuid, v_ver;
        ELSIF v_t = 'reentrada_registrada' THEN
            EXECUTE format('UPDATE %s SET reentradas = reentradas + 1, topo_em = $1, versao = GREATEST(versao, $2), atualizado_em = $1 WHERE caso_id = $3', p_target)
            USING v_em, v_ver, v_sid;
        ELSE
            EXECUTE format('UPDATE %s SET versao = GREATEST(versao, $1), atualizado_em = $2 WHERE caso_id = $3', p_target) USING v_ver, v_em, v_sid;
            IF v_t IN ('visita_marcada', 'visita_feita', 'visita_nao_aconteceu', 'conversa_continuada', 'cliente_sem_resposta', 'cliente_respondeu', 'adiado',
                       'situacao_conferida', 'caso_encerrado', 'caso_reaberto', 'proposta_vinculada', 'pessoa_removida', 'credito_pedido')
               OR (v_t = 'credito_aprovado' AND COALESCE(v_d->>'volta_em', '') <> '')
               OR (v_t = 'credito_recusado' AND COALESCE(v_d->>'proximo', '') IN ('tentar_de_novo', 'pagar_a_vista'))
               OR (v_t = 'corretor_designado' AND COALESCE(v_d->>'volta_em', '') <> '')
               OR (v_t = 'cliente_unificado' AND COALESCE(v_d->>'encerrar', '') = 'true') THEN
                EXECUTE format('UPDATE %s SET passo_livre_id = NULL WHERE caso_id = $1', p_target) USING v_sid;
            ELSIF v_t = 'retorno_remarcado' THEN
                EXECUTE format('UPDATE %s SET volta_em = ($1)::date WHERE caso_id = $2', p_target) USING v_d->>'volta_em', v_sid;
            ELSIF v_t = 'proximo_passo_escrito' THEN
                EXECUTE format('UPDATE %s SET passo_livre_id = NULLIF($1, '''')::uuid WHERE caso_id = $2', p_target) USING COALESCE(v_d->>'passo_id', ''), v_sid;
            ELSIF v_t = 'proximo_passo_limpo' THEN
                EXECUTE format('UPDATE %s SET passo_livre_id = NULL WHERE caso_id = $1', p_target) USING v_sid;
            END IF;
            IF v_t = 'corretor_designado' THEN
                EXECUTE format($q$UPDATE %s SET corretor_id = $1::uuid,
                        situacao_desde = CASE WHEN $2 <> '' AND situacao <> 'com_corretor' THEN $3 ELSE situacao_desde END,
                        situacao = CASE WHEN $2 <> '' THEN 'com_corretor' ELSE situacao END,
                        volta_em = CASE WHEN $2 <> '' THEN $2::date ELSE volta_em END WHERE caso_id = $4$q$, p_target)
                USING v_d->>'corretor_id', COALESCE(v_d->>'volta_em', ''), v_em, v_sid;
            ELSIF v_t IN ('visita_marcada', 'visita_feita', 'visita_nao_aconteceu', 'conversa_continuada', 'cliente_sem_resposta', 'cliente_respondeu') THEN
                EXECUTE format($q$UPDATE %s SET situacao_desde = CASE WHEN situacao <> $1 THEN $2 ELSE situacao_desde END, situacao = $1, volta_em = ($3)::date,
                        visitas = visitas + CASE WHEN $4 = 'visita_feita' THEN 1 ELSE 0 END,
                        sem_resposta_n = sem_resposta_n + CASE WHEN $4 = 'cliente_sem_resposta' THEN 1 ELSE 0 END,
                        respondeu_n = respondeu_n + CASE WHEN $4 = 'cliente_respondeu' THEN 1 ELSE 0 END WHERE caso_id = $5$q$, p_target)
                USING CASE v_t WHEN 'visita_marcada' THEN 'visita_marcada' WHEN 'visita_feita' THEN 'visitou' WHEN 'visita_nao_aconteceu' THEN 'com_corretor'
                              WHEN 'conversa_continuada' THEN 'conversando' WHEN 'cliente_sem_resposta' THEN 'sem_resposta' ELSE 'com_corretor' END,
                      v_em, v_d->>'volta_em', v_t, v_sid;
            ELSIF v_t = 'adiado' THEN
                EXECUTE format('UPDATE %s SET volta_em = ($1)::date WHERE caso_id = $2', p_target) USING v_d->>'volta_em', v_sid;
            ELSIF v_t = 'credito_pedido' THEN
                EXECUTE format($q$UPDATE %s SET situacao_desde = CASE WHEN situacao <> 'credito' THEN $1 ELSE situacao_desde END, situacao = 'credito',
                        volta_em = ($2)::date WHERE caso_id = $3$q$, p_target)
                USING v_em, v_d->>'volta_em', v_sid;
            ELSIF v_t = 'credito_aprovado' THEN
                EXECUTE format($q$UPDATE %s SET credito_aprovado_origem = $1, volta_em = CASE WHEN $2 <> '' THEN ($2)::date ELSE volta_em END WHERE caso_id = $3$q$, p_target)
                USING v_d->>'origem', COALESCE(v_d->>'volta_em', ''), v_sid;
            ELSIF v_t = 'credito_recusado' THEN
                EXECUTE format($q$UPDATE %s SET situacao_desde = CASE WHEN $1 = 'pagar_a_vista' AND situacao <> 'visitou' THEN $2 ELSE situacao_desde END,
                        situacao = CASE WHEN $1 = 'pagar_a_vista' THEN 'visitou' ELSE situacao END,
                        volta_em = CASE WHEN $1 IN ('tentar_de_novo', 'pagar_a_vista') THEN ($3)::date ELSE volta_em END WHERE caso_id = $4$q$, p_target)
                USING COALESCE(v_d->>'proximo', ''), v_em, COALESCE(v_d->>'volta_em', ''), v_sid;
            ELSIF v_t = 'situacao_conferida' THEN
                EXECUTE format($q$UPDATE %s SET situacao_desde = CASE WHEN situacao <> $1 THEN $2 ELSE situacao_desde END, situacao = $1,
                        volta_em = NULLIF($3, '')::date, visitas = visitas + CASE WHEN $1 = 'visitou' THEN 1 ELSE 0 END,
                        corretor_id = COALESCE(NULLIF($5, '')::uuid, corretor_id) WHERE caso_id = $4$q$, p_target)
                USING v_d->>'situacao', v_em, COALESCE(v_d->>'volta_em', ''), v_sid, COALESCE(v_d->>'corretor_id', '');
            ELSIF v_t = 'caso_encerrado' THEN
                EXECUTE format($q$UPDATE %s SET terminal = true, encerramento = 'descartado', motivo_chave = NULLIF($1, ''),
                        situacao_desde = CASE WHEN situacao <> 'encerrado' THEN $2 ELSE situacao_desde END, situacao = 'encerrado', volta_em = NULL WHERE caso_id = $3$q$, p_target)
                USING COALESCE(v_d->>'motivo_chave', ''), v_em, v_sid;
            ELSIF v_t = 'caso_reaberto' THEN
                EXECUTE format($q$UPDATE %s SET terminal = false, encerramento = NULL, motivo_chave = NULL,
                        situacao_desde = CASE WHEN situacao <> $1 THEN $2 ELSE situacao_desde END, situacao = $1, volta_em = NULLIF($3, '')::date WHERE caso_id = $4$q$, p_target)
                USING v_d->>'situacao', v_em, COALESCE(v_d->>'volta_em', ''), v_sid;
            ELSIF v_t = 'proposta_vinculada' THEN
                EXECUTE format($q$UPDATE %s SET situacao_desde = CASE WHEN situacao <> 'proposta' THEN $1 ELSE situacao_desde END, situacao = 'proposta', volta_em = NULL WHERE caso_id = $2$q$, p_target)
                USING v_em, v_sid;
            ELSIF v_t = 'cliente_unificado' THEN
                EXECUTE format($q$UPDATE %s SET cliente_id = COALESCE(NULLIF($1, '')::uuid, cliente_id),
                        terminal = terminal OR COALESCE(($2)::boolean, false),
                        encerramento = CASE WHEN COALESCE(($2)::boolean, false) THEN 'unificado' ELSE encerramento END,
                        situacao_desde = CASE WHEN COALESCE(($2)::boolean, false) AND situacao <> 'encerrado' THEN $3 ELSE situacao_desde END,
                        volta_em = CASE WHEN COALESCE(($2)::boolean, false) THEN NULL ELSE volta_em END,
                        situacao = CASE WHEN COALESCE(($2)::boolean, false) THEN 'encerrado' ELSE situacao END WHERE caso_id = $4$q$, p_target)
                USING v_d->>'para_cliente_id', v_d->>'encerrar', v_em, v_sid;
            ELSIF v_t = 'pessoa_removida' THEN
                EXECUTE format($q$UPDATE %s SET terminal = true, encerramento = 'pessoa_removida', volta_em = NULL,
                        situacao_desde = CASE WHEN situacao <> 'encerrado' THEN $1 ELSE situacao_desde END, situacao = 'encerrado' WHERE caso_id = $2$q$, p_target)
                USING v_em, v_sid;
            END IF;
        END IF;
    END LOOP;
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.pre_venda_casos_apply(JSONB, REGCLASS) FROM PUBLIC, anon, authenticated;
