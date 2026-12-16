# Aula 14.3 — Aversão à perda e efeito disposição

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 14 · Comportamento e vieses |
| Duração-alvo | ~8,6 min de narração (≈ 1.500 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno explica a **aversão à perda** (a perda pesa mais que um ganho do mesmo tamanho) e o **efeito disposição** (vender cedo o que sobe e segurar o que cai); liga os dois ao enquadramento (fugir do risco no ganho, procurar o risco na perda); lê o estudo de Odean (1998) e calcula a **proporção de ganhos realizados** e a **de perdas realizadas** num caso; aplica o **teste do dinheiro na mão** ("se tudo virasse dinheiro hoje, em qual eu investiria de novo?"); e diz o que o imposto muda quando se vende o que sobe e quando se vende o que cai (lucro de FII paga 20%; prejuízo vai para o cofrinho). |
| Pré-requisito | Aula 14.1 (valor esperado e enquadramento → aula 14.1 A3; estado quente → aula 14.1 A4) e aula 14.2 (âncora no preço médio → aula 14.2 A3); usa o resultado da venda (→ aula 4.6 A4), o imposto do FII e o cofrinho do prejuízo (→ aula 6.10 §2, A2), o cofrinho das ações (→ aula 11.8 A3), critérios de saída (→ aula 9.4 A3), os vereditos e o custo de oportunidade da venda (→ aula 9.5 §2, A5) |
| Fontes (internas, não narradas) | GRADE v1, linha 14.3 ("reconhecer a tendência de vender o que sobe e segurar o que cai"; CFA L1; a escrever) · **CVM, Série CVM Comportamental, vol. 1, *Vieses do Investidor* (2015)**, https://www.gov.br/investidor/pt-br/educacional/publicacoes-educacionais/cvm-comportamental/volume-1-vieses-do-investidor.pdf (lido 2026-12-16), cap. 2, Aversão a Perda ("atribuir maior importância às perdas do que aos ganhos"; "a dor da perda é sentida com muito mais intensidade do que o prazer com o ganho"; insistir em investimentos sem perspectiva; "liquidar precipitadamente as posições lucrativas e ainda promissoras"; dicas: "imagine que seus investimentos tenham sido transformados em dinheiro e se pergunte em qual deles você investiria novamente"; "evite conferir cotações com frequência excessiva"; definir limites antes; desconfiar de "se não decidir agora, perderá uma oportunidade única") e cap. 7 (enquadramento: "fazer preço médio" ou manter uma posição perdedora como busca de risco nas perdas) · **CVM, *Perfil e Comportamento dos Investidores 2024* (fev/2025)**, https://www.gov.br/investidor/pt-br/educacional/publicacoes-educacionais/pesquisas/relatorio-perfil-e-comportamento-do-investidor-2024.pdf (lido 2026-12-16): aversão à perda em 51,12% da amostra em 2024 e 65,20% em 2022 (p. 60, 67); decisão 2 (perda certa de R$ 30 × 75% de perder R$ 40), aposta escolhida por 63,56% a 70,69% (p. 54) · **Terrance Odean, "Are Investors Reluctant to Realize Their Losses?", *The Journal of Finance* 53(5), out/1998, p. 1775–1798**, https://faculty.haas.berkeley.edu/odean/papers%20current%20versions/areinvestorsreluctant.pdf (lido 2026-12-15): "the tendency of investors to hold losing investments too long and sell winning investments too soon" (resumo, p. 1775); nome dado por Shefrin e Statman (1985); 10.000 contas de uma grande corretora de desconto, 1987–1993; tabela I: PGR 0,148 × PLR 0,098 no ano inteiro (p. 1782); "a stock that is up in value is more than 50 percent more likely to be sold from day to day than a stock that is down" (p. 1786); "For winners that are sold, the average excess return over the following year is 3.4 percent more than it is for losers that are not sold" (p. 1790); venda de perdedores por motivo fiscal mais visível em dezembro · estimativa de quanto a perda "pesa" (Tversky e Kahneman, 1992, coeficiente de aversão à perda ≈ 2,25): **[não verificado: a página do artigo, https://link.springer.com/article/10.1007/BF00122574, exigiu login e a cópia acadêmica não abriu]**; a aula diz só "pesa mais", como a CVM · imposto: aulas 6.9, 6.10 e 11.8 (fontes nelas) · o método para medir o próprio efeito disposição, adaptado de Odean, e os números do exemplo: **[exemplo]** · Da prática: **[análise]** |
| Caso real | O estudo de Terrance Odean (*Journal of Finance*, 1998) com 10.000 contas de uma corretora americana de 1987 a 1993: num dia qualquer, o investidor vendia 14,8% das posições que estavam no lucro e só 9,8% das que estavam no prejuízo, uma chance mais de 50% maior de vender o que sobe. E os ganhadores vendidos renderam, no ano seguinte, 3,4 pontos a mais que os perdedores que ficaram. Ao lado, a pergunta 2 da pesquisa da CVM de 2024: diante de uma perda certa, a maioria aposta para tentar não perder. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-16): primeira versão, escrita do zero (GRADE: "a escrever"). **Decisões aplicadas por recomendação (dono avalia):** GRADE D6 (Com a IA), D7 (Da prática [análise]), D8 (o aluno escolhe os limites; a aula não escolhe). Rebalanceamento, que também obriga a vender o que subiu, é estratégia: só menção (módulo de estratégias). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** a carteira de um aluno, marcada "[exemplo]", com dois fundos: "Fundo A: +20% · verde" e "Fundo B: −20% · vermelho". Uma mensagem: "preciso de R$ 5.000 até sexta". Duas setas: "vender A?" · "vender B?".

