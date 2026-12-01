"""`NotificationScheduler` -- the seam every host feature calls to schedule, cancel and reschedule a notification.

    s = NotificationScheduler(cfg, catalogo, store)
    n = s.agendar(org_id, Principal.user(uid), quando, "agenda.lembrete", Ref("agenda_evento", ev_id),
                  canais=["whatsapp", "email"], contexto={"titulo": ..., "inicio": "14:00"})
    s.reagendar(org_id, ref=Ref("agenda_evento", ev_id), tipo="agenda.lembrete", quando=novo)   # the event moved
    s.cancelar(org_id, ref=Ref("agenda_evento", ev_id), motivo="evento_cancelado")              # the event is gone

Idempotent: the default `idem_key` is `<tipo>:<ref.kind>:<ref.id>:<principal.kind>:<principal.id>`, so scheduling the
same reminder twice returns the first row. Only internal principals (users) can be scheduled; the send-time recipient policy
still applies. Nothing is sent here -- the dispatcher job sends.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable, Mapping, Optional, Sequence

from .catalog import CatalogoNotificacoes
from .config import NotificationDispatchConfig
from .errors import (
    CANAL_NAO_PERMITIDO, DESTINATARIO_NAO_INTERNO, ESTADO_INVALIDO, NAO_ENCONTRADA, TIPO_DESCONHECIDO, InvalidState,
    NotificationNotFound, invalid,
)
from .store import T_EVENTS, T_NOTIFICACOES, NotificationStore
from .types import (
    EV_CANCELADA, EV_LIDA, EV_REAGENDADA, PRINCIPAL_USER, STATUS_AGENDADA, STATUS_CANCELADA, STATUS_ENVIADA, STATUS_PARCIAL,
    Principal, Ref,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Actor:
    kind: str = "system"
    id: Optional[str] = None


def idem_key_padrao(tipo: str, ref: Ref, principal: Principal) -> str:
    return f"{tipo}:{ref.kind}:{ref.id}:{principal.kind}:{principal.id}"


class NotificationScheduler:
    """Schedule / cancel / reschedule. `on_agendada()` is called after a new row is stored (wake the dispatcher)."""

    def __init__(self, cfg: NotificationDispatchConfig, catalogo: CatalogoNotificacoes, store: NotificationStore, *,
                 on_agendada: Optional[Callable[[], None]] = None) -> None:
        self.cfg, self.catalogo, self.store = cfg, catalogo, store
        self._on_agendada = on_agendada

    # -- schedule --------------------------------------------------------------------------------------------------
    def agendar(self, org_id: str, principal: Principal, quando: datetime, tipo: str, ref: Ref,
                canais: Optional[Sequence[str]] = None, *, contexto: Optional[Mapping[str, Any]] = None,
                idem_key: Optional[str] = None, actor: Actor = Actor()) -> dict:
        t = self.catalogo.get(tipo)
        if t is None:
            raise invalid("tipo", f"Tipo de notificação desconhecido: {tipo}.", code=TIPO_DESCONHECIDO)
        if t.audiencia != "interno" or principal.kind != PRINCIPAL_USER:
            raise invalid("principal", "Notificações só podem ser enviadas para a equipe interna.",
                          code=DESTINATARIO_NAO_INTERNO)
        escolhidos = tuple(dict.fromkeys(canais or t.canais_permitidos))
        fora = [c for c in escolhidos if c not in t.canais_permitidos]
        if fora or not escolhidos:
            raise invalid("canais", f"Canal não permitido para {tipo}: {', '.join(fora) or '(nenhum)'}.", code=CANAL_NAO_PERMITIDO)
        if quando.tzinfo is None:
            raise ValueError("NotificationScheduler.agendar: `quando` must be timezone-aware")
        out = self.store.ledger.agendar(org_id, {
            "tipo": tipo, "principal_kind": principal.kind, "principal_id": principal.id, "ref_kind": ref.kind,
            "ref_id": ref.id, "agendada_para": quando.isoformat(), "canais": list(escolhidos),
            "idem_key": idem_key or idem_key_padrao(tipo, ref, principal), "contexto": dict(contexto or {}),
            "actor_kind": actor.kind, "actor_id": actor.id, "remetente": self.cfg.sender_agent_key,
        })
        if out.get("changed") and self._on_agendada is not None:
            try:
                self._on_agendada()
            except Exception:  # noqa: BLE001 - waking is an optimisation; the job's fallback tick still picks it up
                logger.warning("notification scheduler: wake hook failed (the next tick still sends)", exc_info=True)
        return out["row"]

    # -- find ------------------------------------------------------------------------------------------------------
    def pendentes(self, org_id: str, *, ref: Optional[Ref] = None, tipo: Optional[str] = None,
                  principal: Optional[Principal] = None) -> list[dict]:
        eq: dict[str, Any] = {"status": STATUS_AGENDADA}
        if ref is not None:
            eq.update(ref_kind=ref.kind, ref_id=ref.id)
        if tipo is not None:
            eq["tipo"] = tipo
        if principal is not None:
            eq.update(principal_kind=principal.kind, principal_id=principal.id)
        return self.store.tables.select(T_NOTIFICACOES, str(org_id), eq=eq, order=(("agendada_para", False),))

    def _alvos(self, org_id, notificacao_id, ref, tipo, principal) -> list[str]:
        if notificacao_id:
            return [str(notificacao_id)]
        if ref is None:
            raise ValueError("pass notificacao_id or ref")
        return [r["id"] for r in self.pendentes(org_id, ref=ref, tipo=tipo, principal=principal)]

    # -- cancel / reschedule ---------------------------------------------------------------------------------------
    def cancelar(self, org_id: str, *, notificacao_id: Optional[str] = None, ref: Optional[Ref] = None,
                 tipo: Optional[str] = None, principal: Optional[Principal] = None, motivo: str = "cancelada",
                 actor: Actor = Actor()) -> list[dict]:
        """Cancel the pending notification(s). An already-sent / already-cancelled one by id raises `invalid`."""
        out = []
        for nid in self._alvos(org_id, notificacao_id, ref, tipo, principal):
            out.append(self._transicionar(org_id, nid, [STATUS_AGENDADA], STATUS_CANCELADA, {}, {
                "evento": EV_CANCELADA, "motivo": motivo, "actor_kind": actor.kind, "actor_id": actor.id,
                "remetente": self.cfg.sender_agent_key}))
        return out

    def reagendar(self, org_id: str, quando: datetime, *, notificacao_id: Optional[str] = None, ref: Optional[Ref] = None,
                  tipo: Optional[str] = None, principal: Optional[Principal] = None,
                  contexto: Optional[Mapping[str, Any]] = None, actor: Actor = Actor()) -> list[dict]:
        """Move the pending notification(s) to `quando` (and refresh `contexto` when given)."""
        if quando.tzinfo is None:
            raise ValueError("NotificationScheduler.reagendar: `quando` must be timezone-aware")
        patch: dict[str, Any] = {"agendada_para": quando.isoformat()}
        if contexto is not None:
            patch["contexto"] = dict(contexto)
        out = []
        for nid in self._alvos(org_id, notificacao_id, ref, tipo, principal):
            out.append(self._transicionar(org_id, nid, [STATUS_AGENDADA], STATUS_AGENDADA, patch, {
                "evento": EV_REAGENDADA, "actor_kind": actor.kind, "actor_id": actor.id,
                "remetente": self.cfg.sender_agent_key, "detalhe": {"agendada_para": patch["agendada_para"]}}))
        if out and self._on_agendada is not None:
            try:
                self._on_agendada()
            except Exception:  # noqa: BLE001 - same as agendar
                logger.warning("notification scheduler: wake hook failed (the next tick still sends)", exc_info=True)
        return out

    def marcar_lida(self, org_id: str, notificacao_id: str, *, actor: Actor) -> None:
        """Record that the principal read it (an event only: status stays). Only a delivered notification can be read."""
        row = self.store.tables.get(T_NOTIFICACOES, str(org_id), str(notificacao_id))
        if row is None:
            raise invalid("notificacao_id", "Notificação não encontrada.", code=NAO_ENCONTRADA)
        if row["status"] not in (STATUS_ENVIADA, STATUS_PARCIAL):
            raise invalid("status", "Só uma notificação entregue pode ser marcada como lida.", code=ESTADO_INVALIDO)
        self.store.tables.insert(T_EVENTS, str(org_id), [{
            "notificacao_id": row["id"], "evento": EV_LIDA, "de_status": row["status"], "para_status": row["status"],
            "actor_kind": actor.kind, "actor_id": actor.id, "remetente": self.cfg.sender_agent_key, "detalhe": {}}])

    def _transicionar(self, org_id, nid, de, para, patch, evento) -> dict:
        try:
            return self.store.ledger.transicionar(org_id, nid, de=de, para=para, patch=patch, eventos=[evento])["row"]
        except NotificationNotFound as exc:
            raise invalid("notificacao_id", "Notificação não encontrada.", code=NAO_ENCONTRADA) from exc
        except InvalidState as exc:
            raise invalid("status", "A notificação já foi enviada, cancelada ou está em envio.", code=ESTADO_INVALIDO) from exc


__all__ = ["Actor", "NotificationScheduler", "idem_key_padrao"]
