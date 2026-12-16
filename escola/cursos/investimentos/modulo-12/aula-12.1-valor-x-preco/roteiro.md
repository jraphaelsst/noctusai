# Aula 12.1 — Valor × preço

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 12 · Valuation básico |
| Duração-alvo | ~10,9 min de narração (≈ 1.909 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno diferencia **preço** (o que o mercado cobra hoje) de **valor intrínseco** (o valor presente do que o ativo vai pagar, descontado pelo custo de oportunidade); calcula o valor de um fluxo perpétuo (VP = C ÷ r); descreve as três abordagens de avaliação (absoluta, relativa e patrimonial), o que cada uma pergunta, onde é boa e onde falha; explica por que o patrimônio líquido da WEG é uma fração pequena do preço e o do FII de papel não; calcula quanto do preço de uma empresa depende de crescimento (o que o preço já embute); e refuta "caiu, então está barato", "valor é um número exato" e "empresa boa é investimento bom a qualquer preço". |
| Pré-requisito | Aula 1.5 (valor presente e custo de oportunidade, → aula 1.5 A1, A2, A3); aula 11.1 (valor de mercado = preço × número de ações, → aula 11.1 A3); aula 10.7 (ROE e ROIC, → aula 10.7 A3); aula 7.6 (P/VP de FII, → aula 7.6 A2); aula 9.2 (o que o preço embute, → aula 9.2 A2); aula 10.6 (DFP, ITR, 12 meses, → aula 10.6 A3, A5) |
| Fontes (internas, não narradas) | GRADE: `05` §1, §5 (valor intrínseco × preço; VP e perpetuidade; margem de segurança; abordagens) · CFA Institute, *Discounted Dividend Valuation* (2026), objetivos ("judge whether a stock is overvalued, fairly valued or undervalued"), https://cfainstitute.org/insights/professional-learning/refresher-readings/2026/discounted-dividend-valuation (via `05` §1, lido 2026-12-15) · CVM/APIMEC, Livro TOP *Análise de Investimentos*, 2ª ed. (2025), cap. 4 (valor intrínseco × valor de mercado), https://www.gov.br/investidor/pt-br/educacional/publicacoes-educacionais/livros-cvm/top-analise-de-investimentos/@@display-file/file (via `09` F1, lido 2026-12-15) · **Buffett, carta aos acionistas da Berkshire Hathaway de 2008**, "Price is what you pay; value is what you get", https://www.berkshirehathaway.com/letters/2008ltr.pdf (frase conferida no PDF, lido 2026-12-15) · **CVM Dados Abertos, DFP 2025 da WEG** (CD_CVM 005410), https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/dfp_cia_aberta_2025.zip (lido 2026-12-15): lucro dos controladores R$ 6.376.219 mil (DRE, conta 3.11.01); PL consolidado R$ 18.553 mi, dos quais R$ 1.136 mi de não controladores (BPP, 2.03 e 2.03.09) → PL dos controladores R$ 17,42 bi · **CVM Dados Abertos, ITR 2026 da WEG**, https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/ITR/DADOS/itr_cia_aberta_2026.zip (lido 2026-12-15): lucro dos controladores de 9M26 R$ 4,68 bi × 9M25 R$ 4,79 bi → 12 meses até set/2026 R$ 6,27 bi · **B3, COTAHIST** 2025 e 2026, https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2026.ZIP (lido 2026-12-15): WEGE3 R$ 47,40 em 14/12/2026, R$ 52,72 em 02/01/2025; número de ações 4.197.317.998 (B3, aula 11.1) · MXRF11, P/VP ≈ 0,93 em 15/12/2026: aula 7.6 · taxa de 15% como caso base: aula 12.6 a calcula; aqui é usada como referência, [análise] · valor de mercado ≈ R$ 199 bi, VPA R$ 4,15, perpetuidade sem crescimento R$ 42,5 bi, parcela "de crescimento" ≈ 79%: **[análise]**, contas nossas · exemplos (a máquina de R$ 10, a loja): **[exemplo]** |
| Caso real | A WEG em 14/12/2026: a bolsa cobra cerca de R$ 199 bilhões pela empresa (R$ 47,40 por ação). O balanço registra R$ 17,4 bilhões de patrimônio dos acionistas (R$ 4,15 por ação). Se o lucro de 2025, R$ 6,38 bilhões, se repetisse para sempre, sem crescer, e você exigisse 15% ao ano, a empresa valeria uns R$ 42,5 bilhões (R$ 10 por ação). Os outros ~79% do preço são a aposta do mercado em crescimento. Caso de estudo, nunca recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita a partir de `05` §1 e §5 (GRADE). Não há seção do caderno destinada a esta aula. Múltiplos ficam para a 12.4, Gordon para a 12.5, taxa de desconto para a 12.6, fluxo de caixa descontado para a 12.7, cenários e margem de segurança para a 12.8; aqui só aparecem como mapa. Estratégias de investimento "em valor" são só mencionadas (módulo 17). Decisões aplicadas por recomendação (dono avalia): D2, D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 15 s)

