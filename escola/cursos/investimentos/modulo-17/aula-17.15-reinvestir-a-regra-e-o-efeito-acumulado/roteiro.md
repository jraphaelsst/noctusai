# Aula 17.15 — Reinvestir: a regra e o efeito acumulado

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 17 · Estratégias e composição de carteiras (bloco C · composições por finalidade) |
| Duração-alvo | ~9,7 min de narração (≈ 1.704 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno escolhe e escreve uma **regra de reinvestimento** dos proventos (gastar tudo, reinvestir tudo, ou reinvestir a parte da inflação e gastar o ganho real); calcula o **efeito acumulado** de cada regra em 10 anos, em reais de hoje, passo a passo e na planilha; aplica a regra de **reinvestir no que está abaixo do peso**, que rebalanceia sem vender e sem imposto; e conta os **custos e o imposto** do reinvestimento (taxa da B3, corretagem, sobra de fração, preço médio, isenção que pode mudar). |
| Pré-requisito | Aula 17.12 (renda-alvo e renda real → aula 17.12 A1, A4), aula 1.1 (juro composto, regra do 72, planilha → aula 1.1 A1, A3, A4), aula 1.4 (taxa real → aula 1.4 A1), aula 17.4 (acumular e anualizar → aula 17.4 A3), aula 17.9 (do peso-alvo ao valor em reais → aula 17.9 A1), aula 4.6 (custos da B3, preço médio → aula 4.6 A1, A3), aula 6.9 (condições da isenção e leis que mudam → aula 6.9 A1, A4), aula 6.10 (apuração; vender e recomprar → aula 6.10 A1, A2), aula 11.3 (imposto sobre dividendos de ações → aula 11.3 A3) |
| Fontes (internas, não narradas) | GRADE, linha 17.15 ("escolher uma regra de reinvestimento e calcular o efeito acumulado em 10 anos"; C-Pro I 2.6; vem de `06` §3; v0 9.4) · `06-tributacao-e-estrutura.md` §3 (trazida inteira, T1/T2 via o caderno): reinvestir proventos isentos (sem venda, sem imposto) como padrão; rebalancear com aportes novos no fundo abaixo do peso; realizar prejuízo para compensar; espalhar vendas não economiza (FII não tem isenção de R$ 20 mil); evitar day trade; guardar notas · Receita Federal, Perguntas e Respostas IRPF 2026, pergunta 708 (proventos não alteram o preço médio), via aula 4.6 A3 · tarifas da B3 (0,030% na compra e na venda) via aula 4.6 A1 · cota do fundo do curso a R$ 8,53 (15/12/2026) via aula 7.2 A4 e provento de R$ 0,095 (aviso de out/2026, pago em 16/11/2026) via aula 6.6 A4 · IPCA 12 meses 4,82% (dados do módulo, 15/12/2026) · PL 6.155/2026 aguardando sanção (via aula 6.9 A4; texto final [não verificado]) · caso da Bia (R$ 150.000, yield 1% ao mês, 10 anos, preço da cota constante) e da carteira de três fundos: **[exemplo]** com contas **[análise]** (`m17/`, script de simulação) · Da prática: **[análise]** |
| Caso real | O fundo do curso, com dados públicos de dezembro de 2026 (caso de estudo, não recomendação): cota de R$ 8,53 e provento de R$ 0,095. Quem tem 1.000 cotas recebe R$ 95, que compram 11 cotas novas e deixam R$ 1,17 de sobra. Repetindo isso por 12 meses, com preço e provento constantes (simplificação nossa), as 1.000 cotas viram 1.142 e o provento do mês passa de R$ 95 para R$ 108,49, sem um real novo. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-16): primeira versão (era a v0 9.4; GRADE: `06` §3). Promessas cumpridas: aula 6.10 ("reinvestir proventos e rebalancear com aportes, sem vender, é assunto de carteira, módulo 17"; `06` §3) → A3, A4. **Decisões aplicadas por recomendação (dono avalia):** GRADE D6 (Com a IA), D7 (Da prática [análise]), D8 (a regra é escolha do aluno: a aula mostra as três contas e não escolhe), D11. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um provento de R$ 95 cai na conta. Duas setas saem dele: "gastar" e "comprar mais cotas". Uma terceira seta, pontilhada, aparece entre as duas: "uma parte de cada". Uma pergunta: "e daqui a 10 anos?".

