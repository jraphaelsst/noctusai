"""record_access: the pure core + service on the Fake store, and the rendered SQL on a REAL Postgres (PGlite) with a
parity check against the Python twin (same events in -> same rows out)."""
from __future__ import annotations

import uuid

import pytest

from noctusai_lib.domain.event_store import EventStoreConfig, FakeEventStore, NewEvent, event_store_migration
from noctusai_lib.domain.record_access import (
    HANDLER_NAME,
    RecordAccess,
    RecordAccessConfig,
    decide_grant,
    fold_participants,
    record_access_migration,
    record_access_projection_sql,
    register_projection,
)
from noctusai_lib.testing.pglite import PgliteClient, PgliteError, pglite_available

ORG = str(uuid.UUID(int=0xA1))
ST = "processo_venda"
U1, U2 = str(uuid.UUID(int=1)), str(uuid.UUID(int=2))
ADMIN = str(uuid.UUID(int=99))
CFG = RecordAccessConfig(schema="sw", stream_types=(ST,))


def _ra() -> tuple[RecordAccess, FakeEventStore]:
    store = FakeEventStore()
    assert register_projection(store, CFG) is None
    return RecordAccess(store, CFG), store


def test_grant_then_revoke_updates_the_sync_projection_in_the_same_append():
    ra, store = _ra()
    sid = str(uuid.uuid4())
    out = ra.grant(ORG, ST, sid, U1, "corretor", actor_id=ADMIN)
    assert out.outcome.status == "ok"
    row = store.read_model(CFG.table)[(ST, sid, U1)]
    assert row["papel"] == "corretor" and row["revogado_em"] is None and row["concedido_por"] == ADMIN
    assert ra.can_access(ORG, ST, sid, U1) and not ra.can_access(ORG, ST, sid, U2)
    ra.revoke(ORG, ST, sid, U1, actor_id=ADMIN)
    assert store.read_model(CFG.table)[(ST, sid, U1)]["revogado_em"] is not None
    assert not ra.can_access(ORG, ST, sid, U1)  # revocation is immediate, not eventually consistent


def test_grant_is_idempotent_and_a_papel_change_regrants():
    ra, _ = _ra()
    sid = str(uuid.uuid4())
    assert ra.grant(ORG, ST, sid, U1, "corretor").outcome is not None
    assert ra.grant(ORG, ST, sid, U1, "corretor").outcome is None  # nothing appended
    assert ra.grant(ORG, ST, sid, U1, "gestor").outcome.status == "ok"
    assert [p.papel for p in ra.participants(ORG, ST, sid)] == ["gestor"]
    assert ra.revoke(ORG, ST, sid, U2).outcome is None  # revoking a stranger is a no-op


def test_a_retried_command_replays_instead_of_duplicating():
    ra, store = _ra()
    sid = str(uuid.uuid4())
    first = ra.grant(ORG, ST, sid, U1, "corretor", command_id="cmd-1")
    # simulate the retry racing the first: drop state knowledge by appending the same command-derived event again
    ev = first.events[0]
    again = store.append(ORG, ST, sid, [ev], expected_version=-1)
    assert again.status == "replayed"


def test_revoked_user_can_be_granted_again():
    ra, store = _ra()
    sid = str(uuid.uuid4())
    ra.grant(ORG, ST, sid, U1, "corretor")
    ra.revoke(ORG, ST, sid, U1)
    ra.grant(ORG, ST, sid, U1, "corretor")
    assert store.read_model(CFG.table)[(ST, sid, U1)]["revogado_em"] is None
    assert ra.can_access(ORG, ST, sid, U1)


@pytest.mark.parametrize("bad", ["Corretor", "x y", "", "1a", "a" * 60])
def test_papel_is_a_machine_name_never_free_text(bad):
    with pytest.raises(ValueError):
        decide_grant({}, U1, bad)


def test_a_malformed_event_is_refused_by_the_projection_not_half_applied():
    ra, store = _ra()
    sid = str(uuid.uuid4())
    out = store.append(ORG, ST, sid, [NewEvent("acesso_concedido", {"user_id": U1, "papel": "Free Text!"})], expected_version=0)
    assert out.status == "refused" and out.code == "projection_failed"
    assert store.load(ORG, ST, sid).version == 0


def test_stream_outside_the_config_is_refused_by_the_service():
    ra, _ = _ra()
    with pytest.raises(ValueError):
        ra.grant(ORG, "other_stream", str(uuid.uuid4()), U1, "corretor")


def test_no_free_text_in_access_events():
    ra, store = _ra()
    sid = str(uuid.uuid4())
    ra.grant(ORG, ST, sid, U1, "corretor", actor_id=ADMIN)
    for e in store.load(ORG, ST, sid).events:
        assert set(e.data) <= {"user_id", "papel"}
        assert set(e.metadata) <= {"actor_id", "actor_kind"}


