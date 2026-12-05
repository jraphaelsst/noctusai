"""Exhaustive test helper: every declared edge accepted, every undeclared pair refused.

Call ``assert_machine_exhaustive(machine)`` from an organ's test. Pass ``expected`` (the
contract written out independently of the implementation) so the test is not a tautology
of the table it checks.
"""
from __future__ import annotations

from typing import Any, Iterable, Mapping

from .machine import InvalidTransition, StateMachine

__all__ = ["assert_machine_exhaustive"]


def assert_machine_exhaustive(
    machine: StateMachine,
    *,
    expected: Mapping[tuple[str | None, str], str] | None = None,
    initial: Iterable[Any] | None = None,
) -> None:
    """Raises ``AssertionError`` naming every disagreement.

    * every edge is accepted and lands on its target;
    * every ``(state, event)`` pair over (creation + states) x events that is NOT an edge is
      refused by ``can_transition``, ``apply`` and ``decide``;
    * with ``expected``: the edge set equals it exactly;
    * with ``initial``: every state is reachable from it.
    """
    problems: list[str] = []
    for e in machine.edges:
        if not machine.can_transition(e.source, e.event):
            problems.append(f"declared edge refused by can_transition: {e.source!r} --{e.event}-->")
        elif machine.apply(e.source, e.event) != e.target:
            problems.append(f"edge {e.source!r} --{e.event}--> lands on the wrong state")
        if e.event not in machine.legal_events(e.source):
            problems.append(f"legal_events({e.source!r}) omits {e.event!r}")
    declared = {(e.source, e.event) for e in machine.edges}
    for s in (None, *machine.states):
        for ev in machine.events:
            if (s, ev) in declared:
                continue
            if machine.can_transition(s, ev):
                problems.append(f"undeclared pair accepted by can_transition: {s!r}, {ev!r}")
            try:
                machine.apply(s, ev)
                problems.append(f"undeclared pair accepted by apply: {s!r}, {ev!r}")
            except InvalidTransition:
                pass
            if machine.decide(s, ev).allowed:
                problems.append(f"undeclared pair allowed by decide: {s!r}, {ev!r}")
    if expected is not None:
        actual = {(e.source, e.event): e.target for e in machine.edges}
        for k in sorted(set(actual) | set(expected), key=repr):
            if actual.get(k) != expected.get(k):
                problems.append(f"edge {k!r}: machine={actual.get(k)!r} expected={expected.get(k)!r}")
    if initial is not None:
        orphans = machine.unreachable_states(initial)
        if orphans:
            problems.append(f"unreachable from {list(initial)!r}: {sorted(orphans)!r}")
    assert not problems, f"{machine.name}: " + "; ".join(problems)