**NARRAÇÃO:**
Todo mês, o provento cai na conta, e você decide o que fazer com ele, mesmo quando não decide nada. Gastar, reinvestir, ou um pouco de cada.
Nesta aula, a regra de reinvestimento: as três regras possíveis, o que cada uma faz em dez anos, onde reinvestir e quanto isso custa.

### 2. O conceito: a regra decide o patrimônio, não o mês (≈ 1 min 50 s)

**TELA:** três trilhas, uma por regra. "**A · gastar tudo**: a renda nominal fica parada; a inflação come o poder de compra". "**B · reinvestir tudo**: o patrimônio cresce a juro composto (aula 1.1); você não gasta nada agora". "**C · reinvestir a parte da inflação, gastar o ganho real**: o patrimônio e a renda acompanham a inflação; o gasto fica constante em reais de hoje". Embaixo: "reinvestir provento é aporte sem dinheiro novo: compra cotas, não vende nada". Um selo: "escreva a regra antes; o mês não decide".

**NARRAÇÃO:**
Existem três regras básicas.
A primeira: **gastar tudo**. A renda em reais fica parada, e a inflação vai comendo o que ela compra, como você viu na aula dezessete doze.
A segunda: **reinvestir tudo**. O provento compra mais cotas, que pagam mais provento, que compra mais cotas. É o juro composto da aula um um, funcionando sem dinheiro novo. O preço: você não gasta nada agora.
A terceira fica no meio: **reinvestir só a parte da inflação** e gastar o resto, o ganho real. O patrimônio cresce junto com os preços, a renda também, e o que você gasta fica constante em reais de hoje.
Nenhuma é a certa. Mas qualquer uma é melhor do que decidir mês a mês, porque o mês sempre tem uma boa razão para gastar. A regra se escreve antes.

### 3. Exemplo real: o provento do fundo do curso comprando cotas (≈ 1 min 30 s)

**TELA:** dados de dezembro de 2026: "cota: R$ 8,53 (15/12/2026) · provento: R$ 0,095 por cota (aviso de out/2026)". Uma conta: "1.000 cotas → R$ 95 → 11 cotas novas (R$ 93,83) · sobra R$ 1,17". Uma linha do tempo de 12 meses, "[análise], preço e provento constantes": "mês 1: 1.000 cotas, R$ 95 · ... · mês 12: **1.142 cotas**, provento de **R$ 108,49** por mês". Uma etiqueta: "+14% de renda mensal, sem um real novo". Rodapé: "B3 e Fundos.NET · caso de estudo, não recomendação".

**NARRAÇÃO:**
Veja o reinvestimento com os números do fundo do curso em dezembro de 2026. A cota estava em oito reais e cinquenta e três. O provento, nove centavos e meio por cota.
Quem tem mil cotas recebe noventa e cinco reais. Isso compra onze cotas novas, e sobra um real e dezessete, porque não dá para comprar pedaço de cota.
No mês seguinte, são mil e onze cotas recebendo provento. Repita doze meses, supondo, para simplificar, que o preço e o provento não mudam. As mil cotas viram mil cento e quarenta e duas. E o provento do mês passa de noventa e cinco para cento e oito reais e quarenta e nove.
Catorze por cento a mais de renda por mês, em um ano, sem colocar um real novo. É pouco num ano. Em dez, é o que muda a vida, como a conta vai mostrar.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. "Reinvestir: patrimônio e renda futura maiores" × "renda que não é gasta hoje". Outra: "gastar: renda agora" × "renda que vale menos a cada ano".

**NARRAÇÃO:**
O que você abre mão. Reinvestir troca renda de hoje por renda maior depois. Gastar faz o contrário: dá a renda agora e deixa que a inflação a encolha. A terceira regra divide o custo: você gasta menos do que a renda no começo, e não perde poder de compra no caminho.

### 5. Da prática (≈ 20 s)

**TELA:** um cartão "[análise]": "deixe o reinvestimento no automático: um dia fixo do mês, depois de o último provento cair; a decisão fica na regra, não no humor do mês".

