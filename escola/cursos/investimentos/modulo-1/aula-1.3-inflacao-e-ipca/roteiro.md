# Aula 1.3 — Inflação e o IPCA

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 1 · Juros, inflação e tempo |
| Duração-alvo | ~13,1 min de narração (≈ 2292 palavras a ~175 palavras/min; sem teto: o básico e depois a seção narrada "Aprofundando") |
| Objetivo | Ao final, o aluno explica o que é inflação e o que ela faz com o poder de compra, diz quem mede o IPCA e como (famílias, regiões, coleta, pesos), acumula a inflação de vários meses, calcula a perda de poder de compra, explica a meta de inflação e acha o IPCA do mês e dos 12 meses em fonte oficial, sabendo que a sua inflação pessoal pode ser diferente da média. |
| Pré-requisito | Aula 1.1 (juros compostos: as variações se multiplicam) |
| Fontes (internas, não narradas) | Caderno `M3-renda-fixa-e-tesouro.md` §0 (item "inflação (IPCA)": índice oficial, medido pelo IBGE; 4,82% em 12 meses até nov/2026) · `02-metodo-de-analise-fii.md` §0 (IPCA 12m 4,82%, SGS 13522) · aula 0.4 A3 (dinheiro parado perde poder de compra: 100 ÷ 1,0482) e aula 0.6 A2 (meta corrigida pela inflação; SGS 13522) · `08-trilha-do-curso.md` §1 (CPA 1; BCB, *Caderno de Educação Financeira*) · **IBGE**, *Indicadores IBGE — Sistema Nacional de Índices de Preços ao Consumidor, IPCA-INPC, junho de 2026*, https://ftp.ibge.gov.br/Precos_Indices_de_Precos_ao_Consumidor/INPC/Fasciculo_Indicadores_IBGE/ipca-inpc_202606caderno_20260710.pdf (lido 2026-12-15): população-objetivo do IPCA = famílias urbanas com rendimento de 1 a 40 salários mínimos, qualquer a fonte; INPC = 1 a 5 salários mínimos, pessoa de referência assalariada; abrangência = RMs de Rio de Janeiro, Porto Alegre, Belo Horizonte, Recife, São Paulo, Belém, Fortaleza, Salvador, Curitiba e Vitória, Distrito Federal e municípios de Goiânia, Campo Grande, Rio Branco, São Luís e Aracaju; coleta, em geral, do dia 1 ao 30 do mês; ~8 dias úteis entre coleta e divulgação; pesos da POF 2017-2018; junho/2026: índice 0,16%, Habitação 0,63% (impacto 0,10 p.p.), Alimentação e bebidas −0,24% (−0,05 p.p.), nove grupos · **IPCA mensal**, BCB/SGS série 433: 1993–1994 e 2026, https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json&dataInicial=01/07/1993&dataFinal=31/12/1994 e …&dataInicial=01/12/2025&dataFinal=30/11/2026 (lido 2026-12-15): jun/1994 47,43%; jul/1994 6,84%; dez/2025 0,33%; 2026: jan 0,33 · fev 0,70 · mar 0,88 · abr 0,67 · mai 0,58 · jun 0,16 · jul 0,07 · ago −0,32 · set 0,82 · out 0,14 · nov 0,36 · **IPCA 12 meses**, BCB/SGS série 13522, https://api.bcb.gov.br/dados/serie/bcdata.sgs.13522/dados?formato=json&dataInicial=01/06/1994&dataFinal=31/07/1995 e …&dataInicial=01/01/2025&dataFinal=30/11/2026 (lido 2026-12-15): jun/1994 4.922,60%; dez/2015 10,67%; dez/2021 10,06%; dez/2025 4,26%; jan–out/2025 acima de 4,5% (abr/2025 5,53%; jun/2025 5,35%); mai–jun/2026 4,72% e 4,64%; jul–ago/2026 4,44% e 4,22%; set/2026 4,58%, out 4,63%, nov 4,82% · **Decreto 12.079/2024**, https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2024/decreto/d12079.htm (lido 2026-12-15): meta contínua, apurada mês a mês em 12 meses, a partir de 1º/01/2025; descumprida após seis meses consecutivos fora do intervalo; carta aberta e nota no Relatório de Política Monetária · **BCB, Carta Aberta, Ofício 17431/2025-BCB/Gapre, 10/07/2025**, https://www.bcb.gov.br/content/controleinflacao/controleinflacao_docs/carta_aberta/OF_CIO_17431_2025_BCB_SECRE_01.pdf (lido 2026-12-15): meta de 3,00% com tolerância de ±1,50 p.p. (Res. CMN 5.141/2024), medida pelo IPCA; descumprimento por seis meses consecutivos · **BCB, Calculadora do Cidadão, Correção de valores**, https://www3.bcb.gov.br/CALCIDADAO/publico/exibirFormCorrecaoValores.do?method=exibirFormCorrecaoValores (lido 2026-12-15): abas Índices de preços, TR, Poupança, Selic, CDI, Taxa Legal; IPCA desde 01/1980, INPC desde 04/1979, IGP-M desde 06/1989, IPCA-E desde 01/1992, IPC-Fipe, IGP-DI, IPC-Brasil · Plano Real e a nova moeda em 1º/07/1994: fato histórico conhecido; a queda da inflação mensal de 47,43% (jun) para 6,84% (jul) está na série 433 |
| Caso real | Junho de 1994: o IPCA subiu 47,43% num único mês e 4.922,60% em 12 meses; em julho, com o real, 6,84%. Comparado com 4,82% em 12 meses em novembro de 2026. E o detalhe de junho de 2026 (IBGE): o índice subiu 0,16%, mas a habitação subiu 0,63% e a comida caiu 0,24%. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Traz o item "inflação (IPCA)" do caderno M3 §0. Selic e Copom como instrumento da meta são só menção (aula 2.2). Decisões aplicadas por recomendação (dono avalia): D6 ("Com a IA"), D7 ("Da prática" [análise]). · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 25 s)

