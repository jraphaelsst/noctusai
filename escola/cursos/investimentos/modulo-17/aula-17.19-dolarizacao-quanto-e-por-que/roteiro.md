# Aula 17.19 — Dolarização: quanto e por quê

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 17 · Estratégias e composição de carteiras |
| Duração-alvo | ~10,0 min de narração (≈ 1.747 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno explica **por que** dolarizar parte da carteira (gastos futuros em dólar; não depender de um país só; o dólar que costuma subir quando a bolsa daqui cai) e **por que não tudo**; calcula o efeito de **20% dolarizado** numa queda do real, em reais e em dólares, e o efeito contrário quando o real se valoriza; decide **quanto** por dois critérios escritos — um **piso** (gastos futuros em dólar ÷ patrimônio) e um **teto pela dor** (perda tolerada ÷ queda possível do dólar) —; escolhe o **caminho** como composição (dólar "puro" × ativo em dólar; BDR, ETF internacional, conta lá fora; contrato futuro); e soma o **custo** da dolarização (juros que se deixam, spread e IOF, taxa, imposto, oscilação), com os dados reais de 2025–2026. |
| Pré-requisito | Proteger contra o quê (→ aula 17.18 §2, A2, A4), o câmbio e a conta em reais (→ aula 13.1 A1, A2, A4, A5), BDR, ETF internacional e conta lá fora (→ aula 13.2 A1, A3, A4, A5), o hedge com futuro (→ aula 13.3 A2), correlação e risco de dois ativos (→ aula 17.5 A2), pesos e tetos (→ aula 17.9 A1), as carteiras C1 e C2 (→ aula 17.11 A2) |
| Fontes (internas, não narradas) | GRADE linha 17.19 ("explicar por que dolarizar parte da carteira e calcular o efeito de 20% dolarizado numa queda do real"; CGA; parte "dolarização" da v0 14.3; Lacuna L9: PD vigente da CGA não consultado) · `08` §2 (antigo M14: "efeito de 20% dolarizado numa queda do real") · `00` ("proteção de patrimônio (estável, talvez dolarizada)") · **BCB/SGS, série 1 (PTAX venda)**, https://api.bcb.gov.br/dados/serie/bcdata.sgs.1/dados?formato=json&dataInicial=01/01/2025&dataFinal=14/12/2026 (lido 2026-12-16): R$ 5,8301 (31/01/2025) → R$ 5,5501 (30/11/2026); PTAX de 15/12/2026 R$ 5,7868 (aula 13.1); 2025 −11,4% e 2024 +26,6% (aula 13.1 §3) · **carteira histórica** (`m17/dados.md`; B3 COTAHIST 2025 e 2026, https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2026.ZIP; BCB/SGS 4391 e 433; lido 2026-12-16): fev/2025–nov/2026 USD −4,80% (dp anual 9,22%), IVVB11 +16,92% (13,82%), CDI +27,64%; correlação mensal BOVA11 × USD −0,61, BOVA11 × IVVB11 −0,61, IVVB11 × USD +0,40; out/2026 USD +4,64%, IVVB11 +4,28%, BOVA11 −10,15%; C1 rebal. +29,09% (dp 4,96%), C2 +26,85% (dp 3,09%), out/2026 C1 −2,27% × C2 −0,88% · regras de imposto e caminhos: aula 13.2 A3, A4, A5 (Res. CVM 182/2023; Lei 14.754/2023) · spread e IOF de câmbio: aula 13.1 A4 · diferença de juros: aula 13.1 A2 (13,75% × 4% [exemplo] → 9,4% ao ano) · critérios de "quanto" (piso por gastos, teto pela dor), faixas e a carteira do Seu Jorge: **[análise]/[exemplo]**, a aula ensina o método e não escolhe · Da prática: **[análise]** |
| Caso real | O dólar nos dois sentidos, com a PTAX do Banco Central: em outubro de 2026, mês da eleição, subiu 4,6% enquanto a bolsa caiu 10%, e uma carteira com 20% em ações americanas caiu menos da metade; mas, de fevereiro de 2025 a novembro de 2026, o dólar caiu 4,8% enquanto o CDI rendeu 27,6%, e a mesma carteira rendeu 2,2 pontos a menos. A dolarização protege no mês do susto e custa no período inteiro. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-16): primeira versão (era a parte "dolarização" da v0 14.3; GRADE: "a escrever"). **Promessas cumpridas:** aula 13.1 ("para que dolarizar e quanto é 17.19" → §2, A1, A2), aula 13.2 ("quanto dolarizar e por qual caminho, como composição de carteira, é 17.19" → A2, A3, A4), README do módulo 13 ("quanto dolarizar (17.19)"; "escolher o caminho para fora como composição (módulo 17)" → A3), `08` §2 ("efeito de 20% dolarizado numa queda do real" → §3, A1). **Decisões aplicadas por recomendação (dono avalia):** D6, D7, D8 (a aula ensina o piso e o teto; o número é do aluno); do plano do módulo: Seu Jorge [exemplo], carteiras C1 e C2. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** o Seu Jorge [exemplo] diante de dois botões: "nada em dólar" e "tudo em dólar". Uma terceira opção aparece entre eles, um controle deslizante: "quanto?". Embaixo, as duas perguntas da aula: "por quê?" e "por onde?".

