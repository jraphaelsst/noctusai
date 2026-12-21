"""The writes the outbox handler drives (lead / fotos / cliente / client search) on BOTH adapters: Fake+Real signature parity and
the Real adapter's wire shape over an httpx MockTransport injected through its own `http_client` seam (no live Vista, no
monkeypatch). Shapes marked UNPROVEN in vista.md § 4.8 are asserted as WE send them; the sandbox derivation is still owed."""
from __future__ import annotations

import inspect
import json

import httpx
import pytest

from noctusai_lib.integrations.vista import VistaNotFound
from noctusai_lib.integrations.vista.client import VistaUpstreamError
from noctusai_lib.integrations.vista.fake_adapter import FakeVistaAdapter
from noctusai_lib.integrations.vista.real import VistaRESTAdapter

KEY = "0123456789abcdef0123456789ab644c"
UPD = dict(motivo="cliente pediu", autor="Julia", canal="WhatsApp")


@pytest.mark.parametrize("name", ["enviar_lead", "cadastrar_fotos_imovel", "atualizar_cliente", "buscar_clientes", "get_cliente",
                                  "criar_cliente", "ficha_cliente"])
def test_fake_and_real_share_the_signature(name):
    assert list(inspect.signature(getattr(FakeVistaAdapter, name)).parameters) == \
        list(inspect.signature(getattr(VistaRESTAdapter, name)).parameters)


def _real(answer, seen: list) -> VistaRESTAdapter:
    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return answer(request)

    return VistaRESTAdapter(base_url="https://t-rest.vistahost.com.br", api_key=KEY,
                            http_client=httpx.AsyncClient(transport=httpx.MockTransport(handler)))


def _cadastro(req: httpx.Request) -> dict:
    raw = req.url.params.get("cadastro")
    if raw is None:
        raw = dict(x.split("=", 1) for x in req.content.decode().split("&")).get("cadastro")
        from urllib.parse import unquote_plus
        raw = unquote_plus(raw)
    return json.loads(raw)


@pytest.mark.asyncio
async def test_real_enviar_lead_posts_to_lead_and_reads_the_echoed_code():
    seen: list = []
    a = _real(lambda r: httpx.Response(200, json={"status": 200, "message": "O cadastro foi encontrado.", "Codigo": 501, "Corretor": 3}), seen)
    r = await a.enviar_lead({"nome": "Ana", "email": "ana@x.com", "mensagem": "m", "veiculo": "NoctusAI"})
    assert (r.cliente_codigo, r.existente, r.corretor) == ("501", True, "3")
    [req] = seen
    assert req.method == "POST" and req.url.path == "/lead" and _cadastro(req)["lead"]["email"] == "ana@x.com"
    assert KEY not in str(r)


@pytest.mark.asyncio
async def test_real_enviar_lead_soft_error_raises():
    a = _real(lambda r: httpx.Response(200, json={"status": 400, "message": "Informe o nome"}), [])
    with pytest.raises(VistaUpstreamError):
        await a.enviar_lead({"nome": "Ana", "email": "ana@x.com", "mensagem": "m", "veiculo": "NoctusAI"})


@pytest.mark.asyncio
async def test_real_atualizar_cliente_reads_then_puts_fields_with_a_dated_observacoes_note():
    seen: list = []

    def answer(req: httpx.Request) -> httpx.Response:
        if req.method == "GET":
            return httpx.Response(200, json={"Codigo": "501", "Observacoes": "Cliente VIP\n10/10/26 X informa y. (Z)"})
        return httpx.Response(200, json={"status": 200})

    linha = await _real(answer, seen).atualizar_cliente("501", {"Profissao": "médica"}, **UPD)
    get, put = seen
    assert get.method == "GET" and get.url.path == "/clientes/detalhes" and get.url.params["cliente"] == "501"
    assert put.method == "PUT" and put.url.path == "/clientes/detalhes" and put.url.params["cliente"] == "501"
    fields = _cadastro(put)["fields"]
    assert fields["Profissao"] == "médica" and fields["Observacoes"].split("\n") == ["Cliente VIP", linha, "10/10/26 X informa y. (Z)"]  # header, ours, older dated
    assert "cliente pediu" in linha and "Julia" in linha


@pytest.mark.asyncio
async def test_real_atualizar_cliente_refuses_setting_the_note_directly_and_a_failed_read_writes_nothing():
    seen: list = []
    with pytest.raises(ValueError):
        await _real(lambda r: httpx.Response(200, json={}), seen).atualizar_cliente("501", {"Observacoes": "x"}, **UPD)
    assert seen == []
    with pytest.raises(ValueError):
        await _real(lambda r: httpx.Response(200, json={}), seen).atualizar_cliente("501", {"Profissao": "x"}, motivo="", autor="a")
    seen.clear()
    with pytest.raises(VistaUpstreamError):
        await _real(lambda r: httpx.Response(500, text="boom"), seen).atualizar_cliente("501", {"Profissao": "x"}, **UPD)
    assert seen and {r.method for r in seen} == {"GET"}  # reads may be retried; a failed read never PUTs


