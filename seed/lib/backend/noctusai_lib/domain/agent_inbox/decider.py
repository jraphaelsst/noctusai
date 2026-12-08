"""The decision seams: what a run's handler produced, and the injected `SendDecider` that turns it into send / quiet / needs_approval.

The handler (the agent) and the decider are SEPARATE on purpose: the agent may draft anything, but whether a draft leaves is a
policy the host injects and tests on its own. The safe default is `QuietSendDecider`: nothing is sent unless a decider says so.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Mapping, Optional, Protocol, runtime_checkable

from .types import OUTCOME_NEEDS_APPROVAL, OUTCOME_QUIET, OUTCOME_SEND


@dataclass(frozen=True)
class InboxEvent:
    """One event of a claimed batch."""

    id: str
    kind: str
    source: str
    source_id: str
    payload: Mapping[str, Any]
    hop: int
    attempts: int
    received_at: str
    correlation_id: Optional[str] = None


@dataclass(frozen=True)
class ClaimedRun:
    """A run the caller owns: its batch of events and the fencing `generation` every later call must name."""

    run_id: str
    generation: int
    org_id: str
    agent_key: str
    subject_key: str
    worker_id: str
    lease_expires_at: datetime
    hop: int
    events: tuple[InboxEvent, ...]
    correlation_id: Optional[str] = None


@dataclass(frozen=True)
class HandlerResult:
    """What the agent concluded. `draft` is the content it would send; `summary` what the run was about; `detail` is for the decider."""

    text: str = ""
    draft: Optional[dict] = None
    summary: Optional[dict] = None
    detail: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class SendDecision:
    """`action` is `send` | `quiet` | `needs_approval`; `reason` is required (it is stored with the outcome)."""

    action: str
    reason: str
    draft: Optional[dict] = None
    summary: Optional[dict] = None
    approval_ttl_s: Optional[int] = None

    def __post_init__(self) -> None:
        if self.action not in (OUTCOME_SEND, OUTCOME_QUIET, OUTCOME_NEEDS_APPROVAL):
            raise ValueError(f"SendDecision.action must be send | quiet | needs_approval, got {self.action!r}")
        if not (self.reason or "").strip():
            raise ValueError("SendDecision.reason is required")
        if self.action != OUTCOME_QUIET and not isinstance(self.draft, dict):
            raise ValueError(f"SendDecision.draft (an object) is required for {self.action}")  # a bad decision is a failed run, not a late error


@runtime_checkable
class SendDecider(Protocol):
    def decide(self, run: ClaimedRun, result: HandlerResult) -> SendDecision: ...


class QuietSendDecider:
    """The safe default: never send. A quiet run is a normal success, not an error."""

    def decide(self, run: ClaimedRun, result: HandlerResult) -> SendDecision:
        return SendDecision(OUTCOME_QUIET, "no send decider configured: staying quiet is the safe default")


class FakeSendDecider:
    """A scripted decider for tests: returns the queued decisions in order, then quiet."""

    def __init__(self, *decisions: SendDecision) -> None:
        self._queue = list(decisions)
        self.seen: list[tuple[ClaimedRun, HandlerResult]] = []

    def decide(self, run: ClaimedRun, result: HandlerResult) -> SendDecision:
        self.seen.append((run, result))
        return self._queue.pop(0) if self._queue else SendDecision(OUTCOME_QUIET, "nothing worth sending")


__all__ = ["ClaimedRun", "FakeSendDecider", "HandlerResult", "InboxEvent", "QuietSendDecider", "SendDecider", "SendDecision"]
