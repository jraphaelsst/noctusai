-- ============================================================================
-- Migration 414 · social_wiring: a sale registered WITHOUT a property, and the property linked later (`imovel_vinculado`)
-- ============================================================================
-- Partnership sales are not in the system's property list. `proposta_registrada` may now carry a null `imovel_codigo` (`sem_imovel: true`, so
-- the count of such sales is a plain query on the log); the case index already allows a NULL `imovel_codigo`, and the partial UNIQUE index of
-- 408 (`... WHERE ocupa_imovel AND imovel_codigo IS NOT NULL`) never applies to it. The new intent-named event `imovel_vinculado` sets the
-- property later through the SAME sync projection (`processo_indice_apply`, inside es_append's transaction): when the case already holds its
-- place (accepted / reopened) the UPDATE hits the unique index, es_append answers `refused / projection_failed` naming it, and the service
-- turns that into 409 `imovel_ja_com_proposta_aceita` (same as an accept that loses the race).
-- Safe order: apply BEFORE the image. Only replaces the function (the previous image never emits the new event). Idempotent. No data backfill.
-- measurable: the creation event records `sem_imovel`; the link is an event (who/when via actor metadata + the property it attached).
SET search_path = social_wiring, public;
SET LOCAL lock_timeout = '5s';

CREATE OR REPLACE FUNCTION social_wiring.processo_indice_apply(p_events JSONB, p_target REGCLASS) RETURNS VOID
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_e RECORD;
    v_type TEXT;
BEGIN
    FOR v_e IN SELECT e FROM jsonb_array_elements(p_events) AS e ORDER BY (e->>'global_position')::bigint LOOP
        v_type := v_e.e->>'event_type';
        IF v_type = 'proposta_registrada' THEN
            EXECUTE format($q$INSERT INTO %s (org_id, processo_id, imovel_codigo, corretor_user_id, versao, criado_em, atualizado_em)
                VALUES ($1, $2, $3, $4, $5, $6, $6) ON CONFLICT (processo_id) DO NOTHING$q$, p_target)
            USING (v_e.e->>'org_id')::uuid, (v_e.e->>'stream_id')::uuid, v_e.e->'data'->>'imovel_codigo',
                  (v_e.e->'data'->>'corretor_user_id')::uuid, (v_e.e->>'version')::int, (v_e.e->>'occurred_at')::timestamptz;
        ELSE
            -- every right-hand side reads the OLD row (SQL evaluates the whole SET against it): `arquivado` below is the state BEFORE this event
            EXECUTE format($q$UPDATE %s SET versao = GREATEST(versao, $1), atualizado_em = $2,
                    terminal = CASE WHEN $3 = ANY (ARRAY['processo_encerrado','processo_cancelado','proposta_recusada','proposta_desistida','proposta_preterida']::text[]) THEN true
                                    WHEN $3 = 'processo_reaberto' THEN false ELSE terminal END,
                    ocupa_imovel = CASE WHEN $3 = 'processo_arquivado' THEN false
                                        WHEN $3 = 'processo_desarquivado' THEN CASE WHEN arquivado THEN ocupava_ao_arquivar ELSE ocupa_imovel END
                                        WHEN arquivado THEN ocupa_imovel
                                        WHEN $3 = ANY (ARRAY['proposta_aceita','processo_reaberto']::text[]) THEN true
                                        WHEN $3 = ANY (ARRAY['processo_cancelado','proposta_recusada','proposta_desistida','proposta_preterida']::text[]) THEN false
                                        ELSE ocupa_imovel END,
                    ocupava_ao_arquivar = CASE WHEN $3 = 'processo_arquivado' THEN CASE WHEN arquivado THEN ocupava_ao_arquivar ELSE ocupa_imovel END
                                               WHEN $3 = 'processo_desarquivado' THEN false
                                               WHEN arquivado AND $3 = ANY (ARRAY['proposta_aceita','processo_reaberto']::text[]) THEN true
                                               WHEN arquivado AND $3 = ANY (ARRAY['processo_cancelado','proposta_recusada','proposta_desistida','proposta_preterida']::text[]) THEN false
                                               ELSE ocupava_ao_arquivar END,
                    arquivado = CASE WHEN $3 = 'processo_arquivado' THEN true WHEN $3 = 'processo_desarquivado' THEN false ELSE arquivado END,
                    imovel_codigo = CASE WHEN $3 = 'imovel_vinculado' THEN $5 ELSE imovel_codigo END
                 WHERE processo_id = $4$q$, p_target)
            USING (v_e.e->>'version')::int, (v_e.e->>'occurred_at')::timestamptz, v_type, (v_e.e->>'stream_id')::uuid, v_e.e->'data'->>'imovel_codigo';
        END IF;
    END LOOP;
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.processo_indice_apply(JSONB, REGCLASS) FROM PUBLIC, anon, authenticated;
