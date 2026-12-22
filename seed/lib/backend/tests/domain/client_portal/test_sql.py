"""The rendered DDL on real Postgres: idempotent, service-only, append-only, and the login reset."""
from __future__ import annotations

import re
from types import SimpleNamespace
from uuid import uuid4

import pytest

from noctusai_lib.domain.client_portal import (
    PORTAL_TABLES, SupabasePortalAuthAdmin, client_portal_ddl, client_portal_guard_probes, client_portal_migration,
)
from noctusai_lib.domain.client_portal.sql import portal_reset_login_sql
from noctusai_lib.testing.pglite import PgliteError, PgliteRestClient, browser_executable_functions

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


#: every table that can let somebody into a login (the names are the auth service's own)
WAYS_IN = ("sessions", "refresh_tokens", "one_time_tokens", "mfa_factors", "flow_state", "webauthn_credentials", "oauth_authorizations")
PENDING_COLUMNS = ("confirmation_token", "recovery_token", "reauthentication_token", "email_change", "email_change_token_new",
                   "email_change_token_current", "phone_change", "phone_change_token")


def a_login(pg_db, *, staff: bool = False) -> str:
    """A login with everything somebody else could have left on it."""
    uid = str(uuid4())
    pg_db.query("INSERT INTO auth.users (id, email, phone, phone_confirmed_at, email_change_sent_at, email_change_confirm_status) "
                "VALUES ($1, 'a@example.com', $2, now(), now(), 1)", [uid, uid])
    pg_db.query("UPDATE auth.users SET " + ", ".join(f"{c} = 'x'" for c in PENDING_COLUMNS) + " WHERE id = $1", [uid])
    pg_db.query("INSERT INTO auth.identities (user_id, provider) VALUES ($1::uuid, 'email'), ($1::uuid, 'google')", [uid])
    pg_db.query("WITH s AS (INSERT INTO auth.sessions (user_id) VALUES ($1::uuid), ($1::uuid) RETURNING id) "
                "INSERT INTO auth.refresh_tokens (user_id, session_id) SELECT $2::text, id FROM s UNION ALL SELECT $2::text, NULL", [uid, uid])
    pg_db.query("INSERT INTO auth.one_time_tokens (user_id, token_type, token_hash, relates_to) VALUES ($1, 'recovery_token', 'h', 'a@example.com')", [uid])
    pg_db.query("INSERT INTO auth.mfa_factors (user_id, factor_type, status) VALUES ($1, 'totp', 'verified')", [uid])
    pg_db.query("INSERT INTO auth.flow_state (user_id, auth_code) VALUES ($1, 'c')", [uid])
    for table in ("webauthn_credentials", "oauth_authorizations"):
        pg_db.query(f"INSERT INTO auth.{table} (user_id) VALUES ($1)", [uid])
    if staff:
        pg_db.query("INSERT INTO public.noctus_users (id) VALUES ($1)", [uid])
    return uid


def ways_in(pg_db, uid: str) -> dict:
    left = {t: pg_db.query(f"SELECT count(*)::int AS n FROM auth.{t} WHERE user_id::text = $1", [uid])[0]["n"] for t in WAYS_IN}
    [user] = pg_db.query(f"SELECT phone, phone_confirmed_at, email_change_sent_at, email_change_confirm_status, {', '.join(PENDING_COLUMNS)} FROM auth.users WHERE id = $1", [uid])
    providers = [r["provider"] for r in pg_db.query("SELECT provider FROM auth.identities WHERE user_id = $1 ORDER BY provider", [uid])]
    return {"identities": providers, **{t: n for t, n in left.items() if n}, **{c: v for c, v in user.items() if v}}


def reset(pg_db, uid: str) -> None:
    pg_db.rpc("portal_reset_login", {"p_user": uid, "p_keep_provider": "google"}).execute()


