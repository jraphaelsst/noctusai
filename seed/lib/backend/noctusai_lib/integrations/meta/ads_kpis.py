"""Meta ad-analytics engine — pure KPI computations over insights rows (no I/O).

ONE implementation for every consumer: social-wiring's campaigns API (S2b) and
the noctus MCP "property report" tool (S3) both call this module, so the app
and the agent read identical numbers. Ported from the validated dev-phase
`meta-ads-snapshots/kpi_pack.py` (retired 2026-11-28; in git history); definitions
in `.claude/skills/noc-meta-ads-report/kpis.md`, field traps in
`KB § PRODUCTS/social-wiring/META-ADS-MANAGER-MAP.md` §5.

Input rows are `AdAnalyticsRow` (from `MetaAdapter.ad_account_insights`) OR
plain Graph-shaped dicts (one `act_{id}/insights` row, e.g. stored JSON) —
dicts go through the same mapper (`ad_analytics_row_from_body`), so there is
one parse.

Definitions (never blend objectives; every rate is `None` when its
denominator is 0 or its numerator is absent):

- form leads = `actions[onsite_conversion.lead_grouped]` (own attribution
  setting; Graph omits zero actions, so absent = 0). Never `lead` (2x).
- qualified = `results` whose indicator starts with `conversion_leads`
  (CRM events sent back to Meta; only ad sets optimised for it report it, so
  `None` = not measured, not 0). Objective cost/qualified divides the WHOLE
  objective spend (a lower bound on quality — kpi_pack's rule).
- link CTR = inline_link_clicks / impressions; click->lead = leads / link
  clicks; CPL = spend / leads; CPM = 1000 x spend / impressions; frequency =
  impressions / reach (recomputed, never averaged; reach is not additive).
- NEVER sum or average reach, frequency or retention across days or across ads:
  a person seen on two days / by two ads is counted twice. Every frequency the
  report shows carries its kind in its NAME (never two kinds under one name):
  `frequency` on an ad = impressions / the unique reach of the row's query
  range (lifetime in the report); `frequency_period` = impressions / UNIQUE
  reach of the report window (Ads Manager's number, the one the rotation rule
  reads; only when a period-reach row was supplied, `MetaOAuthAdapter.
  ad_period_reach`); `frequency_daily_avg` = sum(impr) / sum(DAILY reach), an
  average daily frequency, comparable between periods and never the window's
  unique frequency (typically 1.0-1.3 in lead ads, so it never reaches 1.8).
- hook = 3 s views (`actions[video_view]`) / impressions; hold = ThruPlay /
  3 s views; 6s/3s = 6 s views / 3 s views.
- curve = `video_play_curve_actions` (22 ints, % of plays reaching a bucket):
  idx 0-14 = second 0-14; 15-17 = 15-20 / 20-25 / 25-30 s; 18-20 = 30-40 /
  40-50 / 50-60 s; 21 = >60 s. Headline points: 1, 3, 5, 10, 14 s.
- fatigue = the ad's own daily series, recent `recent_days` vs its first
  `baseline_days` of delivery: frequency up, link CTR down, CPM up, CPL up,
  each past `threshold_pct`. The signal compares the average DAILY frequency
  (`Period.frequency_daily_avg`, the same value as the deprecated alias
  `Period.frequency`); `Period.frequency_period` is the unique-reach one,
  filled only from supplied `period_reach` rows for exactly that period.
- grouping key: the engine has NO client convention. Every property / pool /
  account grouping takes an injected `key_of(AdRef) -> key | None` (build one
  from a name regex with `key_extractor_from_regex`, or from a resolved
  `ad_id -> key` map). Without one, ads simply have no key (`property_code`
  null); the `property` scope and the account report REQUIRE one.

Percentages are 0-100 floats (`*_pct`); money is major units; nothing is
rounded (formatting is the consumer's job).

## The `to_dict()` contract — `noctus.meta-ads-kpis/v1.2`

`PropertyReport.to_dict()` (what S2b serves and S3 returns) — one shape for
every scope (`build_property_report` / `build_campaign_report` / `build_report`)::

    {
      "schema": "noctus.meta-ads-kpis/v1.2",
      "scope": {"kind": "property" | "campaign" | "all", "id": str | null},   # v1.1
      "property_code": "ONE10449" | null,
      "window": {"since": "YYYY-MM-DD", "until": "YYYY-MM-DD" | null} | null,
      "coverage": Coverage,                  # v1.1
      "attribution_windows": ["1d_click", "7d_click", "1d_view"],  # v1.1, seen on the rows
      "ads": [AdKpis],                       # lifetime rows, spend desc
      "objectives_lifetime": [ObjectiveFunnel],
      "objectives_window": [ObjectiveFunnel], # [] without a window
      "daily": [DayPoint],                   # all scope ads, date asc
      "breakdowns": {"<dims>": [BreakdownBucket]},  # e.g. "age,gender"
      "fatigue": [FatigueReport],
      "pools": {"<adset_id>": PoolStatus},   # property scope only
      "adsets": {"<adset_id>": AdSetSettings},       # v1.1, every in-scope ad set
      "by_property": [PropertySplit],        # v1.1
      "notes": [Note],                       # v1.1
      "frequency": {                         # v1.2
        "window": {"since", "until"} | null,
        "period": {"id", "level", "since", "until", "reach", "impressions",
                   "frequency"} | null         # UNIQUE reach of the whole scope over the window
      }                                        # null = no `level="account"` period_reach row supplied
    }

    AdKpis = {
      "ad_id", "ad_name", "property_code", "variant", "campaign_id",
      "adset_id", "objective", "date_start", "date_stop",   # = query range, see below
      "spend", "impressions", "reach", "frequency", "cpm",
      "clicks", "ctr_pct", "link_clicks", "link_ctr_pct",
      "cost_per_link_click", "outbound_clicks",
      "form_leads", "cpl", "click_to_lead_pct",
      "qualified", "cost_per_qualified",
      "result": {"indicator", "value", "cost"} | null,
      "rankings": {"quality", "engagement_rate", "conversion_rate"},
      "video": {
        "views_3s", "plays", "thruplay", "views_6s", "views_30s",
        "hook_rate_pct", "hold_rate_pct", "six_to_three_pct",
        "avg_watch_s", "cost_per_thruplay",
        "quartiles": {"p25", "p50", "p75", "p95", "p100"},
        "curve_points": {"1": int, "3", "5", "10", "14"} | null,
        "curve": [22 ints] | null
      } | null,                              # null = no video data at all
      # v1.1:
      "label",                               # unique in the report (name + id suffix on collisions)
      "query_since", "query_until",          # = date_start/date_stop: the PULL's range, not delivery
      "first_delivery", "last_delivery",     # from daily rows (null without them)
      "form_leads_by_window": {"1d_click": n, "7d_click": n, "1d_view": n},
      "attribution_setting",                 # the ad set's own, e.g. "1d_click" | null
      "effective_status",                    # from ad_statuses | null
      "unavailable": {field: reason_code},   # why a value is null (UNAVAILABLE_REASONS)
      # v1.2 (the three frequencies, never one under another's name):
      "frequency_period",                    # impr / UNIQUE reach of the report window | null
      "reach_period",                        # that unique reach | null
      "frequency_daily_avg"                  # sum(impr) / sum(daily reach) of the window | null
    }

    ObjectiveFunnel = {
      "objective", "ads", "spend", "impressions", "cpm", "link_clicks",
      "link_ctr_pct", "form_leads", "cpl", "click_to_lead_pct",
      "qualified", "cost_per_qualified", "qualified_share_pct",
      "other_results",
      "form_leads_by_window", "coverage_status"            # v1.1
    }
    Coverage = {"window_since", "window_until", "window_days", "days_with_rows",
                "first_row_date", "last_row_date", "history_since",
                "covered_since", "status": "complete"|"partial"|"not_loaded", "note"}
    DayPoint = {"date", "spend", "impressions", "link_clicks", "form_leads", "cpm",
                "has_rows"}                  # v1.1: False = covered day, real zero
    BreakdownBucket = {
      "bucket", "dims": {dim: value}, "spend", "share_pct", "impressions",
      "link_clicks", "form_leads", "cpm"
    }
    FatigueReport = {
      "ad_id", "ad_name", "sufficient_history",
      "baseline": Period, "recent": Period,
      "change_pct": {"frequency", "link_ctr", "cpm", "cpl"},
      "signals": ["frequency_up" | "link_ctr_down" | "cpm_up" | "cpl_up"],
      "label", "reason", "first_delivery", "last_delivery"  # v1.1
    }
    Period = {"start", "end", "days_with_delivery", "spend", "impressions",
              "frequency", "link_ctr_pct", "cpm", "form_leads", "cpl",
              "frequency_daily_avg", "frequency_period"}
              # v1.1: start/end = first/last delivery day inside; null = empty
              # v1.2: `frequency` is a DEPRECATED alias of `frequency_daily_avg`;
              #       `frequency_period` = unique-reach frequency, null unless a
              #       period_reach row for exactly start..end was supplied
    PoolStatus = {"kind": "exclusive" | "shared" | "unknown", "ads",
                  "other_ads", "other_active"}
    AdSetSettings = {"adset_id", "settings_loaded", "name", "effective_status",
      "optimization_goal", "billing_event", "bid_strategy", "bid_amount_minor",
      "destination_type", "daily_budget_minor", "lifetime_budget_minor",
      "attribution": {"spec": [{"event_type", "window_days"}], "windows", "setting"} | null,
      "learning": {"status", "conversions", "last_significant_edit", "attribution_windows"} | null,
      "placements": {"automatic", "publisher_platforms", "positions", "device_platforms"} | null,
      "audience": {"age_min", "age_max", "genders", "advantage_audience", "geo": {kind: count}} | null,
      "campaign": {"id", "name", "objective", "daily_budget_minor",
                   "lifetime_budget_minor", "cbo", "bid_strategy"} | null}
    PropertySplit = {"property_code", "objective", "ads", "spend", "impressions",
                     "link_clicks", "link_ctr_pct", "form_leads", "cpl"}
    Note = {"code", "message", ...}   # codes: coverage_partial, coverage_not_loaded,
      # mixed_attribution, adset_settings_missing, duplicate_ad_names,
      # field_unavailable, single_bucket_breakdown, fatigue_insufficient_history

Every key is always present; a value that cannot be computed is `null`.
Adding a key is a minor change (v1 -> v1.1 -> v1.2); renaming/removing one bumps the
major. `diff_reports(previous, current)` compares two `to_dict()`s
(`noctus.meta-ads-kpis-diff/v1`, see its docstring).

## The account report — `noctus.meta-ads-account/v1`

`build_account_report(...)` is the weekly-brief view over EVERY ad of the account
(totals per objective, one row per property, uncoded-ad spend, daily series, campaign
status changes, deterministic flags); `diff_account_reports` is its run-over-run diff.
The contract is in the function's docstring; thresholds are the named constants above it.
"""

from __future__ import annotations

import re
import statistics
from collections import defaultdict
from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from typing import Any, Callable, Iterable, Mapping, NamedTuple, Sequence

from noctusai_lib.integrations.meta.mappers import (
    ad_analytics_row_from_body,
    ad_set_from_body,
    split_breakdowns,
)
from noctusai_lib.integrations.meta.types import (
    DEFAULT_ATTRIBUTION_WINDOWS,
    AdAnalyticsRow,
    AdSet,
)

SCHEMA = "noctus.meta-ads-kpis/v1.2"
DIFF_SCHEMA = "noctus.meta-ads-kpis-diff/v1"
COVERAGE_STATUSES = ("complete", "partial", "not_loaded")
# Why a per-ad value is `null` (AdKpis.unavailable). Live-verified on Graph
# v25 for ONE10449 on 2026-12-02 — see KB § INTEGRATIONS/meta.md.
UNAVAILABLE_REASONS: dict[str, str] = {
    "omitted_by_graph": (
        "Graph omits outbound_clicks when the ad had no click to an off-Meta "
        "destination (instant-form lead ads and profile-visit ads mostly have "
        "none) - or the field was not requested; read it as 0 only if you "
        "know the pull requested it"
    ),
    "not_returned_by_graph": (
        "Graph v25 returns no `results`/`cost_per_result` for lead-form ads "
        "(optimization QUALITY_LEAD / LEAD_GENERATION) even when requested; "
        "use form_leads / cpl"
    ),
    "not_measured": (
        "the ad set does not optimise for a conversion-leads (CRM) event, so "
        "Meta reports no qualified result - not zero"
    ),
}
LEAD_ACTION = "onsite_conversion.lead_grouped"
QUALIFIED_INDICATOR_PREFIX = "conversion_leads"
VIEW_3S_ACTION = "video_view"
CURVE_POINTS: tuple[int, ...] = (1, 3, 5, 10, 14)
CURVE_BUCKET_LABELS: tuple[str, ...] = tuple(f"{s}s" for s in range(15)) + (
    "15-20s", "20-25s", "25-30s", "30-40s", "40-50s", "50-60s", ">60s",
)
FATIGUE_SIGNALS = ("frequency_up", "link_ctr_down", "cpm_up", "cpl_up")

