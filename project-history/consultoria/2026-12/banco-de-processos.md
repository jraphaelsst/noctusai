# Banco de processos da NoctusAI — versão 1 (10/12/2026)

> Primeira versão do catálogo de processos internos da NoctusAI (canon do consultor de ERP, §2.2 Fase 1: catálogo hierárquico e numerado). Feito pelo agente `consultor-de-erp` na auditoria de 12/2026, só sobre os produtos ativos (core, assistant, social-wiring, agents).
>
> **Como ler.** Cada processo tem: o que é, como é feito hoje, onde vive (ferramenta, arquivo ou tela), quem cuida e as lacunas.
> - **[E] evidenciado** quer dizer que o caminho citado existe no repositório (branch `dev`, 10/12/2026).
> - **[I] inferido** quer dizer dedução sem prova direta. Vira pergunta ao dono.
>
> Caminhos são relativos à raiz do repositório.
>
> **Leitura geral.** Os processos de **engenharia** (entregar, criar produto, criar agente, segurança, conhecimento) estão escritos, têm ferramenta e geram dado. Os processos de **negócio** (vender, cobrar, dar suporte, contratar) têm sistema construído, mas não têm procedimento, responsável nem dado. A razão é registrada: em 07/11/2026 a empresa ainda não tinha CNPJ, clientes nem contador (agente `accountant`) [E]. Essa assimetria é o achado central desta versão (NOC-2026-001 e seguintes no registro de achados).

## Mapa (nível 1 → nível 2)

| Nº | Área | Processo | Maturidade |
|---|---|---|---|
| 1 | Vender | 1.1 Captar lead pelo site · 1.2 Conduzir o funil NOC · 1.3 Proposta e contrato com o cliente | sistema sem procedimento |
| 2 | Entregar ao cliente | 2.1 Cadastrar o cliente (org, usuários, licenças) · 2.2 Descoberta na operação · 2.3 Implantação · 2.4 Adoção e treino | parcial |
| 3 | Atender | 3.1 Suporte ao cliente · 3.2 Incidentes de produção | 3.1 inexistente; 3.2 maduro |
| 4 | Cobrar e controlar dinheiro | 4.1 Assinaturas e créditos · 4.2 Nota fiscal · 4.3 Livros da própria Noctus · 4.4 Custos | sistema sem uso |
| 5 | Construir e entregar software | 5.1 Entregar em produção (release/deploy) · 5.2 Criar produto · 5.3 Criar agente de IA | maduro |
| 6 | Conteúdo e marketing | 6.1 Conteúdo para clientes (vídeo, CoreStudio) · 6.2 Marketing da própria Noctus | 6.1 maduro; 6.2 inexistente |
| 7 | Conformidade | 7.1 Segurança · 7.2 LGPD e jurídico | 7.1 maduro; 7.2 parcial |
| 8 | Gestão | 8.1 Rotina diária do dono · 8.2 Decisões · 8.3 Captura de conhecimento | maduro |
| 9 | Pessoas | 9.1 Contratar · 9.2 Treinar | inexistente |

---

## 1. Vender

### 1.1 Captar lead pelo site
- **O que é:** o visitante de noctusai.com deixa nome e WhatsApp, ou entra na lista de espera.
- **Como é feito hoje:**
  - O formulário chama `POST /api/website/leads`, que grava em `website_leads` [E: `products/core/backend/app/routers/website_public.py:111`].
  - Em segundo plano, os admins da org da plataforma recebem um aviso dentro do app. **Não sai e-mail** [E: `products/core/backend/app/services/website_lead_fanout.py:1-8`].
  - Avisos por WhatsApp e webhook existem como configuração, vazia por padrão [E: `products/core/backend/app/config.py:124-133`].
- **Onde vive:** site em `products/core/frontend/src/website/`; tela `/admin/website` (leads).
- **Dado:** `website_events` (cliques de CTA, WhatsApp, envio de brief, lista de espera), só depois que o visitante aceita os cookies de medição [E: migração core 052:146].
- **Quem cuida:** o dono [I].
- **Lacunas:**
  - Sem tempo-alvo de primeira resposta.
  - Sem alerta fora do app.
  - O site promete "uma pessoa responde pelo WhatsApp em horário comercial" [E: `website/pages/Home.tsx:134`], mas o número de WhatsApp está nulo por padrão [E: `website/content/defaults.ts:31`].

