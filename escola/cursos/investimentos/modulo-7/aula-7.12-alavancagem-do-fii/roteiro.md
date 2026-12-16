# Aula 7.12 — Alavancagem do FII

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · FII II: métricas e documentos |
| Duração-alvo | ~11,6 min de narração (≈ 2.031 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno explica como um FII se endivida (obrigações por aquisição de imóveis, CRI emitido com lastro nos aluguéis, dívida em sociedade controlada, operação compromissada no papel); calcula a alavancagem (dívida ÷ patrimônio, ou ÷ ativos, dizendo qual) e o custo da dívida pelo indexador; acha a dívida no informe mensal da CVM, no relatório gerencial e nas demonstrações financeiras; explica por que a parcela vem antes do provento e por que dívida em CDI dói com a Selic alta; julga quando a dívida ajuda e quando atrapalha; e refuta "dívida do fundo não afeta o cotista". |
| Pré-requisito | Aulas 7.1 (os documentos oficiais → aula 7.1 A1, A2) e 7.4 (o resultado e as demonstrações → aula 7.4 A3); usa o valor do fundo para o mercado com a dívida (→ aula 7.11 A1), o pós-fixado e o prefixado (→ aula 3.1 A2), a conta do percentual do CDI (→ aula 2.3 A2) e os dados abertos da CVM (→ aula 6.4 A4) |
| Fontes (internas, não narradas) | Caderno `M7-metricas-de-fii.md` §5.4 ("no tijolo, 'obrigações por aquisição de imóveis'"; "no papel, operações compromissadas"; "a medida: dívida ÷ patrimônio líquido, e em que indexador"; "a parcela vem antes do provento… dívida em CDI fica mais cara com a Selic alta"; exemplo hipotético R$ 1 bilhão de PL, R$ 250 milhões a CDI + 1%, 25%, ~R$ 36,6 milhões por ano, ~R$ 5 milhões a mais com CDI + 2 pontos; "nas demonstrações financeiras… e na linha 'despesas financeiras' do fluxo de caixa do relatório"; MXRF11 out/2026 = R$ 0; "a M8 (pergunta 4) usa isso") (GRADE: "§5.4 Alavancagem → 7.12"; a GRADE cita também "CRI emitido"); O9; banco B4b, B13 · `02` §4 (alavancagem: "obrigações por aquisição de imóveis", dívida e indexador, "dívida em CDI dói com Selic alta [limiar não verificado]", demonstrações no Fundos.NET) · **CVM, Dados Abertos, Informe Mensal FII 2026**, https://dados.cvm.gov.br/dados/FII/DOC/INF_MENSAL/DADOS/inf_mensal_fii_2026.zip (arquivo de 12/12/2026, lido 2026-12-15), tabela `ativo_passivo`, campos `Obrigacoes_Aquisicao_Imoveis`, `Obrigacoes_Securitizacao_Recebiveis`, `Total_Passivo`; tabela `complemento`, `Patrimonio_Liquido`, `Cotas_Emitidas`: Pátria Log (CNPJ 11.728.688/0001-47), referência out/2026: obrigações por securitização R$ 1.157,0 milhões (set/2026: R$ 658,3 milhões), por aquisição R$ 10,3 milhões, PL R$ 7.656,9 milhões, 46.398.492 cotas; XP Malls (28.757.546/0001-00), out/2026 (versão 2): aquisição R$ 476,9 milhões, securitização R$ 367,5 milhões, PL R$ 7.096,0 milhões; FII Maxi Renda (MXRF11, 97.521.225/0001-25), out/2026 (versão 2): aquisição R$ 133,1 milhões, securitização 0, PL R$ 5.197,8 milhões; contas de % do PL: **[análise]** · **Fundos.NET, Relatório Gerencial do Pátria Log (HGLG11), novembro/2026**, id 1407904, https://fnet.bmfbovespa.com.br/fnet/publico/exibirDocumento?id=1407904&cvm=true (entregue 10/12/2026, lido 2026-12-15): "O Fundo encerrou o mês com 12,5% de alavancagem financeira e 13,8% se considerarmos o volume da dívida contraída via SPE"; metodologia "relação entre o saldo devedor e o valor total dos ativos do portfólio"; tabela "Dívidas e Evolução de Amortização": CRI Duque e Ribeirão R$ 12,1 mi IPCA 5,00%; São Carlos R$ 85,4 mi IPCA 5,25%; MELI 48 R$ 50,0 mi IPCA 6,25%; MELI 64 R$ 50,3 mi IPCA 6,25%; Raio 30 R$ 411,4 mi IPCA 5,93%; Vinci R$ 40,8 mi IPCA 7,50%; CRI HGLG Séries 1, 2 e 3: R$ 226,4 / 138,3 / 138,3 mi, CDI, 1,40% / 2,00% / 2,37%, início out/2026, prazo 5 anos, carência 59 meses; "Parcelas a Pagar" no balanço: R$ 197,5 mi em até 12 meses e R$ 1.185,1 mi depois de 12 meses (CRIs R$ 40,9 mi e R$ 1.090,2 mi); distribuição de novembro R$ 1,17/cota · somas por indexador (IPCA R$ 650,0 mi; CDI R$ 503,0 mi), spread médio ponderado do CDI (≈ 1,83 ponto), efeito de +2 pontos no CDI (≈ R$ 10 milhões por ano, ≈ R$ 0,02 por cota por mês): **[análise]**, contas nossas; "taxa 1,40% com indexador CDI" lido como CDI + 1,40% ao ano **[análise]** · operação compromissada como dívida típica do fundo de papel: do caderno, **[não verificado]** em documento de fundo nesta pesquisa · natureza dos R$ 133,1 milhões do MXRF11 (parcelas de aquisição, com ou sem juros): **[não verificado]**: o relatório de out/2026 mostra despesas financeiras de R$ 0; conferir nas demonstrações financeiras · "a dívida ajuda quando o imóvel rende mais que o custo da dívida": **[análise]** · quanto de dívida aceitar: decisão em aberto do dono (C-M8 "Em aberto", GRADE D8), não escolhida aqui · exemplos inventados: **[exemplo]** |
| Caso real | O Pátria Log (HGLG11) em outubro e novembro de 2026: no informe mensal à CVM, a linha "obrigações por securitização de recebíveis" passa de R$ 658 milhões em setembro para R$ 1.157 milhões em outubro, mês em que o fundo emitiu três séries de CRI atreladas ao CDI; no relatório de novembro, o gestor declara 12,5% de alavancagem sobre os ativos e lista cada dívida com indexador, taxa e prazo. Ao lado, o XP Malls (XPML11), com as duas formas de dívida no mesmo informe, e o MXRF11, com despesa financeira zero no relatório. Casos de estudo, não recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Reescreve o caderno M7 §5.4 no formato módulo → aulas. Novo: o "CRI emitido" que a GRADE pede, conferido no informe mensal da CVM (campo de securitização) e no relatório do HGLG11 (tabela de dívidas); a diferença entre dívida ÷ PL e dívida ÷ ativos; o caso do MXRF11 com obrigação no informe e despesa financeira zero. Banco: B4b (como P6) e B13 (como P9, com a nuance do informe). Formato novo do roteiro (dono, 2026-12-15). Decisões aplicadas por recomendação (dono avalia): D2 (aula AF7 dentro do módulo), D6 (Com a IA), D7 (Da prática [análise]); D8 (o limite de dívida aceitável não é escolhido aqui: a aula mostra como medir; o corte é do dono, módulo 8). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um fundo imobiliário desenhado como um prédio. Embaixo dele, uma corrente presa a um boleto: "parcela". Um balão: "fundo imobiliário também tem dívida?".

**NARRAÇÃO:**
Você pensa no fundo imobiliário como dono de imóveis que recebem aluguel. Muitos também devem dinheiro: compraram um imóvel a prazo, ou pegaram um empréstimo dando os aluguéis como garantia. Esta aula ensina a achar essa dívida, a medi-la, e por que ela passa na frente do seu provento.

### 2. O conceito: a dívida e quem recebe primeiro (≈ 1 min 55 s)

**TELA:** três formas de dívida em cartões. "Obrigações por aquisição de imóveis: o fundo comprou a prazo e deve as parcelas". "CRI emitido com lastro nos aluguéis: o fundo antecipa aluguéis futuros e paga juros por isso (no informe da CVM: 'obrigações por securitização de recebíveis')". "No fundo de papel: operação compromissada, empréstimo com os próprios CRIs como garantia". Depois, uma fila de pagamento: "1 · custos e despesas → 2 · juros e parcelas da dívida → 3 · o que sobra → seu provento". Embaixo: "alavancagem = dívida ÷ patrimônio (ou ÷ ativos: diga qual) · e em que indexador".

**NARRAÇÃO:**
Um fundo imobiliário pode se endividar de algumas formas.
A mais simples é comprar um imóvel **a prazo**. O fundo paga uma parte à vista e deve o resto em parcelas. No informe oficial, isso aparece como obrigações por aquisição de imóveis.
Outra é emitir um **CRI com lastro nos aluguéis**. O CRI você conheceu no módulo seis, como o título que os fundos de papel compram. Aqui é o contrário: o fundo de tijolo é quem deve. Ele usa os aluguéis futuros de um imóvel como lastro, recebe o dinheiro hoje e paga juros por isso. No informe, aparece como obrigações por securitização de recebíveis.
Nos fundos de papel, segundo o nosso caderno de estudo, a forma mais comum é a **operação compromissada**: o fundo pega dinheiro emprestado dando os próprios CRIs como garantia, para comprar mais CRIs.
A medida se chama **alavancagem**: a dívida dividida pelo patrimônio do fundo. E, junto, uma pergunta: em que **indexador** está a dívida, prefixado, inflação ou CDI.
Por que isso importa para você? Porque existe uma fila. O dinheiro que entra paga primeiro os custos, depois os juros e as parcelas da dívida, e só o que sobra vira provento. Se a renda cai e a parcela não, quem perde é o provento.

### 3. Exemplo real: um fundo que emitiu CRI (≈ 1 min 30 s)

**TELA:** o informe mensal à CVM do Pátria Log (HGLG11), campo "obrigações por securitização de recebíveis": "set/2026: R$ 658 milhões → out/2026: R$ 1.157 milhões". Ao lado, a tabela de dívidas do relatório de novembro de 2026: seis CRIs em IPCA (taxas de 5,00% a 7,50%) e três novos, de outubro de 2026, em CDI ("CDI + 1,40%, + 2,00%, + 2,37%", R$ 503 milhões, prazo de 5 anos). Um destaque: "alavancagem financeira: 12,5% (saldo devedor ÷ ativos) · 13,8% com a dívida da SPE". Rodapé: "CVM Dados Abertos e Fundos.NET id 1407904, lidos em 15/12/2026 · caso de estudo, não recomendação".

**NARRAÇÃO:**
Um caso real. O Pátria Log, fundo de galpões, informa à CVM todo mês quanto deve. Na linha de obrigações por securitização de recebíveis, a dos CRIs que ele emitiu, havia seiscentos e cinquenta e oito milhões em setembro de 2026. Em outubro, um bilhão cento e cinquenta e sete milhões. O que aconteceu no meio?
O relatório gerencial de novembro responde. Na tabela de dívidas, há seis CRIs antigos corrigidos pela inflação, com taxas de cinco a sete e meio por cento acima do IPCA, e três novos, emitidos em outubro de 2026, atrelados ao **CDI**, somando uns quinhentos milhões.
O gestor resume num número: doze vírgula cinco por cento de alavancagem, e explica a conta numa nota: o saldo devedor dividido pelo valor total dos ativos. Com uma dívida feita numa empresa controlada pelo fundo, uma SPE, sobe para treze vírgula oito.
Três lições num caso só: a dívida aparece num documento oficial, o relatório diz o indexador de cada parte, e o gestor escolhe o denominador. Você precisa saber qual.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado: "dívida: compra imóveis sem emitir cotas, pode aumentar a renda por cota". Do outro: "parcela fixa na frente do provento", "custo que sobe com os juros", "menos folga na crise". Etiqueta: "dívida amplia: para cima e para baixo".

**NARRAÇÃO:**
A dívida não é vilã. Ela deixa o fundo comprar imóveis sem emitir cotas novas e, se o imóvel render mais do que a dívida custa, aumenta a renda de cada cota. O preço é a fila: a parcela vem antes do provento, o custo pode subir com os juros, e o fundo tem menos folga quando a renda cai. A dívida amplia o resultado, para os dois lados.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "três perguntas para toda dívida: quanto, quanto custa e quando vence".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: para cada dívida que achar, responda três perguntas. Quanto é, em proporção do patrimônio. Quanto custa, e em que indexador. E quando vence. Sem as três, você não sabe o tamanho do risco.

### 6. Aprofundando (≈ 5 min 50 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · as formas da dívida de um FII", "A2 · a medida: dívida ÷ patrimônio e o indexador", "A3 · onde achar a dívida", "A4 · por que a parcela vem antes do provento", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: o fundo pode dever por compra a prazo, por CRI emitido ou, no papel, por compromissada; a medida é a alavancagem, com o indexador ao lado; e a dívida passa na frente do provento. Agora, cinco partes: as formas em detalhe, as contas, onde achar, a conta do provento, e as crenças erradas.

#### A1 — As formas da dívida de um FII

**TELA:** quatro linhas. "1 · Compra a prazo → 'obrigações por aquisição de imóveis' · ex.: parcelas a pagar ao vendedor". "2 · CRI com lastro nos aluguéis → 'obrigações por securitização de recebíveis' · ex.: os CRIs do HGLG11". "3 · Dívida numa SPE (sociedade controlada pelo fundo) → aparece à parte; no HGLG11, eleva a alavancagem de 12,5% para 13,8%". "4 · No papel: operação compromissada (do caderno; [não verificado] em documento de fundo)". Ao lado, o balanço do HGLG11 em nov/2026: "parcelas a pagar: R$ 197,5 milhões em até 12 meses · R$ 1.185,1 milhões depois de 12 meses". Embaixo, a outra ponta: "XPML11, informe de out/2026: aquisição R$ 476,9 mi + securitização R$ 367,5 mi".

**NARRAÇÃO:**
As formas, uma a uma.
**Compra a prazo.** O fundo compra um imóvel e combina pagar parte depois. A dívida é com o vendedor, em parcelas, às vezes corrigidas por um índice. No informe mensal à CVM, entra como obrigações por aquisição de imóveis.
**CRI com lastro nos aluguéis.** O fundo cede a uma securitizadora o direito de receber aluguéis futuros de um imóvel; a securitizadora emite um CRI, vende a investidores e entrega o dinheiro ao fundo. O fundo paga esse CRI com juros, ao longo dos anos. No informe, é a linha de securitização de recebíveis. Foi o caso real.
**Dívida numa SPE.** Às vezes o imóvel fica dentro de uma empresa que o fundo controla, uma sociedade de propósito específico, e a dívida fica nela. Ela não aparece nas mesmas linhas, mas pesa igual. O gestor do caso real mostra os dois números: com e sem essa dívida.
**No papel**, o nosso caderno de estudo cita a operação compromissada: o fundo vende CRIs com o compromisso de recomprá-los depois, por um preço maior, o que na prática é um empréstimo com garantia. Não conferimos esse uso num documento de fundo nesta pesquisa; trate como ponto a verificar no fundo que você estudar.
E um fundo pode ter mais de uma forma ao mesmo tempo. Um fundo de shoppings, o XP Malls, informou em outubro de 2026 as duas: quatrocentos e setenta e sete milhões em compras a prazo e trezentos e sessenta e sete milhões em securitização.
Repare ainda no prazo. O balanço do caso real separa o que vence em até doze meses, cento e noventa e oito milhões, do que vence depois. A parte de curto prazo é a que precisa de caixa logo.

#### A2 — A medida: dívida ÷ patrimônio e o indexador

**TELA:** um exemplo, marcado "[exemplo]": "patrimônio R$ 1 bilhão · dívida R$ 250 milhões a CDI + 1% · alavancagem = 250 ÷ 1.000 = 25% do PL · juros por ano: 250 × (13,65% + 1%) ≈ R$ 36,6 milhões · CDI + 2 pontos: 250 × 2% = R$ 5 milhões a mais por ano". Depois, o caso real com dois denominadores, marcado "[conta nossa]": "HGLG11, out/2026: (1.157,0 + 10,3) ÷ PL 7.656,9 ≈ 15,2% do PL · gestor: 12,5% dos ativos". Por fim, o indexador da dívida do HGLG11: "IPCA: R$ 650 mi (≈ 56%) · CDI: R$ 503 mi (≈ 44%), spread médio ≈ 1,83 ponto".

**NARRAÇÃO:**
A conta, primeiro com um exemplo. Um fundo com um bilhão de reais de patrimônio deve duzentos e cinquenta milhões, a CDI mais um por cento ao ano. Alavancagem: duzentos e cinquenta divididos por mil, vinte e cinco por cento do patrimônio.
O custo: com o CDI a treze vírgula sessenta e cinco, mais um, os juros são de uns trinta e seis milhões e seiscentos mil reais por ano. Se o CDI subir dois pontos, saem mais cinco milhões por ano, dinheiro que, sem a dívida, poderia virar provento.
Agora, o denominador. O mesmo número pode ser dito de dois jeitos. Dívida dividida pelo **patrimônio**, que é o que sobra para os cotistas, ou dividida pelos **ativos**, que é tudo o que o fundo tem, inclusive o que foi comprado com a dívida. Sobre os ativos o número sai menor. No caso real, o gestor diz doze vírgula cinco por cento, sobre os ativos. Pela nossa conta com o informe da CVM, sobre o patrimônio, dá perto de quinze. Nenhum está errado; errado é comparar um fundo com o outro misturando os dois.
E o indexador. Pela tabela do relatório, uns cinquenta e seis por cento da dívida do caso real são corrigidos pelo IPCA e uns quarenta e quatro por cento pelo CDI, a uma média de quase dois pontos acima dele. Lembre da diferença que você viu no módulo três: a dívida em IPCA acompanha a inflação, como o aluguel; a dívida em CDI acompanha a Selic, e o aluguel não.

#### A3 — Onde achar a dívida

**TELA:** três lugares. "1 · Informe mensal (dados abertos da CVM, tabela de ativo e passivo): 'obrigações por aquisição de imóveis', 'obrigações por securitização de recebíveis', 'total do passivo'; o patrimônio está na tabela complemento". "2 · Relatório gerencial: seção de dívidas (quando existe) e a linha 'despesas financeiras' do fluxo de caixa". "3 · Demonstrações financeiras (semestrais, auditadas): notas explicativas com taxa, prazo, garantia e vencimentos". Um caso à parte: "MXRF11, out/2026: relatório → despesas financeiras R$ 0 · informe mensal → obrigações por aquisição R$ 133,1 milhões (≈ 2,6% do PL) · natureza: [não verificado], conferir nas demonstrações".

**NARRAÇÃO:**
Três lugares, como a primeira aula deste módulo ensinou.
O primeiro é o **informe mensal**, que todo fundo manda à CVM. Nos dados abertos, a tabela de ativo e passivo tem as linhas de obrigações por aquisição de imóveis e por securitização de recebíveis, e o total do que o fundo deve. O patrimônio fica na tabela de complemento. Com as duas, você calcula a alavancagem sobre o patrimônio de qualquer fundo, mês a mês.
O segundo é o **relatório gerencial**. Alguns fundos têm uma seção de dívidas, como no caso real, com cada dívida, o indexador, a taxa e o vencimento. Em todos, procure no fluxo de caixa a linha de despesas financeiras: é o juro que saiu naquele mês.
O terceiro são as **demonstrações financeiras**, semestrais e auditadas. Nas notas explicativas estão os detalhes: taxa, prazo, garantias, quando vence cada parte.
E um cuidado, com o fundo que acompanha o curso. No relatório de outubro de 2026, a linha de despesas financeiras do MXRF11 era zero. Mas, no informe mensal do mesmo mês, o fundo declarava cento e trinta e três milhões em obrigações por aquisição de imóveis, perto de dois e meio por cento do patrimônio. Não sabemos, só com esses dois documentos, se essa obrigação paga juros. O que a aula ensina é a regra: despesa financeira zero não quer dizer obrigação zero. Quando os dois documentos parecem discordar, as demonstrações financeiras explicam.

#### A4 — Por que a parcela vem antes do provento

**TELA:** uma conta, marcada "[conta nossa]", com o caso real: "dívida em CDI do HGLG11: R$ 503 milhões · CDI sobe 2 pontos → 503 × 2% ≈ R$ 10 milhões a mais de juros por ano · ÷ 46,4 milhões de cotas ≈ R$ 0,22 por cota por ano ≈ R$ 0,018 por mês · provento de nov/2026: R$ 1,17 por mês → ≈ 1,5% do provento". Depois, a regra geral, marcada "[análise]": "imóvel rende 9% (cap rate) × dívida custa 7% → a dívida ajuda · imóvel rende 9% × dívida custa 14% → a dívida tira renda do cotista". Um cartão: "a renda pode cair (vacância, aula 7.10); a parcela, não".

**NARRAÇÃO:**
Por que a dívida mexe no provento? Porque o provento é o que sobra.
Com o caso real, uma conta nossa. A parte da dívida em CDI é de uns quinhentos milhões. Se o CDI subir dois pontos, saem uns dez milhões de reais a mais de juros por ano. Divididos por quarenta e seis milhões de cotas, uns vinte e dois centavos por cota por ano, menos de dois centavos por mês. Contra um provento de um real e dezessete por mês, é perto de um e meio por cento. Pequeno, porque a dívida é pequena perto do fundo. Num fundo com alavancagem três vezes maior, toda em CDI, o efeito seria três vezes maior.
Agora, quando a dívida ajuda e quando atrapalha. Raciocínio nosso: se os imóveis comprados com a dívida rendem mais do que ela custa, a dívida aumenta a renda de cada cota. Um imóvel com cap rate de nove por cento, financiado por uma dívida que custa sete, deixa sobra para o cotista. Se a dívida custa catorze, como uma dívida em CDI com a Selic alta, cada real emprestado tira renda do cotista.
E o ponto mais importante: a renda pode cair, por vacância ou inadimplência, como na aula sete ponto dez. A parcela, não. É assim que uma dívida que parecia confortável vira corte de provento.
Quanto de dívida é aceitável é uma escolha, não uma conta: o curso deixa esse limite para quem decide, e o módulo oito usa estas medidas para julgar a solidez de um fundo.

#### A5 — As crenças erradas

**TELA:** quatro frases que ganham ✗. "Dívida do fundo não afeta o cotista." "Fundo sem dívida é sempre melhor." "A alavancagem está na capa do relatório." "12,5% de um fundo = 12,5% de outro." Cada uma com a resposta ao lado.

**NARRAÇÃO:**
Quatro crenças erradas.
"Dívida do fundo não afeta o cotista." O fundo é dos cotistas. A parcela sai do mesmo dinheiro que pagaria o provento.
"Fundo sem dívida é sempre melhor." Menos risco, sim. Mas uma dívida barata, em IPCA, para comprar um imóvel que rende mais do que ela custa, pode aumentar a renda por cota. O que preocupa é a dívida cara, curta ou em CDI quando a renda não acompanha.
"A alavancagem está na capa." Raramente. Procure no informe mensal, na seção de dívidas do relatório, nas despesas financeiras e nas demonstrações.
"Doze e meio por cento de um fundo é igual a doze e meio de outro." Só com o mesmo denominador. Sobre os ativos o número sai menor do que sobre o patrimônio.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: a alavancagem a partir do informe. Depois, o aprofundamento: o efeito da Selic no provento.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Estes são os campos do informe mensal de um FII [obrigações por aquisição, obrigações por securitização, patrimônio líquido]. Qual a alavancagem sobre o patrimônio?" A resposta aparece. Marcas: "somou as duas obrigações ✓"; "dividiu pelo PL e disse o denominador ✓"; "usou só uma das linhas ✗"; "dividiu pelo total do passivo ✗". Lista "confira": "1 · as duas formas de dívida", "2 · o denominador dito", "3 · a data do informe".

**NARRAÇÃO:**
Cole os campos do informe mensal e peça a alavancagem sobre o patrimônio. Confira três pontos. Ela somou as duas formas de dívida, compra a prazo e securitização? Disse sobre o quê dividiu? E a data é a do informe que você colou? Um erro comum é usar só uma linha, ou dividir pelo total do passivo, que inclui coisas que não são dívida, como rendimentos a distribuir.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Esta é a tabela de dívidas do relatório [cole]. Separe por indexador e calcule quanto os juros sobem se o CDI subir 2 pontos, por cota." Confira: "só a parte em CDI sobe ✓; divide pelo número de cotas ✓; aplicou a alta também à dívida em IPCA ✗; somou a carência como se fosse juro ✗". "2 · Este fundo tem dívida perigosa?" Confira: "responde com quanto, custo e vencimento, e diz que o limite é escolha ✓; dá um 'limite seguro' sem fonte ✗".

**NARRAÇÃO:**
Dois pedidos do aprofundamento.
Primeiro, a conta da Selic. Cole a tabela de dívidas e peça o efeito de dois pontos a mais no CDI, por cota. Confira se só a parte em CDI subiu: a dívida em IPCA não muda com a Selic. E confira a divisão pelo número de cotas.
Segundo, o julgamento. Pergunte se o fundo tem dívida perigosa. A boa resposta mostra quanto, quanto custa e quando vence, e diz que o limite é uma escolha. Desconfie de um "limite seguro" sem fonte: o curso não achou uma régua oficial para isso.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: papel × tijolo quando os juros sobem e descem".

**NARRAÇÃO:**
Resumindo: um fundo imobiliário pode dever por compra a prazo, por CRI emitido ou por compromissada. Meça a dívida sobre o patrimônio, dizendo o denominador, veja o indexador e o vencimento, e lembre que a parcela vem antes do provento.
A Selic apareceu de novo nesta aula. Na próxima, ela é a personagem principal: o que acontece com a renda e com a cota de um fundo de papel e de um de tijolo quando os juros sobem ou caem.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. O informe mensal de um fundo mostra R$ 90 milhões em obrigações por aquisição de imóveis, R$ 210 milhões em obrigações por securitização de recebíveis e patrimônio líquido de R$ 1,5 bilhão. Qual a alavancagem sobre o patrimônio? *(→ §2, A2, A3)*
2. Dois fundos têm a mesma alavancagem de 20% do patrimônio. A dívida do X é toda em IPCA + 6%; a do Y é toda em CDI + 1,5%. A Selic vai subir. Qual provento corre mais risco, e por quê? *(→ A2, A4)*
3. O relatório de um fundo mostra despesas financeiras de R$ 0 no mês. Dá para concluir que o fundo não tem dívida? O que você confere? *(→ A3)*

<details><summary>Respostas</summary>

1. (90 + 210) ÷ 1.500 = 20% do patrimônio. (§2, A2, A3)
2. O do Y: os juros da dívida em CDI sobem com a Selic e saem antes do provento; a do X segue a inflação, como os aluguéis. (A2, A4)
3. Não. Confira o informe mensal (obrigações por aquisição e por securitização) e as demonstrações financeiras; pode haver obrigação sem juros no mês, ou dívida numa SPE. (A3)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 25 min, fora do vídeo)

