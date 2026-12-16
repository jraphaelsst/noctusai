"""The listing's featured YouTube video in Vista (2026-12-15, owner: the horizontal link lives in BOTH `VideoDestaque` and the
`Video` relation; an OLD video is named in `ObsVenda` before the new one is set; a mis-attributed video is removed or the previous
link restored). Network-free: httpx.MockTransport only. The `/imoveis/videos` relation route is UNPROVEN -- these tests pin the
shape we send, not that Vista accepts it."""
from __future__ import annotations

import json

import httpx
import pytest

from noctusai_lib.domain.real_estate import Imovel, parse_imovel_videos
from noctusai_lib.integrations.vista import FakeVistaAdapter, FakeVistaClient
from noctusai_lib.integrations.vista.client import VistaClient, VistaRecordUnpublished, VistaUpstreamError
from noctusai_lib.integrations.vista.video_destaque import (
    RELACAO_FALHOU,
    RELACAO_INCLUIDA,
    RELACAO_JA_PRESENTE,
    compor_realinhamento,
    compor_remocao,
    compor_substituicao,
    diferencas_video,
    mensagem_vista,
    videos_anteriores,
    youtube_id,
)

KEY = "0123456789abcdef0123456789ab644c"
NOVO = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
VELHO = "https://www.youtube.com/watch?v=kgRwdAQrer8"
ERRADO = "https://www.youtube.com/watch?v=jPjfBV8MuGY"
OBS = "Lote 3 quadra B\n10/10/26 Fulano informa visita. (CY)"
NOTA = dict(campo_nota="ObsVenda", fonte="Julia", canal="YouTube", motivo="vídeo novo publicado", autor="NoctusAI")
UPD = dict(motivo="vídeo novo publicado", autor="NoctusAI", canal="YouTube", fonte="Julia")


def _relacao(*entradas: dict) -> dict:
    return {str(i + 1): {"VideoCodigo": str(i + 1), **e} for i, e in enumerate(entradas)}


def test_youtube_id_reads_ids_and_every_youtube_link_shape() -> None:
    for valor in ("kgRwdAQrer8", VELHO, "https://youtu.be/kgRwdAQrer8", "https://www.youtube.com/embed/kgRwdAQrer8?x=1"):
        assert youtube_id(valor) == "kgRwdAQrer8"
    assert youtube_id("") is None and youtube_id("https://vimeo.com/1") is None


def test_old_videos_are_the_root_field_and_the_relations_featured_entry_never_the_new_one() -> None:
    relacao = parse_imovel_videos(_relacao({"Video": "kgRwdAQrer8", "Destaque": "Sim"}, {"Video": "dQw4w9WgXcQ", "Destaque": "Nao"}))
    assert videos_anteriores(ERRADO, relacao, "dQw4w9WgXcQ") == (ERRADO, VELHO)
    # ONE8048 (prod 2026-12-15): the root already holds the NEW video, the relation the OLD one with Destaque=Nao -> still named
    relacao = parse_imovel_videos(_relacao({"Video": "kgRwdAQrer8", "Destaque": "Nao"}))
    assert videos_anteriores(NOVO, relacao, "dQw4w9WgXcQ") == (VELHO,)
    assert videos_anteriores("", [], "dQw4w9WgXcQ") == ()


def test_substitution_plan_names_the_old_link_in_an_ascii_safe_note_and_adds_the_new_one_to_the_relation() -> None:
    atual = {"ObsVenda": OBS, "VideoDestaque": VELHO, "Video": _relacao({"Video": "kgRwdAQrer8", "Destaque": "Sim"})}
    plano = compor_substituicao(atual, NOVO, **NOTA)
    assert plano.campos["VideoDestaque"] == NOVO
    assert plano.linha.startswith(plano.linha[:8]) and f"vídeo antigo {VELHO} substituído pelo novo vídeo {NOVO}" in plano.linha
    plano.linha.encode("latin-1")  # Vista's ObsVenda is Latin-1: no arrow/dash that comes back as '?'
    assert plano.campos["ObsVenda"].split("\n")[0] == "Lote 3 quadra B" and plano.linha in plano.campos["ObsVenda"]
    assert plano.incluir == NOVO and plano.remover == ("1",) and plano.anteriores == (VELHO,)


