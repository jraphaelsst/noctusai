# Aula 17.4 — Retorno de uma carteira

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 17 · Estratégias e composição de carteiras |
| Duração-alvo | ~9,9 min de narração (≈ 1.727 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno calcula o **retorno de uma carteira** como a média dos retornos **ponderada pelos pesos** do início do período (peso = valor do ativo ÷ valor total), na mão e na planilha (SOMARPRODUTO); explica por que os **pesos andam sozinhos** (o que sobe ganha peso) e por que, mês a mês, é preciso usar os pesos atualizados; **acumula** retornos mensais pelo produto e **anualiza** um retorno de 22 meses, sem somar meses; desconta a inflação; e separa o **retorno da carteira** (como uma cota, sem o efeito dos aportes) do **retorno do investidor** (o que o dinheiro dele fez, com aportes no meio), calculando os dois pelo método das cotas. |
| Pré-requisito | Aula 17.3 (as camadas → aula 17.3 §2, A1); aula 1.1 (juros compostos: acumular pelo produto → aula 1.1 A1, A4); usa a taxa real (→ aula 1.4 §2), a regra "líquido com líquido" (→ aula 3.10 A3), o retorno total de um índice (→ aula 11.7 A3), a cota de um fundo (→ aula 5.1 §2) e o retorno do fundo × retorno do investidor (→ aula 14.6 §3) |
| Fontes (internas, não narradas) | GRADE 17.4 ("calcular o retorno ponderado pelos pesos"; C-Pro I 4; "a escrever (v0 15.1)") · `08-trilha-do-curso.md` §1 (C-Pro I: "risco e carteiras 20% (Markowitz, CAPM, alocação, rebalanceamento)") · **CFA Institute, *Elements of an IPS for Individual Investors*, mai/2010**, https://rpc.cfainstitute.org/-/media/documents/article/position-paper/investment-policy-statement-individual-investors.pdf (lido 2026-12-16): 4a "Establish performance measurement and reporting accountabilities" · **carteira histórica do M17**: B3 COTAHIST 2025 e 2026 (fechamento do último pregão de cada mês: XFIX11, BOVA11), https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2025.ZIP e https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2026.ZIP; BCB/SGS 4391 (CDI mensal) e 433 (IPCA), https://api.bcb.gov.br/dados/serie/bcdata.sgs.4391/dados?formato=json&dataInicial=01/01/2025&dataFinal=31/12/2026 (lidos 2026-12-16). Dez/2025–nov/2026: CDI +14,14%, XFIX11 +0,62%, BOVA11 +12,91%, IPCA +4,82%; fev/2025: CDI +0,99%, XFIX11 +2,88%, BOVA11 −2,43% · **carteira C1** (50% CDI · 30% XFIX11 · 20% BOVA11): 12 meses → R$ 109.838 (+9,84%), pesos finais 52,0/27,5/20,6; 22 meses → +29,09% rebalanceada todo mês, +28,73% sem rebalancear, 14,94% ao ano · aporte no BOVA11 antes de out/2026 (retorno do investidor +19,3% × da cota +43,1%) · tudo **[análise]**, conta nossa (retorno de preço do ETF; CDI bruto) · Da prática: **[análise]** |
| Caso real | **A carteira C1 em 12 meses (dez/2025–nov/2026).** R$ 100 mil divididos em 50% CDI, 30% ETF do IFIX e 20% ETF do Ibovespa viraram R$ 109.838: +9,84%, que é a média dos retornos (14,14%, 0,62% e 12,91%) **ponderada** pelos pesos; a média simples daria 9,22%. No fim, os pesos já eram 52,0/27,5/20,6. E um aporte feito no fim de setembro de 2026 no ETF do Ibovespa, logo antes do mês de −10%, fez o investidor ganhar 19,3% enquanto a cota ganhou 43,1%. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-16): primeira versão (era a v0 15.1; GRADE: "a escrever"). Abre o bloco B (a matemática da carteira). **Promessa cumprida:** aula 14.6 §3 (retorno do fundo × retorno do investidor, como medir na própria carteira) → A4. Voltar aos pesos-alvo (rebalancear) só é mencionado: tem aula própria no bloco D. **Decisões aplicadas por recomendação (dono avalia):** GRADE D6, D7; plano do M17: carteira de referência C1. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um extrato com três linhas: "CDI +14,14%", "ETF do IFIX +0,62%", "ETF do Ibovespa +12,91%". Embaixo, uma pergunta em branco: "e a carteira?". Ao lado, alguém soma e divide por três: "9,22%?", com um ponto de interrogação vermelho.

