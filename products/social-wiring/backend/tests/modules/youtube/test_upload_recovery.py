"""Restart recovery: a non-terminal upload whose process stopped beating is failed honestly + leaves the queue.

Fake Redis with TTL keys (the queue tests' own), a recording Supabase stub with compare-and-set semantics on
`.eq()`, the seed FakeTransitionLog for the stage event. No guard of ours is patched.
"""
from __future__ import annotations

from uuid import uuid4

from noctusai_lib.domain.transition_log import make_transition_log

from app.modules.youtube.services import upload_progress as prog
from app.modules.youtube.services.upload_queue import LEASE_TTL_SECONDS, UploadQueue, beat_instance
from app.modules.youtube.services.upload_recovery import MSG_INTERROMPIDO, job_in_flight_alive, sweep_dead_jobs
from tests.modules.youtube.test_upload_queue import Clock, FakeRedis

ORG = str(uuid4())


class _Q:
    """A PostgREST-ish query over a list of dict rows: select / in_ / eq / is_ / update / execute."""

    def __init__(self, rows: list[dict]):
        self.rows, self._filters, self._update = rows, [], None

    def schema(self, _):
        return self

    def table(self, _):
        return _Q(self.rows)

    def select(self, *_a, **_k):
        return self

    def in_(self, col, vals):
        self._filters.append(lambda r: r.get(col) in vals)
        return self

    def eq(self, col, val):
        self._filters.append(lambda r: r.get(col) == val)
        return self

    def is_(self, col, _null):
        self._filters.append(lambda r: r.get(col) is None)
        return self

    def update(self, payload):
        self._update = payload
        return self

    def execute(self):
        hit = [r for r in self.rows if all(f(r) for f in self._filters)]
        if self._update is not None:
            for r in hit:
                r.update(self._update)

        class R:
            data = [dict(r) for r in hit]
        return R()


def _world():
    clock = Clock()
    redis = FakeRedis(clock)
    log = make_transition_log("fake", cfg=prog.transition_log_config())
    return clock, redis, log


def _row(log, status, stage, instance):
    jid = str(uuid4())
    log.put_state_row(ORG, {"id": jid, "stage": stage})
    return {"id": jid, "org_id": ORG, "status": status, "stage": stage, "worker_instance": instance}


def test_dead_process_rows_are_failed_and_leave_the_queue():
    clock, redis, log = _world()
    beat_instance(redis, "dead-proc")
    clock.advance(LEASE_TTL_SECONDS + 1)          # the restart: that process stopped beating
    beat_instance(redis, "live-proc")
    dead = _row(log, "processing", prog.ENVIANDO, "dead-proc")
    legacy = _row(log, "queued", prog.NA_FILA, None)          # pre-383 row: no owner -> dead
    alive = _row(log, "uploading", prog.ENVIANDO, "live-proc")
    done = _row(log, "published", prog.PUBLICADO, "dead-proc")
    rows = [dead, legacy, alive, done]
    UploadQueue(redis, clock=clock).enqueue(dead["id"])

    failed = sweep_dead_jobs(_Q(rows), redis, log)

    assert sorted(failed) == sorted([dead["id"], legacy["id"]])
    assert dead["status"] == "failed" and dead["error_message"] == MSG_INTERROMPIDO
    assert alive["status"] == "uploading" and done["status"] == "published"
    assert log.state_row(ORG, dead["id"])["stage"] == prog.FALHOU
    assert UploadQueue(redis, clock=clock).position(dead["id"]) == 0


def test_a_row_taken_by_a_live_process_meanwhile_is_left_alone():
    clock, redis, log = _world()
    row = _row(log, "processing", prog.ENVIANDO, "dead-proc")
    stored = dict(row, worker_instance="new-proc")  # the live process took it between the read and the write
    from app.modules.youtube.services.upload_recovery import fail_dead_job

    assert fail_dead_job(_Q([stored]), redis, log, row, now_iso=lambda: "t") is False
    assert stored["status"] == "processing"


def test_without_redis_liveness_is_unmeasurable_and_nothing_is_failed():
    _clock, _redis, log = _world()
    row = _row(log, "processing", prog.ENVIANDO, "x")
    assert sweep_dead_jobs(_Q([row]), None, log) == []
    assert job_in_flight_alive(None, row) is True
