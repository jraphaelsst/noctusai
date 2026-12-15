# M7 · FII II — as métricas (aula em construção)

> Caderno do curso, escrito **para quem nunca investiu**. Cresce conforme o dono estuda a própria carteira (decisão de 2026-12-15: carteira primeiro, curso em paralelo). Fonte técnica: `project-history/plans/escola-investimentos/02-metodo-de-analise-fii.md` e `10-benchmarks-premio-papel.md`. Exemplos com fundos reais são **caso de estudo, não recomendação**.

## Objetivo da aula
Ao final, você consegue olhar os números de um fundo imobiliário e dizer: **de onde vem a renda, se ela vai continuar e se o preço está pagando o risco.**

## Pré-requisitos
M3 (o Tesouro e o CDI como régua) · M6 (o que é FII, tijolo × papel).

## 1. Dividend yield (DY) — e por que ele engana
- **O que é:** quanto o fundo pagou em 12 meses, dividido pelo preço da cota. Ex.: pagou R$ 1,14 no ano e a cota custa R$ 8,88 → DY = 1,14 ÷ 8,88 = **12,8%**.
- 🔴 **Crença errada:** "DY alto = fundo bom". O DY **sobe sozinho quando o preço cai** — e o preço costuma cair porque o mercado viu um problema. Um DY de 18% pode ser um aviso, não um presente.
- **Pergunta certa:** o provento vem de renda **recorrente** (aluguel, juros) ou de algo que não se repete (venda de imóvel, garantia que acaba)?

## 2. Resultado × distribuição — a renda vai continuar?
- Por lei, o FII distribui no mínimo 95% do lucro em caixa **a cada semestre** (Lei 8.668 art. 10). Pagar todo mês é costume, não obrigação.
- Se o fundo paga **mais do que lucra** por vários meses, está gastando a reserva → **corte à vista**.
- **Caso real:** o MXRF11 pagou R$ 0,095 por cota em out/2026, com lucro de R$ 0,098 — mas de julho a outubro distribuiu R$ 213,8 mi contra R$ 207,3 mi de resultado, com uma reserva de só R$ 0,018 por cota. O provento já tinha caído de R$ 0,10 para R$ 0,095.

## 3. P/VP — preço × valor do patrimônio
- **VP/cota:** o patrimônio do fundo dividido pelo número de cotas (MXRF11: R$ 9,16).
- **P/VP:** preço ÷ VP. Abaixo de 1 = você paga menos que o patrimônio "vale no papel".
- 🔴 **Crença errada:** "P/VP < 1 = barato". Pode ser que o mercado não acredite no valor do patrimônio (laudo otimista, crédito ruim).
- **Achado da nossa pesquisa (15/12/2026):** nos fundos de papel, **quase todo o ganho acima do CDI vem de comprar com desconto** — comprado a P/VP 1,0, um fundo de papel hoje rende mais ou menos o CDI líquido.

## 4. O prêmio — o FII está pagando o risco?
- **Régua:** o que você ganharia sem risco de bolsa. CDI 13,65% menos 15% de IR = **11,60% líquido** (o FII é isento, então se compara com o líquido).
- **Prêmio** = DY − CDI líquido. MXRF11 a R$ 8,53 (15/12/2026): ~**+2,6 pontos**.
- **Por que exigir prêmio:** a cota oscila (o MXRF11 já caiu 22% num mês), o crédito pode dar calote (caso Gramado Parks, 2023: fundos caíram até 18% num dia), e há taxa de gestão.
- **Conta para guardar:** anos para recuperar uma queda ≈ queda ÷ prêmio. Queda de 10% com prêmio de 1,5 ponto ≈ **6,7 anos**.

## 5. Métricas de tijolo (resumo — aula própria quando a carteira chegar lá)
Vacância física × financeira · inadimplência · prazo médio dos contratos (WALT) · contrato típico × atípico · concentração por inquilino · cap rate.

## 6. Métricas de papel
Indexador (CDI+ segue a Selic; IPCA+ segue a inflação — **parte do provento é inflação, não renda**) · spread · LTV (dívida ÷ garantia) · garantias · maior devedor em % do patrimônio · high grade × high yield.

## 2b. Pergunta de aluno: "pagar mais não é melhor?"
Pergunta feita pelo dono em 15/12/2026: *"por que distribuir acima do resultado torna o fundo fraco? não deveria ser o contrário?"*
- O provento alto mostra o que o fundo **pagou**, não o que ele **gera**. A diferença sai da reserva ou do próprio patrimônio, ou seja, do dinheiro do cotista.
- A reserva acaba, vem o corte, e o mercado vende **antes** do anúncio. Manter o provento alto artificialmente ("alisar") adia a má notícia, não a resolve.
- Sinal saudável: resultado ≥ distribuição, com sobra indo para a reserva.
- **Medida melhor que contar meses:** a reserva cobre quantos meses da diferença? No MXRF11, a diferença era ~R$ 0,001–0,002 por cota por mês e a reserva ~R$ 0,018. Isso é **atenção**, não fragilidade. O corte para R$ 0,095 refez a sobra.

