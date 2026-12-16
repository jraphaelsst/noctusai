"""Julia "Vídeos Prontos" -- the editor's WhatsApp group as an extra entry point to the EXISTING YouTube upload.

The editor posts, in the org's "Vídeos Prontos" group, a property code (`ONE10898`, `CA2411`, optionally
"(EXCLUSIVIDADE)") and the Drive folder with the finished videos -- code first, link first, or both in one message,
usually seconds apart, one submission at a time. This module pairs them and hands the folder to the youtube module:

  * `extrair` -- the PURE parser (the seed code scanner `PRODUCT_CODE_SCAN_PATTERN` + the one Drive-link scanner
    `gdrive_service.DRIVE_URL_SCAN_PATTERN`; a code is never read out of a URL).
  * intake (`receber`) -- every relevant message is stored ONCE as a dated row (`julia_videos_prontos_mensagens`,
    migration 431: UNIQUE per WhatsApp message id; `enviada_em` = the message's OWN time) and a pairing job
    (`julia_videos_prontos.parear`) is queued for when the sender's burst goes quiet
    (`julia_youtube_upload_wait_seconds`, 30 s).
  * pairing (`parear`, under a per-sender lock) -- the sender's unpaired messages in MESSAGE-TIME order
    (`parear_mensagens`, pure): a code and a folder pair only when adjacent and within `JANELA_PAR_S` of each other
    (the closer neighbour wins). A webhook replay after a line outage (arrival order scrambled, 2026-12-15) and the
    catch-up read of the group give the same pairs. A lone half its partner can still complete waits -- no "faltou"
    for it -- and closes `incompleto` only after the window.
  * conferência (`_conferir_pasta`, owner 2026-12-15) -- before anything is uploaded, the folder is LISTED (no download)
    and every video file name must carry the submission's code (and the folder name, when it names a code): a mismatch
    or a video naming no code -> `falhou` motivo `codigo_divergente`, nothing uploaded, the owner told expected vs
    found, nothing in the group. The YouTube fan-out repeats the check (`expected_product_code`).
  * processing (`executar`) -- `UploadService.queue_drive_folder_upload` with
  * remake replaces (owner 2026-11-28) -- a repeated code + folder is NOT refused: dedup is per FILE (the Drive file id
    + size, `upload_jobs.source_file_id`), and lives in the YouTube module. A file already published for the property is
    skipped (no YouTube duplicate); every file skipped -> `ja_publicado` (owner told "nada novo", nothing in the group).
    A NEW file (a re-edit) is uploaded and, ONLY once it is published, the property's previous published video(s) of
    the SAME kind are set private (`video_lifecycle.ProductVideoLifecycle.supersede_previous`; also the video the
    property field points at when no upload_jobs row covers it, e.g. imported from Vista) -- EXCEPT a video another
    property of the org still uses (another field row / another code's published upload): it stays public
    (`resultado=mantido_compartilhado`, with the count + example codes; owner 2026-11-28), and when that check cannot
    be made nothing is set private (`nao_verificado`). A refusal is recorded + evented (`video_pronto_substituido`,
    `resultado=recusado`), never raised. Then the FIRST published standard (16:9)
    video moves the property's YouTube field (S1 `imovel_video_youtube_service.definir`: replace + history + gated
    Vista write); Shorts never touch the field (but still supersede older Shorts).
  * correction (`corrigir`, `POST /api/julia/videos-prontos/{id}/corrigir`) -- a submission that published another
    property's videos: deleted from YouTube (set private + `motivo=escopo` when the channel grant cannot delete), its
    upload rows no longer count as published, the property field restored or cleared in SW and Vista (S1 `remover`),
    status `corrigida`; the sender's `incompleto` submissions of the same burst are released with it (`liberadas`) and
    every freed message is re-paired, the group read back too, so the right pairs go through the normal path; ONE
    owner notice for the whole correction.
  * catch-up (`recuperar_grupo`) -- after a line outage (the watchdog `julia_linha_vigia`) or on demand
    (`POST /api/julia/videos-prontos/recuperar-grupo`): the group's last 50 messages from WAHA, oldest first, through
    `receber` (idempotent by message id).
  * retry (`retry`) -- ONE automatic retry `julia_youtube_retry_delay_seconds` after a `parcial` / `falhou`: only the
    FAILED children are retried (`retry_failed_job` + `run_upload_job`), published ones are never re-uploaded. A manual
    retry (`POST /api/julia/videos-prontos/{id}/retry`) takes the same path. No second automatic retry.
  * outcomes -- the owner gets the scripted notification (`notification_kinds` `video_pronto_*`) for every outcome; the
    group gets ONE short pt-BR message only on a problem (never on success), through the outbound gate (`interno`).
    Every transition is a transition-log event (`julia_video_pronto_events`, migration 372) and a `julia_eventos` row.

Every collaborator is a constructor seam (Fake in tests): the repository, the job queue, the upload service factory,
the metadata resolver, the S1 property-field service, the YouTube video-lifecycle factory, the owner notifier, the group
sender and the event emitter.
"""
from __future__ import annotations

import asyncio
import contextlib
import inspect
import logging
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, AsyncIterator, Awaitable, Callable, Iterable, Optional, Protocol
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from noctusai_lib.domain.real_estate import PRODUCT_CODE_SCAN_PATTERN

from app.modules.youtube.services.upload import PUBLISHED_STATUSES
from app.modules.youtube.services.video_lifecycle import (
    RESULT_REFUSED as RESULTADO_RECUSADO, RESULT_SHARED as RESULTADO_COMPARTILHADO,
    RESULT_UNVERIFIED as RESULTADO_NAO_VERIFICADO,
)
from app.services import gdrive_service
from app.services.identidade_mascara import ref as ref_log
from app.services.imovel_video_youtube_service import ImovelVideoYoutube, build_imovel_video_youtube_service

logger = logging.getLogger(__name__)

SCHEMA = "social_wiring"
T_CONFIG = "julia_videos_prontos_config"
T_SUBMISSOES = "julia_videos_prontos_submissoes"
#: every relevant group message, dated by its OWN timestamp (migration 431): the pairing input
T_MENSAGENS = "julia_videos_prontos_mensagens"
T_UPLOAD_JOBS = "upload_jobs"

JOB_PROCESSAR = "julia_videos_prontos.processar"
JOB_RETRY = "julia_videos_prontos.retry"
#: a slot closed early (a different property arrived) is claimed at once and its upload runs as this job
JOB_EXECUTAR = "julia_videos_prontos.executar"
#: pair a sender's waiting messages once their burst is quiet (one job per message read; the job decides)
JOB_PAREAR = "julia_videos_prontos.parear"
#: read the group back from WAHA after a line outage (the messages WAHA never replays to the webhook)
JOB_RECUPERAR_GRUPO = "julia_videos_prontos.recuperar_grupo"
JOB_TYPES: tuple[str, ...] = (JOB_PROCESSAR, JOB_RETRY, JOB_EXECUTAR, JOB_PAREAR, JOB_RECUPERAR_GRUPO)

#: How a message reached SW: the live webhook (also WAHA's own replay after a reconnect) or the catch-up read.
ORIGEM_WEBHOOK, ORIGEM_RECUPERACAO = "webhook", "recuperacao"
#: A code and a folder pair only when their MESSAGE times are at most this far apart (and adjacent, `parear_mensagens`).
JANELA_PAR_S = 10 * 60

AGUARDANDO, INCOMPLETO, PROCESSANDO = "aguardando", "incompleto", "processando"
CONCLUIDO, PARCIAL, FALHOU, SEM_VIDEOS = "concluido", "parcial", "falhou", "no_videos_found"
#: every file of the folder was already published for the property: nothing uploaded (owner 2026-11-28)
JA_PUBLICADO = "ja_publicado"
#: the submission was undone by `corrigir` (its videos deleted / set private, the property field restored), migration 431
CORRIGIDA = "corrigida"
STATUS: frozenset[str] = frozenset({AGUARDANDO, INCOMPLETO, PROCESSANDO, CONCLUIDO, PARCIAL, FALHOU, SEM_VIDEOS,
                                    JA_PUBLICADO, CORRIGIDA})
CORRIGIVEIS: frozenset[str] = frozenset({CONCLUIDO, PARCIAL, FALHOU, INCOMPLETO, SEM_VIDEOS, JA_PUBLICADO})
MOTIVO_CORRECAO = "Correção de submissão do grupo Vídeos Prontos (vídeos de outro imóvel)"
#: OAuth scopes that allow `videos.delete` (`youtube.upload` alone does not)
ESCOPOS_APAGAR: frozenset[str] = frozenset({"https://www.googleapis.com/auth/youtube",
                                            "https://www.googleapis.com/auth/youtube.force-ssl"})
RETENTAVEIS: frozenset[str] = frozenset({PARCIAL, FALHOU})
#: `corrigir` releases, with the corrected submission, every `incompleto` of the SAME chat + sender from the same burst
#: (2026-12-16): created within this of it, or holding a message sent within this of one of its messages
JANELA_IRMAS_S = JANELA_PAR_S
#: the owner notice's times (the editor's clock)
FUSO = ZoneInfo("America/Sao_Paulo")

#: Closed failure reason codes (`motivo`); the human text is `ERROS[motivo]`.
MOTIVO_FALTOU_CODIGO = "faltou_codigo"
MOTIVO_FALTOU_LINK = "faltou_link"
MOTIVO_JA_PUBLICADO = "ja_publicado"
MOTIVO_PASTA_VAZIA = "pasta_vazia"
MOTIVO_PASTA_INACESSIVEL = "pasta_inacessivel"
MOTIVO_IMOVEL_NAO_ENCONTRADO = "imovel_nao_encontrado"
MOTIVO_CATALOGO_INDISPONIVEL = "catalogo_indisponivel"
MOTIVO_YOUTUBE_INDISPONIVEL = "youtube_indisponivel"
MOTIVO_UPLOAD_FALHOU = "upload_falhou"
MOTIVO_ERRO_INTERNO = "erro_interno"
MOTIVO_UPLOAD_INTERROMPIDO = "upload_interrompido"
#: the folder's video file names carry ANOTHER property's code (2026-12-15: ONE11120's videos published as ONE11066)
MOTIVO_CODIGO_DIVERGENTE = "codigo_divergente"
#: never retried automatically (the same folder fails the same way): a human re-posts the right code + folder
MOTIVOS_SEM_RETRY: frozenset[str] = frozenset({MOTIVO_CODIGO_DIVERGENTE})
ERROS: dict[str, str] = {
    MOTIVO_FALTOU_CODIGO: "faltou o código do imóvel",
    MOTIVO_FALTOU_LINK: "faltou o link da pasta do Drive",
    MOTIVO_JA_PUBLICADO: "todos os arquivos da pasta já estão publicados no YouTube para este imóvel",
    MOTIVO_PASTA_VAZIA: "a pasta do Drive não tem vídeos (ou não está compartilhada com qualquer pessoa com o link)",
    MOTIVO_PASTA_INACESSIVEL: "não foi possível abrir a pasta do Drive (confira o compartilhamento)",
    MOTIVO_IMOVEL_NAO_ENCONTRADO: "o código não existe no cadastro de imóveis",
    MOTIVO_CATALOGO_INDISPONIVEL: "o cadastro de imóveis não respondeu",
    MOTIVO_YOUTUBE_INDISPONIVEL: "o YouTube da organização não está conectado/configurado",
    MOTIVO_UPLOAD_FALHOU: "o envio ao YouTube falhou",
    MOTIVO_ERRO_INTERNO: "erro interno ao processar",
    MOTIVO_UPLOAD_INTERROMPIDO: "o envio foi interrompido por um reinício do servidor",
    MOTIVO_CODIGO_DIVERGENTE: "os arquivos da pasta são de outro imóvel (o nome dos vídeos traz outro código)",
}

#: `upload_jobs.status` values a child never leaves on its own.
TERMINAIS_UPLOAD: frozenset[str] = PUBLISHED_STATUSES | {"failed"}
#: A submission `processando` with NO batch yet (the folder fan-out) is judged interrupted after this quiet period.
PARADA_SEM_LOTE_S = 30 * 60
#: The columns of a batch's `upload_jobs` rows (the aggregate + the per-video progress of `ultima`).
COLUNAS_LOTE = ("id,status,youtube_video_id,target_format,file_name,title,created_at,error_message,stage,"
                "progress_percent,eta_seconds,queue_position,progress_at,stage_started_at,throughput_bps,"
                "stage_bytes_done,stage_bytes_total,worker_instance")

#: `upload_jobs.status` values that mean the video is on YouTube (the YouTube module's own set).
PUBLICADOS: frozenset[str] = PUBLISHED_STATUSES
#: The property-field rule: only a standard (16:9) upload fills it -- Shorts never do.
FORMATO_PADRAO = "youtube"

ORIGEM_JULIA = "julia"
MOTIVO_CAMPO_IMOVEL = "Vídeo publicado via grupo Vídeos Prontos ONE (Julia)"

_EXCLUSIVIDADE_RE = re.compile(r"\bexclusividade\b", re.IGNORECASE)


# ─── parser (pure) ──────────────────────────────────────────────────────────
@dataclass(frozen=True)
class Extracao:
    """What one message brings: the first property code, the first Drive FOLDER link, the exclusivity mark."""

    codigo: Optional[str] = None
    drive_folder_url: Optional[str] = None
    drive_folder_id: Optional[str] = None
    exclusividade: bool = False

    @property
    def relevante(self) -> bool:
        """Only a code or a folder link touches a submission (a chat line, an emoji, a file link: ignored)."""
        return bool(self.codigo or self.drive_folder_id)


