# Aula 17.3 — As camadas: reserva, renda fixa e renda variável

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 17 · Estratégias e composição de carteiras |
| Duração-alvo | ~9,9 min de narração (≈ 1.729 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno monta a carteira em **três camadas**, na ordem — **1 · reserva de emergência** (liquidez no dia, sem oscilar), **2 · metas com data** (renda fixa casada com a data, pela régua), **3 · renda variável** (só o dinheiro sem data, de longo prazo) —, calcula quanto vai para cada camada a partir das metas, explica por que a ordem importa (cada camada protege a de cima de ser vendida no pior dia), casa um título com a data da meta, e escolhe, entre as opções, como mudar o dinheiro de camada quando uma meta se aproxima (casar desde o início, mudar de uma vez, ou mudar aos poucos), com o custo e o imposto de cada uma. |
| Pré-requisito | Aula 17.2 (o perfil limita a camada 3 → aula 17.2 A3); aula 0.4 (tamanho e lugar da reserva → aula 0.4 A1, A2, A4), aula 3.10 (qual régua para qual uso e prazo; separar pela data de uso → aula 3.10 A2, §5); usa as metas da Bia (→ aula 0.6 A1, A2, A4), o triângulo (→ aula 2.5 §2), a marcação a mercado e o título levado ao vencimento (→ aula 3.6 A2), a eleição de 2026 no Tesouro (→ aula 0.6 §3), o dia do IFIX (→ aula 6.11 §3), o imposto da venda de cota de FII (→ aula 6.9 §2), a tabela regressiva (→ aula 3.2 A1) e anos para recuperar uma queda (→ aula 7.7 A4) |
| Fontes (internas, não narradas) | GRADE 17.3 ("montar a carteira em camadas (reserva de emergência, renda fixa pela régua, renda variável) e explicar por que a ordem importa"; CPA 3 · C-Pro I 4.4; "a escrever (novo)") · GRADE L14 (camadas sem fonte própria): a ordem "reserva → objetivos com data → busca de renda" já é o "Da prática" [análise] da aula 3.10 §5, e a regra "prazo decide o tipo de investimento" é da aula 0.6 §2 e A3; esta aula as junta numa composição — **[análise]** · **CFA Institute, *Elements of an Investment Policy Statement for Individual Investors*, mai/2010**, https://rpc.cfainstitute.org/-/media/documents/article/position-paper/investment-policy-statement-individual-investors.pdf (lido 2026-12-16): 3d "Identify any requirements for maintaining liquidity" (liquidez como restrição da política) · casos reais via aulas anteriores (lidos nelas): eleição de 2026 no Tesouro (IPCA+ 2035 −9,4% de 23/10 a 26/10; aula 0.6 §3), IFIX −5,68% em 26/10/2026 e MXRF11 R$ 9,44 → 9,11 → 8,55 (aula 6.11 §3), maior queda mensal do MXRF11 desde 2021, −22,4% (aula 7.7 A3) · **carteira histórica do M17**: B3 COTAHIST 2026 (BOVA11 −10,15% e XFIX11 −2,57% em out/2026) e BCB/SGS 4391 (CDI de out/2026: +1,07%), https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2026.ZIP e https://api.bcb.gov.br/dados/serie/bcdata.sgs.4391/dados?formato=json&dataInicial=01/01/2025&dataFinal=31/12/2026 (lidos 2026-12-16) · tamanho das camadas da Bia, taxa real líquida de 6% para o título da meta, três formas de mudar de camada e as contas: **[análise]**, números **[exemplo]** · Da prática: **[análise]** |
| Caso real | **Outubro de 2026, visto por camada.** No mês da eleição, o ETF do Ibovespa caiu 10,15%, o ETF do IFIX 2,57%, e o IFIX chegou a cair 5,68% num único pregão (26/10); o MXRF11 foi de R$ 9,44 para R$ 9,11 num dia. No mesmo mês, o CDI rendeu 1,07%. Quem tinha a reserva na camada 1 atravessou o mês sem vender nada; quem guardava a reserva em fundos imobiliários e precisou do dinheiro vendeu no pior dia. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-16): primeira versão (GRADE: "a escrever (novo)"; Lacuna L14). **Promessas cumpridas:** aula 0.6 A4 ("como e quando fazer essa mudança, de uma vez ou aos poucos, já é estratégia de carteira… módulo dezessete") → A4; módulo 3 README e aula 3.10 §5 (separar o dinheiro por data de uso; a ordem reserva → objetivos com data → renda; "como montar a carteira inteira, o último módulo ensina") → §2, A1, A2; aula 3.10 A2 (régua por uso e prazo) → A3. **Decisões aplicadas por recomendação (dono avalia):** GRADE D6, D7, D8 (as três formas de mudar de camada são opções; a aula não escolhe). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** dois potes de vidro com o mesmo dinheiro, R$ 166 mil [exemplo]. O da esquerda é um bloco só, escrito "fundos imobiliários". O da direita tem três faixas empilhadas: "reserva", "metas com data", "renda variável". Um calendário vira para "26/10/2026" e um aviso pisca: "emergência: preciso de R$ 16 mil".

