# Aula 13.1 — Câmbio: o que move o dólar

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 13 · Câmbio, investir fora e derivativos |
| Duração-alvo | ~11,2 min de narração (≈ 1.957 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno explica o que é a taxa de câmbio (reais por dólar), o que é a PTAX e onde achá-la; diz o que move o dólar (juros dos dois países, inflação, risco-país, fluxo de dinheiro e o dólar no mundo) e por que nenhuma dessas forças age sozinha; calcula o resultado em reais de um ativo em dólar quando o real sobe ou cai, inclusive a diferença entre "o dólar caiu 20%" e "o real subiu 20%"; explica por que o dólar futuro fica acima do dólar de hoje sem que isso seja previsão; e refuta "o dólar só sobe" e "dólar alto é sinal de que vai cair". |
| Pré-requisito | Aula 2.2 (Selic e as ondas da decisão do Copom, → aula 2.2 A3); aula 2.6 (câmbio como fonte de risco de mercado, → aula 2.6 A1); usa a variação percentual e a matemática das quedas (→ aula 1.2 A4), o risco soberano (→ aula 2.8 A4) e o caso de out–dez/2026 (→ aula 7.14 §3) |
| Fontes (internas, não narradas) | GRADE: "a escrever" (era a parte "câmbio" da v0 14.3; a dolarização vai para 17.19) · CGA · C-Pro I 1.9 · **BCB, SGS, série 1 (dólar comercial, venda, PTAX)**, https://api.bcb.gov.br/dados/serie/bcdata.sgs.1/dados?formato=json&dataInicial=01/01/2026&dataFinal=31/12/2026 e os mesmos pedidos para 2019–2025 (lido 2026-12-15): 23/10/2026 R$ 5,0377; 26/10/2026 R$ 5,5007; 23/11/2026 R$ 5,9708 (máxima de 2026); 27/11/2026 R$ 5,5430; 15/12/2026 R$ 5,7868; mínima de 2026 em 11/05 (R$ 4,8973); 02/01/2024 R$ 4,8916 → 31/12/2024 R$ 6,1923; 02/01/2025 R$ 6,2086 → 31/12/2025 R$ 5,5024; máxima de 2020 em 14/05/2020 (R$ 5,9372) · **BCB, Estudo Especial nº 42/2019, "A taxa de câmbio de referência Ptax"**, https://www.bcb.gov.br/conteudo/relatorioinflacao/EstudosEspeciais/EE042_A_taxa_de_cambio_de_referencia_Ptax.pdf (lido 2026-12-15): nome vem da transação PTAX800 do Sisbacen; desde julho de 2011 (Circular 3.506/2010), média de quatro consultas aos dealers (janelas sorteadas que começam às 10h, 11h, 12h e 13h), excluídas as duas maiores e as duas menores taxas; referência de contratos de câmbio da B3 e "principal referência de cotação para o público em geral" · **BCB, Análise do Mercado de Câmbio, 1º trimestre de 1999**, https://www.bcb.gov.br/rex/MerCambio/Port/cambio991/1999-1Pol%C3%ADticaCambial.asp?frame=1 (lido 2026-12-15): Comunicado 6.565, de 18/01/1999: o BCB "deixaria que o mercado definisse a taxa de câmbio", intervindo só ocasionalmente · **Receita Federal, Perguntas e Respostas IRPF 2026**, perg. 474, https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/perguntas-e-respostas/dirpf/p-r-irpf-2026-v1-00-2026-04-23.pdf (lido 2026-12-15): conversão de aplicações no exterior pela cotação de fechamento "para venda" do BCB na data da aquisição · **Ministério da Fazenda, Perguntas e respostas Lei 14.754 e IN RFB 2.180**, item 21, https://www.gov.br/fazenda/pt-br/acesso-a-informacao/perguntas-frequentes/tributacao-offshore/29-4-24-perguntas-e-respostas-offshores-lei-14-754-e-in-rfb-2-180.pdf (lido 2026-12-15): custo pela cotação de **compra** na data da compra e valor recebido pela cotação de **venda** na liquidação. As duas fontes oficiais divergem na cotação da compra: **[não verificado: qual prevalece; IN RFB 2.180, art. 9º, não aberta]**; a aula só diz "confira a regra do ano" · **Decreto 6.306/2007 (IOF), art. 15-B**, https://www.planalto.gov.br/ccivil_03/_ato2007-2010/2007/decreto/d6306.htm (lido 2026-12-15): alíquotas do IOF de câmbio com redações em disputa (Decreto 12.499/2025, DLG 176/2025, ADC 96 no STF) → **[não verificado: alíquota vigente por operação]**; a aula só diz que o IOF de câmbio existe e varia por operação · contexto do caso de out–nov/2026 (eleição, votação fiscal, novo ministro da Fazenda): aula 7.14 §3 e caderno `M7-metricas-de-fii.md` §7 (fontes lá) · Selic 13,75% (macro de referência de 15/12/2026) · juros americanos de 4% e inflação americana de 2,5%: **[exemplo]**, não são dados · o que move o câmbio (juros, inflação, risco-país, fluxo, dólar global) e a conta do dólar futuro pela diferença de juros: **[análise]**, raciocínio de livro-texto, sem fonte primária aberta · CDS e EMBI como medidas de risco-país: só o conceito, **sem número** |
| Caso real | O dólar entre outubro e dezembro de 2026, pela PTAX de venda do Banco Central: R$ 5,04 em 23/10; R$ 5,50 em 26/10, primeiro pregão depois do 2º turno da eleição (+9,2% num dia); R$ 5,97 em 23/11, a máxima do ano, no dia da votação do ajuste fiscal (+18,5% desde 23/10); R$ 5,54 em 27/11, com a confirmação do novo ministro da Fazenda (−7,2% em quatro dias úteis); R$ 5,79 em 15/12. E dois anos inteiros: 2024 (+26,6%) e 2025 (−11,4%). Nenhuma previsão: só o que aconteceu, com data e fonte. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita do zero (GRADE: "a escrever"). Só a mecânica do câmbio; **para que** dolarizar e quanto é 17.19, só mencionado. O imposto de quem investe fora é a aula 13.2. Decisões aplicadas por recomendação (dono avalia): D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um gráfico de linha da PTAX de 23/10 a 23/11/2026, subindo de R$ 5,04 para R$ 5,97. Um ativo inventado ao lado, "US$ 1.000, parado em dólar". O balão: "não mexi em nada e ganhei 18%?".

**NARRAÇÃO:**
Em outubro de dois mil e vinte e seis, alguém tinha mil dólares aplicados lá fora. O investimento não se mexeu em dólar. Um mês depois, em reais, valia dezoito por cento a mais. Ganhou o quê? E por que, quatro dias depois, devolveu um terço disso? Esta aula abre o câmbio por dentro.

### 2. O conceito: o câmbio é um preço (≈ 1 min 50 s)

**TELA:** uma etiqueta de preço: "US$ 1 = R$ 5,79 (PTAX de venda, 15/12/2026)". Embaixo, duas setas: "dólar sobe = o real perde valor (R$ 5,79 → R$ 6,00)" e "dólar cai = o real ganha valor (R$ 5,79 → R$ 5,50)". Depois, uma balança: de um lado, "quem quer dólar: importador, quem viaja, quem investe fora, quem paga dívida em dólar"; do outro, "quem traz dólar: exportador, investidor estrangeiro, turista". Rodapé: "câmbio flutuante desde 18/01/1999 (BCB, Comunicado 6.565): o mercado define, o BC intervém às vezes". Por fim, a fórmula: "resultado em reais = (1 + resultado em dólar) × (1 + variação do dólar) − 1".

**NARRAÇÃO:**
A **taxa de câmbio** é o preço de uma moeda em outra. No Brasil, quase sempre se fala em reais por dólar: quantos reais custa um dólar. Em quinze de dezembro de dois mil e vinte e seis, cinco reais e setenta e nove centavos.
Repare na direção, porque ela confunde. Quando o dólar sobe, de cinco e setenta e nove para seis, o real perdeu valor: você precisa de mais reais para o mesmo dólar. Quando o dólar cai, o real ganhou valor.
E quem faz esse preço? Desde janeiro de mil novecentos e noventa e nove, o Brasil tem **câmbio flutuante**: o Banco Central deixa o mercado definir a taxa, e só intervém de vez em quando. O preço sai do encontro de quem quer dólar, como o importador, quem viaja e quem investe fora, com quem traz dólar, como o exportador e o investidor estrangeiro. Mais gente querendo dólar do que trazendo, o dólar sobe.
Para quem investe, o que importa é isto: um ativo cotado em dólar tem **dois** resultados. O dele, em dólar, e o do câmbio. Em reais, os dois se multiplicam. Um ativo que ficou parado em dólar, com o dólar subindo dez por cento, rendeu dez por cento em reais. E o contrário também: o ativo pode subir lá fora e você perder aqui, se o dólar cair mais.
Por isso a aula sobre os tipos de risco pôs o câmbio entre as fontes de risco de mercado. Hoje você vê de onde ele vem.

### 3. Exemplo real: o dólar de outubro a dezembro de 2026 (≈ 1 min 40 s)

**TELA:** o gráfico da PTAX de venda (BCB, série 1), com quatro pontos marcados: "23/10: R$ 5,0377" · "26/10: R$ 5,5007 (+9,2% num dia) · 1º pregão após o 2º turno" · "23/11: R$ 5,9708 (+18,5% desde 23/10) · máxima de 2026 · votação do ajuste fiscal" · "27/11: R$ 5,5430 (−7,2% em 4 dias úteis) · novo ministro da Fazenda confirmado". Ao lado, os US$ 1.000 em reais: "R$ 5.037,70 → R$ 5.970,80 → R$ 5.543,00". Embaixo, dois anos inteiros: "2024: R$ 4,89 → R$ 6,19 (+26,6%)" · "2025: R$ 6,21 → R$ 5,50 (−11,4%)". Rodapé: "BCB, SGS série 1, lido em 15/12/2026 · contexto: aula 7.14 §3 · caso de estudo, não previsão".

**NARRAÇÃO:**
Agora o caso, com a PTAX de venda do Banco Central.
Em vinte e três de outubro de dois mil e vinte e seis, o dólar estava em cinco reais e quatro centavos. No dia vinte e seis, o primeiro pregão depois do segundo turno da eleição, foi a cinco e cinquenta. Nove por cento num dia. Você viu esse mesmo dia na aula sete ponto catorze, quando os juros longos saltaram e os fundos imobiliários caíram juntos.
O dólar continuou subindo. Em vinte e três de novembro, dia da votação do ajuste fiscal, chegou a cinco e noventa e sete, a máxima do ano. Dezoito e meio por cento acima de outubro. E em vinte e sete de novembro, com a confirmação do novo ministro da Fazenda, voltou a cinco e cinquenta e quatro. Sete por cento abaixo, em quatro dias.
Os mil dólares da abertura: cinco mil e trinta e sete reais em outubro, cinco mil novecentos e setenta em novembro, cinco mil quinhentos e quarenta e três quatro dias depois. Sem o investimento mudar um centavo em dólar.
E em anos inteiros? Em dois mil e vinte e quatro, o dólar subiu vinte e seis e meio por cento. Em dois mil e vinte e cinco, caiu onze. O câmbio anda muito, e nos dois sentidos.

### 4. O que você abre mão (≈ 30 s)

**TELA:** dois pratos de uma balança. "Ativo em dólar: protege quando o real perde valor". "Mas: o real também ganha valor (2025: −11,4%), e o câmbio soma oscilação ao que você já tinha". Uma etiqueta: "quanto ter em dólar é estratégia: módulo 17".

**NARRAÇÃO:**
Ter algo cotado em dólar ajuda quando o real perde valor, como no fim de dois mil e vinte e seis. Mas o real também ganha valor, como em dois mil e vinte e cinco, e aí o câmbio tira do seu resultado. Você troca uma incerteza por outra. Quanto ter em dólar, e por quê, é estratégia de carteira: fica para o módulo dezessete.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "antes de explicar o dólar do dia, olhe a data e o número; a notícia vem depois".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: toda alta do dólar ganha uma explicação no dia seguinte. Antes de acreditar nela, confira se o número e a data batem com a notícia.

### 6. Aprofundando (≈ 6 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · a conta em reais, e a armadilha do 20%", "A2 · juros: por que o dólar futuro é mais alto", "A3 · inflação, risco-país e fluxo", "A4 · a PTAX: onde achar e para que serve", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: o câmbio é um preço, e um ativo em dólar tem dois resultados. Agora, cinco partes: a conta completa, o que os juros fazem com o dólar, as outras forças, onde achar a taxa oficial, e as crenças erradas.

#### A1 — A conta em reais, e a armadilha do 20%

**TELA:** a fórmula: "resultado em reais = (1 + r em dólar) × (1 + variação do dólar) − 1". Quatro linhas, "[exemplo]", ativo que sobe 10% em dólar: "dólar +20%: 1,10 × 1,20 − 1 = +32%" · "dólar −20%: 1,10 × 0,80 − 1 = −12%" · "real se valoriza 20% → dólar = 1 ÷ 1,20 − 1 = −16,7% → 1,10 × 0,833 − 1 = −8,3%" · "real se desvaloriza 20% → dólar = 1 ÷ 0,80 − 1 = +25% → 1,10 × 1,25 − 1 = +37,5%". Um aviso em vermelho: "'o dólar caiu 20%' ≠ 'o real subiu 20%'". Embaixo, com a PTAX: "R$ 5,00 → real +20% → R$ 4,17 · R$ 5,00 → dólar −20% → R$ 4,00".

**NARRAÇÃO:**
A conta completa: um mais o resultado em dólar, vezes um mais a variação do dólar, menos um. As variações se multiplicam, como você viu na aula um ponto dois.
Um ativo que subiu dez por cento lá fora. Se o dólar subiu vinte, em reais você ganhou trinta e dois, não trinta. Se o dólar caiu vinte, perdeu doze: um vírgula um vezes zero vírgula oito.
Agora, a armadilha. "O dólar caiu vinte por cento" e "o real subiu vinte por cento" não são a mesma coisa. Com o dólar a cinco reais, o dólar cair vinte por cento leva a quatro reais. Já o real valorizar vinte por cento quer dizer que cada real compra vinte por cento mais dólar: o dólar vai a cinco dividido por um vírgula dois, quatro reais e dezessete. Uma queda de dezesseis e sete décimos por cento no dólar.
Do outro lado, o real perder vinte por cento faz o dólar subir vinte e cinco: cinco dividido por zero vírgula oito, seis e vinte e cinco.
Por isso, quando ler "real sobe" ou "real cai", converta primeiro para a variação do dólar. Depois, multiplique.

#### A2 — Juros: por que o dólar futuro é mais alto

**TELA:** dois potes. "Brasil: Selic 13,75% ao ano (15/12/2026)". "Lá fora: 4% ao ano [exemplo]". Uma seta grossa do pote de juros baixos para o de juros altos: "dinheiro procura juro maior → traz dólar → o real tende a se valorizar (aula 2.2 A3: o câmbio reage)". Depois, a conta do preço combinado hoje para daqui a 1 ano, marcada "[análise]": "R$ 5,7868 × 1,1375 ÷ 1,04 ≈ R$ 6,33". Rótulo: "não é previsão: é a diferença de juros". Uma ponte: "o contrato que fixa esse preço: aula 13.3".

**NARRAÇÃO:**
A primeira força é a dos juros. Quando o juro no Brasil é bem maior que lá fora, aplicar aqui paga mais. Investidores trazem dólares para ganhar a diferença, e isso tende a valorizar o real. Quando o Copom sobe a Selic, é uma das ondas que você viu na aula dois ponto dois: o câmbio reage.
Mas o juro alto tem um outro lado, e ele explica uma coisa que assusta muita gente. O preço do dólar combinado hoje para daqui a um ano é mais alto que o de hoje. Por quê?
Faça a conta, com juros de exemplo lá fora. Quem tem reais pode aplicar a treze e setenta e cinco por cento. Quem tem dólar, a quatro. Para ninguém ganhar sem risco trocando uma moeda pela outra, o dólar daqui a um ano precisa custar mais, na proporção da diferença dos juros. Cinco e setenta e nove, vezes um vírgula um três sete cinco, dividido por um vírgula zero quatro: uns seis reais e trinta e três.
Isso não é o mercado prevendo que o dólar vai a seis e trinta e três. É só a diferença de juros, embutida no preço. O contrato que fixa esse preço você vê na aula treze ponto três.

#### A3 — Inflação, risco-país e fluxo

**TELA:** três cartões. "Inflação, no longo prazo, [análise]: se os preços aqui sobem mais que lá, o real compra menos e o dólar tende a subir. Exemplo: 4,82% aqui × 2,5% lá [exemplo], por 10 anos → (1,0482 ÷ 1,025)^10 − 1 ≈ +25%". "Risco-país: quanto o mundo cobra a mais para emprestar ao Brasil; medido pelo prêmio do seguro contra calote (CDS) e pela diferença de juros dos títulos do país em dólar (EMBI); medo fiscal → risco sobe → dólar sobe (aula 2.8 A4)". "Fluxo: exportação, importação, investimento estrangeiro; e o dólar no mundo: quando o dólar se fortalece contra todas as moedas, o real costuma ir junto". Embaixo: "nenhuma força age sozinha: o preço do dia é a soma delas, e da expectativa sobre elas".

**NARRAÇÃO:**
A segunda força é a **inflação**, e ela age devagar. Se os preços no Brasil sobem mais que lá fora, ano após ano, o real compra cada vez menos, e o dólar tende a subir para compensar. Com inflação de quatro vírgula oito por cento aqui e, de exemplo, dois e meio lá, em dez anos a diferença acumulada passa de vinte e cinco por cento. É uma tendência de longo prazo, não uma regra para o mês que vem.
A terceira é o **risco-país**: quanto o mundo cobra a mais para emprestar ao Brasil, em vez de a um país considerado seguro. Ele aparece no preço do seguro contra um calote do governo, que o mercado chama de CDS, e na diferença de juros dos títulos brasileiros em dólar. Você viu na aula dois ponto oito que o risco soberano é o menor daqui, mas não é zero. Quando cresce o medo sobre as contas do governo, o risco-país sobe, o dinheiro sai, e o dólar sobe. Foi a cara de outubro e novembro de dois mil e vinte e seis.
A quarta é o **fluxo**: dólares que entram com exportação e investimento, e saem com importação, viagens, remessas. E, por cima de tudo, o **dólar no mundo**: quando ele se fortalece contra todas as moedas, o real costuma ir junto.
Nenhuma dessas forças age sozinha. O preço do dia é a soma de todas, e da expectativa sobre elas. Por isso juro alto não garante real forte: se o risco-país sobe mais, o dólar sobe mesmo com a Selic alta.

#### A4 — A PTAX: onde achar e para que serve

**TELA:** a página de cotações do Banco Central, com "Dólar americano (USD) · compra · venda". Um relógio com quatro janelas sorteadas: "10h · 11h · 12h · 13h (cada uma com 10 minutos)" → "descarta as 2 maiores e as 2 menores · média das restantes · PTAX do dia = média das 4". Usos: "contratos de câmbio da B3 · conversão na declaração do IR (perg. 474) · referência para o público". Um cartão "na sua mão: o dólar que você paga ≠ PTAX: + diferença do banco (spread) + IOF de câmbio (Decreto 6.306, art. 15-B; alíquota por operação, confira a vigente)". Um aviso: "fontes oficiais divergem sobre a cotação na compra (Receita, perg. 474: venda; Fazenda, item 21: compra) · confira a regra do ano com o contador".

**NARRAÇÃO:**
O número que este módulo usa é a **PTAX**, a taxa de referência do Banco Central. O nome vem de um sistema antigo do BC. Desde dois mil e onze, ela é calculada assim: quatro vezes por dia, em janelas sorteadas que começam às dez, às onze, ao meio-dia e à uma, o BC consulta os bancos que negociam câmbio. Joga fora as duas cotações mais altas e as duas mais baixas, e tira a média. A PTAX do dia é a média das quatro consultas, de compra e de venda.
Onde achar: no site do Banco Central, em cotações, ou na série um do sistema de séries temporais do BC, que dá o histórico inteiro, dia a dia.
Para que serve: é a referência dos contratos de câmbio da bolsa, e é a cotação que a Receita manda usar para converter investimentos no exterior na declaração. Atenção: duas publicações oficiais falam em cotações diferentes para a data da compra. Confira a regra do ano com quem faz a sua declaração.
E o dólar que você paga de fato nunca é a PTAX. Em cima dela vem a diferença que o banco ou a corretora cobra, o spread, e o IOF de câmbio, um imposto com alíquota diferente para cada tipo de operação. As alíquotas mudaram em dois mil e vinte e cinco e ainda estão em disputa; confira a vigente antes de mandar dinheiro.

#### A5 — As crenças erradas

**TELA:** quatro frases que ganham ✗. "'O dólar só sobe'" → "2025: −11,4% · 23 a 27/11/2026: −7,2% (§3)". "'Dólar futuro acima do de hoje = o mercado prevê alta'" → "é a diferença de juros (A2)". "'Juro alto = real forte, sempre'" → "o risco-país pode pesar mais (A3)". "'Real subiu 20% = dólar caiu 20%'" → "dólar −16,7% (A1)". Embaixo: "'dólar alto é sinal de que vai cair' → ninguém sabe o próximo passo; o câmbio não tem 'preço certo' de curto prazo [análise]".

**NARRAÇÃO:**
Agora, as crenças erradas.
"O dólar só sobe." Em dois mil e vinte e cinco, caiu onze por cento. Em quatro dias de novembro de dois mil e vinte e seis, caiu sete.
"Se o dólar futuro está acima do de hoje, o mercado está prevendo alta." Não: é a diferença de juros embutida no preço.
"Juro alto quer dizer real forte, sempre." O juro atrai dinheiro, mas o risco-país pode afastar mais.
"O real subiu vinte por cento, então o dólar caiu vinte." Caiu dezesseis e sete décimos.
E uma quinta, mais perigosa: "o dólar está alto, então vai cair". Pode cair, pode subir mais. No curto prazo, o câmbio não tem um preço certo para o qual volte. Essa é uma leitura nossa, e é por isso que este módulo ensina a medir o efeito do câmbio, não a adivinhá-lo.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, o básico: o que move o dólar. Depois, o aprofundamento: a conta em reais e o dólar futuro.

#### IA1 — o básico com a IA

**TELA:** o pedido: "O que faz o dólar subir ou cair em relação ao real? E qual foi o dólar de hoje?" Marcas: "juros, inflação, risco-país, fluxo ✓"; "um valor de dólar 'de hoje' sem data nem fonte ✗"; "'o Banco Central fixa o dólar' ✗ (câmbio flutuante desde 1999)". Lista "confira": "1 · as forças, e que nenhuma age sozinha"; "2 · qualquer cotação com data e fonte (PTAX, BCB)"; "3 · flutuante: o BC só intervém às vezes".

**NARRAÇÃO:**
Peça a explicação e confira três coisas. As forças: juros, inflação, risco-país, fluxo, e que nenhuma age sozinha. Qualquer cotação que ela der precisa ter data e fonte; a IA costuma devolver um número antigo como se fosse de hoje. E se ela disser que o Banco Central fixa o dólar, está errada: o câmbio é flutuante desde mil novecentos e noventa e nove.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Um ETF subiu 8% em dólar no ano; o real se valorizou 25% no mesmo período. Qual meu resultado em reais?" Confira: "dólar = 1 ÷ 1,25 − 1 = −20% → 1,08 × 0,80 − 1 = −13,6% ✓"; "8% − 25% = −17% ✗ (somou e não converteu)". "2 · O dólar para daqui a um ano está mais caro que o de hoje. O mercado prevê alta?" Confira: "não necessariamente: diferença de juros ✓"; "sim, é a expectativa do mercado ✗".

**NARRAÇÃO:**
Dois pedidos.
O primeiro, a conta, com a armadilha de propósito: o real valorizou vinte e cinco por cento. A resposta certa converte primeiro: o dólar caiu vinte por cento. Depois multiplica: um vírgula zero oito vezes zero vírgula oito, menos um. Perda de treze vírgula seis por cento. Se a IA somar e subtrair percentuais, ou tratar "real subiu vinte e cinco" como "dólar caiu vinte e cinco", corrija.
O segundo, o dólar futuro. Se a IA disser que o preço mais alto é a previsão do mercado, peça a ela que refaça a conta com os juros dos dois países. A diferença de juros explica quase tudo.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o câmbio é um preço, feito pelo mercado. Juros, inflação, risco-país e fluxo o empurram, juntos. Um ativo em dólar tem dois resultados, que se multiplicam; e "o real subiu vinte" não é "o dólar caiu vinte".
Na próxima aula: os caminhos para investir fora sem sair do Brasil, e o que cada um custa.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Um ativo subiu 5% em dólar no ano e o dólar foi de R$ 5,00 para R$ 4,50. Qual foi o resultado em reais? *(→ A1)*
2. O jornal diz "o real se valorizou 25% no ano". Quanto o dólar caiu? *(→ A1)*
3. O Copom sobe a Selic e, na mesma semana, o dólar sobe. Isso contradiz a aula? *(→ A2, A3)*

<details><summary>Respostas</summary>

1. Dólar: 4,50 ÷ 5,00 − 1 = −10%. Em reais: 1,05 × 0,90 − 1 = **−5,5%**. (A1)
2. Dólar = 1 ÷ 1,25 − 1 = **−20%** (não −25%). (A1)
3. **Não**: o juro alto atrai dinheiro, mas nenhuma força age sozinha; se o risco-país ou o dólar no mundo pesam mais, o dólar sobe mesmo assim. (A2, A3)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Na série 1 do Banco Central (ou na página de cotações), anote a PTAX de venda do primeiro e do último dia útil do ano passado e calcule a variação do dólar no ano (A4, A1).
2. Escolha um ativo inventado que subiu 10% em dólar e calcule o resultado em reais em quatro cenários: dólar +20%, dólar −20%, real valorizando 20% e real desvalorizando 20% (A1). Este é o exercício do módulo.
3. Com a Selic do dia e um juro de exemplo lá fora, calcule o dólar "de daqui a um ano" pela diferença de juros e escreva, em uma frase, por que ele não é uma previsão (A2).

## Frase-resumo

> **O câmbio é um preço feito pelo mercado: juros, inflação, risco-país e fluxo o empurram, juntos. Um ativo em dólar tem dois resultados, que se multiplicam; e "o real subiu 20%" quer dizer "o dólar caiu 16,7%".**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Taxa de câmbio | preço de uma moeda em outra; no Brasil, reais por dólar |
| Valorização / desvalorização do real | o real compra mais / menos dólar; o dólar cai / sobe |
| Câmbio flutuante | regime em que o mercado define a taxa e o BC só intervém às vezes (Brasil, desde 1999) |
| PTAX | taxa de referência do BCB: média de 4 consultas diárias aos dealers |
| Spread de câmbio | diferença entre a cotação de referência e a que o banco cobra de você |
| IOF de câmbio | imposto sobre operações de câmbio, com alíquota por tipo de operação |
| Diferencial de juros | diferença entre os juros de dois países; explica o dólar futuro mais alto |
| Dólar futuro | preço do dólar combinado hoje para uma data futura (contrato: aula 13.3) |
| Risco-país | prêmio que o mundo cobra para emprestar ao país; medido por CDS e EMBI |
| CDS | seguro contra o calote de um devedor; o preço do CDS do Brasil mede o risco-país |
| Fluxo cambial | dólares que entram e saem do país (comércio, investimento, remessas) |
