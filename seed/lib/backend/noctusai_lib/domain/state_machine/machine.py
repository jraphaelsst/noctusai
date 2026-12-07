"""Declarative state machine: declare states and ``(source, event) -> target`` edges ONCE.

Everything else (``can_transition``, ``legal_events``, the exhaustive test, the SQL edge set)
is derived from that declaration, so a hand-written ``_LEGAL_TRANSITIONS`` table, its
``legal_next`` helper and its test fixture stop being three places that can disagree.

Edges are named by the EVENT that moves the entity (``payment_confirmed``), not by the
target state: the same name is what the append-only event row records (event-oriented
architecture).

Pure, I/O-free, never touches a database. Guards are *names* the caller satisfies:

* ``requires``: one grant/role string the actor must hold (``decide(..., grants=...)``);
* ``guards``: named predicates the caller evaluates itself (``not_author``, ``has_motivo``)
  and reports as ``facts``. The machine does not know what they mean; it only refuses the
  edge when one is not reported true.
* ``tags``: free labels carried on the edge (``creates_version``) for the consumer.

``None`` as a *source* means "the entity does not exist yet" (a creation edge). It is never
a valid target and never a declared state. A creation edge is named like any other event (an
intent-named snake_case past-tense name the event store accepts: ``proposta_registrada``);
``created`` is only the default for machines that do not name their creation. Several creation
edges may coexist (one per way an entity can come into being).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Iterable, Mapping

from noctusai_lib.domain.event_store.config import EVENT_TYPE_PATTERN
from noctusai_lib.domain.transition_log.config import CREATED_EVENT

_EVENT_NAME_RE = re.compile(EVENT_TYPE_PATTERN)

__all__ = [
    "Code", "Decision", "Edge", "InvalidTransition", "StateMachine", "StateMachineError",
]


class StateMachineError(ValueError):
    """The declaration is malformed, or a lookup named something the machine does not have."""


class InvalidTransition(StateMachineError):
    """``event`` is not legal from ``state``."""

    def __init__(self, machine: str, state: str | None, event: str) -> None:
        self.machine, self.state, self.event = machine, state, event
        super().__init__(f"{machine}: event {event!r} is not legal from state {state!r}")


class Code(str, Enum):
    OK = "ok"
    UNKNOWN_EVENT = "unknown_event"
    ILLEGAL_TRANSITION = "illegal_transition"
    MISSING_GRANT = "missing_grant"
    GUARD_FAILED = "guard_failed"
    UNKNOWN_STATE = "unknown_state"


def _val(x: Any) -> Any:
    return x.value if isinstance(x, Enum) else x


def _state(x: Any) -> str | None:
    return None if x is None else str(_val(x))


def _strs(items: Iterable[Any]) -> tuple[str, ...]:
    return tuple(str(_val(i)) for i in items)


def _members(states: Iterable[Any]) -> Iterable[Any]:
    """An Enum class lists its members; any other iterable is taken as given."""
    if isinstance(states, type) and issubclass(states, Enum):
        return list(states)
    return states


@dataclass(frozen=True, init=False)
class Edge:
    """One legal move: ``event`` takes the entity from ``source`` to ``target``."""

    event: str
    source: str | None
    target: str
    requires: str | None
    guards: tuple[str, ...]
    tags: frozenset[str]

    def __init__(
        self,
        event: Any,
        source: Any,
        target: Any,
        requires: Any = None,
        guards: Iterable[Any] = (),
        tags: Iterable[Any] = (),
    ) -> None:
        # Enums and plain strings are interchangeable at the call site.
        put = object.__setattr__
        put(self, "event", str(_val(event)))
        put(self, "source", _state(source))
        put(self, "target", _state(target))
        put(self, "requires", None if requires is None else str(_val(requires)))
        put(self, "guards", _strs(guards))
        put(self, "tags", frozenset(_strs(tags)))


@dataclass(frozen=True)
class Decision:
    """Verdict for ONE attempted move. Never raises."""

    allowed: bool
    code: Code
    to_state: str | None = None
    edge: Edge | None = None
    failed_guard: str | None = None
    detail: str = ""


@dataclass(frozen=True, init=False)
class StateMachine:
    """The machine: a name, a closed state set and the edges between them."""

    name: str
    states: tuple[str, ...]
    edges: tuple[Edge, ...]
    _by_key: Mapping[tuple[str | None, str], Edge] = field(repr=False, compare=False)

    def __init__(self, name: str, *, states: Iterable[Any], edges: Iterable[Edge]) -> None:
        sts = _strs(_members(states))
        eds = tuple(edges)
        if len(set(sts)) != len(sts):
            raise StateMachineError(f"{name}: duplicate state in {sts!r}")
        known = set(sts)
        by_key: dict[tuple[str | None, str], Edge] = {}
        for e in eds:
            if e.source is None and not _EVENT_NAME_RE.match(e.event):
                raise StateMachineError(
                    f"{name}: a creation edge (source=None) must carry an intent-named snake_case event "
                    f"({CREATED_EVENT!r} by default, e.g. 'proposta_registrada'), got {e.event!r}"
                )
            if e.target is None or e.target not in known:
                raise StateMachineError(f"{name}: edge {e.event!r} targets undeclared state {e.target!r}")
            if e.source is not None and e.source not in known:
                raise StateMachineError(f"{name}: edge {e.event!r} starts at undeclared state {e.source!r}")
            key = (e.source, e.event)
            if key in by_key:
                raise StateMachineError(
                    f"{name}: ({e.source!r}, {e.event!r}) is declared twice; an event is deterministic"
                )
            by_key[key] = e
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "states", sts)
        object.__setattr__(self, "edges", eds)
        object.__setattr__(self, "_by_key", by_key)

    # -- construction aids --------------------------------------------------------------------------------------

    @classmethod
    def from_pairs(cls, name: str, pairs: Iterable[tuple[Any, Any]]) -> "StateMachine":
        """Adopt a legacy ``(from, to)`` table. Events are synthesised as ``<from>__<to>`` (a creation
        pair is named ``created``) and every edge is tagged ``legacy_pair``.

        A migration aid: it keeps today's behaviour bit-for-bit. A ``legacy_pair`` event name must
        NEVER be written to an events table; rename the edges to real past-tense event types when the
        organ adopts the machine.

        NOC-REMEDIATE[state-machine-legacy-pair-record]: refuse a ``legacy_pair`` event at record time
        (a future TransitionLog integration) — 2026-12-04
        """
        plist = [(_state(a), _state(b)) for a, b in pairs]
        states: list[str] = []
        for a, b in plist:
            for s in (a, b):
                if s is not None and s not in states:
                    states.append(s)
        edges = tuple(Edge("created" if a is None else f"{a}__{b}", a, b, tags=("legacy_pair",)) for a, b in plist)
        return cls(name, states=states, edges=edges)

    # -- derived views ------------------------------------------------------------------------------------------

    @property
    def events(self) -> tuple[str, ...]:
        seen: list[str] = []
        for e in self.edges:
            if e.event not in seen:
                seen.append(e.event)
        return tuple(seen)

    @property
    def terminal_states(self) -> frozenset[str]:
        """States with no outgoing edge, derived (never declared, so it cannot drift)."""
        with_out = {e.source for e in self.edges}
        return frozenset(s for s in self.states if s not in with_out)

    def edge(self, state: Any, event: Any) -> Edge | None:
        return self._by_key.get((_state(state), str(_val(event))))

    def can_transition(self, state: Any, event: Any) -> bool:
        """Structural only: is ``event`` declared from ``state``? Grants and guards are ``decide``'s job."""
        return self.edge(state, event) is not None

    def is_legal_pair(self, source: Any, target: Any) -> bool:
        """Is there ANY edge ``source -> target``? For callers that only know the two states."""
        s, t = _state(source), _state(target)
        return any(e.source == s and e.target == t for e in self.edges)

    def _check_state(self, state: Any) -> str | None:
        s = _state(state)
        if s is not None and s not in self.states:
            raise StateMachineError(f"{self.name}: unknown state {s!r}")
        return s

    def legal_events(self, state: Any) -> tuple[str, ...]:
        s = self._check_state(state)
        return tuple(e.event for e in self.edges if e.source == s)

    def legal_targets(self, state: Any) -> frozenset[str]:
        s = self._check_state(state)
        return frozenset(e.target for e in self.edges if e.source == s)

    def _known(self, state: Any) -> bool:
        s = _state(state)
        return s is None or s in self.states

    def apply(self, state: Any, event: Any) -> str:
        """The state after ``event``; ``InvalidTransition`` for an undeclared move, ``StateMachineError``
        for a state the machine does not have."""
        if not self._known(state):
            raise StateMachineError(f"{self.name}: unknown state {_state(state)!r}")
        e = self.edge(state, event)
        if e is None:
            raise InvalidTransition(self.name, _state(state), str(_val(event)))
        return e.target

    def unreachable_states(self, initial: Iterable[Any]) -> frozenset[str]:
        """States no chain of edges reaches from ``initial`` (list ``None`` to start at creation edges)."""
        frontier = [_state(i) for i in initial]
        seen: set[str | None] = set(frontier)
        while frontier:
            cur = frontier.pop()
            for e in self.edges:
                if e.source == cur and e.target not in seen:
                    seen.add(e.target)
                    frontier.append(e.target)
        return frozenset(s for s in self.states if s not in seen)

    def decide(
        self,
        state: Any,
        event: Any,
        *,
        grants: Iterable[Any] = (),
        facts: Iterable[Any] = (),
    ) -> Decision:
        """Allow/deny ONE attempt. Order (first failure wins): unknown state, unknown event, illegal
        transition, missing grant, failed guard. A ``facts`` entry that is no declared guard raises
        ``StateMachineError`` (a typo would otherwise silently fail or pass a guard)."""
        have = set(_strs(facts))
        declared = {g for e in self.edges for g in e.guards}
        if have - declared:
            raise StateMachineError(f"{self.name}: facts name no declared guard: {sorted(have - declared)!r}")
        if not self._known(state):
            return Decision(False, Code.UNKNOWN_STATE, detail=f"unknown state {_state(state)!r}")
        ev = str(_val(event))
        if ev not in self.events:
            return Decision(False, Code.UNKNOWN_EVENT, detail=f"unknown event {ev!r}")
        e = self.edge(state, ev)
        if e is None:
            return Decision(False, Code.ILLEGAL_TRANSITION, detail=f"{ev!r} is not legal from {_state(state)!r}")
        if e.requires is not None and e.requires not in set(_strs(grants)):
            return Decision(False, Code.MISSING_GRANT, edge=e, detail=f"{ev!r} needs {e.requires!r}")
        for g in e.guards:
            if g not in have:
                return Decision(False, Code.GUARD_FAILED, edge=e, failed_guard=g, detail=f"{ev!r} needs {g!r}")
        return Decision(True, Code.OK, to_state=e.target, edge=e)
