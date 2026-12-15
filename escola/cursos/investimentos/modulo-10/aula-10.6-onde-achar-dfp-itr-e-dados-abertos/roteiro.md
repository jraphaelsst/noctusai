# Aula 10.6 — Onde achar: DFP, ITR e os dados abertos da CVM

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 10 · Contabilidade para investidor |
| Duração-alvo | ~8,7 min de narração (≈ 1530 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno diferencia a DFP (anual, auditada, até 3 meses depois do fim do exercício) e o ITR (trimestral, com revisão especial, em 45 dias, sem o 4º trimestre); acha os documentos de uma companhia na consulta da CVM e nos dados abertos; abre o pacote de dados abertos (um arquivo por demonstração, consolidado e individual) e filtra uma empresa pelo código CVM, lendo as colunas que importam (exercício, código e nome da conta, valor, escala em milhares, versão); escolhe entre consolidado e individual; e calcula o 4º trimestre e os últimos 12 meses a partir da DFP e dos ITRs. |
| Pré-requisito | Aula 10.5 (o pacote completo, inclusive o relatório do auditor); usa os códigos de conta (→ aula 10.2 A2) e a DFC acumulada (→ aula 10.4 §2) |
| Fontes (internas, não narradas) | `03-fontes-de-dados.md` §1 ("Empresas (fase 2): https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/ — DFP (2010+), ITR (2011+), FRE (2010+)…"; licença ODbL dos dados abertos da CVM) · `09-analise-fundamentalista.md` F16 (CVM Dados Abertos, DFP, ITR, FRE) e §4 ("exercícios sempre com dado oficial da CVM") · **Resolução CVM 80/2022, arts. 30 e 31** (DFP entregue "em até 3 (três) meses contados do encerramento do exercício social ou na mesma data de envio das demonstrações financeiras, o que ocorrer primeiro"; ITR "no prazo de 45 (quarenta e cinco) dias contados da data de encerramento de cada trimestre", acompanhado de "relatório de revisão especial, emitido por auditor independente"; "o… ITR referente ao último trimestre de cada exercício não precisa ser apresentado"), https://conteudo.cvm.gov.br/export/sites/cvm/legislacao/resolucoes/anexos/001/resol080consolid.pdf (lido 2026-12-15) · **CVM, consulta de documentos de companhias (sistema ENET/RAD)**, https://www.rad.cvm.gov.br/ENET/frmConsultaExternaCVM.aspx (página respondeu em 2026-12-15; nomes de campos e menus **[conferir na tela antes de gravar]**) · **CVM Dados Abertos**, listagem https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/ (arquivos `dfp_cia_aberta_2022.zip` a `…_2026.zip`, datados de 13/12/2026) e https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/ITR/DADOS/itr_cia_aberta_2026.zip (lidos 2026-12-15): conteúdo do pacote (índice `dfp_cia_aberta_2025.csv` com data de recebimento e link para o documento; arquivos BPA, BPP, DRE, DRA, DFC_MD, DFC_MI, DMPL, DVA, parecer e composição do capital, cada um `_con` e `_ind`); colunas CNPJ_CIA, DT_REFER, VERSAO, DENOM_CIA, CD_CVM, GRUPO_DFP, MOEDA, ESCALA_MOEDA ("MIL"), ORDEM_EXERC ("ÚLTIMO"/"PENÚLTIMO"), DT_INI_EXERC, DT_FIM_EXERC, CD_CONTA, DS_CONTA, VL_CONTA, ST_CONTA_FIXA; separador ";" e codificação Latin-1 (verificados ao abrir); WEG S.A.: CD_CVM 005410, DFP 2025 recebida em 25/02/2026 (relatório do auditor de 24/02/2026); ITRs de 2026 recebidos em 29/04, 22/07 e 21/10/2026, cada um com "Relatório da Revisão Especial" sem ressalva; DRE consolidada: receita 2025 40.804.110, 9 meses de 2025 30.557.320, 9 meses de 2026 30.472.677; lucro 2025 6.775.958, 9 meses de 2025 5.074.596, 9 meses de 2026 4.988.916; DFC consolidada acumulada: caixa operacional 9 meses de 2025 4.238.331, 2025 6.451.033; DRE individual de 2025: equivalência patrimonial 6.370.525, lucro 6.376.219; lucro por ação na DRE em reais (1,51971), apesar da escala "MIL" · Americanas, lucro de 2021 em duas versões: 543.795 na DFP 2021 e −6.237.362 como comparativo da DFP 2022 (CVM Dados Abertos, lidos 2026-12-15) |
| Caso real | A WEG nos arquivos da CVM: DFP de 2025 entregue em 25/02/2026, três ITRs em 2026; com eles, o 4º trimestre de 2025 (receita de R$ 10,25 bi, lucro de R$ 1,70 bi) e os últimos 12 meses até setembro de 2026 (receita de R$ 40,72 bi, lucro de R$ 6,69 bi). E a mesma conta da Americanas com dois números: o lucro de 2021 publicado em 2022 e refeito em 2023. Casos de estudo, nunca recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita do zero a partir de `03` §1 e `09` F16. É a aula do "como fazer" do exercício do módulo (extrair números da DFP/ITR da CVM). O Formulário de Referência (FRE) é da aula 11.5 (só menção). Decisões aplicadas por recomendação (dono avalia): D2, D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** três telas de sites de investimento, cada uma com um "lucro da WEG em 2025" ligeiramente diferente. Uma pergunta em cima: "qual está certo?". Embaixo, um cofre com a etiqueta "CVM".

**NARRAÇÃO:**
Procure o lucro de uma empresa em três sites e você pode achar três números. Um usou o lucro total, outro só a parte do acionista, outro somou trimestres. Qual está certo? O que a empresa entregou à CVM. Esta aula mostra onde está esse arquivo, e como tirar o número de lá.

### 2. O conceito: DFP e ITR (≈ 1 min 40 s)

**TELA:** um calendário de um ano. Em março: "DFP: o ano inteiro, auditada, até 3 meses depois do fim do ano". Em maio, agosto e novembro: "ITR: o trimestre, com revisão especial, até 45 dias depois". Em dezembro, um X: "não existe ITR do 4º trimestre". Rodapé: "Resolução CVM 80/2022, arts. 30 e 31".

**NARRAÇÃO:**
Toda companhia aberta entrega à CVM dois formulários com as demonstrações.
A **DFP**, demonstrações financeiras padronizadas, traz o ano inteiro. Tem o pacote completo que você estudou, com o relatório do auditor. Vai para a CVM em até três meses depois do fim do exercício. Para quem fecha o ano em dezembro, até o fim de março.
O **ITR**, informações trimestrais, traz cada trimestre. Vai em até quarenta e cinco dias depois do fim do trimestre. E tem uma diferença importante: não é auditado como a DFP. Passa por uma **revisão especial** do auditor, um trabalho mais leve.
Repare: são três ITRs por ano. O do quarto trimestre não existe; ele está escondido dentro da DFP, e você vai aprender a tirá-lo de lá.
Onde achar? Em três lugares: no site de relações com investidores da própria empresa, na consulta de documentos da CVM, e nos **dados abertos** da CVM, onde estão as demonstrações de todas as companhias em planilhas.

### 3. Exemplo real: a WEG nos arquivos da CVM (≈ 1 min 25 s)

**TELA:** a linha do índice dos dados abertos: "WEG S.A. · CD_CVM 005410 · DFP · referência 31/12/2025 · recebida em 25/02/2026". Abaixo, três linhas de ITR: "31/03/2026 · recebido 29/04/2026", "30/06/2026 · 22/07/2026", "30/09/2026 · 21/10/2026". Ao lado: "relatório do auditor: 24/02/2026 · revisões especiais: sem ressalva". Rodapé: "CVM, Dados Abertos, lidos em 15/12/2026".

**NARRAÇÃO:**
No índice dos dados abertos da CVM, cada documento entregue tem uma linha. A WEG aparece com o código CVM zero zero cinco quatro um zero.
A DFP de 2025 foi recebida em vinte e cinco de fevereiro de dois mil e vinte e seis, um dia depois do relatório do auditor. Bem antes do prazo de três meses.
Os ITRs de 2026 chegaram em vinte e nove de abril, vinte e dois de julho e vinte e um de outubro. Todos dentro dos quarenta e cinco dias, e cada um com o relatório de revisão especial do auditor, sem ressalva.
Uma empresa que entrega cedo, todo ano, não prova nada sozinha. Mas atraso na entrega é um sinal que vale anotar, como você vai ver na última aula do módulo.

### 4. O que você abre mão (≈ 30 s)

**TELA:** dois caminhos. "Site de dados pronto: rápido, mas com escolhas que você não vê (consolidado? controladores? 12 meses?)". "Arquivo da CVM: mais trabalho, mas você sabe de onde veio cada número".

**NARRAÇÃO:**
Sites de dados são rápidos e úteis para uma primeira olhada. Mas cada um faz escolhas que você não vê. O arquivo da CVM dá mais trabalho, e é o único em que você sabe exatamente de onde veio cada número. Para uma decisão, o número que vale é o da fonte.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "anote a fonte de cada número: arquivo, data, código da conta".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: todo número que você usar, anote de onde veio. O arquivo, a data e o código da conta. Daqui a um ano, você vai querer refazer a conta, e vai agradecer.

### 6. Aprofundando (≈ 5 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · DFP × ITR, em detalhe", "A2 · a consulta da CVM e o site de RI", "A3 · os dados abertos, passo a passo", "A4 · consolidado × individual", "A5 · o 4º trimestre, os 12 meses e as versões".

**NARRAÇÃO:**
Até aqui, o básico: DFP anual e auditada, ITR trimestral com revisão especial, e três lugares para achar. Agora, cinco partes: as diferenças entre os dois formulários, a consulta da CVM, os dados abertos passo a passo, consolidado e individual, e as contas do quarto trimestre e dos doze meses, com as versões.

#### A1 — DFP × ITR, em detalhe

**TELA:** uma tabela. "DFP: período = o exercício · prazo = até 3 meses (ou junto com a publicação) · auditor = auditoria completa, com opinião · traz o ano anterior para comparar". "ITR: período = o trimestre e o acumulado do ano · prazo = 45 dias · auditor = revisão especial (conclusão, não opinião) · 1º, 2º e 3º trimestres; o 4º não existe". Uma nota: "DRE do ITR: trimestre e acumulado; DFC do ITR: só acumulado no ano".

**NARRAÇÃO:**
Três diferenças práticas.
O auditor: na DFP, auditoria completa, com opinião, como na aula anterior. No ITR, revisão especial: o auditor faz perguntas e análises, e conclui se viu algo errado. É menos garantia.
O período: a DFP traz o ano e o ano anterior para comparação. O ITR traz o trimestre e o acumulado do ano, também com o mesmo período do ano anterior.
E um detalhe que engana muita gente. No ITR, a DRE vem com duas colunas, o trimestre e o acumulado. Mas a demonstração do caixa vem só acumulada. Para ter o caixa do segundo trimestre, você subtrai o primeiro do semestre.

#### A2 — A consulta da CVM e o site de RI

**TELA:** a tela de consulta de documentos da CVM, esquemática: "nome ou código da companhia → categoria do documento (DFP, ITR, Fato Relevante…) → período → lista de documentos → baixar ou ver". Ao lado, o índice dos dados abertos com a coluna do link: "cada linha aponta para o documento na consulta da CVM". E um terceiro quadro: "site de RI: release de resultados, apresentação, planilhas, e as mesmas DFP e ITR".

**NARRAÇÃO:**
O caminho mais direto para ver um documento é a consulta de documentos da CVM. Você procura a companhia pelo nome ou pelo código, escolhe a categoria, DFP ou ITR, e o período. Aparece a lista dos entregues, com data, e você abre o documento com o pacote completo, inclusive notas e relatório do auditor.
O índice dos dados abertos tem, em cada linha, o link para o mesmo documento na consulta da CVM.
E há o site de **relações com investidores**, o RI, da própria empresa. Lá ficam a DFP e o ITR, e também o **release de resultados** e a apresentação. São úteis, mas são o texto da empresa, com os números que ela quer destacar, como o EBITDA ajustado. Use para entender; confira na DFP.

#### A3 — Os dados abertos, passo a passo

**TELA:** o caminho no site: "dados.cvm.gov.br → CIA_ABERTA → DOC → DFP → DADOS → dfp_cia_aberta_2025.zip". O zip aberto: "dfp_cia_aberta_2025.csv (índice) · BPA (ativo) · BPP (passivo e PL) · DRE · DRA (resultado abrangente) · DFC_MI (caixa, indireto) · DFC_MD (caixa, direto) · DMPL · DVA · parecer · composicao_capital · cada um _con (consolidado) e _ind (individual)". Depois, uma planilha filtrada: "CD_CVM = 005410 · ORDEM_EXERC = ÚLTIMO · CD_CONTA 3.11 · Lucro/Prejuízo Consolidado do Período · VL_CONTA 6775958 · ESCALA_MOEDA MIL". Três avisos: "separador ';' e acentos em Latin-1 na importação"; "valores em milhares de reais (MIL), exceto o lucro por ação, em reais"; "ÚLTIMO = o ano do arquivo; PENÚLTIMO = o comparativo".

**NARRAÇÃO:**
Os **dados abertos** da CVM têm, para cada ano, um arquivo compactado com as demonstrações de todas as companhias.
Passo um: no site de dados abertos da CVM, entre em companhias abertas, documentos, DFP, e baixe o arquivo do ano. Para trimestres, o caminho é o mesmo, com ITR.
Passo dois: abra o pacote. Há um índice, com a lista das companhias e a data de entrega, e um arquivo por demonstração: ativo, passivo, resultado, caixa, mutações, valor adicionado, e até os relatórios dos auditores. Cada um em duas versões: consolidado e individual.
Passo três: importe na planilha. Os arquivos usam ponto e vírgula como separador e uma codificação antiga para os acentos; se aparecerem símbolos estranhos, escolha a codificação Latin-1 na importação.
Passo quatro: filtre. Pelo código CVM da empresa, pela coluna de exercício, último para o ano do arquivo ou penúltimo para o comparativo, e pelo código da conta, os mesmos que você viu no balanço e na DRE. Três ponto onze é o lucro do período, por exemplo.
E um cuidado: a coluna de escala diz "mil". Os valores estão em milhares de reais. O lucro da WEG aparece como seis milhões setecentos e setenta e cinco mil: são seis bilhões e setecentos e setenta e cinco milhões. A exceção é o lucro por ação, que vem em reais.

#### A4 — Consolidado × individual

**TELA:** duas DREs da WEG em 2025, lado a lado, R$ bilhões. "Individual (a WEG S.A., a holding): receita de vendas ≈ 0 · equivalência patrimonial 6,37 · lucro 6,38". "Consolidado (o grupo inteiro): receita 40,80 · … · lucro 6,78 · dos controladores 6,38". Uma seta ligando "6,38" e "6,38".

**NARRAÇÃO:**
O **individual** mostra a empresa sozinha, a pessoa jurídica que tem as ações na bolsa. O **consolidado** soma todas as empresas que ela controla, como se fossem uma só.
Na WEG, a diferença é gritante. A WEG S.A. é uma holding: no individual, quase não tem receita de vendas. O lucro dela vem da **equivalência patrimonial**, a parte que lhe cabe no lucro das controladas, seis vírgula três sete bilhões. O consolidado mostra o grupo inteiro: quarenta vírgula oito de receita.
E repare: o lucro do individual, seis vírgula três oito, é igual ao lucro dos controladores no consolidado. As duas visões chegam ao mesmo lucro do acionista, por caminhos diferentes.
A regra prática: para analisar o negócio, use o consolidado. O individual serve para entender a holding, e para casos em que a controladora tem dívidas ou ativos próprios relevantes.

#### A5 — O 4º trimestre, os 12 meses e as versões

**TELA:** três contas da WEG, R$ bilhões. "4º trimestre de 2025 = ano (DFP) − 9 meses (ITR de setembro de 2025): receita 40,80 − 30,56 = 10,25 · lucro 6,78 − 5,07 = 1,70 · caixa operacional 6,45 − 4,24 = 2,21". "Últimos 12 meses até set/2026 = 9 meses de 2026 + 4º tri de 2025: receita 30,47 + 10,25 = 40,72 · lucro 4,99 + 1,70 = 6,69". Depois, a Americanas: "lucro de 2021: +0,54 bi (DFP 2021, entregue em 2022) × −6,24 bi (comparativo da DFP 2022, entregue em 2023)". Etiqueta: "coluna VERSAO e o comparativo podem mudar o número".

**NARRAÇÃO:**
Duas contas que você vai fazer muitas vezes.
O quarto trimestre: pegue o ano, da DFP, e tire os nove meses, do ITR de setembro. Na WEG de 2025: receita de quarenta vírgula oito menos trinta vírgula cinco seis, dez vírgula dois cinco no quarto trimestre. Lucro: um vírgula sete. O caixa, que só vem acumulado, sai do mesmo jeito.
Os **últimos doze meses**: some o acumulado do ano corrente com o pedaço do ano anterior que falta. Em setembro de dois mil e vinte e seis: nove meses de dois mil e vinte e seis, mais o quarto trimestre de dois mil e vinte e cinco. Receita de quarenta vírgula sete, lucro de seis vírgula sete. É assim que se compara uma empresa no meio do ano sem esperar a DFP.
Por fim, as **versões**. Uma empresa pode reapresentar um documento, e o arquivo tem a coluna versão. E o comparativo do ano seguinte pode vir refeito. O caso extremo: o lucro de dois mil e vinte e um da Americanas aparece como mais meio bilhão na DFP daquele ano e como menos seis vírgula dois bilhões no comparativo do ano seguinte. Use a versão mais recente, e desconfie quando o passado muda.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, o básico: dizer onde achar e o que cada formulário traz. Depois, o aprofundamento: ler o arquivo da CVM e montar trimestre e doze meses.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Onde acho a DFP e o ITR de uma companhia aberta brasileira, qual o prazo de cada um e qual passa por auditoria completa?" A resposta. Marcas: "DFP até 3 meses; ITR em 45 dias ✓"; "ITR também é auditado ✗ (revisão especial)"; "existe ITR do 4º trimestre ✗". Lista "confira": "1 · prazos com a norma (Res. CVM 80)"; "2 · auditoria × revisão"; "3 · o 4º trimestre".

**NARRAÇÃO:**
Pergunte à IA onde achar a DFP e o ITR, os prazos e qual é auditado.
Confira três pontos. Os prazos, com a norma citada. A diferença entre auditoria e revisão especial: a IA costuma dizer que o ITR é auditado. E o quarto trimestre: se ela disser que existe um ITR dele, está errada.

#### IA2 — aprofundando com a IA

**TELA:** três pedidos com "confira". "1 · Com estas linhas do arquivo DRE_con da CVM [cole], qual o lucro dos controladores em 2025, em reais?" Confira: "usou ORDEM_EXERC = ÚLTIMO ✓; multiplicou por mil ✓; pegou o PENÚLTIMO ✗; deu o valor 'em reais' sem multiplicar ✗". "2 · Calcule o 4º trimestre: ano 5.200; 9 meses 3.700." Confira: "1.500 ✓". "3 · Últimos 12 meses até junho: 6 meses deste ano 2.900; ano passado 5.200; 6 meses do ano passado 2.500." Confira: "2.900 + 5.200 − 2.500 = 5.600 ✓; somou o ano passado inteiro ✗".

**NARRAÇÃO:**
Três pedidos.
Primeiro, cole linhas do arquivo de resultado da CVM e peça o lucro dos controladores, em reais. Os erros típicos: pegar a linha do comparativo em vez do ano, e esquecer que os valores estão em milhares.
Segundo, o quarto trimestre: ano menos nove meses.
Terceiro, os doze meses até junho: os seis meses deste ano, mais o ano passado inteiro, menos os seis primeiros meses do ano passado. A IA às vezes soma o ano passado inteiro e conta seis meses duas vezes. Refaça a conta.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a DFP traz o ano, auditado, em até três meses; o ITR traz o trimestre, com revisão especial, em quarenta e cinco dias, e o quarto trimestre sai da conta. Nos dados abertos, filtre a empresa, o exercício e a conta, e lembre que os valores estão em milhares.
Na próxima aula, com os números na mão: rentabilidade e margens, o ROE, o ROIC e a decomposição DuPont.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. É 10 de maio. Uma empresa que fecha o ano em dezembro ainda não entregou o ITR de março. Está atrasada? E a DFP do ano anterior, que ela entregou em 28 de março, estava no prazo? *(→ §2, A1)*
2. No arquivo da CVM, a linha 3.11 de uma empresa mostra VL_CONTA = 2.345.678 e ESCALA_MOEDA = MIL. Quanto é o lucro, em reais? *(→ A3)*
3. Uma empresa teve receita de R$ 9.600 mi no ano e de R$ 6.900 mi nos 9 meses até setembro. No ano seguinte, os 9 meses somam R$ 7.500 mi. Qual a receita do 4º trimestre do primeiro ano e dos últimos 12 meses até setembro do ano seguinte? *(→ A5)*

<details><summary>Respostas</summary>

1. O prazo do ITR de março é 45 dias: até 15 de maio. Em 10 de maio, **ainda não está atrasada**. A DFP em 28 de março estava **no prazo** (até 3 meses depois de 31/12). (§2, A1)
2. 2.345.678 × 1.000 = **R$ 2,35 bilhões** (R$ 2.345.678.000). (A3)
3. 4º trimestre = 9.600 − 6.900 = **R$ 2.700 mi**. Últimos 12 meses = 7.500 + 2.700 = **R$ 10.200 mi**. (A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 40 min, fora do vídeo) — o exercício do módulo

1. Escolha uma companhia aberta qualquer (como caso de estudo). Na consulta da CVM, ache a última DFP e anote a data de entrega e o tipo de opinião do auditor (A2; aula 10.5 A4).
2. Nos dados abertos, baixe o pacote da DFP do ano, importe o arquivo DRE consolidado e filtre a empresa pelo código CVM e pelo exercício "ÚLTIMO". Anote a receita (3.01), o resultado operacional (3.05) e o lucro dos controladores (3.11.01), em reais (A3).
3. Faça o mesmo no balanço (BPA e BPP: caixa, aplicações, empréstimos, PL) e na DFC (caixa operacional, capex) (A3; aula 10.2 A3; aula 10.4 A2).
4. Com o último ITR, calcule os últimos 12 meses de receita e de lucro (A5).
5. Anote, para cada número, o arquivo, a data e o código da conta (§5).

## Frase-resumo

> **A DFP traz o ano, auditado, em até três meses; o ITR traz o trimestre, com revisão especial, em 45 dias, e o 4º trimestre sai da conta. Nos dados abertos, filtre empresa, exercício e conta, e lembre que os valores estão em milhares.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| DFP | demonstrações financeiras padronizadas: o ano, auditado, entregue à CVM em até 3 meses |
| ITR | informações trimestrais: 1º, 2º e 3º trimestres, com revisão especial, em 45 dias |
| Revisão especial | trabalho mais leve do auditor sobre o ITR; conclui, não opina |
| Consulta de documentos da CVM (ENET/RAD) | onde se acham os documentos entregues por cada companhia |
| Relações com investidores (RI) | a área e o site da empresa para acionistas: releases, apresentações, documentos |
| Release de resultados | o texto da empresa sobre o trimestre; útil, mas não substitui a DFP/ITR |
| Dados abertos da CVM | as demonstrações de todas as companhias em planilhas, por ano |
| Código CVM (CD_CVM) | o número que identifica a companhia nos arquivos da CVM |
| ORDEM_EXERC | "ÚLTIMO" (o ano do arquivo) ou "PENÚLTIMO" (o comparativo) |
| Escala "MIL" | os valores estão em milhares de reais |
| Consolidado | o grupo inteiro, somando as controladas |
| Individual | a empresa sozinha; numa holding, o lucro vem da equivalência patrimonial |
| Últimos 12 meses | acumulado do ano + o pedaço do ano anterior que falta |
| Reapresentação | nova versão de um documento já entregue, que pode mudar números do passado |
