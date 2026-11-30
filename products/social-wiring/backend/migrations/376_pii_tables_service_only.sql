-- ============================================================================
-- Migration 376 -- social_wiring: PII tables are service-only (security audit 2026-11-30, P1-A)
-- ============================================================================
-- WHY
-- ---
-- These tables hold personal data (WhatsApp messages + chats, the assistant chat, deal parties + their documents,
-- every lead / portal-lead / Meta-lead table, property owners, certidoes) and still carried the `authenticated`
-- (and on some, `anon`) table privileges from migration 001's schema default privileges. With an org-scoped SELECT
-- policy that is a PostgREST read API for every member of the org -- it bypasses the per-route rules the backend
-- enforces (owner/admin-only lead access, document access audit, LGPD trails). RLS was the only barrier.
--
-- PROOF THAT NOTHING BUT THE BACKEND'S SERVICE ROLE READS THEM (2026-11-30, on origin/dev bb08654fe):
--   * frontend: products/social-wiring/frontend/src + seed/lib/frontend/src + seed/framework/frontend/src use the
--     supabase client for auth.getSession()/refreshSession() only; the single `.from(` is `status_pagina` (public).
--     No `.channel(` / `postgres_changes` anywhere and no table is in the `supabase_realtime` publication: the live
--     inbox + leads feeds ride the seed SSE bus (`noctusai_lib.realtime`), served by the backend. Nothing is
--     realtime-subscribed, so no table had to be kept for a realtime subscriber.
--   * backend: every get_user_client / get_scoped_user_client / get_social_wiring_client path (settings,
--     integration_accounts, certidoes, pipeline, permutas, scheduling, email_marketing, youtube, agentes_financeiros,
--     n8n, matriculas) was traced 3 import levels deep: none reads a table below (MessageStore / chat store /
--     notification_service are built on the admin client).
--   * EXCLUDED: atendimento_financiamento -- agentes_financeiros/service.py reads it through the caller's
--     RLS-scoped client (`get_social_wiring_client`) before deleting an agente; revoking it would 403 that route.
--     It needs that read moved to the admin client first (named destination: NOC-REMEDIATE[access-tier]).
--
-- WHAT
--   1. REVOKE ALL on each table FROM PUBLIC, anon, authenticated (the org SELECT policies stay as a second layer;
--      service_role keeps its grants and bypasses RLS).
--   2. The `lais_*` names below are migration 287's security_invoker compat VIEWS over `julia_*` (already revoked
--      dynamically by 289); the explicit statement makes the static access-tier replay see it too.
--   3. Tier declaration `tier:org` (org data, served only by the backend). The descriptive comments these tables
--      carried stay readable in their creating migrations.
--   4. Same-transaction assertion: no listed relation is left readable by anon/authenticated.
-- FORWARD-ONLY, IDEMPOTENT, no data change, no SECURITY DEFINER. Backward-compatible with the previous image (it
-- never read these tables as `authenticated`).
-- ============================================================================

SET search_path = social_wiring, public;

-- 1. no table privilege for browser roles
REVOKE ALL ON TABLE social_wiring.conversation_messages FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.whatsapp_chats FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.cs_chat_conversas FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.cs_chat_mensagens FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.atendimento_partes FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.atendimento_documentos FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.atendimento_documento_acessos FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.leads FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.lead_campanhas FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.lead_corretor_aliases FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.lead_corretores FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.lead_import_batches FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.lead_source_aliases FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.lead_sources FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.lead_vendas FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.meta_ads_leads FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.meta_ads_lead_forms FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.imovelweb_leads FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.imovelweb_lead_events FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.olx_leads FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.olx_lead_events FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.portal_lead_forwards FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.portal_lead_forward_targets FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.imovel_proprietarios FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.certidao_consultas FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.certidao_resultados FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.certidao_resultado_acessos FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.certidao_emissao_observacoes FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.certidao_emissao_aprendizados FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.certidao_matriz_linhas_customizadas FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.imovel_certidoes_manuais FROM PUBLIC, anon, authenticated;

-- 2. migration-287 compat views over julia_* (already locked by 289; explicit for the static replay)
REVOKE ALL ON TABLE social_wiring.lais_contatos FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.lais_proprietarios_contatos FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.lais_credito_analises FROM PUBLIC, anon, authenticated;
REVOKE ALL ON TABLE social_wiring.lais_credito_consentimentos FROM PUBLIC, anon, authenticated;