**NARRAÇÃO:**
Você tem dois fundos. Um subiu vinte por cento; o outro caiu vinte. Precisa de cinco mil reais até sexta e vai vender um deles. Qual?
A maioria vende o que subiu. Parece óbvio: realiza o lucro, e o que caiu tem tempo para voltar. Esta aula é sobre por que essa escolha é tão comum, e por que, em média, ela sai cara.

### 2. O conceito: a perda pesa mais, e isso decide a venda (≈ 1 min 5 s)

**TELA:** uma balança desequilibrada: "perder R$ 100" pesa mais que "ganhar R$ 100". Legenda: "**aversão à perda**: a perda pesa mais que um ganho do mesmo tamanho (CVM, 2015)". Depois, duas reações: "no lucro → medo de perder o que já ganhou → vende cedo" · "no prejuízo → recusa em realizar a perda → segura e espera". Juntas, uma etiqueta: "**efeito disposição**: vender o que sobe cedo demais e segurar o que cai tempo demais (Shefrin e Statman, 1985)". Embaixo, a ligação com a aula 14.1: "no ganho, foge do risco · na perda, procura o risco".

**NARRAÇÃO:**
A **aversão à perda** é o viés de dar mais peso às perdas do que aos ganhos do mesmo tamanho. Perder cem reais dói mais do que ganhar cem alegra. A cartilha da CVM descreve exatamente assim.
No investimento, isso vira um padrão de venda com nome próprio: o **efeito disposição**. É a tendência de vender cedo demais o que está no lucro, e segurar tempo demais o que está no prejuízo.
Por que acontece? No lucro, você tem medo de perder o que já ganhou, então vende para garantir. No prejuízo, vender é transformar uma perda "no papel" numa perda de verdade, e admitir que errou. Então você segura, esperando voltar.
Repare que é o mesmo comportamento das duas perguntas da aula catorze um. No ganho, fugimos do risco. Na perda, procuramos o risco, para ter uma chance de não perder. Segurar um fundo que caiu, sem olhar a tese, é exatamente isso: apostar para não ter que aceitar a perda.
E repare na ligação com a aula anterior: lucro e prejuízo são medidos contra o preço médio. Por baixo do efeito disposição, há uma âncora.

