"""The ONE published YouTube video of an imóvel (`imovel_video_youtube`, migration 371) -- owned by Social Wiring.

CONTRACT (project `julia-videos-prontos-youtube`, slice S1; the sibling slice calls these exact names):

    svc = build_imovel_video_youtube_service(client)          # client = the social_wiring-scoped admin client
    svc.obter(org_id, codigo)                                 -> ImovelVideoYoutube | None
    svc.definir(org_id, codigo, *, youtube_video_id, origem, motivo, upload_job_id=None, definido_por=None) -> ImovelVideoYoutube
    svc.remover(org_id, codigo, *, motivo, definido_por=None) -> ImovelVideoYoutube | None   (the removed value)

WHAT GOES HERE: the standard (horizontal) video only -- a Short never does (`extrair_video_id` refuses a /shorts/ link).
`origem` = `julia` (Julia published it) | `manual` (a user set it) | `vista` (imported from Vista's `VideoDestaque`).

`definir` -- REPLACE semantics (owner: the newest wins):
  1. the código is canonicalised and must be in `imovel_registry` (`exigir_imovel_cadastrado`: the contract's 404 otherwise);
  2. the row is upserted on (org_id, codigo) whatever the previous origem (a Julia upload replaces a Vista-imported video by
     design); the SAME id again is a no-op (a retried upload never writes twice) that returns the latest known Vista outcome;
  3. `imovel_historico` gets `video_youtube_definido` (previous URL in `valor_anterior`, the motivo in `detalhe`);
  4. ALWAYS (owner 2026-12-11/15: the horizontal video must be in BOTH Social Wiring and the Vista listing; NOT gated by the org
     switch `vista_divergencias_config.vista_escrita_ativa`) when the value did NOT come from Vista (`origem != 'vista'`: no echo
     write): the seed `substituir_video_destaque` sets `VideoDestaque`, leaves a dated Latin-1-safe `ObsVenda` line naming the OLD
     video it replaces, and makes the new one the featured entry of Vista's `Video` relation.

THE VISTA OUTCOME (`vista` on every result, the contract the Vídeos Prontos slice consumes):
    {"status": "enviado" | "falhou_transitorio" | "falhou_permanente" | "nao_aplicavel", "detalhe": str | None}
  enviado             Vista took it (history `enviado_ao_vista`; `detalhe` warns when only the relation write failed).
  falhou_transitorio  5xx / timeout / connection / 429: an automatic retry is queued on the product job queue
                      (`JOB_REENVIAR`, backoff `BACKOFF_MIN`, at most `MAX_TENTATIVAS`; history `envio_vista_reagendado`).
                      Retries exhausted => falhou_permanente.
  falhou_permanente   Vista refused it (4xx -- duplicidade names the probable duplicate códigos from our catalog; an unpublished
                      listing) or the retries ran out: history `envio_vista_falhou` + the owner notice `video_youtube_vista_falhou`.
                      `detalhe` is Vista's own message, sanitized (never the key).
  nao_aplicavel       the value came from Vista, or the org has no Vista credential (history `envio_vista_ignorado`).
Never raised: our value is already saved when Vista is tried.

`reenviar_ao_vista(org_id, codigo, *, dry_run=False)` -- brings Vista in step with the CURRENT field video (2026-12-16, ONE8048:
the old code wrote only `VideoDestaque`, so its history said "sent" while the site still showed the old video). "Already sent" is
decided by READING Vista (seed `verificar_video_destaque`): in step = `VideoDestaque` holds the link AND the `Video` relation's
featured+shown entry is it AND no other entry is featured or shown. Out of step => the whole contract is re-applied
(`realinhar_video_destaque`: every other link not yet in `ObsVenda` noted -- never twice --, the others hidden, the current one
promoted or added, `VideoDestaque` set); the dry run reports `enviaria` + `diferencas`. When Vista cannot be read (unpublished,
no credential, transport) the decision falls back to the history (latest outcome `enviado_ao_vista` => `ja_enviado`) and
`leitura_vista` says why. Idempotent. `ResultadoReenvio.status`: enviado | falhou | ja_enviado | enviaria (dry run) | sem_video |
origem_vista | obsoleto (a queued retry for a video that was replaced since), plus `vista`, `diferencas`, `leitura_vista`.

`remover(org_id, codigo, *, motivo, definido_por=None)` -- symmetric with `definir` (owner 2026-12-15, a video put on the wrong
listing): the row is cleared -- or, when the history holds the link this one REPLACED (`valor_anterior`), restored to it -- and
Vista is undone the same way (`remover_video_destaque`: `VideoDestaque` cleared or restored, the wrong relation entry hidden, a
dated note with the motivo). Same `vista` outcome (a transient failure is retried by the same job). Returns the REMOVED value.

ATOMICITY: the row and its history row are two PostgREST calls (as the rest of `imovel_historico`'s writers): a failed
history insert raises to the caller after the row changed. NOC-REMEDIATE[imovel-video-youtube-rpc]: fold row + history into
one SQL function (one transaction) if the history ever needs to be a strict guarantee -- 2026-11-27
"""
from __future__ import annotations

import asyncio
import logging
import re
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Optional
from urllib.parse import parse_qs, urlparse
from uuid import UUID

