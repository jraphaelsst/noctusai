"""The canonical text forms of dates and instants in the clients tables (one definition, shared with the organs that read them)."""
from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any, Optional


def iso_date(value: Any) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return str(value)[:10]


def to_date(value: Any) -> Optional[date]:
    text = iso_date(value)
    return date.fromisoformat(text) if text else None


def utc_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat()


def hhmm(value: Any) -> str:
    return str(value or "")[:5]


__all__ = ["hhmm", "iso_date", "to_date", "utc_iso"]
