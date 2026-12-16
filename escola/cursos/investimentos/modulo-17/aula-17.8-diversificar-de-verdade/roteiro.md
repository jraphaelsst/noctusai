# Aula 17.8 — Diversificar de verdade

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 17 · Estratégias e composição de carteiras |
| Duração-alvo | ~9,8 min de narração (≈ 1.714 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno diversifica uma carteira nas **cinco dimensões** — classe, segmento, gestor, indexador e devedor (ou emissor) —, mede a carteira numa **matriz** ativo × dimensão com a porcentagem de cada fatia, **conta fatores e não ativos** (fundos do mesmo gestor e indexador são um fator só), acha a **sobreposição** escondida em fundos de fundos, ETFs e no mesmo devedor espalhado por vários fundos, aplica o limite do FGC por **conglomerado** ao espalhar renda fixa entre emissores, e refuta "muitos ativos = diversificado" com o caso de março de 2023. |
| Pré-requisito | Aula 17.7 (fronteira; misturar classes → aula 17.7 A2); aula 17.6 (risco específico × sistemático → aula 17.6 A1, A4); aula 17.5 (correlação → aula 17.5 A1); aula 8.3 (concentração dentro de um fundo e a armadilha do "emissor" → aula 8.3 A1, A2); aula 6.3 (tipos de FII e o FoF → aula 6.3 A2); aula 6.12 (composição de um fundo → aula 6.12 A2); aula 2.8 (FGC por conglomerado → aula 2.8 A1, A2, A4); aula 3.9 (risco de crédito de CDB/LCI/LCA → aula 3.9 A4); aula 11.7 (o ETF por dentro → aula 11.7 A4); aula 6.4 (segmentos e juros → aula 6.4 A2); aula 7.13 (papel CDI+ no ciclo de juros → aula 7.13 A1) |
| Fontes (internas, não narradas) | GRADE, linha 17.8 ("diversificar por classe, segmento, gestor, indexador e devedor, e refutar 'muitos ativos = diversificado' na carteira inteira"; C-Pro I 4.4; `08` §5 item 6 [análise]; C-M8 §2 "O mesmo vale para a sua carteira"; era a v0 9.3) · **caderno C-M8 §2** (trazido por inteiro para a carteira): "conte por devedor e grupo econômico, não por CRI"; o caso de 29/03/2023; "Cinquenta CRIs do mesmo grupo, ou vinte galpões alugados para varejistas, são um risco, não vinte. O mesmo vale para a sua carteira: fundos do mesmo gestor e indexador são um fator (`07` §7)"; maior CRI do MXRF11 4,86% do PL · **caderno C-M6 §2.3** (concentração: imóvel, inquilino, devedor, região) · `07` §7 ("FIIs de papel do mesmo gestor e indexador são **um** fator, não vários") · `08` §5 item 6 (crença "muitos ativos = diversificado", [análise], Lacuna L1 da GRADE) · `10` §3: calote de 29/03/2023, CRIs da Forte Securitizadora ligados à Gramado Parks; no dia DEVA11 −18,0%, VSLH11 −13,4%, HCTR11 −13,4%, TORD11 −9,7% (T4, InfoMoney, https://www.infomoney.com.br/onde-investir/quatro-fiis-de-papel-reportam-atraso-no-pagamento-de-cris-ligados-a-pelo-menos-7-projetos-cotas-despencam/, via `10` e caderno C-M8 §2); em 12 meses, HCTR11 −55%, DEVA11 −47,5%, TGAR11 −66,7%, URPR11 −59,6% (`10` §3) · MXRF11, out/2026: CRI 73,5%, FIIs 13,3%, permutas 5,8%, caixa 7,3% (aula 6.12) · FGC: R$ 250 mil por pessoa por instituição ou conglomerado; R$ 1 milhão a cada 4 anos (aula 2.8, Res. CMN 4.222 e regulamento do FGC lidos lá) · **B3, COTAHIST 2025 e 2026**, https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2026.ZIP e `_A2025.ZIP` (lidos 2026-12-16): correlações mensais de preço, fev/2025–nov/2026, **[análise]**: KNCR11 × KNIP11 +0,50 (mesma gestora, indexadores diferentes); KNCR11 × HGLG11 −0,21; HGLG11 × XPML11 +0,54; carteira de três FIIs de papel (MXRF11, KNCR11, KNIP11, pesos iguais): risco 4,40% × média individual 5,75%; carteira KNCR11/HGLG11/XPML11: 5,70% × 7,28% · a carteira de oito fundos da Bia: **[exemplo]** · Da prática: **[análise]** |
| Caso real | Março de 2023 (caso de estudo, não recomendação): CRIs ligados a um mesmo grupo, a Gramado Parks, atrasaram, e quatro fundos de papel "diferentes" caíram no mesmo dia, de 9,7% a 18%; nos 12 meses seguintes, fundos de papel high yield perderam de 47% a 67%. Quem tinha quatro desses fundos tinha quatro ativos e um risco só. E, nos dados de 2025–2026, dois fundos da mesma gestora (KNCR11 e KNIP11) andaram juntos (correlação 0,50), enquanto um fundo de papel CDI e um de galpões (KNCR11 e HGLG11) andaram em sentidos opostos (−0,21). |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-16): primeira versão (era a v0 9.3; GRADE: "a escrever"). Traz o caderno C-M8 §2 ("o mesmo vale para a sua carteira", conte por devedor e grupo, o caso de 2023) e C-M6 §2.3 aplicados à carteira inteira. **Promessas cumpridas:** aula 8.3 ("o mesmo vale para a sua carteira"; "como espalhar o dinheiro entre fundos"; fundos do mesmo gestor ou indexador são um risco → §2, A1, A2); aula 2.6 ("como distribuir o dinheiro entre vários investimentos" → §2, A1); aula 3.9 ("como dividir dinheiro entre emissores" → A4); aula 6.4 ("como juntar segmentos numa carteira" → A1, A2); aula 14.4 (concentração e diversificação da carteira → A1, A5); README do módulo 11 (ETF como peça da carteira → A3); `07` §7 (fatores → A2). **Decisões aplicadas por recomendação (dono avalia):** GRADE D6, D7; GRADE D8 (a aula mede a concentração e não fixa limites: os tetos são a aula seguinte, e o número é do investidor); Lacuna L1 (a crença "muitos ativos = diversificado" segue [análise] como crença; o caso de 2023 a refuta). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma tela de corretora com doze linhas de fundos, cada uma com um nome diferente. Uma etiqueta orgulhosa: "12 ativos!". Uma lupa passa por cima e as linhas se agrupam por cor: oito ficam da mesma cor.

**NARRAÇÃO:**
Doze fundos na carteira. Parece diversificado. Mas, se oito deles dependem da mesma coisa, você não tem doze apostas. Tem quatro, ou cinco, e uma delas é enorme.
Nesta aula, como diversificar de verdade: contando o que importa, e não o número de linhas.

### 2. O conceito: cinco dimensões, e contar fatores (≈ 2 min)

**TELA:** cinco colunas, cada uma uma dimensão. "**1 · Classe:** renda fixa, fundos imobiliários, ações, dólar". "**2 · Segmento:** dentro da classe — papel, logística, shopping, escritório…; nas ações, setor". "**3 · Gestor** (e administrador): quem decide e quem guarda". "**4 · Indexador:** CDI, IPCA, prefixado, câmbio". "**5 · Devedor ou emissor:** quem, no fim, paga — o devedor do CRI, o banco do CDB, o governo". Embaixo, a regra: "**fator** = uma fonte de risco que move vários ativos juntos · conte fatores, não ativos". E a frase do caderno: "cinquenta CRIs do mesmo grupo são um risco, não cinquenta; o mesmo vale para a sua carteira".

**NARRAÇÃO:**
Na aula dezessete seis, você viu que diversificar tira o risco próprio de cada ativo. Mas isso só funciona se os ativos forem diferentes **naquilo que pode dar errado**. Por isso, diversificar de verdade é olhar a carteira em cinco dimensões.
A **classe**: renda fixa, fundos imobiliários, ações, dólar. São mercados que reagem diferente ao mesmo choque.
O **segmento**, dentro da classe: nos fundos imobiliários, papel, galpões, shoppings, escritórios; nas ações, o setor.
O **gestor**, quem decide, e o administrador, quem guarda. Um erro de gestão contamina todos os fundos que ele toca.
O **indexador**: CDI, inflação, prefixado, câmbio. Fundos indexados ao CDI sobem e descem de renda juntos quando a Selic muda.
E o **devedor**, ou emissor: quem, no fim, paga. O devedor do título de um fundo, o banco de um CDB, o governo.
A regra que amarra tudo: conte **fatores**, não ativos. Um fator é uma fonte de risco que move vários ativos juntos. O caderno antigo do curso dizia assim: cinquenta títulos do mesmo grupo são um risco, não cinquenta. E o mesmo vale para a sua carteira: fundos do mesmo gestor e do mesmo indexador são um fator só.

### 3. Exemplo real: março de 2023, quatro fundos e um risco (≈ 1 min 45 s)

**TELA:** uma manchete reconstituída, "29/03/2023": "CRIs ligados à Gramado Parks atrasam". Quatro barras vermelhas no mesmo dia: "DEVA11 −18,0% · VSLH11 −13,4% · HCTR11 −13,4% · TORD11 −9,7%". Uma seta une as quatro a um só nome: "mesmo grupo devedor, securitizadora Forte". Depois, os 12 meses seguintes, fundos de papel high yield: "HCTR11 −55% · DEVA11 −47,5% · TGAR11 −66,7% · URPR11 −59,6%". Um contraste com dados de 2025–2026 [análise]: "KNCR11 × KNIP11 (mesma gestora): correlação +0,50" · "KNCR11 × HGLG11 (papel CDI × galpões, gestoras diferentes): −0,21". Rodapé: "InfoMoney, 29/03/2023, via pesquisa `10` §3; B3, COTAHIST; contas nossas · casos de estudo, não recomendação".

**NARRAÇÃO:**
Março de dois mil e vinte e três. Títulos de dívida imobiliária ligados a um mesmo grupo, a Gramado Parks, atrasaram os pagamentos. No mesmo dia, quatro fundos de papel caíram: dezoito por cento, treze e pouco, treze e pouco, quase dez. Eram fundos diferentes, de gestoras diferentes, com nomes diferentes. Mas tinham, por dentro, o mesmo devedor.
Nos doze meses seguintes, fundos de papel de alto risco perderam de quarenta e sete a sessenta e sete por cento.
Quem tinha quatro desses fundos tinha quatro linhas na corretora e um risco só.
Agora, um contraste mais tranquilo, com preços de dois mil e vinte e cinco e dois mil e vinte e seis. Dois fundos de papel da mesma gestora, um no CDI e outro na inflação, tiveram correlação de zero vírgula cinco: andaram bastante juntos. Um fundo de papel no CDI e um fundo de galpões logísticos, de gestoras diferentes, tiveram correlação de menos zero vírgula dois: andaram em sentidos opostos. A segunda dupla diversifica muito mais que a primeira, com o mesmo número de fundos.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado: "diversificar nas cinco dimensões: nenhum devedor, gestor ou indexador derruba a carteira sozinho". Do outro: "mais documentos para ler · às vezes, abrir mão do fundo que paga mais (o mais concentrado) · mais trabalho para conferir a sobreposição".

**NARRAÇÃO:**
O que você abre mão. Diversificar nas cinco dimensões dá trabalho: mais relatórios para ler e mais sobreposição para conferir. E às vezes significa deixar de lado o fundo que paga mais, porque o yield alto costuma vir de um risco concentrado. A troca é essa: um pouco menos de renda hoje, em troca de nenhum devedor, gestor ou indexador derrubar tudo de uma vez.

### 5. Da prática (≈ 20 s)

**TELA:** um cartão "[análise]": "faça a matriz: uma linha por ativo, uma coluna por dimensão, e some cada coluna; a maior fatia de cada coluna é o seu risco escondido".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: faça uma tabela com uma linha por ativo e uma coluna por dimensão, e some cada coluna. A maior fatia de cada coluna é o risco que estava escondido atrás do número de linhas.

### 6. Aprofundando (≈ 6 min 30 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · as cinco dimensões: classe, segmento, gestor, indexador e devedor", "A2 · contar fatores, não ativos", "A3 · sobreposição: FoF, ETF e o mesmo devedor em vários fundos", "A4 · emissor e garantia na renda fixa", "A5 · o caso de 2023, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: cinco dimensões e contar fatores. Agora, cinco partes: a matriz com números, como contar fatores, onde a sobreposição se esconde, como espalhar a renda fixa entre emissores, e o caso de dois mil e vinte e três com as crenças erradas.

#### A1 — As cinco dimensões: classe, segmento, gestor, indexador e devedor

**TELA:** a carteira da Bia, inventada, marcada "[exemplo]": oito fundos com pesos. "F1 papel high grade CDI · gestora K · 15%" · "F2 papel high yield CDI · gestora K · 15%" · "F3 papel IPCA · gestora K · 15%" · "F4 papel misto · gestora X · 15%" · "F5 papel high yield CDI · gestora Y · 10%" · "F6 galpões · gestora P · 10%" · "F7 shopping · gestora X · 10%" · "F8 fundo de fundos · gestora Z · 10%". As somas por coluna aparecem uma a uma: "classe: 100% FII" · "segmento: papel 70% · galpões 10% · shopping 10% · FoF 10%" · "gestor: K 45% · X 25% · P, Y, Z 10% cada" · "indexador (papel): CDI 40% · IPCA 15% · misto 15%" · "high yield: 25%". Três fatias ficam vermelhas: "100% numa classe", "45% numa gestora", "70% em papel". Uma nota: "Selic cai → a renda do papel CDI cai junto (aula 7.13 A1)".

**NARRAÇÃO:**
A matriz, com a carteira inventada da Bia, que quer renda mensal com fundos imobiliários. Ela tem oito fundos.
Some cada coluna.
Classe: cem por cento em fundos imobiliários. É a escolha da finalidade dela, e tudo bem, mas é bom saber: todo o risco do mercado de fundos imobiliários, o da aula dezessete seis, está inteiro na carteira.
Segmento: setenta por cento em papel, dez em galpões, dez em shopping, dez num fundo de fundos.
Gestor: quarenta e cinco por cento numa só gestora, a K, espalhados em três fundos. Vinte e cinco em outra.
Indexador, dentro do papel: quarenta por cento da carteira em títulos ligados ao CDI.
E vinte e cinco por cento em fundos de alto risco de crédito.
Oito linhas, mas três fatias grandes: a classe, a gestora K e o papel no CDI. Se a Selic cair forte, a renda de quarenta por cento da carteira cai junto, como você viu na aula sete treze. Se a gestora K errar, quarenta e cinco por cento sentem. A matriz não diz que a carteira está errada. Diz onde ela está concentrada, para a Bia decidir de olhos abertos. Os limites para cada fatia são a próxima aula.

#### A2 — Contar fatores, não ativos

**TELA:** a matriz de correlações dos cinco fundos de 2025–2026 [análise]: "MXRF11 × KNCR11 +0,19 · MXRF11 × KNIP11 +0,32 · MXRF11 × HGLG11 +0,37 · KNCR11 × KNIP11 +0,50 · KNCR11 × HGLG11 −0,21 · HGLG11 × XPML11 +0,54". Duas carteiras de três fundos, pesos iguais: "só papel (MXRF11, KNCR11, KNIP11): risco 4,40% × média individual 5,75% → caiu 23%" · "papel + tijolo (KNCR11, HGLG11, XPML11): 5,70% × 7,28% → caiu 22%". Uma régua de agrupamento: "mesmo gestor + mesmo indexador = 1 fator (`07` §7)" · "mesmo devedor ou grupo = 1 fator" · "mesmo segmento de tijolo = fator parecido (juros, aula 6.4 A2)". Um rodapé: "retorno de preço, 22 meses · casos de estudo".

**NARRAÇÃO:**
Como contar fatores na prática? Duas ferramentas.
A primeira é a correlação, da aula dezessete cinco. Nos cinco fundos de dois mil e vinte e cinco e vinte e seis, as correlações foram de menos zero vírgula dois um a mais zero vírgula cinco quatro. Os pares mais parecidos: os dois fundos da mesma gestora, e os dois fundos de tijolo, de galpões e de shopping, que respondem aos mesmos juros.
Veja o efeito em duas carteiras de três fundos. Três fundos de papel: o risco da carteira ficou vinte e três por cento abaixo da média dos três. Um de papel com dois de tijolo: vinte e dois por cento abaixo. Parecido, porque nos dois grupos as correlações foram moderadas. A correlação mostra o resultado; não mostra o porquê.
Por isso, a segunda ferramenta é agrupar pela **causa**. Mesmo gestor e mesmo indexador: conte como um fator, como diz a pesquisa do curso sobre a tese da carteira. Mesmo devedor ou mesmo grupo econômico: um fator, mesmo em fundos diferentes. Mesmo segmento de tijolo: fatores parecidos, porque os juros mexem com todos.
A correlação de vinte e dois meses pode enganar: no período, um calote não aconteceu. O agrupamento pela causa enxerga o risco que ainda não apareceu nos preços.

#### A3 — Sobreposição: FoF, ETF e o mesmo devedor em vários fundos

**TELA:** três camadas de sobreposição. "**Fundo de fundos (FoF):** compra cotas de outros FIIs (aula 6.3 A2) · se você tem o FoF e os fundos que ele tem, tem os mesmos fundos duas vezes". "**Fundo de papel que compra cotas:** MXRF11 em out/2026 = CRI 73,5% · **FIIs 13,3%** · permutas 5,8% · caixa 7,3% (aula 6.12)". "**ETF de índice:** o XFIX11 copia o IFIX, que tem os maiores fundos do mercado (aula 11.7 A4; aula 6.11 A3) · ETF + os mesmos fundos comprados à parte = peso maior do que parece". "**Mesmo devedor em vários fundos:** o campo 'emissor' é a securitizadora, não quem paga (aula 8.3 A2) · conferir o devedor na tabela de CRIs de cada relatório". Uma conta [exemplo]: "você: 20% no fundo A + 10% num ETF em que A pesa 8% → exposição a A = 20 + 0,10 × 8 = 20,8%".

**NARRAÇÃO:**
A sobreposição é a concentração que não aparece na tela da corretora. Ela se esconde em três lugares.
Primeiro, nos **fundos de fundos**. Eles compram cotas de outros fundos imobiliários, como você viu na aula seis três. Se você tem o fundo de fundos e também os fundos que ele tem, está com os mesmos fundos duas vezes. E até um fundo de papel pode comprar cotas: o fundo do curso tinha treze por cento do patrimônio em cotas de outros fundos em outubro de dois mil e vinte e seis.
Segundo, nos **fundos de índice**, os ETFs. O XFIX11 copia o IFIX, que tem os maiores fundos do mercado. Se você tem o ETF e compra à parte os mesmos fundos grandes, o peso deles é maior do que parece. A conta é simples: o seu peso direto, mais o peso do ETF na sua carteira vezes o peso do fundo dentro do ETF. Vinte por cento direto, mais dez por cento de ETF vezes oito por cento, dá vinte vírgula oito.
Terceiro, no **mesmo devedor espalhado**. Fundos de papel diferentes podem ter títulos do mesmo devedor. E, como a aula oito três mostrou, o campo "emissor" dos informes é a securitizadora, não quem paga. A conferência é na tabela de títulos do relatório gerencial de cada fundo, devedor por devedor.

#### A4 — Emissor e garantia na renda fixa

**TELA:** a regra do FGC (aula 2.8 A1, A2): "até R$ 250 mil por pessoa, por instituição **ou conglomerado** · teto de R$ 1 milhão a cada 4 anos". Três carteiras de CDB e LCI [exemplo], R$ 600 mil: "A: R$ 200 mil em cada um de 3 bancos de grupos diferentes → coberto R$ 600 mil" · "B: R$ 200 mil em 3 bancos, dois do mesmo conglomerado → no grupo, R$ 400 mil e cobertura de R$ 250 mil; total coberto R$ 450 mil" · "C: R$ 300 mil no Tesouro + R$ 300 mil em 2 bancos de grupos diferentes → Tesouro: risco soberano (aula 2.8 A4); bancos cobertos". Uma nota: "taxa maior = preço de risco (aula 3.9 A4) · espalhar emissor pelo grupo econômico, não pelo nome do app". Rodapé: "regras do FGC: aula 2.8".

**NARRAÇÃO:**
Na renda fixa, a dimensão do devedor tem uma ferramenta própria: o FGC. Como a aula dois oito ensinou, ele cobre até duzentos e cinquenta mil reais por pessoa, por instituição **ou por conglomerado**, com um teto de um milhão a cada quatro anos.
Três carteiras inventadas, de seiscentos mil reais em CDBs e letras de crédito.
Na primeira, duzentos mil em cada um de três bancos de grupos diferentes: tudo coberto.
Na segunda, os mesmos três bancos, mas dois são do mesmo conglomerado. O FGC soma o que você tem no grupo: quatrocentos mil, com cobertura de duzentos e cinquenta. No total, ficam cobertos quatrocentos e cinquenta mil. Três nomes, dois devedores.
Na terceira, metade no Tesouro, que é risco do governo, o mais baixo do país, e metade em dois bancos de grupos diferentes, cobertos.
Duas lições. Espalhe pelo grupo econômico, não pelo nome do aplicativo. E lembre da aula três nove: a taxa maior de um banco é o preço do risco dele, e o FGC é uma rede de segurança, não uma desculpa para concentrar.

#### A5 — O caso de 2023, e as crenças erradas

**TELA:** a linha do tempo de 2023 de novo, agora com uma carteira inventada ao lado [exemplo]: "4 fundos de papel high yield, 25% cada, todos com CRIs do mesmo grupo → no dia, queda média ≈ (18,0 + 13,4 + 13,4 + 9,7) ÷ 4 ≈ 13,6%". Uma segunda carteira: "1 desses fundos (25%) + papel high grade de outro gestor + galpões + renda fixa" → "no dia, o calote pesa sobre 25%". Depois, quatro frases com ✗: "'muitos ativos = diversificado'", "'fundos de segmentos diferentes já me diversificam de tudo'" (26/10/2026: os 97 fundos do IFIX caíram, aula 6.11), "'um ETF ou um fundo de fundos me diversifica de tudo'", "'três bancos digitais = três riscos diferentes'".

**NARRAÇÃO:**
De volta a dois mil e vinte e três, com uma carteira inventada. Quatro fundos de papel de alto risco, vinte e cinco por cento em cada, todos com títulos ligados ao mesmo grupo. No dia, a carteira teria caído, em média, uns treze e meio por cento. Com um só desses fundos, ao lado de outros riscos diferentes, o mesmo calote pesaria sobre um quarto da carteira.
Quatro crenças erradas.
"Muitos ativos é diversificado." Quatro fundos, um devedor: foi o que se viu em dois mil e vinte e três.
"Fundos de segmentos diferentes me diversificam de tudo." Diversificam o risco de cada segmento, não o do mercado de fundos imobiliários: em vinte e seis de outubro de dois mil e vinte e seis, os noventa e sete fundos do índice caíram juntos.
"Um ETF ou um fundo de fundos me diversifica de tudo." Diversifica dentro da classe. A classe inteira continua sendo um fator.
"Três bancos digitais são três riscos diferentes." Só se forem de grupos diferentes. O FGC e o risco contam pelo conglomerado.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, a matriz da carteira. Depois, a caça à sobreposição.

#### IA1 — o básico com a IA

**TELA:** o pedido: "[anexo: minha lista de ativos com peso] Monte uma matriz com as cinco dimensões (classe, segmento, gestor, indexador, devedor ou emissor), some cada coluna em % e aponte a maior fatia de cada. Diga a fonte de cada classificação. Não recomende". Confira: "somou as colunas e chegou a 100% em cada ✓"; "classificou o fundo pelo nome ('logística' no nome) e não pela composição ✗"; "chamou de 'diversificado' porque são 10 ativos ✗".

**NARRAÇÃO:**
Dê à IA a lista com os pesos e peça a matriz nas cinco dimensões, com as somas e a fonte de cada classificação. Dois erros típicos: classificar o fundo pelo nome, e não pela composição, como a aula seis doze ensinou; e concluir "está diversificado" contando linhas.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "[anexos: a tabela de CRIs do relatório gerencial de cada fundo de papel] Liste os devedores e grupos econômicos que aparecem em mais de um fundo, com o % de cada fundo e a minha exposição total (peso do fundo × % do devedor). Separe devedor de securitizadora". Confira: "somou a exposição ao mesmo grupo nos vários fundos ✓"; "agrupou pela securitizadora ✗"; "inventou um devedor que não está nos anexos ✗".

**NARRAÇÃO:**
No aprofundamento, entregue a tabela de títulos de cada fundo e peça os devedores que se repetem, com a sua exposição total. Dois erros para pegar: agrupar pela securitizadora, que é a armadilha do emissor, e inventar um devedor que não está no documento. Confira cada um no relatório.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: pesos e tetos".

**NARRAÇÃO:**
Resumindo: diversificar de verdade é espalhar por classe, segmento, gestor, indexador e devedor, e contar fatores, não linhas; a sobreposição e o mesmo devedor escondem concentração.
Na próxima aula: quanto pôr em cada coisa, e o teto que protege a carteira de cada fatia.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Uma carteira tem seis fundos de papel: três da gestora A no CDI (15% cada) e três de gestoras diferentes no IPCA (cerca de 18% cada). Quantos fatores de gestor + indexador ela tem, e qual o maior? *(→ §2, A1, A2)*
2. Você tem 25% num fundo B e 15% num ETF em que B pesa 6%. Qual a sua exposição total a B? *(→ A3)*
3. R$ 700 mil em CDBs: R$ 250 mil no banco X, R$ 250 mil no banco Y (mesmo conglomerado de X) e R$ 200 mil no banco Z (outro grupo). Quanto o FGC cobre? *(→ A4; aula 2.8 A2)*

<details><summary>Respostas</summary>

1. Os três da gestora A no CDI contam como **um** fator (45%); os três do IPCA, de gestoras diferentes, são três fatores de gestor, mas dividem o fator "papel IPCA" (≈ 55%). O maior fator de gestor + indexador é a gestora A no CDI, com 45%. (§2, A1, A2)
2. 25% + 15% × 6% = 25% + 0,9% = **25,9%**. (A3)
3. X + Y = R$ 500 mil no mesmo conglomerado → cobertos R$ 250 mil; Z = R$ 200 mil, coberto. Total coberto: **R$ 450 mil** (abaixo do teto de R$ 1 milhão). (A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 60 min, fora do vídeo)

1. Liste os ativos de uma carteira (a sua, ou a carteira inventada da Bia) com o peso de cada um. Dados pessoais ficam fora do repositório.
2. Monte a matriz das cinco dimensões e some cada coluna (§5, A1). Classifique cada fundo pela composição do relatório, não pelo nome (aula 6.12 A2).
3. Agrupe por fator: mesmo gestor + indexador; mesmo devedor ou grupo (A2).
4. Procure a sobreposição: fundos de fundos, ETFs e devedores repetidos nas tabelas de CRIs (A3).
5. Para a renda fixa, confira o conglomerado de cada banco e quanto o FGC cobre (A4; aula 2.8 A5).
6. Escreva as três maiores fatias da carteira e o que cada uma faria se desse errado.

## Frase-resumo

> **Diversificar de verdade é espalhar por classe, segmento, gestor, indexador e devedor, e contar fatores, não linhas: quatro fundos com o mesmo devedor são um risco só.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Cinco dimensões | classe, segmento, gestor, indexador e devedor (ou emissor): onde olhar a concentração da carteira |
| Fator | uma fonte de risco que move vários ativos juntos (mesmo gestor e indexador, mesmo devedor, mesmo segmento) |
| Matriz da carteira | tabela ativo × dimensão, com a soma de cada coluna em % |
| Sobreposição | o mesmo ativo ou devedor por mais de um caminho (fundo de fundos, ETF, fundos de papel diferentes) |
| Exposição total | peso direto + peso do veículo × peso do ativo dentro dele |
| Conglomerado (no FGC) | o grupo de instituições somado para o limite de R$ 250 mil por pessoa |
