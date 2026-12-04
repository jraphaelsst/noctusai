"""The generated DDL: shape, access tier, guard-probe completeness, the registry entry; and (PGlite) a REAL Postgres replay."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest

from noctusai_lib.domain.decisions import (
    DECISIONS_MIGRATION_HEADER,
    DECISIONS_TABLES,
    DecisionsConfig,
    decisions_guard_probes,
    decisions_migration,
    table_specs,
)
from noctusai_lib.testing.pglite import pglite_replay_skipif

from .conftest import example_config

SCHEMA = "decx"
ROOT = Path(__file__).resolve().parents[6]
NODE_DIR = ROOT / "mcp" / "noctusai" / "node"
HARNESS = NODE_DIR / "migration_replay" / "replay.mjs"
STUBS = NODE_DIR / "migration_replay" / "stubs.sql"


def sql() -> str:
    return decisions_migration(example_config())


def test_header_and_schema_binding():
    assert sql().startswith(DECISIONS_MIGRATION_HEADER)
    with pytest.raises(ValueError, match="cfg.schema"):
        decisions_migration(example_config(), "other")


def test_the_ddl_knows_no_consumer_vocabulary():
    out = sql().lower()
    for word in ("manter", "trocar", "frequencia", "agency", "property", "meta", "imovel", "cpl"):
        assert word not in out


def test_every_table_declares_its_tier_and_is_service_only():
    out = sql()
    for t in DECISIONS_TABLES:
        name = f"{SCHEMA}.dec_{t}"
        assert f"COMMENT ON TABLE {name} IS 'tier:org';" in out
        assert f"ALTER TABLE {name} ENABLE ROW LEVEL SECURITY;" in out
        assert f"REVOKE ALL ON {name} FROM PUBLIC, anon, authenticated;" in out
        assert f"GRANT SELECT ON {name} TO authenticated" not in out
        assert f"CREATE TRIGGER dec_{t}_append_only" in out


def test_there_is_no_status_column():
    assert not re.search(r"^\s+status\s", sql(), re.M)


def test_the_rpcs_are_definer_pinned_and_service_role_only():
    out = sql()
    for rpc in ("dec_record(UUID, JSONB)", "dec_open_session(UUID, JSONB)"):
        assert f"REVOKE EXECUTE ON FUNCTION {SCHEMA}.{rpc} FROM PUBLIC, anon, authenticated;" in out
        assert f"GRANT EXECUTE ON FUNCTION {SCHEMA}.{rpc} TO service_role;" in out
    assert "pg_advisory_xact_lock" in out
    assert out.count("SET search_path = pg_catalog, decx, pg_temp") >= 7  # 2 RPCs + 5 guards


def test_config_rejects_unsafe_input():
    base = dict(schema=SCHEMA, kinds=("a",), reasons=("b",), parties=("c",))
    for bad in ({"table_prefix": "A-"}, {"schema": "x; drop"}, {"kinds": ()}, {"reasons": ("Not Slug",)},
                {"metrics": {"cpl": "sideways"}}, {"default_review_after_days": 0}):
        with pytest.raises(ValueError):
            DecisionsConfig(**{**base, **bad})


def test_every_guard_the_generator_emits_has_a_probe_and_nothing_is_probed_twice():
    out = sql()
    declared = {p.guard_name for p in decisions_guard_probes(SCHEMA)}
    emitted = set(re.findall(r"CREATE UNIQUE INDEX IF NOT EXISTS (\w+)", out))
    emitted |= set(re.findall(r"CONSTRAINT (\w+) CHECK", out))
    emitted |= set(re.findall(r"CREATE TRIGGER (\w+)", out))
    assert emitted == declared
    keys = [p.probe_key for p in decisions_guard_probes(SCHEMA)]
    assert len(keys) == len(set(keys))


def test_the_fake_store_mirrors_every_unique_index_of_the_ddl():
    mirrored = {uk.name for spec in table_specs(example_config()).values() for uk in spec.unique}
    assert mirrored == set(re.findall(r"CREATE UNIQUE INDEX IF NOT EXISTS (\w+)", sql()))


def test_the_organ_is_registered_and_its_registry_output_matches_the_generator():
    from noctusai_seed.organs import ORGAN_REGISTRY, organ_guard_probes, organ_migration_sql

    spec = ORGAN_REGISTRY["decisions"]
    assert organ_migration_sql("decisions", SCHEMA).startswith(spec.migration_header)
    assert organ_migration_sql("decisions", SCHEMA) == decisions_migration(DecisionsConfig.for_ddl(SCHEMA))
    assert {p.probe_key for p in organ_guard_probes("decisions", SCHEMA)} == {p.probe_key for p in decisions_guard_probes(SCHEMA)}


_REAL = pytest.mark.skipif(**pglite_replay_skipif())

PRELUDE = f"""
CREATE SCHEMA IF NOT EXISTS {SCHEMA};
CREATE OR REPLACE FUNCTION public.current_org_id_for(text) RETURNS uuid LANGUAGE sql STABLE AS $$ SELECT NULL::uuid $$;
"""


def _need(cond: str, msg: str) -> str:
    return f"IF NOT ({cond}) THEN RAISE EXCEPTION '{msg}: %', r; END IF;"


def _open(extra: str = "") -> str:
    return (f"{SCHEMA}.dec_record(o, jsonb_build_object('event','opened','session_id',s,'kind','k','reason_code','r','owner_party','p',"
            f"'subjects', jsonb_build_array(jsonb_build_object('kind','a','ref','b')){extra}))")


def _ev(event: str, extra: str = "") -> str:
    return f"{SCHEMA}.dec_record(o, jsonb_build_object('event','{event}','decision_id',d{extra}))"


def _refused(call: str, text: str) -> str:
    return f"""BEGIN
    r := {call};
    RAISE EXCEPTION 'accepted: {text}';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM <> '{text}' THEN RAISE; END IF;
  END;"""


def _case(body: str) -> str:
    return f"""DO $$ DECLARE o uuid := gen_random_uuid(); o2 uuid := gen_random_uuid(); s uuid; d uuid; r jsonb;
