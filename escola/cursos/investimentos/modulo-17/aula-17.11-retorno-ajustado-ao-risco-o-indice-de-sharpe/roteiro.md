# Aula 17.11 — Retorno ajustado ao risco: o índice de Sharpe

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 17 · Estratégias e composição de carteiras (bloco B · a matemática da carteira) |
| Duração-alvo | ~10,5 min de narração (≈ 1.832 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno calcula o **índice de Sharpe** de um ativo ou de uma carteira — a média do retorno **acima da taxa livre de risco** (o excesso, mês a mês) dividida pela volatilidade desse excesso, e anualizada por √12 — e compara duas carteiras **no mesmo período e contra o mesmo benchmark**; lê o número (quanto prêmio cada ponto de balanço pagou); diz o que o Sharpe esconde (série curta, mês extremo, ativo sem marcação, imposto diferente dos dois lados, correlação com o resto da carteira); reconhece, sem calcular, o índice de Sortino, o índice de informação e a perda máxima. |
| Pré-requisito | Aula 17.10 (benchmark pela finalidade; a mesma conta → aula 17.10 A1, A2), aula 2.7 (desvio padrão amostral, planilha e anualização por √12 → aula 2.7 A1, A2, A3; o que a volatilidade não mede → aula 2.7 A4), aula 17.5 (o risco de dois ativos; correlação → aula 17.5 A2), aula 17.4 (acumular e anualizar → aula 17.4 A3); usa a régua líquida (→ aula 3.10 A3) e o CDI (→ aula 2.3) |
| Fontes (internas, não narradas) | GRADE, linha 17.11 ("calcular o Sharpe e comparar duas carteiras com o mesmo benchmark"; C-Pro I 4 · CFA IF; era a v0 15.6; a escrever) · **William F. Sharpe, "The Sharpe Ratio", *The Journal of Portfolio Management*, outono de 1994**, https://web.stanford.edu/~wfsharpe/art/sr/sr.htm (lido 2026-12-16): a medida foi proposta em "Mutual Fund Performance", *Journal of Business*, jan/1966, com o nome *reward-to-variability ratio*; versão histórica = média do retorno diferencial (fundo − benchmark, que pode ser a taxa sem risco) ÷ desvio padrão desse diferencial; "The Sharpe Ratio is not independent of the time period over which it is measured"; "it is essential to remember that the Sharpe Ratio does not take correlations into account" · **CFA Institute, *Elements of an Investment Policy Statement for Individual Investors*, mai/2010**, seção 4b, https://rpc.cfainstitute.org/-/media/documents/article/position-paper/investment-policy-statement-individual-investors.pdf (lido 2026-12-16): exemplo de métricas de risco "annualized standard deviation of portfolio returns relative to each portfolio's specified benchmark" e "the information ratio" · **carteira histórica do M17** (`m17/dados.md`): B3 COTAHIST 2025 e 2026, https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2025.ZIP e https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2026.ZIP; BCB/SGS 4391 (CDI mensal), https://api.bcb.gov.br/dados/serie/bcdata.sgs.4391/dados?formato=json&dataInicial=01/01/2025&dataFinal=31/12/2026 (lidos 2026-12-16); fev/2025–nov/2026, 22 meses, retorno de preço (cota do ETF), CDI bruto · contas do Sharpe (BOVA11 0,44 · C1 0,15 · C2 −0,10 · IVVB11 −0,29 · XFIX11 −0,38; 2025 × 2026; Sortino; perda máxima; versão com CDI × 0,85): **[análise]**, conta nossa (script `m17/sharpe.py`) · carteiras C1 e C2: definição do plano do módulo **[exemplo]** com dados reais · índice de Sortino: só nomeado (origem não aberta: [não verificado]) · Da prática: **[análise]** |
| Caso real | A carteira histórica do módulo, de fevereiro de 2025 a novembro de 2026, contra o CDI (casos de estudo, não recomendação). O BOVA11 rendeu 43% e o CDI 27,6%: Sharpe 0,44. A C1 (50% CDI, 30% XFIX11, 20% BOVA11) rendeu 29%: Sharpe 0,15. A C2, com 20% de IVVB11, balançou menos (desvio de 3,1% ao ano contra 5,0%) e teve Sharpe −0,10, porque o dólar caiu 4,8% no período. E o mesmo cálculo, partido em dois, vira de lado: a C1 teve Sharpe 1,53 em 2025 e −0,79 em 2026. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-16): primeira versão (era a v0 15.6; GRADE: "a escrever"). Promessas cumpridas: aula 2.7 ("volatilidade de carteira, correlação e Sharpe não entram (17.5, 17.11)") → §2, §3, A1–A3. **Decisões aplicadas por recomendação (dono avalia):** GRADE D6 (Com a IA), D7 (Da prática [análise]); carteiras C1 e C2 do plano do módulo. A taxa livre usada é o CDI bruto (convenção do cálculo); o efeito de comparar com o CDI líquido é mostrado em A3, sem escolher por você. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** dois cartões, de fevereiro de 2025 a novembro de 2026. "BOVA11: +43,1%". "C1 (50% CDI · 30% XFIX11 · 20% BOVA11): +29,1%". Uma pergunta grande: "qual foi melhor?". Embaixo, dois gráficos pequenos: a linha do BOVA11 sobe aos solavancos, com um tombo de 10% em outubro de 2026; a da C1 sobe quase reta.

