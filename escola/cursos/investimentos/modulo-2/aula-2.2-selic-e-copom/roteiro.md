# Aula 2.2 — Selic e Copom

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 2 · Risco × retorno e o sistema financeiro |
| Duração-alvo | ~12,3 min de narração (≈ 2153 palavras a ~175 palavras/min; sem teto: o básico e depois a seção narrada "Aprofundando") |
| Objetivo | Ao final, o aluno explica o que é a Selic (a taxa e a meta), quem a decide e como (Copom: membros, calendário, comunicado, ata), por que o Banco Central sobe ou desce os juros para levar a inflação à meta e por que o efeito demora, diferencia a meta da Selic efetiva, calcula a Selic real e lê uma ata do Copom para dizer o que ela decidiu e o que sinaliza. |
| Pré-requisito | Aulas 2.1 (o Banco Central e o CMN, → aula 2.1 A1, A2) e 1.3 (a meta de inflação, → aula 1.3 A4); usa a taxa real da aula 1.4 (→ aula 1.4 A1) e o ponto percentual da aula 1.2 (→ aula 1.2 A4) |
| Fontes (internas, não narradas) | Caderno `M3-renda-fixa-e-tesouro.md` §0, item "Selic" (taxa básica definida pelo Copom a cada ~45 dias; 13,75% em dez/2026; "quando a Selic sobe, todo o resto dos juros do país sobe junto") · `02-metodo-de-analise-fii.md` §0 (Selic meta 13,75% mantida no Copom 283 de 09/12/2026; Selic real implícita ~8,5%) · aula 1.2 §3 (Selic 15% em jun/2025 → 13,75% em dez/2026) · aula 1.3 A4 · aula 1.4 §3 (2021: CDI 4,44%, IPCA 10,06%) · **Res. BCB 61/2021**, Regulamento do Copom, https://www.bcb.gov.br/api/conteudo/app/normativos/exibenormativo?p1=Resolu%C3%A7%C3%A3o%20BCB&p2=61 (lido 2026-12-15): art. 1º (define a meta para a Selic; Selic = "taxa média ajustada dos financiamentos diários apurados no Sistema Especial de Liquidação e de Custódia (Selic) para títulos públicos federais"; vigência a partir do dia útil seguinte ao fim da reunião), art. 2º (membros: presidente e diretores do BC), art. 3º (8 reuniões ordinárias por ano; calendário divulgado até o fim de junho do ano anterior), art. 5º (duas sessões), art. 6º (maioria simples; voto de qualidade do presidente), art. 7º (comunicado no dia da 2ª sessão, a partir das 18h30, com o voto de cada membro), art. 8º (ata em até 4 dias úteis) · **BCB/SGS série 432 (meta Selic)**, https://api.bcb.gov.br/dados/serie/bcdata.sgs.432/dados?formato=json&dataInicial=01/01/2019&dataFinal=15/12/2026 (lido 2026-12-15): 2,00% a partir de 06/08/2020; 2,75% em 18/03/2021; 9,25% em 09/12/2021; 13,75% em 04/08/2022 (até 03/08/2023); 10,50% em 09/05/2024; 15,00% em 19/06/2025; 14,75% em 19/03/2026; 14,50% em 30/04/2026; 14,25% em 18/06/2026; 14,00% em 06/08/2026; 13,75% em 17/09/2026 · **BCB/SGS série 1178 (Selic efetiva, anualizada base 252)**, https://api.bcb.gov.br/dados/serie/bcdata.sgs.1178/dados?formato=json&dataInicial=01/11/2026&dataFinal=15/12/2026 (lido 2026-12-15): 13,65% de 03/11 a 14/12/2026 · **BCB, comunicados do Copom**, https://www.bcb.gov.br/api/servico/sitebcb/copom/comunicados?quantidade=3 (lido 2026-12-15): 281ª (16/09/2026) "reduz a taxa Selic para 13,75%"; 282ª (04/11/2026) e 283ª (09/12/2026) "mantém a taxa Selic em 13,75%" · **Ata da 283ª reunião (8 e 9/12/2026)**, publicada em 15/12/2026, https://www.bcb.gov.br/content/copom/atascopom/Copom283-not20261209283.pdf (texto lido via https://www.bcb.gov.br/api/servico/sitebcb/copom/atas_detalhes?nro_reuniao=283, 2026-12-15): seções A–D; Focus 5,2% (2026) e 5,3% (2027); projeção do Copom de 3,6% para o 2º tri de 2028, "atual horizonte relevante"; riscos "com assimetria altista"; "a política monetária em patamar restritivo mantém taxas de juros do crédito livre bastante elevadas"; "o arrefecimento da demanda agregada é um elemento essencial"; "exige-se uma restrição monetária maior e por mais tempo do que outrora seria apropriado"; decisão de manter 13,75%; "serenidade e cautela"; votantes: Gabriel Muricca Galípolo (presidente) e mais seis diretores · LC 179/2021 (objetivos do BC, lida para a aula 2.1) |
| Caso real | O ciclo de 2020 a 2026: Selic de 2% (ago/2020) a 13,75% (ago/2022), com a inflação de 2021 em 10,06%; a 15% (jun/2025); cortes de 0,25 ponto a partir de mar/2026 até 13,75% (set/2026); mantida em nov e dez/2026. E a ata da 283ª reunião, publicada em 15/12/2026, lida parte por parte. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Traz do caderno M3 §0 o item "Selic" inteiro (definição, Copom a cada ~45 dias, 13,75% em dez/2026, "quando a Selic sobe, o resto dos juros sobe junto"), agora com o mecanismo e a leitura da ata. O CDI fica para a aula 2.3; o efeito dos juros no preço, para a 2.4. Exercício do módulo (GRADE: "ler uma ata do Copom") feito aqui. Decisões aplicadas por recomendação (dono avalia): D6 ("Com a IA"), D7 ("Da prática" [análise]). · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um relógio marcando "18h30 · 9 de dezembro de 2026". Na tela do site do Banco Central, uma manchete: "Copom mantém a taxa Selic em 13,75% a.a.". Da manchete saem setas para quatro ícones: "seu CDB", "o Tesouro Selic", "o financiamento do carro", "o rotativo do cartão".

