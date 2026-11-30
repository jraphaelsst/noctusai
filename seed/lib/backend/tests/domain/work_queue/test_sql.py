"""The generated DDL: header + schema binding, access tier (service-only tables, tier:org), definer RPCs, the named-argument
contract with the Supabase ledger, guard-probe completeness -- and (PGlite) every probe and the append-only trigger RUN."""
from __future__ import annotations

import re
import uuid

import pytest

from noctusai_lib.domain.work_queue import (
    INTENTS,
    WORK_QUEUE_MIGRATION_HEADER,
    SupabaseWorkQueueLedger,
    WorkQueueConfig,
    work_queue_guard_probes,
    work_queue_migration,
)
from noctusai_lib.domain.work_queue.sql import CREATE_ARGS, INTENT_ARGS, SEED_ARGS, reconcile_sql
from noctusai_lib.domain.work_queue.store import table_specs
from noctusai_lib.testing.pglite import PgliteError

from .conftest import CFG, SCHEMA, demanda_row


def sql() -> str:
    return work_queue_migration(CFG, SCHEMA)


def test_header_and_schema_binding():
    assert sql().startswith(WORK_QUEUE_MIGRATION_HEADER)
    with pytest.raises(ValueError):
        work_queue_migration(CFG, "other")


def test_config_rejects_unsafe_values():
    for bad in ({"table_prefix": "A-"}, {"schema": "x; drop"}, {"timezone": "Mars/Base"}):
        with pytest.raises(ValueError):
            WorkQueueConfig(**{"schema": SCHEMA, **bad})


@pytest.mark.parametrize("table", ["dem_niveis", "dem_demandas", "dem_events"])
def test_every_table_declares_its_tier_and_is_service_only(table):
    out, name = sql(), f"{SCHEMA}.{table}"
    assert f"COMMENT ON TABLE {name} IS 'tier:org';" in out
    assert f"ALTER TABLE {name} ENABLE ROW LEVEL SECURITY;" in out
    assert f"REVOKE ALL ON {name} FROM PUBLIC, anon, authenticated;" in out
    assert not re.search(rf"GRANT [A-Z, ]+ ON {re.escape(name)} TO [^;]*\b(authenticated|anon)\b", out)


def test_the_diary_view_is_invoker_rights_and_service_only():
    out, name = sql(), f"{SCHEMA}.dem_diario"
    assert "security_invoker = true" in out
    assert f"COMMENT ON VIEW {name} IS 'tier:org';" in out
    assert f"REVOKE ALL ON {name} FROM PUBLIC, anon, authenticated;" in out


def _signatures(out: str) -> dict[str, list[str]]:
    sigs = {}
    for m in re.finditer(rf"CREATE OR REPLACE FUNCTION {SCHEMA}\.(\w+)\(([^)]*)\) RETURNS JSONB\s+LANGUAGE plpgsql\s+SECURITY DEFINER", out):
        sigs[m.group(1)] = [a.split()[0] for a in m.group(2).split(",") if a.strip()]
    return sigs


def test_one_definer_rpc_per_intent_with_the_named_arguments_the_ledger_sends():
    out = sql()
    sigs = _signatures(out)
    assert sigs[CFG.rpc("criar")] == list(CREATE_ARGS)
    assert sigs[CFG.rpc("semear_niveis")] == list(SEED_ARGS)
    for spec in INTENTS.values():
        assert sigs[CFG.rpc(spec.rpc)] == list(INTENT_ARGS), spec.rpc
    for name in sigs:
        assert re.search(rf"REVOKE ALL ON FUNCTION {SCHEMA}\.{name}\([^)]*\) FROM PUBLIC, anon, authenticated;", out), name
        assert re.search(rf"GRANT EXECUTE ON FUNCTION {SCHEMA}\.{name}\([^)]*\) TO service_role;", out), name
    assert not re.search(r"ARRAY\[\](?!::)", out)  # an UNTYPED empty array is a runtime error in Postgres


