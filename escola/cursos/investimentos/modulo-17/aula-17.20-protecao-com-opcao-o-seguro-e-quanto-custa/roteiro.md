# Aula 17.20 — Proteção com opção: o seguro e quanto custa

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 17 · Estratégias e composição de carteiras |
| Duração-alvo | ~9,9 min de narração (≈ 1.736 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno faz a conta de uma **put de proteção** sobre uma posição de ações no vencimento (perda máxima = queda até o strike + prêmio), converte o prêmio em **custo por ano**, entende **strike e prazo como a franquia e a vigência do seguro** (quanto mais perto do preço e mais curto, mais caro por ano), compara com **alternativas mais baratas** (reduzir a posição, put mais distante, prazo mais longo, trava de alta e baixa / collar, trava de baixa) e diz quando o seguro vale a pena e quando come o retorno; com preços reais de opções de BOVA11 na B3 em 14/12/2026 e um teste com os 22 meses do módulo. |
| Pré-requisito | Proteger contra o quê (→ aula 17.18 A3, A4), opções no vencimento (→ aula 13.3 A3), o prêmio e as cinco alavancas (→ aula 13.3 A4), o imposto de opções (→ aula 13.3 A5), a perda máxima de uma posição (→ aula 17.9 A3), volatilidade (→ aula 2.7 §2) |
| Fontes (internas, não narradas) | GRADE linha 17.20 ("proteger uma carteira com opção e dizer o custo por ano"; C-Pro I 1.9; v0 14.4 parte) · **B3, COTAHIST diário de 14/12/2026**, https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_D14122026.ZIP (lido 2026-12-16): BOVA11 fechou a R$ 161,50; último preço das puts de BOVA11 com vencimento 15/01/2027: strike 140 → R$ 0,18; 150 → R$ 0,55 (543 negócios); 155 → R$ 1,14; 160 → R$ 2,54; 162 → R$ 3,11 (BOVAM162, a da aula 13.3); 165 → R$ 4,60; venc. 19/02/2027: 150 → R$ 1,36; 160 → R$ 3,58; venc. 16/04/2027: 150 → R$ 2,39; 160 → R$ 4,89; venc. 17/12/2027: 150 → R$ 3,20 (3 negócios) e 160 → R$ 5,41 (1 negócio), **ilíquidas**; call 172 venc. 15/01/2027 → R$ 0,83 (aula 13.3 A4) · **carteira histórica** (`m17/dados.md`, B3 COTAHIST 2025–2026 e BCB/SGS 4391): BOVA11 fev/2025–nov/2026 +43,07%, pior mês out/2026 −10,15%, maio/2026 −7,25% · custo por ano, teste com a put mensal, Seu Jorge e as alternativas: **[análise]/[exemplo]**, conta nossa; o teste supõe o mesmo prêmio todo mês (0,34%) e mês-calendário (simplificação: o vencimento real é na terceira sexta-feira) · imposto: aula 13.3 A5 (15% em opções, sem isenção; prêmio que vira pó é perda compensável) · Da prática: **[análise]** |
| Caso real | As opções de venda de BOVA11 negociadas na B3 em 14 de dezembro de 2026, com o fundo a R$ 161,50: um seguro de um mês com franquia de 7% custava 0,34% do valor (R$ 0,55 por cota), uns 4% ao ano se renovado todo mês; com franquia de 1%, 22% ao ano. E o teste com os 22 meses do módulo: o seguro mensal teria pago em dois meses (out/2026, quando o fundo caiu 10%), custado nos outros vinte, e deixado o resultado em 37,6% em vez de 43,1%. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-16): primeira versão (era parte da v0 14.4; GRADE: "a escrever"). **Promessas cumpridas:** aula 13.3 ("proteger uma carteira com opção e dizer o custo por ano é 17.20" → §3, A1, A2; "usar derivativos para proteger uma carteira é estratégia" → A3, A4); aula 17.18 A3/A4 (a opção de venda como item da tabela, "aula própria adiante" → esta). **Decisões aplicadas por recomendação (dono avalia):** D6, D7, D8 (a aula mostra o custo; não recomenda comprar seguro, strike nem prazo); do plano do módulo: Seu Jorge [exemplo]. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** o Seu Jorge [exemplo] olhando a fatia de ações da carteira: "1.200 cotas de BOVA11 × R$ 161,50 = R$ 193.800". Um balão: "e se cair 20% antes de eu precisar?". Ao lado, uma apólice de seguro de carro com três campos: "prêmio", "franquia", "vigência".

