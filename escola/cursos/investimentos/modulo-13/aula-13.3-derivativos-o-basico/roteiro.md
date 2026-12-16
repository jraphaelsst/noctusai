# Aula 13.3 — Derivativos: o básico

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 13 · Câmbio, investir fora e derivativos |
| Duração-alvo | ~12,8 min de narração (≈ 2.244 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno explica o que é um derivativo (um contrato cujo valor vem de outro ativo) e os quatro tipos (termo, futuro, opção, swap); explica o contrato futuro com ajuste diário e margem, e calcula o ajuste de um minicontrato de dólar; explica a opção de compra e a de venda (titular, lançador, prêmio, preço de exercício, vencimento, exercício, europeia × americana) e calcula o resultado no vencimento e o ponto de equilíbrio; lê o código de uma opção na B3; diz o que move o prêmio (preço do ativo, preço de exercício, prazo, juros, volatilidade); diz por que o derivativo transfere risco (hedger, especulador, arbitrador; soma zero); sabe a regra geral do imposto (15%, 20% no day trade, sem isenção) e onde a Receita detalha o ganho; e refuta "derivativo é aposta" e "quem compra opção só pode perder o prêmio, então é seguro". |
| Pré-requisito | Aula 4.1 (o que a B3 faz e bolsa × balcão, → aula 4.1 A1, A4); aula 2.6 (risco de mercado, → aula 2.6 A1); usa a volatilidade (→ aula 2.7 §2), o dólar futuro pela diferença de juros (→ aula 13.1 A2), o BOVA11 (→ aula 11.7 §3), o imposto mensal, o day trade e o cofrinho (→ aula 11.8 §2, A3, A4) |
| Fontes (internas, não narradas) | GRADE: "a escrever" (v0 14.5) · **ANBIMA, Programa Detalhado C-Pro I v1.2, item 1.9** (vigente a partir de 01/01/2026; cópia local de `anb/cpro.txt`, lida 2026-12-15): conceitos gerais; especulação, arbitragem, hedge; futuros (participantes, contratos, preços, margens e ajustes, NDF); opções (europeias e americanas, call e put, titular e lançador, valor e prêmio, fatores do prêmio, binomial e Black & Scholes como conceito); termo de ações; swaps · **CVM, "Mercado de Derivativos no Brasil: conceitos, produtos e operações"** (série TOP, 1ª ed., 2015), https://www.gov.br/investidor/pt-br/educacional/publicacoes-educacionais/livros-cvm/livro-topderivativos.pdf (lido 2026-12-15): cap. 3: hedger ("proteger-se contra a oscilação de preços"), arbitrador, especulador; os hedgers não eliminam o risco, "transferindo esse risco a outro participante"; ajuste diário ("a parte vendedora recebe da parte compradora quando o preço no mercado futuro cai, e paga quando o preço sobe"); termo com um único ajuste no vencimento; margem de garantia; titular, lançador, prêmio, preço de exercício; prejuízo limitado ao prêmio para o titular e ilimitado para o lançador · **B3, Futuro Míni de Taxa de Câmbio de Reais por Dólar Comercial**, https://www.b3.com.br/pt_br/produtos-e-servicos/negociacao/moedas/futuro-mini-de-taxa-de-cambio-de-reais-por-dolar-comercial.htm (lido 2026-12-15): WDO; US$ 10.000; cotação em R$ por US$ 1.000; variação mínima R$ 0,50; vence no 1º dia útil do mês; liquidação financeira · **B3, Futuro Mini de Ibovespa**, https://www.b3.com.br/pt_br/produtos-e-servicos/negociacao/renda-variavel/futuro-mini-de-ibovespa.htm (lido 2026-12-15): WIN; R$ 0,20 por ponto; meses pares; quarta-feira mais próxima do dia 15; liquidação financeira · **B3, Opções sobre Ações**, https://www.b3.com.br/pt_br/produtos-e-servicos/negociacao/renda-variavel/opcoes-sobre-acoes.htm (lido 2026-12-15): estilo europeu ou americano; vencimento na 3ª sexta-feira do mês; exercício automático no vencimento das opções dentro do dinheiro, salvo pedido contrário do titular · **B3, COTAHIST de 14/12/2026** (lido 2026-12-15) e layout (tipo de mercado 070 = opções de compra; 080 = opções de venda): BOVA11 fechou a R$ 161,50; BOVAA162 (compra, exercício R$ 162,00, vencimento 15/01/2027) a R$ 4,24, 3.266 negócios; BOVAM162 (venda, R$ 162,00, 15/01/2027) a R$ 3,11; BOVAL71 (compra, R$ 162,00, vencimento 18/12/2026) a R$ 1,46; compras de janeiro com exercício R$ 154 / 162 / 172 a R$ 10,04 / 4,24 / 0,83; vendas de janeiro R$ 150 / 162 / 175 a R$ 0,55 / 3,11 / 12,19; as letras de mês (A = compra de janeiro, L = compra de dezembro, M = venda de janeiro, X = venda de dezembro) conferidas nos próprios registros · **Receita Federal, P&R IRPF 2026** (URL na aula 13.1): pergs. 706 (15% em opções e futuros; 20% day trade; 0,005% na fonte), 707 (a isenção de R$ 20 mil não vale para a alienação de ações por exercício de opções), 709 (perdas em à vista, opções, futuros e termo compensam entre si; day trade só com day trade), 724–727 (ganho em opções: encerramento, exercício de compra e de venda, prêmio sem exercício), 728 (futuros: soma dos ajustes diários) · valores de margem exigida: **[não verificado]** (a B3 calcula por posição; a aula não dá número) · estilo (europeu ou americano) das séries do BOVA11 citadas: **[não verificado]**, não narrado · valor de ajuste diário, Ibovespa de 160.000 pontos e margem de R$ 3.000: **[exemplo]** · lote de 100 opções: **[exemplo]** |
| Caso real | As opções do BOVA11 em 14/12/2026 (COTAHIST da B3): com o BOVA11 a R$ 161,50, a opção de compra com exercício a R$ 162 e vencimento em 15/01/2027 custava R$ 4,24; a de venda, no mesmo preço e prazo, R$ 3,11; a mesma opção de compra vencendo em quatro dias (18/12) custava R$ 1,46. E as especificações reais do minicontrato de dólar (US$ 10.000) e do mini Ibovespa (R$ 0,20 por ponto) na B3. Casos de estudo, nunca recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita do zero (GRADE: "a escrever"). Só a mecânica. Proteger a carteira com opção (quanto custa por ano) é 17.20, e o hedge como decisão de carteira é 17.18: só mencionados. Estratégias com opções do C-Pro I 1.9.4.5 (financiamento, box, straddle, strangle, collar, exóticas) ficam fora: só a lista, sem ensino. Termo e swap entram só como definição (A5); NDF só nomeado. Modelos de preço (binomial, Black & Scholes) só nomeados. Decisões aplicadas por recomendação (dono avalia): D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um importador inventado com uma fatura: "pagar US$ 10.000 daqui a 2 meses". Um gráfico do dólar oscilando (aula 13.1 §3). O balão: "e se o dólar subir até lá? dá para travar o preço hoje?".

**NARRAÇÃO:**
Uma empresa precisa pagar dez mil dólares daqui a dois meses. Na aula treze ponto um, você viu o dólar subir dezoito por cento em um mês. Dá para travar hoje o preço que ela vai pagar? Dá, com um contrato. E alguém do outro lado aceita esse risco no lugar dela. Esta aula abre esses contratos: os derivativos.

### 2. O conceito: um contrato que vale pelo que acontece com outro ativo (≈ 2 min)

**TELA:** no centro, "ativo-objeto: dólar, Ibovespa, uma ação, juros, soja". Ao redor, quatro contratos que "derivam" dele. "Termo: compra e venda combinada hoje para uma data futura, acerto no fim". "Futuro: o mesmo, padronizado na bolsa, com acerto todo dia (ajuste diário) e garantia (margem)". "Opção: o DIREITO de comprar ou vender a um preço; quem compra o direito paga um prêmio". "Swap: troca de rendimentos (ex.: CDI por dólar)". Embaixo, três personagens (CVM, livro TOP Derivativos): "hedger: quer se proteger" · "especulador: aceita o risco buscando ganho" · "arbitrador: lucra com diferenças de preço entre mercados". Rodapé: "o risco não some: passa de um para outro".

**NARRAÇÃO:**
Um **derivativo** é um contrato cujo valor depende de outra coisa, o **ativo-objeto**: o dólar, o Ibovespa, uma ação, os juros, a soja. O contrato não é o dólar; ele vale mais ou menos conforme o dólar anda.
São quatro tipos. O **termo**: duas partes combinam hoje uma compra e venda para uma data futura, e acertam tudo no fim. O **futuro**: a mesma ideia, mas padronizada na bolsa, com acerto todo dia e uma garantia depositada. A **opção**: em vez de uma obrigação, um direito de comprar ou de vender a um preço combinado; quem compra o direito paga por ele. E o **swap**: uma troca de rendimentos, como trocar o CDI pela variação do dólar.
Quem usa? Três tipos de participante. O **hedger** quer se proteger de um preço, como o importador da abertura. O **especulador** aceita o risco do outro lado, buscando ganhar com a variação. E o **arbitrador** procura diferenças de preço entre mercados e as elimina.
A ideia mais importante da aula é esta: o derivativo não faz o risco desaparecer. Ele **transfere** o risco de quem não quer para quem aceita. O que um ganha, o outro perde.

### 3. Exemplo real: as opções do BOVA11 em 14/12/2026 (≈ 1 min 40 s)

**TELA:** o BOVA11 a R$ 161,50 (aula 11.7 §3). Dois cartões, COTAHIST de 14/12/2026, "caso de estudo". "BOVAA162 · opção de COMPRA · exercício R$ 162,00 · vence 15/01/2027 · prêmio R$ 4,24 · 3.266 negócios". "BOVAM162 · opção de VENDA · exercício R$ 162,00 · vence 15/01/2027 · prêmio R$ 3,11". Um terceiro, menor: "BOVAL71 · COMPRA · R$ 162,00 · vence 18/12/2026 (4 dias) · R$ 1,46". Rodapé: "B3, COTAHIST · prêmio por opção · casos de estudo, não recomendação".

**NARRAÇÃO:**
Um caso real, com o BOVA onze, o ETF do Ibovespa que você conheceu na aula onze ponto sete. Em catorze de dezembro de dois mil e vinte e seis, ele fechou a cento e sessenta e um e cinquenta.
Naquele dia, o direito de **comprar** um BOVA onze por cento e sessenta e dois reais, até quinze de janeiro, custava quatro reais e vinte e quatro centavos. É a opção BOVAA cento e sessenta e dois. Ela negociou mais de três mil vezes.
O direito de **vender** um BOVA onze pelos mesmos cento e sessenta e dois, na mesma data, custava três e onze.
E o direito de comprar por cento e sessenta e dois, mas só até dezoito de dezembro, quatro dias depois, custava um e quarenta e seis. O mesmo direito, por menos tempo, valia menos de um terço. O tempo tem preço, e você vai ver por quê.

### 4. O que você abre mão (≈ 35 s)

**TELA:** três cartões. "Proteção custa: o prêmio da opção, ou o ganho que o futuro trava (se o dólar cair, o importador não aproveita)". "Alavancagem: com pouco dinheiro, uma posição grande; pequenas variações viram grandes perdas". "Prazo: a opção pode virar pó no vencimento". Uma etiqueta: "usar derivativo para proteger a carteira é estratégia: módulo 17".

**NARRAÇÃO:**
Proteção custa. Na opção, você paga o prêmio. No futuro, você trava o preço nos dois sentidos: se o dólar cair, o importador não aproveita.
Com pouco dinheiro, o derivativo abre uma posição grande. Isso multiplica ganhos e perdas.
E a opção tem prazo: no vencimento, pode valer zero.
Usar derivativos para proteger uma carteira é estratégia: fica para o módulo dezessete.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "antes de abrir um derivativo, escreva: quanto posso perder no pior caso? se a resposta for 'não sei' ou 'ilimitado', não abra".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: antes de abrir qualquer derivativo, escreva quanto você pode perder no pior caso. Se a resposta for "não sei", ou "não tem limite", não abra.

### 6. Aprofundando (≈ 7 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · o futuro: ajuste diário e margem", "A2 · por que transfere risco: o hedge do importador", "A3 · a opção no vencimento: a conta", "A4 · o prêmio: o que o move, e o código", "A5 · termo, swap, o imposto e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: quatro contratos, três participantes, e o risco que passa de um para outro. Agora, cinco partes: o futuro por dentro, o hedge com números, a conta da opção, o preço da opção e o código, e por fim termo, swap, imposto e crenças erradas.

#### A1 — O futuro: ajuste diário e margem

**TELA:** a ficha do minicontrato de dólar na B3: "WDO · US$ 10.000 · cotação em R$ por US$ 1.000 · vence no 1º dia útil do mês · liquidação financeira". A conta do tamanho: "cotação 5.800 → R$ 5,80 por dólar → contrato = 5.800 × 10 = R$ 58.000 · cada ponto (R$ 1 por US$ 1.000) = R$ 10". Uma tabela, "[exemplo]", comprado em 1 WDO a 5.800: "dia 1: ajuste 5.850 → +50 × 10 = +R$ 500" · "dia 2: 5.760 → −90 × 10 = −R$ 900" · "dia 3: 5.790 → +30 × 10 = +R$ 300" · "soma: −R$ 100 = (5.790 − 5.800) × 10". Ao lado, a margem: "depósito de garantia exigido pela B3 [valor: a B3 calcula] · alavancagem: margem de R$ 3.000 [exemplo] para R$ 58.000 de exposição → uma variação de 5% do dólar ≈ R$ 2.900". E a ficha do mini Ibovespa: "WIN · R$ 0,20 por ponto · vence em meses pares, na quarta-feira mais próxima do dia 15 · Ibovespa a 160.000 pontos [exemplo] → contrato ≈ R$ 32.000".

**NARRAÇÃO:**
Um contrato futuro da bolsa é padronizado: tamanho, data, forma de acerto. O minicontrato de dólar da B3 vale dez mil dólares, é cotado em reais por mil dólares, vence no primeiro dia útil do mês e se liquida em dinheiro, sem entrega de dólares.
Com o contrato a cinco mil e oitocentos, ou seja, cinco e oitenta por dólar, ele representa cinquenta e oito mil reais. Cada ponto que ele anda vale dez reais.
Agora, o mecanismo que separa o futuro do termo: o **ajuste diário**. Todo fim de dia, a bolsa calcula um preço de ajuste, e quem está perdendo paga a quem está ganhando. Você comprou a cinco mil e oitocentos. No primeiro dia, o ajuste foi a cinco mil oitocentos e cinquenta: você recebe quinhentos reais. No segundo, caiu para cinco mil setecentos e sessenta: paga novecentos. No terceiro, subiu para cinco mil setecentos e noventa: recebe trezentos. No total, perdeu cem, exatamente a diferença de dez pontos vezes dez reais. Só que o dinheiro andou todos os dias.
Para garantir que todos paguem, a bolsa exige um depósito, a **margem de garantia**. Ela é bem menor que o contrato. É aí que mora a **alavancagem**: com uma margem de exemplo de três mil reais, você mexe com cinquenta e oito mil. Uma alta ou queda de cinco por cento no dólar dá quase três mil reais, perto da margem inteira. Se o ajuste comer a margem, a corretora pede mais dinheiro, ou fecha a sua posição.
O mini Ibovespa segue a mesma lógica: vinte centavos por ponto do índice.

#### A2 — Por que transfere risco: o hedge do importador

**TELA:** a fatura do importador, "[exemplo]": "deve US$ 10.000 em 2 meses · compra 1 WDO a 5.800 (R$ 58.000)". Dois cenários no vencimento. "Dólar a R$ 6,20: paga R$ 62.000 na fatura (+R$ 4.000) · ganha no futuro (6.200 − 5.800) × 10 = +R$ 4.000 → custo líquido R$ 58.000". "Dólar a R$ 5,40: paga R$ 54.000 (−R$ 4.000) · perde no futuro −R$ 4.000 → custo líquido R$ 58.000". Do outro lado do contrato: "o vendedor: um exportador que quer travar o que vai receber, ou um especulador que aceita o risco". Citação de tela (CVM): "os hedgers não estão eliminando o risco, e sim transferindo-o a outro participante". E uma linha sobre a 13.1: "o preço futuro já carrega a diferença de juros (aula 13.1 A2)".

**NARRAÇÃO:**
Volte ao importador. Ele deve dez mil dólares em dois meses e compra um minicontrato a cinco mil e oitocentos.
Se o dólar for a seis e vinte, a fatura custa sessenta e dois mil reais, quatro mil a mais. Mas o futuro ganhou quatro mil nos ajustes. Custo final: cinquenta e oito mil.
Se o dólar cair a cinco e quarenta, a fatura custa cinquenta e quatro mil, quatro mil a menos. Mas o futuro perdeu quatro mil. Custo final: cinquenta e oito mil, de novo.
Ele trocou a incerteza por um preço certo. Isso é **hedge**. E repare: ele abriu mão do cenário bom.
Quem ficou com o risco? Quem vendeu o contrato. Pode ser um exportador, que quer travar o que vai receber, e então os dois se protegem. Ou um especulador, que aceita o risco esperando ganhar. Nas palavras do material da CVM, quem faz hedge não elimina o risco; transfere para outro participante. E como o que um ganha o outro perde, o derivativo, sozinho, é um jogo de soma zero.
Lembre também da aula treze ponto um: o preço de um dólar futuro já carrega a diferença de juros. O importador trava um preço acima do dólar de hoje, e isso não é previsão de alta.

#### A3 — A opção no vencimento: a conta

**TELA:** os quatro papéis, numa grade. "Titular de compra: direito de comprar · paga o prêmio". "Lançador de compra: obrigação de vender, se exercido · recebe o prêmio". "Titular de venda: direito de vender · paga". "Lançador de venda: obrigação de comprar, se exercido · recebe". A conta da compra BOVAA162 (prêmio R$ 4,24; exercício R$ 162), lote de 100 [exemplo]: "paga R$ 424 · equilíbrio: 162 + 4,24 = R$ 166,24" · "BOVA11 a R$ 175 no vencimento: vale 175 − 162 = R$ 13 → (13 − 4,24) × 100 = +R$ 876 (+207%)" · "BOVA11 a R$ 160: vale zero → −R$ 424 (−100%)". Comparação: "100 BOVA11 comprados a R$ 161,50: a 175 → +R$ 1.350 (+8,4%) · a 160 → −R$ 150 (−0,9%)". A venda BOVAM162 (R$ 3,11): "equilíbrio: 162 − 3,11 = R$ 158,89 · a R$ 150: (12 − 3,11) × 100 = +R$ 889 · a R$ 170: −R$ 311". O lançador da compra: "recebe R$ 424 · a R$ 175 paga (13 − 4,24) × 100 = −R$ 876 · a R$ 200: −R$ 3.376 · sem teto, se não tem o ativo (CVM: perda ilimitada)". E as regras da B3: "vencimento na 3ª sexta-feira do mês · exercício automático da opção dentro do dinheiro, salvo pedido contrário · europeia: exerce só no vencimento · americana: a qualquer momento até o vencimento".

**NARRAÇÃO:**
Numa opção há quatro papéis. Quem compra o direito é o **titular** e paga o **prêmio**. Quem vende o direito é o **lançador**, recebe o prêmio e assume a obrigação, se o titular exercer. O preço combinado é o **preço de exercício**.
A conta no vencimento é simples. A opção de compra vale o preço do ativo menos o preço de exercício, se for positivo; se não, vale zero.
Com a opção do caso: exercício a cento e sessenta e dois, prêmio de quatro e vinte e quatro, num lote de exemplo de cem opções. Você paga quatrocentos e vinte e quatro reais. O ponto de equilíbrio é cento e sessenta e seis e vinte e quatro: abaixo disso, você perde.
Se o BOVA onze estiver a cento e setenta e cinco no vencimento, cada opção vale treze. Lucro de oitocentos e setenta e seis reais, mais de duzentos por cento. Se estiver a cento e sessenta, a opção vale zero, e você perde os quatrocentos e vinte e quatro: cem por cento.
Compare com comprar cem cotas do próprio BOVA onze: a cento e setenta e cinco, você ganharia oito por cento; a cento e sessenta, perderia menos de um. A opção multiplica o resultado, nos dois sentidos.
A opção de venda é o espelho. Com exercício a cento e sessenta e dois e prêmio de três e onze, ela começa a dar lucro abaixo de cento e cinquenta e oito e oitenta e nove.
E o lançador? Na opção de compra, ele recebe os quatrocentos e vinte e quatro, e é só isso que pode ganhar. Mas, se o ativo disparar, perde sem limite, se não tiver o ativo. A cento e setenta e cinco, perde oitocentos e setenta e seis; a duzentos, mais de três mil.
Duas regras da B3: as opções sobre ações vencem na terceira sexta-feira do mês, e a bolsa exerce automaticamente as que estão dentro do dinheiro, a menos que o titular peça o contrário. E dois estilos: a **europeia** só pode ser exercida no vencimento; a **americana**, a qualquer momento até lá.

#### A4 — O prêmio: o que o move, e o código

**TELA:** cinco alavancas (C-Pro I 1.9.4.4.1): "preço do ativo · preço de exercício · tempo até o vencimento · juros · volatilidade (aula 2.7)". Três escadas, todas do COTAHIST de 14/12/2026, BOVA11 a R$ 161,50. "Compras de janeiro: exercício 154 → R$ 10,04 · 162 → R$ 4,24 · 172 → R$ 0,83". "Vendas de janeiro: 150 → R$ 0,55 · 162 → R$ 3,11 · 175 → R$ 12,19". "Compra, exercício 162: vence 18/12 → R$ 1,46 · vence 15/01 → R$ 4,24". A divisão do prêmio: "valor intrínseco = o que daria se exercesse agora · compra 162 com BOVA a 161,50: zero → os R$ 4,24 são todos 'valor do tempo' · venda 162: intrínseco R$ 0,50; tempo R$ 2,61". Rótulos: "dentro do dinheiro · no dinheiro · fora do dinheiro". Depois, o código: "BOVA + letra do mês e do tipo + número da série · A a L = compra, janeiro a dezembro · M a X = venda, janeiro a dezembro · BOVAA162: compra de janeiro · BOVAM162: venda de janeiro · BOVAL71: compra de dezembro, exercício R$ 162 (o número da série nem sempre é o preço)". Rodapé: "modelos de preço (binomial, Black & Scholes): existem; fora desta aula".

**NARRAÇÃO:**
O que faz o prêmio ser quatro e vinte e quatro, e não dez? Cinco coisas: o preço do ativo, o preço de exercício, o tempo até o vencimento, os juros e a **volatilidade**, aquele sobe e desce que você mediu na aula dois ponto sete.
Os dados do mesmo dia mostram três delas. Nas opções de compra, quanto mais alto o preço de exercício, mais barata: dez reais para comprar a cento e cinquenta e quatro, quatro e vinte e quatro a cento e sessenta e dois, oitenta e três centavos a cento e setenta e dois. Nas de venda, o contrário.
O tempo: o mesmo direito, vencendo em quatro dias, custava um e quarenta e seis; em um mês, quatro e vinte e quatro. Mais prazo, mais chance de o ativo andar a seu favor.
E a volatilidade: quanto mais o ativo costuma oscilar, mais caro o direito, para qualquer lado. Por isso as opções ficam caras justamente quando o mercado está nervoso.
Dá para partir o prêmio em dois pedaços. O **valor intrínseco** é o que a opção daria se você exercesse agora. A compra a cento e sessenta e dois, com o BOVA a cento e sessenta e um e cinquenta, daria zero: ela está **fora do dinheiro**, e os quatro e vinte e quatro são todos **valor do tempo**, que vai sumindo até o vencimento. A venda a cento e sessenta e dois está **dentro do dinheiro**: tem cinquenta centavos de valor intrínseco e dois e sessenta e um de tempo.
Existem modelos matemáticos que calculam o prêmio a partir dessas cinco coisas. Eles ficam fora desta aula.
Por último, o código. Ele começa com as quatro letras do ativo. A quinta letra diz o mês e o tipo: de A a L, opções de compra, de janeiro a dezembro; de M a X, opções de venda. Depois vem o número da série, que nem sempre é o preço de exercício: o BOVAL setenta e um tem exercício a cento e sessenta e dois. Confira sempre o preço de exercício e a data na corretora ou na B3.

#### A5 — Termo, swap, o imposto e as crenças erradas

**TELA:** dois cartões. "Termo: combina hoje, acerta só no vencimento; mais risco de a outra parte não pagar, porque a perda se acumula até o fim (CVM)". "Swap: troca de rendimentos sobre um valor de referência (ex.: CDI × dólar); comum entre empresas e bancos, no balcão (aula 4.1 A4) · NDF: o 'termo de moeda' do balcão". O imposto (Receita, P&R IRPF 2026): "ganho em opções e futuros: 15% · day trade: 20% · 0,005% retido na fonte · sem a isenção de R$ 20 mil (perg. 707) · futuro: ganho = soma dos ajustes, no encerramento (perg. 728) · opção não exercida: o prêmio é perda do titular e ganho do lançador (perg. 727) · perdas em opções, futuros e à vista compensam entre si; day trade só com day trade (perg. 709) · DARF e cofrinho: aula 11.8". Depois, três frases que ganham ✗: "'derivativo é aposta'" → "é transferência de risco: o hedger se protege (A2)"; "'comprar opção é seguro: no máximo perco o prêmio'" → "perder 100% do prêmio é comum (A3)"; "'vender opção é renda garantida'" → "o lançador descoberto perde sem limite (A3)". E uma quarta: "'o futuro só cobra no vencimento'" → "ajuste todo dia; a margem pode ser chamada (A1)".

**NARRAÇÃO:**
Dois contratos que você vai ouvir citar. O **termo** é o avô do futuro: as partes combinam hoje e acertam tudo só no fim. Como a perda se acumula até lá, o risco de a outra parte não pagar é maior. E o **swap** é uma troca de rendimentos: uma parte paga o CDI, a outra paga a variação do dólar, sobre um valor combinado. É mais usado entre empresas e bancos, no mercado de balcão.
O imposto, pela Receita. Ganho em opções e futuros paga quinze por cento; no day trade, vinte. Não há isenção de vinte mil. No futuro, o ganho é a soma dos ajustes, apurada quando você encerra a posição. Na opção que vence sem exercício, o prêmio vira perda de quem comprou e ganho de quem vendeu. Perdas em opções, futuros e ações à vista se compensam entre si, e as de day trade, só com day trade. O DARF e o cofrinho funcionam como você viu na aula onze ponto oito. Com opções e futuros, a conta fica trabalhosa: é um dos casos em que vale um contador.
E as crenças erradas.
"Derivativo é aposta." Para o especulador, pode ser. Para o importador, é seguro. O contrato é o mesmo; o que muda é para que se usa.
"Comprar opção é seguro, porque no máximo perco o prêmio." Perder cem por cento do prêmio é o resultado mais comum de uma opção fora do dinheiro que vence.
"Vender opção é renda garantida." O lançador sem o ativo pode perder sem limite.
"O futuro só cobra no vencimento." Cobra todo dia, e pode pedir mais margem.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, o básico: os tipos de derivativo. Depois, o aprofundamento: as contas.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Explique o que é um contrato futuro e uma opção, e quem ganha e quem perde em cada um." Marcas: "titular paga prêmio, lançador recebe ✓"; "'o futuro só acerta no vencimento' ✗ (ajuste diário)"; "'quem vende opção tem risco limitado' ✗". Lista "confira": "1 · direito × obrigação"; "2 · ajuste diário e margem no futuro"; "3 · o risco passa de um para outro, não some"; "4 · regras da B3 (3ª sexta-feira, exercício automático) com data e fonte".

**NARRAÇÃO:**
Peça a explicação e confira quatro coisas: a diferença entre direito e obrigação; o ajuste diário e a margem no futuro; que o risco passa de um para outro, não some; e que as regras da bolsa que ela citar tenham data e fonte. A IA costuma esquecer o ajuste diário e tratar o lançador como alguém de risco pequeno.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Comprei 1 minicontrato de dólar a 5.900; os ajustes foram 5.940, 5.870 e 5.910. Quanto ganhei ou perdi em cada dia e no total?" Confira: "+400; −700; +400; total +100 = (5.910 − 5.900) × 10 ✓"; "R$ 40, −70, +40 ✗ (esqueceu os R$ 10 por ponto)". "2 · Opção de compra, exercício R$ 50, prêmio R$ 2. Qual o ponto de equilíbrio e o resultado com o ativo a R$ 49 no vencimento?" Confira: "equilíbrio R$ 52; a R$ 49 vale zero: −R$ 2 por opção ✓"; "'perde R$ 1' ✗ (tratou como se tivesse o ativo)".

**NARRAÇÃO:**
Dois pedidos.
O primeiro, o ajuste diário. Cada ponto do minicontrato vale dez reais. A resposta certa é: mais quatrocentos, menos setecentos, mais quatrocentos, total de cem. Se a IA esquecer o tamanho do contrato e devolver quarenta, setenta e quarenta, corrija.
O segundo, a opção. Com exercício a cinquenta e prêmio de dois, o equilíbrio é cinquenta e dois. Com o ativo a quarenta e nove no vencimento, a opção vale zero e você perde o prêmio inteiro, dois reais por opção. Se a IA responder que você perdeu um real, ela confundiu a opção com o próprio ativo.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: um derivativo é um contrato que vale pelo que acontece com outro ativo. O futuro trava um preço e acerta todo dia, com margem. A opção dá um direito, que custa um prêmio movido pelo preço, pelo tempo e pela volatilidade. Em todos, o risco não some: passa de um para outro.
Este foi o último passo do módulo. Os vieses que atrapalham quem investe são o assunto do módulo catorze.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Você vendeu 1 minicontrato de dólar a 5.700. No dia seguinte, o ajuste foi 5.760. Você recebe ou paga, e quanto? *(→ A1)*
2. Uma opção de venda com exercício a R$ 30 custa R$ 1,20. Qual o ponto de equilíbrio e o resultado por opção se o ativo estiver a R$ 27 no vencimento? *(→ A3)*
3. Um exportador vai receber US$ 10.000 em três meses e teme que o dólar caia. Ele compra ou vende o futuro de dólar, e o que acontece se o dólar subir? *(→ A2)*

<details><summary>Respostas</summary>

1. **Paga R$ 600**: vendido, perde quando o preço sobe; 60 pontos × R$ 10. (A1)
2. Equilíbrio: 30 − 1,20 = **R$ 28,80**; a R$ 27, a opção vale 3,00 → 3,00 − 1,20 = **+R$ 1,80** por opção. (A3)
3. **Vende** o futuro: se o dólar cair, ganha no futuro o que perde ao converter; se subir, perde no futuro e ganha na conversão: trava o valor e abre mão da alta. (A2)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 25 min, fora do vídeo)

