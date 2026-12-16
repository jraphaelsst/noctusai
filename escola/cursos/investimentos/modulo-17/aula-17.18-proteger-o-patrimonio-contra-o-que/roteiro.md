# Aula 17.18 — Proteger o patrimônio: contra o quê?

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 17 · Estratégias e composição de carteiras |
| Duração-alvo | ~10,2 min de narração (≈ 1.783 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno diz que "proteger o patrimônio" só faz sentido **contra alguma coisa** e separa os três inimigos — **inflação** (perda de poder de compra), **câmbio** (perda de poder de compra em dólar e dependência de um país só) e **queda** (perda de preço quando se precisa vender) —; diz o que protege contra cada um (títulos e ativos atrelados à inflação; uma fatia em dólar; renda fixa pós-fixada curta, diversificação por fatores e, para quedas fortes, uma opção de venda) e **o custo de cada proteção** (oscilação de preço, imposto sobre a inflação, diferença de juros, retorno esperado menor, prêmio); mede com dados reais de 2025–2026 o que cada proteção fez; e monta a tabela "inimigo × proteção × custo × quando falha" para um caso. |
| Pré-requisito | As camadas da carteira (→ aula 17.3 A1), os tipos de risco (→ aula 2.6 §2, A4), taxa real e o imposto sobre a inflação (→ aula 1.4 §2, A4), os títulos do Tesouro e para que serve cada um (→ aula 3.3 A4), a marcação a mercado (→ aula 3.6 §3, A2), o câmbio e a conta em reais (→ aula 13.1 A1, A2), o hedge com futuro (→ aula 13.3 A2), correlação (→ aula 17.5 A2, A4), risco sistemático (→ aula 17.6 A3), diversificar por fatores (→ aula 17.8 A1) |
| Fontes (internas, não narradas) | GRADE linha 17.18 ("dizer de que se protege (inflação, câmbio, queda) e o custo de cada proteção"; C-Pro I 1.9; v0 14.2; "a escrever") · `00-visao.md` ("Várias estratégias": "proteção de patrimônio (estável, talvez dolarizada)") · **carteira histórica** (`m17/dados.md`): **B3, COTAHIST 2025 e 2026**, https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2025.ZIP e https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2026.ZIP · **BCB/SGS** 4391 (CDI), 433 (IPCA), 1 (PTAX), URLs em `m17/dados.md` (lido 2026-12-16): fev/2025–nov/2026, IPCA +8,75%, CDI +27,64%, USD −4,80%, BOVA11 +43,07%, XFIX11 +20,98%; out/2026: BOVA11 −10,15%, XFIX11 −2,57%, IVVB11 +4,28%, USD +4,64%, CDI +1,07%; correlação mensal BOVA11 × USD −0,61; carteiras C1 e C2 do módulo · contas reais (deflacionadas), mês de outubro para C1 e C2, tabela de custos e a carteira do Seu Jorge: **[análise]**, conta nossa · IPCA+ 2035 a IPCA + 7,49% (aula 3.3 §3) e −9,4% de 23 a 26/10/2026 (aula 3.6 §3) · 2021: CDI −5,11% real (aula 2.6 §3) · dólar 2025 −11,4% (aula 13.1 §3) · diferença de juros e dólar futuro (aula 13.1 A2) · Da prática: **[análise]** |
| Caso real | Os 22 meses de fevereiro de 2025 a novembro de 2026, com dados do Banco Central e da B3. A inflação somou 8,75%: dinheiro parado perdeu 8% de poder de compra. O dólar caiu 4,8%: quem se protegeu do câmbio pagou por isso. E outubro de 2026, o mês da eleição: a bolsa caiu 10%, o dólar subiu 4,6%, e uma carteira com 20% em ações americanas caiu menos da metade do que a mesma carteira sem elas. Cada proteção funcionou contra o seu inimigo, e custou nos outros meses. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-16): primeira versão (era a v0 14.2; GRADE: "a escrever"). **Promessas cumpridas:** aula 13.3 ("o hedge como decisão de carteira é 17.18" → A2, A3, A4; "usar derivativos para proteger uma carteira é estratégia" → A3, A4, com a opção como item da tabela e aula própria adiante) e README do módulo 13 ("proteger o patrimônio (17.18)"); `00` ("proteção de patrimônio, talvez dolarizada" → §2, A2). **Decisões aplicadas por recomendação (dono avalia):** D6, D7, D8 (a aula mostra as proteções e os custos, não escolhe); do plano do módulo: Seu Jorge [exemplo], carteiras C1 e C2. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** o Seu Jorge [exemplo], 62 anos, aposentado, com um cofre "R$ 900.000". Ele diz: "não quero ganhar muito; quero proteger o que tenho". Três sombras se aproximam do cofre, cada uma com um nome: "inflação", "câmbio", "queda". Uma pergunta: "proteger contra qual delas?".