### 1.2 Conduzir o funil NOC
- **O que é:** levar o lead de novo → contatado → qualificado → proposta → ganho.
- **Como é feito hoje:**
  - Quadro em `/admin/funil` sobre as próprias linhas de `website_leads`.
  - A etapa "qualificado" exige um responsável nomeado.
  - Existe a ação "ganhar", e a oferta tem as colunas `valor_unico` e `valor_mensal` [E: `products/core/backend/app/noc_funnel.py:118-119`; `products/core/backend/migrations/107_noc_funnel.sql`; `projects/noc-funnel/CONTRACT.md`].
- **Dado:** `pipeline_movimentos`, só acrescentado [E: migração 107:71].
- **Quem cuida:** o dono [I].
- **Lacunas:**
  - O card ganho não vira assinatura nem recebível [E: `NOC-REMEDIATE[core-funnel-ganho-bridge]`].
  - O hub de notas, etiquetas e checklist do card não está ligado [E: `NOC-REMEDIATE[core-funnel-card-hub]`; `noc_funnel.py:19-21`].
  - Não existe roteiro de venda, critério de qualificação escrito nem cadência de contato [E: não encontrado].

### 1.3 Proposta e contrato com o cliente da Noctus
- **O que é:** proposta comercial, preço e contrato de prestação de serviço da Noctus com o cliente.
- **Como é feito hoje:** **não encontrado.** O que existe de contrato no repositório é o contrato de compra e venda de imóveis da One (social-wiring), não o contrato da Noctus com os clientes dela [E: busca em `project-history/` e `.claude/skills/`].
- **Lacunas:**
  - Sem modelo de proposta.
  - Sem contrato de serviço.
  - Sem tabela de preço do serviço "Diagnóstico → Implantação → Operação". Os preços que existem são de assinatura de produto, em duas fontes diferentes (ver 4.1).
  - O agente `legal-advisor` tem o canon de contratos (`KNOWLEDGE-BASE/CONTEXT/PATTERNS/legal/contracts-br.md`), mas nenhum modelo foi pedido [E].

## 2. Entregar ao cliente

### 2.1 Cadastrar o cliente (org, usuários, licenças)
- **O que é:** o cliente cria a conta, a organização e a equipe, e passa a ter acesso aos produtos.
- **Como é feito hoje:**
  - **Autocadastro:** `POST /api/auth/signup` cria o usuário e a organização (o usuário vira dono) e manda e-mail de boas-vindas. O e-mail é dado como confirmado sem verificação [E: `products/core/backend/app/routers/auth.py:36,84`].
  - **Convites:** são reais, com acesso por produto [E: `routers/team.py:185,678`]. Sem a chave do provedor de e-mail, o convite só vai para o log [E: `services/email_service.py:27-29`].
  - **Licença:** só vem de assinatura ativa ou em teste, de um admin, ou de conta de teste [E: `services/billing_subscriptions.py:50,197-205`].
  - **Caminho real hoje:** o admin cadastra à mão em "Onboarding manual" [E: `products/core/frontend/src/pages/admin/billing/SubscriptionsSection.tsx:161`].
  - **Em qual produto trabalhamos:** depende da chave do dono no catálogo (`ativo` + `deploy_scope`) [E: `KNOWLEDGE-BASE/CONTEXT/PATTERNS/architect/product-working-scope.md`].
  - **Novo produto para um cliente:** o passo 6 da skill `noc-new-product` registra org, licença e perfil [E].
- **Dado:** a criação de conta vai para `audit_logs` (`action='signup'`) [E: `auth.py:128-132`]. Não há tabela de eventos de cadastro e ativação.
- **Quem cuida:** o dono (admin) [I].
- **Lacunas:**
  - O assistente `/onboarding` não tem link de nenhum lugar, e o servidor ignora os passos de convite e de produto (NOC-2026-004).
  - O limite de usuários do plano não é aplicado [E: `services/entitlements.py:43`, nunca chamado no fluxo de convite].
  - Não existe roteiro de cadastro de ponta a ponta.