**NARRAÇÃO:**
Nove de dezembro de 2026, seis e meia da tarde. O Banco Central publica uma frase curta: a Selic fica em treze vírgula setenta e cinco por cento ao ano. Essa frase mexe no rendimento do seu CDB, no preço do financiamento do carro e no valor de quase todo investimento do país. Quem escreve essa frase, como decide, e como você lê o que ela quer dizer, é o assunto desta aula.

### 2. O conceito: a Selic e o Copom (≈ 1 min 50 s)

**TELA:** um termostato com o rótulo "Selic". Ao lado, um termômetro "inflação (IPCA)" com a faixa da meta, 1,5% a 4,5%. Duas setas: "inflação acima da meta → Copom sobe a Selic → crédito mais caro, menos consumo → a inflação desacelera"; "inflação abaixo → Copom corta". Depois, duas definições: "Selic: a taxa média dos empréstimos de um dia entre bancos, com garantia de títulos públicos"; "meta Selic: o número que o Copom anuncia, 8 vezes por ano". Rodapé: "Res. BCB 61/2021".

**NARRAÇÃO:**
A **Selic** é a taxa básica de juros do Brasil. Tecnicamente, é a taxa média dos empréstimos de um dia entre bancos, feitos com títulos do governo como garantia. Como é o empréstimo mais seguro e mais curto da economia, todos os outros juros partem dela: o do CDB, o do financiamento, o do cartão.
Quem define a Selic é o **Copom**, o Comitê de Política Monetária, formado pelo presidente e pelos diretores do Banco Central. Ele se reúne oito vezes por ano, mais ou menos a cada quarenta e cinco dias. Em cada reunião, decide um número: a **meta para a taxa Selic**. É esse número que vira manchete.
Por que mexer nos juros? Por causa da meta de inflação, que você viu no módulo um. O objetivo do Banco Central, por lei, é manter os preços estáveis. A Selic funciona como um termostato. Quando a inflação está acima da meta, o Copom sobe os juros. Crédito mais caro significa menos compras a prazo e menos investimento das empresas; guardar dinheiro passa a render mais; a procura por bens e serviços esfria, e os preços sobem mais devagar. Quando a inflação está baixa e a economia fraca, o Copom corta, e o efeito é o contrário.
A regra de ouro desta aula, que vem do caderno do curso: quando a Selic sobe, quase todos os outros juros do país sobem junto. E quando ela cai, eles caem.

