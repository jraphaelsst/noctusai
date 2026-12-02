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
- activity: ``ads_activity_events`` of the property's ads and ad sets inside the
  window.

``activity`` / ``adsets`` are ``dataclasses.asdict`` of the seed ``AdActivity`` /
``AdSet``, so the MCP tool's live path (which builds the same dataclasses from the
adapter) matches by construction.

DI seam: ``PropertyReportService(admin_supabase=..., now=...)`` (Class-B,
``KB § PATTERNS/backend/di-test-seam.md``).
"""
from __future__ import annotations

import logging
from collections import defaultdict
from dataclasses import asdict, fields
from datetime import date, datetime, time, timedelta, timezone
from typing import Any, Callable, Iterable
from uuid import UUID

from noctusai_lib.integrations.meta import AdActivity, AdSet
from noctusai_lib.integrations.meta.ads_kpis import build_property_report, parse_property_code
from noctusai_lib.integrations.meta.mappers import parse_graph_datetime
from noctusai_lib.integrations.persistence import iter_paged_rows

logger = logging.getLogger(__name__)

_SCHEMA = "social_wiring"
#: Object ids per ``IN()`` filter (PostgREST URL length).
_IN_BATCH = 100
#: A lifetime aggregate older than this is refreshed before the report is built.
LIFETIME_TTL = timedelta(hours=6)

#: ``refresh(ad_ids) -> rows written``; ``None`` = no live source for this org.
LifetimeRefresh = Callable[[list[str]], int]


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
        refresh: LifetimeRefresh | None,
    ) -> dict[str, Any] | None:
        """The report payload, or ``None`` when no stored ad carries ``code``."""
        code = code.upper()
        objects = self._objects(org_id)
        ads = [o for o in objects if o.get("level") == "ad"
               and parse_property_code(o.get("name")) == code]
        if not ads:
            return None
        ad_ids = sorted(a["object_id"] for a in ads)
        adset_ids = sorted({a["parent_id"] for a in ads if a.get("parent_id")})

        daily = self._daily(org_id, ad_ids, since=since, until=until)
        lifetime = self._fresh_lifetime(org_id, ad_ids, daily, refresh)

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
            window_since=since.isoformat(),
            window_until=until.isoformat(),
            adset_siblings={sid: by_parent.get(sid, []) for sid in adset_ids},
            campaign_objectives=campaign_objectives,
        ).to_dict()

        captured = [c for c in (_parse_ts(r.get("captured_at")) for r in lifetime) if c]
        return {
            "report": report,
            "activity": self._activity(org_id, ad_ids + adset_ids, since, until),
            "adsets": [
                asdict(self._adset(o)) for o in objects
                if o.get("level") == "adset" and o["object_id"] in adset_ids
            ],
            # The OLDEST lifetime capture the report used: the honest freshness.
            "captured_at": min(captured).isoformat() if captured else None,
        }

    def _fresh_lifetime(
        self,
        org_id: UUID,
        ad_ids: list[str],
        daily: list[dict[str, Any]],
        refresh: LifetimeRefresh | None,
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
        if refresh is None:
            logger.info(
                "ads report: %d lifetime row(s) missing/stale for org=%s and no live "
                "source - serving the stored ones", len(stale), org_id,
            )
            return lifetime
        written = refresh(targets)
        logger.info("ads report: refreshed %d lifetime row(s) for org=%s", written, org_id)
        return self._lifetime(org_id, ad_ids)

    def _activity(self, org_id: UUID, object_ids: list[str], since: date,
                  until: date) -> list[dict[str, Any]]:
        lo = datetime.combine(since, time.min, tzinfo=timezone.utc).isoformat()
        hi = datetime.combine(until + timedelta(days=1), time.min, tzinfo=timezone.utc).isoformat()
        rows = self._rows_for(
            "ads_activity_events", org_id, object_ids,
            select="id,event_key,object_id,object_level,event_type,occurred_at,"
                   "actor_name,actor_id,old_value,new_value,raw",
            refine=lambda q: q.gte("occurred_at", lo).lt("occurred_at", hi),
        )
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


__all__ = ["LIFETIME_TTL", "LifetimeRefresh", "PropertyReportService"]