**TELA:** a cotação "WEGE3 · R$ 47,40". Embaixo, duas perguntas em balões separados: "quanto custa?" (com um ✓, a resposta está na tela) e "quanto vale?" (com um ponto de interrogação piscando).

**NARRAÇÃO:**
A tela do home broker responde uma pergunta: quanto custa a ação. Quarenta e sete reais e quarenta. Ela não responde a outra, a que interessa: quanto ela vale. Este módulo inteiro existe para você conseguir responder a segunda, com método, e saber o tamanho do seu erro.

### 2. O conceito: preço é o que você paga, valor é o que você leva (≈ 1 min 10 s)

**TELA:** dois cartões lado a lado. "PREÇO: o que o mercado cobra hoje · muda a cada negócio · está na tela". "VALOR INTRÍNSECO: o valor presente de tudo o que o ativo vai pagar · depende de premissas · você calcula". Uma faixa entre os dois: "Price is what you pay; value is what you get. (Buffett, carta de 2008)". Embaixo, três caixas: "ABSOLUTA: desconta os fluxos (12.5, 12.7)" · "RELATIVA: compara com parecidos, por múltiplos (12.4)" · "PATRIMONIAL: olha o que a empresa tem (A3)".

**NARRAÇÃO:**
O **preço** é o que o mercado cobra hoje. Ele aparece na tela, muda a cada negócio e não depende da sua opinião.
O **valor intrínseco** é outra coisa: é quanto vale hoje tudo o que o ativo vai pagar ao longo da vida dele, trazido a valor presente pela taxa do seu custo de oportunidade. É a conta da aula um ponto cinco, aplicada a uma empresa. Ninguém mostra esse número na tela: você calcula, e ele depende das premissas que você escolheu.
Warren Buffett resumiu numa carta aos acionistas de dois mil e oito: preço é o que você paga; valor é o que você leva.
Quando o preço fica abaixo do valor que você estimou, o ativo parece barato; acima, parece caro. Mas lembre: o valor é uma estimativa, com erro. O preço é um fato.
Há três jeitos de estimar o valor, e o módulo passa por todos.
A abordagem **absoluta** projeta o dinheiro que a empresa vai gerar e desconta. É o fluxo de caixa descontado e o modelo de dividendos.
A **relativa** compara com empresas parecidas, por múltiplos, como o preço dividido pelo lucro.
E a **patrimonial** olha o que a empresa tem: o patrimônio líquido do balanço, ou quanto sobraria se tudo fosse vendido.

### 3. Exemplo real: a WEG por três ângulos (≈ 1 min 10 s)

