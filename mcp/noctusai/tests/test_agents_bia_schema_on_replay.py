"""Agents 099/100 (Bia v0, S6) on the REAL core + agents chain on PGlite.

Migration 099 is the rendered `ain_*` organ; 100 is the Bia system of record (conversations per user, deferred
approvals, owner-only proposals, notices, the PER-AGENT cost ledger, the switch). Both are applied TWICE by the replay
(idempotency), then every assertion below runs as a SQL step that RAISES on a mismatch -- a red names the property:

* approvals: a confirm by ANOTHER user fails (and does not consume), an expired card fails, a hash mismatch fails (and
  leaves an integrity event), a double confirm is idempotent (one consumption, one `confirmada` event); the 15-minute
  validity is a CHECK; a frozen card cannot be rewritten; the legacy `decision` mirror stays coherent;
* isolation: user A cannot read user B's conversations or messages through any sanctioned path; a message of a private
  conversation must carry its owner; the owner never changes;
* retention: the age purge never touches a private conversation, and still purges an ordinary channel one;
* cost: the cap is per agent (another agent's spend does not count), the month is Sao Paulo's, the warning is taken once;
* events are append-only (the erase path is the only delete); nothing is granted to a browser role.
"""
from __future__ import annotations

from pathlib import Path

from settings import REPO_ROOT
from tools.noctus.dev import migration_replay as mr

_A = "a0000000-0000-4000-8000-00000000000a"   # org
_B = "a0000000-0000-4000-8000-00000000000b"   # another org
_U1 = "b1000000-0000-4000-8000-000000000001"  # user 1 (owner of conversation 1)
_U2 = "b2000000-0000-4000-8000-000000000002"  # user 2
_BIA = "ee200000-0000-4000-8000-000000000002"
_JULIA = "ee100000-0000-4000-8000-000000000001"
_C1 = "ee300000-0000-4000-8000-000000000001"  # private, user 1
_C2 = "ee400000-0000-4000-8000-000000000002"  # private, user 2
_H = "a" * 64
_H2 = "b" * 64
_TARGETS = {f"products/agents/backend/migrations/{n}" for n in ("099_agent_inbox.sql", "100_bia_v0_schema.sql")}
_PREFIXES = ("assert:", "step:")


def _check(name: str, condition: str) -> dict:
    sql = f"DO $chk$ BEGIN IF NOT ({condition}) THEN RAISE EXCEPTION 'ASSERT {name}'; END IF; END $chk$;"
    return {"product": "agents", "file": f"assert:{name}", "sql": sql, "mode": "file", "twice": False}


def _step(name: str, sql: str) -> dict:
    return {"product": "agents", "file": f"step:{name}", "sql": sql, "mode": "file", "twice": False}


def _refused(sql: str, what: str) -> str:
    """RAISES when `sql` is NOT refused by an integrity rule (a typo / missing object is a broken test, not a refusal)."""
    return f"""
DO $t$ BEGIN
  BEGIN
    {sql}
    RAISE EXCEPTION 'ASSERT not refused: {what}';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM LIKE 'ASSERT not refused%' THEN RAISE; END IF;
    IF SQLSTATE IN ('42601', '42703', '42883', '42P01', '42804') THEN RAISE; END IF;
  END;
END $t$;"""


def _propose(org: str, user: str, conv: str, h: str, acao: str = "nota", payload: str = '{"texto": "x"}') -> str:
    return (f"PERFORM agents.bia_aprovacao_propor('{org}', '{user}', '{conv}', '{acao}', '{payload}'::jsonb, '{h}', 'resumo');")


SETUP = _step("setup", f"""
SET search_path = agents, public;
INSERT INTO agents.agents (id, org_id, key, nome, runtime, ativo) VALUES
  ('{_BIA}', '{_A}', 'bia-s6', 'Bia', 'llm', true),
  ('{_JULIA}', '{_A}', 'julia-s6', 'Julia', 'llm', true);
INSERT INTO agents.conversations (id, org_id, agent_id, owner_user_id, titulo, titulo_origem, contexto_origem, privada_ao_dono) VALUES
  ('{_C1}', '{_A}', '{_BIA}', '{_U1}', 'Conversa do 1', 'sugerido', '{{"tipo": "processo", "id": "{_C2}", "rotulo": "Processo 1234"}}', true),
  ('{_C2}', '{_A}', '{_BIA}', '{_U2}', 'Conversa do 2', 'sugerido', NULL, true);
INSERT INTO agents.messages (org_id, conversation_id, role, texto, usuario_dono, mensagem_cliente_id, contexto_tela) VALUES
  ('{_A}', '{_C1}', 'user', 'segredo do 1', '{_U1}', 'd1000000-0000-4000-8000-000000000001', '{{"tipo": "processo", "id": "{_C2}"}}'),
  ('{_A}', '{_C2}', 'user', 'segredo do 2', '{_U2}', 'd2000000-0000-4000-8000-000000000002', NULL);
""")

