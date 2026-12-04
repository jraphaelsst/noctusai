"""The pure grading function and the snapshot it reads.

ADR-1: the trigger snapshot is stored AS SEEN at decision time and never recomputed (the source rewrites the past: attribution
windows settle, days resync, the engine changes). Grading compares that stored number to an `after` snapshot the host supplies
through a port. No I/O here.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .types import BETTER_HIGHER, BETTER_LOWER, GRADE_IMPROVED, GRADE_INSUFFICIENT, GRADE_UNCHANGED, GRADE_WORSENED


@dataclass(frozen=True)
class Snapshot:
    """A metric as SEEN at one moment: `metric` (a host slug), `value`, the `window` it covers, its `source`, when captured,
    and the host's `definition_version` of how it was computed."""

    metric: str
    value: Optional[float]
    window: Optional[str] = None
    source: Optional[str] = None
    captured_at: Optional[str] = None
    definition_version: Optional[str] = None


@dataclass(frozen=True)
class GradeResult:
    grade: str
    before: Optional[float]
    after: Optional[float]
    delta: Optional[float]
    delta_pct: Optional[float]
    reason: Optional[str] = None


def grade_change(before: Optional[Snapshot], after: Optional[Snapshot], better: str, *, tolerance_pct: float = 5.0) -> GradeResult:
    """improved / worsened / unchanged / insufficient_data, with the numbers. `better` = which direction is good for the metric.

    insufficient_data (with a `reason`): no snapshot on a side, a missing value, or the two are of different metrics.
    A change within `tolerance_pct` of the trigger value is `unchanged`; from a zero trigger any difference is a change.
    """
    if better not in (BETTER_HIGHER, BETTER_LOWER):
        raise ValueError(f"better must be 'higher' or 'lower', got {better!r}")
    b = before.value if before else None
    a = after.value if after else None
    if before is None or b is None:
        return GradeResult(GRADE_INSUFFICIENT, b, a, None, None, "no_trigger_value")
    if after is None or a is None:
        return GradeResult(GRADE_INSUFFICIENT, b, a, None, None, "no_after_value")
    if before.metric != after.metric:
        return GradeResult(GRADE_INSUFFICIENT, b, a, None, None, "metric_mismatch")
    delta = a - b
    pct = None if b == 0 else delta / abs(b) * 100.0
    if delta == 0 or (pct is not None and abs(pct) <= tolerance_pct):
        return GradeResult(GRADE_UNCHANGED, b, a, delta, pct)
    good = delta > 0 if better == BETTER_HIGHER else delta < 0
    return GradeResult(GRADE_IMPROVED if good else GRADE_WORSENED, b, a, delta, pct)


__all__ = ["GradeResult", "Snapshot", "grade_change"]