**TELA:** um carrinho de supermercado com etiqueta "R$ 100". Um calendário vira de "junho de 1994" para "julho de 1994". O carrinho perde um terço dos produtos. Legenda: "47,43% em um mês". Depois, o mesmo carrinho em "novembro de 2026": perde só um pedacinho de um produto ao longo de 12 meses. Legenda: "4,82% em 12 meses".

**NARRAÇÃO:**
Em junho de 1994, os preços no Brasil subiram quarenta e sete por cento. Não no ano: num único mês. Quem recebia o salário no começo do mês e deixava para fazer as compras no fim perdia um terço do que podia comprar.
Hoje a inflação é muito menor. Mas ela não sumiu, e o que ela faz com o seu dinheiro é o mesmo, só que mais devagar. Quem mede isso, e como, é o assunto desta aula.

### 2. O conceito: inflação, poder de compra e o IPCA (≈ 1 min 25 s)

**TELA:** uma cesta com dezenas de produtos e serviços: arroz, aluguel, ônibus, remédio, escola, celular. Cada um com uma seta de preço; a maioria sobe, alguns descem. Uma seta grande, "média ponderada = inflação". Depois, a conta: "poder de compra = valor ÷ (1 + inflação)": "R$ 1.000 ÷ 1,0482 = R$ 954,02".

**NARRAÇÃO:**
**Inflação** é o aumento dos preços em geral, de forma contínua. Não é um produto que ficou mais caro. É a média de quase tudo o que as famílias compram, subindo ao longo do tempo.
O efeito é sobre o **poder de compra**: o que o seu dinheiro consegue comprar. Se os preços sobem quatro vírgula oitenta e dois por cento em um ano, mil reais compram, no fim do ano, o que novecentos e cinquenta e quatro reais compravam no começo. A conta é dividir: mil, dividido por um vírgula zero quatro oito dois. Você viu essa conta na aula de reserva de emergência. O dinheiro é o mesmo; o que ele compra encolheu.
Quem mede a inflação oficial do Brasil é o **IBGE**, o instituto de estatística do governo. O índice se chama **IPCA**, Índice Nacional de Preços ao Consumidor Amplo. Todo mês, o IBGE pesquisa os preços de centenas de produtos e serviços, e calcula quanto, em média, eles subiram ou desceram em relação ao mês anterior. A média é **ponderada**: o que pesa mais no orçamento das famílias, como moradia e comida, conta mais.
E o contrário da inflação também existe: a **deflação**, quando a média dos preços cai. Acontece em meses isolados, como você vai ver.
O IPCA é o índice que o governo usa para a meta de inflação, que o Tesouro usa nos títulos corrigidos pela inflação, e que este curso usa para medir se um investimento ganhou de verdade. É a régua da inflação.