### 3. Exemplo real: o ciclo de 2020 a 2026 (≈ 1 min 25 s)

**TELA:** um gráfico em degraus da meta Selic (Banco Central, série 432), de 2020 a dezembro de 2026. Marcas: "ago/2020: 2,00%"; "mar/2021: começa a subir"; "ago/2022: 13,75%"; "ago/2023: começa a cair"; "mai/2024: 10,50%"; "jun/2025: 15,00%"; "mar a set/2026: cinco cortes de 0,25 ponto, até 13,75%"; "nov e dez/2026: mantida". Embaixo, uma faixa com a inflação em 12 meses: "2021: 10,06%".

**NARRAÇÃO:**
Veja o termostato funcionando, com os dados do Banco Central.
Em agosto de 2020, no meio da pandemia, com a economia parada, a Selic chegou a dois por cento ao ano. Dinheiro barato, para estimular.
Aí a inflação acelerou. Em 2021, o IPCA fechou o ano em dez vírgula zero seis por cento, você viu esse número na aula de taxa real. O Copom começou a subir em março de 2021 e não parou: em agosto de 2022, a Selic estava em treze vírgula setenta e cinco. Quase sete vezes maior em dois anos.
Com a inflação mais baixa, os cortes vieram de agosto de 2023 a maio de 2024, até dez e meio por cento. Depois, nova alta, até quinze por cento em junho de 2025, o ponto mais alto desse período.
Em 2026, o Copom cortou cinco vezes, sempre um quarto de ponto, de março a setembro, e chegou a treze vírgula setenta e cinco. Em novembro e em dezembro, manteve.
Repare em duas coisas. A Selic muda muito em poucos anos: o que você ganha na renda fixa hoje não é o que vai ganhar daqui a dois anos. E ela anda atrás da inflação: primeiro a inflação sobe, depois o Copom reage.

### 4. O que você abre mão (≈ 35 s)

**TELA:** uma balança. Num prato, "juros altos: inflação contida, renda fixa rende mais". No outro, "crédito caro, economia desacelera". Uma citação da ata de dezembro de 2026: "a política monetária em patamar restritivo mantém taxas de juros do crédito livre bastante elevadas".

**NARRAÇÃO:**
Juros altos têm preço. Eles seguram a inflação, e quem tem dinheiro aplicado em renda fixa ganha mais. Mas o crédito fica caro para todo mundo, empresas investem menos e a economia desacelera. A própria ata do Copom de dezembro de 2026 diz isso: os juros altos mantêm caro o crédito para pessoas e empresas, e esfriar a demanda é parte do remédio.
Para você, investidor, a troca é outra: a Selic de hoje não é promessa. Ela pode cair. E quem conta com um rendimento alto para sempre, sem olhar o prazo, descobre isso quando reaplica o dinheiro a uma taxa menor.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "no dia da reunião, leia o comunicado; na terça seguinte, a ata; anote a decisão e o sinal; não compre nem venda pela manchete".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: acompanhe o Copom como um hábito de oito vezes por ano. Leia o comunicado no dia, a ata quando sair, e anote a decisão e o sinal. E não compre nem venda nada no calor da manchete: o preço já mudou antes de você ler.

### 6. Aprofundando (≈ 7 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · como o Copom funciona", "A2 · meta, Selic efetiva e Selic real", "A3 · como os juros chegam até você, e quando", "A4 · ler uma ata do Copom", "A5 · onde achar, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: a Selic é a taxa básica, o Copom a define oito vezes por ano, e ela sobe para segurar a inflação e cai para estimular a economia. Agora, vamos aprofundar em cinco partes. Como o Copom funciona por dentro. A diferença entre a meta, a taxa que de fato acontece e a Selic real. Como os juros chegam até você, e com que atraso. Como ler uma ata. E onde achar tudo isso, com as crenças erradas.

