# M3 · Renda fixa e Tesouro: a régua

> Caderno do curso, escrito **para quem nunca investiu**. Exemplos com dados oficiais de 2026 são **caso de estudo, não recomendação**.
>
> **Regra da escola:** só se cobra o que foi ensinado (`escola/METODOLOGIA.md` §2). Toda pergunta aponta a seção que a ensina.

## Objetivo da aula
Ao final, você sabe **quanto rende o dinheiro sem correr risco de bolsa**, e usa esse número como **régua** para julgar qualquer outro investimento, inclusive um fundo imobiliário.

## Pré-requisitos
Esta aula explica na hora o que precisa de M1 (juros e inflação) e M2 (Selic e CDI), no §0.

## 0. Quatro palavras antes de começar
- **Juros compostos:** juro sobre juro. R$ 1.000 a 1% ao mês viram R$ 1.010 no 1º mês e R$ 1.020,10 no 2º, porque o 1% do 2º mês incide sobre R$ 1.010. Em 12 meses não dá 12%, dá **12,68%**.
- **Inflação (IPCA):** quanto os preços subiram. O IPCA é o índice oficial, medido pelo IBGE. Em 12 meses até nov/2026: **4,82%**.
- **Selic:** a taxa básica de juros, definida pelo Copom (Banco Central) a cada ~45 dias. Em dez/2026: **13,75% ao ano**. Quando a Selic sobe, todo o resto dos juros do país sobe junto.
- **CDI:** a taxa dos empréstimos de um dia entre bancos. Anda colada na Selic (dez/2026: **13,65%**). É a referência de quase toda a renda fixa: "esse CDB paga 100% do CDI".

## 1. Taxa real: quanto você ganhou de verdade
Se o dinheiro rendeu 13,65% e os preços subiram 4,82%, você não ficou 13,65% mais rico.

> **taxa real = (1 + taxa) ÷ (1 + inflação) − 1**

- CDI: 1,1365 ÷ 1,0482 − 1 = **8,42% de ganho real**.
- 🔴 **Crença errada:** "a taxa real é só subtrair" (13,65 − 4,82 = 8,83%). A subtração dá uma ideia aproximada, mas exagera. Com taxas altas, use a divisão.

## 2. Rendimento líquido: o que sobra depois do imposto
Na renda fixa comum (CDB, Tesouro), o imposto de renda é cobrado **sobre o ganho**, no resgate, numa tabela que cai com o tempo (Lei 11.033 art. 1):

| Tempo aplicado | IR sobre o ganho |
|---|---|
| até 180 dias | 22,5% |
| 181 a 360 dias | 20% |
| 361 a 720 dias | 17,5% |
| acima de 720 dias | **15%** |

Nos primeiros 30 dias também há IOF, que vai a zero no 30º dia.

- **CDI líquido** (mais de 2 anos): 13,65% × (1 − 0,15) = **11,60%**. É esse número que vamos comparar com o FII, porque o rendimento do FII é isento para a pessoa física (M6 §4).
- **Comparar isento com tributado:** equivalente bruto = rendimento isento ÷ (1 − alíquota). Um FII rendendo 12% isento equivale a 12 ÷ 0,85 = **14,1%** num investimento tributado em 15%.
- 🔴 **Pegadinha:** o IR incide sobre **todo** o ganho, inclusive a parte que só repôs a inflação. Por isso o ganho real líquido é menor do que parece (exemplo no §4).

