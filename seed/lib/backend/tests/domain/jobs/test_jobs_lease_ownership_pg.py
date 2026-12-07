"""Lease ownership of the job queue on a REAL Postgres (the SQL functions are the contract).

Suspected defect: `complete_job` / `fail_job` identified the job by id only, so a worker whose
lease had expired and whose job another worker had reclaimed could complete the other worker's
running job, requeue it (a third worker then ran it concurrently), or reopen a completed one.

Two schemas on one throwaway server:
* `jlbase`  -- the baseline template only (what products have applied today);
* `jlfixed` -- baseline + `jobs_lease_ownership.sql.template` (the delta, applied twice).

Server: `noctusai_lib.testing.pgserver.disposable_postgres` (NOCTUS_TEST_PG_DSN, or initdb from
local / CI binaries); skips visibly when none exists, FAILS under NOC_REQUIRE_REAL_PG=1.
"""
from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Any

import pytest

import noctusai_lib.domain.jobs as jobs_pkg
from noctusai_lib.domain.jobs import JobStatus, LeaseLostError, RealSupabaseJobRepository, Worker
from noctusai_lib.testing.pglite import real_pg_required
from noctusai_lib.testing.pgserver import SUPABASE_ROLE_STUBS, disposable_postgres

psycopg2 = __import__("psycopg2") if real_pg_required() else pytest.importorskip("psycopg2")
import psycopg2.errors  # noqa: E402
import psycopg2.extras  # noqa: E402

MIGRATIONS = Path(jobs_pkg.__file__).parent / "migrations"
BASE, FIXED = "jlbase", "jlfixed"
J = "00000000-0000-0000-0000-0000000000{:02d}"


def _sql(template: str, schema: str) -> str:
    return (MIGRATIONS / template).read_text(encoding="utf-8").replace("{{SCHEMA_NAME}}", schema)


class _PostgrestMissingFunction(Exception):
    """What PostgREST answers for a function it does not have (code PGRST202)."""

    code = "PGRST202"


class _Result:
    def __init__(self, data: list[dict[str, Any]]) -> None:
        self.data = data


class _Call:
    def __init__(self, fn) -> None:
        self._fn = fn

    def execute(self) -> _Result:
        return self._fn()


class _Table:
    """Just enough of the Supabase table builder for the repository's legacy reschedule path."""

    def __init__(self, client: "PgClient") -> None:
        self._c, self._op, self._payload, self._eq, self._limit = client, "select", {}, {}, None

    def update(self, payload):
        self._op, self._payload = "update", payload
        return self

    def select(self, _cols="*"):
        self._op = "select"
        return self

    def eq(self, col, val):
        self._eq[col] = val
        return self

    def limit(self, n):
        self._limit = n
        return self

    def execute(self) -> _Result:
        where = " AND ".join(f"{k} = %s" for k in self._eq) or "true"
        if self._op == "update":
            sets = ", ".join(f"{k} = %s" for k in self._payload)
            # postgrest-qualified-ok: raw SQL over psycopg2, not a PostgREST client
            return self._c.run(f"UPDATE {self._c.schema_name}.jobs SET {sets} WHERE {where} RETURNING *",
                               [*self._payload.values(), *self._eq.values()])
        # postgrest-qualified-ok: raw SQL over psycopg2, not a PostgREST client
        return self._c.run(f"SELECT * FROM {self._c.schema_name}.jobs WHERE {where}", list(self._eq.values()))


class PgClient:
    """A Supabase-client look-alike over psycopg2: `rpc(name, params).execute()` calls the SQL function
    with named arguments, exactly as PostgREST does. A missing function surfaces as PGRST202."""

    def __init__(self, dsn: str, schema: str) -> None:
        self.schema_name = schema
        self.conn = psycopg2.connect(dsn)
        self.conn.autocommit = True

    def run(self, sql: str, args: list[Any] | None = None) -> _Result:
        with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql, args or [])
            return _Result([dict(r) for r in cur.fetchall()] if cur.description else [])

    def rpc(self, name: str, params: dict[str, Any] | None = None) -> _Call:
        params = params or {}
        named = ", ".join(f"{k} => %s" for k in params)

        def go() -> _Result:
            try:
                return self.run(f"SELECT * FROM {self.schema_name}.{name}({named})", list(params.values()))
            except psycopg2.errors.UndefinedFunction as exc:
                raise _PostgrestMissingFunction(str(exc)) from exc

        return _Call(go)

    def schema(self, _name: str) -> "PgClient":
        return self

    def from_(self, _table: str) -> _Table:
        return _Table(self)

    def close(self) -> None:
        self.conn.close()


