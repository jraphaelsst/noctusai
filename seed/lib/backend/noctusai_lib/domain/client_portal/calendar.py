"""`CalendarService` -- every hour that belongs to the professional: taken, forecast and free.

* taken (`sessao`)      a row of the clients organ;
* forecast (`previsto`) a future occurrence of a client's weekly schedule whose session does not exist yet (sessions are
                        created one week ahead), so the panorama is complete and no fixed hour looks free;
* free (`livre`)        an occurrence of an open `availability_slots` row, without exception, that overlaps neither.

"Is it free?" is decided HERE and nowhere else (`Board`). What makes the answer safe to act on is the org's
`calendar_versions` row: it is read BEFORE anything else, and the batch that acts on the answer moves it by
compare-and-set in the same transaction that writes the session. Whoever changed the calendar in between (this service,
or the staff through the clients organ: a trigger) moved it first, so the batch fails and the question is asked again.
Two people can therefore never be put into one hour, and nothing is ever half written.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import date, datetime, time, timedelta
from typing import Any, Callable, Iterator, Mapping, Optional, Sequence
from uuid import uuid4

from noctusai_lib.domain.clients import dates
from noctusai_lib.domain.leads.store import as_dt

from .errors import (
    DATA_INVALIDA, HORARIO_OCUPADO, conflict, estado_invalido, invalid, not_found,
)
from .service import EQUIPE, ClientPortalService, event
from .sql import REQUEST_OPEN
from .store import Op, PortalConflict, insert, lock, update

SEMANAL, UNICA = "semanal", "unica"
ESTA, ESTA_E_SEGUINTES, TODAS = "esta", "esta_e_seguintes", "todas"
MAX_CALENDAR_DAYS = 62
_DAY = timedelta(days=1)
_ATTEMPTS = 3


def horario_ocupado() -> Exception:
    return conflict(HORARIO_OCUPADO, "Já existe algo nesse horário.")


@dataclass(frozen=True)
class Series:
    """A repeating (`weekday`) or single (`first == last`) hour. `last=None` never ends."""

    at: time
    duration_min: int
    first: date
    last: Optional[date] = None
    weekday: Optional[int] = None
    skip: frozenset[date] = frozenset()

    def days(self, lo: date, hi: date) -> Iterator[date]:
        lo, hi = max(lo, self.first), hi if self.last is None else min(hi, self.last)
        if self.weekday is not None:
            lo += timedelta(days=(self.weekday - lo.weekday()) % 7)
        while lo <= hi:
            if lo not in self.skip:
                yield lo
            lo += timedelta(days=7) if self.weekday is not None else _DAY

    def spans(self, tz: Any, lo: date, hi: date) -> list[tuple[datetime, datetime]]:
        starts = (datetime.combine(d, self.at, tzinfo=tz) for d in self.days(lo, hi))
        return [(s, s + timedelta(minutes=self.duration_min)) for s in starts]

    def clashes(self, other: "Series", tz: Any) -> bool:
        """The two ever overlap. Weekly hours repeat every 7 days, so the first common fortnight answers for all of it
        (one more week per skipped date)."""
        lo = max(self.first, other.first)
        hi = min(self.last or date.max, other.last or date.max, lo + timedelta(days=14 + 7 * len(self.skip | other.skip)))
        mine, theirs = self.spans(tz, lo - _DAY, hi + _DAY), other.spans(tz, lo - _DAY, hi + _DAY)
        return any(overlap(a, b) for a in mine for b in theirs)


def overlap(a: tuple[datetime, datetime], b: tuple[datetime, datetime]) -> bool:
    return a[0] < b[1] and b[0] < a[1]


@dataclass
class Board:
    """One reading of the org's calendar from `lo` on."""

    tz: Any
    now: datetime
    version: Optional[int]
    holds_time: Callable[[str], bool]
    sessions: list[dict]
    schedules: list[dict]
    slots: list[dict]
    skips: dict[str, frozenset[date]] = field(default_factory=dict)

    @property
    def today(self) -> date:
        return self.now.astimezone(self.tz).date()

    @staticmethod
    def session_span(row: Mapping[str, Any]) -> tuple[datetime, datetime]:
        start = as_dt(row["starts_at"])
        return start, start + timedelta(minutes=int(row["duration_min"]))

    def live(self, *, but: Optional[str] = None) -> list[tuple[datetime, datetime]]:
        return [self.session_span(r) for r in self.sessions if self.holds_time(r["status"]) and str(r["id"]) != but]

    def forecast_series(self, schedule: Mapping[str, Any]) -> Series:
        """The occurrences no session row speaks for yet: past the schedule's cursor. Up to it the sessions are the truth,
        so an occurrence already moved or cancelled holds nothing."""
        cursor = dates.to_date(schedule.get("materialized_until"))
        first = max(dates.to_date(schedule["starts_on"]), self.today, cursor + _DAY if cursor else date.min)
        return Series(time.fromisoformat(dates.hhmm(schedule["slot_time"])), int(schedule["duration_min"]), first,
                      dates.to_date(schedule.get("ends_on")), int(schedule["weekday"]))

    def forecast(self, lo: date, hi: date) -> list[tuple[dict, date, datetime, datetime]]:
        known = {(str(r.get("schedule_id")), as_dt(r["starts_at"])) for r in self.sessions}
        return [
            (sched, s.astimezone(self.tz).date(), s, e) for sched in self.schedules
            for s, e in self.forecast_series(sched).spans(self.tz, lo, hi) if s > self.now and (str(sched["id"]), s) not in known
        ]

    def slot_series(self, slot: Mapping[str, Any]) -> Series:
        at, duration = time.fromisoformat(dates.hhmm(slot["start_time"])), int(slot["duration_min"])
        if slot["recurrence"] == UNICA:
            day = dates.to_date(slot["slot_date"])
            return Series(at, duration, day, day)
        return Series(at, duration, dates.to_date(slot["starts_on"]), dates.to_date(slot.get("ends_on")), int(slot["weekday"]),
                      self.skips.get(str(slot["id"]), frozenset()))

    def busy(self, lo: date, hi: date, *, but: Optional[str] = None) -> list[tuple[datetime, datetime]]:
        return self.live(but=but) + [(s, e) for _sch, _d, s, e in self.forecast(lo - _DAY, hi + _DAY)]

    def free(self, lo: date, hi: date) -> list[tuple[dict, date, datetime, datetime]]:
        """Every free hour starting after now, in time order."""
        taken = self.busy(lo, hi)
        out = [
            (slot, s.astimezone(self.tz).date(), s, e) for slot in self.slots if slot["status"] == "aberto"
            for s, e in self.slot_series(slot).spans(self.tz, lo, hi) if s > self.now and not any(overlap((s, e), t) for t in taken)
        ]
        return sorted(out, key=lambda x: (x[2], str(x[0]["id"])))

    def is_taken(self, span: tuple[datetime, datetime], *, but: Optional[str] = None) -> bool:
        day = span[0].astimezone(self.tz).date()
        return any(overlap(span, t) for t in self.busy(day, span[1].astimezone(self.tz).date(), but=but))

    def takes_over(self, series: Series) -> bool:
        """Putting a client into `series` would overlap another client, now or on any later date."""
        ours = max(series.first, self.today)
        if any(series.clashes(self.forecast_series(s), self.tz) for s in self.schedules):
            return True
        live = self.live()
        last = max((e.astimezone(self.tz).date() for _s, e in live), default=ours)
        return any(overlap(a, b) for a in series.spans(self.tz, ours, last) for b in live)


