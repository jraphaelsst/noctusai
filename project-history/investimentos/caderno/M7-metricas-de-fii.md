# M7 · FII II — as métricas (aula em construção)

> Caderno do curso, escrito **para quem nunca investiu**. Cresce conforme o dono estuda a própria carteira (decisão de 2026-12-15: carteira primeiro, curso em paralelo). Fonte técnica: `project-history/plans/escola-investimentos/02-metodo-de-analise-fii.md` e `10-benchmarks-premio-papel.md`. Exemplos com fundos reais são **caso de estudo, não recomendação**.
>
> **Regra da escola:** só se cobra o que foi ensinado (`escola/METODOLOGIA.md` §2). Toda pergunta do exercício e da checagem aponta a seção que a ensina.

## Objetivo da aula
Ao final, você consegue olhar os números de um fundo imobiliário e dizer: **de onde vem a renda, se ela vai continuar e se o preço está pagando o risco.**

## Pré-requisitos
M3 (o Tesouro e o CDI como régua) · M6 (o que é FII, tijolo × papel).
⚠️ **M3 e M6 ainda não foram escritas.** Até lá, esta aula explica na hora o que usa delas: tijolo × papel no §0 e o CDI líquido no §4.

## 0. Antes dos números: o que é o fundo e onde achar os dados
- **Tijolo × papel.** Fundo de **tijolo** é dono de imóveis (galpões, lajes, shoppings) e vive de aluguel. Fundo de **papel** empresta dinheiro para o mercado imobiliário comprando títulos de dívida, os **CRIs**, e vive dos juros. O MXRF11 é de papel.
- **Onde achar os números:** o **Fundos.NET** da B3 (https://fnet.bmfbovespa.com.br) guarda os documentos oficiais de todos os FIIs. Busque pelo nome do fundo e filtre pelo tipo:
  - **Relatório Gerencial** (mensal, escrito pela gestora): resultado do mês, quanto distribuiu, reserva, carteira e maiores devedores ou inquilinos.
  - **Informe Mensal** (padrão da CVM): patrimônio, valor patrimonial por cota, número de cotistas.
  - **Aviso aos Cotistas, Rendimentos e Amortizações**: valor do provento, data-base e data de pagamento.
- **Preço da cota:** no app da sua corretora, ou no site da B3.
- 🔴 **Crença errada:** "site de ranking basta". Sites de ranking copiam esses documentos e às vezes erram ou atrasam. Na dúvida, vale o documento oficial.

## 1. Dividend yield (DY) — e por que ele engana
- **O que é:** quanto o fundo pagou em 12 meses, dividido pelo preço da cota. Ex.: pagou R$ 1,14 no ano e a cota custa R$ 8,88 → DY = 1,14 ÷ 8,88 = **12,8%**. Os 12 proventos estão nos avisos de rendimentos (§0).
- 🔴 **Crença errada:** "DY alto = fundo bom". O DY **sobe sozinho quando o preço cai**, e o preço costuma cair porque o mercado viu um problema. Um DY de 18% pode ser um aviso, não um presente.
- **Pergunta certa:** o provento vem de renda **recorrente** (aluguel, juros) ou de algo que não se repete (venda de imóvel, garantia que acaba)?

## 2. Resultado × distribuição — a renda vai continuar?
- **Resultado** é o que o fundo ganhou no mês (aluguéis ou juros, menos despesas). **Distribuição** é o que ele pagou a você. Os dois aparecem no relatório gerencial (§0).
- Por lei, o FII distribui no mínimo 95% do lucro em caixa, apurado **por semestre** (Lei 8.668 art. 10). Desde 2024, a CVM mede esse mínimo **somando tudo desde o início do fundo**. Pagar todo mês é costume, não obrigação. Num mês o fundo pode pagar mais do que ganhou, usando a reserva. O que a lei proíbe é **adiantar renda que ainda não entrou** (art. 12).
- Se o fundo paga **mais do que lucra** por vários meses, está gastando a reserva → **corte à vista**.
- **Caso real:** o MXRF11 pagou R$ 0,095 por cota em out/2026, com resultado de R$ 0,098. Mas de julho a outubro distribuiu R$ 213,8 mi contra R$ 207,3 mi de resultado, com uma reserva de só R$ 0,018 por cota. O provento já tinha caído de R$ 0,10 para R$ 0,095.

### 2.1 Pergunta de aluno: "pagar mais não é melhor?"
Pergunta feita pelo dono em 15/12/2026: *"por que distribuir acima do resultado torna o fundo fraco? não deveria ser o contrário?"*
- O provento alto mostra o que o fundo **pagou**, não o que ele **gera**. A diferença sai da reserva ou do próprio patrimônio, ou seja, do dinheiro do cotista.
- A reserva acaba, vem o corte, e o mercado vende **antes** do anúncio. Manter o provento alto artificialmente ("alisar") adia a má notícia, não a resolve.
- **Sinal saudável:** resultado ≥ distribuição, com a sobra indo para a reserva.

### 2.2 A régua: tempo × reserva × distribuição
Contar meses sozinho engana: dois meses pagando muito acima sem reserva é pior que seis meses pagando um pouco acima com reserva grande. A régua junta as três coisas:

> **meses de fôlego = reserva por cota ÷ (distribuição − resultado) por mês**

- **MXRF11 (out/2026):** reserva ~R$ 0,018; diferença ~R$ 0,001 a 0,002 por mês → **9 a 18 meses de fôlego**. Isso é **atenção**, não fragilidade. E o corte para R$ 0,095 deixou a distribuição abaixo do resultado: a reserva voltou a crescer.
- **Fundo hipotético:** reserva de R$ 0,01 e diferença de R$ 0,02 por mês → **meio mês**. O corte é questão de semanas.
- O que acompanhar mês a mês: a diferença está **diminuindo** (o gestor está ajustando) ou **crescendo** (a renda está piorando)?
- 🔴 **A régua sozinha também engana.** O que importa é **de onde vem o buraco e o que enche a reserva de volta**:
  - **Buraco cíclico** (IPCA baixo num mês, carência de um CRI) passa: o KNIP11 pagou acima do resultado em 4 de 6 meses (set/24–fev/25), tinha reserva de ~10× o buraco e se recuperou **sem corte**.
  - **Buraco estrutural** (a renda recorrente ficou menor que o provento) acaba em corte. O XPML11 pagou acima do recorrente por **29 meses**, enchendo a reserva com **venda de imóveis**, que não se repete. Cortou de R$ 0,92 para R$ 0,80 em nov/2026, mesmo com ~2,4 meses de fôlego.
  - **Emissão de cotas dilui a reserva:** mais cotas dividindo a mesma reserva.
- **Por isso, a leitura completa tem três camadas:**
  1. **Payout de 12 meses** (distribuído ÷ resultado **recorrente**, sem ganho de venda): acima de 100% acende o alerta.
  2. **Meses de fôlego:** quanto tempo a reserva aguenta.
  3. **Origem:** inflação ou carência são toleráveis; vacância, calote ou dependência de vendas não são.
- **Em estudo:** os números de corte, como o máximo de payout e o mínimo de meses de fôlego, ainda não foram decididos (M8). O mercado não tem régua pronta; pesquisa completa em `project-history/plans/escola-investimentos/11-distribuicao-x-resultado.md`.

## 3. P/VP — preço × valor do patrimônio
- **VP/cota:** o patrimônio do fundo dividido pelo número de cotas (MXRF11: R$ 9,16). Está no informe mensal (§0).
- **P/VP:** preço ÷ VP. Abaixo de 1 = você paga menos do que o patrimônio "vale no papel".
- 🔴 **Crença errada:** "P/VP < 1 = barato". Pode ser que o mercado não acredite no valor do patrimônio (laudo otimista, crédito ruim).
- **Achado da nossa pesquisa (15/12/2026):** nos fundos de papel, **quase todo o ganho acima do CDI vem de comprar com desconto**. Comprado a P/VP 1,0, um fundo de papel hoje rende mais ou menos o CDI líquido.

## 4. O prêmio — o FII está pagando o risco?
- **Régua:** o que você ganharia sem risco de bolsa. O **CDI** é a taxa de referência dos empréstimos entre bancos, e um investimento simples de renda fixa (CDB, Tesouro Selic) rende perto dele. CDI 13,65% menos 15% de IR = **11,60% líquido**. O FII é isento para pessoa física, então se compara com o líquido.
- **Prêmio** = DY − CDI líquido. MXRF11 a R$ 8,53 (15/12/2026): ~**+2,6 pontos**.
- **Por que exigir prêmio:** a cota oscila (o MXRF11 já caiu 22% num mês), o crédito pode dar calote (caso Gramado Parks, 2023: fundos caíram até 18% num dia), e há taxa de gestão.
- **Conta para guardar:** anos para recuperar uma queda ≈ queda ÷ prêmio. Queda de 10% com prêmio de 1,5 ponto ≈ **6,7 anos**.

## 5. Métricas de tijolo (resumo; aula própria quando a carteira chegar lá)
Vacância física × financeira · inadimplência · prazo médio dos contratos (WALT) · contrato típico × atípico · concentração por inquilino · cap rate.

## 6. Métricas de papel
- **Indexador:** CRI **CDI+** paga CDI mais um spread e acompanha a Selic. CRI **IPCA+** paga inflação mais um spread e acompanha a inflação.
- **Por que, no IPCA+, parte do provento não é renda de verdade:** se a inflação foi 5% no ano, o dinheiro que você investiu perdeu 5% de poder de compra. A parcela do provento que vem da correção pela inflação **só repõe essa perda**. Gastar essa parte é ir comendo o próprio capital aos poucos. Renda de verdade é o que sobra acima da inflação, o spread. Ex.: um CRI IPCA + 7% com inflação de 5% rende ~12% no ano, mas só ~7% é ganho real.
- **Spread:** quanto o CRI paga acima do indexador (MXRF11: ~2,13 pontos sobre a média da carteira).
- **LTV:** dívida ÷ valor da garantia. Quanto menor, mais folga se o devedor não pagar (MXRF11: 60%).
- **Maior devedor em % do patrimônio:** quanto o fundo perde se um único devedor quebrar. Aparece no relatório gerencial (§0). MXRF11: 4,86%.
- **High grade × high yield:** devedor de primeira linha, que paga menos e é mais seguro, contra devedor arriscado, que paga mais.

## 7. Caso: por que a cota do MXRF11 caiu (out–dez/2026)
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

**Por que a cota cai no dia ex-provento:** quem compra a partir da ex-data não recebe mais aquele provento. Por isso a cota abre mais barata, mais ou menos no valor do provento. Não é perda: o dinheiro foi para o bolso de quem tinha a cota na data-base.

**Por que juros mexem no preço:** quando o Tesouro passa a pagar mais, ninguém aceita receber de um FII o mesmo de antes pelo mesmo preço. A cota cai até o rendimento voltar a valer a pena. Quando os juros caem, acontece o contrário.

**As três conferências antes de concluir que o fundo piorou:**
1. **Os fundos parecidos caíram junto?** Se sim, e os juros do Tesouro subiram no dia, é **mercado (macro)**, não o fundo.
2. **Era ex-data?** Se a queda tem mais ou menos o tamanho do provento, é **mecânica**, não perda.
3. **Saiu comunicado ou relatório na véspera?** Se o fundo caiu **mais** que os parecidos logo depois de um documento, aí sim é **fundamento**: leia o documento.

**O que o caso ensina**
1. **A pergunta certa** é "quanto foi de todo mundo, quanto foi o provento e quanto foi só deste fundo?". Sem a cesta de comparação, "o MXRF11 despencou" vira pânico. Com ela, aparece que **ele caiu menos que os pares** no período.
2. **Juros longos mandam no preço do FII no curto prazo**, inclusive no de papel. Isso mexe no **preço**, não no que os CRIs pagam.
3. **O fundamento apareceu num dia só:** o dia seguinte ao relatório que mostrou resultado abaixo da distribuição. É o que o §2 ensina.
4. **Uma notícia achada depois explica qualquer gráfico.** Primeiro o número, depois a notícia, e ela só vale se bater com o dado.

Fontes: B3 COTAHIST 2026 (uso pessoal) · Tesouro Transparente, PrecoTaxaTesouroDireto · Fundos.NET, documentos 1365016, 1367646, 1397211 · Melhor Investimento, queda do IFIX de 26/10 (https://melhorinvestimento.net/noticias/fundos-imobiliarios-ifix-queda-eleicao) · CNN Brasil, juros de 27/11 (https://www.cnnbrasil.com.br/economia/money/mercado/juros-futuros-hoje-27-novembro-2026/) · O Petróleo, MXRF11 em 04/11 (https://opetroleo.com.br/mxrf11-despenca-para-r-847-dividendos-elevados-compensam-os-riscos-do-fundo-imobiliario/).

## Exercício
Pegue o último relatório gerencial de um FII de papel no Fundos.NET (→ §0) e responda:
1. DY de 12 meses (→ §1, §0).
2. Distribuiu mais ou menos do que lucrou no último mês? Quantos meses de fôlego a reserva dá? (→ §2, §2.2)
3. P/VP (→ §3).
4. Prêmio sobre o CDI líquido de hoje (→ §4).
5. Maior devedor em % do patrimônio (→ §6).

## Checagem (≥ 80%)
1. Por que um DY de 18% pode ser um mau sinal? (→ §1)
2. O que acontece com um fundo que distribui acima do resultado por 6 meses? Por que a resposta depende da reserva **e** da origem do buraco? (→ §2, §2.2)
3. Por que comparar o FII com o CDI **líquido** e não com o bruto? (→ §4)
4. Num fundo IPCA+, por que parte do provento não é renda de verdade? (→ §6)
5. Uma cota caiu 5% num dia. Que três coisas você confere antes de concluir que o fundo piorou? (→ §7)

## Decisões do dono que esta aula registrou
- (pendente) prêmio exigido para FII de papel; benchmarks em `10`.
- (em estudo, 15/12/2026) tolerância a distribuição acima do resultado: o dono quer a régua **tempo × reserva × distribuição** (§2.2). O número de meses será decidido depois da pesquisa.
