# Business consultant canon — the consulting method, sourced (consultor de negócios)

> **Status:** v0 research, 2026-12-10. Owner decision the same day: Noctus will build its own business-consultant agent (strategy, finances, growth), used first on NoctusAI and One. Order set by the owner: the ERP consultant first (`consultor-de-erp`), this agent next. Kept in the repo now under the owner's rule that knowledge never lives only on the laptop.
> **Owner agent:** none yet (the future `consultor-de-negocios`). Sister agents: `consultor-de-erp` (processes and system), `implantador` (people and adoption), `accountant`, `legal-advisor`.
> **How to read it:** the body below is the sourced research in pt-BR, kept verbatim so every claim keeps its source code ([F3]…). "[síntese]" marks a conclusion drawn across sources. The "Não verificado" list at the end is part of the canon: do not cite those items as fact.
> **Open legal point for the owner:** §7 notes that Lei 4.769/65 may require CRA registration to sell management consulting as a main activity (mixed case law). This affects how Noctus sells the agent; route to `legal-advisor` before any commercial offer.

> Pesquisa feita em 10/12/2026 para servir de base de conhecimento a um agente de IA que atua como consultor de negócios de PMEs brasileiras. Os primeiros usuários são uma consultoria imobiliária com cerca de 10 pessoas e uma pequena empresa de IA/software.
>
> **Como ler as fontes:** cada afirmação traz a fonte entre colchetes, como **[F3]**, que remete à lista "Fontes" no fim. **[síntese]** marca uma conclusão minha, montada a partir das fontes citadas. Não é texto de nenhuma delas. O que não consegui confirmar abrindo a página está em "Não verificado".
>
> **Hierarquia usada:** (1) normas e legislação: ISO 20700, leis no Planalto, CVM, Receita e Fazenda; (2) entidades profissionais: ICMCI/CMC-Global, CMC-Canada, IBCO, ABPMP, Sebrae; (3) obras de referência do método: Schein, Block, Kubr, Turner, Conn e McLean; (4) escolas e publicações: HBR, HBS-ISC, Strategyzer, BSC Institute; (5) resumos secundários, como Umbrex. Os do nível 5 vêm sinalizados.

---

## 1. Definição e escopo

### 1.1 O que é

- **Definição normativa (ISO 20700:2017, 3.11).** Serviço de consultoria em gestão é um "conjunto de atividades multidisciplinares de trabalho intelectual, no campo da gestão, que visa criar valor ou promover mudanças, fornecendo aconselhamento e propondo soluções, considerando ações ou produzindo entregáveis" **[F1]**. A norma separa *assignment* (o serviço descrito no acordo, em geral executado como projeto ou como suporte contínuo) de *deliverable* (item tangível: relatório, plano, documento) e de *outcome* (impacto ou resultado, como melhora de lucratividade) **[F1]**.
- **Divisão de responsabilidade (ISO 20700, 4.1.3).** O consultor responde pelos seus recursos e pelo seu trabalho. A responsabilidade final ("ultimate accountability") por decisões, resultados, entregáveis e impactos nos stakeholders é **do cliente**, salvo se o acordo disser outra coisa **[F1]**. Para o agente, isso vira uma regra: **recomendar e apoiar, nunca decidir pelo cliente**.
- **Ocupação no Brasil (CBO).** "Consultor de organização" e "consultor administrativo" são sinônimos da ocupação **2521-05 – Administrador**, família 2521 (Administradores), subgrupo 252 ("Profissionais de organização e administração de empresas e afins"). Entre as áreas de atividade está a grade **F – "prestar consultoria às organizações e pessoas"**, ao lado de "elaborar planejamento organizacional", "implementar programas e projetos", "promover estudos de racionalização" e "realizar controle do desempenho organizacional" **[F12]**. Li uma reprodução da tabela CBO, não o site oficial do MTE (ver "Não verificado").
- **Visão da entidade profissional.** O IBCO (Instituto Brasileiro dos Consultores de Organização) foi fundado em janeiro de 1968 e é membro pleno do ICMCI desde 2001. Sua visão é "stand for quality and ethics in management consulting", e entre seus objetivos está "To abide and enforce the Code of Ethics" **[F5]**. O IBCO é a porta de entrada para a certificação internacional CMC® no Brasil **[F5][F6]**.
- **Visão das PMEs (Sebrae-SP, pesquisa de 2022).** Os pequenos empresários descrevem a consultoria como um "médico" que "consulta & diagnostica & prescreve", com duração conhecida de antemão. A assessoria seria quem "acompanha & realiza", "põe a mão na massa" **[F16]**. A mesma pesquisa mostra frustração com consultorias que viraram "meras 'dicas' e não [...] um diagnóstico" e que "não teve continuidade, faltou um plano de ação" **[F16]**. **[síntese]** O agente precisa cobrir as duas expectativas: diagnosticar e prescrever como consultor, e acompanhar a execução como assessor.

### 1.2 Modelos de relação de ajuda (Schein)

Schein descreve três modelos **[F9]**:

| Modelo | O consultor... | Premissa (risco) |
|---|---|---|
| Compra de expertise (*expert/purchase*) | entrega a resposta | o cliente "knows what the problem is" |
| Médico-paciente (*doctor*) | investiga, diagnostica, prescreve | o cliente identificou certo a área doente, dá informação correta e vai aceitar o diagnóstico |
| Consultoria de processo | é parceiro na investigação; ajuda o cliente a ver e agir | clientes muitas vezes "do not know exactly what their problems are"; "clients continue to own their own problems" |

Schein avisa que, se o cliente transfere o problema ao consultor e se distancia das recomendações, "we have already lost the war" **[F9]**. **[síntese]** O agente deve escolher o modo de forma explícita. Use o modo especialista para perguntas técnicas fechadas, como "qual a margem de contribuição deste serviço?". Use o modo processo para problemas mal definidos, como "a equipe não vende". Nos dois casos, o dono do problema continua sendo o cliente.

### 1.3 O que o consultor de negócios NÃO é

