# M3 · Renda fixa e Tesouro: a régua

> Caderno do curso, escrito **para quem nunca investiu**. Exemplos com dados oficiais de 2026 são **caso de estudo, não recomendação**.
>
> **Regra da escola:** só se cobra o que foi ensinado (`escola/METODOLOGIA.md` §2). Toda pergunta aponta a seção que a ensina.

## Objetivo da aula
Ao final, você sabe **quanto rende o dinheiro sem correr risco de bolsa**, e usa esse número como **régua** para julgar qualquer outro investimento, inclusive um fundo imobiliário.

## Objetivos (ao final, você consegue…)
- **O1 · calcular** a taxa real e o rendimento líquido de um título, com IR e custódia (→ §1, §2).
- **O2 · diferenciar** Tesouro Selic, Prefixado e IPCA+, com e sem juros semestrais, e dizer para que serve cada um (→ §3, §3.1, §3.2).
- **O3 · decidir** entre Prefixado e IPCA+ pela inflação implícita (→ §3.3).
- **O4 · escolher** a régua certa para cada prazo e cada uso, e comparar isento com tributado (→ §2, §4, §4.1, §4.2).
- **O5 · explicar e prever** a marcação a mercado: o preço do título em 3 cenários de taxa, com a conta de bolso da duration (→ §5, §5.1, §5.4).
- **O6 · diferenciar** a taxa de compra da de resgate e dizer quanto custa desfazer no mesmo dia (→ §5.2).
- **O7 · julgar** quando a marcação a mercado importa para quem pretende levar até o vencimento (→ §5.3).
- **O8 · encontrar** a taxa do dia e a taxa real da NTN-B na planilha oficial, lendo as colunas certas (→ §6, §6.1, §6.2).
- **O9 · diferenciar** Tesouro, CDB, LCI e LCA por garantia, risco de crédito, liquidez e imposto (→ §7).
- **O10 · refutar** as crenças "Tesouro não perde", "FGC = risco zero" e "taxa maior é sempre melhor" com casos reais (→ §5, §7.3, §7.4).

## Pré-requisitos
Esta aula explica na hora o que precisa de M1 (juros e inflação) e M2 (Selic e CDI), no §0.

## 0. Quatro palavras antes de começar
- **Juros compostos:** juro sobre juro. R$ 1.000 a 1% ao mês viram R$ 1.010 no 1º mês e R$ 1.020,10 no 2º, porque o 1% do 2º mês incide sobre R$ 1.010. Em 12 meses não dá 12%, dá **12,68%**.
- **Inflação (IPCA):** quanto os preços subiram. O IPCA é o índice oficial, medido pelo IBGE. Em 12 meses até nov/2026: **4,82%**.
- **Selic:** a taxa básica de juros, definida pelo Copom (Banco Central) a cada ~45 dias. Em dez/2026: **13,75% ao ano**. Quando a Selic sobe, todo o resto dos juros do país sobe junto.
- **CDI:** a taxa dos empréstimos de um dia entre bancos. Anda colada na Selic (dez/2026: **13,65%**). É a referência de quase toda a renda fixa: "esse CDB paga 100% do CDI".
- *(bônus)* **Ponto percentual:** a diferença entre duas taxas. De 12,94% para 15,87% a taxa subiu **2,93 pontos** (não "2,93%").

## 1. Taxa real: quanto você ganhou de verdade
Se o dinheiro rendeu 13,65% e os preços subiram 4,82%, você não ficou 13,65% mais rico.

> **taxa real = (1 + taxa) ÷ (1 + inflação) − 1**

- CDI: 1,1365 ÷ 1,0482 − 1 = **8,42% de ganho real**.
- 🔴 **Crença errada:** "a taxa real é só subtrair" (13,65 − 4,82 = 8,83%). A subtração dá uma ideia aproximada, mas exagera. Com taxas altas, use a divisão.
- **O caminho de volta** (útil no §3.3): taxa nominal = (1 + real) × (1 + inflação) − 1. Ex.: IPCA + 7,49% com inflação de 4,82% → 1,0749 × 1,0482 − 1 = **12,67% nominal**.

### 1.1 Custo de oportunidade: a régua vira taxa de desconto
**Custo de oportunidade** é o que você deixa de ganhar na melhor alternativa que você tinha à mão. Se o Tesouro paga IPCA + 7,49% sem risco de bolsa, qualquer dinheiro que você aplicar em outra coisa "abre mão" desses 7,49% reais.

Isso vira uma conta de **valor presente** (M1): quanto vale **hoje** um dinheiro que só chega no futuro.
- R$ 1.000 em poder de compra de hoje, recebidos daqui a 5 anos, valem hoje 1.000 ÷ 1,0749⁵ = **R$ 696,88**, porque é isso que você precisaria aplicar hoje no IPCA+ para ter os mesmos R$ 1.000 reais em 5 anos.
- 🔴 **Regra de ouro:** fluxo **real** (sem inflação) se desconta com taxa **real**; fluxo **nominal** (em reais correntes) com taxa **nominal**. Misturar dá um número sem sentido. É essa a régua que a aula de valuation usa para o preço justo de um FII (M7 §4).

> ⏸ **Pausa (→ §1, §1.1):** o CDI rendeu 11% e a inflação foi 4%. Qual o ganho real, pela divisão? E pela subtração? *(6,73% × 7%: a subtração exagera.)*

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

### 2.1 Três detalhes que mudam o líquido
- **A conta "taxa × 0,85" é aproximação.** O IR é cobrado uma vez, sobre o ganho **total**, no resgate. Em 2 anos a 13,65%: o dinheiro cresce 29,16%; tirando 15% desse ganho sobram 24,79%, que dão **11,71% ao ano**, um pouco acima dos 11,60%. Para comparar opções, a aproximação basta; para o valor exato, faça a conta pelo ganho total. [análise]
- **Título com juros semestrais paga IR a cada cupom** (§3.2), com a alíquota do tempo decorrido desde a compra. O primeiro cupom, se cair antes de 180 dias da compra, paga 22,5% (Bora Investir/B3, 01/07/2025: "o IR é retido a cada pagamento de cupom").
- **Custódia do Tesouro:** a B3 cobra **0,20% ao ano** sobre o valor aplicado (o Tesouro Selic é isento até R$ 10 mil). Ela sai do rendimento. Conta aproximada do Tesouro Selic acima da isenção, por mais de 2 anos: (13,65% + 0,11% − 0,20%) × 0,85 ≈ **11,5% líquido**, praticamente o CDI líquido. [análise; taxas de 14/12/2026]

> ⏸ **Pausa (→ §2, §2.1):** um CDB de 105% do CDI, com CDI a 12%, resgatado em 400 dias. Qual alíquota? Qual o rendimento líquido aproximado ao ano? *(17,5%; 12,6% × 0,825 = 10,4%.)*