def test_substitution_when_the_new_video_is_already_in_the_relation_adds_nothing() -> None:
    plano = compor_substituicao({"Video": _relacao({"Video": "dQw4w9WgXcQ", "Destaque": "Sim"})}, NOVO, **NOTA)
    assert plano.incluir is None and plano.ja_presente and "vídeo do YouTube definido" in plano.linha


def test_removal_without_previous_clears_the_root_and_hides_the_wrong_entry() -> None:
    """ONE11066 (prod 2026-12-15): ONE11120's video landed on it; the correction leaves the listing clean."""
    atual = {"ObsVenda": OBS, "VideoDestaque": ERRADO, "Video": _relacao({"Video": "jPjfBV8MuGY", "Destaque": "Sim"})}
    plano = compor_remocao(atual, ERRADO, restaurar=None, **{**NOTA, "motivo": "vídeo era de outro imóvel (ONE11120)"})
    assert plano.campos["VideoDestaque"] == "" and plano.remover == ("1",) and plano.incluir is None
    assert f"vídeo {ERRADO} removido do imóvel" in plano.linha and "vídeo era de outro imóvel (ONE11120)" in plano.linha
    plano.linha.encode("latin-1")


def test_removal_with_previous_restores_it_in_both_places() -> None:
    atual = {"VideoDestaque": ERRADO, "Video": _relacao({"Video": "jPjfBV8MuGY", "Destaque": "Sim"})}
    plano = compor_remocao(atual, ERRADO, restaurar=VELHO, **NOTA)
    assert plano.campos["VideoDestaque"] == VELHO and plano.remover == ("1",) and plano.incluir == VELHO
    assert f"vídeo anterior {VELHO} restaurado" in plano.linha


def test_removal_never_clobbers_a_root_value_someone_else_set_since() -> None:
    plano = compor_remocao({"VideoDestaque": VELHO}, ERRADO, restaurar=None, **NOTA)
    assert "VideoDestaque" not in plano.campos and set(plano.campos) == {"ObsVenda"}


def test_vista_message_is_extracted_and_key_shapes_masked() -> None:
    corpo = '{"status":400,"message":"A edi\\u00e7\\u00e3o deste cadastro gera duplicidade. key=%s"}' % KEY
    assert mensagem_vista(corpo) == "A edição deste cadastro gera duplicidade. [oculto]"
    assert KEY not in (mensagem_vista(KEY) or "")


def _vista(seen: list[httpx.Request], detalhes: dict, *, relacao_status: int = 200, put_status: int = 200) -> VistaClient:
    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.url.path == "/imoveis/detalhes" and request.method == "GET":
            return httpx.Response(200, text=json.dumps({"Codigo": "ONE8048", **detalhes}))
        if request.url.path == "/imoveis/detalhes":
            return httpx.Response(put_status, text="{}" if put_status == 200 else '{"status":400,"message":"gera duplicidade"}')
        return httpx.Response(relacao_status, text="{}" if relacao_status == 200 else '{"status":404,"message":"Metodo nao encontrado"}')

    return VistaClient("https://t-rest.vistahost.com.br", KEY, http_client=httpx.AsyncClient(transport=httpx.MockTransport(handler)))


@pytest.mark.asyncio
async def test_client_reads_root_and_relation_then_puts_root_and_note_in_one_call() -> None:
    seen: list[httpx.Request] = []
    cliente = _vista(seen, {"ObsVenda": OBS, "VideoDestaque": VELHO, "Video": _relacao({"Video": "kgRwdAQrer8"})})
    plano = await cliente.substituir_video_destaque("ONE8048", NOVO, **UPD)
    assert [r.method for r in seen] == ["GET", "PUT"]
    pedidos = json.loads(seen[0].url.params["pesquisa"])["fields"]
    assert "VideoDestaque" in pedidos and {"Video": [c for c in pedidos[-1]["Video"]]} == pedidos[-1]
    fields = json.loads(seen[1].url.params["cadastro"])["fields"]
    assert fields["VideoDestaque"] == NOVO and plano.linha in fields["ObsVenda"] and VELHO in plano.linha


