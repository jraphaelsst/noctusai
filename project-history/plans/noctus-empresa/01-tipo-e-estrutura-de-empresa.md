# Que empresa é a NoctusAI e como ela se estrutura — 01

> **Status:** pesquisa para o owner decidir · 11/12/2026 · método `noc-research` (fontes em camadas, abertas e datadas).
> **Escopo:** o tipo de empresa, as áreas funcionais, o que uma SaaS B2B de um fundador só precisa do pré-receita aos 10 primeiros clientes, as obrigações mínimas no Brasil e o que fazem as empresas parecidas.
> **Não refaz:** o plano do CNPJ (`.claude/worktrees/plano-abertura-cnpj/project-history/plans/abertura-cnpj/plano-abertura-cnpj.md`) nem o modelo de negócio (`.claude/worktrees/business-model-v0/project-history/plans/modelo-de-negocio/modelo-de-negocio-v0.md`). Este documento cita os dois e só acrescenta o que falta.
> **Rótulos de cada afirmação:**
> - **[norma]**: lei ou resolução;
> - **[órgão oficial]**: página do governo ou de autoridade;
> - **[benchmark]**: pesquisa com amostra (KeyBanc, SaaS Capital, Bessemer, ICONIQ, Carta, ABES);
> - **[prática]**: página de fornecedor, imprensa ou comparador, ou o raciocínio da casa.
>
> Os sinais de status seguem o `noc-research`:
> - ✅ verificado na página aberta;
> - 🟡 só uma fonte, ou a fonte não é independente;
> - ⚪ não verificado: snippet de busca ou página bloqueada;
> - 🏠 proposta da casa, sem fonte.
>
> As fontes, com URL e data de acesso, estão no fim do documento (§8), numeradas [F1]…[F30].

---

## 0. Resposta curta (confiança: média-alta)

**A NoctusAI é uma SaaS vertical, nascida com IA, com implantação vendida como serviço.** Ela é construída como uma **plataforma multivertical**: um só núcleo (o Core e o seed), sobre o qual se monta um sistema de gestão por mercado. "Produtora" descreve bem *como* ela constrói, mas a empresa **não é um venture studio** (§1.2).

Isso tem quatro consequências práticas:
1. **A receita que vale é a assinatura.** No mercado, implantação e serviço valem pouco ou nada no múltiplo [benchmark] [F5]. A implantação deve cobrir o próprio custo, ser um pacote de escopo fechado (serviço produtizado) e cair, com o tempo, para menos de ~20% da receita [benchmark] [F4].
2. **A IA come margem.** Empresas que gastam mais de 5% da receita com IA têm margem bruta mediana de 66%, contra 78% das que gastam menos de 2% [benchmark] [F1]. Na conta do modelo de negócio, a IA incluída custa ~4,5–6% do preço, então a NoctusAI cai na faixa de 66–72%. A margem bruta precisa ser medida já incluindo a IA.
3. **Um mercado por vez.** "Limite-se a um 'próximo ato' por vez" [benchmark/prática] [F7]. O imobiliário vem primeiro. Um segundo mercado só entra depois de cerca de 10 clientes pagantes de fora da One.
4. **Uma empresa mínima com agentes é viável e tem precedentes medidos:**
   - um "CSM de IA" cobre o trabalho de ~20 CSMs humanos num caso citado pela ICONIQ [benchmark] [F9];
   - empresas com fundador único já são ~36% das novas startups na base da Carta [benchmark ⚪] [F11].

   Mas três papéis a lei exige que sejam de **pessoas habilitadas**: o contador (CRC), o advogado (OAB) e o encarregado de dados. O encarregado pode ser o próprio owner (§4.2).

**O que mudaria esta resposta:**
- se mais de 30% da receita do ano 2 ainda vier de projetos sob medida, a NoctusAI é na prática uma **software house**, e o plano deve ser outro (§1.3);
- se a ANPD considerar de **alto risco** o tratamento dos leads pelos agentes, a dispensa de encarregado acaba (§4.2).

---

## 1. Tipo de empresa: classificação e veredito

### 1.1 Os modelos reconhecidos, comparados com a NoctusAI

| Modelo | O que é | Encaixe na NoctusAI | Margem e valuation | Risco principal |
|---|---|---|---|---|
| **SaaS vertical** | Software de assinatura para um setor (aqui, imobiliárias), que vira o sistema de registro dele | **Encaixa (núcleo).** Assistant e Social Wiring são assinaturas para imobiliárias | O comprador de PE quer margem bruta "idealmente acima de 80%" [benchmark] [F7] ✅. Valuation sobre o ARR; NRR e crescimento movem o múltiplo [benchmark] [F5] ✅ | "Logos de menos" para ficar grande só em PME: a Bessemer manda subir de mercado ou lançar mais produtos [F7] ✅ |
| **Híbrido SaaS + serviços (puxado pela implantação)** | A assinatura depende de uma implantação paga | **Encaixa hoje.** A implantação do SW sai a ~R$ 4.000 contra R$ 990/mês (modelo v0 §4.2) | O mix médio do setor é 80% licença / 20% serviço. Acima disso, o múltiplo da receita de serviço cai [benchmark] [F4] ✅. "As avaliações de SaaS normalmente dão pouco ou nenhum crédito a receitas fora do ARR, como serviços e implantação." Uma linha de serviço de margem baixa pode ter **valor aditivo negativo** [benchmark] [F5] ✅ | O dono vira o gargalo (12–30 h por implantação) e a empresa escala por horas |
| **Software studio / venture studio ("produtora")** | Um estúdio que cria várias empresas, cada uma com equipe e capital próprios | **Não encaixa como venture studio.** A NoctusAI não separa empresas nem participações: são produtos de **uma** empresa sobre **uma** plataforma. Encaixa como "plataforma que produz verticais" | Os números do setor de studios (por exemplo, 72% chegam à Série A) vêm de relatórios dos próprios studios, repetidos por terceiros [prática] [F12] ⚪. Não usar | Dispersão: vários mercados antes de dominar um. A Bessemer: "um próximo ato por vez" [F7] ✅ |
| **Serviço produtizado** | Serviço com escopo, preço e fluxo fixos e repetíveis [prática] [F13] 🟡 | **Encaixa na implantação.** Diagnóstico + implantação como pacote fechado (SOW padrão, horas-teto) | Preço fixo com custo variável aperta a margem nas contas difíceis [prática] [F13] 🟡 | Escopo que cresce. Contramedida: SOW com escopo fechado e lista do que fica fora |
| **Serviços nativos de IA ("service-as-software")** | Vende o resultado (o trabalho feito), não a ferramenta. "No negócio de serviços, a responsabilidade pelo resultado é de quem vende o serviço." O mercado seria de US$ 4,6 tri, de salários e terceirização [prática/benchmark] [F14] ✅ | **Encaixa em parte.** A Julia (SDR) e os agentes *fazem* o trabalho, e o crédito de IA cobra por uso. A NoctusAI não cobra por resultado (decisão do owner: "vende processo otimizado") | Os "Supernovas" de IA têm margem bruta de ~25%, muitas vezes negativa. Os "Shooting Stars", ~60% [benchmark] [F6] ✅ | Responder pelo resultado do cliente final (CDC, já no plano do CNPJ, anexo de IA). A margem cai com o uso |

