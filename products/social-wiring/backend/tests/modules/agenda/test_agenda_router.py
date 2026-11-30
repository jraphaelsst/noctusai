"""/api/agenda over HTTP: strict 401 on every route (enumerated), 403 on admin/ownership, 409, 422, the OAuth hand-off.

The behaviour tests override the module's OWN DI seams (service, admin check, credential store, Google factory)
and the session dependency with a fixed principal; the 401 boundary test overrides nothing, so the real guard
decides. → KB § PATTERNS/compliance/auth-boundary-false-green.md
"""
from __future__ import annotations

import uuid
from types import SimpleNamespace
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi.testclient import TestClient
from noctusai_lib.integrations.google_calendar import FakeCalendarSyncClient
from noctusai_lib.security.token_store.fake import FakeCredentialStore

from app.dependencies import get_current_user_org
from app.modules.agenda import deps
from app.modules.agenda.lembretes import FakeNotificationScheduler
from app.modules.agenda.repo import MemoriaAgendaRepo
from app.modules.agenda.service import AgendaService
from tests.modules.agenda.dados import JOAO, MARIA, ORG

_ID = "99999999-9999-4999-8999-999999999999"


def test_every_agenda_route_requires_auth(anon_client):
    from app.modules.agenda import register

    paths = {(m.lower(), r.path) for router in register().routers for r in router.routes
             for m in getattr(r, "methods", set()) if m.lower() in {"get", "post", "patch", "delete", "put"}}
    assert len(paths) >= 30, "agenda router not wired"
    for method, path in sorted(paths):
        concreto = path
        for p in ("{calendario_id}", "{compromisso_id}", "{lista_id}", "{tarefa_id}", "{conexao_id}", "{vinculo_id}"):
            concreto = concreto.replace(p, _ID)
        resp = anon_client.request(method.upper(), concreto, json={} if method in ("post", "patch") else None)
        assert resp.status_code == 401, (method, concreto, resp.status_code)


class _Ctx:
    def __init__(self, app):
        self.app = app
        self.repo = MemoriaAgendaRepo()
        self.sched = FakeNotificationScheduler()
        self.svc = AgendaService(self.repo, self.sched)
        self.store = FakeCredentialStore()
        self.google = FakeCalendarSyncClient(calendars=[{"id": "primary", "summary": "João", "primary": True, "accessRole": "owner"}])
        self.user = JOAO
        self.admin = False
        app.dependency_overrides[get_current_user_org] = lambda: (SimpleNamespace(id=self.user), "tok", ORG)
        app.dependency_overrides[deps.get_agenda_service] = lambda: self.svc
        app.dependency_overrides[deps.get_admin_check] = lambda: (lambda auth, req: self.admin)
        app.dependency_overrides[deps.get_credential_store] = lambda: self.store
        app.dependency_overrides[deps.get_sync_client_factory] = lambda: (lambda conexao: self.google)


@pytest.fixture
def ctx():
    from app.main import app

    c = _Ctx(app)
    c.http = TestClient(app)
    yield c
    app.dependency_overrides.clear()


def _cal(ctx, dono="usuario"):
    itens = ctx.http.get("/api/agenda/calendarios").json()["itens"]
    return next(c for c in itens if c["dono_tipo"] == dono and c["padrao"])


def test_event_crud_range_move_and_task_link(ctx):
    cal = _cal(ctx)
    r = ctx.http.post("/api/agenda/compromissos", json={"calendario_id": cal["id"], "titulo": "Visita", "inicio": "2026-12-03T13:00:00Z",
                                                         "fim": "2026-12-03T14:00:00Z", "lembretes": [{"metodo": "email", "minutos": 30}]})
    assert r.status_code == 201, r.text
    c = r.json()
    assert c["tarefa_id"] and c["versao"] == 1
    janela = ctx.http.get("/api/agenda/compromissos", params={"inicio": "2026-12-01T00:00:00Z", "fim": "2026-12-08T00:00:00Z"}).json()
    assert [i["id"] for i in janela["itens"]] == [c["id"]] and janela["itens"][0]["cor_efetiva"] == cal["cor"]
    r = ctx.http.post(f"/api/agenda/compromissos/{c['id']}/mover", json={"inicio": "2026-12-04T13:00:00Z"})
    assert r.status_code == 200 and (r.json()["inicio"], r.json()["fim"]) == ("2026-12-04T13:00:00+00:00", "2026-12-04T14:00:00+00:00")
    assert ctx.http.get(f"/api/agenda/tarefas/{c['tarefa_id']}").json()["data"] == "2026-12-04"
    assert ctx.http.patch(f"/api/agenda/compromissos/{c['id']}", json={"titulo": "X", "versao": 1}).status_code == 409
    assert ctx.http.delete(f"/api/agenda/compromissos/{c['id']}").status_code == 204
    assert ctx.http.get(f"/api/agenda/compromissos/{c['id']}").status_code == 404