class _Recorder:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []

    def rpc(self, name, params):
        self.calls.append((name, params))
        return self

    def execute(self):
        return type("R", (), {"data": {"status": "ok", "demanda": {}}})()


def test_the_supabase_ledger_sends_exactly_the_sql_argument_names():
    rec = _Recorder()
    led = SupabaseWorkQueueLedger(rec, CFG)
    led.criar("o", demanda_row(), "user", "u")
    led.semear_niveis("o", [])
    for evento in INTENTS:
        led.aplicar("o", evento, "d", "user", "u", {})
    sigs = _signatures(sql())
    for name, params in rec.calls:
        assert sorted(params) == sorted(sigs[name]), name


def test_every_guard_the_generator_emits_has_a_probe_and_nothing_is_probed_twice():
    out = sql()
    probes = work_queue_guard_probes(SCHEMA)
    emitted = set(re.findall(r"CREATE UNIQUE INDEX IF NOT EXISTS (\w+)", out))
    emitted |= set(re.findall(r"CONSTRAINT (\w+) CHECK", out))
    emitted |= set(re.findall(r"CREATE OR REPLACE FUNCTION \w+\.(\w+)\(\) RETURNS trigger", out))
    assert emitted == {p.guard_name for p in probes}
    keys = [p.probe_key for p in probes]
    assert len(keys) == len(set(keys))


def test_the_fake_store_mirrors_every_unique_index_of_the_ddl():
    mirrored = {uk.name for spec in table_specs(CFG).values() for uk in spec.unique}
    assert mirrored == set(re.findall(r"CREATE UNIQUE INDEX IF NOT EXISTS (\w+)", sql()))


# ── on a real Postgres ──


@pytest.mark.parametrize("probe", work_queue_guard_probes(SCHEMA), ids=lambda p: p.probe_key)
def test_every_guard_probe_is_refused_on_real_postgres(real_db, probe):
    """What `noctus.dev.verify_db_guards` runs in production, run here: the violating op must raise, carrying the fragment."""
    block = (f"DO $$ DECLARE v_org uuid := gen_random_uuid(); {probe.declare} BEGIN\n{probe.body}\n"
             f"RAISE EXCEPTION 'PERMITTED: {probe.permitted}'; END $$;")
    with pytest.raises(PgliteError) as exc:
        real_db.exec(block)
    assert "PERMITTED" not in str(exc.value), probe.probe_key
    assert probe.refusal_fragment in str(exc.value), (probe.probe_key, str(exc.value))


@pytest.mark.parametrize("stmt", ["UPDATE {t} SET dados = '{{}}'::jsonb", "DELETE FROM {t}", "TRUNCATE {t}"])
def test_events_are_append_only(real_db, stmt):
    org = str(uuid.uuid4())
    real_db.rpc(CFG.rpc("criar"), {"p_org": org, "p_row": demanda_row(), "p_ator_kind": "user", "p_ator_id": "u"}).execute()
    with pytest.raises(PgliteError, match="dem_events is append-only"):
        real_db.exec(stmt.format(t=f"{SCHEMA}.dem_events"))


def test_reconcile_sql_finds_a_tampered_projection(real_db):
    org = str(uuid.uuid4())
    did = real_db.rpc(CFG.rpc("criar"), {"p_org": org, "p_row": demanda_row(), "p_ator_kind": "user",
                                         "p_ator_id": "u"}).execute().data["demanda"]["id"]
    mine = f"SELECT * FROM ({reconcile_sql(CFG, SCHEMA).rstrip().rstrip(';')}) r WHERE r.org_id = '{org}'"
    assert real_db.query(mine) == []
    real_db.exec(f"UPDATE {SCHEMA}.dem_demandas SET situacao = 'concluido' WHERE id = '{did}'")  # a write that skipped the RPC
    drift = real_db.query(mine)
    assert len(drift) == 1 and drift[0]["situacao"] == "concluido" and drift[0]["situacao_evento"] == "aberto"