ASSERTIONS = [
    SETUP,
    # --- the organ (099) landed ----------------------------------------------------------------------------------
    _check("organ_tables_exist", "to_regclass('agents.ain_inboxes') IS NOT NULL AND to_regclass('agents.ain_inbox_events') IS NOT NULL"),
    # --- conversations: events, owner, isolation -------------------------------------------------------------------
    _check("conversation_creation_wrote_its_event",
           f"(SELECT count(*) FROM agents.conversa_eventos WHERE conversa_id = '{_C1}' AND tipo = 'criada' AND usuario_id = '{_U1}') = 1"),
    _step("rename_and_archive_write_events_in_the_same_transaction", f"""
DO $t$ BEGIN
  UPDATE agents.conversations SET titulo = 'Novo nome', titulo_origem = 'usuario' WHERE id = '{_C1}';
  UPDATE agents.conversations SET status = 'arquivada' WHERE id = '{_C1}';
  UPDATE agents.conversations SET status = 'ativa' WHERE id = '{_C1}';
  IF (SELECT array_agg(tipo ORDER BY seq) FROM agents.conversa_eventos WHERE conversa_id = '{_C1}')
     <> ARRAY['criada', 'renomeada', 'arquivada', 'desarquivada']::text[] THEN
    RAISE EXCEPTION 'ASSERT conversation lifecycle events';
  END IF;
END $t$;"""),
    _check("user_a_lists_only_their_conversations",
           f"(SELECT count(*) FROM agents.bia_conversas_listar('{_A}', '{_U1}')) = 1 "
           f"AND (SELECT id FROM agents.bia_conversas_listar('{_A}', '{_U1}')) = '{_C1}'"),
    _check("user_a_cannot_read_user_bs_conversation",
           f"(SELECT count(*) FROM agents.bia_conversa_obter('{_A}', '{_U1}', '{_C2}')) = 0 "
           f"AND (SELECT count(*) FROM agents.bia_conversa_obter('{_A}', '{_U2}', '{_C2}')) = 1"),
    _check("user_a_cannot_read_user_bs_messages",
           f"(SELECT count(*) FROM agents.bia_mensagens_listar('{_A}', '{_U1}', '{_C2}')) = 0 "
           f"AND (SELECT count(*) FROM agents.bia_mensagens_listar('{_A}', '{_U1}', '{_C1}')) = 1"),
    _check("another_org_sees_nothing",
           f"(SELECT count(*) FROM agents.bia_conversas_listar('{_B}', '{_U1}')) = 0 "
           f"AND (SELECT count(*) FROM agents.bia_conversa_obter('{_B}', '{_U1}', '{_C1}')) = 0"),
    _check("owner_lists_people_who_left_read_only",
           f"(SELECT count(*) FROM agents.bia_conversas_ex_usuarios('{_A}', ARRAY['{_U1}']::uuid[])) = 1 "
           f"AND (SELECT owner_user_id FROM agents.bia_conversas_ex_usuarios('{_A}', ARRAY['{_U1}']::uuid[])) = '{_U2}'"),
    _check("find_by_record_reaches_origin_and_message_screen",
           f"(SELECT count(*) FROM agents.bia_conversas_por_registro('{_A}', '{_C2}')) = 1"),
    _step("owner_never_changes", _refused(
        f"UPDATE agents.conversations SET owner_user_id = '{_U2}' WHERE id = '{_C1}';", "reassign owner")),
    _step("a_private_conversation_needs_a_human_owner", _refused(
        f"INSERT INTO agents.conversations (org_id, agent_id, owner_user_id, privada_ao_dono, channel, channel_ref) "
        f"VALUES ('{_A}', '{_BIA}', NULL, true, 'app', '{{\"chat_id\": \"x\"}}');", "private without owner")),
    _step("a_private_title_is_bounded", _refused(
        f"UPDATE agents.conversations SET titulo = '' WHERE id = '{_C1}';", "empty title")),
    _step("a_message_of_a_private_conversation_must_carry_its_owner", _refused(
        f"INSERT INTO agents.messages (org_id, conversation_id, role, texto) VALUES ('{_A}', '{_C1}', 'user', 'x');",
        "NULL usuario_dono")),
    _step("a_message_cannot_name_another_owner", _refused(
        f"INSERT INTO agents.messages (org_id, conversation_id, role, texto, usuario_dono) VALUES ('{_A}', '{_C1}', 'user', 'x', '{_U2}');",
        "foreign usuario_dono")),
    _step("the_same_client_message_id_is_a_duplicate", _refused(
        f"INSERT INTO agents.messages (org_id, conversation_id, role, texto, usuario_dono, mensagem_cliente_id) "
        f"VALUES ('{_A}', '{_C1}', 'user', 'x', '{_U1}', 'd1000000-0000-4000-8000-000000000001');", "duplicate mensagem_cliente_id")),
    _step("desfecho_is_a_closed_enum_on_assistant_messages_only", _refused(
        f"INSERT INTO agents.messages (org_id, conversation_id, role, texto, usuario_dono, desfecho) "
        f"VALUES ('{_A}', '{_C1}', 'assistant', 'x', '{_U1}', 'inventada');", "bad desfecho")
        + _refused(f"INSERT INTO agents.messages (org_id, conversation_id, role, texto, usuario_dono, desfecho) "
                   f"VALUES ('{_A}', '{_C1}', 'user', 'x', '{_U1}', 'respondida');", "desfecho on a user message")),
    _step("an_assistant_message_takes_a_valid_desfecho", f"""
DO $t$ BEGIN
  INSERT INTO agents.messages (org_id, conversation_id, role, texto, usuario_dono, desfecho)
  VALUES ('{_A}', '{_C1}', 'assistant', 'resposta', '{_U1}', 'pediu_esclarecimento');
END $t$;"""),
    # --- ratings + feedback --------------------------------------------------------------------------------------
    _step("rating_is_1_to_5_by_the_owner_and_append_only", f"""
DO $t$ BEGIN
  INSERT INTO agents.conversa_avaliacoes (org_id, conversa_id, usuario_id, nota, motivo) VALUES ('{_A}', '{_C1}', '{_U1}', 5, 'concluido');
END $t$;""" + _refused(
        f"INSERT INTO agents.conversa_avaliacoes (org_id, conversa_id, usuario_id, nota, motivo) VALUES ('{_A}', '{_C1}', '{_U1}', 6, 'concluido');",
        "nota 6") + _refused(
        f"INSERT INTO agents.conversa_avaliacoes (org_id, conversa_id, usuario_id, nota, motivo) VALUES ('{_A}', '{_C1}', '{_U2}', 4, 'concluido');",
        "rating by a non-owner") + _refused(
        "UPDATE agents.conversa_avaliacoes SET nota = 1;", "rewrite a rating")),
    _step("feedback_accepts_the_assistant_origin_with_a_user_and_is_append_only", f"""
DO $t$ DECLARE m uuid; BEGIN
  SELECT id INTO m FROM agents.messages WHERE conversation_id = '{_C1}' AND role = 'assistant' LIMIT 1;
  INSERT INTO agents.agent_message_feedback (org_id, message_id, nota, user_id, origem) VALUES ('{_A}', m, 'like', '{_U1}', 'assistant');
END $t$;""" + _refused(
        f"INSERT INTO agents.agent_message_feedback (org_id, message_id, nota, origem) "
        f"SELECT '{_A}', id, 'like', 'assistant' FROM agents.messages WHERE role = 'assistant' LIMIT 1;", "assistant feedback without a user")
        + _refused("UPDATE agents.agent_message_feedback SET nota = 'dislike';", "rewrite feedback")),
    # --- deferred approvals --------------------------------------------------------------------------------------
    _step("propose_creates_a_pending_card_valid_for_15_minutes_with_its_event", f"""
DO $t$ DECLARE r agents.approvals; BEGIN
  r := agents.bia_aprovacao_propor('{_A}', '{_U1}', '{_C1}', 'nota', '{{"texto": "recado"}}'::jsonb, '{_H}', 'Registrar recado');
  IF r.estado <> 'pendente' OR r.modo <> 'diferida' OR r.usuario_id <> '{_U1}' THEN RAISE EXCEPTION 'ASSERT card shape'; END IF;
  IF r.expira_em <> r.created_at + INTERVAL '15 minutes' THEN RAISE EXCEPTION 'ASSERT 15 minutes of server clock'; END IF;
  IF r.decision <> 'pendente' THEN RAISE EXCEPTION 'ASSERT legacy decision mirror'; END IF;
  IF (SELECT count(*) FROM agents.approval_eventos WHERE aprovacao_id = r.id AND tipo = 'proposta') <> 1 THEN
    RAISE EXCEPTION 'ASSERT proposta event';
  END IF;
END $t$;"""),
    _step("a_card_can_only_be_proposed_in_the_users_own_active_conversation", _refused(
        _propose(_A, _U1, _C2, _H2), "propose into another users conversation")),
    _step("an_identical_pending_card_cannot_stack", _refused(_propose(_A, _U1, _C1, _H), "duplicate pending card")),
    _step("confirm_by_another_user_fails_and_consumes_nothing", f"""
DO $t$ DECLARE aid uuid; r jsonb; BEGIN
  SELECT a.id INTO aid FROM agents.approvals a WHERE a.modo = 'diferida' AND a.usuario_id = '{_U1}';
  r := agents.bia_aprovacao_consumir('{_A}', aid, '{_U2}', '{_H}');
  IF (r->>'ok')::boolean OR r->>'motivo' <> 'nao_encontrada' THEN RAISE EXCEPTION 'ASSERT other user must see not-found, got %', r; END IF;
  r := agents.bia_aprovacao_consumir('{_B}', aid, '{_U1}', '{_H}');  -- right user, wrong org
  IF (r->>'ok')::boolean OR r->>'motivo' <> 'nao_encontrada' THEN RAISE EXCEPTION 'ASSERT other org must see not-found, got %', r; END IF;
  r := agents.bia_aprovacao_consumir('{_A}', aid, '{_U1}', '{_H}', '{_C2}');  -- right user, wrong conversation
  IF (r->>'ok')::boolean THEN RAISE EXCEPTION 'ASSERT wrong conversation must not consume'; END IF;
  IF (SELECT estado FROM agents.approvals WHERE approvals.id = aid) <> 'pendente' THEN RAISE EXCEPTION 'ASSERT still pendente'; END IF;
  IF EXISTS (SELECT 1 FROM agents.approval_eventos WHERE aprovacao_id = aid AND tipo = 'confirmada') THEN RAISE EXCEPTION 'ASSERT no confirmada event'; END IF;
END $t$;"""),
    _step("a_hash_mismatch_fails_and_leaves_an_integrity_event", f"""
DO $t$ DECLARE aid uuid; r jsonb; BEGIN
  SELECT a.id INTO aid FROM agents.approvals a WHERE a.modo = 'diferida' AND a.usuario_id = '{_U1}';
  r := agents.bia_aprovacao_consumir('{_A}', aid, '{_U1}', '{_H2}');
  IF (r->>'ok')::boolean OR r->>'motivo' <> 'hash_divergente' THEN RAISE EXCEPTION 'ASSERT hash mismatch, got %', r; END IF;
  IF (SELECT estado FROM agents.approvals WHERE approvals.id = aid) <> 'pendente' THEN RAISE EXCEPTION 'ASSERT still pendente after mismatch'; END IF;
  IF (SELECT count(*) FROM agents.approval_eventos WHERE aprovacao_id = aid AND tipo = 'confirmacao_integridade') <> 1 THEN
    RAISE EXCEPTION 'ASSERT integrity event';
  END IF;
END $t$;"""),
    _step("an_expired_card_fails", f"""
DO $t$ DECLARE aid uuid; r jsonb; BEGIN
  -- a card proposed 20 minutes ago (inserted directly: the clock is the server's, the function cannot backdate)
  INSERT INTO agents.approvals (org_id, conversation_id, tool_name, tool_input, resumo, requested_by, instance_id,
                               modo, acao, usuario_id, payload_sha256, created_at, expira_em, estado)
  VALUES ('{_A}', '{_C1}', 'propor_nota', '{{"texto": "velho"}}', 'velho', '{_U1}', 'diferida', 'diferida', 'nota', '{_U1}',
          '{"c" * 64}', now() - INTERVAL '20 minutes', now() - INTERVAL '5 minutes', 'pendente') RETURNING approvals.id INTO aid;
  r := agents.bia_aprovacao_consumir('{_A}', aid, '{_U1}', '{"c" * 64}');
  IF (r->>'ok')::boolean OR r->>'motivo' <> 'expirada' THEN RAISE EXCEPTION 'ASSERT expired, got %', r; END IF;
  IF (SELECT estado FROM agents.approvals WHERE approvals.id = aid) <> 'expirada' THEN RAISE EXCEPTION 'ASSERT lazily expired'; END IF;
  IF (SELECT count(*) FROM agents.approval_eventos WHERE aprovacao_id = aid AND tipo = 'expirada') <> 1 THEN RAISE EXCEPTION 'ASSERT expirada event'; END IF;
END $t$;"""),
    _step("validity_longer_than_15_minutes_is_refused_by_the_table", _refused(
        f"INSERT INTO agents.approvals (org_id, conversation_id, tool_name, tool_input, resumo, requested_by, instance_id, modo, acao, "
        f"usuario_id, payload_sha256, expira_em, estado) VALUES ('{_A}', '{_C1}', 'propor_nota', '{{}}', 'r', '{_U1}', 'diferida', "
        f"'diferida', 'nota', '{_U1}', '{'d' * 64}', now() + INTERVAL '2 hours', 'pendente');", "validity over 15 minutes")),
    _step("a_deferred_card_must_carry_its_user_hash_and_expiry", _refused(
        f"INSERT INTO agents.approvals (org_id, conversation_id, tool_name, tool_input, resumo, requested_by, instance_id, modo, acao, estado) "
        f"VALUES ('{_A}', '{_C1}', 'propor_nota', '{{}}', 'r', '{_U1}', 'diferida', 'diferida', 'nota', 'pendente');", "incomplete card")),
    _step("a_double_confirm_is_idempotent_one_consumption_one_event", f"""
DO $t$ DECLARE aid uuid; r1 jsonb; r2 jsonb; t1 timestamptz; t2 timestamptz; BEGIN
  SELECT a.id INTO aid FROM agents.approvals a WHERE a.modo = 'diferida' AND a.usuario_id = '{_U1}' AND a.estado = 'pendente' AND a.payload_sha256 = '{_H}';
  r1 := agents.bia_aprovacao_consumir('{_A}', aid, '{_U1}', '{_H}');
  SELECT consumed_at INTO t1 FROM agents.approvals WHERE approvals.id = aid;
  r2 := agents.bia_aprovacao_consumir('{_A}', aid, '{_U1}', '{_H}');
  SELECT consumed_at INTO t2 FROM agents.approvals WHERE approvals.id = aid;
  IF NOT (r1->>'ok')::boolean OR r1->>'acao' <> 'nota' OR r1->'tool_input'->>'texto' <> 'recado' THEN RAISE EXCEPTION 'ASSERT first confirm, got %', r1; END IF;
  IF (r2->>'ok')::boolean OR r2->>'motivo' <> 'ja_decidida' THEN RAISE EXCEPTION 'ASSERT second confirm, got %', r2; END IF;
  IF t1 IS DISTINCT FROM t2 THEN RAISE EXCEPTION 'ASSERT consumed exactly once'; END IF;
  IF (SELECT count(*) FROM agents.approval_eventos WHERE aprovacao_id = aid AND tipo = 'confirmada') <> 1 THEN RAISE EXCEPTION 'ASSERT one confirmada'; END IF;
  IF (SELECT decision FROM agents.approvals WHERE approvals.id = aid) <> 'aprovada' THEN RAISE EXCEPTION 'ASSERT legacy mirror aprovada'; END IF;
  -- refusing after consumption is also refused
  IF agents.bia_aprovacao_recusar('{_A}', aid, '{_U1}') THEN RAISE EXCEPTION 'ASSERT cannot refuse a consumed card'; END IF;
END $t$;"""),
    _step("the_result_report_moves_aprovada_to_gravada_or_falhou_and_rerun_is_bounded", f"""
DO $t$ DECLARE aid uuid; r jsonb; BEGIN
  SELECT a.id INTO aid FROM agents.approvals a WHERE a.modo = 'diferida' AND a.usuario_id = '{_U1}' AND a.estado = 'aprovada';
  IF agents.bia_aprovacao_resultado('{_A}', aid, '{_U2}', 'falhou', 'sw_500') THEN RAISE EXCEPTION 'ASSERT another user cannot report'; END IF;
  IF NOT agents.bia_aprovacao_resultado('{_A}', aid, '{_U1}', 'falhou', 'sw_500') THEN RAISE EXCEPTION 'ASSERT report falhou'; END IF;
  r := agents.bia_aprovacao_reexecutar('{_A}', aid, '{_U1}', '{_H2}');
  IF (r->>'ok')::boolean OR r->>'motivo' <> 'hash_divergente' THEN RAISE EXCEPTION 'ASSERT rerun hash, got %', r; END IF;
  r := agents.bia_aprovacao_reexecutar('{_A}', aid, '{_U2}', '{_H}');
  IF (r->>'ok')::boolean THEN RAISE EXCEPTION 'ASSERT rerun by another user'; END IF;
  r := agents.bia_aprovacao_reexecutar('{_A}', aid, '{_U1}', '{_H}');
  IF NOT (r->>'ok')::boolean THEN RAISE EXCEPTION 'ASSERT rerun ok, got %', r; END IF;
  IF NOT agents.bia_aprovacao_resultado('{_A}', aid, '{_U1}', 'gravada', NULL) THEN RAISE EXCEPTION 'ASSERT report gravada'; END IF;
  IF (SELECT array_agg(tipo ORDER BY seq) FROM agents.approval_eventos WHERE aprovacao_id = aid AND tipo <> 'confirmacao_integridade')
     <> ARRAY['proposta', 'confirmada', 'falhou', 'confirmada', 'executada']::text[] THEN RAISE EXCEPTION 'ASSERT approval event trail'; END IF;
  IF agents.bia_aprovacao_resultado('{_A}', aid, '{_U1}', 'falhou', NULL) THEN RAISE EXCEPTION 'ASSERT gravada is terminal'; END IF;
END $t$;"""),
    _step("a_frozen_card_cannot_be_rewritten_and_terminal_states_stay", _refused(
        "UPDATE agents.approvals SET tool_input = '{\"texto\": \"outro\"}'::jsonb WHERE modo = 'diferida' AND estado = 'gravada';", "rewrite tool_input")
        + _refused("UPDATE agents.approvals SET usuario_id = '" + _U2 + "', requested_by = '" + _U2 + "' WHERE modo = 'diferida' AND estado = 'gravada';", "rebind user")
        + _refused("UPDATE agents.approvals SET estado = 'pendente' WHERE modo = 'diferida' AND estado = 'gravada';", "reopen")),
    _step("refuse_and_user_removal_and_switch_off_expire_cards", f"""
DO $t$ DECLARE a uuid; b uuid; c uuid; BEGIN
  a := (agents.bia_aprovacao_propor('{_A}', '{_U1}', '{_C1}', 'lembrete', '{{"texto": "l1", "quando": "2027-01-01T10:00:00Z"}}'::jsonb, '{"1" * 64}', 'r')).id;
  b := (agents.bia_aprovacao_propor('{_A}', '{_U2}', '{_C2}', 'nota', '{{"texto": "l2"}}'::jsonb, '{"2" * 64}', 'r')).id;
  IF NOT agents.bia_aprovacao_recusar('{_A}', a, '{_U1}') THEN RAISE EXCEPTION 'ASSERT refuse'; END IF;
  IF (SELECT estado FROM agents.approvals WHERE id = a) <> 'recusada' OR (SELECT decision FROM agents.approvals WHERE id = a) <> 'negada' THEN
    RAISE EXCEPTION 'ASSERT refused state + legacy mirror';
  END IF;
  -- the person left: only THEIR pending cards expire
  c := (agents.bia_aprovacao_propor('{_A}', '{_U1}', '{_C1}', 'nota', '{{"texto": "l3"}}'::jsonb, '{"3" * 64}', 'r')).id;
  IF agents.bia_aprovacoes_expirar('{_A}', '{_U1}', 'usuario_removido') <> 1 THEN RAISE EXCEPTION 'ASSERT expire one user'; END IF;
  IF (SELECT estado FROM agents.approvals WHERE id = b) <> 'pendente' THEN RAISE EXCEPTION 'ASSERT other user untouched'; END IF;
  -- the switch goes OFF: every pending card of the org expires in the same transaction
  INSERT INTO agents.bia_configuracoes (org_id, ligada) VALUES ('{_A}', true);
  UPDATE agents.bia_configuracoes SET ligada = false WHERE org_id = '{_A}';
  IF (SELECT estado FROM agents.approvals WHERE id = b) <> 'expirada' THEN RAISE EXCEPTION 'ASSERT switch off expires cards'; END IF;
  IF (SELECT array_agg(tipo ORDER BY seq) FROM agents.bia_configuracao_eventos WHERE org_id = '{_A}') <> ARRAY['ligada', 'desligada']::text[] THEN
    RAISE EXCEPTION 'ASSERT switch events';
  END IF;
END $t$;"""),
    _check("the_switch_is_off_by_default_a_row_born_off_writes_no_event",
           f"NOT EXISTS (SELECT 1 FROM agents.bia_configuracoes WHERE ligada AND org_id = '{_A}')"),
    # --- retention ------------------------------------------------------------------------------------------------
    _step("the_age_purge_never_touches_a_private_conversation", f"""
DO $t$ DECLARE old_app uuid; old_wa uuid; BEGIN
  -- a private Bia conversation on the `app` channel, very old
  INSERT INTO agents.conversations (org_id, agent_id, owner_user_id, channel, channel_ref, privada_ao_dono, created_at, last_message_at)
  VALUES ('{_A}', '{_BIA}', '{_U1}', 'app', '{{"chat_id": "velha-bia"}}', true, '2019-01-01', '2019-01-01') RETURNING id INTO old_app;
  -- an ordinary channel conversation of the same age
  INSERT INTO agents.conversations (org_id, agent_id, owner_user_id, channel, channel_ref, tipo, created_at, last_message_at)
  VALUES ('{_A}', '{_JULIA}', NULL, 'whatsapp', '{{"chat_id": "velha-wa"}}', 'chat', '2019-01-01', '2019-01-01') RETURNING id INTO old_wa;
  IF agents.purge_channel_conversations('2025-01-01') <> 1 THEN RAISE EXCEPTION 'ASSERT the purge removes exactly the ordinary conversation'; END IF;
  IF NOT EXISTS (SELECT 1 FROM agents.conversations WHERE id = old_app) THEN RAISE EXCEPTION 'ASSERT private conversation survives the purge'; END IF;
  IF EXISTS (SELECT 1 FROM agents.conversations WHERE id = old_wa) THEN RAISE EXCEPTION 'ASSERT ordinary conversation is purged'; END IF;
END $t$;"""),
    # --- proposals ------------------------------------------------------------------------------------------------
    _step("a_proposal_needs_numbers_and_sources_and_a_refusal_needs_a_reason", f"""
DO $t$ DECLARE p uuid; BEGIN
  INSERT INTO agents.bia_propostas (org_id, origem, observacao, numeros, fontes, sugestao, impacto, se_recusar, chave_tema)
  VALUES ('{_A}', 'resumo_diario', 'obs', '[{{"rotulo": "x", "valor": 3, "periodo": "7d"}}]', '[{{"tipo": "feedback", "ref": "r"}}]', 's', 'i', 'n', 'tema-1')
  RETURNING id INTO p;
  UPDATE agents.bia_propostas SET estado = 'apresentada' WHERE id = p;
  UPDATE agents.bia_propostas SET estado = 'recusada', motivo_recusa = 'nao agora', decidida_por = '{_U1}' WHERE id = p;
  IF (SELECT array_agg(tipo ORDER BY seq) FROM agents.bia_proposta_eventos WHERE proposta_id = p) <> ARRAY['gerada', 'apresentada', 'recusada']::text[] THEN
    RAISE EXCEPTION 'ASSERT proposal events';
  END IF;
  IF (SELECT dados->>'motivo' FROM agents.bia_proposta_eventos WHERE proposta_id = p AND tipo = 'recusada') <> 'nao agora' THEN RAISE EXCEPTION 'ASSERT refusal reason kept'; END IF;
  -- a refused theme is free again, but only as a NEW row (history stays)
  INSERT INTO agents.bia_propostas (org_id, origem, observacao, numeros, fontes, sugestao, impacto, se_recusar, chave_tema)
  VALUES ('{_A}', 'consolidacao_semanal', 'obs', '[{{"rotulo": "x", "valor": 9, "periodo": "7d"}}]', '[{{"tipo": "feedback", "ref": "r"}}]', 's', 'i', 'n', 'tema-1');
END $t$;""" + _refused(
        f"INSERT INTO agents.bia_propostas (org_id, origem, observacao, numeros, fontes, sugestao, impacto, se_recusar, chave_tema) "
        f"VALUES ('{_A}', 'resumo_diario', 'o', '[]', '[{{\"tipo\": \"f\", \"ref\": \"r\"}}]', 's', 'i', 'n', 'tema-2');", "no numbers") + _refused(
        f"INSERT INTO agents.bia_propostas (org_id, origem, observacao, numeros, fontes, sugestao, impacto, se_recusar, chave_tema) "
        f"VALUES ('{_A}', 'resumo_diario', 'o', '[{{\"rotulo\": \"x\"}}]', '[]', 's', 'i', 'n', 'tema-2');", "no sources") + _refused(
        f"INSERT INTO agents.bia_propostas (org_id, origem, observacao, numeros, fontes, sugestao, impacto, se_recusar, chave_tema) "
        f"VALUES ('{_A}', 'consolidacao_semanal', 'o', '[{{\"rotulo\": \"x\"}}]', '[{{\"tipo\": \"f\"}}]', 's', 'i', 'n', 'tema-1');", "second live proposal on one theme")
        + _refused("UPDATE agents.bia_propostas SET estado = 'aprovada' WHERE estado = 'gerada';", "skip apresentada")
        + _refused("UPDATE agents.bia_propostas SET estado = 'recusada' WHERE estado = 'gerada';", "refuse without presenting")),
    # --- notices --------------------------------------------------------------------------------------------------
    _step("a_repeat_inside_24h_raises_ocorrencias_not_a_new_notice", f"""
DO $t$ DECLARE r1 jsonb; r2 jsonb; r3 jsonb; BEGIN
  r1 := agents.bia_aviso_registrar('{_A}', 'Tema X', '{_C1}', 'sinalizar_melhoria', 'observacao curta', 'corr-1');
  r2 := agents.bia_aviso_registrar('{_A}', ' tema x ', '{_C1}', 'sinalizar_melhoria', 'observacao curta', 'corr-2');
  r3 := agents.bia_aviso_registrar('{_A}', 'Tema X', NULL, 'sinalizar_melhoria', 'outro processo', 'corr-3');
  IF NOT (r1->>'novo')::boolean OR (r2->>'novo')::boolean OR r2->>'aviso_id' <> r1->>'aviso_id' OR (r2->>'ocorrencias')::int <> 2 THEN
    RAISE EXCEPTION 'ASSERT dedupe, got % / %', r1, r2;
  END IF;
  IF NOT (r3->>'novo')::boolean THEN RAISE EXCEPTION 'ASSERT a different process is a different notice'; END IF;
  IF (SELECT array_agg(tipo ORDER BY seq) FROM agents.bia_aviso_eventos WHERE aviso_id = (r1->>'aviso_id')::uuid) <> ARRAY['emitido', 'deduplicado']::text[] THEN
    RAISE EXCEPTION 'ASSERT notice events';
  END IF;
  -- outside the window it is a new notice again
  UPDATE agents.bia_avisos SET janela_fim = now() - INTERVAL '1 minute' WHERE id = (r1->>'aviso_id')::uuid;
  IF NOT ((agents.bia_aviso_registrar('{_A}', 'Tema X', '{_C1}', 'sinalizar_melhoria', 'de novo', 'corr-4'))->>'novo')::boolean THEN
    RAISE EXCEPTION 'ASSERT new window';
  END IF;
END $t$;""" + _refused(
        f"INSERT INTO agents.bia_avisos (org_id, tema, dedupe_hash, origem, observacao) VALUES ('{_A}', 't', '{_H}', 'sinalizar_melhoria', '{'x' * 281}');",
        "observation over 280")),
    # --- per-agent cost cap ---------------------------------------------------------------------------------------
    _step("the_cap_is_per_agent_and_the_month_is_sao_paulos", f"""
DO $t$ DECLARE s jsonb; BEGIN
  INSERT INTO agents.agente_custos (org_id, agent_key, origem, correlation_id, modelo, custo_usd, ocorreu_em) VALUES
    ('{_A}', 'bia', 'turno',  't1', 'm', 9.000000, '2026-12-05T12:00:00Z'),
    ('{_A}', 'bia', 'rotina', 'r1', 'm', 7.500000, '2026-12-06T12:00:00Z'),
    -- 2026-12-01T02:00Z is still 30 Nov 23:00 in Sao Paulo: NOT December's
    ('{_A}', 'bia', 'turno',  't0', 'm', 5.000000, '2026-12-01T02:00:00Z'),
    -- another agent spends a lot: it never counts against bia
    ('{_A}', 'julia', 'turno', 'j1', 'm', 99.000000, '2026-12-05T12:00:00Z');
  s := agents.agente_orcamento_estado('{_A}', 'bia', 20, 80, '2026-12-10T12:00:00Z');
  IF (s->>'custo_usd')::numeric <> 16.5 OR s->>'estado' <> 'aviso' OR s->>'mes' <> '2026-12' THEN RAISE EXCEPTION 'ASSERT december state, got %', s; END IF;
  s := agents.agente_orcamento_estado('{_A}', 'bia', 20, 80, '2026-11-30T20:00:00Z');
  IF (s->>'custo_usd')::numeric <> 5 OR s->>'estado' <> 'ok' OR s->>'mes' <> '2026-11' THEN RAISE EXCEPTION 'ASSERT november state, got %', s; END IF;
  s := agents.agente_orcamento_estado('{_A}', 'julia', 20, 80, '2026-12-10T12:00:00Z');
  IF s->>'estado' <> 'estourado' THEN RAISE EXCEPTION 'ASSERT julia is over, bia is not (independent caps)'; END IF;
  INSERT INTO agents.agente_custos (org_id, agent_key, origem, correlation_id, modelo, custo_usd, ocorreu_em)
  VALUES ('{_A}', 'bia', 'aviso', 'a1', 'm', 3.600000, '2026-12-07T12:00:00Z');
  IF agents.agente_orcamento_estado('{_A}', 'bia', 20, 80, '2026-12-10T12:00:00Z')->>'estado' <> 'estourado' THEN RAISE EXCEPTION 'ASSERT bia reaches the cap'; END IF;
  IF agents.agente_orcamento_estado('{_A}', 'bia', 20, 80, '2027-01-01T04:00:00Z')->>'estado' <> 'ok' THEN RAISE EXCEPTION 'ASSERT a new month starts clean'; END IF;
END $t$;""" + _refused(
        f"INSERT INTO agents.agente_custos (org_id, agent_key, origem, correlation_id, modelo, custo_usd) VALUES ('{_A}', 'bia', 'turno', 't1', 'm', 1);",
        "a stamp for the same call twice") + _refused(
        f"INSERT INTO agents.agente_custos (org_id, agent_key, origem, correlation_id, modelo, custo_usd) VALUES ('{_A}', 'bia', 'turno', 'neg', 'm', -1);",
        "negative cost")),
    _step("the_warning_and_the_stop_marks_are_taken_once_a_month", f"""
DO $t$ BEGIN
  IF NOT agents.agente_orcamento_marcar('{_A}', 'bia', 'aviso', 16.5, 20, '2026-12-10T12:00:00Z') THEN RAISE EXCEPTION 'ASSERT first warning'; END IF;
  IF agents.agente_orcamento_marcar('{_A}', 'bia', 'aviso', 17, 20, '2026-12-20T12:00:00Z') THEN RAISE EXCEPTION 'ASSERT second warning in the month'; END IF;
  IF NOT agents.agente_orcamento_marcar('{_A}', 'bia', 'aviso', 16.5, 20, '2027-01-02T12:00:00Z') THEN RAISE EXCEPTION 'ASSERT next month warns again'; END IF;
  IF NOT agents.agente_orcamento_marcar('{_A}', 'bia', 'estouro', 20.1, 20, '2026-12-11T12:00:00Z') THEN RAISE EXCEPTION 'ASSERT stop mark'; END IF;
END $t$;"""),
    # --- append-only + erasure ------------------------------------------------------------------------------------
    _step("events_are_append_only", _refused("UPDATE agents.conversa_eventos SET tipo = 'criada';", "rewrite conversa_eventos")
          + _refused("DELETE FROM agents.approval_eventos;", "delete approval_eventos")
          + _refused("UPDATE agents.bia_aviso_eventos SET tipo = 'entregue';", "rewrite aviso events")
          + _refused("DELETE FROM agents.agente_custos;", "delete cost ledger")
          + _refused("UPDATE agents.agente_orcamento_eventos SET custo_usd = 0;", "rewrite budget marks")),
    _step("only_the_erase_path_deletes_a_conversation_with_everything_attached", f"""
DO $t$ BEGIN
  IF NOT agents.bia_apagar_conversa('{_A}', '{_C1}') THEN RAISE EXCEPTION 'ASSERT erase'; END IF;
  IF EXISTS (SELECT 1 FROM agents.conversations WHERE id = '{_C1}') OR EXISTS (SELECT 1 FROM agents.messages WHERE conversation_id = '{_C1}')
     OR EXISTS (SELECT 1 FROM agents.approvals WHERE conversation_id = '{_C1}') OR EXISTS (SELECT 1 FROM agents.conversa_eventos WHERE conversa_id = '{_C1}')
     OR EXISTS (SELECT 1 FROM agents.conversa_avaliacoes WHERE conversa_id = '{_C1}') THEN RAISE EXCEPTION 'ASSERT nothing of the conversation is left'; END IF;
  IF EXISTS (SELECT 1 FROM agents.approval_eventos e WHERE NOT EXISTS (SELECT 1 FROM agents.approvals a WHERE a.id = e.aprovacao_id)) THEN
    RAISE EXCEPTION 'ASSERT approval events go with their approvals';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM agents.conversations WHERE id = '{_C2}') THEN RAISE EXCEPTION 'ASSERT the other conversation stays'; END IF;
  IF agents.bia_apagar_conversa('{_B}', '{_C2}') THEN RAISE EXCEPTION 'ASSERT another org cannot erase'; END IF;
  -- the erase GUC does not leak: a plain DELETE of an event is refused again
  PERFORM 1;
END $t$;""" + _refused("DELETE FROM agents.conversa_eventos;", "delete after the erase path")),
    # --- access ---------------------------------------------------------------------------------------------------
    _check("nothing_is_granted_to_a_browser_role_on_any_new_table",
           "NOT EXISTS (SELECT 1 FROM information_schema.role_table_grants WHERE table_schema = 'agents' AND grantee IN ('anon', 'authenticated', 'PUBLIC') "
           "AND table_name IN ('conversa_eventos', 'conversa_avaliacoes', 'approval_eventos', 'bia_propostas', 'bia_proposta_eventos', 'bia_avisos', "
           "'bia_aviso_eventos', 'agente_custos', 'agente_orcamento_eventos', 'bia_configuracoes', 'bia_configuracao_eventos', 'conversations', 'messages', 'approvals'))"),
    _check("no_function_of_the_slice_is_executable_by_a_browser_role",
           "NOT EXISTS (SELECT 1 FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace WHERE n.nspname = 'agents' "
           "AND (p.proname LIKE 'bia\\_%' OR p.proname LIKE 'agente\\_%') "
           "AND (has_function_privilege('anon', p.oid, 'EXECUTE') OR has_function_privilege('authenticated', p.oid, 'EXECUTE')))"),
    _check("every_new_table_declares_tier_org_and_has_rls",
           "(SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname = 'agents' AND c.relkind = 'r' "
           "AND c.relname IN ('conversa_eventos', 'conversa_avaliacoes', 'approval_eventos', 'bia_propostas', 'bia_proposta_eventos', 'bia_avisos', "
           "'bia_aviso_eventos', 'agente_custos', 'agente_orcamento_eventos', 'bia_configuracoes', 'bia_configuracao_eventos') "
           "AND c.relrowsecurity AND obj_description(c.oid, 'pg_class') = 'tier:org') = 11"),
]


