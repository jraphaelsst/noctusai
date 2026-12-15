# Módulo 10 — Contabilidade para investidor

## Ficha técnica do módulo (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Parte | 3 · Empresas (AF) |
| Objetivo do módulo | Ao final, o aluno lê as demonstrações de uma empresa e calcula os indicadores: explica por que lucro (competência) e caixa diferem; lê o balanço, a DRE (com EBITDA pela regra da CVM), a DFC, a DVA, a DMPL, as notas e o relatório do auditor; acha a DFP e o ITR na CVM e tira os números dos dados abertos (consolidado × individual, escala em milhares, 4º trimestre e últimos 12 meses); calcula margens, ROE, ROIC e DuPont, dívida líquida/EBITDA, liquidez, NCG e ciclo de caixa; e julga a qualidade do lucro e os sinais de alerta. |
| Pré-requisito | Módulo 1 (a 10.1 usa a 1.5; a 10.7 usa a 1.5 A2 e a 1.2 para pontos percentuais). **Nenhuma aula aponta para M2–M9** (conferido: os ponteiros `→` vão só para a aula 1.5 e para aulas anteriores do próprio M10); a 7.4 da GRADE aparece só como analogia, sem ponteiro |
| Aulas | 9 |
| Duração total de narração | ≈ 80,4 min de roteiro (soma das fichas: 1.547 + 1.637 + 1.517 + 1.523 + 1.574 + 1.530 + 1.593 + 1.573 + 1.572 = 14.066 palavras a ~175 palavras/min; sem teto de tempo), mais as pausas de interação |
| Certificação de referência | GRADE: CFG 3.1–3.3 · CNPI CG1 · CFA Investment Foundations 4 · trilha AF2 (10.1–10.6) e AF3 (10.7–10.9) de `09-analise-fundamentalista.md` |
| Fontes principais | **CVM Dados Abertos** (DFP 2021, 2022 e 2025; ITR 2026), https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/ (WEG, CD_CVM 005410; Brava Energia, 025291; Americanas, 020990) · **Lei 6.404/1976**, arts. 176–179, 187, 188 (planalto.gov.br) · **Res. CVM 80/2022**, arts. 30–31 (prazos de DFP e ITR, revisão especial) · **Res. CVM 156/2022** (EBITDA) · **Res. CVM 237/2025** (CPC 51 / IFRS 18 a partir de 01/01/2027) · **CPC 03 (R2)** (DFC, itens 18, 34, 34A) · **NBC TA 705** (tipos de opinião modificada) · relatórios dos auditores no arquivo `parecer` da DFP · fatos relevantes da Americanas (11/01/2023, 13/06/2023) · `03-fontes-de-dados.md` §1 · `09-analise-fundamentalista.md` AF2, AF3, F16, §3. Não há conteúdo do caderno destinado ao M10 (GRADE: "a escrever"). URLs completas e datas de leitura (2026-12-15) na linha "Fontes" de cada ficha |
| Fio condutor | uma empresa real atravessa o módulo: a **WEG** (DFP 2025) aparece em todas as aulas, da diferença entre lucro e caixa (10.1) ao balanço (10.2), à DRE (10.3), à DFC (10.4), à DVA e à DMPL (10.5), aos arquivos da CVM (10.6) e aos indicadores (10.7–10.9). Um exemplo inventado, a **Oficina**, atravessa 10.1, 10.2 e 10.4 para mostrar o mecanismo em números pequenos. Dois contrapontos reais: a **Brava Energia** (ressalva por covenant, 10.5 e 10.8) e a **Americanas** (lucro sem caixa e reapresentação, 10.1, 10.6, 10.7 e o caso inteiro na 10.9) |
| Exercício do módulo | extrair números da DFP/ITR da CVM: escolher uma companhia (como caso de estudo), achar a DFP e o ITR (10.6), tirar dos dados abertos as linhas de DRE, balanço e DFC, e calcular os indicadores (10.7, 10.8) e a folha de sinais (10.9). Os exercícios das aulas 10.1–10.5 preparam a leitura de cada demonstração |
| Caso de estudo por aula | 10.1 WEG 2025 (lucro 6,78 × caixa operacional 6,45; caixa no balanço caiu) e Americanas 2021 (lucro +0,54 × caixa operacional −0,83) · 10.2 balanço consolidado da WEG 31/12/2025 (ativo 42,6; caixa e aplicações 7,29; dívida 4,59) · 10.3 DRE da WEG 2025 (EBITDA 9,00 pela Res. CVM 156) · 10.4 DFC da WEG 2025 (FCO 6,45; capex 2,69; FCL ≈ 3,76) e juros pagos da Brava · 10.5 relatórios dos auditores: WEG (sem ressalva), Brava (com ressalva, covenant), Americanas 2022 (abstenção) · 10.6 datas de entrega da WEG, consolidado × individual, 4º trimestre e 12 meses; Americanas 2021 em duas versões · 10.7 margens, ROE 32,2%, ROIC ≈ 38%, DuPont da WEG; Americanas 2022 (PL negativo) · 10.8 WEG (caixa líquido, liquidez 1,55, ciclo ≈ 166 dias) × Brava (DL/EBITDA 3,55x → 2,33x; liquidez 1,69 → 0,71 com a reclassificação) · 10.9 Americanas 2021–2023 (o caso inteiro) e WEG (conversão 0,95). R$ bilhões; todos como caso, nunca recomendação |
| Próximo módulo | 11 · Ações (depende de M4–M6 e M10) |
| Status | roteiros v1, rascunho (2026-12-15); fase de conteúdo, sem mídia; aguardando o primeiro aluno |

