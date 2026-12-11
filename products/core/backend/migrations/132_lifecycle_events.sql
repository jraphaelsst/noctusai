-- 132: append-only lifecycle events for organizations, subscriptions and licenses.
--
-- Why: a business thing that changes state must leave a dated, intent-named
-- row (EOA + measurement-by-design). Before this, `apply_status` only
-- UPDATEd `subscriptions` and logged a line; license grants/revokes and org
-- signup left nothing to count. These events are what the owner's KPIs
-- (signup -> activation -> renewal -> churn) are computed from.
--
-- How: AFTER triggers on the three state tables write the event in the SAME
-- transaction as the state change, whoever made it (webhook, sweep, admin,
-- manual onboarding). One writer, no path can forget.
--
-- Backward-compatible with the previous image: only adds a table + triggers.
SET search_path = public, public;

CREATE TABLE IF NOT EXISTS public.lifecycle_events (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id      UUID NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id   UUID NOT NULL,
    event_type  TEXT NOT NULL,
    from_state  TEXT,
    to_state    TEXT,
    data        JSONB NOT NULL DEFAULT '{}'::jsonb,
    -- Who moved it. A trigger cannot see the HTTP caller, so the writer states it in the
    -- transaction (`SET LOCAL noc.actor_kind/noc.actor_id`); an unstated move is 'system'
    -- (webhook, sweep, scheduler) — never a guess about a person.
    actor_id    UUID,
    actor_kind  TEXT NOT NULL DEFAULT 'system',
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT lifecycle_events_entity_type CHECK (entity_type IN ('organization', 'subscription', 'license')),
    CONSTRAINT lifecycle_events_event_type CHECK (event_type IN (
        'org_created',
        'subscription_created', 'subscription_trial_started', 'subscription_activated',
        'subscription_reactivated', 'subscription_past_due', 'subscription_grace_started',
        'subscription_cancel_scheduled', 'subscription_cancelled', 'subscription_expired',
        'license_granted', 'license_revoked', 'license_expired'
    )),
    CONSTRAINT lifecycle_events_actor_kind CHECK (actor_kind IN ('system', 'user', 'platform_admin')),
    CONSTRAINT lifecycle_events_data_object CHECK (jsonb_typeof(data) = 'object')
);
CREATE INDEX IF NOT EXISTS idx_lifecycle_events_entity ON public.lifecycle_events (entity_type, entity_id, occurred_at);
CREATE INDEX IF NOT EXISTS idx_lifecycle_events_org ON public.lifecycle_events (org_id, occurred_at DESC);
CREATE INDEX IF NOT EXISTS idx_lifecycle_events_type ON public.lifecycle_events (event_type, occurred_at DESC);
COMMENT ON TABLE public.lifecycle_events IS 'tier:platform';

ALTER TABLE public.lifecycle_events ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "service_role_bypass" ON public.lifecycle_events;
CREATE POLICY "service_role_bypass" ON public.lifecycle_events FOR ALL TO service_role USING (true) WITH CHECK (true);
REVOKE ALL ON public.lifecycle_events FROM PUBLIC, anon, authenticated;
GRANT ALL ON public.lifecycle_events TO service_role;

-- Append-only: no UPDATE, no DELETE (TRUNCATE is service-role only).
CREATE OR REPLACE FUNCTION public.lifecycle_events_append_only()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, public, pg_temp
AS $$ BEGIN RAISE EXCEPTION 'lifecycle_events is append-only' USING ERRCODE = 'insufficient_privilege'; END; $$;
REVOKE ALL ON FUNCTION public.lifecycle_events_append_only() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.lifecycle_events_append_only() TO service_role;
DROP TRIGGER IF EXISTS lifecycle_events_append_only ON public.lifecycle_events;
CREATE TRIGGER lifecycle_events_append_only
    BEFORE UPDATE OR DELETE ON public.lifecycle_events
    FOR EACH ROW EXECUTE FUNCTION public.lifecycle_events_append_only();

