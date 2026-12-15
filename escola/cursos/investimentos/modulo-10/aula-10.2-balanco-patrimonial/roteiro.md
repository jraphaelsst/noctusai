# Aula 10.2 — Balanço patrimonial

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 10 · Contabilidade para investidor |
| Duração-alvo | ~9,4 min de narração (≈ 1637 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno lê um balanço patrimonial (ativo, passivo e patrimônio líquido, e a igualdade ativo = passivo + PL), diz em que grupo cada conta mora e por quê (circulante × não circulante; ordem de liquidez), acha num balanço real o caixa (caixa e equivalentes + aplicações) e a dívida bancária (empréstimos, financiamentos e debêntures, no curto e no longo prazo), separa a dívida dos outros passivos (fornecedores, adiantamentos, dividendos a pagar, provisões, arrendamentos) e explica o que o patrimônio líquido é e o que não é. |
| Pré-requisito | Aula 10.1 (competência × caixa; as contas que guardam a diferença, → aula 10.1 A3; o mês da Oficina, → aula 10.1 A1) |
| Fontes (internas, não narradas) | `09-analise-fundamentalista.md` AF2 ("BP… ler cada uma") · **Lei 6.404/1976, arts. 178 e 179** (ativo em "ordem decrescente de grau de liquidez"; passivo em passivo circulante, passivo não circulante e patrimônio líquido; circulante = "disponibilidades, os direitos realizáveis no curso do exercício social subsequente"), https://www.planalto.gov.br/ccivil_03/leis/l6404consol.htm (lido 2026-12-15) · **CVM Dados Abertos, DFP 2025**, https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/dfp_cia_aberta_2025.zip (`dfp_cia_aberta_BPA_con_2025.csv` e `..._BPP_con_2025.csv`; WEG S.A., CD_CVM 005410, consolidado, 31/12/2025 e 31/12/2024, R$ mil; lido 2026-12-15): ativo total 42.645.030; ativo circulante 26.910.845 (caixa e equivalentes 6.296.498; aplicações financeiras 983.367; clientes 7.837.018; estoques 9.911.053); aplicações no longo prazo 14.263; imobilizado 11.511.802 (direito de uso em arrendamento 886.315); intangível 2.784.989 (goodwill 2.017.164); passivo circulante 17.386.401 (fornecedores 2.789.346; empréstimos e financiamentos 3.549.314; dividendos e JCP a pagar 1.759.319; adiantamento de clientes 4.693.390; arrendamentos 221.934); passivo não circulante 6.705.265 (empréstimos e financiamentos 1.041.508; dividendos a pagar 3.464.232; arrendamentos 625.219; provisões 812.188); PL consolidado 18.553.364 (capital 12.504.517; reservas de lucros 2.575.748; outros resultados abrangentes 2.238.637; não controladores 1.136.179); debêntures 0 · exemplo da Oficina: **[exemplo]**, continuação da aula 10.1 A1, contas nossas |
| Caso real | O balanço consolidado da WEG em 31/12/2025 (DFP 2025): R$ 42,6 bilhões de ativos; R$ 7,29 bilhões em caixa e aplicações contra R$ 4,59 bilhões de empréstimos e financiamentos; e um passivo de R$ 24,1 bilhões em que a maior parte não é dívida bancária (adiantamentos de clientes, fornecedores, dividendos a pagar). Caso de estudo, nunca recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita do zero (GRADE: "a escrever"). A dívida líquida aparece só como leitura ("mais caixa que dívida"); o indicador e o múltiplo de EBITDA são da aula 10.8. Valor patrimonial por ação e P/VP ficam para o módulo 12 (só menção). Decisões aplicadas por recomendação (dono avalia): D2, D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma fotografia de uma casa com uma etiqueta "R$ 500.000". Ao lado, um papel "financiamento: R$ 350.000". Embaixo: "quanto é seu de verdade?". A conta aparece: "500.000 − 350.000 = 150.000".

**NARRAÇÃO:**
Uma casa de quinhentos mil reais, com trezentos e cinquenta mil de financiamento. Quanto dela é seu? Cento e cinquenta mil. Você acabou de fazer, de cabeça, um balanço patrimonial. Uma empresa faz a mesma conta, com mais linhas. Esta aula ensina a ler essas linhas.

### 2. O conceito: o que a empresa tem, deve e o que sobra (≈ 1 min 45 s)

**TELA:** um retângulo dividido em dois. À esquerda, "ATIVO: o que a empresa tem e controla". À direita, em cima, "PASSIVO: o que ela deve a terceiros"; embaixo, "PATRIMÔNIO LÍQUIDO: o que sobra para os sócios". A igualdade no rodapé: "Ativo = Passivo + Patrimônio líquido". Uma etiqueta: "uma fotografia, numa data".

**NARRAÇÃO:**
O **balanço patrimonial** é uma fotografia da empresa numa data, em geral trinta e um de dezembro.
De um lado, o **ativo**: tudo o que a empresa tem e controla e que deve gerar dinheiro. Caixa, o que os clientes devem, estoques, máquinas, fábricas, marcas compradas.
Do outro lado, de onde veio o dinheiro para ter tudo isso. Uma parte veio de terceiros: é o **passivo**, o que a empresa deve. Bancos, fornecedores, impostos a pagar, clientes que pagaram adiantado. A outra parte é dos sócios: o dinheiro que eles colocaram e o lucro que deixaram na empresa. É o **patrimônio líquido**, ou PL.
Por isso o balanço sempre fecha: ativo é igual a passivo mais patrimônio líquido. É a conta da casa: o que você tem é igual ao que deve mais o que é seu.
Os dois lados são divididos pelo prazo. **Circulante** é o que vira dinheiro, ou precisa ser pago, até o fim do ano seguinte; na prática, em até doze meses. **Não circulante** é o que fica para depois.

### 3. Exemplo real: o balanço da WEG (≈ 1 min 30 s)

**TELA:** o balanço consolidado da WEG em 31/12/2025, em R$ bilhões. Ativo: "circulante 26,91 · não circulante 15,73 · total 42,65". Passivo: "circulante 17,39 · não circulante 6,71". "Patrimônio líquido 18,55". A soma "17,39 + 6,71 + 18,55 = 42,65" se acende. Dois destaques: "caixa e aplicações: 7,29" e "empréstimos e financiamentos: 4,59". Rodapé: "CVM, Dados Abertos, DFP 2025, lida em 15/12/2026. Caso de estudo".

**NARRAÇÃO:**
De volta à WEG, no fim de 2025, em bilhões de reais.
O ativo soma quarenta e dois vírgula seis. Vinte e seis vírgula nove no circulante: caixa, clientes, estoques. Quinze vírgula sete no não circulante: fábricas, máquinas, marcas.
Do outro lado, dezessete vírgula quatro de passivo circulante, seis vírgula sete de não circulante, e dezoito vírgula seis de patrimônio líquido. Some os três: quarenta e dois vírgula seis. Fecha.
Agora, as duas perguntas que um investidor faz primeiro. Quanto dinheiro a empresa tem? Somando caixa e aplicações, sete bilhões e trezentos milhões. Quanto ela deve a bancos? Somando empréstimos e financiamentos de curto e de longo prazo, quatro bilhões e seiscentos milhões. A WEG tem mais caixa do que dívida bancária. Isso tem nome e um indicador próprio, que você vai calcular mais adiante neste módulo.

### 4. O que você abre mão (≈ 30 s)

**TELA:** a fotografia do balanço com a data em destaque: "31/12". Ao lado, "o que aconteceu no meio do ano não aparece". E uma régua de valores: "a fábrica vale o que custou, menos a depreciação, não o que valeria numa venda".

**NARRAÇÃO:**
O balanço é uma fotografia, e fotografia tem limites. Mostra um dia só: uma empresa pode ter muito caixa em dezembro e pouco em junho. E a maior parte dos ativos está pelo custo, menos a depreciação: uma fábrica antiga pode valer muito mais, ou muito menos, do que diz o balanço. Ele é um ponto de partida, não um preço.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "leia sempre duas datas lado a lado: o balanço traz o ano atual e o anterior".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: nunca leia um balanço sozinho. Ele já traz o ano anterior ao lado. A pergunta boa não é "quanto tem", é "o que mudou, e por quê".

### 6. Aprofundando (≈ 4 min 40 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · a Oficina em dois balanços", "A2 · os grupos e a ordem", "A3 · achar o caixa e a dívida", "A4 · o patrimônio líquido", "A5 · passivo não é só dívida, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: ativo, passivo e patrimônio líquido, a igualdade que sempre fecha, e o circulante de doze meses. Agora, cinco partes: a Oficina da aula anterior em dois balanços, os grupos na ordem da lei, como achar caixa e dívida, o que é o patrimônio líquido, e os passivos que não são dívida, com as crenças erradas.

#### A1 — A Oficina em dois balanços

**TELA:** dois balanços lado a lado, "[exemplo]". "31/12: Caixa 40.000 · Estoque (madeira) 18.000 · Máquina 60.000 = Ativo 118.000 | Fornecedores 18.000 · PL (capital) 100.000 = 118.000". "31/01: Caixa 27.000 · Clientes 30.000 · Estoque 0 · Máquina 59.000 = Ativo 116.000 | Fornecedores 0 · Adiantamento de clientes 10.000 · PL 106.000 (capital 100.000 + lucro 6.000) = 116.000". Setas: "lucro do mês → PL"; "caixa −13.000"; "venda a prazo → clientes"; "adiantamento → passivo".

**NARRAÇÃO:**
Lembra da Oficina? Os sócios colocaram cem mil reais. Em dezembro, ela comprou uma máquina de sessenta mil à vista e madeira de dezoito mil a prazo. No dia trinta e um, o balanço tem: quarenta mil de caixa, dezoito mil de estoque e a máquina de sessenta mil, cento e dezoito mil de ativo. Do outro lado, dezoito mil devidos ao fornecedor e cem mil de patrimônio líquido. Fecha.
Agora, o fim de janeiro, depois do mês que você fez na aula passada. O caixa caiu treze mil: vinte e sete mil. Apareceram trinta mil em clientes, a venda a prazo. O estoque de madeira foi usado. A máquina vale cinquenta e nove mil, depois de um mês de depreciação. Ativo: cento e dezesseis mil.
Do outro lado, o fornecedor foi pago. Surgiram dez mil de adiantamento de clientes, um passivo: a Oficina deve um armário. E o patrimônio líquido subiu para cento e seis mil, porque o lucro de seis mil do mês pertence aos sócios.
Repare: o lucro vai para o patrimônio líquido, e a diferença entre lucro e caixa ficou guardada em clientes e em adiantamentos, exatamente onde a aula anterior disse.

#### A2 — Os grupos e a ordem

**TELA:** o balanço completo em forma de árvore. "Ativo circulante: caixa e equivalentes · aplicações · clientes · estoques · tributos a recuperar". "Ativo não circulante: realizável a longo prazo · investimentos (participações em outras empresas) · imobilizado (fábricas, máquinas) · intangível (marcas, softwares, ágio)". "Passivo circulante · Passivo não circulante · Patrimônio líquido". Uma seta descendo pelo ativo: "do mais líquido para o menos líquido (Lei 6.404, art. 178)".

**NARRAÇÃO:**
A lei das S.A. organiza o balanço numa ordem fixa, e isso ajuda você a achar as coisas.
O ativo vem em ordem de **liquidez**, do que vira dinheiro mais rápido para o mais lento. Primeiro o circulante: caixa e equivalentes, aplicações, clientes, estoques, impostos a recuperar.
Depois o não circulante, em quatro grupos. **Realizável a longo prazo**: o que vai virar dinheiro, mas depois de doze meses. **Investimentos**: participações em outras empresas. **Imobilizado**: fábricas, máquinas, terrenos, veículos. **Intangível**: o que não se pega na mão, como marcas, softwares e o ágio pago na compra de outras empresas.
O passivo segue a mesma ideia de prazo: circulante, o que vence em até doze meses; não circulante, o que vence depois. E, por último, o patrimônio líquido.
Nos arquivos da CVM, cada linha tem um código fixo. O ativo começa com um, o passivo e o PL com dois. Caixa e equivalentes, por exemplo, é sempre um ponto zero um ponto zero um. Você vai usar esses códigos na aula de onde achar os dados.

#### A3 — Achar o caixa e a dívida

**TELA:** o balanço da WEG com quatro linhas destacadas, R$ bilhões. "Caixa e equivalentes (1.01.01): 6,30". "Aplicações financeiras (1.01.02): 0,98; e no longo prazo: 0,01". "Empréstimos e financiamentos, circulante (2.01.04): 3,55". "Empréstimos e financiamentos, não circulante (2.02.01): 1,04". Contas: "caixa e aplicações = 7,29"; "dívida bancária = 4,59"; "debêntures: zero". Uma linha em cinza: "arrendamentos (aluguéis de longo prazo): 0,22 + 0,63 = 0,85, entram ou não? depende da escolha (aula 10.8)".

**NARRAÇÃO:**
Para achar o caixa, some duas coisas. **Caixa e equivalentes**: dinheiro em conta e aplicações que viram dinheiro quase na hora. E **aplicações financeiras**, que podem estar no circulante e no longo prazo. Na WEG: seis vírgula três, mais zero vírgula noventa e oito, mais um pouquinho no longo prazo. Sete bilhões e trezentos milhões.
Para achar a dívida, procure **empréstimos e financiamentos** e **debêntures**, nos dois passivos, o circulante e o não circulante. Debênture é um título de dívida que a empresa vende a investidores; funciona como um empréstimo. Na WEG, não há debêntures, e os empréstimos somam três vírgula cinquenta e cinco no curto prazo e um vírgula zero quatro no longo. Quatro bilhões e seiscentos milhões.
Há um caso de fronteira: os **arrendamentos**, aluguéis longos de fábricas e lojas que, pelas regras atuais, viram um passivo no balanço. Na WEG, oitenta e cinco centésimos de bilhão. Há analistas que somam isso à dívida e outros que não. O importante é saber que existe e dizer qual escolha você fez.

#### A4 — O patrimônio líquido

**TELA:** o PL da WEG, R$ bilhões: "capital social 12,50 · reservas de lucros 2,58 · outros resultados abrangentes 2,24 (quase tudo conversão de moedas das filiais no exterior) · outras contas −0,17 + 0,27 · não controladores 1,14 · total 18,55". Uma etiqueta: "PL ≠ valor de mercado". Outra: "goodwill (ágio) no intangível: 2,02".

**NARRAÇÃO:**
O patrimônio líquido conta a história do dinheiro dos sócios.
O **capital social** é o que os sócios colocaram, ou lucros que a empresa decidiu tratar como capital. As **reservas de lucros** são lucros guardados, ainda não distribuídos. Os **outros resultados abrangentes** juntam ganhos e perdas que ainda não passaram pelo resultado; na WEG, quase tudo é o efeito da variação do câmbio sobre as filiais no exterior.
E há uma linha que confunde: **participação dos não controladores**. A WEG consolida empresas das quais não é dona de cem por cento. A parte dos outros sócios dessas filiais fica aqui. Ela não é do acionista da WEG.
Agora, o mais importante: o patrimônio líquido **não é** quanto a empresa vale. É uma conta pelo custo histórico. Uma marca construída em casa, por exemplo, quase não aparece no balanço. O preço na bolsa pode ser muito maior ou muito menor. A comparação entre os dois é assunto do módulo de valuation.

#### A5 — Passivo não é só dívida, e as crenças erradas

**TELA:** o passivo da WEG (circulante + não circulante = 24,09) partido em fatias, R$ bilhões: "empréstimos 4,59 · adiantamento de clientes 4,69 · dividendos e JCP a pagar 1,76 + 3,46 = 5,22 · fornecedores 2,79 · arrendamentos 0,85 · obrigações sociais e fiscais 1,49 · provisões 0,81 · outros". Depois, três frases que ganham ✗: "ativo grande = empresa rica", "passivo = dívida com banco", "patrimônio líquido = dinheiro em caixa".

**NARRAÇÃO:**
Do passivo de vinte e quatro bilhões da WEG, só quatro vírgula seis são empréstimos. Quatro vírgula sete são adiantamentos de clientes, que a empresa vai pagar entregando produtos, não dinheiro. Cinco vírgula dois são dividendos e juros sobre capital já declarados aos acionistas e ainda não pagos. Há fornecedores, salários e impostos a pagar, e **provisões**: valores que a empresa estima que vai ter de pagar, como processos e garantias de produtos.
Cada um pesa diferente. Dívida bancária cobra juros e tem prazo. Adiantamento é até sinal de demanda. Provisão é uma estimativa.
Agora, as crenças erradas.
"Ativo grande quer dizer empresa rica." Ativo grande com passivo maior ainda deixa o patrimônio líquido pequeno, ou negativo.
"Passivo é dívida com banco." Na WEG, menos de um quinto é.
"O patrimônio líquido é o dinheiro em caixa." Não: o PL é o lado de lá do balanço inteiro. O caixa é uma linha do ativo.

### 7. Com a IA (≈ 1 min 20 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, o básico: montar um balanço simples. Depois, o aprofundamento: achar caixa e dívida num balanço real e separar o passivo.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Monte o balanço de uma loja com: caixa R$ 20.000, estoque R$ 35.000, um carro de R$ 45.000, fornecedores a pagar R$ 15.000, empréstimo de 3 anos de R$ 30.000. Quanto é o PL?" A resposta. Marcas: "ativo 100.000 ✓"; "PL 55.000 ✓"; "empréstimo de 3 anos no circulante ✗". Lista "confira": "1 · a igualdade fecha?"; "2 · cada conta está no prazo certo?"; "3 · o PL é a diferença?".

**NARRAÇÃO:**
Peça à IA um balanço com poucas contas e pergunte o patrimônio líquido.
Confira três pontos. Se a igualdade fecha: ativo igual a passivo mais PL. Se cada conta está no grupo certo, em especial o prazo: um empréstimo de três anos é não circulante, salvo a parte que vence nos próximos doze meses. E se o PL saiu como a diferença, não como um número inventado.

#### IA2 — aprofundando com a IA

**TELA:** três pedidos com "confira". "1 · Com este balanço [cole as linhas do balanço de uma empresa, de um arquivo oficial], some caixa e aplicações e a dívida bancária, dizendo as linhas usadas." Confira: "somou CP e LP ✓; incluiu debêntures ✓; somou fornecedores como dívida ✗; esqueceu as aplicações de longo prazo ✗". "2 · Separe o passivo em dívida bancária, operacional, com acionistas e provisões." Confira: "adiantamento de clientes como operacional ✓; dividendos a pagar com acionistas ✓". "3 · O PL de R$ 18,6 bi quer dizer que a empresa vale isso?" Confira: "não; é custo histórico ✓; tirou não controladores da conta do acionista ✓".

**NARRAÇÃO:**
Três pedidos.
Primeiro, cole as linhas de um balanço oficial e peça caixa e dívida, com as linhas usadas. Confira se ela somou curto e longo prazo, se incluiu debêntures, e se não chamou fornecedor de dívida. Um erro frequente é esquecer as aplicações financeiras do longo prazo.
Segundo, peça para separar o passivo em grupos: dívida com banco, dívida do dia a dia, com acionistas e provisões. Confira onde ela pôs o adiantamento de clientes e os dividendos a pagar.
Terceiro, pergunte se o patrimônio líquido é o valor da empresa. A resposta certa é não, e uma boa resposta lembra que a parte dos não controladores não é do acionista da empresa.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o balanço é a fotografia de um dia. Ativo é o que a empresa tem; passivo, o que deve; patrimônio líquido, o que sobra para os sócios. O caixa está no topo do ativo, a dívida bancária nos empréstimos e debêntures, e passivo não é só dívida.
Na próxima aula, o filme do ano: a demonstração do resultado, da receita até o lucro.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Um balanço tem ativo de R$ 800 milhões, passivo circulante de R$ 250 milhões e passivo não circulante de R$ 330 milhões. Qual o patrimônio líquido? *(→ §2, A1)*
2. Numa empresa, você lê: caixa e equivalentes R$ 120 mi; aplicações (circulante) R$ 40 mi; empréstimos (circulante) R$ 90 mi; debêntures (não circulante) R$ 210 mi; fornecedores R$ 70 mi. Quanto é o caixa, quanto é a dívida bancária, e a empresa tem mais caixa ou mais dívida? *(→ A3, A5)*
3. Um amigo diz: "Essa empresa tem patrimônio líquido de R$ 5 bilhões e vale R$ 2 bilhões na bolsa, então está de graça." O que você responde com o que viu nesta aula? *(→ A4, §4)*

<details><summary>Respostas</summary>

1. PL = 800 − 250 − 330 = **R$ 220 milhões**. (§2, A1)
2. Caixa = 120 + 40 = **R$ 160 mi**. Dívida bancária = 90 + 210 = **R$ 300 mi** (fornecedores não entram). **Mais dívida** que caixa, em R$ 140 mi. (A3, A5)
3. O PL é custo histórico, não valor: os ativos podem valer menos do que diz o balanço (e uma parte do PL pode ser de não controladores). A comparação entre preço e PL tem armadilhas, que o módulo de valuation trata. (A4, §4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Continue a Oficina: em fevereiro, ela entrega o armário adiantado (R$ 10.000), recebe R$ 30.000 do cliente de janeiro e deprecia a máquina em mais R$ 1.000. Monte o balanço de 28/02 e confira se fecha (A1).
2. No balanço da WEG da tela da seção 3, refaça as somas de caixa e aplicações e de dívida bancária (A3).
3. Separe o passivo da WEG em quatro grupos: dívida bancária, dívida do dia a dia, com acionistas e provisões (A5).

## Frase-resumo

> **O balanço é a fotografia de um dia: ativo é o que a empresa tem, passivo o que deve, e o patrimônio líquido o que sobra para os sócios. Caixa no topo do ativo, dívida nos empréstimos e debêntures, e passivo não é só dívida.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Balanço patrimonial | fotografia do que a empresa tem, deve e do que sobra para os sócios, numa data |
| Ativo | o que a empresa tem e controla e que deve gerar dinheiro |
| Passivo | o que a empresa deve a terceiros |
| Patrimônio líquido (PL) | ativo menos passivo: o que pertence aos sócios, pelo valor contábil |
| Circulante | o que vira dinheiro ou vence até o fim do exercício seguinte (na prática, 12 meses) |
| Não circulante | o que vira dinheiro ou vence depois disso |
| Liquidez | a rapidez com que um ativo vira dinheiro |
| Caixa e equivalentes | dinheiro em conta e aplicações que viram dinheiro quase na hora |
| Imobilizado | bens físicos de uso: fábricas, máquinas, terrenos |
| Intangível | bens que não se pegam: marcas, softwares, ágio |
| Ágio (goodwill) | o que se pagou numa aquisição acima do valor dos ativos líquidos da empresa comprada |
| Empréstimos e financiamentos | dívida com bancos e financiadores |
| Debênture | título de dívida que a empresa vende a investidores |
| Arrendamento | aluguel longo que vira passivo no balanço |
| Provisão | valor que a empresa estima ter de pagar (processos, garantias) |
| Capital social | o que os sócios colocaram (ou lucros transformados em capital) |
| Reservas de lucros | lucros guardados e não distribuídos |
| Participação dos não controladores | a parte do PL das filiais que pertence a outros sócios, não ao acionista da empresa |
