# Noctus gerida dentro da própria plataforma — estrutura do produto

> **Autor:** product-architect · **Data:** 2026-12-10 · **Status:** RECOMENDAÇÃO. Escopo, variedade e prioridade são do dono.
> **Pedido (resumo):** a plataforma Noctus ("lá no Core") vira o sistema com que a Noctus se gere: financeiro, jurídico, marketing, vendas, processos, KPIs e o painel de controle (produtos, acessos, assinaturas, saúde por produto, base histórica). Precisa crescer sem ficar pesada, e é exatamente o que vendemos aos clientes.
> **Produtos considerados:** só os ativos (`deploy/fleet/active-scope.txt`): core, social-wiring, agents, assistant, nosnolimiar, seed.

---

## Resumo em uma página
> 🔴 **Correção do dono (10/12/2026) — vale sobre §1.3 e sobre a decisão 1 da §7.** O painel de controle **não é um módulo nem uma área dentro do Core**: **o Core inteiro, a própria plataforma, vira o painel de controle da Noctus.** A experiência principal do Core para a Noctus passa a ser o painel: a tela inicial é o painel de números, e as seções são os setores da empresa (dinheiro, vendas, clientes e assinaturas, produtos e saúde, marketing, jurídico, processos, KPIs). O que continua igual: (1) por baixo, os setores usam os mesmos órgãos da seed que um cliente recebe, ligados à org real "NoctusAI" (modelo b continua: tudo que for feito para a Noctus é vendável); (2) o lado público e o do cliente no Core (site, login, cadastro, checkout, conta e créditos do cliente) continuam existindo. A rota `/empresa/*` desta spec deixa de ser o destino; o `architect` e o `product-designer` redesenham a navegação do Core em torno do painel.


**1. Modelo de tenant: sua hipótese (b) está certa, com dois ajustes.**
- **Painel de controle (core admin) fica fino:** produtos, orgs, licenças, assinaturas, créditos, saúde por produto e dinheiro *da plataforma inteira* (todas as orgs). É o que só a Noctus-dona-da-plataforma vê.
- **A Noctus-empresa é uma org (tenant) como qualquer cliente**, usando os mesmos órgãos do seed (financeiro, contratos, propostas, funil, atividades, decisões, metas, rotinas). Tudo que construirmos para nós fica provado e vendável ("a Noctus é a primeira cliente dela mesma").
- **Ajuste 1, a ligação entre os dois:** o painel de controle *publica* fatos (assinatura paga, crédito consumido, custo de IA, custo de infra); a org Noctus *lança* esses fatos no próprio financeiro por um seam (a ponte já tem nome no código: `NOC-REMEDIATE[core-finance-billing-bridge]`). Ligar, nunca fundir: o financeiro da Noctus não lê tabelas da plataforma direto.
- **Ajuste 2, hoje o código responde "quem é a Noctus?" de dois jeitos diferentes:** o funil usa um id inventado (`NOC_FUNNEL_ORG_ID`, uuid5 de "funil.noctusai.com", que não é uma org) e o financeiro usa a org do admin que está logado. Primeiro passo: **uma org real "NoctusAI", definida uma vez**, e tudo aponta para ela.
- **Sinal de que já estamos indo para o lado errado:** o menu do admin já tem grupos "CRM" e "ERP" e um "CoreStudio" desativado ("Em breve") (`products/core/frontend/src/admin/navConfig.ts`). Se continuarmos, viramos um segundo ERP só para nós, dentro do admin, que não dá para vender.

**2. O que já existe (45 funções mapeadas):** 14 provadas · 24 parciais · 7 faltando. O seed já tem quase todos os órgãos; o que falta é *ligar* (dados entrando, org certa) e três peças novas: **base histórica agregada**, **painel de KPIs** e **registros** (riscos, pendências OAB, achados, oportunidades: mesmo formato, um órgão só).

**3. Dados que escalam:** cada mudança grava um evento (já é regra da casa) → um job agenda o resumo diário/mensal em tabelas pequenas → os painéis leem só os resumos. Evento cru com prazo de guarda; resumo guardado para sempre. Hoje o `/api/admin/analytics` relê tabelas inteiras a cada visita (`products/core/backend/app/routers/analytics.py`): funciona hoje, pesa amanhã.

