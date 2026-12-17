"""/api/leads/{id}/funil — the lead's person, intention and stage (migration 433). Strict 401 lives in test_auth_boundary.py."""
from __future__ import annotations

from uuid import uuid4

from tests.modules.leads.conftest import ORG_A, ORG_B, auth_headers

CLIENTE = str(uuid4())


def _semear(http_client, leads_client, *, org=ORG_A, funil="comprar:chegou", cliente_id=None) -> str:
    lid = str(uuid4())
    http_client.funil_log.semear({"id": lid, "org_id": org, "data_entrada": "2026-12-01", "funil": funil, "cliente_id": cliente_id})
    return lid


def test_get_shows_person_intention_stage_and_history(http_client, leads_client):
    leads_client.table("clientes").insert({"id": CLIENTE, "org_id": ORG_A, "nome": "Pessoa Teste"}).execute()
    lid = _semear(http_client, leads_client, cliente_id=CLIENTE)
    resp = http_client.get(f"/api/leads/{lid}/funil", headers=auth_headers())
    assert resp.status_code == 200, resp.text
    d = resp.json()["data"]
    assert (d["intencao"], d["estagio"], d["terminal"]) == ("comprar", "chegou", False)
    assert d["pessoa"] == {"id": CLIENTE, "nome": "Pessoa Teste"}
    assert [e["valor"] for e in d["estagios"]][:2] == ["chegou", "qualificado"]
    assert d["historico"] == []


def test_advance_stage_records_a_dated_event(http_client, leads_client):
    lid = _semear(http_client, leads_client)
    resp = http_client.post(f"/api/leads/{lid}/funil/estagio", json={"de": "comprar:chegou", "para": "qualificado"}, headers=auth_headers())
    assert resp.status_code == 200, resp.text
    d = resp.json()["data"]
    assert d["estagio"] == "qualificado"
    assert [h["evento"] for h in d["historico"]] == ["imported_initial_state", "lead_qualificado"]
    assert d["historico"][-1]["em"]


def test_stale_screen_gets_409_with_the_current_stage(http_client, leads_client):
    lid = _semear(http_client, leads_client, funil="comprar:visita")
    resp = http_client.post(f"/api/leads/{lid}/funil/estagio", json={"de": "comprar:chegou", "para": "qualificado"}, headers=auth_headers())
    assert resp.status_code == 409, resp.text
    assert "comprar:visita" in resp.text


def test_stage_of_the_other_intention_is_422(http_client, leads_client):
    lid = _semear(http_client, leads_client)
    resp = http_client.post(f"/api/leads/{lid}/funil/estagio", json={"de": "comprar:chegou", "para": "fotos"}, headers=auth_headers())
    assert resp.status_code == 422, resp.text
    assert "estagio_de_outra_intencao" in resp.text


def test_switch_intention_restarts_at_chegou(http_client, leads_client):
    lid = _semear(http_client, leads_client, funil="comprar:qualificado")
    resp = http_client.post(f"/api/leads/{lid}/funil/intencao", json={"de": "comprar:qualificado", "para": "vender"}, headers=auth_headers())
    assert resp.status_code == 200, resp.text
    d = resp.json()["data"]
    assert (d["intencao"], d["estagio"]) == ("vender", "chegou")
    assert d["historico"][-1]["evento"] == "intencao_alterada"
    assert d["historico"][-1]["de_estagio"] == "qualificado"


def test_another_orgs_lead_is_404(http_client, leads_client):
    lid = _semear(http_client, leads_client, org=ORG_B)
    assert http_client.get(f"/api/leads/{lid}/funil", headers=auth_headers()).status_code == 404
    resp = http_client.post(f"/api/leads/{lid}/funil/estagio", json={"de": "comprar:chegou", "para": "qualificado"}, headers=auth_headers())
    assert resp.status_code == 404


def test_delete_lead_erases_its_funil_history_first(http_client, leads_client):
    lid = _semear(http_client, leads_client)
    http_client.post(f"/api/leads/{lid}/funil/estagio", json={"de": "comprar:chegou", "para": "qualificado"}, headers=auth_headers())
    assert http_client.delete(f"/api/leads/{lid}", headers=auth_headers()).status_code == 200
    assert http_client.funil_log.history(ORG_A, lid) == []
    assert http_client.funil_log.erasures and http_client.funil_log.erasures[-1]["reason"] == "lead excluido"
