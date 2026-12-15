# Aula 7.3 — Renda recorrente × não recorrente

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · FII II: métricas e documentos |
| Duração-alvo | ~10,1 min de narração (≈ 1.770 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno separa a renda que se repete (aluguel, juros e correção de CRIs, caixa aplicado) da que entra uma vez ou por prazo marcado (ganho na venda de imóvel, de CRIs ou de cotas; multa de inquilino; renda mínima garantida), trata o contrato acima do mercado como caso de fronteira e a amortização como capital; calcula o DY de tela e o DY recorrente, inclusive pela regra do "menor valor entre provento e resultado recorrente"; acha o não recorrente no comentário do gestor, nas notas de rodapé e nas seções por estratégia; compara a versão do gestor com a leitura conservadora fazendo as duas contas; diferencia DY recorrente de taxa real; e faz a parte 1 do exercício do módulo (DY recorrente × DY de tela de um FII). |
| Pré-requisito | Aula 7.2 (DY, soma simples, → aula 7.2 A1, A2) e aula 6.7 (rendimento × amortização, → aula 6.7 §2, A5); usa o relatório gerencial e as notas de rodapé (→ aula 7.1 A1, A3), a régua e o prêmio sobre ela (→ aula 3.10 A1), a taxa real (→ aula 1.4 A1) e tijolo × papel × FoF × desenvolvimento (→ aula 6.3 A1, A2, A3) |
| Fontes (internas, não narradas) | Caderno `M7-metricas-de-fii.md` §1.1 (GRADE: "§1.1 Recorrente × não recorrente → 7.3"): pergunta de abertura (dois fundos, R$ 1,00 este mês), renda recorrente (aluguel, juros e correção dos CRIs, caixa), não recorrente (venda de imóvel, venda de CRIs ou cotas, multa, RMG), caso de fronteira (contrato acima do mercado), amortização não é renda, as duas contas, regra do "menor valor", aviso do nome "DY real", exemplo do Fundo A, caso MXRF11 out/2026, julgamento "quem diz o que é recorrente", crença "se pagou, é renda" (XPML11), "o que você abre mão"; §1 "pergunta certa"; objetivo O2; exercício do caderno (passos 1, 3, 4: GRADE "exercício → 7.3"); banco B4, B11, B15, B17, B23; checagem 2; decisão em aberto "ganho de capital conta como recorrente?" · **Relatório Gerencial MXRF11, outubro/2026**, Fundos.NET id 1399950, https://fnet.bmfbovespa.com.br/fnet/publico/exibirDocumento?id=1399950&cvm=true (PDF relido em 2026-12-15): p. 3 "alienações no montante de R$ 56,25 milhões, com ganho de capital de R$ 3,7 milhões"; "rendimentos auferidos segundo o regime de caixa foram de R$ 0,098 por cota, totalizando R$ 55,40 milhões"; estratégia com "potencial relevante de ganho de capital recorrente via operações no mercado secundário"; p. 4 tabela (resultado out/26 R$ 55.397.192; distribuído R$ 53.884.596; 567.206.273 cotas na capa), nota (1) "CRI: considera os pagamentos periódicos de juros remuneratórios e atualização monetária realizados pelos devedores, ganhos e perdas de capital", nota (2) despesas incluem "Imposto de Renda sobre ganho de capital"; p. 24 "Permutas Financeiras": "tais fluxos não devem ser enquadrados como esporádicos, ou não recorrentes, como ganhos de capital, visto que apenas seguem a dinâmica natural dos pagamentos pelos mutuários" · **Bora Investir (B3)**, "Existe um dividend yield mínimo para investir em FIIs?", Lana Santos, 07/07/2026, https://borainvestir.b3.com.br/tipos-de-investimentos/renda-variavel/fundos-investimento/existe-um-dividend-yield-minimo-para-investir-em-fiis/ (lido 2026-12-15): "O dividend yield alto nem sempre significa renda recorrente"; RMG: "Durante o período da garantia, o fundo recebe um valor previamente estabelecido"; venda de imóveis: "o ganho é distribuído aos cotistas, elevando temporariamente o dividend yield" · **Bora Investir (B3)**, glossário "Fundos de desenvolvimento", 14/06/2024, https://borainvestir.b3.com.br/glossario/fundos-de-desenvolvimento/ (lido 2026-12-15): pagamentos de RMG "podem ser provenientes de fundos próprios dos cotistas" ou de acordo entre a construtora e o fundo · `11-distribuicao-x-resultado.md` §4 (XPML11: ~29 meses acima do recorrente, reserva reposta por venda de ativos, corte em nov/2026; relatório Fundos.NET id 1083563 e Seu Dinheiro, lidos pela pesquisa em 2026-12-15; detalhe na aula 7.5) · `02` §3 (recorrência; armadilha de yield) · multa de inquilino e contrato acima do mercado como não recorrente / fronteira: **[análise]** do caderno · conta "≈ 104% do recorrente": **[análise]**, aproximada (o IR sobre o ganho está dentro das despesas) · exemplos com fundos inventados: **[exemplo]** |
| Caso real | MXRF11, outubro de 2026: resultado de R$ 55,40 milhões, ou R$ 0,098 por cota, e provento de R$ 0,095. No mesmo mês, o fundo vendeu CRIs com ganho de capital de R$ 3,7 milhões, somado à receita de CRI (nota de rodapé). Sem o ganho, ≈ R$ 0,091 por cota: abaixo do que foi pago. O próprio relatório chama o ganho de capital de "recorrente" numa página e o usa como exemplo de "não recorrente" em outra. Caso de estudo, não recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Reescreve o caderno M7 §1.1 no formato módulo → aulas e recebe a parte 1 do exercício do módulo (DY recorrente × DY de tela; GRADE). Correções em relação ao caderno, com o PDF e as páginas relidos: (1) a frase sobre RMG "Durante o período da garantia…" é do texto da Bora Investir de 07/07/2026, não do glossário de 2024 (o glossário traz a parte "fundos próprios dos cotistas"); (2) a frase do gestor sobre as permutas, completa, diz que esses fluxos não devem ser tratados como "não recorrentes, **como ganhos de capital**": o próprio relatório usa ganho de capital como exemplo de não recorrente, ao lado de "ganho de capital recorrente" na estratégia. Banco: B4, B11, B15, B17, B23 e a checagem 2. Decisão do dono em aberto (GRADE D8: "ganho de capital conta como recorrente?"): **aplicada por recomendação (dono avalia)** a proposta da GRADE, "a aula ensina as opções e não escolhe": mostra as duas leituras e manda fazer as duas contas. Também aplicadas por recomendação: D2 (aula AF7 dentro do módulo), D6, D7; e a convenção dos exemplos em soma simples (ver aula 7.2). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** dois fundos lado a lado, "Fundo X" e "Fundo Y", cada um com um aviso: "pagou R$ 1,00 por cota este mês". Embaixo, uma pergunta: "e no mês que vem?". Um dos avisos vira, mostrando o verso: "R$ 0,25 vieram da venda de um imóvel".

**NARRAÇÃO:**
Dois fundos pagaram um real por cota este mês. Os dois vão pagar um real no mês que vem? Não dá para saber olhando o provento. Um deles pode estar repassando aluguel, que volta todo mês. O outro pode estar repassando o lucro da venda de um prédio, que não volta. Esta aula ensina a separar as duas rendas, e a refazer o DY só com a que se repete.

### 2. O conceito: a renda que volta e a que não volta (≈ 1 min 55 s)

**TELA:** duas colunas. "Recorrente (volta porque o fundo continua dono do ativo)": "aluguel (tijolo)", "juros e correção dos CRIs (papel)", "rendimento do caixa aplicado". "Não recorrente (entra uma vez, ou por prazo marcado)": "ganho na venda de um imóvel", "ganho na venda de CRIs ou de cotas de outros FIIs", "multa de inquilino que saiu antes", "renda mínima garantida (RMG), que acaba no prazo". Uma faixa no meio: "fronteira: contrato antigo com aluguel acima do mercado → recorrente até vencer". Embaixo, à parte: "amortização: não é renda (aula 6.7)". Depois, as duas fórmulas: "DY de tela = proventos de 12 meses ÷ preço" e "DY recorrente = (proventos de 12 meses − a parte paga com renda não recorrente) ÷ preço".

**NARRAÇÃO:**
**Renda recorrente** é a que se repete porque o fundo continua dono do ativo que a gera. O aluguel, num fundo de tijolo. Os juros e a correção dos títulos de crédito imobiliário, os CRIs, num fundo de papel. E o rendimento do dinheiro em caixa.
**Renda não recorrente** entra uma vez, ou por um prazo marcado, e acaba. O lucro na venda de um imóvel. O ganho na venda de CRIs ou de cotas de outros fundos, comum nos fundos de papel e nos fundos de fundos. A multa de um inquilino que saiu antes do fim do contrato. E a renda mínima garantida, que você vai conhecer no aprofundamento.
Um caso de fronteira: um contrato antigo, com aluguel acima do que o mercado paga hoje, é recorrente, mas só até vencer. Na renegociação, o aluguel pode cair.
E a amortização, como você viu no módulo seis, nem renda é: é capital voltando.
Daí, duas contas. O **DY de tela**, o da aula anterior: tudo o que o fundo pagou sobre o preço. E o **DY recorrente**: tire do que foi pago a parte que veio de renda que não se repete, e divida pelo preço. O primeiro diz o que o fundo pagou. O segundo, o que ele consegue continuar pagando.

### 3. Exemplo real: o ganho escondido na receita (≈ 1 min 40 s)

**TELA:** o relatório do MXRF11 de outubro de 2026. Página 4, tabela de resultado: "Resultado: R$ 55,40 milhões · ÷ 567,2 milhões de cotas ≈ R$ 0,098 por cota · Distribuído: R$ 0,095". Uma lupa na nota de rodapé: "CRI: considera … ganhos e perdas de capital". Página 3, comentário do gestor, sublinhado: "alienações … com ganho de capital de R$ 3,7 milhões". A conta, passo a passo: "55,40 − 3,7 = 51,70 milhões" → "÷ 567,2 milhões de cotas ≈ R$ 0,091 por cota" → "pagou R$ 0,095 → ≈ 104% do resultado recorrente". Etiqueta: "conta aproximada: o imposto sobre o ganho está nas despesas". Rodapé: "Fundos.NET, relatório id 1399950, lido em 15/12/2026 · caso de estudo, não recomendação".

**NARRAÇÃO:**
O caso do curso, outubro de 2026. A tabela do relatório mostra resultado de cinquenta e cinco milhões e quatrocentos mil reais: perto de nove centavos e oito décimos por cota. O fundo pagou nove e meio. Parece folgado: pagou menos do que ganhou.
Agora, as duas leituras da aula sete ponto um. No comentário do gestor: no mês, o fundo vendeu CRIs com **ganho de capital** de três milhões e setecentos mil reais. Na nota de rodapé da tabela: a receita de CRI considera, além dos juros, os ganhos e perdas de capital. O ganho está dentro do resultado.
Tire o ganho: cinquenta e um milhões e setecentos mil, divididos por quinhentos e sessenta e sete milhões de cotas, dá uns nove centavos e um décimo por cota. Abaixo dos nove e meio pagos. Por essa leitura, o fundo pagou cerca de cento e quatro por cento do resultado recorrente naquele mês.
A conta é aproximada, porque o imposto sobre o ganho está dentro das despesas. Mas a direção é clara: o mês que parecia folgado só fechou com a venda.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado: "separar o recorrente: você vê o que o fundo consegue repetir". Do outro: "dá trabalho: comentário, notas, seções por estratégia", "às vezes o relatório não separa", "a leitura conservadora pode deixar de fora um fundo que gira a carteira com competência".

**NARRAÇÃO:**
Separar o recorrente dá trabalho: ler o comentário, as notas e as seções do relatório, e às vezes o relatório simplesmente não separa. E a leitura mais conservadora tem um custo: ela pode deixar de fora um fundo bom, que ganha dinheiro comprando e vendendo títulos com competência, mês após mês.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "na planilha, uma coluna a mais: 'ganho de capital ou outra renda não recorrente no mês (R$ por cota)' · some 12 meses".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: na planilha da aula sete ponto um, crie uma coluna para a renda não recorrente do mês, em reais por cota. Em doze meses, você vê quanto do provento dependeu dela.

### 6. Aprofundando (≈ 5 min 45 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · os tipos de renda que não se repetem", "A2 · as duas contas: DY de tela e DY recorrente", "A3 · onde achar o não recorrente no relatório", "A4 · quem diz o que é recorrente", "A5 · 'DY real' × taxa real, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: renda que volta, renda que não volta, e o DY refeito só com a primeira. Agora, cinco partes: cada tipo de renda que não se repete, as contas com um exemplo inteiro, onde procurar no relatório, quem decide o que é recorrente, e uma confusão de nomes que pega muita gente.

#### A1 — Os tipos de renda que não se repetem

**TELA:** cinco cartões, cada um com "de onde vem" e "quando acaba". "1 · Venda de imóvel: o fundo vende por mais do que pagou e distribui o lucro → acaba quando acabar o lucro (e o imóvel já saiu)". "2 · Venda de CRIs ou de cotas de FIIs: ganho de capital no mercado → depende de vender bem". "3 · Multa de inquilino: rescisão antes do prazo → uma vez [análise]". "4 · Renda mínima garantida (RMG): vendedor ou construtora garante um valor por um tempo → acaba no prazo; às vezes paga com dinheiro dos próprios cotistas". "5 · Fronteira: contrato acima do mercado → recorrente até vencer [análise]". Rodapé: "Bora Investir, 07/07/2026 e glossário, 14/06/2024".

**NARRAÇÃO:**
Um por um.
A **venda de um imóvel**. O fundo vende um prédio por mais do que pagou e distribui o lucro, muitas vezes repartido por vários meses. O portal de educação da B3 lembra que isso eleva o DY temporariamente. E o imóvel saiu: o aluguel dele também.
A **venda de CRIs ou de cotas de outros fundos**. É o ganho de capital do caso. Depende de achar comprador a um bom preço, o que muda com o mercado.
A **multa** de um inquilino que devolveu o imóvel antes do prazo: entra uma vez.
A **renda mínima garantida**, ou RMG. Quando um fundo compra um imóvel novo, ou ainda em obra, o vendedor ou a construtora às vezes garante um valor por mês, por um tempo combinado. Durante a garantia, o fundo recebe esse valor, alugado ou não o imóvel. Quando ela acaba, o provento passa a depender do aluguel de verdade. E um detalhe que o glossário da B3 registra: nos fundos de desenvolvimento, esses pagamentos podem vir de recursos dos próprios cotistas. Às vezes, é o seu dinheiro voltando com outro nome.
E a fronteira: o contrato acima do mercado, recorrente até vencer.

#### A2 — As duas contas: DY de tela e DY recorrente

**TELA:** o exemplo do caderno, marcado "[exemplo]". "Fundo A: cota R$ 100 · pagou R$ 1,00 por mês, 12 meses". "1 · DY de tela = 12 × 1,00 ÷ 100 = 12%". "2 · relatório: aluguéis − despesas = R$ 0,80 por cota por mês · os outros R$ 0,20 = lucro da venda de um galpão (R$ 2,40 por cota, repartido em 12 meses)". "3 · DY recorrente = 12 × 0,80 ÷ 100 = 9,6%". "4 · contra a régua (CDI líquido 11,60%, aula 3.10): tela +0,4 ponto · recorrente −2,0 pontos". Depois, a regra para quando o relatório não separa: uma tabela de três meses [exemplo] com "provento" e "resultado recorrente" e a coluna "use o menor": "0,90 × 0,85 → 0,85", "0,90 × 0,93 → 0,90", "0,90 × 0,88 → 0,88".

**NARRAÇÃO:**
Um exemplo inteiro, com um fundo inventado. A cota custa cem reais, e o fundo pagou um real por mês durante um ano.
DY de tela: doze reais sobre cem, doze por cento.
O relatório mostra que os aluguéis, menos as despesas, deram oitenta centavos por cota por mês. Os outros vinte centavos vieram do lucro com a venda de um galpão, dois reais e quarenta por cota, repartidos em doze meses.
DY recorrente: doze vezes oitenta centavos, nove e sessenta sobre cem, nove vírgula seis por cento.
Agora compare com a régua do módulo três, o CDI líquido de onze vírgula seis por cento, na mesma conta, a soma simples. Pelo DY de tela, o fundo paga quatro décimos de ponto acima da régua. Pelo recorrente, dois pontos **abaixo**. Quando o lucro da venda acabar, ou o provento cai para perto de oitenta centavos, ou o fundo vende outro imóvel.
E se o relatório não separar as rendas? Uma regra conservadora: mês a mês, use o **menor** valor entre o provento e o resultado recorrente do mês. Se o fundo pagou noventa centavos e o resultado recorrente foi oitenta e cinco, conte oitenta e cinco. Se o resultado foi maior que o provento, conte o provento, que é o que chegou a você.

#### A3 — Onde achar o não recorrente no relatório

**TELA:** o mapa de blocos da aula 7.1, com três blocos acesos. "Comentário do gestor (bloco 2): procure 'venda', 'alienação', 'ganho de capital', 'multa', 'renda mínima garantida', 'RMG'". "Notas de rodapé da tabela de resultado (bloco 3): o que cada receita 'considera'". "Seções por estratégia (bloco 9): de onde vem cada parte da renda (FIIs, permutas, imóveis)". Um quarto item: "aviso de rendimentos: amortização em bloco separado (aula 6.7)". No caso: "p. 3: ganho de R$ 3,7 milhões · p. 4, nota (1): CRI considera ganhos e perdas de capital · p. 4, nota (2): IR sobre ganho de capital nas despesas".

**NARRAÇÃO:**
Onde procurar, com o mapa do relatório da aula sete ponto um.
No **comentário do gestor**, procure palavras: venda, alienação, ganho de capital, multa, renda mínima garantida. É ali que o gestor conta o que vendeu e quanto ganhou.
Nas **notas de rodapé** da tabela de resultado. Elas dizem o que cada receita inclui. No caso, a nota mostrou que o ganho estava somado à receita de CRI, e a outra nota, que o imposto sobre ele estava nas despesas.
Nas **seções por estratégia**, perto do fim do relatório. Num fundo que mistura títulos, cotas de outros fundos e participações em obras, cada parte tem a sua seção, e a renda de cada uma vem explicada ali.
E no aviso de rendimentos, a amortização em bloco separado, como no módulo seis.
Se nada disso separar, use a regra do menor valor, e anote que a conta é aproximada.

#### A4 — Quem diz o que é recorrente

**TELA:** duas citações do mesmo relatório do caso, lado a lado. Página 3: "potencial relevante de ganho de capital recorrente via operações no mercado secundário". Página 24, sobre as permutas: "tais fluxos não devem ser enquadrados como esporádicos, ou não recorrentes, como ganhos de capital". Embaixo, duas leituras. "Versão do gestor: girar a carteira é estratégia; o ganho se repete". "Leitura conservadora: recorrente = juros, correção e aluguel; ganho de venda fica fora; janela de 12 meses". Uma caixa: "faça as duas contas e veja quanto muda · qual leitura usar é decisão em aberto". Ao lado, um termômetro de mercado: "out/2026: juros subindo, mês ruim para vender títulos".

**NARRAÇÃO:**
Quem decide o que é recorrente? No caso do curso, o próprio relatório fala de dois jeitos.
Numa página, o gestor descreve a estratégia do fundo como tendo potencial relevante de **ganho de capital recorrente**, comprando e vendendo títulos no mercado. Noutra, defendendo que a renda das participações em obras é recorrente, ele diz que ela não deve ser tratada como não recorrente, **como ganhos de capital**. Ou seja: aqui, o ganho de capital é o exemplo do que não se repete.
A versão do gestor pode estar certa para quem gira a carteira bem e com regularidade. Só que um ganho que depende de **vender bem** some quando o mercado vai mal. E outubro de 2026 foi um mês de juros subindo, ruim para vender títulos.
A leitura conservadora conta como recorrente só juros, correção e aluguel, e olha doze meses, porque renda de participação em obra é irregular por natureza.
Este curso não escolhe por você: qual leitura usar é uma decisão em aberto. O método é fazer **as duas contas** e ver quanto a conclusão muda.

#### A5 — "DY real" × taxa real, e as crenças erradas

**TELA:** dois nomes que se confundem. "DY recorrente (há quem chame de 'DY real'): tira do provento o que não se repete". "Taxa real (aula 1.4): tira a inflação do rendimento". Uma seta: "num fundo de CRIs atrelados à inflação, dá para aplicar os dois: primeiro tira o não recorrente, depois a inflação (o módulo volta a isso na aula da carteira de CRIs)". Depois, três frases que ganham ✗: "se o fundo pagou, é renda", "o gestor disse que é recorrente, então é", "RMG é aluguel".

**NARRAÇÃO:**
Uma confusão de nomes. Há quem chame o DY recorrente de "DY real". Neste curso, ele se chama **recorrente**, para não confundir com **taxa real**, a do módulo um, que é o ganho acima da inflação. São cortes diferentes: o recorrente tira o que não se repete; a taxa real tira a inflação. Num fundo de títulos corrigidos pela inflação, dá para fazer os dois cortes, um depois do outro. Uma aula adiante neste módulo mostra esse segundo corte.
Agora, as crenças erradas.
"Se o fundo pagou, é renda." Um fundo de shoppings bem conhecido pagou acima da renda recorrente por cerca de vinte e nove meses, repondo a reserva com venda de imóveis, e cortou o provento em novembro de 2026. A aula sobre a régua de fôlego, adiante, conta o caso inteiro.
"O gestor disse que é recorrente, então é." É a versão dele. Faça a conta sem o ganho.
"Renda mínima garantida é aluguel." É uma garantia com prazo, às vezes paga com dinheiro dos próprios cotistas.

### 7. Com a IA (≈ 1 min 35 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: classificar rendas e calcular o DY recorrente. Depois, o aprofundamento: achar o não recorrente num relatório de verdade e fazer as duas leituras.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Classifique como recorrente ou não recorrente: juros de CRI, lucro na venda de um imóvel, RMG de 18 meses, multa de rescisão, aluguel de contrato de 8 anos acima do mercado. Depois calcule o DY de tela e o recorrente: cota R$ 80, provento R$ 0,75 por mês, dos quais R$ 0,15 de RMG." A resposta aparece. Marcas: "RMG não recorrente ✓"; "contrato acima do mercado: 'recorrente' sem a ressalva 'até vencer' ✗"; "DY recorrente 9,0% ✓"; "somou a RMG porque 'paga todo mês' ✗". Lista "confira": "1 · a RMG ficou fora", "2 · a fronteira tem ressalva", "3 · refaça as contas".

**NARRAÇÃO:**
Dê à IA uma lista de rendas para classificar e um exemplo para calcular. Confira três pontos. A renda mínima garantida tem de sair do recorrente: o erro típico é mantê-la "porque paga todo mês". O contrato acima do mercado precisa da ressalva "até vencer". E refaça as duas contas: no exemplo da tela, o DY de tela dá onze vírgula vinte e cinco, e o recorrente, nove por cento.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Este é o relatório gerencial de um FII [anexe o PDF]. Procure, com página, ganhos de capital, vendas, multas e RMG no comentário do gestor, nas notas de rodapé e nas seções por estratégia. Quanto do resultado do mês veio daí?" Confira: "citou nota de rodapé e comentário, com página ✓; 'não há renda não recorrente' sem citar as notas ✗; confundiu amortização com ganho de capital ✗". "2 · Faça o DY recorrente pelas duas leituras: a do gestor e a conservadora." Confira: "duas contas lado a lado ✓; escolheu uma e disse que é 'a correta' ✗".

**NARRAÇÃO:**
Dois pedidos do aprofundamento.
Primeiro, anexe um relatório e peça à IA para procurar renda não recorrente nos três lugares da aula, sempre com a página. Desconfie de um "não há" sem citação das notas de rodapé; e de quem confunde amortização com ganho de capital.
Segundo, peça as duas leituras lado a lado. Se a IA escolher uma e disser que é a correta, ela decidiu por você uma questão que está em aberto. O que você quer dela é a conta, não o veredito.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: resultado × distribuição e a regra dos 95%".

**NARRAÇÃO:**
Resumindo: o provento mostra o que o fundo pagou; o DY recorrente, o que ele consegue repetir. Procure o não recorrente no comentário, nas notas e nas seções por estratégia, e, na dúvida, faça as duas contas.
Na próxima aula, a outra metade da pergunta "a renda vai continuar?": o fundo está pagando mais ou menos do que ganha, e o que a lei exige dele.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Uma cota custa R$ 120. O fundo pagou R$ 1,20 por mês nos últimos 12 meses; R$ 0,30 por mês vieram do lucro da venda de um imóvel. Calcule o DY de tela e o recorrente e compare os dois com um CDI líquido de 11,60%. *(→ A2)*
2. Você quer saber se o resultado de um mês incluiu ganho com a venda de títulos. Em que três lugares do relatório você procura? *(→ A3)*
3. O gestor escreve que o ganho de capital do fundo é "recorrente, porque faz parte da estratégia". Como você trata esse ganho na sua conta? *(→ A4)*

<details><summary>Respostas</summary>

1. Tela: 14,40 ÷ 120 = **12,0%** (+0,4 ponto sobre a régua). Recorrente: 12 × 0,90 = 10,80 ÷ 120 = **9,0%** (−2,6 pontos). (A2)
2. No comentário do gestor (vendas, "ganho de capital"), nas notas de rodapé da tabela de resultado (o que cada receita "considera") e nas seções por estratégia. (A3)
3. Faz as duas contas: com o ganho (versão do gestor) e sem ele (leitura conservadora), olhando 12 meses, e vê quanto a conclusão muda. Qual leitura usar é decisão em aberto. (A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício do módulo, parte 1: DY recorrente × DY de tela de um FII (≈ 40 min, fora do vídeo)

> Exercício do módulo 7 (GRADE). Segue a trilha **exemplo resolvido → gêmeo → novo**. A parte 2, a ficha completa de um FII com todas as métricas do módulo, fica para a última aula do módulo.

- **Exemplo resolvido:** o Fundo A (A2) e o caso MXRF11 (§3).
- **Gêmeo:** a pergunta P4 do banco desta aula, com outros números.
- **Novo:** escolha um FII do IFIX (caso de estudo, não recomendação) e pegue o último relatório gerencial e os avisos de 12 meses no Fundos.NET (aula 6.12 A1; aula 5.7 A3).
  1. Calcule o DY de tela de 12 meses na soma simples, com o preço de hoje (aula 7.2 A1, A2).
  2. No comentário do gestor, nas notas de rodapé e nas seções por estratégia, procure venda de imóvel, de CRI ou de cotas, multa e RMG. Quanto do provento veio daí, em R$ por cota? (A1, A3; aula 7.1 A1, A3)
  3. Calcule o DY recorrente. Se o relatório não separar, use a regra do menor valor, mês a mês (A2).
  4. Se o gestor chamar algum ganho de "recorrente", faça as duas contas (A4).
  5. Compare os dois DYs com o CDI líquido de hoje, na mesma conta, e anote a diferença em pontos (A2; aula 3.10 A1; aula 7.2 A2).

## Frase-resumo

> **O provento mostra o que o fundo pagou; o DY recorrente, o que ele consegue repetir. Procure o não recorrente no comentário, nas notas e nas seções por estratégia e, na dúvida, faça as duas contas.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Renda recorrente | a que se repete porque o fundo continua dono do ativo: aluguel, juros e correção de CRIs, caixa aplicado |
| Renda não recorrente | a que entra uma vez ou por prazo marcado: venda de ativo, multa, renda mínima garantida |
| Ganho de capital | lucro na venda de um ativo (imóvel, CRI, cota de outro FII) acima do que o fundo pagou |
| Renda mínima garantida (RMG) | valor mensal garantido pelo vendedor ou pela construtora por um prazo; acaba no fim da garantia |
| DY de tela | proventos de 12 meses ÷ preço, com tudo o que foi pago |
| DY recorrente | proventos de 12 meses, menos a parte paga com renda não recorrente, ÷ preço |
| Regra do menor valor | quando o relatório não separa: em cada mês, conte o menor entre o provento e o resultado recorrente |
| Leitura conservadora | conta como recorrente só juros, correção e aluguel; olha 12 meses |
| Fundo de desenvolvimento | FII que constrói imóveis para vender ou alugar; a RMG é comum nele |
