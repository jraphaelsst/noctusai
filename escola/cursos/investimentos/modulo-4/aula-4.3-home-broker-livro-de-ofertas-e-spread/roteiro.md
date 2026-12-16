# Aula 4.3 — Home broker, livro de ofertas e spread

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 4 · Como o mercado funciona |
| Duração-alvo | ~9,8 min de narração (≈ 1714 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno lê a tela de cotação do home broker (último preço, variação, máxima, mínima, volume), lê o livro de ofertas (compra e venda, prioridade preço-tempo), calcula o spread de compra e venda em reais e em percentual e o custo de entrar e sair na hora, sabe os horários do pregão (pré-abertura, negociação, call de fechamento) e o tamanho do lote (1 cota no FII; 100 ações no lote-padrão e 1 a 99 no fracionário). |
| Pré-requisito | Aula 4.2 (a corretora leva a ordem à bolsa, → aula 4.2 §2); usa o mercado secundário e o código de negociação (→ aula 4.1 A3) e a conta de percentual (→ aula 1.2 A4) |
| Fontes (internas, não narradas) | Caderno `M6-fii-o-que-e.md` §7, itens "Home broker" ("a tela… onde você digita o código (ex.: MXRF11), a quantidade e o preço"), "Livro de ofertas" ("a lista de quem quer comprar e a que preço, e de quem quer vender e a que preço"), "Spread de compra e venda" ("a diferença entre o menor preço de quem vende e o maior preço de quem compra. Ex.: alguém vende a R$ 20,10 e alguém compra a R$ 20,00 → spread de R$ 0,10, 0,5% do preço. Se você comprar e vender na hora, perde mais ou menos esse spread") e "Quantidade mínima" (lote-padrão de 1 cota; B3, SIGR11, 26/10/2022); banco do caderno, Q26 (spread R$ 9,52 × R$ 9,40) · **CVM, *Guia CVM Como funciona a bolsa*, 1ª ed., out/2020**, https://www.gov.br/investidor/pt-br/educacional/publicacoes-educacionais/guias/guia-cvm-como-funciona-a-bolsa.pdf (lido 2026-12-15): "livro central de ofertas do ativo, ou book de ofertas"; "prioridade preço-tempo"; exemplo com três corretoras (compras a R$ 20,00 e R$ 20,50; vendas a R$ 21,50 (quatro) e R$ 22,00; uma ordem a mercado de compra fecha com a melhor venda); o livro tem "relevante papel informacional, de transparência"; home broker = "sistema automatizado de acesso direto (DMA)", ordens trafegam pela infraestrutura da corretora; riscos de conexão; a **mesa de operações** como contingência; ordens registradas com horário · **B3, "Horários de negociação no mercado de ações"**, https://www.b3.com.br/pt_br/solucoes/plataformas/puma-trading-system/para-participantes-e-traders/horario-de-negociacao/acoes/ (lido 2026-12-15): mercado à vista, fracionário e fundos: cancelamento de ofertas 9h30–9h45; pré-abertura 9h45–10h; negociação 10h–17h55; call de fechamento 17h55–18h; after-market 18h25–18h45 · **B3, notícia de 28/10/2026, "B3 ajusta horários de negociação… acompanhando fim do horário de verão nos EUA"**, https://www.b3.com.br/pt_br/noticias/b3-ajusta-horarios-de-negociacao-de-acoes-e-derivativos-acompanhando-fim-do-horario-de-verao-nos-eua.htm (lido 2026-12-15): a partir de 03/11/2026, negociação regular "das 10h às 17h55, seguida pelo call de fechamento, das 17h55 às 18h"; grade completa no Ofício Circular 050/2026-VNC · de 09/03/2026 até a mudança de novembro, o à vista funcionou das 10h às 16h55 (B3/Bora Investir, notícia de mudança a partir de 9 de março, lida no resumo da busca, 2026-12-15) · **B3, Bora Investir, glossário "Ação fracionada"**, https://borainvestir.b3.com.br/glossario/acao-fracionada/ (lido 2026-12-15): fracionário "de 1 a 99 unidades"; "no mercado tradicional, as ações são negociadas em lotes de 100 unidades"; código com "F" no fim (ex.: "PETR3F") · B3, notícia SIGR11, 26/10/2022 (lote-padrão de uma cota, cotação em R$ por unidade; ver aula 4.1) · tela de cotação e livro do exemplo da aula: valores inventados, marcados [exemplo] |
| Caso real | O exemplo de livro de ofertas do próprio guia da CVM (2020): compras a R$ 20,50 e R$ 20,00, vendas a R$ 21,50 e R$ 22,00; spread de R$ 1,00 (≈ 4,9%), e a ordem a mercado que fecha na melhor venda. E o relógio real do pregão da B3 a partir de 03/11/2026: 10h às 17h55, com call de fechamento até 18h. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Traz do caderno M6 §7 os itens home broker, livro de ofertas, spread (com o exemplo R$ 20,10/R$ 20,00) e quantidade mínima (lote de 1 cota, já corrigido no caderno), e a Q26 do banco do caderno. Resolve a parte "horário de pregão" e "quantidade mínima" da lacuna L2 da GRADE. Tipos de ordem: aula 4.4; liquidez e volume médio: aula 4.5. Formato novo do roteiro (dono, 2026-12-15). Decisões aplicadas por recomendação (dono avalia): D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma tela de cotação com um número grande: "R$ 10,00". Um dedo vai apertar "comprar". A câmera abre e mostra, ao lado, duas colunas que estavam escondidas: "quem compra: R$ 9,96" e "quem vende: R$ 10,04". Legenda: "qual é o preço de verdade?".

**NARRAÇÃO:**
A tela mostra dez reais. Você aperta comprar achando que paga dez. Mas o número grande da tela é o preço do último negócio, que já passou. O preço que você vai pagar agora está numa outra parte da tela, que a maioria das pessoas não olha. Esta aula mostra essa parte.

### 2. O conceito: a tela, o livro e o spread (≈ 1 min 50 s)

**TELA:** o home broker em três áreas. "1 · Boleta: código, quantidade, preço". "2 · Cotação: último preço, variação do dia, máxima, mínima, volume". "3 · Livro de ofertas: à esquerda, COMPRA, do maior preço para o menor; à direita, VENDA, do menor para o maior". Entre as duas primeiras linhas do livro, uma chave: "SPREAD = melhor venda − melhor compra". Um ícone pequeno de telefone: "mesa de operações · contingência". Rodapé: "CVM, Guia Como funciona a bolsa (2020)".

**NARRAÇÃO:**
O **home broker** é a tela da corretora, no site ou no aplicativo, onde você manda ordens à bolsa. A CVM o descreve como um acesso direto ao mercado: a sua ordem passa pelo sistema da corretora e chega ao sistema da B3. Se a internet ou o home broker falharem, a corretora tem a **mesa de operações**: você passa a ordem por escrito ou por voz a um operador. É a contingência.
A tela tem três partes. A **boleta**, onde você digita o código do ativo, a quantidade e o preço. A **cotação**, com o último preço, a variação do dia, a máxima, a mínima e o volume negociado. E o **livro de ofertas**.
O livro é a lista de todas as ordens que estão esperando. De um lado, quem quer **comprar**, e a que preço, do maior para o menor. Do outro, quem quer **vender**, do menor para o maior. Todas as corretoras mandam as ordens para o mesmo livro.
A primeira linha de cada lado é a que importa: a melhor compra, o máximo que alguém aceita pagar agora, e a melhor venda, o mínimo que alguém aceita receber agora. A diferença entre as duas é o **spread de compra e venda**.
E é por isso que o número grande da tela engana. Se você quer comprar agora, paga a melhor venda. Se quer vender agora, recebe a melhor compra. O último preço é só a memória do último negócio.

### 3. Exemplo real: o livro do guia da CVM (≈ 1 min 25 s)

**TELA:** o livro do exemplo da CVM, com um ativo "A" e uma unidade por ordem. Compra: "R$ 20,50 (corretora 1)", "R$ 20,00 (corretora 1)". Venda: "R$ 21,50 (corretora 2) × 4", "R$ 22,00 (corretora 1)". Chave do spread: "R$ 21,50 − R$ 20,50 = R$ 1,00 · 1,00 ÷ 20,50 ≈ 4,9%". Depois, entra "ordem a mercado de compra (corretora 3)", que fecha com a primeira venda de R$ 21,50 e some do livro. Rodapé: "exemplo do Guia CVM Como funciona a bolsa (2020)".

**NARRAÇÃO:**
A própria CVM usa um exemplo no guia dela, com um ativo qualquer e uma unidade por ordem.
Três corretoras mandam ordens. Do lado da compra, ficam duas: uma a vinte e cinquenta e outra a vinte reais. Do lado da venda, quatro ordens a vinte e um e cinquenta e uma a vinte e dois.
A melhor compra é vinte e cinquenta. A melhor venda é vinte e um e cinquenta. O spread é um real, que dá cerca de quatro vírgula nove por cento sobre a melhor compra. Um spread largo, de propósito, para o exemplo ficar visível.
Agora chega uma ordem de compra sem preço, a mercado. Ela fecha na hora com a melhor venda, a vinte e um e cinquenta, e sai do livro. Quem comprou pagou vinte e um e cinquenta, não vinte e cinquenta.
Repare em mais uma coisa: as quatro ordens a vinte e um e cinquenta entraram na ordem em que chegaram. Com o mesmo preço, quem chegou primeiro é atendido primeiro. A CVM chama isso de **prioridade preço-tempo**.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. "Entrar e sair na hora: você paga o spread (compra na venda, vende na compra)". "Esperar no livro: pode não sair negócio". Um cálculo pequeno: "spread de 0,5% → comprar e vender em seguida custa ≈ 0,5% (fora os custos)".

**NARRAÇÃO:**
Pressa tem preço. Quem compra e vende na hora paga o spread: compra pelo preço de quem vende e vende pelo preço de quem compra. Com um spread de meio por cento, entrar e sair em seguida custa cerca de meio por cento, antes dos custos da corretora e da bolsa. Quem não quer pagar o spread pode esperar no livro, mas aí aceita que o negócio talvez não saia.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "antes de comprar, olhe o livro, não o número grande".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: antes de qualquer compra, abra o livro de ofertas e olhe a primeira linha de cada lado. O número grande da tela é passado; o livro é o presente.

### 6. Aprofundando (≈ 4 min 45 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · ler a tela de cotação", "A2 · ler o livro: profundidade e prioridade", "A3 · as contas do spread", "A4 · o relógio do pregão", "A5 · o lote, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: o home broker tem boleta, cotação e livro; quem compra na hora paga a melhor venda, quem vende na hora recebe a melhor compra; a diferença é o spread. Agora, cinco partes: a tela de cotação campo por campo, o livro em profundidade, as contas do spread, o relógio do pregão, e o tamanho do lote com as crenças erradas.

#### A1 — Ler a tela de cotação

**TELA:** uma tela de cotação marcada "[exemplo]" para um fundo imobiliário "XXXX11": "último: R$ 10,00 · var.: −0,50% · abertura: R$ 10,05 · máx.: R$ 10,08 · mín.: R$ 9,95 · fechamento anterior: R$ 10,05 · negócios: 3.120 · quantidade: 410.000 · volume: R$ 4,1 milhões". Cada campo ganha uma etiqueta: "variação: contra o fechamento do dia anterior"; "volume = soma dos valores negociados no dia".

**NARRAÇÃO:**
Campo por campo, numa tela inventada.
**Último**: o preço do último negócio, dez reais.
**Variação**: quanto o último preço está acima ou abaixo do **fechamento do dia anterior**. Aqui, menos meio por cento, porque ontem fechou a dez e cinco centavos.
**Abertura**, **máxima** e **mínima**: o primeiro preço do dia, o mais alto e o mais baixo até agora.
**Negócios**: quantas vezes houve uma troca hoje. **Quantidade**: quantas cotas trocaram de mão. **Volume**: a soma do dinheiro negociado, aqui quatro milhões e cem mil reais.
Os três últimos dizem quanto aquele ativo está sendo negociado. Eles são a matéria-prima da aula de liquidez, mais adiante neste módulo.

#### A2 — Ler o livro: profundidade e prioridade

**TELA:** um livro com cinco linhas de cada lado, marcado "[exemplo]", com preço, quantidade e corretora. Compra: "9,96 · 800", "9,95 · 1.500", "9,94 · 2.000", "9,90 · 5.000", "9,85 · 3.000". Venda: "10,04 · 300", "10,05 · 1.200", "10,06 · 900", "10,10 · 4.000", "10,20 · 2.500". Uma régua lateral: "profundidade: quanto existe em cada nível de preço". Uma seta: "mesmo preço → quem chegou primeiro (prioridade preço-tempo)".

**NARRAÇÃO:**
O livro mostra mais que a primeira linha. Cada linha tem um preço, uma quantidade e, em muitas telas, a corretora que enviou a ordem.
Olhe as quantidades. Na melhor venda, a dez e quatro centavos, há só trezentas cotas. Quem quiser comprar mil cotas na hora vai esgotar essa linha e seguir para as de cima: dez e cinco, dez e seis. Isso é a **profundidade** do livro: quanto existe à venda, ou à compra, em cada nível de preço. Um livro raso, com pouca quantidade perto do preço, é um aviso. A próxima aula mostra a conta de uma compra que sobe o livro.
E a ordem da fila: primeiro o melhor preço; no mesmo preço, quem chegou antes. Se você põe uma ordem de compra a nove e noventa e seis, igual à melhor compra que já estava lá, fica atrás dela.

#### A3 — As contas do spread

**TELA:** a fórmula: "spread (R$) = melhor venda − melhor compra"; "spread (%) = spread ÷ preço de referência". Três exemplos: "caderno: R$ 20,10 − R$ 20,00 = R$ 0,10 → 0,5%"; "livro do A2: R$ 10,04 − R$ 9,96 = R$ 0,08 → 0,08 ÷ 9,96 ≈ 0,8%"; "guia da CVM: R$ 1,00 → ≈ 4,9%". Depois: "custo de comprar e vender em seguida ≈ quantidade × spread: 500 cotas × R$ 0,08 = R$ 40 (fora custos)". Uma nota: "a referência pode ser a melhor compra ou o ponto médio; diga qual usou".

**NARRAÇÃO:**
A conta do spread tem duas formas.
Em reais: melhor venda menos melhor compra. Em percentual: esse valor dividido por um preço de referência. Neste curso, usamos a melhor compra como referência; há quem use o ponto médio entre as duas. O importante é dizer qual usou e comparar sempre do mesmo jeito.
Três exemplos. Alguém vende a vinte e dez e alguém compra a vinte: spread de dez centavos, meio por cento. No livro da parte anterior, dez e quatro contra nove e noventa e seis: oito centavos, cerca de zero vírgula oito por cento. No exemplo da CVM, um real, quase cinco por cento.
E o custo da pressa. Se você comprar quinhentas cotas na hora e vender logo depois, com o livro parado, perde mais ou menos quinhentas vezes oito centavos: quarenta reais, antes dos custos da corretora e da bolsa, que têm aula própria. Spread em percentual pequeno é o que se espera de um ativo muito negociado.

#### A4 — O relógio do pregão

**TELA:** um relógio do dia, "mercado à vista, fracionário e fundos, a partir de 03/11/2026": "9h30–9h45 · cancelamento de ofertas"; "9h45–10h · pré-abertura (leilão: ordens entram, negócios não fecham)"; "10h–17h55 · negociação"; "17h55–18h · call de fechamento (leilão)"; "18h25–18h45 · after-market". Uma nota: "o horário muda com o horário de verão dos EUA: de 09/03/2026 a novembro, a negociação ia até 16h55". Rodapé: "B3, página de horários e notícia de 28/10/2026; conferir sempre no site da B3".

**NARRAÇÃO:**
A bolsa tem relógio, e ele muda ao longo do ano.
Desde três de novembro de 2026, no mercado à vista, que inclui ações e fundos, o dia é assim. Às nove e quarenta e cinco começa a **pré-abertura**: as ordens entram no livro, mas nenhum negócio fecha; é um leilão que define o preço de abertura. Às dez começa a **negociação**, que vai até as cinco e cinquenta e cinco da tarde. Das cinco e cinquenta e cinco às seis, o **call de fechamento**, outro leilão, que define o preço de fechamento. Depois há uma sessão curta, o after-market, com regras próprias.
Esse horário não é fixo. A B3 acompanha o horário de verão dos Estados Unidos: de março a novembro de 2026, a negociação terminava às quatro e cinquenta e cinco. Por isso, antes de planejar uma ordem perto do fim do dia, confira o horário no site da B3.
Fora do pregão, você pode deixar ordens programadas, conforme a corretora permitir, mas nenhum negócio fecha.

#### A5 — O lote, e as crenças erradas

**TELA:** dois cartões. "FII: lote-padrão de 1 cota; preço em R$ por cota (B3, SIGR11)". "Ações: lote-padrão de 100; 1 a 99 no fracionário, com 'F' no código (ex.: PETR3F); depois da compra, a posição aparece sem o F". Depois, quatro frases que ganham ✗: "o preço da tela é o que vou pagar", "variação negativa = o ativo está ruim", "spread não é custo, porque não aparece na nota", "o livro só mostra a primeira linha".

**NARRAÇÃO:**
Quanto se compra de cada vez? Nos fundos imobiliários, o **lote-padrão** é de uma cota, com preço em reais por cota. A B3 disse isso ao listar o fundo do caso da aula anterior. Confira no home broker do fundo que você quer.
Nas ações, o lote-padrão é de cem. Quem quer menos usa o mercado **fracionário**, de uma a noventa e nove ações, com um F no fim do código. Depois da compra, a posição aparece sem o F.
E as crenças erradas.
"O preço da tela é o que vou pagar." É o do último negócio. Você paga a melhor venda.
"Variação negativa quer dizer que o ativo está ruim." Quer dizer que o último preço está abaixo do fechamento de ontem. Não diz nada sozinha sobre a qualidade.
"Spread não é custo, porque não aparece na nota." Não aparece como taxa, mas sai do seu bolso na diferença de preço.
"O livro só tem a primeira linha." As linhas de baixo dizem quanto você consegue comprar ou vender sem mexer no preço.

### 7. Com a IA (≈ 1 min 25 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: pedir a leitura de um livro de ofertas. Depois, o aprofundamento: profundidade, horário e lote, onde a IA mais tropeça.

#### IA1 — o básico com a IA

**TELA:** o aluno cola as cinco primeiras linhas do livro (texto ou print, sem dados pessoais) e pede: "Qual a melhor compra, a melhor venda e o spread em R$ e em %? Se eu comprar agora, a que preço?". A resposta aparece. Marcas: "inverteu os lados (melhor compra = 10,04)" ✗; "spread 0,08 ✓"; "% sobre qual preço?" ?. Lista "confira": "1 · melhor compra é o MAIOR preço de compra; melhor venda é o MENOR de venda"; "2 · ela disse a referência do %?"; "3 · comprar agora = pagar a melhor venda".

**NARRAÇÃO:**
Cole o livro, sem dado seu, e peça a melhor compra, a melhor venda, o spread e o preço de uma compra agora.
Confira três pontos. Se ela não inverteu os lados: a melhor compra é o maior preço de quem compra, e a melhor venda, o menor preço de quem vende. Esse é o erro mais comum quando a imagem é lida mal. Se disse sobre qual preço calculou o percentual. E se respondeu que comprar agora custa a melhor venda, não o último preço.

#### IA2 — aprofundando com a IA

**TELA:** três pedidos com "confira". "1 · Com este livro, quanto pago em média por 1.000 cotas compradas agora?" Confira: "esgota as 300 a 10,04 e segue para 10,05 ✓; 'R$ 10.040' ✗ (supôs tudo na primeira linha)". "2 · Até que horas posso negociar FII hoje na B3?" Confira: "10h–17h55 desde 03/11/2026 ✓; '17h' ou '18h' sem ressalva ✗; pedir a fonte e conferir no site da B3". "3 · Qual o lote mínimo para comprar este FII? E esta ação?" Confira: "FII: 1 cota ✓; ação: 100 no lote-padrão ou 1–99 no fracionário ✓; 'FII só em lotes de 10' ✗".

**NARRAÇÃO:**
Três pedidos do aprofundamento.
Primeiro, a profundidade. Peça o preço médio de uma compra de mil cotas com o livro que você colou. A conta certa esgota as trezentas cotas da primeira linha e segue para as de cima. Se a IA multiplicar mil pelo primeiro preço, ela ignorou a profundidade. Você mesmo vai fazer essa conta na próxima aula.
Segundo, o horário. Pergunte até que horas se negocia hoje. Muitas respostas trazem um horário antigo, porque a B3 muda o relógio ao longo do ano. Peça a fonte e confira no site da B3.
Terceiro, o lote. Confira: uma cota no fundo imobiliário; cem no lote-padrão das ações, ou de uma a noventa e nove no fracionário. Em regra de mercado, desconfie de número sem fonte e sem data.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o número grande da tela é o último negócio; quem compra agora paga a melhor venda, quem vende agora recebe a melhor compra, e a diferença é o spread. O livro mostra também quanto existe em cada preço, e a bolsa tem horário.
Na próxima aula, as duas formas de mandar a ordem: a mercado e limitada, e o risco de cada uma.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. O livro mostra melhor compra a R$ 54,20 e melhor venda a R$ 54,60; o último preço é R$ 54,50. Se você comprar 20 cotas agora e vender logo em seguida, mais ou menos quanto perde (fora custos)? *(→ §2, A3)*
2. A tela diz "variação: +2,1%". Em relação a quê? Isso quer dizer que o ativo é bom? *(→ A1, A5)*
3. Você quer comprar 12 ações de uma empresa cujo lote-padrão é 100. Qual código você usa e onde? *(→ A5)*

<details><summary>Respostas</summary>

1. Compra a R$ 54,60 e vende a R$ 54,20: perde 20 × 0,40 = **R$ 8** (spread de 0,40 ÷ 54,20 ≈ 0,74%). O último preço não entra na conta. (§2, A3)
2. Em relação ao fechamento do dia anterior. Não: variação diz só como o preço se moveu, não a qualidade. (A1, A5)
3. O código com F no fim, no mercado fracionário (1 a 99 ações). (A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Abra o home broker da sua corretora (ou uma tela de cotação pública) num fundo imobiliário à sua escolha, durante o pregão. Anote último preço, variação, máxima, mínima e volume (A1).
2. No livro do mesmo fundo, anote a melhor compra, a melhor venda e a quantidade de cada uma. Calcule o spread em R$ e em % sobre a melhor compra (§2, A3).
3. Some as quantidades das três primeiras linhas de venda e diga quantas cotas você compraria sem passar do terceiro preço (A2).
4. Escreva o horário de negociação de hoje, conferido no site da B3 (A4). Não envie nenhuma ordem.

## Frase-resumo

> **O número grande da tela é o último negócio; agora, você compra pela melhor venda e vende pela melhor compra, e a diferença é o spread, um custo que não aparece na nota.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Home broker | a tela da corretora, no site ou app, para mandar ordens à bolsa |
| Boleta | o formulário da ordem: código, quantidade, preço |
| Último preço | o preço do último negócio fechado |
| Variação do dia | diferença entre o último preço e o fechamento do dia anterior |
| Volume | soma do valor negociado no dia, em reais |
| Livro de ofertas | a lista das ordens de compra e de venda que estão esperando |
| Melhor compra / melhor venda | o maior preço que alguém paga agora / o menor que alguém aceita agora |
| Spread de compra e venda | melhor venda menos melhor compra |
| Prioridade preço-tempo | no livro, primeiro o melhor preço; no mesmo preço, quem chegou antes |
| Profundidade | quanto existe à compra ou à venda em cada nível de preço |
| Pré-abertura / call de fechamento | leilões que definem o preço de abertura e o de fechamento |
| Lote-padrão | a quantidade mínima de negociação: 1 cota no FII; 100 ações |
| Mercado fracionário | onde se negociam de 1 a 99 ações, com F no código |