**NARRAÇÃO:**
Duas pessoas com o mesmo dinheiro. Uma pôs tudo em fundos imobiliários, porque pagam todo mês. A outra separou em três faixas.
Agora vem uma emergência, justo na semana em que a bolsa despenca. A primeira vende cotas no pior dia. A segunda tira da faixa de cima e não toca no resto. Nesta aula, as camadas da carteira, e por que a ordem importa.

### 2. O conceito: três camadas, de baixo para cima (≈ 1 min 50 s)

**TELA:** uma pilha de três camadas, desenhada de baixo para cima. "**1 · Reserva de emergência** · para: o imprevisto · onde: Tesouro Selic, CDB de liquidez diária (aula 0.4) · regra: sai no dia, não oscila". "**2 · Metas com data** · para: cada objetivo com data marcada · onde: renda fixa com vencimento perto da data, pela régua (aula 3.10) · regra: o dinheiro está lá, inteiro, na data". "**3 · Renda variável** · para: o dinheiro sem data, de longo prazo (renda, crescimento) · onde: FII, ações, ETFs · regra: só o que pode esperar uma queda passar, e dentro do perfil (aula 17.2)". Uma seta de baixo para cima: "cada camada só se enche depois da de baixo".

**NARRAÇÃO:**
A carteira se monta em **camadas**, de baixo para cima.
A **camada um** é a reserva de emergência, que você montou na aula zero quatro. Ela serve ao imprevisto. Fica no Tesouro Selic ou num CDB de liquidez diária de banco sólido. A regra: o dinheiro sai no dia e não oscila.
A **camada dois** são as metas com data: a viagem do ano que vem, a entrada do apartamento. Cada uma fica numa renda fixa com vencimento perto da data, pela régua da aula três dez. A regra: o dinheiro está lá, inteiro, na data.
A **camada três** é a renda variável: fundos imobiliários, ações, ETFs. Ela recebe só o dinheiro que não tem data, o de longo prazo, para renda ou crescimento. E só até onde o seu perfil permite, como a aula anterior mostrou.
A ordem é a regra mais importante: uma camada só se enche depois da de baixo. Por quê? Porque cada camada protege a de cima. A reserva existe para você nunca precisar vender a renda variável numa emergência. A camada das metas existe para a data não cair no meio de uma queda. Sem as camadas de baixo, a renda variável vira o seu caixa, e o pior dia do mercado vira o seu dia de vender.

### 3. Exemplo real: outubro de 2026, visto por camada (≈ 1 min 30 s)

**TELA:** um painel "outubro de 2026", camada por camada. "Camada 1 · CDI do mês: +1,07% · nenhum dia negativo". "Camada 2 · Tesouro IPCA+ 2035, de 23/10 a 26/10: −9,4% no preço de venda (aula 0.6 §3) · quem leva ao vencimento recebe a taxa da compra (aula 3.6 A2)". "Camada 3 · ETF do Ibovespa no mês: −10,15% · ETF do IFIX: −2,57% · IFIX em 26/10: −5,68% num pregão · MXRF11: R$ 9,44 → R$ 9,11 num dia (aula 6.11 §3)". Embaixo, as duas pessoas da abertura: "pote único: vende ~R$ 16 mil em cotas no pior dia" × "três camadas: tira da camada 1; camadas 2 e 3 intactas". Rodapé: "B3, COTAHIST; BCB/SGS 4391; Tesouro Transparente via aula 0.6 · conta nossa [análise] · casos de estudo, não recomendação".

