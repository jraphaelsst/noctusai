# Aula 2.4 — Juros sobem, preço cai

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 2 · Risco × retorno e o sistema financeiro |
| Duração-alvo | ~10,5 min de narração (≈ 1829 palavras a ~175 palavras/min; sem teto: o básico e depois a seção narrada "Aprofundando") |
| Objetivo | Ao final, o aluno explica por que o preço de um ativo que paga uma renda fixada cai quando os juros sobem (e sobe quando caem), calcula o novo preço com o valor presente e com a conta da renda perpétua (preço = renda ÷ taxa), mostra que quanto mais longo o prazo maior a oscilação, explica por que o pós-fixado quase não oscila, estende a ideia a outros ativos de renda, e sabe que a oscilação só vira perda realizada para quem vende. |
| Pré-requisito | Aulas 2.2 (a Selic e o Copom, → aula 2.2 §2, A3) e 1.5 (valor presente e taxa de desconto, → aula 1.5 A1, §3); usa pós × pré da aula 2.3 (→ aula 2.3 A3) |
| Fontes (internas, não narradas) | Caderno `M3-renda-fixa-e-tesouro.md` §5 (regra "a taxa sobe, o preço cai"; caso da eleição de 2026, preço e taxa de resgate do Tesouro Transparente: Prefixado 2031 R$ 603,15 → R$ 542,58, 12,94% → 15,87%, −10,0%; IPCA+ 2035 R$ 2.710,07 → R$ 2.454,10, 6,88% → 8,14%, −9,4%; Selic 2031 R$ 20.055,44 → R$ 20.065,45, +0,05%; IPCA+ 2035 comprado em 26/10 a 8,02% por R$ 2.478,28 e vendável em 14/12 por R$ 2.594,04, +4,7%; crença "Tesouro não perde"; "quem leva até o vencimento recebe a taxa combinada") · aula 1.5 §3 (o PU do Prefixado 2031 como valor presente) e §4 ("se houver risco de não chegar, a taxa precisa ser maior… o módulo dois volta a esse ponto") · aula 1.2 §3 (o salto de 2,93 pontos na taxa do Prefixado 2031) · aula 0.6 §3 (mesmo título, dois prazos) · GRADE: "base de 3.6 e 7.6" · contas de preço por prazo e da renda perpétua: [conta nossa] (R$ 1.000 em 1, 3, 5, 10 e 30 anos a 12% e a 14%; R$ 1.200 por ano a 10%, 12% e 15%) · extensão a FIIs e ações: [análise] (o M7 ensina com dados) |
| Caso real | O fim de semana da eleição de 2026 (23 → 26/10/2026, Tesouro Transparente): Prefixado 2031 −10,0% e IPCA+ 2035 −9,4% num dia, com as taxas subindo 2,9 e 1,3 pontos; Tesouro Selic 2031 +0,05%. E a volta: o IPCA+ 2035 comprado em 26/10 valia 4,7% a mais em 14/12, com a taxa caindo. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, "a escrever" na GRADE (base de 3.6 e 7.6). Usa o caso da eleição do caderno M3 §5 só para mostrar o fenômeno; marcação a mercado e "levar ao vencimento" em detalhe ficam na 3.6, a duration na 3.7, o P/VP do FII na 7.6 e o ciclo de juros em papel × tijolo na 7.13. Decisões aplicadas por recomendação (dono avalia): D6 ("Com a IA"), D7 ("Da prática" [análise]). · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um contrato de aluguel: "paga R$ 1.200 por ano, para sempre". Um comprador oferece R$ 10.000. Uma notícia passa: "juros sobem para 15%". O comprador recolhe a oferta e volta com R$ 8.000. Legenda: "o aluguel não mudou. O preço, sim".

**NARRAÇÃO:**
Você tem um direito de receber mil e duzentos reais por ano, para sempre. Alguém oferece dez mil reais por ele. Aí os juros do país sobem, e a mesma pessoa só paga oito mil. A renda não mudou um centavo. O que mudou foi a alternativa. Esta aula explica por que, e por que isso vale para quase todo investimento que paga renda.

### 2. O conceito: o preço acompanha a alternativa (≈ 1 min 40 s)

**TELA:** duas prateleiras. Na de cima, "ativo antigo: paga R$ 1.200 por ano". Na de baixo, "aplicação nova, depois da alta: paga 15% ao ano". Uma balança tenta igualar: "quanto pagar pelo antigo para ele render 15%?". Resposta: "R$ 1.200 ÷ 0,15 = R$ 8.000". Embaixo, a regra em letras grandes: "juros sobem → preço de quem paga renda fixada cai; juros caem → preço sobe".

