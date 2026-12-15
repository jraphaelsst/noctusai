# Aula 6.11 — Por que FII é renda variável (e o IFIX)

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 6 · FII I: o que é |
| Duração-alvo | ~8,8 min de narração (≈ 1.541 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno refuta por escrito "FII é renda fixa" com os quatro pontos que separam os dois (valor combinado e vencimento, renda combinada, garantia, como sair) e com dois casos reais de 2026 (a cota cai; a renda cai); explica por que "o Tesouro também cai" não iguala os dois (o título tem vencimento, a cota não); explica o que é o IFIX (índice de retorno total da B3, carteira teórica, não um fundo) e o usa para separar o movimento de um fundo do movimento do mercado; e sabe que, por variar, o FII precisa pagar mais que a régua (o prêmio). |
| Pré-requisito | Aulas 6.6 (renda mensal e regra semestral) e 3.6 (marcação a mercado; levar ao vencimento, → aula 3.6 A2, A5); usa juros sobem, preço cai (→ aula 2.4 A4), a régua e o prêmio (→ aula 3.10 A4), FGC (→ aula 2.8 A1), o dia de pânico de 26/10/2026 (→ aula 4.5 §3) e a taxa de performance (→ aula 5.3 A3) |
| Fontes (internas, não narradas) | Caderno `M6-fii-o-que-e.md` §5 (tabela renda fixa × FII; casos: IFIX −5,68% em 26/10/2026 sem nenhum dos 97 fundos em alta; corte do MXRF11 de R$ 0,10 para R$ 0,095 em out/2026; julgamento "o Tesouro também cai, mas tem vencimento"; prêmio) e §5.1 (IFIX: índice da B3, desempenho médio das cotas de FII, carteira teórica, retorno total; três usos), §8.1 (o que se abre mão), §8.4 (frase-resumo do módulo, que a GRADE deixa nesta aula), banco Q19, Q20, Q21 · **B3, página do IFIX**, https://www.b3.com.br/pt_br/market-data-e-indices/indices/indices-de-segmentos-e-setoriais/indice-de-fundos-de-investimentos-imobiliarios-ifix.htm (lido 2026-12-15 pelo caderno): "índice de retorno total", desempenho médio das cotas de FII negociados na bolsa · **Lei 8.668/1993**, art. 10 parágrafo único (95% do lucro em caixa, semestral), https://www.planalto.gov.br/ccivil_03/leis/l8668.htm (lido 2026-12-15) · **B3, COTAHIST 2026**, https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2026.ZIP (lido 2026-12-15): MXRF11 fechou a R$ 9,44 em 23/10/2026 (sexta antes do segundo turno), R$ 9,11 em 26/10 e R$ 8,55 em 14/12/2026 (−9,4% de 23/10 a 14/12); no período houve duas datas-com de R$ 0,095 (30/10 e 30/11; avisos do Fundos.NET ids 1365016 e 1397211, https://fnet.bmfbovespa.com.br/fnet/publico/downloadDocumento?id=1365016 e ?id=1397211, lidos 2026-12-15) · `02-metodo-de-analise-fii.md` §6 (corte de R$ 0,10 para R$ 0,095; inflação baixa apertou o resultado), §7 (gross-up e "não é maçã com maçã"), §9 (papel × tijolo com juros: só menção) · regras do manual de índices da B3 (pesos, entrada, rebalanceamento): **não abertas nesta aula** (de propósito) · existência hoje de ETF que copie o IFIX: **[não verificado]** (a aula não afirma) · número de fundos do IFIX muda a cada carteira: "97" é o de 26/10/2026 (caderno; M7 §7) |
| Caso real | Dois fatos de 2026. A cota cai: em 26/10/2026, primeiro pregão depois do segundo turno, o IFIX caiu 5,68% e nenhum dos 97 fundos do índice subiu; o MXRF11 foi de R$ 9,44 (23/10) a R$ 8,55 (14/12), −9,4%, pagando no caminho dois rendimentos de R$ 0,095. A renda cai: em outubro de 2026 o MXRF11 baixou o rendimento mensal de R$ 0,10 para R$ 0,095 por cota. Caso de estudo, não recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Traz do caderno M6 o §5 e o §5.1, o §8.1 e a frase-resumo do módulo (§8.4), e as Q19, Q20 e Q21. Correção de fato em relação ao caderno: o caderno dizia "MXRF11 caiu 9,5% entre 26/10 e 14/12"; pelo COTAHIST, a queda de 9,4% é de 23/10 (último fechamento antes da eleição) a 14/12; de 26/10 a 14/12 foi −6,1%; e o período inclui duas datas-com de R$ 0,095. O IFIX como benchmark de carteira fica para o módulo 17 (só mencionado); o prêmio em detalhe, para o módulo 7. Formato novo do roteiro (dono, 2026-12-15). Decisões aplicadas por recomendação (dono avalia): D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um extrato com doze linhas iguais: "rendimento FII · R$ 0,10 por cota" em todos os meses. Uma etiqueta: "paga todo mês". Pergunta: "então é renda fixa?".

**NARRAÇÃO:**
Um fundo imobiliário deposita um rendimento todo mês, quase sempre parecido. Por isso muita gente o chama de renda fixa. Não é. Esta aula mostra, com dois fatos de 2026, o que separa os dois, e apresenta o termômetro que mostra quando o problema é do seu fundo e quando é de todos: o IFIX.

### 2. O conceito: o que é combinado e o que não é (≈ 1 min 55 s)

**TELA:** duas colunas, "Renda fixa (Tesouro, CDB)" e "FII". Quatro linhas acendem uma a uma. "Valor: combinado, com vencimento · FII: sem vencimento; vale o que alguém pagar hoje". "Renda: taxa combinada · FII: depende de aluguéis e juros, que mudam". "Garantia: Tesouro Nacional; CDB pelo FGC até o limite · FII: nenhuma". "Sair: o Tesouro recompra todo dia útil · FII: precisa de comprador na bolsa". Embaixo, o IFIX: "índice da B3 · média das cotas dos FIIs · conta preço + rendimentos · régua, não fundo".

**NARRAÇÃO:**
Renda fixa é um empréstimo com as regras escritas antes, como você viu no módulo três. Quatro coisas estão combinadas.
O **valor**: o título tem vencimento e um valor a pagar nele. O FII não tem vencimento: a cota vale o que alguém pagar na bolsa naquele dia.
A **renda**: na renda fixa, a taxa é combinada. No FII, a renda vem de aluguéis e de juros de dívidas imobiliárias, que podem cair.
A **garantia**: o Tesouro tem o governo atrás; o CDB tem o FGC até o limite. O FII não tem garantia nenhuma.
A **saída**: o Tesouro recompra o título todo dia útil. A cota de FII só sai se houver comprador.
E o "paga todo mês"? É costume. A lei manda distribuir pelo menos noventa e cinco por cento do lucro em caixa por semestre, como você viu na aula de como o dinheiro chega. Pagar todo mês é escolha do fundo, não promessa.
Por isso o FII é **renda variável**: variam o preço e a renda.
Para acompanhar essa variação existe o **IFIX**, o índice de fundos imobiliários da B3. Ele mostra o desempenho médio das cotas dos FIIs negociados na bolsa, somando a variação do preço e os rendimentos pagos. É uma carteira teórica: uma régua, não um fundo que se compra.

### 3. Exemplo real: a cota cai, a renda cai (≈ 1 min 25 s)

**TELA:** dois painéis. "A cota cai · 26/10/2026, primeiro pregão depois do segundo turno: IFIX −5,68% · 97 fundos no índice, nenhum subiu". Abaixo, uma linha do MXRF11: "23/10: R$ 9,44 → 26/10: R$ 9,11 → 14/12: R$ 8,55 · −9,4% · no caminho, dois rendimentos de R$ 0,095". "A renda cai · MXRF11, outubro de 2026: rendimento de R$ 0,10 → R$ 0,095 por cota (−5%)". Rodapé: "B3 (COTAHIST 2026), Fundos.NET · caso de estudo, não recomendação".

**NARRAÇÃO:**
Dois fatos de 2026.
O primeiro: a cota cai. Em vinte e seis de outubro, o dia seguinte ao segundo turno da eleição, o IFIX caiu cinco vírgula sessenta e oito por cento num único pregão, e nenhum dos noventa e sete fundos do índice subiu. Você já viu esse dia no módulo quatro, pelo lado da liquidez. Aqui, olhe o preço: o MXRF onze, um fundo grande que acompanha o curso como caso de estudo, fechou a nove e quarenta e quatro na sexta anterior e chegou a oito e cinquenta e cinco em catorze de dezembro. Nove vírgula quatro por cento a menos, mesmo pagando dois rendimentos no caminho.
O segundo: a renda cai. Em outubro, o mesmo fundo baixou o rendimento mensal de dez centavos para nove centavos e meio por cota. Cinco por cento a menos de renda, de um mês para o outro, sem nenhuma quebra de contrato, porque não havia contrato de renda.
Nenhum título de renda fixa levado ao vencimento faz isso.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado: "renda isenta (nas condições da lei)", "imóveis grandes com pouco dinheiro", "gestão profissional". Do outro: "valor combinado", "garantia", "vencimento", "decidir sobre os imóveis", "sair quando quiser pelo preço que quiser".

**NARRAÇÃO:**
Com o FII, você troca a previsibilidade da renda fixa, com valor combinado, garantia e vencimento, por renda isenta, acesso a imóveis grandes com pouco dinheiro e gestão profissional. E aceita que o preço e a renda variam, que você não decide sobre os imóveis e que sair depende de ter comprador.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "antes de comprar um FII, pergunte: 'se a cota cair 10% e a renda cair 5% no mesmo ano, eu vendo?'. Se a resposta for sim, o dinheiro está no lugar errado".

**NARRAÇÃO:**
Um teste rápido, raciocínio nosso: antes de comprar, imagine a cota dez por cento mais barata e a renda cinco por cento menor no mesmo ano, como em 2026. Se isso faria você vender, esse dinheiro está no lugar errado.

### 6. Aprofundando (≈ 5 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · 'o Tesouro também cai'", "A2 · por que a renda varia", "A3 · o IFIX por dentro", "A4 · usar o IFIX: o fundo ou o mercado?", "A5 · o prêmio, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: o FII não tem valor, renda, garantia nem saída combinados, e o IFIX mede a média. Agora, cinco partes: a objeção do Tesouro, por que a renda varia, o IFIX por dentro, como usá-lo, e o prêmio, com as crenças erradas.

#### A1 — "O Tesouro também cai"

**TELA:** dois gráficos lado a lado. À esquerda, o preço de um Tesouro IPCA+ que cai depois da eleição e, no fim, sobe até o valor combinado no vencimento (uma linha pontilhada que puxa o preço). À direita, a cota de um FII sem linha de chegada: o gráfico continua para a direita, sem vencimento. Legenda: "título: marcado a mercado até o vencimento · cota: marcada a mercado para sempre".

**NARRAÇÃO:**
A objeção mais comum é verdadeira pela metade: o Tesouro também cai. Você viu no módulo três que o título é marcado a mercado e caiu no mesmo dia da eleição.
A diferença é o vencimento. O título tem uma data em que paga o valor combinado. Quem leva até lá recebe a taxa contratada, por pior que tenha sido o caminho.
A cota de FII não tem essa data. Ela vive marcada a mercado para sempre. Não existe um dia em que o preço "volta" garantido. Se você precisar vender num mês ruim, vende pelo preço do mês ruim.

#### A2 — Por que a renda varia

**TELA:** três setas que puxam a renda para baixo, com o tipo de fundo ao lado. "Aluguel: imóvel vazio, inquilino que não paga, renegociação para baixo (tijolo)". "Juros: devedor que atrasa; inflação ou CDI menor reduz a correção (papel)". "Caixa: o fundo distribui acima do que ganha e usa a reserva; quando ela acaba, o rendimento cai". Um cartão do caso: "MXRF11: inflação baixa apertou o resultado; corte de R$ 0,10 → R$ 0,095 (relatório gerencial, out/2026)".

**NARRAÇÃO:**
A renda do FII é o que sobra do que os ativos pagam. Ela muda por três caminhos.
No fundo de tijolo, o aluguel: um imóvel que fica vazio, um inquilino que deixa de pagar, um contrato renegociado para baixo.
No fundo de papel, os juros: um devedor que atrasa, ou uma correção menor. Boa parte das dívidas que esses fundos compram é corrigida pela inflação ou pelo CDI. Se a inflação do mês vem baixa, entra menos dinheiro. Foi o motivo que o gestor do MXRF onze deu para o corte de outubro.
E o caixa. Como a regra da distribuição é semestral, o fundo pode pagar um pouco mais do que ganhou em alguns meses, usando uma reserva, para deixar o rendimento estável. Quando a reserva acaba, o rendimento cai de uma vez. O módulo sete ensina a ver isso antes, comparando o resultado com a distribuição.

#### A3 — O IFIX por dentro

**TELA:** a página do IFIX no site da B3, desenhada. Três etiquetas. "Índice de retorno total: preço + rendimentos". "Carteira teórica: uma lista de FIIs com pesos, refeita de tempos em tempos". "Não é fundo: não se compra o IFIX; um ETF (aula 5.6) é o tipo de fundo que copia índices [se existe um do IFIX hoje: não verificado]". Uma conta [exemplo]: "dia em que as cotas não mudam e os fundos pagam 0,9% de rendimento: o IFIX sobe ~0,9%; um índice só de preço ficaria parado".

**NARRAÇÃO:**
O IFIX é calculado pela B3. Três ideias.
Primeira: é um índice de **retorno total**. Ele soma a variação do preço das cotas com os rendimentos pagos, como se cada rendimento fosse reinvestido. Se num mês as cotas não mudam de preço e os fundos pagam perto de um por cento, o IFIX sobe perto de um por cento. Um índice só de preço ficaria parado.
Segunda: é uma **carteira teórica**. A B3 escolhe uma lista de fundos, dá um peso a cada um e refaz a lista de tempos em tempos. As regras completas, de peso e de entrada, estão no manual de índices da B3. Por isso o número de fundos muda: em vinte e seis de outubro eram noventa e sete.
Terceira: é uma **régua**, não um produto. Você não compra o IFIX. Um ETF, o tipo de fundo que copia um índice e que você viu na aula dos tipos de fundo, seria outra coisa: um produto com taxas próprias, não a régua.

#### A4 — Usar o IFIX: o fundo ou o mercado?

**TELA:** três usos, cada um com uma conta. "1 · separar o fundo do mercado [exemplo]: IFIX −2,0% no dia; seu fundo −1,4% → caiu menos que a média; problema geral". "2 · comparar: 'quanto renderam os FIIs no ano?' = variação do IFIX no ano". "3 · taxa de performance: muitos fundos usam o IFIX como índice de referência (aula 5.3)". Um aviso: "um dia não conclui nada; o módulo 7 ensina as três conferências de uma queda".

**NARRAÇÃO:**
Para que o IFIX serve a quem começa? Três usos.
O primeiro: **separar o seu fundo do mercado**. Se, num dia, o IFIX caiu dois por cento e o seu fundo caiu um vírgula quatro, ele caiu menos que a média. A causa provável é algo que atinge todos, como os juros ou uma eleição, e não algo só dele. Quando todos caem juntos, como em vinte e seis de outubro, nenhum dos noventa e sete subindo, o movimento é do mercado. Cuidado, porém: um dia não conclui nada. O módulo sete ensina a investigar uma queda com calma.
O segundo: **comparar**. O IFIX responde a pergunta "quanto renderam os fundos imobiliários, em média, nesse período?".
O terceiro: a **taxa de performance**. Muitos fundos cobram performance sobre o que renderem acima do IFIX, como você viu na aula das taxas.
Usar o IFIX como régua de uma carteira inteira é assunto do último módulo do curso.

#### A5 — O prêmio, e as crenças erradas

**TELA:** a régua da aula 3.10: "CDI líquido · Tesouro IPCA+ líquido". Acima dela, uma faixa "prêmio = rendimento do FII − régua (mesmo critério)". Uma frase: "variar custa: o FII precisa pagar mais que a régua". Depois, quatro frases que ganham ✗: "FII é renda fixa, porque paga todo mês"; "FII é renda passiva garantida"; "isento é sem risco"; "se a cota caiu, o fundo piorou".

**NARRAÇÃO:**
Se o FII varia e a renda fixa não, por que alguém fica com o FII? Porque ele precisa pagar **mais** que a régua do módulo três. A diferença é o **prêmio**: rendimento do fundo menos a régua, comparando líquido com líquido. O módulo sete ensina a fazer essa conta e a julgar se o prêmio paga o risco.
Agora, as crenças erradas.
"FII é renda fixa, porque paga todo mês." Pagar todo mês é costume; o valor, a renda, a garantia e a saída não são combinados.
"FII é renda passiva garantida." Nenhuma garantia: em 2026, o mesmo fundo teve a cota e a renda em queda.
"Isento é sem risco." Isenção é sobre imposto, não sobre risco.
"Se a cota caiu, o fundo piorou." Pode ter sido o mercado inteiro. Olhe o IFIX antes de concluir.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: pedir a comparação entre FII e renda fixa e caçar o que ela simplifica. Depois, o aprofundamento: usar o IFIX para ler uma queda.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Compare um FII com um título do Tesouro em quatro pontos: valor e vencimento, renda, garantia e como sair. Depois diga se FII é renda fixa ou variável, e por quê." A resposta aparece. Marcas: "os quatro pontos ✓"; "renda variável ✓"; "'FII é renda fixa porque paga todo mês' ✗"; "'renda passiva garantida' ✗"; "'o FGC cobre' ✗". Lista "confira": "1 · os quatro pontos"; "2 · nenhuma garantia"; "3 · sem vencimento".

**NARRAÇÃO:**
Peça a comparação nos quatro pontos e a classificação.
Confira três coisas. Os quatro pontos têm de aparecer. Se a IA disser que o FII tem garantia, ou que o FGC cobre, errou: o FGC não cobre fundos. E, se ela usar expressões como "renda passiva garantida", corrija: é exatamente a crença que esta aula desmonta.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Num dia, o IFIX caiu 3,1% e o meu fundo caiu 2,2%. O que isso diz? Seja cuidadoso." Confira: "caiu menos que a média; provável causa geral ✓; diz que um dia não basta ✓; 'o fundo é ruim, venda' ✗". "2 · Explique o IFIX: o que mede, se inclui rendimentos e se posso comprá-lo." Confira: "retorno total ✓; carteira teórica ✓; 'é um fundo que junta todos os FIIs' ✗; inventou o número de fundos ou um peso sem fonte ✗".

**NARRAÇÃO:**
Dois pedidos do aprofundamento.
Primeiro, dê os números de um dia e peça a leitura. Uma boa resposta compara com o IFIX, aponta uma causa geral provável e diz que um dia não basta para concluir. Se a IA mandar vender, ela pulou o raciocínio.
Segundo, peça a explicação do IFIX. Confira: retorno total, carteira teórica, não é um fundo. Um erro típico é chamar o IFIX de "fundo que junta todos os FIIs"; outro é citar o número de fundos ou um peso sem fonte e sem data. O número muda a cada carteira nova.

### 8. Fechamento (≈ 30 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: onde achar os dados e como classificar um fundo".

**NARRAÇÃO:**
Resumindo: FII é sociedade num conjunto de imóveis ou de dívidas imobiliárias. A renda costuma ser mensal e isenta, mas o preço e a renda variam, por isso ele é renda variável. E o IFIX mostra se a variação é do seu fundo ou de todos.
Na próxima aula, a última do módulo, você vai abrir os documentos de um fundo de verdade e classificá-lo sozinho.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Num dia, o IFIX caiu 4,3% e quase todos os fundos do índice caíram. O seu fundo caiu 2,9%. O que esses números dizem, e o que você ainda não sabe? *(→ A4, §3)*
2. Um colega diz: "o Tesouro também caiu na eleição, então FII e Tesouro são a mesma coisa". Responda. *(→ A1)*
3. Um fundo paga R$ 1,00 por cota há dois anos, todo mês. Você pode contar que vai continuar? *(→ §2, A2)*

<details><summary>Respostas</summary>

1. Queda generalizada indica movimento de mercado (algo que atinge todos, como juros); seu fundo caiu menos que a média. Ainda não sabe se há problema específico do fundo: um dia não conclui; é preciso investigar (módulo 7). (A4, §3)
2. O Tesouro levado ao vencimento paga o combinado; a cota de FII não tem vencimento nem valor combinado, vive marcada a mercado para sempre. (A1)
3. Não: a renda não é combinada; depende de aluguéis, juros e da reserva, e a lei só exige 95% do lucro em caixa por semestre. Pagar igual por dois anos é histórico, não promessa. (§2, A2)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

Refutar por escrito "FII é renda fixa" (exercício do módulo 6, GRADE, parte 2).

1. Escreva um parágrafo de até 10 linhas respondendo a um amigo que diz "FII é renda fixa, porque paga todo mês". Use os quatro pontos de §2 e A1.
2. Inclua dois casos reais: um em que a cota cai e outro em que a renda cai. Pode usar os de §3, ou achar outros: o rendimento no aviso de rendimentos de um fundo, mês a mês, no Fundos.NET (aula 5.7 A3), e o preço da cota no home broker ou numa tela de cotação (aula 4.3 A1). Anote data e fonte.
3. Feche com o IFIX: diga como ele ajudaria o seu amigo a separar a queda do fundo da queda do mercado (A4).

## Frase-resumo

> **FII é sociedade num conjunto de imóveis ou de dívidas imobiliárias: a renda costuma ser mensal e isenta, mas o preço e a renda variam, por isso é renda variável; e o IFIX mostra se a variação é do seu fundo ou de todos.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Renda fixa | investimento com regras de pagamento combinadas antes (taxa, vencimento) |
| Renda variável | investimento cujo preço e cuja renda não são combinados |
| Vencimento | a data em que o título paga o valor combinado; a cota de FII não tem |
| IFIX | índice da B3 que mede o desempenho médio das cotas de FII |
| Índice de retorno total | índice que soma a variação do preço e os rendimentos pagos |
| Carteira teórica | lista de ativos com pesos usada para calcular um índice; não se compra |
| Movimento de mercado | variação que atinge quase todos os ativos ao mesmo tempo |
| Prêmio | quanto um investimento paga acima da régua, no mesmo critério |
| Benchmark (índice de referência) | o índice usado como régua de comparação |
