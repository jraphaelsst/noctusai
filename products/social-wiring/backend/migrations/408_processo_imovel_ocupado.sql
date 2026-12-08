-- ============================================================================
-- Migration 408 · social_wiring: one sale per property, enforced by the database (race between two accepts / an accept and a reopen)
-- ============================================================================
-- The service checked "does another sale hold this property" with a READ and then appended to a DIFFERENT stream: two requests in the same
-- instant both read "free" and both accepted (found by the campo de provas, journey 13: two accepted sales of one property 5 ms apart).
-- Fix at the one place both appends pass through serially: the sync projection `processo_indice_apply` runs inside es_append's transaction.
-- `processo_indice.ocupa_imovel` is true from `proposta_aceita` (or `processo_reaberto`) until the sale is cancelled/refused/withdrawn (a closed
-- sale KEEPS the property); a partial UNIQUE index on (org_id, imovel_codigo) WHERE ocupa_imovel lets exactly one of two concurrent writers
-- commit -- the loser blocks on the index entry, then fails, es_append answers `refused / projection_failed` and the service turns it into the
-- same 409 `imovel_ja_com_proposta_aceita` the read-then-write check already gave.
-- Safe order: apply BEFORE the image (a new nullable-default column + the same function; the previous image never reads the column, and its
-- accept on a taken property would now answer 503 instead of 409 until it is replaced). Idempotent. FAILS LOUD if production already holds two
-- live sales of one property (the index cannot be created): resolve those by hand first -- that IS the bug this migration prevents.
-- measurable: no new business thing; the index stays a projection of the event log (the log IS the append-only history).
SET search_path = social_wiring, public;
SET LOCAL lock_timeout = '5s';

ALTER TABLE social_wiring.processo_indice ADD COLUMN IF NOT EXISTS ocupa_imovel BOOLEAN NOT NULL DEFAULT false;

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
            EXECUTE format($q$UPDATE %s SET versao = GREATEST(versao, $1), atualizado_em = $2,
                    terminal = CASE WHEN $3 = ANY (ARRAY['processo_encerrado','processo_cancelado','proposta_recusada','proposta_desistida','proposta_preterida']::text[]) THEN true
                                    WHEN $3 = 'processo_reaberto' THEN false ELSE terminal END,
                    ocupa_imovel = CASE WHEN $3 = ANY (ARRAY['proposta_aceita','processo_reaberto']::text[]) THEN true
                                        WHEN $3 = ANY (ARRAY['processo_cancelado','proposta_recusada','proposta_desistida','proposta_preterida']::text[]) THEN false
                                        ELSE ocupa_imovel END
                 WHERE processo_id = $4$q$, p_target)
            USING (v_e.e->>'version')::int, (v_e.e->>'occurred_at')::timestamptz, v_type, (v_e.e->>'stream_id')::uuid;
        END IF;
    END LOOP;
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.processo_indice_apply(JSONB, REGCLASS) FROM PUBLIC, anon, authenticated;

-- Backfill: a case holds its property iff the LAST occupy-or-release event of its log is an occupy one (a closed sale: its accept/reopen stands).
UPDATE social_wiring.processo_indice i
   SET ocupa_imovel = u.ocupa
  FROM (SELECT DISTINCT ON (e.stream_id) e.stream_id, e.event_type IN ('proposta_aceita', 'processo_reaberto') AS ocupa
          FROM social_wiring.es_events e
         WHERE e.stream_type = 'processo_venda'
           AND e.event_type IN ('proposta_aceita', 'processo_reaberto', 'processo_cancelado', 'proposta_recusada', 'proposta_desistida', 'proposta_preterida')
         ORDER BY e.stream_id, e.version DESC) u
 WHERE i.processo_id = u.stream_id AND i.ocupa_imovel IS DISTINCT FROM u.ocupa;

CREATE UNIQUE INDEX IF NOT EXISTS uq_processo_indice_imovel_ocupado
    ON social_wiring.processo_indice (org_id, imovel_codigo) WHERE ocupa_imovel AND imovel_codigo IS NOT NULL;
