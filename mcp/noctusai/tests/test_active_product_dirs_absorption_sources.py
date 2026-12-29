"""`_active_product_dirs` (the per-product keepers' choke point) leaves out an absorption SOURCE: it is frozen, so a red on its code
is one nobody may fix (it blocked every commit in every worktree the day `community` woke, 2026-12-29)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev.compliance import _active_product_dirs


def _tree(tmp_path: Path) -> Path:
    for slug in ("canon", "fonte", "outro"):
        (tmp_path / "products" / slug).mkdir(parents=True)
    (tmp_path / "deploy" / "fleet").mkdir(parents=True)
    (tmp_path / "deploy" / "fleet" / "active-scope.txt").write_text("canon\nfonte\noutro\n", encoding="utf-8")
    return tmp_path / "products"


def test_an_absorption_source_is_not_a_product_to_check(tmp_path):
    products = _tree(tmp_path)
    assert [d.name for d in _active_product_dirs(products, sources={"fonte"})] == ["canon", "outro"]


def test_no_sources_keeps_every_awake_product(tmp_path):
    products = _tree(tmp_path)
    assert [d.name for d in _active_product_dirs(products, sources=set())] == ["canon", "fonte", "outro"]


def test_an_unreadable_ledger_leaves_out_nothing(tmp_path):
    """tmp_path is no git repo and has no ledger: blind, so it fails toward coverage."""
    products = _tree(tmp_path)
    assert [d.name for d in _active_product_dirs(products)] == ["canon", "fonte", "outro"]
