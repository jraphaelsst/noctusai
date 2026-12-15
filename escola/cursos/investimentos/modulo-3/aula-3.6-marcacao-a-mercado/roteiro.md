# Aula 3.6 — Marcação a mercado: o Tesouro também cai

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 3 · Renda fixa e Tesouro: a régua |
| Duração-alvo | ~11,3 min de narração (≈ 1976 palavras a ~175 palavras/min; sem teto: o básico e depois a seção narrada "Aprofundando") |
| Objetivo | Ao final, o aluno explica o que é a marcação a mercado (o título vale, a cada dia, o preço que o Tesouro paga para recomprá-lo), por que um título "sem risco" pode dar prejuízo se vendido antes do vencimento, mostra com a conta que quem leva até o vencimento recebe a taxa combinada, decide quando a marcação importa mesmo para quem pretende levar até o fim (as quatro situações), calcula o ganho líquido de uma venda antecipada com lucro (IR pela tabela regressiva e custódia) e refuta "Tesouro não perde" e "vendo o velho para pegar a taxa nova". |
| Pré-requisito | Aulas 2.4 (juros sobem, preço cai; o caso da eleição, → aula 2.4 §3, A1–A3) e 3.3 (os três títulos e o PU, → aula 3.3 A2); usa a tabela do IR e a custódia da aula 3.2 (→ aula 3.2 A1, A3), o custo de oportunidade da aula 1.5 (→ aula 1.5 A2), a reserva no Tesouro Selic da aula 0.4 (→ aula 0.4 A2) e os dois prazos da aula 0.6 (→ aula 0.6 §3) |
| Fontes (internas, não narradas) | Caderno `M3-renda-fixa-e-tesouro.md` §5 (crença "Tesouro não perde"; a regra; o caso da eleição de 2026 com preço e taxa de **resgate** do Tesouro Transparente: Prefixado 2031 R$ 603,15 → R$ 542,58, 12,94% → 15,87%, −10,0%; IPCA+ 2035 R$ 2.710,07 → R$ 2.454,10, 6,88% → 8,14%, −9,4%; Selic 2031 R$ 20.055,44 → R$ 20.065,45, +0,05%; "quem leva até o vencimento recebe exatamente a taxa combinada"; o lado bom: IPCA+ 2035 comprado em 26/10 a 8,02% por R$ 2.478,28 e vendável em 14/12 por R$ 2.594,04, +4,7%) e §5.3 (as quatro situações em que a marcação importa a quem leva ao vencimento, inclusive "vender o velho para comprar o novo não resolve" e "ela explica o FII"); banco P17, P19 e Checagem 4. B3, Tesouro Direto, Informações técnicas, https://www.b3.com.br/pt_br/produtos-e-servicos/tesouro-direto/informacoes-tecnicas.htm (lido 2026-12-15): o Tesouro "garante a recompra dos títulos, diariamente"; resgate em dia útil das 9h30 às 18h ao preço vigente no momento da ordem; fora desse horário, ao preço da abertura do dia útil seguinte. B3, Tarifas de Tesouro Direto, https://b3.com.br/pt_br/produtos-e-servicos/tarifas/tarifas-de-tesouro-direto/ (lido 2026-12-15): custódia de 0,2% a.a., provisionada diariamente, descontada na venda antecipada. Tabela do IR: Lei 11.033/2004, art. 1º (https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2004/lei/L11033.htm, lido 2026-12-15). Contas da trajetória do preço até o vencimento, da troca "velho por novo" e do líquido da venda: [conta nossa]. |
| Caso real | O fim de semana da eleição de 2026 visto do extrato (23 → 26/10/2026: Prefixado 2031 −10,0%, IPCA+ 2035 −9,4%, Selic 2031 +0,05%) e a volta: quem comprou o IPCA+ 2035 no dia ruim podia vender sete semanas depois com +4,7% antes do imposto. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão no formato módulo → aulas; reescrita do caderno C-M3 §5 e §5.3, com P17, P19 e a Checagem 4 adaptadas para o banco. O fenômeno "juros sobem, preço cai" e a tabela do caso ficam na aula 2.4 (apontados, não repetidos); aqui entram o preço de recompra, a trajetória até o vencimento, as quatro situações e o imposto da venda. Duration, taxa de compra × resgate e os 3 cenários ficam na 3.7 (só menção). Formato do dono de 2026-12-15: §5 Da prática, §6 Aprofundando, §7 Com a IA em IA1/IA2. Decisões aplicadas por recomendação (dono avalia): D6 ("Com a IA"), D7 ("Da prática" [análise]). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** a tela de um extrato do Tesouro Direto, segunda-feira, 26/10/2026. Uma linha em vermelho: "Tesouro IPCA+ 2035 · −9,4% desde sexta". Um balão de pensamento: "mas Tesouro não perde…".

