# ERP consultant canon — the implantação method, sourced (consultor de ERP)

> **Status:** v0, 2026-12-10. Owner decision the same day: Noctus builds its OWN ERP-consultant agent instead of hiring one, and uses it first on NoctusAI's own operation (audit) and on One, then on clients.
> **Owner agent:** `consultor-de-erp` (`.claude/agents/consultor-de-erp.md`). Sister agents: `implantador` (people and adoption) and the business consultant (in research).
> **How to read it:** the body below is the sourced research in pt-BR, kept verbatim so every claim keeps its source code ([MS-FIT], [SAP-ACT]…). "(síntese)" marks a conclusion drawn across sources, not a source claim. The "Não verificado" list at the end is part of the canon: do not cite those items as fact.
> **Re-verify:** salaries, NFS-e Nacional dates and vendor method pages change; re-open the URLs before quoting a number to anyone outside the team.


---

## 1. Definição: o que o consultor é (e o que não é)

### 1.1 O papel

O consultor de implantação traduz como a empresa trabalha em como o sistema vai funcionar, e conduz a empresa até usar o sistema no dia a dia. Nas metodologias dos fornecedores, o trabalho é organizado em torno de **processos de negócio**, não de telas ou de listas soltas de requisitos: "processos são mais ricos em contexto que uma lista de requisitos" e mostram as conexões entre áreas, papéis, tarefas e sistemas [MS-PROC].

### 1.2 Funcional, técnico e técnico-funcional

| Papel | O que faz | Fonte |
|---|---|---|
| **Consultor funcional** | "Traduz requisitos de negócio em configuração do sistema". Configura mais do que programa e conduz workshops com as áreas de negócio. | [SAP-PRESS] |
| **Consultor técnico** | Cuida da arquitetura, desempenho, segurança e extensibilidade: instalação, upgrades, integrações, ajuste de desempenho. | [SAP-PRESS] |
| **Desenvolvedor** | Constrói e customiza o software para necessidades específicas (no SAP, ABAP). Em muitas fontes, entra no mesmo grupo "técnico". | [SAP-PRESS] |
| **Técnico-funcional** | Papel híbrido que "une conhecimento profundo de processos de negócio com competência de implementação técnica". | [SAP-PRESS] |
| **Analista de migração de dados / data steward** | Planeja a migração, define regras e definições dos dados, valida a qualidade. | [MS-DATAMIG] |

**Para o nosso contexto (síntese):** como a plataforma é nossa, o agente atua como **consultor técnico-funcional**: descobre e desenha o processo (funcional) e sabe o que a plataforma faz por configuração e o que exigiria desenvolvimento (técnico). A construção em si continua com a engenharia.

### 1.3 Papéis do lado do cliente

| Papel | Responsabilidade | Fonte |
|---|---|---|
| **Patrocinador (sponsor) / comitê executivo** | Garante recursos e decide prazo e orçamento. A falta de apoio executivo faz o projeto ser visto como "projeto de TI". | [PANO-BUDGET]; [REG-GARTNER] ("tem que haver patrocínio executivo"; "não é TI *e* negócio, é responsabilidade compartilhada") |
| **Dono do processo (business process owner)** | Decide como o processo deve funcionar. Aparece como papel do cliente na estrutura de workstreams do SAP Activate. | [SAP-ACT] (só a lista de papéis; o texto completo dos papéis não abriu, ver "Não verificado") |
| **Especialista de negócio (SME / business process expert)** | Participa dos workshops de fit-to-standard e é registrado nos itens do catálogo de processos. | [MS-PROC] |
| **Usuário-chave (key user)** | O "multiplicador e validador": aprende primeiro, ajuda a validar (homologação/UAT) e treina os colegas. | [SENIOR]: "os key-users têm papel central, atuando como multiplicadores e validadores" |
| **Champions** | Usuários que espalham o uso entre colegas, coletam feedback e conectam pessoas a recursos. Não substituem o suporte de TI nem o treinamento formal. | Microsoft Adoption (resumo de busca; a página não abriu, ver "Não verificado") |

### 1.4 Analista de negócios e analista de processos

- O **analista de processos** modela o estado atual (AS-IS). O **designer de processos** modela o estado futuro (TO-BE) [CBOK, cap. 2].
- O consultor de ERP faz as duas coisas *e ainda* configura, migra, testa, treina e acompanha o go-live. O analista de negócios costuma parar na especificação **(síntese)**.

### 1.5 Enquadramento oficial no Brasil (CBO)

Não existe código CBO próprio para "consultor de ERP". Há dois enquadramentos aproximados:

- **CBO 2124-05, Analista de desenvolvimento de sistemas:** tem como sinônimos "Consultor de sistemas de TI" e "Consultor de tecnologia da informação". As atividades incluem levantar necessidades dos usuários, definir requisitos, **implantar sistemas**, elaborar documentação e manuais, testar, prestar suporte e "adequar soluções às necessidades do cliente" [CBO-212405].
- **CBO 2521-05, Administrador:** tem como sinônimos "Consultor administrativo" e "Consultor de organização". As atividades incluem "administrar sistemas, processos, organização e métodos", diagnosticar processos e definir rotinas de trabalho [CBO-252105].

O consultor funcional fica entre os dois: a parte de processo e organização está na 2521, a parte de sistema na 2124 **(síntese)**.

### 1.6 O que o consultor **não** é

**(síntese a partir de [MS-FIT], [PANO-BUDGET], [REG-GARTNER], [PROSCI-ERP])**

- **Não é quem copia o sistema antigo.** O erro clássico é recriar os processos do legado, o que gera customização cara e desnecessária [MS-FIT].
- **Não é só quem dá treinamento.** Tratar gestão da mudança como "apenas treinamento" é uma das causas de estouro de orçamento [PANO-BUDGET].
- **Não é dono das decisões de negócio.** Quem decide é o dono do processo ou o patrocinador. O consultor recomenda, mostra opções e mostra o impacto.
- **Não sai no go-live.** A implantação "não termina na virada de chave" [SENIOR]. O valor costuma aparecer depois do go-live [PROSCI-ERP].
- **Não é um projeto de TI.** A responsabilidade é compartilhada com o negócio [REG-GARTNER].

---

## 2. Ciclo de vida da implantação, fase a fase

### 2.1 Como as metodologias se correspondem

