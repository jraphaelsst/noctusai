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
from dataclasses import dataclass, replace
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
    #: `realinhar_video_destaque` only: what was out of step before the write (pt-BR, one item per difference).
    diferencas: tuple[str, ...] = ()
    #: The root `PUT /imoveis/detalhes` (VideoDestaque + note) was REFUSED by Vista's duplicity check while the relation (what the
    #: site shows) landed -- Vista's reason (ONE10520, 2026-12-16). None = the root write landed.
    raiz_erro: Optional[str] = None
    #: One pt-BR line per relation step, in the order run (add/promote first, then hide): what landed and what did not, e.g.
    #: "novo vídeo X incluído em destaque", "vídeo antigo 11458 não foi ocultado: <reason>". `relacao_erro` joins them on failure.
    relacao_passos: tuple[str, ...] = ()
    #: `relacao == falhou` but at least one step landed (e.g. the new video is featured, an old one could not be hidden).
    relacao_parcial: bool = False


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
    (`incluir`, a link) and the entry ids (`ImovelVideo.id_vista`, the entry's `Codigo`) to HIDE (`remover`). Built by `compor_substituicao` / `compor_remocao` from the
    CURRENT detalhes record -- pure, shared by `VistaClient` and `FakeVistaClient`."""

    campos: dict
    linha: str
    anteriores: tuple[str, ...] = ()
    incluir: Optional[str] = None
    remover: tuple[str, ...] = ()
    ja_presente: bool = False
    #: entry ids (`id_vista`) of the CURRENT video already in the relation but not featured/visible: promoted (`destacar_video_imovel`).
    destacar: tuple[str, ...] = ()
    #: `compor_realinhamento` only: what was out of step (pt-BR).
    diferencas: tuple[str, ...] = ()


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
    alvo = _alvo_relacao(relacao, novo_id, novo)
    return PlanoVideo({CAMPO_VIDEO_DESTAQUE: novo, campo_nota: texto}, linha, anteriores, incluir=alvo.incluir,
                      remover=alvo.remover, destacar=alvo.destacar, ja_presente=na_relacao(relacao, novo_id))


def _visivel(v: ImovelVideo) -> bool:
    """Shown on the site: `ExibirNoSite` not explicitly `Nao` (an unknown value counts as shown -- the safe side to hide)."""
    return v.exibir_no_site is not False


@dataclass(frozen=True)
class _AlvoRelacao:
    incluir: Optional[str]
    destacar: tuple[str, ...]
    remover: tuple[str, ...]
    #: other entries still featured or shown: `(id_vista, link, featured)`
    outras_visiveis: tuple[tuple[str, str, bool], ...]
    #: the current video's entry that exists but is not featured+shown: `(id_vista, featured, shown)`
    propria_apagada: Optional[tuple[str, bool, bool]]


def _alvo_relacao(relacao: Iterable[ImovelVideo], novo_id: str, novo: str) -> _AlvoRelacao:
    """The relation work that makes `novo` the ONLY featured+shown entry (owner 2026-12-15/16): add it when absent, promote an
    existing entry of it that is not featured+shown, demote+hide every OTHER entry still featured or shown (never deleted).
    Entries with no `Codigo` (`id_vista`) cannot be addressed by Vista's relation route (`codigo_video`) and are left out."""
    entradas = list(relacao)
    proprias = [v for v in entradas if youtube_id(v.video) == novo_id]
    incluir: Optional[str] = None
    destacar: tuple[str, ...] = ()
    propria_apagada: Optional[tuple[str, bool, bool]] = None
    if not proprias:
        incluir = novo
    elif not any(v.destaque and _visivel(v) for v in proprias):
        com_codigo = [v for v in proprias if v.id_vista]
        if com_codigo:
            v = com_codigo[0]
            destacar = (str(v.id_vista),)
            propria_apagada = (str(v.id_vista), v.destaque, _visivel(v))
        else:
            incluir = novo
    outras = tuple((str(v.id_vista), link_youtube(v.video) or str(v.video), v.destaque) for v in entradas
                   if v.id_vista and youtube_id(v.video) != novo_id and (v.destaque or _visivel(v)))
    return _AlvoRelacao(incluir, destacar, tuple(c for c, _, _ in outras), outras, propria_apagada)


def outros_videos(video_destaque: Any, relacao: Iterable[ImovelVideo], novo_id: str) -> tuple[str, ...]:
    """EVERY other video the listing holds (root field + every relation entry, shown or not), as links, de-duplicated, never
    the current one -- what a realignment names in the note."""
    vistos: set[str] = {novo_id}
    saida: list[str] = []
    for c in [video_destaque] + [v.video for v in relacao if v.video]:
        link = link_youtube(c)
        if not link:
            continue
        chave = youtube_id(link) or link
        if chave in vistos:
            continue
        vistos.add(chave)
        saida.append(link)
    return tuple(saida)


@dataclass(frozen=True)
class DiferencasVideo:
    """`diferencas_video` answered (read-only): `alinhado` = Vista is in step with the contract -- `VideoDestaque` holds the current
    link AND the relation's featured+shown entry is the current link AND no other entry is featured or shown. `diferencas` says
    what is not (pt-BR, empty when `alinhado`); `incluir` / `destacar` / `remover` / `campo_raiz` are the writes that fix it;
    `nao_anotados` the other links found that the note field does not mention yet (named by the realignment's note)."""

    alinhado: bool
    diferencas: tuple[str, ...] = ()
    campo_raiz: bool = False
    incluir: Optional[str] = None
    destacar: tuple[str, ...] = ()
    remover: tuple[str, ...] = ()
    nao_anotados: tuple[str, ...] = ()


def diferencas_video(atual: Mapping[str, Any], novo: str, *, campo_nota: str) -> DiferencasVideo:
    """Compare the CURRENT `/imoveis/detalhes` record (note, `VideoDestaque`, `Video` relation) with the full contract for `novo`."""
    novo_id = youtube_id(novo)
    if not novo_id:
        raise ValueError(f"diferencas_video needs a YouTube link, got {novo!r}")
    relacao = parse_imovel_videos(atual.get(RELACAO_VIDEO))
    raiz = atual.get(CAMPO_VIDEO_DESTAQUE)
    alvo = _alvo_relacao(relacao, novo_id, novo)
    diferencas: list[str] = []
    campo_raiz = youtube_id(raiz) != novo_id
    if campo_raiz:
        diferencas.append(f"VideoDestaque: {link_youtube(raiz) or 'vazio'} -> {novo}")
    if alvo.incluir:
        diferencas.append(f"lista de vídeos: {novo} ausente (será incluído em destaque)")
    if alvo.propria_apagada:
        codigo, destaque, visivel = alvo.propria_apagada
        estado = ", ".join(e for e, ok in (("sem destaque", not destaque), ("oculto no site", not visivel)) if ok)
        diferencas.append(f"lista de vídeos: {novo} {estado} (código {codigo} no Vista; será destacado)")
    for codigo, link, destaque in alvo.outras_visiveis:
        estado = "em destaque" if destaque else "visível no site"
        diferencas.append(f"lista de vídeos: vídeo antigo {link} {estado} (código {codigo} no Vista; será ocultado)")
    nota = str(atual.get(campo_nota) or "")
    nao_anotados = tuple(l for l in outros_videos(raiz, relacao, novo_id) if (youtube_id(l) or l) not in nota)
    if diferencas:
        diferencas.extend(f"{campo_nota}: anotar o vídeo antigo {l}" for l in nao_anotados)
    return DiferencasVideo(not diferencas, tuple(diferencas), campo_raiz, alvo.incluir, alvo.destacar, alvo.remover, nao_anotados)


def compor_realinhamento(
    atual: Mapping[str, Any], novo: str, *, campo_nota: str, fonte: str, canal: str, motivo: str, autor: str,
) -> Optional[PlanoVideo]:
    """Re-apply the WHOLE contract for `novo` when Vista is out of step (`diferencas_video`), else None (nothing to write).
    The root PUT carries `VideoDestaque` (re-set, idempotent) + a dated note: it names every other link not yet in the note
    (`vídeo antigo X substituído pelo novo vídeo N`) -- an old link already noted is never noted twice -- or, when none is left,
    says the video was re-applied (every Vista edit leaves a note, owner 2026-11-04). Then the relation work:
    add or promote the current one FIRST, then hide the others (`aplicar_relacao`)."""
    dif = diferencas_video(atual, novo, campo_nota=campo_nota)
    if dif.alinhado:
        return None
    if dif.nao_anotados:
        descricao = descricao_substituicao(dif.nao_anotados, novo)
    else:
        descricao = f"vídeo do YouTube {novo} reaplicado no Vista (VideoDestaque e lista de vídeos)"
    texto, linha = compor_nota(atual.get(campo_nota), descricao, fonte=fonte, canal=canal, motivo=motivo, autor=autor)
    return PlanoVideo({CAMPO_VIDEO_DESTAQUE: novo, campo_nota: texto}, linha, dif.nao_anotados, incluir=dif.incluir,
                      remover=dif.remover, destacar=dif.destacar, diferencas=dif.diferencas)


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
    remover = tuple(str(v.id_vista) for v in relacao if v.id_vista and youtube_id(v.video) == removido_id)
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
    destacar: Optional[Callable[[str, str], Awaitable[Any]]] = None,
) -> VideoDestaqueSubstituido:
    """The relation step AFTER the root PUT (shared by both adapters), in this order (owner 2026-12-16, ONE8048): ADD the
    new/restored video, PROMOTE an existing entry of the current video (`destacar`), and only then HIDE the others. Every step
    runs on its own -- a failure of one never skips the next (ONE8048 22:57 UTC: the hide raised first and the add never ran).
    Never raises: each step's outcome is a pt-BR line in `relacao_passos`; any failed step makes the outcome `falhou` with
    `relacao_erro` = every line (what landed and what did not, the client already redacted the key from Vista's body)."""
    passos: list[str] = []
    falhas = 0
    feitos = 0

    def _como(resultado: Any) -> str:
        detalhe = getattr(resultado, "detalhe", None)
        return f" ({detalhe})" if detalhe else ""

    async def _passo(ok_txt: str, falha_txt: str, escrever: Optional[Callable[[str, str], Awaitable[Any]]], alvo: str) -> None:
        nonlocal falhas, feitos
        try:
            if escrever is None:
                raise RuntimeError("aplicar_relacao: the plan promotes an entry but no `destacar` writer was given")
            resultado = await escrever(codigo, alvo)
        except Exception as exc:  # the next steps still run; the reason is recorded
            logger.warning("Vista Video relation step failed for %s (%s)", codigo, type(exc).__name__)
            falhas += 1
            passos.append(f"{falha_txt}: {erro_vista(exc)}")
            return
        feitos += 1
        passos.append(ok_txt + _como(resultado))

    if plano.incluir:
        vid = youtube_id(plano.incluir) or plano.incluir
        await _passo(f"novo vídeo {vid} incluído em destaque", f"novo vídeo {vid} não foi incluído", incluir, plano.incluir)
    for video_codigo in plano.destacar:
        await _passo(f"vídeo {video_codigo} destacado", f"vídeo {video_codigo} não foi destacado", destacar, video_codigo)
    for video_codigo in plano.remover:
        await _passo(f"vídeo antigo {video_codigo} ocultado", f"vídeo antigo {video_codigo} não foi ocultado", ocultar, video_codigo)
    if falhas:
        return VideoDestaqueSubstituido(plano.linha, plano.anteriores, RELACAO_FALHOU, "; ".join(passos)[:600], plano.diferencas,
                                        relacao_passos=tuple(passos), relacao_parcial=feitos > 0)
    relacao = RELACAO_INCLUIDA if feitos else (RELACAO_JA_PRESENTE if plano.ja_presente else RELACAO_NAO_TENTADA)
    return VideoDestaqueSubstituido(plano.linha, plano.anteriores, relacao, None, plano.diferencas, relacao_passos=tuple(passos))