**NARRAÇÃO:**
Um ativo que paga uma **renda fixada**, um título prefixado, um aluguel de contrato longo, tem um problema quando os juros sobem: os investimentos novos passam a pagar mais do que ele.
Pense do lado de quem compra. Antes, com juros de doze por cento, pagar dez mil reais por mil e duzentos ao ano era justo: doze por cento ao ano. Agora, uma aplicação nova paga quinze. Ninguém vai pagar dez mil por algo que rende doze, se pode ter quinze. O comprador só aceita o ativo antigo por um preço em que ele também renda quinze por cento: mil e duzentos divididos por zero vírgula quinze, oito mil reais.
É isso. O preço cai até o ativo antigo render o mesmo que a alternativa nova. A renda continua a mesma; o preço se ajusta.
E vale ao contrário. Se os juros caem para dez por cento, o ativo antigo, que paga mil e duzentos, vira uma pechincha a dez mil, e o preço sobe até doze mil.
Você já conhece a conta por trás disso: é o valor presente, da aula um ponto cinco. O preço de um ativo é o valor presente do que ele vai pagar, descontado pela taxa que o mercado exige hoje. Taxa de desconto maior, valor presente menor. Juros sobem, preço cai.

### 3. Exemplo real: a eleição de 2026 no Tesouro Direto (≈ 1 min 20 s)

**TELA:** uma tabela com dados do Tesouro Transparente, preço e taxa de resgate: "Prefixado 2031: 23/10 R$ 603,15 → 26/10 R$ 542,58 · taxa 12,94% → 15,87% (+2,9 pontos) · −10,0%"; "IPCA+ 2035: R$ 2.710,07 → R$ 2.454,10 · taxa 6,88% → 8,14% (+1,3 ponto) · −9,4%"; "Selic 2031: R$ 20.055,44 → R$ 20.065,45 · Selic + 0,11% · +0,05%". Depois, uma seta para 14/12/2026: "IPCA+ 2035 comprado em 26/10 por R$ 2.478,28 (8,02%) → vendável por R$ 2.594,04: +4,7%".

**NARRAÇÃO:**
Um caso real, que você já viu em pedaços no módulo um.
Entre a sexta-feira, vinte e três de outubro de 2026, e a segunda, vinte e seis, no fim de semana da eleição, o mercado passou a exigir juros bem maiores dos títulos do governo. A taxa do Tesouro Prefixado 2031 subiu quase três pontos. O preço caiu dez por cento em um dia. O Tesouro IPCA mais 2035, um título que paga inflação mais uma taxa fixa, viu a taxa subir um vírgula três ponto, e o preço caiu nove vírgula quatro por cento.
E o Tesouro Selic 2031? Subiu cinco centésimos por cento. Quase nada. Guarde isso: já, já você vai saber por quê.
Agora a volta. Quem comprou o IPCA mais 2035 no dia ruim, a oito por cento, viu a taxa cair nas semanas seguintes. Em catorze de dezembro, o título valia quatro vírgula sete por cento a mais. Os juros caíram, o preço subiu.
Repare: ninguém deixou de pagar nada. O governo continuou devendo exatamente o mesmo. O que mudou foi a taxa que o mercado exigia, e, com ela, o preço.

### 4. O que você abre mão (≈ 30 s)

**TELA:** dois caminhos para o dono do Prefixado 2031. "Vende em 26/10: recebe o preço do dia, −10%". "Fica até 2031: recebe os R$ 1.000 combinados; a taxa da compra se cumpre". Rodapé: "marcação a mercado e levar ao vencimento: aula 3.6".

**NARRAÇÃO:**
Travar uma taxa tem um preço: o valor do seu título passa a balançar com os juros do país. Se você precisar vender num dia ruim, realiza a perda.
Se não precisar vender, a história muda: quem leva um título do Tesouro até o vencimento recebe o valor combinado, e a taxa que travou se cumpre, por mais que o preço tenha balançado no caminho. Por isso, o prazo em que você vai precisar do dinheiro decide se essa oscilação é um problema. O módulo três ensina isso com detalhe.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "antes de travar uma taxa, pergunte: se eu precisar vender no pior dia, aguento o preço?".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: antes de travar uma taxa por muitos anos, imagine o pior dia para vender, com os juros três pontos acima. Se esse dia derrubaria um plano seu, o prazo do título está maior que o prazo do seu dinheiro.

