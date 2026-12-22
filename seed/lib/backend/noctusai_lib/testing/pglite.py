"""A PostgREST-shaped client over a live PGlite (PG16/WASM): `client.rpc(name, params).execute().data`.

Lets a seed primitive's REAL Supabase adapter run its conformance suite against real Postgres in a unit run
(no network, no Supabase project): the adapter only ever calls `client.rpc(...)`, and this client answers
those calls by running the rendered SQL functions on a fresh PGlite. Promoted 2026-11-07 from
`tests/domain/transition_log/` (instance #2 was the event store) -- KB § PATTERNS/backend/event-store.md.

    from noctusai_lib.testing.pglite import PgliteClient, pglite_available

    if not pglite_available():
        pytest.skip("PGlite unavailable")            # a skip is not a pass -- say so in the reason
    db = PgliteClient("my_schema")                    # fresh database, Supabase stubs loaded
    db.exec(my_migration_sql)
    out = db.rpc("my_fn", {"p_x": 1}).execute().data  # PostgREST-style named call
    rows = db.query("SELECT ...")
    db.close()

Limits (by construction, not by accident): PGlite is ONE connection, so nothing here can interleave two
transactions -- a concurrency proof needs a real server (`noctusai_lib.testing.pgserver`). `PgliteClient`
models `.rpc()` only; `PgliteRestClient(db)` adds the table builder (`.table().select().eq()...`, inserts, updates, deletes).

Needs `node` on PATH and the toolkit's PGlite install (`mcp/noctusai/node/node_modules/@electric-sql`, the
same pin `noctus.dev.migration_replay` uses). `NOCTUS_PGLITE_NODE_DIR` overrides the node directory.
`NOC_REQUIRE_REAL_PG=1` (set in CI) turns "harness unavailable" from a skip into a failure.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Optional, Sequence

__all__ = ["BRIDGE_JS", "REQUIRE_REAL_PG_ENV", "PgliteClient", "PgliteError", "PgliteRestClient", "RealPgUnavailable", "browser_executable_functions", "node_dir",
           "pglite_available", "pglite_replay_skipif", "real_pg_required", "stubs_path"]

#: seed/lib/backend/noctusai_lib/testing/pglite.py -> repo root
_REPO_ROOT = Path(__file__).resolve().parents[5]

#: The node side: ONE long-lived PGlite answering line-delimited JSON on stdin/stdout. Run with
#: cwd = the toolkit node dir (bare imports resolve from its node_modules) via `node --input-type=module -e`.
#:   in : {"op":"exec","sql":...} | {"op":"query","sql":...,"params":[...]} | {"op":"rpc","fn":"schema.name","params":{...}}
#:   out: {"ok":true,"data":...} | {"ok":false,"error":"...","code":"..."}
BRIDGE_JS = r"""
import readline from 'node:readline';