### 1.2 Veredito

**SaaS vertical nascida com IA, num modelo de plataforma multivertical, com implantação produtizada e IA cobrada por consumo.** [prática 🏠, a partir de F4–F7, F14]

Em uma frase para o objeto social e a comunicação: *"empresa de software que produz sistemas de gestão por mercado"*. Isso bate com o CNAE 6203-1/00 e com o limite jurídico do modelo v0 §0, que afasta "consultoria de gestão" (CRA).

### 1.3 O que o híbrido significa para margem e valuation

- **No ano 1 o serviço vai pesar mais que 20%, e isso é esperado.** Conta da casa 🏠: 10 clientes SW entrando ao longo do ano 1 dão ~R$ 60 mil de assinatura reconhecida (ARR de saída ~R$ 119 mil) e R$ 40 mil de implantação. A implantação fica em ~40% da receita do ano. O alvo é cair para menos de 20% no ano 2 [benchmark] [F4] e reportar as duas linhas **separadas** (ARR ≠ receita) [F5].
- **A implantação tem de se pagar sozinha.** A SaaS Capital põe o custo mediano de serviços profissionais em **5% do ARR** e suporte + CS em **9% do ARR** (pesquisa de 03/2026, mais de 1.000 empresas) [benchmark] [F3] ✅. Se a implantação custar mais do que cobra, ela destrói valor [F5].
- **A margem bruta mede a assinatura com a IA dentro.** KeyBanc (13/11/2026): gasto com IA acima de 5% da receita leva a margem bruta mediana de 66% em 2025; abaixo de 2%, a 78% [benchmark] [F1] ✅. O SaaStr acrescenta que o grupo acima de 5% tem só 4–7 empresas [F2] ⚪.
  - Na conta do modelo v0 §4.3, a IA incluída custa 9/147 = 6,1% (Assistant) e 45/990 = 4,5% (SW).
  - **Infra por cliente** (cenário): 25/147 = **17%** no Assistant, contra a mediana de hosting de 5% do ARR [F3]. **É o maior risco de margem do Assistant**: um container WAHA por linha.
- **Na KeyBanc, o modelo com IA embutida rende mais por pessoa:**
  - empresas cuja IA é "o produto principal": EBITDA mediano de −12% e ARR/FTE de US$ 117 mil;
  - empresas com IA "embutida em produto maior": −1% e US$ 201 mil;
  - quem cobra a IA à parte cresce 27%, contra 17% de quem não cobra [benchmark] [F1] ✅.

  A NoctusAI é do tipo "IA embutida, cobrada à parte", o melhor dos dois perfis.

### 1.4 Riscos de cada modelo para a NoctusAI

| Risco | De qual modelo | Sinal para vigiar | Contramedida |
|---|---|---|---|
| Virar software house (projeto sob medida por cliente) | híbrido / "premium sob medida" | Mais de 30% da receita do trimestre em projetos; código com `if org == cliente` | Todo pedido sob medida vira configuração ou órgão do seed, ou é recusado ("per-product X" é a regra da casa) |
| O dono vira gargalo da implantação | híbrido | Horas por implantação acima de 20 h (KPI do modelo v0 §8) | Implantação produtizada, com o agente `implantador` preparando tudo; teto de horas no SOW |
| Margem corroída pela IA | AI-native | Margem bruta abaixo de 66% (faixa KeyBanc com mais de 5% gasto em IA) | Margem da IA ≥ 45% sobre o preço (modelo v0 §4.4); escolha do modelo pelo operador (adendo do owner) |
| Dispersão em vários mercados | "produtora" | Segundo mercado antes de cerca de 10 clientes de fora | Gatilho escrito no roadmap (skill `noc-roadmap`) |
| Prova fraca (a One é parte relacionada) | todos | 0 clientes independentes | Alvo do modelo v0 §8: 3 clientes de fora em 90 dias após o CNPJ |
| Responsabilidade pelo resultado do cliente final | service-as-software | Promessa de resultado no site (achados NOC-2026-001/004/005 da auditoria) | Anexo de IA + AUP (plano do CNPJ, Parte A §4); site só com o que é verificável |

---

## 2. As áreas funcionais de uma empresa

**Taxonomia de base: APQC PCF, cross-industry.** São 13 categorias de nível 1 [benchmark/prática]:
- a APQC confirma as 13 categorias e os exemplos "2.0 Develop and Manage Products and Services" e "7.0 Develop and Manage Human Capital" [F15] ✅;
- a lista completa (v7.4) vem de uma fonte secundária [F16] 🟡;
- a versão 8.0 é de 27/02/2026, segundo um resultado de busca; a página da APQC bloqueou o acesso (403) ⚪.

As categorias:
- **Operação:** 1.0 Visão e estratégia · 2.0 Produtos e serviços · 3.0 Marketing e vendas · 4.0 Cadeia de suprimentos (não se aplica) · 5.0 Entregar serviços · 6.0 Atendimento ao cliente.
- **Gestão e apoio:** 7.0 Capital humano · 8.0 TI · 9.0 Recursos financeiros · 10.0 Ativos (mínimo) · 11.0 Risco, compliance e resiliência · 12.0 Relações externas · 13.0 Capacidades do negócio (processos, conhecimento, qualidade).

