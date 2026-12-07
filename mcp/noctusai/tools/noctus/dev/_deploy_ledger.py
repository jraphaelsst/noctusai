"""The deploy ledger: one `deploys.ndjson` row per confirmed `noctus.dev.deploy_image` run.

WHY (2026-12-04, methodology review "measure real speed, not perceived speed"): every DORA
metric needs a record of deploys, and `deploy_image` returned a status that nothing kept
(KB § PATTERNS/devops/sre-craft-canon.md §8). The tool now writes the record itself, so a
deploy that ran is a deploy that is counted - no separate call to forget.

WHERE: the orphan `origin/ledgers` branch through `_ledger_store.open_ledger` (git plumbing,
never a commit on dev; the suite's Fake is the file at `LEDGER_PATH`).
KB § PATTERNS/common/ledger-store.md.

ROW (one per confirmed run; a dry run writes none and says so):
  ts, product, revision (+ revision_from), tag, source, from_image, to_image,
  outcome ∈ OUTCOMES, status (the raw deploy_image status), exit_code, duration_s, session.

OUTCOMES (closed enum):
  deployed · rolled_back · rollback_failed · up_to_date
  refused     the run ended with the container untouched (a guard refusal or a pre-swap failure)
  unverified  the swap state is unknown (swap_unverified / SSH-lost) - or a status this module
              does not know yet: unknown is never counted as a success.

NEVER FATAL, NEVER SILENT: a ledger write that fails does not change the deploy result; it
shows as `ledger_status` (written | pending | spooled | skipped | error | unknown) and the
`ledger` detail (the row, the store result or the error) on the returned payload.

IDs vs THE PII GUARD: every ledger append is refused when a row carries a CPF/CNPJ/phone
shape (`_pii_guard`). A hex digest can contain an 11-digit run that is a valid CPF, which
would refuse that row. An id field that would trip the guard is stored grouped in 8-char
chunks joined by `_` (no digit run can reach 11) and listed in `pii_safe_encoded`;
`normalize_id` restores it (ids never contain `_`).
"""
from __future__ import annotations

import json
import logging
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from settings import LEDGER_ROOT

from ._pii_guard import find_pii

logger = logging.getLogger(__name__)

LEDGER_NAME = "deploys.ndjson"
# LEDGER_ROOT (never REPO_ROOT): repo-global append-only ledger. The Fake store's file;
# the Real store keys on LEDGER_NAME. The suite's conftest isolates it per test.
LEDGER_PATH = LEDGER_ROOT / "project-history" / LEDGER_NAME

OUTCOMES: tuple[str, ...] = ("deployed", "rolled_back", "rollback_failed", "up_to_date",
                             "refused", "unverified")
_DIRECT = {"deployed", "rolled_back", "rollback_failed", "up_to_date"}
_REFUSED = {"refused_catalog_scope", "refused_stale_toolkit", "compose_drift", "error"}
_UNVERIFIED = {"swap_unverified", "unverified"}
_ID_FIELDS = ("from_image", "to_image", "revision", "session")
_SHA_RE = re.compile(r"^[0-9a-f]{7,40}$")


def outcome_for(status: str | None) -> str | None:
    """deploy_image status → ledger outcome; None for a dry-run plan (no row)."""
    if status == "planned":
        return None
    if status in _DIRECT:
        return status
    if status in _REFUSED:
        return "refused"
    return "unverified"  # _UNVERIFIED, or a status added later: unknown is never a success


def normalize_id(value: str | None) -> str | None:
    return value.replace("_", "") if isinstance(value, str) else value


def _group(value: str) -> str:
    return "_".join(value[i:i + 8] for i in range(0, len(value), 8))


def _revision(result: dict[str, Any], tag: str) -> tuple[str | None, str | None]:
    for key, label in (("landed_revision", "landed_label"), ("source_revision", "pulled_label"),
                       ("intended_revision", "intended_label")):
        if result.get(key):
            return str(result[key]), label
    if tag and _SHA_RE.match(tag.lower()):
        return tag, "tag"
    return None, None