from noctusai_lib.integrations import rate_limit
from noctusai_lib.integrations.vista.client import (
    VistaConfigError,
    VistaRateLimited,
    VistaRecordUnpublished,
    VistaTimeout,
    VistaUpstreamError,
)
from noctusai_lib.integrations.vista.video_destaque import RELACAO_FALHOU, codigos_duplicados, erro_vista, mensagem_vista
from noctusai_lib.primitives.tasks import run_coro_sync

from app.modules.imovel_hub._relacionamentos import exigir_imovel_cadastrado
from app.services import imovel_historico_service as hist

logger = logging.getLogger(__name__)

T_VIDEO = "imovel_video_youtube"
T_IMOVEIS = "imoveis"
#: The history `campo` of every row this module writes.
CAMPO = "video_youtube"
#: Vista's featured-video field of a listing.
CAMPO_VISTA = "VideoDestaque"
ORIGENS = ("julia", "manual", "vista")
#: Our origem -> the `imovel_historico.origem` it is recorded under (and back, for a restored link).
_ORIGEM_HISTORICO = {"julia": "julia", "manual": "usuario", "vista": "vista_sync"}
_ORIGEM_DE_HISTORICO = {"julia": "julia", "usuario": "manual", "vista_sync": "vista", "sistema": "manual"}
#: Who "informs" in the Vista note (`DD/MM/YY <fonte> informa via <canal>: ...`).
_FONTE_NOTA = {"julia": "Julia", "manual": "Usuário", "vista": "NoctusAI"}
MOTIVO_REENVIO = "vídeo do YouTube do imóvel reenviado ao Vista (o envio anterior não havia chegado)"
URL_BASE = "https://www.youtube.com/watch?v="
_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")
_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtube-nocookie.com", "www.youtube-nocookie.com"}

# ── the Vista outcome contract ─────────────────────────────────────────────
ENVIADO = "enviado"
FALHOU_TRANSITORIO = "falhou_transitorio"
FALHOU_PERMANENTE = "falhou_permanente"
NAO_APLICAVEL = "nao_aplicavel"
#: Shown by the page for a video with NO recorded outcome (a row from before outcomes were recorded).
PENDENTE = "pendente"
_ACAO_DO_STATUS = {ENVIADO: "enviado_ao_vista", FALHOU_TRANSITORIO: "envio_vista_reagendado",
                   FALHOU_PERMANENTE: "envio_vista_falhou", NAO_APLICAVEL: "envio_vista_ignorado"}
_STATUS_DA_ACAO = {v: k for k, v in _ACAO_DO_STATUS.items()}
_DESFECHOS = tuple(_ACAO_DO_STATUS.values())
#: `enviado_ao_vista.detalhe` = the ObsVenda line, then (only when the relation write failed) this separator + the warning.
_SEP_AVISO = "\n"

# ── the automatic retry of a transient failure (product job queue, `julia_reengajamento_worker`) ──
JOB_REENVIAR = "imovel_video_youtube.reenviar_vista"
#: Minutes before retry 1, 2, 3 -- then the failure is permanent.
BACKOFF_MIN = (2, 10, 60)
MAX_TENTATIVAS = len(BACKOFF_MIN)
_DETALHE_MAX = 400

#: Vista's duplicidade labels -> our catalog columns (`social_wiring.imoveis`, the Vista mirror).
_CAMPOS_DUPLICIDADE = {
    "cidade": "cidade", "endereco": "logradouro", "logradouro": "logradouro", "endereco numero": "numero", "endereconumero": "numero",
    "numero": "numero", "endereco complemento": "complemento", "complemento": "complemento", "bairro": "bairro", "cep": "cep",
    "uf": "uf", "estado": "uf",
}
_DUPLICIDADE = re.compile(r"campos de duplicidade:\s*(.+)", re.IGNORECASE)


class VideoYoutubeInvalido(ValueError):
    """The value is not a usable YouTube video (bad id/URL, a Short, an unknown origem, no motivo) -- a 422 on the API."""


class VideoYoutubeShort(VideoYoutubeInvalido):
    """A `/shorts/` link (or a `kind` other than `youtube`): a real YouTube video that does NOT belong in this field."""


def _vista(status: str, detalhe: Optional[str] = None, em: Optional[str] = None) -> dict[str, Any]:
    return {"status": status, "detalhe": detalhe, "em": em}


@dataclass(frozen=True)
class ImovelVideoYoutube:
    org_id: str
    codigo: str
    youtube_video_id: str
    youtube_url: str
    origem: str
    upload_job_id: Optional[str] = None
    definido_por: Optional[str] = None
    criado_em: Optional[str] = None
    atualizado_em: Optional[str] = None
    #: The Vista outcome `{status, detalhe, em}` (see the module doc); None = not computed by this call.
    vista: Optional[dict] = None

    def para_api(self) -> dict[str, Any]:
        return {
            "codigo": self.codigo, "youtube_video_id": self.youtube_video_id, "youtube_url": self.youtube_url, "origem": self.origem,
            "upload_job_id": self.upload_job_id, "definido_por": self.definido_por, "criado_em": self.criado_em,
            "atualizado_em": self.atualizado_em, "vista": self.vista,
        }


