-- ============================================================================
-- 100_bia_v0_schema.sql -- Bia v0 (S6): the agents-side system of record.
--
-- Contract: projects/bia-v0/CONTRACT.md (conversations, deferred approval, proposals, notices, per-agent cost cap,
-- retention, switch). Companion of 099_agent_inbox.sql (the rendered `ain_*` organ).
-- NOT applied to any database by this slice -- the tech-lead applies it, after the owner's words.
--
-- P-02 DECISION -- conversations live in `agents.conversations` (no second table):
--   * messages / approvals / feedback / the runtime all reference conversations(id); a parallel table would fork
--     the whole turn path for no isolation gain, because the isolation is the same either way (service-role only +
--     a user predicate in every access path), and 036 already revokes every browser role on conversations/messages/
--     approvals and its closing guard RAISES on any regression.
--   * DB-level per-user isolation is ADDED, not assumed: a `privada_ao_dono` conversation MUST carry a human owner
--     (CHECK), the owner can never change (trigger), a message of such a conversation MUST carry the same
--     `usuario_dono` (composite FK + trigger), and the ONLY sanctioned read paths are the `bia_*` functions below,
--     every one of which takes the user id and puts it in the predicate.
--
-- EOA: every state change writes an immutable, intent-named event IN THE SAME TRANSACTION (triggers for the state
-- tables, the writing function for notices); every event table refuses UPDATE and refuses DELETE except under the
-- erasure GUC `agents.erasing_bia` (the LGPD erase path `bia_apagar_conversa`).
-- Access tier: every new table `tier:org`, service-role only, nothing granted to anon / authenticated, never exposed
-- to PostgREST (036 + the closing guard below).
--
-- Backward compatible with the previous image (N-1): additive columns with defaults, no rename, no drop; N-1 never
-- reads the new tables; legacy blocking approvals keep `modo='bloqueante'`. Deferred cards use instance_id='diferida'.
-- Forward-only + idempotent (applies twice on the replay).
-- ============================================================================

SET search_path = agents, public;

SET LOCAL lock_timeout = '5s';

-- ── 0. append-only guards: one rendered guard per event/ledger table (guc_carveout_guard_sql; the erase path sets agents.erasing_bia) ──

-- ── 1. conversations ───────────────────────────────────────────────────────

ALTER TABLE agents.conversations
    ADD COLUMN IF NOT EXISTS contexto_origem JSONB NULL,
    ADD COLUMN IF NOT EXISTS produto_origem  TEXT NULL,
    ADD COLUMN IF NOT EXISTS titulo_origem   TEXT NULL,
    ADD COLUMN IF NOT EXISTS privada_ao_dono BOOLEAN NOT NULL DEFAULT false;

DO $c$ BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'conversations_titulo_origem_check') THEN
        ALTER TABLE agents.conversations ADD CONSTRAINT conversations_titulo_origem_check
            CHECK (titulo_origem IS NULL OR titulo_origem IN ('sugerido', 'usuario')) NOT VALID;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'conversations_contexto_origem_check') THEN
        ALTER TABLE agents.conversations ADD CONSTRAINT conversations_contexto_origem_check
            CHECK (contexto_origem IS NULL OR (
                jsonb_typeof(contexto_origem) = 'object'
                AND jsonb_typeof(contexto_origem -> 'tipo') = 'string'
                AND char_length(COALESCE(contexto_origem ->> 'rotulo', '')) <= 200
            )) NOT VALID;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'conversations_privada_dono_check') THEN
        ALTER TABLE agents.conversations ADD CONSTRAINT conversations_privada_dono_check
            CHECK (NOT privada_ao_dono OR (
                owner_user_id IS NOT NULL AND tipo = 'chat'
                AND (titulo IS NULL OR char_length(titulo) BETWEEN 1 AND 120)
            )) NOT VALID;
    END IF;
END $c$;
ALTER TABLE agents.conversations VALIDATE CONSTRAINT conversations_titulo_origem_check;
ALTER TABLE agents.conversations VALIDATE CONSTRAINT conversations_contexto_origem_check;
ALTER TABLE agents.conversations VALIDATE CONSTRAINT conversations_privada_dono_check;

-- Target of the composite FKs that bind a message / rating / event to the conversation's owner.
CREATE UNIQUE INDEX IF NOT EXISTS uq_agents_conversations_id_owner
    ON agents.conversations (id, owner_user_id);
CREATE INDEX IF NOT EXISTS idx_agents_conversations_privada_dono
    ON agents.conversations (org_id, owner_user_id, status, updated_at DESC) WHERE privada_ao_dono;

-- The owner of a private conversation never changes; a conversation never becomes private later.
CREATE OR REPLACE FUNCTION agents.bia_guard_conversa_dono() RETURNS trigger LANGUAGE plpgsql
SET search_path = agents, public AS $$
BEGIN
    IF OLD.privada_ao_dono AND (
        NEW.privada_ao_dono IS DISTINCT FROM OLD.privada_ao_dono
        OR NEW.owner_user_id IS DISTINCT FROM OLD.owner_user_id
        OR NEW.org_id IS DISTINCT FROM OLD.org_id
    ) THEN
        RAISE EXCEPTION 'a private conversation keeps its owner and its org' USING ERRCODE = 'integrity_constraint_violation';
    END IF;
    IF NOT OLD.privada_ao_dono AND NEW.privada_ao_dono THEN
        RAISE EXCEPTION 'an existing conversation cannot become private' USING ERRCODE = 'integrity_constraint_violation';
    END IF;
    RETURN NEW;
END;
$$;
REVOKE ALL ON FUNCTION agents.bia_guard_conversa_dono() FROM PUBLIC, anon, authenticated;
DROP TRIGGER IF EXISTS bia_guard_conversa_dono ON agents.conversations;
CREATE TRIGGER bia_guard_conversa_dono
    BEFORE UPDATE ON agents.conversations
    FOR EACH ROW EXECUTE FUNCTION agents.bia_guard_conversa_dono();

-- conversa_eventos -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS agents.conversa_eventos (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    seq         BIGINT GENERATED ALWAYS AS IDENTITY,
    org_id      UUID NOT NULL,
    conversa_id UUID NOT NULL REFERENCES agents.conversations(id) ON DELETE CASCADE,
    usuario_id  UUID NOT NULL,
    tipo        TEXT NOT NULL CHECK (tipo IN (
                    'criada', 'titulo_sugerido', 'renomeada', 'arquivada', 'desarquivada',
                    'contexto_anexado', 'contexto_solto', 'contexto_trocado', 'contexto_recusado')),
    dados       JSONB NOT NULL DEFAULT '{}'::jsonb,
    ocorreu_em  TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (conversa_id, usuario_id) REFERENCES agents.conversations (id, owner_user_id)
);
COMMENT ON TABLE agents.conversa_eventos IS 'tier:org';
REVOKE ALL ON agents.conversa_eventos FROM PUBLIC, anon, authenticated;
CREATE INDEX IF NOT EXISTS idx_conversa_eventos_conversa ON agents.conversa_eventos (conversa_id, seq);
CREATE INDEX IF NOT EXISTS idx_conversa_eventos_org_tipo ON agents.conversa_eventos (org_id, tipo, ocorreu_em DESC);
-- guc-carveout-guard: rendered by noctusai_lib.domain.sql_templates.guc_carveout_guard_sql
CREATE OR REPLACE FUNCTION agents.guard_conversa_eventos_append_only()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = agents, public
AS $$
BEGIN
    IF TG_OP = 'DELETE' AND current_setting('agents.erasing_bia', true) = 'on' THEN
        RETURN OLD;
    END IF;
    RAISE EXCEPTION 'conversa_eventos is append-only' USING ERRCODE = 'P0001';
END;
$$;

REVOKE ALL ON FUNCTION agents.guard_conversa_eventos_append_only() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION agents.guard_conversa_eventos_append_only() TO service_role;

DROP TRIGGER IF EXISTS guard_conversa_eventos_append_only ON agents.conversa_eventos;
CREATE TRIGGER guard_conversa_eventos_append_only
    BEFORE UPDATE OR DELETE ON agents.conversa_eventos
    FOR EACH ROW EXECUTE FUNCTION agents.guard_conversa_eventos_append_only();

-- One event per lifecycle change of a private conversation, same transaction.
CREATE OR REPLACE FUNCTION agents.bia_conversa_registrar_evento() RETURNS trigger LANGUAGE plpgsql
SET search_path = agents, public AS $$
BEGIN
    IF NOT NEW.privada_ao_dono THEN
        RETURN NEW;
    END IF;
    IF TG_OP = 'INSERT' THEN
        INSERT INTO agents.conversa_eventos (org_id, conversa_id, usuario_id, tipo, dados)
        VALUES (NEW.org_id, NEW.id, NEW.owner_user_id, 'criada',
                jsonb_strip_nulls(jsonb_build_object('titulo_origem', NEW.titulo_origem, 'origem_tipo', NEW.contexto_origem ->> 'tipo')));
        RETURN NEW;
    END IF;
    IF NEW.status IS DISTINCT FROM OLD.status THEN
        INSERT INTO agents.conversa_eventos (org_id, conversa_id, usuario_id, tipo)
        VALUES (NEW.org_id, NEW.id, NEW.owner_user_id, CASE NEW.status WHEN 'arquivada' THEN 'arquivada' ELSE 'desarquivada' END);
    END IF;
    IF NEW.titulo IS DISTINCT FROM OLD.titulo THEN
        INSERT INTO agents.conversa_eventos (org_id, conversa_id, usuario_id, tipo)
        VALUES (NEW.org_id, NEW.id, NEW.owner_user_id,
                CASE WHEN NEW.titulo_origem = 'usuario' THEN 'renomeada' ELSE 'titulo_sugerido' END);
    END IF;
    RETURN NEW;