**NARRAÇÃO:**
O Seu Jorge tem quase duzentos mil reais num fundo que replica a bolsa. E uma pergunta: e se cair vinte por cento antes de eu precisar?
Duas aulas atrás, vimos que existe um seguro para isso. Hoje, a apólice inteira: quanto paga, quanto cobre, por quanto tempo, e quanto custa por ano.

### 2. O conceito: a put é uma apólice (≈ 1 min 50 s)

**TELA:** a apólice preenchida, campo a campo. "**Segurado:** 1.200 cotas de BOVA11". "**Cobertura:** o direito de vender cada cota a R$ 150 (o **strike**) até 15/01/2027 (a **vigência**)". "**Franquia:** de R$ 161,50 até R$ 150 = 7,1% (a queda que fica com você)". "**Prêmio:** R$ 0,55 por cota × 1.200 = R$ 660 (0,34% da posição)". Embaixo: "comprar uma put de proteção = comprar o direito de vender ao strike (aula 13.3 A3)" · "quem compra a put: paga o prêmio, perde no máximo o prêmio" · "preços: B3, 14/12/2026".

**NARRAÇÃO:**
Uma opção de venda, a **put** da aula treze três, funciona como uma apólice.
O segurado são as cotas. A cobertura é o direito de vender cada cota por um preço combinado, o **strike**, até uma data. A franquia é a distância do preço de hoje até o strike: a queda que fica com você. E o prêmio é o que você paga pela apólice.
Com os preços reais da bolsa em catorze de dezembro de dois mil e vinte e seis: o fundo a cento e sessenta e um e cinquenta; a put com strike cento e cinquenta, válida até quinze de janeiro, custava cinquenta e cinco centavos por cota.
Para as mil e duzentas cotas do Seu Jorge: seiscentos e sessenta reais de prêmio, um terço de um por cento da posição. Franquia de sete por cento. Vigência de um mês.
Como num seguro de carro: se nada acontece, o prêmio se perde. Se a batida é pequena, menor que a franquia, o seguro não paga. Só paga a batida grande.

### 3. Exemplo real: o seguro nos 22 meses do módulo (≈ 2 min)

**TELA:** o gráfico mensal do BOVA11, fev/2025–nov/2026, com a linha da franquia de 7,1% abaixo de cada mês. Dois meses furam a linha: "maio/2026 −7,25% → o seguro paga 0,13%" · "out/2026 −10,15% → o seguro paga 3,03%". Os outros vinte: "o prêmio se perde". O placar, "[análise], supondo 0,34% de prêmio todo mês": "prêmios pagos: 22 × 0,34% = 7,5% · indenizações: 3,2% · BOVA11 sem seguro: +43,1% · com seguro renovado todo mês: +37,6%". E o pior mês: "out/2026: sem seguro −10,15% · com seguro −7,46%". Rodapé: "B3, COTAHIST; contas nossas, simplificadas (mês-calendário, prêmio fixo)".

**NARRAÇÃO:**
Agora um teste com os dados reais do módulo. Suponha que, todo mês, de fevereiro de dois mil e vinte e cinco a novembro de dois mil e vinte e seis, alguém comprasse esse mesmo seguro: franquia de sete por cento, um terço de um por cento de prêmio.
Em vinte dos vinte e dois meses, a bolsa não caiu mais que a franquia, e o prêmio se perdeu. Em maio de dois mil e vinte e seis, caiu sete vírgula dois: o seguro pagou quase nada. Em outubro, o mês da eleição, caiu dez: o seguro pagou três por cento, e o pior mês virou menos sete e meio.
O placar do período: sete e meio por cento pagos em prêmios, três por cento recebidos. Sem seguro, o fundo rendeu quarenta e três por cento; com o seguro renovado todo mês, trinta e sete e meio.
O seguro fez o que prometeu: amorteceu o pior mês. E custou cinco pontos e meio no período. É uma conta simplificada, nossa, mas mostra o ponto: seguro permanente é caro.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. "Comprar o seguro: sabe a perda máxima até a data; paga o prêmio sempre, e de novo a cada vencimento" × "não comprar: fica com o prêmio; perde a queda inteira". Uma nota: "o prêmio sobe quando o medo sobe (aula 13.3 A4: volatilidade): o seguro fica mais caro justo quando mais se quer comprá-lo".

