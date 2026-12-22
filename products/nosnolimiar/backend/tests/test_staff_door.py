"""AC2, from the other side: a patient's login is a valid login of the same auth service. The staff's REAL app must give
it nothing, on every route it serves -- walked from the route table, so a new router is covered the day it is mounted."""
from __future__ import annotations

import re

from fastapi.routing import APIRoute

#: no login needed (the seed's own): health, the landing of a TEAM invitation (its token is the credential), the WhatsApp webhook
PUBLIC = {
    ("GET", "/api/health"), ("GET", "/_health"), ("GET", "/_ready"), ("GET", "/_version"),
    ("GET", "/api/team/accept/validate"), ("POST", "/api/team/accept"), ("POST", "/api/whatsapp/webhook/{token}"),
}
#: about the caller's own login and nothing else: every login has them, in every product, and none shows clinic data
OWN_LOGIN = {
    ("GET", "/api/notificacoes"), ("GET", "/api/notificacoes/contagem"), ("PATCH", "/api/notificacoes/{notificacao_id}/ler"),
    ("POST", "/api/notificacoes/ler-todas"),
    ("GET", "/api/auth/mfa/status"), ("POST", "/api/auth/mfa/enroll"), ("POST", "/api/auth/mfa/verify"), ("DELETE", "/api/auth/mfa/factors/{factor_id}"),
    ("GET", "/api/me/access"), ("GET", "/api/me/org-choices"), ("PUT", "/api/me/org-choice"), ("DELETE", "/api/me/org-choice"),
}


def test_ac2_a_login_that_is_not_staff_is_refused_by_every_route_of_the_staff_app(client):
    from app.main import app

    client.mock_supabase.set_table_data("noctus_users", [])
    table = {(m, r.path) for r in app.routes if isinstance(r, APIRoute) for m in r.methods}
    assert PUBLIC | OWN_LOGIN <= table and len(table) > 100
    answered = {}
    for method, path in sorted(table - PUBLIC - OWN_LOGIN):
        url = re.sub(r"\{[^}]+\}", "00000000-0000-4000-8000-000000000000", path)
        resp = client.raw().request(method, url, json=None if method == "GET" else {}, headers={"Authorization": "Bearer t"})
        if resp.status_code not in (401, 403):  # 401: the machine-token routes; never a 404/422, which would mean it got past the door
            answered[method, path] = resp.status_code
    assert answered == {}
    assert client.get("/api/me/access").json()["has_access"] is False