| Fase genérica | SAP Activate [SAP-ACT] | Microsoft Success by Design [MS-SbD] | Oracle OUM [OUM, só cópias de terceiros] | Etapas no mercado BR [SENIOR] |
|---|---|---|---|---|
| Descoberta | Discover | Discover (também chamada Strategize) | Inception | Diagnóstico e planejamento |
| Preparação / mobilização | Prepare | Initiate | Inception | Diagnóstico e planejamento |
| Exploração / desenho (fit-to-standard, fit-gap) | Explore | Initiate → Implement (desenho) | Elaboration | Diagnóstico (AS-IS/TO-BE) |
| Construção / configuração | Realize | Implement | Construction | Instalação e parametrização |
| Migração de dados | Workstream Data Management (corre do Prepare ao Deploy) | Data management (atravessa as fases) | Construction/Transition | Migração de dados |
| Testes, incluindo UAT | Realize (termina em teste integrado + UAT) | Implement → Prepare (UAT final) | Transition | Treinamento e homologação |
| Treinamento | Workstream Solution Adoption | Prepare (training strategy) | Transition | Treinamento e homologação |
| Cutover / go-live | Deploy | Prepare (cutover, go/no-go) → go-live | Transition | Go-live |
| Hypercare / pós-go-live | Deploy (hypercare) | Operate (estabilização) | Production | Go-live com suporte assistido |
| Melhoria contínua | Run | Operate (próximas fases) | Production | Sustentação e melhoria contínua |

O SAP Activate trata Prepare, Explore, Realize e Deploy como fases centrais, e Discover e Run como adicionais [SAP-ACT]. O Success by Design se declara "agnóstico de metodologia" e deve ser usado "como complemento" da metodologia escolhida pelo time [MS-SbD]. A TOTVS tem uma metodologia própria com documentos numerados "MIT" (ex.: MIT021 Plano de Projeto), mas não consegui abrir a fonte primária (ver "Não verificado").

### 2.2 Detalhe por fase

#### Fase 0 — Descoberta (Discover / Strategize)

- **Entradas:** dor do negócio, objetivos, orçamento, sistemas e planilhas atuais.
- **Atividades:**
  - Levantar e validar requisitos de negócio e fechar a abordagem de solução em alto nível [MS-SbD].
  - Analisar valor e impacto e esclarecer arquitetura e infraestrutura [SAP-ACT].
  - **Quantificar os benefícios esperados antes de implantar**: "o primeiro passo para realizar benefícios é quantificá-los antes da implementação" [PANO-2024].
  - Fazer avaliação de prontidão dos dados [MS-SbD].
- **Entregas:** estratégia e roteiro, análise de valor e impacto, estratégia de implantação [SAP-ACT]. A revisão de arquitetura (Solution Blueprint Review) já começa aqui [MS-SbD].
- **Critério de saída (síntese):** escopo em alto nível e metas de negócio mensuráveis aprovados pelo patrocinador.

#### Fase 1 — Preparação / mobilização (Prepare / Initiate)

- **Atividades:**
  - Definir escopo e governança, montar o ambiente de testes (sandbox), alocar recursos, papéis e responsabilidades, detalhar os planos de gestão [SAP-ACT].
  - Definir todos os *workstreams* em escopo e atualizar o plano de projeto [MS-SbD].
  - Usar processos para definir e comunicar o escopo, organizados num **catálogo de processos** hierárquico e numerado [MS-PROC].
- **Entregas:** plano de projeto, escopo por catálogo de processos, matriz de papéis, ambiente de testes.
- **Critério de saída (síntese):** kick-off feito, usuários-chave nomeados por área, escopo assinado.

#### Fase 2 — Exploração / desenho (Explore; fit-to-standard e fit-gap)

- **Atividades:**
  - **Workshops de fit-to-standard:** demonstrar o processo padrão no sandbox e capturar configurações, lacunas e valores de configuração [SAP-ACT].
  - Trabalhar de forma iterativa, dos processos centrais para os subprocessos e variantes, em workshops por área de processo [MS-FIT].
  - Fazer o **fit-gap** depois do fit-to-standard [MS-FIT].
  - Detalhes de método na seção 3.
- **Entregas:** backlog de produto [SAP-ACT]; *solution blueprint*, ou seja, a visão de como o sistema suporta os processos [MS-PROC]; lista de gaps com decisão por item.
- **Critério de saída:** desenho da solução confirmado [SAP-ACT]. Riscos da revisão de arquitetura tratados antes que a construção avance demais [MS-SbD].

#### Fase 3 — Construção / configuração (Realize / Implement)

- **Atividades:**
  - Construir de forma ágil, iterativa e incremental a partir do backlog [SAP-ACT].
  - Configurar e desenvolver somente o delta sobre o padrão [SAP-ACT].
  - Fazer testes unitários durante as sprints [SAP-ACT].
  - Entregar processos funcionando no software "o mais cedo possível" e testá-los de forma incremental [MS-PROC].
  - Fazer revisões de implementação sobre modelo de dados, segurança, integrações, ALM e estratégia de teste [MS-SbD].
  - Registrar decisões e prints de cada configuração concluída [MS-PROC].
- **Entregas:** funcionalidade pronta para produção [SAP-ACT].
- **Critério de saída:** "teste integrado completo e teste de aceitação do usuário antes de seguir para o Deploy" [SAP-ACT]. É o único *quality gate* explícito na página do curso SAP.

#### Fase 3b — Migração de dados (atravessa as fases)

Ver seção 4. Regra de ouro: testar a migração pelo menos uma vez nos ambientes de teste integrado e de UAT [MS-DATAMIG].

#### Fase 4 — Testes, incluindo UAT

- **Entradas:** escopo de teste derivado dos processos e requisitos [MS-TEST].
- **Atividades:** a estratégia de teste precisa ter:
  - escopo claro;
  - plano com ciclos;
  - **critérios de entrada e saída por tipo de teste**;
  - rastreamento de resultado e dono por caso de teste [MS-TEST].
- **Tipos de teste:** unitário, integração, sistema, aceitação do usuário (UAT) e regressão [MS-TEST]. Incluir também os requisitos não funcionais: desempenho, usabilidade e continuidade [MS-TEST].
- **Regra prática:** cada caso de teste ligado ao processo de negócio que ele valida [MS-TEST]. Pelo menos um caso de teste por processo de nível detalhado [MS-PROC].
- **Critério de saída (aceite):** o último ciclo deve confirmar que a solução atende aos requisitos e que há um **mock cutover** (ensaio da virada). O aceite é assinado por stakeholders e usuários. Assinar "não significa que a solução é perfeita ou sem bugs", e sim que é "boa o suficiente para operar o negócio com segurança" [MS-TEST].
- **Quem faz o UAT:** os especialistas e usuários-chave do cliente lideram o UAT [SAP-S4] (resumo de busca; ver "Não verificado").

#### Fase 5 — Treinamento

