"""Fakes for Julia "Vídeos Prontos" (julia-videos-prontos-youtube S2): every collaborator of
`JuliaVideosProntosService` -- the repository (with the open-slot partial UNIQUE index of migration 372), the job queue
(dedupe keys), the YouTube `UploadService` (one `upload_jobs` table; the opt-in per-file skip of an already-published
Drive file), the metadata resolver, S1's property-field service, the owner notifier, the group sender and the event
emitter -- plus a `World` wiring them. The property-video lifecycle is the REAL `ProductVideoLifecycle` over a fake
job lookup / YouTube privacy call / catalog mirror (the supersede rule itself is exercised, not faked)."""
from __future__ import annotations

import asyncio
import contextlib
from dataclasses import replace, dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import UUID, uuid4

from app.modules.youtube.services.upload import BatchChild, BatchQueued, SkippedFile, UploadServiceError
from app.modules.youtube.services.upload_metadata import PropertyNotFound
from app.modules.youtube.services.video_lifecycle import ProductVideoLifecycle
from app.modules.youtube.services.youtube import YouTubeServiceError
from app.services.imovel_video_youtube_service import VideoYoutubeShort, extrair_video_id, ImovelVideoYoutube, url_de
from app.services import gdrive_service
from app.services import julia_videos_prontos_service as svc

ORG = "11111111-1111-1111-1111-111111111111"
CONN = "22222222-2222-2222-2222-222222222222"
GRUPO = "120363369180055435@g.us"
EDITOR = "5541999990000@c.us"
OUTRO = "5541988880000@c.us"
PASTA_A = "https://drive.google.com/drive/folders/1AbCdEfGhIjKlMnOpQrStUvWxYz012345?usp=sharing"
ID_A = "1AbCdEfGhIjKlMnOpQrStUvWxYz012345"
PASTA_B = "https://drive.google.com/drive/folders/1ZyXwVuTsRqPoNmLkJiHgFeDcBa98765"
ID_B = "1ZyXwVuTsRqPoNmLkJiHgFeDcBa98765"


def run(coro):
    return asyncio.run(coro)