def test_bia_schema_applies_twice_and_holds_every_invariant_on_the_real_chain(pglite):
    root = Path(REPO_ROOT)
    steps = mr._steps_for(root, "agents", set(_TARGETS), "worktree", {})
    steps.extend(ASSERTIONS)
    res = mr._run_harness(steps, 900, None)
    assert res.get("ok"), res
    by_file = {(s["product"], s["file"]): s for s in res["steps"]}
    for target in ("099_agent_inbox.sql", "100_bia_v0_schema.sql"):
        assert not by_file[("agents", target)]["failures"], (target, by_file[("agents", target)]["failures"])
    failed = {name: s["failures"][0]["error"] for (prod, name), s in by_file.items() if prod == "agents" and name.startswith(_PREFIXES) and s["failures"]}
    assert not failed, "\n".join(f"{k}: {v}" for k, v in failed.items())
    ran = [name for (prod, name) in by_file if prod == "agents" and name.startswith(_PREFIXES)]
    assert len(ran) == len(ASSERTIONS), "every assertion step must have run"


def test_every_registered_bia_probe_is_refused_on_the_real_chain(pglite):
    """The verify_db_guards probes for 100 are the SAME statements prod runs after the apply: prove they read `refused` here."""
    import re

    from tools.noctus.dev import verify_db_guards as vdg

    probes = vdg._AGENTS_BIA_PROBES
    by_id = {p.id: p for p in vdg.DEFAULT_REGISTRY}
    assert all(by_id[p.id] is p and p.migrations == ("100_bia_v0_schema.sql",) for p in probes)
    steps = mr._steps_for(Path(REPO_ROOT), "agents", set(_TARGETS), "worktree", {})
    for p in probes:
        steps.append({"product": "agents", "file": p.id, "sql": vdg.wrap_rollback_only(p.sql), "mode": "file", "twice": False})
    res = mr._run_harness(steps, 900, None)
    assert res.get("ok"), res
    ids = {p.id for p in probes}
    out = {}
    for st in res["steps"]:
        if st["file"] in ids:
            err = st["failures"][0]["error"] if st["failures"] else ""
            m = re.search(r"NOC_PROBE:(\w+):", err)
            out[st["file"]] = m.group(1) if m else f"UNCLASSIFIED: {err}"
    bad = {k: v for k, v in out.items() if v != "refused"}
    assert not bad and len(out) == len(probes), bad