def extrair(texto: str) -> Extracao:
    """Parse one group message. The Drive links are cut out BEFORE the code scan -- a folder id like
    `1aB-XYZ12345-...` would otherwise read as the code `XYZ12345`. Only a FOLDER link counts (`parse_folder_id`)."""
    texto = texto or ""
    url = folder_id = None
    for m in gdrive_service.DRIVE_URL_SCAN_PATTERN.finditer(texto):
        candidato = m.group(0).rstrip(").,;!>]")
        try:
            folder_id = gdrive_service.parse_folder_id(candidato)
        except gdrive_service.InvalidDriveURL:
            continue
        url = candidato
        break
    sem_links = gdrive_service.DRIVE_URL_SCAN_PATTERN.sub(" ", texto)
    m_codigo = PRODUCT_CODE_SCAN_PATTERN.search(sem_links)
    return Extracao(
        codigo=m_codigo.group(0).upper() if m_codigo else None,
        drive_folder_url=url,
        drive_folder_id=folder_id,
        exclusividade=bool(_EXCLUSIVIDADE_RE.search(sem_links)),
    )


# ─── pairing (pure): by MESSAGE time, never by arrival order ────────────────
def _quando(valor: Any) -> datetime:
    if isinstance(valor, datetime):
        return valor if valor.tzinfo else valor.replace(tzinfo=timezone.utc)
    return datetime.fromisoformat(str(valor).replace("Z", "+00:00"))


def epoch_para_datetime(valor: Any) -> Optional[datetime]:
    """A WAHA `timestamp` (seconds or milliseconds) as an aware datetime; None when absent / unreadable."""
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        return None
    if numero <= 0:
        return None
    return datetime.fromtimestamp(numero / 1000.0 if numero > 1e11 else numero, tz=timezone.utc)


@dataclass(frozen=True)
class Mensagem:
    """One stored group message (`julia_videos_prontos_mensagens`)."""

    id: str
    mensagem_id: str
    enviada_em: datetime
    recebida_em: datetime
    codigo: Optional[str] = None
    drive_folder_url: Optional[str] = None
    drive_folder_id: Optional[str] = None
    exclusividade: bool = False

    @classmethod
    def da_linha(cls, row: dict) -> "Mensagem":
        return cls(id=str(row["id"]), mensagem_id=str(row["mensagem_id"]), enviada_em=_quando(row["enviada_em"]),
                   recebida_em=_quando(row["recebida_em"]), codigo=row.get("codigo"),
                   drive_folder_url=row.get("drive_folder_url"), drive_folder_id=row.get("drive_folder_id"),
                   exclusividade=bool(row.get("exclusividade")))

    @property
    def completa(self) -> bool:
        return bool(self.codigo and self.drive_folder_id)


@dataclass
class Par:
    """What `parear_mensagens` makes of a run of messages: a complete (code, folder) or a lone half."""

    mensagens: list[Mensagem]

    @property
    def codigo(self) -> Optional[str]:
        return next((m.codigo for m in self.mensagens if m.codigo), None)

    @property
    def pasta(self) -> Optional[Mensagem]:
        return next((m for m in self.mensagens if m.drive_folder_id), None)

    @property
    def completo(self) -> bool:
        return bool(self.codigo and self.pasta)

    @property
    def exclusividade(self) -> bool:
        return any(m.exclusividade for m in self.mensagens)

    @property
    def ultima_em(self) -> datetime:
        return max(m.enviada_em for m in self.mensagens)


def _so_codigo(m: Mensagem) -> bool:
    return bool(m.codigo) and not m.drive_folder_id


def _so_pasta(m: Mensagem) -> bool:
    return bool(m.drive_folder_id) and not m.codigo


def _complementa(a: Mensagem, b: Mensagem) -> bool:
    return (_so_codigo(a) and _so_pasta(b)) or (_so_pasta(a) and _so_codigo(b))


def _repete(a: Mensagem, b: Mensagem) -> bool:
    """The editor posted the same half twice (the same code, or the same folder): one half, not two."""
    return ((_so_codigo(a) and _so_codigo(b) and a.codigo == b.codigo)
            or (_so_pasta(a) and _so_pasta(b) and a.drive_folder_id == b.drive_folder_id))


def _gap(a: Mensagem, b: Mensagem) -> float:
    return abs((b.enviada_em - a.enviada_em).total_seconds())


def parear_mensagens(mensagens: Iterable[Mensagem], janela_s: float = JANELA_PAR_S) -> list[Par]:
    """Pair ONE sender's messages in MESSAGE-time order (WAHA `timestamp`), never in arrival order -- the order a
    reconnect replay or the catch-up read delivers them in is irrelevant (2026-12-15: a replay burst paired
    ONE11066 with ONE11120's folder).

    A code and a folder pair only when they are ADJACENT in message time (no other code / folder of the sender lies
    between them) and at most `janela_s` apart; a message carrying both is its own pair; a repeat of the same half is
    absorbed. When the middle message could pair either way, it pairs with the CLOSER neighbour. Everything else is
    a lone half (the caller decides whether it can still be completed)."""
    ordenadas = sorted(mensagens, key=lambda m: (m.enviada_em, m.mensagem_id))
    pares: list[Par] = []
    n, i = len(ordenadas), 0

    def _absorver(grupo: list[Mensagem], j: int) -> int:
        while j < n and _repete(ordenadas[j], grupo[-1]):
            grupo.append(ordenadas[j])
            j += 1
        return j

    while i < n:
        grupo = [ordenadas[i]]
        if ordenadas[i].completa:
            pares.append(Par(grupo))
            i += 1
            continue
        j = _absorver(grupo, i + 1)
        if j < n and _complementa(grupo[-1], ordenadas[j]) and _gap(grupo[-1], ordenadas[j]) <= janela_s:
            par = ordenadas[j]
            rival = ordenadas[j + 1] if j + 1 < n else None
            if (rival is not None and _complementa(par, rival) and not _repete(rival, grupo[-1])
                    and _gap(par, rival) < _gap(grupo[-1], par)):
                pares.append(Par(grupo))  # its neighbour belongs with the closer message on its other side
                i = j
                continue
            grupo.append(par)
            j = _absorver(grupo, j + 1)
        pares.append(Par(grupo))
        i = j
    return pares


# ─── ports ──────────────────────────────────────────────────────────────────
class SubmissoesRepo(Protocol):
    def config_ativa(self, connection_id: Any, chat_id: str) -> Optional[dict]: ...
    def config_da_org(self, org_id: Any) -> Optional[dict]: ...
    def aberta(self, org_id: Any, chat_id: str, remetente: str) -> Optional[dict]: ...
    def mensagem_ja_vista(self, org_id: Any, chat_id: str, mensagem_id: str) -> bool: ...
    def obter(self, submissao_id: Any) -> Optional[dict]: ...
    def criar(self, org_id: Any, row: dict) -> Optional[dict]: ...
    def registrar_mensagem(self, org_id: Any, row: dict) -> Optional[dict]: ...  # None = already stored (UNIQUE)
    def anular_jobs(self, job_ids: list[str], motivo: str) -> None: ...  # a corrected submission's uploads: no longer "published"
    def mensagens_livres(self, org_id: Any, chat_id: str, remetente: str) -> list[dict]: ...
    def mensagens_da_submissao(self, submissao_id: Any) -> list[dict]: ...
    def liberar_mensagens(self, submissao_id: Any) -> int: ...
    def incompletas(self, org_id: Any, chat_id: str, remetente: str) -> list[dict]: ...
    def vincular_mensagens(self, ids: list[str], submissao_id: Any) -> int: ...  # only still-free rows; count linked
    def atualizar(self, submissao_id: Any, campos: dict) -> None: ...
    def transicionar(self, org_id: Any, submissao_id: Any, *, de: str, para: str, evento: str, dados: dict,
                     ator_id: Optional[str] = None) -> bool: ...
    def jobs_do_lote(self, batch_id: Any) -> list[dict]: ...
    def listar(self, org_id: Any, limite: int) -> list[dict]: ...
    def processando(self) -> list[dict]: ...


class UploadPort(Protocol):
    """The slice of `UploadService` this intake drives (never re-implemented)."""

    def queue_drive_folder_upload(self, *, org_id: UUID, created_by: Optional[UUID], metadata: Any,
                                  drive_folder_url: str, skip_published_for_product: bool = False,
                                  expected_product_code: Optional[str] = None) -> Any: ...
    def run_upload_job(self, *, job_id: UUID) -> None: ...
    def retry_failed_job(self, *, job_id: UUID, org_id: UUID) -> dict: ...
    def fail_interrupted_job(self, *, job_id: UUID) -> bool: ...


class ImovelVideoPort(Protocol):
    """S1's contract (`app.services.imovel_video_youtube_service`): read / set the property's YouTube video."""

    def obter(self, org_id: Any, codigo: str) -> Optional[ImovelVideoYoutube]: ...
    def remover(self, org_id: Any, codigo: str, *, motivo: str, definido_por: Any = None) -> Any: ...
    def definir(self, org_id: Any, codigo: str, *, youtube_video_id: str, origem: str, motivo: str,
                upload_job_id: Any, kind: Optional[str] = None) -> Any: ...


class CicloVideoPort(Protocol):
    """The YouTube module's property-video lifecycle (`video_lifecycle.ProductVideoLifecycle`)."""

    def supersede_previous(self, *, product_code: str, new_jobs: Any, extra_video_ids: Iterable[str] = ()) -> list[Any]: ...


class JobsPort(Protocol):
    async def enqueue(self, *, type: str, payload: dict, max_retries: int = 3, scheduled_for: Optional[datetime] = None,
                      dedupe_key: Optional[str] = None) -> Any: ...


Notificar = Callable[[Any, str, str, str], Awaitable[Any]]  # (org_id, kind, assunto, texto)
EnviarGrupo = Callable[[Any, Any, str, str], Awaitable[Optional[str]]]  # (org_id, connection_id, chat_id, texto) -> erro
Emitir = Callable[[Any, str, dict], Any]  # (org_id, tipo, payload)
ResolverMetadados = Callable[[Any, str, str], Any]  # (org_id, codigo, privacy_status) -> UploadMetadata
#: an exclusive section per key: `async with trava(chave) as livre` (False = someone else holds it)
Trava = Callable[[str], contextlib.AbstractAsyncContextManager]
#: the group's stored messages from WAHA, raw: (org_id, connection_id, chat_id, limite) -> [message dicts]
LerGrupo = Callable[[Any, Any, str, int], Awaitable[list]]


def _agora() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat()


def _url_video(video_id: str, target_format: Optional[str]) -> str:
    return f"https://youtube.com/shorts/{video_id}" if target_format == "shorts" else f"https://youtu.be/{video_id}"


def _causas(exc: BaseException) -> Iterable[BaseException]:
    seen: set[int] = set()
    atual: Optional[BaseException] = exc
    while atual is not None and id(atual) not in seen:
        seen.add(id(atual))
        yield atual
        atual = atual.__cause__ or atual.__context__


@dataclass
class Resultado:
    """The aggregate of one batch, from `upload_jobs` (the row is the truth, never the call stack)."""

    publicados: list[dict] = field(default_factory=list)
    falhos: list[dict] = field(default_factory=list)

    @property
    def status(self) -> str:
        if self.publicados and not self.falhos:
            return CONCLUIDO
        return PARCIAL if self.publicados else FALHOU


def agregar(jobs: list[dict]) -> Resultado:
    r = Resultado()
    for job in jobs:
        (r.publicados if job.get("status") in PUBLICADOS and job.get("youtube_video_id") else r.falhos).append(job)
    return r


