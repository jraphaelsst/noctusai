# Aula 17.23 — Comparar composições num caso novo

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 17 · Estratégias e composição de carteiras |
| Duração-alvo | ~9,8 min de narração (≈ 1.709 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno compara composições de carteira num **caso que nunca viu** (finalidade, prazo, perfil, restrições) e defende uma escolha pelos **trade-offs**: monta o **quadro de trade-offs** (renda gastável sem perder poder de compra, proteção contra inflação e câmbio, pior queda, liquidez, imposto, trabalho); descarta as composições que não passam no **filtro** (perfil, prazo, perguntas de entrada); **pontua** as que sobram por uma rubrica com pesos tirados da finalidade, e testa a **sensibilidade** dos pesos; **testa** cada composição em cinco cenários (Selic cai, inflação sobe, crise de crédito, real cai, bolsa cai); e **escreve** a escolha com o que ela abre mão e o que faria mudar de ideia. |
| Pré-requisito | Aulas 17.17 (renda com ações → aula 17.17 A5), 17.19 (dolarização → aula 17.19 A1, A2), 17.20 (proteção com opção → aula 17.20 A2), 17.21 (previdência → aula 17.21 A1), 17.22 (rebalanceamento → aula 17.22 A1); usa as finalidades (→ aula 17.1 A1, A4), o perfil (→ aula 17.2 A3), as camadas (→ aula 17.3 A1), a carteira-modelo de renda e a sua rubrica (→ aula 17.16 A1, A3), a liquidez no dia ruim (→ aula 8.8 A5), o ETF internacional (→ aula 13.2 A3), a renda real (→ aula 17.12 A4), a proteção e o seu custo (→ aula 17.18 A4), o teto e a perda máxima (→ aula 17.9 A3), contar fatores (→ aula 17.8 A2), o papel no ciclo de juros (→ aula 7.13 A1), a marcação a mercado (→ aula 3.6 §3), a armadilha da conta em reais (→ aula 13.1 A1) e o prêmio sobre a régua (→ aula 7.7 A1) |
| Fontes (internas, não narradas) | GRADE v1, linha 17.23 ("comparar as composições num caso (finalidade, prazo, perfil) e defender uma escolha pelos trade-offs"; C-Pro I 1.9; a escrever (v0 14.7)) · `08` §2 (linha M14 antiga: checagem "trade-offs num caso novo") · `07` §7 (cobertura de cenários: "Selic cai · inflação cai/sobe · recessão · mudança tributária"; cenário sem ganhador = lacuna declarada) · `10` §2–§3 (CDI líquido 11,60%; Tesouro IPCA+ 2035 a 7,49% real ≈ IPCA + 5,7% líquido [análise do `10`]; "a cada 1 pp de queda do CDI, o DY isento cai ~1 pp"; calote de 29/03/2023: DEVA11 −18,0% no dia, TGAR11 −66,7% em 12 meses, via InfoMoney citado em `10`) · IPCA 12m 4,82% (15/12/2026, macro de referência do curso) · carteira-modelo didática de renda com FII da aula 17.16 (yield médio suposto 11,48% ao ano, [análise] daquela aula) · casos de queda das aulas anteriores: IPCA+ 2035 −9,4% de 23 a 26/10/2026 (aula 3.6 §3); BOVA11 −10,15% e XFIX11 −2,57% em out/2026 (dados compartilhados do M17: B3, COTAHIST 2026, https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2026.ZIP, lido 2026-12-16) · **o caso de Marta, as três composições, a renda gastável (yield líquido − inflação), o patrimônio necessário, a rubrica, os pesos e as notas: [exemplo] e [análise]**, conta nossa, didática, não recomendação · Da prática: **[análise]** |
| Caso real | O caso é inventado de propósito (Marta, 50 anos [exemplo]): numa aula de escolha, um caso real viraria recomendação. Os números de mercado que entram são públicos e datados: a régua de 15/12/2026 (CDI líquido 11,60%; IPCA+ ≈ IPCA + 5,7% líquido; IPCA 4,82%), o yield suposto da carteira-modelo da aula 17.16, o calote de março de 2023, a eleição de outubro de 2026 no Tesouro IPCA+ e o mês de outubro de 2026 na bolsa. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-16): primeira versão (era a v0 14.7; GRADE: "a escrever"). Junta as composições do bloco C (17.12–17.21) e a manutenção (17.22) num caso novo. **Decisões aplicadas por recomendação (dono avalia):** GRADE D6 (Com a IA), D7 (Da prática [análise]), D8 (a rubrica e os pesos são do aluno; a aula ensina o método e mostra que outra escolha de pesos pode mudar o resultado). Nenhuma composição é "a certa": a aula defende uma escolha para um caso inventado. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma ficha nova, ainda sem rosto: "Marta · 50 anos". Em volta, as composições do módulo como cartas viradas para baixo: "renda com FII", "renda com ações", "proteção", "dolarização", "opção", "previdência". Uma pergunta: "qual serve?".

