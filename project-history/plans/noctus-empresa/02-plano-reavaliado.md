# Plano para a NoctusAI virar empresa, reavaliado — 02

> **Status:** para o owner decidir · 11/12/2026 (sexta) · recomenda; quem decide é o owner.
> **O que faz:** reavalia o plano atual à luz do estudo `01-tipo-e-estrutura-de-empresa.md` (mesma pasta) e das decisões do owner de 11/12/2026. Não refaz nenhum documento; diz o que fica, o que muda e o que faltava.
> **Fontes (todas internas; caminhos a partir da raiz do repositório):**
> - [E] estudo: `.claude/worktrees/noctus-company-structure/project-history/plans/noctus-empresa/01-tipo-e-estrutura-de-empresa.md`
> - [CNPJ] `.claude/worktrees/plano-abertura-cnpj/project-history/plans/abertura-cnpj/plano-abertura-cnpj.md`
> - [MN] `.claude/worktrees/business-model-v0/project-history/plans/modelo-de-negocio/modelo-de-negocio-v0.md`
> - [PQ] `…/modelo-de-negocio/perguntas-para-o-owner.md` (P1–P28)
> - [AC] `…/modelo-de-negocio/auditoria-ciclos-produto.md`
> - [IA] `…/modelo-de-negocio/cenarios-margem-ia.md`
> - [PB] `…/modelo-de-negocio/playbook-diagnostico-gratuito.md` (Q1–Q8) e `roteiro-reuniao-diagnostico.md`
> - [ME] `…/modelo-de-negocio/metodologia-especificacao-proposta.md` (M1–M4)
> - [GP] `git show origin/feat/noctus-self-management-spec:project-history/plans/noctus-gestao-propria/spec.md` (ainda não está no `dev`)
> - [AUD] `git show origin/feat/noctus-audit-2026-12:project-history/consultoria/2026-12/auditoria-noctus.md` e `registro-de-achados-noctus.md` (fichas NOC-2026-0xx)
> **Legenda:** 🟢 feito ou decidido · 🟡 em andamento hoje · 🔴 falta · 🏠 proposta deste documento.

---

## 0. Resposta curta

1. **O plano atual está certo no rumo e incompleto como empresa.** Os 8 critérios do [CNPJ] cobrem bem o **produto** (critérios 1–7). Mas resumem a **empresa** inteira num critério só, o 8 ("rotinas, KPIs, servidor"). Pelas 12 áreas do estudo, 5 não aparecem no plano: governança, implantação, pessoas/agentes, dados/BI e operações/segurança.
2. **O tipo de empresa não muda o foco; muda as métricas e os limites.** A NoctusAI é uma **SaaS vertical nascida com IA, com implantação produtizada** ([E] §1.2). "Produtora de sistemas de gestão" continua sendo a frase **pública** (decisão do owner; texto final na P18). **Por dentro**, a empresa é gerida como SaaS: a receita que vale é a assinatura, e o serviço precisa de teto (≤ 40% no ano 1, < 20% no ano 2). A oferta sob medida por cliente é o ponto onde a empresa pode virar software house sem perceber (§6, R1).
3. **Três contas do plano precisam ser corrigidas agora:**
   - **Margem da IA.** O owner fixou margem 0,5 com colchão de câmbio (preço v3 em produção). Isso dá ≈ 50% de lucro **sobre o custo real**, ou ≈ 30% da receita de IA ([IA] §0, §2.1). O KPI do [CNPJ] §5 ("margem da IA ≥ 50%") e o do [E] §3.3 ("≥ 45% sobre o preço") contradizem a decisão e devem ser reescritos (§5).
   - **A aba "Margem" do Core** mostra ~42% quando o real é ~30% ([IA] §6.3). O painel não pode ler essa conta.
   - **O MRR do admin é calculado, não recebido** (NOC-2026-038). O painel precisa ler a receita **recebida**.
4. **Cabe em 10/01 com corte explícito.** Com 2–3 engenheiros e o recesso no meio, o conjunto "pronta" (§2) só fecha se:
   - o painel vier em duas ondas;
   - a venda do Social Wiring for liberada depois dos consertos (o **teste** das promessas continua antes do CNPJ);
   - o onboarding do Assistant puder sair com prazo prometido em vez de self-service puro (AC-A05 já prevê isso).
5. **Atenção de calendário: 10/01/2027 é domingo.** 🏠 Tratar 10/01 como **data do go/no-go**, com o protocolo da REDESIM em 04/01 (segunda). A emissão do CNPJ sai quando a Junta devolver.

---

## 1. Veredito sobre o plano atual, área por área (as 12 áreas de [E] §2.1)

