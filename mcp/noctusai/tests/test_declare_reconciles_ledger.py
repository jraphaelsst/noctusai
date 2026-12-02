"""Declaring a gate leaves the gate-walls ledger in agreement with reality, with no manual reconcile step.

Self-contained (no sibling-test imports: CI shards the files).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import findings_ledger as gl  # noqa: E402
from tools.noctus.dev import gate_alignment as ga  # noqa: E402
from tools.noctus.dev import gate_wall_findings as gw  # noqa: E402


def _tree(root: Path) -> Path:
    (root / "scripts/hooks").mkdir(parents=True)
    (root / "scripts/hooks/pre-commit").write_text('"$PY" "$CLI" --check-x')
    (root / ".claude").mkdir()
    (root / ".claude/settings.json").write_text("{}")
    (root / ga._PATTERN_DIR).mkdir(parents=True)
    (root / ga.INVENTORY_REL).write_text(json.dumps({"gates": {}, "decisions": []}))
    (root / ga.BASELINE_REL).write_text(json.dumps({"undeclared_mechanism": []}))
    return root


def test_declare_leaves_gate_walls_ledger_in_agreement(tmp_path, monkeypatch):
    root = _tree(tmp_path)
    monkeypatch.setattr(gl, "ensure_not_shared_primary", lambda *a, **k: None)
    out = ga.declare_gate("keeper:check-x", "KB § PATTERNS/common/gate-methodology-sync.md", "tooling-engineer",
                          source="KB § x", decision="rule x", root=root)
    assert out["ok"] and out["ledger_reconcile"]["ok"] and "warnings" not in out
    assert out["ledger_reconcile"]["added"] >= 1  # the pending:<gate> branch leg became a row
    assert gl.check(gw.NAME, root) == []
