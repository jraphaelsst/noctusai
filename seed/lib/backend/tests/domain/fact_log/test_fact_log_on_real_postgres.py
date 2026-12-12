"""The rendered fact table on a REAL Postgres (PGlite, PG16/WASM): applied twice (forward-only + idempotent), plain
INSERTs work, a direct UPDATE / DELETE / TRUNCATE is refused even for the table owner, the ONE erasure function deletes
only the subject's rows under its transaction-local flag and logs it, and it refuses an empty or foreign subject.
Skips (visibly) when node / the PGlite install is unavailable -- a skip is not a pass (CI sets NOC_REQUIRE_REAL_PG=1).
"""
from __future__ import annotations

import uuid

import pytest

from noctusai_lib.domain.fact_log import FactLogConfig, SubjectColumn, fact_log_migration
from noctusai_lib.domain.transition_log import ERASURES_TABLE
from noctusai_lib.testing.pglite import PgliteClient, PgliteError, pglite_available

SCHEMA = "fl_real"
ORG = str(uuid.UUID(int=0xF1))
CFG = FactLogConfig(schema=SCHEMA, table="valor_eventos", subject=(SubjectColumn("contato_id"), SubjectColumn("lead_id")))
COLUMNS = ("tipo text NOT NULL", "contato_id uuid", "lead_id uuid", "chave text NOT NULL")
PRELUDE = f"""
CREATE SCHEMA IF NOT EXISTS {SCHEMA};
CREATE OR REPLACE FUNCTION public.current_org_id_for(text) RETURNS uuid LANGUAGE sql STABLE AS $$ SELECT NULL::uuid $$;
"""


@pytest.fixture(scope="module")
def db():
    if not pglite_available():
        pytest.skip("PGlite unavailable (needs `node` and mcp/noctusai/node/node_modules)")
    client = PgliteClient(SCHEMA)
    client.exec(PRELUDE)
    sql = fact_log_migration(CFG, columns=COLUMNS)
    client.exec(sql)
    client.exec(sql)  # forward-only + idempotent: a second apply is a no-op, never an error
    yield client
    client.close()


def _fact(db, contato: str | None = None, lead: str | None = None) -> str:
    contato = contato or str(uuid.uuid4())
    lead_sql = f"'{lead}'" if lead else "NULL"
    db.exec(f"INSERT INTO {SCHEMA}.valor_eventos (org_id, tipo, contato_id, lead_id, chave) "
            f"VALUES ('{ORG}', 'x', '{contato}', {lead_sql}, '{uuid.uuid4()}')")
    return contato


def _count(db, where: str) -> int:
    return db.query(f"SELECT count(*)::int AS n FROM {SCHEMA}.valor_eventos WHERE {where}")[0]["n"]


@pytest.mark.parametrize("stmt", [
    "UPDATE {s}.valor_eventos SET tipo = 'y' WHERE contato_id = '{c}'",
    "DELETE FROM {s}.valor_eventos WHERE contato_id = '{c}'",
    "TRUNCATE {s}.valor_eventos",
])
def test_direct_mutation_is_refused(db, stmt):
    c = _fact(db)
    with pytest.raises(PgliteError, match="valor_eventos is append-only") as err:
        db.exec(stmt.format(s=SCHEMA, c=c))
    assert err.value.code == "TL001"
    assert _count(db, f"contato_id = '{c}'") == 1


def test_erasure_deletes_only_the_subject_under_its_flag_and_logs_it(db):
    lead = str(uuid.uuid4())
    c = _fact(db, lead=lead)
    _fact(db, contato=c, lead=lead)
    keep = _fact(db)
    out = db.rpc(CFG.erase_function, {"p_org": ORG, "p_subject": {"contato_id": c}, "p_reason": "LGPD art. 18 VI",
                                      "p_actor_id": None}).execute().data
    assert out == {"status": "ok", "deleted": 2}
    assert _count(db, f"contato_id = '{c}'") == 0 and _count(db, f"contato_id = '{keep}'") == 1
    (log,) = db.query(f"SELECT aggregate, subject, events_deleted, reason FROM {SCHEMA}.{ERASURES_TABLE} "
                      f"WHERE subject->>'contato_id' = '{c}'")
    assert log == {"aggregate": "valor_eventos", "subject": {"contato_id": c}, "events_deleted": 2, "reason": "LGPD art. 18 VI"}
    rows = db.query(f"SELECT {SCHEMA}.{CFG.erase_function}('{ORG}', '{{\"contato_id\": \"{keep}\"}}'::jsonb, 'r', NULL) AS r, "
                    f"current_setting('{CFG.erase_guc}', true) AS flag")
    assert rows[0]["r"]["deleted"] == 1 and rows[0]["flag"] in ("off", "", None)


def test_a_subset_subject_matches_with_and(db):
    lead = str(uuid.uuid4())
    a = _fact(db, lead=lead)
    b = _fact(db, lead=lead)
    out = db.rpc(CFG.erase_function, {"p_org": ORG, "p_subject": {"contato_id": a, "lead_id": lead}, "p_reason": "r"}).execute().data
    assert out["deleted"] == 1 and _count(db, f"contato_id = '{b}'") == 1


@pytest.mark.parametrize("subject,reason,code", [
    ({}, "r", "invalid_key"),
    ({"chave": "x"}, "r", "invalid_key"),
    ({"contato_id": None}, "r", "invalid_key"),
    ({"contato_id": str(uuid.uuid4())}, "  ", "invalid_reason"),
])
def test_erasure_refuses_a_bad_subject_or_reason(db, subject, reason, code):
    out = db.rpc(CFG.erase_function, {"p_org": ORG, "p_subject": subject, "p_reason": reason}).execute().data
    assert out == {"status": "refused", "code": code}


def test_a_caller_cannot_delete_by_setting_another_tables_flag(db):
    c = _fact(db)
    with pytest.raises(PgliteError, match="append-only"):
        db.exec(f"BEGIN; SELECT set_config('noctus_fact.erase_other', 'on', true); "
                f"DELETE FROM {SCHEMA}.valor_eventos WHERE contato_id = '{c}'; COMMIT;")
    db.exec("ROLLBACK")
