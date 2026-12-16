# Aula 1.6 — Juros contra você: cartão rotativo e crédito

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 1 · Juros, inflação e tempo |
| Duração-alvo | ~13,6 min de narração (≈ 2372 palavras a ~175 palavras/min; sem teto: o básico e depois a seção narrada "Aprofundando") |
| Objetivo | Ao final, o aluno explica como funcionam o rotativo e o parcelamento da fatura do cartão (e o limite de um ciclo do rotativo), calcula o custo do rotativo e do parcelamento ao mês, ao ano e em reais, aplica o teto legal de juros e encargos (até o valor original da dívida) sabendo o que ele cobre e o que não muda, compara a dívida com uma reserva aplicada em 12 e 120 meses, e decide entre pagar à vista e parcelar "sem juros" pela taxa implícita. |
| Pré-requisito | Aula 1.5 (valor presente de parcelas, custo de oportunidade, funções da planilha) · aula 0.5 (CET, ordem das dívidas, direitos) |
| Fontes (internas, não narradas) | Aula 0.5 §3 (tetos do cheque especial, 8% a.m., e do rotativo, 100% da dívida original; conferir a Res. CMN 4.765/2019 fica com o M0), A1 (a fatura mostra as taxas do rotativo e do parcelamento), A4 (quitar × investir × guardar), A5 (portabilidade, troca de dívida) · aula 0.4 A3 (CDB 100% do CDI por 1 ano: 11,26% líquido; tabela do IR) e A4 (usar e repor a reserva) · aula 1.5 A4–A5 (VP de parcelas, PGTO) · BCB, *Caderno de Educação Financeira* (crédito e dívidas; `08` §1) · ANBIMA CPA, item 3 (via GRADE) · **Lei 14.690/2023, art. 28, caput e §1º**, https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2023/lei/l14690.htm (lido 2026-12-15): se os limites não forem aprovados em 90 dias da publicação (03/10/2023), "o total cobrado em cada caso a título de juros e encargos financeiros não poderá exceder o valor original da dívida" · **Res. CMN 4.549/2017, texto consolidado com a Res. CMN 5.112/2023**, https://normativos.bcb.gov.br/Lists/Normativos/Attachments/50330/Res_4549_v2_L.pdf (lido 2026-12-15): art. 1º (rotativo só até o vencimento da fatura subsequente), art. 2º (depois, parcelamento em condições mais vantajosas; vedado voltar ao rotativo com valores já parcelados), art. 2º-A (juros = remuneratórios; encargos = multa, juros de mora, tarifas e comissões; valor original = saldo financiado; se o rotativo migra para o parcelamento, vale o montante inicial do rotativo e a contagem desde o início dele), art. 2º-B (valores detalhados na fatura), art. 2º-C (renegociação também limitada, descontados os juros e encargos já pagos), art. 2º-D (vale para operações feitas depois dos 90 dias do art. 28 da lei), art. 4º (não se aplica a cartões com pagamento consignado em folha) · **taxas médias**, BCB/SGS: série 22022, "Taxa média de juros das operações de crédito com recursos livres — Pessoas físicas — Cartão de crédito rotativo" (% a.a., mensal), https://dadosabertos.bcb.gov.br/dataset/22022-taxa-media-de-juros-das-operacoes-de-credito-com-recursos-livres---pessoas-fisicas---cartao-d e https://api.bcb.gov.br/dados/serie/bcdata.sgs.22022/dados/ultimos/3?formato=json (lido 2026-12-15): ago/2026 444,89% · set 451,57% · out 445,99%; série 22023, "… Cartão de crédito parcelado" (% a.a.), https://dadosabertos.bcb.gov.br/dataset/22023-taxa-media-de-juros-das-operacoes-de-credito-com-recursos-livres---pessoas-fisicas---cartao-d e https://api.bcb.gov.br/dados/serie/bcdata.sgs.22023/dados/ultimos/3?formato=json (lido 2026-12-15): ago 192,08% · set 193,01% · out 194,68% · conversões ao mês, prazos, tabelas e o caso da loja: [conta nossa] · hipótese de CDI constante em 13,65% por 10 anos: [análise], cenário, não previsão · ordem "fatura inteira → reserva → crédito mais barato": [análise] |
| Caso real | As taxas médias do cartão no Brasil, out/2026 (Banco Central): rotativo 445,99% ao ano (≈ 15,2% ao mês), parcelamento da fatura 194,68% ao ano (≈ 9,4% ao mês). Com esse custo, uma fatura de R$ 2.000 no rotativo dobraria em menos de 5 meses; o teto legal (Lei 14.690/2023 e Res. CMN 5.112/2023) para os juros e encargos no valor original. Contra a mesma quantia numa reserva: R$ 2.225 em 12 meses. Exemplo da aula: a fatura e a compra parceladas são exemplos com valores inventados. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Conteúdo "a escrever" na GRADE (BCB); não há texto do caderno destinado a esta aula. O exercício é o do módulo (GRADE: "rotativo do cartão × reserva aplicada em 12 e 120 meses"). A Lei 14.690/2023 e a Res. CMN 4.549/2017, citadas de memória na aula 0.5, foram conferidas aqui no texto oficial. Decisões aplicadas por recomendação (dono avalia): D6 ("Com a IA"), D7 ("Da prática" [análise]). · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma fatura de cartão: "total R$ 2.000 · pagamento mínimo R$ …". Ao lado, um cofre "reserva: R$ 2.000". Duas setas: "pagar a fatura com a reserva" e "pagar o mínimo e deixar a reserva rendendo". Pergunta: "qual sai mais caro?".