**4. Ordem (dinheiro primeiro):** P0 a Noctus vira org real → P1 dinheiro (receita, custos, DRE, margem por cliente) → P2 vendas e carteira → P3 saúde dos produtos + base histórica → P4 processos + jurídico → P5 marketing junto com comercial (como você pediu, desenhado com você) → P6 painel de KPIs.

**5. Decisões para você (detalhe na §7):** onde ficam as telas da empresa (área da org no Core, recomendado, ou um produto "empresa" separado) · regime fiscal no DRE antes do CNPJ · prazo de guarda dos eventos crus · se a Noctus usa o mesmo plano/créditos de um cliente.

---

## 1 · Modelo de tenant — avaliação

### 1.1 Como está hoje (do código)

| Peça | Onde | Quem é "a Noctus" ali |
|---|---|---|
| Financeiro da Noctus | `products/core/backend/app/main.py:87-97` — `mount_finance(schema="public", auth_dependency=get_platform_finance_auth)` | a org do admin logado (`get_platform_finance_auth`, `products/core/backend/app/dependencies.py:180`). Comentário no código: "Nothing feeds it yet." |
| Funil de vendas da Noctus | `products/core/backend/app/noc_funnel.py` — órgão `noctusai_lib.domain.pipeline.funnel`, cards = `website_leads` | `NOC_FUNNEL_ORG_ID`, id fixo que **não** é uma linha de `organizations` |
| Receita / MRR | `products/core/backend/app/routers/analytics.py`, `services/billing_metrics.py` | plataforma inteira, calculado ao vivo |
| Créditos de IA e margem por org/produto | `products/core/backend/app/routers/admin_credits.py` (`GET /margin`) | plataforma inteira |
| Custos (IA + armazenamento) | `public.cost_ledger` (`services/storage_cost_service.py`, `services/operations_service.py:303`) | por org cliente |
| Saúde / rotinas | `routers/fleet_control.py`, `routers/admin_operations.py` | plataforma |
| One Consultoria | social-wiring (L2 imobiliário) + assistant + agents | uma org normal |

O Core admin já é o painel de controle. O problema não é falta de peças, é que as peças de *empresa* (financeiro, funil) foram penduradas no admin sem uma org dona.

### 1.2 As três opções

| | (a) Gestão da Noctus dentro do admin | **(b) Noctus = org que usa os módulos de cliente** | (c) produto separado só da Noctus |
|---|---|---|---|
| Vira coisa vendável? | Não: telas de plataforma, `platform`-tier | **Sim: mesmo órgão, mesma tela, provado em nós** | Não: cópia por empresa ("por-produto X") |
| Admin continua leve? | Não: cresce para virar ERP | **Sim** | Sim |
| Risco | ERP paralelo que só nós usamos | "org especial" (`if org == noctus`) = fork, **proibido** | fork por empresa |
| Precedente no código | menu CRM/ERP no admin | finance + funil já são órgãos do seed com escopo por org | — |

**Recomendação: (b).** O que cada lado faz:

- **Painel de controle (core admin, tier `platform`)**: catálogo de produtos, orgs/usuários/papéis, licenças, planos, assinaturas, módulos por org (`noctusai_lib.domain.module_enablement`), carteiras de crédito e preço, custo de IA, saúde por produto, rotinas, auditoria, **números consolidados de todas as orgs** (MRR, churn, margem por org).
- **Org "NoctusAI" (tier `org`)**: o livro-caixa da Noctus, DRE, contas a pagar (Anthropic, Supabase, VPS, domínios), contratos com clientes e fornecedores, propostas, funil comercial, atividades/prazos, decisões, metas, rotinas internas, registros (riscos, pendências OAB), banco de processos, conteúdo e anúncios.
- **Fronteira entre os dois:** só pelos seams da §4 (eventos publicados pelo painel → lançamentos no financeiro da org). Nunca uma tela da org lendo tabela de plataforma.

### 1.3 Onde as telas da empresa rodam (hand-off para `architect` ratificar)

Os módulos de empresa precisam de um *host*. Hoje o Core já tem área de org (não-admin: onboarding, equipe, marca, créditos) e já monta o órgão financeiro. Recomendo **montar os órgãos da empresa na área de org do Core** (rota tipo `/empresa/*`, tier `org`, liberados por `module_enablement`), não em `/admin`:
- zero container novo (escala sem pesar);
- é o "lá no Core" que você pediu;
- o mesmo conjunto vira o "sistema inteiro da empresa num app" para um cliente premium (`one.noctusai.com` = mesma imagem + marca da org + módulos ligados; sem infra nova agora, como você disse).

