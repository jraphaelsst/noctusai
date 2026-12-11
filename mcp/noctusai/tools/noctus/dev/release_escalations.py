"""release_escalations: one telemetry row each time the release lane goes to the owner, with its category.

WHY (2026-12-11). The owner: "most of these questions the queue stopped for could have being answered without me." The
rubric (KB release-steward.md § 10) names the six questions that ARE the owner's (money, prod schema/data, messages to people,
new exposure surfaces, legal/consent, product scope). To find the escalations the rubric says were NOT the owner's, every
escalation - a steward question and an auto-cut hold alike - is logged with its category and whether the rubric owns it.
`report` lists the ones it does not: that list is the tuning input for the rubric and for the steward's judgement.

Local to the machine that holds the steward lease (like `release-steward.ndjson`); never raises into the caller.
KB: PATTERNS/devops/release-steward.md § 10.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Callable

from .release_risk import OTHER_CATEGORIES, RUBRIC_CATEGORIES

FILE = "release-escalations.ndjson"
KINDS = ("question", "hold")
CATEGORIES = (*RUBRIC_CATEGORIES, *OTHER_CATEGORIES, "other")


def path(env: dict[str, str] | None = None) -> Path:
    e = env if env is not None else os.environ
    return Path(e.get("NOCTUS_STEWARD_DIR") or Path.home() / ".noctus") / FILE


def record(kind: str, category: str, summary: str, *, slug: str | None = None, source: str = "steward",
           file: Path | None = None, clock: Callable[[], float] = time.time) -> dict[str, Any]:
    """Append one row. Refuses an unknown kind/category (the enum is the point); `rubric_owner` is derived, never passed."""
    if kind not in KINDS:
        return {"ok": False, "status": "error", "error": f"kind must be one of {KINDS}; got {kind!r}"}
    if category not in CATEGORIES:
        return {"ok": False, "status": "error",
                "error": f"category must be one of {CATEGORIES}; got {category!r} (use 'other' when none fits - it is reported)"}
    if not (summary or "").strip():
        return {"ok": False, "status": "error", "error": "summary is required: one line saying what was escalated"}
    row = {"ts": clock(), "kind": kind, "category": category, "rubric_owner": category in RUBRIC_CATEGORIES,
           "summary": summary.strip()[:300], "slug": slug, "source": source}
    target = file or path()
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, sort_keys=True) + "\n")
    except OSError as exc:
        return {"ok": False, "status": "error", "error": f"cannot write {target}: {exc}"}
    return {"ok": True, "status": "recorded", "row": row}


def read(file: Path | None = None, since: float | None = None) -> list[dict[str, Any]]:
    target = file or path()
    if not target.exists():
        return []
    rows: list[dict[str, Any]] = []
    for ln in target.read_text(encoding="utf-8").splitlines():
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if isinstance(r, dict) and (since is None or float(r.get("ts") or 0) >= since):
            rows.append(r)
    return rows


def report(file: Path | None = None, since: float | None = None) -> dict[str, Any]:
    """Counts per category and the rows the rubric does NOT own (the ones to learn from)."""
    rows = read(file, since)
    by: dict[str, dict[str, int]] = {}
    for r in rows:
        by.setdefault(str(r.get("category")), {}).setdefault(str(r.get("kind")), 0)
        by[str(r.get("category"))][str(r.get("kind"))] += 1
    not_rubric = [r for r in rows if not r.get("rubric_owner")]
    return {"ok": True, "status": "ok" if rows else "empty", "total": len(rows), "by_category": by,
            "not_rubric_questions": [r for r in not_rubric if r.get("kind") == "question"],
            "not_rubric_holds": len([r for r in not_rubric if r.get("kind") == "hold"]),
            "next": ("each not_rubric_questions row is a question the steward took to the owner that the rubric says it "
                     "should have decided: answer it from evidence next time, or change the rubric if the rubric is wrong")}


def register(server) -> None:
    @server.tool(
        name="noctus.dev.release_escalation",
        description=(
            "Release-lane escalation telemetry. action=record kind=question|hold category=<money|prod_schema_data|"
            "messages_to_people|new_exposure_surface|legal_consent|product_scope|infra_config|unclassified|"
            "predeploy_not_clean|process|other> summary=<one line> [slug]: append one row (WRITE, local file). "
            "action=report [since_hours]: counts per category + the questions the rubric does NOT own. Call `record` every "
            "time you take a question to the owner. CLI: --release-escalation. KB § PATTERNS/devops/release-steward.md § 10"
        ),
    )
    def _release_escalation(action: str = "report", kind: str = "question", category: str = "other", summary: str = "",
                            slug: str | None = None, since_hours: float | None = None) -> dict:
        if action == "record":
            return record(kind, category, summary, slug=slug)
        if action == "report":
            return report(since=(time.time() - since_hours * 3600) if since_hours else None)
        return {"ok": False, "status": "error", "error": f"unknown action {action!r} (record|report)"}


__all__ = ["CATEGORIES", "KINDS", "path", "read", "record", "register", "report"]
