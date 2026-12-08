"""The generated DDL: shape, access tier, guard-probe completeness, the registry entry; and (PGlite) a REAL Postgres replay of the
tables + RPCs: the same proofs the Fake suite makes, run against the SQL itself.

PGlite is one connection, so what it cannot show is two sessions racing; there the proof is structural -- the partial UNIQUE index
that forbids a second live run, the `(agent, source, source_id)` index that makes a duplicate event impossible -- both exercised
below, plus the Fake suite's threaded races over the same contract.
"""
from __future__ import annotations

import json
import re
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest

from noctusai_lib.domain.agent_inbox import (
    AGENT_INBOX_MIGRATION_HEADER,
    AgentInboxConfig,
    agent_inbox_guard_probes,
    agent_inbox_migration,
    table_specs,
)
from noctusai_lib.domain.agent_inbox.sql import AGENT_INBOX_TABLES, RPC_SIGNATURES
from noctusai_lib.testing.pglite import pglite_replay_skipif

SCHEMA = "ainx"
ROOT = Path(__file__).resolve().parents[6]
NODE_DIR = ROOT / "mcp" / "noctusai" / "node"
HARNESS = NODE_DIR / "migration_replay" / "replay.mjs"
STUBS = NODE_DIR / "migration_replay" / "stubs.sql"


def sql() -> str:
    return agent_inbox_migration(AgentInboxConfig(schema=SCHEMA))


def test_header_and_schema_binding():
    assert sql().startswith(AGENT_INBOX_MIGRATION_HEADER)
    with pytest.raises(ValueError, match="cfg.schema"):
        agent_inbox_migration(AgentInboxConfig(schema=SCHEMA), "other")


@pytest.mark.parametrize("table", [f"ain_{t}" for t in AGENT_INBOX_TABLES])
def test_every_table_declares_its_tier_and_is_service_only(table):
    out, name = sql(), f"{SCHEMA}.{table}"
    assert f"COMMENT ON TABLE {name} IS 'tier:org';" in out
    assert f"ALTER TABLE {name} ENABLE ROW LEVEL SECURITY;" in out
    assert f"REVOKE ALL ON {name} FROM PUBLIC, anon, authenticated;" in out
    assert f"GRANT SELECT ON {name} TO authenticated" not in out


@pytest.mark.parametrize("rpc,sig", sorted(RPC_SIGNATURES.items()))
def test_every_rpc_is_definer_pinned_and_service_role_only(rpc, sig):
    out = sql()
    assert f"REVOKE EXECUTE ON FUNCTION {SCHEMA}.ain_{rpc}({sig}) FROM PUBLIC, anon, authenticated;" in out
    assert f"GRANT EXECUTE ON FUNCTION {SCHEMA}.ain_{rpc}({sig}) TO service_role;" in out


def test_every_definer_function_pins_its_search_path_and_helpers_are_not_granted():
    out = sql()
    assert out.count("SECURITY DEFINER") == out.count(f"SET search_path = pg_catalog, {SCHEMA}, pg_temp")
    for helper in ("log", "live_run", "release_run_events", "release_expired"):
        assert f"GRANT EXECUTE ON FUNCTION {SCHEMA}.ain_{helper}(" not in out


def test_the_claim_skips_locked_rows_and_the_live_run_is_a_partial_unique_index():
    out = sql()
    assert "FOR UPDATE OF i SKIP LOCKED" in out
    assert re.search(r"uq_ain_runs_live ON ainx\.ain_runs \(inbox_id\) WHERE status = 'running'", out)


def test_every_guard_the_generator_emits_has_a_probe_and_nothing_is_probed_twice():
    out = sql()
    declared = {p.guard_name for p in agent_inbox_guard_probes(SCHEMA)}
    emitted = set(re.findall(r"CREATE UNIQUE INDEX IF NOT EXISTS (\w+)", out))
    emitted |= set(re.findall(r"CONSTRAINT (\w+) CHECK", out))
    emitted |= set(re.findall(r"CREATE TRIGGER (\w+)", out))
    assert emitted == declared
    keys = [p.probe_key for p in agent_inbox_guard_probes(SCHEMA)]
    assert len(keys) == len(set(keys))


def test_the_fake_store_mirrors_every_unique_index_of_the_ddl():
    mirrored = {uk.name for spec in table_specs(AgentInboxConfig(schema=SCHEMA)).values() for uk in spec.unique}
    assert mirrored == set(re.findall(r"CREATE UNIQUE INDEX IF NOT EXISTS (\w+)", sql()))


def test_the_vocabularies_in_the_ddl_are_the_ones_the_code_uses():
    from noctusai_lib.domain.agent_inbox import EVENT_KINDS, LIFECYCLE_EVENTS, OUTCOMES

    out = sql()
    for word in (*EVENT_KINDS, *LIFECYCLE_EVENTS, *OUTCOMES):
        assert f"'{word}'" in out, word


def test_the_registry_entry_matches_the_generator():
    from noctusai_seed.organs import ORGAN_REGISTRY, organ_guard_probes, organ_migration_sql

    assert "agent_inbox" in ORGAN_REGISTRY
    assert organ_migration_sql("agent_inbox", SCHEMA) == sql()
    assert {p.probe_key for p in organ_guard_probes("agent_inbox", SCHEMA)} == {p.probe_key for p in agent_inbox_guard_probes(SCHEMA)}


# -- a REAL Postgres (PGlite) ---------------------------------------------------------------------------------------------------

_REAL = pytest.mark.skipif(**pglite_replay_skipif())

PRELUDE = f"""
CREATE SCHEMA IF NOT EXISTS {SCHEMA};
CREATE OR REPLACE FUNCTION public.current_org_id_for(text) RETURNS uuid LANGUAGE sql STABLE AS $$ SELECT NULL::uuid $$;
"""

