# Aula 6.5 — Contrato típico × atípico

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 6 · FII I: o que é |
| Duração-alvo | ~9,7 min de narração (≈ 1.704 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno explica a diferença entre o contrato de aluguel típico (a regra geral da Lei do Inquilinato: revisão judicial depois de 3 anos, multa proporcional na saída antecipada, renovação garantida ao comércio em certas condições) e o atípico (art. 54-A: imóvel comprado, construído ou reformado para o inquilino; renúncia à revisão; multa que pode chegar aos aluguéis até o fim), calcula a multa de saída nos dois casos e o efeito de uma revisão, acha nos informes da CVM se os contratos de um fundo são típicos ou atípicos e quando vencem, e julga o que cada um protege e o que expõe: o atípico dá previsibilidade, mas não é "sem risco". |
| Pré-requisito | Aula 6.4 (os segmentos; a renda urbana depende do prazo e do tipo dos contratos, → aula 6.4 A1); usa o risco de concentração (→ aula 2.6 A4) e os dados abertos da CVM (→ aula 5.7 A2) |
| Fontes (internas, não narradas) | Caderno `M6-fii-o-que-e.md` §2.2 (GRADE: "§2.2 Típico × atípico → 6.5"): tabela típico × atípico (arts. 4, 19, 54-A §§1º–2º), "sale-leaseback… caso comum de contrato atípico [análise]", "Julgamento: atípico não é 'sem risco'… [análise]"; banco Q9, Q10 · `02-metodo-de-analise-fii.md` §4 ("típico permite revisional; atípico (built-to-suit, sale-leaseback) trava saída/revisão… renda previsível mas risco concentrado"; WALT como convenção) · **Lei 8.245/1991 (Lei do Inquilinato)**, https://www.planalto.gov.br/ccivil_03/leis/l8245.htm (lida 2026-12-15): art. 4º ("o locatário, todavia, poderá devolvê-lo, pagando a multa pactuada, proporcional ao período de cumprimento do contrato", com exceção do § 2º do art. 54-A); art. 18 (as partes podem fixar novo aluguel de comum acordo); art. 19 ("Não havendo acordo, o locador ou locatário, após três anos de vigência do contrato ou do acordo anteriormente realizado, poderão pedir revisão judicial do aluguel, a fim de ajustá-lo ao preço de mercado"); art. 51, I–III (renovação da locação para o comércio: contrato escrito e com prazo determinado; prazo mínimo, ou soma ininterrupta, de cinco anos; mesmo ramo há pelo menos três anos) e § 5º (a ação deve ser proposta entre um ano e seis meses antes do fim do contrato); art. 54-A caput (locação não residencial de imóvel urbano com prévia aquisição, construção ou substancial reforma pelo locador), § 1º (renúncia ao direito de revisão durante a vigência) e § 2º (multa na saída antecipada "que não excederá, porém, a soma dos valores dos aluguéis a receber até o termo final da locação") · **CVM, Dados Abertos, Informe Trimestral FII 2026**, https://dados.cvm.gov.br/dados/FII/DOC/INF_TRIMESTRAL/DADOS/inf_trimestral_fii_2026.zip (arquivo de 12/12/2026, lido 2026-12-15): tabela `imovel_renda_acabado_contrato`, referência 30/09/2026, RB Capital Renda II FII, imóvel "SÃO GONÇALO - ENEL", características contratuais "mar/27 - Atípico" (o mesmo nas referências de março e junho de 2026); tabela `complemento`, referência 30/09/2026, campo `Caracteristicas_Contratuais` de Pátria Log (HGLG11) e Pátria Renda Urbana (HGRU11): "Contratos típicos que seguem a lei do inquilinato, com reajuste anual por índice, aviso prévio e multa por rescisão antecipada bem como contratos atípicos de locação"; receita por prazo de vencimento: HGLG11 23,7% em até 12 meses e 41,1% acima de 36 meses; HGRU11 0,2% em até 12 meses e 72,8% acima de 36 meses · "built to suit" e "sale-leaseback" como nomes de mercado do contrato do art. 54-A: **[análise]** (a lei não usa os termos) · o que acontece depois que o atípico vence (renovar, renegociar ou vagar): **[análise]** |
| Caso real | Um contrato atípico com data marcada: no informe trimestral de setembro de 2026, o RB Capital Renda II FII declara à CVM, para o imóvel de São Gonçalo alugado à Enel, "mar/27 - Atípico" (CVM, dados abertos). A renda é previsível até março de 2027; depois, depende de renovar, renegociar ou de achar outro inquilino. Caso de estudo, não recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Traz do caderno M6 o §2.2 inteiro (tabela, sale-leaseback, julgamento) e as perguntas Q9 e Q10 (P3 e P11 deste banco; a parte de concentração da Q10 aponta para a aula 2.6). Novos: art. 18 e art. 51 da Lei 8.245 (acordo e renovação do comércio), as contas da multa e da revisão, e onde achar o tipo de contrato e os vencimentos no informe trimestral. A concentração (§2.3 do caderno) e o WALT ficam para o módulo 8, como manda a GRADE; aqui, só mencionados. Formato novo do roteiro (dono, 2026-12-15). Decisões aplicadas por recomendação (dono avalia): D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** dois contratos de aluguel lado a lado, com o mesmo valor mensal. Um com a etiqueta "padrão, 5 anos". Outro com a etiqueta "galpão construído para o inquilino, 15 anos". Pergunta: "se o inquilino quiser sair no terceiro ano, o que acontece em cada um?".

**NARRAÇÃO:**
Dois contratos de aluguel com o mesmo valor por mês. Um é o padrão. O outro é de um galpão que o dono construiu sob medida para o inquilino, por quinze anos. Se o inquilino quiser ir embora no terceiro ano, as consequências são muito diferentes. E, para o fundo imobiliário dono desses imóveis, essa diferença é a diferença entre uma renda que pode mudar e uma renda travada.

### 2. O conceito: o contrato padrão e o contrato sob medida (≈ 1 min 55 s)

**TELA:** uma tabela de duas colunas que se monta linha por linha. Cabeçalho: "Típico (a regra geral da Lei 8.245)" × "Atípico (art. 54-A)". "O que é: contrato padrão de aluguel" × "o dono compra, constrói ou reforma o imóvel para aquele inquilino, por prazo combinado". "Revisão do aluguel: depois de 3 anos, sem acordo, qualquer lado pode pedir na Justiça o preço de mercado (art. 19)" × "as partes podem renunciar à revisão (§ 1º)". "Inquilino sai antes: multa proporcional ao tempo que faltava (art. 4º)" × "a multa pode chegar à soma dos aluguéis até o fim (§ 2º)". "Para o fundo: renda pode subir ou cair; inquilino sai com mais facilidade" × "renda mais previsível, presa àquele inquilino e àquele imóvel".

**NARRAÇÃO:**
A lei que rege os aluguéis no Brasil é a Lei do Inquilinato, de 1991. O contrato que segue a regra geral dela o mercado chama de **típico**.
No típico, duas regras pesam para o fundo. Primeira: depois de três anos de contrato, se as partes não chegarem a um acordo, qualquer uma delas pode pedir na Justiça que o aluguel vá ao **preço de mercado**. É a chamada **revisional**. Segunda: o inquilino pode sair antes do fim pagando a multa combinada, **proporcional** ao tempo que ainda faltava.
O **atípico** é o contrato feito sob medida. O dono compra, constrói ou reforma bastante o imóvel **para aquele inquilino**, e aluga por um prazo combinado. A lei permite, nesse caso, duas coisas diferentes. As partes podem **renunciar** à revisão do aluguel enquanto o contrato durar. E a multa de saída antecipada pode ser combinada até a **soma dos aluguéis que faltavam** até o fim.
Para o fundo, a troca é clara. No típico, a renda pode subir ou cair numa revisão, e o inquilino sai com mais facilidade. No atípico, a renda é mais **previsível**, mas fica presa àquele inquilino e àquele imóvel.

### 3. Exemplo real: um atípico com data marcada (≈ 1 min 15 s)

**TELA:** uma linha do informe trimestral de set/2026, dados abertos da CVM: "RB Capital Renda II FII · imóvel: São Gonçalo – Enel · características contratuais: 'mar/27 – Atípico'". Uma linha do tempo: "hoje (dez/2026) → mar/2027: fim do contrato atípico → renovar? renegociar? vagar?". Rodapé: "CVM, informe trimestral FII 2026 · caso de estudo, não recomendação".

**NARRAÇÃO:**
Todo trimestre, o fundo imobiliário conta à CVM como são os contratos dos imóveis. Um exemplo real, do informe de setembro de 2026.
Um fundo chamado RB Capital Renda II declara, para um imóvel em São Gonçalo alugado à Enel, a distribuidora de energia, duas informações: "atípico" e "março de 2027".
Leia como um analista. Até março de 2027, a renda desse imóvel tende a ser previsível, porque é um contrato sob medida. Depois de março de 2027, ninguém sabe: o inquilino pode renovar, pode renegociar um aluguel menor ou pode sair, e o imóvel feito para ele terá de achar outro inquilino. O atípico protege a renda **enquanto dura**. Ele também vence.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado, "atípico": "renda previsível, sem revisão, multa alta". Do outro: "presa a um inquilino", "se ele quebrar, a multa pode não ser paga", "imóvel sob medida demora a realugar". Do lado do típico: "renda flexível, risco espalhado no tempo".

**NARRAÇÃO:**
Com o atípico, o fundo ganha previsibilidade. Em troca, abre mão de flexibilidade: se o mercado subir, o aluguel não sobe por revisão; e toda a renda daquele imóvel fica amarrada à saúde de um inquilino. Com o típico, é o contrário: a renda pode mudar a qualquer revisão ou saída, para cima ou para baixo.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "num contrato atípico, a primeira pergunta não é 'quanto paga?', é 'quem paga, e até quando?'".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: diante de um contrato atípico, a primeira pergunta não é quanto ele paga. É quem paga, se essa empresa vai continuar podendo pagar, e até quando o contrato vai.

### 6. Aprofundando (≈ 5 min 15 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · o típico por dentro", "A2 · o atípico por dentro", "A3 · a revisão, com a conta", "A4 · onde achar o tipo e o prazo", "A5 · o julgamento e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: o típico segue a regra geral, com revisão e multa proporcional; o atípico é sob medida, com renúncia à revisão e multa alta. Agora, cinco partes: cada contrato por dentro, com as contas da multa, a conta da revisão, onde achar o tipo e o prazo dos contratos de um fundo, e o julgamento.

#### A1 — O típico por dentro

**TELA:** quatro regras da Lei 8.245, cada uma com o artigo. "Art. 18: as partes podem combinar um novo aluguel a qualquer momento". "Art. 19: sem acordo, depois de 3 anos, revisão judicial ao preço de mercado". "Art. 4º: saída antecipada com multa proporcional". "Art. 51: no aluguel para o comércio, o inquilino tem direito de renovar se o contrato é escrito, com prazo determinado, de pelo menos 5 anos (somando contratos seguidos), e ele está no mesmo ramo há pelo menos 3 anos; a ação é proposta entre 1 ano e 6 meses antes do fim". Depois, uma conta marcada "[exemplo]": "aluguel R$ 10.000 · multa pactuada: 3 aluguéis = R$ 30.000 · contrato de 60 meses · inquilino sai no mês 24 · faltam 36 de 60 · multa = 30.000 × 36 ÷ 60 = R$ 18.000".

**NARRAÇÃO:**
O típico tem quatro regras que você precisa conhecer.
Primeira: as partes podem, a qualquer momento, combinar um aluguel novo. Muita revisão acontece assim, por acordo.
Segunda: sem acordo, depois de três anos de contrato, ou do último acordo, qualquer lado pode pedir a **revisão judicial**. O juiz leva o aluguel ao preço de mercado. Pode subir, pode descer.
Terceira: o inquilino pode sair antes, pagando a multa **proporcional**. A conta, com números de exemplo: aluguel de dez mil reais, multa combinada de três aluguéis, trinta mil. O contrato é de sessenta meses e o inquilino sai no mês vinte e quatro. Faltavam trinta e seis de sessenta meses. A multa é trinta mil vezes trinta e seis, dividido por sessenta: dezoito mil reais. Para o fundo, é pouco perto da renda que some.
Quarta, só para imóvel de comércio: se o contrato é escrito, com prazo de pelo menos cinco anos, e o inquilino está no mesmo ramo há pelo menos três, ele tem **direito de renovar**, por ação na Justiça proposta entre um ano e seis meses antes do fim. Isso protege o lojista; para o fundo, o inquilino bom tende a ficar, mas o aluguel da renovação também pode ir a preço de mercado.

#### A2 — O atípico por dentro

**TELA:** o art. 54-A em três peças. "Quando vale: aluguel não residencial, de imóvel urbano, em que o dono comprou, construiu ou reformou substancialmente o imóvel para aquele inquilino, por prazo determinado". "§ 1º: pode haver renúncia à revisão durante o contrato". "§ 2º: na saída antecipada, multa combinada, até a soma dos aluguéis a receber até o fim". Dois nomes de mercado, marcados "[análise]": "built to suit = construído sob medida" e "sale-leaseback = a empresa vende o imóvel que usa ao fundo e continua nele, alugando". Uma conta "[exemplo]": "aluguel R$ 400.000/mês · contrato de 180 meses · inquilino sai no mês 60 · faltam 120 · teto da multa = 120 × 400.000 = R$ 48 milhões".

**NARRAÇÃO:**
O atípico está num artigo só da lei, o cinquenta e quatro A. Ele vale para aluguel **não residencial**, de imóvel urbano, quando o dono **comprou, construiu ou reformou substancialmente** o imóvel para aquele inquilino, com prazo determinado. Nesse contrato, prevalece o que as partes combinaram.
O mercado usa dois nomes, que a lei não usa. **Built to suit**, em inglês "construído sob medida": o fundo constrói um galpão do jeito que a empresa pediu. E **sale-leaseback**, "vende e aluga de volta": a empresa vende ao fundo o imóvel que já usa e continua nele como inquilina.
As duas regras especiais. As partes podem renunciar à revisão: o aluguel fica o combinado, reajustado só pelo índice, até o fim. E a multa de saída pode ser combinada até a soma dos aluguéis que faltam.
A conta, com números de exemplo: aluguel de quatrocentos mil por mês, contrato de cento e oitenta meses, quinze anos. O inquilino quer sair no mês sessenta. Faltam cento e vinte meses. O teto da multa é cento e vinte vezes quatrocentos mil: quarenta e oito milhões de reais. Com uma multa dessas no horizonte, sair cedo raramente compensa para o inquilino. É isso que dá previsibilidade à renda do fundo.

#### A3 — A revisão, com a conta

**TELA:** uma laje de escritório "[exemplo]": "10.000 m² · aluguel contratado: R$ 55/m² = R$ 550.000/mês". Dois cenários. "Mercado da região caiu para R$ 44/m² → revisão: 10.000 × 44 = R$ 440.000 (−20%)". "Mercado subiu para R$ 62/m² → revisão: R$ 620.000 (+12,7%)". Uma etiqueta no contrato atípico com renúncia: "nenhum dos dois: fica R$ 550.000 + reajuste do índice".

**NARRAÇÃO:**
A revisão é a regra que mais mexe com a renda de um fundo de típicos. Uma conta, com números de exemplo.
Uma laje de dez mil metros quadrados alugada a cinquenta e cinco reais o metro: quinhentos e cinquenta mil por mês.
Se o mercado da região cai para quarenta e quatro reais o metro, e o contrato já tem mais de três anos, o inquilino pode pedir a revisão. O aluguel pode ir a quatrocentos e quarenta mil. Vinte por cento a menos de renda daquele imóvel.
Se o mercado sobe para sessenta e dois, é o fundo que pede: seiscentos e vinte mil, doze vírgula sete por cento a mais.
Num atípico com renúncia à revisão, nenhum dos dois acontece: o aluguel fica o contratado, mais o reajuste do índice que você viu na aula passada. Previsível nos dois sentidos: protege quando o mercado cai, e não deixa ganhar quando o mercado sobe.

#### A4 — Onde achar o tipo e o prazo

**TELA:** o informe trimestral nos dados abertos da CVM, duas tabelas. "Contratos por imóvel: 'características contratuais' (ex.: 'mar/27 – Atípico')". "Complemento do fundo: 'características contratuais' em texto (ex.: 'contratos típicos… bem como contratos atípicos de locação') e a receita por faixa de vencimento (até 3 meses… acima de 36 meses, indeterminado)". Dois fundos, set/2026: "fundo de galpões (HGLG11): 23,7% da receita vence em até 12 meses · 41,1% acima de 36"; "fundo de renda urbana (HGRU11): 0,2% em até 12 meses · 72,8% acima de 36". Rodapé: "relatório gerencial: em geral traz a divisão típico × atípico e os prazos por inquilino".

**NARRAÇÃO:**
Onde achar o tipo e o prazo dos contratos de um fundo.
No **informe trimestral**, que você baixa nos dados abertos da CVM, há duas fontes. Uma tabela por imóvel, com as características do contrato: foi dali que saiu o "atípico, março de 2027" do exemplo. E uma tabela do fundo, com um texto sobre os contratos e, principalmente, a parte da receita que vence em cada faixa de prazo: até três meses, de três a seis, e assim por diante, até acima de trinta e seis meses.
Veja dois fundos em setembro de 2026. Num fundo de galpões, quase vinte e quatro por cento da receita vencia em até doze meses. Num de renda urbana, quase nada vencia em doze meses, e setenta e três por cento vencia depois de três anos. O primeiro tem muito mais aluguel para renovar ou renegociar no curto prazo; o segundo tem renda travada por mais tempo.
No **relatório gerencial**, a maioria dos fundos de tijolo mostra a divisão entre típicos e atípicos e o prazo por inquilino. O prazo médio dos contratos tem nome e medida próprios, que o módulo oito ensina.

#### A5 — O julgamento e as crenças erradas

**TELA:** três frases que ganham ✗. "Atípico é sem risco." "Atípico é contrato irregular." "Contrato longo é sempre melhor." Ao lado, um cartão "[análise]": "a multa só vale se o inquilino tiver dinheiro · o imóvel sob medida demora a realugar · o atípico vence".

**NARRAÇÃO:**
Agora, o julgamento. Raciocínio nosso, a partir da lei.
"Atípico é sem risco." Não é. Se o inquilino quebrar, a multa de quarenta e oito milhões só existe no papel: ninguém recebe multa de quem não tem dinheiro. E o imóvel feito sob medida, um galpão com a planta de uma empresa, pode demorar a achar outro inquilino. Um fundo com um imóvel e um inquilino atípico concentra todo o risco nessa empresa, o risco de concentração do módulo dois.
"Atípico é contrato irregular." É o contrário: está previsto na lei, no artigo cinquenta e quatro A. Só é feito sob medida.
"Contrato longo é sempre melhor." Ele protege a renda enquanto dura e quando o mercado cai; mas não deixa a renda subir quando o mercado sobe, e um dia vence, como no exemplo da Enel. Entre o típico espalhado e o atípico concentrado, não há resposta única: é uma troca entre previsibilidade e concentração.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, o básico: a diferença entre os dois contratos, com a lei. Depois, o aprofundamento: as contas e a leitura dos informes.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Explique a diferença entre contrato de aluguel típico e atípico num fundo imobiliário, citando os artigos da Lei 8.245/1991. Não invente artigos." A resposta aparece. Marcas: "revisão após 3 anos, art. 19 ✓"; "art. 54-A, renúncia à revisão e multa até os aluguéis restantes ✓"; "'atípico garante a renda' ✗"; "citou artigo que não existe ou trocou o número ✗". Lista "confira": "1 · os artigos (abra a lei no Planalto)"; "2 · a troca previsibilidade × concentração"; "3 · nada de 'garantido'".

**NARRAÇÃO:**
Peça à IA a diferença entre os dois contratos, com os artigos da lei.
Confira três pontos. Os artigos têm de bater com a lei; abra o texto no site do Planalto e confira o dezenove e o cinquenta e quatro A, porque a IA às vezes troca números. A troca entre previsibilidade e concentração tem de aparecer. E desconfie de qualquer "garantido": o atípico não garante renda se o inquilino quebrar.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Contrato atípico: aluguel de R$ 250.000/mês, 144 meses; o inquilino sai no mês 36. Qual o teto da multa pela lei? E num típico de 60 meses, aluguel de R$ 8.000, multa de 3 aluguéis, saída no mês 40?" Confira: "teto = 108 × 250.000 = R$ 27 milhões ✓; típico: 24.000 × 20 ÷ 60 = R$ 8.000 ✓; usou o tempo cumprido em vez do que faltava ✗". "2 · Este é o trecho do informe trimestral [cole a faixa de vencimentos]. Quanto da receita vence em até 12 meses?" Confira: "somou as quatro primeiras faixas ✓; somou o 'valor total' em vez da 'receita' ✗".

**NARRAÇÃO:**
Dois pedidos do aprofundamento.
Primeiro, as contas da multa nos dois contratos. Refaça você mesmo. O erro típico da IA é usar o tempo cumprido em vez do tempo que faltava, ou esquecer que, no atípico, a soma dos aluguéis restantes é um teto, não o valor automático.
Segundo, cole a tabela de vencimentos do informe trimestral e peça quanto da receita vence em até doze meses. São quatro faixas: até três meses, de três a seis, de seis a nove e de nove a doze. Confira se a IA somou as quatro, e se usou a coluna da receita, não a de outro campo.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "6.6 · como o dinheiro chega até você".

**NARRAÇÃO:**
Resumindo: o contrato típico segue a regra geral da lei, com revisão ao preço de mercado e multa proporcional; o atípico é sob medida, sem revisão e com multa alta, e por isso dá previsibilidade; mas ele prende a renda a um inquilino e também vence.
Você já sabe de onde vem a renda do fundo. Na próxima aula, como ela chega até você.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Você compara dois fundos de lajes com o mesmo provento. X: um prédio, um inquilino, contrato atípico de 12 anos. Y: 14 prédios, 70 inquilinos, contratos típicos. Que risco cada um tem, e o que você precisaria verificar antes de escolher? *(→ §2, A5; aula 2.6 A4)*
2. Um contrato típico de escritório tem 4 anos. O aluguel por m² da região caiu 15% desde a assinatura e o inquilino pede desconto. O fundo recusa. O que pode acontecer? *(→ A1, A3)*
3. No informe trimestral, 30% da receita de um fundo vence em até 12 meses. Que pergunta isso levanta? *(→ A4)*

<details><summary>Respostas</summary>

1. X: renda previsível e protegida contra revisão, mas concentrada; se o inquilino quebrar, a multa pode não ser paga e o prédio demora a realugar → verificar a saúde financeira do inquilino. Y: renda espalhada, mas pode cair em revisões e saídas → verificar vacância e prazo dos contratos. Não há resposta única: é troca entre previsibilidade e concentração. (§2, A5; aula 2.6 A4)
2. Com mais de 3 anos e sem acordo, o inquilino pode pedir a revisão judicial, e o aluguel pode ir ao preço de mercado, cerca de 15% abaixo; ou ele pode sair pagando a multa proporcional. (A1, A3)
3. Quanto dessa receita vai ser renovada, renegociada (talvez para baixo) ou vagar no próximo ano: quase um terço da renda está em jogo no curto prazo. (A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Escolha um fundo de tijolo (caso de estudo, não recomendação). Nos dados abertos da CVM (aula 5.7 A2), abra o informe trimestral mais recente (A4).
2. Leia o texto das características contratuais do fundo: ele tem típicos, atípicos ou os dois?
3. Some a receita que vence em até 12 meses e anote a que vence acima de 36 meses (A4).
4. Se houver algum imóvel atípico, anote o inquilino (se aparecer) e quando o contrato vence, e escreva uma frase: "a renda deste imóvel está protegida até…, e depois depende de…" (§3, A5).

## Frase-resumo

> **O contrato típico segue a regra geral da lei, com revisão ao preço de mercado e multa proporcional; o atípico é sob medida, sem revisão e com multa alta, e por isso dá previsibilidade; mas ele prende a renda a um inquilino e também vence.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Lei do Inquilinato | a Lei 8.245/1991, que rege os aluguéis de imóveis urbanos |
| Contrato típico | contrato de aluguel que segue a regra geral da lei |
| Contrato atípico | aluguel não residencial com imóvel comprado, construído ou reformado para o inquilino (art. 54-A) |
| Revisional | pedido à Justiça, depois de 3 anos sem acordo, para levar o aluguel ao preço de mercado (art. 19) |
| Multa proporcional | multa de saída reduzida na proporção do tempo já cumprido (art. 4º) |
| Renovação (renovatória) | direito do inquilino de comércio de renovar o contrato, nas condições do art. 51 |
| Built to suit | nome de mercado do imóvel construído sob medida para o inquilino |
| Sale-leaseback | nome de mercado da venda do imóvel ao fundo com aluguel de volta ao vendedor |
| Vencimento dos contratos | quando cada aluguel acaba; no informe trimestral, a receita por faixa de prazo |