**NARRAÇÃO:**
O que você abre mão. Comprar o seguro dá uma perda máxima conhecida até a data, em troca de um prêmio pago sempre, e de novo a cada vencimento. Não comprar fica com o prêmio, e com a queda inteira. E um detalhe da aula treze três: o prêmio sobe quando o medo sobe. O seguro fica mais caro justo quando mais gente quer comprar.

### 5. Da prática (≈ 20 s)

**TELA:** um cartão "[análise]": "antes de comprar a put, escreva: 'protejo esta posição, contra esta queda, até esta data, porque nesta data eu preciso de ___'. Sem a data, o seguro vira um custo fixo sem fim".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: antes de comprar o seguro, escreva por que até aquela data. "Protejo esta posição até tal dia, porque nesse dia vou precisar do dinheiro." Sem uma data com motivo, o seguro vira um custo fixo que nunca termina.

### 6. Aprofundando (≈ 6 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · a put de proteção: a conta no vencimento", "A2 · quanto custa por ano", "A3 · strike e prazo: a franquia do seguro", "A4 · alternativas mais baratas", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: a apólice e o teste. Agora, a conta no vencimento, o custo por ano, a escolha da franquia e do prazo, as alternativas e as crenças erradas.

#### A1 — A put de proteção: a conta no vencimento

**TELA:** uma tabela com o BOVA11 no vencimento (15/01/2027), 1.200 cotas, put 150 comprada a R$ 0,55 [exemplo com preços de 14/12/2026]. Colunas: "preço no vencimento · cotas (vs. R$ 161,50) · put (vale max(0; 150 − preço)) · prêmio · total". "R$ 180 · +R$ 22.200 · 0 · −R$ 660 · **+R$ 21.540**". "R$ 161,50 · 0 · 0 · −R$ 660 · **−R$ 660**". "R$ 150 · −R$ 13.800 · 0 · −R$ 660 · **−R$ 14.460**". "R$ 130 · −R$ 37.800 · +R$ 24.000 · −R$ 660 · **−R$ 14.460**". "R$ 100 · −R$ 73.800 · +R$ 60.000 · −R$ 660 · **−R$ 14.460**". A fórmula: "**perda máxima = (preço de hoje − strike + prêmio) × cotas = (161,50 − 150 + 0,55) × 1.200 = R$ 14.460 (7,5%)**". O gráfico: a linha sem seguro desce reta; a com seguro desce até 150 e vira um chão. Ao lado, "perda máxima sem seguro, numa queda de 30% (aula 17.9 A3): R$ 58.140".

**NARRAÇÃO:**
A conta no vencimento, linha a linha, com as mil e duzentas cotas e a put de cento e cinquenta.
Se o fundo sobe para cento e oitenta, as cotas ganham vinte e dois mil; a put vence sem valor; sobra o ganho menos o prêmio.
Se fica parado, perde só o prêmio: seiscentos e sessenta.
Se cai até cento e cinquenta, as cotas perdem treze mil e oitocentos, e a put ainda não paga: está no limite da franquia.
E abaixo disso, a mágica do seguro: a cento e trinta, as cotas perdem trinta e sete mil e oitocentos, mas a put vale vinte por cota, vinte e quatro mil. A cem, as cotas perdem setenta e três mil, e a put paga sessenta. Em todos esses casos, a perda total para nos mesmos catorze mil quatrocentos e sessenta.
Esse é o número que o seguro compra: a perda máxima. A queda até o strike, mais o prêmio, vezes as cotas. Sete e meio por cento, até quinze de janeiro, aconteça o que acontecer.
Repare na diferença: sem o seguro, uma queda de trinta por cento custaria cinquenta e oito mil reais. Com ele, catorze mil e meio. Mais de quarenta e três mil de diferença, por seiscentos e sessenta de prêmio. Parece barato, e é, se a queda vier naquele mês. A próxima parte mostra o que acontece quando se paga esse prêmio o ano inteiro.

#### A2 — Quanto custa por ano

**TELA:** a conversão, "[análise]". "Custo do período = prêmio ÷ preço = 0,55 ÷ 161,50 = 0,34% em 32 dias". "Por ano, renovando todo mês: 0,34% × 365 ÷ 32 ≈ **3,9% ao ano**". "Em reais, para o Seu Jorge: R$ 660 × ~11,4 renovações ≈ **R$ 7.500 por ano**". O seguro com data: "put 150 de 19/02/2027 a R$ 1,36 = 0,84% da posição para 67 dias". Depois, a comparação: "o seguro de 3,9% ao ano sai do retorno a mais que você espera da bolsa sobre o CDI · em 2025–2026: BOVA11 +43,1% × CDI +27,6% em 22 meses". Um cuidado: "a renovação seguinte custa o prêmio DAQUELE dia: num mês de medo, mais (aula 13.3 A4)". E o imposto (aula 13.3 A5): "prêmio que vira pó = perda em operações comuns, compensável com ganhos em renda variável · put exercida = as cotas são vendidas ao strike: a venda do ETF entra na apuração (sem a isenção de R$ 20 mil, aula 13.2 A3)".