def test_ac22_the_reset_leaves_one_identity_and_nothing_else_and_never_reaches_staff(pg_db):
    ana, other, staff = a_login(pg_db), a_login(pg_db), a_login(pg_db, staff=True)
    full = {k: v for k, v in ways_in(pg_db, other).items() if k != "phone"}
    assert len(full) == 1 + len(WAYS_IN) + len(PENDING_COLUMNS) + 3
    reset(pg_db, ana)
    assert ways_in(pg_db, ana) == {"identities": ["google"]}
    # the auth service reads these columns as text and breaks on NULL
    assert pg_db.query(f"SELECT id FROM auth.users WHERE id = $1 AND num_nulls({', '.join(PENDING_COLUMNS)}) = 0", [ana])
    with pytest.raises(PgliteError, match="staff login"):
        reset(pg_db, staff)
    for uid in (other, staff):
        assert {k: v for k, v in ways_in(pg_db, uid).items() if k != "phone"} | {"phone_confirmed_at": 0, "email_change_sent_at": 0} == full | {
            "phone_confirmed_at": 0, "email_change_sent_at": 0}


@pytest.mark.parametrize("table", ["identities", *WAYS_IN])
def test_ac22_the_reset_counts_again_and_fails_when_something_stayed(pg_db, table):
    """Something in the auth schema swallows the delete: the claim must fail, not link the client to a login still open."""
    ana = a_login(pg_db)
    pg_db.exec(f"""CREATE OR REPLACE FUNCTION auth.keep_it() RETURNS trigger LANGUAGE plpgsql AS 'BEGIN RETURN NULL; END';
        CREATE TRIGGER keep_it BEFORE DELETE ON auth.{table} FOR EACH ROW EXECUTE FUNCTION auth.keep_it();""")
    try:
        with pytest.raises(PgliteError, match="something was left"):
            reset(pg_db, ana)
    finally:
        pg_db.exec(f"DROP TRIGGER keep_it ON auth.{table}")


@pytest.fixture
def migration_role(pg_db):
    """A migration role with every right the reset needs, in a schema of its own; the test takes one away."""
    everything = ", ".join(f"auth.{t}" for t in ("users", "identities", *WAYS_IN))
    pg_db.exec(f"""CREATE ROLE portal_mig; CREATE SCHEMA portal_mig AUTHORIZATION portal_mig; GRANT USAGE ON SCHEMA auth TO portal_mig;
        GRANT SELECT, UPDATE, DELETE ON {everything} TO portal_mig;""")

    def migrate() -> None:
        pg_db.exec("SET ROLE portal_mig")
        try:
            pg_db.exec(portal_reset_login_sql("portal_mig"))
        finally:
            pg_db.exec("RESET ROLE")

    yield migrate
    pg_db.exec("DROP SCHEMA portal_mig CASCADE; DROP OWNED BY portal_mig; DROP ROLE portal_mig;")


def test_ac22_the_migration_passes_with_every_right(migration_role):
    migration_role()


@pytest.mark.parametrize("missing", [*(f"REVOKE DELETE ON auth.{t} FROM portal_mig" for t in ("identities", *WAYS_IN)), "REVOKE UPDATE ON auth.users FROM portal_mig"])
def test_ac22_the_migration_fails_when_the_role_cannot_clear_one_of_the_tables(pg_db, migration_role, missing):
    pg_db.exec(missing)
    with pytest.raises(PgliteError, match="the migration role cannot"):
        migration_role()


def test_ac22_the_migration_fails_when_row_security_would_hide_the_rows(pg_db, migration_role):
    """With RLS on and a role that does not bypass it, the DELETE and the re-count would both see nothing and look fine."""
    pg_db.exec("ALTER TABLE auth.sessions ENABLE ROW LEVEL SECURITY")
    try:
        with pytest.raises(PgliteError, match="the migration role cannot"):
            migration_role()
    finally:
        pg_db.exec("ALTER TABLE auth.sessions DISABLE ROW LEVEL SECURITY")


