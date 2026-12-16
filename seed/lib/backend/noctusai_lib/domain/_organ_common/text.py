"""Text helpers shared by the organs: PostgREST-safe search terms, CSV cells, document masking (re-export)."""
from __future__ import annotations

import re
from typing import Any

# The display mask lives with the document primitives (public); re-exported here for the organs.
from noctusai_lib.primitives.identificador import mask_doc

# Formula-injection leads: ASCII + full-width look-alikes (spreadsheets fold them), tab / CR / LF.
_FORMULA_LEAD = ("=", "+", "-", "@", "＝", "＋", "－", "＠", "\t", "\r", "\n")
_LEADING_BLANKS = " \t\r\n 　"


def like_term(q: str) -> str:
    """A safe ILIKE pattern for a user search term (no wildcards / PostgREST operators from the user)."""
    cleaned = re.sub(r"[%_,()*\\.:\"]", " ", q or "").strip()
    return f"%{cleaned}%"


def like_term_wildcard(q: str) -> str:
    """Like `like_term`, but each operator / wildcard character becomes a `%`.

    A SKU typed as `A.B` still finds `A.B_C`; PostgREST operator characters never reach the filter.
    """
    cleaned = re.sub(r"[%_,()*\\.:\"]+", "%", (q or "").strip())
    return f"%{cleaned.strip('%')}%"


def csv_safe(value: Any) -> str:
    """One cell: text a spreadsheet would read as a formula is neutralised with a leading `'`.

    Covers the ASCII leads, their full-width look-alikes, and the same leads hidden behind leading
    whitespace (`" =1+1"`).
    """
    text = "" if value is None else str(value)
    probe = text.lstrip(_LEADING_BLANKS)
    if text.startswith(_FORMULA_LEAD) or (probe and probe.startswith(_FORMULA_LEAD)):
        return "'" + text
    return text


__all__ = ["csv_safe", "like_term", "like_term_wildcard", "mask_doc"]
