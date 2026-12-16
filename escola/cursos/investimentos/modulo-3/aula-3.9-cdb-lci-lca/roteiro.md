# Aula 3.9 — CDB, LCI e LCA: a renda fixa privada

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 3 · Renda fixa e Tesouro: a régua |
| Duração-alvo | ~11,6 min de narração (≈ 2037 palavras a ~175 palavras/min; sem teto: o básico e depois a seção narrada "Aprofundando") |
| Objetivo | Ao final, o aluno diferencia Tesouro, CDB, LCI e LCA por devedor, garantia, imposto e liquidez; compara uma LCI ou LCA isenta com um CDB tributado pelo equivalente bruto, no mesmo prazo; sabe o que muda se o PL 6.155/2026 for sancionado; julga uma taxa muito acima das outras como preço de risco de crédito e confere o emissor antes de aplicar; e decide pela liquidez antes da taxa quando o dinheiro pode ser preciso a qualquer hora. |
| Pré-requisito | Aulas 3.2 (tabela do IR e equivalente bruto, → aula 3.2 A1, A4) e 2.8 (o que o FGC cobre e os limites, → aula 2.8 A1, A2, A3); usa % do CDI (→ aula 2.3 A2), risco de crédito (→ aula 2.6 A2), liquidez no tempo e no preço (→ aula 2.5 A1), emissor × quem vende (→ aula 2.1 A5) e o caso Master (→ aula 0.4 §3) |
| Fontes (internas, não narradas) | Caderno `M3-renda-fixa-e-tesouro.md` §7 (CDB, LCI, LCA; isenção; carência; PL 6.155/2026), §7.1 (LCI de 90% do CDI = 12,29% isento = 14,45% bruto ≈ 106% do CDI; com o PL, 11,67%), §7.3 (risco de crédito; caso Master: liquidação em 18/11/2025, Atos do Presidente do BC nº 1.369, 1.371, 1.372 e 1.373; FGC paga a partir de 17/01/2026, ~800 mil credores, R$ 40,6 bilhões), §7.4 (liquidez; "taxa maior é sempre melhor"), pausa do §7, banco P6, P21, P22, P23 e T3 · Lei 11.033/2004, art. 1º (tabela do IR) e art. 3º, II e IV (isenção de LCI e LCA para pessoa física): https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2004/lei/L11033.htm (lido 2026-12-15) · B3, Comunicado Externo 016/2025-VPC, 23/05/2025 (prazo mínimo de 6 meses para LCI e LCA não atreladas a índice de preços, emitidas a partir de 23/05/2025, Res. CMN 5.215/2025): https://www.b3.com.br/data/files/63/43/8C/0B/43FF69106B8BCB69AC094EA8/CE%20016-2025-VPC%20PLATAFORMA%20NOME%20BALCAO%20B3_LCA_LCI.pdf (lido 2026-12-15) · PL 6.155/2026 (5% de IR na fonte em LCI e LCA emitidas a partir de 2027; aguarda sanção até 04/01/2027): Senado, https://www12.senado.leg.br/noticias/materias/2026/12/11/ajuste-fiscal-que-taxa-big-techs-vai-a-sancao · Câmara, https://www.camara.leg.br/noticias/1328526-camara-conclui-votacao-de-projeto-do-ajuste-fiscal-que-taxa-big-techs-texto-segue-para-sancao · ficha https://www.camara.leg.br/proposicoesWeb/fichadetramitacao?idProposicao=2662639 (via `02` §7, lidos 2026-12-15) · FGC, comunicado de 17/01/2026 (link no caderno §7.3) · Agência Brasil, 18/11/2025 (link no caderno §7.3) · contas com prazo (LCI × CDB de 181–360 dias e de mais de 720 dias; LCI com o PL em % do CDI): [conta nossa] · "taxa alta é preço de risco": [análise] |
| Caso real | O Banco Master (2025–2026), agora pela lente de quem escolhe o CDB: a taxa acima das outras era o preço do risco; liquidação em 18/11/2025; FGC só a partir de 17/01/2026; acima de R$ 250 mil por conglomerado, sem garantia. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): reescrita do caderno C-M3 §7, §7.1, §7.3, §7.4 (GRADE). O §7.2 (FGC × Tesouro) foi para a aula 2.8 e aqui só é apontado. Fato novo conferido: prazo mínimo de 6 meses de LCI/LCA (B3 CE 016/2025). Formato com Da prática em §5, Aprofundando em §6 e Com a IA em §7 (IA1, IA2), por mudança do dono de 2026-12-15. Decisões aplicadas por recomendação (dono avalia): D6 ("Com a IA"), D7 ("Da prática" [análise]). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** três ofertas lado a lado, marcadas "[exemplo]": "CDB Banco A · 100% do CDI · liquidez diária", "LCI Banco B · 90% do CDI · vence em 2 anos · isenta de IR", "CDB Banco C · 125% do CDI · só no vencimento, em 4 anos". Uma pergunta por cima: "qual rende mais? Qual é mais arriscada? Qual devolve o dinheiro amanhã?".