# ─── fakes ──────────────────────────────────────────────────────────────────
class FakeRepo:
    """In memory, with migration 372's guard: one OPEN slot per (org, chat, sender) (an insert that would break it is
    refused) and migration 431's: one stored message per (org, chat, message id)."""

    def __init__(self, uploads: "FakeUpload") -> None:
        self.rows: dict[str, dict] = {}
        self.mensagens: dict[str, dict] = {}
        self.eventos: list[tuple[str, str, str]] = []  # (id, de, para)
        self.dados_transicoes: list[tuple[str, str, dict]] = []  # (id, para, dados)
        self.configs: dict[str, dict] = {}
        self.uploads = uploads
        self.agora = None  # the World's clock (`created_at` of a new submission, the column's DEFAULT now())

    def config_ativa(self, connection_id, chat_id):
        return next((c for c in self.configs.values() if c["connection_id"] == str(connection_id)
                     and c["chat_id"] == chat_id and c["ativo"]), None)

    def config_da_org(self, org_id):
        return self.configs.get(str(org_id))

    def aberta(self, org_id, chat_id, remetente):
        return next((dict(r) for r in self.rows.values() if r["org_id"] == str(org_id) and r["chat_id"] == chat_id
                     and r["remetente"] == remetente and r["status"] == svc.AGUARDANDO), None)

    def mensagem_ja_vista(self, org_id, chat_id, mensagem_id):
        return any(mensagem_id in r["ids_mensagens"] for r in self.rows.values()
                   if r["org_id"] == str(org_id) and r["chat_id"] == chat_id and r["status"] != svc.CORRIGIDA)

    def anular_jobs(self, job_ids, motivo):
        for jid in job_ids:
            self.uploads.jobs[str(jid)].update(status="failed", error_message=motivo)

    def obter(self, submissao_id):
        r = self.rows.get(str(submissao_id))
        return dict(r) if r else None

    def criar(self, org_id, row):
        if self.aberta(org_id, row["chat_id"], row["remetente"]) is not None:
            return None  # julia_videos_prontos_submissoes_aberta_uq
        rid = str(uuid4())
        criada = (self.agora() if self.agora else datetime.now(timezone.utc)).isoformat()
        self.rows[rid] = {"id": rid, "org_id": str(org_id), "batch_id": None, "tentativas_retry": 0, "motivo": None,
                          "erro": None, "video_imovel_youtube_id": None, "created_at": criada, **row}
        self.eventos.append((rid, None, svc.AGUARDANDO))
        return dict(self.rows[rid])

    def registrar_mensagem(self, org_id, row):
        if any(m["org_id"] == str(org_id) and m["chat_id"] == row["chat_id"] and m["mensagem_id"] == row["mensagem_id"]
               for m in self.mensagens.values()):
            return None  # julia_videos_prontos_mensagens_msg_uq
        mid = str(uuid4())
        self.mensagens[mid] = {"id": mid, "org_id": str(org_id), "submissao_id": None, **row}
        return dict(self.mensagens[mid])

    def mensagens_livres(self, org_id, chat_id, remetente):
        livres = [dict(m) for m in self.mensagens.values() if m["org_id"] == str(org_id) and m["chat_id"] == chat_id
                  and m["remetente"] == remetente and m["submissao_id"] is None]
        return sorted(livres, key=lambda m: m["enviada_em"])

    def vincular_mensagens(self, ids, submissao_id):
        n = 0
        for i in ids:
            m = self.mensagens.get(str(i))
            if m is not None and m["submissao_id"] is None:
                m["submissao_id"] = str(submissao_id)
                n += 1
        return n

    def mensagens_da_submissao(self, submissao_id):
        return sorted((dict(m) for m in self.mensagens.values() if m["submissao_id"] == str(submissao_id)),
                      key=lambda m: m["enviada_em"])

    def liberar_mensagens(self, submissao_id):
        n = 0
        for m in self.mensagens.values():
            if m["submissao_id"] == str(submissao_id):
                m["submissao_id"] = None
                n += 1
        return n

    def incompletas(self, org_id, chat_id, remetente):
        return [dict(r) for r in self.rows.values() if r["org_id"] == str(org_id) and r["chat_id"] == chat_id
                and r["remetente"] == remetente and r["status"] == svc.INCOMPLETO]

    def atualizar(self, submissao_id, campos):
        self.rows[str(submissao_id)].update(campos)

    def transicionar(self, org_id, submissao_id, *, de, para, evento, dados, ator_id=None):
        r = self.rows.get(str(submissao_id))
        if r is None or r["status"] != de:
            return False
        r["status"] = para
        self.eventos.append((r["id"], de, para))
        self.dados_transicoes.append((r["id"], para, dict(dados or {})))
        return True

    def dados_de(self, submissao_id, para):
        """The transition data of the LAST move of `submissao_id` to `para`."""
        return next(d for i, p, d in reversed(self.dados_transicoes) if i == str(submissao_id) and p == para)

    def jobs_do_lote(self, batch_id):
        return [dict(j) for j in self.uploads.jobs.values() if j["batch_id"] == str(batch_id)]

    def listar(self, org_id, limite):
        return [dict(r) for r in self.rows.values() if r["org_id"] == str(org_id)][:limite]

    def processando(self):
        return [dict(r) for r in self.rows.values() if r["status"] == svc.PROCESSANDO]


class FakeJobs:
    def __init__(self) -> None:
        self.fila: list[dict] = []
        self._chaves: set[str] = set()

    async def enqueue(self, *, type, payload, max_retries=3, scheduled_for=None, dedupe_key=None):
        if dedupe_key in self._chaves:
            return None
        self._chaves.add(dedupe_key)
        self.fila.append({"type": type, "payload": dict(payload), "scheduled_for": scheduled_for, "dedupe_key": dedupe_key})
        return self.fila[-1]

    def do_tipo(self, tipo):
        return [j for j in self.fila if j["type"] == tipo]


@dataclass
class Video:
    nome: str
    formato: str  # youtube | shorts
    falhas: int = 0  # how many runs fail before it publishes
    file_id: Optional[str] = None  # the Drive file id (default: derived from the name -- the same file on every post)
    tamanho: int = 100
    arquivo: Optional[str] = None  # the Drive file name the pre-upload conferência reads (default: `nome` + the code)

    @property
    def drive_id(self) -> str:
        return self.file_id or f"drv_{self.nome}"


class MorteDoProcesso(BaseException):
    """The container restart: the thread running the upload is gone (no `except Exception` ever sees it)."""


