-- 416_permuta_qualificacao.sql -- social_wiring: the permuta QUALIFICATION registry.
-- One Consultoria has ~278 permuta ativos; 165 of them (Vista import) say "accepts permuta" and carry no interest at all. A person (later the Julia
-- agent) contacts each owner to learn what they accept. This migration is the record of that work, shaped so the OPERATOR is data, not an assumption.
--   * `permuta_qualificacoes`        one qualification PROCESS per ativo (operator humano|agente, aberta|concluida, resultado);
--   * `permuta_qualificacao_eventos` append-only (by PRIVILEGE) intent-named events (EOA): iniciada, tentativa_registrada, resposta_registrada,
--                                    criterios_registrados, concluida. Written in the SAME transaction as the state change (the functions below);
--   * `permuta_proprietario_nao_contatar` owner-level "do not contact" (keyed by the owner's contact key, so it covers every ativo of that owner);
--   * `permuta_ativos.nao_contatar_*`    the same flag on the ativo itself;
--   * `criterios_origem` ('corretor' | 'ia') on permuta_ativos AND permuta_interesses: WHO entered the structured criteria. A human-entered value is
--     never overwritten by the LLM free-text extraction (that slice reads this column and skips rows marked 'corretor'). NOT the same as the
--     existing `origem` columns, which say where the ROW came from (manual / legacy / vista).
-- The owner's own words are appended VERBATIM to permuta_ativos.observacoes with a dated prefix "[qualificação dd/mm, <operador>]".
-- Safe order: apply BEFORE the image (additive only; N-1 never reads any of it). Idempotent.
-- measurable: attempts per owner, time to first answer, resultado mix by operator type, share of ativos qualified, "nao contatar" rate.
SET search_path = social_wiring, public;
SET LOCAL lock_timeout = '5s';

-- ---------------------------------------------------------------------------
-- 1. who entered the criteria + the do-not-contact flag, on the existing tables
-- ---------------------------------------------------------------------------
ALTER TABLE social_wiring.permuta_ativos
    ADD COLUMN IF NOT EXISTS criterios_origem     TEXT,
    ADD COLUMN IF NOT EXISTS criterios_origem_em  TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS criterios_origem_por UUID,
    ADD COLUMN IF NOT EXISTS nao_contatar_em      TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS nao_contatar_por     UUID,
    ADD COLUMN IF NOT EXISTS nao_contatar_motivo  TEXT;
ALTER TABLE social_wiring.permuta_interesses
    ADD COLUMN IF NOT EXISTS criterios_origem     TEXT,
    ADD COLUMN IF NOT EXISTS criterios_origem_em  TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS criterios_origem_por UUID;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'permuta_ativos_criterios_origem_check'
                   AND conrelid = 'social_wiring.permuta_ativos'::regclass) THEN
        ALTER TABLE social_wiring.permuta_ativos ADD CONSTRAINT permuta_ativos_criterios_origem_check
            CHECK (criterios_origem IN ('corretor', 'ia'));
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'permuta_interesses_criterios_origem_check'
                   AND conrelid = 'social_wiring.permuta_interesses'::regclass) THEN
        ALTER TABLE social_wiring.permuta_interesses ADD CONSTRAINT permuta_interesses_criterios_origem_check
            CHECK (criterios_origem IN ('corretor', 'ia'));
    END IF;
END
$$;
COMMENT ON COLUMN social_wiring.permuta_ativos.criterios_origem IS
    'Who entered the structured criteria: corretor (a person) | ia (LLM extraction). NULL = never filled. The LLM extraction must NOT overwrite a row marked corretor.';
COMMENT ON COLUMN social_wiring.permuta_interesses.criterios_origem IS
    'Who entered this interest row: corretor | ia. NULL = legacy/unknown. The LLM extraction must NOT overwrite or replace a row marked corretor.';

