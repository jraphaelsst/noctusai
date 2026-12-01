"""The generated DDL: shape, access tier, guard-probe completeness, the registry entry; and (PGlite) a REAL Postgres replay."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest

from noctusai_lib.domain.notification_dispatch import (
    NOTIFICATION_DISPATCH_MIGRATION_HEADER,
    NotificationDispatchConfig,
    notification_dispatch_guard_probes,
    notification_dispatch_migration,
)
from noctusai_lib.domain.notification_dispatch.store import table_specs
from noctusai_lib.testing.pglite import pglite_replay_skipif

SCHEMA = "ntfx"
ROOT = Path(__file__).resolve().parents[6]
NODE_DIR = ROOT / "mcp" / "noctusai" / "node"
HARNESS = NODE_DIR / "migration_replay" / "replay.mjs"
STUBS = NODE_DIR / "migration_replay" / "stubs.sql"
TABLES = ("ntf_notificacoes", "ntf_preferencias", "ntf_config", "ntf_events")
RPCS = ("ntf_agendar(UUID, JSONB)", "ntf_transicionar(UUID, UUID, TEXT[], TEXT, JSONB, JSONB)",
        "ntf_reivindicar(TEXT, INTEGER, INTEGER)", "ntf_salvar_preferencias(UUID, JSONB)", "ntf_salvar_config(UUID, JSONB)")


def sql() -> str:
    return notification_dispatch_migration(SCHEMA)


def test_header_and_cfg_form_render_the_same():
    assert sql().startswith(NOTIFICATION_DISPATCH_MIGRATION_HEADER)
    cfg = NotificationDispatchConfig(schema=SCHEMA, product="p", sender_agent_key="notificacoes-p")
    assert notification_dispatch_migration(cfg) == sql()


def test_every_table_declares_its_tier_and_is_service_only():
    out = sql()
    for t in TABLES:
        name = f"{SCHEMA}.{t}"
        assert f"COMMENT ON TABLE {name} IS 'tier:org';" in out
        assert f"ALTER TABLE {name} ENABLE ROW LEVEL SECURITY;" in out
        assert f"REVOKE ALL ON {name} FROM PUBLIC, anon, authenticated;" in out
        assert f"GRANT SELECT ON {name} TO authenticated" not in out


def test_every_rpc_is_definer_pinned_and_service_role_only():
    out = sql()
    for rpc in RPCS:
        assert f"REVOKE EXECUTE ON FUNCTION {SCHEMA}.{rpc} FROM PUBLIC, anon, authenticated;" in out
        assert f"GRANT EXECUTE ON FUNCTION {SCHEMA}.{rpc} TO service_role;" in out
    assert out.count(f"SET search_path = pg_catalog, {SCHEMA}, pg_temp") >= 6
    assert "FOR UPDATE SKIP LOCKED" in out and "pg_advisory_xact_lock" in out
    assert "ARRAY[]" not in out


def test_every_guard_the_generator_emits_has_a_probe_and_nothing_is_probed_twice():
    out = sql()
    probes = notification_dispatch_guard_probes(SCHEMA)
    declared = {p.guard_name for p in probes}
    emitted = set(re.findall(r"CREATE UNIQUE INDEX IF NOT EXISTS (\w+)", out))
    emitted |= set(re.findall(r"CONSTRAINT (\w+) CHECK", out))
    emitted |= set(re.findall(r"CREATE TRIGGER (\w+)", out))
    assert emitted == declared
    keys = [p.probe_key for p in probes]
    assert len(keys) == len(set(keys))


def test_the_fake_store_mirrors_every_unique_index_of_the_ddl():
    cfg = NotificationDispatchConfig(schema=SCHEMA, product="p", sender_agent_key="notificacoes-p")
    mirrored = {uk.name for spec in table_specs(cfg).values() for uk in spec.unique}
    assert mirrored == set(re.findall(r"CREATE UNIQUE INDEX IF NOT EXISTS (\w+)", sql()))


def test_the_organ_is_registered_and_its_registry_output_matches_the_generator():
    from noctusai_seed.organs import ORGAN_REGISTRY, organ_guard_probes, organ_migration_sql

    spec = ORGAN_REGISTRY["notification_dispatch"]
    assert organ_migration_sql("notification_dispatch", SCHEMA).startswith(spec.migration_header)
    assert organ_migration_sql("notification_dispatch", SCHEMA) == sql()
    assert ({p.probe_key for p in organ_guard_probes("notification_dispatch", SCHEMA)}
            == {p.probe_key for p in notification_dispatch_guard_probes(SCHEMA)})


_REAL = pytest.mark.skipif(**pglite_replay_skipif())

PRELUDE = f"""
CREATE SCHEMA IF NOT EXISTS {SCHEMA};
CREATE OR REPLACE FUNCTION public.current_org_id_for(text) RETURNS uuid LANGUAGE sql STABLE AS $$ SELECT NULL::uuid $$;
"""


def _need(cond: str, msg: str) -> str:
    return f"IF NOT ({cond}) THEN RAISE EXCEPTION '{msg}: %', r; END IF;"


def _agendar(org: str = "o", idem: str = "k1", quando: str = "now() - interval '1 minute'") -> str:
    return (f"{SCHEMA}.ntf_agendar({org}, jsonb_build_object('tipo','agenda.lembrete','principal_kind','user','principal_id','u1',"
            f"'ref_kind','agenda_evento','ref_id','e1','agendada_para',{quando},'canais',jsonb_build_array('whatsapp','email'),"
            f"'idem_key','{idem}','remetente','notificacoes-x'))")


def _refused(call: str, text: str) -> str:
    return f"""BEGIN
    r := {call};
    RAISE EXCEPTION 'accepted: {text}';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM <> '{text}' THEN RAISE; END IF;
  END;"""


def _case(body: str) -> str:
    return f"""DO $$ DECLARE o uuid := gen_random_uuid(); o2 uuid := gen_random_uuid(); v_id uuid; r jsonb;
