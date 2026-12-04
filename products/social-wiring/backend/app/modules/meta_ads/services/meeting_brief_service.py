"""The weekly One x Senseys meeting brief -- read side (roadmap meta-ads-intelligence, F1-C2).

One row per PROPERTY IN A GROUP (a property in an ad set -- the unit the meeting talks about: "10341 in the Sao Joao set"),
built from STORED data only (``ads_insight_snapshots`` daily rows, ``ads_period_reach``, ``ads_objects``, ``ads_object_observations``,
the campanha roster): never a Graph call, so the meeting sees what the sync already holds and ``coverage`` says which days that is.

KPI arithmetic belongs to the seed engine (``ads_kpis.window_funnel`` / ``video_kpis`` / ``ratio``): leads, link CTR, CPL and the
hook rate come from it, over the same Graph rows the property and account reports read. This service only (a) decides WHICH rows
belong to a cell (property key x ad set), (b) sums integer spend cents, and (c) applies the versioned alert thresholds
(``meeting_config``). Every alert carries the numbers that fired it.

Frequency: the rotation alert reads ``frequency_period`` -- impressions / the UNIQUE reach of the exact Friday -> Thursday window
(``ads_period_reach``, Ads Manager's number) -- NEVER the daily average (typically 1.0-1.3, it would never reach 1.8). Reach is not
additive across ads, so a property with several delivering ads reports its WORST ad's number (``basis = worst_ad``, the per-ad
values are listed); a week with no stored reach row says ``null`` + the reason.

Grouping key: the product's roster first, the ad-name code as a flagged fallback (``meeting_keys``).
"""
from __future__ import annotations

import logging
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import Any, Callable
from uuid import UUID

from noctusai_lib.integrations.meta.ads_kpis import as_rows, pct, ratio, video_kpis, window_funnel

from app.modules.meta_ads.services.history_coverage import (
    DayRange,
    coverage_status,
    covered_ranges,
    history_since,
    missing_ranges,
)
from app.modules.meta_ads.services.meeting_config import MeetingConfig, MeetingConfigStore
from app.modules.meta_ads.services.meeting_keys import AD_NAME, AdKey, resolve_ad_keys
from app.modules.meta_ads.services.property_report_service import PropertyReportService

logger = logging.getLogger(__name__)

BRIEF_SCHEMA = "noctus.meta-ads-meeting-brief/v1"
_SNAPSHOTS = "ads_meeting_snapshots"

#: flat metric name -> where it lives in a property row (the trigger / grade metrics of ``meeting_vocab.METRICS``).
METRIC_NAMES = ("cpl_cents", "leads", "frequency_period", "link_ctr_pct", "hook_rate_pct", "group_spend_share_pct")


class WeekError(ValueError):
    """The requested week is not a meeting week (wrong weekday, or in the future).

    ``public`` is the author-written message (a date and a weekday number only), safe to return to the caller."""

    def __init__(self, public: str) -> None:
        super().__init__(public)
        self.public = public


def week_end_of(start: date) -> date:
    return start + timedelta(days=6)


def latest_closed_week_start(today: date, weekday: int) -> date:
    """Start of the most recent week (``weekday`` .. +6) that ENDED before ``today``."""
    candidate = today - timedelta(days=(today.weekday() - weekday) % 7)  # the week containing today starts here
    return candidate - timedelta(days=7)


def _d(value: Any) -> date | None:
    return None if not value else date.fromisoformat(str(value)[:10])


def _round(value: float | None, nd: int = 2) -> float | None:
    return None if value is None else round(float(value), nd)


def _cents(major: float | None) -> int | None:
    return None if major is None else int(round(float(major) * 100))