-- ---------------------------------------------------------------------------
-- 2. the qualification process + its append-only events
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS social_wiring.permuta_qualificacoes (
    id            UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id        UUID        NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    ativo_id      UUID        NOT NULL REFERENCES social_wiring.permuta_ativos(id) ON DELETE CASCADE,
    operador_tipo TEXT        NOT NULL CHECK (operador_tipo IN ('humano', 'agente')),
    operador_nome TEXT        NOT NULL,
    status        TEXT        NOT NULL DEFAULT 'aberta' CHECK (status IN ('aberta', 'concluida')),
    resultado     TEXT        CHECK (resultado IN ('qualificado', 'parcial', 'sem_resposta', 'nao_aceita_mais_permuta', 'nao_contatar')),
    -- Everything the operator entered, including the fields with no column of their own (caracteristicas obrigatorias, aceita na planta, outros bens).
    criterios     JSONB       NOT NULL DEFAULT '{}'::jsonb,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_por   UUID,
    concluida_at  TIMESTAMPTZ
);
-- status/resultado/concluida_at move together ONLY through permuta_qualificacao_concluir (no direct write path in the app), so no table-level guard here.
COMMENT ON TABLE social_wiring.permuta_qualificacoes IS 'tier:org';
-- Lookup of the OPEN qualification of an ativo. "At most one open" is held by the advisory lock inside permuta_qualificacao_iniciar / _nao_contatar
-- (the only creators), not by a unique index.
CREATE INDEX IF NOT EXISTS idx_sw_permuta_qualificacoes_aberta ON social_wiring.permuta_qualificacoes (ativo_id) WHERE status = 'aberta';
CREATE INDEX IF NOT EXISTS idx_sw_permuta_qualificacoes_org_ativo ON social_wiring.permuta_qualificacoes (org_id, ativo_id, created_at DESC);

CREATE TABLE IF NOT EXISTS social_wiring.permuta_qualificacao_eventos (
    id               UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id           UUID        NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    qualificacao_id  UUID        NOT NULL REFERENCES social_wiring.permuta_qualificacoes(id) ON DELETE CASCADE,
    ativo_id         UUID        NOT NULL,
    evento           TEXT        NOT NULL CHECK (evento IN
        ('qualificacao_iniciada', 'tentativa_registrada', 'resposta_registrada', 'criterios_registrados', 'qualificacao_concluida')),
    payload          JSONB       NOT NULL DEFAULT '{}'::jsonb,
    operador_tipo    TEXT        NOT NULL CHECK (operador_tipo IN ('humano', 'agente')),
    operador_nome    TEXT        NOT NULL,
    quem             UUID,
    quando           TIMESTAMPTZ NOT NULL DEFAULT now()
);
COMMENT ON TABLE social_wiring.permuta_qualificacao_eventos IS 'tier:org';
CREATE INDEX IF NOT EXISTS idx_sw_permuta_qualificacao_eventos_qual ON social_wiring.permuta_qualificacao_eventos (qualificacao_id, quando);
CREATE INDEX IF NOT EXISTS idx_sw_permuta_qualificacao_eventos_org ON social_wiring.permuta_qualificacao_eventos (org_id, evento, quando DESC);

CREATE TABLE IF NOT EXISTS social_wiring.permuta_proprietario_nao_contatar (
    org_id   UUID        NOT NULL REFERENCES public.organizations(id) ON DELETE CASCADE,
    -- The owner's contact key (phone digits, else e-mail) as built by adapter.identidade_proprietario.
    chave    TEXT        NOT NULL,
    motivo   TEXT,
    em       TIMESTAMPTZ NOT NULL DEFAULT now(),
    por      UUID,
    PRIMARY KEY (org_id, chave)
);
COMMENT ON TABLE social_wiring.permuta_proprietario_nao_contatar IS 'tier:org';

-- ---------------------------------------------------------------------------
-- 3. RLS + privileges (the permutas shape: own org for authenticated, service role for the engine)
-- ---------------------------------------------------------------------------
DO $$
DECLARE
    t TEXT;