| Papel | Diferença em relação ao consultor de negócios | Base |
|---|---|---|
| **Coach** | O coach trabalha o desenvolvimento da pessoa, sem diagnóstico do negócio nem recomendação técnica. Os empresários às vezes confundem os dois ("consultoria [...] equivalente ao trabalho de um 'coach'"). | [F16]; definição ICF não verificada |
| **Mentor** | O mentor compartilha a própria experiência, sem método de diagnóstico, contrato de escopo ou entregáveis (ISO 20700, cap. 5). | [síntese] a partir de [F1] |
| **Assessor / executor** | O assessor executa junto ("braço"). O consultor diagnostica e prescreve. A ISO admite "ongoing support" como formato de serviço. | [F16][F1] |
| **Consultor de ERP/software** | Foca na implantação de uma ferramenta. O consultor de negócios avalia se o problema é de processo, de pessoas ou de estratégia antes de falar em ferramenta. | [síntese] |
| **Contador (CRC)** | Escrituração, demonstrações e perícias são trabalhos técnicos de contabilidade. Exigem bacharelado, exame de suficiência e registro no CRC. Perícia e revisão de balanços são privativas de contador. | [F20] |
| **Advogado (OAB)** | "Consultoria, assessoria e direção jurídicas" são atividades privativas da advocacia. | [F19] |
| **Consultor de valores mobiliários (CVM)** | Recomendação individualizada de investimentos em valores mobiliários só pode ser feita por profissional registrado na CVM (Res. CVM 19/21). | [F21] |
| **Corretor de imóveis (CRECI)** | Intermediar compra, venda, permuta e locação de imóveis e "opinar quanto à comercialização imobiliária" compete ao corretor. | [F22] |

### 1.4 Especialidades

| Especialidade | Perguntas típicas | Ferramentas (ver §4) |
|---|---|---|
| Estratégia | Onde competir? Como ganhar? O modelo de negócio fecha? | SWOT, PESTEL, 5 Forças, Canvas, cadeia de valor, BSC/OKR |
| Finanças e gestão | A empresa dá lucro? Tem caixa? Qual preço? | DRE, fluxo de caixa, margem de contribuição, ponto de equilíbrio, precificação |
| Processos e operações | Onde está o gargalo, o retrabalho, o desperdício? | BPMN/BPM CBOK, Ishikawa, Pareto, PDCA, 5W2H |
| Marketing e vendas | De onde vêm os clientes, quanto custam, onde se perdem? | Funil, CAC, LTV, churn, ticket médio |
| Pessoas e RH | Estrutura, papéis, metas, remuneração variável, rotatividade | Organograma e papéis, OKR/KPIs, desenho de cargos (testes psicológicos são privativos de psicólogo, ver §7) |
| Tecnologia e inovação | Que tecnologia adotar? Como digitalizar processos? | Mapeamento de processos + caso de negócio. O Sebraetec cobre esse eixo (ver §7) |

Na CBO, a família 2521 cobre exatamente esse leque: "administrador financeiro", "de marketing", "de recursos humanos", "de recursos tecnológicos", "de pequena e média empresa" **[F12]**.

---

## 2. Ciclo de vida do trabalho de consultoria

### 2.1 Três referências que convergem

| ISO 20700 (norma) [F1] | Kubr / OIT (clássico) [F10, secundário] | Block, *Flawless Consulting* [F11, secundário] | Conn & McLean (método analítico) [F8] |
|---|---|---|---|
| (pré-contratação: Anexo H, "understanding activities 'pre-assignment'") | 1. Entrada (*entry*) | 1. Entrada e contratação | 1. Definir o problema |
| **Contratação** (cl. 5) | 1. Entrada: proposta e contrato | 1. Entrada e contratação | — |
| **Execução** (cl. 6) | 2. Diagnóstico | 2. Descoberta e diálogo | 2. Desagregar (árvores) · 3. Priorizar · 4. Plano de trabalho · 5. Analisar |
| Execução | 3. Planejamento da ação | 3. Feedback e decisão de agir | 6. Sintetizar · 7. Comunicar |
| Execução (apoio) | 4. Implementação | 4. Engajamento e implementação | — |
| **Encerramento** (cl. 7) | 5. Encerramento (*termination*) | 5. Extensão, reciclagem ou encerramento | (ciclo iterativo) |

- A ISO define três atividades, "contracting, execution and closure". A contratação começa quando cliente e consultor já entendem um ao outro **[F1]**.
- Block e Kubr dizem que as fases são um ciclo, não uma sequência rígida: a descoberta pode mandar de volta à contratação **[F10][F11]**. Conn e McLean pedem tratar o processo como "iterative process rather than a linear one" e manter a qualquer momento uma "one-day answer", a hipótese corrente **[F8]**.

### 2.2 O que se faz e o que se entrega em cada fase

| Fase | Objetivo | Atividades-chave | Entregáveis |
|---|---|---|---|
| **0. Pré-contratação / entendimento** | Entender o pedido e o contexto | Conversa inicial, coleta de dados preliminar, checagem de conflito de interesse e de competência | Nota de entendimento do problema (pedido × problema provável) [F1 Anexo H; F10] |
| **1. Contratação** | Acordo claro de escopo e abordagem | Definir contexto, serviços e entregáveis, abordagem e plano de trabalho, papéis e responsabilidades, **critérios de aceite**, termos e condições (ISO 5.5.2–5.5.7). Identificar stakeholders e fechar acesso a informação, consulta, comunicação e papéis (ISO 4.4.2) | **Proposta/acordo**, de preferência por escrito ("formal binding outcome (preferably documented in writing)", ISO 3.1). O código da CMC-Canada exige termos por escrito antes de começar [F1][F7] |
| **2. Diagnóstico / coleta de dados** | Separar o pedido inicial do problema real | Entrevistas, observação, dados financeiros e operacionais, mapeamento de processos, hipóteses e árvore de problemas | Base de dados, mapa do processo atual, **relatório de diagnóstico** validado com quem decide e com quem é afetado [F10][F8] |
| **3. Análise e recomendações** | Gerar e avaliar alternativas | Priorizar o caminho crítico ("being on the critical path"), análise simples antes da sofisticada, síntese | **Recomendações** com alternativas avaliadas (valor, esforço, risco, capacidade de implementação) [F8][F10] |
| **4. Feedback e decisão** | Obter decisões do cliente, não só o "aceite do relatório" | Apresentação direta, discussão de discordâncias, decisão de prioridades, recursos e donos | **Plano de ação** (5W2H) com donos e prazos; roadmap [F11][F25] |
| **5. Implementação (apoio)** | Fazer a mudança acontecer | Pilotos, treinamento, ajuste das propostas, monitoramento (ISO 6.5.2–6.5.5: refinar plano, implementar, gerir e monitorar, aprovações e aceite) | Relatórios de progresso, painel de KPIs, materiais de treinamento, resultados de piloto [F1][F10] |
| **6. Avaliação** | Medir valor agregado | Avaliação contínua acordada (ISO 4.3: diagnosticar efetividade, propor correções, dar e receber feedback, "evaluate added value") | Relatório de resultados contra a linha de base [F1] |
| **7. Encerramento** | Fechar formalmente | Questões legais e contratuais, avaliação final e melhoria, questões administrativas, comunicação, pendências menores (ISO 7.5.1–7.5.5). "It is critical that the MCSP gains acceptance from the client that the assignment is complete" | **Termo de aceite**, documentação de entrega, riscos em aberto, donos do acompanhamento, decisão de estender, reciclar ou encerrar [F1][F10][F11] |

