# Auditoria da NoctusAI — fase 1 do plano 2027 (10/12/2026)

> Feita pelo agente `consultor-de-erp`, em modo auditoria, sobre os produtos ativos: core (admin, painel, site, área do cliente, cobrança e créditos, funil NOC), assistant, social-wiring e agents.
>
> **Fontes**
> - O código na branch `dev` (10/12/2026).
> - O site público noctusai.com, lido em 10/12/2026.
> - Os registros em `project-history/`.
> - O inventário do padrão de telas, feito por outro agente em 10/12/2026.
>
> **Limites:** produção não foi consultada e não houve login em nada. Cada valor de produção que não foi verificado vem marcado assim.
>
> **Documentos irmãos**
> - Fichas completas: `registro-de-achados-noctus.md`.
> - Processos internos: `banco-de-processos.md`.
> - Oportunidades: `../oportunidades.md`.

---

## 1. Resumo em uma página

**A conclusão em uma frase.** A plataforma tem muito mais construído do que comprovado. A engenharia da Noctus é madura (entrega, testes, segurança e conhecimento escritos e medidos). Mas a **empresa** ainda não existe para vender:
- sem CNPJ;
- sem cobrança ligada;
- sem kit de venda do serviço;
- sem suporte;
- sem nenhum caso de resultado medido.

O site afirma coisas que o código e os registros não sustentam.

**Números da auditoria:**
- 41 achados:
  - por quadrante: 16 ganhos rápidos, 22 projetos, 3 para depois, 0 fora;
  - por tipo: 20 escondidos, 8 conhecidos sem solução, 8 conhecidos com solução, 5 otimizações.
- Banco de processos: 9 áreas e 25 processos mapeados. Só os de engenharia estão maduros.
- 5 oportunidades registradas, todas "possível".

### Os 10 primeiros achados (ganhos rápidos primeiro, depois por impacto)

| # | Achado | Impacto × esforço | Quem |
|---|---|---|---|
| 1 | **NOC-2026-001.** O site vende o agente de WhatsApp como "Disponível", mas o registro de 26/11 mostra 0 contatos do agente em produção contra 490 leads de anúncio em 30 dias. Rebaixar para "em teste". | 3×1 ganho rápido | dono |
| 2 | **NOC-2026-004.** "Conformidade com a LGPD por construção" é afirmado no site, com 56 alertas LGPD abertos, controlador pessoa física e sem encarregado. Trocar o texto pelo que é verificável. | 3×1 ganho rápido | dono |
| 3 | **NOC-2026-005.** O site promete "uma pessoa responde pelo WhatsApp" e o app promete "suporte prioritário". O número de WhatsApp está vazio por padrão e não há suporte. | 3×1 ganho rápido | dono |
| 4 | **NOC-2026-023.** Processos de venda (o módulo mais perto de vendável) nunca passou da aprovação do contrato ao vivo, e as 17 correções não foram testadas de novo. O dono ativa o autenticador e roda o resto. | 3×1 ganho rápido | dono |
| 5 | **NOC-2026-026.** Dois achados de acesso graves estão abertos: uma política que deixa qualquer membro da org ler participantes, e uma rota pública do agents sem nível de acesso. | 3×1 ganho rápido | tech-lead |
| 6 | **NOC-2026-035.** Erros de produção não são coletados. O Sentry está no código e falta só a configuração (DSN). | 3×1 ganho rápido | tech-lead |
| 7 | **NOC-2026-015.** O lead do site só gera aviso dentro do app. O aviso por WhatsApp já existe: falta ligar e fixar um tempo-alvo. | 2×1 ganho rápido | dono |
| 8 | **NOC-2026-018.** O painel do admin mostra 0 quando a API falha, a mesma forma do incidente "tudo zero" de 05/2026. | 2×1 ganho rápido | tech-lead |
| 9 | **NOC-2026-011.** Quem compra créditos volta para uma página que não existe (`/creditos`). | 2×1 ganho rápido | tech-lead |
| 10 | **NOC-2026-002 + 003.** O site não separa "próximos passos" do que está comprovado, e os textos de prévia de link prometem o que não existe ("sistema operacional da sua agência", "ERP AI-first"). | 2×1 ganho rápido | dono + tech-lead |