**TELA:** uma ficha "caso de estudo · WEG · 14/12/2026". Três barras horizontais na mesma escala. "Preço de mercado: 47,40 × 4,197 bi ≈ R$ 199 bi". "Patrimônio dos acionistas (DFP 2025): R$ 17,4 bi → R$ 4,15 por ação". "Lucro de 2025 para sempre, sem crescer, a 15% ao ano: 6,38 ÷ 0,15 ≈ R$ 42,5 bi → R$ 10,13 por ação". Uma chave sobre a diferença entre a terceira barra e a primeira: "≈ R$ 156 bi (≈ 79%): a aposta em crescimento". Rodapé: "CVM, DFP 2025; B3, COTAHIST. Contas nossas. 15% = caso base do módulo, calculado na aula 12.6".

**NARRAÇÃO:**
A WEG, a empresa que atravessa os módulos dez e onze. No dia catorze de dezembro de dois mil e vinte e seis, a ação fechou a quarenta e sete reais e quarenta. Vezes quatro bilhões e cento e noventa e sete milhões de ações: a bolsa cobra uns cento e noventa e nove bilhões de reais pela empresa inteira.
Agora, o balanço. O patrimônio que pertence aos acionistas da WEG é de dezessete vírgula quatro bilhões. Quatro reais e quinze por ação. O mercado paga mais de onze vezes isso.
Terceiro ângulo. Em dois mil e vinte e cinco, a WEG lucrou seis vírgula três oito bilhões para os acionistas dela. Suponha que esse lucro se repita para sempre, sem crescer nem um real, e que você exija quinze por cento ao ano. A empresa valeria uns quarenta e dois bilhões e meio. Dez reais por ação.
Três números para a mesma empresa: quatro, dez e quarenta e sete. Nenhum está errado. Cada um responde uma pergunta diferente. A diferença entre o terceiro e o preço, uns cento e cinquenta e seis bilhões, é o quanto o mercado está pagando hoje por crescimento futuro. Se esse crescimento vem ou não, é o que as próximas aulas ensinam a julgar.

### 4. O que você abre mão (≈ 15 s)

**TELA:** uma balança. De um lado: "um número seu, com premissas escritas". Do outro, três pesos: "tempo de estudo", "premissas que podem estar erradas", "uma faixa, não um número exato". Uma régua com uma faixa sombreada em vez de um ponto.

**NARRAÇÃO:**
Estimar valor custa trabalho e não dá certeza. Cada premissa, crescimento, margem, taxa, pode estar errada, e um erro pequeno numa delas muda muito o resultado. Por isso o resultado honesto de uma avaliação é uma faixa, com as premissas escritas ao lado, e não um número com centavos.

### 5. Da prática (≈ 10 s)

**TELA:** um cartão "[análise]": "escreva a faixa de valor e as premissas ANTES de olhar o preço".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: faça a sua conta antes de olhar o preço do dia, ou antes de ler o preço-alvo de alguém. Quem olha o preço primeiro tende a achar um valor perto dele.

### 6. Aprofundando (≈ 6 min 10 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · valor intrínseco: o valor presente do que o ativo vai pagar", "A2 · as três abordagens lado a lado", "A3 · a abordagem patrimonial", "A4 · o que o preço já embute", "A5 · onde achar os dados, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: preço é o que se paga, valor é uma estimativa do que se leva, e há três jeitos de estimá-lo. Agora, cinco partes: a conta do valor intrínseco, as três abordagens lado a lado, a abordagem patrimonial em detalhe, a conta do que o preço já embute, e onde achar os dados, com as crenças erradas.

#### A1 — Valor intrínseco: o valor presente do que o ativo vai pagar

**TELA:** uma linha do tempo com pagamentos de R$ 10 por ano, sem fim, marcada "[exemplo]: uma máquina que rende R$ 10 por ano, para sempre". As setas voltam para o "hoje", cada vez menores: "10 ÷ 1,125 = 8,89 · 10 ÷ 1,125² = 7,90 · 10 ÷ 1,125³ = 7,02 …". A soma converge: "VP = C ÷ r = 10 ÷ 0,125 = R$ 80". Ao lado: "taxa = custo de oportunidade (aula 1.5 A2)" e "real com real, nominal com nominal (aula 1.5 A3)". Embaixo, a mesma máquina a 10%: "R$ 100"; a 15%: "R$ 66,67".