def test_unknown_field_is_422(ctx):
    cal = _cal(ctx)
    r = ctx.http.post("/api/agenda/compromissos", json={"calendario_id": cal["id"], "titulo": "x", "inicio": "2026-12-03T13:00:00Z",
                                                         "fim": "2026-12-03T14:00:00Z", "titlo": "typo"})
    assert r.status_code == 422


def test_window_bounds_are_validated(ctx):
    r = ctx.http.get("/api/agenda/compromissos", params={"inicio": "2026-12-01T00:00:00Z", "fim": "2027-06-01T00:00:00Z"})
    assert r.status_code == 422


def test_tasks_flow(ctx):
    lista = next(x for x in ctx.http.get("/api/agenda/listas").json()["itens"] if x["dono_tipo"] == "usuario")
    a = ctx.http.post("/api/agenda/tarefas", json={"lista_id": lista["id"], "titulo": "A", "data": "2026-12-03", "hora": "09:00"}).json()
    b = ctx.http.post("/api/agenda/tarefas", json={"lista_id": lista["id"], "titulo": "B"}).json()
    assert a["compromisso_id"] and b["compromisso_id"] is None
    assert ctx.http.post(f"/api/agenda/tarefas/{b['id']}/reordenar", json={"depois_de": None}).status_code == 200
    assert [t["titulo"] for t in ctx.http.get(f"/api/agenda/listas/{lista['id']}/tarefas").json()["itens"]] == ["B", "A"]
    assert ctx.http.post(f"/api/agenda/tarefas/{a['id']}/concluir", json={"concluida": True}).json()["concluida_em"]
    dias = ctx.http.get("/api/agenda/tarefas/por-dia", params={"de": "2026-12-01", "ate": "2026-12-07"}).json()
    assert dias["dias"][0]["data"] == "2026-12-03" and [t["titulo"] for t in dias["sem_data"]] == ["B"]


def test_org_calendar_changes_need_admin(ctx):
    org_cal = _cal(ctx, "org")
    assert ctx.http.patch(f"/api/agenda/calendarios/{org_cal['id']}", json={"nome": "Nova"}).status_code == 403
    assert ctx.http.post("/api/agenda/calendarios", json={"nome": "Equipe 2", "escopo": "org"}).status_code == 403
    assert ctx.http.post("/api/agenda/listas", json={"nome": "Equipe", "escopo": "org"}).status_code == 403
    ctx.admin = True
    assert ctx.http.patch(f"/api/agenda/calendarios/{org_cal['id']}", json={"nome": "Nova"}).status_code == 200


def test_personal_items_of_another_user_are_404(ctx):
    meu = _cal(ctx)
    c = ctx.http.post("/api/agenda/compromissos", json={"calendario_id": meu["id"], "titulo": "privado", "inicio": "2026-12-03T13:00:00Z",
                                                         "fim": "2026-12-03T14:00:00Z"}).json()
    ctx.user = MARIA
    assert ctx.http.get(f"/api/agenda/compromissos/{c['id']}").status_code == 404
    assert ctx.http.delete(f"/api/agenda/compromissos/{c['id']}").status_code == 404


def test_rsvp_by_non_guest_is_403(ctx):
    cal = _cal(ctx, "org")
    c = ctx.http.post("/api/agenda/compromissos", json={"calendario_id": cal["id"], "titulo": "r", "inicio": "2026-12-03T13:00:00Z",
                                                         "fim": "2026-12-03T14:00:00Z", "convidados": [{"email": "m@x.com", "user_id": MARIA}]}).json()
    assert ctx.http.post(f"/api/agenda/compromissos/{c['id']}/rsvp", json={"resposta": "aceito"}).status_code == 403
    ctx.user = MARIA
    assert ctx.http.post(f"/api/agenda/compromissos/{c['id']}/rsvp", json={"resposta": "aceito"}).status_code == 200


# ── Google connections ───────────────────────────────────────────────────────
def test_connect_org_needs_admin_and_user_connect_binds_his_own_marca_to_this_browser(ctx, oauth_states, monkeypatch):
    from app.config import settings
    from app.routers.calendar_router import OAUTH_PROVIDER

    monkeypatch.setattr(settings, "google_oauth_client_id", "cid", raising=False)  # self-patch-ok: ambient config, not our logic
    monkeypatch.setattr(settings, "google_oauth_client_secret", "sec", raising=False)  # self-patch-ok: ambient config
    assert ctx.http.post("/api/agenda/google/conectar", json={"escopo": "org"}).status_code == 403
    r = ctx.http.post("/api/agenda/google/conectar", json={"escopo": "usuario"})
    assert r.status_code == 200
    state = parse_qs(urlparse(r.json()["auth_url"]).query)["state"][0]
    nonce = oauth_states.nonce_from(r, OAUTH_PROVIDER)
    # the starting browser redeems it once, with the marca it was issued for (a wrong browser burns it: seed tests)
    rec = oauth_states.store.consume(state, provider=OAUTH_PROVIDER, binding=nonce)
    assert (rec.org_id, rec.context, rec.user_id) == (ORG, f"agenda.usuario.{JOAO}", JOAO)
    assert oauth_states.store.consume(state, provider=OAUTH_PROVIDER, binding=nonce) is None


