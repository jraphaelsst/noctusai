"""The generated DDL: shape, access tier, guard-probe completeness; and (PGlite) a REAL Postgres replay of the tables + RPCs."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest

from noctusai_lib.domain.outbox import OUTBOX_MIGRATION_HEADER, OutboxConfig, outbox_guard_probes, outbox_migration, table_specs
from noctusai_lib.testing.pglite import pglite_replay_skipif

SCHEMA = "obxx"
ROOT = Path(__file__).resolve().parents[6]
NODE_DIR = ROOT / "mcp" / "noctusai" / "node"
HARNESS = NODE_DIR / "migration_replay" / "replay.mjs"
STUBS = NODE_DIR / "migration_replay" / "stubs.sql"


def sql() -> str:
    return outbox_migration(OutboxConfig(schema=SCHEMA))


def test_header_and_schema_binding():
    assert sql().startswith(OUTBOX_MIGRATION_HEADER)
    with pytest.raises(ValueError, match="cfg.schema"):
        outbox_migration(OutboxConfig(schema=SCHEMA), "other")


@pytest.mark.parametrize("table", ["obx_mensagens", "obx_events"])
def test_every_table_declares_its_tier_and_is_service_only(table):
    out, name = sql(), f"{SCHEMA}.{table}"
    assert f"COMMENT ON TABLE {name} IS 'tier:org';" in out
    assert f"ALTER TABLE {name} ENABLE ROW LEVEL SECURITY;" in out
    assert f"REVOKE ALL ON {name} FROM PUBLIC, anon, authenticated;" in out
    assert f"GRANT SELECT ON {name} TO authenticated" not in out


@pytest.mark.parametrize("rpc", ["obx_enfileirar(UUID, JSONB)", "obx_transicionar(UUID, UUID, JSONB)",
                                 "obx_reservar(TIMESTAMPTZ, INTEGER, INTEGER, TEXT[])"])
def test_every_rpc_is_definer_pinned_and_service_role_only(rpc):
    out = sql()
    assert f"REVOKE EXECUTE ON FUNCTION {SCHEMA}.{rpc} FROM PUBLIC, anon, authenticated;" in out
    assert f"GRANT EXECUTE ON FUNCTION {SCHEMA}.{rpc} TO service_role;" in out
    assert out.count(f"SET search_path = pg_catalog, {SCHEMA}, pg_temp") >= 4  # three RPCs + the events guard


def test_the_claim_skips_locked_rows():
    assert "FOR UPDATE SKIP LOCKED" in sql()


def test_every_guard_the_generator_emits_has_a_probe_and_nothing_is_probed_twice():
    out = sql()
    declared = {p.guard_name for p in outbox_guard_probes(SCHEMA)}
    emitted = set(re.findall(r"CREATE UNIQUE INDEX IF NOT EXISTS (\w+)", out))
    emitted |= set(re.findall(r"CONSTRAINT (\w+) CHECK", out))
    emitted |= set(re.findall(r"CREATE TRIGGER (\w+)", out))
    assert emitted == declared
    keys = [p.probe_key for p in outbox_guard_probes(SCHEMA)]
    assert len(keys) == len(set(keys))


def test_the_fake_store_mirrors_every_unique_index_of_the_ddl():
    mirrored = {uk.name for spec in table_specs(OutboxConfig(schema=SCHEMA)).values() for uk in spec.unique}
    assert mirrored == set(re.findall(r"CREATE UNIQUE INDEX IF NOT EXISTS (\w+)", sql()))


def test_the_registry_entry_once_wired_matches_the_generator():
    from noctusai_seed.organs import ORGAN_REGISTRY, organ_guard_probes, organ_migration_sql

    if "outbox" not in ORGAN_REGISTRY:
        # pending registration: see NOC-REMEDIATE[outbox-organ-registration] in noctusai_lib/domain/outbox/__init__.py
        pytest.skip("outbox not yet registered in noctusai_seed.organs (registration line handed to the orchestrator)")
    assert organ_migration_sql("outbox", SCHEMA) == outbox_migration(OutboxConfig(schema=SCHEMA))
    assert {p.probe_key for p in organ_guard_probes("outbox", SCHEMA)} == {p.probe_key for p in outbox_guard_probes(SCHEMA)}


_REAL = pytest.mark.skipif(**pglite_replay_skipif())

PRELUDE = f"""
CREATE SCHEMA IF NOT EXISTS {SCHEMA};
CREATE OR REPLACE FUNCTION public.current_org_id_for(text) RETURNS uuid LANGUAGE sql STABLE AS $$ SELECT NULL::uuid $$;
"""


def _need(cond: str, msg: str) -> str:
    return f"IF NOT ({cond}) THEN RAISE EXCEPTION '{msg}: c=% r=%', left(coalesce(c::text, ''), 300), left(coalesce(r::text, ''), 120); END IF;"


P1 = "'{\"a\":1}'::jsonb"
P2 = "'{\"a\":2}'::jsonb"


def _enq(org: str = "o", idem: str = "k1", status: str = "pendente", payload: str = P1, destino: str = "vista") -> str:
    return (f"{SCHEMA}.obx_enfileirar({org}, jsonb_build_object('destino','{destino}','operacao','imoveis.atualizar','payload',{payload},"
            f"'idem_key','{idem}','motivo','m','autor','Julia','status','{status}'))")


def _tr(de: str, para: str | None, evento: str, extra: str = "") -> str:
    para_sql = f"'{para}'" if para else "NULL"
    return (f"{SCHEMA}.obx_transicionar(o, (r->'mensagem'->>'id')::uuid, jsonb_build_object('de','{de}','para',{para_sql},"
            f"'evento','{evento}'{extra}))")


def _refused(call: str, text: str) -> str:
    return f"""BEGIN
    PERFORM {call};
    RAISE EXCEPTION 'accepted: {text}';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM <> '{text}' THEN RAISE; END IF;
  END;"""


def _case(body: str) -> str:
    return f"""DO $$ DECLARE o uuid := gen_random_uuid(); o2 uuid := gen_random_uuid(); r jsonb; r2 jsonb; c jsonb;
