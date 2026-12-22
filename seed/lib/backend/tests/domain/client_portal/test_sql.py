"""The rendered DDL on real Postgres: idempotent, service-only, append-only, and the login reset."""
from __future__ import annotations

import re
from uuid import uuid4

import pytest

from noctusai_lib.domain.client_portal import PORTAL_TABLES, client_portal_ddl, client_portal_guard_probes, client_portal_migration
from noctusai_lib.testing.pglite import PgliteError

from .conftest import ORG_A, SCHEMA


def test_s6_ddl_is_rerunnable_and_every_table_is_service_only(pg_db):
    pg_db.exec(client_portal_ddl(SCHEMA))
    for table in PORTAL_TABLES:
        [row] = pg_db.query(
            "SELECT relrowsecurity AS rls, obj_description(c.oid) AS tier, "
            "has_table_privilege('anon', c.oid, 'SELECT,INSERT,UPDATE,DELETE') AS anon, "
            "has_table_privilege('authenticated', c.oid, 'SELECT,INSERT,UPDATE,DELETE') AS auth, "
            "(SELECT count(*)::int FROM pg_policies p WHERE p.schemaname = $1 AND p.tablename = $2 AND NOT (p.roles = '{service_role}')) AS open "
            "FROM pg_class c WHERE c.relname = $2 AND c.relnamespace = $1::regnamespace", [SCHEMA, table])
        assert row == {"rls": True, "tier": "tier:org", "anon": False, "auth": False, "open": 0}, table


def test_s6_a_later_table_is_no_longer_born_readable(pg_db):
    pg_db.exec(f"CREATE TABLE IF NOT EXISTS {SCHEMA}.later (id serial)")
    [row] = pg_db.query("SELECT has_table_privilege('authenticated', $1, 'SELECT,INSERT,UPDATE,DELETE') AS t, "
                        "has_sequence_privilege('authenticated', $2, 'USAGE') AS s, has_table_privilege('service_role', $1, 'SELECT') AS svc",
                        [f"{SCHEMA}.later", f"{SCHEMA}.later_id_seq"])
    assert row == {"t": False, "s": False, "svc": True}


@pytest.mark.parametrize("table", ["portal_events", "portal_consents"])
@pytest.mark.parametrize("privilege,allowed", [("SELECT", True), ("INSERT", True), ("UPDATE", False), ("DELETE", False), ("TRUNCATE", False)])
def test_history_is_append_only_for_the_service_role(pg_db, table, privilege, allowed):
    [row] = pg_db.query("SELECT has_table_privilege('service_role', $1, $2) AS ok", [f"{SCHEMA}.{table}", privilege])
    assert row["ok"] is allowed


@pytest.mark.parametrize("fn", ["portal_apply(jsonb)", "portal_reset_login(uuid, text)", "portal_erase(uuid, uuid, uuid)"])
@pytest.mark.parametrize("role,allowed", [("service_role", True), ("anon", False), ("authenticated", False)])
def test_only_the_service_role_runs_the_functions(pg_db, fn, role, allowed):
    [row] = pg_db.query("SELECT has_function_privilege($1, $2, 'EXECUTE') AS ok", [role, f"{SCHEMA}.{fn}"])
    assert row["ok"] is allowed


@pytest.mark.parametrize("op,message", [
    ({"op": "delete", "table": "client_payments", "match": {"org_id": ORG_A}}, "table not allowed"),
    ({"op": "update", "table": "portal_accounts", "values": {"status": "ativa"}, "match": {"status": "ativa"}}, "must name org_id"),
    ({"op": "truncate", "table": "portal_accounts"}, "unknown op"),
])
def test_the_write_function_refuses_what_it_should(pg_db, op, message):
    with pytest.raises(PgliteError, match=message):
        pg_db.rpc("portal_apply", {"p_ops": [op]}).execute()


def _ways_in(pg_db, uid: str) -> tuple:
    ids = [r["provider"] for r in pg_db.query("SELECT provider FROM auth.identities WHERE user_id = $1 ORDER BY provider", [uid])]
    return ids, pg_db.query("SELECT count(*)::int AS n FROM auth.sessions WHERE user_id = $1", [uid])[0]["n"]


def test_ac13_reset_login_leaves_one_identity_and_no_session_and_never_reaches_staff(pg_db):
    ana, other, staff = str(uuid4()), str(uuid4()), str(uuid4())
    for uid in (ana, other, staff):
        pg_db.query("INSERT INTO auth.users (id) VALUES ($1)", [uid])
        pg_db.query("INSERT INTO auth.identities (user_id, provider) VALUES ($1, 'email'), ($1, 'google')", [uid])
        pg_db.query("INSERT INTO auth.sessions (user_id) VALUES ($1), ($1)", [uid])
    pg_db.query("INSERT INTO public.noctus_users (id) VALUES ($1)", [staff])
    pg_db.rpc("portal_reset_login", {"p_user": ana, "p_keep_provider": "google"}).execute()
    assert _ways_in(pg_db, ana) == (["google"], 0)
    assert _ways_in(pg_db, other) == (["email", "google"], 2)
    with pytest.raises(PgliteError, match="staff login"):
        pg_db.rpc("portal_reset_login", {"p_user": staff, "p_keep_provider": "google"}).execute()
    assert _ways_in(pg_db, staff) == (["email", "google"], 2)


def test_every_unique_and_check_of_the_ddl_has_a_probe():
    sql = client_portal_migration("x")
    declared = set(re.findall(r"CREATE UNIQUE INDEX IF NOT EXISTS (\w+)", sql)) | set(re.findall(r"CONSTRAINT (\w+) CHECK", sql))
    probes = client_portal_guard_probes("x")
    assert {p.guard_name for p in probes} == declared and len(probes) == len(declared)


@pytest.mark.parametrize("probe", client_portal_guard_probes(SCHEMA), ids=lambda p: p.probe_key)
def test_every_guard_refuses_what_its_probe_tries(pg_db, probe):
    with pytest.raises(PgliteError, match=probe.refusal_fragment):
        pg_db.exec(f"DO $p$ DECLARE v_org uuid := gen_random_uuid(); {probe.declare} BEGIN {probe.body} END $p$;")