**NARRAÇÃO:**
A fatura do cartão chegou: dois mil reais. Você tem dois mil na reserva, rendendo. Paga a fatura inteira e esvazia a reserva? Ou paga só o mínimo e deixa a reserva aplicada?
As cinco aulas deste módulo te deram as ferramentas. Esta aula usa todas para responder, com os números do Banco Central.

### 2. O conceito: o rotativo, o parcelamento e o preço deles (≈ 1 min 20 s)

**TELA:** uma linha do tempo de três faturas. "Fatura 1: R$ 2.000, pagou parte → o que faltou vira crédito rotativo". "Fatura 2: o rotativo só pode durar até aqui (Res. CMN 4.549/2017, art. 1º)". "Depois: pagar tudo ou parcelar o saldo (art. 2º)". Embaixo, as taxas médias de outubro de 2026 (Banco Central, séries 22022 e 22023): "rotativo: 445,99% ao ano ≈ 15,2% ao mês"; "parcelamento da fatura: 194,68% ao ano ≈ 9,4% ao mês". Ao lado, "CDI líquido ≈ 0,92% ao mês".

**NARRAÇÃO:**
Quando você paga menos que o total da fatura, o que faltou não some. O banco empresta essa diferença, automaticamente, com juros. Esse empréstimo se chama **crédito rotativo**.
Desde 2017, uma regra do Conselho Monetário Nacional limita o rotativo a um ciclo: ele só pode durar até o vencimento da fatura seguinte. Se o saldo continuar lá, o banco pode oferecer um **parcelamento da fatura**, que pela regra tem de ser em condições melhores que as do rotativo, ou você paga tudo.
E quanto custa? O Banco Central publica todo mês a taxa média que os bancos cobram. Em outubro de 2026, a do rotativo foi de quatrocentos e quarenta e cinco vírgula noventa e nove por cento ao ano. Pela conta das taxas equivalentes, uns **quinze vírgula dois por cento ao mês**. A do parcelamento da fatura, cento e noventa e quatro vírgula sessenta e oito por cento ao ano: uns **nove vírgula quatro por cento ao mês**.
Agora compare com a reserva aplicada. O CDI líquido, como você viu, rende perto de zero vírgula noventa e dois por cento ao mês. O rotativo custa dezesseis vezes isso.
Essa é a ideia da aula: **juros compostos contra você são tão fortes quanto a favor, e as taxas do crédito caro são muito maiores que as de qualquer investimento seguro**. Por isso a conta quase sempre manda pagar a dívida cara primeiro, como na aula de dívidas.