**NARRAÇÃO:**
Até aqui, cada aula do módulo mostrou uma composição: renda com fundos imobiliários, renda com ações, proteção, dólar, opção, previdência. Na vida, ninguém chega com o nome da composição escrito na testa. Chega uma pessoa, com uma finalidade, um prazo e um perfil.
Nesta aula, um caso novo, e o método para comparar composições e defender uma escolha.

### 2. O conceito: filtrar, pontuar, testar, escrever (≈ 1 min 45 s)

**TELA:** quatro passos numa linha. "1 · **Filtrar**: o que o perfil, o prazo e as perguntas de entrada já excluem". "2 · **Pontuar**: o quadro de trade-offs e uma rubrica com pesos tirados da finalidade". "3 · **Testar**: cinco cenários (Selic cai · inflação sobe · crise de crédito · real cai · bolsa cai)". "4 · **Escrever**: a escolha, do que ela abre mão e o que faria mudar de ideia". Embaixo: "não existe composição sem custo: escolher é escolher o custo".

**NARRAÇÃO:**
O método tem quatro passos.
Primeiro, **filtrar**. O perfil, o prazo e as perguntas de entrada de cada composição já eliminam algumas. Não adianta pontuar o que não pode entrar.
Segundo, **pontuar**. Para as que sobram, você monta um quadro de trade-offs: quanto cada uma rende para gastar, contra o que protege, quanto pode cair, quão rápido vira dinheiro, quanto imposto e quanto trabalho dá. E pontua com uma rubrica, cujos pesos saem da finalidade da pessoa, não do seu gosto.
Terceiro, **testar**. Cada composição passa por cinco cenários: os juros caem, a inflação sobe, uma crise de crédito, o real cai, a bolsa cai. Quem sofre em cada um?
Quarto, **escrever**. A escolha, do que ela abre mão, e o que faria você mudar de ideia.
A frase que resume a aula: não existe composição sem custo. Escolher uma composição é escolher qual custo você aceita pagar.

### 3. O caso: Marta, 50 anos (≈ 1 min 45 s)

**TELA:** a ficha, marcada "[exemplo]": "Marta · 50 anos · R$ 400.000 investíveis (reserva de emergência já separada, à parte) · perfil moderado (aula 17.2) · finalidade dupla: **renda de R$ 2.000 por mês, em reais de hoje, a partir dos 55** + **não perder poder de compra** · gastos só em reais · declaração simplificada · não quer acompanhar o mercado toda semana". Depois, o filtro, com ✗: "renda só com ações: regularidade trimestral e mais oscilação que o perfil aceita (aula 17.17 A5) ✗" · "previdência: declaração simplificada (sem dedução), prazo de 5 anos, sem motivo de sucessão → as quatro perguntas dão 'não' (aula 17.21 A1) ✗" · "proteção com opção: custo anual alto para quem não tem posição grande em bolsa (aula 17.20 A2) ✗". Sobram três: "**R** renda com FII · **P** proteção · **H** híbrida".

