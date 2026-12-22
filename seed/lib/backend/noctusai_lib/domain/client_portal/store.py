"""`PortalStore` -- rows of the client portal: reads by column, writes as ATOMIC batches (Protocol + Fake + Real + factory).

Reads take the columns they filter on explicitly (`eq=`): two lookups are legitimately not org-scoped, because the org
is what they find out -- the account of a login and the invite of a token. Every other caller passes `org_id`.

Writes go through `apply([Op, ...])`: one transaction. An update / delete that expects one row and matches none (the
compare-and-set lost) or a UNIQUE guard raise :class:`PortalConflict`, and nothing of the batch is stored.
"""
from __future__ import annotations

import copy
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Mapping, Optional, Protocol, Sequence
from uuid import uuid4

from noctusai_lib.domain.clients import FakeClientsStore
from noctusai_lib.domain.leads.store import as_dt
from noctusai_lib.primitives.postgrest_errors import is_unique_violation

from .sql import APPLY_CONFLICT, APPLY_LIMIT, APPLY_RPC, ERASE_RPC, ERASED_EVENT, PORTAL_TABLES, REQUEST_OPEN

_PAGE = 1000
_MAX_IN = 100


class PortalConflict(Exception):
    """The batch was refused: a compare-and-set matched no row, or a UNIQUE guard (`guard`) already holds the value."""

    def __init__(self, guard: str = "") -> None:
        super().__init__(f"portal write refused ({guard or 'row changed'})")
        self.guard = guard


class PortalLimit(PortalConflict):
    """The batch was refused by a cap (`assert_max`)."""


@dataclass(frozen=True)
class Op:
    op: str  # insert | update | delete | lock | assert_max
    table: str
    values: Mapping[str, Any] = field(default_factory=dict)
    match: Mapping[str, Any] = field(default_factory=dict)
    expect: str = "one"  # one | any
    max: Optional[int] = None

    def as_json(self) -> dict:
        return {"op": self.op, "table": self.table, "values": dict(self.values), "match": dict(self.match), "expect": self.expect, "max": self.max}


def insert(table: str, values: Mapping[str, Any]) -> Op:
    return Op("insert", table, values)


def update(table: str, match: Mapping[str, Any], values: Mapping[str, Any], *, expect: str = "one") -> Op:
    return Op("update", table, values, match, expect)


def delete(table: str, match: Mapping[str, Any], *, expect: str = "one") -> Op:
    return Op("delete", table, {}, match, expect)


def lock(org_id: str) -> Op:
    """Serialize the org's batches: this one waits for (and then sees) every batch that locked before it."""
    return Op("lock", "", {}, {"org_id": org_id})


def assert_max(table: str, match: Mapping[str, Any], limit: int) -> Op:
    """Abort (:class:`PortalLimit`) when more than `limit` rows match, counting the ops before it in this batch."""
    return Op("assert_max", table, {}, match, "any", limit)


class PortalStore(Protocol):
    def select(
        self, table: str, *, eq: Mapping[str, Any], in_: Optional[Mapping[str, Sequence[Any]]] = None,
        gt: Optional[Mapping[str, str]] = None, order: str = "created_at", desc: bool = False,
    ) -> list[dict]:
        """Every matching row (paged past PostgREST's 1 000-row cap), ordered by `order` then id. `gt` compares instants."""

    def apply(self, ops: Sequence[Op]) -> list[Optional[dict]]:
        """Run the batch as one transaction; returns each op's row (None for `expect="any"`)."""

    def due_notices(self, now: str, limit: int) -> list[dict]:
        """The oldest outbox rows of EVERY org with a channel still to tell and whose time has come."""

    def erase_client(self, org_id: str, client_id: str, *, actor: Optional[str]) -> None:
        """Everything the client wrote and her access, gone in one transaction; her record and money stay (`portal_erase_sql`)."""


#: (guard name, columns, predicate) of each table's UNIQUE indexes -- the Fake refuses exactly what the DDL refuses
_UNIQUE: dict[str, tuple[tuple[str, tuple[str, ...], Callable[[dict], bool]], ...]] = {
    "portal_accounts": (
        ("uq_portal_accounts_client", ("client_id",), lambda r: True),
        ("uq_portal_accounts_user", ("user_id",), lambda r: True),
    ),
    "portal_invites": (
        ("uq_portal_invites_token", ("token_hash",), lambda r: True),
        ("uq_portal_invites_pendente", ("client_id",), lambda r: r.get("status") == "pendente"),
    ),
    "clinician_grants": (("uq_clinician_grants_user", ("org_id", "user_id"), lambda r: True),),
    "calendar_versions": (("uq_calendar_versions_org", ("org_id",), lambda r: True),),
    "availability_slot_exceptions": (("uq_availability_slot_exceptions", ("slot_id", "occurrence_date"), lambda r: True),),
    "reschedule_requests": (("uq_reschedule_requests_open", ("session_id",), lambda r: r.get("status") in REQUEST_OPEN),),
}
_APPEND_ONLY = ("portal_consents", "portal_events", "client_events")
#: the clients organ's tables a batch may write, by their name in `FakeClientsStore`
_CLIENT_TABLES = {"clients": "clients", "client_schedules": "schedules", "client_sessions": "sessions", "client_events": "events"}