| # | Área | O que fica | O que muda | O que faltava |
|---|---|---|---|---|
| 1 | **Estratégia e governança** | Prioridades do [CNPJ] §1 (Core como painel → Assistant → SW; dormentes fora). Modelo de negócio v0 como base. | O posicionamento passa a ter duas camadas: **público** "produtora de sistemas de gestão" (P18) e **gestão interna** "SaaS vertical" (métricas de ARR, teto de serviço). | **Log de decisões** (`noctus.dev.decision_log`) com as decisões de 11/12. **Roadmap do 1º trimestre** com o gatilho do 2º mercado. Revisão mensal de 1 h. Nada disso está no plano. |
| 2 | **Produto e P&D** | Critérios 2, 3 e 4; os AC numerados ([MN] §7); a ordem de codificação ([MN] §11) e os menores conjuntos ([AC] §5). | **Nova regra do owner: toda entrega fecha com smoke ao vivo pela UI real.** Isso vira portão (R-09). A metodologia E0–E12 ([ME]) entra como espinha dos projetos, com piloto interno (M2). | Meta de sucesso medida por feature (só o [MN] §8 tem, em nível de empresa). Página "em teste / planejado" honesta (está no critério 5, sem dono). |
| 3 | **Engenharia e infra** | Madura ([AUD] §1). "Servidor e banco dimensionados" (critério 8). | "Dimensionar" passa a ser **medir o custo de infra por cliente**, principalmente o WAHA por linha do Assistant: ~17% do preço contra 5% de mediana ([E] §1.3). | Sentry com DSN (NOC-2026-035). Dois achados graves de acesso (NOC-2026-026). Teste de restauração do backup. |
| 4 | **Marketing** | Landing (critério 5). | A landing passa a ter **duas portas** (decisão do owner): planos públicos (white label: Assistant e SW, cada um em "créditos" e "IA inclusa") e **"agendar diagnóstico gratuito"** (sob medida, sem preço). Entra um **teste de tráfego** pequeno. | Conta Meta da própria Noctus ligada ao funil; origem "anúncio" no lead ([PB] §7.1); calendário mínimo de conteúdo (NOC-2026-031). Nenhum agente de marketing. |
| 5 | **Vendas** | "Card ganho vira assinatura" ([CNPJ] S3). Playbook e roteiro do diagnóstico ([PB]). | Funil oficial: **tráfego → reunião → proposta**. As etapas do playbook viram linhas do funil do Core. Preço sob medida por cliente pelo método de [PB] §6.3. | Modelo de proposta pronto para uso. Ponte ganho → assinatura (`NOC-REMEDIATE[core-funnel-ganho-bridge]`). Quem faz o SDR da própria Noctus. |
| 6 | **Implantação** | Diagnóstico dentro da implantação ([MN] §0); [PB] separa diagnóstico gratuito de descoberta paga. | Implantação **produtizada**: SOW com teto de horas e "fora do escopo"; preço público por faixa no white label; por cliente no sob medida. | **Ausente do plano do CNPJ.** SOW padrão, checklist, evento de horas por implantação ([MN] §8 🔴) e cobrança avulsa com nota (E-16/E-17). |
| 7 | **Sucesso do cliente e suporte** | Critério 7: agente Suporte separado, com ticket (decisão do owner). | Junto do agente: **tempo-alvo de primeira resposta** publicado e passagem para humano. | Revisão de saúde mensal por cliente (estágio E1). Nenhum agente de CS; o Suporte cobre a primeira linha. |
| 8 | **Finanças e impostos** | Parte B do [CNPJ] inteira: SLU, Simples Anexo III pelo Fator R, Asaas, NFS-e, calendário e plano de contas. | KPI da margem da IA reescrito (§0.3). DRE com IA (incluindo IOF e câmbio) e infra como **custo direto**. Categoria "pré-CNPJ" ([GP] §7.3). | Recorrência de custos fixos (NOC-2026-033). Coluna de margem líquida ([IA] §6.3). Conciliação gateway × caixa como rotina mensal. |
| 9 | **Jurídico e LGPD** | Parte A do [CNPJ]: kit de contratos, J-001 antes de abrir, J-003/J-007/J-010 antes do 1º cliente. | **Indicar o encarregado mesmo dispensado**, por ato formal ([E] §4.2), o que fecha NOC-2026-004. | As 4 peças de [E] §4.3: lista de suboperadores, termos dos créditos de IA, SOW produtizado e contrato com a One. ROPA mínimo. Retenção após o cancelamento (P14). |
| 10 | **Pessoas e agentes** | — | Os agentes contam como "equipe": cada um com ficha, dono, limites e métricas. | **Ausente do plano.** `implantador` só existe em `~/.claude/agents/`; o `consultor-de-erp` está numa worktree, não no `dev` ([ME] L10). Faltam o registro das horas do owner por área e a avaliação periódica (evals). |
| 11 | **Operações, TI e segurança** | Parte do critério 8. | — | Lista de fornecedores e suboperadores (Anthropic, Supabase, VPS, Meta/WAHA, Asaas). Plano de incidente com o prazo da ANPD. Backup testado. |
| 12 | **Dados e BI** | "Métricas lidas de agregados, não de eventos crus" ([CNPJ] §5) e o caminho evento → resumo → painel ([GP] §3.1). | O órgão de agregados vem **antes** do que a [GP] previa (lá é a P3), numa versão fina só para a onda 1 (§5). Ponto para o `architect` ratificar. | Definição escrita de cada métrica. Eventos que não existem: ticket, horas de implantação, `go_live`, cadastro/ativação (NOC-2026-040). |

**Resumo do veredito:**
- **Fica:** o foco, a data, os critérios 1–7, as Partes A e B, o modelo v0, o playbook.
- **Muda:** a margem da IA, a leitura do MRR, as duas portas da landing, o smoke ao vivo como portão, o painel em duas ondas e "dimensionar" virando "medir por cliente".
- **Faltava:** governança, implantação produtizada, pessoas/agentes, segurança operacional, definição das métricas e o teto de serviço.