RowLike = AdAnalyticsRow | Mapping[str, Any]


# ─── small pure helpers ───────────────────────────────────────────────────


def pct(n: float | None, d: float | None) -> float | None:
    """100 x n / d; `None` when d is 0/absent or n is absent."""
    if not d or n is None:
        return None
    return 100.0 * n / d


def ratio(n: float | None, d: float | None) -> float | None:
    if not d or n is None:
        return None
    return n / d


def _change_pct(new: float | None, old: float | None) -> float | None:
    if new is None or not old:
        return None
    return 100.0 * (new - old) / old


class AdRef(NamedTuple):
    """What a key extractor sees of an ad: its id and its (possibly absent) name."""

    ad_id: str | None
    name: str | None


KeyExtractor = Callable[[AdRef], "str | None"]
"""`key_of(AdRef) -> key | None`: which subject (property, SKU, product...) an ad belongs to.
Injected by the caller: the engine has no client convention. `None` = the ad has no key."""


@dataclass(frozen=True)
class RegexKey:
    """A `KeyExtractor` built from a name regex: group 1 = the key (upper-cased unless
    `upper=False`), optional group 2 = the variant (the rest of the name). Callable, plus
    `.variant(ref)` and `.parse(name) -> (key, variant)`."""

    pattern: "re.Pattern[str]"
    upper: bool = True

    def parse(self, name: str | None) -> tuple[str | None, str | None]:
        m = self.pattern.search(name or "")
        if not m:
            return None, None
        key = m.group(1).upper() if self.upper else m.group(1)
        variant = (m.group(2).strip() or None) if self.pattern.groups >= 2 and m.group(2) else None
        return key, variant

    def __call__(self, ref: AdRef) -> str | None:
        return self.parse(ref.name)[0]

    def variant(self, ref: AdRef) -> str | None:
        return self.parse(ref.name)[1]


def key_extractor_from_regex(
    pattern: str | re.Pattern[str], *, flags: int = 0, upper: bool = True
) -> RegexKey:
    """Build a name-based `KeyExtractor`. `pattern` needs group 1 (the key); an optional
    group 2 is the variant. `flags` is explicit (no hidden case-insensitivity). The caller
    owns the convention (e.g. One Consultoria's `ONE<digits>` code), never this module."""
    rx = re.compile(pattern, flags) if isinstance(pattern, str) else pattern
    if rx.groups < 1:
        raise ValueError("the key pattern needs a capture group 1 (the key)")
    return RegexKey(rx, upper)


def _key(key_of: KeyExtractor | None, ad_id: str | None, name: str | None) -> str | None:
    return key_of(AdRef(ad_id, name)) if key_of is not None else None


def _row_key(key_of: KeyExtractor | None, r: AdAnalyticsRow) -> str | None:
    return _key(key_of, r.ad_id, r.ad_name)


def _upper(key: str | None) -> str | None:
    return key.upper() if key else key


def _infer_level(row: Mapping[str, Any]) -> str:
    if row.get("ad_id"):
        return "ad"
    if row.get("adset_id"):
        return "adset"
    return "campaign"


def as_row(row: RowLike, *, breakdown_keys: Sequence[str] | None = None) -> AdAnalyticsRow:
    """Normalise one input row (typed or Graph-shaped dict) to `AdAnalyticsRow`."""
    if isinstance(row, AdAnalyticsRow):
        return row
    return ad_analytics_row_from_body(
        dict(row), level=_infer_level(row), breakdown_keys=breakdown_keys
    )


def as_rows(rows: Iterable[RowLike], *, breakdown_keys: Sequence[str] | None = None) -> list[AdAnalyticsRow]:
    return [as_row(r, breakdown_keys=breakdown_keys) for r in rows]


def filter_property_rows(
    rows: Iterable[RowLike], property_code: str, *, key_of: KeyExtractor
) -> list[AdAnalyticsRow]:
    """Keep rows whose `ad_name` carries EXACTLY `property_code` (Graph's
    `CONTAIN '10449'` also returns `ONE104490`)."""
    code = property_code.upper()
    return [r for r in as_rows(rows) if _upper(_row_key(key_of, r)) == code]


def form_leads(row: AdAnalyticsRow) -> float:
    return row.action(LEAD_ACTION) or 0.0


def qualified(row: AdAnalyticsRow) -> float | None:
    """CRM-qualified result, `None` when the row does not report it."""
    res = row.result
    if res is None or not (res.indicator or "").startswith(QUALIFIED_INDICATOR_PREFIX):
        return None
    return res.value or 0.0


def _other_result(row: AdAnalyticsRow) -> float:
    res = row.result
    if res is None or (res.indicator or "").startswith(QUALIFIED_INDICATOR_PREFIX):
        return 0.0
    return res.value or 0.0


def _f(v: float | None) -> float:
    return v or 0.0


def _iso(d: date | str | None) -> str | None:
    """`date` | ISO string | None -> ISO string | None."""
    if d is None or d == "":
        return None
    return d.isoformat() if isinstance(d, date) else str(d)[:10]


def _delivered(r: AdAnalyticsRow) -> bool:
    return _f(r.impressions) > 0 or _f(r.spend) > 0


def attribution_windows_seen(rows: Iterable[RowLike]) -> tuple[str, ...]:
    """Every attribution window present on any action of `rows` (a window
    shows up only when the pull requested it), canonical order first."""
    seen: set[str] = set()
    for r in as_rows(rows):
        for a in r.actions.values():
            seen.update(a.windows)
    seen.discard("value")
    ordered = [w for w in DEFAULT_ATTRIBUTION_WINDOWS if w in seen]
    return tuple(ordered + sorted(seen - set(ordered)))


def form_leads_by_window(row: AdAnalyticsRow, windows: Sequence[str]) -> dict[str, float]:
    """Form leads per requested attribution window. Graph omits a window (and
    the whole action) when it is 0, so absent = 0 for a REQUESTED window."""
    a = row.actions.get(LEAD_ACTION)
    return {w: (a.windows.get(w, 0.0) if a is not None else 0.0) for w in windows}


# ─── per ad ───────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class VideoKpis:
    views_3s: float | None
    plays: float | None
    thruplay: float | None
    views_6s: float | None
    views_30s: float | None
    hook_rate_pct: float | None
    hold_rate_pct: float | None
    six_to_three_pct: float | None
    avg_watch_s: float | None
    cost_per_thruplay: float | None
    quartiles: dict[str, float | None]
    curve_points: dict[str, int] | None
    curve: tuple[int, ...] | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "views_3s": self.views_3s,
            "plays": self.plays,
            "thruplay": self.thruplay,
            "views_6s": self.views_6s,
            "views_30s": self.views_30s,
            "hook_rate_pct": self.hook_rate_pct,
            "hold_rate_pct": self.hold_rate_pct,
            "six_to_three_pct": self.six_to_three_pct,
            "avg_watch_s": self.avg_watch_s,
            "cost_per_thruplay": self.cost_per_thruplay,
            "quartiles": dict(self.quartiles),
            "curve_points": dict(self.curve_points) if self.curve_points is not None else None,
            "curve": list(self.curve) if self.curve is not None else None,
        }


def curve_points(curve: Sequence[int] | None, points: Sequence[int] = CURVE_POINTS) -> dict[str, int] | None:
    """Pick headline seconds off the 22-bucket curve (idx = second for 0-14)."""
    if not curve:
        return None
    return {str(s): int(curve[s]) for s in points if 0 <= s < 15 and s < len(curve)}


def video_kpis(row: AdAnalyticsRow) -> VideoKpis | None:
    v = row.video
    has_any = any(
        x is not None
        for x in (v.views_3s, v.plays, v.thruplay, v.p25, v.avg_time_s, v.views_6s, v.play_curve)
    )
    if not has_any:
        return None
    return VideoKpis(
        views_3s=v.views_3s,
        plays=v.plays,
        thruplay=v.thruplay,
        views_6s=v.views_6s,
        views_30s=v.views_30s,
        hook_rate_pct=pct(v.views_3s, row.impressions),
        hold_rate_pct=pct(v.thruplay, v.views_3s),
        six_to_three_pct=pct(v.views_6s, v.views_3s),
        avg_watch_s=v.avg_time_s,
        cost_per_thruplay=v.cost_per_thruplay,
        quartiles={"p25": v.p25, "p50": v.p50, "p75": v.p75, "p95": v.p95, "p100": v.p100},
        curve_points=curve_points(v.play_curve),
        curve=v.play_curve,
    )


@dataclass(frozen=True)
class AdKpis:
    """Per-ad KPIs over ONE row (lifetime in the report).

    `date_start` / `date_stop` are the row's QUERY range (a lifetime pull
    echoes the account's whole `maximum` range for every ad), NOT the ad's
    delivery — kept for v1 compatibility and duplicated as `query_since` /
    `query_until`; the ad's real delivery is `first_delivery` /
    `last_delivery` (from the daily rows; `null` without them)."""

    ad_id: str | None
    ad_name: str | None
    property_code: str | None
    variant: str | None
    campaign_id: str | None
    adset_id: str | None
    objective: str | None
    date_start: str | None
    date_stop: str | None
    spend: float | None
    impressions: float | None
    reach: float | None
    frequency: float | None
    cpm: float | None
    clicks: float | None
    ctr_pct: float | None
    link_clicks: float | None
    link_ctr_pct: float | None
    cost_per_link_click: float | None
    outbound_clicks: float | None
    form_leads: float
    cpl: float | None
    click_to_lead_pct: float | None
    qualified: float | None
    cost_per_qualified: float | None
    result: dict[str, Any] | None
    rankings: dict[str, str | None]
    video: VideoKpis | None
    # v1.1 (additive)
    label: str | None = None
    query_since: str | None = None
    query_until: str | None = None
    first_delivery: str | None = None
    last_delivery: str | None = None
    form_leads_by_window: dict[str, float] = field(default_factory=dict)
    attribution_setting: str | None = None
    effective_status: str | None = None
    unavailable: dict[str, str] = field(default_factory=dict)
    # v1.2 (additive): the three frequencies, each under its own name
    frequency_period: float | None = None
    reach_period: float | None = None
    frequency_daily_avg: float | None = None

    def to_dict(self) -> dict[str, Any]:
        out = {k: getattr(self, k) for k in self.__dataclass_fields__
               if k not in ("video", "result", "rankings", "form_leads_by_window", "unavailable")}
        out["result"] = dict(self.result) if self.result is not None else None
        out["rankings"] = dict(self.rankings)
        out["video"] = self.video.to_dict() if self.video is not None else None
        out["form_leads_by_window"] = dict(self.form_leads_by_window)
        out["unavailable"] = dict(self.unavailable)
        return out


def _objective(r: AdAnalyticsRow, campaign_objectives: Mapping[str, str] | None) -> str | None:
    """The campaign's objective when known. The insights row's own `objective`
    can be a LEGACY name (`LINK_CLICKS` for an `OUTCOME_TRAFFIC` campaign), so
    callers holding the campaign list pass `campaign_objectives`."""
    if campaign_objectives and r.campaign_id in campaign_objectives:
        return campaign_objectives[r.campaign_id]
    return r.objective


def _unavailable(r: AdAnalyticsRow, q: float | None) -> dict[str, str]:
    out: dict[str, str] = {}
    if r.outbound_clicks is None:
        out["outbound_clicks"] = "omitted_by_graph"
    if r.result is None:
        out["result"] = "not_returned_by_graph"
    if q is None:
        out["qualified"] = "not_measured"
    return out


