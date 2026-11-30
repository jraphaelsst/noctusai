"""`OutboxConfig` -- what differs between two outbox hosts: the schema, the table prefix, and the delivery policy."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from noctusai_lib.domain.jobs.retry_policy import RetryPolicy

_IDENT = re.compile(r"^[a-z_][a-z0-9_]*$")

#: 30 s, 60 s, 2 min, 4 min ... capped at 1 h (full jitter): a vendor outage is ridden out, not hammered.
DEFAULT_RETRY = RetryPolicy(max_retries=5, backoff_seconds=30.0, backoff_multiplier=2.0, max_backoff_seconds=3600.0)


@dataclass(frozen=True)
class OutboxConfig:
    """schema: the product's Postgres schema. table_prefix: of `obx_mensagens` / `obx_events` and the `obx_*` RPCs.
    max_tentativas: attempts before a transient failure becomes `morta`. lease_s: how long a drained message is reserved
    (a crashed drainer's message is picked up again after it). retry: the backoff between transient failures."""

    schema: str
    table_prefix: str = "obx_"
    max_tentativas: int = 6
    lease_s: int = 300
    retry: RetryPolicy = field(default=DEFAULT_RETRY)

    def __post_init__(self) -> None:
        for label, value in (("schema", self.schema), ("table_prefix", self.table_prefix)):
            if not _IDENT.match(value or ""):
                raise ValueError(f"OutboxConfig.{label} must be a bare lowercase identifier, got {value!r}")
        if self.max_tentativas < 1:
            raise ValueError("OutboxConfig.max_tentativas must be >= 1")
        if self.lease_s < 30:
            raise ValueError("OutboxConfig.lease_s must be >= 30 (a delivery must fit inside its lease)")

    def table(self, name: str) -> str:
        """Physical name of an organ table or RPC (`mensagens` -> `obx_mensagens`, `enfileirar` -> `obx_enfileirar`)."""
        return f"{self.table_prefix}{name}"


__all__ = ["DEFAULT_RETRY", "OutboxConfig"]