**NARRAÇÃO:**
Três ofertas na tela do aplicativo. Um CDB de cem por cento do CDI, com resgate a qualquer dia. Uma LCI de noventa por cento do CDI, sem imposto. E um CDB de cento e vinte e cinco por cento do CDI, que só devolve o dinheiro daqui a quatro anos. Qual é a melhor? A resposta depende de três perguntas que esta aula ensina: quanto sobra depois do imposto, quem deve, e quando o dinheiro volta.

### 2. O conceito: emprestar a um banco (≈ 1 min 40 s)

**TELA:** duas setas. "Tesouro: você empresta ao governo federal". "CDB, LCI, LCA: você empresta a um banco". Depois, três cartões. "CDB (Certificado de Depósito Bancário): o banco usa o dinheiro como quiser · paga IR pela tabela (aula 3.2)". "LCI (Letra de Crédito Imobiliário): o banco empresta ao setor imobiliário · isenta de IR para pessoa física". "LCA (Letra de Crédito do Agronegócio): o banco empresta ao agronegócio · isenta de IR para pessoa física". Rodapé: "Lei 11.033/2004, art. 3º, II e IV · os três têm FGC até o limite (aula 2.8)".

**NARRAÇÃO:**
No Tesouro, você empresta ao governo. Na **renda fixa privada**, você empresta a uma empresa. A mais comum para quem começa é o banco, e ela vem em três nomes.
O **CDB**, certificado de depósito bancário. O banco pega o seu dinheiro, usa como quiser, e paga juros, quase sempre um percentual do CDI: "cem por cento do CDI", como você viu no módulo dois. O ganho paga imposto de renda pela mesma tabela do Tesouro, que cai com o tempo.
A **LCI** e a **LCA**, letras de crédito imobiliário e do agronegócio. O banco também pega o seu dinheiro, mas tem de usar uma parte dele em empréstimos para o setor imobiliário ou para o agronegócio. Em troca de ajudar esses setores, a lei dá um presente a quem aplica: para a pessoa física, o rendimento da LCI e da LCA é **isento de imposto de renda**. Está na lei onze mil e trinta e três, de 2004, artigo terceiro.
Os três têm a mesma garantia: o FGC, até duzentos e cinquenta mil reais por pessoa por conglomerado, como a aula dois ponto oito mostrou. E os três têm o mesmo devedor: o banco que emitiu, não o aplicativo onde você comprou.
Por isso, para escolher entre eles, são sempre as mesmas três perguntas. Quanto sobra depois do imposto? Quem deve, e com que risco? E quando o dinheiro volta?

### 3. Exemplo real: o Banco Master, pela lente da taxa (≈ 1 min 20 s)

