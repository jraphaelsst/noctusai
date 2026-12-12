# Auditoria de ciclos de produto: Core, Assistant e Social Wiring

> **Data:** 11/12/2026 · **Base:** branch `feat/business-model-v0` (= `origin/dev` em 11/12/2026). Os caminhos são relativos à raiz do repositório.
> **Pergunta do dono:** "hoje nenhum produto é realmente funcional de ponta a ponta". Este documento prova ou derruba a frase para cada jornada.
> **Método:**
> - Li as rotas, páginas, hooks e endpoints.
> - Rodei `python mcp/noctusai/cli.py --scan-wiring <produto>` nos 3 produtos. O resultado está no fim.
> - Reaproveitei os achados `NOC-2026-0xx` do registro `project-history/consultoria/2026-12/registro-de-achados-noctus.md` (branch `origin/feat/noctus-audit-2026-12`) e a spec `project-history/plans/noctus-gestao-propria/spec.md` (branch `origin/feat/noctus-self-management-spec`). Não refiz esses achados.
> - **Produção não foi consultada.** Todo valor de produção está marcado "não verificado".
>
> **Legenda:**
> - **fecha:** o caminho existe no código e se completa sem engenheiro.
> - **quebra:** existe, mas um elo falta ou falha.
> - **não existe:** não há código.
> - **não verificado:** não deu para conferir nesta rodada.

---

## Resposta curta

A frase do dono é **verdadeira para a jornada comercial completa**, e falsa para o uso diário de parte do Assistant.

- **Nenhum dos três produtos fecha o ciclo "visitante → cliente pagante → uso → renovação" sem intervenção manual.**
  - Os gateways estão desligados e em teste (`products/core/backend/migrations/050_billing_gateways.sql:399-404`).
  - As automações de cobrança estão desligadas (mesma migração, `billing_automations_enabled=false`).
  - Não existe preço semeado para Assistant nem SW: não há `INSERT` de `plan_prices` em nenhuma migração do core.
  - A conta grátis não abre produto nenhum (NOC-2026-006).
- **O que fecha de verdade:**
  - O núcleo de cobrança: a máquina de estados, os webhooks e a licença concedida e revogada. Está construído e correto, só não está ligado.
  - O trabalho diário do Assistant: Processos de venda e Leads, com o botão "Novo lead" já consertado.
- **O caminho realista para vender a uma imobiliária hoje é a venda assistida:**
  1. O admin cria plano e preço em Faturamento.
  2. Faz "onboard manual" da assinatura, o que concede a licença.
  3. Um engenheiro configura o resto (tokens SW, linha de config de Leads, Vista).

  Esse caminho fecha tecnicamente. Esbarra em CNPJ, suporte e configuração sem tela.

---

## 1 · Core, como casca da plataforma (o que todo cliente atravessa)