**NARRAÇÃO:**
Na aula um ponto cinco, você trouxe um valor futuro a valor presente: divide pelo um mais a taxa, elevado ao número de anos. O valor intrínseco é essa conta feita para todos os pagamentos de um ativo, somados.
Imagine uma máquina que rende dez reais por ano, para sempre. O primeiro pagamento vale hoje oito e oitenta e nove, se você exige doze e meio por cento. O segundo, sete e noventa. O terceiro, sete e dois. Cada um vale menos que o anterior, e a soma de todos, infinitos, chega num número finito: oitenta reais.
Existe um atalho para esse caso, a **perpetuidade**: o valor presente é o pagamento dividido pela taxa. Dez dividido por zero vírgula um dois cinco, oitenta.
Repare no peso da taxa. A dez por cento, a mesma máquina vale cem. A quinze, sessenta e seis e sessenta e sete. Por isso a escolha da taxa tem uma aula inteira, a doze ponto seis.
E duas regras que você já conhece valem aqui: a taxa é o seu custo de oportunidade, o que você ganharia na melhor alternativa de risco parecido; e fluxo em reais de hoje se desconta com taxa real, fluxo em reais correntes com taxa nominal.

#### A2 — As três abordagens lado a lado

**TELA:** uma tabela com três linhas. "Absoluta · pergunta: quanto dinheiro a empresa vai gerar, trazido a hoje? · dado: projeções e uma taxa · boa para: empresas com fluxo previsível · falha: premissas longas, valor terminal (12.7)". "Relativa · pergunta: quanto o mercado paga por empresas parecidas? · dado: múltiplos de pares · boa para: checar e conversar com o mercado · falha: se o setor inteiro está caro, 'barato contra o setor' ainda é caro (12.4)". "Patrimonial · pergunta: quanto vale o que a empresa tem? · dado: balanço, laudos · boa para: bancos, FII de papel, holdings · falha: não vê marca, equipe, poder de lucro (A3)". Uma faixa no pé: "use pelo menos duas e explique a diferença (aula 9.2 A3)".

**NARRAÇÃO:**
As três abordagens respondem perguntas diferentes, e cada uma tem um ponto cego.
A **absoluta** pergunta quanto dinheiro a empresa vai gerar, trazido a hoje. É a mais completa, porque obriga você a escrever cada premissa. O ponto cego: depende de projeções longas, e boa parte do valor costuma estar num número lá no fim da conta, o valor terminal da aula doze ponto sete.
A **relativa** pergunta quanto o mercado paga por empresas parecidas. É rápida e mostra o que o mercado está pensando. O ponto cego: se o setor inteiro está caro, ser mais barato que o setor ainda pode ser caro.
A **patrimonial** pergunta quanto vale o que a empresa tem. É a âncora certa para alguns negócios, como você vai ver em seguida. O ponto cego: o balanço não registra marca, equipe, clientes fiéis, o poder de gerar lucro.
Na aula nove ponto dois, você aprendeu a avaliar por mais de um método e explicar a diferença. Vale aqui também. Quando dois métodos discordam muito, a discordância é informação: uma premissa está escondida em algum lugar.

#### A3 — A abordagem patrimonial: PL, liquidação e soma das partes

**TELA:** três medidas, de cima para baixo. "Patrimônio líquido contábil: ativo − passivo, pelo balanço (aula 10.2); custo histórico". "Valor de liquidação: quanto sobraria vendendo tudo às pressas e pagando as dívidas; em geral, abaixo do PL". "Soma das partes: cada negócio avaliado pelo seu método, somados, menos a dívida". Depois, dois casos lado a lado: "FII de papel (MXRF11): o patrimônio é a carteira de CRI marcada a mercado → P/VP ≈ 0,93 (aula 7.6 A2) → o PL é a âncora". "WEG: PL R$ 4,15 por ação × preço R$ 47,40 → P/VP ≈ 11,4 → ROIC de ~38% (aula 10.7 A3): o balanço não mostra o poder de lucro".