**Gatilho para tirar do Core** (não agora): quando o ritmo de deploy dos módulos de empresa atrapalhar o login/billing do Core, ou quando o white label precisar de imagem própria. Aí vira um produto "empresa" que monta os **mesmos** órgãos — mudança de host, não de código.

Escolha de host e seam é do `architect`; esta seção é a proposta.

### 1.4 Em que estágio estamos

Monólito modular (um container por produto, órgãos compartilhados do seed). Nada aqui pede serviço separado.

---

## 2 · Tabela de alocação (função → onde vive)

Legenda de estado: **provado** = existe, montado num produto ativo, em uso · **parcial** = existe mas não está ligado para a org Noctus, ou falta pedaço · **faltando** = não existe.
Camadas (`KB § PATTERNS/architect/vertical-seed.md` §1): **L0** = todas as famílias · **L1** = órgão de mercado/família · **L2** = um mercado (ex.: imobiliário no social-wiring) · **L3** = configuração de uma org · **CP** = painel de controle (core admin).

### 2.1 Financeiro

| # | Função | Carregado hoje por | Camada | Estado | O que falta |
|---|---|---|---|---|---|
| 1 | Receita de assinaturas | `core` billing (`services/billing_*.py`, Stripe + Asaas), MRR em `routers/analytics.py` | CP | parcial | lançar no financeiro da org Noctus (ponte `core-finance-billing-bridge`) |
| 2 | Receita de créditos de IA por org/produto | `routers/admin_credits.py` `GET /margin` | CP | provado | — |
| 3 | Custo de IA por cliente/produto | ledger de uso de LLM + `routers/admin_ai_usage.py`, `admin_llm_spend.py` | CP | provado | — |
| 4 | Custos de infra (VPS, Supabase, domínios, ferramentas) | `public.cost_ledger` (só `supabase_storage`) | CP → org | parcial | fixos como recorrências a pagar no financeiro (`finance/recurrences.py`) |
| 5 | Custo de desenvolvimento (Claude Code) | `routers/admin_usage.py` (`dev_telemetry_*`) | CP | provado | entra no DRE como linha própria |
| 6 | Livro-caixa, categorias, conciliação, OFX | órgão `noctusai_lib.domain.finance` montado no Core (`main.py:92`) | L0 | parcial | montado, sem dados e sem org dona |
| 7 | DRE mensal | `finance/dre.py`, `dre_settings.py` | L0 | parcial | depende de 1, 4, 5 |
| 8 | Margem por cliente e por produto (todos os custos) | — | L0 + CP | faltando | receita (1+2) − custo IA (3) − rateio de infra (4), por org, no agregado |
| 9 | Projeção de caixa | `finance/recurrences.py`, `budgets.py` | L0 | parcial | visão de projeção sobre recorrências + contratos |
| 10 | Base fiscal (Simples/MEI) | `finance/simples_base.py`, `mei.py`, `accountant.py` | L0 | parcial | Noctus ainda sem CNPJ (decisão §7) |

### 2.2 Jurídico

| # | Função | Carregado hoje por | Camada | Estado | O que falta |
|---|---|---|---|---|---|
| 11 | Registro de contratos com clientes (licença) | órgão `noctusai_lib.domain.contracts` (cobrança → financeiro) | L1 | parcial | existe no seed, não montado em nenhum produto ativo |
| 12 | Contratos com fornecedores (Anthropic, Supabase, VPS) | — | L1 | faltando | lado "a pagar" do órgão de contratos (seam novo, `architect`) |
| 13 | Calendário jurídico (prazos, renovações) | `noctusai_lib.domain.activities` + vencimentos de contratos | L1 | parcial | não montado em produto ativo |
| 14 | Registro de riscos | markdown em `project-history/juridico/` (branch `feat/legal-advisor-company-counsel`) | — | faltando | órgão **registros** (§2.8) |
| 15 | Pendências que exigem advogado (OAB) | `project-history/juridico/pendencias-oab.md` (mesma branch) | — | faltando | órgão **registros** |
| 16 | Documentos (cofre, versões, modelos) | modelos em `routers/templates.py` / admin Templates; upload `domain/resumable_uploads` | L0 | parcial | cofre de documentos da org |