**NARRAÇÃO:**
Segunda-feira, vinte e seis de outubro de 2026. Você abre o extrato e o seu Tesouro IPCA mais 2035, o investimento "mais seguro do país", mostra nove por cento a menos do que na sexta. Você perdeu dinheiro? A resposta é: ainda não, e talvez nunca. Esta aula explica por quê, e em que situações essa queda vira perda de verdade.

### 2. O conceito: o título vale o preço do dia (≈ 1 min 40 s)

**TELA:** uma linha do tempo do título, da compra ao vencimento. No fim, um cofre: "no vencimento: o valor combinado". No meio, um painel que muda todo dia: "hoje: o Tesouro recompra pelo preço do dia". Uma etiqueta: "marcação a mercado = o título vale, a cada dia, o preço que o mercado paga por ele". Embaixo, duas portas: "vender antes → recebe o preço do dia" e "levar até o vencimento → recebe a taxa combinada".

**NARRAÇÃO:**
Quem compra um título do Tesouro tem duas formas de sair dele. A primeira é esperar o vencimento: aí o governo paga o valor combinado, e a taxa que você travou na compra se cumpre. A segunda é vender antes. O Tesouro recompra o título todo dia útil, mas pelo **preço do dia**, não pelo preço que você pagou.
E o preço do dia muda todo dia, pela regra que você aprendeu na aula dois ponto quatro: quando a taxa que o mercado exige sobe, o preço cai; quando a taxa cai, o preço sobe.
Por isso, o seu título é avaliado, a cada dia, pelo preço que o mercado pagaria por ele. Isso tem nome: **marcação a mercado**. É esse valor que aparece no extrato.
Então, a frase "Tesouro não perde" está meio certa e meio errada. O governo é o devedor mais seguro do país, como você viu na aula dois ponto oito, e paga o combinado no vencimento. Mas o **preço** do título antes do vencimento não tem garantia nenhuma. Se você vender num dia ruim, a queda que estava só no extrato vira perda de verdade.
A queda do extrato é uma perda **não realizada**: ela só se realiza na venda.

### 3. Exemplo real: a eleição, vista do extrato (≈ 1 min 20 s)

**TELA:** a tabela da aula 2.4, em miniatura, preço de resgate do Tesouro Transparente: "Prefixado 2031 −10,0%", "IPCA+ 2035 −9,4%", "Selic 2031 +0,05%". Depois, três pessoas com o IPCA+ 2035, marcadas "[exemplo]": "Ana vende em 26/10: realiza −9,4%"; "Beto não vende: o extrato volta a subir"; "Caio compra em 26/10 a 8,02% por R$ 2.478,28 → em 14/12 o título valia R$ 2.594,04 (+4,7%)".

**NARRAÇÃO:**
Você já viu os números na aula dois ponto quatro. No fim de semana da eleição de 2026, o Prefixado 2031 caiu dez por cento num dia, o IPCA mais 2035 caiu nove vírgula quatro, e o Tesouro Selic subiu cinco centésimos.
Agora olhe pelo lado de três pessoas com o mesmo IPCA mais 2035.
A Ana precisava do dinheiro e vendeu na segunda. Recebeu o preço do dia: a queda virou perda.
O Beto não precisava e não fez nada. O extrato dele ficou no vermelho por umas semanas e, com as taxas caindo, foi voltando.
E o Caio aproveitou o dia ruim e comprou, a oito vírgula zero dois por cento. Sete semanas depois, em catorze de dezembro, o título dele valia quatro vírgula sete por cento a mais, antes do imposto.
Mesmo título, mesmo devedor, mesmo dia. O que decidiu o resultado foi quem precisou vender, e quando.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança: "travar uma taxa por anos" × "sossego de preço". Ao lado: "Tesouro Selic: quase não oscila, mas não trava taxa nenhuma" (aula 2.4 A3).