O **banco de processos da auditoria** (`git show origin/feat/noctus-audit-2026-12:project-history/consultoria/2026-12/banco-de-processos.md`) já tem 9 áreas e 25 processos: Vender, Entregar, Atender, Cobrar, Construir, Conteúdo, Conformidade, Gestão e Pessoas. Ele cabe nesta taxonomia sem refazer nada. A coluna PCF da tabela abaixo faz essa ponte.

### 2.1 A tabela: área × o que faz × mínimo agora × adiar × KPI × quem cobre

"Agora" quer dizer até o CNPJ (10/01/2027) e o primeiro cliente pagante de fora. Na última coluna, quem cobre cada área:
- **agentes** (`.claude/agents/`);
- **skills** (`.claude/skills/`);
- **ferramentas** `noctus.dev.*`;
- **o produto:** o Core como painel da empresa, segundo a spec de gestão própria.

| Área (PCF) | O que faz | Processos-chave | Mínimo para a NoctusAI **agora** (artefatos) | **Adiar** | KPI | Quem cobre |
|---|---|---|---|---|---|---|
| **Estratégia e governança** (1.0, 13.0) | Decide o rumo, o que não fazer, e registra decisões | Planejar o trimestre, priorizar, registrar e revisar decisões | (1) Modelo de negócio v0 aprovado. (2) Roadmap de um trimestre com gatilhos. (3) **Log de decisões** (`noctus.dev.decision_log`). (4) Revisão mensal de 1 h | Conselho consultivo formal, OKRs em cascata, orçamento anual detalhado | % de decisões com revisão no prazo; metas do trimestre cumpridas | owner · `product-manager` · `product-architect` · skills `noc-roadmap`, `noc-council`, `noc-questionnaire` · `council-chair`/`councillor` |
| **Produto e P&D** (2.0) | Decide o que construir e por quê, e mede se funcionou | Descoberta, especificação, priorizar o backlog, revisão pós-lançamento | (1) Spec com critério de aceite e métrica por feature. (2) Backlog ordenado pelo owner. (3) Página "em teste / planejado" honesta | Pesquisa formal com painel de usuários; time de design dedicado | Tempo até o primeiro valor (≤ 24 h no Assistant); adoção por feature; % de features com meta medida | `product-manager` · `product-analyst` · `product-designer` · `product-architect` · skills `noc-contract-first`, `ui-ux-rules`, `noc-wiring-audit` |
| **Engenharia e infra** (8.0 parcial) | Constrói, entrega e mantém o software no ar | Desenvolver, revisar, liberar e implantar, observar, responder a incidente | Já maduro (auditoria §1). Falta: (1) Sentry com DSN (NOC-2026-035). (2) Servidor e banco dimensionados (plano do CNPJ §5). (3) Custo de infra **por cliente** medido | SRE dedicado, multirregião, certificação SOC 2 / ISO 27001 | Frequência de deploy e falhas (DORA); disponibilidade; **infra % da receita** (mediana de hosting: 5% do ARR [F3]) | `backend-`, `frontend-`, `devops-`, `integrations-`, `test-`, `tooling-engineer` · `product-engineer` · skills `noc-ship`, `noc-steward`, `noc-container-debug`, `noc-perf-probe` · `noctus.dev.deploy_dora` |
| **Marketing** (3.0) | Gera demanda qualificada | Posicionamento, conteúdo, tráfego pago, landing, nutrição | (1) Landing com oferta e preço público do self-service. (2) Uma campanha paga com rastreio até a reunião. (3) Calendário de conteúdo mínimo | Marca ampla, assessoria de imprensa, eventos, mais de um canal pago | CPL; lead → reunião de diagnóstico (%); CAC por canal | owner · skills `noc-meta-ads-report`, `noc-ig-analysis` · `diretor-de-edicao` e as skills `edicao-video-*` (conteúdo em vídeo) · **lacuna:** não há agente de marketing |
| **Vendas** (3.0) | Transforma lead em contrato | Qualificar, diagnóstico gratuito, proposta, contrato, assinatura | (1) Playbook do diagnóstico (já existe). (2) Modelo de proposta. (3) Kit de contratos (§4.3). (4) Funil NOC com "ganho" virando assinatura (plano do CNPJ, S3) | SDR humano, CRM separado, comissão, canal de parceiros | Reunião → proposta → fechamento (%); ciclo de venda (dias); ACV | owner · `implantador` (rascunhos na voz do dono) · Julia como SDR do próprio funil (prova de uso) · **lacuna:** não há agente de vendas |
| **Implantação / serviços profissionais** (5.0) | Coloca o cliente para rodar: diagnóstico, configuração, importação, treino | Descoberta na operação, configurar, migrar dados, treinar, entrada em operação | (1) **SOW padrão** com escopo, teto de horas e "fora do escopo". (2) Checklist de implantação. (3) Registro de horas por implantação (evento; falta segundo o modelo v0 §8) | Equipe de implantação, parceiros certificados, franquia (o modelo da Omie, §5) | Horas por implantação (≤ 20 h no SW); dias até a entrada em operação; margem da implantação | `implantador` · skill `noc-operation-discovery` · `noc-new-agent` (configurar agentes do cliente) |
| **Sucesso do cliente e suporte** (6.0) | Mantém o cliente usando, resolve problemas, evita churn | Onboarding, ticket, régua de saúde, renovação e expansão | (1) **Agente "Suporte" no app abrindo ticket** (critério 7 do plano do CNPJ). (2) Tempo-alvo de resposta. (3) Uma revisão de saúde por cliente por mês | CSM humano, QBR formal, NPS automatizado, base de conhecimento grande | Tempo da primeira resposta; tickets por cliente; **GRR/NRR**; churn de logo | Agente Suporte (produto, a construir) · `ops-steward` (triagem interna) · `product-analyst` · **lacuna:** não há agente de CS em `.claude/agents/` |
| **Finanças, contabilidade e impostos** (9.0) | Recebe, paga, apura imposto, fecha o mês | Cobrança e conciliação, NFS-e, DAS, pró-labore (Fator R), DRE, fluxo de caixa | (1) Gateway em produção com conciliação. (2) **Calendário fiscal** (plano do CNPJ, Parte B §3). (3) Contador CRC contratado. (4) DRE mensal com IA e infra como custo direto. (5) Conta PJ separada | Controladoria, auditoria externa, orçamento base-zero | MRR, margem bruta, burn, runway, DSO, **Fator R ≥ 28%** | `accountant` · skill `noc-tax-params` · `noctus.dev.finance_params_staleness` · Core (financeiro da org NoctusAI, spec P1) · **CRC humano obrigatório** |
| **Jurídico, compliance e LGPD** (11.0, 12.0) | Contratos, PI, privacidade, conformidade regulatória | Redigir e revisar contratos, ROPA, atender titular, responder a incidente | (1) Kit de contratos revisado por OAB (J-003/J-007). (2) Política de privacidade (controlador × operador). (3) **Encarregado indicado** ou canal do titular (§4.2). (4) ROPA mínimo. (5) Marca no INPI (pergunta 5 do plano do CNPJ) | Programa formal de compliance, DPO externo pago, seguro E&O, se não for decidido antes (J-010) | Pedidos de titular atendidos no prazo; alertas LGPD abertos (56 hoje); contratos assinados / clientes | `legal-advisor` · `security` · `agents-security` · `compliance-reviewer` · `noctus.dev.lgpd_list` · skill `noc-security-audit` · **OAB humano obrigatório** |
| **Pessoas / RH, incluindo agentes** (7.0) | Quem faz o trabalho: contratar, treinar, avaliar, desligar | Definir papel, integrar, avaliar desempenho, aposentar | (1) **Ficha de cada agente**: papel, dono, limites, métricas (`.claude/agents/*.md`, já existe). (2) Avaliação periódica dos agentes (evals, `noc-iterate`). (3) Contrato de prestador PJ só quando houver (J-005) | Folha CLT, plano de carreira, benefícios, ESOP | Custo por agente (tokens/mês); taxa de retrabalho; evals verdes; horas do owner por semana por área | owner · `agent-creator` · `ai-engineer` · skills `noc-new-agent`, `noc-iterate`, `noc-learn-refine`, `agent-architecture-audit` · `noctus.team_*` |
| **Operações, TI e segurança** (8.0, 10.0, 11.0) | Ferramentas internas, acessos, segredos, continuidade | Gerir acessos, backup, resposta a incidente, fornecedores | (1) Lista de fornecedores e suboperadores (Anthropic, Supabase, VPS, Meta/WAHA). (2) Os 2 achados graves de acesso fechados (NOC-2026-026). (3) Backup testado. (4) Plano de incidente (prazo ANPD) | SOC 2, pentest externo anual, MDM | Achados P0/P1 abertos; tempo até corrigir; backup restaurado no teste | `security` · `devops-engineer` · `ops-steward` · skills `noc-security-audit`, `noc-daily-ops`, `noc-hygiene` |
| **Dados e BI** (13.0 parcial) | Transforma eventos em números para decidir | Instrumentar eventos, agregar, montar o painel, revisar | (1) **Painel do owner no Core lendo agregados** (spec de gestão própria P1/P6; AC-N01 do modelo v0). (2) Definição escrita de cada métrica (§3.3) | Data warehouse separado, cientista de dados, atribuição multitoque | Métricas com fonte de dado (% do painel ligado a dados reais); frescor do agregado | `product-analyst` · `architect` (measurement-by-design) · `noctus.dev.platform_metrics`, `owner_digest`, `process_cost` |