class FakePortalStore:
    """In-memory store with the database's semantics: atomic batches (a lock + copy-on-write), UNIQUE guards, the
    `ativa needs confirmed_at` CHECK and append-only tables. `clients` is the clients organ's fake store: a batch writes its
    rows in the same step. `extra_tables` adds a product's own tables (its diary).
    The triggers are NOT here (a change made through the clients organ closes no request and moves no calendar version):
    what depends on them is tested on Postgres."""

    def __init__(self, clients: Optional[FakeClientsStore] = None, *, extra_tables: Sequence[str] = (),
                 clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc)) -> None:
        self.clients = clients or FakeClientsStore()
        self.tables: dict[str, list[dict]] = {t: [] for t in (*PORTAL_TABLES, *extra_tables)}
        self._extra = tuple(extra_tables)
        self._clock = clock
        self._lock = threading.Lock()

    def select(self, table, *, eq, in_=None, gt=None, order="created_at", desc=False) -> list[dict]:
        with self._lock:
            rows = [copy.deepcopy(r) for r in self.tables[table]]
        rows = [r for r in rows if _matches(r, eq) and all(str(r.get(k)) in {str(v) for v in vs} for k, vs in (in_ or {}).items())]
        rows = [r for r in rows if all(r.get(k) is not None and as_dt(r[k]) > as_dt(v) for k, v in (gt or {}).items())]
        return sorted(rows, key=lambda r: (str(r.get(order) or ""), str(r["id"])), reverse=desc)

    def apply(self, ops: Sequence[Op]) -> list[Optional[dict]]:
        with self._lock:
            draft = copy.deepcopy(self.tables)
            draft.update({name: copy.deepcopy(list(self.clients.tables[own].values())) for name, own in _CLIENT_TABLES.items()})
            out = [self._one(draft, op) for op in ops]
            for name, own in _CLIENT_TABLES.items():  # commit: everything or nothing
                self.clients.tables[own] = {r["id"]: r for r in draft.pop(name)}
            self.tables = draft
            return copy.deepcopy(out)

    def due_notices(self, now, limit) -> list[dict]:
        with self._lock:
            rows = [copy.deepcopy(r) for r in self.tables["portal_notices"]]
        due = [r for r in rows if "pendente" in (r["bell_status"], r["whatsapp_status"])
               and as_dt(r.get("next_attempt_at") or r["created_at"]) <= as_dt(now)]
        return sorted(due, key=lambda r: str(r.get("next_attempt_at") or r["created_at"]))[:limit]

    def erase_client(self, org_id, client_id, *, actor) -> None:
        with self._lock:
            if self.clients.get_client(str(org_id), str(client_id)) is None:
                raise PortalConflict()
            mine = {"org_id": org_id, "client_id": client_id}
            for t in ("portal_accounts", "portal_invites", "portal_notices", *self._extra):
                self.tables[t] = [r for r in self.tables[t] if not _matches(r, mine)]
            now = self._clock().isoformat()
            for r in (r for t in ("portal_consents", "reschedule_requests", "portal_events") for r in self.tables[t] if _matches(r, mine)):
                if "text_sha256" in r:
                    r["user_id"] = None
                elif "session_id" in r:
                    r.update(preference_text=None, reply_text=None, resolved_at=r.get("resolved_at") or now, updated_at=now,
                             status="cancelada" if r["status"] in REQUEST_OPEN else r["status"])
                elif r["kind"] != ERASED_EVENT:
                    r.update(client_id=None, ref_id=None, data={}, actor=None if r["actor_kind"] == "paciente" else r["actor"])
            self.tables["portal_events"].append({
                "id": str(uuid4()), "org_id": org_id, "client_id": client_id, "actor_kind": "equipe", "actor": actor, "kind": ERASED_EVENT,
                "ref_id": None, "data": {}, "occurred_at": now, "created_at": now, "updated_at": now})

    def _one(self, draft: dict[str, list[dict]], op: Op) -> Optional[dict]:
        if op.op == "lock":
            return None  # `apply` already runs one batch at a time
        rows = draft[op.table]
        if op.op == "assert_max":
            if sum(1 for r in rows if _matches(r, op.match)) > op.max:
                raise PortalLimit(op.table)
            return None
        now = self._clock().isoformat()
        if op.op == "insert":
            row = {"id": str(uuid4()), "created_at": now, "updated_at": now, **copy.deepcopy(dict(op.values))}
            rows.append(row)
            self._check(op.table, rows, row)
            return row
        if op.table in _APPEND_ONLY:
            raise PermissionError(f"{op.table} is append-only")
        if "org_id" not in op.match:
            raise ValueError("match must name org_id")
        hits = [r for r in rows if _matches(r, op.match)]
        if op.expect == "one" and len(hits) != 1:
            raise PortalConflict()
        for r in hits:
            if op.op == "delete":
                rows.remove(r)
            else:
                r.update(copy.deepcopy(dict(op.values)))
                self._check(op.table, rows, r)
        return hits[0] if op.expect == "one" else None

    @staticmethod
    def _check(table: str, rows: list[dict], row: dict) -> None:
        if table == "portal_accounts" and row.get("status") != "aguardando_confirmacao" and not row.get("confirmed_at"):
            raise ValueError("portal_accounts_confirmed")
        for guard, cols, applies in _UNIQUE.get(table, ()):
            key = [str(row.get(c)) for c in cols]
            if applies(row) and sum(1 for r in rows if applies(r) and [str(r.get(c)) for c in cols] == key) > 1:
                raise PortalConflict(guard)