@dataclass(frozen=True)
class ResultadoReenvio:
    """`status`: enviado | falhou | ja_enviado | enviaria (dry run) | sem_video | origem_vista | obsoleto; `vista` = the outcome;
    `diferencas` = what Vista's read showed out of step ([] = in step; None = Vista was not read); `leitura_vista` = why Vista
    could not be read (the decision then came from the history)."""
    codigo: str
    status: str
    youtube_url: Optional[str]
    dry_run: bool
    vista: Optional[dict] = field(default=None)
    diferencas: Optional[list[str]] = None
    leitura_vista: Optional[str] = None

    def para_api(self) -> dict[str, Any]:
        return {"codigo": self.codigo, "status": self.status, "youtube_url": self.youtube_url, "dry_run": self.dry_run,
                "vista": self.vista, "diferencas": self.diferencas, "leitura_vista": self.leitura_vista}


def url_de(video_id: str) -> str:
    """The canonical watch URL -- the same expression as the table's generated `youtube_url` column."""
    return URL_BASE + video_id


def extrair_video_id(valor: str) -> str:
    """The 11-char video id from a bare id or a YouTube URL (watch?v= / youtu.be / embed / live / v). A Short is refused."""
    texto = (valor or "").strip()
    if _ID.match(texto):
        return texto
    if "://" not in texto:
        texto = "https://" + texto
    try:
        url = urlparse(texto)
    except ValueError as exc:
        raise VideoYoutubeInvalido("Link do YouTube inválido.") from exc
    host = (url.hostname or "").lower()
    partes = [p for p in url.path.split("/") if p]
    candidato: Optional[str] = None
    if host in ("youtu.be", "www.youtu.be"):
        candidato = partes[0] if partes else None
    elif host in _HOSTS:
        if partes and partes[0] == "shorts":
            raise VideoYoutubeShort("Shorts não entram aqui: informe o vídeo padrão (horizontal) do imóvel.")
        if partes[:1] == ["watch"] or not partes:
            candidato = (parse_qs(url.query).get("v") or [None])[0]
        elif len(partes) >= 2 and partes[0] in ("embed", "live", "v"):
            candidato = partes[1]
    if not candidato or not _ID.match(candidato):
        raise VideoYoutubeInvalido("Link do YouTube inválido: informe a URL do vídeo ou o seu ID.")
    return candidato


def _agora() -> str:
    return datetime.now(timezone.utc).isoformat()


def _de_linha(row: dict, vista: Optional[dict] = None) -> ImovelVideoYoutube:
    vid = str(row["youtube_video_id"])
    return ImovelVideoYoutube(
        org_id=str(row["org_id"]), codigo=str(row["codigo"]), youtube_video_id=vid, youtube_url=url_de(vid), origem=str(row["origem"]),
        upload_job_id=str(row["upload_job_id"]) if row.get("upload_job_id") else None,
        definido_por=str(row["definido_por"]) if row.get("definido_por") else None,
        criado_em=row.get("criado_em"), atualizado_em=row.get("atualizado_em"), vista=vista,
    )


def _motivo(motivo: Optional[str]) -> str:
    m = " ".join(str(motivo or "").split())
    if not m:
        raise VideoYoutubeInvalido("Informe o motivo: toda alteração do vídeo do imóvel é registrada com o motivo.")
    return m


def _cortar(texto: str) -> str:
    texto = " ".join(str(texto or "").split())
    return texto if len(texto) <= _DETALHE_MAX else texto[: _DETALHE_MAX - 3] + "..."


def _detalhe_api(status: str, detalhe: Optional[str]) -> Optional[str]:
    """What the API shows: for `enviado` only the relation warning (the recorded note line is audit, not a message)."""
    if status != ENVIADO:
        return detalhe
    return detalhe.split(_SEP_AVISO, 1)[1] if detalhe and _SEP_AVISO in detalhe else None


def _transitorio(exc: BaseException) -> Optional[str]:
    """A short pt-BR reason when `exc` is worth retrying (Vista unavailable), else None."""
    if isinstance(exc, (VistaTimeout, rate_limit.RetryLater)):
        return "o Vista não respondeu a tempo"
    if isinstance(exc, VistaRateLimited):
        return "o Vista pediu para aguardar (limite de requisições)"
    if isinstance(exc, VistaUpstreamError) and not isinstance(exc, VistaRecordUnpublished):
        if exc.status == 0:
            return "sem conexão com o Vista"
        if exc.status >= 500:
            return f"o Vista está indisponível (HTTP {exc.status})"
    return None


def _provider_padrao(org_id: Any) -> Any:
    from app.services import vista_credenciais

    return vista_credenciais.adapter_da_org(org_id)


# ── the retry queue (module slot bound by `julia_reengajamento_worker.build_worker`) ──
_repo: Any = None


def registrar_repo(repo: Any) -> None:
    global _repo
    _repo = repo


def _agendar_padrao(payload: dict, quando: datetime, dedupe_key: str) -> None:
    repo = _repo
    if repo is None:
        from noctusai_lib.domain.jobs import make_job_repository

        from app.dependencies import get_admin_client

        repo = make_job_repository(supabase_client=get_admin_client(), schema_name="social_wiring")
    run_coro_sync(lambda: repo.enqueue(type=JOB_REENVIAR, payload=payload, max_retries=0, scheduled_for=quando, dedupe_key=dedupe_key))


