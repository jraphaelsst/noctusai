# Aula 3.2 — Rendimento líquido: IR, IOF e custódia

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 3 · Renda fixa e Tesouro: a régua |
| Duração-alvo | ~11,0 min de narração (≈ 1.930 palavras a ~175 palavras/min; sem teto: o básico, depois a seção narrada "Aprofundando") |
| Objetivo | Ao final, o aluno calcula o rendimento líquido de um título de renda fixa: escolhe a alíquota do IR pela tabela regressiva, calcula o IOF de um resgate antes de 30 dias, desconta a taxa de custódia do Tesouro (com a isenção do Tesouro Selic sobre o excedente de R$ 10 mil), faz a conta aproximada (taxa × (1 − alíquota)) e a exata (IR sobre o ganho total), sabe que título com cupom paga IR a cada cupom, e compara rendimento isento com tributado pelo equivalente bruto. |
| Pré-requisito | Aulas 3.1 (as peças de um título, → aula 3.1 A1) e 1.2 (taxas equivalentes, → aula 1.2 §2, A1); usa a tabela do IR e o IOF da aula 0.4 (→ aula 0.4 A3), o "IR come a inflação" da aula 1.4 (→ aula 1.4 A4) e as camadas de rentabilidade da aula 2.5 (→ aula 2.5 A3) |
| Fontes (internas, não narradas) | Caderno `M3-renda-fixa-e-tesouro.md` §2 (tabela do IR, Lei 11.033 art. 1º; IOF nos primeiros 30 dias; CDI líquido 13,65% × 0,85 = 11,60%; equivalente bruto = isento ÷ (1 − alíquota), 12% ÷ 0,85 = 14,1%; pegadinha do IR sobre a inflação), §2.1 (conta pelo ganho total: 2 anos a 13,65% → 29,16% → 24,79% → 11,71% ao ano [análise]; IR a cada cupom, primeiro cupom antes de 180 dias paga 22,5%: Bora Investir/B3, 01/07/2025, https://borainvestir.b3.com.br/noticias/o-que-sao-e-como-funcionam-os-titulos-do-td-com-pagamento-de-juros-semestrais/; custódia 0,20% a.a., Tesouro Selic ≈ 11,5% líquido [análise; taxas de 14/12/2026]), pausa do §2 (CDB 105% do CDI, 400 dias), banco P2 e P4 · Lei 11.033/2004, art. 1º (tabela) e art. 3º, II, III e IV (isenções de LCI, FII e LCA para PF): https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2004/lei/L11033.htm (lido 2026-12-15) · Decreto 6.306/2007, art. 32 ("um por cento ao dia sobre o valor do resgate", limitado ao rendimento) e Anexo (dia 1: 96%; 2: 93%; 5: 83%; 10: 66%; 15: 50%; 20: 33%; 25: 16%; 29: 3%; 30: 0%): https://www.planalto.gov.br/ccivil_03/_ato2007-2010/2007/decreto/d6306.htm (lido 2026-12-15) · B3, Tarifas de Tesouro Direto: https://b3.com.br/pt_br/produtos-e-servicos/tarifas/tarifas-de-tesouro-direto/ (lido 2026-12-15: 0,2% a.a. sobre o valor dos títulos, provisionada diariamente; descontada na venda, no vencimento e de cada cupom; Tesouro Selic sem cobrança até R$ 10.000 por CPF, acima "apenas sobre o excedente") · contas de IOF, de custódia e de equivalente bruto com números novos: [conta nossa] |
| Caso real | O CDB de 100% do CDI (13,65% em dez/2026) e o Tesouro Selic líquidos por prazo de resgate: 6 meses, 1 ano, 2 anos ou mais; o CDI líquido de 11,60% que vira a régua do módulo |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão; traz o caderno C-M3 §2 e §2.1 inteiros, com o IOF detalhado pelo Decreto 6.306 e a regra da custódia lida na B3. A tabela do IR já foi apresentada na aula 0.4 A3 e o "IR come a inflação" na aula 1.4 A4; aqui só se aplicam. O cupom é apresentado só no que toca o imposto; a aula 3.4 o aprofunda. LCI, LCA e FII isentos aparecem só como exemplo do equivalente bruto; aprofundados na 3.9 e no módulo 6. Formato com Da prática em §5, Aprofundando em §6 e Com a IA em §7 (IA1, IA2), mudança do dono de 2026-12-15. Decisões aplicadas por recomendação (dono avalia): D6 ("Com a IA"), D7 ("Da prática" [análise]). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma oferta em letras grandes: "100% do CDI = 13,65% ao ano". Uma mão passa três tesouras: "IR", "IOF", "custódia". O número encolhe até "11,60%". Legenda: "a taxa da oferta não é a taxa do seu bolso".

**NARRAÇÃO:**
Uma oferta diz: cem por cento do CDI, treze vírgula sessenta e cinco por cento ao ano. Quanto disso chega ao seu bolso? Depende de três cortes: o imposto de renda, o IOF e, no Tesouro, uma taxa de custódia. Esta aula ensina a fazer as três contas, porque a régua do módulo é o que **sobra**, não o que a oferta promete.

### 2. O conceito: o que sobra depois do imposto (≈ 1 min 45 s)

**TELA:** a tabela do IR, Lei 11.033, art. 1º: "até 180 dias: 22,5% · 181 a 360: 20% · 361 a 720: 17,5% · acima de 720: 15%". Uma seta: "sobre o **ganho**, não sobre o valor aplicado; cobrado no resgate". Depois, a conta de bolso: "líquido ≈ taxa × (1 − alíquota)"; "13,65% × (1 − 0,15) = 11,60%". Embaixo, um cartão: "rendimento líquido = o que sobra no bolso".

**NARRAÇÃO:**
Na renda fixa comum, como o CDB e o Tesouro, o imposto de renda é cobrado sobre o **ganho**, não sobre o valor que você aplicou. E ele é cobrado no resgate, quando o dinheiro sai.
A alíquota cai com o tempo. Você viu a tabela na aula de reserva de emergência: vinte e dois e meio por cento até cento e oitenta dias; vinte, até trezentos e sessenta; dezessete e meio, até setecentos e vinte; e quinze por cento acima disso. Ela está na lei onze mil e trinta e três, de 2004. Por isso ela se chama **tabela regressiva**: quanto mais tempo, menos imposto.
O que sobra depois do imposto se chama **rendimento líquido**. A conta de bolso é simples: a taxa vezes um menos a alíquota.
O CDI de dezembro de 2026 é treze vírgula sessenta e cinco por cento ao ano. Para quem fica mais de dois anos, a alíquota é quinze. Treze vírgula sessenta e cinco vezes zero vírgula oitenta e cinco: **onze vírgula sessenta por cento**. Esse é o **CDI líquido**, e ele vai virar uma das réguas do módulo. É contra ele que se compara um investimento que não paga imposto, como alguns que você vai conhecer.
Uma pegadinha, que você já conhece da aula de taxa real: o imposto incide sobre **todo** o ganho, inclusive a parte que só repôs a inflação. Por isso o ganho real líquido é ainda menor do que parece.

### 3. Exemplo real: o mesmo CDB, três prazos de resgate (≈ 1 min 20 s)

**TELA:** um CDB de 100% do CDI, com o CDI de 13,65% ao ano (dez/2026). Três colunas. "Resgate em 6 meses: alíquota 22,5% → 13,65% × 0,775 ≈ 10,58% ao ano". "Resgate em 1 ano: 17,5% → 13,65% × 0,825 ≈ 11,26% (aula 0.4)". "Resgate depois de 2 anos: 15% → 11,60%". Ao lado, o Tesouro Selic, acima da isenção da custódia: "(13,65% + 0,11% − 0,20%) × 0,85 ≈ 11,5% [análise; taxas de 14/12/2026]". Rodapé: "6 meses = 180 dias ou menos? confira o dia exato".

**NARRAÇÃO:**
Veja o mesmo CDB de cem por cento do CDI, resgatado em três prazos.
Se você tira em seis meses, cai na faixa de vinte e dois e meio por cento. O rendimento líquido, dito ao ano, fica em uns dez vírgula cinquenta e oito.
Em um ano, alíquota de dezessete e meio: onze vírgula vinte e seis, a conta que você fez na aula de reserva.
Depois de dois anos, quinze por cento: onze vírgula sessenta.
A mesma oferta, um ponto a mais no bolso só por esperar. É por isso que a pergunta "quanto rende" sempre vem com outra: "por quanto tempo?".
E o Tesouro Selic? Ele rende a Selic de cada dia, que anda colada no CDI, mais um prêmio de zero vírgula onze ponto. Mas, acima de dez mil reais, paga uma taxa de custódia de zero vírgula vinte por cento ao ano. Uma conta aproximada, nossa, para mais de dois anos: treze vírgula sessenta e cinco, mais zero vírgula onze, menos zero vírgula vinte, vezes zero vírgula oitenta e cinco. Uns onze e meio por cento líquidos. Praticamente o CDI líquido.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma ampulheta com a tabela regressiva escorrendo: "esperar = menos imposto". Do outro lado, um cadeado: "mas o dinheiro fica aplicado". Embaixo: "liquidez × imposto: aula 2.5".

**NARRAÇÃO:**
A tabela regressiva premia quem espera, e esse prêmio tem um preço: o dinheiro precisa ficar aplicado. Se você vai precisar dele em poucos meses, o imposto maior é parte do custo de ter liquidez. E nos primeiros trinta dias o custo é ainda maior, como você vai ver no Aprofundando. Ninguém deveria ficar num investimento só para fugir do imposto; mas todo mundo deveria saber quanto o imposto leva antes de decidir sair.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "compare ofertas sempre pelo líquido, no prazo em que você vai de fato sair".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: compare ofertas sempre pelo rendimento líquido, no prazo em que você vai de fato sair, e não no prazo do exemplo do anúncio. A diferença entre seis meses e dois anos é um ponto inteiro.

### 6. Aprofundando (≈ 7 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · a tabela regressiva e o IOF, dia a dia", "A2 · a conta exata: IR sobre o ganho total", "A3 · a taxa de custódia", "A4 · IR no cupom e isento contra tributado", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: o imposto de renda leva uma parte do ganho, numa alíquota que cai com o tempo, e a conta de bolso é a taxa vezes um menos a alíquota. Agora, cinco partes. A tabela e o IOF, dia a dia. A conta exata. A taxa de custódia. O imposto no cupom e a comparação de isento com tributado. E as crenças erradas.

#### A1 — A tabela regressiva e o IOF, dia a dia

**TELA:** uma linha do tempo em dias corridos: "dia 1 a 180: 22,5%", "181 a 360: 20%", "361 a 720: 17,5%", "721 em diante: 15%". Uma lupa sobre os primeiros 30 dias: a tabela do IOF do Decreto 6.306/2007, Anexo, "% do rendimento": "dia 1: 96% · dia 2: 93% · dia 5: 83% · dia 10: 66% · dia 15: 50% · dia 20: 33% · dia 25: 16% · dia 29: 3% · dia 30: 0%". Um exemplo "[conta nossa]": "rendimento de R$ 40 resgatado no dia 10 → IOF = 66% × 40 = R$ 26,40; no dia 20 → 33% × 40 = R$ 13,20; no dia 30 → R$ 0". E depois, o IR sobre o ganho.

**NARRAÇÃO:**
A tabela do imposto de renda conta **dias corridos**, desde o dia da aplicação até o resgate. Cento e oitenta dias não são seis meses de calendário exatos; na dúvida, conte os dias. Um dia a mais pode mudar a faixa.
E existe outro imposto, para quem sai muito cedo: o **IOF**, o imposto sobre operações financeiras. Na renda fixa, ele só existe nos primeiros trinta dias e incide sobre o **rendimento**, não sobre o valor aplicado. A regra está num decreto de 2007, o seis mil trezentos e seis, com uma tabela anexa. No primeiro dia, o IOF leva noventa e seis por cento do rendimento. No décimo dia, sessenta e seis. No décimo quinto, metade. No vigésimo nono, três por cento. No trigésimo, zero.
Um exemplo nosso. Você aplicou e o rendimento chegou a quarenta reais. Se resgatar no décimo dia, o IOF leva sessenta e seis por cento: vinte e seis reais e quarenta. No vigésimo dia, treze e vinte. No trigésimo, nada. E, além do IOF, ainda há o imposto de renda da primeira faixa, vinte e dois e meio por cento sobre o ganho.
A lição: para dinheiro que talvez volte em menos de um mês, o rendimento quase não existe. Isso não é motivo para deixar a reserva na conta corrente; é motivo para não ficar entrando e saindo.

#### A2 — A conta exata: IR sobre o ganho total

**TELA:** dois caminhos para 2 anos a 13,65% ao ano. Caminho de bolso: "13,65% × 0,85 = 11,60% ao ano". Caminho exato, em três passos: "1 · cresce: 1,1365² − 1 = 29,16% no total"; "2 · tira 15% do ganho: 29,16% × 0,85 = 24,79%"; "3 · volta para ao ano: 1,2479^(1/2) − 1 = 11,71% ao ano". Uma etiqueta: "diferença pequena: a aproximação basta para comparar; a exata, para saber o valor". Embaixo, numa planilha: "=(1+taxa)^anos−1", "=ganho*(1−alíquota)", "=(1+líquido)^(1/anos)−1".

**NARRAÇÃO:**
A conta de bolso, taxa vezes zero vírgula oitenta e cinco, é uma aproximação. O imposto não é cobrado ano a ano: ele é cobrado uma vez, no resgate, sobre o ganho **total**. Enquanto isso, os juros compostos crescem sobre um dinheiro que ainda não foi tributado.
Veja a conta exata para dois anos a treze vírgula sessenta e cinco. Passo um: o dinheiro cresce um vírgula um três seis cinco ao quadrado, menos um: vinte e nove vírgula dezesseis por cento no total. Passo dois: tire quinze por cento desse ganho. Sobram vinte e quatro vírgula setenta e nove. Passo três: transforme de volta numa taxa ao ano, com a conta de taxas equivalentes que você aprendeu: um vírgula dois quatro sete nove, elevado a um meio, menos um. Onze vírgula setenta e um por cento ao ano.
Um pouco acima dos onze vírgula sessenta da conta de bolso. E quanto mais longo o prazo, maior a diferença.
Para comparar ofertas, a aproximação basta, porque erra igual para todas. Para saber quanto vai cair na sua conta, faça a exata. Numa planilha são três células: o ganho total, o ganho depois do imposto, e a taxa ao ano.

#### A3 — A taxa de custódia

**TELA:** um cofre com a placa "B3: custódia dos títulos do Tesouro". Três linhas: "0,20% ao ano sobre o valor dos títulos, provisionada todo dia"; "descontada quando você vende, no vencimento, ou de cada cupom"; "Tesouro Selic: zero até R$ 10.000 por CPF; acima, só sobre o excedente". Exemplos "[conta nossa]": "R$ 8.000 no Tesouro Selic: custódia R$ 0"; "R$ 30.000 no Tesouro Selic: 0,20% × 20.000 = R$ 40 por ano"; "R$ 30.000 no Tesouro IPCA+: 0,20% × 30.000 = R$ 60 por ano". Rodapé: "fonte: B3, Tarifas de Tesouro Direto, lido em 15/12/2026; confira o valor vigente".

**NARRAÇÃO:**
No Tesouro Direto existe um custo que o CDB não tem: a **taxa de custódia**, cobrada pela B3, a bolsa que guarda os títulos em seu nome. Ela é de zero vírgula vinte por cento ao ano sobre o **valor dos títulos**, não sobre o ganho.
Ela é calculada todo dia, mas não sai da sua conta todo dia. É descontada quando você vende, quando o título vence, ou de cada pagamento de juros, nos títulos que pagam juros no caminho.
E há uma isenção. No Tesouro Selic, os primeiros dez mil reais por CPF não pagam custódia. Acima disso, ela incide só sobre o que passar de dez mil.
Exemplos nossos. Oito mil reais no Tesouro Selic: custódia zero. Trinta mil no Tesouro Selic: zero vírgula vinte por cento sobre vinte mil, quarenta reais por ano. Trinta mil num Tesouro IPCA mais: a isenção não vale, sessenta reais por ano.
Como entra na conta do líquido? De forma aproximada, tire zero vírgula vinte da taxa antes de tirar o imposto, como na conta do Tesouro Selic do exemplo. É uma aproximação nossa: ela supõe todo o valor acima da isenção.
As regras de custódia já mudaram antes. Antes de usar o número, confira na página de tarifas da B3.

#### A4 — IR no cupom e isento contra tributado

**TELA:** primeira metade: um título com cupons a cada seis meses, cada cupom com um carimbo de IR: "cupom no 5º mês: 22,5%"; "no 11º: 20%"; "no 17º: 17,5%"; "no 23º em diante: 15%". Legenda: "alíquota pelo tempo desde a compra; cupons: aula 3.4". Segunda metade: a fórmula "equivalente bruto = rendimento isento ÷ (1 − alíquota)". Exemplos: "12% isento ÷ 0,85 = 14,1% tributado"; "[conta nossa] 10,5% isento ÷ 0,85 = 12,35%; ÷ 0,775 (6 meses) = 13,55%". Rodapé: "isentos para pessoa física: LCI e LCA (Lei 11.033, art. 3º, II e IV), rendimento de FII, com condições (art. 3º, III; módulo 6), poupança".

**NARRAÇÃO:**
Dois detalhes que mudam o líquido.
O primeiro: alguns títulos pagam juros no meio do caminho, a cada seis meses. Esses pagamentos se chamam **cupons**, e a aula três ponto quatro os explica. Para o imposto, o que importa é isto: cada cupom paga imposto de renda **na hora**, com a alíquota do tempo que passou desde a sua compra. Se o primeiro cupom cai antes de cento e oitenta dias da compra, ele paga vinte e dois e meio por cento. O imposto vem adiantado, em pedaços, em vez de vir uma vez só no fim.
O segundo: como comparar um rendimento **isento** com um **tributado**. Alguns investimentos não pagam imposto de renda para a pessoa física: a LCI e a LCA, que a aula três ponto nove trata, e o rendimento de fundos imobiliários, que cumpre condições que o módulo seis explica. Não dá para comparar a taxa isenta com a taxa bruta da oferta tributada. Você precisa pôr os dois na mesma base.
A conta é o **equivalente bruto**: o rendimento isento dividido por um menos a alíquota. Um fundo imobiliário rendendo doze por cento isento equivale a doze dividido por zero vírgula oitenta e cinco: catorze vírgula um por cento num investimento tributado em quinze. Se a comparação for com uma aplicação curta, de seis meses, divida por zero vírgula setecentos e setenta e cinco, e o equivalente sobe ainda mais.
Também dá para fazer ao contrário: levar o tributado para o líquido e comparar com o isento. As duas contas dão a mesma resposta. O erro é comparar isento com bruto.

#### A5 — As crenças erradas

**TELA:** cinco frases que ganham ✗: "renda fixa paga sempre 15% de IR", "o IR é sobre o valor aplicado", "isento é sempre melhor", "taxa × 0,85 é a conta exata", "o IOF é cobrado em qualquer resgate". Ao lado de cada uma, a resposta curta.

**NARRAÇÃO:**
Cinco crenças erradas.
"A renda fixa paga sempre quinze por cento." Só acima de setecentos e vinte dias. Antes disso, até vinte e dois e meio.
"O imposto é sobre o valor aplicado." É sobre o ganho. Quem aplica dez mil e resgata dez mil e quinhentos paga imposto sobre os quinhentos.
"Isento é sempre melhor." Só se o rendimento isento for maior que o equivalente líquido do tributado. Uma aplicação isenta que paga pouco pode perder para uma tributada que paga muito. Faça a conta.
"Taxa vezes zero vírgula oitenta e cinco é a conta exata." É aproximação. O imposto é cobrado uma vez, sobre o ganho total.
"O IOF é cobrado em qualquer resgate." Só nos primeiros trinta dias.

### 7. Com a IA (≈ 55 s)

#### IA1 — o básico com a IA

**TELA:** um cartão "peça à IA": "Um CDB de 100% do CDI, com CDI de 13,65% ao ano, resgatado em 14 meses. Qual a alíquota de IR e o rendimento líquido aproximado ao ano? Mostre a conta e diga a lei da tabela." Um cartão "confira": "14 meses ≈ 425 dias → faixa de 361 a 720 dias: 17,5%"; "13,65% × 0,825 ≈ 11,26%".

**NARRAÇÃO:**
Uma demonstração. Peça à IA o rendimento líquido de um CDB resgatado em catorze meses, com a conta e a lei. Confira duas coisas. A faixa: catorze meses são uns quatrocentos e vinte e cinco dias, então a alíquota é dezessete e meio, não quinze. E a conta: treze vírgula sessenta e cinco vezes zero vírgula oitocentos e vinte e cinco, uns onze vírgula vinte e seis.

#### IA2 — aprofundando com a IA

**TELA:** um cartão "peça à IA": "Agora faça a conta exata do IR sobre o ganho total para 3 anos; depois, o equivalente bruto de um rendimento isento de 11% contra esse CDB; e diga quanto de custódia pagam R$ 25.000 no Tesouro Selic." Três erros que ganham ✗: "aplicou 15% ano a ano, em vez de uma vez no ganho total", "comparou o isento com a taxa bruta", "cobrou custódia sobre os R$ 25.000 inteiros (é só sobre R$ 15.000)".

**NARRAÇÃO:**
Agora as contas do Aprofundando. Peça a conta exata para três anos, o equivalente bruto de um isento de onze por cento e a custódia de vinte e cinco mil reais no Tesouro Selic. Três erros comuns para pegar. A IA tira quinze por cento ano a ano, como se o imposto fosse anual; ele é cobrado uma vez, sobre o ganho total. Ela compara o isento com a taxa bruta. E ela cobra a custódia sobre os vinte e cinco mil inteiros, esquecendo que no Tesouro Selic só o que passa de dez mil paga: são quinze mil, e trinta reais por ano.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a régua é o que sobra no bolso. O imposto de renda cai com o tempo e incide sobre todo o ganho; o IOF só existe nos primeiros trinta dias; no Tesouro, a custódia tira zero vírgula vinte ao ano, com isenção no Selic. E isento se compara com tributado pelo equivalente bruto.
Na próxima aula, você conhece os três títulos do Tesouro Direto, um por um.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Um CDB de 110% do CDI, com o CDI a 11%, é resgatado depois de 300 dias. Qual a alíquota de IR e o rendimento líquido aproximado ao ano? *(→ §2, A1)*
2. Você precisa do dinheiro de volta em 12 dias e está entre deixar na conta corrente ou aplicar num CDB de liquidez diária. O que acontece com o rendimento, e por quê? *(→ A1, §4)*
3. Uma LCI paga 10,2% ao ano, isenta, e um CDB do mesmo prazo (mais de 2 anos) paga 12% ao ano. Qual rende mais no bolso? *(→ A4)*

<details><summary>Respostas</summary>

1. 110% × 11% = 12,1% bruto; 300 dias → faixa de 181 a 360: **20%**; 12,1 × 0,80 ≈ **9,68%** ao ano. (§2, A1)
2. No dia 12, o IOF ainda leva mais da metade do rendimento (no dia 10, 66%; no dia 15, 50%), e o IR de 22,5% incide sobre o ganho: sobra muito pouco. Não é prejuízo, mas o rendimento é mínimo; não vale ficar entrando e saindo. (A1, §4)
3. Equivalente bruto da LCI: 10,2 ÷ 0,85 = **12,0%**; empate com o CDB. Ou: CDB líquido 12 × 0,85 = 10,2%. As duas contas dão o mesmo resultado; decidem os outros pontos (emissor, liquidez). (A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Numa planilha, monte a conta exata (A2) para um CDB de 100% do CDI com o CDI de hoje (aula 2.3 A5 ensina onde achar), em 6 meses, 1 ano, 2 anos e 5 anos. Compare cada uma com a conta de bolso (§2).
2. Calcule a custódia anual de R$ 12.000 e de R$ 40.000 no Tesouro Selic, e de R$ 40.000 num Tesouro IPCA+ (A3).
3. Escolha uma LCI ou LCA de uma oferta pública e calcule o equivalente bruto dela para o prazo da oferta (A4).

## Frase-resumo

> **A régua é o que sobra no bolso: o IR cai com o tempo e incide sobre todo o ganho, o IOF só existe nos primeiros 30 dias, a custódia do Tesouro tira 0,20% ao ano; isento se compara com tributado pelo equivalente bruto.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Rendimento líquido | o que sobra do rendimento depois do imposto e das taxas |
| Tabela regressiva | alíquotas de IR que caem com o tempo: 22,5%, 20%, 17,5%, 15% (Lei 11.033, art. 1º) |
| Alíquota | o percentual do imposto sobre a base (aqui, sobre o ganho) |
| IOF | imposto sobre operações financeiras; na renda fixa, leva parte do rendimento só nos primeiros 30 dias |
| CDI líquido | o CDI depois do IR; 11,60% com CDI de 13,65% e alíquota de 15% |
| Taxa de custódia | 0,20% ao ano sobre o valor dos títulos do Tesouro, cobrada pela B3 |
| Cupom | pagamento de juros no meio do caminho; paga IR na hora (aula 3.4) |
| Isento | rendimento que não paga IR para a pessoa física (LCI, LCA, FII com condições, poupança) |
| Equivalente bruto | rendimento isento ÷ (1 − alíquota): quanto um tributado precisaria pagar para empatar |