### 6. Aprofundando (≈ 6 min 15 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · a conta, passo a passo", "A2 · o prazo aumenta o balanço", "A3 · por que o pós-fixado quase não balança", "A4 · além da renda fixa", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: quem paga uma renda fixada vale o valor presente dessa renda, e, quando a taxa exigida sobe, o preço cai até render o mesmo que a alternativa. Agora, cinco partes. A conta passo a passo. Por que o prazo aumenta o balanço. Por que o pós-fixado quase não balança. Como a mesma lógica chega a fundos imobiliários e ações. E as crenças erradas.

#### A1 — A conta, passo a passo

**TELA:** duas fórmulas. "Um pagamento no futuro: preço = valor futuro ÷ (1 + taxa)^anos (aula 1.5)". "Uma renda igual para sempre: preço = renda anual ÷ taxa". Exemplo 1: "R$ 1.000 daqui a 5 anos: a 12% → R$ 567,43; a 14% → R$ 519,37; −8,5%; a 11% → R$ 593,45; +4,6%". Exemplo 2: "R$ 1.200 por ano: a 12% → R$ 10.000; a 15% → R$ 8.000 (−20%); a 10% → R$ 12.000 (+20%)".

**NARRAÇÃO:**
Duas contas resolvem quase tudo.
A primeira você já conhece: um pagamento único no futuro vale hoje o valor futuro dividido por um mais a taxa, elevado ao número de anos. Um título que paga mil reais daqui a cinco anos vale, com a taxa a doze por cento, quinhentos e sessenta e sete reais e quarenta e três centavos. Se a taxa sobe para catorze, cai para quinhentos e dezenove e trinta e sete: oito e meio por cento a menos. Se cai para onze, sobe para quinhentos e noventa e três: quatro vírgula seis a mais.
A segunda é nova e muito útil: uma renda igual, todo ano, para sempre, chamada **perpetuidade**. O preço dela é simplesmente a renda dividida pela taxa. Mil e duzentos por ano a doze por cento: dez mil. A quinze: oito mil. A dez: doze mil.
Repare em duas coisas. A queda e a subida não são simétricas: dois pontos para cima e um para baixo mexem diferente no preço. E a conta não depende de quem é o devedor. Ela só pergunta: quanto o mercado exige hoje?

#### A2 — O prazo aumenta o balanço

**TELA:** uma tabela "R$ 1.000 a receber; taxa sobe de 12% para 14%": "1 ano: R$ 892,86 → R$ 877,19 (−1,8%)"; "3 anos: R$ 711,78 → R$ 674,97 (−5,2%)"; "5 anos: −8,5%"; "10 anos: R$ 321,97 → R$ 269,74 (−16,2%)"; "30 anos: −41,2%". Ao lado, a perpetuidade: "para sempre, 12% → 15%: −20%". Um gangorra longa e uma curta, a longa balançando mais. Rodapé: "a medida exata do balanço, a duration: aula 3.7".

**NARRAÇÃO:**
A mesma subida de juros não derruba todos os preços igual. Quanto mais longe está o dinheiro, mais ele balança.
Pegue mil reais a receber e suba a taxa de doze para catorze por cento. Se o dinheiro chega em um ano, o preço cai um vírgula oito por cento. Em três anos, cinco vírgula dois. Em cinco, oito e meio. Em dez, dezesseis. Em trinta anos, quarenta e um por cento.
Por quê? Porque a taxa maior é aplicada uma vez para cada ano de espera. Em um ano, uma vez. Em trinta anos, trinta vezes, compondo.
Por isso, no caso da eleição, o Prefixado de uns quatro anos e o IPCA mais de uns oito caíram perto de dez por cento cada, embora a taxa de um tenha subido mais que o dobro da do outro: o mais longo compensou a subida menor com mais anos de espera.
A regra de bolso é simples: título longo, balanço grande; título curto, balanço pequeno. O módulo três dá nome e número a isso, a duration.

#### A3 — Por que o pós-fixado quase não balança

**TELA:** um barco preso a uma boia que sobe e desce com a maré: "pós-fixado: a renda se ajusta todo dia à Selic ou ao CDI". Ao lado, um barco ancorado no fundo, que fica inclinado quando a maré sobe: "prefixado: a renda está fixada". Números: "Selic 2031: +0,05% em 26/10/2026". Embaixo: "o mesmo vale para o CDB de 100% do CDI".