**NARRAÇÃO:**
O Seu Jorge, o aposentado inventado deste módulo, tem novecentos mil reais e uma frase: "não quero ganhar muito, quero proteger o que tenho".
É a segunda grande finalidade de uma carteira. Mas proteger contra o quê? Existem pelo menos três inimigos, e cada um pede uma proteção diferente. Nenhuma sai de graça.

### 2. O conceito: três inimigos, três proteções, um custo cada (≈ 2 min)

**TELA:** uma tabela de três linhas. "**Inflação** · o que perde: o poder de compra do dinheiro parado e da renda fixa em reais · protege: títulos e ativos atrelados à inflação (IPCA+, aluguéis reajustados) · custo: o preço oscila no caminho; o imposto incide também sobre a inflação". "**Câmbio** · o que perde: o poder de compra em dólar; tudo depende de um país só · protege: uma fatia em ativos em dólar · custo: abre mão dos juros daqui; o dólar também cai". "**Queda** · o que perde: o preço, quando você precisa vender · protege: renda fixa pós-fixada curta, diversificar por fatores, e, contra quedas fortes, uma opção de venda · custo: retorno esperado menor, ou um prêmio". Embaixo: "proteger = escolher o inimigo e aceitar o custo".

**NARRAÇÃO:**
Três inimigos.
A **inflação**, que você conheceu na aula dois seis: ela não aparece no extrato, mas come o poder de compra do dinheiro parado e de toda renda fixada em reais. Protege contra ela o que é atrelado à inflação: os títulos que pagam o IPCA mais uma taxa, e ativos cuja renda é reajustada pela inflação, como muitos aluguéis. O custo: o preço desses títulos oscila no caminho, e o imposto incide também sobre a parte da inflação.
O **câmbio**: se tudo o que você tem está em reais, num país só, uma desvalorização do real encarece tudo o que é importado e tudo o que custa em dólar. Protege uma fatia em ativos em dólar. O custo: você abre mão dos juros altos daqui, e o dólar também cai.
E a **queda**: o preço que despenca justo quando você precisa vender. Protege a renda fixa pós-fixada de prazo curto, que quase não oscila; a diversificação por fatores; e, contra quedas fortes, uma opção de venda, que é um seguro. O custo: um retorno esperado menor, ou um prêmio.
Proteger é isso: escolher o inimigo e aceitar o custo.

### 3. Exemplo real: 22 meses e um outubro (≈ 2 min)

**TELA:** quatro cartões com os dados de fev/2025 a nov/2026 (BCB e B3). "Inflação +8,75% → R$ 900.000 parados valem R$ 827.600 em poder de compra (−8,0%)". "CDI +27,64% → descontada a inflação: +17,4% (antes do IR)". "Dólar −4,80% → em poder de compra: −12,5%". "BOVA11 +43,07% · XFIX11 +20,98% (retorno de preço)". Depois, outubro de 2026, o mês da eleição: "BOVA11 −10,15% · XFIX11 −2,57% · dólar +4,64% · IVVB11 +4,28%". Duas carteiras do módulo: "C1 (50% CDI · 30% XFIX11 · 20% BOVA11): −2,27% no mês → em R$ 900.000: −R$ 20.400" · "C2 (40% CDI · 25% XFIX11 · 15% BOVA11 · 20% IVVB11): −0,88% → −R$ 7.900". Mas nos 22 meses: "C1 +29,1% × C2 +26,9%". Rodapé: "BCB/SGS 4391, 433, 1; B3, COTAHIST; contas [análise] · casos de estudo, não recomendação".

