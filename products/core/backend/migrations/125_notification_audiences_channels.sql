-- Migration: 125_notification_audiences_channels
-- Schema: public (core)
-- Project: noc-notif-recipient-channels (owner request 2026-11-30).
--
-- WHAT: notifications are split by AUDIENCE and the recipient list carries per-audience channels.
--   * public.notification_kinds.audiencia — 'cliente' (the client org's notices: One Consultoria's leads, conflicts,
--     videos) | 'interno' (NoctusAI platform/ops notices). DATA on the catalog: each product declares it in code
--     (`NotificationKind.audiencia`, required) and the startup upsert writes it. NULL only until the new images upsert.
--   * public.notification_owner_recipients becomes the ONE shared recipient list for both audiences:
--       email (optional, lower-case, unique), numero now optional (CHECK: at least one of numero / email),
--       canais_cliente TEXT[] ⊆ {whatsapp, email}, canais_interno TEXT[] ⊆ {email} — an internal notice NEVER goes by
--       WhatsApp, not even to the owner (owner rule; enforced here, in the seed catalog and at send time).
--     The rows that exist before this migration get the owner's defaults through the ADD COLUMN default (no UPDATE, so
--     no actor is needed): client notices by WhatsApp, internal notices by e-mail. New rows default to no channel.
--   * Every change of e-mail or channels is an event (EOA): notification_owner_recipient_events gains 'email_alterado'
--     and 'canais_alterados' (+ `audiencia` and `canais` columns saying which audience changed to what — never an
--     address). The SECURITY DEFINER trigger stays the only writer, in the same transaction as the change.
--   * public.notification_recipient_kind_canais (tier:platform, service-only) — the per-KIND choice: recipient × kind ×
--     channel, overriding the person's audience default for that one kind (core "Notificações" → each kind → "Quem
--     recebe"). Empty at deploy, so nothing anyone receives changes until the owner toggles one. Guards: the kind must
--     exist on the catalog, an `interno` kind never WhatsApp; set/clear are events 'canais_tipo_alterados' /
--     'canais_tipo_padrao' (definer trigger, same transaction); clearing goes through restaurar_canais_tipo_destinatario.
--   * Backfill: the owner's e-mail is copied from social-wiring's notification roster when a core recipient's number
--     matches an active roster row that has an e-mail (no address in this file; nil-UUID actor = "migration", like 121).
--     Guarded: no social_wiring table ⇒ no-op; a number with two different roster e-mails ⇒ left empty (ambiguous).
-- Additive for the previous images: they select/insert numero + nome only (numero stays E.164-checked + unique).
-- Re-runnable: IF NOT EXISTS / CREATE OR REPLACE / DROP-then-ADD constraint.
SET search_path = public, public;
SET lock_timeout = '5s';

-- ---------------------------------------------------------------------------
-- Catalog: the audience of each kind
-- ---------------------------------------------------------------------------
ALTER TABLE public.notification_kinds ADD COLUMN IF NOT EXISTS audiencia TEXT;
ALTER TABLE public.notification_kinds DROP CONSTRAINT IF EXISTS notification_kinds_audiencia_check;
ALTER TABLE public.notification_kinds ADD CONSTRAINT notification_kinds_audiencia_check
    CHECK (audiencia IS NULL OR audiencia IN ('cliente', 'interno'));

-- ---------------------------------------------------------------------------
-- Recipients: e-mail + per-audience channels
-- ---------------------------------------------------------------------------
ALTER TABLE public.notification_owner_recipients ADD COLUMN IF NOT EXISTS email TEXT;
ALTER TABLE public.notification_owner_recipients
    ADD COLUMN IF NOT EXISTS canais_cliente TEXT[] NOT NULL DEFAULT ARRAY['whatsapp']::TEXT[];
ALTER TABLE public.notification_owner_recipients
    ADD COLUMN IF NOT EXISTS canais_interno TEXT[] NOT NULL DEFAULT ARRAY['email']::TEXT[];
-- Existing rows keep the owner's defaults above; a recipient added from now on starts with no channel chosen.
ALTER TABLE public.notification_owner_recipients ALTER COLUMN canais_cliente SET DEFAULT ARRAY[]::TEXT[];
ALTER TABLE public.notification_owner_recipients ALTER COLUMN canais_interno SET DEFAULT ARRAY[]::TEXT[];
ALTER TABLE public.notification_owner_recipients ALTER COLUMN numero DROP NOT NULL;

