-- 404_processo_rev7_lista.sql -- social_wiring: processos de venda rev7 (live fix, 2026-12-07).
--  1. `processo_load_many(org, stream_type, ids[])`: the events of MANY streams in ONE call (the list used to call `es_load` once per case:
--     6,001 Supabase calls in 300 s with 31 cases). Same event shape as `es_load`, org-checked (another org's stream answers like a missing
--     one), capped at 200 ids per call. READS THE LOG ITSELF -- no projection, so a case written a millisecond ago is in the answer.
--  2. `processo_indice_apply` also flags `proposta_desistida` as terminal (it was the one end state the flag missed), and the existing rows
--     are corrected from the log: the flag of every case = its LAST terminal-or-reopen event (generic: any other drift heals too).
-- Safe to apply BEFORE the image: a NEW function + the same projection with one more terminal event; the previous image never calls the
-- function and never reads `terminal`. Idempotent (CREATE OR REPLACE; the backfill only touches rows whose flag is wrong).
-- measurable: no new business thing; the index stays a projection of the event log (the log IS the append-only history).
SET search_path = social_wiring, public;
SET LOCAL lock_timeout = '5s';

CREATE OR REPLACE FUNCTION social_wiring.processo_load_many(p_org UUID, p_stream_type TEXT, p_ids UUID[]) RETURNS JSONB
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
    SELECT COALESCE(jsonb_object_agg(s.stream_id::text, jsonb_build_object('version', s.version, 'events', COALESCE(
        (SELECT jsonb_agg(jsonb_build_object('global_position', e.global_position, 'event_id', e.event_id, 'org_id', e.org_id, 'stream_type', e.stream_type, 'stream_id', e.stream_id, 'version', e.version, 'event_type', e.event_type, 'schema_version', e.schema_version, 'data', e.data, 'metadata', e.metadata, 'occurred_at', e.occurred_at, 'recorded_at', e.recorded_at, 'tx_id', e.tx_id::text::bigint) ORDER BY e.version)
           FROM social_wiring.es_events e WHERE e.stream_type = s.stream_type AND e.stream_id = s.stream_id),
        '[]'::jsonb))), '{}'::jsonb)
      FROM social_wiring.es_streams s
     WHERE s.stream_type = p_stream_type AND s.org_id = p_org AND s.stream_id = ANY (p_ids[1:200]);
$fn$;
REVOKE ALL ON FUNCTION social_wiring.processo_load_many(UUID, TEXT, UUID[]) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.processo_load_many(UUID, TEXT, UUID[]) TO service_role;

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
                                    WHEN $3 = 'processo_reaberto' THEN false ELSE terminal END
                 WHERE processo_id = $4$q$, p_target)
            USING (v_e.e->>'version')::int, (v_e.e->>'occurred_at')::timestamptz, v_type, (v_e.e->>'stream_id')::uuid;
        END IF;
    END LOOP;
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.processo_indice_apply(JSONB, REGCLASS) FROM PUBLIC, anon, authenticated;

-- Backfill: the flag is what the LAST terminal-or-reopen event of the case says.
UPDATE social_wiring.processo_indice i
   SET terminal = u.terminal
  FROM (SELECT DISTINCT ON (e.stream_id) e.stream_id,
               e.event_type IN ('processo_encerrado', 'processo_cancelado', 'proposta_recusada', 'proposta_desistida', 'proposta_preterida') AS terminal
          FROM social_wiring.es_events e
         WHERE e.stream_type = 'processo_venda'
           AND e.event_type IN ('processo_encerrado', 'processo_cancelado', 'proposta_recusada', 'proposta_desistida', 'proposta_preterida', 'processo_reaberto')
         ORDER BY e.stream_id, e.version DESC) u
 WHERE i.processo_id = u.stream_id AND i.terminal IS DISTINCT FROM u.terminal;