**NARRAÇÃO:**
Duas carteiras, os mesmos vinte e dois meses. Uma rendeu quarenta e três por cento; a outra, vinte e nove. Qual foi melhor?
Se você respondeu "a de quarenta e três", olhe o caminho: uma subiu aos trancos, a outra quase em linha reta. Retorno sozinho não diz quanto susto você pagou por ele. Nesta aula, o número que junta as duas coisas: o índice de Sharpe.

### 2. O conceito: quanto prêmio por unidade de balanço (≈ 2 min)

**TELA:** uma fração grande. No numerador: "retorno da carteira − taxa livre de risco (aqui, o CDI)" com a etiqueta "o prêmio: o que você ganhou por ter saído do sem risco". No denominador: "volatilidade desse excesso (aula 2.7)" com a etiqueta "o balanço que você aguentou". Ao lado, o nome original: "*reward-to-variability ratio*, William Sharpe, 1966". Embaixo, três leituras: "positivo: pagou acima do CDI" · "perto de zero: o balanço não foi pago" · "negativo: rendeu menos que o CDI, e ainda balançou".

**NARRAÇÃO:**
O índice de Sharpe é uma divisão.
Em cima, o **prêmio**: quanto a carteira rendeu acima da taxa livre de risco. No Brasil, para quem conta em reais, a referência de risco quase zero é o CDI, que você conhece desde o módulo dois. Se a carteira rendeu um e meio por cento num mês e o CDI rendeu um, o prêmio do mês foi meio ponto.
Embaixo, o **balanço**: a volatilidade desse prêmio, o desvio padrão da aula dois sete.
A divisão responde a uma pergunta só: para cada ponto de balanço que você aguentou, quantos pontos de prêmio você recebeu?
O nome vem do economista americano William Sharpe, que propôs a medida em 1966 para comparar fundos. Ele a chamou de "razão entre recompensa e variabilidade". O nome não pegou; o dele, sim.
A leitura é simples. Sharpe positivo: a carteira pagou acima do CDI pelo balanço. Perto de zero: você balançou de graça. Negativo: rendeu menos que o CDI, e ainda por cima balançou.
E uma regra de uso, que é metade da aula: Sharpe só se compara com Sharpe **do mesmo período, contra a mesma taxa**. Fora disso, o número não quer dizer nada.

### 3. Exemplo real: cinco Sharpes nos mesmos 22 meses (≈ 1 min 45 s)