# ─── the service ────────────────────────────────────────────────────────────
class JuliaVideosProntosService:
    def __init__(
        self,
        *,
        repo: SubmissoesRepo,
        jobs: JobsPort,
        upload_factory: Callable[[], UploadPort],
        resolver_metadados: ResolverMetadados,
        imovel_video_factory: Callable[[], ImovelVideoPort],
        ciclo_video_factory: Callable[[Any], CicloVideoPort],
        notificar: Notificar,
        enviar_grupo: EnviarGrupo,
        emitir: Emitir,
        wait_seconds: float,
        retry_delay_seconds: float,
        agora: Callable[[], datetime] = _agora,
        job_vivo: Optional[Callable[[dict], bool]] = None,
        trava: Optional[Trava] = None,
        ler_grupo: Optional[LerGrupo] = None,
        listar_pasta: Optional[Callable[[str], Any]] = None,
        youtube_factory: Optional[Callable[[Any], Any]] = None,
        janela_par_s: float = JANELA_PAR_S,
        garantir_catalogo: Optional[Callable[[Any, str], Awaitable[bool]]] = None,
    ) -> None:
        self.repo = repo
        self.jobs = jobs
        self._upload_factory = upload_factory
        self._resolver = resolver_metadados
        # A code missing from our catalog (an unpublished/pending listing `/imoveis/listar` never returns) is fetched on demand
        # before giving up with `imovel_nao_encontrado` (ONE11120, 2026-12-16). None = no on-demand fetch.
        self._garantir_catalogo = garantir_catalogo
        self._imovel_video_factory = imovel_video_factory
        self._ciclo_video_factory = ciclo_video_factory
        self._notificar = notificar
        self._enviar_grupo = enviar_grupo
        self._emitir = emitir
        self.wait_seconds = float(wait_seconds)
        self.retry_delay_seconds = float(retry_delay_seconds)
        self._agora = agora
        # Is this in-flight `upload_jobs` row still owned by a live process? (default: its instance key in Redis)
        self._job_vivo = job_vivo or _job_vivo_padrao
        # one pairing at a time per (org, chat, sender): the replay burst delivers several messages in the same second
        self._trava = trava or _trava_redis
        # the catch-up read of the group (WAHA's stored messages, newest last N)
        self._ler_grupo = ler_grupo or ler_grupo_waha
        # the pre-upload conferência: list the folder (no download) -> `gdrive_service.ListagemPasta`
        self._listar_pasta = listar_pasta or listar_pasta_drive
        # `corrigir`: the org's YouTube (delete / private / granted scopes)
        self._youtube_factory = youtube_factory or _youtube_da_org
        self.janela_par_s = float(janela_par_s)

    # ── intake + pairing ───────────────────────────────────────────────────
    async def receber(self, *, org_id: Any, connection_id: Any, chat_id: str, remetente: str,
                      mensagem_id: Optional[str], texto: str, enviada_em: Optional[datetime] = None,
                      origem: str = ORIGEM_WEBHOOK) -> str:
        """One group message (the webhook, WAHA's reconnect replay, or the catch-up read -- the SAME path). It is
        STORED with its own time (`enviada_em`, WAHA `timestamp`) and a pairing job is queued; nothing is paired here.
        Returns: ignorada | duplicada | registrada."""
        ext = extrair(texto)
        if not ext.relevante:
            return "ignorada"
        agora = self._agora()
        mid = (mensagem_id or "").strip() or f"sem-id:{uuid4()}"
        # a message that built a submission before migration 431 lives only in its `ids_mensagens`
        if self.repo.mensagem_ja_vista(org_id, chat_id, mid):
            return "duplicada"
        quando = enviada_em or agora
        row = self.repo.registrar_mensagem(org_id, {
            "connection_id": str(connection_id) if connection_id else None, "chat_id": chat_id, "remetente": remetente,
            "mensagem_id": mid, "enviada_em": _iso(quando), "recebida_em": _iso(agora), "origem": origem,
            "codigo": ext.codigo, "drive_folder_url": ext.drive_folder_url, "drive_folder_id": ext.drive_folder_id,
            "exclusividade": ext.exclusividade,
        })
        if row is None:
            return "duplicada"
        self._emitir(org_id, "video_pronto_recebido", {
            "mensagem": str(row.get("id")), "codigo": ext.codigo, "pasta": bool(ext.drive_folder_id), "origem": origem,
            "atraso_s": max(0, int((agora - quando).total_seconds()))})
        await self._agendar_pareamento(org_id, connection_id, chat_id, remetente,
                                       quando=agora + timedelta(seconds=self.wait_seconds), chave=f"vp:par:{row['id']}")
        return "registrada"

    async def _agendar_pareamento(self, org_id: Any, connection_id: Any, chat_id: str, remetente: str, *,
                                  quando: datetime, chave: str) -> None:
        await self.jobs.enqueue(
            type=JOB_PAREAR, scheduled_for=quando, dedupe_key=chave,
            payload={"org_id": str(org_id), "connection_id": str(connection_id) if connection_id else None,
                     "chat_id": chat_id, "remetente": remetente},
        )

    async def parear(self, org_id: Any, connection_id: Any, chat_id: str, remetente: str) -> list[str]:
        """`JOB_PAREAR`: pair the sender's waiting messages once its burst is QUIET (no message read in the last
        `wait_seconds`). Pairs by message time (`parear_mensagens`); every pair becomes a submission that is claimed
        at once (upload as `JOB_EXECUTAR`). A lone half its partner can still complete (sent or read within the
        pairing window) WAITS -- no "faltou ..." for it yet; once the window is over it closes `incompleto`."""
        async with self._trava(f"vp:par:{org_id}:{chat_id}:{remetente}") as livre:
            if not livre:  # another pairing of the same sender is running: look again after the window
                agora = self._agora()
                await self._agendar_pareamento(org_id, connection_id, chat_id, remetente,
                                               quando=agora + timedelta(seconds=self.wait_seconds),
                                               chave=f"vp:par:{org_id}:{remetente}:{int(agora.timestamp())}")
                return ["ocupado"]
            return await self._parear(org_id, connection_id, chat_id, remetente)

    async def _parear(self, org_id: Any, connection_id: Any, chat_id: str, remetente: str) -> list[str]:
        saidas: list[str] = []
        agora = self._agora()
        aberta = self.repo.aberta(org_id, chat_id, remetente)
        if aberta is not None:  # a slot of the image before 431, or a pairing that died between create and claim
            if _quando(aberta.get("due_at") or _iso(agora)) > agora:
                return ["aguardando"]
            saidas.append(await self._despachar(aberta))
        msgs = [Mensagem.da_linha(r) for r in self.repo.mensagens_livres(org_id, chat_id, remetente)]
        if not msgs:
            return saidas
        if max(m.recebida_em for m in msgs) + timedelta(seconds=self.wait_seconds) > agora:
            return [*saidas, "aguardando"]  # the burst is still arriving: the job of its newest message decides
        pares = parear_mensagens(msgs, self.janela_par_s)
        conexao = connection_id or (self.repo.config_da_org(org_id) or {}).get("connection_id")
        for par in pares:
            # a lone half its partner can still complete waits (no "faltou ..." yet): sent OR read within the window --
            # a replay / catch-up may still be delivering the rest of the burst
            visto = max(max(m.enviada_em, m.recebida_em) for m in par.mensagens)
            if not par.completo and visto + timedelta(seconds=self.janela_par_s) > agora:
                prazo = visto + timedelta(seconds=self.janela_par_s + 1)
                await self._agendar_pareamento(org_id, conexao, chat_id, remetente, quando=max(prazo, agora),
                                               chave=f"vp:par:{par.mensagens[-1].id}:prazo")
                saidas.append("aguardando_par")
                continue
            pasta = par.pasta
            primeira = par.mensagens[0]
            row = self.repo.criar(org_id, {
                "connection_id": str(conexao) if conexao else None, "chat_id": chat_id, "remetente": remetente,
                "codigo": par.codigo,
                "drive_folder_url": pasta.drive_folder_url if pasta else None,
                "drive_folder_id": pasta.drive_folder_id if pasta else None,
                "exclusividade": par.exclusividade, "status": AGUARDANDO, "versao": 1, "due_at": _iso(agora),
                "ids_mensagens": [m.mensagem_id for m in par.mensagens],
            })
            if row is None:
                saidas.append("concorrencia")
                break
            ligadas = self.repo.vincular_mensagens([m.id for m in par.mensagens], row["id"])
            if ligadas != len(par.mensagens):
                logger.error("videos prontos: pairing linked %d of %d message(s) submissao=%s", ligadas,
                             len(par.mensagens), row["id"])
                self._emitir(org_id, "acao_falhou", {"acao": "video_pronto_parear", "motivo": "concorrencia",
                                                     "submissao_id": str(row["id"])})
            self._evento(org_id, "video_pronto_pareado", row, mensagens=len(par.mensagens),
                         intervalo_s=int((par.ultima_em - primeira.enviada_em).total_seconds()))
            saidas.append(await self._despachar(row))
        return saidas

    async def _despachar(self, row: dict) -> str:
        """Leave `aguardando` (incomplete -> `incompleto` now; else `processando`) and run the upload as a job --
        never inline on the pairing path."""
        claimed = await self._reivindicar(row)
        if not isinstance(claimed, dict):
            return claimed
        await self.jobs.enqueue(type=JOB_EXECUTAR, payload={"submissao_id": str(claimed["id"])},
                                scheduled_for=self._agora(), dedupe_key=f"vp:{claimed['id']}:x")
        return PROCESSANDO

    # ── correction of a mis-attributed submission (owner 2026-12-15) ────────
    async def corrigir(self, org_id: Any, submissao_id: Any, *, ator_id: Optional[str], recuperar: bool = True) -> dict:
        """Undo a submission whose videos belong to ANOTHER property: (a) every video it published is DELETED from
        YouTube (`videos.delete`) -- when the channel token lacks a delete scope (`ESCOPOS_APAGAR`; `youtube.upload`
        alone cannot) or the delete fails, the video is set PRIVATE instead and reported `apagado=false` with the
        reason (`escopo` / `erro:<Classe>`), never silently; its `upload_jobs` rows stop counting as published (a
        re-post of the right folder is never skipped as `ja_publicado`); (b) the property field it set is restored to
        the previous video or cleared when there was none -- S1's `remover`, in SW AND Vista, its Vista outcome
        recorded; (c) the submission moves to `corrigida` (transition event + `video_pronto_corrigido`) and its WhatsApp messages stop counting as read;
        (d) `recuperar`: every `incompleto` submission of the SAME chat + sender from the same burst (`_irmas`) is
        released too -- moved to `corrigida` by the same transition, nothing else to undo (it published nothing) --
        and the messages of all of them are freed, so the re-pairing sees every half together (2026-12-16: correcting
        only the wrong pair freed C66 + L20, 2.7 h apart, while L66 and C20 stayed locked in two `incompleto`
        submissions); then the group catch-up is queued (pre-431 messages live only in `ids_mensagens`) plus a pairing
        of the sender after the burst delay (the freed rows of migration 431's table). Released ids -> `liberadas`.
        ONE owner notice for the whole correction. Raises `SubmissaoNaoEncontrada` / `CorrecaoRecusada`."""
        row = self.repo.obter(submissao_id)
        if row is None or str(row.get("org_id")) != str(org_id):
            raise SubmissaoNaoEncontrada(submissao_id)
        if row.get("status") not in CORRIGIVEIS:
            raise CorrecaoRecusada("status_nao_corrigivel", row.get("status"))
        jobs = self.repo.jobs_do_lote(row["batch_id"]) if row.get("batch_id") else []
        publicados = [j for j in jobs if j.get("status") in PUBLICADOS and j.get("youtube_video_id")]
        videos = await self._apagar_videos(org_id, publicados) if publicados else []
        if publicados:
            self.repo.anular_jobs([str(j["id"]) for j in publicados],
                                  "corrigido: conteúdo de outro imóvel (submissão do grupo Vídeos Prontos corrigida)")
        campo = await self._desfazer_campo(row, ator_id=ator_id)
        apagados = sum(1 for v in videos if v["apagado"])
        privados = sum(1 for v in videos if not v["apagado"] and v.get("privado"))
        escopo = any(v.get("motivo") == "escopo" for v in videos)
        dados = {"apagados": apagados, "privados": privados, "falhas": len(videos) - apagados - privados,
                 "escopo_insuficiente": escopo, "campo": campo.get("acao"), "status_anterior": row["status"]}
        if not self.repo.transicionar(org_id, row["id"], de=row["status"], para=CORRIGIDA, evento="corrigida",
                                      dados=dados, ator_id=ator_id):
            raise CorrecaoRecusada("estado_mudou", row.get("status"))
        self._evento(org_id, "video_pronto_corrigido", row, **dados)
        mensagens = {str(row["id"]): self._mensagens_de(row)}
        liberadas: list[dict] = []
        agendada = False
        if recuperar:
            for irma in self._irmas(row, mensagens[str(row["id"])]):
                if self.repo.transicionar(org_id, irma["id"], de=INCOMPLETO, para=CORRIGIDA, evento="corrigida",
                                          dados={"status_anterior": INCOMPLETO, "liberada_por": str(row["id"])},
                                          ator_id=ator_id):
                    self._evento(org_id, "video_pronto_corrigido", irma, status_anterior=INCOMPLETO,
                                 liberada_por=str(row["id"]))
                    liberadas.append(irma)
                    mensagens[str(irma["id"])] = self._mensagens_de(irma)  # before they are freed: the notice times
            for r in (row, *liberadas):
                self.repo.liberar_mensagens(r["id"])
            agendada = await self.jobs.enqueue(type=JOB_RECUPERAR_GRUPO, payload={"org_id": str(org_id), "motivo": "correcao"},
                                               scheduled_for=self._agora(), dedupe_key=f"vp:rec:corr:{row['id']}") is not None
            # the freed rows of 431's table are already stored: the catch-up's `receber` sees them as duplicates and
            # queues nothing, so the sender's pairing is queued here (after the burst delay: the catch-up lands first)
            await self._agendar_pareamento(org_id, row.get("connection_id"), row["chat_id"], row["remetente"],
                                           quando=self._agora() + timedelta(seconds=self.wait_seconds),
                                           chave=f"vp:par:corr:{row['id']}")
        await self._avisar_correcao(row, videos, campo, escopo, liberadas=liberadas, mensagens=mensagens,
                                    repareia=agendada)
        return {"submissao_id": str(row["id"]), "status": CORRIGIDA, "videos": videos, "apagados": apagados,
                "privados": privados, "escopo_insuficiente": escopo, "campo": campo, "recuperacao_agendada": agendada,
                "liberadas": [str(r["id"]) for r in liberadas]}

    def _mensagens_de(self, row: dict) -> list[Mensagem]:
        try:
            return [Mensagem.da_linha(m) for m in self.repo.mensagens_da_submissao(row["id"])]
        except Exception as exc:  # only the notice times + the message-time rule lose precision
            logger.warning("videos prontos: messages of submissao=%s unreadable (%s)", row.get("id"), type(exc).__name__)
            return []

    def _irmas(self, row: dict, mensagens: list[Mensagem]) -> list[dict]:
        """The `incompleto` submissions of the corrected one's chat + sender that came out of the SAME burst: created
        within `JANELA_IRMAS_S` of it (a reconnect replay creates them all in one go -- the 2026-12-15 case, whose
        submissions predate migration 431 and carry no message times), OR holding a message sent within
        `JANELA_IRMAS_S` of one of its messages (a half that could have been the other's partner). Anything else --
        another sender, another day's lone half -- is left alone."""
        criada = _quando(row["created_at"]) if row.get("created_at") else None
        irmas = []
        for cand in self.repo.incompletas(row["org_id"], row["chat_id"], row["remetente"]):
            if str(cand["id"]) == str(row["id"]):
                continue
            perto = bool(criada and cand.get("created_at")
                         and abs((_quando(cand["created_at"]) - criada).total_seconds()) <= JANELA_IRMAS_S)
            if not perto and mensagens:
                minhas = self._mensagens_de(cand)
                perto = any(abs((a.enviada_em - b.enviada_em).total_seconds()) <= JANELA_IRMAS_S
                            for a in minhas for b in mensagens)
            if perto:
                irmas.append(cand)
        return irmas

    async def _apagar_videos(self, org_id: Any, publicados: list[dict]) -> list[dict]:
        yt = self._youtube_factory(org_id)
        try:
            escopos = set(await asyncio.to_thread(yt.escopos, org_id))
        except Exception as exc:
            logger.warning("videos prontos: granted YouTube scopes unreadable org=%s (%s) -- trying the delete",
                           org_id, type(exc).__name__)
            escopos = set()
        sem_escopo = bool(escopos) and not (escopos & ESCOPOS_APAGAR)
        videos: list[dict] = []
        for j in publicados:
            vid = str(j["youtube_video_id"])
            item: dict[str, Any] = {"youtube_video_id": vid, "target_format": j.get("target_format"),
                                    "file_name": j.get("file_name"), "apagado": False}
            if sem_escopo:
                item["motivo"] = "escopo"
            else:
                try:
                    await asyncio.to_thread(yt.apagar, org_id, vid)
                    item["apagado"] = True
                except Exception as exc:
                    texto = str(exc).lower()
                    item["motivo"] = "escopo" if ("insufficient" in texto or "scope" in texto) else f"erro:{type(exc).__name__}"
                    logger.error("videos prontos: YouTube delete failed video=%s (%s)", vid, type(exc).__name__)
            if not item["apagado"]:
                try:
                    await asyncio.to_thread(yt.privar, org_id, vid)
                    item["privado"] = True
                except Exception as exc:
                    item["privado"] = False
                    item["erro_privar"] = type(exc).__name__
                    logger.error("videos prontos: video %s neither deleted nor set private (%s)", vid, type(exc).__name__)
            videos.append(item)
        return videos

    async def _desfazer_campo(self, row: dict, *, ator_id: Optional[str]) -> dict:
        vid = row.get("video_imovel_youtube_id")
        if not vid or not row.get("codigo"):
            return {"acao": "nenhuma"}
        try:
            servico = self._imovel_video_factory()
            atual = await asyncio.to_thread(servico.obter, row["org_id"], row["codigo"])
            if atual is None or str(atual.youtube_video_id) != str(vid):
                return {"acao": "mantido", "motivo": "o campo já aponta para outro vídeo"}
            # S1's `remover` undoes the wrong video in SW AND Vista: restores the value it replaced (history
            # `valor_anterior`) or clears both, and returns the Vista outcome -- one path
            res = await asyncio.to_thread(servico.remover, row["org_id"], row["codigo"], motivo=MOTIVO_CORRECAO,
                                          definido_por=ator_id)
            depois = await asyncio.to_thread(servico.obter, row["org_id"], row["codigo"])
            vista = desfecho_vista(res)
            extra = {"vista": vista["status"], "vista_detalhe": vista["detalhe"]} if vista else {}
            if depois is not None:
                return {"acao": "restaurado", "anterior": getattr(depois, "youtube_url", None), **extra}
            return {"acao": "removido", **extra}
        except Exception as exc:
            logger.error("videos prontos: property field NOT restored submissao=%s (%s)", row.get("id"), type(exc).__name__)
            self._emitir(row["org_id"], "acao_falhou", {"acao": "video_pronto_corrigir_campo", "submissao_id": str(row.get("id"))})
            return {"acao": "falhou", "erro": type(exc).__name__}

    async def _avisar_correcao(self, row: dict, videos: list[dict], campo: dict, escopo: bool, *,
                               liberadas: list[dict], mensagens: dict[str, list[Mensagem]], repareia: bool) -> None:
        """ONE notice for the whole correction. A submission that published nothing is never "os vídeos eram de outro
        imóvel" (2026-12-16: an empty list under that header, and "(sem código)" read as "Julia did not find the code
        in the videos"): it is an incomplete pairing released for a new one, described by the half it held."""
        acao = campo.get("acao")
        publicou = bool(videos) or acao in ("restaurado", "removido", "falhou")
        codigo = row.get("codigo")
        linhas: list[str] = []
        incompletas = list(liberadas)
        if publicou:
            linhas.append(f"🧹 Submissão do imóvel {codigo} corrigida (os vídeos eram de outro imóvel):" if codigo
                          else "🧹 Submissão corrigida (os vídeos eram de outro imóvel):")
            for v in videos:
                if v["apagado"]:
                    linhas.append(f"• {v['youtube_video_id']} apagado do YouTube")
                elif v.get("privado"):
                    linhas.append(f"• {v['youtube_video_id']} NÃO apagado ({v.get('motivo')}); ficou privado")
                else:
                    linhas.append(f"• {v['youtube_video_id']} NÃO apagado nem privado -- confira no YouTube Studio")
            if escopo:
                linhas.append("A conexão do YouTube não tem permissão para apagar vídeos: reconecte o YouTube autorizando a "
                              "gestão do canal para que dê para apagar.")
            if acao == "restaurado":
                linhas.append(f"Campo de vídeo do imóvel voltou para o vídeo anterior ({campo.get('anterior')}).")
            elif acao == "removido":
                linhas.append("Campo de vídeo do imóvel limpo (não havia vídeo anterior).")
            if acao in ("restaurado", "removido"):
                linhas.extend(_linhas_vista_correcao(campo))
            elif acao == "falhou":
                linhas.append("⚠️ Não consegui restaurar o campo de vídeo do imóvel. Avise o suporte.")
        elif row.get("status") == INCOMPLETO:
            incompletas.insert(0, row)
        else:
            linhas.append(f"🧹 Submissão desfeita sem nenhum vídeo publicado: {_descrever_metade(row, mensagens.get(str(row['id'])))}.")
        if incompletas:
            verbo = "liberado para novo pareamento" if repareia else "desfeito"
            descricoes = [_descrever_metade(r, mensagens.get(str(r["id"])) or self._mensagens_de(r)) for r in incompletas]
            if publicou:
                linhas.append(f"Também {'liberei para novo pareamento' if repareia else 'desfiz'} "
                              f"{'o pareamento incompleto' if len(descricoes) == 1 else 'os pareamentos incompletos'} "
                              "da mesma rajada:")
                linhas.extend(f"• {d}" for d in descricoes)
            elif len(descricoes) == 1:
                linhas.append(f"🧹 Pareamento incompleto {verbo}: {descricoes[0]}")
            else:
                plural = "liberados para novo pareamento" if repareia else "desfeitos"
                linhas.append(f"🧹 Pareamentos incompletos {plural}:")
                linhas.extend(f"• {d}" for d in descricoes)
        if repareia:
            linhas.append("Vou reler o grupo e parear de novo pela hora de cada mensagem.")
        assunto = (f"Vídeos do {codigo}: submissão corrigida" if publicou and codigo
                   else "Vídeos Prontos: correção de pareamento")
        try:
            await self._notificar(row["org_id"], "video_pronto_corrigido", assunto, "\n".join(linhas))
        except Exception as exc:
            logger.error("videos prontos: correction notice NOT sent submissao=%s (%s)", row.get("id"), type(exc).__name__)
            self._emitir(row["org_id"], "acao_falhou", {"acao": "video_pronto_aviso_dono", "kind": "video_pronto_corrigido",
                                                        "submissao_id": str(row.get("id"))})

    # ── catch-up: read the group back after a line outage ──────────────────
    async def recuperar_grupo(self, org_id: Any, *, motivo: str, limite: int = 50, janela_dias: int = 7) -> dict:
        """Read the last `limite` messages of the org's ACTIVE Vídeos Prontos group from WAHA (WAHA stores what
        arrived while the webhook could not deliver, but never replays it) and feed every non-own message of the last
        `janela_dias`, OLDEST FIRST, through `receber` -- the webhook's own path (same sender = `participant`, same
        message id = the serialized WAHA id), so a message already read is a no-op and the pairing is the same.
        Returns the counts: lidas, novas, ja_vistas, ignoradas (+ status). Never raises."""
        cfg = self.repo.config_da_org(org_id)
        if not cfg or not cfg.get("ativo"):
            return {"status": "sem_grupo", "lidas": 0, "novas": 0, "ja_vistas": 0, "ignoradas": 0}
        try:
            brutas = list(await self._ler_grupo(org_id, cfg["connection_id"], cfg["chat_id"], max(1, min(int(limite), 100))))
        except Exception as exc:
            logger.error("videos prontos: group catch-up could not read the group org=%s (%s)", org_id, type(exc).__name__)
            self._emitir(org_id, "video_pronto_grupo_recuperado", {"status": "falhou", "motivo": motivo,
                                                                   "erro": type(exc).__name__})
            return {"status": "falhou", "erro": type(exc).__name__, "lidas": 0, "novas": 0, "ja_vistas": 0, "ignoradas": 0}
        corte = self._agora() - timedelta(days=janela_dias)
        contagem = {"lidas": len(brutas), "novas": 0, "ja_vistas": 0, "ignoradas": 0}
        candidatas = []
        for bruta in brutas:
            m = normalizar_mensagem_waha(bruta)
            if m is None or m["from_me"] or m["enviada_em"] is None or m["enviada_em"] < corte or not m["remetente"]:
                contagem["ignoradas"] += 1
                continue
            candidatas.append(m)
        for m in sorted(candidatas, key=lambda x: x["enviada_em"]):
            out = await self.receber(org_id=org_id, connection_id=cfg["connection_id"], chat_id=cfg["chat_id"],
                                     remetente=m["remetente"], mensagem_id=m["mensagem_id"], texto=m["texto"],
                                     enviada_em=m["enviada_em"], origem=ORIGEM_RECUPERACAO)
            contagem["novas" if out == "registrada" else "ja_vistas" if out == "duplicada" else "ignoradas"] += 1
        self._emitir(org_id, "video_pronto_grupo_recuperado", {"status": "ok", "motivo": motivo, **contagem})
        logger.info("videos prontos: group catch-up org=%s motivo=%s %s", org_id, motivo, contagem)
        return {"status": "ok", **contagem}

    # ── processing ─────────────────────────────────────────────────────────
    async def processar(self, submissao_id: Any, versao: int) -> str:
        """The debounced job. Only the CURRENT version of a still-waiting slot runs; anything else is a no-op."""
        row = self.repo.obter(submissao_id)
        if row is not None and row.get("status") == PROCESSANDO and int(row.get("versao") or 0) == int(versao):
            # This job claimed the slot and its process died (the worker re-delivered it): never orphan it.
            return await self.recuperar_interrompida(row)
        if row is None or row.get("status") != AGUARDANDO or int(row.get("versao") or 0) != int(versao):
            return "obsoleto"
        claimed = await self._reivindicar(row)
        if not isinstance(claimed, dict):
            return claimed
        return await self._executar(claimed, tentativa=0)

    async def executar(self, submissao_id: Any) -> str:
        """`JOB_EXECUTAR`: the upload of a submission already claimed by the pairing (`_despachar`). Runs once: a batch already queued is
        never fanned out again."""
        row = self.repo.obter(submissao_id)
        if row is None or row.get("status") != PROCESSANDO:
            return "obsoleto"
        if row.get("batch_id") or int(row.get("tentativas_retry") or 0):
            return await self.recuperar_interrompida(row)  # a re-delivery: its first run already fanned out
        return await self._executar(row, tentativa=0)

    async def _reivindicar(self, row: dict) -> "dict | str":
        """Leave `aguardando`: incomplete -> `incompleto`, else `processando` (a repeated code + folder is NOT refused:
        dedup is per file, at upload time). Returns the fresh claimed row, or the outcome label."""
        org_id = row["org_id"]
        if not (row.get("codigo") and row.get("drive_folder_id")):
            motivo = MOTIVO_FALTOU_LINK if row.get("codigo") else MOTIVO_FALTOU_CODIGO
            if not self.repo.transicionar(org_id, row["id"], de=AGUARDANDO, para=INCOMPLETO, evento="incompleto",
                                          dados={"motivo": motivo}):
                return "obsoleto"
            return await self._encerrar({**row, "status": INCOMPLETO}, INCOMPLETO, motivo=motivo)
        claimed = self.repo.transicionar(org_id, row["id"], de=AGUARDANDO, para=PROCESSANDO, evento="upload_iniciado",
                                         dados={"codigo": row["codigo"]})
        if not claimed:
            return "obsoleto"
        atual = self.repo.obter(row["id"]) or {**row, "status": PROCESSANDO}
        self._evento(org_id, "video_pronto_upload_iniciado", atual, tentativa=0)
        return atual

    async def _executar(self, row: dict, *, tentativa: int) -> str:
        """Fan the folder out (or retry its failed children) and close the submission. Never leaves it `processando`."""
        try:
            if tentativa and row.get("batch_id"):
                return await self._retentar_filhos(row, tentativa=tentativa)
            return await self._enviar_pasta(row, tentativa=tentativa)
        except Exception as exc:
            logger.error("videos prontos: processing crashed submissao=%s (%s)", row.get("id"), type(exc).__name__)
            return await self._finalizar(row, FALHOU, motivo=MOTIVO_ERRO_INTERNO, tentativa=tentativa,
                                         detalhe=type(exc).__name__)

    async def _enviar_pasta(self, row: dict, *, tentativa: int) -> str:
        from app.modules.youtube.services.upload import UploadServiceError
        from app.modules.youtube.services.upload_metadata import PropertyNotFound, UploadMetadataError

        org_id = row["org_id"]
        config = self.repo.config_da_org(org_id) or {}
        privacidade = config.get("privacy_status") or "public"
        try:
            try:
                metadata = await asyncio.to_thread(self._resolver, org_id, row["codigo"], privacidade)
            except PropertyNotFound:
                if self._garantir_catalogo is None or not await self._garantir_catalogo(org_id, row["codigo"]):
                    raise
                metadata = await asyncio.to_thread(self._resolver, org_id, row["codigo"], privacidade)
        except PropertyNotFound:
            return await self._finalizar(row, FALHOU, motivo=MOTIVO_IMOVEL_NAO_ENCONTRADO, tentativa=tentativa)
        except UploadMetadataError as exc:
            logger.error("videos prontos: metadata lookup failed submissao=%s (%s)", row["id"], type(exc).__name__)
            return await self._finalizar(row, FALHOU, motivo=MOTIVO_CATALOGO_INDISPONIVEL, tentativa=tentativa)
        divergentes = await self._conferir_pasta(row)
        if divergentes:  # the safety check: never publish another property's videos under this code
            logger.error("videos prontos: folder refused before upload submissao=%s codigo=%s found %s", row["id"],
                         row["codigo"], divergentes)
            return await self._finalizar(row, FALHOU, motivo=MOTIVO_CODIGO_DIVERGENTE, tentativa=tentativa,
                                         detalhe=", ".join(divergentes))
        try:
            upload = self._upload_factory()
        except Exception as exc:
            logger.error("videos prontos: upload service unavailable org=%s (%s)", org_id, type(exc).__name__)
            return await self._finalizar(row, FALHOU, motivo=MOTIVO_YOUTUBE_INDISPONIVEL, tentativa=tentativa)
        try:
            lote = await asyncio.to_thread(
                upload.queue_drive_folder_upload, org_id=UUID(str(org_id)), created_by=None, metadata=metadata,
                drive_folder_url=row["drive_folder_url"], skip_published_for_product=True,
                expected_product_code=row["codigo"],
            )
        except UploadServiceError as exc:
            divergente = next((c for c in _causas(exc) if isinstance(c, gdrive_service.DriveFolderCodeMismatch)), None)
            if divergente is not None:  # the safety check: never publish another property's videos under this code
                logger.error("videos prontos: folder refused submissao=%s codigo=%s files carry %s", row["id"],
                             row["codigo"], divergente.codigos)
                return await self._finalizar(row, FALHOU, motivo=MOTIVO_CODIGO_DIVERGENTE, tentativa=tentativa,
                                             detalhe=", ".join(divergente.codigos))
            if any(isinstance(c, gdrive_service.DriveFolderEmpty) for c in _causas(exc)):
                return await self._finalizar(row, SEM_VIDEOS, motivo=MOTIVO_PASTA_VAZIA, tentativa=tentativa)
            logger.warning("videos prontos: Drive folder fan-out failed submissao=%s (%s)", row["id"], type(exc).__name__)
            return await self._finalizar(row, FALHOU, motivo=MOTIVO_PASTA_INACESSIVEL, tentativa=tentativa)
        ignorados = list(getattr(lote, "skipped", None) or [])
        if not lote.children:  # every file of the folder is already published for the property: nothing new
            return await self._finalizar(row, JA_PUBLICADO, motivo=MOTIVO_JA_PUBLICADO, tentativa=tentativa,
                                         ignorados=ignorados)
        self.repo.atualizar(row["id"], {"batch_id": str(lote.batch_id)})
        row = {**row, "batch_id": str(lote.batch_id)}
        for filho in lote.children:  # one at a time: the upload queue's own budget is shared with every entry point
            await asyncio.to_thread(upload.run_upload_job, job_id=filho.job_id)
        return await self._concluir(row, tentativa=tentativa, ignorados=ignorados)

    async def _conferir_pasta(self, row: dict) -> list[str]:
        """The pre-upload conferência (owner 2026-12-15): list the folder WITHOUT downloading and require the submission
        code in every video name (and in the folder name when it names a code). Returns what was found instead (empty =
        ok). An unreadable listing is not a verdict: the fan-out lists again and refuses on the same rule
        (`expected_product_code`) before queuing anything."""
        try:
            listagem = await asyncio.to_thread(self._listar_pasta, row["drive_folder_url"])
        except Exception as exc:
            logger.warning("videos prontos: folder listing for the conferência failed submissao=%s (%s) -- the fan-out "
                           "checks the names", row["id"], type(exc).__name__)
            return []
        videos = [n for n in listagem.arquivos
                  if Path(str(n)).suffix.lower() in gdrive_service.ACCEPTED_VIDEO_EXTENSIONS]
        if not videos:
            return []  # the fan-out reports the empty folder
        return gdrive_service.conferir_codigo(videos, row["codigo"], nome_pasta=listagem.nome)

    async def _retentar_filhos(self, row: dict, *, tentativa: int) -> str:
        try:
            upload = self._upload_factory()
        except Exception as exc:
            logger.error("videos prontos: upload service unavailable org=%s (%s)", row["org_id"], type(exc).__name__)
            return await self._finalizar(row, FALHOU, motivo=MOTIVO_YOUTUBE_INDISPONIVEL, tentativa=tentativa)
        org = UUID(str(row["org_id"]))
        for job in self.repo.jobs_do_lote(row["batch_id"]):
            if job.get("status") != "failed":
                continue  # a published child is NEVER uploaded again
            job_id = UUID(str(job["id"]))
            await asyncio.to_thread(upload.retry_failed_job, job_id=job_id, org_id=org)
            await asyncio.to_thread(upload.run_upload_job, job_id=job_id)
        return await self._concluir(row, tentativa=tentativa)

    async def _concluir(self, row: dict, *, tentativa: int, ignorados: Optional[list] = None) -> str:
        resultado = agregar(self.repo.jobs_do_lote(row["batch_id"]))
        motivo = None if resultado.status == CONCLUIDO else MOTIVO_UPLOAD_FALHOU
        # supersede BEFORE the field moves (the field's current video is one of the candidates) and only for what is
        # PUBLISHED now: a failed new upload never privates the old one
        substituidos = await self._substituir_anteriores(row, resultado)
        campo = await self._definir_campo_imovel(row, resultado)
        return await self._finalizar(row, resultado.status, motivo=motivo, tentativa=tentativa, resultado=resultado,
                                     ignorados=ignorados, substituidos=substituidos, campo=campo)

    async def _substituir_anteriores(self, row: dict, resultado: Resultado) -> list:
        """Remake replaces: the property's previous published video(s) of each kind just published are set private
        (the YouTube module's `supersede_previous`). Each one is recorded (`video_pronto_substituido`); a refusal is a
        recorded result, never raised; a crash of the whole step is loud (`acao_falhou`) and never fails the upload."""
        if not resultado.publicados:
            return []
        org_id, codigo = row["org_id"], row["codigo"]
        novos = {j["youtube_video_id"] for j in resultado.publicados}
        extra: list[str] = []
        if any(j.get("target_format") == FORMATO_PADRAO for j in resultado.publicados):
            try:
                atual = await asyncio.to_thread(self._imovel_video_factory().obter, org_id, codigo)
            except Exception as exc:  # the field could not be read: its video (if not ours) is not superseded
                logger.error("videos prontos: property YouTube field NOT read submissao=%s codigo=%s (%s)",
                             row["id"], codigo, type(exc).__name__)
                self._emitir(org_id, "acao_falhou", {"acao": "video_pronto_ler_campo_imovel", "submissao_id": str(row["id"]),
                                                     "codigo": codigo})
                atual = None
            if atual is not None and atual.youtube_video_id not in novos:
                extra.append(atual.youtube_video_id)
        try:
            ciclo = self._ciclo_video_factory(org_id)
            saida = await asyncio.to_thread(ciclo.supersede_previous, product_code=codigo,
                                            new_jobs=resultado.publicados, extra_video_ids=extra)
        except Exception as exc:
            logger.error("videos prontos: previous videos NOT superseded submissao=%s codigo=%s (%s)",
                         row["id"], codigo, type(exc).__name__)
            self._emitir(org_id, "acao_falhou", {"acao": "video_pronto_substituir", "submissao_id": str(row["id"]),
                                                 "codigo": codigo})
            return []
        for s in saida:
            compartilhado = getattr(s, "shared_count", 0) or None
            self._evento(org_id, "video_pronto_substituido", row, youtube_video_id=s.youtube_video_id,
                         upload_job_id=s.upload_job_id, target_format=s.target_format, resultado=s.result,
                         erro=s.error, origem=s.source, compartilhado_por=compartilhado,
                         exemplos=list(s.shared_examples) if compartilhado else None)
        return list(saida)

    async def _definir_campo_imovel(self, row: dict, resultado: Resultado) -> Optional[dict]:
        """S1: the FIRST published standard video becomes the property's YouTube video, once. Shorts-only: untouched.

        Returns the step's outcome for the submission result + the owner notice: ``{"campo": "definido"|"falhou",
        "vista": <status>, "vista_detalhe": <text>}`` (the Vista write-back is `definir`'s, its outcome is read from
        the returned ``vista`` -- `desfecho_vista`); None when no field step ran (Shorts only / already set)."""
        if row.get("video_imovel_youtube_id"):
            return None
        padrao = next((j for j in resultado.publicados if j.get("target_format") == FORMATO_PADRAO), None)
        if padrao is None:
            return None
        try:
            servico = self._imovel_video_factory()
            res = await asyncio.to_thread(
                servico.definir, row["org_id"], row["codigo"], youtube_video_id=padrao["youtube_video_id"],
                origem=ORIGEM_JULIA, motivo=MOTIVO_CAMPO_IMOVEL, upload_job_id=padrao["id"],
                kind="youtube",  # S1's guard: only the horizontal video ever lands in the field (never a Short)
            )
            if inspect.isawaitable(res):
                res = await res
        except Exception as exc:  # the upload is final; a field write that failed is loud, never silent
            logger.error("videos prontos: property YouTube field NOT set submissao=%s codigo=%s (%s)",
                         row["id"], row.get("codigo"), type(exc).__name__)
            self._emitir(row["org_id"], "acao_falhou", {"acao": "video_pronto_campo_imovel", "submissao_id": str(row["id"]),
                                                        "codigo": row.get("codigo")})
            return {"campo": "falhou"}
        self.repo.atualizar(row["id"], {"video_imovel_youtube_id": padrao["youtube_video_id"]})
        row["video_imovel_youtube_id"] = padrao["youtube_video_id"]
        vista = desfecho_vista(res)
        return {"campo": "definido", **({"vista": vista["status"], "vista_detalhe": vista["detalhe"]} if vista else {})}

    async def _finalizar(self, row: dict, para: str, *, motivo: Optional[str], tentativa: int,
                         resultado: Optional[Resultado] = None, detalhe: Optional[str] = None,
                         ignorados: Optional[list] = None, substituidos: Optional[list] = None,
                         evento: Optional[str] = None, campo: Optional[dict] = None) -> str:
        dados = {"motivo": motivo, "tentativa": tentativa}
        if detalhe:
            dados["detalhe"] = detalhe
        if campo:
            dados.update({"campo_imovel" if k == "campo" else k: v for k, v in campo.items()})
        if ignorados:
            dados["ignorados"] = len(ignorados)
        if substituidos:
            dados["substituidos"] = sum(1 for s in substituidos if s.ok)
            dados["substituicao_recusada"] = sum(1 for s in substituidos if s.result == RESULTADO_RECUSADO)
            dados["mantidos_compartilhados"] = sum(1 for s in substituidos if s.result == RESULTADO_COMPARTILHADO)
            dados["substituicao_nao_verificada"] = sum(1 for s in substituidos if s.result == RESULTADO_NAO_VERIFICADO)
        if not self.repo.transicionar(row["org_id"], row["id"], de=PROCESSANDO, para=para, evento=evento or para,
                                      dados=dados):
            logger.error("videos prontos: could not close submissao=%s as %s (state moved)", row["id"], para)
            return "obsoleto"
        return await self._encerrar({**row, "status": para}, para, motivo=motivo, tentativa=tentativa,
                                    resultado=resultado, detalhe=detalhe, ignorados=ignorados, substituidos=substituidos,
                                    campo=campo)

    async def _encerrar(self, row: dict, para: str, *, motivo: Optional[str], tentativa: int = 0,
                        resultado: Optional[Resultado] = None, detalhe: Optional[str] = None,
                        ignorados: Optional[list] = None, substituidos: Optional[list] = None,
                        campo: Optional[dict] = None) -> str:
        """After the transition: record the reason, emit, notify the owner, maybe the group, maybe arm the retry."""
        erro = ERROS.get(motivo) if motivo else None
        if detalhe and erro:
            erro = f"{erro} ({detalhe})"
        self.repo.atualizar(row["id"], {"motivo": motivo, "erro": erro})
        vai_retentar = (para in RETENTAVEIS and int(row.get("tentativas_retry") or 0) == 0
                        and motivo not in MOTIVOS_SEM_RETRY)
        tipo = {CONCLUIDO: "video_pronto_concluido", PARCIAL: "video_pronto_parcial", FALHOU: "video_pronto_falhou",
                SEM_VIDEOS: "video_pronto_sem_videos", INCOMPLETO: "video_pronto_incompleto",
                JA_PUBLICADO: "video_pronto_ja_publicado"}[para]
        self._evento(row["org_id"], tipo, row, motivo=motivo, tentativa=tentativa,
                     publicados=len(resultado.publicados) if resultado else 0,
                     falhas=len(resultado.falhos) if resultado else 0,
                     ignorados=len(ignorados) if ignorados else None,
                     substituidos=sum(1 for s in substituidos if s.ok) if substituidos else None,
                     campo_imovel=(campo or {}).get("campo"), vista=(campo or {}).get("vista"), detalhe=detalhe)
        await self._avisar_dono(row, para, motivo=motivo, erro=erro, resultado=resultado, tentativa=tentativa,
                                vai_retentar=vai_retentar, ignorados=ignorados or [], substituidos=substituidos or [],
                                campo=campo, detalhe=detalhe)
        texto_grupo = self._texto_grupo(row, para, motivo=motivo, resultado=resultado, vai_retentar=vai_retentar)
        if texto_grupo:
            await self._postar_grupo(row, texto_grupo)
        if vai_retentar:
            await self.agendar_retry(row, tentativa=1, atraso_s=self.retry_delay_seconds)
        return para

    # ── recovery (a process died mid-upload) ───────────────────────────────
    async def recuperar_interrompida(self, row: dict) -> str:
        """Close a submission its process left ``processando``. A child still owned by a live process means the
        run is alive: nothing is touched (``em_andamento``). Else the dead children are failed ("interrompido por
        reinício"), and the submission closes from the rows -- every child published -> the normal close; else
        ``parcial``/``falhou`` with event ``upload_interrompido`` and the automatic retry armed (the retry only
        re-sends failed children: a published video is never uploaded again)."""
        row = self.repo.obter(row["id"]) or row
        if row.get("status") != PROCESSANDO:
            return "obsoleto"
        lote = row.get("batch_id")
        filhos = self.repo.jobs_do_lote(lote) if lote else []
        if any(j.get("status") not in TERMINAIS_UPLOAD and self._job_vivo(j) for j in filhos):
            return "em_andamento"
        if not lote and not self._parada(row):
            return "em_andamento"  # the fan-out may still be listing the folder
        mortos = [j for j in filhos if j.get("status") not in TERMINAIS_UPLOAD]
        if mortos:
            upload = self._upload_factory()
            for j in mortos:
                await asyncio.to_thread(upload.fail_interrupted_job, job_id=UUID(str(j["id"])))
        tentativa = int(row.get("tentativas_retry") or 0)
        resultado = agregar(self.repo.jobs_do_lote(lote)) if lote else None
        if resultado is not None and resultado.status == CONCLUIDO:
            return await self._concluir(row, tentativa=tentativa)
        para = PARCIAL if resultado is not None and resultado.publicados else FALHOU
        logger.warning("videos prontos: submissao=%s interrupted by a restart -> %s (%d child(ren) failed)",
                       row["id"], para, len(mortos))
        return await self._finalizar(row, para, motivo=MOTIVO_UPLOAD_INTERROMPIDO, tentativa=tentativa,
                                     resultado=resultado, evento=MOTIVO_UPLOAD_INTERROMPIDO)

    def _parada(self, row: dict) -> bool:
        raw = row.get("updated_at")
        if not raw:
            return True  # the real table has it NOT NULL; a row without it cannot show life
        try:
            quando = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        except ValueError:
            logger.error("videos prontos: unreadable updated_at %r on submissao=%s", raw, row.get("id"))
            return False
        return (self._agora() - quando).total_seconds() >= PARADA_SEM_LOTE_S

    # ── the Upload card: the latest submission + its per-video progress ────
    def ultima(self, org_id: Any) -> Optional[dict]:
        rows = self.repo.listar(org_id, 1)
        if not rows:
            return None
        row = rows[0]
        videos = self.repo.jobs_do_lote(row["batch_id"]) if row.get("batch_id") else []
        for v in videos:
            v.pop("worker_instance", None)
        return {"submissao": row, "videos": videos}

    # ── retry ──────────────────────────────────────────────────────────────
    async def agendar_retry(self, row: dict, *, tentativa: int, atraso_s: float, ator_id: Optional[str] = None) -> Any:
        return await self.jobs.enqueue(
            type=JOB_RETRY,
            payload={"submissao_id": str(row["id"]), "tentativa": int(tentativa), "ator_id": ator_id},
            scheduled_for=self._agora() + timedelta(seconds=atraso_s),
            dedupe_key=f"vp:{row['id']}:r{int(tentativa)}",
        )

    async def retry(self, submissao_id: Any, tentativa: int, ator_id: Optional[str] = None) -> str:
        row = self.repo.obter(submissao_id)
        if (row is not None and row.get("status") == PROCESSANDO
                and int(row.get("tentativas_retry") or 0) == int(tentativa)):
            return await self.recuperar_interrompida(row)  # this retry's own run died with its process
        if (row is None or row.get("status") not in RETENTAVEIS
                or int(row.get("tentativas_retry") or 0) >= int(tentativa)):
            return "obsoleto"
        if not self.repo.transicionar(row["org_id"], row["id"], de=row["status"], para=PROCESSANDO, evento="retry_iniciado",
                                      dados={"tentativa": int(tentativa)}, ator_id=ator_id):
            return "obsoleto"
        self.repo.atualizar(row["id"], {"tentativas_retry": int(tentativa), "motivo": None, "erro": None})
        atual = {**(self.repo.obter(row["id"]) or row), "status": PROCESSANDO, "tentativas_retry": int(tentativa)}
        self._evento(atual["org_id"], "video_pronto_upload_iniciado", atual, tentativa=int(tentativa))
        return await self._executar(atual, tentativa=int(tentativa))

    async def solicitar_retry(self, org_id: Any, submissao_id: Any, *, ator_id: Optional[str]) -> dict:
        """The manual retry (an org member clicks). Refuses what cannot be retried; else queues it to run now."""
        row = self.repo.obter(submissao_id)
        if row is None or str(row.get("org_id")) != str(org_id):
            raise SubmissaoNaoEncontrada(submissao_id)
        if row.get("status") not in RETENTAVEIS:
            raise RetryRecusado("status_nao_retentavel", row.get("status"))
        tentativa = int(row.get("tentativas_retry") or 0) + 1
        await self.agendar_retry(row, tentativa=tentativa, atraso_s=0, ator_id=ator_id)
        return {"submissao_id": str(row["id"]), "tentativa": tentativa, "agendado": True}

    # ── outcomes ───────────────────────────────────────────────────────────
    def _evento(self, org_id: Any, tipo: str, row: dict, **extra: Any) -> None:
        payload = {"submissao_id": str(row.get("id")), "codigo": row.get("codigo"), "batch_id": row.get("batch_id"),
                   **{k: v for k, v in extra.items() if v is not None}}
        self._emitir(org_id, tipo, payload)

    async def _avisar_dono(self, row: dict, para: str, *, motivo: Optional[str], erro: Optional[str],
                           resultado: Optional[Resultado], tentativa: int, vai_retentar: bool,
                           ignorados: list, substituidos: list, campo: Optional[dict] = None,
                           detalhe: Optional[str] = None) -> None:
        codigo = row.get("codigo") or "(sem código)"
        apos = " (após nova tentativa)" if tentativa else ""
        links = [f"• {_url_video(j['youtube_video_id'], j.get('target_format'))} ({_rotulo(j.get('target_format'))})"
                 for j in (resultado.publicados if resultado else [])]
        extras = [*_linhas_campo(campo), *_linhas_refacao(ignorados, substituidos)]
        if vai_retentar:
            proximo = f"Vou tentar de novo sozinha em {int(self.retry_delay_seconds // 60) or 1} min."
        else:
            # NOC-REMEDIATE[videos-prontos-tela]: no dashboard page yet; the manual retry is the org API -- 2026-11-27
            proximo = f"Para tentar de novo os que falharam: POST /api/julia/videos-prontos/{row.get('id')}/retry."
        if para == CONCLUIDO:
            kind, assunto = "video_pronto_concluido", f"Vídeos do {codigo} publicados no YouTube"
            linhas = [f"✅ Vídeos do imóvel {codigo} publicados no YouTube{apos}:", *links, *extras]
        elif para == PARCIAL:
            n = len(resultado.publicados) + len(resultado.falhos) if resultado else 0
            kind, assunto = "video_pronto_parcial", f"Vídeos do {codigo}: parte falhou"
            linhas = [f"⚠️ Imóvel {codigo}: {len(resultado.publicados) if resultado else 0} de {n} vídeos publicados{apos}; "
                      f"{len(resultado.falhos) if resultado else 0} falharam.", *links, *extras, proximo]
        elif para == FALHOU and motivo == MOTIVO_CODIGO_DIVERGENTE:
            kind, assunto = "video_pronto_falhou", f"Vídeos do {codigo}: a pasta é de outro imóvel"
            linhas = [f"🛑 Imóvel {codigo}: NADA foi enviado ao YouTube -- {ERROS[MOTIVO_CODIGO_DIVERGENTE]}.",
                      f"Esperado: {codigo} · encontrado na pasta: {detalhe or '?'}.",
                      f"Pasta: {row.get('drive_folder_url')}",
                      "Confira o código e a pasta e peça ao editor para postar de novo no grupo."]
        elif para == FALHOU:
            kind, assunto = "video_pronto_falhou", f"Vídeos do {codigo}: envio falhou"
            linhas = [f"❌ Imóvel {codigo}: nenhum vídeo foi publicado{apos}. Motivo: {erro or ERROS[MOTIVO_UPLOAD_FALHOU]}.",
                      *extras, proximo]
        elif para == JA_PUBLICADO:
            kind, assunto = "video_pronto_ja_publicado", f"Vídeos do {codigo}: já publicados, nada novo"
            ja = [f"• {_url_video(i.youtube_video_id, i.target_format)} ({_rotulo(i.target_format)})"
                  for i in ignorados if i.youtube_video_id]
            linhas = [f"ℹ️ Imóvel {codigo}: os vídeos dessa pasta já estão publicados no YouTube, nada novo foi enviado.",
                      *ja]
        elif para == SEM_VIDEOS:
            kind, assunto = "video_pronto_sem_videos", f"Vídeos do {codigo}: pasta sem vídeos"
            linhas = [f"📂 Imóvel {codigo}: {ERROS[MOTIVO_PASTA_VAZIA]}. Nada foi enviado ao YouTube.",
                      f"Pasta: {row.get('drive_folder_url')}"]
        else:
            kind, assunto = "video_pronto_incompleto", "Vídeos Prontos: faltou código ou link"
            veio = f"só o código {row['codigo']}" if row.get("codigo") else "só o link da pasta do Drive"
            linhas = [f"✋ Uma postagem no grupo Vídeos Prontos trouxe {veio}; nada foi enviado ao YouTube."]
        try:
            await self._notificar(row["org_id"], kind, assunto, "\n".join(linhas))
        except Exception as exc:  # the outcome is recorded; an owner notice that did not go is loud
            logger.error("videos prontos: owner notice %s NOT sent submissao=%s (%s)", kind, row.get("id"), type(exc).__name__)
            self._emitir(row["org_id"], "acao_falhou", {"acao": "video_pronto_aviso_dono", "kind": kind,
                                                        "submissao_id": str(row.get("id"))})

    @staticmethod
    def _texto_grupo(row: dict, para: str, *, motivo: Optional[str], resultado: Optional[Resultado],
                     vai_retentar: bool) -> Optional[str]:
        """The ONE short group message -- only on a problem, never on success."""
        codigo = row.get("codigo")
        if motivo in MOTIVOS_SEM_RETRY:
            return None  # the owner is told; the group never sees a mix-up the editor did not make in the chat
        if para == INCOMPLETO:
            if motivo == MOTIVO_FALTOU_LINK:
                return f"Recebi o código {codigo}, mas faltou o link da pasta do Drive. Pode mandar o código e o link de novo?"
            return "Recebi o link da pasta, mas faltou o código do imóvel (ex.: ONE10898). Pode mandar o código e o link de novo?"
        if para == SEM_VIDEOS:
            return (f"Não encontrei vídeos na pasta do {codigo}. Confira se os vídeos estão nela e se a pasta está "
                    "compartilhada com qualquer pessoa com o link.")
        if motivo == MOTIVO_PASTA_INACESSIVEL:
            return f"Não consegui abrir a pasta do {codigo}. Confira se ela está compartilhada com qualquer pessoa com o link."
        if motivo == MOTIVO_IMOVEL_NAO_ENCONTRADO:
            return f"Não encontrei o imóvel {codigo} no cadastro. Confira o código e mande de novo com o link."
        if para in RETENTAVEIS and not vai_retentar:
            if para == PARCIAL and resultado is not None:
                return (f"{len(resultado.falhos)} vídeo(s) do {codigo} não subiram ao YouTube, mesmo depois de tentar de novo. "
                        "Já avisei o responsável.")
            return f"Os vídeos do {codigo} não subiram ao YouTube, mesmo depois de tentar de novo. Já avisei o responsável."
        return None

    async def _postar_grupo(self, row: dict, texto: str) -> None:
        try:
            erro = await self._enviar_grupo(row["org_id"], row.get("connection_id"), row["chat_id"], texto)
        except Exception as exc:
            erro = f"envio_falhou: {type(exc).__name__}"
        if erro:
            logger.error("videos prontos: group message NOT sent submissao=%s (%s)", row.get("id"), erro)
            self._emitir(row["org_id"], "acao_falhou", {"acao": "video_pronto_aviso_grupo", "submissao_id": str(row.get("id")),
                                                        "motivo": erro[:80]})

    def listar(self, org_id: Any, limite: int = 50) -> list[dict]:
        return self.repo.listar(org_id, max(1, min(int(limite), 200)))


