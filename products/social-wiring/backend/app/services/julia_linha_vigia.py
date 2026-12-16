"""The WhatsApp line watchdog: a dead WAHA line is brought back on its own, and the Vídeos Prontos group is read back.

2026-12-15: the line died, nobody noticed for hours, and when it came back WAHA replayed the editor's messages in a burst
-- the pairing then mixed two properties. The pairing is fixed (`julia_videos_prontos_service`); this module makes the
outage itself short and never silent.

PRIMARY trigger -- event-driven: WAHA's `session.status` webhook (`whatsapp_router._handle_session_status`) ENQUEUES
`JOB_RELIGAR` (seed jobs organ, the Vídeos Prontos worker runs it) -- never inline in the webhook:
  * a dead status (FAILED, or STOPPED after WORKING) / SCAN_QR_CODE -> one job per connection + outage
    (dedupe `jl:religar:<conn>:<outage>`);
  * WORKING -> one job per connection + outage that runs the group catch-up.
BACKSTOP -- cron `0,30 * * * *` America/Sao_Paulo (`configure()`): one `JOB_RELIGAR` per WAHA line per half-hour slot,
the same check / attempt / alert; a WORKING line whose last catch-up is older than its last outage gets the catch-up.

`religar` (one connection):
  1. `get_session`. WORKING -> outage over: `linha_religada` (when we had tried), the catch-up is queued
     (`julia_videos_prontos.recuperar_grupo`, dedupe per outage) when the line hosts the org's active Vídeos Prontos group.
  2. SCAN_QR_CODE -> nothing a restart can fix: `linha_requer_qr` + the owner notice (kind `julia_linha_nao_religou`).
  3. Dead -> `linha_religamento_tentado`, `start_session`, wait; still dead -> `restart_session`, wait (the line
     policy's `auto_repair: false` refuses the restart: recorded as `linha_religamento_falhou` motivo
     `auto_repair_desligado`, never raised). NEVER `logout_session` / `recover_session`: they unpair the phone.
     Back -> `linha_religada`; still dead or QR -> `linha_religamento_falhou` / `linha_requer_qr` + owner notice.
  Bounded: at most `MAX_TENTATIVAS` repair attempts per outage (each = 1 start + 1 restart + a few `get_session`), the
  owner notice at most once per outage + a reminder every `LEMBRETE_S`. Never raises into the worker / scheduler.

Redis keys (per connection, TTL 7 days unless noted): `jl:queda:<conn>` = the open outage's start (ISO),
`jl:tentativas:<conn>:<queda>`, `jl:aviso:<conn>:<queda>` (TTL `LEMBRETE_S`), `jl:ultima_queda:<conn>` and
`jl:ultima_recuperacao:<conn>` (30 days) for the backstop's catch-up rule. Redis down -> the job still checks and
repairs once (logged), but cannot dedupe the notice.

Measurable: every attempt / outcome is a `julia_eventos` row (`linha_religamento_tentado`, `linha_religada`,
`linha_religamento_falhou`, `linha_requer_qr`) -> outages per line, time to recover, % recovered without a human.
"""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, Optional

from noctusai_lib.integrations.whatsapp.line_policy import LineRepairRefused

logger = logging.getLogger(__name__)

JOB_RELIGAR = "julia_linha.religar"
JOB_TYPES: tuple[str, ...] = (JOB_RELIGAR,)
CRON_VIGIA = "0,30 * * * *"
SCHEDULER_JOB_ID = "julia_linha_vigia"

MAX_TENTATIVAS = 3
ESPERA_S = 20.0
INTERVALO_POLL_S = 5.0
LEMBRETE_S = 6 * 3600
_TTL = 7 * 24 * 3600
_TTL_HISTORICO = 30 * 24 * 3600
_WAHA_TIMEOUT_S = 35.0