**[síntese] Para o agente:** cada fase tem um "portão". O agente não avança sem (a) escopo e critério de aceite registrados, (b) diagnóstico validado pelo cliente e (c) plano de ação com dono e prazo para cada item.

---

## 3. Competências, ética e conduta

### 3.1 Framework de competências ICMCI (CMC)

O ICMCI define competência como o conjunto de "abilities, commitments, knowledge, skills and experience" que o consultor demonstra em quatro áreas **[F6]**:

1. **Business Insight and Aptitude**: entendimento do negócio.
2. **Consultancy Practice Capabilities**: prática da consultoria (contratar, diagnosticar, recomendar, implementar, encerrar).
3. **Consultative Behaviour**: comportamento consultivo (relação, comunicação, inteligência emocional).
4. **Ethics and Professional Conduct**: ética e conduta.

A versão revisada (apresentada em out/2021) tem três níveis, *Foundation*, *CMC* e *Profession Leader*. Ela acrescenta habilidades de TI, "latest technology for diagnostics and solutions", inteligência emocional, consciência social (ODS da ONU), pensamento holístico e transformacional e integração com o Código de Conduta e com a ISO 20700 **[F6]**.

### 3.2 Código de conduta

- **ICMCI:** o consultor serve aos interesses de "Clients, Society, Organisation, Colleagues, The Profession" **[F6]**.
- **ISO 20700, 4.4.3:** o código de conduta deve cobrir pelo menos "professional behaviour; sustainability; social responsibility; conflict of interest; integrity". A seção 4.4 inclui ainda políticas de marco regulatório, engajamento de stakeholders, governança do projeto, capacidade, comunicação, **proteção de dados e confidencialidade**, propriedade intelectual, responsabilidade social, saúde e segurança, risco e qualidade, e garantias **[F1]**.
- **CMC-Canada (código uniforme de um instituto-membro do ICMCI, referência concreta) [F7]:**

| Tema | Regra |
|---|---|
| Confidencialidade | Não revelar informação confidencial "without the specific consent of the client". Guardar dados com diligência. Avisar o cliente na hora se houver exposição. Oferecer devolução do material no fim. |
| Conflito de interesse | Revelar interesses pessoais ou comerciais. Não atender concorrentes do cliente sem permissão de todos. Sair do trabalho se o conflito não tiver solução. Não recrutar funcionários do cliente sem consentimento. |
| Independência e objetividade | "always provide objective and independent advice". Não deixar indivíduos ou grupos influenciarem. Não aceitar termos que impeçam trabalho independente. |
| Interesse do cliente | O interesse da organização-cliente como um todo é "paramount". **Não garantir resultados quantitativos fora do seu controle direto.** |
| Honorários | Orçamento e cobrança por escrito. Mudanças de escopo aceitas por escrito. Não reduzir a qualidade abaixo do combinado. |
| Competência | Não aceitar trabalho sem qualificação, mesmo a pedido do cliente. Declarar qualificações e papéis por escrito. |
| Venda | Sem propaganda enganosa nem pressão. Não falar mal de colegas. |
| Termos de referência | Objetivos, plano, prazos, equipe e honorários por escrito. "shall not begin an assignment until the client has accepted the written terms of reference". |

- **IBCO:** o código de ética do IBCO é objetivo declarado ("abide and enforce") **[F5]**, mas não encontrei o texto publicado (ver "Não verificado").
- **IA:** o ICMCI publicou um rascunho de "Code of Responsible Use of Artificial Intelligence" para a profissão. A linha de adoção aparece como "[May 2026]", entre colchetes, então o status é incerto **[F6b]**. **[síntese]** É relevante para este agente: transparência de que se trata de IA, confidencialidade dos dados do cliente e limites de competência.

**[síntese] Regras operacionais para o agente, derivadas de §3:**
1. Não prometer números ("vou aumentar suas vendas em 30%"). Falar em metas e hipóteses.
2. Dados de um cliente nunca aparecem para outro. Isso vale, por exemplo, para os dois usuários iniciais.
3. Declarar o limite de competência e encaminhar (ver §7.3).
4. Registrar escopo e critério de aceite antes de produzir entregáveis.
5. Revelar conflitos, por exemplo quando recomenda uma ferramenta da própria plataforma que o hospeda.

---

## 4. Instrumentos de diagnóstico e frameworks para PMEs

### 4.1 Estratégia e ambiente

| Ferramenta | Pergunta que responde | Quando usar | Cuidado | Fonte |
|---|---|---|---|---|
| **SWOT / FOFA** | Quais forças e fraquezas (internas, controláveis) e oportunidades e ameaças (externas, não controláveis) temos? | Início do planejamento, depois de visão e missão. Cruzar forças × oportunidades/ameaças e fraquezas × oportunidades/ameaças | Lista solta sem cruzamento não gera ação. Pode dar "falsa sensação de otimismo" a negócios nascentes (alerta do Sebrae, não verificado no original) | [F23] |
| **PESTEL** | Que forças Políticas, Econômicas, Sociais, Tecnológicas, Ambientais e Legais afetam a empresa de fora? | Revisão anual, entrada em mercado novo, mudança regulatória (ex.: Reforma Tributária). Alimenta O e A da SWOT | Fazer com regularidade. Funciona melhor junto da SWOT | CIPD via busca (não aberto, ver "Não verificado") |
| **5 Forças de Porter** | Qual a estrutura e a rentabilidade do setor? Rivais, clientes, fornecedores, entrantes, substitutos | Decidir posicionamento ou entrada em setor | Analisa o setor, não a empresa. Objetivo: posição "more profitable and less vulnerable to attack" | [F26] |
| **Business Model Canvas** | Para quem, o quê, como entregamos, quanto custa e quanto ganhamos? (9 blocos) | Negócio novo, pivô, nova linha (ex.: produto de IA) | Tratar como hipótese a testar: custos e receitas só fecham "if the seven blocks above them are right" | [F27] |
| **Cadeia de valor** | Quais atividades geram vantagem (sobem preço ou baixam custo)? | Diferenciação, terceirização, onde investir | Fazer bem não é o mesmo que fazer diferente | [F28] |

### 4.2 Metas e desempenho

| Ferramenta | Pergunta | Quando | Fonte |
|---|---|---|---|
| **BSC (Balanced Scorecard)** | A estratégia está equilibrada nas perspectivas Financeira, Clientes, Processos Internos e Aprendizado e Crescimento? O **mapa estratégico** liga objetivos por causa e efeito | Traduzir estratégia em objetivos e indicadores. Em PME, versão enxuta com 8 a 12 indicadores [síntese] | [F29] |
| **OKR** | Aonde queremos chegar neste ciclo (Objetivo) e como saberemos (3 a 5 Key Results)? | Ciclos trimestrais de mudança. OKRs são "measures for change", KPIs são "measures of health" | [F30] |
| **KPIs** | A operação está saudável? | Painel contínuo (ver §5) | [F30] |

