"""Meta Ads console — sync service (W2.2/W2.3). Idempotent upserts from
``noctusai_lib.integrations.meta`` into the ``social_wiring`` schema's
four ``ads_*`` tables (migration ``030_meta_ads.sql``).

Zero Graph HTTP here — every Meta call goes through the injected
``adapter: MetaAdapter`` (Fake in tests, ``MetaOAuthAdapter`` in
production via ``app.services.meta.get_meta_adapter``). This module is
pure orchestration + the DB write shape.

No-silent-error contract (roadmap Anti-goals / CLAUDE.md § no-silent-
errors): a ``MetaGraphError`` (e.g. ``ads_read`` not yet granted,
Graph-side throttling) is NEVER caught here — it propagates to the
caller (the router's ``handle_meta_graph_error`` uniform gate, or the
scheduler's per-org warning-log-and-continue). A sync that silently
writes nothing on a Graph failure is exactly the failure mode this
initiative exists to prevent.

DI seam: ``AdsSyncService(admin_supabase=...)`` — same Class-B
constructor-injection shape as
``app.modules.youtube.services.snapshot_service.SnapshotService``
(``KB § PATTERNS/backend/di-test-seam.md``). Tests inject a fake
Supabase-shaped admin client; production code passes the real
``get_admin_client()``.
"""
from __future__ import annotations

import calendar
import hashlib
import json
import logging
from dataclasses import asdict
from datetime import date, datetime, timedelta, timezone
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo

from noctusai_lib.integrations.meta import (
    Ad,
    AdAccount,
    AdActivity,
    AdCampaign,
    AdInsightsSeries,
    AdSet,
    MetaAdapter,
)
from app.modules.meta_ads.services.ad_keys import property_code as parse_property_code
from noctusai_lib.integrations.meta.types import AdAnalyticsRow
from noctusai_lib.integrations.rate_limit import RetryLater
from noctusai_lib.integrations.persistence import iter_paged_rows

from app.modules.meta_ads.services.history_coverage import (
    DayRange,
    chunked,
    covered_ranges,
    history_since,
    missing_ranges,
)
from app.modules.meta_ads.services.money import (
    cents_from_major_unit_float,
    cents_from_minor_unit_string,
    safe_int,
)

logger = logging.getLogger(__name__)

_SCHEMA = "social_wiring"

#: Ad-level daily insights: every run re-pulls this many trailing days (today
#: included) because Meta's attribution windows keep moving the numbers of the
#: last days; the upsert on (org, object, date, breakdown) makes the re-pull
#: idempotent.
AD_INSIGHTS_RESYNC_DAYS = 3
#: Ad-level history kept guaranteed (account-wide), filled progressively from the
#: ``ads_history_loads`` ledger until every one of these days is loaded.
AD_BACKFILL_DAYS = 90
#: Backfill window per Graph call. Prod 2026-12-02: an account-level level=ad
#: 10-day call on the pilot account (~600 ads) timed out at Graph on every run,
#: so the calls are smaller. Quota (development_access tier) is
#: 600 + 400 x active ads per account per hour; a full 90-day backfill is
#: ceil(90 / 5) = 18 insights calls + ceil(delivered ads / LIFETIME_BATCH)
#: lifetime calls, far below even the 600 floor. The seed transport paces on
#: the `meta` bucket and backs off on throttle codes.
AD_BACKFILL_CHUNK_DAYS = 5
#: Backfill calls per daily run (twice a day): 6 x 5 = 30 days a run, so the
#: 90 days land in 3 runs and a slow Graph day costs at most this many calls.
AD_BACKFILL_MAX_CHUNKS_PER_RUN = 6
#: Graph calls per run of the one-off lifetime backfill: below the dev-tier ad-account-score budget
#: (60 reads per ~300 s), so a scheduled run never walks into the 300 s block on its own.
LIFETIME_BACKFILL_MAX_CALLS_PER_RUN = 50
#: Days per ad-filtered daily call of the lifetime backfill (a batch of <= LIFETIME_BATCH ads).
LIFETIME_BACKFILL_DAILY_CHUNK_DAYS = 31
#: Ad ids per lifetime pull (`ad.id IN [...]`), keeping the filter URL short.
LIFETIME_BATCH = 50
#: `MetaOAuthAdapter.ad_account_insights` stops after 50 pages of 500 rows
#: without saying so. A pull that returns this many rows may be truncated, so
#: it is refused (raised), never persisted as if complete.
AD_INSIGHTS_ROW_CEILING = 50 * 500
#: Object ids per IN() batch when marking missing objects.
_MARK_BATCH = 100


#: Unique-reach step (migration 389): closed weeks (Fri -> Thu, ad-account timezone) kept, and the Graph calls
#: one run may spend on it (partial week + missing closed weeks), far below the 60-reads/300 s dev-tier budget.
PERIOD_REACH_WEEKS = 4
PERIOD_REACH_MAX_CALLS_PER_RUN = 6
#: Thursday (`date.weekday()`): the last day of the Friday -> Thursday week.
_WEEK_END_WEEKDAY = 3
#: Attributes whose change makes a new `ads_object_observations` row (migration 388).
_OBSERVED = (
    "parent_id", "name", "status", "effective_status", "daily_budget_cents", "lifetime_budget_cents",
    "bid_strategy", "optimization_goal", "attribution_setting", "creative_id", "video_id",
)


def closed_weeks(now: datetime, timezone_name: str, count: int) -> list[tuple[date, date]]:
    """The last ``count`` CLOSED Friday -> Thursday weeks (newest first) as of ``now`` in the ad account's
    timezone. A week closes when the local day after its Thursday begins."""
    today = now.astimezone(ZoneInfo(timezone_name)).date()
    delta = (today.weekday() - _WEEK_END_WEEKDAY) % 7 or 7
    last_end = today - timedelta(days=delta)
    return [(last_end - timedelta(days=7 * i + 6), last_end - timedelta(days=7 * i)) for i in range(count)]


def observation_hash(attrs: dict[str, Any]) -> str:
    """sha256 of the observed attribute set (stable key order): equal hash = nothing changed."""
    payload = {k: attrs.get(k) for k in _OBSERVED}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()


def _video_id(spec: dict[str, Any] | None) -> str | None:
    """Video id of an ad creative's object story spec, when the listing already carried one."""
    spec = spec or {}
    vid = (spec.get("video_data") or {}).get("video_id") or (spec.get("link_data") or {}).get("video_id")
    return str(vid) if vid else None


def _attribution_setting(aset: AdSet) -> str | None:
    parts = [f"{a.event_type}:{a.window_days}" for a in (aset.attribution_spec or ())]
    return ",".join(parts) or None