**NARRAÇÃO:**
Na aula anterior, o Seu Jorge descobriu que um dos inimigos do patrimônio dele é o câmbio. Agora vêm as perguntas de verdade. Por que pôr uma parte em dólar? Quanto? E por qual caminho?
Nem nada, nem tudo. Esta aula ensina a achar o número, e a saber quanto ele custa.

### 2. O conceito: dolarizar uma parte, por três motivos (≈ 1 min 50 s)

**TELA:** três motivos, cada um com um ícone. "1 · **Gastos em dólar**: viagem, estudo fora, produtos importados → dinheiro em dólar para despesa em dólar". "2 · **Não depender de um país só**: emprego, casa e investimentos no mesmo país sofrem juntos numa crise". "3 · **O dólar costuma subir quando a bolsa daqui cai**: correlação mensal BOVA11 × dólar = −0,61 (2025–2026)". Depois, por que não tudo: "o real também se valoriza (2025: dólar −11,4%) · os juros daqui são altos (13,75%) · suas despesas são quase todas em reais". A definição: "**dolarizar** = manter parte do patrimônio em ativos cujo valor acompanha o dólar".

**NARRAÇÃO:**
**Dolarizar** é manter uma parte do patrimônio em ativos que acompanham o dólar. Por três motivos.
O primeiro é o mais simples: gastos em dólar. Se você vai viajar, pagar um estudo fora ou comprar coisas importadas, dinheiro em dólar paga despesa em dólar.
O segundo é não depender de um país só. Numa crise no Brasil, o seu emprego, a sua casa e os seus investimentos sofrem juntos. Uma parte fora quebra essa corrente.
O terceiro aparece nos dados: o dólar costuma subir quando a bolsa daqui cai. Nos vinte e dois meses do módulo, a correlação entre os dois foi de menos zero vírgula seis.
E por que não tudo? Porque o real também se valoriza: em dois mil e vinte e cinco, o dólar caiu onze por cento. Porque os juros daqui são altos, e quem está em dólar abre mão deles. E porque quase todas as suas despesas são em reais.

### 3. Exemplo: 20% do Seu Jorge numa queda do real (≈ 2 min)

