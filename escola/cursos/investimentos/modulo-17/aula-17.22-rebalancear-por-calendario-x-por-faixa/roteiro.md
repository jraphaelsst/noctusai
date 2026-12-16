# Aula 17.22 — Rebalancear por calendário × por faixa

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 17 · Estratégias e composição de carteiras |
| Duração-alvo | ~9,7 min de narração (≈ 1.703 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno explica para que serve o **rebalanceamento** (manter o risco que a política escolheu, não aumentar o retorno); diferencia a regra de **calendário** (voltar aos pesos-alvo em datas fixas) da regra de **faixa** (voltar quando um peso sai do alvo ± uma margem, absoluta ou relativa); **executa** as duas regras numa carteira histórica real (C1: 50% CDI, 30% XFIX11, 20% BOVA11, fev/2025–nov/2026), mês a mês, com as compras e vendas de cada data; calcula o **custo** (tarifas) e o **imposto** de cada venda (ETF de ações: 15% sobre o ganho, sem a isenção de R$ 20 mil; renda fixa: tabela regressiva; FII: regra da aula 6.9); usa **aportes e proventos** para rebalancear sem vender; e reconhece que rebalancear obriga a vender o que subiu e comprar o que caiu, por regra, contra o impulso. |
| Pré-requisito | Aula 17.9 (pesos e tetos → aula 17.9 A1, A2); aula 6.10 (vender e recomprar, apuração mensal → aula 6.10 A1, A2); aula 11.8 (imposto de ações e a isenção → aula 11.8 A2); usa os pesos que andam sozinhos (→ aula 17.4 A2), a carteira C1 (→ aula 17.4 A1), o ETF sem isenção (→ aula 11.7 A5), as tarifas da B3 (→ aula 4.6 A1), o preço médio (→ aula 4.6 A3), a tabela regressiva da renda fixa (→ aula 3.2 A1), o imposto da venda de FII (→ aula 6.9 A2), o efeito disposição e a âncora do preço médio (→ aula 14.3 A1; aula 14.2 A3) |
| Fontes (internas, não narradas) | GRADE v1, linha 17.22 ("executar uma regra de rebalanceamento numa carteira histórica, com o custo e o imposto de cada venda"; C-Pro I 4; a escrever (v0 15.5)) · `08` §2 (linha M15 antiga: "rebalancear por calendário × por faixa"; exercício "rebalancear carteira histórica com dados reais"; checagem "executar a regra sem consulta") · `06-tributacao-pf.md` §3 (reinvestir proventos e rebalancear com aportes; vender e recomprar é legal) · CFA Institute, *Elements of an Investment Policy Statement for Individual Investors*, mai/2010, item 4c ("Define the process for rebalancing portfolios to target allocations"), https://rpc.cfainstitute.org/-/media/documents/article/position-paper/investment-policy-statement-individual-investors.pdf (lido 2026-12-16) · **Carteira histórica (dados compartilhados do M17):** B3, COTAHIST 2025 e 2026, https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2025.ZIP e https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2026.ZIP (lido 2026-12-16): fechamentos de fim de mês de BOVA11 (R$ 123,00 em 31/01/2025; R$ 178,20 em 30/01/2026; R$ 165,40 em 30/10/2026; R$ 175,97 em 30/11/2026) e XFIX11 (R$ 10,77; R$ 13,62; R$ 12,88; R$ 13,03); BCB/SGS série 4391 (CDI mensal), https://api.bcb.gov.br/dados/serie/bcdata.sgs.4391/dados?formato=json&dataInicial=01/01/2025&dataFinal=31/12/2026 (lido 2026-12-16) · **todas as simulações (sem rebalancear R$ 128.728; anual R$ 129.364; semestral R$ 129.317; faixa ±5 pp não dispara; faixa ±3 pp R$ 129.494; pesos mês a mês; compras e vendas) são [análise]**, conta nossa com retorno de preço dos ETFs e CDI bruto, R$ 100.000 de partida [exemplo]; série curta (22 meses) · tarifas da B3 0,030% por lado (via aula 4.6 A1) · ETF de ações sem isenção e 15% (via aulas 11.7 A5 e 11.8) · regra do imposto na venda de **ETF de índice de FII (XFIX11): [não verificado]**, a aula manda confirmar com o contador e não calcula · Da prática: **[análise]** |
| Caso real | A carteira C1 (50% CDI, 30% XFIX11, 20% BOVA11), com R$ 100.000 em 31/01/2025 [exemplo], nos 22 meses até 30/11/2026, com dados da B3 e do BCB. Sem rebalancear, a bolsa chegou a 23,8% (fev/2026). A regra anual (janeiro) vende R$ 4.142 de BOVA11 e R$ 689 de XFIX11 e compra R$ 4.832 de CDI; a regra de faixa de ±5 pontos **nunca dispara**; a de ±3 pontos dispara em jan/2026 e em out/2026, quando manda **comprar** bolsa depois de uma queda de 10%. Diferenças de resultado abaixo de R$ 800, antes de custos e imposto. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-16): primeira versão (era a v0 15.5; GRADE: "a escrever"). **Promessas cumpridas:** aula 6.10 (rebalancear com aportes, `06` §3) → A4; aula 14.3 e README do M14 (rebalanceamento obriga a vender o que subiu) → A5; README do M11 (carteira com ETFs e rebalanceamento) → §3, A2, A3. **Decisões aplicadas por recomendação (dono avalia):** GRADE D6 (Com a IA), D7 (Da prática [análise]), D8 (a aula ensina as opções de regra e de faixa e não escolhe; a escolha vai para a política, aula 17.25); carteira de referência C1 (plano do módulo). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma pizza "50% renda fixa · 30% fundos imobiliários · 20% bolsa" que vai se deformando sozinha, mês a mês, até a fatia da bolsa ocupar 23,8%. Uma pergunta: "você mudou de ideia, ou só o mercado andou?".

