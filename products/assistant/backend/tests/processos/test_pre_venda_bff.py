"""The Atendimentos (pre-venda) BFF: strict 401 before anything, ONE SW call per browser request, the closed path grammar, SW errors passed through
verbatim, SW's own 401 never reaching the browser as a 401, the declared access tier."""
from __future__ import annotations

import ast
import json
import pathlib

import httpx
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from app.processos.assertion import AssertionSigner
from app.processos.client import SW_PRE_VENDA_BASE_PATH, FakeSwClient, HttpSwClient, SwCall, SwResponse, get_sw_client, target_of

CID = "0b8f1c2e-5a7d-4c3e-9f10-aaaaaaaaaaaa"
USER = "1c9a2d3f-6b8e-4d4f-8a21-bbbbbbbbbbbb"
DOC = "9e3c1d2a-7b6f-4a5e-8c11-cccccccccccc"
ROTAS = [
    ("get", "/api/pre-venda/"),
    ("get", "/api/pre-venda/eu"),
    ("get", "/api/pre-venda/configuracao"),
    ("put", "/api/pre-venda/configuracao"),
    ("get", "/api/pre-venda/equipe"),
    ("put", f"/api/pre-venda/equipe/{USER}"),
    ("get", "/api/pre-venda/corretores"),
    ("get", "/api/pre-venda/numeros"),
    ("get", "/api/pre-venda/origens"),
    ("get", "/api/pre-venda/imoveis/ONE0001"),
    ("post", "/api/pre-venda/leads"),
    ("get", f"/api/pre-venda/{CID}"),
    ("post", f"/api/pre-venda/{CID}/comandos/designar"),
    ("get", "/api/pre-venda/documentos/responsabilidades"),
    ("get", f"/api/pre-venda/{CID}/documentos"),
    ("post", f"/api/pre-venda/{CID}/documentos/uploads"),
    ("put", f"/api/pre-venda/{CID}/documentos/{DOC}/conteudo"),
    ("post", f"/api/pre-venda/{CID}/documentos/{DOC}/confirmar"),
    ("post", f"/api/pre-venda/{CID}/documentos/{DOC}/acesso"),
    ("get", f"/api/pre-venda/{CID}/vendedores"),
    ("post", f"/api/pre-venda/{CID}/vendedores"),
    ("post", f"/api/pre-venda/{CID}/vendedores/importar"),
    ("put", f"/api/pre-venda/{CID}/vendedores/{USER}"),
    ("post", f"/api/pre-venda/{CID}/vendedores/{USER}/desvincular"),
]


@pytest.fixture
def fake_sw(client):
    from app.main import app

    fake = FakeSwClient()
    app.dependency_overrides[get_sw_client] = lambda: fake
    yield fake
    app.dependency_overrides.pop(get_sw_client, None)


@pytest.mark.parametrize("metodo,rota", ROTAS)
def test_unauthenticated_is_strictly_401(client, fake_sw, metodo, rota):
    resp = getattr(client.raw(), metodo)(rota, **({"json": {}} if metodo in ("post", "put") else {}))
    assert resp.status_code == 401
    assert fake_sw.calls == []


@pytest.mark.parametrize("metodo,rota", ROTAS)
def test_every_route_costs_exactly_one_sw_call(client, fake_sw, metodo, rota):
    resp = getattr(client, metodo)(rota, **({"json": {"expected_version": 1}, "headers": {"Idempotency-Key": "k"}} if metodo in ("post", "put") else {}))
    assert resp.status_code == 200
    assert len(fake_sw.calls) == 1                                   # no fan-out: the latency of the BFF is one hop
    assert fake_sw.calls[0].base == SW_PRE_VENDA_BASE_PATH


def test_the_list_forwards_path_query_and_user_identity(client, fake_sw):
    fake_sw.responses[("GET", "")] = SwResponse(200, {"itens": [], "contagens": {}, "cursor": None})
    resp = client.get("/api/pre-venda/?aba=todos&limit=30")
    assert resp.status_code == 200 and resp.json()["itens"] == []
    (call,) = fake_sw.calls
    assert (call.method, call.path, call.query) == ("GET", "", "aba=todos&limit=30")
    assert call.user_id and call.org_id and call.user_jwt is None and call.aal == 1
    assert target_of(call) == "/api/assistant/pre-venda/?aba=todos&limit=30"


def test_command_forwards_idempotency_key_and_body(client, fake_sw):
    body = {"expected_version": 3, "corretor_id": USER}
    resp = client.post(f"/api/pre-venda/{CID}/comandos/designar", json=body, headers={"Idempotency-Key": "k-1"})
    assert resp.status_code == 200
    (call,) = fake_sw.calls
    assert call.idempotency_key == "k-1" and json.loads(call.body) == body and call.user_jwt is None


def test_sw_error_is_passed_through_verbatim(client, fake_sw):
    erro = {"detail": "Este atendimento mudou enquanto você editava. Atualize e tente de novo.", "code": "versao_desatualizada", "versao_atual": 7}
    fake_sw.responses[("POST", f"{CID}/comandos/designar")] = SwResponse(409, erro)
    resp = client.post(f"/api/pre-venda/{CID}/comandos/designar", json={"expected_version": 3}, headers={"Idempotency-Key": "k"})
    assert resp.status_code == 409 and resp.json() == erro
    fake_sw.responses[("GET", f"{CID}")] = SwResponse(404, {"detail": "Atendimento não encontrado.", "code": "nao_encontrado"})
    assert client.get(f"/api/pre-venda/{CID}").status_code == 404