**TELA:** a carteira do Seu Jorge [exemplo]: "R$ 900.000 · 20% em dólar = R$ 180.000 · dólar a R$ 5,79 (PTAX de 15/12/2026, aula 13.1) → US$ 31.088". Cenário 1: "o real perde 20% → dólar = 5,79 ÷ 0,80 = R$ 7,24 (+25%, aula 13.1 A1)". Em reais: "fatia: R$ 180.000 × 1,25 = R$ 225.000 (+R$ 45.000) · carteira: R$ 945.000 (**+5%**)". Em dólares: "sem dolarizar: 900.000 ÷ 7,24 = US$ 124.352 (−20%) · com 20%: 720.000 ÷ 7,24 + 31.088 = US$ 130.570 (**−16%**)". Cenário 2: "o real se valoriza 20% → dólar = 5,79 ÷ 1,20 = R$ 4,83 (−16,7%) · fatia: −R$ 30.000 · carteira: **−3,3%**". Os dados reais ao lado: "out/2026: dólar +4,64% · C1 −2,27% × C2 (20% IVVB11) −0,88%" · "fev/2025–nov/2026: dólar −4,80% · C1 +29,1% × C2 +26,9%". Rodapé: "contas [análise]; BCB, B3".

**NARRAÇÃO:**
O Seu Jorge tem novecentos mil reais e põe vinte por cento em dólar: cento e oitenta mil reais, uns trinta e um mil dólares, com o dólar a cinco e setenta e nove.
Primeiro cenário: o real perde vinte por cento. Lembra da aula treze um? O dólar não sobe vinte; sobe vinte e cinco, para sete e vinte e quatro.
Em reais, a fatia vira duzentos e vinte e cinco mil: quarenta e cinco mil a mais. A carteira inteira sobe cinco por cento.
Agora em dólares, que é como mede quem vai gastar lá fora. Sem dolarizar nada, os novecentos mil viram cento e vinte e quatro mil dólares: vinte por cento a menos. Com a fatia, cento e trinta mil e quinhentos: dezesseis a menos. A fatia não impede a perda; diminui.
Segundo cenário, o contrário: o real se valoriza vinte por cento. O dólar cai dezesseis vírgula sete, e a fatia perde trinta mil reais: três vírgula três por cento da carteira.
E os dados reais mostram os dois lados. Em outubro de dois mil e vinte e seis, o dólar subiu e a carteira com ações americanas caiu menos da metade. Nos vinte e dois meses inteiros, o dólar caiu, e ela rendeu dois pontos a menos.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. "Dolarizar uma parte: perde menos na crise do real; paga juros que deixou de ganhar e perde quando o real sobe" × "não dolarizar: ganha os juros daqui inteiros; fica com todo o risco do país". Embaixo: "dolarizar tudo: troca o risco do Brasil pelo risco do câmbio contra as suas despesas em reais".

**NARRAÇÃO:**
O que você abre mão. Dolarizar uma parte faz perder menos numa crise do real, mas custa os juros que se deixam de ganhar aqui, e perde quando o real sobe. Não dolarizar fica com os juros inteiros, e com todo o risco do país. E dolarizar tudo troca um risco por outro: suas despesas continuam em reais.

### 5. Da prática (≈ 20 s)

**TELA:** um cartão "[análise]": "decida a fatia em dólar numa semana calma e escreva o número. Quem dolariza no dia do pânico compra o dólar no topo; quem desfaz no dia do alívio vende no fundo".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: decida a fatia em dólar numa semana calma, e escreva o número. Quem dolariza no dia do pânico costuma comprar o dólar no topo, e quem desfaz no dia do alívio, vender no fundo. Lembre de novembro de dois mil e vinte e seis: sete por cento em quatro dias.

### 6. Aprofundando (≈ 6 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · a conta dos 20% numa queda do real", "A2 · quanto: os critérios", "A3 · por qual caminho, como composição", "A4 · o que a dolarização custa", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: três motivos, uma conta e os dois lados. Agora, a conta por inteiro, os critérios do quanto, os caminhos, o custo e as crenças erradas.

#### A1 — A conta dos 20% numa queda do real