**NARRAÇÃO:**
Outubro de 2026, o mês do segundo turno, visto camada por camada.
Na camada um, o CDI rendeu um vírgula zero sete por cento no mês, sem nenhum dia negativo.
Na camada dois, o título do Tesouro atrelado à inflação com vencimento em 2035 perdeu nove vírgula quatro por cento do preço de venda num fim de semana, como você viu na aula zero seis. Mas quem casou o título com a data e leva até o vencimento recebe a taxa da compra; o preço do meio do caminho não importa.
Na camada três, o ETF do Ibovespa caiu dez por cento no mês, o ETF do IFIX caiu dois e meio, e o IFIX chegou a cair quase seis por cento num único pregão. O fundo do curso foi de nove e quarenta e quatro para nove e onze num dia.
Agora as duas pessoas da abertura. Quem tinha tudo em fundos imobiliários e precisou de dezesseis mil reais vendeu cotas nessa semana. Quem tinha as camadas tirou da reserva, que rendeu o CDI, e não vendeu nada. Mesmo dinheiro, mesmo mês. A diferença foi a ordem.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. "Camadas 1 e 2 cheias: uma parte do dinheiro rende 'só' o CDI ou a taxa do título" × "tudo na camada 3: mais renda média, e o risco de vender no pior dia".

**NARRAÇÃO:**
O que você abre mão. A reserva e as metas com data rendem "só" o CDI ou a taxa do título; dinheiro que poderia estar buscando mais. É o canto da rentabilidade que a reserva abandona de propósito, como no triângulo da aula dois cinco. Em troca, a camada três nunca precisa ser vendida às pressas.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "dê nome a cada camada na corretora (contas ou etiquetas separadas) e nunca pague uma meta com dinheiro da camada de cima".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: separe as camadas de verdade, em aplicações com nome, e nunca pague uma meta com o dinheiro da camada de cima. Camada que se mistura na cabeça se mistura no extrato.

### 6. Aprofundando (≈ 6 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · montar as camadas, com números", "A2 · por que a ordem importa", "A3 · a camada do meio: casar o título com a data", "A4 · a meta que se aproxima: mudar de camada", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: três camadas, de baixo para cima. Agora, cinco partes: as contas de cada camada, o custo de inverter a ordem, como casar um título com a data, o que fazer quando a meta se aproxima, e as crenças erradas.

#### A1 — Montar as camadas, com números

**TELA:** a planilha das camadas da Bia [exemplo]. "Camada 1 · reserva: 6 × R$ 2.730 = R$ 16.380 (aula 0.4 A1) · Tesouro Selic ou CDB de liquidez diária". "Camada 2 · viagem dez/2027: R$ 6.000 → curto e perto: fica com a reserva, em liquidez diária · entrada do apartamento dez/2031: R$ 50.000 de hoje → R$ 63.269 na data (aula 0.6 A2) → quanto pôr hoje num título que rende ~6% real líquido ao ano [exemplo]: 50.000 ÷ 1,06⁵ ≈ R$ 37.363". "Camada 3 · o dinheiro sem data: R$ 150.000 (as camadas 1 e 2 já têm dinheiro próprio, separado: R$ 16.380 + R$ 6.000 + R$ 37.363) · finalidade: renda (e crescimento da aposentadoria) · limite: o perfil (aula 17.2 A3)". Uma barra empilhada com as três cores. Rodapé: "contas nossas [análise]; a taxa de 6% real líquida é exemplo: a do dia está no site do Tesouro (aula 3.8)".

**NARRAÇÃO:**
As camadas saem das metas, de baixo para cima. Vamos montar as da Bia, com valores de exemplo.
**Camada um.** A reserva: seis meses de custo essencial, dezesseis mil trezentos e oitenta reais, como na aula zero quatro. Ela já está pronta, separada.
**Camada dois.** Uma meta por linha. A viagem de seis mil reais é em dezembro de 2027, perto demais para um título longo: fica junto da reserva, em liquidez diária, mas numa aplicação com outro nome. A entrada do apartamento são cinquenta mil reais de hoje em dezembro de 2031. Quanto pôr hoje? Se um título com vencimento perto dessa data render, por exemplo, seis por cento ao ano acima da inflação, já descontado o imposto, a conta é cinquenta mil dividido por um vírgula zero seis elevado a cinco: uns trinta e sete mil e quatrocentos reais. Em valores de hoje, eles viram os cinquenta mil. A Bia já separou esse dinheiro, e o da viagem, fora da carteira de renda.
**Camada três.** O que sobra depois das camadas de baixo: os cento e cinquenta mil reais que a Bia juntou além da reserva e das metas com data. Esse é o dinheiro sem data. É dele que sai a renda que a Bia quer, e o crescimento para a aposentadoria. E é aqui que o perfil manda: se a Bia fosse conservadora, nem tudo isso poderia ir para a renda variável.
Repare que a camada três é a sobra, não o ponto de partida.

