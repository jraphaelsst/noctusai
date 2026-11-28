"""Shared test doubles for the ``meta_ads`` module (sync service, property report).

``FakeAdminClient`` is a Supabase-shaped admin client with REAL ``on_conflict``
dedup semantics (update-in-place on a conflict-key match, append otherwise;
``ignore_duplicates=True`` no-ops on a match), ``update(...)`` with filters, and
``range(start, end)`` paging, so "run twice -> no duplicate rows" and "a stale
object is marked" are genuine assertions. ``schema(...)`` returns the same
client: one shared store, like the real stateless HTTP client.

Moved here from ``tests/services/test_ads_sync_service.py`` (2026-11-28) when
the ad-insights and property-report suites needed the same double (N=2).
"""
from __future__ import annotations

from types import SimpleNamespace
from typing import Any


class FakeTable:
    def __init__(self, store: list[dict], requests: list[tuple[str, int]] | None = None):
        self._store = store
        self.requests = requests if requests is not None else []
        self._mode: str | None = None
        self._filters: list[tuple[str, str, Any]] = []
        self._order_col: str | None = None
        self._order_desc = False
        self._range: tuple[int, int] | None = None
        self._payload: dict | None = None
        self._on_conflict: list[str] = []
        self._ignore_duplicates = False

    # select-side chain
    def select(self, *_a, **_k):
        self._mode = "select"
        return self

    def eq(self, col, val):
        self._filters.append(("eq", col, val))
        return self

    def in_(self, col, vals):
        self._filters.append(("in", col, list(vals)))
        return self

    def is_(self, col, val):
        self._filters.append(("is", col, val))
        return self

    def gte(self, col, val):
        self._filters.append(("gte", col, val))
        return self

    def lte(self, col, val):
        self._filters.append(("lte", col, val))
        return self

    def lt(self, col, val):
        self._filters.append(("lt", col, val))
        return self

    def order(self, col, desc=False):
        self._order_col = col
        self._order_desc = desc
        return self

    def range(self, start, end):
        self._range = (start, end)
        return self

    # write-side chain
    def upsert(self, payload, *, on_conflict="", ignore_duplicates=False, **_k):
        self._mode = "upsert"
        # A list payload = one multi-row request (recorded so a test can count requests).
        self._payloads = [dict(p) for p in payload] if isinstance(payload, list) else [dict(payload)]
        self._payload = self._payloads[0] if self._payloads else {}
        self.requests.append(("upsert", len(self._payloads)))
        self._on_conflict = [c.strip() for c in on_conflict.split(",") if c.strip()]
        self._ignore_duplicates = ignore_duplicates
        return self

    def update(self, payload):
        self._mode = "update"
        self._payload = dict(payload)
        return self

    def execute(self):
        if self._mode == "upsert":
            return self._do_upsert()
        if self._mode == "update":
            return self._do_update()
        return self._do_select()

    def _matches_conflict(self, row: dict) -> bool:
        for c in self._on_conflict:
            if c == "breakdown_key_norm":
                # Mirrors the migration's `breakdown_key_norm GENERATED
                # ALWAYS AS (COALESCE(breakdown_key, '')) STORED` column.
                if (row.get("breakdown_key") or "") != (self._payload.get("breakdown_key") or ""):
                    return False
                continue
            if row.get(c) != self._payload.get(c):
                return False
        return True

    def _do_upsert(self):
        for payload in self._payloads:
            self._payload = payload
            existing_idx = None
            if self._on_conflict:
                for i, row in enumerate(self._store):
                    if self._matches_conflict(row):
                        existing_idx = i
                        break
            if existing_idx is not None:
                if not self._ignore_duplicates:
                    self._store[existing_idx] = {**self._store[existing_idx], **payload}
            else:
                self._store.append({"id": f"row-{len(self._store) + 1}", **payload})
        return SimpleNamespace(data=[dict(p) for p in self._payloads])

    def _filtered(self) -> list[dict]:
        rows = list(self._store)
        for op, col, val in self._filters:
            if op == "eq":
                rows = [r for r in rows if r.get(col) == val]
            elif op == "in":
                rows = [r for r in rows if r.get(col) in val]
            elif op == "is":
                target = None if val in ("null", None) else val
                rows = [r for r in rows if r.get(col) == target]
            elif op == "gte":
                rows = [r for r in rows if r.get(col) is not None and r.get(col) >= val]
            elif op == "lte":
                rows = [r for r in rows if r.get(col) is not None and r.get(col) <= val]
            elif op == "lt":
                rows = [r for r in rows if r.get(col) is not None and r.get(col) < val]
        return rows

    def _do_update(self):
        hit = self._filtered()
        ids = {id(r) for r in hit}
        for i, row in enumerate(self._store):
            if id(row) in ids:
                self._store[i] = {**row, **self._payload}
        return SimpleNamespace(data=[{**r, **self._payload} for r in hit])

    def _do_select(self):
        rows = self._filtered()
        if self._order_col:
            rows = sorted(
                rows, key=lambda r: r.get(self._order_col) or "", reverse=self._order_desc
            )
        if self._range is not None:
            start, end = self._range
            rows = rows[start:end + 1]
        return SimpleNamespace(data=rows)


class FakeAdminClient:
    def __init__(self) -> None:
        self.tables: dict[str, list[dict]] = {}
        #: Write requests per table: ``{table: [("upsert", rows_in_request), ...]}``.
        self.requests: dict[str, list[tuple[str, int]]] = {}

    def schema(self, _name: str) -> "FakeAdminClient":
        return self

    def table(self, name: str) -> FakeTable:
        self.tables.setdefault(name, [])
        return FakeTable(self.tables[name], self.requests.setdefault(name, []))


__all__ = ["FakeAdminClient", "FakeTable"]
