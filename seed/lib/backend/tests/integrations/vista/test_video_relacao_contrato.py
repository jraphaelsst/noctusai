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


def _puts(sim: VistaSim) -> list[str]:
    return [r.url.params["codigo_video"] for r in sim.seen if (r.method, r.url.path) == ("PUT", "/imoveis/videos")]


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
async def test_an_entry_of_the_same_video_already_there_is_promoted_never_posted_again() -> None:
    """Idempotency: the relation already holds this video (e.g. an earlier POST whose read-back lagged) -> no second POST (that
    would create a duplicate entry), the existing entry is promoted to featured + shown and proven by a read-back."""
    sim = VistaSim("ONE8048", {"1": {"Codigo": "11460", "VideoCodigo": "1", "Video": "cwfhcLutJsw", "Destaque": "Nao"}}, silencioso=True)
    feito = await sim.client().cadastrar_video_imovel("ONE8048", ATUAL)
    assert not any(r.method == "POST" for r in sim.seen)
    assert _puts(sim) == ["1"] and sim.relacao["1"]["Destaque"] == "Sim"
    assert "já estava na lista" in (feito.detalhe or "")


@pytest.mark.asyncio
async def test_an_entry_of_the_same_video_already_featured_and_shown_writes_nothing() -> None:
    sim = VistaSim("ONE8048", {"2": {"Codigo": "11461", "VideoCodigo": "2", "Video": "cwfhcLutJsw", "Destaque": "Sim",
                                     "ExibirNoSite": "Sim"}})
    feito = await sim.client().cadastrar_video_imovel("ONE8048", ATUAL)
    assert sim.chamadas() == [("GET", "/imoveis/detalhes")] and "já estava" in (feito.detalhe or "")


# ── Read-after-write lag: Vista's relation read is eventually consistent (prod 2026-12-17 18:41 UTC, ONE8048) ────────────────

@pytest.mark.asyncio
async def test_a_post_whose_entry_shows_up_only_on_a_later_read_is_a_success_with_one_post() -> None:
    """Prod: POST cwfhcLutJsw on ONE8048, the immediate read-back did not list it (raised "nada foi criado"), a read a minute later
    showed VideoCodigo 2 Destaque Sim. A bounded re-read now finds it -- one POST, no duplicate."""
    sim = VistaSim("ONE8048", _one8048(), atraso_leituras=2)
    await sim.client().cadastrar_video_imovel("ONE8048", ATUAL)
    assert [m for m, _ in sim.chamadas()] == ["GET", "POST", "GET", "GET", "GET"]
    assert len(sim.esperas) == 2 and all(e > 0 for e in sim.esperas)
    assert [e["Video"] for e in sim.relacao.values()] == [VELHO_ID, "cwfhcLutJsw"]


@pytest.mark.asyncio
async def test_a_post_that_never_shows_up_raises_after_a_bounded_re_read_with_one_post() -> None:
    sim = VistaSim("ONE11066", {}, silencioso=True)
    with pytest.raises(VistaWriteNotApplied) as e:
        await sim.client().cadastrar_video_imovel("ONE11066", ATUAL)
    assert sum(1 for m, _ in sim.chamadas() if m == "POST") == 1
    assert len(sim.esperas) == 3 and 6 <= sum(sim.esperas) <= 10
    assert "releituras" in e.value.body


@pytest.mark.asyncio
async def test_a_put_whose_flags_show_up_only_on_a_later_read_never_tries_the_second_key() -> None:
    """A lagged read after the `VideoCodigo` PUT must not trigger the `Codigo` fallback (a write by the wrong key)."""
    sim = VistaSim("ONE8048", _one8048(), atraso_leituras=1)
    feito = await sim.client().ocultar_video_imovel("ONE8048", "11458")
    assert _puts(sim) == ["1"] and "VideoCodigo 1" in (feito.detalhe or "")
    assert len(sim.esperas) == 1


@pytest.mark.asyncio
async def test_a_put_ignored_by_both_keys_re_reads_a_bounded_number_of_times_per_key() -> None:
    sim = VistaSim("ONE8048", _one8048(), put_ignora=True)
    with pytest.raises(VistaWriteNotApplied):
        await sim.client().ocultar_video_imovel("ONE8048", "11458")
    assert _puts(sim) == ["1", "11458"] and len(sim.esperas) == 6


def test_the_default_re_read_waits_are_bounded() -> None:
    from noctusai_lib.integrations.vista.client import RELEITURA_ESPERAS

    assert len(RELEITURA_ESPERAS) == 3 and 6 <= sum(RELEITURA_ESPERAS) <= 10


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


# ── PUT: `codigo_video=<VideoCodigo>` first, the tenant `Codigo` only as a read-back-guarded fallback ─────────────────────────

