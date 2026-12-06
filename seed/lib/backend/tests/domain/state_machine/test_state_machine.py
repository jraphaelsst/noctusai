"""The declarative state machine: one declaration -> every derived answer."""
from __future__ import annotations

from enum import Enum

import pytest

from noctusai_lib.domain.state_machine import (
    Code,
    Edge,
    InvalidTransition,
    StateMachine,
    StateMachineError,
    assert_machine_exhaustive,
)


class St(str, Enum):
    DRAFT = "draft"
    REVIEW = "review"
    DONE = "done"
    ARCHIVED = "archived"


class Ev(str, Enum):
    CREATED = "created"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    SENT_BACK = "sent_back"
    EDITED = "edited"
    ARCHIVED = "archived"


def _machine() -> StateMachine:
    return StateMachine(
        "doc",
        states=St,
        edges=(
            Edge(Ev.CREATED, None, St.DRAFT, requires="edit"),
            Edge(Ev.EDITED, St.DRAFT, St.DRAFT, requires="edit", tags=("creates_version",)),
            Edge(Ev.SUBMITTED, St.DRAFT, St.REVIEW, requires="edit"),
            Edge(Ev.APPROVED, St.REVIEW, St.DONE, requires="review", guards=("not_author",)),
            Edge(Ev.SENT_BACK, St.REVIEW, St.DRAFT, requires="review", guards=("has_motivo",)),
            Edge(Ev.ARCHIVED, St.DRAFT, St.ARCHIVED),
            Edge(Ev.ARCHIVED, St.DONE, St.ARCHIVED),
        ),
    )


def test_states_and_events_are_strings():
    m = _machine()
    assert m.states == ("draft", "review", "done", "archived")
    assert m.events == ("created", "edited", "submitted", "approved", "sent_back", "archived")


def test_apply_returns_target_for_enum_or_str():
    m = _machine()
    assert m.apply(St.DRAFT, Ev.SUBMITTED) == "review"
    assert m.apply("draft", "submitted") == "review"
    assert m.apply(None, "created") == "draft"


def test_apply_refuses_undeclared_pair():
    m = _machine()
    with pytest.raises(InvalidTransition) as exc:
        m.apply("done", "submitted")
    assert exc.value.state == "done"
    assert exc.value.event == "submitted"
    assert isinstance(exc.value, StateMachineError)


def test_can_transition_is_structural():
    m = _machine()
    assert m.can_transition("draft", "submitted") is True
    assert m.can_transition("review", "submitted") is False
    assert m.can_transition("nope", "submitted") is False
    assert m.can_transition("draft", "nope") is False


def test_legal_events_by_state():
    m = _machine()
    assert m.legal_events("draft") == ("edited", "submitted", "archived")
    assert m.legal_events("review") == ("approved", "sent_back")
    assert m.legal_events("archived") == ()
    assert m.legal_events(None) == ("created",)


def test_legal_events_unknown_state_is_refused_loudly():
    with pytest.raises(StateMachineError):
        _machine().legal_events("nope")


def test_terminal_states_derive_from_edges():
    assert _machine().terminal_states == frozenset({"archived"})


def test_legal_targets_and_is_legal_pair():
    m = _machine()
    assert m.legal_targets("review") == frozenset({"done", "draft"})
    assert m.is_legal_pair("review", "done") is True
    assert m.is_legal_pair("done", "review") is False


def test_decide_ok_carries_edge_and_target():
    d = _machine().decide("draft", "submitted", grants={"edit"})
    assert d.allowed is True and d.code is Code.OK
    assert d.to_state == "review" and d.edge is not None


def test_decide_unknown_event_beats_everything():
    d = _machine().decide("draft", "teleport", grants={"edit"})
    assert d.allowed is False and d.code is Code.UNKNOWN_EVENT


def test_decide_illegal_transition():
    d = _machine().decide("done", "submitted", grants={"edit"})
    assert d.allowed is False and d.code is Code.ILLEGAL_TRANSITION and d.to_state is None


def test_decide_missing_grant():
    d = _machine().decide("review", "approved", grants={"edit"}, facts={"not_author"})
    assert d.allowed is False and d.code is Code.MISSING_GRANT


def test_decide_guard_failed_names_the_guard():
    d = _machine().decide("review", "approved", grants={"review"}, facts=set())
    assert d.allowed is False and d.code is Code.GUARD_FAILED
    assert d.failed_guard == "not_author"


def test_decide_check_order_grant_before_guard():
    d = _machine().decide("review", "approved", grants=set(), facts=set())
    assert d.code is Code.MISSING_GRANT


def test_decide_edge_without_requirements_needs_nothing():
    d = _machine().decide("done", "archived")
    assert d.allowed is True and d.to_state == "archived"