**TELA:** uma linha do tempo. "Antes: CDBs com taxas bem acima das dos outros bancos". "18/11/2025: Banco Central decreta a liquidação extrajudicial do Banco Master, do Banco Master de Investimento, do Banco Letsbank e da Master Corretora (Atos do Presidente do BC nº 1.369, 1.371, 1.372 e 1.373)". "17/01/2026: FGC começa a pagar · ~800 mil credores · R$ 40,6 bilhões (FGC, comunicado de 17/01/2026)". Três etiquetas: "a taxa alta era o preço do risco", "quase dois meses sem o dinheiro", "acima de R$ 250 mil no conglomerado: sem garantia".

**NARRAÇÃO:**
Você já conhece o caso Master, da aula de reserva e da aula do FGC. Aqui, ele ensina uma coisa nova: como olhar a taxa de um CDB.
O Master vendia CDBs com taxas bem acima das dos outros bancos. Muita gente comprou por isso: "paga mais, e tem FGC". Em dezoito de novembro de 2025, o Banco Central decretou a liquidação do banco e de outras três empresas do grupo. O FGC só começou a pagar em dezessete de janeiro de 2026, a cerca de oitocentos mil credores, num total de quarenta bilhões e seiscentos milhões de reais.
Três lições. Primeira: a taxa alta não era um presente. Era o preço que o banco pagava porque tinha mais dificuldade de conseguir dinheiro: o **preço do risco de crédito**. Segunda: o FGC cobriu até o limite, mas o dinheiro ficou parado quase dois meses; quem tinha ali a reserva de emergência ficou sem ela. Terceira: quem tinha mais de duzentos e cinquenta mil no mesmo conglomerado ficou com o excedente sem garantia, esperando o que sobrar da massa do banco.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado, "mais taxa" e "isenção de IR". Do outro, "risco do banco emissor" e "dinheiro preso até o vencimento ou na carência". Rodapé: "o Tesouro Selic devolve no dia; muita LCI só no vencimento".

**NARRAÇÃO:**
A renda fixa privada costuma pagar mais que o Tesouro do mesmo prazo, e a LCI e a LCA ainda são isentas. O preço disso aparece em dois lugares. No **risco**: o devedor é um banco, e bancos quebram; o FGC protege até um limite e com demora. E na **liquidez**: muito CDB, LCI e LCA só devolvem o dinheiro no vencimento, ou depois de uma carência. A taxa maior quase sempre vem com uma dessas duas contas a pagar.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "antes de olhar a taxa, leia o nome do emissor e a data em que o dinheiro volta".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: na tela de uma oferta, leia a taxa por último. Primeiro o nome do emissor, depois a data em que o dinheiro volta. Se uma das duas não serve para aquele dinheiro, a taxa não importa.

### 6. Aprofundando (≈ 6 min 30 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · o CDB por dentro", "A2 · LCI e LCA: isenção, prazo mínimo e a lei nova", "A3 · comparar isento com tributado", "A4 · risco de crédito: taxa alta é preço de risco", "A5 · liquidez, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: CDB, LCI e LCA são empréstimos a um banco; a LCI e a LCA são isentas para a pessoa física; e a escolha depende do imposto, do devedor e do prazo. Agora, cinco partes. O CDB por dentro. As regras da LCI e da LCA, incluindo uma lei que pode mudar tudo em 2027. A conta para comparar isento com tributado. Como julgar o risco de crédito. E a liquidez, com as crenças erradas.

#### A1 — O CDB por dentro

**TELA:** uma ficha de CDB com cinco campos: "emissor", "remuneração", "vencimento", "liquidez", "garantia". Três formas de remuneração: "% do CDI (pós)", "taxa fixa, ex.: 13% ao ano (pré)", "IPCA + taxa (híbrido)". Dois exemplos marcados "[exemplo]": "CDB liquidez diária, 100% do CDI: resgata quando quiser, pelo aplicado + rendimento" e "CDB 110% do CDI, só no vencimento em 2 anos: dinheiro preso até lá". Embaixo, a conta: "100% do CDI por 2 anos: 13,65% × 0,85 = 11,60% líquido (aproximado, aula 3.2)".

