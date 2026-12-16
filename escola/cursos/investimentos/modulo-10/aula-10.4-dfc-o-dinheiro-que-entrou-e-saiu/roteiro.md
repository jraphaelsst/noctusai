# Aula 10.4 — DFC: o dinheiro que entrou e saiu

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 10 · Contabilidade para investidor |
| Duração-alvo | ~8,7 min de narração (≈ 1523 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno separa o caixa de uma empresa em três atividades (operacional, de investimento e de financiamento), lê a demonstração dos fluxos de caixa (DFC) pelo método indireto (do lucro ao caixa das operações, com os ajustes que não são dinheiro e as variações de clientes, estoques, fornecedores e adiantamentos), acha o investimento em máquinas (capex) e o compara com a depreciação, calcula um fluxo de caixa livre simples (caixa das operações − capex), interpreta o padrão de sinais das três atividades e sabe que juros e dividendos podem estar em atividades diferentes conforme a escolha da empresa. |
| Pré-requisito | Aula 10.3 (lucro antes do imposto e depreciação fora da DRE, → aula 10.3 A3); usa as contas que guardam a diferença (→ aula 10.1 A3) e o caixa e a dívida do balanço (→ aula 10.2 A3) |
| Fontes (internas, não narradas) | `09-analise-fundamentalista.md` AF2 e §3 ("FCL, lucro × caixa") · **Lei 6.404/1976, arts. 176 e 188** (a DFC integra as demonstrações obrigatórias; companhia fechada com PL inferior a R$ 2.000.000,00 na data do balanço não é obrigada a elaborá-la), https://www.planalto.gov.br/ccivil_03/leis/l6404consol.htm (lido 2026-12-15) · **CPC 03 (R2), Demonstração dos Fluxos de Caixa**, itens 18 (método direto ou indireto), 33–34 (juros e dividendos podem ser classificados em mais de uma atividade) e **34A** ("encoraja fortemente… os juros, recebidos ou pagos, e os dividendos e juros sobre o capital próprio recebidos como fluxos de caixa das atividades operacionais, e os dividendos e juros sobre o capital próprio pagos como… de financiamento. Alternativa diferente deve ser seguida de nota"), https://conteudo.cvm.gov.br/export/sites/cvm/menu/regulados/normascontabeis/cpc/CPC_03_R2_rev_10.pdf (lido 2026-12-15) · **CVM Dados Abertos, DFP 2025**, https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/dfp_cia_aberta_2025.zip (lido 2026-12-15): `..._DFC_MI_con_2025.csv` da WEG S.A. (R$ mil, 2025): caixa líquido operacional 6.451.033 (2024: 7.252.269); caixa gerado nas operações 10.412.769 (lucro antes dos impostos 8.147.677; depreciação, amortização e exaustão 1.001.296; participação nos resultados 786.135); variações nos ativos e passivos −3.961.736 (clientes −767.226; estoques −355.541; fornecedores −909.901; adiantamentos de clientes +801.256; IR/CS pagos −1.423.537; participação nos resultados paga −681.934; juros pagos −177.085); investimento −2.910.810 (imobilizado −2.563.450; intangível −127.871; aquisição de empresa −200.575) (2024: −4.094.629); financiamento −4.362.857 (captações 6.248.313; pagamentos 5.230.662; dividendos e JCP pagos 5.384.769) (2024: −2.764.198); variação cambial −228.467; caixa de 7.347.599 para 6.296.498 · mesmo arquivo, **Brava Energia S.A.** (CD_CVM 025291): juros pagos sobre debêntures e empréstimos −1.706.451 classificados no **financiamento**; caixa operacional 4.871.974 · contagem nossa no mesmo pacote: 430 companhias com DFC consolidada pelo método indireto e 14 pelo direto · **DFP 2021** (Americanas, como entregue em 24/02/2022: caixa operacional −825.649, lucro 543.795), https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/dfp_cia_aberta_2021.zip (lido 2026-12-15) · exemplo da Oficina: **[exemplo]**, continuação das aulas 10.1 e 10.2 |
| Caso real | A DFC consolidada da WEG de 2025: R$ 6,45 bilhões gerados nas operações, R$ 2,91 bilhões investidos (R$ 2,69 bilhões em fábricas, máquinas e software), R$ 4,36 bilhões saídos no financiamento (R$ 5,38 bilhões de dividendos e juros sobre capital pagos); o caixa caiu R$ 1,05 bilhão. Caso de estudo, nunca recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita do zero (GRADE: "a escrever"). O fluxo de caixa livre entra na forma simples (FCO − capex); FCFF e FCFE ficam para a aula 12.7 (só menção). A razão caixa/lucro como sinal de qualidade do lucro é da aula 10.9 (só menção). Decisões aplicadas por recomendação (dono avalia): D2, D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** o extrato bancário de uma família num ano, com três cores. Verde: "salários". Laranja: "comprou um carro". Azul: "pegou um empréstimo, pagou parcelas". Legenda: "de onde veio e para onde foi?".

**NARRAÇÃO:**
Se você separar o extrato de um ano da sua família em três cores, salário, compras grandes e empréstimos, descobre muito: se o salário paga a vida, se o carro foi comprado com dinheiro próprio ou emprestado. A demonstração dos fluxos de caixa faz exatamente isso com uma empresa.

### 2. O conceito: três atividades (≈ 1 min 45 s)

**TELA:** um cano de água com três torneiras. "Operacional: o dia a dia (recebe de clientes, paga fornecedores, salários, impostos)". "Investimento: compra e venda de fábricas, máquinas, empresas". "Financiamento: pega e paga empréstimos; paga dividendos; recebe dinheiro novo dos sócios". No fim do cano: "variação do caixa = as três somadas". Rodapé: "Lei 6.404, art. 188; CPC 03".

**NARRAÇÃO:**
A **demonstração dos fluxos de caixa**, a DFC, mostra todo o dinheiro que entrou e saiu da empresa no ano, separado em três atividades.
A **operacional** é o dia a dia: o que entrou de clientes, menos o que saiu para fornecedores, salários e impostos. É o caixa que o negócio gera sozinho.
A de **investimento** é a compra e a venda de coisas que duram: fábricas, máquinas, softwares, outras empresas. Na maioria dos anos, é negativa, porque a empresa compra mais do que vende.
A de **financiamento** é a relação com quem dá dinheiro à empresa: empréstimos tomados e pagos, dividendos pagos aos acionistas, dinheiro novo dos sócios.
Some as três, e você tem quanto o caixa subiu ou caiu no ano, a mesma diferença que você veria comparando dois balanços.
A pergunta que a DFC responde é: o negócio se paga? Se a operação gera caixa suficiente para investir e remunerar os sócios, ótimo. Se não, alguém está cobrindo a diferença: o banco, os sócios, ou o caixa que havia.

### 3. Exemplo real: o caixa da WEG em 2025 (≈ 1 min 25 s)

**TELA:** três barras da WEG em 2025, R$ bilhões: "operacional +6,45 · investimento −2,91 · financiamento −4,36". Depois "câmbio −0,23" e o total "−1,05: caixa de 7,35 para 6,30". Dentro do financiamento, um zoom: "dividendos e juros sobre capital pagos −5,38 · empréstimos tomados +6,25 · pagos −5,23". Rodapé: "CVM, Dados Abertos, DFP 2025. Caso de estudo".

**NARRAÇÃO:**
A WEG em 2025, em bilhões de reais.
A operação gerou seis vírgula quatro cinco. A empresa investiu dois vírgula nove, quase tudo em fábricas, máquinas e softwares. E o financiamento tirou quatro vírgula três seis: a WEG pegou seis vírgula dois de empréstimos e pagou cinco vírgula dois, mas, sobretudo, pagou cinco vírgula quatro em dividendos e juros sobre capital próprio aos acionistas.
Somando, e com um pequeno efeito do câmbio sobre o caixa no exterior, o caixa caiu um bilhão e cinquenta milhões. É a resposta da aula dez ponto um: lucrou, e o caixa caiu, porque devolveu muito dinheiro aos sócios e investiu.
E repare: a operação pagou o investimento com folga, mas não pagou, sozinha, todo o dividendo. A diferença saiu do caixa que a empresa tinha guardado.

### 4. O que você abre mão (≈ 30 s)

**TELA:** um ano isolado com uma seta para cima "+5" e o ano seguinte com uma seta para baixo "−3". Legenda: "o caixa de um ano depende de datas: um cliente que pagou em 2 de janeiro em vez de 30 de dezembro muda o ano".

**NARRAÇÃO:**
O caixa é mais difícil de enfeitar que o lucro, mas tem o defeito oposto: depende de datas. Um grande cliente que paga no dia dois de janeiro, e não no dia trinta de dezembro, muda o caixa de dois anos. Um ano só de caixa diz pouco. Vários anos dizem muito.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "compare o investimento em máquinas com a depreciação, ano após ano".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: compare o que a empresa gasta em máquinas com a depreciação. Gastar bem mais é sinal de crescimento. Gastar bem menos, por muitos anos, pode ser uma empresa envelhecendo.

### 6. Aprofundando (≈ 4 min 50 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · do lucro ao caixa: o método indireto", "A2 · investimento e capex", "A3 · financiamento: dívida e dividendos", "A4 · fluxo de caixa livre e o padrão dos sinais", "A5 · onde a empresa põe os juros, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: três atividades que, somadas, dão a variação do caixa. Agora, cinco partes: como a DFC parte do lucro e chega ao caixa, o investimento, o financiamento, o fluxo de caixa livre com o padrão dos sinais, e as escolhas de classificação, com as crenças erradas.

#### A1 — Do lucro ao caixa: o método indireto

**TELA:** a escada invertida da WEG, R$ bilhões. "Lucro antes dos impostos 8,15 → + depreciação e amortização 1,00 → + participação nos resultados ainda não paga 0,79 → + outros ajustes que não são dinheiro 0,48 → = caixa gerado nas operações 10,41". Depois: "− clientes subiram 0,77 → − estoques subiram 0,36 → − fornecedores caíram 0,91 → + adiantamentos subiram 0,80 → − imposto pago 1,42 → − participação paga 0,68 → − juros pagos 0,18 → − outros 0,45 → = caixa das operações 6,45". Ao lado, um quadro: "método direto: lista recebimentos e pagamentos; mesmo total; 14 companhias × 430 pelo indireto (DFP 2025, consolidado)".

**NARRAÇÃO:**
Há dois jeitos de montar a parte operacional. O **método direto** lista o que entrou de clientes e o que saiu para cada tipo de pagamento. O **método indireto** parte do lucro e corrige. Os dois chegam ao mesmo total; quase todas as companhias abertas usam o indireto, então é ele que você precisa ler.
O indireto faz duas correções. Primeira: devolve ao lucro o que foi despesa mas não saiu dinheiro. A depreciação é o exemplo principal. A WEG parte de oito vírgula um cinco de lucro antes dos impostos, soma um bilhão de depreciação, soma a participação nos lucros dos funcionários que ainda não foi paga, e outros ajustes. Caixa gerado nas operações: dez vírgula quatro.
Segunda correção: as contas que guardam a diferença, da aula dez ponto um. Clientes subiram: tira, porque vendeu e não recebeu. Estoques subiram: tira. Fornecedores caíram: tira, porque pagou mais do que comprou. Adiantamentos subiram: soma. E tira o que foi pago de imposto, de participação nos lucros e de juros.
Resultado: seis vírgula quatro cinco. É assim que se vai do lucro ao caixa, linha por linha.

#### A2 — Investimento e capex

**TELA:** a atividade de investimento da WEG em 2025, R$ bilhões: "imobilizado −2,56 · intangível −0,13 · compra de empresa −0,20 · outros −0,02 = −2,91". Destaque: "capex = 2,56 + 0,13 = 2,69". Comparação: "capex 2,69 × depreciação 1,00 → 2,7 vezes". Em 2024: "investimento −4,09".

**NARRAÇÃO:**
Na atividade de investimento, procure as linhas de compra de **imobilizado** e de **intangível**. A soma tem um nome que você vai ouvir muito: **capex**, de "capital expenditure", o gasto em bens que duram. Na WEG de 2025, dois vírgula cinco seis em imobilizado e treze centésimos em intangível: dois vírgula seis nove de capex.
Agora o conselho da prática, em números: a depreciação foi um bilhão. A WEG gastou quase três vezes o que suas máquinas perderam de valor no ano. Ela está ampliando a capacidade, não só repondo.
Na mesma atividade aparecem compras de outras empresas, aqui duzentos milhões, e movimentos de aplicações financeiras, que algumas empresas classificam aqui. Leia as linhas antes de somar.

#### A3 — Financiamento: dívida e dividendos

**TELA:** a atividade de financiamento da WEG, R$ bilhões: "captação de empréstimos +6,25 · pagamento de empréstimos −5,23 → dívida nova líquida +1,02 · dividendos e JCP pagos −5,38 · outros 0,00 = −4,36". Uma seta para o balanço da aula 10.2: "empréstimos de 3,60 para 4,59 (+0,99)".

**NARRAÇÃO:**
Na atividade de financiamento, olhe dois pares.
O primeiro: empréstimos tomados e pagos. A WEG tomou seis vírgula dois e pagou cinco vírgula dois: a dívida bancária cresceu cerca de um bilhão. Você pode conferir no balanço: os empréstimos foram de três vírgula seis para quatro vírgula seis. As duas demonstrações contam a mesma história.
O segundo: o que foi devolvido aos sócios. Dividendos e juros sobre capital próprio pagos, cinco vírgula quatro. Recompra de ações, quando há, também aparece aqui. E, do outro lado, dinheiro novo dos sócios, quando a empresa emite ações.
Repare que a linha é de dividendos **pagos** no ano, não declarados. Os dividendos a pagar que você viu no passivo ainda vão sair do caixa em anos seguintes.

#### A4 — Fluxo de caixa livre e o padrão dos sinais

**TELA:** a conta "fluxo de caixa livre (simples) = caixa das operações − capex": "WEG 2025: 6,45 − 2,69 = 3,76 · dividendos pagos 5,38 → faltaram 1,62". Depois, uma tabela de padrões: "+ − − : opera, investe e devolve (empresa madura)"; "− + + : opera no vermelho, vende ativos e pega dinheiro (alerta)"; "+ − + : opera, investe mais do que gera e capta (crescendo, ou se endividando)"; "− − + : queima caixa na operação e no investimento, vive de captar (empresa jovem, ou em apuros)".

**NARRAÇÃO:**
Uma conta simples junta as duas primeiras atividades: o **fluxo de caixa livre**, o caixa das operações menos o capex. É o que sobra depois de manter e ampliar o negócio, disponível para pagar dívida e remunerar os sócios. Na WEG de 2025: seis vírgula quatro cinco menos dois vírgula seis nove, três vírgula sete seis. Como os dividendos pagos foram cinco vírgula três oito, faltou um vírgula seis, coberto pelo caixa e por um pouco mais de dívida. Um ano assim não é problema. Vários seguidos seriam.
Há versões mais elaboradas do fluxo livre, usadas para calcular quanto vale uma empresa, no módulo de valuation. Aqui, a simples basta.
E um atalho de leitura: o padrão dos sinais. Operação positiva, investimento e financiamento negativos: a empresa gera caixa, investe e devolve aos sócios, o desenho de uma empresa madura. Operação negativa, com venda de ativos e dinheiro captado: alerta. Operação positiva, investimento grande e captação: crescendo, ou se endividando. Operação e investimento negativos, vivendo de captar: empresa jovem, ou em apuros. O padrão não decide nada sozinho, mas diz onde olhar.

#### A5 — Onde a empresa põe os juros, e as crenças erradas

**TELA:** duas DFCs lado a lado. "WEG: juros pagos −0,18 na **operacional**". "Brava Energia: juros pagos −1,71 no **financiamento**". Uma régua: "o CPC 03 permite as duas escolhas; recomenda juros pagos na operacional e dividendos pagos no financiamento; escolha diferente exige nota". A conta: "Brava, caixa operacional 4,87 → com os juros na operacional ≈ 3,17". Depois, três frases que ganham ✗: "o caixa subiu, então a empresa foi bem", "caixa operacional positivo quer dizer que sobra para dividendo", "método direto e indireto dão resultados diferentes".

**NARRAÇÃO:**
Uma armadilha de comparação. A norma de caixa permite que juros pagos fiquem na atividade operacional ou na de financiamento. Ela recomenda a operacional, e pede uma nota quando a empresa escolhe outra coisa. A WEG pôs os juros na operacional. A Brava Energia, uma petroleira, pôs um vírgula sete bilhão de juros pagos no financiamento. Se você comparar o caixa operacional das duas sem mover os juros para o mesmo lugar, a Brava parece gerar quatro vírgula nove, quando, no critério da WEG, seriam uns três vírgula dois.
A regra prática: antes de comparar caixa operacional, ache a linha de juros pagos e ponha todos no mesmo lugar.
E as crenças erradas.
"O caixa subiu, então a empresa foi bem." Pode ter subido porque ela pegou um empréstimo grande.
"Caixa operacional positivo quer dizer que sobra para dividendo." Falta tirar o capex: o que sobra é o fluxo livre.
"Os dois métodos dão resultados diferentes." O total é o mesmo; muda só o jeito de mostrar.

### 7. Com a IA (≈ 1 min 25 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, o básico: classificar movimentos nas três atividades. Depois, o aprofundamento: ir do lucro ao caixa, calcular o fluxo livre e comparar empresas.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Classifique em operacional, investimento ou financiamento: (1) recebimento de clientes; (2) compra de um galpão; (3) pagamento de dividendos; (4) pagamento de fornecedores; (5) empréstimo tomado; (6) venda de uma máquina usada." A resposta. Marcas: "1 e 4 operacional ✓; 2 e 6 investimento ✓; 3 e 5 financiamento ✓"; "venda da máquina como receita operacional ✗". Lista "confira": "1 · cada item na atividade"; "2 · o sinal de cada um"; "3 · a soma bate com a variação do caixa?".

**NARRAÇÃO:**
Peça à IA para classificar alguns movimentos nas três atividades, com o sinal de cada um.
Confira três pontos. Cada item na atividade certa; um erro comum é tratar a venda de uma máquina usada como operacional, quando ela é investimento. O sinal: entrada positiva, saída negativa. E, se você der saldos inicial e final, se a soma das três atividades bate com a variação do caixa.

#### IA2 — aprofundando com a IA

**TELA:** três pedidos com "confira". "1 · Do lucro ao caixa: lucro antes do imposto 400; depreciação 120; clientes subiram 70; estoques caíram 30; fornecedores subiram 25; imposto pago 90." Confira: "400 + 120 − 70 + 30 + 25 − 90 = 415 ✓; somou o aumento de clientes ✗". "2 · Fluxo livre com caixa operacional 415 e compra de imobilizado e intangível de 260." Confira: "155 ✓; usou a depreciação no lugar do capex ✗". "3 · Compare o caixa operacional destas duas empresas [cole as duas DFCs]." Confira: "achou onde cada uma põe os juros pagos e igualou ✓".

**NARRAÇÃO:**
Três pedidos.
Primeiro, dê à IA um lucro e as variações, e peça o caixa das operações. O erro típico é inverter o sinal das contas: aumento de clientes tira caixa, não soma. Refaça a conta você mesmo.
Segundo, peça o fluxo de caixa livre. Confira se ela usou o capex, o que foi gasto em imobilizado e intangível, e não a depreciação no lugar.
Terceiro, cole as DFCs de duas empresas e peça a comparação. Só aceite a resposta se ela disser onde cada uma classificou os juros pagos e colocou os dois no mesmo lugar.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a DFC separa o caixa em operação, investimento e financiamento. O método indireto vai do lucro ao caixa; o capex mostra o investimento; o fluxo livre é o que sobra depois dele; e juros podem estar em atividades diferentes conforme a empresa.
Na próxima aula, as peças que completam o pacote: a demonstração do valor adicionado, a do patrimônio líquido, as notas e o parecer do auditor.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Uma empresa mostra: caixa operacional −R$ 50 mi, investimento +R$ 200 mi (venda de uma fábrica) e financiamento +R$ 120 mi (novos empréstimos). Que padrão é esse e o que você vai investigar? *(→ A4)*
2. Caixa das operações R$ 900 mi; compras de imobilizado R$ 500 mi e de intangível R$ 100 mi; depreciação R$ 350 mi; dividendos pagos R$ 400 mi. Qual o fluxo de caixa livre e quanto faltou ou sobrou para os dividendos? *(→ A2, A4)*
3. Você compara duas empresas: A tem caixa operacional de R$ 800 mi com juros pagos de R$ 300 mi no financiamento; B tem R$ 600 mi com juros pagos de R$ 150 mi na operacional. Qual gera mais caixa operacional no mesmo critério? *(→ A5)*

<details><summary>Respostas</summary>

1. Operação negativa, vendendo ativo e captando dívida: padrão de **alerta**. Investigar por que a operação não gera caixa (clientes, estoques, margens) e se a venda da fábrica é pontual. (A4)
2. Capex = 500 + 100 = 600; fluxo livre = 900 − 600 = **R$ 300 mi**; dividendos de 400: **faltaram R$ 100 mi** (cobertos por caixa ou dívida). A depreciação não entra na conta. (A2, A4)
3. Com os juros na operacional: A = 800 − 300 = **R$ 500 mi**; B = **R$ 600 mi**. **B** gera mais. (A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 25 min, fora do vídeo)

1. Continue a Oficina das aulas 10.1 e 10.2: monte a DFC de janeiro em três atividades (venda a prazo, madeira paga, salários, adiantamento recebido; a máquina foi em dezembro). Confira se a soma dá a variação do caixa, −R$ 13.000 (A1, A3).
2. Com os números da WEG da parte A1, refaça a ponte do lucro antes dos impostos ao caixa das operações (A1).
3. Calcule o fluxo de caixa livre da WEG em 2025 e compare com os dividendos pagos (A2, A4).

## Frase-resumo

> **A DFC separa o caixa em operação, investimento e financiamento. O método indireto vai do lucro ao caixa, o capex mostra o investimento, o fluxo livre é o que sobra depois dele, e os juros podem estar em atividades diferentes conforme a empresa.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| DFC | demonstração dos fluxos de caixa: o dinheiro que entrou e saiu no ano, em três atividades |
| Atividade operacional | o caixa do dia a dia: clientes, fornecedores, salários, impostos |
| Atividade de investimento | compra e venda de bens duráveis, de empresas e (às vezes) de aplicações |
| Atividade de financiamento | empréstimos tomados e pagos, dividendos pagos, dinheiro novo dos sócios |
| Método indireto | parte do lucro e corrige pelo que não é dinheiro e pelas variações de contas |
| Método direto | lista recebimentos e pagamentos; mesmo total |
| Capex | gasto em imobilizado e intangível no ano |
| Fluxo de caixa livre (simples) | caixa das operações menos capex |
| Padrão dos sinais | a combinação de + e − das três atividades, que indica onde olhar |
| Juros sobre capital próprio (JCP) | forma de remunerar o acionista, parecida com dividendo, com tratamento de imposto próprio (módulo 11) |