WORKING, FAILED, STOPPED, SCAN_QR = "WORKING", "FAILED", "STOPPED", "SCAN_QR_CODE"
KIND_NAO_RELIGOU = "julia_linha_nao_religou"
MARCADOR_QUEDA_WEBHOOK = "whatsapp:line_down_alerted:{conn}"  # `whatsapp_router._alert_line_transition`'s marker

_SEM_REDIS = object()  # `_r`'s "Redis unavailable" (redis-py answers None for an NX set that did not set)
Enfileirar = Callable[..., Awaitable[Any]]  # jobs.enqueue(type=, payload=, scheduled_for=, dedupe_key=)


@dataclass(frozen=True)
class Linha:
    """What the watchdog needs of a connection (`WhatsAppConnectionRecord` satisfies it)."""

    id: Any
    org_id: Any
    label: str
    transporte: str = "waha"


def _agora_utc() -> datetime:
    return datetime.now(timezone.utc)


class LinhaVigia:
    def __init__(
        self,
        *,
        carregar: Callable[[Any], Optional[Any]],
        waha_de: Callable[[Any], Any],
        redis: Optional[Any],
        enfileirar: Enfileirar,
        emitir: Callable[[Any, str, dict], None],
        notificar: Callable[[Any, str, str, str], Awaitable[Any]],
        grupo_da_linha: Callable[[Any, Any], bool],
        agora: Callable[[], datetime] = _agora_utc,
        dormir: Callable[[float], Awaitable[None]] = asyncio.sleep,
        espera_s: float = ESPERA_S,
        intervalo_s: float = INTERVALO_POLL_S,
    ) -> None:
        self._carregar = carregar
        self._waha_de = waha_de
        self._redis = redis
        self._enfileirar = enfileirar
        self._emitir = emitir
        self._notificar = notificar
        self._grupo_da_linha = grupo_da_linha
        self._agora = agora
        self._dormir = dormir
        self._espera_s = espera_s
        self._intervalo_s = intervalo_s

    # ── redis helpers (never raise: a Redis hiccup degrades to "no dedupe") ──
    def _r(self, op: str, *args: Any, **kw: Any) -> Any:
        if self._redis is None:
            return _SEM_REDIS
        try:
            return getattr(self._redis, op)(*args, **kw)
        except Exception as exc:
            logger.warning("linha vigia: redis %s failed (%s)", op, type(exc).__name__)
            return _SEM_REDIS

    def _primeira_vez(self, chave: str, ttl: int) -> bool:
        """NX marker: True the first time (or when Redis is down -- no dedupe beats no notice), False after."""
        res = self._r("set", chave, self._agora().isoformat(), nx=True, ex=ttl)
        return res is _SEM_REDIS or bool(res)

    def _existe(self, chave: str) -> bool:
        res = self._r("exists", chave)
        return res is not _SEM_REDIS and bool(res)

    def _txt(self, valor: Any) -> Optional[str]:
        if valor is None or valor is _SEM_REDIS:
            return None
        return valor.decode() if isinstance(valor, bytes) else str(valor)

    # ── the job ─────────────────────────────────────────────────────────────
    async def religar(self, connection_id: Any, *, gatilho: str) -> str:
        """Check one line and bring it back if dead. Returns the outcome label (never raises)."""
        try:
            return await self._religar(connection_id, gatilho=gatilho)
        except Exception as exc:
            logger.error("linha vigia: religar conn=%s crashed (%s)", connection_id, type(exc).__name__)
            return "erro"

    async def _religar(self, connection_id: Any, *, gatilho: str) -> str:
        linha = self._carregar(connection_id)
        if linha is None:
            return "sem_conexao"
        if getattr(linha, "transporte", "waha") != "waha":
            return "fora"  # the Cloud API has no session to restart
        waha = self._waha_de(linha)
        status = await self._status(waha)
        if status == WORKING:
            return await self._linha_viva(linha, tentou=False)
        if status == SCAN_QR:
            return await self._requer_qr(linha, gatilho=gatilho, status=status)
        if not self._morta(linha, status):
            return "aguardando"  # STARTING / a deliberate STOP: nothing to repair
        queda = self._abrir_queda(linha)
        res = self._r("incr", f"jl:tentativas:{linha.id}:{queda}")
        tentativa = 1 if res is _SEM_REDIS or res is None else int(res)
        self._r("expire", f"jl:tentativas:{linha.id}:{queda}", _TTL)
        if tentativa > MAX_TENTATIVAS:
            await self._avisar(linha, queda, status=status, qr=False, motivo="tentativas_esgotadas")
            return "esgotado"
        self._evento(linha, "linha_religamento_tentado",
                     {"status": status, "gatilho": gatilho, "tentativa": tentativa, "queda_em": queda})
        status = await self._tentar(waha, "start_session")
        if status == WORKING:
            return await self._linha_viva(linha, tentou=True, via="start")
        if status != SCAN_QR:
            try:
                status = await self._tentar(waha, "restart_session")
            except LineRepairRefused:
                self._evento(linha, "linha_religamento_falhou",
                             {"status": status, "motivo": "auto_repair_desligado", "tentativa": tentativa})
                await self._avisar(linha, queda, status=status, qr=False, motivo="auto_repair_desligado")
                return "recusado"
            if status == WORKING:
                return await self._linha_viva(linha, tentou=True, via="restart")
        if status == SCAN_QR:
            return await self._requer_qr(linha, gatilho=gatilho, status=status, queda=queda)
        self._evento(linha, "linha_religamento_falhou", {"status": status, "motivo": "continua_fora", "tentativa": tentativa})
        await self._avisar(linha, queda, status=status, qr=False, motivo="continua_fora")
        return "falhou"

    def _morta(self, linha: Any, status: str) -> bool:
        if status == FAILED:
            return True
        if status == STOPPED:  # dead only if it was working (the webhook's marker / an open outage); else a deliberate stop
            return self._existe(MARCADOR_QUEDA_WEBHOOK.format(conn=linha.id)) or self._existe(f"jl:queda:{linha.id}")
        return False

    def _abrir_queda(self, linha: Any) -> str:
        agora = self._agora().isoformat()
        aberta = self._txt(self._r("get", f"jl:queda:{linha.id}"))
        if aberta:
            return aberta
        self._r("set", f"jl:queda:{linha.id}", agora, ex=_TTL)
        self._r("set", f"jl:ultima_queda:{linha.id}", agora, ex=_TTL_HISTORICO)
        return agora

    async def _status(self, waha: Any) -> str:
        try:
            sessao = await asyncio.wait_for(waha.get_session(), timeout=_WAHA_TIMEOUT_S)
        except Exception as exc:
            logger.warning("linha vigia: get_session failed (%s)", type(exc).__name__)
            return "INDISPONIVEL"
        return str((sessao or {}).get("status") or "")

    async def _tentar(self, waha: Any, acao: str) -> str:
        """`start_session` / `restart_session`, then wait up to `espera_s` for WORKING. `LineRepairRefused` propagates."""
        try:
            await asyncio.wait_for(getattr(waha, acao)(), timeout=_WAHA_TIMEOUT_S)
        except LineRepairRefused:
            raise
        except Exception as exc:
            logger.warning("linha vigia: %s failed (%s)", acao, type(exc).__name__)
        esperado = 0.0
        status = await self._status(waha)
        while status not in (WORKING, SCAN_QR) and esperado < self._espera_s:
            await self._dormir(self._intervalo_s)
            esperado += self._intervalo_s
            status = await self._status(waha)
        return status

    async def _linha_viva(self, linha: Any, *, tentou: bool, via: Optional[str] = None) -> str:
        queda = self._txt(self._r("get", f"jl:queda:{linha.id}"))
        if tentou or queda:
            if queda:
                self._r("delete", f"jl:queda:{linha.id}")
            self._evento(linha, "linha_religada", {"via": via or "sozinha", "queda_em": queda})
        ultima_queda = self._txt(self._r("get", f"jl:ultima_queda:{linha.id}"))
        ultima_rec = self._txt(self._r("get", f"jl:ultima_recuperacao:{linha.id}"))
        if ultima_queda and (ultima_rec is None or ultima_rec < ultima_queda):
            await self._recuperar_grupo(linha, ultima_queda)
        return "religada" if tentou else "viva"

    async def _recuperar_grupo(self, linha: Any, queda: str) -> None:
        try:
            if not self._grupo_da_linha(linha.org_id, linha.id):
                self._r("set", f"jl:ultima_recuperacao:{linha.id}", self._agora().isoformat(), ex=_TTL_HISTORICO)
                return
            from app.services.julia_videos_prontos_service import JOB_RECUPERAR_GRUPO

            await self._enfileirar(type=JOB_RECUPERAR_GRUPO, payload={"org_id": str(linha.org_id), "motivo": "linha_religada"},
                                   scheduled_for=self._agora(), dedupe_key=f"vp:rec:{linha.id}:{queda}")
            self._r("set", f"jl:ultima_recuperacao:{linha.id}", self._agora().isoformat(), ex=_TTL_HISTORICO)
        except Exception as exc:
            logger.error("linha vigia: group catch-up NOT queued conn=%s (%s)", linha.id, type(exc).__name__)
            self._emitir(linha.org_id, "acao_falhou", {"acao": "linha_recuperar_grupo", "connection_id": str(linha.id)})

    async def _requer_qr(self, linha: Any, *, gatilho: str, status: str, queda: Optional[str] = None) -> str:
        queda = queda or self._abrir_queda(linha)
        if self._primeira_vez(f"jl:qr_evento:{linha.id}:{queda}", _TTL):
            self._evento(linha, "linha_requer_qr", {"status": status, "gatilho": gatilho, "queda_em": queda})
        await self._avisar(linha, queda, status=status, qr=True, motivo="requer_qr")
        return "requer_qr"

    async def _avisar(self, linha: Any, queda: str, *, status: str, qr: bool, motivo: str) -> None:
        if not self._primeira_vez(f"jl:aviso:{linha.id}:{queda}", LEMBRETE_S):
            return  # already warned for this outage within the reminder window
        nome = getattr(linha, "label", None) or "WhatsApp"
        if qr:
            texto = (f"📵 A linha de WhatsApp \"{nome}\" caiu e precisa de um novo QR code: abra Configurações → "
                     "WhatsApp no NoctusAI e escaneie o QR com o celular da linha. Enquanto isso a Julia não recebe "
                     "nem responde mensagens dessa linha.")
        elif motivo == "auto_repair_desligado":
            texto = (f"📵 A linha de WhatsApp \"{nome}\" caiu (status {status}) e está configurada para NÃO ser "
                     "religada automaticamente. Religue em Configurações → WhatsApp.")
        else:
            texto = (f"📵 A linha de WhatsApp \"{nome}\" caiu (status {status}) e não voltou sozinha depois de "
                     "tentar religar. Abra Configurações → WhatsApp no NoctusAI; se pedir QR code, escaneie com o "
                     "celular da linha.")
        try:
            await self._notificar(linha.org_id, KIND_NAO_RELIGOU, f"WhatsApp \"{nome}\" fora do ar", texto)
        except Exception as exc:
            logger.error("linha vigia: owner notice NOT sent conn=%s (%s)", linha.id, type(exc).__name__)
            self._emitir(linha.org_id, "acao_falhou", {"acao": "linha_aviso_dono", "connection_id": str(linha.id)})

    def _evento(self, linha: Any, tipo: str, dados: dict) -> None:
        try:
            self._emitir(linha.org_id, tipo, {"connection_id": str(linha.id), **dados})
        except Exception as exc:
            logger.error("linha vigia: event %s NOT recorded (%s)", tipo, type(exc).__name__)