@pytest.mark.asyncio
async def test_client_relation_write_sends_the_unproven_videos_shape() -> None:
    seen: list[httpx.Request] = []
    await _vista(seen, {}).cadastrar_video_imovel("ONE8048", NOVO)
    await _vista(seen, {}).ocultar_video_imovel("ONE8048", "3")
    assert [(r.method, r.url.path, r.url.params["imovel"]) for r in seen] == [
        ("POST", "/imoveis/videos", "ONE8048"), ("PUT", "/imoveis/videos", "ONE8048")]
    assert json.loads(seen[0].url.params["cadastro"])["fields"] == {
        "Video": "dQw4w9WgXcQ", "Tipo": "youtube", "Destaque": "Sim", "ExibirNoSite": "Sim"}
    assert json.loads(seen[1].url.params["cadastro"])["fields"] == {"VideoCodigo": "3", "Destaque": "Nao", "ExibirNoSite": "Nao"}


@pytest.mark.asyncio
async def test_client_root_write_refused_by_vista_raises_with_nothing_else_sent() -> None:
    seen: list[httpx.Request] = []
    with pytest.raises(VistaUpstreamError):
        await _vista(seen, {"ObsVenda": OBS}, put_status=400).substituir_video_destaque("ONE8048", NOVO, **UPD)
    assert [r.url.path for r in seen] == ["/imoveis/detalhes", "/imoveis/detalhes"]


def _fake(**registro) -> FakeVistaAdapter:
    fake = FakeVistaAdapter(imoveis={"ONE8048": Imovel(codigo="ONE8048")})
    fake.set_registro("ONE8048", {"ObsVenda": OBS, **registro})
    return fake


@pytest.mark.asyncio
async def test_adapter_replaces_root_notes_old_and_features_the_new_video() -> None:
    fake = _fake(VideoDestaque=NOVO)
    fake.add_imovel_videos("ONE8048", _relacao({"Video": "kgRwdAQrer8", "Destaque": "Nao"}))
    feito = await fake.substituir_video_destaque("ONE8048", NOVO, **UPD)
    assert feito.relacao == RELACAO_INCLUIDA and feito.anteriores == (VELHO,)
    assert fake.atualizacoes[-1][1]["VideoDestaque"] == NOVO
    videos = await fake.list_imovel_videos("ONE8048")
    assert [(v.video, v.destaque) for v in videos] == [("kgRwdAQrer8", False), ("dQw4w9WgXcQ", True)]


@pytest.mark.asyncio
async def test_adapter_relation_failure_is_reported_not_raised() -> None:
    fake = _fake()
    fake.falhar_escrita("video_relacao", VistaUpstreamError(404, "nao encontrado", "/imoveis/videos"))
    feito = await fake.substituir_video_destaque("ONE8048", NOVO, **UPD)
    assert feito.relacao == RELACAO_FALHOU and "VistaUpstreamError" in (feito.relacao_erro or "")
    assert fake.atualizacoes[-1][1]["VideoDestaque"] == NOVO


@pytest.mark.asyncio
async def test_adapter_removal_clears_and_hides_or_restores() -> None:
    fake = _fake(VideoDestaque=ERRADO)
    fake.add_imovel_videos("ONE8048", _relacao({"Video": "jPjfBV8MuGY", "Destaque": "Sim"}))
    feito = await fake.remover_video_destaque("ONE8048", ERRADO, **{**UPD, "motivo": "vídeo era de outro imóvel"})
    assert fake.atualizacoes[-1][1]["VideoDestaque"] == "" and fake.videos_relacao_escritas == [("ocultar", "ONE8048", "1")]
    assert feito.relacao == RELACAO_INCLUIDA  # a relation write happened (the hide)
    videos = await fake.list_imovel_videos("ONE8048")
    assert [(v.video, v.destaque) for v in videos] == [("jPjfBV8MuGY", False)]

    fake = _fake(VideoDestaque=ERRADO)
    feito = await fake.remover_video_destaque("ONE8048", ERRADO, restaurar=VELHO, **UPD)
    assert fake.atualizacoes[-1][1]["VideoDestaque"] == VELHO and fake.videos_relacao_escritas == [("incluir", "ONE8048", VELHO)]


