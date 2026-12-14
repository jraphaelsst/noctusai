-- ============================================================================
-- Migration 026 -- Assistant: platform grants are held PER AGENT, not per org (EXPAND step; KB § PATTERNS/backend/platform-grants.md)
--
-- 023 gave `agent_grants` the key (org_id, provider) with provider='agents': ONE row per org. Granting a second agent (Bia)
-- to the same org therefore replaced the owner-line WhatsApp assistant's grant (logged `rotacionado`), and revoking either
-- agent deleted whichever row was there. The control plane (`agents`) already allows one live grant per (org, agent, product).
--
-- This file is the EXPAND half (backward-compatible with the previous image, which keeps upserting on (org_id, provider)):
--   * `agent_key`            a NULLABLE column + a unique index on (org_id, provider, agent_key); the per-agent store upserts on it.
--   * backfill               agent_key := metadata->>'agent_key'; the migration RAISES (and rolls back) if any row has none.
--   * `sync_agent_key` (BEFORE INSERT/UPDATE) fills agent_key from metadata for a write that omits it (the previous image),
--                            so no row is ever invisible to the per-agent reader.
--   * events                 `agent_key` already recorded; now it is the COLUMN, an agent change is its OWN event
--                            (`agente_alterado`, with `agent_key_anterior`), never `rotacionado`.
-- NOT here (the CONTRACT half, a LATER deploy, once no previous image runs): drop the legacy PRIMARY KEY (org_id, provider)
-- and set agent_key NOT NULL. Until then the legacy key still refuses a SECOND agent's row for an org (23505 -> the receiver's
-- 500 `grant_store_failed`): loud, never an overwrite.
-- Forward-only + idempotent (re-apply safe).
-- ============================================================================
SET search_path = assistant, public;
SET lock_timeout = '5s';

-- ----- the column + backfill (refuses a row it cannot key) -------------------------------------------------------------------
ALTER TABLE assistant.agent_grants ADD COLUMN IF NOT EXISTS agent_key text;

DO $$
DECLARE
    v_missing integer;
BEGIN
    UPDATE assistant.agent_grants
       SET agent_key = NULLIF(btrim(metadata ->> 'agent_key'), '')
     WHERE agent_key IS NULL;
    SELECT count(*) INTO v_missing FROM assistant.agent_grants WHERE agent_key IS NULL;
    IF v_missing > 0 THEN
        RAISE EXCEPTION 'agent_grants backfill: % row(s) have no metadata->>agent_key; fix them by hand before applying 026', v_missing;
    END IF;
END;
$$;

CREATE UNIQUE INDEX IF NOT EXISTS agent_grants_org_provider_agent_key_uq
    ON assistant.agent_grants (org_id, provider, agent_key);

-- ----- keep the column in step with metadata for a write that omits it (the previous image) -------------------------------------
CREATE OR REPLACE FUNCTION assistant.sync_agent_grant_agent_key()
RETURNS TRIGGER
LANGUAGE plpgsql SET search_path = assistant, public
AS $$
BEGIN
    NEW.agent_key := COALESCE(NEW.agent_key, NULLIF(btrim(NEW.metadata ->> 'agent_key'), ''));
    RETURN NEW;
END;
$$;
DROP TRIGGER IF EXISTS sync_agent_grant_agent_key ON assistant.agent_grants;
CREATE TRIGGER sync_agent_grant_agent_key
    BEFORE INSERT OR UPDATE ON assistant.agent_grants
    FOR EACH ROW EXECUTE FUNCTION assistant.sync_agent_grant_agent_key();

-- ----- events: an agent change is its own event ------------------------------------------------------------------------------
ALTER TABLE assistant.agent_grants_eventos ADD COLUMN IF NOT EXISTS agent_key_anterior text;   -- non-secret: the agent it was before
ALTER TABLE assistant.agent_grants_eventos DROP CONSTRAINT IF EXISTS agent_grants_eventos_event_type_check;
ALTER TABLE assistant.agent_grants_eventos
    ADD CONSTRAINT agent_grants_eventos_event_type_check
    CHECK (event_type IN ('concedido', 'rotacionado', 'revogado', 'agente_alterado'));

CREATE OR REPLACE FUNCTION assistant.registrar_agent_grant_evento()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = assistant, public
AS $$
DECLARE
    v_type text;
    v_prev text;
    v_row  assistant.agent_grants;
BEGIN
    IF TG_OP = 'INSERT' THEN
        v_type := 'concedido'; v_row := NEW;
    ELSIF TG_OP = 'DELETE' THEN
        v_type := 'revogado'; v_row := OLD;
    ELSIF OLD.agent_key IS NOT NULL AND NEW.agent_key IS DISTINCT FROM OLD.agent_key THEN
        v_type := 'agente_alterado'; v_row := NEW; v_prev := OLD.agent_key;   -- the row now belongs to ANOTHER agent
    ELSIF NEW.encrypted_tokens IS DISTINCT FROM OLD.encrypted_tokens THEN
        v_type := 'rotacionado'; v_row := NEW;      -- the SAME agent's credential was replaced
    ELSE
        RETURN NEW;                                  -- metadata-only touch (incl. the 026 backfill): nothing the owner measures
    END IF;

    INSERT INTO assistant.agent_grants_eventos (org_id, event_type, agent_key, agent_key_anterior, grant_id, token_prefix)
    VALUES (v_row.org_id, v_type, COALESCE(v_row.agent_key, v_row.metadata ->> 'agent_key'), v_prev,
            v_row.metadata ->> 'grant_id', v_row.metadata ->> 'token_prefix');
    IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
    RETURN NEW;
END;
$$;
REVOKE ALL ON FUNCTION assistant.registrar_agent_grant_evento() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION assistant.registrar_agent_grant_evento() TO service_role;