**TELA:** a conta geral, em três linhas. "1 · Converter 'real perde x' em variação do dólar: d = 1 ÷ (1 − x) − 1 (aula 13.1 A1) · real −20% → d = +25% · real +20% → d = 1 ÷ 1,20 − 1 = −16,7%". "2 · Efeito na carteira em reais = fatia × d (se a fatia fica parada em dólar) · 20% × 25% = +5%". "3 · Em dólares: (1 − fatia) ÷ (1 + d) + fatia − 1 · (0,80 ÷ 1,25) + 0,20 − 1 = −16%". Uma tabela, "[análise]": "fatia 0% → reais 0 · dólares −20%" · "10% → +2,5% · −18%" · "20% → +5% · −16%" · "30% → +7,5% · −14%" · "50% → +12,5% · −10%". Um aviso: "se a fatia está em **ações** lá fora (IVVB11), soma-se o resultado delas: (1 + r) × (1 + d) − 1 (aula 13.1 A1)".

**NARRAÇÃO:**
A conta geral, em três passos.
Primeiro, converta "o real perdeu tanto" em variação do dólar, como na aula treze um: um dividido por um menos a perda, menos um. Real menos vinte, dólar mais vinte e cinco. Real mais vinte, dólar menos dezesseis vírgula sete.
Segundo, o efeito em reais: a fatia vezes a variação do dólar, se o dinheiro estiver parado em dólar. Vinte por cento vezes vinte e cinco: mais cinco por cento na carteira.
Terceiro, o efeito em dólares: a parte em reais dividida por um mais a variação do dólar, mais a fatia, menos um. Oitenta por cento dividido por um vírgula vinte e cinco, mais vinte por cento: oitenta e quatro por cento do que era. Dezesseis a menos.
A tabela mostra o padrão: cada dez pontos de fatia trocam dois e meio pontos de ganho em reais, ou dois pontos de perda a menos em dólares, num real que perde vinte por cento.
E um cuidado: se a fatia não está em dólar parado, e sim em ações lá fora, some o resultado delas, multiplicando, como na aula treze um.

#### A2 — Quanto: os critérios

**TELA:** dois limites, "[análise]", a aula não escolhe o número. "**Piso pelos gastos:** gastos futuros em dólar (valor e prazo) ÷ patrimônio · Seu Jorge [exemplo]: US$ 15.000 em viagens nos próximos 10 anos ≈ R$ 86.850 → 86.850 ÷ 900.000 ≈ **9,7%**". "**Teto pela dor:** perda que você aceita na carteira por causa do câmbio num ano ruim ÷ queda possível do dólar · aceita perder 3% num ano em que o dólar cai 20% → 3% ÷ 20% = **15%**". Entre os dois: "faixa de 10% a 15% para o caso de exemplo". Três ajustes: "**não depender do país** (motivo 2): empurra para perto do teto · **prazo**: dinheiro com data em reais não se dolariza (aula 17.3) · **perfil** (aula 17.2): mais oscilação aceita → teto maior". E a regra de manutenção: "a fatia vira um peso-alvo com faixa (aula 17.9 A1): ex. 12% ± 3 pontos · dólar dispara e a fatia vai a 16% → vende o excesso".

**NARRAÇÃO:**
Quanto? A aula não escolhe o número por você. Ela dá dois limites.
O **piso** vem dos gastos: quanto você vai gastar em dólar, e quando, dividido pelo patrimônio. O Seu Jorge pretende gastar uns quinze mil dólares em viagens nos próximos dez anos, uns oitenta e sete mil reais: perto de dez por cento da carteira. Menos que isso deixa despesa em dólar descoberta.
O **teto** vem da dor: quanto você aceita perder na carteira por causa do câmbio num ano ruim, dividido por quanto o dólar pode cair. Se ele aceita perder três por cento num ano em que o dólar cai vinte, a fatia não passa de quinze.
Entre o piso e o teto, a faixa dele: de dez a quinze por cento.
Três ajustes. Se o motivo de não depender do país pesa muito, chegue perto do teto. Dinheiro com data marcada, em reais, não se dolariza: é a camada do meio da aula dezessete três. E o perfil: quem aceita mais oscilação tem um teto maior.
E, escolhido o número, ele vira um peso-alvo com faixa, como qualquer fatia: doze por cento, mais ou menos três, por exemplo.
E quando a fatia sai da faixa? Se o dólar dispara e a fatia vai de doze para dezesseis por cento, a regra manda vender um pouco de dólar, justo quando todo mundo quer comprar. É a regra escrita trabalhando a seu favor: vende o que subiu, compra o que caiu, sem palpite.

