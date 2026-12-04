"""The decisions service against BOTH ledgers (Fake and Real-through-RPC-shape): vocabularies, lifecycle, grading, review queries."""
from __future__ import annotations

import uuid

import pytest

from noctusai_lib.domain.decisions import FakeAfterSnapshotPort, Snapshot, project_status
from noctusai_lib.domain.decisions.errors import DecisionError
from noctusai_lib.primitives.exceptions import AppException as OrganError

from .conftest import ORG_A, ORG_B, U1

TRIGGER = Snapshot("cpl", 42.0, "7d", "ads_api", "2026-12-03T10:00:00+00:00", "v1")


def decide(service, session, **over):
    args = dict(kind="trocar_imovel", subjects=[{"kind": "property", "ref": "ONE10341"}], reason_code="frequencia",
                owner_party="agency", owner_role="analyst", due_on="2026-12-10", trigger=TRIGGER)
    args.update(over)
    return service.open_decision(ORG_A, session["id"], **args)


def code(exc: pytest.ExceptionInfo) -> str:
    return getattr(exc.value, "code", None) or exc.value.args[0]


# -- sessions ------------------------------------------------------------------------------------------------------
def test_a_session_keeps_scope_and_participants_by_role_only(service, session):
    assert (session["scope_kind"], session["scope_ref"], session["kind"]) == ("meta_ads_account", "act_1", "weekly")
    people = service._s.tables.select("participants", ORG_A, eq={"session_id": session["id"]})
    assert sorted((p["role"], p["party"]) for p in people) == [("analyst", "agency"), ("manager", "client")]
    assert all(set(p) <= {"id", "org_id", "session_id", "role", "party", "created_at"} for p in people)  # no name column


@pytest.mark.parametrize("over", [
    {"kind": "daily"}, {"scope_kind": "Bad Kind"}, {"scope_ref": "  "}, {"held_at": "not a date"},
    {"participants": [{"role": "Ana Souza"}]}, {"participants": [{"role": "analyst", "party": "stranger"}]},
])
def test_session_refusals(service, over):
    args = dict(scope_kind="meta_ads_account", scope_ref="act_1", held_at="2026-12-03T14:00:00+00:00", kind="weekly")
    args.update(over)
    with pytest.raises(OrganError):
        service.open_session(ORG_A, **args)


# -- decisions -----------------------------------------------------------------------------------------------------
def test_a_decision_stores_its_trigger_as_seen_and_starts_open(service, session):
    st = decide(service, session)
    d = st.decision
    assert st.status == "open" and [e["event"] for e in st.events] == ["opened"]
    assert (d["kind"], d["reason_code"], d["owner_party"], d["owner_role"], d["due_on"]) == ("trocar_imovel", "frequencia", "agency", "analyst", "2026-12-10")
    assert (d["trigger_metric"], d["trigger_value"], d["trigger_window"], d["trigger_source"], d["trigger_definition_version"]) == ("cpl", 42.0, "7d", "ads_api", "v1")
    assert [(s["subject_kind"], s["subject_ref"]) for s in st.subjects] == [("property", "ONE10341")]


def test_review_date_is_the_meeting_day_plus_the_delay(service, session):
    assert decide(service, session).decision["review_on"] == "2026-12-17"            # default 14 days
    assert decide(service, session, review_after_days=7).decision["review_on"] == "2026-12-10"


@pytest.mark.parametrize("over", [
    {"kind": "inventar"}, {"reason_code": "humor"}, {"owner_party": "agency2"}, {"owner_role": "Not A Slug"},
    {"subjects": []}, {"subjects": [{"kind": "planet", "ref": "x"}]}, {"subjects": [{"kind": "property", "ref": " "}]},
    {"review_after_days": 0}, {"trigger": Snapshot("revenue", 1.0, "7d", "x", "2026-12-03T10:00:00+00:00")},
    {"trigger": Snapshot("cpl", None, "7d", "x", "2026-12-03T10:00:00+00:00")},
])
def test_decision_refusals(service, session, over):
    with pytest.raises(OrganError):
        decide(service, session, **over)


def test_vocabulary_refusals_carry_a_stable_code(service, session):
    with pytest.raises(DecisionError) as exc:
        decide(service, session, kind="inventar")
    assert exc.value.code == "vocabulario_invalido"


def test_a_decision_needs_a_session_of_the_same_org(service, session):
    with pytest.raises(OrganError):
        service.open_decision(ORG_B, session["id"], kind="manter", subjects=[{"kind": "adset", "ref": "1"}], reason_code="teste", owner_party="both")
    with pytest.raises(OrganError):
        service.open_decision(ORG_A, str(uuid.uuid4()), kind="manter", subjects=[{"kind": "adset", "ref": "1"}], reason_code="teste", owner_party="both")