def _raw(obj: Any) -> dict[str, Any]:
    """`asdict` made JSON-safe for the `raw` jsonb column: the seed `AdSet`
    carries datetimes (`learning_stage.last_significant_edit`) since v1.1;
    they go as ISO strings."""
    return json.loads(json.dumps(asdict(obj), default=lambda v: v.isoformat() if hasattr(v, "isoformat") else str(v)))
#: Rows per multi-row upsert request.
_UPSERT_BATCH = 500


class _RunStopped(Exception):
    """Internal: the lifetime backfill hit its call budget mid-batch."""


class AdsSyncServiceError(Exception):
    """Raised on an unrecoverable sync failure (never used to swallow a
    ``MetaGraphError`` — that always propagates verbatim; this wraps
    non-Graph failures, e.g. an admin-client write error, with context
    the caller can log)."""


def _bare_account_id(ad_account_id: str) -> str:
    return ad_account_id[4:] if ad_account_id.startswith("act_") else ad_account_id


def _acct_prefixed(ad_account_id: str) -> str:
    return (
        ad_account_id
        if ad_account_id.startswith("act_")
        else f"act_{ad_account_id}"
    )


def _breakdown_key(breakdown: dict[str, Any]) -> str | None:
    """Render a requested-breakdown dimension map to the ``breakdown_key``
    string column (e.g. ``{"publisher_platform": "instagram"}`` →
    ``"publisher_platform=instagram"``). Empty/absent breakdown → ``None``
    (the unbroken-total row) — see the migration's ``breakdown_key_norm``
    generated column for how the NULL case dedupes under the UNIQUE
    constraint."""
    if not breakdown:
        return None
    return ",".join(f"{k}={v}" for k, v in sorted(breakdown.items()))


def _monthly_chunks(today: date, months: int) -> list[tuple[date, date]]:
    """Split ``[today - months calendar-months, today]`` into ``months``
    consecutive (since, until) windows, oldest first — calendar-month
    arithmetic (not a fixed 30-day stride) so boundaries land on sensible
    dates. Chunking (rather than one 12-month ``time_increment=1`` pull)
    keeps each Graph round-trip bounded and spreads rate-limit exposure
    (Graph code 17/613 = throttling — roadmap O4) across N calls."""
    boundaries = [today]
    cursor = today
    for _ in range(months):
        cursor = _shift_months(cursor, -1)
        boundaries.append(cursor)
    boundaries.reverse()  # oldest -> newest
    return [
        (boundaries[i], boundaries[i + 1]) for i in range(len(boundaries) - 1)
    ]