def ad_kpis(
    row: RowLike,
    *,
    campaign_objectives: Mapping[str, str] | None = None,
    windows: Sequence[str] | None = None,
    key_of: KeyExtractor | None = None,
) -> AdKpis:
    """Every per-ad number of the report for ONE row (lifetime or a window).
    `windows` = the attribution windows to report `form_leads_by_window` for
    (default: the windows present on this row's actions). `key_of` fills
    `property_code` (and `variant` when it offers `.variant`); without it both are null."""
    r = as_row(row)
    leads = form_leads(r)
    q = qualified(r)
    code = _row_key(key_of, r)
    variant = (
        key_of.variant(AdRef(r.ad_id, r.ad_name))  # type: ignore[union-attr]
        if code and hasattr(key_of, "variant") else None
    )
    wins = tuple(windows) if windows is not None else attribution_windows_seen([r])
    return AdKpis(
        ad_id=r.ad_id,
        ad_name=r.ad_name,
        property_code=code,
        variant=variant,
        campaign_id=r.campaign_id,
        adset_id=r.adset_id,
        objective=_objective(r, campaign_objectives),
        date_start=r.date_start,
        date_stop=r.date_stop,
        spend=r.spend,
        impressions=r.impressions,
        reach=r.reach,
        frequency=ratio(r.impressions, r.reach),
        cpm=ratio(1000.0 * r.spend if r.spend is not None else None, r.impressions),
        clicks=r.clicks,
        ctr_pct=pct(r.clicks, r.impressions),
        link_clicks=r.inline_link_clicks,
        link_ctr_pct=pct(r.inline_link_clicks, r.impressions),
        cost_per_link_click=(
            r.cost_per_inline_link_click
            if r.cost_per_inline_link_click is not None
            else ratio(r.spend, r.inline_link_clicks)
        ),
        outbound_clicks=r.outbound_clicks,
        form_leads=leads,
        cpl=ratio(r.spend, leads),
        click_to_lead_pct=pct(leads, r.inline_link_clicks),
        qualified=q,
        cost_per_qualified=ratio(r.spend, q),
        result=(
            {"indicator": r.result.indicator, "value": r.result.value, "cost": r.result.cost}
            if r.result is not None
            else None
        ),
        rankings={
            "quality": r.quality_ranking,
            "engagement_rate": r.engagement_rate_ranking,
            "conversion_rate": r.conversion_rate_ranking,
        },
        video=video_kpis(r),
        label=r.ad_name or r.ad_id,
        query_since=r.date_start,
        query_until=r.date_stop,
        form_leads_by_window=form_leads_by_window(r, wins),
        unavailable=_unavailable(r, q),
    )


def unique_labels(ads: Iterable[tuple[str | None, str | None]]) -> dict[str | None, str]:
    """`{ad_id: label}` unique within the set. A name used by ONE ad is its
    label; names that collide case-insensitively (`Carrossel` x2,
    `MESCLADO`/`Mesclado`) get the shortest ad_id suffix that separates them
    (`"ONE10449 Tour · 0937"`). A nameless ad is labelled by its id."""
    pairs = {ad_id: name for ad_id, name in ads}
    groups: dict[str, list[str | None]] = defaultdict(list)
    for ad_id, name in pairs.items():
        groups[(name or "").casefold()].append(ad_id)
    out: dict[str | None, str] = {}
    for key, ids in groups.items():
        if len(ids) == 1:
            ad_id = ids[0]
            out[ad_id] = pairs[ad_id] or str(ad_id)
            continue
        width = 4
        while width < 32:
            suffixes = {str(i or "")[-width:] for i in ids}
            if len(suffixes) == len(ids):
                break
            width += 2
        for ad_id in ids:
            name = pairs[ad_id]
            out[ad_id] = f"{name} · {str(ad_id or '')[-width:]}" if name else str(ad_id)
    return out


def delivery_span(daily_rows: Iterable[RowLike]) -> dict[str | None, tuple[str, str]]:
    """`{ad_id: (first_delivery, last_delivery)}` over days with impressions
    or spend."""
    span: dict[str | None, tuple[str, str]] = {}
    for r in as_rows(daily_rows):
        if not r.date_start or not _delivered(r):
            continue
        cur = span.get(r.ad_id)
        span[r.ad_id] = (
            (r.date_start, r.date_start) if cur is None
            else (min(cur[0], r.date_start), max(cur[1], r.date_start))
        )
    return span


# ─── per objective (lifetime + window) ────────────────────────────────────


@dataclass(frozen=True)
class ObjectiveFunnel:
    objective: str
    ads: int
    spend: float
    impressions: float
    cpm: float | None
    link_clicks: float
    link_ctr_pct: float | None
    form_leads: float
    cpl: float | None
    click_to_lead_pct: float | None
    qualified: float | None
    cost_per_qualified: float | None
    qualified_share_pct: float | None
    other_results: float
    # v1.1 (additive). `coverage_status`: lifetime = "complete"; window =
    # the report's Coverage.status; `null` = window_funnel called directly
    # without one (not assessed).
    form_leads_by_window: dict[str, float] = field(default_factory=dict)
    coverage_status: str | None = "complete"

    def to_dict(self) -> dict[str, Any]:
        out = {k: getattr(self, k) for k in self.__dataclass_fields__}
        out["form_leads_by_window"] = dict(self.form_leads_by_window)
        return out


def _funnel(
    objective: str,
    rows: list[AdAnalyticsRow],
    windows: Sequence[str] = (),
    coverage_status: str | None = "complete",
) -> ObjectiveFunnel:
    spend = sum(_f(r.spend) for r in rows)
    impr = sum(_f(r.impressions) for r in rows)
    lc = sum(_f(r.inline_link_clicks) for r in rows)
    leads = sum(form_leads(r) for r in rows)
    qs = [q for q in (qualified(r) for r in rows) if q is not None]
    q = sum(qs) if qs else None
    by_window: dict[str, float] = {w: 0.0 for w in windows}
    for r in rows:
        for w, v in form_leads_by_window(r, windows).items():
            by_window[w] += v
    return ObjectiveFunnel(
        objective=objective,
        ads=len({r.object_id for r in rows}),
        spend=spend,
        impressions=impr,
        cpm=ratio(1000.0 * spend, impr),
        link_clicks=lc,
        link_ctr_pct=pct(lc, impr),
        form_leads=leads,
        cpl=ratio(spend, leads),
        click_to_lead_pct=pct(leads, lc),
        qualified=q,
        cost_per_qualified=ratio(spend, q),
        qualified_share_pct=pct(q, leads),
        other_results=sum(_other_result(r) for r in rows),
        form_leads_by_window=by_window,
        coverage_status=coverage_status,
    )


def _by_objective(
    rows: list[AdAnalyticsRow],
    campaign_objectives: Mapping[str, str] | None,
    windows: Sequence[str] | None = None,
    coverage_status: str | None = "complete",
) -> list[ObjectiveFunnel]:
    wins = tuple(windows) if windows is not None else attribution_windows_seen(rows)
    groups: dict[str, list[AdAnalyticsRow]] = defaultdict(list)
    for r in rows:
        groups[_objective(r, campaign_objectives) or "?"].append(r)
    return [_funnel(k, v, wins, coverage_status) for k, v in sorted(groups.items())]


def objective_rollup(
    lifetime_rows: Iterable[RowLike],
    *,
    campaign_objectives: Mapping[str, str] | None = None,
    windows: Sequence[str] | None = None,
) -> list[ObjectiveFunnel]:
    """Lifetime funnel per objective (never blend objectives). A lifetime
    pull is complete by construction (`coverage_status="complete"`)."""
    return _by_objective(as_rows(lifetime_rows), campaign_objectives, windows)


def _in_window(r: AdAnalyticsRow, since: str | None, until: str | None) -> bool:
    d = r.date_start or ""
    return (since is None or d >= since) and (until is None or d <= until)


def window_funnel(
    daily_rows: Iterable[RowLike],
    since: str,
    until: str | None = None,
    *,
    campaign_objectives: Mapping[str, str] | None = None,
    windows: Sequence[str] | None = None,
    coverage_status: str | None = None,
) -> list[ObjectiveFunnel]:
    """Funnel per objective over the ads that DELIVERED (spend > 0) in
    [since, until], summed from their daily rows (daily sums reconcile to
    lifetime exactly; zero-delivery days have no row). `coverage_status` is
    stamped on every funnel (`build_report` passes the window's coverage)
    so a partial window never reads as a complete one."""
    rows = [r for r in as_rows(daily_rows) if _in_window(r, _iso(since), _iso(until))]
    delivered = {r.object_id for r in rows if _f(r.spend) > 0}
    return _by_objective(
        [r for r in rows if r.object_id in delivered], campaign_objectives, windows, coverage_status
    )


# ─── data coverage ────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Coverage:
    """Which days of the window the daily rows can speak for.

    `history_since` is the earliest date the CALLER guarantees ad-level daily
    rows were loaded from (the app: its sync start; live: the pull's since).
    From it on, a day without a row is a real zero (Graph sends no row for a
    zero-delivery day); before it, a day without a row is UNKNOWN.

    status: `complete` = every window day is covered; `partial` = some are
    not (aggregates are a lower bound); `not_loaded` = no window day is
    covered and no row exists (aggregates are absent, never R$0)."""

    window_since: str | None
    window_until: str | None
    window_days: int | None
    days_with_rows: int
    first_row_date: str | None
    last_row_date: str | None
    history_since: str | None
    covered_since: str | None
    status: str
    note: str

    def to_dict(self) -> dict[str, Any]:
        return {k: getattr(self, k) for k in self.__dataclass_fields__}


def coverage(
    daily_rows: Iterable[RowLike],
    *,
    window_since: date | str | None = None,
    window_until: date | str | None = None,
    history_since: date | str | None = None,
) -> Coverage:
    """Coverage of `[window_since, window_until]` by `daily_rows`.

    Without `window_until` the window ends on the last row date (the engine
    has no clock — pass `window_until` for an exact answer). Without a window
    the span is `[history_since or first row, last row]`."""
    rows = [r for r in as_rows(daily_rows) if r.date_start]
    dates = sorted({r.date_start[:10] for r in rows})
    hist = _iso(history_since)
    since = _iso(window_since) or hist or (dates[0] if dates else None)
    until = _iso(window_until) or (dates[-1] if dates else since)
    if since is None or until is None:
        return Coverage(None, None, None, 0, None, None, hist, None, "not_loaded",
                        "no daily rows and no window: daily data not loaded")
    in_win = [d for d in dates if since <= d <= until]
    n_days = (date.fromisoformat(until) - date.fromisoformat(since)).days + 1
    first, last = (in_win[0], in_win[-1]) if in_win else (None, None)
    if n_days <= 0:
        return Coverage(since, until, 0, 0, None, None, hist, None, "not_loaded",
                        "empty window (until before since)")
    if hist is not None:
        covered_since = max(since, hist)
        if hist <= since:
            status, note = "complete", (
                f"daily rows guaranteed since {hist}: a day without a row is a real zero")
        elif hist <= until:
            status, note = "partial", (
                f"daily rows guaranteed only since {hist}: {since}..{_day_before(hist)} "
                "is unknown, window totals are a lower bound")
        else:
            covered_since = None
            status, note = (("partial", f"history_since {hist} is after the window; only "
                             f"{len(in_win)} day(s) with rows, the rest unknown")
                            if in_win else
                            ("not_loaded", f"history_since {hist} is after the window: "
                             "no daily data for it"))
    else:
        covered_since = None
        if not in_win:
            status, note = "not_loaded", "no daily rows in the window: not loaded, not zero"
        elif len(in_win) == n_days:
            status, note = "complete", "a row on every window day"
        else:
            status, note = "partial", (
                f"rows on {len(in_win)} of {n_days} days and no history_since: days "
                "without rows are unknown (zero delivery or not loaded)")
    return Coverage(since, until, n_days, len(in_win), first, last, hist, covered_since, status, note)


def _day_before(iso: str) -> str:
    return (date.fromisoformat(iso) - timedelta(days=1)).isoformat()


# ─── daily series ─────────────────────────────────────────────────────────


@dataclass(frozen=True)
class DayPoint:
    date: str
    spend: float
    impressions: float
    link_clicks: float
    form_leads: float
    cpm: float | None
    # v1.1: False = a COVERED day with no row (a real zero, filled in)
    has_rows: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {k: getattr(self, k) for k in self.__dataclass_fields__}