| # | Etapa | Status | Evidência | O que falta |
|---|---|---|---|---|
| 1a | Landing → cadastro | fecha | CTA do site vai a `/login?mode=signup` (`products/core/frontend/src/website/components/PricingCard.tsx:45`); `POST /api/auth/signup` (`products/core/backend/app/routers/auth.py:36-148`) | o e-mail é dado como confirmado sem verificação (`auth.py:84`, NOC-2026-014) |
| 1b | Cadastro → org criada | fecha | `org_provisioning.create_owned_org` + perfil `org_role=owner` (`auth.py:94-110`) | — |
| 1c | Org criada → acesso a produto | quebra | conta nova sem licença, cartões trancados (NOC-2026-006; `pages/Dashboard.tsx:104`) | decidir o que a conta grátis libera, ou trocar o CTA por "Fale com a gente" |
| 2a | Escolher plano | quebra | o site lê a tabela antiga `plans`, o app lê `plan_prices` (NOC-2026-010). Nenhuma migração semeia `plan_prices` para Assistant ou SW. O CTA do site não leva `plan_price_id`, então o `next_step: subscribe` (`auth.py:146-147`) nunca é acionado pelo site | uma fonte de preço só; preços reais por produto; CTA do site com o preço escolhido |
| 2b | Checkout | quebra (desligado) | `/pricing` → `POST /api/billing/subscribe` (`frontend/src/pages/Pricing.tsx:116-134`; `routers/billing.py:215`). Gateways `false` e modo `test` por padrão (`050_billing_gateways.sql:400-403`). Sem gateway, `start_checkout` responde 503 (`services/billing_subscriptions.py:288`) | CNPJ (NOC-2026-008), chaves live, ligar Stripe ou Asaas em Admin > Faturamento (NOC-2026-009) |
| 2c | Assinatura ativa → acesso | fecha (no código) | `apply_status` concede a licença nos estados `trial/active/past_due/grace` (`billing_subscriptions.py:50, 196-197`, `ensure_license` :205-225). O gate de licença do seed bloqueia toda chamada autenticada sem licença ativa, com 403 `org_sem_licenca` (`KNOWLEDGE-BASE/CONTEXT/PATTERNS/backend/tenancy-license-gate.md:9-12`; `seed/lib/backend/noctusai_lib/api/auth/effective_org.py:319`) | o plano precisa ter `product_id` (`050:66`), senão a licença não é concedida e só sai um aviso no log (`billing_subscriptions.py:208-213`) |
| 2d | Card "ganho" no funil → assinatura | não existe | `_on_ganho` devolve `{"ponte_financeira": "nao_implementada"}` (`products/core/backend/app/noc_funnel.py:123-131`, `NOC-REMEDIATE[core-funnel-ganho-bridge]`) | ponte ganho → link de pagamento ou assinatura manual |
| 2e | Venda assistida (admin) | fecha | `POST /api/admin/billing/subscriptions/manual`, com trial e licença (`routers/billing_admin.py:313`; `billing_subscriptions.py:427-483`); tela `pages/admin/billing/SubscriptionsSection.tsx:41` | é o caminho viável hoje; exige o admin |
| 3a | Primeiro uso (assistente) | quebra | `/onboarding` não tem link de lugar nenhum; "convidar" e "produtos" só gravam uma flag (NOC-2026-012) | ligar ou remover |
| 3b | Convidar usuários | quebra | `POST /api/team/invite` existe (`routers/team.py:185`), mas sem `RESEND_API_KEY` o e-mail só vai para o log (NOC-2026-014). Limite de usuários não aplicado (NOC-2026-013). Estado de produção não verificado | confirmar a chave em produção; alerta quando faltar |
| 4 | Uso diário (painel do cliente, equipe, marca, créditos) | fecha, com um buraco | rotas em `frontend/src/main.tsx:58-72`. O retorno da compra de créditos cai em rota inexistente (NOC-2026-011) | consertar o `success_url` |
| 5a | Renovação | fecha (código), desligada | webhooks Stripe e Asaas (`services/billing_webhooks.py:149-260, 286-356`). Renovação manual (`billing_subscriptions.py:486-501`) | ligar gateways e automações |
| 5b | Falha → past_due → grace → expired | fecha (código), desligada | varreduras `sweep_trials/period_end/past_due/grace` (`services/billing_automations.py:126-191`), mas `_guarded` não faz nada com `billing_automations_enabled=false` (`billing_automations.py:84-87`; `050:400`). **Com a chave desligada, um trial nunca vence e uma assinatura manual vencida nunca perde a licença** | ligar a chave depois de um teste em modo test |
| 5c | Cancelamento → acesso removido | quebra | pelo caminho novo (`cancel`, `billing_subscriptions.py:504-535` → `apply_status` → `revoke_subscription_licenses` :198-201): fecha. Ver os dois problemas abaixo | migrar `/cancel` para `billing_subscriptions.cancel` e dar ao cliente um botão de cancelar que funcione nos dois gateways |
| 6 | Suporte | não existe | existe um órgão de chat de ajuda no seed (`HelpChatBubble`, `seed/framework/frontend/src/layout.tsx:245-256, 633`; tabelas `core/backend/migrations/069_help_chat_conversas.sql`), mas **nenhum dos três produtos passa `helpChat`**: grep sem resultado em core, assistant e social-wiring. Não há canal nem fila (NOC-2026-005, NOC-2026-017) | ligar o `helpChat` do seed + definir o canal humano |
| 7a | Eventos de ciclo de vida | quebra | cadastro: só uma linha em `audit_logs` (`auth.py:125-132`, NOC-2026-040). Webhooks: caixa de entrada `payment_events` (`050:204`). **Mudanças de status da assinatura não gravam evento**: `apply_status` faz `UPDATE` em `subscriptions` + `logger.info` (`billing_subscriptions.py:186-193`). Licença: sem tabela de eventos encontrada. Funil: grava histórico (`noc_funnel.py:133-140`) | tabela de eventos `subscription_eventos` / `license_eventos` na mesma transação (regra EOA) |
| 7b | KPI que o dono vê | quebra | MRR calculado, não recebido (NOC-2026-038); zero quando a chamada falha (NOC-2026-018); funil cadastro → ativação não medido (NOC-2026-040) | ver a seção 2 |