**NARRAÇÃO:**
Você escolheu os pesos da carteira com cuidado: tanto em renda fixa, tanto em fundos, tanto em bolsa. Um ano depois, sem você mexer em nada, os pesos já são outros. Você não mudou de ideia. O mercado mudou a sua carteira por você.
Rebalancear é desfazer isso. Nesta aula, as duas regras para decidir quando, e as contas numa carteira de verdade.

### 2. O conceito: duas regras para voltar aos pesos (≈ 1 min 50 s)

**TELA:** à esquerda, "**Calendário**: em datas fixas (todo semestre, todo ano), volta aos pesos-alvo · simples de seguir · pode mexer sem precisar, ou deixar passar um desvio grande entre as datas". À direita, "**Faixa**: volta quando algum peso sai do alvo ± uma margem (ex.: 20% ± 3 pontos = de 17% a 23%) · só mexe quando precisa · exige olhar a carteira todo mês". No meio: "para que serve: manter o **risco** que a política escolheu, não aumentar o retorno". Embaixo, o primeiro caminho: "antes de vender, use **aportes e proventos** para comprar o que ficou abaixo do peso".

**NARRAÇÃO:**
Primeiro, para que serve. Na aula dezessete quatro, você viu que os pesos andam sozinhos: o que sobe ganha espaço, o que cai perde. Se a bolsa sobe muito, a sua carteira fica mais arriscada do que você decidiu. Rebalancear devolve o risco ao que a política escolheu. O objetivo é esse; ganhar mais não é a promessa.
Existem duas regras para decidir quando.
A regra de **calendário**: em datas fixas, todo semestre ou todo ano, você volta aos pesos-alvo, esteja a carteira longe ou perto deles. É simples de seguir. Mas pode mexer quando nem precisava, e pode deixar passar um desvio grande entre uma data e outra.
A regra de **faixa**: você define uma margem em volta de cada peso, por exemplo vinte por cento, mais ou menos três pontos. Só quando algum peso sai da faixa, de dezessete a vinte e três por cento, você rebalanceia. Ela só mexe quando precisa, mas exige olhar a carteira todo mês.
E, antes de vender qualquer coisa, um caminho mais barato: usar o dinheiro novo, os aportes e os proventos, para comprar o que ficou abaixo do peso.