---

## 2. Checklist revisado: "NoctusAI pronta"

Substitui os 8 critérios e a §5 ("100% estruturada") do [CNPJ]. Os 8 continuam dentro dele; a coluna "Antes" mostra de onde veio cada item.

**Quando:**
- **B** = bloqueia o go/no-go de 10/01;
- **C** = antes do primeiro cliente pagante de fora;
- **E1** = mínimo do estágio "1–3 clientes" ([E] §3.1).

**Regra geral (R-09):** item de produto só fica verde com smoke ao vivo pela UI real e a prova anexada.

| # | Área | Item | Evidência / portão | Quando | Antes |
|---|---|---|---|---|---|
| R-01 | Estratégia | Modelo v0 aprovado com as decisões de 11/12: IA na chave da plataforma; créditos por org, em R$; margem 0,5 com colchão; dois planos lado a lado; diagnóstico gratuito; sob medida por cliente; white label público | v0 revisado; as perguntas que travam respondidas (P1, P4, P6, P7, P10, P13); linha no log de decisões | B | crit. 1 |
| R-02 | Estratégia | Log de decisões vivo: decisões de 11/12 + pendentes, cada uma com a métrica que diria que estava errada e a data de revisão | `noctus.dev.decision_log` com ≥ 10 linhas | B | novo |
| R-03 | Estratégia | Roadmap do 1º tri/2027 com dois gatilhos: 2º mercado só com ~10 clientes de fora e NRR medido; teto de serviço ≤ 40% no ano 1 | arquivo da skill `noc-roadmap` | C | novo |
| R-04 | Produto | Planos e direitos codificados: Assistant e SW, cada um em "créditos" e "IA inclusa"; uma fonte de preço; franquia creditada a cada pagamento; carteira desde o 1º pagamento (E-01, E-02 mínimo, E-07, E-12) | testes de contrato + smoke do checkout no sandbox | B | crit. 2 |
| R-05 | Produto | Core (casca) fecha: cadastro → checkout → licença → cancelamento revoga → `/sem-acesso` | smoke ao vivo | B | crit. 3 |
| R-06 | Produto | Assistant fecha AC-A01..A15 ([MN] §7.1); onboarding sem engenheiro **ou** prazo prometido e aviso ao time (AC-A05) | e2e + smoke ao vivo | B | crit. 3 |
| R-07 | Produto | Social Wiring: promessas testadas ao vivo e lista do que quebra. A venda do SW só abre depois dos consertos 9, 12 e 13 de [AC] §5 | relatório do teste (B); consertos com smoke (C) | B / C | crit. 3 |
| R-08 | Produto | Padrão de telas, passos 1–3, com os gates ligados | gates no CI | B (passo 1) / C (2–3) | crit. 4 |
| R-09 | Produto | **Smoke ao vivo em toda entrega** (decisão do owner) | prova (gif ou print) no dossiê ou no PR de 100% das fatias de dez/jan | B | novo |
| R-10 | Engenharia | Sentry com DSN em produção; NOC-2026-026 fechado; backup restaurado num teste | erro de teste visto no Sentry; achados fechados no `findings_ledger`; registro do restore | B | crit. 8 |
| R-11 | Engenharia | Custo de infra por cliente medido (VPS, Supabase, WAHA por linha) e lançado como recorrência | número por cliente no painel | B | crit. 8 |
| R-12 | Marketing | Landing com duas portas (planos públicos e "agendar diagnóstico"), área "em teste / planejado" e nenhuma afirmação sem prova (NOC-001..006) | smoke ao vivo + texto revisado pelo `legal-advisor` (P18, Q5) | B | crit. 5 |
| R-13 | Marketing | Teste de tráfego: campanha Meta da própria Noctus, com UTM até o card `novo` e a reunião | custo por reunião agendada medido | C | novo |
| R-14 | Vendas | Funil com as etapas do playbook (Reunião agendada, Diagnóstico feito), origem "anúncio", motivo "não compareceu"; **ganho → assinatura ou link de pagamento** | um card de teste vai de `novo` a ganho e gera assinatura, ao vivo | B | crit. 5, §5 |
| R-15 | Vendas | Modelo de proposta ([PB] §5.2) + método de preço por cliente ([PB] §6.3) com valor-hora fixado (Q3) | uma proposta-piloto no dossiê interno (M2) | C | novo |
| R-16 | Implantação | SOW produtizado (teto de horas, "fora do escopo"), checklist de implantação e evento de horas por implantação | SOW revisado pelo OAB; evento gravando | C | novo |
| R-17 | Implantação | Cobrança avulsa da implantação com NFS-e (E-16/E-17), ou caminho manual pelo Asaas validado com o `accountant` | uma cobrança no sandbox | C | novo |
| R-18 | Suporte | Agente Suporte (não é a Bia) no balão do Core e do Assistant; abre ticket no banco, notifica e passa para humano; tempo-alvo de primeira resposta publicado | smoke ao vivo; ticket com eventos | B (ou o recuo da P19) | crit. 7 |
| R-19 | Suporte | Revisão mensal de saúde por cliente: uso, tickets, saldo de IA, pagamento | 1ª revisão da One registrada | E1 | novo |
| R-20 | Finanças | Sandbox completo (recorrência, falha, suspensão, cancelamento, estorno) + automações ligadas no teste + conciliação CSV × livro-caixa | roteiro de [CNPJ] Parte B §4 com os resultados | B | crit. 6 |
| R-21 | Finanças | CRC contratado; calendário fiscal com lembretes; pró-labore definido (P26); conta PJ no dia 1 | contrato com o CRC; lembretes criados | B | crit. 8 |
| R-22 | Finanças | DRE mensal com IA (incluindo IOF e câmbio) e infra como custo direto; margem líquida da IA; categoria pré-CNPJ | DRE de dezembro fechado em janeiro | C | novo |
| R-23 | Jurídico | J-001 (objeto e CNAE) revisado pelo OAB | parecer | B | Parte A |
| R-24 | Jurídico | Kit de contratos + as 4 peças de [E] §4.3 + política de privacidade (controladora × operadora); J-003, J-007 e J-010 | rascunhos prontos (B); texto revisado pelo OAB (C) | B / C | Parte A |
| R-25 | LGPD | Encarregado indicado por ato formal; canal do titular no site; ROPA mínimo | ato assinado; página publicada | C | novo |
| R-26 | Pessoas/agentes | Ficha de cada agente que trabalha na empresa (papel, dono, limites, métricas, evals); `implantador` e `consultor-de-erp` integrados ao `dev` | arquivos no `dev`; evals verdes | C | novo |
| R-27 | Pessoas | Horas do owner por área, registradas toda semana | 4 semanas registradas | E1 | novo |
| R-28 | Operações | Lista de fornecedores e suboperadores + plano de incidente (prazo da ANPD) | documento + lembrete | C | novo |
| R-29 | Dados/BI | **Painel onda 1** (§5) no Core, lendo agregados, com os mesmos números do resumo diário | smoke ao vivo + teste painel = resumo | B | crit. 8 |
| R-30 | Dados/BI | Definição escrita de cada métrica ([E] §3.3, com a margem da IA corrigida) | registro das métricas no órgão de agregados | B | novo |
| R-31 | Operação | Rituais: briefing diário (`noc-daily-ops`), revisão semanal, fechamento mensal | 2 semanas seguidas cumpridas antes de 10/01 | B | crit. 8 |