class FakeUpload:
    """The `UploadService` slice: one `upload_jobs` row per video of the folder; `run_upload_job` publishes it (with
    the worker's `target_format`) or flips it to failed, as scripted."""

    def __init__(self) -> None:
        self.pastas: dict[str, list[Video] | Exception] = {}
        self.jobs: dict[str, dict] = {}
        self.roteiro: dict[str, Video] = {}
        self.execucoes: list[str] = []
        self.retentados: list[str] = []
        self.fanouts = 0
        self.skip_pedido: list[bool] = []
        self.codigo_pedido: list = []  # the fan-out's own name check (gdrive_service) is exercised in test_video_lifecycle
        self.interrompidos: list[str] = []
        self.morrer_em: set[str] = set()  # video names whose run dies with the process (mid-upload)
        self._seq = 0

    def _novo_job(self, **campos) -> dict:
        self._seq += 1
        jid = str(uuid4())
        self.jobs[jid] = {"id": jid, "status": "queued", "youtube_video_id": None, "target_format": "unknown",
                          "privacy_status": "public", "seq": self._seq, **campos}
        return self.jobs[jid]

    def publicado_antes(self, codigo: str, nome: str, formato: str, *, file_id: Optional[str] = None,
                        tamanho: int = 100, privacy: str = "public") -> dict:
        """A video of the property published by an EARLIER upload (another batch)."""
        return self._novo_job(batch_id=str(uuid4()), product_code=codigo, file_name=nome, status="published",
                              youtube_video_id=f"yt_{nome}", target_format=formato,
                              source_file_id=file_id or f"drv_{nome}", file_size_bytes=tamanho, privacy_status=privacy)

    def queue_drive_folder_upload(self, *, org_id, created_by, metadata, drive_folder_url,
                                  skip_published_for_product=False, expected_product_code=None):
        self.fanouts += 1
        self.skip_pedido.append(skip_published_for_product)
        conteudo = self.pastas.get(gdrive_service.parse_folder_id(drive_folder_url), [])
        if isinstance(conteudo, Exception):
            raise UploadServiceError("Drive folder fanout failed") from conteudo
        self.codigo_pedido.append(expected_product_code)
        if not conteudo:
            raise UploadServiceError("Drive folder fanout failed") from gdrive_service.DriveFolderEmpty("no videos")
        codigo = metadata["title"]
        batch = uuid4()
        filhos, ignorados = [], []
        for v in conteudo:
            ja = next((j for j in self.jobs.values() if skip_published_for_product and j.get("product_code") == codigo
                       and j["status"] in ("published", "notified") and j.get("source_file_id") == v.drive_id
                       and j.get("file_size_bytes") == v.tamanho), None)
            if ja is not None:
                ignorados.append(SkippedFile(file_name=v.nome, drive_file_id=v.drive_id, upload_job_id=ja["id"],
                                             youtube_video_id=ja["youtube_video_id"], target_format=ja["target_format"]))
                continue
            job = self._novo_job(batch_id=str(batch), product_code=codigo, file_name=v.nome, metadata=metadata,
                                 source_file_id=v.drive_id, file_size_bytes=v.tamanho,
                                 privacy_status=metadata["privacy_status"])
            self.roteiro[job["id"]] = Video(v.nome, v.formato, v.falhas, v.file_id, v.tamanho)
            filhos.append(BatchChild(job_id=UUID(job["id"]), file_name=v.nome, parent_subfolder=None))
        return BatchQueued(batch_id=batch, children=filhos, skipped=ignorados)

    def run_upload_job(self, *, job_id):
        jid = str(job_id)
        self.execucoes.append(jid)
        v = self.roteiro[jid]
        if v.nome in self.morrer_em:
            self.morrer_em.discard(v.nome)
            self.jobs[jid]["status"] = "uploading"
            raise MorteDoProcesso(v.nome)
        if v.falhas > 0:
            v.falhas -= 1
            self.jobs[jid].update(status="failed", target_format=v.formato)
            return
        self.jobs[jid].update(status="published", youtube_video_id=f"yt_{v.nome}", target_format=v.formato)

    def fail_interrupted_job(self, *, job_id):
        """The restart-recovery fail: only an in-flight row moves (a published child is never touched)."""
        jid = str(job_id)
        if self.jobs[jid]["status"] in ("published", "notified", "failed"):
            return False
        self.interrompidos.append(jid)
        self.jobs[jid].update(status="failed", error_message="interrompido por reinício")
        return True

    def retry_failed_job(self, *, job_id, org_id):
        jid = str(job_id)
        assert self.jobs[jid]["status"] == "failed", "retry_failed_job requires status=failed"
        self.retentados.append(jid)
        self.jobs[jid]["status"] = "queued"
        return self.jobs[jid]