def test_fold_ignores_other_event_types():
    store = FakeEventStore()
    sid = str(uuid.uuid4())
    store.append(ORG, ST, sid, [NewEvent("proposta_registrada", {})], expected_version=0)
    assert fold_participants(store.load(ORG, ST, sid).events) == {}


# ---------------------------------------------------------------- real Postgres (PGlite)

S = "ra_pg"


@pytest.fixture(scope="module")
def db():
    if not pglite_available():
        pytest.skip("PGlite unavailable (needs `node` and mcp/noctusai/node/node_modules) -- did not run")
    client = PgliteClient(S)
    client.exec(f"CREATE SCHEMA {S}")
    client.exec(event_store_migration(EventStoreConfig(S)))
    sql = record_access_migration(S) + record_access_projection_sql(RecordAccessConfig(S, (ST,)))
    client.exec(sql)
    client.exec(sql)  # forward-only + idempotent
    yield client
    client.close()


def _append(db, sid, events, version):
    return db.rpc("es_append", {"p_org": ORG, "p_stream_type": ST, "p_stream_id": sid, "p_expected_version": version,
                                "p_events": events}).execute().data


def _rows(db, sid):
    return db.query(f"SELECT user_id::text AS user_id, papel, revogado_em IS NULL AS ativo, concedido_por::text AS por "
                    f"FROM {S}.record_access_participantes WHERE stream_id = $1 ORDER BY user_id", [sid])


def test_sql_projection_matches_the_python_twin(db):
    sid = str(uuid.uuid4())
    seq = [
        ("acesso_concedido", {"user_id": U1, "papel": "corretor"}),
        ("acesso_concedido", {"user_id": U2, "papel": "gestor"}),
        ("acesso_revogado", {"user_id": U1}),
        ("acesso_concedido", {"user_id": U1, "papel": "gestor"}),
        ("acesso_revogado", {"user_id": U2}),
        ("proposta_registrada", {}),
    ]
    store = FakeEventStore()
    register_projection(store, CFG)
    v = 0
    for et, data in seq:
        ev = NewEvent(et, data, metadata={"actor_id": ADMIN})
        assert _append(db, sid, [ev.to_payload() | {"event_id": str(uuid.uuid4())}], v)["status"] == "ok"
        assert store.append(ORG, ST, sid, [ev], expected_version=v).status == "ok"
        v += 1
    py = {k[2]: (r["papel"], r["revogado_em"] is None, r["concedido_por"]) for k, r in store.read_model(CFG.table).items()}
    sql = {r["user_id"]: (r["papel"], r["ativo"], r["por"]) for r in _rows(db, sid)}
    assert sql == py == {U1: ("gestor", True, ADMIN), U2: ("gestor", False, ADMIN)}


def test_sql_refuses_the_whole_append_on_a_malformed_grant(db):
    sid = str(uuid.uuid4())
    out = _append(db, sid, [{"event_type": "acesso_concedido", "data": {"user_id": U1, "papel": "Bad Papel"}}], 0)
    assert out["status"] == "refused" and out["code"] == "projection_failed"
    assert _rows(db, sid) == []


def test_helper_answers_only_for_the_caller_and_revocation_is_immediate(db):
    sid = str(uuid.uuid4())
    _append(db, sid, [{"event_type": "acesso_concedido", "data": {"user_id": U1, "papel": "corretor"}}], 0)

    def can(user):
        db.exec(f"SELECT set_config('request.jwt.claim.sub', '{user}', false)")
        return db.query(f"SELECT {S}.has_record_access('{ST}', '{sid}'::uuid) AS ok")[0]["ok"]

    assert can(U1) is True and can(U2) is False
    _append(db, sid, [{"event_type": "acesso_revogado", "data": {"user_id": U1}}], 1)
    assert can(U1) is False


def test_posture_rls_on_no_caller_privileges_handler_not_callable(db):
    t = f"{S}.record_access_participantes"
    assert db.query("SELECT relrowsecurity AS r FROM pg_class WHERE oid = $1::regclass", [t])[0]["r"] is True
    for role in ("anon", "authenticated"):
        assert db.query("SELECT has_table_privilege($1, $2, 'SELECT') AS p", [role, t])[0]["p"] is False
        assert db.query(f"SELECT has_function_privilege($1, '{S}.{HANDLER_NAME}(jsonb, regclass)', 'EXECUTE') AS p", [role])[0]["p"] is False
    assert db.query(f"SELECT has_function_privilege('anon', '{S}.has_record_access(text, uuid)', 'EXECUTE') AS p")[0]["p"] is False
    assert db.query(f"SELECT has_function_privilege('authenticated', '{S}.has_record_access(text, uuid)', 'EXECUTE') AS p")[0]["p"] is True


def test_the_rendered_sql_never_exposes_a_user_argument_to_the_helper():
    sql = record_access_migration(CFG.schema)
    assert "has_record_access(p_stream_type TEXT, p_stream_id UUID)" in sql
    assert "secdef-execute-ok: rls-helper" in sql


def test_pglite_error_type_is_importable():  # keeps the import honest if the harness is skipped
    assert PgliteError