### 3. Exemplo real: a fatura de R$ 2.000, em 1, 12 e 120 meses (≈ 1 min 40 s)

**TELA:** uma tabela de três colunas, "1 mês", "12 meses", "120 meses". Linha "rotativo à taxa média, sem limite (conta teórica)": "R$ 2.303,89 · R$ 10.919,80 · R$ 47 bilhões". Linha "com o teto legal (juros e encargos até o valor original)": "R$ 2.303,89 · no máximo R$ 4.000 · no máximo R$ 4.000". Linha "reserva aplicada, CDB de 100% do CDI, líquido de IR": "≈ R$ 2.017 · R$ 2.225,23 · R$ 6.411,44". Rodapé: "taxa média de out/2026; CDI de 13,65% suposto constante; valores de exemplo".

**NARRAÇÃO:**
Vamos fazer a conta da abertura, com as taxas médias do Banco Central. Os valores são de exemplo.
Em um mês, os dois mil reais no rotativo, a quinze vírgula dois por cento, custam uns trezentos e quatro reais de juros. Na reserva, os mesmos dois mil renderiam uns dezessete reais líquidos. A diferença, em um único mês, passa de duzentos e oitenta reais.
Em doze meses, se a dívida seguisse crescendo com juro sobre juro, sem limite, os dois mil virariam quase onze mil. Pela regra dos setenta e dois, a quinze por cento ao mês, a dívida dobra em menos de cinco meses.
É aqui que entra uma lei de 2023. Desde janeiro de 2024, no rotativo e no parcelamento da fatura, o total de juros e encargos não pode passar do **valor original da dívida**. Na prática, a dívida pode, no máximo, dobrar: dos dois mil, até quatro mil. Com a taxa média, o teto chega em menos de cinco meses.
E em cento e vinte meses, dez anos? Sem o teto, a conta daria um número absurdo, de bilhões, que só mostra a força dos juros compostos. Com o teto, a dívida para nos quatro mil. Do outro lado, a reserva aplicada, num cenário em que o CDI ficasse em treze vírgula sessenta e cinco por dez anos, viraria uns seis mil e quatrocentos, já descontado o imposto.
O que esses números dizem? Que, no prazo que importa, os primeiros meses, o rotativo custa muito mais do que qualquer reserva rende. Em cinco meses, ele já levou dois mil reais de juros; a reserva, nesse tempo, rende menos de cem. Pagar a fatura com a reserva, e depois reconstruí-la, ganha com folga.

### 4. O que você abre mão (≈ 25 s)

**TELA:** o cofre da reserva vazio, com uma etiqueta "reconstruir: aula 0.4". Ao lado, uma balança: "R$ 300 de juros no 1º mês" × "ficar sem reserva por alguns meses".

**NARRAÇÃO:**
Pagar a fatura com a reserva tem um custo: você fica sem colchão até reconstruí-la. Se vier outro imprevisto nesse meio-tempo, pode faltar.
Mas a reserva existe exatamente para não cair no crédito caro. Usar a reserva para não entrar no rotativo é usá-la para o que ela foi feita. O que não pode é esquecer de repor, como a aula de reserva ensinou: o próximo dinheiro que sobrar volta para ela.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "cartão sempre na data e no total; se um mês apertar, a reserva paga e o mês seguinte repõe".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: trate o total da fatura como uma conta fixa, que se paga inteira e em dia. Se um mês apertar, a reserva paga, e os próximos meses repõem. Quem nunca entra no rotativo nunca precisa fazer as contas desta aula com o próprio dinheiro.