**NARRAÇÃO:**
E o Tesouro Selic, que mal se mexeu? Ele é **pós-fixado**: rende a Selic de cada dia. Se os juros sobem amanhã, ele passa a render mais amanhã. Não fica preso a uma taxa velha, então ninguém precisa dar desconto no preço para comprá-lo.
É como um barco preso a uma boia, que sobe e desce com a maré. O prefixado é um barco ancorado no fundo: quando a maré sobe, ele fica torto.
O mesmo vale para o CDB de cem por cento do CDI, que você viu na aula anterior. A troca é a que você já conhece: o pós não balança, mas também não trava nada. Se os juros caírem, o rendimento cai junto.

#### A4 — Além da renda fixa

**TELA:** três cartões, marcados "[análise]". "Fundo imobiliário que paga renda mensal: quando a renda fixa passa a pagar mais, o investidor exige mais da cota → o preço tende a cair (módulo 7)". "Imóvel alugado: a mesma conta da perpetuidade, aluguel ÷ taxa exigida". "Ação: lucros futuros descontados; juros maiores, valor presente menor (módulo 12)". Embaixo: "a renda pode mudar também; aqui, só o efeito da taxa".

**NARRAÇÃO:**
A mesma lógica chega a investimentos que não são renda fixa. Este trecho é raciocínio nosso; os módulos de fundos imobiliários e de ações mostram com dados.
Um **fundo imobiliário** paga uma renda mensal que vem de aluguéis ou de juros de dívidas. Quando a renda fixa passa a pagar mais, o investidor passa a exigir mais renda da cota para aceitar o risco dela. Com a renda parecida, isso só acontece de um jeito: a cota fica mais barata. Por isso as cotas de fundos imobiliários tendem a sofrer em ciclos de alta de juros.
Um **imóvel** alugado é, na conta, parecido com a perpetuidade: aluguel dividido pela taxa que o comprador exige.
E uma **ação** vale os lucros futuros da empresa, trazidos a valor presente. Juros maiores, valor presente menor.
Uma diferença importante: nesses casos, a renda também muda, porque aluguéis são reajustados, e lucros crescem ou encolhem. Juros sobem, preço cai é a força da taxa, com o resto parado. Na vida real, as duas forças agem juntas.

#### A5 — As crenças erradas

**TELA:** quatro frases que ganham ✗: "Tesouro não perde", "renda fixa tem preço fixo", "o preço caiu, então o emissor está mal", "juros subindo é sempre bom para mim". Ao lado de cada uma, a resposta curta.

**NARRAÇÃO:**
Quatro crenças erradas.
"Tesouro não perde." Perde no preço, se você vender antes do vencimento num dia de juros em alta. Em vinte e seis de outubro de 2026, o Prefixado 2031 valia dez por cento menos que na sexta anterior.
"Renda fixa tem preço fixo." O nome engana. Fixa é a regra da renda, não o preço do título.
"O preço caiu, então o emissor está mal." Nem sempre. No caso da eleição, o devedor era o mesmo governo de três dias antes. O preço caiu porque a taxa exigida subiu. Às vezes a taxa sobe porque o risco do emissor piorou, e esse é outro assunto, o risco de crédito.
"Juros subindo é sempre bom para mim." É bom para o que você ainda vai aplicar e para o pós-fixado. É ruim para o preço do que você já tem travado. Quem tem as duas coisas sente os dois efeitos.

### 7. Com a IA (≈ 1 min 40 s)

#### IA1 — o básico com a IA

**TELA:** um cartão "peça à IA": "Um título paga R$ 1.000 daqui a 5 anos. Se a taxa do mercado sobe de 12% para 14% ao ano, o que acontece com o preço dele hoje, e por quê? Mostre a conta." Um cartão "a IA devolveu" (exemplo): "O preço sobe, porque o título passa a render mais." Um cartão "confira": "sentido invertido ✗: a renda está fixada; o preço cai até render o mesmo que a alternativa (R$ 567,43 → R$ 519,37, −8,5%)".

**NARRAÇÃO:**
Agora, a aula feita com um assistente de IA. Primeiro, o básico. Peça: "um título paga mil reais daqui a cinco anos. Se a taxa do mercado sobe de doze para catorze por cento, o que acontece com o preço dele hoje, e por quê? Mostre a conta".
Uma resposta típica, às vezes, inverte o sentido: "o preço sobe, porque o título passa a render mais".
Confira com a seção dois. A renda do título está fixada: mil reais. Se a alternativa passa a pagar catorze, ninguém paga o preço antigo por ele. O preço cai até render o mesmo que a alternativa. Com a conta: de quinhentos e sessenta e sete para quinhentos e dezenove, oito e meio por cento a menos. É por isso que vale pedir que ela mostre a conta.

#### IA2 — aprofundando com a IA

