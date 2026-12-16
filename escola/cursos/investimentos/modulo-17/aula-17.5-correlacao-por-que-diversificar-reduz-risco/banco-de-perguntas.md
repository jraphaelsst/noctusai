# Banco de perguntas — Aula 17.5 — Correlação: por que diversificar reduz risco

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" (§6); `→ IA1`/`→ IA2` = partes do "Com a IA" (§7); `→ aula 2.7 A2` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 17.5 da GRADE ("explicar correlação e por que diversificar reduz risco"; C-Pro I 4; "a escrever (novo)"), com as promessas das aulas 2.7 e 12.6 A3 e com as aulas 4.5, 6.11, 13.1 e 17.4.

**1. Conceitos**
- correlação de −1 a +1 → §2, A1
- risco da carteira ≠ média dos riscos (só com ρ = +1) → §2, A3
- covariância → A1
- diversificar = juntar o que não anda junto → §2, A5

**2. Números e contas**
- correlação na mão (covariância ÷ produto das volatilidades) → A1
- volatilidade de dois ativos pela fórmula; anualizar com √12 → A2; aula 2.7 A3
- os casos +1, 0, −1; pesos que zeram o risco com −1 → A3

**3. Como fazer**
- baixar preços, calcular retornos, CORREL e DESVPAD.A → A5; aulas 4.5 A3, 2.7 A2
- conferir a fórmula com a coluna da carteira → A2, A5
- dividir o período ao meio para testar estabilidade → A4

**4. Julgamento**
- correlação calculada com retornos, nunca com preços → IA1, A1
- correlação muda e sobe nos dias ruins; poucos pontos = estimativa → A4
- correlação não prova causa; procurar o motivo (dólar) → A4; aula 13.1 A1
- o que se abre mão: o ativo que protege vai mal quando o outro vai bem → §4

**5. Crenças erradas (e o caso que refuta)**
- "diversificar é ter muitos ativos" → A5 (97 fundos caíram juntos)
- "correlação negativa: sempre um sobe quando o outro cai" → A5
- "risco da carteira é a média dos riscos" → A5, A2
- "a correlação vale para sempre" → A5, A4 (0,46 → 0,74)

**6. Casos reais**
- BOVA11 × IVVB11: −0,61; 50/50 com 7,1% ao ano → §3, A2
- BOVA11 × XFIX11: +0,54; 11,1% ao ano → §3
- C1 × C2: 4,96% × 3,09% ao ano; out/2026 −2,27% × −0,88% → §3, §4
- out/2026 e 26/10/2026 → §3, A4

**7. Ligações**
- vem de: 2.7 (volatilidade), 12.6 A3 (correlação no beta), 17.4 (retorno da carteira)
- vai para: 17.6 (risco sistemático × específico); a fronteira (aula própria do módulo)
- confunde-se com: beta; causa

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar a correlação e por que diversificar reduz risco (§2)
- **O2** calcular a correlação na mão e na planilha (A1, A5)
- **O3** calcular a volatilidade de uma carteira de dois ativos (A2, A3)
- **O4** interpretar os limites da correlação (A4)
- **O5** refutar as crenças e ler os casos reais (§3, A5)
- **O6** conferir as contas de uma IA (§7)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Por que o retorno da carteira é sempre a média ponderada dos retornos, mas o risco não é a média ponderada dos riscos?
- *Gabarito:* o retorno soma linearmente; o risco depende de como os movimentos se combinam: quando os ativos não andam juntos (correlação < 1), parte das oscilações se compensa, e a carteira oscila menos que a média. Só com ρ = +1 o risco é a média.
- *Erro típico:* "porque o risco é medido em outra unidade".

**P2 · O1 · diferenciar · → §2, A3**
Diferencie correlação +1, 0 e −1 pelo efeito no risco de uma carteira 50/50.
- *Gabarito:* +1: risco = média dos riscos (nenhum ganho); 0: abaixo da média (a parcela da correlação some); −1: o menor possível, podendo chegar a zero com os pesos certos.
- *Erro típico:* achar que correlação 0 já zera o risco.

