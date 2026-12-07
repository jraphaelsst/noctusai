"""The API must express the hand-written tables it will replace (adoption is a later wave).

Each case builds a machine from the organ's CURRENT table (read-only import) and proves the
derived answers equal the organ's own. Nothing here changes an organ.
"""
from __future__ import annotations

from noctusai_lib.domain.commerce import order_state
from noctusai_lib.domain.editorial.workflow import DEFAULT_TRANSITIONS, Transition
from noctusai_lib.domain.jobs import entity as jobs_entity
from noctusai_lib.domain.outbox import types as outbox_types
from noctusai_lib.domain.payments import subscription
from noctusai_lib.domain.photo_editing import types as photo_types
from noctusai_lib.domain.metas import status as metas_status
from noctusai_lib.domain.state_machine import Edge, StateMachine, assert_machine_exhaustive


#: Editorial's actions are imperative; the machine's event names are past tense (adoption renames them).
_PAST = {"create": "created", "edit": "edited", "submit": "submitted", "approve_editorial": "editorial_approved",
         "approve_security": "security_approved", "publish": "published", "send_back": "sent_back", "archive": "archived"}


def _editorial_edge(t: Transition) -> Edge:
    guards = [n for n in ("not_author", "not_editorial_approver", "needs_security_signoff", "needs_motivo") if getattr(t, n)]
    return Edge(_PAST[t.action.value], t.from_state, t.to_state, requires=t.grant, guards=guards,
                tags=("creates_version",) if t.creates_version else ())


def test_editorial_with_actor_guards_and_creation_edge():
    m = StateMachine("editorial", states=sorted({t.to_state.value for t in DEFAULT_TRANSITIONS}),
                     edges=[_editorial_edge(t) for t in DEFAULT_TRANSITIONS])
    expected = {(t.from_state.value if t.from_state else None, _PAST[t.action.value]): t.to_state.value for t in DEFAULT_TRANSITIONS}
    assert_machine_exhaustive(m, expected=expected)
    d = m.decide("revisao_seguranca", "published", grants={"editorial:publicar"}, facts={"not_author"})
    assert d.failed_guard == "needs_security_signoff"


def test_commerce_order_event_table():
    m = StateMachine("order", states=order_state.OrderStatus,
                     edges=[Edge(ev, st, to) for (st, ev), to in order_state.TRANSITIONS.items()])
    assert_machine_exhaustive(m, expected={(s.value, e.value): t.value for (s, e), t in order_state.TRANSITIONS.items()})
    assert m.terminal_states == {s.value for s in order_state.TERMINAL_STATES}


def test_pair_tables_keep_their_exact_legal_set():
    cases = [
        ("job", jobs_entity.JobStatus, jobs_entity._LEGAL_TRANSITIONS),
        ("photo", photo_types.PhotoStatus, photo_types._LEGAL_PHOTO_TRANSITIONS),
        ("subscription", subscription.SubscriptionState, subscription._LEGAL_TRANSITIONS),
    ]
    for name, enum, pairs in cases:
        m = StateMachine.from_pairs(name, pairs)
        for a in enum:
            for b in enum:
                assert m.is_legal_pair(a, b) is ((a, b) in pairs), (name, a, b)
        assert_machine_exhaustive(m)


def test_status_map_tables():
    m = StateMachine.from_pairs("meta", [(a, b) for a, bs in metas_status._ALLOWED_TRANSITIONS.items() for b in bs])
    for a, bs in metas_status._ALLOWED_TRANSITIONS.items():
        assert m.legal_targets(a) == frozenset(b.value for b in bs) if bs else True
    o = StateMachine("outbox", states=outbox_types.STATUSES,
                     edges=[Edge(f"{a}__{b}", a, b) for a, bs in outbox_types.TRANSITIONS.items() for b in bs])
    assert o.terminal_states == {"entregue", "nao_suportado"}
