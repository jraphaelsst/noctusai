-- 097_eval_cobertura_consolidado_paridade.sql -- the publish gate's coverage rule agrees with the runner's skip rule (prod 2026-12-03).
--
-- Why: the mechanism runner skips every case whose state is `consolidado` and not affected (consolidacao.decidir_selecao looks ONLY at the
-- estado), but agents.eval_run_cobre_casos (072) also demanded `sequencia >= limite` on BOTH the skip row and the live state. A case that
-- reconsolidates from `revalidar` does so after the SHORT streak (3 normal / 6 critico) yet is stored with the full `consolidar_*` limite,
-- so it is `consolidado` with sequencia < limite by design (owner rule 2026-11-09). 33 such cases were skipped by run 356b87d8 (42/42 executed,
-- aprovado, completa) and the gate still refused it: cobertura_completa=false, `reprovada`, and no UI path could fix it.
-- Rule now: a skipped case is covered while it is `consolidado` BOTH as recorded when the run skipped it AND now (a regression after the run
-- still revokes the coverage). `revalidar` / `em_validacao` are never covered. The streak counter is not part of "consolidado": the state IS the proof.
--
-- Backward-compatible with the previous image: same signature and return type, CREATE OR REPLACE only; only more runs read as covered. Forward-only, idempotent.

SET search_path = agents, public;

CREATE OR REPLACE FUNCTION agents.eval_run_cobre_casos(
    p_org_id UUID, p_agent_id UUID, p_run_id UUID, p_run_tipo TEXT, p_suite TEXT
) RETURNS BOOLEAN
LANGUAGE sql STABLE
SET search_path = agents, public
AS $$
    SELECT NOT EXISTS (
        SELECT 1 FROM agents.eval_cases c
        WHERE c.org_id = p_org_id AND c.agent_id = p_agent_id AND c.ativo AND c.suite = p_suite
          AND NOT (
              (p_run_tipo = 'comportamento'
               AND EXISTS (SELECT 1 FROM agents.eval_results r WHERE r.run_id = p_run_id AND r.case_id = c.id))
              OR (p_run_tipo = 'mecanismo'
                  AND EXISTS (SELECT 1 FROM agents.eval_mecanismo_execucoes x WHERE x.run_id = p_run_id AND x.case_id = c.id))
              OR EXISTS (
                  SELECT 1 FROM agents.eval_casos_pulados p
                  JOIN agents.eval_case_estado s ON s.case_id = p.case_id
                  WHERE p.run_id = p_run_id AND p.run_tipo = p_run_tipo AND p.case_id = c.id
                    AND p.estado = 'consolidado' AND s.estado = 'consolidado'
              )
          )
    );
$$;
REVOKE ALL ON FUNCTION agents.eval_run_cobre_casos(UUID, UUID, UUID, TEXT, TEXT) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION agents.eval_run_cobre_casos(UUID, UUID, UUID, TEXT, TEXT) TO service_role;
