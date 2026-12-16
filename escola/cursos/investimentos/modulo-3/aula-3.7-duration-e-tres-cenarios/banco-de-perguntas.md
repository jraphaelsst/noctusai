# Banco de perguntas — Aula 3.7 — Duration e o preço em 3 cenários

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula (§5 Da prática, §6 Aprofundando, §7 Com a IA); `→ An` = parte do Aprofundando; `→ IAn` = parte do Com a IA; `→ aula 3.3 A2` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 3.7 da GRADE ("usar a duration como conta de bolso, prever o preço em 3 cenários e medir o custo de desfazer (taxa de compra × resgate)"; cobre C-Pro I 1.7; vem de C-M3 §5.1, §5.2, §5.4), com `08` §2 (M3: checagem "prever o preço do título em 3 cenários") e com as ementas ANBIMA citadas no mapa do caderno: CPA v1.2 item 1.3.3.5.6 (duration × prazo) e C-Pro I v1.2 item 1.7 (precificação, ágio e deságio).

**1. Conceitos**
- duration = tempo médio, em anos, até o dinheiro voltar → §2, A1
- paga tudo no fim: duration = prazo; com cupons: menor; Tesouro Selic: ≈ 0 → §2, A1
- conta de bolso e versão fina → §2, A1
- o preço não cai em linha reta (a conta exagera a queda nos choques grandes) → A1, A3
- taxa de compra × taxa de resgate; recompra diária → A4
- ágio e deságio; o deságio do Tesouro Selic → A4

**2. Números e contas**
- duration ponderada: título de 2 anos, R$ 100 + R$ 1.100, 10% → 1,91 ano → A1
- Δpreço ≈ −D × Δtaxa; versão fina −D ÷ (1 + taxa) × Δtaxa (Prefixado 2031: 12% / 10,8% / real 10,0%) → §2, A1
- caso 2035: Principal 10,8% / 10,1% / real 9,4%; semestral 8,7% / 8,1% / real 7,4% → §3, A2
- 3 cenários: Prefixado de 2 anos a 13% (R$ 783,15; −3,4%; 0%; +1,8%) → A3
- custo de desfazer = PU venda ÷ PU compra − 1; tabela de 14/12/2026; 2045 ≈ 18 ÷ 1,07 × 0,12 ≈ 2% → A4

**3. Como fazer**
- os 3 passos dos cenários (achar a duration; − D × Δ; conferir com a fórmula do PU) → A3, exercício
- calcular o custo de desfazer a partir das duas taxas ou dos dois PUs → A4
- conferir a conta de uma IA → IA1, IA2

**4. Julgamento**
- conta de bolso serve para ordem de grandeza; número exato pela fórmula → A1, A3
- semestral balança menos, não é mais seguro → §3, A2
- prazo do título × chance de precisar sair cedo (custo de desfazer + balanço) → §4, §5
- os cenários como teste de tolerância antes de comprar [análise] → §5

**5. Crenças erradas (e o caso que refuta)**
- "entro e saio do Tesouro longo sem custo" → IPCA+ 2045 −2,07% em 14/12/2026 (A4, A5)
- "a conta de bolso é exata" → Prefixado 2031: 12% × real 10,0% (A1, A5)
- "semestral é mais seguro" → mesmo devedor, −7,4% × −9,4% (A2, A5)
- "taxa de resgate maior é boa para quem vende" (A5)

**6. Casos reais**
- Principal × semestral 2035, 23 → 26/10/2026 → §3, A2
- Prefixado 2031 na eleição, conta fina → A1
- custo de comprar e vender por prazo, 14/12/2026 → A4
- exercício: Prefixado 2031 em 14/12/2026 → exercício