**NARRAÇÃO:**
Três investimentos, três retornos no ano. Quanto rendeu a carteira?
O primeiro impulso é somar e dividir por três: nove vírgula vinte e dois por cento. Está errado, a não ser que você tenha posto o mesmo dinheiro em cada um. Nesta aula, a conta certa do retorno de uma carteira, e dois cuidados que quase todo extrato esconde.

### 2. O conceito: a média ponderada pelos pesos (≈ 1 min 40 s)

**TELA:** a fórmula grande: "retorno da carteira = peso₁ × retorno₁ + peso₂ × retorno₂ + … ". Embaixo, "peso = valor do ativo no início ÷ valor total no início · os pesos somam 100%". Um exemplo [exemplo]: "R$ 6.000 em A (+10%) e R$ 4.000 em B (+20%) → pesos 60% e 40% → 0,6 × 10% + 0,4 × 20% = 14% · conferência: 6.600 + 4.800 = 11.400 → +14% ✓". Ao lado, riscada: "média simples (10 + 20) ÷ 2 = 15% ✗".

**NARRAÇÃO:**
O retorno de uma carteira é a média dos retornos de cada investimento, mas uma média **ponderada**: cada retorno pesa tanto quanto o dinheiro que estava nele.
O **peso** de um investimento é o valor dele no começo do período dividido pelo valor total da carteira. Os pesos somam cem por cento.
Um exemplo simples. Seis mil reais num investimento que rendeu dez por cento, e quatro mil noutro que rendeu vinte. Os pesos são sessenta e quarenta por cento. A conta: zero vírgula seis vezes dez, mais zero vírgula quatro vezes vinte: catorze por cento.
Confira com o dinheiro: seis mil viraram seis mil e seiscentos; quatro mil viraram quatro mil e oitocentos. Total, onze mil e quatrocentos: catorze por cento sobre dez mil. Bate.
A média simples daria quinze, porque daria ao investimento menor o mesmo peso do maior. É a conta da carteira de quem pôs a mesma quantia em cada um, e quase ninguém faz isso.
Repare que a ideia é a mesma de uma cota de fundo, da aula cinco um: o que importa é o valor do conjunto, não a média dos pedaços.

### 3. Exemplo real: a carteira C1 em 12 meses (≈ 1 min 35 s)

**TELA:** uma planilha "carteira C1 · 30/11/2025 → 30/11/2026 · R$ 100.000 [exemplo de valor; retornos reais]". Colunas: "ativo · valor inicial · peso · retorno 12m · valor final". "CDI · 50.000 · 50% · +14,14% · 57.071". "XFIX11 (ETF do IFIX) · 30.000 · 30% · +0,62% · 30.185". "BOVA11 (ETF do Ibovespa) · 20.000 · 20% · +12,91% · 22.582". "Total · 100.000 · 100% · **+9,84%** · 109.838". Embaixo: "0,5 × 14,14 + 0,3 × 0,62 + 0,2 × 12,91 = 7,07 + 0,19 + 2,58 = 9,84% ✓ · média simples: 9,22% ✗". E a coluna "peso no fim": "52,0% · 27,5% · 20,6%". Rodapé: "B3, COTAHIST; BCB/SGS 4391 · retorno de preço da cota; CDI bruto, antes do IR · conta nossa [análise] · caso de estudo, não recomendação".

