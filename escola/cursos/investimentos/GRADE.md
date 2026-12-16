# Grade do curso — Investimentos do zero: renda com fundos imobiliários (v1)

> **Estado em 2026-12-16: as 159 aulas dos 18 módulos estão escritas** (roteiro, banco de perguntas e
> diário por aula; README por módulo), no formato da METODOLOGIA §3: básico → O que você abre mão →
> Da prática → Aprofundando → Com a IA (IA1 + IA2) → Fechamento. ≈ 2.514 perguntas; narração ≈ 27 h
> (≈ 284 mil palavras). Conferido por script: ordem, IA1/IA2 e ponteiros (0 inválido). Fatos sem fonte
> aberta seguem marcados [não verificado]; decisões do dono aplicadas por recomendação estão
> listadas no README de cada módulo. O caderno antigo foi absorvido e arquivado
> (`project-history/investimentos/arquivo/caderno-2026-12-15/`). Sem mídia nesta fase.
>
> **v1, 2026-12-15. Proposta para o dono aprovar.** Estrutura da grade. Desenhada a partir de `08-trilha-do-curso.md` §2
> (módulos M0–M17), `09-analise-fundamentalista.md` §4 (trilha AF1–AF8), das decisões do dono de
> 2026-12-15 e do caderno já escrito (M3, M6, M7, M8). Forma copiada do curso piloto
> (`../system-design/GRADE.md`): cada M é um **módulo**, dividido em **aulas de um conceito cada**.
>
> **O que mudou da v0 para a v1 (decisão do dono, 2026-12-15):** estratégia e composição de
> carteira saíram dos módulos onde estavam (M9, M10, M14, M15 e partes de M18) e foram reunidas no
> **último módulo, M17 · Estratégias e composição de carteiras**. Antes dele, as estratégias só
> aparecem como menção, exemplo ou ponteiro, nunca como cobrança. Os módulos foram renumerados:
> ver "Numeração antiga (v0) → nova (v1)".

## Abreviações usadas nesta grade

| Sigla | Arquivo |
|---|---|
| `00`…`11` | `../../../project-history/plans/escola-investimentos/NN-*.md` (pesquisa do curso) |
| `C-M3 §x`, `C-M6 §x`, `C-M7 §x`, `C-M8 §x` | seção do caderno atual, `../../../project-history/investimentos/arquivo/caderno-2026-12-15/M*.md` |
| CPA n · C-Pro I n | Programa Detalhado ANBIMA (v1.2, 2026), item citado em `08` §1 e §2 |
| CFA IF · CFA L1 | CFA Investment Foundations · CFA Level I (`08` §1) |
| CFG · CGE · CNPI · TOP | ementas de `09` §1 (F4, F5, F2, F1) |
| BCB · OCDE | Caderno de Educação Financeira do BCB · competências G20/OCDE (`08` §1) |
| AFn | unidade da trilha de Análise Fundamentalista (`09` §4) |
| **a escrever** | não há texto nosso; a fonte indicada é o ponto de partida da pesquisa |

## Público

Quem nunca investiu. Partimos de conhecimento zero: o aluno não sabe o que é CDI, bolsa ou
cota, e quer "ficar inteligente" com dinheiro, não receber dica. O primeiro aluno é o dono.
Quem já sabe segue a mesma trilha e pula pelo teste opcional (`../../METODOLOGIA.md` §2).

## Objetivo do curso

Ao final, o aluno consegue **montar e defender por escrito a própria carteira de renda**: sabe
quanto o dinheiro rende sem risco (a régua), lê os documentos oficiais de um fundo imobiliário,
calcula e julga as métricas, aplica um checklist de solidez, escreve uma tese com critérios de
saída e reconhece um golpe. A mesma base se estende a ações (análise fundamentalista), câmbio e
derivativos, comportamento, regulação e previdência. No último módulo, tudo isso vira
**carteira**: as diferentes composições, para que finalidade serve cada uma, e a política de
investimento que registra a escolha.

**Foco atual (dono, 2026-12-15):** FIIs para renda mensal isenta na pessoa física. Ações depois.
Análise técnica fica fora desta grade (ponteiro: CNPI-T, `09` §5).

## Princípios

Não se repetem aqui; valem como estão:

- **Método da escola:** `../../METODOLOGIA.md` §2 (aula com o conteúdo inteiro, sem teto de tempo;
  um conceito por aula; só se cobra o que foi ensinado; destrinchar antes de perguntar) e §3
  (formato da aula, com a seção "Aprofundando"). Procedimento das perguntas: skill
  `escola-conteudo-e-perguntas`. Agora **não há produção de mídia** (§6): só esqueleto e conteúdo.
- **Princípios de ensino para quem parte do zero:** `08` §5 (passos pequenos, espaçamento, ensinar
  perto da decisão, as três dimensões da OCDE, atacar crenças erradas de frente).
- **Linha regulatória:** `08` §6 e `01` §1. Ensina **método**, nunca "compre X". Ativo real só como
  **caso de estudo**; carteira-modelo sem nomes recomendados.
- **Dados pessoais do dono nunca entram** (`00`, "Dados pessoais do dono").
- **Casos reais e nomes:** casos públicos entram, com data e fonte, sem dados sensíveis nem
  pessoas privadas (figura pública pode); ferramentas e produtos podem ser citados pelo nome, como
  exemplo (`../../METODOLOGIA.md` §8). Aqui isso não muda a linha regulatória: citar um fundo,
  uma corretora ou um site de dados é caso de estudo, não recomendação.
- **Estratégia só no último módulo (dono, 2026-12-15):** de M0 a M16, uma estratégia ou composição
  de carteira pode aparecer como **menção, exemplo ou referência**, com ponteiro para a aula do
  M17 (`→ 17.N`), mas não é ensinada nem cobrada. Ferramenta de análise de **um** ativo (métrica,
  checklist, tese de 1 página) não é estratégia e fica no módulo do ativo.

**Regra de ordem desta grade:** nenhuma aula depende de aula posterior. A coluna "Pré-requisito"
só cita aulas de número menor; quando um módulo precisa de um assunto que a ordem natural poria
depois, a versão necessária é ensinada dentro do próprio módulo (ex.: o resultado contábil do FII
é ensinado em 7.4, não espera a contabilidade de empresas do M10). A checagem é feita por script
(ver "Checagem de pré-requisitos").

## A trilha de Análise Fundamentalista dentro dos módulos

O dono decidiu ter uma trilha de Análise Fundamentalista (`08` §2, "Decisão do dono"). Proposta
desta grade (**decisão em aberto, ver "Lacunas" D2**): as unidades AF1–AF8 de `09` §4 **viram aulas
dentro dos módulos**, sem módulos novos, para a numeração M0–M17 ficar estável. A trilha é a lista
das aulas marcadas **AF** na coluna "Cobre":

| Unidade (`09` §4) | Aulas que a recebem |
|---|---|
| AF1 · Economia e setor | 12.2 |
| AF2 · Demonstrações contábeis | 10.1–10.6 |
| AF3 · Indicadores e qualidade do lucro | 10.7–10.9 |
| AF4 · Setor e vantagem competitiva | 12.3 |
| AF5 · Governança e gestão (FRE) | 11.4–11.5 |
| AF6 · Valuation absoluto e relativo | 12.4–12.8 |
| AF7 · Fundamentos de FII (tijolo e papel) | 7.1–7.13, 8.4–8.6 |
| AF8 · Tese e relatório | 9.2–9.6, 12.9 |

## Estrutura: 18 módulos (0 a 17) em cinco partes

```
Parte 1 · A BASE                        M0–M5   dinheiro, juros, sistema, a régua, a bolsa, fundos   (≈ CPA)
Parte 2 · ANALISAR UM FII               M6–M9   o que é, métricas, solidez, tese de um ativo          (≈ C-Pro I 2.6)
Parte 3 · EMPRESAS (AF)                 M10–M12 contabilidade, ações, valuation
Parte 4 · OUTROS ATIVOS E O INVESTIDOR  M13–M16 câmbio e derivativos, vieses, regulação, previdência
Parte 5 · A CARTEIRA                    M17     estratégias e composição de carteiras
```

| Mód. | Tema | Aulas | Pré-requisito (módulos citados pelas aulas) | Certificação de referência (`08` §4) |
|---|---|---:|---|---|
| M0 | Dinheiro e você | 6 | — | CPA |
| M1 | Juros, inflação e tempo | 6 | M0 | CPA · CFA IF |
| M2 | Risco × retorno e o sistema financeiro | 8 | M0, M1 | CPA |
| M3 | Renda fixa e Tesouro: a régua | 10 | M1, M2 | CPA · C-Pro I |
| M4 | Como o mercado funciona | 8 | M2 | C-Pro I |
| M5 | Fundos: a estrutura | 7 | M1, M3, M4 | CPA · C-Pro I |
| M6 | FII I: o que é | 12 | M2–M5 | C-Pro I |
| M7 | FII II: métricas e documentos | 14 | M1–M3, M6 | C-Pro I · CGE (parcial) |
| M8 | O que é um ativo sólido | 9 | M4–M7 | C-Pro I |
| M9 | Tese de investimento: um ativo por escrito | 6 | M8 | C-Pro I · Res. CVM 20 |
| M10 | Contabilidade para investidor | 9 | M1 | CFG · CFA |
| M11 | Ações | 8 | M4–M6, M10 | C-Pro I |
| M12 | Valuation básico | 9 | M1–M3, M7, M9–M11 | C-Pro I · CFG · CNPI |
| M13 | Câmbio, investir fora e derivativos | 3 | M2, M4, M11 | C-Pro I · CGA |
| M14 | Comportamento e vieses | 6 | M4, M9 | CFA L1 |
| M15 | Regulação, ética e golpes | 6 | M4, M5, M9 | CPA · C-Pro I |
| M16 | Previdência (PGBL/VGBL) | 7 | M0, M3, M5 | C-Pro I (bloco previdência, ~25%) |
| M17 | **Estratégias e composição de carteiras** | 25 | M0–M3, M6–M9, M11–M13, M16 | C-Pro I 1.9, 2.6, 4, 4.4, 4.7–4.8 · CGA · CFA IF |
| | **Total** | **159** | | |

**Por que M10 vem depois de M9 se só depende de M1:** a prioridade do dono é analisar FII
(Parte 2). M10 pode ser escrito em paralelo com qualquer módulo depois do M1 (ver "Ondas").

**Por que M17 tem 25 aulas:** é o único lugar onde se ensina carteira (decisão do dono,
2026-12-15). Ele se divide em quatro blocos (para que serve a carteira · a matemática da
carteira · composições por finalidade · manter e registrar), e cada aula continua com um
conceito só.

## Numeração antiga (v0) → nova (v1)