const { PGlite } = await import('@electric-sql/pglite');
const { vector } = await import('@electric-sql/pglite/vector');  // the Supabase stubs install pgvector
const db = new PGlite({ extensions: { vector } });
const out = (o) => process.stdout.write(JSON.stringify(o) + '\n');
const typeCache = new Map();
async function argTypes(fn) {
  if (!typeCache.has(fn)) {
    const [schema, name] = fn.split('.');
    const res = await db.query(
      `SELECT unnest(p.proargnames) AS n, unnest(p.proargtypes::regtype[]::text[]) AS t
         FROM pg_proc p JOIN pg_namespace ns ON ns.oid = p.pronamespace
        WHERE ns.nspname = $1 AND p.proname = $2`, [schema, name]);
    typeCache.set(fn, Object.fromEntries(res.rows.map((r) => [r.n, r.t])));
  }
  return typeCache.get(fn);
}
const pgArray = (a) => '{' + a.map((x) => (x === null ? 'NULL'
  : '"' + String(x).replace(/\\/g, '\\\\').replace(/"/g, '\\"') + '"')).join(',') + '}';
out({ ok: true, ready: true });

const rl = readline.createInterface({ input: process.stdin });
for await (const line of rl) {
  if (!line.trim()) continue;
  let req;
  try { req = JSON.parse(line); } catch (e) { out({ ok: false, error: `bad request: ${e.message}` }); continue; }
  try {
    if (req.op === 'exec') {
      await db.exec(req.sql);
      out({ ok: true, data: null });
    } else if (req.op === 'query') {
      const res = await db.query(req.sql, req.params || []);
      out({ ok: true, data: res.rows });
    } else if (req.op === 'rpc') {
      const names = Object.keys(req.params || {});
      if (!/^[a-z_][a-z0-9_]*\.[a-z_][a-z0-9_]*$/.test(req.fn) || names.some((n) => !/^p_[a-z0-9_]+$/.test(n))) {
        throw new Error(`refusing unsafe rpc name/params: ${req.fn}`);
      }
      // PostgREST-style named call; every argument travels as an untyped parameter (text) and is coerced
      // by Postgres to the function's declared type, exactly as PostgREST hands JSON scalars over. A JSON
      // array bound to a SQL array parameter (text[], uuid[]) becomes an array literal, as PostgREST does;
      // bound to json/jsonb it stays JSON.
      const types = await argTypes(req.fn);
      const args = names.map((n, i) => `${n} => $${i + 1}`).join(', ');
      const vals = names.map((n) => {
        const v = req.params[n];
        if (v === null || v === undefined) return null;
        if (Array.isArray(v) && (types[n] || '').endsWith('[]')) return pgArray(v);
        return typeof v === 'object' ? JSON.stringify(v) : String(v);
      });
      const res = await db.query(`SELECT ${req.fn}(${args}) AS r`, vals);
      out({ ok: true, data: res.rows[0].r });
    } else {
      out({ ok: false, error: `unknown op ${req.op}` });
    }
  } catch (e) {
    out({ ok: false, error: String(e.message || e), code: e.code || null });
  }
}
"""


def node_dir() -> Path:
    override = os.environ.get("NOCTUS_PGLITE_NODE_DIR")
    return Path(override) if override else _REPO_ROOT / "mcp" / "noctusai" / "node"


def stubs_path() -> Path:
    """The Supabase platform-surface stubs (roles, `auth`, `storage`, extensions) `migration_replay` loads too."""
    return node_dir() / "migration_replay" / "stubs.sql"


#: Set to ``1`` where a real-Postgres harness MUST run (CI's seed-backend-tests job). There a missing harness
#: is a broken setup, not a reason to skip: a skipped proof reads as green in a pytest summary.
REQUIRE_REAL_PG_ENV = "NOC_REQUIRE_REAL_PG"


class RealPgUnavailable(RuntimeError):
    """A real-Postgres test harness is missing while ``NOC_REQUIRE_REAL_PG=1`` says it must run."""


def real_pg_required() -> bool:
    return os.environ.get(REQUIRE_REAL_PG_ENV, "").strip() == "1"


def _harness_missing(*, replay: bool) -> list[str]:
    checks = [
        ("`node` on PATH", shutil.which("node") is not None),
        (f"{node_dir() / 'node_modules' / '@electric-sql'} (run `npm ci` in {node_dir()})",
         (node_dir() / "node_modules" / "@electric-sql").exists()),
        (f"{stubs_path()}", stubs_path().exists()),
    ]
    if replay:
        checks.append((f"{node_dir() / 'migration_replay' / 'replay.mjs'}", (node_dir() / "migration_replay" / "replay.mjs").exists()))
    return [what for what, ok in checks if not ok]


def _unavailable(missing: list[str]) -> str:
    return f"PGlite harness unavailable (missing: {', '.join(missing)})"


def pglite_available() -> bool:
    """True when node + the toolkit's PGlite install are present.

    Under ``NOC_REQUIRE_REAL_PG=1`` a missing harness RAISES `RealPgUnavailable` instead of returning False, so
    every ``if not pglite_available(): pytest.skip(...)`` call site fails loudly in CI rather than skipping.
    """
    missing = _harness_missing(replay=False)
    if missing and real_pg_required():
        raise RealPgUnavailable(f"{_unavailable(missing)} while {REQUIRE_REAL_PG_ENV}=1 -- a skipped real-Postgres proof is not a pass")
    return not missing


def pglite_replay_skipif() -> dict[str, Any]:
    """Keyword arguments for ``pytest.mark.skipif(**pglite_replay_skipif())`` on a module that drives the toolkit's
    PGlite *replay* harness (`migration_replay/replay.mjs`) directly instead of through `PgliteClient`.

    Those modules used to hand-roll the same ``shutil.which("node") is None or not ...exists()`` expression, which
    skipped regardless of ``NOC_REQUIRE_REAL_PG`` -- the flag was set and the suite still said "skipped". Evaluated
    at import time, a missing harness under the flag RAISES `RealPgUnavailable` (a collection error naming what is
    missing) instead of producing a skip; without the flag it is the visible skip it always was."""
    missing = _harness_missing(replay=True)
    if missing and real_pg_required():
        raise RealPgUnavailable(f"{_unavailable(missing)} while {REQUIRE_REAL_PG_ENV}=1 -- a skipped real-Postgres proof is not a pass")
    return {"condition": bool(missing),
            "reason": f"{_unavailable(missing)} - did not run" if missing else "PGlite replay harness available"}


class PgliteError(RuntimeError):
    def __init__(self, message: str, code: Optional[str]) -> None:
        super().__init__(message)
        self.code = code


class _Call:
    def __init__(self, client: "PgliteClient", fn: str, params: dict) -> None:
        self._client, self._fn, self._params = client, fn, params

    def execute(self) -> Any:
        return SimpleNamespace(data=self._client._send({"op": "rpc", "fn": self._fn, "params": self._params}), count=None)


class PgliteClient:
    """One fresh database per instance (Supabase stubs loaded). `schema` scopes `.rpc()` like `client.schema(s)`."""

    def __init__(self, schema: str, *, stubs: bool = True) -> None:
        if not pglite_available():
            raise RuntimeError("PGlite unavailable: needs `node` on PATH and mcp/noctusai/node/node_modules (npm ci)")
        self.schema = schema
        self._proc = subprocess.Popen(
            ["node", "--input-type=module", "-e", BRIDGE_JS],
            cwd=node_dir(), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1,
        )
        hello = self._read()
        if not hello.get("ready"):
            raise RuntimeError(f"PGlite bridge did not start: {hello}")
        if stubs:
            self.exec(stubs_path().read_text(encoding="utf-8"))

    def _read(self) -> dict:
        line = self._proc.stdout.readline()
        if not line:
            raise RuntimeError(f"PGlite bridge died: {self._proc.stderr.read()[-800:]}")
        return json.loads(line)

    def _send(self, req: dict) -> Any:
        self._proc.stdin.write(json.dumps(req) + "\n")
        self._proc.stdin.flush()
        resp = self._read()
        if not resp.get("ok"):
            raise PgliteError(resp.get("error", "?"), resp.get("code"))
        return resp.get("data")

    def exec(self, sql: str) -> None:
        self._send({"op": "exec", "sql": sql})

    def query(self, sql: str, params: Optional[Sequence[Any]] = None) -> list[dict]:
        return self._send({"op": "query", "sql": sql, "params": list(params or [])})

    def rpc(self, name: str, params: Optional[dict] = None) -> _Call:
        return _Call(self, f"{self.schema}.{name}", dict(params or {}))

    def close(self) -> None:
        if self._proc.poll() is None:
            self._proc.stdin.close()
            try:
                self._proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self._proc.kill()

    def __enter__(self) -> "PgliteClient":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()


def browser_executable_functions(db: PgliteClient, schema: str) -> list[str]:
    """The functions of `schema` a browser may call through PostgREST (`anon` / `authenticated` hold EXECUTE, PUBLIC's
    grant included). Over the whole schema on purpose: a list of known functions misses the one somebody adds."""
    rows = db.query("SELECT p.proname || '(' || pg_get_function_identity_arguments(p.oid) || ')' AS f FROM pg_proc p "
                    "WHERE p.pronamespace = $1::regnamespace AND (has_function_privilege('anon', p.oid, 'EXECUTE') "
                    "OR has_function_privilege('authenticated', p.oid, 'EXECUTE')) ORDER BY 1", [schema])
    return [r["f"] for r in rows]


class _Table:
    """`client.table(t)` as the Supabase stores use it: select / insert / upsert / update / delete + filters, as SQL. Values are
    coerced by the table's own column types (`jsonb_populate_recordset`), and an update or delete without a filter is refused."""

    def __init__(self, pg: PgliteClient, table: str) -> None:
        self.pg, self.name, self.where, self.params, self.orders, self.window = pg, f"{pg.schema}.{table}", [], [], [], ""
        self.verb, self.rows, self.conflict = "select", [], ""

    def select(self, _cols: str = "*") -> "_Table":
        return self

    def insert(self, rows: Any) -> "_Table":
        self.verb, self.rows = "insert", rows if isinstance(rows, list) else [rows]
        return self

    def upsert(self, rows: Any, *, on_conflict: str, ignore_duplicates: bool = False) -> "_Table":
        self.insert(rows)
        sets = ", ".join(f"{c} = EXCLUDED.{c}" for c in self.rows[0])
        self.conflict = f"ON CONFLICT ({on_conflict}) DO " + ("NOTHING" if ignore_duplicates else f"UPDATE SET {sets}")
        return self

    def update(self, patch: dict) -> "_Table":
        self.verb, self.rows = "update", [patch]
        return self

    def delete(self) -> "_Table":
        self.verb = "delete"
        return self

    def _cond(self, col: str, op: str, value: Any) -> "_Table":
        self.params.append(value)
        self.where.append(f"t.{col} {op} ${len(self.params)}")
        return self

    def eq(self, col, v):
        return self._cond(col, "=", v)

    def neq(self, col, v):
        return self._cond(col, "<>", v)

    def gte(self, col, v):
        return self._cond(col, ">=", v)

    def lt(self, col, v):
        return self._cond(col, "<", v)

    def lte(self, col, v):
        return self._cond(col, "<=", v)

    def gt(self, col, v):
        return self._cond(col, ">", v)

    def is_(self, col, _null):
        self.where.append(f"t.{col} IS NULL")
        return self

    @property
    def not_(self) -> Any:
        """`q.not_.is_(col, "null")`, the one negation the stores use."""
        return SimpleNamespace(is_=lambda col, _null: self.where.append(f"t.{col} IS NOT NULL") or self)

    def or_(self, expr: str) -> "_Table":
        """`col.op.value,...` with `is.null` and the comparison operators."""
        parts = []
        for term in expr.split(","):
            col, op, value = term.split(".", 2)
            if op == "is":
                parts.append(f"t.{col} IS NULL")
                continue
            self.params.append(value)
            parts.append(f"t.{col} {dict(eq='=', lt='<', lte='<=', gt='>', gte='>=')[op]} ${len(self.params)}")
        self.where.append(f"({' OR '.join(parts)})")
        return self

    def in_(self, col, values):
        marks = []
        for v in values:
            self.params.append(v)
            marks.append(f"${len(self.params)}")
        self.where.append(f"t.{col} IN ({', '.join(marks)})")
        return self

    def order(self, col, *, desc=False):
        self.orders.append(f"t.{col} {'DESC' if desc else 'ASC'}")
        return self

    def range(self, a, b):
        self.window = f"LIMIT {b - a + 1} OFFSET {a}"
        return self

    def limit(self, n):
        return self.range(0, n - 1)

    def execute(self) -> Any:
        where = " AND ".join(self.where)
        if self.verb in ("update", "delete") and not where:
            raise ValueError(f"{self.verb} on {self.name} without a filter")
        if self.verb == "select":
            order = f"ORDER BY {', '.join(self.orders)}" if self.orders else ""
            sql = f"SELECT to_jsonb(t.*) AS r FROM {self.name} t WHERE {where or 'true'} {order} {self.window}"
        elif self.verb == "delete":
            sql = f"DELETE FROM {self.name} t WHERE {where} RETURNING to_jsonb(t.*) AS r"
        else:
            cols = list(self.rows[0])
            self.params.append(json.dumps(self.rows))
            src = f"jsonb_populate_recordset(NULL::{self.name}, ${len(self.params)}::jsonb) AS src"
            if self.verb == "update":
                sql = f"UPDATE {self.name} t SET {', '.join(f'{c} = src.{c}' for c in cols)} FROM {src} WHERE {where} RETURNING to_jsonb(t.*) AS r"
            else:
                sql = (f"INSERT INTO {self.name} AS t ({', '.join(cols)}) SELECT {', '.join(f'src.{c}' for c in cols)} FROM {src} "
                       f"{self.conflict} RETURNING to_jsonb(t.*) AS r")
        return SimpleNamespace(data=[row["r"] for row in self.pg.query(sql, self.params)])


class PgliteRestClient:
    """A PgliteClient with the table builder a Supabase store uses beside its RPCs (`table().select().eq()...execute()`)."""

    def __init__(self, pg: PgliteClient) -> None:
        self.pg = pg

    def table(self, name: str) -> _Table:
        return _Table(self.pg, name)

    def rpc(self, name: str, params: dict):
        return self.pg.rpc(name, params)