#### A2 — Por que a ordem importa

**TELA:** duas linhas do tempo, outubro a dezembro de 2026 [exemplo com preços reais do MXRF11]. "Pote único: precisa de R$ 16.380 em 26/10 → vende cotas a R$ 9,11 → em 14/12 essas cotas valeriam R$ 8,55, mas o dinheiro já saiu; pior: se a emergência fosse em 14/12, venderia 1.916 cotas em vez das 1.736 que bastavam em 23/10 (R$ 16.380 ÷ 9,44)". "Três camadas: tira R$ 16.380 da reserva; zero cotas vendidas". Um cartão: "queda que não precisa ser vendida pode esperar; queda vendida vira perda (anos para recuperar ≈ queda ÷ prêmio, aula 7.7 A4: −10% com prêmio de 1,5 ponto ≈ 6,7 anos)". Rodapé: "preços B3 via aula 6.11 §3; contas nossas [análise]".

**NARRAÇÃO:**
Por que a ordem importa? Porque uma queda que você não precisa vender pode esperar; uma queda que você precisa vender vira perda.
Faça a conta com os preços reais do fundo do curso. Para levantar dezesseis mil trezentos e oitenta reais, na sexta antes da eleição, bastavam mil setecentas e trinta e seis cotas, a nove e quarenta e quatro. Se a emergência caísse em meados de dezembro, a oito e cinquenta e cinco, seriam mil novecentas e dezesseis cotas. Cento e oitenta cotas a mais saindo da sua renda para sempre, só por causa do dia.
E lembre da conta da aula sete sete: uma queda de dez por cento, num fundo que paga um ponto e meio acima da régua, leva uns seis anos e meio de prêmio para ser paga. Vender no fundo transforma uma oscilação em anos de renda perdida.
A camada de baixo não é dinheiro preguiçoso. É o seguro que deixa a camada de cima esperar.

#### A3 — A camada do meio: casar o título com a data

**TELA:** uma linha do tempo com três metas e, embaixo de cada uma, um título com o vencimento logo antes. "Meta dez/2031 → título com vencimento em 2031 (ou o mais próximo antes)". Três regras. "1 · Vencimento perto e antes da data, nunca muito depois: depois, você teria de vender a preço de mercado (aula 3.6 A2)". "2 · Para uma data única, prefira título sem juros semestrais: tudo chega junto, no vencimento (aula 3.4)". "3 · Real com real: meta em valores de hoje → título atrelado à inflação; meta em reais fixos (ex.: um boleto) → prefixado (aula 3.10 A2, A3)". Rodapé: "onde ver os vencimentos e as taxas do dia: site do Tesouro Direto, aula 3.8 A1".

**NARRAÇÃO:**
A camada do meio tem uma técnica: **casar** o título com a data.
Primeira regra: escolha um vencimento perto da data da meta, e antes dela, nunca muito depois. Se o título vence depois da data, você vai ter de vender antes, ao preço do dia, e aí a marcação a mercado da aula três seis volta a importar.
Segunda: para uma meta com data única, prefira o título que paga tudo no vencimento, sem juros semestrais. Os juros semestrais, da aula três quatro, servem a quem quer renda no caminho; aqui, você quer o dinheiro junto, na data.
Terceira: real com real. Se a meta está em valores de hoje, como a entrada do apartamento, um título atrelado à inflação acompanha o preço do que você quer comprar. Se a meta é um valor fixo em reais, como uma parcela já combinada, um prefixado trava o número exato.
Os vencimentos e as taxas do dia estão no site do Tesouro Direto, como na aula três oito.

#### A4 — A meta que se aproxima: mudar de camada, de uma vez ou aos poucos