class FakeImovelVideo:
    """S1's property field: `obter` / `definir` (replace)."""

    def __init__(self) -> None:
        self.chamadas: list[dict] = []
        self.atual: dict[str, ImovelVideoYoutube] = {}
        # the Vista slice's contract: `definir` returns the field result + `vista: {status, detalhe}` (None = absent)
        self.vista: Optional[dict] = {"status": "enviado", "detalhe": ""}
        self.anteriores: dict[tuple[str, str], str] = {}  # (codigo, video id) -> the video it replaced (history)

    def apontar(self, codigo: str, video_id: str, origem: str) -> None:
        self.atual[codigo] = ImovelVideoYoutube(org_id=ORG, codigo=codigo, youtube_video_id=video_id,
                                                youtube_url=url_de(video_id), origem=origem)

    def obter(self, org_id, codigo):
        return self.atual.get(codigo)

    def remover(self, org_id, codigo, *, motivo, definido_por=None):
        """S1's contract: restore the value the current video replaced (history) in SW + Vista, else clear both;
        returns the removed value carrying the Vista outcome."""
        self.chamadas.append({"codigo": codigo, "remover": True, "motivo": motivo})
        removido = self.atual.pop(codigo, None)
        if removido is None:
            return None
        anterior = self.anteriores.get((codigo, removido.youtube_video_id))
        if anterior:
            self.apontar(codigo, anterior, "manual")
        return replace(removido, vista=dict(self.vista) if self.vista is not None else None)

    def definir(self, org_id, codigo, *, youtube_video_id, origem, motivo, upload_job_id, definido_por=None, kind=None):
        if kind is not None and kind != "youtube":  # S1's Shorts guard
            raise VideoYoutubeShort(f"kind {kind!r}")
        self.chamadas.append({"codigo": codigo, "youtube_video_id": youtube_video_id, "origem": origem, "motivo": motivo,
                              "upload_job_id": upload_job_id, "kind": kind})
        vid = extrair_video_id(youtube_video_id) if "://" in youtube_video_id else youtube_video_id  # a watch URL too
        self.apontar(codigo, vid, origem)
        return {"campo": self.atual[codigo], "vista": dict(self.vista) if self.vista is not None else None}


class FakeLookup:
    """`SupabaseJobLookup.list_jobs` over the fake `upload_jobs` (newest first)."""

    def __init__(self, uploads: FakeUpload) -> None:
        self.uploads = uploads

    def list_jobs(self, code):
        rows = [dict(j) for j in self.uploads.jobs.values() if j.get("product_code") == code.upper()]
        return sorted(rows, key=lambda j: j["seq"], reverse=True)


class FakeReferences:
    """`SupabaseVideoReferences.other_properties_using` over the fake property field + the fake `upload_jobs`: the
    OTHER codes whose field points at a video, or whose PUBLISHED upload carries it. `falha` = the read fails."""

    def __init__(self, imovel: "FakeImovelVideo", uploads: FakeUpload) -> None:
        self.imovel, self.uploads = imovel, uploads
        self.falha = False
        self.chamadas: list[list[str]] = []

    def other_properties_using(self, video_ids, *, product_code):
        self.chamadas.append(list(video_ids))
        if self.falha:
            raise ConnectionError("db unreachable")
        own, ids, out = product_code.upper(), set(video_ids), {}
        for codigo, v in self.imovel.atual.items():
            if v.youtube_video_id in ids and codigo != own:
                out.setdefault(v.youtube_video_id, set()).add(codigo)
        for j in self.uploads.jobs.values():
            if (j.get("youtube_video_id") in ids and j.get("product_code") != own
                    and j.get("status") in ("published", "notified")):
                out.setdefault(j["youtube_video_id"], set()).add(j["product_code"])
        return {k: sorted(v) for k, v in out.items()}


class FakeYouTube:
    """`YouTubeService.update_video_metadata`: records every privacy change; `recusar` = videos it refuses."""

    def __init__(self) -> None:
        self.privados: list[str] = []
        self.recusar: set[str] = set()

    def update_video_metadata(self, *, org_id, video_id, privacy_status=None, title=None, description=None):
        if video_id in self.recusar:
            raise YouTubeServiceError("YouTube API error 403: forbidden")
        assert privacy_status == "private"
        self.privados.append(video_id)