**7. Ligações**
- vem de: aula 2.4 (o prazo aumenta o balanço, → aula 2.4 A2; pós não balança, → aula 2.4 A3), aula 1.2 (dias úteis, → aula 1.2 A2), aula 3.3 (PU do Prefixado, → aula 3.3 A2), aula 3.4 (cupons, → aula 3.4 §2, A1, A3), aula 3.6 (marcação a mercado, → aula 3.6 §2, A1)
- vai para: 3.8 (onde ficam as taxas de compra e de venda na planilha), 3.10 (régua de prazo parecido), 7.6 e 7.13 (cota de FII e juros) — só menção
- confunde-se com: duration × prazo; taxa de compra × de resgate; balançar menos × ser mais seguro

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar o que é a duration e por que ela é o prazo, menor que o prazo ou quase zero, conforme o título (§2, A1)
- **O2** calcular a duration de um título simples com cupom e a variação de preço pela conta de bolso e pela versão fina (A1)
- **O3** prever o preço de um título em 3 cenários e conferir com a fórmula exata (A3)
- **O4** interpretar o caso Principal × semestral e dizer o que ele não prova (§3, A2)
- **O5** diferenciar taxa de compra e de resgate e calcular o custo de desfazer (A4)
- **O6** decidir entre prazos curtos e longos olhando o custo de desfazer e o balanço (§4, §5, A4)
- **O7** refutar as crenças erradas sobre duration, cupom e saída do Tesouro (A5)
- **O8** criticar a conta de uma IA sobre duration e cenários (§7)

## Banco de perguntas

**P1 · O1 · explicar · → §2, A1**
Explique com suas palavras o que é a duration de um título e por que, num Tesouro Prefixado, ela é igual ao prazo até o vencimento.
- *Gabarito:* é o tempo médio, em anos, até o dinheiro voltar, pesado pelo valor de cada pagamento; no Prefixado (LTN) há um só pagamento, no vencimento, com peso de 100%, então a média é o próprio prazo.
- *Erro típico:* "é o prazo de qualquer título" — nos títulos com cupom, a duration é menor que o prazo.

**P2 · O2 · calcular · → A1**
Um título de 2 anos paga R$ 80 no fim do ano 1 e R$ 1.080 no fim do ano 2. A taxa é 8%. Calcule o preço e a duration.
- *Gabarito:* 80 ÷ 1,08 = R$ 74,07; 1.080 ÷ 1,08² = R$ 925,93; preço R$ 1.000. Pesos 7,4% e 92,6%. Duration = 0,074 × 1 + 0,926 × 2 = **1,93 ano**.
- *Erro típico:* dizer "2 anos" porque é o prazo, ou fazer a média simples (1,5 ano) sem pesar pelo valor.

**P3 · O2 · calcular · → §2, A1** *(do caderno, P12 adaptada)*
Um Tesouro Prefixado tem ~6 anos até o vencimento e paga 12%. Pela conta de bolso e pela versão fina, quanto o preço muda se a taxa subir 1,5 ponto?
- *Gabarito:* bolso: −6 × 1,5 = **−9%**; fina: 6 ÷ 1,12 × 1,5 ≈ **−8,0%** (a exata, 1,12⁶ ÷ 1,135⁶ − 1, dá ≈ −7,7%).
- *Erro típico:* achar que "prefixado não muda de preço porque a taxa é fixa" — fixa é a taxa do contrato, não a do mercado.

**P4 · O1 · explicar · → §2, A1**
Por que o Tesouro Selic tem duration quase zero, mesmo vencendo daqui a anos?
- *Gabarito:* a taxa dele se ajusta todo dia à Selic; ele nunca fica preso a uma taxa velha, então quase não balança (é como se renascesse a cada dia). Em 26/10/2026: +0,05%.
- *Erro típico:* "porque ele não tem risco" — o motivo é a taxa pós-fixada, não a ausência de risco.

**P5 · O3 · calcular + decidir · → A3**
Prefixado de 3 anos a 10%. Faça os 3 cenários: a taxa (a) sobe 2 pontos, (b) fica igual, (c) cai 1 ponto. Conta de bolso e fórmula exata.
- *Gabarito:* PU = 1.000 ÷ 1,10³ = R$ 751,31. (a) bolso −6%; exata 1.000 ÷ 1,12³ = R$ 711,78 → **−5,3%**. (b) 0%. (c) bolso +3%; exata 1.000 ÷ 1,09³ = R$ 772,18 → **+2,8%**.
- *Erro típico:* aplicar a variação da taxa direto no preço ("subiu 2 pontos, cai 2%"), esquecendo a duration.

