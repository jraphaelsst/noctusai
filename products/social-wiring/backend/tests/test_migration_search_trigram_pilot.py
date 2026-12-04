"""Structural tests for migration `search_trigram_pilot` (postgres-search ladder, rung 2).

The migration only adds two GIN trigram indexes on the RAW columns that the existing `.ilike()` call sites read, so
search results (accent-sensitive, case-insensitive) are unchanged by construction. These tests pin the three things that
could silently break that: the build is non-blocking, the operator class resolves in a bare request, and the app calls
are still plain `ilike` on the indexed columns (an accent-folding rewrite would need a different index).
Result equivalence (accents, case, wildcards, seq vs index plan) was measured on real Postgres 16 and is recorded in the
delivery notes.
"""
from __future__ import annotations

import ast
from pathlib import Path

import pytest
from noctusai_lib.testing.migrations import migration_path

BACKEND = Path(__file__).resolve().parents[1]
MIGRATION = migration_path(BACKEND, "search_trigram_pilot")
INDEXES = {
    "idx_sw_imoveis_titulo_trgm": ("imoveis", "titulo"),
    "idx_sw_clientes_nome_trgm": ("clientes", "nome"),
}


@pytest.fixture(scope="module")
def sql() -> str:
    return MIGRATION.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def stmts(sql: str) -> list[str]:
    body = "\n".join(l for l in sql.splitlines() if not l.strip().startswith("--"))
    return [" ".join(s.split()) for s in body.split(";") if s.strip()]


def test_runs_outside_a_transaction(sql):
    leading = [l for l in sql.splitlines() if l.startswith("--")][0]
    assert leading.strip() == "-- noc:no-transaction"


def test_exactly_the_two_concurrent_idempotent_indexes(stmts):
    assert len(stmts) == len(INDEXES)
    for name, (table, col) in INDEXES.items():
        want = (
            f"CREATE INDEX CONCURRENTLY IF NOT EXISTS {name} ON social_wiring.{table} "
            f"USING gin ({col} social_wiring.gin_trgm_ops)"
        )
        assert want in stmts


def test_no_blocking_ddl(stmts):
    for s in stmts:
        assert s.startswith("CREATE INDEX CONCURRENTLY")
        assert "ALTER" not in s and "DROP" not in s


def _ilike_columns(path: Path) -> set[str]:
    cols: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "ilike":
            if node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                cols.add(node.args[0].value)
    return cols


def test_call_sites_still_plain_ilike_on_the_indexed_columns():
    app = BACKEND / "app"
    assert "nome" in _ilike_columns(app / "services" / "clientes_service.py") or "nome" in _ilike_columns(
        app / "routers" / "clientes_router.py"
    )
    assert "nome" in _ilike_columns(app / "routers" / "clientes_router.py")
    # busca_service passes the column as a variable (`coluna`) over `_MIRROR_BUSCA_COLS`; the indexed one must stay listed
    src = (app / "modules" / "imovel_hub" / "busca_service.py").read_text(encoding="utf-8")
    assert '_MIRROR_BUSCA_COLS = ("codigo", "titulo"' in src
    assert '.ilike(coluna, f"%{termo}%")' in src
