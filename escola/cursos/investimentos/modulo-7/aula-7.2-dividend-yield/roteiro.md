# Aula 7.2 — Dividend yield: a conta e por que engana

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · FII II: métricas e documentos |
| Duração-alvo | ~9,4 min de narração (≈ 1.647 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno calcula o dividend yield (DY) de um FII pela soma simples e pela conta composta, sabe qual usou e por que a diferença importa; acha os 12 proventos nos avisos e soma só o rendimento; explica por que o DY sobe quando o preço cai e por que um DY alto pode ser aviso, não presente; diferencia DY passado (12 meses) de DY projetado (último provento × 12) e sabe que o DY depende do preço usado (fechamento do mês, preço de hoje, valor patrimonial); e refuta "DY alto = fundo bom" e "existe um DY mínimo". |
| Pré-requisito | Aula 7.1 (o yield da capa e o do informe mensal, → aula 7.1 A3, A2); usa taxas equivalentes e a conta composta (→ aula 1.2 A1), o aviso de rendimentos (→ aula 6.6 A4), somar só o rendimento (→ aula 6.7 A5) e por que a renda e a cota variam (→ aula 6.11 A2) |
| Fontes (internas, não narradas) | Caderno `M7-metricas-de-fii.md` §1 (GRADE: "§1 DY → 7.2"): definição "pagou em 12 meses ÷ preço", exemplo R$ 1,14 ÷ R$ 8,88 = 12,8%, crença "DY alto = fundo bom", "o DY sobe sozinho quando o preço cai", "DY de 18% pode ser aviso", pergunta certa (recorrente?); §4.1 (GRADE: "§4.1 DY simples × composto → 7.2 (a conta) e 7.7 (no prêmio)"): soma simples 12 × 0,095 = 1,14 ÷ 8,53 = 13,4%; composta (1 + 0,095 ÷ 8,53)¹² − 1 ≈ 14,2%; o relatório faz "1,07%" ao mês virar "13,62%" ao ano; diferença ~0,8 ponto; "compare tudo na mesma conta e diga qual usou"; objetivo O1; banco B1; checagem 1 · **Relatório Gerencial MXRF11, outubro/2026**, Fundos.NET id 1399950, https://fnet.bmfbovespa.com.br/fnet/publico/exibirDocumento?id=1399950&cvm=true (relido 2026-12-15): rendimento R$ 0,095; yield mensal 1,07%; yield anualizado 13,62%; preço de fechamento R$ 8,88; "Distribuição média por cota" de 12 meses R$ 0,0991 (p. 4) · **Bora Investir (B3)**, "Existe um dividend yield mínimo para investir em FIIs?", Lana Santos (Clube FII), 07/07/2026, https://borainvestir.b3.com.br/tipos-de-investimentos/renda-variavel/fundos-investimento/existe-um-dividend-yield-minimo-para-investir-em-fiis/ (lido 2026-12-15): DY = distribuído ÷ preço × 100; não há DY mínimo fixo que sirva a todos os fundos (depende do segmento, do risco, dos juros e do objetivo); "um rendimento elevado pode ser consequência da queda no preço da cota", "um sinal de alerta"; "O dividend yield alto nem sempre significa renda recorrente"; venda de imóveis eleva "temporariamente o dividend yield"; yield on cost usa o preço médio · **Res. CVM 175**, Anexo III, Suplemento I, nota 3 (lido 2026-12-15): o "Dividend Yield do Mês de Referência" do informe mensal = rendimentos declarados por cota ÷ valor patrimonial da cota do último dia útil do mês anterior · preço do MXRF11 em 15/12/2026, R$ 8,53 (`10`, retrato de 15/12/2026) · `02` §3 (DY: armadilha de yield; não há DY mínimo universal) · `05` §4c (DY sobre o preço 12,84%) · `10` (DY 12m 13,9% e projetado 14,2%, composto) · contas a partir desses números: **[análise]** · exemplos com fundos inventados: **[exemplo]** |
| Caso real | O provento de R$ 0,095 do MXRF11 em outubro de 2026, em três preços e duas contas: a R$ 8,88 (fechamento de outubro) dá 12,8% na soma simples e 13,62% na composta, que é o "yield anualizado" da capa do relatório; a R$ 8,53 (15/12/2026) dá 13,4% e 14,2%. O mesmo fundo, o mesmo provento, quatro números. Caso de estudo, não recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Reescreve o caderno M7 §1 e a conta do §4.1 no formato módulo → aulas (a parte do §4.1 que é o prêmio fica para a 7.7). Novo: DY passado × projetado e o DY do informe mensal sobre o valor patrimonial (Res. CVM 175, Supl. I). Banco: B1 (como P1) e checagem 1 (como P2); B7 vai para a 7.7. **Decisão aplicada por recomendação (dono avalia):** DY simples × composto (GRADE D8, decisão do dono em aberto: "a aula ensina as opções e não escolhe"): a aula ensina as duas contas e a regra "compare na mesma conta e diga qual usou"; os exemplos do módulo usam a **soma simples** como convenção de trabalho (como `05` §4c e o caderno §4.2), com o composto mostrado ao lado quando a fonte usa composto; não é regra da carteira (o padrão da carteira e dos benchmarks é assunto do módulo 17). Também aplicadas por recomendação: D2 (aula AF7 dentro do módulo), D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma lista de fundos num site, ordenada por uma coluna "DY 12m": "18,4% · 17,7% · 16,9% · … · 12,2%". Um dedo aponta o primeiro. Um balão: "o melhor é o de cima?".

**NARRAÇÃO:**
Abra qualquer site de fundos imobiliários e você verá uma coluna chamada DY, ordenada do maior para o menor. A tentação é clicar no primeiro. Esta aula mostra como esse número é calculado, por que o mesmo fundo pode ter quatro DYs diferentes, e por que o do topo da lista muitas vezes é um aviso.

### 2. O conceito: quanto o fundo paga sobre o preço (≈ 1 min 45 s)

**TELA:** a fórmula, grande: "DY = proventos de 12 meses ÷ preço da cota". Um exemplo [exemplo]: "pagou R$ 0,80 por mês × 12 = R$ 9,60 · cota a R$ 80 → DY = 9,60 ÷ 80 = 12%". Depois, a mesma conta com a cota caindo: "cota a R$ 64 → 9,60 ÷ 64 = 15%". Uma etiqueta: "o fundo não pagou um centavo a mais".

**NARRAÇÃO:**
**Dividend yield**, ou DY, é o rendimento em dinheiro que um fundo paga, comparado com o preço da cota. A conta mais comum: some os proventos dos últimos doze meses e divida pelo preço da cota.
Um exemplo inventado. Um fundo pagou oitenta centavos por mês durante um ano: nove reais e sessenta por cota. A cota custa oitenta reais. Nove e sessenta divididos por oitenta: doze por cento.
Agora a parte importante. Suponha que a cota caia para sessenta e quatro reais, e o fundo continue pagando o mesmo. Nove e sessenta divididos por sessenta e quatro: quinze por cento. O DY subiu três pontos, e o fundo não pagou um centavo a mais.
O DY tem o preço no **denominador**, a parte de baixo da conta. Quando o preço cai, o DY sobe sozinho. E o preço costuma cair porque o mercado viu algum problema. Por isso, um DY muito alto pode ser um **aviso**, não um presente.
A pergunta certa não é "quanto ele paga?", mas "de onde vem esse dinheiro, e vai continuar?". As próximas aulas respondem a ela.

### 3. Exemplo real: um provento, quatro DYs (≈ 1 min 30 s)

**TELA:** o provento do MXRF11 de outubro de 2026, "R$ 0,095 por cota", no centro. Uma tabela de dois por dois. Colunas: "a R$ 8,88 (fechamento de out/2026)" e "a R$ 8,53 (15/12/2026)". Linhas: "soma simples: 12 × 0,095 = R$ 1,14 ÷ preço" → "12,8%" e "13,4%"; "composta: (1 + 0,095 ÷ preço)¹² − 1" → "13,62% (o 'yield anualizado' da capa)" e "14,2%". Uma chave ao lado da linha de baixo: "supõe que cada provento é reinvestido rendendo o mesmo". Rodapé: "relatório gerencial MXRF11 out/2026, Fundos.NET id 1399950, lido em 15/12/2026 · caso de estudo, não recomendação".

**NARRAÇÃO:**
O fundo que acompanha o curso pagou nove centavos e meio por cota em outubro de 2026. Vamos calcular o DY projetado: esse provento, repetido por doze meses.
Doze vezes nove e meio: um real e quatorze por ano. Com a cota a oito e oitenta e oito, o fechamento de outubro, dá doze vírgula oito por cento. Com a cota a oito e cinquenta e três, em meados de dezembro, treze vírgula quatro.
Agora, a conta que o relatório faz. Ele pega o rendimento do mês, um vírgula zero sete por cento, e o **compõe** por doze meses, como juros sobre juros: treze vírgula sessenta e dois por cento. Com o preço de dezembro, a mesma conta composta dá quatorze vírgula dois.
Mesmo fundo, mesmo provento, quatro números: de doze vírgula oito a quatorze vírgula dois. A diferença entre o maior e o menor, mais de um ponto, é maior que muita vantagem que se discute entre fundos. Por isso, um DY sem a conta e sem o preço não diz quase nada.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado: "DY: um número só, fácil de comparar, já pronto em qualquer site". Do outro: "não diz de onde vem a renda", "muda com o preço", "muda com a conta", "olha para trás". Etiqueta: "bom para começar a pergunta, ruim para terminar".

**NARRAÇÃO:**
O DY é popular porque é simples: um número, pronto, fácil de pôr numa lista. O preço dessa simplicidade é que ele não diz de onde vem a renda, muda com o preço e com a conta, e olha para o passado. É um bom número para **começar** uma pergunta, e um péssimo número para terminá-la.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "ao anotar um DY, anote junto: a conta (simples ou composta), o preço usado e a data · DY sem essas três coisas não entra na planilha".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: nunca anote um DY sozinho. Anote junto a conta, simples ou composta, o preço que você usou e a data. Sem essas três coisas, dois DYs não podem ser comparados.

### 6. Aprofundando (≈ 5 min 20 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · os 12 proventos: onde achar e o que somar", "A2 · soma simples × composta", "A3 · por que o DY sobe quando o preço cai", "A4 · DY passado, DY projetado e em que preço", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: proventos de doze meses sobre o preço, e o mesmo fundo com vários DYs. Agora, cinco partes: de onde tirar os proventos, as duas contas passo a passo, a mecânica do preço, as variações do DY que você vai encontrar, e as crenças erradas.

#### A1 — Os 12 proventos: onde achar e o que somar

**TELA:** doze avisos de rendimento empilhados, um por mês, cada um com "rendimento" em verde e, num deles, "amortização" em cinza. A soma: "some só o rendimento (aula 6.7)". Um quadro [exemplo]: "11 meses com rendimento de R$ 0,62 + 1 mês com rendimento de R$ 0,62 e amortização de R$ 1,50" → "soma certa: 12 × 0,62 = R$ 7,44" → "soma errada: R$ 8,94". Ao lado, um atalho: "relatório gerencial, tabela de resultado, coluna 12 meses: 'distribuição média por cota' (no caso: R$ 0,0991 × 12 ≈ R$ 1,19)".

**NARRAÇÃO:**
O DY de doze meses precisa dos doze proventos. A fonte oficial são os avisos de rendimentos no Fundos.NET, um por pagamento, como você aprendeu no módulo seis.
Duas regras. Primeira: some só o **rendimento**. Se algum mês teve amortização, ela é capital voltando, não renda. No exemplo da tela, somar a amortização inflaria a renda do ano de sete e quarenta e quatro para oito e noventa e quatro.
Segunda: confira que são doze pagamentos mesmo. Um fundo que mudou a data de pagamento pode ter onze ou treze avisos num ano.
Um atalho: muitos relatórios trazem, na tabela de resultado, a distribuição média por cota nos doze meses. No caso do curso, nove vírgula nove um centavos por mês, cerca de um real e dezenove no ano. Use o atalho para conferir a sua soma, não para substituí-la.

#### A2 — Soma simples × composta

**TELA:** dois caminhos, lado a lado, com o mesmo exemplo [exemplo]: "provento R$ 0,62 por mês · cota R$ 60". Caminho 1, "soma simples": "12 × 0,62 = R$ 7,44 → 7,44 ÷ 60 = 12,40% ao ano · é o que você recebe se gastar cada provento". Caminho 2, "composta": "0,62 ÷ 60 = 1,0333% ao mês → (1 + 0,010333)¹² − 1 = 13,12% ao ano · supõe reinvestir cada provento rendendo o mesmo". Embaixo: "diferença: 0,72 ponto · regra: compare sempre na mesma conta e diga qual usou". Uma etiqueta: "convenção dos exemplos deste módulo: soma simples".

**NARRAÇÃO:**
Há duas formas de transformar um provento mensal em DY anual.
Na **soma simples**, você multiplica o provento por doze e divide pelo preço. No exemplo da tela, sessenta e dois centavos por mês, cota a sessenta reais: sete e quarenta e quatro por ano, doze vírgula quatro por cento. É o que você recebe de fato se gastar cada provento.
Na **conta composta**, você primeiro acha a taxa do mês, um vírgula zero três por cento, e depois a compõe por doze meses, juros sobre juros, como na aula de taxas equivalentes do módulo um: um mais a taxa, elevado a doze, menos um. Dá treze vírgula um. Ela supõe que cada provento é reinvestido, rendendo a mesma taxa.
Nenhuma das duas está errada. São perguntas diferentes. O erro é **misturar**: comparar o DY composto de um fundo com o DY simples de outro, ou o composto de um fundo com uma taxa que foi calculada de outro jeito.
A regra deste curso: compare sempre na mesma conta, e diga qual usou. Nos exemplos deste módulo, a conta de trabalho é a soma simples. Quando a fonte usar a composta, como o relatório do caso, mostramos as duas.

#### A3 — Por que o DY sobe quando o preço cai

**TELA:** um gráfico de duas linhas, [exemplo], ao longo de oito meses: "provento por cota: R$ 0,62, reto" e "preço: de R$ 60 caindo a R$ 48". Uma terceira linha, a do DY, sobe de "12,4%" para "15,5%". Depois, o mesmo gráfico com uma quarta linha: "provento cortado no 9º mês: R$ 0,50" e o DY voltando para "12,5%". Etiqueta: "o mercado costuma cortar o preço antes de o fundo cortar o provento".

**NARRAÇÃO:**
Por que um DY alto pode ser aviso? Acompanhe o exemplo da tela.
O fundo paga sessenta e dois centavos todo mês. O preço começa em sessenta e cai, mês a mês, até quarenta e oito. O provento não mudou, então o DY sobe de doze vírgula quatro para quinze vírgula cinco por cento. No site, o fundo sobe na lista.
Por que o preço caiu? Talvez o mercado tenha visto um problema: um inquilino saindo, um devedor atrasando, o fundo pagando mais do que ganha. No nono mês, o problema chega ao provento: corte para cinquenta centavos. O DY volta a doze e meio. Quem comprou pelo DY alto comprou a promessa de uma renda que já estava acabando.
É um padrão comum, mas não uma lei. O preço também pode cair por motivos que não são do fundo, como a alta dos juros, que você viu no módulo seis. A aula final deste módulo ensina a separar as duas coisas. O que vale agora: DY alto é um **convite para investigar**, nunca uma conclusão.

#### A4 — DY passado, DY projetado e em que preço

**TELA:** uma ficha com três versões do DY do caso, todas na soma simples, a R$ 8,53 (15/12/2026). "DY de 12 meses (passado): média de R$ 0,0991 × 12 ≈ R$ 1,19 ÷ 8,53 ≈ 13,9%". "DY projetado (último provento × 12): R$ 1,14 ÷ 8,53 ≈ 13,4%". Uma seta entre os dois: "o provento caiu de R$ 0,10 para R$ 0,095 → o projetado fica abaixo do passado". Depois, três preços para o mesmo provento: "preço de hoje", "preço de fechamento do mês (capa do relatório)", "valor patrimonial (informe mensal da CVM)". E uma quarta: "yield on cost: sobre o seu preço médio".

**NARRAÇÃO:**
Você vai encontrar o DY em versões diferentes. Saiba qual está lendo.
O **DY de doze meses** olha para trás: a soma do que o fundo pagou no último ano. O **DY projetado** pega o último provento e o repete por doze meses. No caso, a média dos últimos doze meses foi de quase dez centavos, e o último pagamento, nove e meio, porque o fundo cortou o provento. Resultado: treze vírgula nove de DY passado contra treze vírgula quatro de projetado, ambos na soma simples, com o preço de dezembro. Quando o provento muda, os dois se afastam.
Depois, o **preço** usado. O preço de hoje, o de fechamento do mês do relatório, ou o valor patrimonial, como no formulário mensal da CVM que você viu na aula anterior. E há o "yield on cost", que usa o seu preço médio de compra: ele diz quanto **você** recebe sobre o que pagou, mas não serve para comparar fundos nem para decidir hoje.
Para decidir, a referência é o preço de **hoje**.

#### A5 — As crenças erradas

**TELA:** quatro frases que ganham ✗. "DY alto = fundo bom". "Existe um DY mínimo que todo FII deve pagar". "O DY da lista é comparável entre todos os fundos". "DY é o que eu vou receber daqui para a frente". Cada uma com a correção ao lado. Rodapé: "Bora Investir, 07/07/2026".

**NARRAÇÃO:**
Quatro crenças erradas.
"DY alto é fundo bom." O DY sobe quando o preço cai, e pode estar inflado por uma renda que não se repete, como a venda de um imóvel. Um texto do portal de educação da própria B3 lembra que rendimento elevado pode ser consequência da queda da cota e é um sinal de alerta.
"Existe um DY mínimo." O mesmo texto diz que não há um piso que sirva para todo fundo: depende do tipo de fundo, do risco, dos juros e do seu objetivo. A comparação certa é com a régua do módulo três, e a aula do prêmio, adiante, faz essa conta.
"O DY da lista é comparável." Só se todos usarem a mesma conta, o mesmo período e o mesmo tipo de preço.
"DY é o que vou receber." O DY de doze meses é passado. O futuro depende de a renda continuar, que é o assunto da próxima aula.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: calcular um DY e dizer qual conta usou. Depois, o aprofundamento: as duas contas, os proventos do ano e o preço certo.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Um FII pagou R$ 0,62 por cota por mês nos últimos 12 meses e a cota está a R$ 60. Qual o DY? Diga a conta que usou." A resposta aparece. Marcas: "12,4% (soma simples) ✓"; "13,1% sem dizer que é composto ✗"; "'é um ótimo DY, vale comprar' ✗". Lista "confira": "1 · refaça a conta", "2 · ela disse se é simples ou composta?", "3 · ignorou qualquer conselho de compra".

**NARRAÇÃO:**
Dê à IA o provento e o preço, e peça o DY dizendo a conta usada. Confira três pontos. Refaça a conta. Veja se ela disse se é simples ou composta; muitas respostas dão o composto sem avisar. E ignore qualquer frase do tipo "é um ótimo DY, vale comprar": o DY sozinho não sustenta essa conclusão.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Aqui estão os 12 avisos de rendimento de um FII [cole os valores; um mês tem amortização]. Calcule o DY de 12 meses e o DY projetado, na soma simples, com a cota de hoje." Confira: "somou só o rendimento ✓; somou a amortização ✗; usou o preço de um site sem dizer a data ✗". "2 · Este FII tem DY de 17%, o maior da lista. É bom?" Confira: "pergunta por que o preço caiu e de onde vem a renda ✓; 'sim, rende mais' ✗".

**NARRAÇÃO:**
Dois pedidos do aprofundamento.
Primeiro, cole os doze avisos e peça o DY de doze meses e o projetado, na soma simples, com o preço de hoje. Confira se ela somou só o rendimento; um erro comum é somar a amortização. E confira o preço: se ela buscou um preço sozinha, pergunte de que dia.
Segundo, pergunte se um DY de dezessete por cento é bom. A resposta que vale a pena devolve perguntas: por que o preço caiu, e de onde vem a renda. Se ela responder "sim, rende mais", ela repetiu a crença errada desta aula.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: renda que se repete e renda que não se repete".

**NARRAÇÃO:**
Resumindo: o DY é o provento de doze meses sobre o preço. Ele sobe quando o preço cai, muda com a conta e com o preço usado, e olha para trás. Compare sempre na mesma conta, e trate um DY alto como convite para investigar.
Na próxima aula, a primeira investigação: separar a renda que se repete da que entrou uma vez só.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Um FII paga R$ 1,10 por cota por mês e a cota está a R$ 110. Calcule o DY na soma simples e diga se o composto fica acima ou abaixo. *(→ A2)*
2. Dois fundos aparecem numa lista: A com DY de 13,8% e B com 12,9%. Antes de dizer que A paga mais, que três coisas você precisa saber sobre os dois números? *(→ A2, A4)*
3. A cota de um fundo caiu de R$ 95 para R$ 76 em seis meses, e o provento mensal ficou igual. O DY subiu. Isso é uma boa notícia? *(→ §2, A3)*

<details><summary>Respostas</summary>

1. 12 × 1,10 = R$ 13,20 ÷ 110 = **12,0%**. O composto fica acima: (1 + 0,01)¹² − 1 ≈ 12,7%. (A2)
2. A conta (simples ou composta), o período (12 meses passados ou projetado) e o preço usado (hoje, fechamento do mês ou valor patrimonial), com a data. Só com os três iguais a comparação vale. (A2, A4)
3. Não necessariamente. O DY subiu porque o preço caiu (o fundo não pagou mais). É um convite para investigar por que o preço caiu e se a renda vai continuar. (§2, A3)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Escolha um fundo imobiliário do IFIX (caso de estudo, não recomendação) e, no Fundos.NET, ache os avisos de rendimentos dos últimos 12 meses (aula 6.6 A4; aula 5.7 A3).
2. Some só o rendimento (A1; aula 6.7 A5). Confira com a "distribuição média por cota" do relatório, se houver (A1; aula 7.1 A1).
3. Calcule o DY de 12 meses e o DY projetado, na soma simples, com o preço de hoje; anote a conta, o preço e a data (A2, A4, §5).
4. Calcule o DY projetado também na conta composta e anote a diferença em pontos (A2).
5. Compare com o yield da capa do último relatório e explique a diferença (preço, conta, período) (A4; aula 7.1 A3).

## Frase-resumo

> **O DY é o provento de 12 meses sobre o preço: sobe quando o preço cai, muda com a conta e com o preço usado, e olha para trás. Compare sempre na mesma conta, e trate um DY alto como convite para investigar.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Dividend yield (DY) | proventos de 12 meses ÷ preço da cota |
| Soma simples | provento mensal × 12 ÷ preço; o que você recebe se gastar cada provento |
| Conta composta | taxa do mês composta por 12 meses, (1 + taxa)¹² − 1; supõe reinvestir os proventos |
| DY de 12 meses | DY com os proventos pagos no último ano (olha para trás) |
| DY projetado | último provento × 12 ÷ preço (supõe que ele se repete) |
| Yield on cost | provento sobre o seu preço médio de compra; não serve para comparar fundos |
| Armadilha de yield | DY alto porque o preço caiu ou porque entrou uma renda que não se repete |
| Denominador | a parte de baixo de uma fração; no DY, o preço |
