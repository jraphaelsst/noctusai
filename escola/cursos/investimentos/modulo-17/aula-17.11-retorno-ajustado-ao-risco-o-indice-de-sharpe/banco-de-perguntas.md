# Banco de perguntas — Aula 17.11 — Retorno ajustado ao risco: o índice de Sharpe

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" (§6); `→ IA1`/`→ IA2` = partes do "Com a IA" (§7); `→ aula 2.7 A1` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 17.11 da GRADE ("calcular o Sharpe e comparar duas carteiras com o mesmo benchmark"; C-Pro I 4 · CFA IF; era a v0 15.6), com Sharpe (1994; a medida de 1966), com o CFA IPS (2010, seção 4b) e com as aulas 2.7, 3.6, 3.10, 17.4, 17.5 e 17.10.

**1. Conceitos**
- Sharpe = prêmio sobre a taxa livre ÷ balanço do prêmio → §2
- taxa livre de risco em reais: o CDI → §2
- leitura: positivo, perto de zero, negativo → §2, §3
- Sortino, índice de informação, perda máxima (só reconhecer) → A4

**2. Números e contas**
- excesso mês a mês, média, desvio amostral do excesso, × √12 → A1; aula 2.7 A1, A3
- a conta na planilha → A1; aula 2.7 A2
- os cinco Sharpes da carteira histórica → §3
- o mesmo cálculo em duas metades do período → A2

**3. Como fazer**
- onde achar os dados (preço de fim de mês; SGS 4391) → A1
- montar a comparação válida: período, taxa, frequência → §5, A2

**4. Julgamento**
- Sharpe depende do período (Sharpe, 1994) → A2
- série curta, pior mês, ativo sem marcação, imposto dos dois lados → A3
- o Sharpe não vê a correlação: ativo de Sharpe ruim pode ser boa peça → A3; aula 17.5 A2
- Sharpe é filtro, não decisão → §4

**5. Crenças erradas (e o caso que refuta)**
- "Sharpe alto = vai render mais" → A5 (C1: 1,53 → −0,79)
- "Sharpe negativo = ruim para a carteira" → A3, A5 (IVVB11 na C2)
- "um ano basta" → A2, A5
- "dá para comparar Sharpes de dois sites" → A2, A5

**6. Casos reais**
- carteira histórica fev/2025–nov/2026: BOVA11 0,44 · C1 0,15 · C2 −0,10 · IVVB11 −0,29 · XFIX11 −0,38 → §3
- 2025 × 2026: C1 1,53 → −0,79; XFIX11 1,44 → −2,88 → A2
- perda máxima (out/2026): BOVA11 −10,7%, C1 −2,3% → A3, A4

**7. Ligações**
- vem de: 2.7 (desvio padrão), 17.4 (retorno da carteira), 17.5 (correlação), 17.10 (benchmark), 3.10 (líquido com líquido), 3.6 (marcação)
- vai para: 17.12 em diante (composições por finalidade)
- confunde-se com: retorno puro; diferença para o benchmark (índice de informação)

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar o que o Sharpe mede e ler o sinal (§2, §3)
- **O2** calcular o Sharpe a partir de séries mensais, à mão e na planilha (A1)
- **O3** montar uma comparação válida entre duas carteiras (§5, A2)
- **O4** criticar um Sharpe pelo que ele esconde (A3)
- **O5** diferenciar Sharpe de Sortino, índice de informação e perda máxima (A4)
- **O6** refutar as crenças erradas e conferir a conta feita por uma IA (A5, §7)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique com suas palavras o que está em cima e o que está embaixo da fração do Sharpe, e por que a taxa de referência, em reais, costuma ser o CDI.
- *Gabarito:* em cima, o prêmio: o retorno acima da taxa livre de risco; embaixo, o balanço (desvio padrão) desse prêmio. Responde "quanto prêmio por ponto de balanço". O CDI é a referência de risco quase zero de quem conta em reais.
- *Erro típico:* pôr o retorno total em cima, sem tirar a taxa livre.

**P2 · O2 · calcular · → A1**
Quatro meses: carteira +3%, 0%, +1%, +2%; CDI +1% em todos. Calcule o Sharpe mensal e o anual.
- *Gabarito:* excessos +2, −1, 0, +1 → média 0,5; desvios +1,5, −1,5, −0,5, +0,5 → quadrados 2,25 + 2,25 + 0,25 + 0,25 = 5 ÷ 3 = 1,667 → desvio ≈ 1,29. Sharpe mensal ≈ 0,5 ÷ 1,29 ≈ **0,39**; anual ≈ 0,39 × 3,46 ≈ **1,34**.
- *Erro típico:* dividir por n (4) e não por n − 1, ou multiplicar o mensal por 12.