### 3. Exemplo real: 1994 e 2026 (≈ 1 min 5 s)

**TELA:** um gráfico de barras com a inflação mensal, de julho de 1993 a dezembro de 1994 (IBGE, via Banco Central): as barras sobem de 30% para 47,43% em junho de 1994 e despencam para 6,84% em julho e menos de 3% depois. Uma etiqueta "1º de julho de 1994: o real". Ao lado, "12 meses até junho de 1994: 4.922,60%". Depois, a mesma régua em 2026: barras minúsculas, entre −0,32% e 0,88% ao mês; "12 meses até novembro de 2026: 4,82%".

**NARRAÇÃO:**
Um caso real, com os números do IBGE publicados pelo Banco Central.
Nos doze meses até junho de 1994, o IPCA acumulou quatro mil, novecentos e vinte e dois por cento. Os preços ficaram cinquenta vezes maiores em um ano. Só em junho, quarenta e sete vírgula quarenta e três por cento. Cem reais no começo do mês compravam, no fim, o que sessenta e sete e oitenta e três compravam antes. Nessa situação, ninguém consegue planejar: nem a família, nem a empresa, nem o governo.
Em primeiro de julho de 1994 entrou em circulação o real, a moeda de hoje, parte de um plano para derrubar a inflação. Em julho, a inflação do mês caiu para seis vírgula oitenta e quatro por cento; nos meses seguintes, para menos de três.
Agora, 2026. A inflação de cada mês ficou entre menos zero vírgula trinta e dois e zero vírgula oitenta e oito por cento. Em doze meses, até novembro, quatro vírgula oitenta e dois. Parece pouco perto de 1994. Mas repare: mesmo assim, em um ano, mil reais parados perderam quarenta e seis reais de poder de compra.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma família média, feita de pedaços de várias famílias, ao lado de uma família real com uma cesta diferente. Rótulo: "o índice é a média; a sua inflação pode ser outra".

**NARRAÇÃO:**
Usar um índice é aceitar uma média. O IPCA é a inflação de uma família média de áreas urbanas do país. A sua família não é a média. Quem gasta muito com aluguel, escola ou remédio pode ter uma inflação bem diferente da oficial, num ano para cima, noutro para baixo.
Mesmo assim, o curso usa o IPCA, porque é o índice oficial, publicado com método aberto, e é nele que os investimentos e a meta do governo são medidos. Só não confunda a régua com a sua vida.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "para qualquer valor do passado, pergunte: quanto é isso em dinheiro de hoje?".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: crie o hábito de corrigir qualquer valor do passado antes de compará-lo. Um salário de dez anos atrás, o preço de um imóvel na compra, o rendimento de um fundo em 2015. Sem corrigir pela inflação, a comparação engana.

### 6. Aprofundando (≈ 7 min 15 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · como o IPCA é feito", "A2 · as contas da inflação", "A3 · a inflação por grupo, e a sua", "A4 · a meta de inflação", "A5 · onde achar, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: inflação é o aumento geral e contínuo dos preços, ela reduz o poder de compra, e o IPCA, do IBGE, é o índice oficial. Agora, vamos aprofundar em cinco partes. Como o IPCA é feito. As contas da inflação. A inflação de cada grupo de produtos, e por que a sua pode ser outra. A meta de inflação do país. E onde achar o número, com as crenças erradas.

#### A1 — Como o IPCA é feito

**TELA:** um mapa do Brasil com 16 pontos acesos: dez regiões metropolitanas (Rio de Janeiro, Porto Alegre, Belo Horizonte, Recife, São Paulo, Belém, Fortaleza, Salvador, Curitiba, Vitória), o Distrito Federal e cinco municípios (Goiânia, Campo Grande, Rio Branco, São Luís, Aracaju). Ao lado, uma ficha: "quem: famílias urbanas com renda de 1 a 40 salários mínimos, de qualquer fonte"; "quando: preços coletados, em geral, do dia 1 ao 30 do mês"; "divulgação: cerca de 8 dias úteis depois"; "pesos: Pesquisa de Orçamentos Familiares (POF) 2017-2018"; "nove grupos: alimentação e bebidas, habitação, artigos de residência, vestuário, transportes, saúde e cuidados pessoais, despesas pessoais, educação, comunicação". Fonte: IBGE.

