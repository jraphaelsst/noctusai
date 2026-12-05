"""Time-based retention purge of idle WhatsApp conversations (LGPD arts. 15-16) -- the reusable mechanism.

A product that stores WhatsApp conversations promises a retention period; this module is the ONE place that selects
"idle for >= N days, not tied to a business record" and either reports it (``dry_run``) or erases it (``delete``).
The product plugs in two seams and keeps its own deletion semantics:

* :class:`RetentionSource` -- lists the idle chats and says which of them are tied to a business record (a deal/card);
* ``erase`` -- the product's OWN erasure function (the one its "delete my data" request already runs), so the purge
  deletes exactly what a data-subject deletion deletes, never a second, divergent set.

Mode (``RETENTION_PURGE_MODE``): ``off`` (does nothing) | ``dry_run`` (the DEFAULT: nothing is deleted, the would-be
set is recorded) | ``delete`` (erases). An unrecognised value raises -- it never degrades silently to ``delete``.

Event-oriented: every run appends immutable events through a :class:`RetentionEventSink` -- one ``org`` event per
organisation with idle chats and one ``run`` event with the totals. An event carries COUNTS and opaque chat refs
(``chat_ref``: a one-way hash of connection + chat id), never a message, a name, a phone number or a raw chat id (a
WhatsApp chat id IS the phone number).

Seed IO shape: Protocol + Fake (:class:`InMemoryRetentionEventSink`, :class:`FakeRetentionSource`); the Real source
and sink live in the consuming product (they own the tables).
"""
from __future__ import annotations

import enum
import hashlib
import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Iterable, Optional, Protocol
from uuid import UUID

logger = logging.getLogger(__name__)

__all__ = [
    "ChatEraser",
    "FakeRetentionSource",
    "IdleChat",
    "InMemoryRetentionEventSink",
    "RetentionEvent",
    "RetentionEventSink",
    "RetentionMode",
    "RetentionRunReport",
    "RetentionSource",
    "chat_ref",
    "parse_retention_mode",
    "retention_events_table_ddl",
    "run_conversation_retention",
]

#: Event kinds (intent-named, past tense).
KIND_DRY_RUN = "retention_purge_simulated"
KIND_DELETED = "retention_purge_executed"
SCOPE_ORG = "org"
SCOPE_RUN = "run"

#: At most this many chat refs ride one org event (the count is always exact; ``refs_truncated`` says so).
MAX_REFS_PER_EVENT = 500


class RetentionMode(str, enum.Enum):
    OFF = "off"
    DRY_RUN = "dry_run"
    DELETE = "delete"


def parse_retention_mode(
    value: "str | RetentionMode | None", *, default: RetentionMode = RetentionMode.DRY_RUN
) -> RetentionMode:
    """``None`` / blank -> ``default`` (dry_run). Anything else must be one of the three names (case-insensitive);
    a typo raises ``ValueError`` -- a purge never guesses which mode the owner meant."""
    if isinstance(value, RetentionMode):
        return value
    if value is None or not str(value).strip():
        return default
    try:
        return RetentionMode(str(value).strip().lower())
    except ValueError:
        raise ValueError(
            f"retention purge mode {value!r} is not one of {[m.value for m in RetentionMode]}"
        ) from None


def chat_ref(connection_id: "UUID | str", chat_id: str) -> str:
    """Opaque, stable reference to one chat for events/logs (16 hex of SHA-256 over connection + chat id). The same
    chat has the same ref in every run, so a dry-run set can be compared with what a later run would erase."""
    return hashlib.sha256(f"{connection_id}:{chat_id}".encode()).hexdigest()[:16]


@dataclass(frozen=True)
class IdleChat:
    """One chat the source found idle past the cutoff. ``deal_linked``: tied to a business record -> never purged here."""

    org_id: UUID
    connection_id: UUID
    chat_id: str
    last_activity_at: datetime
    deal_linked: bool = False


