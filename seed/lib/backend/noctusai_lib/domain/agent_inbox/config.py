"""`AgentInboxConfig` -- the schema/prefix of one host (DDL) and the runtime limits every call passes to the database."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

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
    agent_daily_run_cap: runs per (org, agent) per UTC day across all its inboxes, unless the switch row sets `daily_cap`.
    max_batch_events / max_batch_bytes: events / payload bytes one run takes at most (the rest wait for the next run; the first event is
        always taken, however large).
    max_payload_bytes: size of one event / timer payload (JSON text); a larger one is refused, and the table CHECK backs it up. The number
        is BAKED INTO those CHECK constraints when the migration is rendered: raising it later needs a new migration (the service bound
        alone would let a larger payload reach the CHECK and fail there).
    claim_cap_margin: within this many runs of the agent's daily cap a claim TRIES a per-agent lock and counts again (an agent whose lock another dispatcher holds is left to it for that call; exact near the cap, concurrent
        far from it); exact while fewer than this many claims of one agent are open at once.
    mirror_batch: expired approvals one sweep offers the host for closing their approvals-organ mirror; the ones offered longest ago go
        first, so a mirror that cannot be closed never blocks the others.
    max_event_age_s: a pending event older than this is not run: it goes `dead` (reason `event_too_old`), visible and requeueable.
    send_max_age_s: a finished send that has not reached the outbox within this age is expired (recorded), never sent stale.
    retry_*: backoff of a released event after a failed run (exponential, capped, full jitter like the jobs organ's `RetryPolicy`).
    lease_clock: `db` (default: leases and approval expiry are judged on the database clock, never the host's) | `host` (tests).
    tombstone_pepper: a secret of the HOST (>= 16 characters, from its own secret store, never in the database) mixed into the hash that
        remembers an erased source id, so nobody holding a message id can ask the table whether it was erased. REQUIRED to erase
        (an erasure without it is refused); the same value must be used for every `receive`. It travels in the call row: keep statement
        logging of the RPC arguments off. Changing it forgets the old tombstones, unless the old value stays as `tombstone_pepper_previous`
        while rotating (`receive` then recognises both; new erasures use the current one). A `receive` with NO secret is refused once the
        org has any tombstone: a message under an erased id would otherwise be stored and wake the agent.
    read_limit / max_read_limit: default / ceiling of the rows one read method returns.
    """

    schema: str
    table_prefix: str = "ain_"
    max_hop: int = 3
    max_attempts: int = 6
    lease_s: int = 300
    daily_run_cap: int = 20
    max_active_timers: int = 20
    approval_ttl_s: int = 86_400
    max_approval_ttl_s: int = 604_800
    agent_daily_run_cap: int = 200
    max_batch_events: int = 10
    max_batch_bytes: int = 262_144
    claim_cap_margin: int = 20
    max_payload_bytes: int = 65_536
    mirror_batch: int = 100
    max_event_age_s: int = 86_400
    send_max_age_s: int = 86_400
    retry_backoff_s: float = 60.0
    retry_multiplier: float = 2.0
    retry_max_backoff_s: float = 3600.0
    retry_jitter: bool = True
    lease_clock: str = "db"
    read_limit: int = 200
    max_read_limit: int = 1000
    tombstone_pepper: str = field(default="", repr=False)
    tombstone_pepper_previous: str = field(default="", repr=False)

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
        for label in ("agent_daily_run_cap", "max_batch_events", "max_batch_bytes", "claim_cap_margin", "mirror_batch", "max_event_age_s", "send_max_age_s", "read_limit", "max_read_limit"):
            if getattr(self, label) < 1:
                raise ValueError(f"AgentInboxConfig.{label} must be >= 1")
        if self.tombstone_pepper and len(self.tombstone_pepper) < 16:
            raise ValueError("AgentInboxConfig.tombstone_pepper must be empty (no erasure possible) or at least 16 characters")
        if self.tombstone_pepper_previous and len(self.tombstone_pepper_previous) < 16:
            raise ValueError("AgentInboxConfig.tombstone_pepper_previous must be empty or at least 16 characters")
        if not 1 <= self.max_payload_bytes <= 1_000_000:
            raise ValueError("AgentInboxConfig.max_payload_bytes must be between 1 and 1000000")
        if self.retry_backoff_s < 0 or self.retry_multiplier < 1 or self.retry_max_backoff_s < self.retry_backoff_s:
            raise ValueError("AgentInboxConfig retry backoff needs backoff >= 0, multiplier >= 1 and max_backoff >= backoff")
        if self.lease_clock not in ("db", "host"):
            raise ValueError("AgentInboxConfig.lease_clock must be 'db' or 'host'")
        if self.read_limit > self.max_read_limit:
            raise ValueError("AgentInboxConfig.read_limit exceeds max_read_limit")
        if self.approval_ttl_s > self.max_approval_ttl_s:
            raise ValueError("AgentInboxConfig.approval_ttl_s exceeds max_approval_ttl_s")

    @property
    def max_retry_window_s(self) -> float:
        """The longest an event can wait through its retries (jitter only shortens it): the sum of the backoff ceilings of the
        `max_attempts - 1` retries. With the defaults 60 + 120 + 240 + 480 + 960 s = 31 min -- an outage longer than this kills events."""
        return sum(min(self.retry_backoff_s * self.retry_multiplier ** k, self.retry_max_backoff_s) for k in range(self.max_attempts - 1))

    def table(self, name: str) -> str:
        """Physical name of the organ table or RPC `name` (`runs` -> `ain_runs`, `claim` -> `ain_claim`)."""
        return f"{self.table_prefix}{name}"


__all__ = ["AgentInboxConfig"]