### 2.2 Descoberta na operação do cliente
- **O que é:** entender como a equipe do cliente trabalha antes de mudar qualquer coisa.
- **Como é feito hoje:**
  - Skill `noc-operation-discovery` (em teste, v0 de 10/12/2026) e padrão `KNOWLEDGE-BASE/CONTEXT/PATTERNS/product/operation-discovery.md` [E].
  - Passos: autorização; mapa AS-IS, lista de valor e perguntas (em `~/.noctusai/private/discovery/`, fora do git); conjunto rotulado; `product-manager` e `product-architect`; menor fatia; kit de adoção.
  - Na One existe o checklist de entrevista do cliente imobiliário [E: `products/agents/projects/onboarding/CHECKLIST.md`, espelhado em `products/agents/backend/app/onboarding/checklist.py`].
- **Aplicado:** uma vez (piloto One, 10/12/2026) [E: §7 do padrão].
- **Lacunas:** sem medida de duração nem de resultado da descoberta.

### 2.3 Implantação
- **O que é:** levar o cliente de "conta criada" a "processo rodando na plataforma".
- **Como é feito hoje:**
  - Método do agente `consultor-de-erp` (fases 0–8) e do agente `implantador` (pessoas e adoção). Os dois são novos, de 10/12/2026, e estavam em branch própria ainda não integrada a `dev` no dia desta auditoria [E: `.claude/worktrees/consultor-de-erp-agent/`].
  - Única implantação real: a One, feita pelo dono com o time de engenharia, módulo a módulo. Exemplo: "Processos de venda", com o teste ao vivo de 35 casos em 07/12/2026 [E: `project-history/one-processos-venda/RESULTADOS-LIVE-2026-12-07.md`].
- **Lacunas:**
  - Sem checklist de go-live.
  - Sem plano de migração de dados reutilizável.
  - Sem linha de base medida antes de cada implantação.

### 2.4 Adoção e treino do cliente
- **O que é:** fazer a equipe do cliente usar de fato.
- **Como é feito hoje:** kit de adoção citado na skill de descoberta; dono do processo: o agente `implantador` [E].
- **Lacunas:** sem material de treino por papel nem ajuda dentro do produto; nenhuma medida de adoção (usuários ativos por semana) aparece em tela [I, a confirmar com o inventário do painel].

## 3. Atender

### 3.1 Suporte ao cliente
- **O que é:** o cliente pede ajuda ou reporta um problema.
- **Como é feito hoje:** **não encontrado.**
  - Não existe canal, fila nem chamado em core [E: busca em `products/core`].
  - O painel do cliente promete "suporte prioritário" nos planos pagos [E: `products/core/frontend/src/pages/Dashboard.tsx:201`].
- **Lacunas:** tudo (NOC-2026-006).

### 3.2 Incidentes de produção
- **O que é:** detectar e resolver falhas em produção.
- **Como é feito hoje:**
  - Vigia a cada 10 minutos [E: `.github/workflows/prod-watchdog.yml`, `mcp/noctusai/tools/noctus/dev/prod_watchdog.py`].
  - Método ITIL-lite em que o dono é o comandante do incidente e o `ops-steward` declara o incidente [E: `KNOWLEDGE-BASE/CONTEXT/PATTERNS/devops/ops-craft-canon.md`].
  - Avisos ao dono [E: `notify.py`, `/api/admin/notifications`].
  - O agente vigia `platform_watch` está pronto, mas DESLIGADO [E: `project-history/decisions/2026-12/platform-watch-pilot.md`].
- **Lacunas:** sem registro de incidentes e pós-mortems; sem registro do que foi feito com cada alerta.

## 4. Cobrar e controlar dinheiro

### 4.1 Assinaturas e créditos
- **O que é:** cobrar o cliente pelo uso dos produtos.
- **Como é feito hoje:**
  - Stripe e Asaas estão construídos: assinatura, webhook assinado em `payment_events`, portal, cancelamento e faturas [E: `products/core/backend/app/routers/billing.py:100,136,215,373,396,425`].
  - Créditos pré-pagos por PIX, boleto ou cartão [E: `routers/credits.py:54-107`; migração 093], com débito a cada minuto [E: job `core_credits_debit`].
  - **Tudo começa desligado e em modo de teste** [E: `products/core/backend/migrations/050_billing_gateways.sql:399-404`].
  - Se o modo real está ligado em produção não foi verificado (fica no banco).
