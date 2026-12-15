# Aula 11.8 — O imposto de ações para a pessoa física

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 11 · Ações |
| Duração-alvo | ~7,7 min de narração (≈ 1.341 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno calcula o imposto sobre o ganho na venda de ações no mercado à vista pela pessoa física: apura o ganho do mês com o preço médio certo, aplica a isenção de vendas de até R$ 20 mil no mês (e sabe o que não entra nela: day trade, ETF), aplica 15% nas operações comuns e 20% no day trade, desconta o imposto retido na fonte ("dedo-duro"), compensa prejuízos (comum com comum, day trade com day trade), sabe o código e o prazo do DARF, e sabe o que vai para a declaração anual. Diz quando chamar um contador. |
| Pré-requisito | Aula 11.6 (preço médio depois de eventos, → aula 11.6 A1, A2); aula 6.10 (apuração mês a mês, cofrinho de prejuízo e day trade nos FIIs, → aula 6.10 A1, A3, A4); usa o preço médio (→ aula 4.6 A3), a nota de corretagem (→ aula 4.6 A2), o DARF e o dedo-duro (→ aula 6.9 A3), a liquidação em D+2 (→ aula 4.2 A3), os proventos (→ aula 11.3 §2) e o ETF sem isenção (→ aula 11.7 A5) |
| Fontes (internas, não narradas) | GRADE: "a escrever (com `06`; confirmar com contador)" · **Lei 11.033/2004**, https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2004/lei/l11033.htm (lido 2026-12-15): art. 2º (15% sobre ganhos em bolsa; 20% no day trade), § 1º (retenção de 0,005% sobre o valor da alienação), § 4º (dispensa de retenção de até R$ 1,00); art. 3º, I (isenção dos ganhos da pessoa física "em operações no mercado à vista de ações nas bolsas de valores… cujo valor das alienações realizadas em cada mês seja igual ou inferior a R$ 20.000,00"); a página marca alguns dispositivos com "Vide Medida Provisória nº 1.303, de 2025" e "Vigência encerrada" · **Receita Federal, Perguntas e Respostas IRPF 2026** (v1.00, 23/04/2026), https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/perguntas-e-respostas/dirpf/p-r-irpf-2026-v1-00-2026-04-23.pdf (lido 2026-12-15): perg. 704 (ganho líquido); 705 (day trade: operações iniciadas e encerradas no mesmo dia, com o mesmo ativo, na mesma instituição); 706 (15% nas operações comuns e 20% no day trade; retenção de 0,005%, dispensada se até R$ 1,00, que pode ser deduzida do imposto do mês ou dos meses seguintes); 707 (isenção para alienações de ações de até R$ 20.000,00 no mês; não se aplica a day trade, a cotas de fundos de índice de ações, a resgates de fundos de ações, ao exercício de opções e ao termo); 708 (custos de corretagem e emolumentos somam ao custo e reduzem o valor de venda); 709 (perdas compensáveis no mês e nos meses seguintes; day trade só com day trade; comum só com comum); 710; 711 (sem limite de prazo; o prejuízo deve constar do Demonstrativo de Renda Variável da declaração); 712 (day trade: retenção de 1%); 714 e 715 (o 1% retido abate do imposto do mês ou dos meses seguintes até dezembro; o saldo vai para a declaração); 716 e 717 (venda fora da bolsa: ganho de capital, regra própria); 719 e 720 (custo médio, somando as ações de todas as corretoras); 730 (DARF até o último dia útil do mês seguinte; código 6015); 731 (os ganhos não entram na base de cálculo da declaração anual); 745 (fato gerador na data do pregão, que conta para o limite de isenção; o prazo do DARF conta a partir do mês da liquidação) · calendário: 30/04/2027 é sexta-feira, conta nossa · exemplos de meses e carteiras: **[exemplo]**, contas nossas · **[não verificado]:** se a isenção dos R$ 20 mil se aplica a units (não narrado); se o prejuízo de um mês de vendas até R$ 20 mil pode ser guardado para compensar depois (não narrado: a aula manda perguntar ao contador); se prejuízo de ações compensa ganho de FII e vice-versa (não narrado: idem); alíquota da venda de cotas de ETF de ações (não narrada); códigos da declaração anual (não narrados); que o ganho isento vai para "rendimentos isentos" e as ações em 31/12 para "bens e direitos", pelo custo (narrado como prática da declaração; não achado no P&R aberto: conferir no programa do IRPF do ano antes de gravar) |
| Caso real | Sem empresa: um mês inventado, com as regras da Receita. Mês 1: vendas de R$ 18.000, lucro de R$ 3.000: isento. Mês 2: vendas de R$ 25.000, lucro de R$ 2.000: 15% = R$ 300, menos R$ 1,25 de dedo-duro = DARF de R$ 298,75, código 6015, até o último dia útil do mês seguinte ao da liquidação. Exemplo de método, não de carteira de ninguém. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita do zero, com base no `06` (tributação PF). Proventos (dividendos e JCP) estão na 11.3; aqui só onde vão na declaração. Planejar quando vender por causa do imposto é só mencionado, sem módulo apontado; pessoa física × holding fica na aula 6.10 A5. Decisões aplicadas por recomendação (dono avalia): D2, D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** dois meses lado a lado. "Mês 1: vendeu R$ 18.000 · lucro R$ 3.000 · imposto: R$ 0". "Mês 2: vendeu R$ 25.000 · lucro R$ 2.000 · imposto: R$ 298,75". Um balão: "lucrou menos e pagou mais?".

**NARRAÇÃO:**
Num mês, você lucra três mil reais vendendo ações e não paga nada. No outro, lucra dois mil e paga quase trezentos. Parece injusto? É a regra, e ela é bem precisa. Esta aula mostra a conta inteira, do preço médio ao DARF.

### 2. O conceito: o imposto é do mês, sobre o ganho (≈ 1 min 50 s)

**TELA:** uma escada de cinco degraus. "1 · ganho de cada venda = valor de venda − custos − preço médio × quantidade". "2 · some os ganhos e as perdas do mês (operações comuns de um lado, day trade do outro)". "3 · vendas de ações no mês até R$ 20 mil? ganho comum isento". "4 · se não: tire o prejuízo guardado · 15% comum · 20% day trade". "5 · tire o imposto retido na fonte → DARF 6015, até o último dia útil do mês seguinte". Rodapé: "Lei 11.033/2004 · Receita, Perguntas e Respostas IRPF 2026, pergs. 704 a 731".

**NARRAÇÃO:**
O imposto da venda de ações não é sobre o valor vendido. É sobre o **ganho**, e é apurado **mês a mês**, por você mesmo.
Cinco degraus. Primeiro, o ganho de cada venda: o valor de venda, menos os custos, menos o preço médio vezes a quantidade. Segundo, some ganhos e perdas do mês, separando as operações comuns do day trade, que é comprar e vender a mesma ação no mesmo dia.
Terceiro, a isenção: se o total das suas **vendas** de ações no mês, somando tudo, ficou em até vinte mil reais, o ganho das operações comuns é isento.
Quarto, se não ficou: tire o prejuízo que você tem guardado, e aplique quinze por cento nas operações comuns e vinte no day trade.
Quinto, desconte o imposto que a corretora já reteve e pague o resto num DARF, até o último dia útil do mês seguinte.
É o mesmo esqueleto que você viu nos fundos imobiliários, com duas diferenças grandes: a isenção e a alíquota.

### 3. Exemplo real: dois meses (≈ 1 min 35 s)

**TELA:** duas fichas, marcadas "[exemplo]". "Mês 1: vendas R$ 18.000 · ganho R$ 3.000 · vendas ≤ R$ 20 mil → isento · informar na declaração como rendimento isento". "Mês 2: vendas R$ 25.000 · ganho R$ 2.000 · vendas > R$ 20 mil → 15% × 2.000 = R$ 300,00 · dedo-duro: 0,005% × 25.000 = R$ 1,25 · DARF = R$ 298,75 · código 6015". Uma linha do tempo: "venda em 10/03/2027 → liquidação 12/03 → DARF até 30/04/2027 (último dia útil de abril)".

**NARRAÇÃO:**
No primeiro mês, você vendeu dezoito mil reais em ações e lucrou três mil. As vendas ficaram abaixo de vinte mil: o ganho é isento. Não há DARF; o ganho vai para a declaração anual como rendimento isento.
No segundo mês, vendeu vinte e cinco mil e lucrou dois mil. As vendas passaram de vinte mil: o ganho inteiro é tributado, não só o que passou. Quinze por cento de dois mil são trezentos reais.
A corretora já reteve cinco milésimos de por cento sobre o valor da venda: um real e vinte e cinco. É o **dedo-duro**, que avisa a Receita que você vendeu. Ele abate do imposto: DARF de duzentos e noventa e oito e setenta e cinco, código seis zero um cinco.
O prazo: venda no dia dez de março de dois mil e vinte e sete, liquidação dois dias úteis depois, ainda em março. O DARF vence no último dia útil de abril: trinta de abril.

### 4. O que você abre mão (≈ 30 s)

**TELA:** três avisos. "A isenção olha as VENDAS do mês, não o lucro". "Ela não vale para day trade, nem para ETF". "O controle é seu: preço médio, cofrinho de prejuízo, DARF".

**NARRAÇÃO:**
Três cuidados. A isenção olha o total vendido, não o lucro: um real a mais de venda e o ganho inteiro é tributado. Ela não vale para day trade nem para ETF. E ninguém faz a conta por você: o preço médio, o prejuízo guardado e o DARF são responsabilidade sua.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "feche o mês no dia 1º do mês seguinte: vendas, ganho, cofrinho, DARF".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: reserve o primeiro dia de cada mês para fechar o anterior. Total vendido, ganho, prejuízo guardado, DARF. Dez minutos por mês evitam uma tarde de dor de cabeça em abril.

### 6. Aprofundando (≈ 5 min 20 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · o preço médio certo", "A2 · a isenção por dentro", "A3 · o prejuízo e o cofrinho", "A4 · o day trade", "A5 · a declaração anual, o contador, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: ganho do mês, isenção, quinze por cento, DARF. Agora, cinco partes: o preço médio certo, a isenção por dentro, o prejuízo, o day trade, e a declaração anual.

#### A1 — O preço médio certo

**TELA:** um checklist do preço médio. "Soma as ações de todas as corretoras (Receita, pergs. 719 e 720)". "Custos da compra (corretagem, emolumentos) entram no custo; os da venda reduzem o valor de venda (perg. 708, aula 4.6 A2)". "Vender não muda o preço médio do que sobrou (aula 4.6 A4)". "Desdobramento e grupamento: custo total igual (aula 11.6 A1)". "Bonificação: soma o custo atribuído (aula 11.6 A2)". Um exemplo, "[exemplo]": "corretora A: 300 ações a R$ 20 · corretora B: 200 a R$ 25 → preço médio = (6.000 + 5.000) ÷ 500 = R$ 22,00".

**NARRAÇÃO:**
Todo o cálculo depende do preço médio, e ele erra fácil.
Primeiro: é um preço médio só, somando as ações de todas as corretoras. Trezentas ações a vinte reais numa, duzentas a vinte e cinco noutra: preço médio de vinte e dois, nas duas.
Segundo: os custos da compra entram no custo; os da venda reduzem o valor de venda. Estão na nota de corretagem.
Terceiro: vender não muda o preço médio do que sobrou.
E quarto: os eventos da aula passada. No desdobramento e no grupamento, o custo total fica igual. Na bonificação, você soma o custo atribuído pela empresa. Errar aqui é pagar imposto a mais, ou a menos.

#### A2 — A isenção por dentro

**TELA:** três regras. "1 · soma de TODAS as vendas de ações no mercado à vista no mês, em todas as corretoras: com lucro ou com prejuízo". "2 · conta a data do pregão, não a da liquidação (perg. 745)". "3 · não entram na isenção: day trade · cotas de ETF de ações · exercício de opções · termo (perg. 707)". Um caso, "[exemplo]": "vendas de R$ 12.000 com lucro + R$ 9.000 com prejuízo = R$ 21.000 → passou de R$ 20 mil → o ganho líquido do mês é tributado". Outro: "venda no pregão de 30/03 (liquida em 01/04) → conta em março para a isenção · o prazo do DARF conta a partir de abril (perg. 745)".

**NARRAÇÃO:**
A isenção tem três detalhes.
Primeiro: soma todas as vendas de ações do mês, em todas as corretoras, inclusive as que deram prejuízo. Doze mil com lucro e nove mil com prejuízo dão vinte e um mil de vendas: passou do limite.
Segundo: vale a data do pregão. Uma venda no dia trinta de março conta para março, mesmo que o dinheiro caia em abril. Só o prazo do DARF conta a partir do mês em que a venda liquidou.
Terceiro: o que não entra. Day trade, cotas de ETF de ações, exercício de opções e termo. Nesses, o ganho é tributado mesmo com vendas pequenas.
E um aviso honesto: há casos que esta aula não conferiu na regra, como units e o prejuízo de um mês isento. Para esses, pergunte ao contador.

#### A3 — O prejuízo e o cofrinho

**TELA:** uma planilha de três meses, "[exemplo]", operações comuns, vendas acima de R$ 20 mil em todos: "jan: −R$ 1.500 → cofrinho 1.500 · fev: +R$ 1.000 → cofrinho come tudo, imposto 0, cofrinho 500 · mar: +R$ 3.000 − 500 = base 2.500 → 15% = R$ 375". Três regras: "comum compensa comum · day trade compensa day trade (perg. 709)"; "sem limite de prazo (perg. 711)"; "o prejuízo tem de estar no Demonstrativo de Renda Variável da declaração". Um aviso: "FII tem apuração própria (aula 6.10 A1); misturar com ações: confirme com o contador".

**NARRAÇÃO:**
Prejuízo não se perde: vira um **cofrinho** que abate ganhos futuros, como nos fundos imobiliários.
Janeiro, prejuízo de mil e quinhentos: vai para o cofrinho. Fevereiro, ganho de mil: o cofrinho come tudo, não há imposto, sobram quinhentos guardados. Março, ganho de três mil: tira os quinhentos, base de dois mil e quinhentos, imposto de trezentos e setenta e cinco.
Três regras. O cofrinho das operações comuns só abate ganho de operações comuns; o do day trade, só de day trade. Não há prazo para usar. E o prejuízo tem de estar na declaração anual, no demonstrativo de renda variável, mês a mês; senão, não há como comprová-lo.

#### A4 — O day trade

**TELA:** uma ficha, "[exemplo]": "compra e venda da mesma ação, no mesmo dia, na mesma corretora (perg. 705)". "Ganho no dia R$ 800 · retenção na fonte de 1% sobre o ganho = R$ 8,00 (perg. 712)". "Imposto do mês: 20% × 800 = R$ 160 − 8 = DARF de R$ 152". Regras: "sem isenção · cofrinho próprio · o 1% retido abate até dezembro; depois, vai para a declaração (pergs. 714 e 715)". Um aviso: "a mesma armadilha dos FIIs (aula 6.10 A3)".

**NARRAÇÃO:**
Day trade é comprar e vender a mesma ação no mesmo dia, na mesma corretora. As regras mudam.
A alíquota é vinte por cento. Não há isenção, mesmo com vendas pequenas. O prejuízo vai para um cofrinho separado. E a retenção na fonte é outra: um por cento sobre o ganho.
Exemplo: oitocentos reais de ganho num dia. A corretora retém oito. No mês, o imposto é vinte por cento de oitocentos, cento e sessenta; menos os oito retidos, DARF de cento e cinquenta e dois.
E a armadilha é a mesma que você viu nos fundos imobiliários: quem compra de manhã e se arrepende à tarde fez day trade, mesmo sem querer.

#### A5 — A declaração anual, o contador, e as crenças erradas

**TELA:** o que vai para a declaração. "Ganhos tributados: já pagos no DARF; não entram na base do ajuste (perg. 731); vão para o Demonstrativo de Renda Variável, mês a mês". "Ganhos isentos (vendas até R$ 20 mil): rendimentos isentos". "Ações que você tem em 31/12: bens e direitos, pelo custo, não pelo preço de mercado". "Dividendos e JCP: como visto na aula 11.3". Um cartão: "chame um contador se: day trade frequente · prejuízos de vários tipos · units, opções, aluguel de ações · ações no exterior". Depois, três frases que ganham ✗: "ganhei menos de R$ 20 mil, estou isento" → "o limite é de VENDAS (§4)"; "a corretora já paga o imposto" → "ela só retém o dedo-duro; o DARF é seu (§3)"; "prejuízo antigo some" → "não tem prazo, se declarado (A3)".

**NARRAÇÃO:**
Na declaração anual, os ganhos que você já tributou no DARF não entram de novo no cálculo; vão para o demonstrativo de renda variável, mês a mês, junto com os prejuízos. Os ganhos isentos vão como rendimentos isentos. E as ações que você tem no fim do ano vão para bens e direitos, pelo custo, não pelo preço de mercado.
Quando chamar um contador? Day trade frequente, prejuízos de vários tipos, units, opções, ações no exterior. Planejar quando vender por causa do imposto é estratégia, de outros módulos.
E três crenças erradas.
"Lucrei menos de vinte mil, estou isento." O limite é de vendas, não de lucro.
"A corretora já paga o imposto." Ela só retém o dedo-duro; o DARF é seu.
"Prejuízo antigo some." Não tem prazo, se estiver declarado.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, o básico: as regras do imposto. Depois, o aprofundamento: um mês inteiro de contas, para conferir passo a passo.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Como funciona o imposto de renda na venda de ações para pessoa física no Brasil?" Marcas: "15% comum, 20% day trade ✓"; "isento se o lucro for até R$ 20 mil ✗ (é o total de vendas)"; "isenção vale para ETF ✗". Lista "confira": "1 · o limite é de vendas"; "2 · o que não entra na isenção"; "3 · DARF 6015, último dia útil do mês seguinte"; "4 · a regra é de que ano?".

**NARRAÇÃO:**
Faça a pergunta e confira quatro pontos. O limite de vinte mil é de vendas, não de lucro; esse é o erro mais comum, inclusive de IA. O que fica fora da isenção. O código e o prazo do DARF. E de que ano é a regra: impostos mudam, e a Receita publica um Perguntas e Respostas novo todo ano.

#### IA2 — aprofundando com a IA

**TELA:** o pedido, com uma tabela de um mês inventado: "Cofrinho de prejuízo comum: R$ 600. Vendas no mês: ação X R$ 14.000 (ganho R$ 2.400) e ação Y R$ 8.000 (perda R$ 400). Um day trade com ganho de R$ 500 (retidos R$ 5). Calcule o DARF." Confira, passo a passo: "vendas comuns 22.000 > 20.000 → sem isenção ✓"; "comum: 2.400 − 400 − 600 = 1.400 × 15% = R$ 210 − dedo-duro 1,10 = R$ 208,90 ✓"; "day trade: 500 × 20% = 100 − 5 = R$ 95 ✓"; "DARF total R$ 303,90 ✓"; "usou o cofrinho comum no day trade ✗".

**NARRAÇÃO:**
Um mês inteiro. Vendas comuns de vinte e dois mil: sem isenção. Ganho líquido comum: dois mil e quatrocentos, menos quatrocentos, menos o cofrinho de seiscentos, mil e quatrocentos. Quinze por cento: duzentos e dez, menos um real e dez de dedo-duro.
Day trade: quinhentos de ganho, vinte por cento, cem, menos os cinco retidos. DARF total: trezentos e três e noventa.
Confira passo a passo. O erro mais provável é a IA usar o cofrinho das operações comuns para abater o day trade. E, para o seu caso real, leve a conta ao contador.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o imposto é sobre o ganho do mês. Vendas de ações de até vinte mil no mês: ganho comum isento. Acima disso, quinze por cento; day trade, vinte, sempre. Tire o cofrinho certo e o imposto retido, pague o DARF seis zero um cinco até o fim do mês seguinte, e declare tudo.
Com isso, você fecha o módulo: sabe o que compra numa ação, como a empresa paga, como é governada e quanto o governo leva.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Num mês, você vendeu R$ 19.500 em ações com lucro de R$ 4.000. No mesmo mês, vendeu R$ 3.000 de cotas de um ETF de ações, com lucro de R$ 200. O que é isento? *(→ §2, A2)*
2. Você tem R$ 1.000 de prejuízo comum guardado. No mês, vendeu R$ 30.000 em ações com ganho de R$ 2.600. Qual o imposto, antes do dedo-duro? *(→ A3)*
3. Você comprou e vendeu a mesma ação no mesmo dia, com ganho de R$ 300, num mês em que vendeu só R$ 5.000. Há imposto? Quanto? *(→ A4)*

<details><summary>Respostas</summary>

1. As vendas de ações (R$ 19.500) ficaram até R$ 20 mil: o ganho de **R$ 4.000 é isento**. O ETF **não tem a isenção**: o ganho de R$ 200 é tributado. (§2, A2)
2. 2.600 − 1.000 = 1.600 × 15% = **R$ 240**. (A3)
3. **Sim**: day trade não tem isenção. 20% × 300 = R$ 60, menos o 1% retido (R$ 3) = **R$ 57**. (A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 25 min, fora do vídeo)

1. Monte uma planilha com as colunas do §2: mês, vendas comuns, ganho comum, isento?, cofrinho comum, base, 15%, dedo-duro, day trade, 20%, 1% retido, DARF (§2).
2. Preencha três meses inventados, com um mês isento, um com prejuízo e um com day trade (A2, A3, A4).
3. Para cada DARF, escreva o código e a data de vencimento a partir da data de liquidação (§3, A2). Sem valores reais seus.

## Frase-resumo

> **O imposto é sobre o ganho do mês. Vendas de ações até R$ 20 mil: ganho comum isento. Acima, 15%; day trade, 20%, sempre. Tire o cofrinho certo e o imposto retido, pague o DARF 6015 até o fim do mês seguinte e declare tudo.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Ganho líquido | valor de venda − custos − preço médio × quantidade, somado no mês |
| Isenção dos R$ 20 mil | ganho comum isento se as vendas de ações à vista no mês somarem até R$ 20 mil |
| Operação comum | compra e venda em dias diferentes; 15% sobre o ganho |
| Day trade | compra e venda do mesmo ativo no mesmo dia, na mesma corretora; 20%, sem isenção |
| Dedo-duro | retenção de 0,005% sobre o valor da venda comum (1% sobre o ganho no day trade); abate do DARF |
| Cofrinho (prejuízo a compensar) | prejuízo guardado para abater ganhos futuros do mesmo tipo, sem prazo |
| DARF 6015 | guia de pagamento do imposto sobre ganhos em bolsa, até o último dia útil do mês seguinte |
| Data do pregão × liquidação | a do pregão conta para a isenção; a da liquidação conta para o prazo do DARF |
| Demonstrativo de Renda Variável | parte da declaração anual onde vão ganhos, impostos pagos e prejuízos, mês a mês |
