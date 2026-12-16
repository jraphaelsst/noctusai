# Aula 12.5 — Modelos de dividendos: Gordon, Bazin e Graham

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 12 · Valuation básico |
| Duração-alvo | ~10,8 min de narração (≈ 1.892 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno calcula o valor de uma ação pelo modelo de Gordon, V0 = D1 ÷ (r − g), sabendo de onde vem cada peça e que r precisa ser maior que g; monta a tabela de sensibilidade a r e g; calcula o crescimento que o preço de hoje embute (g implícito) e o crescimento sustentável (retenção × ROE) e os compara com o crescimento possível da economia; faz um modelo de dois estágios; diz quando Gordon serve (pagadoras maduras, bancos, FIIs) e quando explode (g perto de r); critica o preço-teto de Bazin (dividendo ÷ 6%) e o número de Graham (√(22,5 × LPA × VPA)) como filtros, não como valor; e refuta "dividend yield alto é ação barata". |
| Pré-requisito | Aula 12.1 (valor intrínseco como valor presente, → aula 12.1 A1); aula 11.3 (dividendos e JCP, → aula 11.3 A2, A3); aula 7.8 (perpetuidade com crescimento e preço-teto de Bazin em FII, → aula 7.8 A4); aula 1.5 (valor presente e real com real, → aula 1.5 A1, A3); aula 10.7 (ROE, → aula 10.7 A2); aula 12.4 (P/VP justificado, → aula 12.4 A2); custo de capital como estimativa (→ aula 12.3 A1) |
| Fontes (internas, não narradas) | GRADE 12.5 (C-Pro I 1.8.13 · AF6) · `05-valuation-e-preco-justo.md` §3 (Gordon V0 = D1/(r − g); g implícito = r − D1/P0; g sustentável = retenção × ROE; H-model; exemplo D1 2, r 15%, g 5% → R$ 20 e a tabela r 14–16% × g 4–6%; Bazin preço-teto = dividendo ÷ 6%, fonte do método T4 https://numerando.com.br/calculadoras/investimento/preco-teto-bazin, crítica via Gordon; número de Graham √(22,5 × LPA × VPA), T4 https://en.wikipedia.org/wiki/Graham_number (lido 2026-12-15: 22,5 = P/L máximo 15 × P/VP máximo 1,5, critérios de *O Investidor Inteligente*, cap. 14, para o investidor defensivo; Graham não escreveu a fórmula; capítulo e redação no livro [não verificado: livro não aberto]), não serve para lucro negativo nem FII), §6 item 9 (Bazin e Graham como estudo crítico), §7 · **CFA Institute, "Discounted Dividend Valuation" (2026)**, https://cfainstitute.org/insights/professional-learning/refresher-readings/2026/discounted-dividend-valuation (T2, citada em `05` §1) · **CVM Dados Abertos, DFP 2025**, https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/dfp_cia_aberta_2025.zip (lido 2026-12-15): **WEG** (CD_CVM 005410, consolidado), DVA 7.08.04.01 juros sobre capital próprio R$ 1.663 mi e 7.08.04.02 dividendos R$ 2.153 mi (proventos sobre o resultado de 2025: R$ 3,82 bi); lucro dos controladores R$ 6.376 mi; PL dos controladores R$ 17,42 bi · WEG, 4.197.317.998 ações (B3, aula 11.1); preço de 14/12/2026 R$ 47,40 (COTAHIST, aula 11.1); LPA 2025 R$ 1,52 (aula 10.3); ROE 32,2% (aula 10.7) · IPCA 12 meses 4,82% (15/12/2026) · proventos por ação (R$ 0,91), DY (1,9%), Gordon, g implícito (12,8%), g sustentável (40% × 32,2% ≈ 12,9%), Bazin (R$ 15,17), Graham (R$ 11,91) e o modelo de dois estágios: **[análise]**, contas nossas · exemplos com empresas inventadas: **[exemplo]** · crescimento nominal de longo prazo da economia "na casa de 7% a 8%" (inflação de ~4,8% + crescimento real de ~2% a 3%): **[análise]**, ordem de grandeza, não projeção oficial |
| Caso real | A WEG, com os números de 2025: R$ 3,82 bilhões em JCP e dividendos sobre o lucro do ano, cerca de R$ 0,91 por ação, 60% do lucro. A R$ 47,40 (14/12/2026), o rendimento é de 1,9%. Gordon com 15% de retorno exigido e 5% de crescimento dá R$ 9,56; o preço-teto de Bazin, R$ 15,17; o número de Graham, R$ 11,91. Os três ficam muito abaixo do preço. Pelo caminho inverso, o preço embute crescimento perpétuo de cerca de 12,8% ao ano, quase exatamente o crescimento que a WEG sustenta hoje (40% de retenção × 32% de ROE ≈ 12,9%), mas acima do que uma economia cresce para sempre. Caso de estudo, nunca recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita do zero (GRADE: `05` §3, §6 item 9). Não há seção do caderno destinada a esta aula. O Bazin em FII já foi ensinado na 7.8 A4; aqui ele é aplicado a ações. Montar uma carteira de renda com ações pagadoras é estratégia: só menção, ensino no módulo 17. A taxa exigida (15%) é premissa; o cálculo dela é da 12.6. Decisões aplicadas por recomendação (dono avalia): D2, D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 15 s)

**TELA:** uma ação desenhada como uma torneira pingando moedas: "R$ 2 por ano · cresce 5% ao ano · para sempre". A pergunta: "quanto você pagaria por ela hoje?".

**NARRAÇÃO:**
Uma ação paga dois reais de dividendo no ano que vem, e esse dividendo cresce cinco por cento todo ano, para sempre. Quanto ela vale hoje? Existe uma fórmula de uma linha para isso. Ela é poderosa, perigosa e muito mal usada. Esta aula ensina as três coisas.

### 2. O conceito: o valor é a soma dos dividendos futuros, trazidos a hoje (≈ 1 min 5 s)

**TELA:** uma linha do tempo com dividendos crescentes, cada um com uma seta de volta ao presente: "÷ (1 + r)¹, ÷ (1 + r)², …". A soma infinita vira a fórmula: "V0 = D1 ÷ (r − g)". Três etiquetas: "D1 = dividendo do próximo ano = D0 × (1 + g)" · "r = retorno que você exige" · "g = crescimento do dividendo, para sempre". Um cadeado vermelho: "só vale com r maior que g". Rodapé: "modelo de Gordon (CFA, Discounted Dividend Valuation)".

**NARRAÇÃO:**
Para quem só recebe dividendos, uma ação vale o que vai pagar, trazido a valor presente: a conta da aula um ponto cinco, repetida para cada ano, sem fim.
Se o dividendo cresce a uma taxa constante para sempre, essa soma infinita tem um resultado simples. É o **modelo de Gordon**: o valor hoje é o dividendo do próximo ano dividido pelo retorno exigido menos o crescimento.
Três peças. O **D1**, dividendo do próximo ano: o de agora, multiplicado por um mais o crescimento. O **r**, o retorno que você exige para ter essa ação, o custo de oportunidade. E o **g**, o crescimento do dividendo, para sempre.
Na abertura: dois reais, dividido por quinze por cento menos cinco: dois dividido por dez por cento. Vinte reais.
Você já viu essa conta, com outro nome, na aula sete ponto oito: o provento do fundo dividido pela taxa menos o crescimento. Gordon é a mesma ideia, para ações.
E uma regra que não se discute: o retorno exigido precisa ser maior que o crescimento. Se o crescimento chega perto dele, o denominador vai a zero e o valor explode.

### 3. Exemplo real: a WEG passada em três fórmulas (≈ 1 min)

**TELA:** a ficha da WEG, marcada "caso de estudo": "proventos sobre 2025: JCP 1,663 + dividendos 2,153 = R$ 3,82 bi ÷ 4,197 bi ações = R$ 0,91 por ação (60% do lucro) · preço 14/12/2026: R$ 47,40 · rendimento 1,9%". Três barras ao lado do preço: "Gordon (r 15%, g 5%): 0,91 × 1,05 ÷ 0,10 = R$ 9,56" · "Bazin: 0,91 ÷ 6% = R$ 15,17" · "Graham: √(22,5 × 1,52 × 4,15) = R$ 11,91". Uma barra alta: "preço: R$ 47,40". Rodapé: "CVM, DVA da DFP 2025; contas nossas".

**NARRAÇÃO:**
A WEG, de novo. Sobre o lucro de dois mil e vinte e cinco, ela declarou três vírgula oito bilhões de reais em juros sobre capital e dividendos: uns noventa e um centavos por ação, sessenta por cento do lucro. Esses números estão na DVA da DFP, na linha remuneração de capitais próprios, e o total dividido pelo número de ações dá o provento por ação. A quarenta e sete e quarenta, isso é um rendimento de um vírgula nove por cento ao ano.
Agora, Gordon. Com quinze por cento de retorno exigido e cinco de crescimento, a ação valeria nove reais e cinquenta e seis.
Duas regras de bolso muito populares dão quinze reais e onze reais. Você vai ver as duas no aprofundamento.
As três contas ficam muito abaixo do preço. Conclusão apressada: "a WEG está cinco vezes cara". Conclusão certa: as três contas supõem uma empresa que cresce devagar. O mercado está pagando por outra coisa. A pergunta útil é: que crescimento o preço supõe? A resposta vem na parte A dois.

### 4. O que você abre mão (≈ 15 s)

**TELA:** uma balança: de um lado "uma linha, três premissas"; do outro, dois cadeados: "sensível demais a r − g" · "supõe crescimento constante para sempre". Uma seta: "empresa em crescimento rápido → modelo em estágios (A3) ou fluxo de caixa (aula 12.7)".

**NARRAÇÃO:**
Gordon é simples e transparente. O preço disso: ele supõe um crescimento constante para sempre, e o resultado muda muito com pequenas mudanças em r e g. Serve bem para empresas maduras e estáveis. Para uma empresa que ainda cresce rápido, ele dá um número que não quer dizer nada.

### 5. Da prática (≈ 10 s)

**TELA:** um cartão "[análise]": "antes da fórmula, a pergunta: que crescimento o preço já supõe?".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: antes de calcular o valor com o seu crescimento, calcule o crescimento que o preço de hoje supõe. É mais fácil discutir uma premissa do que um número final.

### 6. Aprofundando (≈ 6 min 30 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · Gordon passo a passo", "A2 · o crescimento que o preço embute e o sustentável", "A3 · quando Gordon serve e quando explode", "A4 · Bazin em ações", "A5 · o número de Graham".

**NARRAÇÃO:**
Até aqui, o básico: o valor é a soma dos dividendos futuros, e Gordon resume essa soma numa linha. Agora, cinco partes: a conta passo a passo, a conta de trás para a frente, os limites do modelo, e as duas regras de bolso, com a crítica de cada uma.

#### A1 — Gordon passo a passo

**TELA:** quatro passos numerados com uma empresa inventada, marcada "[exemplo]". "1 · dividendo do ano passado D0 = R$ 1,50". "2 · D1 = 1,50 × 1,04 = R$ 1,56". "3 · r − g = 12% − 4% = 8%". "4 · V0 = 1,56 ÷ 0,08 = R$ 19,50". Depois, a tabela de sensibilidade com D1 = R$ 2: linhas r 14%, 15%, 16%; colunas g 4%, 5%, 6%: "20,00 · 22,22 · 25,00 / 18,18 · 20,00 · 22,22 / 16,67 · 18,18 · 20,00". Um cartão: "nominal com nominal: r e g nominais, D em reais correntes (aula 1.5 A3)".

**NARRAÇÃO:**
Passo a passo, com uma empresa inventada. Ela pagou um real e cinquenta no ano passado.
Passo um: esse é o D zero. Passo dois: o dividendo do próximo ano. Com crescimento de quatro por cento, um real e cinquenta e seis. Esquecer esse passo e usar o dividendo passado é o erro mais comum.
Passo três: o retorno exigido menos o crescimento. Doze menos quatro, oito por cento. Passo quatro: um e cinquenta e seis dividido por zero vírgula zero oito. Dezenove reais e cinquenta.
Agora a tabela. Com dois reais de dividendo, mexa um ponto no retorno exigido e um ponto no crescimento: o valor vai de dezesseis e sessenta e sete a vinte e cinco reais. Um ponto em uma das premissas muda o valor em uns dez por cento; nas duas ao mesmo tempo, em até vinte e cinco. Por isso, um valor de Gordon é sempre uma faixa, nunca um número.
E a regra de ouro da aula um ponto cinco: se o retorno exigido é nominal, o crescimento também é nominal, com a inflação dentro. Real com real, nominal com nominal.
Um detalhe brasileiro: o JCP paga imposto na fonte, e o dividendo grande pode ter retenção, como você viu na aula onze ponto três. Se você usa o provento bruto, compare com um retorno exigido antes do imposto; se usa o líquido, com um líquido. Não misture.

#### A2 — O crescimento que o preço embute e o sustentável

**TELA:** a fórmula virada: "g implícito = (r × P − D0) ÷ (P + D0)". A conta da WEG: "(0,15 × 47,40 − 0,91) ÷ (47,40 + 0,91) = 6,20 ÷ 48,31 = 12,8%". Ao lado, a outra conta: "g sustentável = retenção × ROE = (1 − 60%) × 32,2% ≈ 12,9% (ROE da aula 10.7)". As duas setas se encontram: "≈ 13%". Embaixo, uma faixa: "economia brasileira, nominal, longo prazo: inflação ~4,8% + crescimento real ~2–3% ≈ 7–8% ao ano [análise]". Um aviso: "13% para sempre = a empresa fica maior que o país".

**NARRAÇÃO:**
Agora de trás para a frente, como na aula sete ponto oito. Você conhece o preço e o dividendo; quer saber o crescimento que o preço supõe. Isolando o g na fórmula de Gordon, a conta é: retorno exigido vezes o preço, menos o dividendo, dividido pelo preço mais o dividendo.
Na WEG, com quinze por cento: zero vírgula quinze vezes quarenta e sete e quarenta, menos zero vírgula nove um, dividido por quarenta e oito vírgula três um. Doze vírgula oito por cento ao ano. Para sempre.
Agora uma segunda conta, que vem da própria empresa. Se ela distribui sessenta por cento do lucro, retém quarenta. Se esse dinheiro retido rende o ROE, o lucro cresce retenção vezes ROE. Na WEG: quarenta por cento vezes trinta e dois, doze vírgula nove. É o **crescimento sustentável**.
As duas contas quase coincidem. O mercado está dizendo: a WEG vai continuar fazendo o que faz hoje. Por um tempo, isso é possível. Para sempre, não. A economia brasileira, em reais correntes, cresce na casa de sete ou oito por cento ao ano; raciocínio nosso, uma ordem de grandeza. Uma empresa que cresce treze por cento para sempre acaba maior que o país.
A saída não é dizer "está cara". É trocar o crescimento eterno por estágios.

#### A3 — Quando Gordon serve e quando explode

**TELA:** um gráfico com o valor subindo em curva quando g se aproxima de r = 15%: "valor por R$ 1 de dividendo: g 10% → 20 · g 12% → 33 · g 13% → 50 · g 14% → 100". Depois, um modelo de dois estágios, marcado "[exemplo]": "D0 = R$ 1,00 · 5 anos a 12% · depois 5% para sempre · r 15%". Tabela: "D1 1,12 (VP 0,97) · D2 1,25 (0,95) · D3 1,40 (0,92) · D4 1,57 (0,90) · D5 1,76 (0,88) → soma 4,62". "Valor no ano 5 = 1,76 × 1,05 ÷ 0,10 = 18,50 → VP 9,20". "Total ≈ R$ 13,82 × Gordon simples a 5% = R$ 10,50". Um cartão: "serve: pagadoras maduras, bancos, FIIs (aula 7.8) · não serve: crescimento rápido, quem não paga dividendo".

**NARRAÇÃO:**
Por dentro do modelo, veja o que acontece quando o crescimento se aproxima do retorno exigido de quinze por cento. Com dez de crescimento, cada real de dividendo vale vinte. Com doze, trinta e três. Com treze, cinquenta. Com catorze, cem. O valor explode. É o que quase aconteceu na WEG: com doze vírgula oito, a fórmula consegue "justificar" qualquer preço.
A saída é dividir o tempo em **estágios**. Uma empresa inventada paga um real hoje. Por cinco anos, o dividendo cresce doze por cento; depois, cinco por cento para sempre. Retorno exigido, quinze.
Primeiro estágio: os cinco dividendos, um a um, trazidos a hoje. Somam quatro reais e sessenta e dois.
Segundo estágio: no fim do ano cinco, a empresa vira madura, e aí Gordon funciona. O valor naquele ponto é dezoito e cinquenta. Trazido a hoje, nove e vinte.
Total: treze e oitenta e dois. Bem mais que os dez e cinquenta de Gordon simples com cinco por cento, e bem menos que os cinquenta da fórmula com treze. Existe uma versão de atalho, o modelo H, que faz isso numa linha; a ideia é a mesma.
Gordon de um estágio serve para pagadoras maduras, para bancos e para fundos imobiliários. Para empresas em crescimento, use estágios ou o fluxo de caixa descontado da aula doze ponto sete. E para quem não paga dividendo, ele não diz nada.

#### A4 — Bazin em ações

**TELA:** a regra "preço-teto = dividendo anual ÷ 6%" e o ponteiro "aula 7.8 A4". Na WEG: "0,91 ÷ 0,06 = R$ 15,17". A leitura por Gordon, marcada "[análise]": "6% = r − g → com r de 15%, aceitar 6% supõe g = 9% ao ano para sempre". Dois exemplos inventados lado a lado: "Empresa A: paga 100% do lucro, não cresce · dividendo R$ 3 → teto R$ 50" e "Empresa B: paga 30%, cresce 15% · dividendo R$ 1 → teto R$ 16,67". Etiqueta final: "filtro de rendimento, não valor".

**NARRAÇÃO:**
O **preço-teto de Bazin** você já viu nos fundos, na aula sete ponto oito: dividendo anual dividido por seis por cento. Em ações, ele é ainda mais popular.
Na WEG, noventa e um centavos divididos por zero vírgula zero seis: quinze reais e dezessete.
Leia a regra pelo Gordon. Um rendimento de seis por cento é o retorno exigido menos o crescimento. Se você exige quinze, aceitar seis supõe que o dividendo cresce nove por cento ao ano, para sempre. A regra não diz isso em voz alta, mas é o que ela supõe.
E ela tem um defeito pior: premia quem distribui tudo. Uma empresa inventada que paga todo o lucro e não cresce, com três reais de dividendo, ganha um teto de cinquenta. Outra que paga só trinta por cento porque reinveste o resto a juros altos, com um real de dividendo, ganha um teto de dezesseis. A regra pune justamente o reinvestimento que cria valor.
O seis por cento fixo ignora os juros do dia, o risco e o crescimento. É um filtro de rendimento. Valor, não.

#### A5 — O número de Graham, e as crenças erradas

**TELA:** a fórmula "√(22,5 × LPA × VPA)" e de onde vem o 22,5: "P/L máximo 15 × P/VP máximo 1,5". Na WEG: "LPA 1,52 · VPA = 17,42 ÷ 4,197 = 4,15 → √(22,5 × 1,52 × 4,15) = √141,9 = R$ 11,91". Uma lista de limites: "não funciona com lucro negativo · ignora juros, ROE e crescimento · P/L 15 vem dos juros americanos de outra época · não se aplica a FII · a fórmula é derivada dos critérios de Graham, não escrita por ele". Depois, três frases que ganham ✗: "Dividend yield alto é ação barata" → "o dividendo pode estar para cair (A4)". "Gordon dá o valor exato" → "um ponto muda ~10% (A1)". "Preço acima do teto é ação cara" → "o teto supõe crescimento baixo (A2, A4)".

**NARRAÇÃO:**
A segunda regra de bolso é o **número de Graham**: a raiz de vinte e dois vírgula cinco vezes o lucro por ação vezes o patrimônio por ação. O vinte e dois e meio vem de dois limites que Benjamin Graham sugeria, no livro O Investidor Inteligente, para o investidor defensivo: pagar no máximo quinze vezes o lucro e uma vez e meia o patrimônio. A fórmula foi montada depois, a partir desses critérios; ele não a escreveu assim.
Na WEG: lucro por ação de um e cinquenta e dois, patrimônio por ação de quatro e quinze. A raiz dá onze reais e noventa e um.
Os limites: com lucro negativo, a conta nem existe. Ela não olha juros, nem ROE, nem crescimento: uma empresa que rende trinta e dois por cento sobre o patrimônio é tratada como uma que rende seis. E o quinze vezes o lucro foi pensado para os juros americanos de décadas atrás. Também não serve para fundos imobiliários.
Três crenças erradas. "Dividend yield alto é ação barata." Às vezes é o mercado esperando um corte do dividendo. "Gordon dá o valor exato." Um ponto numa premissa muda uns dez por cento. "Preço acima do teto é ação cara." O teto só supõe um crescimento baixo; se a empresa cresce mais, ele está errado, não o preço.
Usar dividendos para montar uma carteira de renda é estratégia, assunto do módulo dezessete.

### 7. Com a IA (≈ 1 min 5 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, a conta de Gordon. Depois, o crescimento implícito e as regras de bolso, onde ela tropeça.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Uma ação pagou R$ 2,40 de dividendo no último ano. O dividendo cresce 3% ao ano e eu exijo 11%. Quanto ela vale pelo modelo de Gordon? Mostre as contas." Marcas: "D1 = 2,40 × 1,03 = 2,472 ✓ · 2,472 ÷ 0,08 = R$ 30,90 ✓ · usou 2,40 ÷ 0,08 = 30,00 ✗". Lista "confira": "1 · D1, não D0" · "2 · r maior que g" · "3 · deu um número exato sem faixa? peça a tabela".

**NARRAÇÃO:**
Dê o dividendo do último ano, o crescimento e o retorno exigido. Confira três coisas: ela calculou o dividendo do próximo ano antes de dividir? Conferiu que o retorno exigido é maior que o crescimento? E entregou uma faixa, com a tabela de sensibilidade, ou só um número? Se veio um número só, peça a tabela.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Preço R$ 60, dividendo do último ano R$ 1,20, retorno exigido 14%. Que crescimento perpétuo o preço supõe?" Confira: "(0,14 × 60 − 1,20) ÷ 61,20 = 11,8% ✓ · 'g = 14% − 2% = 12%' (aproximação, sem dizer) ~ · comparou com o crescimento da economia? ✓". "2 · Calcule o preço-teto de Bazin e o número de Graham (LPA R$ 4, VPA R$ 25) e diga se a ação está barata." Confira: "Bazin 1,20 ÷ 0,06 = R$ 20 ✓ · Graham √(22,5 × 4 × 25) = R$ 47,43 ✓ · 'está cara, venda' ✗ (filtros, não valor; método, não recomendação)".

**NARRAÇÃO:**
Dois pedidos.
O primeiro, o crescimento implícito da parte A dois. A conta exata dá onze vírgula oito por cento. Muitas vezes a IA usa o atalho, retorno menos rendimento, e dá doze sem avisar que aproximou. Pior: raramente compara o resultado com o crescimento possível da economia. Esse julgamento é seu.
O segundo, as regras de bolso. A IA calcula Bazin e Graham sem errar, e logo depois conclui "está barata" ou "está cara", como se fossem preços justos. Corte essa conclusão: são filtros que supõem crescimento baixo, e o curso ensina método, não recomendação. Outro erro típico: aplicar Graham a um fundo imobiliário, ou a uma empresa com prejuízo.

### 8. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: Gordon diz que uma ação vale o dividendo do próximo ano dividido pelo retorno exigido menos o crescimento. Use-o de trás para a frente, para ver que crescimento o preço supõe, e em estágios quando a empresa ainda cresce. Bazin e Graham são filtros, não valor.
Na próxima aula, a peça que aparece em todas as fórmulas: o retorno exigido, calculado com dados brasileiros.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Uma empresa madura pagou R$ 3,00 de dividendo no último ano, com crescimento esperado de 4% e retorno exigido de 13%. Quanto vale por Gordon? E se o retorno exigido for 12%? *(→ §2, A1)*
2. Uma ação custa R$ 80 e pagou R$ 1,60 no último ano. Você exige 15%. Que crescimento perpétuo o preço supõe, e o que você conclui se a economia cresce uns 7% ao ano em termos nominais? *(→ A2, A3)*
3. Um amigo diz: "a ação X paga 10% de dividend yield e está abaixo do preço-teto de Bazin; é a compra mais segura da bolsa". O que você pergunta antes? *(→ A4, A5)*

<details><summary>Respostas</summary>

1. D1 = 3,00 × 1,04 = 3,12; com 13%: 3,12 ÷ 0,09 = **R$ 34,67**; com 12%: 3,12 ÷ 0,08 = **R$ 39,00**. Um ponto no retorno exigido muda o valor em ~12%. (§2, A1)
2. g = (0,15 × 80 − 1,60) ÷ (80 + 1,60) = 10,40 ÷ 81,60 ≈ **12,7%**. Acima dos ~7% da economia: só faz sentido por alguns anos; para sempre, não. Use estágios. (A2, A3)
3. O dividendo vai se manter? (yield alto pode ser o mercado esperando corte); quanto do lucro é pago e se sobra para reinvestir; qual o retorno exigido e o crescimento que o Bazin supõe. Bazin é filtro, não valor. (A4, A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Escolha uma companhia aberta pagadora de dividendos (como caso de estudo). Na DVA da DFP (→ aula 10.6 A3), some JCP e dividendos sobre o lucro do ano e divida pelo número de ações (→ aula 11.1 A3): é o seu D0. Calcule o payout (A2).
2. Com um retorno exigido de 15% (premissa; a aula 12.6 o calcula), calcule o crescimento implícito no preço de um dia (A2) e o crescimento sustentável, retenção × ROE (→ aula 10.7 A2). Compare os dois com o crescimento nominal da economia.
3. Monte a tabela de Gordon com r de 14% a 16% e g de 3% a 5% (A1) e, se a empresa ainda cresce rápido, um modelo de dois estágios (A3). Calcule também Bazin e Graham e escreva uma linha sobre o que cada um supõe (A4, A5). Não conclua "compre" nem "venda".

## Frase-resumo

> **Gordon: valor = dividendo do próximo ano ÷ (retorno exigido − crescimento), só com r maior que g. Use-o de trás para a frente e em estágios; Bazin e Graham são filtros, não valor.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Modelo de Gordon | valor = D1 ÷ (r − g): a soma dos dividendos futuros que crescem a taxa constante para sempre |
| D0 × D1 | dividendo do último ano × dividendo esperado para o próximo (D0 × (1 + g)) |
| Retorno exigido (r) | o retorno que você exige para ter a ação; o custo de oportunidade |
| Crescimento perpétuo (g) | a taxa a que o dividendo cresce para sempre; precisa ser menor que r |
| Crescimento implícito | o g que o preço de hoje supõe: (r × P − D0) ÷ (P + D0) |
| Crescimento sustentável | retenção × ROE: quanto o lucro cresce reinvestindo a parte retida ao ROE |
| Payout e retenção | parte do lucro paga como provento e a parte que fica na empresa |
| Modelo em estágios | crescimento alto por alguns anos e Gordon depois (o modelo H é um atalho) |
| Dividend yield | provento de 12 meses ÷ preço |
| Preço-teto de Bazin | dividendo ÷ 6%: filtro de rendimento que supõe r − g = 6% |
| Número de Graham | √(22,5 × LPA × VPA): filtro derivado de P/L máximo 15 e P/VP máximo 1,5 |