### 6. Aprofundando (≈ 7 min 15 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · como a fatura vira dívida", "A2 · as contas do rotativo e do parcelamento", "A3 · o teto legal, em detalhe", "A4 · à vista ou parcelado sem juros?", "A5 · a ordem da decisão, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: o rotativo e o parcelamento da fatura estão entre os créditos mais caros do país, os juros compostos trabalham contra você, e pagar a fatura com a reserva ganha do rotativo. Agora, vamos aprofundar em cinco partes. Como a fatura vira dívida. As contas do rotativo e do parcelamento. O teto legal, o que ele cobre e o que ele não muda. A decisão entre pagar à vista e parcelar sem juros. E a ordem da decisão, com as crenças erradas.

#### A1 — Como a fatura vira dívida

**TELA:** uma fatura anotada. "Total da fatura: pague isto e não há juros". "Pagamento mínimo: o resto vira rotativo". "Taxas do mês: rotativo, parcelamento, CET". "Compras parceladas: parcelas futuras (aula 0.3)". Uma seta separa duas coisas: "compra parcelada 'sem juros' na loja = preço dividido, não é empréstimo com juros" e "parcelamento da fatura = empréstimo, com juros".

**NARRAÇÃO:**
Primeiro, ler a fatura.
O **total da fatura** é o que você deve. Se pagar o total até o vencimento, não há juros. O cartão, usado assim, é só um meio de pagamento.
O **pagamento mínimo** é o menor valor que o banco aceita sem considerar a fatura em atraso. Mas tudo o que você não pagar vira rotativo, com a taxa do rotativo. Pagar o mínimo não é pagar a dívida: é financiar o resto, caro.
A fatura também mostra as taxas do mês para o rotativo e para o parcelamento, e o CET de cada um. Como na aula de dívidas, o CET é o preço completo.
E não confunda duas coisas com nomes parecidos. A **compra parcelada sem juros**, numa loja, é um preço dividido em parcelas: você não paga juros explícitos. O **parcelamento da fatura** é um empréstimo, com juros de cerca de nove por cento ao mês em média. A primeira pode ser boa ou ruim, como você vai ver na parte quatro. A segunda é crédito caro.

#### A2 — As contas do rotativo e do parcelamento

**TELA:** três contas. "Taxa ao mês: (1 + 4,4599)^(1/12) − 1 = 15,19%; (1 + 1,9468)^(1/12) − 1 = 9,42%". "Juros do primeiro mês: 2.000 × 15,19% = R$ 303,89". "Parcelar R$ 2.000 em 12 vezes a 9,42% ao mês: parcela = PGTO(9,42%;12;-2000) = R$ 285,30; total R$ 3.423,54; juros R$ 1.423,54". Depois, "tempo até dobrar a 15,19% ao mês: regra do 72 → 72 ÷ 15,2 ≈ 4,7 meses (exato: 4,9)".

**NARRAÇÃO:**
As contas são as do módulo.
A taxa anual que o Banco Central publica vira taxa mensal pela conta das taxas equivalentes: um mais a taxa ao ano, elevado a um doze avos, menos um. Quatrocentos e quarenta e cinco vírgula noventa e nove por cento ao ano dão quinze vírgula dezenove por cento ao mês. Cento e noventa e quatro vírgula sessenta e oito ao ano dão nove vírgula quarenta e dois ao mês.
Os juros do primeiro mês no rotativo: o saldo vezes a taxa mensal. Dois mil vezes quinze vírgula dezenove por cento: trezentos e três reais e oitenta e nove centavos.
O parcelamento da fatura é uma série de parcelas iguais, como na aula passada. Para parcelar dois mil reais em doze vezes, a nove vírgula quarenta e dois por cento ao mês, a função PGTO da planilha dá uma parcela de duzentos e oitenta e cinco e trinta. Doze parcelas somam três mil, quatrocentos e vinte e três. Mil, quatrocentos e vinte e três de juros sobre uma dívida de dois mil.
E a regra dos setenta e dois diz quanto tempo uma dívida leva para dobrar: setenta e dois dividido por quinze, menos de cinco meses. A conta exata dá quatro vírgula nove.
Uma ressalva: são taxas **médias**. A do seu cartão pode ser maior ou menor. Use sempre a que aparece na sua fatura.

