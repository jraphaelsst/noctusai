"""`NotificationDispatcher` -- the job body: claim due notifications, decide, compose, pace, send, record.

Per claimed row (under a lease; a reclaimed lease is abandoned, never overwritten):

1. unknown tipo                                     -> falhou (tipo_desconhecido)
2. org `modo` desligado, or the tipo off for the org -> suprimida
3. core's owner switch has the kind off              -> suprimida (+ core send ledger `suppressed`)
4. recipient policy refuses (not an active member; `somente_dono` and not the owner) -> suprimida
5. no preferences / no address on any channel        -> falhou (sem_destino)   -- never a guessed address
   preferences inactive or tipo opted out           -> suprimida
6. inside the principal's quiet hours                -> agendada again at the window's end (`adiada`; the attempt is undone)
7. each remaining channel: compose (template or the notifications agent) -> pace `notificacoes:<org>:<canal>` (seed pacing rule, >= 10 s) -> send
8. all delivered -> enviada; a transient failure with attempts left -> agendada at backoff for the failed channels only
   (delivered channels are never re-sent); otherwise parcial / falhou.

Every outcome is ONE ledger transition carrying its events (per channel for deliveries), each stamped with the sender
identity (`cfg.sender_agent_key`) and who composed the message. Core's per-product send ledger gets one row per final send.
"""
from __future__ import annotations

import logging
import socket
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta, timezone
from typing import Any, Awaitable, Callable, Mapping, Optional
from uuid import uuid4

from noctusai_lib.domain.notification_catalog import get_notification_gate

from .catalog import CatalogoNotificacoes
from .channels import Channel
from .composer import Composer, PedidoComposicao, TemplateComposer
from .config import NotificationDispatchConfig
from .errors import ComposicaoFalhou, EnvioFalhou, InvalidState, LeaseLost, NotificationNotFound
from .policy import RecipientPolicy, fim_do_silencio
from .store import T_CONFIG, T_PREFERENCIAS, NotificationStore
from .types import (
    EV_ADIADA, EV_ENVIADA, EV_FALHOU, EV_SUPRIMIDA, MODO_DESLIGADO, MODO_PADRAO, STATUS_AGENDADA, STATUS_ENVIADA,
    STATUS_ENVIANDO, STATUS_FALHOU, STATUS_PARCIAL, STATUS_SUPRIMIDA, ConfigOrg, Preferencias, Principal,
)

logger = logging.getLogger(__name__)
Pacer = Callable[[str], Awaitable[Any]]


async def _acquire(bucket: str) -> Any:
    """Default pacer: the seed notification pacing rule (>= 10 s between notifications on one org line + channel,
    fleet-wide through Redis when installed) -- ``bucket`` is ``notificacoes:<org>:<canal>``."""
    from noctusai_lib.domain.notification_catalog.pacing import org_line_key, pace_notification_async

    _, org, canal = bucket.split(":", 2)
    return await pace_notification_async(org_line_key(org, canal))


def _time(v: Any) -> Optional[time]:
    if v in (None, ""):
        return None
    if isinstance(v, time):
        return v
    return time.fromisoformat(str(v))


def preferencias_de(row: Mapping[str, Any]) -> Preferencias:
    return Preferencias(
        principal=Principal(row["principal_kind"], str(row["principal_id"])),
        canais=tuple(row.get("canais") or ()), whatsapp_e164=row.get("whatsapp_e164") or None,
        email=row.get("email") or None, silencio_inicio=_time(row.get("silencio_inicio")),
        silencio_fim=_time(row.get("silencio_fim")), fuso=row.get("fuso") or "America/Sao_Paulo",
        tipos_desligados=tuple(row.get("tipos_desligados") or ()), ativo=bool(row.get("ativo", True)),
    )


@dataclass
class RelatorioDespacho:
    reivindicadas: int = 0
    resultados: dict[str, int] = field(default_factory=dict)
    proxima: Optional[str] = None

    def contar(self, chave: str) -> None:
        self.resultados[chave] = self.resultados.get(chave, 0) + 1


