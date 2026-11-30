"""`NotificationDispatchConfig` -- everything that differs between two hosts of the notification-dispatch organ."""
from __future__ import annotations

import re
from dataclasses import dataclass

_IDENT = re.compile(r"^[a-z_][a-z0-9_]*$")
_AGENT_KEY = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")


@dataclass(frozen=True)
class NotificationDispatchConfig:
    """schema: the product's Postgres schema. product: the product slug (core's notification catalog + switch).
    sender_agent_key: the NOTIFICATIONS AGENT that is the sender identity of every message (recorded on each event,
    the seam a future agent uses to own templates/decisions). The rest is retry/lease/batch policy."""

    schema: str
    product: str
    sender_agent_key: str
    table_prefix: str = "ntf_"
    max_tentativas: int = 5
    backoff_base_s: int = 60
    backoff_cap_s: int = 3600
    lease_s: int = 300
    lote: int = 20

    def __post_init__(self) -> None:
        for label, value in (("schema", self.schema), ("table_prefix", self.table_prefix)):
            if not _IDENT.match(value or ""):
                raise ValueError(f"NotificationDispatchConfig.{label} must be a bare lowercase identifier, got {value!r}")
        if not self.product:
            raise ValueError("NotificationDispatchConfig.product is required (core's notification catalog keys on it)")
        if not _AGENT_KEY.match(self.sender_agent_key or ""):
            raise ValueError(f"NotificationDispatchConfig.sender_agent_key must be an agent key, got {self.sender_agent_key!r}")
        if self.max_tentativas < 1 or self.lease_s < 30 or not (1 <= self.lote <= 100):
            raise ValueError("NotificationDispatchConfig: max_tentativas >= 1, lease_s >= 30, 1 <= lote <= 100")

    def table(self, name: str) -> str:
        """Physical name of the organ table or RPC `name` (`notificacoes` -> `ntf_notificacoes`)."""
        return f"{self.table_prefix}{name}"

    def backoff_s(self, tentativa: int) -> int:
        """Seconds before retry number `tentativa` (1-based): base * 2**(n-1), capped."""
        return int(min(self.backoff_cap_s, self.backoff_base_s * 2 ** max(0, int(tentativa) - 1)))


__all__ = ["NotificationDispatchConfig"]