def _shift_months(d: date, delta: int) -> date:
    month_index = d.month - 1 + delta
    year = d.year + month_index // 12
    month = month_index % 12 + 1
    day = min(d.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


class AdsSyncService:
    """Per-call sync worker. Admin client used for ALL writes (service
    role) — same convention as ``YouTube``'s ``SnapshotService``."""

    def __init__(self, *, admin_supabase: Any, row_ceiling: int = AD_INSIGHTS_ROW_CEILING) -> None:
        self._admin = admin_supabase
        #: Seam: the insights row count treated as "possibly truncated".
        self._row_ceiling = row_ceiling
        # Bound once: a schema-scoped client is stateless request shaping in
        # production, and `MockSupabaseClient.schema()` returns a fresh, empty
        # wrapper per call (see `app.dependencies.get_scoped_admin_client`).
        self._sw = admin_supabase.schema(_SCHEMA)

    # ─── W2.2 — hierarchy + account sync ───────────────────────────────

    def sync_accounts(self, *, org_id: UUID, adapter: MetaAdapter) -> int:
        """``list_ad_accounts`` → upsert ``ads_accounts``. Returns the
        count of accounts upserted."""
        accounts = adapter.list_ad_accounts()
        now_iso = datetime.now(timezone.utc).isoformat()
        count = 0
        for acct in accounts:
            row = self._account_row(acct, org_id=org_id, synced_at=now_iso)
            (
                self._sw
                .table("ads_accounts")
                .upsert(row, on_conflict="org_id,act_id")
                .execute()
            )
            count += 1
        return count

    def sync_hierarchy(
        self,
        *,
        org_id: UUID,
        adapter: MetaAdapter,
        ad_account_id: str,
    ) -> dict[str, int]:
        """Upsert the whole ``ads_objects`` hierarchy (campaigns, ad sets,
        ads) on EVERY call, refreshing existing rows in place
        (``on_conflict=org_id,object_id`` + a new ``synced_at``).

        Rate-limit shape: ONE paged account-level listing per level
        (``act_<id>/campaigns``, ``act_<id>/adsets``, ``act_<id>/ads``
        with the creative expanded inline), so the cost is
        O(rows / page size) Graph calls. The pre-2026-11-26 code walked
        campaign -> ad set -> ad (O(campaigns x adsets) calls), tripped
        Meta's user-level rate limit on 2026-07-23, and was then switched
        to campaigns-only by default. That left the ad set and ad rows
        frozen at the July backfill while Meta kept adding ads.

        Parent ids come from the objects themselves (``AdSet.campaign_id``,
        ``Ad.adset_id``). A ``MetaGraphError`` propagates (no-silent-error
        contract, module docstring). Returns per-level upsert counts plus
        ``observations``: the structure-history rows appended this run (0 =
        nothing changed), so the run log can tell "unchanged" from "broken"."""
        acct = _acct_prefixed(ad_account_id)
        now_iso = datetime.now(timezone.utc).isoformat()
        counts = {"campaigns": 0, "adsets": 0, "ads": 0, "observations": 0}

        campaigns = adapter.list_ad_campaigns(ad_account_id)
        counts["observations"] += self._record_observations(org_id=org_id, observed_at=now_iso, observations=[
            {"object_id": c.id, "level": "campaign", "parent_id": None, "name": c.name, "status": c.status,
             "effective_status": c.effective_status, "daily_budget_cents": c.daily_budget,
             "lifetime_budget_cents": c.lifetime_budget}
            for c in campaigns
        ])
        counts["campaigns"] = self._upsert_objects([
            self._campaign_row(camp, org_id=org_id, act_id=acct, synced_at=now_iso)
            for camp in campaigns
        ])
        # The seed listings page to completion or raise MetaPagingTruncated
        # (a MetaGraphError, propagated) - a returned listing is complete, so
        # marking missing from it is safe (2026-12-02, was a page ceiling).
        counts["campaigns_missing"] = self._mark_missing(
            org_id=org_id, act_id=acct, level="campaign",
            seen={c.id for c in campaigns}, now_iso=now_iso,
        )

        adsets = adapter.list_ad_sets(ad_account_id)
        counts["observations"] += self._record_observations(org_id=org_id, observed_at=now_iso, observations=[
            {"object_id": a.id, "level": "adset", "parent_id": a.campaign_id, "name": a.name, "status": a.status,
             "effective_status": a.effective_status, "daily_budget_cents": a.daily_budget,
             "lifetime_budget_cents": a.lifetime_budget, "bid_strategy": a.bid_strategy,
             "optimization_goal": a.optimization_goal, "attribution_setting": _attribution_setting(a)}
            for a in adsets
        ])
        counts["adsets"] = self._upsert_objects([
            self._adset_row(
                aset, org_id=org_id, act_id=acct,
                parent_id=aset.campaign_id, synced_at=now_iso,
            )
            for aset in adsets
        ])
        counts["adsets_missing"] = self._mark_missing(
            org_id=org_id, act_id=acct, level="adset",
            seen={a.id for a in adsets}, now_iso=now_iso,
        )

        ads = adapter.list_ads(ad_account_id)
        counts["observations"] += self._record_observations(org_id=org_id, observed_at=now_iso, observations=[
            {"object_id": a.id, "level": "ad", "parent_id": a.adset_id, "name": a.name, "status": a.status,
             "effective_status": a.effective_status, "creative_id": a.creative_id,
             "video_id": _video_id(a.creative_object_story_spec)}
            for a in ads
        ])
        counts["ads"] = self._upsert_objects([
            self._ad_row(
                ad, org_id=org_id, act_id=acct,
                parent_id=ad.adset_id, synced_at=now_iso,
            )
            for ad in ads
        ])
        counts["ads_missing"] = self._mark_missing(
            org_id=org_id, act_id=acct, level="ad",
            seen={a.id for a in ads}, now_iso=now_iso,
        )

        return counts

    def _mark_missing(
        self, *, org_id: UUID, act_id: str, level: str, seen: set[str], now_iso: str
    ) -> int:
        """Stamp ``missing_since`` on the stored ``level`` objects of ``act_id``
        that the (complete) listing no longer returned. Marked, never deleted:
        their insight history stays joinable, and a later listing that returns
        them again clears the mark (every upserted object row carries
        ``missing_since=None``). Returns how many were newly marked."""
        stored = iter_paged_rows(
            lambda start, end: (
                self._sw.table("ads_objects")
                .select("id,object_id")
                .eq("org_id", str(org_id))
                .eq("level", level)
                .eq("act_id", act_id)
                .is_("missing_since", "null")
                .order("id")
                .range(start, end)
                .execute()
                .data
            ),
            label=f"ads_objects[{level}] of {act_id}",
        )
        gone = sorted({r["object_id"] for r in stored} - seen)
        for i in range(0, len(gone), _MARK_BATCH):
            (
                self._sw.table("ads_objects")
                .update({"missing_since": now_iso})
                .eq("org_id", str(org_id))
                .in_("object_id", gone[i:i + _MARK_BATCH])
                .execute()
            )
        if gone:
            logger.info(
                "ads sync: %d %s object(s) of %s no longer returned by Meta - "
                "marked missing_since=%s", len(gone), level, act_id, now_iso,
            )
        return len(gone)

    # ─── W2.2/W2.3 — insight snapshots ──────────────────────────────────

    def snapshot_campaign_insights(
        self,
        *,
        org_id: UUID,
        adapter: MetaAdapter,
        ad_account_id: str,
        since: date,
        until: date,
        time_increment: int | str = 1,
    ) -> int:
        """``ad_insights_series`` at CAMPAIGN level with
        ``time_increment=1`` (one row per campaign per day) → upsert
        ``ads_insight_snapshots``. This is both the daily-going-forward
        path (``since=yesterday, until=today``) and the per-chunk
        backfill path (``backfill_campaign_insights`` below)."""
        campaigns = adapter.list_ad_campaigns(ad_account_id)
        count = 0
        for camp in campaigns:
            series = adapter.ad_insights_series(
                camp.id,
                "campaign",
                time_range=(since, until),
                time_increment=time_increment,
            )
            count += self._persist_series(org_id=org_id, level="campaign", series=series)
        return count

    def _persist_series(
        self, *, org_id: UUID, level: str, series: AdInsightsSeries
    ) -> int:
        count = 0
        for row in series.rows:
            if not row.date_start:
                # `time_increment=1` always returns date_start on every
                # row; a missing one means the series wasn't day-bucketed
                # (e.g. a future `time_increment="all_days"` caller) —
                # this path is not exercised by W2 today, so a loud skip
                # beats a silent NULL-date insert.
                logger.warning(
                    "ads sync: insight row for %s (%s) has no date_start "
                    "— skipped (raw=%r)",
                    series.object_id, level, row.raw,
                )
                continue
            persisted = {
                "org_id": str(org_id),
                "object_id": series.object_id,
                "level": level,
                "date": row.date_start,
                "breakdown_key": _breakdown_key(row.breakdown),
                "spend_cents": cents_from_major_unit_float(row.metrics.get("spend")),
                "impressions": safe_int(row.metrics.get("impressions")),
                "reach": safe_int(row.metrics.get("reach")),
                # `frequency` is not in the seed's default
                # `_AD_INSIGHTS_SERIES_FIELDS` set — always NULL here
                # until a caller passes `fields=[...,"frequency"]`
                # explicitly (the column exists for that day, honestly
                # empty until then, never faked).
                "frequency": row.metrics.get("frequency"),
                "clicks": safe_int(row.metrics.get("clicks")),
                "cpc_cents": cents_from_major_unit_float(row.metrics.get("cpc")),
                "cpm_cents": cents_from_major_unit_float(row.metrics.get("cpm")),
                "ctr": row.metrics.get("ctr"),
                "actions": dict(row.actions),
                "action_values": dict(row.action_values),
                "raw": dict(row.raw),
                "captured_at": datetime.now(timezone.utc).isoformat(),
            }
            (
                self._sw
                .table("ads_insight_snapshots")
                .upsert(
                    persisted,
                    on_conflict="org_id,object_id,date,breakdown_key_norm",
                )
                .execute()
            )
            count += 1
        return count

    # ─── S2b — ad-level daily insights + lifetime aggregates ──────────────

    def sync_ad_insights(
        self,
        *,
        org_id: UUID,
        adapter: MetaAdapter,
        ad_account_id: str,
        today: date | None = None,
        force_backfill: bool = False,
        max_backfill_chunks: int = AD_BACKFILL_MAX_CHUNKS_PER_RUN,
    ) -> dict[str, Any]:
        """The daily ad-level step the per-property report reads.

        1. The last ``AD_INSIGHTS_RESYNC_DAYS`` days (attribution settles), always.
        2. The LIFETIME row of every ad that delivered in them (``refresh_ad_lifetime``):
           reach, frequency and the video curve/averages are not additive, so they come from
           Meta's own aggregate, never from summing days.
        3. History: the days of the last ``AD_BACKFILL_DAYS`` that the ``ads_history_loads``
           ledger does not show as loaded account-wide, NEWEST first, at most
           ``max_backfill_chunks`` chunks of ``AD_BACKFILL_CHUNK_DAYS`` per run. Every chunk
           is recorded as it lands, so a Graph timeout keeps what was loaded and the next
           run resumes (prod 2026-12-02: the one-shot 90-day backfill in 10-day calls timed
           out at Graph on every run and, being all-or-nothing, never left a single day).
           ``force_backfill`` re-pulls the whole span regardless of the ledger.

        One account-level call per window covers every ad (Graph only returns rows with
        delivery). A ``MetaGraphError`` propagates."""
        today = today or datetime.now(timezone.utc).date()
        resync = DayRange(today - timedelta(days=AD_INSIGHTS_RESYNC_DAYS - 1), today)
        loaded = self.load_ad_daily(
            org_id=org_id, adapter=adapter, ad_account_id=ad_account_id,
            span=resync, source="daily_sync", chunk_days=AD_INSIGHTS_RESYNC_DAYS,
        )
        daily = loaded["rows"]
        delivered: set[str] = set(loaded["delivered"])
        lifetime = self.refresh_ad_lifetime(
            org_id=org_id, adapter=adapter, ad_account_id=ad_account_id, ad_ids=sorted(delivered),
        )

        target = DayRange(today - timedelta(days=AD_BACKFILL_DAYS - 1), today)
        if force_backfill:
            gaps = missing_ranges(target, [resync])
        else:
            gaps = missing_ranges(target, covered_ranges(self.history_loads(org_id=org_id)))
        chunks = [c for g in reversed(gaps) for c in chunked(g, AD_BACKFILL_CHUNK_DAYS, newest_first=True)]
        run_chunks = chunks[:max(0, max_backfill_chunks)]
        backfill_delivered: set[str] = set()
        for chunk in run_chunks:
            got = self.load_ad_daily(
                org_id=org_id, adapter=adapter, ad_account_id=ad_account_id,
                span=chunk, source="backfill", chunk_days=AD_BACKFILL_CHUNK_DAYS,
            )
            daily += got["rows"]
            backfill_delivered.update(got["delivered"])
        if backfill_delivered - delivered:
            lifetime += self.refresh_ad_lifetime(
                org_id=org_id, adapter=adapter, ad_account_id=ad_account_id,
                ad_ids=sorted(backfill_delivered - delivered),
            )
        delivered |= backfill_delivered
        covered = covered_ranges(self.history_loads(org_id=org_id))
        since = history_since(covered, until=today)
        return {
            "backfill": bool(run_chunks),
            "backfill_chunks": len(run_chunks),
            "backfill_days_pending": sum(m.days for m in missing_ranges(target, covered)),
            "since": min([resync.since, *(c.since for c in run_chunks)]).isoformat(),
            "until": today.isoformat(),
            "history_since": since.isoformat() if since else None,
            "daily_rows": daily,
            "ads_delivered": len(delivered),
            "lifetime_rows": lifetime,
        }

    # ─── meta-ads-p2r — the history ledger (ads_history_loads, migration 384) ──

    def history_loads(self, *, org_id: UUID, level: str = "ad") -> list[dict[str, Any]]:
        """Every ``ads_history_loads`` row of the org (the coverage derivation's input)."""
        return list(iter_paged_rows(
            lambda start, end: (
                self._sw.table("ads_history_loads")
                .select("id,date_since,date_until,object_ids,source")
                .eq("org_id", str(org_id))
                .eq("level", level)
                .order("id")
                .range(start, end)
                .execute()
                .data
            ),
            label="ads_history_loads",
        ))

    def load_ad_daily(
        self,
        *,
        org_id: UUID,
        adapter: MetaAdapter,
        ad_account_id: str,
        span: DayRange,
        source: str,
        object_ids: list[str] | None = None,
        chunk_days: int = AD_BACKFILL_CHUNK_DAYS,
    ) -> dict[str, Any]:
        """Pull ad-level daily rows (``time_increment=1``) for ``span`` in ``chunk_days``
        calls (newest first), optionally filtered to ``object_ids``, upsert them into
        ``ads_insight_snapshots`` and append ONE ``ads_history_loads`` row per call that
        landed. A possibly truncated call is refused (raised) before anything of it is
        stored; a ``MetaGraphError`` propagates, keeping the chunks already recorded."""
        ids = sorted(set(object_ids)) if object_ids is not None else None
        rows_total = 0
        delivered: set[str] = set()
        for chunk in chunked(span, chunk_days, newest_first=True):
            rows = adapter.ad_account_insights(
                ad_account_id, level="ad", object_ids=ids,
                time_range=(chunk.since, chunk.until), time_increment=1,
            )
            self._refuse_possible_truncation(rows, what=f"ad daily {chunk.since}..{chunk.until}")
            batch = [self._ad_daily_row(org_id=org_id, row=row) for row in rows]
            self._upsert_batched(
                "ads_insight_snapshots", batch,
                on_conflict="org_id,object_id,date,breakdown_key_norm",
            )
            self._sw.table("ads_history_loads").insert({
                "org_id": str(org_id),
                "level": "ad",
                "date_since": chunk.since.isoformat(),
                "date_until": chunk.until.isoformat(),
                "object_ids": ids,
                "rows_loaded": len(batch),
                "source": source,
            }).execute()
            rows_total += len(batch)
            delivered.update(r.ad_id for r in rows if r.ad_id and (r.spend or r.impressions))
        return {"rows": rows_total, "delivered": sorted(delivered)}

    def load_breakdowns(
        self,
        *,
        org_id: UUID,
        adapter: MetaAdapter,
        ad_account_id: str,
        scope_key: str,
        ad_ids: list[str],
        dims: str,
        span: DayRange,
    ) -> int:
        """Pull Meta's ``dims`` breakdown of ``ad_ids`` over ``span`` (one call, aggregated over
        the window) and replace the cached ``ads_breakdown_windows`` row of
        (org, scope_key, dims, span) with a fresh ``captured_at``. Returns the rows cached.
        A possibly truncated pull is refused; a ``MetaGraphError`` propagates."""
        ids = sorted(set(ad_ids))
        rows = adapter.ad_account_insights(
            ad_account_id, level="ad", object_ids=ids, breakdowns=[dims],
            time_range=(span.since, span.until),
        )
        self._refuse_possible_truncation(rows, what=f"ad breakdown {dims} {span.since}..{span.until}")
        self._sw.table("ads_breakdown_windows").upsert({
            "org_id": str(org_id),
            "scope_key": scope_key,
            "dims": dims,
            "date_since": span.since.isoformat(),
            "date_until": span.until.isoformat(),
            "object_ids": ids,
            "rows": [dict(r.raw) for r in rows],
            "captured_at": datetime.now(timezone.utc).isoformat(),
        }, on_conflict="org_id,scope_key,dims,date_since,date_until").execute()
        return len(rows)

    def refresh_ad_lifetime(
        self,
        *,
        org_id: UUID,
        adapter: MetaAdapter,
        ad_account_id: str,
        ad_ids: list[str],
    ) -> int:
        """Pull Meta's LIFETIME aggregate (``date_preset=maximum``,
        ``time_increment=all_days``) for ``ad_ids`` in ``LIFETIME_BATCH``
        batches and upsert it into ``ads_insight_windows`` with a fresh
        ``captured_at``. Returns the rows written."""
        written = 0
        ids = sorted(set(ad_ids))
        for i in range(0, len(ids), LIFETIME_BATCH):
            rows = adapter.ad_account_insights(
                ad_account_id, level="ad", object_ids=ids[i:i + LIFETIME_BATCH],
                time_increment="all_days",
            )
            self._refuse_possible_truncation(rows, what="ad lifetime")
            self._upsert_lifetime_rows(org_id=org_id, rows=rows)
            written += len(rows)
        return written


    # ─── slice B — complete lifetime coverage (ads_lifetime_loads, migration 387) ──

    def coded_ad_ids(self, *, org_id: UUID) -> list[str]:
        """Every ad of ``ads_objects`` whose name carries a property code (paused, archived, deleted and
        ``missing_since`` ads included: their lifetime spend is still the property's spend)."""
        rows = iter_paged_rows(
            lambda start, end: (
                self._sw.table("ads_objects").select("id,object_id,name,level")
                .eq("org_id", str(org_id)).eq("level", "ad")
                .order("id").range(start, end).execute().data
            ),
            label="ads_objects",
        )
        return sorted({r["object_id"] for r in rows if parse_property_code(r.get("name"))})

    def lifetime_loaded_ids(self, *, org_id: UUID) -> set[str]:
        """Ads already asked by a finished backfill batch (derived from the ledger)."""
        out: set[str] = set()
        for r in iter_paged_rows(
            lambda start, end: (
                self._sw.table("ads_lifetime_loads").select("id,object_ids")
                .eq("org_id", str(org_id)).order("id").range(start, end).execute().data
            ),
            label="ads_lifetime_loads",
        ):
            out.update(r.get("object_ids") or [])
        return out

    def backfill_lifetime(
        self,
        *,
        org_id: UUID,
        adapter: MetaAdapter,
        ad_account_id: str,
        today: date | None = None,
        max_calls: int = LIFETIME_BACKFILL_MAX_CALLS_PER_RUN,
    ) -> dict[str, Any]:
        """Backfill ONCE the lifetime aggregate + daily history of every coded ad (see ``coded_ad_ids``)
        the ``ads_lifetime_loads`` ledger does not show as done; afterwards only delivering ads are kept
        fresh (``sync_ad_insights``), dead ads are never re-pulled.

        Cheapest Graph shape: per batch of ``LIFETIME_BATCH`` ads ONE account-level ``level=ad`` lifetime
        call filtered by ad ids, then ad-filtered ``time_increment=1`` calls (``LIFETIME_BACKFILL_DAILY_CHUNK_DAYS``
        days each) over the span Meta reported for the batch, minus the days the history ledger already covers.
        Calls for N ads = ``ceil(N/50) + sum(ceil(span_days/31))``.

        Resumable: the batch's ledger row is written LAST, so a stop mid-batch repeats at most its lifetime
        call (idempotent upserts) and never its already-recorded daily chunks. A throttle
        (``RetryLater``/``MetaRetryLater``) or the ``max_calls`` budget stops the run cleanly (``stopped`` +
        ``retry_at``), never a busy retry. Any other ``MetaGraphError`` propagates."""
        today = today or datetime.now(timezone.utc).date()
        done = self.lifetime_loaded_ids(org_id=org_id)
        pending = [a for a in self.coded_ad_ids(org_id=org_id) if a not in done]
        result: dict[str, Any] = {
            "ads_asked": 0, "ads_with_rows": 0, "daily_rows": 0, "calls": 0, "batches": 0,
            "ads_pending": len(pending), "complete": not pending, "stopped": None, "retry_at": None,
        }
        calls = 0

        def budget_left() -> bool:
            return calls < max_calls

        try:
            for i in range(0, len(pending), LIFETIME_BATCH):
                ids = pending[i:i + LIFETIME_BATCH]
                if not budget_left():
                    result["stopped"] = "call_budget"
                    break
                calls += 1
                rows = adapter.ad_account_insights(
                    ad_account_id, level="ad", object_ids=ids, time_increment="all_days",
                )
                self._refuse_possible_truncation(rows, what="ad lifetime backfill")
                self._upsert_lifetime_rows(org_id=org_id, rows=rows)
                with_rows = sorted({r.ad_id for r in rows if r.ad_id})
                daily_rows = 0
                starts = [r.date_start for r in rows if r.date_start]
                stops = [r.date_stop for r in rows if r.date_stop]
                if starts and stops:
                    span = DayRange(min(date.fromisoformat(s[:10]) for s in starts),
                                    min(max(date.fromisoformat(s[:10]) for s in stops), today))
                    gaps = missing_ranges(span, covered_ranges(self.history_loads(org_id=org_id), ids))
                    for gap in reversed(gaps):
                        for chunk in chunked(gap, LIFETIME_BACKFILL_DAILY_CHUNK_DAYS, newest_first=True):
                            if not budget_left():
                                result["stopped"] = "call_budget"
                                raise _RunStopped
                            calls += 1
                            daily_rows += self.load_ad_daily(
                                org_id=org_id, adapter=adapter, ad_account_id=ad_account_id, span=chunk,
                                source="backfill", object_ids=ids,
                                chunk_days=LIFETIME_BACKFILL_DAILY_CHUNK_DAYS,
                            )["rows"]
                self._sw.table("ads_lifetime_loads").insert({
                    "org_id": str(org_id), "object_ids": ids, "ads_with_rows": len(with_rows),
                    "daily_rows": daily_rows, "source": "backfill",
                }).execute()
                result["ads_asked"] += len(ids)
                result["ads_with_rows"] += len(with_rows)
                result["daily_rows"] += daily_rows
                result["batches"] += 1
        except _RunStopped:
            pass
        except RetryLater as exc:
            result["stopped"] = "throttled"
            result["retry_at"] = exc.retry_at
            logger.warning("ads lifetime backfill throttled org=%s: resume at %s", org_id, exc.retry_at)
        result["calls"] = calls
        result["ads_pending"] = len(pending) - result["ads_asked"]
        result["complete"] = result["ads_pending"] == 0
        return result

    # --- F1-C1: append-only structure history (ads_object_observations, migration 388) ----------------

    def _latest_observation_hashes(self, *, org_id: UUID, level: str) -> dict[str, str]:
        """object_id -> content_hash of its newest observation (the baseline a new sight is compared with)."""
        rows = iter_paged_rows(
            lambda start, end: (
                self._sw.table("ads_object_observations").select("id,object_id,content_hash,observed_at")
                .eq("org_id", str(org_id)).eq("level", level)
                .order("observed_at").order("id").range(start, end).execute().data
            ),
            label=f"ads_object_observations[{level}]",
        )
        latest: dict[str, str] = {}
        for r in rows:  # ascending by observed_at: the last write per object wins
            latest[r["object_id"]] = r["content_hash"]
        return latest

    def _record_observations(self, *, org_id: UUID, observed_at: str, observations: list[dict[str, Any]]) -> int:
        """Append one row per object of ONE level whose observed attributes changed since its latest observation
        (first sight = baseline). Built from the listing the sync already fetched: no Graph call. Returns rows added."""
        if not observations:
            return 0
        level = observations[0]["level"]
        latest = self._latest_observation_hashes(org_id=org_id, level=level)
        fresh: list[dict[str, Any]] = []
        for obs in observations:
            digest = observation_hash(obs)
            if latest.get(obs["object_id"]) == digest:
                continue
            fresh.append({
                "org_id": str(org_id), "object_id": obs["object_id"], "level": level, "observed_at": observed_at,
                **{k: obs.get(k) for k in _OBSERVED}, "content_hash": digest,
            })
        for i in range(0, len(fresh), _UPSERT_BATCH):
            self._sw.table("ads_object_observations").insert(fresh[i:i + _UPSERT_BATCH]).execute()
        return len(fresh)

    # --- F1-C1: unique reach per period (ads_period_reach, migration 389) -------------------------------

    def _account_timezone(self, *, org_id: UUID, ad_account_id: str) -> str:
        rows = (
            # sync_accounts stores the Graph account's bare id; accept either form so a caller's prefix never matters.
            self._sw.table("ads_accounts").select("timezone_name")
            .eq("org_id", str(org_id))
            .in_("act_id", [_bare_account_id(ad_account_id), _acct_prefixed(ad_account_id)]).execute().data
        )
        name = rows[0].get("timezone_name") if rows else None
        if not name:
            raise AdsSyncServiceError(
                f"period reach: no timezone_name stored for {ad_account_id} (run sync_accounts first) - the week "
                "boundaries are the ad account's, never a guessed default"
            )
        return name

    def _reach_periods_stored(self, *, org_id: UUID, level: str, since: date) -> set[tuple[str, str, str]]:
        rows = iter_paged_rows(
            lambda start, end: (
                self._sw.table("ads_period_reach").select("id,period_kind,date_start,date_stop")
                .eq("org_id", str(org_id)).eq("level", level).gte("date_start", since.isoformat())
                .order("id").range(start, end).execute().data
            ),
            label="ads_period_reach",
        )
        return {(r["period_kind"], str(r["date_start"])[:10], str(r["date_stop"])[:10]) for r in rows}

    def load_period_reach(
        self, *, org_id: UUID, adapter: Any, ad_account_id: str, since: date, until: date,
        level: str = "ad", ids: list[str] | None = None, period_kind: str = "custom",
        timezone_name: str | None = None,
    ) -> int:
        """ONE Graph call (``adapter.ad_period_reach``: unique reach of the exact window, never a sum of days) and
        upsert on (org, level, object, since, until). Works for any since/until. Returns rows written."""
        fetch = getattr(adapter, "ad_period_reach", None)
        if fetch is None:
            raise AdsSyncServiceError(
                f"{type(adapter).__name__} has no ad_period_reach: the seed adapter method this step needs is "
                "missing - refusing to fall back to summing daily reach (non-additive)"
            )
        # The seed `ad_period_reach` takes ISO date STRINGS (`since: str`); passing `date` raised TypeError in prod
        # (2026-12-06 21:31 UTC) while the test fake accepted anything.
        rows = fetch(ad_account_id, level=level, since=since.isoformat(), until=until.isoformat(), ids=ids)
        captured = datetime.now(timezone.utc).isoformat()
        batch = [{
            "org_id": str(org_id), "level": r.get("level", level), "object_id": str(r["id"]),
            "period_kind": period_kind, "date_start": since.isoformat(), "date_stop": until.isoformat(),
            "timezone_name": timezone_name, "reach": int(r["reach"]), "impressions": int(r["impressions"]),
            "frequency": None if r.get("frequency") is None else float(r["frequency"]), "captured_at": captured,
        } for r in rows]
        self._upsert_batched("ads_period_reach", batch, on_conflict="org_id,level,object_id,date_start,date_stop")
        return len(batch)

    def sync_period_reach(
        self, *, org_id: UUID, adapter: Any, ad_account_id: str, now: datetime | None = None,
        weeks: int = PERIOD_REACH_WEEKS, max_calls: int = PERIOD_REACH_MAX_CALLS_PER_RUN,
    ) -> dict[str, Any]:
        """Scheduled step: the current PARTIAL week (refreshed once per local day) and every missing CLOSED
        Friday -> Thursday week of the last ``weeks`` (fetched once, immutable), each ONE account-level
        ``level=ad`` call (Graph answers only ads with delivery). Bounded by ``max_calls``; the first throttle
        (``RetryLater``) stops the step cleanly (``stopped`` + ``retry_at``), like ``backfill_lifetime``."""
        if getattr(adapter, "ad_period_reach", None) is None:
            raise AdsSyncServiceError(
                f"{type(adapter).__name__} has no ad_period_reach: the seed adapter method this step needs is missing"
            )
        now = now or datetime.now(timezone.utc)
        tz = self._account_timezone(org_id=org_id, ad_account_id=ad_account_id)
        today = now.astimezone(ZoneInfo(tz)).date()
        closed = closed_weeks(now, tz, weeks)
        partial_start = closed[0][1] + timedelta(days=1)
        stored = self._reach_periods_stored(org_id=org_id, level="ad", since=closed[-1][0])
        todo: list[tuple[str, date, date]] = []
        if ("partial_week", partial_start.isoformat(), today.isoformat()) not in stored:
            todo.append(("partial_week", partial_start, today))
        todo += [("week", a, b) for a, b in closed if ("week", a.isoformat(), b.isoformat()) not in stored]
        result: dict[str, Any] = {"calls": 0, "rows": 0, "pending": len(todo), "stopped": None, "retry_at": None}
        for kind, a, b in todo:
            if result["calls"] >= max_calls:
                result["stopped"] = "call_budget"
                break
            result["calls"] += 1
            try:
                result["rows"] += self.load_period_reach(
                    org_id=org_id, adapter=adapter, ad_account_id=ad_account_id, since=a, until=b,
                    period_kind=kind, timezone_name=tz,
                )
            except RetryLater as exc:
                result["stopped"] = "throttled"
                result["retry_at"] = exc.retry_at
                logger.warning("ads period reach throttled org=%s: resume at %s", org_id, exc.retry_at)
                break
            result["pending"] -= 1
        return result

    def _upsert_lifetime_rows(self, *, org_id: UUID, rows: list[AdAnalyticsRow]) -> None:
        captured = datetime.now(timezone.utc).isoformat()
        batch = []
        for row in rows:
            if not row.ad_id:
                raise AdsSyncServiceError(f"ad lifetime row without ad_id (raw keys={sorted(row.raw)})")
            batch.append({
                "org_id": str(org_id), "object_id": row.ad_id, "level": "ad", "window_kind": "lifetime",
                "date_start": row.date_start, "date_stop": row.date_stop, "raw": dict(row.raw),
                "captured_at": captured,
            })
        self._upsert_batched("ads_insight_windows", batch, on_conflict="org_id,object_id,window_kind")

    def _upsert_batched(self, table: str, rows: list[dict[str, Any]], *, on_conflict: str,
                        ignore_duplicates: bool = False) -> None:
        """Multi-row upserts (one request per ``_UPSERT_BATCH`` rows): a
        90-day backfill is thousands of rows, never thousands of requests."""
        for i in range(0, len(rows), _UPSERT_BATCH):
            self._sw.table(table).upsert(
                rows[i:i + _UPSERT_BATCH], on_conflict=on_conflict,
                ignore_duplicates=ignore_duplicates,
            ).execute()

    def _refuse_possible_truncation(self, rows: list[AdAnalyticsRow], *, what: str) -> None:
        if len(rows) >= self._row_ceiling:
            raise AdsSyncServiceError(
                f"{what}: Graph returned {len(rows)} rows, the adapter's page "
                f"ceiling ({self._row_ceiling}) - possibly truncated, refusing "
                "to store it as complete; pull a shorter window"
            )

    @staticmethod
    def _ad_daily_row(*, org_id: UUID, row: AdAnalyticsRow) -> dict[str, Any]:
        """One ``level=ad`` daily row for ``ads_insight_snapshots``. ``raw``
        keeps the full Graph row: the report feeds it to ``ads_kpis`` as is.
        The typed columns are a convenience for SQL readers, never what a KPI
        is computed from."""
        if not row.ad_id or not row.date_start:
            raise AdsSyncServiceError(
                "ad daily row without ad_id/date_start - not a time_increment=1 "
                f"level=ad row (raw keys={sorted(row.raw)})"
            )
        persisted = {
            "org_id": str(org_id),
            "object_id": row.ad_id,
            "level": "ad",
            "date": row.date_start,
            "breakdown_key": _breakdown_key(row.breakdown),
            "spend_cents": cents_from_major_unit_float(row.spend),
            "impressions": safe_int(row.impressions),
            "reach": safe_int(row.reach),
            "frequency": row.frequency,
            "clicks": safe_int(row.clicks),
            "cpc_cents": cents_from_major_unit_float(row.raw.get("cpc")),
            "cpm_cents": cents_from_major_unit_float(row.cpm),
            "ctr": row.ctr,
            "actions": {
                k: v.value for k, v in row.actions.items() if v.value is not None
            },
            "action_values": {},
            "raw": dict(row.raw),
            "captured_at": datetime.now(timezone.utc).isoformat(),
        }
        return persisted

    # ─── W2.2 — activity change-log ingest ──────────────────────────────

    def ingest_activities(
        self,
        *,
        org_id: UUID,
        adapter: MetaAdapter,
        ad_account_id: str,
        since: datetime,
        until: datetime,
    ) -> int:
        """``list_activities`` → insert ``ads_activity_events``, deduped
        on ``event_key`` (``ON CONFLICT DO NOTHING`` — append-only; a
        previously-ingested audit-log row is never overwritten).
        ``since``/``until`` are converted to the UNIX-epoch-seconds
        convention ``list_activities`` takes (see the seed adapter's
        docstring). Paginates defensively via the adapter (one month of
        the pilot account = ~500 events; roadmap O3)."""
        since_epoch = int(since.timestamp())
        until_epoch = int(until.timestamp())
        activities: list[AdActivity] = adapter.list_activities(
            ad_account_id, since_epoch, until_epoch
        )
        rows: list[dict[str, Any]] = []
        for act in activities:
            rows.append({
                "org_id": str(org_id),
                "event_key": act.id,
                "object_id": act.object_id,
                "object_level": act.object_level,
                "event_type": act.event_type,
                "occurred_at": act.occurred_at.isoformat() if act.occurred_at else None,
                "actor_name": act.actor_name,
                "actor_id": act.actor_id,
                "old_value": act.old_value,
                "new_value": act.new_value,
                "raw": dict(act.raw),
            })
        # Multi-row, insert-if-absent: an ingested audit-log row is never overwritten.
        self._upsert_batched(
            "ads_activity_events", rows, on_conflict="org_id,event_key", ignore_duplicates=True,
        )
        return len(rows)

    # ─── W2.3 — 12-month backfill ────────────────────────────────────────

    def backfill_campaign_insights(
        self,
        *,
        org_id: UUID,
        adapter: MetaAdapter,
        ad_account_id: str,
        months: int = 12,
    ) -> int:
        """Campaign-level daily backfill, chunked into monthly
        ``time_range`` windows (never one 12-month
        ``time_increment=1`` pull — see ``_monthly_chunks``). Per the
        operator's decision (roadmap "Sync" row): campaign-level ONLY —
        ad-set / ad daily history is NOT backfilled; it is fetched LIVE
        on drill-down (W3's ``/children`` + ``/insights/series``
        adset|ad-level routes). Also runs one account + hierarchy sync
        so the backfill leaves ``ads_accounts``/``ads_objects``
        populated too."""
        today = datetime.now(timezone.utc).date()
        total = 0
        for chunk_since, chunk_until in _monthly_chunks(today, months):
            total += self.snapshot_campaign_insights(
                org_id=org_id,
                adapter=adapter,
                ad_account_id=ad_account_id,
                since=chunk_since,
                until=chunk_until,
            )
        self.sync_accounts(org_id=org_id, adapter=adapter)
        self.sync_hierarchy(org_id=org_id, adapter=adapter, ad_account_id=ad_account_id)
        return total

    def backfill_activities(
        self,
        *,
        org_id: UUID,
        adapter: MetaAdapter,
        ad_account_id: str,
        months: int = 12,
    ) -> int:
        """Activity change-log backfill over the same chunked window as
        ``backfill_campaign_insights`` — Graph's ``/activities`` edge
        pages defensively (roadmap O3: retention is NOT the binding
        constraint, volume is — one month of the pilot account is ~500
        events with a ``next`` cursor continuing further back)."""
        today = datetime.now(timezone.utc)
        total = 0
        for chunk_since, chunk_until in _monthly_chunks(today.date(), months):
            since_dt = datetime(
                chunk_since.year, chunk_since.month, chunk_since.day,
                tzinfo=timezone.utc,
            )
            until_dt = datetime(
                chunk_until.year, chunk_until.month, chunk_until.day,
                tzinfo=timezone.utc,
            )
            total += self.ingest_activities(
                org_id=org_id,
                adapter=adapter,
                ad_account_id=ad_account_id,
                since=since_dt,
                until=until_dt,
            )
        return total

    # ─── Row-shape builders ─────────────────────────────────────────────

    def _account_row(
        self, acct: AdAccount, *, org_id: UUID, synced_at: str
    ) -> dict[str, Any]:
        return {
            "org_id": str(org_id),
            "act_id": acct.id,
            "name": acct.name,
            "currency": acct.currency,
            "timezone_name": acct.timezone_name,
            "amount_spent_cents": cents_from_minor_unit_string(acct.amount_spent),
            "balance_cents": cents_from_minor_unit_string(acct.balance),
            "spend_cap_cents": cents_from_minor_unit_string(acct.spend_cap),
            "account_status": acct.account_status,
            "synced_at": synced_at,
            "raw": asdict(acct),
        }

    def _campaign_row(
        self, camp: AdCampaign, *, org_id: UUID, act_id: str, synced_at: str
    ) -> dict[str, Any]:
        return {
            "org_id": str(org_id),
            "object_id": camp.id,
            "level": "campaign",
            "parent_id": None,
            "act_id": act_id,
            "name": camp.name,
            "objective": camp.objective,
            "status": camp.status,
            "effective_status": camp.effective_status,
            # Campaign-level budget exists ONLY for CBO/Advantage campaigns
            # (seed `AdCampaign.daily_budget`/`lifetime_budget`, already the
            # account's minor unit — no conversion). ABO campaigns leave
            # both None (NULL, never a fake 0); their budget is on the ad
            # SETs below. The campaign-control sheet reads these.
            "daily_budget_cents": camp.daily_budget,
            "lifetime_budget_cents": camp.lifetime_budget,
            "optimization_goal": None,
            "creative_id": None,
            "creative_thumbnail_url": None,
            "synced_at": synced_at,
            "missing_since": None,
            "raw": _raw(camp),
        }

    def _adset_row(
        self, aset: AdSet, *, org_id: UUID, act_id: str, parent_id: str | None, synced_at: str
    ) -> dict[str, Any]:
        return {
            "org_id": str(org_id),
            "object_id": aset.id,
            "level": "adset",
            "parent_id": parent_id,
            "act_id": act_id,
            "name": aset.name,
            "objective": None,
            "status": aset.status,
            "effective_status": aset.effective_status,
            # `AdSet.daily_budget` is already Meta's minor-unit int (see
            # `money.py` module docstring) — no conversion needed.
            "daily_budget_cents": aset.daily_budget,
            # Minor units like daily; the seed maps Graph's "0" (unset) to None.
            "lifetime_budget_cents": aset.lifetime_budget,
            "optimization_goal": aset.optimization_goal,
            "creative_id": None,
            "creative_thumbnail_url": None,
            "synced_at": synced_at,
            "missing_since": None,
            "raw": _raw(aset),
        }

    def _ad_row(
        self, ad: Ad, *, org_id: UUID, act_id: str, parent_id: str | None, synced_at: str
    ) -> dict[str, Any]:
        return {
            "org_id": str(org_id),
            "object_id": ad.id,
            "level": "ad",
            "parent_id": parent_id,
            "act_id": act_id,
            "name": ad.name,
            "objective": None,
            "status": ad.status,
            "effective_status": ad.effective_status,
            "daily_budget_cents": None,
            "lifetime_budget_cents": None,
            "optimization_goal": None,
            "creative_id": ad.creative_id,
            "creative_thumbnail_url": ad.creative_thumbnail_url,
            "synced_at": synced_at,
            "missing_since": None,
            "raw": _raw(ad),
        }

    def _upsert_objects(self, rows: list[dict[str, Any]]) -> int:
        """ONE multi-row upsert per ``_UPSERT_BATCH`` rows of a level (was one
        request per object: 2026-12-02 09:17 prod, 601 Supabase calls in
        300s tripped the request breaker). Rows of a level share one key set
        (PostgREST multi-row requirement); a repeated object id keeps its
        last row, since one statement cannot upsert the same key twice.
        Returns the rows sent."""
        unique = list({r["object_id"]: r for r in rows}.values())
        self._upsert_batched("ads_objects", unique, on_conflict="org_id,object_id")
        return len(unique)


#: Days per ad-filtered daily call of a report's on-demand load: the call carries only
#: one property's ads (a handful), so a month per call stays far below the row ceiling.
REPORT_LOAD_CHUNK_DAYS = 31


class AdsLiveSource:
    """The per-property report's Meta source for ONE org (``PropertyLiveSource``): every
    pull lands in storage through :class:`AdsSyncService` (ledger, upserts, the 25k-row
    truncation refusal), the report then reads storage. The adapter is built on first use,
    so a report that needs nothing from Meta never resolves a token."""

    def __init__(self, *, sync: AdsSyncService, org_id: UUID, ad_account_id: str,
                 adapter_factory: Callable[[], MetaAdapter]) -> None:
        self._sync = sync
        self._org_id = org_id
        self._acct = ad_account_id
        self._factory = adapter_factory
        self._adapter: MetaAdapter | None = None

    def _meta(self) -> MetaAdapter:
        if self._adapter is None:
            self._adapter = self._factory()
        return self._adapter

    def refresh_lifetime(self, ad_ids: list[str]) -> int:
        return self._sync.refresh_ad_lifetime(
            org_id=self._org_id, adapter=self._meta(), ad_account_id=self._acct, ad_ids=ad_ids,
        )

    def load_daily(self, ad_ids: list[str], span: DayRange) -> int:
        return self._sync.load_ad_daily(
            org_id=self._org_id, adapter=self._meta(), ad_account_id=self._acct, span=span,
            source="report_window", object_ids=ad_ids, chunk_days=REPORT_LOAD_CHUNK_DAYS,
        )["rows"]

    def load_breakdowns(self, scope_key: str, ad_ids: list[str], dims: str, span: DayRange) -> int:
        return self._sync.load_breakdowns(
            org_id=self._org_id, adapter=self._meta(), ad_account_id=self._acct,
            scope_key=scope_key, ad_ids=ad_ids, dims=dims, span=span,
        )


__all__ = ["AdsLiveSource", "AdsSyncService", "AdsSyncServiceError", "REPORT_LOAD_CHUNK_DAYS"]