## Aulas

| Aula | Título | Objetivo (resumo) | Narração | Perguntas no banco | Status do roteiro | Produção |
|---|---|---|---|---|---|---|
| [10.1](aula-10.1-competencia-x-caixa/roteiro.md) | Competência × caixa | lucro × caixa; depreciação; contas que guardam a diferença (clientes, estoques, fornecedores, adiantamentos); quando a receita conta | ~8,8 min | 16 | v1 | não produzida |
| [10.2](aula-10.2-balanco-patrimonial/roteiro.md) | Balanço patrimonial | ativo, passivo e PL; circulante × não circulante; códigos de conta; achar caixa e dívida; arrendamentos; PL e não controladores | ~9,4 min | 16 | v1 | não produzida |
| [10.3](aula-10.3-dre-da-receita-ao-lucro/roteiro.md) | DRE: da receita ao lucro | receita bruta → líquida; análise vertical; EBIT, EBITDA (Res. CVM 156) e ajustado; financeiro, imposto, alíquota efetiva, LPA; CPC 51 em 2027 | ~8,7 min | 16 | v1 | não produzida |
| [10.4](aula-10.4-dfc-o-dinheiro-que-entrou-e-saiu/roteiro.md) | DFC: o dinheiro que entrou e saiu | operacional, investimento, financiamento; método indireto; capex × depreciação; FCL simples; padrões de sinais; onde ficam os juros | ~8,7 min | 16 | v1 | não produzida |
| [10.5](aula-10.5-dva-dmpl-notas-e-parecer-do-auditor/roteiro.md) | DVA, DMPL, notas e o parecer do auditor | DVA (quem fica com o valor); DMPL (ponte do PL); notas que importam; tipos de opinião (NBC TA 705), PAA, continuidade | ~9,0 min | 16 | v1 | não produzida |
| [10.6](aula-10.6-onde-achar-dfp-itr-e-dados-abertos/roteiro.md) | Onde achar: DFP, ITR e os dados abertos da CVM | DFP × ITR (Res. CVM 80); consulta da CVM e RI; dados abertos passo a passo; consolidado × individual; 4º trimestre, 12 meses e versões | ~8,7 min | 16 | v1 | não produzida |
| [10.7](aula-10.7-rentabilidade-e-margens-roe-roic-dupont/roteiro.md) | Rentabilidade e margens: ROE, ROIC e DuPont | as quatro margens; ROE (controladores, PL médio); ROA; NOPAT e ROIC; DuPont; quando o ROE engana | ~9,1 min | 16 | v1 | não produzida |
| [10.8](aula-10.8-endividamento-liquidez-e-capital-de-giro/roteiro.md) | Endividamento, liquidez e capital de giro | dívida líquida e DL/EBITDA; covenants e reclassificação; liquidez corrente, seca e imediata; PMR, PME, PMP, ciclo de caixa e NCG; cobertura de juros | ~9,0 min | 16 | v1 | não produzida |
| [10.9](aula-10.9-qualidade-do-lucro-e-sinais-de-manipulacao/roteiro.md) | Qualidade do lucro e sinais de manipulação | conversão em caixa e accruals; não recorrentes e ajustes; sinais no balanço (risco sacado); sinais em volta dos números; o caso Americanas | ~9,0 min | 16 | v1 | não produzida |

Cada aula tem `roteiro.md`, `banco-de-perguntas.md` (mapa em 7 camadas, objetivos, 16 perguntas, conferência nos dois sentidos) e `diario-do-aluno.md`. Todas têm Aprofundando A1–A5 e Com a IA (IA1, IA2).

## Termos que o módulo introduz

