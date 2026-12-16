"""The `Video` relation write contract of `/imoveis/videos` (2026-12-16) -- what Vista really does, and the write proving itself.

Sources (vista.md § Video relation): Vista's own swagger (`sandbox-rest.vistahost.com.br/doc/`, operations
`post_rest_imoveis_videos_post` / `put_rest_imoveis_videos_put`) + NON-mutating live probes on the One tenant (invalid URLs, an
entry code that does not exist; read back unchanged). `VistaSim` (`_vista_sim.py`) answers exactly what those probes answered.

Network-free: httpx.MockTransport only.
"""
from __future__ import annotations

import json

import httpx
import pytest

from noctusai_lib.integrations.vista.client import (
    VistaUpstreamError,
    VistaWriteNotApplied,
    _mensagens_por_item,
)
from noctusai_lib.integrations.vista.video_destaque import RELACAO_FALHOU, RELACAO_INCLUIDA

from ._vista_sim import VistaSim

ATUAL = "https://www.youtube.com/watch?v=cwfhcLutJsw"
VELHO_ID = "kgRwdAQrer8"
UPD = dict(motivo="vídeo novo publicado", autor="NoctusAI", canal="YouTube", fonte="Julia")


def _one8048() -> dict[str, dict]:
    """ONE8048 as read live 2026-12-16 (DescricaoWeb trimmed)."""
    return {"1": {"Codigo": "11458", "VideoCodigo": "1", "Video": VELHO_ID, "Tipo": "youtube", "Destaque": "Nao",
                  "ExibirNoSite": "Sim", "ExibirSite": "Sim", "Data": "2025-11-27"}}


# ── POST: the documented payload, confirmed by a NEW entry on read-back ───────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_post_sends_the_documented_payload_and_confirms_a_new_entry() -> None:
    sim = VistaSim("ONE11066", {})
    await sim.client().cadastrar_video_imovel("ONE11066", ATUAL)
    assert sim.chamadas() == [("GET", "/imoveis/detalhes"), ("POST", "/imoveis/videos"), ("GET", "/imoveis/detalhes")]
    post = sim.seen[1]
    assert post.url.params["imovel"] == "ONE11066"
    assert json.loads(post.url.params["cadastro"])["fields"] == {"Video": ATUAL, "Destaque": "Sim", "ExibirNoSite": "Sim"}
    assert [(e["Video"], e["Destaque"], e["ExibirNoSite"]) for e in sim.relacao.values()] == [("cwfhcLutJsw", "Sim", "Sim")]


@pytest.mark.asyncio
async def test_post_answered_ok_that_created_nothing_raises_write_not_applied() -> None:
    """Prod evidence 2 (ONE11066, ONE10520): no error in the body, relation read back `[]` -- never a success again."""
    sim = VistaSim("ONE11066", {}, silencioso=True)
    with pytest.raises(VistaWriteNotApplied) as e:
        await sim.client().cadastrar_video_imovel("ONE11066", ATUAL)
    assert "cwfhcLutJsw" in e.value.body and "ONE11066" in e.value.body and e.value.endpoint == "/imoveis/videos"


@pytest.mark.asyncio
async def test_an_entry_of_the_same_video_already_there_does_not_count_as_created() -> None:
    sim = VistaSim("ONE8048", {"1": {"Codigo": "11460", "VideoCodigo": "1", "Video": "cwfhcLutJsw", "Destaque": "Nao"}}, silencioso=True)
    with pytest.raises(VistaWriteNotApplied):
        await sim.client().cadastrar_video_imovel("ONE8048", ATUAL)


@pytest.mark.asyncio
async def test_post_soft_error_carries_vistas_message() -> None:
    sim = VistaSim("ONE11066", {}, post_corpo={"status": 400, "message": "O video 0 informado (x) não é uma URL válida."})
    with pytest.raises(VistaUpstreamError) as e:
        await sim.client().cadastrar_video_imovel("ONE11066", ATUAL)
    assert "não é uma URL válida" in e.value.body and not isinstance(e.value, VistaWriteNotApplied)


