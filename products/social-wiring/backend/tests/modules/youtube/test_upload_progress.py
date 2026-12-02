"""Upload progress: stages are transition-log events, byte progress is throttled, the ETA is measured.

The stage log is the seed's own FakeTransitionLog (the aggregate `upload_job` of migration 383); the clock is
injected. No guard of ours is patched.
"""
from __future__ import annotations

from uuid import uuid4

from noctusai_lib.domain.transition_log import make_transition_log

from app.modules.youtube.services import upload_progress as prog

ORG = str(uuid4())


class Mono:
    def __init__(self) -> None:
        self.t = 0.0

    def __call__(self) -> float:
        return self.t


def _tracker(**kw):
    job = str(uuid4())
    log = make_transition_log("fake", cfg=prog.transition_log_config())
    log.put_state_row(ORG, {"id": job, "stage": prog.NA_FILA})
    writes: list[dict] = []
    mono = Mono()
    t = prog.ProgressTracker(job_id=job, org_id=ORG, write_row=writes.append, stage_log=log, monotonic=mono,
                             now_iso=lambda: "2026-12-02T12:00:00+00:00", **kw)
    return t, log, writes, mono, job


def test_every_stage_change_is_an_event():
    t, log, _w, _m, job = _tracker()
    for s in (prog.BAIXANDO, prog.CLASSIFICANDO, prog.ENVIANDO, prog.FINALIZANDO, prog.PUBLICADO):
        t.set_stage(s)
    assert [e["to_state"] for e in log.history(ORG, job)][-5:] == [
        prog.BAIXANDO, prog.CLASSIFICANDO, prog.ENVIANDO, prog.FINALIZANDO, prog.PUBLICADO]
    assert log.state_row(ORG, job)["stage"] == prog.PUBLICADO


def test_stage_entry_writes_the_band_floor_at_once():
    t, _l, writes, _m, _j = _tracker()
    t.set_stage(prog.ENVIANDO, bytes_total=1000, extra={"status": "uploading"})
    assert writes[-1]["progress_percent"] == prog.BANDS[prog.ENVIANDO][0]
    assert writes[-1]["status"] == "uploading" and writes[-1]["stage_bytes_total"] == 1000


def test_byte_progress_is_throttled_and_measures_throughput_and_eta():
    t, _l, writes, mono, _j = _tracker()
    t.set_stage(prog.ENVIANDO, bytes_total=10_000)
    n = len(writes)
    t.bytes_progress(0, 10_000)          # inside the throttle window of the stage write -> held
    assert len(writes) == n
    mono.t += 1.0
    t.bytes_progress(1_000, 10_000)      # still < 2.5 s since the last write -> held
    assert len(writes) == n
    mono.t += 2.0
    t.bytes_progress(3_000, 10_000)
    assert len(writes) == n + 1
    last = writes[-1]
    assert last["stage_bytes_done"] == 3_000 and last["throughput_bps"] > 0
    assert last["eta_seconds"] == int(7_000 / last["throughput_bps"])
    lo, hi = prog.BANDS[prog.ENVIANDO]
    assert lo < last["progress_percent"] < hi


def test_flush_writes_what_the_throttle_held():
    t, _l, writes, mono, _j = _tracker()
    t.set_stage(prog.ENVIANDO, bytes_total=100)
    t.bytes_progress(100, 100)
    t.flush()
    assert writes[-1]["stage_bytes_done"] == 100


def test_queue_position_change_is_written_at_once_and_repeats_only_as_a_sign_of_life():
    t, _l, writes, mono, _j = _tracker()
    t.queue_waiting(3)
    t.queue_waiting(3)
    assert [w.get("queue_position") for w in writes] == [3]
    t.queue_waiting(2)
    assert writes[-1]["queue_position"] == 2
    mono.t += prog.ALIVE_INTERVAL_S + 1
    t.queue_waiting(2)
    assert len(writes) == 3


def test_a_failing_progress_write_never_breaks_the_upload(caplog):
    job = str(uuid4())

    def boom(_row):
        raise ConnectionError("db down")

    t = prog.ProgressTracker(job_id=job, org_id=ORG, write_row=boom, stage_log=None)
    t.set_stage(prog.ENVIANDO, bytes_total=10)
    t.bytes_progress(5, 10)
    assert "progress write failed" in caplog.text


def test_stale_from_state_is_retried_from_the_logged_state():
    job = str(uuid4())
    log = make_transition_log("fake", cfg=prog.transition_log_config())
    log.put_state_row(ORG, {"id": job, "stage": prog.ENVIANDO})
    assert prog.transition_stage(log, org_id=ORG, job_id=job, de=prog.NA_FILA, para=prog.FALHOU)
    assert log.state_row(ORG, job)["stage"] == prog.FALHOU


def test_unknown_stage_is_refused():
    t, *_ = _tracker()
    try:
        t.set_stage("voando")
    except ValueError:
        return
    raise AssertionError("an unknown stage must be refused")