**NARRAÇÃO:**
Um hábito, raciocínio nosso: escolha um dia fixo do mês para reinvestir, depois que o último provento cair. Assim, a decisão fica na regra escrita, e não no humor do mês ou na notícia do dia.

### 6. Aprofundando (≈ 6 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · três regras de reinvestimento", "A2 · a conta de 10 anos, passo a passo", "A3 · reinvestir onde: no que está abaixo do peso", "A4 · custos e imposto do reinvestimento", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: três regras, e a regra se escreve antes. Agora, cinco partes: as três regras com números, a conta de dez anos, onde reinvestir, os custos e o imposto, e as crenças erradas.

#### A1 — Três regras de reinvestimento

**TELA:** a carteira da Bia, "[exemplo]": "R$ 150.000 · yield de 1% ao mês · IPCA de 4,82% ao ano (≈ 0,393% ao mês)". Três cartões com o primeiro mês: "**A · gastar tudo**: gasta R$ 1.500 · reinveste R$ 0". "**B · reinvestir tudo**: gasta R$ 0 · reinveste R$ 1.500". "**C · reinvestir a inflação**: reinveste 150.000 × 0,393% ≈ **R$ 589,59** · gasta **R$ 910,41**". Uma nota: "a parte da inflação é o que o patrimônio precisa crescer no mês para não perder poder de compra (aula 1.4 A1)". Uma variante: "D · reinvestir tudo até a renda chegar a R$ 2.000, depois gastar → 29 meses, patrimônio ≈ R$ 200.176".

**NARRAÇÃO:**
Coloque números nas três regras, com a carteira da Bia, de exemplo: cento e cinquenta mil reais, rendendo um por cento ao mês, com inflação de quatro vírgula oitenta e dois por cento ao ano, perto de zero vírgula trinta e nove por mês.
Na regra A, ela gasta os mil e quinhentos. Na B, reinveste os mil e quinhentos.
Na C, ela reinveste só o que o patrimônio precisa crescer para acompanhar a inflação: cento e cinquenta mil vezes zero vírgula trinta e nove por cento, perto de quinhentos e noventa reais. E gasta o resto, uns novecentos e dez.
Existem variantes. Uma comum: reinvestir tudo até a renda chegar a uma meta, por exemplo dois mil reais, e só então começar a gastar. Com os números da Bia, isso leva vinte e nove meses.
O cuidado com essa variante: a meta de dois mil é nominal. Depois que a Bia passa a gastar tudo, ela volta para a regra A, e a renda real começa a cair. Quem usa essa variante costuma, depois da meta, passar para a regra C.

#### A2 — A conta de 10 anos, passo a passo

**TELA:** a conta mês a mês na planilha: "patrimônio do mês seguinte = patrimônio × (1 + taxa reinvestida)" e, para a regra B, "=VF(1%;120;0;-150000)" (aula 1.1 A4). Uma tabela "[análise]", depois de 120 meses: "**A**: patrimônio R$ 150.000 · renda R$ 1.500 · em reais de hoje: **R$ 936,81**". "**B**: patrimônio R$ 495.058 · renda **R$ 4.951** · em reais de hoje: **R$ 3.092**". "**C**: patrimônio R$ 240.178 · renda R$ 2.402 · em reais de hoje: **R$ 1.500** · gasto: R$ 910 por mês, constante em reais de hoje, durante os 10 anos". Duas notas: "1% ao mês composto = 12,68% ao ano (aula 17.4 A3) · regra do 72: 72 ÷ 1 ≈ 72 meses para dobrar (exato: 69,7; aula 1.1 A3)". "Sensibilidade: yield de 10% ao ano na regra B → R$ 406.056". "Divide-se por 1,0482^10 ≈ 1,601 para ir a reais de hoje".