### 3. Exemplo real: a carteira C1 em 22 meses (≈ 1 min 50 s)

**TELA:** o gráfico dos pesos da C1 sem rebalancear, de jan/2025 a nov/2026, marcado "[análise] · B3 e BCB · R$ 100.000 de partida [exemplo]": a fatia da bolsa vai de 20% a 23,8% (fev/2026), cai a 21,3% (out/2026) e termina em 22,2%. Uma tabela com quatro linhas: "Sem rebalancear: R$ 128.728 · pesos finais 49,6 / 28,2 / 22,2". "Calendário anual (jan/2026): 1 rebalanceamento · R$ 129.364". "Calendário semestral (jul/25, jan/26, jul/26): 3 · R$ 129.317". "Faixa ±5 pontos: **nunca disparou** · R$ 128.728". "Faixa ±3 pontos: 2 (jan/26 e out/26) · R$ 129.494". Rodapé: "diferenças menores que R$ 800 em 22 meses, antes de custos e imposto · série curta · caso de estudo, não recomendação".

**NARRAÇÃO:**
A carteira de referência do módulo: metade no CDI, trinta por cento num fundo de índice de fundos imobiliários e vinte num fundo de índice da bolsa. Cem mil reais no fim de janeiro de 2025, e os preços reais até novembro de 2026.
Sem rebalancear, a bolsa subiu bem e a fatia dela chegou a quase vinte e quatro por cento em fevereiro de 2026. Terminou em vinte e dois. A carteira acabou com cento e vinte e oito mil e setecentos.
Com a regra anual, rebalanceando em janeiro de 2026, terminou com cento e vinte e nove mil e trezentos. Com a semestral, praticamente o mesmo.
Agora, as faixas. Com uma faixa de cinco pontos para cima ou para baixo, a regra **nunca disparou**: nenhum peso saiu tanto em vinte e dois meses. Com três pontos, disparou duas vezes, e terminou com cento e vinte e nove mil e quinhentos.
Repare no tamanho das diferenças: menos de oitocentos reais, antes de custos e imposto. Rebalancear não fez ninguém rico. Fez outra coisa: segurou o risco perto do que foi escolhido.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. "Rebalancear: risco no nível escolhido · disciplina contra o impulso" × "custos, imposto nas vendas, tempo, e às vezes vender o que continuaria subindo".

**NARRAÇÃO:**
O que você abre mão. Rebalanceando, você mantém o risco que escolheu e ganha uma disciplina contra o impulso. Em troca, paga custos e imposto nas vendas, gasta tempo, e às vezes vende algo que continuaria subindo. Numa alta longa, a carteira que não rebalanceia termina com mais, e mais arriscada.

### 5. Da prática (≈ 20 s)

**TELA:** um cartão "[análise]": "escreva a regra e a faixa na política, e anote no diário cada rebalanceamento: data, pesos, o que comprou e vendeu, custo e imposto".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: escreva a regra na sua política antes de precisar dela, e registre cada rebalanceamento no diário, com data, pesos, o que comprou, o que vendeu, o custo e o imposto. Uma regra que só existe na cabeça muda no primeiro mês difícil.

### 6. Aprofundando (≈ 5 min 30 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · as duas regras", "A2 · a regra de calendário na carteira histórica", "A3 · a regra de faixa na carteira histórica", "A4 · o custo e o imposto de cada venda", "A5 · vender o que subiu, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: rebalancear devolve o risco, por calendário ou por faixa, e nos vinte e dois meses as diferenças foram pequenas. Agora, cinco partes: as regras em detalhe, cada uma executada nos dados, o custo e o imposto, e o lado emocional.

#### A1 — As duas regras

