# Aula 12.7 — Fluxo de caixa descontado

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 12 · Valuation básico |
| Duração-alvo | ~11,4 min de narração (≈ 1.991 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno monta um fluxo de caixa descontado (FCD) de uma empresa: diferencia o fluxo da firma (FCFF, descontado pelo WACC) do fluxo do acionista (FCFE, descontado pelo custo do capital próprio); projeta o NOPAT e o reinvestimento pela regra reinvestimento = crescimento ÷ ROIC; calcula o valor terminal pela perpetuidade crescente, com crescimento perpétuo abaixo do crescimento nominal da economia, e mede quanto do valor ele representa; passa do valor da firma ao valor por ação (mais caixa líquido, menos não controladores, dividido pelas ações); monta a tabela de sensibilidade (taxa × crescimento perpétuo); faz o DCF reverso (que crescimento o preço de hoje exige); e refuta "o DCF dá o preço certo" e "basta repetir o fluxo de caixa do último ano". |
| Pré-requisito | Aula 1.5 (valor presente, → aula 1.5 A1); aula 10.4 (capex e FCL, → aula 10.4 A2, A4); aula 10.6 (12 meses, → aula 10.6 A5); aula 10.7 (NOPAT e ROIC, → aula 10.7 A3); aula 10.8 (dívida líquida, → aula 10.8 A1); aula 11.1 (número de ações, → aula 11.1 A3); aula 12.1 (valor intrínseco e o que o preço embute, → aula 12.1 A1, A4); aula 12.3 (ROIC × custo de capital e a série da WEG, → aula 12.3 A1, A2); aula 12.4 (múltiplo de saída e suas ressalvas, → aula 12.4 A5); aula 12.5 (Gordon e quando explode, → aula 12.5 A1, A3); aula 12.6 (WACC e caso base de 15%, → aula 12.6 §3, A5) |
| Fontes (internas, não narradas) | GRADE: `05` §2, §6 item 7 (CFG 6.6 · CNPI · AF6) · `05-valuation-e-preco-justo.md` §2 (FCFF = FCO + juros × (1 − t) − investimento; FCFE = FCFF − juros × (1 − t) + endividamento líquido; valor terminal por Gordon ou múltiplo de saída; erros comuns; exemplo com 63% no valor terminal) · **CFA Institute, Free Cash Flow Valuation (2026)**, https://cfainstitute.org/insights/professional-learning/refresher-readings/2026/free-cash-flow-valuation (via `05` §2, lido 2026-12-15) · **Damodaran, "The Terminal Value: Myth and Reality"**, https://pages.stern.nyu.edu/~adamodar/pdfiles/blog/TermValueMyth2.pdf (g perpétuo ≤ taxa livre; reinvestimento = g ÷ ROC; via `05` §2, lido 2026-12-15) · **CVM Dados Abertos, DFP 2025 da WEG** (CVM 005410), https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/dfp_cia_aberta_2025.zip (lido 2026-12-15): EBIT 8,00 (3.05), alíquota efetiva 16,8%, FCO 6,45 (6.01), capex 2,69 (6.02.02 + 6.02.03), variação de capital de giro −3,96 (6.01.02), caixa e aplicações 7,28, empréstimos 4,59, não controladores 1,14 (2.03.09) · **ITR 3T26 da WEG**, https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/ITR/DADOS/itr_cia_aberta_2026.zip (lido 2026-12-15): lucro dos controladores de 12 meses até set/2026 de R$ 6,27 bi · ROIC 38% e série 2021–2025: aula 10.7 A3 e aula 12.3 A2 · ações e preço: aula 11.1 (B3, 4.197.317.998 ações; R$ 47,40 em 14/12/2026) · WACC 15%: aula 12.6 · modelo, tabela de sensibilidade e DCF reverso: **[análise]**, contas nossas (script `dcf.py` no scratchpad do módulo; resultados copiados na tela) |
| Caso real | Um FCD didático da WEG com dado público de 2025: NOPAT de R$ 6,65 bi crescendo 10% ao ano por 5 anos com ROIC de 38% (reinveste 26% do NOPAT), depois 5% para sempre, tudo descontado a 15%. Valor da firma ≈ R$ 70 bi, 69% dele no valor terminal; R$ 17,06 por ação, contra R$ 47,40 na bolsa. O DCF reverso mostra o que o preço exige: crescimento de uns 27% ao ano por 10 anos, ou uma taxa de desconto de uns 8,7%. Exercício de método, não preço-alvo nem recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita do zero (GRADE: `05` §2, §6 item 7). Não há seção do caderno destinada a esta aula. Cenários ponderados e margem de segurança ficam para a 12.8; o múltiplo de saída aparece só como alternativa (A3). Decisões aplicadas por recomendação (dono avalia): D2, D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** de um lado, "WEGE3 · R$ 47,40". Do outro, uma planilha em branco com o título "quanto vale?". Uma linha do tempo de 2026 a "para sempre", com moedas caindo a cada ano. Um balão: "o valor de uma empresa é o dinheiro que ela vai gerar, trazido para hoje".

**NARRAÇÃO:**
Uma empresa vale o dinheiro que ela vai gerar daqui para a frente, trazido para hoje. Você já sabe trazer um valor do futuro, desde a aula um ponto cinco. Já sabe medir o caixa que uma empresa gera e já montou a taxa de desconto. Esta aula junta tudo numa conta só: o fluxo de caixa descontado.

### 2. O conceito: o fluxo de caixa descontado (≈ 1 min 10 s)

**TELA:** uma linha do tempo com cinco caixas "ano 1… ano 5", cada uma com "fluxo de caixa livre", e uma sexta caixa larga: "valor terminal: do ano 6 em diante". Setas de cada caixa para "hoje", com "÷ (1 + taxa)^n". No fim: "soma = valor da empresa (firma) → + caixa líquido − não controladores = valor das ações → ÷ número de ações = valor por ação". Rodapé: "FCD · DCF em inglês".

**NARRAÇÃO:**
O **fluxo de caixa descontado**, ou FCD, tem quatro passos.
Primeiro, projetar o **fluxo de caixa livre** dos próximos anos: o dinheiro que sobra depois de a empresa pagar a operação, o imposto e os investimentos que precisa fazer para crescer. Você viu o fluxo livre na aula dez ponto quatro: caixa das operações menos o capex.
Segundo, como ninguém projeta ano a ano para sempre, depois de alguns anos você junta todo o resto num número só, o **valor terminal**: o valor, naquela data, de todos os fluxos dali em diante, supondo um crescimento constante. É o Gordon da aula doze ponto cinco, aplicado ao fluxo de caixa.
Terceiro, trazer tudo para hoje, dividindo cada fluxo por um mais a taxa, elevado ao número de anos. A taxa é a da aula doze ponto seis.
Quarto, a soma é o valor da empresa inteira, a **firma**. Para chegar ao valor de cada ação, some o caixa líquido, tire a parte dos sócios minoritários das controladas e divida pelo número de ações.
O resultado é uma estimativa de **valor intrínseco**, a ideia da aula doze ponto um: o valor do que a empresa vai pagar, e não o preço que a bolsa cobra hoje.

### 3. Exemplo real: um FCD da WEG, com dado de 2025 (≈ 1 min 20 s)

**TELA:** uma planilha marcada "caso de estudo · exercício de método". Premissas no topo: "NOPAT 2025: R$ 6,65 bi · ROIC 38% · crescimento 10% a.a. por 5 anos · depois 5% para sempre · WACC 15%". A tabela: "ano 1: NOPAT 7,32 · reinvestimento 1,93 · FCFF 5,39 · VP 4,69" … "ano 5: NOPAT 10,71 · reinvestimento 2,82 · FCFF 7,89 · VP 3,92" · "soma dos 5 anos: 21,48". "Valor terminal no ano 5: 97,66 → hoje 48,55". "Firma: 70,04 (69% no valor terminal) + caixa líquido 2,70 − não controladores 1,14 = 71,60 ÷ 4,197 bi = R$ 17,06 por ação". Ao lado, grande: "bolsa: R$ 47,40". Rodapé: "CVM, DFP 2025; B3; contas nossas".

**NARRAÇÃO:**
Vamos à WEG, com os números de dois mil e vinte e cinco. O ponto de partida é o NOPAT, o lucro operacional depois do imposto da aula dez ponto sete: seis vírgula seis cinco bilhões.
Premissas, todas nossas: o NOPAT cresce dez por cento ao ano por cinco anos; para crescer, a empresa reinveste uma parte dele, que você vai ver como se calcula; depois do quinto ano, cresce cinco por cento para sempre. A taxa é o caso base de quinze por cento.
No primeiro ano, o NOPAT vai a sete vírgula três dois, a empresa reinveste um vírgula nove três e sobram cinco vírgula três nove de fluxo livre. Trazido para hoje, quatro vírgula seis nove. Os cinco anos somam vinte e um e meio bilhões.
O valor terminal, no quinto ano, é de noventa e sete bilhões; trazido para hoje, quarenta e oito e meio. Repare: sessenta e nove por cento do valor estão no que acontece depois do quinto ano.
A firma vale setenta bilhões. Somando o caixa líquido e tirando a parte dos minoritários, setenta e um vírgula seis. Divididos por quatro vírgula dois bilhões de ações: dezessete reais por ação.
A bolsa cobra quarenta e sete e quarenta. Isso não quer dizer que a ação está cara, nem que o modelo está certo. Quer dizer que o preço embute premissas muito diferentes das nossas. A parte A5 mostra quais.

### 4. O que você abre mão (≈ 20 s)

**TELA:** uma balança. De um lado: "o método mais completo: cada premissa escrita". Do outro: "premissas demais, todas incertas", "o valor terminal domina (69%)", "dois pontos na taxa mudam o valor em ~25%". Um carimbo: "o FCD é tão bom quanto as premissas".

**NARRAÇÃO:**
O FCD é o método mais completo, porque obriga você a escrever cada premissa: crescimento, retorno, reinvestimento, taxa. Mas cada uma é incerta, e o resultado é sensível a todas. No caso da WEG, quase setenta por cento do valor vêm do que acontece depois de cinco anos. Um número preciso com premissas frágeis é falsa precisão.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "antes de perguntar quanto vale, pergunte o que o preço exige; e nunca mostre um valor sem a tabela de sensibilidade".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: use o FCD de trás para a frente antes de usar de frente para trás. Pergunte o que o preço de hoje exige. E nunca mostre um valor sozinho: mostre a tabela inteira.

### 6. Aprofundando (≈ 6 min 15 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · FCFF ou FCFE", "A2 · projetar: NOPAT e reinvestimento", "A3 · o valor terminal", "A4 · da firma à ação", "A5 · sensibilidade, DCF reverso e crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: projetar os fluxos, somar um valor terminal e trazer tudo para hoje. Agora, cinco partes: que fluxo usar com que taxa, como projetar sem inventar, o valor terminal, a passagem da firma para a ação, e a sensibilidade com o DCF reverso.

#### A1 — FCFF ou FCFE: que fluxo, que taxa

**TELA:** duas colunas. "FCFF — fluxo da firma: o que sobra para todos os financiadores (acionistas e credores) · = NOPAT − reinvestimento (≈ caixa das operações + juros × (1 − t) − capex) · desconta pelo WACC → valor da firma → tira a dívida líquida". "FCFE — fluxo do acionista: o que sobra depois de pagar e tomar dívida · = FCFF − juros × (1 − t) + nova dívida líquida · desconta pelo ke → valor das ações direto". Uma regra em destaque: "fluxo da firma com WACC; fluxo do acionista com ke — nunca cruzar". Uma nota: "WEG: quase sem dívida → FCFF ≈ FCFE, WACC ≈ ke (aula 12.6)".

**NARRAÇÃO:**
Há dois fluxos de caixa livre, e cada um tem a sua taxa.
O **FCFF**, fluxo de caixa livre da firma, é o que sobra para todos os que financiam a empresa, acionistas e credores, antes de pagar a dívida. Ele se desconta pelo WACC, e o resultado é o valor da firma. Depois, tira-se a dívida líquida.
O **FCFE**, fluxo de caixa livre do acionista, é o que sobra depois de pagar os juros e de tomar ou devolver dívida. Ele se desconta pelo custo do capital próprio, e o resultado já é o valor das ações.
A regra que não se quebra: fluxo da firma com WACC, fluxo do acionista com o custo do capital próprio. Cruzar os dois é como misturar nominal com real.
Na WEG, que tem mais caixa que dívida, os dois fluxos quase coincidem, e o WACC quase coincide com o custo do capital próprio, como você viu na aula doze ponto seis. Por isso usamos o fluxo da firma.

#### A2 — Projetar: NOPAT e reinvestimento

**TELA:** a regra em destaque: "reinvestimento = crescimento ÷ ROIC". Exemplo: "crescer 10% com ROIC de 38% → reinvestir 10 ÷ 38 = 26,3% do NOPAT → FCFF = NOPAT × (1 − 26,3%)". Uma tabela comparando: "crescer 10% com ROIC 38%: reinveste 26% · com ROIC 15%: reinveste 67% · com ROIC 10%: 100% (todo o lucro, nada sobra)". Um alerta: "FCL de 2025 da WEG = 3,76 (aula 10.4 A4), puxado para baixo por R$ 3,96 bi de capital de giro: um ano só não é base". Outro: "lucro de 12 meses até set/2026: 6,27 bi (2025: 6,38) — o crescimento parou em 2026; os 10% são premissa".

**NARRAÇÃO:**
Projetar não é inventar uma linha de números. É escrever uma regra que amarra crescimento e investimento.
A regra mais útil é esta: para crescer, a empresa precisa reinvestir, e o quanto ela precisa depende do retorno que ela tira do que investe. Reinvestimento é igual ao crescimento dividido pelo ROIC.
Na WEG, com ROIC de trinta e oito por cento, da aula dez ponto sete, crescer dez por cento exige reinvestir dez dividido por trinta e oito: vinte e seis por cento do NOPAT. Sobram setenta e quatro por cento como fluxo livre.
Agora a mesma conta numa empresa com ROIC de dez por cento: crescer dez exige reinvestir tudo. Nada sobra. É por isso que, na aula doze ponto três, crescer só cria valor quando o retorno passa do custo de capital.
Por que não partir do fluxo livre de dois mil e vinte e cinco, três vírgula sete seis bilhões? Porque naquele ano a empresa prendeu quase quatro bilhões em capital de giro, como você viu na aula dez ponto quatro. Um ano só não é base. E cuidado com o crescimento: o lucro dos últimos doze meses, até setembro de dois mil e vinte e seis, ficou parado. Os dez por cento são premissa, e a próxima aula vai testá-la em cenários.

#### A3 — O valor terminal

**TELA:** a fórmula "VT no ano n = FCFF(n+1) ÷ (WACC − g)". A conta da WEG: "NOPAT ano 6 = 10,71 × 1,05 = 11,25 · reinvestimento = 5% ÷ 38% = 13,2% · FCFF ano 6 = 9,77 · VT = 9,77 ÷ (15% − 5%) = 97,66 · hoje: 97,66 ÷ 1,15^5 = 48,55". Três regras: "g perpétuo abaixo do crescimento nominal da economia (inflação de ~4,8% + algum crescimento real) e da taxa livre (10,68%)" · "g < WACC, senão a fórmula explode (aula 12.5 A3)" · "o reinvestimento acompanha o g". Ao lado, a alternativa: "múltiplo de saída: VT = EBITDA do ano n × múltiplo (é um valor relativo dentro do FCD)". E: "se o ROIC cair até o WACC na perpetuidade: R$ 14,37 por ação em vez de 17,06".

**NARRAÇÃO:**
O valor terminal usa o Gordon da aula doze ponto cinco: o fluxo do ano seguinte dividido pela taxa menos o crescimento perpétuo.
Na WEG: o NOPAT do sexto ano é onze vírgula dois cinco. Para crescer cinco por cento com ROIC de trinta e oito, reinveste treze por cento. Sobram nove vírgula sete sete. Divididos por quinze menos cinco, dez por cento: noventa e sete vírgula seis seis bilhões no quinto ano. Trazidos para hoje, quarenta e oito e meio.
Três regras. O crescimento perpétuo fica abaixo do crescimento nominal da economia, que é a inflação, perto de quatro vírgula oito, mais algum crescimento real. Uma empresa que crescesse mais que a economia para sempre acabaria maior que ela. Segundo, o crescimento tem de ser menor que a taxa, senão a fórmula explode, como na aula doze ponto cinco. Terceiro, o reinvestimento acompanha o crescimento: crescer para sempre sem investir é o erro mais comum.
E uma pergunta honesta: a WEG vai tirar trinta e oito por cento de retorno para sempre? Se, na perpetuidade, o retorno cair até o custo de capital, o valor por ação vai de dezessete para catorze e quarenta.
Há uma alternativa: calcular o valor terminal por um múltiplo de saída, como o EBITDA do quinto ano vezes um múltiplo. Mas aí uma parte grande do FCD vira avaliação relativa, com as ressalvas da aula doze ponto quatro.

#### A4 — Do valor da firma ao valor por ação

**TELA:** uma escada descendo. "Valor da firma (EV): 70,04" → "+ caixa e aplicações 7,28 − empréstimos 4,59 = + caixa líquido 2,70 (aula 10.8 A1)" → "− participação de não controladores 1,14 (a parte das controladas que é de outros sócios)" → "= valor das ações da WEG: 71,60" → "÷ 4,197 bi de ações (aula 11.1 A3) = R$ 17,06". Um alerta: "empresa com dívida: tire a dívida líquida inteira (inclua arrendamentos se o fluxo os exclui; seja coerente)".

**NARRAÇÃO:**
O FCFF dá o valor da firma inteira, setenta bilhões. Mas o acionista é dono do que sobra depois dos credores.
Some o que a empresa tem de caixa e aplicações e tire a dívida. Na WEG, há mais caixa que dívida: o caixa líquido, da aula dez ponto oito, soma dois vírgula sete bilhões.
Tire também a **participação de não controladores**: a parte das empresas controladas pela WEG que pertence a outros sócios. Ela está no patrimônio do balanço: um vírgula um quatro.
Sobram setenta e um vírgula seis bilhões, o valor das ações da WEG. Divida pelo número de ações da aula onze ponto um: dezessete reais e seis centavos.
Numa empresa endividada, esse passo pesa muito: a dívida líquida sai inteira do valor da firma. E seja coerente: se o fluxo já descontou o aluguel dos arrendamentos, a dívida não inclui o arrendamento; se não descontou, inclui.

#### A5 — Sensibilidade e DCF reverso, e as crenças erradas

**TELA:** a tabela de sensibilidade, em R$ por ação, linhas WACC e colunas g: "13%: 20,08 · 21,55 · 23,42" · "15%: 16,22 · 17,06 · 18,07" · "17%: 13,57 · 14,09 · 14,69". Abaixo, o DCF reverso: "para dar R$ 47,40, mantido o resto: crescimento do NOPAT de ~27% a.a. por 10 anos (NOPAT do ano 10 ≈ R$ 72 bi, 11 vezes o de 2025) · ou ~49% a.a. por 5 anos · ou WACC de ~8,7% com o crescimento do caso base". Três frases que ganham ✗: "o DCF dá o preço certo" → "dá uma faixa, do tamanho das premissas"; "basta repetir o fluxo do último ano" → "2025 teve R$ 3,96 bi presos em capital de giro (A2)"; "o valor ficou abaixo do preço, então a ação está cara" → "o preço embute premissas; a tese julga se elas são plausíveis (aulas 12.8 e 12.9)".

**NARRAÇÃO:**
Primeiro, a **sensibilidade**. A tabela cruza três taxas com três crescimentos perpétuos. Com treze por cento de taxa e seis de crescimento, vinte e três reais e quarenta. Com dezessete e quatro, treze e cinquenta e sete. Dois pontos de taxa mudam o valor em cerca de um quarto. É por isso que o resultado de um FCD é uma faixa.
Agora, o **DCF reverso**: a conta de trás para a frente, a mesma ideia da aula doze ponto um. Em vez de perguntar quanto vale, pergunte que premissa faz o modelo dar o preço de hoje. Para chegar a quarenta e sete e quarenta, mantidas as outras premissas, o NOPAT da WEG teria de crescer uns vinte e sete por cento ao ano por dez anos, ficando onze vezes maior que o de dois mil e vinte e cinco. Ou a taxa de desconto teria de ser de uns oito vírgula sete por cento, abaixo até da régua em reais. Isso só faria sentido se o mercado descontasse a WEG como uma empresa global, que fatura a maior parte em dólar.
Qual premissa o mercado usa? A conta não responde. Ela só mostra o que precisa ser verdade. Julgar se é plausível é trabalho da tese.
Três crenças erradas. "O DCF dá o preço certo." Dá uma faixa, do tamanho das premissas. "Basta repetir o fluxo de caixa do último ano." O de dois mil e vinte e cinco estava deprimido pelo capital de giro. "O valor deu abaixo do preço, então a ação está cara." O valor é o das suas premissas; o preço é o de premissas de outras pessoas. A próxima aula ensina a pôr cenários e probabilidades nessa diferença.

### 7. Com a IA (≈ 1 min 20 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA". Num canto: "a IA executa, você julga".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro o básico: montar um FCD de cinco anos com valor terminal. Depois o aprofundamento: a regra do reinvestimento, a passagem para a ação e o DCF reverso.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Monte um FCD numa tabela: FCFF do ano 1 = R$ 100 mi, crescendo 8% ao ano até o ano 5; depois 4% para sempre; WACC 14%. Mostre o VP de cada ano, o valor terminal e o valor da firma." Uma resposta plausível com marcas: "VT = FCFF6 ÷ (14% − 4%) ✓ · VT trazido de 5 anos, não de 6 ✓ · VT dividido por (WACC + g) ✗ · VT não descontado ✗". Cartão "confira": "1 · g < WACC? · 2 · VT descontado pelo ano 5? · 3 · quanto do valor está no VT?".

**NARRAÇÃO:**
Dê à IA os números e peça a tabela.
Confira três pontos. O valor terminal usa o fluxo do sexto ano dividido pela taxa menos o crescimento? Ele foi trazido para hoje pelos cinco anos, e não somado como se já fosse de hoje? E quanto do valor total está no valor terminal? Se a IA não disser, pergunte. Nesse exemplo, passa da metade.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · NOPAT R$ 2 bi, ROIC 20%, crescimento 12% por 5 anos e 5% depois, WACC 15%, dívida líquida R$ 3 bi, 500 milhões de ações. Calcule o valor por ação, com o reinvestimento pela regra g ÷ ROIC." Confira: "reinvestimento 60% no período e 25% na perpetuidade ✓ · tirou a dívida líquida ✓ · FCFF = NOPAT, sem reinvestir ✗ · perpetuidade a 12% ✗ · somou a dívida em vez de tirar ✗". "2 · Com o mesmo modelo, que crescimento por 5 anos faz o valor dar R$ 40 por ação?" Confira: "usou busca por tentativa ou a função 'atingir meta' ✓ · mostrou o NOPAT do ano 5 resultante e se ele é plausível ✓ · 'é impossível calcular' ✗".

**NARRAÇÃO:**
Dois pedidos.
O primeiro, um FCD completo com a regra da parte A2. Com ROIC de vinte por cento, crescer doze exige reinvestir sessenta por cento do NOPAT; na perpetuidade, a cinco por cento, vinte e cinco. Os erros típicos da IA: tratar o NOPAT inteiro como fluxo livre, como se crescer fosse de graça; deixar o crescimento de doze por cento valer para sempre; e somar a dívida em vez de tirar.
O segundo, o DCF reverso da parte A5. Peça o crescimento que faz o modelo dar o preço. A IA pode fazer por tentativa ou pela função de atingir meta da planilha. Confira se ela mostra o NOPAT que esse crescimento produz no quinto ano. É olhando para esse número que você julga se a premissa é plausível.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o fluxo de caixa descontado soma o caixa livre que a empresa vai gerar, trazido para hoje pela taxa certa, mais um valor terminal que costuma ser a maior parte. O resultado vale o que valem as premissas: por isso vem sempre com a tabela de sensibilidade e com a pergunta de trás para a frente, o que o preço exige.
Na próxima aula, três cenários com probabilidades e a margem de segurança.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Uma empresa tem ROIC de 25% e você projeta crescimento de 10% ao ano. Que fração do NOPAT ela reinveste e que fração vira fluxo livre? E se o ROIC fosse 12%? *(→ A2)*
2. O FCFF do ano 6 é R$ 600 mi, o WACC é 13% e o crescimento perpétuo, 4%. Qual o valor terminal no ano 5 e quanto ele vale hoje? *(→ A3)*
3. Seu FCD dá R$ 22 por ação; a ação está a R$ 35. Um amigo conclui: "está cara, vende". O que você faria antes de concluir qualquer coisa? *(→ A5, §4)*

<details><summary>Respostas</summary>

1. Reinveste 10 ÷ 25 = **40%**; fluxo livre **60%** do NOPAT. Com ROIC de 12%: reinveste 10 ÷ 12 ≈ **83%**, fluxo livre ≈ 17%. (A2)
2. VT = 600 ÷ (13% − 4%) ≈ **R$ 6.667 mi** no ano 5; hoje: 6.667 ÷ 1,13⁵ = 6.667 ÷ 1,842 ≈ **R$ 3.619 mi**. (A3)
3. Montar a tabela de sensibilidade (a faixa pode chegar perto do preço) e o DCF reverso (que crescimento ou taxa o preço de R$ 35 exige) e julgar se essa premissa é plausível; o valor é o das suas premissas, não uma verdade. (A5, §4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 30 min, fora do vídeo)

1. Escolha uma companhia aberta (como caso de estudo). Na DFP, calcule o NOPAT do último ano e o ROIC (→ aula 10.7 A3); confira o lucro dos últimos 12 meses no ITR (→ aula 10.6 A5).
2. Monte numa planilha um FCD de 5 anos com a regra reinvestimento = crescimento ÷ ROIC (A2), valor terminal com crescimento perpétuo abaixo da inflação mais algum crescimento real (A3) e a taxa da aula 12.6 (→ aula 12.6 A5).
3. Passe do valor da firma ao valor por ação (A4), com o caixa ou a dívida líquida (→ aula 10.8 A1) e o número de ações (→ aula 11.1 A3).
4. Faça a tabela de sensibilidade (3 taxas × 3 crescimentos perpétuos) e o DCF reverso: que crescimento faz o modelo dar o preço do dia (A5). Escreva, em uma frase, o que o preço exige. Exercício de método: não é preço-alvo nem decisão de compra.

## Frase-resumo

> **O fluxo de caixa descontado traz para hoje o caixa livre que a empresa vai gerar, mais um valor terminal que costuma ser a maior parte. Vale o que valem as premissas: mostre a faixa e pergunte o que o preço exige.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Fluxo de caixa descontado (FCD, DCF) | método que soma os fluxos de caixa futuros trazidos a valor presente |
| Fluxo de caixa livre da firma (FCFF) | o que sobra para acionistas e credores: NOPAT − reinvestimento; descontado pelo WACC |
| Fluxo de caixa livre do acionista (FCFE) | o que sobra para o acionista depois da dívida; descontado pelo ke |
| Reinvestimento | capex líquido mais capital de giro que a empresa põe para crescer; = crescimento ÷ ROIC |
| Período explícito | os anos projetados um a um (aqui, 5) |
| Valor terminal | o valor, no fim do período explícito, de todos os fluxos seguintes: FCFF(n+1) ÷ (WACC − g) |
| Crescimento perpétuo (g) | crescimento constante depois do período explícito; abaixo do crescimento nominal da economia |
| Múltiplo de saída | alternativa para o valor terminal: EBITDA do último ano × um múltiplo |
| Valor da firma (EV) | valor de toda a empresa, antes de tirar a dívida líquida |
| Participação de não controladores | a parte das controladas que pertence a outros sócios; sai do valor das ações |
| Tabela de sensibilidade | o valor recalculado para várias taxas e crescimentos |
| DCF reverso | a conta de trás para a frente: que premissa faz o modelo dar o preço de hoje |