END;
$$;
REVOKE ALL ON FUNCTION agents.bia_conversa_registrar_evento() FROM PUBLIC, anon, authenticated;
DROP TRIGGER IF EXISTS bia_conversa_registrar_evento ON agents.conversations;
CREATE TRIGGER bia_conversa_registrar_evento
    AFTER INSERT OR UPDATE ON agents.conversations
    FOR EACH ROW EXECUTE FUNCTION agents.bia_conversa_registrar_evento();

-- ── 2. messages ────────────────────────────────────────────────────────────

ALTER TABLE agents.messages
    ADD COLUMN IF NOT EXISTS contexto_tela        JSONB NULL,
    ADD COLUMN IF NOT EXISTS desfecho             TEXT NULL,
    ADD COLUMN IF NOT EXISTS mensagem_cliente_id  UUID NULL,
    ADD COLUMN IF NOT EXISTS usuario_dono         UUID NULL;

DO $c$ BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'messages_desfecho_check') THEN
        ALTER TABLE agents.messages ADD CONSTRAINT messages_desfecho_check
            CHECK (desfecho IS NULL OR (role = 'assistant' AND desfecho IN (
                'respondida', 'pediu_esclarecimento', 'sem_resposta', 'recusada_contexto', 'recusada_permissao'))) NOT VALID;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'messages_contexto_tela_check') THEN
        ALTER TABLE agents.messages ADD CONSTRAINT messages_contexto_tela_check
            CHECK (contexto_tela IS NULL OR (
                role = 'user' AND jsonb_typeof(contexto_tela) = 'object'
                AND jsonb_typeof(contexto_tela -> 'tipo') = 'string')) NOT VALID;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'messages_usuario_dono_fk') THEN
        ALTER TABLE agents.messages ADD CONSTRAINT messages_usuario_dono_fk
            FOREIGN KEY (conversation_id, usuario_dono) REFERENCES agents.conversations (id, owner_user_id) NOT VALID;
    END IF;
END $c$;
ALTER TABLE agents.messages VALIDATE CONSTRAINT messages_desfecho_check;
ALTER TABLE agents.messages VALIDATE CONSTRAINT messages_contexto_tela_check;
ALTER TABLE agents.messages VALIDATE CONSTRAINT messages_usuario_dono_fk;

-- The browser's own message id: a second send with the same id is a duplicate.
CREATE UNIQUE INDEX IF NOT EXISTS uq_agents_messages_cliente_id
    ON agents.messages (conversation_id, mensagem_cliente_id) WHERE mensagem_cliente_id IS NOT NULL;

-- A message of a private conversation MUST say whose it is (the FK only checks a value that is present).
CREATE OR REPLACE FUNCTION agents.bia_guard_mensagem_dono() RETURNS trigger LANGUAGE plpgsql
SET search_path = agents, public AS $$
DECLARE
    v_dono UUID;
BEGIN
    SELECT owner_user_id INTO v_dono FROM agents.conversations WHERE id = NEW.conversation_id AND privada_ao_dono;
    IF FOUND AND NEW.usuario_dono IS DISTINCT FROM v_dono THEN
        RAISE EXCEPTION 'a message of a private conversation carries its owner (usuario_dono)'
            USING ERRCODE = 'integrity_constraint_violation';
    END IF;
    RETURN NEW;
END;
$$;
REVOKE ALL ON FUNCTION agents.bia_guard_mensagem_dono() FROM PUBLIC, anon, authenticated;
DROP TRIGGER IF EXISTS bia_guard_mensagem_dono ON agents.messages;
CREATE TRIGGER bia_guard_mensagem_dono
    BEFORE INSERT ON agents.messages
    FOR EACH ROW EXECUTE FUNCTION agents.bia_guard_mensagem_dono();

-- ── 3. feedback (extended) + conversa_avaliacoes ───────────────────────────

DO $c$
DECLARE
    r RECORD;
BEGIN
    IF to_regclass('agents.agent_message_feedback') IS NULL THEN
        RETURN;
    END IF;
    FOR r IN SELECT conname FROM pg_constraint
              WHERE conrelid = 'agents.agent_message_feedback'::regclass AND contype = 'c'
                AND pg_get_constraintdef(oid) LIKE '%origem%' AND conname <> 'agent_message_feedback_origem_v2'
    LOOP
        EXECUTE format('ALTER TABLE agents.agent_message_feedback DROP CONSTRAINT %I', r.conname);
    END LOOP;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'agent_message_feedback_origem_v2') THEN
        ALTER TABLE agents.agent_message_feedback ADD CONSTRAINT agent_message_feedback_origem_v2
            CHECK (origem IN ('sw', 'studio', 'assistant') AND (origem <> 'assistant' OR user_id IS NOT NULL));
    END IF;
END $c$;
-- agent_message_feedback also holds the feedback of Julia's lead threads, so its carve-out is the message-erasure flag
-- `agents.erasing_mensagens`, raised by EVERY function that deletes messages (bia_apagar_conversa, apagar_lead,
-- delete_channel_conversation, purge_channel_conversations — the latter three re-declared in section 6).
-- guc-carveout-guard: rendered by noctusai_lib.domain.sql_templates.guc_carveout_guard_sql
CREATE OR REPLACE FUNCTION agents.guard_agent_message_feedback_append_only()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = agents, public
AS $$
BEGIN
    IF TG_OP = 'DELETE' AND current_setting('agents.erasing_mensagens', true) = 'on' THEN
        RETURN OLD;
    END IF;
    RAISE EXCEPTION 'agent_message_feedback is append-only' USING ERRCODE = 'P0001';
END;
$$;

REVOKE ALL ON FUNCTION agents.guard_agent_message_feedback_append_only() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION agents.guard_agent_message_feedback_append_only() TO service_role;

DROP TRIGGER IF EXISTS guard_agent_message_feedback_append_only ON agents.agent_message_feedback;
CREATE TRIGGER guard_agent_message_feedback_append_only
    BEFORE UPDATE OR DELETE ON agents.agent_message_feedback
    FOR EACH ROW EXECUTE FUNCTION agents.guard_agent_message_feedback_append_only();

CREATE TABLE IF NOT EXISTS agents.conversa_avaliacoes (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id      UUID NOT NULL,
    conversa_id UUID NOT NULL REFERENCES agents.conversations(id) ON DELETE CASCADE,
    usuario_id  UUID NOT NULL,
    nota        SMALLINT NOT NULL CHECK (nota BETWEEN 1 AND 5),
    comentario  TEXT NULL CHECK (comentario IS NULL OR char_length(comentario) <= 1000),
    motivo      TEXT NOT NULL CHECK (motivo IN ('inatividade', 'concluido')),
    criada_em   TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (conversa_id, usuario_id) REFERENCES agents.conversations (id, owner_user_id)
);
COMMENT ON TABLE agents.conversa_avaliacoes IS 'tier:org';
REVOKE ALL ON agents.conversa_avaliacoes FROM PUBLIC, anon, authenticated;
CREATE INDEX IF NOT EXISTS idx_conversa_avaliacoes_conversa ON agents.conversa_avaliacoes (conversa_id, criada_em DESC);
-- guc-carveout-guard: rendered by noctusai_lib.domain.sql_templates.guc_carveout_guard_sql
CREATE OR REPLACE FUNCTION agents.guard_conversa_avaliacoes_append_only()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = agents, public
AS $$
BEGIN
    IF TG_OP = 'DELETE' AND current_setting('agents.erasing_bia', true) = 'on' THEN
        RETURN OLD;
    END IF;
    RAISE EXCEPTION 'conversa_avaliacoes is append-only' USING ERRCODE = 'P0001';
END;
$$;

REVOKE ALL ON FUNCTION agents.guard_conversa_avaliacoes_append_only() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION agents.guard_conversa_avaliacoes_append_only() TO service_role;

DROP TRIGGER IF EXISTS guard_conversa_avaliacoes_append_only ON agents.conversa_avaliacoes;
CREATE TRIGGER guard_conversa_avaliacoes_append_only
    BEFORE UPDATE OR DELETE ON agents.conversa_avaliacoes
    FOR EACH ROW EXECUTE FUNCTION agents.guard_conversa_avaliacoes_append_only();

-- ── 4. approvals: deferred (confirm-card) mode ─────────────────────────────

ALTER TABLE agents.approvals
    ADD COLUMN IF NOT EXISTS modo             TEXT NOT NULL DEFAULT 'bloqueante',
    ADD COLUMN IF NOT EXISTS acao             TEXT NULL,
    ADD COLUMN IF NOT EXISTS usuario_id       UUID NULL,
    ADD COLUMN IF NOT EXISTS payload_sha256   TEXT NULL,
    ADD COLUMN IF NOT EXISTS expira_em        TIMESTAMPTZ NULL,
    ADD COLUMN IF NOT EXISTS estado           TEXT NULL,
    ADD COLUMN IF NOT EXISTS resultado_codigo TEXT NULL;

DO $c$ BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'approvals_diferida_check') THEN
        ALTER TABLE agents.approvals ADD CONSTRAINT approvals_diferida_check CHECK (
            modo IN ('bloqueante', 'diferida')
            AND (modo = 'bloqueante' AND acao IS NULL AND usuario_id IS NULL AND payload_sha256 IS NULL
                                     AND expira_em IS NULL AND estado IS NULL AND resultado_codigo IS NULL
                 OR modo = 'diferida'
                    AND acao IN ('nota', 'lembrete')
                    AND usuario_id IS NOT NULL AND requested_by = usuario_id
                    AND payload_sha256 ~ '^[0-9a-f]{64}$'
                    AND estado IN ('pendente', 'aprovada', 'gravada', 'falhou', 'recusada', 'expirada')
                    -- 15 minutes of server clock, never longer (the card dies by itself)
                    AND expira_em IS NOT NULL AND expira_em > created_at AND expira_em <= created_at + INTERVAL '15 minutes'
                    AND (resultado_codigo IS NULL OR char_length(resultado_codigo) <= 80))
        ) NOT VALID;
    END IF;
END $c$;
ALTER TABLE agents.approvals VALIDATE CONSTRAINT approvals_diferida_check;