BEGIN
  {body}
END $$;"""


_EV = f"(SELECT count(*) FROM {SCHEMA}.ntf_events WHERE org_id = o"

SCENARIOS = {
    "scheduling is idempotent and logs one agendada event": f"""
  r := {_agendar()};
  {_need("r->>'changed' = 'true'", 'first')}
  r := {_agendar()};
  {_need("r->>'changed' = 'false'", 'replay')}
  {_need(_EV + " AND evento = 'agendada') = 1", 'one event')}""",
    "claim leases due rows, transition is a compare-and-set with the lease owner": f"""
  r := {_agendar()};
  v_id := (r->'row'->>'id')::uuid;
  r := {SCHEMA}.ntf_reivindicar('w1', 10, 300);
  {_need("jsonb_array_length(r->'itens') >= 1", 'claimed')}
  {_need(f"(SELECT status FROM {SCHEMA}.ntf_notificacoes WHERE id = v_id) = 'enviando'", 'enviando')}
  {_refused(f"{SCHEMA}.ntf_transicionar(o, v_id, ARRAY['enviando'], 'enviada', jsonb_build_object('worker_id','w2'), jsonb_build_array(jsonb_build_object('evento','enviada','canal','email')))", 'ntf_lease_perdida')}
  r := {SCHEMA}.ntf_transicionar(o, v_id, ARRAY['enviando'], 'enviada',
        jsonb_build_object('worker_id','w1','canais_entregues', jsonb_build_array('email','whatsapp')),
        jsonb_build_array(jsonb_build_object('evento','enviada','canal','email'), jsonb_build_object('evento','enviada','canal','whatsapp')));
  {_need("r->'row'->>'status' = 'enviada' AND r->'row'->>'worker_id' IS NULL", 'sent')}
  {_need(_EV + " AND evento = 'enviada') = 2", 'two deliveries')}
  {_refused(f"{SCHEMA}.ntf_transicionar(o, v_id, ARRAY['agendada'], 'cancelada', '{{}}'::jsonb, jsonb_build_array(jsonb_build_object('evento','cancelada')))", 'ntf_estado_invalido')}
  {_refused(f"{SCHEMA}.ntf_transicionar(o2, v_id, ARRAY['enviada'], 'cancelada', '{{}}'::jsonb, jsonb_build_array(jsonb_build_object('evento','cancelada')))", 'ntf_nao_encontrada')}
  {_refused(f"{SCHEMA}.ntf_transicionar(o, v_id, ARRAY['enviada'], 'enviada', '{{}}'::jsonb, '[]'::jsonb)", 'ntf_evento_obrigatorio')}""",
    "future rows are not claimed and the next due time is returned": f"""
  r := {_agendar(idem='fut', quando="now() + interval '1 hour'")};
  v_id := (r->'row'->>'id')::uuid;
  r := {SCHEMA}.ntf_reivindicar('w1', 10, 300);
  {_need(f"NOT EXISTS (SELECT 1 FROM jsonb_array_elements(r->'itens') x WHERE (x->>'id')::uuid = v_id)", 'not claimed')}
  {_need("r->>'proxima' IS NOT NULL", 'proxima')}""",
    "preferences and config log changes without values": f"""
  r := {SCHEMA}.ntf_salvar_preferencias(o, jsonb_build_object('principal_kind','user','principal_id','u1',
        'canais', jsonb_build_array('whatsapp'), 'whatsapp_e164','+5511999998888','silencio_inicio','22:00','silencio_fim','07:00'));
  {_need("r->>'changed' = 'true'", 'created')}
  r := {SCHEMA}.ntf_salvar_preferencias(o, jsonb_build_object('principal_kind','user','principal_id','u1',
        'canais', jsonb_build_array('whatsapp'), 'whatsapp_e164','+5511999998888','silencio_inicio','22:00','silencio_fim','07:00'));
  {_need("r->>'changed' = 'false'", 'same')}
  {_need(f"NOT EXISTS (SELECT 1 FROM {SCHEMA}.ntf_events WHERE org_id = o AND detalhe::text LIKE '%5511999998888%')", 'no pii')}
  r := {SCHEMA}.ntf_salvar_config(o, jsonb_build_object('modo','equipe'));
  {_need(_EV + " AND evento = 'config_alterada' AND detalhe->>'modo_de' = 'somente_dono') = 1", 'config logged')}""",
    "events are append-only for the service role too": f"""
  r := {_agendar(idem='ao')};
  BEGIN
    UPDATE {SCHEMA}.ntf_events SET motivo = 'x' WHERE org_id = o;
    RAISE EXCEPTION 'UPDATE allowed';
  EXCEPTION WHEN insufficient_privilege THEN NULL;
  END;
  BEGIN
    DELETE FROM {SCHEMA}.ntf_events WHERE org_id = o;
    RAISE EXCEPTION 'DELETE allowed';
  EXCEPTION WHEN insufficient_privilege THEN NULL;
  END;""",
}


def _probe_case(body: str, declare: str) -> str:
    return f"""DO $$ DECLARE v_org uuid := gen_random_uuid(); {declare}
BEGIN
  BEGIN
    {body}
    RAISE EXCEPTION 'noc_probe_accepted';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM = 'noc_probe_accepted' THEN RAISE EXCEPTION 'guard did not refuse'; END IF;
  END;
END $$;"""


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
        {"product": SCHEMA, "file": "notification_dispatch_migration", "sql": sql(), "mode": "file", "twice": True},
        *({"product": SCHEMA, "file": f"scenario: {n}", "sql": _case(b), "mode": "file", "twice": False} for n, b in SCENARIOS.items()),
        *({"product": SCHEMA, "file": f"probe: {p.probe_key}", "sql": _probe_case(p.body, p.declare or ""), "mode": "file",
           "twice": False} for p in notification_dispatch_guard_probes(SCHEMA)),
    ]
    out = _replay(steps)
    assert out.get("ok"), out
    failed = {s["file"]: s["failures"] for s in out["steps"] if s["failures"]}
    assert not failed, failed
