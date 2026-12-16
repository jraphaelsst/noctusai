"""The leads table / reports BFF: strict 401 before anything, ONE SW call per browser request, the closed (method, path) list, SW errors verbatim,
SW's own 401 never a 401 for the browser, and the one route whose answer is a FILE keeping its bytes, type and name."""
from __future__ import annotations

import ast
import json
import pathlib

import httpx
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from app.processos.assertion import AssertionSigner
from app.processos.client import SW_LEADS_BASE_PATH, FakeSwClient, HttpSwClient, SwCall, SwResponse, get_sw_client, target_of

ID = "0b8f1c2e-5a7d-4c3e-9f10-aaaaaaaaaaaa"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
ROTAS = [
    ("get", "/api/leads/"),
    ("post", "/api/leads/"),
    ("patch", f"/api/leads/{ID}"),
    ("get", "/api/leads/opcoes"),
    ("get", "/api/leads/relatorios"),
    ("post", "/api/leads/relatorios"),
    ("get", "/api/leads/relatorios/configuracao"),
    ("put", "/api/leads/relatorios/configuracao"),
    ("get", f"/api/leads/relatorios/{ID}"),
    ("get", f"/api/leads/relatorios/{ID}/exportar"),
    *[(m, f"/api/leads/{d}{r}") for d in ("canais", "atendentes") for m, r in (
        ("get", ""), ("post", ""), ("patch", f"/{ID}"), ("post", "/apelidos"), ("delete", f"/apelidos/{ID}"))],
]


@pytest.fixture
def fake_sw(client):
    from app.main import app

    fake = FakeSwClient()
    app.dependency_overrides[get_sw_client] = lambda: fake
    yield fake
    app.dependency_overrides.pop(get_sw_client, None)


def _corpo(metodo: str) -> dict:
    return {"json": {"nome": "x"}} if metodo in ("post", "put", "patch") else {}


@pytest.mark.parametrize("metodo,rota", ROTAS)
def test_unauthenticated_is_strictly_401(client, fake_sw, metodo, rota):
    resp = getattr(client.raw(), metodo)(rota, **_corpo(metodo))
    assert resp.status_code == 401
    assert fake_sw.calls == []


@pytest.mark.parametrize("metodo,rota", ROTAS)
def test_every_route_costs_exactly_one_sw_call(client, fake_sw, metodo, rota):
    assert getattr(client, metodo)(rota, **_corpo(metodo)).status_code == 200
    (call,) = fake_sw.calls
    assert call.base == SW_LEADS_BASE_PATH and call.method == metodo.upper()
    assert call.user_id and call.org_id and call.user_jwt is None


def test_the_table_keeps_its_repeated_filters_and_targets_the_collection_without_a_slash(client, fake_sw):
    """SW registers the collection as `/api/assistant/leads`: with a trailing slash it answers a redirect the signature does not cover."""
    client.get("/api/leads/?visao=mes&origem_id=a&origem_id=b")
    assert target_of(fake_sw.calls[0]) == "/api/assistant/leads?visao=mes&origem_id=a&origem_id=b"


def test_sw_errors_pass_through_verbatim(client, fake_sw):
    erro = {"detail": "Imóvel ZZ999 não está cadastrado.", "code": "imovel_nao_encontrado", "campo": "codigo_imovel"}
    fake_sw.responses[("PATCH", ID)] = SwResponse(422, erro)
    resp = client.patch(f"/api/leads/{ID}", json={"codigo_imovel": "ZZ999"})
    assert resp.status_code == 422 and resp.json() == erro
    fake_sw.responses[("GET", "relatorios/configuracao")] = SwResponse(403, {"detail": "Você não tem permissão para esta ação.", "code": "papel_insuficiente"})
    assert client.get("/api/leads/relatorios/configuracao").status_code == 403


def test_sw_401_is_a_503_never_a_401(client, fake_sw):
    fake_sw.responses[("GET", "opcoes")] = SwResponse(401, {"detail": "Credencial inválida.", "code": "token_invalido"})
    resp = client.get("/api/leads/opcoes")
    assert resp.status_code == 503 and resp.json()["code"] == "bff_credencial_invalida"


