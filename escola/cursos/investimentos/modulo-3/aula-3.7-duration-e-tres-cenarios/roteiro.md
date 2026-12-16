# Aula 3.7 — Duration e o preço em 3 cenários

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 3 · Renda fixa e Tesouro: a régua |
| Duração-alvo | ~12,9 min de narração (≈ 2262 palavras a ~175 palavras/min; sem teto: o básico e depois a seção narrada "Aprofundando") |
| Objetivo | Ao final, o aluno explica a duration como o tempo médio, em anos, até o dinheiro voltar; diz por que ela é o próprio prazo num título que paga tudo no fim, menor que o prazo num título com juros semestrais e quase zero no Tesouro Selic; usa a conta de bolso "variação do preço ≈ − duration × variação da taxa" (e a versão mais fina, dividindo por 1 + taxa) para prever o preço de um título em 3 cenários de taxa e confere com a fórmula exata do PU; diferencia a taxa de compra da taxa de resgate e calcula quanto custa comprar e vender no mesmo dia; e reconhece ágio e deságio. |
| Pré-requisito | Aulas 3.6 (marcação a mercado, → aula 3.6 §2, A1), 3.4 (juros semestrais, → aula 3.4 §2, A1), 3.3 (o PU do Prefixado, → aula 3.3 A2) e 2.4 (o prazo aumenta o balanço, → aula 2.4 A2; o pós-fixado quase não balança, → aula 2.4 A3) |
| Fontes (internas, não narradas) | Caderno `M3-renda-fixa-e-tesouro.md` §5.1 (duration como "tempo médio para receber o dinheiro de volta"; Principal = prazo; semestral < prazo; Selic ≈ 0; Δpreço ≈ −duration × Δtaxa; versão fina ÷ (1 + taxa); caso Principal × semestral 2035 em 23 → 26/10/2026: Principal R$ 2.710,07 → R$ 2.454,10, 6,88% → 8,14%, −9,4%, duration ≈ 8,6 anos; Juros Semestrais R$ 4.650,59 → R$ 4.305,48, 6,87% → 8,15%, −7,4%, duration ≈ 6,8 anos [análise]), §5.2 (taxa de compra × resgate; tabela de 14/12/2026: Selic 2031 0,11/0,12, R$ 20.417,59/R$ 20.398,55, −0,09%; IPCA+ 2029 7,14/7,26, R$ 4.062,57/R$ 4.050,11, −0,31%; Prefixado 2031 14,19/14,31, R$ 586,91/R$ 584,13, −0,47%; IPCA+ 2035 7,49/7,61, R$ 2.619,41/R$ 2.594,04, −0,97%; IPCA+ 2045 7,12/7,24, R$ 1.360,41/R$ 1.332,29, −2,07%; ágio e deságio; Selic + 0,11% vendido com deságio), §5.4 (método dos 3 cenários; Prefixado de 2 anos a 13%: R$ 783,15 → R$ 756,14 / R$ 783,15 / R$ 797,19), banco P12, P13, P15, P16, pausa do §5 e Checagem 3 · Tesouro Transparente, `PrecoTaxaTesouroDireto.csv`, datas-base 23/10, 26/10 e 14/12/2026 (baixado para o caderno em 15/12/2026; link na aula 3.8) · B3, Tesouro Direto, Informações técnicas: "garante a recompra dos títulos, diariamente"; resgate em dia útil das 9h30 às 18h ao preço do momento, https://www.b3.com.br/pt_br/produtos-e-servicos/tesouro-direto/informacoes-tecnicas.htm (lido 2026-12-15) · Tesouro Nacional, *Dívida Pública: a experiência brasileira*, parte 3, cap. 2 (LTN paga R$ 1.000; prazo em dias úteis ÷ 252), https://cdn.tesouro.gov.br/sistemas-internos/apex/producao/sistemas/thot/arquivos/publicacoes/28684_893377/anexos/4710_989001/18-Parte%203_2.pdf (lido 2026-12-15) · prazo do Prefixado 2031 em 23/10/2026: 4,15 anos em dias úteis (aula 1.5 §3) · contas da duration de um título de 2 anos com cupom de 10% ao ano, dos cenários do Prefixado 2031 de 14/12/2026 e das versões finas: [conta nossa] · "a diferença de compra e venda funciona como o preço de ter quem compre de volta todo dia": [análise] |
| Caso real | O mesmo choque da eleição (23 → 26/10/2026) em dois títulos de mesmo vencimento, IPCA+ 2035 Principal (−9,4%) e IPCA+ 2035 com Juros Semestrais (−7,4%); e o custo de comprar e vender no mesmo dia em 14/12/2026, de −0,09% no Selic 2031 a −2,07% no IPCA+ 2045 (Tesouro Transparente). |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): reescrita do caderno C-M3 §5.1, §5.2 e §5.4 no formato aula (GRADE v1, linha 3.7). O caso da eleição já apareceu em 0.6 §3, 1.5 §3, 2.4 §3 e 3.6; aqui ele só volta com a lente nova (Principal × semestral). O exercício "3 cenários" do módulo (`08` §2) é o exercício desta aula. Ordem de seções conforme a mudança de formato do dono de 2026-12-15 (Da prática em §5, Aprofundando em §6, Com a IA em §7 com IA1 e IA2). Decisões aplicadas por recomendação (dono avalia): D6 ("Com a IA"), D7 ("Da prática" [análise]). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** dois títulos do Tesouro lado a lado, os dois "IPCA+ 2035", o mesmo devedor, o mesmo dia ruim. Um marca "−9,4%", o outro "−7,4%". Uma interrogação entre os dois.

