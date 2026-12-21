"""The processos BFF: strict 401 before anything, the two-hop auth toward SW, the closed path grammar, SW errors passed
through verbatim, and SW's own 401 never reaching the browser as a 401."""
from __future__ import annotations

import json
from urllib.parse import parse_qs

import httpx
import hashlib

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from app.processos.assertion import AUDIENCE, ISSUER, AssertionSigner, request_digest
from app.processos.client import FakeSwClient, HttpSwClient, SwCall, SwResponse, get_sw_client

PID = "0b8f1c2e-5a7d-4c3e-9f10-aaaaaaaaaaaa"
DOC = "1c9a2d3f-6b8e-4d4f-8a21-bbbbbbbbbbbb"
ROTAS = [
    ("get", "/api/processos/"),
    ("post", "/api/processos/"),
    ("get", f"/api/processos/{PID}"),
    ("get", f"/api/processos/{PID}/status"),
    ("post", f"/api/processos/{PID}/comandos/proposta_aceita"),
    ("put", f"/api/processos/{PID}/financeiro"),
    ("delete", f"/api/processos/{PID}/documentos/{DOC}"),
    ("get", "/api/processos/catalogo"),
    ("get", "/api/processos/metricas?periodo=30d"),
    ("put", f"/api/processos/{PID}/documentos/{DOC}/conteudo"),
    ("get", "/api/processos/financeiro/aliquota"),
    ("get", "/api/processos/configuracao"),
    ("put", "/api/processos/configuracao"),
]


def _keypair() -> tuple[str, Ed25519PrivateKey]:
    key = Ed25519PrivateKey.generate()
    pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    return pem.decode(), key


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


def test_get_forwards_path_query_and_user_identity(client, fake_sw):
    fake_sw.responses[("GET", "")] = SwResponse(200, {"data": [], "total": 0, "meta": {"contadores": {}}})
    resp = client.get("/api/processos/?filtro=comigo&limit=30")
    assert resp.status_code == 200
    assert resp.json()["total"] == 0
    (call,) = fake_sw.calls
    assert (call.method, call.path, call.query) == ("GET", "", "filtro=comigo&limit=30")
    assert call.user_id and call.org_id
    assert call.user_jwt is None  # no step-up on a read


def test_command_forwards_idempotency_key_and_body(client, fake_sw):
    body = {"expected_version": 3, "decisao": "em_avaliacao"}
    resp = client.post(f"/api/processos/{PID}/comandos/proposta_avaliada", json=body, headers={"Idempotency-Key": "k-1"})
    assert resp.status_code == 200
    (call,) = fake_sw.calls
    assert call.idempotency_key == "k-1"
    assert json.loads(call.body) == body
    assert call.user_jwt is None


def test_the_users_jwt_is_forwarded_only_on_the_aal2_step(client, fake_sw):
    client.post(f"/api/processos/{PID}/pasta/exportar", json={"expected_version": 1}, headers={"Idempotency-Key": "k-2"})
    (call,) = fake_sw.calls
    assert call.user_jwt  # SW verifies it (AAL2 within 10 min); the BFF never trusts an asserted aal
    assert call.aal == 2


@pytest.mark.parametrize("rota", [f"/api/processos/{PID}/comandos/minuta_aprovada", f"/api/processos/{PID}/minuta/comandos/minuta_aprovada"])
def test_contract_approval_carries_no_second_factor_and_no_user_jwt(client, fake_sw, rota):
    client.post(rota, json={"expected_version": 1, "versao_n": 2}, headers={"Idempotency-Key": "k-3"})
    (call,) = fake_sw.calls
    assert call.user_jwt is None and call.aal == 1


def test_sw_error_is_passed_through_verbatim(client, fake_sw):
    erro = {"detail": "Este processo mudou enquanto você editava. Atualize e tente de novo.", "code": "versao_desatualizada", "versao_atual": 7}
    fake_sw.responses[("POST", f"{PID}/comandos/proposta_aceita")] = SwResponse(409, erro)
    resp = client.post(f"/api/processos/{PID}/comandos/proposta_aceita", json={"expected_version": 3}, headers={"Idempotency-Key": "k"})
    assert resp.status_code == 409
    assert resp.json() == erro


