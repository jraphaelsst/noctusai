"""`RescheduleService` -- a client asks to move ONE session; the staff confirm, propose another hour or decline.

    aguardando_clinica -- confirm --> confirmada        aguardando_paciente -- accept --> confirmada
                       -- decline --> recusada                              -- reply  --> aguardando_clinica
                       -- propose --> aguardando_paciente
    either open state  -- cancel (client) --> cancelada

Confirming (either side) is ONE transaction: the old session `remarcada`, the new one, the request with its
`new_session_id`, the hour it takes and the events. A request is therefore never `confirmada` without its session, and
never has two. The session keeps its time until then; if the staff change it themselves, a trigger closes the request.

What the two sides write is sealed (`ClientSealer`) and never enters an event or a notice.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Mapping, Optional, Sequence
from uuid import uuid4

from noctusai_lib.domain.clients import dates
from noctusai_lib.domain.leads.store import as_dt

from .calendar import CalendarService, horario_ocupado
from .errors import (
    DATA_INVALIDA, HORARIO_OBRIGATORIO, LIMITE_DE_PEDIDOS, PEDIDO_ABERTO, conflict, estado_invalido, horario_indisponivel, invalid,
    not_found, sessao_nao_remarcavel,
)
from .sealer import ClientSealer
from .service import EQUIPE, PACIENTE, PatientContext, event, notice
from .sql import REQUEST_OPEN
from .store import Op, PortalConflict, insert, update

CLINICA, CLIENTE = REQUEST_OPEN
TABLE = "reschedule_requests"
_TEXTS = ("preference_text", "reply_text")


class RescheduleService:
    def __init__(self, calendar: CalendarService, sealer: ClientSealer) -> None:
        self.calendar = calendar
        self.portal = calendar.portal
        self.store = calendar.store
        self.clients = calendar.clients
        self.sealer = sealer

    # -- what the client sees ------------------------------------------------------------------------

    def _session(self, ctx: PatientContext, session_id: str) -> dict:
        row = self.clients.store.get_session(ctx.org_id, session_id)
        if row is None or str(row["client_id"]) != ctx.client_id:
            raise not_found("Sessão")
        return row

    def _movable(self, session: Optional[Mapping[str, Any]]) -> bool:
        return (session is not None and session["status"] == self.clients.config.default_session_status
                and as_dt(session["starts_at"]) > self.portal.now())

    def sessions(self, ctx: PatientContext, entries: Mapping[str, int]) -> dict:
        """Her next session and the past ones (newest first); `entries` = how many diary entries each session has."""
        now, scheduled = self.portal.now(), self.clients.config.default_session_status
        labels = {s.slug: s.label for s in self.clients.config.session_statuses}
        rows = sorted(self.clients.store.sessions_of_clients(ctx.org_id, [ctx.client_id]), key=lambda r: as_dt(r["starts_at"]))
        asked = {str(r["session_id"]): str(r["id"]) for r in self.store.select(
            TABLE, eq={"org_id": ctx.org_id, "client_id": ctx.client_id}, in_={"status": REQUEST_OPEN})}

        def view(r: Mapping[str, Any]) -> dict:
            sid = str(r["id"])
            return {"id": sid, "starts_at": self.portal.local(r["starts_at"]), "duration_min": int(r["duration_min"]), "status": r["status"],
                    "status_label": labels.get(r["status"], r["status"]), "open_request_id": asked.get(sid), "entries_count": entries.get(sid, 0)}

        ahead = [r for r in rows if as_dt(r["starts_at"]) > now and r["status"] == scheduled]
        return {"next": view(ahead[0]) if ahead else None, "past": [view(r) for r in reversed(rows) if as_dt(r["starts_at"]) <= now]}

    def slots(self, ctx: PatientContext, session_id: str) -> list[dict]:
        session = self._session(ctx, session_id)
        if not self._movable(session):
            raise sessao_nao_remarcavel()
        return [{"starts_at": self.portal.local(at), "duration_min": int(session["duration_min"])} for at in self.calendar.offer(ctx.org_id, session)]

    def present(self, row: Mapping[str, Any]) -> dict:
        org_id, rid = str(row["org_id"]), str(row["id"])
        texts = {c: self.sealer.open(org_id, TABLE, rid, c, row.get(c)) for c in _TEXTS}
        return {"id": rid, "session_id": str(row["session_id"]), "status": row["status"], **texts,
                **{c: self.portal.local(row.get(c)) for c in ("session_starts_at", "requested_starts_at", "proposed_starts_at", "created_at", "updated_at")}}

    def own(self, ctx: PatientContext) -> list[dict]:
        return [self.present(r) for r in self.store.select(TABLE, eq={"org_id": ctx.org_id, "client_id": ctx.client_id}, desc=True)]

    # -- what the client does ------------------------------------------------------------------------

    def _wish(self, ctx: PatientContext, session: Mapping[str, Any], request_id: str, starts_at: Optional[datetime], preference: Optional[str]) -> dict:
        """The columns of what she asks for: one of the hours offered to her, or a free text."""
        if starts_at is not None:
            if starts_at.tzinfo is None or starts_at not in self.calendar.offer(ctx.org_id, session):
                raise horario_indisponivel()  # taken, blocked, outside or unknown: one answer for all
            return {"requested_starts_at": dates.utc_iso(starts_at), "preference_text": None}
        sealed = self.sealer.seal(ctx.org_id, ctx.client_id, TABLE, request_id, {"preference_text": preference})
        return {"requested_starts_at": None, **sealed}

    def ask(self, ctx: PatientContext, session_id: str, *, starts_at: Optional[datetime], preference: Optional[str]) -> dict:
        session = self._session(ctx, session_id)
        if not self._movable(session):
            raise sessao_nao_remarcavel()
        own = {"org_id": ctx.org_id, "client_id": ctx.client_id}
        if self.store.select(TABLE, eq={**own, "session_id": session_id}, in_={"status": REQUEST_OPEN}):
            raise conflict(PEDIDO_ABERTO, "Já existe um pedido aberto para esta sessão.")
        now, request_id = self.portal.now(), str(uuid4())
        if len(self.store.select(TABLE, eq=own, gt={"created_at": (now - timedelta(days=1)).isoformat()})) >= self.portal.config.requests_per_day:
            raise conflict(LIMITE_DE_PEDIDOS, "Você já fez vários pedidos hoje. Tente de novo amanhã.")
        row = {"id": request_id, **own, "session_id": session_id, "session_starts_at": session["starts_at"], "status": CLINICA,
               "proposed_starts_at": None, "reply_text": None, "new_session_id": None, "resolved_at": None,
               "created_at": now.isoformat(), "updated_at": now.isoformat(), **self._wish(ctx, session, request_id, starts_at, preference)}
        try:
            self.store.apply([
                # Only if the session is still the one she saw: a change the staff made meanwhile has nothing to close yet.
                update("client_sessions", {**own, "id": session_id, "status": session["status"], "starts_at": session["starts_at"]}, {"status": session["status"]}),
                insert(TABLE, row), self._said(ctx, request_id, "remarcacao_pedida", {"escolheu_horario": starts_at is not None}),
                notice(ctx.org_id, "remarcacao_pedida", client_id=ctx.client_id, ref_id=request_id),
            ])
        except PortalConflict as exc:
            raise (conflict(PEDIDO_ABERTO, "Já existe um pedido aberto para esta sessão.") if exc.guard else sessao_nao_remarcavel()) from exc
        return self.present(row)

    def _said(self, ctx: PatientContext, request_id: str, kind: str, data: Optional[Mapping[str, Any]] = None) -> Op:
        return event(ctx.org_id, kind, client_id=ctx.client_id, actor_kind=PACIENTE, actor=ctx.user_id, ref_id=request_id, data=data, at=self.portal.now())

    def _request(self, org_id: str, request_id: str, states: Sequence[str], **eq: str) -> dict:
        rows = self.store.select(TABLE, eq={"org_id": org_id, "id": request_id, **eq})
        if not rows:
            raise not_found("Pedido")
        if rows[0]["status"] not in states:
            raise estado_invalido()
        return rows[0]

    def _move(self, row: Mapping[str, Any], to: str, values: Mapping[str, Any]) -> tuple[Op, dict]:
        """The request's compare-and-set and the row it leaves."""
        now = self.portal.now().isoformat()
        values = {**values, "status": to, "updated_at": now, **({} if to in REQUEST_OPEN else {"resolved_at": now})}
        match = {"org_id": row["org_id"], "id": row["id"], "status": row["status"], "updated_at": row["updated_at"]}
        return update(TABLE, match, values), {**row, **values}

    def _apply(self, ops: Sequence[Op]) -> None:
        try:
            self.store.apply(ops)
        except PortalConflict as exc:
            raise estado_invalido() from exc

    def reply(self, ctx: PatientContext, request_id: str, *, starts_at: Optional[datetime], preference: Optional[str]) -> dict:
        row = self._request(ctx.org_id, request_id, (CLIENTE,), client_id=ctx.client_id)
        wish = self._wish(ctx, self._session(ctx, str(row["session_id"])), request_id, starts_at, preference)
        moved, after = self._move(row, CLINICA, {**wish, "proposed_starts_at": None, "reply_text": None})
        self._apply([moved, self._said(ctx, request_id, "remarcacao_pedida", {"escolheu_horario": starts_at is not None, "resposta": True}),
                     notice(ctx.org_id, "remarcacao_respondida", client_id=ctx.client_id, ref_id=request_id)])
        return self.present(after)

    def cancel(self, ctx: PatientContext, request_id: str) -> dict:
        row = self._request(ctx.org_id, request_id, REQUEST_OPEN, client_id=ctx.client_id)
        moved, after = self._move(row, "cancelada", {})
        self._apply([moved, self._said(ctx, request_id, "remarcacao_cancelada"),
                     notice(ctx.org_id, "remarcacao_cancelada", client_id=ctx.client_id, ref_id=request_id, whatsapp=False)])
        return self.present(after)

    def accept(self, ctx: PatientContext, request_id: str) -> dict:
        def run() -> dict:
            row = self._request(ctx.org_id, request_id, (CLIENTE,), client_id=ctx.client_id)
            tell = notice(ctx.org_id, "remarcacao_aceita", client_id=ctx.client_id, ref_id=request_id)
            return self._confirm(row, as_dt(row["proposed_starts_at"]), PACIENTE, ctx.user_id, horario_indisponivel, tell)

        return self.present(self.calendar.attempt(run, gave_up=horario_indisponivel))

    # -- confirming (either side) --------------------------------------------------------------------

    def _confirm(self, row: Mapping[str, Any], start: datetime, actor_kind: str, actor: Optional[str], refused: Any, *extra: Op) -> dict:
        org_id, request_id = str(row["org_id"]), str(row["id"])
        board = self.calendar.board(org_id)  # before the session, so a change to it moves the version we commit against
        session = self.clients.store.get_session(org_id, str(row["session_id"]))
        if not self._movable(session):
            raise sessao_nao_remarcavel()
        end = start + timedelta(minutes=int(session["duration_min"]))
        if start <= board.now:
            raise horario_indisponivel()
        if board.is_taken((start, end), but=str(session["id"])):
            raise refused()
        first, ops, new_id = self.calendar.move_session_ops(org_id, board, session, start, actor)
        moved, after = self._move(row, "confirmada", {"new_session_id": new_id})
        said = event(org_id, "remarcacao_confirmada", client_id=str(row["client_id"]), actor_kind=actor_kind, actor=actor, ref_id=request_id,
                     data={"new_session_id": new_id, "starts_at": dates.utc_iso(start)}, at=self.portal.now())
        self.calendar.commit(org_id, board.version, [*ops, moved, said, *extra], first=first)
        return after

    # -- staff side ----------------------------------------------------------------------------------

    def listed(self, org_id: str, *, only_open: bool) -> list[dict]:
        rows = self.store.select(TABLE, eq={"org_id": org_id}, in_={"status": REQUEST_OPEN} if only_open else None, desc=True)
        names = {str(c["id"]): c["name"] for c in self.clients.store.clients_by_ids(org_id, {str(r["client_id"]) for r in rows})}
        return [self._for_staff(r, names.get(str(r["client_id"]))) for r in rows]

    def _for_staff(self, row: Mapping[str, Any], name: Optional[str] = None) -> dict:
        client_id = str(row["client_id"])
        return {**self.present(row), "client_id": client_id, "client_name": name or self.portal.client_row(str(row["org_id"]), client_id)["name"]}

    def _open_hour(self, org_id: str, row: Mapping[str, Any], start: datetime) -> None:
        session = self.clients.store.get_session(org_id, str(row["session_id"]))
        if not self._movable(session):
            raise sessao_nao_remarcavel()
        if self.calendar.board(org_id).is_taken((start, start + timedelta(minutes=int(session["duration_min"]))), but=str(session["id"])):
            raise horario_ocupado()

    def _instant(self, value: datetime) -> datetime:
        value = value if value.tzinfo else value.replace(tzinfo=self.calendar.tz)
        if value <= self.portal.now():
            raise invalid("starts_at", "Escolha um horário futuro.", DATA_INVALIDA)
        return value

    def confirm(self, org_id: str, request_id: str, *, starts_at: Optional[datetime], actor: Optional[str]) -> dict:
        def run() -> dict:
            row = self._request(org_id, request_id, (CLINICA,))
            asked = as_dt(row.get("requested_starts_at"))
            start = self._instant(starts_at) if starts_at is not None else asked
            if start is None:
                raise invalid("starts_at", "Escolha o horário da nova sessão.", HORARIO_OBRIGATORIO)
            if asked is not None and start != asked:
                raise invalid("starts_at", "Ela pediu outro horário. Para mudar, envie uma contraproposta.", DATA_INVALIDA)
            return self._confirm(row, start, EQUIPE, actor, horario_ocupado)

        return self._for_staff(self.calendar.attempt(run))

    def propose(self, org_id: str, request_id: str, *, starts_at: datetime, reply: Optional[str], actor: Optional[str]) -> dict:
        row, start = self._request(org_id, request_id, (CLINICA,)), self._instant(starts_at)
        self._open_hour(org_id, row, start)
        return self._answer(row, CLIENTE, "remarcacao_contraproposta", reply, actor, {"proposed_starts_at": dates.utc_iso(start)})

    def decline(self, org_id: str, request_id: str, *, reply: Optional[str], actor: Optional[str]) -> dict:
        return self._answer(self._request(org_id, request_id, (CLINICA,)), "recusada", "remarcacao_recusada", reply, actor, {})

    def _answer(self, row: Mapping[str, Any], to: str, kind: str, reply: Optional[str], actor: Optional[str], values: Mapping[str, Any]) -> dict:
        org_id, client_id, request_id = str(row["org_id"]), str(row["client_id"]), str(row["id"])
        sealed = self.sealer.seal(org_id, client_id, TABLE, request_id, {"reply_text": (reply or "").strip() or None})
        moved, after = self._move(row, to, {**values, **sealed})
        self._apply([moved, event(org_id, kind, client_id=client_id, actor_kind=EQUIPE, actor=actor, ref_id=request_id, data=values, at=self.portal.now())])
        return self._for_staff(after)


__all__ = ["RescheduleService"]