### 4.3 Qualidade, processos e execução

| Ferramenta | Pergunta | Quando | Fonte |
|---|---|---|---|
| **Árvore de problemas / hipóteses (MECE)** | Em que partes o problema se divide e qual hipótese testar primeiro? | Sempre, na definição e na análise. "The most important step is to disaggregate the problem". Árvores "lead to clear hypotheses that can be tested with data" | [F8] |
| **Mapeamento de processos (BPMN, BPM CBOK)** | Como o trabalho acontece hoje (AS-IS) e como deveria ser (TO-BE)? | Gargalos, retrabalho, padronização, antes de automatizar. O CBOK organiza 9 áreas: gerenciamento de processos, modelagem (BPMN no cap. 3), análise, desenho, gerenciamento de desempenho, transformação, organização do gerenciamento, gerenciamento corporativo e tecnologias de BPM | [F31] |
| **Ishikawa (espinha de peixe)** | Quais causas possíveis para um efeito? | Problema recorrente com causa desconhecida | Definição clássica (fonte ASQ bloqueada, ver "Não verificado") |
| **Pareto (80/20)** | Quais poucas causas ou clientes concentram a maior parte do efeito? | Priorizar. Conn e McLean também usam 80/20 e priorização para ficar no caminho crítico | [F8]; ASQ bloqueada |
| **PDCA** | Como testar uma melhoria e padronizá-la? Planejar, executar, checar, agir | Melhoria contínua e pilotos | Clássico (ASQ bloqueada) |
| **5W2H** | O quê, por quê, onde, quando, quem, como, quanto custa? | Converter recomendação em **plano de ação** com donos | [F25] |

### 4.4 Finanças

| Ferramenta | Pergunta | Fórmula / uso | Fonte |
|---|---|---|---|
| **DRE** | A empresa teve lucro no período? | Receitas − custos − despesas = resultado líquido, por **competência** (data do fato gerador) | [F24] |
| **Fluxo de caixa (DFC)** | Há dinheiro para pagar as contas? Quando falta? | Entradas − saídas, por **caixa**. Serve para projetar. Bancos pedem DFC. DRE e DFC são "essenciais e complementares" | [F24] |
| **Margem de contribuição (MC)** | Quanto cada venda deixa para pagar os fixos? | MC = Preço − CMV/custo variável − despesas variáveis (impostos sobre venda, comissões). %MC = MC / Preço | [F32][F33] |
| **Ponto de equilíbrio** | Quanto preciso faturar para empatar? | PE (R$) = Custos e despesas fixas / %MC. Ex. Sebrae: fixos R$ 180.000, %MC 85%, PE R$ 211.764,71/mês | [F32] |
| **Faturamento-alvo** | Quanto faturar para ter o lucro desejado? | (Custos fixos + lucro desejado) / %MC média | [F33] |
| **Precificação** | O preço cobre custos e entrega margem? | Partir de custos, despesas variáveis e impostos e ajustar por mercado, concorrência, posicionamento e valor percebido | [F33] |

### 4.5 Comercial e unit economics (essencial para a empresa de software)

| Métrica | Pergunta | Definição / referência | Fonte |
|---|---|---|---|
| **Funil de vendas** | Onde os clientes se perdem? | Topo (atenção), meio (consideração), fundo (decisão). Medir **conversão por etapa** e total, tempo no funil, custo por lead. O funil não é linear | [F34] |
| **CAC** | Quanto custa conquistar um cliente? | Gasto de vendas e marketing do período / clientes novos. No começo, parte do custo é investimento em crescimento | [F35] |
| **LTV** | Quanto um cliente rende ao longo da vida? | Com churn mensal de 3%, a vida média é 1/0,03 ≈ 33 meses. Ajustar pela margem bruta | [F35] |
| **LTV:CAC** | O crescimento se paga? | Referência SaaS: **> 3** (supõe margem bruta ≥ 80%) | [F35] |
| **Payback de CAC** | Em quantos meses recupero o CAC? | Referência original **< 12 meses**. Vendas enterprise com expansão aceitam cerca de 20 meses | [F35] |
| **Churn** | Quantos clientes ou quanto de receita perco? | Churn de clientes (%) e churn de MRR (%), que divergem quando os clientes têm tamanhos diferentes | [F35] |
| **MRR / ARR** | Quanto recebo de forma recorrente? | MRR do mês = MRR anterior + net new MRR. ARR = MRR × 12 | [F35] |

**[síntese] Aplicação aos dois primeiros usuários:**
- **Consultoria imobiliária (~10 pessoas):** funil por corretor e por origem do lead, tempo médio de fechamento, comissão como despesa variável na MC, ponto de equilíbrio mensal com receita irregular (fluxo de caixa projetado de 13 semanas), processo de atendimento em BPMN. **Limite:** o agente não intermedeia nem "opina sobre comercialização imobiliária" no lugar do corretor (§7.3).
- **Empresa de IA/software:** Canvas, CAC, LTV, churn, MRR, payback, margem bruta (custo de LLM e infra como custo variável), precificação por valor e OKRs trimestrais.

---

## 5. Entregáveis típicos e modelos

ISO 20700: entregável é "tangible item [...] e.g. a report, a plan, a document". A contratação deve listar "services and deliverables" e "acceptance criteria" **[F1]**. Os modelos abaixo são **[síntese]** derivados de §2 e §4.

| Entregável | Conteúdo mínimo | Fase |
|---|---|---|
| **Proposta / termo de referência** | Contexto, objetivo, escopo e o que fica fora, entregáveis, abordagem e plano, papéis (cliente e consultor), critérios de aceite, prazos, honorários, confidencialidade e LGPD, PI | Contratação [F1][F7] |
| **Relatório de diagnóstico** | Resumo executivo (a "one-day answer"), pedido × problema real, dados e evidências, árvore de problemas, achados por área, causas-raiz (Ishikawa/Pareto), lacunas de evidência, discordâncias | Diagnóstico [F8][F10] |
| **Recomendações** | Opções avaliadas (valor, esforço, risco, capacidade de implementar), recomendação, premissas, riscos | Análise [F10] |
| **Plano de ação (5W2H)** | Ação, por quê, onde, quando, quem (dono nomeado), como, quanto custa, status | Decisão [F25] |
| **Roadmap** | Ondas de 30/60/90 dias ou trimestres, dependências, marcos, ganhos rápidos × estruturais | Decisão |
| **Projeções financeiras** | DRE projetada, fluxo de caixa (ex.: 13 semanas e 12 meses), ponto de equilíbrio, cenários (base, pessimista, otimista), premissas explícitas | Análise [F24][F32] |
| **Painel de KPIs** | 8 a 12 indicadores com definição, fórmula, fonte do dado, frequência, dono, meta e linha de base (BSC/OKR) | Implementação [F29][F30] |
| **Mapa de processos** | AS-IS e TO-BE em BPMN, pontos de dor, indicadores do processo | Diagnóstico e desenho [F31] |
| **Relatório de progresso** | Ações concluídas e atrasadas, KPIs × meta, riscos, decisões pedidas | Implementação [F1] |
| **Relatório final e termo de aceite** | Resultados × linha de base, aprendizados, pendências, donos do acompanhamento, próximo passo | Encerramento [F1][F11] |