**NARRAÇÃO:**
A abordagem patrimonial tem três medidas.
A primeira é o **patrimônio líquido** do balanço: ativo menos passivo, como na aula dez ponto dois. A maior parte dos ativos está pelo custo histórico, o que se pagou, menos a depreciação.
A segunda é o **valor de liquidação**: quanto sobraria se a empresa vendesse tudo e pagasse as dívidas. Vendendo às pressas, em geral sobra menos que o patrimônio líquido. É o piso de uma empresa em apuros.
A terceira é a **soma das partes**: quando a empresa tem negócios muito diferentes, cada um é avaliado pelo seu método e o resultado é somado.
Quando o patrimônio é a âncora certa? Quando ele já está a preço de mercado, ou perto disso. No fundo imobiliário de papel, o patrimônio é a carteira de títulos marcada a mercado, por isso o preço gira em torno dele, como na aula sete ponto seis. Nos bancos, o patrimônio também pesa muito, e a aula doze ponto quatro mostra como usar.
Na WEG, não. O preço é mais de onze vezes o patrimônio por ação. O balanço registra fábricas e estoques pelo custo, mas não registra o que a WEG faz com eles: um retorno de uns trinta e oito por cento sobre o capital investido, que você calculou na aula dez ponto sete. Para empresas assim, o patrimônio é o ângulo menos útil.

#### A4 — O que o preço já embute

**TELA:** a conta de trás para a frente, em três linhas. "1 · valor sem crescimento = lucro ÷ taxa = 6,38 ÷ 0,15 ≈ R$ 42,5 bi". "2 · preço de mercado ≈ R$ 199 bi". "3 · parcela que depende de crescimento = (199 − 42,5) ÷ 199 ≈ 79%". Ao lado, a mesma conta com 12% e 18%: "a 12%: 53,2 bi → 73% · a 18%: 35,4 bi → 82%". Um cartão: "não diz 'caro' nem 'barato'; diz o que precisa acontecer". Ponte: "a mesma ideia do prêmio embutido no FII (aula 9.2 A2); a versão completa é o DCF reverso (12.7)".

**NARRAÇÃO:**
Antes de projetar qualquer coisa, dá para fazer a conta ao contrário: partir do preço e perguntar o que ele exige.
Comece pelo valor sem crescimento, a perpetuidade da parte A1: o lucro de seis vírgula três oito bilhões dividido por quinze por cento, uns quarenta e dois bilhões e meio. O preço é cento e noventa e nove. Então uns setenta e nove por cento do preço da WEG dependem de a empresa crescer, e crescer ganhando bem sobre o capital.
Mude a taxa e a parcela muda pouco: a doze por cento, setenta e três por cento; a dezoito, oitenta e dois. Em qualquer taxa razoável, a maior parte do preço é expectativa.
Essa conta não diz que a WEG está cara. Ela diz o tamanho da aposta embutida no preço, e transforma a pergunta "a WEG é boa?" numa pergunta que se pode estudar: ela vai crescer o suficiente, por tempo suficiente? É a mesma ideia do prêmio embutido no preço do fundo imobiliário, da aula nove ponto dois. A versão completa, com crescimento ano a ano, é o fluxo de caixa descontado ao contrário, na aula doze ponto sete.

#### A5 — Onde achar os dados do módulo, e as crenças erradas

**TELA:** um quadro "onde achar". "Preço de fechamento: home broker ou série histórica da B3 (COTAHIST)". "Número de ações: dados da companhia na B3 (aula 11.1 A4) ou o balanço da DFP". "Lucro, PL, caixa e dívida: DFP e ITR na CVM, dados abertos (aula 10.6 A3)". "Lucro dos últimos 12 meses: DFP + ITR (aula 10.6 A5)". Embaixo, três frases que ganham ✗. "Caiu, então está barato" → "WEGE3: R$ 52,72 (02/01/2025) → R$ 47,40; o lucro de 12 meses foi de 6,38 para 6,27 bi: preço e valor andam separados". "Valor é um número exato" → "é uma faixa com premissas (§4)". "Empresa boa é investimento bom a qualquer preço" → "o preço define o retorno (A4)".

