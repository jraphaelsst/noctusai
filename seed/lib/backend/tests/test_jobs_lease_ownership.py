"""Lease ownership of the job queue -- Fake repository + Worker (no database).

A worker whose lease ran out and whose job another worker reclaimed must not be able to
complete, fail or release that job, and must learn it lost it. The real-Postgres twin of
these checks is `tests/domain/jobs/test_jobs_lease_ownership_pg.py`.
"""
from __future__ import annotations

import asyncio

import pytest

from noctusai_lib.domain.jobs import (
    FakeJobRepository,
    Job,
    JobStatus,
    LeaseLostError,
    RealSupabaseJobRepository,
    Worker,
)
from noctusai_lib.testing import MockSupabaseClient


def _run(coro):
    return asyncio.run(coro)


async def _reclaimed_by_b(repo: FakeJobRepository) -> str:
    """A claims with an already-expired lease; B reclaims. Returns the job id."""
    await repo.enqueue(type="t", payload={})
    a = await repo.claim_next(worker_id="A", lease_seconds=0)
    assert a is not None
    b = await repo.claim_next(worker_id="B", lease_seconds=600)
    assert b is not None and b.id == a.id and b.worker_id == "B"
    return a.id


class TestFakeOwnerChecks:
    def test_stale_complete_is_refused_and_job_untouched(self):
        repo = FakeJobRepository()

        async def go():
            jid = await _reclaimed_by_b(repo)
            with pytest.raises(LeaseLostError):
                await repo.mark_completed(jid, worker_id="A")
            return jid

        job = repo._jobs[_run(go())]
        assert job.status is JobStatus.RUNNING and job.worker_id == "B"

    def test_stale_fail_does_not_requeue_the_other_workers_job(self):
        repo = FakeJobRepository()

        async def go():
            jid = await _reclaimed_by_b(repo)
            with pytest.raises(LeaseLostError):
                await repo.mark_failed(jid, "late", worker_id="A")
            # B's job is still B's: nobody else can claim it.
            assert await repo.claim_next(worker_id="C") is None
            return jid

        job = repo._jobs[_run(go())]
        assert job.worker_id == "B" and job.retry_count == 0

    def test_stale_reschedule_is_refused(self):
        repo = FakeJobRepository()

        async def go():
            jid = await _reclaimed_by_b(repo)
            with pytest.raises(LeaseLostError):
                await repo.reschedule(jid, delay_s=1, worker_id="A")
            return jid

        assert repo._jobs[_run(go())].status is JobStatus.RUNNING

    def test_holder_can_finish_and_repeat_is_idempotent(self):
        repo = FakeJobRepository()

        async def go():
            jid = await _reclaimed_by_b(repo)
            await repo.mark_completed(jid, worker_id="B")
            await repo.mark_completed(jid, worker_id="B")  # idempotent repeat
            return jid

        assert repo._jobs[_run(go())].status is JobStatus.COMPLETED

    def test_completed_job_is_never_reopened_by_a_failure(self):
        repo = FakeJobRepository()

        async def go():
            jid = await _reclaimed_by_b(repo)
            await repo.mark_completed(jid, worker_id="B")
            with pytest.raises(LeaseLostError):
                await repo.mark_failed(jid, "late", worker_id="B")  # no longer RUNNING
            reopened = await repo.mark_failed(jid, "late")  # legacy call: no-op
            return jid, reopened

        jid, reopened = _run(go())
        assert reopened.status is JobStatus.COMPLETED
        assert repo._jobs[jid].status is JobStatus.COMPLETED

    def test_calls_without_worker_id_keep_working(self):
        repo = FakeJobRepository()

        async def go():
            await repo.enqueue(type="t", payload={})
            j = await repo.claim_next(worker_id="A")
            await repo.mark_completed(j.id)  # admin / manual
            await repo.enqueue(type="t", payload={})
            k = await repo.claim_next(worker_id="A")
            return await repo.mark_failed(k.id, "cancelled", dead_letter=True)

        assert _run(go()).status is JobStatus.DEAD_LETTER

    def test_same_worker_reclaiming_its_own_expired_job_keeps_ownership(self):
        repo = FakeJobRepository()

        async def go():
            await repo.enqueue(type="t", payload={})
            await repo.claim_next(worker_id="A", lease_seconds=0)
            again = await repo.claim_next(worker_id="A", lease_seconds=600)
            await repo.mark_completed(again.id, worker_id="A")
            return again.id

        assert repo._jobs[_run(go())].status is JobStatus.COMPLETED


