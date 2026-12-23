-- 445 — social-wiring: the sócio-event subject guard names itself as the violated constraint.
--
-- 443 replaced empresa_eventos' foreign keys with the BEFORE INSERT trigger empresa_eventos_sujeito_existe (history must
-- survive a later delete of the company or person). Its RAISE carried ERRCODE foreign_key_violation but no CONSTRAINT, so
-- the error's constraint name was empty: the guard fired, but nothing reading the error (the db_guards probes
-- sw443.eventos.empresa_fk / cliente_fk, PostgREST's error payload) could tell WHICH guard refused. Every other trigger
-- guard in this product names itself (`USING ERRCODE = ..., CONSTRAINT = '<guard>'`, e.g. the lais_* triggers); this
-- brings the 443 function to the same shape. Behaviour is unchanged: same checks, same SQLSTATE, same message.
-- Found at the cut-47 predeploy (2026-12-23): both probes answered `ambiguous: refused by an unexpected constraint`.
-- Measures: none new (a guard's refusal is not a domain event).
-- Access: unchanged (service-role only; REVOKE re-asserted). Safe order: any (function body only, idempotent).

CREATE OR REPLACE FUNCTION social_wiring.empresa_eventos_sujeito_existe() RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, social_wiring, pg_temp
AS $fn$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM social_wiring.empresas e WHERE e.id = NEW.empresa_id) THEN
        RAISE EXCEPTION 'empresa_eventos_sujeito_existe: company % does not exist', NEW.empresa_id
            USING ERRCODE = 'foreign_key_violation', CONSTRAINT = 'empresa_eventos_sujeito_existe';
    END IF;
    IF NEW.cliente_id IS NOT NULL
       AND NOT EXISTS (SELECT 1 FROM social_wiring.clientes c WHERE c.id = NEW.cliente_id) THEN
        RAISE EXCEPTION 'empresa_eventos_sujeito_existe: person % does not exist', NEW.cliente_id
            USING ERRCODE = 'foreign_key_violation', CONSTRAINT = 'empresa_eventos_sujeito_existe';
    END IF;
    RETURN NEW;
END;
$fn$;
REVOKE ALL ON FUNCTION social_wiring.empresa_eventos_sujeito_existe() FROM PUBLIC, anon, authenticated;