**Lacunas de cobertura (agentes):**
- **marketing, vendas e CS** não têm agente especialista;
- o `implantador` (em `~/.claude/agents/`, v0 em teste) cobre implantação e pessoas;
- o `consultor-de-erp`, que fez a auditoria, não está em `.claude/agents/` do `dev`.

Isso é uma observação, não uma recomendação de criar agentes agora. A regra da casa (skill a partir de N ≥ 2) manda esperar a repetição.

---

## 3. Estrutura por estágio: a empresa mínima viável

### 3.1 O que uma SaaS B2B de um fundador só precisa, por estágio [prática 🏠 apoiada em F3, F7, F9]

| Estágio | Gatilho | Precisa | Pode esperar |
|---|---|---|---|
| **E0 · pré-receita** (hoje → 10/01) | — | CNPJ + contador + kit de contratos + gateway + painel com MRR = 0 ligado de verdade + log de decisões + calendário fiscal | Qualquer contratação; ferramentas pagas de vendas e marketing; certificações |
| **E1 · 1–3 clientes** (a One + os 2 primeiros de fora) | Primeira NFS-e | Implantação produtizada (SOW), suporte no app, revisão de saúde mensal por cliente, DRE mensal | Programa de CS formal; canal de parceiros |
| **E2 · 4–10 clientes** | MRR passa de ~R$ 5 mil, ou a implantação passa de 20 h/semana | Primeiro reforço humano (implantador PJ ou estagiário de suporte, J-005); cálculo de churn e NRR; teste de preço | Segundo mercado; time de vendas |
| **E3 · mais de 10 clientes de fora** | NRR medido por 2 trimestres | Decidir o segundo mercado; parceiros ou franquia de implantação (§5); seguro E&O | — |

### 3.2 Rituais e cadência

Base: a skill `noc-daily-ops` já existe; o plano do CNPJ §5 pede "rotina diária/semanal do dono".

| Cadência | Ritual | Duração | Entrada | Saída |
|---|---|---|---|---|
| **Diária** | Briefing do dia ("bom dia") | 15 min | `noc-daily-ops`, `ops-steward`, lembretes, falhas, leads novos | Lista de 3 itens do dia |
| **Semanal** (segunda) | Revisão da semana: funil, clientes, entregas, caixa | 60 min | Funil NOC, tickets, deploys, saldo | 3 prioridades da semana; decisões no log |
| **Semanal** (sexta) | Demo e aprendizados | 30 min | O que foi entregue | Achados para o `noc-learn-refine` |
| **Mensal** (até o dia 10) | **Fechamento:** conciliação gateway × caixa, DRE, quadro de métricas, revisão do log de decisões | 2 h | Agregados do Core, extrato, notas | Quadro do mês; decisões revistas |
| **Mensal** (até o dia 20) | Fiscal: PGDAS-D/DAS, DCTFWeb, pró-labore (Fator R) | com o CRC | Receita do mês, folha | Guias pagas [norma: prazos no plano do CNPJ, Parte B §5] |
| **Trimestral** | Estratégia: roadmap, preço, mercado; conselho (`noc-council`) | meio dia | Quadro dos 3 meses | Roadmap do trimestre; decisões grandes no log |

### 3.3 O quadro de métricas (definições)