**NARRAÇÃO:**
O IPCA tem um método publicado pelo IBGE. Saber o método ajuda a saber o que o número mede, e o que não mede.
Quem: as famílias que moram em áreas urbanas, com renda de um a quarenta salários mínimos por mês, qualquer que seja a fonte da renda. Essa faixa cobre a grande maioria das famílias dessas cidades.
Onde: dez regiões metropolitanas, o Distrito Federal e mais cinco capitais. Dezesseis áreas ao todo. O índice nacional é uma média ponderada dos índices de cada área.
Quando: os preços são coletados, em geral, do dia primeiro ao dia trinta do mês, e o número sai uns oito dias úteis depois. Por isso a inflação de novembro só é conhecida em dezembro.
Com que pesos: cada produto pesa o quanto ele representa no orçamento das famílias. Esses pesos vêm de uma pesquisa que o IBGE faz de tempos em tempos, a Pesquisa de Orçamentos Familiares, a mesma que você viu na aula de orçamento. Os pesos atuais vêm da pesquisa de 2017 e 2018.
E os produtos são organizados em nove grupos: alimentação e bebidas, habitação, artigos de residência, vestuário, transportes, saúde e cuidados pessoais, despesas pessoais, educação e comunicação.
O IBGE calcula também um irmão do IPCA, o **INPC**, com a mesma coleta, mas só para famílias com renda de um a cinco salários mínimos, cujo responsável é assalariado. Ele foi pensado para medir a inflação de quem vive de salário. E existem índices de outras instituições, como o IGP-M, da Fundação Getulio Vargas, que mede preços de uma forma diferente. Este curso usa o IPCA.

#### A2 — As contas da inflação

**TELA:** a inflação de 2026 mês a mês (BCB/SGS 433): "jan 0,33 · fev 0,70 · mar 0,88 · abr 0,67 · mai 0,58 · jun 0,16 · jul 0,07 · ago −0,32 · set 0,82 · out 0,14 · nov 0,36". Duas contas: "soma: 4,39%" riscada; "produto: 1,0033 × 1,0070 × … × 1,0036 − 1 = 4,47% (jan–nov)". Depois, "12 meses (dez/2025 a nov/2026) = 4,82%". E três fórmulas: "poder de compra = valor ÷ (1 + inflação)"; "perda = 1 − 1 ÷ (1 + inflação) = 4,6%"; "valor corrigido = valor × (1 + inflação)".

**NARRAÇÃO:**
Três contas.
A primeira: **acumular** a inflação de vários meses. A inflação de cada mês incide sobre os preços que já subiram nos meses anteriores. É juro sobre juro, como na primeira aula do módulo: multiplica, não soma. Em 2026, de janeiro a novembro, somar os meses dá quatro vírgula trinta e nove por cento. Multiplicar, que é o certo, dá quatro vírgula quarenta e sete.
E o número "em doze meses", que você vê nas notícias, é esse produto para os últimos doze meses: de dezembro de 2025 a novembro de 2026, quatro vírgula oitenta e dois por cento. Repare que ele não é a inflação "do ano de 2026", que só se fecha com dezembro.
A segunda: o **poder de compra**. Divida o valor por um mais a inflação. Mil reais, com quatro vírgula oitenta e dois por cento, compram o que novecentos e cinquenta e quatro compravam. A perda de poder de compra é de quatro vírgula seis por cento, um pouco menos que a inflação. A conta é um menos um dividido por um mais a inflação.
A terceira, o caminho inverso: **corrigir** um valor pela inflação. Multiplique por um mais a inflação. Para ter daqui a um ano o mesmo poder de compra de mil reais de hoje, com quatro vírgula oitenta e dois por cento, você precisa de mil e quarenta e oito e vinte. Foi a conta que a Bia usou na aula de objetivos para corrigir a meta dela.

#### A3 — A inflação por grupo, e a sua

**TELA:** a tabela do IBGE de junho de 2026: "Índice geral: 0,16%"; "Habitação: +0,63% · impacto +0,10 p.p."; "Alimentação e bebidas: −0,24% · impacto −0,05 p.p."; "Educação: −0,02%". Depois, uma seta para agosto de 2026: "IPCA do mês: −0,32% (deflação)". Por fim, duas famílias inventadas: "família A: metade do orçamento em aluguel e contas da casa"; "família B: metade em comida". Etiqueta: "inflação pessoal ≠ IPCA".

