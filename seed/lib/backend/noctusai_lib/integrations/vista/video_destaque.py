"""The listing's featured YouTube video in Vista -- pure planning shared by `VistaClient` and `FakeVistaClient` (2026-12-15).

Vista keeps a listing's video in TWO places: the root field `VideoDestaque` AND the `Video` relation of `/imoveis/detalhes`
(what the site and the Vista UI list). Owner rule (2026-12-15): the new HORIZONTAL video goes into both, and an OLD video it
replaces is written into `ObsVenda` ("video antigo <old> substituido pelo novo video <new>") before the new link is set; a removal
(a video put on the wrong listing) clears -- or restores the previous link -- with the same note discipline.
"""
from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Iterable, Mapping, Optional

from noctusai_lib.domain.real_estate import ImovelVideo, parse_imovel_videos

from .observacoes import compor_nota

logger = logging.getLogger(__name__)

#: The `Video` relation write outcome. `incluida` = the new video was added with `Destaque=Sim`; `ja_presente` = it was
#: already in the relation (nothing sent); `falhou` = the root field + note landed but the relation write did not.
RELACAO_INCLUIDA = "incluida"
RELACAO_JA_PRESENTE = "ja_presente"
RELACAO_FALHOU = "falhou"
RELACAO_NAO_TENTADA = "nao_tentada"
YOUTUBE_WATCH = "https://www.youtube.com/watch?v="
_YT_ID = re.compile(r"(?:^|v=|youtu\.be/|/embed/|/shorts/|/live/|/v/)([A-Za-z0-9_-]{11})(?![A-Za-z0-9_-])")


@dataclass(frozen=True)
class VideoDestaqueSubstituido:
    """`substituir_video_destaque` answered: `nota` is the dated `ObsVenda` line written WITH `VideoDestaque` (one PUT);
    `anteriores` the old links it names as replaced (empty = there was none); `relacao` the `Video` relation outcome
    (`RELACAO_*`), `relacao_erro` Vista's reason when it is `falhou`."""

    nota: str
    anteriores: tuple[str, ...] = ()
    relacao: str = RELACAO_NAO_TENTADA
    relacao_erro: Optional[str] = None


def youtube_id(valor: Any) -> Optional[str]:
    """The 11-char YouTube id of a bare id or a YouTube link (watch / youtu.be / embed / shorts / live), else None."""
    texto = str(valor or "").strip()
    m = _YT_ID.search(texto)
    return m.group(1) if m else None


def link_youtube(valor: Any) -> Optional[str]:
    """The canonical watch link of a Vista video value (a bare id or a URL); a non-YouTube value is kept as Vista holds it."""
    texto = str(valor or "").strip()
    if not texto:
        return None
    vid = youtube_id(texto)
    return YOUTUBE_WATCH + vid if vid else texto


def videos_anteriores(video_destaque: Any, relacao: Iterable[ImovelVideo], novo_id: str) -> tuple[str, ...]:
    """The OLD videos the new one replaces, as links, de-duplicated by id, never the new one:
    the root `VideoDestaque`, then the relation's featured entries (`Destaque=Sim`); with no featured entry, the relation's
    FIRST entry by `VideoCodigo` (the same choice the Social Wiring import makes -- `parse_imovel_videos` order)."""
    entradas = [v for v in relacao if v.video]
    candidatos = [video_destaque] + [v.video for v in entradas if v.destaque]
    if not any(v.destaque for v in entradas) and entradas:
        candidatos.append(entradas[0].video)
    vistos: set[str] = {novo_id}
    saida: list[str] = []
    for c in candidatos:
        link = link_youtube(c)
        if not link:
            continue
        chave = youtube_id(link) or link
        if chave in vistos:
            continue
        vistos.add(chave)
        saida.append(link)
    return tuple(saida)