### 2.3 Marketing

| # | Função | Carregado hoje por | Camada | Estado | O que falta |
|---|---|---|---|---|---|
| 17 | Esteira de conteúdo (CoreStudio) | social-wiring `app/modules/media_creation/` + seed `media_production`, `editorial` | L2 (sobre L1) | parcial | provado para a One (imobiliário); no Core é só um item "Em breve" |
| 18 | Desempenho de conteúdo | seed `content_performance` (método SIMEC) + social-wiring `modules/simec` | L1 | parcial | não ligado à org Noctus |
| 19 | Tráfego pago (relatório Meta) | seed `integrations/meta/ads_kpis.py` + social-wiring `modules/meta_ads` + ferramentas `noctus.sw.meta_ads_*` | L1 + L2 | parcial | provado para a One; Noctus não tem conta/host |
| 20 | Campanha → lead → venda | origens de lead (`domain/leads`), origens do funil (`noc_funnel.py` `_ORIGENS`) | L1 | parcial | atribuição até contrato/receita |

### 2.4 Vendas

| # | Função | Carregado hoje por | Camada | Estado | O que falta |
|---|---|---|---|---|---|
| 21 | Funil comercial | `core/app/noc_funnel.py` (órgão `pipeline.funnel`) | L0 | provado | trocar `NOC_FUNNEL_ORG_ID` pela org real (P0) |
| 22 | Leads do site | `website_leads` + `routers/website_public.py` | CP | provado | — |
| 23 | Propostas | órgão `noctusai_lib.domain.quotes` | L1 | parcial | não montado em produto ativo |
| 24 | Proposta aceita → contrato → cobrança | `quotes` → `create_contract_from_quote` → `ContractsBilling` → financeiro | L1 | parcial | ligar a cadeia para a org Noctus |
| 25 | Cobrança e assinaturas | `core` billing (Stripe + Asaas, webhooks) | CP | provado | — |
| 26 | Carteira de clientes (org + plano + saúde + margem) | `organizations` + `AdminOrganizations` | CP | parcial | visão única por cliente lendo agregados |

### 2.5 Processos e métodos

| # | Função | Carregado hoje por | Camada | Estado | O que falta |
|---|---|---|---|---|---|
| 27 | Banco de processos | auditoria em paralelo (texto) | — | faltando | órgão L0 depois que a auditoria fixar o formato (Noctus + One = N=2) |
| 28 | Métodos e modelos | admin Templates (agentes, documentos, scaffolds) | CP | parcial | modelos de *processo* da empresa |
| 29 | Checklists e rotinas | seed `routines`, `scheduler_runs`; página `/admin/operacao` | L0 | parcial | rotinas da org Noctus (hoje só jobs de plataforma) |
| 30 | Registro de decisões | seed `decisions` (sessão, dono, prazo, nota de resultado) | L0 | parcial | montar para a org Noctus |

### 2.6 KPIs

| # | Função | Carregado hoje por | Camada | Estado | O que falta |
|---|---|---|---|---|---|
| 31 | Metas | seed `metas` (cálculo, períodos) | L0 | parcial | metas da Noctus em dados |
| 32 | Painel de KPIs (poucos por tela) | — | L0 | faltando | tela que lê só agregados (P6) |
| 33 | Resumo diário do dono | `services/owner_brief_service.py` (e-mail 07:00) | CP | provado | passar a ler agregados |
| 34 | Base histórica refinada | — | L0 | faltando | órgão de agregados (§3) |

### 2.7 Painel de controle

