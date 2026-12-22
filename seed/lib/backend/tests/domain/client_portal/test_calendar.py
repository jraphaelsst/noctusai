"""The professional's calendar: taken, forecast and free hours, and putting a client in one of them.

T0 is Monday 2026-12-21 09:00 in São Paulo. Sessions of a weekly schedule are created one week ahead (`horizon_weeks=1`).
"""
from __future__ import annotations

from datetime import datetime
from uuid import uuid4

import pytest

from .conftest import ORG_A, SupabasePortalStore

CAL = "/api/portal-admin/calendar"
MONDAY, TUESDAY, WEDNESDAY = "2026-12-28", "2026-12-22", "2026-12-23"


def admin(w, method, path, body=None, who="admin", **kw):
    return w.staff.request(method, CAL + path, json=body, headers=w.h(who), **kw)


def slot(w, recurrence="semanal", date=WEDNESDAY, start="10:00", minutes=50, **more):
    r = admin(w, "POST", "/slots", {"recurrence": recurrence, "date": date, "start_time": start, "duration_min": minutes, **more})
    assert r.status_code == 201, r.json()
    return r.json()["data"]


def events(w, start="2026-12-21", end="2027-01-31", kind=None):
    r = admin(w, "GET", f"?from={start}&to={end}", who="staff")
    assert r.status_code == 200, r.json()
    return [e for e in r.json()["data"] if kind in (None, e["kind"])]


def starts(w, kind, **span):
    return [e["starts_at"][:16] for e in events(w, kind=kind, **span)]


def code(r) -> tuple:
    return r.status_code, r.json()["error"]["code"]


def session(w, cid, at, **more) -> str:
    """A session the staff make through the clients organ."""
    return str(w.clients.create_session(ORG_A, cid, {"starts_at": datetime.fromisoformat(at), "duration_min": 50, **more})["id"])


def weekly(w, cid, weekday=2, at="10:00", minutes=50):
    return w.clients.create_schedule(ORG_A, cid, {"weekday": weekday, "time": at, "duration_min": minutes, "price_cents": 20000})


def test_ac19_a_weekly_client_shows_three_weeks_ahead_as_forecast(w):
    cid = w.client(name="Ana")
    weekly(w, cid)
    got = events(w)
    assert [(e["kind"], e["starts_at"][:16]) for e in got[:4]] == [
        ("sessao", "2026-12-23T10:00"), ("previsto", "2026-12-30T10:00"), ("previsto", "2027-01-06T10:00"), ("previsto", "2027-01-13T10:00")]
    ahead = got[3]
    assert ahead["key"] == f"previsto:{ahead['schedule_id']}:2027-01-13" and ahead["session_id"] is None
    assert (ahead["client_id"], ahead["client_name"], ahead["recurring"], ahead["duration_min"]) == (cid, "Ana", True, 50)


def test_reading_the_calendar_writes_nothing(w):
    weekly(w, w.client())
    slot(w, date=TUESDAY)
    before = w.store.select("calendar_versions", eq={"org_id": ORG_A}), w.events()
    events(w)
    assert (w.store.select("calendar_versions", eq={"org_id": ORG_A}), w.events()) == before


def test_a_free_hour_is_an_event_and_a_session_over_one_date_takes_only_that_date(w):
    made = slot(w)
    assert {k: made[k] for k in ("recurrence", "weekday", "slot_date", "start_time", "status")} == {
        "recurrence": "semanal", "weekday": 2, "slot_date": None, "start_time": "10:00", "status": "aberto"}
    session(w, w.client(), "2026-12-30T10:30:00-03:00")
    free = starts(w, "livre", end="2027-01-06")
    assert free == ["2026-12-23T10:00", "2027-01-06T10:00"]
    assert w.events() == ["disponibilidade_alterada"]


@pytest.mark.parametrize("body,field", [
    ({"date": "2026-12-14"}, "date"), ({"start_time": "23:30"}, "duration_min"), ({"ends_on": "2026-12-01"}, "ends_on"),
])
def test_a_slot_that_makes_no_sense_is_refused(w, body, field):
    base = {"recurrence": "semanal", "date": WEDNESDAY, "start_time": "10:00", "duration_min": 50}
    assert code(admin(w, "POST", "/slots", {**base, **body})) == (422, "DATA_INVALIDA")


@pytest.mark.parametrize("body", [{"duration_min": 0}, {"recurrence": "mensal"}, {"org_id": "x"}, {"start_time": "25:00"}])
def test_a_malformed_slot_is_refused(w, body):
    base = {"recurrence": "semanal", "date": WEDNESDAY, "start_time": "10:00", "duration_min": 50}
    assert code(admin(w, "POST", "/slots", {**base, **body})) == (422, "VALIDATION_ERROR")