#### A3 — O teto legal, em detalhe

**TELA:** um quadro com a regra e as fontes. "Lei 14.690/2023, art. 28, §1º: juros e encargos ≤ valor original da dívida". "Res. CMN 4.549/2017, com a Res. CMN 5.112/2023": "conta: juros + multa + juros de mora + tarifas e comissões (art. 2º-A)"; "valor original: o saldo financiado; se o rotativo virou parcelamento, o valor do rotativo, contando desde o início dele"; "renegociação: também limitada (art. 2º-C)"; "vale para operações feitas depois de 90 dias da lei, desde jan/2024 (art. 2º-D)"; "não vale para o cartão consignado (art. 4º)". Um cartão em destaque: "o teto limita o TOTAL; não limita a TAXA".

**NARRAÇÃO:**
O teto da lei de 2023 é uma proteção importante. Vale entender exatamente o que ele diz, porque é fácil entender errado.
O que ele limita: o **total** de juros e encargos cobrados numa dívida de rotativo ou de parcelamento da fatura. Esse total não pode passar do valor original da dívida. Entram na conta os juros, a multa e os juros de atraso, e as tarifas e comissões da operação. Assim está na regra do Conselho Monetário Nacional que regulamentou a lei.
O que é o valor original: o saldo que foi financiado. Se o saldo começou no rotativo e depois foi parcelado, o valor original é o do rotativo, e a contagem dos juros começa no início do rotativo. Não dá para "zerar" o teto trocando de modalidade. E se você renegociar, a renegociação também respeita o limite, descontado o que você já pagou de juros e encargos.
Quando vale: para operações feitas depois do prazo de noventa dias da lei, ou seja, a partir de janeiro de 2024. E não vale para o cartão de crédito consignado, aquele pago com desconto no salário.
E o que ele **não** muda: a taxa. O banco continua podendo cobrar quinze por cento ao mês; o teto só impede que o total passe do valor original. Uma dívida que dobra em cinco meses continua sendo uma das mais caras do país. Por isso, nesta aula, o teto não é motivo para esperar. Ele só impede o pior caso.
As regras podem mudar. Antes de usar, confira a versão em vigor, como na aula de dívidas.

#### A4 — À vista ou parcelado sem juros?

**TELA:** uma etiqueta de loja: "R$ 3.000 em 10× de R$ 300 sem juros · ou R$ 2.700 à vista". Três contas. "1. Valor presente das parcelas, à sua taxa (0,92% ao mês líquido): VP(0,92%;10;-300) = R$ 2.854 > R$ 2.700 → à vista ganha". "2. Taxa implícita do parcelado: TAXA(10;-300;2700) = 1,96% ao mês (26,3% ao ano) > 0,92% → à vista ganha". "3. E se o desconto fosse só R$ 2.850? Taxa implícita 0,94% ao mês ≈ o que a reserva rende → empate". Rodapé: "1ª parcela daqui a um mês; valores de exemplo".