**NARRAÇÃO:**
Quanto custa por ano? Divida o prêmio pelo preço: um terço de um por cento, por trinta e dois dias. Renovando todo mês, quase quatro por cento ao ano. Para o Seu Jorge, uns sete mil e quinhentos reais por ano.
Compare com o motivo de ter ações: o retorno a mais que você espera da bolsa sobre o CDI. Um seguro permanente de quatro por cento ao ano come uma parte grande dessa diferença.
E dois cuidados. A renovação seguinte custa o prêmio daquele dia: num mês de medo, mais. E o imposto, da aula treze três: o prêmio que vence sem valor vira perda, que se compensa com ganhos em renda variável. E se a put for exercida, as cotas são vendidas pelo strike, e essa venda entra na apuração do imposto do fundo.
E há um uso em que o seguro faz sentido: o seguro com data. Se o Seu Jorge fosse precisar dos cento e noventa mil daqui a dois meses, para comprar um imóvel, pagar a put de fevereiro, menos de um por cento, para conhecer a perda máxima até lá seria uma decisão coerente. O seguro caro é o que não tem data.

#### A3 — Strike e prazo: a franquia do seguro

**TELA:** a tabela de preços reais, B3, 14/12/2026, BOVA11 a R$ 161,50, "[análise] no custo por ano". Vencimento 15/01/2027 (32 dias): "strike 140 · franquia 13,3% · R$ 0,18 · **1,3% ao ano**" · "150 · 7,1% · R$ 0,55 · **3,9%**" · "155 · 4,0% · R$ 1,14 · **8,1%**" · "160 · 0,9% · R$ 2,54 · **17,9%**". Strike 150, prazos: "32 dias · 3,9% ao ano" · "67 dias (19/02/2027, R$ 1,36) · 4,6%" · "123 dias (16/04/2027, R$ 2,39) · 4,4%" · "368 dias (17/12/2027, R$ 3,20, só 3 negócios: preço pouco confiável) · 2,0%". As duas regras: "**franquia menor → seguro muito mais caro** (de 13% para 1% de franquia: de 1,3% para 18% ao ano)" · "**prazo mais longo → o prêmio sobe, mas menos que o tempo** (aula 13.3 A4): nos preços do dia, de 1 a 4 meses o custo por ano ficou entre 3,9% e 4,6%; o de 1 ano, 2,0%, mas com preço pouco confiável". Embaixo: "perda máxima até a data, com cada strike de janeiro: 140 → R$ 26.016 · 150 → R$ 14.460 · 155 → R$ 9.168 · 160 → R$ 4.848".

**NARRAÇÃO:**
Strike e prazo são a franquia e a vigência. E mudam o preço muito.
Na mesma data, com os preços reais. Franquia de treze por cento, strike cento e quarenta: um vírgula três por cento ao ano. Franquia de sete, strike cento e cinquenta: quase quatro. Franquia de quatro: oito. Franquia de um por cento: dezoito por cento ao ano.
É a primeira regra: quanto menor a franquia, muito mais caro o seguro. Proteger quase tudo custa quase tudo.
A segunda regra é o prazo. Com o strike de cento e cinquenta, o seguro de um mês sai por quase quatro por cento ao ano; o de quatro meses, um pouco mais de quatro; e o de um ano, dois por cento ao ano. O prêmio sobe com o prazo, mas menos que o tempo. Nos preços daquele dia, de um a quatro meses o custo por ano ficou parecido; só o de um ano saiu bem mais barato. Só que ele teve três negócios no dia: o preço é pouco confiável, e pode ser difícil comprar ou vender.
E a franquia escolhe a perda máxima: com o strike de cento e quarenta, ela é vinte e seis mil reais; com o de cento e sessenta, menos de cinco mil. Você escolhe a franquia pela perda que aceita, como na aula dezessete nove, e paga por isso.
Uma ordem para decidir, raciocínio nosso: comece pela perda que você aceita até a data, transforme em strike, e só depois olhe o preço. Se o preço não cabe, aumente a franquia ou reduza a posição. O contrário, escolher pela opção que parece barata, costuma terminar num seguro que não cobre o que você temia.