- **Lacunas:**
  - Duas fontes de preço: o site lê `plans` e o app lê `plan_prices` (NOC-2026-009).
  - Após comprar créditos, o cliente volta para uma página que não existe (NOC-2026-008).
  - Sem régua de cobrança nem tratamento de inadimplência [E: não encontrado].

### 4.2 Nota fiscal
- **Como é feito hoje:** existe um órgão de NFS-e testado só no ambiente de teste do provedor [E: `KNOWLEDGE-BASE/CONTEXT/INTEGRATIONS/invoices.md`]. A Noctus não emite notas, pois não tem CNPJ [E: registro do `accountant`].
- **Lacuna:** depende de abrir o CNPJ (NOC-2026-003).

### 4.3 Livros da própria Noctus
- **Como é feito hoje:** a tela `/admin/financeiro` está vazia [E: `products/core/frontend/src/pages/admin/AdminFinanceiro.tsx:8`]. A assinatura não chega aos livros [E: `NOC-REMEDIATE[core-finance-billing-bridge]`, que a própria tela mostra como texto em `FinanceiroLigacoes.tsx:12`]. O método de DRE e de métricas SaaS existe [E: padrões `dre-structure.md`, `managerial-and-saas-metrics.md`].
- **Lacunas:** sem DRE, sem fluxo de caixa e sem contador. Itens que exigem contador por lei ficam com o `accountant`.

### 4.4 Custos
- **Como é feito hoje:**
  - Chamadas de LLM dos produtos [E: tabela `public.ai_usage`, migração 091].
  - Uso das sessões de engenharia [E: `dev_telemetry_*`, migração 097; tela `/admin/uso`; retratos de uso Anthropic, migração 112].
  - Custos de operação [E: `cost_ledger`, migração 046; `/api/admin/operations/costs`].
  - Embeddings [E: `project-history/vector-costs.ndjson`, 2.215 linhas, ≈ US$ 0,83 no total].
- **Lacunas:** o custo do VPS não entra automaticamente; não existe custo por produto nem por cliente comparado com a receita. O detalhe está na seção "Painel da Noctus" da auditoria.

## 5. Construir e entregar software

### 5.1 Entregar em produção
- **Como é feito hoje:**
  - Skills `noc-ship` e `noc-steward`.
  - Fila de merge → `dev` → bênção → `main`, com `predeploy_check`, `deploy_image` (volta sozinho se falhar), `deploy_verify`, `spa_smoke` e `latency_report` [E: `.github/workflows/{merge-queue,deploy-prod,build-and-push,test}.yml`; `mcp/noctusai/tools/noctus/dev/{release,release_steward,merge_queue,predeploy_check,deploy_image,deploy_dora,version_guard}.py`].
- **Dado:** `project-history/ship-consent.ndjson`, ledger de deploy e métricas DORA [E].
- **Quem cuida:** o tech-lead (orquestrador); o dono autoriza `main`.
- **Lacunas:** nenhuma relevante para esta auditoria.

### 5.2 Criar produto
- **Como é feito hoje:** skill `noc-new-product` (a partir do seed, 8 passos) com `scaffold_product` e `reserve_port_range`, mais o guia `KNOWLEDGE-BASE/GUIDES/new-product.md` [E].
- **Lacunas:** sem critério de negócio para abrir um produto (problema validado, cliente pagante). O resultado são muitos produtos e poucos clientes [I].

### 5.3 Criar agente de IA
- **Como é feito hoje:**
  - Skill `noc-new-agent`: gerar, prontidão, evals, publicação humana, ligar. Mais `noc-iterate` e o agente `agent-creator` [E].
  - O portão de publicação é aplicado no roteador e no banco [E: `products/agents/MASTER-PROMPT.md`].
- **Dado:** `eval_mecanismo_runs` e `eval_mecanismo_execucoes` [E].
- **Lacunas:** a criação é feita pelo time da Noctus, não pelo cliente [I, a confirmar].