**P6 · O3 · explicar · → A1, A3**
Na sua conta dos 3 cenários, a conta de bolso errou mais no cenário de alta de 2 pontos do que no de queda de 1 ponto. Por quê?
- *Gabarito:* o preço não cai em linha reta: quanto maior o choque, mais a conta linear exagera a queda (cada ponto a mais derruba menos que o anterior); choque pequeno, erro pequeno.
- *Erro típico:* "porque a fórmula do PU está errada" — a fórmula é a exata; a de bolso é a aproximação.

**P7 · O4 · interpretar · → §3, A2** *(do caderno, P13 adaptada)*
Num dia de estresse, um IPCA+ 2040 que paga tudo no fim caiu 11,8%, e um IPCA+ 2040 com juros semestrais caiu 8,9%, com a taxa subindo ~1 ponto nos dois. O que os números dizem?
- *Gabarito:* o semestral tem duration menor (parte do dinheiro volta antes, nos cupons), então balança menos; a troca é IR adiantado e risco de reinvestimento (aula 3.4). O devedor é o mesmo.
- *Erro típico:* "o semestral é mais seguro".

**P8 · O4 · refutar · → A2, A5**
Um colega diz: "vou comprar o IPCA+ com juros semestrais porque ele é mais seguro que o IPCA+ que paga tudo no fim". Responda.
- *Gabarito:* os dois têm o mesmo devedor (o Tesouro Nacional) e a mesma garantia; o semestral só oscila menos por ter duration menor, e em troca adianta IR e obriga a reaplicar cupons.
- *Erro típico:* concordar, confundindo balançar menos com risco de crédito menor.

**P9 · O5 · diferenciar · → A4** *(do caderno, P16 adaptada)*
Qual a diferença entre taxa de compra e taxa de resgate do Tesouro? Qual é maior, e o que isso faz com o preço que você recebe se vender?
- *Gabarito:* compra = a que você recebe se comprar hoje; resgate = a que vale se vender hoje; a de resgate é um pouco maior, então o PU de venda é menor que o de compra.
- *Erro típico:* achar que taxa de resgate maior é bom para quem vende.

**P10 · O5 · calcular · → A4**
Num dia, um título tinha PU de compra R$ 1.512,40 e PU de venda R$ 1.489,70. Quanto custa comprar e vender no mesmo dia?
- *Gabarito:* 1.489,70 ÷ 1.512,40 − 1 = **−1,50%**.
- *Erro típico:* calcular sobre o preço de venda (1.512,40 ÷ 1.489,70 − 1 = +1,52%) e trocar o sinal.

**P11 · O5 · interpretar · → A4** *(do caderno, P15 adaptada)*
Numa mesma data, comprar e vender custava −0,25% num IPCA+ de 3 anos, −0,8% num de 8 anos e −1,9% num de 20 anos, com a diferença entre as taxas quase igual (~0,12 ponto). Por que o custo cresce?
- *Gabarito:* a mesma diferença de taxa pesa mais no preço quanto maior a duration; é a conta de bolso: duration ÷ (1 + taxa) × 0,12.
- *Erro típico:* "o Tesouro cobra uma tarifa maior no título longo".

**P12 · O6 · decidir · → §4, A4, §5**
Você vai aplicar um dinheiro que pode precisar em 1 ano, mas não tem certeza. Opções do mesmo dia: IPCA+ de 2 anos (custo de desfazer −0,25%) ou IPCA+ de 20 anos (−1,9%), com taxas reais parecidas. O que pesa na decisão?
- *Gabarito:* se tiver de sair cedo, o longo já custa ~1,9% só na saída, e ainda balança muito mais com a taxa (duration ~20 anos contra ~2); o curto combina com um prazo incerto de 1 ano.
- *Erro típico:* escolher o longo "porque a taxa é igual e ele trava por mais tempo", ignorando custo de saída e balanço.