@pytest.mark.asyncio
async def test_real_buscar_clientes_filters_on_email_or_the_end_of_the_phone():
    seen: list = []
    a = _real(lambda r: httpx.Response(200, json={"501": {"Codigo": 501, "Nome": "Ana"}, "total": 1, "paginas": 1, "pagina": 1}), seen)
    assert await a.buscar_clientes(email=" ana@x.com ") == [{"Codigo": "501", "Nome": "Ana"}]
    assert json.loads(seen[-1].url.params["pesquisa"])["filter"] == {"EmailResidencial": "ana@x.com"}
    seen.clear()
    assert await a.buscar_clientes(fone="+5551999990001") == [{"Codigo": "501", "Nome": "Ana"}]  # one client found by three fields
    assert [json.loads(r.url.params["pesquisa"])["filter"] for r in seen] == [
        {c: ["like", "%9999.0001"]} for c in ("FonePrincipal", "Celular", "FoneResidencial")]
    with pytest.raises(ValueError):
        await a.buscar_clientes()


@pytest.mark.asyncio
async def test_real_fotos_reads_posts_then_notes_and_surfaces_a_failed_note():
    seen: list = []

    def answer(req: httpx.Request) -> httpx.Response:
        if req.method == "GET":
            return httpx.Response(200, json={"Codigo": "CA2830", "ObsVenda": ""})
        if req.url.path == "/imoveis/fotos":
            return httpx.Response(207, json={"Fotos": {"f1": {"CodigoFoto": "9"}, "f2": ["Erro ao resgatar imagem"]}})
        return httpx.Response(200, json={"status": 200})

    r = await _real(answer, seen).cadastrar_fotos_imovel("CA2830", {"f1": "https://i/1.jpg", "f2": "https://i/2.jpg"}, **UPD)
    assert set(r.ok) == {"f1"} and set(r.falhas) == {"f2"} and r.nota and r.nota_erro is None
    assert [(q.method, q.url.path) for q in seen][:2] == [("GET", "/imoveis/detalhes"), ("POST", "/imoveis/fotos")]
    assert seen[-1].method == "PUT" and "ObsVenda" in _cadastro(seen[-1])["fields"]

    def note_fails(req: httpx.Request) -> httpx.Response:
        if req.method == "PUT":
            return httpx.Response(500, text="boom")
        return answer(req)

    r2 = await _real(note_fails, []).cadastrar_fotos_imovel("CA2830", {"f1": "https://i/1.jpg"}, **UPD)
    assert r2.ok and r2.nota is None and r2.nota_erro.startswith("VistaUpstreamError")


@pytest.mark.asyncio
async def test_fake_models_the_same_writes():
    fake = FakeVistaAdapter(clientes=[{"Codigo": "501", "EmailResidencial": "ana@x.com", "Celular": "(51) 99999-0001"}])
    assert (await fake.enviar_lead({"nome": "Ana", "email": "ANA@x.com", "mensagem": "m", "veiculo": "v"})).existente is True
    novo = await fake.enviar_lead({"nome": "Bia", "fone": "51988887777", "mensagem": "m", "veiculo": "v"})
    assert novo.existente is False and await fake.buscar_clientes(fone="(51) 98888-7777") == [{"Codigo": novo.cliente_codigo, "Nome": "Bia"}]
    with pytest.raises(VistaNotFound):
        await fake.atualizar_cliente("999", {"Profissao": "x"}, **UPD)
    with pytest.raises(VistaNotFound):
        await fake.cadastrar_fotos_imovel("CA9", {"f1": "https://i/1.jpg"}, **UPD)


# -- compare before writing (2026-12-14, social-wiring vista_saida) -----------------------------------------------------


@pytest.mark.asyncio
async def test_real_get_cliente_reads_only_the_asked_fields_keyed_or_flat():
    seen: list = []
    a = _real(lambda r: httpx.Response(200, json={"501": {"Codigo": "501", "Profissao": "médica"}}), seen)
    assert await a.get_cliente("501", fields=["Profissao"]) == {"Codigo": "501", "Profissao": "médica"}
    [req] = seen
    assert req.method == "GET" and req.url.path == "/clientes/detalhes" and req.url.params["cliente"] == "501"
    assert json.loads(req.url.params["pesquisa"])["fields"] == ["Codigo", "Profissao"]


@pytest.mark.asyncio
async def test_an_empty_client_body_is_not_found_never_a_client_with_blank_fields():
    with pytest.raises(VistaNotFound):
        await _real(lambda r: httpx.Response(200, json={}), []).get_cliente("501", fields=["Profissao"])
    with pytest.raises(VistaNotFound):
        await FakeVistaAdapter().get_cliente("501", fields=["Profissao"])