@pytest.mark.asyncio
async def test_post_per_item_errors_raise_with_the_item_message() -> None:
    sim = VistaSim("ONE11066", {}, post_status=207, post_corpo={"status": 207, "Videos": {"0": ["Erro ao gravar o vídeo"]}})
    with pytest.raises(VistaUpstreamError) as e:
        await sim.client().cadastrar_video_imovel("ONE11066", ATUAL)
    assert "Erro ao gravar o vídeo" in e.value.body


def test_per_item_messages_are_string_lists_never_an_echoed_created_object() -> None:
    assert _mensagens_por_item({"status": 207, "Fotos": {"foto1": ["Erro ao resgatar imagem x (http_code: 0)"]}}) == [
        "Erro ao resgatar imagem x (http_code: 0)"]
    assert _mensagens_por_item({"status": 200, "message": "Ok", "Codigo": 3262,
                                "Fotos": [{"Foto": "https://cdn/x.jpg", "Thumbnail": "https://cdn/x_p.jpg"}]}) == []
    assert _mensagens_por_item({"status": 200, "message": "Ok", "Codigo": "ONE11066"}) == []


# ── PUT: the entry is `codigo_video=<entry Codigo>`, the payload is flags only, confirmed by read-back ─────────────────────────

@pytest.mark.asyncio
async def test_hide_addresses_the_entry_by_the_codigo_video_param_and_confirms() -> None:
    sim = VistaSim("ONE8048", _one8048())
    await sim.client().ocultar_video_imovel("ONE8048", "11458")
    assert sim.chamadas() == [("GET", "/imoveis/detalhes"), ("PUT", "/imoveis/videos"), ("GET", "/imoveis/detalhes")]
    put = sim.seen[1]
    assert (put.url.params["imovel"], put.url.params["codigo_video"]) == ("ONE8048", "11458")
    assert json.loads(put.url.params["cadastro"])["fields"] == {"Destaque": "Nao", "ExibirNoSite": "Nao"}
    assert (sim.relacao["1"]["Destaque"], sim.relacao["1"]["ExibirNoSite"]) == ("Nao", "Nao")


@pytest.mark.asyncio
async def test_promote_sends_sim_sim_and_confirms() -> None:
    sim = VistaSim("ONE8048", _one8048())
    await sim.client().destacar_video_imovel("ONE8048", "11458")
    assert json.loads(sim.seen[1].url.params["cadastro"])["fields"] == {"Destaque": "Sim", "ExibirNoSite": "Sim"}
    assert sim.relacao["1"]["Destaque"] == "Sim"


@pytest.mark.asyncio
async def test_an_entry_that_is_not_there_is_refused_before_any_put() -> None:
    """Live Q2: Vista answers `200 Ok` to `codigo_video=999999`; the VideoCodigo `1` is not the entry id either."""
    for video_id in ("999999", "1"):
        sim = VistaSim("ONE8048", _one8048())
        with pytest.raises(VistaWriteNotApplied):
            await sim.client().ocultar_video_imovel("ONE8048", video_id)
        assert sim.chamadas() == [("GET", "/imoveis/detalhes")]


@pytest.mark.asyncio
async def test_put_answered_ok_with_the_flags_unchanged_raises() -> None:
    sim = VistaSim("ONE8048", _one8048(), put_ignora=True)
    with pytest.raises(VistaWriteNotApplied) as e:
        await sim.client().ocultar_video_imovel("ONE8048", "11458")
    assert "11458" in e.value.body and "ExibirNoSite=Sim" in e.value.body


@pytest.mark.asyncio
async def test_a_non_numeric_entry_id_is_refused_locally() -> None:
    """Live Q4: `codigo_video=abc` answers `200 Ok` -- never sent."""
    sim = VistaSim("ONE8048", _one8048())
    with pytest.raises(ValueError):
        await sim.client().ocultar_video_imovel("ONE8048", "abc")
    assert sim.seen == []


