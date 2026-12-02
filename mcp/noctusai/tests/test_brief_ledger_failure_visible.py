"""An unreadable brief ledger is surfaced (warnings + WARNING log), and the tools keep working.

No-silent-errors rule, KB § 01-PHILOSOPHY.md. Reuses the fixtures/helpers of test_surface_and_resume.py.
"""
from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import dispatch_resume as dr_mod  # noqa: E402
from tools.noctus.dev import respond_and_resume as rar_mod  # noqa: E402

from test_surface_and_resume import (  # noqa: E402,F401
    TestDispatchResumeBrief,
    TestRespondAndResume,
    tmp_dispatches,
)


def _boom(*a, **k):
    raise OSError("ledger unreadable")


def test_respond_and_resume_warns(tmp_dispatches, caplog):
    sid = "warn-wt-20260101T000000Z"
    TestRespondAndResume()._write_pending_surface(tmp_dispatches, sid)
    with patch("tools.noctus.dev.brief_ledger.query", _boom), caplog.at_level("WARNING"):
        result = rar_mod.respond_and_resume(surface_id=sid, decision="approve", rationale_md="ok go")
    assert result["ok"]
    assert any("brief_ledger unreadable" in w for w in result["warnings"])
    assert any(r.levelname == "WARNING" and "brief_ledger" in r.getMessage() for r in caplog.records)


def test_dispatch_resume_brief_warns(tmp_dispatches, caplog):
    sid = "warn2-wt-20260101T000000Z"
    TestDispatchResumeBrief()._setup_surface_and_response(tmp_dispatches, sid)
    with patch("tools.noctus.dev.brief_ledger.query", _boom), caplog.at_level("WARNING"):
        result = dr_mod.dispatch_resume_brief(surface_id=sid)
    assert result["ok"] and "RESUMING" in result["brief_text"]
    assert any("brief_ledger unreadable" in w for w in result["warnings"])
    assert any(r.levelname == "WARNING" for r in caplog.records)
