"""A client asks to move a session: what she is offered, the state machine, and the one transaction that moves it."""
from __future__ import annotations

import json

import pytest

from noctusai_lib.security.field_crypto import AberturaFalhou

from .conftest import ORG_A, SupabasePortalStore
from .test_calendar import Racing, code, session, slot

WHEN = "2026-12-23T10:00:00-03:00"  # her session: Wednesday 10:00
FREE = "2026-12-24T14:00:00-03:00"  # a free hour: Thursday 14:00
REQUEST_KEYS = {"id", "session_id", "session_starts_at", "status", "requested_starts_at", "preference_text", "proposed_starts_at",
                "reply_text", "created_at", "updated_at"}


def hers(w, method, path, body=None, who="ana"):
    return w.http.request(method, "/api/portal" + path, json=body, headers=w.h(who))


def staff(w, request_id, action, body=None, who="admin"):
    return w.staff.post(f"/api/portal-admin/reschedule/{request_id}/{action}", json=body or {}, headers=w.h(who))


@pytest.fixture
def ana(w):
    """Ana, her session on Wednesday and a weekly free hour on Thursday."""
    cid = w.linked("ana")
    slot(w, date="2026-12-24", start="14:00")
    return {"client": cid, "session": session(w, cid, WHEN)}


def ask(w, ana, **wish) -> dict:
    r = hers(w, "POST", "/reschedule", {"session_id": ana["session"], **(wish or {"starts_at": FREE})})
    assert r.status_code == 201, r.json()
    return r.json()["data"]


def row(w, request_id) -> dict:
    return w.store.select("reschedule_requests", eq={"org_id": ORG_A, "id": request_id})[0]


def live(w, cid) -> list:
    return sorted(s["status"] for s in w.clients.store.sessions_of_clients(ORG_A, [cid]))


def test_she_sees_her_next_session_and_the_past_ones_and_nothing_internal(w, ana):
    session(w, ana["client"], "2026-12-26T10:00:00-03:00", notes="segredo", price_cents=100)
    old = session(w, ana["client"], "2026-12-14T10:00:00-03:00")
    got = hers(w, "GET", "/sessions").json()["data"]
    assert got["next"] == {"id": ana["session"], "starts_at": WHEN, "duration_min": 50, "status": "agendada", "status_label": "Agendada",
                           "open_request_id": None, "entries_count": 0}
    assert [s["id"] for s in got["past"]] == [old]
    assert "segredo" not in json.dumps(got)


def test_ac1_ac17_another_clients_session_and_request_do_not_exist(w, ana):
    w.linked("bia")
    mine = ask(w, ana)
    for method, path, body in (
        ("GET", f"/reschedule/slots?session_id={ana['session']}", None), ("POST", "/reschedule", {"session_id": ana["session"], "starts_at": FREE}),
        ("POST", f"/reschedule/{mine['id']}/cancel", {}), ("POST", f"/reschedule/{mine['id']}/accept", {}),
        ("POST", f"/reschedule/{mine['id']}/reply", {"starts_at": FREE}),
    ):
        assert hers(w, method, path, body, who="bia").status_code == 404, path
    assert hers(w, "GET", "/reschedule", who="bia").json()["data"] == []
    assert hers(w, "GET", "/sessions", who="bia").json()["data"] == {"next": None, "past": []}


def test_ac7_an_hour_another_client_has_every_week_is_never_offered(w, ana):
    """Ten days ahead there is no session of hers yet, only the weekly schedule: it must hold the hour all the same."""
    slot(w, date="2026-12-29", start="16:00", recurrence="unica")
    w.clients.create_schedule(ORG_A, w.client(name="Bia"), {"weekday": 3, "time": "14:30", "duration_min": 50})
    got = [s["starts_at"] for s in hers(w, "GET", f"/reschedule/slots?session_id={ana['session']}").json()["data"]]
    assert got == ["2026-12-29T16:00:00-03:00"]