**TELA:** uma tabela, "fev/2025 a nov/2026 · contra o CDI · [análise], retorno de preço, conta nossa". Colunas: "rendeu no período · prêmio médio por mês · balanço do prêmio por mês · Sharpe anual". Linhas: "BOVA11 · +43,1% · +0,65 · 5,04 · **0,44**"; "C1 · +29,1% · +0,06 · 1,45 · **0,15**"; "C2 (40% CDI · 25% XFIX11 · 15% BOVA11 · 20% IVVB11) · +26,9% · −0,03 · 0,89 · **−0,10**"; "IVVB11 · +16,9% · −0,33 · 3,96 · **−0,29**"; "XFIX11 · +21,0% · −0,23 · 2,09 · **−0,38**". No topo, "CDI no período: +27,6% (14,2% ao ano)". Rodapé: "B3 (COTAHIST), BCB/SGS 4391 · casos de estudo, não recomendação".

**NARRAÇÃO:**
A carteira histórica do módulo, de fevereiro de 2025 a novembro de 2026, contra o CDI, que rendeu vinte e sete e meio por cento no período.
O BOVA onze, o fundo de índice do Ibovespa, rendeu quarenta e três. Ganhou do CDI, em média, perto de dois terços de ponto por mês, mas com um balanço de cinco pontos por mês. Sharpe de zero vírgula quarenta e quatro.
A C1, a carteira de metade CDI, trinta por cento no fundo de índice de FII e vinte no de ações, rendeu vinte e nove. Ganhou do CDI só seis centésimos de ponto por mês, com um balanço bem menor. Sharpe de zero vírgula quinze. Pela conta, o BOVA onze pagou mais por cada ponto de susto.
A C2, que troca parte de tudo por vinte por cento de ações americanas em reais, balançou menos ainda. Mas o dólar caiu quase cinco por cento no período, e ela ficou um pouco abaixo do CDI: Sharpe negativo.
E dois ativos com Sharpe negativo: o IVVB onze e o XFIX onze, o fundo de índice dos fundos imobiliários, ambos abaixo do CDI nesses meses.
Antes de tirar conclusão, guarde três avisos que a tela já mostra: são vinte e dois meses, é retorno de preço, e o CDI ali é bruto. A parte "Aprofundando" volta a cada um.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. "Um número só: compara rápido duas carteiras" × "o que fica de fora: a ordem dos meses, o pior mês, o imposto, como o ativo combina com o resto".

**NARRAÇÃO:**
O que você abre mão. O Sharpe espreme retorno e risco num número só, e isso é ótimo para comparar. Mas o que ele espreme some: a ordem dos meses, o tamanho do pior tombo, o imposto de cada lado, e como o ativo se combina com o resto da carteira. Use-o como um primeiro filtro, nunca como a decisão.

### 5. Da prática (≈ 20 s)

**TELA:** um cartão "[análise]": "antes de comparar dois Sharpes, escreva as três coisas que precisam ser iguais: o período, a taxa livre e a frequência dos dados (mensal com mensal)".

**NARRAÇÃO:**
Um hábito, raciocínio nosso: antes de comparar dois Sharpes, escreva numa linha o período, a taxa livre e a frequência dos dados. Se alguma das três for diferente, a comparação não vale, por mais bonito que o número seja.

### 6. Aprofundando (≈ 6 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · a conta, passo a passo", "A2 · comparar duas carteiras no mesmo período", "A3 · o que o Sharpe esconde", "A4 · outras medidas, só para reconhecer", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: prêmio sobre o CDI dividido pelo balanço, e sempre no mesmo período. Agora, cinco partes: a conta à mão e na planilha, a comparação certa, o que o número esconde, três medidas parentes, e as crenças erradas.

#### A1 — A conta, passo a passo