**NARRAÇÃO:**
Os dados do módulo vêm de quatro lugares que você já conhece. O preço de fechamento, do home broker ou da série histórica da B3. O número de ações, da página da empresa na B3 ou do balanço. Lucro, patrimônio, caixa e dívida, dos arquivos da CVM, pelos dados abertos da aula dez ponto seis. E, para não misturar datas, o lucro dos últimos doze meses, montado com a DFP e o ITR.
Agora, três crenças erradas.
"Caiu, então está barato." A ação da WEG começou dois mil e vinte e cinco a cinquenta e dois e setenta e dois e estava a quarenta e sete e quarenta no fim de dois mil e vinte e seis. Ficou mais barata do que era. Mas o lucro dos últimos doze meses, até setembro, também parou de crescer. Preço que cai não diz nada sozinho: é preciso refazer o valor.
"Valor é um número exato." É uma faixa, e quem mostra um preço justo com centavos esconde as premissas.
"Empresa boa é investimento bom a qualquer preço." Uma empresa ótima comprada por um preço que já embute mais crescimento do que ela vai entregar dá retorno ruim. A qualidade da empresa e o preço pago são duas perguntas diferentes, e o módulo responde as duas.

### 7. Com a IA (≈ 1 min 15 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, o básico: preço, valor e as três abordagens. Depois, o aprofundamento: as contas de perpetuidade e do que o preço embute.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Explique a diferença entre preço e valor intrínseco de uma ação, e as três abordagens de avaliação, para quem está começando. Diga o ponto fraco de cada uma." Marcas na resposta: "preço = o que se paga; valor = VP dos fluxos ✓" · "absoluta, relativa, patrimonial ✓" · "'o valor intrínseco é o preço justo exato da ação' ✗ (é uma estimativa com premissas)". Lista "confira": "1 · fala em taxa de desconto / custo de oportunidade?" · "2 · dá um ponto fraco para cada abordagem?" · "3 · recomenda comprar alguma ação? ✗".

**NARRAÇÃO:**
Peça a diferença entre preço e valor, e as três abordagens com o ponto fraco de cada uma.
Confira três coisas. A resposta diz que o valor depende de uma taxa, o custo de oportunidade? Dá um ponto fraco para cada abordagem? E não escorrega para uma recomendação, do tipo "por isso, tal ação está barata". Se a IA chamar o valor intrínseco de "o preço justo exato", corrija: é uma estimativa, com premissas.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos, cada um com "confira". "1 · Uma empresa lucra R$ 3 bi por ano e o lucro não cresce. Exijo 12% ao ano. Quanto vale? E se a bolsa cobra R$ 60 bi, quanto do preço depende de crescimento?" Confira: "3 ÷ 0,12 = R$ 25 bi ✓; (60 − 25) ÷ 60 ≈ 58% ✓; usou 3 × 12 ✗; disse 'está cara, venda' ✗". "2 · Calcule o P/VP de uma empresa com PL consolidado de R$ 18,6 bi, sendo R$ 1,1 bi de não controladores, 4,2 bi de ações a R$ 47,40." Confira: "PL dos controladores 17,5 bi ✓ → VPA ≈ R$ 4,17 → P/VP ≈ 11,4 ✓; usou os 18,6 bi inteiros ✗".

**NARRAÇÃO:**
Dois pedidos.
O primeiro é a conta das partes A1 e A4. Valor sem crescimento: três bilhões divididos por doze por cento, vinte e cinco bilhões. Se o preço é sessenta, uns cinquenta e oito por cento dependem de crescimento. Erros típicos da IA: multiplicar pela taxa em vez de dividir, ou transformar a conta num conselho de venda. A conta mostra o tamanho da aposta; a decisão é sua.
O segundo é o patrimônio por ação da parte A3. O erro típico é usar o patrimônio consolidado inteiro, com a parte dos sócios minoritários das controladas, que não pertence ao acionista da empresa. Peça a conta com o patrimônio dos controladores e confira o número de ações.