**TELA:** o problema: "R$ 60.000 na camada 3 para uma meta de dez/2028 [exemplo] · faltam 2 anos: a meta virou curto prazo (aula 0.6 A4)". Três opções, cada uma com um prós/contras. "**(a) Casar desde o início** · pôr o dinheiro da meta direto na camada 2 · + nunca precisa mudar · − abre mão do retorno da renda variável no caminho". "**(b) Mudar de uma vez** · na data-gatilho (ex.: 2 anos antes), vender e pôr num título que vence na data · + simples, uma venda só · − se o gatilho cair numa queda de 10%, perde R$ 6.000 de uma vez". "**(c) Mudar aos poucos** · ex.: ¼ por semestre nos 2 últimos anos (R$ 15.000 por vez) · + uma queda no gatilho atinge só ¼: R$ 1.500 · − quatro vendas, quatro apurações de imposto". Rodapé: "imposto de cada venda: FII 20% sobre o lucro (aula 6.9 §2); Tesouro e CDB pela tabela regressiva (aula 3.2 A1) · opções [análise]: a escolha é sua (e vai para a política, no fim do módulo)".

**NARRAÇÃO:**
Esta é a pergunta que a aula zero seis deixou para cá: quando uma meta se aproxima, como mudar o dinheiro de camada?
Imagine sessenta mil reais na renda variável para uma meta de dezembro de 2028. Faltam dois anos: a meta virou curto prazo. Há três caminhos, e a aula não escolhe por você.
**Casar desde o início.** O dinheiro da meta nunca vai para a camada três; já nasce num título com a data. Você nunca precisa mudar, e abre mão do que a renda variável poderia render no caminho.
**Mudar de uma vez.** Numa data-gatilho, por exemplo dois anos antes, você vende tudo e compra um título que vence na data. É simples. Mas, se o gatilho cair numa semana de queda de dez por cento, você perde seis mil reais de uma vez.
**Mudar aos poucos.** Por exemplo, um quarto a cada semestre nos dois últimos anos, quinze mil por vez. Uma queda no dia de uma das vendas atinge só um quarto: mil e quinhentos reais. Em troca, são quatro vendas, e cada uma tem o seu imposto: vinte por cento sobre o lucro na cota de fundo imobiliário, como na aula seis nove; a tabela regressiva no título que você comprar.
A regra que você escolher entra por escrito na sua política de investimento, no fim do módulo, para não ser decidida no susto.

#### A5 — As crenças erradas

**TELA:** quatro frases que ganham ✗. "'Fundo imobiliário serve de reserva: paga todo mês'". "'Dinheiro parado na reserva é desperdício'". "'Renda variável não tem data, então nunca preciso vender'". "'Tesouro é tudo igual: o IPCA+ 2035 serve de reserva'". Ao lado: "out/2026: −5,68% num dia"; "a reserva é o seguro da camada 3"; "sem as camadas 1 e 2, a vida escolhe a data"; "−9,4% num fim de semana (aula 0.6 §3)".

**NARRAÇÃO:**
Quatro crenças erradas.
"Fundo imobiliário serve de reserva, porque paga todo mês." Pagar todo mês não quer dizer que dá para sacar no dia sem perder. O IFIX caiu quase seis por cento num único dia de outubro.
"Dinheiro parado na reserva é desperdício." Ele rende o CDI, e faz um trabalho que não aparece no extrato: deixa a camada de cima esperar a queda passar.
"Renda variável não tem data, então nunca preciso vender." Você não escolhe a data da emergência. Sem as camadas de baixo, a vida escolhe por você.
"Tesouro é tudo igual: o título de 2035 serve de reserva." Na eleição, ele perdeu nove vírgula quatro por cento num fim de semana. A reserva fica no título pós-fixado, que acompanha a Selic e quase não oscila.

### 7. Com a IA (≈ 1 min 20 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, montar as camadas. Depois, planejar a mudança de uma meta.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Meu custo essencial é [R$ X]; minhas metas são [lista com valor de hoje e data]; tenho [R$ Y]. Monte as três camadas, na ordem: reserva, metas com data, renda variável. Mostre as contas. Não cite produtos pelo nome". Confira: "reserva primeiro, com o número de meses ✓"; "pôs a meta de 1 ano em renda variável ✗"; "calculou a camada 3 primeiro e 'encaixou' o resto ✗ (a camada 3 é a sobra, A1)".

