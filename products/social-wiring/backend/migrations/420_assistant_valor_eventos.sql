-- ============================================================================
-- Migration 420 · social_wiring: assistant_valor_eventos -- the Assistant's VALUE METRIC as recorded events
-- ============================================================================
-- Owner decision 2026-12-11: "managed operation" (and later results-based pricing) is sold on these numbers, so they must exist as dated rows,
-- not be reconstructed from state: (1) lead_qualificado, (2) visita_confirmada, (3) primeira_resposta (time to first reply), and the visit's
-- OUTCOME -- (4) visita_realizada / (5) visita_nao_realizada (a confirmed visit that actually happened, or did not and why), and the DEAL
-- stages the conversion funnel is read by -- (6) proposta_criada / (7) proposta_aceita / (8) proposta_recusada and (9) fechamento (the atendimento
-- reached the funil's final stage). Every event is stamped with the cut keys (origem, corretor, responsavel, imovel, proposta).
-- Definitions: project-history/plans/modelo-de-negocio/metrica-de-valor-assistant.md and app/services/assistant_valor_service.py (docstrings).
-- One append-only table, service-role only, tier:org. Events carry ids, enums and instants -- never message text, names or phones (no PII).
-- FORWARD-ONLY, IDEMPOTENT, backward-compatible with the previous image (only NEW objects). No definer-rights functions. No backfill (owner: do not backfill prod).
-- measurable: this table IS the append-only event log of the metric; `chave` makes every write idempotent (a replayed turn writes the row once).
SET search_path = social_wiring, public;

CREATE TABLE IF NOT EXISTS social_wiring.assistant_valor_eventos (
    id               uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id           uuid        NOT NULL,
    tipo             text        NOT NULL CHECK (tipo IN ('lead_qualificado', 'visita_confirmada', 'primeira_resposta', 'visita_realizada', 'visita_nao_realizada',
                                   'proposta_criada', 'proposta_aceita', 'proposta_recusada', 'fechamento')),
    -- julia_contatos.id (opaque: a contato erased for LGPD leaves only this id behind). NULL only for the visit OUTCOME events: the corretor records
    -- them from the CRM and the lead may never have talked to Julia; they are matched to a confirmed visit by lead_id.
    contato_id       uuid,
    lead_id          uuid,
    -- lead_qualificado: what made the lead qualified. estagio_minimo = the computed stage reached the org's rule; lead_pronto = agents'
    -- concluir_qualificacao (conclusive stage).
    gatilho          text        CHECK (gatilho IS NULL OR gatilho IN ('estagio_minimo', 'lead_pronto')),
    estagio          text,                   -- the stage key at that instant (an org-defined key, no free text)
    -- primeira_resposta: who answered first on this contato. agente = Julia, humano = a person from the inbox.
    por              text        CHECK (por IS NULL OR por IN ('agente', 'humano')),
    interacao_id     uuid,
    visita_id        uuid,                   -- visita_confirmada: julia_visitas.id; visita_realizada / visita_nao_realizada: visitas.id (the CRM visit)
    -- visita_nao_realizada: why it did not happen -- the closed enum of migration 219 as it stands since 338 (cancelada_motivo, or
    -- cliente_nao_compareceu for nao_compareceu). A reagendada visit is not an outcome (it moves; its new visit has its own).
    nao_realizada_motivo text    CHECK (nao_realizada_motivo IS NULL OR nao_realizada_motivo IN
                                     ('cliente_nao_compareceu', 'cliente_desistiu', 'imovel_indisponivel', 'outro')),
    agendada_para    timestamptz,            -- visita_confirmada: the visit's start
    -- the RAW timestamps (the metric is computed from these, never overwritten):
    inicio_em        timestamptz,            -- primeira_resposta: the lead's first inbound message (= the episode's start)
    ocorrido_em      timestamptz NOT NULL,   -- the instant the event happened (reply sent / lead qualified / visit confirmed)
    -- primeira_resposta, both clocks (computed at write time from the raw pair + the org's hours; NULL when unprovable):
    segundos_corridos integer    CHECK (segundos_corridos IS NULL OR segundos_corridos >= 0),
    segundos_uteis   integer     CHECK (segundos_uteis IS NULL OR segundos_uteis >= 0),
    -- DIMENSIONS (nullable, stamped at write time where known, never backfilled): the cuts the conversion rates are read by. Ids only.
    origem_id        uuid,                   -- leads.origem_id (lead_sources.id: the portal / origem; its `categoria` says portal|social|direto|...)
    corretor_id      uuid,                   -- leads.corretor_id (lead_corretores.id: the lead's broker)
    responsavel_user_id uuid,                -- julia_visitas.responsavel_user_id (visita_confirmada: who the agency assigned the visit to)
    imovel_codigo    text,                   -- the property: julia_visitas.codigo_imovel / visitas.codigo / leads.codigo_imovel
    proposta_id      uuid,                   -- atendimento_propostas.id: the proposta of proposta_* events; the live proposta of the visit on visit outcomes
    atendimento_id   uuid,                   -- fechamento: atendimentos.id (the deal that reached the final funil stage); proposta_* events: the proposta's atendimento
    chave            text        NOT NULL,   -- idempotency key (see assistant_valor_service.chave_*)
    created_at       timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT assistant_valor_eventos_forma CHECK (
        (tipo = 'primeira_resposta' AND contato_id IS NOT NULL AND por IS NOT NULL AND inicio_em IS NOT NULL AND segundos_corridos IS NOT NULL
            AND gatilho IS NULL AND nao_realizada_motivo IS NULL)
        OR (tipo = 'lead_qualificado' AND contato_id IS NOT NULL AND gatilho IS NOT NULL AND por IS NULL AND nao_realizada_motivo IS NULL)
        OR (tipo = 'visita_confirmada' AND contato_id IS NOT NULL AND visita_id IS NOT NULL AND por IS NULL AND gatilho IS NULL
            AND nao_realizada_motivo IS NULL)
        OR (tipo = 'visita_realizada' AND visita_id IS NOT NULL AND lead_id IS NOT NULL AND por IS NULL AND gatilho IS NULL
            AND nao_realizada_motivo IS NULL)
        OR (tipo = 'visita_nao_realizada' AND visita_id IS NOT NULL AND lead_id IS NOT NULL AND por IS NULL AND gatilho IS NULL
            AND nao_realizada_motivo IS NOT NULL)
        OR (tipo IN ('proposta_criada', 'proposta_aceita', 'proposta_recusada') AND proposta_id IS NOT NULL AND lead_id IS NOT NULL
            AND por IS NULL AND gatilho IS NULL AND nao_realizada_motivo IS NULL)
        OR (tipo = 'fechamento' AND atendimento_id IS NOT NULL AND lead_id IS NOT NULL AND por IS NULL AND gatilho IS NULL
            AND nao_realizada_motivo IS NULL)
    )
);
COMMENT ON TABLE social_wiring.assistant_valor_eventos IS 'tier:org';

CREATE UNIQUE INDEX IF NOT EXISTS uq_assistant_valor_eventos_chave ON social_wiring.assistant_valor_eventos (org_id, chave);
CREATE INDEX IF NOT EXISTS idx_assistant_valor_eventos_org_tipo_em ON social_wiring.assistant_valor_eventos (org_id, tipo, ocorrido_em DESC);
CREATE INDEX IF NOT EXISTS idx_assistant_valor_eventos_lead ON social_wiring.assistant_valor_eventos (org_id, lead_id) WHERE lead_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_assistant_valor_eventos_dim ON social_wiring.assistant_valor_eventos (org_id, origem_id, corretor_id);
CREATE INDEX IF NOT EXISTS idx_assistant_valor_eventos_contato ON social_wiring.assistant_valor_eventos (contato_id);

-- Append-only for everyone, service_role included: an event is a fact about the past.
CREATE OR REPLACE FUNCTION social_wiring.assistant_valor_eventos_imutavel() RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
BEGIN
    RAISE EXCEPTION 'assistant_valor_eventos is append-only (% refused)', TG_OP USING ERRCODE = 'integrity_constraint_violation';
END
$fn$;
REVOKE EXECUTE ON FUNCTION social_wiring.assistant_valor_eventos_imutavel() FROM PUBLIC, anon, authenticated;

DROP TRIGGER IF EXISTS trg_assistant_valor_eventos_imutavel ON social_wiring.assistant_valor_eventos;
CREATE TRIGGER trg_assistant_valor_eventos_imutavel
    BEFORE UPDATE OR DELETE ON social_wiring.assistant_valor_eventos
    FOR EACH ROW EXECUTE FUNCTION social_wiring.assistant_valor_eventos_imutavel();

REVOKE ALL ON social_wiring.assistant_valor_eventos FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT ON social_wiring.assistant_valor_eventos TO service_role;
ALTER TABLE social_wiring.assistant_valor_eventos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.assistant_valor_eventos;
CREATE POLICY "service_role_bypass" ON social_wiring.assistant_valor_eventos FOR ALL TO service_role USING (true) WITH CHECK (true);