**NARRAÇÃO:**
Um CDB tem cinco campos que você precisa ler: o emissor, a remuneração, o vencimento, a liquidez e a garantia.
A **remuneração** vem numa das três formas do módulo dois. Pós-fixada, como cem por cento do CDI, a mais comum. Prefixada, como treze por cento ao ano. Ou híbrida, como IPCA mais uma taxa.
A **liquidez** é o campo que mais engana. Existe o CDB de **liquidez diária**: você resgata quando quiser e recebe o valor aplicado mais o rendimento até ali. E existe o CDB que só paga **no vencimento**: o dinheiro fica preso até a data. Para prender o seu dinheiro, o banco costuma pagar mais. Um CDB de cento e dez por cento do CDI por dois anos, sem resgate antes, paga mais que um de cem por cento com liquidez diária justamente por isso.
O **imposto** segue a tabela da aula três ponto dois: vinte e dois e meio por cento até cento e oitenta dias, caindo até quinze por cento acima de setecentos e vinte. Um CDB de cem por cento do CDI, levado por mais de dois anos, deixa uns onze vírgula sessenta por cento ao ano no bolso, com o CDI a treze vírgula sessenta e cinco.

#### A2 — LCI e LCA: isenção, prazo mínimo e a lei nova

**TELA:** três blocos. "Isenção: rendimento de LCI e LCA isento de IR para pessoa física (Lei 11.033/2004, art. 3º, II e IV)". "Prazo mínimo: LCI e LCA não atreladas a índice de preços, emitidas desde 23/05/2025: vencimento mínimo de 6 meses (Res. CMN 5.215/2025; B3, CE 016/2025) · carência: prazo antes do qual não se resgata". Um alerta: "PL 6.155/2026: 5% de IR na fonte em LCI e LCA emitidas a partir de 2027 · emitidas até 31/12/2026 seguem isentas · aguarda sanção até 04/01/2027 · confira a situação antes de comparar".

**NARRAÇÃO:**
Três regras da LCI e da LCA.
A primeira é a **isenção**: para a pessoa física, o rendimento não paga imposto de renda. É por isso que elas pagam um percentual do CDI menor que o CDB, e mesmo assim podem render mais no bolso.
A segunda é o **prazo**. LCI e LCA não são feitas para resgate no dia seguinte. Desde vinte e três de maio de 2025, uma regra do Conselho Monetário Nacional exige que as que não são corrigidas por um índice de preços tenham vencimento de, no mínimo, seis meses. E muitas têm **carência**: um prazo, que aparece na oferta, antes do qual você não consegue resgatar. Para a reserva de emergência, isso é decisivo.
A terceira é uma mudança em curso. Em dezembro de 2026, o Congresso aprovou o projeto de lei seis mil cento e cinquenta e cinco, que cria um imposto de cinco por cento na fonte sobre LCI e LCA emitidas a partir de 2027. As emitidas até o fim de 2026 seguem isentas. Na data desta aula, o projeto aguarda sanção, com prazo até quatro de janeiro de 2027. Antes de comparar uma LCI nova, confira se a lei foi sancionada e como ficou.

#### A3 — Comparar isento com tributado

**TELA:** a fórmula da aula 3.2: "equivalente bruto = taxa isenta ÷ (1 − alíquota)". Caso 1: "LCI 90% do CDI (CDI 13,65%) = 12,29% isento → ÷ 0,85 = 14,46% → ÷ 13,65% ≈ 106% do CDI (CDB de mais de 2 anos)". Caso 2, mesmo prazo curto: "LCI de 9 meses → CDB de 181–360 dias paga 20% de IR → 12,29 ÷ 0,80 = 15,37% ≈ 113% do CDI". Caso 3, com o PL: "LCI nova 90% do CDI: 12,29% × 0,95 = 11,68% líquido → ÷ 0,85 ≈ 101% do CDI" [análise sobre o texto do PL].

