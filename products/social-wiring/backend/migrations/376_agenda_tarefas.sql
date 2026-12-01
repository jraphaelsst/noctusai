-- ============================================================================
-- Migration 376 · social_wiring: Agenda + Tarefas (Google Calendar + Google Tasks shape), 2-way Google sync
-- (project one-agentic-ops, frente `agenda`, slice sw-agenda-tarefas-backend)
-- ============================================================================
-- WHY
-- ---
-- The org's agenda lives in the platform (Vista has no agenda write API ⇒ the platform is the source of truth)
-- and is mirrored both ways with Google Calendar — the org account AND each user's own account.
--
--   1. agenda_calendarios           -- calendars per org (dono_tipo='org') or per user (dono_tipo='usuario').
--   2. agenda_compromissos          -- calendar events ("compromisso": `agenda_eventos` is the intent log below).
--                                      RRULE series + EXDATE (`excecoes`) + per-instance overrides
--                                      (`serie_id` + `original_inicio`, RFC 5545 RECURRENCE-ID).
--                                      `termina_em` = the last instant the row (or series) can occupy, NULL =
--                                      endless series — the range query is `inicio < fim_janela AND
--                                      (termina_em IS NULL OR termina_em >= inicio_janela)` on one index.
--   3. agenda_compromisso_convidados -- guests + RSVP (one row per guest, so RSVP changes are rows, not jsonb).
--   4. agenda_listas / agenda_tarefas -- task lists + tasks (date, optional time, subtasks, fractional position,
--                                      starred, completion). `agenda_tarefas.compromisso_id` is the 1:1 link
--                                      task ⇄ event the service keeps consistent (edit / complete / delete).
--   5. agenda_eventos               -- APPEND-ONLY intent log (EOA): one row per intent, written in the SAME
--                                      transaction as the state change by `agenda_aplicar` below.
--   6. agenda_google_conexoes       -- one Google account connected per (org, escopo org|usuario, user).
--      agenda_google_vinculos       -- which app calendar syncs with which Google calendar of a connection
--                                      (+ direction, sendUpdates default, syncToken).
--      agenda_compromisso_google    -- per (compromisso, vinculo): Google event id + etag (conflict = etag).
--      agenda_sync_pendencias       -- the push outbox: written in the same transaction as the change, drained
--                                      with backoff by the `agenda_google_sync` job (no fire-and-forget).
--   7. agenda_aplicar(p_org, p_ops)  -- the unit-of-work RPC: a batch of row ops on the agenda tables, all in ONE
--                                      transaction, org-pinned, with optimistic concurrency (`versao`).
--
-- Records -> metrics: events/tasks created per org/user/day and per origin (plataforma|google|agente);
-- task completion rate + time-to-complete (agenda_eventos tarefa_criada -> tarefa_concluida); overdue tasks
-- (data < today AND concluida_em IS NULL); RSVP mix per event; Google push latency / failure rate / conflicts
-- (agenda_eventos google_enviado|google_falhou|google_conflito, agenda_sync_pendencias.tentativas);
-- events per calendar per week (busy hours).
--
-- tier:org on every table — service-role only (the API resolves the session's org and writes through the
-- service-role client; `authenticated` / `anon` get nothing).
-- Backward compatible with the previous image (N-1): new tables + new functions only; nothing existing changes.
-- FORWARD-ONLY, IDEMPOTENT. NOT applied by the author.
-- ============================================================================

SET search_path = social_wiring, public;

SET LOCAL lock_timeout = '5s';

-- ----------------------------------------------------------------------------
-- 1. agenda_calendarios
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS social_wiring.agenda_calendarios (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id           UUID NOT NULL REFERENCES public.organizations (id) ON DELETE CASCADE,
    dono_tipo        TEXT NOT NULL CONSTRAINT agenda_calendarios_dono_tipo_valido CHECK (dono_tipo IN ('org', 'usuario')),
    dono_user_id     UUID,
    nome             TEXT NOT NULL CONSTRAINT agenda_calendarios_nome_nao_vazio CHECK (length(btrim(nome)) > 0),
    descricao        TEXT,
    cor              TEXT NOT NULL DEFAULT '#1a73e8',
    visivel          BOOLEAN NOT NULL DEFAULT true,
    padrao           BOOLEAN NOT NULL DEFAULT false,
    fuso             TEXT NOT NULL DEFAULT 'America/Sao_Paulo',
    -- a new event in this calendar also creates its task in the owner's default list (Google Calendar ⇄ Tasks)
    criar_tarefas    BOOLEAN NOT NULL DEFAULT true,
    arquivado_em     TIMESTAMPTZ,
    versao           INTEGER NOT NULL DEFAULT 1,
    criado_por_tipo  TEXT NOT NULL DEFAULT 'usuario'
                         CONSTRAINT agenda_calendarios_criado_por_tipo_valido CHECK (criado_por_tipo IN ('usuario', 'agente', 'sistema')),
    criado_por_id    TEXT,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT agenda_calendarios_dono_usuario CHECK (dono_tipo = 'org' OR dono_user_id IS NOT NULL)
);
CREATE INDEX IF NOT EXISTS agenda_calendarios_org_idx ON social_wiring.agenda_calendarios (org_id, dono_tipo, dono_user_id);
-- at most one default calendar per owner
CREATE UNIQUE INDEX IF NOT EXISTS agenda_calendarios_padrao_uq
    ON social_wiring.agenda_calendarios (org_id, dono_tipo, COALESCE(dono_user_id, '00000000-0000-0000-0000-000000000000'::uuid))
    WHERE padrao AND arquivado_em IS NULL;