class MeetingBriefService(PropertyReportService):
    def __init__(self, *, admin_supabase: Any, now: Callable[[], datetime] | None = None,
                 config_store: MeetingConfigStore | None = None) -> None:
        super().__init__(admin_supabase=admin_supabase, now=now)
        self._config_store = config_store or MeetingConfigStore(self._sw)

    # ─── inputs ──────────────────────────────────────────────────────────

    def config_for(self, org_id: UUID) -> tuple[MeetingConfig, int]:
        return self._config_store.latest(org_id)

    def _timezone(self, org_id: UUID) -> tuple[str | None, str]:
        rows = self._sw.table("ads_accounts").select("timezone_name").eq("org_id", str(org_id)).execute().data
        names = sorted({r["timezone_name"] for r in rows if r.get("timezone_name")})
        return (names[0], "ads_accounts") if names else (None, "unknown")

    def _period_reach(self, org_id: UUID, start: date, end: date) -> dict[str, dict[str, Any]]:
        """``{ad id: ads_period_reach row}`` of the window starting ``start``: the row for the exact week, or -- while the week is
        still running -- the newest partial row (``date_stop`` before ``end``; ``partial`` says so, never passed off as the week)."""
        rows = self._paged(
            lambda: (self._sw.table("ads_period_reach").select("id,object_id,reach,impressions,frequency,period_kind,date_stop")
                     .eq("org_id", str(org_id)).eq("level", "ad").eq("date_start", start.isoformat())
                     .lte("date_stop", end.isoformat())),
            label="ads_period_reach",
        )
        out: dict[str, dict[str, Any]] = {}
        for r in rows:
            if str(r["date_stop"])[:10] > str(out.get(r["object_id"], {}).get("date_stop", ""))[:10]:
                out[r["object_id"]] = {**r, "partial": str(r["date_stop"])[:10] != end.isoformat()}
        return out

    def _first_observed_in_group(self, org_id: UUID, ad_ids: list[str]) -> dict[tuple[str, str], date]:
        """``{(ad id, ad set id): first day the structure history saw the ad under that ad set}``."""
        out: dict[tuple[str, str], date] = {}
        for r in self._rows_for("ads_object_observations", org_id, ad_ids, select="id,object_id,parent_id,observed_at",
                                refine=lambda q: q.eq("level", "ad")):
            day, parent = _d(r.get("observed_at")), r.get("parent_id")
            if day and parent and day < out.get((r["object_id"], parent), date.max):
                out[(r["object_id"], parent)] = day
        return out

    def previous_snapshot(self, org_id: UUID, week_start: date) -> dict[str, Any] | None:
        rows = (
            self._sw.table(_SNAPSHOTS).select("week_start,captured_at,brief").eq("org_id", str(org_id))
            .lt("week_start", week_start.isoformat()).order("week_start", desc=True).range(0, 0).execute().data
        )
        return rows[0] if rows else None

    # ─── the brief ───────────────────────────────────────────────────────

    def build(self, *, org_id: UUID, week_start: date) -> dict[str, Any]:
        """The metrics half of the brief (the part a meeting snapshot freezes); decisions are added by ``MeetingService``."""
        cfg, cfg_version = self.config_for(org_id)
        if week_start.weekday() != cfg.week_start_weekday:
            raise WeekError(f"week_start {week_start.isoformat()} is not a meeting week start (weekday {cfg.week_start_weekday})")
        week_end = week_end_of(week_start)
        if week_start > self._now().date():
            raise WeekError(f"week_start {week_start.isoformat()} is in the future")
        tz, tz_source = self._timezone(org_id)

        objects = self._objects(org_id)
        by_id = {o["object_id"]: o for o in objects}
        ads = [o for o in objects if o.get("level") == "ad"]
        ad_ids = sorted(o["object_id"] for o in ads)
        keys = resolve_ad_keys(self._sw, org_id, objects)
        objectives = {o["object_id"]: o["objective"] for o in objects if o.get("level") == "campaign" and o.get("objective")}

        window = DayRange(week_start, week_end)
        covered = covered_ranges(self._loads(org_id), ad_ids)
        missing = missing_ranges(window, covered)
        first_stored = history_since(covered, until=week_end)

        daily = [r for r in self._daily(org_id, ad_ids, until=week_end) if r.get("raw")]
        reach = self._period_reach(org_id, week_start, week_end)
        first_obs = self._first_observed_in_group(org_id, ad_ids)

        def group_of(row: dict[str, Any]) -> tuple[str | None, str | None]:
            raw, ad = row["raw"], by_id.get(row["object_id"], {})
            adset = raw.get("adset_id") or ad.get("parent_id")
            campaign = raw.get("campaign_id") or (by_id.get(adset or "", {}) or {}).get("parent_id")
            return adset, campaign

        # cells: (key code, ad set id) -> its stored daily rows; groups: ad set id -> every row (any key)
        cells: dict[tuple[str, str | None], list[dict[str, Any]]] = defaultdict(list)
        groups: dict[str | None, list[dict[str, Any]]] = defaultdict(list)
        unattributed: dict[str, int] = defaultdict(int)
        for row in daily:
            adset, _campaign = group_of(row)
            groups[adset].append(row)
            key = keys.get(row["object_id"]) or AdKey(None, None)
            in_week = week_start.isoformat() <= str(row["date"])[:10] <= week_end.isoformat()
            if key.code is None:
                if in_week:
                    unattributed[row["object_id"]] += int(row.get("spend_cents") or 0)
                continue
            cells[(key.code, adset)].append(row)

        week_iso = (week_start.isoformat(), week_end.isoformat())

        def in_week(row: dict[str, Any]) -> bool:
            return week_iso[0] <= str(row["date"])[:10] <= week_iso[1]

        def spend_week(rows: list[dict[str, Any]]) -> int:
            return sum(int(r.get("spend_cents") or 0) for r in rows if in_week(r))

        properties: list[dict[str, Any]] = []
        other: list[dict[str, Any]] = []
        group_week_spend = {g: spend_week(rows) for g, rows in groups.items()}
        props_in_group: dict[str | None, set[str]] = defaultdict(set)
        for (code, adset), rows in cells.items():
            if spend_week(rows) > 0:
                props_in_group[adset].add(code)

        for (code, adset), rows in sorted(cells.items(), key=lambda kv: (kv[0][0], str(kv[0][1]))):
            week_rows = [r for r in rows if in_week(r)]
            w_spend = spend_week(rows)
            if w_spend <= 0:
                continue
            campaign_id = group_of(week_rows[0])[1]
            objective = objectives.get(campaign_id or "")
            group = {
                "campaign_id": campaign_id, "campaign_name": (by_id.get(campaign_id or "") or {}).get("name"),
                "adset_id": adset, "adset_name": (by_id.get(adset or "") or {}).get("name"),
                "properties_in_group": len(props_in_group[adset]),
            }
            if objective != cfg.leads_objective:
                other.append({"property_code": code, "group": group, "objective": objective, "spend_cents": w_spend})
                continue
            properties.append(self._row(
                cfg=cfg, code=code, rows=rows, week_rows=week_rows, week_start=week_start, week_end=week_end, group=group,
                group_spend=group_week_spend.get(adset, 0), objectives=objectives, reach=reach, first_obs=first_obs,
                keys=keys, adset=adset,
            ))
        properties.sort(key=lambda p: (-p["week"]["spend_cents"], p["property_code"]))

        previous = self.previous_snapshot(org_id, week_start)
        prev_index = {}
        if previous:
            prev_index = {(p["property_code"], p["group"]["adset_id"]): p.get("metrics") or {}
                          for p in (previous["brief"] or {}).get("properties", [])}
            for p in properties:
                p["previous"] = prev_index.get((p["property_code"], p["group"]["adset_id"]))
        else:
            for p in properties:
                p["previous"] = None

        attributed = sum(p["week"]["spend_cents"] for p in properties) + sum(o["spend_cents"] for o in other)
        un_total = sum(unattributed.values())
        leads_total = sum(p["week"]["leads"] for p in properties)
        leads_spend = sum(p["week"]["spend_cents"] for p in properties)
        return {
            "schema": BRIEF_SCHEMA,
            "week": {"start": week_start.isoformat(), "end": week_end.isoformat(), "days": 7, "timezone": tz,
                     "timezone_source": tz_source},
            "config": {"version": cfg_version, "fingerprint": cfg.fingerprint(), "thresholds": cfg.to_dict()},
            "source": {"kind": "stored", "live_graph": False, "generated_at": self._now().isoformat()},
            "coverage": {
                "status": coverage_status(window, covered),
                "history_since": first_stored.isoformat() if first_stored else None,
                "window_missing": [{"since": m.since.isoformat(), "until": m.until.isoformat()} for m in missing],
                "window_missing_days": sum(m.days for m in missing),
                "period_reach_rows": len(reach),
            },
            "totals": {
                "spend_cents": attributed + un_total, "attributed_spend_cents": attributed, "unattributed_spend_cents": un_total,
                "leads": leads_total, "leads_spend_cents": leads_spend,
                "cpl_cents": _cents(ratio(leads_spend / 100.0, leads_total)),
            },
            "properties": properties,
            "other_objectives": other,
            "unattributed": {
                "spend_cents": un_total,
                "ads": [{"ad_id": a, "ad_name": (by_id.get(a) or {}).get("name"), "spend_cents": c}
                        for a, c in sorted(unattributed.items(), key=lambda kv: -kv[1]) if c > 0],
            },
            "previous_week_start": previous["week_start"] if previous else None,
            "alerts_summary": _summary(properties),
        }

    def _row(self, *, cfg: MeetingConfig, code: str, rows: list[dict[str, Any]], week_rows: list[dict[str, Any]],
             week_start: date, week_end: date, group: dict[str, Any], group_spend: int, objectives: dict[str, str],
             reach: dict[str, dict[str, Any]], first_obs: dict[tuple[str, str], date], keys: dict[str, AdKey],
             adset: str | None) -> dict[str, Any]:
        delivering = sorted({r["object_id"] for r in week_rows if int(r.get("spend_cents") or 0) > 0})
        w_spend = sum(int(r.get("spend_cents") or 0) for r in week_rows)
        raws = [r["raw"] for r in week_rows]
        funnel = _leads_funnel(raws, week_start, week_end, objectives, cfg)

        delivered = [r for r in rows if int(r.get("spend_cents") or 0) > 0]
        first_delivery = min((_d(r["date"]) for r in delivered), default=None)
        seen = [d for (ad, g), d in first_obs.items() if g == adset and ad in {r["object_id"] for r in rows}]
        first_day = min([d for d in [first_delivery, *seen] if d], default=None)
        days_in_group = ((week_end - first_day).days + 1) if first_day else None
        life_rows = [r["raw"] for r in rows if first_day and _d(r["date"]) and _d(r["date"]) >= first_day]
        life = _leads_funnel(life_rows, first_day, week_end, objectives, cfg) if first_day else None
        life_spend = sum(int(r.get("spend_cents") or 0) for r in rows if first_day and _d(r["date"]) and first_day <= _d(r["date"]) <= week_end)

        leads = int(round(funnel["leads"]))
        cpl = _cents(funnel["cpl"])
        hook = _hook_rate(raws)
        freq = _period_frequency(delivering, reach)
        share = _round(pct(w_spend, group_spend)) if group_spend else None
        week = {"spend_cents": w_spend, "leads": leads, "cpl_cents": cpl, "link_ctr_pct": _round(funnel["link_ctr_pct"]),
                "hook_rate_pct": _round(hook["value"]), "days_with_data": len({str(r["date"])[:10] for r in week_rows
                                                                              if int(r.get("spend_cents") or 0) > 0})}
        key_sources = {keys[a].source for a in delivering if a in keys}
        flags = []
        if AD_NAME in key_sources:
            flags.append("key_from_ad_name")
        if any(keys[a].ambiguous for a in delivering if a in keys):
            flags.append("roster_ambiguous")
        row = {
            "property_code": code,
            "key_source": "ad_name" if key_sources == {AD_NAME} else "roster" if AD_NAME not in key_sources else "mixed",
            "key_flags": flags,
            "group": group,
            "first_day_in_group": first_day.isoformat() if first_day else None,
            "days_in_group": days_in_group,
            "group_spend_cents": group_spend,
            "group_spend_share_pct": share,
            "week": week,
            "life_in_group": None if life is None else {
                "spend_cents": life_spend, "leads": int(round(life["leads"])), "cpl_cents": _cents(life["cpl"]), "days": days_in_group,
            },
            "frequency_period": freq["value"],
            "frequency": freq,
            "hook": {"reason": hook["reason"]},
            "delivering_ads": delivering,
        }
        row["metrics"] = {
            "cpl_cents": cpl, "leads": leads, "frequency_period": freq["value"], "link_ctr_pct": week["link_ctr_pct"],
            "hook_rate_pct": week["hook_rate_pct"], "group_spend_share_pct": share,
        }
        row["guard"], row["alerts"] = _alerts(cfg, code, row)
        return row


