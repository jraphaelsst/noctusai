-- ============================================================================
-- Migration 431 · social_wiring: Julia "Vídeos Prontos" -- every relevant group message as a dated row, so the
-- pairing reads the MESSAGE's own time, never the arrival order
-- ============================================================================
-- WHY
-- ---
-- 2026-12-15 (prod): the org's WhatsApp line was down ~36 h; when it came back WAHA delivered the missed group messages
-- to the webhook in ONE burst. The editor had posted LINK then CODE for two properties (L66 11:45:15, C66 11:45:19,
-- L20 14:26:51, C20 14:26:54). The pairing slot of migration 372 paired by ARRIVAL order: ONE11066 got ONE11120's folder
-- and its videos were published as ONE11066; the property field and Vista got the wrong video; two "faltou ..."
-- messages went to the group.
--
-- `julia_videos_prontos_mensagens` -- one row per relevant message (a property code and/or a Drive folder link) of the
-- org's Vídeos Prontos group: who sent it, its WhatsApp message id, `enviada_em` = the message's OWN timestamp (WAHA
-- `timestamp`), `recebida_em` = when SW read it, how it arrived (`origem`: webhook | recuperacao = the catch-up read of
-- the group after a line outage), what it carried, and the submission it ended up in (`submissao_id`, NULL while it
-- waits for the sender's burst to go quiet). The service pairs a sender's waiting messages in `enviada_em` order
-- (a code and a folder pair only when adjacent and close in message time) -- webhook replay and catch-up give the
-- same result. UNIQUE (org_id, chat_id, mensagem_id): a redelivered / re-read message is stored once (the idempotency
-- of the webhook replay and of the catch-up).
--
-- Records -> metrics: delay between a message and its reading (recebida_em - enviada_em; catch-up share via
-- `origem`), messages per submission, messages that never paired (submissao_id of an `incompleto` submission),
-- posting pattern per sender (code-first vs link-first, gap between the two).
--
-- Also: `julia_videos_prontos_submissoes.status` gains `corrigida` -- a submission whose videos were another property's,
-- undone by `POST /api/julia/videos-prontos/{id}/corrigir` (videos deleted / set private, property field restored); the
-- transition-log event `corrigida` records who and what. Its message ids stop counting as read, so the catch-up
-- re-pairs them. Metric: corrections per org / month (mis-attributions that reached YouTube).
--
-- tier:org (service-role only, like 372's tables). Backward compatible with the previous image (N-1): a NEW table the
-- previous image never reads nor writes, and a WIDER status CHECK (the previous image never writes `corrigida`; it
-- lists such a row like any other). FORWARD-ONLY, IDEMPOTENT. NOT applied by the author.
-- GuardProbes: _SW_431_PROBES in mcp/noctusai/tools/noctus/dev/verify_db_guards.py.
-- ============================================================================

SET search_path = social_wiring, public;

DO $guard$
BEGIN
  IF to_regclass('social_wiring.julia_videos_prontos_submissoes') IS NULL THEN
    RAISE EXCEPTION 'Migration 431 requires social_wiring.julia_videos_prontos_submissoes (migration 372) -- apply it first';
  END IF;
END
$guard$;

SET LOCAL lock_timeout = '5s';

CREATE TABLE IF NOT EXISTS social_wiring.julia_videos_prontos_mensagens (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id           UUID NOT NULL REFERENCES public.organizations (id) ON DELETE CASCADE,
    connection_id    UUID REFERENCES social_wiring.whatsapp_connections (id) ON DELETE SET NULL,
    chat_id          TEXT NOT NULL,
    -- the sender inside the group (WAHA `participant`)
    remetente        TEXT NOT NULL,
    -- the WhatsApp message id as WAHA serializes it (`false_<group>@g.us_<KEYID>_<participant>`)
    mensagem_id      TEXT NOT NULL,
    -- the message's OWN time (WAHA `timestamp`): the pairing order
    enviada_em       TIMESTAMPTZ NOT NULL,
    -- when SW read it (the debounce: the sender's burst is quiet when the newest reading is old enough)
    recebida_em      TIMESTAMPTZ NOT NULL DEFAULT now(),
    origem           TEXT NOT NULL
                         CONSTRAINT julia_videos_prontos_mensagens_origem_valida CHECK (origem IN ('webhook', 'recuperacao')),
    codigo           TEXT,
    drive_folder_url TEXT,
    drive_folder_id  TEXT,
    exclusividade    BOOLEAN NOT NULL DEFAULT false,
    submissao_id     UUID REFERENCES social_wiring.julia_videos_prontos_submissoes (id) ON DELETE SET NULL,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT julia_videos_prontos_mensagens_relevante CHECK (codigo IS NOT NULL OR drive_folder_id IS NOT NULL)
);
CREATE UNIQUE INDEX IF NOT EXISTS julia_videos_prontos_mensagens_msg_uq
    ON social_wiring.julia_videos_prontos_mensagens (org_id, chat_id, mensagem_id);
-- the pairing read: a sender's messages still waiting, in message time
CREATE INDEX IF NOT EXISTS julia_videos_prontos_mensagens_livres_idx
    ON social_wiring.julia_videos_prontos_mensagens (org_id, chat_id, remetente, enviada_em) WHERE submissao_id IS NULL;
CREATE INDEX IF NOT EXISTS julia_videos_prontos_mensagens_submissao_idx
    ON social_wiring.julia_videos_prontos_mensagens (submissao_id) WHERE submissao_id IS NOT NULL;

ALTER TABLE social_wiring.julia_videos_prontos_mensagens ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "julia_videos_prontos_mensagens_service_role" ON social_wiring.julia_videos_prontos_mensagens;
CREATE POLICY "julia_videos_prontos_mensagens_service_role" ON social_wiring.julia_videos_prontos_mensagens
    FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON TABLE social_wiring.julia_videos_prontos_mensagens FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT, INSERT, UPDATE ON TABLE social_wiring.julia_videos_prontos_mensagens TO service_role;
COMMENT ON TABLE social_wiring.julia_videos_prontos_mensagens IS 'tier:org';

-- the `corrigida` status (CHECK widened; NOT VALID + VALIDATE: no long lock on the existing rows)
ALTER TABLE social_wiring.julia_videos_prontos_submissoes
    DROP CONSTRAINT IF EXISTS julia_videos_prontos_submissoes_status_valido;
ALTER TABLE social_wiring.julia_videos_prontos_submissoes
    ADD CONSTRAINT julia_videos_prontos_submissoes_status_valido CHECK (status IN (
        'aguardando', 'incompleto', 'processando', 'concluido', 'parcial', 'falhou', 'no_videos_found', 'ja_publicado',
        'corrigida')) NOT VALID;
ALTER TABLE social_wiring.julia_videos_prontos_submissoes VALIDATE CONSTRAINT julia_videos_prontos_submissoes_status_valido;