def daily_series(
    daily_rows: Iterable[RowLike],
    since: str | None = None,
    until: str | None = None,
    *,
    covered_since: str | None = None,
) -> list[DayPoint]:
    """Spend / impressions / link clicks / leads per day across the rows.
    With `covered_since` (and `until`), every covered day without a row is
    emitted as a zero point (`has_rows=False`); uncovered days stay absent."""
    since, until = _iso(since), _iso(until)
    acc: dict[str, list[float]] = defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])
    for r in as_rows(daily_rows):
        if not r.date_start or not _in_window(r, since, until):
            continue
        a = acc[r.date_start]
        a[0] += _f(r.spend)
        a[1] += _f(r.impressions)
        a[2] += _f(r.inline_link_clicks)
        a[3] += form_leads(r)
    points = [
        DayPoint(date=d, spend=a[0], impressions=a[1], link_clicks=a[2], form_leads=a[3],
                 cpm=ratio(1000.0 * a[0], a[1]))
        for d, a in acc.items()
    ]
    if covered_since and until:
        d = date.fromisoformat(max(covered_since, since or covered_since))
        end = date.fromisoformat(until)
        while d <= end:
            if d.isoformat() not in acc:
                points.append(DayPoint(date=d.isoformat(), spend=0.0, impressions=0.0,
                                       link_clicks=0.0, form_leads=0.0, cpm=None, has_rows=False))
            d += timedelta(days=1)
    return sorted(points, key=lambda p: p.date)


# ─── breakdowns ───────────────────────────────────────────────────────────


@dataclass(frozen=True)
class BreakdownBucket:
    bucket: str
    dims: dict[str, str]
    spend: float
    share_pct: float | None
    impressions: float
    link_clicks: float
    form_leads: float
    cpm: float | None

    def to_dict(self) -> dict[str, Any]:
        out = {k: getattr(self, k) for k in self.__dataclass_fields__}
        out["dims"] = dict(self.dims)
        return out


def breakdown_aggregate(
    rows: Iterable[RowLike],
    breakdowns: Sequence[str],
    *,
    ad_ids: Iterable[str] | None = None,
    min_spend: float = 0.0,
) -> list[BreakdownBucket]:
    """Sum breakdown rows per bucket (e.g. `["age,gender"]` -> "25-34|female"),
    optionally restricted to `ad_ids`; spend desc. `share_pct` is over ALL
    buckets; `min_spend` only hides buckets (kpi_pack displayed > 0.5)."""
    dims = split_breakdowns(breakdowns)
    keep = set(ad_ids) if ad_ids is not None else None
    acc: dict[str, list[float]] = defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])
    labels: dict[str, dict[str, str]] = {}
    for r in as_rows(rows, breakdown_keys=dims):
        if keep is not None and r.ad_id not in keep:
            continue
        values = {d: r.breakdown.get(d, "unknown") for d in dims}
        key = "|".join(values[d] for d in dims)
        labels[key] = values
        a = acc[key]
        a[0] += _f(r.spend)
        a[1] += _f(r.impressions)
        a[2] += _f(r.inline_link_clicks)
        a[3] += form_leads(r)
    total = sum(a[0] for a in acc.values())
    return [
        BreakdownBucket(bucket=k, dims=labels[k], spend=a[0], share_pct=pct(a[0], total),
                        impressions=a[1], link_clicks=a[2], form_leads=a[3],
                        cpm=ratio(1000.0 * a[0], a[1]))
        for k, a in sorted(acc.items(), key=lambda kv: (-kv[1][0], kv[0]))
        if min_spend == 0.0 or a[0] > min_spend
    ]


# ─── fatigue ──────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Period:
    """A fatigue period. `start`/`end` are the first/last DELIVERY day inside
    it (never a date past the ad's last delivery); both `null` when the period
    is empty (history too short to have a separate recent period)."""

    start: str | None
    end: str | None
    days_with_delivery: int
    spend: float
    impressions: float
    frequency: float | None
    link_ctr_pct: float | None
    cpm: float | None
    form_leads: float
    cpl: float | None
    # v1.2: `frequency` is the DEPRECATED alias of `frequency_daily_avg`
    frequency_daily_avg: float | None = None
    frequency_period: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {k: getattr(self, k) for k in self.__dataclass_fields__}


@dataclass(frozen=True)
class FatigueReport:
    ad_id: str | None
    ad_name: str | None
    sufficient_history: bool
    baseline: Period
    recent: Period
    change_pct: dict[str, float | None]
    signals: tuple[str, ...]
    # v1.1 (additive)
    label: str | None = None
    reason: str | None = None
    first_delivery: str | None = None
    last_delivery: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "ad_id": self.ad_id,
            "ad_name": self.ad_name,
            "sufficient_history": self.sufficient_history,
            "baseline": self.baseline.to_dict(),
            "recent": self.recent.to_dict(),
            "change_pct": dict(self.change_pct),
            "signals": list(self.signals),
            "label": self.label,
            "reason": self.reason,
            "first_delivery": self.first_delivery,
            "last_delivery": self.last_delivery,
        }


_EMPTY_PERIOD = Period(None, None, 0, 0.0, 0.0, None, None, None, 0.0, None, None, None)


def _period(rows: list[AdAnalyticsRow], start: str, end: str) -> Period:
    if end < start:
        return _EMPTY_PERIOD
    sel = [r for r in rows if start <= (r.date_start or "") <= end]
    days = sorted({r.date_start for r in sel if _delivered(r)})
    if not days:
        return _EMPTY_PERIOD
    spend = sum(_f(r.spend) for r in sel)
    impr = sum(_f(r.impressions) for r in sel)
    reach = sum(_f(r.reach) for r in sel)
    lc = sum(_f(r.inline_link_clicks) for r in sel)
    leads = sum(form_leads(r) for r in sel)
    return Period(
        start=days[0], end=days[-1],
        days_with_delivery=sum(1 for r in sel if _f(r.impressions) > 0),
        spend=spend, impressions=impr, frequency=ratio(impr, reach),
        link_ctr_pct=pct(lc, impr), cpm=ratio(1000.0 * spend, impr),
        form_leads=leads, cpl=ratio(spend, leads),
        frequency_daily_avg=ratio(impr, reach),
    )


def fatigue(
    daily_rows: Iterable[RowLike],
    *,
    baseline_days: int = 7,
    recent_days: int = 7,
    threshold_pct: float = 20.0,
    until: date | str | None = None,
    labels: Mapping[str | None, str] | None = None,
    period_reach: Iterable[Mapping[str, Any]] | None = None,
) -> list[FatigueReport]:
    """Per ad: the last `recent_days` vs the first `baseline_days` of its
    delivery (calendar days from the first / back from the last delivery
    day). A signal fires when the change passes `threshold_pct` in the bad
    direction.

    Periods are clamped to real delivery and NEVER overlap: when the span
    first..last delivery is shorter than `baseline_days + recent_days`, the
    recent period starts the day after the baseline ends (empty when nothing
    is left), `sufficient_history=False`, no signals, and `reason` says why.
    `until` (the report's window end) cuts rows after it, so a report "as of
    until" never reads later days.

    `period_reach` = `MetaOAuthAdapter.ad_period_reach` rows (level `ad`): a row whose
    `id` is the ad and whose `since`/`until` equal a period's `start`/`end` fills that
    period's `frequency_period` (unique reach). Otherwise it stays null: the daily rows
    cannot produce it and the engine never sums reach to fake it."""
    reach_by: dict[tuple[str, str, str], Mapping[str, Any]] = {
        (str(r.get("id")), str(r.get("since")), str(r.get("until"))): r
        for r in (period_reach or ()) if r.get("level") == "ad"
    }

    def with_period(p: Period, ad_id: str | None) -> Period:
        hit = reach_by.get((str(ad_id), str(p.start), str(p.end))) if p.start else None
        if hit is None:
            return p
        return replace(p, frequency_period=ratio(hit.get("impressions"), hit.get("reach")))

    cut = _iso(until)
    by_ad: dict[str | None, list[AdAnalyticsRow]] = defaultdict(list)
    for r in as_rows(daily_rows):
        if r.date_start and (cut is None or r.date_start <= cut):
            by_ad[r.ad_id].append(r)
    out: list[FatigueReport] = []
    for ad_id, rows in sorted(by_ad.items(), key=lambda kv: str(kv[0])):
        delivered = sorted({r.date_start for r in rows if _f(r.impressions) > 0})
        if not delivered:
            continue
        first, last = date.fromisoformat(delivered[0]), date.fromisoformat(delivered[-1])
        b_end = min(first + timedelta(days=baseline_days - 1), last)
        r_start_nominal = last - timedelta(days=recent_days - 1)
        sufficient = r_start_nominal > b_end and (last - first).days + 1 >= baseline_days + recent_days
        r_start = r_start_nominal if sufficient else b_end + timedelta(days=1)
        base = with_period(_period(rows, first.isoformat(), b_end.isoformat()), ad_id)
        rec = with_period(_period(rows, r_start.isoformat(), last.isoformat()), ad_id)
        span = (last - first).days + 1
        reason = None if sufficient else (
            f"delivery spans {span} day(s) ({first.isoformat()}..{last.isoformat()}); "
            f"{baseline_days}+{recent_days} are needed for non-overlapping baseline and recent "
            "periods" + ("" if rec.start else " - no days left for a recent period")
        )
        change = {
            "frequency": _change_pct(rec.frequency, base.frequency),
            "link_ctr": _change_pct(rec.link_ctr_pct, base.link_ctr_pct),
            "cpm": _change_pct(rec.cpm, base.cpm),
            "cpl": _change_pct(rec.cpl, base.cpl),
        }
        signals: list[str] = []
        if sufficient:
            if (change["frequency"] or 0) > threshold_pct:
                signals.append("frequency_up")
            if (change["link_ctr"] or 0) < -threshold_pct:
                signals.append("link_ctr_down")
            if (change["cpm"] or 0) > threshold_pct:
                signals.append("cpm_up")
            if (change["cpl"] or 0) > threshold_pct:
                signals.append("cpl_up")
        out.append(FatigueReport(
            ad_id=ad_id, ad_name=rows[0].ad_name, sufficient_history=sufficient,
            baseline=base, recent=rec, change_pct=change, signals=tuple(signals),
            label=(labels or {}).get(ad_id) or rows[0].ad_name or ad_id,
            reason=reason, first_delivery=delivered[0], last_delivery=delivered[-1],
        ))
    return out


# ─── shared pools ─────────────────────────────────────────────────────────


@dataclass(frozen=True)
class PoolStatus:
    kind: str  # "exclusive" | "shared" | "unknown"
    ads: int
    other_ads: int
    other_active: int

    def to_dict(self) -> dict[str, Any]:
        return {k: getattr(self, k) for k in self.__dataclass_fields__}


def _get(obj: Any, key: str) -> Any:
    return obj.get(key) if isinstance(obj, Mapping) else getattr(obj, key, None)


def pool_status(
    property_code: str, sibling_ads: Iterable[Any] | None, *, key_of: KeyExtractor
) -> PoolStatus:
    """Is the ad set exclusive to the property or a shared pool (e.g. *Público
    One* under one CBO budget)? `sibling_ads` = the ad set's ads (Graph
    `adset.ads{name,effective_status}` dicts or `Ad` objects). A shared pool's
    ad set numbers must never be attributed to one property."""
    if sibling_ads is None:
        return PoolStatus(kind="unknown", ads=0, other_ads=0, other_active=0)
    sibs = list(sibling_ads)
    code = property_code.upper()
    other = [s for s in sibs
             if _upper(_key(key_of, _get(s, "id") or _get(s, "ad_id"), _get(s, "name"))) != code]
    active = [s for s in other if _get(s, "effective_status") == "ACTIVE"]
    if not sibs:
        kind = "unknown"
    else:
        kind = "shared" if other else "exclusive"
    return PoolStatus(kind=kind, ads=len(sibs), other_ads=len(other), other_active=len(active))


# ─── ad-set settings ──────────────────────────────────────────────────────


@dataclass(frozen=True)
class AdSetSettings:
    """The delivery settings of one in-scope ad set (from `AdSet`).
    `settings_loaded=False` = the caller passed no settings for it (every
    other field `null`) — the section never silently drops an ad set.
    Budgets are MINOR units (cents), as Graph sends them."""

    adset_id: str
    settings_loaded: bool
    name: str | None = None
    effective_status: str | None = None
    optimization_goal: str | None = None
    billing_event: str | None = None
    bid_strategy: str | None = None
    bid_amount_minor: int | None = None
    destination_type: str | None = None
    daily_budget_minor: int | None = None
    lifetime_budget_minor: int | None = None
    attribution: dict[str, Any] | None = None
    learning: dict[str, Any] | None = None
    placements: dict[str, Any] | None = None
    audience: dict[str, Any] | None = None
    campaign: dict[str, Any] | None = None

    @property
    def attribution_setting(self) -> str | None:
        return (self.attribution or {}).get("setting")

    def to_dict(self) -> dict[str, Any]:
        return {k: getattr(self, k) for k in self.__dataclass_fields__}