- O objetivo é que todos os usuários saibam fazer o seu trabalho no sistema novo, o que gera adoção [MS-TRAIN].
- **Objetivos SMART.** Em vez de "usuários treinados no app", escrever algo como "100% dos técnicos fazem o treinamento antes do cutover" e "todos concluem a ordem de serviço sem ajuda; o cadastro de lead leva menos de 3 minutos" [MS-TRAIN].
- O treinamento continua depois do go-live e inclui recém-contratados [MS-TRAIN].
- O material é organizado por processo e por papel, ligado aos perfis de acesso [MS-PROC].
- **No SAP Activate:** planejado no Prepare e Explore, material preparado no Realize, executado no Realize, Deploy e Run [SAP-ACT].

#### Fase 6 — Cutover e go-live (Deploy / Prepare)

- **Checklist de prontidão** [MS-GOLIVE]:
  1. Teste integrado, UAT e teste de desempenho concluídos e assinados.
  2. Pacotes prontos para produção.
  3. Plano de migração de dados.
  4. Plano de cutover assinado.
  5. Treinamento concluído e perfis de acesso corretos.
  6. Licenças.
  7. Plano de suporte de produção assinado.
  8. Riscos críticos das revisões anteriores mitigados.
- **Plano de cutover:** critérios de go/no-go, mock go-lives agendados, modelo de suporte pronto, *runbook* com tarefas, donos, durações e dependências [MS-SbD-PREP]. O cutover é sequenciado pelas dependências entre processos [MS-PROC].
- **Revisão de prontidão:** é o *quality gate* do deploy. Não deve ser feita "a poucos dias do go-live", nem cedo demais [MS-GOLIVE].
- **Suporte no go-live:** suporte em 1º, 2º e 3º nível, caminho de escalonamento, cobertura fora do horário comercial [MS-GOLIVE].

#### Fase 7 — Hypercare / pós-go-live

- **SAP:** o Deploy inclui *sustainment e hypercare*, com o time presente por um período predeterminado [SAP-ACT].
- **Microsoft:** no Operate, o objetivo é "estabilização" e a passagem para melhorias da próxima fase [MS-SbD]. A passagem do projeto para o suporte deve ser gradual. Os SLAs devem ser baseados em necessidade real do negócio, com escalonamento formal [MS-SUPPORT].
- **Mercado BR:** "suporte assistido nos primeiros dias" [SENIOR].
- A duração do hypercare **não** é fixada nas fontes abertas (ver "Não verificado").

#### Fase 8 — Melhoria contínua (Run / Operate)

- **SAP Run:** gestão de incidentes e mudanças, monitoramento, upgrades [SAP-ACT].
- **Microsoft Operate:** monitorar a saúde, aplicar atualizações, manter um processo de mudança após o go-live [MS-GOLIVE].
- **Benefícios:** medir a realização dos benefícios quantificados na descoberta [PANO-2024].

---

## 3. Mapeamento de processos e requisitos

### 3.1 AS-IS e TO-BE (BPM CBOK, ABPMP)

O BPM CBOK v3.0 (ABPMP, 2013, em português) organiza o tema em capítulos [CBOK]:

- **Cap. 3, Modelagem de processos:** notações e padrões, incluindo BPMN, e níveis de processo.
- **Cap. 4, Análise de processos:** entende eficiência e eficácia; "o foco é compreender os processos atuais ('AS-IS')".
- **Cap. 5, Desenho de processos:** "concepção de novos processos de negócio e a especificação de como esses funcionarão, serão medidos, controlados e gerenciados"; "criação do modelo futuro ('TO-BE')".

**Técnicas de levantamento** listadas no CBOK (cap. 4) [CBOK]:

| Técnica | Observação do CBOK |
|---|---|
| Pesquisa | — |
| Entrevista | Com donos do processo, executores e quem fornece entradas ou recebe saídas. |
| Workshop estruturado | Reunião facilitada. Pode custar mais, mas o modelo produzido exige menos acompanhamento depois. |
| Conferência via web | — |
| Observação direta | Ver o processo "em primeira mão". Risco: o executor muda o comportamento quando observado, e a observação pode não capturar as variações entre grupos e locais. |
| "Fazer em vez de observar" | — |
| Análise de vídeo | — |
| Simulação de atividades | — |

**Na prática de ERP:** mapear primeiro o AS-IS, depois o TO-BE usando as capacidades do sistema como guia [MS-PROC]. O guia brasileiro da Senior põe AS-IS/TO-BE na etapa 1, "Diagnóstico e planejamento" [SENIOR].

**Ressalva (síntese):** em fit-to-standard puro (SAP, Microsoft), o AS-IS é mapeado só até entender a operação. O detalhe vai para o TO-BE sobre o padrão do sistema, para não "pavimentar" o processo antigo [MS-FIT].

### 3.2 BPMN

- O BPMN é um padrão OMG (originado na BPMI). As **raias** representam papéis e o trabalho flui de papel em papel [CBOK, 3.3.1].
- Os modelos devem seguir padrões corporativos sobre quando criar raias e como decompor atividades [CBOK].
- O CBOK descreve níveis de processo do contextual ao detalhado (3.6). O catálogo da Microsoft também é hierárquico: área nível 2 → processos → padrões de nível 4 [MS-PROC] [MS-FIT].

### 3.3 Fit-to-standard e fit-gap

| Conceito | Definição | Fonte |
|---|---|---|
| **Fit-to-standard** | Comparar os processos atuais com os processos padrão do sistema, adotar as boas práticas sempre que possível e adaptar só onde necessário. Cultura: "adote sempre que possível, adapte só onde justificado". | [MS-FIT] |
| **Fit-gap** | Identificar as lacunas entre a necessidade e o padrão, e decidir como preenchê-las. Feito **depois** do fit-to-standard. | [MS-FIT] |

**Campos mínimos por requisito no fit-gap** [MS-FITGAP-TRAIN]:

1. **Categoria:** atende (*fit*), configuração, customização ou outro.
2. **Esforço:** baixo/médio/alto, escala 1–10 ou tamanhos de camiseta, desde que consistente.
3. **Prioridade:** vem do negócio. O arquiteto pode subir itens de fundação.
4. **Notas de implementação:** a premissa de como fechar o gap.

Regra: quando há *fit*, **não** recriar como desenvolvimento customizado. Quem faz o fit-gap precisa conhecer bem o que o produto faz de fábrica [MS-FITGAP-TRAIN].

### 3.4 Customização × configuração × mudança de processo (árvore de decisão)

Antes de customizar, considerar [MS-FIT]:

- complexidade, custo e tempo de construir **e manter**;
- impacto em usabilidade, funcionalidade e desempenho;
- redundância futura: o produto pode lançar o recurso depois;
- meios alternativos: low-code, solução de parceiro.