def test_a_free_hour_never_repeats_over_another_nor_over_a_fixed_client(w):
    slot(w)
    weekly(w, w.client(), weekday=3)
    base = {"duration_min": 50, "recurrence": "semanal"}
    for body in ({"date": MONDAY, "start_time": "10:00"},):
        assert admin(w, "POST", "/slots", {**base, **body}).status_code == 201
    for body in (
        {"date": "2027-01-06", "start_time": "10:30"},  # the same weekday, two weeks later
        {"date": "2026-12-24", "start_time": "09:30"},  # a client's fixed hour
        {"date": "2027-01-14", "start_time": "10:00", "recurrence": "unica"},  # ... three weeks ahead, no session yet
    ):
        assert code(admin(w, "POST", "/slots", {**base, **body})) == (409, "HORARIO_OCUPADO"), body
    assert admin(w, "POST", "/slots", {**base, "date": WEDNESDAY, "start_time": "10:50"}).status_code == 201  # back to back is fine


def test_editing_one_date_this_and_the_next_ones_or_all(w):
    s = slot(w)
    path = f"/slots/{s['id']}"
    one = admin(w, "PATCH", path, {"scope": "esta", "date": "2026-12-30", "start_time": "15:00"})
    assert one.status_code == 200 and one.json()["data"]["recurrence"] == "unica"
    assert starts(w, "livre", end="2027-01-06") == ["2026-12-23T10:00", "2026-12-30T15:00", "2027-01-06T10:00"]
    later = admin(w, "PATCH", path, {"scope": "esta_e_seguintes", "date": "2027-01-06", "start_time": "11:00"})
    assert later.status_code == 200 and later.json()["data"]["id"] != s["id"]
    assert starts(w, "livre", end="2027-01-13") == ["2026-12-23T10:00", "2026-12-30T15:00", "2027-01-06T11:00", "2027-01-13T11:00"]
    whole = admin(w, "PATCH", f"/slots/{later.json()['data']['id']}", {"scope": "todas", "start_time": "12:00"})
    assert whole.json()["data"]["id"] == later.json()["data"]["id"]
    assert starts(w, "livre", start="2027-01-06", end="2027-01-13") == ["2027-01-06T12:00", "2027-01-13T12:00"]


def test_moving_one_date_to_another_day(w):
    s = slot(w)
    r = admin(w, "PATCH", f"/slots/{s['id']}", {"scope": "esta", "occurrence_date": "2026-12-30", "date": "2026-12-31"})
    assert r.status_code == 200
    assert starts(w, "livre", end="2027-01-06") == ["2026-12-23T10:00", "2026-12-31T10:00", "2027-01-06T10:00"]


def test_an_edit_that_lands_on_somebody_changes_nothing(w):
    s = slot(w)
    weekly(w, w.client(), at="14:00")
    before = starts(w, "livre")
    for scope in ("esta", "esta_e_seguintes", "todas"):
        assert code(admin(w, "PATCH", f"/slots/{s['id']}", {"scope": scope, "date": "2026-12-30", "start_time": "14:20"})) == (409, "HORARIO_OCUPADO")
    assert starts(w, "livre") == before


@pytest.mark.parametrize("query,left", [
    ("?scope=esta&date=2026-12-30", ["2026-12-23T10:00", "2027-01-06T10:00", "2027-01-13T10:00"]),
    ("?scope=esta_e_seguintes&date=2026-12-30", ["2026-12-23T10:00"]),
    ("?scope=todas", []),
])
def test_removing_one_date_the_next_ones_or_all(w, query, left):
    s = slot(w)
    assert admin(w, "DELETE", f"/slots/{s['id']}{query}").status_code == 204
    assert starts(w, "livre", end="2027-01-13") == left


def test_removing_needs_a_date_the_hour_really_has(w):
    s = slot(w)
    assert code(admin(w, "DELETE", f"/slots/{s['id']}?scope=esta")) == (422, "DATA_INVALIDA")
    assert admin(w, "DELETE", f"/slots/{s['id']}?scope=esta&date={TUESDAY}").status_code == 404


def fill(w, slot_id, cid, mode="unica", date=WEDNESDAY, **more):
    return admin(w, "POST", f"/slots/{slot_id}/fill", {"client_id": cid, "mode": mode, "date": date, **more})


def test_filling_one_date_leaves_the_weekly_hour_open_on_the_others(w):
    s, ana, bia = slot(w), w.client(name="Ana"), w.client(name="Bia")
    r = fill(w, s["id"], ana, price_cents=15000)
    assert r.status_code == 201
    got = r.json()["data"]
    row = w.clients.store.get_session(ORG_A, got["session_id"])
    assert got["schedule_id"] is None and (row["price_cents"], row["status"], row["client_id"]) == (15000, "agendada", ana)
    assert starts(w, "livre", end="2027-01-06") == ["2026-12-30T10:00", "2027-01-06T10:00"]
    assert code(fill(w, s["id"], bia)) == (409, "HORARIO_OCUPADO")
    assert fill(w, s["id"], bia, date="2026-12-30").status_code == 201