**NARRAÇÃO:**
Travar uma taxa por muitos anos custa o sossego do preço: o título longo balança com os juros do país, e você precisa estar pronto para não vender no dia ruim. Quem quer sossego de preço tem o Tesouro Selic, que quase não oscila, mas abre mão de travar qualquer taxa: se os juros caírem, o rendimento cai junto.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "antes de comprar um título longo, responda: em que data vou precisar deste dinheiro? Se a resposta for 'não sei', o título longo é o lugar errado".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: antes de comprar um título longo, responda por escrito em que data vai precisar daquele dinheiro. Se a resposta for "não sei", o título longo é o lugar errado para ele.

### 6. Aprofundando (≈ 6 min 20 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · o preço de cada dia", "A2 · levar até o vencimento: a taxa se cumpre", "A3 · quando a marcação importa", "A4 · o lado bom, e o imposto da venda", "A5 · o que isso explica, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: o título vale o preço do dia, a queda só vira perda na venda, e quem leva até o vencimento recebe o combinado. Agora, cinco partes. Como funciona o preço de cada dia. A conta que mostra a taxa se cumprindo. As situações em que a marcação importa mesmo para quem vai levar até o fim. O lado bom, e o imposto quando você vende com lucro. E o que isso explica, com as crenças erradas.

#### A1 — O preço de cada dia

**TELA:** um relógio de dia útil: "9h30–18h: o resgate sai pelo preço vigente na hora da ordem"; "fora disso: pelo preço da abertura do dia útil seguinte" (B3, Informações técnicas). Ao lado: "o Tesouro garante a recompra, diariamente". Depois, a fórmula da aula 3.3: "PU = 1.000 ÷ (1 + taxa)^anos", com a taxa do dia entrando no lugar da taxa da compra. Rodapé: "o preço de recompra é um pouco menor que o de compra do mesmo dia: aula 3.7".

**NARRAÇÃO:**
De onde vem o preço do dia? O Tesouro garante a recompra dos títulos todo dia útil. Se você pede o resgate entre nove e meia da manhã e seis da tarde, recebe o preço vigente naquele momento. Fora desse horário, vale o preço da abertura do dia útil seguinte.
E esse preço é a mesma conta da aula três ponto três, com uma troca: no lugar da taxa da sua compra, entra a taxa que o mercado exige **hoje**. No Prefixado, mil reais divididos por um mais a taxa de hoje, elevado aos anos que faltam. A taxa da sua compra não entra na conta. Ela só serve para comparar: se a taxa de hoje está acima da sua, o seu título vale menos do que valeria pela sua taxa; se está abaixo, vale mais.
É esse número, atualizado, que o extrato mostra todo dia. Por isso o extrato de um título longo sobe e desce, mesmo sem ninguém deixar de pagar nada.
Um detalhe que a aula três ponto sete aprofunda: no mesmo dia, o preço pelo qual o Tesouro recompra é um pouco menor do que o preço pelo qual ele vende. Guarde só que existe uma pequena diferença entre comprar e vender no mesmo dia.

#### A2 — Levar até o vencimento: a taxa se cumpre

**TELA:** uma tabela [conta nossa], Prefixado de 3 anos que paga R$ 1.000: "compra a 12%: R$ 711,78"; "dia seguinte, taxa sobe para 15%: R$ 657,52 (−7,6%)"; "1 ano depois, ainda a 15%: R$ 756,14"; "2 anos depois: R$ 869,57"; "vencimento: R$ 1.000". Um gráfico em que a linha do preço cai no começo e depois sobe até encostar em R$ 1.000. Embaixo: "retorno de quem levou ao fim: (1.000 ÷ 711,78)^(1/3) − 1 = 12,00% ao ano".