# ─── triggers ────────────────────────────────────────────────────────────────
def chave_do_gatilho(connection_id: Any, status: str, *, agora: datetime, queda: Optional[str]) -> str:
    """The job's dedupe key: one job per connection + outage (dead / QR), one per outage end (WORKING)."""
    if status == WORKING:
        return f"jl:volta:{connection_id}:{queda or agora.strftime('%Y%m%d%H%M')}"
    return f"jl:religar:{connection_id}:{queda or agora.strftime('%Y%m%d%H')}"


async def agendar_do_webhook(connection: Any, previous: Optional[str], status: str, *, redis: Any,
                             enfileirar: Enfileirar, agora: Optional[datetime] = None) -> bool:
    """The `session.status` webhook's hook: enqueue `JOB_RELIGAR` for a dead / QR / back-to-WORKING line. Returns
    whether a job was enqueued. Never raises (a failure here must not drop the webhook's 200)."""
    agora = agora or _agora_utc()
    try:
        morta = status == FAILED or (status == STOPPED and previous == WORKING)
        if not (morta or status == SCAN_QR or (status == WORKING and previous not in (None, WORKING))):
            return False
        queda = None
        if redis is not None:
            try:
                if status != WORKING and redis.set(f"jl:queda:{connection.id}", agora.isoformat(), nx=True, ex=_TTL):
                    # the outage opens HERE (the line may come back before the job runs: the catch-up still knows)
                    redis.set(f"jl:ultima_queda:{connection.id}", agora.isoformat(), ex=_TTL_HISTORICO)
                bruto = redis.get(f"jl:queda:{connection.id}") or redis.get(f"jl:ultima_queda:{connection.id}")
                queda = bruto.decode() if isinstance(bruto, bytes) else bruto
            except Exception as exc:
                logger.warning("linha vigia: redis failed (%s)", type(exc).__name__)
        await enfileirar(type=JOB_RELIGAR, payload={"connection_id": str(connection.id), "gatilho": f"webhook:{status}"},
                         scheduled_for=agora, dedupe_key=chave_do_gatilho(connection.id, status, agora=agora, queda=queda))
        return True
    except Exception as exc:
        logger.error("linha vigia: religar job NOT enqueued conn=%s (%s)", getattr(connection, "id", None),
                     type(exc).__name__)
        return False


