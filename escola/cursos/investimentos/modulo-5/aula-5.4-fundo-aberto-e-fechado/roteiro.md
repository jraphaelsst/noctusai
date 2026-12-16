# Aula 5.4 — Fundo aberto × fechado

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 5 · Fundos: a estrutura |
| Duração-alvo | ~9,2 min de narração (≈ 1.607 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno explica a diferença entre classe aberta (admite resgate: o fundo devolve o dinheiro pelo valor da cota) e fechada (não admite resgate: só se sai vendendo a cota a outro investidor, na bolsa, pelo preço que alguém pagar); lê o calendário de um resgate (pedido, conversão, pagamento, carência) e calcula o valor recebido; sabe que o fundo aberto também pode limitar ou suspender resgates (barreiras, fechamento para resgates); explica por que fundos de imóveis são fechados; compara o preço de bolsa de um fundo fechado com o valor patrimonial da cota; e refuta "fundo aberto devolve sempre na hora" e "fundo fechado prende o dinheiro". |
| Pré-requisito | Aulas 5.1 (cota e valor da cota, → aula 5.1 §2, A2) e 4.5 (liquidez na bolsa, → aula 4.5 §2, A2); usa mercado primário e secundário (→ aula 4.1 §2) e liquidez no tempo e no preço (→ aula 2.5 A1) |
| Fontes (internas, não narradas) | GRADE: "a escrever (Res. CVM 175)" · caderno `M6-fii-o-que-e.md` §1 (o FII é "condomínio fechado, sem resgate"; ponte para 6.1) · **Res. CVM 175, texto consolidado**, https://conteudo.cvm.gov.br/cvm_institucional/export/sites/cvm/legislacao/resolucoes/anexos/100/resol175consolid.pdf (lido 2026-12-15): art. 3º, III (amortização: pagamento a todos os cotistas de parcela do valor das cotas, "sem redução do número de cotas"); art. 5º, § 7º ("aberta: a classe cujo regulamento admite que as cotas sejam resgatadas"; "fechada: a classe cujo regulamento não admite o resgate de cotas"); art. 16 (cota de classe aberta não pode ser cedida ou transferida, salvo exceções como decisão judicial, sucessão, partilha); art. 17 (cotas de classe fechada transferidas por termo de cessão ou "negociação em mercado organizado"); art. 19 (emissão em classe aberta pelo valor da cota do dia ou do dia seguinte); art. 20 (emissão em classe fechada pelo valor definido na assembleia ou pelo método do regulamento); art. 40 (resgate: o regulamento fixa os prazos entre pedido, conversão e pagamento; conversão "pelo valor da cota do dia na data de conversão"; pagamento em até 5 dias úteis da conversão, salvo regras específicas; carência "com ou sem rendimento"; multa de 0,5% do valor por dia de atraso, paga pelo administrador); art. 41 (barreiras aos resgates: o gestor pode limitar resgates a uma fração do PL, conforme parâmetros do regulamento, com fato relevante); art. 44 (fechamento da classe para resgates em iliquidez excepcional, com fato relevante; acima de 5 dias úteis, assembleia em até 15 dias para decidir reabertura, cisão, liquidação ou resgate em ativos); art. 70, III (assembleia delibera emissão de novas cotas em classe fechada); Anexo Normativo I, art. 50 (renda fixa pode calcular a cota para liquidar o resgate no mesmo dia) e Suplemento B, item 4 (lâmina: "carência", "conversão das cotas", "pagamento dos resgates", "deve-se incluir tanto o período de conversão quanto o prazo para o pagamento"); Anexo Normativo V, art. 5º (ETF: classe "em regime aberto", com cotas "admitidas à negociação no mercado secundário"), arts. 12 e 13 (integralização e resgate com a carteira de ativos; "lotes mínimo e máximo de ativos financeiros para emissão ou resgate") · **Res. CVM 175, Anexo Normativo III**, art. 3º ("as classes de cotas dos FII devem ser constituídas em regime fechado"), https://conteudo.cvm.gov.br/export/sites/cvm/legislacao/resolucoes/anexos/100/resol175consolid_Anexo03.pdf (lido 2026-12-15) · **CVM, Dados Abertos, cadastro de classes**, https://dados.cvm.gov.br/dados/FI/CAD/DADOS/registro_fundo_classe.zip (15/12/2026, lido 2026-12-15): classes ativas de fundos financeiros (FIF): 21.065 abertas e 3.496 fechadas; de FII: 1.227 fechadas e 2 abertas (campo de forma de condomínio; 169 sem o campo preenchido) · **CVM, Dados Abertos, informe mensal FII 2026** (lido 2026-12-15): MXRF11, out/2026, valor patrimonial da cota R$ 9,163862 · **B3, COTAHIST anual 2026**, https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2026.ZIP (lido 2026-12-15): MXRF11, pregão de 30/10/2026, fechamento R$ 8,88, 82.311 negócios, volume R$ 31,2 milhões · conta "8,88 ÷ 9,16 − 1 ≈ −3,1%": nossa · "fundo de imóvel é fechado porque imóvel não se vende em dias para pagar resgates": **[análise]** a partir dos arts. 41 e 44 · calendários de resgate (D+0, D+30, D+1): **[exemplo]**, prazos inventados para ilustrar; os de verdade estão na lâmina de cada fundo |
| Caso real | Dois números do mesmo fundo fechado no mesmo dia: em 30/10/2026, a cota do MXRF11 fechou na B3 a R$ 8,88, enquanto o informe mensal de outubro declarava valor patrimonial de R$ 9,16 por cota, cerca de 3% abaixo. Quem quis sair naquele dia recebeu o preço da bolsa, não o valor patrimonial. E, no cadastro da CVM em 15/12/2026, 1.227 classes de FII estão registradas como fechadas. Caso de estudo, não recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita do zero sobre a Res. CVM 175 (a GRADE marca "a escrever"). Ponte para 6.1 (o FII como fundo fechado). Formato novo do roteiro (dono, 2026-12-15). Decisões aplicadas por recomendação (dono avalia): D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** duas portas de saída. Na primeira, um guichê: "devolvemos o valor da cota". Na segunda, uma feira cheia de gente: "venda a sua cota para outra pessoa". Pergunta: "por qual porta você sai do seu fundo?".

**NARRAÇÃO:**
Entrar num fundo é fácil. A pergunta que pouca gente faz antes é: como eu saio? Em alguns fundos, você pede o dinheiro de volta ao próprio fundo. Em outros, o fundo não devolve nada: você precisa achar alguém que compre a sua cota. É a diferença entre fundo aberto e fundo fechado.

### 2. O conceito: resgatar × vender (≈ 1 min 50 s)

**TELA:** dois fluxos. "Aberto: você → pedido de resgate → o fundo cancela as suas cotas → paga pelo valor da cota do dia da conversão". "Fechado: você → ordem de venda na bolsa → outro investidor compra → você recebe o preço do negócio; as cotas continuam existindo". Rodapé: "Res. CVM 175, art. 5º, § 7º · FII: sempre fechado (Anexo III, art. 3º)".

**NARRAÇÃO:**
A regra da CVM define as duas portas numa linha.
No fundo **aberto**, o regulamento admite **resgate**: você pede, o fundo cancela as suas cotas e devolve o dinheiro pelo valor da cota, aquele patrimônio dividido pelas cotas da aula cinco ponto um. Para isso, o gestor vende ativos ou usa o caixa. Quase todos os fundos de renda fixa, de ações e multimercado que um banco oferece são abertos. Para entrar, você aplica e o fundo cria cotas novas para você.
No fundo **fechado**, o regulamento **não** admite resgate. O fundo não devolve o seu dinheiro antes do fim. Para sair, você **vende** a cota para outro investidor, em geral na bolsa, pelo preço que alguém aceitar pagar naquele momento. As cotas continuam existindo; só trocam de dono. Para entrar, você compra de outro investidor ou participa de uma emissão de cotas novas.
Os fundos imobiliários, foco deste curso, são obrigatoriamente fechados. Por isso a liquidez na bolsa, do módulo quatro, é a porta de saída deles.

### 3. Exemplo real: o valor da cota e o preço da cota, no mesmo dia (≈ 1 min 25 s)

**TELA:** dois mostradores lado a lado, 30/10/2026. "Valor patrimonial da cota (informe mensal de outubro): R$ 9,16". "Preço de fechamento na B3: R$ 8,88". Uma seta: "≈ 3% abaixo". Embaixo: "82.311 negócios · R$ 31,2 milhões no dia". Uma faixa: "cadastro da CVM, 15/12/2026: 1.227 classes de FII fechadas · 21.065 classes de fundos financeiros abertas". Rodapé: "CVM, Dados Abertos; B3, COTAHIST · caso de estudo, não recomendação".

**NARRAÇÃO:**
Olhe o mesmo fundo das aulas anteriores, o MXRF onze, num mesmo dia: trinta de outubro de 2026.
O informe mensal de outubro diz que cada cota valia, pelo patrimônio, nove reais e dezesseis centavos. Na bolsa, no fechamento daquele dia, a cota foi negociada a oito e oitenta e oito: uns três por cento abaixo.
Quem precisou sair naquele dia não recebeu nove e dezesseis. Recebeu oito e oitenta e oito, porque num fundo fechado não existe resgate: existe venda, pelo preço que o comprador paga. Houve comprador, mais de oitenta mil negócios naquele dia, mas o preço foi o da bolsa.
No cadastro da CVM, quase todos os fundos imobiliários estão registrados como fechados. Entre os fundos financeiros, a maioria é aberta.

### 4. O que você abre mão (≈ 35 s)

**TELA:** uma balança com dois pratos. "Aberto: sai pelo valor da cota · mas espera o prazo de resgate, e o fundo pode limitar resgates em crise". "Fechado: sai na hora em que houver comprador · mas pelo preço da bolsa, que pode ficar acima ou abaixo do valor patrimonial".

**NARRAÇÃO:**
No aberto, você sai pelo valor da cota, mas espera o prazo de resgate, e, numa crise, o fundo pode limitar ou suspender os resgates. No fechado, você pode sair no mesmo dia, se houver comprador, mas pelo preço da bolsa, que pode estar acima ou abaixo do que a cota vale pelo patrimônio. Nenhum dos dois dá as duas coisas ao mesmo tempo: rapidez e o valor cheio.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "antes de entrar, leia como se sai: prazo de resgate (aberto) ou liquidez na bolsa (fechado)".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: antes de entrar, leia como se sai. No aberto, o prazo de resgate na lâmina. No fechado, a liquidez da cota na bolsa. Dinheiro que você pode precisar no mês que vem não combina com nenhuma porta estreita.

### 6. Aprofundando (≈ 5 min 30 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · o calendário do resgate", "A2 · quando o fundo aberto segura a porta", "A3 · por que existe fundo fechado", "A4 · entrar e sair do fundo fechado", "A5 · casos de fronteira, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: no aberto, resgate pelo valor da cota; no fechado, venda pelo preço da bolsa. Agora, cinco partes: o calendário de um resgate, quando o aberto segura a porta, por que existem fundos fechados, como entrar e sair de um fechado, e os casos de fronteira, com as crenças erradas.

#### A1 — O calendário do resgate

**TELA:** uma linha do tempo, marcada "[exemplo]". "Dia do pedido (D+0)" → "conversão (D+30): as cotas são canceladas pelo valor da cota desse dia" → "pagamento (D+31): o dinheiro cai na conta". Ao lado, a lâmina: "Conversão das cotas: no resgate, cotas canceladas pelo valor do [●] dia" · "Pagamento dos resgates: [●] dias, incluindo conversão e pagamento" · "Carência: [●] dias". A conta: "pedido de resgate de 1.000 cotas · cota no dia da conversão R$ 3,412 → 1.000 × 3,412 = R$ 3.412 (antes do imposto)". Regras: "pagamento em até 5 dias úteis depois da conversão · atraso: multa de 0,5% ao dia (art. 40)".

**NARRAÇÃO:**
O resgate tem três datas, e todas estão no regulamento e na lâmina.
O **pedido**, o dia em que você pede.
A **conversão**, o dia em que as suas cotas são canceladas. Esse é o dia que importa, porque o valor que você recebe é o da cota **desse** dia, não do dia do pedido. Num fundo de renda fixa simples, a conversão pode ser no mesmo dia. Num multimercado, podem ser trinta dias ou mais. Nesse meio-tempo, o seu dinheiro continua no fundo, subindo ou caindo com a cota.
E o **pagamento**, quando o dinheiro cai na conta. A regra manda pagar em até cinco dias úteis depois da conversão, e, se o fundo atrasar, o administrador paga uma multa de meio por cento ao dia.
A conta é a da aula cinco ponto um, ao contrário: cotas vezes o valor da cota no dia da conversão. Mil cotas a três reais e quarenta e um centavos e dois décimos: três mil quatrocentos e doze reais, antes do imposto.
Alguns fundos têm ainda **carência**: um prazo depois da aplicação em que você não pode resgatar, às vezes sem rendimento. A lâmina mostra o prazo total, somando conversão e pagamento.

#### A2 — Quando o fundo aberto segura a porta

**TELA:** duas placas. "Barreira aos resgates (art. 41): o gestor limita os resgates do dia a uma fração do patrimônio, se o regulamento prever; fato relevante". "Fechamento para resgates (art. 44): em iliquidez excepcional, a classe fecha a porta; pedidos pendentes são cancelados; mais de 5 dias úteis → assembleia em até 15 dias: reabrir, cindir, liquidar ou pagar em ativos". Uma etiqueta: "aberto não quer dizer 'sempre aberto'".

**NARRAÇÃO:**
O fundo aberto devolve o dinheiro vendendo ativos. E se todo mundo pedir ao mesmo tempo, num dia em que os ativos não têm comprador? A regra prevê duas travas.
A **barreira aos resgates**: se o regulamento permitir, o gestor pode limitar os resgates de um dia a uma fração do patrimônio. Quem pediu recebe uma parte agora e o resto depois. O fundo tem de avisar todo mundo, com um fato relevante.
E o **fechamento para resgates**: em casos excepcionais de falta de liquidez, a classe pode fechar a porta. Os pedidos pendentes são cancelados. Se a porta ficar fechada por mais de cinco dias úteis, o administrador convoca uma assembleia para decidir: reabrir, dividir o fundo, liquidar, ou pagar os cotistas com os próprios ativos.
Essas travas existem para proteger quem fica: sem elas, quem sai primeiro leva o caixa e deixa os ativos ruins para os outros.

#### A3 — Por que existe fundo fechado

**TELA:** uma ponte entre "o que o cotista quer: sair em dias" e "o que o fundo tem: um galpão que leva meses para vender". A ponte quebra no meio. Legenda "[análise]": "se o ativo não vira dinheiro rápido, o fundo não pode prometer resgate rápido". Três exemplos de fundos fechados: "imóveis (FII)", "participações em empresas (FIP)", "fundos com prazo definido".

**NARRAÇÃO:**
Por que alguém criaria um fundo sem resgate? Raciocínio nosso, a partir das regras que você acabou de ver.
Um fundo só consegue devolver dinheiro rápido se o que ele tem vira dinheiro rápido. Títulos públicos e ações grandes se vendem em minutos. Um galpão logístico ou uma participação numa empresa fechada levam meses. Se um fundo de imóveis aceitasse resgates, uma onda de pedidos o obrigaria a vender imóveis às pressas, com desconto, e quem ficasse pagaria a conta.
A solução é o fundo fechado: o dinheiro fica preso dentro do fundo, os imóveis ficam onde estão, e quem quer sair vende a cota para quem quer entrar. É por isso que a CVM manda os fundos imobiliários serem fechados. A liquidez deixa de ser problema do fundo e passa a ser problema da bolsa.

#### A4 — Entrar e sair do fundo fechado

**TELA:** dois caminhos de entrada: "mercado primário: emissão de cotas novas, aprovada pela assembleia ou pelo regulamento; preço definido na emissão (art. 20, art. 70)" e "mercado secundário: comprar de outro investidor na bolsa (aula 4.1)". Dois caminhos de saída: "vender na bolsa (aulas 4.4 e 4.5)" e "amortização: o fundo devolve parte do valor das cotas a todos, sem cancelar cotas (art. 3º, III)". Ao lado, a conta do exemplo real: "8,88 ÷ 9,16 − 1 ≈ −3,1%: a bolsa pagava 3% menos que o valor patrimonial".

**NARRAÇÃO:**
No fundo fechado, há dois jeitos de entrar.
Pelo **mercado primário**, numa **emissão**: o fundo cria cotas novas para captar dinheiro. A emissão precisa ser aprovada pela assembleia, ou estar autorizada no regulamento, e o preço é definido nela, não pelo valor da cota do dia. Os fundos imobiliários fazem isso com frequência, e o módulo seis mostra como.
Ou pelo **mercado secundário**: você compra a cota de outro investidor, na bolsa, como viu no módulo quatro.
E há dois jeitos de o dinheiro voltar. O principal é **vender** na bolsa, com tudo o que você aprendeu sobre livro de ofertas, ordem limitada e liquidez. O outro é a **amortização**: o fundo devolve a todos os cotistas uma parte do valor das cotas, sem cancelá-las, por exemplo depois de vender um imóvel.
Repare na conta do exemplo real: oito e oitenta e oito dividido por nove e dezesseis, menos um, dá menos três por cento. O preço de bolsa de um fundo fechado anda separado do valor patrimonial: às vezes abaixo, às vezes acima. O que essa diferença diz sobre o fundo é assunto do módulo sete.

#### A5 — Casos de fronteira, e as crenças erradas

**TELA:** três casos. "ETF: classe aberta, mas você compra e vende na bolsa; emissão e resgate direto só em lotes, com cesta de ativos (Anexo V, arts. 12–13; aula 5.6)". "Cota de fundo aberto não se vende para outra pessoa (art. 16): só resgate, salvo herança, decisão judicial e poucos casos". "Fundo fechado com prazo: no fim, o fundo é liquidado e devolve tudo". Depois, três frases que ganham ✗: "fundo aberto devolve sempre na hora", "fundo fechado prende o meu dinheiro", "num FII, eu recebo o valor patrimonial".

**NARRAÇÃO:**
Três casos de fronteira.
O **ETF**, o fundo de índice, é aberto pela regra, mas você compra e vende as cotas na bolsa, como um fechado; a emissão e o resgate direto no fundo são feitos em lotes grandes, com uma cesta de ativos, longe do tamanho de uma aplicação comum. A aula de tipos de fundo volta a ele.
A cota de um fundo aberto **não** pode ser vendida a outra pessoa. A saída é o resgate, salvo poucas exceções, como herança ou decisão judicial.
E alguns fundos fechados têm **prazo**: quando ele acaba, o fundo é liquidado e devolve o dinheiro a todos.
Agora, as crenças erradas.
"Fundo aberto devolve sempre na hora." Há prazo de conversão e de pagamento, às vezes carência, e, numa crise, barreiras ou fechamento.
"Fundo fechado prende o meu dinheiro." Você sai vendendo na bolsa, se houver comprador; o que não há é resgate.
"Num fundo imobiliário, eu recebo o valor patrimonial quando saio." Você recebe o preço da bolsa, que no exemplo real estava três por cento abaixo.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: classificar a porta de saída de um fundo. Depois, o aprofundamento: o calendário do resgate e o preço de um fechado.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Explique a diferença entre fundo aberto e fundo fechado na regra da CVM, e diga como se sai de cada um. Um fundo imobiliário é aberto ou fechado?" A resposta aparece. Marcas: "aberto admite resgate; fechado não ✓"; "FII é fechado, sai vendendo na bolsa ✓"; "'no fechado você só recebe no vencimento' ✗"; "'no FII você resgata pelo valor patrimonial' ✗". Lista "confira": "1 · a definição fala de resgate?"; "2 · a saída do fechado é a venda"; "3 · o preço de saída do fechado é o da bolsa".

**NARRAÇÃO:**
Peça à IA a diferença e a classificação do fundo imobiliário.
Confira três pontos. A definição tem de girar em torno do resgate: aberto admite, fechado não. A saída do fechado é a venda a outro investidor, não esperar o fim. E o preço de saída do fechado é o da bolsa, não o valor patrimonial; é um erro comum da IA dizer que se "resgata" cota de fundo imobiliário.

#### IA2 — aprofundando com a IA

**TELA:** três pedidos com "confira". "1 · Fundo com conversão em D+30 e pagamento em D+31 (dias corridos de exemplo). Peço resgate de 2.500 cotas hoje, com a cota a R$ 1,80. No dia da conversão, a cota está a R$ 1,74. Quanto recebo, antes do imposto, e quando?" Confira: "2.500 × 1,74 = R$ 4.350, no D+31 ✓; usou a cota do dia do pedido ✗". "2 · O fundo anunciou barreira aos resgates. O que acontece com o meu pedido?" Confira: "paga uma parte, o resto depois, conforme o regulamento; fato relevante ✓". "3 · A cota de um FII fecha a R$ 97 na bolsa e o valor patrimonial é R$ 104. Se eu vender hoje, recebo quanto por cota?" Confira: "o preço do negócio, perto de R$ 97 ✓; R$ 104 ✗".

**NARRAÇÃO:**
Três pedidos do aprofundamento.
Primeiro, um resgate com calendário. O erro mais comum é a IA usar a cota do dia do pedido; o certo é a do dia da conversão.
Segundo, o que acontece numa barreira aos resgates. A resposta deve dizer que você recebe uma parte e o resto depois, conforme as regras do regulamento, e que o fundo avisa com um fato relevante.
Terceiro, o preço de saída de um fundo fechado. Se a IA responder o valor patrimonial, ela confundiu as portas.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: no fundo aberto, você resgata e recebe o valor da cota do dia da conversão, no prazo do regulamento; no fechado, não há resgate, e você sai vendendo a cota na bolsa, pelo preço que alguém pagar. Fundos imobiliários são sempre fechados.
Na próxima aula, os documentos que dizem tudo isso de cada fundo: regulamento, lâmina, informes, e a assembleia.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Você vai precisar de R$ 20.000 em 10 dias para uma despesa certa. O fundo que você tem converte o resgate em D+30. O que faz? *(→ A1, §5)*
2. Um fundo imobiliário tem valor patrimonial de R$ 52,00 por cota e está a R$ 47,30 na bolsa. Você tem 300 cotas e vende hoje. Quanto recebe, antes de custos, e quanto a menos do que o valor patrimonial? *(→ §3, A4)*
3. Seu fundo multimercado anunciou fechamento para resgates há oito dias úteis. O que a regra manda acontecer agora? *(→ A2)*

<details><summary>Respostas</summary>

1. O resgate não chega a tempo (conversão em 30 dias, mais o pagamento): esse dinheiro deveria estar num fundo ou título de liquidez imediata; para a próxima, alinhe o prazo de resgate ao prazo da necessidade. (A1, §5)
2. 300 × 47,30 = **R$ 14.190**; pelo valor patrimonial seriam 15.600: **R$ 1.410 a menos** (≈ 9%). (§3, A4)
3. Passados 5 dias úteis, o administrador tem de convocar assembleia (realizada em até 15 dias) para decidir reabrir, cindir, liquidar ou pagar em ativos. (A2)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 15 min, fora do vídeo)