# ─── pure helpers (no I/O) ─────────────────────────────────────────────────


def _leads_funnel(raws: list[dict[str, Any]], since: date | None, until: date, objectives: dict[str, str],
                  cfg: MeetingConfig) -> dict[str, Any]:
    """The engine's funnel of the leads objective over ``[since, until]``: ``{leads, cpl (major units), link_ctr_pct}``."""
    empty = {"leads": 0.0, "cpl": None, "link_ctr_pct": None}
    if not raws or since is None:
        return empty
    for f in window_funnel(raws, since.isoformat(), until.isoformat(), campaign_objectives=objectives):
        if f.objective == cfg.leads_objective:
            return {"leads": f.form_leads, "cpl": f.cpl, "link_ctr_pct": f.link_ctr_pct}
    return empty


def _hook_rate(raws: list[dict[str, Any]]) -> dict[str, Any]:
    """3-second views / impressions over the VIDEO rows only (a carousel's impressions would dilute it)."""
    views = impressions = 0.0
    for r in as_rows(raws):
        v = video_kpis(r)
        if v is None or v.views_3s is None:
            continue
        views += v.views_3s
        impressions += r.impressions or 0.0
    if impressions <= 0:
        return {"value": None, "reason": "no_video_rows"}
    return {"value": pct(views, impressions), "reason": None}