**NARRAÇÃO:**
O IBGE divulga, junto com o índice, a variação de cada grupo e o **impacto** de cada um, em pontos percentuais: quanto daquela inflação veio de cada grupo.
Em junho de 2026, o IPCA subiu zero vírgula dezesseis por cento. Mas a habitação subiu zero vírgula sessenta e três, e foi o grupo que mais empurrou o índice para cima: zero vírgula dez ponto. E a alimentação caiu: menos zero vírgula vinte e quatro por cento.
Pense em duas famílias, inventadas. Uma gasta metade do orçamento com aluguel e as contas da casa. A outra, metade com comida. Naquele mês, a primeira sentiu uma inflação bem acima do índice. A segunda, abaixo.
E em agosto de 2026 o IPCA do mês foi negativo: menos zero vírgula trinta e dois por cento. Deflação, num mês. Isso não quer dizer que os preços estejam caindo de modo geral: em doze meses, eles continuaram subindo.
Se você quiser medir a sua inflação, use o seu orçamento da aula zero ponto três: compare quanto você gastou com as mesmas coisas em dois meses diferentes. Não precisa de precisão. Precisa saber se você está acima ou abaixo da média.

#### A4 — A meta de inflação

**TELA:** uma faixa horizontal: "meta: 3,00%", com uma banda de "1,50%" a "4,50%" (tolerância de ±1,5 ponto). Rótulo: "fixada pelo Conselho Monetário Nacional (Res. CMN 5.141/2024), medida pelo IPCA". Depois, a linha do IPCA em 12 meses, de janeiro de 2025 a novembro de 2026 (BCB/SGS 13522): acima de 4,50% de janeiro a outubro de 2025 (pico de 5,53% em abril); um carimbo "10/07/2025: carta aberta do Banco Central, 6 meses seguidos acima do teto"; abaixo do teto de novembro de 2025 a abril de 2026; acima em maio e junho de 2026 (4,72% e 4,64%); abaixo em julho e agosto; acima de novo em setembro (4,58%), outubro (4,63%) e novembro de 2026 (4,82%). Rodapé: "meta contínua: Decreto 12.079/2024, desde 1º/01/2025".

**NARRAÇÃO:**
O Brasil tem uma **meta de inflação**. Quem fixa é o Conselho Monetário Nacional: três por cento ao ano, medidos pelo IPCA, com uma tolerância de um vírgula cinco ponto para cima ou para baixo. Ou seja, entre um vírgula cinco e quatro vírgula cinco por cento.
Desde 2025, a meta é **contínua**: todo mês se olha a inflação dos últimos doze meses. Se ela ficar fora da faixa por seis meses seguidos, a meta é considerada descumprida, e o Banco Central tem de explicar por quê, em público, numa carta aberta ao ministro da Fazenda.
Isso já aconteceu. A inflação em doze meses ficou acima de quatro vírgula cinco por cento todo mês de janeiro a outubro de 2025. Em junho, com cinco vírgula trinta e cinco, completou seis meses seguidos, e em dez de julho de 2025 o Banco Central publicou a carta aberta.
Depois, ela voltou para dentro da faixa, passou por cima do teto de novo em maio e junho de 2026, por só dois meses, e voltou. E em novembro de 2026, com quatro vírgula oitenta e dois, estava acima do teto pelo terceiro mês seguido. Pela regra, se continuar acima até fevereiro, completa seis meses.
Para trazer a inflação para a meta, o Banco Central usa a taxa de juros, a Selic. Como isso funciona é o assunto do módulo dois. Aqui basta saber que inflação e juros andam juntos, e que a meta diz onde o governo quer a inflação.

#### A5 — Onde achar, e as crenças erradas

**TELA:** três caminhos. "1 · Sistema de séries do Banco Central (SGS): série 433 = IPCA do mês; série 13522 = IPCA em 12 meses". "2 · IBGE: página do IPCA, com a divulgação do mês e a tabela por grupo". "3 · Calculadora do Cidadão (Banco Central) → Correção de valores → Índices de preços → IPCA (desde 01/1980): digite o valor e as datas". Depois, quatro frases que ganham ✗: "inflação baixa = preços caindo", "inflação de 4,82% = tudo subiu 4,82%", "dinheiro parado não perde", "inflação de dois meses = soma".