def build_row(result: dict[str, Any], *, product: str, tag: str, source: str,
              duration_s: float, session: str | None) -> dict[str, Any]:
    status = result.get("status")
    revision, revision_from = _revision(result, tag)
    row: dict[str, Any] = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "product": product,
        "revision": revision,
        "revision_from": revision_from,
        "tag": tag,
        "source": source,
        "from_image": result.get("current_image_id"),
        "to_image": result.get("new_image_id"),
        "outcome": outcome_for(status),
        "status": status,
        "exit_code": result.get("exit_code"),
        "duration_s": round(float(duration_s), 1),
        "session": session,
    }
    encoded = []
    for field in _ID_FIELDS:
        val = row.get(field)
        if isinstance(val, str) and find_pii(val):
            row[field] = _group(val)
            encoded.append(field)
    if encoded:
        row["pii_safe_encoded"] = encoded
    return row


def _open(ledger):
    if ledger is not None:
        return ledger
    from ._ledger_store import open_ledger  # noqa: PLC0415 - keep import-time light
    return open_ledger(LEDGER_NAME, LEDGER_PATH)


def record(result: dict[str, Any], *, product: str, tag: str, source: str, confirm: bool,
           duration_s: float, ledger=None, session: str | None = None) -> dict[str, Any]:
    """Return `{ledger_status, ledger}` for `result`; append the row unless it is a dry run or
    the fresh-subprocess hop already wrote its own. Never raises."""
    if result.get("executed_via") == "fresh_subprocess":
        if result.get("ledger_status"):
            detail = dict(result.get("ledger") or {})
            detail["written_by"] = "fresh_subprocess"
            return {"ledger_status": result["ledger_status"], "ledger": detail}
        return {"ledger_status": "unknown",
                "ledger": {"error": "the fresh subprocess returned no ledger_status; check "
                                    "noctus.dev.ledger_store action='read' name='deploys.ndjson'"}}
    if not confirm or outcome_for(result.get("status")) is None:
        return {"ledger_status": "skipped",
                "ledger": {"reason": "dry-run (confirm=False): nothing was deployed, no row"}}
    if session is None:
        session = os.environ.get("CLAUDE_CODE_SESSION_ID") or None
    row = build_row(result, product=product, tag=tag, source=source,
                    duration_s=duration_s, session=session)
    try:
        store = _open(ledger).append([json.dumps(row, ensure_ascii=False)],
                                     message=f"deploy: {product} {row['outcome']}")
    except Exception as exc:  # noqa: BLE001 - a ledger failure must never fail the deploy; returned below
        logger.warning("deploy ledger: row for %s not written: %s", product, exc)
        return {"ledger_status": "error",
                "ledger": {"row": row, "error": f"{type(exc).__name__}: {exc}"[:300]}}
    status = store.get("status") if isinstance(store, dict) else None
    ledger_status = {"pushed": "written", "written": "written", "unchanged": "written",
                     "pending": "pending", "spooled": "spooled"}.get(status or "", "error")
    detail: dict[str, Any] = {"row": row, "store": store}
    if ledger_status == "error":
        detail["error"] = f"unexpected store result status {status!r}"
    return {"ledger_status": ledger_status, "ledger": detail}


def read_rows_text() -> tuple[str, str | None]:
    """Dual-read the ledger: `(text, store_error)` (origin/ledgers ∪ the dev-path copy)."""
    from ._ledger_store import read_ledger_text  # noqa: PLC0415
    return read_ledger_text(LEDGER_NAME, Path(LEDGER_PATH))


__all__ = ["LEDGER_NAME", "LEDGER_PATH", "OUTCOMES", "outcome_for", "normalize_id",
           "build_row", "record", "read_rows_text"]
