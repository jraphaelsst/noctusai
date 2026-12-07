"""noctus.dev.deploy_dora - DORA delivery metrics derived from the `deploys.ndjson` ledger.

READ-ONLY. The rows are written by `noctus.dev.deploy_image` itself (`_deploy_ledger`, one
row per confirmed run, on origin/ledgers). This report derives the DORA metrics those rows
can support, as listed in KB § PATTERNS/devops/sre-craft-canon.md §8:

  deploy_frequency  `deployed` rows per ISO week over the window (empty weeks are 0, shown)
  change_fail_rate  (rolled_back + rollback_failed) ÷ changes, where changes = deployed +
                    rolled_back + rollback_failed. `unverified` rows are excluded and counted.
                    The §8 formula also adds "deploys followed by a SEV1/2 within 24 h"; that
                    leg needs the incident log and is NOT joined here, so the value is a
                    rows-only lower bound (said in `note`).
  lead_time         commit timestamp (local `git show -s --format=%cI <sha>`) → the `deployed`
                    row carrying that revision. Rows without a revision, or whose commit is not
                    in the local clone, are counted as unmeasured with a reason - never dropped.

Not derivable from these rows (named in `not_derivable`, never faked): failed deployment
recovery time and deployment rework rate (both need incident / hotfix data).

Verdicts: `status` is `ok` when at least one change is in the window, `unmeasured` when
none is (a zero is never reported as a rate), `error` when the store cannot be read.

Why a new tool and not an existing reporter: `latency_report` reads per-request timings
from container logs and `gate_budget` is a declared timeout table; neither reads a ledger.

KB § PATTERNS/devops/sre-craft-canon.md §8 · KB § PATTERNS/common/ledger-store.md
"""
from __future__ import annotations

import json
import re
import statistics
import subprocess
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from typing import Any

from . import _deploy_ledger as _dl

_SHA_RE = re.compile(r"^[0-9a-f]{7,40}$")
_CHANGE = ("deployed", "rolled_back", "rollback_failed")
_FAILED = ("rolled_back", "rollback_failed")


