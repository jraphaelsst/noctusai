# Aula 1 — Juros (blocos 1 a 6)

> Dada em 2026-12-16/17. Números hipotéticos, exceto onde marcado com fonte. Gabaritos e
> checagens: `../diario-de-aprendizagem.md`.

---

## Bloco 1 — O que são juros e por que existem

**Juros são o preço que se paga para usar, por um tempo, um dinheiro que não é seu.**

Exemplo (hipotético): um amigo pede R$ 1.000 e promete devolver em um ano. Você pensa em quatro coisas:

1. **"Eu queria usar esse dinheiro agora."** As pessoas preferem ter as coisas hoje; esperar tem um custo. É a **preferência temporal**.
2. **"Se eu não emprestar, posso fazer outra coisa com ele."** O que você deixa de ganhar ao escolher uma opção é o **custo de oportunidade**.
3. **"E se ele não me pagar?"** Sempre há alguma chance de calote. É o **risco de crédito**.
4. **"Daqui a um ano, R$ 1.000 compram menos."** Os preços sobem. É a **inflação**.

Os juros existem para pagar essas quatro coisas. Selic, CDI, CDB, Tesouro, o rendimento de um FII: todos são um preço pelo tempo e pelo risco do dinheiro.

**Três palavras que parecem iguais:**
- **Juros:** o valor em reais ("os juros foram R$ 100").
- **Taxa de juros:** juros ÷ valor emprestado, sempre por um período (R$ 100 ÷ R$ 1.000 = 10% ao ano). Taxa sem período é número incompleto.
- **Rendimento:** o mesmo fenômeno visto por quem empresta ou investe.

Pergunta: emprestaria a mesma taxa a um irmão e a um desconhecido? (Resposta: risco de crédito muda; os outros três motivos são iguais.)

---

## Bloco 2 — As peças da conta e os juros simples

| Peça | Símbolo | No exemplo |
|---|---|---|
| Capital (principal) | C | R$ 1.000 |
| Taxa | i | 10% ao ano = 0,10 |
| Prazo | n | 1 ano |
| Juros | J | R$ 100 |
| Montante (capital + juros) | M | R$ 1.100 |

Nas contas, a taxa entra em decimal (10% = 0,10).

**Juros simples:** calculados sempre sobre o capital inicial; os juros de um período não rendem juros.

| Ano | Juros do ano | Montante |
|---|---|---|
| 1 | 100 | 1.100 |
| 2 | 100 | 1.200 |
| 3 | 100 | 1.300 |

```
J = C × i × n
M = C × (1 + i × n)
```

**Regra das unidades:** taxa e prazo na mesma unidade. Nos simples, 12% ao ano = 1% ao mês (dividir funciona só nos simples).

Onde aparecem: multas e juros de atraso, acordos informais, contas de cabeça. Servem de régua para entender os compostos.

Exercícios: R$ 2.000 a 2% ao mês por 6 meses (J = 240; M = 2.240). R$ 5.000 a 12% ao ano por 6 meses (J = 5.000 × 0,12 × 0,5 = 300).

---

## Bloco 3 — Juros compostos: juros sobre juros

Nos compostos, os juros de cada período entram no capital e passam a render também.

| Ano | Simples: juros | Simples: montante | Compostos: juros | Compostos: montante |
|---|---|---|---|---|
| 1 | 100 | 1.100 | 1.000 × 0,10 = 100 | 1.100 |
| 2 | 100 | 1.200 | 1.100 × 0,10 = 110 | 1.210 |
| 3 | 100 | 1.300 | 1.210 × 0,10 = 121 | 1.331 |

Os R$ 10 a mais do ano 2 são os juros que os R$ 100 do ano 1 renderam.

**De onde vem a fórmula:** a cada ano o montante é multiplicado por (1 + i). Ano n: **M = C × (1 + i)ⁿ**. Conferindo: 1.000 × 1,10³ = 1.331.

**Por que vira curva:**

| Prazo | Simples | Compostos |
|---|---|---|
| 3 anos | 1.300 | 1.331 |
| 10 anos | 2.000 | 2.594 |
| 20 anos | 3.000 | 6.727 |
| 30 anos | 4.000 | 17.449 |

Simples soma o mesmo valor (reta); compostos multiplicam (curva que acelera). Interpretação: tempo pesa tanto quanto a taxa; começar cedo e não interromper vale mais do que parece.

**Regra do 72:** anos para dobrar ≈ 72 ÷ taxa anual (%). 10% → 7,2 anos (1,10^7,2 ≈ 1,99); 6% → 12 anos. Aproximação boa entre 2% e 20%.

Investimentos funcionam com compostos; conta simples aplicada a algo que se compõe subestima o resultado (13,4% × 14,2% do DY).

Exercícios: 2.000 × 1,02⁶ = 2.252,32 (R$ 12,32 a mais que os simples). Regra do 72 a 8%: 9 anos (1,08⁹ ≈ 1,999).

---

## Bloco 4 — Taxa mensal × taxa anual

