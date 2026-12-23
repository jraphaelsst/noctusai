"""The world's database: a REAL Postgres server (local `initdb`), Supabase's surface as stubs, then the REAL migration chains
core -> nosnolimiar, one psql session per file.

Honest limits, printed on every run:
* the stubs are `noctus.dev.migration_replay`'s, with two changes: pgvector is not installed here, so core 115 (retrieval, not
  used by this product) is skipped BY NAME; pgcrypto is the real extension instead of the stub's stand-in;
* core's DECLARED residue (`products/core/backend/migration-replay.json`) is tolerated, anything else fails the run;
* migrations run as a superuser (Supabase's `postgres` is not one).
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from noctusai_lib.testing.auth_schema import AUTH_LOGIN_TABLES_SQL

REPO = Path(__file__).resolve().parents[4]
STUBS = REPO / "mcp" / "noctusai" / "node" / "migration_replay" / "stubs.sql"
SKIPPED = {"core/115_retrieval_organ.sql": "needs pgvector, which this server does not have; no Entre Sessões code reads it"}
SEARCH_PATH = 'SET search_path TO "$user", public, extensions;\n'

#: What GoTrue owns beyond the replay stubs, and the default grants Supabase gives the API roles on `public`.
EXTRA = """
CREATE EXTENSION pgcrypto WITH SCHEMA extensions;
ALTER TABLE auth.users ADD COLUMN encrypted_password text, ADD COLUMN banned_until timestamptz;
CREATE UNIQUE INDEX ON auth.users (lower(email));
ALTER TABLE auth.identities ADD COLUMN created_at timestamptz DEFAULT now(), ADD COLUMN last_sign_in_at timestamptz DEFAULT now();
ALTER TABLE auth.identities ADD FOREIGN KEY (user_id) REFERENCES auth.users (id) ON DELETE CASCADE;
""" + AUTH_LOGIN_TABLES_SQL + """
-- what the local auth server keeps besides the columns above
ALTER TABLE auth.sessions ADD COLUMN created_at timestamptz DEFAULT now(), ADD COLUMN amr jsonb NOT NULL DEFAULT '[]';
ALTER TABLE auth.refresh_tokens ADD COLUMN revoked boolean DEFAULT false;
ALTER TABLE auth.one_time_tokens ADD COLUMN challenge text, ADD COLUMN created_at timestamptz DEFAULT now();
ALTER TABLE auth.flow_state ADD COLUMN challenge text, ADD COLUMN method text;
GRANT USAGE ON SCHEMA public, extensions, auth TO anon, authenticated, service_role;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA auth, extensions TO anon, authenticated, service_role;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO anon, authenticated, service_role;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO anon, authenticated, service_role;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON FUNCTIONS TO anon, authenticated, service_role;
"""


class MigrationError(RuntimeError):
    pass


def _psql(dsn: str, sql: str, *, strict: bool) -> list[str]:
    """Runs a script; returns the error messages (statement level). Strict = stop at the first one and raise."""
    out = subprocess.run(["psql", dsn, "-X", "-q", "-v", f"ON_ERROR_STOP={int(strict)}", "-f", "-"], input=sql, text=True, capture_output=True)
    errors = re.findall(r"ERROR:\s+(.*)", out.stderr)
    if strict and out.returncode != 0:
        raise MigrationError(out.stderr[-1500:])
    return errors


def _stubs() -> str:
    sql = STUBS.read_text()
    for pattern in (r"^CREATE EXTENSION IF NOT EXISTS vector.*?;$", r"^CREATE FUNCTION extensions\.gen_random_bytes.*?\$\$;$"):
        sql, n = re.subn(pattern, "", sql, count=1, flags=re.S | re.M)
        if n != 1:
            raise MigrationError(f"the replay stubs changed shape: {pattern!r} no longer matches")
    return sql


def _strip_platform_extensions(sql: str) -> str:
    return re.sub(r"CREATE\s+EXTENSION\s+(IF\s+NOT\s+EXISTS\s+)?\"?(pg_net|pg_cron|vector)\"?[^;]*;", "", sql, flags=re.I)


def montar(dsn: str) -> tuple[str, dict]:
    """Builds everything; returns the DSN to use from here on (user `postgres`, the owner the migrations expect) and a tally."""
    _psql(dsn, "CREATE ROLE postgres LOGIN SUPERUSER;", strict=True)
    dsn = re.sub(r"user=\S+", "user=postgres", dsn)
    _psql(dsn, _stubs() + EXTRA, strict=True)
    tally = {"applied": 0, "tolerated": 0, "skipped": dict(SKIPPED)}
    for product in ("core", "nosnolimiar"):
        base = REPO / "products" / product / "backend"
        replay = json.loads((base / "migration-replay.json").read_text())
        known = {(r["file"], r["error"]) for r in replay["residue"]}
        fixtures = {f["before"]: f["sql"] for f in replay["fixtures"]}
        files = sorted((base / "migrations").glob("*.sql"), key=lambda p: (int(re.match(r"\d+", p.name).group()), p.name))
        for f in files:
            if f"{product}/{f.name}" in SKIPPED:
                continue
            if f.name in fixtures:
                _psql(dsn, SEARCH_PATH + fixtures[f.name], strict=True)
            lenient = any(name == f.name for name, _ in known)
            try:
                errors = _psql(dsn, SEARCH_PATH + _strip_platform_extensions(f.read_text()), strict=not lenient)
            except MigrationError as exc:
                raise MigrationError(f"{product}/{f.name}: {exc}") from None
            unknown = [e for e in errors if (f.name, e) not in known]
            if unknown:
                raise MigrationError(f"{product}/{f.name}: {unknown}")
            tally["applied"] += 1
            tally["tolerated"] += len(errors)
    return dsn, tally