**TELA:** uma série curta, "[exemplo]", quatro meses. "Carteira: +2% · −1% · +3% · +1%". "CDI: +1% · +1% · +1% · +1%". Cinco passos. "1 · excesso de cada mês = carteira − CDI: +1 · −2 · +2 · 0". "2 · média do excesso: (1 − 2 + 2 + 0) ÷ 4 = +0,25 ponto por mês". "3 · desvio padrão do excesso (n − 1, aula 2.7 A1): desvios +0,75 · −2,25 · +1,75 · −0,25 → quadrados 0,5625 · 5,0625 · 3,0625 · 0,0625 → soma 8,75 ÷ 3 = 2,92 → raiz ≈ 1,71". "4 · Sharpe do mês = 0,25 ÷ 1,71 ≈ 0,146". "5 · Sharpe anual ≈ 0,146 × √12 ≈ 0,146 × 3,46 ≈ **0,51**". Depois, a planilha: "coluna A: carteira · coluna B: CDI · coluna C: =A2−B2 · =MÉDIA(C2:C23)/DESVPAD.A(C2:C23)*RAIZ(12)". Rodapé: "a raiz de 12 supõe meses independentes, como na aula 2.7 A3".

**NARRAÇÃO:**
A conta em cinco passos, com quatro meses de exemplo. A carteira rendeu dois, menos um, três e um por cento. O CDI, um por cento em cada mês.
Primeiro, o excesso de cada mês: carteira menos CDI. Dá mais um, menos dois, mais dois e zero.
Segundo, a média do excesso: a soma dá um; dividido por quatro, zero vírgula vinte e cinco ponto por mês.
Terceiro, o desvio padrão do excesso, exatamente como na aula dois sete: os desvios em relação à média, ao quadrado, somados, divididos por n menos um, que aqui é três, e a raiz. Dá perto de um vírgula setenta e um.
Quarto, a divisão: zero vírgula vinte e cinco sobre um vírgula setenta e um, perto de zero vírgula quinze. Esse é o Sharpe do mês.
Quinto, para falar em ano, multiplique pela raiz de doze, perto de três e meio. O Sharpe anual fica em torno de zero vírgula cinquenta e um.
Por que o excesso de cada mês, e não o retorno do período menos o CDI do período? Porque é a definição do próprio Sharpe para a versão histórica: a média do excesso dividida pelo desvio do excesso. Quando o CDI quase não varia, as duas contas dão perto. Mas faça sempre igual, para que dois números sejam comparáveis.
Na planilha, são três colunas: a carteira, o CDI e a diferença. Uma fórmula só: a média da diferença, dividida pelo desvio padrão amostral da diferença, vezes a raiz de doze. Os dados: os preços do fim de cada mês, como no módulo quatro, e o CDI mensal no sistema de séries do Banco Central, série quatro três nove um.

#### A2 — Comparar duas carteiras no mesmo período

**TELA:** três quadros. Quadro 1, "a mesma régua": "C1 × C2 · mesmo período (fev/25–nov/26) · mesma taxa (CDI) · mesma frequência (mensal) → C1 0,15 × C2 −0,10 ✓ comparação válida". Quadro 2, "o período partido em dois [análise]": "2025 (fev–dez): C1 **1,53** · BOVA11 1,20 · XFIX11 1,44" e "2026 (jan–nov): C1 **−0,79** · BOVA11 0,04 · XFIX11 −2,88". Quadro 3, com ✗: "Sharpe da C1 em 2025 (1,53) × Sharpe de um fundo de 2026 publicado num site → períodos diferentes, não compara". Embaixo, a frase de Sharpe: "the Sharpe Ratio is not independent of the time period over which it is measured".