**Módulos.** M0–M8 não mudam de número.

| v0 | v1 | O que aconteceu |
|---|---|---|
| M9 Carteira de renda com FII | — | desfeito: 9.4 → 7.13 (comportamento de papel e tijolo no ciclo de juros é análise de ativo); 9.7 → 6.10 (imposto); o resto → M17 |
| M10 Política de investimento e tese | M9 Tese de investimento | fica só a tese de **um** ativo; perfil (10.2), política (10.3) e tese da carteira (parte de 10.7) → M17 |
| M11 Contabilidade | M10 | só renumera |
| M12 Ações | M11 | só renumera |
| M13 Valuation | M12 | só renumera |
| M14 Estratégias | M13 Câmbio, investir fora e derivativos | ficam os instrumentos (câmbio, BDR/ETF, derivativos); objetivos, proteção, dolarização, opção como seguro e trade-offs → M17 |
| M15 Construção e rebalanceamento | — | inteiro → M17 |
| M16 Comportamento | M14 | só renumera |
| M17 Regulação | M15 | só renumera |
| M18 Previdência | M16 | 18.7 perde o pré-requisito da política; o lugar da previdência na carteira → 17.21 |
| — | M17 Estratégias e composição de carteiras | novo, o último |

**Aulas movidas ou divididas** (as que só trocaram o número do módulo seguem a regra acima:
11.N → 10.N, 12.N → 11.N, 13.N → 12.N, 16.N → 14.N, 17.N → 15.N, 18.N → 16.N; e, dentro de
M6 e M7, 6.10 → 6.11, 6.11 → 6.12, 7.13 → 7.14):

| v0 | v1 | | v0 | v1 |
|---|---|---|---|---|
| 9.1 Renda-alvo | 17.12 | | 14.1 Três objetivos | 17.1 |
| 9.2 A renda mês a mês | 17.13 | | 14.2 Proteger o patrimônio | 17.18 |
| 9.3 Diversificar de verdade | 17.8 | | 14.3 Câmbio e dolarização | 13.1 (câmbio) + 17.19 (dolarização) |
| 9.4 Papel × tijolo no ciclo | 7.13 | | 14.4 BDR e ETF internacional | 13.2 |
| 9.5 Reinvestir | 17.15 | | 14.5 Derivativos: o básico | 13.3 |
| 9.6 Benchmark | 17.10 | | 14.6 Opção como seguro | 17.20 |
| 9.7 Imposto na gestão da carteira | 6.10 | | 14.7 Trade-offs num caso novo | 17.23 |
| 9.8 A carteira-modelo didática | 17.16 | | 15.1 Retorno de uma carteira | 17.4 |
| 10.1 Tese, política, estratégia… | 9.1 | | 15.2 Correlação | 17.5 |
| 10.2 Perfil do investidor | 17.2 | | 15.3 Fronteira eficiente | 17.7 |
| 10.3 A política de investimento | 17.25 | | 15.4 Risco sistemático × específico | 17.6 |
| 10.4 Elementos de uma tese | 9.2 | | 15.5 Rebalancear | 17.22 |
| 10.5 Do checklist à tese | 9.3 | | 15.6 Sharpe e benchmark | 17.11 |
| 10.6 Pré-mortem e critérios de saída | 9.4 | | — (novas) | 17.3, 17.9, 17.14, 17.17, 17.21, 17.24 |
| 10.7 Quando revisar e a tese da carteira | 9.5 (revisar a tese) + 17.24 (tese da carteira) | | | |
| 10.8 Fato × opinião | 9.6 | | | |

**Pasta de cada módulo:** `modulo-N/aula-N.M-<slug>/` com `roteiro.md` e `banco-de-perguntas.md`,
como no piloto. A ficha do módulo (`modulo-N/README.md`) nasce com o primeiro roteiro; até lá, a
seção do módulo abaixo é a especificação (`../../METODOLOGIA.md` §5).

**Ponteiros entre aulas:** no formato novo, as perguntas apontam para a aula e a seção
(`→ 6.11 §2`), não mais para o módulo do caderno (`→ M6 §6`).

---

# PARTE 1 · A BASE

### Módulo 0 — Dinheiro e você
Objetivo: o aluno organiza o próprio dinheiro antes de investir: orçamento, reserva, dívidas e metas.
Exercício do módulo (`08` §2): orçamento real de 1 mês + meta de reserva (dados do aluno, nunca no repositório).

| Aula | Título | Ao final, o aluno consegue… | Pré-req. | Cobre | Conteúdo vem de |
|---|---|---|---|---|---|
| 0.1 | Como este curso funciona: método, não dica | explicar o que o curso ensina (critério, conta, documento oficial) e por que ele nunca diz "compre X"; usar o teste opcional e os ponteiros | — | OCDE (confiança) | `08` §5–§6 · `01` §1 · a escrever |
| 0.2 | Necessidade × desejo | separar gastos de necessidade e de desejo nas próprias contas | 0.1 | BCB M1 · CPA 3 | a escrever (BCB) |
| 0.3 | Orçamento: para onde o dinheiro vai | montar um orçamento de um mês (renda, gastos fixos, variáveis, sobra) | 0.2 | BCB M2 · CPA 3 | a escrever (BCB) |
| 0.4 | Reserva de emergência | calcular o tamanho da reserva em meses de custo e dizer o que ela precisa ter (liquidez, baixo risco) | 0.3 | BCB M3 · CPA 3 | a escrever (BCB) |
| 0.5 | Dívidas: qual pagar primeiro | ordenar dívidas pelo custo mensal e decidir entre quitar e investir | 0.3 | BCB M2–M3 · CPA 3 | a escrever (BCB) |
| 0.6 | Objetivos e prazos | classificar metas em curto, médio e longo prazo e dizer por que o prazo decide o tipo de investimento | 0.4, 0.5 | CPA 3 · OCDE | a escrever (BCB; CPA 3) |

### Módulo 1 — Juros, inflação e tempo
Objetivo: o aluno faz as contas do dinheiro no tempo. Exercício: rotativo do cartão × reserva aplicada em 12 e 120 meses.

| Aula | Título | Ao final, o aluno consegue… | Pré-req. | Cobre | Conteúdo vem de |
|---|---|---|---|---|---|
| 1.1 | Juros simples × compostos | calcular juro sobre juro e explicar por que 1% ao mês em 12 meses dá 12,68% | 0.5 | CFA IF · C-Pro I 1.7 · BCB | C-M3 §0 (juros compostos) |
| 1.2 | Taxas equivalentes e ponto percentual | converter taxa mensal em anual e vice-versa; diferenciar "subiu 2 pontos" de "subiu 2%" | 1.1 | CFA IF · C-Pro I 1.7 | C-M3 §0 (ponto percentual) · a escrever |
| 1.3 | Inflação e o IPCA | explicar o que é inflação, quem mede o IPCA e o que ela faz com o poder de compra | 1.1 | CPA 1 · BCB | C-M3 §0 (IPCA) |
| 1.4 | Taxa real | calcular a taxa real pela fórmula de Fisher e mostrar por que "rendeu 10%" pode ser pouco | 1.2, 1.3 | CFA IF · C-Pro I 1.7 | C-M3 §1 · `05` §1 |
| 1.5 | Valor presente, valor futuro e custo de oportunidade | trazer um valor futuro a valor presente com uma taxa de desconto e explicar a taxa como "o que eu ganharia na alternativa" | 1.4 | CFA IF · Damodaran | `05` §1, §6 item 1 · C-M3 §1.1 |
| 1.6 | Juros contra você: cartão rotativo e crédito | calcular o custo do rotativo e do parcelamento e comparar com uma reserva aplicada | 1.5, 0.5 | BCB M2 · CPA 3 | a escrever (BCB) |

### Módulo 2 — Risco × retorno e o sistema financeiro
Objetivo: o aluno sabe quem é quem no sistema, de onde vêm os juros do país e o que é risco. Exercício: ler uma ata do Copom.

| Aula | Título | Ao final, o aluno consegue… | Pré-req. | Cobre | Conteúdo vem de |
|---|---|---|---|---|---|
| 2.1 | Quem é quem no sistema financeiro | dizer o papel do CMN, BCB, CVM, B3, ANBIMA, bancos e corretoras | 1.3 | CPA 1 | a escrever (CPA 1) |
| 2.2 | Selic e Copom | explicar como o Copom define a Selic e ler uma ata para dizer o que ela sinaliza | 2.1, 1.3 | CPA 1 | C-M3 §0 (Selic) · `02` §0 |
| 2.3 | CDI: a referência da renda fixa | explicar o que é o CDI, por que anda colado na Selic e ler "100% do CDI" | 2.2 | CPA 1 | C-M3 §0 (CDI) |
| 2.4 | Juros sobem, preço cai | explicar por que o preço de um ativo que paga renda fixa cai quando os juros sobem | 2.2, 1.5 | CPA 1 · C-Pro I 1.7 | a escrever (base de 3.6 e 7.6) |
| 2.5 | Liquidez, risco e rentabilidade | posicionar um investimento no triângulo e explicar por que não existe o que tem os três | 0.4, 2.3 | BCB · CPA 2–3 | a escrever (BCB) |
| 2.6 | Os tipos de risco | diferenciar risco de mercado, crédito, liquidez, inflação e concentração com um exemplo de cada | 2.4, 2.5 | CPA 1–2 · C-Pro I 4 | a escrever |
| 2.7 | Volatilidade: medir o sobe e desce | calcular e interpretar o desvio padrão de uma série curta de retornos | 2.6 | C-Pro I 4 · CFA IF | a escrever (base de 12.6 e 17.5) |
| 2.8 | FGC e risco soberano: quem garante | dizer o que o FGC cobre, os limites, e por que o Tesouro é o risco mais baixo do país | 2.1, 2.6 | CPA 1–2 | C-M3 §7.2 |

### Módulo 3 — Renda fixa e Tesouro: a régua (reescrita do caderno)
Objetivo: o aluno sabe quanto o dinheiro rende sem risco de bolsa e usa esse número como régua. Exercício (`08` §2): achar a taxa real da NTN-B do dia e usá-la como custo de oportunidade; prever o preço do título em 3 cenários.

