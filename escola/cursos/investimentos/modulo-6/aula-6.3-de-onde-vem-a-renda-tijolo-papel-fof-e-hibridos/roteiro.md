# Aula 6.3 — De onde vem a renda: tijolo, papel, FoF e híbridos

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 6 · FII I: o que é |
| Duração-alvo | ~8,4 min de narração (≈ 1.463 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno classifica um FII pela **origem da renda**: tijolo (aluguel de imóveis), papel (juros de títulos de dívida imobiliária, principalmente CRI), FoF (rendimentos de cotas de outros FIIs e lucro ao vendê-las), híbrido (mistura) e desenvolvimento (venda ou aluguel futuros de imóveis em obra); explica o que é um CRI e o que é vacância; diz o que pode dar errado em cada tipo; aplica a regra de bolso "mais da metade" a uma composição de carteira e calcula o custo da taxa sobre taxa de um FoF; e refuta "papel não tem risco" e "FoF é mais seguro e não tem custo extra". |
| Pré-requisito | Aula 6.1 (o que é um FII, → aula 6.1 §2, A1) e aula 3.1 (renda fixa é emprestar, → aula 3.1 §2, A2); usa a taxa sobre taxa (→ aula 5.3 A4), o risco de crédito (→ aula 2.6 A2) e a vacância como mês vago (→ aula 6.2 A2) |
| Fontes (internas, não narradas) | Caderno `project-history/investimentos/arquivo/caderno-2026-12-15/M6-fii-o-que-e.md` §2 (GRADE: "§2 Tipos de FII → 6.3"): tabela dos cinco tipos, CRI, vacância, caso MXRF11, crença do FoF; banco do caderno Q5, Q6, Q7, Q29 · `project-history/plans/escola-investimentos/02-metodo-de-analise-fii.md` §5 (papel: indexador, spread, high grade × high yield; "FoF: parte da renda é ganho de capital com venda de cotas (menos recorrente) + taxa em dobro. Híbrido: ler o resultado por estratégia") e §6 (MXRF11: "fundo de papel (CRI) com mandato híbrido"; meta ~80% em CRI e até 20% em permutas financeiras; por indexador IPCA+/INCC+ 72,75%, CDI+ 12,88%) · **MXRF11, Relatório Gerencial de outubro/2026**, Fundos.NET, https://fnet.bmfbovespa.com.br/fnet/publico/exibirDocumento?id=1399950&cvm=true (lido 2026-12-15): alocação "CRI 73,5% · FIIs 13,3% · Permutas Financeiras 5,8% · Caixa 7,3%"; "A estratégia do Fundo busca alocar cerca de 80% do patrimônio líquido em CRIs… Até 20% do patrimônio líquido pode ser alocado em Permutas Financeiras" · **CVM, Dados Abertos, informe mensal FII 2026**, https://dados.cvm.gov.br/dados/FII/DOC/INF_MENSAL/DADOS/inf_mensal_fii_2026.zip (arquivo de 12/12/2026, lido 2026-12-15), tabela `ativo_passivo`, referência out/2026, versão mais nova; grupos somados por nós a partir das linhas do informe (imóveis = direitos sobre imóveis + ações de sociedades com atividade de FII; CRI = CRI/CRA; cotas de FII; liquidez = necessidades de liquidez): HGLG11 imóveis 94,7%, cotas de FII 1,4%, CRI 0,1%, liquidez 3,8%; KNCR11 CRI 74,4%, cotas de FII 13,3%, liquidez 12,3%; KFOF11 cotas de FII 88,2%, CRI 4,5%, outros 3,7%, liquidez 3,6% · a regra "mais da metade" é **[análise]** (convenção do caderno, §6; a classificação oficial é a que o fundo declara, aula 6.12) · "o que pode dar errado" por tipo e o agrupamento das linhas do informe: **[análise]** · números do FoF da parte A2: **[exemplo]** |
| Caso real | A carteira de um fundo real por dentro: o MXRF11, no relatório de outubro de 2026, tinha 73,5% em CRIs, 13,3% em cotas de outros FIIs, 5,8% em permutas financeiras (participação em obras de incorporação) e 7,3% em caixa: papel, com um pedaço híbrido. Na parte A4, três fundos reais classificados pelo informe mensal da CVM de out/2026: HGLG11 (tijolo), KNCR11 (papel) e KFOF11 (FoF). Casos de estudo, não recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, reescrita do caderno M6 §2 no formato módulo → aulas (tabela dos tipos, CRI, vacância, MXRF11, crença do FoF). Banco do caderno: Q5 → P1, Q6 → P6, Q7 → P7, Q29 → P10. Caso novo: composição de HGLG11, KNCR11 e KFOF11 no informe mensal da CVM. O passo a passo para achar a composição nos documentos é da aula 6.12; aqui o aluno recebe a composição pronta. Decisões aplicadas por recomendação (dono avalia): D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** dois extratos de rendimento iguais, "R$ 0,90 por cota", lado a lado. Atrás de um, um galpão; atrás do outro, uma pilha de contratos de empréstimo. Pergunta: "mesmo rendimento, mesma coisa?".

**NARRAÇÃO:**
Dois fundos imobiliários pagam o mesmo rendimento por cota. Um é dono de galpões. O outro nunca teve um tijolo: empresta dinheiro a quem constrói. Os dois se chamam fundo imobiliário, mas o dinheiro vem de lugares diferentes, e o que pode dar errado também. Esta aula ensina a perguntar: de onde vem a renda?

### 2. O conceito: cinco origens de renda (≈ 2 min 5 s)

**TELA:** uma tabela de quatro colunas que se preenche linha a linha: "Tipo · O fundo é dono de… · A renda vem de… · O que pode dar errado [análise]". "Tijolo · imóveis prontos (galpões, escritórios, shoppings, lojas) · aluguel · imóvel vazio, inquilino que não paga, aluguel renegociado para baixo". "Papel · títulos de dívida imobiliária, principalmente CRI · juros dos devedores · calote; juros e inflação mudando a renda". "FoF · cotas de outros FIIs · rendimentos desses fundos e lucro ao vender cotas · taxa sobre taxa; renda que não se repete". "Híbrido · uma mistura · aluguel e juros · difícil de analisar: cada parte pede um olhar". "Desenvolvimento · imóveis em obra · venda ou aluguel no futuro · obra atrasar, custo estourar, não vender".

**NARRAÇÃO:**
Todo fundo imobiliário se encaixa numa destas cinco origens de renda.
O de **tijolo** é dono de imóveis prontos, como galpões, andares de escritório, partes de shopping, lojas. A renda é o **aluguel**. O que pode dar errado: o imóvel ficar vazio, o inquilino não pagar, ou o aluguel ser renegociado para baixo.
O de **papel** não tem imóvel. Tem títulos de dívida ligados a imóveis, principalmente um chamado **CRI**. A renda são os **juros** que os devedores pagam. O que pode dar errado: o devedor não pagar, o calote; e, como os juros desses títulos costumam seguir a inflação ou o CDI, a renda sobe e desce com eles.
O **FoF**, sigla em inglês para fundo de fundos, compra **cotas de outros fundos imobiliários**. A renda vem dos rendimentos desses fundos e do lucro quando vende cotas mais caro do que comprou.
O **híbrido** mistura os anteriores, em geral aluguel e juros. E o de **desenvolvimento** constrói: a renda vem no futuro, quando vender ou alugar o que está em obra.
O nome muda pouco no extrato. Muda muito no risco.

### 3. Exemplo real: um fundo de papel por dentro (≈ 1 min 25 s)

**TELA:** um gráfico de pizza, "MXRF11 · relatório gerencial de outubro de 2026": "CRI 73,5%" (grande, azul), "cotas de FIIs 13,3%", "permutas financeiras 5,8%", "caixa 7,3%". Uma etiqueta sobre o azul: "mais da metade → papel". Outra sobre as fatias menores: "o pedaço híbrido". Embaixo: "a estratégia declarada: cerca de 80% em CRIs; até 20% em permutas". Rodapé: "Fundos.NET, relatório gerencial out/2026 · caso de estudo, não recomendação".

**NARRAÇÃO:**
O MXRF onze, que você já conhece, publica todo mês um relatório gerencial com a carteira. No de outubro de 2026, setenta e três e meio por cento estavam em CRIs, treze vírgula três em cotas de outros fundos imobiliários, cinco vírgula oito em **permutas**, que são participações em obras de incorporação, e sete vírgula três em caixa.
Mais da metade em CRIs: é um fundo de **papel**. A maior parte da renda vem dos juros desses títulos.
Mas ele também tem cotas de outros fundos e participações em obras, que não são CRI. Por isso se diz "papel, com um pedaço híbrido". O próprio relatório declara a estratégia: cerca de oitenta por cento em CRIs, e até vinte por cento nas permutas.
Repare: o nome do fundo, Maxi Renda, não diz nada disso. Só a carteira diz.

### 4. O que você abre mão (≈ 35 s)

**TELA:** cinco cartões curtos, um por tipo. "Tijolo: renda que acompanha os aluguéis · mas depende de inquilino". "Papel: juros contratados · mas dependem de quem deve". "FoF: muitos fundos numa cota · mas duas camadas de taxa". "Híbrido: renda de mais de uma fonte · mas é mais difícil de entender". "Desenvolvimento: ganho possível maior · mas renda só no futuro".

**NARRAÇÃO:**
Cada tipo troca uma coisa por outra. O tijolo dá renda de aluguel, mas depende de inquilinos. O papel dá juros contratados, mas depende de quem deve. O FoF põe muitos fundos numa cota, mas cobra duas vezes. O híbrido espalha a renda, e cobra em clareza. E o de desenvolvimento pode ganhar mais, mas a renda é promessa até a obra acabar.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "antes de olhar o rendimento, escreva numa linha: de onde vem este dinheiro?".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: antes de olhar quanto um fundo paga, escreva numa linha de onde vem o dinheiro. Aluguel de quem, juros de quem, ou venda de quê. Se você não consegue escrever essa linha, ainda não entendeu o fundo.

### 6. Aprofundando (≈ 3 min 55 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · tijolo e papel por dentro", "A2 · o FoF e a taxa sobre taxa", "A3 · híbrido e desenvolvimento", "A4 · classificar pela composição", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico. Agora, cinco partes: tijolo e papel por dentro, o FoF e a conta da taxa sobre taxa, híbrido e desenvolvimento, como classificar pela composição da carteira, e as crenças erradas.

#### A1 — Tijolo e papel por dentro

**TELA:** à esquerda, um galpão dividido em módulos: três ocupados, um apagado com a etiqueta "vago: não paga aluguel = **vacância**". À direita, a vida de um CRI: "incorporadora precisa de dinheiro" → "securitizadora transforma os recebíveis em título: o **CRI**" → "o fundo compra o CRI" → "a incorporadora paga juros e devolve o dinheiro". Uma etiqueta no CRI: "é renda fixa para o fundo (aula 3.1): indexador, prazo, devedor". Outra: "devedor não paga = calote (risco de crédito, aula 2.6)".

**NARRAÇÃO:**
No **tijolo**, a renda é o aluguel de cada espaço ocupado. O espaço sem inquilino não paga nada: é a **vacância**. Um galpão com um quarto vazio rende, por um tempo, uns três quartos do que poderia. O módulo sete ensina a medir isso.
No **papel**, a peça central é o **CRI**, certificado de recebíveis imobiliários. Pense numa incorporadora, ou numa empresa que aluga imóveis, que precisa de dinheiro. Uma empresa chamada securitizadora junta os valores que ela tem a receber e transforma isso num título, o CRI. O fundo compra o título e, em troca, recebe juros, como você viu na aula de renda fixa: é emprestar dinheiro.
Para o fundo, o CRI é renda fixa: tem prazo, devedor e um **indexador**, quase sempre a inflação mais uma taxa, ou o CDI mais uma taxa. Por isso a renda de um fundo de papel sobe e desce com a inflação e os juros.
E tem o risco de qualquer empréstimo: o **calote**, o risco de crédito da aula de tipos de risco.

#### A2 — O FoF e a taxa sobre taxa

**TELA:** dois andares, marcado "[exemplo]". "Andar de cima: o FoF cobra 0,8% ao ano do patrimônio dele". "Andar de baixo: os fundos que ele compra cobram, em média, 1,0% ao ano, por dentro". "Custo total ≈ 0,8% + 1,0% = 1,8% ao ano sobre o dinheiro aplicado". Ao lado, a renda do FoF em duas cores: "rendimentos dos fundos (se repete)" e "lucro na venda de cotas (não se repete todo mês)". Rodapé: "taxa sobre taxa: aula 5.3".

**NARRAÇÃO:**
O FoF tem duas camadas de custo, a taxa sobre taxa da aula de taxas.
Números de exemplo. O FoF cobra zero vírgula oito por cento ao ano sobre o patrimônio dele. Os fundos que ele compra também cobram as próprias taxas, por dentro, digamos um por cento ao ano em média. O seu dinheiro paga as duas: perto de um vírgula oito por cento ao ano.
A conta é aproximada, mas a ideia é exata: num FoF, o custo que importa é a soma das camadas, não só a taxa que aparece no regulamento dele.
O outro ponto é a renda. Parte dela são os rendimentos dos fundos que ele tem, que se repetem. Outra parte é o lucro quando ele vende cotas mais caras do que comprou. Esse lucro depende do mercado e não se repete todo mês. Um FoF que pagou bem por causa de vendas com lucro pode pagar menos quando não houver o que vender.

#### A3 — Híbrido e desenvolvimento

**TELA:** um fundo híbrido aberto em duas gavetas: "gaveta aluguel: olhe vacância e inquilinos" e "gaveta juros: olhe devedores e indexadores". Uma nota: "MXRF11: CRIs + permutas financeiras (participação em obras) + cotas de FIIs". Depois, uma linha do tempo de desenvolvimento: "terreno → obra → venda ou aluguel", com três riscos sobre a obra: "atraso", "custo estourado", "não vender".

**NARRAÇÃO:**
O **híbrido** pede a análise de cada pedaço, como se fossem fundos diferentes debaixo do mesmo nome. Na parte de aluguel, você olha imóveis e inquilinos; na parte de juros, devedores e indexadores. É o tipo mais difícil para quem começa.
As **permutas** do exemplo são um caso de mistura: em vez de emprestar, o fundo participa do resultado de uma obra de incorporação. A renda depende de a obra andar e de as unidades serem vendidas.
O fundo de **desenvolvimento** leva isso ao extremo: compra terreno, constrói, e só depois vende ou aluga. Enquanto a obra não termina, a renda é uma promessa. O que pode dar errado é o que dá errado em qualquer obra: atrasar, custar mais do que o previsto, ou não achar comprador nem inquilino.

#### A4 — Classificar pela composição

**TELA:** a regra de bolso, marcada "[análise]": "mais da metade em imóveis = tijolo · mais da metade em CRIs = papel · mais da metade em cotas de FIIs = FoF · partes grandes de mais de um tipo = híbrido · imóveis em obra como foco = desenvolvimento · caixa não define o tipo". Depois, três barras empilhadas de fundos reais, informe mensal da CVM de out/2026: "HGLG11 · imóveis 94,7% · cotas de FII 1,4% · liquidez 3,8% → tijolo". "KNCR11 · CRI 74,4% · cotas de FII 13,3% · liquidez 12,3% → papel". "KFOF11 · cotas de FII 88,2% · CRI 4,5% · outros e liquidez 7,3% → FoF". Rodapé: "grupos somados por nós a partir das linhas do informe · casos de estudo, não recomendação · onde achar a composição: aula 6.12".

**NARRAÇÃO:**
Com a composição da carteira na mão, uma regra de bolso classifica o fundo. É uma convenção nossa para começar, não uma regra oficial.
Mais da metade em imóveis, tijolo. Mais da metade em CRIs, papel. Mais da metade em cotas de outros fundos, FoF. Duas partes grandes, nenhuma passando da metade, híbrido. E imóveis em obra como foco, desenvolvimento. O caixa não define o tipo: é dinheiro esperando aplicação.
Três fundos reais, pelo informe que mandaram à CVM sobre outubro de 2026. O HGLG onze tinha quase noventa e cinco por cento em imóveis: tijolo. O KNCR onze, setenta e quatro por cento em CRIs: papel. O KFOF onze, oitenta e oito por cento em cotas de outros fundos: FoF.
Onde achar essa composição, e como conferir com o tipo que o próprio fundo declara, é a última aula do módulo. Aqui, o importante é ler os números e dizer de onde vem a renda.

#### A5 — As crenças erradas

**TELA:** quatro frases que ganham ✗. "'Papel não tem risco, porque é dívida' → dívida pode não ser paga". "'FoF é mais diversificado, então é mais seguro e não tem custo extra' → duas camadas de taxa e renda de vendas que não se repete". "'O nome do fundo diz o tipo' → Maxi Renda é papel; o nome não diz". "'O maior número da tabela decide o tipo' → com duas partes grandes, é híbrido".

**NARRAÇÃO:**
Quatro crenças erradas.
"Fundo de papel não tem risco, porque é dívida." Dívida pode não ser paga. O fundo de papel troca o risco do inquilino pelo risco do devedor.
"FoF é mais diversificado, então é mais seguro e não tem custo extra." É diversificado, mas paga duas camadas de taxa, e parte da renda vem de vender cotas com lucro, o que não se repete todo mês.
"O nome do fundo diz o tipo." Muitas vezes não diz. Abra a carteira.
"O maior número da tabela decide." Se um fundo tem quarenta e cinco por cento em imóveis e quarenta e dois em CRIs, nenhuma parte passa da metade e as duas são grandes: é híbrido, não tijolo.

### 7. Com a IA (≈ 1 min 25 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: os tipos. Depois, o aprofundamento: classificar uma carteira e somar as taxas.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Explique os tipos de fundo imobiliário pela origem da renda: tijolo, papel, FoF, híbrido e desenvolvimento. Para cada um, diga o que pode dar errado." A resposta aparece. Marcas: "cinco tipos com a origem da renda ✓"; "'fundos de papel são renda fixa e não oscilam' ✗"; "'FoF reduz custos' ✗". Lista "confira": "1 · cada tipo com a fonte da renda"; "2 · um risco para cada um"; "3 · papel tem risco de crédito; FoF tem taxa sobre taxa".

**NARRAÇÃO:**
Peça os tipos, cada um com o que pode dar errado.
Confira três pontos. Cada tipo tem de vir com a fonte da renda. Cada um tem de ter pelo menos um risco. E desconfie de duas frases que aparecem muito: "fundo de papel é renda fixa", e "fundo de fundos reduz custos". As duas estão erradas.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Classifique este fundo pela composição e diga de onde vem a renda: imóveis 38%, CRIs 47%, cotas de FIIs 6%, caixa 9%." Confira: "híbrido (duas partes grandes, nenhuma > 50%) ✓"; "'papel, porque CRI é o maior' ✗"; "classificou pelo nome ✗". "2 · Um FoF cobra 0,7% a.a.; os fundos que ele tem cobram 0,9% a.a. em média. Quanto pago no total?" Confira: "≈ 1,6% a.a. ✓; '0,7%' ✗".

**NARRAÇÃO:**
Dois pedidos do aprofundamento.
Primeiro, dê à IA uma composição em que nenhuma parte passa da metade e peça a classificação. Confira se ela não escolheu o tipo pelo maior número. E se ela tentar classificar pelo nome do fundo, recuse.
Segundo, a conta da taxa sobre taxa. A IA tende a responder só a taxa do próprio FoF. O custo é a soma das camadas.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, o mapa do módulo 6, com "6.3" aceso e "6.4 os segmentos de tijolo" piscando.

**NARRAÇÃO:**
Resumindo: todo fundo imobiliário se classifica pela origem da renda: tijolo vive de aluguel, papel de juros de CRIs, FoF de outros fundos, o híbrido mistura e o de desenvolvimento espera a obra; cada origem tem o seu risco, e o nome do fundo não diz qual é.
Na próxima aula, o tijolo por dentro: galpão, escritório, shopping e loja de rua vivem de coisas diferentes.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Um fundo tem 61% em cotas de outros FIIs, 25% em CRIs e 14% em caixa. Que tipo é, de onde vem a renda e que custo extra você deve procurar? *(→ A4, A2)*
2. Dois fundos pagam o mesmo rendimento: um de galpões, outro de CRIs de incorporadoras. Que notícia afetaria cada um primeiro? *(→ §2, A1)*
3. Um FoF pagou rendimento alto no último semestre porque vendeu cotas com lucro. O que você espera dos próximos meses, e por quê? *(→ A2)*

<details><summary>Respostas</summary>

1. FoF (mais da metade em cotas de outros FIIs); a renda vem dos rendimentos desses fundos e do lucro ao vender cotas; procure a taxa sobre taxa, a do FoF e as dos fundos de dentro. (A4, A2)
2. Galpões: inquilino saindo, imóvel vazio, aluguel renegociado. CRIs de incorporadoras: devedor atrasando pagamento (calote), mudança da inflação ou do CDI que indexam os juros. (§2, A1)
3. Que o rendimento pode cair: lucro na venda de cotas depende do mercado e não se repete todo mês. (A2)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 15 min, fora do vídeo)