### Os 3 bloqueios para vender (projetos)

1. **Não há empresa (NOC-2026-008).** Sem CNPJ não há nota, contrato B2B nem controlador de dados pessoa jurídica.
2. **Não há como receber (NOC-2026-009).** A cobrança está construída, mas desligada e em modo de teste. O "ganho" do funil não vira assinatura.
3. **Não há o que vender (NOC-2026-016 + 017).** O serviço Diagnóstico → Implantação → Operação não tem preço, proposta, contrato, página no site nem processo de suporte para depois da venda.

Por trás dos três está o achado estrutural **NOC-2026-030**: os processos de negócio não estão escritos, e o dono é o único executor.

---

## 2. Inventário por produto

**Legenda:**
- **comprovado:** em produção, usado pela One, com evidência;
- **em teste:** em produção, sem uso real medido, ou testado pela metade;
- **em desenvolvimento:** visível só para admin ou desenvolvimento, ou desligado;
- **planejado:** só no papel.

### 2.1 core — site (noctusai.com)

| O que existe | Estado | Evidência |
|---|---|---|
| Site pt/en: home, produtos, soluções, preços, sobre, contato, lista de espera | comprovado (no ar) | `products/core/frontend/src/website/lib/routes.ts:24-39`; leitura de 10/12/2026 |
| Formulário de lead → `website_leads` → aviso dentro do app | comprovado (código e no ar); uso real não medido | `routers/website_public.py:111`; `services/website_lead_fanout.py` |
| Medição de cliques (`website_events`, com consentimento) | em produção; volume não verificado | migração core 052:146 |
| Preços vindos do banco (tabela antiga `plans`) | em produção; valores não verificados | `routers/website_public.py:96-108` |
| Depoimentos, selos de confiança, notícias | desligados de propósito (só aparecem após verificação humana) | `website/content/defaults.ts:37-46,82` |
| Termos e política de privacidade v1.3 | no ar; ilegíveis sem JavaScript; controlador pessoa física | `seed/framework/frontend/src/content/consent.ts`; curl 10/12/2026 |
| Razão social / CNPJ no rodapé | não existe (campos nulos) | `website/content/legal.ts:1-20` |

**Afirmações públicas, conferidas** (o que está à esquerda é o que o site diz):

| Afirmação no site | Marca | Base |
|---|---|---|
| "Agentes de IA que atendem e qualificam os seus leads no WhatsApp" (Disponível) | **em teste** | modo avaliação; 0 contatos em produção em 26/11 (NOC-2026-001) |
| Social Wiring "leads, funil, imóveis e contratos num só lugar, com atendimento por IA no WhatsApp" (Disponível) | leads, funil e contratos: **comprovado** na One; "atendimento por IA": **em teste** | leads no ar desde 23/07/2026 com 12.177 leads importados (`products/social-wiring/projects/leads-module-PROJECT.md:2-8`); agente: NOC-2026-001 |
| "Dados hospedados no Brasil", "separados por organização" | aceitável como fato técnico (não verificado nesta auditoria: região do banco) | — |
| "Conformidade com a LGPD" / "por construção" | **não comprovado** | NOC-2026-004 |
| "Uma pessoa responde pelo WhatsApp em horário comercial" | **não comprovado** | NOC-2026-005 |
| "Criar conta grátis" / "Comece grátis" | **não comprovado** (a conta grátis não abre produto) | NOC-2026-006 |
| "Sem fidelidade, cancela nas configurações" | **em teste** (o cancelamento existe no código; cobrança desligada) | `routers/billing.py:396` |
| "2 meses grátis" no anual | **em teste** (depende da cobrança ligada) | `i18n/pt-BR.json:80` |
| Processo sob medida "Diagnóstico → Protótipo → Produção → Evolução" | **planejado** como serviço vendido: o método existe (skills de descoberta, consultor de ERP), sem cliente externo | banco de processos 2.2–2.3 |
| "trabalham enquanto você dorme" | **em teste** (depende do agente) | `website/pages/About.tsx:13` |
| Cartões "Lista de espera" e "Ver todos os produtos (16)" | fora da regra: não há área "próximos passos" separada | NOC-2026-002 |