def adset_settings(aset: AdSet | Mapping[str, Any]) -> AdSetSettings:
    """`AdSet` (or a Graph `adsets` row) -> the report's settings record."""
    a = aset if isinstance(aset, AdSet) else ad_set_from_body(dict(aset))
    wins = a.attribution_windows
    ls = a.learning_stage
    pl = a.placements
    au = a.audience
    c = a.campaign
    return AdSetSettings(
        adset_id=a.id,
        settings_loaded=True,
        name=a.name,
        effective_status=a.effective_status,
        optimization_goal=a.optimization_goal,
        billing_event=a.billing_event,
        bid_strategy=a.bid_strategy or (c.bid_strategy if c else None),
        bid_amount_minor=a.bid_amount,
        destination_type=a.destination_type,
        daily_budget_minor=a.daily_budget or None,
        lifetime_budget_minor=a.lifetime_budget,
        attribution=(
            {
                "spec": [{"event_type": x.event_type, "window_days": x.window_days}
                         for x in a.attribution_spec],
                "windows": list(wins),
                "setting": "+".join(wins) if wins else None,
            }
            if a.attribution_spec else None
        ),
        learning=(
            {
                "status": ls.status,
                "conversions": ls.conversions,
                "last_significant_edit": (
                    ls.last_significant_edit.isoformat() if ls.last_significant_edit else None),
                "attribution_windows": list(ls.attribution_windows),
            }
            if ls is not None else None
        ),
        placements=(
            {
                "automatic": pl.automatic,
                "publisher_platforms": list(pl.publisher_platforms),
                "positions": {k: list(v) for k, v in pl.positions.items()},
                "device_platforms": list(pl.device_platforms),
            }
            if pl is not None else None
        ),
        audience=(
            {
                "age_min": au.age_min, "age_max": au.age_max, "genders": au.genders,
                "advantage_audience": au.advantage_audience, "geo": dict(au.geo),
            }
            if au is not None else None
        ),
        campaign=(
            {
                "id": c.id, "name": c.name, "objective": c.objective,
                "daily_budget_minor": c.daily_budget, "lifetime_budget_minor": c.lifetime_budget,
                "cbo": c.cbo, "bid_strategy": c.bid_strategy,
            }
            if c is not None else None
        ),
    )


# ─── the report ───────────────────────────────────────────────────────────


@dataclass(frozen=True)
class PropertyReport:
    """The one report shape for every scope (`property` = ads named
    `ONE<code>`, `campaign` = every ad of one campaign); the name is kept
    for v1 compatibility."""

    property_code: str | None
    window_since: str | None
    window_until: str | None
    ads: tuple[AdKpis, ...]
    objectives_lifetime: tuple[ObjectiveFunnel, ...]
    objectives_window: tuple[ObjectiveFunnel, ...]
    daily: tuple[DayPoint, ...]
    breakdowns: dict[str, tuple[BreakdownBucket, ...]] = field(default_factory=dict)
    fatigue: tuple[FatigueReport, ...] = ()
    pools: dict[str, PoolStatus] = field(default_factory=dict)
    # v1.1 (additive)
    scope_kind: str = "property"
    scope_id: str | None = None
    coverage: Coverage | None = None
    adsets: dict[str, AdSetSettings] = field(default_factory=dict)
    by_property: tuple[dict[str, Any], ...] = ()
    attribution_windows: tuple[str, ...] = ()
    notes: tuple[dict[str, Any], ...] = ()
    # v1.2: the scope's UNIQUE-reach frequency over the window (null = not supplied)
    frequency_period: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": SCHEMA,
            "scope": {"kind": self.scope_kind, "id": self.scope_id},
            "property_code": self.property_code,
            "window": (
                {"since": self.window_since, "until": self.window_until}
                if self.window_since else None
            ),
            "coverage": self.coverage.to_dict() if self.coverage is not None else None,
            "attribution_windows": list(self.attribution_windows),
            "ads": [a.to_dict() for a in self.ads],
            "objectives_lifetime": [o.to_dict() for o in self.objectives_lifetime],
            "objectives_window": [o.to_dict() for o in self.objectives_window],
            "daily": [d.to_dict() for d in self.daily],
            "breakdowns": {k: [b.to_dict() for b in v] for k, v in self.breakdowns.items()},
            "fatigue": [f.to_dict() for f in self.fatigue],
            "pools": {k: v.to_dict() for k, v in self.pools.items()},
            "adsets": {k: v.to_dict() for k, v in self.adsets.items()},
            "by_property": [dict(p) for p in self.by_property],
            "notes": [dict(n) for n in self.notes],
            "frequency": {
                "window": (
                    {"since": self.window_since, "until": self.window_until}
                    if self.window_since else None
                ),
                "period": dict(self.frequency_period) if self.frequency_period is not None else None,
            },
        }


def _by_property(
    rows: list[AdAnalyticsRow], campaign_objectives: Mapping[str, str] | None,
    key_of: KeyExtractor | None = None,
) -> list[dict[str, Any]]:
    """Lifetime totals per (property code, objective) — the split of a
    campaign that spans many properties (shared traffic campaigns). Ads
    without a code group under `null`."""
    acc: dict[tuple[str | None, str], list[AdAnalyticsRow]] = defaultdict(list)
    for r in rows:
        acc[(_row_key(key_of, r), _objective(r, campaign_objectives) or "?")].append(r)
    out = []
    for (code, obj), rs in sorted(acc.items(), key=lambda kv: (-sum(_f(r.spend) for r in kv[1]), str(kv[0]))):
        spend = sum(_f(r.spend) for r in rs)
        impr = sum(_f(r.impressions) for r in rs)
        lc = sum(_f(r.inline_link_clicks) for r in rs)
        leads = sum(form_leads(r) for r in rs)
        out.append({
            "property_code": code, "objective": obj, "ads": len({r.ad_id for r in rs}),
            "spend": spend, "impressions": impr, "link_clicks": lc,
            "link_ctr_pct": pct(lc, impr), "form_leads": leads, "cpl": ratio(spend, leads),
        })
    return out


def _notes(
    *,
    cov: Coverage,
    has_window: bool,
    ads: Sequence[AdKpis],
    labels: Mapping[str | None, str],
    adsets: Mapping[str, AdSetSettings],
    breakdowns: Mapping[str, Sequence[BreakdownBucket]],
    fat: Sequence[FatigueReport],
) -> list[dict[str, Any]]:
    notes: list[dict[str, Any]] = []
    if cov.status != "complete" and (has_window or cov.status == "not_loaded"):
        notes.append({"code": f"coverage_{cov.status}", "message": cov.note})
    settings: dict[str, list[str]] = defaultdict(list)
    for sid, s in sorted(adsets.items()):
        if s.attribution_setting:
            settings[s.attribution_setting].append(sid)
    if len(settings) > 1:
        notes.append({
            "code": "mixed_attribution",
            "message": "ad sets in scope use different attribution settings; compare leads "
                       "with ads[].form_leads_by_window on ONE window, not form_leads",
            "settings": {k: v for k, v in sorted(settings.items())},
        })
    missing = sorted(sid for sid, s in adsets.items() if not s.settings_loaded)
    if missing:
        notes.append({"code": "adset_settings_missing",
                      "message": "no settings passed for these in-scope ad sets", "adset_ids": missing})
    dup = sorted({labels[a.ad_id] for a in ads if a.ad_id in labels and labels[a.ad_id] != (a.ad_name or a.ad_id)})
    if dup:
        notes.append({"code": "duplicate_ad_names",
                      "message": "ads share a name; use ads[].label (name + ad id suffix)", "labels": dup})
    counts: dict[str, int] = defaultdict(int)
    for a in ads:
        for f in a.unavailable:
            counts[f] += 1
    for f, n in sorted(counts.items()):
        code = next(c for a in ads for k, c in a.unavailable.items() if k == f)
        notes.append({"code": "field_unavailable", "field": f, "ads": n, "reason": code,
                      "message": UNAVAILABLE_REASONS[code]})
    for dims, buckets in sorted(breakdowns.items()):
        if len(buckets) == 1:
            notes.append({"code": "single_bucket_breakdown", "breakdown": dims, "bucket": buckets[0].bucket,
                          "message": "every impression fell in one bucket - usually the targeting "
                                     "(one region / mobile-only placements), not a mapping gap"})
    short = [f.label for f in fat if not f.sufficient_history]
    if short:
        notes.append({"code": "fatigue_insufficient_history", "ads": short,
                      "message": "too little delivery for non-overlapping fatigue periods; see fatigue[].reason"})
    return notes


def build_report(
    lifetime_rows: Iterable[RowLike],
    daily_rows: Iterable[RowLike] = (),
    *,
    scope_kind: str,
    scope_id: str | None,
    window_since: date | str | None = None,
    window_until: date | str | None = None,
    history_since: date | str | None = None,
    breakdown_rows: Mapping[str, Iterable[RowLike]] | None = None,
    adset_siblings: Mapping[str, Iterable[Any]] | None = None,
    campaign_objectives: Mapping[str, str] | None = None,
    adsets: Iterable[AdSet | Mapping[str, Any]] | None = None,
    ad_statuses: Mapping[str, str] | None = None,
    fatigue_baseline_days: int = 7,
    fatigue_recent_days: int = 7,
    key_of: KeyExtractor | None = None,
    period_reach: Iterable[Mapping[str, Any]] | None = None,
) -> PropertyReport:
    """Assemble the report for one scope. `scope_kind`: `property` (rows cut
    to ads named exactly `ONE<code>` = `scope_id`) | `campaign` (rows cut to
    `campaign_id == scope_id`) | `all` (rows as given). Prefer the thin
    wrappers `build_property_report` / `build_campaign_report`.

    `key_of` = the injected grouping key (`KeyExtractor`); REQUIRED for the `property`
    scope (ValueError without it: the engine has no default client convention), optional
    otherwise (ads then have no `property_code`). `period_reach` = `MetaOAuthAdapter.
    ad_period_reach` rows of the report WINDOW (same `since`/`until`): `level="ad"` rows
    fill each ad's `frequency_period`/`reach_period`, a `level="account"` row (the unique
    reach of the whole scope) fills `frequency.period`; rows for other windows are ignored.

    Breakdown buckets are restricted to the window's delivering ads when a
    window is given (pull the breakdowns over the window too — lifetime
    breakdowns silently mix in old delivery)."""
    if scope_kind not in ("property", "campaign", "all"):
        raise ValueError(f"scope_kind must be property|campaign|all, got {scope_kind!r}")
    since, until = _iso(window_since), _iso(window_until)
    code = scope_id.upper() if scope_kind == "property" and scope_id else None
    if code and key_of is None:
        raise ValueError("the property scope needs key_of: the engine has no default grouping key")

    def cut(rows: Iterable[AdAnalyticsRow]) -> list[AdAnalyticsRow]:
        if scope_kind == "property" and code:
            return [r for r in rows if _upper(_row_key(key_of, r)) == code]
        if scope_kind == "campaign" and scope_id:
            return [r for r in rows if r.campaign_id == str(scope_id)]
        return list(rows)

    life = cut(as_rows(lifetime_rows))
    daily = cut(as_rows(daily_rows))
    cov = coverage(daily, window_since=since, window_until=until, history_since=history_since)
    windows = attribution_windows_seen(life + daily)
    window_ads: set[str | None] | None = None
    if since:
        window_ads = {r.object_id for r in daily if _in_window(r, since, until) and _f(r.spend) > 0}
    bds: dict[str, tuple[BreakdownBucket, ...]] = {}
    for dims, rows in (breakdown_rows or {}).items():
        brows = cut(as_rows(rows, breakdown_keys=split_breakdowns([dims])))
        bds[dims] = tuple(breakdown_aggregate(
            brows, [dims], ad_ids=[a for a in window_ads if a] if window_ads is not None else None,
        ))
    pools = {
        adset_id: pool_status(code, sibs, key_of=key_of)  # type: ignore[arg-type]
        for adset_id, sibs in (adset_siblings or {}).items()
    } if code else {}
    labels = unique_labels(
        [(r.ad_id, r.ad_name) for r in life] + [(r.ad_id, r.ad_name) for r in daily]
    )
    span = delivery_span(daily)
    given = {s.adset_id: s for s in (adset_settings(a) for a in (adsets or ()))}
    in_scope = sorted({r.adset_id for r in life + daily if r.adset_id})
    settings = {sid: given.get(sid) or AdSetSettings(adset_id=sid, settings_loaded=False) for sid in in_scope}
    statuses = ad_statuses or {}
    win_until = (until or cov.window_until) if since else until
    reach_rows = [
        r for r in (period_reach or ())
        if since and str(r.get("since")) == since and str(r.get("until")) == win_until
    ]
    ad_reach = {str(r.get("id")): r for r in reach_rows if r.get("level") == "ad"}
    scope_reach = next((dict(r) for r in reach_rows if r.get("level") == "account"), None)
    daily_acc: dict[str | None, list[float]] = defaultdict(lambda: [0.0, 0.0])
    if since:
        for r in daily:
            if _in_window(r, since, until):
                daily_acc[r.ad_id][0] += _f(r.impressions)
                daily_acc[r.ad_id][1] += _f(r.reach)
    ads = tuple(sorted(
        (
            replace(
                k,
                frequency_period=ratio((ad_reach.get(str(k.ad_id)) or {}).get("impressions"),
                                       (ad_reach.get(str(k.ad_id)) or {}).get("reach")),
                reach_period=(ad_reach.get(str(k.ad_id)) or {}).get("reach"),
                frequency_daily_avg=ratio(*daily_acc[k.ad_id]) if k.ad_id in daily_acc else None,
                label=labels.get(k.ad_id, k.label),
                first_delivery=span.get(k.ad_id, (None, None))[0],
                last_delivery=span.get(k.ad_id, (None, None))[1],
                attribution_setting=settings[k.adset_id].attribution_setting if k.adset_id in settings else None,
                effective_status=statuses.get(k.ad_id or ""),
            )
            for k in (ad_kpis(r, campaign_objectives=campaign_objectives, windows=windows, key_of=key_of)
                      for r in life)
        ),
        key=lambda a: -_f(a.spend),
    ))
    fat = tuple(fatigue(daily, baseline_days=fatigue_baseline_days, recent_days=fatigue_recent_days,
                        until=until, labels=labels, period_reach=period_reach))
    win_status = cov.status if since else "complete"
    return PropertyReport(
        property_code=code,
        window_since=since,
        window_until=until,
        ads=ads,
        objectives_lifetime=tuple(objective_rollup(life, campaign_objectives=campaign_objectives, windows=windows)),
        objectives_window=(
            tuple(window_funnel(daily, since, until, campaign_objectives=campaign_objectives,
                                windows=windows, coverage_status=win_status))
            if since else ()
        ),
        daily=tuple(daily_series(daily, since, (until or cov.window_until) if since else until,
                                 covered_since=cov.covered_since if since else None)),
        breakdowns=bds,
        fatigue=fat,
        pools=pools,
        scope_kind=scope_kind,
        scope_id=code if scope_kind == "property" else (str(scope_id) if scope_id else None),
        coverage=cov,
        adsets=settings,
        by_property=tuple(_by_property(life, campaign_objectives, key_of)),
        attribution_windows=windows,
        notes=tuple(_notes(cov=cov, has_window=bool(since), ads=ads, labels=labels, adsets=settings,
                           breakdowns=bds, fat=fat)),
        frequency_period=scope_reach,
    )