**TELA:** uma tabela "escolha → opções". "Calendário: mensal · trimestral · semestral · anual". "Faixa absoluta: alvo ± X pontos (ex.: 20% ± 3 → 17–23%)". "Faixa relativa: alvo ± Y% do próprio peso (ex.: 20% ± 20% → 16–24%; 50% ± 20% → 40–60%)". "Misto: olhar no calendário, mexer só se estiver fora da faixa". "Até onde voltar: ao alvo · ou só até a borda da faixa (menos giro)". Um aviso: "a política escolhe; a aula mostra as opções".

**NARRAÇÃO:**
Cada regra tem escolhas. No calendário, a frequência: mensal, trimestral, semestral, anual. Na faixa, a margem pode ser **absoluta**, em pontos, como mais ou menos três; ou **relativa**, uma porcentagem do próprio peso. Vinte por cento do peso dá dezesseis a vinte e quatro para a bolsa, e quarenta a sessenta para a renda fixa: a faixa relativa é mais larga para os pesos grandes.
Há também a regra mista: olhar a carteira em datas fixas e mexer só se algum peso estiver fora da faixa.
E uma escolha que pouca gente percebe: até onde voltar. Você pode voltar ao alvo, ou só até a borda da faixa, o que mexe em menos dinheiro. A aula mostra as opções; quem escolhe é a sua política.

#### A2 — A regra de calendário na carteira histórica

**TELA:** a regra anual, passo a passo, marcada "[análise]". "30/01/2026 · carteira R$ 124.166 · pesos CDI 46,1% · XFIX11 30,6% · BOVA11 23,3%". "Alvo em reais: CDI 50% = R$ 62.083 · XFIX11 30% = R$ 37.250 · BOVA11 20% = R$ 24.833". "Ordens: **vende R$ 4.142 de BOVA11 · vende R$ 689 de XFIX11 · compra R$ 4.832 de CDI**". Depois, a semestral, numa tabela: "jul/2025: pesos 49,2 / 31,3 / 19,5 → vende XFIX11 R$ 1.368, compra CDI R$ 818 e BOVA11 R$ 550" · "jan/2026: 46,8 / 29,3 / 23,9 → vende BOVA11 R$ 4.878, compra CDI R$ 4.004 e XFIX11 R$ 874" · "jul/2026: 52,0 / 28,9 / 19,1 → vende CDI R$ 2.584, compra XFIX11 R$ 1.460 e BOVA11 R$ 1.125". "Giro total: anual R$ 4.832 · semestral R$ 8.830". Rodapé: "giro = soma das compras".

**NARRAÇÃO:**
A regra anual, passo a passo. No fim de janeiro de 2026, a carteira valia cento e vinte e quatro mil cento e sessenta e seis reais. Os pesos: quarenta e seis em renda fixa, trinta e um em fundos imobiliários, vinte e três em bolsa.
Primeiro, o alvo em reais: cinquenta por cento do total, sessenta e dois mil; trinta por cento, trinta e sete mil; vinte por cento, vinte e quatro mil e oitocentos.
Depois, a diferença de cada um vira uma ordem: vender quatro mil cento e quarenta e dois reais de bolsa, vender seiscentos e oitenta e nove de fundos, comprar quatro mil oitocentos e trinta e dois de renda fixa.
Na regra semestral, são três datas. Em julho de 2025, quem tinha passado do peso eram os fundos imobiliários. Em janeiro de 2026, a bolsa. Em julho de 2026, a renda fixa, porque a bolsa e os fundos tinham caído. O giro, o dinheiro que trocou de lugar, quase dobrou: oito mil oitocentos e trinta, contra quatro mil oitocentos e trinta na anual, para um resultado praticamente igual.

#### A3 — A regra de faixa na carteira histórica