### 2.2 core — cadastro, área do cliente, cobrança

| O que existe | Estado | Evidência |
|---|---|---|
| Autocadastro (usuário + org), sem verificar e-mail | em produção; uso por terceiros não verificado | `routers/auth.py:36,84` |
| Assistente de primeiro uso `/onboarding` | **em desenvolvimento** (sem link; 2 de 4 passos sem efeito) | NOC-2026-012 |
| Convites de equipe com acesso por produto | comprovado no código; o envio de e-mail depende de chave | `routers/team.py:185,678`; NOC-2026-014 |
| Painel do cliente / lançador de produtos | em produção; conta grátis vê produtos trancados | `pages/Dashboard.tsx:104` |
| Assinaturas (Stripe e Asaas), portal, faturas | **em desenvolvimento** em termos de negócio (construído; desligado e em teste por padrão) | migração 050:399-404 |
| Créditos pré-pagos (PIX/boleto/cartão), uso e carteira | **em teste**; retorno pós-compra quebrado | `routers/credits.py`; NOC-2026-011 |
| Nota fiscal (NFS-e) | **planejado** (órgão testado só no ambiente de teste; sem CNPJ) | `KNOWLEDGE-BASE/CONTEXT/INTEGRATIONS/invoices.md` |
| Suporte ao cliente | **não existe** | NOC-2026-017 |

### 2.3 core — admin e funil NOC

| O que existe | Estado | Evidência |
|---|---|---|
| Funil NOC (`/admin/funil`: novo → contatado → qualificado → proposta → ganho) com `pipeline_movimentos` | em produção; sem procedimento de venda; o ganho não vira assinatura | `noc_funnel.py`; migração 107 |
| ~21 telas de admin (usuários, orgs, assinaturas, planos, produtos, cobrança, créditos, uso, operação, frota, notificações, templates…) | em produção; ver a seção 4 para os números | `admin/routes.ts:32-55` |
| 4 grupos "Em breve" no menu; Financeiro vazio | em desenvolvimento | NOC-2026-019 |

### 2.4 assistant

| Módulo | Estado | Evidência |
|---|---|---|
| Processos de venda (lista, ficha, novo) | **comprovado** até "Aprovar o contrato" (35 de 35 cadastros ao vivo na One, 07/12/2026); do contrato em diante, **em teste** (nunca exercido); 17 correções sem novo teste ao vivo | `project-history/one-processos-venda/RESULTADOS-LIVE-2026-12-07.md`; NOC-2026-023 |
| Leads (pré-venda) | **em teste** (desligado até existir a linha de configuração) | NOC-2026-024 |
| Conversas, Conexão (QR do WhatsApp), Avaliação | **em desenvolvimento** (resposta ao vivo desligada) | `project-history/roadmaps/assistant-golive-2026-11.md:15-17`; `backend/app/config.py:57` |
| Configurações (Conta, Google, Leads, Processos) | em produção (12/2026) | `pages/Configuracoes.tsx:48-56` |
| Prova real em tela (campo de provas) | o único produto coberto: 23 jornadas, sem bloquear | `tests/campo_de_provas/` |

### 2.5 social-wiring