#### A4 — Alternativas mais baratas

**TELA:** cinco alternativas, cada uma com custo e o que entrega, "[análise]/[exemplo]". "1 · **Reduzir a posição**: vender parte das cotas e pôr no CDI · custo: o retorno esperado da parte vendida; sem prazo · protege sempre". "2 · **Franquia maior**: put 140 → 1,3% ao ano; só protege desastre". "3 · **Prazo mais longo**: menos custo por ano; liquidez menor". "4 · **Collar** (trava de alta e baixa): comprar a put 150 (R$ 0,55) e vender a call 172 (R$ 0,83, aula 13.3 A4) → recebe R$ 0,28 por cota · chão em 150, **teto em 172**: abre mão de toda alta acima de 172 até o vencimento · ganho máximo (172 − 161,50 + 0,28) × 1.200 = R$ 12.936". "5 · **Trava de baixa** (put spread): comprar a put 150 (0,55) e vender a put 140 (0,18) → paga R$ 0,37 · protege só de 150 a 140: abaixo de 140, a perda volta". Embaixo: "e a mais barata de todas: a reserva e a camada do meio (aula 17.3 A1), que evitam ter de vender na queda".

**NARRAÇÃO:**
Existem alternativas mais baratas. Cada uma entrega menos.
A primeira é a mais simples: reduzir a posição. Vender parte das cotas e pôr no pós-fixado protege sempre, sem prazo. Custa o retorno esperado da parte vendida.
A segunda é aceitar uma franquia maior: o seguro contra desastre, um vírgula três por cento ao ano.
A terceira é alongar o prazo, com o cuidado da liquidez.
A quarta é o **collar**, a trava de alta e baixa. Você compra a put de cento e cinquenta e, para pagá-la, vende uma opção de compra de cento e setenta e dois, a da aula treze três. Recebe vinte e oito centavos por cota. O chão fica em cento e cinquenta, mas surge um teto: tudo o que o fundo subir acima de cento e setenta e dois, até o vencimento, não é seu. O seguro saiu de graça porque você vendeu a alta.
A quinta é a trava de baixa: comprar a put de cento e cinquenta e vender a de cento e quarenta. Custa trinta e sete centavos, mas só protege entre cento e cinquenta e cento e quarenta. No desastre, a perda volta.
E a proteção mais barata de todas não usa opção: a reserva e o dinheiro com data, que evitam ter de vender na queda.

#### A5 — As crenças erradas

**TELA:** cinco frases que ganham ✗. "'Com put, não perco nada'" → "perde até o strike + o prêmio (A1)". "'Seguro permanente é prudência'" → "~4% ao ano; nos 22 meses, −5,5 pontos (§3)". "'Put bem perto do preço é a melhor proteção'" → "18% ao ano (A3)". "'O collar é de graça'" → "paga com a alta acima do teto (A4)". "'Compro a proteção quando a bolsa começar a cair'" → "o prêmio já subiu (§4)". Embaixo: "e uma confusão: comprar put sem ter as cotas não é proteção; é aposta na queda (aula 13.3 A3)".

**NARRAÇÃO:**
Cinco crenças erradas.
"Com a put, não perco nada." Perde até o strike, mais o prêmio.
"Seguro permanente é prudência." Custou cinco pontos e meio em vinte e dois meses.
"A put bem perto do preço é a melhor proteção." É a mais cara: dezoito por cento ao ano.
"O collar é de graça." Você pagou com a alta acima do teto.
"Compro a proteção quando a bolsa começar a cair." Aí o prêmio já subiu.
E uma confusão: comprar put sem ter as cotas não é proteção. É aposta na queda.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, a conta no vencimento. Depois, o custo por ano e as alternativas.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Tenho 500 cotas de um ETF a R$ 100. Compro puts de strike 92 por R$ 0,80 cada, com vencimento em 30 dias. Monte a tabela no vencimento para preços de 120, 100, 92, 80 e 60, e diga a perda máxima. Não recomende comprar". Confira: "perda máxima (100 − 92 + 0,80) × 500 = R$ 4.400 ✓"; "a 80: cotas −10.000, put +6.000, prêmio −400 → −4.400 ✓"; "esqueceu o prêmio no cenário de alta ✗"; "disse 'perda máxima de 8%' ✗ (é 8,8%)".