**NARRAÇÃO:**
Mesmo governo, mesmo vencimento, mesmo dia ruim. Um título caiu nove vírgula quatro por cento; o outro, sete vírgula quatro. Por que a diferença? A resposta tem nome: **duration**. E, com ela, você passa a prever o preço de um título antes de a taxa mudar.

### 2. O conceito: duration, o tempo médio do dinheiro (≈ 1 min 45 s)

**TELA:** uma linha do tempo de 4 anos. Num título "paga tudo no fim", um único saco de dinheiro no ano 4; uma seta "duration = 4 anos". Noutro, "com juros semestrais", saquinhos a cada 6 meses e um saco grande no fim; o ponto de equilíbrio da linha fica antes do ano 4: "duration < prazo". Por fim, o Tesouro Selic com um relógio que zera todo dia: "duration ≈ 0". Embaixo, a regra: "variação do preço ≈ − duration × variação da taxa (em pontos)".

**NARRAÇÃO:**
Na aula dois ponto quatro você viu que, quanto mais longe está o dinheiro, mais o preço balança quando a taxa muda. A **duration** é o número que mede essa distância.
Em palavras simples, a duration é o **tempo médio, em anos, que você espera para receber o seu dinheiro de volta**.
Num título que paga tudo no fim, como o Tesouro Prefixado ou o Tesouro IPCA mais sem juros semestrais, todo o dinheiro chega no vencimento. A duration é o próprio prazo. Quatro anos até o vencimento, duration de quatro anos.
Num título **com juros semestrais**, parte do dinheiro volta antes, nos cupons, que você conheceu na aula três ponto quatro. Então a média fica antes do vencimento: a duration é **menor que o prazo**.
E o Tesouro Selic? A taxa dele se ajusta todo dia à Selic. É como se o título renascesse a cada dia. Para efeito de oscilação, a duration é quase zero.
Agora a parte útil. A duration vira uma conta de bolso: a variação do preço é, mais ou menos, **menos a duration vezes a variação da taxa, em pontos**. Um título com duration de quatro anos, se a taxa sobe dois pontos, cai uns oito por cento. Se a taxa cai um ponto, sobe uns quatro.
Repare no sinal de menos. Taxa para cima, preço para baixo, como você já sabe. A duration só diz **quanto**.

### 3. Exemplo real: o mesmo choque, dois títulos de 2035 (≈ 1 min 20 s)

**TELA:** a tabela do Tesouro Transparente, preço e taxa de resgate, 23/10 → 26/10/2026: "IPCA+ 2035 (paga tudo no fim; duration ≈ 8,6 anos): 6,88% → 8,14% · R$ 2.710,07 → R$ 2.454,10 · −9,4%"; "IPCA+ 2035 com Juros Semestrais (duration ≈ 6,8 anos) [análise]: 6,87% → 8,15% · R$ 4.650,59 → R$ 4.305,48 · −7,4%". Depois, a conta de bolso de cada um: "8,6 × 1,26 ≈ 10,8%" e "6,8 × 1,28 ≈ 8,7%".