**NARRAÇÃO:**
Os dados reais, de fevereiro de dois mil e vinte e cinco a novembro de dois mil e vinte e seis.
A inflação somou oito vírgula sete cinco por cento. Os novecentos mil do Seu Jorge, se ficassem parados, comprariam o que oitocentos e vinte e sete mil compravam antes: oito por cento a menos, sem nenhum número negativo no extrato.
O CDI rendeu vinte e sete e meio por cento; descontada a inflação, uns dezessete, antes do imposto. Protegeu bem, nesse período.
E o dólar? Caiu quatro vírgula oito por cento. Em poder de compra aqui, menos doze e meio. Quem se protegeu do câmbio pagou por isso.
Agora olhe um mês só: outubro de dois mil e vinte e seis, o mês da eleição. A bolsa caiu dez por cento. O dólar subiu quatro e meio, e o fundo de ações americanas, em reais, subiu quatro.
Duas carteiras do módulo. A primeira, sem nada lá fora, caiu dois vírgula três por cento no mês: uns vinte mil reais sobre novecentos mil. A segunda, com vinte por cento em ações americanas, caiu menos de um por cento: uns oito mil.
Nos vinte e dois meses inteiros, porém, a segunda rendeu menos: vinte e sete contra vinte e nove por cento.
Esse é o retrato da proteção: funcionou no mês do inimigo, e custou nos outros.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. "Proteger: pagar sempre (em retorno, em prêmio, em oscilação) para sofrer menos no dia ruim" × "não proteger: ficar com tudo nos meses bons e sentir o dia ruim inteiro". Uma nota: "proteção que nunca custa nada não está protegendo nada [análise]".

**NARRAÇÃO:**
O que você abre mão. Proteger é pagar sempre, em retorno, em prêmio ou em oscilação, para sofrer menos no dia ruim. Não proteger é ficar com tudo nos meses bons, e sentir o dia ruim inteiro. Uma regra de bolso, raciocínio nosso: uma proteção que nunca custa nada provavelmente não está protegendo nada.

### 5. Da prática (≈ 20 s)

**TELA:** um cartão "[análise]": "antes de comprar qualquer proteção, escreva a frase: 'tenho medo de ___, porque, se acontecer, eu ___'. Se não conseguir completar, ainda não sabe do que se proteger".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: antes de comprar qualquer proteção, complete a frase "tenho medo de tal coisa, porque, se acontecer, eu vou ter de fazer tal coisa". Se você não consegue completar, ainda não sabe do que está se protegendo.

### 6. Aprofundando (≈ 6 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · contra a inflação", "A2 · contra o câmbio", "A3 · contra a queda", "A4 · o custo de cada proteção, na mesma tabela", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: três inimigos, três proteções, e o custo. Agora, cada inimigo com as suas contas, a tabela dos custos e as crenças erradas.

#### A1 — Contra a inflação

**TELA:** à esquerda, "o que a inflação come": "dinheiro parado · poupança e CDB quando a taxa real fica negativa (2021: CDI −5,11% real, aula 2.6 §3) · título prefixado longo, se a inflação vier acima da esperada · renda fixa em reais (aluguel sem reajuste, pensão sem correção)". À direita, "o que acompanha a inflação": "Tesouro IPCA+ (aula 3.3 A4): IPCA + 7,49% em 14/12/2026 · FII de papel IPCA+ · FII de tijolo com contratos reajustados pelo IPCA ou IGP-M · no longo prazo, empresas que repassam preço [análise]". Embaixo, duas contas. "Taxa real (aula 1.4 §2): 1,2764 ÷ 1,0875 − 1 = +17,4% (CDI em 22 meses)". "O imposto come a inflação também (aula 1.4 A4) [exemplo]: título rende 12% com inflação de 5% → IR de 15% sobre os 12% → 10,2% líquido → real 1,102 ÷ 1,05 − 1 = 4,95% (sem IR, seria 1,12 ÷ 1,05 − 1 = 6,67%; o IR levou 1,7 ponto, uns 26% do ganho real, e não 15%)". E o custo do IPCA+: "23 → 26/10/2026: IPCA+ 2035 −9,4% em um dia (aula 3.6 §3) · só se cumpre a taxa levando até o vencimento (aula 3.6 A2)".