**NARRAÇÃO:**
Vamos provar, com uma conta, que a queda do extrato some para quem leva até o fim.
Um Prefixado de três anos, que paga mil reais no vencimento. Você compra com a taxa a doze por cento: paga setecentos e onze reais e setenta e oito centavos.
No dia seguinte, a taxa do mercado salta para quinze. Pela conta do preço, o seu título passa a valer seiscentos e cinquenta e sete e cinquenta e dois. Sete vírgula seis por cento a menos no extrato.
Agora, deixe o tempo passar, com a taxa parada em quinze. Um ano depois, faltando dois anos, o título vale setecentos e cinquenta e seis. Dois anos depois, oitocentos e sessenta e nove. No vencimento, mil reais. Exatamente o combinado.
O preço é puxado para o valor final conforme o vencimento se aproxima, porque cada vez restam menos anos para descontar.
E o seu retorno? Você pagou setecentos e onze e setenta e oito e recebeu mil, em três anos. Mil dividido por setecentos e onze e setenta e oito, elevado a um terço, menos um: doze por cento ao ano. A taxa da sua compra, inteira. A queda do segundo dia nunca existiu para quem não vendeu.
O que você deixou de ganhar foi outra coisa: quem comprasse no dia seguinte travaria quinze. É disso que fala a próxima parte.

#### A3 — Quando a marcação importa

**TELA:** quatro cartões numerados. "1 · Se você precisar do dinheiro antes" (reserva no Tesouro Selic: aula 0.4 A2). "2 · O extrato assusta" (−9% num dia leva gente a vender no pior momento). "3 · Custo de oportunidade: você ficou preso a uma taxa menor" (aula 1.5 A2). "4 · Trocar o velho pelo novo não resolve": "IPCA+ 2035 em 26/10/2026: resgate R$ 2.454,10 (8,14%) → compra R$ 2.478,28 (8,02%) → 2.454,10 ÷ 2.478,28 = 0,990 título: −1,0%".

**NARRAÇÃO:**
Para quem vai levar até o vencimento, a marcação importa menos. Mas importa, em quatro situações.
Primeira: **se você precisar do dinheiro antes**. Imprevistos acontecem. É por isso que a reserva de emergência vai no Tesouro Selic, como você viu na aula zero ponto quatro, e não num título que vence em 2045.
Segunda: **o extrato assusta**. Ver nove por cento a menos num dia leva gente a vender justamente no pior momento. Saber que a perda só se realiza na venda evita esse erro.
Terceira: **o custo de oportunidade**, da aula um ponto cinco. Quem tem um IPCA mais comprado a seis vírgula oitenta e oito e vê os novos pagarem oito vírgula catorze não perdeu dinheiro, mas ficou preso a uma taxa menor até o vencimento.
Quarta: **trocar o velho pelo novo não resolve**. A tentação é vender o título antigo e comprar o novo, para "pegar a taxa maior". Mas o preço do velho já caiu justamente até ele render o mesmo que o novo. Veja com o IPCA mais 2035, em vinte e seis de outubro. O Tesouro recomprava a dois mil, quatrocentos e cinquenta e quatro e dez. E vendia o mesmo título, novo, a dois mil, quatrocentos e setenta e oito e vinte e oito. Quem vendesse um para comprar de volta sairia com zero vírgula noventa e nove título. Um por cento a menos, sem ganhar taxa nenhuma. E, se houvesse lucro na venda, ainda pagaria imposto.

#### A4 — O lado bom, e o imposto da venda

**TELA:** o caso do Caio, [conta nossa, aproximada]: "compra 26/10: R$ 2.478,28 · venda 14/12: R$ 2.594,04"; "ganho bruto: R$ 115,76 (+4,7%)"; "49 dias → IR de 22,5% (aula 3.2 A1): − R$ 26,05"; "custódia de 0,2% ao ano por 49 dias: ≈ − R$ 0,67"; "IOF: zero (mais de 30 dias)"; "sobra ≈ R$ 89 → ≈ +3,6%". Embaixo: "e quem não vende: segue com a taxa de 8,02% até 2035".