**NARRAÇÃO:**
Marta tem cinquenta anos e quatrocentos mil reais para investir, com a reserva de emergência já separada. O perfil é moderado. A finalidade é dupla: a partir dos cinquenta e cinco, uma renda de dois mil reais por mês, em dinheiro de hoje; e, até lá e depois, não perder poder de compra. Ela gasta só em reais, faz a declaração simplificada e não quer olhar o mercado toda semana.
Primeiro passo: o filtro. Renda só com ações: os pagamentos são trimestrais e a oscilação passa do perfil dela. Fora. Previdência: na simplificada não há dedução, o prazo é de cinco anos e não há motivo de sucessão; as quatro perguntas de entrada da aula dezessete vinte e um dão "não". Fora. Proteção com opção: o seguro custa caro todo ano para quem quase não tem bolsa. Fora.
Sobram três composições. **R**, de renda: a carteira-modelo de fundos imobiliários da aula dezessete dezesseis, com um pouco de renda fixa. **P**, de proteção: títulos atrelados à inflação, dólar e renda fixa pós-fixada. E **H**, uma híbrida das duas.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. "Decidir com método: horas de conta, e às vezes descobrir que a composição favorita perde" × "decidir pela composição da moda: minutos, e um custo que você só conhece na crise".

**NARRAÇÃO:**
O que você abre mão. O método custa horas de conta e às vezes mostra que a composição de que você mais gostava perde. Escolher pela composição da moda custa minutos. Mas o custo dela você só vai conhecer na primeira crise.

### 5. Da prática (≈ 20 s)

**TELA:** um cartão "[análise]": "escreva os pesos da rubrica ANTES de calcular as notas. Pesos escritos depois sempre dão a vitória à composição favorita".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: escreva os pesos da rubrica antes de calcular qualquer nota. Pesos escolhidos depois sempre dão um jeito de a sua composição favorita ganhar.

### 6. Aprofundando (≈ 5 min 40 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · o quadro de trade-offs", "A2 · pontuar as composições contra a finalidade", "A3 · testar nos cenários", "A4 · escolher e escrever do que se abre mão", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: filtrar, pontuar, testar e escrever, e o caso de Marta com três composições na mesa. Agora, cada passo com as contas.

#### A1 — O quadro de trade-offs

**TELA:** as três composições, "[exemplo]": "**R** · 80% FII (carteira-modelo da aula 17.16, yield suposto 11,48%) · 20% pós-fixado (CDI)". "**P** · 60% Tesouro IPCA+ em escada de vencimentos · 20% dolarizado (ETF internacional, aula 13.2) · 20% pós-fixado". "**H** · 45% IPCA+ em escada · 40% FII · 15% dolarizado". A conta da **renda gastável sem perder poder de compra** [análise]: "taxa gastável real ≈ yield líquido − inflação (aula 17.12 A4) · FII 11,48 − 4,82 = 6,66% · pós-fixado 11,60 − 4,82 = 6,78% · IPCA+ ≈ 5,7% · dólar e ETF ≈ 0 de renda". "R: 320.000 × 6,66% + 80.000 × 6,78% = 21.312 + 5.424 = **R$ 26.736/ano ≈ R$ 2.228/mês**". "P: 240.000 × 5,7% + 80.000 × 6,78% = 13.680 + 5.424 = **R$ 19.104 ≈ R$ 1.592/mês**". "H: 180.000 × 5,7% + 160.000 × 6,66% = 10.260 + 10.656 = **R$ 20.916 ≈ R$ 1.743/mês**". "Patrimônio para R$ 24.000/ano: R ≈ R$ 359 mil (já tem) · P ≈ R$ 502 mil (precisa crescer ~4,7% real ao ano por 5 anos) · H ≈ R$ 459 mil (~2,8% real ao ano)". Abaixo, o resto do quadro: "pior queda vista no curso: FII de papel −22,4% (MXRF11) e −27,2% (KNIP11) num mês, maiores quedas mensais desde 2021 (aula 8.8 A5) e calote de 2023 (TGAR11 −66,7% em 12 meses) · IPCA+ 2035 −9,4% em três dias (aula 3.6 §3) · dólar (PTAX) −4,95% num mês (dez/2025, dados do M17)" · "liquidez: tudo em D+1/D+2; IPCA+ antes do vencimento a preço de mercado" · "imposto: FII isento na PF; IPCA+ e pós pela regressiva; ETF internacional 15% no ganho" · "trabalho: R 10–13 fundos; P 3–4 títulos + 1 ETF; H os dois". Nota: "taxas de 15/12/2026 · num caso novo, atualize a régua do dia (aula 3.8 A4, A5)".