| Aula | Título | Ao final, o aluno consegue… | Pré-req. | Cobre | Conteúdo vem de |
|---|---|---|---|---|---|
| 3.1 | Renda fixa: emprestar dinheiro | identificar emissor, prazo e indexador (pré, pós, híbrido) de um título | 2.3, 2.6 | CPA 2 · C-Pro I 1.7 | a escrever · C-M3 "Objetivo" |
| 3.2 | Rendimento líquido: IR, IOF e custódia | calcular o rendimento líquido com a tabela regressiva, IOF e taxa de custódia | 3.1, 1.2 | CPA 2 · C-Pro I 1.7 | C-M3 §2, §2.1 |
| 3.3 | Os três títulos do Tesouro Direto | diferenciar Tesouro Selic, Prefixado e IPCA+ (LFT, LTN, NTN-B) e ler o PU | 3.2, 1.4 | CPA 2 · C-Pro I 1.7 | C-M3 §3, §3.1 |
| 3.4 | Juros semestrais × principal | decidir entre receber juros no caminho ou só no fim, e reconhecer Renda+ e Educa+ | 3.3 | CPA 2 | C-M3 §3.2, §3.5 |
| 3.5 | Prefixado ou IPCA+: inflação implícita e curva de juros | calcular a inflação implícita entre dois títulos e ler a curva (prazo diferente, taxa diferente) | 3.3, 1.4 | C-Pro I 1.7 | C-M3 §3.3, §3.4 |
| 3.6 | Marcação a mercado: o Tesouro também cai | explicar por que um título "sem risco" pode dar prejuízo se vendido antes e quando isso importa | 2.4, 3.3 | CPA 2 · C-Pro I 1.7 | C-M3 §5, §5.3 |
| 3.7 | Duration e o preço em 3 cenários | usar a duration como conta de bolso, prever o preço em 3 cenários e medir o custo de desfazer (taxa de compra × resgate) | 3.6 | C-Pro I 1.7 | C-M3 §5.1, §5.2, §5.4 |
| 3.8 | Onde achar a taxa do dia | abrir a planilha oficial do Tesouro, ler coluna por coluna e achar a taxa real da NTN-B | 3.3 | C-Pro I 1.7 | C-M3 §6, §6.1, §6.2 · `03` §4 |
| 3.9 | CDB, LCI e LCA: a renda fixa privada | comparar LCI/LCA isentas com CDB, julgar taxa alta como preço de risco de crédito e checar liquidez | 3.2, 2.8 | CPA 2 · C-Pro I 1.7 | C-M3 §7, §7.1, §7.3, §7.4 |
| 3.10 | A régua: CDI líquido e Tesouro IPCA+ | escolher a régua certa para cada uso e prazo e evitar o erro de comparar régua bruta com renda isenta | 3.2, 3.8, 3.9, 1.5 | CPA 2 · C-Pro I 1.7 | C-M3 §4, §4.1, §4.2, §1.1, §8, "Decisões" |

### Módulo 4 — Como o mercado funciona
Objetivo: o aluno sabe o caminho de uma ordem até a bolsa e de volta para o extrato, e reconhece um golpe. Exercício: simular uma ordem limitada e conferir na área do investidor da B3.

| Aula | Título | Ao final, o aluno consegue… | Pré-req. | Cobre | Conteúdo vem de |
|---|---|---|---|---|---|
| 4.1 | A bolsa: mercado primário × secundário | explicar o que a B3 faz e diferenciar comprar de quem emite de comprar de outro investidor | 2.1 | C-Pro I 1.12 · CFA IF | a escrever |
| 4.2 | Corretora, custódia e liquidação | explicar quem guarda o ativo em seu nome e quando o dinheiro e o ativo trocam de mão | 4.1 | C-Pro I 1.12 | C-M6 §7 (conta e custódia) · a escrever |
| 4.3 | Home broker, livro de ofertas e spread | ler o livro de ofertas e calcular o spread de compra e venda | 4.2 | C-Pro I 1.12 | C-M6 §7 (home broker, livro, spread) |
| 4.4 | Ordem a mercado × limitada | escolher o tipo de ordem e dizer o risco de cada um | 4.3 | C-Pro I 1.12 | C-M6 §7 (dois tipos de ordem) |
| 4.5 | Liquidez na bolsa: o preço da tela não é o preço de saída | medir a liquidez de um ativo (volume, spread) e refutar "na bolsa vendo na hora pelo preço da tela" | 4.3, 2.5 | C-Pro I 1.12 | C-M6 §7 (liquidez, crença errada) · C-M8 §6 |
| 4.6 | Custos e preço médio | somar corretagem e taxas da B3 e calcular o preço médio de compra | 4.4 | C-Pro I 1.12 | C-M6 §7 (custos) · `06` §1 |
| 4.7 | A área do investidor da B3 e o extrato | conferir posições e movimentações na fonte oficial | 4.2 | OCDE D | `03` §3 · a escrever |
| 4.8 | Golpes: os sinais | reconhecer promessa de retorno garantido, pirâmide e falso assessor, e saber onde checar registro | 4.2, 2.6 | OCDE D · CPA 1.4 | a escrever (alertas CVM); aprofundado em 15.4 |

### Módulo 5 — Fundos: a estrutura
Objetivo: o aluno sabe o que é um fundo, quem faz o quê e onde estão os documentos. Exercício: achar o regulamento e o informe de um fundo real.

| Aula | Título | Ao final, o aluno consegue… | Pré-req. | Cobre | Conteúdo vem de |
|---|---|---|---|---|---|
| 5.1 | O que é um fundo: cota e patrimônio | explicar o fundo como condomínio, calcular o valor da cota (PL ÷ cotas) | 3.1 | CPA 2 · C-Pro I 1.1 | C-M6 §0 |
| 5.2 | Quem faz o quê | dizer o papel de administrador, gestor, custodiante, auditor e cotista | 5.1 | CPA 2 · C-Pro I 1.1 | C-M6 §0 |
| 5.3 | As taxas do fundo | calcular o custo da taxa de administração e da de performance sobre o seu dinheiro | 5.2, 1.1 | CPA 2 · C-Pro I 1.2 | C-M6 §0.1 |
| 5.4 | Fundo aberto × fechado | explicar resgate × venda em bolsa e por que o fundo fechado só se sai vendendo a cota | 5.1, 4.5 | CPA 2 · C-Pro I 1.1 | a escrever (Res. CVM 175) |
| 5.5 | Regulamento, lâmina, informes e assembleia | dizer o que cada documento traz e o que a assembleia decide | 5.2 | C-Pro I 1.1–1.2 | `03` §1–§2 · a escrever (Res. CVM 175) |
| 5.6 | Tipos de fundo, ETF e o come-cotas | classificar fundos por classe (renda fixa, ações, multimercado, cambial), reconhecer um ETF e explicar o come-cotas | 5.4, 3.2 | CPA 2 · C-Pro I 1.1–1.2 | a escrever |
| 5.7 | Onde achar um fundo: CVM e Fundos.NET | localizar um fundo pelo CNPJ e baixar regulamento e informe | 5.5 | OCDE D | `03` §1, §2 · C-M6 §6 (parte geral) |

---

# PARTE 2 · ANALISAR UM FII

### Módulo 6 — FII I: o que é (reescrita do caderno)
Objetivo: o aluno sabe o que compra quando compra um FII, de onde vem a renda, como ela chega, quanto de imposto paga e por que FII não é renda fixa. Exercício (`08` §2): classificar 10 FIIs reais; refutar por escrito "FII é renda fixa".

| Aula | Título | Ao final, o aluno consegue… | Pré-req. | Cobre | Conteúdo vem de |
|---|---|---|---|---|---|
| 6.1 | O que é um FII | explicar o FII como fundo fechado de imóveis negociado em bolsa | 5.4, 4.1 | C-Pro I 2.6 | C-M6 §1, "Pergunta de abertura" · `02` §2 |
| 6.2 | FII de tijolo × comprar um imóvel direto | comparar FII e imóvel direto em custo, liquidez, diversificação, imposto e controle | 6.1 | C-Pro I 2.6 | C-M6 §1.1 |
| 6.3 | De onde vem a renda: tijolo, papel, FoF e híbridos | classificar um FII pela origem da renda (aluguel, juros de CRI, cotas de outros fundos) | 6.1, 3.1 | C-Pro I 2.6 | C-M6 §2 · `02` §4–§5 |
| 6.4 | Os segmentos de tijolo | dizer o que move a renda de lajes, logística, shopping, renda urbana e agro | 6.3 | C-Pro I 2.6 | C-M6 §2.1 · `02` §4 |
| 6.5 | Contrato típico × atípico | explicar a diferença (Lei 8.245) e o que ela protege ou expõe | 6.4 | C-Pro I 2.6 | C-M6 §2.2 |
| 6.6 | Como o dinheiro chega: data-com, ex-data e aviso | ler um aviso de rendimento e dizer quem recebe e quando | 6.3, 4.2 | C-Pro I 2.6 | C-M6 §3 · `02` §8 |
| 6.7 | Rendimento × amortização | separar renda de devolução de capital no aviso "Rendimentos e Amortizações" | 6.6 | C-Pro I 2.6 | C-M6 §3.1 |
| 6.8 | Emissão de cotas e direito de preferência | explicar uma emissão, a diluição e o direito de preferência | 6.6, 5.5 | C-Pro I 2.6 | C-M6 §3.2 |
| 6.9 | O imposto do FII para a pessoa física | dizer as condições da isenção do rendimento e calcular o imposto sobre o ganho na venda (preço médio, DARF) | 6.7, 4.6, 3.2 | C-Pro I 2.6 | C-M6 §4 · `06` §1 · `02` §7 |
| 6.10 | Prejuízo, compensação e declaração anual | compensar prejuízo de venda dentro da lei, saber que vender e recomprar não muda a isenção e declarar FII no IR anual | 6.9 | C-Pro I 2.6 | `06` §1–§6 (era a v0 9.7, "Imposto na gestão da carteira": a regra é do imposto do FII, não da estratégia) |
| 6.11 | Por que FII é renda variável (e o IFIX) | refutar "FII é renda fixa" com cota oscilando, renda que muda e o IFIX como termômetro | 6.6, 3.6, 2.4 | C-Pro I 2.6 | C-M6 §5, §5.1 |
| 6.12 | Onde achar os dados e como classificar um fundo | achar um FII no Fundos.NET e classificá-lo (tipo, segmento, gestão, mandato) pelos documentos | 6.4, 5.7 | C-Pro I 2.6 | C-M6 §6 · `03` §2 |

### Módulo 7 — FII II: métricas e documentos (reescrita do caderno)
Objetivo: o aluno olha os números de um FII e diz de onde vem a renda, se ela vai continuar e se o preço paga o risco. Exercício (`08` §2): DY recorrente × DY de tela de 1 FII.