Use os mapas de processo para mostrar o impacto também nos processos conectados [MS-FIT].

**Árvore de decisão (síntese de [MS-FIT], [PANO-BUDGET], [REG-GARTNER]):**

1. O padrão já atende? Adotar (*fit*).
2. Atende com configuração ou parâmetro? Configurar.
3. O processo do cliente pode mudar sem perder valor? Mudar o processo, com gestão da mudança.
4. É um diferencial competitivo real? Estender ou customizar, registrando custo de manutenção.
5. Caso contrário, contornar fora do sistema ou entrar no backlog como "Won't have this time".

**Riscos de customizar demais:**
- Customização excessiva é uma das 8 causas de estouro de orçamento da Panorama [PANO-BUDGET].
- "Customização que se agarra aos fluxos existentes" é uma das causas de fracasso citadas pela Gartner [REG-GARTNER].

**No nosso contexto (síntese):** "customizar" vira "desenvolver feature na plataforma". O critério de reuso é se mais de um cliente vai usar.

### 3.5 Priorização: MoSCoW (DSDM / Agile Business Consortium)

| Categoria | Definição [MOSCOW] |
|---|---|
| **Must have** | "Minimum Usable SubseT": o que o projeto *garante* entregar. |
| **Should have** | Importante, mas não vital. É viável sem ele, mesmo que doa ou exija contorno. |
| **Could have** | Desejável, de menor impacto. É o primeiro a cair se o prazo apertar. |
| **Won't have this time** | Acordado como fora deste ciclo. |

**Regra de esforço:** "tipicamente no máximo 60% do esforço em Must" e "cerca de 20% em Could", que funciona como contingência [MOSCOW]. A regra se aplica a **esforço estimado**, não a número de requisitos.

---

## 4. Migração de dados e dados mestres

### 4.1 Tipos de dado

| Tipo | Exemplos | Fonte |
|---|---|---|
| **Configuração** | Moedas, códigos de imposto, parâmetros | [MS-DATAMIG] |
| **Mestres** | Clientes, produtos, fornecedores | [MS-DATAMIG] |
| **Transações em aberto** | Pedidos em aberto, estoque, saldos em aberto | [MS-DATAMIG] |

- O legado pode ser "outro sistema ou uma coleção de planilhas Excel" [MS-DATAMIG]. É o caso típico de PME.
- Para a configuração: manter um **plano de configuração**, uma lista com sequência e dependências (Excel serve). Idealmente, ter um ambiente "golden" só para configuração [MS-DATAMIG].

### 4.2 Etapas

Fonte das etapas: [MS-DATAMIG], salvo indicação.

1. **Descoberta das fontes:** quais dados, de onde vêm, em que volume.
2. **Estratégia:** origem e destino, entidades e volumes, direção, modo (carga completa ou incremental), frequência, ferramentas, **sequência e dependências**, papéis, atividades antes e depois do cutover. Definir no início e atualizar ao longo do projeto.
3. **Mapeamento e transformação** de campos e valores, de origem para destino.
4. **Limpeza (saneamento):** remover duplicados, inconsistências e registros obsoletos *antes* de carregar [SENIOR]. Os usuários que mais conhecem o dado devem ser os "porteiros" da limpeza [MS-DATA].
5. **Cargas de teste (ETL):** pelo menos uma vez no ambiente de teste integrado e no de UAT. A migração não deve rodar ao mesmo tempo que outros testes.
6. **Validação e reconciliação** da qualidade e exatidão no sistema novo.
   - **Síntese:** reconciliar contagens de registros, totais de saldos (ex.: contas a receber por cliente) e amostras conferidas pelo usuário-chave.
   - As fontes abertas citam validação e verificação, mas não um procedimento de reconciliação detalhado.
7. **Carga final no cutover,** conforme o runbook [MS-SbD-PREP].

### 4.3 Governança e papéis

- **Data steward:** define regras e padrões e coordena com as áreas.
- **Analista de migração:** desenha e gerencia o processo.
- **Arquiteto/desenvolvedor de migração:** monta pacotes, transforma, testa e valida.

Fonte: [MS-DATAMIG]. Os dados mestres ficam sob regras de governança documentadas [MS-DATA].

### 4.4 Por que importa

- **Panorama:** a migração mal feita é uma das 8 causas de estouro de orçamento. O erro está em subestimar "limpeza e validação de dados" [PANO-BUDGET].
- **Prosci:** problemas de qualidade de dados minam a confiança dos usuários e atrasam a mudança [PROSCI-ERP].
- **Senior:** a migração ruim compromete a confiança no sistema logo no início [SENIOR].

---

## 5. Gestão da mudança, treinamento e adoção

### 5.1 Por que projetos de ERP falham na adoção

- **Prosci [PROSCI-ERP]:**
  - As organizações põem **92% do orçamento de ERP em tecnologia**.
  - O lado humano responde por **36%** do que os líderes dizem que fariam diferente.
  - Fatores humanos foram avaliados como **6× mais importantes** que os técnicos para aumentar os benefícios do ERP (estudo "Unlocking ERP Implementations").
  - Quem não entende o *porquê* da mudança fica cético, o que "retarda a adoção e corrói o ímpeto".
- **Gartner:** a gestão fraca da mudança organizacional está entre as causas de os 70% de iniciativas não atingirem seus objetivos [REG-GARTNER].
- **Panorama 2024:**
  - Menos da metade das organizações teve foco intenso em gestão da mudança.
  - Entre empresas com **menos de 3.000 funcionários, 8,5%** tiveram pouco ou nenhum foco em gestão da mudança, contra 4% nas maiores.
  - As menores acham que podem tratar a resistência caso a caso, e "em nossa experiência, isso raramente funciona" [PANO-2024].
  - **Isto se aplica diretamente a uma empresa de cerca de 10 pessoas.**

### 5.2 Retorno da gestão da mudança (Prosci, pesquisa Best Practices in Change Management)

Amostra: mais de 2.600 profissionais de mudança [PROSCI-CORR]. Atingimento de objetivos por qualidade da gestão da mudança:

| Qualidade da gestão da mudança | Atingiram objetivos |
|---|---|
| Excelente | 88% |
| Boa | 73% |
| Razoável | 39% |
| Ruim | 13% |

- Excelente é cerca de **7× mais provável** de atingir objetivos do que ruim.
- Quase **5×** mais provável de cumprir prazo.
- Quase **1,5×** mais provável de cumprir orçamento [PROSCI-CORR].
- **Ressalva:** são correlações de dados autodeclarados, não prova de causalidade.

### 5.3 ADKAR (Prosci): modelo individual de mudança