**NARRAÇÃO:**
A marcação também funciona a favor. Quando a taxa cai, o preço sobe, e quem quiser pode vender com lucro antes do vencimento.
Mas faça a conta inteira, com o que você aprendeu na aula três ponto dois. O Caio comprou o IPCA mais 2035 por dois mil, quatrocentos e setenta e oito e vinte e oito, e em catorze de dezembro poderia vender por dois mil, quinhentos e noventa e quatro e quatro centavos. Ganho bruto: cento e quinze e setenta e seis, quatro vírgula sete por cento.
Foram quarenta e nove dias. Pela tabela do imposto de renda, até cento e oitenta dias, a alíquota é de vinte e dois e meio por cento do ganho: vinte e seis reais. A custódia de zero vírgula dois por cento ao ano, por quarenta e nove dias, leva menos de um real. IOF, nenhum, porque já passaram trinta dias. Sobram uns oitenta e nove reais: perto de três vírgula seis por cento.
Ainda é um bom resultado para sete semanas. Mas repare em duas coisas. O imposto da venda rápida é o mais alto da tabela. E quem vende abre mão da taxa de oito vírgula zero dois que tinha travado até 2035. Vender com lucro é uma escolha possível; não é a única forma de ganhar com o título.

#### A5 — O que isso explica, e as crenças erradas

**TELA:** um cartão: "um investimento sem vencimento vive marcado a mercado para sempre: é o caso da cota de um fundo imobiliário (módulo 7)". Depois, quatro frases que ganham ✗: "Tesouro não perde", "caiu 9% no extrato, então perdi 9%", "se a taxa subiu, vendo o velho e compro o novo", "se vou levar ao vencimento, a marcação não me afeta em nada".

**NARRAÇÃO:**
A marcação explica um assunto que vai voltar no curso. Um título tem vencimento: no fim, o preço é puxado para o valor combinado. Uma cota de fundo imobiliário não tem vencimento. Ela vive marcada a mercado para sempre, e o mesmo choque de juros que derrubou o Tesouro em vinte e seis de outubro derrubou as cotas. O módulo sete volta a isso com dados.
E as crenças erradas.
"Tesouro não perde." Depende. Levado até o vencimento, paga o combinado. Vendido antes, paga o preço do dia, e o Prefixado 2031 chegou a valer dez por cento menos de uma sexta para uma segunda.
"Caiu nove por cento no extrato, então perdi nove por cento." Perdeu só se vender naquele dia. Antes disso, é uma perda não realizada, que pode sumir.
"Se a taxa subiu, vendo o velho e compro o novo." O preço do velho já caiu para igualar as taxas. A troca custa a diferença entre o preço de venda e o de compra, e às vezes imposto.
"Se vou levar ao vencimento, a marcação não me afeta em nada." Afeta nas quatro situações: imprevisto, susto, taxa presa e a tentação da troca.

### 7. Com a IA (≈ 1 min 15 s)

**TELA:** a tela de um assistente de IA qualquer, com o pedido digitado e a resposta ao lado; à direita, uma lista "confira" que vai sendo marcada.

**NARRAÇÃO:**
Agora, a mesma aula com um assistente de IA. Ele explica e calcula rápido; o seu trabalho é conferir.

#### IA1 — o básico com a IA

**TELA:** pedido: "Meu Tesouro IPCA+ 2035 aparece 9% abaixo do que valia na semana passada. Eu perdi dinheiro? O que acontece se eu levar até o vencimento?". Lista "confira": "separou perda no extrato de perda realizada?", "disse que no vencimento se recebe a taxa da compra?", "evitou dizer 'Tesouro não tem risco'?".

**NARRAÇÃO:**
Faça a pergunta que você faria num dia de susto, com o seu caso descrito sem valores pessoais. Na resposta, confira três coisas. A IA separou a queda do extrato, que é não realizada, da perda na venda? Ela disse que, levando até o vencimento, você recebe a taxa da compra? E ela evitou a frase "o Tesouro não tem risco"? Se disser isso, sem falar do preço antes do vencimento, está errada pela metade.

#### IA2 — aprofundando com a IA

**TELA:** pedido: "Comprei um Tesouro IPCA+ por R$ 2.000 há 60 dias e ele vale R$ 2.080 hoje. Quanto sobra se eu vender, com IR e custódia? E se eu vender para comprar o mesmo título com a taxa de hoje, mais alta, eu ganho?". Três itens que ganham ✗: "usou IR de 15% para 60 dias", "esqueceu a custódia", "disse que a troca 'captura a taxa maior'".