def build_property_report(
    lifetime_rows: Iterable[RowLike],
    daily_rows: Iterable[RowLike] = (),
    *,
    property_code: str | None = None,
    window_since: date | str | None = None,
    window_until: date | str | None = None,
    breakdown_rows: Mapping[str, Iterable[RowLike]] | None = None,
    adset_siblings: Mapping[str, Iterable[Any]] | None = None,
    campaign_objectives: Mapping[str, str] | None = None,
    history_since: date | str | None = None,
    adsets: Iterable[AdSet | Mapping[str, Any]] | None = None,
    ad_statuses: Mapping[str, str] | None = None,
    key_of: KeyExtractor | None = None,
    period_reach: Iterable[Mapping[str, Any]] | None = None,
) -> PropertyReport:
    """The property scope: rows cut to ads whose injected `key_of` equals `property_code`
    (no code = the rows as given; a code WITHOUT `key_of` is a ValueError). v1.1+ args are
    keyword-only with defaults (see `build_report`)."""
    return build_report(
        lifetime_rows, daily_rows,
        scope_kind="property" if property_code else "all",
        scope_id=property_code,
        window_since=window_since, window_until=window_until, history_since=history_since,
        breakdown_rows=breakdown_rows, adset_siblings=adset_siblings,
        campaign_objectives=campaign_objectives, adsets=adsets, ad_statuses=ad_statuses,
        key_of=key_of, period_reach=period_reach,
    )


def build_campaign_report(
    lifetime_rows: Iterable[RowLike],
    daily_rows: Iterable[RowLike] = (),
    *,
    campaign_id: str,
    window_since: date | str | None = None,
    window_until: date | str | None = None,
    history_since: date | str | None = None,
    breakdown_rows: Mapping[str, Iterable[RowLike]] | None = None,
    campaign_objectives: Mapping[str, str] | None = None,
    adsets: Iterable[AdSet | Mapping[str, Any]] | None = None,
    ad_statuses: Mapping[str, str] | None = None,
    key_of: KeyExtractor | None = None,
    period_reach: Iterable[Mapping[str, Any]] | None = None,
) -> PropertyReport:
    """The campaign scope: every ad of `campaign_id` (e.g. a shared traffic
    campaign spanning many properties; `by_property` splits it). Same engine,
    same contract; `pools` is empty (a property notion)."""
    if not campaign_id:
        raise ValueError("campaign_id is required")
    return build_report(
        lifetime_rows, daily_rows, scope_kind="campaign", scope_id=str(campaign_id),
        window_since=window_since, window_until=window_until, history_since=history_since,
        breakdown_rows=breakdown_rows, campaign_objectives=campaign_objectives,
        adsets=adsets, ad_statuses=ad_statuses, key_of=key_of, period_reach=period_reach,
    )


# ─── run-over-run diff ────────────────────────────────────────────────────

DIFF_AD_METRICS = ("spend", "form_leads", "cpl", "cpm", "link_ctr_pct", "hook_rate_pct", "hold_rate_pct")
DIFF_OBJECTIVE_METRICS = ("spend", "form_leads", "cpl", "cpm", "link_ctr_pct", "qualified", "cost_per_qualified")


def _metric(d: Mapping[str, Any] | None, key: str) -> float | None:
    if not d:
        return None
    if key in ("hook_rate_pct", "hold_rate_pct"):
        return (d.get("video") or {}).get(key)
    v = d.get(key)
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _delta(prev: float | None, cur: float | None) -> dict[str, float | None]:
    return {
        "previous": prev,
        "current": cur,
        "delta": (cur - prev) if prev is not None and cur is not None else None,
        "delta_pct": _change_pct(cur, prev),
    }


def _cov_status(rep: Mapping[str, Any]) -> str:
    """A report's window coverage status; v1 reports (no `coverage`) are
    `unknown`."""
    cov = rep.get("coverage")
    return (cov or {}).get("status") or "unknown"


def _ad_key(a: Mapping[str, Any]) -> str:
    return str(a.get("ad_id") or a.get("label") or a.get("ad_name"))


def diff_reports(previous: Mapping[str, Any], current: Mapping[str, Any]) -> dict[str, Any]:
    """Run-over-run diff of two `to_dict()` reports of the SAME scope (pure;
    the app persists runs and calls this, the skill compares by hand).

    - `ads`: per ad (by `ad_id`) the lifetime deltas of DIFF_AD_METRICS
      (`previous`, `current`, `delta`, `delta_pct`); `change` = `new` |
      `removed` | `continuing`. A lifetime `spend` delta is what the ad spent
      between the two runs.
    - `new_ads`, `removed_ads`, `paused_ads` (effective_status ACTIVE ->
      anything else, when both runs carry statuses), `stopped_delivering`
      (last_delivery unchanged although the current run reaches past it).
    - `objectives_lifetime` deltas always; `objectives_window` deltas only
      when BOTH windows are covered (`complete`/`partial`, flagged
      `partial`). A `not_loaded` window is never diffed as zero: its entries
      carry `comparable=False` + `reason`.
    """
    prev_scope, cur_scope = previous.get("scope"), current.get("scope")
    notes: list[dict[str, Any]] = []
    if prev_scope and cur_scope and prev_scope != cur_scope:
        notes.append({"code": "scope_mismatch", "message": f"previous scope {prev_scope} != current {cur_scope}"})
    p_ads = {_ad_key(a): a for a in previous.get("ads") or []}
    c_ads = {_ad_key(a): a for a in current.get("ads") or []}
    ads_out = []
    for key in sorted(set(p_ads) | set(c_ads), key=lambda k: -float((c_ads.get(k) or p_ads.get(k) or {}).get("spend") or 0)):
        p, c = p_ads.get(key), c_ads.get(key)
        ads_out.append({
            "ad_id": (c or p).get("ad_id"),
            "label": (c or p).get("label") or (c or p).get("ad_name"),
            "change": "new" if p is None else "removed" if c is None else "continuing",
            "deltas": {m: _delta(_metric(p, m), _metric(c, m)) for m in DIFF_AD_METRICS},
        })
    new_ads = sorted(k for k in c_ads if k not in p_ads)
    removed = sorted(k for k in p_ads if k not in c_ads)
    paused = sorted(
        k for k in set(p_ads) & set(c_ads)
        if (p_ads[k].get("effective_status") == "ACTIVE"
            and c_ads[k].get("effective_status") not in (None, "ACTIVE"))
    )
    cur_end = (current.get("coverage") or {}).get("window_until") or (current.get("window") or {}).get("until")
    stopped = sorted(
        k for k in set(p_ads) & set(c_ads)
        if p_ads[k].get("last_delivery") and p_ads[k].get("last_delivery") == c_ads[k].get("last_delivery")
        and cur_end and cur_end > p_ads[k]["last_delivery"]
    )

    def obj_diff(key: str, comparable: bool, reason: str | None, partial: bool) -> list[dict[str, Any]]:
        po = {o.get("objective"): o for o in previous.get(key) or []}
        co = {o.get("objective"): o for o in current.get(key) or []}
        out = []
        for obj in sorted(set(po) | set(co), key=str):
            row: dict[str, Any] = {"objective": obj, "comparable": comparable, "partial": partial}
            if comparable:
                row["deltas"] = {m: _delta(_metric(po.get(obj), m), _metric(co.get(obj), m))
                                 for m in DIFF_OBJECTIVE_METRICS}
            else:
                row["deltas"] = None
                row["reason"] = reason
            out.append(row)
        return out

    ps, cs = _cov_status(previous), _cov_status(current)
    has_windows = bool(previous.get("window")) and bool(current.get("window"))
    if not has_windows:
        w_ok, w_reason = False, "one of the runs has no window"
    elif "not_loaded" in (ps, cs):
        w_ok, w_reason = False, f"window not loaded (previous={ps}, current={cs}) - not diffed as zero"
    else:
        w_ok, w_reason = True, None
    w_partial = w_ok and (ps != "complete" or cs != "complete")
    if w_partial:
        notes.append({"code": "window_partial",
                      "message": f"window coverage previous={ps}, current={cs}: window deltas are lower bounds"})
    if not w_ok and has_windows:
        notes.append({"code": "window_not_comparable", "message": w_reason})
    return {
        "schema": DIFF_SCHEMA,
        "scope": cur_scope or prev_scope,
        "previous": {"window": previous.get("window"), "coverage_status": ps},
        "current": {"window": current.get("window"), "coverage_status": cs},
        "ads": ads_out,
        "new_ads": new_ads,
        "removed_ads": removed,
        "paused_ads": paused,
        "stopped_delivering": stopped,
        "objectives_lifetime": obj_diff("objectives_lifetime", True, None, False),
        "objectives_window": obj_diff("objectives_window", w_ok, w_reason, w_partial),
        "notes": notes,
    }


# ─── account report (the weekly brief) ────────────────────────────────────

ACCOUNT_SCHEMA = "noctus.meta-ads-account/v1"
ACCOUNT_DIFF_SCHEMA = "noctus.meta-ads-account-diff/v1"
#: The objective whose CPL is THE account CPL (spend of those ads / their form leads);
#: never blended with another objective.
LEADS_OBJECTIVE = "OUTCOME_LEADS"
#: Activity `event_type` marker of a status flip (`update_campaign_run_status`, `update_ad_run_status`, ...).
STATUS_EVENT_MARKER = "run_status"