@pytest.mark.parametrize("change,undo", [
    ("ALTER TABLE auth.one_time_tokens RENAME TO gone", "ALTER TABLE auth.gone RENAME TO one_time_tokens"),
    ("ALTER TABLE auth.users RENAME COLUMN recovery_token TO gone", "ALTER TABLE auth.users RENAME COLUMN gone TO recovery_token"),
])
def test_ac22_the_migration_fails_when_the_auth_schema_is_not_the_one_we_know(pg_db, change, undo):
    pg_db.exec(change)
    try:
        with pytest.raises(PgliteError, match="does not exist"):
            pg_db.exec(portal_reset_login_sql(SCHEMA))
    finally:
        pg_db.exec(undo)


class AuthApi:
    """The auth provider's admin API over the same database; somebody still signed in changes the password back."""

    def __init__(self, db, uid: str) -> None:
        self.db, self.uid, self.auth, self.admin, self.password = db, uid, self, self, "theirs"

    def table(self, name: str):
        assert name == "noctus_users"
        return PgliteRestClient(SimpleNamespace(schema="public", query=self.db.query)).table(name)

    def update_user_by_id(self, uid: str, values: dict) -> None:
        self.password = values["password"]
        if ways_in(self.db, uid).get("sessions"):
            self.password = "theirs"
            self.db.query("INSERT INTO auth.sessions (user_id) VALUES ($1)", [uid])


def test_ac22_a_password_changed_back_during_the_reset_dies_too(pg_db):
    ana = a_login(pg_db)
    api = AuthApi(pg_db, ana)
    SupabasePortalAuthAdmin(lambda: api, lambda: pg_db).reset_credentials(ana, keep_provider="google")
    assert api.password != "theirs" and ways_in(pg_db, ana) == {"identities": ["google"]}


def test_ac22_nothing_of_a_staff_login_is_touched(pg_db):
    staff = a_login(pg_db, staff=True)
    api, before = AuthApi(pg_db, staff), ways_in(pg_db, staff)
    with pytest.raises(PermissionError):
        SupabasePortalAuthAdmin(lambda: api, lambda: pg_db).reset_credentials(staff, keep_provider="google")
    assert api.password == "theirs" and ways_in(pg_db, staff) == before


def test_f8_no_function_of_the_schema_is_open_to_a_browser(pg_db):
    """The default privileges do not close a new function (PostgreSQL's own grant to PUBLIC is global, and a per-schema
    REVOKE cannot take it away), so a migration that forgets its own REVOKE opens one. The check sees it."""
    assert browser_executable_functions(pg_db, SCHEMA) == []
    pg_db.exec(f"CREATE FUNCTION {SCHEMA}.forgot() RETURNS int LANGUAGE sql AS 'SELECT 1'")
    try:
        assert browser_executable_functions(pg_db, SCHEMA) == ["forgot()"]
    finally:
        pg_db.exec(f"DROP FUNCTION {SCHEMA}.forgot()")


def test_every_unique_and_check_of_the_ddl_has_a_probe():
    sql = client_portal_migration("x")
    declared = set(re.findall(r"CREATE UNIQUE INDEX IF NOT EXISTS (\w+)", sql)) | set(re.findall(r"CONSTRAINT (\w+) CHECK", sql))
    probes = client_portal_guard_probes("x")
    assert {p.guard_name for p in probes} == declared and len(probes) == len(declared)


@pytest.mark.parametrize("probe", client_portal_guard_probes(SCHEMA), ids=lambda p: p.probe_key)
def test_every_guard_refuses_what_its_probe_tries(pg_db, probe):
    with pytest.raises(PgliteError, match=probe.refusal_fragment):
        pg_db.exec(f"DO $p$ DECLARE v_org uuid := gen_random_uuid(); {probe.declare} BEGIN {probe.body} END $p$;")
