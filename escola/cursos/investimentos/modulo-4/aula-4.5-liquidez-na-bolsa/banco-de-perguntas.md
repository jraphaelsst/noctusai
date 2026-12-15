# Banco de perguntas — Aula 4.5 — Liquidez na bolsa: o preço da tela não é o preço de saída

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" (§6); `→ IA1`/`→ IA2` = partes do "Com a IA" (§7); `→ aula 2.5 An` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 4.5 da GRADE ("medir a liquidez de um ativo (volume, spread) e refutar 'na bolsa vendo na hora pelo preço da tela'"; cobre C-Pro I 1.12; vem de C-M6 §7, liquidez e crença errada, e C-M8 §6), com o *Guia CVM Como funciona a bolsa* (2020: risco de liquidez, leilões, circuit breaker) e com a notícia da B3 sobre o circuit breaker (18/03/2020). Traz do caderno M8 §6 o volume médio diário, a régua [análise], o "onde" e a pergunta B6 (aqui P4). A crença "grande e líquido = sólido" e a B15 do caderno ficam na aula 8.8; aqui só a menção (A5).

**1. Conceitos**
- liquidez na bolsa: volume, negócios, spread, profundidade → §2
- liquidez no tempo × no preço num dia de pânico → §3 (→ aula 2.5 A1)
- valor de saída × patrimônio da tela → §1, A2, A5
- leilão de um ativo; circuit breaker → A4

**2. Números e contas**
- volume médio diário = Σ volume ÷ N (20 a 60 pregões) → A1
- régua: venda ÷ volume médio diário [análise] → A2, §5
- valor de saída pelo livro (subir o livro, → aula 4.4 A1) → A2
- circuit breaker: −10% (30 min), −15% (1 h), −20% (a critério) → A4

**3. Como fazer**
- achar volume e negócios: home broker, site da B3, COTAHIST → A3
- planejar uma saída aos poucos → A2

**4. Julgamento**
- não há liquidez mínima oficial; "R$ 1 mi/dia" é costume; critério é decisão do investidor (D8) → A5
- um dia atípico engana → A1
- ativo pouco líquido cobra na saída → §4

**5. Crenças erradas (e o caso que refuta)**
- "vendo na hora pelo preço da tela" → livro da abertura: −7,3% (§1, A2, A5)
- "volume alto hoje = líquido" → 26/10/2026, 3,7× o normal (A1, A5)
- "líquido = sólido" → menção, ensino em 8.8 (A5)
- "o patrimônio da tela é o que tenho" (A5)

**6. Casos reais**
- 26/10/2026: IFIX −5,68%, nenhum dos 97 fundos sobe, volume do MXRF11 3,7× o normal → §3
- março de 2020: seis circuit breakers em oito pregões → A4

**7. Ligações**
- vem de: aula 2.5 (liquidez no tempo e no preço; → aula 2.5 A1), aula 2.6 (risco de liquidez; → aula 2.6 A3), aula 4.3 (volume, livro, spread; → aula 4.3 A1, A2, A3), aula 4.4 (subir o livro; → aula 4.4 A1)
- vai para: 5.4 (fundo fechado: só se sai vendendo), 8.8 (pergunta 6 do checklist: dá para entrar e sair?), 14 (pânico e vieses)
- confunde-se com: liquidez × solidez; volume de um dia × média

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar os quatro sinais de liquidez e por que "está na bolsa" não é "tem liquidez" (§2)
- **O2** calcular o volume médio diário e a régua venda ÷ volume (A1, A2)
- **O3** encontrar volume e negócios de um ativo (A3)
- **O4** explicar leilão e circuit breaker e o efeito na saída (A4)
- **O5** decidir como sair de uma posição grande num ativo pouco líquido (A2, §5)
- **O6** refutar as crenças erradas sobre liquidez com casos (§3, A5)
- **O7** conferir um diagnóstico de liquidez feito por uma IA (§7)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Cite os quatro sinais de liquidez de um ativo na bolsa e diga como cada um aparece num ativo pouco líquido.
- *Gabarito:* volume financeiro (baixo), número de negócios (poucos), spread (largo), profundidade do livro (rasa).
- *Erro típico:* citar só o preço ou a variação.