**P3 · O2 · calcular · → A1**
Três meses: A rendeu +2, +6, +1; B rendeu +1, +3, +2. Calcule a covariância e a correlação.
- *Gabarito:* médias 3 e 2. Desvios A: −1, +3, −2; B: −1, +1, 0. Produtos: 1, 3, 0 → soma 4; covariância 4 ÷ 2 = **2**. Vol A = √((1 + 9 + 4) ÷ 2) = √7 ≈ 2,65; vol B = √((1 + 1 + 0) ÷ 2) = 1. Correlação = 2 ÷ (2,65 × 1) ≈ **0,76**.
- *Erro típico:* dividir por n em uma parte e por n − 1 em outra.

**P4 · O2 · achar · → A5; aulas 4.5 A3, 2.7 A5**
Você quer a correlação entre um ETF e o CDI dos últimos 24 meses. Onde acha cada série, e que função usa?
- *Gabarito:* preços de fechamento do último pregão de cada mês no arquivo histórico da B3 (COTAHIST); CDI mensal no SGS do Banco Central (série 4391); calcula os retornos mensais e usa =CORREL nas duas colunas de retornos.
- *Erro típico:* aplicar CORREL aos preços.

**P5 · O3 · calcular · → A2**
Ativo X oscila 5% ao mês e Y 2%, correlação de 0,3. Carteira com 40% em X e 60% em Y: qual a volatilidade mensal e anual?
- *Gabarito:* 0,16 × 25 + 0,36 × 4 + 2 × 0,4 × 0,6 × 0,3 × 5 × 2 = 4 + 1,44 + 1,44 = 6,88 → √6,88 ≈ **2,62% ao mês**; × √12 ≈ **9,1% ao ano**. (Média ponderada seria 3,2% ao mês.)
- *Erro típico:* esquecer o 2 da terceira parcela.

**P6 · O3 · calcular · → A3**
Dois ativos oscilam 20% e 10% ao ano. Com correlação −1, que pesos zeram o risco?
- *Gabarito:* peso no primeiro = σ₂ ÷ (σ₁ + σ₂) = 10 ÷ 30 ≈ **33%**; no segundo, **67%**. Conferência: 0,33 × 20 = 0,67 × 10 ≈ 6,7.
- *Erro típico:* 50/50.

**P7 · O3 · decidir · → A3, §3**
Você tem uma carteira 100% em ações brasileiras e pode acrescentar 30% de um de dois ativos com a mesma volatilidade: um com correlação +0,8 com a bolsa, outro com −0,3. Qual reduz mais o risco, e o que você abre mão ao escolhê-lo?
- *Gabarito:* o de −0,3, porque a parcela da correlação passa a tirar risco. Abre mão de que ele acompanhe a bolsa nas altas: nos meses bons da bolsa, ele tende a ir pior (§4).
- *Erro típico:* escolher pelo retorno passado de cada um.

**P8 · O4 · interpretar · → A4**
A correlação entre dois fundos foi 0,40 num ano e 0,75 no ano seguinte. O que isso diz sobre usar a correlação para montar a carteira?
- *Gabarito:* a correlação é uma estimativa do passado e muda; o ganho de diversificar calculado com 0,40 encolhe com 0,75. Use-a como indicação, teste em períodos diferentes, e espere que suba nos dias ruins.
- *Erro típico:* tirar a média (0,575) e tratar como fixa.

**P9 · O4 · explicar · → A4; aula 13.1 A1**
Por que o ETF do S&P 500 cotado em reais teve correlação negativa com o ETF do Ibovespa no período? Isso é causa provada?
- *Gabarito:* [análise] quando o Brasil vai mal, o real tende a cair, e o ETF em reais sobe com o dólar (BOVA11 × dólar: −0,61). Não é causa provada: correlação não prova causa; a explicação é uma leitura, que dá mais confiança de que a relação dure.
- *Erro típico:* "o mercado americano sobe quando o brasileiro cai".

**P10 · O4 · diferenciar · → A4; aula 12.6 A3**
Diferencie correlação e beta.
- *Gabarito:* a correlação mede só o quanto andam juntos (−1 a +1, sem escala); o beta mede quanto a ação se move para cada 1% do mercado: β = correlação × σ da ação ÷ σ do mercado. Correlação alta com volatilidade baixa pode dar beta baixo.
- *Erro típico:* tratar os dois como sinônimos.

