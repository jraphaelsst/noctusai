-- 425_negocio_fechamento.sql -- social_wiring: when a deal is CLOSED, and its cancellation (distrato), as events.
-- The owner's rule: a deal is closed when BOTH the purchase contract (compra e venda / promessa) is SIGNED and the sinal is
-- confirmed PAID. That is not a pipeline stage move: it is derived from two facts, each one an event. A closed deal can be
-- cancelled (distrato): the comprador who gives up loses the sinal; the vendedor who gives up returns it and pays a multa
-- equal to it. Nothing is erased or overwritten: every fact is an immutable row and the state is re-derived from them.
--   * `atendimento_negocio_eventos` -- append-only by PRIVILEGE (same shape as `processo_permissoes_eventos`, 413): one row per
--     fact, intent-named `tipo`:
--       contrato_assinado           the deal's purchase contract reached status 'assinado' (written by the trigger below, any path)
--       sinal_pagamento_confirmado  someone confirmed a sinal parcela was paid (who, when, amount, optional comprovante)
--       sinal_pagamento_estornado   that confirmation was reverted (a confirmation is NEVER edited or deleted)
--       negocio_fechado             DERIVED: contract signed AND every sinal parcela has a standing confirmation; first wins,
--                                   idempotent (never two in a row)
--       negocio_fechamento_revertido DERIVED: an estorno took a closed deal back below the rule
--       negocio_distratado          the closed deal was cancelled: parte_desistente, sinal_valor, sinal_retido, multa_valor
--   * writers (SQL functions, ONE transaction each, one writer per atendimento via an advisory lock): negocio_sinal_confirmar,
--     negocio_sinal_estornar, negocio_distratar -- each writes its event and then re-derives the closure in the same transaction;
--   * readers: negocio_estado (one deal: the facts, the derived state and the distrato's money preview), negocios_fechamentos
--     (the metrics panel: closures and distratos in a period, with corretor, proposta, valor and whether the deal is closed now).
-- A refusal is raised as 'negocio:<codigo>' (SQLSTATE P0001); the service maps each code to a named pt-BR message.
-- Safe order: apply BEFORE the image. Additive only (a new table, a trigger that only INSERTs into it, new functions); the previous
-- image never reads any of it. Idempotent. Backfill: one contrato_assinado per contract already signed (origem 'backfill');
-- no closure is backfilled -- no sinal was ever confirmed before this migration.
-- measurable: closures per period / per corretor, time from signature to sinal confirmation to closure, distratos by side, sinal
-- retained vs multa paid, how often a confirmation is reverted.
SET search_path = social_wiring, public;
SET LOCAL lock_timeout = '5s';

CREATE TABLE IF NOT EXISTS social_wiring.atendimento_negocio_eventos (
    id                       UUID          PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id                   UUID          NOT NULL,
    -- No FK on purpose: the history outlives a hard delete of what it talks about (an append-only table cannot cascade).
    atendimento_id           UUID          NOT NULL,
    tipo                     TEXT          NOT NULL CHECK (tipo IN (
                                 'contrato_assinado', 'sinal_pagamento_confirmado', 'sinal_pagamento_estornado',
                                 'negocio_fechado', 'negocio_fechamento_revertido', 'negocio_distratado')),
    origem                   TEXT          NOT NULL DEFAULT 'operador'
                                 CHECK (origem IN ('operador', 'gatilho', 'derivado', 'backfill')),
    contrato_id              UUID,
    parcela_id               UUID,
    -- estorno -> the confirmation it reverts; fechamento_revertido -> the estorno that caused it.
    evento_ref_id            UUID,
    -- confirmation: the amount paid; negocio_fechado: the deal's value at closure.
    valor                    NUMERIC(14,2),
    pago_em                  DATE,
    comprovante_documento_id UUID,
    parte_desistente         TEXT          CHECK (parte_desistente IS NULL OR parte_desistente IN ('comprador', 'vendedor')),
    sinal_valor              NUMERIC(14,2),
    sinal_retido             BOOLEAN,
    multa_valor              NUMERIC(14,2),
    motivo                   TEXT,
    quem                     UUID,
    -- clock_timestamp, not now(): two events of one transaction (an estorno and the reversal it causes) must still order.
    quando                   TIMESTAMPTZ   NOT NULL DEFAULT clock_timestamp(),
    CONSTRAINT negocio_evento_forma CHECK (
        (tipo <> 'contrato_assinado' OR contrato_id IS NOT NULL)
        AND (tipo <> 'sinal_pagamento_confirmado' OR (parcela_id IS NOT NULL AND valor IS NOT NULL AND valor > 0))
        AND (tipo <> 'sinal_pagamento_estornado' OR evento_ref_id IS NOT NULL)
        AND (tipo <> 'negocio_distratado' OR (parte_desistente IS NOT NULL AND sinal_valor IS NOT NULL
                                              AND sinal_retido IS NOT NULL AND multa_valor IS NOT NULL)))
);
COMMENT ON TABLE social_wiring.atendimento_negocio_eventos IS 'tier:org';
REVOKE ALL ON social_wiring.atendimento_negocio_eventos FROM PUBLIC, anon, authenticated;
GRANT ALL ON social_wiring.atendimento_negocio_eventos TO service_role;
ALTER TABLE social_wiring.atendimento_negocio_eventos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON social_wiring.atendimento_negocio_eventos;
CREATE POLICY "service_role_bypass" ON social_wiring.atendimento_negocio_eventos FOR ALL TO service_role USING (true) WITH CHECK (true);
CREATE INDEX IF NOT EXISTS idx_negocio_eventos_atendimento ON social_wiring.atendimento_negocio_eventos (atendimento_id, quando);
CREATE INDEX IF NOT EXISTS idx_negocio_eventos_org_tipo ON social_wiring.atendimento_negocio_eventos (org_id, tipo, quando);
-- One signature fact per contract, one estorno per confirmation, one distrato per deal.
CREATE UNIQUE INDEX IF NOT EXISTS uq_negocio_eventos_contrato_assinado
    ON social_wiring.atendimento_negocio_eventos (contrato_id) WHERE tipo = 'contrato_assinado';
CREATE UNIQUE INDEX IF NOT EXISTS uq_negocio_eventos_estorno
    ON social_wiring.atendimento_negocio_eventos (evento_ref_id) WHERE tipo = 'sinal_pagamento_estornado';
CREATE UNIQUE INDEX IF NOT EXISTS uq_negocio_eventos_distrato
    ON social_wiring.atendimento_negocio_eventos (atendimento_id) WHERE tipo = 'negocio_distratado';
-- Append-only by PRIVILEGE (no trigger): the service role may only INSERT and SELECT this history, never UPDATE/DELETE.
REVOKE UPDATE, DELETE, TRUNCATE ON social_wiring.atendimento_negocio_eventos FROM service_role;

-- The derived state of one deal, from its events + its sinal parcelas. Pure read.
CREATE OR REPLACE FUNCTION social_wiring.negocio_estado(p_org UUID, p_atendimento UUID) RETURNS JSONB
LANGUAGE plpgsql STABLE SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_contrato     JSONB;
    v_sinais       JSONB;
    v_total        INTEGER;
    v_confirmados  INTEGER;
    v_sinal_valor  NUMERIC(14,2);
    v_ultimo       TEXT;
    v_fechado_em   TIMESTAMPTZ;
    v_distrato     JSONB;
BEGIN
    SELECT jsonb_build_object('contrato_id', e.contrato_id, 'assinado_em', e.quando, 'evento_id', e.id) INTO v_contrato
      FROM social_wiring.atendimento_negocio_eventos e
     WHERE e.org_id = p_org AND e.atendimento_id = p_atendimento AND e.tipo = 'contrato_assinado'
     ORDER BY e.quando, e.id LIMIT 1;

    -- Each sinal parcela with its standing confirmation (a confirmation no estorno points at).
    WITH conf AS (
        SELECT DISTINCT ON (c.parcela_id) c.*
          FROM social_wiring.atendimento_negocio_eventos c
         WHERE c.org_id = p_org AND c.atendimento_id = p_atendimento AND c.tipo = 'sinal_pagamento_confirmado'
           AND NOT EXISTS (SELECT 1 FROM social_wiring.atendimento_negocio_eventos x
                            WHERE x.tipo = 'sinal_pagamento_estornado' AND x.evento_ref_id = c.id)
         ORDER BY c.parcela_id, c.quando DESC, c.id DESC
    )
    SELECT coalesce(jsonb_agg(jsonb_build_object(
               'parcela_id', p.id, 'valor', p.valor,
               'confirmacao', CASE WHEN conf.id IS NULL THEN NULL ELSE jsonb_build_object(
                   'evento_id', conf.id, 'valor', conf.valor, 'pago_em', conf.pago_em, 'quem', conf.quem,
                   'quando', conf.quando, 'comprovante_documento_id', conf.comprovante_documento_id) END)
               ORDER BY p.ordem, p.created_at), '[]'::jsonb),
           count(p.id), count(conf.id), coalesce(sum(conf.valor), 0)
      INTO v_sinais, v_total, v_confirmados, v_sinal_valor
      FROM social_wiring.atendimento_negociacao_parcelas p
      LEFT JOIN conf ON conf.parcela_id = p.id
     WHERE p.org_id = p_org AND p.atendimento_id = p_atendimento AND p.tipo = 'sinal';

    SELECT e.tipo, e.quando INTO v_ultimo, v_fechado_em
      FROM social_wiring.atendimento_negocio_eventos e
     WHERE e.org_id = p_org AND e.atendimento_id = p_atendimento
       AND e.tipo IN ('negocio_fechado', 'negocio_fechamento_revertido')
     ORDER BY e.quando DESC, e.id DESC LIMIT 1;

    SELECT jsonb_build_object('evento_id', e.id, 'distratado_em', e.quando, 'quem', e.quem, 'parte_desistente', e.parte_desistente,
                              'sinal_valor', e.sinal_valor, 'sinal_retido', e.sinal_retido, 'multa_valor', e.multa_valor,
                              'motivo', e.motivo) INTO v_distrato
      FROM social_wiring.atendimento_negocio_eventos e
     WHERE e.org_id = p_org AND e.atendimento_id = p_atendimento AND e.tipo = 'negocio_distratado';

    RETURN jsonb_build_object(
        'atendimento_id', p_atendimento,
        'contrato_assinado', v_contrato,
        'sinais', v_sinais,
        'sinais_total', v_total,
        'sinais_confirmados', v_confirmados,
        'sinal_valor_confirmado', v_sinal_valor,
        'condicoes_atendidas', v_contrato IS NOT NULL AND v_total > 0 AND v_confirmados = v_total,
        'fechado', v_distrato IS NULL AND coalesce(v_ultimo = 'negocio_fechado', false),
        'fechado_em', CASE WHEN v_distrato IS NULL AND v_ultimo = 'negocio_fechado' THEN v_fechado_em END,
        'distrato', v_distrato,
        -- What a distrato WOULD mean now, computed here so the screen shows the server's numbers, not its own.
        'distrato_previa', jsonb_build_object(
            'comprador', jsonb_build_object('sinal_valor', v_sinal_valor, 'sinal_retido', true, 'multa_valor', 0),
            'vendedor', jsonb_build_object('sinal_valor', v_sinal_valor, 'sinal_retido', false, 'multa_valor', v_sinal_valor)));
END
$fn$;
REVOKE ALL ON FUNCTION social_wiring.negocio_estado(UUID, UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.negocio_estado(UUID, UUID) TO service_role;

-- Re-derives the closure after a fact landed (caller holds the deal's lock). Writes negocio_fechado when the rule is met and the
-- deal is not closed; negocio_fechamento_revertido when a closed deal no longer meets it. Never after a distrato. Internal.
CREATE OR REPLACE FUNCTION social_wiring._negocio_derivar(p_org UUID, p_atendimento UUID, p_por UUID, p_causa UUID) RETURNS JSONB
LANGUAGE plpgsql SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_estado JSONB := social_wiring.negocio_estado(p_org, p_atendimento);
BEGIN
    IF v_estado->'distrato' <> 'null'::jsonb THEN
        RETURN v_estado;
    END IF;
    IF (v_estado->>'condicoes_atendidas')::boolean AND NOT (v_estado->>'fechado')::boolean THEN
        INSERT INTO social_wiring.atendimento_negocio_eventos (org_id, atendimento_id, tipo, origem, valor, evento_ref_id, quem)
        SELECT p_org, p_atendimento, 'negocio_fechado', 'derivado', n.valor_negociado, p_causa, p_por
          FROM (SELECT 1) one
          LEFT JOIN social_wiring.atendimento_negociacao n ON n.atendimento_id = p_atendimento AND n.org_id = p_org;
    ELSIF NOT (v_estado->>'condicoes_atendidas')::boolean AND (v_estado->>'fechado')::boolean THEN
        INSERT INTO social_wiring.atendimento_negocio_eventos (org_id, atendimento_id, tipo, origem, evento_ref_id, quem)
        VALUES (p_org, p_atendimento, 'negocio_fechamento_revertido', 'derivado', p_causa, p_por);
    ELSE
        RETURN v_estado;
    END IF;
    RETURN social_wiring.negocio_estado(p_org, p_atendimento);
END
$fn$;
REVOKE ALL ON FUNCTION social_wiring._negocio_derivar(UUID, UUID, UUID, UUID) FROM PUBLIC, anon, authenticated, service_role;

CREATE OR REPLACE FUNCTION social_wiring.negocio_sinal_confirmar(
    p_org UUID, p_atendimento UUID, p_parcela UUID, p_valor NUMERIC, p_pago_em DATE, p_comprovante UUID, p_por UUID
) RETURNS JSONB
LANGUAGE plpgsql SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_parcela social_wiring.atendimento_negociacao_parcelas%ROWTYPE;
    v_id      UUID;
BEGIN
    PERFORM pg_advisory_xact_lock(hashtext('negocio:' || p_atendimento::text));
    SELECT * INTO v_parcela FROM social_wiring.atendimento_negociacao_parcelas
     WHERE id = p_parcela AND org_id = p_org AND atendimento_id = p_atendimento;
    IF NOT FOUND THEN
        RAISE EXCEPTION USING ERRCODE = 'P0001', MESSAGE = 'negocio:parcela_inexistente';
    END IF;
    IF v_parcela.tipo <> 'sinal' THEN
        RAISE EXCEPTION USING ERRCODE = 'P0001', MESSAGE = 'negocio:parcela_nao_e_sinal';
    END IF;
    IF EXISTS (SELECT 1 FROM social_wiring.atendimento_negocio_eventos
                WHERE atendimento_id = p_atendimento AND tipo = 'negocio_distratado') THEN
        RAISE EXCEPTION USING ERRCODE = 'P0001', MESSAGE = 'negocio:distratado';
    END IF;
    IF EXISTS (SELECT 1 FROM social_wiring.atendimento_negocio_eventos c
                WHERE c.atendimento_id = p_atendimento AND c.tipo = 'sinal_pagamento_confirmado' AND c.parcela_id = p_parcela
                  AND NOT EXISTS (SELECT 1 FROM social_wiring.atendimento_negocio_eventos x
                                   WHERE x.tipo = 'sinal_pagamento_estornado' AND x.evento_ref_id = c.id)) THEN
        RAISE EXCEPTION USING ERRCODE = 'P0001', MESSAGE = 'negocio:sinal_ja_confirmado';
    END IF;
    IF coalesce(p_valor, v_parcela.valor) IS NULL OR coalesce(p_valor, v_parcela.valor) <= 0 THEN
        RAISE EXCEPTION USING ERRCODE = 'P0001', MESSAGE = 'negocio:valor_invalido';
    END IF;
    IF p_comprovante IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM social_wiring.atendimento_documentos d
         WHERE d.id = p_comprovante AND d.org_id = p_org AND d.atendimento_id = p_atendimento AND d.deleted_at IS NULL) THEN
        RAISE EXCEPTION USING ERRCODE = 'P0001', MESSAGE = 'negocio:comprovante_inexistente';
    END IF;
    INSERT INTO social_wiring.atendimento_negocio_eventos
        (org_id, atendimento_id, tipo, parcela_id, valor, pago_em, comprovante_documento_id, quem)
    VALUES (p_org, p_atendimento, 'sinal_pagamento_confirmado', p_parcela, coalesce(p_valor, v_parcela.valor),
            coalesce(p_pago_em, current_date), p_comprovante, p_por)
    RETURNING id INTO v_id;
    RETURN social_wiring._negocio_derivar(p_org, p_atendimento, p_por, v_id);
END
$fn$;
REVOKE ALL ON FUNCTION social_wiring.negocio_sinal_confirmar(UUID, UUID, UUID, NUMERIC, DATE, UUID, UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.negocio_sinal_confirmar(UUID, UUID, UUID, NUMERIC, DATE, UUID, UUID) TO service_role;

CREATE OR REPLACE FUNCTION social_wiring.negocio_sinal_estornar(
    p_org UUID, p_atendimento UUID, p_evento UUID, p_motivo TEXT, p_por UUID
) RETURNS JSONB
LANGUAGE plpgsql SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_conf social_wiring.atendimento_negocio_eventos%ROWTYPE;
    v_id   UUID;
BEGIN
    PERFORM pg_advisory_xact_lock(hashtext('negocio:' || p_atendimento::text));
    SELECT * INTO v_conf FROM social_wiring.atendimento_negocio_eventos
     WHERE id = p_evento AND org_id = p_org AND atendimento_id = p_atendimento AND tipo = 'sinal_pagamento_confirmado';
    IF NOT FOUND THEN
        RAISE EXCEPTION USING ERRCODE = 'P0001', MESSAGE = 'negocio:confirmacao_inexistente';
    END IF;
    IF EXISTS (SELECT 1 FROM social_wiring.atendimento_negocio_eventos
                WHERE atendimento_id = p_atendimento AND tipo = 'negocio_distratado') THEN
        RAISE EXCEPTION USING ERRCODE = 'P0001', MESSAGE = 'negocio:distratado';
    END IF;
    IF EXISTS (SELECT 1 FROM social_wiring.atendimento_negocio_eventos
                WHERE tipo = 'sinal_pagamento_estornado' AND evento_ref_id = p_evento) THEN
        RAISE EXCEPTION USING ERRCODE = 'P0001', MESSAGE = 'negocio:ja_estornado';
    END IF;
    IF nullif(btrim(coalesce(p_motivo, '')), '') IS NULL THEN
        RAISE EXCEPTION USING ERRCODE = 'P0001', MESSAGE = 'negocio:motivo_obrigatorio';
    END IF;
    INSERT INTO social_wiring.atendimento_negocio_eventos
        (org_id, atendimento_id, tipo, parcela_id, evento_ref_id, valor, motivo, quem)
    VALUES (p_org, p_atendimento, 'sinal_pagamento_estornado', v_conf.parcela_id, p_evento, v_conf.valor, btrim(p_motivo), p_por)
    RETURNING id INTO v_id;
    RETURN social_wiring._negocio_derivar(p_org, p_atendimento, p_por, v_id);
END
$fn$;
REVOKE ALL ON FUNCTION social_wiring.negocio_sinal_estornar(UUID, UUID, UUID, TEXT, UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.negocio_sinal_estornar(UUID, UUID, UUID, TEXT, UUID) TO service_role;

-- The money consequence is computed HERE from the standing confirmations, never taken from the caller.
CREATE OR REPLACE FUNCTION social_wiring.negocio_distratar(
    p_org UUID, p_atendimento UUID, p_parte TEXT, p_motivo TEXT, p_por UUID
) RETURNS JSONB
LANGUAGE plpgsql SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_estado JSONB;
    v_sinal  NUMERIC(14,2);
BEGIN
    PERFORM pg_advisory_xact_lock(hashtext('negocio:' || p_atendimento::text));
    IF p_parte IS NULL OR p_parte NOT IN ('comprador', 'vendedor') THEN
        RAISE EXCEPTION USING ERRCODE = 'P0001', MESSAGE = 'negocio:parte_invalida';
    END IF;
    v_estado := social_wiring.negocio_estado(p_org, p_atendimento);
    IF v_estado->'distrato' <> 'null'::jsonb THEN
        RAISE EXCEPTION USING ERRCODE = 'P0001', MESSAGE = 'negocio:distratado';
    END IF;
    IF NOT (v_estado->>'fechado')::boolean THEN
        RAISE EXCEPTION USING ERRCODE = 'P0001', MESSAGE = 'negocio:nao_fechado';
    END IF;
    v_sinal := (v_estado->>'sinal_valor_confirmado')::numeric;
    INSERT INTO social_wiring.atendimento_negocio_eventos
        (org_id, atendimento_id, tipo, parte_desistente, sinal_valor, sinal_retido, multa_valor, motivo, quem)
    VALUES (p_org, p_atendimento, 'negocio_distratado', p_parte, v_sinal, p_parte = 'comprador',
            CASE WHEN p_parte = 'vendedor' THEN v_sinal ELSE 0 END, nullif(btrim(coalesce(p_motivo, '')), ''), p_por);
    RETURN social_wiring.negocio_estado(p_org, p_atendimento);
END
$fn$;
REVOKE ALL ON FUNCTION social_wiring.negocio_distratar(UUID, UUID, TEXT, TEXT, UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.negocio_distratar(UUID, UUID, TEXT, TEXT, UUID) TO service_role;

-- Every path that signs a contract (the contract screen, the physical-signature mark, the e-signature webhook) ends in this
-- UPDATE/INSERT, so the signature fact is recorded in the SAME transaction whatever the path. 'outro' is not a purchase contract.
CREATE OR REPLACE FUNCTION social_wiring._negocio_contrato_assinado() RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_id UUID;
BEGIN
    IF NEW.status <> 'assinado' OR NEW.modelo = 'outro' OR NEW.deleted_at IS NOT NULL THEN
        RETURN NULL;
    END IF;
    IF TG_OP = 'UPDATE' AND OLD.status = 'assinado' THEN
        RETURN NULL;
    END IF;
    PERFORM pg_advisory_xact_lock(hashtext('negocio:' || NEW.atendimento_id::text));
    INSERT INTO social_wiring.atendimento_negocio_eventos (org_id, atendimento_id, tipo, origem, contrato_id, quem, quando)
    VALUES (NEW.org_id, NEW.atendimento_id, 'contrato_assinado', 'gatilho', NEW.id, NEW.status_por, coalesce(NEW.status_em, now()))
    ON CONFLICT (contrato_id) WHERE tipo = 'contrato_assinado' DO NOTHING
    RETURNING id INTO v_id;
    IF v_id IS NOT NULL THEN
        PERFORM social_wiring._negocio_derivar(NEW.org_id, NEW.atendimento_id, NEW.status_por, v_id);
    END IF;
    RETURN NULL;
END
$fn$;
REVOKE ALL ON FUNCTION social_wiring._negocio_contrato_assinado() FROM PUBLIC, anon, authenticated, service_role;
DROP TRIGGER IF EXISTS trg_negocio_contrato_assinado ON social_wiring.atendimento_contratos;
CREATE TRIGGER trg_negocio_contrato_assinado
    AFTER INSERT OR UPDATE OF status ON social_wiring.atendimento_contratos
    FOR EACH ROW EXECUTE FUNCTION social_wiring._negocio_contrato_assinado();

INSERT INTO social_wiring.atendimento_negocio_eventos (org_id, atendimento_id, tipo, origem, contrato_id, quem, quando)
SELECT c.org_id, c.atendimento_id, 'contrato_assinado', 'backfill', c.id, c.status_por, coalesce(c.status_em, c.updated_at, c.created_at)
  FROM social_wiring.atendimento_contratos c
 WHERE c.status = 'assinado' AND c.modelo <> 'outro' AND c.deleted_at IS NULL
ON CONFLICT (contrato_id) WHERE tipo = 'contrato_assinado' DO NOTHING;

-- The metrics panel: one row per closure or distrato that HAPPENED in [p_de, p_ate] (inclusive days, either bound optional), with
-- the deal's corretor(es) (the card's members, else the lead's corretor), its accepted proposta, its value and whether it is
-- closed NOW (a closure later reverted or distratado still shows, with fechado_atual = false).
CREATE OR REPLACE FUNCTION social_wiring.negocios_fechamentos(p_org UUID, p_de DATE DEFAULT NULL, p_ate DATE DEFAULT NULL)
RETURNS TABLE (
    evento           TEXT,
    evento_id        UUID,
    ocorrido_em      TIMESTAMPTZ,
    atendimento_id   UUID,
    cliente_id       UUID,
    proposta_id      UUID,
    corretor_ids     UUID[],
    valor            NUMERIC,
    fechado_atual    BOOLEAN,
    parte_desistente TEXT,
    sinal_valor      NUMERIC,
    sinal_retido     BOOLEAN,
    multa_valor      NUMERIC
)
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
    WITH ev AS (
        SELECT e.* FROM social_wiring.atendimento_negocio_eventos e
         WHERE e.org_id = p_org AND e.tipo IN ('negocio_fechado', 'negocio_distratado')
           AND (p_de IS NULL OR e.quando >= p_de::timestamptz)
           AND (p_ate IS NULL OR e.quando < (p_ate + 1)::timestamptz)
    ), atual AS (
        SELECT DISTINCT ON (e.atendimento_id) e.atendimento_id, e.tipo
          FROM social_wiring.atendimento_negocio_eventos e
         WHERE e.org_id = p_org AND e.tipo IN ('negocio_fechado', 'negocio_fechamento_revertido', 'negocio_distratado')
           AND e.atendimento_id IN (SELECT ev.atendimento_id FROM ev)
         ORDER BY e.atendimento_id, (e.tipo = 'negocio_distratado') DESC, e.quando DESC, e.id DESC
    )
    SELECT CASE ev.tipo WHEN 'negocio_fechado' THEN 'fechamento' ELSE 'distrato' END,
           ev.id, ev.quando, ev.atendimento_id, a.cliente_id,
           (SELECT p.id FROM social_wiring.atendimento_propostas p
             WHERE p.org_id = p_org AND p.atendimento_id = ev.atendimento_id AND p.status = 'aceita'
             ORDER BY p.aceita_em DESC NULLS LAST, p.created_at DESC LIMIT 1),
           coalesce(
               (SELECT array_agg(m.lead_corretor_id ORDER BY m.created_at) FROM social_wiring.cliente_membros m
                 WHERE m.org_id = p_org AND m.cliente_id = a.cliente_id),
               (SELECT ARRAY[l.corretor_id] FROM social_wiring.leads l
                 WHERE l.id = a.lead_id AND l.corretor_id IS NOT NULL),
               '{}'::uuid[]),
           CASE WHEN ev.tipo = 'negocio_fechado' THEN ev.valor
                ELSE (SELECT n.valor_negociado FROM social_wiring.atendimento_negociacao n
                       WHERE n.atendimento_id = ev.atendimento_id AND n.org_id = p_org) END,
           coalesce(atual.tipo = 'negocio_fechado', false),
           ev.parte_desistente, ev.sinal_valor, ev.sinal_retido, ev.multa_valor
      FROM ev
      LEFT JOIN social_wiring.atendimentos a ON a.id = ev.atendimento_id AND a.org_id = p_org
      LEFT JOIN atual ON atual.atendimento_id = ev.atendimento_id
     ORDER BY ev.quando, ev.id
$fn$;
REVOKE ALL ON FUNCTION social_wiring.negocios_fechamentos(UUID, DATE, DATE) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.negocios_fechamentos(UUID, DATE, DATE) TO service_role;