### 3. Exemplo real: as dez mil contas de Odean (≈ 55 s)

**TELA:** o estudo de Terrance Odean (*The Journal of Finance*, out/1998). "10.000 contas de uma grande corretora americana · 1987 a 1993". Duas barras: "posições no lucro vendidas num dia qualquer: 14,8%" × "posições no prejuízo vendidas: 9,8%". Uma etiqueta: "chance mais de 50% maior de vender o que sobe". Depois, o ano seguinte: "ganhadores vendidos renderam 3,4 pontos a mais que os perdedores mantidos". Ao lado, a pesquisa da CVM de 2024: "perda certa de R$ 30 × 75% de chance de perder R$ 40 → a maioria apostou (63,56% a 70,69%)". Rodapé: "Odean, 1998, p. 1782–1790 · CVM, 2025".

**NARRAÇÃO:**
O estudo mais citado sobre isso foi publicado por Terrance Odean em 1998. Ele analisou dez mil contas de uma corretora americana, de 1987 a 1993, e fez uma pergunta simples: nos dias em que o investidor vendia alguma coisa, que parte das posições no lucro ele vendia, e que parte das posições no prejuízo?
No lucro, quatorze vírgula oito por cento. No prejuízo, nove vírgula oito. Uma ação que estava subindo tinha uma chance mais de cinquenta por cento maior de ser vendida do que uma que estava caindo.
E o mais importante: valeu a pena? Não. Os ganhadores que foram vendidos renderam, no ano seguinte, três vírgula quatro pontos a mais do que os perdedores que ficaram. Os investidores venderam justamente o que ia melhor e guardaram o que ia pior.
No Brasil, a pesquisa da CVM de 2024 mostra o mesmo mecanismo pelo outro lado: diante de uma perda certa, a maioria escolheu arriscar perder mais para ter a chance de não perder nada.

### 4. O que você abre mão (≈ 20 s)

**TELA:** uma balança. "Vender pela tese, e não pela cor: às vezes realizar um prejuízo e admitir um erro" × "vender pela cor: o alívio de 'garantir' e a esperança de 'voltar'".

**NARRAÇÃO:**
O que você abre mão. Decidir pela tese, e não pela cor na tela, às vezes obriga a vender no prejuízo e a dizer, por escrito, "eu errei". Decidir pela cor dá dois confortos: o alívio de garantir o lucro, e a esperança de que o resto volte. O estudo de Odean mostra quanto esses confortos custaram.

### 5. Da prática (≈ 10 s)

**TELA:** um cartão "[análise]": a mesma carteira com as cores apagadas e, ao lado de cada fundo, só o veredito da tese: "intacta · enfraquecida · quebrada".

**NARRAÇÃO:**
Um hábito, raciocínio nosso: quando precisar vender, olhe a carteira sem as cores. Ao lado de cada ativo, só o veredito da tese. Venda primeiro o que a tese manda vender.

### 6. Aprofundando (≈ 4 min 30 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · por que segurar o que cai é uma aposta", "A2 · medir o seu efeito disposição", "A3 · o teste do dinheiro na mão", "A4 · o que o imposto muda", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: a perda que pesa mais e o efeito disposição. Agora, cinco partes: por que segurar o que cai é uma aposta, como medir o seu próprio efeito disposição, o teste do dinheiro na mão, o que o imposto muda, e as crenças erradas.

#### A1 — Por que segurar o que cai é uma aposta

**TELA:** um fundo que caiu de R$ 100 para R$ 80, marcado "[exemplo]". Duas portas. "Vender hoje: perda de R$ 20, certa". "Segurar sem rever a tese: pode voltar a 100 (perda zero) ou cair a 60 (perda de 40)". Uma etiqueta: "é a pergunta 2 da CVM: perda certa × aposta para não perder". Embaixo, a pergunta que tira a aposta do escuro: "o que a tese diz hoje? (intacta · enfraquecida · quebrada, aula 9.5)". E: "a perda de R$ 20 já aconteceu nas duas portas".