def descricao_substituicao(anteriores: tuple[str, ...], novo: str) -> str:
    """What the `ObsVenda` line says (pt-BR, short)."""
    if not anteriores:
        return f"vídeo do YouTube definido: {novo}"
    if len(anteriores) == 1:
        return f"vídeo antigo {anteriores[0]} substituído pelo novo vídeo {novo}"
    return f"vídeos antigos {', '.join(anteriores)} substituídos pelo novo vídeo {novo}"


def na_relacao(relacao: Iterable[ImovelVideo], novo_id: str) -> bool:
    return any(youtube_id(v.video) == novo_id for v in relacao)


#: The root field and the relation `substituir_video_destaque` / `remover_video_destaque` read before they write.
CAMPO_VIDEO_DESTAQUE = "VideoDestaque"
RELACAO_VIDEO = "Video"
#: The `Video` relation's subfields, exactly as `/imoveis/listarcampos` lists them (2026-11-27).
VIDEO_SUBCAMPOS = ["Codigo", "VideoCodigo", "Data", "Descricao", "DescricaoWeb", "Destaque", "ExibirNoSite", "ExibirSite", "Video", "Tipo"]


@dataclass(frozen=True)
class PlanoVideo:
    """What ONE `PUT /imoveis/detalhes` carries for a featured-video change (`campos`: `VideoDestaque` when it moves + the note
    field), the note `linha`, the old links named (`anteriores`), and the relation work left: the video to ADD as featured
    (`incluir`, a link) and the `VideoCodigo`s to REMOVE (`remover`). Built by `compor_substituicao` / `compor_remocao` from the
    CURRENT detalhes record -- pure, shared by `VistaClient` and `FakeVistaClient`."""

    campos: dict
    linha: str
    anteriores: tuple[str, ...] = ()
    incluir: Optional[str] = None
    remover: tuple[str, ...] = ()
    ja_presente: bool = False


def compor_substituicao(
    atual: Mapping[str, Any], novo: str, *, campo_nota: str, fonte: str, canal: str, motivo: str, autor: str,
) -> PlanoVideo:
    """The new link becomes `VideoDestaque`; an old video (`videos_anteriores`) is named in the note before it."""
    novo_id = youtube_id(novo)
    if not novo_id:
        raise ValueError(f"substituir_video_destaque needs a YouTube link, got {novo!r}")
    relacao = parse_imovel_videos(atual.get(RELACAO_VIDEO))
    anteriores = videos_anteriores(atual.get(CAMPO_VIDEO_DESTAQUE), relacao, novo_id)
    texto, linha = compor_nota(atual.get(campo_nota), descricao_substituicao(anteriores, novo), fonte=fonte, canal=canal,
                               motivo=motivo, autor=autor)
    presente = na_relacao(relacao, novo_id)
    return PlanoVideo({CAMPO_VIDEO_DESTAQUE: novo, campo_nota: texto}, linha, anteriores,
                      incluir=None if presente else novo, ja_presente=presente)


def compor_remocao(
    atual: Mapping[str, Any], removido: str, *, restaurar: Optional[str], campo_nota: str, fonte: str, canal: str, motivo: str,
    autor: str,
) -> PlanoVideo:
    """Undo a featured video: `VideoDestaque` is cleared -- or set back to `restaurar` -- ONLY when it still holds the removed video
    (a value someone else set since is never clobbered); the relation entries of the removed video are listed for removal and
    `restaurar` (when given and absent) for inclusion. The note says what was removed/restored; the motivo says why."""
    removido_id = youtube_id(removido)
    if not removido_id:
        raise ValueError(f"remover_video_destaque needs the removed YouTube link, got {removido!r}")
    restaurar_id = youtube_id(restaurar) if restaurar else None
    relacao = parse_imovel_videos(atual.get(RELACAO_VIDEO))
    campos: dict[str, Any] = {}
    if youtube_id(atual.get(CAMPO_VIDEO_DESTAQUE)) == removido_id:
        campos[CAMPO_VIDEO_DESTAQUE] = YOUTUBE_WATCH + restaurar_id if restaurar_id else ""
    remover = tuple(v.codigo for v in relacao if v.codigo and youtube_id(v.video) == removido_id)
    link_removido = YOUTUBE_WATCH + removido_id
    if restaurar_id:
        descricao = f"vídeo {link_removido} removido; vídeo anterior {YOUTUBE_WATCH + restaurar_id} restaurado"
    else:
        descricao = f"vídeo {link_removido} removido do imóvel"
    texto, linha = compor_nota(atual.get(campo_nota), descricao, fonte=fonte, canal=canal, motivo=motivo, autor=autor)
    campos[campo_nota] = texto
    incluir = YOUTUBE_WATCH + restaurar_id if restaurar_id and not na_relacao(relacao, restaurar_id) else None
    return PlanoVideo(campos, linha, (link_removido,), incluir=incluir, remover=remover,
                      ja_presente=bool(restaurar_id) and incluir is None)