@pytest.mark.asyncio
async def test_adapter_unpublished_listing_raises_before_writing() -> None:
    fake = _fake()
    fake.falhar_videos("ONE8048", VistaRecordUnpublished(200, "{}", "/imoveis/detalhes"))
    with pytest.raises(VistaRecordUnpublished):
        await fake.substituir_video_destaque("ONE8048", NOVO, **UPD)
    assert fake.atualizacoes == []


def test_fake_client_twin_exists() -> None:
    assert callable(FakeVistaClient.substituir_video_destaque) and RELACAO_JA_PRESENTE == "ja_presente"


# ── Realignment (2026-12-16, ONE8048): "already sent" = Vista in step with the WHOLE contract, decided by READING Vista ──
ATUAL = "https://www.youtube.com/watch?v=cwfhcLutJsw"
ONE8048 = {"ObsVenda": OBS, "VideoDestaque": ATUAL, "Video": _relacao({"Video": "kgRwdAQrer8", "Destaque": "Nao"})}


def test_one8048_shape_is_out_of_step_and_the_plan_notes_hides_and_features() -> None:
    dif = diferencas_video(ONE8048, ATUAL, campo_nota="ObsVenda")
    assert not dif.alinhado and dif.remover == ("1",) and dif.incluir == ATUAL and dif.nao_anotados == (VELHO,)
    assert any("kgRwdAQrer8" in d for d in dif.diferencas) and any("ausente" in d for d in dif.diferencas)
    assert not any(d.startswith("VideoDestaque") for d in dif.diferencas)  # the root already holds the current link
    plano = compor_realinhamento(ONE8048, ATUAL, **NOTA)
    assert plano is not None and plano.remover == ("1",) and plano.incluir == ATUAL and plano.destacar == ()
    assert plano.campos["VideoDestaque"] == ATUAL and f"vídeo antigo {VELHO} substituído pelo novo vídeo {ATUAL}" in plano.linha
    plano.linha.encode("latin-1")
    assert plano.campos["ObsVenda"].split("\n")[0] == "Lote 3 quadra B" and plano.diferencas == dif.diferencas


def test_in_step_listing_has_no_difference_and_no_plan() -> None:
    atual = {"ObsVenda": OBS, "VideoDestaque": ATUAL, "Video": _relacao(
        {"Video": "kgRwdAQrer8", "Destaque": "Nao", "ExibirNoSite": "Nao"}, {"Video": "cwfhcLutJsw", "Destaque": "Sim", "ExibirNoSite": "Sim"})}
    dif = diferencas_video(atual, ATUAL, campo_nota="ObsVenda")
    assert dif.alinhado and dif.diferencas == ()
    assert compor_realinhamento(atual, ATUAL, **NOTA) is None


def test_an_old_link_already_in_the_note_is_not_noted_twice() -> None:
    atual = {**ONE8048, "ObsVenda": OBS + "\n14/12/26 Julia informa via YouTube: vídeo antigo kgRwdAQrer8 substituído. (NoctusAI)"}
    plano = compor_realinhamento(atual, ATUAL, **NOTA)
    assert plano is not None and plano.anteriores == () and "kgRwdAQrer8" not in plano.linha and "reaplicado" in plano.linha


def test_current_entry_present_but_not_featured_is_featured_not_added_again() -> None:
    atual = {"VideoDestaque": ATUAL, "Video": _relacao({"Video": "cwfhcLutJsw", "Destaque": "Nao"})}
    plano = compor_realinhamento(atual, ATUAL, **NOTA)
    assert plano is not None and plano.incluir is None and plano.destacar == ("1",) and plano.remover == ()


def test_root_field_holding_another_link_is_a_difference_and_named() -> None:
    atual = {"VideoDestaque": VELHO, "Video": _relacao({"Video": "cwfhcLutJsw", "Destaque": "Sim", "ExibirNoSite": "Sim"})}
    dif = diferencas_video(atual, ATUAL, campo_nota="ObsVenda")
    assert not dif.alinhado and dif.diferencas[0].startswith("VideoDestaque") and dif.nao_anotados == (VELHO,)