| Aula | Título | Ao final, o aluno consegue… | Pré-req. | Cobre | Conteúdo vem de |
|---|---|---|---|---|---|
| 7.1 | Os documentos do FII: relatório gerencial, informes e aviso | achar cada número desta aula no relatório gerencial, no informe mensal, no trimestral e no aviso de rendimentos | 6.12 | C-Pro I 2.6.9–2.6.22 · AF7 | C-M7 §8, §0 · `03` §2 · Res. CVM 175 Supl. J (`09` F6) |
| 7.2 | Dividend yield: a conta e por que engana | calcular o DY (soma simples e composta) e explicar por que um DY alto pode ser aviso | 7.1, 1.2 | C-Pro I 2.6 · AF7 | C-M7 §1, §4.1 |
| 7.3 | Renda recorrente × não recorrente | separar aluguel e juros de venda de ativo e permuta, e calcular o DY recorrente ao lado do DY de tela | 7.2, 6.7 | C-Pro I 2.6 · AF7 | C-M7 §1.1 |
| 7.4 | Resultado × distribuição: a regra dos 95% | explicar resultado de caixa × competência do FII, a regra semestral e ler o resultado no relatório | 7.3 | C-Pro I 2.6 · AF7 | C-M7 §2, §2.1 · `11` §1–§2 |
| 7.5 | A régua tempo × reserva × distribuição | calcular payout de 12 meses e meses de fôlego da reserva, e julgar se o buraco é cíclico ou estrutural | 7.4 | C-Pro I 2.6 · AF7 | C-M7 §2.2 · `11` §3–§5 |
| 7.6 | P/VP: preço × patrimônio | calcular o P/VP e criticar "abaixo de 1 é barato" | 7.1, 2.4 | C-Pro I 2.6 · AF7 | C-M7 §3 |
| 7.7 | O prêmio sobre o CDI líquido | calcular o prêmio sempre na mesma conta e estimar anos para recuperar uma queda | 7.2, 3.10 | C-Pro I 2.6 · AF7 | C-M7 §4, §4.1 · `10` |
| 7.8 | Preço justo de um FII de papel | calcular o preço justo pelo yield exigido e criticar o preço-teto de Bazin | 7.7, 1.5 | C-Pro I 2.6 · AF7 | C-M7 §4.2 · `05` §4c |
| 7.9 | Métricas de papel: a carteira de CRIs | explicar indexador, spread, LTV, concentração, taxa de aquisição × marcação e duration de uma carteira de CRIs | 7.6, 3.7, 6.3 | C-Pro I 2.6 · AF7 | C-M7 §6, §6.1, §6.2 · `02` §5 · `05` §4b |
| 7.10 | Vacância física × financeira e inadimplência | calcular as duas vacâncias e a inadimplência e dizer qual dói no provento | 7.1, 6.4 | C-Pro I 2.6 · AF7 | C-M7 §5, §5.1, §5.2 |
| 7.11 | NOI, cap rate e preço por m² | calcular o cap rate implícito e o preço por m², e comparar com o Tesouro IPCA+ e com o laudo | 7.10, 7.6, 3.10 | C-Pro I 2.6 · CGE 1.3 · AF7 | C-M7 §5.3 · `05` §4a, §4d |
| 7.12 | Alavancagem do FII | explicar a dívida de um FII (obrigações por aquisição, CRI emitido) e achá-la nos documentos | 7.1, 7.4 | C-Pro I 2.6 · AF7 | C-M7 §5.4 |
| 7.13 | Papel × tijolo no ciclo de juros | explicar o que acontece com a renda e a cota de um FII de papel e de um de tijolo quando a Selic sobe ou cai (comportamento do ativo; misturar os dois numa carteira é 17.14) | 7.9, 7.11, 2.2 | C-Pro I 2.6 | `02` §9 (era a v0 9.4) |
| 7.14 | Caso: por que a cota caiu | interpretar uma queda de cota com as três conferências | 7.5, 7.6, 7.9 | C-Pro I 2.6 | C-M7 §7 |

### Módulo 8 — O que é um ativo sólido (reescrita do caderno)
Objetivo: o aluno diferencia solidez de yield alto e aplica um checklist de seis perguntas. Exercício (`08` §2): comparar um FII "DY 14%" com um "DY 9%" pelo checklist.

| Aula | Título | Ao final, o aluno consegue… | Pré-req. | Cobre | Conteúdo vem de |
|---|---|---|---|---|---|
| 8.1 | Solidez × yield alto | explicar por que yield alto e solidez muitas vezes andam em sentidos opostos e ler o sinal de alerta (prêmio enorme + P/VP muito baixo) | 7.6, 7.7 | C-Pro I 2.6 | C-M8 "Pergunta de abertura", "A ideia central", "As seis perguntas" (visão geral), "O sinal de alerta" · `08` §3 |
| 8.2 | Pergunta 1: a renda é recorrente e sustentável? | aplicar a pergunta 1 com resultado × distribuição e meses de fôlego | 8.1, 7.5 | C-Pro I 2.6 | C-M8 §1 |
| 8.3 | Pergunta 2: o risco está espalhado? | medir a concentração por inquilino, devedor e grupo econômico | 8.1, 6.5 | C-Pro I 2.6 | C-M8 §2 · C-M6 §2.3 |
| 8.4 | Pergunta 3, tijolo: a qualidade dos imóveis | julgar localização, vacância em tendência, WALT, típico × atípico e laudo | 8.3, 7.10, 7.11 | C-Pro I 2.6 · CGE 1.3 · AF7 | C-M8 §3.1 · `02` §4 |
| 8.5 | Pergunta 3, papel: a qualidade do crédito | diferenciar high grade, middle e high yield e julgar LTV, garantias (Lei 9.514), subordinação e permutas | 8.3, 7.9 | C-Pro I 2.6 · AF7 | C-M8 §3.2 · `02` §5 |
| 8.6 | Pergunta 4: a estrutura financeira aguenta? | achar dívida, indexador e obrigações nas demonstrações financeiras do FII | 7.12 | C-Pro I 2.6 · AF7 | C-M8 §4 ("Como olhar") |
| 8.7 | Pergunta 5: quem decide | avaliar gestor e administrador: histórico em crises, taxas, conflitos votados, processos na CVM | 8.1, 5.3, 5.5 | C-Pro I 2.6 | C-M8 §5 ("Como olhar") · `02` §10 |
| 8.8 | Pergunta 6: dá para entrar e sair? | medir tamanho, número de cotistas e volume médio diário contra o tamanho da sua posição | 4.5, 7.1 | C-Pro I 2.6 | C-M8 §6 |
| 8.9 | O checklist inteiro num fundo real | aplicar as seis perguntas num caso de estudo, dizer quando o checklist "não fecha" e conhecer os formatos de decisão | 8.2–8.8 | C-Pro I 2.6 | C-M8 §7, "Onde cada item da ANBIMA cai", §9, "Decisões" |

### Módulo 9 — Tese de investimento: um ativo por escrito
Objetivo: o aluno escreve a tese de 1 página de **um** ativo, com pré-mortem e critérios de saída, e sabe o que um relatório de análise precisa ter. Exercício: tese de 1 página de um FII estudado no M8. A política de investimento e a tese da **carteira** não estão aqui: são estratégia e ficam para 17.24–17.25 (decisão do dono, 2026-12-15); este módulo só as menciona.

| Aula | Título | Ao final, o aluno consegue… | Pré-req. | Cobre | Conteúdo vem de |
|---|---|---|---|---|---|
| 9.1 | O que é uma tese (e o que não é) | diferenciar tese de recomendação, e saber que política e estratégia existem e onde serão ensinadas (→ 17.1, 17.25) | 8.9 | C-Pro I 4.7 | `07` §1–§2 |
| 9.2 | Os elementos de uma tese séria: narrativa e números | montar uma tese que liga história e números | 9.1, 8.9 | C-Pro I 4.7 · AF8 | `07` §3–§4 |
| 9.3 | Do checklist à tese de 1 página | preencher o modelo de 1 página a partir das seis perguntas e escrever a frase "é sólido porque…, o risco é…, sai se…" | 9.2 | AF8 | C-M8 §8 · `07` §9 |
| 9.4 | Pré-mortem, critérios de saída e diário | escrever o pré-mortem e os critérios de saída antes de comprar e manter um diário de decisões | 9.3 | AF8 · CFA L1 | `07` §5 |
| 9.5 | Quando revisar a tese | dizer o que dispara a revisão da tese de um ativo (fato novo, critério de saída tocado, prazo) e o que fazer em cada caso | 9.4 | AF8 | `07` §6 (o §7, tese da carteira, vai para 17.24) |
| 9.6 | Fato × opinião: o que um relatório de análise precisa ter | separar fato de opinião e listar o que a Res. CVM 20 exige de um relatório | 9.3 | AF8 · Res. CVM 20 | `07` §8 · `09` F7 |

---

# PARTE 3 · EMPRESAS (ANÁLISE FUNDAMENTALISTA)

### Módulo 10 — Contabilidade para investidor
Objetivo: o aluno lê as demonstrações de uma empresa e calcula os indicadores. Exercício: extrair números da DFP/ITR da CVM.

| Aula | Título | Ao final, o aluno consegue… | Pré-req. | Cobre | Conteúdo vem de |
|---|---|---|---|---|---|
| 10.1 | Competência × caixa | explicar por que lucro e dinheiro no caixa são coisas diferentes | 1.5 (7.4 como analogia, se já visto) | CFA IF 4 · AF2 | `09` AF2 · a escrever |
| 10.2 | Balanço patrimonial | ler ativo, passivo e patrimônio líquido e achar caixa e dívida | 10.1 | CFG 3.1 · AF2 | `09` AF2 · a escrever |
| 10.3 | DRE: da receita ao lucro | ler a DRE linha por linha, incluindo EBITDA | 10.2 | CFG 3.1 · AF2 | `09` AF2 · a escrever |
| 10.4 | DFC: o dinheiro que entrou e saiu | separar caixa operacional, de investimento e de financiamento | 10.3 | CFG 3.1 · AF2 | `09` AF2 · a escrever |
| 10.5 | DVA, DMPL, notas e o parecer do auditor | dizer o que cada um traz e ler um parecer com ressalva | 10.4 | CNPI CG1 · AF2 | `09` AF2, §3 (DVA, parecer) · a escrever |
| 10.6 | Onde achar: DFP, ITR e os dados abertos da CVM | baixar a DFP/ITR e achar cada demonstração; consolidado × individual | 10.5 | AF2 | `03` §1 · `09` F16 |
| 10.7 | Rentabilidade e margens: ROE, ROIC e DuPont | calcular e interpretar margens, ROE, ROIC e a decomposição DuPont | 10.6 | CFG 3.2 · AF3 | `09` AF3 · a escrever |
| 10.8 | Endividamento, liquidez e capital de giro | calcular dívida líquida/EBITDA, liquidez, NCG e ciclo de caixa | 10.7 | CFG 3.2 · AF3 | `09` AF3 · a escrever |
| 10.9 | Qualidade do lucro e sinais de manipulação | separar recorrente de não recorrente, achar "lucro sem caixa" e reconhecer sinais de alerta | 10.8 | CFG 3.3 · CNPI CG1 · AF3 | `09` AF3, §3 · a escrever |