**Regra do go/no-go (🏠):**
- **Go** se todos os itens B estão verdes, ou se o recuo de cada um foi aceito pelo owner e está no log de decisões.
- **Ordem de corte, se faltar capacidade:**
  1. R-06 sai com prazo prometido (AC-A05), sem self-service puro;
  2. R-29 cai para 4 KPIs: MRR recebido, receita por linha, custo e margem líquida da IA, funil;
  3. R-08 fica só no passo 1;
  4. R-18 usa o recuo da P19 (suporte humano por WhatsApp, agente logo depois).
- **Nunca cortar:** R-04, R-05, R-09, R-14, R-20, R-21 e R-23. Sem eles não se cobra certo, não se vende nem se abre a empresa.

---

## 3. Roteiro revisado até 10/01/2027

**Restrição da máquina:** no máximo 2–3 engenheiros em paralelo (🏠):
- **Faixa A, cobrança e direitos:** `backend-engineer`.
- **Faixa B, ciclos do Assistant e do SW + Suporte:** `ai-engineer` / `product-engineer` + `frontend-engineer` em sequência, nunca juntos.
- **Faixa C, dinheiro e painel:** só nas semanas S2–S3, quando A e B estão em teste, não em construção.

Os assessores (`legal-advisor`, `accountant`, `product-manager`) rodam como trabalho de documento, curto, e não ocupam faixa de engenharia. Toda fatia passa pela fila de merge e fecha com smoke ao vivo (R-09).

### S0 · sex 11 – dom 13/12: o que já está feito e o que está em andamento

**Feito** 🟢 (documentos; nenhum ainda no `dev`):
- [CNPJ], [MN], [PQ], [AC], [IA], [PB], [ME], [GP], [AUD] e [E].

**Feito no código** 🟢:
- o motor de cobrança (máquina de estados, webhooks, licença, `onboard_manual`), mas desligado;
- carteira de IA, recarga e alertas;
- funil NOC (`noc_funnel.py`);
- órgão `helpChat` do seed;
- `noc-daily-ops` e `decision_log`;
- preço de IA v3 em produção (margem 0,5 com colchão de câmbio, segundo o owner).

**Em andamento hoje à noite** 🟡 (branches ainda fora do `dev`):
- `feat/billing-cancel-and-lifecycle-events`: cancelamento pelo caminho novo + eventos de assinatura e licença. Fecha [AC] §5 itens 3 e 8 e é a base do MRR recebido e do churn.
- `feat/ai-platform-key-only`: IA só com a chave da plataforma, sem BYOK de cliente ([MN], adendo).
- `feat/ai-credit-header-topup`: o crédito em R$ no cabeçalho + Recarregar, no Core, no Assistant e no SW.
- `feat/project-method-templates`: modelos de especificação + dossiê-piloto (M1/M2). Ainda sem commit na worktree.

**Na fila de merge ou abertos:**
- `feat/site-claims-proven-only` (site honesto, NOC-001..006);
- `feat/screen-standard-step1` (padrão de tela, passo 1);
- `feat/processos-kanban-arrastar`.