**NARRAÇÃO:**
A comparação certa tem três coisas iguais: o período, a taxa livre e a frequência. C1 contra C2, nos mesmos vinte e dois meses, contra o CDI, com dados mensais: zero vírgula quinze contra menos zero vírgula dez. Essa comparação vale.
Agora veja o que acontece quando o período muda. Partindo os mesmos dados em dois: em 2025, de fevereiro a dezembro, a C1 teve Sharpe de um vírgula cinquenta e três, e o fundo de índice de FII, um vírgula quarenta e quatro. Em 2026, a C1 caiu para menos zero vírgula setenta e nove, e o de FII, para menos dois vírgula oitenta e oito. A mesma carteira, a mesma regra, e o número virou de lado.
O próprio Sharpe escreveu, em 1994, que o índice depende do período em que é medido. Por isso, comparar o Sharpe da sua carteira em 2025 com o de um fundo em 2026, tirado de um site, é comparar coisas diferentes.
E quando a finalidade pede outro benchmark, como o IFIX para uma carteira de renda com fundos imobiliários, você vê a diferença para ele na aula dezessete dez. O Sharpe responde a outra pergunta: quanto prêmio sobre o sem risco o balanço pagou.

#### A3 — O que o Sharpe esconde

**TELA:** cinco cartões. "1 · Série curta: 22 meses; o número de 2025 e o de 2026 têm sinais opostos (A2)". "2 · O pior mês: out/2026, BOVA11 −10,2%; a perda máxima do BOVA11 no período foi −10,7% e a da C1, −2,3%; o desvio padrão trata subir e cair igual (aula 2.7 A4)". "3 · O que não é marcado parece sem risco: o CDI tem balanço de 0,33% ao ano; um título levado na curva, sem preço de mercado, também parece; a marcação existe (aula 3.6)". "4 · Imposto diferente dos dois lados: XFIX11 isento × CDI bruto · trocando o CDI por CDI × 0,85 (simplificação), o Sharpe do XFIX11 vai de −0,38 para −0,10 [análise]". "5 · Correlação: 'the Sharpe Ratio does not take correlations into account' (Sharpe, 1994) · IVVB11 tem Sharpe −0,29 sozinho, e na C2 derrubou o balanço da carteira de 4,96% para 3,09% ao ano".

**NARRAÇÃO:**
Cinco coisas que o número esconde.
Um: **série curta**. Vinte e dois meses é pouco. Você acabou de ver o sinal trocar de um ano para o outro.
Dois: **o pior mês**. O desvio padrão trata subir e cair do mesmo jeito, e não diz a ordem dos meses, como na aula dois sete. O BOVA onze teve um outubro de menos dez por cento. Da maior alta até o fundo, ele perdeu perto de onze por cento; a C1, pouco mais de dois.
Três: **o que não tem preço de mercado parece não ter risco**. O CDI balança quase nada. Um título levado na curva também parece estável, mas a marcação a mercado da aula três seis existe, só não aparece no extrato.
Quatro: **imposto diferente dos dois lados**. O fundo de índice de FII é isento para a pessoa física nas condições da lei; o CDI paga imposto. A conta com o CDI bruto prejudica o fundo isento. Numa simplificação nossa, trocando o CDI por oitenta e cinco por cento dele, o Sharpe do XFIX onze sai de menos zero vírgula trinta e oito para menos zero vírgula dez. Continua negativo, mas a distância muda. É a regra da aula três dez: líquido com líquido.
Cinco, e mais importante para quem monta carteira: **a correlação**. O Sharpe olha o ativo sozinho. O próprio Sharpe avisou: o índice não leva em conta as correlações. O IVVB onze, sozinho, teve Sharpe negativo. Dentro da C2, ele derrubou o balanço da carteira inteira de quase cinco para pouco mais de três por cento ao ano, porque andava ao contrário das ações daqui, como na aula dezessete cinco. Um ativo de Sharpe ruim pode ser uma boa peça.

#### A4 — Outras medidas, só para reconhecer

**TELA:** três cartões, cada um com "o que mede" e um número da carteira histórica [análise]. "**Sortino** · só o balanço para baixo (os meses abaixo da taxa) no denominador · BOVA11: 8 meses abaixo do CDI em 22". "**Índice de informação** · excesso sobre o **benchmark** (não sobre o sem risco) ÷ o balanço desse excesso · mede quanto a carteira se afasta do benchmark e se isso pagou · citado pelo CFA Institute (2010) como métrica de risco de uma política de investimento". "**Perda máxima** (*drawdown*) · a maior queda de um pico até o fundo seguinte · BOVA11 −10,7% · XFIX11 −7,1% · C1 −2,3% · C2 −0,9% (todas terminando em out/2026)". Rodapé: "reconhecer, não calcular: o curso não cobra estas contas".