-- ----------------------------------------------------------------------------
-- 2. agenda_compromissos
-- measurable[agenda_compromissos]: lifecycle history = the append-only intent log agenda_eventos (entidade='compromisso', written in the same transaction by agenda_aplicar)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS social_wiring.agenda_compromissos (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id            UUID NOT NULL REFERENCES public.organizations (id) ON DELETE CASCADE,
    calendario_id     UUID NOT NULL REFERENCES social_wiring.agenda_calendarios (id) ON DELETE CASCADE,
    titulo            TEXT NOT NULL,
    descricao         TEXT,
    local             TEXT,
    cor               TEXT,
    inicio            TIMESTAMPTZ NOT NULL,
    fim               TIMESTAMPTZ NOT NULL,
    dia_inteiro       BOOLEAN NOT NULL DEFAULT false,
    fuso              TEXT NOT NULL DEFAULT 'America/Sao_Paulo',
    -- RFC 5545 RRULE line WITHOUT DTSTART (e.g. 'RRULE:FREQ=WEEKLY;BYDAY=MO,WE'); NULL = single event
    rrule             TEXT,
    -- EXDATE: original starts of cancelled instances (UTC)
    excecoes          TIMESTAMPTZ[] NOT NULL DEFAULT '{}',
    termina_em        TIMESTAMPTZ,
    -- an override of ONE instance of a series: the series row + the instance's original start (RECURRENCE-ID)
    serie_id          UUID REFERENCES social_wiring.agenda_compromissos (id) ON DELETE CASCADE,
    original_inicio   TIMESTAMPTZ,
    visibilidade      TEXT NOT NULL DEFAULT 'padrao'
                          CONSTRAINT agenda_compromissos_visibilidade_valida CHECK (visibilidade IN ('padrao', 'publico', 'privado')),
    disponibilidade   TEXT NOT NULL DEFAULT 'ocupado'
                          CONSTRAINT agenda_compromissos_disponibilidade_valida CHECK (disponibilidade IN ('ocupado', 'livre')),
    -- measurable: lembretes is a small value-object list ([{metodo, minutos}]) configured with the event, never a business entity with its own lifecycle; every emitted reminder is a NotificationScheduler request keyed by ref
    lembretes         JSONB NOT NULL DEFAULT '[]'::jsonb
                          CONSTRAINT agenda_compromissos_lembretes_lista CHECK (jsonb_typeof(lembretes) = 'array'),
    conferencia_url   TEXT,
    conferencia_meet  BOOLEAN NOT NULL DEFAULT false,
    status            TEXT NOT NULL DEFAULT 'confirmado'
                          CONSTRAINT agenda_compromissos_status_valido CHECK (status IN ('confirmado', 'provisorio', 'cancelado')),
    -- set when the linked task is completed (rendered struck-through, like Google Calendar's task chips)
    concluido_em      TIMESTAMPTZ,
    criado_por_tipo   TEXT NOT NULL DEFAULT 'usuario'
                          CONSTRAINT agenda_compromissos_criado_por_tipo_valido CHECK (criado_por_tipo IN ('usuario', 'agente', 'sistema', 'google')),
    criado_por_id     TEXT,
    origem            TEXT NOT NULL DEFAULT 'plataforma'
                          CONSTRAINT agenda_compromissos_origem_valida CHECK (origem IN ('plataforma', 'google', 'agente', 'tarefa', 'sistema')),
    excluido_em       TIMESTAMPTZ,
    versao            INTEGER NOT NULL DEFAULT 1,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT agenda_compromissos_intervalo CHECK (fim >= inicio),
    CONSTRAINT agenda_compromissos_override_par CHECK ((serie_id IS NULL) = (original_inicio IS NULL)),
    CONSTRAINT agenda_compromissos_override_sem_rrule CHECK (serie_id IS NULL OR rrule IS NULL)
);
-- the week/month/day range query
CREATE INDEX IF NOT EXISTS agenda_compromissos_janela_idx
    ON social_wiring.agenda_compromissos (org_id, calendario_id, inicio) WHERE excluido_em IS NULL;
CREATE INDEX IF NOT EXISTS agenda_compromissos_serie_idx
    ON social_wiring.agenda_compromissos (serie_id) WHERE serie_id IS NOT NULL;
-- one live override per (series, instance)
CREATE UNIQUE INDEX IF NOT EXISTS agenda_compromissos_override_uq
    ON social_wiring.agenda_compromissos (serie_id, original_inicio) WHERE serie_id IS NOT NULL AND excluido_em IS NULL;

-- ----------------------------------------------------------------------------
-- 3. agenda_compromisso_convidados (guests + RSVP)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS social_wiring.agenda_compromisso_convidados (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id          UUID NOT NULL REFERENCES public.organizations (id) ON DELETE CASCADE,
    compromisso_id  UUID NOT NULL REFERENCES social_wiring.agenda_compromissos (id) ON DELETE CASCADE,
    email           TEXT NOT NULL,
    nome            TEXT,
    user_id         UUID,
    resposta        TEXT NOT NULL DEFAULT 'pendente'
                        CONSTRAINT agenda_convidados_resposta_valida CHECK (resposta IN ('pendente', 'aceito', 'recusado', 'talvez')),
    organizador     BOOLEAN NOT NULL DEFAULT false,
    opcional        BOOLEAN NOT NULL DEFAULT false,
    respondido_em   TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX IF NOT EXISTS agenda_convidados_email_uq
    ON social_wiring.agenda_compromisso_convidados (compromisso_id, lower(email));
CREATE INDEX IF NOT EXISTS agenda_convidados_user_idx
    ON social_wiring.agenda_compromisso_convidados (org_id, user_id) WHERE user_id IS NOT NULL;

-- ----------------------------------------------------------------------------
-- 4. agenda_listas + agenda_tarefas
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS social_wiring.agenda_listas (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id           UUID NOT NULL REFERENCES public.organizations (id) ON DELETE CASCADE,
    dono_tipo        TEXT NOT NULL CONSTRAINT agenda_listas_dono_tipo_valido CHECK (dono_tipo IN ('org', 'usuario')),
    dono_user_id     UUID,
    nome             TEXT NOT NULL CONSTRAINT agenda_listas_nome_nao_vazio CHECK (length(btrim(nome)) > 0),
    posicao          NUMERIC NOT NULL DEFAULT 0,
    padrao           BOOLEAN NOT NULL DEFAULT false,
    arquivada_em     TIMESTAMPTZ,
    versao           INTEGER NOT NULL DEFAULT 1,
    criado_por_tipo  TEXT NOT NULL DEFAULT 'usuario'
                         CONSTRAINT agenda_listas_criado_por_tipo_valido CHECK (criado_por_tipo IN ('usuario', 'agente', 'sistema')),
    criado_por_id    TEXT,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT agenda_listas_dono_usuario CHECK (dono_tipo = 'org' OR dono_user_id IS NOT NULL)
);
CREATE INDEX IF NOT EXISTS agenda_listas_org_idx ON social_wiring.agenda_listas (org_id, dono_tipo, dono_user_id);
CREATE UNIQUE INDEX IF NOT EXISTS agenda_listas_padrao_uq
    ON social_wiring.agenda_listas (org_id, dono_tipo, COALESCE(dono_user_id, '00000000-0000-0000-0000-000000000000'::uuid))
    WHERE padrao AND arquivada_em IS NULL;

CREATE TABLE IF NOT EXISTS social_wiring.agenda_tarefas (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id           UUID NOT NULL REFERENCES public.organizations (id) ON DELETE CASCADE,
    lista_id         UUID NOT NULL REFERENCES social_wiring.agenda_listas (id) ON DELETE CASCADE,
    pai_id           UUID REFERENCES social_wiring.agenda_tarefas (id) ON DELETE CASCADE,
    titulo           TEXT NOT NULL,
    notas            TEXT,
    data             DATE,
    hora             TIME,
    fuso             TEXT NOT NULL DEFAULT 'America/Sao_Paulo',
    duracao_minutos  INTEGER NOT NULL DEFAULT 30 CONSTRAINT agenda_tarefas_duracao_positiva CHECK (duracao_minutos > 0),
    posicao          NUMERIC NOT NULL DEFAULT 0,
    favorita         BOOLEAN NOT NULL DEFAULT false,
    concluida_em     TIMESTAMPTZ,
    compromisso_id   UUID REFERENCES social_wiring.agenda_compromissos (id) ON DELETE SET NULL,
    -- measurable: lembretes is a small value-object list ([{metodo, minutos}]) configured with the task; each emitted reminder is a NotificationScheduler request keyed by ref
    lembretes        JSONB NOT NULL DEFAULT '[]'::jsonb
                         CONSTRAINT agenda_tarefas_lembretes_lista CHECK (jsonb_typeof(lembretes) = 'array'),
    criado_por_tipo  TEXT NOT NULL DEFAULT 'usuario'
                         CONSTRAINT agenda_tarefas_criado_por_tipo_valido CHECK (criado_por_tipo IN ('usuario', 'agente', 'sistema', 'google')),
    criado_por_id    TEXT,
    excluida_em      TIMESTAMPTZ,
    versao           INTEGER NOT NULL DEFAULT 1,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT agenda_tarefas_hora_exige_data CHECK (hora IS NULL OR data IS NOT NULL),
    CONSTRAINT agenda_tarefas_nao_e_propria_mae CHECK (pai_id IS NULL OR pai_id <> id)
);
CREATE INDEX IF NOT EXISTS agenda_tarefas_lista_idx
    ON social_wiring.agenda_tarefas (org_id, lista_id, posicao) WHERE excluida_em IS NULL;
CREATE INDEX IF NOT EXISTS agenda_tarefas_data_idx
    ON social_wiring.agenda_tarefas (org_id, data) WHERE excluida_em IS NULL AND data IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS agenda_tarefas_compromisso_uq
    ON social_wiring.agenda_tarefas (compromisso_id) WHERE compromisso_id IS NOT NULL AND excluida_em IS NULL;

-- ----------------------------------------------------------------------------
-- 5. agenda_eventos — APPEND-ONLY intent log (EOA)
-- ----------------------------------------------------------------------------
-- transition-log-ok: agenda_eventos one polymorphic intent log for seven entities (calendario, compromisso, convidado, lista, tarefa, conexao, vinculo) written per intent in the agenda_aplicar txn, not a single state row + from/to transition pair
CREATE TABLE IF NOT EXISTS social_wiring.agenda_eventos (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id       UUID NOT NULL REFERENCES public.organizations (id) ON DELETE CASCADE,
    ocorrido_em  TIMESTAMPTZ NOT NULL DEFAULT now(),
    entidade     TEXT NOT NULL CONSTRAINT agenda_eventos_entidade_valida CHECK (entidade IN (
                     'calendario', 'compromisso', 'convidado', 'lista', 'tarefa', 'conexao', 'vinculo')),
    entidade_id  UUID NOT NULL,
    intencao     TEXT NOT NULL CONSTRAINT agenda_eventos_intencao_valida CHECK (intencao IN (
                     'calendario_criado', 'calendario_alterado', 'calendario_arquivado',
                     'compromisso_criado', 'compromisso_alterado', 'compromisso_movido', 'compromisso_excluido',
                     'ocorrencia_alterada', 'ocorrencia_excluida', 'serie_dividida',
                     'rsvp_respondido', 'convidados_alterados',
                     'lista_criada', 'lista_alterada', 'lista_arquivada',
                     'tarefa_criada', 'tarefa_alterada', 'tarefa_concluida', 'tarefa_reaberta', 'tarefa_reordenada',
                     'tarefa_excluida', 'tarefa_vinculada', 'tarefa_desvinculada',
                     'google_conectado', 'google_desconectado', 'vinculo_criado', 'vinculo_alterado', 'vinculo_removido',
                     'google_importado', 'google_enviado', 'google_falhou', 'google_conflito')),
    origem       TEXT NOT NULL DEFAULT 'plataforma'
                     CONSTRAINT agenda_eventos_origem_valida CHECK (origem IN ('plataforma', 'google', 'agente', 'sistema')),
    ator_tipo    TEXT NOT NULL CONSTRAINT agenda_eventos_ator_tipo_valido CHECK (ator_tipo IN ('usuario', 'agente', 'sistema')),
    ator_id      TEXT,
    dados        JSONB NOT NULL DEFAULT '{}'::jsonb
);
CREATE INDEX IF NOT EXISTS agenda_eventos_org_idx ON social_wiring.agenda_eventos (org_id, ocorrido_em DESC);
CREATE INDEX IF NOT EXISTS agenda_eventos_entidade_idx ON social_wiring.agenda_eventos (entidade_id, ocorrido_em);

CREATE OR REPLACE FUNCTION social_wiring.agenda_eventos_somente_insercao()
RETURNS trigger LANGUAGE plpgsql SET search_path = social_wiring, public AS $$
BEGIN
    RAISE EXCEPTION 'agenda_eventos_somente_insercao: agenda_eventos e append-only (% recusado)', TG_OP USING ERRCODE = 'insufficient_privilege';
END
$$;
DROP TRIGGER IF EXISTS agenda_eventos_append_only ON social_wiring.agenda_eventos;
CREATE TRIGGER agenda_eventos_append_only
    BEFORE UPDATE OR DELETE ON social_wiring.agenda_eventos
    FOR EACH ROW EXECUTE FUNCTION social_wiring.agenda_eventos_somente_insercao();
REVOKE EXECUTE ON FUNCTION social_wiring.agenda_eventos_somente_insercao() FROM PUBLIC, anon, authenticated;

-- ----------------------------------------------------------------------------
-- 6. Google: conexões, vínculos, mapping, push outbox
-- measurable[agenda_google_conexoes]: connect/disconnect history = agenda_eventos (google_conectado / google_desconectado, same transaction)
-- measurable[agenda_sync_pendencias]: outcome history = agenda_eventos (google_enviado / google_falhou / google_conflito) + tentativas
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS social_wiring.agenda_google_conexoes (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id            UUID NOT NULL REFERENCES public.organizations (id) ON DELETE CASCADE,
    escopo            TEXT NOT NULL CONSTRAINT agenda_google_conexoes_escopo_valido CHECK (escopo IN ('org', 'usuario')),
    user_id           UUID,
    google_email      TEXT,
    -- the provider key of the encrypted bundle in social_wiring.credentials ('google_calendar' for the org,
    -- 'google_calendar:usuario:<user_id>' per user) — never a token here
    credencial_chave  TEXT NOT NULL,
    status            TEXT NOT NULL DEFAULT 'ativa'
                          CONSTRAINT agenda_google_conexoes_status_valido CHECK (status IN ('ativa', 'revogada', 'erro')),
    ultimo_erro       TEXT,
    conectada_em      TIMESTAMPTZ NOT NULL DEFAULT now(),
    desconectada_em   TIMESTAMPTZ,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT agenda_google_conexoes_usuario CHECK (escopo = 'org' OR user_id IS NOT NULL)
);
CREATE UNIQUE INDEX IF NOT EXISTS agenda_google_conexoes_dono_uq
    ON social_wiring.agenda_google_conexoes (org_id, escopo, COALESCE(user_id, '00000000-0000-0000-0000-000000000000'::uuid));

CREATE TABLE IF NOT EXISTS social_wiring.agenda_google_vinculos (
    id                   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id               UUID NOT NULL REFERENCES public.organizations (id) ON DELETE CASCADE,
    conexao_id           UUID NOT NULL REFERENCES social_wiring.agenda_google_conexoes (id) ON DELETE CASCADE,
    calendario_id        UUID NOT NULL REFERENCES social_wiring.agenda_calendarios (id) ON DELETE CASCADE,
    google_calendar_id   TEXT NOT NULL,
    google_calendar_nome TEXT,
    direcao              TEXT NOT NULL DEFAULT 'bidirecional'
                             CONSTRAINT agenda_google_vinculos_direcao_valida CHECK (direcao IN ('bidirecional', 'enviar', 'receber')),
    -- Google sendUpdates default for this mirror (a write may override it): who Google emails about changes
    enviar_convites      TEXT NOT NULL DEFAULT 'all'
                             CONSTRAINT agenda_google_vinculos_convites_validos CHECK (enviar_convites IN ('all', 'externalOnly', 'none')),
    sync_token           TEXT,
    ultimo_pull_em       TIMESTAMPTZ,
    ativo                BOOLEAN NOT NULL DEFAULT true,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at           TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX IF NOT EXISTS agenda_google_vinculos_uq
    ON social_wiring.agenda_google_vinculos (conexao_id, google_calendar_id);
CREATE INDEX IF NOT EXISTS agenda_google_vinculos_calendario_idx
    ON social_wiring.agenda_google_vinculos (org_id, calendario_id) WHERE ativo;

CREATE TABLE IF NOT EXISTS social_wiring.agenda_compromisso_google (
    id                   UUID PRIMARY KEY,
    org_id               UUID NOT NULL REFERENCES public.organizations (id) ON DELETE CASCADE,
    compromisso_id       UUID NOT NULL REFERENCES social_wiring.agenda_compromissos (id) ON DELETE CASCADE,
    vinculo_id           UUID NOT NULL REFERENCES social_wiring.agenda_google_vinculos (id) ON DELETE CASCADE,
    google_event_id      TEXT NOT NULL,
    etag                 TEXT,
    versao_sincronizada  INTEGER NOT NULL DEFAULT 0,
    sincronizado_em      TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at           TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX IF NOT EXISTS agenda_compromisso_google_par_uq
    ON social_wiring.agenda_compromisso_google (compromisso_id, vinculo_id);
CREATE UNIQUE INDEX IF NOT EXISTS agenda_compromisso_google_gid_uq
    ON social_wiring.agenda_compromisso_google (vinculo_id, google_event_id);

CREATE TABLE IF NOT EXISTS social_wiring.agenda_sync_pendencias (
    id                    UUID PRIMARY KEY,
    org_id                UUID NOT NULL REFERENCES public.organizations (id) ON DELETE CASCADE,
    vinculo_id            UUID NOT NULL REFERENCES social_wiring.agenda_google_vinculos (id) ON DELETE CASCADE,
    compromisso_id        UUID NOT NULL REFERENCES social_wiring.agenda_compromissos (id) ON DELETE CASCADE,
    operacao              TEXT NOT NULL CONSTRAINT agenda_sync_pendencias_operacao_valida CHECK (operacao IN ('enviar', 'excluir')),
    -- the compromisso versao this push was enqueued for (the compare-and-set key when closing it)
    versao                INTEGER NOT NULL,
    enviar_convites       TEXT NOT NULL DEFAULT 'all'
                              CONSTRAINT agenda_sync_pendencias_convites_validos CHECK (enviar_convites IN ('all', 'externalOnly', 'none')),
    status                TEXT NOT NULL DEFAULT 'pendente'
                              CONSTRAINT agenda_sync_pendencias_status_valido CHECK (status IN ('pendente', 'concluida', 'morta')),
    tentativas            INTEGER NOT NULL DEFAULT 0,
    proxima_tentativa_em  TIMESTAMPTZ NOT NULL DEFAULT now(),
    ultimo_erro           TEXT,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at            TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS agenda_sync_pendencias_fila_idx
    ON social_wiring.agenda_sync_pendencias (proxima_tentativa_em) WHERE status = 'pendente';

-- ----------------------------------------------------------------------------
-- 7. agenda_aplicar — ONE transaction for a batch of row ops (the unit of work)
--   p_ops = [{"op": "inserir"|"atualizar"|"upsert"|"excluir", "tabela": <agenda table>, "linha": {...},
--             "versao_esperada": <int, optional>}]
--   * only the agenda tables; agenda_eventos accepts "inserir" only;
--   * every linha must carry org_id = p_org (42501 otherwise);
--   * "atualizar" with versao_esperada and no matching (id, org_id, versao) row ⇒ SQLSTATE AG409 (conflict);
--     without versao_esperada and no row ⇒ AG404;
--   * only the columns present in linha are written (absent columns keep their default / current value).
-- ----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION social_wiring.agenda_aplicar(p_org UUID, p_ops JSONB)
RETURNS JSONB
LANGUAGE plpgsql
SET search_path = social_wiring, public
AS $$
DECLARE
    v_op      JSONB;
    v_tabela  TEXT;
    v_tipo    TEXT;
    v_linha   JSONB;
    v_cols    TEXT;
    v_set     TEXT;
    v_n       INTEGER;
    v_total   INTEGER := 0;
    v_tabelas CONSTANT TEXT[] := ARRAY[
        'agenda_calendarios', 'agenda_compromissos', 'agenda_compromisso_convidados', 'agenda_listas',
        'agenda_tarefas', 'agenda_eventos', 'agenda_google_conexoes', 'agenda_google_vinculos',
        'agenda_compromisso_google', 'agenda_sync_pendencias'];
BEGIN
    IF p_org IS NULL OR jsonb_typeof(p_ops) IS DISTINCT FROM 'array' THEN
        RAISE EXCEPTION 'agenda_aplicar: p_org e p_ops (array) sao obrigatorios' USING ERRCODE = 'invalid_parameter_value';
    END IF;
    FOR v_op IN SELECT value FROM jsonb_array_elements(p_ops) LOOP
        v_tabela := v_op->>'tabela';
        v_tipo := v_op->>'op';
        v_linha := v_op->'linha';
        IF v_tabela IS NULL OR NOT (v_tabela = ANY (v_tabelas)) THEN
            RAISE EXCEPTION 'agenda_aplicar: tabela % nao permitida', v_tabela USING ERRCODE = 'invalid_parameter_value';
        END IF;
        IF jsonb_typeof(v_linha) IS DISTINCT FROM 'object' THEN
            RAISE EXCEPTION 'agenda_aplicar: linha ausente' USING ERRCODE = 'invalid_parameter_value';
        END IF;
        IF (v_linha->>'org_id') IS DISTINCT FROM p_org::text THEN
            RAISE EXCEPTION 'agenda_aplicar: linha de outra org' USING ERRCODE = 'insufficient_privilege';
        END IF;
        IF v_tabela = 'agenda_eventos' AND v_tipo IS DISTINCT FROM 'inserir' THEN
            RAISE EXCEPTION 'agenda_aplicar: agenda_eventos e append-only' USING ERRCODE = 'insufficient_privilege';
        END IF;

        SELECT string_agg(quote_ident(k), ', ' ORDER BY k) INTO v_cols FROM jsonb_object_keys(v_linha) AS k;

        IF v_tipo = 'inserir' THEN
            EXECUTE format(
                'INSERT INTO social_wiring.%1$I (%2$s) SELECT %2$s FROM jsonb_populate_record(NULL::social_wiring.%1$I, $1)',
                v_tabela, v_cols)
            USING v_linha;
        ELSIF v_tipo = 'upsert' THEN
            IF (v_linha->>'id') IS NULL THEN
                RAISE EXCEPTION 'agenda_aplicar: upsert exige id' USING ERRCODE = 'invalid_parameter_value';
            END IF;
            SELECT string_agg(format('%1$I = EXCLUDED.%1$I', k), ', ' ORDER BY k) INTO v_set
              FROM jsonb_object_keys(v_linha) AS k WHERE k NOT IN ('id', 'org_id', 'created_at');
            EXECUTE format(
                'INSERT INTO social_wiring.%1$I AS t (%2$s) SELECT %2$s FROM jsonb_populate_record(NULL::social_wiring.%1$I, $1) '
                'ON CONFLICT (id) DO UPDATE SET %3$s WHERE t.org_id = $2',
                v_tabela, v_cols, COALESCE(v_set, 'id = EXCLUDED.id'))
            USING v_linha, p_org;
        ELSIF v_tipo = 'atualizar' THEN
            IF (v_linha->>'id') IS NULL THEN
                RAISE EXCEPTION 'agenda_aplicar: atualizar exige id' USING ERRCODE = 'invalid_parameter_value';
            END IF;
            SELECT string_agg(quote_ident(k), ', ' ORDER BY k) INTO v_cols
              FROM jsonb_object_keys(v_linha) AS k WHERE k NOT IN ('id', 'org_id', 'created_at');
            IF v_cols IS NULL THEN
                CONTINUE;
            END IF;
            IF v_op ? 'versao_esperada' THEN
                EXECUTE format(
                    'UPDATE social_wiring.%1$I AS t SET (%2$s) = (SELECT %2$s FROM jsonb_populate_record(NULL::social_wiring.%1$I, $1)) '
                    'WHERE t.id = ($1->>''id'')::uuid AND t.org_id = $2 AND t.versao = $3',
                    v_tabela, v_cols)
                USING v_linha, p_org, (v_op->>'versao_esperada')::integer;
                GET DIAGNOSTICS v_n = ROW_COUNT;
                IF v_n = 0 THEN
                    RAISE EXCEPTION 'agenda_aplicar: conflito de versao em %', v_tabela USING ERRCODE = 'AG409';
                END IF;
            ELSE
                EXECUTE format(
                    'UPDATE social_wiring.%1$I AS t SET (%2$s) = (SELECT %2$s FROM jsonb_populate_record(NULL::social_wiring.%1$I, $1)) '
                    'WHERE t.id = ($1->>''id'')::uuid AND t.org_id = $2',
                    v_tabela, v_cols)
                USING v_linha, p_org;
                GET DIAGNOSTICS v_n = ROW_COUNT;
                IF v_n = 0 THEN
                    RAISE EXCEPTION 'agenda_aplicar: % nao encontrado', v_tabela USING ERRCODE = 'AG404';
                END IF;
            END IF;
        ELSIF v_tipo = 'excluir' THEN
            EXECUTE format('DELETE FROM social_wiring.%1$I WHERE id = ($1->>''id'')::uuid AND org_id = $2', v_tabela)
            USING v_linha, p_org;
        ELSE
            RAISE EXCEPTION 'agenda_aplicar: op % desconhecida', v_tipo USING ERRCODE = 'invalid_parameter_value';
        END IF;
        v_total := v_total + 1;
    END LOOP;
    RETURN jsonb_build_object('aplicadas', v_total);
END
$$;
REVOKE EXECUTE ON FUNCTION social_wiring.agenda_aplicar(UUID, JSONB) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION social_wiring.agenda_aplicar(UUID, JSONB) TO service_role;

-- ----------------------------------------------------------------------------
-- 8. RLS + grants (service-role only), tier — agenda_eventos gets no UPDATE/DELETE grant (append-only)
-- ----------------------------------------------------------------------------
ALTER TABLE social_wiring.agenda_calendarios ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "agenda_calendarios_service_role" ON social_wiring.agenda_calendarios;
CREATE POLICY "agenda_calendarios_service_role" ON social_wiring.agenda_calendarios
    FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE social_wiring.agenda_calendarios FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE social_wiring.agenda_calendarios TO service_role;
COMMENT ON TABLE social_wiring.agenda_calendarios IS 'tier:org';

ALTER TABLE social_wiring.agenda_compromissos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "agenda_compromissos_service_role" ON social_wiring.agenda_compromissos;
CREATE POLICY "agenda_compromissos_service_role" ON social_wiring.agenda_compromissos
    FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE social_wiring.agenda_compromissos FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE social_wiring.agenda_compromissos TO service_role;
COMMENT ON TABLE social_wiring.agenda_compromissos IS 'tier:org';

ALTER TABLE social_wiring.agenda_compromisso_convidados ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "agenda_compromisso_convidados_service_role" ON social_wiring.agenda_compromisso_convidados;
CREATE POLICY "agenda_compromisso_convidados_service_role" ON social_wiring.agenda_compromisso_convidados
    FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE social_wiring.agenda_compromisso_convidados FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE social_wiring.agenda_compromisso_convidados TO service_role;
COMMENT ON TABLE social_wiring.agenda_compromisso_convidados IS 'tier:org';

ALTER TABLE social_wiring.agenda_listas ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "agenda_listas_service_role" ON social_wiring.agenda_listas;
CREATE POLICY "agenda_listas_service_role" ON social_wiring.agenda_listas
    FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE social_wiring.agenda_listas FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE social_wiring.agenda_listas TO service_role;
COMMENT ON TABLE social_wiring.agenda_listas IS 'tier:org';

ALTER TABLE social_wiring.agenda_tarefas ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "agenda_tarefas_service_role" ON social_wiring.agenda_tarefas;
CREATE POLICY "agenda_tarefas_service_role" ON social_wiring.agenda_tarefas
    FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE social_wiring.agenda_tarefas FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE social_wiring.agenda_tarefas TO service_role;
COMMENT ON TABLE social_wiring.agenda_tarefas IS 'tier:org';

ALTER TABLE social_wiring.agenda_eventos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "agenda_eventos_service_role" ON social_wiring.agenda_eventos;
CREATE POLICY "agenda_eventos_service_role" ON social_wiring.agenda_eventos
    FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE social_wiring.agenda_eventos FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT, INSERT ON TABLE social_wiring.agenda_eventos TO service_role;
COMMENT ON TABLE social_wiring.agenda_eventos IS 'tier:org';

ALTER TABLE social_wiring.agenda_google_conexoes ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "agenda_google_conexoes_service_role" ON social_wiring.agenda_google_conexoes;
CREATE POLICY "agenda_google_conexoes_service_role" ON social_wiring.agenda_google_conexoes
    FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE social_wiring.agenda_google_conexoes FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE social_wiring.agenda_google_conexoes TO service_role;
COMMENT ON TABLE social_wiring.agenda_google_conexoes IS 'tier:org';

ALTER TABLE social_wiring.agenda_google_vinculos ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "agenda_google_vinculos_service_role" ON social_wiring.agenda_google_vinculos;
CREATE POLICY "agenda_google_vinculos_service_role" ON social_wiring.agenda_google_vinculos
    FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE social_wiring.agenda_google_vinculos FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE social_wiring.agenda_google_vinculos TO service_role;
COMMENT ON TABLE social_wiring.agenda_google_vinculos IS 'tier:org';

ALTER TABLE social_wiring.agenda_compromisso_google ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "agenda_compromisso_google_service_role" ON social_wiring.agenda_compromisso_google;
CREATE POLICY "agenda_compromisso_google_service_role" ON social_wiring.agenda_compromisso_google
    FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE social_wiring.agenda_compromisso_google FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE social_wiring.agenda_compromisso_google TO service_role;
COMMENT ON TABLE social_wiring.agenda_compromisso_google IS 'tier:org';

ALTER TABLE social_wiring.agenda_sync_pendencias ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "agenda_sync_pendencias_service_role" ON social_wiring.agenda_sync_pendencias;
CREATE POLICY "agenda_sync_pendencias_service_role" ON social_wiring.agenda_sync_pendencias
    FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE social_wiring.agenda_sync_pendencias FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE social_wiring.agenda_sync_pendencias TO service_role;
COMMENT ON TABLE social_wiring.agenda_sync_pendencias IS 'tier:org';