class CalendarService:
    def __init__(self, portal: ClientPortalService) -> None:
        self.portal = portal
        self.clients = portal.clients
        self.store = portal.store
        self.config = portal.config
        if self.clients.config.is_billable(self.clients.config.default_session_status):
            raise ValueError("client_portal books nothing when it creates a session: the default session status cannot be billable")

    @property
    def tz(self) -> Any:
        return self.clients.config.tz

    # -- reading -------------------------------------------------------------------------------------

    def board(self, org_id: str, *, since: Optional[datetime] = None, until: Optional[datetime] = None) -> Board:
        """`since` / `until` bound the SESSIONS read (default: from yesterday on, no end)."""
        now = self.portal.now()
        versions = self.store.select("calendar_versions", eq={"org_id": org_id})  # FIRST: see the module docstring
        slots = [s for s in self.store.select("availability_slots", eq={"org_id": org_id}) if s["status"] == "aberto"]
        skips: dict[str, set[date]] = {}
        for row in self.store.select("availability_slot_exceptions", eq={"org_id": org_id}) if slots else []:
            skips.setdefault(str(row["slot_id"]), set()).add(dates.to_date(row["occurrence_date"]))
        rows = self.clients.store
        return Board(
            tz=self.tz, now=now, version=int(versions[0]["version"]) if versions else None,
            holds_time=self.clients.config.holds_time,
            sessions=rows.sessions_between(org_id, dates.utc_iso((since or now) - _DAY), dates.utc_iso(until) if until else "9999-12-31T00:00:00+00:00"),
            schedules=rows.active_schedules(org_id), slots=slots, skips={k: frozenset(v) for k, v in skips.items()},
        )

    def events(self, org_id: str, start: date, end: date) -> list[dict]:
        """Every hour on days `start..end` (inclusive), in time order."""
        if end < start:
            raise invalid("to", "A data final vem antes da inicial.", DATA_INVALIDA)
        if (end - start).days >= MAX_CALENDAR_DAYS:
            raise invalid("to", f"O período máximo é de {MAX_CALENDAR_DAYS} dias.", DATA_INVALIDA)
        lo = datetime.combine(start, time.min, tzinfo=self.tz)
        hi = datetime.combine(end + _DAY, time.min, tzinfo=self.tz)
        board = self.board(org_id, since=min(lo, self.portal.now()), until=hi + _DAY)
        shown = [r for r in board.sessions if lo <= as_dt(r["starts_at"]) < hi]
        forecast = board.forecast(start, end)
        names = {str(c["id"]): c["name"] for c in self.clients.store.clients_by_ids(
            org_id, {str(r["client_id"]) for r in shown} | {str(s["client_id"]) for s, *_ in forecast})}
        asked = {str(r["session_id"]): str(r["id"]) for r in self.store.select(
            "reschedule_requests", eq={"org_id": org_id}, in_={"status": REQUEST_OPEN})}
        labels = {s.slug: s.label for s in self.clients.config.session_statuses}

        def ev(key: str, kind: str, at: datetime, minutes: int, status: str, label: str, **refs: Any) -> dict:
            base = dict.fromkeys(("client_id", "client_name", "session_id", "schedule_id", "slot_id", "open_request_id"))
            return {"key": key, "kind": kind, "starts_at": at.astimezone(self.tz).isoformat(), "duration_min": minutes,
                    "status": status, "status_label": label, **base, **refs}

        out = [
            ev(f"sessao:{r['id']}", "sessao", as_dt(r["starts_at"]), int(r["duration_min"]), r["status"], labels.get(r["status"], r["status"]),
               recurring=bool(r.get("schedule_id")), client_id=str(r["client_id"]), client_name=names.get(str(r["client_id"])),
               session_id=str(r["id"]), schedule_id=str(r["schedule_id"]) if r.get("schedule_id") else None, open_request_id=asked.get(str(r["id"])))
            for r in shown
        ] + [
            ev(f"previsto:{s['id']}:{day}", "previsto", at, int(s["duration_min"]), "prevista", "Prevista", recurring=True,
               client_id=str(s["client_id"]), client_name=names.get(str(s["client_id"])), schedule_id=str(s["id"]))
            for s, day, at, _end in forecast
        ] + [
            ev(f"livre:{s['id']}:{day}", "livre", at, int(s["duration_min"]), "livre", "Livre", recurring=s["recurrence"] == SEMANAL, slot_id=str(s["id"]))
            for s, day, at, _end in board.free(start, end)
        ]
        return sorted(out, key=lambda e: (e["starts_at"], e["key"]))

    # -- writing -------------------------------------------------------------------------------------

    def commit(self, org_id: str, version: Optional[int], ops: Sequence[Op], *, first: Sequence[Op] = ()) -> None:
        """Run `ops` only if the calendar is still the one `version` was read from. `first` = compare-and-sets on existing
        session rows; they come before the version so every writer locks a session and then the version, in that order."""
        now = self.portal.now().isoformat()
        moved = (insert("calendar_versions", {"org_id": org_id, "version": 1}) if version is None
                 else update("calendar_versions", {"org_id": org_id, "version": version}, {"version": version + 1, "updated_at": now}))
        self.store.apply([lock(org_id), *first, moved, *ops])

    def attempt(self, run: Callable[[], Any], *, gave_up: Callable[[], Exception] = horario_ocupado) -> Any:
        """Retry a read-decide-commit that lost a race; the decision is taken again from what is there now."""
        for _ in range(_ATTEMPTS):
            try:
                return run()
            except PortalConflict:
                continue
        raise gave_up()

    def _changed(self, org_id: str, action: str, slot_id: Optional[str], actor: Optional[str], **data: Any) -> Op:
        return event(org_id, "disponibilidade_alterada", actor_kind=EQUIPE, actor=actor, ref_id=slot_id, data={"acao": action, **data}, at=self.portal.now())

    def _future_day(self, day: date, at: time, name: str = "date") -> None:
        if datetime.combine(day, at, tzinfo=self.tz) <= self.portal.now():
            raise invalid(name, "Escolha um horário futuro.", DATA_INVALIDA)

    @staticmethod
    def _within_day(at: time, duration_min: int) -> None:
        if at.hour * 60 + at.minute + duration_min > 24 * 60:
            raise invalid("duration_min", "O horário precisa terminar no mesmo dia.", DATA_INVALIDA)

    def _refuse_overlap(self, board: Board, series: Series, *, slot_id: Optional[str] = None) -> None:
        """A free hour may not repeat over another free hour or a client's fixed hour. A weekly one may cross a single
        session: that date is simply taken."""
        rivals = [board.slot_series(s) for s in board.slots if str(s["id"]) != slot_id] + [board.forecast_series(s) for s in board.schedules]
        if any(series.clashes(r, self.tz) for r in rivals):
            raise horario_ocupado()
        if series.weekday is None and any(overlap(a, b) for a in series.spans(self.tz, series.first, series.first) for b in board.live()):
            raise horario_ocupado()

    def _slot_values(self, org_id: str, series: Series) -> dict:
        weekly = series.weekday is not None
        return {
            "id": str(uuid4()), "org_id": org_id, "recurrence": SEMANAL if weekly else UNICA, "weekday": series.weekday,
            "slot_date": None if weekly else series.first.isoformat(), "start_time": f"{series.at:%H:%M}:00", "duration_min": series.duration_min,
            "starts_on": series.first.isoformat(), "ends_on": series.last.isoformat() if series.last else None, "status": "aberto",
            "filled_schedule_id": None, "filled_session_id": None, "created_at": self.portal.now().isoformat(),
        }

    @staticmethod
    def present_slot(row: Mapping[str, Any]) -> dict:
        return {
            "id": str(row["id"]), "recurrence": row["recurrence"], "weekday": row.get("weekday"), "slot_date": dates.iso_date(row.get("slot_date")),
            "start_time": dates.hhmm(row["start_time"]), "duration_min": int(row["duration_min"]), "starts_on": dates.iso_date(row["starts_on"]),
            "ends_on": dates.iso_date(row.get("ends_on")), "status": row["status"],
            "filled_schedule_id": str(row["filled_schedule_id"]) if row.get("filled_schedule_id") else None,
            "filled_session_id": str(row["filled_session_id"]) if row.get("filled_session_id") else None,
        }

    def _slot(self, org_id: str, slot_id: str) -> dict:
        rows = self.store.select("availability_slots", eq={"org_id": org_id, "id": slot_id})
        if not rows:
            raise not_found("Horário")
        if rows[0]["status"] != "aberto":
            raise estado_invalido()
        return rows[0]

    def create_slot(self, org_id: str, data: Mapping[str, Any], *, actor: Optional[str]) -> dict:
        day, at, duration = data["date"], data["start_time"], int(data["duration_min"])
        self._future_day(day, at)
        self._within_day(at, duration)
        weekly = data["recurrence"] == SEMANAL
        if data.get("ends_on") and (not weekly or data["ends_on"] < day):
            raise invalid("ends_on", "O fim vem depois do início, e só num horário semanal.", DATA_INVALIDA)
        series = Series(at, duration, day, data.get("ends_on") if weekly else day, day.weekday() if weekly else None)

        def run() -> dict:
            board = self.board(org_id)
            self._refuse_overlap(board, series)
            row = self._slot_values(org_id, series)
            self.commit(org_id, board.version, [
                insert("availability_slots", row), self._changed(org_id, "criado", row["id"], actor, recurrence=row["recurrence"])])
            return self.present_slot(row)

        return self.attempt(run)

    def _occurrence(self, series: Series, day: Optional[date]) -> date:
        if day is None:
            raise invalid("date", "Diga a data em que a mudança começa.", DATA_INVALIDA)
        if day not in set(series.days(day, day)):
            raise not_found("Horário")
        return day

    def update_slot(self, org_id: str, slot_id: str, data: Mapping[str, Any], *, actor: Optional[str]) -> dict:
        """`date` is the new day; `occurrence_date` says which occurrence `esta` / `esta_e_seguintes` start from (when absent,
        `date` is that occurrence and the day does not move)."""
        scope = data["scope"]

        def run() -> dict:
            slot, board = self._slot(org_id, slot_id), self.board(org_id)
            now = self.portal.now().isoformat()
            old = board.slot_series(slot)
            weekly = old.weekday is not None
            partial = weekly and scope != TODAS
            occurrence = self._occurrence(old, data.get("occurrence_date") or data.get("date")) if partial else None
            day = data.get("date") or occurrence
            at, duration = data.get("start_time") or old.at, int(data.get("duration_min") or old.duration_min)
            last = data["ends_on"] if "ends_on" in data else old.last
            self._within_day(at, duration)
            if day is not None:
                self._future_day(day, at)
            if not weekly:
                new = Series(at, duration, day or old.first, day or old.first)
            elif scope == ESTA:
                new = Series(at, duration, day, day)
            else:
                first = day if day is not None and (partial or day > old.first) else old.first
                weekday = day.weekday() if day is not None else old.weekday
                kept = frozenset(d for d in old.skip if d >= first) if weekday == old.weekday else frozenset()
                new = Series(at, duration, first, last, weekday, kept)
            if new.last is not None and new.last < new.first:
                raise invalid("ends_on", "O fim vem antes do início.", DATA_INVALIDA)
            note = self._changed(org_id, "alterado", slot_id, actor, scope=scope if weekly else UNICA)
            if not partial or (scope == ESTA_E_SEGUINTES and occurrence <= old.first):
                self._refuse_overlap(board, new, slot_id=slot_id)
                values = {k: v for k, v in self._slot_values(org_id, new).items() if k in (
                    "weekday", "slot_date", "start_time", "duration_min", "starts_on", "ends_on")}
                self.commit(org_id, board.version, [
                    update("availability_slots", {"org_id": org_id, "id": slot_id, "status": "aberto"}, {**values, "updated_at": now}), note])
                return self.present_slot({**slot, **values})
            # Split: what stays of the old hour, checked together with the new one.
            if scope == ESTA:
                rest = replace(old, skip=old.skip | {occurrence})
                cut = insert("availability_slot_exceptions", {"org_id": org_id, "slot_id": slot_id, "occurrence_date": occurrence.isoformat()})
            else:
                rest = replace(old, last=occurrence - _DAY)
                cut = update("availability_slots", {"org_id": org_id, "id": slot_id, "status": "aberto"}, {"ends_on": rest.last.isoformat(), "updated_at": now})
            self._refuse_overlap(board, new, slot_id=slot_id)
            if new.clashes(rest, self.tz):
                raise horario_ocupado()
            row = self._slot_values(org_id, new)
            self.commit(org_id, board.version, [cut, insert("availability_slots", row), *(
                insert("availability_slot_exceptions", {"org_id": org_id, "slot_id": row["id"], "occurrence_date": d.isoformat()}) for d in sorted(new.skip)), note])
            return self.present_slot(row)

        return self.attempt(run)

    def delete_slot(self, org_id: str, slot_id: str, *, scope: str, day: Optional[date], actor: Optional[str]) -> None:
        def run() -> None:
            slot, board = self._slot(org_id, slot_id), self.board(org_id)
            now = self.portal.now().isoformat()
            old = board.slot_series(slot)
            weekly = old.weekday is not None
            occurrence = self._occurrence(old, day) if weekly and scope != TODAS else None
            own = {"org_id": org_id, "id": slot_id, "status": "aberto"}
            if weekly and scope == ESTA:
                cut = insert("availability_slot_exceptions", {"org_id": org_id, "slot_id": slot_id, "occurrence_date": occurrence.isoformat()})
            elif weekly and scope == ESTA_E_SEGUINTES and occurrence > old.first:
                cut = update("availability_slots", own, {"ends_on": (occurrence - _DAY).isoformat(), "updated_at": now})
            else:
                cut = update("availability_slots", own, {"status": "encerrado", "updated_at": now})
            self.commit(org_id, board.version, [cut, self._changed(org_id, "removido", slot_id, actor, scope=scope if weekly else UNICA)])

        self.attempt(run)

    # -- putting a client in an hour -----------------------------------------------------------------

    def _taken_ops(self, org_id: str, client: Mapping[str, Any], series: Series, price_cents: Optional[int], actor: Optional[str]) -> tuple[list[Op], dict]:
        """The clients organ's own rows and events, as ops of this batch."""
        c = self.clients
        if series.weekday is not None:
            row = c.schedule_row(client, {
                "weekday": series.weekday, "time": f"{series.at:%H:%M}", "duration_min": series.duration_min, "price_cents": price_cents,
                "starts_on": series.first, "ends_on": series.last})
            said = c.schedule_created_event(row, actor)
            return [insert("client_schedules", {**row, "org_id": org_id}), insert("client_events", {**said, "org_id": org_id})], {"filled_schedule_id": row["id"]}
        row = c.session_row(client, {"starts_at": datetime.combine(series.first, series.at, tzinfo=self.tz), "duration_min": series.duration_min, "price_cents": price_cents})
        said = c.session_created_event(row, actor)
        return [insert("client_sessions", {**row, "org_id": org_id}), insert("client_events", {**said, "org_id": org_id})], {"filled_session_id": row["id"]}

    def _taken(self, org_id: str, client_id: str, filled: Mapping[str, str]) -> dict:
        """The answer of a fill. A weekly schedule gets its first session now; if that step fails the daily job does it."""
        schedule_id, session_id = filled.get("filled_schedule_id"), filled.get("filled_session_id")
        if schedule_id:
            self.clients.top_up(org_id, client_id=client_id)
            ahead = self.clients.store.sessions_of_schedule_after(org_id, schedule_id, dates.utc_iso(self.portal.now()))
            session_id = str(ahead[0]["id"]) if ahead else None
        return {"schedule_id": schedule_id, "session_id": session_id}

    def fill_slot(self, org_id: str, slot_id: str, data: Mapping[str, Any], *, actor: Optional[str]) -> dict:
        client = self.portal.client_row(org_id, data["client_id"])

        def run() -> dict:
            slot, board = self._slot(org_id, slot_id), self.board(org_id)
            hour = board.slot_series(slot)
            day = self._occurrence(hour, data["date"])
            self._future_day(day, hour.at)
            weekly = data["mode"] == SEMANAL
            series = Series(hour.at, hour.duration_min, day, None if weekly else day, day.weekday() if weekly else None)
            if board.takes_over(series):
                raise horario_ocupado()
            ops, filled = self._taken_ops(org_id, client, series, data.get("price_cents"), actor)
            if weekly or hour.weekday is None:  # one date of a weekly hour leaves the others open
                ops.append(self._fill_op(org_id, slot_id, filled))
            self.commit(org_id, board.version, [*ops, self._changed(org_id, "preenchido", slot_id, actor, mode=data["mode"], date=day.isoformat())])
            return filled

        return self._taken(org_id, str(client["id"]), self.attempt(run))

    def _fill_op(self, org_id: str, slot_id: str, filled: Mapping[str, str]) -> Op:
        return update("availability_slots", {"org_id": org_id, "id": slot_id, "status": "aberto"},
                      {"status": "preenchido", **filled, "updated_at": self.portal.now().isoformat()})

    def covered_slots(self, board: Board, series: Series) -> list[str]:
        """Open hours that `series` takes for good: a single hour it overlaps, a weekly one it repeats over."""
        return [str(s["id"]) for s in board.slots
                if (s["recurrence"] == UNICA or series.weekday is not None) and board.slot_series(s).clashes(series, self.tz)]

    def create_event(self, org_id: str, data: Mapping[str, Any], *, actor: Optional[str]) -> dict:
        """A taken hour with no free hour behind it."""
        client = self.portal.client_row(org_id, data["client_id"])
        day, at = data["date"], data["start_time"]
        self._future_day(day, at)
        weekly = data["recurrence"] == SEMANAL
        series = Series(at, int(data["duration_min"]), day, None if weekly else day, day.weekday() if weekly else None)

        def run() -> dict:
            board = self.board(org_id)
            if board.takes_over(series):
                raise horario_ocupado()
            ops, filled = self._taken_ops(org_id, client, series, data.get("price_cents"), actor)
            ops += [self._fill_op(org_id, slot_id, filled) for slot_id in self.covered_slots(board, series)]
            self.commit(org_id, board.version, ops)
            return filled

        return self._taken(org_id, str(client["id"]), self.attempt(run))

    # -- moving a session ----------------------------------------------------------------------------

    def offer(self, org_id: str, session: Mapping[str, Any], board: Optional[Board] = None) -> list[datetime]:
        """The few free hours a client may pick for `session`: enough to choose, too few to read the agenda from."""
        board = board or self.board(org_id)
        cfg, picked, per_day = self.config, [], {}
        earliest = board.now + timedelta(hours=cfg.slot_min_lead_hours)
        for _slot, day, start, _end in board.free(board.today, board.today + timedelta(days=cfg.slot_days)):
            if start < earliest or int(_slot["duration_min"]) < int(session["duration_min"]) or per_day.get(day, 0) >= cfg.slots_per_day:
                continue
            picked.append(start)
            per_day[day] = per_day.get(day, 0) + 1
            if len(picked) == cfg.slots_max:
                break
        return picked

    def move_session_ops(self, org_id: str, board: Board, session: Mapping[str, Any], start: datetime, actor: Optional[str]) -> tuple[list[Op], list[Op], str]:
        """`(first, ops, new_session_id)`: the old session `remarcada` (only if untouched) and the new one, for `commit`."""
        c = self.clients
        client = self.portal.client_row(org_id, str(session["client_id"]))
        row = c.session_row(client, {
            "starts_at": start, "duration_min": session["duration_min"], "price_cents": session.get("price_cents"),
            "waive_charge": bool(session.get("waive_charge")), "charge_absence": bool(session.get("charge_absence", True))})
        first = [update("client_sessions", {"org_id": org_id, "id": session["id"], "status": session["status"], "starts_at": session["starts_at"]},
                        {"status": "remarcada", "updated_at": self.portal.now().isoformat()})]
        said = [c.session_status_event(session, "remarcada", actor), c.session_created_event(row, actor, rescheduled_from=str(session["id"]))]
        local = start.astimezone(self.tz)
        series = Series(local.time().replace(tzinfo=None), int(row["duration_min"]), local.date(), local.date())
        ops = [insert("client_sessions", {**row, "org_id": org_id}), *(insert("client_events", {**e, "org_id": org_id}) for e in said),
               *(self._fill_op(org_id, sid, {"filled_session_id": row["id"]}) for sid in self.covered_slots(board, series))]
        return first, ops, row["id"]


__all__ = [
    "Board", "CalendarService", "ESTA", "ESTA_E_SEGUINTES", "MAX_CALENDAR_DAYS", "SEMANAL", "Series", "TODAS", "UNICA", "horario_ocupado",
]