**Os dois problemas do cancelamento (etapa 5c):**

1. O endpoint do cliente `POST /api/billing/cancel` usa o serviço legado `billing_service.cancel_subscription` (`routers/billing.py:396-419` → `services/billing_service.py:151-191`).
   - Ele procura só `status='active'` e cancela só no Stripe.
   - Com `at_period_end=False`, escreve `status='canceled'` direto, sem passar por `apply_status`. **A licença não é revogada.**
2. A tela `BillingSettings.tsx` não tem botão de cancelar, só "Gerenciar Pagamento", que abre o portal Stripe (`pages/BillingSettings.tsx:92-97, 243`). **Cliente Asaas não tem como cancelar sozinho.**

**Veredito Core (casca): não vendável em autosserviço.** Vendável em venda assistida com **3 correções**: CNPJ e chaves live, cancelamento pelo caminho novo, suporte mínimo.

---

## 2 · Core como painel da própria Noctus

A referência é a spec de gestão própria (§2 da spec: 14 funções provadas, 24 parciais, 7 faltando). Abaixo, só o que o dono pediu.

| Área | Status | Evidência | O que falta |
|---|---|---|---|
| Dinheiro: receita | quebra | MRR reconstruído a partir de assinaturas, meses de 30 dias (`routers/analytics.py:91-146`, NOC-2026-038). Pagamentos reais em `billing_payments` (Faturamento > Pagamentos) | receita recebida por mês e por produto |
| Dinheiro: custos | quebra | IA e armazenamento em `cost_ledger`; infra fixa (VPS, Supabase, WAHA) não registrada (NOC-2026-033); custo Anthropic coletado sem tela (NOC-2026-034); tela Uso mistura telemetria de dev (NOC-2026-041) | recorrências de infra no financeiro |
| Dinheiro: livros, DRE | não existe (dados) | órgão financeiro montado em `main.py:87-97` com o comentário "Nothing feeds it yet" (`NOC-REMEDIATE[core-finance-billing-bridge]`); tela Financeiro vazia com marcador cru (NOC-2026-019) | ponte cobrança → financeiro; org real "NoctusAI" (spec P0) |
| Assinaturas | fecha | `/admin/subs` e Faturamento > Assinaturas (`admin/navConfig.ts:28-31`; `routers/billing_admin.py:293-368`); duplicado em duas telas (NOC-2026-019) | unificar |
| Produtos e acessos | fecha | `/admin/products`, `/admin/orgs`, `/admin/users`, licenças (`navConfig.ts:13-14, 28`) | — |
| Saúde por produto | quebra | `/admin/operacao`, `/admin/fleet`; erros não coletados (NOC-2026-035); lentidão só por CLI (NOC-2026-036); `product_usage` não grava para produtos ativos (NOC-2026-037) | coleta de erros e latência por produto |
| Funil de vendas | quebra | `/admin/funil` funciona sobre `website_leads`, mas com org inventada `NOC_FUNNEL_ORG_ID` (`noc_funnel.py:56`); o ganho não gera nada (2d); o lead não gera e-mail (NOC-2026-015) | org real + ponte do ganho |
| KPIs | não existe | sem painel de KPIs nem camada de agregados (NOC-2026-032, NOC-2026-039; spec §2.6 itens 32 e 34) | agregados diários + uma tela |