**NARRAÇÃO:**
Contra a inflação, primeiro o que ela come: o dinheiro parado; a poupança e até o CDI nos anos em que a taxa real fica negativa, como dois mil e vinte e um; o prefixado longo, se a inflação vier acima do esperado; e qualquer renda fixa em reais, sem reajuste.
E o que acompanha a inflação: o Tesouro IPCA mais, que em dezembro de dois mil e vinte e seis pagava a inflação mais sete e meio por cento ao ano; os fundos imobiliários de crédito atrelado ao IPCA; os de tijolo com contratos reajustados pela inflação; e, no longo prazo, empresas capazes de repassar preço, uma leitura nossa.
Duas contas. A primeira é a taxa real da aula um quatro: o CDI rendeu vinte e sete e meio por cento em vinte e dois meses, com inflação de oito e três quartos; real, dezessete.
A segunda é o detalhe que pouca gente vê: o imposto incide sobre o rendimento inteiro, inclusive a parte que só repôs a inflação. Um título que rende doze, com inflação de cinco, fica com dez vírgula dois depois do imposto; real, menos de cinco.
E o custo do IPCA mais: o preço oscila. Na eleição de dois mil e vinte e seis, o de dois mil e trinta e cinco caiu nove por cento em um dia. A proteção contra a inflação só se cumpre por inteiro levando até o vencimento. É por isso que ela combina com a camada do meio da aula dezessete três: dinheiro com data.

#### A2 — Contra o câmbio

**TELA:** três perguntas que definem o risco de câmbio de alguém, "[análise]": "1 · você vai gastar em dólar (viagem, estudo fora, produtos importados)? · 2 · todo o seu patrimônio depende de um país só? · 3 · uma crise no Brasil derrubaria ao mesmo tempo o seu emprego, a sua casa e os seus investimentos?". Depois, a conta da aula 13.1 A1, aplicada: "real perde 20% → dólar +25% · uma fatia de 20% em dólar → +5% na carteira em reais". O que protege: "ativos em dólar (BDR, ETF internacional, conta lá fora, aula 13.2) · ou um contrato futuro de dólar, o hedge do importador (aula 13.3 A2)". Os dados: "correlação mensal BOVA11 × dólar: −0,61 (2025–2026) → o dólar costuma subir quando a bolsa daqui cai". E o custo: "juros aqui 13,75% × lá 4% [exemplo] → o dólar futuro já embute a diferença (aula 13.1 A2): quem fica em dólar abre mão de ~9 pontos ao ano de juros certos: o dólar precisa subir ~9% ao ano só para empatar com o CDI [análise]" · "2025: dólar −11,4% · fev/25–nov/26: −4,8%". Uma nota: "quanto dolarizar e por qual caminho: a próxima aula".

**NARRAÇÃO:**
Contra o câmbio, três perguntas definem se o risco é seu. Você vai gastar em dólar, numa viagem, num estudo fora, em produtos importados? Todo o seu patrimônio depende de um país só? Uma crise aqui derrubaria ao mesmo tempo o seu emprego, a sua casa e os seus investimentos?
Se alguma resposta é sim, uma fatia em dólar protege. A conta é a da aula treze um: se o real perde vinte por cento, o dólar sobe vinte e cinco; uma fatia de vinte por cento em dólar põe cinco por cento a mais na carteira, em reais. Os caminhos são os da aula treze dois, ou o contrato futuro de dólar da aula treze três, o hedge do importador.
E os dados mostram por que isso protege: nos vinte e dois meses, a bolsa daqui e o dólar andaram em sentidos opostos com frequência, com correlação de menos zero vírgula seis.
O custo? Juros. Com a Selic a treze e três quartos e um juro de exemplo de quatro por cento lá fora, quem fica em dólar abre mão de uns nove pontos por ano de juros certos. O dólar precisa subir uns nove por cento ao ano só para empatar com o CDI. E o dólar cai: onze por cento em dois mil e vinte e cinco.
Quanto dolarizar, e por qual caminho, é a próxima aula.

