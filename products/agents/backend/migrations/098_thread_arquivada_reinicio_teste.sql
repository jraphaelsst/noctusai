-- 098_thread_arquivada_reinicio_teste.sql -- a test conversation can be restarted: the old thread is ARCHIVED, the next inbound opens a fresh one.
--
-- Why: the evaluation-mode test number kept landing in a dead thread (paused by a handoff, or concluded by Julia), and the only way out was
-- a database edit. "Reiniciar teste" (platform admin, allow-listed numbers only) archives the number's current thread (conversations.status
-- 'arquivada', an existing CHECK value; nothing is deleted) and records the participant's close as an immutable event (thread_participante_eventos,
-- motivo 'teste_reiniciado'). The thread lookup (find_thread) now reads ACTIVE threads only, so the lead's next message finds none and opens a new one.
--
-- The one-thread-per-channel-identity unique index (035) must therefore stop counting an archived thread: it becomes the same index restricted to
-- status = 'ativa'. Until now every thread was 'ativa', so the new index holds exactly the same rows. Also a partial index on the contact phone for the
-- test-conversations panel (look a number up across orgs). Forward-only, idempotent; create-before-drop so a uniqueness guarantee never lapses.

SET search_path = agents, public;

CREATE UNIQUE INDEX IF NOT EXISTS uq_agents_threads_channel_ativa
    ON agents.conversations (org_id, channel, channel_ref)
    WHERE tipo = 'thread_lead' AND status = 'ativa';

DROP INDEX IF EXISTS agents.uq_agents_threads_channel;

CREATE INDEX IF NOT EXISTS idx_agents_conversations_thread_phone
    ON agents.conversations ((contact ->> 'phone_e164'))
    WHERE tipo = 'thread_lead';