@pytest.fixture(scope="module")
def dsn():
    with disposable_postgres() as found:
        if found is None:
            pytest.skip("no Postgres server (set NOCTUS_TEST_PG_DSN or install initdb/pg_ctl) -- "
                        "the lease-ownership proofs did not run")
        setup = psycopg2.connect(found)
        setup.autocommit = True
        with setup.cursor() as c:
            c.execute(SUPABASE_ROLE_STUBS)
            for schema in (BASE, FIXED):
                c.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
                c.execute(f"CREATE SCHEMA {schema}")
                c.execute(_sql("jobs.sql.template", schema))
            c.execute(_sql("jobs_lease_ownership.sql.template", FIXED))
            c.execute(_sql("jobs_lease_ownership.sql.template", FIXED))  # re-runnable
        setup.close()
        yield found


@pytest.fixture
def fixed(dsn):
    client = PgClient(dsn, FIXED)
    client.run(f"TRUNCATE {FIXED}.jobs")
    yield client
    client.close()


@pytest.fixture
def base(dsn):
    client = PgClient(dsn, BASE)
    client.run(f"TRUNCATE {BASE}.jobs")
    yield client
    client.close()


def _run(coro):
    return asyncio.run(coro)


def _insert(client: PgClient, n: int, type_: str = "t") -> str:
    # postgrest-qualified-ok: raw SQL over psycopg2, not a PostgREST client
    client.run(f"INSERT INTO {client.schema_name}.jobs (id, type) VALUES (%s, %s)", [J.format(n), type_])
    return J.format(n)


def _row(client: PgClient, job_id: str) -> dict[str, Any]:
    # postgrest-qualified-ok: raw SQL over a psycopg2 connection, not a PostgREST client
    return client.run(f"SELECT * FROM {client.schema_name}.jobs WHERE id = %s", [job_id]).data[0]


async def _a_expires_b_reclaims(repo: RealSupabaseJobRepository) -> None:
    a = await repo.claim_next(worker_id="A", lease_seconds=0)
    assert a is not None and a.worker_id == "A"
    b = await repo.claim_next(worker_id="B", lease_seconds=600)
    assert b is not None and b.id == a.id and b.worker_id == "B"


class TestOwnerCheckedSql:
    def test_stale_complete_is_refused(self, fixed):
        jid = _insert(fixed, 1)
        repo = RealSupabaseJobRepository(fixed, schema_name=FIXED)

        async def go():
            await _a_expires_b_reclaims(repo)
            with pytest.raises(LeaseLostError):
                await repo.mark_completed(jid, worker_id="A")

        _run(go())
        row = _row(fixed, jid)
        assert row["status"] == "running" and row["worker_id"] == "B"

    def test_stale_fail_cannot_requeue_the_job_and_a_third_worker_cannot_double_run_it(self, fixed):
        jid = _insert(fixed, 2)
        repo = RealSupabaseJobRepository(fixed, schema_name=FIXED)

        async def go():
            await _a_expires_b_reclaims(repo)
            with pytest.raises(LeaseLostError):
                await repo.mark_failed(jid, "late", worker_id="A")
            assert await repo.claim_next(worker_id="C", lease_seconds=600) is None

        _run(go())
        row = _row(fixed, jid)
        assert row["status"] == "running" and row["worker_id"] == "B" and row["retry_count"] == 0

    def test_stale_reschedule_is_refused_holder_may_release(self, fixed):
        jid = _insert(fixed, 3)
        repo = RealSupabaseJobRepository(fixed, schema_name=FIXED)

        async def go():
            await _a_expires_b_reclaims(repo)
            with pytest.raises(LeaseLostError):
                await repo.reschedule(jid, delay_s=30, worker_id="A")
            assert _row(fixed, jid)["worker_id"] == "B"
            released = await repo.reschedule(jid, delay_s=30, worker_id="B")
            assert released.status is JobStatus.PENDING and released.retry_count == 0

        _run(go())

    def test_holder_completes_and_repeat_complete_is_idempotent(self, fixed):
        jid = _insert(fixed, 4)
        repo = RealSupabaseJobRepository(fixed, schema_name=FIXED)

        async def go():
            await _a_expires_b_reclaims(repo)
            await repo.mark_completed(jid, worker_id="B")
            await repo.mark_completed(jid, worker_id="B")
            await repo.mark_completed(jid)  # legacy repeat

        _run(go())
        assert _row(fixed, jid)["status"] == "completed"

    def test_a_completed_job_is_never_reopened(self, fixed):
        jid = _insert(fixed, 5)
        repo = RealSupabaseJobRepository(fixed, schema_name=FIXED)

        async def go():
            await _a_expires_b_reclaims(repo)
            await repo.mark_completed(jid, worker_id="B")
            with pytest.raises(LeaseLostError):
                await repo.mark_failed(jid, "late", worker_id="B")
            untouched = await repo.mark_failed(jid, "late")  # legacy / admin call
            assert untouched.status is JobStatus.COMPLETED

        _run(go())
        assert _row(fixed, jid)["status"] == "completed"

    def test_calls_without_worker_id_still_work(self, fixed):
        repo = RealSupabaseJobRepository(fixed, schema_name=FIXED)
        pending = _insert(fixed, 6)
        running = _insert(fixed, 7)

        async def go():
            # admin cancel of a job nobody holds
            dead = await repo.mark_failed(pending, "cancelled by admin", dead_letter=True)
            assert dead.status is JobStatus.DEAD_LETTER
            # complete a running job without knowing who holds it
            claimed = await repo.claim_next(worker_id="A", job_types=["t"])
            assert claimed is not None and claimed.id == running
            await repo.mark_completed(running)

        _run(go())
        assert _row(fixed, running)["status"] == "completed"

    def test_same_worker_id_reclaiming_its_own_expired_job_is_the_holder(self, fixed):
        jid = _insert(fixed, 8)
        repo = RealSupabaseJobRepository(fixed, schema_name=FIXED)

        async def go():
            await repo.claim_next(worker_id="A", lease_seconds=0)
            again = await repo.claim_next(worker_id="A", lease_seconds=600)
            assert again is not None and again.id == jid
            await repo.mark_completed(jid, worker_id="A")

        _run(go())
        assert _row(fixed, jid)["status"] == "completed"

    def test_old_application_payloads_resolve_to_exactly_one_function(self, fixed):
        """Old code calls complete_job / fail_job by named arguments WITHOUT p_worker_id."""
        jid = _insert(fixed, 9)
        fixed.run(f"SELECT * FROM {FIXED}.claim_next_job(p_worker_id => 'A', p_job_types => NULL, p_lease_seconds => 600)")
        got = fixed.run(
            f"SELECT status FROM {FIXED}.fail_job(p_job_id => %s, p_error => 'x', p_max_retries => 3, "
            "p_backoff_seconds => 1, p_backoff_multiplier => 2, p_max_backoff_seconds => 60, p_dead_letter => false)",
            [jid],
        ).data
        assert got == [{"status": "pending"}]
        done = fixed.run(f"SELECT status FROM {FIXED}.complete_job(p_job_id => %s)", [jid]).data
        assert done == [{"status": "completed"}]

    def test_legacy_signatures_are_gone_and_grants_are_backend_only(self, fixed):
        names = fixed.run(
            "SELECT p.proname, pg_get_function_identity_arguments(p.oid) AS args FROM pg_proc p "
            "JOIN pg_namespace n ON n.oid = p.pronamespace WHERE n.nspname = %s "
            "AND p.proname IN ('complete_job', 'fail_job', 'reschedule_job')",
            [FIXED],
        ).data
        assert sorted(r["proname"] for r in names) == ["complete_job", "fail_job", "reschedule_job"]
        anon = fixed.run(
            "SELECT has_function_privilege('anon', p.oid, 'EXECUTE') AS anon, "
            "has_function_privilege('service_role', p.oid, 'EXECUTE') AS svc "
            "FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace "
            "WHERE n.nspname = %s AND p.proname IN ('complete_job', 'fail_job', 'reschedule_job')",
            [FIXED],
        ).data
        assert all(not r["anon"] and r["svc"] for r in anon)