#### A3 — Contra a queda

**TELA:** três ferramentas, em ordem de custo. "1 · **Renda fixa pós-fixada curta** (Tesouro Selic, CDB com liquidez): quase não oscila (CDI: desvio de 0,33% ao ano em 2025–2026) · é a camada da reserva e do dinheiro com data (aula 17.3 A1) · custo: retorno esperado menor que o da renda variável no longo prazo". "2 · **Diversificar por fatores** (aula 17.8 A1): tira o risco específico (aula 17.6 A3) e, com ativos de correlação baixa ou negativa (aula 17.5 A2), amortece a queda · custo: abre mão de ter tudo no ativo que mais sobe · limite: numa crise sistêmica, as correlações sobem e muita coisa cai junto (aula 17.5 A4)". "3 · **Opção de venda** (aula 13.3 A3): garante um preço mínimo por um prazo · custo: um prêmio, que se paga de novo a cada vencimento · aula própria adiante". Embaixo, o outubro de 2026: "C1 −2,27% × C2 −0,88%: a fatia de correlação negativa amorteceu" · "o que NÃO protege da queda: vender depois que caiu".

**NARRAÇÃO:**
Contra a queda, três ferramentas, da mais barata à mais cara.
A primeira é a renda fixa pós-fixada de prazo curto, como o Tesouro Selic: quase não oscila. É a camada da reserva e do dinheiro com data, da aula dezessete três. O custo é o retorno esperado menor, no longo prazo, do que o da renda variável.
A segunda é diversificar por fatores, como na aula dezessete oito. Ela tira o risco de cada ativo, e, se você juntar ativos que andam em sentidos diferentes, amortece a queda. Foi o que aconteceu em outubro de dois mil e vinte e seis: a carteira com ações americanas caiu menos da metade. O custo é nunca ter tudo no ativo que mais sobe. E o limite: numa crise que pega o sistema inteiro, muita coisa cai junto.
A terceira é a opção de venda, que você conheceu na aula treze três: ela garante um preço mínimo por um prazo, como um seguro. O custo é o prêmio, pago de novo a cada vencimento. Ela tem aula própria, logo adiante.
E uma coisa que não protege da queda: vender depois que caiu.

#### A4 — O custo de cada proteção, na mesma tabela

**TELA:** uma tabela com quatro colunas, "[análise]". "Proteção · contra · custo · quando falha". "Tesouro IPCA+ longo · inflação · preço oscila (−9,4% num dia); IR sobre a inflação · se precisar vender quando o juro real subiu". "Renda fixa pós curta (CDI) · queda · retorno esperado menor; pode perder da inflação (2021) · inflação alta com juro real negativo". "Fatia em dólar · câmbio, crise no Brasil · juros certos que se deixam (~9 pontos ao ano no exemplo: o dólar precisa subir isso para empatar); oscilação de 9,2% ao ano; custos e imposto de lá (aula 13.2) · quando o real se valoriza (2025: −11,4%)". "Diversificar por fatores · risco de um ativo só · abrir mão do 'campeão' · crise sistêmica". "Opção de venda · queda forte, num prazo · prêmio a cada vencimento · queda pequena (abaixo da franquia), ou depois do vencimento". "Reserva de emergência · ter de vender na hora errada · rende só a taxa pós · nunca, se o tamanho estiver certo". Ao lado, a carteira do Seu Jorge, "[exemplo], não recomendação": "camada de reserva e dinheiro com data (CDI) · títulos IPCA+ em escada de vencimentos · uma fatia de renda com FII · uma fatia em dólar" com setas para os inimigos que cada uma cobre, e uma lacuna escrita: "queda forte da bolsa: coberta só pela diversificação (escolha consciente)".