BEGIN
    FOREACH t IN ARRAY ARRAY['permuta_qualificacoes', 'permuta_qualificacao_eventos', 'permuta_proprietario_nao_contatar']
    LOOP
        EXECUTE format('ALTER TABLE social_wiring.%I ENABLE ROW LEVEL SECURITY', t);
        EXECUTE format('DROP POLICY IF EXISTS %I ON social_wiring.%I', t || '_select_own_org', t);
        EXECUTE format('CREATE POLICY %I ON social_wiring.%I FOR SELECT TO authenticated USING (org_id = (SELECT public.current_org_id_for(''social_wiring'')))',
                       t || '_select_own_org', t);
        EXECUTE format('DROP POLICY IF EXISTS %I ON social_wiring.%I', t || '_insert_own_org', t);
        EXECUTE format('CREATE POLICY %I ON social_wiring.%I FOR INSERT TO authenticated WITH CHECK (org_id = (SELECT public.current_org_id_for(''social_wiring'')))',
                       t || '_insert_own_org', t);
        EXECUTE format('DROP POLICY IF EXISTS %I ON social_wiring.%I', t || '_service_role', t);
        EXECUTE format('CREATE POLICY %I ON social_wiring.%I FOR ALL TO service_role USING (true) WITH CHECK (true)', t || '_service_role', t);
        EXECUTE format('REVOKE ALL ON social_wiring.%I FROM PUBLIC, anon', t);
        EXECUTE format('GRANT SELECT, INSERT ON social_wiring.%I TO authenticated', t);
        EXECUTE format('GRANT ALL ON social_wiring.%I TO service_role', t);
    END LOOP;
END
$$;
-- The qualification state moves (concluding it); the events and the do-not-contact flag never UPDATE/DELETE (append-only by PRIVILEGE).
DROP POLICY IF EXISTS permuta_qualificacoes_update_own_org ON social_wiring.permuta_qualificacoes;
CREATE POLICY permuta_qualificacoes_update_own_org ON social_wiring.permuta_qualificacoes FOR UPDATE TO authenticated
    USING (org_id = (SELECT public.current_org_id_for('social_wiring'))) WITH CHECK (org_id = (SELECT public.current_org_id_for('social_wiring')));
GRANT UPDATE ON social_wiring.permuta_qualificacoes TO authenticated;
REVOKE UPDATE, DELETE, TRUNCATE ON social_wiring.permuta_qualificacao_eventos FROM authenticated, service_role;
REVOKE UPDATE, DELETE, TRUNCATE ON social_wiring.permuta_proprietario_nao_contatar FROM authenticated;

-- ---------------------------------------------------------------------------
-- 4. the writes: state change + its event(s) in ONE transaction (a plpgsql function is one). SECURITY INVOKER: RLS scopes every row to the caller's org.
-- ---------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION social_wiring.permuta_qualificacao_iniciar(
    p_org UUID, p_ativo UUID, p_operador_tipo TEXT, p_operador_nome TEXT, p_por UUID) RETURNS UUID
LANGUAGE plpgsql SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_id UUID;
    v_bloqueado TIMESTAMPTZ;
BEGIN
    PERFORM pg_advisory_xact_lock(hashtext('permuta_qualificacao:' || p_ativo::text));
    SELECT nao_contatar_em INTO v_bloqueado FROM social_wiring.permuta_ativos WHERE id = p_ativo AND org_id = p_org;
    IF NOT FOUND THEN RAISE EXCEPTION 'ativo_nao_encontrado'; END IF;
    IF v_bloqueado IS NOT NULL THEN RAISE EXCEPTION 'nao_contatar'; END IF;
    SELECT id INTO v_id FROM social_wiring.permuta_qualificacoes WHERE ativo_id = p_ativo AND status = 'aberta';
    IF FOUND THEN RETURN v_id; END IF;
    INSERT INTO social_wiring.permuta_qualificacoes (org_id, ativo_id, operador_tipo, operador_nome, created_por)
        VALUES (p_org, p_ativo, p_operador_tipo, p_operador_nome, p_por) RETURNING id INTO v_id;
    INSERT INTO social_wiring.permuta_qualificacao_eventos (org_id, qualificacao_id, ativo_id, evento, operador_tipo, operador_nome, quem)
        VALUES (p_org, v_id, p_ativo, 'qualificacao_iniciada', p_operador_tipo, p_operador_nome, p_por);
    RETURN v_id;
END
$fn$;