1. Na página do minicontrato de dólar da B3, anote tamanho, cotação, vencimento e liquidação, e calcule quanto vale um ponto (A1).
2. Escolha uma opção de compra e uma de venda de um ativo (como caso de estudo), anote preço de exercício, vencimento e prêmio, e diga, pela letra do código, o mês e o tipo (A4).
3. Para as duas, calcule o ponto de equilíbrio e o resultado no vencimento com o ativo 10% acima e 10% abaixo do preço de hoje (A3).
4. Escreva, em três linhas, quem ganha e quem perde em cada cenário, e quanto o lançador pode perder (A3, A5).

## Frase-resumo

> **Um derivativo é um contrato que vale pelo que acontece com outro ativo. O futuro trava um preço e acerta todo dia, com margem; a opção dá um direito, que custa um prêmio movido pelo preço, pelo tempo e pela volatilidade. O risco não some: passa de um para outro.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Derivativo | contrato cujo valor depende de outro ativo |
| Ativo-objeto | o ativo do qual o derivativo deriva (dólar, índice, ação, juros) |
| Termo | compra e venda combinada hoje para uma data futura, acerto no fim |
| Contrato futuro | termo padronizado na bolsa, com ajuste diário e margem |
| Ajuste diário | acerto diário de ganhos e perdas do futuro pelo preço de ajuste da bolsa |
| Margem de garantia | depósito exigido pela bolsa para cobrir perdas |
| Alavancagem | exposição muito maior que o dinheiro depositado |
| Opção de compra (call) | direito de comprar o ativo a um preço até/em uma data |
| Opção de venda (put) | direito de vender o ativo a um preço até/em uma data |
| Titular / lançador | quem compra o direito e paga o prêmio / quem vende o direito e assume a obrigação |
| Prêmio | preço da opção |
| Preço de exercício (strike) | preço combinado de compra ou venda na opção |
| Exercício | usar o direito da opção |
| Opção europeia / americana | exercício só no vencimento / a qualquer momento até ele |
| Valor intrínseco / valor do tempo | o que a opção daria se exercida agora / o resto do prêmio |
| Dentro / fora do dinheiro | exercer agora daria / não daria resultado positivo |
| Swap | troca de rendimentos sobre um valor de referência |
| Hedger, especulador, arbitrador | quem se protege, quem aceita o risco, quem lucra com diferenças de preço |
| Soma zero | o que um lado ganha no contrato, o outro perde |
