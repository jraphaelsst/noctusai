# Aula 4.6 — Custos e preço médio

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 4 · Como o mercado funciona |
| Duração-alvo | ~9,3 min de narração (≈ 1629 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno lista os custos de uma operação de bolsa (corretagem, tarifas da B3, custódia, spread), calcula as tarifas da B3 sobre uma compra (0,030% para o investidor comum, em 2026), lê uma nota de corretagem, calcula o preço médio de compra somando os custos, sabe que vender não muda o preço médio do que fica e que os custos da venda reduzem o valor recebido, e calcula o resultado de uma venda (o imposto sobre ele fica para os módulos de cada ativo). |
| Pré-requisito | Aula 4.4 (ordem executada e preço médio da execução, → aula 4.4 A1, A2); usa o spread (→ aula 4.3 A3) e a custódia (→ aula 4.2 A2) |
| Fontes (internas, não narradas) | Caderno `M6-fii-o-que-e.md` §7, item "Custos" ("corretagem (muitas corretoras cobram zero) e taxas da B3; os dois entram no preço médio") e §4, parte geral do preço médio ("o custo da cota é a média das suas compras, somando corretagem e taxas da compra; as taxas da venda reduzem o valor de venda"; "lucro = (valor de venda − custos da venda) − (preço médio × cotas vendidas)"; exemplo: 200 cotas a R$ 10,00 + R$ 4 de custos = R$ 2.004; venda a R$ 11,00 com R$ 4 de custos = R$ 2.196; lucro R$ 192). O IR de 20%, o DARF 6015, o "dedo-duro" e a armadilha do day trade do mesmo §4 vão para 6.9 (GRADE: "§4 Imposto para PF → 6.9 (preço médio, parte geral → 4.6)") · `06-tributacao-pf.md` §1: preço médio = "média ponderada das compras; corretagem e emolumentos somam ao custo e reduzem a venda; vender não muda o preço médio do que fica; proventos isentos não mexem no custo" (Receita, *Perguntas e Respostas IRPF 2026*, perg. 708; IN RFB 1.585/2015, art. 58) · **CVM, *Guia CVM Como funciona a bolsa*, 1ª ed., out/2020**, https://www.gov.br/investidor/pt-br/educacional/publicacoes-educacionais/guias/guia-cvm-como-funciona-a-bolsa.pdf (lido 2026-12-15): custos: "taxa de corretagem, a taxa de custódia, os emolumentos e a taxa de liquidação"; corretagem "livremente pactuada", "valor fixo por operação… percentual… ou… mista", pode variar por canal e pacote; custódia cobrada dos intermediários, que podem "repassar ou não"; a bolsa publica a tabela de taxas; **nota de corretagem** com "data, o código e a descrição do ativo, a quantidade e o preço negociado, as taxas e o mercado"; "o investidor deve sempre conferir a nota de corretagem e o extrato" · **B3, "Tarifação aplicável a… renda variável" (ações, ETFs, BDRs, cotas de FII)**, https://www.b3.com.br/pt_br/produtos-e-servicos/tarifas/listados-a-vista-e-derivativos/renda-variavel/ (lido 2026-12-15): operações que não são day trade, ADTV mensal de 0 a R$ 3 milhões: negociação 0,00500% + CCP 0,02240% + TTA 0,0026% = **0,0300%**; acima de R$ 3 milhões, 0,0225%; leilões de abertura e fechamento, negociação de 0,007%; day trade, faixa inicial 0,0230%; cobrada de comprador e vendedor sobre o valor financeiro; a página não traz data de vigência (conferir antes de gravar) · exemplos de nota e de preço médio: **[exemplo]**, números inventados, contas nossas |
| Caso real | A tabela de tarifas da B3 para ações e fundos listados, lida em 15/12/2026: 0,030% sobre o valor de cada compra ou venda para quem negocia até R$ 3 milhões por dia em média no mês, ou seja, R$ 0,30 a cada R$ 1.000. Ao lado, o exemplo do caderno: 200 cotas a R$ 10,00 com R$ 4 de custos custam R$ 2.004, preço médio de R$ 10,02. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Traz do caderno M6 o item "Custos" do §7 e a parte geral do preço médio do §4 (fórmula, exemplo de R$ 2.004 e R$ 2.196, lucro de R$ 192). O imposto sobre o lucro fica fora (FII: 6.9; ações: módulo 11), como manda a GRADE. Formato novo do roteiro (dono, 2026-12-15). Decisões aplicadas por recomendação (dono avalia): D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** duas pessoas compram as mesmas 100 cotas no mesmo dia. Uma anota "paguei R$ 10,00 por cota". A outra anota "paguei R$ 10,03 por cota". Legenda: "quem está certo?".

**NARRAÇÃO:**
Duas pessoas compram as mesmas cem cotas, no mesmo minuto. Uma anota que pagou dez reais por cota. A outra, dez e três centavos. A segunda está certa: ela somou os custos. Parece pouco, mas é esse número que decide, anos depois, quanto você ganhou e quanto imposto paga. Esta aula mostra a conta.

### 2. O conceito: o que você paga e o preço médio (≈ 1 min 50 s)

**TELA:** uma compra de R$ 1.000 desmontada em camadas. "Preço × quantidade: R$ 1.000,00". "Tarifas da B3: 0,030% → R$ 0,30". "Corretagem: a da sua corretora (muitas cobram zero)". "Spread: não aparece na nota (aula 4.3)". Depois, a fórmula: "preço médio = (tudo o que você pagou nas compras, com custos) ÷ cotas que você tem". Rodapé: "B3, tabela de tarifas lida em 15/12/2026".

**NARRAÇÃO:**
Cada compra ou venda na bolsa tem custos, e a CVM lista os principais.
A **corretagem** é o preço da corretora por executar a sua ordem. É livre: pode ser um valor fixo por ordem, um percentual, ou zero, e muitas corretoras hoje cobram zero para ações e fundos.
As **tarifas da B3** são da bolsa, pela negociação e pela liquidação. Elas são cobradas de quem compra e de quem vende, sobre o valor do negócio. Para o investidor comum, em 2026, somam zero vírgula zero três por cento: trinta centavos a cada mil reais.
Há ainda a **custódia**, que a B3 cobra da corretora e que ela pode repassar ou não, e o **spread**, que não aparece em lugar nenhum da nota, mas você já sabe medir.
Com isso, o **preço médio**. É quanto cada cota sua custou de verdade: tudo o que você pagou nas compras, custos incluídos, dividido pelo número de cotas que você tem. É a sua referência de custo. Todo resultado de venda, lucro ou prejuízo, é medido contra ele.

### 3. Exemplo real: a tabela da B3 e o preço médio do caderno (≈ 1 min 25 s)

**TELA:** a tabela da B3, "operações que não são day trade · até R$ 3 milhões por dia em média no mês": "negociação 0,00500% + CCP (liquidação) 0,02240% + TTA 0,0026% = 0,0300%". Depois, o exemplo do caderno, marcado "[exemplo]": "compra: 200 cotas × R$ 10,00 = R$ 2.000 + R$ 4 de custos = R$ 2.004 → preço médio R$ 10,02"; "venda: 200 × R$ 11,00 = R$ 2.200 − R$ 4 de custos = R$ 2.196"; "resultado: R$ 2.196 − R$ 2.004 = R$ 192". Uma etiqueta: "o imposto sobre esse resultado: FII, aula 6.9; ações, módulo 11".

**NARRAÇÃO:**
Primeiro, a tabela real. A B3 publica as tarifas para ações e fundos listados. Para quem não faz compra e venda no mesmo dia, e negocia até três milhões de reais por dia em média no mês, que é o caso de quase todo investidor pessoa física, a soma dá zero vírgula zero três por cento do valor. Numa compra de dois mil reais, sessenta centavos.
Agora, uma conta completa, com números redondos. Você compra duzentas cotas a dez reais: dois mil reais. Com quatro reais de custos, entre corretagem e tarifas, o total pago é dois mil e quatro. O preço médio é dez reais e dois centavos, não dez.
Tempos depois, você vende as duzentas a onze reais: dois mil e duzentos. A venda também tem custos, quatro reais, que saem do que você recebe: dois mil cento e noventa e seis.
O resultado é dois mil cento e noventa e seis menos dois mil e quatro: cento e noventa e dois reais. Quem esqueceu os custos acharia duzentos. Sobre esse resultado pode haver imposto, que muda conforme o ativo e tem aula própria.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. "Corretagem zero: custo explícito baixo". "Mas: o spread continua; a tarifa da B3 continua; e a corretora ganha de outro jeito (produtos, serviços) [análise]". Uma conta: "corretagem fixa de R$ 4,90 numa compra de R$ 300 = 1,63%".

**NARRAÇÃO:**
Custo baixo por operação não quer dizer custo zero. Mesmo com corretagem zero, você paga a tarifa da B3 e o spread. E, com corretagem fixa, compras pequenas pesam muito: quatro e noventa numa compra de trezentos reais é mais de um e meio por cento. Comprar muitas vezes, em pedaços pequenos, multiplica esse custo.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "guarde todas as notas de corretagem e mantenha uma planilha de preço médio desde a primeira compra".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: guarde todas as notas de corretagem e mantenha uma planilha de preço médio desde a primeira compra. Reconstruir isso anos depois, na hora de vender ou declarar, é muito mais difícil.

### 6. Aprofundando (≈ 4 min 45 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · os custos, um por um", "A2 · ler a nota de corretagem", "A3 · o preço médio com várias compras", "A4 · vender: o preço médio não muda", "A5 · o custo no ano, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: corretagem, tarifas da B3, custódia e spread; e o preço médio, que soma os custos e é a referência de todo resultado. Agora, cinco partes: cada custo em detalhe, a nota de corretagem, o preço médio com várias compras, o que acontece quando você vende uma parte, e o custo no ano, com as crenças erradas.

#### A1 — Os custos, um por um

**TELA:** uma tabela. "Corretagem: livre; fixa por ordem, percentual, mista ou zero; pode mudar por canal (home broker × mesa) e por pacote". "Tarifas da B3 (2026, investidor comum): 0,030% em compra e em venda; 0,0225% acima de R$ 3 mi/dia de média; leilão de abertura e fechamento: a parte de negociação vai a 0,007%; compra e venda no mesmo dia (day trade): 0,023% na faixa inicial". "Custódia: a B3 cobra da corretora; repasse a critério dela". "Spread: na diferença de preço". Rodapé: "a tabela muda: confira a página de tarifas da B3".

**NARRAÇÃO:**
Um por um.
A **corretagem** é combinada com a corretora. Pode ser um valor fixo por ordem, um percentual, uma mistura, ou zero. Pode mudar se você usa o home broker ou a mesa, e conforme o pacote de serviços. Está na tabela de preços da corretora.
As **tarifas da B3** estão na página de tarifas da bolsa. Para o investidor comum, zero vírgula zero três por cento em cada compra e em cada venda. Para quem negocia mais de três milhões por dia em média, cai um pouco. Nos leilões de abertura e de fechamento, a parte de negociação sobe um pouco. E a compra e venda no mesmo dia, o day trade, tem tabela própria. Essa tabela muda de tempos em tempos: confira na fonte.
A **custódia** é cobrada pela B3 da corretora, que decide se repassa a você. Muitas não repassam.
E o **spread**, que só aparece na diferença entre o preço de compra e o de venda.

#### A2 — Ler a nota de corretagem

**TELA:** uma nota de corretagem inventada, marcada "[exemplo]", com campos destacados. Cabeçalho: "data do pregão: 07/12/2026 · data de liquidação: 09/12/2026 · cliente: (código)". Linhas: "C · VISTA · FII XXXX11 · 150 × R$ 9,80 = R$ 1.470,00"; "C · VISTA · FII XXXX11 · 100 × R$ 10,40 = R$ 1.040,00". Resumo: "valor das operações: R$ 2.510,00 · taxa de liquidação + emolumentos (B3): R$ 0,75 · corretagem: R$ 0,00 · líquido a pagar: R$ 2.510,75". Etiquetas: "C = compra · V = venda"; "VISTA = mercado à vista"; "liquidação = D+2 (aula 4.2)".

**NARRAÇÃO:**
A corretora manda uma **nota de corretagem** para cada dia em que você opera. A CVM diz o que ela traz, e vale conferir campo por campo.
No cabeçalho, a data do pregão e a data de liquidação, dois dias úteis depois, como você viu.
Nas linhas, cada negócio: C de compra ou V de venda, o mercado, aqui o à vista, o ativo, a quantidade, o preço e o valor. Repare que uma única ordem pode virar várias linhas, se foi executada em preços diferentes ao subir o livro.
No resumo, o valor das operações, as tarifas da B3, às vezes divididas em taxa de liquidação e emolumentos, a corretagem, e o líquido: o que de fato sai da sua conta.
Confira três coisas: se a quantidade e o preço batem com a sua ordem; se as tarifas estão perto dos zero vírgula zero três por cento; e se o líquido é o que saiu da conta. Se algo não bate, é com a corretora.

#### A3 — O preço médio com várias compras

**TELA:** a planilha de preço médio. "Compra 1: 150 × R$ 9,80 = R$ 1.470,00 + custos R$ 0,44 = R$ 1.470,44". "Compra 2: 100 × R$ 10,40 = R$ 1.040,00 + custos R$ 0,31 = R$ 1.040,31". "Total: 250 cotas · R$ 2.510,75 → preço médio = 2.510,75 ÷ 250 = R$ 10,043". Ao lado, o erro comum: "média simples dos preços: (9,80 + 10,40) ÷ 2 = R$ 10,10 ✗ (ignora as quantidades)". Uma nota: "proventos recebidos não mudam o preço médio (Receita, P&R IRPF 2026, perg. 708)".

**NARRAÇÃO:**
Com várias compras, o preço médio é uma **média ponderada**: pesa mais a compra em que você comprou mais.
Usando a nota da parte anterior. Na primeira compra, cento e cinquenta cotas a nove e oitenta: mil quatrocentos e setenta reais, mais quarenta e quatro centavos de tarifas. Na segunda, cem cotas a dez e quarenta: mil e quarenta, mais trinta e um centavos.
Some tudo o que pagou: dois mil quinhentos e dez reais e setenta e cinco centavos. Divida pelas duzentas e cinquenta cotas: dez reais e quatro centavos e três décimos.
O erro comum é tirar a média dos dois preços, dez e dez. Isso dá o mesmo peso às duas compras, e você comprou mais na primeira.
E um detalhe que a Receita deixa claro: os rendimentos que você recebe, como os de um fundo imobiliário, não mudam o preço médio. Ele só muda quando você compra.

#### A4 — Vender: o preço médio não muda

**TELA:** a mesma planilha. "Venda: 100 cotas × R$ 10,90 = R$ 1.090,00 − custos R$ 0,33 = R$ 1.089,67 recebidos". "Custo das cotas vendidas: 100 × R$ 10,043 = R$ 1.004,30". "Resultado: R$ 1.089,67 − R$ 1.004,30 = R$ 85,37". "Ficam 150 cotas, ainda a R$ 10,043". A fórmula do caderno: "resultado = (valor da venda − custos da venda) − (preço médio × cotas vendidas)".

**NARRAÇÃO:**
Quando você vende uma parte, duas regras.
A primeira: os custos da venda **reduzem** o que você recebe. Vendendo cem cotas a dez e noventa, mil e noventa reais, menos trinta e três centavos de tarifas: mil e oitenta e nove e sessenta e sete.
A segunda: o custo das cotas vendidas é o preço médio vezes a quantidade. Cem vezes dez e quatro centavos e três décimos: mil e quatro reais e trinta centavos. O resultado da venda é a diferença: oitenta e cinco reais e trinta e sete centavos.
E as cento e cinquenta cotas que ficaram? Continuam com o mesmo preço médio. **Vender não muda o preço médio do que fica.** Só uma nova compra muda.
Esse resultado é o ponto de partida do imposto, que tem regras diferentes para fundos imobiliários e para ações. Elas vêm nos módulos de cada um; aqui, o importante é saber chegar ao número.

#### A5 — O custo no ano, e as crenças erradas

**TELA:** uma conta de um ano, "[exemplo]": "12 compras de R$ 500 com corretagem fixa de R$ 4,90: 12 × 4,90 = R$ 58,80 → 0,98% de R$ 6.000"; "as mesmas compras com corretagem zero: 12 × R$ 0,15 de B3 = R$ 1,80 → 0,03%". Depois, quatro frases que ganham ✗: "corretagem zero = custo zero", "o preço médio é a média dos preços", "vendi uma parte, meu preço médio mudou", "não preciso guardar as notas, a corretora guarda".

**NARRAÇÃO:**
Some os custos no ano, não só os de uma ordem. Doze compras de quinhentos reais, com corretagem fixa de quatro e noventa, custam cinquenta e oito e oitenta: quase um por cento de tudo o que você investiu no ano. As mesmas doze, com corretagem zero, custam um e oitenta em tarifas da B3. A frequência e o tamanho das compras decidem o custo.
E as crenças erradas.
"Corretagem zero é custo zero." Ainda há a tarifa da B3 e o spread.
"O preço médio é a média dos preços." É a média ponderada pelas quantidades, com custos.
"Vendi uma parte, o preço médio mudou." Não muda: só a compra muda.
"Não preciso guardar as notas." Você vai precisar delas para calcular resultado e imposto, às vezes anos depois. A corretora guarda por um tempo; a responsabilidade pela conta é sua.

### 7. Com a IA (≈ 1 min 20 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: montar a planilha de preço médio. Depois, o aprofundamento: ler uma nota, vender uma parte e conferir as tarifas.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Monte uma planilha de preço médio com colunas data, C/V, quantidade, preço, custos, total pago, cotas em carteira, preço médio. Lance estas compras: [duas compras de exemplo]." A resposta aparece com a tabela. Marcas: "custos somados ao total ✓"; "preço médio = total ÷ cotas ✓"; "fórmula =MÉDIA(preços)" ✗. Lista "confira": "1 · os custos entraram no total?"; "2 · a média é ponderada?"; "3 · teste com uma conta à mão".

**NARRAÇÃO:**
Peça à IA uma planilha de preço médio com as colunas certas e lance duas compras de exemplo, sem dados seus.
Confira três pontos. Se os custos entraram no total pago. Se o preço médio é o total dividido pelas cotas, uma média ponderada, e não a função de média simples dos preços, um erro comum nas planilhas que a IA monta. E refaça uma linha à mão: se a sua conta e a da planilha baterem, a fórmula está certa.

#### IA2 — aprofundando com a IA

**TELA:** três pedidos com "confira". "1 · Leia esta nota de corretagem [cole, sem nome nem código de cliente] e lance na planilha." Confira: "usou o líquido da nota, com tarifas ✓; somou duas linhas da mesma ordem ✓; ignorou as tarifas ✗". "2 · Lance a venda de 100 cotas a R$ 10,90 e mostre o resultado e o preço médio que fica." Confira: "preço médio das restantes igual ✓; 'recalculou o preço médio depois da venda' ✗". "3 · Quanto a B3 cobra numa compra de R$ 5.000?" Confira: "0,030% = R$ 1,50, com a fonte ✓; número sem fonte ou de tabela antiga ✗".

**NARRAÇÃO:**
Três pedidos do aprofundamento.
Primeiro, cole uma nota de corretagem, sem nome nem código de cliente, e peça que ela lance na planilha. Confira se usou o líquido da nota, com as tarifas, e se juntou as linhas de uma mesma ordem.
Segundo, lance uma venda parcial e peça o resultado e o preço médio que fica. O erro mais comum aqui é a IA recalcular o preço médio depois da venda. Ele não muda.
Terceiro, pergunte quanto a B3 cobra numa compra de cinco mil reais. A resposta de hoje é um real e cinquenta, pela tabela de zero vírgula zero três por cento. Peça a fonte: tarifas mudam, e a IA pode trazer uma tabela antiga.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: cada operação tem corretagem, tarifas da B3 e spread. O preço médio soma os custos das compras e pesa cada compra pela quantidade; vender não muda o preço médio do que fica, e os custos da venda reduzem o que você recebe.
Na próxima aula, onde conferir tudo isso na fonte oficial: a área do investidor da B3 e o extrato.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Você compra 80 cotas a R$ 96,00 e, depois, 20 cotas a R$ 101,00. Os custos foram R$ 2,30 e R$ 0,61. Qual o preço médio? *(→ A3)*
2. Com esse preço médio, você vende 50 cotas a R$ 104,00, com R$ 1,56 de custos. Qual o resultado da venda, e qual o preço médio das 50 que ficam? *(→ A4)*
3. Sua corretora cobra R$ 9,90 por ordem e você pensa em comprar R$ 400 por mês, numa ordem. Quanto isso custa em % de cada compra, e o que você faria? *(→ §4, A5)*

<details><summary>Respostas</summary>

1. (7.680 + 2,30 + 2.020 + 0,61) ÷ 100 = 9.702,91 ÷ 100 = **R$ 97,03**. (A3)
2. Recebe 5.200 − 1,56 = 5.198,44; custo 50 × 97,0291 = 4.851,46; resultado ≈ **R$ 346,98**. As 50 que ficam seguem a **R$ 97,03**. (A4)
3. 9,90 ÷ 400 ≈ **2,5%** por compra. Procurar corretagem menor (ou zero) ou comprar com menos frequência e mais valor por vez. (§4, A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Abra a tabela de preços da sua corretora e a página de tarifas da B3. Anote a corretagem para ações e fundos no home broker e a tarifa da B3 para o investidor comum (A1).
2. Se você já tiver uma nota de corretagem, confira os três pontos da parte A2 (sem copiar valores para fora do seu computador). Se não tiver, use a nota de exemplo da aula.
3. Monte a planilha de preço médio (colunas de A3) e lance as compras e a venda do exemplo da aula. Confira se o resultado dá R$ 85,37 e o preço médio que fica, R$ 10,043 (A3, A4).

## Frase-resumo

> **O preço médio soma os custos das compras e pesa cada compra pela quantidade; vender não muda o preço médio do que fica, e os custos da venda reduzem o que você recebe.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Corretagem | o preço da corretora por executar a ordem; livre, pode ser zero |
| Tarifas da B3 (emolumentos e liquidação) | o que a bolsa cobra de comprador e vendedor; 0,030% para o investidor comum (2026) |
| Custódia | tarifa da B3 cobrada da corretora pela guarda; repasse a critério dela |
| Day trade | comprar e vender o mesmo ativo no mesmo dia; tem tabela de tarifas própria |
| Nota de corretagem | o documento de cada dia de operações: negócios, preços, tarifas e líquido |
| Preço médio | tudo o que você pagou nas compras, com custos, dividido pelas cotas que tem |
| Média ponderada | média em que cada valor pesa pela sua quantidade |
| Resultado da venda | (valor da venda − custos da venda) − (preço médio × quantidade vendida) |