@pytest.mark.asyncio
async def test_adapter_realigns_one8048_then_is_in_step() -> None:
    fake = _fake(VideoDestaque=ATUAL)
    fake.add_imovel_videos("ONE8048", _relacao({"Video": "kgRwdAQrer8", "Destaque": "Nao"}))
    dif = await fake.verificar_video_destaque("ONE8048", ATUAL)
    assert not dif.alinhado and fake.atualizacoes == [] and fake.videos_relacao_escritas == []
    feito = await fake.realinhar_video_destaque("ONE8048", ATUAL, **UPD)
    assert feito.relacao == RELACAO_INCLUIDA and feito.anteriores == (VELHO,) and feito.diferencas == dif.diferencas
    assert fake.videos_relacao_escritas == [("ocultar", "ONE8048", "1"), ("incluir", "ONE8048", ATUAL)]
    assert VELHO in fake.atualizacoes[-1][1]["ObsVenda"]
    videos = await fake.list_imovel_videos("ONE8048")
    assert [(v.video, v.destaque, v.exibir_no_site) for v in videos] == [("kgRwdAQrer8", False, False), ("cwfhcLutJsw", True, True)]
    assert (await fake.verificar_video_destaque("ONE8048", ATUAL)).alinhado
    nada = await fake.realinhar_video_destaque("ONE8048", ATUAL, **UPD)
    assert nada.relacao == RELACAO_JA_PRESENTE and nada.nota == "" and len(fake.atualizacoes) == 1


@pytest.mark.asyncio
async def test_adapter_features_an_existing_hidden_entry() -> None:
    fake = _fake(VideoDestaque=ATUAL)
    fake.add_imovel_videos("ONE8048", _relacao({"Video": "cwfhcLutJsw", "Destaque": "Nao", "ExibirNoSite": "Nao"}))
    await fake.realinhar_video_destaque("ONE8048", ATUAL, **UPD)
    assert fake.videos_relacao_escritas == [("destacar", "ONE8048", "1")]
    assert (await fake.verificar_video_destaque("ONE8048", ATUAL)).alinhado


@pytest.mark.asyncio
async def test_adapter_verification_read_failure_raises_and_writes_nothing() -> None:
    fake = _fake()
    fake.falhar_videos("ONE8048", VistaRecordUnpublished(200, "{}", "/imoveis/detalhes"))
    with pytest.raises(VistaRecordUnpublished):
        await fake.verificar_video_destaque("ONE8048", ATUAL)
    assert fake.atualizacoes == []


@pytest.mark.asyncio
async def test_client_realignment_reads_puts_root_and_note_then_sends_the_relation_shapes() -> None:
    seen: list[httpx.Request] = []
    cliente = _vista(seen, ONE8048)
    plano = await cliente.realinhar_video_destaque("ONE8048", ATUAL, **UPD)
    assert plano is not None and [r.method for r in seen] == ["GET", "PUT"]
    fields = json.loads(seen[1].url.params["cadastro"])["fields"]
    assert fields["VideoDestaque"] == ATUAL and VELHO in fields["ObsVenda"]
    await cliente.destacar_video_imovel("ONE8048", "4")
    assert json.loads(seen[-1].url.params["cadastro"])["fields"] == {"VideoCodigo": "4", "Destaque": "Sim", "ExibirNoSite": "Sim"}
    assert (seen[-1].method, seen[-1].url.path) == ("PUT", "/imoveis/videos")
    lido = await _vista([], ONE8048).ler_video_destaque("ONE8048")
    assert lido["VideoDestaque"] == ATUAL


def test_substitution_hides_other_visible_entries_so_the_new_video_is_the_only_one_shown() -> None:
    atual = {"VideoDestaque": VELHO, "Video": _relacao({"Video": "kgRwdAQrer8", "Destaque": "Sim"})}
    plano = compor_substituicao(atual, NOVO, **NOTA)
    assert plano.remover == ("1",) and plano.incluir == NOVO


def test_fake_client_twin_has_the_realignment_surface() -> None:
    for nome in ("ler_video_destaque", "realinhar_video_destaque", "destacar_video_imovel"):
        assert callable(getattr(FakeVistaClient, nome))
