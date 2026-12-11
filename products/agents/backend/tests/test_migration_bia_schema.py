"""Bia v0 S6 (099 organ + 100 schema): the text-level contract. Behaviour is proven on a real Postgres in
mcp/noctusai/tests/test_agents_bia_schema_on_replay.py; this pins the shape reviewers rely on."""
from __future__ import annotations

import re
from pathlib import Path

from noctusai_lib.testing.migrations import migration_sql

BACKEND = Path(__file__).resolve().parents[1]
SQL = migration_sql(BACKEND, "bia_v0_schema")
NEW_TABLES = (
    "conversa_eventos", "conversa_avaliacoes", "approval_eventos", "bia_propostas", "bia_proposta_eventos",
    "bia_avisos", "bia_aviso_eventos", "agente_custos", "agente_orcamento_eventos", "bia_configuracoes",
    "bia_configuracao_eventos",
)


def test_every_new_table_declares_its_tier_and_closes_the_browser_roles():
    for t in NEW_TABLES:
        assert f"COMMENT ON TABLE agents.{t} IS 'tier:org';" in SQL, t
        assert f"REVOKE ALL ON agents.{t} FROM PUBLIC, anon, authenticated;" in SQL, t
    assert "'service_role_bypass'" in SQL.replace('"', "'")
    assert "still grants to a browser role" in SQL  # the closing guard


def test_no_grant_to_a_browser_role_anywhere():
    assert not re.search(r"GRANT\s+\w[\w, ]*\s+ON\s+[^;]*\s+TO\s+(anon|authenticated|public)\b", SQL, re.I)


def test_deferred_approval_is_bound_and_short_lived():
    assert "expira_em <= created_at + INTERVAL '15 minutes'" in SQL
    assert "payload_sha256 ~ '^[0-9a-f]{64}$'" in SQL and "requested_by = usuario_id" in SQL
    # ONE conditional UPDATE decides a confirmation: user, org, state, expiry and hash are all in its WHERE
    body = SQL[SQL.index("FUNCTION agents.bia_aprovacao_consumir"):]
    where = body[body.index("UPDATE agents.approvals"): body.index("RETURNING")]
    for part in ("usuario_id = p_usuario_id", "org_id = p_org_id", "estado = 'pendente'", "now() < expira_em",
                 "payload_sha256 = p_payload_sha256"):
        assert part in where, part


def test_every_function_is_closed_to_browser_roles_and_security_definers_revoke():
    assert "REVOKE ALL ON FUNCTION agents.%s FROM PUBLIC, anon, authenticated" in SQL
    for m in re.finditer(r"(agents\.\w+)\(\)\s+RETURNS TRIGGER\s+LANGUAGE plpgsql SECURITY DEFINER", SQL):
        assert f"REVOKE ALL ON FUNCTION {m.group(1)}() FROM PUBLIC, anon, authenticated;" in SQL, m.group(1)


def test_private_conversations_are_never_purged_by_age():
    purge = SQL[SQL.index("FUNCTION agents.purge_channel_conversations"):]
    assert "AND NOT privada_ao_dono" in purge[: purge.index("DELETE FROM")]


def test_cost_cap_is_per_agent_and_the_month_is_sao_paulo():
    est = SQL[SQL.index("FUNCTION agents.agente_orcamento_estado"):]
    est = est[: est.index("END;")]
    assert "agent_key = p_agent_key" in est and "America/Sao_Paulo" in est
    assert "UNIQUE (org_id, agent_key, mes, tipo)" in SQL


def test_organ_099_is_the_rendered_agent_inbox_and_service_only():
    sql = migration_sql(BACKEND, "agent_inbox")
    assert "ain_" in sql and "REVOKE ALL" in sql
    assert not re.search(r"GRANT\s+[^;]*TO\s+(anon|authenticated)\b", sql, re.I)


def test_migration_is_additive_for_the_previous_image():
    assert not re.search(r"\b(DROP COLUMN|RENAME COLUMN|RENAME TO|DROP TABLE)\b", SQL, re.I)
    assert "SET LOCAL lock_timeout" in SQL