-- Actor stated by the writer for THIS transaction; absent = 'system'.
CREATE OR REPLACE FUNCTION public.lifecycle_actor_kind() RETURNS TEXT
LANGUAGE sql STABLE SET search_path = pg_catalog, pg_temp
AS $$ SELECT CASE WHEN nullif(current_setting('noc.actor_kind', true), '') IN ('user', 'platform_admin')
                  THEN current_setting('noc.actor_kind', true) ELSE 'system' END $$;
CREATE OR REPLACE FUNCTION public.lifecycle_actor_id() RETURNS UUID
LANGUAGE sql STABLE SET search_path = pg_catalog, pg_temp
AS $$ SELECT CASE WHEN nullif(current_setting('noc.actor_id', true), '') ~ '^[0-9a-fA-F-]{36}$'
                  THEN current_setting('noc.actor_id', true)::uuid ELSE NULL END $$;
REVOKE ALL ON FUNCTION public.lifecycle_actor_kind() FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.lifecycle_actor_id() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.lifecycle_actor_kind() TO service_role;
GRANT EXECUTE ON FUNCTION public.lifecycle_actor_id() TO service_role;

-- The one place a status change gets its intent name.
CREATE OR REPLACE FUNCTION public.lifecycle_subscription_event_type(p_from TEXT, p_to TEXT)
RETURNS TEXT
LANGUAGE sql IMMUTABLE SET search_path = pg_catalog, pg_temp
AS $$
    SELECT CASE
        WHEN p_to = 'trial' THEN 'subscription_trial_started'
        WHEN p_to = 'active' AND p_from IN ('past_due', 'grace') THEN 'subscription_reactivated'
        WHEN p_to = 'active' THEN 'subscription_activated'
        WHEN p_to = 'past_due' THEN 'subscription_past_due'
        WHEN p_to = 'grace' THEN 'subscription_grace_started'
        WHEN p_to = 'canceled' THEN 'subscription_cancelled'
        WHEN p_to = 'expired' THEN 'subscription_expired'
        ELSE NULL
    END
$$;
REVOKE ALL ON FUNCTION public.lifecycle_subscription_event_type(TEXT, TEXT) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.lifecycle_subscription_event_type(TEXT, TEXT) TO service_role;

CREATE OR REPLACE FUNCTION public.lifecycle_record_subscription()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, public, pg_temp
AS $$
DECLARE
    v_type TEXT;
    v_data JSONB := jsonb_build_object(
        'plan_id', NEW.plan_id, 'gateway', NEW.gateway, 'billing_cycle', NEW.billing_cycle,
        'amount_cents', NEW.amount_cents, 'currency', NEW.currency,
        'automation_managed', NEW.automation_managed
    );
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO public.lifecycle_events (org_id, entity_type, entity_id, event_type, from_state, to_state, data, actor_id, actor_kind)
        VALUES (NEW.org_id, 'subscription', NEW.id, 'subscription_created', NULL, NEW.status, v_data, public.lifecycle_actor_id(), public.lifecycle_actor_kind());
        v_type := public.lifecycle_subscription_event_type(NULL, NEW.status);
        IF v_type IS NOT NULL THEN
            INSERT INTO public.lifecycle_events (org_id, entity_type, entity_id, event_type, from_state, to_state, data, actor_id, actor_kind)
            VALUES (NEW.org_id, 'subscription', NEW.id, v_type, NULL, NEW.status, v_data, public.lifecycle_actor_id(), public.lifecycle_actor_kind());
        END IF;
        RETURN NEW;
    END IF;
    IF NEW.status IS DISTINCT FROM OLD.status THEN
        v_type := public.lifecycle_subscription_event_type(OLD.status, NEW.status);
        IF v_type IS NOT NULL THEN
            INSERT INTO public.lifecycle_events (org_id, entity_type, entity_id, event_type, from_state, to_state, data, actor_id, actor_kind)
            VALUES (NEW.org_id, 'subscription', NEW.id, v_type, OLD.status, NEW.status, v_data, public.lifecycle_actor_id(), public.lifecycle_actor_kind());
        END IF;
    END IF;
    IF NEW.cancel_at_period_end IS TRUE AND OLD.cancel_at_period_end IS DISTINCT FROM TRUE THEN
        INSERT INTO public.lifecycle_events (org_id, entity_type, entity_id, event_type, from_state, to_state, data, actor_id, actor_kind)
        VALUES (NEW.org_id, 'subscription', NEW.id, 'subscription_cancel_scheduled', NEW.status, NEW.status, v_data, public.lifecycle_actor_id(), public.lifecycle_actor_kind());
    END IF;
    RETURN NEW;