**NARRAÇÃO:**
Agora com números reais. Esta é a carteira de referência do módulo, que vamos chamar de C um: metade no CDI, trinta por cento no ETF do IFIX e vinte por cento no ETF do Ibovespa. Cem mil reais no fim de novembro de 2025.
Em doze meses, o CDI rendeu catorze vírgula catorze por cento; o ETF do IFIX, só zero vírgula sessenta e dois, num ano ruim para os fundos imobiliários; e o ETF do Ibovespa, doze vírgula nove.
A conta: metade de catorze vírgula catorze, mais trinta por cento de zero vírgula seis dois, mais vinte por cento de doze vírgula nove um. Sete vírgula zero sete, mais zero vírgula um nove, mais dois vírgula cinco oito: **nove vírgula oitenta e quatro por cento**. No dinheiro, cento e nove mil oitocentos e trinta e oito reais. Bate.
E a média simples daria nove vírgula vinte e dois.
Agora olhe a última coluna. A carteira começou com cinquenta, trinta e vinte. Terminou com cinquenta e dois, vinte e sete e meio, e vinte e pouco. Ninguém mexeu em nada. Os pesos andaram sozinhos.

### 4. O que você abre mão (≈ 25 s)

**TELA:** uma balança. "Olhar o retorno da carteira inteira: um número só, que esconde quem puxou para cima e quem puxou para baixo" × "olhar ativo por ativo: vê cada um, e perde de vista o que importa, o conjunto".

**NARRAÇÃO:**
O que você abre mão. Um número só para a carteira inteira esconde quem puxou para cima e quem puxou para baixo. Olhar ativo por ativo mostra cada um, e faz esquecer que a finalidade é da carteira, não de cada pedaço. Você precisa dos dois, nessa ordem: primeiro o conjunto, depois as partes.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "anote o valor de cada ativo no último dia útil de cada mês, sempre no mesmo dia, antes de qualquer aporte".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: anote o valor de cada investimento no último dia útil de cada mês, sempre no mesmo dia, e antes de qualquer aporte. Sem essa foto mensal, nenhuma das contas desta aula fica de pé.

### 6. Aprofundando (≈ 6 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · a conta ponderada, passo a passo", "A2 · os pesos andam sozinhos", "A3 · do mês ao ano: acumular e anualizar", "A4 · retorno da carteira × retorno do investidor", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: a média ponderada pelos pesos. Agora, cinco partes: a conta na mão e na planilha, os pesos que andam, como juntar meses, o efeito dos aportes, e as crenças erradas.

#### A1 — A conta ponderada, passo a passo

**TELA:** quatro passos. "1 · Valor de cada ativo no início do período (a foto do último dia útil)". "2 · Peso = valor ÷ total; confira: soma = 100%". "3 · Retorno de cada ativo no período: valor final ÷ valor inicial − 1 (com os proventos recebidos, se houver: aula 11.7 A3)". "4 · Some peso × retorno". Um mês real da C1, fevereiro de 2025: "0,5 × 0,99% + 0,3 × 2,88% + 0,2 × (−2,43%) = 0,495 + 0,864 − 0,486 = **0,87%**". A planilha: "pesos em B2:B4, retornos em C2:C4 → =SOMARPRODUTO(B2:B4;C2:C4)". Rodapé: "SUMPRODUCT em inglês".

**NARRAÇÃO:**
O passo a passo tem quatro etapas.
Um: o valor de cada investimento no início do período, a foto do último dia útil.
Dois: o peso de cada um, valor dividido pelo total. Confira que a soma dá cem por cento.
Três: o retorno de cada um no período: valor final dividido pelo inicial, menos um. Se o investimento pagou proventos, some o que você recebeu ao valor final, como a aula onze sete ensinou para os índices. Senão, um fundo imobiliário vai parecer pior do que foi.
Quatro: multiplique cada peso pelo seu retorno e some.
Um mês real da C um, fevereiro de 2025: CDI zero vírgula noventa e nove, ETF do IFIX dois vírgula oito oito, ETF do Ibovespa menos dois vírgula quatro três. A conta dá zero vírgula oitenta e sete por cento no mês. Repare que o retorno negativo entra com o sinal: ele puxa a carteira para baixo na medida do seu peso.
Na planilha, uma função faz tudo: SOMARPRODUTO, com a coluna dos pesos e a coluna dos retornos.

#### A2 — Os pesos andam sozinhos

**TELA:** um gráfico de áreas empilhadas, a C1 sem nenhum ajuste, de jan/2025 a nov/2026: "50/30/20 no início → dez/2025: 47,4/31,1/21,5 → jan/2026: 46,1/30,6/23,3 → out/2026: 50,2/28,5/21,3 → nov/2026: 49,6/28,2/22,2". Uma regra: "peso novo = peso antigo × (1 + retorno do ativo) ÷ (1 + retorno da carteira)". Exemplo: "BOVA11 em jan/2026: subiu 12,78% → ganhou ~1,8 ponto de peso num mês". Rodapé: "conta nossa [análise] · voltar aos pesos-alvo é o rebalanceamento, assunto do fim do módulo".

