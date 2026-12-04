"""SQL edge-set renderer: the machine's edges as DATA (an INSERT), never as logic.

Not wired into ``transition_log``; that decision is the owner's. The output is meant to
seed an edge table (``machine, from_state, event, to_state``) a migration or a future
guard trigger can read. Deterministic: same machine, same text.
"""
from __future__ import annotations

import re

from .machine import StateMachine, StateMachineError

_IDENT = re.compile(r"^[a-z_][a-z0-9_]*$")

__all__ = ["render_edge_sql"]


def _ident(kind: str, value: str) -> str:
    if not _IDENT.match(value):
        raise StateMachineError(f"unsafe SQL {kind} {value!r}: use lowercase letters, digits, underscore")
    return value


def _lit(v: str | None) -> str:
    return "NULL" if v is None else "'" + v.replace("'", "''") + "'"


def render_edge_sql(machine: StateMachine, *, table: str, schema: str | None = None) -> str:
    """An idempotent ``INSERT ... ON CONFLICT DO NOTHING`` of every edge, in declaration order."""
    target = _ident("table", table)
    if schema is not None:
        target = f"{_ident('schema', schema)}.{target}"
    rows = ",\n".join(
        f"  ({_lit(machine.name)}, {_lit(e.source)}, {_lit(e.event)}, {_lit(e.target)})" for e in machine.edges
    )
    return f"INSERT INTO {target} (machine, from_state, event, to_state) VALUES\n{rows}\nON CONFLICT DO NOTHING;\n"
