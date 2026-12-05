"""read_cursor conformance: the SAME scenarios run on the Fake store and on the rendered SQL (PGlite = real Postgres)."""
from __future__ import annotations

import uuid

import pytest

from noctusai_lib.domain.event_store import EventStoreConfig, FakeEventStore, NewEvent, event_store_migration, make_event_store
from noctusai_lib.domain.read_cursor import (
    MAX_BULK_STREAMS,
    ReadCursorConfig,
    make_read_cursor_store,
    read_cursor_migration,
    unread_events,
)
from noctusai_lib.testing.pglite import PgliteClient, PgliteError, pglite_available

ORG = str(uuid.UUID(int=0xB1))
ST = "processo_venda"
ME, OTHER = str(uuid.UUID(int=1)), str(uuid.UUID(int=2))
S = "rc_pg"


class _Harness:
    def __init__(self, kind: str) -> None:
        self.kind = kind
        if kind == "fake":
            self.es = FakeEventStore()
            self.cursor = make_read_cursor_store("fake", event_store=self.es)
            self.db = None
        else:
            self.db = PgliteClient(S)
            self.db.exec(f"CREATE SCHEMA {S}")
            self.db.exec(event_store_migration(EventStoreConfig(S)))
            self.sql = read_cursor_migration(ReadCursorConfig(S))
            self.db.exec(self.sql)
            self.db.exec(self.sql)  # idempotent
            self.es = make_event_store("supabase", client=self.db)
            self.cursor = make_read_cursor_store("supabase", client=self.db)

    def stream(self, *events: tuple[str, str | None]) -> str:
        """events = (event_type, actor_id)"""
        sid = str(uuid.uuid4())
        batch = [NewEvent(t, {}, metadata={"actor_id": a} if a else {}) for t, a in events]
        assert self.es.append(ORG, ST, sid, batch, expected_version=0).status == "ok"
        return sid

    def add(self, sid: str, et: str, actor: str | None) -> None:
        assert self.es.append(ORG, ST, sid, [NewEvent(et, {}, metadata={"actor_id": actor} if actor else {})]).status == "ok"


@pytest.fixture(params=["fake", "real"])
def h(request):
    if request.param == "real" and not pglite_available():
        pytest.skip("PGlite unavailable (needs `node` and mcp/noctusai/node/node_modules) -- did not run")
    harness = _Harness(request.param)
    yield harness
    if harness.db is not None:
        harness.db.close()


def test_everything_is_unread_until_the_cursor_advances(h):
    sid = h.stream(("proposta_registrada", OTHER), ("proposta_avaliada", OTHER), ("comentario_adicionado", OTHER))
    u = h.cursor.unread(ORG, ME, ST, sid)
    assert (u.status, u.unread, u.ultima_versao_vista, u.ultima_versao) == ("ok", 3, 0, 3)
    out = h.cursor.advance(ORG, ME, ST, sid, 2)
    assert (out.ultima_versao_vista, out.advanced) == (2, True)
    assert h.cursor.unread(ORG, ME, ST, sid).unread == 1


def test_my_own_events_never_count_as_unread(h):
    sid = h.stream(("proposta_registrada", ME), ("comentario_adicionado", OTHER), ("comentario_adicionado", None))
    assert h.cursor.unread(ORG, ME, ST, sid).unread == 2  # the actor-less event is not "mine"


def test_audience_filter_counts_only_types_the_user_can_see(h):
    sid = h.stream(("proposta_registrada", OTHER), ("minuta_enviada_para_aprovacao", OTHER), ("credito_aprovado", OTHER))
    assert h.cursor.unread(ORG, ME, ST, sid, event_types=["proposta_registrada", "credito_aprovado"]).unread == 2
    assert h.cursor.unread(ORG, ME, ST, sid, event_types=[]).unread == 0


def test_cursor_is_monotonic_clamped_and_idempotent(h):
    sid = h.stream(("a_feita", OTHER), ("b_feita", OTHER))
    assert h.cursor.advance(ORG, ME, ST, sid, 99).ultima_versao_vista == 2     # clamped to the stream's version
    again = h.cursor.advance(ORG, ME, ST, sid, 1)                              # never goes back
    assert (again.ultima_versao_vista, again.advanced) == (2, False)
    assert h.cursor.advance(ORG, ME, ST, sid, 2).advanced is False
    assert h.cursor.unread(ORG, ME, ST, sid).unread == 0


def test_cursors_are_per_user(h):
    sid = h.stream(("a_feita", None), ("b_feita", None))
    h.cursor.advance(ORG, ME, ST, sid, 2)
    assert h.cursor.unread(ORG, ME, ST, sid).unread == 0
    assert h.cursor.unread(ORG, OTHER, ST, sid).unread == 2