**NARRAÇÃO:**
Primeiro, o quadro. As três composições: R, oitenta por cento em fundos imobiliários, na carteira-modelo da aula dezessete dezesseis, e vinte em renda fixa pós-fixada. P, sessenta por cento em títulos atrelados à inflação, com vencimentos em escada, vinte em dólar por um fundo de índice internacional, e vinte em pós-fixado. H, quarenta e cinco em títulos atrelados à inflação, quarenta em fundos imobiliários e quinze em dólar.
A linha mais importante para Marta é a renda que ela pode gastar sem perder poder de compra. A conta simplificada, raciocínio nosso, é o rendimento líquido menos a inflação, como na aula dezessete doze. Fundos: onze e meio menos quatro e oito, uns seis vírgula sessenta e seis. Pós-fixado: uns seis vírgula setenta e oito. Título atrelado à inflação: uns cinco vírgula sete, já líquido. O dólar não paga renda.
Com isso, R dá uns dois mil duzentos e vinte e oito por mês. P, mil quinhentos e noventa e dois. H, mil setecentos e quarenta e três. Só R chega aos dois mil hoje. Mas Marta tem cinco anos: P precisaria crescer uns quatro vírgula sete por cento acima da inflação por ano até lá, e H, uns dois vírgula oito.
E as outras linhas: o pior que cada peça já fez no curso, a liquidez, o imposto e o trabalho de acompanhar. Repare: R é a que mais rende e a que tem as piores quedas, e a que dá mais trabalho.
Uma nota de método: essas taxas são as de dezembro de 2026. Num caso novo, a primeira coisa é atualizar a régua do dia: a taxa real do título atrelado à inflação, no site do Tesouro, e a inflação e o CDI no Banco Central, como na aula três oito. Uma comparação feita com a régua velha compara composições que não existem mais.
E repare que a conta da renda gastável não é a renda que cai na conta. R deposita uns três mil e oitocentos por mês, somando os fundos e o pós-fixado. Mas, se Marta gastar tudo, daqui a dez anos esse dinheiro compra muito menos. A renda gastável já separa a parte que precisa ser reinvestida para a renda acompanhar a inflação.

#### A2 — Pontuar as composições contra a finalidade

**TELA:** a rubrica, com os pesos escritos antes, "[análise]": "renda gastável (peso 3) · proteção contra inflação (3) · proteção contra câmbio (1) · queda que o perfil moderado tolera (2) · liquidez (1) · simplicidade (1)". Notas de 1 a 3. "R: renda 3 · inflação 2 · câmbio 1 · queda 1 · liquidez 2 · simplicidade 2 → 9 + 6 + 1 + 2 + 2 + 2 = **22**". "P: 1 · 3 · 3 · 2 · 2 · 3 → 3 + 9 + 3 + 4 + 2 + 3 = **24**". "H: 2 · 3 · 2 · 2 · 2 · 2 → 6 + 9 + 2 + 4 + 2 + 2 = **25**". Ao lado, a sensibilidade: "renda com peso 5 (precisa de renda já): R 28 · P 26 · H 29" · "câmbio com peso 3: R 24 · P 30 · H 29". Rodapé: "a rubrica organiza o julgamento; não o substitui".