**NARRAÇÃO:**
Veja o caso de perto. Um fundo caiu de cem para oitenta. Vender hoje é aceitar uma perda certa de vinte. Segurar, sem olhar a tese, é uma aposta: ele pode voltar a cem, e a perda some; ou cair a sessenta, e a perda dobra.
É a pergunta dois da CVM, com o seu dinheiro. E, como nela, o que costuma decidir não é a conta, é a vontade de não aceitar a perda.
Duas coisas desmontam a aposta. A primeira: os vinte reais já foram perdidos nas duas portas; o que está em jogo é só o que acontece daqui para a frente. A segunda: a pergunta certa não é "vai voltar?", e sim "o que a tese diz hoje?", com os três vereditos da aula nove cinco. Tese intacta e preço abaixo do justo: segurar pode ser a decisão certa, mas pela tese. Tese quebrada: segurar é só a aposta.

#### A2 — Medir o seu efeito disposição

**TELA:** o método de Odean, adaptado, marcado "[exemplo]". "1 · em cada dia em que você vendeu algo, olhe todas as posições da carteira". "2 · conte as que estavam no lucro e quantas delas você vendeu; e as que estavam no prejuízo e quantas vendeu". "3 · **proporção de ganhos realizados** = vendidas no lucro ÷ todas no lucro; **proporção de perdas realizadas** = vendidas no prejuízo ÷ todas no prejuízo". Um exemplo de um ano: "6 dias com venda · no lucro: 24 posições contadas, 8 vendidas → 8 ÷ 24 = 33% · no prejuízo: 18 contadas, 2 vendidas → 2 ÷ 18 = 11%". "Razão: 33 ÷ 11 = 3 → você vende o que sobe três vezes mais". Rodapé: "Odean: 14,8% × 9,8%, razão de pouco mais de 1,5".

**NARRAÇÃO:**
Dá para medir o seu efeito disposição, com o método de Odean, adaptado.
Pegue cada dia em que você vendeu alguma coisa. Nesse dia, olhe todas as posições da carteira. Conte quantas estavam no lucro e quantas delas você vendeu. Faça o mesmo com as que estavam no prejuízo.
Um exemplo de um ano, com seis dias de venda. Somando esses dias, havia vinte e quatro posições no lucro, e você vendeu oito: oito dividido por vinte e quatro, trinta e três por cento. No prejuízo, havia dezoito, e você vendeu duas: onze por cento.
Divida uma pela outra: três. Você vende o que sobe três vezes mais do que o que cai. No estudo, a razão era pouco mais de um e meio.
A conta não diz, sozinha, que você errou: pode ser que as teses dos que caíram estivessem intactas. Mas uma razão alta é o sinal para abrir o diário e conferir se cada venda e cada "segurar" teve motivo de tese.

#### A3 — O teste do dinheiro na mão

**TELA:** a dica da cartilha da CVM, em destaque: "imagine que seus investimentos viraram dinheiro hoje: em qual você investiria de novo, nas condições atuais?". Um fluxo: "compraria hoje, a este preço? → sim: a tese segura · não: por que ainda está comigo?". Ao lado, o custo de oportunidade da aula 9.5: "o dinheiro do fundo que caiu pode estar em outro ativo ou na régua". Embaixo, a outra dica da CVM: "evite conferir cotações com frequência excessiva" · "defina os limites antes, no frio".

**NARRAÇÃO:**
A cartilha da CVM tem um teste simples, que desarma os dois lados do viés ao mesmo tempo. Imagine que todos os seus investimentos viraram dinheiro hoje. Em quais você investiria de novo, nas condições de hoje?
Para o que subiu, se a resposta é sim, vender só para garantir é o viés: você estaria vendendo algo que compraria. Para o que caiu, se a resposta é não, segurar é o viés: você está guardando algo que não compraria.
E lembre o custo de oportunidade da aula nove cinco: o dinheiro preso no fundo que você não compraria hoje poderia estar em outro ativo, ou rendendo a régua.
A mesma cartilha dá mais duas dicas: não conferir cotações com frequência excessiva, porque cada consulta parece pedir uma decisão; e definir os limites antes, no frio. Você já sabe fazer isso: são os critérios de saída da aula nove quatro.

