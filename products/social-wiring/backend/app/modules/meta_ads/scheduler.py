"""Meta Ads console module scheduler — daily sync job (W2.4).

Registers one job on the seed-side scheduler:
  - ``meta_ads_daily_sync``: cron ``10 6,18 * * *`` (06:10 and 18:10
    America/Sao_Paulo — staggered after the YouTube ``0 6,18`` and Instagram
    ``5 6,18`` snapshot slots, avoiding contention on the same admin-client
    connection pool at the same minute).
    Skips entirely (logged once, not per-org) when
    ``settings.meta_ad_account_id`` / ``settings.meta_system_user_token``
    are not configured — the operator-actionable "not wired yet" state,
    never a silent no-op that looks like a healthy empty run.

Org iteration
─────────────
Unlike ``youtube``'s per-``integration_accounts``-row iteration, the
Meta Ads console has NO per-org connection row (roadmap: "System User
token... workspace-global; no org/store" — Priority 1 in
``app.services.meta.get_meta_adapter``). The single configured ad
account is synced into EVERY org present in ``public.noctus_users`` —
correct for this initiative's v1 single-operator-account model (roadmap
Phase 4, multi-org ad accounts, is explicitly deferred and described as
"additive, no refactor" on top of today's org-keyed data model). A
per-org failure is logged at WARNING and the loop continues — one bad
org's write does not kill the run for the others (mirrors
``youtube_daily_snapshot_job``'s per-account error handling).

Pattern mirrors ``app/modules/youtube/scheduler.py``:
  - ``configure()`` registers jobs at import (called from
    ``meta_ads/__init__.py``'s ``register()``).
  - ``app/lifespan.py`` calls ``start_scheduler()``/``stop_scheduler()``
    (same re-exported handles as youtube/email_marketing — idempotent,
    safe to coexist).
"""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta, timezone
from uuid import UUID

from noctusai_lib.api import scheduler as seed_scheduler

from app.config import settings
from app.dependencies import get_admin_client

logger = logging.getLogger(__name__)


def _target_org_id(*, cfg=None) -> UUID | None:
    """The SINGLE org the workspace-global ad account syncs into —
    ``settings.meta_ads_org_id``.

    ``cfg`` is the settings DI seam (Class-A,
    ``KB § PATTERNS/backend/di-test-seam.md``): defaults to the product
    singleton, and tests pass an explicit object instead of mutating it.
    Driving the gating by patching ``settings`` meant the test no longer
    exercised the resolution it was asserting.

    🔴 Safe-by-default: the token + ``meta_ad_account_id`` are workspace-
    global (ONE Business-Portfolio account) but the ``ads_*`` tables are
    org-scoped by RLS. Fanning the sync across every org in
    ``noctus_users`` (the pre-2026-07-23 behavior) wrote the operator's
    private ad spend into EVERY tenant's rows — a financial-data leak the
    moment more than one org exists. So the daily job targets exactly the
    one configured org; unset ⇒ return ``None`` ⇒ the job skips (never a
    fan-out). Phase 4 (multi-org ad accounts) replaces this single value
    with a per-org ``integration_accounts`` mapping — additive, no
    behavior change for the single-account case."""
    from app.services.app_config_store import resolve_meta_ads_config

    _token, _account, raw = resolve_meta_ads_config(settings=cfg or settings)
    if not raw:
        return None
    try:
        return UUID(str(raw))
    except ValueError:
        logger.warning(
            "meta_ads scheduler: meta_ads_org_id=%r is not a valid UUID — skipping",
            raw,
        )
        return None