**NARRAÇÃO:**
Agora, a decisão de toda compra grande: pagar à vista ou parcelar "sem juros"?
"Sem juros" quase nunca quer dizer sem custo. Muitas vezes a loja dá um desconto para quem paga à vista. Se dá, o parcelado tem um juro escondido: a diferença entre o preço parcelado e o à vista.
Um exemplo inventado: três mil reais em dez vezes de trezentos, sem juros, ou dois mil e setecentos à vista. Dois jeitos de decidir.
O primeiro, com o valor presente da aula passada. Traga as dez parcelas para hoje, à taxa que o seu dinheiro renderia aplicado, uns zero vírgula noventa e dois por cento ao mês líquido. Elas valem hoje dois mil, oitocentos e cinquenta e quatro. Mais que os dois mil e setecentos à vista. **À vista ganha**.
O segundo, com a **taxa implícita**: a taxa que faz as dez parcelas valerem exatamente o preço à vista. A planilha tem a função **TAXA**: o número de parcelas, a parcela com sinal de menos, e o preço à vista. Dá um vírgula noventa e seis por cento ao mês, uns vinte e seis por cento ao ano. Parcelar é como pegar um empréstimo a essa taxa. Se o seu dinheiro rende menos que isso, pague à vista.
E se o desconto fosse pequeno, só cento e cinquenta reais? A taxa implícita cairia para zero vírgula noventa e quatro por cento ao mês, praticamente o que a reserva rende. Aí tanto faz, nas contas. E se não houver desconto nenhum, parcelar sem juros e deixar o dinheiro aplicado rende um pouco a seu favor, desde que as parcelas caibam no orçamento e você não perca o controle das parcelas futuras, como na aula de orçamento.

#### A5 — A ordem da decisão, e as crenças erradas

**TELA:** um fluxograma "[análise]": "1. Dá para pagar a fatura inteira? → pague". "2. Não dá? → use a reserva antes de entrar no rotativo; depois, reponha (aula 0.4)". "3. A reserva não cobre? → troque o rotativo pelo crédito mais barato que conseguir (parcelamento da fatura, empréstimo pessoal, consignado), comparando o CET (aula 0.5)". "4. Já parcelou? → avalanche, quitação antecipada (aula 0.5)". Depois, quatro frases que ganham ✗: "pagar o mínimo resolve", "com o teto, o rotativo ficou barato", "parcelado sem juros é sempre melhor", "não posso usar a reserva para a fatura".

**NARRAÇÃO:**
A ordem da decisão, raciocínio nosso a partir das contas do módulo e das aulas de reserva e de dívidas.
Um: se dá para pagar a fatura inteira, pague.
Dois: se não dá, use a reserva antes de entrar no rotativo. Depois, reponha a reserva com as próximas sobras.
Três: se nem a reserva cobre, não fique no rotativo. Troque o saldo pelo crédito mais barato que você conseguir, comparando o CET: o parcelamento da fatura, um empréstimo pessoal, um consignado. Na média de outubro de 2026, até o parcelamento da fatura custava bem menos que o rotativo: nove vírgula quatro contra quinze vírgula dois por cento ao mês.
Quatro: se já está parcelado, use o que a aula de dívidas ensinou: atacar a mais cara primeiro e pedir o desconto da quitação antecipada.
E quatro crenças erradas.
"Pagar o mínimo resolve." Pagar o mínimo é financiar o resto no crédito mais caro do mercado.
"Com o teto, o rotativo ficou barato." O teto limita o total, não a taxa. A dívida ainda pode dobrar em menos de cinco meses.
"Parcelado sem juros é sempre melhor." Só quando não há desconto à vista, ou quando a taxa implícita é menor do que o seu dinheiro rende. Faça a conta.
"Não posso usar a reserva para pagar a fatura." Pode, e muitas vezes deve: ela existe para que um aperto não vire dívida cara.

### 7. Com a IA (≈ 1 min 40 s)

#### IA1 — o básico com a IA

**TELA:** um cartão "peça à IA": "Minha fatura é de R$ 2.000 e não consigo pagar tudo. Compare entrar no rotativo, parcelar a fatura e usar a minha reserva. Não recomende banco nem produto." Um cartão "a IA devolveu" (exemplo): "Use a reserva: o rotativo e o parcelamento da fatura estão entre os créditos mais caros do país. Depois, reponha a reserva. Se não der, pague o mínimo: assim você não paga juros." Um cartão "confira": "a ordem ✓"; "'pague o mínimo e não paga juros' ✗: o que não for pago vira rotativo"; "taxa média ≠ a do seu cartão: veja a fatura".