**NARRAÇÃO:**
Segundo passo: a rubrica. Os pesos saem da finalidade de Marta e são escritos antes: renda gastável vale três, proteção contra a inflação vale três, a queda que o perfil moderado tolera vale dois, e câmbio, liquidez e simplicidade valem um cada. Ela não gasta em dólar, por isso o câmbio pesa pouco.
Cada composição recebe uma nota de um a três em cada critério. Multiplicando e somando: R faz vinte e dois, P faz vinte e quatro, H faz vinte e cinco.
Agora, a pergunta honesta: e se os pesos fossem outros? Se Marta precisasse da renda já, com peso cinco, H ainda ganha, mas por um ponto. Se ela gastasse em dólar, com o câmbio pesando três, P passa à frente.
A rubrica não decide por você. Ela mostra onde a escolha é robusta e onde depende de um peso que você precisa defender.
Repare também nas notas: cada uma precisa de um motivo de uma frase, tirado do quadro. R recebe nota um na queda porque tem as piores quedas do quadro; P recebe três no câmbio porque é a única com vinte por cento em dólar. Uma nota sem motivo é só a sua preferência com cara de número.

#### A3 — Testar nos cenários

**TELA:** uma matriz "cenário × composição", com setas verdes (ganha), vermelhas (sofre) e cinzas (neutro), "[análise]". "**Selic cai 3 pontos**: R ↓ renda do papel CDI+ (≈ −1 ponto de DY por ponto de CDI, aula 7.13 A1), ↑ cota · P ↑ preço do IPCA+, ↓ renda do pós · H misto". "**Inflação sobe 3 pontos**: R ~ papel IPCA+ e aluguéis acompanham com atraso · P ↑ protegido · H ↑". "**Crise de crédito** (como 2023): R ↓↓ 55% em papel (aula 17.8 A2) · P ~ título público · H ↓". "**Real cai 20%** (dólar sobe 25%, aula 13.1 A1): R ~ sem proteção · P ↑ 20% × 25% = +5 pontos · H ↑ +3,75 pontos". "**Bolsa cai 30%**: R ↓ FII cai junto (out/2026: BOVA11 −10,15%, XFIX11 −2,57%; correlação +0,54) · P ~ · H ↓ menor". Uma linha vermelha: "cenário em que nenhuma composição ganha? → lacuna declarada (`07` §7)".

**NARRAÇÃO:**
Terceiro passo: os cenários.
Se a Selic cair três pontos, a renda dos fundos de papel atrelados ao CDI cai quase na mesma medida, como na aula sete treze, embora as cotas possam subir. Em P, os títulos atrelados à inflação se valorizam, e só a parte pós-fixada rende menos.
Se a inflação subir, P está protegida de saída; em R, os títulos de papel atrelados à inflação e os aluguéis acompanham, com atraso.
Numa crise de crédito como a de 2023, R é a que mais sofre: mais da metade dela está em fundos de papel, e, como você viu na aula dezessete oito, vários fundos podem ser um risco só. P, com título público, quase não sente.
Se o real cair vinte por cento, o dólar sobe vinte e cinco: os vinte por cento dolarizados de P somam uns cinco pontos à carteira; H, uns três e três quartos; R, nada.
E se a bolsa cair trinta por cento? Os fundos imobiliários tendem a cair junto, como em outubro de 2026.
Uma regra da tese da carteira: se houver um cenário em que nenhuma composição ganha, ele não é esquecido. Vira uma lacuna declarada, por escrito.

#### A4 — Escolher e escrever do que se abre mão