**NARRAÇÃO:**
Três parentes do Sharpe que você vai encontrar em relatórios de fundos. Só para reconhecer.
O **Sortino** troca o denominador: em vez de todo o balanço, só o balanço dos meses ruins, abaixo da taxa. A ideia é não punir a carteira por subir demais.
O **índice de informação** troca a referência: em vez do CDI, o benchmark da carteira. Ele mede se o quanto você se afastou do benchmark foi pago. O instituto dos analistas CFA cita esse índice como uma das métricas de risco que uma política de investimento pode pedir num relatório.
E a **perda máxima**: a maior queda entre um pico e o fundo seguinte. É o número que o seu estômago sente. Na carteira histórica, menos onze por cento no BOVA onze, menos sete no fundo de índice de FII, pouco mais de menos dois na C1 e menos de um na C2.

#### A5 — As crenças erradas

**TELA:** quatro frases que ganham ✗, cada uma com a correção. "'Sharpe alto = vai render mais' ✗ → é retrato do passado; o da C1 virou de 1,53 para −0,79". "'Sharpe negativo = ativo ruim para a minha carteira' ✗ → IVVB11 −0,29 sozinho, e reduziu o balanço da C2". "'Um ano de dados basta' ✗ → dois anos e o sinal já trocou; e o número depende do período (Sharpe, 1994)". "'Dá para comparar o Sharpe de dois sites' ✗ → período, taxa livre e frequência diferentes".

**NARRAÇÃO:**
Quatro crenças erradas.
"Sharpe alto quer dizer que vai render mais." É um retrato do passado. O da C1 foi de um e meio em 2025 para negativo em 2026.
"Sharpe negativo é ativo ruim para a minha carteira." O IVVB onze teve Sharpe negativo sozinho e reduziu o balanço da carteira.
"Um ano de dados basta." Em dois anos, o sinal já trocou.
"Dá para comparar o Sharpe que aparece em dois sites." Só se o período, a taxa e a frequência forem iguais, e quase nunca são.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, a conta. Depois, a comparação e as ressalvas.

#### IA1 — o básico com a IA

**TELA:** o pedido: "[colo duas colunas: retornos mensais da carteira e do CDI, 22 meses] Calcule o índice de Sharpe anualizado: excesso mês a mês, média, desvio padrão amostral do excesso, × √12. Mostre cada passo". Confira: "usou o excesso de cada mês ✓"; "dividiu pelo desvio do retorno, não do excesso, sem dizer ✗"; "anualizou a média × 12 e o desvio × 12 ✗ (o desvio vai com √12)"; "usou desvio populacional (n) sem dizer ✗".

**NARRAÇÃO:**
Cole as duas colunas e peça a conta passo a passo. Confira três erros comuns: dividir pelo desvio do retorno em vez do desvio do excesso, sem avisar; anualizar o desvio multiplicando por doze, quando é pela raiz de doze; e usar o desvio da população, com n, em vez do amostral. Refaça um passo na sua planilha.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "[colo as séries de duas carteiras e do CDI, mesmo período] Compare os Sharpes. Diga: o período e a taxa são iguais? Divida a série em duas metades e recalcule. Qual a perda máxima de cada uma? Algum ativo é isento e o CDI é bruto? O que o Sharpe não mostra sobre como cada carteira combina com o resto?". Confira: "recalculou nas duas metades e mostrou a troca de sinal ✓"; "comparou com um Sharpe 'de mercado' de outro período ✗"; "concluiu 'compre a de Sharpe maior' ✗ (o Sharpe não decide e não é recomendação)"; "ignorou a diferença de imposto ✗".