**NARRAÇÃO:**
No nível do aprofundando, peça a conta de uma venda antecipada e a pergunta da troca. Três erros típicos para pegar.
Primeiro: a alíquota. A IA às vezes usa quinze por cento para tudo. Para sessenta dias, a tabela diz vinte e dois e meio.
Segundo: a custódia. Ela costuma ser esquecida. É pequena em poucos dias, mas existe.
Terceiro, o mais grave: ela pode dizer que vender o velho para comprar o novo "captura a taxa maior". Peça para ela refazer com o preço de venda do velho e o de compra do novo, no mesmo dia. Você já sabe o que vai aparecer: a troca custa, não rende.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o título vale, a cada dia, o preço pelo qual o Tesouro o recompra, e esse preço cai quando a taxa sobe. A queda só vira perda se você vender; quem leva até o vencimento recebe a taxa da compra. Mas a marcação importa se você precisar do dinheiro antes, se o susto te fizer vender, e porque você fica preso à sua taxa.
Na próxima aula, o número que diz quanto cada título balança: a duration, e como prever o preço em três cenários.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. "Tesouro não perde." Certo, errado ou depende? Explique com o caso de 26/10/2026. *(→ §2, §3, A5)* (do caderno, Checagem 4)
2. Você comprou um Prefixado de 4 anos a 11% por R$ 659 (paga R$ 1.000). No dia seguinte, a taxa vai a 13% e o extrato mostra R$ 613. Se você levar até o vencimento, qual é o seu retorno ao ano? *(→ A2)*
3. Você tem um IPCA+ longo comprado a 6,5% e os novos estão pagando 7,8%. Vende o seu para comprar um novo? *(→ A3)* (do caderno, P19 adaptada)

<details><summary>Respostas</summary>

1. **Depende.** Levado até o vencimento, paga a taxa combinada. Vendido antes, paga o preço do dia: em 26/10/2026, o Prefixado 2031 valia 10,0% e o IPCA+ 2035 9,4% menos que na sexta. A garantia é de pagar no vencimento, não de preço. (§2, §3, A5)
2. **11% ao ano**: (1.000 ÷ 659)^(1/4) − 1 ≈ 11,0%. A queda para R$ 613 só existiria se você vendesse. (A2)
3. Não resolve: o preço do seu já caiu até render o mesmo que o novo; a troca custa a diferença entre preço de venda e de compra (e IR, se houver ganho). O que você "perdeu" é custo de oportunidade, não dinheiro. (A3)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Numa planilha, monte a trajetória de um Prefixado de 4 anos que paga R$ 1.000, comprado a 12%: o preço na compra, no dia seguinte com a taxa a 14%, e no fim de cada ano com a taxa parada em 14%, até o vencimento (A2; fórmula da aula 3.3 A2).
2. Calcule o retorno ao ano de quem comprou a 12% e levou até o fim, e compare com o de quem comprou no dia seguinte (A2).
3. Calcule quanto sobraria de uma venda com R$ 60 de ganho bruto, feita 100 dias depois da compra, de um título de R$ 1.500: IR pela tabela, custódia aproximada, IOF (A4; aula 3.2 A1, A3).
4. Em duas linhas: das quatro situações do A3, qual mais se aplica a você, e por quê? (sem valores pessoais) (A3)

## Frase-resumo

> **O título vale, a cada dia, o preço pelo qual o Tesouro o recompra: cai quando a taxa sobe. A queda só vira perda na venda; levado até o vencimento, ele paga a taxa da compra. A marcação importa se você precisar vender antes, se o susto te fizer vender, e porque você fica preso à sua taxa.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Marcação a mercado | avaliar o título, a cada dia, pelo preço que o mercado paga por ele |
| Preço de resgate (de recompra) | o preço pelo qual o Tesouro recompra o título no dia; um pouco menor que o de compra (aula 3.7) |
| Perda não realizada | queda que aparece no extrato mas só vira perda se o título for vendido |
| Perda realizada | a queda que se concretiza na venda |
| Levar até o vencimento | ficar com o título até a data final e receber o valor combinado, cumprindo a taxa da compra |
| Puxar para o valor de face | o preço do título caminha para o valor final conforme o vencimento se aproxima |
| Custo de oportunidade | o que se deixa de ganhar na melhor alternativa (aula 1.5); aqui, a taxa maior que os novos pagam |
