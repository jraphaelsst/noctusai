# Aula 2.3 — CDI: a referência da renda fixa

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 2 · Risco × retorno e o sistema financeiro |
| Duração-alvo | ~12,0 min de narração (≈ 2105 palavras a ~175 palavras/min; sem teto: o básico e depois a seção narrada "Aprofundando") |
| Objetivo | Ao final, o aluno explica o que é o CDI (a taxa DI apurada pela B3), por que anda colado na Selic efetiva, lê "100% do CDI", "110% do CDI" e "CDI + 2%", calcula o rendimento de um percentual do CDI pela taxa diária, diferencia pós-fixado de prefixado, usa o CDI como régua para julgar o rendimento de 12 meses de qualquer aplicação, e acha o CDI em fonte oficial. |
| Pré-requisito | Aula 2.2 (Selic, meta × efetiva, → aula 2.2 A2); usa juros compostos (→ aula 1.1 A1), o ano de 252 dias úteis (→ aula 1.2 A2) e o IR do CDB visto na aula de reserva (→ aula 0.4 A3) |
| Fontes (internas, não narradas) | Caderno `M3-renda-fixa-e-tesouro.md` §0, item "CDI" ("a taxa dos empréstimos de um dia entre bancos; anda colada na Selic (dez/2026: 13,65%); é a referência de quase toda a renda fixa: 'esse CDB paga 100% do CDI'") · `02-metodo-de-analise-fii.md` §0 (CDI 13,65% em 14/12/2026, SGS 4389) · aula 1.1 §3 (CDI mês a mês em 2026, série 4391) · aula 1.2 A2 (base 252; 13,65% ao ano → 0,0508% por dia útil) · aula 0.4 A3 (CDB 100% do CDI por 1 ano: 11,26% líquido) · **B3, metodologia de apuração da Taxa DI**, https://b3.com.br/pt_br/market-data-e-indices/indices/indices-de-segmentos-e-setoriais/di/metodologia-de-apuracao-da-taxa/ (lido 2026-12-15): operações de Depósitos Interfinanceiros pré-fixadas, "pactuadas por um dia útil", entre instituições de conglomerados diferentes (extragrupo), registradas e liquidadas na B3; desde 01/10/2018, cálculo exige ≥ 100 operações e ≥ R$ 30 bilhões; se não, "a Taxa DI será igual à Taxa Selic Over divulgada no dia" · **BCB/SGS 4389 (CDI anualizado base 252)** e **1178 (Selic efetiva)**, https://api.bcb.gov.br/dados/serie/bcdata.sgs.4389/dados?formato=json&dataInicial=01/11/2026&dataFinal=15/12/2026 e …sgs.1178… mesmo período (lido 2026-12-15): ambos 13,65% de 03/11 a 14/12/2026; 4389 em 10–14/08/2020: 1,90% (meta 2,00%); em jun/2025: 14,65% (meta 14,75%), https://api.bcb.gov.br/dados/serie/bcdata.sgs.4389/dados?formato=json&dataInicial=10/08/2020&dataFinal=14/08/2020 e …&dataInicial=01/06/2025&dataFinal=30/06/2025 · **BCB/SGS 4391 (CDI no mês)** e **4390 (Selic no mês)**, dez/2025 a nov/2026, https://api.bcb.gov.br/dados/serie/bcdata.sgs.4391/dados?formato=json&dataInicial=01/12/2025&dataFinal=30/11/2026 (lido 2026-12-15): dez/2025 1,22%; jan–nov/2026 como na aula 1.1; as duas séries iguais mês a mês; acumulado de 12 meses **14,14%** [conta nossa, produto dos 12 meses] · contas de % do CDI pela taxa diária: [conta nossa] (110% → 15,11% ao ano; 90% → 12,21%; CDI + 2% → 15,92%) · Calculadora do Cidadão, aba CDI (lida para a aula 1.3, 2026-12-15) |
| Caso real | Dezembro de 2026: meta Selic 13,75%, Selic efetiva 13,65%, CDI 13,65%. Em 12 meses (dez/2025 a nov/2026), o CDI e a Selic renderam a mesma coisa, mês a mês: 14,14%. E a distância de um décimo da meta, que se repete em 2020 (1,90% × 2,00%) e em 2025 (14,65% × 14,75%). |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Traz do caderno M3 §0 o item "CDI" inteiro (definição, 13,65%, "100% do CDI"), agora com a metodologia da B3, a conta do % do CDI e o CDI como régua. Também cumpre a promessa da aula 1.2 ("a leitura de '% do CDI' fica para a aula 2.3"). Imposto em detalhe: aula 3.2; LCI/LCA e isenção: aula 3.9; títulos pós, pré e híbridos em detalhe: 3.1 e 3.3. Decisões aplicadas por recomendação (dono avalia): D6 ("Com a IA"), D7 ("Da prática" [análise]). · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** três ofertas de aplicativo, uma ao lado da outra: "CDB · 100% do CDI", "CDB · 112% do CDI", "Fundo DI · rendeu 96% do CDI em 12 meses". Um ponto de interrogação sobre a palavra "CDI".