def test_every_registered_bia_probe_is_refused_on_the_real_chain(pglite):
    """The verify_db_guards probes for 100 are the SAME statements prod will run after the apply: prove they read `refused` here."""
    import re

    from tools.noctus.dev import verify_db_guards as vdg

    probes = vdg._AGENTS_BIA_PROBES
    by_id = {p.id: p for p in vdg.DEFAULT_REGISTRY}
    assert all(by_id[p.id] is p and p.migrations == ("100_bia_v0_schema.sql",) for p in probes)
    steps = mr._steps_for(Path(REPO_ROOT), "agents", set(_TARGETS), "worktree", {})
    for p in probes:
        steps.append({"product": "agents", "file": p.id, "sql": vdg.wrap_rollback_only(p.sql), "mode": "file", "twice": False})
    res = mr._run_harness(steps, 900, None)
    assert res.get("ok"), res
    ids = {p.id for p in probes}
    out = {}
    for st in res["steps"]:
        if st["file"] in ids:
            err = st["failures"][0]["error"] if st["failures"] else ""
            m = re.search(r"NOC_PROBE:(\w+):", err)
            out[st["file"]] = m.group(1) if m else f"UNCLASSIFIED: {err}"
    bad = {k: v for k, v in out.items() if v != "refused"}
    assert not bad and len(out) == len(probes), bad