| # | Função | Carregado hoje por | Camada | Estado | O que falta |
|---|---|---|---|---|---|
| 35 | Produtos / catálogo (`ativo`, `deploy_scope`) | `routers/products.py`, `/admin/products` | CP | provado | — |
| 36 | Orgs, usuários, papéis | `organizations.py`, `users.py`, `roles.py` | CP | provado | — |
| 37 | Licenças, planos, assinaturas | `licenses.py`, `plans.py`, `subscriptions.py` | CP | provado | — |
| 38 | Módulos por org | `domain/module_enablement` | CP | provado | — |
| 39 | Carteiras de crédito e preço | `admin_credits.py` | CP | provado | — |
| 40 | Produto fora do ar | `/api/fleet` + `noctus.dev.prod_watchdog` (CI a cada 10 min) | CP | parcial | resultado do watchdog não fica guardado nem aparece no admin |
| 41 | Produto lento | `RequestTimingMiddleware` (`noctusai_lib/api/request_timing.py`) + `noctus.dev.latency_report` | CP | parcial | hoje só sob demanda, lendo log; não vira série histórica |
| 42 | Rotinas/jobs falhando | `/api/admin/operations/routines`, `runs` | CP | provado | — |
| 43 | Entregas (DORA) | `noctus.dev.deploy_dora` (ledger) | CP | parcial | não aparece no admin |
| 44 | Erros (Sentry) | `noctusai_lib/api/app_factory.py:166` (liga se `sentry_dsn` existir) | CP | parcial | não verificado se o DSN está configurado em prod |
| 45 | Auditoria | `audit_logs.py`, `audit_digest.py` | CP | provado | — |

**Contagem:** provado 14 · parcial 24 · faltando 7 (de 45).

### 2.8 Peças novas (só três, todas L0)

1. **Órgão de agregados ("base histórica")**: registro de métricas como dado (chave, fonte, agregação, grão dia/mês), job que resume, tabelas pequenas lidas pelos painéis. Reaproveita o mecanismo de projeção assíncrona com checkpoint do `noctusai_lib.domain.event_store` antes de inventar outro.
2. **Órgão de registros**: item com tipo, dono, prazo, status, gravidade/impacto e eventos imutáveis. Serve riscos (14), pendências OAB (15), achados do consultor de ERP e oportunidades. São 4 usos do mesmo formato: pela regra de recorrência (N≥3) **tem** que ser um órgão só, nunca quatro tabelas. Vizinho de `decisions`; o `architect` decide se é extensão de `decisions` por seam ou órgão novo.
3. **Painel de KPIs**: componente de tela no `@noctusai/lib` que lê o órgão de agregados; os mesmos cartões no admin (visão plataforma) e na org (visão empresa).

Banco de processos (27) é a quarta peça, mas espera o formato da auditoria em curso.

---

## 3 · Dados e conexões (escalar sem pesar)

### 3.1 Regra do caminho

```
fato acontece  →  evento imutável na mesma transação (regra da casa)
               →  job agendado resume por dia/mês  →  tabelas de agregado pequenas
               →  painéis e o resumo diário leem SÓ agregados
evento cru: guardado por um prazo (decisão §7) · agregado: para sempre
```

Nunca um painel lendo tabela viva de produto. Nunca um painel por produto: um órgão, alimentado por seam.

### 3.2 De onde vem cada número

| Número | Fonte (hoje) | Para onde vai |
|---|---|---|
| Receita de assinatura | eventos de webhook Stripe/Asaas (`services/billing_webhooks.py`) | lançamento a receber no financeiro da org Noctus + agregado `receita_dia` por org/produto |
| Receita de créditos | ledger da carteira de créditos | idem |
| Custo de IA | ledger de uso de LLM (por org/produto/modelo) | agregado `custo_ia_dia`; lançamento a pagar mensal (fatura do provedor) |
| Custo de armazenamento | `cost_ledger` (job diário, PTAX) | agregado; lançamento |
| Custos fixos (VPS, Supabase plano, domínios) | não existe | recorrência a pagar no financeiro da org |
| Custo de desenvolvimento | `dev_telemetry_*` (`noctus.dev.usage_eval sync`) | linha própria no DRE |
| Anúncios Meta | `MetaAdapter` / `ads_kpis` (seed) | agregado `anuncios_dia` por conta/campanha |
| Funil | eventos do funil (`movimentos`) | agregado de conversão por etapa/origem |
| Saúde: fora do ar | `prod_watchdog` (CI) | agregado `saude_dia` por produto (uptime %) |
| Saúde: lento | linhas `req_timing` | agregado p50/p95 por produto/rota/dia |
| Saúde: jobs | `scheduler_runs` | agregado de falhas por job/dia |
| Entregas | `deploys.ndjson` (`deploy_dora`) | agregado semanal |
| Erros | Sentry (se ligado) | contagem diária |

### 3.3 Seams com nome (capacidades entre partes — sem código aqui)