| Elemento | Significado [PROSCI-ADKAR] | Ação típica do consultor (síntese) |
|---|---|---|
| **A**wareness (consciência) | Entender **por que** a mudança é necessária. | O dono comunica o porquê, com dados da dor atual. |
| **D**esire (desejo) | **Escolher** participar e apoiar. | Ganho visível para o usuário, não só para o gestor. Envolver o usuário no TO-BE. |
| **K**nowledge (conhecimento) | Saber **como** mudar e o que é sucesso. | Treino por papel e por processo, com o manual do processo novo. |
| **A**bility (habilidade) | Pôr em prática no dia a dia. | Prática assistida no go-live, usuário-chave ao lado. |
| **R**einforcement (reforço) | Sustentar e evitar recaída. | Métricas de uso, reconhecimento, desligar a planilha antiga. |

**Uso do modelo:** os elementos são sequenciais, mas "não lineares". O apoio vai para o **primeiro elemento não atendido** [PROSCI-ADKAR].

### 5.4 Usuários-chave, champions e treinamento

- **Usuário-chave:** multiplicador e validador [SENIOR]. Nomear um por área (síntese a partir de fontes de mercado BR).
- **Champions:** modelam o uso, compartilham exemplos, coletam feedback e conectam colegas a recursos. Não substituem TI nem treinamento formal. Precisam de uma "carta de papel" com expectativas e escalonamento (Microsoft Adoption; ver "Não verificado").
- **Treinamento:**
  - Começar bem antes do go-live, em várias rodadas. Treino curto demais leva o usuário de volta ao fluxo antigo [PANO-BUDGET].
  - Objetivos SMART [MS-TRAIN].
  - Treinamento contínuo, incluindo novos funcionários [MS-TRAIN].

---

## 6. Módulos típicos de ERP para PME e contexto fiscal brasileiro (só ponteiros)

### 6.1 Módulos

| Módulo | Processo de ponta a ponta típico | Observação |
|---|---|---|
| Financeiro (contas a pagar e receber, tesouraria, conciliação bancária) | Record-to-report, procure-to-pay (parte financeira) | Núcleo de quase todo ERP. |
| Compras | Procure-to-pay | Requisição → pedido → recebimento → pagamento. |
| Vendas / CRM | Lead-to-cash, order-to-cash | O catálogo Microsoft organiza workshops por áreas como "Order to cash" [MS-FIT]. |
| Estoque | Inventory | Benefício menos realizado na Panorama 2024 [PANO-2024]. |
| RH / folha | Hire-to-retire | No Brasil, a folha conversa com o eSocial. |
| Fiscal | Emissão de documentos fiscais e escrituração | Ver 6.2. |
| Projetos / serviços | Project-to-profit | Relevante para consultoria. |

Os nomes dos processos de ponta a ponta seguem a convenção de catálogos de fornecedores, como o business process catalog da Microsoft [MS-PROC] **(síntese)**.

**Para uma consultoria imobiliária de cerca de 10 pessoas (síntese):** o núcleo provável é CRM/funil, operação (processos, documentos, contratos), financeiro (comissões, contas a receber e pagar) e emissão de NFS-e. Estoque e compras devem ser marginais.

### 6.2 Contexto fiscal brasileiro (sem aprofundar)

- **SPED (Sistema Público de Escrituração Digital):** instituído pelo **Decreto nº 6.022/2007**. Os módulos iniciais foram ECD (livros contábeis digitais), EFD (apuração de impostos) e NF-e. Depois vieram EFD-Contribuições, EFD-ICMS/IPI, ECF, CT-e, MDF-e, NFC-e, "entre outros" [SPED].
- **NF-e:** nota fiscal eletrônica de mercadorias, parte do SPED [SPED].
- **NFS-e:** nota de serviço, que é o caso de uma consultoria imobiliária.
  - Existe um portal nacional (padrão nacional, com área para MEI, demais empresas e municípios) [NFSE].
  - O portal noticia que o **Ato Conjunto RFB/CGIBS nº 7/2026** atualizou o cronograma de obrigatoriedade da NFS-e para **IBS e CBS** (Reforma Tributária) [NFSE].
  - As datas exatas não foram verificadas.
- **Ponteiro interno:** para regras fiscais vigentes (Simples, IBS/CBS, NFS-e Nacional), usar o agente `accountant` e a skill `noc-tax-params`. O consultor de implantação **aponta** a exigência; não interpreta a legislação.

---

## 7. KPIs e critérios de sucesso da implantação

### 7.1 Indicadores

| Dimensão | KPI | Como medir (síntese) | Fonte de apoio |
|---|---|---|---|
| Prazo | Go-live na data acordada; desvio em dias | Data real × data da linha de base | Panorama mede % no prazo; mediana de 15,5 meses em empresas médias/grandes [PANO-2024] |
| Custo | Desvio de orçamento (%) | Real × previsto | Panorama: mais da metade ficou dentro do orçamento [PANO-2024] |
| Objetivo de negócio | Benefício realizado × benefício quantificado na descoberta | Por benefício (produtividade, custo, experiência do cliente) | [PANO-2024]; Gartner mede "atingir os objetivos do business case" [REG-GARTNER] |
| Adoção | Taxa de adoção (usuários ativos ÷ usuários previstos; processos rodando só no sistema) | Logs de uso por papel e processo | "User adoption rate" está entre as medidas de impacto de negócio do Success by Design [MS-SbD] |
| Eficiência do processo | Tempo de ciclo do processo (ex.: lead → proposta, proposta → contrato) | Antes × depois, por evento | "Process cycle time reduction" [MS-SbD] |
| Qualidade de dados | % de registros mestres completos, válidos e sem duplicidade; diferenças na reconciliação | Regras de validação + reconciliação | [MS-DATA], [MS-DATAMIG] |
| Qualidade do teste | % de casos de teste aprovados; defeitos críticos abertos no go/no-go | Rastreamento de testes | [MS-TEST] |
| Treinamento | % treinados antes do cutover; tarefa concluída sem ajuda e em tempo-alvo | Objetivos SMART | [MS-TRAIN] |
| Suporte pós-go-live | Volume de chamados por semana (tendência de queda), cumprimento de SLA, tempo de resolução | Helpdesk | SLAs e escalonamento [MS-SUPPORT]. A curva de chamados como critério de fim do hypercare é **prática de mercado não verificada** em fonte primária. |
| Saúde do projeto | Medidas vermelho/amarelo/verde por categoria (arquitetura, governança, competência, suporte etc.) | Revisões periódicas | Success by Design: 7 categorias e mais de 30 medidas [MS-SbD] |

### 7.2 Critério de sucesso em três níveis (síntese)

