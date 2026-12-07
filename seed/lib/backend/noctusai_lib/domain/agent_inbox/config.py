"""`AgentInboxConfig` -- the schema/prefix of one host (DDL) and the runtime limits every call passes to the database."""
from __future__ import annotations

import re
from dataclasses import dataclass

_IDENT = re.compile(r"^[a-z_][a-z0-9_]*$")


@dataclass(frozen=True)
class AgentInboxConfig:
    """schema / table_prefix: where the organ lives (DDL). The rest are runtime limits, sent with each call so the host's
    config is the single source (the RPCs hold no limit of their own).

    max_hop: an event whose hop count is above this is stored `refused`, never run.
    max_attempts: how many times one event may be claimed before it goes `dead`.
    lease_s: how long a claimed run owns its inbox without a heartbeat.
    daily_run_cap: runs per inbox per UTC day when the switch row sets no cap of its own.
    max_active_timers: active one-shot timers per inbox.
    approval_ttl_s / max_approval_ttl_s: default / ceiling of how long a needs_approval run waits for its decision.
    """

    schema: str
    table_prefix: str = "ain_"
    max_hop: int = 3
    max_attempts: int = 3
    lease_s: int = 300
    daily_run_cap: int = 20
    max_active_timers: int = 20
    approval_ttl_s: int = 86_400
    max_approval_ttl_s: int = 604_800

    def __post_init__(self) -> None:
        for label, value in (("schema", self.schema), ("table_prefix", self.table_prefix)):
            if not _IDENT.match(value or ""):
                raise ValueError(f"AgentInboxConfig.{label} must be a bare lowercase identifier, got {value!r}")
        for label in ("max_hop",):
            if getattr(self, label) < 0:
                raise ValueError(f"AgentInboxConfig.{label} must be >= 0")
        for label in ("max_attempts", "lease_s", "daily_run_cap", "max_active_timers", "approval_ttl_s", "max_approval_ttl_s"):
            if getattr(self, label) < 1:
                raise ValueError(f"AgentInboxConfig.{label} must be >= 1")
        if self.approval_ttl_s > self.max_approval_ttl_s:
            raise ValueError("AgentInboxConfig.approval_ttl_s exceeds max_approval_ttl_s")

    def table(self, name: str) -> str:
        """Physical name of the organ table or RPC `name` (`runs` -> `ain_runs`, `claim` -> `ain_claim`)."""
        return f"{self.table_prefix}{name}"


__all__ = ["AgentInboxConfig"]
