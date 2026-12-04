"""Meta Ads per-property report — read side (roadmap meta-ads-analytics-2026-11, S2b).

Feeds the seed engine ``noctusai_lib.integrations.meta.ads_kpis`` from storage and
returns its ``noctus.meta-ads-kpis/v1.1`` dict untouched. ZERO KPI arithmetic here:
the app and the MCP tool (S3) read identical numbers because both call
``build_property_report`` over the same Graph-shaped rows.

Inputs, all org-scoped:

- daily rows: ``ads_insight_snapshots`` (``level='ad'``, unbroken) -> ``raw`` (the
  full Graph row written by ``AdsSyncService.sync_ad_insights``);
- lifetime rows: ``ads_insight_windows`` (``window_kind='lifetime'``) -> ``raw``;
  refreshed through the injected ``refresh`` callable when missing or older than
  ``LIFETIME_TTL`` (reach / frequency / video curve are not additive, so they are
  Meta's own aggregate, never a sum of days);
- the property's ads / ad sets / campaigns: ``ads_objects`` (ads named with the
  exact property code, ``ads_kpis.parse_property``); objects Meta no longer
  returns (``missing_since``) are left out of the ad-set pool counts;
- activity: the org's ``ads_activity_events`` inside the window that touch the property's
  ads, ad sets or CAMPAIGNS (a campaign-level ``update_campaign_run_status`` is part of the
  property's story), or whose Meta ``object_name`` carries the exact code -- the same
  selection the live MCP tool makes, so both return the same events;
- breakdowns: ``ads_breakdown_windows`` (migration 384), Meta's breakdown rows of the
  property's ads over the report window, one row per dimension set in ``BREAKDOWNS``
  (refreshed through the live source when missing / older than ``BREAKDOWN_TTL``);
- coverage: the ``ads_history_loads`` ledger says which window days are loaded; a window
  day not loaded is pulled on demand (owning org only, bounded by
  ``REPORT_LOAD_MAX_DAYS``) and whatever stays missing is reported in ``coverage``,
  never served as silent zeros.

Daily rows fed to the engine are the property's WHOLE stored daily history, not only the
window: the engine cuts the window itself and its fatigue reads the first days of delivery
(the live MCP tool feeds lifetime daily rows the same way).

``activity`` / ``adsets`` are ``dataclasses.asdict`` of the seed ``AdActivity`` /
``AdSet``, so the MCP tool's live path (which builds the same dataclasses from the
adapter) matches by construction.

DI seams: ``PropertyReportService(admin_supabase=..., now=...)`` (Class-B,
``KB § PATTERNS/backend/di-test-seam.md``) and the ``live`` argument of ``report`` (a
:class:`PropertyLiveSource`, ``None`` = no Meta pull for this org).
"""
from __future__ import annotations

import logging
from collections import defaultdict
from dataclasses import asdict, fields
from datetime import date, datetime, time, timedelta, timezone
from typing import Any, Callable, Iterable, Protocol
from uuid import UUID

from noctusai_lib.integrations.meta import AdActivity, AdSet
from noctusai_lib.integrations.meta.ads_kpis import build_property_report
from noctusai_lib.integrations.meta.mappers import parse_graph_datetime
from noctusai_lib.integrations.persistence import iter_paged_rows

from app.modules.meta_ads.services.ad_keys import ONE_KEY, property_code as parse_property_code
from app.modules.meta_ads.services.history_coverage import (
    DayRange,
    coverage_status,
    covered_ranges,
    history_since,
    missing_ranges,
)

logger = logging.getLogger(__name__)

_SCHEMA = "social_wiring"
#: Object ids per ``IN()`` filter (PostgREST URL length).
_IN_BATCH = 100
#: A lifetime aggregate older than this is refreshed before the report is built.
LIFETIME_TTL = timedelta(hours=6)

#: A cached breakdown older than this is refreshed before the report is built.
BREAKDOWN_TTL = timedelta(hours=6)
#: The breakdowns the report reads -- the SAME list the live MCP tool pulls
#: (``mcp/noctusai/tools/noctus/sw/meta_ads_report.py`` BREAKDOWNS; kpis.md §5) and the
#: CHECK enum of ``ads_breakdown_windows.dims``.
BREAKDOWNS = (
    "age,gender",
    "publisher_platform,platform_position",
    "region",
    "device_platform",
    "hourly_stats_aggregated_by_advertiser_time_zone",
)
#: Most window days one report request pulls on demand (Meta call budget per request);
#: the rest stays missing and is reported in ``coverage``.
REPORT_LOAD_MAX_DAYS = 93