#### A1 — Como o Copom funciona

**TELA:** um calendário de 2026 com oito reuniões marcadas, a última em "8 e 9 de dezembro". Uma linha do tempo da 283ª reunião: "8/12: 1ª sessão, apresentações técnicas"; "9/12: 2ª sessão, decisão"; "9/12, 18h30: comunicado, com o voto de cada membro"; "10/12: a nova meta passa a valer"; "15/12: ata (até 4 dias úteis depois)". Rodapé: "Regulamento do Copom, Res. BCB 61/2021".

**NARRAÇÃO:**
O funcionamento do Copom está num regulamento do próprio Banco Central.
Quem vota: o presidente e os diretores do Banco Central. A decisão é por maioria simples, e, se empatar, vale o voto do presidente.
Quando: oito reuniões ordinárias por ano, com o calendário publicado até o fim de junho do ano anterior. Se for preciso, o presidente pode convocar uma reunião extra.
Como: cada reunião tem duas sessões, em dois dias. Na primeira, os departamentos técnicos do Banco Central apresentam a situação da economia, aqui e lá fora. Na segunda, os membros decidem.
O que sai: no fim da segunda sessão, a partir das seis e meia da tarde, o **comunicado**, um texto curto com a decisão, a justificativa resumida e o voto de cada membro. Em até quatro dias úteis, a **ata**, mais longa, com o resumo das discussões. E a nova meta começa a valer no dia útil seguinte ao fim da reunião.
Na reunião de dezembro de 2026, a de número duzentos e oitenta e três, foi assim: sessões nos dias oito e nove, comunicado no dia nove, a meta valendo a partir do dia dez, e a ata publicada no dia quinze.

#### A2 — Meta, Selic efetiva e Selic real

**TELA:** dois números lado a lado em dezembro de 2026: "meta Selic (série 432): 13,75%" e "Selic efetiva, a que de fato acontece (série 1178): 13,65%". Uma nota: "o Banco Central compra e vende títulos públicos todo dia para manter a taxa efetiva colada na meta". Depois, a conta da Selic real com a fórmula da aula 1.4: "1,1375 ÷ 1,0482 − 1 = 8,52%"; e "2021: Selic média baixa, IPCA 10,06% → juro real negativo (aula 1.4)".

**NARRAÇÃO:**
Duas Selics, e uma terceira.
A **meta** é o número que o Copom anuncia: treze vírgula setenta e cinco. A **Selic efetiva**, também chamada de Selic **over**, é a média do que os bancos de fato cobraram uns dos outros, dia a dia. O Banco Central não decreta essa taxa; ele a conduz, comprando e vendendo títulos públicos com os bancos todos os dias, para que ela fique colada na meta. Em dezembro de 2026, a efetiva estava em treze vírgula sessenta e cinco, um décimo abaixo da meta. Essa pequena diferença volta na próxima aula, porque é ela que explica o CDI.
A terceira é a **Selic real**: a Selic descontada da inflação, com a fórmula da aula de taxa real. Com treze vírgula setenta e cinco de Selic e quatro vírgula oitenta e dois de inflação em doze meses, a Selic real é de oito vírgula cinquenta e dois por cento. É um juro real alto. Em 2021, com a Selic ainda baixa e a inflação a dez por cento, o juro real foi negativo, como você viu com o CDI daquele ano.
Por que isso importa? Porque o que esfria a economia, e o que dá ganho de verdade a quem aplica, é o juro real, não o nominal. Uma Selic de treze por cento com inflação de doze é baixa. Com inflação de quatro, é muito alta.

#### A3 — Como os juros chegam até você, e quando

**TELA:** uma pedra caindo num lago, com ondas. No centro, "Selic". Na primeira onda, "juros entre bancos, CDI, Tesouro Selic, CDBs pós-fixados: no dia seguinte". Na segunda, "juros do crédito, preços dos títulos e das cotas (aula 2.4), câmbio: semanas e meses". Na terceira, "consumo, emprego e, por fim, inflação: trimestres". Uma régua de tempo: "a ata de dez/2026 mira o 2º trimestre de 2028, o horizonte relevante". Ao lado, "expectativas: a pesquisa Focus (aula 1.4 A3)".