def _descrever_metade(row: dict, mensagens: Optional[list[Mensagem]]) -> str:
    """What a submission held, for the owner: "código ONE11120 sem link (mensagem de 15/12 14:26)" / "link da pasta
    1y3e3XZS… sem código (...)" -- the time is the message's own (America/Sao_Paulo), omitted when unknown (a
    submission older than migration 431 has no stored message)."""
    codigo, pasta = row.get("codigo"), row.get("drive_folder_id")
    curta = f"{pasta[:8]}…" if pasta else None
    if codigo and pasta:
        texto = f"código {codigo} com a pasta {curta}"
    elif codigo:
        texto = f"código {codigo} sem link"
    elif curta:
        texto = f"link da pasta {curta} sem código"
    else:
        texto = "mensagem sem código nem link"
    if mensagens:
        quando = min(m.enviada_em for m in mensagens).astimezone(FUSO)
        texto += f" (mensagem de {quando:%d/%m %H:%M})"
    return texto


def _rotulo(target_format: Optional[str]) -> str:
    return "Shorts" if target_format == "shorts" else "vídeo"


#: The Vista write-back outcome `ImovelVideoPort.definir` returns (the Vista slice's contract): `vista.status`.
VISTA_ENVIADO, VISTA_FALHOU_TRANSITORIO, VISTA_FALHOU_PERMANENTE, VISTA_NAO_APLICAVEL = (
    "enviado", "falhou_transitorio", "falhou_permanente", "nao_aplicavel")
_URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)
_CHAVE_RE = re.compile(r"\bkey\s*[=:]\s*\S+", re.IGNORECASE)


def _texto_seguro(texto: Any, limite: int = 300) -> str:
    """Owner-facing text out of a vendor message: no URL, no `key=` fragment, bounded."""
    limpo = _CHAVE_RE.sub("key=***", _URL_RE.sub("[url]", str(texto or "")))
    return " ".join(limpo.split())[:limite]


def desfecho_vista(res: Any) -> Optional[dict]:
    """`{"status", "detalhe"}` out of what `definir` returned (an object or a dict carrying ``vista`` -- itself a dict
    or an object with ``status`` / ``detalhe``). None when it carries no Vista outcome."""
    vista = res.get("vista") if isinstance(res, dict) else getattr(res, "vista", None)
    if vista is None:
        return None
    status = vista.get("status") if isinstance(vista, dict) else getattr(vista, "status", None)
    detalhe = vista.get("detalhe") if isinstance(vista, dict) else getattr(vista, "detalhe", None)
    if not status:
        return None
    return {"status": str(status), "detalhe": _texto_seguro(detalhe)}


def _linhas_vista_correcao(campo: dict) -> list[str]:
    """The Vista part of the correction notice (S1's `remover` restored / cleared the link there too)."""
    status, detalhe = campo.get("vista"), campo.get("vista_detalhe")
    if status == VISTA_ENVIADO:
        return ["🔗 Vista atualizado igual."]
    if status == VISTA_FALHOU_TRANSITORIO:
        return [f"⏳ O Vista ainda NÃO foi atualizado (falhou: {detalhe or 'sem detalhe'}); nova tentativa automática."]
    if status == VISTA_FALHOU_PERMANENTE:
        return [f"⚠️ O Vista NÃO foi atualizado. O Vista recusou: {detalhe or 'sem detalhe'}. Corrija o vídeo no Vista."]
    return []