**NARRAÇÃO:**
De novo o fim de semana da eleição de 2026, agora com uma lupa nova.
Dois títulos com o mesmo vencimento, 2035, e o mesmo devedor. Um é o Tesouro IPCA mais que paga tudo no fim. O outro é o Tesouro IPCA mais com juros semestrais. No mesmo dia, a taxa dos dois subiu cerca de um vírgula três ponto.
O que paga tudo no fim caiu nove vírgula quatro por cento. O de juros semestrais caiu sete vírgula quatro.
A duration explica. No primeiro, todo o dinheiro está em 2035: a duration era de uns oito vírgula seis anos. No segundo, uma parte volta antes, a cada seis meses: a duration fica em torno de seis vírgula oito anos, numa estimativa nossa.
A conta de bolso acerta a ordem de grandeza: oito vírgula seis vezes um vírgula vinte e seis dá quase onze por cento; seis vírgula oito vezes um vírgula vinte e oito, quase nove. Os dois caíram um pouco menos que a conta. Você vai ver por quê no aprofundamento.
E repare no que o caso **não** diz: o de juros semestrais não é mais seguro. O devedor é o mesmo. Ele só balança menos.

### 4. O que você abre mão (≈ 35 s)

**TELA:** uma balança. De um lado, "balança menos (duration menor)". Do outro, "IR adiantado a cada cupom · reinvestir os cupons (aula 3.4)". Embaixo, um segundo cartão: "entrar e sair custa: taxa de compra × taxa de resgate".

**NARRAÇÃO:**
Duas trocas.
A primeira você já conhece da aula três ponto quatro: o título com juros semestrais balança menos, mas em troca adianta o imposto a cada cupom e obriga você a reaplicar o dinheiro que volta, talvez a uma taxa menor.
A segunda é nova: entrar e sair de um título não é de graça. No mesmo dia, o Tesouro compra o seu título de volta por um preço um pouco menor do que vende. E essa diferença, como o balanço, cresce com a duration. Quem compra um título longo para vender logo paga por isso.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "antes de comprar, faça os 3 cenários: +2 pontos, igual, −1 ponto. Se o primeiro te tira o sono, o prazo está longo demais para você".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: antes de comprar um título longo, faça a conta dos três cenários na hora, em trinta segundos. Se o cenário de dois pontos para cima te tiraria o sono, a duration está longa demais para o seu dinheiro.

### 6. Aprofundando (≈ 6 min 40 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · Duration: o tempo médio do dinheiro", "A2 · Principal × semestral no mesmo choque", "A3 · Os 3 cenários, passo a passo", "A4 · Taxa de compra × resgate: o custo de desfazer", "A5 · As crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: a duration é o tempo médio até o dinheiro voltar, e o preço varia, mais ou menos, menos a duration vezes a variação da taxa. Agora, cinco partes. Como se calcula a duration de verdade. O caso dos dois títulos de 2035, por dentro. O método dos três cenários, passo a passo. O custo de comprar e vender no mesmo dia. E as crenças erradas.

#### A1 — Duration: o tempo médio do dinheiro

**TELA:** um título inventado, marcado "[exemplo]": "2 anos, paga R$ 100 no ano 1 e R$ 1.100 no ano 2; taxa 10%". Uma tabela: "ano 1: 100 ÷ 1,10 = R$ 90,91 → peso 9,1%"; "ano 2: 1.100 ÷ 1,10² = R$ 909,09 → peso 90,9%"; "preço = R$ 1.000". A conta: "duration = 0,091 × 1 + 0,909 × 2 = 1,91 ano". Ao lado, "o mesmo prazo, pagando tudo no fim: duration = 2 anos". Embaixo, a versão fina: "variação ≈ − duration ÷ (1 + taxa) × variação da taxa"; "Prefixado 2031, 23/10/2026: 4,15 ÷ 1,1294 × 2,93 ≈ 10,8% (real: 10,0%)".