**NARRAÇÃO:**
No aprofundamento, peça a comparação com as ressalvas desta aula: as duas metades do período, a perda máxima, o imposto de cada lado e a correlação. Pegue três erros: trazer um Sharpe "de mercado" de outro período, concluir "fique com a de Sharpe maior", como se o número decidisse, e esquecer que um lado é isento e o outro não.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próximo bloco: composições por finalidade · aula 17.12, renda mensal com FII: a renda-alvo".

**NARRAÇÃO:**
Resumindo: o Sharpe é o prêmio sobre o sem risco dividido pelo balanço desse prêmio; só se compara no mesmo período, com a mesma taxa, e ele não vê o pior mês, o imposto nem a correlação.
Fecha aqui a matemática da carteira. Na próxima aula, começam as composições por finalidade, pela renda mensal com fundos imobiliários: quanto patrimônio uma renda pede.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Três meses: carteira +1,5%, +0,5%, +2,5%; CDI +1,0% nos três. Calcule o Sharpe mensal e o anual. *(→ A1)*
2. Um site mostra o fundo X com Sharpe 1,2 (2021–2023) e o seu cálculo da sua carteira dá 0,4 (2025–2026). Qual é melhor? *(→ §2, A2)*
3. O ativo Z tem Sharpe negativo no período, mas, quando entra com 20% na sua carteira, o balanço dela cai muito. Você o descarta pelo Sharpe? *(→ A3; aula 17.5 A2)*

<details><summary>Respostas</summary>

1. Excessos: +0,5 · −0,5 · +1,5 → média +0,5; desvios 0 · −1 · +1 → quadrados 0 · 1 · 1 = 2 ÷ 2 = 1 → desvio 1. Sharpe mensal = 0,5 ÷ 1 = **0,5**; anual ≈ 0,5 × 3,46 ≈ **1,73**. (A1)
2. Não dá para dizer: períodos diferentes (e talvez taxa e frequência diferentes). O Sharpe depende do período; só compara no mesmo período, contra a mesma taxa, com a mesma frequência. (§2, A2)
3. Não. O Sharpe olha o ativo sozinho e não leva em conta a correlação; um ativo que anda ao contrário do resto pode reduzir o balanço da carteira (caso IVVB11 na C2). A decisão é de composição, não do número isolado. (A3; aula 17.5 A2)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 40 min, fora do vídeo)

1. Pegue duas carteiras de exemplo (podem ser C1 e uma variação sua, com pesos diferentes) e 12 a 24 meses de retornos mensais dos ativos dela (preços de fim de mês, módulo 4; CDI mensal, SGS 4391).
2. Monte a planilha de A1: retorno da carteira, CDI, excesso, e o Sharpe anualizado das duas.
3. Parta o período em duas metades e recalcule (A2). O sinal se manteve?
4. Escreva, para cada carteira, as cinco ressalvas de A3: tamanho da série, pior mês (perda máxima), algum ativo sem marcação, imposto de cada lado, e como um ativo combina com o resto.
5. Termine com uma frase: "o Sharpe me diz que…, e não me diz que…".

## Frase-resumo

> **O Sharpe é o prêmio sobre o sem risco dividido pelo balanço desse prêmio. Só se compara no mesmo período, com a mesma taxa e a mesma frequência, e ele não vê o pior mês, o imposto nem a correlação com o resto da carteira.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Índice de Sharpe | média do excesso sobre a taxa livre de risco ÷ desvio padrão desse excesso; anualiza-se × √12 com dados mensais |
| Excesso (retorno diferencial) | retorno da carteira menos o da taxa livre (ou do benchmark), mês a mês |
| Taxa livre de risco | a referência de risco quase zero; para quem conta em reais, o CDI |
| Retorno ajustado ao risco | retorno medido junto com o risco corrido para obtê-lo |
| Índice de Sortino | variante do Sharpe que só conta o balanço dos meses abaixo da taxa |
| Índice de informação | excesso sobre o benchmark ÷ o balanço desse excesso |
| Perda máxima (*drawdown*) | a maior queda de um pico até o fundo seguinte |