def test_idempotent_replay_header_survives(client, fake_sw):
    fake_sw.responses[("POST", f"{CID}/comandos/anotar")] = SwResponse(200, {"data": {}}, {"idempotent-replayed": "true"})
    resp = client.post(f"/api/pre-venda/{CID}/comandos/anotar", json={"texto": "x", "expected_version": 1}, headers={"Idempotency-Key": "k"})
    assert resp.headers["idempotent-replayed"] == "true"


def test_sw_401_is_a_503_never_a_401(client, fake_sw):
    fake_sw.responses[("GET", "numeros")] = SwResponse(401, {"detail": "Credencial inválida.", "code": "token_invalido"})
    resp = client.get("/api/pre-venda/numeros")
    assert resp.status_code == 503 and resp.json()["code"] == "bff_credencial_invalida"


@pytest.mark.parametrize("rota", [
    "/api/pre-venda/conversa", f"/api/pre-venda/{CID}/conversa", f"/api/pre-venda/{CID}/segredo", f"/api/pre-venda/{CID}/comandos/Bad-Name",
    "/api/pre-venda/not-a-uuid", f"/api/pre-venda/{CID}/comandos/designar/extra", f"/api/pre-venda/{CID}/documentos/{DOC}/apagar",
    f"/api/pre-venda/{CID}/documentos/not-a-uuid/conteudo", "/api/pre-venda/documentos", "/api/pre-venda/equipe/not-a-uuid", "/api/pre-venda/imoveis/a b", "/api/pre-venda/imoveis/x/y",
])
def test_paths_outside_the_contract_are_404_and_never_reach_sw(client, fake_sw, rota):
    assert client.get(rota).status_code == 404
    assert fake_sw.calls == []


def test_delete_is_not_an_allowed_method(client, fake_sw):
    assert client.delete(f"/api/pre-venda/{CID}").status_code == 405
    assert fake_sw.calls == []


def test_a_huge_body_is_refused_before_it_reaches_sw(client, fake_sw):
    assert client.post(f"/api/pre-venda/{CID}/comandos/anotar", content=b"x" * 200_000).status_code == 413
    assert fake_sw.calls == []


def test_a_lead_document_upload_carries_its_bytes_and_content_type(client, fake_sw):
    dados = b"%PDF" + b"x" * 300_000                                  # bigger than the JSON limit: only the content route takes it
    resp = client.put(f"/api/pre-venda/{CID}/documentos/{DOC}/conteudo", content=dados, headers={"Content-Type": "application/pdf"})
    assert resp.status_code == 200
    (call,) = fake_sw.calls
    assert call.body == dados and call.content_type == "application/pdf" and call.path == f"{CID}/documentos/{DOC}/conteudo"


def test_a_scanned_lead_document_over_the_1mb_platform_cap_goes_through(client, fake_sw):
    # Check-up 2026-12-26: the route had no `_MAX_BODY_PATH_OVERRIDES` entry, so the platform's 1 MB cap refused every
    # ordinary scanned PDF (2-10 MB) with 413 before the router's own 50 MB bound ran. 300 KB above never crossed it.
    dados = b"%PDF" + b"x" * 2_000_000
    resp = client.put(f"/api/pre-venda/{CID}/documentos/{DOC}/conteudo", content=dados, headers={"Content-Type": "application/pdf"})
    assert resp.status_code == 200
    (call,) = fake_sw.calls
    assert call.body == dados


def test_a_file_bigger_than_50_mb_never_reaches_sw(client, fake_sw):
    resp = client.put(f"/api/pre-venda/{CID}/documentos/{DOC}/conteudo", content=b"x", headers={"Content-Type": "application/pdf",
                                                                                               "Content-Length": str(51 * 1024 * 1024)})
    assert resp.status_code == 413 and fake_sw.calls == []


def test_a_json_route_never_forwards_a_content_type(client, fake_sw):
    client.post(f"/api/pre-venda/{CID}/documentos/uploads", json={"categoria": "matricula"}, headers={"Idempotency-Key": "k"})
    assert fake_sw.calls[0].content_type is None


def test_unconfigured_deploy_answers_a_declared_503(client):
    resp = client.get("/api/pre-venda/numeros")
    assert resp.status_code == 503 and resp.json()["code"] == "servico_indisponivel"


def test_the_router_declares_the_org_tier():
    fonte = (pathlib.Path(__file__).resolve().parents[2] / "app" / "routers" / "pre_venda_router.py").read_text()
    chamadas = [n for n in ast.walk(ast.parse(fonte)) if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "make_router"]
    assert len(chamadas) == 1 and {k.arg: getattr(k.value, "value", None) for k in chamadas[0].keywords}["tier"] == "org"


@pytest.mark.asyncio
async def test_http_client_targets_the_pre_venda_module_with_both_hops():
    key = Ed25519PrivateKey.generate()
    pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()
    seen: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["req"] = request
        return httpx.Response(200, json={"data": {}})

    sw = HttpSwClient(base_url="https://sw.test", token="noc_secret", signer=AssertionSigner(pem, "kid-1"), transport=httpx.MockTransport(handler))
    await sw.call(SwCall(user_id="u-1", org_id="o-1", method="GET", path="numeros", base=SW_PRE_VENDA_BASE_PATH))
    req = seen["req"]
    assert str(req.url) == "https://sw.test/api/assistant/pre-venda/numeros"
    assert req.headers["authorization"] == "Bearer noc_secret" and req.headers["x-noctus-user-assertion"]