### Módulo 11 — Ações
Objetivo: o aluno sabe o que compra numa ação, como a empresa paga e como é governada. Montar uma carteira de renda com dividendos é estratégia: só menção aqui, ensino em 17.17.

| Aula | Título | Ao final, o aluno consegue… | Pré-req. | Cobre | Conteúdo vem de |
|---|---|---|---|---|---|
| 11.1 | O que é uma ação | explicar a ação como fração de uma empresa e o caminho do IPO ao secundário | 4.1, 10.2 | C-Pro I 1.8 · CFA IF | a escrever |
| 11.2 | ON, PN e units | diferenciar as classes e os direitos de cada uma | 11.1 | C-Pro I 1.8 | a escrever |
| 11.3 | Dividendos × JCP | diferenciar as duas formas de pagar o acionista e o imposto de cada uma | 11.2, 10.3 | C-Pro I 1.8 | a escrever (regra de 2026 a confirmar, Lacuna L7) |
| 11.4 | Governança: Novo Mercado, tag along e acordo de acionistas | ler o segmento de listagem e o que ele protege | 11.2 | C-Pro I 1.8.12 · AF5 | `09` AF5 · a escrever |
| 11.5 | O Formulário de Referência (FRE) | achar no FRE controle, remuneração e partes relacionadas e montar um checklist de alertas | 11.4, 10.6 | AF5 · TOP 5 | `09` AF5 · a escrever |
| 11.6 | Eventos corporativos | ajustar preço médio em bonificação, desdobramento, grupamento e subscrição | 11.1, 4.6 | C-Pro I 1.8 | a escrever |
| 11.7 | Índices e ETFs de ações | explicar o Ibovespa e outros índices e o ETF como cesta | 11.1, 5.6 | C-Pro I 1.8 | a escrever |
| 11.8 | O imposto de ações para a pessoa física | calcular o imposto de operações comuns e day trade, com a isenção e o prejuízo | 11.6, 6.10 | C-Pro I 1.8 | a escrever (com `06`; confirmar com contador) |

### Módulo 12 — Valuation básico
Objetivo: o aluno estima o valor de uma empresa por múltiplos e por fluxo de caixa, com premissas justificadas. Exercício (`08` §2): DCF de 3 cenários de uma empresa real.

| Aula | Título | Ao final, o aluno consegue… | Pré-req. | Cobre | Conteúdo vem de |
|---|---|---|---|---|---|
| 12.1 | Valor × preço | explicar valor intrínseco e as abordagens absoluta, relativa e patrimonial | 1.5, 11.1 | TOP 4 · C-Pro I 1.8.13 | `05` §1, §5 |
| 12.2 | Economia e setor (top-down) | ligar Selic, IPCA e câmbio a receita e margem e mapear um setor (cinco forças, PESTLE) | 12.1, 2.2, 10.3 | TOP 4.2 · CFG 2 · AF1 | `09` AF1 |
| 12.3 | Vantagem competitiva | julgar se o ROIC acima do custo de capital se sustenta e de onde vem o fosso | 12.2, 10.7 | TOP 4.2.4 · CNPI · AF4 | `09` AF4 · `08` §3 (empresa) |
| 12.4 | Múltiplos: P/L, P/VP, EV/EBITDA e suas ressalvas | calcular múltiplos e comparar com pares sem cair nas armadilhas | 12.1, 10.8 | C-Pro I 1.8.13 · AF6 | `05` §3 · `09` AF6 |
| 12.5 | Modelos de dividendos: Gordon, Bazin e Graham | calcular Gordon e criticar Bazin e Graham | 12.1, 11.3, 7.8 | C-Pro I 1.8.13 · AF6 | `05` §3, §6 item 9 |
| 12.6 | Custo de capital: CAPM, beta e WACC | montar a taxa de desconto com dado brasileiro (taxa livre de risco da régua + prêmio) | 12.5, 2.7, 3.10 | CFG 6.6 · AF6 | `05` §6 item 6 · `09` AF6 |
| 12.7 | Fluxo de caixa descontado | projetar FCFF/FCFE, calcular valor terminal e sensibilidade | 12.6, 10.4 | CFG 6.6 · CNPI · AF6 | `05` §2, §6 item 7 |
| 12.8 | Cenários ponderados e margem de segurança | combinar 3 cenários com probabilidades e ligar narrativa a números | 12.7, 9.2 | CFA · AF6 | `09` AF6 · `07` §4 |
| 12.9 | A tese e o relatório de uma empresa | escrever a tese de uma empresa em que cada número cita o arquivo da CVM | 12.8, 9.6 | Res. CVM 20 · AF8 | `09` AF8 · `07` §9 |

---

# PARTE 4 · OUTROS ATIVOS E O INVESTIDOR

### Módulo 13 — Câmbio, investir fora e derivativos
Objetivo: o aluno entende os instrumentos que as estratégias de proteção e dolarização usam: o câmbio, os caminhos para investir fora e os derivativos. Só a mecânica de cada um; **para que** usá-los numa carteira (dolarizar quanto, proteger com opção) é 17.18–17.20. Exercício: calcular o resultado em reais de um ativo em dólar com o real subindo e caindo 20%.

| Aula | Título | Ao final, o aluno consegue… | Pré-req. | Cobre | Conteúdo vem de |
|---|---|---|---|---|---|
| 13.1 | Câmbio: o que move o dólar | explicar a taxa de câmbio, o que a move (juros, inflação, risco-país) e calcular o resultado em reais de um ativo em dólar quando o real sobe ou cai | 2.2, 2.6 | CGA · C-Pro I 1.9 | a escrever (era a parte "câmbio" da v0 14.3; a dolarização vai para 17.19) |
| 13.2 | Investir fora pelo Brasil: BDR e ETF internacional | diferenciar BDR, ETF e conta no exterior em custo, risco e imposto | 13.1, 11.7 | C-Pro I 1.9 | a escrever |
| 13.3 | Derivativos: o básico | explicar contrato futuro e opção (compra, venda, prêmio, exercício) e dizer por que o derivativo transfere risco | 4.1, 2.6 | C-Pro I 1.9 | a escrever |

### Módulo 14 — Comportamento e vieses
Objetivo: o aluno reconhece os próprios vieses. Exercício (`08` §2): diário de decisões de 30 dias. Os vieses são lembrados em pequenas doses nas aulas anteriores ("reforço em todos").

| Aula | Título | Ao final, o aluno consegue… | Pré-req. | Cobre | Conteúdo vem de |
|---|---|---|---|---|---|
| 14.1 | Por que decidimos mal com dinheiro | explicar viés como atalho mental e por que ele pesa mais com dinheiro | 9.4 | CFA L1 · OCDE | a escrever |
| 14.2 | Ancoragem | reconhecer a âncora no preço médio e no "volta ao preço" | 14.1, 4.6 | CFA L1 | a escrever |
| 14.3 | Aversão à perda e efeito disposição | reconhecer a tendência de vender o que sobe e segurar o que cai | 14.1 | CFA L1 | a escrever |
| 14.4 | Excesso de confiança e viés de confirmação | reconhecer a busca só pelo que confirma a tese | 14.1, 9.4 | CFA L1 | a escrever · `07` §5 |
| 14.5 | Manada e influência | reconhecer o efeito manada e a influência de quem vende opinião | 14.1, 4.8 | CFA L1 | a escrever |
| 14.6 | Regras escritas antes e o diário de 30 dias | usar os critérios de saída e o diário como freio aos vieses (a política de investimento faz o mesmo para a carteira: menção, ensino em 17.25) | 14.2–14.5, 9.4 | CFA L1 | `07` §5 · a escrever |

### Módulo 15 — Regulação, ética e golpes
Objetivo: o aluno sabe quem pode recomendar, checa um registro e reconhece e denuncia um golpe. Exercício (`08` §2): checar o registro de um "influencer" na CVM.

| Aula | Título | Ao final, o aluno consegue… | Pré-req. | Cobre | Conteúdo vem de |
|---|---|---|---|---|---|
| 15.1 | Quem pode recomendar | diferenciar analista, consultor, gestor e assessor e o que cada um pode fazer | 9.6, 4.8 | C-Pro I 1.6 · CPA 1.4 | `01` §1, §3 |
| 15.2 | Conflito de interesses | dizer como quem vende é remunerado e o conflito que isso cria | 15.1, 5.3 | C-Pro I 1.6 · CPA 1.4 | a escrever |
| 15.3 | Checar registro na CVM e na ANBIMA | checar o registro de uma pessoa ou empresa | 15.1 | CPA 1.4 · OCDE D | a escrever |
| 15.4 | Anatomia de um golpe | desmontar um caso de golpe real e os sinais que estavam lá | 15.3, 4.8 | OCDE D · CPA 1.4 | a escrever (alertas CVM) |
| 15.5 | Seus direitos e onde reclamar | usar SAC, ouvidoria, CVM e o mecanismo da B3 | 15.4 | CPA 1.4 · OCDE D | a escrever |
| 15.6 | Lavagem de dinheiro: o básico | explicar o que é e por que a corretora pede documentos | 15.1 | CPA 1 | a escrever |

### Módulo 16 — Previdência (PGBL/VGBL)
Objetivo: o aluno escolhe entre PGBL e VGBL e o regime de imposto, e compara um plano com a régua na mesma conta. Quanto da carteira vai para a previdência é estratégia: 17.21. Módulo pedido pelo dono para cobrir o bloco de previdência da C-Pro I (~25% da prova, `08` §4).

| Aula | Título | Ao final, o aluno consegue… | Pré-req. | Cobre | Conteúdo vem de |
|---|---|---|---|---|---|
| 16.1 | Previdência social × complementar | diferenciar INSS, previdência aberta e fechada | 0.6, 5.1 | C-Pro I (previdência) | a escrever |
| 16.2 | PGBL × VGBL | dizer quem deduz no IR e sobre o que incide o imposto no resgate | 16.1, 3.2 | C-Pro I (previdência) | a escrever |
| 16.3 | Tabela progressiva × regressiva | escolher o regime pelo prazo e pela renda esperada no resgate | 16.2 | C-Pro I (previdência) | a escrever |
| 16.4 | Acumulação: taxas, fundos e portabilidade | comparar planos por taxa de carregamento e de administração e usar a portabilidade | 16.2, 5.3 | C-Pro I (previdência) | a escrever |
| 16.5 | Benefício: as formas de receber | diferenciar renda vitalícia, prazo certo e resgate, e o risco de cada uma | 16.3 | C-Pro I (previdência) | a escrever |
| 16.6 | Previdência na sucessão | explicar o papel do VGBL/PGBL na sucessão | 16.2 | C-Pro I (previdência) | a escrever (confirmar com advogado/contador) |
| 16.7 | Previdência × a régua: a mesma conta | comparar o resultado líquido de um plano com o do Tesouro IPCA+ e o de um fundo equivalente fora da previdência, na mesma conta | 16.4, 16.3, 3.10 | C-Pro I (previdência) | a escrever |