END; $$;
REVOKE ALL ON FUNCTION public.lifecycle_record_subscription() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.lifecycle_record_subscription() TO service_role;
DROP TRIGGER IF EXISTS lifecycle_subscriptions ON public.subscriptions;
CREATE TRIGGER lifecycle_subscriptions
    AFTER INSERT OR UPDATE OF status, cancel_at_period_end ON public.subscriptions
    FOR EACH ROW EXECUTE FUNCTION public.lifecycle_record_subscription();

CREATE OR REPLACE FUNCTION public.lifecycle_record_license()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, public, pg_temp
AS $$
DECLARE
    v_data JSONB := jsonb_build_object(
        'product_id', NEW.product_id, 'source', NEW.source, 'subscription_id', NEW.subscription_id
    );
BEGIN
    IF TG_OP = 'INSERT' THEN
        IF NEW.status = 'active' THEN
            INSERT INTO public.lifecycle_events (org_id, entity_type, entity_id, event_type, from_state, to_state, data, actor_id, actor_kind)
            VALUES (NEW.org_id, 'license', NEW.id, 'license_granted', NULL, NEW.status, v_data, public.lifecycle_actor_id(), public.lifecycle_actor_kind());
        END IF;
        RETURN NEW;
    END IF;
    IF NEW.status IS DISTINCT FROM OLD.status THEN
        IF NEW.status = 'active' THEN
            INSERT INTO public.lifecycle_events (org_id, entity_type, entity_id, event_type, from_state, to_state, data, actor_id, actor_kind)
            VALUES (NEW.org_id, 'license', NEW.id, 'license_granted', OLD.status, NEW.status, v_data, public.lifecycle_actor_id(), public.lifecycle_actor_kind());
        ELSIF NEW.status = 'revoked' THEN
            INSERT INTO public.lifecycle_events (org_id, entity_type, entity_id, event_type, from_state, to_state, data, actor_id, actor_kind)
            VALUES (NEW.org_id, 'license', NEW.id, 'license_revoked', OLD.status, NEW.status, v_data, public.lifecycle_actor_id(), public.lifecycle_actor_kind());
        ELSIF NEW.status = 'expired' THEN
            INSERT INTO public.lifecycle_events (org_id, entity_type, entity_id, event_type, from_state, to_state, data, actor_id, actor_kind)
            VALUES (NEW.org_id, 'license', NEW.id, 'license_expired', OLD.status, NEW.status, v_data, public.lifecycle_actor_id(), public.lifecycle_actor_kind());
        END IF;
    END IF;
    RETURN NEW;
END; $$;
REVOKE ALL ON FUNCTION public.lifecycle_record_license() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.lifecycle_record_license() TO service_role;
DROP TRIGGER IF EXISTS lifecycle_licenses ON public.licenses;
CREATE TRIGGER lifecycle_licenses
    AFTER INSERT OR UPDATE OF status ON public.licenses
    FOR EACH ROW EXECUTE FUNCTION public.lifecycle_record_license();

CREATE OR REPLACE FUNCTION public.lifecycle_record_organization()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, public, pg_temp
AS $$
BEGIN
    INSERT INTO public.lifecycle_events (org_id, entity_type, entity_id, event_type, from_state, to_state, data, actor_id, actor_kind)
    VALUES (NEW.id, 'organization', NEW.id, 'org_created', NULL, NULL,
            jsonb_build_object('category', NEW.category), public.lifecycle_actor_id(), public.lifecycle_actor_kind());
    RETURN NEW;
END; $$;
REVOKE ALL ON FUNCTION public.lifecycle_record_organization() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.lifecycle_record_organization() TO service_role;
DROP TRIGGER IF EXISTS lifecycle_organizations ON public.organizations;
CREATE TRIGGER lifecycle_organizations
    AFTER INSERT ON public.organizations
    FOR EACH ROW EXECUTE FUNCTION public.lifecycle_record_organization();