**P2 · O1 · interpretar · → §3**
Num dia, um índice de fundos cai 4% e o volume de um fundo vai a 3 vezes o normal. O que isso diz sobre a liquidez desse fundo naquele dia?
- *Gabarito:* havia compradores (liquidez no tempo), mas a preço menor (sem liquidez no preço): muita gente vendendo empurrou o preço para baixo.
- *Erro típico:* "o volume alto mostra que estava tudo bem".

**P3 · O2 · calcular · → A1**
Em quatro pregões, um fundo negociou R$ 2,4 mi, R$ 3,0 mi, R$ 2,6 mi e R$ 2,0 mi. Qual o volume médio diário? Por que quatro pregões são pouco?
- *Gabarito:* 10,0 ÷ 4 = **R$ 2,5 mi/dia**. Poucos dias deixam um dia atípico distorcer; use 20 a 60.
- *Erro típico:* usar só o último dia.

**P4 · O2 · calcular · → A1, A2** *(do caderno M8, B6)*
Em quatro pregões, um fundo negociou R$ 600 mil, R$ 350 mil, R$ 1,2 mi e R$ 250 mil. Qual o volume médio diário? Se você quiser vender R$ 400 mil, o que espera?
- *Gabarito:* 2,4 mi ÷ 4 = **R$ 600 mil/dia**. Vender R$ 400 mil = 2/3 do volume de um dia: provável pressão no preço; melhor vender aos poucos.
- *Erro típico:* usar só o pregão de R$ 1,2 mi ("é líquido"): um dia atípico não é a média.

**P5 · O2 · calcular · → A2**
Você quer vender R$ 120 mil sem passar de 10% do volume diário de um fundo que negocia, em média, R$ 300 mil por dia. Quantos pregões leva, no mínimo?
- *Gabarito:* 10% de 300 mil = R$ 30 mil por dia; 120 ÷ 30 = **4 pregões**.
- *Erro típico:* "um dia, porque 120 mil é menos que 300 mil".

**P6 · O2 · calcular · → A2**
A tela diz que suas 1.000 cotas valem R$ 30.000 (último a R$ 30,00). O livro de compra: "R$ 29,90 · 300", "R$ 29,60 · 400", "R$ 28,80 · 600". Qual o valor de saída vendendo tudo a mercado agora?
- *Gabarito:* 300 × 29,90 + 400 × 29,60 + 300 × 28,80 = 8.970 + 11.840 + 8.640 = **R$ 29.450** (≈ −1,8% contra a tela).
- *Erro típico:* responder R$ 30.000.

**P7 · O3 · achar · → A3**
Onde você acha o volume e o número de negócios de 40 pregões de um fundo?
- *Gabarito:* no histórico do home broker; no site da B3; ou no arquivo oficial de cotações históricas da B3 (COTAHIST), uma linha por dia.
- *Erro típico:* "no relatório gerencial do fundo" (que não traz o volume diário da bolsa).

**P8 · O4 · explicar · → A4**
O que é o circuit breaker e quais os três estágios?
- *Gabarito:* parada de toda a bolsa: Ibovespa −10% → 30 min; depois −15% → 1 h; depois −20% → a B3 pode suspender pelo prazo que definir (não acionado na última meia hora).
- *Erro típico:* confundir com o leilão de um ativo.

**P9 · O4 · diferenciar · → A4**
Qual a diferença entre o leilão de um ativo e o circuit breaker?
- *Gabarito:* o leilão suspende um ativo específico quando preço ou quantidade fogem dos parâmetros; o circuit breaker pára a bolsa inteira por queda do Ibovespa.
- *Erro típico:* "são a mesma coisa".

**P10 · O5 · decidir · → A2, §5**
Você tem R$ 250 mil num fundo que negocia R$ 180 mil por dia e precisa sair em um mês. Como faz?
- *Gabarito:* é mais de um dia inteiro de volume; vender aos poucos, ao longo de vários pregões (ex.: até 10%–20% do volume por dia), com ordens limitadas; começar cedo.
- *Erro típico:* vender tudo a mercado no último dia.