def _linhas_campo(campo: Optional[dict]) -> list[str]:
    """The property-field + Vista part of the owner notice (the e2e goal ends at the link in the Vista record)."""
    if not campo:
        return []
    if campo.get("campo") == "falhou":
        return ["⚠️ O vídeo horizontal NÃO foi gravado no cadastro do imóvel (nem enviado ao Vista). Avise o suporte."]
    status, detalhe = campo.get("vista"), campo.get("vista_detalhe")
    if status == VISTA_ENVIADO:
        return ["🔗 Link do vídeo horizontal enviado ao Vista."]
    if status == VISTA_FALHOU_TRANSITORIO:
        return [f"⚠️ O link do vídeo horizontal ainda NÃO foi enviado ao Vista (o Vista falhou: {detalhe or 'sem detalhe'}). "
                "Ficou salvo no NoctusAI e o envio será tentado de novo."]
    if status == VISTA_FALHOU_PERMANENTE:
        return [f"⚠️ O link do vídeo horizontal NÃO foi enviado ao Vista. O Vista recusou: {detalhe or 'sem detalhe'}. "
                "Ficou salvo no NoctusAI; confira o cadastro no Vista."]
    return []


def _linhas_refacao(ignorados: list, substituidos: list) -> list[str]:
    """The remake part of the owner notice: the old videos set private (or that could not be), the identical files
    not sent again."""
    linhas: list[str] = []
    privados = [s for s in substituidos if s.ok]
    recusados = [s for s in substituidos if s.result == RESULTADO_RECUSADO]
    compartilhados = [s for s in substituidos if s.result == RESULTADO_COMPARTILHADO]
    nao_verificados = [s for s in substituidos if s.result == RESULTADO_NAO_VERIFICADO]
    if privados:
        linhas.append("Vídeos antigos do imóvel que ficaram privados (substituídos):")
        linhas += [f"• {_url_video(s.youtube_video_id, s.target_format)} ({_rotulo(s.target_format)})" for s in privados]
    if compartilhados:
        linhas.append("Vídeos antigos mantidos públicos porque outros imóveis ainda usam:")
        linhas += [f"• {_url_video(s.youtube_video_id, s.target_format)} ({_rotulo(s.target_format)}): mantido público, "
                   f"usado por {s.shared_count} outro(s) imóvel(is) (ex.: {', '.join(s.shared_examples)})"
                   for s in compartilhados]
    if recusados:
        linhas.append("Não consegui deixar privados (confira no YouTube):")
        linhas += [f"• {_url_video(s.youtube_video_id, s.target_format)} ({_rotulo(s.target_format)})" for s in recusados]
    if nao_verificados:
        linhas.append("Não consegui verificar se outros imóveis usam estes vídeos antigos; deixei como estavam (confira):")
        linhas += [f"• {_url_video(s.youtube_video_id, s.target_format)} ({_rotulo(s.target_format)})"
                   for s in nao_verificados]
    if ignorados:
        linhas.append(f"{len(ignorados)} arquivo(s) da pasta já estavam publicados e não foram enviados de novo.")
    return linhas