**NARRAÇÃO:**
Agora, tudo na mesma tabela: a proteção, o inimigo, o custo e quando ela falha.
O IPCA mais longo protege da inflação, custa oscilação e imposto sobre a inflação, e falha se você precisar vender depois de uma alta do juro real.
O CDI protege da queda, custa retorno esperado, e falha em anos de inflação alta com juro real negativo.
A fatia em dólar protege do câmbio e de crises no Brasil, custa a diferença de juros e a oscilação, e falha, ou melhor, custa, quando o real se valoriza.
Diversificar protege do risco de um ativo só, custa o campeão que você não teve inteiro, e falha na crise sistêmica.
A opção de venda protege de quedas fortes num prazo, custa o prêmio, e não ajuda nas quedas pequenas nem depois do vencimento.
E a reserva de emergência protege da pior das perdas: ter de vender na hora errada.
Com essa tabela, a carteira do Seu Jorge ganha forma, como exemplo: uma camada de reserva e de dinheiro com data no pós-fixado, títulos atrelados à inflação em escada de vencimentos, uma fatia de renda com fundos, e uma fatia em dólar. E uma lacuna escrita: queda forte da bolsa, coberta só pela diversificação. Escrever a lacuna é parte da proteção.

#### A5 — As crenças erradas

**TELA:** cinco frases que ganham ✗. "'O dólar sempre protege'" → "2025: −11,4%; 22 meses: −4,8% (§3)". "'Tesouro IPCA+ protege sem oscilar'" → "−9,4% num dia (A1)". "'Imóvel protege contra tudo'" → "o preço do tijolo cai quando o juro real sobe (aula 7.13 A4)". "'Proteção boa é a que não custa nada'" → "A4". "'Proteger é não perder nada'" → "é perder menos contra um inimigo escolhido". Embaixo: "e uma confusão: proteger ≠ ganhar com a crise; a proteção pode dar prejuízo nos anos bons, e isso é o preço, não o erro".

**NARRAÇÃO:**
Cinco crenças erradas.
"O dólar sempre protege." Em dois mil e vinte e cinco, caiu onze por cento.
"O Tesouro atrelado à inflação protege sem oscilar." Caiu nove por cento num dia.
"Imóvel protege contra tudo." O preço do tijolo cai quando o juro real sobe, como na aula sete treze.
"Proteção boa é a que não custa nada." Toda proteção da tabela tem um custo.
"Proteger é não perder nada." Proteger é perder menos, contra um inimigo que você escolheu.
E uma confusão comum: a proteção não serve para ganhar com a crise. Ela pode dar prejuízo nos anos bons. Isso é o preço do seguro, não um erro.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, o mapa dos inimigos. Depois, as contas e a tabela de custos.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Tenho um patrimônio de exemplo de R$ 500.000, 60 anos, vou viajar para fora duas vezes por ano. Contra o que preciso proteger o patrimônio? Para cada inimigo, diga o que protege e quanto custa. Não recomende produtos nem nomes". Confira: "separou inflação, câmbio e queda ✓"; "deu custo para cada proteção ✓"; "'compre ouro e dólar' ✗ (recomendação e sem custo)"; "esqueceu a reserva de emergência ✗".

**NARRAÇÃO:**
Dê um caso de exemplo e peça o mapa: contra o que proteger, o que protege e quanto custa, sem nomes de produtos. Confira se ela separou os três inimigos e deu um custo para cada proteção. Os erros típicos: sair recomendando "ouro e dólar", como se fossem de graça, e esquecer a reserva de emergência.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos. "1 · Com estes dados mensais [IPCA, CDI, dólar, 22 meses], calcule o retorno real do CDI e do dólar no período." Confira: "real = (1 + nominal) ÷ (1 + inflação) − 1 ✓"; "subtraiu a inflação do nominal (27,64 − 8,75 = 18,9%) ✗ (aproximação; o certo é 17,4%)". "2 · Monte a tabela proteção × inimigo × custo × quando falha para esta carteira" Confira: "'quando falha' preenchido em todas as linhas ✓"; "disse que o IPCA+ 'não tem risco' ✗ (marcação, aula 3.6)"; "esqueceu o imposto sobre a inflação ✗ (aula 1.4 A4)".