-- one live card per identical request (a double "propor" cannot stack two cards)
CREATE UNIQUE INDEX IF NOT EXISTS uq_agents_approvals_diferida_pendente
    ON agents.approvals (conversation_id, payload_sha256) WHERE modo = 'diferida' AND estado = 'pendente';
CREATE INDEX IF NOT EXISTS idx_agents_approvals_diferida_expira
    ON agents.approvals (expira_em) WHERE modo = 'diferida' AND estado = 'pendente';
CREATE INDEX IF NOT EXISTS idx_agents_approvals_diferida_usuario
    ON agents.approvals (org_id, usuario_id, estado) WHERE modo = 'diferida';

-- approval_eventos -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS agents.approval_eventos (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    seq          BIGINT GENERATED ALWAYS AS IDENTITY,
    org_id       UUID NOT NULL,
    aprovacao_id UUID NOT NULL REFERENCES agents.approvals(id) ON DELETE CASCADE,
    usuario_id   UUID NOT NULL,
    tipo         TEXT NOT NULL CHECK (tipo IN (
                     'proposta', 'confirmada', 'recusada', 'expirada', 'executada', 'falhou', 'confirmacao_integridade')),
    dados        JSONB NOT NULL DEFAULT '{}'::jsonb,
    ocorreu_em   TIMESTAMPTZ NOT NULL DEFAULT now()
);
COMMENT ON TABLE agents.approval_eventos IS 'tier:org';
REVOKE ALL ON agents.approval_eventos FROM PUBLIC, anon, authenticated;
CREATE INDEX IF NOT EXISTS idx_approval_eventos_aprovacao ON agents.approval_eventos (aprovacao_id, seq);
CREATE INDEX IF NOT EXISTS idx_approval_eventos_org_tipo ON agents.approval_eventos (org_id, tipo, ocorreu_em DESC);
-- guc-carveout-guard: rendered by noctusai_lib.domain.sql_templates.guc_carveout_guard_sql
CREATE OR REPLACE FUNCTION agents.guard_approval_eventos_append_only()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = agents, public
AS $$
BEGIN
    IF TG_OP = 'DELETE' AND current_setting('agents.erasing_bia', true) = 'on' THEN
        RETURN OLD;
    END IF;
    RAISE EXCEPTION 'approval_eventos is append-only' USING ERRCODE = 'P0001';
END;
$$;

REVOKE ALL ON FUNCTION agents.guard_approval_eventos_append_only() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION agents.guard_approval_eventos_append_only() TO service_role;

DROP TRIGGER IF EXISTS guard_approval_eventos_append_only ON agents.approval_eventos;
CREATE TRIGGER guard_approval_eventos_append_only
    BEFORE UPDATE OR DELETE ON agents.approval_eventos
    FOR EACH ROW EXECUTE FUNCTION agents.guard_approval_eventos_append_only();

-- State machine + frozen content + the legacy `decision` mirror + one event per transition (same transaction).
CREATE OR REPLACE FUNCTION agents.bia_aprovacao_ciclo() RETURNS trigger LANGUAGE plpgsql
SET search_path = agents, public AS $$
DECLARE
    v_tipo TEXT;
    v_dados JSONB := '{}'::jsonb;
BEGIN
    IF NEW.modo <> 'diferida' THEN
        RETURN NEW;
    END IF;
    NEW.decision := CASE NEW.estado
        WHEN 'pendente' THEN 'pendente' WHEN 'recusada' THEN 'negada' WHEN 'expirada' THEN 'expirada' ELSE 'aprovada' END;
    IF TG_OP = 'INSERT' THEN
        IF NEW.estado <> 'pendente' THEN
            RAISE EXCEPTION 'a deferred approval is born pendente' USING ERRCODE = 'integrity_constraint_violation';
        END IF;
        RETURN NEW;  -- the 'proposta' event is written AFTER insert (the FK needs the row)
    END IF;
    IF NEW.modo IS DISTINCT FROM OLD.modo OR NEW.org_id IS DISTINCT FROM OLD.org_id
       OR NEW.usuario_id IS DISTINCT FROM OLD.usuario_id OR NEW.conversation_id IS DISTINCT FROM OLD.conversation_id
       OR NEW.acao IS DISTINCT FROM OLD.acao OR NEW.tool_input IS DISTINCT FROM OLD.tool_input
       OR NEW.payload_sha256 IS DISTINCT FROM OLD.payload_sha256 OR NEW.expira_em IS DISTINCT FROM OLD.expira_em
       OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
        RAISE EXCEPTION 'a deferred approval is frozen: user, conversation, content, hash and expiry never change'
            USING ERRCODE = 'integrity_constraint_violation';
    END IF;
    IF NEW.estado IS NOT DISTINCT FROM OLD.estado THEN
        RETURN NEW;
    END IF;
    IF NOT ((OLD.estado = 'pendente' AND NEW.estado IN ('aprovada', 'recusada', 'expirada'))
         OR (OLD.estado = 'aprovada' AND NEW.estado IN ('gravada', 'falhou'))
         OR (OLD.estado = 'falhou'   AND NEW.estado IN ('gravada', 'falhou'))) THEN
        RAISE EXCEPTION 'approval transition % -> % is not allowed', OLD.estado, NEW.estado
            USING ERRCODE = 'integrity_constraint_violation';
    END IF;
    IF NEW.estado = 'aprovada' AND (NEW.consumed_at IS NULL OR NEW.decided_by IS DISTINCT FROM NEW.usuario_id) THEN
        RAISE EXCEPTION 'approving consumes the card for its own user' USING ERRCODE = 'integrity_constraint_violation';
    END IF;
    v_tipo := CASE NEW.estado
        WHEN 'aprovada' THEN 'confirmada' WHEN 'recusada' THEN 'recusada' WHEN 'expirada' THEN 'expirada'
        WHEN 'gravada' THEN 'executada' WHEN 'falhou' THEN 'falhou' END;
    IF NEW.resultado_codigo IS NOT NULL THEN
        v_dados := jsonb_build_object('codigo', NEW.resultado_codigo);
    END IF;
    INSERT INTO agents.approval_eventos (org_id, aprovacao_id, usuario_id, tipo, dados)
    VALUES (NEW.org_id, NEW.id, NEW.usuario_id, v_tipo, v_dados);
    RETURN NEW;
END;
$$;
REVOKE ALL ON FUNCTION agents.bia_aprovacao_ciclo() FROM PUBLIC, anon, authenticated;
DROP TRIGGER IF EXISTS bia_aprovacao_ciclo ON agents.approvals;
CREATE TRIGGER bia_aprovacao_ciclo
    BEFORE INSERT OR UPDATE ON agents.approvals
    FOR EACH ROW EXECUTE FUNCTION agents.bia_aprovacao_ciclo();

CREATE OR REPLACE FUNCTION agents.bia_aprovacao_proposta_evento() RETURNS trigger LANGUAGE plpgsql
SET search_path = agents, public AS $$
BEGIN
    IF NEW.modo = 'diferida' THEN
        INSERT INTO agents.approval_eventos (org_id, aprovacao_id, usuario_id, tipo, dados)
        VALUES (NEW.org_id, NEW.id, NEW.usuario_id, 'proposta', jsonb_build_object('acao', NEW.acao));
    END IF;
    RETURN NEW;
END;
$$;
REVOKE ALL ON FUNCTION agents.bia_aprovacao_proposta_evento() FROM PUBLIC, anon, authenticated;
DROP TRIGGER IF EXISTS bia_aprovacao_proposta_evento ON agents.approvals;
CREATE TRIGGER bia_aprovacao_proposta_evento
    AFTER INSERT ON agents.approvals
    FOR EACH ROW EXECUTE FUNCTION agents.bia_aprovacao_proposta_evento();

-- 4a. propose: the card is born here, from server-side values only.
CREATE OR REPLACE FUNCTION agents.bia_aprovacao_propor(
    p_org_id UUID, p_usuario_id UUID, p_conversa_id UUID, p_acao TEXT,
    p_tool_input JSONB, p_payload_sha256 TEXT, p_resumo TEXT
) RETURNS agents.approvals
LANGUAGE plpgsql
SET search_path = agents, public AS $$
DECLARE
    v_row agents.approvals;
BEGIN
    PERFORM 1 FROM agents.conversations
     WHERE id = p_conversa_id AND org_id = p_org_id AND owner_user_id = p_usuario_id AND privada_ao_dono AND status = 'ativa';
    IF NOT FOUND THEN
        RAISE EXCEPTION 'conversation not found for this user' USING ERRCODE = 'no_data_found';
    END IF;
    INSERT INTO agents.approvals (
        org_id, conversation_id, tool_name, tool_input, classe, resumo, decision, requested_by, instance_id,
        modo, acao, usuario_id, payload_sha256, expira_em, estado)
    VALUES (
        p_org_id, p_conversa_id, 'propor_' || p_acao, p_tool_input, 'escrita', left(p_resumo, 500), 'pendente',
        p_usuario_id, 'diferida', 'diferida', p_acao, p_usuario_id, p_payload_sha256,
        now() + INTERVAL '15 minutes', 'pendente')
    RETURNING * INTO v_row;
    RETURN v_row;
END;
$$;

-- 4b. consume: ONE conditional UPDATE decides. Zero rows = nothing consumed; the reason is told ONLY to the row's own user.
CREATE OR REPLACE FUNCTION agents.bia_aprovacao_consumir(
    p_org_id UUID, p_id UUID, p_usuario_id UUID, p_payload_sha256 TEXT, p_conversa_id UUID DEFAULT NULL
) RETURNS JSONB
LANGUAGE plpgsql
SET search_path = agents, public AS $$
DECLARE
    v_acao TEXT; v_input JSONB; v_conversa UUID; v_hash TEXT;
    v_row agents.approvals;