**NARRAÇÃO:**
Onde achar o número. Três caminhos oficiais.
Um: o sistema de séries do Banco Central, o SGS, que você conheceu na primeira aula. A série quatrocentos e trinta e três é o IPCA de cada mês. A série treze mil, quinhentos e vinte e dois é o IPCA acumulado em doze meses.
Dois: a página do IPCA no site do IBGE, que traz a divulgação de cada mês e a tabela por grupo.
Três: a **Calculadora do Cidadão**, do Banco Central. Na opção "Correção de valores", escolha "Índices de preços" e o IPCA, digite um valor e duas datas, e ela devolve o valor corrigido pela inflação do período, além do índice acumulado. Ela tem o IPCA desde 1980, e também outros índices, como o INPC e o IGP-M. É a forma mais rápida de responder "quanto valeria hoje aquele dinheiro de tantos anos atrás".
E as crenças erradas.
"Inflação baixa quer dizer preços caindo." Não. Inflação baixa quer dizer que os preços sobem devagar. Preço caindo é deflação, e é rara.
"Inflação de quatro vírgula oitenta e dois quer dizer que tudo subiu quatro vírgula oitenta e dois." É uma média. Em junho de 2026, a habitação subiu quase quatro vezes o índice, e a comida caiu.
"Dinheiro parado não perde nada." Perde poder de compra todo mês em que há inflação. O valor em reais fica igual; o que ele compra, não.
"A inflação de dois meses é a soma." É o produto, como os juros compostos.

### 7. Com a IA (≈ 1 min 40 s)

#### IA1 — o básico com a IA

**TELA:** um cartão "peça à IA": "O que é inflação, o que o IPCA mede, e qual é o IPCA acumulado em 12 meses hoje? Diga o mês e a fonte." Um cartão "a IA devolveu" (exemplo): "Inflação é o aumento geral e contínuo dos preços, que reduz o poder de compra. O índice oficial é o IPCA, do IBGE. O IPCA em 12 meses está em 3,5%." Um cartão "confira": "conceito ✓"; "IPCA do IBGE, índice oficial ✓"; "'3,5%' sem mês nem fonte ✗ (nov/2026: 4,82%, SGS 13522)".

**NARRAÇÃO:**
Agora, a aula feita com um assistente de IA. Primeiro, o básico. Peça: "o que é inflação, o que o IPCA mede, e qual é o IPCA acumulado em doze meses hoje? Diga o mês e a fonte".
Uma resposta típica acerta o conceito: aumento geral e contínuo dos preços, que reduz o poder de compra, medido pelo IPCA, do IBGE. Confira com a seção dois: certo.
Mas o número vem de memória: "três e meio por cento", sem mês e sem fonte, mesmo você tendo pedido. Inflação muda todo mês, e a IA pode dar um número de meses ou anos atrás. Em novembro de 2026, o acumulado em doze meses era de quatro vírgula oitenta e dois. Confira sempre no Banco Central ou no IBGE.

#### IA2 — aprofundando com a IA

**TELA:** um cartão "peça à IA": "Calcule a inflação acumulada de jan a nov de 2026, diga se ela é a inflação do ano de 2026, e diga se o IPCA de 4,82% em 12 meses está dentro da meta." Resposta de exemplo: "Soma dos meses: 4,39%. Essa é a inflação de 2026. 4,82% está dentro da meta de 3%, com a tolerância." Três erros que ganham ✗: "somou os meses (certo: multiplicar → 4,47%)", "jan–nov não é o ano fechado; os 4,82% vão de dez/2025 a nov/2026", "4,82% está acima do teto de 4,5%". Embaixo: "confira: SGS 433 e 13522 · IBGE · Calculadora do Cidadão".

