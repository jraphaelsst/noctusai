# M7 · FII II — as métricas (aula em construção)

> Caderno do curso, escrito **para quem nunca investiu**. Cresce conforme o dono estuda a própria carteira (decisão de 2026-12-15: carteira primeiro, curso em paralelo). Fonte técnica: `project-history/plans/escola-investimentos/02-metodo-de-analise-fii.md`, `05-valuation-e-preco-justo.md`, `10-benchmarks-premio-papel.md` e `11-distribuicao-x-resultado.md`. Caso principal: relatório gerencial do MXRF11 de outubro/2026, Fundos.NET id 1399950 (https://fnet.bmfbovespa.com.br/fnet/publico/exibirDocumento?id=1399950&cvm=true, lido em 15/12/2026). Exemplos com fundos reais são **caso de estudo, não recomendação**.
>
> **Regra da escola:** só se cobra o que foi ensinado (`escola/METODOLOGIA.md` §2). Toda pergunta do exercício e da checagem aponta a seção que a ensina.

## Objetivo da aula
Ao final, você consegue olhar os números de um fundo imobiliário e dizer: **de onde vem a renda, se ela vai continuar e se o preço está pagando o risco.**

### Objetivos: ao final, você consegue…
| # | Objetivo | Verbo | Onde se ensina |
|---|---|---|---|
| O1 | explicar por que um DY alto pode ser um aviso, e não um presente | explicar | §1 |
| O2 | separar renda recorrente de não recorrente e calcular o DY recorrente ao lado do DY "de tela" | diferenciar, calcular | §1.1, §8 |
| O3 | comparar resultado com distribuição e calcular o payout de 12 meses e os meses de fôlego | calcular | §2, §2.2 |
| O4 | decidir se um buraco entre resultado e distribuição é cíclico ou estrutural | decidir | §2.2 |
| O5 | calcular o P/VP e criticar a ideia de que "P/VP abaixo de 1 é barato" | calcular, criticar | §3, §6.2 |
| O6 | calcular o prêmio sobre o CDI líquido, sempre na mesma conta, e o preço justo de um FII de papel | calcular, decidir | §4, §4.1, §4.2 |
| O7 | diferenciar vacância física de financeira e calcular as duas, com a inadimplência | diferenciar, calcular | §5.1, §5.2 |
| O8 | calcular o cap rate e o preço por m² de um FII de tijolo e comparar com o Tesouro IPCA+ | calcular | §5.3 |
| O9 | explicar o que é alavancagem num FII e encontrar a dívida nos documentos | explicar, encontrar | §5.4, §8 |
| O10 | explicar indexador, spread, LTV, concentração, taxa de aquisição × marcação e duration de uma carteira de CRIs | explicar, interpretar | §6, §6.1, §6.2 |
| O11 | interpretar uma queda de cota com as três conferências | interpretar | §7 |
| O12 | encontrar cada número desta aula no relatório gerencial, no informe mensal e no aviso de rendimentos | encontrar | §8 |

## Pré-requisitos
- **M3:** a régua (CDI líquido, Tesouro IPCA+, taxa real, marcação a mercado).
- **M6:** o que é FII, tijolo × papel, data-com e ex-data, imposto, onde achar os documentos.

## 0. Revisão rápida
Tijolo vive de aluguel, papel vive de juros de CRIs (M6 §2). Os números desta aula saem do **relatório gerencial**, do **informe mensal** e dos **avisos de rendimentos** no Fundos.NET (M6 §6). A régua de comparação é o CDI líquido (M3 §4).

## 1. Dividend yield (DY) — e por que ele engana
- **O que é:** quanto o fundo pagou em 12 meses, dividido pelo preço da cota. Ex.: pagou R$ 1,14 no ano e a cota custa R$ 8,88 → DY = 1,14 ÷ 8,88 = **12,8%**. Os 12 proventos estão nos avisos de rendimentos (M6 §6).
- 🔴 **Crença errada:** "DY alto = fundo bom". O DY **sobe sozinho quando o preço cai**, e o preço costuma cair porque o mercado viu um problema. Um DY de 18% pode ser um aviso, não um presente.
- **Pergunta certa:** o provento vem de renda **recorrente** (aluguel, juros) ou de algo que não se repete (venda de imóvel, garantia que acaba)?

### 1.1 Recorrente × não recorrente: o DY "de tela" e o DY recorrente
**Pergunta de abertura:** dois fundos pagaram R$ 1,00 por cota este mês. Os dois vão pagar R$ 1,00 no mês que vem?

- **Renda recorrente** é a que se repete porque o fundo continua dono do ativo: **aluguel** (tijolo), **juros e correção dos CRIs** (papel) e o rendimento do caixa aplicado.
- **Renda não recorrente** entra uma vez, ou por um prazo marcado, e depois acaba:
  - **ganho na venda de um imóvel**: o fundo vendeu por mais do que pagou e repassa o lucro;
  - **ganho na venda de CRIs ou de cotas de outros FIIs**, comum nos fundos de papel e nos FoF;
  - **multa** paga por um inquilino que saiu antes do fim do contrato;
  - **renda mínima garantida (RMG):** o vendedor do imóvel, ou a construtora, garante ao fundo um valor combinado por um tempo. "Durante o período da garantia, o fundo recebe um valor previamente estabelecido"; quando ela acaba, o provento passa a depender do aluguel de verdade. É comum em fundos de desenvolvimento, e esses pagamentos "podem ser provenientes de fundos próprios dos cotistas", ou seja, às vezes é o seu próprio dinheiro voltando.
- **Um caso de fronteira:** um **contrato antigo com aluguel acima do mercado** é recorrente **até vencer**. Na renegociação, o aluguel pode cair.
- **Amortização não é renda.** É o fundo devolvendo parte do capital, por exemplo depois de vender um imóvel. O aviso de "Rendimentos e Amortizações" (M6 §6) diz qual dos dois é o valor.

Fontes: Bora Investir (B3), "Existe um dividend yield mínimo para investir em FIIs?", Lana Santos, 07/07/2026 (https://borainvestir.b3.com.br/tipos-de-investimentos/renda-variavel/fundos-investimento/existe-um-dividend-yield-minimo-para-investir-em-fiis/) · Bora Investir, glossário "Fundos de desenvolvimento", 14/06/2024 (https://borainvestir.b3.com.br/glossario/fundos-de-desenvolvimento/). Ambas lidas em 15/12/2026.

**As duas contas:**

> **DY de tela** = proventos de 12 meses ÷ preço da cota
>
> **DY recorrente** = (proventos de 12 meses − a parte paga com renda não recorrente) ÷ preço da cota

Se o relatório não separa as duas rendas, use, mês a mês, **o menor valor entre o provento e o resultado recorrente**.

⚠️ **Cuidado com o nome.** O plano do curso chama o DY recorrente de "DY real". Aqui ele se chama **recorrente** para não confundir com **taxa real**, que é o ganho acima da inflação (M3 §1). Num fundo IPCA+ existe ainda uma terceira leitura: parte da renda recorrente é só inflação repassada (§6).

**Exemplo resolvido (fundo hipotético).** O Fundo A tem cota de R$ 100 e pagou R$ 1,00 por mês durante 12 meses.
1. DY de tela = 12 × 1,00 ÷ 100 = **12%**.
2. O relatório mostra: aluguéis menos despesas = R$ 0,80 por cota por mês. Os outros R$ 0,20 vieram do lucro com a venda de um galpão, R$ 2,40 por cota, repartido em 12 meses.
3. DY recorrente = 12 × 0,80 ÷ 100 = **9,6%**.
4. Contra o CDI líquido de 11,60% (§4): pelo DY de tela, o prêmio parece **+0,4 ponto**; pelo recorrente, é **−2,0 pontos**. Quando o lucro da venda acabar, ou o provento cai para perto de R$ 0,80, ou o fundo vende outro imóvel.

**Caso real: MXRF11, outubro/2026** (relatório gerencial, Fundos.NET id 1399950):
- Resultado caixa: R$ 55,40 milhões, ou **R$ 0,098 por cota**. Pagou R$ 0,095.
- No mesmo mês, o fundo **vendeu CRIs com ganho de capital de R$ 3,7 milhões**, e esse ganho entra nas receitas de CRI (a nota de rodapé da tabela diz que a receita de CRI "considera… ganhos e perdas de capital").
- Tirando o ganho: (55,40 − 3,7) ÷ 567,2 milhões de cotas ≈ **R$ 0,091 por cota**, abaixo dos R$ 0,095 pagos. Pela leitura conservadora, o fundo pagou cerca de **104% do resultado recorrente** naquele mês. A conta é aproximada: o IR sobre esse ganho está dentro das despesas.

**Julgamento: quem diz o que é recorrente?**
- O gestor do MXRF11 descreve a estratégia como "potencial relevante de **ganho de capital recorrente** via operações no mercado secundário". Sobre as permutas, que pagam de forma irregular, ele diz que esses fluxos "não devem ser enquadrados como esporádicos, ou não recorrentes".
- Essa é a versão do gestor, e ela pode estar certa para quem gira a carteira bem. Só que um ganho que depende de **vender bem** some quando o mercado vai mal: outubro/2026 foi um mês de juros subindo.
- **Leitura conservadora:** conte como recorrente só juros, correção e aluguel. Olhe a janela de 12 meses, porque permuta é irregular por natureza. Faça as duas contas e veja quanto muda.

🔴 **Crença errada:** "se o fundo pagou, é renda". O XPML11 pagou acima do recorrente por 29 meses, enchendo a reserva com venda de imóveis, e cortou o provento em nov/2026 (§2.2).

**O que você abre mão:** separar o recorrente dá trabalho, e às vezes o relatório não separa. A leitura conservadora pode deixar de fora um fundo bom que ganha dinheiro girando a carteira com competência.

## 2. Resultado × distribuição — a renda vai continuar?
- **Resultado** é o que o fundo ganhou no mês (aluguéis ou juros, menos despesas). **Distribuição** é o que ele pagou a você. Os dois aparecem no relatório gerencial (M6 §6).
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

- **MXRF11 (out/2026):** reserva ~R$ 0,018; diferença ~R$ 0,001 a 0,002 por mês → **9 a 18 meses de fôlego**. Isso é **atenção**, não fragilidade. O corte para R$ 0,095 deixou a distribuição abaixo do resultado **total** de outubro (R$ 0,098). Mas, sem o ganho de capital com venda de CRIs daquele mês, o resultado **recorrente** cai para ~R$ 0,091, abaixo do que foi pago (§1.1). Por essa leitura, o buraco não fechou. Qual das duas leituras vale é decisão em aberto (ver "Decisões").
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
- **VP/cota:** o patrimônio do fundo dividido pelo número de cotas (MXRF11: R$ 9,16). Está no informe mensal (M6 §6).
- **P/VP:** preço ÷ VP. Abaixo de 1 = você paga menos do que o patrimônio "vale no papel".
- 🔴 **Crença errada:** "P/VP < 1 = barato". Pode ser que o mercado não acredite no valor do patrimônio (laudo otimista, crédito ruim).
- **Achado da nossa pesquisa (15/12/2026):** nos fundos de papel, **quase todo o ganho acima do CDI vem de comprar com desconto**. Comprado a P/VP 1,0, um fundo de papel hoje rende mais ou menos o CDI líquido.

## 4. O prêmio — o FII está pagando o risco?
- **Régua:** o que você ganharia sem risco de bolsa (M3 §4). CDI 13,65% menos 15% de IR = **11,60% líquido**. O FII é isento para a pessoa física (M6 §4), então se compara com o líquido.
- **Prêmio** = DY − CDI líquido. MXRF11 a R$ 8,53 (15/12/2026): ~**+2,6 pontos** na conta composta, a usada em `10`; na soma simples, ~**+1,8 ponto**. A diferença está explicada no §4.1.
- **Por que exigir prêmio:** a cota oscila (o MXRF11 já caiu 22% num mês), o crédito pode dar calote (caso Gramado Parks, 2023: fundos caíram até 18% num dia), e há taxa de gestão.
- **Conta para guardar:** anos para recuperar uma queda ≈ queda ÷ prêmio. Queda de 10% com prêmio de 1,5 ponto ≈ **6,7 anos**.

### 4.1 Uma conta só: DY simples × DY composto
O mesmo provento dá dois DYs diferentes, conforme a conta:
- **Soma simples:** 12 × R$ 0,095 = R$ 1,14 por ano; 1,14 ÷ 8,53 = **13,4%**. É o que você recebe se gastar cada provento.
- **Composta:** (1 + 0,095 ÷ 8,53)¹² − 1 ≈ **14,2%**. Supõe que cada provento é reinvestido rendendo o mesmo. O relatório do MXRF11 faz assim: "1,07%" ao mês vira "13,62%" ao ano.
- A diferença, ~0,8 ponto, é maior que muitos prêmios. **Regra:** compare tudo na mesma conta e diga qual usou. A tabela do §4.2 usa a soma simples.

### 4.2 Preço justo de um FII de papel
**Pergunta de abertura:** até que preço vale a pena pagar pela cota?

O raciocínio é o do §4 de trás para a frente: em vez de perguntar "qual prêmio este preço me dá?", você escolhe o prêmio que exige e calcula o preço.

> **preço justo = provento esperado em 12 meses ÷ (CDI líquido + prêmio exigido)**

**Exemplo: MXRF11.** Provento de R$ 0,095 por mês, ou R$ 1,14 por ano; CDI líquido de 11,60% (`05` §4c):

| Prêmio exigido | Rendimento exigido | Preço justo |
|---|---:|---:|
| 0 | 11,60% | R$ 9,83 |
| 1,0 ponto | 12,60% | R$ 9,05 |
| **1,5 ponto** | 13,10% | **R$ 8,70** |
| **2,0 pontos** | 13,60% | **R$ 8,38** |
| 3,0 pontos | 14,60% | R$ 7,81 |

- **Leitura:** a R$ 8,53 (15/12/2026), o preço fica entre o justo de 1,5 e o de 2,0 pontos, a mesma resposta do §4.1 na soma simples (~1,8).
- **O provento pesa mais que o prêmio.** Com prêmio de 2 pontos, se o provento cair de R$ 0,095 para R$ 0,090, o preço justo vai de R$ 8,38 para R$ 7,94: queda de R$ 0,44. Subir o prêmio de 1,5 para 2,0 pontos derruba só R$ 0,32. Por isso o provento esperado precisa ser o **recorrente** (§1.1), e não o último pagamento repetido. Se o CDI cair, a renda dos CRIs CDI+ cai junto (§6).
- **E o "preço-teto de Bazin"** (dividendo ÷ 6%)? É a mesma conta com um rendimento exigido fixo de 6%, que ignora um CDI de 13,65%. Serve de filtro, não de preço justo (`05` §3).
- 🔴 **Crença errada:** "o preço justo é o preço certo". Ele vale o que valem as duas premissas: o provento que você projetou e o prêmio que escolheu.
- **O que você abre mão:** um prêmio exigido alto protege contra erro, mas pode deixar você de fora por muito tempo. Um prêmio baixo deixa você entrar, mas paga pouco pelo risco do §4.
- **Qual prêmio exigir** é decisão do dono, ainda em aberto. As faixas do mercado em 15/12/2026 estão em `10` §4.

## 5. Métricas de tijolo (resumo; aula própria quando a carteira chegar lá)
Vacância física × financeira · inadimplência · prazo médio dos contratos (WALT) · contrato típico × atípico · concentração por inquilino · cap rate.

O básico de quatro delas vem abaixo. A aula de tijolo aprofunda.

### 5.1 Vacância física × vacância financeira
**Pergunta de abertura:** um galpão com 20% da área vazia perde 20% do aluguel?

- **Vacância física** = área vaga ÷ área total.
- **Vacância financeira** = aluguel que deixa de entrar por causa da área vaga ÷ aluguel que entraria com tudo alugado.
- As duas são **convenção de mercado**: não achamos definição oficial da CVM ou da B3 (`02` §4). Cada gestora pode calcular de um jeito; leia a nota do relatório.

**Exemplo (hipotético).** Um galpão de 10.000 m² com três módulos:

| Módulo | Área | Aluguel por m² | Aluguel por mês |
|---|---:|---:|---:|
| A | 5.000 m² | R$ 30 | R$ 150 mil |
| B | 3.000 m² | R$ 30 | R$ 90 mil |
| C (perto da rodovia) | 2.000 m² | R$ 60 | R$ 120 mil |
| **Total** | 10.000 m² | | **R$ 360 mil** |

- **Se o C fica vago:** física = 2.000 ÷ 10.000 = **20%**; financeira = 120 ÷ 360 = **33,3%**. O espaço vago é o mais caro, então a financeira passa a física.
- **Se o B fica vago:** física = 3.000 ÷ 10.000 = **30%**; financeira = 90 ÷ 360 = **25%**.
- **O que dói no provento é a financeira.** A física diz quanto falta alugar; a financeira, quanto de renda falta.
- **Onde achar:** no relatório gerencial dos fundos de tijolo. "Esse número está disponível nos relatórios gerenciais" (Bora Investir, "Como avaliar a carteira de um FII de tijolo", 27/05/2024, https://borainvestir.b3.com.br/tipos-de-investimentos/renda-variavel/fundos-investimento/como-avaliar-a-carteira-de-um-fii-de-tijolo/, lido em 15/12/2026).
- **Julgamento:** olhe a **tendência**, não um mês só. "Todo imóvel vai ficar vago em algum momento"; vaga longa é que é ponto de atenção (mesma fonte). Uma área vaga também pode virar renda nova se for alugada.

### 5.2 Inadimplência
- **Inadimplência** = aluguel cobrado e não pago ÷ aluguel cobrado. Diferente da vacância: o espaço está alugado, mas o inquilino não pagou.
- **Exemplo (o mesmo galpão, com o C vago):** o fundo cobrou R$ 240 mil de A e B, e o B atrasou os R$ 90 mil → inadimplência = 90 ÷ 240 = **37,5%** naquele mês.
- **Concentração agrava:** com um inquilino só, um atraso para o provento inteiro. Um fundo em que um único inquilino responde por ~80% da receita é o exemplo de risco citado pela Bora Investir (fonte do §5.1).
- Atraso no pagamento de rendimentos e vacância significativa são exemplos de **fato relevante**, que o fundo tem de comunicar (Res. CVM 175, Anexo III, art. 40, §1º; `11` §1).
- No papel, o equivalente é o **devedor do CRI que atrasa** (o caso Gramado Parks do §4).

### 5.3 Cap rate e preço por m²
**Pergunta de abertura:** quanto de aluguel por ano você está "comprando" com o preço de hoje?

- **NOI** (renda operacional líquida): aluguel recebido menos os custos do imóvel que ficam com o fundo, como condomínio e IPTU de área vaga.
- **Valor do fundo para o mercado:** preço da cota × número de cotas, mais a dívida, menos o caixa.
- **Cap rate implícito** = NOI de 12 meses ÷ valor do fundo para o mercado.
- **Preço por m²** = valor do fundo para o mercado ÷ área bruta locável (ABL).

**Exemplo (hipotético, `05` §4a):** 10 milhões de cotas a R$ 100, caixa de R$ 20 milhões, sem dívida, NOI de R$ 85 milhões, laudo de R$ 1.100 milhões, ABL de 100.000 m².
1. Valor para o mercado = 1.000 + 0 − 20 = R$ 980 milhões.
2. Cap rate implícito = 85 ÷ 980 = **8,67%**. Pelo laudo: 85 ÷ 1.100 = 7,73%.
3. Preço por m² = 980 milhões ÷ 100.000 = **R$ 9.800 por m²**.

- **Contra o quê comparar:** como o aluguel costuma ser corrigido pela inflação, o cap rate é parecido com um rendimento **real**. A comparação natural é com o Tesouro IPCA+, IPCA + 7,49% em 14/12/2026 (M3 §3). No exemplo, 8,67 − 7,49 ≈ **1,2 ponto** a mais, por um imóvel que pode ficar vago.
- **Leitura:** o mercado pede cap rate maior que o do laudo, ou seja, desconfia do laudo ou exige mais retorno. É o P/VP do §3 visto pelo aluguel.
- **Preço por m²** se compara com quanto custaria construir um imóvel igual hoje. Esse custo de reposição ainda não foi pesquisado [não verificado]; fica para a aula de tijolo.

### 5.4 Alavancagem: o fundo também deve dinheiro
- **No tijolo**, aparece como **"obrigações por aquisição de imóveis"**: o fundo comprou um imóvel a prazo e deve as parcelas.
- **No papel**, aparece como **operações compromissadas**: o fundo pega dinheiro emprestado dando os próprios CRIs como garantia, para comprar mais CRIs.
- **A medida:** dívida ÷ patrimônio líquido, e **em que indexador** está a dívida.
- **Por que importa:** a parcela vem antes do provento. Se a renda cai e a parcela não, o provento é cortado. Dívida em CDI fica mais cara com a Selic alta.
- **Exemplo (hipotético):** patrimônio de R$ 1 bilhão, dívida de R$ 250 milhões a CDI + 1%. Alavancagem = **25% do patrimônio**. Com o CDI a 13,65%, os juros são ~R$ 36,6 milhões por ano; se o CDI subir 2 pontos, ~R$ 5 milhões a mais por ano saem da renda que seria distribuída.
- **Onde achar:** nas **demonstrações financeiras** do fundo (Fundos.NET, M6 §6) e na linha **"despesas financeiras"** do fluxo de caixa do relatório gerencial (§8). No MXRF11, em out/2026, essa linha era **R$ 0**: o fundo não pagava juros de dívida.
- A M8 (pergunta 4) usa isso para julgar a solidez.

## 6. Métricas de papel
- **Indexador:** CRI **CDI+** paga CDI mais um spread e acompanha a Selic. CRI **IPCA+** paga inflação mais um spread e acompanha a inflação.
- **Por que, no IPCA+, parte do provento não é renda de verdade:** se a inflação foi 5% no ano, o dinheiro que você investiu perdeu 5% de poder de compra. A parcela do provento que vem da correção pela inflação **só repõe essa perda**. Gastar essa parte é ir comendo o próprio capital aos poucos. Renda de verdade é o que sobra acima da inflação, o spread. É a mesma ideia de taxa real (M3 §1). Ex.: um CRI IPCA + 7% com inflação de 5% rende ~12% no ano, mas só ~7% é ganho real.
- **Spread:** quanto o CRI paga acima do indexador. Ex.: o CRI HBR ComVem II, comprado pelo MXRF11 em out/2026, paga CDI + 2,75% ao ano, um spread de 2,75 pontos. O relatório também traz um **spread de crédito** da carteira, de 213 bps (§6.1).
- **LTV:** dívida ÷ valor da garantia. Quanto menor, mais folga se o devedor não pagar (MXRF11: 60%).
- **Maior devedor em % do patrimônio:** quanto o fundo perde se um único devedor quebrar. Aparece no relatório gerencial (M6 §6). MXRF11: 4,86%.
- **High grade × high yield:** devedor de primeira linha, que paga menos e é mais seguro, contra devedor arriscado, que paga mais.

### 6.1 O MXRF11 em números (relatório de out/2026)
| O que | Número | Como ler |
|---|---|---|
| Composição | CRI 73,5% · cotas de FIIs 13,3% · permutas 5,8% · caixa 7,3% | papel, com um pedaço híbrido (M6 §2) |
| Por indexador | **IPCA+/INCC+ 72,75%** · **CDI+ 12,88%** · FIIs 14,37% | a maior parte acompanha a inflação, não a Selic |
| Taxa média IPCA+/INCC+ | aquisição **8,53%** · marcação **9,60%** | juros subiram depois da compra (§6.2) |
| Taxa média CDI+ | aquisição 2,49% · marcação 2,56% | quase igual: CDI+ oscila pouco de preço |
| Spread de crédito | **213 bps** (CRIs + permutas, pela marcação) | 1 bp = 0,01 ponto → 213 bps = **2,13 pontos** |
| LTV médio | **60%** | a garantia pode cair 40% antes de deixar de cobrir a dívida |
| Maior CRI | Uberlândia Refrescos, **4,86% do PL**, IPCA + 7,75%, duration de 3,8 anos | se esse devedor quebrar, o fundo perde no máximo isso, antes de executar a garantia |
| Permutas | INCC+/IPCA+ 13,81%, duration de 3,14 anos | pagam mais, com risco de obra e de venda |
| VP/cota | R$ 9,16 (média de 12 meses: R$ 9,35) | caiu com a marcação (§6.2) |

- **Spread de 213 bps sobre o quê?** O relatório diz só "Spread de Crédito (Book de CRIs + Permutas) 213 bps", com a nota "*Considerando o MtM dos CRIs" (PDF relido em 2026-12-15). Não diz contra qual referência. Não pode ser sobre o IPCA puro, porque a taxa da carteira IPCA+ é 8,53%. O mais provável é a diferença sobre um título público de prazo parecido [não verificado: pergunte ao RI do fundo ou procure a nota metodológica].
- **LTV 60%:** a garantia vale 100, a dívida vale 60. Se o devedor não pagar, o fundo executa a garantia; ela pode perder até 40% de valor antes de faltar dinheiro.

Fonte de toda a tabela: relatório gerencial MXRF11 out/2026, Fundos.NET id 1399950 (https://fnet.bmfbovespa.com.br/fnet/publico/exibirDocumento?id=1399950&cvm=true, lido em 15/12/2026).

### 6.2 Taxa de aquisição × marcação, duration e o preço da cota
- **Taxa de aquisição:** a taxa a que o fundo comprou o CRI. **Taxa de marcação (MtM):** a taxa que o mercado pede hoje pelo mesmo CRI.
- É a regra da M3 §5: **a taxa sobe, o preço cai.** No MXRF11, a taxa média IPCA+ foi de 8,53% na compra para 9,60% na marcação. Os CRIs passaram a valer menos, e o VP/cota caiu de R$ 9,35 (média de 12 meses) para R$ 9,16.
- **O provento não muda com a marcação.** Ele vem do que os devedores pagam, em caixa. O VP muda. "Provento é caixa, VP é marcação" (`02` §5).
- **Duration** é o prazo médio, ponderado, em que o dinheiro do CRI volta. É o "prazo" da regra de bolso da M3 §5: **queda de preço ≈ duration × alta da taxa.** O maior CRI do MXRF11 tem duration de 3,8 anos: se a taxa pedida por ele subir 1 ponto, o valor dele cai ~3,8%.
- **A tabela de sensibilidade do relatório** mostra o outro lado, quem compra a cota:

| Cota no mercado | Desconto sobre o VP | Taxa IPCA+ implícita | Taxa CDI+ implícita |
|---:|---:|---:|---:|
| R$ 9,05 | −1,2% | 9,92% | 2,93% |
| R$ 8,90 | −2,9% | 10,33% | 3,42% |
| R$ 8,80 | −4,0% | 10,61% | 3,74% |

  Quem compra abaixo do VP leva a mesma carteira a uma taxa maior. A R$ 8,80, a carteira IPCA+ "rende" ~1 ponto a mais que a marcação de 9,60%. É o achado do §3: no papel, o prêmio vem do desconto. O relatório avisa que isso é estimativa, "não devendo de forma alguma" ser lido como promessa de rentabilidade.
- **Para quem quer ir além** (`05` §4b): P/VP justo ≈ 1 + (spread da carteira − spread que você exige) × duration. Spread 0,5 ponto abaixo do exigido, com duration de 4 anos → 1 − 0,005 × 4 = **0,98**.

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

**Por que a cota cai no dia ex-provento:** visto na M6 §3. Quem compra a partir da ex-data não recebe aquele provento, então a cota abre mais barata, mais ou menos no valor dele.

**Por que juros mexem no preço:** é a marcação a mercado da M3 §5 aplicada ao FII. Quando o Tesouro passa a pagar mais, ninguém aceita receber de um FII o mesmo de antes pelo mesmo preço. A cota cai até o rendimento voltar a valer a pena, e sobe quando os juros caem. No mesmo 26/10, o Prefixado 2031 caiu 10% e o IPCA+ 2035 caiu 9,4%.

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

## 8. Como ler um relatório gerencial, seção por seção
**Pergunta de abertura:** o relatório do MXRF11 tem 31 páginas. Por onde começar?

Cada gestora organiza o relatório do seu jeito, mas as peças se repetem. O mapa abaixo usa o relatório do MXRF11 de out/2026 (Fundos.NET id 1399950) e diz, para cada seção, o que ler e qual seção desta aula usa o número.

| # | Seção (nome no MXRF11) | O que ler | Usa em |
|---|---|---|---|
| 1 | **Destaques do Mês** (capa) | provento, yield do mês e anualizado, "% do CDI" com gross-up, patrimônio, VP/cota, nº de cotistas, taxa | §1, §3, §4.1 |
| 2 | **Comentário do Gestor** | o que comprou e vendeu, **ganhos de capital**, reserva, por que o resultado mudou | §1.1, §2 |
| 3 | **Resultado Financeiro e Distribuição de Rendimentos** (tabela de fluxo de caixa) | receitas por tipo, despesas, **resultado × rendimento distribuído**, nas colunas mês, semestre, ano e 12 meses; e as **notas de rodapé** | §1.1, §2, §2.2, §5.4 |
| 4 | **Composição do Resultado Caixa por mês** (gráfico) | 12 meses de resultado × distribuição: a diferença está crescendo ou diminuindo? | §2.2 |
| 5 | Rentabilidade e Mercado Secundário | cota de mercado × VP, volume negociado | §3 |
| 6 | **Composição do Portfolio** | tipo de ativo, indexador, taxa de aquisição × marcação, spread, LTV | §6, §6.1; tipo do fundo (M6 §6) |
| 7 | Taxas Médias & Tabela de Sensibilidade | taxa implícita para quem compra a cota a cada preço | §6.2 |
| 8 | **Tabela de CRIs** | devedor, **% do PL**, vencimento, indexador, taxa, duration, garantias | §6 (maior devedor), §6.1 |
| 9 | Seções por estratégia (Carteira FIIs, Permutas Financeiras) | de onde vem cada parte da renda | §1.1 |
| 10 | Disclaimers | avisos legais | — |

**Num fundo de tijolo**, as seções 6 a 8 viram: lista de imóveis, **vacância física e financeira**, **inadimplência**, calendário de vencimento de contratos e revisionais, e principais inquilinos (§5). Estrutura típica [análise: varia por gestora].

**Três detalhes que pegam o iniciante:**
1. **Leia as notas de rodapé da tabela de resultado.** É ali que o MXRF11 diz que a receita de CRI "considera… ganhos e perdas de capital" (§1.1).
2. **O "yield anualizado" da capa é composto** e usa o preço de fechamento do mês (§4.1). Com o preço de hoje, refaça a conta.
3. **O relatório é a versão do gestor.** Os números oficiais saem em outros documentos, todos no Fundos.NET (M6 §6):
   - **informe mensal** (padrão CVM, até 15 dias depois do mês): patrimônio, VP/cota, nº de cotistas;
   - **aviso de rendimentos**: valor, data-com e data de pagamento;
   - **demonstrações financeiras**, semestrais e auditadas: dívidas e lucro caixa oficial (§5.4).

   Prazos: Res. CVM 175, Anexo III, art. 36 (`02` §2).

**Ordem de leitura em 5 minutos:**
1. Destaques (1).
2. A tabela de resultado (3): resultado × distribuído no mês e em 12 meses.
3. O comentário do gestor (2), procurando as palavras "ganho de capital", "venda", "reserva" e "inadimplência".
4. Composição e tabela de CRIs, ou de imóveis (6, 8).
5. Anote os números numa planilha, mês a mês: a tendência vale mais que um mês só.

"Se o investidor não entende o relatório, é uma falha de comunicação da gestão, não do investidor" (Carol Borges, na matéria da Bora Investir de 27/05/2024 citada no §5.1).

## Teste da aula (opcional, 3 perguntas)
Para se autoavaliar. Não vale nota e não bloqueia nada. Gabarito no Anexo B.
1. **(B18)** Os fundos X e Y pagaram acima do resultado nos últimos 5 meses e têm ~4 meses de fôlego cada. No X, o buraco veio de um IPCA baixo; no Y, a renda de aluguel caiu porque um inquilino saiu, e a reserva vem sendo reposta com a venda de um imóvel. Qual dos dois preocupa mais, e o que você acompanha nos próximos relatórios? (→ §2.2, §1.1)
2. **(B24)** Tabela do relatório do MXRF11, em R$ milhões: resultado de 55,40 em out/26 e 574,40 em 12 meses; distribuído 53,88 em out/26 e 578,87 em 12 meses. Em outubro houve ganho de capital de R$ 3,7 milhões com venda de CRIs. Calcule o payout de 12 meses e diga se, em outubro, o fundo pagou acima ou abaixo do resultado **recorrente**. (→ §2.2, §1.1, §8)
3. **(B20)** Você exige 2,5 pontos de prêmio. Um fundo de papel deve pagar R$ 0,08 por mês nos próximos 12 meses, de renda recorrente, e a cota está a R$ 7,20. Compra, espera ou procura outro? Mostre a conta. (→ §4.2)

## Exercício: DY recorrente × DY de tela de um FII
Segue a trilha **exemplo resolvido → gêmeo → novo**:
- **Exemplo resolvido:** o Fundo A e o caso MXRF11 do §1.1.
- **Gêmeo:** pergunta B4 do banco, com outros números.
- **Novo:** escolha um FII e pegue o último relatório gerencial no Fundos.NET (→ M6 §6; como ler → §8). Responda:
  1. DY de tela de 12 meses (→ §1; os 12 proventos estão nos avisos de rendimentos, M6 §6).
  2. Resultado × distribuição no mês e em 12 meses: payout de 12 meses e meses de fôlego (→ §2, §2.2; tabela de resultado, §8 linha 3).
  3. No comentário do gestor e nas notas de rodapé, procure venda de imóvel, de CRI ou de cotas, multa e RMG. Quanto do provento veio daí? Calcule o **DY recorrente** (→ §1.1, §8).
  4. Compare os dois DYs com o CDI líquido de hoje, **na mesma conta** (→ §4, §4.1).
  5. P/VP (→ §3; VP/cota na capa do relatório ou no informe mensal, §8).
  6. Se for papel: maior devedor em % do PL, LTV e taxa de aquisição × marcação (→ §6, §6.1, §6.2). Se for tijolo: vacância física e financeira (→ §5.1).
  7. Se for papel: o preço justo com dois prêmios à sua escolha (→ §4.2).

## Checagem (≥ 80%)
Pontos de pausa durante a aula:
1. Por que um DY de 18% pode ser um mau sinal? (→ §1)
2. **Pausa depois do §1.1:** cite dois tipos de renda não recorrente e diga por que o DY de tela engana quando eles aparecem. (→ §1.1)
3. O que acontece com um fundo que distribui acima do resultado por 6 meses? Por que a resposta depende da reserva **e** da origem do buraco? (→ §2, §2.2)
4. Por que comparar o FII com o CDI **líquido** e não com o bruto? (→ §4; M3 §2)
5. **Pausa depois do §4.2:** se o provento esperado cai, o preço justo sobe ou cai? (→ §4.2)
6. **Pausa depois do §5.1:** por que a vacância financeira pode ser maior que a física? (→ §5.1)
7. Num fundo IPCA+, por que parte do provento não é renda de verdade? (→ §6)
8. Uma cota caiu 5% num dia. Que três coisas você confere antes de concluir que o fundo piorou? (→ §7; M6 §3)
9. **Pausa depois do §8:** em que seção do relatório você vê se o fundo pagou mais do que ganhou? (→ §8)

## Decisões do dono que esta aula registrou
- (pendente) prêmio exigido para FII de papel; benchmarks em `10`.
- (em estudo, 15/12/2026) tolerância a distribuição acima do resultado: o dono quer a régua **tempo × reserva × distribuição** (§2.2). O número de meses será decidido depois da pesquisa.
- (pendente, aberto nesta revisão) num fundo que gira a carteira como estratégia (ex.: MXRF11), o ganho de capital com venda de CRIs ou cotas **conta ou não** como recorrente na régua de payout (§1.1, §2.2)? A aula mostra as duas leituras e não escolhe.
- (pendente, aberto nesta revisão) DY em **soma simples ou composta** como padrão da carteira e dos benchmarks (§4.1). Hoje `05` usa a simples e `10` a composta.

---

## Anexo A · Mapa do assunto (para quem escreve o curso)
Feito pela skill `escola-conteudo-e-perguntas`, comparado com a linha M7 de `08-trilha-do-curso.md`. "Sai sabendo": DY, P/VP, vacância física × financeira, alavancagem, recorrente × não recorrente, ler relatório gerencial. Comparado com a C-Pro I 2.6.9–2.6.22 (ANBIMA, Programa detalhado C-Pro I, v1.2, vigência 01/01/2026, p. 22–23, https://www.anbima.com.br/data/files/9B/82/78/94/12793910A5947839EA2BA2A8/Programa-Detalhado-C-Pro-I.pdf, lido 2026-12-15). O programa traz **só os títulos** dos itens, sem conteúdo; a comparação é título a título: 2.6.9 tributação de FII (PF e PJ) → M6 §4 (PJ não é ensinada) · 2.6.9.1 principais indicadores → M7 §1–§6 · 2.6.10 objetivos e perfil de risco do investidor → **não coberto** em M6–M8 · 2.6.11 liquidez diária → M6 §7, M8 §6 · 2.6.12 governança, transparência e gestão → M8 §5 · 2.6.13 P/VP → M7 §3 · 2.6.14 vacância, inquilinos e contratos → M7 §5.1–§5.2, M6 §2.2, M8 §3.1 · 2.6.15 qualidade e localização → M8 §3.1 · 2.6.16 tamanho do patrimônio → M8 §6 · 2.6.17 diversificação → M6 §2.3, M8 §2 · 2.6.18 indexadores e benchmarks → M7 §4, §6.1 · 2.6.19 valorização incluindo proventos → só o retorno total do IFIX (M6 §5.1) · 2.6.20 high yield, high grade e middle risk → M7 §6, M8 §3.2 · 2.6.21 alavancagem → M7 §5.4 · 2.6.22 taxas → M6 §0.1.

**1. Conceitos**
- DY → §1
- recorrente × não recorrente, RMG, multa, amortização → §1.1
- resultado × distribuição, reserva, regra dos 95% → §2
- payout e meses de fôlego → §2.2
- P/VP e VP/cota → §3
- prêmio e régua → §4
- preço justo → §4.2
- vacância física e financeira → §5.1
- inadimplência → §5.2
- NOI, cap rate e preço por m² → §5.3
- alavancagem → §5.4
- indexador, spread, LTV, concentração, high grade × high yield → §6
- bps → §6.1
- taxa de aquisição × marcação e duration → §6.2
- três conferências → §7
- estrutura do relatório → §8

**2. Números e fórmulas**
- DY de tela e DY recorrente → §1, §1.1
- meses de fôlego → §2.2
- payout de 12 meses → §2.2
- P/VP → §3
- prêmio → §4
- anos para recuperar uma queda → §4
- DY simples × composto → §4.1
- preço justo → §4.2
- vacâncias e inadimplência → §5.1, §5.2
- cap rate e R$/m² → §5.3
- dívida ÷ PL → §5.4
- bps em pontos, folga do LTV → §6.1
- queda ≈ duration × taxa → §6.2
- P/VP justo com duration → §6.2

**3. Procedimentos**
- achar os documentos → M6 §6
- ler o relatório seção por seção, a ordem de 5 minutos e as notas de rodapé → §8
- separar ganho de capital no resultado → §1.1, §8
- achar a dívida → §5.4
- montar a cesta de comparação → §7 (skill `investimentos-cotacao-x-eventos`)

**4. Julgamento**
- buraco cíclico × estrutural → §2.2
- o que conta como recorrente: versão do gestor × leitura conservadora → §1.1
- quando P/VP < 1 é problema → §3, M8
- provento pesa mais que prêmio → §4.2
- comparar sempre na mesma conta → §4.1
- vacância: olhar a tendência → §5.1
- concentração → §5.2
- cap rate contra o IPCA+ → §5.3
- dívida em CDI com Selic alta → §5.4
- macro × mecânico × fundamento → §7

**5. Crenças erradas**
- "DY alto = fundo bom" → §1
- "se pagou, é renda" → §1.1
- "pagar mais é melhor" → §2.1
- "contar meses basta" → §2.2
- "P/VP < 1 = barato" → §3
- "preço justo é o preço certo" → §4.2
- "Bazin dá o preço-teto" → §4.2
- "20% de área vaga = 20% de renda a menos" → §5.1
- "o provento do IPCA+ é todo renda" → §6
- "a cota caiu, o fundo piorou" → §7
- "a notícia explica o gráfico" → §7

**6. Casos reais**
- MXRF11, resultado × distribuição jul–out/2026 → §2
- MXRF11, ganho de capital de out/2026 → §1.1
- KNIP11 × XPML11 → §2.2
- MXRF11 em números → §6.1
- sensibilidade cota × taxa → §6.2
- queda da cota out–dez/2026 → §7
- Gramado Parks 2023 → §4

**7. Ligações**
- vem de M3: régua, taxa real, marcação a mercado
- vem de M6: tipos de FII, data-com, documentos
- vai para M8, solidez: pergunta 1 = §2.2; pergunta 4 = §5.4
- vai para a aula de tijolo: §5
- vai para a M10, tese
- confusões comuns:
  - "DY real" × taxa real → §1.1
  - vacância × inadimplência → §5.2
  - provento (caixa) × VP (marcação) → §6.2
  - yield simples × composto → §4.1

**Lacunas que esta revisão fechou:** recorrente × não recorrente (§1.1) · DY simples × composto (§4.1) · preço justo (§4.2) · vacância e inadimplência com números (§5.1, §5.2) · cap rate e m² (§5.3) · alavancagem (§5.4) · números do MXRF11 com fonte (§6.1) · aquisição × marcação e duration (§6.2) · leitura do relatório (§8).

**O que ainda fica para outras aulas:** WALT, contrato típico × atípico e revisional (aula de tijolo) · custo de reposição por m² [não verificado] · C-Pro I 2.6.10 (objetivos e perfil de risco), 2.6.19 (valorização incluindo proventos, para um fundo) e a tributação de PJ de 2.6.9 (lacunas achadas na comparação acima).

## Anexo B · Banco de perguntas (com gabarito)
Tipos: explicar · calcular · achar · diferenciar · decidir · refutar · interpretar. Os números das perguntas são **diferentes** dos exemplos da aula. Formato: **objetivo · tipo · ponteiro**.

### Explicar
**B1 · O1 · explicar · → §1**
Explique com suas palavras por que o DY de um fundo pode subir sem que ele pague um centavo a mais.
- *Gabarito:* DY = proventos ÷ preço. Se o preço cai e o provento fica igual, o DY sobe. E o preço costuma cair porque o mercado viu um problema, então DY alto pode ser aviso.
- *Erro típico:* "o DY subiu porque o fundo está rendendo mais". Confunde o numerador com o denominador.

**B2 · O10 · explicar · → §6; M3 §1**
Um CRI paga IPCA + 6% e a inflação do ano foi de 4%. Explique por que nem todo o provento é renda que você pode gastar sem empobrecer.
- *Gabarito:* ~4 dos ~10 pontos só repõem o poder de compra perdido pelo capital. Gastar essa parte é comer o capital. Renda de verdade é ~6%, o ganho real.
- *Erro típico:* "o fundo paga 10%, então rendo 10%". Ignora a taxa real.

**B3 · O10 · explicar · → §6.2; M3 §5**
Por que um CRI com duration de 6 anos perde mais valor que um com duration de 2 anos quando os juros sobem?
- *Gabarito:* a queda de preço é mais ou menos duration × alta da taxa. Quanto mais tempo o dinheiro demora a voltar, mais tempo você fica preso à taxa antiga. Com +1 ponto: ~−6% contra ~−2%.
- *Erro típico:* "os dois caem igual, porque a taxa subiu igual". Ignora o prazo.

**B4b · O9 · explicar · → §5.4**
Por que um fundo endividado em CDI corta o provento mais rápido quando a Selic sobe?
- *Gabarito:* os juros da dívida sobem junto com o CDI e são pagos antes do provento. A renda (aluguel) não sobe na mesma hora, então o que sobra para distribuir encolhe.
- *Erro típico:* "dívida não afeta o cotista, só o fundo". O fundo é dos cotistas.

### Calcular
**B4 · O2 · calcular · → §1.1 (gêmeo do exercício)**
Cota a R$ 50,00. O fundo pagou R$ 0,55 por mês nos últimos 12 meses. O relatório diz que R$ 0,15 por mês vêm de uma RMG paga pelo vendedor do imóvel, que acaba em 4 meses. Calcule o DY de tela e o DY recorrente e compare os dois com um CDI líquido de 11,60%.
- *Gabarito:* tela = 6,60 ÷ 50 = **13,2%** (prêmio +1,6). Recorrente = 0,40 × 12 ÷ 50 = **9,6%** (−2,0). Quando a RMG acabar, sem aluguel novo, o provento deve cair para ~R$ 0,40.
- *Erro típico:* tratar a RMG como renda do imóvel. Ela é garantia com prazo, às vezes paga com dinheiro dos próprios cotistas.

**B5 · O3 · calcular · → §2.2**
Reserva de R$ 0,05 por cota. O fundo distribui R$ 0,11 por mês e tem resultado recorrente de R$ 0,10 por mês, há 12 meses. Calcule os meses de fôlego e o payout de 12 meses sobre o recorrente.
- *Gabarito:* fôlego = 0,05 ÷ (0,11 − 0,10) = **5 meses**. Payout = 1,32 ÷ 1,20 = **110%**, acima de 100%: o alerta acende. O próximo passo é a origem (camada 3).
- *Erro típico:* dividir a reserva pela distribuição inteira (0,05 ÷ 0,11 ≈ 0,5 mês). O fôlego mede a **diferença**, não o provento todo.

**B6 · O5 · calcular · → §3**
VP/cota de R$ 104,00 e cota a R$ 91,00. Qual o P/VP e o desconto?
- *Gabarito:* 91 ÷ 104 = **0,875** → desconto de 12,5%.
- *Erro típico:* fazer VP ÷ preço (1,14) e concluir "caro".

**B7 · O6 · calcular · → §4, §4.1**
Provento de R$ 0,07 por mês, cota a R$ 6,50, CDI líquido de 11,60%. Calcule o DY na soma simples e o prêmio. O DY composto fica acima ou abaixo?
- *Gabarito:* 0,84 ÷ 6,50 = **12,9%** → prêmio **+1,3**. O composto fica acima: (1 + 0,07 ÷ 6,50)¹² − 1 ≈ 13,7%. Compare sempre na mesma conta.
- *Erro típico:* misturar o composto de um fundo com o simples de outro.

**B8 · O7 · calcular · → §5.1, §5.2**
Prédio de 4 andares de 1.000 m². Do 1º ao 3º andar, o aluguel é R$ 50 por m²; no 4º (cobertura), R$ 90 por m². (a) O 4º está vago: calcule as vacâncias física e financeira. (b) Se, em vez dele, o 1º estivesse vago? (c) Com o 4º vago, o inquilino do 3º atrasou o mês: qual a inadimplência?
- *Gabarito:* potencial = 150 + 90 = R$ 240 mil.
  - (a) física **25%**; financeira 90 ÷ 240 = **37,5%**.
  - (b) física **25%**; financeira 50 ÷ 240 ≈ **20,8%**.
  - (c) cobrado R$ 150 mil, atrasado R$ 50 mil → **33,3%**.
- *Erro típico:* usar a mesma vacância nos dois casos ("25% vago = 25% de renda perdida").

**B9 · O8 · calcular · → §5.3**
Fundo de tijolo com 5 milhões de cotas a R$ 90, dívida de R$ 60 milhões, caixa de R$ 10 milhões, NOI de R$ 42 milhões, laudo de R$ 560 milhões e ABL de 50.000 m². Calcule o valor para o mercado, o cap rate implícito, o cap rate do laudo, o preço por m² e a diferença para um IPCA+ de 7,49%.
- *Gabarito:*
  - valor = 450 + 60 − 10 = **R$ 500 milhões**;
  - cap implícito = 42 ÷ 500 = **8,4%**;
  - cap do laudo = 42 ÷ 560 = **7,5%**;
  - **R$ 10.000 por m²**;
  - diferença ≈ **+0,9 ponto** sobre o IPCA+.
- *Erro típico:* esquecer a dívida (usar R$ 450 milhões) e superestimar o cap rate (9,3%).

**B10 · O10 · calcular · → §6, §6.1**
Um CRI paga IPCA + 350 bps sobre uma referência. (a) Quantos pontos são? (b) A dívida é de R$ 70 milhões e a garantia vale R$ 100 milhões: qual o LTV? (c) Se a garantia perder 20% do valor, qual o novo LTV?
- *Gabarito:* (a) **3,5 pontos**. (b) **70%**. (c) 70 ÷ 80 = **87,5%**: sobra pouca folga.
- *Erro típico:* ler 350 bps como 35%, ou achar que LTV maior é mais seguro.

### Achar
**B11 · O12, O2 · achar · → §8, §1.1**
Em que seção do relatório gerencial você descobre se parte do resultado do mês veio de ganho de capital? Onde está a confirmação?
- *Gabarito:* no **Comentário do Gestor** (vendas e "ganho de capital") e nas **notas de rodapé** da tabela de resultado, que dizem o que cada receita inclui. No MXRF11 de out/2026: venda de CRIs com ganho de R$ 3,7 milhões, e a nota de que a receita de CRI "considera… ganhos e perdas de capital".
- *Erro típico:* olhar só a capa (provento e yield), que não separa nada.

**B12 · O12 · achar · → §8, M6 §6**
Onde você acha o VP/cota oficial e o número de cotistas de um FII? E o valor e a data-com do provento?
- *Gabarito:* VP e cotistas no **informe mensal** (padrão CVM; o relatório costuma repetir na capa). Valor e data-com no **aviso de rendimentos**. Tudo no Fundos.NET.
- *Erro típico:* "no site de ranking". Pode servir de atalho, mas vale o documento oficial (M6 §6).

**B13 · O9 · achar · → §5.4, §8**
Onde você vê se um FII tem dívida e quanto ela custa? Qual era essa linha no MXRF11 em out/2026?
- *Gabarito:* nas **demonstrações financeiras** (obrigações por aquisição de imóveis, compromissadas) e na linha **"despesas financeiras"** do fluxo de caixa do relatório. No MXRF11, **R$ 0**.
- *Erro típico:* procurar "alavancagem" na capa. Raramente está lá.

### Diferenciar
**B14 · O7 · diferenciar · → §5.1, §5.2**
Qual a diferença entre vacância física, vacância financeira e inadimplência? Dê um exemplo de cada.
- *Gabarito:*
  - **Física:** área vaga ÷ área total.
  - **Financeira:** aluguel perdido por área vaga ÷ aluguel potencial.
  - **Inadimplência:** espaço **alugado** cujo aluguel não foi pago.
  - Exemplo: 1 andar vago de 4 = 25% de física; se for o mais caro, a financeira é maior. O inquilino de outro andar que atrasou é inadimplência.
- *Erro típico:* chamar o inquilino que não pagou de vacância.

**B15 · O2 · diferenciar · → §1.1**
Classifique como recorrente ou não recorrente: (a) juros mensais de um CRI; (b) lucro na venda de um galpão; (c) RMG por 12 meses; (d) multa de um inquilino que saiu; (e) aluguel de um contrato de 10 anos acima do mercado.
- *Gabarito:*
  - (a) recorrente;
  - (b) não recorrente;
  - (c) não recorrente: acaba no prazo;
  - (d) não recorrente;
  - (e) recorrente **até vencer**: na renegociação, pode cair.
- *Erro típico:* chamar a RMG de recorrente "porque paga todo mês".

**B16 · O10 · diferenciar · → §6.2**
Qual a diferença entre taxa de aquisição e taxa de marcação de um CRI? Se a marcação sobe, o que muda no provento e o que muda no VP?
- *Gabarito:* aquisição é a taxa da compra; marcação, a que o mercado pede hoje. Com a marcação em alta, o **VP cai** (o CRI vale menos), mas o **provento não muda**, porque vem do que o devedor paga.
- *Erro típico:* achar que o provento cai junto com o VP.

**B17 · O2 · diferenciar · → §1.1; M3 §1**
O plano do curso fala em "DY real". Qual a diferença entre DY recorrente e taxa real?
- *Gabarito:* **DY recorrente** tira do provento o que não se repete. **Taxa real** tira a inflação do rendimento. Num FII IPCA+ dá para aplicar as duas: primeiro tirar o não recorrente, depois a inflação.
- *Erro típico:* achar que são a mesma coisa por causa da palavra "real".

### Decidir
**B18 · O4 · decidir · → §2.2, §1.1 (teste da aula)**
Os fundos X e Y pagaram acima do resultado nos últimos 5 meses e têm ~4 meses de fôlego cada. No X, o buraco veio de um IPCA baixo; no Y, a renda de aluguel caiu porque um inquilino saiu, e a reserva vem sendo reposta com a venda de um imóvel. Qual preocupa mais, e o que você acompanha?
- *Gabarito:* o **Y**. O buraco é estrutural (vacância) e a reserva é enchida com renda não recorrente (venda): é o padrão do XPML11. O X é cíclico, como o KNIP11, e tende a se recompor quando o IPCA volta.
  - **No Y:** acompanhe a vacância financeira, se o espaço foi realugado e quantas vendas ainda restam.
  - **No X:** acompanhe se o IPCA dos próximos meses repõe a reserva.
- *Erro típico:* "os dois são iguais, porque têm os mesmos meses de fôlego". A régua sozinha engana.

**B19 · O11 · decidir · → §7**
A cota do seu fundo de papel caiu 6% num dia. Os pares caíram 5,5%, a taxa do Tesouro IPCA+ longo subiu 0,8 ponto, não era ex-data e não saiu comunicado. Você vende?
- *Gabarito:* as três conferências dizem **macro**: os pares caíram junto, os juros subiram, não houve evento mecânico nem documento. Não há sinal de que **o fundo** piorou. A decisão depende do seu plano, mas "o fundo quebrou" não é a leitura. Se os juros caírem, a cota tende a recuperar (§7, item 2).
- *Erro típico:* vender no pânico sem olhar a cesta.

**B20 · O6 · decidir · → §4.2 (teste da aula)**
Você exige 2,5 pontos de prêmio sobre um CDI líquido de 11,60%. Um fundo de papel deve pagar R$ 0,08 por mês, de renda recorrente, e a cota está a R$ 7,20. Compra, espera ou procura outro?
- *Gabarito:* rendimento exigido = 14,1% → preço justo = 0,96 ÷ 0,141 ≈ **R$ 6,81**. A R$ 7,20, o DY simples é 13,3%, um prêmio de ~1,7: **abaixo do que você exige**. Pela sua regra, não compra a esse preço: espera ou procura outro. Antes, confira se o R$ 0,08 é mesmo recorrente.
- *Erro típico:* comparar o preço com o VP, e não com o preço justo, ou usar o yield composto contra uma tabela simples.

### Refutar
**B21 · O5 · refutar · → §3, §4, §6, §6.2**
Um amigo diz: "esse FII de papel está com P/VP 0,70, está barato". Responda com o que a aula ensinou.
- *Gabarito:* P/VP baixo pode ser desconfiança justa: o mercado pode não acreditar no valor dos CRIs (§3). Quando o crédito falha, a queda é rápida: no caso Gramado Parks (2023), fundos caíram até 18% num dia (§4). O desconto também tem um lado bom: quem compra abaixo do VP leva a carteira a uma taxa maior (§6.2), **se** os devedores pagarem. Antes de dizer "barato", veja maior devedor, LTV, high grade × high yield (§6) e resultado × distribuição (§2). A M8 aprofunda com dados de mercado.
- *Erro típico:* aceitar o P/VP como prova de pechincha.

**B22 · O1 · refutar · → §1, §1.1, §2.2**
"Esse fundo paga 18% ao ano, é o melhor da lista." Responda com um caso real.
- *Gabarito:* DY alto pode vir de preço em queda ou de renda que não se repete. O XPML11 sustentou o provento com venda de imóveis por 29 meses e cortou de R$ 0,92 para R$ 0,80. Calcule o DY recorrente antes de comparar.
- *Erro típico:* comparar DYs de tela sem perguntar de onde vem a renda.

**B23 · O2 · refutar · → §1.1**
"O gestor escreveu que o ganho de capital é recorrente, então é." Responda com o caso MXRF11.
- *Gabarito:* é a versão do gestor. Em out/2026, sem os R$ 3,7 milhões de ganho com venda de CRIs, o resultado cai de R$ 0,098 para ~R$ 0,091, abaixo dos R$ 0,095 pagos. Um ganho que depende de vender bem some em mês de mercado ruim. Faça as duas contas e olhe 12 meses.
- *Erro típico:* aceitar o rótulo sem refazer a conta.

### Interpretar
**B24 · O3, O2 · interpretar · → §2.2, §1.1, §8 (teste da aula)**
Tabela do relatório do MXRF11 (R$ milhões; out/2026 · 2º semestre/2026 · 12 meses):

| | out/26 | 2S/2026 | 12 meses |
|---|---:|---:|---:|
| Resultado | 55,40 | 207,26 | 574,40 |
| Rendimento distribuído | 53,88 | 213,80 | 578,87 |

No mesmo mês, o comentário do gestor informa ganho de capital de R$ 3,7 milhões com venda de CRIs. (a) Payout de 12 meses? (b) Em outubro, o fundo pagou acima ou abaixo do resultado? E do resultado recorrente?
- *Gabarito:*
  - (a) 578,87 ÷ 574,40 ≈ **100,8%**, um pouco acima de 100% mesmo **com** os ganhos incluídos.
  - (b) Abaixo do resultado (53,88 < 55,40). Mas, sem o ganho, o resultado é ~51,7: **acima do recorrente**.
  - No semestre, já pagou mais que o resultado (213,8 > 207,3). Leitura: atenção, não fragilidade (§2.2), com a origem a acompanhar.
- *Erro típico:* olhar só a coluna do mês e concluir "pagou menos do que ganhou, está tudo bem".

**B25 · O5, O6 · interpretar · → §6.2**
Na tabela de sensibilidade do MXRF11, a cota a R$ 9,05 dá taxa IPCA+ implícita de 9,92%, e a R$ 8,80, de 10,61%; a marcação da carteira é 9,60%. O que esses números dizem para quem compra a cota?
- *Gabarito:* quem compra com desconto sobre o VP leva a mesma carteira a uma taxa maior: a R$ 8,80, ~1 ponto acima da marcação. É de onde vem o prêmio no papel (§3). O relatório avisa que é estimativa, não promessa.
- *Erro típico:* achar que a taxa da carteira muda quando a cota cai. O que muda é a taxa **para quem compra**.

**B26 · O11 · interpretar · → §7**
Na tabela do §7, de 03 a 04/11 o MXRF11 caiu 5,5% e os pares 2,3%; de 26 a 30/10, o MXRF11 caiu 5,9% e os pares 7,8%. Qual dos dois trechos fala do fundo, e qual fala do mercado?
- *Gabarito:* 26–30/10 é **mercado**: os pares caíram mais e os juros saltaram. 03–04/11 é **do fundo**: ex-data, mais o relatório mostrando resultado abaixo da distribuição; o fundo caiu mais que os pares.
- *Erro típico:* olhar só o tamanho da queda (as duas parecidas) e não a comparação com os pares.

### Conferência nos dois sentidos (15/12/2026)
- **Todo objetivo tem pergunta:**
  - O1: B1, B22
  - O2: B4, B15, B17, B23
  - O3: B5, B24
  - O4: B18
  - O5: B6, B21, B25
  - O6: B7, B20, B25
  - O7: B8, B14
  - O8: B9
  - O9: B4b, B13
  - O10: B2, B3, B10, B16
  - O11: B19, B26
  - O12: B11, B12
- **Toda pergunta aponta seção que existe e ensina aquilo, inclusive o "como fazer":**
  - achar ganho de capital → §8 itens 2–3 e detalhe 1;
  - achar dívida → §5.4 e §8 linha 3;
  - VP oficial → §8 detalhe 3;
  - conta de LTV e bps → §6.1;
  - payout de 12 meses → §2.2.
- **Todo item do mapa tem seção:** sim, exceto os listados em "O que ainda fica para outras aulas" (Anexo A), que não são cobrados.
- **Releitura como aluno:** B9 exige somar a dívida ao valor de mercado, o que está no passo 1 do exemplo do §5.3. B3 e B4b usam M3 §5 e §5.4, já escritos.
- **Contagem por tipo:** explicar 4 (B1, B2, B3, B4b) · calcular 7 (B4–B10) · achar 3 (B11–B13) · diferenciar 4 (B14–B17) · decidir 3 (B18–B20) · refutar 3 (B21–B23) · interpretar 3 (B24–B26). **Total: 27.**

## Revisões
- Revisão 15/12/2026 (1ª): régua tempo × reserva × distribuição (§2.2), caso KNIP11 × XPML11, caso da cota do MXRF11 (§7).
- Revisão 15/12/2026 (2ª): mapa do assunto em 7 camadas (Anexo A); objetivos O1–O12; novas seções §1.1 (recorrente × não recorrente, RMG, DY de tela × recorrente, caso do ganho de capital do MXRF11 em out/2026), §4.1 (DY simples × composto; o +2,6 do §4 é composto, ~+1,8 simples), §4.2 (preço justo de papel), §5.1–§5.4 (vacâncias, inadimplência, cap rate e m², alavancagem), §6.1 (MXRF11 em números, conferido no relatório id 1399950), §6.2 (aquisição × marcação, duration, sensibilidade) e §8 (relatório seção por seção). Corrigido o spread do §6: os 213 bps são "spread de crédito" de CRIs + permutas pela marcação, com referência não informada. Teste da aula, exercício "DY recorrente × de tela" e checagem com pausas. Banco com 27 perguntas. Duas decisões novas em aberto para o dono. Nenhuma seção renumerada.
- 2026-12-15 — checagem de fatos: 1 confirmado (nota do spread de 213 bps relida no PDF id 1399950: a referência continua não informada, marca mantida), 1 corrigido (ementa C-Pro I 2.6.9–2.6.22: de "não lida" para comparação item a item, com três lacunas), 3 sem fonte (mantidos marcados: referência do spread; hipótese do PL 6.155 na queda de dezembro; custo de reposição por m², deixado para a aula de tijolo). Fonte nova: ANBIMA, Programa detalhado C-Pro I v1.2, https://www.anbima.com.br/data/files/9B/82/78/94/12793910A5947839EA2BA2A8/Programa-Detalhado-C-Pro-I.pdf (lido 2026-12-15).