**TELA:** um cartão "peça à IA": "A taxa sobe de 12% para 14%. Calcule a queda de preço de títulos que pagam R$ 1.000 em 1, 5 e 30 anos; o preço de uma renda de R$ 1.200 por ano para sempre; e diga o que acontece com o Tesouro Selic." Resposta de exemplo: "Os três caem 2%, a diferença das taxas. Perpetuidade: 1.200 ÷ 0,14 = R$ 8.571. O Tesouro Selic cai como os prefixados." Marcas: "mesma queda para prazos diferentes ✗ (−1,8%, −8,5%, −41%)"; "perpetuidade ✓"; "Tesouro Selic é pós-fixado ✗: quase não oscila".

**NARRAÇÃO:**
Agora, aprofundando. Aplique as partes A um a A três: com a taxa subindo de doze para catorze, peça a queda de preço de títulos que pagam mil reais em um, cinco e trinta anos; o preço de uma renda de mil e duzentos por ano, para sempre; e o que acontece com o Tesouro Selic.
Os erros típicos deste nível. Ela aplica a mesma queda a títulos de prazos diferentes, e ainda confunde pontos de taxa com queda de preço: "os três caem dois por cento". Pela parte A dois, quanto mais longe o dinheiro, mais ele balança: um vírgula oito, oito e meio e quarenta e um por cento.
E ela diz que o Tesouro Selic cai como os prefixados. Ele é pós-fixado: passa a render a taxa nova no dia seguinte, e quase não oscila.
A perpetuidade, oito mil quinhentos e setenta e um reais, ela acertou. Peça sempre a conta de cada prazo.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o preço de quem paga uma renda fixada é o valor presente dessa renda. Quando os juros sobem, o preço cai até render o mesmo que a alternativa nova; quando caem, sobe. Quanto mais longo o prazo, maior o balanço, e o pós-fixado quase não balança.
Na próxima aula, juntamos tudo num triângulo: liquidez, risco e rentabilidade, e por que nenhum investimento tem os três.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Um direito de receber R$ 900 por ano, para sempre, está sendo vendido. A taxa exigida pelo mercado vai de 9% para 12%. Qual o preço antes e depois? *(→ §2, A1)*
2. Você tem dois títulos prefixados: um paga R$ 1.000 em 2 anos, o outro em 15 anos. Os juros sobem 2 pontos. Qual cai mais, e por quê? *(→ A2)*
3. Você aplicou a reserva de emergência no Tesouro Selic e um amigo, no mesmo dia, num Tesouro Prefixado longo. Os juros disparam. Quem sofre no preço, e por quê? *(→ §3, A3)*

<details><summary>Respostas</summary>

1. Antes: 900 ÷ 0,09 = **R$ 10.000**. Depois: 900 ÷ 0,12 = **R$ 7.500** (−25%). (§2, A1)
2. O de 15 anos: a taxa maior é aplicada uma vez por ano de espera, compondo; quanto mais longo, maior o balanço. (A2)
3. O amigo: o prefixado longo tem a renda travada e cai de preço. O Tesouro Selic rende a Selic de cada dia e quase não muda de preço (no caso da eleição de 2026: +0,05% contra −10,0%). (§3, A3)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Numa planilha, use a função VP ou a conta da aula 1.5 A1: calcule o preço de R$ 1.000 a receber em 2, 5 e 10 anos com taxas de 10%, 12% e 14%. Monte uma tabela e calcule a variação de 12% para 14% em cada prazo (A1, A2).
2. Calcule o preço de uma perpetuidade de R$ 600 por ano com as mesmas três taxas (A1).
3. Escreva em duas linhas: por que, na sua tabela, o prazo muda o tamanho da queda (A2).

## Frase-resumo

> **O preço de quem paga uma renda fixada é o valor presente dessa renda: quando os juros sobem, ele cai até render o mesmo que a alternativa nova; quando caem, sobe. Prazo longo, balanço grande; pós-fixado quase não balança.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Renda fixada | pagamento definido no contrato (valor ou taxa), que não acompanha os juros do dia |
| Taxa exigida (de mercado) | quanto o comprador exige render hoje para aceitar o ativo |
| Perpetuidade | renda igual todo ano, para sempre; preço = renda ÷ taxa |
| Preço de resgate | o que se recebe vendendo o título no dia (aula 3.6 aprofunda) |
| Levar ao vencimento | ficar com o título até a data final e receber o combinado |
| Pós-fixado | rende o índice de cada dia; o preço quase não oscila com os juros |
| Prefixado | taxa travada na compra; o preço oscila com os juros |
| Duration | medida do quanto o preço balança com a taxa (aula 3.7) |