As fórmulas são as usuais da SaaS. Os alvos são proposta 🏠. As faixas de benchmark vêm de F1/F3/F6.

| Métrica | Fórmula | Alvo inicial 🏠 | Referência |
|---|---|---|---|
| **MRR** | soma das mensalidades ativas (anual ÷ 12), **sem** implantação nem créditos avulsos | definido pelo owner | Fora do ARR: serviço e implantação [F5] ✅ |
| **Receita de serviços %** | implantação ÷ receita total | ano 1 ≤ 40%; ano 2 < 20% | mix médio 80/20 [F4] ✅ |
| **Churn de logo** (mensal) | cancelados no mês ÷ ativos no início | < 3%/mês | modelo v0: < 5% |
| **GRR / NRR** | (MRR inicial − churn − contração [+ expansão]) ÷ MRR inicial, coorte de 12 meses | GRR ≥ 85%; NRR ≥ 100% | Nas SaaS privadas, GRR ~90% e NRR ~101% [benchmark] ⚪ (KeyBanc/Sapphire 2024, via busca); o NRR move o valuation [F5] ✅ |
| **CAC** | (mídia + ferramentas de venda + horas do owner em venda × valor-hora) ÷ clientes novos | a medir | Vendas: 15% do ARR e marketing: 8% (medianas) [F3] ✅ |
| **Payback do CAC** | CAC ÷ (MRR novo × margem bruta) | < 12 meses | prática comum 🏠 |
| **LTV** | (ticket médio × margem bruta) ÷ churn mensal | LTV/CAC ≥ 3 | prática comum 🏠 |
| **Margem bruta** | (receita − IA − infra − gateway − suporte direto) ÷ receita; o DAS fica em linha própria | ≥ 70% na assinatura | 66% (IA > 5%) a 78% (IA < 2%) [F1] ✅; Shooting Stars ~60% [F6] ✅; PE quer > 80% [F7] ✅ |
| **Margem da IA** | (preço dos créditos − custo da IA) ÷ preço | ≥ 45% | modelo v0 §4.4 |
| **Infra % da receita** | custo de servidor, banco e WAHA ÷ receita | ≤ 10% | mediana de hosting 5% + DevOps 4% do ARR [F3] ✅ |
| **Burn / runway** | saída de caixa − entrada; caixa ÷ burn | runway ≥ 12 meses | — |
| **Horas do owner por área** | registro semanal | implantação ≤ 20 h por cliente | modelo v0 §8 |

### 3.4 O log de decisões

A ferramenta `noctus.dev.decision_log` já existe e o `product-analyst` escreve as revisões nele. Cada linha tem:
- data;
- decisão;
- alternativas descartadas;
- quem decidiu;
- a métrica que diria que ela estava errada;
- a data de revisão.

As decisões grandes (preço, mercado, contratação, regime) passam antes pelo `noc-council`. As decisões pendentes de hoje (P4, P9, P18, a §2 do plano do CNPJ) entram como primeiras linhas.

### 3.5 Empresa pequena com agentes: o que há de medido

São benchmarks com amostra pequena ou de casos citados, e estão rotulados assim:
- **ICONIQ, *Building the Modern GTM Org* (2026, mais de 150 líderes de GTM)** [benchmark] [F9] ✅:
  - "um único CSM de IA agora cobre a carga de cerca de 20 CSMs humanos";
  - "em vez de contratar 10 CSMs para 2.000 contas novas, uma empresa contratou 2 engenheiros para construir um CSM de IA";
  - um SDR de IA por voz atende mais de 90% do inbound da EMEA;
  - empresas que adotam muita IA geram ~2× mais ARR novo por FTE de GTM (US$ 640 mil contra 370 mil) e rodam 20–30% mais enxutas.

  São casos citados, não medianas.
- **Bessemer, State of AI (13/08/2025)** [benchmark] [F6] ✅: ARR/FTE de ~US$ 1,13 mi nos Supernovas e ~US$ 164 mil nos Shooting Stars.
- **Carta (dez/2025)** [benchmark] [F11] ⚪ (a página deu 403; o número vem do snippet de busca da própria Carta): empresas com fundador único passaram de 23,7% (2019) para 36,3% (1º sem./2025) das novas startups. Mas ficaram com uma fatia bem menor do dinheiro levantado em rodadas.
- **Caso Base44 (Wix, 18/06/2025)** [prática] [F17] ✅: aquisição por ~US$ 80 mi mais earn-out. A empresa é citada como "solo founder", mas a imprensa israelense diz que ela tinha **6 funcionários** [F18] ⚪. Serve de exemplo de empresa enxuta, não de "empresa de uma pessoa só".

**Leitura para a NoctusAI** 🏠:
- o precedente é o de **agentes que fazem o trabalho de suporte, SDR e CS**, e isso bate com a Julia e o agente Suporte;
- não há benchmark confiável de empresa **inteira** rodada por agentes;
- a lei brasileira exige humanos habilitados em três pontos (CRC, OAB e, quando houver, o encarregado).

---

## 4. Especificidades do Brasil

### 4.1 Obrigações legais, contábeis e fiscais mínimas

Isto confere o plano do CNPJ sem refazê-lo. A tabela só confirma que o plano cobre o mínimo e aponta onde está cada item.

| Obrigação | Onde está no plano do CNPJ | Status |
|---|---|---|
| SLU, sem capital mínimo; MEI e Inova Simples não servem | Parte A §1 [norma: CC art. 1.052; LC 123 art. 65-A] | coberto |
| CNAE 6203-1/00 e secundárias; evitar 7020-4/00 e 6920-6/01 | Parte B §1 | coberto; o CRC confirma o Anexo do 6311-9/00 |
| Simples, Anexo III pelo Fator R (6% contra 15,5% na faixa 1) | Parte B §2 [norma: LC 123] | coberto; pró-labore a definir com o CRC |
| Opção pelo Simples na inscrição (30/60 dias) | Parte B §5 [órgão oficial: SEFAZ-SP] | coberto |
| NFS-e padrão nacional; PGDAS-D/DAS e DCTFWeb mensais (1ª em 15–20/02) | Parte B §3/§5 | coberto |
| Reforma tributária: CBS/IBS dentro do DAS a partir de 2027; janela do "Simples híbrido" em 03/2027 | Parte B §2 [norma: LC 214; Res. CGSN 190/2026] | coberto |
| Escrituração e balanço por contabilista (CRC) | Parte B §5 [norma: CC art. 1.182; Res. CFC 1.640] | coberto |
| **Acrescentar:** conta PJ separada desde o dia 1, para não misturar com a PF | §4 do roteiro (10/01) | coberto |
| **Acrescentar:** marca no INPI | pergunta 5 do plano | **aberto**: o owner decide |