#### A4 — O que o imposto muda

**TELA:** dois casos de venda de cotas de FII, marcados "[exemplo]". "Vender o que subiu: lucro de R$ 1.200 → 20% de imposto = R$ 240, pago no mês seguinte (aula 6.9)". "Vender o que caiu: prejuízo de R$ 1.200 → vai para o cofrinho → abate lucro de FII futuro → R$ 240 a menos de imposto quando houver lucro (aula 6.10)". Uma nota: "ações têm o próprio cofrinho (aula 11.8)". Embaixo: "o imposto é um custo real da venda, mas não é motivo para segurar uma tese quebrada" e "Odean: nos EUA, a venda de perdedores para reduzir imposto aparece em dezembro".

**NARRAÇÃO:**
O imposto mexe na conta, e no sentido contrário ao efeito disposição.
Vender cotas de FII com lucro de mil e duzentos reais paga vinte por cento, duzentos e quarenta, como você viu na aula seis nove. Vender com prejuízo de mil e duzentos não paga nada, e o prejuízo vai para o cofrinho da aula seis dez: ele abate o lucro de FII dos meses seguintes, e economiza duzentos e quarenta de imposto quando esse lucro vier. Ações têm o próprio cofrinho, da aula onze oito.
Ou seja: quem vende o que sobe paga imposto agora; quem vende o que cai ganha um crédito. O efeito disposição, além de vender o que ia melhor, antecipa imposto.
Odean viu isso nos dados: nos Estados Unidos, os investidores vendiam mais perdedores em dezembro, para abater no imposto do ano. Duas regras. O imposto é custo real de qualquer venda, e entra na conta. Mas ele nunca é motivo, sozinho, para segurar uma tese quebrada, nem para vender uma tese intacta.

#### A5 — As crenças erradas

**TELA:** quatro frases com ✗. "'Só perde quem vende'". "'Realizar lucro é sempre bom'". "'Segurar o que caiu é ter paciência'". "'Nunca venda no prejuízo'".

**NARRAÇÃO:**
Quatro crenças erradas.
"Só perde quem vende." A perda acontece no preço; a venda só a registra, como você viu na aula passada.
"Realizar lucro é sempre bom." Realizar o lucro de um ativo que você compraria hoje é vender o que ia melhor, e pagar imposto mais cedo.
"Segurar o que caiu é ter paciência." Paciência é com a tese, não com o preço. Segurar uma tese intacta é paciência; segurar uma tese quebrada é aposta.
"Nunca venda no prejuízo." Às vezes, vender no prejuízo é a única decisão que a tese permite. E o prejuízo ainda vai para o cofrinho.

### 7. Com a IA (≈ 50 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, para separar a cor da tese. Depois, para medir o viés no seu histórico.

#### IA1 — o básico com a IA

**TELA:** o pedido: "[anexo: as teses e os vereditos dos meus fundos, sem preço médio nem resultado] Preciso vender R$ 5.000. Pelo veredito de cada tese, em que ordem faz sentido vender? Mostre o motivo de cada um". Confira: "ordem pelo veredito (quebrada → enfraquecida → intacta) ✓"; "pede o preço médio ou fala em 'garantir o lucro' ✗"; "esquece o imposto da venda ✗".

**NARRAÇÃO:**
Peça à IA a ordem de venda pelo veredito de cada tese, sem dar o preço médio nem o resultado de cada um. Dois erros típicos: ela pedir o preço médio, ou falar em "garantir o lucro", que é o viés voltando pela porta dos fundos; e esquecer o imposto de cada venda.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "[anexo: a lista das minhas vendas de 12 meses, com a carteira em cada dia de venda] Calcule a proporção de ganhos realizados e a de perdas realizadas, como em Odean (1998), e mostre a conta". Confira: "conta só nos dias com venda ✓"; "divide as vendas no lucro pelo total de vendas, em vez de pelo total de posições no lucro ✗"; "cita números do estudo sem a página ✗ (confira: 14,8% e 9,8%)".