#### A3 — Por qual caminho, como composição

**TELA:** duas perguntas e uma tabela. Pergunta 1: "**dólar 'puro' ou ativo em dólar?** · ativo em dólar soma dois riscos: o do ativo e o do câmbio · 2025–2026: dólar dp 9,2% ao ano × IVVB11 13,8% · out/2026: dólar +4,64% × IVVB11 +4,28%". Pergunta 2: "**por onde?**" com a tabela da aula 13.2 A5 vista como composição. "BDR (aula 13.2 A1): uma empresa por vez; muitos BDRs para diversificar; imposto mensal, sem isenção". "ETF internacional (aula 13.2 A3): um índice inteiro em um código, em reais, na B3; regra do ETF de ações; confira se protege o câmbio (se protege, NÃO dolariza)". "Conta lá fora (aula 13.2 A4): permite dólar parado ou título de lá; 15% ao ano na declaração, com o câmbio no ganho". "Contrato futuro de dólar (aula 13.3 A2): protege sem comprar ativo; ajuste diário, margem e rolagem: ferramenta de quem tem despesa certa, não de carteira comum [análise]". Embaixo: "o caminho é escolha de composição: tamanho da fatia, custo, imposto e trabalho".

**NARRAÇÃO:**
Agora o caminho. Duas perguntas.
A primeira: dólar puro ou ativo em dólar? Um fundo de ações americanas não é dólar: é ações mais dólar, dois riscos juntos. Nos vinte e dois meses, o dólar oscilou nove por cento ao ano, e o fundo de ações americanas, catorze. Em outubro, os dois subiram quase o mesmo; num mês de queda forte das ações lá fora, não subiriam.
A segunda: por onde? A tabela da aula treze dois, agora vista como composição.
O BDR é uma empresa por vez: para diversificar, são muitos códigos.
O ETF internacional põe um índice inteiro num código só, em reais, na bolsa daqui. Mas confira no regulamento se ele protege o câmbio: se protege, ele não dolariza nada.
A conta lá fora permite deixar dinheiro parado em dólar, ou comprar um título de lá, com quinze por cento ao ano na declaração, e o câmbio entrando no ganho.
E o contrato futuro de dólar protege sem comprar ativo nenhum, mas tem ajuste diário, margem e rolagem. Na nossa leitura, é ferramenta de quem tem uma despesa certa em dólar, como o importador, e não da carteira comum.
Uma conta de exemplo: os doze por cento do Seu Jorge, uns cento e oito mil reais, num fundo internacional sem proteção cambial, são um código só. Em BDRs, para ter algo parecido, seriam dezenas de códigos, cada um com o seu preço e o seu imposto mensal. Numa conta lá fora, ele poderia deixar uma parte parada em dólar, para as viagens, que é dólar puro, e o resto em ações.
Escolher o caminho é escolher composição: tamanho da fatia, custo, imposto e trabalho.

#### A4 — O que a dolarização custa

**TELA:** cinco custos, "[análise]". "1 · **Juros que se deixam**: 13,75% aqui × 4% lá [exemplo] → o dólar precisa subir ~9,4% ao ano só para empatar com o CDI (aula 13.1 A2) · R$ 180.000 → ~R$ 16.900 por ano de juros certos trocados por uma aposta no câmbio". "2 · **Spread e IOF** na ida e na volta, se for conta lá fora (aula 13.1 A4; confira a alíquota vigente)". "3 · **Taxa** do ETF e custos da bolsa (aula 13.2 A5)". "4 · **Imposto**: ETF de ações sem a isenção de R$ 20 mil (aula 13.2 A3); lá fora, 15% sobre o ganho em reais, inclusive o do câmbio (aula 13.2 A4)". "5 · **Oscilação**: dólar com desvio de 9,2% ao ano (2025–2026)". Os 22 meses reais: "CDI +27,64% × dólar −4,80% → o CDI rendeu 34% a mais que o dólar parado: 1,2764 ÷ 0,952 − 1". E o outro lado: "outubro de 2026: a fatia economizou ~R$ 12.500 numa carteira de R$ 900.000 (C1 −2,27% × C2 −0,88%)".

