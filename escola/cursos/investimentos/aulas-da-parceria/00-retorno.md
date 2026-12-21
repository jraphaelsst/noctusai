# Aula 0 (fora da ordem) — O que é "retorno"

> Dada em 2026-12-16, num bloco único e longo. O contexto-mestre pede começar por juros; esta
> aula volta depois de juros compostos. Fonte dos números do MXRF11: aula 17.10 do curso (preços
> B3 COTAHIST; proventos de base pública conferidos; período nov/2025–nov/2026).

## 1. A ideia central

Só existem duas formas de ganhar (ou perder) dinheiro com um ativo:

1. **Ele te paga alguma coisa enquanto você é dono dele.** No FII é o rendimento mensal; na ação, o dividendo; no título, o juro. É a **renda**.
2. **Ele passa a valer mais (ou menos) do que você pagou.** É a **valorização**, ou ganho de capital. Se cair, é perda de capital.

**Retorno total = renda + valorização.** Diante de qualquer número de retorno, a primeira pergunta é: qual parte ele está mostrando?

## 2. A matemática

P₀ = preço pago; P₁ = preço no fim do período; R = renda recebida no período.

```
Rendimento (renda)    = R ÷ P₀
Valorização (preço)   = (P₁ − P₀) ÷ P₀
Retorno total         = (R + P₁ − P₀) ÷ P₀
```

As duas partes têm o mesmo denominador (o que você pagou), por isso dá para somar.

## 3. Exemplo real: MXRF11 em 12 meses (nov/2025 → nov/2026)

| | Valor |
|---|---|
| Preço pago (nov/2025) | R$ 9,63 |
| Preço no fim (nov/2026) | R$ 8,96 |
| Proventos em 12 meses | R$ 1,1895 por cota |

- Renda: 1,1895 ÷ 9,63 = **12,4%**
- Valorização: (8,96 − 9,63) ÷ 9,63 = **−7,0%**
- Retorno total: **≈ 5,4%** (o curso chega a 5,33% fazendo a conta mês a mês; a diferença é de método)

No mesmo período, o CDI líquido rendeu cerca de **11,9%** (cálculo do curso). O fundo pagou muito (12,4%) e entregou pouco (5,4%), porque o preço caiu.

**Lição 1: uma renda alta não garante um bom retorno.**

## 4. A armadilha do dividend yield

DY = provento de 12 meses ÷ preço. Qual preço?
- Sobre o preço pago (R$ 9,63): **12,4%**
- Sobre o preço de hoje (R$ 8,96): **13,3%** — é o que os sites mostram

O preço caiu e o DY subiu. Às vezes, num DY alto, o que está alto é o desconto, e o mercado deu esse desconto por desconfiar que a renda vai cair.

**Lição 2: o DY sobe quando o preço cai.** Um DY alto pede a pergunta "por que está barato?".

## 5. Soma simples × composta

Preço R$ 8,53; provento R$ 0,095 por mês.
- **Simples:** 12 × 0,095 = 1,14 ÷ 8,53 = **13,4% ao ano**
- **Composta** (reinvestindo todo mês): por mês 0,095 ÷ 8,53 = 1,114%; no ano (1,01114)¹² − 1 = **14,2%**

A diferença são os juros sobre juros. Simples responde "quanto eu recebo no ano, se gastar a renda?"; composta, "quanto o patrimônio cresce, se reinvestir tudo?". Regra: medir os dois lados da comparação do mesmo jeito.

## 6. Ligação com o ponto ★ (renda × valorização)

| | Carteira de renda ("compra e não vende") | Carteira de crescimento |
|---|---|---|
| Olha para | a renda | o retorno total, puxado pelo preço |
| A valorização importa? | Pouco no dia a dia, desde que a renda e o valor real se mantenham | É o objetivo |
| DY natural | Simples (é o que cai na conta) | Composto (reinveste) |
| Ganho de capital é "resultado"? | Não é renda: não se vende | Sim, é o que se busca |

"O ganho de capital conta como resultado recorrente?" = "esta carteira vive de renda ou de valorização?". Em aberto (decisão do dono).

## Ficou para depois
- Inflação: retorno de 5,4% com inflação de 4,8% é quase zero real; parte da renda de um FII de papel IPCA+ é correção do capital.
- Imposto: provento de FII isento para a pessoa física; ganho de capital paga 20%.

## Perguntas de fixação (gabarito no diário)
1. Fundo pagou 15% de renda e o preço caiu 18%. Retorno total? Mais rico ou mais pobre?
2. DY subiu de 10% para 13% em 6 meses sem mudar o provento. O que houve com o preço? É boa notícia?
3. Vou gastar todo o provento. Qual DY é o mais honesto, simples ou composto? Por quê?
