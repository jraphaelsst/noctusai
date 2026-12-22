"""The diary a patient writes between sessions (seven steps; contract §5, §10, §11 S4 and S10).

* A draft is hers alone. Concluding shows it to the clinicians who were granted by name. Editing a concluded entry only
  stores a pending edit, hers alone too: they keep reading the published text until she concludes again. A published edit
  and a delete leave their date behind, never the previous text. Deleting is a real DELETE.
* What she types and what she picks is sealed (`ClientSealer`), every pick padded to one size so that the size tells nothing,
  and leaves this module only in the answer to her or to a clinician: events and notices carry ids.
* Every write also touches her account row, which must still be `ativa`: an erasure running at the same moment either
  waits for the entry and takes it, or makes the write fail.
"""
from __future__ import annotations

import json
from collections import Counter
from datetime import datetime
from typing import Any, Mapping, Optional, Sequence
from uuid import uuid4

from noctusai_lib.domain.client_portal import ClientPortalError, ClientPortalService, ClientSealer, PatientContext, PortalConflict
from noctusai_lib.domain.client_portal.errors import estado_invalido, not_found
from noctusai_lib.domain.client_portal.service import ATIVA, EQUIPE, PACIENTE, event, notice
from noctusai_lib.domain.client_portal.store import Op, delete, insert, update
from noctusai_lib.domain.leads.store import as_dt

from app.portal.catalogo import PERGUNTAS
from app.portal.diary_sql import CHOICE_COLUMNS as CHOICES, DIARY_TABLE as TABLE, PENDING, TEXT_COLUMNS as TEXTS

RASCUNHO, CONCLUIDA = "rascunho", "concluida"
ANOTACAO_INCOMPLETA = "ANOTACAO_INCOMPLETA"
#: what she fills in, step by step
FIELDS = ("happened", "mind", "emotions", "did", "question_id", "answer", "awakened_ids", "extra", "bring")
_REQUIRED = ("happened", "question_id", "bring")
_CHANGES = {"anotacao_editada": "editada", "anotacao_apagada": "apagada"}
_TRIES = 3
_LISTS = ("emotions", "awakened_ids")
#: longer than any pick; JSON ignores the spaces after it
_CHOICE_SIZE = 512


def _incomplete(fields: Sequence[str]) -> ClientPortalError:
    return ClientPortalError(ANOTACAO_INCOMPLETA, "Falta responder alguma parte para concluir.", 422, details={"fields": list(fields)})