**NARRAÇÃO:**
Cinco custos.
O maior é o dos juros. Com a Selic a treze e três quartos e um juro de exemplo de quatro lá fora, o dólar precisa subir uns nove por cento ao ano só para empatar com o CDI. Nos cento e oitenta mil do Seu Jorge, são uns dezessete mil reais por ano de juros certos trocados por uma aposta no câmbio.
Depois, o spread e o IOF na ida e na volta, se for para uma conta lá fora. A taxa do fundo e os custos da bolsa. O imposto, sem as isenções das ações daqui, e com o câmbio entrando no ganho. E a oscilação: nove por cento ao ano.
Os números reais dos vinte e dois meses mostram o tamanho disso: o CDI rendeu trinta e quatro por cento a mais que o dólar parado.
E o outro lado do mesmo período: em outubro de dois mil e vinte e seis, a fatia teria poupado uns doze mil e quinhentos reais numa carteira de novecentos mil. Repare que os dois números vêm do mesmo período: o custo foi pago aos poucos, todo mês, e o alívio veio de uma vez, no mês do susto. Quem olha só um dos dois conclui errado. Seguro: custa sempre um pouco, paga às vezes.

#### A5 — As crenças erradas

**TELA:** cinco frases que ganham ✗. "'Dólar é investimento: sempre sobe'" → "2025: −11,4% · 22 meses: −4,8% (§3)". "'Quem está em ETF de ações americanas está em dólar'" → "está em ações + dólar; e alguns ETFs protegem o câmbio (A3)". "'O real perdeu 20%, minha fatia de 20% subiu 20%'" → "subiu 25% (A1; aula 13.1 A1)". "'Agora que o dólar disparou, é hora de dolarizar'" → "regra escrita antes, numa semana calma (§5)". "'Dolarizar tudo é a proteção máxima'" → "suas despesas são em reais (§4)".

**NARRAÇÃO:**
Cinco crenças erradas.
"Dólar é investimento, e sempre sobe." Caiu onze por cento em dois mil e vinte e cinco.
"Quem tem um fundo de ações americanas está em dólar." Está em ações mais dólar. E alguns desses fundos protegem o câmbio.
"O real perdeu vinte, minha fatia subiu vinte." Subiu vinte e cinco.
"O dólar disparou, agora é hora de dolarizar." A fatia se decide antes, numa semana calma.
"Dolarizar tudo é a proteção máxima." As suas despesas continuam em reais.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, a conta da queda do real. Depois, o piso, o teto e o custo.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Carteira de R$ 400.000 com 15% parados em dólar. O real perde 25%. Qual o efeito na carteira em reais e em dólares? Mostre a conversão do 'real perde' para a variação do dólar". Confira: "dólar = 1 ÷ 0,75 − 1 = +33,3% ✓ → fatia R$ 60.000 × 33,3% = +R$ 20.000 (+5%) ✓ → em dólares: 0,85 ÷ 1,333 + 0,15 − 1 = −21,25% ✓"; "usou +25% no dólar ✗ (aula 13.1 A1)".

**NARRAÇÃO:**
Peça a conta com números novos, e confira a conversão: o real perder vinte e cinco por cento faz o dólar subir trinta e três vírgula três. Se a IA usar vinte e cinco, ela caiu na armadilha da aula treze um.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Gastos previstos em dólar: US$ 20.000 em 8 anos; patrimônio R$ 1.000.000; dólar R$ 5,80; aceito perder 4% da carteira num ano em que o dólar caia 20%. Calcule o piso, o teto e o custo de juros por ano da fatia do meio (Selic 13,75%, juro lá fora 4%)". Confira: "piso 20.000 × 5,80 ÷ 1.000.000 = 11,6% ✓"; "teto 4% ÷ 20% = 20% ✓"; "custo: o dólar precisa subir ~9,4% ao ano para empatar ✓"; "recomendou um ETF pelo nome ✗"; "disse que o custo de juros 'não existe porque o dólar sobe no longo prazo' ✗".