**NARRAÇÃO:**
De onde vem o "tempo médio"? É uma média ponderada: cada pagamento conta pelo peso que ele tem no preço.
Um exemplo inventado. Um título de dois anos paga cem reais no fim do primeiro ano e mil e cem no fim do segundo. Com a taxa a dez por cento, o primeiro pagamento vale hoje noventa reais e noventa e um centavos, e o segundo, novecentos e nove e nove. Somados, mil reais, que é o preço. O primeiro pesa nove por cento do preço; o segundo, noventa e um.
A duration é a média dos prazos com esses pesos: nove por cento de um ano, mais noventa e um por cento de dois anos. Um vírgula noventa e um ano. Um pouco menos que dois, porque uma parte pequena do dinheiro volta antes.
Se o mesmo título pagasse tudo no fim, só haveria um pagamento, com peso de cem por cento, e a duration seria exatamente dois anos. Por isso, nos títulos que pagam tudo no fim, você não precisa calcular nada: duration é o prazo, contado em dias úteis, como o Tesouro conta, e como você viu na aula um ponto dois.
Uma versão um pouco mais fina da conta de bolso: divida a duration por um mais a taxa antes de multiplicar. No Prefixado 2031 do caso da eleição, faltavam quatro vírgula quinze anos em dias úteis, e a taxa saiu de doze vírgula noventa e quatro para quinze vírgula oitenta e sete. Quatro vírgula quinze, dividido por um vírgula um dois nove quatro, vezes dois vírgula noventa e três pontos: dez vírgula oito por cento. O preço real caiu dez vírgula zero. A conta simples, sem dividir, daria doze.
E por que a conta sempre erra um pouco para o lado da queda? Porque o preço não cai em linha reta. Quando a taxa sobe muito, cada ponto a mais derruba o preço um pouco menos que o anterior. Para choques pequenos, a conta de bolso é ótima. Para choques grandes, ela exagera a queda, e você confere com a fórmula exata.

#### A2 — Principal × semestral no mesmo choque

**TELA:** de volta à tabela dos dois IPCA+ 2035. Para cada um, três colunas: "conta simples", "conta fina", "real". "Principal: 8,6 × 1,26 = 10,8% · 8,6 ÷ 1,0688 × 1,26 = 10,1% · real −9,4%". "Semestral: 6,8 × 1,28 = 8,7% · 6,8 ÷ 1,0687 × 1,28 = 8,1% · real −7,4%". Embaixo: "duration menor → balança menos → mas o mesmo devedor".

**NARRAÇÃO:**
Volte ao caso de 2035 com a conta fina. No que paga tudo no fim, oito vírgula seis anos, dividido por um vírgula zero seis oito oito, vezes um vírgula vinte e seis ponto: dez vírgula um por cento. O real foi nove vírgula quatro. No de juros semestrais, seis vírgula oito, dividido por um vírgula zero seis oito sete, vezes um vírgula vinte e oito: oito vírgula um. O real foi sete vírgula quatro.
Nos dois, a conta fina chegou perto, e errou para o mesmo lado, pelo motivo que você viu: o preço não cai em linha reta.
Uma nota honesta: a duration do título de juros semestrais, seis vírgula oito anos, é uma estimativa nossa. Calcular a exata exige somar o peso de cada um dos cupons até 2035, como no exemplo de dois anos, só que com vinte pagamentos. A lógica é a mesma.
A lição do caso: entre dois títulos do mesmo devedor e do mesmo vencimento, o que devolve dinheiro antes balança menos. É uma escolha de ritmo, não de segurança.

#### A3 — Os 3 cenários, passo a passo

**TELA:** um roteiro de três passos: "1. ache a duration (título que paga tudo no fim = prazo)"; "2. para cada cenário: − duration × variação da taxa"; "3. se for Prefixado, confira com a fórmula do PU (aula 3.3 A2)". Depois, a tabela do exemplo "Prefixado de 2 anos a 13%: PU = 1.000 ÷ 1,13² = R$ 783,15": "sobe 2 pontos (15%): bolso −4% · exata 1.000 ÷ 1,15² = R$ 756,14 → −3,4%"; "fica igual: 0% · R$ 783,15 → 0%"; "cai 1 ponto (12%): bolso +2% · exata 1.000 ÷ 1,12² = R$ 797,19 → +1,8%".