**NARRAÇÃO:**
Abra qualquer aplicativo de investimento e a palavra aparece em toda parte: cem por cento do CDI, cento e doze por cento do CDI, rendeu noventa e seis por cento do CDI. Quase ninguém sabe o que é o CDI. Mas ele é a régua com que a renda fixa do Brasil se mede, e com que você vai medir quase tudo neste curso.

### 2. O conceito: o CDI e o "% do CDI" (≈ 1 min 45 s)

**TELA:** dois bancos trocando dinheiro por uma noite: "Banco A empresta a Banco B, hoje → devolve amanhã, com juros". Uma lupa: "a B3 registra milhares dessas operações e calcula a taxa média do dia: a taxa DI, chamada de CDI". Depois, um termômetro duplo: "Selic efetiva: 13,65%" e "CDI: 13,65%" (dezembro de 2026). Embaixo, três rótulos: "100% do CDI = rende o CDI de cada dia"; "110% do CDI = rende 1,1 vez o CDI de cada dia"; "CDI + 2% = o CDI mais 2% ao ano".

**NARRAÇÃO:**
Todo dia, os bancos emprestam dinheiro uns aos outros por uma noite. Um banco que fechou o dia com sobra empresta a outro que fechou com falta, e recebe de volta no dia seguinte, com juros. Esses empréstimos são registrados na B3, a bolsa, como **depósitos interfinanceiros**, os DI. A B3 calcula a taxa média desses empréstimos de um dia, todo dia útil. Essa média é a **taxa DI**, que o mercado chama de **CDI**.
Por que ela anda colada na Selic? Porque é quase o mesmo empréstimo. Na Selic, os bancos emprestam por um dia com um título do governo como garantia; no CDI, emprestam por um dia sem essa garantia. Mesma duração, mesmos bancos, taxas quase iguais. Em dezembro de 2026, o CDI e a Selic efetiva estavam ambos em treze vírgula sessenta e cinco por cento ao ano, um décimo abaixo da meta do Copom.
E por que ele é a referência? Porque é o custo do dinheiro de um dia para os bancos. Quando um banco pega o seu dinheiro num CDB, ele o compara com o que pagaria para pegar emprestado de outro banco. Por isso a oferta vem em **percentual do CDI**.
Cem por cento do CDI quer dizer: o seu dinheiro rende, a cada dia útil, o CDI daquele dia. Cento e dez por cento: rende um vírgula uma vez o CDI de cada dia. E quando o CDI muda, porque o Copom mexeu na Selic, o seu rendimento muda junto. Esse tipo de aplicação, que só sabe quanto rendeu depois, se chama **pós-fixada**.