@pytest.mark.parametrize("metodo,rota", [
    ("get", "/api/leads/importar"), ("get", "/api/leads/not-a-uuid"), ("get", f"/api/leads/{ID}"), ("delete", f"/api/leads/{ID}"),
    ("get", "/api/leads/relatorios/reconciliacao"), ("delete", f"/api/leads/relatorios/{ID}"), ("patch", f"/api/leads/relatorios/{ID}"),
    ("get", f"/api/leads/relatorios/{ID}/exportar/x"), ("delete", f"/api/leads/canais/{ID}"), ("get", "/api/leads/corretores"),
    ("post", "/api/leads/opcoes"), ("get", "/api/leads/canais/apelidos"),
])
def test_a_method_or_path_outside_the_contract_is_404_and_never_reaches_sw(client, fake_sw, metodo, rota):
    assert getattr(client, metodo)(rota, **_corpo(metodo)).status_code == 404
    assert fake_sw.calls == []


def test_a_huge_body_is_refused_before_it_reaches_sw(client, fake_sw):
    assert client.post("/api/leads/", content=b"x" * 200_000).status_code == 413
    assert fake_sw.calls == []


def test_the_export_answers_the_file_with_its_type_and_name(client, fake_sw):
    fake_sw.responses[("GET", f"relatorios/{ID}/exportar")] = SwResponse(
        200, None, {"content-disposition": 'attachment; filename="leads-mensal.xlsx"'}, content=b"PK\x03\x04\xff", media_type=XLSX)
    resp = client.get(f"/api/leads/relatorios/{ID}/exportar?formato=xlsx")
    assert resp.status_code == 200 and resp.content == b"PK\x03\x04\xff"
    assert resp.headers["content-type"] == XLSX and resp.headers["content-disposition"] == 'attachment; filename="leads-mensal.xlsx"'
    assert fake_sw.calls[0].arquivo is True and fake_sw.calls[0].query == "formato=xlsx"


def test_a_refused_export_is_still_the_json_error(client, fake_sw):
    fake_sw.responses[("GET", f"relatorios/{ID}/exportar")] = SwResponse(404, {"detail": "Relatório não encontrado.", "code": "nao_encontrado"})
    resp = client.get(f"/api/leads/relatorios/{ID}/exportar")
    assert resp.status_code == 404 and resp.json()["code"] == "nao_encontrado"


def test_the_router_declares_the_org_tier():
    fonte = (pathlib.Path(__file__).resolve().parents[2] / "app" / "routers" / "leads_router.py").read_text()
    chamadas = [n for n in ast.walk(ast.parse(fonte)) if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "make_router"]
    assert len(chamadas) == 1 and {k.arg: getattr(k.value, "value", None) for k in chamadas[0].keywords}["tier"] == "org"


def _http(handler) -> HttpSwClient:
    pem = Ed25519PrivateKey.generate().private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()
    return HttpSwClient(base_url="https://sw.test", token="noc_secret", signer=AssertionSigner(pem, "kid-1"), transport=httpx.MockTransport(handler))


@pytest.mark.asyncio
async def test_http_client_hands_over_the_bytes_of_a_file_call_only():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"%PDF-1", headers={"content-type": "application/pdf", "content-disposition": "attachment; filename=\"a.pdf\"", "x-secret": "1"})

    call = SwCall(user_id="u", org_id="o", method="GET", path=f"relatorios/{ID}/exportar", base=SW_LEADS_BASE_PATH, arquivo=True)
    r = await _http(handler).call(call)
    assert (r.content, r.media_type, r.body) == (b"%PDF-1", "application/pdf", None)
    assert r.headers == {"content-disposition": 'attachment; filename="a.pdf"'}
    comum = await _http(handler).call(SwCall(user_id="u", org_id="o", method="GET", path="opcoes", base=SW_LEADS_BASE_PATH))
    assert comum.content is None and comum.headers == {}


@pytest.mark.asyncio
async def test_http_client_reads_the_json_of_a_refused_file_call():
    erro = {"detail": "Relatório não encontrado.", "code": "nao_encontrado"}
    r = await _http(lambda _: httpx.Response(404, content=json.dumps(erro).encode(), headers={"content-type": "application/json"})).call(
        SwCall(user_id="u", org_id="o", method="GET", path=f"relatorios/{ID}/exportar", base=SW_LEADS_BASE_PATH, arquivo=True))
    assert (r.status, r.body, r.content) == (404, erro, None)