def test_aal2_refusal_becomes_the_seeds_mfa_required(client, fake_sw):
    rota = f"/api/processos/{PID}/pasta/exportar"
    fake_sw.responses[("POST", f"{PID}/pasta/exportar")] = SwResponse(
        403, {"detail": "Confirme com o código do celular para continuar.", "code": "aal2_obrigatorio", "step_up": True})
    resp = client.post(rota, json={"expected_version": 1, "versao_n": 2}, headers={"Idempotency-Key": "k"})
    assert resp.status_code == 403
    assert resp.json()["code"] == "mfa_required"


def test_idempotent_replay_header_survives(client, fake_sw):
    fake_sw.responses[("GET", "catalogo")] = SwResponse(200, {"data": {}}, {"idempotent-replayed": "true"})
    assert client.get("/api/processos/catalogo").headers["idempotent-replayed"] == "true"


def test_sw_401_is_a_503_never_a_401(client, fake_sw):
    fake_sw.responses[("GET", "catalogo")] = SwResponse(401, {"detail": "Credencial inválida.", "code": "token_invalido"})
    resp = client.get("/api/processos/catalogo")
    assert resp.status_code == 503
    assert resp.json()["code"] == "bff_credencial_invalida"


@pytest.mark.parametrize("rota", [
    "/api/processos/triagem", "/api/processos/triagem/whatsapp", f"/api/processos/{PID}/status/extra",
    f"/api/processos/{PID}/comandos/Bad-Name", "/api/processos/not-a-uuid", f"/api/processos/{PID}/segredo",
])
def test_paths_outside_the_contract_are_404_and_never_reach_sw(client, fake_sw, rota):
    assert client.get(rota).status_code == 404
    assert fake_sw.calls == []


def test_unconfigured_deploy_answers_a_declared_503(client):
    resp = client.get("/api/processos/catalogo")
    assert resp.status_code == 503
    assert resp.json()["code"] == "servico_indisponivel"


@pytest.mark.asyncio
async def test_http_client_sends_both_hops_and_the_assertion_binds_the_request():
    pem, key = _keypair()
    seen: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["req"] = request
        return httpx.Response(200, json={"data": {"ok": True}}, headers={"Idempotent-Replayed": "true", "Set-Cookie": "x=1"})

    sw = HttpSwClient(base_url="https://sw.test", token="noc_secret", signer=AssertionSigner(pem, "kid-1"),
                      transport=httpx.MockTransport(handler))
    body = b'{"expected_version":1}'
    resp = await sw.call(SwCall(user_id="u-1", org_id="o-1", method="POST", path=f"{PID}/comandos/proposta_aceita",
                                query="", body=body, idempotency_key="k-9"))
    assert resp.status == 200 and resp.headers == {"idempotent-replayed": "true"}  # no cookie leaks back
    req = seen["req"]
    assert req.headers["authorization"] == "Bearer noc_secret"
    assert req.headers["idempotency-key"] == "k-9"
    assert "x-noctus-user-jwt" not in req.headers
    assert str(req.url) == f"https://sw.test/api/assistant/processos/{PID}/comandos/proposta_aceita"
    claims = jwt.decode(req.headers["x-noctus-user-assertion"], key.public_key(), algorithms=["EdDSA"], audience=AUDIENCE)
    assert jwt.get_unverified_header(req.headers["x-noctus-user-assertion"])["kid"] == "kid-1"
    assert claims["iss"] == ISSUER and claims["sub"] == "u-1" and claims["org"] == "o-1"
    assert claims["exp"] - claims["iat"] <= 60
    assert claims["req"] == request_digest("POST", f"/api/assistant/processos/{PID}/comandos/proposta_aceita", body)
    assert "role" not in claims  # the BFF never asserts a role


@pytest.mark.asyncio
async def test_two_assertions_never_share_a_jti():
    pem, _ = _keypair()
    s = AssertionSigner(pem, "k")
    a = jwt.decode(s.sign(user_id="u", org_id="o", method="GET", path_with_query="/x", body=b""), options={"verify_signature": False})
    b = jwt.decode(s.sign(user_id="u", org_id="o", method="GET", path_with_query="/x", body=b""), options={"verify_signature": False})
    assert a["jti"] != b["jti"]