class TestDeployWindow:
    def test_new_code_against_the_baseline_sql_falls_back_loudly(self, base, caplog):
        """Application deployed before the migration: the queue must keep moving."""
        jid = _insert(base, 20)
        repo = RealSupabaseJobRepository(base, schema_name=BASE)

        async def go():
            claimed = await repo.claim_next(worker_id="A", lease_seconds=600)
            assert claimed is not None
            with caplog.at_level(logging.ERROR):
                await repo.mark_completed(jid, worker_id="A")  # p_worker_id unknown to the baseline function

        _run(go())
        assert _row(base, jid)["status"] == "completed"
        assert "jobs.lease_ownership_rpc_missing" in caplog.text

    def test_reschedule_falls_back_on_the_baseline_sql(self, base):
        jid = _insert(base, 21)
        repo = RealSupabaseJobRepository(base, schema_name=BASE)

        async def go():
            await repo.claim_next(worker_id="A", lease_seconds=600)
            released = await repo.reschedule(jid, delay_s=30, worker_id="A")
            assert released.status is JobStatus.PENDING

        _run(go())


class TestWorkerOnRealPostgres:
    def test_a_worker_that_loses_its_lease_stops_and_writes_nothing(self, fixed):
        jid = _insert(fixed, 30)
        repo = RealSupabaseJobRepository(fixed, schema_name=FIXED)
        state = {"cancelled": False}

        async def handler(job) -> None:
            try:
                await asyncio.sleep(10)
            except asyncio.CancelledError:
                state["cancelled"] = True
                raise

        worker = Worker(repo, worker_id="A", handlers={"t": handler},
                        lease_seconds=0.05, heartbeat_interval_seconds=0.3)

        async def go():
            task = asyncio.create_task(worker.run_once())
            await asyncio.sleep(0.15)  # A's lease has run out; its first heartbeat is still ahead
            b = await repo.claim_next(worker_id="B", lease_seconds=600)
            assert b is not None and b.worker_id == "B"
            await asyncio.wait_for(task, 5)

        _run(go())
        assert state["cancelled"] is True
        row = _row(fixed, jid)
        assert row["status"] == "running" and row["worker_id"] == "B" and row["retry_count"] == 0
