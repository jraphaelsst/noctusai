# Banco de perguntas — Aula 3.2 — Rendimento líquido: IR, IOF e custódia

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula (§5 Da prática, §6 Aprofundando, §7 Com a IA); `→ An` = parte da seção "Aprofundando"; `→ IA1/IA2` = partes do "Com a IA"; `→ aula 1.4 An` = aula anterior (nas aulas dos módulos 0–2, o Aprofundando é o §5). Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 3.2 da GRADE ("calcular o rendimento líquido com a tabela regressiva, IOF e taxa de custódia"; cobre CPA 2, C-Pro I 1.7; conteúdo C-M3 §2, §2.1), com `08` §2 (M3: "rendimento líquido") e com os itens ANBIMA CPA 1.3.3.4 (bruta × líquida) e 2.1.1.1.11–12 (tributação, IOF).

**1. Conceitos**
- IR sobre o ganho, no resgate; tabela regressiva → §2
- rendimento líquido; CDI líquido como régua → §2, §3
- IOF: só nos primeiros 30 dias, sobre o rendimento → A1
- dias corridos na contagem → A1
- IR cobrado uma vez sobre o ganho total → A2
- custódia: sobre o valor dos títulos, provisionada diariamente, descontada na venda/vencimento/cupom; isenção do Tesouro Selic sobre o excedente de R$ 10 mil → A3
- IR a cada cupom → A4
- isento × tributado: equivalente bruto → A4
- IR sobre a parte que só repôs a inflação → §2 (aplica a aula 1.4 A4)

**2. Números e contas**
- tabela 22,5 / 20 / 17,5 / 15 → §2, A1
- CDI líquido: 13,65 × 0,85 = 11,60%; 6 meses 10,58%; 1 ano 11,26% → §2, §3
- Tesouro Selic ≈ (13,65 + 0,11 − 0,20) × 0,85 ≈ 11,5% [análise] → §3, A3
- IOF: dia 1 96%, 10 66%, 15 50%, 20 33%, 29 3%, 30 0%; R$ 40 → R$ 26,40 / 13,20 / 0 → A1
- conta exata 2 anos: 29,16% → 24,79% → 11,71% → A2
- custódia: R$ 8 mil → 0; R$ 30 mil Selic → R$ 40; R$ 30 mil IPCA+ → R$ 60 → A3
- equivalente bruto: 12 ÷ 0,85 = 14,1%; 10,5 ÷ 0,85 = 12,35%; ÷ 0,775 = 13,55% → A4

**3. Como fazer**
- escolher a faixa contando os dias → A1
- conta exata na planilha (três células) → A2, exercício
- conferir a custódia vigente na página de tarifas da B3 → A3

**4. Julgamento**
- aproximação basta para comparar; exata para saber o valor → A2
- liquidez × imposto: não ficar num investimento só pelo imposto → §4
- comparar no prazo em que de fato vai sair [análise] → §5
- isento só é melhor se o número for maior → A4, A5

**5. Crenças erradas (e o que refuta)**
- "paga sempre 15%" → tabela (A5)
- "IR sobre o valor aplicado" → sobre o ganho (A5)
- "isento é sempre melhor" → equivalente bruto (A4, A5)
- "taxa × 0,85 é exato" → A2
- "IOF em qualquer resgate" → só até o dia 29 (A1, A5)

**6. Casos reais**
- CDB 100% do CDI e Tesouro Selic com as taxas de dez/2026, por prazo → §3

**7. Ligações**
- vem de: aula 0.4 A3 (tabela, IOF), aula 1.2 (taxas equivalentes, → aula 1.2 §2, A1), aula 1.4 A4 (IR come a inflação), aula 2.3 A2 (% do CDI), aula 2.5 A3 (prometida, líquida, real), aula 3.1 A1 (cupom como peça do título)
- vai para: 3.3 (custos do Tesouro), 3.4 (cupom), 3.9 (LCI/LCA), 3.10 (CDI líquido como régua), módulo 6 (isenção do FII)
- confunde-se com: alíquota × taxa; ganho × valor aplicado; isento × bruto
- fora de propósito: base de cálculo do IR depois do IOF (não verificada com fonte primária; a aula não faz a conta combinada)

## Objetivos