**NARRAÇÃO:**
A decisão do Copom chega a você em ondas.
A primeira é imediata. Os juros entre bancos mudam no dia seguinte, e com eles o rendimento do que é atrelado à Selic ou ao CDI: o Tesouro Selic e os CDBs pós-fixados.
A segunda leva semanas ou meses. Os bancos ajustam os juros dos empréstimos. Os preços dos títulos e de outros ativos que pagam renda se ajustam, e esse é o assunto da aula quatro. O câmbio também reage.
A terceira demora mais: as pessoas compram menos a prazo, as empresas adiam investimentos, o emprego desacelera, e só então a inflação cede.
Por isso o Copom olha para a frente. Na ata de dezembro de 2026, ele diz que o horizonte relevante é o segundo trimestre de 2028, cerca de um ano e meio depois. A decisão de hoje é para a inflação de lá.
E por isso as **expectativas** contam tanto. Se empresas e pessoas acreditam que a inflação vai ficar alta, reajustam preços e salários antes, e a inflação sobe de fato. O Copom acompanha essas expectativas no relatório Focus, que você conheceu na aula de taxa real.

#### A4 — Ler uma ata do Copom

**TELA:** a ata da 283ª reunião aberta, com as quatro seções destacadas: "A) conjuntura · B) cenários e riscos · C) discussão · D) decisão". Uma ficha de leitura com cinco linhas, preenchida: "1 · decisão: manteve 13,75%"; "2 · inflação projetada no horizonte: 3,6% no 2º tri de 2028, contra a meta de 3%"; "3 · expectativas (Focus): 5,2% para 2026 e 5,3% para 2027, se afastando da meta"; "4 · balanço de riscos: assimetria altista"; "5 · sinal: 'restrição monetária maior e por mais tempo'; 'serenidade e cautela'". Uma etiqueta: "leitura nossa: sem pressa para cortar [análise]".

**NARRAÇÃO:**
A ata parece difícil, mas tem sempre a mesma forma, e você só precisa de cinco linhas.
Uma: a **decisão**. Está na parte D. Em dezembro de 2026: manter treze vírgula setenta e cinco.
Duas: a **inflação projetada** pelo Copom no horizonte relevante, comparada com a meta. Em dezembro: três vírgula seis por cento no segundo trimestre de 2028, acima da meta de três. Se a projeção está acima da meta, o Copom tende a não aliviar.
Três: as **expectativas**. Na ata de dezembro, o mercado esperava cinco vírgula dois por cento de inflação para 2026 e cinco vírgula três para 2027, e o texto diz que a de 2027 se afastou ainda mais da meta.
Quatro: o **balanço de riscos**. Assimetria altista quer dizer que o Copom vê mais chance de a inflação surpreender para cima do que para baixo.
Cinco: o **sinal**, as frases sobre o futuro. Em dezembro, a ata diz que, com expectativas desancoradas, é preciso uma restrição monetária maior e por mais tempo, e pede serenidade e cautela.
Juntando as cinco linhas, a nossa leitura, que é uma análise e não uma promessa do Banco Central: o Copom não mostrou pressa para voltar a cortar. Repare que a ata não diz o que fará na próxima reunião. Ela dá as razões. Quem lê as razões entende a direção, e não precisa de quem "adivinha" o próximo número.

#### A5 — Onde achar, e as crenças erradas

**TELA:** três caminhos. "1 · Página do Banco Central → Política monetária → Copom: comunicados e atas de cada reunião, e o calendário do ano". "2 · SGS: série 432 (meta Selic) e 1178 (Selic efetiva)". "3 · A página inicial do Banco Central mostra a meta Selic do dia (aula 0.1 A2)". Depois, quatro frases que ganham ✗: "o presidente da República decide a Selic", "o meu CDB rende a Selic", "a ata diz o que o Copom vai fazer", "Selic alta é sempre bom para quem investe".