**P3 · O2 · calcular · → A1**
Uma carteira teve, em 24 meses, excesso médio de +0,20 ponto por mês sobre o CDI e desvio padrão do excesso de 2,0 pontos por mês. Qual o Sharpe anual?
- *Gabarito:* 0,20 ÷ 2,0 = 0,10 ao mês; × √12 ≈ 3,46 → **≈ 0,35**.
- *Erro típico:* anualizar a média × 12 e o desvio × 12 (o que daria 0,10, sem anualizar de fato).

**P4 · O2 · achar · → A1**
Você quer calcular o Sharpe de uma carteira de fundos listados e do CDI nos últimos 18 meses. Onde pega cada dado e que fórmula escreve na planilha?
- *Gabarito:* preços de fim de mês dos ativos (histórico da B3 ou da corretora, módulo 4) → retornos mensais; CDI mensal no SGS do Banco Central, série 4391. Fórmula: excesso = carteira − CDI; =MÉDIA(excessos)/DESVPAD.A(excessos)*RAIZ(12).
- *Erro típico:* usar o CDI anual (13,65%) contra retornos mensais.

**P5 · O3 · decidir · → A2**
A corretora mostra o fundo A com Sharpe 0,9 (jan/2022–dez/2024) e o fundo B com Sharpe 0,6 (jan/2024–dez/2026). Você conclui que A é melhor?
- *Gabarito:* não: períodos diferentes, e o Sharpe depende do período (Sharpe, 1994). Recalcule os dois no mesmo período, com a mesma taxa e frequência, antes de comparar.
- *Erro típico:* aceitar porque "0,9 > 0,6".

**P6 · O3 · diferenciar · → §2, A2; aula 17.10 A1**
Diferencie "comparar a carteira com o benchmark" de "comparar duas carteiras pelo Sharpe". Dê um exemplo de cada.
- *Gabarito:* contra o benchmark: quanto a carteira rendeu a mais ou a menos que a referência da finalidade (ex.: carteira de renda com FII × IFIX ou CDI líquido, aula 17.10). Pelo Sharpe: quanto prêmio sobre a taxa livre cada ponto de balanço pagou, para duas carteiras no mesmo período (ex.: C1 0,15 × C2 −0,10).
- *Erro típico:* achar que Sharpe e "bater o benchmark" são a mesma pergunta.

**P7 · O3 · interpretar · → A2**
Uma carteira teve Sharpe 1,4 de fevereiro a dezembro de 2025 e −0,7 de janeiro a novembro de 2026. O que esses números dizem e o que não dizem?
- *Gabarito:* dizem que, em 2025, o prêmio sobre o CDI pagou bem o balanço e, em 2026, a carteira ficou abaixo do CDI; não dizem qual será o próximo, e mostram que um período curto pode inverter a conclusão. Quanto mais longa a série, melhor (e ainda assim é passado).
- *Erro típico:* tirar a média dos dois Sharpes e chamar de "Sharpe do período".

**P8 · O4 · interpretar · → A3**
Um título de crédito privado levado "na curva" aparece no extrato com retorno de 1,1% todo mês, e o seu Sharpe sai enorme. O que pode estar escondido?
- *Gabarito:* sem preço de mercado, o balanço não aparece: a marcação a mercado (aula 3.6) e o risco de crédito existem, mas o desvio padrão quase zero não os mostra; o Sharpe alto vem de um denominador que não mede o risco real.
- *Erro típico:* concluir que o título é "o melhor ativo da carteira".

**P9 · O4 · calcular · → A3**
Um fundo isento rendeu, em média, 0,95% ao mês; o CDI, 1,10% ao mês. Pelo CDI bruto o excesso médio é negativo. Com a simplificação de A3 (CDI × 0,85), qual o excesso médio? O que isso ensina?
- *Gabarito:* CDI × 0,85 = 0,935% → excesso = 0,95 − 0,935 = **+0,015 ponto por mês** (antes −0,15). Ensina que comparar isento com bruto prejudica o isento; o sinal pode até mudar. Diga sempre qual taxa usou (líquido com líquido, aula 3.10 A3).
- *Erro típico:* aplicar os 15% sobre o fundo isento também.

**P10 · O4 · decidir · → A3; aula 17.5 A2**
O ativo K tem Sharpe −0,2 sozinho. Entrando com 15% na sua carteira, ele reduz o desvio padrão dela de 6% para 4,5% ao ano e quase não muda o retorno. Você o descarta?
- *Gabarito:* não pelo Sharpe isolado: o Sharpe não leva em conta a correlação; se o ativo anda contra o resto, melhora a carteira (menos balanço pelo mesmo retorno). Avalie o Sharpe da carteira com e sem ele, no mesmo período.
- *Erro típico:* "Sharpe negativo, fora".