def test_new_event_after_the_cursor_is_unread_again(h):
    sid = h.stream(("a_feita", OTHER))
    h.cursor.advance(ORG, ME, ST, sid, 1)
    h.add(sid, "b_feita", OTHER)
    assert h.cursor.unread(ORG, ME, ST, sid).unread == 1


def test_unknown_stream_and_bad_arguments_are_refused(h):
    ghost = str(uuid.uuid4())
    assert h.cursor.advance(ORG, ME, ST, ghost, 1).code == "unknown_stream"
    assert h.cursor.unread(ORG, ME, ST, ghost).code == "unknown_stream"
    sid = h.stream(("a_feita", OTHER))
    assert h.cursor.advance(ORG, ME, ST, sid, -1).code == "invalid_arguments"
    other_org = str(uuid.UUID(int=0xB2))
    assert h.cursor.advance(other_org, ME, ST, sid, 1).code == "unknown_stream"  # another org's stream is invisible


def test_bulk_counts_for_a_list_page(h):
    a = h.stream(("a_feita", OTHER), ("b_feita", OTHER))
    b = h.stream(("a_feita", OTHER))
    h.cursor.advance(ORG, ME, ST, a, 1)
    ghost = str(uuid.uuid4())
    assert h.cursor.unread_counts(ORG, ME, ST, [a, b, ghost]) == {a: 1, b: 1}
    with pytest.raises(ValueError):
        h.cursor.unread_counts(ORG, ME, ST, [str(uuid.uuid4()) for _ in range(MAX_BULK_STREAMS + 1)])


def test_every_advance_is_logged_and_nothing_else(h):
    sid = h.stream(("a_feita", OTHER), ("b_feita", OTHER))
    h.cursor.advance(ORG, ME, ST, sid, 1)
    h.cursor.advance(ORG, ME, ST, sid, 1)   # no move -> no row
    h.cursor.advance(ORG, ME, ST, sid, 2)
    if h.kind == "fake":
        rows = [(r["de_versao"], r["para_versao"]) for r in h.cursor.advances]
    else:
        rows = [(r["de_versao"], r["para_versao"]) for r in h.db.query(
            f"SELECT de_versao, para_versao FROM {S}.read_cursor_avancos WHERE stream_id = $1 ORDER BY id", [sid])]
    assert rows == [(0, 1), (1, 2)]


def test_unread_events_pure_rule():
    es = FakeEventStore()
    sid = str(uuid.uuid4())
    es.append(ORG, ST, sid, [NewEvent("a_feita", {}, metadata={"actor_id": ME}), NewEvent("b_feita", {})], expected_version=0)
    evs = es.load(ORG, ST, sid).events
    assert [e.event_type for e in unread_events(evs, 0, ME)] == ["b_feita"]
    assert unread_events(evs, 2, OTHER) == []


# ---------------------------------------------------------------- SQL posture (real Postgres only)

@pytest.fixture(scope="module")
def pg():
    if not pglite_available():
        pytest.skip("PGlite unavailable -- did not run")
    h = _Harness("real")
    yield h
    h.db.close()


@pytest.mark.parametrize("stmt", [
    "UPDATE {s}.read_cursor_avancos SET para_versao = 9",
    "DELETE FROM {s}.read_cursor_avancos",
    "TRUNCATE {s}.read_cursor_avancos",
])
def test_the_advances_log_is_append_only(pg, stmt):
    sid = pg.stream(("a_feita", OTHER))
    pg.cursor.advance(ORG, ME, ST, sid, 1)
    with pytest.raises(PgliteError):
        pg.db.exec(stmt.format(s=S))
    assert pg.db.query(f"SELECT count(*)::int AS n FROM {S}.read_cursor_avancos WHERE stream_id = $1", [sid])[0]["n"] == 1


def test_posture_no_caller_privileges_and_rpcs_service_role_only(pg):
    for role in ("anon", "authenticated"):
        for t in ("read_cursors", "read_cursor_avancos"):
            assert pg.db.query("SELECT has_table_privilege($1, $2, 'SELECT') AS p", [role, f"{S}.{t}"])[0]["p"] is False
        assert pg.db.query(
            f"SELECT has_function_privilege($1, '{S}.read_cursor_advance(uuid, uuid, text, uuid, integer)', 'EXECUTE') AS p",
            [role])[0]["p"] is False
    assert pg.db.query(
        f"SELECT has_function_privilege('service_role', '{S}.read_cursor_advance(uuid, uuid, text, uuid, integer)', 'EXECUTE') AS p"
    )[0]["p"] is True