def test_a_decision_without_a_trigger_is_allowed(service, session):
    st = decide(service, session, trigger=None, kind="manter")
    assert st.decision["trigger_metric"] is None and st.status == "open"


# -- lifecycle -----------------------------------------------------------------------------------------------------
def test_status_is_a_projection_of_the_events(service, session):
    st = decide(service, session)
    assert project_status(["opened"]) == "open"
    st = service.mark_done(ORG_A, st.id, actor_id=U1, note="criativo trocado")
    assert st.status == "done" and project_status(e["event"] for e in st.events) == "done"
    assert "status" not in st.decision                                               # no mutable status column
    assert [e["event"] for e in service.history(ORG_A, st.id)] == ["opened", "marked_done"]
    assert service.history(ORG_A, st.id)[1]["actor_id"] == U1


def test_one_outcome_per_decision(service, session):
    st = decide(service, session)
    service.mark_not_done(ORG_A, st.id)
    for call in (service.mark_done, service.cancel, service.mark_not_done):
        with pytest.raises(DecisionError) as exc:
            call(ORG_A, st.id)
        assert exc.value.code == "decisao_ja_resolvida"
    assert service.state(ORG_A, st.id).status == "not_done"


def test_an_unknown_or_foreign_decision_is_not_found(service, session):
    st = decide(service, session)
    with pytest.raises(OrganError):
        service.mark_done(ORG_B, st.id)
    with pytest.raises(OrganError):
        service.mark_done(ORG_A, str(uuid.uuid4()))


# -- grading -------------------------------------------------------------------------------------------------------
def test_grading_compares_the_stored_trigger_to_the_ports_after_snapshot(service, session):
    st = service.mark_done(ORG_A, decide(service, session).id)
    port = FakeAfterSnapshotPort({st.id: Snapshot("cpl", 30.0, "7d", "ads_api", "2026-12-17T10:00:00+00:00")})
    graded = service.grade(ORG_A, st.id, port)
    assert graded.status == "graded"
    e = graded.graded
    assert (e["grade"], e["after_metric"], e["after_value"], e["delta"]) == ("improved", "cpl", 30.0, -12.0)
    assert e["delta_pct"] == pytest.approx(-12 / 42 * 100)
    assert graded.decision["trigger_value"] == 42.0                                  # the trigger is NOT recomputed
    seen = port.calls
    assert seen == [st.id]


def test_the_port_sees_the_decision_and_its_subjects(service, session):
    st = service.mark_done(ORG_A, decide(service, session).id)
    captured = {}

    def answer(org, decision):
        captured.update(decision)
        return Snapshot("cpl", 80.0, "7d", "x", "2026-12-17T10:00:00+00:00")

    assert service.grade(ORG_A, st.id, FakeAfterSnapshotPort(answer)).graded["grade"] == "worsened"
    assert captured["trigger_metric"] == "cpl" and captured["subjects"][0]["subject_ref"] == "ONE10341"


def test_missing_after_data_is_graded_insufficient_not_an_error(service, session):
    st = service.mark_done(ORG_A, decide(service, session).id)
    graded = service.grade(ORG_A, st.id, FakeAfterSnapshotPort())
    assert graded.graded["grade"] == "insufficient_data" and graded.graded["note"] == "no_after_value"


def test_a_decision_without_a_trigger_grades_insufficient(service, session):
    st = service.mark_done(ORG_A, decide(service, session, trigger=None).id)
    port = FakeAfterSnapshotPort({st.id: Snapshot("cpl", 1.0)})
    assert service.grade(ORG_A, st.id, port).graded["grade"] == "insufficient_data"


def test_direction_comes_from_the_hosts_metric_vocabulary(service, session):
    st = service.mark_done(ORG_A, decide(service, session, trigger=Snapshot("leads", 10.0, "7d", "x", "2026-12-03T10:00:00+00:00")).id)
    port = FakeAfterSnapshotPort({st.id: Snapshot("leads", 20.0)})
    assert service.grade(ORG_A, st.id, port).graded["grade"] == "improved"          # leads: higher is better


@pytest.mark.parametrize("outcome,code_", [("open", "decisao_nao_executada"), ("mark_not_done", "decisao_nao_executada"),
                                          ("cancel", "decisao_nao_executada")])