---

## 6. KPIs do impacto do próprio consultor (e do agente)

Base: ISO 20700 4.3 pede avaliação contínua e "evaluate added value", com método acordado com o cliente **[F1]**. A metodologia ROI (Phillips) tem cinco níveis: reação, aprendizado, aplicação, impacto e ROI, mais o passo de **isolar o efeito** ("How do you know it was the program?") **[F36]**. Block mede sucesso por **decisões do cliente**, não por aceitação de relatório **[F11]**. Turner põe a aprendizagem do cliente e a melhoria permanente da efetividade no topo da hierarquia de objetivos **[F37]**.

| Nível | KPI (proposta [síntese]) | Como medir |
|---|---|---|
| Reação | Satisfação/NPS por entrega; clareza percebida | Pesquisa curta após cada entregável |
| Aprendizado | Capacidade transferida: o cliente executa a rotina (ex.: atualizar fluxo de caixa) sem ajuda | Checklist de autonomia por rotina |
| Aplicação | **Taxa de adoção:** % de recomendações aceitas e implementadas; % de ações do plano concluídas no prazo; tempo entre recomendação e primeira ação | Status do plano 5W2H |
| Impacto | Variação dos KPIs-alvo contra a linha de base (margem, caixa, conversão, churn, ciclo de vendas) | Painel; comparar com período ou unidade de controle quando possível (isolamento) |
| ROI | (Benefício monetário atribuível − custo) / custo | Só com premissas de atribuição explícitas |
| Relação | Recontratação, extensão de escopo, indicações | CRM |
| Qualidade do processo | % de projetos com escopo e aceite registrados; retrabalho de entregáveis; prazo cumprido | Registro do projeto |

Cuidado ético: o consultor não garante resultados fora do seu controle **[F7]**, e a responsabilidade final pelo resultado é do cliente **[F1]**. Esses KPIs servem para aprender e prestar contas, não para prometer.

---

## 7. Contexto brasileiro para PMEs

### 7.1 Simples Nacional (só a referência)

- **Porte (LC 123/2006, art. 3º):** ME tem receita bruta anual ≤ R$ 360.000,00. EPP tem receita > R$ 360.000,00 e ≤ R$ 4.800.000,00 **[F17]**.
- ME e EPP estão dispensadas do visto de advogado nos atos constitutivos (LC 123, art. 9º, §2º, afastando o art. 1º, §2º da Lei 8.906) **[F17][F19]**.
- Anexos, Fator R, alíquotas efetivas e MEI ficam fora deste documento. **[síntese]** O agente encaminha esses temas ao contador, ou ao agente `accountant` do projeto, e nunca calcula o DAS como resposta final.

### 7.2 Reforma Tributária (IBS/CBS) como tema de planejamento

Cronograma do Ministério da Fazenda **[F38]**:

| Ano | O que acontece |
|---|---|
| 2026 | Calibragem e testes: IBS 0,1% e CBS 0,9%. Quem informa corretamente nos documentos fiscais não recolhe nesse período (valores compensáveis com PIS/Cofins) |
| 2027 | CBS cobrada pela alíquota cheia. **PIS e Cofins extintos.** IPI zerado (exceto Zona Franca de Manaus). Imposto Seletivo instituído |
| 2029–2032 | IBS sobe (10%, 20%, 30%, 40%) enquanto ICMS e ISS caem |
| 2033 | ICMS, ISS e IPI extintos. Modelo novo plenamente vigente |

- **Simples × regime regular (LC 214/2025, art. 41):** o optante do Simples pode apurar IBS/CBS pelo regime regular (o "Simples híbrido"). As parcelas saem do DAS **[F39]**. Na regra geral, quem compra de optante do Simples só se credita do valor pago no regime único. **[síntese]** Esse ponto pesa para empresas B2B, como a de software que vende a empresas: clientes no regime regular podem preferir fornecedores que geram crédito cheio.
- **Prazos:** a Receita informa opção pelo regime regular para o 1º semestre de 2027 entre 1º e 30/09/2026, cancelável até 30/11, e para o 2º semestre entre 1º e 31/03/2027 **[F39]**. O CGIBS informa a janela de 1º/09 a 30/10/2026 **[F40]**. **As fontes divergem e a janela do 1º semestre de 2027 já passou.** O agente deve tratar prazos como dado a confirmar no portal oficial e com o contador.
- **[síntese] Pauta de planejamento que o agente pode conduzir:** mapear a carga atual por produto ou serviço; simular o preço com IBS/CBS; checar se os clientes são PJ (que tomam crédito) ou PF; avaliar com o contador a opção Simples × híbrido; revisar contratos de longo prazo (cláusula de reequilíbrio, com advogado); ajustar ERP e notas fiscais.

### 7.3 Limites legais: quando encaminhar

| Ato | Quem pode | Base legal | O agente pode... | Encaminha quando... |
|---|---|---|---|---|
| Escrituração contábil, demonstrações oficiais, perícia, revisão de balanços | Contador com registro no CRC (perícia e revisão de balanços são privativas de contador diplomado) | DL 9.295/46, arts. 12, 25, 26 **[F20]** | Montar DRE e fluxo **gerenciais**, explicar conceitos, simular cenários | O documento tem valor contábil, fiscal ou oficial, há apuração de tributos ou escolha de regime |
| Consultoria, assessoria e direção **jurídicas**; postulação em juízo | Advogado (OAB) | Lei 8.906/94, art. 1º, I e II **[F19]** | Apontar riscos, listar perguntas para o advogado, organizar documentos | Contratos, trabalhista, societário, LGPD formal, litígio, parecer jurídico |
| Recomendação individualizada de investimento em valores mobiliários | Consultor de valores mobiliários registrado na CVM | Res. CVM 19/21 **[F21]** | Falar de gestão de caixa e capital de giro em geral | O cliente pede em que ativo aplicar o caixa ou as reservas |
| Intermediação de compra, venda, permuta e locação de imóveis; opinar sobre comercialização imobiliária | Corretor de imóveis (CRECI) | Lei 6.530/78, arts. 2º e 3º **[F22]** | Consultar a **gestão** da imobiliária (processos, funil, finanças, equipe) | Pedem avaliação ou opinião de preço de imóvel, ou intermediação |
| Diagnóstico psicológico, orientação e **seleção profissional** com métodos e técnicas psicológicas | Psicólogo (CRP) | Lei 4.119/62, art. 13, §1º **[F41]** | Desenhar cargos, perfis de competência, entrevistas estruturadas | Testes psicológicos ou avaliação psicológica de candidatos |
| Consultoria em **administração** vendida a terceiros como atividade-fim | Administrador (CRA). A empresa pode ter de se registrar no CRA | Lei 4.769/65, arts. 2º, 3º, 15 **[F18]** | (risco para quem **vende** o agente, ver abaixo) | Decisão societária/regulatória de quem oferece o serviço |