**TELA:** a escolha escrita, em quatro linhas, "[exemplo]": "1 · **Escolha:** H (45% IPCA+ em escada · 40% FII · 15% dolarizado), reinvestindo toda a renda até os 55". "2 · **Por quê:** a única que atende às duas finalidades sem depender de um cenário só; venceu na rubrica e se manteve com outros pesos de renda". "3 · **Do que abre mão:** ~R$ 485/mês de renda gastável hoje em relação a R; precisa de ~2,8% de crescimento real ao ano por 5 anos; ganho menor que P se o real despencar". "4 · **O que faria mudar:** precisar da renda antes dos 55 → mais R · passar a gastar em dólar → mais P · prêmio dos FIIs sobre a régua sumir (aula 7.7 A1) → menos FII". Embaixo: "rebalanceamento por faixa (aula 17.22 A1) · revisão anual · vai para a política (aula 17.25)".

**NARRAÇÃO:**
Quarto passo: escrever. Quatro linhas.
A escolha: H, reinvestindo toda a renda até os cinquenta e cinco.
O porquê: é a única que atende às duas finalidades sem depender de um cenário só, venceu na rubrica e continuou vencendo quando a renda pesou mais.
Do que ela abre mão: uns quatrocentos e oitenta e cinco reais por mês de renda gastável em relação a R, hoje; a necessidade de crescer uns dois vírgula oito por cento acima da inflação por ano; e um ganho menor que o de P se o real despencar.
E o que faria Marta mudar de ideia: precisar da renda antes dos cinquenta e cinco puxaria a carteira para R; passar a gastar em dólar puxaria para P; e, se o prêmio dos fundos sobre a régua sumir, menos fundos.
Por fim, a manutenção: uma regra de rebalanceamento, como na aula anterior, e uma revisão por ano. Tudo isso vai para a política de investimento, na última aula.
Repare que a linha três é a mais importante das quatro. Quem escreve do que abre mão não se surpreende quando o custo aparece: se o real despencar e P ganhar mais, Marta já sabia, e não troca de composição no susto.

#### A5 — As crenças erradas

**TELA:** quatro frases que ganham ✗: "existe a melhor composição", "a que rende mais é a melhor para renda", "proteger é sempre caro demais", "depois de escolher, não se mexe mais". Cada uma com a resposta curta: "melhor para quê, para quem, em que cenário" · "renda gastável real e queda tolerada contam" · "o custo de P é renda hoje, não uma taxa" · "o que faria mudar está escrito na linha 4".

**NARRAÇÃO:**
E as crenças erradas.
"Existe a melhor composição." Existe a melhor para uma finalidade, um prazo e um perfil, e ela muda quando eles mudam.
"A que rende mais é a melhor para renda." R rende mais, mas é a que mais sofre numa crise de crédito, e a renda que importa é a que se pode gastar sem perder poder de compra.
"Proteger é sempre caro demais." O custo de P não é uma taxa: é renda menor hoje. Para quem gasta em dólar, ela ganha.
"Depois de escolher, não se mexe mais." A linha quatro existe para isso: ela diz, antes, o que faria você mudar.

### 7. Com a IA (≈ 1 min 25 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, o filtro e o quadro. Depois, a rubrica e os cenários.

#### IA1 — o básico com a IA

**TELA:** o pedido: "[ficha do caso, sem dados reais meus] Aplique o filtro (perfil, prazo, perguntas de entrada) às composições: renda com FII, renda com ações, proteção, dolarização, opção, previdência. Diga por que cada uma sai ou fica. Não escolha". Confira: "previdência fora por simplificada e prazo ✓"; "escolheu uma composição sem ter sido pedido ✗"; "recomendou fundos pelo nome ✗".

