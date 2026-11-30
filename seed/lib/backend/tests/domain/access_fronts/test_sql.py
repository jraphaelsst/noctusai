"""The generated DDL: shape, access tier, definer lockdown, guard-probe completeness, the registry entry; and (PGlite) a REAL
Postgres replay of every RPC, the append-only guard, `af_decidir` against the Python decision table, and `pode_frente` under a
real `authenticated` JWT."""
from __future__ import annotations

import itertools
import json
import re
import subprocess
from pathlib import Path

import pytest

from noctusai_lib.domain.access_fronts import (
    ACCESS_FRONTS_MIGRATION_HEADER,
    ACCESS_FRONTS_TABLES,
    AccessFrontsConfig,
    access_fronts_guard_probes,
    access_fronts_migration,
    decide,
    restrictive_front_policy_sql,
    table_specs,
)
from noctusai_lib.domain.access_fronts.sql import DECIDE_RPC, INTENT_RPCS, PODE_FRENTE_FN
from noctusai_lib.domain.access_fronts.types import MODOS, NIVEIS
from noctusai_lib.testing.pglite import pglite_replay_skipif

SCHEMA = "afx"
ROOT = Path(__file__).resolve().parents[6]
NODE_DIR = ROOT / "mcp" / "noctusai" / "node"
HARNESS = NODE_DIR / "migration_replay" / "replay.mjs"
STUBS = NODE_DIR / "migration_replay" / "stubs.sql"


def sql() -> str:
    return access_fronts_migration(AccessFrontsConfig(schema=SCHEMA))


def test_header_and_schema_binding():
    assert sql().startswith(ACCESS_FRONTS_MIGRATION_HEADER)
    with pytest.raises(ValueError, match="cfg.schema"):
        access_fronts_migration(AccessFrontsConfig(schema=SCHEMA), "other")


@pytest.mark.parametrize("table", ACCESS_FRONTS_TABLES)
def test_every_table_declares_its_tier_and_is_service_only(table):
    out, name = sql(), f"{SCHEMA}.af_{table}"
    assert f"COMMENT ON TABLE {name} IS 'tier:org';" in out
    assert f"ALTER TABLE {name} ENABLE ROW LEVEL SECURITY;" in out
    assert f"REVOKE ALL ON {name} FROM PUBLIC, anon, authenticated;" in out
    assert f"GRANT SELECT ON {name} TO authenticated" not in out


def test_every_definer_function_is_pinned_and_revoked_from_callers():
    out = sql()
    fns = re.findall(rf"CREATE OR REPLACE FUNCTION {SCHEMA}\.(\w+)\(", out)
    assert set(INTENT_RPCS.values()) | {DECIDE_RPC, PODE_FRENTE_FN} <= set(fns)
    for fn in fns:
        assert re.search(rf"REVOKE (EXECUTE|ALL) ON FUNCTION {SCHEMA}\.{fn}\([^)]*\) FROM PUBLIC, anon, authenticated;", out), fn
    assert out.count(f"SET search_path = pg_catalog, {SCHEMA}, pg_temp") >= len(fns)
    assert "STABLE SECURITY DEFINER" in out.split(f"FUNCTION {SCHEMA}.{PODE_FRENTE_FN}(")[1][:400]
    assert "ARRAY[]" not in out.replace("ARRAY[]::", "")


def test_the_restrictive_policy_helper_grants_the_rls_helper_with_a_verified_marker():
    out = restrictive_front_policy_sql(SCHEMA, "dem_demandas", "central_demandas", command="SELECT")
    assert "AS RESTRICTIVE" in out and "FOR SELECT" in out
    assert f"(SELECT {SCHEMA}.{PODE_FRENTE_FN}(org_id, 'central_demandas', 'read'))" in out
    assert f"-- secdef-execute-ok: rls-helper" in out
    assert f"GRANT EXECUTE ON FUNCTION {SCHEMA}.{PODE_FRENTE_FN}(UUID, TEXT, TEXT) TO authenticated;" in out
    assert "'write'" in restrictive_front_policy_sql(SCHEMA, "t", "permutas", command="UPDATE")
    with pytest.raises(ValueError):
        restrictive_front_policy_sql(SCHEMA, "t", "Bad Key")


