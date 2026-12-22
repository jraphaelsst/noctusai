"""PostgREST's part of the local Supabase: the subset of its HTTP language our clients speak, over the REAL database.

NOT PostgREST. It keeps what matters to a journey: every request is one transaction run AS the role of the token
(`SET LOCAL ROLE` + `request.jwt.claims`), so grants, RLS, constraints and triggers are the database's own answer, and errors
carry the same code / status shape. Anything outside the subset answers 501 and is listed in the run's report: never a guess.
"""
from __future__ import annotations

import json
import re
from typing import Any

import psycopg2
from psycopg2 import sql

from fila import Fila

MAX_ROWS = 1000  # Supabase's default `max-rows`
OPS = {"eq": "=", "neq": "<>", "gt": ">", "gte": ">=", "lt": "<", "lte": "<=", "cs": "@>", "cd": "<@", "ov": "&&"}
RESERVED = {"select", "order", "limit", "offset", "on_conflict", "columns"}
_STATUS = {"23503": 409, "23505": 409, "25006": 405, "42883": 404, "42P01": 404, "42P17": 500, "42501": 403}


class Unsupported(Exception):
    pass


class RestError(Exception):
    def __init__(self, status: int, code: str, message: str, details: Any = None, hint: Any = None) -> None:
        self.status, self.body = status, {"code": code, "message": message, "details": details, "hint": hint}


def _split(text: str, sep: str = ",") -> list[str]:
    """Splits at the top level: not inside parentheses, braces or double quotes."""
    parts, depth, quoted, cur, i = [], 0, False, "", 0
    while i < len(text):
        c = text[i]
        if quoted and c == "\\":
            cur += text[i:i + 2]
            i += 2
            continue
        if c == '"':
            quoted = not quoted
        elif not quoted:
            depth += (c in "({") - (c in ")}")
            if c == sep and depth == 0:
                parts.append(cur)
                cur, i = "", i + 1
                continue
        cur += c
        i += 1
    return [*parts, cur] if (cur or parts) else []


def _unquote(v: str) -> str:
    return re.sub(r"\\(.)", r"\1", v[1:-1]) if len(v) > 1 and v[0] == v[-1] == '"' else v


def _column(name: str, alias: str = "t") -> sql.Composable:
    m = re.fullmatch(r"([A-Za-z_]\w*)((?:->>?\w+)*)", name)
    if not m:
        raise Unsupported(f"column {name!r}")
    out: sql.Composable = sql.Identifier(alias, m[1])
    for arrow, key in re.findall(r"(->>?)(\w+)", m[2]):
        out = sql.SQL("{}" + arrow + "{}").format(out, sql.Literal(key))
    return out


def _condition(column: str, expr: str) -> sql.Composable:
    negate = expr.startswith("not.")
    op, _, value = expr.removeprefix("not.").partition(".")
    col = _column(column)
    if op in OPS:
        cond = sql.SQL("{} " + OPS[op] + " {}").format(col, sql.Literal(value))
    elif op in ("like", "ilike"):
        cond = sql.SQL("{} " + op.upper() + " {}").format(col, sql.Literal(value.replace("*", "%")))
    elif op == "is" and value in ("null", "true", "false"):
        cond = sql.SQL("{} IS " + value.upper()).format(col)
    elif op == "in" and value[:1] == "(" and value[-1:] == ")":
        # array literal, so each element gets the column's own type (as PostgREST does)
        items = [_unquote(v) for v in _split(value[1:-1])]
        literal = "{" + ",".join('"' + v.replace("\\", "\\\\").replace('"', '\\"') + '"' for v in items) + "}"
        cond = sql.SQL("{} = ANY ({})").format(col, sql.Literal(literal))
    else:
        raise Unsupported(f"filter {column}={expr}")
    return sql.SQL("NOT ({})").format(cond) if negate else cond


def _logic(joiner: str, inner: str) -> sql.Composable:
    conds = []
    for item in _split(inner):
        nested = re.fullmatch(r"(not\.)?(and|or)\((.*)\)", item, re.S)
        if nested:
            c = _logic(nested[2], nested[3])
            conds.append(sql.SQL("NOT ({})").format(c) if nested[1] else c)
        else:
            column, _, expr = item.partition(".")
            conds.append(_condition(_unquote(column), _unquote_value(expr)))
    return sql.SQL("({})").format(sql.SQL(f" {joiner.upper()} ").join(conds))


