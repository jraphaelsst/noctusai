"""Which products the repo-wide seed tests may judge: the awake ones (`deploy/fleet/active-scope.txt`).

A missing or empty file means every product: losing it never turns a check off.
KB: PATTERNS/architect/product-working-scope.md
"""
from __future__ import annotations

from pathlib import Path

_SCOPE = Path(__file__).resolve().parents[4] / "deploy" / "fleet" / "active-scope.txt"


def is_awake(slug: str, scope: Path = _SCOPE) -> bool:
    lines = scope.read_text(encoding="utf-8").splitlines() if scope.is_file() else []
    active = {ln.strip() for ln in lines if ln.strip() and not ln.lstrip().startswith("#")}
    return not active or slug in active
