"""Close / reopen a weekly meeting (owner decision 2026-12-06: "lock it, allow reopen").

The lifecycle is append-only events (``ads_meeting_events``: ``closed`` / ``reopened``), the state is DERIVED from the latest one.
While closed: new decisions and quality feedback are refused (409 ``reuniao_encerrada``). Grading the outcome of a decision made in
an EARLIER meeting is never blocked (that happens in the next meeting). Seams: ``FakeAdminClient`` + an injected, steppable clock."""
from __future__ import annotations

from datetime import date, datetime, timedelta
from uuid import UUID, uuid4

import pytest

from noctusai_lib.domain._organ_common import OrganError
from tests.modules.meta_ads.test_meeting_brief import BASE, NOW, ORG, PESSOA, como, open_week, service, world

WK = date(2026, 11, 27)
ACTOR = UUID("00000000-0000-4000-8000-0000000000c1")
DECISION = {"kind": "manter", "reason_code": "custo", "owner_party": "one", "property_code": "ONE10341"}
FEEDBACK = {"property_code": "ONE10341", "quality": "bom", "reason": "agendou_visita"}


class Clock:
    def __init__(self) -> None:
        self.t = NOW

    def __call__(self) -> datetime:
        self.t += timedelta(minutes=1)
        return self.t


def svc_and_admin():
    admin = world()
    svc = service(admin)
    svc._now = Clock()
    return svc, admin


def code_of(exc: pytest.ExceptionInfo) -> tuple[int, str]:
    e = exc.value
    assert isinstance(e, OrganError)
    return e.status_code, e.code


def test_lifecycle_open_close_reopen_close_is_append_only_and_state_is_derived():
    svc, admin = svc_and_admin()
    mid = open_week(svc)["meeting"]["id"]
    assert svc.brief(org_id=ORG, week_start=WK)["meeting"]["status"] == "aberta"
    closed = svc.close_meeting(org_id=ORG, meeting_id=mid, actor_id=ACTOR)
    assert closed["status"] == "encerrada" and closed["closed_by"] == str(ACTOR) and closed["closed_at"]
    reopened = svc.reopen_meeting(org_id=ORG, meeting_id=mid, actor_id=ACTOR)
    assert reopened["status"] == "aberta" and reopened["closed_at"] is None and reopened["closed_by"] is None
    again = svc.close_meeting(org_id=ORG, meeting_id=mid, actor_id=None)
    assert again["status"] == "encerrada" and again["closed_by"] is None
    assert [e["event_type"] for e in admin.tables["ads_meeting_events"]] == ["closed", "reopened", "closed"]
    assert all(e["session_id"] == mid and e["org_id"] == str(ORG) for e in admin.tables["ads_meeting_events"])
    assert "status" not in admin.tables["ads_meeting_snapshots"][0]  # no mutable status column anywhere


def test_double_close_and_reopening_an_open_meeting_are_409_coded():
    svc, _ = svc_and_admin()
    mid = open_week(svc)["meeting"]["id"]
    with pytest.raises(OrganError) as e:
        svc.reopen_meeting(org_id=ORG, meeting_id=mid, actor_id=ACTOR)
    assert code_of(e) == (409, "reuniao_nao_encerrada")
    svc.close_meeting(org_id=ORG, meeting_id=mid, actor_id=ACTOR)
    with pytest.raises(OrganError) as e:
        svc.close_meeting(org_id=ORG, meeting_id=mid, actor_id=ACTOR)
    assert code_of(e) == (409, "reuniao_ja_encerrada")


def test_unknown_meeting_is_404_for_close_and_reopen():
    svc, _ = svc_and_admin()
    for call in (svc.close_meeting, svc.reopen_meeting):
        with pytest.raises(Exception) as e:
            call(org_id=ORG, meeting_id=str(uuid4()), actor_id=ACTOR)
        assert getattr(e.value, "status_code", None) == 404