**NARRAÇÃO:**
Agora, dez anos. A conta é mês a mês: o patrimônio do mês seguinte é o de hoje vezes um mais a parte reinvestida. Na planilha, para a regra B, a função de valor futuro da aula um um faz tudo numa linha.
O resultado, depois de cento e vinte meses.
Na regra A, o patrimônio continua cento e cinquenta mil, a renda continua mil e quinhentos, mas em reais de hoje ela compra o que hoje compram novecentos e trinta e sete.
Na regra B, o patrimônio vai a quase quinhentos mil, e a renda a quase cinco mil por mês, uns três mil e cem em reais de hoje. A Bia dobrou o patrimônio em menos de seis anos, como a regra do setenta e dois avisava. Mas não gastou nada nesses dez anos.
Na regra C, o patrimônio vai a duzentos e quarenta mil, e a renda a dois mil e quatrocentos, que são exatamente os mesmos mil e quinhentos de hoje. E ela gastou uns novecentos e dez por mês, em reais de hoje, os dez anos inteiros.
Repare na comparação entre A e C. A regra A gasta mais no começo, mil e quinhentos contra novecentos e dez. Mas no fim dos dez anos, o gasto real da A caiu para novecentos e trinta e sete, quase igual ao da C. E daí em diante continua caindo, enquanto o da C fica parado.
Um aviso: a conta supõe yield constante e preço da cota parado. Com yield de dez por cento ao ano em vez de doze, a regra B termina em perto de quatrocentos e seis mil. A forma das curvas não muda; os números sim.

#### A3 — Reinvestir onde: no que está abaixo do peso

**TELA:** uma carteira "[exemplo]" de R$ 160.000, três fundos com alvo "40% · 30% · 30%". Hoje: "X 46% (R$ 73.600) · Y 27% (R$ 43.200) · Z 27% (R$ 43.200)". O provento do mês: "R$ 1.600". A regra (`06` §3): "o provento compra o que está abaixo do peso: R$ 800 em Y, R$ 800 em Z · X não recebe nada". Depois: "X 45,54% · Y 27,23% · Z 27,23%". Uma conta: "para chegar ao alvo de uma vez: faltam R$ 5.280 em Y e R$ 5.280 em Z (aula 17.9 A1) · só com proventos: X volta a ~40,5% em ~13 meses". Um selo: "rebalancear sem vender = sem imposto, sem custo de venda". Uma nota: "fundo abaixo do peso porque caiu? confira antes se a tese mudou (módulos 6 e 7)".

**NARRAÇÃO:**
Reinvestir em quê? A regra mais útil: no que está abaixo do peso.
Veja uma carteira de exemplo, com alvo de quarenta, trinta e trinta por cento em três fundos. O fundo X subiu e está em quarenta e seis; os outros dois, em vinte e sete.
O provento do mês, mil e seiscentos reais, vai inteiro para os dois que estão abaixo: oitocentos em cada. O X não recebe nada. A carteira se aproxima do alvo sem vender nenhuma cota.
Para voltar ao alvo de uma vez, faltariam pouco mais de cinco mil reais em cada um, a conta do peso-alvo em reais da aula dezessete nove. Só com os proventos, isso leva uns treze meses. É mais lento, mas sem imposto e sem custo de venda. Se o desvio for grande demais para esperar, um aporte de dinheiro novo faz o mesmo papel, mais rápido.
E se o desvio vier de um fundo que caiu, e não de um que subiu? A regra é a mesma: o provento vai para ele, que está abaixo do peso. Antes, confira se a queda mudou a tese do fundo, com as leituras dos módulos seis e sete. Reinvestir abaixo do peso é regra de carteira; não substitui olhar o fundo.

#### A4 — Custos e imposto do reinvestimento

**TELA:** quatro cartões. "**Custos de compra**: taxa da B3 de 0,030% em cada compra (aula 4.6 A1) · na regra B, 120 compras de 10 anos custam ≈ R$ 176 de patrimônio final · corretagem fixa de R$ 4,90 por ordem custaria ≈ R$ 1.127 · com corretagem fixa, junte os proventos e compre menos vezes". "**Fração de cota**: cota de R$ 98 e provento de R$ 1.500 → 15 cotas (R$ 1.470) · os R$ 30 esperam o próximo mês". "**Imposto**: comprar não gera imposto · reinvestir provento isento de FII: sem venda, sem imposto (`06` §3) · cada compra muda o preço médio; o provento não muda (aula 4.6 A3; Receita, P&R IRPF 2026, perg. 708) · guarde as notas". "**O que pode mudar**: a isenção do provento tem condições (aula 6.9 A1) e há projeto aprovado aguardando sanção (aula 6.9 A4) · dividendos de ações têm regra própria (aula 11.3 A3)". Rodapé: "não vender e recomprar para 'ajustar' (aula 6.10 A2)".