def test_edge_tags_survive():
    e = _machine().edge("draft", "edited")
    assert e is not None and e.tags == frozenset({"creates_version"})


def test_duplicate_source_event_is_refused_at_construction():
    with pytest.raises(StateMachineError):
        StateMachine("x", states=("a", "b", "c"), edges=(Edge("go", "a", "b"), Edge("go", "a", "c")))


def test_edge_to_undeclared_state_is_refused_at_construction():
    with pytest.raises(StateMachineError):
        StateMachine("x", states=("a",), edges=(Edge("go", "a", "zzz"),))


def test_edge_into_none_is_refused():
    with pytest.raises(StateMachineError):
        StateMachine("x", states=("a",), edges=(Edge("go", "a", None),))  # type: ignore[arg-type]


def test_from_pairs_synthesises_named_events():
    m = StateMachine.from_pairs("job", [("pending", "running"), ("running", "done")])
    assert m.states == ("pending", "running", "done")
    assert m.can_transition("pending", "pending__running")
    assert m.is_legal_pair("running", "done")
    assert not m.is_legal_pair("done", "pending")


def test_from_pairs_rejects_ambiguous_synthesised_names():
    with pytest.raises(StateMachineError):
        StateMachine.from_pairs("j", [("a", "b"), ("a", "b")])


def test_self_loop_is_a_real_edge():
    m = StateMachine.from_pairs("job", [("running", "running")])
    assert m.is_legal_pair("running", "running")
    assert m.terminal_states == frozenset()


def test_exhaustive_helper_passes_for_a_sound_machine():
    assert_machine_exhaustive(_machine())


def test_exhaustive_helper_checks_against_independent_expectation():
    m = _machine()
    assert_machine_exhaustive(m, expected={(e.source, e.event): e.target for e in m.edges})
    wrong = {(e.source, e.event): e.target for e in m.edges}
    wrong[("done", "approved")] = "draft"
    with pytest.raises(AssertionError):
        assert_machine_exhaustive(m, expected=wrong)


def test_exhaustive_helper_flags_unreachable_state():
    m = StateMachine("x", states=("a", "b", "orphan"), edges=(Edge("go", "a", "b"),))
    with pytest.raises(AssertionError):
        assert_machine_exhaustive(m, initial=("a",))


def test_unreachable_states_derivation():
    m = StateMachine("x", states=("a", "b", "orphan"), edges=(Edge("go", "a", "b"),))
    assert m.unreachable_states(initial=("a",)) == frozenset({"orphan"})


def test_decide_refuses_a_fact_that_is_no_declared_guard():
    with pytest.raises(StateMachineError):
        _machine().decide("review", "approved", grants={"review"}, facts={"not_author", "typo_guard"})


def test_unknown_state_is_distinct_everywhere():
    m = _machine()
    d = m.decide("nope", "submitted")
    assert d.allowed is False and d.code is Code.UNKNOWN_STATE
    assert m.can_transition("nope", "submitted") is False
    with pytest.raises(StateMachineError) as exc:
        m.apply("nope", "submitted")
    assert not isinstance(exc.value, InvalidTransition)


def test_creation_edge_may_carry_a_named_event_but_never_free_text():
    for bad in ("Born!", "born now", "1born", ""):
        with pytest.raises(StateMachineError):
            StateMachine("x", states=("a",), edges=(Edge(bad, None, "a"),))
    assert StateMachine("x", states=("a",), edges=(Edge("created", None, "a"),)).apply(None, "created") == "a"
    m = StateMachine("x", states=("a", "b"), edges=(
        Edge("proposta_registrada", None, "a"), Edge("imported_initial_state", None, "b"),
    ))
    assert m.apply(None, "proposta_registrada") == "a"
    assert m.apply(None, "imported_initial_state") == "b"
    assert set(m.legal_events(None)) == {"proposta_registrada", "imported_initial_state"}
    assert m.decide(None, "proposta_registrada").allowed is True
    with pytest.raises(StateMachineError):  # same creation event twice stays deterministic
        StateMachine("x", states=("a", "b"), edges=(Edge("born", None, "a"), Edge("born", None, "b")))


def test_from_pairs_tags_every_edge_legacy_pair_and_names_creation_created():
    m = StateMachine.from_pairs("j", [(None, "a"), ("a", "b")])
    assert all("legacy_pair" in e.tags for e in m.edges)
    assert m.edge(None, "created") is not None
    assert m.apply(None, "created") == "a"


def test_render_edge_sql_is_not_part_of_this_slice():
    import noctusai_lib.domain.state_machine as pkg
    assert not hasattr(pkg, "render_edge_sql")