def _unquote_value(expr: str) -> str:
    head, dot, value = expr.partition(".")
    return head + dot + _unquote(value)


def _where(params: list[tuple[str, str]]) -> sql.Composable:
    conds = []
    for k, v in params:
        if k in RESERVED:
            continue
        if k in ("or", "and", "not.or", "not.and"):
            c = _logic(k.removeprefix("not."), v[1:-1])
            conds.append(sql.SQL("NOT ({})").format(c) if k.startswith("not.") else c)
        else:
            conds.append(_condition(k, v))
    return sql.SQL(" WHERE ") + sql.SQL(" AND ").join(conds) if conds else sql.SQL("")


def _order(spec: str | None) -> sql.Composable:
    if not spec:
        return sql.SQL("")
    items = []
    for part in _split(spec):
        name, *flags = part.split(".")
        extra = ""
        for f in flags:
            extra += {"asc": " ASC", "desc": " DESC", "nullsfirst": " NULLS FIRST", "nullslast": " NULLS LAST"}[f]
        items.append(_column(name) + sql.SQL(extra))
    return sql.SQL(" ORDER BY ") + sql.SQL(", ").join(items)


class Rest:
    def __init__(self, dsn: str, schemas: tuple[str, ...]) -> None:
        self._pool = Fila(12, dsn)
        self._schemas = schemas
        self.unsupported: list[str] = []

    # -- plumbing ---------------------------------------------------------------------------------------
    def _run(self, schema: str, claims: dict, work: Any) -> Any:
        if schema not in self._schemas:
            raise RestError(406, "PGRST106", f"The schema must be one of the following: {', '.join(self._schemas)}")
        role = claims.get("role", "anon")
        con = self._pool.getconn()
        try:
            with con, con.cursor() as cur:
                cur.execute(sql.SQL("SET LOCAL ROLE {}").format(sql.Identifier(role)))
                settings = {"search_path": f'"{schema}", public, extensions', "request.jwt.claims": json.dumps(claims), "request.jwt.claim.role": role,
                            "request.jwt.claim.sub": claims.get("sub", ""), "request.jwt.claim.email": claims.get("email", "")}
                for k, v in settings.items():
                    cur.execute("SELECT set_config(%s, %s, true)", (k, v))
                return work(cur)
        except psycopg2.Error as exc:
            code = exc.pgcode or "XX000"
            status = _STATUS.get(code) or (400 if code[:2] in ("22", "23", "42", "P0") else 500)
            if code == "42501" and role == "anon":
                status = 401
            raise RestError(status, code, exc.diag.message_primary or str(exc), exc.diag.message_detail, exc.diag.message_hint) from None
        finally:
            self._pool.putconn(con)

    def _columns(self, cur: Any, schema: str, table: str, spec: str | None) -> sql.Composable:
        out = []
        for item in _split(re.sub(r"\s+", "", spec or "*")):
            embed = re.fullmatch(r"(?:(\w+):)?(\w+)(?:!(\w+))?\((.*)\)", item)
            if embed:
                out.append(self._embed(cur, schema, table, embed[1] or embed[2], embed[2], embed[4]))
            elif item == "*":
                out.append(sql.SQL("t.*"))
            else:
                m = re.fullmatch(r"(?:(\w+):)?([\w>-]+?)(?:::(\w+))?", item)
                if not m:
                    raise Unsupported(f"select {item!r}")
                name = m[1] or re.split(r"->>?", m[2])[-1]
                out.append(sql.SQL("{}" + (f"::{m[3]}" if m[3] else "") + " AS {}").format(_column(m[2]), sql.Identifier(name)))
        return sql.SQL(", ").join(out)

    @staticmethod
    def _embed(cur: Any, schema: str, table: str, label: str, other: str, cols: str) -> sql.Composable:
        cur.execute("""SELECT a.attname, b.attname, n.nspname FROM pg_constraint c
                       JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = c.conkey[1]
                       JOIN pg_attribute b ON b.attrelid = c.confrelid AND b.attnum = c.confkey[1]
                       JOIN pg_class r ON r.oid = c.confrelid JOIN pg_namespace n ON n.oid = r.relnamespace
                       WHERE c.contype = 'f' AND cardinality(c.conkey) = 1 AND c.conrelid = to_regclass(%s) AND r.relname = %s""",
                    (f'"{schema}"."{table}"', other))
        found = cur.fetchall()
        if len(found) != 1 or not re.fullmatch(r"\w+(,\w+)*", cols):
            raise Unsupported(f"embed {table} -> {other}({cols}): {len(found)} to-one keys")
        mine, theirs, ns = found[0]
        picked = sql.SQL(", ").join(sql.Identifier("e", c) for c in cols.split(","))
        return sql.SQL("(SELECT row_to_json(x) FROM (SELECT {} FROM {} e WHERE {} = {}) x) AS {}").format(
            picked, sql.Identifier(ns, other), sql.Identifier("e", theirs), sql.Identifier("t", mine), sql.Identifier(label))

    # -- verbs ------------------------------------------------------------------------------------------
    def read(self, schema: str, table: str, params: list[tuple[str, str]], claims: dict, count: bool, bounds: tuple[int, int | None] | None) -> tuple[list, int | None]:
        q = dict(params)
        offset = bounds[0] if bounds else int(q.get("offset", 0))
        limit = (bounds[1] if bounds else None) or int(q.get("limit", MAX_ROWS))

        def work(cur: Any) -> tuple[list, int | None]:
            source, where = sql.Identifier(schema, table), _where(params)
            total = None
            if count:
                cur.execute(sql.SQL("SELECT count(*) FROM {} t{}").format(source, where))
                total = cur.fetchone()[0]
            return self._json(cur, sql.SQL("SELECT {} FROM {} t{}{} LIMIT {} OFFSET {}").format(
                self._columns(cur, schema, table, q.get("select")), source, where, _order(q.get("order")), sql.Literal(min(limit, MAX_ROWS)), sql.Literal(offset))), total
        return self._run(schema, claims, work)

    @staticmethod
    def _json(cur: Any, query: sql.Composable) -> list:
        cur.execute(sql.SQL("SELECT coalesce(json_agg(q), '[]') FROM ({}) q").format(query))
        return cur.fetchone()[0]

    def _write(self, cur: Any, schema: str, table: str, statement: sql.Composable, spec: str | None) -> list:
        """The written rows, shaped by `select` (also for a write that asked for nothing back: the caller drops them)."""
        cur.execute(sql.SQL("WITH t AS ({} RETURNING *) SELECT coalesce(json_agg(q), '[]') FROM (SELECT {} FROM t) q").format(
            statement, self._columns(cur, schema, table, spec)))
        return cur.fetchone()[0]

    def insert(self, schema: str, table: str, params: list[tuple[str, str]], claims: dict, body: Any, prefer: str, wants_rows: bool) -> list:
        q, rows = dict(params), body if isinstance(body, list) else [body]
        cols = [_unquote(c) for c in q["columns"].split(",")] if q.get("columns") else sorted({k for r in rows for k in r})

        def work(cur: Any) -> list:
            names = sql.SQL(", ").join(map(sql.Identifier, cols))
            target = sql.Identifier(schema, table)
            st = sql.SQL("INSERT INTO {} AS t ({}) SELECT {} FROM json_populate_recordset(null::{}, {}) r").format(
                target, names, names, target, sql.Literal(json.dumps(rows))) if cols else sql.SQL("INSERT INTO {} AS t DEFAULT VALUES").format(target)
            if "resolution=" in prefer:
                conflict = q.get("on_conflict")
                keys = [c.strip() for c in conflict.split(",")] if conflict else self._primary_key(cur, schema, table)
                st += sql.SQL(" ON CONFLICT ({}) ").format(sql.SQL(", ").join(map(sql.Identifier, keys)))
                st += sql.SQL("DO NOTHING") if "ignore-duplicates" in prefer else sql.SQL("DO UPDATE SET ") + sql.SQL(", ").join(
                    sql.SQL("{0} = EXCLUDED.{0}").format(sql.Identifier(c)) for c in cols)
            return self._finish(cur, schema, table, st, q, wants_rows)
        return self._run(schema, claims, work)

    def _finish(self, cur: Any, schema: str, table: str, st: sql.Composable, q: dict, wants_rows: bool) -> list:
        if wants_rows:
            return self._write(cur, schema, table, st, q.get("select"))
        cur.execute(st)  # no RETURNING: a role with INSERT but no SELECT must behave as in production
        return []

    @staticmethod
    def _primary_key(cur: Any, schema: str, table: str) -> list[str]:
        cur.execute("SELECT a.attname FROM pg_index i JOIN pg_attribute a ON a.attrelid = i.indrelid AND a.attnum = ANY (i.indkey) "
                    "WHERE i.indisprimary AND i.indrelid = to_regclass(%s)", (f'"{schema}"."{table}"',))
        return [r[0] for r in cur.fetchall()]

    def update(self, schema: str, table: str, params: list[tuple[str, str]], claims: dict, body: dict, wants_rows: bool) -> list:
        def work(cur: Any) -> list:
            if not body:
                return []
            target, cols = sql.Identifier(schema, table), sorted(body)
            st = sql.SQL("UPDATE {} AS t SET {} FROM json_populate_record(null::{}, {}) r{}").format(
                target, sql.SQL(", ").join(sql.SQL("{0} = r.{0}").format(sql.Identifier(c)) for c in cols), target, sql.Literal(json.dumps(body)), _where(params))
            if not wants_rows:
                cur.execute(st)
                return []
            cols_out = self._columns(cur, schema, table, dict(params).get("select"))
            cur.execute(sql.SQL("WITH t AS ({} RETURNING t.*) SELECT coalesce(json_agg(q), '[]') FROM (SELECT {} FROM t) q").format(st, cols_out))
            return cur.fetchone()[0]
        return self._run(schema, claims, work)

    def delete(self, schema: str, table: str, params: list[tuple[str, str]], claims: dict, wants_rows: bool) -> list:
        return self._run(schema, claims, lambda cur: self._finish(
            cur, schema, table, sql.SQL("DELETE FROM {} AS t{}").format(sql.Identifier(schema, table), _where(params)), dict(params), wants_rows))

    def call(self, schema: str, fn: str, params: list[tuple[str, str]], claims: dict, args: dict) -> tuple[Any, bool]:
        """(result, is a set of rows)."""
        def work(cur: Any) -> tuple[Any, bool]:
            cur.execute("""SELECT p.proargnames, p.proargmodes::text[], p.proretset, t.typtype, t.typname, p.pronargs, p.pronargdefaults,
                                  ARRAY (SELECT format_type(x, null) FROM unnest(p.proargtypes) WITH ORDINALITY u(x, o) ORDER BY o)
                           FROM pg_proc p JOIN pg_type t ON t.oid = p.prorettype
                           WHERE p.pronamespace = to_regnamespace(%s) AND p.proname = %s""", (f'"{schema}"', fn))
            for names, modes, is_set, typtype, typname, n, defaults, types in cur.fetchall():
                inputs = [nm for nm, md in zip(names or [], modes or ["i"] * len(names or [])) if md in ("i", "b", "v")]
                if set(args) <= set(inputs) and n - defaults <= len(args) <= n:
                    break
            else:
                raise RestError(404, "PGRST202", f"Could not find the function {schema}.{fn}({', '.join(sorted(args))}) in the schema cache")
            by_name = dict(zip(inputs, types))
            called = sql.SQL("{}({})").format(sql.Identifier(schema, fn), sql.SQL(", ").join(
                sql.SQL("{} => (SELECT v FROM json_to_record({}) AS j(v " + by_name[a] + "))").format(sql.Identifier(a), sql.Literal(json.dumps({"v": v})))
                for a, v in args.items()))
            if typname == "void":
                cur.execute(sql.SQL("SELECT {}").format(called))
                return None, False
            if typtype == "c" or typname == "record":
                q = dict(params)
                limit = sql.SQL(" LIMIT {}").format(sql.Literal(int(q["limit"]))) if q.get("limit") else sql.SQL("")
                rows = self._json(cur, sql.SQL("SELECT {} FROM {} t{}{}{}").format(
                    self._columns(cur, schema, fn, q.get("select")), called, _where(params), _order(q.get("order")), limit))
                return (rows, True) if is_set else (rows[0] if rows else None, False)
            cur.execute(sql.SQL("SELECT to_json(v) FROM {} v").format(called))
            values = [r[0] for r in cur.fetchall()]
            return (values, True) if is_set else (values[0], False)
        return self._run(schema, claims, work)


__all__ = ["Rest", "RestError", "Unsupported"]