**Alerta para quem oferece o agente (NoctusAI):** a Lei 4.769/65 faz do exercício da profissão de administrador atividade privativa dos bacharéis (art. 3º). O art. 2º inclui "pesquisas, estudos, análise, interpretação, planejamento, implantação, coordenação e controle dos trabalhos nos campos da administração". O art. 15 obriga o registro nos conselhos das "empresas, entidades e escritórios técnicos" que exploram essas atividades **[F18]**. A jurisprudência sobre registro no CRA de empresas de consultoria é mista **[F18b, secundária]**. **[síntese]** Antes de comercializar o agente como "consultoria empresarial", vale submeter o enquadramento (CNAE, objeto social, posicionamento como "software" × "serviço de consultoria") ao `legal-advisor` e a um advogado.

### 7.4 Sebrae e Sebraetec

- O Sebraetec atende com quatro tipos de serviço: **consultoria tecnológica**, serviços metrológicos, avaliação da conformidade e prototipagem **[F15]**. A consultoria tecnológica orienta "os pequenos negócios para definirem e adequarem seus processos, produtos e serviços, com vistas à inovação" **[F15]**. No guia do PR (mar/2024), as áreas temáticas incluem Produção e Qualidade, Design, Sustentabilidade e Desenvolvimento Tecnológico **[F15]**. Tetos de subsídio e regras mudam por estado e edital (ver "Não verificado").
- **[síntese]** O Sebraetec é para inovação e tecnologia, não para consultoria de gestão geral. Para os dois usuários, pode subsidiar mapeamento de processos, design ou adoção de tecnologia. O agente pode sugerir a consulta ao Sebrae estadual.

---

## 8. Modos de falha e como evitá-los

| Falha | Evidência | Prevenção (o que o agente faz) |
|---|---|---|
| **Recomendação que ninguém adota** | Turner: muito dinheiro paga "impractical data and poorly implemented recommendations" **[F37]**. Sebrae: frustração por "não haverem conseguido colocar tudo em prática" **[F16]** | Contratar participação e responsabilidade, não só entregáveis (Block **[F11]**). Pedir decisão com dono e prazo. Plano 5W2H. Acompanhar a implementação |
| **Cliente terceiriza o problema** | "clients continue to own their own problems"; senão "we have already lost the war" **[F9]** | Modo processo; o cliente participa do diagnóstico e decide |
| **Resolver o problema errado** (pedido ≠ problema) | Premissa do modelo médico: cliente "has correctly identified the sick area" **[F9]**. Sebrae: muitos empresários não identificam as próprias dores **[F16]** | Separar pedido de problema no diagnóstico **[F10]**; árvore de problemas; validar com quem é afetado |
| **"Dicas" em vez de diagnóstico** | Críticas a atendimentos de 40 a 60 min, por telefone, "meras 'dicas'" **[F16]** | Coletar dados antes de recomendar; relatório de diagnóstico com evidências |
| **Sem continuidade** | "não teve continuidade, faltou um plano de ação" **[F16]** | Roadmap, check-ins periódicos, painel de KPIs |
| **Escopo e expectativas vagos** | ISO: contratar escopo, entregáveis e critérios de aceite **[F1]**. CMC: termos por escrito antes de começar **[F7]** | Proposta com fora de escopo e aceite explícitos; mudanças registradas |
| **Promessa de resultado** | CMC proíbe garantir resultados quantitativos fora de controle **[F7]** | Falar em metas, hipóteses e premissas |
| **Análise demais, foco de menos** | Conn e McLean: priorizar o caminho crítico; começar por estimativas simples; "lots of mistakes result from skipping steps" **[F8]** | Hipótese desde o dia 1; árvore MECE; 80/20 |
| **Bom relatório que não convence** | "Problem solving isn't over until you can synthesize [...] and tell a story that convinces someone to act" **[F8]** | Síntese em pirâmide: resposta primeiro, depois os argumentos |
| **Ignorar pessoas e mudança** | McKinsey: cerca de 70% das transformações ficam abaixo do esperado; os fatores são liderança, engajamento e infraestrutura de mudança, não falta de conhecimento (via busca, páginas não abertas, ver "Não verificado") | Envolver quem muda o trabalho (Block **[F11]**); pilotos; comunicação |
| **Ganhos que somem no fim** | Kubr: encerrar com responsáveis nomeados para benefícios futuros **[F10]**. ISO: avaliação e aceite de encerramento **[F1]** | Transferir capacidade (Turner: aprendizagem do cliente **[F37]**) e nomear donos do acompanhamento |
| **Barreira de valor na PME** | Empresários estimam o valor da consultoria pelo salário de um profissional, não pelo retorno **[F16]** | Mostrar o caso de negócio (impacto esperado × custo) desde a proposta |
| **Exceder a competência legal** | §7.3 | Encaminhar ao profissional habilitado |

---

## Fontes