**NARRAÇÃO:**
Onde achar. No site do Banco Central, na área do Copom, estão os comunicados, as atas de cada reunião e o calendário do ano. No sistema de séries, o SGS, a série quatrocentos e trinta e dois traz a meta, e a mil cento e setenta e oito, a Selic efetiva. E a página inicial do Banco Central mostra a meta do dia, como você viu na primeira aula do curso.
As crenças erradas.
"Quem decide a Selic é o presidente da República." Não. É o Copom, com mandatos fixos, que você viu na aula anterior. O governo influencia pelo lado da inflação e das contas públicas, que a ata comenta, mas não vota.
"O meu CDB rende a Selic." Ele rende um percentual do CDI, que anda colado na Selic efetiva, não na meta. É a próxima aula.
"A ata diz o que o Copom vai fazer." Ela diz como o Copom pensa. Decisão futura depende dos dados futuros.
"Selic alta é sempre bom para quem investe." É bom para a renda fixa pós-fixada. Mas, quando os juros sobem, os preços de muitos ativos que pagam renda caem, e isso é o assunto da aula quatro.

### 7. Com a IA (≈ 1 min 40 s)

#### IA1 — o básico com a IA

**TELA:** um cartão "peça à IA": "O que é a Selic, quem decide e por quê? Qual é a meta hoje? Diga a reunião e a data." Um cartão "a IA devolveu" (exemplo): "A Selic é a taxa básica de juros da economia. O Copom a define oito vezes por ano: sobe para segurar a inflação e cai para estimular a economia. A meta atual é de 10,5% ao ano." Um cartão "confira": "o mecanismo ✓"; "'10,5%' sem reunião nem data ✗ (reunião 283, dez/2026: 13,75%)".

**NARRAÇÃO:**
Agora, a aula feita com um assistente de IA. Primeiro, o básico. Peça: "o que é a Selic, quem decide e por quê? Qual é a meta hoje? Diga a reunião e a data".
Uma resposta típica acerta o mecanismo: a taxa básica, definida pelo Copom oito vezes por ano, que sobe para segurar a inflação e cai para estimular a economia. Confira com a seção dois: certo.
Mas a meta vem de memória: dez e meio por cento, sem reunião e sem data. A Selic pode mudar a cada reunião. Em dezembro de 2026, na reunião duzentos e oitenta e três, a meta era de treze vírgula setenta e cinco. Confira o número da reunião e a data na página do Banco Central.

#### IA2 — aprofundando com a IA

**TELA:** um cartão "peça à IA": "Segue o texto da ata da reunião 283 (dez/2026). Resuma as cinco linhas: decisão, inflação projetada × meta, expectativas, balanço de riscos e sinal, citando a frase da ata de cada uma. E calcule a Selic real com o IPCA de 12 meses de 4,82%." Resposta de exemplo: "Decisão: manter 13,75%. Projeção: 3,6% no 2º tri de 2028, acima da meta de 3%. O Copom sinalizou corte de 0,5 ponto na próxima reunião. A Selic efetiva é de 13,75%. Selic real: 13,75 − 4,82 = 8,93%. Fonte: comunicado de 9/12." Marcas: "decisão e projeção ✓"; "promessa que a ata não fez ✗: procure a frase"; "meta ≠ efetiva ✗ (efetiva: 13,65%)"; "comunicado ≠ ata ✗ (ata: 15/12)"; "subtraiu ✗ (1,1375 ÷ 1,0482 − 1 = 8,52%)".

