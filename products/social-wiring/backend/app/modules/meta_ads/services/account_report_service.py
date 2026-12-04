"""Meta Ads ACCOUNT report — read side of the weekly brief (roadmap meta-ads-analytics-2026-11, slice A).

Feeds the seed engine ``ads_kpis.build_account_report`` (``noctus.meta-ads-account/v1``) from STORAGE and
returns its dict untouched: zero KPI arithmetic here, so the app and the MCP tool read identical numbers.
No Graph call at all: the account view is built from what the daily sync already stored (the live path is the
MCP tool's, one property at a time), and ``coverage`` says which window days that storage backs.

Inputs, all org-scoped (the same tables as the per-property report):

- daily rows: ``ads_insight_snapshots`` (``level='ad'``, unbroken) of the WINDOW, every ad of the org;
- lifetime rows: ``ads_insight_windows`` (``window_kind='lifetime'``), as stored (never refreshed here);
- campaigns: ``ads_objects`` (``level='campaign'``, Meta no longer returning it = left out): objective + the
  CURRENT ``effective_status`` (active campaigns now / the all-paused flag);
- change log: the org's ``ads_activity_events`` inside the window (the engine keeps status flips and drops the
  actor: no person's name leaves this service in the account report);
- coverage: the ``ads_history_loads`` ledger over EVERY ad (``history_coverage``).

DI seam: ``AccountReportService(admin_supabase=..., now=...)`` (``KB § PATTERNS/backend/di-test-seam.md``).
"""
from __future__ import annotations

import logging
from datetime import date
from typing import Any
from uuid import UUID

from noctusai_lib.integrations.meta.ads_kpis import build_account_report

from app.modules.meta_ads.services.ad_keys import ONE_KEY, ONE_KEY_LABEL
from app.modules.meta_ads.services.history_coverage import (
    DayRange,
    coverage_status,
    covered_ranges,
    history_since,
    missing_ranges,
)
from app.modules.meta_ads.services.property_report_service import PropertyReportService, _parse_ts

logger = logging.getLogger(__name__)

#: ``ads_report_runs.scope_key`` of an account run (one account scope per org; migration 386).
ACCOUNT_SCOPE_KEY = "account"


class AccountReportService(PropertyReportService):
    def account_report(self, *, org_id: UUID, since: date, until: date) -> dict[str, Any]:
        """``{report, captured_at, coverage}`` for the org's whole ad account over ``[since, until]``."""
        objects = self._objects(org_id)
        ad_ids = sorted(o["object_id"] for o in objects if o.get("level") == "ad")
        window = DayRange(since, until)
        covered = covered_ranges(self._loads(org_id), ad_ids)
        missing = missing_ranges(window, covered)
        first_day = history_since(covered, until=until)

        daily = self._daily(org_id, ad_ids, since=since, until=until)
        lifetime = self._lifetime(org_id, ad_ids)
        campaigns = [
            {"id": o["object_id"], "name": o.get("name"), "objective": o.get("objective"),
             "effective_status": o.get("effective_status")}
            for o in objects if o.get("level") == "campaign" and not o.get("missing_since")
        ]
        report = build_account_report(
            [r["raw"] for r in lifetime if r.get("raw")],
            [r["raw"] for r in daily if r.get("raw")],
            key_of=ONE_KEY,
            key_label=ONE_KEY_LABEL,
            window_since=since.isoformat(),
            window_until=until.isoformat(),
            history_since=first_day.isoformat() if first_day else None,
            campaign_objectives={c["id"]: c["objective"] for c in campaigns if c["objective"]},
            campaigns=campaigns,
            activities=self._activity_dicts(self._activity_rows(org_id, since, until)),
            object_names={o["object_id"]: o["name"] for o in objects if o.get("name")},
        )
        captured = [c for c in (_parse_ts(r.get("captured_at")) for r in lifetime) if c]
        return {
            "report": report,
            # the OLDEST lifetime capture used: the honest freshness (lifetime rows are never refreshed here)
            "captured_at": min(captured).isoformat() if captured else None,
            "coverage": {
                "status": coverage_status(window, covered),
                "history_since": first_day.isoformat() if first_day else None,
                "window_missing": [{"since": m.since.isoformat(), "until": m.until.isoformat()} for m in missing],
                "window_missing_days": sum(m.days for m in missing),
                "live_source": False,
            },
        }


__all__ = ["ACCOUNT_SCOPE_KEY", "AccountReportService"]