- **Nos simples:** taxas **proporcionais** (multiplica ou divide pelo número de períodos).
- **Nos compostos:** taxas **equivalentes** — levam o mesmo capital ao mesmo montante no mesmo prazo.

```
(1 + i_anual) = (1 + i_mensal)¹²
```

- 1% ao mês → 1,01¹² = 1,1268 → **12,68% ao ano**
- 12% ao ano → 1,12^(1/12) = 1,00949 → **0,949% ao mês**

Na calculadora do celular (deitado): tecla xʸ, expoente (1 ÷ 12).

**O DY fecha:** 1,114% ao mês → proporcional 13,4% ao ano (gasta) × equivalente 1,01114¹² − 1 = 14,2% (reinveste). A pergunta é qual descreve o que você faz com o dinheiro → ponto ★.

**Armadilhas de vocabulário:**
1. Ponto percentual × porcentagem: de 10% para 12% = +2 pontos percentuais = +20% sobre o que era.
2. Taxa sem período e sem regime é incompleta: "1% ao mês, composto". Comparar no mesmo período e regime.

Observação (fato, detalhe depois): a renda fixa brasileira conta o tempo em dias úteis, 252 por ano; mesma lógica com expoente 1/252.

Checagem 1–4: (1) risco de crédito; (2) base cresce, juros sobre juros; (3) 1% ao mês = 12,68% ao ano > 12,5%.

---

## Bloco 5 — Inflação e rendimento real

**Inflação** = aumento geral dos preços; cada real compra menos (perda de **poder de compra**).

**Medida no Brasil:** **IPCA**, do **IBGE** — cesta de produtos e serviços das famílias, cada item com peso. Referência do curso: IPCA de 12 meses **4,82%** (15/12/2026). Limitação: é a inflação de uma família média.

**Inflação composta** (5% ao ano, hipotético): em 10 anos, 1.000 × 1,05¹⁰ = R$ 1.629 (preços +63%, não +50%). R$ 1.000 parados compram o equivalente a 1.000 ÷ 1,629 = R$ 614 de hoje: perda de quase 40% sem nenhum número cair. Dinheiro parado não está "seguro".

**Nominal × real:**

```
(1 + real) = (1 + nominal) ÷ (1 + inflação)     — equação de Fisher (Irving Fisher)
```

Exemplo: rende 10%, inflação 5% → 1,10 ÷ 1,05 = 1,0476 → **4,76% real** (atalho 10 − 5 = 5% piora com números grandes).

**Ligação com o retorno:** MXRF11, retorno total ≈ 5,4% em 12 meses até nov/2026; IPCA 12m 4,82% → 1,054 ÷ 1,0482 ≈ **0,5% real** (estimativa; períodos não batem dia a dia). Num fundo que "pagava 12%", o poder de compra quase não cresceu.

---

## Bloco 6 — Por que uma taxa é maior que a outra

```
taxa exigida ≈ custo do tempo sem risco
             + prêmio de risco de crédito
             + prêmio de prazo
             + prêmio de liquidez
```

Modelo para pensar, não fórmula exata. **Custo do tempo sem risco:** só por esperar, sem dúvida de receber; inclui inflação esperada e pequeno ganho real. No Brasil, a referência é a **Selic**.

**1. Prêmio de crédito — a conta do calote** (hipotético): 100 empréstimos de R$ 1.000, quer 10% na média, 2 em 100 não pagam nada.

```
0,98 × (1 + i) = 1,10  →  1 + i = 1,1224  →  i ≈ 12,24%
```

Os 2,24 pontos pagam os calotes; não são ganho extra. Mais calote que o esperado → retorno abaixo de 10%.

**2. Prêmio de prazo:** 10 anos é mais incerto que 1 ano → prazos longos **costumam** pagar mais. Exceção: **curva de juros invertida** (mercado espera queda de juros).

**3. Prêmio de liquidez:** liquidez = transformar em dinheiro rápido e sem perder valor. Dinheiro "preso" precisa pagar mais.

**A lente:** diante de algo que paga mais, perguntar qual prêmio está sendo pago e para aceitar o quê. Se não achar de onde vem o prêmio: risco escondido ou história contada pela metade (regra prática, interpretação).

Ligação: MXRF11, renda ~12% × CDI ~12% com risco de crédito → onde está o prêmio? É a pergunta do "prêmio exigido sobre o CDI líquido" (ponto adiado pelo dono).

**Resumo da aula:**

| Bloco | Ideia |
|---|---|
| 1 | Juros = preço do tempo e do risco; quatro motivos |
| 2 | C, i, n, J, M; juros simples = reta |
| 3 | Compostos = curva; tempo pesa; regra do 72 |
| 4 | Taxas equivalentes; 1% ao mês ≠ 12% ao ano; DY simples × composto |
| 5 | Inflação, poder de compra, nominal × real (Fisher) |
| 6 | Taxa = custo do tempo + prêmios de crédito, prazo e liquidez |

Checagem 5–6: (1) 1,08 ÷ 1,06 → 1,89% real; (2) crédito, prazo, liquidez; (3) preços sobem e cada real compra menos.