| Módulo | Estado | Evidência |
|---|---|---|
| Leads (CRM) | **comprovado** (no ar desde 23/07/2026; 12.177 leads importados) | `products/social-wiring/projects/leads-module-PROJECT.md` |
| Contratos e retaguarda (certidões, matrículas, testemunhas, favorecidos, imobiliárias), CoreStudio, edição de fotos, ImobShot, campanhas, permutas, condomínios, portal-ROI | marcados `producao` nas migrações → no máximo **em teste** (uso real não medido nesta auditoria; estado atual em produção não verificado) | migrações SW 013, 085, 091, 092, 101, 141, 168, 215, 251, 257, 265, 311, 344 |
| Agente SDR (23 páginas) | **em teste** (modo avaliação; 0 contatos em 26/11) | NOC-2026-001, 020 |
| SIMEC, n8n, imóveis, processamento de fotos, biblioteca/treinamentos, caixas por departamento | **em desenvolvimento** | migrações SW 284, 039, 040, 130, 257, 381 |
| Multi-cliente | nada fixo no código para a org da One; Vista configurável por org na tela; 10 configurações sem tela; resíduos da One no código | NOC-2026-022, 025 |
| Acesso | 233 achados de nível de acesso abertos (1 alto) | NOC-2026-026, 027 |

### 2.6 agents

| Módulo | Estado | Evidência |
|---|---|---|
| Estúdio de agentes (criar, camadas, prontidão, evals, publicar) | **em desenvolvimento** para o cliente: só admin da plataforma; páginas `desenvolvimento` | NOC-2026-021 |
| Portão de publicação (prontidão + `compile_blocked`) | comprovado no código | `products/agents/backend/app/studio/prontidao.py`; `studio_agents_router.py:1180,1428` |
| Métricas por turno (`turn_metrics`) | em produção, só admin | `studio/metricas.py` |
| Controles de custo de LLM (US$ 5/dia por org no canal, US$ 10/24 h nas automações do estúdio, limites por execução) | em produção como variáveis de ambiente, sem tela para o cliente | `backend/app/config.py:206-265`; `studio/spend.py` |

---

## 3. Fit-gap: o que uma empresa de fora (imobiliária) precisaria para usar sozinha

Regras de leitura:
- Pelo canon, só **comprovado** conta como "atende".
- Categorias: atende · configuração · mudança de processo · construção · fora.
- MoSCoW: Must / Should / Could / Won't (desta vez).

| # | Requisito do cliente | Categoria | Esforço | MoSCoW | Nota de implementação |
|---|---|---|---|---|---|
| 1 | Contratar a Noctus como empresa (nota fiscal, contrato) | mudança de processo (fora do sistema) | médio | Must | NOC-2026-008, 016 |
| 2 | Pagar a assinatura / os créditos | configuração | baixo | Must | Ligar os gateways em modo real; corrigir o retorno dos créditos (NOC-2026-009, 011) |
| 3 | Criar a conta, a org e convidar a equipe | atende em parte (convite comprovado no código); configuração (chave de e-mail) | baixo | Must | NOC-2026-014; a ativação por licença hoje é manual pelo admin |
| 4 | Receber leads de portais e anúncios num CRM | **atende** (Leads do social-wiring, comprovado na One) | — | Must | Importação inicial é migração de dados (canon §4) |
| 5 | Conduzir a venda do imóvel da proposta à escritura | atende até a aprovação do contrato; construção/teste no resto | baixo (teste) | Must | NOC-2026-023 |
| 6 | Configurar o próprio processo sem engenheiro (equipe, prazos, avisos, integrações) | construção | alto | Must | 10 configurações sem tela (NOC-2026-022) |
| 7 | Primeira resposta automática ao lead no WhatsApp | construção/teste (agente em modo avaliação) | médio | Should | NOC-2026-020; no contrato, a Noctus opera o agente (NOC-2026-021) |
| 8 | Pedir ajuda e ser atendido | mudança de processo | baixo | Must | NOC-2026-017 |
| 9 | Ver os números da própria operação (painel do gestor) | atende em parte (painel de Processos calculado dos eventos; painel do agente) | médio | Should | `products/social-wiring/backend/app/modules/processos/metricas.py` |
| 10 | Telas consistentes e que funcionem no celular | construção | alto | Should | Kit só no assistant (NOC-2026-028, 029) |
| 11 | Criar e ajustar os próprios agentes | construção | alto | Won't desta vez | A Noctus opera (modelo "Operação com agentes") |
| 12 | Garantias LGPD em contrato (contrato de operador, encarregado) | mudança de processo | médio | Must | NOC-2026-004, 008 |