class SubmissaoNaoEncontrada(LookupError):
    pass


class CorrecaoRecusada(Exception):
    def __init__(self, codigo: str, status: Any) -> None:
        super().__init__(codigo)
        self.codigo = codigo
        self.status = status


class RetryRecusado(Exception):
    def __init__(self, codigo: str, status: Any) -> None:
        super().__init__(codigo)
        self.codigo = codigo
        self.status = status


# ─── the Supabase repository ────────────────────────────────────────────────
def transition_log_config() -> Any:
    """The aggregate rendered in migration 372 (`julia_video_pronto_events` + RPCs)."""
    from noctusai_lib.domain.transition_log import TransitionLogConfig

    return TransitionLogConfig(schema=SCHEMA, aggregate="julia_video_pronto", state_table=T_SUBMISSOES,
                               state_column="status", actor_kinds=("user", "agent", "system"))


class SupabaseSubmissoesRepo:
    """Over the schema-scoped service-role client. Status changes go through the transition log (row lock +
    compare-and-set + event in one transaction); every other field is a plain update."""

    def __init__(self, db: Any, log: Any = None) -> None:
        self.db = db
        if log is None:
            from noctusai_lib.domain.transition_log import make_transition_log

            log = make_transition_log("supabase", cfg=transition_log_config(), client=db)
        self.log = log

    def _um(self, q: Any) -> Optional[dict]:
        data = q.limit(1).execute().data or []
        return data[0] if data else None

    def config_ativa(self, connection_id: Any, chat_id: str) -> Optional[dict]:
        return self._um(self.db.table(T_CONFIG).select("*").eq("connection_id", str(connection_id))
                        .eq("chat_id", chat_id).eq("ativo", True))

    def config_da_org(self, org_id: Any) -> Optional[dict]:
        return self._um(self.db.table(T_CONFIG).select("*").eq("org_id", str(org_id)))

    def aberta(self, org_id: Any, chat_id: str, remetente: str) -> Optional[dict]:
        return self._um(self.db.table(T_SUBMISSOES).select("*").eq("org_id", str(org_id)).eq("chat_id", chat_id)
                        .eq("remetente", remetente).eq("status", AGUARDANDO))

    def mensagem_ja_vista(self, org_id: Any, chat_id: str, mensagem_id: str) -> bool:
        """A message that built a submission before migration 431 (its id in `ids_mensagens`); a `corrigida`
        submission's messages do not count (the correction re-pairs them)."""
        return self._um(self.db.table(T_SUBMISSOES).select("id").eq("org_id", str(org_id)).eq("chat_id", chat_id)
                        .neq("status", CORRIGIDA).contains("ids_mensagens", [mensagem_id])) is not None

    def anular_jobs(self, job_ids: list[str], motivo: str) -> None:
        if job_ids:
            (self.db.table(T_UPLOAD_JOBS).update({"status": "failed", "error_message": motivo[:500]})
             .in_("id", [str(i) for i in job_ids]).execute())

    def obter(self, submissao_id: Any) -> Optional[dict]:
        return self._um(self.db.table(T_SUBMISSOES).select("*").eq("id", str(submissao_id)))

    def criar(self, org_id: Any, row: dict) -> Optional[dict]:
        outcome = self.log.create(str(org_id), row, actor_kind="agent", data={"origem": "grupo_videos_prontos"})
        if outcome.status == "refused":
            if outcome.code == "duplicate":  # another delivery opened the slot first (the open-slot UNIQUE index)
                return None
            raise RuntimeError(f"videos prontos: create refused ({outcome.code})")
        return self.obter((outcome.event or {}).get("entity_id"))

    def registrar_mensagem(self, org_id: Any, row: dict) -> Optional[dict]:
        res = (self.db.table(T_MENSAGENS)
               .upsert({**row, "org_id": str(org_id)}, on_conflict="org_id,chat_id,mensagem_id", ignore_duplicates=True)
               .execute())
        data = res.data or []
        return data[0] if data else None

    def mensagens_livres(self, org_id: Any, chat_id: str, remetente: str) -> list[dict]:
        res = (self.db.table(T_MENSAGENS).select("*").eq("org_id", str(org_id)).eq("chat_id", chat_id)
               .eq("remetente", remetente).is_("submissao_id", "null").order("enviada_em").limit(200).execute())
        return list(res.data or [])

    def mensagens_da_submissao(self, submissao_id: Any) -> list[dict]:
        res = (self.db.table(T_MENSAGENS).select("*").eq("submissao_id", str(submissao_id)).order("enviada_em")
               .limit(200).execute())
        return list(res.data or [])

    def liberar_mensagens(self, submissao_id: Any) -> int:
        """A corrected / released submission's messages wait again (the re-pairing reads them)."""
        res = (self.db.table(T_MENSAGENS).update({"submissao_id": None}).eq("submissao_id", str(submissao_id))
               .execute())
        return len(res.data or [])

    def incompletas(self, org_id: Any, chat_id: str, remetente: str) -> list[dict]:
        res = (self.db.table(T_SUBMISSOES).select("*").eq("org_id", str(org_id)).eq("chat_id", chat_id)
               .eq("remetente", remetente).eq("status", INCOMPLETO).order("created_at", desc=True).limit(50)
               .execute())
        return list(res.data or [])

    def vincular_mensagens(self, ids: list[str], submissao_id: Any) -> int:
        if not ids:
            return 0
        res = (self.db.table(T_MENSAGENS).update({"submissao_id": str(submissao_id)}).in_("id", [str(i) for i in ids])
               .is_("submissao_id", "null").execute())
        return len(res.data or [])

    def atualizar(self, submissao_id: Any, campos: dict) -> None:
        self.db.table(T_SUBMISSOES).update(campos).eq("id", str(submissao_id)).execute()

    def transicionar(self, org_id: Any, submissao_id: Any, *, de: str, para: str, evento: str, dados: dict,
                     ator_id: Optional[str] = None) -> bool:
        outcome = self.log.transition(str(org_id), str(submissao_id), from_state=de, to_state=para, event_type=evento,
                                      data={k: v for k, v in dados.items() if v is not None},
                                      actor_id=ator_id, actor_kind="user" if ator_id else "agent")
        if outcome.ok:
            return True
        if outcome.code != "stale_state":
            logger.error("videos prontos: transition %s->%s refused (%s) submissao=%s", de, para, outcome.code, submissao_id)
        return False

    def jobs_do_lote(self, batch_id: Any) -> list[dict]:
        res = (self.db.table(T_UPLOAD_JOBS).select(COLUNAS_LOTE)
               .eq("batch_id", str(batch_id)).order("created_at").execute())
        return list(res.data or [])

    def processando(self) -> list[dict]:
        """Every submission still `processando` (all orgs: the service-role recovery sweep)."""
        res = self.db.table(T_SUBMISSOES).select("*").eq("status", PROCESSANDO).limit(200).execute()
        return list(res.data or [])

    def listar(self, org_id: Any, limite: int) -> list[dict]:
        res = (self.db.table(T_SUBMISSOES).select("*").eq("org_id", str(org_id)).order("created_at", desc=True)
               .limit(int(limite)).execute())
        return list(res.data or [])


def normalizar_mensagem_waha(bruta: Any) -> Optional[dict]:
    """One message of WAHA's `GET /chats/{chat}/messages` in the webhook's terms: the serialized id (a string like
    `false_<group>@g.us_<KEYID>_<participant>@lid`, or `{"_serialized": ...}`), the sender inside the group
    (`participant`), the message's own time, `fromMe`, the text. None when it is not a message dict."""
    if not isinstance(bruta, dict):
        return None
    ident = bruta.get("id")
    if isinstance(ident, dict):
        ident = ident.get("_serialized") or ident.get("id")
    dados = bruta.get("_data") if isinstance(bruta.get("_data"), dict) else {}
    chave = dados.get("key") if isinstance(dados.get("key"), dict) else {}
    remetente = bruta.get("participant") or chave.get("participant") or bruta.get("author") or dados.get("author")
    if not ident:
        return None
    return {"mensagem_id": str(ident), "remetente": str(remetente) if remetente else None,
            "enviada_em": epoch_para_datetime(bruta.get("timestamp")), "from_me": bool(bruta.get("fromMe")),
            "texto": str(bruta.get("body") or "")}


_TRAVA_TTL_S = 120


@contextlib.asynccontextmanager
async def _trava_redis(chave: str) -> AsyncIterator[bool]:
    """Production lock: Redis `SET NX EX` (released by its owner token). Redis down -> logged at WARNING and the
    pairing proceeds (the conditional message link `vincular_mensagens` stays the backstop)."""
    from noctusai_lib.integrations.redis import make_redis_client

    from app.config import settings

    try:
        cliente = make_redis_client(settings.redis_url, decode_responses=True)
        token = str(uuid4())
        obtida = bool(await asyncio.to_thread(cliente.set, f"julia:{chave}", token, nx=True, ex=_TRAVA_TTL_S))
    except Exception as exc:
        logger.warning("videos prontos: Redis lock unavailable for %s (%s) -- pairing without it", chave, type(exc).__name__)
        yield True
        return
    try:
        yield obtida
    finally:
        if obtida:
            try:
                if await asyncio.to_thread(cliente.get, f"julia:{chave}") == token:
                    await asyncio.to_thread(cliente.delete, f"julia:{chave}")
            except Exception as exc:
                logger.warning("videos prontos: lock %s not released (%s) -- it expires in %ss", chave,
                               type(exc).__name__, _TRAVA_TTL_S)


def listar_pasta_drive(drive_folder_url: str) -> Any:
    """Production listing for the conferência: gdown's listing into a scratch dir (nothing downloaded), removed after."""
    import shutil
    import tempfile

    alvo = Path(tempfile.mkdtemp(prefix="vp-conferencia-"))
    try:
        return gdrive_service.listar_pasta(drive_folder_url, alvo)
    finally:
        shutil.rmtree(alvo, ignore_errors=True)


