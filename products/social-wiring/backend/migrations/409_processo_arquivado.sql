-- ============================================================================
-- Migration 409 · social_wiring: archive a sale (`processo_arquivado` / `processo_desarquivado`), nothing erased
-- ============================================================================
-- An archived case leaves every list, counter, metric, search and property check and FREES its property; the log keeps everything and
-- unarchiving brings it back. Two new events on the `processo_venda` stream, applied by the SAME sync projection (`processo_indice_apply`, inside
-- es_append's transaction) so a projection rebuild from the log gives the same rows:
--   * `processo_indice.arquivado`            true between an archive and the next unarchive (every enumeration filters it out);
--   * `processo_indice.ocupava_ao_arquivar`  what the case held when it was archived (an archived case holds NOTHING: `ocupa_imovel` is false).
--     Unarchiving restores `ocupa_imovel` from it -- and the partial UNIQUE index of 408 refuses the restore when another sale took the property
--     meanwhile (es_append answers `refused / projection_failed` naming the index; the service turns it into 409 `imovel_ja_com_proposta_aceita`).
--     An accept/reopen/cancel that lands while archived (only possible outside the API) updates the stash, never the live flag.
-- Safe order: apply BEFORE the image. Adds two NOT NULL DEFAULT false columns + replaces the same function; the previous image never reads them and
-- ignores the two unknown events, BUT it does not filter `arquivado` -- so DO NOT archive anything until the image that does is serving.
-- Idempotent. No data backfill (no case is archived yet; the default is the right value for every existing row).
-- measurable: no new business thing; the archiving is an intent-named event in the log (who/when/why via actor metadata + the reason text), the index only projects it.
SET search_path = social_wiring, public;
SET LOCAL lock_timeout = '5s';

ALTER TABLE social_wiring.processo_indice ADD COLUMN IF NOT EXISTS arquivado BOOLEAN NOT NULL DEFAULT false;
ALTER TABLE social_wiring.processo_indice ADD COLUMN IF NOT EXISTS ocupava_ao_arquivar BOOLEAN NOT NULL DEFAULT false;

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
                    arquivado = CASE WHEN $3 = 'processo_arquivado' THEN true WHEN $3 = 'processo_desarquivado' THEN false ELSE arquivado END
                 WHERE processo_id = $4$q$, p_target)
            USING (v_e.e->>'version')::int, (v_e.e->>'occurred_at')::timestamptz, v_type, (v_e.e->>'stream_id')::uuid;
        END IF;
    END LOOP;
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.processo_indice_apply(JSONB, REGCLASS) FROM PUBLIC, anon, authenticated;