class PropertyLiveSource(Protocol):
    """What the report may pull from Meta, scoped to ONE org that owns the ad account.
    Every method writes storage (the report then reads storage), never returns rows."""

    def refresh_lifetime(self, ad_ids: list[str]) -> int: ...

    def load_daily(self, ad_ids: list[str], span: DayRange) -> int: ...

    def load_breakdowns(self, scope_key: str, ad_ids: list[str], dims: str, span: DayRange) -> int: ...


def _engine_history_kwargs(history_since_day: date | None) -> dict[str, Any]:
    """Extra ``build_property_report`` kwargs describing how far back the daily history goes.

    NOC-REMEDIATE[meta-ads-history-since]: the seed engine is gaining a ``history_since``
    argument (slice feat/meta-ads-p2r-seed) so fatigue / first-days KPIs can say "history
    starts late" instead of reading a late first stored day as the first day of delivery.
    When it is on dev, return ``{"history_since": history_since_day.isoformat()}`` here
    (value already computed and served in ``coverage.history_since``). -- 2026-12-02
    """
    return {}


def _batched(values: list[str], size: int = _IN_BATCH) -> Iterable[list[str]]:
    for i in range(0, len(values), size):
        yield values[i:i + size]


def _parse_ts(value: Any) -> datetime | None:
    if value is None or isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return parse_graph_datetime(str(value))