**NARRAÇÃO:**
Reinvestir tem custos pequenos, que se somam.
O primeiro é o custo de compra. A taxa da bolsa é de três centésimos por cento por compra. Na regra B, cento e vinte compras em dez anos custam uns cento e setenta e seis reais de patrimônio final: pouco. Mas, se a sua corretora cobrar uma taxa fixa por ordem, de uns cinco reais, o custo passa de mil reais. Nesse caso, junte os proventos e compre menos vezes.
O segundo é a fração de cota. Se a cota custa noventa e oito reais e o provento é mil e quinhentos, você compra quinze cotas, e trinta reais esperam o mês seguinte.
O terceiro é o imposto, e aqui a notícia é boa. Comprar não gera imposto. Reinvestir provento isento de fundo imobiliário não tem venda, então não tem imposto. Cada compra muda o seu preço médio, e o provento não muda, como na aula quatro seis. Guarde as notas.
E o que pode mudar: a isenção do provento tem condições, da aula seis nove, e há um projeto de lei aprovado, aguardando sanção, que mexe nessas regras. Para dividendos de ações, a regra é outra, da aula onze três. Reveja a sua regra quando a lei mudar.

#### A5 — As crenças erradas

**TELA:** quatro frases que ganham ✗. "'Reinvestir só vale com muito dinheiro' ✗ → o efeito é percentual: 1.000 cotas → 1.142 em 12 meses (§3)". "'Gastar tudo mantém a minha renda' ✗ → a renda nominal fica; a real vira R$ 937 em 10 anos (A2)". "'Reinvestir no fundo que mais subiu' ✗ → reinvestir no que está abaixo do peso rebalanceia sem vender (A3)". "'Vendo e recompro para ajustar' ✗ → venda de FII paga 20% sobre o ganho (aula 6.9 A2; aula 6.10 A2)".

**NARRAÇÃO:**
Quatro crenças erradas.
"Reinvestir só vale com muito dinheiro." O efeito é percentual: as mil cotas do exemplo viraram mil cento e quarenta e duas num ano.
"Gastar tudo mantém a minha renda." Mantém o número; o poder de compra cai para menos de dois terços em dez anos.
"Reinvisto no fundo que mais subiu." Reinvestir no que está abaixo do peso é que rebalanceia, sem vender.
"Vendo e recompro para ajustar." A venda de cota de fundo imobiliário com lucro paga vinte por cento de imposto. Reinvestir não paga.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, a conta das três regras. Depois, onde reinvestir e o custo.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Patrimônio de R$ 80.000, yield de 0,9% ao mês, inflação de 5% ao ano. Para 10 anos, calcule patrimônio, renda nominal e renda em reais de hoje com três regras: gastar tudo, reinvestir tudo, reinvestir a parte da inflação. Mostre as fórmulas da planilha". Confira: "converteu a inflação anual em mensal por raiz, não por divisão ✓ (aula 17.4 A3)"; "esqueceu de trazer para reais de hoje ✗"; "somou 0,9% × 120 meses (juro simples) ✗"; "disse que reinvestir tudo 'é sempre o melhor' ✗".

**NARRAÇÃO:**
Peça as três regras com outros números e as fórmulas. Confira três erros: esquecer de trazer o resultado para reais de hoje; fazer juro simples em vez de composto; e terminar com "reinvestir tudo é sempre o melhor". Depende de quando você precisa da renda.
Um teste rápido para o composto: a um por cento ao mês, o patrimônio dobra em uns seis anos, a regra do setenta e dois. Se a regra B da IA não chegou perto do dobro em seis anos, a conta está errada. E peça a linha de reais de hoje: sem ela, as três regras parecem melhores do que são.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "[anexo: minha carteira de exemplo com os pesos-alvo e os valores de hoje] O provento do mês é de R$ 2.300. Distribua a compra só nos fundos abaixo do peso. Depois, diga quanto custa reinvestir todo mês por 10 anos com taxa da B3 de 0,030% e com corretagem de R$ 4,90 por ordem". Confira: "comprou só nos abaixo do peso ✓"; "sugeriu vender o que está acima do peso ✗ (imposto; aula 6.10 A2)"; "comprou fração de cota ✗"; "disse que reinvestir provento gera imposto ✗".