@pytest.mark.asyncio
async def test_hide_addresses_the_entry_by_its_video_codigo_and_confirms() -> None:
    """Prod 2026-12-16 22:57 UTC (ONE8048): `codigo_video=11458` (the tenant `Codigo`) answered Ok and changed nothing. The entry is
    addressed by its per-listing `VideoCodigo` (`1`); one PUT, proven by the read-back."""
    sim = VistaSim("ONE8048", _one8048())
    feito = await sim.client().ocultar_video_imovel("ONE8048", "11458")
    assert sim.chamadas() == [("GET", "/imoveis/detalhes"), ("PUT", "/imoveis/videos"), ("GET", "/imoveis/detalhes")]
    put = sim.seen[1]
    assert (put.url.params["imovel"], put.url.params["codigo_video"]) == ("ONE8048", "1")
    assert json.loads(put.url.params["cadastro"])["fields"] == {"Destaque": "Nao", "ExibirNoSite": "Nao"}
    assert (sim.relacao["1"]["Destaque"], sim.relacao["1"]["ExibirNoSite"]) == ("Nao", "Nao")
    assert "VideoCodigo 1" in (feito.detalhe or "")


@pytest.mark.asyncio
async def test_the_tenant_codigo_is_tried_only_after_the_video_codigo_read_back_shows_no_change() -> None:
    sim = VistaSim("ONE8048", _one8048(), chave_put="Codigo")
    feito = await sim.client().ocultar_video_imovel("ONE8048", "11458")
    assert _puts(sim) == ["1", "11458"]
    assert (sim.relacao["1"]["Destaque"], sim.relacao["1"]["ExibirNoSite"]) == ("Nao", "Nao")
    assert "Codigo 11458" in (feito.detalhe or "") and "VideoCodigo" not in (feito.detalhe or "")


@pytest.mark.asyncio
async def test_promote_sends_sim_sim_and_confirms() -> None:
    sim = VistaSim("ONE8048", _one8048())
    await sim.client().destacar_video_imovel("ONE8048", "11458")
    assert json.loads(sim.seen[1].url.params["cadastro"])["fields"] == {"Destaque": "Sim", "ExibirNoSite": "Sim"}
    assert sim.relacao["1"]["Destaque"] == "Sim"


@pytest.mark.asyncio
async def test_an_entry_already_in_the_wanted_state_is_not_written() -> None:
    relacao = _one8048()
    relacao["1"].update({"ExibirNoSite": "Nao", "ExibirSite": "Nao"})
    sim = VistaSim("ONE8048", relacao)
    feito = await sim.client().ocultar_video_imovel("ONE8048", "11458")
    assert sim.chamadas() == [("GET", "/imoveis/detalhes")] and "já estava" in (feito.detalhe or "")


@pytest.mark.asyncio
async def test_a_video_codigo_that_names_another_entrys_codigo_is_never_sent() -> None:
    """If `VideoCodigo` of the target equals the tenant `Codigo` of ANOTHER entry of the same listing, the first attempt could edit
    the wrong entry under the other reading -- that attempt is skipped (and vice versa for the fallback)."""
    relacao = {"1": {"Codigo": "2", "VideoCodigo": "1", "Video": "aaaaaaaaaaa", "Destaque": "Sim", "ExibirNoSite": "Sim"},
               "2": {"Codigo": "11458", "VideoCodigo": "2", "Video": VELHO_ID, "Destaque": "Nao", "ExibirNoSite": "Sim"}}
    sim = VistaSim("ONE8048", relacao, chave_put="Codigo")
    await sim.client().ocultar_video_imovel("ONE8048", "11458")
    assert _puts(sim) == ["11458"] and relacao["1"]["ExibirNoSite"] == "Sim" and relacao["2"]["ExibirNoSite"] == "Nao"


@pytest.mark.asyncio
async def test_an_entry_that_is_not_there_is_refused_before_any_put() -> None:
    """Live Q2: Vista answers `200 Ok` to `codigo_video=999999`; the VideoCodigo `1` is not the entry id either."""
    for video_id in ("999999", "1"):
        sim = VistaSim("ONE8048", _one8048())
        with pytest.raises(VistaWriteNotApplied):
            await sim.client().ocultar_video_imovel("ONE8048", video_id)
        assert sim.chamadas() == [("GET", "/imoveis/detalhes")]


