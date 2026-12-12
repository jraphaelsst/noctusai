"""`FactLogConfig` -- what differs between two append-only fact tables.

A FACT table records things that happened (a lead qualified, a reply sent, a visit's outcome) as dated,
immutable rows. Unlike the transition log there is no STATE row it explains: the facts ARE the record, and the
metrics are computed from them. What the seed owns is the immutability (UPDATE / DELETE / TRUNCATE refused for
everyone, service_role included), the ONE gated LGPD erasure (`<table>_erase_subject`), the service-role-only
posture, and the guard probes. The product owns its columns.

The config is written into the render as a `-- fact-log-config: {json}` marker line: `verify_db_guards` and the
keepers re-derive the guard probes from it (`fact_log_guard_probes`), so a product never hand-writes a probe for
the render's guards.

* ``subject`` -- the columns an LGPD erasure can name (any non-empty subset, matched with AND: e.g. a contato's
  facts, or a lead's). At least one.
* ``probe_row`` -- ``(column, SQL expression)`` pairs that make ONE valid row besides ``org_id`` and the subject
  columns (the probes fill those with fresh values). Pure SQL expressions (``'lead_pronto'``, ``now()``,
  ``'noc-probe-' || gen_random_uuid()::text``): the probes insert this row inside a rolled-back transaction.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from typing import Any, Mapping

_IDENT = re.compile(r"^[a-z_][a-z0-9_]*$")

#: Types a subject column may have (cast targets in the rendered SQL).
SUBJECT_TYPES: tuple[str, ...] = ("uuid", "text", "bigint", "integer")
#: `tier:` values a fact table may declare (KB § PATTERNS/security/access-tiers.md).
TIERS: tuple[str, ...] = ("org", "service", "platform")
#: Longest table name: room for the derived objects (`guard_<t>_append_only` = +18) under Postgres' 63-byte limit.
MAX_TABLE_LEN = 40


def _ident(value: Any, what: str) -> str:
    if not isinstance(value, str) or not _IDENT.match(value):
        raise ValueError(f"FactLogConfig.{what} must be a bare lowercase identifier, got {value!r}")
    return value


@dataclass(frozen=True)
class SubjectColumn:
    """One column an LGPD erasure may name."""

    name: str
    type: str = "uuid"

    def __post_init__(self) -> None:
        _ident(self.name, "subject.name")
        if self.type not in SUBJECT_TYPES:
            raise ValueError(f"FactLogConfig.subject {self.name!r}: type must be one of {SUBJECT_TYPES}, got {self.type!r}")


@dataclass(frozen=True)
class FactLogConfig:
    schema: str
    table: str
    subject: tuple[SubjectColumn, ...]
    probe_row: tuple[tuple[str, str], ...] = ()
    org_column: str = "org_id"
    tier: str = "org"

    def __post_init__(self) -> None:
        _ident(self.schema, "schema")
        _ident(self.table, "table")
        _ident(self.org_column, "org_column")
        if len(self.table) > MAX_TABLE_LEN:
            raise ValueError(f"FactLogConfig.table {self.table!r} is longer than {MAX_TABLE_LEN} characters")
        if not self.subject:
            raise ValueError("FactLogConfig.subject must name at least one erasure-subject column")
        names = [s.name for s in self.subject]
        if len(set(names)) != len(names) or self.org_column in names:
            raise ValueError("FactLogConfig.subject columns must be distinct and never the org column")
        if self.tier not in TIERS:
            raise ValueError(f"FactLogConfig.tier must be one of {TIERS}, got {self.tier!r}")
        seen: set[str] = set()
        for col, expr in self.probe_row:
            _ident(col, "probe_row column")
            if col in seen or col in names or col == self.org_column or col == "id":
                raise ValueError(f"FactLogConfig.probe_row: {col!r} is repeated, a subject/org column or `id`")
            seen.add(col)
            if not isinstance(expr, str) or not expr.strip() or ";" in expr or "$" in expr or "\n" in expr:
                raise ValueError(f"FactLogConfig.probe_row[{col!r}] must be one single-line SQL expression")

    @property
    def subject_names(self) -> tuple[str, ...]:
        return tuple(s.name for s in self.subject)

    @property
    def erase_guc(self) -> str:
        """The transaction-local flag `<table>_erase_subject` alone sets (one per table)."""
        return f"noctus_fact.erase_{self.table}"

    @property
    def erase_function(self) -> str:
        return f"{self.table}_erase_subject"

    @property
    def guard_function(self) -> str:
        return f"guard_{self.table}_append_only"

    def to_marker_json(self) -> str:
        d = asdict(self)
        d["subject"] = [asdict(s) for s in self.subject]
        d["probe_row"] = [list(p) for p in self.probe_row]
        return json.dumps(d, sort_keys=True, separators=(",", ":"))

    @classmethod
    def from_marker_json(cls, text: str) -> "FactLogConfig":
        d: Mapping[str, Any] = json.loads(text)
        data = dict(d)
        data["subject"] = tuple(SubjectColumn(**s) for s in data.get("subject", ()))
        data["probe_row"] = tuple((str(c), str(e)) for c, e in data.get("probe_row", ()))
        return cls(**data)


__all__ = ["FactLogConfig", "MAX_TABLE_LEN", "SUBJECT_TYPES", "SubjectColumn", "TIERS"]