---

# PARTE 5 · A CARTEIRA

### Módulo 17 — Estratégias e composição de carteiras
Objetivo: o aluno sabe que composições de carteira existem, para que finalidade serve cada uma, monta e mantém uma por regra e registra a escolha numa política de investimento. É o **único** módulo que ensina estratégia (decisão do dono, 2026-12-15); os módulos anteriores só a mencionam. Carteiras-modelo são **didáticas**, sem nomes recomendados (`08` §6). Exercício do módulo: a política de investimento do aluno (8 campos) com a tese da carteira e uma regra de rebalanceamento (dados do aluno, nunca no repositório).

Quatro blocos: **A · para que serve a carteira** (17.1–17.3) · **B · a matemática da carteira** (17.4–17.11) · **C · composições por finalidade** (17.12–17.21) · **D · manter e registrar** (17.22–17.25).

| Aula | Título | Ao final, o aluno consegue… | Pré-req. | Cobre | Conteúdo vem de |
|---|---|---|---|---|---|
| 17.1 | Para que serve a carteira: renda, proteção e crescimento | diferenciar as três finalidades pelo objetivo, pelo prazo e pelo risco, e dizer que a estratégia é a forma de chegar à finalidade | 0.6, 2.5, 9.1 | C-Pro I 1.9 · C-Pro I 4.7 | `00` ("Várias estratégias") · `07` §1–§2 · a escrever (v0 14.1) |
| 17.2 | Perfil do investidor (suitability) | dizer o que define um perfil, por que a lei manda verificá-lo e como ele limita as composições possíveis | 17.1 | CPA 3 · C-Pro I 4.8 | a escrever (Res. CVM 30) · `01` §2 (v0 10.2) |
| 17.3 | As camadas: reserva, renda fixa e renda variável | montar a carteira em camadas (reserva de emergência, renda fixa pela régua, renda variável) e explicar por que a ordem importa | 17.2, 0.4, 3.10 | CPA 3 · C-Pro I 4.4 | a escrever (novo) |
| 17.4 | Retorno de uma carteira | calcular o retorno ponderado pelos pesos | 17.3, 1.1 | C-Pro I 4 | a escrever (v0 15.1) |
| 17.5 | Correlação: por que diversificar reduz risco | calcular o risco de 2 ativos com correlação | 17.4, 2.7 | C-Pro I 4 · CFA IF | a escrever (v0 15.2) |
| 17.6 | Risco sistemático × específico e o CAPM de novo | separar o risco que a diversificação tira do que fica | 17.5, 12.6 | C-Pro I 4 | a escrever (v0 15.4) |
| 17.7 | Fronteira eficiente e alocação estratégica | explicar a fronteira de Markowitz com 2–3 ativos e escolher uma alocação | 17.6 | C-Pro I 4 | a escrever (v0 15.3) |
| 17.8 | Diversificar de verdade | diversificar por classe, segmento, gestor, indexador e devedor, e refutar "muitos ativos = diversificado" na carteira inteira | 17.7, 8.3 | C-Pro I 4.4 | a escrever · `08` §5 item 6 [análise] · C-M8 §2 ("O mesmo vale para a sua carteira") (v0 9.3) |
| 17.9 | Pesos e tetos | definir o peso de cada ativo e de cada classe e um teto por ativo, gestor e segmento, e dizer o que o teto protege | 17.8, 8.8 | C-Pro I 4.4 | a escrever (novo) · C-M8 "Em aberto" 3–4 (teto de peso) |
| 17.10 | Benchmark: com o que comparar a carteira | escolher o benchmark pela finalidade e medir a carteira contra ele na mesma conta (FII: IFIX e CDI líquido) | 17.9, 6.11, 7.7 | C-Pro I 2.6 · CFA IF | `10` · a escrever (v0 9.6) |
| 17.11 | Retorno ajustado ao risco: o índice de Sharpe | calcular o Sharpe e comparar duas carteiras com o mesmo benchmark | 17.10, 2.7 | C-Pro I 4 · CFA IF | a escrever (v0 15.6) |
| 17.12 | Renda mensal com FII: a renda-alvo | calcular o patrimônio necessário para uma renda mensal com um yield suposto, e o efeito de um corte de provento | 17.9, 7.2, 7.5 | C-Pro I 2.6 | `00` (marcos, sem dados do dono) · a escrever (v0 9.1) |
| 17.13 | Renda mensal com FII: a renda mês a mês | montar o calendário de pagamentos da carteira e explicar a suavização pela reserva dos fundos | 17.12, 6.6 | C-Pro I 2.6 | `02` §8 (v0 9.2) |
| 17.14 | Papel e tijolo na mesma carteira | dizer o que cada um faz pela renda em cada ciclo de juros e escolher a proporção pela finalidade, sem apostar no ciclo | 17.13, 7.13 | C-Pro I 2.6 | `02` §9 · a escrever (novo) |
| 17.15 | Reinvestir: a regra e o efeito acumulado | escrever uma regra de reinvestimento e calcular o efeito em 10 anos | 17.12, 1.1 | C-Pro I 2.6 | a escrever (v0 9.5) |
| 17.16 | A carteira-modelo didática de renda com FII | montar pesos e regras de uma carteira-modelo sem nomes e defendê-la por rubrica | 17.10–17.15, 8.9 | C-Pro I 2.6, 4.4 | `08` §2 (M9 de `08`) · a escrever (v0 9.8) |
| 17.17 | Renda com ações: dividendos na carteira | comparar uma carteira de renda com ações pagadoras de dividendos com a de FII (imposto, regularidade, crescimento da renda) e dizer para quem cada uma serve | 17.16, 11.3, 12.5 | C-Pro I 1.8 · C-Pro I 4.4 | a escrever (novo) |
| 17.18 | Proteger o patrimônio: contra o quê | dizer de que se protege (inflação, câmbio, queda) e o custo de cada proteção | 17.3, 2.6 | C-Pro I 1.9 | a escrever (v0 14.2) |
| 17.19 | Dolarização: quanto e por quê | explicar por que dolarizar parte da carteira e calcular o efeito de 20% dolarizado numa queda do real | 17.18, 13.1, 13.2 | CGA | a escrever (parte "dolarização" da v0 14.3) |
| 17.20 | Proteção com opção: o seguro e quanto custa | montar uma proteção com put e calcular quanto ela custa por ano | 17.18, 13.3 | C-Pro I 1.9 | a escrever (v0 14.6) |
| 17.21 | Previdência como peça da carteira | dizer quando um PGBL/VGBL entra na composição (objetivo, prazo, dedução, sucessão) e que parte da carteira ele ocupa | 17.3, 16.6, 16.7 | C-Pro I (previdência) · C-Pro I 4.4 | a escrever (novo; v0 18.7 dava a comparação, sem o lugar na carteira) |
| 17.22 | Rebalancear por calendário × por faixa | executar uma regra de rebalanceamento numa carteira histórica, com o custo e o imposto de cada venda | 17.9, 6.10, 11.8 | C-Pro I 4 | a escrever (v0 15.5) |
| 17.23 | Comparar composições num caso novo | comparar as composições num caso (finalidade, prazo, perfil) e defender uma escolha pelos trade-offs | 17.17, 17.19–17.22 | C-Pro I 1.9 | a escrever (v0 14.7) |
| 17.24 | A tese da carteira | aplicar o raciocínio da tese à carteira inteira: por que esta composição, qual o risco, o que faz mudar | 17.23, 9.5 | AF8 · C-Pro I 4.7 | `07` §7 (parte "tese da carteira" da v0 10.7) |
| 17.25 | A política de investimento: o documento que registra a estratégia | escrever uma política com os 8 campos e diferenciá-la da tese da carteira e da estratégia (a lista dos 8 campos ainda não está escrita: Lacuna L13) | 17.24, 17.2 | C-Pro I 4.7–4.8 | `07` · `08` §2 (M10 de `08`) (v0 10.3) |

---

## Do caderno para a grade nova (nada se perde)

O caderno atual (`../../../project-history/investimentos/arquivo/caderno-2026-12-15/`) tem um texto longo por módulo.
Cada seção vai para a aula abaixo **na onda em que o módulo for reescrito**. O caderno só é
arquivado depois que a conferência "toda seção tem destino e o destino tem o conteúdo" passar.
Partes de fechamento (glossário, teste, exercício, checagem, mapa do assunto, banco de perguntas,
conferência) são **repartidas pelas aulas** conforme a seção que cada item ensina: os itens vão para
o `banco-de-perguntas.md` da aula de destino, com o ponteiro refeito no formato `→ N.M §x`.

**v1:** os números abaixo já são os da v1. O que no caderno é estratégia ou composição de carteira
vai para o M17; no módulo de origem fica, no máximo, uma menção com ponteiro.

### C-M3 · Renda fixa e Tesouro

| Seção atual | Aula nova |
|---|---|
| Objetivo da aula; Objetivos O1… | repartidos entre 3.1–3.10 |
| Pré-requisitos | vira a coluna "Pré-req." (M1, M2 já existem) |
| §0 Quatro palavras (juros compostos, IPCA, Selic, CDI, ponto percentual) | 1.1, 1.3, 2.2, 2.3, 1.2 (o texto sai do M3; o M3 aponta para trás) |
| §1 Taxa real | 1.4 (conceito e conta); aplicação em 3.3 e 3.10 |
| §1.1 Custo de oportunidade como taxa de desconto | 1.5 (conceito); 3.10 (a régua) |
| §2, §2.1 Rendimento líquido e três detalhes | 3.2 |
| §3, §3.1 Os três títulos, PU e nomes técnicos | 3.3 |
| §3.2 Juros semestrais × principal | 3.4 |
| §3.3 Inflação implícita · §3.4 Curva de juros | 3.5 |
| §3.5 Renda+ e Educa+ | 3.4 (Aprofundando) |
| §4, §4.1, §4.2 A régua; qual régua; erro bruto × isento | 3.10 |
| §5 Marcação a mercado · §5.3 Vou levar até o vencimento | 3.6 |
| §5.1 Duration · §5.2 Taxa de compra × resgate · §5.4 3 cenários | 3.7 |
| §6, §6.1, §6.2 Onde achar a taxa; planilha; NTN-B do dia | 3.8 |
| §7, §7.1 CDB, LCI, LCA e comparação | 3.9 |
| §7.2 FGC × Tesouro | 2.8 |
| §7.3 Risco de crédito · §7.4 Liquidez | 3.9 |
| §8 Fechando a aula | 3.10 (fechamento do módulo) |
| Glossário · Teste · Exercício · Checagem · Mapa · Banco · Conferência · Revisão | repartidos por aula; exercício da NTN-B → 3.8/3.10; "3 cenários" → 3.7 |
| Decisões do dono (régua da carteira) | 3.10 (a régua como ferramenta) · 17.10 (a régua como benchmark da carteira) · "Decisões do dono" abaixo |
| Fontes desta aula | "Fontes" de cada ficha de aula |