-- 3. access tier
COMMENT ON TABLE social_wiring.conversation_messages IS 'tier:org';
COMMENT ON TABLE social_wiring.whatsapp_chats IS 'tier:org';
COMMENT ON TABLE social_wiring.cs_chat_conversas IS 'tier:org';
COMMENT ON TABLE social_wiring.cs_chat_mensagens IS 'tier:org';
COMMENT ON TABLE social_wiring.atendimento_partes IS 'tier:org';
COMMENT ON TABLE social_wiring.atendimento_documentos IS 'tier:org';
COMMENT ON TABLE social_wiring.atendimento_documento_acessos IS 'tier:org';
COMMENT ON TABLE social_wiring.leads IS 'tier:org';
COMMENT ON TABLE social_wiring.lead_campanhas IS 'tier:org';
COMMENT ON TABLE social_wiring.lead_corretor_aliases IS 'tier:org';
COMMENT ON TABLE social_wiring.lead_corretores IS 'tier:org';
COMMENT ON TABLE social_wiring.lead_import_batches IS 'tier:org';
COMMENT ON TABLE social_wiring.lead_source_aliases IS 'tier:org';
COMMENT ON TABLE social_wiring.lead_sources IS 'tier:org';
COMMENT ON TABLE social_wiring.lead_vendas IS 'tier:org';
COMMENT ON TABLE social_wiring.meta_ads_leads IS 'tier:org';
COMMENT ON TABLE social_wiring.meta_ads_lead_forms IS 'tier:org';
COMMENT ON TABLE social_wiring.imovelweb_leads IS 'tier:org';
COMMENT ON TABLE social_wiring.imovelweb_lead_events IS 'tier:org';
COMMENT ON TABLE social_wiring.olx_leads IS 'tier:org';
COMMENT ON TABLE social_wiring.olx_lead_events IS 'tier:org';
COMMENT ON TABLE social_wiring.portal_lead_forwards IS 'tier:org';
COMMENT ON TABLE social_wiring.portal_lead_forward_targets IS 'tier:org';
COMMENT ON TABLE social_wiring.imovel_proprietarios IS 'tier:org';
COMMENT ON TABLE social_wiring.certidao_consultas IS 'tier:org';
COMMENT ON TABLE social_wiring.certidao_resultados IS 'tier:org';
COMMENT ON TABLE social_wiring.certidao_resultado_acessos IS 'tier:org';
COMMENT ON TABLE social_wiring.certidao_emissao_observacoes IS 'tier:org';
COMMENT ON TABLE social_wiring.certidao_emissao_aprendizados IS 'tier:org';
COMMENT ON TABLE social_wiring.certidao_matriz_linhas_customizadas IS 'tier:org';
COMMENT ON TABLE social_wiring.imovel_certidoes_manuais IS 'tier:org';

-- 4. assertion (fails the whole migration if a browser role can still read or write any listed relation)
DO $assert$
DECLARE
  r      text;
  v_role text;
BEGIN
  FOREACH r IN ARRAY ARRAY[
    'conversation_messages',
    'whatsapp_chats',
    'cs_chat_conversas',
    'cs_chat_mensagens',
    'atendimento_partes',
    'atendimento_documentos',
    'atendimento_documento_acessos',
    'leads',
    'lead_campanhas',
    'lead_corretor_aliases',
    'lead_corretores',
    'lead_import_batches',
    'lead_source_aliases',
    'lead_sources',
    'lead_vendas',
    'meta_ads_leads',
    'meta_ads_lead_forms',
    'imovelweb_leads',
    'imovelweb_lead_events',
    'olx_leads',
    'olx_lead_events',
    'portal_lead_forwards',
    'portal_lead_forward_targets',
    'imovel_proprietarios',
    'certidao_consultas',
    'certidao_resultados',
    'certidao_resultado_acessos',
    'certidao_emissao_observacoes',
    'certidao_emissao_aprendizados',
    'certidao_matriz_linhas_customizadas',
    'imovel_certidoes_manuais',
    'lais_contatos',
    'lais_proprietarios_contatos',
    'lais_credito_analises',
    'lais_credito_consentimentos'
  ]::text[] LOOP
    FOREACH v_role IN ARRAY ARRAY['anon', 'authenticated']::text[] LOOP
      IF has_table_privilege(v_role, format('social_wiring.%I', r), 'SELECT, INSERT, UPDATE, DELETE') THEN
        RAISE EXCEPTION 'pii_tables_service_only: social_wiring.% is still accessible to %', r, v_role;
      END IF;
    END LOOP;
  END LOOP;
END
$assert$;
