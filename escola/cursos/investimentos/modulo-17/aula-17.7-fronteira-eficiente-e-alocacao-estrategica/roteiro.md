# Aula 17.7 — Fronteira eficiente e alocação estratégica

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 17 · Estratégias e composição de carteiras |
| Duração-alvo | ~11,4 min de narração (≈ 1.997 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno explica a **fronteira eficiente** de Markowitz com dois e três ativos: põe cada mistura num gráfico de risco × retorno, calcula pontos da curva com a fórmula de dois ativos, reconhece uma carteira **dominada** (outra dá mais retorno com menos risco) e a **carteira de menor risco**; escolhe um ponto da fronteira pelo perfil (um teto de risco) e chama essa escolha de **alocação estratégica** (pesos-alvo de longo prazo com faixas), diferenciando-a da **alocação tática**; e diz os limites do modelo (o passado não é o esperado; pequenos erros nos dados mudam muito a "melhor" mistura). |
| Pré-requisito | Aula 17.6 (risco que fica → aula 17.6 A1); aula 17.5 (o risco de dois ativos → aula 17.5 A2); aula 17.4 (acumular e anualizar → aula 17.4 A3); aula 17.2 (o perfil limita as composições → aula 17.2 A3); aula 2.7 (desvio padrão na planilha → aula 2.7 A2); aula 3.10 (líquido com líquido → aula 3.10 A3) |
| Fontes (internas, não narradas) | GRADE, linha 17.7 ("explicar a fronteira de Markowitz com 2–3 ativos e escolher uma alocação"; C-Pro I 4; era a v0 15.3) · `08` §1 (C-Pro I: "risco e carteiras 20% (Markowitz, CAPM, alocação, rebalanceamento)") · **Markowitz, H., "Portfolio Selection", *The Journal of Finance*, v. 7, n. 1, mar/1952, p. 77–91** (referência conferida em https://www.econlib.org/library/Enc/bios/Markowitz.html, lido 2026-12-16, e no resultado de busca com a URL estável do JSTOR http://www.jstor.org/stable/2975974; o texto do artigo **não** foi aberto: [não verificado: os PDFs públicos devolveram 403]; a aula não cita frase literal do artigo) · **Econlib, "Harry Markowitz"** (mesma URL, lido 2026-12-16): a contribuição foi medir o risco dos ativos e combiná-los para ter o maior retorno para um dado risco; Nobel de 1990 com Sharpe e Miller · **CFA Institute, *Elements of an Investment Policy Statement for Individual Investors*, mai/2010**, https://rpc.cfainstitute.org/-/media/documents/article/position-paper/investment-policy-statement-individual-investors.pdf (lido 2026-12-16), seção 3b: "An asset allocation policy should designate target allocations to each asset class, with allowable ranges around the targets" · **B3, COTAHIST 2025 e 2026**, https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2025.ZIP e https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2026.ZIP (lidos 2026-12-16): XFIX11, BOVA11, IVVB11, fechamentos mensais 31/01/2025–30/11/2026 · **BCB/SGS série 4391** (CDI mensal), https://api.bcb.gov.br/dados/serie/bcdata.sgs.4391/dados?formato=json&dataInicial=01/01/2025&dataFinal=31/12/2026 (lido 2026-12-16) · contas nossas **[análise]** (`m17/f2calc.py`), com **retorno médio mensal × 12** e **desvio padrão mensal × √12**: XFIX11 10,67% e 7,12%; BOVA11 21,14% e 17,43%; correlação 0,545; misturas 100/0 a 0/100 (tabela do §3); ponto de menor risco XFIX11/BOVA11 fora da faixa (w = 1,077); IVVB11 9,47% e 13,82%, correlação com o BOVA11 −0,606, mistura de menor risco 42,8% BOVA11 + 57,2% IVVB11 → 14,47% e 6,83%; CDI 13,39% e 0,33%; grade de três ativos (CDI/XFIX11/BOVA11) de 5 em 5 pontos: todas as misturas não dominadas têm XFIX11 = 0% (de 100% CDI a 100% BOVA11); melhor dentro de 3%, 5% e 12% de risco: 85/0/15 (14,55%; 2,61%), 75/0/25 (15,32%; 4,35%), 35/0/65 (18,43%; 11,32%); metades do período (fev–dez/2025 × jan–nov/2026) · Da prática: **[análise]** |
| Caso real | A fronteira de 22 meses (fev/2025–nov/2026) com três peças que o aluno conhece: CDI, XFIX11 (ETF do IFIX) e BOVA11 (ETF do Ibovespa), casos de estudo, não recomendação. A mistura 30% CDI / 40% XFIX11 / 30% BOVA11 ficou **dominada** pela 50% / 20% / 30%: mais retorno (15,2% × 14,6%) com menos risco (6,1% × 7,2%). Com os números do passado, a fronteira inteira ficou só com CDI e BOVA11: o XFIX11 saiu de todas as misturas eficientes, e a C1 do módulo (50/30/20) ficou dominada pela 80/0/20. A aula usa isso para ensinar os limites: o FII entrou só com o preço, o CDI bruto, o período é curto (nas duas metades, o retorno das mesmas misturas foi de quase 20% para menos de 11%), e a finalidade de renda isenta não aparece no gráfico. A fronteira do passado é um retrato, não uma ordem. Com dois ativos de correlação negativa (BOVA11 × IVVB11, −0,61), a mistura de menor risco oscilou 6,8% ao ano, menos que cada um sozinho (17,4% e 13,8%). |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-16): primeira versão, escrita do zero (era a v0 15.3; GRADE: "a escrever"). O índice de Sharpe não é nomeado nem calculado (é a aula 17.11): a reta do CDI aparece só como "misturar o CDI com uma carteira de risco". **Decisões aplicadas por recomendação (dono avalia):** GRADE D6 (Com a IA), D7 (Da prática [análise]); plano do módulo (dados de 22 meses, retorno de preço, CDI bruto, como série de ensino; o teto de risco dos três investidores é [exemplo]). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um gráfico vazio, eixo X "risco (volatilidade anual)", eixo Y "retorno anual". Uma chuva de pontos cai nele, cada ponto uma mistura diferente de três investimentos. A borda de cima, à esquerda, se acende como uma curva.

**NARRAÇÃO:**
Se não dá para tirar todo o risco, a pergunta muda: para cada nível de risco que você aceita, qual mistura dá mais retorno?
Cada mistura possível é um ponto num gráfico. As boas ficam numa borda. Nesta aula, essa borda, a fronteira eficiente, e como escolher um ponto dela.

### 2. O conceito: o mapa das misturas e a borda que importa (≈ 2 min)

**TELA:** o gráfico com os pontos. Uma regra: "uma carteira é **dominada** se existe outra com **mais retorno e o mesmo ou menos risco** (ou menos risco e o mesmo ou mais retorno)". Os pontos dominados ficam cinza. Os que sobram formam a curva de cima: "**fronteira eficiente** (Markowitz, 1952)". Depois, um ponto da curva ganha uma bandeira: "**alocação estratégica** = o ponto escolhido, escrito como pesos-alvo de longo prazo por classe, com faixas". Um balão menor: "**alocação tática** = desvio temporário desses pesos, por uma visão de mercado".

**NARRAÇÃO:**
Pegue três investimentos e misture em todas as proporções possíveis. Cada mistura tem um risco, a volatilidade da aula dois sete, e um retorno. Ponha cada uma num gráfico: risco no eixo de baixo, retorno no eixo do lado.
Agora a regra que limpa o gráfico. Uma mistura é **dominada** quando existe outra com mais retorno e o mesmo risco, ou menos, ou com menos risco e o mesmo retorno, ou mais. Ninguém em juízo escolheria uma dominada: existe coisa melhor nos dois quesitos.
Tire todas as dominadas. O que sobra é uma curva, na borda de cima e à esquerda do gráfico: a **fronteira eficiente**. A ideia é de Harry Markowitz, num artigo de mil novecentos e cinquenta e dois. Em cada ponto dela, você não consegue mais retorno sem aceitar mais risco.
A fronteira não diz qual ponto é o seu. Isso depende de quanto risco você aceita, o perfil que você viu na aula dezessete dois. O ponto escolhido, escrito como pesos-alvo de longo prazo para cada classe de investimento, com uma faixa em volta, é a sua **alocação estratégica**. Desviar desses pesos por um tempo, porque você acha que uma classe vai melhor agora, é **alocação tática**: outra coisa, como você vai ver.

### 3. Exemplo real: a fronteira de 22 meses com XFIX11 e BOVA11 (≈ 2 min)

**TELA:** uma tabela "fev/2025–nov/2026, retorno médio mensal × 12 e desvio padrão × √12 [análise]": "XFIX11 100%: 10,7% · risco 7,1%" · "75/25: 13,3% · 8,5%" · "50/50: 15,9% · 11,1%" · "25/75: 18,5% · 14,1%" · "BOVA11 100%: 21,1% · 17,4%". O gráfico: uma curva que sai do XFIX11 e sobe para a direita, sem dobrar para trás. Um cartão: "correlação 0,545: nenhuma mistura teve menos risco que o XFIX11 sozinho". Depois, entra o CDI: "CDI: 13,4% · 0,3%". Dois pontos destacados: "30% CDI · 40% XFIX11 · 30% BOVA11: 14,6% · 7,2%" (cinza, "dominada") e "50% CDI · 20% XFIX11 · 30% BOVA11: 15,2% · 6,1%" (verde). Rodapé: "B3, COTAHIST; BCB, SGS 4391; contas nossas · retorno de preço; CDI bruto × FII isento: não estão na mesma conta (aula 3.10 A3) · série curta · casos de estudo, não recomendação".

**NARRAÇÃO:**
Com dados de verdade: o XFIX11, que copia o índice dos fundos imobiliários, e o BOVA11, que copia o Ibovespa, de fevereiro de dois mil e vinte e cinco a novembro de dois mil e vinte e seis.
Sozinho, o XFIX11 rendeu, em média, uns dez vírgula sete por cento ao ano, com risco de sete vírgula um. O BOVA11, vinte e um vírgula um, com risco de dezessete vírgula quatro. As misturas ficam no meio: três quartos e um quarto, treze vírgula três de retorno e oito e meio de risco; metade e metade, quinze vírgula nove e onze vírgula um.
Repare numa coisa. A correlação entre os dois foi de zero vírgula cinco quatro, alta. Por isso, nenhuma mistura teve menos risco que o XFIX11 sozinho: a curva sai dele e só sobe para a direita.
Agora ponha o CDI, que quase não oscilou: treze vírgula quatro por cento de retorno, com risco de zero vírgula três. Com três peças, aparecem misturas dominadas. Trinta por cento de CDI, quarenta de XFIX11 e trinta de BOVA11 deu catorze vírgula seis de retorno, com sete vírgula dois de risco. Já cinquenta de CDI, vinte de XFIX11 e trinta de BOVA11 deu quinze vírgula dois, com seis vírgula um. Mais retorno, menos risco: a primeira está dominada.
E um resultado que parece estranho. Com o CDI na mistura, todas as misturas eficientes deste período foram só de CDI e BOVA11. O XFIX11 sumiu da fronteira.
Calma antes de concluir qualquer coisa. Os fundos aqui estão só com o preço, e o CDI está bruto: os dois lados não estão na mesma conta, como a aula três dez ensina a cobrar. São só vinte e dois meses, e dois mil e vinte e seis foi um ano ruim para os fundos imobiliários. E o gráfico não sabe que a renda de um fundo imobiliário é mensal e isenta. A parte cinco volta a isso.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado: "seguir a fronteira: descartar misturas piores nos dois quesitos". Do outro: "mas a fronteira é feita com números estimados · mudam os números, muda a 'melhor' mistura · e ela não sabe da sua vida".

**NARRAÇÃO:**
O que você abre mão. A fronteira ajuda a descartar misturas piores nos dois quesitos. Mas ela é feita com números estimados, e números do passado. Mudou a estimativa, muda a mistura "ótima". E a fronteira não sabe do seu prazo, do seu sono nem da sua renda: isso entra pelo perfil.

### 5. Da prática (≈ 20 s)

**TELA:** um cartão "[análise]": "use a fronteira para jogar fora o que é dominado, não para achar a casa decimal mágica".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: use a fronteira para jogar fora as misturas claramente piores, não para achar a casa decimal perfeita. Trinta e dois ou trinta e cinco por cento numa classe raramente é a diferença que importa.

### 6. Aprofundando (≈ 6 min 30 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · a fronteira com dois ativos", "A2 · três ativos e a carteira de menor risco", "A3 · escolher um ponto: o perfil decide", "A4 · alocação estratégica × tática", "A5 · os limites do modelo, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: dominadas saem, a borda que sobra é a fronteira, e o seu ponto nela é a alocação estratégica. Agora, cinco partes: a conta da fronteira com dois ativos, o que muda com três, como escolher o ponto, a diferença entre estratégica e tática, e os limites do modelo.

#### A1 — A fronteira com dois ativos

**TELA:** a fórmula da aula 17.5 A2: "variância = w² × σA² + (1 − w)² × σB² + 2 × w × (1 − w) × ρ × σA × σB" e "retorno = w × rA + (1 − w) × rB". A conta de um ponto, 75% XFIX11 e 25% BOVA11: "retorno = 0,75 × 10,67 + 0,25 × 21,14 = 13,29%" · "variância = 0,5625 × 0,0712² + 0,0625 × 0,1743² + 2 × 0,75 × 0,25 × 0,545 × 0,0712 × 0,1743 = 0,00285 + 0,00190 + 0,00254 = 0,00729 → risco = √0,00729 = 8,54%". Um cartão: "por que 'média mensal × 12'? é a conta do retorno esperado que a fórmula usa; o retorno acumulado e anualizado da aula 17.4 A3 dá outro número (ex.: C1, 14,1% × 14,9%)". Depois, o contraste: "BOVA11 × IVVB11 (ETF do S&P 500, em reais), correlação −0,61: 100% BOVA11 17,4% · 100% IVVB11 13,8% · 42,8% BOVA11 + 57,2% IVVB11: 6,8%, com 14,5% de retorno". Uma curva que dobra para a esquerda, como um bico. Uma regra: "a curva só 'dobra' (há mistura com menos risco que o ativo menos arriscado) quando a correlação é menor que σ menor ÷ σ maior; XFIX11 × BOVA11: 0,545 > 7,12 ÷ 17,43 = 0,41 → não dobra".

**NARRAÇÃO:**
A conta de cada ponto da fronteira de dois ativos é a fórmula da aula dezessete cinco. O retorno é a média ponderada. O risco vem da variância, que tem os dois pesos ao quadrado e o termo da correlação.
Um ponto, passo a passo: setenta e cinco por cento de XFIX11 e vinte e cinco de BOVA11. Retorno: zero vírgula setenta e cinco vezes dez vírgula seis sete, mais zero vírgula vinte e cinco vezes vinte e um vírgula um quatro: treze vírgula dois nove por cento. Variância: as três parcelas somam zero vírgula zero zero sete dois nove. A raiz dá oito vírgula cinco quatro por cento de risco.
Um detalhe de conta: aqui o retorno é a média mensal vezes doze, porque é ela que a fórmula usa. O retorno acumulado e anualizado, da aula dezessete quatro, dá um número um pouco diferente. Não misture os dois na mesma tabela.
Agora o contraste. O BOVA11 com o IVVB11, o fundo que copia a bolsa americana em reais, tiveram correlação de menos zero vírgula seis um no período. Sozinhos, dezessete vírgula quatro e treze vírgula oito de risco. Uns quarenta e três por cento no primeiro e cinquenta e sete no segundo oscilaram só seis vírgula oito por cento: menos do que **cada um** sozinho. A curva dobra para a esquerda, como um bico.
Quando a curva dobra? Quando a correlação é menor que a volatilidade menor dividida pela maior. Com o XFIX11 e o BOVA11, zero vírgula cinco quatro é maior que zero vírgula quatro um: não dobra.

#### A2 — Três ativos e a carteira de menor risco

**TELA:** uma tabela de misturas de CDI, XFIX11 e BOVA11 [análise]: "100/0/0: 13,4% · 0,3%" · "85/0/15: 14,6% · 2,6%" · "80/0/20: 14,9% · 3,5%" · "60/40/0: 12,3% · 2,8%" · "60/20/20: 14,4% · 4,4%" · "50/30/20 (C1): 14,1% · 5,0%" · "50/20/30: 15,2% · 6,1%" · "30/40/30: 14,6% · 7,2%". No gráfico, os pontos; uma régua passa pelo CDI, quase no eixo vertical. Um cartão: "carteira de menor risco: perto de 100% CDI (0,3%)". Outro: "misturar o CDI com uma carteira de risco anda quase numa reta: metade de cada = metade do risco e o retorno no meio". Uma seta: "C1 dominada pela 80/0/20 neste período". Um cartão vermelho: "a fronteira inteira deste período: só CDI + BOVA11 (de 100/0/0 a 0/0/100); XFIX11 = 0% em todas as eficientes".

**NARRAÇÃO:**
Com três peças, o mapa vira uma nuvem, e a fronteira é a borda de cima dela.
A carteira de **menor risco** é o ponto mais à esquerda da fronteira. Com o CDI no jogo, ela fica perto de cem por cento de CDI, que quase não oscila. Isso é verdade para o risco medido pela volatilidade; o risco de o dinheiro render pouco é outra conversa.
Repare em como o CDI se comporta: misturar o CDI com uma carteira de risco anda quase numa reta. Metade de cada, metade do risco, e o retorno no meio do caminho. É a forma mais simples de regular o risco: mais ou menos CDI.
E veja a tabela. A carteira C1 do módulo, cinquenta de CDI, trinta de XFIX11 e vinte de BOVA11, deu catorze vírgula um de retorno com cinco de risco. Oitenta de CDI e vinte de BOVA11, sem fundo imobiliário nenhum, deu catorze vírgula nove com três e meio. Neste período, a C1 ficou dominada. Pior: sessenta de CDI e quarenta de XFIX11 ficou dominada pelo CDI sozinho, que rendeu mais com quase nenhuma oscilação. Por isso a fronteira inteira destes vinte e dois meses ficou só com CDI e bolsa. Guarde isso para a parte cinco.

#### A3 — Escolher um ponto: o perfil decide

**TELA:** o gráfico com três faixas verticais coloridas, cada uma um teto de risco [exemplo]: "Seu Jorge: até 3% de volatilidade" · "Bia: até 5%" · "Duda: até 12%". Em cada faixa, o ponto mais alto da fronteira dentro dela, pela tabela do A2: "Seu Jorge → 85/0/15 (14,6% · 2,6%)" · "Bia → 75/0/25 (15,3% · 4,4%)" · "Duda → 35/0/65 (18,4% · 11,3%)" (grade de 5 em 5 pontos, [análise]). Uma nota: "o teto vem do perfil (aula 17.2 A3); a fronteira só diz o melhor dentro dele". Um balão na Bia: "a finalidade dela é renda mensal com FII, e a fronteira deu 0% de FII: a finalidade não está no gráfico".

**NARRAÇÃO:**
Como escolher o seu ponto? Do jeito mais prático: com um teto de risco, que vem do perfil, como na aula dezessete dois. Dentro do teto, você pega o ponto mais alto da fronteira.
Os três investidores do módulo, com tetos inventados, e a fronteira destes vinte e dois meses. Seu Jorge aceita, no máximo, três por cento de volatilidade por ano: oitenta e cinco de CDI e quinze de BOVA11, com catorze vírgula seis de retorno e dois vírgula seis de risco. A Bia aceita até cinco: setenta e cinco e vinte e cinco, com quinze vírgula três e quatro vírgula quatro. A Duda, com trinta anos pela frente, aceita até doze: trinta e cinco e sessenta e cinco, com dezoito vírgula quatro e onze vírgula três.
Repare em duas coisas. A fronteira não escolheu nada sozinha: quem escolheu foi o teto, e o teto vem de quanto cada um aguenta perder e de quando precisa do dinheiro.
E a Bia quer renda mensal com fundos imobiliários. A fronteira deu zero de fundo imobiliário para ela. Não é que a fronteira esteja certa e a Bia errada: o gráfico de risco e retorno não enxerga a finalidade, se a renda cai na conta todo mês e se ela é isenta. A fronteira é uma checagem, não a dona da carteira. As composições por finalidade vêm no bloco seguinte do módulo.

#### A4 — Alocação estratégica × tática

**TELA:** dois cartões. "**Estratégica:** pesos-alvo de longo prazo por classe, com faixas · ex. [exemplo]: CDI 60% (55–65) · FII 20% (15–25) · ações 20% (15–25) · muda quando muda a sua vida ou a política, não o mercado". "**Tática:** desvio temporário dentro (ou fora) da faixa, por uma visão sobre o mercado · ex.: 'ações estão baratas, vou a 25%' · é uma aposta, e precisa de regra para voltar". A frase do CFA: "an asset allocation policy should designate target allocations to each asset class, with allowable ranges around the targets" (CFA Institute, 2010). Embaixo: "manter os pesos no lugar é o rebalanceamento, assunto do bloco 'manter e registrar' deste módulo".

**NARRAÇÃO:**
Escolhido o ponto, você o escreve como **alocação estratégica**: um peso-alvo para cada classe, por exemplo sessenta por cento em renda fixa pós-fixada, vinte em fundos imobiliários e vinte em ações, cada um com uma faixa em volta. O documento de política de investimento do CFA Institute descreve exatamente isso: pesos-alvo por classe, com faixas permitidas em volta. Esses pesos mudam quando muda a sua vida, o seu prazo ou a sua política. Não quando o mercado muda.
**Alocação tática** é outra coisa: desviar dos pesos por um tempo, porque você acha que uma classe vai melhor agora. "Ações estão baratas, vou a vinte e cinco por cento." Isso é uma aposta. Pode dar certo, mas precisa de uma regra escrita para voltar ao alvo, senão a tática vira a nova estratégia sem ninguém decidir.
Manter os pesos no lugar ao longo do tempo é o rebalanceamento, que este módulo ensina mais adiante.

#### A5 — Os limites do modelo, e as crenças erradas

**TELA:** a mesma mistura em duas metades do período [análise]: "fev–dez/2025: 50/30/20 → 19,6% · 3,7%; 60/20/20 → 18,6% · 3,2%" · "jan–nov/2026: 50/30/20 → 8,7% · 5,7%; 60/20/20 → 10,2% · 5,2%". Outros números que mudaram: "XFIX11: 23,8% → −2,4% ao ano · correlação BOVA11 × XFIX11: 0,46 → 0,74". Uma lupa: "Markowitz pede o retorno **esperado**; o passado é só uma estimativa". Um cartão: "a fronteira destes 22 meses zerou o XFIX11: ano ruim + só preço + CDI bruto → o otimizador abandona o que foi mal". Depois, quatro frases com ✗: "'a fronteira diz a carteira certa para mim'", "'o ponto de maior retorno é o melhor'", "'a fronteira do passado vale para o futuro'", "'alocação tática é onde se ganha dinheiro'".

**NARRAÇÃO:**
Os limites. O modelo de Markowitz pede o retorno, o risco e a correlação **esperados**. Ninguém os conhece. O que se usa é uma estimativa, quase sempre com o passado.
Veja o que acontece com o nosso passado cortado ao meio. Em dois mil e vinte e cinco, as misturas renderam perto de vinte por cento ao ano. Em dois mil e vinte e seis, de nove a dez. O XFIX11 foi de vinte e três vírgula oito positivos para menos dois vírgula quatro. A correlação entre bolsa e fundos imobiliários subiu de zero vírgula quatro seis para zero vírgula sete quatro. A fronteira de um ano não é a do outro.
E há um efeito traiçoeiro: o cálculo da "melhor" mistura adora o ativo que foi bem no passado e abandona o que foi mal. Foi o que aconteceu aqui: o fundo imobiliário, que teve um ano ruim e entrou só com o preço, sumiu da fronteira inteira. Um erro pequeno, ou um ano atípico, vira um peso zero ou um peso enorme. Por isso a fronteira serve para descartar o claramente pior, e a escolha final pede a finalidade, bom senso e faixas.
Quatro crenças erradas.
"A fronteira diz a carteira certa para mim." Ela diz as boas misturas; o ponto é o seu perfil que escolhe.
"O ponto de maior retorno é o melhor." É também o de maior risco.
"A fronteira do passado vale para o futuro." Mudou de um ano para o outro.
"Tática é onde se ganha dinheiro." Tática é aposta; sem regra para voltar, vira desvio.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, montar a tabela de misturas. Depois, testar se ela se sustenta.

#### IA1 — o básico com a IA

**TELA:** o pedido: "[anexo: retornos mensais de 3 ativos, mesmo período] Monte uma tabela de misturas de 10 em 10 pontos percentuais com retorno médio × 12 e desvio padrão × √12, marque as dominadas e diga, para um teto de risco de 5% ao ano, qual a de maior retorno. Não recomende investimento". Confira: "usou a mesma conta em todas as linhas ✓"; "somou os desvios padrão ponderados, sem a correlação ✗"; "chamou a de maior retorno de 'a melhor' sem o teto ✗".

**NARRAÇÃO:**
Dê à IA os retornos mensais e peça a tabela de misturas, com as dominadas marcadas e a melhor dentro de um teto de risco. Dois erros típicos: calcular o risco da mistura como média dos riscos, esquecendo a correlação, e chamar a de maior retorno de "a melhor", ignorando o teto.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Refaça a tabela com cada metade do período e diga quais misturas continuam não dominadas nas duas. Separe o que é dado do que é estimativa". Confira: "mostrou as duas metades e a mudança da correlação ✓"; "apresentou a mistura 'ótima' com duas casas decimais como recomendação ✗"; "misturou retorno acumulado anualizado com média × 12 ✗".

**NARRAÇÃO:**
No aprofundamento, peça a mesma tabela em cada metade do período e quais misturas aguentam as duas. Erros para pegar: apresentar a mistura "ótima" com duas casas decimais, como se fosse certeza, e misturar retorno anualizado com média vezes doze na mesma tabela.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: diversificar de verdade".

**NARRAÇÃO:**
Resumindo: a fronteira eficiente é a borda das misturas que não são dominadas; o seu perfil escolhe o ponto, e esse ponto, escrito em pesos-alvo com faixas, é a sua alocação estratégica.
Na próxima aula: diversificar de verdade, por classe, segmento, gestor, indexador e devedor.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Mistura A: 12% de retorno e 6% de risco. Mistura B: 13% e 5%. Mistura C: 15% e 9%. Alguma é dominada? *(→ §2)*
2. Dois ativos: A com retorno 9% e risco 5%; B com 16% e 20%; correlação 0,2. Calcule retorno e risco de 80% A + 20% B. *(→ A1)*
3. Seu teto de risco é 4% ao ano. Na tabela do A2, qual mistura você escolheria, e o que muda se a correlação entre as classes subir no ano seguinte? *(→ A2, A3, A5)*

<details><summary>Respostas</summary>

1. **A é dominada por B** (B tem mais retorno e menos risco). C não é dominada: tem mais retorno, com mais risco. (§2)
2. Retorno = 0,8 × 9 + 0,2 × 16 = **10,4%**. Variância = 0,64 × 0,0025 + 0,04 × 0,04 + 2 × 0,8 × 0,2 × 0,2 × 0,05 × 0,2 = 0,0016 + 0,0016 + 0,00064 = 0,00384 → risco ≈ **6,2%**. (A1)
3. Pela tabela, cabem 100/0/0 (0,3%), 85/0/15 (2,6%), 80/0/20 (3,5%) e 60/40/0 (2,8%, mas dominada pelo CDI sozinho); a de maior retorno dentro de 4% é a **80/0/20** (14,9%). Se a correlação subir, o risco das misturas sobe e a escolha pode deixar de caber: refaça a conta, e lembre que a fronteira do passado não vê a finalidade. (A2, A3, A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 50 min, fora do vídeo)

1. Escolha três peças para a sua carteira (por exemplo, o CDI, um ETF de fundos imobiliários e um ETF de ações). Baixe 12 a 24 meses de retornos mensais (SGS do Banco Central para o CDI; COTAHIST da B3 para os ETFs), como na aula 17.5.
2. Numa planilha, calcule a média × 12, o desvio padrão × √12 e as correlações (aula 2.7 A2; aula 17.5 A2).
3. Monte a tabela de misturas de 10 em 10 pontos e marque as dominadas (§2, A2).
4. Escreva o seu teto de risco [o seu número, fora do repositório] e escolha o ponto (A3). Escreva-o como alocação estratégica: peso-alvo e faixa de cada classe (A4).
5. Refaça a tabela com só a primeira metade e só a segunda metade do período. A sua escolha sobrevive (A5)?

## Frase-resumo

> **A fronteira eficiente é a borda das misturas que nenhuma outra supera em retorno e risco; o seu perfil escolhe o ponto, e esse ponto, escrito em pesos-alvo com faixas, é a sua alocação estratégica.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Carteira dominada | existe outra com mais retorno e o mesmo ou menos risco (ou menos risco e o mesmo ou mais retorno) |
| Fronteira eficiente | o conjunto das misturas não dominadas; a borda de cima do gráfico risco × retorno (Markowitz, 1952) |
| Carteira de menor risco | o ponto mais à esquerda da fronteira |
| Alocação estratégica | pesos-alvo de longo prazo por classe, com faixas; muda com a vida e a política, não com o mercado |
| Alocação tática | desvio temporário dos pesos-alvo por uma visão de mercado; uma aposta que precisa de regra para voltar |
| Erro de estimativa | a fronteira usa números estimados; pequenos erros mudam muito a mistura "ótima" |
