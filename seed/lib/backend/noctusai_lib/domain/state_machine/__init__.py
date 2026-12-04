"""Declarative state machine primitive. See KB § PATTERNS/backend/state-machine.md."""
from __future__ import annotations

from .machine import Code, Decision, Edge, InvalidTransition, StateMachine, StateMachineError
from .testing import assert_machine_exhaustive

__all__ = [
    "Code", "Decision", "Edge", "InvalidTransition", "StateMachine", "StateMachineError",
    "assert_machine_exhaustive",
]