def test_filling_for_good_creates_the_weekly_schedule_and_closes_the_hour(w):
    s, ana = slot(w), w.client(name="Ana")
    got = fill(w, s["id"], ana, mode="semanal").json()["data"]
    assert got["schedule_id"] and w.clients.store.get_session(ORG_A, got["session_id"])["schedule_id"] == got["schedule_id"]
    [row] = w.store.select("availability_slots", eq={"org_id": ORG_A})
    assert (row["status"], row["filled_schedule_id"]) == ("preenchido", got["schedule_id"])
    assert starts(w, "livre") == [] and starts(w, "previsto", end="2027-01-06") == ["2026-12-30T10:00", "2027-01-06T10:00"]
    assert code(fill(w, s["id"], w.client(name="Bia"), date="2026-12-30")) == (409, "ESTADO_INVALIDO")
    kinds = [e["kind"] for e in w.clients.store.events_of_client(ORG_A, ana)]
    assert "schedule_created" in kinds


def test_a_weekly_client_cannot_take_an_hour_somebody_already_has_on_a_later_date(w):
    s, ana, bia = slot(w), w.client(name="Ana"), w.client(name="Bia")
    assert fill(w, s["id"], bia, date="2027-01-13").status_code == 201
    assert code(fill(w, s["id"], ana, mode="semanal")) == (409, "HORARIO_OCUPADO")


def test_a_taken_hour_can_be_created_directly_and_takes_the_free_one_it_covers(w):
    slot(w, recurrence="unica")
    r = admin(w, "POST", "/events", {"client_id": w.client(), "recurrence": "unica", "date": WEDNESDAY, "start_time": "10:00", "duration_min": 50})
    assert r.status_code == 201 and r.json()["data"]["session_id"]
    [row] = w.store.select("availability_slots", eq={"org_id": ORG_A})
    assert (row["status"], str(row["filled_session_id"])) == ("preenchido", r.json()["data"]["session_id"])
    again = {"client_id": w.client(name="Bia"), "recurrence": "semanal", "date": WEDNESDAY, "start_time": "10:30", "duration_min": 50}
    assert code(admin(w, "POST", "/events", again)) == (409, "HORARIO_OCUPADO")


class Racing:
    """The store, with somebody else acting right before our first write -- the instant every race needs."""

    def __init__(self, store, rival) -> None:
        self._store, self._rival = store, rival

    def __getattr__(self, name):
        return getattr(self._store, name)

    def apply(self, ops):
        rival, self._rival = self._rival, None
        if rival:
            rival()
        return self._store.apply(ops)


@pytest.mark.parametrize("mode", ["unica", "semanal"])
def test_ac18_two_fills_of_one_hour_at_the_same_time(w, mode):
    s, ana, bia = slot(w), w.client(name="Ana"), w.client(name="Bia")
    first = []
    w.svc.store = Racing(w.store, lambda: first.append(fill(w, s["id"], bia, mode=mode)))
    second = fill(w, s["id"], ana, mode=mode)
    assert (first[0].status_code, second.status_code) == (201, 409)
    assert w.clients.store.sessions_of_clients(ORG_A, [ana]) == [] == w.clients.store.schedules_of_client(ORG_A, ana)


def test_ac18_a_session_the_staff_create_meanwhile_is_seen(w):
    """Through the clients organ, which knows nothing of the portal: the trigger is what makes it visible."""
    if not isinstance(w.store, SupabasePortalStore):
        pytest.skip("triggers live in the database")
    s, ana, bia = slot(w), w.client(name="Ana"), w.client(name="Bia")
    w.svc.store = Racing(w.store, lambda: session(w, bia, f"{WEDNESDAY}T10:00:00-03:00"))
    assert code(fill(w, s["id"], ana)) == (409, "HORARIO_OCUPADO")
    assert w.clients.store.sessions_of_clients(ORG_A, [ana]) == []


def test_who_may_do_what(w):
    s = slot(w)
    path = f"/slots/{s['id']}"
    writes = [("POST", "/slots", {}), ("PATCH", path, {}), ("DELETE", path + "?scope=todas", None), ("POST", path + "/fill", {}), ("POST", "/events", {})]
    for method, p, body in writes:
        assert w.staff.request(method, CAL + p, json=body).status_code == 401
        assert admin(w, method, p, body, who="staff").status_code == 403
    assert w.staff.get(CAL + "?from=2026-12-21&to=2026-12-22").status_code == 401
    assert admin(w, "GET", "?from=2026-12-21&to=2026-12-22", who="admin-b").json()["data"] == []
    assert admin(w, "DELETE", path + "?scope=todas", who="admin-b").status_code == 404
    assert admin(w, "POST", path + "/fill", {"client_id": str(uuid4()), "mode": "unica", "date": WEDNESDAY}).status_code == 404


def test_the_range_is_bounded(w):
    assert code(admin(w, "GET", "?from=2026-12-21&to=2027-02-21")) == (422, "DATA_INVALIDA")
    assert code(admin(w, "GET", "?from=2026-12-21&to=2026-12-20")) == (422, "DATA_INVALIDA")