class DiaryService:
    def __init__(self, portal: ClientPortalService, sealer: ClientSealer) -> None:
        self.portal = portal
        self.store = portal.store
        self.sealer = sealer

    # -- reading -------------------------------------------------------------------------------------

    def _rows(self, ctx: PatientContext, **eq: str) -> list[dict]:
        return self.store.select(TABLE, eq={"org_id": ctx.org_id, "client_id": ctx.client_id, **eq}, desc=True)

    def _row(self, ctx: PatientContext, entry_id: str) -> dict:
        rows = self._rows(ctx, id=entry_id)
        if not rows:
            raise not_found("Anotação")
        return rows[0]

    def published(self, row: Mapping[str, Any]) -> dict:
        """The entry as a clinician reads it: a pending edit does not exist here, not even as a changed `updated_at`."""
        shown = self._shown(row)
        shown["updated_at"] = shown["edited_at"] or shown["concluded_at"]
        return shown

    def present(self, row: Mapping[str, Any]) -> dict:
        """The entry as she sees it, with the edit she has not published."""
        return {**self._shown(row), PENDING: self._pending(row)}

    def _pending(self, row: Mapping[str, Any]) -> Optional[dict]:
        text = self.sealer.open(str(row["org_id"]), TABLE, str(row["id"]), PENDING, row.get(PENDING))
        return None if text is None else json.loads(text)

    def _shown(self, row: Mapping[str, Any]) -> dict:
        org_id, rid = str(row["org_id"]), str(row["id"])
        return {
            "id": rid, "status": row["status"], "session_id": str(row["session_id"]) if row.get("session_id") else None,
            **{c: self.sealer.open(org_id, TABLE, rid, c, row.get(c)) for c in TEXTS},
            **{c: self._choice(c, self.sealer.open(org_id, TABLE, rid, c, row.get(c))) for c in CHOICES},
            **{c: self.portal.local(row.get(c)) for c in ("created_at", "updated_at", "concluded_at", "edited_at")},
        }

    @staticmethod
    def _choice(column: str, opened: Optional[str]) -> Any:
        if opened is None:
            return [] if column in _LISTS else None
        return json.loads(opened)

    def own(self, ctx: PatientContext) -> list[dict]:
        return [self.present(r) for r in self._rows(ctx)]

    def get(self, ctx: PatientContext, entry_id: str) -> dict:
        return self.present(self._row(ctx, entry_id))

    def per_session(self, ctx: PatientContext) -> dict[str, int]:
        return dict(Counter(str(r["session_id"]) for r in self._rows(ctx, status=CONCLUIDA) if r.get("session_id")))

    # -- writing -------------------------------------------------------------------------------------

    def _alive(self, ctx: PatientContext, now: datetime) -> Op:
        return update("portal_accounts", {"org_id": ctx.org_id, "id": ctx.account["id"], "status": ATIVA}, {"last_seen_at": now.isoformat()})

    def _event(self, ctx: PatientContext, kind: str, entry_id: str, now: datetime, **data: Any) -> Op:
        return event(ctx.org_id, kind, client_id=ctx.client_id, actor_kind=PACIENTE, actor=ctx.user_id, ref_id=entry_id, data=data, at=now)

    @staticmethod
    def _clean(data: Mapping[str, Any]) -> dict[str, Any]:
        """What was sent, as the entry shows it (a blank text is no text)."""
        out = {k: ((v if v and v.strip() else None) if k in TEXTS else v) for k, v in data.items()}
        out.update({k: list(out[k] or []) for k in _LISTS if k in out})
        return out

    @staticmethod
    def _with_question(fields: Mapping[str, Any]) -> dict[str, Any]:
        if "question_id" not in fields:
            return dict(fields)
        return {**fields, "question_text": PERGUNTAS[fields["question_id"]] if fields["question_id"] else None}

    def _columns(self, ctx: PatientContext, entry_id: str, fields: Mapping[str, Any]) -> dict[str, Any]:
        """Every field she fills in, sealed. Nothing picked is stored like nothing typed: NULL."""
        clear = {k: (json.dumps(v).ljust(_CHOICE_SIZE) if v else None) if k in CHOICES else v for k, v in self._with_question(fields).items()}
        return self.sealer.seal(ctx.org_id, ctx.client_id, TABLE, entry_id, clear)

    def create(self, ctx: PatientContext, data: Mapping[str, Any]) -> dict:
        now, entry_id = self.portal.now(), str(uuid4())
        row = {"id": entry_id, "org_id": ctx.org_id, "client_id": ctx.client_id, "status": RASCUNHO,
               **self._columns(ctx, entry_id, self._clean(data)), "created_at": now.isoformat(), "updated_at": now.isoformat()}
        try:
            return self.present(self.store.apply([self._alive(ctx, now), insert(TABLE, row)])[1])
        except PortalConflict as exc:
            raise estado_invalido() from exc

    def _change(self, ctx: PatientContext, row: Mapping[str, Any], values: Mapping[str, Any], now: datetime, extra: Sequence[Op] = ()) -> Optional[dict]:
        """Compare-and-set on the row that was read; None when it changed meanwhile."""
        match = {"org_id": ctx.org_id, "client_id": ctx.client_id, "id": row["id"], "updated_at": row["updated_at"]}
        try:
            return self.store.apply([self._alive(ctx, now), update(TABLE, match, {**values, "updated_at": now.isoformat()}), *extra])[1]
        except PortalConflict:
            return None

    def edit(self, ctx: PatientContext, entry_id: str, data: Mapping[str, Any]) -> dict:
        """A draft changes in place. A concluded entry only gains (or loses) a pending edit: nobody is told."""
        wanted = self._clean(data)
        for _ in range(_TRIES):
            row = self._row(ctx, entry_id)
            shown = self.present(row)
            if row["status"] == CONCLUIDA:
                before = shown[PENDING]
                after: Optional[dict] = {**{f: shown[f] for f in FIELDS}, **(before or {}), **wanted}
                if all(after[f] == shown[f] for f in FIELDS):
                    after = None  # back to what is published
                if after == before:
                    return shown
                values = self.sealer.seal(ctx.org_id, ctx.client_id, TABLE, entry_id,
                                          {PENDING: None if after is None else json.dumps(after, ensure_ascii=False)})
            else:
                changed = {k: v for k, v in wanted.items() if shown[k] != v}
                if not changed:
                    return shown
                values = self._columns(ctx, entry_id, changed)
            saved = self._change(ctx, row, values, self.portal.now())
            if saved is not None:
                return self.present(saved)
        raise estado_invalido()

    def discard(self, ctx: PatientContext, entry_id: str) -> dict:
        """Throw the pending edit away; the published text was never touched."""
        for _ in range(_TRIES):
            row = self._row(ctx, entry_id)
            if row.get(PENDING) is None:
                return self.present(row)
            saved = self._change(ctx, row, {PENDING: None}, self.portal.now())
            if saved is not None:
                return self.present(saved)
        raise estado_invalido()

    def conclude(self, ctx: PatientContext, entry_id: str) -> dict:
        """What she wrote becomes what the clinicians read: a draft for the first time, or the pending edit of a concluded
        entry. With nothing to publish it changes nothing and tells nobody."""
        for _ in range(_TRIES):
            row, now = self._row(ctx, entry_id), self.portal.now()
            first = row["status"] == RASCUNHO
            pending = None if first else self._pending(row)
            if not first and pending is None:
                return self.present(row)
            missing = [f for f in _REQUIRED if not (row if pending is None else pending).get(f)]
            if missing:
                raise _incomplete(missing)
            if first:
                session_id = self._next_session(ctx)
                values: dict[str, Any] = {"status": CONCLUIDA, "concluded_at": now.isoformat(), "session_id": session_id}
                told = [self._event(ctx, "anotacao_concluida", entry_id, now, session_id=session_id),
                        notice(ctx.org_id, "anotacao_concluida", client_id=ctx.client_id, ref_id=entry_id)]
            else:
                shown = self._shown(row)
                changed = {f: v for f, v in pending.items() if shown[f] != v}
                values = {**self._columns(ctx, entry_id, changed), PENDING: None, "edited_at": now.isoformat()}
                told = [self._event(ctx, "anotacao_editada", entry_id, now),
                        notice(ctx.org_id, "anotacao_editada", client_id=ctx.client_id, ref_id=entry_id)]
            saved = self._change(ctx, row, values, now, told)
            if saved is not None:
                return self.present(saved)
        raise estado_invalido()

    def _next_session(self, ctx: PatientContext) -> Optional[str]:
        clients, now = self.portal.clients, self.portal.now()
        ahead = [s for s in clients.store.sessions_of_clients(ctx.org_id, [ctx.client_id])
                 if s["status"] == clients.config.default_session_status and as_dt(s["starts_at"]) > now]
        return str(min(ahead, key=lambda s: as_dt(s["starts_at"]))["id"]) if ahead else None

    def erase(self, ctx: PatientContext, entry_id: str) -> None:
        """Gone for good. Only a concluded entry leaves a mark, because only that one was ever shown to somebody."""
        for _ in range(_TRIES):
            row, now = self._row(ctx, entry_id), self.portal.now()
            ops = [self._alive(ctx, now),
                   delete(TABLE, {"org_id": ctx.org_id, "client_id": ctx.client_id, "id": entry_id, "status": row["status"]})]
            if row["status"] == CONCLUIDA:
                ops += [self._event(ctx, "anotacao_apagada", entry_id, now),
                        notice(ctx.org_id, "anotacao_apagada", client_id=ctx.client_id, ref_id=entry_id)]
            try:
                self.store.apply(ops)
                return
            except PortalConflict:
                continue
        raise estado_invalido()

    # -- the clinician -------------------------------------------------------------------------------

    def read_by_staff(self, org_id: str, client_id: str, *, actor: Optional[str]) -> dict:
        """The concluded entries of one patient. The reading is recorded BEFORE anything is opened: no record, no text."""
        client_id = str(self.portal.client_row(org_id, client_id)["id"])
        own = {"org_id": org_id, "client_id": client_id}
        rows = self.store.select(TABLE, eq={**own, "status": CONCLUIDA}, order="concluded_at", desc=True)
        self.store.apply([event(org_id, "anotacao_lida", client_id=client_id, actor_kind=EQUIPE, actor=actor,
                                data={"entry_ids": [str(r["id"]) for r in rows]}, at=self.portal.now())])
        marks = self.store.select("portal_events", eq=own, in_={"kind": tuple(_CHANGES)}, order="occurred_at", desc=True)
        return {"entries": [self.published(r) for r in rows],
                "changes": [{"kind": _CHANGES[e["kind"]], "entry_id": str(e["ref_id"]), "occurred_at": self.portal.local(e["occurred_at"])} for e in marks]}


__all__ = ["ANOTACAO_INCOMPLETA", "CONCLUIDA", "DiaryService", "RASCUNHO"]