**NARRAÇÃO:**
Agora, aprofundando. Aplique as partes A dois e A quatro: cole na IA o texto da ata de dezembro e peça as cinco linhas, cada uma com a frase da ata que a sustenta, e a Selic real.
A IA resume bem uma ata quando você dá o texto. A decisão e a projeção saem certas: manter treze vírgula setenta e cinco, e inflação projetada de três vírgula seis, acima da meta.
Os erros típicos deste nível. Ela inventa uma promessa que a ata não fez: "o Copom sinalizou corte de meio ponto". Procure a frase no texto; a ata dá as razões, não o próximo número.
Ela confunde a meta com a Selic efetiva, que estava em treze vírgula sessenta e cinco. Ela cita o comunicado como se fosse a ata. E ela subtrai a inflação, quando a Selic real se calcula dividindo: oito vírgula cinquenta e dois por cento.
A leitura da direção é sua, e é análise, não promessa.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a Selic é a taxa básica de juros, e o Copom, do Banco Central, fixa a meta oito vezes por ano para levar a inflação à meta. Juros sobem, o resto dos juros sobe junto, e o efeito na inflação leva mais de um ano. A ata diz as razões, não o futuro.
Na próxima aula, a taxa que de fato aparece no seu extrato: o CDI.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. A inflação em 12 meses está em 6%, acima da meta, e as expectativas estão subindo. O que você espera que o Copom faça com a Selic, e por quê? *(→ §2, A3)*
2. A Selic está em 12% e a inflação em 12 meses, em 5%. Qual a Selic real? Se a inflação fosse 10%, o que mudaria para quem aplica e para quem toma crédito? *(→ A2)*
3. Uma ata diz: "a projeção para o horizonte relevante é de 3,8%, os riscos têm assimetria altista e o Comitê seguirá vigilante". Um site diz: "Copom promete alta de 0,5 ponto". O que a ata sinaliza, e o que está errado na manchete? *(→ A4, A5)*

<details><summary>Respostas</summary>

1. Subir a Selic, ou mantê-la alta: com inflação e expectativas acima da meta, o Copom aperta para esfriar a demanda, sabendo que o efeito leva trimestres. (§2, A3)
2. 1,12 ÷ 1,05 − 1 ≈ **6,67%**. Com inflação de 10%: 1,12 ÷ 1,10 − 1 ≈ 1,82%; o ganho real de quem aplica cai muito, e o juro real do crédito também, o que estimula a economia em vez de esfriar. (A2)
3. A ata sinaliza viés de aperto (projeção acima da meta de 3%, riscos para cima), mas não promete número; a manchete inventou uma promessa. Para saber, só a decisão da próxima reunião. (A4, A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 30 min, fora do vídeo; é o exercício do módulo)

1. No site do Banco Central, na área do Copom (A5), abra a ata mais recente.
2. Preencha a ficha de cinco linhas (A4): decisão; inflação projetada no horizonte relevante e a meta; expectativas do Focus; balanço de riscos; sinal (copie a frase).
3. No SGS, confira a meta (série 432) e a Selic efetiva (série 1178) do dia seguinte à reunião, e calcule a Selic real com o IPCA em 12 meses (série 13522, aula 1.3 A5) (A2).
4. Escreva uma frase: o que a ata sugere para os juros dos próximos meses, e por quê. Marque como sua análise.

## Frase-resumo

> **A Selic é a taxa básica de juros; o Copom, do Banco Central, fixa a meta oito vezes por ano para levar a inflação à meta. Quando ela sobe, os outros juros sobem; o efeito na inflação leva mais de um ano. A ata dá as razões, não promete o futuro.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Selic | taxa média dos empréstimos de um dia entre bancos, garantidos por títulos públicos; a taxa básica do país |
| Meta Selic | o número que o Copom anuncia; vale a partir do dia útil seguinte à reunião |
| Selic efetiva (over) | a taxa que de fato acontece no dia; o BC a conduz para ficar colada na meta |
| Selic real | Selic descontada da inflação, pela fórmula da taxa real |
| Copom | Comitê de Política Monetária: presidente e diretores do BC; 8 reuniões por ano |
| Política monetária | uso dos juros pelo Banco Central para controlar a inflação |
| Comunicado do Copom | texto curto com a decisão e os votos, no dia da reunião, a partir das 18h30 |
| Ata do Copom | resumo das discussões, publicado em até 4 dias úteis |
| Horizonte relevante | o prazo para o qual o Copom mira a inflação (cerca de 1,5 ano à frente) |
| Balanço de riscos | se o Copom vê mais chance de a inflação surpreender para cima ou para baixo |
| Assimetria altista | riscos maiores de a inflação vir acima do projetado |
| Expectativas de inflação | o que o mercado espera para a inflação; o BC as acompanha no Focus |
| Juros contracionistas (restritivos) | juros altos o bastante para esfriar a economia |