async def aplicar_relacao(
    codigo: str, plano: PlanoVideo, *, incluir: Callable[[str, str], Awaitable[Any]], ocultar: Callable[[str, str], Awaitable[Any]],
) -> VideoDestaqueSubstituido:
    """The relation step AFTER the root PUT landed (shared by both adapters): hide the removed entries, add the new/restored one.
    Never raises -- a failure is the outcome `falhou` with the reason (the client already redacted the key from Vista's body)."""
    feito = False
    try:
        for video_codigo in plano.remover:
            await ocultar(codigo, video_codigo)
            feito = True
        if plano.incluir:
            await incluir(codigo, plano.incluir)
            feito = True
    except Exception as exc:  # the root field + note already landed: report, never undo
        logger.warning("Vista Video relation write failed for %s (%s)", codigo, type(exc).__name__)
        return VideoDestaqueSubstituido(plano.linha, plano.anteriores, RELACAO_FALHOU, erro_vista(exc))
    relacao = RELACAO_INCLUIDA if feito else (RELACAO_JA_PRESENTE if plano.ja_presente else RELACAO_NAO_TENTADA)
    return VideoDestaqueSubstituido(plano.linha, plano.anteriores, relacao, None)


def erro_vista(exc: BaseException) -> str:
    """A short, key-free reason: Vista's own message when it sent one (JSON `message`), else the exception class."""
    corpo = getattr(exc, "body", None)
    mensagem = mensagem_vista(corpo) if corpo else None
    return f"{type(exc).__name__}: {mensagem}"[:300] if mensagem else type(exc).__name__


_SEGREDO = re.compile(r"(?i)(key|token|senha|password)=[^&\s\"']+|\b[0-9a-f]{32}\b")


def mensagem_vista(corpo: Any) -> Optional[str]:
    """Vista's human message out of an error body (`{"status":400,"message":"..."}` or a list of messages, or plain text),
    one line, with anything key-shaped (`key=...`, a 32-hex API key) masked."""
    texto: Any = corpo
    if isinstance(corpo, (bytes, bytearray)):
        texto = corpo.decode("utf-8", "replace")
    if isinstance(texto, str):
        try:
            texto = json.loads(texto)
        except ValueError:
            pass
    if isinstance(texto, Mapping):
        texto = texto.get("message", texto.get("mensagem", ""))
    if isinstance(texto, (list, tuple)):
        texto = "; ".join(str(t) for t in texto)
    limpo = " ".join(_SEGREDO.sub("[oculto]", str(texto or "")).split())
    return limpo or None


__all__ = [
    "CAMPO_VIDEO_DESTAQUE", "PlanoVideo", "RELACAO_FALHOU", "RELACAO_INCLUIDA", "RELACAO_JA_PRESENTE", "RELACAO_NAO_TENTADA",
    "RELACAO_VIDEO", "VIDEO_SUBCAMPOS", "VideoDestaqueSubstituido", "YOUTUBE_WATCH", "compor_remocao", "compor_substituicao",
    "aplicar_relacao", "descricao_substituicao", "erro_vista", "link_youtube", "mensagem_vista", "na_relacao", "videos_anteriores", "youtube_id",
]