def test_only_a_done_decision_can_be_graded(service, session, outcome, code_):
    st = decide(service, session)
    if outcome != "open":
        getattr(service, outcome)(ORG_A, st.id)
    with pytest.raises(DecisionError) as exc:
        service.grade(ORG_A, st.id, FakeAfterSnapshotPort())
    assert exc.value.code == code_


def test_a_decision_is_graded_once(service, session):
    st = service.mark_done(ORG_A, decide(service, session).id)
    service.grade(ORG_A, st.id, FakeAfterSnapshotPort())
    with pytest.raises(DecisionError) as exc:
        service.grade(ORG_A, st.id, FakeAfterSnapshotPort())
    assert exc.value.code == "decisao_ja_avaliada"


# -- review / follow-up queries ------------------------------------------------------------------------------------
def test_due_for_review_lists_done_ungraded_decisions_whose_date_came(service, session):
    done = service.mark_done(ORG_A, decide(service, session).id)
    service.mark_done(ORG_A, decide(service, session, review_after_days=60).id)       # review far away
    decide(service, session)                                                         # still open
    graded = service.mark_done(ORG_A, decide(service, session).id)
    service.grade(ORG_A, graded.id, FakeAfterSnapshotPort())
    assert service.due_for_review(ORG_A, "2026-12-16") == []
    assert [s.id for s in service.due_for_review(ORG_A, "2026-12-17")] == [done.id]
    assert service.due_for_review(ORG_B, "2026-12-17") == []


def test_grade_due_grades_everything_due(service, session):
    a = service.mark_done(ORG_A, decide(service, session).id)
    b = service.mark_done(ORG_A, decide(service, session).id)
    port = FakeAfterSnapshotPort({a.id: Snapshot("cpl", 20.0), b.id: Snapshot("cpl", 60.0)})
    out = {s.id: s.graded["grade"] for s in service.grade_due(ORG_A, "2026-12-20", port)}
    assert out == {a.id: "improved", b.id: "worsened"}
    assert service.due_for_review(ORG_A, "2026-12-20") == []


def test_due_for_review_can_be_scoped_to_a_session_scope(service, session):
    other = service.open_session(ORG_A, scope_kind="meta_ads_account", scope_ref="act_2", held_at="2026-12-03T14:00:00+00:00", kind="weekly")
    mine = service.mark_done(ORG_A, decide(service, session).id)
    service.mark_done(ORG_A, decide(service, other).id)
    assert [s.id for s in service.due_for_review(ORG_A, "2026-12-20", scope=("meta_ads_account", "act_1"))] == [mine.id]


def test_overdue_without_follow_up(service, session):
    late = decide(service, session, due_on="2026-12-05")
    decide(service, session, due_on="2026-12-30")                                    # not due yet
    decide(service, session, due_on=None)                                            # no due date
    done = decide(service, session, due_on="2026-12-05")
    service.mark_done(ORG_A, done.id)                                                # resolved: not overdue
    assert [s.id for s in service.overdue_without_follow_up(ORG_A, "2026-12-06")] == [late.id]
    assert service.overdue_without_follow_up(ORG_A, "2026-12-05") == []              # due today is not overdue yet


def test_flagging_overdue_removes_it_from_the_query_and_is_idempotent(service, session):
    late = decide(service, session, due_on="2026-12-05")
    flagged = service.flag_overdue_all(ORG_A, "2026-12-06")
    assert [s.id for s in flagged] == [late.id] and flagged[0].follow_up_flagged and flagged[0].status == "open"
    assert service.overdue_without_follow_up(ORG_A, "2026-12-06") == []
    again = service.flag_overdue(ORG_A, late.id)                                     # a repeat is a no-op
    assert [e["event"] for e in again.events].count("follow_up_overdue") == 1


def test_a_resolved_decision_cannot_be_flagged_overdue(service, session):
    st = service.mark_done(ORG_A, decide(service, session, due_on="2026-12-05").id)
    with pytest.raises(DecisionError):
        service.flag_overdue(ORG_A, st.id)


def test_a_subjects_history_across_meetings(service, session):
    later = service.open_session(ORG_A, scope_kind="meta_ads_account", scope_ref="act_1", held_at="2026-12-10T14:00:00+00:00", kind="weekly")
    first = decide(service, session)
    second = service.open_decision(ORG_A, later["id"], kind="pausar", subjects=[{"kind": "property", "ref": "ONE10341"}],
                                   reason_code="vendido", owner_party="client")
    decide(service, session, subjects=[{"kind": "property", "ref": "ONE99999"}])
    assert {s.id for s in service.decisions_about(ORG_A, "property", "ONE10341")} == {first.id, second.id}
    assert service.decisions_about(ORG_B, "property", "ONE10341") == []