class PropertyReportService:
    def __init__(self, *, admin_supabase: Any, now: Callable[[], datetime] | None = None) -> None:
        # Bound once (see AdsSyncService.__init__).
        self._sw = admin_supabase.schema(_SCHEMA)
        self._now = now or (lambda: datetime.now(timezone.utc))

    # ─── reads ─────────────────────────────────────────────────────────

    def _paged(self, build: Callable[[], Any], *, label: str) -> list[dict[str, Any]]:
        return list(iter_paged_rows(
            lambda start, end: build().order("id").range(start, end).execute().data,
            label=label,
        ))

    def _objects(self, org_id: UUID) -> list[dict[str, Any]]:
        return self._paged(
            lambda: (
                self._sw.table("ads_objects")
                .select("id,object_id,level,parent_id,name,objective,status,effective_status,"
                        "daily_budget_cents,optimization_goal,missing_since,raw")
                .eq("org_id", str(org_id))
            ),
            label="ads_objects",
        )

    def _rows_for(self, table: str, org_id: UUID, ids: list[str], *, select: str,
                  refine: Callable[[Any], Any]) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for batch in _batched(sorted(set(ids))):
            out.extend(self._paged(
                lambda b=batch: refine(
                    self._sw.table(table).select(select)
                    .eq("org_id", str(org_id)).in_("object_id", b)
                ),
                label=table,
            ))
        return out

    def _daily(self, org_id: UUID, ad_ids: list[str], *, since: date | None = None,
               until: date | None = None) -> list[dict[str, Any]]:
        def refine_daily(q: Any) -> Any:
            q = q.eq("level", "ad").is_("breakdown_key", "null")
            if since is not None:
                q = q.gte("date", since.isoformat())
            if until is not None:
                q = q.lte("date", until.isoformat())
            return q

        return self._rows_for(
            "ads_insight_snapshots", org_id, ad_ids,
            select="id,object_id,date,spend_cents,raw", refine=refine_daily,
        )

    def _lifetime(self, org_id: UUID, ad_ids: list[str]) -> list[dict[str, Any]]:
        return self._rows_for(
            "ads_insight_windows", org_id, ad_ids,
            select="id,object_id,captured_at,raw",
            refine=lambda q: q.eq("window_kind", "lifetime"),
        )

    # ─── GET /properties ─────────────────────────────────────────────────

    def list_properties(self, *, org_id: UUID) -> list[dict[str, Any]]:
        """Every property code found in the org's ad names, with its spend
        (integer cents, summed from the stored daily rows) and the last day
        it delivered. Most recent delivery first."""
        ads_by_code: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for obj in self._objects(org_id):
            if obj.get("level") != "ad":
                continue
            code = parse_property_code(obj.get("name"))
            if code:
                ads_by_code[code].append(obj)
        ad_code = {a["object_id"]: code for code, ads in ads_by_code.items() for a in ads}
        spend: dict[str, int] = defaultdict(int)
        last: dict[str, str] = {}
        for row in self._daily(org_id, list(ad_code)):
            code = ad_code.get(row["object_id"])
            cents = row.get("spend_cents") or 0
            if code is None or cents <= 0:
                continue
            spend[code] += cents
            if row["date"] > last.get(code, ""):
                last[code] = row["date"]
        out = [
            {
                "property_code": code,
                "ads": len(ads),
                "active_ads": sum(
                    1 for a in ads
                    if a.get("effective_status") == "ACTIVE" and not a.get("missing_since")
                ),
                "spend_cents": spend.get(code, 0),
                "last_delivery_date": last.get(code),
            }
            for code, ads in ads_by_code.items()
        ]
        out.sort(key=lambda p: p["property_code"])
        out.sort(key=lambda p: p["last_delivery_date"] or "", reverse=True)
        return out

    # ─── GET /properties/{code}/report ───────────────────────────────────

    def report(
        self,
        *,
        org_id: UUID,
        code: str,
        since: date,
        until: date,
        live: PropertyLiveSource | None,
    ) -> dict[str, Any] | None:
        """The report payload, or ``None`` when no stored ad carries ``code``.

        ``live`` is the Meta source of the org that OWNS the ad account (``None`` for any
        other org: a Graph pull for it would copy the operator's ad data into it). With it,
        missing window days, stale lifetime rows and stale breakdowns are pulled first."""
        code = code.upper()
        objects = self._objects(org_id)
        ads = [o for o in objects if o.get("level") == "ad"
               and parse_property_code(o.get("name")) == code]
        if not ads:
            return None
        ad_ids = sorted(a["object_id"] for a in ads)
        adset_ids = sorted({a["parent_id"] for a in ads if a.get("parent_id")})
        campaign_ids = sorted({
            o["parent_id"] for o in objects
            if o.get("level") == "adset" and o["object_id"] in adset_ids and o.get("parent_id")
        })
        window = DayRange(since, until)

        loaded_now = self._ensure_window(org_id, ad_ids, window, live)
        covered = covered_ranges(self._loads(org_id), ad_ids)
        missing = missing_ranges(window, covered)
        first_day = history_since(covered, until=until)

        daily = self._daily(org_id, ad_ids)
        lifetime = self._fresh_lifetime(org_id, ad_ids, daily, live)
        breakdowns = self._fresh_breakdowns(org_id, code, ad_ids, window, live)

        by_parent: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for o in objects:
            if o.get("level") == "ad" and o.get("parent_id") and not o.get("missing_since"):
                by_parent[o["parent_id"]].append(
                    {"name": o.get("name"), "effective_status": o.get("effective_status")}
                )
        campaign_objectives = {
            o["object_id"]: o["objective"] for o in objects
            if o.get("level") == "campaign" and o.get("objective")
        }
        report = build_property_report(
            [r["raw"] for r in lifetime if r.get("raw")],
            [r["raw"] for r in daily if r.get("raw")],
            property_code=code,
            key_of=ONE_KEY,
            window_since=since.isoformat(),
            window_until=until.isoformat(),
            breakdown_rows={dims: rows for dims, rows in breakdowns.items()},
            adset_siblings={sid: by_parent.get(sid, []) for sid in adset_ids},
            campaign_objectives=campaign_objectives,
            **_engine_history_kwargs(first_day),
        ).to_dict()

        captured = [c for c in (_parse_ts(r.get("captured_at")) for r in lifetime) if c]
        return {
            "report": report,
            "activity": self._activity(
                org_id, code, set(ad_ids) | set(adset_ids) | set(campaign_ids), since, until,
            ),
            "adsets": [
                asdict(self._adset(o)) for o in objects
                if o.get("level") == "adset" and o["object_id"] in adset_ids
            ],
            # The OLDEST lifetime capture the report used: the honest freshness.
            "captured_at": min(captured).isoformat() if captured else None,
            "coverage": {
                "status": coverage_status(window, covered),
                # first day ad-level daily history is guaranteed for these ads (NULL = none)
                "history_since": first_day.isoformat() if first_day else None,
                "window_missing": [{"since": m.since.isoformat(), "until": m.until.isoformat()}
                                   for m in missing],
                "window_missing_days": sum(m.days for m in missing),
                "days_loaded_now": loaded_now,
                "breakdowns_missing": sorted(set(BREAKDOWNS) - set(breakdowns)),
                "live_source": live is not None,
                # lifetime aggregate + daily history of EVERY coded ad, backfilled once (ads_lifetime_loads)
                "lifetime": self._lifetime_coverage(org_id, ad_ids),
            },
        }

    def _loads(self, org_id: UUID) -> list[dict[str, Any]]:
        return self._paged(
            lambda: (
                self._sw.table("ads_history_loads")
                .select("id,date_since,date_until,object_ids,source")
                .eq("org_id", str(org_id))
                .eq("level", "ad")
            ),
            label="ads_history_loads",
        )

    def _lifetime_coverage(self, org_id: UUID, ad_ids: list[str]) -> dict[str, Any]:
        """``complete`` when the lifetime backfill ledger covers every ad of the property (an ad Meta
        had no row for counts: that is a recorded fact), ``partial`` / ``not_loaded`` otherwise -- the
        report is then a floor and says so."""
        loaded: set[str] = set()
        for r in self._paged(
            lambda: self._sw.table("ads_lifetime_loads").select("id,object_ids").eq("org_id", str(org_id)),
            label="ads_lifetime_loads",
        ):
            loaded.update(r.get("object_ids") or [])
        missing = [a for a in ad_ids if a not in loaded]
        status = "complete" if not missing else "not_loaded" if len(missing) == len(ad_ids) else "partial"
        return {"status": status, "ads_total": len(ad_ids), "ads_missing": len(missing)}

    def _ensure_window(self, org_id: UUID, ad_ids: list[str], window: DayRange,
                       live: PropertyLiveSource | None) -> int:
        """Pull the window days the ledger does not show as loaded for ``ad_ids``, newest
        first, at most ``REPORT_LOAD_MAX_DAYS`` days per request. Returns the days pulled."""
        missing = missing_ranges(window, covered_ranges(self._loads(org_id), ad_ids))
        if not missing:
            return 0
        if live is None:
            logger.info(
                "ads report: %d window day(s) not loaded for org=%s and no live source - "
                "served as missing (coverage)", sum(m.days for m in missing), org_id,
            )
            return 0
        budget = REPORT_LOAD_MAX_DAYS
        pulled = 0
        for gap in reversed(missing):
            if budget <= 0:
                break
            span = DayRange(max(gap.since, gap.until - timedelta(days=budget - 1)), gap.until)
            live.load_daily(ad_ids, span)
            pulled += span.days
            budget -= span.days
        logger.info("ads report: pulled %d window day(s) on demand for org=%s", pulled, org_id)
        return pulled

    def _fresh_lifetime(
        self,
        org_id: UUID,
        ad_ids: list[str],
        daily: list[dict[str, Any]],
        live: PropertyLiveSource | None,
    ) -> list[dict[str, Any]]:
        """Lifetime rows of the property's ads, refreshed first when an ad that
        delivered has none or the oldest one is past ``LIFETIME_TTL``. Without
        any daily row yet (before the first sync) every ad is a target."""
        lifetime = self._lifetime(org_id, ad_ids)
        delivered = sorted({r["object_id"] for r in daily if (r.get("spend_cents") or 0) > 0})
        targets = delivered or ad_ids
        have = {r["object_id"]: _parse_ts(r.get("captured_at")) for r in lifetime}
        cutoff = self._now() - LIFETIME_TTL
        stale = [t for t in targets if have.get(t) is None or have[t] < cutoff]
        if not stale:
            return lifetime
        if live is None:
            logger.info(
                "ads report: %d lifetime row(s) missing/stale for org=%s and no live "
                "source - serving the stored ones", len(stale), org_id,
            )
            return lifetime
        written = live.refresh_lifetime(targets)
        logger.info("ads report: refreshed %d lifetime row(s) for org=%s", written, org_id)
        return self._lifetime(org_id, ad_ids)

    def _breakdown_rows(self, org_id: UUID, code: str, window: DayRange) -> list[dict[str, Any]]:
        return self._paged(
            lambda: (
                self._sw.table("ads_breakdown_windows")
                .select("id,dims,object_ids,rows,captured_at")
                .eq("org_id", str(org_id))
                .eq("scope_key", code)
                .eq("date_since", window.since.isoformat())
                .eq("date_until", window.until.isoformat())
            ),
            label="ads_breakdown_windows",
        )

    def _fresh_breakdowns(self, org_id: UUID, code: str, ad_ids: list[str], window: DayRange,
                          live: PropertyLiveSource | None) -> dict[str, list[dict[str, Any]]]:
        """``{dims: Graph rows}`` of every cached breakdown of the window; each missing one,
        one older than ``BREAKDOWN_TTL`` or one pulled for a different ad set is pulled
        first when ``live`` is given. A dimension still absent is left out (reported in
        ``coverage.breakdowns_missing``), never an empty bucket list posing as data."""
        cached = {r["dims"]: r for r in self._breakdown_rows(org_id, code, window)}
        cutoff = self._now() - BREAKDOWN_TTL
        stale = [
            dims for dims in BREAKDOWNS
            if dims not in cached
            or sorted(cached[dims].get("object_ids") or []) != ad_ids
            or (_parse_ts(cached[dims].get("captured_at")) or cutoff) <= cutoff
        ]
        if stale and live is not None:
            for dims in stale:
                live.load_breakdowns(code, ad_ids, dims, window)
            cached = {r["dims"]: r for r in self._breakdown_rows(org_id, code, window)}
        elif stale:
            logger.info(
                "ads report: %d breakdown(s) missing/stale for org=%s %s and no live source - "
                "serving the stored ones", len(stale), org_id, code,
            )
        return {dims: list(cached[dims].get("rows") or []) for dims in BREAKDOWNS if dims in cached}

    def _activity_rows(self, org_id: UUID, since: date, until: date) -> list[dict[str, Any]]:
        """The org's change-log rows with ``occurred_at`` inside ``[since, until]`` (UTC days)."""
        lo = datetime.combine(since, time.min, tzinfo=timezone.utc).isoformat()
        hi = datetime.combine(until + timedelta(days=1), time.min, tzinfo=timezone.utc).isoformat()
        return self._paged(
            lambda: (
                self._sw.table("ads_activity_events")
                .select("id,event_key,object_id,object_level,event_type,occurred_at,"
                        "actor_name,actor_id,old_value,new_value,raw")
                .eq("org_id", str(org_id))
                .gte("occurred_at", lo)
                .lt("occurred_at", hi)
            ),
            label="ads_activity_events",
        )

    @staticmethod
    def _activity_dicts(rows: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
        """``asdict(AdActivity)`` of stored rows, oldest first (the shape the live MCP tool returns)."""
        events = [
            AdActivity(
                id=r["event_key"],
                object_id=r.get("object_id"),
                object_level=r.get("object_level"),
                event_type=r.get("event_type"),
                occurred_at=_parse_ts(r.get("occurred_at")),
                actor_name=r.get("actor_name"),
                actor_id=r.get("actor_id"),
                old_value=r.get("old_value"),
                new_value=r.get("new_value"),
                raw=dict(r.get("raw") or {}),
            )
            for r in rows
        ]
        events.sort(key=lambda e: (e.occurred_at or datetime.min.replace(tzinfo=timezone.utc), e.id))
        return [asdict(e) for e in events]

    def _activity(self, org_id: UUID, code: str, object_ids: set[str], since: date,
                  until: date) -> list[dict[str, Any]]:
        rows = [
            r for r in self._activity_rows(org_id, since, until)
            if str(r.get("object_id")) in object_ids
            or parse_property_code(str((r.get("raw") or {}).get("object_name") or "")) == code
        ]
        return self._activity_dicts(rows)

    @staticmethod
    def _adset(obj: dict[str, Any]) -> AdSet:
        """``ads_objects.raw`` of an ad-set row IS ``asdict(AdSet)`` (written by
        ``AdsSyncService._adset_row``); unknown keys are dropped, and the typed
        columns back-fill a row whose ``raw`` is empty."""
        names = {f.name for f in fields(AdSet)}
        raw = {k: v for k, v in (obj.get("raw") or {}).items() if k in names}
        if not raw.get("id"):
            raw = {
                "id": obj["object_id"],
                "name": obj.get("name"),
                "status": obj.get("status"),
                "effective_status": obj.get("effective_status"),
                "campaign_id": obj.get("parent_id"),
                "daily_budget": obj.get("daily_budget_cents"),
                "optimization_goal": obj.get("optimization_goal"),
            }
        return AdSet(**raw)


__all__ = ["BREAKDOWNS", "BREAKDOWN_TTL", "LIFETIME_TTL", "PropertyLiveSource", "PropertyReportService",
           "REPORT_LOAD_MAX_DAYS"]