**P11 · O5 · interpretar · → §3**
Em out/2026, a C1 caiu 2,27% e a C2, 0,88%. No período todo, a C1 acumulou 29,09% e a C2, 26,85%. Como as duas coisas se conciliam?
- *Gabarito:* a C2 tem o ETF do S&P 500 em reais, com correlação negativa com a bolsa brasileira: oscila menos (3,09% × 4,96% ao ano) e caiu menos no mês ruim; mas, num período em que a bolsa brasileira subiu muito, o pedaço que protege foi pior, e a C2 acumulou menos. Menos risco não quer dizer mais retorno.
- *Erro típico:* concluir que a C2 é "melhor" ou "pior" sem dizer em quê.

**P12 · O5 · refutar · → A5; aula 6.11 §3**
"Tenho 12 fundos imobiliários diferentes: minha carteira está bem diversificada." Responda.
- *Gabarito:* diversificar é juntar o que não anda junto, não ter muitos nomes; fundos imobiliários tendem a andar juntos, e em 26/10/2026 os 97 fundos do IFIX caíram no mesmo dia.
- *Erro típico:* contar os setores dos fundos como prova.

**P13 · O5 · refutar · → A5, A2**
"Se cada ativo oscila uns 15% ao ano, minha carteira oscila 15%." Responda.
- *Gabarito:* só se a correlação entre eles for +1. Com correlação menor, a carteira oscila menos: no par BOVA11 + IVVB11 (17,4% e 13,8%), a 50/50 oscilou 7,1%.
- *Erro típico:* aceitar como "aproximação razoável".

**P14 · O5 · refutar · → A5, A4**
"Correlação de −0,6: quando a bolsa cair, esse ativo vai subir." Responda com um dado.
- *Gabarito:* é tendência, não regra: com correlação −0,61 no período, o BOVA11 e o IVVB11 ainda caíram juntos em fev/2025 e mar/2026; e a correlação muda com o tempo.
- *Erro típico:* aceitar porque o número é "bem negativo".

**P15 · O6 · interpretar · → IA1, A1**
A IA calculou a correlação entre os preços de duas ações que subiram muito em 5 anos e deu 0,95. O que há de errado?
- *Gabarito:* usou preços, não retornos; duas séries que sobem no tempo têm preços muito correlacionados mesmo se os movimentos de cada mês não tiverem relação. A correlação certa é a dos retornos mensais.
- *Erro típico:* aceitar o número por ser alto.

**P16 · O6 · interpretar · → IA2, A2**
A IA disse: "volatilidades de 6% e 3% ao mês, 50/50: a carteira oscila 4,5% ao mês". Que informação falta, e quando 4,5% estaria certo?
- *Gabarito:* falta a correlação; 4,5% (a média) só vale com correlação +1. Com qualquer correlação menor, a fórmula de dois ativos dá menos.
- *Erro típico:* corrigir a conta sem perguntar a correlação.

### Conferência nos dois sentidos (2026-12-16)
- **Todo objetivo tem pergunta:** O1: P1, P2 · O2: P3, P4 · O3: P5, P6, P7 · O4: P8, P9, P10 · O5: P11, P12, P13, P14 · O6: P15, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** ideia central em §2; correlação na mão em A1; fórmula em A2 (√12: aula 2.7 A3); casos +1/0/−1 em A3; limites e dólar em A4 (aulas 6.11 §3, 13.1 A1); beta em aula 12.6 A3; dados e crenças em A5 (aulas 4.5 A3, 2.7 A5); C1 × C2 em §3 e §4; IA no §7.
- **Todo item do mapa tem seção:** sim. O Aprofundando não usa nada que só o "Com a IA" apresenta (o erro "preços em vez de retornos" é dito no IA1 e coberto pelo método do A1 e do A5).
- **Contagem por tipo:** explicar 2 · calcular 3 · achar 1 · diferenciar 2 · decidir 1 · refutar 3 · interpretar 4. **Total: 16.**

## Revisão

- **2026-12-16 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O6; banco de 16 perguntas. Correlações, volatilidades e carteiras C1/C2 calculadas com COTAHIST, SGS e PTAX lidos em 2026-12-16 ([análise]); a fórmula de dois ativos conferida contra o desvio padrão da série 50/50 (2,06% ao mês nos dois caminhos). Meses de queda conjunta do BOVA11 e do IVVB11 (fev/2025 −2,43% e −0,37%; mar/2026 −0,48% e −4,18%) conferidos na mesma série.