class NotificationDispatcher:
    def __init__(self, cfg: NotificationDispatchConfig, catalogo: CatalogoNotificacoes, store: NotificationStore, *,
                 channels: Mapping[str, Channel], policy: RecipientPolicy, composer: Optional[Composer] = None,
                 pacer: Optional[Pacer] = None, gate: Optional[Callable[[], Any]] = None,
                 clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc), worker_id: Optional[str] = None) -> None:
        self.cfg, self.catalogo, self.store = cfg, catalogo, store
        self.channels = dict(channels)
        self.policy = policy
        self.composer = composer or TemplateComposer()
        self._pace = pacer or _acquire
        self._gate = gate or (lambda: get_notification_gate(cfg.product))
        self._clock = clock
        self.worker_id = worker_id or f"{socket.gethostname()}:{uuid4().hex[:8]}"

    # -- reads -----------------------------------------------------------------------------------------------------
    def _config(self, org_id: str) -> ConfigOrg:
        rows = self.store.tables.select(T_CONFIG, org_id, limit=1)
        if not rows:
            return ConfigOrg(MODO_PADRAO, {})
        return ConfigOrg(rows[0].get("modo") or MODO_PADRAO, dict(rows[0].get("tipos") or {}))

    def _prefs(self, org_id: str, principal: Principal) -> Optional[Preferencias]:
        rows = self.store.tables.select(T_PREFERENCIAS, org_id, eq={"principal_kind": principal.kind,
                                                                     "principal_id": principal.id}, limit=1)
        return preferencias_de(rows[0]) if rows else None

    # -- the job ---------------------------------------------------------------------------------------------------
    async def processar(self) -> RelatorioDespacho:
        claim = self.store.ledger.reivindicar(self.worker_id, self.cfg.lote, self.cfg.lease_s)
        rel = RelatorioDespacho(reivindicadas=len(claim.get("itens") or []), proxima=claim.get("proxima"))
        for row in claim.get("itens") or []:
            try:
                rel.contar(await self._processar_um(row))
            except LeaseLost:
                logger.warning("notification dispatch: lease lost on %s -- another worker owns it", row.get("id"))
                rel.contar("lease_perdida")
            except (InvalidState, NotificationNotFound) as exc:
                logger.warning("notification dispatch: %s on %s -- left as is", type(exc).__name__, row.get("id"))
                rel.contar("estado_mudou")
            except Exception:  # noqa: BLE001 - one bad row never stops the batch; the lease expiry retries it
                logger.exception("notification dispatch: unexpected failure on %s (the lease expiry retries it)", row.get("id"))
                rel.contar("erro")
        return rel

    def _fechar(self, row, para: str, eventos: list[dict], patch: Optional[dict] = None) -> None:
        for ev in eventos:
            ev.setdefault("remetente", self.cfg.sender_agent_key)
            ev.setdefault("actor_kind", "agent")
            ev.setdefault("actor_id", self.cfg.sender_agent_key)
        self.store.ledger.transicionar(row["org_id"], row["id"], de=[STATUS_ENVIANDO], para=para,
                                       patch={"worker_id": self.worker_id, **(patch or {})}, eventos=eventos)

    def _gate_record(self, kind: str, org_id: str, status: str, *, delivered: int = 0, reason: Optional[str] = None) -> None:
        try:
            self._gate().record(kind, org_id=org_id, status=status, recipients=1, delivered=delivered, reason=reason)
        except Exception:  # noqa: BLE001 - core's send ledger is reporting; the product's own events are the record
            logger.warning("notification dispatch: core send ledger write failed for %s", kind, exc_info=True)

    def _suprimir(self, row, motivo: str, kind: Optional[str]) -> str:
        self._fechar(row, STATUS_SUPRIMIDA, [{"evento": EV_SUPRIMIDA, "motivo": motivo}], {"ultimo_erro": motivo})
        if kind:
            self._gate_record(kind, row["org_id"], "suppressed", reason=motivo)
        return f"suprimida:{motivo.split(':', 1)[0]}"

    async def _processar_um(self, row: Mapping[str, Any]) -> str:
        org = str(row["org_id"])
        tipo = self.catalogo.get(row["tipo"])
        if tipo is None:
            self._fechar(row, STATUS_FALHOU, [{"evento": EV_FALHOU, "motivo": "tipo_desconhecido"}],
                         {"ultimo_erro": "tipo_desconhecido"})
            return "falhou:tipo_desconhecido"
        kind = tipo.core_kind
        config = self._config(org)
        if config.modo == MODO_DESLIGADO:
            return self._suprimir(row, "org_desligada", kind)
        if not bool(config.tipos.get(tipo.tipo, tipo.ativo_padrao)):
            return self._suprimir(row, "tipo_desligado_na_org", kind)
        try:
            permitido = self._gate().allowed(kind)
        except Exception:  # noqa: BLE001 - the gate itself fails toward warning on an unreadable switch; a RAISE here is an
            # undeclared kind (the host never called `declarar_no_core`) -- a programming error: logged, not sent
            logger.error("notification dispatch: core gate refused %s (undeclared kind?) -- not sending", kind, exc_info=True)
            permitido = False
        if not permitido:
            return self._suprimir(row, "desligado_no_core", kind)
        principal = Principal(row["principal_kind"], str(row["principal_id"]))
        ok, motivo = self.policy.pode_receber(org, principal, config.modo)
        if not ok:
            return self._suprimir(row, f"destinatario:{motivo}", kind)
        prefs = self._prefs(org, principal)
        if prefs is not None and not prefs.ativo:
            return self._suprimir(row, "preferencias_inativas", kind)
        if prefs is not None and tipo.tipo in prefs.tipos_desligados:
            return self._suprimir(row, "tipo_desligado_pelo_destinatario", kind)
        entregues = list(row.get("canais_entregues") or [])
        pedidos = [c for c in (row.get("canais") or []) if c in tipo.canais_permitidos and c not in entregues]
        alvo = [c for c in pedidos if prefs is not None and c in prefs.canais and prefs.endereco(c)]
        if not alvo:
            self._fechar(row, STATUS_FALHOU, [{"evento": EV_FALHOU, "motivo": "sem_destino"}], {"ultimo_erro": "sem_destino"})
            self._gate_record(kind, org, "no_recipient", reason="sem_destino")
            return "falhou:sem_destino"
        agora = self._clock()
        fim = fim_do_silencio(agora, prefs.silencio_inicio, prefs.silencio_fim, prefs.fuso)
        if fim is not None:
            self._fechar(row, STATUS_AGENDADA, [{"evento": EV_ADIADA, "motivo": "silencio",
                                                 "detalhe": {"agendada_para": fim.isoformat()}}],
                         {"agendada_para": fim.isoformat(), "tentativas": max(0, int(row.get("tentativas") or 1) - 1)})
            return "adiada:silencio"
        return await self._enviar(row, tipo, prefs, principal, alvo, entregues, kind)

    async def _enviar(self, row, tipo, prefs: Preferencias, principal: Principal, alvo: list[str], entregues: list[str],
                      kind: str) -> str:
        org = str(row["org_id"])
        eventos: list[dict] = []
        transitorios: list[str] = []
        permanentes: list[str] = []
        erro: Optional[str] = None
        for canal in alvo:
            channel = self.channels.get(canal)
            try:
                if channel is None:
                    raise EnvioFalhou("canal_indisponivel", permanente=True)
                try:
                    msg = await self.composer.compor(PedidoComposicao(
                        org_id=org, tipo=tipo, canal=canal, contexto=dict(row.get("contexto") or {}), principal=principal,
                        remetente_agent_key=self.cfg.sender_agent_key, notificacao_id=str(row["id"])))
                except ComposicaoFalhou as exc:
                    raise EnvioFalhou(f"composicao:{exc}", permanente=True) from exc
                if msg is None:
                    raise EnvioFalhou("composicao:vazia", permanente=True)
                await self._pace(f"notificacoes:{org}:{canal}")
                await channel.enviar(org, prefs.endereco(canal), msg)
            except EnvioFalhou as exc:
                erro = exc.motivo
                (permanentes if exc.permanente else transitorios).append(canal)
                eventos.append({"evento": EV_FALHOU, "canal": canal, "motivo": exc.motivo,
                                "detalhe": {"permanente": exc.permanente, "tentativa": int(row.get("tentativas") or 0)}})
                continue
            entregues.append(canal)
            eventos.append({"evento": EV_ENVIADA, "canal": canal, "detalhe": {"composto_por": msg.composto_por}})
        tentativas = int(row.get("tentativas") or 0)
        if transitorios and tentativas < self.cfg.max_tentativas:
            quando = self._clock() + timedelta(seconds=self.cfg.backoff_s(tentativas))
            self._fechar(row, STATUS_AGENDADA, eventos, {"agendada_para": quando.isoformat(), "canais": transitorios,
                                                         "canais_entregues": entregues, "ultimo_erro": erro})
            return "reagendada:retry"
        falhas = transitorios + permanentes
        if not falhas:
            para, gate_status = STATUS_ENVIADA, "sent"
        elif entregues:
            para, gate_status = STATUS_PARCIAL, "partial"
        else:
            para, gate_status = STATUS_FALHOU, "failed"
        self._fechar(row, para, eventos, {"canais_entregues": entregues, "ultimo_erro": erro})
        self._gate_record(kind, org, gate_status, delivered=1 if entregues else 0, reason=erro)
        return para


__all__ = ["NotificationDispatcher", "Pacer", "RelatorioDespacho", "preferencias_de"]