**P11 · O5 · decidir · → §4, A5**
Dois fundos parecidos: A negocia R$ 3 mi/dia; B, R$ 150 mil/dia, mas paga um pouco mais. Você vai investir R$ 80 mil e talvez precise do dinheiro em um ano. O que pesa na escolha?
- *Gabarito:* em B, R$ 80 mil são mais de metade de um dia de volume: a saída é cara e lenta; o rendimento a mais precisa compensar esse custo e o risco de precisar sair num dia ruim. O critério de liquidez é seu (piso fixo ou régua).
- *Erro típico:* olhar só o rendimento.

**P12 · O6 · refutar · → A5, §1**
"Na bolsa eu vendo na hora pelo preço da tela." Responda com uma conta.
- *Gabarito:* a tela é o último negócio; vender a quantidade que você tem depende do livro. Ex.: 2.000 cotas num livro raso saem a ≈ R$ 46,35 contra R$ 50 na tela (−7,3%).
- *Erro típico:* aceitar a frase para ativos "conhecidos".

**P13 · O6 · refutar · → A5**
"O mercado exige liquidez mínima de R$ 1 milhão por dia; abaixo disso, o fundo é irregular." Responda.
- *Gabarito:* não existe norma da CVM ou da B3 que fixe liquidez mínima; o R$ 1 mi é costume sem fonte primária. Fundo com pouca liquidez não é irregular; só é mais caro de sair.
- *Erro típico:* tratar o costume como regra.

**P14 · O6 · refutar · → A5, §3**
"Esse fundo é muito líquido, então é um investimento sólido." Responda.
- *Gabarito:* liquidez diz se dá para sair, não a qualidade do que está dentro; um fundo muito negociado também cai (26/10/2026). A solidez tem módulo próprio.
- *Erro típico:* "se tanta gente negocia, alguém já analisou".

**P15 · O7 · refutar · → IA1, A5**
Uma IA responde: "o fundo tem liquidez adequada porque supera o mínimo exigido de R$ 1 milhão por dia". O que você corrige?
- *Gabarito:* não há mínimo exigido; o R$ 1 mi é costume. E faltou comparar com o tamanho da sua venda e olhar spread e profundidade.
- *Erro típico:* aceitar o número como regra.

**P16 · O7 · refutar · → IA2**
Você pergunta a uma IA "qual a liquidez do fundo X hoje?" sem dar dados, e ela responde com volume e spread exatos. O que você faz?
- *Gabarito:* desconfia: sem acesso aos dados do dia, ela pode ter inventado; peça a fonte ou dê os dados (home broker, B3) e peça a conta.
- *Erro típico:* usar os números sem conferir.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1, P2 · O2: P3, P4, P5, P6 · O3: P7 · O4: P8, P9 · O5: P10, P11 · O6: P12, P13, P14 · O7: P15, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** valor de saída em §1; quatro sinais em §2; dia de pânico em §3; custo da saída em §4; régua em §5; volume médio e 20–60 pregões em A1; régua, plano de saída e valor pelo livro em A2 (a conta de subir o livro vem da aula 4.4 A1); onde achar em A3; leilão e circuit breaker em A4; sem mínimo oficial e crenças em A5; IA1 (R$ 1 mi não é regra); IA2 (dados inventados). A P10 usa "10%–20% do volume" como exemplo da régua de A2 e a ordem limitada da aula 4.4.
- **Todo item do mapa tem seção:** sim. O Aprofundando não usa nada que só o "Com a IA" apresenta (o "10% do volume" do IA2 é aplicação da régua de A2).
- **Contagem por tipo:** explicar 2 · calcular 4 · achar 1 · diferenciar 1 · decidir 2 · refutar 5 · interpretar 1. **Total: 16.**

## Revisão

- **2026-12-15 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O7; banco de 16 perguntas (P4 = B6 do caderno M8). Fatos conferidos com a página aberta (lidos 2026-12-15): Guia CVM *Como funciona a bolsa* (2020), notícia da B3 sobre circuit breaker (18/03/2020). Contagem de seis circuit breakers em março de 2020: imprensa (Money Times), via busca. Lacuna L3 da GRADE mantida e dita na aula.