**Veredito do painel Noctus:** serve para **operar a plataforma** (orgs, licenças, assinaturas, produtos). **Não serve para gerir a empresa** (dinheiro, KPIs). Para isso precisa da spec P0+P1.

---

## 3 · Assistant (Processos de venda + Leads + WhatsApp)

O backend de Processos e Leads do Assistant é um intermediário que repassa para o social-wiring (`products/assistant/backend/.../processos_router.py:63`, `pre_venda_router.py:41`).

| # | Etapa | Status | Evidência | O que falta |
|---|---|---|---|---|
| 1 | Aquisição | quebra | depende do Core (seção 1). Produto semeado em `core/backend/migrations/119_seed_assistant_product.sql:12`, sem plano nem preço | plano + preço do Assistant |
| 2 | Compra | quebra | como 1/2a-2c; a licença da One foi feita por SQL, sem auditoria (NOC-2026-022) | venda assistida pelo admin (2e) |
| 3a | Primeiro uso | quebra | não há assistente de primeiro uso; o Painel só aponta para `/conexao` (`frontend/src/pages/Dashboard.tsx:4-24`) | checklist de ativação |
| 3b | Ligar Leads | quebra (exige engenheiro) | o módulo fica OFF até existir uma linha em `pre_venda_config` (SW `migrations/407:195`; SW `service.py:153,159`); a aba Configurações > Leads não tem o botão de ligar e não salva sem config prévia (`configuracoes/api.ts:87-88`; `LeadsConfig.tsx:100`) (NOC-2026-024) | botão "ligar módulo" |
| 3c | Ligar Processos | quebra (exige engenheiro) | um token de plataforma SW serve **uma** org (SW `assertion.py:115-118`); credenciais `assistant_sw_*` em variável de ambiente (`processos/client.py:182`) | token por org, emitido pelo Core |
| 3d | Importar dados | não existe | nenhum fluxo de importação (CSV, Vista) no frontend; leads só à mão (`leads/novoLead.ts`) | importar leads (CSV ou Vista via SW) |
| 3e | Convidar equipe | fecha | `Equipe.tsx:8` (seed TeamPage) + `AcceptInvite` (`App.tsx:163`); remover membro é ação do Core; e-mail depende do Resend (NOC-2026-014) | — |
| 3f | WhatsApp e Google | fecha | pareamento por QR (`Conexao.tsx:22,34`), Google (`google_router.py:88-243`) | — |
| 4a | Processos (8 abas, ficha, nova proposta) | fecha | lista `processos/api.ts:82` → SW `processos/router.py:183`; criar `hooks.ts:183` → SW `:195`; comandos `hooks.ts:122`; arquivar `ArquivarCaso.tsx:30`. SW tem placeholders 501 para exportar a pasta, apontamentos da minuta e apagar documento (SW `processos/router.py:407-430`), que o frontend não chama | exportar a pasta e apagar documento; nunca testado ao vivo da assinatura em diante (NOC-2026-023) |
| 4b | Leads (tarefas, todos, painel, encerrados, ficha) | fecha | `leads/api.ts:29,32` → SW `pre_venda/router.py:117,126`. **"Novo lead" consertado:** botão em `leads/components/NovoLead.tsx:149` → `POST /api/pre-venda/leads` (`novoLead.ts:39`) → SW `@router.post("/leads")` (`pre_venda/router.py:98`), commit `1c47ef6bf` | o menu usa emprestada a linha `status_pagina` de "processos" (`App.tsx:59-67`, NOC-2026-024) |
| 4c | Conversas | fecha | seed WhatsAppInbox (`Conversas.tsx:70-77`); só para admin (`:40`) | — |
| 4d | Painel (`/painel`) | quebra | texto fixo, sem dado (`Dashboard.tsx:4-24`) | números reais ou tirar do menu |
| 4e | Avaliação | fecha | ferramenta interna de rotular respostas da IA (`avaliacao/hooks.ts:75-108`); não é recurso para o cliente | esconder do cliente |
| 4f | Botões mortos | nenhum encontrado | varredura de onClick vazio, só toast, TODO e rota inexistente: zero | — |
| 5 | Pagamento ao longo do tempo | quebra | herda o Core (5a-5c): gate de licença por construção, mas automações desligadas e cancelamento legado sem revogar a licença | como no Core |
| 6 | Suporte | não existe | "Avise o suporte" só em mensagens de erro, sem canal (`processos/errors.ts:38,75`; `pre_venda_router.py:65`); sem `helpChat` | ligar o `helpChat` do seed |
| 7a | Eventos | fecha | Processos e Leads são projeções de um log de eventos (SW `397:16`; `407:17-18`); `intake_messages_eventos` (`assistant/backend/migrations/015:102`), `whatsapp_line_events` (`020:14`), `respostas_eventos` (`021:19`) | — |
| 7b | KPI | fecha (por módulo) | Processos > Painel lê `/metricas` (`Painel.tsx:3,10` → SW `router.py:175`); Leads > Painel lê `/numeros` (`PainelLeads.tsx:62` → SW `:111`) | não há visão do produto inteiro |