def git_commit_time(sha: str) -> datetime | None:
    """Committer timestamp of `sha` in the ledger-root clone; None when unknown.
    Only a hex sha is ever passed to git (an allowlist, never a ref name or an option)."""
    if not isinstance(sha, str) or not _SHA_RE.match(sha):
        return None
    try:
        r = subprocess.run(["git", "show", "-s", "--format=%cI", sha], cwd=str(_dl.LEDGER_ROOT),
                           capture_output=True, text=True, timeout=20, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0 or not r.stdout.strip():
        return None
    try:
        return datetime.fromisoformat(r.stdout.strip())
    except ValueError:
        return None


def _parse_ts(ts: Any) -> datetime | None:
    try:
        dt = datetime.fromisoformat(str(ts))
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _week(dt: datetime) -> str:
    y, w, _ = dt.isocalendar()
    return f"{y}-W{w:02d}"


def _pct(values: list[float], q: float) -> float:
    s = sorted(values)
    k = (len(s) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(s) - 1)
    return round(s[lo] + (s[hi] - s[lo]) * (k - lo), 1)


def deploy_dora(
    *,
    weeks: int = 12,
    product: str | None = None,
    now: datetime | None = None,
    reader: Callable[[], tuple[str, str | None]] | None = None,
    commit_time: Callable[[str], datetime | None] | None = None,
) -> dict[str, Any]:
    """DORA delivery metrics over the last `weeks` ISO weeks (optionally one `product`)."""
    if not isinstance(weeks, int) or weeks < 1:
        return {"ok": False, "status": "error", "error": f"weeks must be an integer >= 1; got {weeks!r}"}
    now = now or datetime.now(timezone.utc)
    text, store_error = (reader or _dl.read_rows_text)()
    if store_error:
        return {"ok": False, "status": "error",
                "error": f"deploys.ndjson unreadable on origin/ledgers: {store_error}"}
    lookup = commit_time or git_commit_time

    # window = the current ISO week and the (weeks - 1) before it, Monday 00:00 UTC
    monday = (now - timedelta(days=now.isocalendar()[2] - 1)).replace(hour=0, minute=0, second=0,
                                                                       microsecond=0)
    since = monday - timedelta(weeks=weeks - 1)
    week_keys = [_week(since + timedelta(weeks=i)) for i in range(weeks)]

    rows: list[dict[str, Any]] = []
    malformed = 0
    for line in (text or "").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            malformed += 1
            continue
        ts = _parse_ts(row.get("ts")) if isinstance(row, dict) else None
        if ts is None:
            malformed += 1
            continue
        if not (since <= ts <= now) or (product and row.get("product") != product):
            continue
        rows.append({**row, "_ts": ts})

    outcomes = {o: 0 for o in _dl.OUTCOMES}
    for r in rows:
        if r.get("outcome") in outcomes:
            outcomes[r["outcome"]] += 1

    per_week = dict.fromkeys(week_keys, 0)
    for r in rows:
        if r.get("outcome") == "deployed":
            per_week[_week(r["_ts"])] = per_week.get(_week(r["_ts"]), 0) + 1
    deploys = outcomes["deployed"]

    changes = sum(outcomes[o] for o in _CHANGE)
    failed = sum(outcomes[o] for o in _FAILED)
    cfr = {
        "value": round(failed / changes, 3) if changes else None,
        "failed": failed, "changes": changes,
        "unverified_excluded": outcomes["unverified"],
        "verdict": "measured" if changes else "unmeasured",
        "note": ("rows-only lower bound: the sre-craft-canon §8 leg 'deploys followed by a SEV1/2 "
                 "within 24 h' needs the incident log and is not joined here"),
    }

    hours: list[float] = []
    reasons: dict[str, int] = {}
    for r in rows:
        if r.get("outcome") != "deployed":
            continue
        sha = _dl.normalize_id(r.get("revision"))
        if not sha:
            reasons["no_revision"] = reasons.get("no_revision", 0) + 1
            continue
        committed = lookup(str(sha).lower())
        if committed is None:
            reasons["commit_not_found"] = reasons.get("commit_not_found", 0) + 1
            continue
        if committed.tzinfo is None:
            committed = committed.replace(tzinfo=timezone.utc)
        hours.append(round((r["_ts"] - committed).total_seconds() / 3600, 1))
    lead = {
        "measured": len(hours), "unmeasured": sum(reasons.values()), "unmeasured_reasons": reasons,
        "p50_hours": _pct(hours, 0.5) if hours else None,
        "p90_hours": _pct(hours, 0.9) if hours else None,
        "mean_hours": round(statistics.fmean(hours), 1) if hours else None,
        "max_hours": max(hours) if hours else None,
        "verdict": "measured" if hours else "unmeasured",
    }

    return {
        "ok": True,
        "status": "ok" if changes else "unmeasured",
        "window": {"weeks": weeks, "since": since.isoformat(), "until": now.isoformat()},
        "product": product,
        "rows_in_window": len(rows),
        "malformed_rows": malformed,
        "outcomes": outcomes,
        "deploy_frequency": {"per_week": per_week, "deploys": deploys,
                             "mean_per_week": round(deploys / weeks, 2)},
        "change_fail_rate": cfr,
        "lead_time": lead,
        "not_derivable": {
            "failed_deployment_recovery_time": "needs incident start/recovery times (postmortems, "
                                               "sre-craft-canon §4); not in deploy rows",
            "deployment_rework_rate": "needs a hotfix-for-a-live-incident tag on the deploy; "
                                      "deploy rows carry none",
        },
    }


def register(server) -> None:
    @server.tool(
        name="noctus.dev.deploy_dora",
        description=(
            "DORA delivery metrics from the deploys.ndjson ledger (origin/ledgers; one row per confirmed "
            "noctus.dev.deploy_image run). READ-ONLY. Returns deploy_frequency (deployed rows per ISO week, "
            "empty weeks shown as 0), change_fail_rate ((rolled_back+rollback_failed) / changes; rows-only lower "
            "bound, the SEV1/2-within-24h leg is not joined; unverified rows excluded and counted), lead_time "
            "(commit timestamp -> deployed row, p50/p90/mean/max hours; rows without a revision or a local "
            "commit counted as unmeasured with a reason), not_derivable (recovery time, rework rate). "
            "status: ok | unmeasured (no change in the window, never a 0 rate) | error (store unreadable). "
            "Args: weeks (default 12), product (optional). CLI: --deploy-dora. "
            "KB § PATTERNS/devops/sre-craft-canon.md §8"
        ),
    )
    def _deploy_dora(weeks: int = 12, product: str | None = None) -> dict:
        return deploy_dora(weeks=weeks, product=product)


__all__ = ["deploy_dora", "git_commit_time", "register"]