async def vigiar(*, linhas: Callable[[], list[Any]], enfileirar: Enfileirar, agora: Optional[datetime] = None) -> int:
    """The backstop tick: one `JOB_RELIGAR` per WAHA line per half-hour slot. Returns how many were enqueued."""
    agora = agora or _agora_utc()
    slot = agora.strftime("%Y%m%d%H") + ("30" if agora.minute >= 30 else "00")
    n = 0
    for linha in linhas():
        try:
            await enfileirar(type=JOB_RELIGAR, payload={"connection_id": str(linha["id"]), "gatilho": "cron"},
                             scheduled_for=agora, dedupe_key=f"jl:vigia:{linha['id']}:{slot}")
            n += 1
        except Exception as exc:
            logger.error("linha vigia: backstop job NOT enqueued conn=%s (%s)", linha.get("id"), type(exc).__name__)
    return n


# ─── production wiring ───────────────────────────────────────────────────────
def _scoped() -> Any:
    from app.dependencies import get_scoped_admin_client

    return get_scoped_admin_client("social_wiring")


def _redis_padrao() -> Optional[Any]:
    from noctusai_lib.integrations.redis import make_redis_client

    from app.config import settings

    try:
        cliente = make_redis_client(settings.redis_url, decode_responses=True)
        cliente.ping()
        return cliente
    except Exception as exc:
        logger.warning("linha vigia: Redis unavailable (%s) -- no outage dedupe this run", type(exc).__name__)
        return None