**NARRAÇÃO:**
Como comparar uma LCI que paga noventa por cento do CDI com um CDB? Com a conta do equivalente bruto, da aula três ponto dois: a taxa isenta dividida por um menos a alíquota.
Com o CDI a treze vírgula sessenta e cinco, noventa por cento dá doze vírgula vinte e nove por cento, isento. Contra um CDB de mais de dois anos, que paga quinze por cento de imposto: doze vírgula vinte e nove dividido por zero vírgula oitenta e cinco dá catorze vírgula quarenta e seis. Isso é cerca de cento e seis por cento do CDI. Ou seja: essa LCI empata com um CDB de cento e seis por cento do CDI.
Agora um detalhe que muda a conta: o **prazo**. Use a alíquota do prazo em que você vai ficar. Se a LCI vence em nove meses, o CDB do mesmo prazo pagaria vinte por cento de imposto, não quinze. Doze vírgula vinte e nove dividido por zero vírgula oitenta: quinze vírgula trinta e sete, uns cento e treze por cento do CDI. Quanto mais curto o prazo, mais vale a isenção.
E, se o projeto de lei for sancionado, uma LCI nova de noventa por cento do CDI paga cinco por cento de imposto: doze vírgula vinte e nove vezes zero vírgula noventa e cinco, onze vírgula sessenta e oito líquido. Contra um CDB longo, isso equivale a uns cento e um por cento do CDI. A vantagem quase some. Esta última conta é análise nossa sobre o texto aprovado.

#### A4 — Risco de crédito: taxa alta é preço de risco

**TELA:** uma régua de taxas de CDB do mesmo prazo e indexador, marcada "[exemplo]": "bancos grandes: 95–100% do CDI · médios: 105–115% · um ponto fora da curva: 130%". Uma lupa sobre o 130%: "por que este paga tanto?". Um checklist de quatro itens: "1. quem é o emissor (nome na oferta; aula 2.1 A5)", "2. é autorizado pelo Banco Central? (aula 2.1 A5)", "3. a que conglomerado pertence, e quanto já tenho nele? (aula 2.8 A2)", "4. a taxa está muito acima das outras de mesmo prazo e indexador?".

**NARRAÇÃO:**
O **risco de crédito** é o risco de quem pegou o dinheiro não pagar. Você viu o conceito no módulo dois. Aqui, a pergunta é prática: como perceber o risco num CDB?
O sinal mais simples é a própria taxa. É análise nossa, mas a lógica é a do mercado: um banco que paga muito mais que os outros, pelo mesmo prazo e no mesmo indexador, em geral está com mais dificuldade de captar dinheiro, e precisa pagar mais para atrair. A taxa alta é o **preço** desse risco. Ela não diz que o banco vai quebrar. Diz que o mercado está cobrando mais para emprestar a ele.
Antes de aplicar, quatro passos. Um: leia o nome do **emissor** na oferta; é ele quem deve, não a corretora nem o aplicativo. Dois: confira se ele é autorizado pelo Banco Central. Três: veja a que **conglomerado** ele pertence e quanto você já tem nesse grupo, porque o limite do FGC é por conglomerado. Quatro: compare a taxa com as de outros bancos no mesmo prazo e indexador; se uma está muito fora da curva, pergunte por quê.
E se você já tem muito num banco? O limite do FGC é de duzentos e cinquenta mil reais por pessoa por conglomerado. Quem passa disso fica, no excedente, como credor comum do banco quebrado. Como dividir dinheiro entre emissores é assunto de carteira, que o curso ensina no último módulo.

#### A5 — Liquidez, e as crenças erradas