_DUPLICIDADE_CODIGO = re.compile(r"""['"]?Codigo['"]?\s*[:=]\s*['"]?([A-Za-z]{1,6}\d{1,7})""")


def recusa_de_duplicidade(exc: BaseException) -> bool:
    """Vista's API refused a whole-record update for DUPLICITY (`A edição deste cadastro gera duplicidade ...`, a 4xx). The Vista
    UI saves the same record fine (ONE10520 vs the suspended CA0437, 2026-12-16): only the API runs that validation on every
    update and no documented parameter skips it (vista.md § 4.8) -- so it is reported, never forced."""
    status = getattr(exc, "status", None)
    texto = " ".join(str(x or "") for x in (getattr(exc, "body", None), getattr(exc, "message", None), exc))
    return isinstance(status, int) and 400 <= status < 500 and "duplicidade" in texto.lower()


def codigos_duplicados(texto: Any) -> tuple[str, ...]:
    """The records Vista names as the duplicate (`... {'Codigo': 'CA0437'}`), in order, de-duplicated."""
    vistos: list[str] = []
    for c in _DUPLICIDADE_CODIGO.findall(str(texto or "")):
        c = c.upper()
        if c not in vistos:
            vistos.append(c)
    return tuple(vistos)


async def gravar_video(
    codigo: str, plano: PlanoVideo, *, gravar_raiz: Callable[[str, PlanoVideo], Awaitable[Any]],
    incluir: Callable[[str, str], Awaitable[Any]], ocultar: Callable[[str, str], Awaitable[Any]],
    destacar: Optional[Callable[[str, str], Awaitable[Any]]] = None,
) -> VideoDestaqueSubstituido:
    """Both writes of a featured-video plan, INDEPENDENT of each other (shared by both adapters): the root PUT (`VideoDestaque` +
    note), then the relation (`aplicar_relacao`, `/imoveis/videos`, a separate resource). A DUPLICITY refusal of the root PUT
    does not skip the relation: when the relation lands -- wholly or in part (`relacao_parcial`) -- or already shows the video, the
    result carries `raiz_erro`; when no relation step landed, the root refusal is raised as before. Any other root failure raises
    (nothing else written)."""
    raiz_erro: Optional[str] = None
    erro_raiz: Optional[BaseException] = None
    try:
        await gravar_raiz(codigo, plano)
    except Exception as exc:
        if not recusa_de_duplicidade(exc):
            raise
        erro_raiz, raiz_erro = exc, erro_vista(exc)
        logger.warning("Vista root PUT of %s refused for duplicity; writing the Video relation anyway", codigo)
    feito = await aplicar_relacao(codigo, plano, incluir=incluir, ocultar=ocultar, destacar=destacar)
    if erro_raiz is None:
        return feito
    if feito.relacao == RELACAO_FALHOU and not feito.relacao_parcial:  # both refused: the root refusal is the outcome
        raise erro_raiz
    return replace(feito, nota="", raiz_erro=raiz_erro)


#: `realinhar_video_destaque` when Vista was already in step at the write-time read: nothing written.
JA_ALINHADO = VideoDestaqueSubstituido("", (), RELACAO_JA_PRESENTE, None, ())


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
    "CAMPO_VIDEO_DESTAQUE", "DiferencasVideo", "JA_ALINHADO", "PlanoVideo", "RELACAO_FALHOU", "RELACAO_INCLUIDA", "RELACAO_JA_PRESENTE", "RELACAO_NAO_TENTADA",
    "RELACAO_VIDEO", "VIDEO_SUBCAMPOS", "VideoDestaqueSubstituido", "YOUTUBE_WATCH", "compor_realinhamento", "compor_remocao", "compor_substituicao", "diferencas_video",
    "aplicar_relacao", "codigos_duplicados", "descricao_substituicao", "gravar_video", "recusa_de_duplicidade", "erro_vista", "link_youtube", "mensagem_vista", "na_relacao", "outros_videos", "videos_anteriores", "youtube_id",
]