### 4.2 LGPD: o encarregado (DPO) numa empresa pequena

**A regra.** A Res. CD/ANPD nº 2/2022 [norma] [F19] ✅ (texto no gov.br/anpd, aberto em 11/12/2026):
- **Art. 2º, I:** microempresas, EPP e startups são agentes de tratamento de pequeno porte (ATPP).
- **Art. 11:** o ATPP "não [é] obrigad[o] a indicar o encarregado". Mas o §1º exige "disponibilizar um canal de comunicação com o titular de dados". O §2º diz que indicar o encarregado mesmo assim "será considerada política de boas práticas e governança".
- **Art. 14:** prazos em dobro para responder ao titular e para outras obrigações. O inciso II, sobre incidente, foi alterado pela Res. 15/2024 e remete ao regulamento de comunicação de incidente.
- **Art. 3º:** **perde** o tratamento diferenciado quem:
  - (I) faz **tratamento de alto risco**;
  - (II) passa o teto de receita da LC 123;
  - (III) pertence a grupo econômico que passa esse teto.
- **Art. 4º:** é alto risco quem cumpre **um critério geral** ("larga escala" ou "afetar significativamente interesses e direitos fundamentais") **e um específico** (por exemplo, "uso de tecnologias emergentes ou inovadoras", decisão só automatizada, dados sensíveis).

**A Res. CD/ANPD nº 18/2024** [norma] [F20] ✅ (cópia do texto publicado, aberta em 11/12/2026):
- **Art. 3º:** a indicação é feita por **ato formal**, escrito, datado e assinado.
- **Art. 3º §3º:** o ATPP dispensado de encarregado mantém o canal do art. 11.
- **Art. 6º:** para o **operador**, indicar encarregado é facultativo e conta como boa prática.
- **Art. 9º:** a identidade e o contato do encarregado são publicados no site, em local de destaque.
- **Art. 12:** o encarregado pode ser pessoa natural, interna ou **externa**, ou **pessoa jurídica**.
- **Art. 14:** não é exigida certificação nem inscrição em nenhuma entidade.

**Aplicado à NoctusAI** (🏠, para o `legal-advisor` validar; quem assina é um advogado OAB):
1. A NoctusAI (ME/EPP no Simples) é ATPP **enquanto o tratamento não for de alto risco**. Agentes de IA que respondem leads de várias imobiliárias cumprem o critério específico "tecnologia emergente". A pergunta aberta é o critério geral: **larga escala** e **efeito significativo**. Com poucos clientes, é defensável que não. Com dezenas de imobiliárias, talvez sim.
2. **Recomendação: indicar o encarregado mesmo dispensado.** O custo é quase zero (o owner, por ato formal, art. 3º da Res. 18; nome e contato no site, art. 9º), conta como boa prática (art. 11 §2º da Res. 2) e corrige o achado NOC-2026-004 da auditoria ("controlador pessoa física e sem encarregado").
3. Papel duplo, já descrito no plano do CNPJ, Parte A §4: **controladora** dos dados dos próprios usuários e da cobrança; **operadora** dos leads das imobiliárias. Como operadora, o DPA com cada cliente é obrigatório na prática, porque o controlador (a imobiliária) precisa dele.
4. Pendências para a lista do `legal-advisor`: ROPA mínimo; avaliar se o tratamento vira de alto risco (gatilho: mais de N clientes, ou dados sensíveis); prazo de incidente (Res. 15/2024).

### 4.3 O conjunto de contratos

A base é o plano do CNPJ, Parte A §4: MSA/Termos SaaS, Order Form, SOW de implantação, SLA, DPA, Anexo de IA + AUP, NDA e política de privacidade. Faltam quatro peças, que ficam para o advogado:

| Peça | Por quê | Status |
|---|---|---|
| **Lista de suboperadores** (anexo do DPA): Anthropic, Supabase, VPS, Meta/WAHA, gateway | O operador precisa informar ao controlador quem trata os dados por ele; há transferência internacional (IA nos EUA) | **acrescentar**: `legal-advisor` |
| **Termos dos créditos de IA**: validade, reembolso, o que acontece no zero | Os créditos são pré-pagos; o CDC vale se houver venda a PF | **acrescentar**: liga-se à P7 do plano do CNPJ |
| **SOW de implantação produtizado** com teto de horas e "fora do escopo" | Protege a margem do pacote (§1.4) | já previsto; detalhar escopo e teto |
| **Contrato com a One como parte relacionada** | Ela testa o fluxo, mas não prova risco jurídico com terceiro | já previsto |

---

## 5. Benchmarks de empresas parecidas (só informação pública)

| Empresa | O que é | Implantação | CS e suporte | Canal | Fonte · status |
|---|---|---|---|---|---|
| **Kenlo** (ex-inGaia) | CRM e site para imobiliárias | "A implantação é orçada à parte" | "No K o Customer Success dedicado é pago à parte"; o K² inclui "Customer Success e treinamento"; há queixas de suporte em 2026 | Direto | comparador Hackceleration 2026 [prática] [F21] 🟡 |
| **Jetimob** | CRM e gestão de locação | "Implantação à parte" (também na Praedium); planos "Consulte" | Não informado publicamente | Direto | [F21] 🟡 |
| **Tecimob** | Site + CRM básico | "R$ 499,90 pelo treinamento e personalização no plano mensal, grátis no anual"; o anual traz "dois treinamentos de 1 hora" | — | Direto, self-service | [F21] 🟡 |
| **Loft/CRM** (ex-Vista) | CRM do grupo Loft | Não informado | "Suporte dedicado" e "capacitação contínua" no ecossistema (Clube Loft); "mais de 9 mil imobiliárias" usam a Loft (o número não é só do CRM) | Ecossistema Loft | loft.com.br [prática/fornecedor] [F22] ✅ |
| **Superlógica** | Plataforma para condomínios e imobiliárias | — | Em 08/2026 contratou um Head of Value Creation para montar CS "escalável e personalizado", com "playbooks que cubram toda a jornada do cliente – do onboarding ao ongoing" e uma "régua de engajamento capaz de antecipar riscos antes que resultem em churn"; ele responde ao diretor de negócios para imobiliárias | Direto | TI Inside 12/08/2026 [prática/imprensa] [F23] ✅ |
| **Conta Azul** | ERP de PME | Feita pelo **contador/BPO parceiro**: no CA Pro BPO, "só o escritório opera" | Gerente de parceria a partir do nível Bronze; suporte prioritário no Ouro | **Canal de contadores**: programa gratuito de 6 níveis, descontos de 25–50% por nível | contaazul.com [prática/fornecedor] [F24] ✅ |
| **Omie** | ERP de PME | Feita pela **rede de franquias**; a franqueadora conduz "incubação de três meses e o onboarding" do franqueado | A franqueadora oferece suporte técnico aos clientes, CS, universidade corporativa e times de contas estratégicas e enterprise; mais de 120 franquias em 22 estados (dado de 07/2022) | **Franquias + contadores** | blog da Omie [prática/fornecedor] [F25] ✅ (data antiga) |