### 3. Exemplo real: CDI e Selic lado a lado (≈ 1 min 10 s)

**TELA:** uma tabela de doze meses, "dez/2025 a nov/2026 (Banco Central, séries 4391 e 4390)", com duas colunas iguais, "CDI no mês" e "Selic no mês": "1,22 · 1,16 · 1,00 · 1,21 · 1,09 · 1,07 · 1,12 · 1,22 · 1,09 · 1,08 · 1,07 · 0,97". Embaixo: "12 meses, compondo: 14,14% e 14,14%". Depois, três pares "meta × CDI": "ago/2020: 2,00% × 1,90%"; "jun/2025: 14,75% × 14,65%"; "dez/2026: 13,75% × 13,65%".

**NARRAÇÃO:**
Veja como os dois andam juntos, com os números do Banco Central.
De dezembro de 2025 a novembro de 2026, o CDI e a Selic renderam exatamente o mesmo em cada mês, na precisão de duas casas: um vírgula vinte e dois em dezembro, um vírgula dezesseis em janeiro, e assim por diante. Compondo os doze meses, como você aprendeu na primeira aula do módulo um, os dois dão catorze vírgula catorze por cento.
E repare num detalhe que se repete. Em agosto de 2020, a meta era dois por cento, e o CDI, um vírgula noventa. Em junho de 2025, a meta era catorze vírgula setenta e cinco, e o CDI, catorze vírgula sessenta e cinco. Hoje, treze vírgula setenta e cinco e treze vírgula sessenta e cinco. O CDI fica, em geral, um décimo abaixo da meta, colado na Selic efetiva.
Então, quando alguém diz "o CDI está em treze e sessenta e cinco", está dizendo: hoje, um dinheiro que rende cem por cento do CDI por um ano, se nada mudar, rende isso, antes do imposto.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma linha do CDI ao longo de 2020 a 2026, subindo de 1,90% a 14,65% e voltando a 13,65%. Um cadeado aberto: "pós-fixado: acompanha os juros, para cima e para baixo". Um cadeado fechado: "prefixado: trava a taxa, mas o preço oscila (aula 2.4)".

**NARRAÇÃO:**
Render cem por cento do CDI é seguir os juros. Quando a Selic sobe, ótimo. Quando cai, o seu rendimento cai junto, e não há nada a fazer. Quem aplicou em 2019 contando com o rendimento de então viu o CDI cair para menos de dois por cento em 2020.
A alternativa é travar a taxa num título **prefixado**. Mas travar tem outro custo, que é o assunto da próxima aula. E nos dois casos, o percentual do CDI diz quanto o investimento promete, não quanto risco você corre para receber.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "ao ver qualquer rendimento, pergunte: quanto foi o CDI no mesmo período?".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: transforme o CDI em reflexo. Viu um rendimento, de um fundo, de uma ação, de um imóvel, pergunte quanto rendeu o CDI no mesmo período. Sem essa pergunta, nenhum número diz se foi bom.

### 6. Aprofundando (≈ 6 min 30 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · como a B3 calcula o CDI", "A2 · a conta do % do CDI", "A3 · as três formas de pagar juros", "A4 · o CDI como régua", "A5 · onde achar, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: o CDI é a taxa média dos empréstimos de um dia entre bancos, calculada pela B3, colada na Selic efetiva; e "% do CDI" quer dizer quanto do CDI de cada dia o investimento paga. Agora, cinco partes. Como a B3 calcula o CDI. A conta exata do percentual. As três formas de um investimento pagar juros. O CDI como régua para julgar qualquer aplicação. E onde achar, com as crenças erradas.

#### A1 — Como a B3 calcula o CDI

**TELA:** um funil. Entram "todas as operações de DI do dia". Filtros: "só de um dia útil", "só prefixadas", "só entre bancos de grupos diferentes (extragrupo)". Sai: "média ponderada pelo volume = taxa DI do dia". Uma caixa de segurança: "se houver menos de 100 operações ou menos de R$ 30 bilhões no dia: taxa DI = Selic efetiva do dia (regra da B3 desde 2018)".