class TestWorkerLosesLease:
    def _worker(self, repo, handler):
        return Worker(
            repo, worker_id="A", handlers={"t": handler},
            lease_seconds=0.05, heartbeat_interval_seconds=0.2,
        )

    def test_handler_is_cancelled_and_nothing_is_written_when_the_heartbeat_sees_the_loss(self):
        repo = FakeJobRepository()
        state = {"cancelled": False, "finished": False}

        async def handler(job: Job) -> None:
            try:
                await asyncio.sleep(5)
                state["finished"] = True
            except asyncio.CancelledError:
                state["cancelled"] = True
                raise

        async def go():
            await repo.enqueue(type="t", payload={})
            task = asyncio.create_task(self._worker(repo, handler).run_once())
            await asyncio.sleep(0.1)  # A's 0.05s lease is gone; its first heartbeat is at 0.2s
            b = await repo.claim_next(worker_id="B", lease_seconds=600)
            assert b is not None and b.worker_id == "B"
            assert await asyncio.wait_for(task, 3) is True
            return b.id

        jid = _run(go())
        assert state == {"cancelled": True, "finished": False}
        job = repo._jobs[jid]
        assert job.status is JobStatus.RUNNING and job.worker_id == "B" and job.retry_count == 0

    def test_a_handler_that_finishes_before_the_next_heartbeat_cannot_complete_the_job(self):
        repo = FakeJobRepository()

        async def handler(job: Job) -> None:
            await asyncio.sleep(0.12)  # outlives the lease, ends before the 0.2s heartbeat

        async def go():
            await repo.enqueue(type="t", payload={})
            task = asyncio.create_task(self._worker(repo, handler).run_once())
            await asyncio.sleep(0.08)
            b = await repo.claim_next(worker_id="B", lease_seconds=600)
            assert b is not None
            await asyncio.wait_for(task, 3)
            return b.id

        job = repo._jobs[_run(go())]
        assert job.status is JobStatus.RUNNING and job.worker_id == "B"

    def test_a_failing_handler_cannot_requeue_the_job_it_lost(self):
        repo = FakeJobRepository()

        async def handler(job: Job) -> None:
            await asyncio.sleep(0.12)
            raise RuntimeError("boom")

        async def go():
            await repo.enqueue(type="t", payload={})
            task = asyncio.create_task(self._worker(repo, handler).run_once())
            await asyncio.sleep(0.08)
            b = await repo.claim_next(worker_id="B", lease_seconds=600)
            await asyncio.wait_for(task, 3)
            assert await repo.claim_next(worker_id="C") is None
            return b.id

        job = repo._jobs[_run(go())]
        assert job.status is JobStatus.RUNNING and job.worker_id == "B" and job.retry_count == 0

    def test_normal_completion_still_works_with_owner_checks(self):
        repo = FakeJobRepository()

        async def handler(job: Job) -> None:
            return None

        async def go():
            j = await repo.enqueue(type="t", payload={})
            w = Worker(repo, worker_id="A", handlers={"t": handler})
            assert await w.run_once() is True
            return j.id

        assert repo._jobs[_run(go())].status is JobStatus.COMPLETED


class TestRealRepositoryContract:
    def test_unscoped_complete_keeps_the_legacy_call(self):
        client = MockSupabaseClient(validate_schema=False)
        repo = RealSupabaseJobRepository(client, schema_name="public")
        _run(repo.mark_completed("j-1"))  # no worker identity: no owner check, no error


class TestProductMigrationsAreTheTemplate:
    """Products in working scope carry the delta as an instantiation of the seed template."""

    ROOT = __import__("pathlib").Path(__file__).resolve().parents[4]
    TEMPLATE = ROOT / "seed/lib/backend/noctusai_lib/domain/jobs/migrations/jobs_lease_ownership.sql.template"

    @pytest.mark.parametrize(
        "product,number,schema",
        [("assistant", "025", "assistant"), ("core", "126", "public"), ("social-wiring", "405", "social_wiring")],
    )
    def test_body_matches_the_seed_template(self, product, number, schema):
        path = self.ROOT / f"products/{product}/backend/migrations/{number}_jobs_lease_ownership.sql"
        if not path.is_file():
            pytest.skip(f"{path} not present in this checkout")
        body = self.TEMPLATE.read_text(encoding="utf-8").replace("{{SCHEMA_NAME}}", schema)
        assert body.strip() in path.read_text(encoding="utf-8")
