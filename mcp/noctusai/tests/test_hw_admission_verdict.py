"""hw_admission: a gated pytest run never reports success when no test ran (verdict-channel integrity, 2026-12-02).

Each class pins one failure shape seen by two engineers on 2026-12-02. Real child processes, real shell scripts on a
temporary PATH; no module-level patching of hw_admission (seams: NOCTUS_HW_VENV_BIN, NOCTUS_HW_RUNS_DIR, PATH).
"""
from __future__ import annotations

import os
import stat
import sys

import pytest

from tools.noctus.dev import hw_admission as hw


def _script(path, body: str):
    path.write_text("#!/bin/bash\n" + body)
    path.chmod(path.stat().st_mode | stat.S_IEXEC)


@pytest.fixture()
def box(tmp_path, monkeypatch):
    """A PATH holding a pytest-less `python3` (the system python of the incident) and no project venv."""
    bindir = tmp_path / "sys-bin"
    bindir.mkdir()
    _script(bindir / "python3", 'if [ "$1" = "-c" ]; then echo "No module named pytest" >&2; exit 1; fi\n'
                                'echo "/fake/python3: No module named pytest"; exit 1\n')
    monkeypatch.setenv("PATH", f"{bindir}{os.pathsep}/usr/bin{os.pathsep}/bin")
    monkeypatch.setenv("NOCTUS_HW_VENV_BIN", "")  # no project venv
    monkeypatch.setenv("NOCTUS_HW_RUNS_DIR", str(tmp_path / "runs"))
    return tmp_path


def _fake_venv(tmp_path, pytest_body: str):
    vb = tmp_path / "venv-bin"
    vb.mkdir()
    _script(vb / "python", f'if [ "$1" = "-c" ]; then exit 0; fi\n{pytest_body}\n')
    _script(vb / "python3", f'exec "{vb}/python" "$@"\n')
    return vb


class TestMissingInterpreterOrPytest:
    def test_python_without_pytest_refuses_nonzero_and_does_not_run(self, box):
        marker = box / "ran"
        rc = hw.run_streamed("pytest:x", ["bash", "-c", f"touch {marker}; python3 -m pytest nothere"])
        assert rc == hw.EX_NOPYTEST != 0
        assert not marker.exists(), "the command must not start when pytest cannot"

    def test_pipe_and_or_true_cannot_hide_a_missing_pytest(self, box):
        # before the fix: rc 0 (tail / true won) with "No module named pytest" in the output
        assert hw.run_streamed("p", ["bash", "-c", "python3 -m pytest nothere 2>&1 | tail -3"]) == hw.EX_NOPYTEST
        assert hw.run_streamed("p", ["bash", "-c", "python3 -m pytest nothere || true"]) == hw.EX_NOPYTEST

    def test_bare_pytest_not_on_path_refuses(self, box):
        assert hw.run_streamed("p", ["pytest", "x"]) == hw.EX_NOPYTEST

    def test_project_venv_leads_path(self, box, monkeypatch):
        vb = _fake_venv(box, 'echo "3 passed in 0.01s"')
        monkeypatch.setenv("NOCTUS_HW_VENV_BIN", str(vb))
        assert hw.child_env()["PATH"].startswith(str(vb))
        assert hw.run_streamed("p", ["bash", "-c", "python3 -m pytest x"]) == 0


class TestZeroTestsIsNotAPass:
    @pytest.fixture()
    def venv(self, box, monkeypatch):
        def make(out: str, rc: int = 0):
            vb = _fake_venv(box, f'echo "{out}"; exit {rc}')
            monkeypatch.setenv("NOCTUS_HW_VENV_BIN", str(vb))
        return make

    def test_exit0_without_a_passed_line_is_no_verdict(self, venv):
        venv("collected 0 items\\n\\nno tests ran in 0.01s")
        assert hw.run_streamed("p", ["bash", "-c", "python3 -m pytest x"]) == hw.EX_NOVERDICT

    def test_all_skipped_is_no_verdict(self, venv):
        venv("5 skipped in 0.1s")
        assert hw.run_streamed("p", ["bash", "-c", "python3 -m pytest x"]) == hw.EX_NOVERDICT

    def test_real_pass_stays_zero(self, venv):
        venv("12 passed in 0.5s")
        assert hw.run_streamed("p", ["bash", "-c", "python3 -m pytest x"]) == 0

    def test_failure_is_never_softened(self, venv):
        venv("1 failed, 2 passed in 0.5s", rc=1)
        assert hw.run_streamed("p", ["bash", "-c", "python3 -m pytest x"]) == 1

    def test_non_pytest_command_is_untouched(self, box):
        assert hw.run_streamed("p", ["bash", "-c", "echo hi"]) == 0