**Do owner:** responder as perguntas que travam (P1, P4, P6, P7, P10, P13; P21–P23, P26; Q2, Q3) e escolher o CRC e o OAB.

### S1 · 14–20/12

- **Empresa:**
  - CRC e OAB contratados;
  - consulta de viabilidade;
  - busca no INPI;
  - J-001 com o OAB (prazo: 22/12);
  - rascunho do ato do encarregado;
  - lista de fornecedores.
- **Produto:**
  - **A:** uma fonte de preço + planos reais, cada um com as variantes "créditos" e "IA inclusa", + franquia na carteira (R-04).
  - **B:** contrato do agente Suporte e do ticket (skill `noc-contract-first`) + token do SW por org emitido pelo Core ([AC] §5 item 5).
  - **Tech-lead:** Sentry DSN e NOC-026 (R-10); colocar no `dev` as 4 branches em andamento, com smoke.
- **Go-to-market:**
  - site honesto no ar;
  - textos da landing com as duas portas (`product-manager` + `legal-advisor`, P18/Q5);
  - conta Meta da Noctus ligada.
- **Operação:**
  - log de decisões semeado (R-02);
  - briefing diário + 1ª revisão semanal (R-31 começa);
  - definição das métricas (R-30).
- **Portão:** R-04 com teste de contrato; R-10 verde.

### S2 · 21–27/12 (Natal na sexta: semana de 4 dias)

- **Empresa:**
  - rascunho do contrato social;
  - rascunhos do kit de contratos + as 4 peças + política de privacidade (R-24, `legal-advisor`).
- **Produto:**
  - **A:** sandbox completo, automações ligadas no teste, `past_due` e `grace` só leitura (E-08..E-10), ponte ganho → assinatura (R-14, R-20).
  - **B:** agente Suporte v0 no Core e no Assistant (R-18); botão "ligar módulo" de Leads.
  - **C (abre):** P0 da [GP] (org real "NoctusAI") + recorrência de custos fixos + custo de infra por cliente (R-11).
  - **Teste ao vivo das promessas do SW** (R-07, parte B): o owner usa; o tech-lead registra a lista.
- **Go-to-market:** construção da landing (R-12); etapas do funil como linhas (R-14).
- **Operação:**
  - piloto do dossiê num projeto interno (M2 = a);
  - desenho do órgão de agregados aprovado pelo `architect`.
- **Portão:** roteiro do sandbox com todos os casos passando; Suporte abrindo ticket ao vivo.

### S3 · 28/12 – 03/01 (Ano-Novo na sexta)

- **Empresa:** e-CPF; contrato social assinado; OAB começa J-003/J-007; J-010 decidida.
- **Produto:**
  - **A:** smoke da jornada do Assistant AC-A01..A15 no sandbox (R-06); cobrança avulsa de implantação, ou o caminho manual validado (R-17).
  - **B:** consertos do Assistant que o smoke achar; SW, itens 12 e 13 de [AC] §5 (se couber; senão vai para C).
  - **C:** órgão de agregados fino + painel onda 1 (R-29).
- **Go-to-market:**
  - landing no ar (R-12);
  - campanha de teste montada (texto de [PB] §2, sem preço);
  - modelo de proposta (R-15).
- **Operação:** 2ª revisão semanal; fechamento de dezembro (pré-CNPJ).
- **Portão:** painel mostrando MRR = 0 de verdade, lido de agregados; landing com smoke.

### S4 · 04–10/01

- **Empresa:**
  - **seg 04/01:** protocolo REDESIM (DBE + Junta);
  - inscrição municipal e Simples na inscrição assim que o CNPJ sair;
  - e-CNPJ, conta PJ, KYC no Asaas.
- **Produto:**
  - ensaio geral da cobrança: da One em sandbox até a NFS-e de teste;
  - consertos finais;
  - nenhuma feature nova depois de quarta (07/01).
- **Go-to-market:** teste de tráfego no ar (R-13) com verba pequena; as reuniões ficam para depois do CNPJ.
- **Operação:**
  - **sex 08/01: go/no-go** com o checklist §2;
  - decisão registrada no log.
- **10/01 (domingo):** data-alvo da empresa aberta. A 1ª cobrança real da One + a 1ª NFS-e acontecem no 1º dia útil depois do CNPJ (P20).

### Depois de 10/01

- **até 20/01:** marca no INPI; domínios no CNPJ; política publicada.
- **jan:** primeiras reuniões de diagnóstico; SW liberado para venda quando R-07 fechar.
- **15–20/02:** 1º PGDAS-D/DAS e DCTFWeb.
- **01–31/03:** decidir o "Simples híbrido".
- **Dia 60 após o 1º cliente de fora:** revisar a margem da IA e a franquia ([IA] §5).

---

## 4. Donos por área

**Dono humano de tudo: o owner.** A coluna "Executa" diz quem faz o trabalho.