**NARRAÇÃO:**
No aprofundamento, peça a distribuição do provento pelos fundos abaixo do peso e o custo de dez anos. Pegue três erros: sugerir vender o que está acima do peso, que gera imposto; comprar fração de cota, que não existe na bolsa; e dizer que reinvestir provento gera imposto.
Para conferir a distribuição, some os valores de compra: têm de dar o provento do mês, menos a sobra de fração. E confira o peso de cada fundo depois da compra: os que estavam abaixo devem ter se aproximado do alvo, e nenhum deve ter passado dele.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: uma carteira-modelo para viver de renda".

**NARRAÇÃO:**
Resumindo: escolha a regra antes, gastar tudo, reinvestir tudo ou reinvestir a inflação; faça a conta de dez anos em reais de hoje; reinvista no que está abaixo do peso, sem vender; e conte os custos pequenos.
Na próxima aula, junte o que este bloco ensinou numa composição de exemplo para quem quer viver de renda.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. R$ 60.000 rendendo 1% ao mês, inflação de 0,4% ao mês. Na regra C, quanto reinveste e quanto gasta no primeiro mês? *(→ A1)*
2. R$ 100.000, reinvestindo tudo a 1% ao mês por 5 anos. Qual o patrimônio, e quanto vale a renda do mês 60 em reais de hoje, com inflação de 4,82% ao ano? *(→ A2; aula 1.1 A4)*
3. Carteira de R$ 50.000, alvo 50/50 em dois fundos; hoje está R$ 28.000 e R$ 22.000. O provento é de R$ 500. Onde ele vai, e quanto falta para o alvo depois? *(→ A3)*

<details><summary>Respostas</summary>

1. Reinveste 60.000 × 0,4% = **R$ 240**; gasta 600 − 240 = **R$ 360**. (A1)
2. 100.000 × 1,01^60 ≈ **R$ 181.670**; renda do mês 60 ≈ R$ 1.817; em reais de hoje: 1.817 ÷ 1,0482^5 ≈ **R$ 1.436**. (A2)
3. Tudo no fundo de R$ 22.000 (abaixo do peso): fica 28.000 × 22.500. Nova carteira R$ 50.500, alvo R$ 25.250 cada: faltam **R$ 2.750** no segundo. (A3)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 40 min, fora do vídeo)

1. Com um valor de exemplo e um yield que você justificaria (aula 17.12 A2), monte na planilha as três regras por 120 meses: patrimônio, renda nominal e renda em reais de hoje (A2).
2. Escreva a sua regra de reinvestimento numa frase, com o dia do mês em que reinveste (§5).
3. Com os pesos-alvo de uma carteira de exemplo, distribua um provento só nos fundos abaixo do peso (A3).
4. Veja as tarifas da sua corretora e calcule o custo de reinvestir todo mês por 10 anos; decida se compra todo mês ou junta (A4).

## Frase-resumo

> **Escreva antes a sua regra de reinvestimento: gastar tudo, reinvestir tudo ou reinvestir a parte da inflação. Faça a conta de 10 anos em reais de hoje, reinvista no que está abaixo do peso, sem vender, e conte os custos pequenos.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Regra de reinvestimento | a decisão escrita do que fazer com o provento: gastar, reinvestir ou dividir |
| Parte da inflação | o quanto o patrimônio precisa crescer no mês para não perder poder de compra |
| Ganho real | o que o patrimônio rende acima da inflação; na regra C, é o que se gasta |
| Efeito acumulado | o resultado do juro composto ao longo dos anos, quando o provento compra mais cotas |
| Reinvestir abaixo do peso | usar o provento para comprar o que está abaixo do peso-alvo, rebalanceando sem vender |
| Sobra de fração | a parte do provento que não compra uma cota inteira e espera o próximo mês |