def _sync_job_sync(
    *,
    cfg=None,
    admin_client_factory=None,
    service_factory=None,
    adapter_factory=None,
    leads_service_factory=None,
) -> None:
    """Body of the daily sync job. Runs in a worker thread
    (``asyncio.to_thread``) so a hung Supabase/Graph call doesn't freeze
    the event loop — same convention as ``youtube_daily_snapshot_job``.

    The five keyword seams are the DI-test-seam (Class-A) surface: settings,
    the admin client, the ads sync service, the Meta adapter and the leads
    sync service. All default to
    the production collaborators, so the scheduler's own call site is
    unchanged (``asyncio.to_thread(_sync_job_sync)``). They exist because the
    org-scoping tests below assert a SAFETY property — "never fan out across
    tenants" — and were doing it by patching this module's own ``settings``
    and ``AdsSyncService``, which stops exercising the very resolution under
    test (``KB § PATTERNS/compliance/testing.md``)."""
    from app.services.app_config_store import resolve_meta_ads_config

    cfg = cfg or settings
    system_user_token, ad_account_id, _org = resolve_meta_ads_config(settings=cfg)
    if not ad_account_id or not system_user_token:
        logger.info(
            "meta_ads scheduler: not configured "
            "(ad_account_id=%r, system_user_token %s) — skipping",
            ad_account_id, "set" if system_user_token else "unset",
        )
        return

    admin = (admin_client_factory or get_admin_client)()
    if admin is None:
        logger.warning("meta_ads scheduler: no admin client — skipping sync run")
        return

    from app.modules.meta_ads.services.ads_sync_service import AdsSyncService
    from app.modules.meta_ads.services.leads_sync_service import LeadsSyncService
    from app.services.meta import MetaGraphError, get_meta_adapter

    make_service = service_factory or AdsSyncService
    make_adapter = adapter_factory or get_meta_adapter
    make_leads_service = leads_service_factory or LeadsSyncService

    org_id = _target_org_id(cfg=cfg)
    if org_id is None:
        logger.info(
            "meta_ads scheduler: meta_ads_org_id not configured — skipping "
            "(will NOT fan out across tenants; set META_ADS_ORG_ID to the "
            "org that owns this workspace-global ad account)"
        )
        return

    svc = make_service(admin_supabase=admin)
    today = datetime.now(timezone.utc).date()
    yesterday = today - timedelta(days=1)
    activities_since = datetime.now(timezone.utc) - timedelta(days=2)
    activities_until = datetime.now(timezone.utc)

    logger.info("meta_ads scheduler: running daily sync for org=%s", org_id)
    try:
        adapter = make_adapter(org_id=str(org_id))
    except Exception as exc:
        logger.warning(
            "meta_ads scheduler: no Meta adapter for org=%s: %s", org_id, exc, exc_info=True,
        )
        return
    try:
        svc.sync_accounts(org_id=org_id, adapter=adapter)
        hierarchy = svc.sync_hierarchy(org_id=org_id, adapter=adapter, ad_account_id=ad_account_id)
        snapshot_count = svc.snapshot_campaign_insights(
            org_id=org_id, adapter=adapter, ad_account_id=ad_account_id,
            since=yesterday, until=today,
        )
        activity_count = svc.ingest_activities(
            org_id=org_id, adapter=adapter, ad_account_id=ad_account_id,
            since=activities_since, until=activities_until,
        )
        # The hierarchy counts are logged too (2026-12-15): `observations` is the number of
        # `ads_object_observations` rows appended (0 = no structure change), which was never visible before.
        logger.info(
            "meta_ads scheduler: org=%s console done — campaigns=%s adsets=%s ads=%s observations=%s "
            "snapshots=%d activities=%d",
            org_id, hierarchy.get("campaigns"), hierarchy.get("adsets"), hierarchy.get("ads"),
            hierarchy.get("observations"), snapshot_count, activity_count,
        )
    except MetaGraphError as exc:
        logger.warning(
            "meta_ads scheduler: sync FAILED for org=%s: %s", org_id, exc,
        )
    except Exception as exc:
        logger.warning(
            "meta_ads scheduler: unexpected error for org=%s: %s",
            org_id, exc, exc_info=True,
        )

    # Lead ingest: its OWN step (2026-12-05). It used to share the console step's `try`, so any console
    # failure skipped it: on 2026-12-05 09:10 a structure-history read error stopped scheduled lead ingest.
    # Lead ingest runs after the console step, through its own service: ``sync_all``
    # walks Pages → forms → records, which is a Page-scoped axis, not the
    # ad-account-scoped one every call above uses.
    #
    # 🔴 Without this call leads NEVER sync on a schedule. The only other
    # consumer of ``LeadsSyncService`` is the manual ``POST /leads/sync``
    # button, so lead ingest silently stalled for days at a time while the
    # ads tables kept updating — the failure looked like "the Meta bridge
    # is broken" rather than "nobody pressed the button."
    #
    # Ordering is deliberate: the ads writes are already committed by the
    # time this runs, so a Graph failure here cannot undo them; being its
    # own step, an ads failure cannot suppress leads. ``sync_all`` surfaces the
    # ``leads_retrieval`` gate internally (``records_gated``) and keeps
    # going — a missing scope skips RECORDS, never the whole run.
    try:
        leads_result = make_leads_service(admin_supabase=admin).sync_all(
            org_id=org_id, adapter=adapter,
        )
        logger.info(
            "meta_ads scheduler: org=%s leads done — forms=%d leads=%d%s",
            org_id, leads_result["forms_upserted"], leads_result["leads_upserted"],
            " (lead records gated: leads_retrieval)"
            if leads_result["records_gated"] else "",
        )
    except MetaGraphError as exc:
        logger.warning("meta_ads scheduler: lead ingest FAILED for org=%s: %s", org_id, exc)
    except Exception as exc:
        logger.warning(
            "meta_ads scheduler: lead ingest unexpected error for org=%s: %s", org_id, exc, exc_info=True,
        )

    # Ad-level insights for the per-property report (roadmap
    # meta-ads-analytics-2026-11, S2b + p2r): the last 3 days re-pulled
    # (attribution settles), the lifetime aggregate of every ad that delivered,
    # and the next bounded slice of the 90-day history the ledger
    # (`ads_history_loads`) does not show as loaded yet. Its OWN step: it runs
    # even when the console/leads step above failed (that failure used to
    # `return` here and silently skip the report's data), and a Graph failure
    # here (the heaviest pull) can never suppress lead ingest; the failure is
    # logged, never swallowed into a fake success.
    try:
        result = svc.sync_ad_insights(
            org_id=org_id, adapter=adapter, ad_account_id=ad_account_id,
        )
        logger.info(
            "meta_ads scheduler: org=%s ad insights %s..%s%s — daily=%s "
            "delivered_ads=%s lifetime=%s history_since=%s backfill_days_pending=%s",
            org_id, result["since"], result["until"],
            f" (backfill: {result.get('backfill_chunks')} chunk(s))" if result["backfill"] else "",
            result["daily_rows"], result["ads_delivered"], result["lifetime_rows"],
            result.get("history_since"), result.get("backfill_days_pending"),
        )
    except MetaGraphError as exc:
        logger.warning(
            "meta_ads scheduler: ad insights FAILED for org=%s: %s", org_id, exc,
        )
    except Exception as exc:
        logger.warning(
            "meta_ads scheduler: ad insights unexpected error for org=%s: %s",
            org_id, exc, exc_info=True,
        )

    # Lifetime coverage (roadmap meta-ads-analytics-2026-11, slice B): the one-off backfill of every coded
    # ad the ledger (`ads_lifetime_loads`) does not show as done, bounded per run so it stays inside the
    # ad-account-score budget; a no-op once complete (zero Graph calls). A throttle stops it cleanly and
    # the next run resumes. Its OWN step: a failure never suppresses the steps above.
    try:
        lt = svc.backfill_lifetime(org_id=org_id, adapter=adapter, ad_account_id=ad_account_id)
        # ALWAYS logged (2026-12-15): this line used to be written only when calls>0, so a complete backfill
        # (the normal steady state) and a step that never ran were the same silence. Ads still pending with no
        # call made is a stall, so it is a WARNING.
        stalled = bool(lt["ads_pending"]) and not lt["calls"]
        logger.log(
            logging.WARNING if stalled else logging.INFO,
            "meta_ads scheduler: org=%s lifetime backfill%s — asked=%s with_rows=%s daily_rows=%s calls=%s "
            "pending=%s complete=%s stopped=%s retry_at=%s",
            org_id, " STALLED (ads pending, no call made)" if stalled else "",
            lt["ads_asked"], lt["ads_with_rows"], lt["daily_rows"], lt["calls"],
            lt["ads_pending"], lt["complete"], lt["stopped"], lt["retry_at"],
        )
    except MetaGraphError as exc:
        logger.warning("meta_ads scheduler: lifetime backfill FAILED for org=%s: %s", org_id, exc)
    except Exception as exc:
        logger.warning(
            "meta_ads scheduler: lifetime backfill unexpected error for org=%s: %s", org_id, exc, exc_info=True,
        )

    # Unique reach per period (F1-C1, migration 389): the current partial week (once per local day) and the
    # missing closed Fri->Thu weeks, one account-level level=ad call each, stopping on the first throttle. Its OWN
    # step. A seed adapter without `ad_period_reach` raises (logged below with the traceback), never a silent skip.
    try:
        pr = svc.sync_period_reach(org_id=org_id, adapter=adapter, ad_account_id=ad_account_id)
        # ALWAYS logged (2026-12-15), same reason as the lifetime step: the second run of a day fetches nothing
        # (the partial week is refreshed once per local day) and must still say so.
        logger.info(
            "meta_ads scheduler: org=%s period reach%s — calls=%s rows=%s pending=%s stopped=%s retry_at=%s",
            org_id, " up to date (partial week already refreshed today, closed weeks stored)"
            if not pr["calls"] and not pr["pending"] and not pr["stopped"] else "",
            pr["calls"], pr["rows"], pr["pending"], pr["stopped"], pr["retry_at"],
        )
    except MetaGraphError as exc:
        logger.warning("meta_ads scheduler: period reach FAILED for org=%s: %s", org_id, exc)
    except Exception as exc:
        logger.warning(
            "meta_ads scheduler: period reach unexpected error for org=%s: %s", org_id, exc, exc_info=True,
        )