CREATE OR REPLACE FUNCTION social_wiring.permuta_qualificacao_tentativa(
    p_org UUID, p_qual UUID, p_toque INTEGER, p_canal TEXT, p_enviada_em TIMESTAMPTZ, p_por UUID) RETURNS UUID
LANGUAGE plpgsql SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    q social_wiring.permuta_qualificacoes%ROWTYPE;
    v_bloqueado TIMESTAMPTZ;
    v_ev UUID;
BEGIN
    SELECT * INTO q FROM social_wiring.permuta_qualificacoes WHERE id = p_qual AND org_id = p_org FOR UPDATE;
    IF NOT FOUND THEN RAISE EXCEPTION 'qualificacao_nao_encontrada'; END IF;
    IF q.status <> 'aberta' THEN RAISE EXCEPTION 'qualificacao_concluida'; END IF;
    SELECT nao_contatar_em INTO v_bloqueado FROM social_wiring.permuta_ativos WHERE id = q.ativo_id;
    IF v_bloqueado IS NOT NULL THEN RAISE EXCEPTION 'nao_contatar'; END IF;
    IF p_toque IS NULL OR p_toque NOT BETWEEN 0 AND 3 THEN RAISE EXCEPTION 'toque_invalido'; END IF;
    INSERT INTO social_wiring.permuta_qualificacao_eventos (org_id, qualificacao_id, ativo_id, evento, payload, operador_tipo, operador_nome, quem)
        VALUES (p_org, q.id, q.ativo_id, 'tentativa_registrada',
                jsonb_build_object('toque', p_toque, 'canal', p_canal, 'enviada_em', coalesce(p_enviada_em, now())),
                q.operador_tipo, q.operador_nome, p_por) RETURNING id INTO v_ev;
    RETURN v_ev;
END
$fn$;

-- What the owner said: verbatim text appended to observacoes (dated prefix) + the structured criteria on the existing columns, marked criterios_origem='corretor'.
-- p_criterios keys (all optional; a key present with null clears the column): tipos_aceitos[], regioes[], faixa_preco_min, faixa_preco_max, percentual_max,
-- aceita_completar_diferenca, limite_complemento; and, kept only in permuta_qualificacoes.criterios: quartos_min, vagas_min, condominio, aceita_na_planta, outros_bens.
CREATE OR REPLACE FUNCTION social_wiring.permuta_qualificacao_resposta(
    p_org UUID, p_qual UUID, p_texto TEXT, p_criterios JSONB, p_por UUID) RETURNS UUID
LANGUAGE plpgsql SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    q social_wiring.permuta_qualificacoes%ROWTYPE;
    v_texto TEXT := btrim(coalesce(p_texto, ''));
    v_crit JSONB := coalesce(p_criterios, '{}'::jsonb);
    v_prefixo TEXT;
    v_max_pct INTEGER;
    v_max_valor NUMERIC;
    v_tipo TEXT;
    v_ev UUID;
