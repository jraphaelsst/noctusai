"""Coverage derived from the ads_history_loads ledger (pure functions)."""
from datetime import date

from app.modules.meta_ads.services.history_coverage import (
    DayRange,
    chunked,
    coverage_status,
    covered_ranges,
    history_since,
    missing_ranges,
)

D = date.fromisoformat


def _load(since, until, ids=None):
    return {"date_since": since, "date_until": until, "object_ids": ids}


def test_adjacent_and_overlapping_loads_merge():
    loads = [_load("2026-11-10", "2026-11-14"), _load("2026-11-15", "2026-11-20"), _load("2026-11-01", "2026-11-03")]
    assert covered_ranges(loads) == [DayRange(D("2026-11-01"), D("2026-11-03")),
                                     DayRange(D("2026-11-10"), D("2026-11-20"))]


def test_an_ad_filtered_load_covers_only_its_ads_never_the_account():
    loads = [_load("2026-11-01", "2026-11-20", ["a1", "a2"])]
    assert covered_ranges(loads) == []
    assert covered_ranges(loads, ["a1"]) == [DayRange(D("2026-11-01"), D("2026-11-20"))]
    assert covered_ranges(loads, ["a1", "a3"]) == []
    # an account-wide load covers any ad set
    assert covered_ranges([_load("2026-11-01", "2026-11-02")], ["zz"]) == [DayRange(D("2026-11-01"), D("2026-11-02"))]


def test_missing_ranges_status_and_history_since():
    window = DayRange(D("2026-11-01"), D("2026-11-20"))
    covered = covered_ranges([_load("2026-11-05", "2026-11-09"), _load("2026-11-15", "2026-11-25")])
    assert missing_ranges(window, covered) == [DayRange(D("2026-11-01"), D("2026-11-04")),
                                               DayRange(D("2026-11-10"), D("2026-11-14"))]
    assert coverage_status(window, covered) == "partial"
    assert coverage_status(window, []) == "no_history"
    assert coverage_status(DayRange(D("2026-11-16"), D("2026-11-20")), covered) == "complete"
    assert history_since(covered, until=D("2026-11-20")) == D("2026-11-15")
    assert history_since(covered, until=D("2026-11-12")) is None


def test_chunked_newest_first_keeps_full_chunks_next_to_today():
    r = DayRange(D("2026-11-01"), D("2026-11-12"))
    assert chunked(r, 5) == [DayRange(D("2026-11-01"), D("2026-11-05")), DayRange(D("2026-11-06"), D("2026-11-10")),
                             DayRange(D("2026-11-11"), D("2026-11-12"))]
    assert chunked(r, 5, newest_first=True) == [DayRange(D("2026-11-08"), D("2026-11-12")),
                                                DayRange(D("2026-11-03"), D("2026-11-07")),
                                                DayRange(D("2026-11-01"), D("2026-11-02"))]