async def meta_ads_daily_sync_job() -> None:
    """Async wrapper — runs the sync body in a thread to avoid loop
    starvation."""
    try:
        await asyncio.to_thread(_sync_job_sync)
    except Exception as exc:
        logger.error("meta_ads scheduler: job wrapper error: %s", exc, exc_info=True)


def _leadgen_retry_sync(*, cfg=None, admin_client_factory=None, service_factory=None) -> None:
    """Body of the inbox-drain job. Re-drives `meta_webhook_events` rows the
    receiver could not finish, then applies the LGPD retention purge.

    This is the half of the durability story the receiver cannot do itself:
    the receiver owes Meta a 200 within seconds, so a transient Graph error
    becomes an `error` row rather than a retry. Without this job those rows
    would sit forever and the lead would be lost anyway — the inbox is only
    worth having because something drains it."""
    cfg = cfg or settings
    org_id = _target_org_id(cfg=cfg)
    if org_id is None:
        logger.info("meta_leadgen retry: meta_ads_org_id not configured — skipping")
        return

    admin = (admin_client_factory or get_admin_client)()
    if admin is None:
        logger.warning("meta_leadgen retry: no admin client — skipping run")
        return

    if service_factory is None:
        from app.modules.meta_ads.services.leadgen_webhook_service import (
            LeadgenWebhookService,
        )

        service_factory = LeadgenWebhookService

    svc = service_factory(admin_supabase=admin)
    try:
        result = svc.drain_pending()
        purged = svc.purge_processed()
        if result.get("scanned") or purged:
            logger.info(
                "meta_leadgen retry: scanned=%d processed=%d failed=%d purged=%d",
                result.get("scanned", 0), result.get("processed", 0),
                result.get("failed", 0), purged,
            )
    except Exception as exc:  # noqa: BLE001
        logger.warning("meta_leadgen retry: run failed: %s", exc, exc_info=True)