**TELA:** o gráfico dos pesos sem rebalancear, com duas faixas desenhadas em volta da bolsa: "±5 pontos (15–25%)" e "±3 pontos (17–23%)". A linha da bolsa encosta em 23,8% (fev/2026), fora só da faixa de 3. A tabela da faixa de ±3, marcada "[análise]": "jan/2026: BOVA11 23,3% > 23% → volta ao alvo: vende BOVA11 R$ 4.142, vende XFIX11 R$ 689, compra CDI R$ 4.832" · "out/2026: depois de BOVA11 −10,15% no mês, CDI 54,0% > 53% → **vende CDI R$ 5.133, compra XFIX11 R$ 2.819 e BOVA11 R$ 2.314**". "Faixa relativa de 20% (16–24% para a bolsa; 40–60% para o CDI): também não disparou". Rodapé: "faixa larga = poucas ou nenhuma operação; faixa estreita = mais giro".

**NARRAÇÃO:**
Agora, a faixa. Com mais ou menos cinco pontos, a bolsa teria de passar de vinte e cinco por cento ou cair abaixo de quinze. Não aconteceu: o pico foi vinte e três vírgula oito. A faixa relativa de vinte por cento também não disparou. Isso ensina uma coisa: uma faixa larga, numa carteira com bastante renda fixa, quase nunca mexe.
Com mais ou menos três pontos, a regra disparou duas vezes. Em janeiro de 2026, a bolsa passou de vinte e três por cento, e a ordem foi a mesma da regra anual: vender bolsa, comprar renda fixa.
E em outubro de 2026 veio o momento difícil. A bolsa caiu mais de dez por cento no mês, e o peso da renda fixa passou de cinquenta e três. A regra mandou o contrário do que o estômago pede: vender renda fixa e **comprar** bolsa e fundos, logo depois da queda. No mês seguinte, a bolsa subiu seis por cento. Num caso, a regra acertou; em outro mês, poderia não acertar. O ponto é que ela decide antes do medo.

#### A4 — O custo e o imposto de cada venda

**TELA:** a venda de BOVA11 em jan/2026, marcada "[análise]": "vende R$ 4.142 a R$ 178,20 · preço médio R$ 123,00 (aula 4.6 A3) → parte que é ganho = 1 − 123,00 ÷ 178,20 = 31,0% → ganho ≈ R$ 1.283". "ETF de ações: sem a isenção de R$ 20 mil (aula 11.7 A5) → 15% × 1.283 ≈ **R$ 192** de imposto, DARF do mês (aula 11.8)". "XFIX11 (ETF de fundos imobiliários): regra do imposto da venda [não verificado] → confirme com o contador antes de vender". "Renda fixa: comprar não paga imposto; vender paga pela tabela regressiva sobre o ganho (aula 3.2 A1)". "Tarifas da B3: 0,030% por lado → R$ 4.832 × 2 lados × 0,03% ≈ R$ 2,90 (aula 4.6 A1)". Ao lado, o caminho sem venda, "[análise]": "com aportes de R$ 1.000/mês direcionados ao que está abaixo do peso, a diferença de R$ 4.832 em renda fixa se fecha em uns 5 meses, sem vender nada e sem imposto". E os proventos: "renda dos fundos e dividendos vão para o que está abaixo do peso (`06` §3)".

**NARRAÇÃO:**
Cada venda tem custo e, se houver lucro, imposto. A venda de bolsa de janeiro de 2026 foi de quatro mil cento e quarenta e dois reais, a cento e setenta e oito e vinte a cota. O preço médio era cento e vinte e três. Então trinta e um por cento do valor vendido era ganho: uns mil duzentos e oitenta e três reais. Como é um fundo de índice de ações, não tem a isenção dos vinte mil por mês: paga quinze por cento, uns cento e noventa e dois reais, no DARF do mês.
O fundo de índice de fundos imobiliários tem regra própria de imposto, que nós não verificamos: confirme com o contador antes de vender. Na renda fixa, comprar não paga nada; vender paga pela tabela regressiva sobre o ganho. E as tarifas da bolsa, de três centésimos por cento em cada lado, dão menos de três reais aqui.
Agora, o caminho mais barato. Se você aporta mil reais por mês e põe cada aporte no que está abaixo do peso, a diferença de janeiro se fecha em uns cinco meses, sem vender nada e sem imposto. O mesmo vale para os proventos: a renda dos fundos e os dividendos vão para o que ficou para trás. Quem ainda está acumulando quase nunca precisa vender para rebalancear.