**Veredito Assistant:**
- **O uso diário fecha.** É o produto mais perto de vendável, e o único com prova de que uma pessoa faz o trabalho na tela (NOC-2026-028).
- **Não é vendável hoje.** Fica vendável com **4 correções**:
  1. Token SW por org, mais ligar Leads pela tela.
  2. Plano e preço do Assistant, mais venda assistida.
  3. Suporte mínimo.
  4. O teste ao vivo de Processos da assinatura em diante (NOC-2026-023).

---

## 4 · Social Wiring (imobiliário: imóveis, Vista, WhatsApp/Julia, CoreStudio, Meta Ads)

Caminhos relativos a `products/social-wiring/`, salvo indicação. O `status_pagina` é o **último valor gravado pelas migrações**; o de produção não foi verificado.

**Como o menu esconde páginas:**
- A regra só esconde o item do menu. A rota abre por URL direta.
- Página sem linha em `status_pagina` some para todos (`seed/lib/frontend/src/page-status.ts:82`).
- Página em `desenvolvimento` aparece para owner, admin e dev **da própria org** (`page-status.ts:84`; `seed/lib/frontend/src/roles.ts:59`). Ou seja, o dono da imobiliária vê as telas em desenvolvimento.

| # | Etapa | Status | Evidência | O que falta |
|---|---|---|---|---|
| 1 | Aquisição | quebra | depende do Core; o site vende SW e "Agentes" como Disponível sem prova (NOC-2026-001, NOC-2026-002) | ajustar o texto |
| 2 | Compra | quebra | como Core 2a-2c; sem plano nem preço semeado | plano + preço do SW |
| 3a | Configuração inicial | quebra (exige engenheiro) | 10 configurações sem tela (`mcp/noctusai/tests/config_sem_tela_baseline.json:5-14`), por exemplo `PUT /api/leads/vista-clientes/config`, `/api/leads/ad-intake/config`, `/api/notificacoes/envio/config`, `/api/julia/onboarding/orgs/{}/configuracoes/{}`, `/api/meta/ads/meetings/config` (NOC-2026-022) | telas para as 10 |
| 3b | Vista: imóveis | quebra | credenciais têm tela, só para admin (`VistaCard`, `frontend/src/pages/Settings.tsx:1328`; `backend/app/routers/integracao_vista_router.py:38,91-133`). A importação sai de `/imoveis` (`pages/Imoveis.tsx:172`; `hooks/useImoveis.ts:387`), **que está em `desenvolvimento` desde a migração 040:198** | promover Imóveis |
| 3c | Vista: clientes | quebra (só por engenheiro) | `modules/leads/routers/vista_clientes.py:56,106-112` não tem nenhuma chamada do frontend; roda só pela ferramenta MCP `noctus.sw.vista_clientes_sync` | tela "importar clientes do Vista" |
| 3d | WhatsApp | quebra | o pareamento por QR existe (`pages/julia/WhatsAppWorkspace.tsx:11`). Mas **criar a linha** exige `require_platform_admin` (`backend/app/routers/whatsapp_connections_router.py:365-368`). O botão "Nova conexão" aparece para todos (`components/MarcaModal.tsx:983-989`) e o usuário da imobiliária recebe 403 | criação de linha pelo admin da org, ou esconder o botão + processo assistido |
| 3e | Meta | fecha (com ressalva) | OAuth pelo MarcaModal (`components/MarcaModal.tsx:144,666`); escrever depende do App Review da Meta (`pages/meta/AppReviewNotice.tsx`) | App Review |
| 3f | Convidar usuários | fecha | seed TeamPage em `/equipe` (`pages/Equipe.tsx:8`); e-mail depende do Resend (NOC-2026-014) | — |
| 4a | Painel, Leads, Funil, Processos, Agendamentos, Campanhas, ROI por portal | fecha | `GET /api/painel` (`backend/app/routers/painel_router.py:48,90`); leads com `POST /api/leads`; funil `FunilVendas.tsx:128`; `status_pagina` producao (001:1313, 026:13, 034:333-334, 084:28, 311:15,18) | — |
| 4b | **Clientes** (`/clientes`) | quebra (some para todos) | a migração 046:202-206 renomeou `clientes`→`marcas` e nenhuma migração recolocou `clientes` | linha `status_pagina` |
| 4c | **Agenda** (`/agenda`) | quebra (some para todos) | sem linha em nenhuma migração; botão WhatsApp sempre desativado (`pages/agenda/Agenda.tsx:22-33`) | linha + ligar o botão |
| 4d | **Imóveis** (`/imoveis`) | quebra | página central do imobiliário em `desenvolvimento` (040:198); "Editar" só mostra um aviso (`components/imovel/EditPlaceholderButton.tsx:34`, usado em `pages/Imoveis.tsx:425`) porque o Vista não tem rota de escrita | promover; deixar claro que a edição é no Vista |
| 4e | Julia (22 itens), Atendimento (Monitor, Blocos, Supervisão) | fecha (tela) | `julia_*_router.py` (ex.: `julia_painel_router.py:18`); "Conhecimento" e "Perguntas" só redirecionam para `/julia/agente` (`pages/julia/Conhecimento.tsx:5`, `Perguntas.tsx:5`). **Na operação:** 0 contatos do agente contra 490 leads em 30 dias (NOC-2026-001, NOC-2026-020) | tirar os 2 itens duplicados; provar atendimento real |
| 4f | Condomínios, Permutas, Financeiro, Certidões, Matrículas, Agentes financeiros, E-mail, Meta, YouTube, Configurações, Equipe, Custos | fecha | `status_pagina` producao (265:211, 101:499, 261:13, 091:207, 092:158, 100:290, 085:38-44, 035:26-29) | — |
| 4g | CoreStudio (principal) e Edição de fotos | fecha | producao (257:31-46, 241:551-552, 141:40-43); Biblioteca e Treinamentos em `desenvolvimento` (229:868-871), vídeo da aula é placeholder (`pages/geracao/Treinamentos.tsx:116`) | — |
| 4h | ImobShotAI | quebra parcial | "Criar vídeo" desativado (`pages/imobshotai/FotosNovo.tsx:414`); `/imobshotai/video/novo` só diz "em breve" (`pages/imobshotai/VideoNovo.tsx:18`) | — |
| 4i | Conversas Adm/Jurídico/Marketing, SIMEC, n8n | em desenvolvimento | `desenvolvimento` (381:510-512, 284:188, 039:23) | — |
| 4j | Rotas inexistentes | nenhuma | todo `navigate`/`to=` existe em `App.tsx`; scan estático 0 achados (110 caminhos dinâmicos fora) | — |
| 4k | Acesso | quebra | 233 achados de nível de acesso abertos; grave em `record_access_participantes` (NOC-2026-026, NOC-2026-027) | corrigir os graves antes do 1º cliente externo |
| 5 | Pagamento ao longo do tempo | fecha (gate) / quebra (Core) | gate por construção: `make_get_current_user` (`backend/app/dependencies.py:100`) → `enforce_license_for_user` (`seed/lib/backend/noctusai_lib/api/auth/__init__.py:337-362`) → 403 `org_sem_licenca` (`seed/lib/backend/noctusai_lib/domain/licensing.py:355-374`). Cache positivo de até 60 s (`licensing.py:56`). Licenças manuais ou legadas nunca são revogadas por esse caminho. Herda os furos do Core 5b/5c | como no Core |
| 6 | Suporte | não existe | `createProductLayout` sem `helpChat` (`frontend/src/App.tsx:172-184`); único caminho é "falar com o suporte" em certidões PCEN (`components/card/certidoes/PcenCiencia.tsx:10`) | ligar o `helpChat` |
| 7a | Eventos | fecha em parte | pré-venda event-sourced (`modules/pre_venda/catalogo.py:11`; migração 394); processo de venda (`modules/processos/repo.py:27`, 413:16, 397:148); funil `pipeline_movimentos` (034:159); imóvel (349:46, 262:34, 228:115); Julia/WhatsApp (267:129, 381:138). **Lead geral sem tabela de ciclo de vida**: só os inboxes de portal (051:57, 052:51) | `lead_eventos` |
| 7b | KPI | fecha | Painel `/api/painel`, Julia Painel e Relatórios (`julia_painel_router.py:26`, `julia_relatorios_router.py:22`), ROI por portal, Custos, painéis de E-mail, Edição de fotos e CoreStudio. Meta CAPI nunca ativado (NOC-2026-020) | — |