**NARRAÇÃO:**
Por que os pesos mudam se você não mexe em nada? Porque o que sobe ganha peso, e o que cai perde.
A regra é esta: o peso novo é o peso antigo vezes um mais o retorno do ativo, dividido por um mais o retorno da carteira. Se o ativo rendeu mais que a carteira, o peso dele cresce.
Veja a C um ao longo de vinte e dois meses, sem nenhum ajuste. Em dezembro de 2025, depois de um ano bom para os fundos imobiliários, o ETF do IFIX já pesava trinta e um por cento, e o CDI tinha caído para quarenta e sete. Em janeiro de 2026, o ETF do Ibovespa subiu quase treze por cento num mês e ganhou quase dois pontos de peso. Depois, outubro devolveu parte disso.
Duas consequências. A primeira é de conta: para calcular o retorno de cada mês, use os pesos do início **daquele** mês, não os do início do ano. A segunda é de estratégia: a carteira que você escolheu vai virando outra, sozinha. Trazer os pesos de volta ao que você decidiu tem nome, rebalanceamento, e uma aula própria no fim do módulo.

#### A3 — Do mês ao ano: acumular e anualizar

**TELA:** três contas. "Acumular (aula 1.1 A1): (1 + r₁) × (1 + r₂) × … − 1 · na planilha: =PRODUTO(1+C2:C23)−1 · C1 em 22 meses: +29,09% (pesos refeitos todo mês) · +28,73% (sem mexer)". "Anualizar: (1 + acumulado)^(12 ÷ meses) − 1 = 1,2909^(12/22) − 1 = **14,94% ao ano**". "Descontar a inflação (aula 1.4 §2): 1,2909 ÷ 1,0875 − 1 = **18,70%** real em 22 meses". Riscado: "somar os 22 meses: 25,89% ✗ · 29,09 ÷ 22 × 12 = 15,87% ao ano ✗". Um alerta: "CDI bruto × fundos isentos: para comparar, líquido com líquido (aula 3.10 A3)".

**NARRAÇÃO:**
Um retorno de um mês serve pouco. Como juntar vários?
**Acumular** é multiplicar, como juros compostos na aula um um: um mais o retorno do primeiro mês, vezes um mais o do segundo, e assim por diante, menos um. Na planilha, a função PRODUTO faz isso. A C um, nos vinte e dois meses, acumulou vinte e nove vírgula zero nove por cento com os pesos refeitos todo mês, e vinte e oito vírgula setenta e três sem mexer.
**Anualizar** é perguntar: que taxa por ano, composta, dá esse acumulado? Eleve um mais o acumulado a doze dividido pelo número de meses, e tire um. Um vírgula dois nove zero nove elevado a doze vinte e dois avos, menos um: **catorze vírgula noventa e quatro por cento ao ano**.
E, como sempre, desconte a inflação pela divisão da aula um quatro: dezoito vírgula sete por cento real nos vinte e dois meses.
Dois erros a evitar, com os números da C um. Somar os vinte e dois retornos mensais dá vinte e cinco vírgula nove por cento, três pontos a menos que o acumulado de verdade: a soma esquece que o ganho de cada mês também rende nos meses seguintes. E fazer regra de três, vinte e nove vírgula zero nove dividido por vinte e dois, vezes doze, dá quinze vírgula oito sete ao ano, quase um ponto acima dos catorze vírgula noventa e quatro. Os dois erros esquecem a mesma coisa: os juros rendem juros.
E um cuidado de comparação: nesta carteira, o CDI está bruto, antes do imposto, e os fundos imobiliários são isentos para a pessoa física. Para comparar com outra coisa, líquido com líquido, como na aula três dez.

#### A4 — Retorno da carteira × retorno do investidor

