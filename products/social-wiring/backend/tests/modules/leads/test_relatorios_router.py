"""The assistant BFF for leads: the table, quick add, reports, config, export. Two layers:

* auth boundary on the REAL app: every route refuses an unauthenticated call with a strict ``== 401`` (never ``in (401, 404)``);
* behaviour on a mini app carrying ONLY this router, with the two-hop door replaced by a fixed ``Caller`` (the door itself is
  covered by the pre_venda suite) and the leads client by the mock.
"""
from __future__ import annotations

from datetime import date
from uuid import UUID

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from noctusai_lib.primitives.exceptions import AppException, app_exception_handler, http_exception_handler
from noctusai_lib.testing import MockSupabaseClient

from app.modules.leads.deps import get_leads_client
from app.modules.leads.relatorios import router as rel
from app.modules.leads.relatorios import servico
from app.modules.leads.relatorios.entrega import EntregaDeps
from app.modules.leads.relatorios.fonte import FonteSupabase
from app.modules.leads.services import dimensions_service
from app.modules.pre_venda.deps import ESCREVER, LER, guarda_hop1
from app.modules.pre_venda.domain import Caller
from app.modules.processos.avisos import DryRunStaffLineSender
from fastapi import HTTPException

ORG = "00000000-0000-4000-8000-0000000000a1"
RUN = "00000000-0000-4000-8000-0000000000c1"

_ROTAS = [
    ("GET", "/api/assistant/leads"),
    ("POST", "/api/assistant/leads"),
    ("GET", "/api/assistant/leads/relatorios"),
    ("POST", "/api/assistant/leads/relatorios"),
    ("GET", "/api/assistant/leads/relatorios/configuracao"),
    ("PUT", "/api/assistant/leads/relatorios/configuracao"),
    ("GET", "/api/assistant/leads/relatorios/reconciliacao?de=2026-01&ate=2026-02"),
    ("GET", f"/api/assistant/leads/relatorios/{RUN}"),
    ("GET", f"/api/assistant/leads/relatorios/{RUN}/exportar"),
    ("GET", "/api/leads/atendentes"),
    ("POST", "/api/leads/atendentes"),
    ("GET", "/api/leads/atendentes/aliases"),
    ("POST", "/api/leads/atendentes/aliases"),
    ("DELETE", f"/api/leads/atendentes/aliases/{RUN}"),
    ("PATCH", f"/api/leads/atendentes/{RUN}"),
    ("DELETE", f"/api/leads/atendentes/{RUN}"),
]


@pytest.mark.parametrize("metodo,caminho", _ROTAS)
def test_every_new_route_refuses_the_unauthenticated_with_401(http_client, metodo, caminho):
    resp = http_client.request(metodo, caminho, json={} if metodo in ("POST", "PUT", "PATCH") else None)
    assert resp.status_code == 401, (metodo, caminho, resp.status_code)


class _SemDestinatarios:
    def whatsapp(self, org_id):
        return [], False


def _app(papeis=frozenset({"dono"})):
    db = MockSupabaseClient().schema("social_wiring")
    dimensions_service.ensure_default_dimensions(db, UUID(ORG))
    app = FastAPI()
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(AppException, app_exception_handler)
    app.include_router(rel.router)
    caller = Caller(user_id="22222222-2222-4222-8222-222222222222", org_id=ORG, papeis=frozenset(papeis))

    async def _caller():
        return caller

    async def _guard():
        return None

    app.dependency_overrides[LER] = _caller
    app.dependency_overrides[ESCREVER] = _caller
    app.dependency_overrides[guarda_hop1] = _guard
    app.dependency_overrides[get_leads_client] = lambda: db
    app.dependency_overrides[rel.get_entrega] = lambda: EntregaDeps(
        staff_sender=DryRunStaffLineSender(), destinatarios=_SemDestinatarios(), email_sender_factory=lambda: None)
    return TestClient(app), db


class TestConfig:
    def test_owner_reads_and_writes_the_config(self):
        c, _ = _app()
        assert c.get("/api/assistant/leads/relatorios/configuracao").json()["data"]["semanal_ativo"] is False
        r = c.put("/api/assistant/leads/relatorios/configuracao", json={"semanal_ativo": True, "entregar_email": True, "emails": ["dono@example.com"]})
        assert r.status_code == 200 and r.json()["data"]["emails"] == ["dono@example.com"]

    def test_non_owner_is_refused_with_403(self):
        c, _ = _app(papeis={"gerencia"})
        assert c.get("/api/assistant/leads/relatorios/configuracao").status_code == 403
        assert c.put("/api/assistant/leads/relatorios/configuracao", json={"semanal_ativo": True}).status_code == 403
        assert c.get("/api/assistant/leads/relatorios/reconciliacao?de=2026-01&ate=2026-01").status_code == 403

    def test_bad_email_is_a_422_in_the_house_error_shape(self):
        c, _ = _app()
        r = c.put("/api/assistant/leads/relatorios/configuracao", json={"emails": ["nope"]})
        assert r.status_code == 422 and "detail" in r.json()


class TestRelatorios:
    def _gerar(self, c):
        return c.post("/api/assistant/leads/relatorios", json={"de": "2026-11-01", "ate": "2026-11-30", "filtros": {"transacao": "venda"}})

    def test_custom_run_then_list_get_and_export(self):
        c, db = _app()
        db.set_table_data("vw_lead_funil", [])
        db.set_table_data("vw_lead_processo_venda", [])
        r = self._gerar(c)
        assert r.status_code == 201
        run = r.json()["data"]
        assert run["kind"] == "personalizado" and run["filtros"] == {"transacao": "venda"}
        listed = c.get("/api/assistant/leads/relatorios").json()
        assert listed["total"] == 1 and "payload" not in listed["data"][0]
        got = c.get(f"/api/assistant/leads/relatorios/{run['id']}").json()["data"]
        assert got["payload"]["versao"] == 1 and got["eventos"][0]["event_type"] == "relatorio_gerado"
        x = c.get(f"/api/assistant/leads/relatorios/{run['id']}/exportar?formato=xlsx")
        assert x.status_code == 200 and x.content[:2] == b"PK" and "attachment" in x.headers["content-disposition"]

    def test_unknown_run_is_404_and_inverted_period_is_422(self):
        c, db = _app()
        assert c.get(f"/api/assistant/leads/relatorios/{RUN}").status_code == 404
        assert c.post("/api/assistant/leads/relatorios", json={"de": "2026-02-01", "ate": "2026-01-01"}).status_code == 422

    def test_invalid_filter_value_is_422(self):
        c, _ = _app()
        assert c.post("/api/assistant/leads/relatorios", json={"de": "2026-01-01", "ate": "2026-01-31", "filtros": {"temperatura": "fervendo"}}).status_code == 422


class TestTabela:
    def test_table_month_window_and_free_view_needs_both_dates(self):
        c, db = _app()
        db.set_table_data("leads", [])
        r = c.get("/api/assistant/leads?visao=mes&ref=2026-11-15")
        assert r.status_code == 200 and r.json()["periodo"] == {"de": "2026-11-01", "ate": "2026-11-30"}
        w = c.get("/api/assistant/leads?visao=semana&ref=2026-11-15").json()["periodo"]
        assert w == {"de": "2026-11-09", "ate": "2026-11-15"}
        assert c.get("/api/assistant/leads?visao=livre").status_code == 422