### 8. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o preço é o que o mercado cobra; o valor é o valor presente do que o ativo vai pagar, estimado por você, com premissas. Há três jeitos de estimá-lo, e a conta ao contrário mostra quanto do preço é aposta.
Na próxima aula, de onde vêm essas premissas: a economia e o setor da empresa.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Um imóvel rende R$ 24 mil de aluguel líquido por ano, sem reajuste real, para sempre. Você exige 8% ao ano real. Quanto ele vale para você? E se exigir 6%? *(→ A1)*
2. Uma empresa tem lucro de R$ 800 milhões que não cresce; você exige 16%. A bolsa cobra R$ 12 bilhões por ela. Quanto do preço depende de crescimento? A conta diz que a ação está cara? *(→ A4)*
3. Um amigo diz: "o P/VP dessa indústria é 9, então ela está muito cara; aquele FII de papel com P/VP 0,95 é que é barato". O que está errado no raciocínio? *(→ A2, A3)*

<details><summary>Respostas</summary>

1. 24.000 ÷ 0,08 = **R$ 300 mil**; a 6%, 24.000 ÷ 0,06 = **R$ 400 mil**. Taxa real com fluxo real (sem reajuste real). (A1)
2. Sem crescimento: 0,8 ÷ 0,16 = **R$ 5 bi**; (12 − 5) ÷ 12 ≈ **58%** depende de crescimento. Não diz que está cara: diz o tamanho da aposta; é preciso estudar se o crescimento virá. (A4)
3. O patrimônio é a âncora no FII de papel (carteira marcada a mercado), mas não numa indústria que ganha muito sobre o capital: o balanço não registra o poder de lucro. Comparar P/VP de negócios diferentes não diz qual é barato. (A2, A3)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 15 min, fora do vídeo)

1. Escolha uma companhia aberta (como caso de estudo). Calcule o valor de mercado com o preço de fechamento de um dia e o número de ações (A5; → aula 11.1 A3).
2. Na DFP mais recente (→ aula 10.6 A3), ache o patrimônio dos acionistas controladores e calcule o patrimônio por ação e o P/VP (A3).
3. Com o lucro dos controladores dos últimos 12 meses (→ aula 10.6 A5) e uma taxa de 15% (referência do módulo), calcule o valor sem crescimento e quanto do preço depende de crescimento (A4). Escreva, em uma frase, o que precisaria acontecer para o preço fazer sentido.

## Frase-resumo

> **Preço é o que você paga; valor é o valor presente do que o ativo vai pagar, estimado com premissas. Antes de dizer "barato" ou "caro", faça a conta ao contrário: quanto do preço é aposta em crescimento?**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Preço | o que o mercado cobra hoje por um ativo; um fato |
| Valor intrínseco | o valor presente de tudo o que o ativo vai pagar, descontado pelo custo de oportunidade; uma estimativa |
| Valuation | o processo de estimar o valor de um ativo |
| Perpetuidade | um pagamento que se repete para sempre; vale hoje pagamento ÷ taxa |
| Abordagem absoluta | estima o valor descontando os fluxos que o ativo vai gerar (DCF, dividendos) |
| Abordagem relativa | estima o valor comparando com ativos parecidos, por múltiplos |
| Abordagem patrimonial | estima o valor pelo que a empresa tem (PL, liquidação, soma das partes) |
| Valor de liquidação | o que sobraria vendendo tudo e pagando as dívidas |
| Soma das partes | avaliar cada negócio de um grupo pelo seu método e somar, menos a dívida |
| PL dos controladores | o patrimônio que pertence aos acionistas da empresa, sem a parte dos sócios minoritários das controladas |
| O que o preço embute | a conta ao contrário: que crescimento ou que retorno o preço de hoje exige |