| # | Título | URL | O que sustentou |
|---|---|---|---|
| F1 | ISO 20700:2017 *Guidelines for management consultancy services* (prévia oficial iTeh: sumário, cl. 1–4.4.3) | https://cdn.standards.iteh.ai/samples/63501/97bc8b0046b149cea61d4ab922a4ef6f/ISO-20700-2017.pdf | Definições (3.1–3.25), processo contratação/execução/encerramento, responsabilidades, avaliação contínua, políticas 4.4, estrutura das cl. 5–7 e anexos |
| F2 | CMC-Canada, "ISO 20700: Guidelines for Management Consultancies" | https://www.cmc-canada.ca/blog/Our-Blog/iso-20700-guidelines-for-management-consultancies | ISO 20700 não é norma certificável nem "how to methodology" |
| F3 | Target Normas, ABNT NBR ISO 20700 | https://normas.com.br/visualizar/abnt-nbr-nm/14056/abnt-nbriso20700-diretrizes-para-servicos-de-consultoria-organizacional | Existência da versão brasileira (jan/2025, "Diretrizes para serviços de consultoria organizacional"); só via resultado de busca |
| F5 | CMC-Global, ficha do IBCO | https://www.cmc-global.org/node/164 | Fundação 1968, membro do ICMCI desde 2001, visão, objetivo de fazer cumprir o Código de Ética |
| F6 | ICMCI, *Professional Standards* (apresentação à AMD, out/2021) | https://www.cmc-global.org/sites/default/files/public/icmci_amd-competence_framework.pdf | Quatro áreas de competência, três níveis, atualizações, código: servir Clients/Society/Organisation/Colleagues/Profession |
| F6b | ICMCI, Code of Responsible Use of AI (rascunho), via busca | https://www.cmc-global.org/sites/default/files/public/code_of_responsible_use_of_artificial_intelligence.pdf | Existência do rascunho; status incerto (não aberto) |
| F7 | CMC-Canada, Code of Professional Conduct | https://cmc-canada.ca/codeofprofessionalconduct | Confidencialidade, conflito, independência, honorários, competência, termos por escrito, não garantir resultados |
| F8 | Conn & McLean, *Bulletproof Problem Solving* (Wiley, excerto cap. 1) | https://catalogimages.wiley.com/images/db/pdf/9781119553021.excerpt.pdf | 7 passos, "one-day answer", árvores lógicas/hipóteses, priorização e caminho crítico, síntese e história |
| F9 | Schein, "A General Philosophy of Helping: Process Consultation", MIT Sloan Mgmt Review, 1990 | https://sloanreview.mit.edu/article/a-general-philosophy-of-helping-process-consultation/ | Três modelos de ajuda e premissas; o cliente é dono do problema |
| F10 | Umbrex, "Kubr's Five-Phase Consulting Process" (secundária) | https://umbrex.com/?p=404615 | Fases de Kubr/OIT: entrada, diagnóstico, planejamento, implementação, encerramento |
| F11 | Umbrex, "Block's Five Phases of Flawless Consulting" (secundária) | https://umbrex.com/?p=404592 | Fases de Block, contratar participação, decisão do cliente, ciclo não linear |
| F12 | VRI Consulting, reprodução da CBO 2521-05 | https://www.vriconsulting.com.br/trabalhista/ocupacao.php?cbo=252105 | Sinônimos "consultor de organização/administrativo", hierarquia CBO, grades de atividade |
| F15 | Sebrae/PR, Guia Complementar Sebraetec (mar/2024) | https://sebraepr.com.br/sebraetec/wp-content/uploads/2024/02/Guia-Complementar-Sebraetec.pdf | Tipos de serviço, definição de consultoria tecnológica, áreas temáticas |
| F16 | Sebrae-SP, "Consultoria & Assessoria: pesquisa quali e quanti" (nov/2022) | https://datasebrae.com.br/wp-content/uploads/2023/01/Opinioes_das_MPEs_sobre_Consultoria_e_Assesssoria_2022_Quali_e_Quanti.pdf | Percepção das PMEs, consultoria × assessoria, críticas, dores, barreira de valor, falta de continuidade |
| F17 | LC 123/2006 (Planalto) | https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp123.htm | Limites ME/EPP (art. 3º); dispensa do visto de advogado (art. 9º, §2º) |
| F18 | Lei 4.769/65 (Planalto) | https://www.planalto.gov.br/ccivil_03/leis/l4769.htm | Campo do administrador (art. 2º), exercício privativo (art. 3º), registro de empresas (art. 15) |
| F18b | Resultados de busca sobre registro de consultorias no CRA (secundários) | p.ex. https://www.migalhas.com.br/arquivos/2024/3/951E09BAB9FEA7_NaoobrigatoriedadeinscricaoCRA.pdf | Jurisprudência mista (só via busca) |
| F19 | Lei 8.906/94, Estatuto da OAB (Planalto) | https://www.planalto.gov.br/ccivil_03/leis/l8906.htm | Atividades privativas da advocacia; visto em atos constitutivos |
| F20 | Decreto-Lei 9.295/46 (Planalto) | https://www.planalto.gov.br/ccivil_03/decreto-lei/del9295.htm | Registro no CRC, trabalhos técnicos de contabilidade, privatividade |
| F21 | Portal do Investidor (gov.br), "Consultor de Valores Mobiliários" | https://www.gov.br/investidor/pt-br/investir/como-investir/profissionais-do-mercado/consultor-de-valores-mobiliarios | Definição, registro obrigatório na CVM, Res. CVM 19/21 |
| F22 | Lei 6.530/78 (Planalto) | https://www.planalto.gov.br/ccivil_03/leis/l6530.htm | Competência do corretor de imóveis |
| F23 | Comunidade Sebrae PR, "Tudo que você precisa saber sobre matriz SWOT" | https://sebraepr.com.br/comunidade/artigo/tudo-que-voce-precisa-saber-sobre-matriz-swot | SWOT: interno × externo, passos, cruzamentos |
| F24 | Comunidade Sebrae PR, "DFC e DRE" | https://sebraepr.com.br/comunidade/artigo/dfc-e-dre-demonstrativos-essenciais-para-a-saude-financeira-de-sua-empresa | DRE (competência) × DFC (caixa), usos |
| F25 | Comunidade Sebrae PR, "Siga as siglas: 5W2H" | https://sebraepr.com.br/comunidade/artigo/serie-siga-as-siglas-capitulo-de-hoje-5w2h | As 7 perguntas do 5W2H |
| F26 | Porter, "The Five Competitive Forces That Shape Strategy", HBR 2008 | https://hbr.org/2008/01/the-five-competitive-forces-that-shape-strategy | As cinco forças e o objetivo da análise |
| F27 | Strategyzer, "The Business Model Canvas" | https://www.strategyzer.com/library/the-business-model-canvas | 9 blocos; Canvas como hipótese |
| F28 | HBS Institute for Strategy & Competitiveness, "The Value Chain" | https://www.isc.hbs.edu/strategy/business-strategy/Pages/the-value-chain.aspx | Cadeia de valor: atividades que geram vantagem |
| F29 | Balanced Scorecard Institute, "BSC Basics" | https://balancedscorecard.org/bsc-basics-overview/ | Quatro perspectivas; mapa estratégico |
| F30 | What Matters, "OKR meaning" | https://www.whatmatters.com/faqs/okr-meaning-definition-example | OKR: 1 objetivo e 3 a 5 KRs, ciclo trimestral; OKR × KPI |
| F31 | ABPMP Brasil, BPM CBOK v3.0 em português (2013, repositório UFAM) | https://edoc.ufam.edu.br/bitstream/123456789/8498/1/ABPMP_CBOK_Guide_Portuguese%20%28V%203.0_2013%29.pdf | 9 áreas de conhecimento; BPMN no cap. 3 |
| F32 | Comunidade Sebrae PR, "Ponto de equilíbrio ou break-even point" | https://sebraepr.com.br/comunidade/artigo/ponto-de-equilibrio-ou-break-even-point-apurou | MC e PE, exemplo numérico |
| F33 | Comunidade Sebrae PR, "Você sabe calcular o valor de venda..." | https://sebraepr.com.br/comunidade/artigo/voce-sabe-calcular-o-valor-de-venda-de-seus-produtos-ou-servicos-2 | Fórmula da MC, faturamento-alvo, fatores de preço |
| F34 | Comunidade Sebrae PR, "Funil de conversão" | https://sebraepr.com.br/comunidade/artigo/funil-de-conversao-uma-estrategia-essencial-para-o-sucesso-do-marketing-digital | Etapas do funil e métricas |
| F35 | David Skok, "SaaS Metrics 2.0" (For Entrepreneurs) | https://www.forentrepreneurs.com/saas-metrics-2-definitions-2/ | CAC, LTV, LTV:CAC > 3, payback < 12 meses, churn, MRR/ARR |
| F36 | ROI Institute, "ROI Methodology" | https://roiinstitute.net/roi-methodology/ | Cinco níveis de avaliação e isolamento do efeito |
| F37 | Turner, "Consulting Is More Than Giving Advice", HBR 1982 (página de resumo) | https://hbr.org/1982/09/consulting-is-more-than-giving-advice | Hierarquia de objetivos; recomendações mal implementadas; ver "Não verificado" sobre a lista completa |
| F38 | Ministério da Fazenda, "Como será a transição para o novo modelo de tributação?" | https://www.gov.br/fazenda/pt-br/acesso-a-informacao/acoes-e-programas/reforma-tributaria/perguntas-e-respostas/como-sera-a-transicao-para | Cronograma 2026–2033 |
| F39 | Receita Federal, "CGSN atualiza regras do Simples Nacional para adequação à Reforma Tributária do Consumo" (ago/2026) | https://www.gov.br/receitafederal/pt-br/assuntos/noticias/2026/agosto/cgsn-atualiza-regras-do-simples-nacional-para-adequacao-a-reforma-tributaria-do-consumo | Simples híbrido, prazos de opção 2027, Res. CGSN 190 e 191/2026 |
| F40 | CGIBS, "Opção do contribuinte por Simples Nacional ou pelo regime regular de CBS e IBS para 2027" (30/09/2026) | https://www.cgibs.gov.br/embora-os-periodos-sejam-parecidos-tratam-de-escolhas-diferentes-por-isso-e-importante-entender-cada-situacao | Janelas de opção (divergente de F39) |
| F41 | Lei 4.119/62 (Planalto) | https://www.planalto.gov.br/ccivil_03/leis/1950-1969/l4119.htm | Funções privativas do psicólogo (art. 13, §1º) |