**NARRAÇÃO:**
Agora o método que você vai usar na vida real, para qualquer título. Três passos.
Um: ache a duration. Se o título paga tudo no fim, é o prazo até o vencimento.
Dois: para cada cenário, multiplique a duration pela variação da taxa e troque o sinal.
Três: se for um Prefixado, confira com a fórmula do preço que você aprendeu na aula três ponto três: mil reais divididos por um mais a taxa, elevado ao número de anos.
Um exemplo. Um Prefixado de dois anos, a treze por cento. O preço é mil dividido por um vírgula treze ao quadrado: setecentos e oitenta e três reais e quinze centavos.
Cenário um: a taxa sobe dois pontos, para quinze. Conta de bolso: menos dois vezes dois, menos quatro por cento. Fórmula exata: mil dividido por um vírgula quinze ao quadrado, setecentos e cinquenta e seis e catorze. Queda de três vírgula quatro por cento.
Cenário dois: a taxa fica igual. Nada muda no preço de hoje. E, com o tempo passando, o preço caminha na direção dos mil reais, à taxa de treze: o tempo trabalha a seu favor.
Cenário três: a taxa cai um ponto, para doze. Bolso: mais dois por cento. Exata: setecentos e noventa e sete e dezenove, alta de um vírgula oito.
Repare na assimetria: dois pontos para cima tiraram três vírgula quatro; um ponto para baixo deu um vírgula oito. E a conta de bolso exagerou os dois lados um pouco, mais na queda, porque a duration ainda não foi dividida por um mais a taxa. Com a versão fina, dois dividido por um vírgula treze dá um vírgula setenta e sete, e a conta vira menos três vírgula cinco e mais um vírgula oito. Quase exata.
Esse é o exercício desta aula, com um título real.

#### A4 — Taxa de compra × resgate: o custo de desfazer

**TELA:** a tabela da planilha oficial de 14/12/2026: "Selic 2031: 0,11 / 0,12 · R$ 20.417,59 / R$ 20.398,55 · −0,09%"; "IPCA+ 2029: 7,14 / 7,26 · R$ 4.062,57 / R$ 4.050,11 · −0,31%"; "Prefixado 2031: 14,19 / 14,31 · R$ 586,91 / R$ 584,13 · −0,47%"; "IPCA+ 2035: 7,49 / 7,61 · R$ 2.619,41 / R$ 2.594,04 · −0,97%"; "IPCA+ 2045: 7,12 / 7,24 · R$ 1.360,41 / R$ 1.332,29 · −2,07%". A conta de uma linha: "584,13 ÷ 586,91 − 1 = −0,47%". Depois, um cartão "ágio × deságio": "pagar mais que o valor corrigido = ágio; menos = deságio. Selic + 0,11%: deságio".

**NARRAÇÃO:**
No mesmo dia, o Tesouro mostra **duas** taxas para cada título. A **taxa de compra** é a que você recebe se comprar hoje. A **taxa de venda**, ou de resgate, é a que vale se você vender hoje. A de resgate é um pouco **maior**. E taxa maior, você já sabe, quer dizer preço menor.
Essa diferença funciona como o preço de ter alguém que compra o seu título de volta todo dia: o Tesouro garante a recompra diária, segundo a B3. A leitura de que a diferença é o preço desse serviço é nossa.
Veja catorze de dezembro de 2026, na planilha oficial. Em todos os títulos, a diferença entre as duas taxas era de uns doze centésimos de ponto. Mas o custo em reais de comprar e vender no mesmo dia mudava muito. No Tesouro Selic 2031, nove centésimos por cento. No IPCA mais 2029, três décimos. No Prefixado 2031, quase meio por cento. No IPCA mais 2035, quase um por cento. E no IPCA mais 2045, dois vírgula zero sete por cento.
Por quê? É a duration de novo: a mesma diferença de taxa pesa mais no preço quanto mais longo o título. Faça a conta de bolso no 2045, com uns dezoito anos de prazo: dezoito, dividido por um vírgula zero sete, vezes zero vírgula doze, dá uns dois por cento. Exatamente o que a tabela mostra.
A conta do custo é a de sempre: preço de venda dividido pelo preço de compra, menos um.
E dois nomes que aparecem nesse assunto. Quando você paga **mais** do que o valor de face corrigido do título, é **ágio**. Quando paga **menos**, é **deságio**. O Tesouro Selic a "Selic mais zero vírgula onze" é vendido com um pequeno deságio: você paga um pouco menos que o valor corrigido e recebe a Selic cheia sobre ele. Esse desconto é o prêmio de zero vírgula onze.

