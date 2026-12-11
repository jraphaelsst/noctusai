"""Core 132 (`lifecycle_events`) on the REAL core chain on PGlite.

The triggers are the single writer of org / subscription / license lifecycle events, so the
behaviour is proven where it lives: replay the whole core chain, then drive the state tables
the way billing does (status moves, a scheduled cancel, a license grant and revoke) and assert
ONE event per transition, in the same transaction, and that the log cannot be edited.
"""
from __future__ import annotations

from tools.noctus.dev import migration_replay as mr
from tools.noctus.dev import verify_db_guards as vdg
from settings import REPO_ROOT
import re
from pathlib import Path

_FIXTURE = "core-132-lifecycle-scenario"
_SENT = re.compile(r"NOC_PROBE:(\w+):")

_SCENARIO_SQL = """
DO $$
DECLARE
  v_org uuid := gen_random_uuid();
  v_plan uuid := gen_random_uuid();
  v_prod uuid;
  v_sub uuid := gen_random_uuid();
  v_sub2 uuid := gen_random_uuid();
  v_lic uuid := gen_random_uuid();
  v_n int;
  v_types text[];
BEGIN
  SELECT id INTO v_prod FROM public.products ORDER BY slug LIMIT 1;
  INSERT INTO public.organizations (id, nome, slug) VALUES (v_org, 'Cliente', 'lc-' || v_org);
  SELECT count(*) INTO v_n FROM public.lifecycle_events WHERE entity_type='organization' AND entity_id=v_org AND event_type='org_created';
  IF v_n <> 1 THEN RAISE EXCEPTION 'org_created expected once, got %', v_n; END IF;

  INSERT INTO public.plans (id, nome, slug, product_id) VALUES (v_plan, 'Plano', 'lc-' || v_plan, v_prod);
  INSERT INTO public.subscriptions (id, org_id, plan_id, status, gateway, automation_managed)
    VALUES (v_sub, v_org, v_plan, 'incomplete', 'manual', true);
  UPDATE public.subscriptions SET status = 'trial' WHERE id = v_sub;
  UPDATE public.subscriptions SET status = 'active' WHERE id = v_sub;
  UPDATE public.subscriptions SET status = 'past_due' WHERE id = v_sub;
  UPDATE public.subscriptions SET status = 'grace' WHERE id = v_sub;
  UPDATE public.subscriptions SET status = 'active' WHERE id = v_sub;      -- paid again -> reactivated
  UPDATE public.subscriptions SET updated_at = now() WHERE id = v_sub;     -- no status move -> no event
  UPDATE public.subscriptions SET status = 'canceled' WHERE id = v_sub;

  SELECT array_agg(event_type ORDER BY occurred_at, id) INTO v_types FROM public.lifecycle_events
   WHERE entity_type='subscription' AND entity_id=v_sub;
  IF (SELECT count(*) FROM public.lifecycle_events WHERE entity_type='subscription' AND entity_id=v_sub) <> 7 THEN
    RAISE EXCEPTION 'subscription events expected 7, got % (%)',
      (SELECT count(*) FROM public.lifecycle_events WHERE entity_type='subscription' AND entity_id=v_sub), v_types;
  END IF;
  IF (SELECT count(DISTINCT event_type) FROM public.lifecycle_events WHERE entity_type='subscription' AND entity_id=v_sub) <> 7 THEN
    RAISE EXCEPTION 'expected 7 distinct subscription event types, got %', v_types;
  END IF;
  IF (SELECT count(*) FROM public.lifecycle_events WHERE entity_type='subscription' AND entity_id=v_sub
        AND event_type='subscription_activated') <> 1 THEN
    RAISE EXCEPTION 'activated expected once (the second active is a reactivation): %', v_types;
  END IF;

  INSERT INTO public.subscriptions (id, org_id, plan_id, status, gateway, automation_managed)
    VALUES (v_sub2, v_org, v_plan, 'active', 'stripe', true);
  UPDATE public.subscriptions SET cancel_at_period_end = true WHERE id = v_sub2;
  UPDATE public.subscriptions SET cancel_at_period_end = true WHERE id = v_sub2;  -- idempotent re-write
  IF (SELECT count(*) FROM public.lifecycle_events WHERE entity_id=v_sub2 AND event_type='subscription_cancel_scheduled') <> 1 THEN
    RAISE EXCEPTION 'cancel_scheduled expected once';
  END IF;
  UPDATE public.subscriptions SET status = 'expired' WHERE id = v_sub2;
  IF (SELECT count(*) FROM public.lifecycle_events WHERE entity_id=v_sub2 AND event_type='subscription_expired') <> 1 THEN
    RAISE EXCEPTION 'expired expected once';
  END IF;

  INSERT INTO public.licenses (id, org_id, product_id, status, source, subscription_id)
    VALUES (v_lic, v_org, v_prod, 'active', 'subscription', v_sub2);
  UPDATE public.licenses SET status = 'revoked' WHERE id = v_lic;
  IF (SELECT count(*) FROM public.lifecycle_events WHERE entity_type='license' AND entity_id=v_lic AND event_type='license_granted') <> 1
     OR (SELECT count(*) FROM public.lifecycle_events WHERE entity_type='license' AND entity_id=v_lic AND event_type='license_revoked') <> 1 THEN
    RAISE EXCEPTION 'license granted/revoked expected once each';
  END IF;

  BEGIN
    UPDATE public.lifecycle_events SET event_type = 'org_created' WHERE entity_id = v_org;
    RAISE EXCEPTION 'append-only guard did not fire on UPDATE';
  EXCEPTION WHEN insufficient_privilege THEN NULL;
  END;
  BEGIN
    DELETE FROM public.lifecycle_events WHERE entity_id = v_org;
    RAISE EXCEPTION 'append-only guard did not fire on DELETE';
  EXCEPTION WHEN insufficient_privilege THEN NULL;
  END;
END $$;
"""


def test_every_transition_writes_one_event_in_the_same_transaction(pglite):
    steps = mr._steps_for(Path(REPO_ROOT), "core", set(), "worktree", {})
    steps.append({"product": "core", "file": _FIXTURE, "sql": _SCENARIO_SQL, "mode": "file", "twice": False})
    res = mr._run_harness(steps, 900, None)
    assert res.get("ok"), res
    scenario = [s for s in res["steps"] if s["file"] == _FIXTURE]
    assert len(scenario) == 1
    assert not scenario[0]["failures"], scenario[0]["failures"]


def test_every_lifecycle_guard_probe_refuses_on_the_replayed_chain(pglite):
    """The registered probes run against the real chain: each guard REFUSES (not just exists)."""
    probes = [p for p in vdg.DEFAULT_REGISTRY if p.id.startswith("lifecycle_events.")]
    assert len(probes) == 6
    steps = mr._steps_for(Path(REPO_ROOT), "core", set(), "worktree", {})
    for probe in probes:
        steps.append({"product": "core", "file": probe.id, "sql": vdg.wrap_rollback_only(probe.sql),
                      "mode": "file", "twice": False})
    res = mr._run_harness(steps, 900, None)
    assert res.get("ok"), res
    out = {}
    for st in res["steps"]:
        if st["file"] in {p.id for p in probes}:
            err = st["failures"][0]["error"] if st["failures"] else ""
            m = _SENT.search(err)
            out[st["file"]] = m.group(1) if m else f"UNCLASSIFIED: {err}"
    assert set(out) == {p.id for p in probes}
    assert {k: v for k, v in out.items() if v != "refused"} == {}
