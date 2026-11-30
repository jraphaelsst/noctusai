"""Reminder hook: every event/task reminder becomes a SCHEDULED NOTIFICATION REQUEST via a seam.

The agenda never sends anything. It computes WHEN each reminder fires and asks the notifications dispatcher
(a parallel slice of one-agentic-ops: email + WhatsApp) through ``NotificationScheduler``:

    agendar(principal, quando, tipo='agenda.lembrete'|'tarefa.lembrete', ref, canais)
    cancelar(ref_prefixo)       # the agenda re-plans an entity's reminders on every change

``ref`` is deterministic — ``agenda:compromisso:<id>:<ocorrencia ISO>:<metodo>:<minutos>`` /
``agenda:tarefa:<id>:<metodo>:<minutos>`` — so ``agendar`` is idempotent on it and ``cancelar`` drops every
reminder of an entity by prefix ``agenda:compromisso:<id>:``.

Wiring: the dispatcher slice calls ``registrar_notification_scheduler(impl)`` at app wiring. Until it does,
``make_notification_scheduler()`` returns ``SchedulerSemDispatcher``, which logs each request at WARNING
(never a silent drop) — NOC-REMEDIATE[agenda-notification-dispatcher]: register the real dispatcher from the
notifications slice of one-agentic-ops — 2026-11-30.

Recurring events: reminders are planned for instances inside ``HORIZONTE`` (14 days); the daily
``agenda_lembretes_horizonte`` job re-plans (idempotent on ``ref``), so an endless series keeps firing.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from typing import Iterable, Literal, Optional, Protocol

from app.modules.agenda import recorrencia as rec

logger = logging.getLogger(__name__)

HORIZONTE = timedelta(days=14)
#: a date-only task reminds relative to this local time
HORA_PADRAO_TAREFA = time(9, 0)

Tipo = Literal["agenda.lembrete", "tarefa.lembrete"]


@dataclass(frozen=True)
class Principal:
    tipo: Literal["usuario", "agente"]
    id: str


@dataclass(frozen=True)
class PedidoLembrete:
    principal: Principal
    quando: datetime
    tipo: Tipo
    ref: str
    canais: tuple[str, ...]


class NotificationScheduler(Protocol):
    def agendar(
        self, principal: Principal, quando: datetime, tipo: Tipo, ref: str, canais: list[str]
    ) -> None: ...

    def cancelar(self, ref_prefixo: str) -> None: ...


@dataclass
class FakeNotificationScheduler:
    pedidos: dict[tuple[str, str], PedidoLembrete] = field(default_factory=dict)
    cancelados: list[str] = field(default_factory=list)

    def agendar(self, principal, quando, tipo, ref, canais):
        self.pedidos[(ref, principal.id)] = PedidoLembrete(principal, quando, tipo, ref, tuple(canais))

    def cancelar(self, ref_prefixo):
        self.cancelados.append(ref_prefixo)
        for k in [k for k in self.pedidos if k[0].startswith(ref_prefixo)]:
            del self.pedidos[k]


class SchedulerSemDispatcher:
    def agendar(self, principal, quando, tipo, ref, canais):
        logger.warning(
            "agenda: lembrete %s para %s:%s em %s NAO agendado — nenhum NotificationScheduler registrado "
            "(NOC-REMEDIATE[agenda-notification-dispatcher])",
            ref, principal.tipo, principal.id, quando.isoformat(),
        )

    def cancelar(self, ref_prefixo):
        logger.warning("agenda: cancelar lembretes %s ignorado — nenhum NotificationScheduler registrado", ref_prefixo)


_registrado: Optional[NotificationScheduler] = None


def registrar_notification_scheduler(impl: Optional[NotificationScheduler]) -> None:
    global _registrado
    _registrado = impl


def make_notification_scheduler() -> NotificationScheduler:
    return _registrado or SchedulerSemDispatcher()


# ── planning (pure) ──────────────────────────────────────────────────────────


def _canais(metodo: str) -> list[str]:
    return {"email": ["email"], "whatsapp": ["whatsapp"], "popup": ["app"]}.get(metodo, [metodo])


def principais_do_compromisso(c: dict, convidados: Iterable[dict], calendario: Optional[dict]) -> list[Principal]:
    out: dict[str, Principal] = {}
    if c.get("criado_por_tipo") in ("usuario", "agente") and c.get("criado_por_id"):
        out[str(c["criado_por_id"])] = Principal(c["criado_por_tipo"], str(c["criado_por_id"]))
    if calendario and calendario.get("dono_tipo") == "usuario" and calendario.get("dono_user_id"):
        uid = str(calendario["dono_user_id"])
        out[uid] = Principal("usuario", uid)
    for g in convidados:
        if g.get("user_id") and g.get("resposta") != "recusado":
            out[str(g["user_id"])] = Principal("usuario", str(g["user_id"]))
    return list(out.values())


def planejar_compromisso(
    c: dict, principais: list[Principal], agora: datetime, overrides: Iterable[dict] = ()
) -> list[PedidoLembrete]:
    if c.get("excluido_em") or c.get("status") == "cancelado" or not c.get("lembretes"):
        return []
    rows = [c, *overrides]
    pedidos = []
    for o in rec.expandir(rows, agora, agora + HORIZONTE + timedelta(days=1)):
        if o.row.get("status") == "cancelado":
            continue
        for lem in o.row.get("lembretes") or c.get("lembretes") or []:
            quando = o.inicio - timedelta(minutes=int(lem["minutos"]))
            if quando < agora or quando > agora + HORIZONTE:
                continue
            chave = o.chave or rec.iso(o.inicio)
            ref = f"agenda:compromisso:{c['id']}:{chave}:{lem['metodo']}:{lem['minutos']}"
            for p in principais:
                pedidos.append(PedidoLembrete(p, quando, "agenda.lembrete", ref, tuple(_canais(lem["metodo"]))))
    return pedidos


def momento_tarefa(t: dict) -> Optional[datetime]:
    if not t.get("data"):
        return None
    d = t["data"] if isinstance(t["data"], date) else date.fromisoformat(str(t["data"]))
    h = t.get("hora")
    hh = h if isinstance(h, time) else (time.fromisoformat(str(h)) if h else HORA_PADRAO_TAREFA)
    return datetime.combine(d, hh, tzinfo=rec.fuso(t.get("fuso") or "America/Sao_Paulo")).astimezone(timezone.utc)


def planejar_tarefa(t: dict, principais: list[Principal], agora: datetime) -> list[PedidoLembrete]:
    if t.get("excluida_em") or t.get("concluida_em") or not t.get("lembretes"):
        return []
    m = momento_tarefa(t)
    if m is None:
        return []
    pedidos = []
    for lem in t["lembretes"]:
        quando = m - timedelta(minutes=int(lem["minutos"]))
        if quando < agora or quando > agora + HORIZONTE:
            continue
        ref = f"agenda:tarefa:{t['id']}:{lem['metodo']}:{lem['minutos']}"
        for p in principais:
            pedidos.append(PedidoLembrete(p, quando, "tarefa.lembrete", ref, tuple(_canais(lem["metodo"]))))
    return pedidos


def emitir(sched: NotificationScheduler, prefixo: str, pedidos: list[PedidoLembrete]) -> None:
    """Re-plan an entity: drop its outstanding reminders, then request the current ones.

    A dispatcher failure is logged at ERROR and does not undo the agenda write (the write already
    committed; the daily horizon job re-plans)."""
    try:
        sched.cancelar(prefixo)
        for p in pedidos:
            sched.agendar(p.principal, p.quando, p.tipo, p.ref, list(p.canais))
    except Exception:  # noqa: BLE001 — logged loud; the horizon job is the retry
        logger.exception("agenda: falha ao agendar lembretes de %s (o job diario replaneja)", prefixo)


__all__ = [
    "FakeNotificationScheduler",
    "HORIZONTE",
    "NotificationScheduler",
    "PedidoLembrete",
    "Principal",
    "SchedulerSemDispatcher",
    "emitir",
    "make_notification_scheduler",
    "momento_tarefa",
    "planejar_compromisso",
    "planejar_tarefa",
    "principais_do_compromisso",
    "registrar_notification_scheduler",
]