class RetentionSource(Protocol):
    def idle_chats(self, cutoff: datetime) -> Iterable[IdleChat]:
        """Every chat whose last activity is BEFORE ``cutoff`` (linked or not -- the organ counts the linked ones)."""
        ...

    def still_purgeable(self, chat: IdleChat, cutoff: datetime) -> bool:
        """Re-read ONE chat right before an erase: still idle past ``cutoff`` and still not deal-linked. Guards the
        window between the listing and the erase (a message or a new link may have arrived)."""
        ...


#: The product's own erasure of one chat (the data-subject deletion). Raises on failure.
ChatEraser = Callable[[IdleChat], Any]


@dataclass(frozen=True)
class RetentionEvent:
    kind: str
    scope: str  # "org" | "run"
    run_id: UUID
    mode: str
    retention_days: int
    cutoff: datetime
    org_id: Optional[UUID]
    idle_count: int
    deal_linked_excluded: int
    eligible_count: int
    erased_count: int
    failed_count: int
    chat_refs: tuple[str, ...] = ()
    refs_truncated: bool = False
    occurred_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def as_row(self) -> dict[str, Any]:
        return {
            "kind": self.kind, "scope": self.scope, "run_id": str(self.run_id), "mode": self.mode,
            "retention_days": self.retention_days, "cutoff": self.cutoff.isoformat(),
            "org_id": str(self.org_id) if self.org_id else None, "idle_count": self.idle_count,
            "deal_linked_excluded": self.deal_linked_excluded, "eligible_count": self.eligible_count,
            "erased_count": self.erased_count, "failed_count": self.failed_count,
            "chat_refs": list(self.chat_refs), "refs_truncated": self.refs_truncated,
            "occurred_at": self.occurred_at.isoformat(),
        }


class RetentionEventSink(Protocol):
    def record(self, event: RetentionEvent) -> None: ...


class InMemoryRetentionEventSink:
    """Fake sink: keeps the events in a list."""

    def __init__(self) -> None:
        self.events: list[RetentionEvent] = []

    def record(self, event: RetentionEvent) -> None:
        self.events.append(event)


class FakeRetentionSource:
    """Fake source over an in-memory list of :class:`IdleChat`; ``changed`` simulates a chat that got a message (or a
    deal link) between the listing and the erase."""

    def __init__(self, chats: Iterable[IdleChat] = ()) -> None:
        self.chats = list(chats)
        self.changed: set[tuple[UUID, str]] = set()

    def idle_chats(self, cutoff: datetime) -> Iterable[IdleChat]:
        return [c for c in self.chats if c.last_activity_at < cutoff]

    def still_purgeable(self, chat: IdleChat, cutoff: datetime) -> bool:
        return (chat.connection_id, chat.chat_id) not in self.changed and not chat.deal_linked


@dataclass(frozen=True)
class RetentionRunReport:
    mode: RetentionMode
    run_id: UUID
    retention_days: int
    cutoff: datetime
    idle_count: int = 0
    deal_linked_excluded: int = 0
    eligible_count: int = 0
    erased_count: int = 0
    failed_count: int = 0
    skipped_changed_count: int = 0
    orgs: int = 0

    def as_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode.value, "run_id": str(self.run_id), "retention_days": self.retention_days,
            "cutoff": self.cutoff.isoformat(), "idle": self.idle_count,
            "deal_linked_excluded": self.deal_linked_excluded, "eligible": self.eligible_count,
            "erased": self.erased_count, "failed": self.failed_count,
            "skipped_changed": self.skipped_changed_count, "orgs": self.orgs,
        }


