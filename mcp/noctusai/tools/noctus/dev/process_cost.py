"""noctus.dev.process_cost - is our own process paying its debt down, or growing it? READ-ONLY.

The three signals of KB § PATTERNS/common/methodology-gc.md § Process-cost watch, over the last 28 days and the 28 before:
  findings      opened / closed per living findings ledger, awake products only (`found_at` / `closed_at` of its rows)
  wall_commits  commits that exist only to satisfy a gate / all non-merge commits on origin/dev, by SUBJECT (a heuristic:
                `WALL_RE`; the merge queue's own `[auto]` commits are a mechanism, not a wall)
  context       CLAUDE.md words and section 1 rules against the keeper's own caps
What cannot be read is `unmeasured` with the reason, never 0.
"""
from __future__ import annotations

import re
import subprocess
from collections.abc import Callable, Iterable
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

WINDOW_DAYS = 28
NEAR_CAP = 0.95
WALL_RE = re.compile(r"^fix\(ci\)|\bkb-counts\b|\b(ratchet|baseline)s?\b.*\b(bump|refresh|regenerat|updat)|"
                     r"\b(bump|refresh|regenerat\w*|updat\w*)\b.*\b(ratchet|baseline)s?\b|\brenumber|\bledger-only\b|"
                     r"\bclose\w* .*\bpointers?\b", re.IGNORECASE)


def is_wall(subject: str) -> bool:
    if "[auto]" in subject or re.match(r"feat|fix(?!\(ci\))", subject):
        return False  # a mechanism, or real work that merely mentions a gate
    return bool(WALL_RE.search(subject))


def _git_subjects(root: Path) -> Callable[[datetime, datetime], list[str]]:
    def subjects(since: datetime, until: datetime) -> list[str]:
        r = subprocess.run(["git", "-C", str(root), "log", "origin/dev", "--no-merges", "--format=%s",
                            f"--since={since.isoformat()}", f"--until={until.isoformat()}"],
                           capture_output=True, text=True, timeout=60, check=False)
        if r.returncode != 0:
            raise RuntimeError(r.stderr.strip()[:160] or "git log failed")
        return r.stdout.splitlines()
    return subjects


def awake_rows(rows: Iterable[dict], asleep: set[str]) -> list[dict]:
    """The owner's switch: an asleep product's findings are nobody's debt until it wakes."""
    return [r for r in rows if r.get("scope") not in asleep]


def _all_ledgers(root: Path) -> dict[str, Callable[[], Iterable[dict]]]:
    from . import findings_ledger as fl
    from .absorption_sources import load_asleep
    asleep = load_asleep(root)
    return {name: (lambda lt=lt: awake_rows(fl.load(lt, root).values(), asleep)) for name, lt in fl.ledgers().items()}


def _day(value: Any) -> datetime | None:
    try:
        d = datetime.fromisoformat(str(value))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _findings(read: Callable[[], Iterable[dict]], now: datetime) -> dict[str, Any]:
    try:
        rows = list(read())
    except Exception as exc:  # noqa: BLE001 - surfaced as unmeasured, never a zero
        return {"verdict": "unmeasured", "why": f"{type(exc).__name__}: {exc}"[:160]}
    mid, start = now - timedelta(days=WINDOW_DAYS), now - timedelta(days=2 * WINDOW_DAYS)

    def count(field: str, a: datetime, b: datetime) -> int:
        return sum(1 for r in rows if (d := _day(r.get(field))) and a < d <= b)
    opened, closed = count("found_at", mid, now), count("closed_at", mid, now)
    grew_before = count("found_at", start, mid) > count("closed_at", start, mid)
    verdict = "quiet" if not opened and not closed else ("growing" if opened > closed else "paying_down")
    return {"opened": opened, "closed": closed, "ratio": round(opened / closed, 2) if closed else None,
            "open_now": sum(1 for r in rows if r.get("status") in ("open", "in-progress")),
            "undated": sum(1 for r in rows if not _day(r.get("found_at"))),
            "verdict": verdict, "two_months_in_a_row": verdict == "growing" and grew_before}


