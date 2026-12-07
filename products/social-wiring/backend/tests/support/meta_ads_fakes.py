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

from datetime import date, timedelta
from types import SimpleNamespace
from typing import Any

from noctusai_lib.domain.transition_log import FakeTransitionLog
from noctusai_lib.integrations.meta import ad_analytics_row_from_body
from noctusai_lib.integrations.meta.ads_kpis import split_breakdowns


class FakeTable:
    def __init__(self, store: list[dict], requests: list[tuple[str, int]] | None = None):
        self._store = store
        self.requests = requests if requests is not None else []
        self._mode: str | None = None
        self._filters: list[tuple[str, str, Any]] = []
        self._orders: list[tuple[str, bool]] = []  # PostgREST applies chained .order() calls as sort keys
        self._range: tuple[int, int] | None = None
        self._payload: dict | None = None
        self._on_conflict: list[str] = []
        self._ignore_duplicates = False

    # select-side chain
    def select(self, cols="*", *_a, **_k):
        # Projects the selected columns the way PostgREST does, so code that reads a column it never
        # selected fails here, not in prod (2026-12-05: `id` missing from two paged selects passed every
        # test and broke the daily sync). Embeds/aliases (`(`, `:`) are not modelled: they keep the full row.
        self._mode = "select"
        self._cols = None if cols.strip() == "*" or "(" in cols or ":" in cols else [
            c.strip() for c in cols.split(",") if c.strip()]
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
        self._orders.append((col, desc))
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

    def insert(self, payload, **_k):
        self._mode = "insert"
        self._payloads = [dict(p) for p in payload] if isinstance(payload, list) else [dict(payload)]
        self.requests.append(("insert", len(self._payloads)))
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
        if self._mode == "insert":
            for payload in self._payloads:
                self._store.append({"id": f"row-{len(self._store) + 1}", **payload})
            return SimpleNamespace(data=[dict(p) for p in self._payloads])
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
        for col, desc in reversed(self._orders):  # stable sorts, last key first
            rows = sorted(rows, key=lambda r, c=col: r.get(c) or "", reverse=desc)
        if self._range is not None:
            start, end = self._range
            rows = rows[start:end + 1]
        cols = getattr(self, "_cols", None)
        if cols is not None:
            rows = [{c: r.get(c) for c in cols} for r in rows]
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


# ─── Meta side ───────────────────────────────────────────────────────────

#: The lifetime span the scripted lifetime rows report.
LIFETIME_SINCE, LIFETIME_UNTIL = "2026-08-01", "2026-11-20"


def graph_row(ad_id: str, day: date | None, *, spend="10.00", impressions="1000",
              name="ONE1234 | carrossel", breakdown: dict[str, str] | None = None) -> dict:
    """A Graph ``act_<id>/insights`` level=ad row (daily when ``day``, else lifetime)."""
    row = {
        "ad_id": ad_id, "ad_name": name, "adset_id": "as1", "campaign_id": "c1",
        "spend": spend, "impressions": impressions, "reach": "800", "frequency": "1.25",
        "clicks": "12", "ctr": "1.2", "cpm": "10.0", "cpc": "0.83", "inline_link_clicks": "9",
        "actions": [{"action_type": "lead", "value": "2"}],
        "video_p25_watched_actions": [{"action_type": "video_view", "value": "300"}],
        **(breakdown or {}),
    }
    if day is not None:
        row["date_start"] = row["date_stop"] = day.isoformat()
    else:
        row["date_start"], row["date_stop"] = LIFETIME_SINCE, LIFETIME_UNTIL
    return row


#: One bucket per breakdown dimension set (the keys Graph returns for it).
BREAKDOWN_BUCKETS = {
    "age,gender": {"age": "25-34", "gender": "female"},
    "publisher_platform,platform_position": {"publisher_platform": "instagram", "platform_position": "feed"},
    "region": {"region": "Sao Paulo (state)"},
    "device_platform": {"device_platform": "mobile_app"},
    "hourly_stats_aggregated_by_advertiser_time_zone": {
        "hourly_stats_aggregated_by_advertiser_time_zone": "20:00:00 - 20:59:59"},
}


class ScriptedAdapter:
    """``ad_account_insights`` like Graph: daily calls (``time_increment=1``) answer one row per
    (ad, day) inside ``time_range`` (or ``daily_rows`` verbatim), filtered by ``object_ids``;
    lifetime calls one row per asked ad; breakdown calls one bucket row per ad. Every call is
    recorded (``level``, ``object_ids``, ``time_range``, ``time_increment``, ``breakdowns``)."""

    def __init__(self, ads=("a1", "a2"), *, daily_rows=None, names: dict[str, str] | None = None):
        self.ads = ads
        self.calls: list[dict] = []
        self.daily_rows = daily_rows
        self.names = names or {}

    def _name(self, ad_id: str) -> str:
        return self.names.get(ad_id, "ONE1234 | carrossel")

    def ad_account_insights(self, ad_account_id, *, level, object_ids=None, time_range=None,
                            time_increment="all_days", breakdowns=None, **_k):
        self.calls.append({"level": level, "object_ids": object_ids, "time_range": time_range,
                           "time_increment": time_increment, "breakdowns": breakdowns})
        ads = [a for a in self.ads if not object_ids or a in object_ids]
        if breakdowns:
            (dims,) = breakdowns
            keys = split_breakdowns([dims])
            return [ad_analytics_row_from_body(
                graph_row(a, None, name=self._name(a), breakdown=BREAKDOWN_BUCKETS[dims]),
                level="ad", breakdown_keys=keys) for a in ads]
        if time_increment == "all_days":
            return [ad_analytics_row_from_body(graph_row(a, None, name=self._name(a)), level="ad")
                    for a in (object_ids or [])]
        if self.daily_rows is not None:
            return self.daily_rows
        lo, hi = time_range
        out, d = [], lo
        while d <= hi:
            out += [ad_analytics_row_from_body(graph_row(a, d, name=self._name(a)), level="ad") for a in ads]
            d += timedelta(days=1)
        return out


class MirroredRunLog(FakeTransitionLog):
    """The seed ``FakeTransitionLog`` whose ``create`` also lands the state row in the
    ``FakeAdminClient`` table -- what the real ``<agg>_create`` RPC does in Postgres (state row
    + event in one transaction), so the service's table reads see the run."""

    def __init__(self, cfg, admin: FakeAdminClient) -> None:
        super().__init__(cfg)
        self._admin = admin
        self._tick = 0

    def create(self, org_id, row, **kw):
        # `created_at DEFAULT now()`: strictly increasing, so "newest first" is assertable.
        self._tick += 1
        self.state_defaults["created_at"] = f"2026-12-02T12:00:{self._tick:02d}+00:00"
        out = super().create(org_id, row, **kw)
        if out.status == "ok":
            state = self.state_row(org_id, out.event["entity_id"])
            self._admin.tables.setdefault(self.cfg.state_table, []).append(state)
        return out


__all__ = [
    "BREAKDOWN_BUCKETS",
    "FakeAdminClient",
    "FakeTable",
    "MirroredRunLog",
    "ScriptedAdapter",
    "graph_row",
]