# ── End to end: ONE8048 realignment through the Real adapter ─────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_one8048_realignment_hides_the_old_entry_and_adds_the_new_one() -> None:
    sim = VistaSim("ONE8048", _one8048(), root={"ObsVenda": "Lote 3", "VideoDestaque": ATUAL})
    feito = await sim.adapter().realinhar_video_destaque("ONE8048", ATUAL, **UPD)
    assert feito.relacao == RELACAO_INCLUIDA and feito.relacao_erro is None
    assert [(e["Video"], e["Destaque"], e["ExibirNoSite"]) for e in sim.relacao.values()] == [
        (VELHO_ID, "Nao", "Nao"), ("cwfhcLutJsw", "Sim", "Sim")]
    [put] = [r for r in sim.seen if (r.method, r.url.path) == ("PUT", "/imoveis/videos")]
    assert put.url.params["codigo_video"] == "11458"


@pytest.mark.asyncio
async def test_a_silent_post_comes_back_as_relacao_falhou_with_the_reason() -> None:
    sim = VistaSim("ONE11066", {}, silencioso=True, root={"ObsVenda": "Lote 3", "VideoDestaque": ATUAL})
    feito = await sim.adapter().realinhar_video_destaque("ONE11066", ATUAL, **UPD)
    assert feito.relacao == RELACAO_FALHOU and "VistaWriteNotApplied" in (feito.relacao_erro or "")
    assert "não apareceu na lista de vídeos" in (feito.relacao_erro or "")


@pytest.mark.asyncio
async def test_every_relation_call_carries_both_unpublished_flags() -> None:
    sim = VistaSim("ONE8048", _one8048())
    cliente = sim.client()
    await cliente.cadastrar_video_imovel("ONE8048", ATUAL)
    await cliente.ocultar_video_imovel("ONE8048", "11458")
    await cliente.destacar_video_imovel("ONE8048", "11458")
    assert sum(1 for m, p in sim.chamadas() if p == "/imoveis/videos") == 3
    assert all((r.url.params.get("showInternal"), r.url.params.get("showSuspended")) == ("1", "1") for r in sim.seen)


DUPLICIDADE = ('{"status":400,"message":"A edi\\u00e7\\u00e3o deste cadastro gera duplicidade. Campos de duplicidade: '
               'Endereco, Numero, Complemento, Cidade {\'Codigo\': \'CA0437\'}"}')


@pytest.mark.asyncio
async def test_root_refused_for_duplicity_still_writes_the_relation_and_confirms_it() -> None:
    """ONE10520: the root PUT is refused for duplicity; the relation is a separate resource -- written, and now PROVEN."""
    sim = VistaSim("ONE10520", {}, root={"ObsVenda": "Lote 3", "VideoDestaque": ATUAL}, root_put=httpx.Response(400, text=DUPLICIDADE))
    feito = await sim.adapter().realinhar_video_destaque("ONE10520", ATUAL, **UPD)
    assert feito.relacao == RELACAO_INCLUIDA and "CA0437" in (feito.raiz_erro or "")
    assert [e["Video"] for e in sim.relacao.values()] == ["cwfhcLutJsw"]


@pytest.mark.asyncio
async def test_root_refused_for_duplicity_and_a_silent_relation_post_raises_the_root_refusal() -> None:
    """ONE10520 as it really went (2026-12-16): root refused + the POST created nothing -> no `enviado` with a false 'lista
    atualizada' detail any more; the root refusal is the outcome."""
    sim = VistaSim("ONE10520", {}, silencioso=True, root={"ObsVenda": "Lote 3", "VideoDestaque": ATUAL},
                   root_put=httpx.Response(400, text=DUPLICIDADE))
    with pytest.raises(VistaUpstreamError) as e:
        await sim.adapter().realinhar_video_destaque("ONE10520", ATUAL, **UPD)
    assert "duplicidade" in e.value.body