def test_config_rejects_unsafe_identifiers():
    for bad in ({"table_prefix": "A-"}, {"schema": "x; drop"}):
        with pytest.raises(ValueError):
            AccessFrontsConfig(**{"schema": SCHEMA, **bad})


def test_every_guard_the_generator_emits_has_a_probe_and_nothing_is_probed_twice():
    out = sql()
    declared = {p.guard_name for p in access_fronts_guard_probes(SCHEMA)}
    emitted = set(re.findall(r"CREATE UNIQUE INDEX IF NOT EXISTS (\w+)", out))
    emitted |= set(re.findall(r"CONSTRAINT (\w+) CHECK", out))
    emitted |= set(re.findall(r"CREATE TRIGGER (\w+)", out))
    assert emitted == declared
    keys = [p.probe_key for p in access_fronts_guard_probes(SCHEMA)]
    assert len(keys) == len(set(keys))


def test_the_fake_store_mirrors_every_unique_index_of_the_ddl():
    mirrored = {uk.name for spec in table_specs(AccessFrontsConfig(schema=SCHEMA)).values() for uk in spec.unique}
    assert mirrored == set(re.findall(r"CREATE UNIQUE INDEX IF NOT EXISTS (\w+)", sql()))


def test_the_organ_is_registered_and_its_registry_output_matches_the_generator():
    from noctusai_seed.organs import ORGAN_REGISTRY, organ_guard_probes, organ_migration_sql

    spec = ORGAN_REGISTRY["access_fronts"]
    assert organ_migration_sql("access_fronts", SCHEMA).startswith(spec.migration_header)
    assert organ_migration_sql("access_fronts", SCHEMA) == access_fronts_migration(AccessFrontsConfig(schema=SCHEMA))
    assert {p.probe_key for p in organ_guard_probes("access_fronts", SCHEMA)} == {
        p.probe_key for p in access_fronts_guard_probes(SCHEMA)
    }


# -- a REAL Postgres (PGlite) --------------------------------------------------------------------------------------------

_REAL = pytest.mark.skipif(**pglite_replay_skipif())

PRELUDE = f"""
CREATE SCHEMA IF NOT EXISTS {SCHEMA};
CREATE OR REPLACE FUNCTION public.current_org_id_for(text) RETURNS uuid LANGUAGE sql STABLE AS $$ SELECT NULL::uuid $$;
CREATE TABLE IF NOT EXISTS public.org_memberships (
    user_id uuid NOT NULL, org_id uuid NOT NULL, org_role text NOT NULL DEFAULT 'member', status text NOT NULL DEFAULT 'active'
);
"""


def _need(cond: str, msg: str) -> str:
    return f"IF NOT ({cond}) THEN RAISE EXCEPTION '{msg}: %', r; END IF;"


def _rpc(intent: str, row: str, org: str = "o") -> str:
    return f"{SCHEMA}.{INTENT_RPCS[intent]}({org}, jsonb_build_object({row}))"


def _refused(call: str, text: str) -> str:
    return f"""BEGIN
    r := {call};
    RAISE EXCEPTION 'accepted: {text}';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM <> '{text}' THEN RAISE; END IF;
  END;"""


def _case(body: str) -> str:
    return f"""DO $$ DECLARE o uuid := gen_random_uuid(); o2 uuid := gen_random_uuid(); u uuid := gen_random_uuid();
  a uuid := gen_random_uuid(); r jsonb; b boolean;
BEGIN
  {body}
END $$;"""


def _count(where: str) -> str:
    return f"(SELECT count(*) FROM {SCHEMA}.af_events WHERE {where})"


SETUP = f"""
  r := {_rpc('cadastrar_frente', "'key','permutas','label','Permutas'")};
  r := {_rpc('cadastrar_frente', "'key','juridico','label','Jurídico'")};
  r := {_rpc('criar_perfil', "'key','op','label','Op'")};
  r := {_rpc('conceder_frente', "'profile_key','op','front_key','permutas','nivel','read'")};
  r := {_rpc('vincular_principal', "'principal_kind','agent','principal_id','julia','profile_key','op'")};"""