**Veredito Social Wiring:**
- **O uso diário fecha na maior parte.** Cerca de 80% das páginas do menu mostram dados reais e têm o próprio CRUD.
- **Não é vendável hoje.** Quebra exatamente onde a imobiliária começa:
  - Imóveis está em desenvolvimento.
  - Clientes e Agenda somem do menu.
  - O Vista de clientes só roda por engenheiro.
  - A linha de WhatsApp só é criada pelo admin da plataforma.
  - O agente SDR não tem atendimento real medido.
- Fica vendável com **6 correções**: as 3 do Core (1, 3, 7), mais 9, 12 e 13 da lista abaixo.

---

## 5 · O que fecha o ciclo: o menor conjunto para vender a uma imobiliária pagante

Ordenado por desbloqueio. Tamanho: **P** = horas a 1 dia · **M** = dias · **G** = semanas. Tudo a partir da evidência acima.

| # | Construção | Fecha | Tamanho | Por quê |
|---|---|---|---|---|
| 1 | **CNPJ + chaves live + gateway ligado** (Asaas para Pix/boleto) e um teste ponta a ponta em modo test antes | Core 2b, todos | M (fora do código; NOC-2026-008/009) | sem isso não se recebe |
| 2 | **Plano + preço reais por produto** (Assistant, SW) com `product_id`, numa fonte só (site lê `plan_prices`) | Core 2a/2c | P–M | sem `product_id` a licença não é concedida (`billing_subscriptions.py:208`); NOC-2026-010 |
| 3 | **Cancelamento pelo caminho novo**: `/api/billing/cancel` → `billing_subscriptions.cancel`, mais botão na `BillingSettings` para os dois gateways | Core 5c | P | hoje o cancelamento imediato não revoga a licença |
| 4 | **Ligar `billing_automations_enabled`** depois de um teste com trial e período vencido | Core 5b | P | sem a chave a assinatura manual vencida mantém o acesso para sempre |
| 5 | **Token SW por org, emitido pelo Core**, no lugar das variáveis de ambiente do Assistant | Assistant 3c | M | hoje cada cliente de Processos exige engenheiro e só uma org funciona |
| 6 | **Botão "ligar módulo" para Leads + linha `status_pagina` própria** | Assistant 3b, 4b | P | NOC-2026-024 |
| 7 | **Suporte mínimo**: montar o `helpChat` do seed nos 3 produtos + um canal humano com responsável | todos, 6 | P (ligar) + decisão do dono | o órgão existe, não está montado; NOC-2026-005/017 |
| 8 | **Eventos de assinatura e licença** (`subscription_eventos`, `license_eventos` na mesma transação) + cadastro e ativação como eventos | Core 7a/7b | M | regra EOA; base para MRR recebido e churn reais (NOC-2026-038/040) |
| 9 | **Telas para as configurações sem tela do SW**, a começar por "importar clientes do Vista" + criação da linha WhatsApp pelo admin da org | SW 3a/3c/3d | M–G | NOC-2026-022; `vista_clientes.py` sem frontend; `whatsapp_connections_router.py:365-368` |
| 10 | **Ponte "ganho" do funil → assinatura manual ou link de pagamento** | Core 2d, painel | P–M | `noc_funnel.py:123-131` |
| 11 | Teste ao vivo de Processos da assinatura em diante | Assistant 4a | M | NOC-2026-023 |
| 12 | **Promover Imóveis + recolocar `clientes` e `agenda` em `status_pagina`** (3 linhas de migração + a decisão de que a edição é no Vista) | SW 4b/4c/4d | P | as páginas centrais do imobiliário estão escondidas |
| 13 | Corrigir os achados de acesso graves do SW (`record_access_participantes`) | SW 4k | M | NOC-2026-026/027 |