BEGIN
    UPDATE agents.approvals
       SET estado = 'aprovada', decided_by = p_usuario_id, decided_at = now(), consumed_at = now()
     WHERE id = p_id AND org_id = p_org_id AND usuario_id = p_usuario_id AND modo = 'diferida'
       AND estado = 'pendente' AND consumed_at IS NULL
       AND now() < expira_em AND payload_sha256 = p_payload_sha256
       AND (p_conversa_id IS NULL OR conversation_id = p_conversa_id)
    RETURNING acao, tool_input, conversation_id, payload_sha256 INTO v_acao, v_input, v_conversa, v_hash;
    IF FOUND THEN
        RETURN jsonb_build_object('ok', true, 'confirmacao_id', p_id, 'acao', v_acao, 'tool_input', v_input,
                                  'conversa_id', v_conversa, 'payload_sha256', v_hash);
    END IF;
    SELECT * INTO v_row FROM agents.approvals
     WHERE id = p_id AND org_id = p_org_id AND usuario_id = p_usuario_id AND modo = 'diferida';
    IF NOT FOUND THEN
        RETURN jsonb_build_object('ok', false, 'motivo', 'nao_encontrada');
    END IF;
    IF p_conversa_id IS NOT NULL AND v_row.conversation_id <> p_conversa_id THEN
        RETURN jsonb_build_object('ok', false, 'motivo', 'nao_encontrada');
    END IF;
    IF v_row.estado = 'pendente' AND now() >= v_row.expira_em THEN
        UPDATE agents.approvals SET estado = 'expirada', resultado_codigo = 'prazo' WHERE id = p_id AND estado = 'pendente';
        RETURN jsonb_build_object('ok', false, 'motivo', 'expirada');
    END IF;
    IF v_row.estado = 'expirada' THEN
        RETURN jsonb_build_object('ok', false, 'motivo', 'expirada');
    END IF;
    IF v_row.estado <> 'pendente' THEN
        RETURN jsonb_build_object('ok', false, 'motivo', 'ja_decidida');
    END IF;
    INSERT INTO agents.approval_eventos (org_id, aprovacao_id, usuario_id, tipo, dados)
    VALUES (p_org_id, p_id, p_usuario_id, 'confirmacao_integridade', jsonb_build_object('motivo', 'hash_divergente'));
    RETURN jsonb_build_object('ok', false, 'motivo', 'hash_divergente');
END;
$$;

-- 4c. refuse
CREATE OR REPLACE FUNCTION agents.bia_aprovacao_recusar(p_org_id UUID, p_id UUID, p_usuario_id UUID) RETURNS BOOLEAN
LANGUAGE plpgsql
SET search_path = agents, public AS $$
BEGIN
    UPDATE agents.approvals
       SET estado = 'recusada', decided_by = p_usuario_id, decided_at = now()
     WHERE id = p_id AND org_id = p_org_id AND usuario_id = p_usuario_id AND modo = 'diferida'
       AND estado = 'pendente' AND now() < expira_em;
    RETURN FOUND;
END;
$$;

-- 4d. the BFF's report after the write: aprovada|falhou -> gravada|falhou
CREATE OR REPLACE FUNCTION agents.bia_aprovacao_resultado(
    p_org_id UUID, p_id UUID, p_usuario_id UUID, p_estado TEXT, p_codigo TEXT DEFAULT NULL
) RETURNS BOOLEAN
LANGUAGE plpgsql
SET search_path = agents, public AS $$
BEGIN
    IF p_estado NOT IN ('gravada', 'falhou') THEN
        RAISE EXCEPTION 'result must be gravada or falhou' USING ERRCODE = 'check_violation';
    END IF;
    UPDATE agents.approvals
       SET estado = p_estado, resultado_codigo = left(p_codigo, 80)
     WHERE id = p_id AND org_id = p_org_id AND usuario_id = p_usuario_id AND modo = 'diferida'
       AND estado IN ('aprovada', 'falhou');
    RETURN FOUND;
END;
$$;

-- 4e. re-run a failed write: only `falhou`, same user, <= 15 min after the consumption, same hash
CREATE OR REPLACE FUNCTION agents.bia_aprovacao_reexecutar(
    p_org_id UUID, p_id UUID, p_usuario_id UUID, p_payload_sha256 TEXT
) RETURNS JSONB
LANGUAGE plpgsql
SET search_path = agents, public AS $$
DECLARE
    v_row agents.approvals;
BEGIN
    SELECT * INTO v_row FROM agents.approvals
     WHERE id = p_id AND org_id = p_org_id AND usuario_id = p_usuario_id AND modo = 'diferida' FOR UPDATE;
    IF NOT FOUND THEN
        RETURN jsonb_build_object('ok', false, 'motivo', 'nao_encontrada');
    END IF;
    IF v_row.estado <> 'falhou' THEN
        RETURN jsonb_build_object('ok', false, 'motivo', 'ja_decidida');
    END IF;
    IF now() > v_row.consumed_at + INTERVAL '15 minutes' THEN
        RETURN jsonb_build_object('ok', false, 'motivo', 'expirada');
    END IF;
    IF v_row.payload_sha256 <> p_payload_sha256 THEN
        INSERT INTO agents.approval_eventos (org_id, aprovacao_id, usuario_id, tipo, dados)
        VALUES (p_org_id, p_id, p_usuario_id, 'confirmacao_integridade', jsonb_build_object('motivo', 'hash_divergente'));
        RETURN jsonb_build_object('ok', false, 'motivo', 'hash_divergente');
    END IF;
    INSERT INTO agents.approval_eventos (org_id, aprovacao_id, usuario_id, tipo, dados)
    VALUES (p_org_id, p_id, p_usuario_id, 'confirmada', jsonb_build_object('reexecucao', true));
    RETURN jsonb_build_object('ok', true, 'confirmacao_id', p_id, 'acao', v_row.acao, 'tool_input', v_row.tool_input,
                              'conversa_id', v_row.conversation_id, 'payload_sha256', v_row.payload_sha256);
END;
$$;

-- 4f. expiry: the clock (p_somente_vencidas) or an access change (user removed -> p_usuario_id; switch off -> NULL user)
CREATE OR REPLACE FUNCTION agents.bia_aprovacoes_expirar(
    p_org_id UUID, p_usuario_id UUID, p_motivo TEXT, p_somente_vencidas BOOLEAN DEFAULT false
) RETURNS INTEGER
LANGUAGE plpgsql
SET search_path = agents, public AS $$
DECLARE
    v_n INTEGER;
BEGIN
    UPDATE agents.approvals
       SET estado = 'expirada', resultado_codigo = left(p_motivo, 80)
     WHERE org_id = p_org_id AND modo = 'diferida' AND estado = 'pendente'
       AND (p_usuario_id IS NULL OR usuario_id = p_usuario_id)
       AND (NOT p_somente_vencidas OR now() >= expira_em);
    GET DIAGNOSTICS v_n = ROW_COUNT;
    RETURN v_n;
END;
$$;

-- ── 5. the only sanctioned read / erase paths for a user's conversations ───

CREATE OR REPLACE FUNCTION agents.bia_conversas_listar(
    p_org_id UUID, p_usuario_id UUID, p_arquivadas BOOLEAN DEFAULT false, p_limite INTEGER DEFAULT 30
) RETURNS SETOF agents.conversations
LANGUAGE sql STABLE
SET search_path = agents, public AS $$
    SELECT c.* FROM agents.conversations c
     WHERE c.org_id = p_org_id AND c.owner_user_id = p_usuario_id AND c.privada_ao_dono
       AND (c.status = 'arquivada') = p_arquivadas
     ORDER BY c.updated_at DESC
     LIMIT LEAST(GREATEST(p_limite, 1), 50);
$$;

CREATE OR REPLACE FUNCTION agents.bia_conversa_obter(p_org_id UUID, p_usuario_id UUID, p_conversa_id UUID)
RETURNS SETOF agents.conversations
LANGUAGE sql STABLE
SET search_path = agents, public AS $$
    SELECT c.* FROM agents.conversations c
     WHERE c.id = p_conversa_id AND c.org_id = p_org_id AND c.owner_user_id = p_usuario_id AND c.privada_ao_dono;
$$;

CREATE OR REPLACE FUNCTION agents.bia_mensagens_listar(
    p_org_id UUID, p_usuario_id UUID, p_conversa_id UUID, p_limite INTEGER DEFAULT 50
) RETURNS SETOF agents.messages
LANGUAGE sql STABLE
SET search_path = agents, public AS $$
    SELECT m.* FROM agents.messages m
      JOIN agents.conversations c ON c.id = m.conversation_id
     WHERE m.conversation_id = p_conversa_id AND c.org_id = p_org_id AND c.owner_user_id = p_usuario_id
       AND c.privada_ao_dono AND m.usuario_dono = p_usuario_id
     ORDER BY m.created_at DESC
     LIMIT LEAST(GREATEST(p_limite, 1), 100);
$$;

-- The owner's read-only view of people who left the organisation: the caller names the CURRENT enabled users.
CREATE OR REPLACE FUNCTION agents.bia_conversas_ex_usuarios(p_org_id UUID, p_habilitados UUID[], p_limite INTEGER DEFAULT 30)
RETURNS SETOF agents.conversations
LANGUAGE sql STABLE
SET search_path = agents, public AS $$
    SELECT c.* FROM agents.conversations c
     WHERE c.org_id = p_org_id AND c.privada_ao_dono AND NOT (c.owner_user_id = ANY (COALESCE(p_habilitados, ARRAY[]::uuid[])))
     ORDER BY c.updated_at DESC
     LIMIT LEAST(GREATEST(p_limite, 1), 50);
$$;

-- Find-by-data-subject (LGPD): every conversation that cites a record, by origin or by a message's screen.
CREATE OR REPLACE FUNCTION agents.bia_conversas_por_registro(p_org_id UUID, p_registro_id UUID)
RETURNS SETOF agents.conversations
LANGUAGE sql STABLE
SET search_path = agents, public AS $$
    SELECT c.* FROM agents.conversations c
     WHERE c.org_id = p_org_id AND c.privada_ao_dono
       AND (c.contexto_origem ->> 'id' = p_registro_id::text
            OR EXISTS (SELECT 1 FROM agents.messages m
                        WHERE m.conversation_id = c.id AND m.contexto_tela ->> 'id' = p_registro_id::text));
