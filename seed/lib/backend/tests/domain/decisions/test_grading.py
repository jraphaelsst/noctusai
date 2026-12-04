"""The pure grading function: direction-aware, tolerance-aware, honest about missing data."""
from __future__ import annotations

import pytest

from noctusai_lib.domain.decisions import Snapshot, grade_change


def snap(value, metric="cpl"):
    return Snapshot(metric, value, "7d", "api", "2026-12-03T10:00:00+00:00")


@pytest.mark.parametrize("better,before,after,grade", [
    ("lower", 40.0, 30.0, "improved"),
    ("lower", 40.0, 50.0, "worsened"),
    ("higher", 10.0, 15.0, "improved"),
    ("higher", 10.0, 5.0, "worsened"),
    ("lower", 40.0, 41.0, "unchanged"),      # +2.5% is inside the 5% tolerance
    ("higher", 10.0, 10.0, "unchanged"),
])
def test_grade_by_direction_and_tolerance(better, before, after, grade):
    r = grade_change(snap(before), snap(after), better)
    assert r.grade == grade
    assert (r.before, r.after) == (before, after)
    assert r.delta == after - before
    assert r.delta_pct == pytest.approx((after - before) / before * 100)


def test_tolerance_is_configurable():
    assert grade_change(snap(40), snap(41), "lower", tolerance_pct=1).grade == "worsened"


def test_zero_trigger_any_change_counts_and_has_no_percentage():
    r = grade_change(snap(0.0), snap(3.0), "higher")
    assert (r.grade, r.delta, r.delta_pct) == ("improved", 3.0, None)
    assert grade_change(snap(0.0), snap(0.0), "higher").grade == "unchanged"


@pytest.mark.parametrize("before,after,reason", [
    (None, snap(1), "no_trigger_value"),
    (snap(None), snap(1), "no_trigger_value"),
    (snap(1), None, "no_after_value"),
    (snap(1), snap(None), "no_after_value"),
    (snap(1, "cpl"), snap(1, "leads"), "metric_mismatch"),
])
def test_insufficient_data_says_why(before, after, reason):
    r = grade_change(before, after, "lower")
    assert (r.grade, r.reason, r.delta) == ("insufficient_data", reason, None)


def test_a_bad_direction_is_a_programming_error():
    with pytest.raises(ValueError):
        grade_change(snap(1), snap(2), "sideways")
