"""`DecisionsConfig` -- everything that differs between two decisions hosts: schema + prefix, and the VOCABULARIES the consumer owns."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Mapping

from .types import DIRECTIONS

_IDENT = re.compile(r"^[a-z_][a-z0-9_]*$")
SLUG = re.compile(r"^[a-z][a-z0-9_]{0,39}$")


@dataclass(frozen=True)
class DecisionsConfig:
    """schema / table_prefix: where the organ lives. kinds / reasons / parties: the closed vocabularies of the host (slugs).

    metrics: `{metric: "higher" | "lower"}` -- which direction is better for each metric a decision may be triggered by
    (the grade needs it; the seed never knows what a metric means). subject_kinds / session_kinds: optional closed sets
    (empty = any slug). tolerance_pct: change within +-tolerance of the trigger value grades `unchanged`.
    """

    schema: str
    kinds: tuple[str, ...]
    reasons: tuple[str, ...]
    parties: tuple[str, ...]
    metrics: Mapping[str, str] = field(default_factory=dict)
    subject_kinds: tuple[str, ...] = ()
    session_kinds: tuple[str, ...] = ()
    table_prefix: str = "dec_"
    default_review_after_days: int = 14
    tolerance_pct: float = 5.0

    def __post_init__(self) -> None:
        for label, value in (("schema", self.schema), ("table_prefix", self.table_prefix)):
            if not _IDENT.match(value or ""):
                raise ValueError(f"DecisionsConfig.{label} must be a bare lowercase identifier, got {value!r}")
        for label in ("kinds", "reasons", "parties"):
            if not getattr(self, label):
                raise ValueError(f"DecisionsConfig.{label} must declare at least one value")
        for label in ("kinds", "reasons", "parties", "subject_kinds", "session_kinds"):
            for value in getattr(self, label):
                if not SLUG.match(value or ""):
                    raise ValueError(f"DecisionsConfig.{label}: {value!r} is not a lowercase slug")
        for metric, better in self.metrics.items():
            if not SLUG.match(metric) or better not in DIRECTIONS:
                raise ValueError(f"DecisionsConfig.metrics: {metric!r}: {better!r} (slug -> one of {DIRECTIONS})")
        if self.default_review_after_days < 1 or self.tolerance_pct < 0:
            raise ValueError("DecisionsConfig: default_review_after_days >= 1 and tolerance_pct >= 0")

    @classmethod
    def for_ddl(cls, schema: str, *, table_prefix: str = "dec_") -> "DecisionsConfig":
        """A config for RENDERING the migration only (the DDL carries no vocabulary): placeholder vocabularies, never used at runtime."""
        return cls(schema=schema, kinds=("x",), reasons=("x",), parties=("x",), table_prefix=table_prefix)

    def table(self, name: str) -> str:
        """Physical name of the organ table or RPC `name` (`events` -> `dec_events`, `record` -> `dec_record`)."""
        return f"{self.table_prefix}{name}"


__all__ = ["DecisionsConfig", "SLUG"]