**NARRAÇÃO:**
Dê à IA o seu custo essencial, as metas com valor e data, e o total, e peça as três camadas, na ordem, com as contas e sem nomes de produtos. Dois erros típicos: pôr uma meta de um ano na renda variável, e começar pela camada três, deixando as outras com o que sobra.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Tenho [R$ Z] em renda variável para uma meta em [data, 2 anos]. Compare as três formas de mudar de camada (casar desde o início não vale mais; compare de uma vez × aos poucos) num cenário de queda de 10% no dia da primeira venda. Inclua o imposto de cada venda e diga qual título casa com a data". Confira: "perda no cenário: toda × só a fração vendida ✓"; "IR de cota de FII com isenção de R$ 20 mil por mês ✗ (essa isenção é de ações, não de FII: aula 6.9 §2)"; "sugeriu título com vencimento depois da data ✗ (A3)".

**NARRAÇÃO:**
No aprofundamento, peça a comparação entre mudar de uma vez e aos poucos, num cenário de queda no dia da primeira venda, com o imposto. Dois erros para pegar: aplicar ao fundo imobiliário a isenção de vinte mil reais por mês, que é das ações, e sugerir um título que vence depois da data da meta.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próximo bloco: a matemática da carteira · próxima aula: o retorno de uma carteira".

**NARRAÇÃO:**
Resumindo: a carteira se monta de baixo para cima — reserva, metas com data casadas com títulos, e só então a renda variável, com o dinheiro sem data —, porque cada camada protege a de cima de ser vendida no pior dia.
Na próxima aula começa a matemática da carteira: como calcular o retorno de um conjunto de investimentos.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Uma pessoa tem R$ 90 mil, custo essencial de R$ 3.000, nenhuma reserva, e uma meta de R$ 20 mil daqui a 3 anos (valor de hoje). Supondo 6% real líquido ao ano no título da meta e reserva de 6 meses, quanto sobra para a camada 3? *(→ A1)*
2. Uma meta é daqui a 4 anos. O título disponível mais próximo vence 2 anos depois da meta. Por que isso é um problema? *(→ A3)*
3. Faltando 2 anos para a meta, você tem R$ 40 mil em renda variável para ela. Compare "mudar de uma vez" e "um quarto por semestre" se o mercado cair 12% no dia da primeira venda. *(→ A4)*

<details><summary>Respostas</summary>

1. Reserva: 6 × 3.000 = R$ 18.000. Meta: 20.000 ÷ 1,06³ ≈ R$ 16.792. Camada 3: 90.000 − 18.000 − 16.792 ≈ **R$ 55.208**. (A1)
2. Na data da meta, o título ainda não venceu: você teria de vendê-lo ao preço do dia, sujeito à marcação a mercado; a taxa da compra só se cumpre no vencimento. Prefira um vencimento perto e antes da data. (A3; aula 3.6 A2)
3. De uma vez: perde 12% de R$ 40 mil = **R$ 4.800**. Aos poucos: a queda atinge só o primeiro quarto, R$ 10 mil → **R$ 1.200** (as outras vendas acontecem em outros dias). Em troca, quatro vendas e quatro apurações de imposto. (A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 40 min, fora do vídeo) — o exercício do módulo, parte 3

1. Com as suas metas (exercício da aula 17.1) e o seu custo essencial (aula 0.4), monte as três camadas com as contas (A1).
2. Para cada meta com data, procure no site do Tesouro Direto o título com vencimento mais próximo e antes da data, e anote a taxa do dia (A3; aula 3.8 A1).
3. Para cada meta que hoje está na renda variável, escreva qual das três formas de mudar de camada você vai usar, e o gatilho (A4).
4. Os seus números ficam com você; o que vai para a política, no fim do módulo, é a regra.

## Frase-resumo

> **A carteira se monta de baixo para cima: reserva, metas com data casadas com títulos, e só então a renda variável, com o dinheiro sem data. Cada camada protege a de cima de ser vendida no pior dia.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Camada | faixa da carteira com uma função e uma regra própria |
| Camada 1 · reserva | o dinheiro do imprevisto: sai no dia, não oscila |
| Camada 2 · metas com data | renda fixa com vencimento perto e antes da data de cada meta |
| Camada 3 · renda variável | o dinheiro sem data, de longo prazo, dentro do perfil |
| Casar o título com a data | escolher um vencimento perto e antes da meta, para receber a taxa da compra sem depender do preço do dia |
| Data-gatilho | o momento, escrito antes, em que o dinheiro de uma meta muda de camada |
| Mudar aos poucos | transferir uma fração por período, para que uma queda atinja só parte do dinheiro |