#### A5 — Vender o que subiu, e as crenças erradas

**TELA:** dois quadros. "Efeito disposição (aula 14.3): vender o que subiu cedo demais e segurar o que caiu, **por emoção e pelo preço pago**". "Rebalancear: vender o que passou do peso e comprar o que ficou abaixo, **por regra e pelo peso**, escrita antes". Uma seta: "a âncora é o peso-alvo, não o preço médio (aula 14.2 A3)". Depois, quatro frases que ganham ✗: "rebalancear aumenta o retorno", "rebalancear todo mês é mais seguro", "se subiu, vai continuar subindo: não vendo", "faixa larga é sempre melhor porque gira menos".

**NARRAÇÃO:**
Rebalancear obriga a vender o que subiu e a comprar o que caiu. Isso parece o efeito disposição da aula catorze três, mas é o oposto em espírito. O efeito disposição é vender o ganhador e segurar o perdedor por emoção, olhando o preço que você pagou. O rebalanceamento vende e compra por uma regra escrita antes, olhando o peso. A âncora é o peso-alvo, nunca o preço médio. E a parte mais difícil, você viu em outubro de 2026: comprar o que acabou de cair.
Agora, as crenças erradas.
"Rebalancear aumenta o retorno." Às vezes sim, às vezes não; numa alta longa, perde. O objetivo é o risco.
"Rebalancear todo mês é mais seguro." Gira mais, paga mais custo e imposto, e quase não muda o risco.
"Se subiu, vai continuar subindo." Talvez; mas então a sua carteira já não é a que você escolheu.
"Faixa larga é sempre melhor." Ela gira menos, mas, como você viu, pode nunca agir.
E um último cuidado: a regra que você escolher, calendário, faixa ou as duas juntas, precisa caber numa frase, com a frequência ou a largura da faixa, até onde voltar e com que dinheiro, aporte ou venda. Uma frase como "rebalanceio quando achar necessário" não é regra: é a decisão no humor do dia, que é exatamente o que a regra existe para evitar. Escreva a sua frase, teste-a na carteira histórica, como fizemos aqui, e guarde para a política de investimento, na última aula do módulo.

### 7. Com a IA (≈ 1 min 25 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, as ordens de um rebalanceamento. Depois, a regra rodada numa série histórica.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Carteira hoje: renda fixa R$ 58.000, fundos imobiliários R$ 26.000, ETF de ações R$ 21.000. Alvo 50/30/20. Calcule os pesos atuais e as ordens para voltar ao alvo; depois, as ordens usando só um aporte de R$ 5.000, sem vender". Confira: "pesos e alvo em reais certos ✓"; "esqueceu de somar o aporte ao total no segundo caso ✗"; "sugeriu vender tudo e 'aproveitar para trocar de fundo' ✗".

**NARRAÇÃO:**
Dê à IA a carteira e o alvo e peça as ordens, primeiro vendendo e depois só com um aporte. Confira o erro típico do segundo caso: ela esquece de somar o aporte ao total antes de calcular o alvo em reais. E recuse se ela aproveitar para sugerir trocar de ativo: isso não é rebalancear.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "[planilha: retornos mensais de três ativos] Rode a regra de faixa de ±3 pontos e a anual, mês a mês, a partir de R$ 100.000 e pesos 50/30/20. Mostre os pesos antes de cada operação, as ordens, o giro e o valor final; depois, o imposto de cada venda com o preço médio". Confira: "pesos recalculados depois de cada rebalanceamento ✓"; "aplicou a isenção de R$ 20 mil à venda de ETF ✗"; "calculou o imposto sobre o valor vendido, não sobre o ganho ✗"; "esqueceu de voltar o preço médio da parte vendida ✗".