| Área | Executa (existe) | Lacuna | Recomendação |
|---|---|---|---|
| Estratégia | `product-manager`, `product-architect`, `council-chair`/`councillor`; skills `noc-roadmap`, `noc-council`, `noc-questionnaire`; `decision_log` | — | usar o `noc-council` nas decisões grandes (preço, teto de serviço, 2º mercado) |
| Produto | `product-manager`, `product-designer`, `product-architect`, `product-analyst`; skills `noc-contract-first`, `noc-wiring-audit`, `ui-ux-rules` | — | o smoke ao vivo fica com o tech-lead (Claude in Chrome) ou com o owner |
| Engenharia | os 6 engenheiros + `product-engineer`; skills `noc-ship`, `noc-steward` | — | — |
| Marketing | skills `noc-meta-ads-report`, `noc-ig-analysis`; `diretor-de-edicao` | **sem agente** | agente de marketing **depois** da 1ª rodada de tráfego (prioridade 4) |
| Vendas | `implantador` (rascunhos na voz do owner, nunca envia); funil do Core | **sem agente** | SDR da Noctus = a **Julia configurada no funil da própria Noctus**, depois de provar na One (NOC-017/020). Não criar um agente de dev (prioridade 3) |
| Implantação | `implantador`, `consultor-de-erp`; skills `noc-operation-discovery`, `noc-new-agent` | os dois agentes estão fora do `dev` | **promover para o `dev`**, não criar outro (R-26) |
| CS / suporte | `ops-steward` (triagem interna), `product-analyst` | **agente Suporte não existe** | **agente Suporte** no produto `agents` (prioridade 1) |
| Finanças | `accountant`; skill `noc-tax-params`; `finance_params_staleness` | CRC humano | contratar o CRC (R-21) |
| Jurídico / LGPD | `legal-advisor`, `security`, `agents-security`, `compliance-reviewer`; `lgpd_list` | OAB humano; encarregado | contratar o OAB; owner como encarregado (R-25) |
| Pessoas / agentes | `agent-creator`, `ai-engineer`; skills `noc-new-agent`, `noc-iterate`, `agent-architecture-audit` | horas do owner não registradas | registro semanal (R-27) |
| Operações / segurança | `security`, `devops-engineer`, `ops-steward`; skills `noc-security-audit`, `noc-daily-ops` | — | — |
| Dados / BI | `product-analyst`, `architect`; `platform_metrics`, `owner_digest`, `process_cost` | órgão de agregados | Faixa C (S2–S3) |

**Agentes novos, em ordem de prioridade:**

1. **Suporte** (agente do produto, no `agents`). Criado pelo `agent-creator` com a skill `noc-new-agent`; o `ai-engineer` faz os evals.
   - **Faz:** responde dúvidas de uso, abre ticket, passa para humano e avisa o owner.
   - **Não faz:** promessa comercial; mexer em dado do cliente.
   - **Métricas:** primeira resposta, % de tickets resolvidos sem humano, reaberturas.
   - É o critério 7 e a primeira linha de CS.
2. **Pesquisador de mercado** (`.claude/agents/pesquisador-de-mercado.md`, assessor só leitura, método `noc-research`). Foi pedido pelo owner, e a repetição já existe: [MN] §4.1, [E] §5 e o mapa de mercado de [PB] §9.3 (N = 3).
   - **Faz:**
     - mapa de mercado por vertical;
     - confirmação dos preços dos concorrentes (hoje 🟡, de blog);
     - tamanho e perfil das imobiliárias para a segmentação dos anúncios;
     - o dossiê do gatilho do 2º mercado.
   - **Não faz:** contato com empresas; dado pessoal.
3. **SDR da Noctus.** Não é um agente novo. É a Julia no funil da Noctus, depois da prova na One. Até lá, o owner faz as reuniões e o `implantador` rascunha as mensagens.
4. **Marketing** (assessor). Plano, calendário e textos de anúncio; lê as campanhas com a skill `noc-meta-ads-report`. Criar quando a 2ª campanha repetir o trabalho (regra N ≥ 2).
5. **CS dedicado:** não agora. Suporte + revisão mensal pelo `product-analyst` bastam até o estágio E2 (4–10 clientes, [E] §3.1).

---

## 5. O quadro de métricas: o que construir primeiro no painel do Core

**Regras do painel:**
- o painel lê **só agregados**, numa versão fina do órgão da [GP] §2.8;
- os mesmos números aparecem no resumo diário;
- MRR e serviço **nunca somados**;
- receita **recebida**, não reconstruída (NOC-2026-038).

**Agregados novos (grão diário):**
- `receita_dia` (org, produto, linha: assinatura / implantação / créditos);
- `custo_dia` (org, produto, tipo: IA / infra / gateway / certidões);
- `funil_dia`;
- `suporte_dia`.

A margem mensal sai desses quatro.

### Onda 1 (até o go/no-go de 08/01)