1. **Projeto:** no prazo, no custo e no escopo Must.
2. **Solução:** UAT assinado, dados reconciliados, go-live sem bloqueio.
3. **Negócio:** adoção sustentada e benefícios realizados. É este nível que a Gartner diz que 70% não atingem.

---

## 8. Modos de falha e fatores de sucesso (com números)

### 8.1 Números

| Dado | Valor | Fonte |
|---|---|---|
| Iniciativas de ERP recentes que não atingirão plenamente os objetivos do business case | **> 70%** | Gartner, dito por Dixie John (Symposium Barcelona, nov./2025) [REG-GARTNER] |
| Iniciativas que falham "catastroficamente" | **25%** | Mesma fonte [REG-GARTNER] |
| Amostra Panorama 2024 | 131 respondentes; receita mediana US$ 200,5 mi; 750 funcionários (mediana) | [PANO-2024] |
| Custo mediano do projeto | US$ 450 mil | [PANO-2024] |
| Duração mediana | 15,5 meses | [PANO-2024] |
| Dentro do orçamento / prazo | "Mais da metade" em ambos | [PANO-2024] |
| Principal causa de estouro de orçamento | Necessidade inesperada de tecnologia adicional | [PANO-2024] |
| Principal causa de estouro de prazo | Restrição de recursos (pessoas e/ou orçamento) | [PANO-2024] |
| PMEs (< 3.000 func.) com pouco ou nenhum foco em gestão da mudança | 8,5% | [PANO-2024] |
| Orçamento de ERP gasto em tecnologia | 92% | [PROSCI-ERP] |
| Peso dos fatores humanos × técnicos nos benefícios | 6× | [PROSCI-ERP] |
| Objetivos atingidos com gestão da mudança excelente × ruim | 88% × 13% (cerca de 7×) | [PROSCI-CORR] |
| Projetos acima do orçamento (Panorama 2024) | 33% (5,3% "significativamente") | Só fonte secundária (ver "Não verificado") |

**Atenção:** a amostra da Panorama é de empresas médias e grandes. Os números de prazo e custo **não** se transferem para uma PME de 10 pessoas. As *causas* se transferem.

### 8.2 Modos de falha

| Modo de falha | Fontes |
|---|---|
| Business case fraco, escopo ambicioso demais, complexidade mal avaliada, escopo que cresce | [REG-GARTNER] |
| Stakeholders puxando para lados diferentes; falta de patrocínio executivo; ERP visto como "projeto de TI" | [REG-GARTNER] [PANO-BUDGET] |
| Escolher o software antes de entender os processos atuais e futuros, o que gera customização cara | [PANO-BUDGET] |
| Customização que reproduz o legado | [MS-FIT] [REG-GARTNER] |
| Expectativas irreais (estimativas otimistas do fornecedor) | [PANO-BUDGET] |
| Recursos inadequados (alocar "quem estiver livre") | [PANO-BUDGET]; também a principal causa de atraso [PANO-2024] |
| Treinamento insuficiente, que leva à volta ao fluxo antigo | [PANO-BUDGET] |
| Migração subestimada (limpeza e validação) | [PANO-BUDGET] |
| Gestão da mudança fraca ou reduzida a treinamento | [PANO-BUDGET] [REG-GARTNER] [PROSCI-ERP] |
| Teste de desempenho fora do escopo | Exemplo do Success by Design [MS-SbD] |
| Revisão de prontidão feita tarde demais | [MS-GOLIVE] |

### 8.3 Fatores de sucesso

- Patrocínio executivo visível e supervisão do negócio em todas as fases [REG-GARTNER].
- Comitê executivo [PANO-BUDGET].
- Processos antes do software. Escopo definido por catálogo de processos [MS-PROC] [PANO-BUDGET].
- "Adote sempre que possível, adapte só onde justificado" [MS-FIT].
- Benefícios quantificados antes de implantar e acompanhados depois [PANO-2024].
- Gestão da mudança estruturada (ADKAR), além do treinamento [PROSCI-CORR] [PROSCI-ADKAR].
- Usuários-chave como multiplicadores e validadores [SENIOR].
- Revisões em pontos de controle: blueprint → implementação → prontidão para go-live [MS-SbD].
- Teste ligado a processo, com critérios de entrada e saída e aceite formal [MS-TEST].
- Migração planejada cedo, com cargas de teste [MS-DATAMIG].
- Suporte com SLA e transição gradual [MS-SUPPORT].

---

## 9. Competências, perfil e remuneração

### 9.1 Competências técnicas (hard skills)

| Competência | Fonte |
|---|---|
| Levantamento de requisitos e necessidades do usuário; modelagem de dados; prototipação; documentação (processos, diagramas, dicionário de dados, manuais); planejar e executar testes; implantar sistemas; suporte ao usuário | [CBO-212405] |
| Diagnóstico de processos, racionalização de métodos e rotinas, normas e procedimentos | [CBO-252105] |
| Modelagem de processos (BPMN), análise AS-IS, desenho TO-BE, técnicas de levantamento | [CBOK] |
| Configuração do produto; conhecer bem as funcionalidades de fábrica (pré-requisito do fit-gap) | [SAP-PRESS] [MS-FITGAP-TRAIN] |
| Entender integração entre áreas: "como uma mudança em um departamento" afeta os outros | [SAP-PRESS] |
| Migração de dados (ETL, mapeamento, validação) | [MS-DATAMIG] |
| Gestão de projeto: plano, escopo, riscos; híbrido ágil/preditivo. O SAP Activate é alinhado ao PMBOK e à entrega ágil. | [SAP-ACT]; PMBOK citado via SAP (a página da PMI não abriu) |
| Conhecimento de domínio: finanças, fiscal, área do cliente | Síntese; formação típica em Sistemas de Informação, Informática e Administração [VAGAS] |

### 9.2 Competências comportamentais (soft skills)

- **Relacionamento:** "consultores bem-sucedidos precisam de fortes habilidades interpessoais" [SAP-PRESS].
- **Facilitação:** conduzir workshops e entrevistas [SAP-PRESS] [CBOK].
- **Negociação:** negociar com clientes e fornecedores, apresentar alternativas e propostas, identificar riscos [CBO-212405].
- **Perfil pessoal:** raciocínio lógico e abstrato, organização, trabalho em equipe, resiliência e trabalho sob pressão [CBO-212405].
- **Comunicação:** comunicar na "linguagem do processo" e no vocabulário do negócio [MS-PROC].
- **Gestão da mudança:** influência sem autoridade, escuta da resistência [PROSCI-ADKAR] (síntese).

### 9.3 Remuneração no Brasil (Robert Half)