$$;

-- Erasure: the ONLY way a Bia conversation leaves.
CREATE OR REPLACE FUNCTION agents.bia_apagar_conversa(p_org_id UUID, p_conversa_id UUID) RETURNS BOOLEAN
LANGUAGE plpgsql
SET search_path = agents, public AS $$
BEGIN
    PERFORM 1 FROM agents.conversations WHERE id = p_conversa_id AND org_id = p_org_id AND privada_ao_dono;
    IF NOT FOUND THEN
        RETURN FALSE;
    END IF;
    PERFORM set_config('agents.erasing_bia', 'on', true);
    PERFORM set_config('agents.erasing_mensagens', 'on', true);
    DELETE FROM agents.approvals WHERE conversation_id = p_conversa_id;      -- approval_eventos go by cascade
    DELETE FROM agents.messages WHERE conversation_id = p_conversa_id;       -- feedback goes by cascade
    DELETE FROM agents.conversations WHERE id = p_conversa_id;               -- conversa_eventos / avaliacoes by cascade
    PERFORM set_config('agents.erasing_mensagens', 'off', true);
    PERFORM set_config('agents.erasing_bia', 'off', true);
    RETURN TRUE;
END;
$$;

-- ── 6. retention: a private (Bia) conversation is never purged by age ──────
-- Same function as 037 with ONE added predicate.

CREATE OR REPLACE FUNCTION agents.purge_channel_conversations(
    p_cutoff TIMESTAMPTZ
) RETURNS INTEGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = agents, public
AS $$
DECLARE
    v_ids UUID[];
    v_leads UUID[];
BEGIN
    SELECT COALESCE(array_agg(id), ARRAY[]::UUID[]),
           COALESCE(array_agg(lead_ref_id) FILTER (WHERE lead_ref_id IS NOT NULL), ARRAY[]::UUID[])
      INTO v_ids, v_leads
      FROM agents.conversations
     WHERE channel IS NOT NULL
       AND NOT privada_ao_dono
       AND COALESCE(last_message_at, created_at) < p_cutoff
       AND (turn_lock_until IS NULL OR turn_lock_until < now());
    IF array_length(v_ids, 1) IS NULL THEN
        RETURN 0;
    END IF;
    PERFORM set_config('agents.erasing_mensagens', 'on', true);      -- feedback goes by cascade
    DELETE FROM agents.messages WHERE conversation_id = ANY (v_ids);
    PERFORM set_config('agents.erasing_mensagens', 'off', true);
    DELETE FROM agents.approvals WHERE conversation_id = ANY (v_ids);
    DELETE FROM agents.channel_inbound WHERE conversation_id = ANY (v_ids);
    DELETE FROM agents.conversations WHERE id = ANY (v_ids);
    PERFORM set_config('agents.erasing_lead_qualificacao', 'on', true);
    DELETE FROM agents.lead_refs lr
     WHERE lr.id = ANY (v_leads)
       AND NOT EXISTS (SELECT 1 FROM agents.conversations c WHERE c.lead_ref_id = lr.id);
    PERFORM set_config('agents.erasing_lead_qualificacao', 'off', true);
    RETURN array_length(v_ids, 1);
END;
$$;

REVOKE ALL ON FUNCTION agents.purge_channel_conversations(TIMESTAMPTZ) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION agents.purge_channel_conversations(TIMESTAMPTZ) TO service_role;

-- The two lead-erasure functions (037) re-declared with ONE change each: the message delete raises the
-- message-erasure flag, so the cascade into the now append-only agent_message_feedback is allowed (LGPD erase).

CREATE OR REPLACE FUNCTION agents.apagar_lead(
    p_org_id UUID,
    p_produto TEXT,
    p_ref_externa TEXT
) RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = agents, public
AS $$
DECLARE
    v_lead UUID;
    v_threads UUID[];
    v_msgs INTEGER;
BEGIN
    SELECT id INTO v_lead FROM agents.lead_refs
     WHERE org_id = p_org_id AND produto = p_produto AND ref_externa = p_ref_externa
     FOR UPDATE;
    IF v_lead IS NULL THEN
        RETURN jsonb_build_object('encontrado', false);
    END IF;

    SELECT COALESCE(array_agg(id), ARRAY[]::UUID[]) INTO v_threads
      FROM agents.conversations
     WHERE lead_ref_id = v_lead AND org_id = p_org_id;

    PERFORM set_config('agents.erasing_lead_qualificacao', 'on', true);
    PERFORM set_config('agents.erasing_mensagens', 'on', true);      -- feedback goes by cascade
    DELETE FROM agents.messages
     WHERE org_id = p_org_id
       AND (conversation_id = ANY (v_threads) OR lead_ref_id = v_lead);
    GET DIAGNOSTICS v_msgs = ROW_COUNT;
    PERFORM set_config('agents.erasing_mensagens', 'off', true);
    DELETE FROM agents.approvals WHERE conversation_id = ANY (v_threads) AND org_id = p_org_id;
    DELETE FROM agents.channel_inbound WHERE conversation_id = ANY (v_threads) AND org_id = p_org_id;
    DELETE FROM agents.conversations WHERE id = ANY (v_threads) AND org_id = p_org_id;
    DELETE FROM agents.lead_refs WHERE id = v_lead AND org_id = p_org_id;
    PERFORM set_config('agents.erasing_lead_qualificacao', 'off', true);

    RETURN jsonb_build_object(
        'encontrado', true,
        'threads', COALESCE(array_length(v_threads, 1), 0),
        'mensagens', v_msgs
    );
END;
$$;

REVOKE ALL ON FUNCTION agents.apagar_lead(UUID, TEXT, TEXT) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION agents.apagar_lead(UUID, TEXT, TEXT) TO service_role;

CREATE OR REPLACE FUNCTION agents.delete_channel_conversation(
    p_org_id UUID,
    p_conversation_id UUID
) RETURNS BOOLEAN
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = agents, public
AS $$
DECLARE
    v_found UUID;
    v_lead UUID;
BEGIN
    SELECT id, lead_ref_id INTO v_found, v_lead FROM agents.conversations
     WHERE id = p_conversation_id AND org_id = p_org_id AND channel IS NOT NULL
     FOR UPDATE;
    IF v_found IS NULL THEN
        RETURN FALSE;
    END IF;
    PERFORM set_config('agents.erasing_mensagens', 'on', true);      -- feedback goes by cascade
    DELETE FROM agents.messages WHERE conversation_id = v_found AND org_id = p_org_id;
    PERFORM set_config('agents.erasing_mensagens', 'off', true);
    DELETE FROM agents.approvals WHERE conversation_id = v_found AND org_id = p_org_id;
    DELETE FROM agents.channel_inbound WHERE conversation_id = v_found AND org_id = p_org_id;
    DELETE FROM agents.conversations WHERE id = v_found AND org_id = p_org_id;
    IF v_lead IS NOT NULL THEN
        PERFORM set_config('agents.erasing_lead_qualificacao', 'on', true);
        DELETE FROM agents.lead_refs lr
         WHERE lr.id = v_lead AND lr.org_id = p_org_id
           AND NOT EXISTS (SELECT 1 FROM agents.conversations c WHERE c.lead_ref_id = lr.id);
        PERFORM set_config('agents.erasing_lead_qualificacao', 'off', true);
    END IF;
    RETURN TRUE;
END;
$$;