T0 = datetime(2026, 12, 7, 12, 0, 0, tzinfo=timezone.utc)


class Sql(str):
    """A raw SQL expression (a PL/pgSQL variable, a sub-select) inside a call's row."""


def T(seconds: float) -> str:
    return (T0 + timedelta(seconds=seconds)).isoformat()


def lit(value: Any) -> str:
    if isinstance(value, Sql):
        return str(value)
    if value is None:
        return "NULL::text"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, (dict, list)):
        return "'" + json.dumps(value).replace("'", "''") + "'::jsonb"
    return "'" + str(value).replace("'", "''") + "'::text"


def row(**kw: Any) -> str:
    return "jsonb_build_object(" + ", ".join(f"'{k}', {lit(v)}" for k, v in kw.items()) + ")"


def call(name: str, org: str, **kw: Any) -> str:
    return f"{SCHEMA}.ain_{name}({org}, {row(**kw)})"


NULL_ORG = "NULL::uuid"


def recv(sid: str, n: float, *, org: str = "o", subject: str = "s1", hop: int = 0, kind: str = "alert", max_hop: int = 3,
         agent: str = "watch") -> str:
    return call("receive", org, agent_key=agent, subject_key=subject, kind=kind, source="src", source_id=sid, hop=hop,
                max_hop=max_hop, now=T(n))


def on(n: float, *, org: str = "o", agent: str = "watch", **kw: Any) -> str:
    return call("switch_set", org, agent_key=agent, enabled=True, actor="u1", reason="test", now=T(n), **({"send_mode": "auto"} | kw))


def clm(worker: str, n: float, *, org: str = "o", agent: str = "watch", **kw: Any) -> str:
    kw = {"lease_s": 300, "max_attempts": 3, "default_cap": 20} | kw
    return call("claim", org, worker_id=worker, agent_key=agent, now=T(n), **kw)


RUN = Sql("r->'run'->>'id'")
GEN = Sql("(r->'run'->>'generation')::int")


def fin(n: float, outcome: str = "quiet", reason: str = "because", *, org: str = "o", run: Sql = RUN, gen: Sql = GEN, **kw: Any) -> str:
    return call("finish", org, run_id=run, generation=gen, outcome=outcome, reason=reason, now=T(n), **kw)


def need(cond: str, msg: str) -> str:
    return f"IF NOT ({cond}) THEN RAISE EXCEPTION '{msg}: r=% r2=%', left(coalesce(r::text, ''), 400), left(coalesce(r2::text, ''), 400); END IF;"


def refused(expr: str, text: str) -> str:
    return f"""BEGIN
    PERFORM {expr};
    RAISE EXCEPTION 'accepted: {text}';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM <> '{text}' THEN RAISE; END IF;
  END;"""


def case(body: str) -> str:
    return f"""DO $$ DECLARE o uuid := gen_random_uuid(); o2 uuid := gen_random_uuid(); r jsonb; r2 jsonb; run1 jsonb; rid uuid;
BEGIN
  {body}
END $$;"""


def cnt(table: str, where: str = "true", org: str = "o") -> str:
    return f"(SELECT count(*) FROM {SCHEMA}.ain_{table} WHERE org_id = {org} AND {where})"


def logged(event: str, extra: str = "true", org: str = "o") -> str:
    return cnt("events", f"event = '{event}' AND {extra}", org)


STALE, NOT_FOUND = "ain_stale_lease", "ain_run_not_found"
ON_AND_RECV = f"r := {on(0)};\n  r := {recv('e1', 1)};"