**NARRAÇÃO:**
No aprofundamento, dê à IA as suas vendas de doze meses, com a carteira de cada dia de venda, e peça as duas proporções. Dois erros típicos: dividir as vendas no lucro pelo total de vendas, quando o certo é dividir pelo total de posições no lucro naquele dia; e citar números do estudo de memória. Os números de Odean são catorze vírgula oito e nove vírgula oito.

### 8. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: excesso de confiança e viés de confirmação".

**NARRAÇÃO:**
Resumindo: a perda pesa mais que o ganho, e isso faz vender cedo o que sobe e segurar o que cai. Decida a venda pelo veredito da tese e pelo teste do dinheiro na mão, não pela cor na tela.
Na próxima aula: por que, depois de alguns acertos, você passa a confiar demais em si, e a ler só o que concorda com você.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Em 4 dias de venda no ano, havia 15 posições no lucro (você vendeu 6) e 20 no prejuízo (você vendeu 2). Calcule as duas proporções e a razão. *(→ A2)*
2. Você precisa de dinheiro. O fundo X subiu 15% e a tese está intacta; o fundo Y caiu 18% e a tese está quebrada. Qual vender primeiro, e por quê? *(→ A1, A3)*
3. Vender o fundo Y, com prejuízo de R$ 900, muda o seu imposto? Como? *(→ A4)*

<details><summary>Respostas</summary>

1. Ganhos realizados: 6 ÷ 15 = **40%**. Perdas realizadas: 2 ÷ 20 = **10%**. Razão 4: você vende o que sobe quatro vezes mais; hora de conferir no diário o motivo de cada venda. (A2)
2. Y: a tese está quebrada; você não o compraria hoje. Vender X seria o efeito disposição (vender o que compraria). (A1, A3)
3. Sim: o prejuízo de R$ 900 vai para o cofrinho de FII e abate lucro de FII futuro (até R$ 180 a menos de imposto, a 20%). Mas o motivo da venda é a tese, não o imposto. (A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 45 min, fora do vídeo) — o exercício do módulo, dia 2

1. Se você já vendeu algum ativo: liste as vendas dos últimos 12 meses e, para cada dia de venda, a carteira daquele dia (a área do investidor da B3 e as notas de corretagem têm os dados, aula 4.7). Calcule as duas proporções e a razão (A2). Se nunca vendeu, use uma carteira de exemplo inventada com 5 fundos.
2. Faça o teste do dinheiro na mão para cada ativo que você tem ou estudou (A3): "compraria hoje, a este preço?". Anote sim ou não e o motivo de tese.
3. Para cada "não", escreva o imposto (ou o crédito no cofrinho) de vender (A4). No diário de 30 dias, registre a linha do dia 2: "o ativo que eu seguro só para não realizar a perda, se houver".

## Frase-resumo

> **A perda pesa mais que o ganho, e isso faz vender cedo o que sobe e segurar o que cai. Decida a venda pelo veredito da tese e pelo teste do dinheiro na mão, não pela cor na tela.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Aversão à perda | dar mais peso a uma perda do que a um ganho do mesmo tamanho |
| Efeito disposição | vender cedo o que está no lucro e segurar tempo demais o que está no prejuízo |
| Proporção de ganhos realizados | nos dias com venda: posições vendidas no lucro ÷ todas as posições no lucro |
| Proporção de perdas realizadas | nos dias com venda: posições vendidas no prejuízo ÷ todas as posições no prejuízo |
| Teste do dinheiro na mão | "se tudo virasse dinheiro hoje, em qual eu investiria de novo?" |
| Realizar | vender e transformar o resultado "no papel" em resultado registrado (e tributável) |