| KPI | Fórmula | Eventos / fonte | Existe? |
|---|---|---|---|
| **MRR recebido** + assinaturas por estado | soma das mensalidades ativas e pagas (anual ÷ 12), sem implantação nem créditos | `subscription_eventos` e `license_eventos` (🟡 branch de hoje), `billing_payments`, `payment_events` | 🟡 eventos chegando; 🔴 agregado |
| **Receita por linha + % de serviço** | implantação ÷ receita total; alvo ≤ 40% no ano 1 | `billing_payments` com a linha; a cobrança avulsa (E-16) não existe | 🔴 linha "implantação" |
| **Custo de IA e margem líquida da IA** | (receita de créditos pagos − custo × (1 + IOF) × câmbio real − DAS − gateway) ÷ custo real. **Alvo: ≥ 50% sobre o custo (≈ 30% da receita)** | `ai_usage` (com o **produto cobrado**, [IA] §6.2), `credit_entries` (pago × concessão), versão de `credit_pricing` | 🟢 dados; 🔴 coluna líquida e atribuição do `agents` |
| **Margem bruta por cliente** | (mensalidade + créditos − IA − infra rateada − gateway) ÷ receita; alvo ≥ 70% na assinatura | os anteriores + recorrência de custos fixos (NOC-033) + WAHA por linha + `book_fee` | 🔴 infra |
| **Funil** | leads → reuniões agendadas → realizadas → propostas → ganhos; custo por reunião agendada | `pipeline_movimentos`, `website_leads` (origem "anúncio" a criar), `ads_kpis` (Meta) | 🟢 movimentos; 🔴 origem e etapas |
| **Suporte** | tickets abertos; tempo da 1ª resposta | `ticket_eventos` (novo, junto do agente Suporte) | 🔴 |
| **Caixa e runway** | saldo; caixa ÷ burn | lançamentos do financeiro da org NoctusAI (P0/P1 da [GP]), categoria pré-CNPJ | 🔴 ponte cobrança → financeiro |

### Onda 2 (estágio E1, a partir dos primeiros clientes)

| KPI | Eventos / fonte que faltam |
|---|---|
| Churn de logo; GRR/NRR (precisa de ≥ 3 meses) | `subscription_eventos` (cancelado, contração, expansão) |
| CAC e payback | `ads_kpis` + horas do owner em venda (registro semanal, R-27) |
| Horas por implantação; dias do ganho ao go-live | evento `implantacao_horas` e evento `go_live` (M4) — novos |
| Tempo até o primeiro valor (≤ 24 h no Assistant) | eventos de cadastro, ativação e 1ª resposta (NOC-2026-040) |
| Infra % da receita (alvo ≤ 10%) | `custo_dia` tipo infra |
| Saúde por produto (no ar, p95, erros) | `saude_dia` alimentado por watchdog, latência e Sentry ([GP] P3) |
| Uso da franquia; % de clientes "IA inclusa" acima do uso justo | `credit_entries` com origem "franquia"; limite por plano |

---

## 6. Riscos e mitigação

| # | Risco | Sinal | Mitigação |
|---|---|---|---|
| R1 | **Virar software house.** O sob medida por cliente faz a receita de serviço passar de 30% e o código ganhar `if org == cliente` | % de serviço no painel; pedido "só para este cliente" | Teto de serviço no log de decisões (≤ 40% no ano 1, < 20% no ano 2). Todo pedido sob medida vira configuração ou órgão do seed, ou é recusado. Implantação com SOW e teto de horas. Piso do sob medida ≥ o plano público ([PB] §6.3) |
| R2 | **Margem da IA menor que parece.** Aba "Margem" superestima (~42% × ~30%); tributos da importação do serviço (CRC); spread do cartão PJ; Opus custa 2,5×; usuário pesado no "IA inclusa" do Assistant (até 23% do plano) | margem líquida < 50% sobre o custo; p90 de IA > 25% da mensalidade | Margem líquida como KPI oficial. Modelo padrão Sonnet/Haiku, escolhido pela Noctus (chave da plataforma). Uso justo no "IA inclusa" a 3× o volume estimado. Revisão no dia 60. Nova versão de `credit_pricing` quando o CRC fixar os tributos |
| R3 | **Infra do Assistant.** Um container WAHA por linha ≈ 17% do preço ([E] §1.3) | infra % da receita > 10% | Medir em S2 (R-11) antes de fixar o preço do Assistant. Preço por linha (P1 = a). Se passar de 10%: preço mínimo maior ou WAHA multi-sessão como projeto do 1º tri (ver O5) |
| R4 | **Capacidade do fundador.** Diagnóstico (1 h + análise), implantação (12–30 h), suporte e as decisões de abertura, tudo numa pessoa, com o recesso no meio | horas por área > 20 h/semana em serviço; SLA da proposta perdido | Qualificação antes da reunião (Q2). Agentes preparam e o owner só decide (`implantador`, `consultor-de-erp`, Suporte). Teto de 2–3 diagnósticos por semana em janeiro. Gatilho E2 para o 1º reforço humano (J-005) |
| R5 | **Prazo do CNPJ.** Recesso na Junta e na Prefeitura; 10/01 cai num domingo | viabilidade sem resposta até 22/12 | Protocolo na seg 04/01; 10/01 é go/no-go, não data de emissão. Nada do produto depende do número do CNPJ antes da 1ª cobrança real |
| R6 | **Prova fraca.** A One é parte relacionada; a Julia teve 0 contatos em produção contra 490 leads (26/11) | 0 clientes de fora em 90 dias | Site só com o que é comprovado (NOC-001). Teste de tráfego para achar os 3 de fora ([MN] §8). A Julia vira SDR da Noctus só depois de medida na One |
| R7 | **LGPD: tratamento de alto risco.** Agentes respondendo leads de muitas imobiliárias podem tirar o tratamento de pequeno porte ([E] §4.2) | dezenas de clientes; dado sensível | Encarregado indicado agora (R-25); ROPA; reavaliar com o `legal-advisor` a cada +10 clientes |
| R8 | **Máquina e fila de merge.** Mais de 3 engenheiros trava a máquina; artefatos derivados acoplam fatias paralelas | fila parada; fatias ejetadas | Três faixas fixas (§3); Faixa C só em S2–S3; um steward de CI; congelamento de features em 07/01 |
| R9 | **Dispersão.** Produtos dormentes ou um 2º mercado antes da hora | trabalho em produto `ativo=false` | Gatilho do 2º mercado no roadmap (R-03); dormentes com zero trabalho (regra da casa) |