ALTER TABLE public.notification_owner_recipients DROP CONSTRAINT IF EXISTS notification_owner_recipients_email_check;
ALTER TABLE public.notification_owner_recipients ADD CONSTRAINT notification_owner_recipients_email_check
    CHECK (email IS NULL OR (email = lower(email) AND email ~ '^[^@\s]+@[^@\s]+\.[^@\s]+$'
                             AND length(email) <= 254));
ALTER TABLE public.notification_owner_recipients DROP CONSTRAINT IF EXISTS notification_owner_recipients_contato_check;
ALTER TABLE public.notification_owner_recipients ADD CONSTRAINT notification_owner_recipients_contato_check
    CHECK (numero IS NOT NULL OR email IS NOT NULL);
ALTER TABLE public.notification_owner_recipients DROP CONSTRAINT IF EXISTS notification_owner_recipients_canais_cliente_check;
ALTER TABLE public.notification_owner_recipients ADD CONSTRAINT notification_owner_recipients_canais_cliente_check
    CHECK (canais_cliente <@ ARRAY['whatsapp', 'email']::TEXT[]);
-- Internal (NoctusAI) notices: e-mail only — never WhatsApp.
ALTER TABLE public.notification_owner_recipients DROP CONSTRAINT IF EXISTS notification_owner_recipients_canais_interno_check;
ALTER TABLE public.notification_owner_recipients ADD CONSTRAINT notification_owner_recipients_canais_interno_check
    CHECK (canais_interno <@ ARRAY['email']::TEXT[]);
CREATE UNIQUE INDEX IF NOT EXISTS notification_owner_recipients_email_key
    ON public.notification_owner_recipients (email) WHERE email IS NOT NULL;

-- ---------------------------------------------------------------------------
-- Events: e-mail and channel changes (which audience → which channels; never an address)
-- ---------------------------------------------------------------------------
ALTER TABLE public.notification_owner_recipient_events ADD COLUMN IF NOT EXISTS audiencia TEXT;
ALTER TABLE public.notification_owner_recipient_events ADD COLUMN IF NOT EXISTS canais TEXT[];
ALTER TABLE public.notification_owner_recipient_events ADD COLUMN IF NOT EXISTS product TEXT;
ALTER TABLE public.notification_owner_recipient_events ADD COLUMN IF NOT EXISTS kind TEXT;
ALTER TABLE public.notification_owner_recipient_events DROP CONSTRAINT IF EXISTS notification_owner_recipient_events_evento_check;
ALTER TABLE public.notification_owner_recipient_events ADD CONSTRAINT notification_owner_recipient_events_evento_check
    CHECK (evento IN ('adicionado', 'ativado', 'desativado', 'renomeado', 'removido', 'email_alterado',
                      'canais_alterados', 'canais_tipo_alterados', 'canais_tipo_padrao'));
-- an audience-default change names the audience and the new channels
ALTER TABLE public.notification_owner_recipient_events DROP CONSTRAINT IF EXISTS notification_owner_recipient_events_audiencia_check;
ALTER TABLE public.notification_owner_recipient_events ADD CONSTRAINT notification_owner_recipient_events_audiencia_check
    CHECK ((evento = 'canais_alterados') = (audiencia IS NOT NULL)
           AND (evento <> 'canais_alterados' OR canais IS NOT NULL)
           AND (audiencia IS NULL OR audiencia IN ('cliente', 'interno')));
-- a per-kind change names the product + kind and (when set, not cleared) the new channels
ALTER TABLE public.notification_owner_recipient_events DROP CONSTRAINT IF EXISTS notification_owner_recipient_events_tipo_check;
ALTER TABLE public.notification_owner_recipient_events ADD CONSTRAINT notification_owner_recipient_events_tipo_check
    CHECK ((evento IN ('canais_tipo_alterados', 'canais_tipo_padrao')) = (product IS NOT NULL AND kind IS NOT NULL)
           AND (evento <> 'canais_tipo_alterados' OR canais IS NOT NULL)
           AND (evento <> 'canais_tipo_padrao' OR canais IS NULL)
           AND (canais IS NULL OR evento IN ('canais_alterados', 'canais_tipo_alterados')));