**NARRAÇÃO:**
No aprofundamento, dois pedidos. O retorno real: a IA às vezes subtrai a inflação do rendimento, e dá dezoito vírgula nove em vez de dezessete vírgula quatro. A conta certa divide. E a tabela de custos: confira se a coluna "quando falha" está preenchida em todas as linhas, se ela não disse que o título atrelado à inflação "não tem risco", e se lembrou do imposto sobre a inflação.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: dolarização — quanto e por quê".

**NARRAÇÃO:**
Resumindo: proteger o patrimônio é escolher o inimigo, inflação, câmbio ou queda, e aceitar o custo da proteção. Toda proteção custa nos meses bons, e é por isso que ela funciona nos ruins.
Na próxima aula, a proteção contra o câmbio por inteiro: quanto dolarizar, por quê, e por qual caminho.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Num período, um investimento rendeu 18% e a inflação foi de 6%. Qual o retorno real? E se o IR de 15% incidir sobre o rendimento? *(→ A1; aula 1.4 A4)*
2. Uma pessoa vai pagar a faculdade do filho no exterior em 4 anos. Contra qual inimigo ela precisa se proteger primeiro, e qual o custo dessa proteção? *(→ A2, A4)*
3. Um colega diz: "não preciso de proteção, meu dinheiro está todo em Tesouro IPCA+ 2045 e eu posso precisar dele a qualquer momento". O que está errado? *(→ A1, A4; aula 3.6 §3)*

<details><summary>Respostas</summary>

1. Real: 1,18 ÷ 1,06 − 1 = **11,3%**. Com IR: 18% × 0,85 = 15,3% líquido → 1,153 ÷ 1,06 − 1 = **8,8%** (o imposto incidiu também sobre a parte que só repôs a inflação). (A1; aula 1.4 A4)
2. Câmbio: a despesa é em dólar. Protege uma fatia em dólar casada com o valor e a data; o custo é a diferença de juros (abrir mão do juro daqui) e a oscilação, e se o real se valorizar a fatia perde. (A2, A4)
3. O IPCA+ longo protege da inflação, mas oscila: num dia de 2026 o de 2035 caiu 9,4%. Quem pode precisar do dinheiro a qualquer momento está desprotegido contra a queda; falta a camada pós-fixada curta (reserva). (A1, A4; aula 3.6 §3)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 40 min, fora do vídeo)

1. Para um caso **de exemplo** (o Seu Jorge, ou um inventado por você), complete a frase da §5 para cada inimigo: "tenho medo de ___, porque, se acontecer, eu ___".
2. No SGS do Banco Central (séries 433 e 4391; aula 0.1 A2), pegue a inflação e o CDI dos últimos 12 meses e calcule o retorno real do CDI, antes e depois de um IR de 15% (A1).
3. Na série 1 (dólar), calcule a variação do dólar no mesmo período e o retorno real de quem ficou em dólar (A2).
4. Monte a tabela "proteção × inimigo × custo × quando falha" para o caso, e escreva a lacuna que você aceita (A4).

## Frase-resumo

> **Proteger o patrimônio é escolher o inimigo — inflação, câmbio ou queda — e aceitar o custo. Toda proteção custa nos meses bons; é por isso que funciona nos ruins.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Proteção de patrimônio | finalidade de carteira que busca perder menos contra um risco escolhido, aceitando um custo |
| Inimigo (da carteira) | o risco do qual se quer proteger: inflação, câmbio ou queda |
| Imposto sobre a inflação | o IR incide sobre o rendimento nominal, inclusive a parte que só repôs a inflação |
| Fatia dolarizada | parte da carteira em ativos em dólar, para proteger do câmbio e de crises no país |
| Custo de carregamento do dólar | os juros que se deixam de ganhar aqui ao manter dinheiro em dólar |
| Lacuna declarada | o risco que a carteira escolhe não cobrir, escrito como decisão |
| Tabela de proteções | proteção × inimigo × custo × quando falha |
