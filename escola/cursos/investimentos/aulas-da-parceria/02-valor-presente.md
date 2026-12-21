# Aula 2 — Valor presente e custo de oportunidade (blocos 1 a 3)

> Dada em 2026-12-17. Números hipotéticos. Gabaritos: `../diario-de-aprendizagem.md`.

---

## Bloco 1 — Valor presente: a conta de juros ao contrário

**Pergunta:** R$ 10.000 hoje ou R$ 12.000 daqui a 2 anos (pagamento garantido)? Valores em datas diferentes não se comparam direto; é preciso levá-los à mesma data.

Até aqui: M = C × (1 + i)ⁿ (hoje → futuro). **Valor presente** faz o inverso:

```
VP = VF ÷ (1 + i)ⁿ
```

VF = valor futuro; i = **taxa de desconto**; n = períodos que faltam. Dividir assim é **descontar**: o futuro vale menos hoje porque, com o dinheiro agora, você poderia fazê-lo render.

**Qual taxa usar:** o quanto você ganharia na melhor alternativa com risco parecido = **custo de oportunidade**.

- Alternativa a 8%: VP = 12.000 ÷ 1,08² = 12.000 ÷ 1,1664 = **R$ 10.288** → esperar é melhor.
- Alternativa a 12%: VP = 12.000 ÷ 1,12² = 12.000 ÷ 1,2544 = **R$ 9.566** → pegar hoje (10.000 × 1,2544 = R$ 12.544 em 2 anos).

O mesmo valor futuro vale diferente para quem tem alternativas diferentes. A decisão é "quanto recebo comparado com o que teria em outro lugar". (Ponto de virada: 1,2^(1/2) − 1 ≈ 9,54% ao ano.)

**Consequência para investimentos:** taxa de desconto maior → valor presente menor. FII, ação, título = promessa de dinheiro futuro; preço justo = valor presente dessas promessas.

> Juros sobem → valor presente das rendas futuras cai → preços tendem a cair. Juros caem → o contrário.

Por isso FIIs e ações costumam sofrer com Selic subindo mesmo pagando a mesma renda: mudou quanto ela vale hoje, porque a alternativa passou a render mais (interpretação do mecanismo, não previsão).

Exercício: R$ 5.000 em 3 anos → a 10%: 5.000 ÷ 1,331 = 3.756,57; a 15%: 5.000 ÷ 1,5209 = 3.287,58.

---

## Bloco 2 — Quanto vale uma renda que se repete

Renda = fila de valores futuros; cada pagamento descontado pelo seu prazo. R$ 100 por ano, 3 anos, 10%:

| Pagamento | Quando | Conta | Hoje |
|---|---|---|---|
| R$ 100 | ano 1 | 100 ÷ 1,10 | 90,91 |
| R$ 100 | ano 2 | 100 ÷ 1,10² | 82,64 |
| R$ 100 | ano 3 | 100 ÷ 1,10³ | 75,13 |
| **Total** | | | **R$ 248,69** |

**Anuidade (pagamentos iguais e regulares):**

```
VP = P × [1 − (1 + i)⁻ⁿ] ÷ i
```

Conferindo: 100 × [1 − 1 ÷ 1,331] ÷ 0,10 = 248,69. É a fórmula de financiamento, consórcio e parcelamento.

**Perpetuidade (renda para sempre):**

```
VP = P ÷ i
```

R$ 100 por ano para sempre a 10% → R$ 1.000. Intuição: R$ 1.000 a 10% geram R$ 100 por ano para sempre sem tocar no capital. Os primeiros 30 anos valem 100 × [1 − 1 ÷ 17,449] ÷ 0,10 = R$ 942,69 = 94% do total.

**O DY é a perpetuidade de cabeça para baixo:** Preço = renda ÷ taxa ⟺ taxa = renda ÷ preço. DY de 12% = mercado precificando como renda constante e eterna com exigência de 12% (interpretação):
- DY alto: o mercado exige muito → desconfia que a renda vai cair, ou vê risco alto.
- DY baixo: aceita pouco → vê pouco risco, ou espera que a renda cresça.

Limitação: supõe renda constante e eterna; serve para pensar, não para cravar preço.

---

## Bloco 3 — Quando a renda cresce (modelo de Gordon)

```
VP = P₁ ÷ (i − g)        (só vale se i > g)
```

P₁ = renda do próximo ano; g = crescimento anual para sempre. O crescimento diminui o denominador e aumenta o valor. Nome: Myron Gordon (anos 1950–60, ações por dividendos). i > g: se a renda crescesse mais rápido que o desconto, a soma seria infinita.

**Exemplo — mesma exigência de 12%, os dois pagam R$ 1 no próximo ano:**

| | A: renda fixa para sempre | B: renda cresce 4% ao ano |
|---|---|---|
| Preço | 1 ÷ 0,12 = R$ 8,33 | 1 ÷ 0,08 = R$ 12,50 |
| DY | 12% | 8% |
| Crescimento (renda e preço) | 0% | 4% |
| Retorno esperado | 12% | 12% |

```
i = DY + g        retorno esperado = renda + crescimento
```

É o "retorno total = renda + valorização" com a matemática por trás.

**Ligação com o ★ (interpretação, nada decidido):** carteira de renda prefere a parte DY; carteira de crescimento, a parte g; comparar só pelo DY é olhar metade da conta (DY alto pode ser g baixo ou negativo).

Pendente: num fundo cujo DY inclui a correção da inflação repassada, quanto é renda de verdade e quanto é devolução do capital corroído? (Curso: aula 7.9.)

**Sensibilidade aos juros** (exigência de 12% → 13%):

| | 12% | 13% | Variação |
|---|---|---|---|
| A | 8,33 | 7,69 | −7,7% |
| B | 12,50 | 11,11 | −11,1% |

O ativo que cresce cai mais: muito do valor está em renda distante, que é a que mais sofre quando a taxa sobe. Mecânica do modelo, não previsão.

**Limitações:** g é palpite; i − g pequeno explode o resultado (i 12%, g 11% → R$ 100); supõe crescimento constante e eterno.

Checagem da aula 2: (1) se a alternativa render mais de ≈ 9,54% ao ano; (2) 10% + 3% = 13%; (3) não — falta o crescimento (e o risco).