**NARRAÇÃO:**
Dê à IA a ficha de um caso, sem os seus dados reais, e peça só o filtro, com o motivo de cada exclusão. Dois erros típicos: escolher a composição sem você pedir, e citar fundos pelo nome. Nenhum dos dois é método.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Pesos da rubrica (já escritos): renda 3, inflação 3, câmbio 1, queda 2, liquidez 1, simplicidade 1. Dê nota de 1 a 3 a R, P e H com uma frase de motivo por nota; some; refaça com renda peso 5; e preencha a matriz dos cinco cenários". Confira: "motivo por nota ✓"; "mudou os pesos para 'melhorar' o resultado ✗"; "renda calculada sem descontar a inflação ✗"; "esqueceu a crise de crédito ✗".

**NARRAÇÃO:**
No aprofundamento, entregue os pesos já escritos e peça as notas, cada uma com um motivo, a soma, a sensibilidade e a matriz de cenários. Três erros para pegar: mexer nos pesos para dar outra resposta, calcular a renda sem descontar a inflação, e esquecer o cenário de crise de crédito.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: a tese da carteira".

**NARRAÇÃO:**
Resumindo: comparar composições é filtrar pelo perfil e pelo prazo, pontuar com pesos tirados da finalidade, testar nos cenários e escrever do que a escolha abre mão.
Na próxima aula, a escolha ganha um documento: a tese da carteira.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Uma composição tem R$ 250.000 em FII com yield de 12% e R$ 50.000 em pós-fixado rendendo 11,60% líquido, com inflação de 4,5%. Qual a renda gastável sem perder poder de compra, por mês? *(→ A1; aula 17.12 A4)*
2. Na rubrica de Marta, se o peso da proteção contra a inflação caísse de 3 para 1, quem venceria? *(→ A2)*
3. Uma pessoa gasta parte da renda em dólar e pensa na composição R. Que linha da escolha escrita deveria mudar, e por quê? *(→ A3, A4)*

<details><summary>Respostas</summary>

1. FII: 250.000 × (12 − 4,5)% = 18.750; pós: 50.000 × (11,60 − 4,5)% = 3.550; total R$ 22.300/ano ≈ **R$ 1.858/mês**. (A1; aula 17.12 A4)
2. Tirando 2 × nota de inflação de cada uma: R 22 − 4 = 18; P 24 − 6 = 18; H 25 − 6 = 19 → **H**, por um ponto; e R empata com P. (A2)
3. A proteção contra o câmbio ganha peso (gastos em dólar), e no cenário "real cai 20%" R não tem nenhuma proteção: a escolha precisa de uma parte dolarizada, ou de uma lacuna declarada por escrito. (A3, A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 60 min, fora do vídeo)

1. Invente um caso (ou use o de um amigo, sem nome e sem valores reais): finalidade, prazo, perfil, restrições.
2. Filtre as composições do módulo pelo perfil, pelo prazo e pelas perguntas de entrada, escrevendo o motivo de cada exclusão (§3).
3. Monte o quadro de trade-offs de duas ou três composições, com a renda gastável calculada (A1).
4. Escreva os pesos da rubrica ANTES de dar as notas; pontue; refaça com um peso diferente (A2).
5. Preencha a matriz dos cinco cenários e declare a lacuna, se houver (A3).
6. Escreva a escolha nas quatro linhas (A4).

## Frase-resumo

> **Comparar composições é filtrar pelo perfil e pelo prazo, pontuar com pesos tirados da finalidade, testar nos cenários e escrever do que a escolha abre mão e o que faria mudar.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Trade-off | o que se ganha numa dimensão pagando em outra (renda × proteção × queda × trabalho) |
| Filtro | o que o perfil, o prazo e as perguntas de entrada já excluem antes de pontuar |
| Rubrica | lista de critérios com pesos, escrita antes, para pontuar composições |
| Sensibilidade (da rubrica) | refazer a soma com outros pesos para ver se a escolha se mantém |
| Renda gastável real | o que se pode gastar sem perder poder de compra: rendimento líquido − inflação (conta simplificada) |
| Matriz de cenários | quadro de quem ganha e quem sofre em cada cenário |
| Lacuna declarada | cenário em que nada na carteira ganha, escrito de propósito, não esquecido |