**O padrão que se repete:**
1. Nas SaaS imobiliárias, a **implantação é cobrada à parte** e quase nunca tem preço público. O **CS dedicado** fica no plano de cima [F21].
2. Os ERPs de PME **terceirizaram a implantação para um canal**, com o contador (Conta Azul) ou a franquia (Omie), para não virar empresa de serviço [F24, F25]. É o mesmo caminho do "white label com implantador" que o modelo v0 deixou para o roadmap.
3. As maiores estão **formalizando o CS como playbook com régua de risco** (Superlógica, 2026) [F23]. Na NoctusAI, isso cabe a um agente e a um painel de saúde, não a uma equipe.
4. A Bessemer pede um time de implantação e sucesso ao subir de mercado e chama serviços gerenciados de "palavra feia" no software [F7].

**Leitura para a NoctusAI** 🏠: deixar a implantação como **pacote com preço público por faixa** (diferencial contra o "sob orçamento" do mercado) e o CS como **agente + régua de saúde**. O canal (contadores ou parceiros implantadores) vale para a fase E3.

**Contexto de mercado (Brasil):**
- A ABES (estudo de 2026) registra o mercado de TI brasileiro em US$ 67,8 bi em 2025 (+18,5%), com projeção de +5,3% em 2026; software foi 32,1% do investimento [benchmark] [F26] ⚪ (snippet de imprensa sobre o estudo; o PDF da ABES não foi aberto).
- A Distrito mapeou 343 proptechs em 2020 [F27] ⚪, um dado velho.
- **Não achei um benchmark brasileiro público de margem ou mix de serviços em SaaS.** Isso é um achado, não uma falha: os números de SaaS aqui são norte-americanos e precisam ser lidos com o ajuste do DAS e do câmbio.

---

## 6. Pontos contestados e lacunas

- **Lista das 13 categorias do APQC:** só a fonte secundária [F16] traz a lista completa. A APQC confirma o número e dois nomes [F15]; o PDF da v8.0 deu 403.
- **Fatia de empresas com fundador único (Carta):** a página deu 403. A própria Carta tem dois números para 2024 (31% e 35%), em relatórios diferentes ⚪.
- **NRR/GRR das SaaS privadas (~101% / ~90%):** só vi no snippet da KeyBanc de 2024 ⚪. Para usar como alvo, abrir o relatório.
- **A data da página da Foundation Capital** aparece como 08/12/2026 nos metadados. O ensaio original é de 2024 (lembrança, não verificada), então a data é a da página.
- **Alto risco na LGPD (art. 4 da Res. 2/2022):** a aplicação aos agentes de IA é uma interpretação. Quem decide é o `legal-advisor` com um advogado OAB.
- **Nenhum benchmark de serviço produtizado ou de agência** foi achado em fonte de qualidade. O único número (18–22% de margem de agência) é de blog [F13] e não foi usado.

---

## 7. Perguntas para o owner (decisões, não pesquisa)

1. Fechar o veredito "SaaS vertical nascida com IA, com implantação produtizada" como frase oficial do posicionamento (passa pelo `legal-advisor`, junto com a P18).
2. Alvo de receita de serviços: ≤ 40% no ano 1 e < 20% no ano 2? E um teto para os projetos "premium sob medida"?
3. Gatilho para o segundo mercado: 10 clientes de fora com NRR medido? (Hoje o roadmap não tem gatilho.)
4. Indicar o próprio owner como encarregado agora, por ato formal, mesmo dispensado?
5. Preço da implantação público por faixa, ou "sob orçamento" como o mercado?
6. Qual a primeira área sem agente a ganhar um (marketing, vendas ou CS) quando a repetição aparecer?

---

## 8. Fontes (acesso em 11/12/2026, exceto onde indicado)