@pytest.mark.asyncio
async def test_network_failure_is_a_declared_503():
    from fastapi import HTTPException

    def boom(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down")

    pem, _ = _keypair()
    sw = HttpSwClient(base_url="https://sw.test", token="noc_x", signer=AssertionSigner(pem, "k"), transport=httpx.MockTransport(boom))
    with pytest.raises(HTTPException) as exc:
        await sw.call(SwCall(user_id="u", org_id="o", method="GET", path="catalogo"))
    assert exc.value.status_code == 503 and exc.value.detail["code"] == "servico_indisponivel"


def test_the_file_bytes_stream_through_with_their_content_type_and_a_1mb_json_limit_does_not_apply(client, fake_sw):
    blob = b"%PDF-1.7 " + b"x" * 2_000_000
    resp = client.put(f"/api/processos/{PID}/documentos/{DOC}/conteudo", content=blob, headers={"Content-Type": "application/pdf"})
    assert resp.status_code == 200
    (call,) = fake_sw.calls
    assert (call.method, call.path, call.content_type, call.body) == ("PUT", f"{PID}/documentos/{DOC}/conteudo", "application/pdf", blob)
    assert call.user_jwt is None


def test_a_file_over_50mb_is_refused_before_it_is_read_and_json_stays_capped_at_1mb(client, fake_sw):
    big = client.put(f"/api/processos/{PID}/documentos/{DOC}/conteudo", content=b"x", headers={"Content-Length": str(51 * 1024 * 1024)})
    assert big.status_code == 413
    too_long_json = client.post(f"/api/processos/{PID}/comandos/comentario_adicionado", content=b"x" * 1_100_000)
    assert too_long_json.status_code == 413
    assert fake_sw.calls == []


@pytest.mark.parametrize("metodo,rota", [
    ("get", "/api/processos/financeiro/aliquota"), ("put", "/api/processos/financeiro/aliquota"),
    ("get", f"/api/processos/{PID}/financeiro/historico"),
    ("post", f"/api/processos/{PID}/documentos/uploads"), ("post", f"/api/processos/{PID}/documentos/{DOC}/confirmar"),
    ("post", f"/api/processos/{PID}/documentos/{DOC}/acesso"), ("get", f"/api/processos/{PID}/minuta/comparar?de=1&para=2"),
    ("post", f"/api/processos/{PID}/minuta/comandos/minuta_aprovada"),
])
def test_the_rev6_routes_are_in_the_closed_grammar(client, fake_sw, metodo, rota):
    assert getattr(client, metodo)(rota, **({"json": {}} if metodo in ("post", "put") else {})).status_code == 200
    assert len(fake_sw.calls) == 1


def test_the_collection_digest_keeps_its_trailing_slash():
    """SW hashes the request target exactly as received: `/api/assistant/processos/` (slash) is not `/api/assistant/processos`."""
    from app.processos.client import SwCall, target_of
    assert target_of(SwCall(user_id="u", org_id="o", method="GET", path="", query="filtro=comigo")) == "/api/assistant/processos/?filtro=comigo"
    expected = hashlib.sha256(b"GET\n/api/assistant/processos/?filtro=comigo\n" + hashlib.sha256(b"").hexdigest().encode()).hexdigest()
    assert request_digest("GET", "/api/assistant/processos/?filtro=comigo", b"") == expected


def test_list_forwards_situacao_verbatim(client, fake_sw):
    """rev7 L7: `situacao=abertos|encerrados|todos` reaches SW untouched (open and closed cases together)."""
    fake_sw.responses[("GET", "")] = SwResponse(200, {"data": [], "total": 0, "meta": {"contadores": {}}})
    assert client.get("/api/processos/?situacao=todos&limit=30").status_code == 200
    assert client.get("/api/processos/?situacao=encerrados").status_code == 200
    assert [c.query for c in fake_sw.calls] == ["situacao=todos&limit=30", "situacao=encerrados"]


def test_metricas_and_its_period_pass_through_and_a_403_from_sw_is_verbatim(client, fake_sw):
    """rev8: `GET /api/processos/metricas?periodo=` reaches SW (path + query untouched); SW's 403 for a corretor is passed through as it is."""
    fake_sw.responses[("GET", "metricas")] = SwResponse(200, {"data": {"periodo": {"chave": "30d"}}})
    assert client.get("/api/processos/metricas?periodo=30d").status_code == 200
    assert client.get("/api/processos/metricas").status_code == 200
    assert [(c.method, c.path, c.query) for c in fake_sw.calls] == [("GET", "metricas", "periodo=30d"), ("GET", "metricas", "")]
    fake_sw.calls.clear()
    fake_sw.responses[("GET", "metricas")] = SwResponse(403, {"detail": "Sem permissão.", "code": "papel_insuficiente"})
    r = client.get("/api/processos/metricas?periodo=90d")
    assert r.status_code == 403 and r.json()["code"] == "papel_insuficiente"
    assert client.get("/api/processos/metricas/x").status_code == 404          # the grammar stays closed around it


def test_eu_is_on_the_allow_list_and_the_role_comes_from_sw(client, fake_sw):
    fake_sw.responses[("GET", "eu")] = SwResponse(200, {"data": {"user_id": "u", "nome": "Ana", "papel": "dono", "capacidades": []}})
    resp = client.get("/api/processos/eu")
    assert resp.status_code == 200 and resp.json()["data"]["papel"] == "dono"
    (call,) = fake_sw.calls
    assert call.path == "eu"


def test_org_sem_processos_403_reaches_the_browser_as_is(client, fake_sw):
    erro = {"detail": "Esta organização não usa Processos de venda.", "code": "org_sem_processos"}
    fake_sw.responses[("GET", "eu")] = SwResponse(403, erro)
    resp = client.get("/api/processos/eu")
    assert resp.status_code == 403 and resp.json() == erro


def test_contract_versions_post_is_in_the_grammar(client, fake_sw):
    resp = client.post(f"/api/processos/{PID}/minuta/versoes", json={"documento_id": DOC, "expected_version": 4}, headers={"Idempotency-Key": "k-v"})
    assert resp.status_code == 200
    (call,) = fake_sw.calls
    assert (call.method, call.path) == ("POST", f"{PID}/minuta/versoes") and call.user_jwt is None


@pytest.mark.asyncio
async def test_the_sw_client_reuses_one_pooled_http_client_across_calls():
    """Latency: a new `httpx.AsyncClient` per call meant no keep-alive to SW. One client, many calls."""
    pem, _ = _keypair()
    sw = HttpSwClient(base_url="https://sw.test", token="noc_x", signer=AssertionSigner(pem, "k"),
                      transport=httpx.MockTransport(lambda r: httpx.Response(200, json={"data": {}})))
    await sw.call(SwCall(user_id="u", org_id="o", method="GET", path="catalogo"))
    first = sw._http
    await sw.call(SwCall(user_id="u", org_id="o", method="GET", path="catalogo"))
    assert first is not None and sw._http is first


def test_the_same_credentials_get_the_same_client_object():
    from app.processos.client import _http_client
    pem, _ = _keypair()
    assert _http_client("http://sw", "noc_t", pem, "k1") is _http_client("http://sw", "noc_t", pem, "k1")


def test_configuracao_read_and_owner_save_pass_through_and_sws_refusals_are_verbatim(client, fake_sw):
    """The "Configurações" screen: GET + PUT /configuracao reach SW untouched (SW decides who is the owner); its 403 / 409 arrive as they are."""
    fake_sw.responses[("GET", "configuracao")] = SwResponse(200, {"data": {"versao": "abc", "aprovadores": []}})
    assert client.get("/api/processos/configuracao").json()["data"]["versao"] == "abc"
    corpo = {"versao_base": "abc", "aprovadores": [PID]}
    fake_sw.responses[("PUT", "configuracao")] = SwResponse(409, {"detail": "Mudou.", "code": "versao_desatualizada", "versao_atual": "def"})
    r = client.put("/api/processos/configuracao", json=corpo, headers={"Idempotency-Key": "k-1"})
    assert r.status_code == 409 and r.json()["versao_atual"] == "def"
    put = fake_sw.calls[-1]
    assert (put.method, put.path) == ("PUT", "configuracao") and json.loads(put.body) == corpo
    fake_sw.responses[("PUT", "configuracao")] = SwResponse(403, {"detail": "Sem permissão.", "code": "papel_insuficiente"})
    assert client.put("/api/processos/configuracao", json=corpo).status_code == 403
    assert client.put("/api/processos/configuracao/x", json=corpo).status_code == 404     # the grammar stays closed around it


EXTRACAO_E_MINUTA = [
    ("get", f"/api/processos/{PID}/documentos/{DOC}/extracao"), ("post", f"/api/processos/{PID}/documentos/{DOC}/extracao"),
    ("get", f"/api/processos/{PID}/partes/dados"), ("post", f"/api/processos/{PID}/partes/comprador/dados"),
    ("post", f"/api/processos/{PID}/partes/vendedor/dados"), ("get", f"/api/processos/{PID}/minuta/prontidao"),
    ("post", f"/api/processos/{PID}/minuta/gerar"), ("post", f"/api/processos/{PID}/documentos/marcas"), ("get", f"/api/processos/{PID}/documentos/coleta"),
    ("get", f"/api/processos/{PID}/atendimentos"), ("get", f"/api/processos/{PID}/documentos-do-atendimento"),
    ("get", f"/api/processos/{PID}/partes/leads"), ("get", f"/api/processos/{PID}/partes/leads/busca"),
    ("get", f"/api/processos/{PID}/documentos-dos-leads"), ("post", f"/api/processos/{PID}/documentos-dos-leads/cliente/{DOC}/acesso"),
    ("post", f"/api/processos/{PID}/documentos-dos-leads/certidao/{DOC}/acesso"), ("post", f"/api/processos/{PID}/documentos-dos-leads/imovel/{DOC}/acesso"), ("post", f"/api/processos/{PID}/partes/leads/cadastro"),
    ("get", f"/api/processos/{PID}/partes/leads/certidoes-soltas"), ("post", f"/api/processos/{PID}/partes/leads/certidoes-soltas/{DOC}/vincular"),
    ("get", f"/api/processos/{PID}/partes/envolvidos"), ("get", f"/api/processos/{PID}/partes/empresas/busca"),
    ("post", f"/api/processos/{PID}/partes/empresas/cadastro"),
]


@pytest.mark.parametrize("metodo,rota", EXTRACAO_E_MINUTA)
def test_extraction_party_data_and_generated_minuta_routes_are_in_the_grammar(client, fake_sw, metodo, rota):
    """Document reading, the team's confirmation, 'Gerar minuta' (2026-12-11) and the checklist marks SW already serves."""
    assert getattr(client, metodo)(rota, **({"json": {}} if metodo in ("post", "put") else {})).status_code == 200
    (call,) = fake_sw.calls
    assert call.path == rota.removeprefix("/api/processos/")


@pytest.mark.parametrize("metodo,rota", EXTRACAO_E_MINUTA)
def test_extraction_and_minuta_routes_are_strictly_401_without_a_session(client, fake_sw, metodo, rota):
    resp = getattr(client.raw(), metodo)(rota, **({"json": {}} if metodo in ("post", "put") else {}))
    assert resp.status_code == 401
    assert fake_sw.calls == []


def test_the_search_of_a_partys_lead_reaches_sw_as_typed(client, fake_sw):
    """The team finds the SW person of each party by name, phone, e-mail, CPF or RG (2026-12-16): `q` travels as typed; SW masks the answer."""
    assert client.get(f"/api/processos/{PID}/partes/leads/busca", params={"q": "(11) 98765"}).status_code == 200
    (call,) = fake_sw.calls
    assert call.path == f"{PID}/partes/leads/busca" and parse_qs(call.query) == {"q": ["(11) 98765"]}


def test_the_search_of_an_atendimento_reaches_sw(client, fake_sw):
    """The team picks the sale's atendimento by the client's name (2026-12-14): `q` travels as typed; what it may see is SW's answer."""
    assert client.get(f"/api/processos/{PID}/atendimentos", params={"q": "josé d"}).status_code == 200
    (call,) = fake_sw.calls
    assert call.path == f"{PID}/atendimentos" and parse_qs(call.query) == {"q": ["josé d"]}


@pytest.mark.parametrize("rota", [f"/api/processos/{PID}/partes/terceiro/dados", f"/api/processos/{PID}/atendimentos/x", f"/api/processos/{PID}/documentos/{DOC}/extracao/x",
                                  f"/api/processos/{PID}/documentos-dos-leads/outra/{DOC}/acesso", f"/api/processos/{PID}/partes/leads/x"])
def test_party_and_extraction_grammar_stays_closed(client, fake_sw, rota):
    assert client.post(rota, json={}).status_code == 404 and fake_sw.calls == []