Esforço em Must: itens 1, 2, 3, 4, 5, 6, 8 e 12. O item 6 sozinho pesa a maior parte, o que estoura os ~60% do canon §3.5. **Recomendação:** para o primeiro cliente, mude o processo: a Noctus faz a configuração pelo cliente durante a implantação. Assim o item 6 desce para Should, e o primeiro contrato não espera a construção.

---

## 4. Painel da Noctus: o que existe × o que o dono precisa

O dono pediu (10/12/2026) que o admin de core seja o painel de controle dele, em quatro frentes:
1. custos e receita;
2. administração de produtos, acessos e assinaturas;
3. desempenho por produto: números, falhas, lentidão;
4. base histórica refinada de cada produto.

Abaixo, o que existe hoje e de onde vem cada número. Não é desenho de solução.

### 4.1 Custos e receita

| Número | Onde aparece | De onde vem | Estado |
|---|---|---|---|
| Gasto de LLM de cada produto (por produto → agente → conversa → modelo) | `/admin/uso`; Operação > Custos (ontem, por produto) | `public.ai_usage` (migração core 091) via `/api/admin/llm-usage` (`routers/admin_llm_usage.py:40`) | **comprovado** no código e na tela; volume em produção não verificado |
| Custo do desenvolvimento (Claude Code por sessão e modelo) | `/admin/uso` | `dev_telemetry_claude` (migração 097), `services/dev_usage.py` | em produção |
| Custos por org (`cost_ledger`) | Operação > Custos (ontem e mês) | `cost_ledger` (migração 046:146); em core, só o custo diário de armazenamento grava (`services/storage_cost_service.py`) | em produção, **incompleto** |
| Uso e custo da organização na Anthropic | **nenhuma tela** (só API) | `/api/admin/usage/ai/*` (`routers/admin_ai_usage.py:61-157`), tabelas `ai_anthropic_*_daily` (migração 112) | em desenvolvimento (NOC-2026-034) |
| Orçamento de LLM por org; gasto por superfície em 24 h | sem tela no admin (só o selo do seed / a guarda interna) | `admin_llm_spend.py`; `ai_spend_24h_by_surface` (migração 116) | em desenvolvimento |
| Custo de embeddings | só ferramenta (`vector_costs_report`, `/cost-report`) | `project-history/vector-costs.ndjson` (2.215 linhas, ≈ US$ 0,83 no total) | ferramenta de engenharia |
| VPS, plano do Supabase, WAHA | **em lugar nenhum** | — | não existe (NOC-2026-033) |
| Tarifa do gateway por cobrança (bruto, tarifa, líquido) | Faturamento > Pagamentos | `billing_payments` (`billing/PaymentsSection.tsx:20-54`) | em teste (cobrança desligada) |
| MRR, ARR, assinaturas pagantes | Faturamento > Resumo; Analytics (12 meses) | `services/billing_metrics.py`; `routers/analytics.py:41-146` (MRR reconstruído das assinaturas, meses de 30 dias) | em teste; **não é dinheiro recebido** (NOC-2026-038) |
| Margem dos créditos (receita × custo do provedor por org/produto) | `/admin/creditos` > Margem | `credit_entries` × `ai_usage` (`services/credits/reports.py:110`) | em teste |
| Livros da Noctus (DRE, caixa) | `/admin/financeiro` — **vazio** | módulo financeiro do seed (`fin_*`), sem ninguém alimentando (`NOC-REMEDIATE[core-finance-billing-bridge]`) | em desenvolvimento |
| **Custo × receita por produto e por cliente** | **não existe** | — | NOC-2026-032 |

### 4.2 Administração de produtos, acessos e assinaturas