**NARRAÇÃO:**
No aprofundamento, peça a simulação inteira, mês a mês, e depois o imposto de cada venda. Três erros comuns: aplicar a isenção dos vinte mil à venda de fundo de índice, cobrar imposto sobre o valor vendido em vez de sobre o ganho, e errar o preço médio depois de vender uma parte.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: comparar composições num caso novo".

**NARRAÇÃO:**
Resumindo: rebalancear devolve a carteira ao risco escolhido, por calendário ou por faixa; usa primeiro aportes e proventos, e só depois vende, contando custo e imposto.
Na próxima aula, você junta tudo o que viu no módulo para comparar composições num caso novo.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Carteira de R$ 80.000 com alvo 60% renda fixa e 40% ações; hoje há R$ 44.000 em renda fixa e R$ 36.000 em ações. Com faixa de ±5 pontos, a regra dispara? Se sim, quais as ordens? *(→ §2, A1, A2)*
2. Você vai vender R$ 6.000 de um ETF de ações comprado a preço médio de R$ 80, hoje a R$ 100. Qual o imposto? *(→ A4; aula 11.7 A5)*
3. A bolsa caiu 12% no mês, e a sua regra de faixa manda comprar bolsa. O que a aula diz sobre seguir a regra? *(→ A3, A5)*

<details><summary>Respostas</summary>

1. Pesos: 44.000 ÷ 80.000 = 55% e 45%. A faixa das ações é 35–45%: 45% está na borda, não fora → **não dispara** (com faixa de ±4 pontos, dispararia). Se disparasse: alvo 48.000 / 32.000 → vender R$ 4.000 de ações e comprar R$ 4.000 de renda fixa. (§2, A1, A2)
2. Parte que é ganho: 1 − 80 ÷ 100 = 20% → ganho R$ 1.200; ETF de ações não tem a isenção de R$ 20 mil → 15% = **R$ 180**. (A4; aula 11.7 A5)
3. A regra existe para decidir antes do medo: comprar o que caiu é a parte mais difícil e a razão de escrever a regra antes. Ela não garante acerto naquele mês; garante o risco escolhido. (A3, A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 60 min, fora do vídeo) — o exercício do módulo, parte "regra de rebalanceamento"

1. Escolha uma regra (calendário, faixa absoluta, faixa relativa ou mista) e escreva-a em uma frase, com a frequência ou a margem e "até onde voltar" (A1).
2. Pegue os fechamentos de fim de mês de dois ou três ativos dos últimos 24 meses (arquivo de cotações históricas da B3, aula 4.5 A3; CDI no SGS, série 4391, aula 2.7) e rode a sua regra numa planilha, como em A2 e A3: pesos antes de cada operação, ordens, giro, valor final; e o mesmo sem rebalancear.
3. Calcule o custo e o imposto de cada venda (A4) e refaça o primeiro rebalanceamento usando só aportes (A4).
4. Escreva, em três linhas, o que a regra fez com o risco e com o resultado. Guarde para a política (aula 17.25).

## Frase-resumo

> **Rebalancear é devolver a carteira ao risco que a política escolheu, por calendário ou por faixa: primeiro com aportes e proventos, depois vendendo, sempre contando custo e imposto.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Rebalancear | comprar e vender para voltar aos pesos-alvo da carteira |
| Regra de calendário | rebalancear em datas fixas (semestral, anual…) |
| Regra de faixa | rebalancear quando um peso sai do alvo ± uma margem |
| Faixa absoluta / relativa | margem em pontos (20% ± 3) / em porcentagem do próprio peso (20% ± 20% = 16–24%) |
| Giro | o dinheiro que trocou de lugar num rebalanceamento (soma das compras) |
| Rebalancear com aportes | pôr o dinheiro novo e os proventos no que está abaixo do peso, sem vender |
| Até onde voltar | ao alvo, ou só até a borda da faixa (menos giro) |