class FakeCatalog:
    def __init__(self, uploads: FakeUpload) -> None:
        self.uploads = uploads

    def mirror_update(self, video_id, patch):
        for j in self.uploads.jobs.values():
            if j.get("youtube_video_id") == video_id:
                j.update(patch)


class Relogio:
    def __init__(self) -> None:
        self.t = datetime(2026, 11, 27, 12, 0, tzinfo=timezone.utc)

    def __call__(self) -> datetime:
        return self.t

    def avancar(self, s: float) -> None:
        self.t += timedelta(seconds=s)


class FakeYoutubeDaOrg:
    """`corrigir`'s YouTube seam: the granted scopes, `videos.delete`, set private."""

    def __init__(self) -> None:
        self.escopos_concedidos = ["https://www.googleapis.com/auth/youtube.upload",
                                   "https://www.googleapis.com/auth/youtube.force-ssl"]
        self.apagados: list[str] = []
        self.privados: list[str] = []
        self.falhar_apagar: Optional[Exception] = None

    def escopos(self, org_id):
        return list(self.escopos_concedidos)

    def apagar(self, org_id, video_id):
        if self.falhar_apagar is not None:
            raise self.falhar_apagar
        self.apagados.append(video_id)

    def privar(self, org_id, video_id):
        self.privados.append(video_id)


class FakeTrava:
    """The per-sender pairing lock (production: Redis SET NX)."""

    def __init__(self) -> None:
        self.presas: set[str] = set()

    @contextlib.asynccontextmanager
    async def __call__(self, chave):
        if chave in self.presas:
            yield False
            return
        self.presas.add(chave)
        try:
            yield True
        finally:
            self.presas.discard(chave)


def waha_msg(texto: str, *, enviada_em: datetime, keyid: str, remetente: str = EDITOR, from_me: bool = False,
             grupo: str = GRUPO) -> dict:
    """A group message exactly as WAHA's store returns it (and as the webhook `payload` carries it)."""
    return {"id": f"{'true' if from_me else 'false'}_{grupo}_{keyid}_{remetente}", "timestamp": int(enviada_em.timestamp()),
            "fromMe": from_me, "participant": remetente, "body": texto,
            "_data": {"key": {"id": keyid, "remoteJid": grupo, "fromMe": from_me, "participant": remetente}}}