### C-M6 · FII I

| Seção atual | Aula nova |
|---|---|
| Pergunta de abertura | 6.1 |
| Objetivo, Pré-requisitos, Objetivos O1–O8 | repartidos entre 6.1–6.11 |
| §0 O que é um fundo | 5.1, 5.2 (versão completa); 6.1 aponta para trás |
| §0.1 As taxas | 5.3 |
| §1 O que é um FII | 6.1 |
| §1.1 Tijolo × imóvel direto | 6.2 |
| §2 Tipos de FII | 6.3 |
| §2.1 Segmentos de tijolo | 6.4 |
| §2.2 Típico × atípico | 6.5 |
| §2.3 Risco de concentração | 8.3 (o conceito entra onde é cobrado) |
| §3 Como o dinheiro chega | 6.6 |
| §3.1 Rendimento × amortização | 6.7 |
| §3.2 Emissão e preferência | 6.8 |
| §4 Imposto para PF | 6.9 (preço médio, parte geral → 4.6) |
| §5 Por que é renda variável · §5.1 IFIX | 6.11 (o IFIX como benchmark de carteira → 17.10) |
| §6 Onde achar os dados e classificar | 6.12 (parte geral de Fundos.NET → 5.7) |
| §7 Comprar a primeira cota | 4.2–4.6 (conta e custódia 4.2; home broker, livro, spread 4.3; ordens 4.4; liquidez e crença errada 4.5; custos 4.6) |
| §8.1–§8.5 Fechamento (abre mão, da prática, com a IA, frase, glossário) | repartidos pelas aulas do tema; a frase-resumo fica em 6.11 |
| Exercício (classificar) · Checagem · Teste · Mapa · Objetivos · Banco (33) · Conferência | 6.12 (exercício); o resto por aula; a pergunta da holding ("organizar a carteira") → 6.10 |
| Decisões do dono (PF, só FIIs, primeiro fundo) | PF → 6.9; "primeira carteira só de FIIs, renda mensal" é composição → 17.12–17.16; "Decisões do dono" abaixo; o nome do fundo fica só como caso de estudo |

### C-M7 · FII II

| Seção atual | Aula nova |
|---|---|
| Objetivo; tabela O1–O12 | O1 → 7.2 · O2 → 7.3 · O3, O4 → 7.5 · O5 → 7.6 · O6 → 7.7, 7.8 · O7 → 7.10 · O8 → 7.11 · O9 → 7.12 · O10 → 7.9 · O11 → 7.14 · O12 → 7.1 |
| Pré-requisitos · §0 Revisão rápida | coluna "Pré-req."; a revisão vira ponteiros em 7.1 |
| §1 DY | 7.2 |
| §1.1 Recorrente × não recorrente | 7.3 |
| §2, §2.1 Resultado × distribuição; "pagar mais não é melhor?" | 7.4 |
| §2.2 Régua tempo × reserva × distribuição | 7.5 |
| §3 P/VP | 7.6 |
| §4 O prêmio | 7.7 |
| §4.1 DY simples × composto | 7.2 (a conta) e 7.7 (no prêmio) |
| §4.2 Preço justo de papel | 7.8 |
| §5 Métricas de tijolo (resumo) · §5.1 · §5.2 | 7.10 |
| §5.3 Cap rate e preço por m² | 7.11 |
| §5.4 Alavancagem | 7.12 |
| §6 Métricas de papel · §6.1 MXRF11 em números · §6.2 aquisição × marcação, duration | 7.9 |
| §7 Caso da queda | 7.14 |
| §8 Ler um relatório gerencial | 7.1 (vem primeiro: as outras aulas apontam para ela) |
| Teste · Exercício (DY recorrente × tela) · Checagem | exercício → 7.3; o resto por aula |
| Anexo A Mapa · Anexo B Banco (por tipo) · Conferência · Revisões | repartidos por aula pela coluna "Onde se ensina" |
| Decisões do dono (prêmio, régua de fôlego, ganho de capital recorrente?, DY simples × composto) | 7.7/7.8, 7.5, 7.3, 7.2 (DY simples × composto "como padrão da carteira e dos benchmarks" → também 17.10) e "Decisões do dono" abaixo |

### C-M8 · Ativo sólido

| Seção atual | Aula nova |
|---|---|
| Objetivos | repartidos entre 8.1–8.9 |
| Pergunta de abertura · A ideia central | 8.1 |
| As seis perguntas (tabela) · "Como usar a tabela" | 8.1 (visão geral) e 8.9 (aplicação) |
| Itens da ANBIMA C-Pro I 2.6 · "Onde cada item da ANBIMA cai" | 8.9 (Aprofundando) |
| §1 Pergunta 1 | 8.2 |
| §2 Pergunta 2 | 8.3 (a frase "o mesmo vale para a sua carteira" vira menção; o ensino → 17.8) |
| §3.1 Tijolo | 8.4 |
| §3.2 Papel (CRI) | 8.5 |
| "Como olhar as perguntas que a M7 ainda não ensinou" · §4 | 8.6 (o título some: agora a aula ensina) |
| §5 Pergunta 5 | 8.7 |
| §6 Pergunta 6 | 8.8 |
| O sinal de alerta mais importante | 8.1 |
| §7 Exemplo resolvido nas seis perguntas | 8.9 |
| §8 Do checklist à tese de 1 página | 9.3 |
| §9 Da prática · Com a IA · Frase-resumo | Da prática → 8.2; Com a IA e frase → 8.9 |
| Exercício (DY 14% × 9%) · Checagem · Teste | 8.9 |
| Glossário · Banco (18) · Mapa · Conferência · Revisão | repartidos por aula |
| Decisões do dono e "Em aberto" (formato do checklist e cortes) | 8.9 (itens 1–3, 5–7); item 4 "high yield com teto de peso na carteira" → 8.5 (aceitar ou não) e 17.9 (o teto); "Decisões do dono" / "Lacunas" abaixo |

---

## Dependências e ondas de escrita

**Regra:** uma aula só aponta para aulas já escritas. Dentro de um módulo, as aulas são escritas
na ordem. Um módulo entra numa onda quando todos os módulos citados na coluna "Pré-req." das suas
aulas já foram escritos. M3, M6, M7 e M8 são **reescritos** no formato novo na sua onda, a partir do
caderno, pela tabela "Do caderno para a grade nova"; até lá o caderno continua como está.

Grafo de módulos (de quem cada um depende; gerado pela checagem abaixo):

```
M0 → M1 → M2 → M3 ─┐
            └→ M4 ─┴→ M5 → M6 → M7 → M8 → M9
M1 (+7.4 como analogia) ─────────────────→ M10
M4, M5, M6, M10 ─────────────────────────→ M11
M1–M3, M7, M9, M10, M11 ─────────────────→ M12
M2, M4, M11 → M13    M4, M9 → M14    M4, M5, M9 → M15    M0, M3, M5 → M16
M0–M3, M6–M9, M11–M13, M16 ──────────────→ M17 (o último)
```

| Onda | Módulos | Por que agora |
|---|---|---|
| 1 | **M0** | não depende de nada (sendo escrito agora) |
| 2 | **M1** | depende de M0 |
| 3 | **M2** | depende de M1 (M10 também poderia, mas espera pela prioridade FII) |
| 4 | **M3** (reescrita) · **M4** | M3 depende de M1–M2; M4 só de M2 (2.1, 2.5, 2.6). Escritos em paralelo |
| 5 | **M5** | depende de M3 (3.1, 3.2) e M4 (4.5) |
| 6 | **M6** (reescrita) | depende de M3, M4, M5 |
| 7 | **M7** (reescrita) | depende de M6 |
| 8 | **M8** (reescrita) | depende de M7 |
| 9 | **M9** · **M10** | M9 (tese de um ativo) fecha a Parte 2 e depende só de M8; M10 só depende de M1 e pode entrar aqui (ou antes, se sobrar fôlego) |
| 10 | **M11** · **M14** · **M15** · **M16** | M11 depende de M4–M6 (11.8 → 6.10) e M10; M14 de M4 e M9; M15 de M4, M5 e 9.6; M16 de M0, M3, M5 (poderia vir já na onda 6) |
| 11 | **M12** · **M13** | M12 depende de M7 e M9–M11; M13 de M2, M4 e 11.7 |
| 12 | **M17** | o último: depende de M12 (17.6 → 12.6; 17.17 → 12.5), M13 (17.19, 17.20) e M16 (17.21), além da Parte 2 |

**Caminho crítico da prioridade do dono (analisar FII):** M0 → M1 → M2 → M3 ‖ M4 → M5 → M6 → M7 → M8
→ M9 (ondas 1–9). A Parte 2 só fica completa no formato novo depois que a Parte 1 existir,
porque o M3/M6 de hoje "explicam na hora" o que M1, M2, M4 e M5 deveriam ensinar. **A carteira
de FII (17.12–17.16) passou para a onda 12**, junto com o resto do M17: é a consequência da
decisão do dono de ensinar estratégia só no último módulo (ver D11).

### Checagem de pré-requisitos (por script)

Refeita na v1 (2026-12-15) com o script abaixo, que lê só as tabelas de aulas desta grade, expande
intervalos (`8.2–8.8`) e confere: (1) toda aula citada em "Pré-req." existe; (2) é anterior à aula
que a cita; (3) as aulas de cada módulo vão de 1 a N sem buraco. **Resultado: 159 aulas, nenhum
erro.** Rodar de novo a cada mudança: `python3 check.py GRADE.md` (copiar o bloco para um arquivo
temporário).

<details><summary>Script</summary>