def _carregar_padrao(connection_id: Any) -> Optional[Any]:
    from uuid import UUID

    from app.config import settings
    from app.dependencies import get_admin_client
    from app.services.whatsapp_connection_store import build_whatsapp_connection_store

    return build_whatsapp_connection_store(get_admin_client(), encryption_key=settings.encryption_key).get_by_id(
        UUID(str(connection_id)), decrypt=True)


def _waha_padrao(connection: Any) -> Any:
    from app.services.julia_linha import linha_da_conexao

    return linha_da_conexao(connection).waha_client()


def _emitir_padrao(org_id: Any, tipo: str, payload: dict) -> None:
    from app.services import julia_eventos_service as eventos

    eventos.emitir(_scoped(), org_id, tipo, None, payload)


async def _notificar_padrao(org_id: Any, kind: str, assunto: str, texto: str) -> Any:
    from uuid import UUID

    from app.dependencies import get_admin_client
    from app.services.notification_service import build_notification_service

    return await build_notification_service(get_admin_client()).notify_video_pronto(
        org_id=UUID(str(org_id)), kind=kind, assunto=assunto, texto=texto)


def _grupo_da_linha_padrao(org_id: Any, connection_id: Any) -> bool:
    from app.services.julia_videos_prontos_service import SupabaseSubmissoesRepo

    cfg = SupabaseSubmissoesRepo(_scoped()).config_da_org(org_id)
    return bool(cfg and cfg.get("ativo") and str(cfg.get("connection_id")) == str(connection_id))


