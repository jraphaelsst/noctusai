"""An unreadable brief ledger is surfaced (warnings + WARNING log), and the tools keep working.

No-silent-errors rule, KB § 01-PHILOSOPHY.md. Self-contained (no sibling-test imports: CI shards the files).
"""
from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import dispatch_resume as dr_mod  # noqa: E402
from tools.noctus.dev import respond_and_resume as rar_mod  # noqa: E402


@pytest.fixture
def dispatches(tmp_path, monkeypatch):
    d = tmp_path / ".claude" / "dispatches"
    d.mkdir(parents=True)
    monkeypatch.setattr(rar_mod, "_dispatches_dir", lambda: d)
    monkeypatch.setattr(dr_mod, "_dispatches_dir", lambda: d)
    return d


def _surface(dispatches: Path, sid: str, status: str) -> None:
    wt = dispatches / "my-wt"
    wt.mkdir(parents=True, exist_ok=True)
    (wt / "surface-20260101T000000Z.md").write_text(
        f"---\nsurface_id: {sid}\nworktree: /tmp/my-wt\nworktree_sha: cafebabe\nreason: 'x'\n"
        f"status: {status}\nts: 2026-01-01T00:00:00+00:00\n---\n\n# Surface body\n")


def _boom(*a, **k):
    raise OSError("ledger unreadable")


def test_respond_and_resume_warns(dispatches, caplog):
    sid = "warn-wt-20260101T000000Z"
    _surface(dispatches, sid, "pending-response")
    with patch("tools.noctus.dev.brief_ledger.query", _boom), caplog.at_level("WARNING"):
        result = rar_mod.respond_and_resume(surface_id=sid, decision="approve", rationale_md="ok go")
    assert result["ok"]
    assert any("brief_ledger unreadable" in w for w in result["warnings"])
    assert any(r.levelname == "WARNING" and "brief_ledger" in r.getMessage() for r in caplog.records)


def test_dispatch_resume_brief_warns(dispatches, caplog):
    sid = "warn2-wt-20260101T000000Z"
    _surface(dispatches, sid, "responded")
    (dispatches / "my-wt" / f"response-{sid}.md").write_text(
        f"---\nsurface_id: {sid}\ndecision: approve\nts: 2026-01-01T01:00:00+00:00\n---\n\n# Response\n")
    with patch("tools.noctus.dev.brief_ledger.query", _boom), caplog.at_level("WARNING"):
        result = dr_mod.dispatch_resume_brief(surface_id=sid)
    assert result["ok"] and "RESUMING" in result["brief_text"]
    assert any("brief_ledger unreadable" in w for w in result["warnings"])
    assert any(r.levelname == "WARNING" for r in caplog.records)