def test_callback_handoff_stores_per_user_credential_and_connection(ctx):
    from app.modules.agenda.router import concluir_conexao_google

    resp = concluir_conexao_google(ORG, f"agenda.usuario.{JOAO}", {"access_token": "a", "refresh_token": "r"}, ["s"], "joao@x.com",
                                   ctx.store, svc=ctx.svc)
    assert ctx.store.get(ORG, f"google_calendar:usuario:{JOAO}") is not None
    (c,) = ctx.repo.listar("agenda_google_conexoes", ORG)
    assert (c["escopo"], c["user_id"], c["google_email"], c["status"]) == ("usuario", JOAO, "joao@x.com", "ativa")
    assert ctx.repo.eventos("google_conectado")
    if isinstance(resp, dict):
        assert resp["ok"] is True
    else:
        assert resp.status_code == 302 and resp.headers["location"].endswith("/agenda?google=conectado")


def _conexao(ctx, escopo="usuario"):
    from app.modules.agenda.conexoes import Conexoes

    Conexoes(ctx.svc, ctx.store).concluir_conexao(ORG, f"agenda.{escopo}.{JOAO if escopo == 'usuario' else ''}",
                                                  {"access_token": "a", "refresh_token": "r"}, [], "x@x.com")
    return ctx.repo.listar("agenda_google_conexoes", ORG, {"escopo": escopo})[0]


def test_mirror_lifecycle_and_initial_push(ctx):
    con = _conexao(ctx)
    cal = _cal(ctx)
    ctx.http.post("/api/agenda/compromissos", json={"calendario_id": cal["id"], "titulo": "Já existia", "inicio": "2026-12-03T13:00:00Z",
                                                     "fim": "2026-12-03T14:00:00Z"})
    assert ctx.http.get(f"/api/agenda/google/conexoes/{con['id']}/calendarios").json()["itens"][0]["id"] == "primary"
    r = ctx.http.post("/api/agenda/google/vinculos", json={"conexao_id": con["id"], "calendario_id": cal["id"], "google_calendar_id": "primary"})
    assert r.status_code == 201, r.text
    v = r.json()
    (p,) = ctx.repo.listar("agenda_sync_pendencias", ORG)
    assert p["enviar_convites"] == "none", "the initial copy never re-invites guests"
    out = ctx.http.post(f"/api/agenda/google/vinculos/{v['id']}/sincronizar").json()
    assert out["envio"]["enviadas"] == 1
    assert [e["summary"] for e in ctx.google.list_changes("primary").items] == ["Já existia"]
    lst = ctx.http.get("/api/agenda/google/conexoes").json()["itens"]
    assert lst[0]["vinculos"][0]["id"] == v["id"] and lst[0]["pode_gerenciar"] is True
    assert ctx.http.delete(f"/api/agenda/google/vinculos/{v['id']}").status_code == 204
    assert ctx.http.delete(f"/api/agenda/google/conexoes/{con['id']}").status_code == 204
    assert ctx.store.get(ORG, f"google_calendar:usuario:{JOAO}") is None


def test_another_users_connection_is_invisible_and_org_connection_needs_admin(ctx):
    mine = _conexao(ctx)
    org = _conexao(ctx, "org")
    ctx.user = MARIA
    ids = {c["id"] for c in ctx.http.get("/api/agenda/google/conexoes").json()["itens"]}
    assert mine["id"] not in ids and org["id"] in ids
    assert ctx.http.delete(f"/api/agenda/google/conexoes/{mine['id']}").status_code == 404
    assert ctx.http.delete(f"/api/agenda/google/conexoes/{org['id']}").status_code == 403


def test_adopt_existing_org_credential(ctx):
    ctx.store.put(ORG, "google_calendar", {"access_token": "a", "refresh_token": "r", "account_email": "contato@x.com"})
    assert ctx.http.post("/api/agenda/google/conexoes/adotar-org").status_code == 403
    ctx.admin = True
    r = ctx.http.post("/api/agenda/google/conexoes/adotar-org")
    assert r.status_code == 201 and r.json()["google_email"] == "contato@x.com" and r.json()["credencial_chave"] == "google_calendar"