**P13 · O7 · refutar · → A4, A5** *(do caderno, pausa do §5 adaptada)*
"Posso entrar e sair do Tesouro IPCA+ 2045 quando quiser, sem custo, porque o Tesouro recompra todo dia." Responda com o caso de 14/12/2026.
- *Gabarito:* a recompra é diária, mas pela taxa de resgate, maior que a de compra; no IPCA+ 2045 isso custava −2,07% no mesmo dia, contra −0,09% no Selic 2031 — a diferença de taxa é a mesma, a duration não.
- *Erro típico:* confundir liquidez no tempo (sair no dia) com liquidez no preço (sair sem perder).

**P14 · O5 · explicar · → A4**
O que é ágio e deságio, e por que o Tesouro Selic "a Selic + 0,11%" tem deságio?
- *Gabarito:* ágio = pagar mais que o valor de face corrigido; deságio = pagar menos. No Selic + 0,11% você paga um pouco menos que o valor corrigido e recebe a Selic cheia sobre ele; esse desconto é o prêmio de 0,11%.
- *Erro típico:* achar que deságio é sinal de problema com o título.

**P15 · O8 · refutar · → §7, IA2**
A IA respondeu: "um Tesouro IPCA+ com juros semestrais de vencimento em 10 anos tem duration de 10 anos, então, se a taxa subir 1 ponto, ele cai exatamente 10%". Aponte os erros.
- *Gabarito:* (1) com cupons, a duration é menor que o prazo; (2) a conta de bolso é aproximação, não "exatamente"; a versão fina divide por (1 + taxa) e, mesmo assim, o preço não cai em linha reta.
- *Erro típico:* corrigir só um dos dois erros.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1, P4 · O2: P2, P3 · O3: P5, P6 · O4: P7, P8 · O5: P9, P10, P11, P14 · O6: P12 · O7: P13, P8 · O8: P15.
- **Toda pergunta aponta seção que existe e ensina aquilo:** definição e casos-limite em §2 e A1 (Selic ≈ 0 em §2; +0,05% vem da aula 2.4 §3 e é retomado em §2); duration ponderada e versão fina em A1; método dos cenários e conferência pela fórmula em A3 (fórmula do PU da aula 3.3 A2); caso 2035 em §3 e A2; compra × resgate, custo de desfazer, ágio/deságio em A4; crenças em A5; decisão por prazo em §4, §5 e A4; erros da IA em IA1 e IA2.
- **Todo item do mapa tem seção:** sim.
- **Releitura como aluno:** P2 usa a mesma montagem do exemplo de A1 com outros números; P3 e P5 só exigem a conta de bolso, a fina (A1) e a fórmula do PU (aula 3.3 A2); P12 exige o custo de desfazer (A4) e o balanço por duration (§2).
- **Contagem por tipo:** explicar 4 (P1, P4, P6, P14) · calcular 4 (P2, P3, P5, P10) · achar 0 · diferenciar 1 (P9) · decidir 1 (P12; P5 também decide) · refutar 3 (P8, P13, P15) · interpretar 2 (P7, P11). **Total: 15.** Sem pergunta de "achar": onde ficam as taxas de compra e venda é ensinado na aula 3.8; aqui o "como fazer" é o método dos cenários e a conta do custo (exercício).

## Revisão

- **2026-12-15 (v1):** primeira versão no formato aula. Reescrita do caderno C-M3 §5.1, §5.2, §5.4 (banco antigo P12, P13, P15, P16, pausa do §5 e Checagem 3 adaptados com números novos). Mapa em 7 camadas; objetivos O1–O8; banco de 15 perguntas. Seções no formato novo do dono (§5 Da prática, §6 Aprofundando, §7 Com a IA). Fatos novos: recompra diária e horário de resgate (B3, Informações técnicas, lido 2026-12-15). Contas da duration ponderada e dos cenários: [conta nossa].