Ao final, o aluno consegue…
- **O1** calcular o rendimento líquido aproximado escolhendo a faixa da tabela (§2, A1)
- **O2** calcular o IOF de um resgate antes de 30 dias (A1)
- **O3** explicar e fazer a conta exata pelo ganho total (A2)
- **O4** calcular a custódia do Tesouro, com a isenção do Selic (A3)
- **O5** comparar isento com tributado pelo equivalente bruto (A4)
- **O6** decidir considerando prazo, imposto e liquidez (§3, §4, §5)
- **O7** refutar as crenças erradas e criticar a conta de uma IA (A5, §7)

## Banco de perguntas

**P1 · O1 · calcular · → §2, A1** *(do caderno, P2 adaptada; era a pausa do §2)*
CDB de 108% do CDI, com o CDI a 11,5%, resgatado após 420 dias. Qual a alíquota? Rendimento líquido aproximado ao ano?
- *Gabarito:* 108% × 11,5% = 12,42% bruto; 420 dias → **17,5%**; 12,42 × 0,825 ≈ **10,25%**.
- *Erro típico:* usar 15% "porque renda fixa paga 15%"; o 15% só vale acima de 720 dias.

**P2 · O1 · calcular · → §2, §3**
Com o CDI a 12,4%, qual o CDI líquido de quem fica mais de dois anos? E de quem sai em 200 dias?
- *Gabarito:* 12,4 × 0,85 = **10,54%**; 200 dias → 20%: 12,4 × 0,80 = **9,92%**.
- *Erro típico:* errar a faixa de 200 dias (é 181 a 360: 20%).

**P3 · O2 · calcular · → A1**
O rendimento de uma aplicação chegou a R$ 60. Quanto o IOF leva se você resgatar no dia 5, no dia 15 e no dia 30?
- *Gabarito:* dia 5: 83% × 60 = **R$ 49,80**; dia 15: 50% → **R$ 30**; dia 30: **R$ 0**.
- *Erro típico:* aplicar o IOF sobre o valor aplicado, não sobre o rendimento.

**P4 · O2 · achar · → A1**
Em que norma está a tabela do IOF de resgate da renda fixa, e o que ela mostra?
- *Gabarito:* Decreto 6.306/2007, art. 32 e Anexo: o percentual do rendimento que o IOF leva em cada dia, de 96% no 1º a 0% no 30º.
- *Erro típico:* "na Lei 11.033" (essa tem a tabela do IR).

**P5 · O3 · explicar · → A2** *(do caderno, P4 adaptada)*
Por que "taxa × 0,85" subestima um pouco o rendimento líquido anual de uma aplicação de 4 anos?
- *Gabarito:* o IR é cobrado uma vez, no fim, sobre o ganho total; enquanto isso os juros compostos crescem sobre um dinheiro ainda não tributado.
- *Erro típico:* "porque a alíquota cai com o tempo" — a alíquota já é 15% nos dois casos.

**P6 · O3 · calcular · → A2**
Faça a conta exata do rendimento líquido ao ano para 3 anos a 12% ao ano, com IR de 15%. Compare com a conta de bolso.
- *Gabarito:* 1,12³ − 1 = 40,49%; × 0,85 = 34,42%; 1,3442^(1/3) − 1 ≈ **10,36%** ao ano; bolso: 12 × 0,85 = 10,20%.
- *Erro típico:* tirar 15% ano a ano e chegar nos mesmos 10,20%.

**P7 · O4 · calcular · → A3**
Quanto se paga de custódia por ano com: (a) R$ 9.500 no Tesouro Selic; (b) R$ 45.000 no Tesouro Selic; (c) R$ 45.000 num Tesouro Prefixado?
- *Gabarito:* (a) **R$ 0**; (b) 0,20% × 35.000 = **R$ 70**; (c) 0,20% × 45.000 = **R$ 90**.
- *Erro típico:* em (b), cobrar sobre os R$ 45.000 inteiros (R$ 90).

**P8 · O4 · explicar · → A3**
A custódia é calculada todo dia. Ela sai da sua conta todo dia? Quando ela é descontada?
- *Gabarito:* não; é provisionada diariamente e descontada na venda, no vencimento ou de cada cupom.
- *Erro típico:* "é debitada todo mês da conta corrente".

**P9 · O5 · calcular · → A4**
Um investimento isento rende 9,9% ao ano. Qual o equivalente bruto contra um tributado de mais de 2 anos? E contra um de 8 meses?
- *Gabarito:* 9,9 ÷ 0,85 = **11,65%**; 8 meses (~240 dias) → 20%: 9,9 ÷ 0,80 = **12,38%**.
- *Erro típico:* multiplicar por 0,85 em vez de dividir.