## 3. Os três títulos do Tesouro Direto
O **Tesouro Direto** é o programa do governo para vender títulos públicos à pessoa física (https://www.tesourodireto.com.br). Comprar um título é **emprestar dinheiro ao governo**.

| Título | Como rende | Taxa em 14/12/2026 | Para que serve |
|---|---|---|---|
| **Tesouro Selic** (2031) | a Selic do período, mais um pequeno prêmio | Selic + 0,11% | reserva de emergência; quase não oscila |
| **Tesouro Prefixado** (2031) | taxa fixa combinada na compra | **14,19% ao ano** | quando você quer saber hoje quanto terá no vencimento |
| **Tesouro IPCA+** (2035) | inflação + taxa real fixa | **IPCA + 7,49%** | proteger o poder de compra no longo prazo; a **régua do ganho real** |

Taxa que o investidor recebe **ao comprar** (fonte: Tesouro Transparente, PrecoTaxaTesouroDireto, 14/12/2026). Quem vende antes do vencimento recebe uma taxa um pouco diferente, a de resgate (§5).

- **Custos:** taxa de custódia da B3 de **0,20% ao ano**. O Tesouro Selic é isento até R$ 10 mil por CPF. Confira os valores vigentes antes de investir: https://www.tesourodireto.com.br/b/entenda-a-nova-taxa-de-custodia
- **Quem garante:** o Tesouro Nacional, não o FGC. O **FGC** garante CDB, LCI e LCA até **R$ 250 mil por CPF por instituição**, com teto de R$ 1 milhão a cada 4 anos (https://fgc.org.br/en/sobre-garantia-fgc). O Tesouro é considerado o devedor mais seguro do país, porque emite a própria moeda.

## 4. A régua: o que o seu dinheiro rende sem risco de bolsa
Todo investimento com risco precisa pagar **mais** do que a régua. Senão, por que correr o risco?

- **Régua de curto prazo e da renda que acompanha os juros:** **CDI líquido = 11,60%**.
- **Régua do ganho real de longo prazo:** **Tesouro IPCA+ ≈ IPCA + 7,5%**. Levando até o vencimento, você ganha a inflação mais ~7,5% ao ano, garantido pelo governo, antes do IR.
- **Ganho real líquido do IPCA+ (com inflação de 4,82%):**
  1. Rendimento nominal: 1,0749 × 1,0482 − 1 = 12,67%.
  2. Tirando 15% de IR: 10,77%.
  3. Descontando a inflação: 1,1077 ÷ 1,0482 − 1 = **5,68% reais** (§2, pegadinha).
- **Para que serve no FII:** prêmio = rendimento do FII − régua (M7 §4). Se um FII isento rende 12% e o CDI líquido é 11,60%, o prêmio é só **0,4 ponto**: pouco para o risco de cota e de calote.

## 5. Marcação a mercado: o Tesouro também "cai"
🔴 **Crença errada:** "Tesouro não perde". Se você **vender antes do vencimento**, recebe o preço do dia, e esse preço muda todo dia.

- **A regra:** **a taxa sobe, o preço cai**. Quem já tem um título pagando 12,9% vale menos quando os novos passam a pagar 15,9%: ninguém paga o preço antigo por ele.
- **Quanto cai:** mais ou menos **prazo × variação da taxa**. Quanto mais longo o título, mais ele balança. O Tesouro Selic quase não balança.
- **Caso real, eleição de 2026** (preço e taxa de **resgate**, ou seja, o que você receberia vendendo naquele dia; Tesouro Transparente):

| Título | 23/10 | 26/10 | Variação da taxa | Variação do preço num dia |
|---|---:|---:|---:|---:|
| Prefixado 2031 (~4 anos) | R$ 603,15 | R$ 542,58 | 12,94% → 15,87% (+2,9 pontos) | **−10,0%** |
| IPCA+ 2035 (~8 anos) | R$ 2.710,07 | R$ 2.454,10 | 6,88% → 8,14% (+1,3 ponto) | **−9,4%** |
| Selic 2031 | R$ 20.055,44 | R$ 20.065,45 | Selic + 0,11% (sem mudança) | **+0,05%** |

  Confira a regra: no Prefixado, 4 anos × 2,9 pontos ≈ 11% (real: 10%); no IPCA+, 8 anos × 1,3 ponto ≈ 10% (real: 9,4%). A conta de bolso acerta a ordem de grandeza.
- **Quem leva até o vencimento** recebe exatamente a taxa combinada na compra. A oscilação só vira perda **se você vender** no dia ruim.
- **O lado bom:** quando a taxa cai, o preço sobe. Quem comprou o IPCA+ 2035 em 26/10, a 8,02% (R$ 2.478,28), podia vender em 14/12 por R$ 2.594,04: **+4,7% em 7 semanas**.

## 6. Onde achar a taxa do dia
- **Site do Tesouro Direto:** página de preços e taxas dos títulos (https://www.tesourodireto.com.br, menu "Títulos").
- **Planilha oficial com todo o histórico:** Tesouro Transparente, "Preços e taxas históricas dos títulos negociados no Tesouro Direto" (https://www.tesourotransparente.gov.br, buscar "Tesouro Direto preços e taxas").
- **Selic, CDI e IPCA oficiais:** Banco Central, séries do SGS (https://www3.bcb.gov.br/sgspub).

## Exercício
1. Ache hoje a taxa do **Tesouro IPCA+ mais longo** (→ §6) e calcule o ganho real líquido levando até o vencimento, supondo a inflação dos últimos 12 meses (→ §1, §2, §4).
2. Um FII rende 11,5% ao ano isento. Calcule o equivalente bruto e o prêmio sobre o CDI líquido de hoje. Vale o risco? (→ §2, §4)

## Checagem (≥ 80%)
1. O CDI rendeu 12% e a inflação foi 5%. Qual foi o ganho real? (→ §1)
2. Por que comparar um FII isento com o CDI **líquido**, e não com o bruto? (→ §2, §4)
3. Você tem um Prefixado de ~4 anos. Preveja o que acontece com o preço se a taxa (a) subir 2 pontos, (b) ficar igual, (c) cair 1 ponto. (→ §5)
4. "Tesouro não perde." Certo, errado ou depende? Explique com o caso de 26/10/2026. (→ §5)
5. Para que serve o Tesouro Selic, e por que ele quase não oscila? (→ §3, §5)

## Decisões do dono que esta aula registrou
- Régua da carteira de FIIs: **CDI líquido** para os fundos de papel e para a renda que acompanha os juros; **Tesouro IPCA+** como referência de ganho real de longo prazo (decidido no estudo de 15/12/2026; prêmio exigido ainda pendente, M7).
