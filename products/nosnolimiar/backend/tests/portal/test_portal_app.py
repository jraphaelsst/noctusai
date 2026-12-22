"""The patients' app as an app: exactly its own routes, strict 401s, hardened headers -- and nothing of it on the staff's."""
from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import pytest
from fastapi import APIRouter
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from noctusai_lib.domain.client_portal import assert_exact_routes
from noctusai_lib.testing.organs import assert_organ_migration_current

from noctusai_seed.rate_limit import create_product_limiter

from app.config import settings
from app.portal_main import PORTAL_ROUTES, build_portal_app

from .conftest import ORG_A

#: AC2 -- contract §5 + §11, spelled out here on purpose: the test must not derive it from the code it checks.
CONTRACT_ROUTES = {
    ("POST", "/api/portal/invites/inspect"), ("POST", "/api/portal/invites/claim"), ("POST", "/api/portal/logout"),
    ("GET", "/api/portal/me"), ("GET", "/api/portal/consent"), ("POST", "/api/portal/consent"),
    ("PATCH", "/api/portal/me"), ("PUT", "/api/portal/me/photo"), ("DELETE", "/api/portal/me/photo"), ("POST", "/api/portal/me/closure-request"),
    ("GET", "/api/portal/sessions"), ("GET", "/api/portal/reschedule/slots"), ("GET", "/api/portal/reschedule"), ("POST", "/api/portal/reschedule"),
    ("POST", "/api/portal/reschedule/{request_id}/accept"), ("POST", "/api/portal/reschedule/{request_id}/reply"),
    ("POST", "/api/portal/reschedule/{request_id}/cancel"),
    ("GET", "/api/portal/diary"), ("POST", "/api/portal/diary"), ("GET", "/api/portal/diary/{entry_id}"),
    ("PATCH", "/api/portal/diary/{entry_id}"), ("DELETE", "/api/portal/diary/{entry_id}"),
    ("POST", "/api/portal/diary/{entry_id}/conclude"), ("DELETE", "/api/portal/diary/{entry_id}/pending"),
    ("GET", "/api/portal/finance"),
}
HEALTH = {("GET", "/api/health"), ("GET", "/_health"), ("GET", "/_ready"), ("GET", "/_version")}
PUBLIC = {("POST", "/api/portal/invites/inspect")}
BEFORE_CONSENT = {("GET", "/api/portal/me"), ("GET", "/api/portal/consent"), ("POST", "/api/portal/consent"),
                  ("POST", "/api/portal/invites/claim"), ("POST", "/api/portal/logout")}
ANY_ID = "00000000-0000-4000-8000-000000000000"


def _table(app) -> set:
    return {(m, r.path) for r in app.routes if isinstance(r, APIRoute) for m in r.methods}


def _concrete(path: str) -> str:
    return path.replace("{entry_id}", ANY_ID).replace("{request_id}", ANY_ID)


def test_ac2_the_portal_exposes_exactly_the_contract_routes(p):
    assert _table(p.http.app) == CONTRACT_ROUTES | HEALTH


def test_ac2_the_boot_fails_when_the_table_differs(p):
    extra = APIRouter()
    extra.add_api_route("/api/clients", lambda: None, methods=["GET"])
    p.http.app.include_router(extra)
    with pytest.raises(RuntimeError, match="/api/clients"):
        assert_exact_routes(p.http.app, PORTAL_ROUTES)
    with pytest.raises(RuntimeError, match="missing"):
        assert_exact_routes(build_portal_app(p.wiring, rate_limiter=create_product_limiter(settings)), (*PORTAL_ROUTES, ("GET", "/api/portal/nova")))


@pytest.mark.parametrize("path", ["/api/clients", "/api/team", "/api/me/access", "/api/finance/entries", "/api/leads", "/api/portal-admin/clinicians"])
def test_ac2_staff_paths_do_not_exist_on_the_patients_host(p, path):
    p.patient("ana")
    assert p.http.get(path, headers=p.h("ana")).status_code == 404


def test_ac3_every_non_public_route_is_strictly_401_without_a_login(p):
    for method, path in sorted(CONTRACT_ROUTES - PUBLIC):
        resp = p.http.request(method, _concrete(path), json={} if method != "GET" else None)
        assert resp.status_code == 401, (method, path)


def test_ac5_nothing_else_answers_before_the_consent(p):
    p.patient("ana", consent=False)
    for method, path in sorted(CONTRACT_ROUTES - PUBLIC - BEFORE_CONSENT):
        resp = p.http.request(method, _concrete(path), json={} if method != "GET" else None, headers=p.h("ana"))
        assert (resp.status_code, resp.json()["error"]["code"]) == (403, "TERMO_PENDENTE"), (method, path)


def test_s9_headers_of_the_patients_host(p):
    for path in ("/api/portal/me", "/api/health"):
        headers = p.http.get(path).headers
        csp = headers["content-security-policy"]
        assert "script-src 'self'" in csp and "unsafe-eval" not in csp and "script-src 'self' 'unsafe-inline'" not in csp
        assert headers["referrer-policy"] == "no-referrer" and "content-security-policy-report-only" not in headers
    assert p.http.get("/api/portal/me").headers["cache-control"] == "no-store"


def test_names(p):
    p.patient("ana")
    assert p.http.app.title == "Entre Sessões"
    assert p.call("ana", "GET", "/me").json()["data"]["clinic_name"] == "Nós no Limiar"
    from app.main import app as staff

    assert "Nós no Limiar" in staff.title and "Entre Sessões" not in staff.title


def test_ac2_the_staff_app_has_no_patient_route_and_gates_its_portal_admin(client):
    from app.main import app as staff

    table = _table(staff)
    assert not [r for r in table if r[1].startswith("/api/portal/")]
    admin = sorted(r for r in table if r[1].startswith("/api/portal-admin"))
    assert admin
    for method, path in admin:
        for name in ("client_id", "user_id", "slot_id", "request_id"):
            path = path.replace("{" + name + "}", ANY_ID)
        assert client.raw().request(method, path, json={} if method != "GET" else None).status_code == 401, (method, path)


def test_the_migration_is_the_generators_output():
    for organ in ("client_portal", "field_crypto"):
        assert_organ_migration_current(Path(__file__).resolve().parents[2], organ, schema="nosnolimiar")


def test_a_text_she_writes_goes_through_the_registered_columns(p):
    """The engine refuses a column the registry does not list: this fails when a new text column is not declared."""
    cid = p.patient("ana")
    s = p.clients.create_session(ORG_A, cid, {"starts_at": p.clock() + timedelta(days=3), "duration_min": 50})
    r = p.call("ana", "POST", "/reschedule", {"session_id": str(s["id"]), "preference_text": "à noite"})
    assert r.status_code == 201 and r.json()["data"]["preference_text"] == "à noite"


def test_s14_only_claim_and_logout_are_guarded_by_the_login_alone(p):
    """`portal_identity` says who signed in, not whose data she may see: every other route needs the account."""
    def guards(dependant) -> set:
        return {dependant.call, *(g for d in dependant.dependencies for g in guards(d))}

    gates, alone = p.wiring.gates, set()
    for route in p.http.app.routes:
        if isinstance(route, APIRoute) and route.path.startswith("/api/portal/"):
            used = guards(route.dependant)
            if gates.portal_identity in used and not used & {gates.require_portal_link, gates.require_patient_link, gates.require_patient}:
                alone |= {(m, route.path) for m in route.methods}
    assert alone == {("POST", "/api/portal/invites/claim"), ("POST", "/api/portal/logout")}
