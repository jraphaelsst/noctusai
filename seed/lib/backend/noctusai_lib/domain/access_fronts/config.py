"""`AccessFrontsConfig` -- everything that differs between two access-fronts hosts (the schema and the table prefix)."""
from __future__ import annotations

import re
from dataclasses import dataclass

_IDENT = re.compile(r"^[a-z_][a-z0-9_]*$")


@dataclass(frozen=True)
class AccessFrontsConfig:
    """schema: the product's Postgres schema. table_prefix: prefix of the organ tables (`af_fronts`) and RPCs (`af_decidir`)."""

    schema: str
    table_prefix: str = "af_"

    def __post_init__(self) -> None:
        for label, value in (("schema", self.schema), ("table_prefix", self.table_prefix)):
            if not _IDENT.match(value or ""):
                raise ValueError(f"AccessFrontsConfig.{label} must be a bare lowercase identifier, got {value!r}")

    def table(self, name: str) -> str:
        """Physical name of the organ table or RPC `name` (`fronts` -> `af_fronts`, `decidir` -> `af_decidir`)."""
        return f"{self.table_prefix}{name}"


__all__ = ["AccessFrontsConfig"]