def _notificar_padrao(org_id: Any, codigo: str, youtube_url: str, detalhe: str) -> None:
    from app.dependencies import get_admin_client
    from app.services.notification_service import build_notification_service

    servico = build_notification_service(get_admin_client())
    run_coro_sync(lambda: servico.notify_video_youtube_vista_falhou(
        org_id=UUID(str(org_id)), codigo=codigo, youtube_url=youtube_url, detalhe=detalhe))


class ImovelVideoYoutubeService:
    def __init__(
        self, client: Any, *, vista_provider: Callable[[Any], Any] = _provider_padrao,
        agendar: Callable[[dict, datetime, str], None] = _agendar_padrao,
        notificar: Callable[[Any, str, str, str], None] = _notificar_padrao,
        agora: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ) -> None:
        self._db = client
        self._vista_provider = vista_provider
        self._agendar = agendar
        self._notificar = notificar
        self._agora = agora

    # ── reads ──────────────────────────────────────────────────────────────
    def _linha(self, org_id: Any, codigo: str) -> Optional[dict]:
        rows = (self._db.table(T_VIDEO).select("*").eq("org_id", str(org_id)).eq("codigo", codigo).limit(1).execute().data or [])
        return rows[0] if rows else None

    def _historico(self, org_id: Any, codigo: str) -> list[dict]:
        rows = (self._db.table(hist.T_HISTORICO).select("*").eq("org_id", str(org_id)).eq("codigo_canonical", codigo)
                .eq("campo", CAMPO).execute().data or [])
        return [r for _, r in sorted(((str(r.get("ocorrido_em") or ""), i), r) for i, r in enumerate(rows))]

    def _estado_vista(self, org_id: Any, codigo: str, row: dict) -> dict:
        """The latest recorded outcome for THIS video (`pendente` when none: a row from before outcomes were recorded)."""
        if str(row.get("origem")) == "vista":
            return _vista(NAO_APLICAVEL, "O vídeo veio do Vista.")
        url = url_de(str(row["youtube_video_id"]))
        ultimos = [r for r in self._historico(org_id, codigo) if r.get("acao") in _DESFECHOS and r.get("valor_novo") == url]
        if not ultimos:
            return _vista(PENDENTE)
        r = ultimos[-1]
        status = _STATUS_DA_ACAO[r["acao"]]
        return _vista(status, _detalhe_api(status, r.get("detalhe")), r.get("ocorrido_em"))

    def obter(self, org_id: UUID | str, codigo: str) -> Optional[ImovelVideoYoutube]:
        """The imóvel's published video with its Vista state, or None (an unknown código is simply None here -- reads never 404)."""
        canonico = (codigo or "").strip().upper()
        if not canonico:
            return None
        row = self._linha(org_id, canonico)
        return _de_linha(row, self._estado_vista(org_id, canonico, row)) if row else None

    # ── writes ─────────────────────────────────────────────────────────────
    def definir(
        self, org_id: UUID | str, codigo: str, *, youtube_video_id: str, origem: str, motivo: str,
        upload_job_id: Optional[UUID | str] = None, definido_por: Optional[UUID | str] = None, kind: Optional[str] = None,
    ) -> ImovelVideoYoutube:
        """`kind` (optional, the Vídeos Prontos video kind): anything but `youtube` (a Short) is refused before any write."""
        if kind is not None and kind != "youtube":
            raise VideoYoutubeShort(f"Só o vídeo horizontal (kind 'youtube') entra no imóvel; recebido kind {kind!r}.")
        if origem not in ORIGENS:
            raise VideoYoutubeInvalido(f"origem {origem!r} inválida (use {', '.join(ORIGENS)}).")
        vid = extrair_video_id(youtube_video_id)
        m = _motivo(motivo)
        canonico = exigir_imovel_cadastrado(self._db, UUID(str(org_id)), codigo)
        atual = self._linha(org_id, canonico)
        if atual and str(atual["youtube_video_id"]) == vid:
            # the same video again (a retried upload): nothing to record, nothing to send -- the latest known outcome
            return _de_linha(atual, self._estado_vista(org_id, canonico, atual))
        agora = _agora()
        linha = {
            "org_id": str(org_id), "codigo": canonico, "youtube_video_id": vid, "origem": origem,
            "upload_job_id": str(upload_job_id) if upload_job_id else None, "definido_por": str(definido_por) if definido_por else None,
            "atualizado_em": agora,
        }
        if not atual:
            linha["criado_em"] = agora
        gravada = (self._db.table(T_VIDEO).upsert(linha, on_conflict="org_id,codigo").execute().data or [None])[0] or {**(atual or {}), **linha}
        anterior = url_de(str(atual["youtube_video_id"])) if atual else None
        novo = url_de(vid)
        hist.registrar(self._db, org_id, canonico, origem=_ORIGEM_HISTORICO[origem], acao="video_youtube_definido", campo=CAMPO,
                       anterior=anterior, novo=novo, ator=definido_por, detalhe=m)
        if origem == "vista":
            return _de_linha(gravada, _vista(NAO_APLICAVEL, "O vídeo veio do Vista."))
        vista = self._enviar_ao_vista(org_id, canonico, novo, anterior, motivo=m, origem=origem, ator=definido_por)
        return _de_linha(gravada, vista)

    def _anterior_substituido(self, org_id: Any, codigo: str, url: str) -> Optional[tuple[str, str]]:
        """The link `url` REPLACED (`valor_anterior` of the `video_youtube_definido` that set it) and the origem it had, or None."""
        definicoes = [r for r in self._historico(org_id, codigo) if r.get("acao") == "video_youtube_definido" and r.get("valor_novo") == url]
        if not definicoes:
            return None
        ultimo = definicoes[-1]
        anterior = ultimo.get("valor_anterior")
        if not anterior or anterior == url:
            return None
        origens = [r.get("origem") for r in self._historico(org_id, codigo)
                   if r.get("acao") == "video_youtube_definido" and r.get("valor_novo") == anterior]
        return str(anterior), _ORIGEM_DE_HISTORICO.get(str(origens[-1]) if origens else "sistema", "manual")

    def remover(self, org_id: UUID | str, codigo: str, *, motivo: str, definido_por: Optional[UUID | str] = None) -> Optional[ImovelVideoYoutube]:
        """Undo the imóvel's video (see the module doc): the REMOVED value with the Vista outcome; None when there was none."""
        m = _motivo(motivo)
        canonico = exigir_imovel_cadastrado(self._db, UUID(str(org_id)), codigo)
        atual = self._linha(org_id, canonico)
        if not atual:
            return None
        removido = _de_linha(atual)
        restaurar = self._anterior_substituido(org_id, canonico, removido.youtube_url)
        origem_hist = "usuario" if definido_por else "sistema"
        if restaurar:
            link, origem_anterior = restaurar
            self._db.table(T_VIDEO).upsert({
                "org_id": str(org_id), "codigo": canonico, "youtube_video_id": extrair_video_id(link), "origem": origem_anterior,
                "upload_job_id": None, "definido_por": str(definido_por) if definido_por else None, "atualizado_em": _agora(),
            }, on_conflict="org_id,codigo").execute()
        else:
            self._db.table(T_VIDEO).delete().eq("org_id", str(org_id)).eq("codigo", canonico).execute()
        hist.registrar(self._db, org_id, canonico, origem=origem_hist, acao="video_youtube_removido", campo=CAMPO,
                       anterior=removido.youtube_url, novo=restaurar[0] if restaurar else None, ator=definido_por, detalhe=m)
        vista = self._remover_no_vista(org_id, canonico, removido.youtube_url, restaurar[0] if restaurar else None, motivo=m,
                                       ator=definido_por, origem_hist=origem_hist)
        return replace(removido, vista=vista)

    # ── Vista write-back ───────────────────────────────────────────────────
    def _enviar_ao_vista(
        self, org_id: Any, codigo: str, url: str, anterior: Optional[str], *, motivo: str, origem: str, ator: Any,
        origem_historico: Optional[str] = None, tentativa: int = 0, realinhar: bool = False,
    ) -> dict:
        """Set the new link in Vista (root + relation + the note naming the old one); the outcome lands in the history, never raised.
        `realinhar` = re-apply the whole contract against what Vista holds now (`realinhar_video_destaque`, the resend)."""
        oh = origem_historico or _ORIGEM_HISTORICO[origem]

        def _escrever(adapter: Any) -> Any:
            metodo = adapter.realinhar_video_destaque if realinhar else adapter.substituir_video_destaque
            return run_coro_sync(lambda: metodo(
                codigo, url, motivo=motivo, autor="NoctusAI", canal="YouTube", fonte=_FONTE_NOTA[origem], finalidade="venda"))

        payload = {"operacao": "definir", "org_id": str(org_id), "codigo": codigo, "youtube_video_id": extrair_video_id(url)}
        return self._executar(org_id, codigo, _escrever, novo=url, anterior=anterior, ator=ator, origem_hist=oh, tentativa=tentativa,
                              payload=payload)

    def _remover_no_vista(
        self, org_id: Any, codigo: str, removido: str, restaurar: Optional[str], *, motivo: str, ator: Any, origem_hist: str,
        tentativa: int = 0,
    ) -> dict:
        def _escrever(adapter: Any) -> Any:
            return run_coro_sync(lambda: adapter.remover_video_destaque(
                codigo, removido, restaurar=restaurar, motivo=motivo, autor="NoctusAI", canal="NoctusAI",
                fonte="Usuário" if ator else "NoctusAI", finalidade="venda"))

        payload = {"operacao": "remover", "org_id": str(org_id), "codigo": codigo, "removido": removido, "restaurar": restaurar,
                   "motivo": motivo}
        return self._executar(org_id, codigo, _escrever, novo=restaurar, anterior=removido, ator=ator, origem_hist=origem_hist,
                              tentativa=tentativa, payload=payload)

    def _executar(
        self, org_id: Any, codigo: str, escrever: Callable[[Any], Any], *, novo: Optional[str], anterior: Optional[str], ator: Any,
        origem_hist: str, tentativa: int, payload: dict,
    ) -> dict:
        def _registrar(status: str, detalhe: Optional[str]) -> dict:
            hist.registrar(self._db, org_id, codigo, origem=origem_hist, acao=_ACAO_DO_STATUS[status], campo=CAMPO,
                           anterior=anterior, novo=novo, ator=ator, detalhe=detalhe)
            return _vista(status, _detalhe_api(status, detalhe), _agora())

        try:
            adapter = self._vista_provider(org_id)
        except VistaConfigError:  # also an `IntegrationNotConfigured` (a marker, not an exception class)
            return _registrar(NAO_APLICAVEL, "A empresa não tem o Vista configurado: o vídeo ficou só no NoctusAI.")
        try:
            feito = escrever(adapter)
        except Exception as exc:  # classified below; Vista's message is sanitized, the key never recorded
            logger.warning("imovel video youtube: Vista write of %s failed org=%s (%s)", codigo, org_id, type(exc).__name__)
            motivo_transitorio = _transitorio(exc)
            if motivo_transitorio and tentativa < MAX_TENTATIVAS:
                minutos = BACKOFF_MIN[tentativa]
                quando = self._agora() + timedelta(minutes=minutos)
                proxima = {**payload, "tentativa": tentativa + 1}
                chave = f"vista-video:{org_id}:{codigo}:{payload.get('youtube_video_id') or payload.get('removido')}:t{tentativa + 1}"
                try:
                    self._agendar(proxima, quando, chave)
                except Exception as erro_fila:  # no queue => the failure is permanent, said so
                    logger.error("imovel video youtube: retry of %s could not be queued (%s)", codigo, type(erro_fila).__name__)
                    return self._permanente(org_id, codigo, novo or anterior, _registrar,
                                            f"Vista indisponível ({motivo_transitorio}) e a nova tentativa não pôde ser agendada.")
                return _registrar(FALHOU_TRANSITORIO, f"Vista indisponível ({motivo_transitorio}); nova tentativa automática em "
                                                      f"{minutos} min (tentativa {tentativa + 1} de {MAX_TENTATIVAS}).")
            if motivo_transitorio:
                return self._permanente(org_id, codigo, novo or anterior, _registrar,
                                        f"O Vista seguiu indisponível depois de {MAX_TENTATIVAS} novas tentativas ({motivo_transitorio}).")
            return self._permanente(org_id, codigo, novo or anterior, _registrar, self._detalhe_permanente(org_id, codigo, exc, adapter))
        nota = str(getattr(feito, "nota", "") or "")
        raiz_erro = getattr(feito, "raiz_erro", None)
        relacao_parcial = getattr(feito, "relacao", None) == RELACAO_FALHOU and bool(getattr(feito, "relacao_parcial", False))
        if raiz_erro:  # ONE10520: the root PUT refused for duplicity, the relation (what the site shows) landed anyway
            lista = (f"Lista de vídeos do Vista atualizada só em parte ({getattr(feito, 'relacao_erro', '') or 'erro'})"
                     if relacao_parcial else "Lista de vídeos do Vista atualizada")
            detalhe = _cortar(f"{lista}; campo VideoDestaque (e a nota nas observações) recusado pelo "
                              f"Vista por duplicidade{self._duplicidade_com(org_id, codigo, raiz_erro, adapter)}. O cadastro do "
                              "Vista aceita a mesma alteração pela tela; a API não tem opção documentada para pular essa checagem.")
            try:
                self._notificar(org_id, codigo, novo or anterior or "-", detalhe)
            except Exception as exc:  # the history row below records the partial outcome; the notice is best effort, logged
                logger.error("imovel video youtube: owner notice for %s failed (%s)", codigo, type(exc).__name__)
            return _registrar(ENVIADO, _SEP_AVISO + detalhe)  # nothing was noted in Vista: the whole detail is the warning
        if relacao_parcial:  # each relation step ran on its own: say what landed and what did not (ONE8048, 2026-12-16)
            aviso = ("Link gravado no campo VideoDestaque do Vista; a lista de vídeos do imóvel no Vista foi atualizada só em parte"
                     f" ({_cortar(getattr(feito, 'relacao_erro', '') or 'erro')}).")
            return _registrar(ENVIADO, nota + _SEP_AVISO + aviso)
        if getattr(feito, "relacao", None) == RELACAO_FALHOU:
            aviso = ("Link gravado no campo VideoDestaque do Vista, mas a lista de vídeos do imóvel no Vista não foi atualizada"
                     f" ({_cortar(getattr(feito, 'relacao_erro', '') or 'erro')}).")
            return _registrar(ENVIADO, nota + _SEP_AVISO + aviso)
        return _registrar(ENVIADO, nota or None)

    def _permanente(self, org_id: Any, codigo: str, url: Optional[str], registrar: Callable[[str, Optional[str]], dict], detalhe: str) -> dict:
        resultado = registrar(FALHOU_PERMANENTE, _cortar(detalhe))
        try:
            self._notificar(org_id, codigo, url or "-", resultado["detalhe"])
        except Exception as exc:  # the history row above already records the failure; the notice is best effort, logged
            logger.error("imovel video youtube: owner notice for %s failed (%s)", codigo, type(exc).__name__)
        return resultado

    def _duplicidade_com(self, org_id: Any, codigo: str, mensagem: str, adapter: Any) -> str:
        """` com CA0437 (suspenso)`: the record(s) Vista names (`{'Codigo': ...}`), each with its status READ from Vista (the
        per-property read sees suspended/unpublished listings); without a named record, our catalog's address match (a hint)."""
        nomeados = [c for c in codigos_duplicados(mensagem) if c.upper() != codigo.upper()]
        if not nomeados:
            provaveis = self._duplicados_provaveis(org_id, codigo, mensagem)
            return f" (prováveis cadastros duplicados no Vista: {', '.join(provaveis)})" if provaveis else ""
        partes = []
        for c in nomeados[:3]:
            try:
                outro = run_coro_sync(lambda c=c: adapter.refresh_imovel(c))
            except Exception as exc:  # the name alone still helps; the status read is a hint
                logger.warning("imovel video youtube: status read of duplicate %s failed (%s)", c, type(exc).__name__)
                partes.append(c)
                continue
            estado = [str(getattr(outro, "status", None) or "").strip().lower()]
            if getattr(outro, "exibir_no_site", None) is False:
                estado.append("fora do site")
            estado = [e for e in estado if e]
            partes.append(f"{c} ({', '.join(estado)})" if estado else c)
        return f" com {', '.join(partes)}"

    def _detalhe_permanente(self, org_id: Any, codigo: str, exc: BaseException, adapter: Any = None) -> str:
        if isinstance(exc, VistaRecordUnpublished):
            return ("O imóvel não está publicado no Vista (Exibir no site = Não) e o Vista não aceita alterar um imóvel assim. "
                    "Publique o imóvel no Vista e use \"Reenviar ao Vista\".")
        mensagem = mensagem_vista(getattr(exc, "body", None)) if isinstance(exc, VistaUpstreamError) else None
        status = getattr(exc, "status", None)
        if not mensagem:
            return f"O Vista recusou a alteração ({type(exc).__name__}{f', HTTP {status}' if status else ''})."
        detalhe = f"O Vista recusou a alteração (HTTP {status}): {mensagem}" if status else f"O Vista recusou a alteração: {mensagem}"
        if "duplicidade" in mensagem.lower():
            com = self._duplicidade_com(org_id, codigo, mensagem, adapter) if adapter is not None else ""
            if com.startswith(" com "):
                detalhe += f" Cadastro apontado pelo Vista como duplicado: {com[5:]}."
            else:
                candidatos = self._duplicados_provaveis(org_id, codigo, mensagem)
                if candidatos:
                    detalhe += f" Prováveis cadastros duplicados no Vista: {', '.join(candidatos)}."
        return detalhe

    def _duplicados_provaveis(self, org_id: Any, codigo: str, mensagem: str) -> list[str]:
        """The other códigos of our Vista catalog that match this listing on every field Vista named as duplicated."""
        m = _DUPLICIDADE.search(mensagem)
        if not m:
            return []
        colunas: list[str] = []
        for rotulo in re.split(r"[,;]", m.group(1)):
            chave = " ".join(rotulo.strip().rstrip(".").lower().split())
            coluna = _CAMPOS_DUPLICIDADE.get(chave)
            if coluna and coluna not in colunas:
                colunas.append(coluna)
        if not colunas:
            return []
        try:
            proprio = (self._db.table(T_IMOVEIS).select(",".join(["codigo", *colunas])).eq("org_id", str(org_id)).eq("codigo", codigo)
                       .limit(1).execute().data or [])
            if not proprio or not all(proprio[0].get(c) for c in colunas):
                return []
            consulta = self._db.table(T_IMOVEIS).select("codigo").eq("org_id", str(org_id))
            for c in colunas:
                consulta = consulta.eq(c, proprio[0][c])
            achados = consulta.limit(6).execute().data or []
        except Exception as exc:  # the candidates are a hint; the refusal itself is already recorded
            logger.warning("imovel video youtube: duplicate lookup for %s failed (%s)", codigo, type(exc).__name__)
            return []
        return sorted({str(r["codigo"]) for r in achados if str(r.get("codigo")) != codigo})[:5]

    def _ultimo_desfecho(self, org_id: Any, codigo: str, url: str) -> Optional[str]:
        """The latest send outcome action recorded for THIS video url, or None."""
        desfechos = [r["acao"] for r in self._historico(org_id, codigo) if r.get("acao") in _DESFECHOS and r.get("valor_novo") == url]
        return desfechos[-1] if desfechos else None

    def _ler_vista(self, org_id: Any, codigo: str, url: str) -> tuple[Optional[Any], Optional[str]]:
        """`(DiferencasVideo, None)` from a READ of Vista, or `(None, why)` when Vista could not be read (never raised)."""
        try:
            adapter = self._vista_provider(org_id)
        except VistaConfigError:
            return None, "A empresa não tem o Vista configurado."
        try:
            return run_coro_sync(lambda: adapter.verificar_video_destaque(codigo, url, finalidade="venda")), None
        except Exception as exc:  # the decision falls back to the history; the reason is reported, the key never
            logger.warning("imovel video youtube: Vista read of %s failed org=%s (%s)", codigo, org_id, type(exc).__name__)
            if isinstance(exc, VistaRecordUnpublished):
                return None, "Não foi possível ler o Vista: o imóvel não está publicado no Vista (Exibir no site = Não)."
            return None, f"Não foi possível ler o Vista ({_cortar(erro_vista(exc))})."

    def reenviar_ao_vista(
        self, org_id: UUID | str, codigo: str, *, dry_run: bool = False, tentativa: int = 0, youtube_video_id: Optional[str] = None,
    ) -> "ResultadoReenvio":
        """Bring Vista in step with the CURRENT field video, decided by READING Vista (fallback: the history); idempotent (see the
        module doc). `youtube_video_id` + `tentativa` = a queued retry: a video replaced since then is `obsoleto` (nothing sent)."""
        canonico = exigir_imovel_cadastrado(self._db, UUID(str(org_id)), codigo)
        atual = self._linha(org_id, canonico)
        if not atual:
            return ResultadoReenvio(canonico, "sem_video", None, dry_run, _vista(NAO_APLICAVEL, "O imóvel não tem vídeo."))
        video = _de_linha(atual)
        if youtube_video_id and youtube_video_id != video.youtube_video_id:
            return ResultadoReenvio(canonico, "obsoleto", video.youtube_url, dry_run, self._estado_vista(org_id, canonico, atual))
        if video.origem == "vista":
            return ResultadoReenvio(canonico, "origem_vista", video.youtube_url, dry_run, _vista(NAO_APLICAVEL, "O vídeo veio do Vista."))
        lido, leitura = self._ler_vista(org_id, canonico, video.youtube_url)
        diferencas = list(lido.diferencas) if lido is not None else None
        if lido is not None and lido.alinhado:
            return ResultadoReenvio(canonico, "ja_enviado", video.youtube_url, dry_run, self._estado_vista(org_id, canonico, atual), [])
        if lido is None and self._ultimo_desfecho(org_id, canonico, video.youtube_url) == "enviado_ao_vista":
            return ResultadoReenvio(canonico, "ja_enviado", video.youtube_url, dry_run, self._estado_vista(org_id, canonico, atual),
                                    None, leitura)
        if dry_run:
            return ResultadoReenvio(canonico, "enviaria", video.youtube_url, True, self._estado_vista(org_id, canonico, atual),
                                    diferencas, leitura)
        substituido = self._anterior_substituido(org_id, canonico, video.youtube_url)
        vista = self._enviar_ao_vista(org_id, canonico, video.youtube_url, substituido[0] if substituido else None,
                                      motivo=MOTIVO_REENVIO, origem=video.origem, ator=None, origem_historico="sistema",
                                      tentativa=tentativa, realinhar=lido is not None)
        return ResultadoReenvio(canonico, "enviado" if vista["status"] == ENVIADO else "falhou", video.youtube_url, False, vista,
                                diferencas, leitura)

    def executar_job(self, payload: dict) -> dict:
        """One queued retry (`JOB_REENVIAR`). `definir` re-sends the current video; `remover` re-applies the Vista undo only while
        our row still shows the removal (absent, or the restored link) -- a later change made it moot."""
        org_id, codigo, tentativa = payload["org_id"], str(payload["codigo"]), int(payload.get("tentativa") or 0)
        if payload.get("operacao") == "remover":
            atual = self._linha(org_id, codigo)
            restaurar = payload.get("restaurar")
            atual_url = url_de(str(atual["youtube_video_id"])) if atual else None
            if atual_url != restaurar:
                return _vista(NAO_APLICAVEL, "Obsoleto: o vídeo do imóvel mudou depois da remoção.")
            return self._remover_no_vista(org_id, codigo, str(payload["removido"]), restaurar, motivo=str(payload.get("motivo") or ""),
                                          ator=None, origem_hist="sistema", tentativa=tentativa)
        return self.reenviar_ao_vista(org_id, codigo, tentativa=tentativa, youtube_video_id=payload.get("youtube_video_id")).vista or {}