SCENARIOS: dict[str, str] = {
    "a duplicate event is stored once and wakes nothing again": f"""
  r := {on(0)};
  r := {recv('e1', 1)};
  {need("r->>'created' = 'true' AND r->>'wake' = 'true'", 'first')}
  r2 := {recv('e1', 2)};
  {need("r2->>'created' = 'false' AND r2->>'wake' = 'false'", 'repeat')}
  {need(f"{cnt('inbox_events')} = 1 AND {logged('event_received')} = 1", 'one event, one log')}
  r2 := {recv('e1', 3, org='o2')};
  {need("r2->>'created' = 'true'", 'the key is per org')}""",
    "a hop above the limit is stored refused and never runs; at the limit it runs": f"""
  r := {on(0)};
  r := {recv('over', 1, hop=4)};
  {need("r->>'wake' = 'false' AND r->'event'->>'status' = 'refused' AND r->'event'->>'refused_reason' = 'hop_limit'", 'refused')}
  r := {recv('limit', 2, hop=3)};
  {need("r->>'wake' = 'true'", 'at the limit runs')}
  r := {clm('w1', 3)};
  {need("jsonb_array_length(r->'events') = 1 AND r->'events'->0->>'source_id' = 'limit'", 'only the allowed event')}
  r2 := {fin(4)};
  r := {clm('w2', 5)};
  {need("r->>'claimed' = 'false'", 'the refused event is not claimable')}
  {need(logged('event_refused') + ' = 1', 'refusal logged')}""",
    "with the switch off events are stored and nothing runs; every switch change is recorded": f"""
  r := {recv('e1', 1)};
  r := {clm('w1', 2)};
  {need("r->>'claimed' = 'false'", 'default off')}
  {need(f"{cnt('inbox_events', chr(34) + 'status' + chr(34) + ' = ' + chr(39) + 'pending' + chr(39))} = 1", 'event kept')}
  {refused(call('switch_set', 'o', agent_key='watch', enabled=True, actor='u', reason='  ', now=T(3)), 'ain_reason_required')}
  r := {on(3)};
  r := {clm('w1', 4)};
  {need("r->>'claimed' = 'true'", 'on: the stored event runs')}
  r2 := {call('switch_set', 'o', agent_key='watch', enabled=True, actor='u', reason='again', now=T(5))};
  {need("r2->>'changed' = 'false'", 'unchanged is not recorded')}
  r2 := {call('switch_set', 'o', agent_key='watch', enabled=False, actor='u2', reason='incident', now=T(6))};
  {need(f"{logged('switch_changed')} = 2 AND {logged('switch_changed', chr(97) + 'ctor = ' + chr(39) + 'u2' + chr(39) + ' AND reason = ' + chr(39) + 'incident' + chr(39))} = 1", 'recorded')}
  r := {recv('e2', 7)};
  r := {clm('w1', 8)};
  {need("r->>'claimed' = 'false'", 'off again')}""",
    "all pending events of an inbox are one batch and there is at most one live run": f"""
  {ON_AND_RECV}
  r := {recv('e2', 2)};
  r := {recv('e3', 3)};
  r := {recv('other', 4, subject='s2')};
  r := {clm('w1', 5)};
  {need("jsonb_array_length(r->'events') = 3 AND (r->'run'->>'generation')::int = 1 AND r->'run'->>'subject_key' = 's1'", 'one batch of three')}
  r := {recv('e4', 6)};
  r2 := {clm('w2', 7)};
  {need("r2->>'claimed' = 'true' AND r2->'run'->>'subject_key' = 's2'", 'the other inbox is separate')}
  r2 := {clm('w3', 8)};
  {need("r2->>'claimed' = 'false'", 'a live inbox is not claimed twice')}
  {need(cnt('runs', "status = 'running'") + ' = 2', 'one live run per inbox')}""",
    "an event arriving mid-run waits for the next run and is never lost": f"""
  {ON_AND_RECV}
  r := {clm('w1', 2)};
  r2 := {recv('e2', 3)};
  r2 := {fin(4)};
  {need("r2->>'more_pending' = 'true'", 'more pending')}
  r := {clm('w2', 5)};
  {need("jsonb_array_length(r->'events') = 1 AND r->'events'->0->>'source_id' = 'e2' AND (r->'run'->>'generation')::int = 2", 'next run has e2')}
  {need(cnt('inbox_events', "status = 'claimed'") + ' = 1 AND ' + cnt('inbox_events', "status = 'done'") + ' = 1', 'e1 done, e2 claimed')}""",
    "a worker dying mid-run: the events are claimable again; a stale worker waking late is refused everywhere": f"""
  {ON_AND_RECV}
  r := {clm('dies', 2)};
  run1 := r;
  r := {clm('rescuer', 303)};
  {need("r->>'claimed' = 'true' AND (r->'run'->>'generation')::int = 2 AND (r->'events'->0->>'attempts')::int = 2", 'rescued with attempts 2')}
  {need(cnt('runs', "generation = 1 AND status = 'expired' AND outcome = 'failed' AND reason = 'lease_expired'") + ' = 1', 'old run expired')}
  {need(logged('run_expired') + ' = 1 AND ' + logged('events_released') + ' = 1', 'logged')}
  {refused(call('heartbeat', 'o', run_id=Sql("run1->'run'->>'id'"), generation=1, now=T(304)), STALE)}
  {refused(call('finish', 'o', run_id=Sql("run1->'run'->>'id'"), generation=1, outcome='send', reason='late', draft={'t': 1}, now=T(304)), STALE)}
  {refused(call('fail', 'o', run_id=Sql("run1->'run'->>'id'"), generation=1, reason='late', now=T(304)), STALE)}
  {need(cnt('runs', "outcome = 'send'") + ' = 0', 'the stale send left nothing')}
  r2 := {fin(305)};
  {need("r2->>'changed' = 'true'", 'the new owner finishes')}""",
    "a lease that expired without a reclaim cannot finish; a heartbeat extends it": f"""
  {ON_AND_RECV}
  r := {clm('w1', 2)};
  r2 := {call('heartbeat', 'o', run_id=RUN, generation=GEN, lease_s=300, now=T(290))};
  r2 := {clm('w2', 400)};
  {need("r2->>'claimed' = 'false'", 'extended lease still live at 400')}
  {refused(fin(700), STALE)}""",
    "attempts exhausted: the events go dead, visibly": f"""
  {ON_AND_RECV}
  r := {clm('w1', 2, max_attempts=2)};
  r := {clm('w2', 303, max_attempts=2)};
  {need("r->>'claimed' = 'true' AND (r->'events'->0->>'attempts')::int = 2", 'second attempt')}
  r := {clm('w3', 604, max_attempts=2)};
  {need("r->>'claimed' = 'false'", 'nothing left to claim')}
  {need(cnt('inbox_events', "status = 'dead'") + ' = 1 AND ' + logged('event_dead') + ' = 1', 'dead and logged')}""",
    "the sweep expires leases and marks exhausted events dead without anyone claiming": f"""
  {ON_AND_RECV}
  r := {clm('w1', 2, max_attempts=1)};
  r2 := {call('sweep', 'o', max_attempts=1, now=T(303))};
  {need("(r2->>'expired_runs')::int = 1", 'swept')}
  {need(cnt('inbox_events', "status = 'dead'") + ' = 1', 'dead')}""",
    "a failed run returns its events; the run records outcome failed with its reason": f"""
  {ON_AND_RECV}
  r := {clm('w1', 2)};
  r2 := {call('fail', 'o', run_id=RUN, generation=GEN, reason='model timeout', max_attempts=3, now=T(3))};
  {need(cnt('runs', "outcome = 'failed' AND reason = 'model timeout' AND status = 'failed'") + ' = 1', 'recorded')}
  {refused(call('fail', 'o', run_id=RUN, generation=GEN, reason='   ', now=T(3)), 'ain_reason_required')}
  r := {clm('w2', 4)};
  {need("r->>'claimed' = 'true' AND (r->'events'->0->>'attempts')::int = 2", 'retried')}""",
    "a quiet run is a normal success; every finished run records one outcome and a reason": f"""
  {ON_AND_RECV}
  r := {clm('w1', 2)};
  {refused(fin(3, reason='  '), 'ain_reason_required')}
  {refused(fin(3, outcome='sparkle'), 'ain_invalid')}
  r2 := {fin(3, 'quiet', 'nothing worth saying')};
  {need("r2->>'changed' = 'true' AND r2->'run'->>'outcome' = 'quiet' AND r2->'run'->>'status' = 'finished'", 'quiet')}
  {need(cnt('inbox_events', "status = 'done'") + ' = 1 AND ' + logged('run_quiet') + ' = 1', 'events done, logged')}""",
    "send stores the draft and an idempotency key derived from the run; a repeat sends once": f"""
  {ON_AND_RECV}
  r := {clm('w1', 2)};
  {refused(fin(3, 'send'), 'ain_draft_required')}
  r2 := {fin(3, 'send', 'customer asked', draft={'text': 'hello'})};
  {need("r2->>'changed' = 'true' AND r2->>'idem_key' = 'ain:' || (r->'run'->>'id')", 'derived key')}
  r2 := {fin(4, 'send', 'customer asked', draft={'text': 'hello'})};
  {need("r2->>'changed' = 'false'", 'repeat changes nothing')}
  {refused(fin(5, 'quiet', 'changed my mind'), 'ain_already_finished')}
  {need(logged('run_sent') + ' = 1 AND ' + cnt('runs', "outcome = 'send'") + ' = 1', 'one send')}
  r2 := {call('mark_enqueued', 'o', run_id=RUN, now=T(6))};
  {need("r2->>'changed' = 'true'", 'stamped')}
  r2 := {call('mark_enqueued', 'o', run_id=RUN, now=T(7))};
  {need("r2->>'changed' = 'false' AND " + logged('send_enqueued') + ' = 1', 'stamped once')}""",
    "a due timer becomes one event keyed timer@due; two dispatchers and a long downtime still produce one": f"""
  r := {on(0)};
  r := {call('timer_set', 'o', agent_key='watch', subject_key='s1', label='follow up', due_at=T(60), payload={'why': 'x'}, now=T(1))};
  rid := (r->'timer'->>'id')::uuid;
  r2 := {call('timers_fire', 'o', max_hop=3, now=T(30))};
  {need("(r2->>'fired')::int = 0", 'not due yet')}
  r2 := {call('timers_fire', 'o', max_hop=3, now=T(864000))};
  {need("(r2->>'fired')::int = 1 AND r2->'events'->0->>'source_id' LIKE rid::text || '@%'", 'fires once, keyed timer@due')}
  r2 := {call('timers_fire', 'o', max_hop=3, now=T(864001))};
  {need("(r2->>'fired')::int = 0", 'the second dispatcher finds nothing')}
  {need(cnt('inbox_events', "kind = 'timer'") + ' = 1 AND ' + logged('timer_fired') + ' = 1', 'one event')}
  r := {clm('w1', 864002)};
  {need("r->'events'->0->>'kind' = 'timer' AND (r->'events'->0->'payload'->>'late_by_s')::numeric > 800000", 'late is visible to the agent')}""",
    "the timer event key makes a second fire a no-op even if the timer row were re-armed": f"""
  r := {call('timer_set', 'o', agent_key='watch', subject_key='s1', label='t', due_at=T(10), now=T(1))};
  rid := (r->'timer'->>'id')::uuid;
  r2 := {call('timers_fire', 'o', max_hop=3, now=T(20))};
  UPDATE {SCHEMA}.ain_timers SET status = 'active', fired_at = NULL WHERE id = rid;
  r2 := {call('timers_fire', 'o', max_hop=3, now=T(21))};
  {need("(r2->>'fired')::int = 0", 'same timer@due: the unique key refuses the second event')}
  {need(cnt('inbox_events', "kind = 'timer'") + ' = 1', 'still one event')}""",
    "a cancelled timer never fires; cancel after fire reports it; the active cap holds": f"""
  r := {call('timer_set', 'o', agent_key='watch', subject_key='s1', label='a', due_at=T(10), max_timers=2, now=T(1))};
  rid := (r->'timer'->>'id')::uuid;
  r2 := {call('timer_cancel', 'o', timer_id=Sql('rid'), actor='u1', now=T(2))};
  {need("r2->>'changed' = 'true' AND r2->'timer'->>'status' = 'cancelled'", 'cancelled')}
  r2 := {call('timers_fire', 'o', max_hop=3, now=T(60))};
  {need("(r2->>'fired')::int = 0 AND " + cnt('inbox_events') + ' = 0', 'never fires')}
  r2 := {call('timer_cancel', 'o', timer_id=Sql('rid'), actor='u1', now=T(61))};
  {need("r2->>'changed' = 'false'", 'cancelling twice changes nothing')}
  r := {call('timer_set', 'o', agent_key='watch', subject_key='s1', label='b', due_at=T(100), max_timers=2, now=T(62))};
  r := {call('timer_set', 'o', agent_key='watch', subject_key='s1', label='c', due_at=T(100), max_timers=2, now=T(63))};
  {refused(call('timer_set', 'o', agent_key='watch', subject_key='s1', label='d', due_at=T(100), max_timers=2, now=T(64)), 'ain_timer_cap')}
  r := {call('timer_set', 'o', agent_key='watch', subject_key='s2', label='d', due_at=T(100), max_timers=2, now=T(65))};
  rid := (r->'timer'->>'id')::uuid;
  r2 := {call('timers_fire', 'o', max_hop=3, now=T(200))};
  r2 := {call('timer_cancel', 'o', timer_id=Sql('rid'), actor='u1', now=T(201))};
  {need("r2->>'changed' = 'false' AND r2->'timer'->>'status' = 'fired'", 'already fired')}""",
    "a timer above the hop limit is refused when set; one whose limit dropped meanwhile fires as a refused event": f"""
  {refused(call('timer_set', 'o', agent_key='watch', subject_key='s1', label='t', due_at=T(10), hop=5, max_hop=3, now=T(1)), 'ain_hop_limit')}
  r := {call('timer_set', 'o', agent_key='watch', subject_key='s1', label='t', due_at=T(10), hop=2, max_hop=3, now=T(1))};
  r2 := {call('timers_fire', 'o', max_hop=1, now=T(20))};
  {need("r2->'events'->0->>'status' = 'refused'", 'refused')}""",
    "needs_approval stores what it was about with an expiry; an in-time decision returns as an approval event that may send": f"""
  {ON_AND_RECV}
  r := {clm('w1', 2)};
  {refused(fin(3, 'needs_approval', 'owner must OK'), 'ain_draft_required')}
  r2 := {fin(3, 'needs_approval', 'owner must OK', summary={'about': 'price'}, draft={'text': 'new'}, approval_ttl_s=3600)};
  {need("r2->'approval'->>'status' = 'pending' AND r2->'run'->>'outcome' = 'needs_approval'", 'pending')}
  {need(cnt('approvals', "expires_at = " + chr(39) + T(3 + 3600) + chr(39) + "::timestamptz") + ' = 1', 'expiry = now + ttl')}
  {need(cnt('inbox_events', "status = 'done'") + ' = 1 AND ' + logged('approval_requested') + ' = 1', 'run ended, logged')}
  r := {clm('w2', 4)};
  {need("r->>'claimed' = 'false'", 'nothing to run until a decision')}
  rid := (r2->'approval'->>'id')::uuid;
  r2 := {call('approval_decide', 'o', approval_id=Sql('rid'), decision='approved', actor='u1', max_hop=3, now=T(100))};
  {need("r2->>'accepted' = 'true' AND r2->'event'->>'kind' = 'approval' AND r2->>'wake' = 'true'", 'decision becomes an event')}
  r2 := {call('approval_decide', 'o', approval_id=Sql('rid'), decision='rejected', actor='u1', reason='no', max_hop=3, now=T(101))};
  {need("r2->>'accepted' = 'false' AND r2->>'reason' = 'already_decided'", 'a repeat changes nothing')}
  r := {clm('w3', 102)};
  {need("r->'events'->0->>'kind' = 'approval' AND r->'events'->0->'payload'->>'decision' = 'approved'", 'new run starts from the approval')}
  r2 := {fin(103, 'send', 'approved by owner', draft={'text': 'new'})};
  {need("r2->'run'->>'outcome' = 'send'", 'a send on an approved decision')}""",
    "a late or expired decision never produces an event, so it can never send": f"""
  {ON_AND_RECV}
  r := {clm('w1', 2)};
  r2 := {fin(3, 'needs_approval', 'owner must OK', draft={'text': 'x'}, approval_ttl_s=60)};
  rid := (r2->'approval'->>'id')::uuid;
  r2 := {call('approval_decide', 'o', approval_id=Sql('rid'), decision='approved', actor='u1', max_hop=3, now=T(100))};
  {need("r2->>'accepted' = 'false' AND r2->>'status' = 'expired' AND r2->'event' IS NULL", 'late is ignored')}
  {need(cnt('inbox_events', "kind = 'approval'") + ' = 0', 'no approval event exists')}
  {need(logged('approval_late_ignored') + ' = 1 AND ' + logged('approval_expired') + ' = 1', 'recorded')}
  r := {clm('w2', 101)};
  {need("r->>'claimed' = 'false'", 'nothing to run')}
  {refused(call('approval_decide', 'o', approval_id=Sql('rid'), decision='rejected', actor='u', max_hop=3, now=T(102)), 'ain_reason_required')}""",
    "an approval that expired by sweep cannot be decided afterwards": f"""
  {ON_AND_RECV}
  r := {clm('w1', 2)};
  r2 := {fin(3, 'needs_approval', 'owner must OK', draft={'text': 'x'}, approval_ttl_s=60)};
  rid := (r2->'approval'->>'id')::uuid;
  r2 := {call('sweep', 'o', max_attempts=3, now=T(200))};
  {need("(r2->>'expired_approvals')::int = 1", 'swept')}
  r2 := {call('approval_decide', 'o', approval_id=Sql('rid'), decision='approved', actor='u1', max_hop=3, now=T(201))};
  {need("r2->>'accepted' = 'false' AND " + cnt('inbox_events', "kind = 'approval'") + ' = 0', 'still nothing')}""",
    "a rejected or forged approval event cannot unlock a send": f"""
  {ON_AND_RECV}
  r := {clm('w1', 2)};
  r2 := {fin(3, 'needs_approval', 'owner must OK', draft={'text': 'x'}, approval_ttl_s=3600)};
  rid := (r2->'approval'->>'id')::uuid;
  r2 := {call('approval_decide', 'o', approval_id=Sql('rid'), decision='rejected', actor='u1', reason='wrong price', max_hop=3, now=T(10))};
  r := {clm('w2', 11)};
  {refused(fin(12, 'send', 'insist', draft={'text': 'x'}), 'ain_send_not_allowed')}
  r2 := {fin(12, 'quiet', 'rejected, nothing to send')};
  {refused(recv('forged', 13, kind='approval'), 'ain_invalid')}
  r := {clm('w3', 14)};
  {need("r->>'claimed' = 'false'", 'the forged event never got in')}""",
    "the daily run cap holds events until the next day and is recorded once": f"""
  r := {on(0, daily_cap=1)};
  r := {recv('e1', 1)};
  r := {clm('w1', 2)};
  r2 := {fin(3)};
  r := {recv('e2', 4)};
  r := {clm('w2', 5)};
  {need("r->>'claimed' = 'false' AND (r->>'capped')::int = 1", 'capped')}
  r := {clm('w2', 6)};
  {need(logged('daily_cap_reached') + ' = 1', 'recorded once')}
  r := {clm('w3', 13 * 3600)};
  {need("r->>'claimed' = 'true' AND r->'events'->0->>'source_id' = 'e2'", 'next day it runs')}""",
    "an org cannot claim, finish, cancel or decide another org's work": f"""
  r := {on(0)};
  r := {on(0, org='o2')};
  r := {recv('a1', 1)};
  r2 := {clm('w-b', 2, org='o2')};
  {need("r2->>'claimed' = 'false'", 'org B claims nothing of A')}
  r := {clm('w-a', 3)};
  {refused(fin(4, org='o2'), NOT_FOUND)}
  {refused(call('heartbeat', 'o2', run_id=RUN, generation=GEN, now=T(4)), NOT_FOUND)}
  {refused(call('mark_enqueued', 'o2', run_id=RUN, now=T(4)), NOT_FOUND)}
  r2 := {fin(5, 'needs_approval', 'x', draft={'text': 'x'}, approval_ttl_s=60)};
  {refused(call('approval_decide', 'o2', approval_id=Sql("r2->'approval'->>'id'"), decision='approved', actor='u1', now=T(6)), 'ain_approval_not_found')}
  r2 := {call('timer_set', 'o', agent_key='watch', subject_key='s1', label='t', due_at=T(10), now=T(7))};
  {refused(call('timer_cancel', 'o2', timer_id=Sql("r2->'timer'->>'id'"), now=T(8)), 'ain_timer_not_found')}
  r2 := {call('timers_fire', 'o2', max_hop=3, now=T(100))};
  {need("(r2->>'fired')::int = 0", 'B fires none of A timers')}""",
    "a cross-org worker serves each org its own events and honours each org's switch": f"""  -- own agent key: orgs of other scenarios share the schema
  r := {on(0, agent='xorg')};
  r := {recv('a1', 1, agent='xorg')};
  r := {recv('b1', 2, org='o2', agent='xorg')};
  r := {clm('any', 3, org=NULL_ORG, agent='xorg')};
  {need("r->>'claimed' = 'true' AND (r->'run'->>'org_id')::uuid = o AND r->'events'->0->>'source_id' = 'a1'", 'org A, not B')}
  r2 := {fin(4)};
  r := {clm('any', 5, org=NULL_ORG, agent='xorg')};
  {need("r->>'claimed' = 'false'", 'org B never enabled the agent')}""",
    "the structure forbids what the code never does: two live runs, a duplicate event, a rewritten log": f"""
  r := {on(0)};
  r := {recv('e1', 1)};
  r := {clm('w1', 2)};
  BEGIN
    INSERT INTO {SCHEMA}.ain_runs (org_id, inbox_id, agent_key, subject_key, generation, worker_id, status, lease_expires_at)
    VALUES (o, (r->'run'->>'inbox_id')::uuid, 'watch', 's1', 9, 'w', 'running', now());
    RAISE EXCEPTION 'a second live run was accepted';
  EXCEPTION WHEN unique_violation THEN NULL;
  END;
  BEGIN
    INSERT INTO {SCHEMA}.ain_inbox_events (org_id, inbox_id, agent_key, subject_key, kind, source, source_id)
    VALUES (o, (r->'run'->>'inbox_id')::uuid, 'watch', 's1', 'alert', 'src', 'e1');
    RAISE EXCEPTION 'a duplicate event was accepted';
  EXCEPTION WHEN unique_violation THEN NULL;
  END;
  BEGIN
    UPDATE {SCHEMA}.ain_events SET reason = 'rewritten' WHERE org_id = o;
    RAISE EXCEPTION 'the lifecycle log was rewritten';
  EXCEPTION WHEN insufficient_privilege THEN NULL;
  END;
  BEGIN
    DELETE FROM {SCHEMA}.ain_events WHERE org_id = o;
    RAISE EXCEPTION 'the lifecycle log was erased';
  EXCEPTION WHEN insufficient_privilege THEN NULL;
  END;""",
}