**NARRAÇÃO:**
A B3 publica o método. Todo dia útil, ela pega os empréstimos de um dia entre bancos registrados no seu sistema e fica só com os que interessam: os de exatamente um dia útil, com taxa combinada na hora, e entre bancos de grupos diferentes. Empréstimo dentro do mesmo grupo não conta, porque um banco poderia combinar qualquer taxa com a própria filial.
Com esses, ela faz uma média ponderada pelo volume: operação grande pesa mais.
E há uma regra de segurança. Se num dia houver menos de cem operações, ou menos de trinta bilhões de reais emprestados, a média não é confiável, e a B3 usa a Selic efetiva daquele dia como taxa DI. Ou seja: mesmo no pior caso, o CDI vira a Selic.
Por isso é seguro tratar os dois como irmãos. Não são idênticos por definição, um tem garantia de título público e o outro não, mas a diferença, na prática, tem sido de zero.

#### A2 — A conta do percentual do CDI

**TELA:** a conta em três passos, com o CDI de 13,65% ao ano. "1 · CDI de um dia útil: 1,1365^(1/252) − 1 = 0,0508% (aula 1.2 A2)". "2 · 110% do CDI: 1,10 × 0,0508% = 0,0559% ao dia". "3 · no ano: (1 + 0,000559)^252 − 1 = 15,11%". Ao lado, a conta de bolso, riscada pela metade: "1,10 × 13,65% = 15,02% (aproximação)". Depois, três linhas: "90% do CDI → 12,21%"; "100% → 13,65%"; "120% → 16,60%". E uma linha diferente: "CDI + 2% ao ano → 1,1365 × 1,02 − 1 = 15,92%".

**NARRAÇÃO:**
Como se calcula o rendimento de um percentual do CDI? O percentual incide sobre a taxa **de cada dia**, não sobre a taxa do ano.
Passo um: o CDI de um dia útil. Com treze vírgula sessenta e cinco ao ano, é zero vírgula zero cinco zero oito por cento, como na aula do ano de duzentos e cinquenta e dois dias.
Passo dois: aplique o percentual. Cento e dez por cento de zero vírgula zero cinco zero oito dá zero vírgula zero cinco cinco nove por cento ao dia.
Passo três: componha os duzentos e cinquenta e dois dias do ano. Dá quinze vírgula onze por cento.
A conta de bolso, multiplicar cento e dez por cento por treze e sessenta e cinco, dá quinze vírgula zero dois. Fica perto, um pouco abaixo, porque não compõe o extra de cada dia. Para comparar ofertas, a conta de bolso basta. Para saber quanto vai aparecer no extrato, use a diária.
Com a mesma conta: noventa por cento do CDI rende doze vírgula vinte e um; cento e vinte, dezesseis vírgula sessenta.
E existe outro jeito de escrever: **CDI mais dois por cento**. Aqui não é percentual: é o CDI inteiro mais uma taxa fixa de dois por cento ao ano, compostos. Um vírgula um três seis cinco vezes um vírgula zero dois, menos um: quinze vírgula noventa e dois por cento. Repare que "CDI mais dois" e "cento e dois por cento do CDI" são coisas muito diferentes.

#### A3 — As três formas de pagar juros

**TELA:** três cartões. "Pós-fixado: rende um índice que só se conhece depois (% do CDI, CDI + x%, Selic). Ex.: CDB 100% do CDI, Tesouro Selic". "Prefixado: a taxa está fixada hoje. Ex.: 13% ao ano. Você sabe quanto terá no vencimento". "Híbrido: inflação + taxa fixa. Ex.: IPCA + 7% (aula 1.4)". Uma seta para "módulo 3: os títulos de cada tipo".