---

## 7. As 10 próximas ações, em ordem

| # | Ação | Dono | Tamanho |
|---|---|---|---|
| 1 | Responder as perguntas que travam: P1, P4, P6, P7, P10, P13 (código); P21–P23, P26 (CNPJ); Q2, Q3 (preço sob medida); O1–O3 abaixo | owner | S |
| 2 | Contratar o CRC e o OAB; iniciar viabilidade, busca no INPI e J-001 | owner (com `accountant` e `legal-advisor` preparando) | S |
| 3 | Colocar no `dev` as 4 branches de hoje + `site-claims-proven-only`, cada uma com smoke ao vivo | tech-lead | S |
| 4 | Planos reais em uma fonte de preço, variantes "créditos" e "IA inclusa", franquia na carteira (R-04) | `backend-engineer` (Faixa A) | M |
| 5 | Sandbox ponta a ponta + automações + só leitura no atraso + ponte ganho → assinatura (R-14, R-20) | `backend-engineer` + `test-engineer` | M |
| 6 | Agente Suporte + ticket no Core e no Assistant, contrato primeiro (R-18) | `agent-creator` / `ai-engineer` + `backend-` e `frontend-engineer` (Faixa B) | L |
| 7 | Onboarding do Assistant sem engenheiro (token por org, ligar Leads) + teste ao vivo das promessas do SW (R-06, R-07) | `product-engineer` (Faixa B) + owner no teste | L |
| 8 | P0 (org NoctusAI) + custos fixos + infra por cliente + agregados finos + painel onda 1 (R-11, R-29) | `architect` (ratifica) → `backend-` e `frontend-engineer` (Faixa C) | L |
| 9 | Kit de contratos + as 4 peças + política + ato do encarregado (R-24, R-25) | `legal-advisor` → OAB | M |
| 10 | Landing com duas portas + etapas e origem no funil + campanha de teste (R-12 a R-14) | `product-manager` (texto) + `frontend-engineer` + owner (Meta) | M |

**Logo abaixo da linha:** log de decisões e rituais (R-02, R-31; owner + `product-analyst`, S); pesquisador de mercado (`skill-creator`/tech-lead, S); promover `implantador` e `consultor-de-erp` ao `dev` (tech-lead, S).

---

## 8. Perguntas para o owner (só as novas)

**Já abertas em outros documentos (não repito):**
- [PQ]: P1–P27, menos as que o owner já decidiu. P9 foi decidida (margem 0,5), P12 (em R$) e P28 (dois planos lado a lado).
- [PB]: Q1–Q8.
- [ME]: M1–M4.
- [E] §7: perguntas 1–6.
- [GP] §7: decisões 1–5.

**O1. Regra do go/no-go de 10/01?**
a) todos os itens B verdes, com os cortes da §2 permitidos **(rec.)** · b) os 8 critérios antigos ao pé da letra · c) abrir o CNPJ de qualquer jeito e terminar o produto depois
→ Muda: o que trava a data. A "b" inclui os consertos do SW no B, o que não cabe com 2–3 engenheiros.

**O2. A venda do Social Wiring pode abrir depois do CNPJ?**
a) sim: o teste das promessas fica antes de 10/01; a venda abre quando os consertos 9, 12 e 13 fecharem **(rec.)** · b) não: o SW precisa estar vendável em 10/01
→ Muda: o tamanho da Faixa B em dezembro.

**O3. Verba e início do teste de tráfego?**
a) R$ 500 em 14 dias a partir de 04/01, só para medir o custo por reunião **(rec.)** · b) R$ 1.500 depois do CNPJ · c) só orgânico em janeiro
→ Muda: quando aparecem os primeiros números do funil (R-13).

**O4. Quem faz o SDR da Noctus até a Julia provar na One?**
a) o owner, com o `implantador` rascunhando; a Julia só depois de medida na One **(rec.)** · b) a Julia já no funil da Noctus em janeiro
→ Muda: o risco de reputação no primeiro contato (NOC-2026-001/017).

**O5. Infra do Assistant, se o custo medido passar de 10% do preço?**
a) subir o preço mínimo por linha e manter um WAHA por linha **(rec. para a v0)** · b) projeto de WAHA multi-sessão no 1º tri · c) aceitar a margem menor como custo de entrada
→ Muda: o preço do Assistant (P8) e o roadmap do 1º tri.

**O6. Pesquisador de mercado: escopo do primeiro trabalho?**
a) imobiliário: confirmar o preço de 2 concorrentes + perfil e tamanho das imobiliárias para os anúncios **(rec.)** · b) varredura de vários mercados para o 2º mercado
→ Muda: o que ele entrega antes de 10/01.

**O7. Formato da prova do smoke ao vivo?**
a) gif ou print do caminho pela UI real, anexado ao PR ou ao dossiê, feito pelo tech-lead no navegador **(rec.)** · b) o owner confere cada entrega pessoalmente
→ Muda: quem gasta tempo no portão R-09. A "b" põe o owner no caminho de toda fatia.