def run_conversation_retention(
    *,
    mode: "str | RetentionMode | None",
    retention_days: int,
    source: RetentionSource,
    erase: ChatEraser,
    sink: RetentionEventSink,
    now: Optional[datetime] = None,
    max_refs: int = MAX_REFS_PER_EVENT,
) -> RetentionRunReport:
    """One pass. ``off``: returns at once (no read, no event). ``dry_run``: lists, classifies, records events,
    ERASES NOTHING (``erase`` is never called). ``delete``: erases each eligible chat through ``erase`` (a failure is
    logged by type, counted, and the walk continues), then records what happened."""
    resolved = parse_retention_mode(mode)
    if retention_days < 1:
        raise ValueError(f"retention_days must be >= 1, got {retention_days}")
    moment = now or datetime.now(timezone.utc)
    cutoff = moment - timedelta(days=retention_days)
    run_id = uuid.uuid4()
    if resolved is RetentionMode.OFF:
        logger.info("conversation retention: mode=off -- nothing read, nothing recorded")
        return RetentionRunReport(RetentionMode.OFF, run_id, retention_days, cutoff)

    per_org: dict[UUID, dict[str, Any]] = {}
    for chat in source.idle_chats(cutoff):
        bucket = per_org.setdefault(chat.org_id, {"idle": 0, "linked": 0, "eligible": []})
        bucket["idle"] += 1
        if chat.deal_linked:
            bucket["linked"] += 1
        else:
            bucket["eligible"].append(chat)

    kind = KIND_DRY_RUN if resolved is RetentionMode.DRY_RUN else KIND_DELETED
    totals = {"idle": 0, "linked": 0, "eligible": 0, "erased": 0, "failed": 0, "changed": 0}
    for org_id, bucket in per_org.items():
        erased = failed = changed = 0
        refs: list[str] = []
        for chat in bucket["eligible"]:
            refs.append(chat_ref(chat.connection_id, chat.chat_id))
            if resolved is not RetentionMode.DELETE:
                continue
            if not source.still_purgeable(chat, cutoff):
                changed += 1
                continue
            try:
                erase(chat)
                erased += 1
            except Exception as exc:  # one chat's failure must not stop the walk; counted + logged, never swallowed
                failed += 1
                logger.error(
                    "conversation retention: erase failed org=%s chat_ref=%s (%s)",
                    org_id, chat_ref(chat.connection_id, chat.chat_id), type(exc).__name__,
                )
        eligible = len(bucket["eligible"])
        sink.record(RetentionEvent(
            kind=kind, scope=SCOPE_ORG, run_id=run_id, mode=resolved.value, retention_days=retention_days,
            cutoff=cutoff, org_id=org_id, idle_count=bucket["idle"], deal_linked_excluded=bucket["linked"],
            eligible_count=eligible, erased_count=erased, failed_count=failed,
            chat_refs=tuple(refs[:max_refs]), refs_truncated=len(refs) > max_refs, occurred_at=moment,
        ))
        for key, val in (("idle", bucket["idle"]), ("linked", bucket["linked"]), ("eligible", eligible),
                         ("erased", erased), ("failed", failed), ("changed", changed)):
            totals[key] += val

    sink.record(RetentionEvent(
        kind=kind, scope=SCOPE_RUN, run_id=run_id, mode=resolved.value, retention_days=retention_days, cutoff=cutoff,
        org_id=None, idle_count=totals["idle"], deal_linked_excluded=totals["linked"],
        eligible_count=totals["eligible"], erased_count=totals["erased"], failed_count=totals["failed"],
        occurred_at=moment,
    ))
    report = RetentionRunReport(
        resolved, run_id, retention_days, cutoff, totals["idle"], totals["linked"], totals["eligible"],
        totals["erased"], totals["failed"], totals["changed"], len(per_org),
    )
    logger.info(
        "conversation retention: mode=%s %s -- %s", resolved.value, report.as_dict(),
        "NOTHING DELETED (dry_run)" if resolved is RetentionMode.DRY_RUN else "see counts",
    )
    return report