@pytest.mark.asyncio
async def test_put_answered_ok_with_the_flags_unchanged_by_either_key_raises_after_two_attempts() -> None:
    sim = VistaSim("ONE8048", _one8048(), put_ignora=True)
    with pytest.raises(VistaWriteNotApplied) as e:
        await sim.client().ocultar_video_imovel("ONE8048", "11458")
    assert _puts(sim) == ["1", "11458"]  # never more than the two keys, never a DELETE
    assert not any(r.method == "DELETE" for r in sim.seen)
    assert "11458" in e.value.body and "ExibirNoSite=Sim" in e.value.body
    assert "codigo_video=1" in e.value.body and "codigo_video=11458" in e.value.body


@pytest.mark.asyncio
async def test_a_non_numeric_entry_id_is_refused_locally() -> None:
    """Live Q4: `codigo_video=abc` answers `200 Ok` -- never sent."""
    sim = VistaSim("ONE8048", _one8048())
    with pytest.raises(ValueError):
        await sim.client().ocultar_video_imovel("ONE8048", "abc")
    assert sim.seen == []


# ── End to end: ONE8048 realignment through the Real adapter ─────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_one8048_realignment_adds_the_new_video_first_then_hides_the_old_entry() -> None:
    sim = VistaSim("ONE8048", _one8048(), root={"ObsVenda": "Lote 3", "VideoDestaque": ATUAL})
    feito = await sim.adapter().realinhar_video_destaque("ONE8048", ATUAL, **UPD)
    assert feito.relacao == RELACAO_INCLUIDA and feito.relacao_erro is None
    assert [(e["Video"], e["Destaque"], e["ExibirNoSite"]) for e in sim.relacao.values()] == [
        (VELHO_ID, "Nao", "Nao"), ("cwfhcLutJsw", "Sim", "Sim")]
    escritas = [(r.method, r.url.params.get("codigo_video")) for r in sim.seen if r.url.path == "/imoveis/videos"]
    assert escritas == [("POST", None), ("PUT", "1")]
    assert any("cwfhcLutJsw" in p and "incluído em destaque" in p for p in feito.relacao_passos)
    assert any("11458" in p and "ocultado" in p and "VideoCodigo 1" in p for p in feito.relacao_passos)


@pytest.mark.asyncio
async def test_one8048_as_it_went_live_the_hide_failing_never_skips_the_add() -> None:
    """Prod 2026-12-16 22:57 UTC: the hide ran first, raised, and the new video was never added. Now the add runs first and a
    hide that no key applies is reported next to it -- the new video is featured + shown, the old one untouched, never deleted."""
    sim = VistaSim("ONE8048", _one8048(), put_ignora=True, root={"ObsVenda": "Lote 3", "VideoDestaque": ATUAL})
    feito = await sim.adapter().realinhar_video_destaque("ONE8048", ATUAL, **UPD)
    assert feito.relacao == RELACAO_FALHOU and feito.relacao_parcial
    assert [(e["Video"], e["Destaque"], e["ExibirNoSite"]) for e in sim.relacao.values()] == [
        (VELHO_ID, "Nao", "Sim"), ("cwfhcLutJsw", "Sim", "Sim")]
    erro = feito.relacao_erro or ""
    assert "novo vídeo cwfhcLutJsw incluído em destaque" in erro
    assert "vídeo antigo 11458 não foi ocultado" in erro and "VistaWriteNotApplied" in erro
    assert not any(r.method == "DELETE" for r in sim.seen)


@pytest.mark.asyncio
async def test_a_silent_add_never_skips_the_hide() -> None:
    sim = VistaSim("ONE8048", _one8048(), silencioso=True, root={"ObsVenda": "Lote 3", "VideoDestaque": ATUAL})
    feito = await sim.adapter().realinhar_video_destaque("ONE8048", ATUAL, **UPD)
    assert feito.relacao == RELACAO_FALHOU and feito.relacao_parcial
    assert (sim.relacao["1"]["Destaque"], sim.relacao["1"]["ExibirNoSite"]) == ("Nao", "Nao")
    erro = feito.relacao_erro or ""
    assert "novo vídeo cwfhcLutJsw não foi incluído" in erro and "vídeo antigo 11458 ocultado" in erro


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


@pytest.mark.asyncio
async def test_root_refused_for_duplicity_with_the_add_landed_and_the_hide_not_is_a_partial_outcome() -> None:
    """The new video is on the site (the add landed): the root refusal is carried, not raised; the failed hide is named."""
    sim = VistaSim("ONE8048", _one8048(), put_ignora=True, root={"ObsVenda": "Lote 3", "VideoDestaque": ATUAL},
                   root_put=httpx.Response(400, text=DUPLICIDADE))
    feito = await sim.adapter().realinhar_video_destaque("ONE8048", ATUAL, **UPD)
    assert "CA0437" in (feito.raiz_erro or "") and feito.relacao == RELACAO_FALHOU and feito.relacao_parcial
    assert "não foi ocultado" in (feito.relacao_erro or "")