class TestPipeDoesNotMaskTheTestStatus:
    def test_pipefail_injected_for_bash_c_only(self):
        assert hw.with_pipefail(["bash", "-c", "x"]) == ["bash", "-o", "pipefail", "-c", "x"]
        assert hw.with_pipefail(["pytest", "x"]) == ["pytest", "x"]

    def test_failing_stage_before_tail_surfaces(self, box, monkeypatch):
        vb = _fake_venv(box, 'echo "1 failed, 2 passed in 0.5s"; exit 1')
        monkeypatch.setenv("NOCTUS_HW_VENV_BIN", str(vb))
        assert hw.run_streamed("p", ["bash", "-c", "python3 -m pytest x 2>&1 | tail -2"]) == 1


class TestWaitingIsNotAPass:
    def test_exit_75_says_nothing_ran(self, tmp_path, monkeypatch, capsys):
        monkeypatch.setenv("NOCTUS_HW_BUDGET_PATH", str(tmp_path / "absent.json"))  # budget error: never admitted
        monkeypatch.setenv("NOCTUS_HW_SLOT_DIR", str(tmp_path / "slots"))
        monkeypatch.setenv("NOCTUS_HW_LOG", str(tmp_path / "log.ndjson"))
        monkeypatch.setenv("NOCTUS_HW_QUEUE_DIR", str(tmp_path / "queue"))
        monkeypatch.delenv("NOCTUS_HW_SLOT_HELD", raising=False)
        marker = tmp_path / "wrote-test-file"
        rc = hw.run_command("p", ["bash", "-c", f"cat > {marker} <<'EOF'\nx\nEOF\n{sys.executable} -m pytest {marker}"],
                            wait_s=0, backend="local")
        err = capsys.readouterr().err
        assert rc == 75 and not marker.exists()
        assert "HW-RUN NOT RUN (exit 75)" in err and "not a pass" in err


class TestPreflightReadsTheCommandLikeTheGuard:
    """2026-12-04, two false refusals (rc 78, the command never ran): a venv path relative to a leading `cd`, and a
    python heredoc whose body held an apostrophe (`No closing quotation`). The preflight now scans with the guard's
    own heredoc-aware scanner and resolves a relative interpreter against the `cd` before it."""

    def test_a_relative_interpreter_after_cd_is_found(self, box, monkeypatch):
        sub = box / "proj"
        (sub / ".venv").mkdir(parents=True)
        vb = _fake_venv(box, 'echo "1 passed in 0.01s"')
        (sub / ".venv" / "bin").symlink_to(vb)
        monkeypatch.chdir(box)
        assert hw.preflight_pytest(["bash", "-c", "cd proj && .venv/bin/python -m pytest -q t.py"], hw.child_env()) is None
        assert hw.run_streamed("p", ["bash", "-c", "cd proj && .venv/bin/python -m pytest -q t.py"]) == 0

    def test_a_relative_interpreter_that_is_really_missing_still_refuses(self, box, monkeypatch):
        (box / "proj").mkdir()
        monkeypatch.chdir(box)
        why = hw.preflight_pytest(["bash", "-c", "cd proj && .venv/bin/python -m pytest t.py"], hw.child_env())
        assert why and ".venv/bin/python" in why

    def test_a_heredoc_body_with_an_apostrophe_does_not_break_the_preflight(self, box, monkeypatch):
        vb = _fake_venv(box, 'echo "2 passed in 0.01s"')
        monkeypatch.setenv("NOCTUS_HW_VENV_BIN", str(vb))
        cmd = "python - <<'EOF'\nx = 1  # don't\nEOF\npython -m pytest -q t.py"
        assert hw.preflight_pytest(["bash", "-c", cmd], hw.child_env()) is None
        assert hw.run_streamed("p", ["bash", "-c", cmd]) == 0
