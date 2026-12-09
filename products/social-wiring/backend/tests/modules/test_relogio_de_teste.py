"""The test-only business clock (`app/relogio.py`): ONE seam for the processos and pre_venda services (and the pre_venda intake job).

Safe by construction: unset = no override at all (the services keep their real clock); set = the app REFUSES to start unless debug is
on (production is `not debug`); it moves business "now" only (due dates, overdue, rollover), never a token / assertion / session time.
Used by the campo de provas to push a sale step or a lead's due day over midnight in Sao Paulo without waiting for it.
"""
from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[2]
VAR = "SW_TEST_CLOCK_OFFSET_FILE"


def _agora() -> datetime:
    return datetime.now(timezone.utc)


def test_unset_means_no_override_at_all(monkeypatch):
    from app.relogio import relogio_do_ambiente
    monkeypatch.delenv(VAR, raising=False)
    assert relogio_do_ambiente() is None          # None -> the services build their own real clock, byte for byte as before


def test_the_file_holds_seconds_added_to_the_real_clock_and_is_read_on_every_call(tmp_path, monkeypatch):
    from app.relogio import relogio_do_ambiente
    f = tmp_path / "offset"
    monkeypatch.setenv(VAR, str(f))
    relogio = relogio_do_ambiente()
    assert abs((relogio() - _agora()).total_seconds()) < 5, "no file yet: the real clock"
    f.write_text("86400\n")
    assert timedelta(hours=23, minutes=59) < relogio() - _agora() < timedelta(days=1, minutes=1)
    f.write_text("172800")
    assert timedelta(days=1, hours=23) < relogio() - _agora() < timedelta(days=2, minutes=1)
    assert relogio().tzinfo is not None, "aware, like the real one"


def test_a_garbled_file_is_an_error_not_a_silent_real_clock(tmp_path, monkeypatch):
    from app.relogio import relogio_do_ambiente
    f = tmp_path / "offset"
    f.write_text("amanha")
    monkeypatch.setenv(VAR, str(f))
    with pytest.raises(ValueError):
        relogio_do_ambiente()()


def _boot(env: dict[str, str]) -> subprocess.CompletedProcess:
    base = {k: v for k, v in os.environ.items() if k not in (VAR, "DEBUG")}
    return subprocess.run([sys.executable, "-c", "import app.main"], cwd=BACKEND, env={**base, "NOCTUS_SETTINGS_NO_ENV_FILE": "1", **env},
                          capture_output=True, text=True, timeout=240)


def test_production_refuses_to_start_with_the_override_set(tmp_path):
    r = _boot({VAR: str(tmp_path / "offset")})              # debug unset = production
    assert r.returncode != 0, "the app booted in production with a test clock set"
    assert "SW_TEST_CLOCK_OFFSET_FILE" in r.stderr


def test_the_same_boot_without_the_override_is_fine(tmp_path):
    r = _boot({})
    assert r.returncode == 0, r.stderr[-1500:]
