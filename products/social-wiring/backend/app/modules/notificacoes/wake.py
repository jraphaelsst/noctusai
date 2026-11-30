"""Idle gate of the notifications dispatcher + its in-process wake (same shape as `email_marketing.wake`).

An empty tick backs the job off until the next due notification (the claim RPC returns it) or `FALLBACK_S`; scheduling a
notification in this process wakes it at once.
"""
from __future__ import annotations

from noctusai_lib.primitives.ttl_cache import IdleGate

#: Longest the dispatcher sleeps when idle (scheduling in this process wakes it sooner; a known next due time too).
FALLBACK_S = 300.0

GATE = IdleGate(FALLBACK_S)


def wake_dispatcher() -> None:
    """A notification was scheduled / rescheduled in this process: the next tick claims."""
    GATE.wake()


__all__ = ["FALLBACK_S", "GATE", "wake_dispatcher"]