| Função | Tela | Estado |
|---|---|---|
| Produtos e licenças (criar, editar, apagar, ligar/desligar, escopo de deploy) | `/admin/products` (`AdminProducts.tsx`) | comprovado no código |
| Planos | `/admin/plans` **e** Faturamento > Planos (duas telas) | comprovado; duplicado (NOC-2026-019) |
| Assinaturas | `/admin/subs` **e** Faturamento > Assinaturas (cadastro manual, renovar, cancelar) | comprovado; duplicado |
| Usuários (listar, editar, apagar, convidar) | `/admin/users` | comprovado no código |
| Organizações (listar, editar; criar/apagar desligados de propósito) | `/admin/orgs`; lista de planos fixa no código (`AdminOrganizations.tsx:28`) | comprovado; NOC-2026-010 |
| Chaves de API, tokens, créditos (conceder/ajustar) | `/admin/api-keys`, `/admin/tokens`, `/admin/creditos` | comprovado no código |
| Painel geral (6 contadores, licenças por produto) | `/admin` | em produção; **mostra 0 quando falha** (NOC-2026-018) |

### 4.3 Desempenho por produto: números, falhas, lentidão

| O que | Onde | Estado |
|---|---|---|
| Rotinas agendadas: última execução, falhas, execuções perdidas | Operação > Rotinas (`scheduler_jobs`/`scheduler_runs`, `services/operations_service.py:144`) | comprovado; histórico curto (NOC-2026-039) |
| Saúde dos containers agora | Operação > Saúde; `/admin/fleet` (iniciar, parar, reiniciar) | comprovado; nada é guardado |
| Envios de notificação (inclui falhas) | `/admin/notificacoes` (`notification_sends`, migração 117) | comprovado |
| Vigia de rotinas que falham | `platform_watch` (e-mail ao dono) — **desligado** | em teste (`project-history/decisions/2026-12/platform-watch-pilot.md`) |
| Vigia de produção a cada 10 min | GitHub Actions `prod-watchdog.yml` (estado num arquivo JSON) | só ferramenta, sem tela |
| Frequência e falhas de deploy (DORA) | `deploy_dora` | só ferramenta |
| Lentidão (latência por rota) | `latency_report` lendo logs `req_timing` | só ferramenta; sem tabela nem tela (NOC-2026-036) |
| Erros de aplicação | Sentry no código, **sem DSN configurado** | não coletado (NOC-2026-035) |
| Desempenho do agente (ms, tokens, erros por turno) | tela de métricas do agents (`turn_metrics`), só admin, fora de core | em produção, isolado |
| Desempenho do processo de venda | painel de Processos, calculado dos eventos (`modules/processos/metricas.py`) | em produção na One |

### 4.4 Base histórica por produto

| Produto | Eventos/histórico gravado | Consolidado em algum lugar? |
|---|---|---|
| core | `ai_usage`, `cost_ledger`, `billing_payments`, `credit_entries`, `audit_logs`, `notification_sends`, `owner_briefs`, `website_events`, `pipeline_movimentos`, `dev_telemetry_*` | não: as telas somam linhas cruas a cada acesso |
| assistant | `intake_messages_eventos`, `ai_feedback_events`, `google_conexao_eventos`, `whatsapp_line_events`, `respostas_eventos`, `agent_grants_eventos` | não |
| social-wiring | ~50 tabelas de evento e retrato (`es_events` dos processos, `julia_eventos`, `fotos_eventos`, `cs_*_eventos`, `ads_*_events`, retratos de Instagram, YouTube e anúncios…) | só por módulo (painel de Processos, painel do agente) |
| agents | `turn_metrics`, `eval_*_eventos`, `agent_audit_log`, `onboarding_eventos`, `sw_canal_eventos` | só a tela de métricas do agents |
| Uso por produto (`product_usage`) | o retrato noturno **não calcula nada para os produtos ativos** | NOC-2026-037 |
| Caminho do cliente (cadastro → ativação → uso) | só `audit_logs` (`signup`) | NOC-2026-040 |