**TELA:** um caso [valores de exemplo, retornos reais do BOVA11]. "31/01/2025: R$ 10.000 no ETF do Ibovespa · 30/09/2026: + R$ 10.000 de aporte · 30/11/2026: R$ 23.866". "Ganho do investidor: 23.866 − 20.000 = R$ 3.866 → **+19,3%** sobre o que pôs". "Retorno da cota no período: **+43,1%**". Embaixo, o método das cotas, em três linhas: "início: 10.000 cotas a R$ 1,00" · "30/09/2026: valor R$ 14.966 → cota R$ 1,4966; o aporte compra 10.000 ÷ 1,4966 = 6.682 cotas novas → 16.682 cotas" · "30/11/2026: R$ 23.866 ÷ 16.682 = cota R$ 1,4307 → **+43,1%** ✓". Rodapé: "o mesmo efeito do estudo da Morningstar (aula 14.6 §3) · conta nossa [análise]".

**NARRAÇÃO:**
Quando você faz aportes no meio do caminho, há dois retornos diferentes, e confundir os dois engana.
Um caso, com retornos reais e valores de exemplo. Dez mil reais no ETF do Ibovespa no fim de janeiro de 2025. No fim de setembro de 2026, depois de quase cinquenta por cento de alta, mais dez mil de aporte. Aí veio outubro, com menos dez por cento. No fim de novembro, o total era vinte e três mil oitocentos e sessenta e seis.
O **retorno do investidor**, o que o dinheiro dele fez, foi de uns dezenove por cento sobre os vinte mil que ele pôs. O **retorno da carteira**, como se fosse uma cota, foi de quarenta e três. A diferença não é do ETF: é do momento do aporte, feito logo antes da queda. É o mesmo efeito do estudo da Morningstar que você viu na aula catorze seis.
Como medir o retorno da carteira, sem o efeito dos aportes? Faça como um fundo: use **cotas**. No começo, diga que tem dez mil cotas a um real. A cada aporte, calcule quanto vale a cota naquele dia e compre cotas novas com o aporte. No fim, divida o valor pelo total de cotas. Aqui, a cota terminou a um vírgula quatro três: mais quarenta e três por cento. Bate com o ETF.
O retorno da cota julga a carteira. O retorno do investidor julga as suas decisões de quando pôr e tirar dinheiro. Os dois servem; só não podem trocar de nome.

#### A5 — As crenças erradas

**TELA:** quatro frases que ganham ✗. "'O retorno da carteira é a média dos retornos'". "'Somando os meses, tenho o retorno do ano'". "'O meu saldo subiu R$ 5 mil, então rendi R$ 5 mil'". "'Se eu não mexer, a carteira continua 50/30/20'". Ao lado: "ponderada: 9,84% × 9,22%"; "acumular é multiplicar (A3)"; "aportes não são rendimento (A4)"; "os pesos andam (A2)".

**NARRAÇÃO:**
Quatro crenças erradas.
"O retorno da carteira é a média dos retornos." Só se o dinheiro estiver igualmente dividido. Na C um, a média simples dava nove vírgula vinte e dois; o certo era nove vírgula oitenta e quatro.
"Somando os meses, tenho o retorno do ano." Acumular é multiplicar.
"O meu saldo subiu cinco mil reais, então rendi cinco mil." Se três mil foram aportes, você rendeu dois. Aporte é dinheiro seu entrando, não rendimento.
"Se eu não mexer, a carteira continua cinquenta, trinta, vinte." Ela anda sozinha, para o lado do que subiu.

### 7. Com a IA (≈ 1 min 20 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, a conta de um período. Depois, uma carteira com aportes.

#### IA1 — o básico com a IA

**TELA:** o pedido: "[tabela: ativo, valor no início, valor no fim] Calcule o peso de cada ativo e o retorno da carteira pela média ponderada. Confira com a soma dos valores". Confira: "pesos pelo valor do início, somando 100% ✓"; "retorno conferido com valor final ÷ inicial ✓"; "usou os pesos do fim ✗ (A1)"; "fez a média simples ✗ (§2)".