REVOKE ALL ON FUNCTION agents.delete_channel_conversation(UUID, UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION agents.delete_channel_conversation(UUID, UUID) TO service_role;

-- ── 7. proposals (owner only) ──────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS agents.bia_propostas (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id        UUID NOT NULL,
    origem        TEXT NOT NULL CHECK (origem IN ('resumo_diario', 'consolidacao_semanal', 'aviso_imediato')),
    observacao    TEXT NOT NULL CHECK (char_length(observacao) BETWEEN 1 AND 2000),
    numeros       JSONB NOT NULL CHECK (jsonb_typeof(numeros) = 'array' AND jsonb_array_length(numeros) >= 1),
    fontes        JSONB NOT NULL CHECK (jsonb_typeof(fontes) = 'array' AND jsonb_array_length(fontes) >= 1),
    sugestao      TEXT NOT NULL CHECK (char_length(sugestao) BETWEEN 1 AND 2000),
    impacto       TEXT NOT NULL CHECK (char_length(impacto) BETWEEN 1 AND 1000),
    se_recusar    TEXT NOT NULL CHECK (char_length(se_recusar) BETWEEN 1 AND 1000),
    chave_tema    TEXT NOT NULL CHECK (char_length(chave_tema) BETWEEN 1 AND 200),
    estado        TEXT NOT NULL DEFAULT 'gerada'
                    CHECK (estado IN ('gerada', 'apresentada', 'aprovada', 'recusada', 'expirada', 'tarefa_criada')),
    motivo_recusa TEXT NULL CHECK (motivo_recusa IS NULL OR char_length(motivo_recusa) BETWEEN 1 AND 500),
    tarefa_id     UUID NULL,
    decidida_por  UUID NULL,
    decidida_em   TIMESTAMPTZ NULL,
    criada_em     TIMESTAMPTZ NOT NULL DEFAULT now(),
    atualizada_em TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (estado <> 'recusada' OR (motivo_recusa IS NOT NULL AND decidida_por IS NOT NULL)),
    CHECK ((estado = 'tarefa_criada') = (tarefa_id IS NOT NULL))
);
COMMENT ON TABLE agents.bia_propostas IS 'tier:org';
REVOKE ALL ON agents.bia_propostas FROM PUBLIC, anon, authenticated;
-- the same theme never has two live proposals (a refusal frees it only as a NEW row, history stays)
CREATE UNIQUE INDEX IF NOT EXISTS uq_bia_propostas_tema_vivo
    ON agents.bia_propostas (org_id, chave_tema) WHERE estado IN ('gerada', 'apresentada', 'aprovada');
CREATE INDEX IF NOT EXISTS idx_bia_propostas_org_estado ON agents.bia_propostas (org_id, estado, criada_em DESC);
CREATE INDEX IF NOT EXISTS idx_bia_propostas_tema ON agents.bia_propostas (org_id, chave_tema, criada_em DESC);

CREATE TABLE IF NOT EXISTS agents.bia_proposta_eventos (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    seq         BIGINT GENERATED ALWAYS AS IDENTITY,
    org_id      UUID NOT NULL,
    proposta_id UUID NOT NULL REFERENCES agents.bia_propostas(id) ON DELETE RESTRICT,
    tipo        TEXT NOT NULL CHECK (tipo IN ('gerada', 'apresentada', 'aprovada', 'recusada', 'expirada', 'tarefa_criada')),
    dados       JSONB NOT NULL DEFAULT '{}'::jsonb,
    ator_id     UUID NULL,
    ocorreu_em  TIMESTAMPTZ NOT NULL DEFAULT now()
);
COMMENT ON TABLE agents.bia_proposta_eventos IS 'tier:org';
REVOKE ALL ON agents.bia_proposta_eventos FROM PUBLIC, anon, authenticated;
CREATE INDEX IF NOT EXISTS idx_bia_proposta_eventos_proposta ON agents.bia_proposta_eventos (proposta_id, seq);
-- guc-carveout-guard: rendered by noctusai_lib.domain.sql_templates.guc_carveout_guard_sql
CREATE OR REPLACE FUNCTION agents.guard_bia_proposta_eventos_append_only()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = agents, public
AS $$
BEGIN
    IF TG_OP = 'DELETE' AND current_setting('agents.erasing_bia', true) = 'on' THEN
        RETURN OLD;
    END IF;
    RAISE EXCEPTION 'bia_proposta_eventos is append-only' USING ERRCODE = 'P0001';
END;
$$;

REVOKE ALL ON FUNCTION agents.guard_bia_proposta_eventos_append_only() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION agents.guard_bia_proposta_eventos_append_only() TO service_role;

DROP TRIGGER IF EXISTS guard_bia_proposta_eventos_append_only ON agents.bia_proposta_eventos;
CREATE TRIGGER guard_bia_proposta_eventos_append_only
    BEFORE UPDATE OR DELETE ON agents.bia_proposta_eventos
    FOR EACH ROW EXECUTE FUNCTION agents.guard_bia_proposta_eventos_append_only();

CREATE OR REPLACE FUNCTION agents.bia_proposta_ciclo() RETURNS trigger LANGUAGE plpgsql
SET search_path = agents, public AS $$
DECLARE
    v_dados JSONB := '{}'::jsonb;
BEGIN
    IF TG_OP = 'INSERT' THEN
        IF NEW.estado <> 'gerada' THEN
            RAISE EXCEPTION 'a proposal is born gerada' USING ERRCODE = 'integrity_constraint_violation';
        END IF;
        INSERT INTO agents.bia_proposta_eventos (org_id, proposta_id, tipo, dados)
        VALUES (NEW.org_id, NEW.id, 'gerada', jsonb_build_object('origem', NEW.origem, 'chave_tema', NEW.chave_tema));
        RETURN NEW;
    END IF;
    IF NEW.org_id IS DISTINCT FROM OLD.org_id OR NEW.chave_tema IS DISTINCT FROM OLD.chave_tema
       OR NEW.numeros IS DISTINCT FROM OLD.numeros OR NEW.fontes IS DISTINCT FROM OLD.fontes
       OR NEW.observacao IS DISTINCT FROM OLD.observacao OR NEW.sugestao IS DISTINCT FROM OLD.sugestao
       OR NEW.origem IS DISTINCT FROM OLD.origem THEN
        RAISE EXCEPTION 'a proposal is frozen once generated' USING ERRCODE = 'integrity_constraint_violation';
    END IF;
    NEW.atualizada_em := now();
    IF NEW.estado IS NOT DISTINCT FROM OLD.estado THEN
        RETURN NEW;
    END IF;
    IF NOT ((OLD.estado = 'gerada'      AND NEW.estado IN ('apresentada', 'expirada'))
         OR (OLD.estado = 'apresentada' AND NEW.estado IN ('aprovada', 'recusada', 'expirada'))
         OR (OLD.estado = 'aprovada'    AND NEW.estado = 'tarefa_criada')) THEN
        RAISE EXCEPTION 'proposal transition % -> % is not allowed', OLD.estado, NEW.estado
            USING ERRCODE = 'integrity_constraint_violation';
    END IF;
    IF NEW.estado IN ('aprovada', 'recusada') THEN
        NEW.decidida_em := now();
    END IF;
    IF NEW.estado = 'recusada' THEN
        v_dados := jsonb_build_object('motivo', NEW.motivo_recusa, 'chave_tema', NEW.chave_tema);
    ELSIF NEW.estado = 'tarefa_criada' THEN
        v_dados := jsonb_build_object('tarefa_id', NEW.tarefa_id);
    END IF;
    INSERT INTO agents.bia_proposta_eventos (org_id, proposta_id, tipo, dados, ator_id)
    VALUES (NEW.org_id, NEW.id, NEW.estado, v_dados,
            CASE WHEN NEW.estado IN ('aprovada', 'recusada') THEN NEW.decidida_por END);
    RETURN NEW;
END;
$$;
REVOKE ALL ON FUNCTION agents.bia_proposta_ciclo() FROM PUBLIC, anon, authenticated;
DROP TRIGGER IF EXISTS bia_proposta_ciclo_ins ON agents.bia_propostas;
CREATE TRIGGER bia_proposta_ciclo_ins AFTER INSERT ON agents.bia_propostas
    FOR EACH ROW EXECUTE FUNCTION agents.bia_proposta_ciclo();
DROP TRIGGER IF EXISTS bia_proposta_ciclo_upd ON agents.bia_propostas;
CREATE TRIGGER bia_proposta_ciclo_upd BEFORE UPDATE ON agents.bia_propostas
    FOR EACH ROW EXECUTE FUNCTION agents.bia_proposta_ciclo();

-- ── 8. immediate notices (dedupe window 24 h) ──────────────────────────────

CREATE TABLE IF NOT EXISTS agents.bia_avisos (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id         UUID NOT NULL,
    tema           TEXT NOT NULL CHECK (char_length(tema) BETWEEN 1 AND 200),
    processo_id    UUID NULL,
    dedupe_hash    TEXT NOT NULL CHECK (dedupe_hash ~ '^[0-9a-f]{64}$'),
    origem         TEXT NOT NULL CHECK (origem IN ('dislike_comentado', 'sem_resposta_repetida', 'sinalizar_melhoria')),
    observacao     TEXT NOT NULL CHECK (char_length(observacao) <= 280),
    ocorrencias    INTEGER NOT NULL DEFAULT 1 CHECK (ocorrencias >= 1),
    correlation_id TEXT NULL CHECK (correlation_id IS NULL OR char_length(correlation_id) <= 200),
    emitido_em     TIMESTAMPTZ NOT NULL DEFAULT now(),
    janela_fim     TIMESTAMPTZ NOT NULL DEFAULT (now() + INTERVAL '24 hours')
);
COMMENT ON TABLE agents.bia_avisos IS 'tier:org';
REVOKE ALL ON agents.bia_avisos FROM PUBLIC, anon, authenticated;
CREATE INDEX IF NOT EXISTS idx_bia_avisos_dedupe ON agents.bia_avisos (org_id, dedupe_hash, janela_fim DESC);

CREATE TABLE IF NOT EXISTS agents.bia_aviso_eventos (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    seq        BIGINT GENERATED ALWAYS AS IDENTITY,
    org_id     UUID NOT NULL,
    aviso_id   UUID NOT NULL REFERENCES agents.bia_avisos(id) ON DELETE RESTRICT,
    tipo       TEXT NOT NULL CHECK (tipo IN ('emitido', 'agrupado', 'deduplicado', 'entregue', 'bloqueado_ritmo')),
    dados      JSONB NOT NULL DEFAULT '{}'::jsonb,
    ocorreu_em TIMESTAMPTZ NOT NULL DEFAULT now()
);
COMMENT ON TABLE agents.bia_aviso_eventos IS 'tier:org';
REVOKE ALL ON agents.bia_aviso_eventos FROM PUBLIC, anon, authenticated;
CREATE INDEX IF NOT EXISTS idx_bia_aviso_eventos_aviso ON agents.bia_aviso_eventos (aviso_id, seq);
CREATE INDEX IF NOT EXISTS idx_bia_aviso_eventos_org_tipo ON agents.bia_aviso_eventos (org_id, tipo, ocorreu_em DESC);
-- guc-carveout-guard: rendered by noctusai_lib.domain.sql_templates.guc_carveout_guard_sql
CREATE OR REPLACE FUNCTION agents.guard_bia_aviso_eventos_append_only()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = agents, public
AS $$
BEGIN
    IF TG_OP = 'DELETE' AND current_setting('agents.erasing_bia', true) = 'on' THEN
        RETURN OLD;
    END IF;
    RAISE EXCEPTION 'bia_aviso_eventos is append-only' USING ERRCODE = 'P0001';
END;
$$;

REVOKE ALL ON FUNCTION agents.guard_bia_aviso_eventos_append_only() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION agents.guard_bia_aviso_eventos_append_only() TO service_role;

DROP TRIGGER IF EXISTS guard_bia_aviso_eventos_append_only ON agents.bia_aviso_eventos;
CREATE TRIGGER guard_bia_aviso_eventos_append_only
    BEFORE UPDATE OR DELETE ON agents.bia_aviso_eventos
    FOR EACH ROW EXECUTE FUNCTION agents.guard_bia_aviso_eventos_append_only();

-- emit-or-dedupe in ONE transaction. A repeat inside the window raises `ocorrencias`, it does not make a new notice.
CREATE OR REPLACE FUNCTION agents.bia_aviso_registrar(
    p_org_id UUID, p_tema TEXT, p_processo_id UUID, p_origem TEXT, p_observacao TEXT, p_correlation_id TEXT DEFAULT NULL
) RETURNS JSONB
LANGUAGE plpgsql
SET search_path = agents, public AS $$
DECLARE
    v_hash TEXT := encode(sha256(convert_to(lower(btrim(p_tema)) || '|' || COALESCE(p_processo_id::text, ''), 'UTF8')), 'hex');
    v_id UUID; v_n INTEGER;
BEGIN
    PERFORM pg_advisory_xact_lock(hashtextextended(p_org_id::text || v_hash, 0));
    SELECT id INTO v_id FROM agents.bia_avisos
     WHERE org_id = p_org_id AND dedupe_hash = v_hash AND janela_fim > now()
     ORDER BY emitido_em DESC LIMIT 1;
    IF FOUND THEN
        UPDATE agents.bia_avisos SET ocorrencias = ocorrencias + 1 WHERE id = v_id RETURNING ocorrencias INTO v_n;
        INSERT INTO agents.bia_aviso_eventos (org_id, aviso_id, tipo, dados)
        VALUES (p_org_id, v_id, 'deduplicado', jsonb_build_object('ocorrencias', v_n, 'correlation_id', p_correlation_id));
        RETURN jsonb_build_object('aviso_id', v_id, 'novo', false, 'ocorrencias', v_n);
    END IF;
    INSERT INTO agents.bia_avisos (org_id, tema, processo_id, dedupe_hash, origem, observacao, correlation_id)
    VALUES (p_org_id, left(p_tema, 200), p_processo_id, v_hash, p_origem, left(p_observacao, 280), p_correlation_id)
    RETURNING id INTO v_id;
    INSERT INTO agents.bia_aviso_eventos (org_id, aviso_id, tipo, dados)
    VALUES (p_org_id, v_id, 'emitido', jsonb_build_object('origem', p_origem, 'correlation_id', p_correlation_id));
    RETURN jsonb_build_object('aviso_id', v_id, 'novo', true, 'ocorrencias', 1);
END;
$$;

-- ── 9. per-AGENT cost: ledger + the monthly state + the once-a-month marks ─

-- One row per priced model call, stamped by agent. The cap is per (org, agent): spend of one agent never counts
-- against another. `chamada` makes a retried stamp idempotent.
CREATE TABLE IF NOT EXISTS agents.agente_custos (
    id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id         UUID NOT NULL,
    agent_key      TEXT NOT NULL CHECK (agent_key ~ '^[a-z][a-z0-9_-]{0,63}$'),
    origem         TEXT NOT NULL CHECK (origem IN ('turno', 'rotina', 'aviso', 'titulo', 'triagem')),
    correlation_id TEXT NOT NULL CHECK (char_length(correlation_id) BETWEEN 1 AND 200),
    chamada        INTEGER NOT NULL DEFAULT 1 CHECK (chamada >= 1),
    mensagem_id    UUID NULL,
    modelo         TEXT NOT NULL CHECK (char_length(modelo) <= 120),
    tokens_entrada INTEGER NOT NULL DEFAULT 0 CHECK (tokens_entrada >= 0),
    tokens_saida   INTEGER NOT NULL DEFAULT 0 CHECK (tokens_saida >= 0),
    custo_usd      NUMERIC(14, 6) NOT NULL CHECK (custo_usd >= 0),
    ocorreu_em     TIMESTAMPTZ NOT NULL DEFAULT now()
);
COMMENT ON TABLE agents.agente_custos IS 'tier:org';
REVOKE ALL ON agents.agente_custos FROM PUBLIC, anon, authenticated;
CREATE UNIQUE INDEX IF NOT EXISTS uq_agente_custos_chamada
    ON agents.agente_custos (org_id, agent_key, correlation_id, chamada);
CREATE INDEX IF NOT EXISTS idx_agente_custos_mes ON agents.agente_custos (org_id, agent_key, ocorreu_em);
-- guc-carveout-guard: rendered by noctusai_lib.domain.sql_templates.guc_carveout_guard_sql
CREATE OR REPLACE FUNCTION agents.guard_agente_custos_append_only()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = agents, public
AS $$
BEGIN
    IF TG_OP = 'DELETE' AND current_setting('agents.erasing_bia', true) = 'on' THEN
        RETURN OLD;
    END IF;
    RAISE EXCEPTION 'agente_custos is append-only' USING ERRCODE = 'P0001';
END;
$$;

REVOKE ALL ON FUNCTION agents.guard_agente_custos_append_only() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION agents.guard_agente_custos_append_only() TO service_role;

DROP TRIGGER IF EXISTS guard_agente_custos_append_only ON agents.agente_custos;
CREATE TRIGGER guard_agente_custos_append_only
    BEFORE UPDATE OR DELETE ON agents.agente_custos
    FOR EACH ROW EXECUTE FUNCTION agents.guard_agente_custos_append_only();

-- marks: 'aviso' at the warn threshold and 'estouro' at the cap, each ONCE per (org, agent, month)
CREATE TABLE IF NOT EXISTS agents.agente_orcamento_eventos (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id     UUID NOT NULL,
    agent_key  TEXT NOT NULL CHECK (agent_key ~ '^[a-z][a-z0-9_-]{0,63}$'),
    mes        TEXT NOT NULL CHECK (mes ~ '^[0-9]{4}-[0-9]{2}$'),
    tipo       TEXT NOT NULL CHECK (tipo IN ('aviso', 'estouro')),
    custo_usd  NUMERIC(14, 6) NOT NULL CHECK (custo_usd >= 0),
    teto_usd   NUMERIC(12, 2) NOT NULL CHECK (teto_usd > 0),
    ocorreu_em TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (org_id, agent_key, mes, tipo)
);
COMMENT ON TABLE agents.agente_orcamento_eventos IS 'tier:org';
REVOKE ALL ON agents.agente_orcamento_eventos FROM PUBLIC, anon, authenticated;
-- guc-carveout-guard: rendered by noctusai_lib.domain.sql_templates.guc_carveout_guard_sql
CREATE OR REPLACE FUNCTION agents.guard_agente_orcamento_eventos_append_only()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = agents, public
AS $$
BEGIN
    IF TG_OP = 'DELETE' AND current_setting('agents.erasing_bia', true) = 'on' THEN
        RETURN OLD;
    END IF;
    RAISE EXCEPTION 'agente_orcamento_eventos is append-only' USING ERRCODE = 'P0001';
END;
$$;

REVOKE ALL ON FUNCTION agents.guard_agente_orcamento_eventos_append_only() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION agents.guard_agente_orcamento_eventos_append_only() TO service_role;

DROP TRIGGER IF EXISTS guard_agente_orcamento_eventos_append_only ON agents.agente_orcamento_eventos;
CREATE TRIGGER guard_agente_orcamento_eventos_append_only
    BEFORE UPDATE OR DELETE ON agents.agente_orcamento_eventos
    FOR EACH ROW EXECUTE FUNCTION agents.guard_agente_orcamento_eventos_append_only();

-- The month is Sao Paulo's. Returns {mes, custo_usd, teto_usd, pct, estado: ok|aviso|estourado}.
CREATE OR REPLACE FUNCTION agents.agente_orcamento_estado(
    p_org_id UUID, p_agent_key TEXT, p_teto_usd NUMERIC, p_aviso_pct INTEGER DEFAULT 80, p_agora TIMESTAMPTZ DEFAULT now()
) RETURNS JSONB
LANGUAGE plpgsql STABLE
SET search_path = agents, public AS $$
DECLARE
    v_ini TIMESTAMPTZ := date_trunc('month', p_agora AT TIME ZONE 'America/Sao_Paulo') AT TIME ZONE 'America/Sao_Paulo';
    v_fim TIMESTAMPTZ := (date_trunc('month', p_agora AT TIME ZONE 'America/Sao_Paulo') + INTERVAL '1 month') AT TIME ZONE 'America/Sao_Paulo';
    v_custo NUMERIC(14, 6);
    v_pct NUMERIC;
BEGIN
    IF p_teto_usd IS NULL OR p_teto_usd <= 0 THEN
        RAISE EXCEPTION 'the monthly cap must be positive' USING ERRCODE = 'check_violation';
    END IF;
    SELECT COALESCE(sum(custo_usd), 0) INTO v_custo FROM agents.agente_custos
     WHERE org_id = p_org_id AND agent_key = p_agent_key AND ocorreu_em >= v_ini AND ocorreu_em < v_fim;
    v_pct := round(v_custo * 100 / p_teto_usd, 2);
    RETURN jsonb_build_object(
        'mes', to_char(p_agora AT TIME ZONE 'America/Sao_Paulo', 'YYYY-MM'),
        'custo_usd', v_custo, 'teto_usd', p_teto_usd, 'pct', v_pct,
        'estado', CASE WHEN v_custo >= p_teto_usd THEN 'estourado' WHEN v_pct >= p_aviso_pct THEN 'aviso' ELSE 'ok' END);
END;
$$;

-- true only the FIRST time that mark is taken in the month (the caller sends the one email on true)
CREATE OR REPLACE FUNCTION agents.agente_orcamento_marcar(
    p_org_id UUID, p_agent_key TEXT, p_tipo TEXT, p_custo_usd NUMERIC, p_teto_usd NUMERIC, p_agora TIMESTAMPTZ DEFAULT now()
) RETURNS BOOLEAN
LANGUAGE plpgsql
SET search_path = agents, public AS $$
BEGIN
    INSERT INTO agents.agente_orcamento_eventos (org_id, agent_key, mes, tipo, custo_usd, teto_usd)
    VALUES (p_org_id, p_agent_key, to_char(p_agora AT TIME ZONE 'America/Sao_Paulo', 'YYYY-MM'), p_tipo, p_custo_usd, p_teto_usd)
    ON CONFLICT (org_id, agent_key, mes, tipo) DO NOTHING;
    RETURN FOUND;
END;
$$;

-- ── 10. the per-org master switch (default OFF) ────────────────────────────

CREATE TABLE IF NOT EXISTS agents.bia_configuracoes (
    org_id         UUID PRIMARY KEY,
    ligada         BOOLEAN NOT NULL DEFAULT false,
    atualizado_por UUID NULL,
    atualizado_em  TIMESTAMPTZ NOT NULL DEFAULT now()
);
COMMENT ON TABLE agents.bia_configuracoes IS 'tier:org';
REVOKE ALL ON agents.bia_configuracoes FROM PUBLIC, anon, authenticated;
CREATE TABLE IF NOT EXISTS agents.bia_configuracao_eventos (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    seq        BIGINT GENERATED ALWAYS AS IDENTITY,
    org_id     UUID NOT NULL,
    tipo       TEXT NOT NULL CHECK (tipo IN ('ligada', 'desligada')),
    ator_id    UUID NULL,
    ocorreu_em TIMESTAMPTZ NOT NULL DEFAULT now()
);
COMMENT ON TABLE agents.bia_configuracao_eventos IS 'tier:org';
REVOKE ALL ON agents.bia_configuracao_eventos FROM PUBLIC, anon, authenticated;
CREATE INDEX IF NOT EXISTS idx_bia_configuracao_eventos_org ON agents.bia_configuracao_eventos (org_id, seq);
-- guc-carveout-guard: rendered by noctusai_lib.domain.sql_templates.guc_carveout_guard_sql
CREATE OR REPLACE FUNCTION agents.guard_bia_configuracao_eventos_append_only()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = agents, public
AS $$
BEGIN
    IF TG_OP = 'DELETE' AND current_setting('agents.erasing_bia', true) = 'on' THEN
        RETURN OLD;
    END IF;
    RAISE EXCEPTION 'bia_configuracao_eventos is append-only' USING ERRCODE = 'P0001';
END;
$$;

REVOKE ALL ON FUNCTION agents.guard_bia_configuracao_eventos_append_only() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION agents.guard_bia_configuracao_eventos_append_only() TO service_role;

DROP TRIGGER IF EXISTS guard_bia_configuracao_eventos_append_only ON agents.bia_configuracao_eventos;
CREATE TRIGGER guard_bia_configuracao_eventos_append_only
    BEFORE UPDATE OR DELETE ON agents.bia_configuracao_eventos
    FOR EACH ROW EXECUTE FUNCTION agents.guard_bia_configuracao_eventos_append_only();

-- turning it OFF expires every pending card of the org in the same transaction; each change is one event.
CREATE OR REPLACE FUNCTION agents.bia_configuracao_ciclo() RETURNS trigger LANGUAGE plpgsql
SET search_path = agents, public AS $$
BEGIN
    IF TG_OP = 'UPDATE' THEN
        NEW.atualizado_em := now();
        IF NEW.ligada IS NOT DISTINCT FROM OLD.ligada THEN
            RETURN NEW;
        END IF;
    ELSIF NOT NEW.ligada THEN
        RETURN NEW;  -- a row born OFF is the default: no event
    END IF;
    INSERT INTO agents.bia_configuracao_eventos (org_id, tipo, ator_id)
    VALUES (NEW.org_id, CASE WHEN NEW.ligada THEN 'ligada' ELSE 'desligada' END, NEW.atualizado_por);
    IF NOT NEW.ligada THEN
        PERFORM agents.bia_aprovacoes_expirar(NEW.org_id, NULL, 'interruptor_desligado', false);
    END IF;
    RETURN NEW;
END;
$$;
REVOKE ALL ON FUNCTION agents.bia_configuracao_ciclo() FROM PUBLIC, anon, authenticated;
DROP TRIGGER IF EXISTS bia_configuracao_ciclo ON agents.bia_configuracoes;
CREATE TRIGGER bia_configuracao_ciclo BEFORE INSERT OR UPDATE ON agents.bia_configuracoes
    FOR EACH ROW EXECUTE FUNCTION agents.bia_configuracao_ciclo();

-- ── 11. access: RLS service-role only, every function closed to the browser roles ─

ALTER TABLE agents.conversa_eventos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON agents.conversa_eventos;
CREATE POLICY "service_role_bypass" ON agents.conversa_eventos FOR ALL TO service_role USING (true) WITH CHECK (true);
ALTER TABLE agents.conversa_avaliacoes ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON agents.conversa_avaliacoes;
CREATE POLICY "service_role_bypass" ON agents.conversa_avaliacoes FOR ALL TO service_role USING (true) WITH CHECK (true);
ALTER TABLE agents.approval_eventos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON agents.approval_eventos;
CREATE POLICY "service_role_bypass" ON agents.approval_eventos FOR ALL TO service_role USING (true) WITH CHECK (true);
ALTER TABLE agents.bia_propostas ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON agents.bia_propostas;
CREATE POLICY "service_role_bypass" ON agents.bia_propostas FOR ALL TO service_role USING (true) WITH CHECK (true);
ALTER TABLE agents.bia_proposta_eventos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON agents.bia_proposta_eventos;
CREATE POLICY "service_role_bypass" ON agents.bia_proposta_eventos FOR ALL TO service_role USING (true) WITH CHECK (true);
ALTER TABLE agents.bia_avisos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON agents.bia_avisos;
CREATE POLICY "service_role_bypass" ON agents.bia_avisos FOR ALL TO service_role USING (true) WITH CHECK (true);
ALTER TABLE agents.bia_aviso_eventos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON agents.bia_aviso_eventos;
CREATE POLICY "service_role_bypass" ON agents.bia_aviso_eventos FOR ALL TO service_role USING (true) WITH CHECK (true);
ALTER TABLE agents.agente_custos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON agents.agente_custos;
CREATE POLICY "service_role_bypass" ON agents.agente_custos FOR ALL TO service_role USING (true) WITH CHECK (true);
ALTER TABLE agents.agente_orcamento_eventos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON agents.agente_orcamento_eventos;
CREATE POLICY "service_role_bypass" ON agents.agente_orcamento_eventos FOR ALL TO service_role USING (true) WITH CHECK (true);
ALTER TABLE agents.bia_configuracoes ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON agents.bia_configuracoes;
CREATE POLICY "service_role_bypass" ON agents.bia_configuracoes FOR ALL TO service_role USING (true) WITH CHECK (true);
ALTER TABLE agents.bia_configuracao_eventos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON agents.bia_configuracao_eventos;
CREATE POLICY "service_role_bypass" ON agents.bia_configuracao_eventos FOR ALL TO service_role USING (true) WITH CHECK (true);

DO $fn$
DECLARE
    f TEXT;
BEGIN
    FOREACH f IN ARRAY ARRAY[
        'bia_aprovacao_propor(uuid,uuid,uuid,text,jsonb,text,text)',
        'bia_aprovacao_consumir(uuid,uuid,uuid,text,uuid)',
        'bia_aprovacao_recusar(uuid,uuid,uuid)',
        'bia_aprovacao_resultado(uuid,uuid,uuid,text,text)',
        'bia_aprovacao_reexecutar(uuid,uuid,uuid,text)',
        'bia_aprovacoes_expirar(uuid,uuid,text,boolean)',
        'bia_conversas_listar(uuid,uuid,boolean,integer)',
        'bia_conversa_obter(uuid,uuid,uuid)',
        'bia_mensagens_listar(uuid,uuid,uuid,integer)',
        'bia_conversas_ex_usuarios(uuid,uuid[],integer)',
        'bia_conversas_por_registro(uuid,uuid)',
        'bia_apagar_conversa(uuid,uuid)',
        'bia_aviso_registrar(uuid,text,uuid,text,text,text)',
        'agente_orcamento_estado(uuid,text,numeric,integer,timestamptz)',
        'agente_orcamento_marcar(uuid,text,text,numeric,numeric,timestamptz)']::text[]
    LOOP
        EXECUTE format('REVOKE ALL ON FUNCTION agents.%s FROM PUBLIC, anon, authenticated', f);
        EXECUTE format('GRANT EXECUTE ON FUNCTION agents.%s TO service_role', f);
    END LOOP;
END $fn$;

-- The three pre-existing tables this file extends with private (per-user) content are closed here too, not only by
-- 036: this file must not depend on another file having run to keep Bia's rows away from the browser roles.
REVOKE ALL ON agents.conversations FROM PUBLIC, anon, authenticated;
REVOKE ALL ON agents.messages FROM PUBLIC, anon, authenticated;
REVOKE ALL ON agents.approvals FROM PUBLIC, anon, authenticated;
-- their 006 org-wide browser read policies (dropped by 036 too; idempotent here)
DROP POLICY IF EXISTS "conversations_select_own_org" ON agents.conversations;
DROP POLICY IF EXISTS "messages_select_own_org" ON agents.messages;
DROP POLICY IF EXISTS "approvals_select_own_org" ON agents.approvals;

-- Closing guard (same shape as 036): a half-applied file is a loud failure, never a silent opening.
DO $guard$
DECLARE
    t TEXT;
BEGIN
    FOREACH t IN ARRAY ARRAY[
        'conversations', 'messages', 'approvals', 'conversa_eventos', 'conversa_avaliacoes', 'approval_eventos',
        'bia_propostas', 'bia_proposta_eventos', 'bia_avisos', 'bia_aviso_eventos', 'agente_custos',
        'agente_orcamento_eventos', 'bia_configuracoes', 'bia_configuracao_eventos']::text[]
    LOOP
        IF EXISTS (SELECT 1 FROM information_schema.role_table_grants
                    WHERE table_schema = 'agents' AND table_name = t AND grantee IN ('anon', 'authenticated', 'PUBLIC')) THEN
            RAISE EXCEPTION 'agents.% still grants to a browser role', t;
        END IF;
        IF EXISTS (SELECT 1 FROM pg_policies WHERE schemaname = 'agents' AND tablename = t
                    AND roles && ARRAY['public', 'anon', 'authenticated']::name[]) THEN
            RAISE EXCEPTION 'agents.% still has a policy naming a browser role', t;
        END IF;
    END LOOP;
END $guard$;