def test_s8_the_offer_is_short_and_leaves_a_day_of_notice(w, ana):
    for hour in ("08:00", "09:00", "11:00", "15:00"):
        slot(w, date="2026-12-22", start=hour)
        slot(w, date="2026-12-25", start=hour)
    got = [s["starts_at"][:16] for s in hers(w, "GET", f"/reschedule/slots?session_id={ana['session']}").json()["data"]]
    assert got == ["2026-12-22T09:00", "2026-12-22T11:00", "2026-12-24T14:00", "2026-12-25T08:00", "2026-12-25T09:00", "2026-12-29T08:00"]


def test_s8_taken_unknown_and_too_soon_are_one_answer(w, ana):
    session(w, w.client(name="Bia"), "2026-12-31T14:00:00-03:00")
    answers = [hers(w, "POST", "/reschedule", {"session_id": ana["session"], "starts_at": at}) for at in (
        "2026-12-31T14:00:00-03:00", "2026-12-24T09:00:00-03:00", "2026-12-21T10:00:00-03:00", "2027-03-01T14:00:00-03:00")]
    assert {(r.status_code, json.dumps(r.json(), sort_keys=True)) for r in answers} == {(409, json.dumps(answers[0].json(), sort_keys=True))}
    assert answers[0].json()["error"]["code"] == "HORARIO_INDISPONIVEL"


@pytest.mark.parametrize("body", [{}, {"starts_at": FREE, "preference_text": "x"}, {"preference_text": "   "}, {"preference_text": "x" * 501}, {"starts_at": FREE, "client_id": "x"}])
def test_a_request_is_an_hour_or_a_text(w, ana, body):
    assert hers(w, "POST", "/reschedule", {"session_id": ana["session"], **body}).status_code == 422


@pytest.mark.parametrize("at,status", [("2026-12-14T10:00:00-03:00", None), ("2026-12-29T10:00:00-03:00", "cancelada_paciente")])
def test_only_a_future_scheduled_session_can_move(w, ana, at, status):
    sid = session(w, ana["client"], at)
    if status:
        w.clients.update_session(ORG_A, sid, {"status": status})
    assert code(hers(w, "POST", "/reschedule", {"session_id": sid, "starts_at": FREE})) == (409, "SESSAO_NAO_REMARCAVEL")
    assert code(hers(w, "GET", f"/reschedule/slots?session_id={sid}")) == (409, "SESSAO_NAO_REMARCAVEL")


def test_one_open_request_per_session_and_a_daily_limit(w, ana):
    first = ask(w, ana)
    assert set(first) == REQUEST_KEYS and first["status"] == "aguardando_clinica" and first["requested_starts_at"] == FREE
    assert code(hers(w, "POST", "/reschedule", {"session_id": ana["session"], "starts_at": FREE})) == (409, "PEDIDO_ABERTO")
    assert hers(w, "GET", "/sessions").json()["data"]["next"]["open_request_id"] == first["id"]
    hers(w, "POST", f"/reschedule/{first['id']}/cancel", {})
    for _ in range(4):
        hers(w, "POST", f"/reschedule/{ask(w, ana)['id']}/cancel", {})
    assert code(hers(w, "POST", "/reschedule", {"session_id": ana["session"], "starts_at": FREE})) == (409, "LIMITE_DE_PEDIDOS")
    kinds = [n["kind"] for n in w.store.select("portal_notices", eq={"org_id": ORG_A})]
    assert kinds.count("remarcacao_pedida") == 5


def test_ac8_confirming_moves_the_session_in_one_step(w, ana):
    req = ask(w, ana)
    r = staff(w, req["id"], "confirm")
    assert r.status_code == 200 and set(r.json()["data"]) == REQUEST_KEYS | {"client_id", "client_name"}
    saved = row(w, req["id"])
    new = w.clients.store.get_session(ORG_A, saved["new_session_id"])
    assert (saved["status"], new["status"], w.portal_local(new["starts_at"])) == ("confirmada", "agendada", FREE)
    assert live(w, ana["client"]) == ["agendada", "remarcada"]
    assert hers(w, "GET", "/sessions").json()["data"]["next"]["starts_at"] == FREE
    assert "remarcacao_confirmada" in w.events()
    assert code(staff(w, req["id"], "confirm")) == (409, "ESTADO_INVALIDO") and live(w, ana["client"]) == ["agendada", "remarcada"]