**NARRAÇÃO:**
No aprofundamento, dê os gastos, o patrimônio e a sua dor, e peça o piso, o teto e o custo de juros. Piso de onze vírgula seis, teto de vinte. Dois erros para pegar: recomendar um fundo pelo nome, e dizer que o custo de juros não existe porque "o dólar sempre sobe no longo prazo".

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: proteção com opção, o seguro e quanto custa".

**NARRAÇÃO:**
Resumindo: dolarize uma parte, por um motivo escrito; o piso vem dos gastos em dólar, o teto vem da dor. O caminho é escolha de composição, e o custo, os juros que se deixam, é pago todo ano.
Na próxima aula, a proteção contra a queda forte: o seguro com opção de venda, e quanto ele custa por ano.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Carteira de R$ 500.000 com 10% parados em dólar. O real perde 20%. Quanto a carteira muda em reais e em dólares? *(→ A1)*
2. Você vai gastar US$ 8.000 em 5 anos, tem R$ 400.000 e aceita perder 2% num ano em que o dólar caia 20%. Qual a faixa da sua fatia? O piso cabe no teto? *(→ A2)*
3. Você comprou um ETF de ações americanas para "dolarizar" e, no regulamento, lê que ele protege o câmbio. O que isso muda? *(→ A3)*

<details><summary>Respostas</summary>

1. Dólar +25%; fatia R$ 50.000 × 25% = +R$ 12.500 (**+2,5%** em reais); em dólares: 0,90 ÷ 1,25 + 0,10 − 1 = **−18%**. (A1)
2. Piso: 8.000 × 5,79 ÷ 400.000 ≈ 11,6%; teto: 2% ÷ 20% = 10%. O piso não cabe no teto: ou aceita mais dor, ou reduz/adia os gastos, ou cobre parte com outro caminho (ex.: comprar o dólar perto da despesa). É uma decisão escrita, não automática. (A2)
3. Se o fundo protege o câmbio, ele rende o índice sem a variação do dólar: não dolariza. Para dolarizar, precisa de um caminho sem a proteção cambial (ou dólar mesmo). (A3; aula 13.2 A3)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 40 min, fora do vídeo)

1. Para um caso **de exemplo** (o Seu Jorge, ou um inventado), liste os gastos em dólar previstos, com valor e prazo, e calcule o piso (A2).
2. Escreva a perda que o caso aceita num ano em que o dólar caia 20% e calcule o teto (A2).
3. Com a fatia escolhida, calcule o efeito de um real que perde 20% e de um que se valoriza 20%, em reais e em dólares (A1).
4. Na série 1 do SGS (aula 13.1 A4) e na série 4391, calcule a variação do dólar e do CDI nos últimos 24 meses, e quanto a fatia teria custado ou rendido contra o CDI (A4).
5. Escreva o caminho (dólar parado, ETF, BDR ou conta lá fora) e o custo de cada um para o caso (A3, A4). Nenhum nome de produto recomendado.

## Frase-resumo

> **Dolarize uma parte, por um motivo escrito: o piso vem dos gastos em dólar, o teto vem da dor. O caminho é composição, e o custo, os juros que se deixam, é pago todo ano.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Dolarizar | manter parte do patrimônio em ativos que acompanham o dólar |
| Piso da fatia em dólar | gastos futuros em dólar (em reais) ÷ patrimônio |
| Teto da fatia em dólar | perda tolerada na carteira ÷ queda possível do dólar |
| Dólar "puro" × ativo em dólar | dinheiro parado em dólar (só câmbio) × ações ou títulos lá fora (ativo + câmbio) |
| ETF com proteção cambial | fundo que rende o índice de fora sem a variação do dólar; não dolariza |
| Custo de carregamento | os juros certos daqui trocados por uma aposta no câmbio |
