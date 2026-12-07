"""Colocated tests for noctus.dev.ac_matrix - the core is driven through the injected git runner + fs
reader (fakes); nothing in this repo is monkeypatched."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import ac_matrix as mod  # noqa: E402

SPEC_PATH = "projects/x/spec/s.md"
SPEC = "# Spec\n\n## Acceptance criteria\n\n1. First thing works\n2. Second thing works\n3. Third thing works\n"
PY_TESTS = (
    "def test_ac1_first():\n    assert True\n\n"
    "# AC-2 covered below\ndef test_second_thing():\n    assert True\n\n"
    "def test_ac9_unknown():\n    assert True\n"
)
TS_TESTS = "it('AC1: renders', () => {});\n"


def _commit(sha: str, subject: str, body: str) -> str:
    return f"\x1e{sha}\x1f{subject}\x1f{subject}\n\n{body}\n"


class FakeEnv:
    """git runner + fs reader in one fake. ``files`` maps repo-relative path -> text."""

    def __init__(self, files, log="", grep_files=None):
        self.files, self.log, self.grep_files = files, log, grep_files
        self.calls = []

    def git(self, args):
        self.calls.append(list(args))
        if args[0] == "grep":
            return 0, "\n".join(self.grep_files if self.grep_files is not None else
                                [p for p in self.files if p != SPEC_PATH])
        if args[0] == "log":
            return 0, self.log
        return 1, ""

    def read(self, rel):
        return self.files.get(rel)


def _run(env, **kw):
    return mod.ac_matrix(SPEC_PATH, git=env.git, read=env.read, **kw)


class TestAcMatrix:
    def test_matrix_untested_uncommitted_orphans(self):
        log = (_commit("a" * 40, "feat: one", f"AC: 1\nSpec: {SPEC_PATH}")
               + _commit("b" * 40, "feat: ghost", f"AC: 7\nSpec: {SPEC_PATH}")
               + _commit("c" * 40, "feat: two", f"AC: 2\nSpec: {SPEC_PATH}"))
        env = FakeEnv({SPEC_PATH: SPEC, "t/test_a.py": PY_TESTS}, log)
        out = _run(env)
        rows = {r["ac"]: r for r in out["rows"]}
        assert out["ok"] and out["status"] == "ok"
        assert rows["1"]["tests"] == ["t/test_a.py::test_ac1_first"]
        assert [c["sha"] for c in rows["1"]["commits"]] == ["a" * 9]
        assert rows["2"]["tests"] == ["t/test_a.py::test_second_thing"]
        assert rows["3"] == {"ac": "3", "text": "Third thing works", "tests": [], "commits": []}
        assert out["untested"] == ["3"]
        assert out["uncommitted"] == ["3"]
        assert {"kind": "commit", "ac": "7", "ref": "b" * 9 + " feat: ghost"} in out["orphans"]
        assert {"kind": "test", "ac": "9", "ref": "t/test_a.py::test_ac9_unknown"} in out["orphans"]

    def test_ts_test_title_cites_ac(self):
        env = FakeEnv({SPEC_PATH: SPEC, "web/x.spec.ts": TS_TESTS})
        rows = {r["ac"]: r for r in _run(env)["rows"]}
        assert rows["1"]["tests"] == ["web/x.spec.ts::AC1: renders"]

    def test_spec_without_ac_ids(self):
        env = FakeEnv({SPEC_PATH: "# Spec\n\nprose only\n"})
        out = _run(env)
        assert out["ok"] is True and out["rows"] == []
        assert out["untested"] == [] and out["uncommitted"] == [] and out["orphans"] == []
        assert "no acceptance criteria" in out["note"]

    def test_missing_spec_is_not_ok(self):
        out = _run(FakeEnv({}))
        assert out["ok"] is False and out["status"] == "spec_not_found"

    def test_default_range_greps_the_spec_trailer_explicit_range_is_used(self):
        env = FakeEnv({SPEC_PATH: SPEC})
        _run(env)
        log_default = next(c for c in env.calls if c[0] == "log")
        assert "origin/dev" in log_default and any(SPEC_PATH in a for a in log_default)
        env2 = FakeEnv({SPEC_PATH: SPEC})
        _run(env2, range="main..HEAD")
        assert "main..HEAD" in next(c for c in env2.calls if c[0] == "log")