| # | Fonte | URL | Camada | Rótulo |
|---|---|---|---|---|
| F1 | KeyBanc Capital Markets, release de 13/11/2026 (via Finviz/PR Newswire): margem bruta por gasto com IA; crescimento e ARR/FTE | https://finviz.com/news/422721/ai-native-software-companies-lead-on-growth-but-stronger-economics-have-not-yet-followed | T2 (release do autor via agregador) | [benchmark] ✅ |
| F2 | SaaStr, resumo da pesquisa KeyBanc 2026 (grupo > 5% com 4–7 empresas) | https://saastr.com/keybancs-2026-ai-x-software-survey-24-growth-only-6-at-the-rule-of-40-and-43-of-vendors-watching-customers-vibe-code-their-product | T3 | [benchmark] ⚪ (snippet) |
| F3 | SaaS Capital, *2026 Spending Benchmarks for Private B2B SaaS Companies* (pesquisa de 03/2026, mais de 1.000 empresas) | https://www.saas-capital.com/blog-posts/spending-benchmarks-for-private-b2b-saas-companies/ | T2 | [benchmark] ✅ |
| F4 | SaaS Capital, *What's Your SaaS Company Worth* (10/2019): mix 80/20 licença/serviço; serviço vale menos | https://www.saas-capital.com/wp-content/uploads/2020/09/Whats-Your-SaaS-Company-Worth-Oct-2019.pdf | T2 | [benchmark] ✅ (texto lido do PDF) |
| F5 | SaaS Capital, *What's Your SaaS Company Worth* (2024): pouco ou nenhum crédito para receita fora do ARR; valor aditivo negativo | https://saas-capital.com/wp-content/uploads/2024/06/Whats-Your-SaaS-Company-Worth-2024-EM1.pdf | T2 | [benchmark] ✅ (texto lido do PDF) |
| F6 | Bessemer, *The State of AI 2025* (13/08/2025): Supernovas e Shooting Stars | https://www.bvp.com/atlas/the-state-of-ai-2025 | T2 | [benchmark] ✅ |
| F7 | Bessemer, *Ten lessons from a decade of vertical software investing* (18/07/2022) | https://www.bvp.com/atlas/ten-lessons-from-a-decade-of-vertical-software-investing | T2/T3 | [benchmark/prática] ✅ |
| F8 | SaaS Capital, índice de pesquisas | https://www.saas-capital.com/research/ | T2 | apoio |
| F9 | ICONIQ, *Building the Modern GTM Org* (2026, mais de 150 líderes de GTM) | https://www.iconiq.com/growth/reports/gtm-org-structure-ai-2026 | T2 | [benchmark] ✅ |
| F10 | ICONIQ, *State of Go-to-Market 2025* | https://www.iconiq.com/growth/reports/state-of-go-to-market-2025 | T2 | não usado nos números |
| F11 | Carta, *Solo Founders Report 2025* (09/12/2025) | https://carta.com/data/solo-founders-report | T2 | [benchmark] ⚪ (403; snippet) |
| F12 | GoingVC, *The rise of venture studios* (repete dados do GSSN) | https://www.goingvc.com/post/the-rise-of-venture-studios | T4 | [prática] ⚪, não usado |
| F13 | Rework, *What Is a Productized Service?* | https://resources.rework.com/libraries/startup-fundamentals/productized-service | T4 | [prática] 🟡 |
| F14 | Foundation Capital, *AI leads a service-as-software paradigm shift* | https://foundationcapital.com/ai-service-as-software/ | T3 | [prática/benchmark] ✅ |
| F15 | APQC, *Intro to PCF* (PDF; 13 categorias e exemplos 2.0 e 7.0) | https://www.apqc.org/sites/default/files/files/PCF%20Collateral/Intro%20to%20PCF%20-%20FINAL.pdf | T1 | [benchmark] ✅ |
| F16 | Rework, *APQC Process Classification Framework* (lista v7.4) | https://resources.rework.com/libraries/process-management/apqc-process-classification-framework | T4 | [prática] 🟡 |
| F17 | Wix, release da aquisição da Base44 (18/06/2025) | https://www.wix.com/press-room/home/post/wix-further-expands-into-vibe-coding-with-acquisition-of-base44-a-hyper-growth-startup-that-simplif | T1 (sobre si mesma) | [prática] ✅ |
| F18 | Globes, *Wix acquires Israeli vibe coding co Base44* | https://en.globes.co.il/en/article-wix-acquires-israeli-vibe-coding-co-base44-1001513267 | T3 | [prática] ⚪ (snippet) |
| F19 | ANPD, Resolução CD/ANPD nº 2/2022 (texto compilado) | https://www.gov.br/anpd/pt-br/documentos-e-publicacoes/regulamentacoes-da-anpd/resolucao-cd-anpd-no-2-de-27-de-janeiro-de-2022 | T1 | [norma] [órgão oficial] ✅ |
| F20 | Resolução CD/ANPD nº 18/2024 (cópia do texto do DOU de 17/07/2024, hospedada pelo TJBA) | https://www.tjba.jus.br/extrajudicial/wp-content/uploads/2024/08/RESOLUCAO-ANPD-No-18-Encarregado-de-Dados.pdf | T1 (cópia) | [norma] ✅ (texto lido do PDF) |
| F21 | Hackceleration, *Qual o melhor CRM para imobiliária em 2026?* | https://hackceleration.com/pt/labs/melhor/crm-para-imobiliarias | T4 | [prática] 🟡 |
| F22 | Loft, página para imobiliárias | https://loft.com.br/para-imobiliarias/?p=8188 | T1 (sobre si mesma) | [prática] ✅ |
| F23 | TI Inside, *Grupo Superlógica anuncia Rodrigo Moraes como Head of Value Creation* (12/08/2026) | https://tiinside.com.br/12/08/2026/grupo-superlogica-anuncia-rodrigo-moraes-como-head-of-value-creation/ | T3 (imprensa) | [prática] ✅ |
| F24 | Conta Azul, programa de parceiros para contadores | https://contaazul.com/contadores/parceria/ | T1 (sobre si mesma) | [prática] ✅ |
| F25 | Omie, *Veja como funciona o suporte da Omie Franquias* (21/07/2022) | https://www.omie.com.br/blog/veja-como-funciona-o-suporte-da-omie-franquias/ | T1 (sobre si mesma) | [prática] ✅ (data antiga) |
| F26 | IT Forum, *Mercado de TI no Brasil cresce 18,5% em 2025* (estudo ABES) | https://itforum.com.br/?p=9620887 | T3 | [benchmark] ⚪ (snippet) |
| F27 | Distrito, *Proptechs: panorama* | https://www.distrito.me/blog/proptechs-panorama | T3 | [benchmark] ⚪ (snippet; dado de 2020) |
| F28 | APQC, página da v8.0 do PCF | https://www.apqc.org/pcf-pdf | T1 | inacessível (403) |
| F29 | Plano de abertura do CNPJ (interno) | `.claude/worktrees/plano-abertura-cnpj/project-history/plans/abertura-cnpj/plano-abertura-cnpj.md` | casa | — |
| F30 | Modelo de negócio v0, spec de gestão própria, auditoria 12/2026 (internos) | `business-model-v0/.../modelo-de-negocio-v0.md` · `origin/feat/noctus-self-management-spec:.../spec.md` · `origin/feat/noctus-audit-2026-12:.../auditoria-noctus.md` | casa | — |

**Registro de fontes** (`noctus.dev.source_register`): não houve gravação neste trabalho. As linhas propostas ficam para o tech-lead registrar em lote:
- `gov.br/anpd`: T1, confirmado;
- `saas-capital.com`: T2;
- `bvp.com`: T2;
- `iconiq.com`: T2;
- `apqc.org`: T1, inacessível na página da v8.0;
- `carta.com`: T2, inacessível (403);
- `hackceleration.com`: T4.