def test_ac8_the_loser_of_two_confirmations_changes_nothing(w, ana):
    req, first = ask(w, ana), []
    w.svc.store = Racing(w.store, lambda: first.append(staff(w, req["id"], "confirm")))
    second = staff(w, req["id"], "confirm")
    assert (first[0].status_code, code(second)) == (200, (409, "ESTADO_INVALIDO"))
    assert live(w, ana["client"]) == ["agendada", "remarcada"]


def test_ac8_an_hour_taken_meanwhile_leaves_the_request_open(w, ana):
    req = ask(w, ana)
    session(w, w.client(name="Bia"), FREE)
    assert code(staff(w, req["id"], "confirm")) == (409, "HORARIO_OCUPADO")
    assert (row(w, req["id"])["status"], live(w, ana["client"])) == ("aguardando_clinica", ["agendada"])


def test_a_counter_proposal_she_accepts(w, ana):
    req = ask(w, ana, preference_text="depois das 18h")
    assert code(staff(w, req["id"], "confirm")) == (422, "HORARIO_OBRIGATORIO")
    # outside every published hour: the staff may
    r = staff(w, req["id"], "propose", {"starts_at": "2026-12-28T19:00:00-03:00", "reply_text": "Pode ser?"})
    assert r.status_code == 200
    seen = hers(w, "GET", "/reschedule").json()["data"][0]
    assert (seen["status"], seen["proposed_starts_at"], seen["reply_text"], seen["preference_text"]) == (
        "aguardando_paciente", "2026-12-28T19:00:00-03:00", "Pode ser?", "depois das 18h")
    done = hers(w, "POST", f"/reschedule/{req['id']}/accept", {})
    assert done.status_code == 200 and done.json()["data"]["status"] == "confirmada"
    assert hers(w, "GET", "/sessions").json()["data"]["next"]["starts_at"] == "2026-12-28T19:00:00-03:00"


def test_accepting_an_hour_that_was_taken_says_only_that_it_is_gone(w, ana):
    req = ask(w, ana, preference_text="outro dia")
    staff(w, req["id"], "propose", {"starts_at": "2026-12-28T19:00:00-03:00"})
    session(w, w.client(name="Bia"), "2026-12-28T19:00:00-03:00")
    assert code(hers(w, "POST", f"/reschedule/{req['id']}/accept", {})) == (409, "HORARIO_INDISPONIVEL")
    back = hers(w, "POST", f"/reschedule/{req['id']}/reply", {"starts_at": FREE})
    assert (back.json()["data"]["status"], back.json()["data"]["proposed_starts_at"]) == ("aguardando_clinica", None)


def test_the_staff_cannot_confirm_an_hour_she_did_not_ask_for_nor_propose_a_taken_or_past_one(w, ana):
    req = ask(w, ana)
    assert code(staff(w, req["id"], "confirm", {"starts_at": "2026-12-28T19:00:00-03:00"})) == (422, "DATA_INVALIDA")
    session(w, w.client(name="Bia"), "2026-12-28T19:00:00-03:00")
    assert code(staff(w, req["id"], "propose", {"starts_at": "2026-12-28T19:20:00-03:00"})) == (409, "HORARIO_OCUPADO")
    assert code(staff(w, req["id"], "propose", {"starts_at": "2026-12-20T19:20:00-03:00"})) == (422, "DATA_INVALIDA")


#: state -> the actions it allows; every other one is a 409
ALLOWED = {"aguardando_clinica": {"confirm", "propose", "decline", "cancel"}, "aguardando_paciente": {"accept", "reply", "cancel"},
           "confirmada": set(), "recusada": set(), "cancelada": set()}