def _linhas_waha_padrao() -> list[dict]:
    res = _scoped().table("whatsapp_connections").select("id,transporte").eq("transporte", "waha").limit(500).execute()
    return list(res.data or [])


def _jobs_padrao() -> Any:
    from app.services.julia_videos_prontos_service import _jobs_padrao as jobs

    return jobs()


def build_vigia(*, jobs: Optional[Any] = None) -> LinhaVigia:
    repo = jobs or _jobs_padrao()
    return LinhaVigia(carregar=_carregar_padrao, waha_de=_waha_padrao, redis=_redis_padrao(), enfileirar=repo.enqueue,
                      emitir=_emitir_padrao, notificar=_notificar_padrao, grupo_da_linha=_grupo_da_linha_padrao)


def handlers(*, vigia_factory: Callable[[], LinhaVigia] = build_vigia) -> dict[str, Callable[[Any], Awaitable[None]]]:
    async def religar(job: Any) -> None:
        p = job.payload or {}
        out = await vigia_factory().religar(p["connection_id"], gatilho=str(p.get("gatilho") or "job"))
        logger.info("linha vigia: religar conn=%s -> %s", p.get("connection_id"), out)

    return {JOB_RELIGAR: religar}


async def vigia_job(*, linhas: Optional[Callable[[], list[Any]]] = None, jobs: Optional[Any] = None) -> None:
    """Scheduler entrypoint (cron `CRON_VIGIA`) -- never raises."""
    try:
        repo = jobs or _jobs_padrao()
        n = await vigiar(linhas=linhas or _linhas_waha_padrao, enfileirar=repo.enqueue)
        logger.info("linha vigia: backstop queued %d line check(s)", n)
    except Exception as exc:
        logger.error("linha vigia: backstop tick failed (%s)", type(exc).__name__)


def configure() -> None:
    from noctusai_lib.api import scheduler as seed_scheduler

    # poll-budget: cron 0,30 (48 ticks/day); 1 calls/tick (select whatsapp_connections) + 1 job insert per WAHA line; the
    # job itself = 1 get_session (WAHA, not Supabase) per line, start/restart only for a dead line; idle=cron
    seed_scheduler.register(SCHEDULER_JOB_ID, vigia_job, cron=CRON_VIGIA)
    logger.info("linha vigia configured: %s at cron %r", SCHEDULER_JOB_ID, CRON_VIGIA)


__all__ = [
    "CRON_VIGIA", "JOB_RELIGAR", "JOB_TYPES", "KIND_NAO_RELIGOU", "Linha", "LinhaVigia", "MAX_TENTATIVAS",
    "agendar_do_webhook", "build_vigia", "chave_do_gatilho", "configure", "handlers", "vigia_job", "vigiar",
]