**NARRAÇÃO:**
Um investimento de renda fixa paga juros de uma de três formas.
**Pós-fixado**: rende um índice que só se conhece depois, dia a dia. O percentual do CDI é o caso mais comum, e o Tesouro Selic também é assim.
**Prefixado**: a taxa é fixada hoje. Treze por cento ao ano, por exemplo. Você sabe, desde o primeiro dia, quanto vai ter no vencimento.
**Híbrido**: inflação mais uma taxa fixa, como "IPCA mais sete por cento", que você viu na aula de taxa real. Ele garante um ganho real, não um valor em reais.
Como comparar um prefixado com um pós-fixado? Pense no CDI médio que você espera para o prazo. Se um prefixado de dois anos paga treze por cento, e você espera que o CDI fique, em média, abaixo disso, o prefixado tende a render mais. Se o CDI subir acima, o pós ganha. É uma aposta sobre os juros, e o módulo três ensina a ler a aposta que o próprio mercado está fazendo.

#### A4 — O CDI como régua

**TELA:** um painel "12 meses até nov/2026 · CDI: 14,14%". Três investimentos inventados, marcados "[exemplo]": "Fundo A rendeu 12,0% → 12,0 ÷ 14,14 = 85% do CDI"; "CDB B, 105% do CDI → ~14,8%"; "Ação C rendeu 20% → 141% do CDI, com risco". Depois, uma régua com duas marcas: "CDI bruto" e "CDI líquido de IR (aula 0.4 A3: 100% do CDI por 1 ano, IR de 17,5%)".

**NARRAÇÃO:**
O CDI é a régua da renda fixa, e é a primeira régua de qualquer investimento.
Funciona assim. Pegue o rendimento de um investimento num período e divida pelo CDI do mesmo período. De dezembro de 2025 a novembro de 2026, o CDI rendeu catorze vírgula catorze por cento. Um fundo inventado que rendeu doze por cento no mesmo período rendeu oitenta e cinco por cento do CDI. Ou seja: ficou atrás do que o dinheiro rendia quase sem esforço.
Duas regras para a régua não enganar. Primeira: mesmo período. Doze meses de um contra doze meses do outro, terminando no mesmo mês. Segunda: líquido com líquido. O CDB de cem por cento do CDI paga imposto de renda; você viu na aula de reserva que, num ano, sobra bem menos que o CDI cheio. Se o outro investimento for isento, compare com o CDI depois do imposto. O módulo três faz essa conta com cuidado.
E uma terceira, que é a do módulo inteiro: render mais que o CDI não é mérito por si. Pode ser só mais risco. A aula cinco começa por aí.

#### A5 — Onde achar, e as crenças erradas

**TELA:** três caminhos. "1 · SGS do Banco Central: série 4389 (CDI ao ano, base 252), 4391 (CDI no mês), 12 (CDI ao dia)". "2 · Site da B3: taxa DI do dia". "3 · Calculadora do Cidadão → Correção de valores → aba CDI: corrige um valor pelo CDI entre duas datas, com percentual". Depois, cinco frases que ganham ✗: "CDI é um investimento", "100% do CDI = 13,65% garantidos no ano", "110% do CDI = CDI + 10%", "o CDI é a meta Selic", "quanto maior o % do CDI, melhor".