SCENARIOS = {
    "each intent writes its state and exactly one event; a repeat is a no-op": f"""
  {SETUP}
  {_need(_count("org_id = o") + " = 5", 'five events')}
  r := {_rpc('conceder_frente', "'profile_key','op','front_key','permutas','nivel','read'")};
  {_need("r->>'changed' = 'false'", 'repeat grant is a no-op')}
  r := {_rpc('cadastrar_frente', "'key','permutas','label','Permutas'")};
  {_need(_count("org_id = o") + " = 5", 'no event for no-ops')}
  r := {_rpc('conceder_frente', "'profile_key','op','front_key','permutas','nivel','write'")};
  {_need(f"(SELECT nivel FROM {SCHEMA}.af_profile_fronts WHERE org_id = o) = 'write'", 'nivel changed')}
  r := {_rpc('alterar_modo', "'modo','aplicar','actor_kind','user','actor_id',u::text")};
  {_need(_count("org_id = o AND event = 'modo_alterado' AND modo_de = 'desligado' AND modo_para = 'aplicar' AND actor_id = u::text") + " = 1", 'modo event')}
  r := {_rpc('revogar_frente', "'profile_key','op','front_key','permutas'")};
  {_need(f"NOT EXISTS (SELECT 1 FROM {SCHEMA}.af_profile_fronts WHERE org_id = o)", 'revoked')}
  r := {_rpc('desvincular_principal', "'principal_kind','agent','principal_id','julia'")};
  {_need(f"NOT EXISTS (SELECT 1 FROM {SCHEMA}.af_principals WHERE org_id = o)", 'unlinked')}
  {_need(_count("org_id = o AND event IN ('frente_revogada','principal_desvinculado')") + " = 2", 'removal events')}""",
    "refusals are typed and record nothing": f"""
  {_refused(_rpc('conceder_frente', "'profile_key','nope','front_key','permutas','nivel','read'"), 'af_perfil_inexistente')}
  r := {_rpc('criar_perfil', "'key','op','label','Op'")};
  {_refused(_rpc('conceder_frente', "'profile_key','op','front_key','nope','nivel','read'"), 'af_frente_inexistente')}
  {_refused(_rpc('vincular_principal', "'principal_kind','user','principal_id',u::text,'profile_key','nope'"), 'af_perfil_inexistente')}
  {_refused(_rpc('alterar_modo', "'modo','ligado'"), 'af_invalido')}
  {_need(_count("org_id = o") + " = 1", 'only perfil_criado')}""",
    "orgs are isolated": f"""
  {SETUP}
  {_refused(_rpc('vincular_principal', "'principal_kind','agent','principal_id','julia','profile_key','op'", org='o2'), 'af_perfil_inexistente')}
  r := {SCHEMA}.{DECIDE_RPC}(o2, 'agent', 'julia', 'permutas', 'read', false);
  {_need("r->>'permitido' = 'false'", 'other org sees no grant')}""",
    "events are append-only for the service role too": f"""
  {SETUP}
  BEGIN
    UPDATE {SCHEMA}.af_events SET note = 'x' WHERE org_id = o;
    RAISE EXCEPTION 'UPDATE allowed';
  EXCEPTION WHEN insufficient_privilege THEN NULL;
  END;
  BEGIN
    DELETE FROM {SCHEMA}.af_events WHERE org_id = o;
    RAISE EXCEPTION 'DELETE allowed';
  EXCEPTION WHEN insufficient_privilege THEN NULL;
  END;""",
    "an inactive front grants nothing": f"""
  {SETUP}
  r := {SCHEMA}.{DECIDE_RPC}(o, 'agent', 'julia', 'permutas', 'read', false);
  {_need("r->>'permitido' = 'true'", 'granted while active')}
  r := {_rpc('cadastrar_frente', "'key','permutas','label','Permutas','ativo',false")};
  {_need(_count("org_id = o AND event = 'frente_atualizada'") + " = 1", 'update event')}
  r := {SCHEMA}.{DECIDE_RPC}(o, 'agent', 'julia', 'permutas', 'read', false);
  {_need("r->>'permitido' = 'false'", 'inactive front denies')}""",
    "pode_frente reads auth.uid() and the org role under a real authenticated JWT": f"""
  {SETUP}
  r := {_rpc('alterar_modo', "'modo','aplicar'")};
  r := {_rpc('vincular_principal', "'principal_kind','user','principal_id',u::text,'profile_key','op'")};
  INSERT INTO public.org_memberships (user_id, org_id, org_role) VALUES (u, o, 'member'), (a, o, 'admin');
  PERFORM set_config('request.jwt.claim.sub', u::text, true);
  b := {SCHEMA}.{PODE_FRENTE_FN}(o, 'permutas', 'read');
  IF NOT b THEN RAISE EXCEPTION 'granted user denied'; END IF;
  b := {SCHEMA}.{PODE_FRENTE_FN}(o, 'permutas', 'write');
  IF b THEN RAISE EXCEPTION 'read grant allowed write'; END IF;
  b := {SCHEMA}.{PODE_FRENTE_FN}(o, 'juridico', 'read');
  IF b THEN RAISE EXCEPTION 'ungranted front allowed'; END IF;
  PERFORM set_config('request.jwt.claim.sub', a::text, true);
  b := {SCHEMA}.{PODE_FRENTE_FN}(o, 'juridico', 'write');
  IF NOT b THEN RAISE EXCEPTION 'admin denied'; END IF;
  b := {SCHEMA}.{PODE_FRENTE_FN}(o2, 'juridico', 'read');
  IF NOT b THEN RAISE EXCEPTION 'desligado org denied a user'; END IF;
  PERFORM set_config('request.jwt.claim.sub', '', true);
  b := {SCHEMA}.{PODE_FRENTE_FN}(o2, 'juridico', 'read');
  IF b THEN RAISE EXCEPTION 'no uid allowed'; END IF;""",
}