BEGIN
  {body}
END $$;"""


EV = f"{SCHEMA}.obx_events"
MSG = f"{SCHEMA}.obx_mensagens"

SCENARIOS = {
    "enqueue writes the row and one event; a replay writes nothing and flags divergence": f"""
  r := {_enq()};
  {_need("r->>'criada' = 'true' AND r->'mensagem'->>'status' = 'pendente'", 'created')}
  r2 := {_enq()};
  {_need("r2->>'criada' = 'false' AND r2->>'divergente' = 'false'", 'replay')}
  r2 := {_enq(payload=P2)};
  {_need("r2->>'divergente' = 'true'", 'diverging replay')}
  {_need(f"(SELECT count(*) FROM {EV} WHERE org_id = o) = 1", 'one event')}
  r2 := {_enq(org='o2')};
  {_need("r2->>'criada' = 'true'", 'key is per org')}""",
    "a held message carries its retida event and an illegal initial status is refused": f"""
  r := {_enq(status='retido')};
  {_need(f"(SELECT array_agg(evento ORDER BY created_at, evento) FROM {EV} WHERE org_id = o) = ARRAY['enfileirada','retida']", 'events')}
  {_refused(_enq(idem='k2', status='entregue'), 'obx_transicao_invalida')}""",
    "the claim takes due rows once, bumps the attempt, leases them and logs the attempt": f"""
  -- the claim is cross-org and earlier scenarios left due rows behind: this one owns destino 'claimx'
  r := {_enq(destino='claimx')};
  c := {SCHEMA}.obx_reservar(now(), 10, 300, ARRAY['claimx']);
  {_need("jsonb_array_length(c) = 1 AND (c->0->>'tentativas')::int = 1 AND c->0->>'id' = r->'mensagem'->>'id'", 'claimed')}
  c := {SCHEMA}.obx_reservar(now(), 10, 300, ARRAY['claimx']);
  {_need("jsonb_array_length(c) = 0", 'leased')}
  c := {SCHEMA}.obx_reservar(now() + interval '301 seconds', 10, 300, ARRAY['outro']);
  {_need("jsonb_array_length(c) = 0", 'destino filter')}
  c := {SCHEMA}.obx_reservar(now() + interval '301 seconds', 10, 300, ARRAY['claimx']);
  {_need("(c->0->>'tentativas')::int = 2", 'lease expired')}
  {_need(f"(SELECT count(*) FROM {EV} WHERE org_id = o AND evento = 'tentativa') = 2", 'attempt events')}""",
    "a transition checks the status and attempt it read, and the move table": f"""
  r := {_enq(destino='trx')};
  c := {SCHEMA}.obx_reservar(now(), 10, 300, ARRAY['trx']);
  {_refused(_tr('falhou', 'entregue', 'entregue'), 'obx_status_divergente')}
  {_refused(_tr('pendente', 'entregue', 'entregue', ",'tentativa_esperada',0"), 'obx_status_divergente')}
  {_refused(_tr('pendente', 'liberada', 'entregue'), 'obx_transicao_invalida')}
  r2 := {_tr('pendente', 'entregue', 'entregue', ",'tentativa_esperada',1,'resposta',jsonb_build_object('nota','x')")};
  {_need("r2->'mensagem'->>'status' = 'entregue' AND r2->'mensagem'->'resposta'->>'nota' = 'x'", 'delivered')}
  {_need(f"(SELECT entregue_em IS NOT NULL FROM {MSG} WHERE org_id = o)", 'entregue_em')}
  {_refused(_tr('entregue', 'pendente', 'reenfileirada'), 'obx_transicao_invalida')}
  r2 := {_tr('entregue', None, 'demanda_criada')};
  {_need(f"(SELECT count(*) FROM {EV} WHERE org_id = o AND evento = 'demanda_criada') = 1", 'event-only')}""",
    "orgs are isolated on transitions": f"""
  r := {_enq()};
  {_refused(_tr('pendente', 'morta', 'morta').replace('obx_transicionar(o,', 'obx_transicionar(o2,'), 'obx_nao_encontrada')}""",
    "the CHECKs refuse an unauditable message": f"""
  BEGIN
    INSERT INTO {MSG} (org_id, destino, operacao, idem_key, motivo, autor, status) VALUES (o, 'vista', 'x.y', 'k', ' ', 'a', 'pendente');
    RAISE EXCEPTION 'no motivo accepted';
  EXCEPTION WHEN check_violation THEN NULL;
  END;
  BEGIN
    INSERT INTO {MSG} (org_id, destino, operacao, idem_key, motivo, autor, status) VALUES (o, 'Vista!', 'x.y', 'k', 'm', 'a', 'pendente');
    RAISE EXCEPTION 'bad destino accepted';
  EXCEPTION WHEN check_violation THEN NULL;
  END;""",
    "events are append-only for the service role too": f"""
  r := {_enq()};
  BEGIN
    UPDATE {EV} SET nota = 'x' WHERE org_id = o;
    RAISE EXCEPTION 'UPDATE allowed';
  EXCEPTION WHEN insufficient_privilege THEN NULL;
  END;
  BEGIN
    DELETE FROM {EV} WHERE org_id = o;
    RAISE EXCEPTION 'DELETE allowed';
  EXCEPTION WHEN insufficient_privilege THEN NULL;
  END;""",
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
        {"product": SCHEMA, "file": "outbox_migration", "sql": sql(), "mode": "file", "twice": True},
        *({"product": SCHEMA, "file": f"scenario: {n}", "sql": _case(b), "mode": "file", "twice": False} for n, b in SCENARIOS.items()),
    ]
    out = _replay(steps)
    assert out.get("ok"), out
    failed = {s["file"]: s["failures"] for s in out["steps"] if s["failures"]}
    assert not failed, json.dumps(failed, ensure_ascii=False)[:4000]