**NARRAÇÃO:**
Onde achar. No SGS do Banco Central, a série quatro mil trezentos e oitenta e nove traz o CDI ao ano, e a quatro mil trezentos e noventa e um, o CDI de cada mês, que você usou na primeira aula do módulo um. No site da B3, a taxa DI do dia. E a Calculadora do Cidadão tem uma aba de CDI: você põe o valor, as datas e o percentual, e ela diz quanto o dinheiro teria virado. É o jeito mais rápido de conferir o extrato de um CDB.
As crenças erradas.
"O CDI é um investimento." Não. É uma taxa de referência. Quando alguém diz "aplico no CDI", quer dizer que tem algo que rende um percentual dele.
"Cem por cento do CDI são treze e sessenta e cinco garantidos no ano." Só se o CDI ficar parado. Ele muda a cada decisão do Copom.
"Cento e dez por cento do CDI é o CDI mais dez pontos." Não. É um vírgula uma vez o CDI: cerca de um ponto e meio a mais, hoje.
"O CDI é a meta Selic." É a taxa dos empréstimos entre bancos, colada na Selic efetiva, em geral um décimo abaixo da meta.
"Quanto maior o percentual do CDI, melhor." Um banco que paga cento e trinta por cento do CDI quando os outros pagam cem está dizendo algo sobre o risco dele. É o assunto das próximas aulas.

### 7. Com a IA (≈ 1 min 50 s)

#### IA1 — o básico com a IA

**TELA:** um cartão "peça à IA": "O que é o CDI, quem calcula, e o que quer dizer um CDB que paga 110% do CDI? Use o CDI de hoje, com a fonte e a data." Um cartão "a IA devolveu" (exemplo): "O CDI é a taxa média dos empréstimos de um dia entre bancos, calculada pela B3. 110% do CDI é o CDI mais 10 pontos: com o CDI a 13,65%, 23,65% ao ano." Um cartão "confira": "definição ✓"; "110% = CDI + 10 pontos ✗ (1,1 × CDI ≈ 15% na conta de bolso)"; "o CDI tem fonte e data?".

**NARRAÇÃO:**
Agora, a aula feita com um assistente de IA. Primeiro, o básico. Peça: "o que é o CDI, quem calcula, e o que quer dizer um CDB que paga cento e dez por cento do CDI? Use o CDI de hoje, com a fonte e a data".
Uma resposta típica acerta a definição: a taxa média dos empréstimos de um dia entre bancos, calculada pela B3. Confira com a seção dois: certo.
Mas depois ela trata cento e dez por cento como o CDI mais dez pontos: vinte e três vírgula sessenta e cinco ao ano. Errado. Cento e dez por cento é um vírgula uma vez o CDI: uns quinze por cento, pela conta de bolso.
E confira o CDI que ela usou: tem fonte e data? Se veio de memória, pode ser de meses atrás.

#### IA2 — aprofundando com a IA

**TELA:** um cartão "peça à IA": "Pela conta diária de 252 dias úteis, quanto rendem no ano 110% do CDI e 'CDI + 2%', com o CDI a 13,65%? Depois compare um CDB de 100% do CDI por 1 ano com um investimento isento de IR que paga 90% do CDI." Resposta de exemplo: "110% do CDI: 15,02%. CDI + 2% = 102% do CDI = 13,92%. O CDB rende 13,65% e o isento, 12,29%: o CDB ganha." Marcas: "15,02% é a conta de bolso ✗ (diária: 15,11%)"; "CDI + 2% ≠ 102% do CDI ✗ (1,1365 × 1,02 − 1 = 15,92%)"; "bruto contra isento ✗ (CDB líquido em 1 ano: 11,26%: o isento ganha)". Embaixo: "CDI: SGS 4389, com a data".