def _decision_matrix() -> str:
    """`af_decidir` == the Python `decide` over every (modo x kind x admin x grant x nivel) combination."""
    grants = {None: "nobody", "read": "julia", "write": "julia_w"}
    lines = [
        SETUP,
        "  r := " + _rpc("criar_perfil", "'key','opw','label','OpW'") + ";",
        "  r := " + _rpc("conceder_frente", "'profile_key','opw','front_key','permutas','nivel','write'") + ";",
        "  r := " + _rpc("vincular_principal", "'principal_kind','agent','principal_id','julia_w','profile_key','opw'") + ";",
        "  r := " + _rpc("vincular_principal", "'principal_kind','user','principal_id','julia','profile_key','op'") + ";",
        "  r := " + _rpc("vincular_principal", "'principal_kind','user','principal_id','julia_w','profile_key','opw'") + ";",
    ]
    for modo in MODOS:
        lines.append("  r := " + _rpc("alterar_modo", f"'modo','{modo}'") + ";")
        for kind, admin, conc, nivel in itertools.product(("user", "agent"), (False, True), grants, NIVEIS):
            pid = grants[conc]
            d = decide(modo=modo, kind=kind, principal_id=pid, is_admin=admin, concedido=conc, nivel=nivel)
            lines.append(f"  r := {SCHEMA}.{DECIDE_RPC}(o, '{kind}', '{pid}', 'permutas', '{nivel}', {str(admin).lower()});")
            lines.append("  " + _need(
                f"r->>'permitido' = '{str(d.permitido).lower()}' AND r->>'motivo' = '{d.motivo}' "
                f"AND r->>'negacao_observada' = '{str(d.negacao_observada).lower()}'", f"{modo}/{kind}/{admin}/{conc}/{nivel}"))
    return "\n".join(lines)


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
def test_the_ddl_applies_twice_and_the_rpcs_decision_and_guards_behave_on_a_real_postgres():
    scenarios = {**SCENARIOS, "af_decidir mirrors the python decision table": _decision_matrix()}
    steps = [
        {"product": SCHEMA, "file": "prelude", "sql": PRELUDE, "mode": "file", "twice": False},
        {"product": SCHEMA, "file": "access_fronts_migration", "sql": sql(), "mode": "file", "twice": True},
        {"product": SCHEMA, "file": "restrictive_policy", "mode": "file", "twice": True,
         "sql": f"CREATE TABLE IF NOT EXISTS {SCHEMA}.pilot (id uuid PRIMARY KEY, org_id uuid NOT NULL);\n"
                f"ALTER TABLE {SCHEMA}.pilot ENABLE ROW LEVEL SECURITY;\n"
                + restrictive_front_policy_sql(SCHEMA, "pilot", "permutas", command="SELECT")},
        *({"product": SCHEMA, "file": f"scenario: {n}", "sql": _case(b), "mode": "file", "twice": False} for n, b in scenarios.items()),
    ]
    out = _replay(steps)
    assert out.get("ok"), out
    failed = {s["file"]: s["failures"] for s in out["steps"] if s["failures"]}
    assert not failed, failed