def _walls(commits: Callable[[datetime, datetime], list[str]], now: datetime) -> dict[str, Any]:
    mid, start = now - timedelta(days=WINDOW_DAYS), now - timedelta(days=2 * WINDOW_DAYS)
    try:
        cur, prev = commits(mid, now), commits(start, mid)
    except Exception as exc:  # noqa: BLE001 - surfaced as unmeasured, never a zero
        return {"verdict": "unmeasured", "why": f"{type(exc).__name__}: {exc}"[:160]}
    if not cur:
        return {"verdict": "unmeasured", "why": "no commit on origin/dev in the window"}
    walls = [s for s in cur if is_wall(s)]
    share = round(len(walls) / len(cur), 3)
    before = round(sum(map(is_wall, prev)) / len(prev), 3) if prev else None
    direction = "unknown" if before is None else ("rising" if share > before else "falling" if share < before else "flat")
    return {"verdict": "measured", "walls": len(walls), "commits": len(cur), "share": share, "previous_share": before,
            "direction": direction, "examples": walls[:5], "note": "counted by commit subject: a heuristic"}


def _context(root: Path) -> dict[str, Any]:
    from . import compliance as c
    try:
        text = (root / "CLAUDE.md").read_text(encoding="utf-8")
    except OSError as exc:
        return {"verdict": "unmeasured", "why": f"CLAUDE.md: {type(exc).__name__}"}
    rules, inside = 0, False
    for line in text.splitlines():
        if c._CLAUDE_MD_SECTION1_RE.match(line):
            inside = True
        elif inside and c._CLAUDE_MD_NEXT_SECTION_RE.match(line):
            break
        elif inside and line.startswith("- "):
            rules += 1
    words, wcap, rcap = len(text.split()), c._CLAUDE_MD_MAX_WORDS, c._CLAUDE_MD_MAX_S1_RULES
    near = words > wcap * NEAR_CAP or rules > rcap * NEAR_CAP
    return {"verdict": "near_cap" if near else "inside", "words": words, "words_cap": wcap, "rules": rules, "rules_cap": rcap}


def process_cost(*, now: datetime | None = None, root: Path | None = None,
                 ledgers: dict[str, Callable[[], Iterable[dict]]] | None = None,
                 commits: Callable[[datetime, datetime], list[str]] | None = None) -> dict[str, Any]:
    if root is None:
        from settings import REPO_ROOT
        root = Path(REPO_ROOT)
    now = now or datetime.now(timezone.utc)
    findings = {n: _findings(read, now) for n, read in (_all_ledgers(root) if ledgers is None else ledgers).items()}
    walls, ctx = _walls(commits or _git_subjects(root), now), _context(root)

    act, summary = [], []
    for name, f in findings.items():
        if f["verdict"] == "unmeasured":
            summary.append(f"{name}: unmeasured - {f['why']}")
            continue
        summary.append(f"{name}: {f['opened']} opened, {f['closed']} closed, {f['open_now']} open now ({f['verdict']})")
        if f["two_months_in_a_row"]:
            act.append(f"{name} opened more than it closed two months in a row: fix upstream, or demote/delete the gate")
    if walls["verdict"] == "unmeasured":
        summary.append(f"wall commits: unmeasured - {walls['why']}")
    else:
        summary.append(f"wall commits: {walls['walls']} of {walls['commits']} ({walls['share']:.1%}), {walls['direction']}")
        if walls["direction"] == "rising":
            act.append("wall commits are rising: a mechanism is missing or broken")
    if ctx["verdict"] == "unmeasured":
        summary.append(f"auto-loaded context: unmeasured - {ctx['why']}")
    else:
        summary.append(f"auto-loaded context: {ctx['words']}/{ctx['words_cap']} words, {ctx['rules']}/{ctx['rules_cap']} rules")
        if ctx["verdict"] == "near_cap":
            act.append("CLAUDE.md is near its cap: consolidate a rule family")
    return {"ok": True, "window_days": WINDOW_DAYS, "until": now.isoformat(), "findings": findings,
            "wall_commits": walls, "context": ctx, "act": act, "summary": summary}


def register(server) -> None:
    @server.tool(
        name="noctus.dev.process_cost",
        description=(
            "Is our own process paying its debt down or growing it? READ-ONLY, last 28 days vs the 28 before: findings "
            "opened / closed per living ledger, wall commits (commits that only satisfy a gate, counted by subject) / "
            "all origin/dev commits, CLAUDE.md words and rules against their caps. `summary` = plain lines, `act` = what "
            "crossed its threshold; anything unreadable is `unmeasured` with the reason. Used by /gc. "
            "CLI: --process-cost. KB § PATTERNS/common/methodology-gc.md"
        ),
    )
    def _process_cost() -> dict:
        return process_cost()


__all__ = ["is_wall", "process_cost", "register"]