BEGIN
    SELECT * INTO q FROM social_wiring.permuta_qualificacoes WHERE id = p_qual AND org_id = p_org FOR UPDATE;
    IF NOT FOUND THEN RAISE EXCEPTION 'qualificacao_nao_encontrada'; END IF;
    IF q.status <> 'aberta' THEN RAISE EXCEPTION 'qualificacao_concluida'; END IF;
    IF v_texto = '' AND v_crit = '{}'::jsonb THEN RAISE EXCEPTION 'resposta_vazia'; END IF;
    v_prefixo := '[qualificação ' || to_char(now() AT TIME ZONE 'America/Sao_Paulo', 'DD/MM') || ', ' || q.operador_nome || '] ';

    IF v_texto <> '' THEN
        UPDATE social_wiring.permuta_ativos
           SET observacoes = CASE WHEN btrim(coalesce(observacoes, '')) = '' THEN v_prefixo || v_texto
                                  ELSE observacoes || E'\n\n' || v_prefixo || v_texto END
         WHERE id = q.ativo_id AND org_id = p_org;
        INSERT INTO social_wiring.permuta_qualificacao_eventos (org_id, qualificacao_id, ativo_id, evento, payload, operador_tipo, operador_nome, quem)
            VALUES (p_org, q.id, q.ativo_id, 'resposta_registrada', jsonb_build_object('texto', v_texto), q.operador_tipo, q.operador_nome, p_por)
            RETURNING id INTO v_ev;
    END IF;

    IF v_crit <> '{}'::jsonb THEN
        UPDATE social_wiring.permuta_ativos SET
            regiao_preferida           = CASE WHEN v_crit ? 'regioes' THEN
                                            ARRAY(SELECT jsonb_array_elements_text(coalesce(nullif(v_crit->'regioes', 'null'::jsonb), '[]'::jsonb)))
                                            ELSE regiao_preferida END,
            faixa_preco_min            = CASE WHEN v_crit ? 'faixa_preco_min' THEN (v_crit->>'faixa_preco_min')::numeric ELSE faixa_preco_min END,
            faixa_preco_max            = CASE WHEN v_crit ? 'faixa_preco_max' THEN (v_crit->>'faixa_preco_max')::numeric ELSE faixa_preco_max END,
            percentual_max             = CASE WHEN v_crit ? 'percentual_max' THEN (v_crit->>'percentual_max')::integer ELSE percentual_max END,
            aceita_completar_diferenca = CASE WHEN v_crit ? 'aceita_completar_diferenca' THEN (v_crit->>'aceita_completar_diferenca')::boolean
                                              ELSE aceita_completar_diferenca END,
            limite_complemento         = CASE WHEN v_crit ? 'limite_complemento' THEN (v_crit->>'limite_complemento')::numeric ELSE limite_complemento END,
            criterios_origem = 'corretor', criterios_origem_em = now(), criterios_origem_por = p_por
         WHERE id = q.ativo_id AND org_id = p_org
         RETURNING percentual_max, faixa_preco_max INTO v_max_pct, v_max_valor;

        -- Accepted property types: one interest row each. Only rows a person entered earlier are replaced; legacy and LLM rows stay.
        IF v_crit ? 'tipos_aceitos' THEN
            DELETE FROM social_wiring.permuta_interesses WHERE ativo_id = q.ativo_id AND criterios_origem = 'corretor';
            FOR v_tipo IN SELECT DISTINCT btrim(t) FROM jsonb_array_elements_text(coalesce(nullif(v_crit->'tipos_aceitos', 'null'::jsonb), '[]'::jsonb)) t
                           WHERE btrim(t) <> '' LOOP
                INSERT INTO social_wiring.permuta_interesses
                    (org_id, ativo_id, tipo, tipo_imovel, valor_maximo, percentual_max, origem, criterios_origem, criterios_origem_em, criterios_origem_por)
                    VALUES (p_org, q.ativo_id, 'imovel', v_tipo, v_max_valor, v_max_pct, 'manual', 'corretor', now(), p_por);
            END LOOP;
        END IF;

        UPDATE social_wiring.permuta_qualificacoes SET criterios = criterios || v_crit WHERE id = q.id;
        INSERT INTO social_wiring.permuta_qualificacao_eventos (org_id, qualificacao_id, ativo_id, evento, payload, operador_tipo, operador_nome, quem)
            VALUES (p_org, q.id, q.ativo_id, 'criterios_registrados', v_crit, q.operador_tipo, q.operador_nome, p_por)
            RETURNING id INTO v_ev;
    END IF;
    RETURN v_ev;
END
$fn$;

CREATE OR REPLACE FUNCTION social_wiring.permuta_qualificacao_concluir(
    p_org UUID, p_qual UUID, p_resultado TEXT, p_chave TEXT, p_motivo TEXT, p_por UUID) RETURNS VOID