## 6. Conteúdo e marketing

### 6.1 Conteúdo para clientes
- **Como é feito hoje:**
  - Agente `diretor-de-edicao` e skills `edicao-video-*`.
  - CoreStudio dentro do social-wiring.
  - Escola (`escola-producao-aula`, pasta `escola/`).
  - Análise de Instagram e de Meta Ads [E: skills `noc-ig-analysis`, `noc-meta-ads-report`].
- **Quem cuida:** o tech-lead, sob pedido do dono.

### 6.2 Marketing da própria Noctus
- **Como é feito hoje:** **não encontrado**: sem plano, calendário, atribuição de origem do lead nem conteúdo próprio. O site tem a medição de cliques citada em 1.1 [E].
- **Lacunas:** tudo (NOC-2026-016).

## 7. Conformidade

### 7.1 Segurança
- **Como é feito hoje:**
  - Skill `noc-security-audit` com os agentes `security` e `agents-security`; registros em `KNOWLEDGE-BASE/CONTEXT/PATTERNS/security/audits/` [E].
  - Registro de níveis de acesso [E: `project-history/access-tiers/FINDINGS.md`, 333 itens abertos em 10/12/2026; os produtos auditados aqui concentram a quase totalidade].

### 7.2 LGPD e jurídico
- **Como é feito hoje:**
  - Programa de privacidade [E: `KNOWLEDGE-BASE/CONTEXT/PATTERNS/legal/lgpd-privacy-program.md`].
  - Alertas de LGPD [E: `LGPD-WARNINGS.md`, 66 itens, 56 abertos].
  - Termos v1.3 [E: `seed/framework/frontend/src/content/consent.ts:30`].
- **Lacunas:**
  - O controlador declarado é o dono como pessoa física, com e-mail pessoal [E: `consent.ts:20-26`].
  - O rodapé não tem razão social nem CNPJ [E: `products/core/frontend/src/website/content/legal.ts:1-20`].
  - Sem encarregado (DPO) e sem contrato de operador de dados com os clientes [E: não encontrado].

## 8. Gestão

### 8.1 Rotina diária do dono
- **Como é feito hoje:**
  - Skill `noc-daily-ops` (dia, semana, mês, trimestre) com o agente `ops-steward` [E].
  - Resumo diário às 07:00 em `/admin/operacao` [E: job `core_owner_daily_brief`].
- **Lacuna:** os lembretes do dono vivem na memória local do agente, fora do repositório.

### 8.2 Decisões
- **Como é feito hoje:** `decision_log` grava em `project-history/decisions/<AAAA-MM>/`; existem `owner_digest`, o conselho (`project-history/council/`) e a skill `noc-council` [E].

### 8.3 Captura de conhecimento
- **Como é feito hoje:**
  - `project-history/auto-improvement.ndjson` (263 linhas) [E].
  - Registros de achados em `project-history/findings-ledgers.json` [E].
  - Pipeline de codificação [E: `KNOWLEDGE-BASE/CONTEXT/PATTERNS/common/methodology-codification-pipeline.md`].
  - A partir de 12/2026, os registros de consultoria (`project-history/consultoria/`).

## 9. Pessoas

### 9.1 Contratar · 9.2 Treinar
- **Como é feito hoje:** **não encontrado.** A Noctus opera com o dono e agentes de IA. O único treino é a orientação de agentes (`noc-contextualize`) [E].
- **Lacuna:** antes de vender implantação a terceiros, definir quem faz a implantação e quem dá suporte. Hoje o dono é o gargalo de todos os processos de negócio [I].

---

## Perguntas ao dono (lacunas que o código não responde)

1. Billing está em modo real em produção? Existe algum cliente pagante, mesmo de teste?
2. Quem responde os leads do site hoje, em quanto tempo e por qual canal?
3. Qual é o preço do serviço "Diagnóstico → Implantação → Operação"? Será por projeto, mensal ou por resultado?
4. Já existe data para abrir o CNPJ e contratar o contador?
5. Quem dará suporte ao primeiro cliente externo: o dono, um agente ou um contratado?