| Interface | Quem oferece → quem usa | Existe? |
|---|---|---|
| `LancaNoFinanceiro` | billing / contratos / créditos → financeiro da org | sim: `FinanceBooking`, `ContractsBilling` |
| `PublicaFatoDePlataforma` | painel de controle → org Noctus | não (é a ponte `core-finance-billing-bridge`) |
| `RegistraCusto` | ledgers de custo → financeiro a pagar | parcial (`cost_ledger`) |
| `EmiteMetrica` / `LeAgregado` | qualquer produto → órgão de agregados → painéis | não |
| `ReportaSaude` | watchdog, latência, jobs, deploys → agregados | não (ferramentas existem, não gravam série) |
| `ReportaAnuncios` | `MetaAdapter` → agregados | sim no seed |
| `PropostaViraContrato` | quotes → contracts | sim no seed |

### 3.4 Desenho

```
             PAINEL DE CONTROLE (core /admin, tier platform)
   produtos · orgs · licenças · assinaturas · créditos · custo IA · saúde
            │  publica fatos (seams)                ▲ lê agregados (todas as orgs)
            ▼                                        │
   ┌─────────────── órgão de AGREGADOS (L0) ──────────────────┐
   │ receita_dia · custo_dia · margem_mes · saude_dia · funil │
   └─────────────▲─────────────────────────────▲──────────────┘
                 │ eventos                      │ eventos
   ORG "NoctusAI" (core /empresa, tier org)   ORG "One" (social-wiring + assistant)
   financeiro·contratos·propostas·funil       mesmos órgãos + módulos imobiliários (L2)
   registros·processos·metas·conteúdo         
```

---

## 4 · Variedade: matriz de variantes

Mecanismo: **configuração → pacote do cliente → nunca fork**. Liga/desliga por `module_enablement` (por org), marca por `/api/brand`, regras que mudam por org são linhas datadas por org.

| Capacidade | Noctus (org) | One (imobiliário) | Cliente premium (`<empresa>.noctusai.com`) | White label imobiliário | 2º mercado (futuro) |
|---|---|---|---|---|---|
| Financeiro + DRE | sim | sim (social-wiring já monta) | sim | sim | sim |
| Contratos + cobrança | sim (licenças B2B) | contratos de venda (L2) | sim | sim | sim |
| Propostas | sim | sim (processos de venda L2) | sim | sim | sim |
| Funil | sim | sim | sim | sim | sim |
| Registros (riscos, pendências) | sim | opcional | opcional | não oferece | opcional |
| Banco de processos | sim | sim | sim | modelo pronto | sim |
| Conteúdo (CoreStudio) | sim (P5) | sim | opcional | opcional | opcional |
| Anúncios Meta | sim (P5) | sim | opcional | opcional | opcional |
| Painel de KPIs | sim | sim | sim | sim | sim |
| Módulos imobiliários (imóveis, certidões, matrícula) | **não oferece** | sim | se imobiliária | sim | não oferece |

Regra: variante sem a capacidade **não mostra** a função (sem botão que falha). Nada de `if org == "noctus"`.

---

## 5 · Fases (dinheiro primeiro)

Cada fase é pequena, entregável e tem "pronto" medido. Telas seguem o padrão de entrega (estilo Assistant, mobile primeiro, toda operação coberta por teste).

| Fase | Entrega | Pronto quando (medido) |
|---|---|---|
| **P0 · A Noctus vira org** | uma org real "NoctusAI" definida uma vez; funil e financeiro apontam para ela; módulos ligados por `module_enablement` | funil e financeiro leem o mesmo id; teste falha se alguém usar outro id |
| **P1 · Dinheiro** | ponte billing → financeiro; custos (IA, armazenamento, fixos) como contas a pagar; DRE mensal da Noctus; margem por cliente e produto | DRE do último mês bate com os extratos Stripe/Asaas e as faturas dos provedores (diferença declarada); margem por org visível para todos os clientes ativos |
| **P2 · Vendas e carteira** | montar propostas + contratos para a org Noctus; cadeia proposta → contrato → cobrança; visão do cliente (plano, uso, margem, saúde) | um caso real: proposta aceita gera contrato e recebíveis sem digitação manual |
| **P3 · Saúde + base histórica** | órgão de agregados; watchdog, latência, jobs, deploys e erros gravam série diária; página de saúde e analytics passam a ler agregados | 30 dias de agregados por produto ativo; páginas do admin dentro do orçamento de latência lendo só agregados |
| **P4 · Processos + jurídico** | órgão de registros (riscos, pendências OAB, achados, oportunidades); migração do markdown jurídico; calendário jurídico com atividades; banco de processos (formato da auditoria) | 100% dos itens do markdown migrados, nenhum perdido (contagem antes = depois); todo prazo jurídico com lembrete |
| **P5 · Marketing + comercial** | **só depois de desenharmos juntos** (sua decisão da rodada 6): esteira de conteúdo e anúncios para a org Noctus, atribuição campanha → lead → venda | definido no plano de marketing+comercial |
| **P6 · Painel de KPIs** | poucos KPIs por tela, admin (plataforma) e org (empresa), metas sobre agregados | o resumo diário e o painel mostram os mesmos números da mesma fonte |