**NARRAÇÃO:**
Agora, aprofundando. Aplique as partes A dois e A quatro: peça, pela conta diária, quanto rendem cento e dez por cento do CDI e "CDI mais dois por cento"; e compare um CDB de cem por cento do CDI, por um ano, com um investimento isento de imposto que paga noventa por cento do CDI.
Os erros típicos deste nível. Para o cento e dez, ela dá quinze vírgula zero dois: é a conta de bolso, perto do certo; a diária dá quinze vírgula onze. Peça a conta que você pediu.
Ela trata "CDI mais dois" como cento e dois por cento do CDI. São coisas muito diferentes: o CDI inteiro mais dois por cento ao ano, compostos, dá quinze vírgula noventa e dois.
E ela compara o CDB bruto com o isento e diz que o CDB ganha. Líquido com líquido: depois do imposto, o CDB rende onze vírgula vinte e seis, e o isento ganha.
Confira também o CDI que ela usou, de memória ou não: a série quatro mil trezentos e oitenta e nove do SGS, com a data.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o CDI é a taxa média dos empréstimos de um dia entre bancos, apurada pela B3 e colada na Selic efetiva. "Cem por cento do CDI" é render o CDI de cada dia; o percentual incide na taxa diária. E o CDI do mesmo período, líquido com líquido, é a primeira régua de qualquer investimento.
Na próxima aula, o outro lado dos juros: por que, quando eles sobem, o preço de quem paga renda fixa cai.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Com o CDI em 11% ao ano, quanto rende, em um ano, um CDB de 115% do CDI, pela conta de bolso e pela conta diária? E um de "CDI + 1,5%"? *(→ A2)*
2. Um fundo diz que rendeu 10,5% nos últimos 12 meses. No mesmo período, o CDI rendeu 12,3%. Quanto o fundo rendeu em % do CDI, e o que isso diz? *(→ A4)*
3. Você tem duas ofertas: um prefixado de 2 anos a 12% ao ano e um CDB de 100% do CDI, também de 2 anos. O CDI hoje é 13%, e o Copom acaba de começar a cortar. Qual é a aposta em cada escolha? *(→ A3, §4)*

<details><summary>Respostas</summary>

1. Bolso: 1,15 × 11% = **12,65%**. Diária: 1,11^(1/252) − 1 ≈ 0,04142%; × 1,15 ≈ 0,04763%; (1,0004763)^252 − 1 ≈ **12,75%**. CDI + 1,5%: 1,11 × 1,015 − 1 ≈ **12,67%**. (A2)
2. 10,5 ÷ 12,3 ≈ **85% do CDI**: rendeu menos que a referência sem risco de bolsa no mesmo período (comparar também líquido com líquido). (A4)
3. O prefixado trava 12%: ganha se o CDI médio dos 2 anos ficar abaixo de 12%. O CDB acompanha o CDI: ganha se os cortes forem pequenos e o CDI médio ficar acima de 12%. (A3, §4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. No SGS (A5), copie o CDI dos últimos 12 meses (série 4391) e componha (aula 1.1 A1). Confira com a Calculadora do Cidadão, aba CDI, 100%, mesmas datas.
2. Na mesma calculadora, refaça com 90% e com 115% do CDI. Compare com a conta de bolso (A2).
3. Pegue o rendimento de 12 meses de qualquer aplicação que você tenha ou que veja anunciada (sem anotar valores aplicados) e escreva quanto foi em % do CDI do mesmo período (A4).

Os seus números ficam com você.

## Frase-resumo

> **O CDI é a taxa média dos empréstimos de um dia entre bancos, apurada pela B3 e colada na Selic efetiva. "X% do CDI" incide sobre a taxa de cada dia. O CDI do mesmo período, líquido com líquido, é a primeira régua de qualquer investimento.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| CDI (taxa DI) | taxa média dos empréstimos de um dia entre bancos de grupos diferentes, apurada pela B3 todo dia útil |
| Depósito interfinanceiro (DI) | empréstimo de um banco a outro, registrado na B3 |
| Extragrupo | entre instituições de conglomerados diferentes |
| % do CDI | quanto do CDI de cada dia o investimento paga |
| CDI + x% | o CDI inteiro mais uma taxa fixa ao ano, compostos |
| Pós-fixado | rende um índice que só se conhece depois (CDI, Selic) |
| Prefixado | taxa fixada no dia da aplicação |
| Híbrido | inflação mais uma taxa fixa (ex.: IPCA + 7%) |
| Régua (benchmark) | referência com que se compara um rendimento; o CDI é a primeira |
| Selic efetiva (over) | taxa média dos empréstimos de um dia com garantia de título público (aula 2.2) |