#### A5 — As crenças erradas

**TELA:** quatro frases que ganham ✗: "posso entrar e sair do Tesouro longo quando quiser, sem custo", "a conta de bolso é exata", "o título com juros semestrais é mais seguro", "a taxa de resgate maior é boa para quem vende". Ao lado de cada uma, a resposta curta.

**NARRAÇÃO:**
Quatro crenças erradas.
"Posso entrar e sair do Tesouro longo quando quiser, sem custo." Desfazer um IPCA mais 2045 no mesmo dia custava uns dois por cento em dezembro de 2026, antes de qualquer oscilação. Ninguém cobra uma tarifa: o custo está na diferença entre as duas taxas, multiplicada pela duration.
"A conta de bolso é exata." Ela acerta a ordem de grandeza. Para choques grandes, exagera a queda, porque o preço não cai em linha reta. Para o número exato do Prefixado, use a fórmula do preço.
"O título com juros semestrais é mais seguro." Ele balança menos, porque a duration é menor. O devedor é o mesmo, e a garantia também.
"Taxa de resgate maior é boa para quem vende." Ao contrário: taxa maior, preço menor. Quem vende recebe o preço da taxa de resgate, que é o menor dos dois.

### 7. Com a IA (≈ 1 min 10 s)

#### IA1 — o básico com a IA

**TELA:** um cartão "peça à IA": "Um Tesouro Prefixado vence em 5 anos e paga 12% ao ano. Qual a duration? Se a taxa subir 1,5 ponto, quanto o preço cai pela conta de bolso? Mostre a conta". Um cartão "confira": "duration = 5 (paga tudo no fim)", "− 5 × 1,5 = −7,5%", "sinal: taxa sobe, preço cai".

**NARRAÇÃO:**
Para o básico, peça à IA a duration de um prefixado e a queda pela conta de bolso, mostrando a conta. Confira três coisas no que ela devolver. A duration de um título que paga tudo no fim é o próprio prazo; se a IA inventar outro número, pergunte de onde veio. O sinal: taxa para cima, preço para baixo. E se ela multiplicou pela variação em **pontos**, não em por cento da taxa.

#### IA2 — aprofundando com a IA

**TELA:** um cartão "peça à IA": "Faça os 3 cenários (+2, 0, −1 ponto) para um Prefixado de 3 anos a 11%: conta de bolso, versão dividindo por 1 + taxa, e fórmula exata do PU, numa tabela". E outro: "Taxa de compra 6,90% e de resgate 7,02% num IPCA+ de 15 anos: estime o custo de comprar e vender no mesmo dia". Um cartão "erros típicos" com três itens que ganham ✗: "disse que o semestral é mais seguro", "usou o prazo como duration de um título com cupom", "apresentou a conta de bolso como exata".

**NARRAÇÃO:**
No aprofundamento, a IA é boa de planilha. Peça os três cenários com as três contas lado a lado, a simples, a fina e a exata, e confira uma linha à mão com a fórmula do preço.
Peça também o custo de desfazer de um título longo a partir das duas taxas. O número deve sair perto de duration dividida por um mais a taxa, vezes a diferença de taxa.
E fique de olho em três erros comuns. A IA pode dizer que o título com juros semestrais é mais seguro; ele só balança menos. Pode usar o prazo como duration de um título com cupom; a duration dele é menor. E pode apresentar a conta de bolso como se fosse exata, sem avisar que ela exagera a queda nos choques grandes.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a duration é o tempo médio até o dinheiro voltar. Ela é o prazo no título que paga tudo no fim, é menor no que paga cupons, e quase zero no Tesouro Selic. O preço varia mais ou menos menos a duration vezes a variação da taxa, e é com essa conta que você prevê três cenários e mede o custo de desfazer.
Na próxima aula, você vai até a fonte: a planilha oficial do Tesouro, onde estão todas essas taxas, dia a dia.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Você tem um Prefixado de ~4 anos. Preveja, pela conta de bolso, o que acontece com o preço se a taxa (a) subir 2 pontos, (b) ficar igual, (c) cair 1 ponto. *(→ §2, A3)* (do caderno, Checagem 3)
2. Num mesmo dia, comprar e vender um IPCA+ de 3 anos custa −0,3% e um IPCA+ de 20 anos custa −2,2%, com a diferença de taxa quase igual. Você quer guardar ali um dinheiro que talvez precise daqui a 6 meses. O que esses números dizem para a sua escolha? *(→ A4, §4)*
3. Dois títulos do mesmo devedor vencem no mesmo ano; um paga tudo no fim, o outro paga cupons semestrais. A taxa dos dois sobe 1 ponto. Qual cai mais, e isso quer dizer que o outro é mais seguro? *(→ §3, A2)*