CREATE OR REPLACE FUNCTION public.notification_owner_recipients_record_event()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, public
AS $$
DECLARE
    v_ator UUID;
BEGIN
    IF TG_OP = 'DELETE' THEN
        -- only the RPC deletes: it sets the actor transaction-locally; a session-level SET is never read elsewhere
        v_ator := NULLIF(pg_catalog.current_setting('noc.ator', true), '')::uuid;
        IF v_ator IS NULL THEN
            RAISE EXCEPTION 'notification_owner_recipients: delete is only allowed through remover_destinatario_dono';
        END IF;
    ELSE
        v_ator := NEW.alterado_por;
    END IF;
    IF TG_OP = 'INSERT' THEN
        INSERT INTO public.notification_owner_recipient_events (recipient_id, evento, ator)
        VALUES (NEW.id, 'adicionado', v_ator);
        -- the channels a new recipient starts with are part of "who receives what": recorded too
        IF cardinality(NEW.canais_cliente) > 0 THEN
            INSERT INTO public.notification_owner_recipient_events (recipient_id, evento, ator, audiencia, canais)
            VALUES (NEW.id, 'canais_alterados', v_ator, 'cliente', NEW.canais_cliente);
        END IF;
        IF cardinality(NEW.canais_interno) > 0 THEN
            INSERT INTO public.notification_owner_recipient_events (recipient_id, evento, ator, audiencia, canais)
            VALUES (NEW.id, 'canais_alterados', v_ator, 'interno', NEW.canais_interno);
        END IF;
        RETURN NEW;
    ELSIF TG_OP = 'UPDATE' THEN
        IF NEW.ativo IS DISTINCT FROM OLD.ativo THEN
            INSERT INTO public.notification_owner_recipient_events (recipient_id, evento, ator)
            VALUES (NEW.id, CASE WHEN NEW.ativo THEN 'ativado' ELSE 'desativado' END, v_ator);
        END IF;
        IF NEW.nome IS DISTINCT FROM OLD.nome THEN
            INSERT INTO public.notification_owner_recipient_events (recipient_id, evento, ator)
            VALUES (NEW.id, 'renomeado', v_ator);
        END IF;
        IF NEW.email IS DISTINCT FROM OLD.email THEN
            INSERT INTO public.notification_owner_recipient_events (recipient_id, evento, ator)
            VALUES (NEW.id, 'email_alterado', v_ator);
        END IF;
        IF NEW.canais_cliente IS DISTINCT FROM OLD.canais_cliente THEN
            INSERT INTO public.notification_owner_recipient_events (recipient_id, evento, ator, audiencia, canais)
            VALUES (NEW.id, 'canais_alterados', v_ator, 'cliente', NEW.canais_cliente);
        END IF;
        IF NEW.canais_interno IS DISTINCT FROM OLD.canais_interno THEN
            INSERT INTO public.notification_owner_recipient_events (recipient_id, evento, ator, audiencia, canais)
            VALUES (NEW.id, 'canais_alterados', v_ator, 'interno', NEW.canais_interno);
        END IF;
        RETURN NEW;
    END IF;
    INSERT INTO public.notification_owner_recipient_events (recipient_id, evento, ator)
    VALUES (OLD.id, 'removido', v_ator);
    RETURN OLD;
END; $$;
REVOKE EXECUTE ON FUNCTION public.notification_owner_recipients_record_event()
    FROM PUBLIC, anon, authenticated, service_role;