SCENARIOS.update({
    "save first: a crash before commit leaves nothing behind, and the retry of the same event is accepted and runs once": f"""
  r := {on(0)};
  BEGIN
    r := {recv('e1', 1)};
    RAISE EXCEPTION 'crash before commit';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM <> 'crash before commit' THEN RAISE; END IF;
  END;
  {need(cnt('inbox_events') + ' = 0 AND ' + cnt('events', "event = 'event_received'") + ' = 0', 'the rolled-back event left no trace, so it cannot look like a duplicate')}
  r := {recv('e1', 2)};
  {need("r->>'created' = 'true' AND r->>'wake' = 'true'", 'the source retry is accepted')}
  r := {clm('w1', 3)};
  {need("jsonb_array_length(r->'events') = 1", 'one event in the batch')}
  r2 := {fin(4)};
  r := {recv('e1', 5)};
  {need("r->>'created' = 'false' AND r->>'wake' = 'false'", 'a repeat after commit is the duplicate')}
  r := {clm('w2', 6)};
  {need("r->>'claimed' = 'false' AND " + cnt('runs') + ' = 1', 'it ran once')}""",
    "dead events are recoverable: a named actor requeues them with a reason, recorded as an event": f"""
  {ON_AND_RECV}
  r := {clm('w1', 2, max_attempts=1)};
  r2 := {call('sweep', 'o', max_attempts=1, now=T(303))};
  SELECT id INTO rid FROM {SCHEMA}.ain_inbox_events WHERE org_id = o AND status = 'dead';
  {need('rid IS NOT NULL', 'one dead event')}
  {refused(call('requeue', 'o', event_ids=Sql('jsonb_build_array(rid)'), actor='u1', reason='  ', now=T(304)), 'ain_reason_required')}
  {refused(call('requeue', 'o', event_ids=Sql('jsonb_build_array(rid)'), actor='', reason='fixed the handler', now=T(304)), 'ain_actor_required')}
  r2 := {call('requeue', 'o2', event_ids=Sql('jsonb_build_array(rid)'), actor='u1', reason='not mine', now=T(304))};
  {need("jsonb_array_length(r2->'requeued') = 0 AND (r2->>'skipped')::int = 1", 'another org cannot requeue it')}
  r2 := {call('requeue', 'o', event_ids=Sql('jsonb_build_array(rid)'), actor='u1', reason='fixed the handler', now=T(305))};
  {need("jsonb_array_length(r2->'requeued') = 1 AND r2->>'wake' = 'true'", 'requeued')}
  {need(logged('event_requeued', "actor = 'u1' AND reason = 'fixed the handler'") + ' = 1', 'recorded with actor and reason')}
  r2 := {call('requeue', 'o', event_ids=Sql('jsonb_build_array(rid)'), actor='u1', reason='again', now=T(306))};
  {need("jsonb_array_length(r2->'requeued') = 0 AND (r2->>'skipped')::int = 1", 'only dead events move')}
  r := {clm('w2', 307, max_attempts=1)};
  {need("r->>'claimed' = 'true' AND (r->'events'->0->>'attempts')::int = 1", 'runs again with fresh attempts')}""",
    "feedback is an append-only event tied to an ended run (quiet included); the report counts runs, outcomes and feedback per agent": f"""
  {ON_AND_RECV}
  r := {clm('w1', 2)};
  rid := (r->'run'->>'id')::uuid;
  {refused(call('feedback', 'o', run_id=Sql('rid'), rating='useful', actor='u1', now=T(3)), 'ain_run_not_ended')}
  r2 := {fin(4, 'quiet', 'nothing worth saying')};
  {refused(call('feedback', 'o', run_id=Sql('rid'), rating='great', actor='u1', now=T(5)), 'ain_invalid')}
  {refused(call('feedback', 'o', run_id=Sql('rid'), rating='useful', actor=' ', now=T(5)), 'ain_actor_required')}
  {refused(call('feedback', 'o2', run_id=Sql('rid'), rating='useful', actor='u1', now=T(5)), NOT_FOUND)}
  r2 := {call('feedback', 'o', run_id=Sql('rid'), rating='not_useful', actor='u1', reason='you should have told me', now=T(6))};
  {need("r2->>'recorded' = 'true'", 'recorded')}
  r2 := {call('report', 'o', now=T(10))};
  {need("r2->'agents'->0->>'agent_key' = 'watch' AND (r2->'agents'->0->>'runs')::int = 1 AND (r2->'agents'->0->'outcomes'->>'quiet')::int = 1 AND (r2->'agents'->0->'feedback'->>'not_useful')::int = 1", 'counts')}
  r2 := {call('feedback', 'o', run_id=Sql('rid'), rating='useful', actor='u1', reason='on second thought', now=T(11))};
  r2 := {call('report', 'o', now=T(12))};
  {need("(r2->'agents'->0->'feedback'->>'useful')::int = 1 AND (r2->'agents'->0->'feedback'->>'not_useful')::int = 0", 'the latest rating counts')}
  {need(cnt('events', "event = 'run_feedback' AND rating IS NOT NULL") + ' = 2', 'both ratings stay in the log')}
  r2 := {call('report', 'o', since=T(100), until=T(200), now=T(300))};
  {need("jsonb_array_length(r2->'agents') = 0", 'outside the period')}
  r2 := {call('report', 'o2', now=T(12))};
  {need("jsonb_array_length(r2->'agents') = 0", 'another org sees nothing')}
""",
})