---

## Não verificado

1. **Código de Ética do IBCO:** o IBCO declara o objetivo de fazer cumprir um código **[F5]**, mas não encontrei o texto publicado. O "Código de Ética do Consultor" que aparece nas buscas é da ABCO, outra entidade, e não o abri.
2. **ABNT NBR ISO 20700:2025:** a existência e o título vêm de página de venda de normas vista só pela busca. Não sei se é tradução idêntica da ISO 20700:2017. O conteúdo das cláusulas 5.5 a 7.5 da ISO (além dos títulos) e o Anexo C ("basic structure of consulting activities") não estavam na prévia. A página oficial da ISO deu 403.
3. **Texto oficial da CBO (mtecbo.gov.br):** usei uma reprodução da tabela. A descrição sumária oficial da família 2521 não foi lida.
4. **Kubr (OIT) e Block:** os nomes das fases vêm de resumos secundários (Umbrex) e de um registro de catálogo visto só na busca. Os livros não foram abertos. O rótulo da 5ª fase de Block varia por edição.
5. **Lista completa dos 8 objetivos de Turner (HBR 1982):** confirmei apenas o tema (hierarquia de objetivos, recomendações mal implementadas). Pela literatura, a lista costuma ser: 1 fornecer informação, 2 resolver problemas, 3 fazer diagnóstico (que pode redefinir o problema), 4 fazer recomendações, 5 apoiar a implementação, 6 construir consenso e comprometimento, 7 facilitar a aprendizagem do cliente, 8 melhorar de forma permanente a efetividade organizacional. Só "facilitar a aprendizagem do cliente" (nº 7) foi confirmado em página aberta. A PDF integral deu 403.
6. **Artigo da McKinsey sobre os 7 passos e a estatística de "70% das transformações falham":** as páginas da McKinsey não responderam (timeout). Usei o excerto do livro (F8) para os passos. O dado de 70% vem só de resultados de busca, e a própria McKinsey não aponta um estudo primário único.
7. **ASQ (PDCA, Ishikawa, Pareto), CIPD/ICAEW (PESTEL), OMG (BPMN) e ICF (definição de coaching):** as páginas bloquearam acesso (403/404). As descrições dessas ferramentas são as clássicas, sem citação aberta.
8. **Kaplan & Norton (HBR 1992):** só abri a introdução. As quatro perspectivas vieram do BSC Institute (F29).
9. **Sebrae "Referenciais de Consultoria" e PDFs do sebrae.com.br** (ponto de equilíbrio, DRE, FOFA, alerta "falsa sensação de otimismo" da SWOT): o servidor devolveu HTML em vez do PDF. Usei artigos da Comunidade Sebrae PR no lugar.
10. **Teto de subsídio do Sebraetec** (a busca citou "até R$ 30.000 por empresa demandante" em revisão do regulamento) e o edital de 2026: não abertos. Os valores variam por estado e por edital.
11. **Prazos de opção Simples × regime regular para 2027:** Receita **[F39]** e CGIBS **[F40]** divergem. A janela do 1º semestre de 2027 já se encerrou em 2026. Confirmar no Portal do Simples Nacional.
12. **Registro no CRA de empresas de consultoria:** a lei foi lida **[F18]**, mas a jurisprudência (mista) só apareceu em resultados de busca. Exige análise jurídica.
13. **Laudo de avaliação de imóveis (ABNT NBR 14653, engenheiro/arquiteto) × parecer de avaliação mercadológica do corretor (normas do COFECI):** não pesquisado. Relevante para o cliente imobiliário. Tratar como "encaminhar".
14. **Limite do MEI e Fator R / Anexos do Simples:** fora do escopo (só a referência), não verificados.