**TELA:** uma tabela "quando o dinheiro volta": "Tesouro Selic: no dia, praticamente sem perda" · "Tesouro Prefixado e IPCA+: no dia, a preço de mercado" · "CDB de liquidez diária: no dia, pelo aplicado + rendimento" · "CDB, LCI, LCA no vencimento ou com carência: preso até a data". Depois, três frases que ganham ✗: "com FGC, o risco é zero", "taxa maior é sempre melhor", "LCI isenta é sempre melhor que CDB".

**NARRAÇÃO:**
**Liquidez** é em quanto tempo e a que preço o investimento vira dinheiro, como na aula dois ponto cinco. Na renda fixa, ela se ordena assim. O Tesouro Selic devolve no dia, praticamente sem perda. O Prefixado e o IPCA mais também devolvem no dia, mas a preço de mercado, que pode estar abaixo do que você pagou. O CDB de liquidez diária devolve no dia, pelo valor aplicado mais o rendimento. E o CDB, a LCI e a LCA de vencimento ou com carência prendem o dinheiro até a data.
Três crenças erradas.
"Com FGC, o risco é zero." O FGC cobre até o limite e demora: no caso Master, quase dois meses. E, enquanto você espera, o dinheiro para de render pelo contrato.
"Taxa maior é sempre melhor." Um CDB de cento e vinte por cento do CDI que só devolve o dinheiro em três anos não serve para a reserva de emergência, por melhor que seja a taxa.
"LCI isenta é sempre melhor que CDB." Só a conta diz. Uma LCI de oitenta por cento do CDI, num prazo longo, equivale a uns noventa e quatro por cento de um CDB, abaixo de um CDB de cem por cento. E, se a lei nova for sancionada, a vantagem das LCIs novas encolhe.

### 7. Com a IA (≈ 50 s)

#### IA1 — o básico com a IA

**TELA:** um cartão "peça à IA": "explique a diferença entre CDB, LCI e LCA em devedor, garantia, imposto e liquidez, citando a lei da isenção". Um cartão "confira": "a IA disse que o FGC garante o Tesouro? ✗" · "disse que LCI tem liquidez diária como regra? ✗" · "citou a Lei 11.033, art. 3º? ✓".

**NARRAÇÃO:**
No básico, peça à IA para explicar a diferença entre CDB, LCI e LCA em quatro pontos: devedor, garantia, imposto e liquidez, citando a lei da isenção. Confira duas coisas na resposta. Se ela disser que o FGC garante o Tesouro, está errado: o Tesouro tem a garantia do próprio governo. E se ela tratar a LCI como se tivesse liquidez diária, também: a regra é prazo mínimo e, muitas vezes, carência.

#### IA2 — aprofundando com a IA

**TELA:** um cartão "peça à IA": "uma LCI de 92% do CDI vence em 10 meses e um CDB do mesmo prazo paga 110% do CDI. CDI de 13,65%. Qual rende mais líquido? Mostre a alíquota usada". Um cartão "confira", com três erros que ganham ✗: "usou 15% para um prazo de 10 meses", "ignorou o PL 6.155/2026 numa LCI emitida em 2027", "chamou a taxa alta de 'oportunidade' sem falar do emissor".