**Os menores conjuntos por produto:**

- **Assistant vendável (venda assistida):** 1, 2, 3, 4, 5, 6, 7 e 11.
- **SW vendável:** 1, 2, 3, 4, 7 + 9, 12 e 13.
- **Painel da Noctus útil para gerir:** 8 + 10 + spec P0/P1 (org real "NoctusAI" + ponte cobrança → financeiro).

---

## 6 · Veredito por produto

| Produto | Vendável hoje? | Resumo |
|---|---|---|
| Core (casca) | **Não.** Com **3 correções** (1, 3, 7) em venda assistida | a máquina de cobrança está certa e desligada; autosserviço quebra na conta grátis e no preço |
| Core (painel Noctus) | (uso interno) **opera a plataforma, não gere a empresa** | dinheiro e KPIs faltam (spec P0–P1, NOC-2026-032..041) |
| Assistant | **Não.** Com **4 correções** (5+6, 2, 7, 11), sobre o Core corrigido | o trabalho diário fecha; a ativação exige engenheiro |
| Social Wiring | **Não.** Com **6 correções** (1, 3, 7, 9, 12, 13) | uso diário fecha em ~80%; o começo da imobiliária (Imóveis, Clientes, Agenda, Vista clientes, linha WhatsApp) quebra |

---

## Anexo: scan de ligação (`--scan-wiring`, 11/12/2026)

| Produto | Achados | Chamadas do frontend | Rotas do backend | Caminhos dinâmicos não verificados |
|---|---|---|---|---|
| core | 0 | 92 | 2114 | 1 |
| assistant | 0 | 4 | 458 | 1 |
| social-wiring | 0 | 92 | 26696 | 110 |

O scan estático só prova que as chamadas apontam para rotas que existem. Ele não prova dados reais nem o CRUD por página. Além disso:

- No Assistant ele vê só 4 chamadas, porque o produto usa hooks dos órgãos do seed.
- Os números iguais de core e SW (92) sugerem que o scan conta uma biblioteca compartilhada.

Leia esses números como limite inferior, não como prova de ligação.