BEGIN
  r := {SCHEMA}.dec_open_session(o, jsonb_build_object('scope_kind','acct','scope_ref','1','held_at','2026-12-03T14:00:00Z','kind','weekly',
       'participants', jsonb_build_array(jsonb_build_object('role','analyst','party','agency'))));
  s := (r->>'session_id')::uuid;
  {body}
END $$;"""


SCENARIOS = {
    "a session lands with its participants and a decision with its subjects and opened event": f"""
  {_need(f"(SELECT count(*) FROM {SCHEMA}.dec_participants WHERE org_id = o AND session_id = s) = 1", 'participants')}
  r := {_open(",'review_on','2026-12-17','trigger_metric','cpl','trigger_value',42,'trigger_captured_at','2026-12-03T10:00:00Z'")};
  d := (r->>'decision_id')::uuid;
  {_need(f"(SELECT count(*) FROM {SCHEMA}.dec_subjects WHERE decision_id = d) = 1", 'subject')}
  {_need(f"(SELECT count(*) FROM {SCHEMA}.dec_events WHERE decision_id = d AND event = 'opened') = 1", 'opened')}
  {_need(f"(SELECT trigger_value FROM {SCHEMA}.dec_decisions WHERE id = d) = 42", 'trigger stored')}""",
    "done then graded once; one outcome per decision": f"""
  r := {_open()}; d := (r->>'decision_id')::uuid;
  {_refused(_ev('graded', ",'grade','improved'"), 'dec_not_done')}
  r := {_ev('marked_done')};
  {_refused(_ev('marked_not_done'), 'dec_not_open')}
  {_refused(_ev('cancelled'), 'dec_not_open')}
  r := {_ev('graded', ",'grade','improved','after_metric','cpl','after_value',30,'delta',-12")};
  {_need("r->>'changed' = 'true'", 'graded')}
  {_refused(_ev('graded', ",'grade','worsened'"), 'dec_already_graded')}""",
    "the overdue flag is once-only and only for open decisions": f"""
  r := {_open()}; d := (r->>'decision_id')::uuid;
  r := {_ev('follow_up_overdue')};
  r := {_ev('follow_up_overdue')};
  {_need("r->>'changed' = 'false'", 'noop')}
  {_need(f"(SELECT count(*) FROM {SCHEMA}.dec_events WHERE decision_id = d AND event = 'follow_up_overdue') = 1", 'one flag')}
  r := {_ev('cancelled')};
  r := {_open()}; d := (r->>'decision_id')::uuid;
  r := {_ev('marked_done')};
  {_refused(_ev('follow_up_overdue'), 'dec_not_open')}""",
    "an unknown decision or a session of another org is refused and records nothing": f"""
  {_refused(_ev('marked_done').replace(",d))", ",gen_random_uuid()))"), 'dec_not_found')}
  {_refused(_open().replace('dec_record(o,', 'dec_record(o2,'), 'dec_not_found')}
  {_need(f"(SELECT count(*) FROM {SCHEMA}.dec_decisions WHERE org_id = o2) = 0", 'nothing partial')}""",
    "a trigger metric needs its value and capture time (CHECK)": f"""
  BEGIN
    r := {_open(",'trigger_metric','cpl'")};
    RAISE EXCEPTION 'trigger without value accepted';
  EXCEPTION WHEN check_violation THEN NULL;
  END;
  {_need(f"(SELECT count(*) FROM {SCHEMA}.dec_decisions WHERE org_id = o) = 0", 'rolled back')}""",
    "every table is append-only for the service role too": f"""
  r := {_open()}; d := (r->>'decision_id')::uuid;
  BEGIN UPDATE {SCHEMA}.dec_sessions SET notes = 'x' WHERE org_id = o; RAISE EXCEPTION 'UPDATE allowed';
  EXCEPTION WHEN insufficient_privilege THEN NULL; END;
  BEGIN DELETE FROM {SCHEMA}.dec_decisions WHERE org_id = o; RAISE EXCEPTION 'DELETE allowed';
  EXCEPTION WHEN insufficient_privilege THEN NULL; END;
  BEGIN UPDATE {SCHEMA}.dec_events SET note = 'x' WHERE org_id = o; RAISE EXCEPTION 'UPDATE allowed';
  EXCEPTION WHEN insufficient_privilege THEN NULL; END;""",
}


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
        {"product": SCHEMA, "file": "decisions_migration", "sql": sql(), "mode": "file", "twice": True},
        *({"product": SCHEMA, "file": f"scenario: {n}", "sql": _case(b), "mode": "file", "twice": False} for n, b in SCENARIOS.items()),
    ]
    out = _replay(steps)
    assert out.get("ok"), out
    failed = {s["file"]: s["failures"] for s in out["steps"] if s["failures"]}
    assert not failed, failed
