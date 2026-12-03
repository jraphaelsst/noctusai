-- 096_mecanismo_orcamento_config.sql -- the mechanism suite's per-run COST CAP joins the platform-admin eval config (owner 2026-12-03).
--
-- Why: the cap was a fixed USD 5.00 (env STUDIO_MECANISMO_RUN_BUDGET_USD), blind to the agent's model. A full suite on claude-sonnet-5-5 costs
-- ~USD 6.3 (prod run 8b5b28d0: 150 executions x USD 0.0418), so it was cut at case 60 (orcamento_excedido -> aprovado=false) and no Sonnet
-- version could ever pass the publish gate. The cap now lives next to the loop limits in agents.runtime_settings (086) and is frozen on each
-- run as its limite_usd when the run starts.
--   eval_mecanismo_orcamento_usd   per-RUN cost cap of the mechanism suite, 0 < x <= 500 (code default USD 20, DERIVED:
--                                  150 x 0.0418 x 2.5 [claude-opus-5 / sonnet-5-5 price ratio] x 1.25 head-room, rounded up to 5;
--                                  app/studio/eval_mecanismo_orcamento.py). No row = the code default.
--
-- Backward-compatible with the previous image (auto-rollback runs N-1 on N): the old image's 3-argument RPC call keeps resolving, because the new
-- 4th parameter has a DEFAULT NULL (NULL = leave the stored / default value); the old image never reads the new key. Tiny table, constraint
-- swap under a short lock_timeout. Tier: platform (service role only). Forward-only + idempotent.

SET search_path = agents, public;
SET LOCAL lock_timeout = '5s';

-- 1 . the key + its bound ---------------------------------------------------------------------------------------------
ALTER TABLE agents.runtime_settings DROP CONSTRAINT IF EXISTS runtime_settings_key_check;
ALTER TABLE agents.runtime_settings ADD CONSTRAINT runtime_settings_key_check
    CHECK (key IN ('approval_timeout_seconds', 'max_turns', 'messages_rate_limit', 'numero_fallback_atendimento',
                   'eval_loop_alvo', 'eval_loop_orcamento_usd', 'eval_loop_rodadas_max', 'eval_mecanismo_orcamento_usd'));

ALTER TABLE agents.runtime_settings DROP CONSTRAINT IF EXISTS runtime_settings_eval_loop_valores;
ALTER TABLE agents.runtime_settings ADD CONSTRAINT runtime_settings_eval_loop_valores
    CHECK (
        (key <> 'eval_loop_alvo'
            OR (jsonb_typeof(value) = 'number' AND (value #>> '{}')::numeric > 0 AND (value #>> '{}')::numeric <= 1))
        AND (key <> 'eval_loop_orcamento_usd'
            OR (jsonb_typeof(value) = 'number' AND (value #>> '{}')::numeric > 0 AND (value #>> '{}')::numeric <= 500))
        AND (key <> 'eval_mecanismo_orcamento_usd'
            OR (jsonb_typeof(value) = 'number' AND (value #>> '{}')::numeric > 0 AND (value #>> '{}')::numeric <= 500))
        AND (key <> 'eval_loop_rodadas_max'
            OR (jsonb_typeof(value) = 'number' AND (value #>> '{}')::numeric >= 1 AND (value #>> '{}')::numeric <= 100
                AND (value #>> '{}')::numeric = trunc((value #>> '{}')::numeric)))
    );

-- 2 . the change + its event, one transaction (replaces the 3-argument function of 086) -------------------------------
DROP FUNCTION IF EXISTS agents.set_eval_loop_config(NUMERIC, NUMERIC, INT, UUID);

CREATE OR REPLACE FUNCTION agents.set_eval_loop_config(
    p_alvo NUMERIC,
    p_orcamento_usd NUMERIC,
    p_rodadas_max INT,
    p_actor UUID,
    p_mecanismo_orcamento_usd NUMERIC DEFAULT NULL
) RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = agents, public
AS $$
DECLARE
    v_mec_atual NUMERIC;
    v_mec NUMERIC;
    v_antes JSONB;
    v_depois JSONB;
BEGIN
    SELECT COALESCE((SELECT (value #>> '{}')::numeric FROM agents.runtime_settings WHERE key = 'eval_mecanismo_orcamento_usd'), 20.00)
      INTO v_mec_atual;
    v_mec := COALESCE(p_mecanismo_orcamento_usd, v_mec_atual);

    SELECT jsonb_build_object(
        'alvo', COALESCE((SELECT (value #>> '{}')::numeric FROM agents.runtime_settings WHERE key = 'eval_loop_alvo'), 0.95),
        'orcamento_usd', COALESCE((SELECT (value #>> '{}')::numeric FROM agents.runtime_settings WHERE key = 'eval_loop_orcamento_usd'), 5.00),
        'rodadas_max', COALESCE((SELECT (value #>> '{}')::int FROM agents.runtime_settings WHERE key = 'eval_loop_rodadas_max'), 10),
        'mecanismo_orcamento_usd', v_mec_atual
    ) INTO v_antes;
    v_depois := jsonb_build_object(
        'alvo', p_alvo, 'orcamento_usd', p_orcamento_usd, 'rodadas_max', p_rodadas_max, 'mecanismo_orcamento_usd', v_mec);

    INSERT INTO agents.runtime_settings (key, value, updated_by, updated_at) VALUES
        ('eval_loop_alvo', to_jsonb(p_alvo), p_actor, now()),
        ('eval_loop_orcamento_usd', to_jsonb(p_orcamento_usd), p_actor, now()),
        ('eval_loop_rodadas_max', to_jsonb(p_rodadas_max), p_actor, now()),
        ('eval_mecanismo_orcamento_usd', to_jsonb(v_mec), p_actor, now())
    ON CONFLICT (key) DO UPDATE
        SET value = EXCLUDED.value, updated_by = EXCLUDED.updated_by, updated_at = EXCLUDED.updated_at;

    IF v_antes IS DISTINCT FROM v_depois THEN
        INSERT INTO agents.eval_loop_config_eventos (evento, antes, depois, actor_id)
        VALUES ('loop_config_alterada', v_antes, v_depois, p_actor);
    END IF;
    RETURN v_depois;
END;
$$;

REVOKE ALL ON FUNCTION agents.set_eval_loop_config(NUMERIC, NUMERIC, INT, UUID, NUMERIC) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION agents.set_eval_loop_config(NUMERIC, NUMERIC, INT, UUID, NUMERIC) TO service_role;