<details><summary>Respostas</summary>

1. Duration ≈ 4 anos (paga tudo no fim). (a) ≈ −8% (a conta exata dá um pouco menos); (b) ≈ 0% no dia, e o tempo corre a favor; (c) ≈ +4%. (§2, A3)
2. O custo de desfazer cresce com a duration: no título longo, sair cedo já custa ~2% antes de qualquer oscilação, e ele ainda balança muito. Para um dinheiro que pode sair em 6 meses, o título curto (ou um pós-fixado, que quase não balança) combina com o prazo. (A4, §4)
3. Cai mais o que paga tudo no fim: a duration dele é o prazo; a do semestral é menor. Não é mais seguro: o devedor é o mesmo; o semestral só balança menos. (§3, A2)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo) — os 3 cenários

Dado real, Tesouro Transparente, 14/12/2026: **Tesouro Prefixado 2031** (paga R$ 1.000 em 01/01/2031), taxa de compra **14,19%** ao ano, PU de compra **R$ 586,91**, cerca de **4,05 anos** até o vencimento.

1. Qual a duration desse título? (A1)
2. Monte a tabela dos 3 cenários: a taxa (a) sobe 2 pontos, (b) fica igual, (c) cai 1 ponto. Para cada um, faça a conta de bolso, a versão fina (duration ÷ 1,1419) e a fórmula exata do PU com 4,05 anos (aula 3.3 A2), e anote a variação em %. (A3)
3. No mesmo dia, a taxa de resgate era 14,31% e o PU de resgate, R$ 584,13. Quanto custaria comprar e vender no mesmo dia? (A4)
4. Em duas linhas: em qual cenário a conta de bolso errou mais, e por quê? (A1, A3)

<details><summary>Conferência (para o aluno)</summary>

1. 4,05 anos. 2. (a) bolso −8,1%; fina −7,1%; exata −6,8%. (b) 0% no dia. (c) bolso +4,1%; fina +3,5%; exata +3,6%. 3. 584,13 ÷ 586,91 − 1 = −0,47%. 4. No (a): o choque é maior e o preço não cai em linha reta, então a conta exagera a queda.
</details>

## Frase-resumo

> **A duration é o tempo médio até o dinheiro voltar: o prazo no título que paga tudo no fim, menos no que paga cupons, quase zero no Tesouro Selic. O preço varia ≈ − duration × variação da taxa; com isso você prevê 3 cenários e mede o custo de desfazer.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Duration | tempo médio, em anos, até o dinheiro voltar, pesado pelo valor de cada pagamento; mede quanto o preço balança com a taxa |
| Conta de bolso | variação do preço ≈ − duration × variação da taxa (em pontos) |
| Versão fina | a mesma conta com a duration dividida por (1 + taxa) |
| Cenário | uma hipótese de taxa (sobe, fica, cai) para prever o preço |
| Taxa de compra | a taxa que você recebe se comprar hoje |
| Taxa de venda (resgate) | a taxa que vale se você vender hoje; um pouco maior, então o preço é menor |
| Custo de desfazer | preço de venda ÷ preço de compra − 1, no mesmo dia; cresce com a duration |
| Ágio | pagar mais que o valor de face corrigido do título |
| Deságio | pagar menos que o valor de face corrigido do título |