def build_imovel_video_youtube_service(
    client: Any, *, vista_provider: Optional[Callable[[Any], Any]] = None, agendar: Optional[Callable[[dict, datetime, str], None]] = None,
    notificar: Optional[Callable[[Any, str, str, str], None]] = None,
) -> ImovelVideoYoutubeService:
    """The service over the `social_wiring`-scoped client. `vista_provider(org_id) -> adapter` defaults to the org's Real Vista
    adapter (`vista_credenciais.adapter_da_org`; `VistaConfigError` without a credential -> `nao_aplicavel`); `agendar` queues a
    retry on the product job queue; `notificar` sends the owner notice of a permanent failure."""
    return ImovelVideoYoutubeService(client, vista_provider=vista_provider or _provider_padrao, agendar=agendar or _agendar_padrao,
                                     notificar=notificar or _notificar_padrao)


def handlers(*, client_provider: Callable[[], Any]) -> dict[str, Callable[[Any], Any]]:
    """The worker handler of `JOB_REENVIAR` (registered by `julia_reengajamento_worker.build_worker`)."""
    async def _reenviar(job: Any) -> None:
        servico = build_imovel_video_youtube_service(client_provider())
        vista = await asyncio.to_thread(servico.executar_job, dict(job.payload or {}))
        logger.info("imovel video youtube %s job=%s -> %s", job.type, job.id, (vista or {}).get("status"))

    return {JOB_REENVIAR: _reenviar}


__all__ = [
    "BACKOFF_MIN", "CAMPO", "CAMPO_VISTA", "ENVIADO", "FALHOU_PERMANENTE", "FALHOU_TRANSITORIO", "ImovelVideoYoutube",
    "ImovelVideoYoutubeService", "JOB_REENVIAR", "MAX_TENTATIVAS", "MOTIVO_REENVIO", "NAO_APLICAVEL", "ORIGENS", "PENDENTE",
    "ResultadoReenvio", "VideoYoutubeInvalido", "VideoYoutubeShort", "build_imovel_video_youtube_service", "extrair_video_id",
    "handlers", "registrar_repo", "url_de",
]
