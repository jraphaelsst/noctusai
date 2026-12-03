"""Meta Ads report runs — the report's HISTORY (roadmap meta-ads-analytics-2026-11, phase 2 refinement).

A run is one computed report kept as it was: ``ads_report_runs`` (migration 384), immutable, written ONLY through
the seed transition-log RPC ``ads_report_run_create`` -- the run row and its seq-1 ``created`` event
(``ads_report_run_events``, ``data.intent = "ads_report_run_recorded"``) land in ONE transaction (EOA E1,
``KB § PATTERNS/backend/transition-log.md``). The app never hand-writes either table.

What a run stores is the report endpoint's payload verbatim (``report`` = the seed engine's
``noctus.meta-ads-kpis/v1`` dict, ``activity`` / ``adsets`` / ``captured_at`` / ``coverage``): no KPI is computed
here, and no lead PII exists in it (Meta aggregates + ad / ad-set / campaign ids and names).

Run-over-run comparison is the seed engine's job, never this module's:
NOC-REMEDIATE[meta-ads-run-diff]: the seed is gaining ``ads_kpis.diff_reports(base, head)`` (slice
feat/meta-ads-p2r-seed). When it is on dev, the diff endpoint calls ``diff_reports(base["report"]["report"],
head["report"]["report"])`` over two runs ``get`` returns -- no local diff logic. -- 2026-12-02

DI seam: ``ReportRunService(admin_supabase=..., log=...)`` -- ``log`` defaults to the seed
``SupabaseTransitionLog`` over the schema-scoped admin client; tests pass the seed Fake.
"""
from __future__ import annotations

import logging
from datetime import date
from typing import Any
from uuid import UUID

from noctusai_lib.domain.transition_log import TransitionLogConfig, make_transition_log
from pydantic_core import to_jsonable_python

logger = logging.getLogger(__name__)

_SCHEMA = "social_wiring"
_TABLE = "ads_report_runs"
#: The intent of a run's creation event (``data.intent``); the primitive's event type is ``created``.
RUN_RECORDED_INTENT = "ads_report_run_recorded"
#: ``account`` = the whole ad account (migration 386); its ``scope_key`` is ``ACCOUNT_SCOPE_KEY``.
SCOPE_KINDS = ("property", "campaign", "account")
ACTOR_KINDS = ("user", "integration", "system")
#: Runs one list call returns at most.
MAX_LIST = 200

#: The aggregate rendered in migration 384 (``ads_report_run_events`` + its RPCs), state =
#: ``ads_report_runs.coverage_status``. Re-render the migration from THIS config, never hand-edit it.
RUN_LOG = TransitionLogConfig(
    schema=_SCHEMA,
    aggregate="ads_report_run",
    state_table=_TABLE,
    state_column="coverage_status",
    state_updated_at_column=None,
    actor_kinds=ACTOR_KINDS,
)

_SUMMARY_COLUMNS = (
    "id,org_id,scope_kind,scope_key,window_since,window_until,schema_version,source,coverage_status,"
    "history_since,created_by,created_by_kind,created_at"
)


class ReportRunError(Exception):
    """The run was refused by the transition-log RPC (``code`` = its refusal code)."""

    def __init__(self, code: str | None, detail: str | None = None) -> None:
        super().__init__(f"report run refused: {code} {detail or ''}".strip())
        self.code = code
        self.detail = detail


class ReportRunService:
    def __init__(self, *, admin_supabase: Any, log: Any | None = None) -> None:
        self._sw = admin_supabase.schema(_SCHEMA)
        self._log = log if log is not None else make_transition_log("supabase", cfg=RUN_LOG, client=self._sw)

    def record(
        self,
        *,
        org_id: UUID,
        scope_kind: str,
        scope_key: str,
        since: date,
        until: date,
        payload: dict[str, Any],
        actor_id: UUID | None,
        actor_kind: str,
        event_id: UUID | None = None,
    ) -> tuple[dict[str, Any], bool]:
        """Store ``payload`` (the report endpoint's body) as a new run. Returns ``(run, replayed)``:
        a repeated ``event_id`` returns the run it created the first time, nothing is written twice."""
        report = payload.get("report") or {}
        coverage = payload.get("coverage") or {}
        row = {
            "scope_kind": scope_kind,
            "scope_key": scope_key,
            "window_since": since.isoformat(),
            "window_until": until.isoformat(),
            "schema_version": str(report.get("schema") or "unknown"),
            "source": "app",
            "coverage_status": coverage.get("status") or "no_history",
            "history_since": coverage.get("history_since"),
            "report": to_jsonable_python(payload),
            "created_by": str(actor_id) if actor_id else None,
            "created_by_kind": actor_kind,
        }
        outcome = self._log.create(
            str(org_id), row,
            data={
                "intent": RUN_RECORDED_INTENT,
                "scope_kind": scope_kind,
                "scope_key": scope_key,
                "window_since": row["window_since"],
                "window_until": row["window_until"],
                "schema_version": row["schema_version"],
                "source": "app",
            },
            actor_id=actor_id, actor_kind=actor_kind, event_id=event_id,
        )
        if outcome.status not in ("ok", "replayed"):
            logger.error("ads report run refused for org=%s %s/%s: %s %s", org_id, scope_kind, scope_key,
                         outcome.code, outcome.detail)
            raise ReportRunError(outcome.code, outcome.detail)
        run_id = (outcome.event or {}).get("entity_id")
        run = self.get(org_id=org_id, run_id=UUID(str(run_id))) if run_id else None
        if run is None:
            raise ReportRunError("not_readable", f"run {run_id} written but not readable back")
        return run, outcome.status == "replayed"

    def list(self, *, org_id: UUID, scope_kind: str, scope_key: str, limit: int = 50) -> list[dict[str, Any]]:
        """The scope's runs, newest first, WITHOUT the report body."""
        resp = (
            self._sw.table(_TABLE)
            .select(_SUMMARY_COLUMNS)
            .eq("org_id", str(org_id))
            .eq("scope_kind", scope_kind)
            .eq("scope_key", scope_key)
            .order("created_at", desc=True)
            .range(0, max(1, min(limit, MAX_LIST)) - 1)
            .execute()
        )
        return list(resp.data or [])

    def get(self, *, org_id: UUID, run_id: UUID) -> dict[str, Any] | None:
        """One run of the org (with its report), or ``None`` (absent, or another org's)."""
        resp = (
            self._sw.table(_TABLE)
            .select(f"{_SUMMARY_COLUMNS},report")
            .eq("org_id", str(org_id))
            .eq("id", str(run_id))
            .range(0, 0)
            .execute()
        )
        rows = resp.data or []
        return rows[0] if rows else None


__all__ = [
    "ACTOR_KINDS",
    "MAX_LIST",
    "RUN_LOG",
    "RUN_RECORDED_INTENT",
    "ReportRunError",
    "ReportRunService",
    "SCOPE_KINDS",
]