LANGUAGE plpgsql SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    q social_wiring.permuta_qualificacoes%ROWTYPE;
BEGIN
    SELECT * INTO q FROM social_wiring.permuta_qualificacoes WHERE id = p_qual AND org_id = p_org FOR UPDATE;
    IF NOT FOUND THEN RAISE EXCEPTION 'qualificacao_nao_encontrada'; END IF;
    IF q.status <> 'aberta' THEN RAISE EXCEPTION 'qualificacao_concluida'; END IF;
    IF p_resultado NOT IN ('qualificado', 'parcial', 'sem_resposta', 'nao_aceita_mais_permuta', 'nao_contatar') THEN
        RAISE EXCEPTION 'resultado_invalido';
    END IF;
    UPDATE social_wiring.permuta_qualificacoes SET status = 'concluida', resultado = p_resultado, concluida_at = now() WHERE id = q.id;
    IF p_resultado = 'nao_contatar' THEN
        UPDATE social_wiring.permuta_ativos SET nao_contatar_em = now(), nao_contatar_por = p_por, nao_contatar_motivo = nullif(btrim(p_motivo), '')
         WHERE id = q.ativo_id AND org_id = p_org AND nao_contatar_em IS NULL;
        IF p_chave IS NOT NULL AND p_chave <> '' THEN
            INSERT INTO social_wiring.permuta_proprietario_nao_contatar (org_id, chave, motivo, por)
                VALUES (p_org, p_chave, nullif(btrim(p_motivo), ''), p_por) ON CONFLICT (org_id, chave) DO NOTHING;
        END IF;
    END IF;
    INSERT INTO social_wiring.permuta_qualificacao_eventos (org_id, qualificacao_id, ativo_id, evento, payload, operador_tipo, operador_nome, quem)
        VALUES (p_org, q.id, q.ativo_id, 'qualificacao_concluida',
                jsonb_build_object('resultado', p_resultado, 'motivo', nullif(btrim(coalesce(p_motivo, '')), '')),
                q.operador_tipo, q.operador_nome, p_por);
END
$fn$;

-- "Nao contatar" in one call: opens a qualification when none is open, then concludes it as nao_contatar (same transaction).
CREATE OR REPLACE FUNCTION social_wiring.permuta_qualificacao_nao_contatar(
    p_org UUID, p_ativo UUID, p_chave TEXT, p_motivo TEXT, p_operador_tipo TEXT, p_operador_nome TEXT, p_por UUID) RETURNS UUID
LANGUAGE plpgsql SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
DECLARE
    v_qual UUID;
BEGIN
    PERFORM pg_advisory_xact_lock(hashtext('permuta_qualificacao:' || p_ativo::text));
    PERFORM 1 FROM social_wiring.permuta_ativos WHERE id = p_ativo AND org_id = p_org;
    IF NOT FOUND THEN RAISE EXCEPTION 'ativo_nao_encontrado'; END IF;
    SELECT id INTO v_qual FROM social_wiring.permuta_qualificacoes WHERE ativo_id = p_ativo AND status = 'aberta';
    IF NOT FOUND THEN
        INSERT INTO social_wiring.permuta_qualificacoes (org_id, ativo_id, operador_tipo, operador_nome, created_por)
            VALUES (p_org, p_ativo, p_operador_tipo, p_operador_nome, p_por) RETURNING id INTO v_qual;
        INSERT INTO social_wiring.permuta_qualificacao_eventos (org_id, qualificacao_id, ativo_id, evento, operador_tipo, operador_nome, quem)
            VALUES (p_org, v_qual, p_ativo, 'qualificacao_iniciada', p_operador_tipo, p_operador_nome, p_por);
    END IF;
    PERFORM social_wiring.permuta_qualificacao_concluir(p_org, v_qual, 'nao_contatar', p_chave, p_motivo, p_por);
    RETURN v_qual;
END
$fn$;

DO $$
DECLARE
    f TEXT;
BEGIN
    FOREACH f IN ARRAY ARRAY[
        'permuta_qualificacao_iniciar(uuid,uuid,text,text,uuid)',
        'permuta_qualificacao_tentativa(uuid,uuid,integer,text,timestamptz,uuid)',
        'permuta_qualificacao_resposta(uuid,uuid,text,jsonb,uuid)',
        'permuta_qualificacao_concluir(uuid,uuid,text,text,text,uuid)',
        'permuta_qualificacao_nao_contatar(uuid,uuid,text,text,text,text,uuid)']
    LOOP
        EXECUTE format('REVOKE ALL ON FUNCTION social_wiring.%s FROM PUBLIC, anon', f);
        EXECUTE format('GRANT EXECUTE ON FUNCTION social_wiring.%s TO authenticated, service_role', f);
    END LOOP;
END
$$;