**NARRAÇÃO:**
Agora, aprofundando. Aplique as partes A dois e A quatro: peça a inflação acumulada de janeiro a novembro de 2026, se ela é a inflação do ano, e se os quatro vírgula oitenta e dois por cento em doze meses estão dentro da meta.
Três erros típicos. Ela soma a inflação dos meses, quatro vírgula trinta e nove, em vez de multiplicar: o certo é quatro vírgula quarenta e sete.
Ela confunde a inflação do ano fechado com a dos últimos doze meses. De janeiro a novembro não é o ano, e os quatro vírgula oitenta e dois vão de dezembro de 2025 a novembro de 2026. Pergunte sempre: de qual mês a qual mês?
E ela diz que está dentro da meta. A meta é de três por cento, com tolerância até quatro e meio: quatro vírgula oitenta e dois está acima do teto.
Confira os números nos caminhos da parte A cinco: o SGS do Banco Central, o site do IBGE ou a Calculadora do Cidadão.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: inflação é o aumento geral e contínuo dos preços, e ela encolhe o que o seu dinheiro compra. O IPCA, do IBGE, é o índice oficial, a meta do país e a régua do curso. Os meses se multiplicam, e a sua inflação pode ser diferente da média.
Na próxima aula, juntamos juros e inflação numa conta só: a taxa real, que diz quanto você ganhou de verdade.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. A inflação foi de 0,5%, 0,4% e 0,6% em três meses. Qual a inflação do trimestre? E quanto R$ 2.000 parados perderam de poder de compra? *(→ A2)*
2. O IPCA de um mês foi 0,2%, mas o grupo de educação subiu 3% e o de alimentação caiu 0,5%. Você gasta muito com escola e pouco com comida. Sua inflação naquele mês foi maior ou menor que o índice? Por quê? *(→ §4, A3)*
3. A inflação em 12 meses ficou em 4,7%, 4,9%, 5,1%, 4,8% e 4,6% nos últimos cinco meses. A meta já foi descumprida? O que precisa acontecer para ser? *(→ A4)*

<details><summary>Respostas</summary>

1. 1,005 × 1,004 × 1,006 − 1 ≈ **1,51%**. Poder de compra: 2.000 ÷ 1,0151 ≈ R$ 1.970,30; perda de ~**R$ 29,70** (≈ 1,49%). (A2)
2. **Maior.** O índice é uma média com os pesos da família média; na sua cesta, o grupo que mais subiu (educação) pesa mais, e o que caiu (comida) pesa menos. (§4, A3)
3. **Ainda não**, se a contagem considera só esses cinco: são cinco meses seguidos acima de 4,5%. Se o sexto mês seguido também ficar acima de 4,5%, a meta é considerada descumprida e o Banco Central publica a carta aberta. (A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 25 min, fora do vídeo)

1. No SGS do Banco Central (caminho da aula 0.1 A2), abra a série 433 e copie o IPCA dos últimos 12 meses. Acumule numa planilha, multiplicando (A2), e confira com a série 13522 do mesmo mês (A5).
2. Na Calculadora do Cidadão, em "Correção de valores" → "Índices de preços" → IPCA, corrija R$ 100 de janeiro de 1995 até o último mês disponível (A5). Anote o índice acumulado.
3. Escolha um gasto seu que se repete (aluguel, escola, plano de saúde ou feira) e compare o valor de hoje com o de um ano atrás. Ele subiu mais ou menos que o IPCA em 12 meses (A3)?

Os seus números ficam com você.

## Frase-resumo

> **Inflação é o aumento geral e contínuo dos preços; ela encolhe o poder de compra (valor ÷ (1 + inflação)). O IPCA, do IBGE, é o índice oficial; os meses se multiplicam, e a sua inflação pode não ser a média.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Inflação | aumento geral e contínuo dos preços |
| Deflação | queda da média dos preços num período |
| Poder de compra | o que um valor em dinheiro consegue comprar; cai com a inflação: valor ÷ (1 + inflação) |
| IPCA | Índice Nacional de Preços ao Consumidor Amplo, do IBGE: famílias urbanas com renda de 1 a 40 salários mínimos; índice oficial e da meta |
| INPC | índice do IBGE para famílias com renda de 1 a 5 salários mínimos e responsável assalariado |
| IGP-M | índice de preços da Fundação Getulio Vargas, com outra metodologia |
| IBGE | Instituto Brasileiro de Geografia e Estatística, que mede o IPCA |
| Média ponderada | média em que cada item pesa conforme sua importância no orçamento |
| POF | Pesquisa de Orçamentos Familiares, do IBGE; dá os pesos do IPCA (hoje, a de 2017-2018) |
| Impacto (p.p.) | quanto da inflação do mês veio de um grupo, em pontos percentuais |
| Inflação em 12 meses | o produto da inflação dos últimos 12 meses; não é a "do ano" fechado |
| Meta de inflação | 3% ao ano pelo IPCA, com tolerância de ±1,5 ponto (CMN); contínua desde 2025 |
| Carta aberta | explicação pública do Banco Central quando a inflação fica seis meses seguidos fora da faixa |
| Calculadora do Cidadão | ferramenta do Banco Central que corrige valores por índices como o IPCA |
| Plano Real | plano de 1994 que criou o real (1º/07/1994) para derrubar a inflação |
