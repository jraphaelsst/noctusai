"""Ad-level daily history coverage — derived from the ``ads_history_loads`` ledger (migration 384).

Every ad-level daily range pulled from Meta and stored in ``ads_insight_snapshots`` appends one ledger row
(``AdsSyncService.load_ad_daily``). "How far back is ad-level history guaranteed?" is DERIVED from those rows,
never kept as a hand-maintained watermark:

- a load filtered to some ads (``object_ids``) only covers those ads; a load with ``object_ids = NULL`` covers every
  ad of the account;
- for a set of ads, the covered days are the union of the ranges of the loads that cover ALL of them;
- ``history_since(..., until=d)`` = the first day of the contiguous covered run that contains ``d`` (``None`` when
  ``d`` itself is not covered).

A range counts even when Meta returned zero rows for it: Graph returns no row for a day without delivery, so "no
row" after a load is a fact, while "no row" without a load is unknown. Pure functions, no I/O.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any, Iterable, Mapping

_DAY = timedelta(days=1)


@dataclass(frozen=True)
class DayRange:
    since: date
    until: date

    @property
    def days(self) -> int:
        return (self.until - self.since).days + 1


def _as_date(value: Any) -> date:
    return value if isinstance(value, date) else date.fromisoformat(str(value)[:10])


def _covers(load: Mapping[str, Any], object_ids: Iterable[str] | None) -> bool:
    scope = load.get("object_ids")
    if scope is None:
        return True
    if object_ids is None:
        return False  # an ad-filtered load never covers "the whole account"
    return set(object_ids) <= set(scope)


def covered_ranges(loads: Iterable[Mapping[str, Any]], object_ids: Iterable[str] | None = None) -> list[DayRange]:
    """The merged (sorted, non-overlapping, non-adjacent) day ranges covered for ``object_ids``
    (``None`` = account-wide coverage only)."""
    ids = None if object_ids is None else sorted(set(object_ids))
    spans = sorted(
        (_as_date(r["date_since"]), _as_date(r["date_until"]))
        for r in loads if _covers(r, ids)
    )
    merged: list[list[date]] = []
    for lo, hi in spans:
        if merged and lo <= merged[-1][1] + _DAY:
            merged[-1][1] = max(merged[-1][1], hi)
        else:
            merged.append([lo, hi])
    return [DayRange(lo, hi) for lo, hi in merged]


def missing_ranges(window: DayRange, covered: list[DayRange]) -> list[DayRange]:
    """The parts of ``window`` no covered range contains, oldest first."""
    out: list[DayRange] = []
    cursor = window.since
    for r in covered:
        if r.until < cursor:
            continue
        if r.since > window.until:
            break
        if r.since > cursor:
            out.append(DayRange(cursor, min(r.since - _DAY, window.until)))
        cursor = max(cursor, r.until + _DAY)
        if cursor > window.until:
            return out
    if cursor <= window.until:
        out.append(DayRange(cursor, window.until))
    return out


def history_since(covered: list[DayRange], *, until: date) -> date | None:
    """First day of the contiguous covered run containing ``until``; ``None`` when ``until`` is not covered."""
    for r in covered:
        if r.since <= until <= r.until:
            return r.since
    return None


def coverage_status(window: DayRange, covered: list[DayRange]) -> str:
    """``complete`` | ``partial`` | ``no_history`` for ``window`` (the CHECK enum of ``ads_report_runs``)."""
    missing = missing_ranges(window, covered)
    if not missing:
        return "complete"
    if sum(m.days for m in missing) == window.days:
        return "no_history"
    return "partial"


def chunked(r: DayRange, size: int, *, newest_first: bool = False) -> list[DayRange]:
    """Split ``r`` into ``size``-day ranges. Oldest first, the newest one shorter; with
    ``newest_first`` the split is anchored at ``until`` instead (newest first, the OLDEST one
    shorter), so a capped backfill always loads full-size chunks next to what is covered."""
    out: list[DayRange] = []
    if newest_first:
        cursor = r.until
        while cursor >= r.since:
            start = max(cursor - timedelta(days=size - 1), r.since)
            out.append(DayRange(start, cursor))
            cursor = start - _DAY
        return out
    cursor = r.since
    while cursor <= r.until:
        end = min(cursor + timedelta(days=size - 1), r.until)
        out.append(DayRange(cursor, end))
        cursor = end + _DAY
    return out


__all__ = [
    "DayRange",
    "chunked",
    "coverage_status",
    "covered_ranges",
    "history_since",
    "missing_ranges",
]