```python
import re, sys
s=open(sys.argv[1],encoding='utf-8').read()
row=re.compile(r'^\| (\d{1,2})\.(\d{1,2}) \|(.*)$',re.M)
ids=[];pre={}
for m in row.finditer(s):
    c=m.group(0).split('|')
    if len(c)<7: continue
    k=(int(m.group(1)),int(m.group(2)))
    if k in pre: continue  # only first table occurrence (module tables come before mapping tables)
    ids.append(k); pre[k]=c[4]
# restrict to lesson tables: those with 6 cols and title; mapping table rows start with "| 9.1 Renda" so not matched
tok=re.compile(r'(\d{1,2})\.(\d{1,2})(?:–(\d{1,2})\.(\d{1,2}))?')
errs=[];deps={}
for k in ids:
    for t in tok.finditer(pre[k]):
        refs=[(int(t.group(1)),int(t.group(2)))]
        if t.group(3):
            a=refs[0]; b=(int(t.group(3)),int(t.group(4)))
            refs=[x for x in ids if a<=x<=b]
        for r in refs:
            if r not in pre: errs.append(f"{k}: ref {r} não existe")
            elif not r<k: errs.append(f"{k}: ref {r} não é anterior")
            if r[0]!=k[0]: deps.setdefault(k[0],set()).add(r[0])
# order within module contiguous
from collections import Counter
cnt=Counter(m for m,_ in ids)
for m in sorted(cnt):
    nums=[a for mm,a in ids if mm==m]
    if nums!=list(range(1,len(nums)+1)): errs.append(f"M{m}: numeração {nums}")
print("aulas:",len(ids)); print({f"M{m}":cnt[m] for m in sorted(cnt)})
for m in sorted(deps): print(f"M{m} <-", ",".join(f"M{d}" for d in sorted(deps[m])))
print("ERROS:" if errs else "OK: nenhuma aula depende de aula posterior; todas as referências existem")
for e in errs: print(" ",e)
```

</details>

---

## Lacunas e decisões em aberto

### Decisões que só o dono toma

| # | Decisão | Opções | Proposta desta grade |
|---|---|---|---|
| D1 | Aprovar o mapa M0–M17 e esta grade (v1) | `08` e `09` ainda estão "aguarda aprovação" | — |
| D2 | Trilha AF: dentro dos módulos ou módulos próprios? (`09` §6 item 7) | (a) AF vira aulas dentro de M7, M8, M9–M12 (sem módulos AF próprios); (b) módulos AF separados; (c) AF2/AF3/AF6 só como aprofundamento de M10/M12 | (a) |
| D3 | M7 com 14 aulas (ganhou 7.13, papel × tijolo no ciclo de juros, na v1) | (a) manter; (b) separar tijolo (7.10–7.12) num módulo próprio, o que exige renumerar ou um "M7b" | (a): é tudo análise de FII e a ordem já está boa |
| D4 | Orientação do curso | (a) aula 0.1 dentro do M0; (b) Módulo 00 separado, como no piloto | (a) |
| D5 | Onde entra o perfil do investidor (suitability) | (a) 17.2, abrindo o módulo de estratégias (v1; era 10.2 na v0); (b) no M0 junto com objetivos e prazos; (c) no M15, junto com quem pode recomendar | (a): o perfil limita as composições possíveis, e é ali que se escolhe composição |
| D6 | O §0 da METODOLOGIA ("a escola ensina soluções digitais assistidas por IA") vale para este curso? | (a) vale adaptado: o bloco "Com a IA" ensina a analisar com IA e a revisar o que ela erra (o caderno já faz assim); (b) este curso é uma exceção | (a) |
| D7 | Fonte da camada "Da prática" (`METODOLOGIA.md` §4) | o curso não tem especialista nem `SOURCES.md` (`PROCEDIMENTO.md` passos 1–2) | o dono escolhe as fontes; até lá, "Da prática" só com marca [análise] |
| D8 | Cortes do checklist e da carteira (já pendentes no caderno; os de carteira, como o teto de peso, agora se ensinam em 17.9) | prêmio exigido (C-M7, `10` §4); payout máximo e meses mínimos de fôlego (C-M7 §2.2, `11` §5); ganho de capital conta como recorrente? (C-M7 §1.1); DY simples ou composto como padrão (C-M7 §4.1); formato do checklist (todas / nota / misto), concentração máxima, aceitar high yield, LTV e dívida máximos, anos mínimos do gestor, liquidez mínima (C-M8 "Em aberto" 1–7) | a aula ensina as opções e não escolhe; só a decisão vira regra |
| D9 | Análise técnica | módulo próprio (antes do M17, que deve continuar o último) ou curso separado | fora desta grade |
| D10 | Mapa de "casos de estudo" | equivalente ao `APLICACOES-DE-REFERENCIA.md` do piloto: qual ativo real ilustra cada aula, sempre como caso | próximo passo depois da grade (`PROCEDIMENTO.md` passo 4); casos reais públicos já estão permitidos (`../../METODOLOGIA.md` §8) |
| D11 | A carteira de FII (17.12–17.16) só fica pronta na onda 12 | (a) seguir a decisão do dono: carteira só no fim; (b) antecipar só o bloco de renda com FII, o que exigiria tirar de 17.12–17.16 a dependência da matemática de carteira (17.4–17.9, que usa o CAPM de 12.6) | (a): é o que o dono decidiu; registrado só para a consequência ficar visível |

### Lacunas de conteúdo (precisam de fonte antes de virar aula)

| # | Lacuna | Afeta | Origem |
|---|---|---|---|
| L1 | Crenças erradas marcadas [análise] sem fonte própria: "P/VP < 1 = barato", "muitos ativos = diversificado", "rendimento isento = sem imposto nenhum", "rentabilidade passada garante a futura", "poupança é o porto seguro" | 7.6, 17.8, 6.9, 2.6, 3.10 | `08` §5 item 6, §7 item 5 |
| L2 | Horário de pregão e ciclo de liquidação não verificados; quantidade mínima de cota [não verificado] | 4.2, 4.4 | `08` §7 item 3 · C-M6 §7 |
| L3 | Liquidez "~R$ 1 milhão por dia" é convenção não verificada | 4.5, 8.8 | C-M6 §7 · C-M8 §6 |
| L4 | NOI, cap rate e rent roll sem ementa T1; custo de reposição por m² não pesquisado | 7.11, 8.4 | `09` §6 item 6 · C-M7 §5.3 |
| L5 | Q4 (estrutura financeira) e Q5 (gestão) do caso MXRF11 não verificadas | 8.6, 8.7, 8.9 | C-M8 §7 |
| L6 | Condições da isenção do rendimento de FII e tributação de venda: "confirmar com contador" | 6.9, 6.10 | `02` §7 · `06` §6 |
| L7 | Tributação de dividendos e JCP para PF em 2026 não pesquisada (houve mudança recente na lei do IR; confirmar a regra vigente com fonte T1 e com o contador) | 11.3, 11.8, 17.17 | a pesquisar |
| L8 | Previdência: nenhuma pesquisa ainda (PD C-Pro I, bloco previdência; normas SUSEP) | M16 inteiro, 17.21 | `08` §7 item 2 |
| L9 | Programa vigente do CNPI (o lido é de 2015); PD vigente da CGA; CFG 2025 (404) | 12.x, 13.1, 17.19 | `09` §6 itens 1–2 · `08` §7 item 1 |
| L10 | Módulos inteiros sem texto nosso: M0, M1 (exceto §0/§1 do C-M3), M2, M4 (exceto C-M6 §7), M5 (exceto C-M6 §0), M9–M17 | ondas 1–12 | — |
| L11 | ENEF/AEF-Brasil e Livro TOP (sumário) não consultados; B3 Educação sem trilha | Parte 1, M12 | `08` §7 item 4 |
| L12 | "Da prática" do C-M8 §9 é [análise], sem fonte | 8.2 | C-M8 §9 |
| L13 | Os 8 campos da política de investimento não estão listados em nenhum arquivo (`08` §2 só diz "política com 8 campos"; `07` não os enumera) | 17.25 | `08` §2 · a pesquisar |
| L14 | Aulas novas do M17 sem fonte: camadas da carteira, pesos e tetos, papel e tijolo na mesma carteira, renda com dividendos, previdência como peça da carteira | 17.3, 17.9, 17.14, 17.17, 17.21 | a pesquisar (C-Pro I 4.4, 4.7–4.8; CGA) |

## Decisões do dono

### Registradas em 2026-12-15 (estrutura da grade)

- **Estratégias num módulo separado, o último (v1).** "Podemos citar estratégias ao longo do curso como menção, exemplo, referência… mas vamos deixar para ensinar no último módulo." Tudo o que era conteúdo de carteira com diferentes estratégias foi condensado no **M17 · Estratégias e composição de carteiras**: as diferentes composições e para que finalidade serve cada uma. Nos outros módulos, estratégia é menção com ponteiro, sem cobrança; ferramenta de análise de um ativo fica onde está.
- **Casos reais públicos permitidos**, sem dados sensíveis nem pessoas privadas; figura pública pode ser nomeada pelo que fez em público (`../../METODOLOGIA.md` §8).
- **Ferramentas e produtos podem ser citados pelo nome**, como exemplo e não como única opção (`../../METODOLOGIA.md` §8). Neste curso, citar um fundo, uma corretora ou um site continua sendo caso de estudo, não recomendação (`08` §6).
- **Aula sem teto de tempo**, com a seção "Aprofundando" narrada na própria aula (`../../METODOLOGIA.md` §2–§3).
- Estrutura: módulos de aulas de um conceito; Previdência (agora M16) antes do módulo de estratégias; sem mídia agora.

### Registradas no caderno (continuam valendo)

- Carteira na **pessoa física**; nada em holding (`06`; C-M6 "Decisões").
- Primeira carteira **só de FIIs**, renda mensal (C-M6 "Decisões"; `00`). É decisão de composição: ensinada em 17.12–17.16.
- Régua: **CDI líquido** para papel e renda que acompanha os juros; **Tesouro IPCA+** para ganho real de longo prazo (C-M3 "Decisões").
- Renda medida pela régua **tempo × reserva × distribuição**; números ainda não decididos (C-M7, C-M8 "Decisões").

## Histórico

- **v0, 2026-12-15:** primeira grade. 19 módulos (M0–M18), 152 aulas. Só estrutura.
- **v1, 2026-12-15:** estratégia e composição de carteira reunidas no último módulo (decisão do dono). M9 (carteira de FII) desfeito; M10 virou M9 só com a tese de um ativo; M14 virou M13 só com os instrumentos (câmbio, BDR/ETF, derivativos); M15 (construção) foi todo para o M17; M11–M13 e M16–M18 renumerados para M10–M12 e M14–M16; novo **M17 · Estratégias e composição de carteiras** (25 aulas, 6 novas). 6.10 (imposto) e 7.13 (papel × tijolo no ciclo) vieram da antiga M9; 9.5 e 17.24 dividem a antiga 10.7; 13.1 e 17.19 dividem a antiga 14.3. 18 módulos, 159 aulas. Registradas as decisões do dono de 2026-12-15 sobre casos reais, nomes de ferramentas e aula sem teto. Checagem de pré-requisitos refeita por script: sem erro.