-- ---------------------------------------------------------------------------
-- Per-kind choices: recipient × kind × channel (the owner's toggles on each kind of the "Notificações" page)
-- ---------------------------------------------------------------------------
-- A row says "for THIS kind, this person receives exactly these channels" and overrides the person's audience
-- default (canais_cliente / canais_interno). No row ⇒ the audience default applies, so nothing here changes what
-- anyone receives at deploy time. An internal kind can never be chosen for WhatsApp (guard below); a kind must exist
-- on the catalog. Every set/clear is an event (EOA, same transaction, definer trigger): 'canais_tipo_alterados'
-- (product + kind + the new channels) / 'canais_tipo_padrao' (back to the audience default).
CREATE TABLE IF NOT EXISTS public.notification_recipient_kind_canais (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    recipient_id  UUID NOT NULL REFERENCES public.notification_owner_recipients (id) ON DELETE CASCADE,
    product       TEXT NOT NULL CHECK (length(product) BETWEEN 1 AND 100),
    kind          TEXT NOT NULL CHECK (kind ~ '^[a-z0-9_]{1,80}$'),
    canais        TEXT[] NOT NULL CONSTRAINT notification_recipient_kind_canais_canais_check
                      CHECK (canais <@ ARRAY['whatsapp', 'email']::TEXT[]),
    alterado_por  UUID NOT NULL,
    alterado_em   TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT notification_recipient_kind_canais_key UNIQUE (recipient_id, product, kind)
);
-- Per-kind channel choices of the shared notification recipients (ids + channel names, no addresses). Platform only.
COMMENT ON TABLE public.notification_recipient_kind_canais IS 'tier:platform';

-- Row guard: the kind exists on the catalog, an internal kind is never WhatsApp, the key is immutable, and every
-- update restamps who/when (so an unchanged row never blames the previous admin).
CREATE OR REPLACE FUNCTION public.notification_recipient_kind_canais_guard()
RETURNS TRIGGER
LANGUAGE plpgsql SET search_path = pg_catalog, public
AS $$
DECLARE
    v_audiencia TEXT;
BEGIN
    IF TG_OP = 'UPDATE' THEN
        IF (NEW.recipient_id, NEW.product, NEW.kind) IS DISTINCT FROM (OLD.recipient_id, OLD.product, OLD.kind) THEN
            RAISE EXCEPTION 'notification_recipient_kind_canais_guard: recipient/product/kind are immutable';
        END IF;
        IF NEW.alterado_em IS NOT DISTINCT FROM OLD.alterado_em THEN
            RAISE EXCEPTION 'notification_recipient_kind_canais_guard: every update must restamp alterado_em and alterado_por';
        END IF;
    END IF;
    SELECT k.audiencia INTO v_audiencia FROM public.notification_kinds k
    WHERE k.product = NEW.product AND k.kind = NEW.kind;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'notification_recipient_kind_canais_guard: % / % is not a declared notification kind',
            NEW.product, NEW.kind;
    END IF;
    IF v_audiencia = 'interno' AND 'whatsapp' = ANY (NEW.canais) THEN
        RAISE EXCEPTION 'notification_recipient_kind_canais_guard: an internal (NoctusAI) notice never goes by WhatsApp';
    END IF;
    RETURN NEW;
END; $$;
DROP TRIGGER IF EXISTS notification_recipient_kind_canais_guard ON public.notification_recipient_kind_canais;
CREATE TRIGGER notification_recipient_kind_canais_guard
    BEFORE INSERT OR UPDATE ON public.notification_recipient_kind_canais
    FOR EACH ROW EXECUTE FUNCTION public.notification_recipient_kind_canais_guard();

-- The ONLY writer of the per-kind events. SECURITY DEFINER so that service_role needs no INSERT grant on the events.
CREATE OR REPLACE FUNCTION public.notification_recipient_kind_canais_record_event()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, public
AS $$
DECLARE
    v_ator UUID;
BEGIN
    IF TG_OP = 'DELETE' THEN
        -- only the RPCs delete (restaurar_canais_tipo_destinatario, or remover_destinatario_dono's cascade): both set
        -- the actor transaction-locally
        v_ator := NULLIF(pg_catalog.current_setting('noc.ator', true), '')::uuid;
        IF v_ator IS NULL THEN
            RAISE EXCEPTION 'notification_recipient_kind_canais_record_event: delete is only allowed through restaurar_canais_tipo_destinatario';
        END IF;
        INSERT INTO public.notification_owner_recipient_events (recipient_id, evento, ator, product, kind)
        VALUES (OLD.recipient_id, 'canais_tipo_padrao', v_ator, OLD.product, OLD.kind);
        RETURN OLD;
    END IF;
    IF TG_OP = 'UPDATE' AND NEW.canais IS NOT DISTINCT FROM OLD.canais THEN
        RETURN NEW;
    END IF;
    INSERT INTO public.notification_owner_recipient_events (recipient_id, evento, ator, product, kind, canais)
    VALUES (NEW.recipient_id, 'canais_tipo_alterados', NEW.alterado_por, NEW.product, NEW.kind, NEW.canais);
    RETURN NEW;
END; $$;
REVOKE EXECUTE ON FUNCTION public.notification_recipient_kind_canais_record_event()
    FROM PUBLIC, anon, authenticated, service_role;
DROP TRIGGER IF EXISTS notification_recipient_kind_canais_event ON public.notification_recipient_kind_canais;
CREATE TRIGGER notification_recipient_kind_canais_event
    AFTER INSERT OR UPDATE OR DELETE ON public.notification_recipient_kind_canais
    FOR EACH ROW EXECUTE FUNCTION public.notification_recipient_kind_canais_record_event();
DROP TRIGGER IF EXISTS notification_recipient_kind_canais_no_truncate ON public.notification_recipient_kind_canais;
CREATE TRIGGER notification_recipient_kind_canais_no_truncate
    BEFORE TRUNCATE ON public.notification_recipient_kind_canais
    FOR EACH STATEMENT EXECUTE FUNCTION public.notification_owner_recipient_events_append_only();

-- "Back to the audience default" for one person × kind, in ONE transaction with the actor passed through.
CREATE OR REPLACE FUNCTION public.restaurar_canais_tipo_destinatario(
    p_recipient UUID, p_product TEXT, p_kind TEXT, p_ator UUID)
RETURNS UUID
LANGUAGE plpgsql SET search_path = public
AS $$
DECLARE
    v_id UUID;
BEGIN
    IF p_ator IS NULL THEN
        RAISE EXCEPTION 'restaurar_canais_tipo_destinatario requires the acting admin (p_ator)';
    END IF;
    PERFORM set_config('noc.ator', p_ator::text, true);
    DELETE FROM public.notification_recipient_kind_canais
    WHERE recipient_id = p_recipient AND product = p_product AND kind = p_kind
    RETURNING id INTO v_id;
    RETURN v_id;
END; $$;
REVOKE EXECUTE ON FUNCTION public.restaurar_canais_tipo_destinatario(UUID, TEXT, TEXT, UUID)
    FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.restaurar_canais_tipo_destinatario(UUID, TEXT, TEXT, UUID) TO service_role;

ALTER TABLE public.notification_recipient_kind_canais ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.notification_recipient_kind_canais FROM PUBLIC, anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.notification_recipient_kind_canais TO service_role;
DROP POLICY IF EXISTS "service_role_bypass" ON public.notification_recipient_kind_canais;
CREATE POLICY "service_role_bypass" ON public.notification_recipient_kind_canais
    FOR ALL TO service_role USING (true) WITH CHECK (true);

-- ---------------------------------------------------------------------------
-- Backfill the owner's e-mail from social-wiring's roster (guarded; no address in this file)
-- ---------------------------------------------------------------------------
DO $$
BEGIN
    IF to_regclass('social_wiring.notification_recipients') IS NULL THEN
        RETURN;
    END IF;
    EXECUTE $q$
        WITH roster AS (
            SELECT regexp_replace(whatsapp_number, '[^0-9]', '', 'g') AS digitos,
                   lower(btrim(email)) AS email
            FROM social_wiring.notification_recipients
            WHERE is_active AND whatsapp_number IS NOT NULL AND email IS NOT NULL AND btrim(email) <> ''
        ), unico AS (
            SELECT digitos, min(email) AS email FROM roster GROUP BY digitos HAVING count(DISTINCT email) = 1
        )
        UPDATE public.notification_owner_recipients r
        SET email = u.email,
            alterado_por = '00000000-0000-0000-0000-000000000000'::uuid,
            alterado_em = now()
        FROM unico u
        WHERE r.email IS NULL
          AND regexp_replace(r.numero, '[^0-9]', '', 'g') = u.digitos
          AND u.email ~ '^[^@\s]+@[^@\s]+\.[^@\s]+$'
          AND NOT EXISTS (SELECT 1 FROM public.notification_owner_recipients o WHERE o.email = u.email)
    $q$;
END $$;