**Guia Salarial 2026** (via Canaltech, 28/12/2025) [RH-2026]:

| Cargo | P25 | P50 | P75 |
|---|---|---|---|
| **Consultor ERP** | R$ 14,7 mil | R$ 19,1 mil | R$ 24,5 mil |
| Analista de negócios | R$ 8,0 mil | R$ 9,8 mil | R$ 12,1 mil |
| Gerente de projetos | R$ 13,8 mil | R$ 18,1 mil | R$ 23,3 mil |

**Página atual da Robert Half** ("atualizado para 2027", Guia Salarial 2027) [RH-2027]:

- Consultor ERP nacional: **P25 15.300 / P50 19.850 / P75 25.600**.
- A página não mostra a moeda; presume-se R$.
- P25 corresponde a quem precisa de supervisão; P50 a quem executa sem supervisão direta; P75 a quem tem especializações e certificações.

**Contraponto:** o Vagas.com.br, com dados autodeclarados em currículos, mostra mediana nacional de **R$ 4.900** (de R$ 3.200 em início de carreira ou empresa pequena a R$ 8.000 em grande centro ou empresa grande) [VAGAS]. A diferença reflete o público: a Robert Half recruta para médias e grandes empresas, enquanto o Vagas cobre o mercado amplo, incluindo consultores de ERPs de PME.

A periodicidade **mensal** é a leitura provável, mas nenhuma das duas fontes a declara explicitamente.

---

## Fontes

| Código | Título | URL | O que sustentou |
|---|---|---|---|
| SAP-ACT | SAP Learning — *Describing the Methodology Structure* (curso Discovering SAP Activate) | https://learning.sap.com/courses/discovering-sap-activate-implementation-tools-and-methodology/describing-the-methodology-structure_d959f6fc-ebfc-4143-94b3-6b83a6339b8b | Fases Discover–Run, atividades e entregas, quality gate do Realize (teste integrado + UAT), hypercare, workstreams (Solution Adoption, Data Management etc.), alinhamento ao PMBOK |
| MS-SbD | Microsoft Learn — *Introduction to the Success by Design framework* | https://learn.microsoft.com/en-us/dynamics365/guidance/implementation-guide/success-by-design | 5 fases, revisões (Blueprint, Implementation, Go-live Readiness), medidas de sucesso (7 categorias, mais de 30 medidas; adoption rate, process cycle time) |
| MS-SbD-PREP | Microsoft Learn — *The Prepare Phase in Success by Design* | https://learn.microsoft.com/en-us/dynamics365/guidance/implementation-guide/success-by-design-prepare | UAT final, cutover com go/no-go, mock go-lives, runbook |
| MS-PROC | Microsoft Learn — *Base the implementation lifecycle on processes* | https://learn.microsoft.com/en-us/dynamics365/guidance/implementation-guide/process-focused-solution-implementation-lifecycle | Escopo por processos, AS-IS/TO-BE, catálogo de processos, design/build/test/treino/cutover/suporte guiados por processo, SME |
| MS-FIT | Microsoft Learn — *Optimize your implementation with a fit-to-standard and fit-gap analysis* | https://learn.microsoft.com/en-us/dynamics365/guidance/implementation-guide/process-focused-solution-fit-to-standard-fit-gap-analysis | Definições de fit-to-standard e fit-gap, "adopt wherever possible, adapt only where justified", critérios antes de customizar, armadilhas |
| MS-FITGAP-TRAIN | Microsoft Learn Training — *Categorize business requirements and perform gap fit analysis* | https://learn.microsoft.com/en-us/training/modules/fit-gap-analysis/4-analysis | Campos do fit-gap (categoria, esforço, prioridade, notas); não recriar o *fit* |
| MS-TEST | Microsoft Learn — *Test your Dynamics 365 solution before deployment* | https://learn.microsoft.com/en-us/dynamics365/guidance/implementation-guide/testing-strategy | Tipos de teste, plano, critérios de entrada e saída, aceite/sign-off, mock cutover |
| MS-GOLIVE | Microsoft Learn — *Prepare your production environment to go live* | https://learn.microsoft.com/en-us/dynamics365/guidance/implementation-guide/prepare-to-go-live | Checklist de prontidão, revisão de prontidão como quality gate, suporte em 3 níveis |
| MS-TRAIN | Microsoft Learn — *Develop your own training strategy* | https://learn.microsoft.com/en-us/dynamics365/guidance/implementation-guide/training-strategy | Objetivos de treinamento, SMART, exemplos, treinamento contínuo |
| MS-DATA | Microsoft Learn — *Manage your data in Dynamics 365 implementation projects* | https://learn.microsoft.com/en-us/dynamics365/guidance/implementation-guide/data-management | Governança, data steward, qualidade, dados mestres |
| MS-DATAMIG | Microsoft Learn — *Manage configuration and migration data* | https://learn.microsoft.com/en-us/dynamics365/guidance/implementation-guide/data-management-configuration-data-migration | Configuração × migração, mestres × transações abertas, estratégia de migração, ETL, papéis, testar no teste integrado e no UAT |
| MS-SUPPORT | Microsoft Learn — *Create a support strategy* | https://learn.microsoft.com/en-us/dynamics365/guidance/implementation-guide/transition-to-support | Escopo e time de suporte, SLAs, escalonamento, transição gradual |
| MS-OPER | Microsoft Learn — *The Operate Phase* | https://learn.microsoft.com/en-us/dynamics365/guidance/implementation-guide/success-by-design-operate | Estabilização, transição para o suporte |
| PANO-2024 | Panorama Consulting Group — *The 2024 ERP Report* (PDF hospedado por terceiro, qt9software) | https://qt9software.com/hubfs/2024-erp-report-panorama-consulting-group.pdf | Amostra, custo e duração medianos, causas de estouro, gestão da mudança em PMEs, quantificação de benefícios |
| PANO-BUDGET | Panorama — *Why ERP Projects Go Over Budget (and How to Prevent it)* | https://www.panorama-consulting.com/why-erp-projects-go-over-budget-and-how-to-prevent-it/ | 8 causas de estouro e prevenção |
| REG-GARTNER | The Register — *ERP carnage continues as orgs jump in unprepared* (13/11/2025; cita Dixie John, Gartner) | https://www.theregister.com/2025/11/13/erp_disaster_gartner/ | Mais de 70% não atingem os objetivos, 25% falham catastroficamente, causas e conselhos |
| PROSCI-CORR | Prosci — *The Correlation Between Change Management and Project Success* | https://www.prosci.com/blog/the-ultimate-case-maker-connecting-change-management-and-project-results | 88/73/39/13%, 7×, 5×, 1,5×, mais de 2.600 respondentes |
| PROSCI-ADKAR | Prosci — *ADKAR Model* | https://www.prosci.com/methodology/adkar | Definição dos 5 elementos e uso |
| PROSCI-ERP | Prosci (pt) — *Gestão de mudanças em ERP* | https://www.prosci.com/pt/gestao-de-mudancas-em-erp | 92% do orçamento em tecnologia, 36%, fatores humanos 6×, ceticismo |
| CBOK | ABPMP — *BPM CBOK v3.0* (2013, em português; PDF hospedado pela UFAM) | https://edoc.ufam.edu.br/bitstream/123456789/8498/1/ABPMP_CBOK_Guide_Portuguese%20%28V%203.0_2013%29.pdf | Capítulos, AS-IS (análise), TO-BE (desenho), BPMN e raias, técnicas de levantamento |
| MOSCOW | Agile Business Consortium — *MoSCoW Prioritisation* (DSDM) | https://www.agilebusiness.org/?p=1907 | Definições de MoSCoW, 60% Must e 20% Could, por esforço |
| SAP-PRESS | SAP PRESS Blog — *SAP Career Paths Explained* | https://blog.sap-press.com/sap-career-paths-explained | Funcional, técnico, desenvolvedor, técnico-funcional; habilidades interpessoais |
| SENIOR | Senior Sistemas — *Guia completo de implantação de ERP* | https://www.senior.com.br/blog/implantacao-de-erp | 6 etapas no mercado BR, key-users como multiplicadores e validadores, saneamento, suporte assistido |
| CBO-212405 | VRI Consulting — espelho da tabela CBO 2124-05 | https://www.vriconsulting.com.br/trabalhista/ocupacao.php?cbo=212405 | Sinônimos "Consultor de sistemas de TI" e "Consultor de TI"; atividades e competências |
| CBO-252105 | VRI Consulting — espelho da tabela CBO 2521-05 | https://www.vriconsulting.com.br/trabalhista/ocupacao.php?cbo=252105 | Sinônimos "Consultor administrativo" e "Consultor de organização"; atividades de O&M |
| SPED | gov.br/sped — *Sobre o Sped* | https://www.gov.br/sped/pt-br/assuntos/modernizacao-da-relacao-fisco-contribuinte | Decreto 6.022/2007; módulos ECD, EFD, NF-e e posteriores |
| NFSE | gov.br/nfse — Portal NFS-e | https://www.gov.br/nfse/pt-br | Existência do padrão nacional; notícia do Ato Conjunto RFB/CGIBS nº 7/2026 (IBS/CBS) |
| RH-2027 | Robert Half Brasil — *Salário de Consultor ERP* | https://www.roberthalf.com/br/pt/vagas-detalhes/consultor-erp | P25/P50/P75 de 2027 e definição dos percentis |
| RH-2026 | Canaltech — *Salário de R$ 19 mil: guia mostra as profissões de tecnologia em alta em 2026* | https://canaltech.com.br/mercado/salario-de-r-19-mil-guia-mostra-as-profissoes-de-tecnologia-em-alta-em-2026/ | Tabela do Guia Salarial 2026 (Consultor ERP, Analista de negócios, Gerente de projetos) |
| VAGAS | Vagas.com.br — Mapa de carreiras: Consultor ERP | https://www.vagas.com.br/mapa-de-carreiras/cargos/consultor-erp | Faixa autodeclarada, formações típicas |