1. Escolha um fundo de tijolo do IFIX (caso de estudo, não recomendação) e ache o CNPJ (aula 5.7 A1).
2. Nos dados abertos da CVM, baixe o informe mensal do ano e ache as linhas do fundo: obrigações por aquisição de imóveis e por securitização de recebíveis (tabela de ativo e passivo) e o patrimônio líquido (tabela de complemento) (A3; aula 6.4 A4).
3. Calcule a alavancagem sobre o patrimônio no último mês e seis meses antes. Subiu ou caiu? (A2)
4. Abra o último relatório gerencial no Fundos.NET. Ache a seção de dívidas, se houver, e a linha de despesas financeiras. Anote o indexador e o vencimento de cada dívida, e o denominador que o gestor usa (A3; aula 7.1 A1).
5. Se houver dívida em CDI, calcule o efeito de 2 pontos a mais no CDI, por cota por mês, e compare com o último provento (A4).

## Frase-resumo

> **Um FII pode dever por compra a prazo, por CRI emitido ou por compromissada. Meça a dívida sobre o patrimônio, dizendo o denominador, veja o indexador e o vencimento: a parcela vem antes do provento.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Alavancagem | dívida ÷ patrimônio líquido (ou ÷ ativos, dizendo qual) |
| Obrigações por aquisição de imóveis | parcelas que o fundo ainda deve pela compra de imóveis a prazo |
| CRI com lastro nos aluguéis (securitização de recebíveis) | o fundo cede aluguéis futuros, recebe o dinheiro hoje e paga o CRI com juros |
| SPE (sociedade de propósito específico) | empresa controlada pelo fundo, criada para um imóvel ou projeto; pode ter dívida própria |
| Operação compromissada | venda de títulos com compromisso de recompra; na prática, empréstimo com garantia |
| Despesas financeiras | juros pagos pela dívida no período; linha do fluxo de caixa do relatório |
| Saldo devedor | quanto ainda falta pagar de uma dívida |
| Carência | período em que a dívida não amortiza o principal |
| Indexador da dívida | o índice que corrige a dívida: prefixado, IPCA ou CDI |