**NARRAÇÃO:**
Peça a tabela no vencimento com números novos, e confira a perda máxima: a queda até o strike mais o prêmio, vezes as cotas. Os erros típicos: esquecer o prêmio nos cenários de alta, e dar a franquia como perda máxima, sem somar o prêmio.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Com estes preços de puts [tabela de strikes e vencimentos, com o número de negócios], calcule o custo por ano de cada uma e compare com um collar que vende uma call 10% acima do preço. Aponte as que têm poucos negócios". Confira: "custo por ano = prêmio ÷ preço × 365 ÷ dias ✓"; "marcou as ilíquidas ✓"; "chamou o collar de 'proteção sem custo' ✗ (custa a alta)"; "somou o prêmio da call vendida como ganho sem dizer o teto ✗".

**NARRAÇÃO:**
No aprofundamento, dê uma tabela de preços e peça o custo por ano e a comparação com um collar. Confira a conversão por ano, se ela marcou as opções com poucos negócios, e se não chamou o collar de "proteção sem custo": o custo é a alta que você vendeu.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: previdência como peça da carteira".

**NARRAÇÃO:**
Resumindo: a put de proteção é uma apólice. O strike é a franquia, o vencimento é a vigência, e o prêmio, convertido por ano, é o preço. Quanto menor a franquia, mais caro; seguro permanente come o retorno. Use com data e motivo.
Na próxima aula, uma peça diferente da carteira: a previdência.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. 800 cotas a R$ 50; put de strike 45 a R$ 0,40, vencendo em 60 dias. Qual a perda máxima até o vencimento, e o resultado se a cota for a R$ 35? *(→ A1)*
2. Quanto custa por ano essa put, se renovada a cada 60 dias pelo mesmo preço? *(→ A2)*
3. Um colega quer "proteger a carteira para sempre" com puts a 1% do preço, renovadas todo mês. O que dizer? *(→ A2, A3, §3)*

<details><summary>Respostas</summary>

1. Perda máxima: (50 − 45 + 0,40) × 800 = **R$ 4.320**. A R$ 35: cotas −R$ 12.000; put (45 − 35) × 800 = +R$ 8.000; prêmio −R$ 320 → **−R$ 4.320**. (A1)
2. 0,40 ÷ 50 = 0,8% em 60 dias → 0,8% × 365 ÷ 60 ≈ **4,9% ao ano**. (A2)
3. Franquia de 1% é seguro muito caro: nos preços reais de BOVA11 em 14/12/2026, perto de 18% ao ano; e um seguro permanente come o retorno (no teste de 22 meses, até com franquia de 7% custou 5,5 pontos). Melhor escrever a data e o motivo, aceitar uma franquia, ou reduzir a posição. (A2, A3, §3)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 40 min, fora do vídeo)

1. Para uma posição **de exemplo** (o Seu Jorge, ou uma inventada), escreva a frase da §5: "protejo esta posição até tal data, porque…".
2. Na página da B3 de séries históricas (COTAHIST diário) ou no seu home broker, anote os preços das puts de um ETF de índice para três strikes e dois vencimentos, com o número de negócios.
3. Calcule, para cada uma, a franquia, a perda máxima e o custo por ano (A1, A2, A3). Marque as que têm poucos negócios.
4. Compare com duas alternativas de A4 (reduzir a posição e o collar) e escreva o que cada uma entrega e o que custa. Nenhuma compra recomendada: é um exercício de conta.

## Frase-resumo

> **A put de proteção é uma apólice: o strike é a franquia, o vencimento é a vigência e o prêmio, por ano, é o preço. Franquia pequena custa caro; seguro permanente come o retorno. Use com data e motivo.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Put de proteção | opção de venda comprada sobre uma posição que se tem, para fixar um preço mínimo até o vencimento |
| Franquia (do seguro com opção) | a distância do preço de hoje até o strike: a queda que fica com você |
| Perda máxima com put | (preço de hoje − strike + prêmio) × quantidade, até o vencimento |
| Custo por ano | prêmio ÷ preço × 365 ÷ dias até o vencimento |
| Collar (trava de alta e baixa) | comprar uma put e vender uma call acima do preço: chão e teto, com custo baixo ou nulo |
| Trava de baixa (put spread) | comprar uma put e vender outra de strike menor: proteção mais barata, só numa faixa |
| Liquidez da opção | quantos negócios a série teve; poucos negócios = preço pouco confiável |