def _matches(row: Mapping[str, Any], match: Mapping[str, Any]) -> bool:
    return all((row.get(k) is None) if v is None else (row.get(k) is not None and str(row[k]) == str(v)) for k, v in match.items())


class SupabasePortalStore:
    """The Real store over a service-role PostgREST client pinned to the product schema. `rpc` is the rendered
    `portal_apply_sql` function and `erase_rpc` the rendered `portal_erase_sql` (the organ's, or a product's own instances for
    its tables: pass both, or an erasure would leave the product's rows behind)."""

    def __init__(self, client: Any, *, rpc: str = APPLY_RPC, erase_rpc: str = ERASE_RPC) -> None:
        if (rpc == APPLY_RPC) != (erase_rpc == ERASE_RPC):
            raise ValueError("a product with its own tables renders both functions: pass rpc AND erase_rpc")
        self._erase_rpc = erase_rpc
        self._client = client
        self._rpc = rpc

    def select(self, table, *, eq, in_=None, gt=None, order="created_at", desc=False) -> list[dict]:
        if any(not len(vs) for vs in (in_ or {}).values()):
            return []
        if any(len(vs) > _MAX_IN for vs in (in_ or {}).values()):
            raise ValueError(f"in_ takes at most {_MAX_IN} values")
        out: list[dict] = []
        while True:
            q = self._client.table(table).select("*")
            for k, v in eq.items():
                q = q.is_(k, "null") if v is None else q.eq(k, str(v))
            for k, vs in (in_ or {}).items():
                q = q.in_(k, [str(v) for v in vs])  # a few statuses or ids: `_MAX_IN` keeps the URL short
            for k, v in (gt or {}).items():
                q = q.gt(k, v)
            page = q.order(order, desc=desc).order("id", desc=desc).range(len(out), len(out) + _PAGE - 1).execute().data or []
            out.extend(dict(r) for r in page)
            if len(page) < _PAGE:
                return out

    def apply(self, ops: Sequence[Op]) -> list[Optional[dict]]:
        try:
            data = self._client.rpc(self._rpc, {"p_ops": [op.as_json() for op in ops]}).execute().data
        except Exception as exc:  # noqa: BLE001 -- only the two refusals are translated; everything else propagates
            text = str(exc)
            if APPLY_CONFLICT in text:
                raise PortalConflict() from exc
            if APPLY_LIMIT in text:
                raise PortalLimit() from exc
            if "deadlock detected" in text:  # nothing was stored: the caller decides again, as with a lost compare-and-set
                raise PortalConflict("deadlock") from exc
            if is_unique_violation(exc):
                guards = [g for specs in _UNIQUE.values() for g, _c, _p in specs]
                raise PortalConflict(next((g for g in guards if g in text), "unique")) from exc
            raise
        if not isinstance(data, list) or len(data) != len(ops):
            raise RuntimeError(f"{self._rpc} answered {type(data).__name__}, expected one result per op")
        return data

    def due_notices(self, now, limit) -> list[dict]:
        q = self._client.table("portal_notices").select("*").or_("bell_status.eq.pendente,whatsapp_status.eq.pendente")
        return [dict(r) for r in q.lte("next_attempt_at", now).order("next_attempt_at").limit(limit).execute().data or []]

    def erase_client(self, org_id, client_id, *, actor) -> None:
        try:
            self._client.rpc(self._erase_rpc, {"p_org": str(org_id), "p_client": str(client_id), "p_actor": actor}).execute()
        except Exception as exc:  # noqa: BLE001 -- only "no such client" is translated
            if APPLY_CONFLICT in str(exc):
                raise PortalConflict() from exc
            raise


def build_portal_store(
    client: Any = None, *, fake: bool = False, rpc: str = APPLY_RPC, erase_rpc: str = ERASE_RPC, clients: Optional[FakeClientsStore] = None,
) -> PortalStore:
    """Factory: `fake=True` (over the fake `clients` store) for tests / local; otherwise a client is REQUIRED (never a silent
    fall back to memory)."""
    if fake:
        return FakePortalStore(clients)
    if client is None:
        raise ValueError("build_portal_store needs a PostgREST client (pass fake=True for the in-memory store)")
    return SupabasePortalStore(client, rpc=rpc, erase_rpc=erase_rpc)


__all__ = [
    "FakePortalStore", "Op", "PortalConflict", "PortalLimit", "PortalStore", "SupabasePortalStore", "assert_max", "build_portal_store",
    "delete", "insert", "lock", "update",
]