## 2c. Caso: por que a cota do MXRF11 caiu (out–dez/2026)
Método: skill `investimentos-cotacao-x-eventos`. Preço oficial da B3 (COTAHIST), **comparado com uma cesta de 7 fundos de papel e 3 de tijolo**, com a taxa do Tesouro IPCA+ 2035 do mesmo dia e os comunicados do fundo no Fundos.NET. Números arredondados.

| Quando | MXRF11 | Fundos de papel (mediana) | O que os dados mostram | Classificação |
|---|---:|---:|---|---|
| 26–30/10 | −5,9% | −7,8% | Primeiro pregão depois do 2º turno: o Tesouro IPCA+ 2035 saltou de 6,76% para 8,02% **num dia**; volume do MXRF11 3,7× o normal | **macro** (eleição e fiscal); o MXRF11 caiu **menos** que os pares |
| 03–04/11 | −5,5% | −2,3% | 03/11 = ex-data do provento (data-base 30/10, R$ 0,095 ≈ 1,1% da cota), que veio **cortado** de R$ 0,10. Na noite de 03/11 saiu o relatório gerencial de setembro (resultado abaixo da distribuição pelo 3º mês); em 04/11 o MXRF11 caiu enquanto os pares subiam | **provento + fundamento** (o único trecho em que o fundo caiu mais que os pares por razão própria) |
| 05–09/11 | +6,3% | +0,5% | Recuperação | exagero corrigido |
| 10–23/11 | −6,7% | −5,2% | O IPCA+ 2035 subiu de 7,70% para 7,97%; em 23/11 os juros subiram com o dólar e a votação do ajuste fiscal na Câmara | **macro**, com o MXRF11 um pouco pior que os pares |
| 24–30/11 | +7,7% | +7,6% | 27/11: confirmação do novo ministro da Fazenda; o IPCA+ 2035 caiu meio ponto num dia (7,73% → 7,22%) | **macro** (alívio) |
| 01–14/12 | −4,6% | −5,4% | 01/12 = ex-data (R$ 0,095). Os juros ficaram estáveis (~7,45%), mas os fundos caíram juntos | **provento + mercado**; causa de mercado ainda **indefinida** (hipótese: tributação de LCI/LCA dentro de FIIs no PL 6.155, não verificada) |
| **26/10–14/12** | **−9,5%** | **−12,7%** | | |

**O que o caso ensina**
1. **A pergunta certa** é "quanto foi de todo mundo, quanto foi o provento e quanto foi só deste fundo?". Sem a cesta de comparação, "o MXRF11 despencou" vira pânico. Com ela, aparece que **ele caiu menos que os pares** no período.
2. **Juros longos mandam no preço do FII no curto prazo**, inclusive no de papel: o IPCA+ subiu, a cota caiu; o IPCA+ caiu, a cota subiu. Isso mexe no **preço**, não no que os CRIs pagam.
3. **No dia ex-provento a cota cai pelo valor do provento.** Não é perda: o dinheiro foi para o seu bolso.
4. **O fundamento apareceu num dia só:** o dia seguinte ao relatório que mostrou resultado abaixo da distribuição. É o que a seção 2 ensina.
5. **Uma notícia achada depois explica qualquer gráfico.** Primeiro o número, depois a notícia, e ela só vale se bater com o dado.

Fontes: B3 COTAHIST 2026 (uso pessoal) · Tesouro Transparente, PrecoTaxaTesouroDireto · Fundos.NET, documentos 1365016, 1367646, 1397211 · Melhor Investimento, queda do IFIX de 26/10 (https://melhorinvestimento.net/noticias/fundos-imobiliarios-ifix-queda-eleicao) · CNN Brasil, juros de 27/11 (https://www.cnnbrasil.com.br/economia/money/mercado/juros-futuros-hoje-27-novembro-2026/) · O Petróleo, MXRF11 em 04/11 (https://opetroleo.com.br/mxrf11-despenca-para-r-847-dividendos-elevados-compensam-os-riscos-do-fundo-imobiliario/).

## Exercício
Pegue o último relatório gerencial de um FII de papel no Fundos.NET (https://fnet.bmfbovespa.com.br) e responda: (1) DY de 12 meses; (2) distribuiu mais ou menos do que lucrou no último mês? (3) P/VP; (4) prêmio sobre o CDI líquido de hoje; (5) maior devedor em % do patrimônio.

## Checagem (≥ 80%)
1. Por que um DY de 18% pode ser um mau sinal? 2. O que acontece com um fundo que distribui acima do resultado por 6 meses? 3. Por que comparar o FII com o CDI **líquido** e não com o bruto? 4. Num fundo IPCA+, por que parte do provento não é renda de verdade? 5. Uma cota caiu 5% num dia. Que três coisas você confere antes de concluir que o fundo piorou?

## Decisões do dono que esta aula registrou
- (pendente) prêmio exigido para FII de papel — benchmarks em `10`.
