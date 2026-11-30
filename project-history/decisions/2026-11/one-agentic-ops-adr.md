# ADR 2026-11-30 — Agentic operations for One in social-wiring (T2)

Owner context: One Consultoria (org "One Consultoria") turns social-wiring (SW) into an agentic ops system. Platform/agents EXECUTE, humans SUPERVISE (approve/adjust) — like Marina's legal review gate (SW card_hub/contratos_service.py:162-218). People: João (owner), Tami (operações, no CRECI), Josi (marketing), Marina (juridico), Gilson (gestor comercial), corretores; Julia = SDR agent. Business definitions (which fronts per profile, SLAs, lead distribution rule) arrive LATER — build mechanisms with SAFE DEFAULTS; every business rule is DATA.

## Model
principal = user | agent → profile → fronts. Queue, approvals, outbox, access all read this one model.

```
producers: Julia · automations · integrations · humans · process agents
   → [work_queue] dem_demandas + dem_events (append-only) → diário de bordo = events by day (view)
   responsavel = principal(user|agent) via assignment organ (strategy manual default)
   agent write → [approvals organ] submit → human approves
   SW domain change → [outbox] → Vista handler (switch OFF ⇒ retido); unsupported op ⇒ new demand "lançar no Vista"
   every principal → profile → fronts ⇒ nav filter · require_front (API) · RESTRICTIVE RLS
```

## A. access_fronts — seed L0 organ (rendered into product schema)
- Do NOT reuse public.user_permission_grants (no org_id; require_permission 403s product tokens). Do NOT add org roles (roles.py:26 forbids); operacoes/marketing are PROFILES (data). org_role stays member.
- Tables: af_fronts(org_id,key,label,ativo) · af_profiles(org_id,key,label) · af_profile_fronts(org_id,profile_key,front_key,nivel read|write) · af_principals(org_id,principal_kind user|agent,principal_id text,profile_key) · af_config(org_id,modo desligado|observar|aplicar) · af_events append-only (perfil_criado, frente_concedida, frente_revogada, principal_vinculado, modo_alterado).
- Seams: SQL `<schema>.pode_frente(p_org,p_front,p_nivel)` STABLE SECURITY DEFINER used as `(select …)`; Python dep `require_front(front, nivel)` (user via ctx.user_id, agent via token agent_key); `GET /api/frentes/me` → {modo, frentes:[{key,label,nivel}], is_admin}; FE `useFronts()` + nav filter beside seed/lib/frontend/src/page-status.ts:95; nav items declare `frente`.
- Defaults: modo=desligado (today's behaviour, all see all); owner/admin always all fronts; observar logs would-deny to telemetry; AGENTS deny-by-default in every mode (no profile ⇒ nothing).
- RLS: don't rewrite existing policies; per pilot table add ONE `AS RESTRICTIVE` policy calling pode_frente (pilots: demandas tables, permutas). Service-role clients bypass RLS ⇒ require_front is the real gate, RLS backstop.
- Front catalog preset (SW FrontSpec): leads_followup, central_demandas, publicacao_imoveis, manutencao_carteira, permutas, sistemas_controle, campanhas, redes_sociais, juridico, agenda.
- Fitness: shadow keeper check_front_declared (ratchet, like access-tiers).

## B. work_queue — seed L1 organ, first consumer SW
- activities organ rejected (entity_id NOT NULL, user-only assignee, wrong kinds) — keep separate; a demand may link to an activity/task.
- dem_demandas: id, org_id, entrada_em, origem enum(whatsapp,email,plataforma,sistema,reuniao,agente), solicitante_tipo enum(corretor,cliente,proprietario,condominio,agencia,interno), solicitante_ref, assunto_tipo(imovel|lead|campanha|outro), assunto_ref text, frente, nivel 1-4 (1 imediato,2 no_dia,3 programado,4 periodico), proxima_acao, responsavel_kind/_id, prazo, conferir_retorno_em, situacao(aberto,aguardando_terceiro,concluido,cancelado), ultimo_retorno, aprovacao_ref.
- dem_niveis(org_id,nivel,prazo_padrao interval) data. dem_events append-only, one RPC per intent, same txn (activities pattern): criada, triada, atribuida, reatribuida, proxima_acao_definida, aguardando_terceiro, retorno_registrado, retorno_cobrado, concluida, reaberta, cancelada, proposta_agente.
- diário = view over dem_events grouped by day. Seams: ResponsavelResolver = assignment organ (subject_kind='demanda', strategy manual); on_event hook; level-4 periodic via routines organ.
- Fitness: verify_db_guards append-only probes; projection_reconcile situacao vs latest event.

## C. multi-agent grants (agents product)
- grants/registry.py:66 raises unless exactly one agent; key registry by (product, agent_key). Julia keeps social-wiring:lais-tools + JULIA_TOOLS_TOKEN_KEY (never rename). Fold criacao-tools (clients/social_wiring.py:29-31) as an entry for diretor-de-criacao keeping its scope. New process agents: social-wiring:processo-tools, secret social_wiring_tools_token:<agent_key>.
- SW sink julia_grant_sink.py:6-11: add api_key:agents:<agent_key> rows; Julia legacy rows untouched. Generic SW `POST /api/agentes/ferramentas/{nome}` — each tool declares frente+nivel, checked with require_front against agent af_principals row. New agent with no profile ⇒ no tools.

## D. outbox — seed L0 organ
- Built now (accept-with-rationale vs roadmap P5 trigger); portal_lead_forwards migration deferred: NOC-REMEDIATE[outbox-portal-forwards].
- obx_mensagens: org_id, destino, operacao, payload jsonb, idem_key unique, motivo, autor, origem_evento_ref, status(retido,pendente,entregue,falhou,morta,nao_suportado), tentativas, proxima_tentativa_em, ultimo_erro; obx_events.
- DeliveryHandler registry per destino; Vista handler in noctusai_lib/integrations/vista reusing atualizar_imovel (motivo + dated ObsVenda note, KB INTEGRATIONS/vista.md:1220) and enviar_lead.
- Data: op matrix imoveis/detalhes PUT, lead POST, fotos, clientes/detalhes PUT; cliente create + agenda = nao_suportado (cliente create is done via POST /lead — Vista creates the cliente from the lead; then link vista_cliente_links). Switch = existing per-org vista_escrita_ativa (OFF ⇒ retido). operacoes_permitidas empty default. nao_suportado ⇒ demand "lançar no Vista" on sistemas_controle. Agent-originated writes enqueued only after approvals is_approved.

## E. processo-base template (agents)
- Sibling of sdr-base on agente-base: works the queue, proposes, not customer-facing; Studio drafts via noctus.agents.content; local .md = agent_export.
- prontidao.py:304-318: expected tools from template-chain capability (processo-base adds {"fila"}), channel tools only for channel agents. Re-enable sem_modelo_pai only for chains rooted at processo-base; base_nao_validada stays off. Anti-slop into agente-base as draft.

## Not building yet
distribution rules/SLA values; real profile→front maps; aplicar mode for One; WhatsApp for process agents; agent auto-execution without approval; portal_lead_forwards migration; E2 event-sourcing; fleet-wide RLS retrofit; new org roles; base_nao_validada.

## Risks
service-role bypass (keeper + strict 401/403 tests per tool); lockout on aplicar (observar first); RESTRICTIVE policy cost (latency_report); shared contato@ login ⇒ actor attribution ambiguous.
