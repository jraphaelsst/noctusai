"""F8: PostgreSQL lets everybody execute every new function, and a schema's default privileges cannot take that back. So the
question is asked of the finished schema: all of this product's migrations, in order, on the ones of core."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from noctusai_lib.testing.pglite import PgliteClient, PgliteError, browser_executable_functions, pglite_available

SCHEMA = "nosnolimiar"
PRODUCTS = Path(__file__).resolve().parents[3]


def _chain(slug: str) -> list[tuple[str, str]]:
    config = PRODUCTS / slug / "backend" / "migration-replay.json"
    before = {f["before"]: f["sql"] for f in json.loads(config.read_text(encoding="utf-8"))["fixtures"]} if config.exists() else {}
    return [(f.name, before.get(f.name, "") + "\n" + f.read_text(encoding="utf-8"))
            for f in sorted((PRODUCTS / slug / "backend" / "migrations").glob("*.sql"))]


def test_f8_no_function_of_the_finished_schema_is_open_to_a_browser():
    if not pglite_available():
        pytest.skip("PGlite unavailable (npm ci in mcp/noctusai/node)")
    with PgliteClient(SCHEMA) as db:
        for _, sql in _chain("core"):
            try:
                db.exec(sql)
            except PgliteError:
                pass  # noqa: S110 -- core's own known residue on a replay (its migration gate judges it); ours below must all apply
        for _, sql in _chain(SCHEMA):
            db.exec(sql)
        [found] = db.query(f"SELECT count(*)::int AS n FROM pg_proc WHERE pronamespace = '{SCHEMA}'::regnamespace")
        assert found["n"] >= 15
        assert browser_executable_functions(db, SCHEMA) == []
        db.exec(f"CREATE FUNCTION {SCHEMA}.forgotten() RETURNS int LANGUAGE sql AS 'SELECT 1'")
        assert [f for f in browser_executable_functions(db, SCHEMA) if "forgotten" in f]  # the question can say no