_RPC_NAMES = "^ain_(" + "|".join(RPC_SIGNATURES) + ")$"
_EXECUTABLE_BY_API_ROLES = ("EXISTS (SELECT 1 FROM aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a "
                            "WHERE a.privilege_type = 'EXECUTE' AND (a.grantee = 0 OR a.grantee IN "
                            "(SELECT oid FROM pg_roles WHERE rolname IN ('anon', 'authenticated'))))")
HELPER_LEAK_SQL = (f"SELECT coalesce(jsonb_agg(p.proname), '[]'::jsonb) FROM pg_proc p WHERE p.pronamespace = '{SCHEMA}'::regnamespace "
                   f"AND p.proname !~ '{_RPC_NAMES}' AND {_EXECUTABLE_BY_API_ROLES}")
RPC_LEAK_SQL = (f"SELECT coalesce(jsonb_agg(p.proname), '[]'::jsonb) FROM pg_proc p WHERE p.pronamespace = '{SCHEMA}'::regnamespace "
                f"AND p.proname ~ '{_RPC_NAMES}' AND ({_EXECUTABLE_BY_API_ROLES} OR NOT has_function_privilege('service_role', p.oid, 'EXECUTE'))")

SCENARIOS.update({
    "PUBLIC, anon and authenticated can execute no helper and no RPC; service_role runs every RPC": f"""
  r2 := ({HELPER_LEAK_SQL});
  {need("r2 = '[]'::jsonb", 'a helper function is executable by an API role')}
  r2 := ({RPC_LEAK_SQL});
  {need("r2 = '[]'::jsonb", 'an RPC is executable by an API role, or not by service_role')}""",
    "B1: a switch turned off mid-run refuses the send; the run can still end quiet": f"""
  {ON_AND_RECV}
  r := {clm('w1', 2)};
  r2 := {call('switch_set', 'o', agent_key='watch', enabled=False, actor='u', reason='incident', now=T(3))};
  {refused(fin(4, 'send', 'late', draft={'text': 'x'}), 'ain_switch_off')}
  r2 := {fin(5, 'quiet', 'stood down')};
  {need("r2->>'changed' = 'true' AND " + cnt('runs', "outcome = 'send'") + ' = 0', 'only quiet')}""",
    "R1: a switch-off keeps the batch: the failed run gives the attempt back and nothing goes dead": f"""
  r := {on(0, daily_cap=5)};
  r := {recv('e1', 1)};
  r := {clm('w1', 2, max_attempts=1)};
  r2 := {call('switch_set', 'o', agent_key='watch', enabled=False, actor='u', reason='incident', now=T(3))};
  {refused(fin(4, 'send', 'late', draft={'text': 'x'}), 'ain_switch_off')}
  r2 := {call('fail', 'o', run_id=RUN, generation=GEN, reason='switch_off', refund=True, max_attempts=1, now=T(5))};
  {need("r2->>'released' = '1' AND r2->>'dead' = '0'", 'released, not dead')}
  {need(cnt('inbox_events', "status = 'pending' AND attempts = 0") + ' = 1', 'back to pending, attempt not counted')}""",
    "B2: receive refuses the internal kinds and sources": f"""
  r := {on(0)};
  {refused(recv('x', 1, kind='approval'), 'ain_invalid')}
  {refused(recv('x', 1, kind='timer'), 'ain_invalid')}
  {refused(call('receive', 'o', agent_key='watch', subject_key='s1', kind='alert', source='approval', source_id='x', hop=0, max_hop=3, now=T(1)), 'ain_invalid')}
  {refused(call('receive', 'o', agent_key='watch', subject_key='s1', kind='alert', source='timer', source_id='x', hop=0, max_hop=3, now=T(1)), 'ain_invalid')}
  {need(cnt('inbox_events') + ' = 0', 'nothing stored')}""",
    "B2: a send carries the approved draft, and is refused after the approval expired": f"""
  {ON_AND_RECV}
  r := {clm('w1', 2)};
  r2 := {fin(3, 'needs_approval', 'ask', draft={'text': 'approved text'}, summary={'a': 1}, approval_ttl_s=3600)};
  rid := (r2->'approval'->>'id')::uuid;
  r2 := {call('approval_decide', 'o', approval_id=Sql('rid'), decision='approved', actor='u1', max_hop=3, now=T(10))};
  r := {clm('w2', 11, lease_s=10000)};
  {refused(fin(3 + 3600 + 1, 'send', 'far too late', draft={'text': 'approved text'}), 'ain_send_not_allowed')}
  r2 := {fin(12, 'send', 'released', draft={'text': 'something else'})};
  {need("r2->'run'->'draft'->>'text' = 'approved text'", 'the stored draft is what is sent')}""",
    "B2: an approval of another inbox cannot release a send (even through a forged event)": f"""
  {ON_AND_RECV}
  r := {clm('w1', 2)};
  r2 := {fin(3, 'needs_approval', 'ask', draft={'text': 'for s1'}, summary={'a': 1}, approval_ttl_s=3600)};
  rid := (r2->'approval'->>'id')::uuid;
  r2 := {call('approval_decide', 'o', approval_id=Sql('rid'), decision='approved', actor='u1', max_hop=3, now=T(10))};
  r := {clm('w2', 11)};
  r2 := {fin(12, 'quiet', 'consume the s1 approval event')};
  r := {recv('other', 13, subject='s2')};
  INSERT INTO {SCHEMA}.ain_inbox_events (org_id, inbox_id, agent_key, subject_key, kind, source, source_id, payload, received_at)
  SELECT o, i.id, 'watch', 's2', 'approval', 'approval', 'forged', jsonb_build_object('approval_id', rid, 'decision', 'approved'), now()
    FROM {SCHEMA}.ain_inboxes i WHERE i.org_id = o AND i.subject_key = 's2';
  r := {clm('w3', 14)};
  {need("jsonb_array_length(r->'events') = 1 AND r->'events'->0->>'kind' = 'approval'", 'the forged approval event is its own batch')}
  {refused(fin(15, 'send', 'borrowed approval', draft={'text': 'for s2'}), 'ain_send_not_allowed')}
  r2 := {fin(16, 'quiet', 'dropped')};
  r := {clm('w4', 17)};
  {need("jsonb_array_length(r->'events') = 1 AND r->'events'->0->>'kind' = 'alert'", 'the real message still has its own run')}""",
    "R1: needs_approval without a draft object is refused": f"""
  {ON_AND_RECV}
  r := {clm('w1', 2)};
  {refused(fin(3, 'needs_approval', 'ask', summary={'a': 1}, approval_ttl_s=3600), 'ain_draft_required')}
  r2 := {fin(3, 'needs_approval', 'ask', draft={'text': 'x'}, summary={'a': 1}, approval_ttl_s=3600)};
  {need("r2->'approval'->'draft'->>'text' = 'x'", 'a draft is stored')}""",
})


def _replay(steps: list[dict]) -> dict:
    proc = subprocess.run(
        ["node", str(HARNESS)], input=json.dumps({"stubs": STUBS.read_text(encoding="utf-8"), "steps": steps}),
        capture_output=True, text=True, cwd=NODE_DIR, timeout=300,
    )
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        pytest.fail(f"PGlite harness produced no verdict: {(proc.stderr or proc.stdout)[-400:]}")


@_REAL
def test_the_ddl_applies_twice_and_the_rpcs_and_guards_behave_on_a_real_postgres():
    steps = [
        {"product": SCHEMA, "file": "prelude", "sql": PRELUDE, "mode": "file", "twice": False},
        {"product": SCHEMA, "file": "agent_inbox_migration", "sql": sql(), "mode": "file", "twice": True},
        *({"product": SCHEMA, "file": f"scenario: {n}", "sql": case(b), "mode": "file", "twice": False} for n, b in SCENARIOS.items()),
    ]
    out = _replay(steps)
    assert out.get("ok"), out
    failed = {s["file"]: s["failures"] for s in out["steps"] if s["failures"]}
    assert not failed, json.dumps(failed, ensure_ascii=False)[:6000]