1. Para um fundo aberto de exemplo com conversão em D+15 e pagamento em D+17 (dias corridos), desenhe a linha do tempo de um pedido feito hoje e calcule quanto 4.200 cotas rendem com a cota a R$ 2,05 no dia da conversão (A1).
2. Pegue a cotação de fechamento de um fundo imobiliário num dia (aula 4.3) e o valor patrimonial da cota do informe mensal do mesmo mês (aula 5.1 §3); calcule a diferença em % (§3, A4).
3. Escreva em duas linhas por que um fundo de imóveis não pode prometer resgate em poucos dias (A3).

## Frase-resumo

> **No fundo aberto, você resgata e recebe o valor da cota do dia da conversão, no prazo do regulamento; no fechado, não há resgate: você sai vendendo a cota na bolsa, pelo preço que alguém pagar. Fundos imobiliários são sempre fechados.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Classe aberta | admite resgate: o fundo cancela as cotas e devolve o dinheiro |
| Classe fechada | não admite resgate: sai-se vendendo a cota a outro investidor |
| Resgate | pedir o dinheiro de volta ao próprio fundo (só no aberto) |
| Conversão | o dia em que as cotas resgatadas são canceladas, pelo valor da cota desse dia |
| Prazo de pagamento | dias entre a conversão e o dinheiro na conta (até 5 dias úteis) |
| Carência | prazo depois da aplicação em que não se pode resgatar |
| Barreira aos resgates | limite aos resgates de um dia, a uma fração do patrimônio |
| Fechamento para resgates | suspensão dos resgates em iliquidez excepcional, com assembleia se passar de 5 dias úteis |
| Emissão | criação de cotas novas, no fundo fechado aprovada em assembleia ou pelo regulamento |
| Amortização | devolução de parte do valor das cotas a todos, sem cancelar cotas |
| Valor patrimonial × preço de bolsa | o que a cota vale pelo patrimônio × o que alguém paga por ela na bolsa |
