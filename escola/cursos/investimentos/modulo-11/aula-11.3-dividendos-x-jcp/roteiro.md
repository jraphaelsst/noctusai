# Aula 11.3 — Dividendos × JCP

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 11 · Ações |
| Duração-alvo | ~9,3 min de narração (≈ 1.635 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno diferencia as duas formas de a empresa pagar o acionista: o **dividendo** (parte do lucro já tributado na empresa; isento para a pessoa física até a regra nova de 2026) e os **juros sobre capital próprio** (JCP: despesa dedutível para a empresa, com 17,5% de imposto retido na fonte para a pessoa física desde 01/01/2026, antes 15%); calcula o valor líquido de cada um; aplica a retenção de 10% da Lei 15.270/2025 sobre dividendos acima de R$ 50 mil no mês de uma mesma empresa, com a regra de transição; explica o dividendo mínimo obrigatório e o calendário (aprovação, data-com, ex, pagamento); acha os proventos na B3 e nas demonstrações; e refuta "JCP é isento como dividendo" e "dividendo é dinheiro de graça". |
| Pré-requisito | Aula 11.2 (classes e provento por classe, → aula 11.2 A2, A3); aula 10.3 (o lucro e o imposto da empresa, → aula 10.3 A4); usa a data-com e a ex-data (→ aula 6.6 §2, A3), o PL e os dividendos a pagar (→ aula 10.2 A5), a DFC (→ aula 10.4 A3) e a DMPL (→ aula 10.5 A2) |
| Fontes (internas, não narradas) | GRADE: "a escrever (regra de 2026 a confirmar, Lacuna L7)" · **Lei 9.249/1995**, https://www.planalto.gov.br/ccivil_03/leis/l9249.htm (lido 2026-12-15): art. 9º caput (a pessoa jurídica "poderá deduzir, para efeitos da apuração do lucro real, os juros pagos ou creditados"… "calculados sobre as contas do patrimônio líquido" e "limitados à variação, pro rata dia, da Taxa de Juros de Longo Prazo - TJLP"); § 1º (lucros ou reservas "em montante igual ou superior ao valor de duas vezes os juros"); § 2º, na redação da LC 224/2025 ("à alíquota de 17,5%"); § 3º, II ("tributação definitiva, no caso de beneficiário pessoa física"); § 7º (os juros podem ser imputados aos dividendos do art. 202 da Lei 6.404); art. 10 (lucros e dividendos sem imposto na fonte nem na base do beneficiário, com as remissões aos arts. 6º-A e 16-A da Lei 9.250 incluídas pela Lei 15.270; § 4º: 10% na remessa ao exterior) · **Lei Complementar 224, de 26/12/2025**, art. 8º e art. 14, III (efeitos a partir de 01/01/2026), https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp224.htm (lido 2026-12-15; a data de efeito do art. 8º é leitura nossa do art. 14, coerente com a B3, Ofício Circular 026/2025-VPE, e com a retenção de 17,5% nos JCP do Itaú de 2026) · **Lei 15.270, de 26/11/2025**, https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2025/lei/L15270.htm (lido 2026-12-15): art. 6º-A da Lei 9.250 (retenção de "10% (dez por cento)" quando os pagamentos de uma mesma PJ a uma mesma PF passam de "R$ 50.000,00 (cinquenta mil reais) em um mesmo mês"; sem deduções; recálculo sobre o total do mês; § 3º, I a III: fora da retenção os dividendos "relativos a resultados apurados até o ano-calendário de 2025", "cuja distribuição tenha sido aprovada até 31 de dezembro de 2025" e "exigíveis"… pagos "nos termos originalmente previstos no ato de aprovação"); art. 16-A (IRPFM para renda anual acima de R$ 600 mil, alíquota até 10% a partir de R$ 1,2 milhão); art. 8º (efeitos a partir de 01/01/2026) · **Receita Federal, Perguntas e Respostas IRPF 2026** (v1.00, 23/04/2026), https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/perguntas-e-respostas/dirpf/p-r-irpf-2026-v1-00-2026-04-23.pdf (lido 2026-12-15): perg. 276 (dividendos de lucros até 2025, aprovados até 31/12/2025, isentos; retenção de 10% acima de R$ 50 mil a partir de janeiro de 2026); perg. 320 (JCP "exclusivamente na fonte à alíquota de 15%": regra do ano-calendário 2025, que a declaração de 2026 cobre) · **Lei 6.404/1976**, arts. 202 (dividendo obrigatório: o do estatuto ou, se omisso, metade do lucro líquido ajustado; § 2º: não inferior a 25% quando a assembleia inclui a regra num estatuto omisso) e 205 (o dividendo vai a quem estiver inscrito como proprietário na data do ato de declaração), https://www.planalto.gov.br/ccivil_03/leis/l6404consol.htm (lido 2026-12-15) · **B3, dados das companhias** (API pública de empresas listadas, lido 2026-12-15): WEG, dividendos de R$ 0,41283167300 por ação aprovados em 19/12/2025, data-com 19/12/2025, pagamentos em 12/08/2026, 11/08/2027 e 16/08/2028; JCP de 2026 R$ 0,10012121200 (1º tri), R$ 0,10442424200 (2º tri), R$ 0,10721212100 (3º tri), pagamento em 10/03/2027; Itaú, JCP mensal de R$ 0,01818200000 por ação em 2026 (data-com no último dia útil de cada mês, pagamento no começo do mês seguinte ao próximo) · **Itaú Unibanco, fato relevante de 18/12/2025** (bonificação), via PR Newswire, https://www.prnewswire.com/br/comunicados-para-a-imprensa/itau-unibanco--fato-relevante--bonificacao-em-acoes-302646436.html (lido 2026-12-15): JCP mensal de R$ 0,01765 por ação (R$ 0,015 líquido) · **Itaú Unibanco, aviso de JCP aprovado em 26/02/2026**, https://www.prnewswire.com/br/comunicados-para-a-imprensa/pagamento-de-juros-sobre-o-capital-proprio-302699141.html (lido 2026-12-15): R$ 0,34888 bruto, R$ 0,287826 líquido, "com retenção de 17,5%" · DMPL da WEG de 2025 (dividendos de reservas de R$ 5,20 bi): aula 10.5 A2 · alíquota nominal de 34% da empresa: **[não verificado]** (como na aula 10.3 A4), usada só na comparação da A2 · comparação dividendo × JCP: **[análise]**, conta nossa · exemplos de pessoas (Ana, Bruno): **[exemplo]** |
| Caso real | Dois pagadores, duas formas. O Itaú paga JCP todo mês: R$ 0,01765 bruto em 2025 (R$ 0,015 líquido, com 15%); para 2026, a B3 registra R$ 0,018182 bruto, que, com os 17,5% novos, dá os mesmos R$ 0,015 líquidos. A WEG aprovou, em 19/12/2025, dividendos de R$ 0,41283 por ação em cada uma de três parcelas (agosto de 2026, 2027 e 2028), cerca de R$ 5,2 bilhões, de lucros guardados: aprovados antes de 31/12/2025, o tipo de pagamento que a regra de transição da Lei 15.270 deixa fora da retenção nova. Casos de estudo, nunca recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita do zero. Fecha a Lacuna L7 da GRADE para a parte de proventos (regra de 2026 conferida em Planalto e na Receita); o imposto da venda de ações fica na 11.8. Renda com dividendos como estratégia de carteira é só mencionada (→ 17.17); os modelos de dividendos (Gordon, Bazin) são do 12.5. Decisões aplicadas por recomendação (dono avalia): D2, D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um extrato com duas linhas do mesmo mês: "DIVIDENDO · WEGE3 · R$ 41,28" e "JUROS S/ CAPITAL · ITUB4 · R$ 15,00 (bruto R$ 18,18)". Um balão: "por que um veio inteiro e o outro com desconto?".

**NARRAÇÃO:**
No extrato, dinheiro de duas empresas. Um chegou inteiro. O outro chegou com imposto descontado. Os dois são a empresa pagando o sócio, mas por caminhos diferentes, com regras diferentes. E, em dois mil e vinte e seis, as regras mudaram.

### 2. O conceito: dois caminhos para o lucro chegar a você (≈ 2 min)

**TELA:** um cano que sai do lucro da empresa e se divide em dois. "DIVIDENDO: parte do lucro depois do imposto da empresa · para a pessoa física: sem imposto, até a regra nova de 2026". "JCP, juros sobre capital próprio: a empresa trata como despesa e paga menos imposto · para a pessoa física: 17,5% retidos na fonte, desde 01/01/2026 (antes, 15%)". Embaixo, a regra nova: "Lei 15.270/2025: dividendos de uma mesma empresa acima de R$ 50 mil no mês → 10% retidos". Rodapé: "Lei 9.249/1995, arts. 9º e 10 · LC 224/2025 · Lei 15.270/2025".

**NARRAÇÃO:**
A empresa tem duas formas de entregar dinheiro ao acionista.
A primeira é o **dividendo**: uma parte do lucro, que a empresa já pagou imposto para ter. Por isso, para a pessoa física, o dividendo é, em regra, isento. Desde janeiro de dois mil e vinte e seis, há uma exceção: se uma mesma empresa pagar a uma mesma pessoa mais de cinquenta mil reais de dividendos num mês, ela retém dez por cento.
A segunda são os **juros sobre capital próprio**, o JCP. A lei deixa a empresa remunerar o capital dos sócios como se fosse um juro, e tratar esse valor como despesa. Com isso, ela paga menos imposto sobre o lucro. Em troca, o acionista paga: a empresa retém o imposto na fonte, e para a pessoa física esse imposto é definitivo. Até dezembro de dois mil e vinte e cinco, eram quinze por cento. Desde janeiro de dois mil e vinte e seis, dezessete e meio.
Os dois são chamados de **proventos**. Os dois saem do caixa da empresa. A diferença está em quem paga o imposto, e quanto.

### 3. Exemplo real: Itaú e WEG (≈ 1 min 35 s)

**TELA:** dois painéis, "caso de estudo". "Itaú, JCP mensal por ação: 2025: R$ 0,01765 bruto − 15% = R$ 0,015 · 2026: R$ 0,018182 bruto − 17,5% = R$ 0,015". "WEG, dividendos aprovados em 19/12/2025: R$ 0,41283 por ação × 3 parcelas (ago/2026 · ago/2027 · ago/2028) ≈ R$ 5,2 bi no total, de lucros de anos anteriores · data-com 19/12/2025". Uma etiqueta no painel da WEG: "aprovado até 31/12/2025, de resultados até 2025, pago como aprovado → fora da retenção de 10% (regra de transição)". Rodapé: "B3, dados das companhias; Itaú, fato relevante 18/12/2025; Lei 15.270, art. 6º-A, § 3º".

**NARRAÇÃO:**
O Itaú paga JCP todo mês. Em dois mil e vinte e cinco, eram um vírgula sete seis cinco centavo bruto por ação; tirados os quinze por cento, um centavo e meio líquido. Para dois mil e vinte e seis, com a alíquota nova, a B3 registra um vírgula oito centavo bruto. Tirados dezessete e meio por cento, o líquido continua um centavo e meio. O banco aumentou o bruto para o acionista receber o mesmo.
A WEG fez outro movimento. Em dezenove de dezembro de dois mil e vinte e cinco, aprovou dividendos de quarenta e um centavos por ação em cada uma de três parcelas: agosto de dois mil e vinte e seis, de vinte e sete e de vinte e oito. Uns cinco bilhões e duzentos milhões de reais, de lucros guardados de anos anteriores. É a mesma linha que você viu na DMPL, na aula dez ponto cinco.
Por que dezembro? A lei nova deixa fora da retenção os dividendos de resultados até dois mil e vinte e cinco, aprovados até trinta e um de dezembro daquele ano, e pagos nos termos aprovados. Não sabemos os motivos da empresa; sabemos que a data cabe na regra.

### 4. O que você abre mão (≈ 30 s)

**TELA:** um gráfico de preço com um degrau para baixo na ex-data. "Dividendo e JCP saem do caixa da empresa → na ex-data, o preço da ação tende a cair perto do valor pago (aula 6.6 A3)". Ao lado: "JCP: 17,5% fica com o governo, sempre · dividendo: o que a empresa distribui não fica para crescer".

**NARRAÇÃO:**
Provento não é dinheiro novo. Sai do caixa da empresa, e no dia em que a ação passa a negociar sem o direito, o preço tende a cair perto do valor pago, como você viu nos fundos imobiliários. E o que a empresa distribui não fica nela para crescer. No JCP, ainda, uma parte fica com o governo.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "compare proventos sempre pelo líquido, por ação, e com o calendário de pagamento".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: ao comparar o que duas empresas pagam, use o valor líquido por ação e olhe quando o dinheiro de fato cai. Um real de JCP não é um real de dividendo.

### 6. Aprofundando (≈ 5 min 30 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · o dividendo obrigatório e de onde ele sai", "A2 · o JCP por dentro, e a conta dos dois caminhos", "A3 · as regras de 2026", "A4 · o calendário de um provento", "A5 · onde achar, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: dividendo sem imposto, com uma exceção nova; JCP com dezessete e meio por cento retidos. Agora, cinco partes: o dividendo mínimo que a lei exige, a conta que mostra por que as empresas usam JCP, as regras de dois mil e vinte e seis em detalhe, o calendário, e onde achar tudo isso.

#### A1 — O dividendo obrigatório e de onde ele sai

**TELA:** a regra do art. 202: "o estatuto fixa o dividendo mínimo · estatuto omisso: metade do lucro líquido ajustado · se a assembleia incluir a regra num estatuto omisso: no mínimo 25% do lucro ajustado". Ao lado: "o JCP pode contar como parte do dividendo obrigatório (Lei 9.249, art. 9º, § 7º)". Três setas para o módulo 10: "declarado e não pago → passivo, 'dividendos a pagar' (aula 10.2 A5)"; "pago no ano → caixa de financiamento (aula 10.4 A3)"; "lucro do ano e reservas distribuídas → DMPL (aula 10.5 A2)".

**NARRAÇÃO:**
A lei das S.A. não deixa o lucro ficar todo na empresa por vontade do controlador. Existe o **dividendo obrigatório**: o estatuto diz quanto do lucro, ajustado pelas regras da lei, tem de ir para os acionistas. Se o estatuto não diz nada, é metade. Cada estatuto fixa o seu percentual; o piso que a lei admite, em certas condições, é vinte e cinco por cento. Leia o da empresa.
E o JCP pode ser contado dentro desse mínimo. Muitas empresas pagam o obrigatório quase todo como juros sobre capital.
Você já sabe onde isso aparece nos números. O provento declarado e ainda não pago fica no passivo. O pago no ano sai no caixa de financiamento. E a DMPL mostra quanto veio do lucro do ano e quanto de reservas antigas, como os cinco bilhões e duzentos milhões da WEG.

#### A2 — O JCP por dentro, e a conta dos dois caminhos

**TELA:** os limites do JCP: "calculado sobre contas do patrimônio líquido · limitado à TJLP, pro rata · precisa de lucros ou reservas de pelo menos 2 vezes os juros". Depois, a conta, marcada "[análise]": "R$ 100 de lucro antes do imposto, para distribuir". "Caminho do dividendo: imposto da empresa ≈ 34% [não verificado; aula 10.3 A4] → R$ 66 de dividendo → sócio recebe R$ 66". "Caminho do JCP: R$ 100 de JCP é despesa, a empresa não paga imposto sobre ele → sócio paga 17,5% → recebe R$ 82,50". Embaixo: "por isso a empresa usa o JCP até o limite da lei".

**NARRAÇÃO:**
O JCP tem limites. É calculado sobre contas do patrimônio líquido, não pode passar da TJLP, uma taxa de juros oficial de longo prazo, e a empresa precisa ter lucros ou reservas de pelo menos duas vezes o valor dos juros.
Por que ela usa? Faça a conta com cem reais de lucro, antes do imposto, que a empresa quer entregar ao sócio.
Pelo caminho do dividendo, a empresa primeiro paga o imposto sobre o lucro. Usando a referência de trinta e quatro por cento da aula dez ponto três, sobram sessenta e seis. O sócio recebe sessenta e seis, sem imposto.
Pelo caminho do JCP, os cem são despesa: a empresa não paga imposto sobre eles. O sócio paga dezessete e meio por cento e recebe oitenta e dois e cinquenta.
Somando empresa e sócio, o JCP deixa mais dinheiro com o acionista. Por isso as empresas o usam até o limite. Com a alíquota subindo de quinze para dezessete e meio, a vantagem diminuiu, mas não sumiu nesta conta simples.

#### A3 — As regras de 2026

**TELA:** três blocos. "1 · Retenção de 10% (Lei 9.250, art. 6º-A): mesma empresa → mesma pessoa física → mais de R$ 50.000 no mês → 10% sobre o total do mês, sem deduções. [exemplo] Ana recebe R$ 80.000 da empresa X em março → retém R$ 8.000. Bruno recebe R$ 45.000 → nada." "2 · Transição: resultados até 2025 + aprovação até 31/12/2025 + pagamento nos termos aprovados → fora da retenção (§ 3º)". "3 · Imposto mínimo (IRPFM, art. 16-A): renda anual acima de R$ 600 mil; alíquota sobe até 10% a partir de R$ 1,2 milhão; dividendos entram na conta, com exceções". Um aviso: "o Perguntas e Respostas do IRPF de 2026 fala em JCP a 15%: ele trata o ano de 2025".

**NARRAÇÃO:**
Três regras novas, todas valendo desde primeiro de janeiro de dois mil e vinte e seis.
A primeira é a retenção. Se uma mesma empresa paga a uma mesma pessoa mais de cinquenta mil reais de dividendos num mês, retém dez por cento sobre o total do mês, não só sobre o que passa. A Ana recebe oitenta mil de uma empresa em março: oito mil retidos. O Bruno recebe quarenta e cinco mil: nada. Para chegar a cinquenta mil por mês de uma empresa só, é preciso uma posição grande; a maioria dos investidores pequenos não é atingida.
A segunda é a transição: o que já tinha sido aprovado até o fim de dois mil e vinte e cinco, de lucros até aquele ano, e é pago como aprovado, fica fora. É o caso da WEG.
A terceira é um imposto mínimo para quem tem renda anual acima de seiscentos mil reais, que leva os dividendos em conta. Como cada caso se acerta na declaração é assunto para um contador.
E um cuidado prático: documentos da Receita publicados em dois mil e vinte e seis ainda falam em JCP a quinze por cento, porque tratam do ano de dois mil e vinte e cinco. Sempre confira de que ano é a regra.

#### A4 — O calendário de um provento

**TELA:** uma linha do tempo do Itaú: "aprovação: 09/12/2025 (o programa de 2026) · data-com: último dia útil de cada mês (ex.: 30/01/2026) · pagamento: começo do mês seguinte ao próximo (02/03/2026)". Outra da WEG: "aprovação e data-com: 19/12/2025 · pagamentos: 12/08/2026, 11/08/2027, 16/08/2028". A regra: "recebe quem tem a ação no fim da data-com; no dia seguinte, a ação negocia 'ex' (aula 6.6 §2)". Rodapé: "Lei 6.404, art. 205; B3".

**NARRAÇÃO:**
Todo provento tem o mesmo calendário que você viu nos fundos imobiliários. A empresa **aprova** o pagamento. Define a **data-com**: recebe quem tiver a ação no fechamento daquele dia. No dia seguinte, a ação negocia **ex**, sem o direito. E, depois, vem o **pagamento**, que pode demorar.
No Itaú, a data-com do JCP mensal é o último dia útil de cada mês, e o pagamento cai no começo do mês seguinte ao próximo. Na WEG, a data-com foi o próprio dia da aprovação, e os pagamentos se espalham por três anos. Quem vendeu a ação em vinte e dois de dezembro de dois mil e vinte e cinco continua com o direito às três parcelas; quem comprou depois, não.

#### A5 — Onde achar, e as crenças erradas

**TELA:** três fontes. "B3, página da empresa: proventos em dinheiro (tipo, valor por ação, data-com, pagamento)". "Aviso aos acionistas ou fato relevante da empresa (consulta da CVM, aula 10.6 A2)". "Informe de rendimentos da corretora e área do investidor (aula 4.7 A3)". Depois, três frases que ganham ✗: "JCP é isento como dividendo" → "17,5% retidos, definitivo"; "dividendo é dinheiro de graça" → "sai do caixa; preço tende a cair na ex"; "dividendo é sempre isento" → "acima de R$ 50 mil/mês de uma empresa, 10% retidos desde 2026". Um rodapé: "montar uma carteira para renda com dividendos é estratégia: módulo 17 (17.17)".

**NARRAÇÃO:**
Onde achar. A página de cada empresa na B3 lista os proventos em dinheiro: o tipo, o valor por ação, a data-com e a de pagamento. O documento original é o aviso aos acionistas, que você encontra na consulta da CVM. E o que você de fato recebeu está no informe da corretora e na área do investidor.
E três crenças erradas.
"JCP é isento, como o dividendo." Não: dezessete e meio por cento retidos, e para a pessoa física o imposto é definitivo.
"Dividendo é dinheiro de graça." Sai do caixa da empresa, e o preço tende a cair na ex-data.
"Dividendo é sempre isento." Desde dois mil e vinte e seis, não acima de cinquenta mil reais por mês de uma mesma empresa.
Montar uma carteira para viver de dividendos é estratégia: fica para o módulo dezessete.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, o básico: a diferença entre os dois proventos. Depois, o aprofundamento: as contas e as regras de dois mil e vinte e seis, que é onde a IA mais erra.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Qual a diferença entre dividendos e juros sobre capital próprio para uma pessoa física no Brasil, e qual o imposto de cada um?" Marcas: "dividendo, em regra, isento ✓"; "JCP com 15% ✗ (era até 2025; desde 01/01/2026, 17,5%)"; "não cita a retenção de 10% acima de R$ 50 mil/mês ✗". Lista "confira": "1 · a data da regra"; "2 · JCP é definitivo para PF"; "3 · a regra nova dos dividendos".

**NARRAÇÃO:**
Faça a pergunta e confira três pontos. A alíquota do JCP: muitas IAs ainda respondem quinze por cento, a regra até dois mil e vinte e cinco. Se o imposto do JCP é definitivo para a pessoa física. E se ela menciona a retenção nova sobre dividendos. Se faltar, pergunte "e a partir de dois mil e vinte e seis?", e confira na fonte.

#### IA2 — aprofundando com a IA

**TELA:** três pedidos com "confira". "1 · JCP bruto de R$ 0,40 por ação, 2.000 ações, em 2026. Quanto recebo?" Confira: "800 × 0,825 = R$ 660 ✓; usou 15% (R$ 680) ✗". "2 · Recebi R$ 62.000 de dividendos de uma empresa num mês de 2026, de lucro de 2026. Quanto é retido?" Confira: "10% de 62.000 = R$ 6.200 ✓; 10% só do que passa (R$ 1.200) ✗". "3 · O mesmo valor, mas aprovado em novembro de 2025, de lucro de 2024, pago como aprovado?" Confira: "fora da retenção (transição) ✓".

**NARRAÇÃO:**
Três pedidos.
O primeiro, o JCP líquido. Oitocentos reais brutos, menos dezessete e meio por cento: seiscentos e sessenta. Se a IA chegar a seiscentos e oitenta, usou a alíquota velha.
O segundo, a retenção nova. O erro típico é aplicar os dez por cento só sobre o que passa de cinquenta mil. A lei manda reter sobre o total do mês: seis mil e duzentos.
O terceiro, a transição. Aprovado até dezembro de dois mil e vinte e cinco, de lucro até aquele ano, pago como aprovado: fica fora. A IA precisa checar as três condições, não só a data do pagamento.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: dividendo é lucro já tributado na empresa, isento para a pessoa física até cinquenta mil reais por mês de uma mesma empresa; o JCP é despesa para a empresa e paga dezessete e meio por cento na fonte, desde dois mil e vinte e seis. Compare sempre pelo líquido, por ação, e confira de que ano é a regra.
Na próxima aula, quem protege o minoritário: governança, Novo Mercado e tag along.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Em 2026, você tem 3.000 ações. A empresa paga R$ 0,50 por ação de JCP e outra paga R$ 0,50 por ação de dividendo. Quanto você recebe, líquido, de cada uma? *(→ §2, A2)*
2. Uma pessoa recebe, em agosto de 2026, R$ 120.000 de dividendos de uma empresa, de lucros de 2026. Quanto é retido? E se fossem R$ 120.000 divididos entre três empresas diferentes, R$ 40.000 de cada? *(→ A3)*
3. A data-com de um dividendo é 30/04. Você compra a ação em 02/05 e vende em 10/06, antes do pagamento, que cai em 20/06. Você recebe? *(→ A4)*

<details><summary>Respostas</summary>

1. JCP: 3.000 × 0,50 = 1.500 bruto − 17,5% = **R$ 1.237,50**. Dividendo: **R$ 1.500**, sem retenção (abaixo de R$ 50 mil no mês). (§2, A2)
2. Uma empresa, acima de R$ 50 mil no mês: 10% de 120.000 = **R$ 12.000**. Três empresas com R$ 40.000 cada: **nada** retido na fonte, porque a regra é por empresa pagadora (o imposto mínimo anual é outra conta). (A3)
3. **Não**: quem recebe é quem tinha a ação no fim da data-com (30/04); você comprou já "ex". (A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Escolha uma empresa (como caso de estudo) e, na página dela na B3, liste os proventos em dinheiro dos últimos 12 meses: tipo (dividendo ou JCP), valor por ação, data-com e pagamento (A5).
2. Calcule o valor líquido por ação de cada um, com a regra do ano do pagamento (§2, A3).
3. Ache no aviso aos acionistas de um dos pagamentos a data de aprovação e confira na DFC ou na DMPL do ano onde ele aparece (A1, A5).

## Frase-resumo

> **Dividendo é lucro já tributado na empresa, isento para a pessoa física até R$ 50 mil por mês de uma mesma empresa; o JCP é despesa para a empresa e paga 17,5% na fonte desde 2026. Compare pelo líquido, por ação, e confira de que ano é a regra.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Provento | nome geral do que a empresa paga ao acionista (dividendo, JCP) |
| Dividendo | parte do lucro distribuída ao acionista; para a PF, isento, salvo a retenção de 10% acima de R$ 50 mil/mês de uma mesma empresa (desde 2026) |
| Juros sobre capital próprio (JCP) | remuneração do capital do sócio tratada como despesa pela empresa; 17,5% retidos na fonte desde 01/01/2026, definitivo para a PF |
| TJLP | Taxa de Juros de Longo Prazo, oficial; o limite do JCP |
| Dividendo obrigatório | parte mínima do lucro ajustado que vai aos acionistas, pelo estatuto (omisso: metade) |
| Lei 15.270/2025 | lei que criou a retenção de 10% sobre dividendos acima de R$ 50 mil/mês e o imposto mínimo para renda alta, desde 2026 |
| Regra de transição | dividendos de resultados até 2025, aprovados até 31/12/2025 e pagos como aprovados, ficam fora da retenção |
| IRPFM | imposto mínimo da pessoa física para renda anual acima de R$ 600 mil |
| Data-com | último dia em que comprar a ação dá direito ao provento |
| Ex (ex-data) | o dia seguinte; a ação negocia sem o direito |
| Aviso aos acionistas | comunicado da empresa com o valor, as datas e o tipo do provento |