def retention_events_table_ddl(schema: str, *, table: str = "conversation_retention_events") -> str:
    """Authoring-time DDL (a product copies it into its migration, like the inbox table templates): the append-only
    event table + a per-run summary view (``<table>_runs``). Service role only (``tier:service``); INSERT/SELECT only,
    UPDATE/DELETE refused by a trigger and ungranted. Idempotent."""
    for ident in (schema, table):
        if not ident.replace("_", "").isalnum():
            raise ValueError(f"unsafe SQL identifier {ident!r}")
    fn = ".".join((schema, f"guard_{table}_append_only"))  # DDL text, not a PostgREST table name
    return f"""-- transition-log-ok: {table} run ledger of a scheduled job (counts per run/org), not the history of one state row; no state column to compare-and-set, so transition_log_migration does not fit
CREATE TABLE IF NOT EXISTS {schema}.{table} (
    id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    run_id                UUID NOT NULL,
    scope                 TEXT NOT NULL CHECK (scope IN ('org', 'run')),
    kind                  TEXT NOT NULL CHECK (kind IN ('{KIND_DRY_RUN}', '{KIND_DELETED}')),
    mode                  TEXT NOT NULL CHECK (mode IN ('dry_run', 'delete')),
    org_id                UUID,
    retention_days        INTEGER NOT NULL CHECK (retention_days >= 1),
    cutoff                TIMESTAMPTZ NOT NULL,
    idle_count            INTEGER NOT NULL CHECK (idle_count >= 0),
    deal_linked_excluded  INTEGER NOT NULL CHECK (deal_linked_excluded >= 0),
    eligible_count        INTEGER NOT NULL CHECK (eligible_count >= 0),
    erased_count          INTEGER NOT NULL CHECK (erased_count >= 0),
    failed_count          INTEGER NOT NULL CHECK (failed_count >= 0),
    chat_refs             TEXT[] NOT NULL DEFAULT '{{}}',
    refs_truncated        BOOLEAN NOT NULL DEFAULT false,
    occurred_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK ((scope = 'run') = (org_id IS NULL)),
    CHECK (mode <> 'dry_run' OR erased_count = 0)
);
CREATE INDEX IF NOT EXISTS {table}_run_idx ON {schema}.{table} (run_id, scope);
CREATE INDEX IF NOT EXISTS {table}_time_idx ON {schema}.{table} (occurred_at DESC);
ALTER TABLE {schema}.{table} ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS service_role_select ON {schema}.{table};
CREATE POLICY service_role_select ON {schema}.{table} FOR SELECT TO service_role USING (true);
DROP POLICY IF EXISTS service_role_insert ON {schema}.{table};
CREATE POLICY service_role_insert ON {schema}.{table} FOR INSERT TO service_role WITH CHECK (true);
REVOKE ALL ON {schema}.{table} FROM PUBLIC, anon, authenticated;
REVOKE UPDATE, DELETE, TRUNCATE ON {schema}.{table} FROM service_role;
GRANT SELECT, INSERT ON {schema}.{table} TO service_role;
COMMENT ON TABLE {schema}.{table} IS 'tier:service';

CREATE OR REPLACE FUNCTION {fn}()
RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = {schema}, public
AS $$
BEGIN
    RAISE EXCEPTION 'append_only' USING ERRCODE = 'P0001';
END;
$$;
REVOKE ALL ON FUNCTION {fn}() FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION {fn}() TO service_role;
DROP TRIGGER IF EXISTS guard_{table}_append_only ON {schema}.{table};
CREATE TRIGGER guard_{table}_append_only
    BEFORE UPDATE OR DELETE ON {schema}.{table}
    FOR EACH ROW EXECUTE FUNCTION {fn}();

-- The owner's read: one row per run, newest first (what a run found / erased, in counts).
CREATE OR REPLACE VIEW {schema}.{table}_runs WITH (security_invoker = true) AS
SELECT run_id, occurred_at, mode, retention_days, cutoff, idle_count, deal_linked_excluded,
       eligible_count, erased_count, failed_count
  FROM {schema}.{table}
 WHERE scope = 'run'
 ORDER BY occurred_at DESC;
REVOKE ALL ON {schema}.{table}_runs FROM PUBLIC, anon, authenticated;
GRANT SELECT ON {schema}.{table}_runs TO service_role;
COMMENT ON VIEW {schema}.{table}_runs IS 'tier:service';"""