**NARRAÇÃO:**
Agora, a aula feita com um assistente de IA. Primeiro, o básico. Peça: "a minha fatura é de dois mil reais e não consigo pagar tudo. Compare entrar no rotativo, parcelar a fatura e usar a reserva; não recomende banco nem produto".
Uma resposta típica acerta a ordem: a reserva ganha, porque o rotativo e o parcelamento estão entre os créditos mais caros do país; depois, reponha a reserva. Confira com a seção dois: certo.
Mas ela fecha com: "se não der, pague o mínimo, e assim você não paga juros". Errado: o que você não paga da fatura vira rotativo, com a taxa do rotativo. E as taxas que ela citar são médias, de alguma data. A do seu cartão está na sua fatura.

#### IA2 — aprofundando com a IA

**TELA:** um cartão "peça à IA": "Converta o rotativo de 445,99% ao ano para ao mês; diga o que o teto legal limita; e compare R$ 3.000 em 10 × R$ 300 sem juros com R$ 2.700 à vista, com o meu dinheiro rendendo 0,92% ao mês." Resposta de exemplo: "445,99% ÷ 12 = 37,2% ao mês. A lei limita a taxa a 100% ao ano. Parcelado: 10 × R$ 300 = R$ 3.000, mais que R$ 2.700: pague à vista." Marcas: "dividiu por 12 ✗ (certo: 5,4599^(1/12) − 1 ≈ 15,19% ao mês)"; "teto como limite da taxa ✗ (limita o total de juros e encargos ao valor original)"; "comparou só o total ✗ (valor presente das parcelas: R$ 2.854; taxa implícita: 1,96% ao mês)".

**NARRAÇÃO:**
Agora, aprofundando. Aplique as partes A dois a A quatro: peça a taxa do rotativo ao mês, o que o teto legal limita, e a comparação entre três mil reais em dez vezes sem juros e dois mil e setecentos à vista.
Três erros típicos. Ela divide a taxa anual por doze: trinta e sete por cento ao mês. Com taxas desse tamanho, o erro é enorme; o certo, pela potência, é uns quinze vírgula dezenove.
Ela ignora o teto legal, ou o descreve como se limitasse a taxa. Pela parte A três, ele limita o total de juros e encargos ao valor original da dívida; a taxa continua livre.
E, na compra, ela compara só o total das parcelas com o preço à vista. Desta vez a conclusão bateu, mas por acaso. Traga as parcelas a valor presente, dois mil oitocentos e cinquenta e quatro, ou calcule a taxa implícita, um vírgula noventa e seis por cento ao mês. Com um desconto pequeno, a conta incompleta erraria.

### 8. Fechamento (≈ 35 s)

**TELA:** a frase-resumo aparece sozinha. Depois, o mapa do módulo 1 com as seis aulas acesas e uma seta para "Módulo 2 · Risco × retorno e o sistema financeiro".

**NARRAÇÃO:**
Resumindo: os juros compostos contra você são tão fortes quanto a favor, e o rotativo do cartão cobra, em média, mais de quinze por cento ao mês. O teto legal limita o total, não a taxa. A reserva existe para você não entrar nele, e a taxa implícita decide entre à vista e parcelado.
Com isso, fecha o módulo um: juros simples e compostos, taxas equivalentes, inflação, taxa real, valor presente e os juros contra você. No módulo dois, você vai descobrir quem decide a taxa de juros do país, o que é o CDI, e por que nenhum investimento tem, ao mesmo tempo, segurança, liquidez e rentabilidade.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. A sua fatura mostra rotativo de 12% ao mês. Você deixa R$ 1.500 no rotativo. Quanto paga de juros no primeiro mês, e quanto é essa taxa ao ano? Pelo teto legal, qual o máximo de juros e encargos dessa dívida? *(→ A2, A3)*
2. Uma TV custa R$ 4.000 em 8× sem juros ou R$ 3.600 à vista. O seu dinheiro rende 0,9% ao mês líquido. O que faz? *(→ A4)*
3. Você tem R$ 3.000 de reserva e a fatura de R$ 2.500 vence amanhã; o salário entra em 10 dias. O que faz, e por quê? *(→ §3, §4, A5)*