Use as composições abaixo, tiradas do informe mensal da CVM de outubro de 2026 (casos de estudo, não recomendação). Achar a composição de outros fundos nos documentos é o exercício da aula 6.12.

| Fundo | Imóveis | CRIs | Cotas de FIIs | Liquidez e outros |
|---|---:|---:|---:|---:|
| HGLG11 | 94,7% | 0,1% | 1,4% | 3,8% |
| KNCR11 | 0% | 74,4% | 13,3% | 12,3% |
| KFOF11 | 0% | 4,5% | 88,2% | 7,3% |

1. Classifique cada um pela regra da parte A4 e escreva, numa linha, de onde vem a renda (§2).
2. Para cada um, escreva o principal risco do tipo (§2, A1, A2).
3. No KFOF11, explique o que você precisaria somar para saber o custo total de taxas (A2).

## Frase-resumo

> **Todo fundo imobiliário se classifica pela origem da renda: tijolo vive de aluguel, papel de juros de CRIs, FoF de outros fundos, o híbrido mistura e o de desenvolvimento espera a obra; cada origem tem o seu risco, e o nome do fundo não diz qual é.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| FII de tijolo | fundo dono de imóveis prontos; renda de aluguel |
| FII de papel | fundo de títulos de dívida imobiliária; renda de juros |
| CRI | certificado de recebíveis imobiliários: empréstimo do setor imobiliário transformado em título |
| Securitizadora | empresa que transforma valores a receber em títulos como o CRI |
| Indexador | o índice que corrige os juros de um título (inflação, CDI) |
| FoF (fundo de fundos) | fundo que compra cotas de outros FIIs |
| Taxa sobre taxa | no FoF, a taxa dele somada às taxas dos fundos que ele compra |
| Híbrido | fundo que mistura imóveis, papéis e outros |
| Permuta financeira | participação do fundo no resultado de uma obra de incorporação |
| Desenvolvimento | fundo que constrói para vender ou alugar depois |
| Vacância | parte do imóvel sem inquilino, que não paga aluguel |
| Composição da carteira | quanto do fundo está em cada tipo de ativo |