async def meta_leadgen_retry_job() -> None:
    """Async wrapper — same thread-offload convention as the daily job."""
    try:
        await asyncio.to_thread(_leadgen_retry_sync)
    except Exception as exc:  # noqa: BLE001
        logger.error("meta_leadgen retry: job wrapper error: %s", exc, exc_info=True)


def configure() -> None:
    """Register the ``meta_ads`` scheduled jobs on the seed-side scheduler.
    Called from ``meta_ads/__init__.py``'s ``register()`` at import time —
    same pattern as ``youtube``/``email_marketing``. Idempotent.

    TWO jobs, deliberately on different cadences:
      - ``meta_ads_daily_sync`` (06:10 and 18:10) — the ads console + the lead-sync
        correctness backstop. Daily is right: ``sync_all`` makes ~70
        rate-limit-paced Graph calls.
      - ``meta_leadgen_retry`` (every 15m) — drains the webhook inbox. Cheap
        (one DB read; Graph only for rows that actually failed), so it can
        run often enough that a transient blip costs minutes, not a day.
    """
    # poll-budget: twice daily; ~70 Graph calls + 1 forms read + 2 batched reads per form with leads (unchanged rows are NOT rewritten); hierarchy + activities are multi-row upserts (~1 request per 500 rows); + ad insights: 1 Graph call (3 days, level=ad) + up to 6 history-backfill calls (5 days each, only while the ledger shows gaps) + ceil(delivered ads/50) lifetime calls, 1 multi-row upsert + 1 ledger insert per call + 1-2 ledger reads; + period reach: <= 6 Graph calls per run (partial-week refresh + missing closed weeks, then none) with 1 stored-periods read + 1 account read + 1 multi-row upsert per call, + 3 observation reads and <= 3 inserts in the hierarchy sync (rows only for changed objects); worst ~250 + ~60 + ~30 = ~340 DB calls/day; max added delay 0 (cadence unchanged); idle=fixed
    seed_scheduler.register(
        "meta_ads_daily_sync",
        meta_ads_daily_sync_job,
        cron="10 6,18 * * *",
    )
    # poll-budget: 15min; 1 call/tick (webhook inbox read); worst 96/day; max added delay 0 (cadence unchanged); idle=fixed
    seed_scheduler.register(
        "meta_leadgen_retry",
        meta_leadgen_retry_job,
        cron="*/15 * * * *",
    )
    logger.info(
        "meta_ads scheduler configured: sync '10 6,18 * * *', "
        "leadgen inbox retry '*/15 * * * *'"
    )


# Re-export seed lifecycle handles (same pattern as youtube/email_marketing).
start_scheduler = seed_scheduler.start_scheduler
stop_scheduler = seed_scheduler.stop_scheduler

__all__ = [
    "configure",
    "meta_ads_daily_sync_job",
    "start_scheduler",
    "stop_scheduler",
]