def test_a_closed_meeting_refuses_new_decisions_and_feedback_until_reopened():
    svc, admin = svc_and_admin()
    mid = open_week(svc)["meeting"]["id"]
    svc.close_meeting(org_id=ORG, meeting_id=mid, actor_id=ACTOR)
    with pytest.raises(OrganError) as e:
        svc.record_decision(org_id=ORG, meeting_id=mid, actor_id=ACTOR, **DECISION)
    assert code_of(e) == (409, "reuniao_encerrada")
    with pytest.raises(OrganError) as e:
        svc.record_feedback(org_id=ORG, meeting_id=mid, actor_id=ACTOR, **FEEDBACK)
    assert code_of(e) == (409, "reuniao_encerrada")
    assert not admin.tables.get("ads_meeting_feedback")
    svc.reopen_meeting(org_id=ORG, meeting_id=mid, actor_id=ACTOR)
    assert svc.record_decision(org_id=ORG, meeting_id=mid, actor_id=ACTOR, **DECISION)["status"] == "open"
    assert svc.record_feedback(org_id=ORG, meeting_id=mid, actor_id=ACTOR, **FEEDBACK)["quality"] == "bom"


def test_grading_a_decision_outcome_is_still_allowed_while_its_meeting_is_closed():
    svc, _ = svc_and_admin()
    mid = open_week(svc)["meeting"]["id"]
    dec = svc.record_decision(org_id=ORG, meeting_id=mid, actor_id=ACTOR, **DECISION)
    svc.close_meeting(org_id=ORG, meeting_id=mid, actor_id=ACTOR)
    out = svc.decision_outcome(org_id=ORG, decision_id=dec["id"], outcome="done", actor_id=ACTOR)
    assert out["status"] == "done"


def test_brief_meeting_and_recap_reflect_the_state():
    svc, _ = svc_and_admin()
    mid = open_week(svc)["meeting"]["id"]
    wk = WK
    assert svc.brief(org_id=ORG, week_start=wk)["meeting"]["status"] == "aberta"
    assert "ENCERRADA" not in svc.recap_text(org_id=ORG, meeting_id=mid)
    svc.close_meeting(org_id=ORG, meeting_id=mid, actor_id=ACTOR)
    m = svc.brief(org_id=ORG, week_start=wk)["meeting"]
    assert m["status"] == "encerrada" and m["closed_at"] and m["closed_by"] == str(ACTOR)
    assert svc.meeting(org_id=ORG, meeting_id=mid)["meeting"]["status"] == "encerrada"
    assert "REUNIÃO ENCERRADA" in svc.recap_text(org_id=ORG, meeting_id=mid).splitlines()[0]
    svc.reopen_meeting(org_id=ORG, meeting_id=mid, actor_id=ACTOR)
    assert "ENCERRADA" not in svc.recap_text(org_id=ORG, meeting_id=mid)


def test_another_orgs_events_never_change_this_meetings_state():
    svc, admin = svc_and_admin()
    mid = open_week(svc)["meeting"]["id"]
    admin.tables.setdefault("ads_meeting_events", []).append(
        {"id": "x", "org_id": "11111111-2222-4333-8444-555555555555", "session_id": mid, "event_type": "closed",
         "actor_id": None, "created_at": NOW.isoformat()})
    assert svc.meeting(org_id=ORG, meeting_id=mid)["meeting"]["status"] == "aberta"


def test_http_close_reopen_flow_and_refusals():
    svc, _ = svc_and_admin()
    with como(PESSOA, svc=svc) as c:
        mid = c.post(BASE, json={"week_start": "2026-11-27"}).json()["meeting"]["id"]
        assert c.post(f"{BASE}/{mid}/reopen").status_code == 409
        closed = c.post(f"{BASE}/{mid}/close")
        assert closed.status_code == 200 and closed.json()["status"] == "encerrada"
        twice = c.post(f"{BASE}/{mid}/close")
        assert twice.status_code == 409 and "reuniao_ja_encerrada" in twice.text
        dec = c.post(f"{BASE}/{mid}/decisions", json=DECISION)
        assert dec.status_code == 409 and "reuniao_encerrada" in dec.text
        fb = c.post(f"{BASE}/{mid}/feedback", json=FEEDBACK)
        assert fb.status_code == 409 and "reuniao_encerrada" in fb.text
        assert c.get(f"{BASE}/brief?week_start=2026-11-27").json()["meeting"]["status"] == "encerrada"
        assert c.post(f"{BASE}/{mid}/reopen").json()["status"] == "aberta"
        assert c.post(f"{BASE}/{mid}/decisions", json=DECISION).status_code == 201