Regime de competência · regime de caixa · caixa das operações · depreciação · amortização ·
vida útil · contas a receber · estoques · fornecedores · adiantamento de clientes ·
reconhecimento de receita · balanço patrimonial · ativo · passivo · patrimônio líquido ·
circulante · não circulante · caixa e equivalentes · imobilizado · intangível · ágio ·
empréstimos e financiamentos · debênture · arrendamento · provisão · capital social · reservas
de lucros · não controladores · DRE · receita bruta e líquida · deduções · CPV · lucro bruto ·
despesas operacionais · equivalência patrimonial · EBIT · EBITDA · EBITDA ajustado ·
resultado financeiro · imposto corrente e diferido · alíquota efetiva · lucro dos
controladores · LPA · análise vertical · CPC 51 · DFC · atividades operacional, de
investimento e de financiamento · método direto e indireto · capex · fluxo de caixa livre ·
JCP · DVA · valor adicionado · DMPL · notas explicativas · covenant · partes relacionadas ·
passivo contingente · eventos subsequentes · relatório do auditor · opinião sem ressalva, com
ressalva, adversa · abstenção de opinião · principais assuntos de auditoria · incerteza sobre
continuidade · segurança razoável · DFP · ITR · revisão especial · consulta de documentos da
CVM · RI · release de resultados · dados abertos · código CVM · ORDEM_EXERC · escala "MIL" ·
consolidado · individual · últimos 12 meses · reapresentação · margens bruta, operacional,
EBITDA e líquida · ROE · ROA · NOPAT · capital investido · ROIC · giro do ativo · alavancagem ·
DuPont · dívida bruta e líquida · caixa líquido · DL/EBITDA · vencimento antecipado · liquidez
corrente, seca e imediata · NCG · PMR · PME · PMP · ciclo de caixa · cobertura de juros ·
qualidade do lucro · conversão em caixa · accruals · item não recorrente · lucro recorrente ·
risco sacado · VPC · folha de sinais.
A definição de cada um está no glossário da aula que o apresenta.

## Decisões do módulo

- 2026-12-15 (**aplicada por recomendação, dono avalia**, GRADE D2): a trilha de análise fundamentalista (AF2, AF3) fica dentro do módulo, como propõe a GRADE, e não num curso à parte.
- 2026-12-15 (**aplicada por recomendação, dono avalia**, GRADE D6): todas as aulas têm "Com a IA" (IA1 o básico; IA2 aprofundando, com os erros típicos da IA nesse nível).
- 2026-12-15 (**aplicada por recomendação, dono avalia**, GRADE D7): sem fonte de especialista, todo "Da prática" do módulo é marcado [análise].
- 2026-12-15: o M10 depende só do M1, como na GRADE; por isso nenhum ponteiro `→` vai para M2–M9 (nem M2–M4, que já existem). Aulas futuras (11.5 FRE, 12.3 ROIC × custo de capital, 12.4 EV/EBITDA, 12.6 WACC, 14.x vieses) aparecem só como menção sem cobrança.
- 2026-12-15: uma empresa como fio condutor (WEG), escolhida por ter dados completos e limpos nos arquivos da CVM (DFP 2025 sem ressalva); os contrapontos (Brava, Americanas) foram escolhidos por mostrar, em documento oficial, o que as aulas ensinam a procurar. Todas são caso de estudo, nunca recomendação.
- 2026-12-15: todos os números de empresa vêm dos dados abertos da CVM (não de sites de terceiros); as contas de indicadores são nossas e estão refeitas na tela.
- 2026-12-15: o M-Score de Beneish e outros modelos estatísticos de detecção ficaram fora da 10.9; só entram sinais que o aluno calcula com as aulas 10.1–10.8.

## Fatos a conferir antes de gravar

| Fato | Aula | Marca |
|---|---|---|
| Alíquota nominal de IRPJ + adicional + CSLL = 34% | 10.3 A4 | [não verificado: página oficial da Receita não aberta; só cópia secundária da IN RFB 1.515/2014] |
| Exceção "salvo dispensa dos credores obtida antes da data do balanço" (CPC 26, itens 73–74) | 10.8 IA2 e teste 1 | [não verificado: o texto do CPC 26 não foi aberto; só a citação no relatório da EY sobre a Brava] |
| Nomes de campos e menus da consulta de documentos da CVM (ENET/RAD) | 10.6 A2 | conferir na tela antes de gravar |
| Réguas de leitura (DL/EBITDA "abaixo de 1x / 1x–3x / acima de 3x"; conversão em caixa; cobertura de juros abaixo de 2x) | 10.8 A1, A5; 10.9 A1 | [análise], sem fonte normativa |
| Res. CVM 237/2025 e CPC 51 a partir de 01/01/2027 | 10.3 A5 | reconferir a vigência antes de gravar |
| Números da WEG, Brava e Americanas | todas | CVM Dados Abertos lidos em 2026-12-15; reconferir se houver reapresentação |
| Selic 13,75%, CDI 13,65% (15/12/2026) | 10.7 §3 | reler antes de gravar |
| Exemplos inventados (Oficina, Padaria, Loja, empresas A e B, contrato de debênture) | 10.1–10.4, 10.7, 10.8, 10.9 | [exemplo], marcados na tela |

## Lacunas

- Não há conteúdo do caderno destinado ao M10; tudo foi escrito do zero a partir de `09` e das fontes primárias.
- Nenhum caso público verificado de manipulação descoberta **por um investidor** a partir dos sinais da 10.9 foi narrado; o caso Americanas mostra os sinais nos números, não quem os usou.
- Os índices do covenant da Brava (definição exata do "EBITDA ajustado" do contrato) não foram lidos; a aula usa a nossa conta e diz que ela é aproximação.
- A comparação de margens e de ROE com pares do mesmo setor (§5 da 10.7) fica como orientação; o módulo não traz uma tabela setorial.