**P10 · O5 · decidir · → A4, A5**
Isento a 9% ou CDB de 11,2% (mais de 2 anos), mesmo emissor e liquidez. Qual rende mais no bolso?
- *Gabarito:* CDB líquido: 11,2 × 0,85 = **9,52%** > 9%; o CDB rende mais. (Equivalente bruto do isento: 9 ÷ 0,85 = 10,59% < 11,2%.)
- *Erro típico:* escolher o isento "porque não paga imposto".

**P11 · O5 · explicar · → A4**
Por que um título com juros semestrais "adianta" imposto de renda? Que alíquota paga um cupom que cai 4 meses depois da compra?
- *Gabarito:* cada cupom paga IR na hora, com a alíquota do tempo desde a compra; 4 meses (< 180 dias) → **22,5%**.
- *Erro típico:* "o IR só é cobrado no vencimento".

**P12 · O6 · decidir · → §3, §4, §5**
Você vai precisar de um dinheiro em 9 meses. Uma oferta anuncia "rende 11,5% líquido", calculado para quem fica 3 anos. Que número você usa para comparar, e por quê?
- *Gabarito:* o líquido do **seu** prazo: 9 meses (~270 dias) cai na faixa de 20%, não de 15%; o anúncio usa outro prazo. Recalcular pela taxa bruta.
- *Erro típico:* aceitar o líquido do anúncio.

**P13 · O7 · refutar · → A5, §2**
"Apliquei R$ 20.000 e resgatei R$ 21.000 depois de 3 anos; paguei 15% de IR sobre R$ 21.000." Corrija.
- *Gabarito:* o IR incide sobre o **ganho**, R$ 1.000: 15% = R$ 150, não R$ 3.150.
- *Erro típico:* aceitar a base de R$ 21.000.

**P14 · O7 · refutar · → §2; aula 1.4 A4**
"Meu CDB rendeu 12% e a inflação foi 5%; como o IR é de 15%, meu ganho real líquido é (12 − 5) × 0,85 = 5,95%." O que está errado?
- *Gabarito:* o IR incide sobre todo o ganho nominal, inclusive a parte que repôs a inflação: líquido 12 × 0,85 = 10,2%; real 1,102 ÷ 1,05 − 1 = **4,95%**.
- *Erro típico:* tirar o imposto só do ganho real.

**P15 · O7 · refutar · → §7 (IA2)**
A IA calculou: "R$ 18.000 no Tesouro Selic pagam R$ 36 de custódia por ano". Corrija.
- *Gabarito:* no Tesouro Selic, só o excedente de R$ 10.000 paga: 0,20% × 8.000 = **R$ 16**.
- *Erro típico:* aceitar os R$ 36.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1, P2 · O2: P3, P4 · O3: P5, P6 · O4: P7, P8 · O5: P9, P10, P11 · O6: P12 · O7: P13, P14, P15.
- **Toda pergunta aponta seção que existe e ensina aquilo:** tabela e conta de bolso em §2; prazos em §3; liquidez × imposto em §4; prazo de saída em §5; dias corridos e IOF (com a norma) em A1; conta exata em A2; custódia em A3; cupom e equivalente bruto em A4; crenças em A5; erros da IA em §7. P14 usa a regra do §2 e a fórmula da aula 1.4 A1/A4.
- **Todo item do mapa tem seção:** sim.
- **Contagem por tipo:** explicar 3 · calcular 6 · achar 1 · diferenciar 0 · decidir 2 · refutar 3 · interpretar 0. **Total: 15.** Sem "diferenciar" e "interpretar" isolados: a diferença isento × tributado é cobrada como decisão (P10) e a leitura da tabela do IOF como achar/calcular (P3, P4); a tabela real do caso (§3) é cobrada em P2/P12.
- **Do caderno:** P2 (→ P1), P4 (→ P5), pausa do §2 (→ P1).

## Revisão

- **2026-12-15 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O7; banco de 15 perguntas. Fatos novos lidos em 2026-12-15: Decreto 6.306/2007, art. 32 e Anexo (IOF); B3, Tarifas de Tesouro Direto (custódia, isenção do Selic sobre o excedente, quando é descontada). Do caderno: §2, §2.1, pausa do §2, P2, P4. Não usado: a base do IR depois do IOF ([não verificado]; não encontrada a página primária da IN RFB 1.585/2015 com o artigo).
