"""Migration suporte_chamados (Suporte): the vocabulary CHECKs are the lifecycle constants, the transition log is the seed's render, tiers declared."""
from __future__ import annotations

import re
from pathlib import Path

import pytest
from noctusai_lib.domain.suporte import (
    CATEGORIAS, CHAMADO_LOG, ESTADOS, MOTIVOS_FECHAMENTO, MOTIVOS_RESOLUCAO, ORIGENS, PRIORIDADES,
)
from noctusai_lib.domain.transition_log import transition_log_migration
from noctusai_lib.testing.migrations import migration_sql

SQL = migration_sql(Path(__file__).resolve().parents[1] / "migrations", "suporte_chamados")


def _check_values(constraint: str) -> set[str]:
    m = re.search(rf"CONSTRAINT {constraint} CHECK \(.*?\((.*?)\)\)", SQL, re.S)
    assert m, constraint
    return set(re.findall(r"'([^']+)'", m.group(1)))


@pytest.mark.parametrize("constraint,valores", [
    ("suporte_chamados_estado_valido", ESTADOS), ("suporte_chamados_origem_valida", ORIGENS),
    ("suporte_chamados_categoria_valida", CATEGORIAS), ("suporte_chamados_prioridade_valida", PRIORIDADES),
    ("suporte_chamados_motivo_resolucao_valido", MOTIVOS_RESOLUCAO), ("suporte_chamados_motivo_fechamento_valido", MOTIVOS_FECHAMENTO),
])
def test_vocabulary_checks_equal_the_lifecycle_constants(constraint, valores):
    assert _check_values(constraint) == set(valores)


def test_transition_log_block_is_the_seed_render_verbatim():
    assert transition_log_migration(CHAMADO_LOG, header=True).strip() in SQL


def test_tables_declare_tier_and_are_service_role_only():
    for t in ("suporte_chamados", "suporte_chamado_mensagens"):
        assert f"COMMENT ON TABLE public.{t} IS 'tier:org'" in SQL
        assert f"ALTER TABLE public.{t} ENABLE ROW LEVEL SECURITY" in SQL
        assert f"REVOKE ALL ON public.{t} FROM PUBLIC, anon, authenticated" in SQL