# Flag thresholds (named so a consumer can quote the rule; echoed in `thresholds`).
CPL_RISE_PCT = 50.0                  # window CPL >= lifetime CPL by this many %
CPL_MIN_WINDOW_LEADS = 3             # window leads needed to trust the window CPL
CPL_MIN_LIFETIME_LEADS = 5           # lifetime leads needed to trust the lifetime CPL
CLICK_TO_LEAD_LOW_RATIO = 0.5        # click->lead <= this x the account median
CLICK_TO_LEAD_MIN_CLICKS = 100       # link clicks a property needs to be judged (and to enter the median)
CLICK_TO_LEAD_MIN_PROPERTIES = 3     # properties needed to have a median
ZERO_LEAD_DAYS = 3                   # trailing delivery days with spend and 0 leads
QUALIFIED_SHARE_HIGH_PCT = 90.0      # qualified / form leads >= this = CRM sends an early stage
QUALIFIED_MIN_LEADS = 5              # form leads needed to read the share
UNCODED_SPEND_SHARE_PCT = 1.0        # spend of ads without a ONE code >= this % of the total
FLAG_SEVERITIES = ("critical", "warning", "info")

ACCOUNT_THRESHOLDS: dict[str, float | int | str] = {
    "leads_objective": LEADS_OBJECTIVE,
    "cpl_rise_pct": CPL_RISE_PCT,
    "cpl_min_window_leads": CPL_MIN_WINDOW_LEADS,
    "cpl_min_lifetime_leads": CPL_MIN_LIFETIME_LEADS,
    "click_to_lead_low_ratio": CLICK_TO_LEAD_LOW_RATIO,
    "click_to_lead_min_clicks": CLICK_TO_LEAD_MIN_CLICKS,
    "click_to_lead_min_properties": CLICK_TO_LEAD_MIN_PROPERTIES,
    "zero_lead_days": ZERO_LEAD_DAYS,
    "qualified_share_high_pct": QUALIFIED_SHARE_HIGH_PCT,
    "qualified_min_leads": QUALIFIED_MIN_LEADS,
    "uncoded_spend_share_pct": UNCODED_SPEND_SHARE_PCT,
}

_FUNNEL_KEYS = (
    "objective", "ads", "spend", "impressions", "cpm", "link_clicks", "link_ctr_pct", "form_leads",
    "cpl", "click_to_lead_pct", "qualified", "cost_per_qualified", "qualified_share_pct",
)


def _brief(f: ObjectiveFunnel | None) -> dict[str, Any] | None:
    return {k: getattr(f, k) for k in _FUNNEL_KEYS} if f is not None else None


def _leads_funnel(funnels: Iterable[ObjectiveFunnel]) -> ObjectiveFunnel | None:
    return next((f for f in funnels if f.objective == LEADS_OBJECTIVE), None)


def _hook_pct(rows: Sequence[AdAnalyticsRow]) -> float | None:
    """Window 3 s hook: 3 s views / impressions over the rows that report video views at all."""
    vid = [r for r in rows if r.video.views_3s is not None]
    return pct(sum(_f(r.video.views_3s) for r in vid), sum(_f(r.impressions) for r in vid))


def _zero_lead_run(rows: Sequence[AdAnalyticsRow]) -> tuple[int, float]:
    """(delivery days, spend) since the last day with a lead, over daily `rows` (a day without
    spend is skipped, a day with a lead ends the run)."""
    by_day: dict[str, list[float]] = defaultdict(lambda: [0.0, 0.0])
    for r in rows:
        if r.date_start:
            by_day[r.date_start][0] += _f(r.spend)
            by_day[r.date_start][1] += form_leads(r)
    days, spend = 0, 0.0
    for d in sorted(by_day, reverse=True):
        s, leads = by_day[d]
        if leads > 0:
            break
        if s > 0:
            days, spend = days + 1, spend + s
    return days, spend


def _when(v: Any) -> str | None:
    if v is None:
        return None
    return v.isoformat() if hasattr(v, "isoformat") else str(v)


def _status_changes(
    activities: Iterable[Any], names: Mapping[str, str], since: str | None, until: str | None,
) -> list[dict[str, Any]]:
    """Status flips from the account change log, oldest first. Never carries the actor (a person)."""
    out = []
    for a in activities:
        etype = str(_get(a, "event_type") or "")
        if STATUS_EVENT_MARKER not in etype:
            continue
        at = _when(_get(a, "occurred_at"))
        if at is None or (since and at[:10] < since) or (until and at[:10] > until):
            continue
        oid = _get(a, "object_id")
        raw = _get(a, "raw") or {}
        out.append({
            "occurred_at": at,
            "object_level": _get(a, "object_level"),
            "object_id": oid,
            "object_name": names.get(str(oid)) or raw.get("object_name"),
            "event_type": etype,
            "old_value": _get(a, "old_value"),
            "new_value": _get(a, "new_value"),
        })
    return sorted(out, key=lambda c: (c["occurred_at"], str(c["object_id"]), c["event_type"]))


def _flag(code: str, severity: str, scope_kind: str, scope_id: str | None, message: str,
          numbers: Mapping[str, Any]) -> dict[str, Any]:
    return {"code": code, "severity": severity, "scope": {"kind": scope_kind, "id": scope_id},
            "message": message, "numbers": dict(numbers)}


def _account_flags(
    *, props: Sequence[Mapping[str, Any]], totals: Mapping[str, Any], uncoded: Mapping[str, Any],
    cov: Coverage, campaigns_total: int, active_campaigns: int | None, key_label: str = "property key",
) -> list[dict[str, Any]]:
    flags: list[dict[str, Any]] = []
    if campaigns_total and active_campaigns == 0:
        flags.append(_flag(
            "all_campaigns_paused", "critical", "account", None,
            "no campaign is ACTIVE now; nothing delivers until one is reactivated",
            {"campaigns_total": campaigns_total, "active_campaigns": 0},
        ))
    if cov.status != "complete":
        flags.append(_flag(
            "coverage_incomplete", "warning", "account", None,
            f"daily data covers the window {cov.status}: spend and leads are lower bounds",
            {"status": cov.status, "days_with_rows": cov.days_with_rows, "window_days": cov.window_days},
        ))
    lo = totals.get("leads_objective")
    if lo and lo["spend"] > 0 and lo["form_leads"] == 0:
        flags.append(_flag(
            "objective_without_leads", "warning", "account", LEADS_OBJECTIVE,
            f"{LEADS_OBJECTIVE} ads spent {lo['spend']:.2f} in the window and produced no form lead",
            {"spend": lo["spend"], "form_leads": 0, "link_clicks": lo["link_clicks"]},
        ))
    if lo and (lo.get("qualified_share_pct") or 0) >= QUALIFIED_SHARE_HIGH_PCT and lo["form_leads"] >= QUALIFIED_MIN_LEADS:
        flags.append(_flag(
            "qualified_share_high", "info", "account", LEADS_OBJECTIVE,
            f"qualified leads are {lo['qualified_share_pct']:.0f}% of form leads: the CRM is probably sending an early stage",
            {"qualified": lo["qualified"], "form_leads": lo["form_leads"],
             "qualified_share_pct": lo["qualified_share_pct"]},
        ))
    if uncoded["spend"] > 0 and (uncoded["share_pct"] or 0) >= UNCODED_SPEND_SHARE_PCT:
        flags.append(_flag(
            "uncoded_spend", "warning", "account", None,
            f"{len(uncoded['ads'])} ad(s) without a {key_label} spent {uncoded['spend']:.2f} "
            f"({uncoded['share_pct']:.1f}% of the total): their results belong to no property",
            {"spend": uncoded["spend"], "share_pct": uncoded["share_pct"], "ads": len(uncoded["ads"]),
             "form_leads": uncoded["form_leads"]},
        ))
    rated = [p for p in props if p["link_clicks"] and p["link_clicks"] >= CLICK_TO_LEAD_MIN_CLICKS
             and p["click_to_lead_pct"] is not None]
    median = (statistics.median(p["click_to_lead_pct"] for p in rated)
              if len(rated) >= CLICK_TO_LEAD_MIN_PROPERTIES else None)
    for p in props:
        code = p["property_code"]
        lo_w, lo_l = p["leads_objective"], p["lifetime_leads_objective"]
        if lo_w and lo_l and p["cpl"] and p["lifetime_cpl"] and p["form_leads"] >= CPL_MIN_WINDOW_LEADS \
                and lo_l["form_leads"] >= CPL_MIN_LIFETIME_LEADS:
            rise = _change_pct(p["cpl"], p["lifetime_cpl"])
            if rise is not None and rise >= CPL_RISE_PCT:
                flags.append(_flag(
                    "cpl_up_vs_lifetime", "warning", "property", code,
                    f"{code}: window CPL {p['cpl']:.2f} is {rise:.0f}% above its lifetime CPL {p['lifetime_cpl']:.2f}",
                    {"cpl": p["cpl"], "lifetime_cpl": p["lifetime_cpl"], "change_pct": rise,
                     "window_leads": p["form_leads"], "lifetime_leads": lo_l["form_leads"],
                     "window_spend": lo_w["spend"]},
                ))
        if median and p in rated and p["click_to_lead_pct"] <= CLICK_TO_LEAD_LOW_RATIO * median:
            flags.append(_flag(
                "click_to_lead_low", "warning", "property", code,
                f"{code}: click->lead {p['click_to_lead_pct']:.2f}% is far below the account median {median:.2f}%",
                {"click_to_lead_pct": p["click_to_lead_pct"], "account_median_pct": median,
                 "link_clicks": p["link_clicks"], "form_leads": p["form_leads"], "properties_in_median": len(rated)},
            ))
        if p["zero_lead_days"] >= ZERO_LEAD_DAYS:
            flags.append(_flag(
                "spend_without_leads", "warning", "property", code,
                f"{code}: {p['zero_lead_days']} delivery day(s) in a row with spend {p['zero_lead_spend']:.2f} and no lead",
                {"days": p["zero_lead_days"], "spend": p["zero_lead_spend"], "window_leads": p["form_leads"]},
            ))
        if lo_w and (lo_w.get("qualified_share_pct") or 0) >= QUALIFIED_SHARE_HIGH_PCT \
                and lo_w["form_leads"] >= QUALIFIED_MIN_LEADS:
            flags.append(_flag(
                "qualified_share_high", "info", "property", code,
                f"{code}: qualified leads are {lo_w['qualified_share_pct']:.0f}% of form leads: the CRM is probably sending an early stage",
                {"qualified": lo_w["qualified"], "form_leads": lo_w["form_leads"],
                 "qualified_share_pct": lo_w["qualified_share_pct"]},
            ))
    order = {s: i for i, s in enumerate(FLAG_SEVERITIES)}
    return sorted(flags, key=lambda f: (order[f["severity"]], f["code"], str(f["scope"]["id"])))


