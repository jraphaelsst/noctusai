# Aula 4.4 — Ordem a mercado × limitada

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 4 · Como o mercado funciona |
| Duração-alvo | ~9,1 min de narração (≈ 1590 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno diferencia ordem a mercado (só quantidade, executa na hora, pelo que houver no livro) de ordem limitada (preço igual ou melhor que o dado, pode não executar ou executar em parte), calcula o preço médio de uma ordem a mercado que "sobe o livro", escolhe o tipo de ordem pelo ativo e pela pressa, lê a validade da ordem (dia, até a data, até cancelar, tudo ou nada, execute ou cancele) e sabe o que a ordem stop faz e o que ela não garante. |
| Pré-requisito | Aula 4.3 (livro de ofertas, melhor compra e venda, profundidade, → aula 4.3 §2, A2; leilões de abertura e fechamento, → aula 4.3 A4) |
| Fontes (internas, não narradas) | Caderno `M6-fii-o-que-e.md` §7, item "Dois tipos de ordem" ("a mercado: compra pelo melhor preço que estiver no livro naquela hora. Rápida, mas em fundo de pouca liquidez pode sair cara; limitada: você diz o preço máximo que aceita pagar. Pode não ser executada, mas você não paga mais do que quer") e Q27 do banco do caderno (300 cotas, pouco negócio, spread largo → limitada) · **CVM, *Guia CVM Como funciona a bolsa*, 1ª ed., out/2020**, https://www.gov.br/investidor/pt-br/educacional/publicacoes-educacionais/guias/guia-cvm-como-funciona-a-bolsa.pdf (lido 2026-12-15): ordem = "instrução dada por um cliente ao seu intermediário"; **a mercado**: "especifica somente a quantidade… sem que seja fixado o preço, devendo ser executada a partir do instante em que for recebida"; **limitada**: "executada por preço igual ou melhor do que o especificado… preço maior ou igual, no caso de venda a limite, ou preço menor ou igual, no caso de compra a limite"; **casada**; **stop**: "especifica o preço a partir do qual a ordem deverá ser executada"; stop de venda "a partir do momento em que, no caso de baixa de preço, ocorra um negócio a preço igual ou inferior ao preço especificado, o que disparará a criação da ordem de venda"; **validade**: para o dia, até a data especificada (VAD), até cancelar (VAC), tudo ou nada (TON), execute ou cancele (EOC); exemplo do livro com ordem a mercado que fecha na melhor venda; confirmações de aceitação, execução e cancelamento no home broker · livro de ofertas do exemplo (aula 4.3 A2) e contas de preço médio: **[exemplo]**, números inventados · "stop não garante o preço de execução" e "ordem a mercado no leilão de abertura pode sair longe do último preço": **[análise]** a partir das definições da CVM (o stop só dispara uma ordem; no leilão o preço só se define no fim) |
| Caso real | Nenhum caso público de execução ruim foi usado (lacuna registrada). A aula se apoia nas definições oficiais da CVM e num livro de ofertas de exemplo (o mesmo da aula 4.3 A2): mil cotas a mercado saem a R$ 10,047 em média, R$ 0,007 por cota acima de quem usou uma limitada a R$ 10,04 e esperou. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Traz do caderno M6 §7 o item "Dois tipos de ordem" e a Q27 do banco do caderno. Acrescenta, da CVM, ordem stop, ordem casada e a validade. O exercício do módulo (simular uma ordem limitada e conferir na área do investidor) começa aqui (montar a ordem, sem enviar) e termina na aula 4.7. Formato novo do roteiro (dono, 2026-12-15). Decisões aplicadas por recomendação (dono avalia): D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma boleta de compra com o campo "tipo de ordem" aberto: "a mercado" e "limitada". O cursor fica entre os dois. Legenda: "o botão que quase ninguém lê".

**NARRAÇÃO:**
Na hora de comprar, a boleta pergunta o tipo de ordem. Quase todo mundo escolhe o primeiro que aparece. Mas essa escolha decide uma coisa importante: quem manda no preço, você ou o livro. Esta aula mostra as duas opções e o risco de cada uma.

### 2. O conceito: quem manda no preço (≈ 1 min 45 s)

**TELA:** duas boletas. "A MERCADO · você diz só a quantidade · executa na hora, pelo que estiver no livro". "LIMITADA · você diz a quantidade e o preço-limite · executa só a esse preço ou melhor: compra a R$ X ou menos; venda a R$ X ou mais". Debaixo de cada uma, o risco: "a mercado: preço incerto" e "limitada: execução incerta". Rodapé: "CVM, Guia Como funciona a bolsa (2020)".

**NARRAÇÃO:**
Uma **ordem** é a instrução que você dá à corretora para comprar ou vender. A CVM descreve dois tipos principais.
Na **ordem a mercado**, você diz só a quantidade. Não diz preço. A ordem é executada na hora, contra o que estiver no livro. Se você compra, leva as melhores ofertas de venda; se vende, entrega às melhores ofertas de compra.
Na **ordem limitada**, você diz a quantidade e um **preço-limite**. A ordem só é executada a esse preço ou melhor. Numa compra, melhor quer dizer igual ou mais barato. Numa venda, igual ou mais caro.
A diferença cabe numa frase. Na ordem a mercado, a execução é certa e o preço é incerto. Na limitada, o preço é certo e a execução é incerta: pode não sair negócio, ou sair só uma parte.
Nenhuma das duas é sempre a melhor. A escolha depende do livro, que você aprendeu a ler na aula anterior, e da sua pressa.

### 3. Exemplo: a mesma compra, duas ordens (≈ 1 min 30 s)

**TELA:** o livro de venda da aula anterior, marcado "[exemplo]": "10,04 · 300", "10,05 · 1.200", "10,06 · 900", "10,10 · 4.000". Duas pessoas querem 1.000 cotas. Pessoa 1, "a mercado": a ordem leva 300 a 10,04 e 700 a 10,05; "total R$ 10.047 · preço médio R$ 10,047". Pessoa 2, "limitada a R$ 10,04": leva as 300 que existem a 10,04; "700 ficam no livro, esperando, do lado da compra". Mais tarde, alguém vende 700 a 10,04: a ordem completa. Uma terceira cena: "ninguém vende a 10,04 até o fim do dia → a ordem do dia expira com 300 compradas".

**NARRAÇÃO:**
Um exemplo com o livro da aula anterior. Na venda, há trezentas cotas a dez e quatro centavos e mil e duzentas a dez e cinco.
A primeira pessoa quer mil cotas e manda uma ordem a mercado. A ordem leva as trezentas a dez e quatro e as setecentas seguintes a dez e cinco. Total de dez mil e quarenta e sete reais. Preço médio de dez reais e quatro centavos e sete décimos.
A segunda pessoa quer as mesmas mil cotas, mas manda uma ordem limitada a dez e quatro. Ela leva as trezentas que existem a esse preço. As outras setecentas ficam no livro, do lado da compra, esperando alguém que aceite vender a dez e quatro. Se aparecer, a ordem completa. Se não aparecer até o fim do dia, ela termina com trezentas cotas.
Neste livro, com bastante quantidade perto do preço, a diferença foi pequena: sete reais em dez mil. Num livro raso, de um ativo pouco negociado, a mesma ordem a mercado pode subir vários degraus, e a diferença fica grande. É o que a próxima parte da aula mede.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança com "certeza de executar" num prato e "certeza de preço" no outro. Embaixo: "a mercado: abre mão do preço"; "limitada: abre mão da garantia de executar".

**NARRAÇÃO:**
Você sempre abre mão de uma certeza. Com a ordem a mercado, abre mão de saber o preço: leva o que o livro tiver. Com a limitada, abre mão de saber se vai comprar: o preço é o seu, mas o negócio pode não sair. Quem não tem pressa costuma preferir a segunda. Quem precisa sair já paga pela primeira.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "ativo pouco negociado ou livro raso → limitada. Sempre.".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: em ativo pouco negociado, ou com o livro raso perto do preço, use ordem limitada. A rapidez da ordem a mercado sai cara exatamente onde há pouca gente do outro lado.

### 6. Aprofundando (≈ 4 min 35 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · a conta de subir o livro", "A2 · a limitada por dentro", "A3 · a validade da ordem", "A4 · a ordem stop, e o que ela não garante", "A5 · escolher a ordem, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: a ordem a mercado garante a execução e não o preço; a limitada garante o preço e não a execução. Agora, cinco partes: a conta de uma ordem que sobe o livro, a limitada por dentro, a validade, a ordem stop, e como escolher, com as crenças erradas.

#### A1 — A conta de subir o livro

**TELA:** um livro raso, "[exemplo]", de um fundo pouco negociado. Venda: "R$ 82,10 · 40", "R$ 82,50 · 60", "R$ 83,40 · 100", "R$ 85,00 · 200". Compra a mercado de 200 cotas: "40 × 82,10 = 3.284"; "60 × 82,50 = 4.950"; "100 × 83,40 = 8.340"; "total 16.574 → preço médio 16.574 ÷ 200 = R$ 82,87". Comparação: "melhor venda 82,10 → pagou 0,77 a mais por cota ≈ 0,94%". Fórmula: "preço médio da execução = soma (quantidade × preço) ÷ quantidade total".

**NARRAÇÃO:**
Quando uma ordem a mercado é maior que a primeira linha do livro, ela "sobe o livro": esgota um preço e passa ao seguinte. A conta do preço médio da execução é uma média ponderada.
Um exemplo inventado, de um fundo pouco negociado. Na venda, há quarenta cotas a oitenta e dois e dez, sessenta a oitenta e dois e cinquenta, cem a oitenta e três e quarenta.
Uma ordem a mercado de duzentas cotas leva tudo isso. Quarenta vezes oitenta e dois e dez dá três mil duzentos e oitenta e quatro. Sessenta vezes oitenta e dois e cinquenta, quatro mil novecentos e cinquenta. Cem vezes oitenta e três e quarenta, oito mil trezentos e quarenta. Total: dezesseis mil quinhentos e setenta e quatro reais. Dividido por duzentas cotas: oitenta e dois e oitenta e sete por cota.
A melhor venda era oitenta e dois e dez. Você pagou setenta e sete centavos a mais por cota, quase um por cento, só por ter pressa num livro raso. Antes de mandar uma ordem a mercado, faça essa conta com o livro aberto.

#### A2 — A limitada por dentro

**TELA:** três desfechos de uma compra limitada a R$ 50,00 de 500 cotas. "1 · executa toda: havia 500 ou mais à venda a R$ 50,00 ou menos". "2 · executa em parte: 200 compradas, 300 esperando no livro". "3 · não executa: ninguém vende a R$ 50,00 ou menos; a ordem fica no livro até a validade". Um quarto caso, em destaque: "limite acima da melhor venda: compra limitada a R$ 50,20 com a melhor venda a R$ 50,05 → executa na hora a R$ 50,05 (igual ou melhor)". Um alerta: "confira no home broker: aceita, executada, parcialmente executada, cancelada".

**NARRAÇÃO:**
Uma ordem limitada tem três desfechos possíveis. Executa toda, se houver quantidade suficiente ao seu preço ou melhor. Executa em parte, e o resto fica esperando no livro. Ou não executa, e fica no livro até o prazo de validade.
Um detalhe que surpreende: se você põe uma compra limitada **acima** da melhor venda, ela executa na hora, pela melhor venda, que é um preço melhor que o seu limite. A regra é "igual ou melhor". Por isso, a limitada também serve para comprar rápido, com um teto de proteção: você aceita subir o livro até certo ponto, e não além.
E acompanhe a ordem. O home broker mostra se ela foi aceita, executada, parcialmente executada ou cancelada. Ordem enviada não é negócio feito. Só a execução é.

#### A3 — A validade da ordem

**TELA:** cinco etiquetas de validade. "Do dia: vale só no dia em que foi enviada". "Até a data (VAD): vale até a data que você escolher". "Até cancelar (VAC): vale até você cancelar". "Tudo ou nada (TON): só executa se for inteira, na hora; senão, é cancelada". "Execute ou cancele (EOC): executa na hora o que puder e cancela o resto". Rodapé: "CVM, Guia Como funciona a bolsa (2020); os nomes na tela variam entre corretoras".

**NARRAÇÃO:**
Toda ordem tem um prazo de validade, e a CVM lista os principais.
**Do dia**: vale só no dia do envio. É a mais comum.
**Até a data**: vale até uma data que você escolhe.
**Até cancelar**: fica valendo até você cancelar. Cuidado com ela: uma ordem esquecida pode executar semanas depois, num momento que já não faz sentido para você.
**Tudo ou nada**: só executa se for inteira, na hora; se não der, é cancelada.
**Execute ou cancele**: executa na hora o que for possível e cancela o resto.
As corretoras usam nomes um pouco diferentes na tela. Leia o campo antes de enviar. Na dúvida, prefira a ordem do dia e mande de novo amanhã, se for o caso.

#### A4 — A ordem stop, e o que ela não garante

**TELA:** um gráfico de preço caindo, "[exemplo]": compra a R$ 20,00; "stop de venda a R$ 18,00". O preço toca R$ 18,00 → "dispara uma ordem de venda". Dois finais: "1 · queda gradual: vende perto de R$ 18,00"; "2 · queda brusca, da noite para o dia: abre a R$ 16,40 → a venda sai perto de R$ 16,40". Etiqueta: "stop = gatilho, não garantia de preço [análise]". Do outro lado, "stop de compra (start): dispara a compra quando o preço sobe até o valor dado". Um cartão menor: "ordem casada: uma compra e uma venda que só executam juntas".

**NARRAÇÃO:**
Existe um terceiro tipo, a **ordem stop**. Ela tem um preço de disparo. Numa stop de venda, quando sai um negócio igual ou abaixo do preço que você deu, a corretora cria uma ordem de venda. Muita gente usa para limitar uma perda: "se cair a dezoito, vende".
O ponto importante, raciocínio nosso a partir da definição da CVM: a stop é um **gatilho**, não uma garantia de preço. Se a queda for gradual, você vende perto de dezoito. Se o preço abrir, num dia ruim, já a dezesseis e quarenta, o gatilho dispara ali, e a venda sai perto de dezesseis e quarenta. Quem achava que tinha um piso de dezoito descobre que tinha só um alarme.
Há também a stop de compra, que dispara uma compra quando o preço sobe até certo ponto, e a ordem casada, uma compra e uma venda que só executam juntas. Elas aparecem pouco na vida de quem compra fundos para renda; o importante é reconhecer o nome.

#### A5 — Escolher a ordem, e as crenças erradas

**TELA:** um fluxo de decisão. "Ativo muito negociado, spread pequeno, livro fundo, e pressa? → a mercado é aceitável (ou limitada acima da melhor venda, como teto)". "Pouco negociado, spread largo ou livro raso? → limitada". "Leilão de abertura ou de fechamento? → o preço só se define no fim do leilão: prefira limitada [análise]". Depois, quatro frases que ganham ✗: "a mercado é melhor porque é rápida", "limitada garante a compra", "stop garante o preço", "ordem enviada = comprei".

**NARRAÇÃO:**
Como escolher, juntando tudo.
Se o ativo é muito negociado, com spread pequeno e livro fundo, e você tem pressa, a ordem a mercado custa pouco a mais. Mesmo assim, uma limitada um pouco acima da melhor venda faz o mesmo serviço com um teto.
Se o ativo é pouco negociado, com spread largo ou livro raso, use limitada.
E nos leilões de abertura e de fechamento, que você viu na aula anterior, o preço só se define no fim do leilão. Uma ordem a mercado ali entra sem saber o preço. Prefira a limitada, raciocínio nosso.
As crenças erradas.
"A mercado é melhor porque é rápida." Rapidez num livro raso custa quase um por cento, como na conta da primeira parte.
"A limitada garante a compra." Garante o preço; a compra pode não sair.
"A stop garante o preço." É um gatilho; numa queda brusca, vende bem abaixo.
"Mandei a ordem, então comprei." Só depois da execução.

### 7. Com a IA (≈ 1 min 20 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: pedir ajuda para escolher o tipo de ordem. Depois, o aprofundamento: a conta de subir o livro, a validade e a stop.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Quero comprar 400 cotas de um FII. O livro de venda está assim [cole as linhas]. A mercado ou limitada? Por quê?". A resposta aparece. Marcas: "olhou a quantidade da primeira linha ✓"; "recomendou a mercado 'porque é mais rápida' sem olhar o livro" ✗; "explicou o risco de cada uma ✓". Lista "confira": "1 · ela usou o livro que você deu?"; "2 · disse o risco das duas (preço × execução)?"; "3 · deu um preço-limite com motivo?".

**NARRAÇÃO:**
Cole o livro e peça ajuda para escolher entre a mercado e limitada, com o porquê.
Confira três pontos. Se ela usou o livro que você deu, e não uma regra genérica. Se explicou o risco das duas: preço incerto numa, execução incerta na outra. E, se sugeriu uma limitada, se deu um preço-limite com motivo. Resposta do tipo "a mercado é mais prática" sem olhar o livro não serve.

#### IA2 — aprofundando com a IA

**TELA:** três pedidos com "confira". "1 · Calcule o preço médio de 400 cotas a mercado com este livro, linha a linha." Confira: "média ponderada, linha por linha ✓; 'média simples dos preços' ✗ (ignora as quantidades)". "2 · Quero que a ordem fique valendo só hoje. Qual validade escolho?" Confira: "do dia ✓; 'até cancelar' ✗". "3 · Coloquei stop de venda a R$ 18. Qual o pior preço que posso receber?" Confira: "não há piso: em queda brusca, vende abaixo de R$ 18 ✓; 'no máximo R$ 18' ✗".

**NARRAÇÃO:**
Três pedidos do aprofundamento.
Primeiro, a conta de subir o livro. Peça o preço médio de quatrocentas cotas a mercado, linha a linha, e confira se foi média ponderada pelas quantidades. Um erro comum é tirar a média simples dos preços, como se cada linha tivesse o mesmo peso.
Segundo, a validade. Diga o que quer, por exemplo "só hoje", e confira se ela indicou a ordem do dia, e não "até cancelar".
Terceiro, a stop. Pergunte qual o pior preço que você pode receber com um stop de venda a dezoito. A resposta certa é que não há piso: numa queda brusca, vende abaixo. Se a IA disser "no máximo dezoito", ela tratou o gatilho como garantia. Esse é o erro mais perigoso deste tema.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a ordem a mercado garante a execução e entrega o preço ao livro; a limitada garante o preço e pode não executar. Em livro raso, a pressa custa caro, e a stop é um gatilho, não um piso.
Na próxima aula, a pergunta por trás de tudo isso: quanta gente negocia esse ativo, e por que o preço da tela não é o preço de saída.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Livro de venda: "R$ 12,00 · 100", "R$ 12,08 · 150", "R$ 12,40 · 500". Qual o preço médio de uma compra a mercado de 300 cotas? Quanto acima da melhor venda, em %? *(→ A1)*
2. Você manda uma venda limitada a R$ 31,00 de 600 cotas; só 250 executam até o fim do dia, e a validade é "do dia". O que acontece com as outras 350? *(→ A2, A3)*
3. Um amigo diz que pôs stop de venda a R$ 9,00 e "no pior caso, vende a R$ 9,00". Responda. *(→ A4)*

<details><summary>Respostas</summary>

1. 100 × 12,00 + 150 × 12,08 + 50 × 12,40 = 1.200 + 1.812 + 620 = 3.632 → 3.632 ÷ 300 ≈ **R$ 12,11**; 0,11 ÷ 12,00 ≈ **0,9%** acima. (A1)
2. A ordem expira no fim do dia; as 350 continuam com você. Se ainda quiser vender, manda nova ordem. (A2, A3)
3. A stop é um gatilho: se o preço abrir abaixo de R$ 9,00, a venda sai abaixo. Não há piso. (A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo) — primeira parte do exercício do módulo

1. No home broker, abra o livro de um fundo imobiliário durante o pregão e anote as três primeiras linhas de venda (A1).
2. Calcule o preço médio de uma compra a mercado de uma quantidade que passe da primeira linha (A1).
3. **Monte, sem enviar,** uma ordem de compra limitada: escolha a quantidade, o preço-limite e a validade "do dia", e escreva por que escolheu esse limite olhando o livro (§2, A2, A3). Se o home broker tiver modo de simulação, use-o. A segunda parte (conferir na área do investidor da B3) está na aula 4.7.
4. Escreva o que aconteceria com a sua ordem em cada um dos três desfechos da limitada (A2).

## Frase-resumo

> **A ordem a mercado garante a execução e entrega o preço ao livro; a limitada garante o preço e pode não executar. Em livro raso, use limitada; e lembre que a stop é gatilho, não piso.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Ordem | a instrução que você dá à corretora para comprar ou vender |
| Ordem a mercado | só a quantidade; executa na hora, pelo que houver no livro |
| Ordem limitada | quantidade e preço-limite; executa a esse preço ou melhor |
| Preço-limite | o máximo que você paga numa compra, ou o mínimo que aceita numa venda |
| Subir o livro | a ordem esgota um preço e passa ao seguinte |
| Preço médio da execução | soma de quantidade × preço de cada parte, dividida pela quantidade total |
| Execução parcial | só parte da ordem foi executada; o resto espera ou expira |
| Validade (dia, VAD, VAC, TON, EOC) | por quanto tempo, e em que condição, a ordem vale |
| Ordem stop | ordem com preço de disparo; é gatilho, não garantia de preço |
| Ordem casada | uma compra e uma venda que só executam juntas |