**NARRAÇÃO:**
Dê à IA o valor de cada investimento no início e no fim, e peça os pesos e o retorno ponderado, conferido com a soma dos valores. Dois erros típicos: usar os pesos do fim do período, e cair na média simples.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "[tabela mensal: valor da carteira no último dia útil, aportes do mês com a data] Calcule o retorno da carteira pelo método das cotas e o retorno do investidor sobre o total aportado. Acumule e anualize. Explique a diferença". Confira: "cota recalculada antes de cada aporte ✓"; "anualizou com (1 + r)^(12/n) − 1 ✓"; "tratou o aporte como rendimento ✗ (A4)"; "anualizou multiplicando a média mensal por 12 ✗ (A3)".

**NARRAÇÃO:**
No aprofundamento, dê a série mensal com os aportes e as datas, e peça os dois retornos: o da cota e o do investidor, acumulados e anualizados. Dois erros para pegar: contar o aporte como rendimento, e anualizar multiplicando a média do mês por doze.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: correlação — por que diversificar reduz o risco".

**NARRAÇÃO:**
Resumindo: o retorno da carteira é a média dos retornos ponderada pelos pesos do início do período; os pesos andam sozinhos, os meses se acumulam multiplicando, e os aportes se separam pelo método das cotas.
O retorno, porém, é metade da história. Na próxima aula, o risco de uma carteira, e por que ele não é a média dos riscos.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Uma carteira tem R$ 70 mil em renda fixa (+11%), R$ 20 mil em FII (−4%) e R$ 10 mil em ações (+25%). Qual o retorno da carteira, e quais os pesos no fim? *(→ §2, A1, A2)*
2. Três meses de retorno: +2%, −3% e +1,5%. Qual o acumulado? E quanto isso dá ao ano? *(→ A3)*
3. Você tinha R$ 50 mil, aportou R$ 10 mil no meio do ano e terminou com R$ 63 mil. Quanto você rendeu em reais? Por que não dá para dizer o retorno da cota só com esses números? *(→ A4)*

<details><summary>Respostas</summary>

1. Pesos 70/20/10. Retorno: 0,7 × 11 + 0,2 × (−4) + 0,1 × 25 = 7,7 − 0,8 + 2,5 = **9,4%** (R$ 109.400). Valores finais: 77.700 · 19.200 · 12.500 → pesos ≈ **71,0% · 17,6% · 11,4%**. (§2, A1, A2)
2. 1,02 × 0,97 × 1,015 − 1 ≈ **0,42%** em três meses; ao ano: 1,0042^(12/3) − 1 ≈ **1,7%**. (A3)
3. Rendeu 63 − 50 − 10 = **R$ 3 mil**. O retorno da cota depende do valor da carteira no dia do aporte: é preciso saber quanto valia a carteira naquele dia para calcular a cota e as cotas novas. (A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 40 min, fora do vídeo) — o exercício do módulo, parte 4

1. Numa planilha, faça uma linha por mês, com o valor de cada investimento seu no último dia útil, antes de qualquer aporte (§5). Se ainda não tem carteira, refaça a C1 com os preços de fechamento do arquivo da B3 (aula 4.5 A3) e o CDI do SGS (aula 2.7 A5).
2. Calcule os pesos e o retorno ponderado de cada mês com SOMARPRODUTO (A1).
3. Acumule os meses com PRODUTO e anualize (A3). Desconte a inflação do período (aula 1.4 §2).
4. Se houve aportes, calcule a cota mês a mês e compare o retorno da cota com o seu ganho em reais (A4). Seus valores ficam com você.

## Frase-resumo

> **O retorno da carteira é a média dos retornos ponderada pelos pesos do início do período. Os pesos andam sozinhos, os meses se acumulam multiplicando, e o efeito dos aportes se separa pelo método das cotas.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Peso | valor de um investimento no início do período ÷ valor total da carteira |
| Retorno da carteira | média dos retornos ponderada pelos pesos (SOMARPRODUTO) |
| Média ponderada | média em que cada número conta na proporção do seu peso |
| Deriva dos pesos | o que sobe ganha peso e o que cai perde, sem ninguém mexer |
| Acumular | multiplicar (1 + retorno) de cada período e tirar 1 |
| Anualizar | (1 + acumulado)^(12 ÷ meses) − 1: a taxa anual composta equivalente |
| Método das cotas | medir a carteira como um fundo: aportes compram cotas pelo valor do dia |
| Retorno do investidor | o que o dinheiro da pessoa fez, com o efeito do momento dos aportes e saques |