def build_account_report(
    lifetime_rows: Iterable[RowLike],
    daily_rows: Iterable[RowLike] = (),
    *,
    window_since: date | str,
    window_until: date | str | None = None,
    history_since: date | str | None = None,
    campaign_objectives: Mapping[str, str] | None = None,
    campaigns: Iterable[Mapping[str, Any]] | None = None,
    activities: Iterable[Any] = (),
    object_names: Mapping[str, str] | None = None,
    key_of: KeyExtractor,
    key_label: str = "property key",
) -> dict[str, Any]:
    """The account-level weekly brief (`noctus.meta-ads-account/v1`) over EVERY ad of the account.

    Same numbers as the per-property reports by construction: each property row is the
    `window_funnel` / `objective_rollup` / `coverage` of ITS ads (the helpers `build_report` uses).
    Never blends objectives: spend is summed across objectives, every rate belongs to ONE objective;
    the headline CPL is the `LEADS_OBJECTIVE` ads' spend / their form leads.

    Inputs: Graph-shaped lifetime + daily ad rows (daily rows of the window at least);
    `campaigns` = `[{id, name, objective, effective_status}]` (the current state: active count, the
    all-paused flag); `activities` = account change log (`AdActivity` or its dict); `object_names` =
    `{object_id: name}` for the change log. Contract::

        {"schema", "window": {since, until}, "coverage": Coverage, "attribution_windows",
         "thresholds": ACCOUNT_THRESHOLDS,
         "totals": {"spend", "impressions", "link_clicks", "form_leads",      # all objectives, summed
                    "by_objective": [funnel], "leads_objective": funnel | null,
                    "lifetime_leads_objective": funnel | null,
                    "properties": n, "campaigns": n | null, "active_campaigns": n | null},
         "properties": [{"property_code", "ads", "spend", "last_delivery",   # spend = all objectives
                         "objectives": [funnel], "leads_objective": funnel | null,
                         "lifetime_leads_objective": funnel | null,
                         # headline = the leads-objective funnel (null without one):
                         "form_leads", "cpl", "lifetime_cpl", "link_clicks", "link_ctr_pct",
                         "click_to_lead_pct", "cpm", "qualified_share_pct",
                         "hook_3s_pct",                    # window, ads reporting video views
                         "coverage_status", "zero_lead_days", "zero_lead_spend"}],
         "uncoded": {"spend", "share_pct", "form_leads", "ads": [{ad_id, ad_name, campaign_name,
                     objective, spend, form_leads}]},
         "daily": [DayPoint], "campaigns": [{id, name, objective, effective_status}],
         "status_changes": [{occurred_at, object_level, object_id, object_name, event_type,
                             old_value, new_value}],      # no actor
         "flags": [{code, severity, scope: {kind, id}, message, numbers}]}

    `funnel` = `ObjectiveFunnel` reduced to objective/ads/spend/impressions/cpm/link_clicks/
    link_ctr_pct/form_leads/cpl/click_to_lead_pct/qualified/cost_per_qualified/qualified_share_pct.
    Flags (thresholds above) always cite the numbers and sample they used.

    `key_of` (REQUIRED, no default) = the injected grouping key: it decides which ads form a
    "property" row and which are `uncoded`. `key_label` only words the `uncoded_spend` message
    (e.g. `"ONE code"`)."""
    since, until = _iso(window_since), _iso(window_until)
    if since is None:
        raise ValueError("window_since is required")
    life = as_rows(lifetime_rows)
    daily = as_rows(daily_rows)
    cov = coverage(daily, window_since=since, window_until=until, history_since=history_since)
    until = until or cov.window_until
    windows = attribution_windows_seen(life + daily)
    win = [r for r in daily if _in_window(r, since, until)]

    def funnels(rows: list[AdAnalyticsRow]) -> list[ObjectiveFunnel]:
        return window_funnel(rows, since, until, campaign_objectives=campaign_objectives,
                             windows=windows, coverage_status=cov.status)

    by_code: dict[str | None, dict[str, list[AdAnalyticsRow]]] = defaultdict(lambda: {"life": [], "win": []})
    for r in life:
        by_code[_row_key(key_of, r)]["life"].append(r)
    for r in win:
        by_code[_row_key(key_of, r)]["win"].append(r)

    props: list[dict[str, Any]] = []
    for code, g in by_code.items():
        if code is None:
            continue
        fs = funnels(g["win"])
        lead_f = _leads_funnel(fs)
        life_f = _leads_funnel(objective_rollup(g["life"], campaign_objectives=campaign_objectives, windows=windows))
        pcov = coverage(g["win"], window_since=since, window_until=until, history_since=history_since)
        zl_days, zl_spend = _zero_lead_run([r for r in g["win"]
                                            if _objective(r, campaign_objectives) == LEADS_OBJECTIVE])
        dates = sorted(r.date_start for r in g["win"] if _f(r.spend) > 0 and r.date_start)
        props.append({
            "property_code": code,
            "ads": len({r.ad_id for r in g["life"] or g["win"]}),
            "spend": sum(f.spend for f in fs),
            "last_delivery": dates[-1] if dates else None,
            "objectives": [_brief(f) for f in fs],
            "leads_objective": _brief(lead_f),
            "lifetime_leads_objective": _brief(life_f),
            "form_leads": lead_f.form_leads if lead_f else None,
            "cpl": lead_f.cpl if lead_f else None,
            "lifetime_cpl": life_f.cpl if life_f else None,
            "link_clicks": lead_f.link_clicks if lead_f else None,
            "link_ctr_pct": lead_f.link_ctr_pct if lead_f else None,
            "click_to_lead_pct": lead_f.click_to_lead_pct if lead_f else None,
            "cpm": lead_f.cpm if lead_f else None,
            "qualified_share_pct": lead_f.qualified_share_pct if lead_f else None,
            "hook_3s_pct": _hook_pct([r for r in g["win"] if _f(r.spend) > 0]),
            "coverage_status": pcov.status if win else cov.status,
            "zero_lead_days": zl_days,
            "zero_lead_spend": zl_spend,
        })
    props.sort(key=lambda p: (-p["spend"], p["property_code"]))

    all_f = funnels(win)
    lead_all = _leads_funnel(all_f)
    life_all = _leads_funnel(objective_rollup(life, campaign_objectives=campaign_objectives, windows=windows))
    total_spend = sum(f.spend for f in all_f)

    ugroup = by_code.get(None, {"life": [], "win": []})
    ads: dict[str, dict[str, Any]] = {}
    for r in ugroup["win"]:
        a = ads.setdefault(r.ad_id or "?", {
            "ad_id": r.ad_id, "ad_name": r.ad_name, "campaign_name": r.campaign_name,
            "objective": _objective(r, campaign_objectives), "spend": 0.0, "form_leads": 0.0})
        a["spend"] += _f(r.spend)
        a["form_leads"] += form_leads(r)
    unc_ads = sorted((a for a in ads.values() if a["spend"] > 0), key=lambda a: (-a["spend"], str(a["ad_id"])))
    unc_spend = sum(a["spend"] for a in unc_ads)
    uncoded = {"spend": unc_spend, "share_pct": pct(unc_spend, total_spend),
               "form_leads": sum(a["form_leads"] for a in unc_ads), "ads": unc_ads}

    camps = [{"id": c.get("id"), "name": c.get("name"), "objective": c.get("objective"),
              "effective_status": c.get("effective_status")} for c in (campaigns or ())]
    camps.sort(key=lambda c: (str(c["name"]), str(c["id"])))
    active = sum(1 for c in camps if c["effective_status"] == "ACTIVE") if campaigns is not None else None
    names = {**{str(c["id"]): c["name"] for c in camps if c["name"]}, **(object_names or {})}
    totals = {
        "spend": total_spend,
        "impressions": sum(f.impressions for f in all_f),
        "link_clicks": sum(f.link_clicks for f in all_f),
        "form_leads": sum(f.form_leads for f in all_f),
        "by_objective": [_brief(f) for f in all_f],
        "leads_objective": _brief(lead_all),
        "lifetime_leads_objective": _brief(life_all),
        "properties": len(props),
        "campaigns": len(camps) if campaigns is not None else None,
        "active_campaigns": active,
    }
    return {
        "schema": ACCOUNT_SCHEMA,
        "window": {"since": since, "until": until},
        "coverage": cov.to_dict(),
        "attribution_windows": list(windows),
        "thresholds": dict(ACCOUNT_THRESHOLDS),
        "totals": totals,
        "properties": props,
        "uncoded": uncoded,
        "daily": [d.to_dict() for d in daily_series(win, since, until, covered_since=cov.covered_since)],
        "campaigns": camps,
        "status_changes": _status_changes(activities, names, since, until),
        "flags": _account_flags(props=props, totals=totals, uncoded=uncoded, cov=cov,
                                campaigns_total=len(camps), active_campaigns=active, key_label=key_label),
    }


DIFF_ACCOUNT_PROPERTY_METRICS = ("spend", "form_leads", "cpl", "link_ctr_pct", "click_to_lead_pct", "cpm", "hook_3s_pct")
DIFF_ACCOUNT_TOTAL_METRICS = ("spend", "form_leads", "link_clicks", "active_campaigns")


def _flag_key(f: Mapping[str, Any]) -> tuple[str, str, str]:
    s = f.get("scope") or {}
    return str(f.get("code")), str(s.get("kind")), str(s.get("id"))


def diff_account_reports(previous: Mapping[str, Any], current: Mapping[str, Any]) -> dict[str, Any]:
    """Run-over-run diff of two `build_account_report` dicts (`noctus.meta-ads-account-diff/v1`).

    Windows of different length are diffed but flagged (`window_length_differs`: totals scale
    with the days). A `not_loaded` window is never diffed as zero (`comparable=False` + reason).
    `properties`: per code `change` new | removed | continuing + the deltas of
    DIFF_ACCOUNT_PROPERTY_METRICS; `totals`: DIFF_ACCOUNT_TOTAL_METRICS + the leads-objective CPL;
    `new_flags` / `resolved_flags` by (code, scope); `campaign_status_changes` = the current run's
    status flips (the history is the window's, not a delta)."""
    ps, cs = _cov_status(previous), _cov_status(current)
    notes: list[dict[str, Any]] = []
    comparable, reason = True, None
    if "not_loaded" in (ps, cs):
        comparable, reason = False, f"window not loaded (previous={ps}, current={cs}) - not diffed as zero"
        notes.append({"code": "window_not_comparable", "message": reason})
    elif "partial" in (ps, cs):
        notes.append({"code": "window_partial",
                      "message": f"window coverage previous={ps}, current={cs}: deltas are lower bounds"})

    def span(r: Mapping[str, Any]) -> int | None:
        w = r.get("window") or {}
        try:
            return (date.fromisoformat(w["until"]) - date.fromisoformat(w["since"])).days + 1
        except (KeyError, TypeError, ValueError):
            return None

    lp, lc = span(previous), span(current)
    if lp != lc:
        notes.append({"code": "window_length_differs",
                      "message": f"previous window {lp} day(s), current {lc}: compare rates, not sums"})

    pt, ct = previous.get("totals") or {}, current.get("totals") or {}
    totals: dict[str, Any] = {m: (_delta(_metric(pt, m), _metric(ct, m)) if comparable else None)
                              for m in DIFF_ACCOUNT_TOTAL_METRICS}
    totals["leads_objective_cpl"] = (
        _delta(_metric(pt.get("leads_objective"), "cpl"), _metric(ct.get("leads_objective"), "cpl"))
        if comparable else None)
    pp = {p["property_code"]: p for p in previous.get("properties") or []}
    cp = {p["property_code"]: p for p in current.get("properties") or []}
    props = []
    for code in sorted(set(pp) | set(cp), key=lambda k: -float((cp.get(k) or pp.get(k) or {}).get("spend") or 0)):
        p, c = pp.get(code), cp.get(code)
        props.append({
            "property_code": code,
            "change": "new" if p is None else "removed" if c is None else "continuing",
            "comparable": comparable,
            "deltas": ({m: _delta(_metric(p, m), _metric(c, m)) for m in DIFF_ACCOUNT_PROPERTY_METRICS}
                       if comparable else None),
        })
    pf = {_flag_key(f): f for f in previous.get("flags") or []}
    cf = {_flag_key(f): f for f in current.get("flags") or []}
    return {
        "schema": ACCOUNT_DIFF_SCHEMA,
        "previous": {"window": previous.get("window"), "coverage_status": ps},
        "current": {"window": current.get("window"), "coverage_status": cs},
        "comparable": comparable,
        "reason": reason,
        "totals": totals,
        "properties": props,
        "new_flags": [cf[k] for k in sorted(set(cf) - set(pf))],
        "resolved_flags": [pf[k] for k in sorted(set(pf) - set(cf))],
        "campaign_status_changes": [c for c in current.get("status_changes") or []
                                    if str(c.get("object_level") or "").lower().startswith("campaign")],
        "notes": notes,
    }


__all__ = [
    "diff_account_reports",
    "build_account_report",
    "LEADS_OBJECTIVE",
    "ACCOUNT_THRESHOLDS",
    "ACCOUNT_SCHEMA",
    "ACCOUNT_DIFF_SCHEMA",
    "AdKpis",
    "AdRef",
    "AdSetSettings",
    "BreakdownBucket",
    "COVERAGE_STATUSES",
    "CURVE_BUCKET_LABELS",
    "CURVE_POINTS",
    "Coverage",
    "KeyExtractor",
    "RegexKey",
    "DIFF_SCHEMA",
    "DayPoint",
    "FATIGUE_SIGNALS",
    "FatigueReport",
    "LEAD_ACTION",
    "ObjectiveFunnel",
    "Period",
    "PoolStatus",
    "PropertyReport",
    "QUALIFIED_INDICATOR_PREFIX",
    "SCHEMA",
    "UNAVAILABLE_REASONS",
    "VideoKpis",
    "ad_kpis",
    "adset_settings",
    "as_row",
    "as_rows",
    "attribution_windows_seen",
    "breakdown_aggregate",
    "build_campaign_report",
    "build_property_report",
    "build_report",
    "coverage",
    "curve_points",
    "daily_series",
    "delivery_span",
    "diff_reports",
    "fatigue",
    "filter_property_rows",
    "form_leads",
    "form_leads_by_window",
    "objective_rollup",
    "key_extractor_from_regex",
    "pct",
    "pool_status",
    "qualified",
    "ratio",
    "unique_labels",
    "video_kpis",
    "window_funnel",
]