@pytest.mark.parametrize("state", list(ALLOWED))
def test_ac8_every_illegal_transition_is_a_409(w, ana, state):
    rid = ask(w, ana)["id"]
    later = {"starts_at": "2026-12-28T19:00:00-03:00"}
    {"aguardando_clinica": lambda: None, "aguardando_paciente": lambda: staff(w, rid, "propose", later), "confirmada": lambda: staff(w, rid, "confirm"),
     "recusada": lambda: staff(w, rid, "decline"), "cancelada": lambda: hers(w, "POST", f"/reschedule/{rid}/cancel", {})}[state]()
    assert row(w, rid)["status"] == state
    before = live(w, ana["client"])
    for action in {"confirm", "propose", "decline"} - ALLOWED[state]:
        assert code(staff(w, rid, action, later if action == "propose" else {})) == (409, "ESTADO_INVALIDO"), action
    for action in {"accept", "reply", "cancel"} - ALLOWED[state]:
        assert code(hers(w, "POST", f"/reschedule/{rid}/{action}", {"starts_at": FREE} if action == "reply" else {})) == (409, "ESTADO_INVALIDO"), action
    assert (row(w, rid)["status"], live(w, ana["client"])) == (state, before)


@pytest.mark.parametrize("change", ["status", "time", "delete"])
def test_s8_a_change_the_staff_make_to_the_session_closes_her_request(w, ana, change):
    if not isinstance(w.store, SupabasePortalStore):
        pytest.skip("triggers live in the database")
    rid = ask(w, ana)["id"]
    if change == "status":
        w.clients.update_session(ORG_A, ana["session"], {"status": "cancelada_paciente"})
    elif change == "time":
        w.clients.store.update_session(ORG_A, ana["session"], {"starts_at": "2026-12-23T15:00:00+00:00"})
    else:
        w.clients.store.delete_sessions(ORG_A, [ana["session"]])
    [ev] = w.store.select("portal_events", eq={"org_id": ORG_A, "kind": "remarcacao_cancelada"})
    assert (ev["actor_kind"], ev["ref_id"], ev["client_id"]) == ("sistema", rid, ana["client"])
    if change != "delete":
        assert row(w, rid)["status"] == "cancelada" and code(staff(w, rid, "confirm")) == (409, "ESTADO_INVALIDO")


def test_s8_the_staff_change_the_session_between_our_reading_and_our_writing(w, ana):
    if not isinstance(w.store, SupabasePortalStore):
        pytest.skip("triggers live in the database")
    rid = ask(w, ana)["id"]
    w.svc.store = Racing(w.store, lambda: w.clients.update_session(ORG_A, ana["session"], {"status": "cancelada_paciente"}))
    assert staff(w, rid, "confirm").status_code == 409
    assert (row(w, rid)["status"], live(w, ana["client"])) == ("cancelada", ["cancelada_paciente"])


def test_ac15_what_they_write_is_stored_as_ciphertext_bound_to_its_row(w, ana):
    rid = ask(w, ana, preference_text="depois do trabalho")["id"]
    staff(w, rid, "propose", {"starts_at": "2026-12-28T19:00:00-03:00", "reply_text": "que tal segunda"})
    saved = row(w, rid)
    assert saved["preference_text"].startswith("enc:v1:") and saved["reply_text"].startswith("enc:v1:")
    everything = json.dumps([w.store.select(t, eq={"org_id": ORG_A}) for t in ("reschedule_requests", "portal_events", "portal_notices")])
    assert "trabalho" not in everything and "segunda" not in everything
    for other_row, other_column in (("another", "preference_text"), (rid, "reply_text")):
        with pytest.raises(AberturaFalhou):
            w.res.sealer.open(ORG_A, "reschedule_requests", other_row, other_column, saved["preference_text"])


def test_the_staff_list_names_the_client_and_is_the_orgs_own(w, ana):
    ask(w, ana)
    url = "/api/portal-admin/reschedule"
    [got] = w.staff.get(url, headers=w.h("staff")).json()["data"]
    assert (got["client_id"], got["client_name"]) == (ana["client"], "Ana")
    assert w.staff.get(url, headers=w.h("admin-b")).json()["data"] == []
    assert w.staff.get(url).status_code == 401
    assert staff(w, got["id"], "confirm", who="staff").status_code == 403
    assert staff(w, got["id"], "confirm", who="admin-b").status_code == 404
    staff(w, got["id"], "decline", {"reply_text": "não consigo"})
    assert w.staff.get(url, headers=w.h("staff")).json()["data"] == []
    assert len(w.staff.get(url + "?status=all", headers=w.h("staff")).json()["data"]) == 1