## 3. Os três títulos do Tesouro Direto
O **Tesouro Direto** é o programa do governo para vender títulos públicos à pessoa física (https://www.tesourodireto.com.br). Comprar um título é **emprestar dinheiro ao governo**.

| Título | Como rende | Taxa em 14/12/2026 | Para que serve |
|---|---|---|---|
| **Tesouro Selic** (2031) | a Selic do período, mais um pequeno prêmio | Selic + 0,11% | reserva de emergência; quase não oscila |
| **Tesouro Prefixado** (2031) | taxa fixa combinada na compra | **14,19% ao ano** | quando você quer saber hoje quanto terá no vencimento |
| **Tesouro IPCA+** (2035) | inflação + taxa real fixa | **IPCA + 7,49%** | proteger o poder de compra no longo prazo; a **régua do ganho real** |

Taxa que o investidor recebe **ao comprar** (fonte: Tesouro Transparente, PrecoTaxaTesouroDireto, 14/12/2026). Quem vende antes do vencimento recebe uma taxa um pouco diferente, a de resgate (§5.2).

- **Custos:** taxa de custódia da B3 de **0,20% ao ano**. O Tesouro Selic é isento até R$ 10 mil por CPF. Confira os valores vigentes antes de investir: https://www.tesourodireto.com.br/b/entenda-a-nova-taxa-de-custodia
- **Quem garante:** o Tesouro Nacional, não o FGC. O **FGC** garante CDB, LCI e LCA até **R$ 250 mil por CPF por instituição**, com teto de R$ 1 milhão a cada 4 anos (https://fgc.org.br/en/sobre-garantia-fgc). O Tesouro é considerado o devedor mais seguro do país, porque emite a própria moeda. Comparação completa no §7.2.

### 3.1 O que você compra: o "PU" e os nomes técnicos
Cada título tem um nome comercial (o do site) e um nome técnico (o do mercado, que aparece em notícia e em prova):

| Nome comercial | Nome técnico | Paga juros no meio do caminho? |
|---|---|---|
| Tesouro Selic | **LFT** | não |
| Tesouro Prefixado | **LTN** | não |
| Tesouro Prefixado com Juros Semestrais | **NTN-F** | sim, 10% ao ano, em cupons semestrais |
| Tesouro IPCA+ | **NTN-B Principal** | não |
| Tesouro IPCA+ com Juros Semestrais | **NTN-B** | sim, 6% ao ano sobre o valor corrigido pelo IPCA, em cupons semestrais |

Fontes: B3, "Informações técnicas" do Tesouro Direto (https://www.b3.com.br/pt_br/produtos-e-servicos/tesouro-direto/informacoes-tecnicas.htm, lido em 15/12/2026); Tesouro Nacional, *Dívida Pública: a experiência brasileira*, parte 3, cap. 2 (https://cdn.tesouro.gov.br/sistemas-internos/apex/producao/sistemas/thot/arquivos/publicacoes/28684_893377/anexos/4710_989001/18-Parte%203_2.pdf, lido em 15/12/2026).

- **PU (preço unitário)** é o preço de **um** título inteiro naquele dia. Dá para comprar frações de título: a compra é sempre em múltiplos de **0,01 título** (1% de um título), e desde 18/11/2024 não há mais valor mínimo em reais (antes era R$ 30) — B3, Ofício Circular 133/2024-PRE. Ex.: com o PU a R$ 800, a menor compra é 0,01 × 800 = R$ 8. Mas a taxa e o PU publicados são sempre de um título inteiro.
- **O Prefixado (LTN) paga R$ 1.000 no vencimento**, "independentemente da data de emissão ou de resgate" (Tesouro Nacional, cap. citado). O PU de hoje é esse R$ 1.000 trazido a valor presente pela taxa:

  > **PU ≈ 1.000 ÷ (1 + taxa)^anos até o vencimento**

  Em 14/12/2026 o Prefixado 2031 (vence em 01/01/2031, ~4,05 anos) pagava 14,19%: 1.000 ÷ 1,1419^4,05 ≈ **R$ 584**. O PU oficial foi **R$ 586,91**; a diferença vem de o Tesouro contar o prazo em **dias úteis ÷ 252**, não em anos de calendário.
- **Por que a taxa sobe e o preço cai** (§5) sai direto da fórmula: a taxa está no **denominador**. Taxa maior → divide por um número maior → PU menor.
- **NTN-B e LFT** pagam no vencimento R$ 1.000 **corrigidos** (pelo IPCA ou pela Selic) desde a data-base. Por isso o PU do Tesouro Selic é de ~R$ 20 mil, e o do IPCA+ 2035 de ~R$ 2,6 mil: não é que um seja "mais caro", é que as correções acumuladas e os prazos são diferentes.

### 3.2 Juros semestrais × Principal: receber no caminho ou só no fim
- **Principal** (Tesouro IPCA+, Tesouro Prefixado): você recebe tudo de uma vez, no vencimento. Nada é pago no meio, e o IR só é cobrado no fim.
- **Com juros semestrais** (NTN-B, NTN-F): a cada 6 meses cai um **cupom** na sua conta. Na NTN-B o cupom é de 6% ao ano (~2,96% por semestre) sobre o valor corrigido pelo IPCA.
- 🔴 **Crença errada:** "o cupom de 6% é o quanto eu ganho". **Não.** O que você ganha é a **taxa da compra** (ex.: IPCA + 7,46% na NTN-B 2035 em 14/12/2026). O cupom de 6% é só o **ritmo** em que parte do dinheiro volta; se a taxa da compra é maior que 6%, você paga menos que o valor corrigido pelo título (deságio), e a diferença aparece no fim.
- **O que você abre mão:**
  - **IR adiantado** a cada cupom (§2.1), em vez de um IR só no fim;
  - **reinvestimento:** a taxa da compra só se realiza por inteiro se você reaplicar cada cupom à mesma taxa. Se os juros caírem, você reaplica mais barato. Esse é o **risco de reinvestimento**;
  - em troca, você tem **renda no caminho** e um título que **balança menos** (§5.1).
- **Para quem é:** quem quer renda periódica (o mesmo objetivo de quem monta carteira de FII para renda, M9). Quem quer acumular costuma preferir o Principal, que não adianta IR nem obriga a reaplicar. [análise]

### 3.3 Prefixado ou IPCA+? A inflação implícita
Compare dois títulos de **mesmo vencimento**. Em 14/12/2026:
- Prefixado 2029: **13,83%** ao ano;
- IPCA+ 2029: IPCA **+ 7,14%**.

Qual inflação faz os dois renderem o mesmo? Use o caminho de volta do §1:

> **inflação implícita = (1 + prefixado) ÷ (1 + real do IPCA+) − 1** = 1,1383 ÷ 1,0714 − 1 = **6,24% ao ano**

- Se a inflação até 2029 ficar **abaixo** de 6,24% ao ano, o Prefixado rende mais. **Acima**, o IPCA+ rende mais.
- **Julgamento:** a inflação implícita é a aposta do mercado (mais um prêmio pela incerteza). Escolher o Prefixado é apostar que a inflação vai ser menor que isso. O IPCA+ **não aposta**: garante o ganho real seja qual for a inflação. Por isso ele é a régua do ganho real.
- Só se comparam **vencimentos iguais** (ou bem próximos). Prefixado 2031 contra IPCA+ 2035 mistura prazos diferentes e não diz nada.

### 3.4 A curva de juros: prazo diferente, taxa diferente
Em 14/12/2026 o Prefixado pagava 13,54% no vencimento de 2027, 13,83% em 2029 e 14,32% em 2032. Essa sequência de taxas por prazo se chama **curva de juros** (ou estrutura a termo). Quando a taxa longa é maior que a curta, o mercado está cobrando mais para emprestar por mais tempo (inflação, incerteza fiscal). Para a régua, a consequência prática é: **compare com o título de prazo parecido com o seu**. [análise; taxas da planilha oficial de 14/12/2026]

### 3.5 Renda+ e Educa+ (só para reconhecer)
O Tesouro tem também o **Renda+** e o **Educa+**: títulos IPCA+ que, depois de uma data, pagam o dinheiro em parcelas mensais por um prazo fixo (aposentadoria ou estudo). São da família do IPCA+ e seguem a mesma lógica de taxa real e marcação a mercado. Não são o foco desta aula.

> ⏸ **Pausa (→ §3.1–§3.3):** um Prefixado de 3 anos paga 12%. Qual o PU aproximado? *(1.000 ÷ 1,12³ = R$ 711,78.)* Um Prefixado paga 12,5% e o IPCA+ do mesmo ano, 6,5%. Qual a inflação implícita? *(5,63%.)*

## 4. A régua: o que o seu dinheiro rende sem risco de bolsa
Todo investimento com risco precisa pagar **mais** do que a régua. Senão, por que correr o risco?

- **Régua de curto prazo e da renda que acompanha os juros:** **CDI líquido = 11,60%**.
- **Régua do ganho real de longo prazo:** **Tesouro IPCA+ ≈ IPCA + 7,5%**. Levando até o vencimento, você ganha a inflação mais ~7,5% ao ano, garantido pelo governo, antes do IR.
- **Ganho real líquido do IPCA+ (com inflação de 4,82%):**
  1. Rendimento nominal: 1,0749 × 1,0482 − 1 = 12,67%.
  2. Tirando 15% de IR: 10,77%.
  3. Descontando a inflação: 1,1077 ÷ 1,0482 − 1 = **5,68% reais** (§2, pegadinha).
- **Para que serve no FII:** prêmio = rendimento do FII − régua (M7 §4). Se um FII isento rende 12% e o CDI líquido é 11,60%, o prêmio é só **0,4 ponto**: pouco para o risco de cota e de calote.

### 4.1 Qual régua para qual uso e prazo
Uma régua só serve se for **comparável** com o que você está medindo: mesmo prazo, mesmo tipo de renda, mesmo imposto.

| Você quer julgar… | Régua | Por quê |
|---|---|---|
| a reserva de emergência, ou dinheiro que pode ser preciso a qualquer momento | **Tesouro Selic / CDI líquido** | quase não oscila (§5); sai no dia |
| um FII de papel com CRIs atrelados ao CDI, ou qualquer renda que sobe e desce com os juros | **CDI líquido** | os dois andam com a Selic |
| um FII de tijolo, ou qualquer renda que tende a acompanhar a inflação no longo prazo | **IPCA+ de prazo longo, em termos reais e líquidos** | os dois protegem o poder de compra |
| um objetivo com data marcada (ex.: dinheiro para daqui a 3 anos) | **título com vencimento perto dessa data** (Prefixado ou IPCA+) | a taxa daquele prazo, sem risco de marcação se levar até o fim |

Essa é a decisão do dono registrada no fim desta aula: CDI líquido para fundos de papel e renda que acompanha juros; IPCA+ como referência de ganho real de longo prazo.

### 4.2 O erro mais comum: régua bruta contra renda isenta
O rendimento do FII é isento (M6 §4); o do Tesouro e do CDB, não. Comparar o FII com a taxa **bruta** do Tesouro faz o FII parecer pior do que é.
- Caso do estudo de valuation do curso (`05` §4c): um FII com DY de 12,84% isento contra uma NTN-B de 13,00% nominal **bruta** parece ter prêmio **negativo** (−0,16 ponto). Contra a NTN-B **líquida** (11,05%), o prêmio é de **+1,79 ponto**. A segunda conta é a certa.
- Regra: **líquido com líquido, real com real, mesmo prazo com mesmo prazo.**

> ⏸ **Pausa (→ §4.1):** você vai julgar um FII de lajes corporativas cujos contratos de aluguel são corrigidos pela inflação. Qual régua usa? *(IPCA+ longo, real e líquido.)*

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

### 5.1 Duration: a "conta de bolso" explicada
A regra "prazo × variação da taxa" tem nome: **duration** (duração). Em palavras simples, a duration é **o tempo médio, em anos, que você espera para receber o seu dinheiro de volta**.
- Num título que paga **tudo no fim** (Prefixado, IPCA+ Principal), a duration é o **próprio prazo**: todo o dinheiro chega no vencimento.
- Num título **com juros semestrais**, parte do dinheiro volta antes, nos cupons. A duration fica **menor que o prazo**, e o preço balança menos.
- No **Tesouro Selic**, a taxa se ajusta todo dia à Selic. É como se o título "renascesse" a cada dia: a duration, para efeito de oscilação, é quase zero.

> **variação do preço ≈ − duration × variação da taxa (em pontos)**

Para uma conta um pouco mais fina, divida a duration por (1 + taxa). No Prefixado 2031: 4,19 anos ÷ 1,1294 × 2,93 pontos ≈ **10,9%**, bem perto dos 10,0% reais. A conta nunca é exata para choques grandes, porque o preço não cai em linha reta (ele cai um pouco menos do que a conta prevê). [análise]

**Caso real, mesmo choque, mesmo vencimento** (Tesouro Transparente, preço de resgate):

| IPCA+ 2035, 23/10 → 26/10/2026 | Taxa | Preço | Variação |
|---|---|---|---:|
| **Principal** (paga tudo no fim; duration ≈ 8,6 anos) | 6,88% → 8,14% | R$ 2.710,07 → R$ 2.454,10 | **−9,4%** |
| **Com Juros Semestrais** (duration ≈ 6,8 anos) [análise] | 6,87% → 8,15% | R$ 4.650,59 → R$ 4.305,48 | **−7,4%** |

O de juros semestrais caiu menos porque parte do dinheiro dele volta antes. Essa é a troca do §3.2: menos oscilação em troca de IR adiantado e risco de reinvestimento.

### 5.2 Taxa de compra × taxa de resgate (e o custo de desfazer)
No mesmo dia, o Tesouro mostra **duas** taxas para cada título:
- **taxa de compra:** a que você recebe se comprar hoje;
- **taxa de venda (resgate):** a que vale se você vender hoje. Ela é um pouco **maior**, e taxa maior quer dizer **preço menor** (§3.1).

Essa diferença funciona como o preço de ter alguém que compra de volta o seu título todo dia [análise] ("O Tesouro Nacional garante a recompra dos títulos, diariamente": B3, Informações técnicas, lido em 15/12/2026). Em 14/12/2026 (planilha oficial):

| Título | Taxa compra / venda | PU compra / venda | Custo de comprar e vender no mesmo dia |
|---|---|---|---:|
| Selic 2031 | 0,11 / 0,12 | R$ 20.417,59 / R$ 20.398,55 | **−0,09%** |
| IPCA+ 2029 | 7,14 / 7,26 | R$ 4.062,57 / R$ 4.050,11 | **−0,31%** |
| Prefixado 2031 | 14,19 / 14,31 | R$ 586,91 / R$ 584,13 | **−0,47%** |
| IPCA+ 2035 | 7,49 / 7,61 | R$ 2.619,41 / R$ 2.594,04 | **−0,97%** |
| IPCA+ 2045 | 7,12 / 7,24 | R$ 1.360,41 / R$ 1.332,29 | **−2,07%** |

- A diferença de taxa é quase sempre a mesma (~0,12 ponto), mas o **custo em reais cresce com o prazo**: é a duration de novo (§5.1).
- 🔴 **Crença errada:** "posso entrar e sair do Tesouro longo quando quiser, sem custo". Desfazer um IPCA+ 2045 no mesmo dia custa ~2%, antes de qualquer oscilação.
- **Ágio e deságio:** quando você paga **mais** que o valor "de face corrigido" do título, é ágio; **menos**, deságio. O Tesouro Selic a "Selic + 0,11%" é vendido com um pequeno **deságio**: você paga um pouco menos e recebe a Selic cheia sobre o valor corrigido, e esse desconto é o prêmio de 0,11%.

### 5.3 Vou levar até o vencimento. A marcação a mercado me importa?
Menos, mas importa, em quatro situações:
1. **Se você precisar do dinheiro antes.** Imprevistos acontecem. Por isso a reserva de emergência vai no Tesouro Selic, não num IPCA+ 2045.
2. **O extrato mostra o preço do dia.** Ver −9% em um dia assusta e leva gente a vender no pior momento. Saber que a perda só se realiza na venda evita esse erro.
3. **Custo de oportunidade** (§1.1): quem tem um IPCA+ a 6,88% e vê o novo pagar 8,14% não perdeu dinheiro, mas ficou **preso** a uma taxa menor até o vencimento. Vender o velho para comprar o novo não resolve: o preço do velho já caiu justamente para igualar as duas taxas (e você ainda paga o custo do §5.2 e o IR).
4. **Ela explica o FII.** A cota de um FII não tem vencimento: ela vive para sempre "marcada a mercado". O mesmo choque de juros que derrubou o Tesouro em 26/10 derrubou as cotas (M7 §7).

### 5.4 Como prever o preço em 3 cenários
Passo a passo, para qualquer título:
1. Ache a **duration**: prazo até o vencimento, se o título paga tudo no fim (§5.1).
2. Para cada cenário, multiplique a duration pela variação da taxa, com o sinal trocado.
3. Confira com a fórmula do §3.1, se o título for Prefixado: calcule o PU com a taxa nova e compare.

Exemplo: Prefixado de 2 anos a 13%. PU = 1.000 ÷ 1,13² = R$ 783,15.
| Cenário | Conta de bolso | Fórmula exata |
|---|---|---|
| taxa sobe 2 pontos (15%) | −2 × 2 = **−4%** | 1.000 ÷ 1,15² = R$ 756,14 → **−3,4%** |
| taxa fica igual | **0%** (só o tempo passando a favor) | R$ 783,15 → **0%** |
| taxa cai 1 ponto (12%) | +2 × 1 = **+2%** | 1.000 ÷ 1,12² = R$ 797,19 → **+1,8%** |

> ⏸ **Pausa (→ §5.1, §5.2):** por que, no mesmo dia, o IPCA+ 2045 custa ~2% para desfazer e o Selic 2031 só ~0,1%?

## 6. Onde achar a taxa do dia
- **Site do Tesouro Direto:** página de preços e taxas dos títulos (https://www.tesourodireto.com.br, menu "Títulos").
- **Planilha oficial com todo o histórico:** Tesouro Transparente, "Preços e taxas históricas dos títulos negociados no Tesouro Direto" (https://www.tesourotransparente.gov.br, buscar "Tesouro Direto preços e taxas").
- **Selic, CDI e IPCA oficiais:** Banco Central, séries do SGS (https://www3.bcb.gov.br/sgspub).

### 6.1 Lendo a planilha oficial, coluna por coluna
O arquivo é o `PrecoTaxaTesouroDireto.csv` (link direto: https://www.tesourotransparente.gov.br/ckan/dataset/df56aa42-484a-4a59-8184-7676580c81e3/resource/796d2059-14e9-44e3-80c9-2d9e30b405c1/download/PrecoTaxaTesouroDireto.csv, conferido em 15/12/2026). Abre no Excel ou no Google Planilhas (separador `;`, vírgula decimal). Cada linha é **um título num dia**:

| Coluna | O que é |
|---|---|
| `Tipo Titulo` | nome comercial (ex.: "Tesouro IPCA+", "Tesouro IPCA+ com Juros Semestrais") |
| `Data Vencimento` | quando o título vence; junto com o tipo, identifica o título |
| `Data Base` | o dia daquele preço |
| `Taxa Compra Manha` / `Taxa Venda Manha` | taxa de compra e de resgate (§5.2), da abertura do dia |
| `PU Compra Manha` / `PU Venda Manha` | preço de compra e de resgate |
| `PU Base Manha` | preço de referência do dia |

Passo a passo: filtre `Tipo Titulo` e `Data Vencimento` do título que você quer e ordene por `Data Base`. A última linha é a taxa mais recente; para um caso como o de 26/10, compare duas datas.

### 6.2 A taxa real da NTN-B do dia
"A taxa real da NTN-B" é a taxa que vem depois do "IPCA +" no Tesouro IPCA+ (NTN-B Principal) ou no Tesouro IPCA+ com Juros Semestrais (NTN-B). Na planilha, é a coluna `Taxa Compra Manha` desses títulos. Já é **real** e **bruta**: para usá-la como régua do FII, transforme em **real líquida** como no §4 (nominal → tira o IR → tira a inflação).
- Qual vencimento usar? O de prazo parecido com o seu horizonte (§4.1). Para julgar uma renda de longo prazo, um vencimento longo (ex.: 2035 ou 2045).

## 7. Além do Tesouro: CDB, LCI e LCA (renda fixa privada)
O Tesouro empresta ao **governo**. Na renda fixa privada, você empresta a um **banco**:
- **CDB** (Certificado de Depósito Bancário): o banco pega seu dinheiro e paga juros, quase sempre um % do CDI ("100% do CDI"). Paga IR pela tabela do §2.
- **LCI** e **LCA** (Letras de Crédito Imobiliário e do Agronegócio): o banco empresta esse dinheiro para o setor imobiliário ou do agronegócio. A remuneração é **isenta de IR** para a pessoa física (Lei 11.033/2004, art. 3º, II e IV: https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2004/lei/L11033.htm, lido em 15/12/2026). Costumam ter **carência**: um prazo mínimo antes do qual não se resgata.
- ⚠️ **Mudança em curso:** o PL 6.155/2026 prevê **5% de IR** em LCI/LCA emitidas a partir de 2027; aguarda sanção até 04/01/2027. Confira a situação antes de comparar.

### 7.1 Comparar LCI/LCA com CDB e com a régua
Mesma conta do §2: **equivalente bruto = taxa isenta ÷ (1 − alíquota)**.
- LCI de 90% do CDI (CDI 13,65%) rende 12,29% isento. Equivale a 12,29 ÷ 0,85 = **14,45%** num CDB de mais de 2 anos, ou seja, a um CDB de **~106% do CDI**.
- Se o PL for sancionado, uma LCI nova de 90% do CDI renderia 12,29% × 0,95 = **11,67%** líquido. [análise sobre o texto do PL]

### 7.2 Quem garante: FGC × Tesouro
| | Tesouro Direto | CDB, LCI, LCA |
|---|---|---|
| Devedor | governo federal | o banco emissor |
| Garantia | o próprio Tesouro Nacional | **FGC**, até R$ 250 mil por CPF por instituição (ou conglomerado), teto de R$ 1 milhão a cada 4 anos |
| Acima do limite | — | sem garantia: você vira credor do banco quebrado |
| Liquidez | recompra diária, a preço de mercado (§5.2) | depende do papel: diária, só no vencimento, ou com carência |

O **FGC** (Fundo Garantidor de Créditos) é uma entidade **privada**, sustentada pelos próprios bancos. Ele não é o governo.

### 7.3 Risco de crédito: taxa alta é preço de risco
**Risco de crédito** é o risco de quem pegou o dinheiro emprestado não pagar. Um banco que paga muito mais que os outros está, em geral, com mais dificuldade de captar: a taxa alta é o **preço** desse risco. [análise]

**Caso real: Banco Master (2025–2026).** Em 18/11/2025 o Banco Central decretou a liquidação extrajudicial do Banco Master, do Banco Master de Investimento, do Banco Letsbank e da Master Corretora (Atos do Presidente do BC nº 1.369, 1.371, 1.372 e 1.373). O FGC só começou a pagar a garantia em **17/01/2026**, quase **dois meses** depois, a cerca de **800 mil credores**, num total de **R$ 40,6 bilhões** (FGC, comunicado ao mercado de 17/01/2026: https://www.fgc.org.br/documents/55449/55491/17_01_2026+FGC+d%C3%A1+in%C3%ADcio+ao+pagamento+da+garantia+aos+credores+dos+Bancos+Master,+Master+de+Investimentos+e+Letsbank.pdf/1bd4ea2e-95e8-4f4f-265d-22d6e87adb03?download=true). Data da liquidação também em Agência Brasil, 18/11/2025 (https://agenciabrasil.ebc.com.br/economia/noticia/2025-11/saiba-como-resgatar-dinheiro-investido-no-banco-master).

O que o caso ensina:
- 🔴 **Crença errada:** "com FGC, o risco é zero". O FGC cobriu até o limite, mas o dinheiro ficou **parado** por semanas. Quem tinha ali a reserva de emergência ficou sem ela.
- Quem tinha **mais de R$ 250 mil** no mesmo conglomerado ficou com o excedente **sem garantia**.
- Reserva de emergência e dinheiro com data marcada pedem devedor sólido e liquidez, não a maior taxa.

### 7.4 Liquidez: quando o dinheiro volta
**Liquidez** é a facilidade de transformar o investimento em dinheiro, **sem perder valor**. São duas perguntas: **em quanto tempo** e **a que preço**.
- Tesouro Selic: no mesmo dia, praticamente sem perda (§5.2).
- Tesouro Prefixado e IPCA+: no mesmo dia, mas **a preço de mercado**, que pode estar abaixo do que você pagou (§5).
- CDB de liquidez diária: no dia, pelo valor aplicado mais o rendimento.
- CDB, LCI e LCA "no vencimento" ou com carência: o dinheiro fica preso até a data.
- 🔴 **Crença errada:** "taxa maior é sempre melhor". Um CDB a 120% do CDI que só libera o dinheiro em 3 anos não serve para a reserva de emergência, por melhor que seja a taxa.

> ⏸ **Pausa (→ §7.2–§7.4):** você tem R$ 400 mil em CDBs de um mesmo banco pequeno, que entra em liquidação. Quanto o FGC cobre, e quando? *(R$ 250 mil; não no dia: no caso Master, foram quase dois meses.)*

## 8. Fechando a aula
- **O que você abre mão:** a segurança do Tesouro e do CDB com FGC custa **retorno** (a régua é o teto do que se ganha sem risco de bolsa) e, nos títulos longos, **sossego de preço** (§5). A liquidez diária do Selic custa a chance de travar uma taxa alta por anos.
- **Da prática:** quem leva renda fixa a sério separa o dinheiro por **data de uso** antes de olhar a taxa. Primeiro a reserva (Selic), depois os objetivos com data (título daquele prazo), e só então a busca de renda (FII, crédito), comparada sempre com a régua líquida. [análise]
- **Com a IA:** peça "compare o Tesouro IPCA+ 2035 com o Prefixado de mesmo prazo pela inflação implícita, com as taxas de hoje do Tesouro Transparente". Erros típicos que você precisa pegar: (1) a IA usa taxa **velha** da memória em vez da do dia; (2) compara a taxa **bruta** do Tesouro com a renda **isenta** do FII (§4.2); (3) diz que "Tesouro não tem risco" sem falar da marcação a mercado (§5).
- **Frase-resumo:** *a régua é o que o dinheiro rende sem risco de bolsa, líquido de imposto e no mesmo prazo; tudo que tem risco precisa pagar mais que ela.*

## Glossário
- **Cupom:** pagamento periódico de juros de um título (§3.2).
- **Custo de oportunidade:** o que você deixa de ganhar na melhor alternativa (§1.1).
- **Deságio / ágio:** pagar menos / mais que o valor corrigido do título (§5.2).
- **Duration:** prazo médio de recebimento; mede quanto o preço balança (§5.1).
- **FGC:** Fundo Garantidor de Créditos; garante CDB, LCI e LCA até o limite (§7.2).
- **Inflação implícita:** inflação que iguala Prefixado e IPCA+ de mesmo prazo (§3.3).
- **Liquidez:** em quanto tempo e a que preço o investimento vira dinheiro (§7.4).
- **Marcação a mercado:** o título vale, a cada dia, o preço que o mercado paga por ele (§5).
- **PU:** preço unitário de um título (§3.1).
- **Risco de crédito:** risco de o devedor não pagar (§7.3).
- **Risco de reinvestimento:** reaplicar cupons ou o dinheiro do vencimento a uma taxa menor (§3.2).

## Teste da aula (opcional, 3 perguntas)
1. Você precisa de R$ 30 mil daqui a 3 anos para a entrada de um imóvel. Prefixado com vencimento em 3 anos, IPCA+ 2045 ou Tesouro Selic? Por quê? (→ §4.1, §5, §5.3)
2. O Prefixado de 4 anos paga 12,5% e o IPCA+ do mesmo vencimento, IPCA + 6,5%. Você acha que a inflação vai ficar em 4% ao ano. Qual rende mais na sua aposta, e qual é o risco dela? (→ §3.3)
3. Um banco médio oferece CDB a 125% do CDI, liquidez só no vencimento, em 4 anos. Você quer colocar ali a reserva de emergência inteira. O que você analisa antes? (→ §7.2–§7.4)

## Exercício
1. Abra a planilha oficial (→ §6.1). Ache a **taxa real da NTN-B do dia** de um vencimento longo (→ §6.2). Usando a inflação dos últimos 12 meses do BCB (→ §6), calcule o ganho real **líquido** levando até o vencimento (→ §1, §2, §4).
2. Use essa taxa como custo de oportunidade: um FII rende 11,5% ao ano isento. Calcule o equivalente bruto, o prêmio sobre o CDI líquido de hoje e o ganho real dele com a mesma inflação. Contra qual régua o prêmio faz mais sentido para esse fundo, e vale o risco? (→ §1.1, §2, §4, §4.1)

## Checagem (≥ 80%)
1. O CDI rendeu 12% e a inflação foi 5%. Qual foi o ganho real? (→ §1)
2. Por que comparar um FII isento com o CDI **líquido**, e não com o bruto? (→ §2, §4, §4.2)
3. Você tem um Prefixado de ~4 anos. Preveja o que acontece com o preço se a taxa (a) subir 2 pontos, (b) ficar igual, (c) cair 1 ponto. (→ §5, §5.1, §5.4)
4. "Tesouro não perde." Certo, errado ou depende? Explique com o caso de 26/10/2026. (→ §5, §5.3)
5. Para que serve o Tesouro Selic, e por que ele quase não oscila? (→ §3, §5, §5.1)

## Decisões do dono que esta aula registrou
- Régua da carteira de FIIs: **CDI líquido** para os fundos de papel e para a renda que acompanha os juros; **Tesouro IPCA+** como referência de ganho real de longo prazo (decidido no estudo de 15/12/2026; prêmio exigido ainda pendente, M7).

---

## Mapa do assunto (material do professor)

Comparado com a linha M3 da trilha (`08-trilha-do-curso.md`: comparar Selic/Prefixado/IPCA+; marcação a mercado; rendimento líquido; exercício da NTN-B do dia; checagem dos 3 cenários) e com as ementas ANBIMA vigentes desde 01/01/2026: **CPA** v1.2, itens 1.1.4.3 (FGC), 1.2.7 (riscos de liquidez, crédito e mercado), 1.3.1 (taxa nominal × real), 1.3.3.4 (bruta × líquida), 1.3.3.5.3–4 (custo de oportunidade, taxa livre de risco), 1.3.3.5.6 (duration × prazo), 2.1.1.1.1–3 (NTN-B, NTN-B Principal, LFT, LTN, Tesouro Direto, CDB, LCI, LCA), 2.1.1.1.11–12 (tributação, IOF) (https://www.anbima.com.br/data/files/6A/52/6F/A1/BED73910B07B2739B82BA2A8/Programa-Detalhado-CPA-ANBIMA.pdf); **C-Pro I** v1.2, item 1.7 (precificação, ágio e deságio, estrutura temporal, Tesouro Direto e custos, nomenclatura LTN/LFT/NTN-B/NTN-F, títulos privados) (https://www.anbima.com.br/data/files/9B/82/78/94/12793910A5947839EA2BA2A8/Programa-Detalhado-C-Pro-I.pdf). Ambas lidas em 15/12/2026.

| Camada | Itens | Seção |
|---|---|---|
| **Conceitos** | taxa real; rendimento líquido; custo de oportunidade; Tesouro Selic/Prefixado/IPCA+; nomes técnicos; PU; cupom; juros semestrais × Principal; inflação implícita; curva de juros; marcação a mercado; duration; taxa de compra × resgate; ágio/deságio; CDB/LCI/LCA; risco de crédito; FGC; liquidez; risco de reinvestimento | §1–§7 |
| **Números e fórmulas** | taxa real por divisão; nominal = (1+real)(1+inflação)−1; valor presente; líquido ≈ taxa × (1−IR) e conta pelo ganho total; equivalente bruto; PU = 1.000 ÷ (1+taxa)^anos; inflação implícita; Δpreço ≈ −duration × Δtaxa; custo de desfazer | §1, §1.1, §2, §2.1, §3.1, §3.3, §5.1, §5.2, §5.4, §7.1 |
| **Procedimentos** | achar a taxa do dia no site e na planilha; ler as colunas; filtrar título e data; achar a taxa real da NTN-B; achar IPCA/CDI no BCB; prever o preço em 3 cenários | §6, §6.1, §6.2, §5.4 |
| **Julgamento** | qual régua para qual uso/prazo; líquido com líquido, real com real, prazo com prazo; Prefixado × IPCA+; Principal × semestral; quando a marcação importa a quem leva ao vencimento; taxa alta = preço de risco; liquidez antes da taxa para a reserva | §3.2, §3.3, §4.1, §4.2, §5.3, §7.3, §7.4 |
| **Crenças erradas** | "taxa real é subtrair"; "Tesouro não perde"; "o cupom de 6% é o que eu ganho"; "posso entrar e sair do Tesouro longo sem custo"; "FGC = risco zero"; "taxa maior é sempre melhor"; FII contra régua bruta | §1, §5, §3.2, §5.2, §7.3, §7.4, §4.2 |
| **Casos reais** | taxas de 14/12/2026; choque de 23→26/10/2026 (Prefixado, IPCA+, Selic; Principal × semestral); custo de desfazer em 14/12/2026 por prazo; recuperação 26/10→14/12; inflação implícita 2029; Banco Master 2025–26 | §3, §3.3, §5, §5.1, §5.2, §7.3 |
| **Ligações** | vem de M1 (juros compostos, valor presente) e M2 (Selic, CDI), revisados no §0; vai para M6 §4 (isenção do FII), M7 §4 (prêmio) e §7 (cota caindo com juros), M9 (renda e reinvestimento); confunde-se com: cupom × taxa, taxa de compra × resgate, bruto × líquido | §0, §1.1, §4, §5.3 |

**Lacunas encontradas na versão anterior e preenchidas:** PU e nomes técnicos (§3.1); juros semestrais × Principal e reinvestimento (§3.2); inflação implícita (§3.3); curva de juros (§3.4); custo de oportunidade como taxa de desconto (§1.1); detalhes do líquido: IR no cupom, custódia, conta pelo ganho total (§2.1); régua por uso e prazo (§4.1); régua bruta × isenta (§4.2); duration (§5.1); taxa de compra × resgate e ágio/deságio (§5.2); marcação para quem leva ao vencimento (§5.3); método dos 3 cenários (§5.4); leitura da planilha e taxa real da NTN-B (§6.1, §6.2); CDB/LCI/LCA, FGC × Tesouro, risco de crédito, liquidez (§7).

**Fora desta aula, de propósito (destino):** poupança, TR, TLP, RDB/RDC, LCD, debêntures, CRA, rating, índices IMA-B/IRF-M/IDkA e curvas de cupom → aula própria de crédito privado e índices de renda fixa, **ainda não escrita** (sugestão: depois de M7). CRI → M6/M7 (dentro do FII de papel). Renda+ e Educa+ → só reconhecidos no §3.5.

## Banco de perguntas (com gabarito)

> Legenda: **O** = objetivo · **T** = tipo · **→** = onde foi ensinado. Checagem = P1, P5, P12, P17, P18. Teste da aula = T1–T3 (gabarito no fim do banco).

**P1** · O1 · calcular · → §1
O CDI rendeu 12% e a inflação foi 5%. Qual o ganho real?
*Gabarito:* 1,12 ÷ 1,05 − 1 = **6,67%**. *Erro típico:* 7% (subtrair), que exagera o ganho.

**P2** · O1 · calcular · → §2, §2.1
CDB de 105% do CDI, CDI a 12%, resgatado após 400 dias. Rendimento líquido aproximado ao ano?
*Gabarito:* 12,6% bruto; 400 dias → 17,5% de IR; 12,6 × 0,825 = **10,4%**. *Erro típico:* usar 15% porque "renda fixa paga 15%"; o 15% só vale acima de 720 dias.

**P3** · O1 · calcular · → §4
IPCA+ 7% com inflação de 5%, levado até o vencimento, acima de 2 anos. Ganho real líquido?
*Gabarito:* nominal 1,07 × 1,05 − 1 = 12,35%; líquido 12,35 × 0,85 = 10,50%; real 1,1050 ÷ 1,05 − 1 = **5,24%**. *Erro típico:* 7% × 0,85 = 5,95%, esquecendo que o IR incide também sobre a parte que só repôs a inflação.

**P4** · O1 · explicar · → §2.1
Por que "taxa × 0,85" subestima um pouco o rendimento líquido anual de uma aplicação de 3 anos?
*Gabarito:* o IR é cobrado uma vez, no fim, sobre o ganho total; os juros compostos crescem sobre o valor ainda não tributado. *Erro típico:* "porque a alíquota cai com o tempo" — a alíquota já é 15% nos dois casos.

**P5** · O4 · explicar · → §2, §4, §4.2
Por que comparar um FII isento com o CDI **líquido**, e não com o bruto?
*Gabarito:* o dinheiro que sobra no bolso é o que importa; o FII não paga IR, o CDI paga; comparar com o bruto faz a renda fixa parecer melhor do que é. *Erro típico:* "porque o FII tem mais risco" — risco é o prêmio, não o motivo da comparação líquida.

**P6** · O4 · calcular · → §2, §7.1
Uma LCA paga 88% do CDI, com CDI a 12%. A que % do CDI de um CDB (mais de 2 anos) ela equivale? (Sem o PL.)
*Gabarito:* 10,56% isento ÷ 0,85 = 12,42% → 12,42 ÷ 12 = **~103,5% do CDI**. *Erro típico:* comparar 88% com 100% e achar a LCA pior.

**P7** · O2 · diferenciar · → §3, §3.1
Qual a diferença entre LFT, LTN e NTN-B Principal? Dê o nome comercial e um uso de cada.
*Gabarito:* LFT = Tesouro Selic (reserva, quase não oscila); LTN = Prefixado (sabe hoje quanto terá; R$ 1.000 no vencimento); NTN-B Principal = IPCA+ (ganho real garantido no longo prazo; régua real). *Erro típico:* trocar NTN-B Principal (sem cupom) por NTN-B (com cupom).

**P8** · O2 · calcular · → §3.1
Um Prefixado vence em 3 anos e paga 11,5%. Qual o PU aproximado? E se a taxa fosse 13%?
*Gabarito:* 1.000 ÷ 1,115³ ≈ **R$ 721,4**; 1.000 ÷ 1,13³ ≈ **R$ 693,1**. *Erro típico:* achar que o PU sobe com a taxa porque "rende mais".

**P9** · O2 · refutar · → §3.2
Um amigo diz: "Comprei o IPCA+ com Juros Semestrais 2035 a IPCA + 7,46%, mas o cupom é de 6%, então só ganho IPCA + 6%". Responda.
*Gabarito:* o ganho é a taxa da compra (7,46% real, se reaplicar os cupons à mesma taxa); o 6% é só o ritmo de devolução; ele pagou menos pelo título (deságio) e a diferença volta no caminho e no fim. *Erro típico:* concordar e achar que o cupom é a rentabilidade.

**P10** · O2 · decidir · → §3.2, §2.1
Você quer **acumular** por 15 anos, sem precisar de renda no caminho. NTN-B Principal ou NTN-B com juros semestrais, mesma taxa? Por quê?
*Gabarito:* Principal: não adianta IR nos cupons e não cria risco de reinvestimento; o semestral serve para quem quer renda no caminho. *Erro típico:* escolher o semestral "porque paga antes", ignorando IR adiantado e reaplicação.

**P11** · O3 · calcular + decidir · → §3.3
Prefixado 2030 a 12,8% e IPCA+ 2030 a IPCA + 6,9%. Qual a inflação implícita? Se você espera inflação de 5% ao ano, qual rende mais na sua aposta?
*Gabarito:* 1,128 ÷ 1,069 − 1 = **5,52%**; com 5% esperado, o **Prefixado** rende mais; o risco é a inflação passar de 5,52%. *Erro típico:* comparar 12,8 com 6,9 e escolher o Prefixado "porque a taxa é maior".

**P12** · O5 · calcular + decidir · → §5, §5.1, §5.4
Prefixado de ~4 anos. Preveja o preço se a taxa (a) subir 2 pontos, (b) ficar igual, (c) cair 1 ponto.
*Gabarito:* (a) ≈ −8% (4 × 2; a conta exata dá um pouco menos); (b) ≈ 0%, só o tempo correndo a favor; (c) ≈ +4%. *Erro típico:* achar que "prefixado não muda de preço porque a taxa é fixa" — a taxa do **contrato** é fixa, a do **mercado** não.

**P13** · O5 · interpretar · → §5.1
Tabela: IPCA+ 2035 Principal caiu 9,4% e IPCA+ 2035 com Juros Semestrais caiu 7,4% no mesmo dia, com a taxa subindo ~1,3 ponto nos dois. O que os números dizem?
*Gabarito:* o semestral tem duration menor (parte do dinheiro volta antes, nos cupons), então balança menos; a troca é IR adiantado e risco de reinvestimento. *Erro típico:* "o semestral é mais seguro" — ele tem o mesmo devedor; só oscila menos.

**P14** · O5 · explicar · → §3.1, §5
Explique, pela fórmula do PU, por que a taxa sobe e o preço cai.
*Gabarito:* PU = 1.000 ÷ (1 + taxa)^anos; a taxa está no denominador; quanto maior, menor o preço que hoje equivale aos R$ 1.000 futuros. *Erro típico:* "porque as pessoas vendem em pânico" — o pânico pode mover a taxa, mas a relação preço × taxa é matemática.

**P15** · O6 · interpretar · → §5.2
Em 14/12/2026, comprar e vender no mesmo dia custava −0,31% no IPCA+ 2029, −0,97% no 2035 e −2,07% no 2045, com a diferença de taxa quase igual (~0,12 ponto). Por que o custo cresce?
*Gabarito:* a mesma diferença de taxa pesa mais no preço quanto maior a duration (prazo). *Erro típico:* "o Tesouro cobra uma tarifa maior no título longo".

**P16** · O6 · diferenciar · → §5.2
Diferença entre taxa de compra e taxa de resgate? Qual é maior, e o que isso faz com o preço?
*Gabarito:* compra = o que você recebe se comprar hoje; resgate = o que vale se vender hoje; a de resgate é maior, então o PU de venda é menor. *Erro típico:* achar que taxa de resgate maior é bom para quem vende.

**P17** · O10 · refutar · → §5, §5.3
"Tesouro não perde." Certo, errado ou depende? Use o caso de 26/10/2026.
*Gabarito:* depende: até o vencimento você recebe a taxa combinada; vendendo antes, recebe o preço do dia; em 26/10, o Prefixado 2031 caiu 10% e o IPCA+ 2035 9,4% num dia. *Erro típico:* "certo, é garantido pelo governo" — a garantia é de pagar no vencimento, não de preço.

**P18** · O2/O5 · explicar · → §3, §5, §5.1
Para que serve o Tesouro Selic, e por que ele quase não oscila?
*Gabarito:* reserva e dinheiro que pode ser preciso a qualquer hora; a taxa se ajusta à Selic todo dia, então a duration para oscilação é quase zero (+0,05% em 26/10). *Erro típico:* "porque ele não tem risco" — o motivo é a taxa pós-fixada, não a ausência de risco.

**P19** · O7 · decidir · → §5.3, §1.1
Você tem um IPCA+ 2035 comprado a 6,88% e vê o novo pagar 8,14%. Vende para comprar o novo?
*Gabarito:* não resolve: o preço do seu já caiu justamente para igualar as taxas; você pagaria o custo de desfazer (§5.2) e IR sobre algum ganho; o que você "perdeu" é custo de oportunidade, não dinheiro. *Erro típico:* vender "para pegar a taxa maior", achando que ganha 1,26 ponto de graça.

**P20** · O4 · decidir · → §4.1
Para cada um, qual régua? (a) reserva de emergência; (b) FII de CRIs atrelados ao CDI; (c) FII de galpões com aluguel corrigido pelo IPCA; (d) dinheiro para daqui a 3 anos.
*Gabarito:* (a) Tesouro Selic/CDI líquido; (b) CDI líquido; (c) IPCA+ longo, real e líquido; (d) título com vencimento em ~3 anos. *Erro típico:* uma régua só para tudo.

**P21** · O9 · decidir · → §7.2–§7.4
Um banco médio oferece CDB a 125% do CDI, liquidez só no vencimento, em 4 anos. Serve para a reserva de emergência inteira?
*Gabarito:* não: falta liquidez (dinheiro preso 4 anos), há risco de crédito (taxa alta = preço de risco) e, mesmo com FGC, o pagamento pode levar semanas (Master: ~2 meses). *Erro típico:* "tem FGC, então tanto faz".

**P22** · O9 · diferenciar · → §7, §7.2
Diferença entre Tesouro, CDB e LCI quanto a devedor, garantia e imposto? Exemplo de cada.
*Gabarito:* Tesouro: governo, garantia do próprio Tesouro, IR pela tabela; CDB: banco, FGC até R$ 250 mil, IR pela tabela; LCI: banco, FGC, isenta de IR para PF (Lei 11.033 art. 3º, II; atenção ao PL 6.155/2026). *Erro típico:* achar que o FGC garante o Tesouro.

**P23** · O10 · refutar · → §7.3
"Com FGC, CDB de qualquer banco é risco zero." Responda com um caso real.
*Gabarito:* Banco Master: liquidação em 18/11/2025, pagamento do FGC só a partir de 17/01/2026; acima de R$ 250 mil por conglomerado, sem garantia. *Erro típico:* tratar FGC como seguro instantâneo e ilimitado.

**P24** · O8 · achar · → §6.1, §6.2
Em que arquivo e em que coluna você encontra a taxa real da NTN-B de hoje? Como isola o título certo?
*Gabarito:* `PrecoTaxaTesouroDireto.csv` (Tesouro Transparente); coluna `Taxa Compra Manha`; filtrar `Tipo Titulo` = Tesouro IPCA+ (ou com Juros Semestrais) e `Data Vencimento`, e pegar a `Data Base` mais recente. *Erro típico:* usar `PU Compra Manha` (preço, não taxa) ou a `Taxa Venda Manha` como se fosse a de compra.

**P25** · O8 · achar · → §6
Onde você acha o IPCA de 12 meses e o CDI oficiais?
*Gabarito:* Banco Central, séries do SGS. *Erro típico:* usar o número de uma notícia sem data.

**P26** · O4 · refutar · → §4.2
Alguém diz: "esse FII paga 12,84% isento e a NTN-B paga 13% — o Tesouro ganha". Responda.
*Gabarito:* comparação errada (bruto × isento); contra a NTN-B líquida (11,05%), o FII paga +1,79 ponto de prêmio. *Erro típico:* aceitar a conta bruta.

**T1** · O4/O7 · decidir · → §4.1, §5, §5.3
R$ 30 mil para daqui a 3 anos: Prefixado de 3 anos, IPCA+ 2045 ou Tesouro Selic?
*Gabarito:* o título com vencimento na data (Prefixado de ~3 anos, ou um IPCA+ curto) trava a taxa sem risco de marcação, se levado ao fim; o IPCA+ 2045 teria de ser vendido a preço de mercado, com oscilação forte e custo de desfazer de ~2%; o Selic serve se a data puder mudar. *Erro típico:* escolher o IPCA+ 2045 "porque a taxa real é maior".

**T2** · O3 · decidir · → §3.3
Prefixado 12,5% × IPCA + 6,5%, mesmo vencimento, aposta de inflação de 4%.
*Gabarito:* inflação implícita 1,125 ÷ 1,065 − 1 = **5,63%**; com 4%, o Prefixado rende mais; o risco é a inflação passar de 5,63%, e aí o IPCA+ teria sido melhor. *Erro típico:* esquecer que o IPCA+ não depende da aposta.

**T3** · O9 · decidir · → §7.2–§7.4 — mesma lógica de P21.

**Por tipo:** explicar 4 (P4, P5, P14, P18) · calcular 6 (P1, P2, P3, P6, P8, P11) · achar 2 (P24, P25) · diferenciar 3 (P7, P16, P22) · decidir 5 (P10, P12, P19, P20, P21) · refutar 4 (P9, P17, P23, P26) · interpretar 2 (P13, P15).

## Conferência nos dois sentidos (15/12/2026)
- **Toda pergunta aponta seção que existe e ensina aquilo:** conferido item a item, P1–P26, inclusive o como fazer de P24–P25 (§6, §6.1, §6.2) e o método de P12 (§5.4). Checagem, teste e exercício com ponteiros conferidos; o exercício 1 só pede a planilha depois que §6.1 ensina a lê-la.
- **Todo objetivo tem pergunta:** O1 (P1–P4) · O2 (P7–P10, P18) · O3 (P11) · O4 (P5, P6, P20, P26) · O5 (P12–P14) · O6 (P15, P16) · O7 (P19) · O8 (P24, P25) · O9 (P21, P22) · O10 (P17, P23, + P9).
- **Todo item do mapa tem seção:** sim; itens da ementa deixados de fora estão listados com destino.
- **Ponteiros de outras aulas para esta:** M6 e M7 apontam §2, §3, §4 e §5; os números dessas seções foram mantidos.

## Revisão
- **Revisão 15/12/2026:** aula reescrita pela skill `escola-conteudo-e-perguntas`. Numeração §0–§6 mantida; acrescentadas §1.1, §2.1, §3.1–§3.5, §4.1–§4.2, §5.1–§5.4, §6.1–§6.2 e as seções novas §7 (CDB, LCI, LCA, FGC, risco de crédito, liquidez) e §8 (fechamento), mais Objetivos, Glossário, Teste da aula, Mapa do assunto, Banco de perguntas (26) e Conferência. Novos casos da planilha oficial (semestral × Principal em 26/10; custo de desfazer em 14/12; inflação implícita 2029) e o caso Banco Master. Checagem 3 aponta agora o método do §5.4; exercício reescrito para o planejado na trilha (taxa real da NTN-B do dia como custo de oportunidade).
- 2026-12-15 — checagem de fatos: 0 confirmados, 1 corrigido (fração do Tesouro: de "não verificado" para 0,01 título sem mínimo em reais, OC B3 133/2024), 0 sem fonte (mantidos marcados).

## Fontes desta aula
- Tesouro Transparente, `PrecoTaxaTesouroDireto.csv` (datas-base 23/10, 26/10 e 14/12/2026), baixado em 15/12/2026 — link no §6.1.
- B3, Tesouro Direto, Informações técnicas: https://www.b3.com.br/pt_br/produtos-e-servicos/tesouro-direto/informacoes-tecnicas.htm (15/12/2026).
- Tesouro Nacional, *Dívida Pública: a experiência brasileira*, parte 3, cap. 2: link no §3.1 (15/12/2026).
- Bora Investir (B3), "O que são e como funcionam os títulos do TD com pagamento de juros semestrais", 01/07/2025: https://borainvestir.b3.com.br/noticias/o-que-sao-e-como-funcionam-os-titulos-do-td-com-pagamento-de-juros-semestrais/ (texto de colunista; usado só para cupom de 6% e IR por cupom).
- Lei 11.033/2004, art. 1º e art. 3º, II e IV: https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2004/lei/L11033.htm (15/12/2026).
- FGC, comunicado ao mercado de 17/01/2026 (caso Master) e página da garantia: links no §7.3 e §3.
- Agência Brasil, 18/11/2025: link no §7.3.
- ANBIMA, programas detalhados CPA e C-Pro I v1.2 (vigência 01/01/2026): links no Mapa do assunto.
- B3, Ofício Circular 133/2024-PRE, de 08/10/2024 (fração mínima de 0,01 título; fim do mínimo de R$ 30 a partir de 18/11/2024): https://b3.com.br/data/files/B4/B3/4B/C0/E3D629106EEC8429AC094EA8/OC%20133-2024%20PRE%20Novidades%20no%20Tesouro%20Direto%20alteracoes%20nos%20limites%20de%20investimento%20e%20Gift%20Card%20B3%20(PT).pdf (lido 2026-12-15). Atenção: a página "Informações técnicas" da B3 ainda diz "aplicações iniciais a partir de R$30" (lida 2026-12-15); vale o ofício, mais novo.
- Selic, CDI, IPCA: BCB/SGS (ver `02-metodo-de-analise-fii.md` §0).