**Ajuste que fiz na sua ordem:** jurídico e processos (P4) vieram antes de marketing (P5) porque você pediu para o marketing esperar e ser desenhado com o comercial; P3 (saúde + base histórica) vem antes de KPIs porque o painel de KPIs só lê agregados, e eles nascem na P3.

---

## 6 · Encaminhamentos

| Para | O quê |
|---|---|
| `architect` | ratificar o modelo (b) e o host (§1.3); seam `PublicaFatoDePlataforma`; órgão de agregados (reuso de projeções do `event_store`); órgão de registros (extensão de `decisions` ou novo); lado "a pagar" de contratos; tier `org` das rotas `/empresa/*` |
| `accountant` | plano de contas e linhas do DRE da Noctus; regime antes do CNPJ |
| `legal-advisor` | campos mínimos do registro de riscos e das pendências OAB antes da migração |
| `product-designer` | telas da área `/empresa` no padrão Assistant; cartões do painel de KPIs |
| `product-manager` | métricas de sucesso de cada fase e o que entra no plano de marketing+comercial |
| tech-lead | fatiar P0 e P1 em entregas; registrar no roadmap |

---

## 7 · Decisões em aberto (com minha recomendação)

1. **Onde ficam as telas da empresa?** (a) área de org no Core `/empresa/*` · (b) produto novo "empresa". **Recomendo (a)** agora; muda para (b) só no gatilho da §1.3.
2. **A Noctus paga plano/créditos como um cliente?** (a) sim, com preço zero e uso medido · (b) não, isenta. **Recomendo (a)**: o custo real da Noctus aparece na margem e prova o modelo de cobrança.
3. **DRE antes do CNPJ:** (a) lançar como pessoa física/projeto e reclassificar depois · (b) começar o livro só no CNPJ. **Recomendo (a)**, com uma categoria "pré-CNPJ"; o `accountant` confirma.
4. **Prazo de guarda dos eventos crus:** (a) 13 meses · (b) 25 meses. **Recomendo (a)** (cobre comparação ano a ano); agregados para sempre; dado pessoal segue a LGPD de cada órgão.
5. **Leads do site viram dado da org Noctus?** (a) sim, o funil é da empresa · (b) ficam como dado de plataforma. **Recomendo (a)**, com acesso restrito a quem trabalha na Noctus.

---

## Fontes

- Código lido nesta data: `products/core/backend/app/main.py`, `dependencies.py`, `noc_funnel.py`, `routers/{analytics,admin_credits,admin_operations,admin_llm_spend,admin_ai_usage,admin_usage}.py`, `services/{storage_cost_service,operations_service,billing_events}.py`, `products/core/frontend/src/admin/{routes,navConfig}.ts`, `seed/lib/backend/noctusai_lib/domain/{finance,contracts,quotes,metas,routines,decisions,activities,content_performance,event_store,module_enablement,clients}/`, `noctusai_lib/api/app_factory.py`, `deploy/fleet/active-scope.txt`, `KNOWLEDGE-BASE/CONTEXT/02-LANDSCAPE.md`.
- Método: `KB § PATTERNS/product/product-architecture-canon.md` (alocação, matriz, interfaces) · `KB § PATTERNS/architect/vertical-seed.md` §1 (camadas) · `KB § PATTERNS/architect/measurement-by-design.md` · `KB § PATTERNS/architect/event-oriented-architecture.md`.
- **Não verificado:** se o Sentry tem DSN em prod; conteúdo da branch `feat/legal-advisor-company-counsel` (citado pelo pedido, não aberto); formato do banco de processos (auditoria em curso); critérios de pronto são propostas, a confirmar com `product-manager`.