**Leitura.** Os números básicos existem (contagens, MRR teórico, gasto de LLM, rotinas). O dado bruto para um bom painel já está sendo gravado pelos produtos, como manda a regra "measurable by design". O que falta é:
- os custos que não entram (infraestrutura e Anthropic sem tela);
- a receita real;
- erros e lentidão em tela;
- a camada que consolida o histórico.

Fichas: NOC-2026-032 a 041, mais 018 e 019.

---

## 5. Plano priorizado

A ordem segue os quadrantes; dentro de cada etapa, a MoSCoW. **Quem aprova a ordem é o dono.**

### Etapa 1: ganhos rápidos (dias; nenhum exige construção grande)

| Ordem | Fichas | Must/Should | Quem |
|---|---|---|---|
| 1 | Site honesto: 001, 002, 003, 004, 005, 006 | Must | dono (texto) + tech-lead |
| 2 | Teste ponta a ponta de Processos de venda: 023 | Must | dono |
| 3 | Segurança e erros: 026, 035, 014 | Must | tech-lead |
| 4 | Lead do site com aviso e tempo-alvo: 015 | Should | dono |
| 5 | Correções pequenas: 011, 018, 024, 025 | Should | tech-lead |
| 6 | Lançamento mensal dos custos fixos: 033 | Should | dono |

### Etapa 2: projetos para poder vender (semanas)

| Ordem | Fichas | Must/Should | Meta mensurável sugerida |
|---|---|---|---|
| 1 | Abrir a empresa e o programa LGPD mínimo: 008 (+ 004 parte 2) | Must | CNPJ ativo; contrato de operador-modelo |
| 2 | Ligar a cobrança: 009, 010, 038 | Must | 1 cobrança real recebida e conciliada |
| 3 | Kit de venda do serviço e processo de suporte: 016, 017, 030 | Must | proposta, contrato e página do serviço; canal de suporte com tempo-alvo |
| 4 | Agente SDR saindo do modo avaliação, com critério: 020 | Should | % de leads com primeira resposta do agente; tempo de primeira resposta |
| 5 | Configuração do cliente sem engenheiro: 022 | Should (Must quando houver o 2º cliente) | lista de configurações sem tela = 0 |

### Etapa 3: painel do dono e qualidade (em paralelo, depois da etapa 1)

| Ordem | Fichas | Must/Should |
|---|---|---|
| 1 | Painel do dono: custo × receita × desempenho por produto: 032, 034, 036, 037, 039, 040 | Should |
| 2 | Prova em tela e padrão visual nos produtos que o cliente usa: 028, 029, 027 | Should |
| 3 | Assistente de primeiro uso e cliente criando agentes: 012, 021 | Could / Won't desta vez |
| 4 | Lote "depois": 013, 019, 041; site legível sem JS: 007; marketing da Noctus: 031 | Could |

**Linha de base desta auditoria (para medir a fase 8):**
- 0 clientes externos;
- R$ 0 de receita registrada;
- 0 casos de venda encerrados ponta a ponta na plataforma;
- 0 contatos do agente SDR em produção (26/11);
- 41 achados abertos;
- 333 achados de nível de acesso abertos;
- 0 de 5 processos de negócio escritos.

---

## 6. O que não foi possível verificar (vira pergunta ao dono)

1. O estado de produção de: modo da cobrança e chaves, preços em `plans`/`plan_prices`, chaves de e-mail e anti-robô, número de WhatsApp do site, `status_pagina` atual, modo avaliação do agente SDR.
2. Se o agente SDR atendeu algum lead real depois de 26/11/2026.
3. Volumes reais nas tabelas de evento (uso por produto, leads do site, cadastros).
4. Se alguma organização além da One usa os produtos.
5. Se as correções rev7/rev8 de Processos de venda já foram testadas ao vivo.
6. A região de hospedagem do banco (a afirmação "dados no Brasil").
7. Se a landing antiga (`pages/Landing.tsx`) ainda é alcançável.
8. As páginas internas do site renderizadas com JavaScript (lidas pelo código, não no navegador).