---

## Não verificado

1. **Metodologia TOTVS (MIT):** a página do TDN (tdn.totvs.com) retornou 403. Só vi em snippets que existem documentos "MIT" numerados (MIT021 Plano de Projeto etc.). As fases da metodologia TOTVS **não** foram confirmadas. Também não abri o artigo sobre a redução de 46% no tempo de implantação com IA (só snippet de terceiro).
2. **Oracle Unified Method (OUM):** a página oficial da Oracle não foi aberta. Os nomes das fases (Inception, Elaboration, Construction, Transition, Production) vêm de resumos de busca sobre cópias de white papers no SlideShare e no Scribd. Trate como referência secundária. A página da Oracle Brasil sobre plano de implementação retornou 403.
3. **Gartner, fonte primária:** gartner.com retornou 403. Os números de mais de 70% e 25% foram confirmados só via The Register, que cita uma analista da Gartner, e via snippets da própria Gartner (nota de pesquisa de maio/2024, Denis Torii), que não abri.
4. **Panorama 2024, "33% acima do orçamento, 5,3% significativamente":** está só em matéria secundária (snippet de busca). No PDF, o gráfico é imagem e não pude ler o percentual. A página oficial do relatório agora mostra a edição 2026, sem números visíveis. O PDF de 2024 que li está hospedado por terceiro (qt9software), não pela Panorama.
5. **Prosci, edição e ano da pesquisa:** a página não informa edição nem ano. Snippets indicam a 12ª edição (2023), mas não foi verificado. Outros materiais citam 6× ou 8× em vez de 7×.
6. **Papéis de key user e business process owner no SAP:** as páginas do SAP Learning sobre papéis retornaram 404. A afirmação "especialistas lideram o UAT no Realize" vem só de resumo de busca.
7. **Guia de champions da Microsoft:** a URL redirecionou para outra página. As responsabilidades de champions vêm de resumo de busca (adoption.microsoft.com), não de página aberta.
8. **PMBOK:** a página da PMI retornou 403. O alinhamento ao PMBOK vem só via SAP Learning. Edição vigente e estrutura do PMBOK não verificadas.
9. **NFS-e Nacional:** datas de obrigatoriedade, conteúdo do Ato Conjunto RFB/CGIBS nº 7/2026 e relação com a LC 214/2025 **não** verificados. O portal do SPED (sped.rfb.gov.br) não respondeu. A página gov.br/sped não lista EFD-Reinf, eSocial nem NFS-e explicitamente.
10. **CBO:** as tabelas vêm de site espelho (VRI Consulting), não do site oficial do MTE (que abriu, mas sem a busca executada). Confirmar no MTE antes de uso formal.
11. **Salários:** a periodicidade mensal é presumida. A página da Robert Half não mostra a moeda. Os valores de 2027 substituíram os de 2026 na mesma URL.
12. **Duração típica de hypercare** e **curva de chamados como critério de saída do hypercare:** não encontrei fonte primária. Ficam como prática de mercado.
13. **Reconciliação de dados (procedimento detalhado):** as fontes falam em validar e verificar. O procedimento de reconciliar contagens e saldos na seção 4.2 é síntese minha.
14. **ABPMP CBOK:** usei a v3.0 (2013). Não verifiquei se existe versão mais recente em português (a internacional tem v4).