<details><summary>Respostas</summary>

1. Juros do 1º mês: 1.500 × 12% = **R$ 180**. Ao ano: 1,12¹² − 1 ≈ **289,6%**. Teto: juros + encargos até o valor original, **R$ 1.500** (a dívida pode chegar a, no máximo, R$ 3.000). (A2, A3)
2. VP das parcelas a 0,9%: 500 × (1 − 1,009⁻⁸) ÷ 0,009 ≈ **R$ 3.842** > R$ 3.600 → **à vista**. (Taxa implícita: TAXA(8;-500;3600) ≈ 2,4% ao mês, bem acima de 0,9%.) (A4)
3. Paga a fatura inteira com a reserva e repõe a reserva com o salário. O rotativo custaria ~15% ao mês em média (R$ 375 em um mês sobre R$ 2.500); a reserva, em 10 dias, rende uns poucos reais. Ficar 10 dias com reserva menor é o custo aceitável. (§3, §4, A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício do módulo (≈ 45 min, fora do vídeo)

**Rotativo do cartão × reserva aplicada, em 12 e 120 meses** (GRADE, Módulo 1).

1. Ache, na sua fatura, a taxa do rotativo e a do parcelamento ao mês (A1). Se não tiver cartão ou não achar, use as médias do Banco Central da aula (séries 22022 e 22023 do SGS, caminho da aula 0.1 A2) e converta ao mês (A2; aula 1.2 A1).
2. Escolha um valor de fatura (pode ser de exemplo). Numa planilha, faça três colunas mês a mês, de 0 a 120 (aula 1.1 A4):
   - rotativo sem limite: saldo × (1 + taxa ao mês);
   - rotativo com o teto: o mesmo, mas parando em 2 × o valor original (A3);
   - reserva aplicada: o valor × (1 + taxa líquida ao mês), com a taxa líquida da aula 0.5 A2 ou a do seu investimento.
3. Leia os valores nos meses 1, 12 e 120. Em que mês o rotativo bate o teto? Em que mês a reserva rende o que o rotativo cobra no primeiro mês?
4. Corrija o valor da reserva no mês 120 pela inflação (aula 1.3 A2) e diga o ganho real (aula 1.4 A1).
5. Escreva, em duas linhas, a sua regra para a fatura do cartão (A5).

Os seus números ficam com você.

## Frase-resumo

> **Juros compostos contra você são tão fortes quanto a favor: o rotativo cobra, em média, mais de 15% ao mês. O teto legal limita o total, não a taxa. A reserva existe para você não entrar nele; a taxa implícita decide entre à vista e parcelado.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Total da fatura | o valor devido; pago até o vencimento, não gera juros |
| Pagamento mínimo | o menor valor aceito sem atraso; o resto vira rotativo |
| Crédito rotativo | empréstimo automático do saldo não pago da fatura; só até o vencimento da fatura seguinte (Res. CMN 4.549/2017) |
| Parcelamento da fatura | empréstimo que transforma o saldo em parcelas, com juros; deve ser mais vantajoso que o rotativo |
| Teto do rotativo | juros e encargos do rotativo e do parcelamento da fatura limitados ao valor original da dívida (Lei 14.690/2023; Res. CMN 5.112/2023), desde jan/2024 |
| Encargos financeiros | multa, juros de mora, tarifas e comissões da operação |
| Valor original da dívida | o saldo financiado; se o rotativo virou parcelamento, o valor do rotativo |
| Compra parcelada sem juros | preço dividido em parcelas, na loja; não é o mesmo que parcelar a fatura |
| Taxa implícita | a taxa que iguala o valor presente das parcelas ao preço à vista; na planilha, =TAXA |
| Taxa média do Banco Central | média das taxas das operações novas, publicada todo mês no SGS (rotativo: série 22022; parcelado: 22023) |