**P11 · O4 · explicar · → A3; aula 2.7 A4**
Por que o desvio padrão (e, portanto, o Sharpe) não mostra o pior mês nem a ordem dos meses?
- *Gabarito:* o desvio mede o espalhamento em torno da média, tratando altas e quedas iguais e ignorando a sequência; duas séries com os mesmos meses em ordens diferentes têm o mesmo desvio, mas perdas máximas diferentes.
- *Erro típico:* "o desvio padrão é o pior mês".

**P12 · O5 · diferenciar · → A4**
Diferencie Sharpe, Sortino e índice de informação pelo que vai em cima e embaixo da fração.
- *Gabarito:* Sharpe: excesso sobre a taxa livre ÷ desvio do excesso. Sortino: excesso sobre a taxa ÷ só o balanço dos meses abaixo da taxa. Informação: excesso sobre o **benchmark** ÷ desvio desse excesso.
- *Erro típico:* trocar taxa livre por benchmark no Sharpe.

**P13 · O5 · calcular · → A4**
Uma carteira vale 100, sobe para 120, cai para 96, sobe para 110 e cai para 99. Qual a perda máxima?
- *Gabarito:* picos e fundos: de 120 para 96 = −20%; de 120 (pico mais alto até então) para 99 seria −17,5%, mas o fundo mais baixo depois do pico de 120 é 96 → **perda máxima −20%**.
- *Erro típico:* medir do valor inicial (100 → 96 = −4%).

**P14 · O6 · refutar · → A5**
"O fundo Y teve Sharpe 1,5 nos últimos 12 meses, então vai render mais que os outros." Responda com um caso da aula.
- *Gabarito:* Sharpe é retrato do passado e muda com o período: a C1 teve 1,53 em 2025 e −0,79 em 2026, com a mesma regra. Não é previsão, nem recomendação.
- *Erro típico:* tratar o Sharpe como nota fixa do fundo.

**P15 · O6 · interpretar · → IA1**
A IA calculou: "média mensal do excesso 0,3; desvio mensal 1,5; Sharpe anual = (0,3 × 12) ÷ (1,5 × 12) = 0,2". O que está errado?
- *Gabarito:* anualizou o desvio × 12 (deveria ser × √12): o certo é (0,3 ÷ 1,5) × √12 ≈ 0,2 × 3,46 ≈ **0,69**. Multiplicar em cima e embaixo por 12 não anualiza nada.
- *Erro típico:* aceitar o 0,2.

**P16 · O6 · interpretar · → IA2, A3**
Você pediu a comparação de duas carteiras e a IA respondeu: "a carteira A tem Sharpe maior, então é a melhor escolha para você". Que três ressalvas faltaram?
- *Gabarito:* (1) mesmo período, taxa e frequência? e o que acontece nas duas metades do período; (2) perda máxima e imposto de cada lado (isento × CDI bruto); (3) a correlação com o resto da carteira. E o Sharpe não decide nem é recomendação.
- *Erro típico:* pedir só "mais detalhes" sem as ressalvas.

### Conferência nos dois sentidos (2026-12-16)
- **Todo objetivo tem pergunta:** O1: P1 · O2: P2, P3, P4 · O3: P5, P6, P7 · O4: P8, P9, P10, P11 · O5: P12, P13 · O6: P14, P15, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** fração e taxa livre em §2; conta, planilha e onde achar em A1 (desvio amostral: aula 2.7 A1, A3); período e comparação válida em §5 e A2; benchmark × Sharpe em §2, A2 e aula 17.10 A1; o que se esconde (marcação, imposto, correlação, pior mês) em A3 (aula 2.7 A4, aula 17.5 A2); Sortino, informação e perda máxima em A4; crenças em A5; IA em §7.
- **Todo item do mapa tem seção:** sim. O Aprofundando não usa nada que só o "Com a IA" apresenta (o erro "× 12 no desvio" é ensinado em A1). Sortino e índice de informação são só reconhecidos: P12 pede a diferença pela definição dada em A4, não a conta com dados.
- **Contagem por tipo:** explicar 2 · calcular 4 · achar 1 · diferenciar 2 · decidir 2 · refutar 1 · interpretar 4. **Total: 16.**

## Revisão

- **2026-12-16 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O6; banco de 16 perguntas. Sharpe (1994) conferido na página do autor em 2026-12-16 (origem de 1966, definição histórica, dependência do período, "does not take correlations into account"); CFA IPS 2010, seção 4b, no PDF. [análise]: todos os Sharpes, perdas máximas e a versão com CDI × 0,85, sobre a carteira histórica do módulo (retorno de preço, 22 meses).