def _period_frequency(delivering: list[str], reach: dict[str, dict[str, Any]]) -> dict[str, Any]:
    per_ad = []
    for ad in delivering:
        r = reach.get(ad)
        if r is None:
            continue
        f = r.get("frequency")
        f = float(f) if f is not None else ratio(float(r.get("impressions") or 0), float(r.get("reach") or 0))
        if f is not None:
            per_ad.append({"ad_id": ad, "frequency_period": _round(f, 4)})
    missing = [a for a in delivering if a not in reach]
    if not per_ad:
        return {"value": None, "basis": None, "partial_window": False,
                "reason": "period_reach_not_loaded" if delivering else "no_delivery",
                "ads": [], "ads_missing_reach": missing}
    worst = max(a["frequency_period"] for a in per_ad)
    partial = any(reach[a["ad_id"]].get("partial") for a in per_ad)
    return {"value": _round(worst), "basis": "ad" if len(delivering) == 1 else "worst_ad", "reason": None,
            "partial_window": partial, "ads": per_ad, "ads_missing_reach": missing}


def _alerts(cfg: MeetingConfig, code: str, row: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    week, freq, days = row["week"], row["frequency"], row["days_in_group"]
    too_little = week["spend_cents"] < cfg.min_spend_cents
    too_young = cfg.min_days_in_group > 0 and days is not None and days < cfg.min_days_in_group
    guard = {"no_chance_yet": too_little or too_young, "min_spend_cents": cfg.min_spend_cents, "spend_cents": week["spend_cents"],
             "min_days_in_group": cfg.min_days_in_group, "days_in_group": days}
    alerts: list[dict[str, Any]] = []
    if guard["no_chance_yet"]:
        alerts.append({"code": "no_chance_yet", "severity": "info", "numbers": {
            "spend_cents": week["spend_cents"], "min_spend_cents": cfg.min_spend_cents, "days_in_group": days,
            "min_days_in_group": cfg.min_days_in_group},
            "message": "Ainda sem oportunidade de julgar: gasto/dias abaixo do mínimo."})
    else:
        f = freq["value"]
        if f is not None and f >= cfg.frequency_warn:
            alerts.append({"code": "rotation_frequency", "severity": "red" if f >= cfg.frequency_red else "warn", "numbers": {
                "frequency_period": f, "warn": cfg.frequency_warn, "red": cfg.frequency_red, "basis": freq["basis"]},
                "message": "Frequência do período alta: rodízio de criativo."})
        target = cfg.cpl_target_for(code)
        cpl = week["cpl_cents"]
        if target is not None and cpl is not None and cpl > target:
            alerts.append({"code": "cpl_above_band", "severity": "warn", "numbers": {
                "cpl_cents": cpl, "target_cents": target, "leads": week["leads"]}, "message": "CPL acima do limite do imóvel."})
        hook = week["hook_rate_pct"]
        if hook is not None and hook < cfg.hook_rate_min_pct:
            alerts.append({"code": "hook_low", "severity": "warn", "numbers": {
                "hook_rate_pct": hook, "min_pct": cfg.hook_rate_min_pct}, "message": "Hook rate baixo: o vídeo não prende nos 3 s."})
    if days is not None and days >= cfg.days_in_group_warn:
        alerts.append({"code": "days_in_group", "severity": "warn", "numbers": {
            "days_in_group": days, "warn_days": cfg.days_in_group_warn}, "message": "Imóvel há muito tempo no mesmo grupo."})
    share = row["group_spend_share_pct"]
    if share is not None and row["group"]["properties_in_group"] >= 2 and share >= cfg.spend_share_group_pct:
        alerts.append({"code": "spend_concentration", "severity": "warn", "numbers": {
            "group_spend_share_pct": share, "limit_pct": cfg.spend_share_group_pct,
            "properties_in_group": row["group"]["properties_in_group"]}, "message": "Imóvel concentra a verba do grupo."})
    return guard, alerts


def _summary(properties: list[dict[str, Any]]) -> dict[str, Any]:
    counts: dict[str, int] = defaultdict(int)
    for p in properties:
        for a in p["alerts"]:
            counts[a["code"]] += 1
    return {"by_code": dict(sorted(counts.items())), "properties_with_alert": sum(1 for p in properties if any(
        a["severity"] in ("warn", "red") for a in p["alerts"]))}


__all__ = ["BRIEF_SCHEMA", "METRIC_NAMES", "MeetingBriefService", "WeekError", "latest_closed_week_start", "week_end_of"]