class _YoutubeDaOrg:
    """Production `corrigir` YouTube seam over the YouTube module's `YouTubeService` (which drives the seed
    `RealYoutubeClient.delete_video` / `update_video`)."""

    def __init__(self, servico: Any) -> None:
        self._s = servico

    def escopos(self, org_id: Any) -> list[str]:
        return self._s.granted_scopes(org_id=UUID(str(org_id)))

    def apagar(self, org_id: Any, video_id: str) -> None:
        self._s.delete_youtube_video(org_id=UUID(str(org_id)), video_id=video_id)

    def privar(self, org_id: Any, video_id: str) -> None:
        self._s.update_video_metadata(org_id=UUID(str(org_id)), video_id=video_id, privacy_status="private")


def _youtube_da_org(org_id: Any) -> _YoutubeDaOrg:
    from app.config import settings
    from app.dependencies import get_admin_client
    from app.services.account_credentials import build_youtube_service_for_org

    return _YoutubeDaOrg(build_youtube_service_for_org(get_admin_client(), settings))


_LEITURA_GRUPO_TIMEOUT_S = 30.0


async def ler_grupo_waha(org_id: Any, connection_id: Any, chat_id: str, limite: int) -> list:
    """Production `LerGrupo`: the connection's WAHA line, `fetch_chat_messages` (bounded)."""
    from app.config import settings
    from app.dependencies import get_admin_client
    from app.services.julia_linha import linha_da_conexao
    from app.services.whatsapp_connection_store import build_whatsapp_connection_store

    connection = build_whatsapp_connection_store(get_admin_client(), encryption_key=settings.encryption_key).get_by_id(
        UUID(str(connection_id)), decrypt=True)
    if connection is None:
        raise LookupError("conexao_nao_encontrada")
    cliente = linha_da_conexao(connection).waha_client()
    return list(await asyncio.wait_for(cliente.fetch_chat_messages(chat_id, limit=int(limite)),
                                       timeout=_LEITURA_GRUPO_TIMEOUT_S))


# ─── production wiring (built at FIRE time; every piece is a seam above) ────
def _scoped() -> Any:
    from app.dependencies import get_scoped_admin_client

    return get_scoped_admin_client(SCHEMA)


def build_upload_service() -> UploadPort:
    """The same `UploadService` the dashboard and the chat intake build, over the service-role client."""
    from noctusai_lib.integrations.redis import make_redis_client

    from app.config import settings
    from app.dependencies import get_admin_client
    from app.modules.youtube.services.upload import UPLOAD_DIR, UploadService
    from app.services.account_credentials import build_youtube_service_for_org
    from app.services.notification_service import build_notification_service

    admin = get_admin_client()
    redis_client = None
    try:
        redis_client = make_redis_client(settings.redis_url, decode_responses=True)
        redis_client.ping()
    except Exception as exc:
        logger.warning("videos prontos: Redis unavailable (%s) -- this upload bypasses the shared queue.", type(exc).__name__)
        redis_client = None
    return UploadService(
        user_supabase=admin, admin_supabase=admin, upload_dir=UPLOAD_DIR,
        youtube_service=build_youtube_service_for_org(admin, settings),
        notification_service=build_notification_service(admin, settings), redis_client=redis_client,
    )


def _resolver_metadados(org_id: Any, codigo: str, privacy_status: str) -> Any:
    from app.dependencies import get_admin_client
    from app.modules.youtube.services.upload_metadata import resolve_metadata_from_product_code

    return resolve_metadata_from_product_code(get_admin_client(), product_code=codigo, privacy_status=privacy_status,
                                              org_id=UUID(str(org_id)))


async def _garantir_catalogo(org_id: Any, codigo: str) -> bool:
    """On-demand catalog fetch (`imoveis_service.garantir_no_catalogo`): True when the code is in the catalog now. A Vista
    that cannot be read is logged and answers False (the submission then fails `imovel_nao_encontrado`, the owner is told)."""
    from app.dependencies import get_admin_client
    from app.services import imoveis_service

    try:
        desfecho = await imoveis_service.garantir_no_catalogo(get_admin_client(), UUID(str(org_id)), codigo)
    except Exception as exc:
        logger.warning("videos prontos: on-demand catalog fetch failed org=%s codigo=%s (%s)", org_id, codigo, type(exc).__name__)
        return False
    return desfecho == imoveis_service.DETALHE_OK


def _imovel_video_service() -> ImovelVideoPort:
    return build_imovel_video_youtube_service(_scoped())


def _ciclo_video(org_id: Any) -> CicloVideoPort:
    from app.modules.youtube.services.video_lifecycle import build_product_video_lifecycle

    return build_product_video_lifecycle(org_id)


async def _notificar_dono(org_id: Any, kind: str, assunto: str, texto: str) -> Any:
    from app.dependencies import get_admin_client
    from app.services.notification_service import build_notification_service

    return await build_notification_service(get_admin_client()).notify_video_pronto(
        org_id=UUID(str(org_id)), kind=kind, assunto=assunto, texto=texto)


async def enviar_no_grupo(org_id: Any, connection_id: Any, chat_id: str, texto: str) -> Optional[str]:
    """THE group send: the outbound gate (flow `interno`: a message to the org's own team, never to a lead), then the
    connection's WAHA line (paced by the seed WhatsApp rate limiter), the outbound row pre-written by `InternoSender` so
    the `fromMe` echo is never read as a human takeover. None on success, else the error label (nothing raises)."""
    from noctusai_lib.integrations.redis import make_redis_client

    from app.config import settings
    from app.dependencies import get_admin_client
    from app.services import julia_envio_gate
    from app.services.julia_linha import linha_da_conexao
    from app.services.julia_relatorio_service import InternoSender
    from app.services.message_store import MessageStore
    from app.services.whatsapp_connection_store import build_whatsapp_connection_store

    if not connection_id:
        return "sem_conexao"
    try:
        liberacao = julia_envio_gate.exigir(_scoped(), org_id, connection_id, julia_envio_gate.Fluxo.INTERNO)
    except julia_envio_gate.EnvioBloqueado as exc:  # already logged + `envio_bloqueado` event by the gate
        return f"bloqueado: {exc.motivo}"
    try:
        admin = get_admin_client()
        connection = build_whatsapp_connection_store(admin, encryption_key=settings.encryption_key).get_by_id(
            UUID(str(connection_id)), decrypt=True)
        if connection is None:
            return "conexao_nao_encontrada"
        sender = InternoSender(
            connection=connection, waha=linha_da_conexao(connection).waha_client(),
            redis=make_redis_client(settings.redis_url, decode_responses=True), liberacao=liberacao,
            message_store=MessageStore(admin_supabase=admin, org_id=UUID(str(org_id))),
        )
        await sender.send_reply(chat_id, texto)
    except Exception as exc:
        return f"envio_falhou: {type(exc).__name__}"
    return None


def _emitir_padrao(org_id: Any, tipo: str, payload: dict) -> Any:
    from app.services import julia_eventos_service

    return julia_eventos_service.emitir(_scoped(), org_id, tipo, None, payload)


_redis_vivo: Any = None


def _job_vivo_padrao(job: dict) -> bool:
    """Production liveness of an in-flight child: its owning process still beats in Redis."""
    global _redis_vivo
    from app.modules.youtube.services.upload_recovery import job_in_flight_alive

    if _redis_vivo is None:
        try:
            from noctusai_lib.integrations.redis import make_redis_client

            from app.config import settings

            _redis_vivo = make_redis_client(settings.redis_url, decode_responses=True)
        except Exception as exc:
            logger.error("videos prontos: Redis unavailable (%s) -- child judged alive", type(exc).__name__)
            return True
    return job_in_flight_alive(_redis_vivo, job)


def _jobs_padrao() -> JobsPort:
    from noctusai_lib.domain.jobs import make_job_repository

    from app.dependencies import get_admin_client

    return make_job_repository(supabase_client=get_admin_client(), schema_name=SCHEMA)


def build_service(*, jobs: Optional[JobsPort] = None, repo: Optional[SubmissoesRepo] = None) -> JuliaVideosProntosService:
    from app.config import settings

    return JuliaVideosProntosService(
        repo=repo or SupabaseSubmissoesRepo(_scoped()),
        jobs=jobs or _jobs_padrao(),
        upload_factory=build_upload_service,
        resolver_metadados=_resolver_metadados,
        garantir_catalogo=_garantir_catalogo,
        imovel_video_factory=_imovel_video_service,
        ciclo_video_factory=_ciclo_video,
        notificar=_notificar_dono,
        enviar_grupo=enviar_no_grupo,
        emitir=_emitir_padrao,
        wait_seconds=settings.julia_youtube_upload_wait_seconds,
        retry_delay_seconds=settings.julia_youtube_retry_delay_seconds,
    )


# ─── the webhook entry (fire-and-forget from `whatsapp_router`) ─────────────
_CONFIG_TTL_S = 60.0
_config_cache: dict[tuple[str, str], tuple[float, Optional[dict]]] = {}


def _config_ativa_cached(repo: SubmissoesRepo, connection_id: Any, chat_id: str) -> Optional[dict]:
    """Every group message on the line asks "is this the Vídeos Prontos group?": answered from a 60 s in-process
    cache so a busy line does not pay one DB read per group message. Switching the config on/off lands within 60 s."""
    chave = (str(connection_id), chat_id)
    hit = _config_cache.get(chave)
    agora = time.monotonic()
    if hit is not None and agora - hit[0] < _CONFIG_TTL_S:
        return hit[1]
    cfg = repo.config_ativa(connection_id, chat_id)
    _config_cache[chave] = (agora, cfg)
    return cfg


def limpar_cache_config() -> None:
    _config_cache.clear()


async def ingerir_do_webhook(
    *, org_id: Any, connection_id: Any, chat_id: str, remetente: str, mensagem_id: Optional[str], texto: str,
    enviada_em: Optional[datetime] = None,
    service_factory: Callable[[], JuliaVideosProntosService] = build_service, emitir: Optional[Emitir] = None,
) -> str:
    """A STORED group message. Not the Vídeos Prontos group of an active config -> "fora". Never raises: a failure is
    logged at ERROR and recorded as an `acao_falhou` event (the message itself is already durable in the inbox)."""
    try:
        if not extrair(texto).relevante:
            return "ignorada"
        service = service_factory()
        cfg = _config_ativa_cached(service.repo, connection_id, chat_id)
        if cfg is None or str(cfg.get("org_id")) != str(org_id):
            return "fora"
        return await service.receber(org_id=org_id, connection_id=connection_id, chat_id=chat_id, remetente=remetente,
                                     mensagem_id=mensagem_id, texto=texto, enviada_em=enviada_em)
    except Exception as exc:
        logger.error("videos prontos: group message NOT ingested org=%s chat=%s (%s)", org_id, ref_log(chat_id),
                     type(exc).__name__)
        try:
            (emitir or _emitir_padrao)(org_id, "acao_falhou", {"acao": "video_pronto_receber", "motivo": type(exc).__name__})
        except Exception as exc2:
            logger.error("videos prontos: could not record the ingest failure (%s)", type(exc2).__name__)
        return "erro"


# ─── job handlers (the dedicated worker, `julia_videos_prontos_worker`) ─────
def handlers(service_factory: Callable[[], JuliaVideosProntosService] = build_service) -> dict[str, Callable[[Any], Awaitable[None]]]:
    async def processar(job: Any) -> None:
        p = job.payload or {}
        out = await service_factory().processar(p["submissao_id"], int(p["versao"]))
        logger.info("videos prontos: processar submissao=%s v%s -> %s", p.get("submissao_id"), p.get("versao"), out)

    async def retry(job: Any) -> None:
        p = job.payload or {}
        out = await service_factory().retry(p["submissao_id"], int(p["tentativa"]), ator_id=p.get("ator_id"))
        logger.info("videos prontos: retry submissao=%s t%s -> %s", p.get("submissao_id"), p.get("tentativa"), out)

    async def executar(job: Any) -> None:
        p = job.payload or {}
        out = await service_factory().executar(p["submissao_id"])
        logger.info("videos prontos: executar submissao=%s -> %s", p.get("submissao_id"), out)

    async def parear(job: Any) -> None:
        p = job.payload or {}
        out = await service_factory().parear(p["org_id"], p.get("connection_id"), p["chat_id"], p["remetente"])
        logger.info("videos prontos: parear chat=%s -> %s", ref_log(p.get("chat_id") or ""), out)

    async def recuperar_grupo(job: Any) -> None:
        p = job.payload or {}
        out = await service_factory().recuperar_grupo(p["org_id"], motivo=str(p.get("motivo") or "job"))
        logger.info("videos prontos: recuperar_grupo org=%s -> %s", p.get("org_id"), out)

    return {JOB_PROCESSAR: processar, JOB_RETRY: retry, JOB_EXECUTAR: executar, JOB_PAREAR: parear,
            JOB_RECUPERAR_GRUPO: recuperar_grupo}


__all__ = [
    "CONCLUIDO", "CORRIGIDA", "CorrecaoRecusada", "ERROS", "Extracao", "FALHOU", "INCOMPLETO", "JA_PUBLICADO", "JOB_EXECUTAR", "JOB_PAREAR", "JOB_PROCESSAR",
    "JOB_RECUPERAR_GRUPO", "JOB_RETRY", "JOB_TYPES", "Mensagem", "ORIGEM_RECUPERACAO", "ORIGEM_WEBHOOK", "Par",
    "desfecho_vista", "epoch_para_datetime", "ler_grupo_waha", "normalizar_mensagem_waha", "parear_mensagens",
    "JuliaVideosProntosService", "PARCIAL", "PROCESSANDO", "RetryRecusado", "SEM_VIDEOS", "SubmissaoNaoEncontrada",
    "SupabaseSubmissoesRepo", "agregar", "build_service", "build_upload_service", "enviar_no_grupo", "extrair",
    "handlers", "ingerir_do_webhook", "limpar_cache_config", "transition_log_config",
]