class World:
    def __init__(self, org: str = ORG, *, ciclo_video_factory=None, garantir_catalogo=None) -> None:
        self.org = org
        svc.limpar_cache_config()  # the webhook path's process-wide config cache: every world starts clean
        self.upload = FakeUpload()
        self.repo = FakeRepo(self.upload)
        self.repo.configs[org] = {"org_id": org, "connection_id": CONN, "chat_id": GRUPO, "ativo": True,
                                  "privacy_status": "public"}
        self.jobs = FakeJobs()
        self.imovel = FakeImovelVideo()
        self.youtube = FakeYouTube()
        self.referencias = FakeReferences(self.imovel, self.upload)
        self.donos: list[tuple[str, str]] = []
        self.grupo: list[str] = []
        self.eventos: list[tuple[str, dict]] = []
        self.relogio = Relogio()
        self.repo.agora = self.relogio
        self.catalogo = {"ONE10898", "CA2411", "ONE20000", "ONE11066", "ONE11120"}
        self.trava = FakeTrava()
        self.yt_org = FakeYoutubeDaOrg()
        # which property a test folder's videos are named for (the pre-upload conferência reads the file names)
        self.codigo_da_pasta = {ID_A: "ONE10898", ID_B: "CA2411"}
        self.nome_da_pasta: dict[str, str] = {}
        self.grupo_waha: list[dict] = []  # what WAHA's store holds for the group (the catch-up read)
        self.leituras_grupo = 0
        self._seq = 0
        self.service = svc.JuliaVideosProntosService(
            repo=self.repo, jobs=self.jobs, upload_factory=lambda: self.upload, resolver_metadados=self._resolver,
            imovel_video_factory=lambda: self.imovel,
            ciclo_video_factory=ciclo_video_factory or (lambda org: ProductVideoLifecycle(
                org_id=org, jobs=FakeLookup(self.upload), youtube=self.youtube, references=self.referencias,
                catalog=FakeCatalog(self.upload))),
            notificar=self._notificar, enviar_grupo=self._grupo,
            emitir=lambda org, tipo, payload: self.eventos.append((tipo, payload)),
            wait_seconds=30.0, retry_delay_seconds=120.0, agora=self.relogio,
            job_vivo=lambda job: bool(job.get("vivo")),  # a test marks the child whose process still beats
            trava=self.trava, ler_grupo=self._ler_grupo, listar_pasta=self._listar_pasta,
            youtube_factory=lambda org: self.yt_org, garantir_catalogo=garantir_catalogo,
        )

    def _listar_pasta(self, url):
        pid = gdrive_service.parse_folder_id(url)
        conteudo = self.upload.pastas.get(pid, [])
        if isinstance(conteudo, Exception):
            raise conteudo
        nomes = []
        for v in conteudo:
            if v.arquivo:
                nomes.append(v.arquivo)
            elif "." in v.nome:
                nomes.append(v.nome)  # already a file name ("YT ONE11066.mp4")
            else:
                nomes.append(f"{v.nome} {self.codigo_da_pasta.get(pid, '')}.mp4")
        return gdrive_service.ListagemPasta(nome=self.nome_da_pasta.get(pid), arquivos=nomes)

    async def _ler_grupo(self, org_id, connection_id, chat_id, limite):
        assert (str(connection_id), chat_id) == (CONN, GRUPO)
        self.leituras_grupo += 1
        return self.grupo_waha[-limite:]

    def _resolver(self, org_id, codigo, privacy):
        if codigo not in self.catalogo:
            raise PropertyNotFound(codigo)
        return {"title": codigo, "privacy_status": privacy}

    async def _notificar(self, org_id, kind, assunto, texto):
        self.donos.append((kind, texto))

    async def _grupo(self, org_id, connection_id, chat_id, texto):
        assert chat_id == GRUPO
        self.grupo.append(texto)
        return None

    def msg(self, texto: str, *, mid: Optional[str] = None, remetente: str = EDITOR,
            enviada_em: Optional[datetime] = None) -> str:
        """One webhook delivery. `enviada_em` = the message's own WAHA timestamp (default: now, in posting order)."""
        self._seq += 1
        quando = enviada_em or self.relogio.t + timedelta(milliseconds=self._seq)
        return run(self.service.receber(org_id=self.org, connection_id=CONN, chat_id=GRUPO, remetente=remetente,
                                        mensagem_id=mid or str(uuid4()), texto=texto, enviada_em=quando))

    def entregar(self, bruta: dict) -> str:
        """The webhook delivering a WAHA message dict (a live one or WAHA's reconnect replay), the router's way."""
        return run(svc.ingerir_do_webhook(
            org_id=self.org, connection_id=CONN, chat_id=GRUPO, remetente=bruta["participant"],
            mensagem_id=bruta["id"], texto=bruta["body"], enviada_em=svc.epoch_para_datetime(bruta["timestamp"]),
            service_factory=lambda: self.service))

    def drenar(self) -> list[str]:
        """Run every queued job that is DUE now (in enqueue order), the way the worker would."""
        saidas = []
        while True:
            devidos = [j for j in self.jobs.fila if not j.get("feito") and j["scheduled_for"] <= self.relogio.t]
            if not devidos:
                return saidas
            job = devidos[0]
            job["feito"] = True
            p = job["payload"]
            if job["type"] == svc.JOB_PAREAR:
                saidas.extend(run(self.service.parear(p["org_id"], p["connection_id"], p["chat_id"], p["remetente"])))
            elif job["type"] == svc.JOB_RECUPERAR_GRUPO:
                saidas.append(run(self.service.recuperar_grupo(p["org_id"], motivo=p.get("motivo") or "job"))["status"])
            elif job["type"] == svc.JOB_PROCESSAR:
                saidas.append(run(self.service.processar(p["submissao_id"], p["versao"])))
            elif job["type"] == svc.JOB_EXECUTAR:
                saidas.append(run(self.service.executar(p["submissao_id"])))
            else:
                saidas.append(run(self.service.retry(p["submissao_id"], p["tentativa"], ator_id=p.get("ator_id"))))

    def unica(self) -> dict:
        assert len(self.repo.rows) == 1, self.repo.rows
        return next(iter(self.repo.rows.values()))

    def tipos(self) -> list[str]:
        return [t for t, _ in self.eventos]