**NARRAÇÃO:**
No aprofundando, dê à IA uma comparação de verdade: uma LCI de noventa e dois por cento do CDI que vence em dez meses, contra um CDB do mesmo prazo de cento e dez por cento. Peça a conta e a alíquota usada. Três erros comuns. A IA usa quinze por cento para qualquer prazo, quando para dez meses a alíquota é vinte. Ela não sabe da lei nova, ou não sabe se foi sancionada: confira a data. E ela chama de "oportunidade" uma taxa muito acima das outras, sem perguntar quem é o emissor.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: CDB, LCI e LCA são empréstimos a um banco, com FGC até o limite. Compare isento com tributado pelo equivalente bruto, no mesmo prazo. Leia a taxa muito alta como preço de risco, e a liquidez antes da taxa.
Na próxima aula, a última do módulo, juntamos tudo numa régua: o que o seu dinheiro rende sem risco de bolsa, e como usar esse número para julgar qualquer investimento.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Um banco médio oferece um CDB de 125% do CDI, liquidez só no vencimento, em 4 anos. Você quer colocar ali a reserva de emergência inteira. O que você analisa antes? *(→ §3, A4, A5)*
2. Uma LCA paga 88% do CDI, com o CDI a 12%, e vence em 3 anos. A que percentual do CDI de um CDB do mesmo prazo ela equivale? *(→ A2, A3)*
3. Você tem R$ 400 mil em CDBs de um mesmo banco pequeno, que entra em liquidação. Quanto o FGC cobre, e quando você recebe? *(→ §3, A4)*

<details><summary>Respostas</summary>

1. Três coisas: a **liquidez** (o dinheiro fica preso 4 anos; reserva precisa sair no dia, A5); o **risco de crédito** (125% do CDI muito acima dos outros bancos é o preço de risco: conferir emissor, autorização e conglomerado, A4); e o FGC, que cobre até R$ 250 mil e pode levar semanas (Master: quase dois meses, §3). Não serve para a reserva. (§3, A4, A5)
2. 88% × 12% = 10,56% isento; CDB de mais de 720 dias paga 15%: 10,56 ÷ 0,85 = 12,42% → 12,42 ÷ 12 ≈ **103,5% do CDI** (supondo a LCA isenta, emitida até 2026). (A2, A3)
3. R$ 250 mil (o limite por pessoa por conglomerado); o excedente de R$ 150 mil fica sem garantia. Não no dia: no caso Master, o pagamento começou quase dois meses depois da liquidação. (§3, A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Abra o aplicativo do seu banco ou corretora e escolha três ofertas de renda fixa privada (pode ser CDB, LCI ou LCA). Para cada uma, preencha a ficha da A1: emissor, remuneração, vencimento, liquidez (e carência, se houver) e garantia (A1, A2).
2. Para a LCI ou LCA, calcule o equivalente bruto com a alíquota do prazo dela e diga a que % do CDI de um CDB ela equivale (A3).
3. Para cada emissor, faça os quatro passos da A4 e escreva uma linha: a taxa está na curva ou fora dela? Para que dinheiro seu cada oferta serviria, pela liquidez (A5)? Não anote valores seus.

## Frase-resumo

> **CDB, LCI e LCA são empréstimos a um banco, com FGC até o limite: compare isento com tributado pelo equivalente bruto no mesmo prazo, leia a taxa muito alta como preço de risco e olhe a liquidez antes da taxa.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Renda fixa privada | empréstimo a uma empresa (aqui, um banco), não ao governo |
| CDB | Certificado de Depósito Bancário; empréstimo ao banco, com IR pela tabela regressiva |
| LCI / LCA | Letras de Crédito Imobiliário / do Agronegócio; isentas de IR para pessoa física (Lei 11.033, art. 3º) |
| Emissor | quem emitiu o papel e deve o dinheiro; não é o aplicativo onde você comprou |
| Liquidez diária | pode resgatar em qualquer dia, pelo aplicado mais o rendimento |
| Carência | prazo, definido na oferta, antes do qual não se resgata |
| Prazo mínimo | vencimento mínimo exigido pela regra (LCI/LCA não atreladas a índice de preços: 6 meses) |
| Equivalente bruto | taxa isenta ÷ (1 − alíquota): o que um investimento tributado precisaria pagar para empatar |
| Risco de crédito | risco de o devedor não pagar; a taxa alta é o preço dele |
| PL 6.155/2026 | projeto que cria 5% de IR em LCI/LCA emitidas a partir de 2027; aguardando sanção em 15/12/2026 |
