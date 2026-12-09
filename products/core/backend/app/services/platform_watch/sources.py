"""Where the platform watch gets its events: pure builders over ledger rows + the three small reads that feed them.

Idempotency lives in the `source_id` (the organ keeps one event per agent + source + source id): the same failure read again, or
read by two overlapping windows, gets the same id and so makes ONE event. A failure is bucketed by the ERROR'S OWN hour, never by
"now", so the 2 h look-back overlapping the previous tick does not duplicate it.

A routine that STAYS stopped has no error of its own to date an id by, so its id carries the current six-hour bucket: if the one
verdict of a bucket was lost, capped or quiet, the next bucket is a new event and is judged again (the told-in-24h rule keeps that from
becoming a mail every six hours).

Free text of a routine's error NEVER enters an event, a timer, a draft or an e-mail: only the exception CLASS name, strictly matched
(`error_class`). The ledger redacts what it knows how to redact; this module does not rely on that for what it forwards.

Only awake products (`products.ativo`) are collected, and the watch never reports on itself (its own tick job).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Iterable, Mapping

from noctusai_lib.integrations.persistence.paging import iter_paged_rows

from app.services.operations_service import active_product_slugs, overdue_since, parse_ts

AGENT_KEY = "platform_watch"
TICK_JOB = "core_agent_inbox_tick"   # the watch's own job: excluded, or its own failure would feed itself
LOOKBACK = timedelta(hours=2)
STOPPED_PRODUCT_AT = 3               # this many missing routines of one product are reported as one event
SOURCE_RUNS, SOURCE_JOBS = "scheduler_runs", "scheduler_jobs"


@dataclass(frozen=True)
class Candidate:
    subject: str
    source: str
    source_id: str
    payload: Mapping[str, Any]


def _hour(ts: datetime) -> str:
    return ts.strftime("%Y%m%dT%H")


def _minute(ts: datetime) -> str:
    return ts.strftime("%Y%m%dT%H%M")


def _bucket(now: datetime) -> str:
    """The six-hour UTC bucket of `now`: a still-stopped routine is re-judged once per bucket, never once forever."""
    utc = now.astimezone(timezone.utc)
    return f"{utc.strftime('%Y%m%d')}b{utc.hour // 6}"


_CLASS = re.compile(r"^((?:[A-Za-z_][A-Za-z0-9_]*\.)*[A-Z][A-Za-z0-9_]*(?:Error|Exception|Timeout|Exit|Warning))(?=:|\s|$)")


def error_class(text: object) -> str:
    """The exception class name at the start of a run's error text, or "" -- nothing else of the text is ever kept."""
    found = _CLASS.match(str(text or "").strip())
    return found.group(1)[:80] if found else ""


def _watchable(product: Any, job: Any, awake: set[str]) -> bool:
    return bool(product) and bool(job) and str(product) in awake and not (product == "core" and job == TICK_JOB)


def failed_routine_events(rows: Iterable[Mapping[str, Any]], awake: set[str], since: datetime) -> list[Candidate]:
    seen: dict[str, Candidate] = {}
    for row in rows:
        started = parse_ts(row.get("started_at"))
        if started is None or started < since or row.get("status") != "error" or not _watchable(row.get("product"), row.get("job"), awake):
            continue
        product, job = str(row["product"]), str(row["job"])
        sid = f"{product}:{job}:erro:{_hour(started)}"
        prior = seen.get(sid)
        if prior is None or parse_ts(prior.payload["since"]) > started:  # the earliest error of the hour names "since"
            seen[sid] = Candidate(f"rotina:{product}:{job}", SOURCE_RUNS, sid, {
                "kind": "erro", "product": product, "job": job, "since": started.isoformat(), "error_class": error_class(row.get("error"))})
    return list(seen.values())


def missing_routine_events(routines: Iterable[Mapping[str, Any]], awake: set[str], now: datetime) -> list[Candidate]:
    out: list[Candidate] = []
    for row in routines:
        if not _watchable(row.get("product"), row.get("job"), awake):
            continue
        due = overdue_since(dict(row), parse_ts(row.get("last_started_at")), now)
        if due is None:
            continue
        product, job = str(row["product"]), str(row["job"])
        out.append(Candidate(f"rotina:{product}:{job}", SOURCE_JOBS, f"{product}:{job}:faltou:{_minute(due)}:{_bucket(now)}", {
            "kind": "faltou", "product": product, "job": job, "since": due.isoformat(), "error_class": ""}))
    return out


def stopped_product_events(missing: list[Candidate], now: datetime) -> list[Candidate]:
    by_product: dict[str, list[Candidate]] = {}
    for cand in missing:
        by_product.setdefault(str(cand.payload["product"]), []).append(cand)
    out: list[Candidate] = []
    for product, group in sorted(by_product.items()):
        if len(group) >= STOPPED_PRODUCT_AT:
            first = min(parse_ts(c.payload["since"]) for c in group)
            out.append(Candidate(f"produto:{product}", SOURCE_JOBS, f"{product}:paradas:{_hour(first)}:{_bucket(now)}", {
                "kind": "paradas", "product": product, "job": "", "since": first.isoformat(), "error_class": ""}))
    return out


class SupabaseWatchReader:
    """The three reads of one collection (products, errors of the last 2 h, every routine with its latest run): 3 calls when idle."""

    def __init__(self, db: Any) -> None:
        self._db = db

    def awake(self) -> set[str]:
        return active_product_slugs(self._db)

    def recent_errors(self, since: datetime) -> list[dict]:
        return list(iter_paged_rows(
            lambda a, b: self._db.table("scheduler_runs").select("id, product, job, started_at, status, error")
            .eq("status", "error").gte("started_at", since.isoformat()).order("id").range(a, b).execute().data,
            label="scheduler error runs"))

    def routines(self) -> list[dict]:
        return list(self._db.rpc("platform_watch_routines", {}).execute().data or [])


def collect(reader: SupabaseWatchReader, now: datetime) -> list[Candidate]:
    awake = reader.awake()
    missing = missing_routine_events(reader.routines(), awake, now)
    return failed_routine_events(reader.recent_errors(now - LOOKBACK), awake, now - LOOKBACK) + missing + stopped_product_events(missing, now)
