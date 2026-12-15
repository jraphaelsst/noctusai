# Aula 6.12 — Onde achar os dados e como classificar um fundo

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 6 · FII I: o que é |
| Duração-alvo | ~9,6 min de narração (≈ 1.675 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno acha no Fundos.NET os cinco documentos de um FII e sabe a pergunta que cada um responde (relatório gerencial: composição da carteira e de onde vem a renda; informe mensal: patrimônio, cotas, número de cotistas, segmento declarado, tipo de gestão; informe trimestral: imóveis, vacância, contratos; aviso de rendimentos: rendimento × amortização e datas; regulamento: política de investimento, taxas, emissões), classifica um fundo que nunca viu (tijolo, papel, FoF, híbrido, desenvolvimento) pela composição da carteira, confere com o que o fundo declara (classificação ANBIMA no relatório, segmento no informe mensal) e com a política do regulamento, e sabe o que fazer quando eles divergem. Faz o exercício do módulo: classificar 10 FIIs reais. |
| Pré-requisito | Aulas 6.4 (segmentos de tijolo) e 5.7 (CNPJ, Fundos.NET, data de referência e versão, → aula 5.7 A3, A4, A5); usa os tipos de FII (aula 6.3), o aviso de rendimentos (→ aula 6.7 A1), as condições da isenção (aula 6.9) e os prazos dos informes (→ aula 5.5 A3) |
| Fontes (internas, não narradas) | Caderno `M6-fii-o-que-e.md` §6 (Fundos.NET para FII: relatório gerencial com composição, lista de imóveis, inquilinos ou CRIs; informe mensal com cotistas; trimestral com imóveis, vacância e contratos; aviso de rendimentos e amortizações; regulamento; regra "mais da metade" [análise]; passo a passo em 6 etapas; crença "site de ranking basta"), Exercício (10 FIIs), banco Q22, Q23, Q25 (o M5 deixou as três para esta aula) · `03-fontes-de-dados.md` §1 (informe mensal: `geral` com segmento, mandato, administrador; `complemento` com cotistas; trimestral com imóveis, vacância, inadimplência, vencimento dos contratos, indexadores) e §2 (categorias do Fundos.NET; aviso estruturado) · `02-metodo-de-analise-fii.md` §2 (classificação ANBIMA: mandato × gestão × segmento, https://www.anbima.com.br/pt_br/noticias/fundos-imobiliarios-ganham-classificacao-inedita-no-mercado.htm, lido pela pesquisa em 2026-12-15) e §6 (MXRF11: "FII TVM Gestão Ativa – TVM", papel com mandato híbrido) · **Fundos.NET, lista pública de documentos do MXRF11** (consulta de 2026-12-15, https://fnet.bmfbovespa.com.br/fnet/publico/abrirGerenciadorDocumentosCVM): categorias e tipos com os nomes exatos "Relatórios › Relatório Gerencial", "Informes Periódicos › Informe Mensal Estruturado / Informe Trimestral Estruturado / Informe Anual Estruturado / Demonstrações Financeiras", "Aviso aos Cotistas - Estruturado › Rendimentos e Amortizações", "Regulamento", "Assembleia › AGO / AGE", "Fato Relevante", "Oferta Pública de Distribuição de Cotas"; relatório gerencial de out/2026 (ref. 30/10/2026) entregue em 02/12/2026, versão 1, id 1399950; informe mensal de out/2026 com versão 1 (13/11/2026) e versão 2 (17/11/2026) · **Relatório Gerencial MXRF11, outubro/2026**, https://fnet.bmfbovespa.com.br/fnet/publico/exibirDocumento?id=1399950&cvm=true (lido 2026-12-15): p. 2 "Categoria ANBIMA – Foco de Atuação: FII TVM Gestão Ativa – TVM", objetivo (CRI, debênture, LCI, LH, cotas de FIIs e ativos imobiliários); p. 8 "Composição do Portfolio": CRI 73,5%, FIIs 13,3%, Permutas Financeiras 5,8%, Caixa 7,3% · **CVM, Dados Abertos, informe mensal FII 2026**, https://dados.cvm.gov.br/dados/FII/DOC/INF_MENSAL/DADOS/inf_mensal_fii_2026.zip (lido 2026-12-15): MXRF11 (CNPJ 97.521.225/0001-25), ref. 10/2026, versão 2, entregue 17/11/2026: Segmento_Atuacao "Logística", Tipo_Gestao "Ativa", 1.617.116 cotistas (1.616.136 pessoas físicas); campo "Mandato" em branco para todos os 1.378 informes de set/2026; segmentos declarados em set/2026: Multicategoria 662, Outros 347, Logística 101, Residencial 86, Escritórios 73, Shoppings 67, Hospital 17, Varejo 13, Hotel 10, Educacional 2; Kinea Rendimentos Imobiliários e Kinea Índices de Preços (fundos de CRI) declaram "Multicategoria" · por que o MXRF11 declara "Logística": **[não verificado]** (a aula trata como divergência a anotar, não como explicação) · regra "mais da metade" e "híbrido quando há duas partes grandes": **[análise]**, convenção nossa |
| Caso real | Classificar o MXRF11 de verdade, como exercício guiado: no Fundos.NET, o relatório gerencial de outubro de 2026 mostra 73,5% em CRIs → papel, com um pedaço híbrido (cotas de FIIs e permutas); a categoria ANBIMA impressa no mesmo relatório é "FII TVM Gestão Ativa – TVM", que confirma; e o informe mensal do mesmo mês, nos dados abertos da CVM, declara o segmento "Logística", que **não** confirma: uma divergência real que o aluno aprende a anotar e resolver pela composição e pela política do regulamento. Caso de estudo, não recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Traz do caderno M6 o §6 (a parte de FII; a parte geral do Fundos.NET já está na aula 5.7), o exercício do módulo (classificar 10 FIIs) e as Q22, Q23 e Q25. Correções em relação ao caderno, a partir dos dados abertos da CVM: o informe mensal traz o segmento declarado, mas o campo "mandato" vem em branco em 2026; o mandato se lê na política do regulamento e na categoria ANBIMA do relatório; e o segmento declarado pode divergir da composição (caso MXRF11). Achado para o módulo 5 (não editado aqui): os nomes de categoria do Fundos.NET que a aula 5.7 marcou [não verificado] foram lidos na lista real do MXRF11. Formato novo do roteiro (dono, 2026-12-15). Decisões aplicadas por recomendação (dono avalia): D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** três fichas do mesmo fundo, de três fontes. "Site de ranking: papel". "Informe mensal (CVM): segmento Logística". "Relatório do gestor: FII TVM Gestão Ativa". Pergunta: "qual é o tipo dele?".

**NARRAÇÃO:**
Um fundo de verdade, três fontes, três respostas. Um site diz papel. O informe que o fundo manda à CVM diz logística. O relatório do gestor diz outra coisa. Quem está certo? Esta aula, a última do módulo, ensina a abrir os documentos de um fundo imobiliário e a classificá-lo você mesmo, pelo que ele tem dentro.

### 2. O conceito: cinco documentos, uma pergunta cada (≈ 1 min 55 s)

**TELA:** cinco pastas, cada uma com a pergunta que responde. "Relatório gerencial (mensal, do gestor): o que o fundo tem e de onde vem a renda?". "Informe mensal (CVM): quanto vale, quantas cotas, quantos cotistas, que segmento declara?". "Informe trimestral (CVM): que imóveis, quanta vacância, que contratos?". "Aviso de rendimentos: quanto paga, quando, e quanto é amortização?". "Regulamento: o que o fundo pode comprar, e quanto custa?". Embaixo, a regra da classificação: "classifique pela composição da carteira · confira com o que o fundo declara".

**NARRAÇÃO:**
No módulo cinco você aprendeu a achar qualquer fundo pelo CNPJ no Fundos.NET. Agora, os documentos de um fundo imobiliário, e a pergunta que cada um responde.
O **relatório gerencial** é o mensal do gestor. Ele mostra a **composição da carteira**: quanto está em imóveis, em CRIs, em cotas de outros fundos e em caixa. É ali que se vê de onde vem a renda.
O **informe mensal** é o formulário padrão da CVM: patrimônio, número de cotas, **número de cotistas** e o **segmento** que o fundo declara.
O **informe trimestral** traz os imóveis, a vacância e os prazos dos contratos.
O **aviso de rendimentos** traz o valor por cota, as datas e a separação entre rendimento e amortização, como você viu na aula sete do módulo.
E o **regulamento** diz o que o fundo pode comprar, as taxas e as regras das emissões.
Para classificar um fundo, a regra é: primeiro, a **composição** do relatório gerencial, que mostra o que ele tem; depois, a **conferência** com o que ele declara. O que o fundo tem pesa mais do que o rótulo.

### 3. Exemplo real: classificando um fundo de verdade (≈ 1 min 30 s)

**TELA:** o relatório gerencial de outubro de 2026 do MXRF11, página 8, "Composição do Portfolio": barras "CRI 73,5% · FIIs 13,3% · Permutas Financeiras 5,8% · Caixa 7,3%". Uma etiqueta: "mais da metade em CRIs → papel; FIIs e permutas → pedaço híbrido". Página 2 do mesmo relatório: "Categoria ANBIMA: FII TVM Gestão Ativa – TVM" ✓. Depois, o informe mensal do mesmo mês, nos dados abertos da CVM: "segmento de atuação: Logística · tipo de gestão: Ativa · cotistas: 1.617.116 · versão 2, entregue em 17/11/2026" com um ponto de interrogação ao lado de "Logística". Rodapé: "Fundos.NET; CVM, Dados Abertos (lidos em 15/12/2026) · caso de estudo, não recomendação".

**NARRAÇÃO:**
Vamos classificar o fundo que acompanhou o curso, o MXRF onze, com os documentos de outubro de 2026.
No relatório gerencial, a página da composição mostra setenta e três e meio por cento em CRIs, os títulos de dívida imobiliária que você conheceu na aula dos tipos de fundo. Treze vírgula três em cotas de outros fundos, cinco vírgula oito em permutas, que são participações em obras, e o resto em caixa. Mais da metade em CRIs: é um fundo de **papel**, com um pedaço **híbrido**.
No mesmo relatório, logo no começo, está a categoria da ANBIMA, a associação do mercado que padroniza essas classificações: "FII TVM, gestão ativa". TVM quer dizer títulos e valores mobiliários, ou seja, papel. Confirma.
Agora o informe mensal do mesmo mês. Número de cotistas: um milhão, seiscentos e dezessete mil. Gestão ativa. E o segmento declarado: **logística**. Não confirma. Um fundo com três quartos em títulos de dívida não é um fundo de galpões.
Quem está certo? A composição. O campo do informe é uma declaração; a carteira é o fato. Diante de uma divergência assim, você anota, confere a política no regulamento e classifica pelo que o fundo tem.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado: "classificação feita por você, nos documentos oficiais, com data". Do outro: "abrir dois ou três PDFs por fundo", "aprender onde fica cada tabela", "lidar com divergências". Etiqueta: "ranking: rápido, mas copia o rótulo".

**NARRAÇÃO:**
Classificar pelos documentos dá trabalho: dois ou três arquivos por fundo, tabelas que mudam de lugar de um gestor para outro, e divergências como a que você acabou de ver. Em troca, você sabe de onde vem a renda do fundo, com a data do documento, e não depende de um rótulo copiado.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "numa ficha por fundo, anote: CNPJ · data do relatório · composição · tipo · segmento declarado · divergências · de onde vem a renda".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: mantenha uma ficha curta para cada fundo que você estuda, com o CNPJ, a data do relatório, a composição, o tipo que você deu e as divergências que achou. Na próxima vez, você compara o novo relatório com a ficha e vê o que mudou.

### 6. Aprofundando (≈ 5 min 10 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · os documentos do FII no Fundos.NET", "A2 · a composição e a regra da classificação", "A3 · conferir: ANBIMA, informe mensal e regulamento", "A4 · o passo a passo, de ponta a ponta", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: cinco documentos, e a classificação pela composição, conferida com o que o fundo declara. Agora, cinco partes: onde cada documento está no Fundos.NET, a regra da classificação, as conferências, o passo a passo completo e as crenças erradas.

#### A1 — Os documentos do FII no Fundos.NET

**TELA:** a lista de documentos de um FII no Fundos.NET, com os nomes como aparecem na tela (lidos em 15/12/2026). "Relatórios › Relatório Gerencial". "Informes Periódicos › Informe Mensal Estruturado · Informe Trimestral Estruturado · Informe Anual Estruturado · Demonstrações Financeiras". "Aviso aos Cotistas - Estruturado › Rendimentos e Amortizações". "Regulamento". "Assembleia › AGO · AGE". "Fato Relevante". "Oferta Pública de Distribuição de Cotas". Duas linhas destacadas do caso: "Relatório Gerencial · ref. 30/10/2026 · entrega 02/12/2026 · v1" e "Informe Mensal Estruturado · ref. 10/2026 · v1 13/11 · v2 17/11 ← use a v2".

**NARRAÇÃO:**
Com o CNPJ do fundo e o tipo "Fundo Imobiliário" no Fundos.NET, como você aprendeu no módulo cinco, a coluna de categoria mostra estes nomes.
Em "Relatórios", o **Relatório Gerencial**. Em "Informes Periódicos", o **Informe Mensal Estruturado**, o **Trimestral**, o **Anual** e as demonstrações financeiras auditadas. Em "Aviso aos Cotistas, Estruturado", os avisos de **Rendimentos e Amortizações**. Depois, o **Regulamento**, as **assembleias**, os **fatos relevantes** e os documentos de **ofertas** de cotas novas.
Duas lembranças do módulo cinco. O mês do dado é a data de referência: o relatório de outubro saiu em dezembro. E, se houver duas versões, vale a maior: o informe mensal de outubro do caso teve uma versão um e uma versão dois, quatro dias depois.
Um aviso: o relatório gerencial não tem formato padrão. Cada gestor monta o seu. A composição pode estar num gráfico de pizza, numa tabela ou num texto. Procure palavras como "composição", "alocação" ou "carteira".

#### A2 — A composição e a regra da classificação

**TELA:** a regra, em cinco linhas, marcada "[análise] convenção do curso". "Mais da metade em imóveis → tijolo". "Mais da metade em CRIs (e outros títulos imobiliários) → papel". "Mais da metade em cotas de outros FIIs → FoF". "Duas partes grandes, nenhuma passando da metade → híbrido". "Imóveis em obra como foco → desenvolvimento". Três fundos [exemplo]: "imóveis 82% · CRIs 3% · FIIs 6% · caixa 9% → tijolo"; "imóveis 12% · CRIs 9% · FIIs 70% · caixa 9% → FoF"; "imóveis 41% · CRIs 47% · FIIs 4% · caixa 8% → híbrido".

**NARRAÇÃO:**
Com a composição na mão, a regra que este curso usa para começar é simples. E atenção: ela é uma convenção nossa, não uma regra oficial.
Mais da metade em imóveis: **tijolo**. Mais da metade em CRIs e outros títulos imobiliários: **papel**. Mais da metade em cotas de outros fundos: **FoF**, o fundo de fundos. Duas partes grandes, sem nenhuma passar da metade: **híbrido**. E, se o foco são imóveis ainda em obra, **desenvolvimento**.
Na tela, três fundos de exemplo. O primeiro, oitenta e dois por cento em imóveis: tijolo. O segundo, setenta por cento em cotas de outros fundos: FoF. O terceiro, quarenta e um por cento em imóveis e quarenta e sete em CRIs: nenhuma parte passa da metade, e as duas são grandes. É híbrido, mesmo que o maior número seja o de CRIs.
O caixa não entra na decisão: é dinheiro esperando aplicação ou guardado para pagar rendimentos.
Se for tijolo, dê o segmento, como na aula dos segmentos: logística, lajes, shoppings, renda urbana. A lista de imóveis do relatório e o informe trimestral mostram que tipo de imóvel é.

#### A3 — Conferir: ANBIMA, informe mensal e regulamento

**TELA:** três conferências, cada uma com o lugar onde está. "1 · Categoria ANBIMA: no relatório gerencial (em geral, na primeira página) · mandato (Tijolo, Papel/TVM, Híbrido…) × gestão (ativa ou passiva) × segmento". "2 · Informe mensal: segmento de atuação declarado, tipo de gestão, número de cotistas (≥ 100? condição da isenção) · atenção: em 2026, o campo 'mandato' vem em branco nos dados abertos da CVM". "3 · Regulamento: a política de investimento diz o que o fundo PODE comprar". Um quadro do informe de set/2026, todos os FIIs: "Multicategoria 662 · Outros 347 · Logística 101 · Residencial 86 · Escritórios 73 · Shoppings 67 …".

**NARRAÇÃO:**
Classificado pela composição, confira com três fontes.
A primeira é a **categoria ANBIMA**. A ANBIMA classifica os fundos imobiliários em três dimensões: o mandato, como tijolo, papel ou híbrido; a gestão, ativa ou passiva; e o segmento. Muitos gestores imprimem essa categoria no começo do relatório.
A segunda é o **informe mensal**. Ele traz o segmento de atuação que o fundo declara, o tipo de gestão e o **número de cotistas**, que você usa para conferir a condição dos cem cotistas da isenção. Dois cuidados, vistos nos dados abertos da CVM de 2026. O segmento declarado é grosseiro: mais de seiscentos fundos se declaram "multicategoria", inclusive fundos de CRIs conhecidos. E o campo "mandato" veio em branco para todos os fundos. O informe ajuda a conferir, mas não decide.
A terceira é o **regulamento**: a política de investimento diz o que o fundo **pode** comprar. A composição diz o que ele **tem** hoje. Um fundo de papel cujo regulamento permite imóveis pode mudar de cara. Por isso o mandato importa.
Quando as fontes divergem, como no caso do segmento "logística", você não escolhe a que agrada: anota a divergência, lê a política no regulamento e classifica pela composição, com a data.

#### A4 — O passo a passo, de ponta a ponta

**TELA:** seis passos numerados. "1 · Fundos.NET: tipo Fundo Imobiliário + CNPJ → último Relatório Gerencial (aula 5.7)". "2 · ache a composição da carteira". "3 · some: imóveis · CRIs · cotas de FIIs · caixa". "4 · classifique pela regra (A2); se tijolo, o segmento". "5 · confira: categoria ANBIMA, informe mensal (segmento, cotistas), regulamento; anote divergências". "6 · escreva em uma linha: de onde vem a renda (aluguel, juros, rendimentos de outros fundos, venda futura)". Ao lado: "bônus: abra o último aviso de rendimentos e veja se houve amortização".

**NARRAÇÃO:**
Juntando tudo, o passo a passo para um fundo que você nunca viu.
Um: no Fundos.NET, tipo fundo imobiliário, o CNPJ, e o último relatório gerencial.
Dois: ache a composição da carteira.
Três: some as partes: imóveis, CRIs, cotas de outros fundos e caixa.
Quatro: classifique pela regra. Se for tijolo, diga o segmento.
Cinco: confira com a categoria ANBIMA, com o informe mensal, para o segmento e o número de cotistas, e com a política do regulamento. Anote o que divergir.
Seis: escreva numa linha de onde vem a renda: aluguel, juros de CRIs, rendimentos de outros fundos ou a venda futura de imóveis em obra.
E um passo bônus: abra o último aviso de rendimentos e veja se veio amortização junto, como você aprendeu na aula sete do módulo. Ela muda a leitura do que o fundo "pagou".

#### A5 — As crenças erradas

**TELA:** quatro frases que ganham ✗. "Dá para classificar pelo nome do fundo". "O site de ranking basta (aula 5.7)". "O maior número da composição decide o tipo". "O segmento declarado no informe é a verdade". Cada uma com a correção ao lado.

**NARRAÇÃO:**
Quatro crenças erradas.
"Dá para classificar pelo nome." Nomes de fundo falam de renda, de crédito, de imóveis, e muitas vezes não dizem o que há dentro. Classifique pela composição.
"O site de ranking basta." Como você viu no módulo cinco, rankings copiam os documentos oficiais e às vezes erram ou atrasam. Muitos simplesmente repetem o rótulo declarado.
"O maior número decide." Com duas partes grandes e nenhuma acima da metade, o fundo é híbrido, como no exemplo de quarenta e sete e quarenta e um por cento.
"O segmento declarado é a verdade." É uma declaração, e pode ser grosseira ou estranha, como "logística" num fundo de CRIs. A carteira é o fato.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: pedir a classificação a partir de um documento que você baixou. Depois, o aprofundamento: as conferências e as divergências.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Leia este relatório gerencial [cole o texto ou anexe o PDF baixado do Fundos.NET]. Diga a composição da carteira, citando a página, classifique o fundo (tijolo, papel, FoF, híbrido ou desenvolvimento) e diga de onde vem a renda." A resposta aparece. Marcas: "composição com página ✓"; "regra aplicada ✓"; "classificou pelo nome do fundo ✗"; "somou o caixa como 'imóveis' ✗". Lista "confira": "1 · a página citada existe"; "2 · as partes somam ~100%"; "3 · a regra bate".

**NARRAÇÃO:**
Dê à IA o relatório que você baixou e peça a composição, com a página, a classificação e a origem da renda.
Confira três pontos. A página citada existe e tem aquela tabela. As partes somam perto de cem por cento. E a classificação segue a regra, não o nome do fundo. Um erro típico é a IA classificar pelo nome ou pelo que "sabe" do fundo, sem ler o documento que você deu.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Este é o informe mensal do mesmo fundo [cole]. O segmento declarado e o número de cotistas batem com a sua classificação? Liste as divergências, sem resolvê-las por conta própria." Confira: "apontou a divergência ✓; conferiu ≥ 100 cotistas ✓; 'o informe está errado, ignore' ✗; 'o informe manda, então é logística' ✗". "2 · Classifique estes três fundos [cole as composições]. Mostre a conta." Confira: "híbrido quando há duas partes grandes ✓; tratou o caixa à parte ✓; 'o maior número decide' ✗".

**NARRAÇÃO:**
Dois pedidos do aprofundamento.
Primeiro, cole o informe mensal e peça para a IA comparar o segmento declarado e o número de cotistas com a sua classificação, listando as divergências. Uma boa resposta aponta a divergência e para aí. Se a IA mandar ignorar o informe, ou disser que o informe manda, ela pulou o seu julgamento: você anota e decide pela composição e pelo regulamento.
Segundo, peça a classificação de vários fundos de uma vez, mostrando a conta. Confira o caso híbrido e o caixa: é onde a IA mais escorrega.

### 8. Fechamento (≈ 35 s)

**TELA:** a frase-resumo aparece sozinha. Depois, o mapa do módulo: "6.1 o que é · 6.2 × imóvel direto · 6.3 de onde vem a renda · 6.4 segmentos · 6.5 contratos · 6.6 como o dinheiro chega · 6.7 rendimento × amortização · 6.8 emissão · 6.9 imposto · 6.10 prejuízo e declaração · 6.11 renda variável e IFIX · 6.12 classificar".

**NARRAÇÃO:**
Resumindo: o relatório gerencial mostra o que o fundo tem; o informe mensal, o que ele declara e quantos cotistas tem; o trimestral, os imóveis; o aviso, o que ele paga; o regulamento, o que ele pode fazer. Classifique pela composição e confira com o resto, anotando as divergências.
Com isso, você fecha o módulo do fundo imobiliário: sabe o que compra, de onde vem a renda, como ela chega, quanto imposto paga, por que é renda variável e como classificar um fundo pelos documentos. No próximo módulo, os números: como saber se essa renda é boa, se vai continuar e se o preço paga o risco.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Um fundo tem 38% em imóveis, 44% em CRIs, 9% em cotas de FIIs e 9% em caixa. Classifique e diga de onde vem a renda. *(→ A2)*
2. O relatório gerencial de um fundo mostra 85% em galpões; o informe mensal declara o segmento "Multicategoria". O que você faz? *(→ A3, §3)*
3. Descreva o passo a passo para classificar um fundo que você nunca viu, dizendo os dois documentos principais que abre e o que lê em cada um. *(→ A4, §2)*

<details><summary>Respostas</summary>

1. Híbrido: nenhuma parte passa da metade e duas são grandes (imóveis e CRIs). Renda de aluguel e de juros de CRIs. (A2)
2. Classifica como tijolo, segmento logística, pela composição; anota a divergência e confere a política no regulamento; o segmento declarado é grosseiro e não decide. (A3, §3)
3. Relatório gerencial (composição da carteira → aplica a regra) e informe mensal (segmento declarado, tipo de gestão e número de cotistas, para conferir); depois o regulamento, se houver divergência. (A4, §2)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício do módulo (≈ 60 min, fora do vídeo)

Classificar 10 FIIs reais (exercício do módulo 6, GRADE e `08` §2). **Lista sugerida (caso de estudo, não recomendação):** MXRF11, HGLG11, KNRI11, KNIP11, XPML11, HGCR11, VISC11, BTLG11, KNCR11, HGRU11. Se algum código não aparecer no Fundos.NET ou não negociar mais, troque por outro fundo do IFIX (aula 6.11).

Para cada um:
1. Ache o CNPJ e abra o último relatório gerencial no Fundos.NET; anote a data de referência e a versão (A1; aula 5.7 A3, A4).
2. Anote a composição da carteira e classifique: tijolo, papel, FoF, híbrido ou desenvolvimento (A2).
3. Se for tijolo, diga o segmento (A2; aula 6.4).
4. Escreva de onde vem a renda (A4, passo 6).
5. Abra o último aviso de rendimentos e diga se teve amortização (A4, passo bônus; aula 6.7 A1).
6. Confira no informe mensal o segmento declarado e o número de cotistas (pelo menos 100?), e a categoria ANBIMA no relatório; anote as divergências (A3).

Monte uma tabela com as 10 linhas. Dados de fundos públicos podem ir para uma IA; dados seus, não.

## Frase-resumo

> **O relatório gerencial mostra o que o fundo tem; o informe mensal, o que ele declara e quantos cotistas tem; o trimestral, os imóveis; o aviso, o que ele paga; o regulamento, o que ele pode fazer. Classifique pela composição e confira com o resto, anotando as divergências.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Relatório gerencial | relatório mensal do gestor, sem formato padrão, com a composição da carteira e os ativos |
| Composição da carteira | quanto do fundo está em imóveis, CRIs, cotas de FIIs e caixa |
| Informe mensal estruturado | formulário padrão da CVM: patrimônio, cotas, cotistas, segmento declarado, tipo de gestão |
| Informe trimestral estruturado | formulário padrão da CVM com imóveis, vacância e contratos |
| Aviso de rendimentos e amortizações | documento estruturado com valor por cota, data-base e pagamento |
| Política de investimento | parte do regulamento que diz o que o fundo pode comprar |
| Mandato | o tipo de ativo que o fundo se propõe a ter (tijolo, papel, híbrido…) |
| Categoria ANBIMA | classificação de mercado do FII: mandato × gestão × segmento |
| Segmento de atuação | o tipo de imóvel ou de negócio que o fundo declara no informe mensal |
| Gestão ativa / passiva | o gestor compra e vende ativos / a carteira fica parada ou segue regra fixa |
| Divergência | quando composição, declaração e regulamento não contam a mesma história; anota-se e resolve-se pela composição |