@pytest.mark.asyncio
@pytest.mark.parametrize("corpo", [{}, [], {"Codigo": "501"}])
async def test_real_atualizar_cliente_never_writes_over_a_note_it_could_not_read(corpo):
    """The PUT carries the WHOLE `Observacoes`: an answer without the record, or without that field, would replace the team's log by one line."""
    seen: list = []

    def answer(req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=corpo if req.method == "GET" else {"status": 200})

    with pytest.raises(VistaUpstreamError):
        await _real(answer, seen).atualizar_cliente("501", {"Profissao": "médica"}, **UPD)
    assert {r.method for r in seen} == {"GET"}


NOVO = {"Nome": "Caio", "FonePrincipal": "51 98888.7777", "Interesse": "Venda", "VeiculoCaptacao": "NoctusAI"}
RECUSA = {"status": 400, "message": ["O cadastro que você está tentando inserir já existe.", {"FonePrincipal": "51 98888.7777", "Cliente_codigo": "19155"}]}


@pytest.mark.asyncio
@pytest.mark.parametrize("status, corpo, codigo, existente", [
    (200, {"status": 200, "message": "Ok", "Codigo": "700"}, "700", False), (201, {"status": 201, "message": "CREATED", "Codigo": 700}, "700", False),
    (400, RECUSA, "19155", True), (200, RECUSA, "19155", True),
])
async def test_real_criar_cliente_sends_the_person_in_the_body_and_reads_both_answers(status, corpo, codigo, existente):
    seen: list = []
    r = await _real(lambda _: httpx.Response(status, json=corpo), seen).criar_cliente(NOVO)
    [req] = seen
    assert (r.codigo, r.existente) == (codigo, existente)
    assert req.method == "POST" and req.url.path == "/clientes/detalhes" and _cadastro(req) == {"fields": NOVO}
    assert list(req.url.params) == ["key"] and "Caio" not in str(req.url)


@pytest.mark.asyncio
async def test_real_criar_cliente_any_other_refusal_raises_and_never_logs_the_person(caplog):
    a = _real(lambda _: httpx.Response(400, json={"status": 400, "message": "telefone 51 98888.7777 inválido"}), [])
    with pytest.raises(VistaUpstreamError):
        await a.criar_cliente(NOVO)
    assert "98888" not in caplog.text and "/clientes/detalhes" in caplog.text
    with pytest.raises(VistaUpstreamError):
        await _real(lambda _: httpx.Response(200, json={"status": 200, "message": "Ok"}), []).criar_cliente(NOVO)  # no code = not created


@pytest.mark.asyncio
async def test_real_ficha_cliente_survives_vistas_not_found_for_an_empty_relation():
    """Live 2026-12-21: a relation without rows answers "client not found" while the client is there; `listar` just omits the client."""
    def answer(req: httpx.Request) -> httpx.Response:
        pedido = req.url.params["pesquisa"]
        if req.url.path == "/clientes/listar":
            assert json.loads(pedido)["filter"] == {"Codigo": "501"}
            linha = {"Codigo": "501", "historicos": {"1": {"Data": "2026-12-21", "Hora": "15:16:34", "VeiculodeCaptacao": "PropWebsiteLais"}}}
            return httpx.Response(200, json={"501": linha} if com_historico else {"status": "200", "message": "A pesquisa não retornou resultados."})
        if "CorretorCliente" in pedido or req.url.params["cliente"] == "9":
            return httpx.Response(400, json={"status": 400, "message": "O cliente solicitado não foi encontrado."})
        return httpx.Response(200, json={"Codigo": "501", "Nome": "Ana", "FonePrincipal": "51 99999.0001", "VeiculoCaptacao": "[Senseys] ONE1", "DataCadastro": "2026-12-21"})

    com_historico = False
    ficha = await _real(answer, []).ficha_cliente("501", historico=True)
    assert (ficha.corretores, ficha.historico, ficha.telefones, ficha.veiculo) == ((), (), ("51 99999.0001",), "[Senseys] ONE1")
    com_historico = True
    [entrada] = (await _real(answer, []).ficha_cliente("501", historico=True)).historico
    assert entrada.quando.isoformat() == "2026-12-21T15:16:34" and entrada.veiculo == "PropWebsiteLais" and entrada.imovel is None
    with pytest.raises(VistaNotFound):
        await _real(answer, []).ficha_cliente("9")


@pytest.mark.asyncio
async def test_the_fake_lead_overwrites_the_client_it_matches_loosely_as_vista_does():
    f = FakeVistaAdapter(clientes=[{"Codigo": "1", "Nome": "Outra Pessoa", "FonePrincipal": "21 99999.0001", "VeiculoCaptacao": "Indicação"}])
    r = await f.enviar_lead({"nome": "Ana", "fone": "51 99999.0001", "mensagem": "m", "veiculo": "NoctusAI", "corretor": "16"})
    ficha = await f.ficha_cliente("1")
    assert r.existente and r.cliente_codigo == "1" and ficha.veiculo == "NoctusAI" and ficha.corretores == ("16",)
