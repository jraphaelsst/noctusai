# Aula 12.2 — Economia e setor (top-down)

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 12 · Valuation básico |
| Duração-alvo | ~10,1 min de narração (≈ 1.763 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno explica a análise top-down (da economia ao setor e do setor à empresa); liga a Selic ao custo da dívida, à demanda e à taxa de desconto; liga a inflação e o câmbio à receita e à margem; calcula o efeito de uma mudança de juros sobre um valor presente e o de uma mudança do dólar sobre uma receita externa convertida em reais; mapeia um setor com as cinco forças de Porter e com o PESTLE; acha os dados (Banco Central, Focus, ITR, release); e refuta "Selic alta é ruim para toda empresa" e "real forte é bom para toda empresa brasileira". |
| Pré-requisito | Aula 12.1 (valor × preço, → aula 12.1 A1); aula 2.2 (Selic e Copom, → aula 2.2 A3, A5); aula 1.3 e 1.4 (IPCA e Focus, → aula 1.3 A5, aula 1.4 A3); aula 2.4 (juros sobem, preço cai, → aula 2.4 A4); aula 7.8 (renda ÷ taxa, → aula 7.8 §2); aula 10.3 (DRE e margens, → aula 10.3 A2); aula 10.6 (dados abertos e 12 meses); aula 10.8 (dívida líquida, → aula 10.8 A1) |
| Fontes (internas, não narradas) | GRADE 12.2 (TOP 4.2 · CFG 2 · AF1; `09` AF1) · **CVM/APIMEC, Livro TOP *Análise de Investimentos*, 2ª ed. (2025), §4.2.1–4.2.3** (análise top-down e bottom-up; indicadores macro: PIB, juros, inflação, câmbio — "a desvalorização da moeda local pode beneficiar exportadoras"), https://www.gov.br/investidor/pt-br/educacional/publicacoes-educacionais/livros-cvm/top-analise-de-investimentos/@@display-file/file (lido 2026-12-15) · **Porter, M. E., "The Five Competitive Forces That Shape Strategy", Harvard Business Review, jan/2008**, https://hbr.org/2008/01/the-five-competitive-forces-that-shape-strategy (lido 2026-12-15): rivais estabelecidos, clientes, fornecedores, entrantes potenciais e produtos substitutos · PESTLE: citado no currículo CFA 2027 (`09` §1, F8, https://www.cfainstitute.org/sites/default/files/curriculum-update-2027.pdf); a lista das seis letras é [análise] · **WEG, Release de Resultados 4T25** (25/02/2026), https://api.mziq.com/mzfilemanager/v2/d/50c1bd3e-8ac6-42d9-884f-b9d69f690602/e93d71d4-7174-addd-7179-527d63dc51ce?origin=2 (lido 2026-12-15): receita 2025 mercado interno R$ 16.504,5 mi (+1,0%), externo R$ 24.299,6 mi (+12,3%), externo em US$ 4.360,6 mi (+9,3%); dólar médio R$ 5,84 (4T24) → R$ 5,39 (4T25); 4T25: interno −12,2%, externo −0,5% em R$ e +7,8% em US$; "menor demanda de projetos de geração solar" e "conversão cambial … devido à valorização do real" · **CVM Dados Abertos**, DFP 2025 e ITR 2026 da WEG (CVM 005410), https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/dfp_cia_aberta_2025.zip e https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/ITR/DADOS/itr_cia_aberta_2026.zip (lidos 2026-12-15): receita 40,80 bi (2025) e 37,99 (2024); 9M26 30,47 × 9M25 30,56; caixa e aplicações 7,28 × empréstimos 4,59 · Selic e ciclo 2020–2026: aula 2.2 · macro de 15/12/2026 (Selic 13,75%, IPCA 12m 4,82%): brief do curso · contas de efeito de juros e de câmbio e a leitura do setor da WEG: **[análise]** · empresas inventadas (Loja, Exporta): **[exemplo]** |
| Caso real | A WEG de 2025 vista de cima: cerca de 60% da receita vem de fora do Brasil (R$ 24,3 bi de R$ 40,8 bi). No ano, o mercado externo cresceu 12,3% em reais e o interno, 1,0%. No 4º trimestre, o dólar médio caiu de R$ 5,84 para R$ 5,39, e a receita externa, que subiu 7,8% em dólares, caiu 0,5% em reais. Com mais caixa que dívida, a Selic alta pesa pouco na despesa financeira da WEG. Caso de estudo, nunca recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita do zero (GRADE: `09` AF1). Não há seção do caderno destinada a esta aula. Câmbio é explicado na hora (o módulo 13, de câmbio, vem depois). Vantagem competitiva e ROIC × custo de capital ficam para a 12.3; o custo de capital em número, para a 12.6. Decisões aplicadas por recomendação (dono avalia): D2, D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 15 s)

**TELA:** uma manchete inventada: "Copom mantém a Selic em 13,75%". Embaixo, a pergunta: "e o que isso muda no valor da WEG?". Um funil com três andares: "economia → setor → empresa".

**NARRAÇÃO:**
A Selic está em treze vírgula setenta e cinco por cento. O dólar caiu. A inflação está perto de cinco. Isso muda o valor de uma empresa? Muda, mas não do mesmo jeito para todas. Esta aula ensina a descer da economia até a planilha de uma empresa.

### 2. O conceito: de cima para baixo (≈ 1 min 5 s)

**TELA:** o funil se enche. Andar 1, "economia": "juros (Selic) · inflação (IPCA) · câmbio (dólar) · crescimento (PIB)". Andar 2, "setor": "quem compra, quem vende, quem compete, o que muda nas regras". Andar 3, "empresa": "receita · margem · dívida · taxa de desconto". Ao lado, a seta oposta, de baixo para cima: "bottom-up: começa pela empresa". Rodapé: "Livro TOP (CVM/APIMEC), §4.2".

**NARRAÇÃO:**
Analisar de cima para baixo, o que os analistas chamam de **top-down**, é começar pela economia, passar pelo setor e só então chegar à empresa.
No primeiro andar estão quatro números que você já conhece: os juros, a inflação, o câmbio, que é o preço do dólar em reais, e o crescimento da economia.
No segundo andar, o **setor**: o conjunto de empresas que vendem coisas parecidas para clientes parecidos. Ali se pergunta quem tem força para cobrar caro, quem compete com quem e que regras podem mudar.
No terceiro andar, a empresa. E a ponte entre os andares são quatro linhas da planilha: a **receita**, a **margem**, a **dívida** e a **taxa de desconto**, aquela que traz o futuro a valor presente, da aula um ponto cinco.
O caminho oposto, começar pela empresa e subir, se chama **bottom-up**. Os dois se completam. O livro de análise de investimentos da CVM e da APIMEC descreve os dois e diz que a maioria dos analistas usa os dois juntos.
A pergunta desta aula é sempre a mesma: este número da economia mexe em qual linha desta empresa, para que lado e quanto?

### 3. Exemplo real: a WEG vista de cima (≈ 1 min 5 s)

**TELA:** a receita da WEG de 2025 em duas barras, marcada "caso de estudo": "Brasil R$ 16,5 bi (+1,0%) · exterior R$ 24,3 bi (+12,3%) → exterior ≈ 60%". Um zoom no 4º trimestre: "dólar médio: R$ 5,84 → R$ 5,39 (−7,7%) · receita externa em US$: +7,8% · em R$: −0,5%". Um cartão de juros: "caixa e aplicações R$ 7,28 bi × empréstimos R$ 4,59 bi → caixa líquido". Rodapé: "WEG, release 4T25 (25/02/2026); CVM, DFP 2025".

**NARRAÇÃO:**
A WEG, de novo. Olhe a receita de dois mil e vinte e cinco pelo andar de cima.
De quarenta vírgula oito bilhões de reais, vinte e quatro vírgula três vieram de fora do Brasil. Cerca de sessenta por cento. No ano, a venda lá fora cresceu doze por cento em reais. No Brasil, um por cento.
Agora o câmbio. No último trimestre do ano, o dólar médio caiu de cinco e oitenta e quatro para cinco e trinta e nove. Em dólares, a receita de fora subiu quase oito por cento. Convertida em reais, caiu meio por cento. A empresa vendeu mais, e a conta em reais mostrou menos. A própria WEG explicou assim no relatório do trimestre: menos projetos de energia solar no Brasil e a conversão do câmbio.
E os juros? A WEG tem mais dinheiro em caixa do que deve. Com a Selic alta, a dívida custa mais, mas o caixa também rende mais. Para ela, a Selic pesa pouco na despesa financeira.
Três números da economia, três efeitos diferentes. É isso que a análise de cima para baixo organiza.

### 4. O que você abre mão (≈ 20 s)

**TELA:** uma lupa sobre a economia, com o aviso: "previsão de economista erra". Dois cartões: "o top-down diz para que lado o vento sopra, não quanto vale a empresa" · "a empresa certa pode ir bem no setor errado, e o contrário".

**NARRAÇÃO:**
O que você abre mão: ninguém acerta a Selic ou o dólar de daqui a três anos, nem os economistas. A análise de cima para baixo não serve para adivinhar. Serve para saber de que números a empresa depende, e o que acontece com ela se eles mudarem. E ela não substitui olhar a empresa: dentro de um setor ruim, pode haver uma empresa boa.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "para cada empresa, uma linha: 'esta empresa ganha quando… e perde quando…'".

**NARRAÇÃO:**
Um hábito, raciocínio nosso: antes de qualquer conta, escreva uma frase. Esta empresa ganha quando os juros caem, o dólar sobe ou a economia cresce? E perde quando? Se você não consegue escrever essa frase, ainda não entendeu o negócio.

### 6. Aprofundando (≈ 5 min 20 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · juros", "A2 · inflação e câmbio", "A3 · as cinco forças", "A4 · PESTLE e o mapa do setor", "A5 · onde achar, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: da economia ao setor, do setor à empresa. Agora, cinco partes: os três caminhos dos juros, a inflação e o câmbio nas contas, as cinco forças de um setor, a lista PESTLE, e onde achar os dados, com as crenças erradas.

#### A1 — Juros: da Selic à dívida, à demanda e à taxa de desconto

**TELA:** a Selic no topo, com três setas. "1 · dívida: Loja S.A. [exemplo] deve R$ 1 bi a CDI + 2% → com o CDI +1 ponto, paga R$ 10 mi a mais por ano · a WEG, com caixa líquido, quase não sente (aula 10.8 A1)". "2 · demanda: crédito mais caro → menos compras financiadas e menos investimento das indústrias". "3 · taxa de desconto: renda de R$ 10 por ano para sempre, ÷ 15% = R$ 66,67 · ÷ 16% = R$ 62,50 → −6%". Rodapé: "aula 2.2 A3 · aula 2.4 A4 · aula 7.8 §2".

**NARRAÇÃO:**
A Selic chega à empresa por três caminhos.
O primeiro é a **dívida**. Uma empresa inventada, a Loja, deve um bilhão de reais a CDI mais dois por cento. Se o CDI sobe um ponto, ela paga dez milhões a mais de juros por ano, e o lucro cai. Quanto mais dívida líquida, a da aula dez ponto oito, mais a Selic dói. A WEG, com caixa líquido, quase não sente.
O segundo é a **demanda**. Juros altos encarecem o crédito: menos gente compra carro e casa financiados, e as indústrias adiam investimentos. Você viu na aula dois ponto dois que esse efeito demora meses para aparecer. Empresas que vendem bens caros, comprados a prazo, sentem mais.
O terceiro vale para todas: a **taxa de desconto**. Quando a renda fixa paga mais, você exige mais de qualquer investimento com risco. Na aula dois ponto quatro, o aluguel dividido pela taxa: com a mesma conta, uma renda de dez reais por ano para sempre vale sessenta e seis e sessenta e sete a quinze por cento, e sessenta e dois e cinquenta a dezesseis. Um ponto a mais de taxa, seis por cento a menos de valor, sem a empresa mudar nada.

#### A2 — Inflação e câmbio na receita e na margem

**TELA:** dois quadros. "Inflação: preço sobe → receita sobe junto? só se a empresa consegue repassar · custo sobe antes do preço → margem aperta (aula 10.3 A2)". "Câmbio [exemplo]: a Exporta S.A. vende US$ 100 mi por ano · dólar a R$ 5,80 → R$ 580 mi · dólar a R$ 5,30 → R$ 530 mi (−8,6%) · se metade dos custos é em reais, a margem cai mais que a receita". Embaixo, a WEG: "receita externa ≈ 60% · fábricas também fora do Brasil: parte do custo já está em moeda estrangeira [análise]".

**NARRAÇÃO:**
A **inflação** mexe na receita e no custo. Se a empresa consegue subir os preços junto com a inflação, a receita cresce em reais e o lucro acompanha. Se o custo sobe antes e ela não consegue repassar, a margem aperta. A pergunta é: quem manda no preço, a empresa ou o cliente? A próxima parte ajuda a responder.
O **câmbio** é o preço do dólar em reais. Para quem vende lá fora, ele muda a receita convertida. Um exemplo inventado: a Exporta vende cem milhões de dólares por ano. Com o dólar a cinco e oitenta, são quinhentos e oitenta milhões de reais. Com o dólar a cinco e trinta, quinhentos e trinta. A empresa vendeu o mesmo, e a receita em reais caiu oito vírgula seis por cento.
E a margem? Depende de onde está o custo. Se os custos são em reais e a receita em dólares, o real forte aperta a margem mais do que a receita. Se a empresa também produz lá fora, parte do custo cai junto, e o efeito na margem é menor. A WEG tem fábricas fora do Brasil; parte dessa proteção ela já tem, na nossa leitura.
Para quem importa o que vende, o efeito é o contrário: real forte ajuda.

#### A3 — As cinco forças de Porter

**TELA:** um pentágono com a empresa no meio. Cinco setas: "rivais estabelecidos · clientes · fornecedores · entrantes potenciais · substitutos". Ao lado, um cartão com a pergunta de cada força: "rivais: guerra de preço?" · "clientes: poucos e grandes, podem trocar fácil?" · "fornecedores: poucos, insumo crítico?" · "entrantes: é caro e demorado entrar?" · "substitutos: outra coisa faz o mesmo serviço?". Rodapé: "Porter, Harvard Business Review, jan/2008".

**NARRAÇÃO:**
Michael Porter, professor de Harvard, resumiu num artigo o que decide quanto um setor consegue lucrar. São cinco forças.
Os **rivais** que já estão no mercado: se brigam por preço, todo mundo lucra menos.
Os **clientes**: se são poucos e grandes, ou se trocam de fornecedor com facilidade, eles apertam o preço.
Os **fornecedores**: se são poucos e o insumo é crítico, eles ficam com parte do lucro.
Os **entrantes**: se é barato entrar, o lucro alto atrai concorrentes até sumir.
E os **substitutos**: outro produto que resolve o mesmo problema põe um teto no preço.
Quanto mais fracas as cinco forças, mais o setor consegue lucrar por muito tempo. A aula seguinte usa isso para medir a vantagem de uma empresa.

#### A4 — PESTLE e o mapa do setor

**TELA:** seis letras em linha, cada uma com um exemplo: "P · político: tarifas de importação, programas de governo" · "E · econômico: juros, inflação, câmbio (A1, A2)" · "S · social: hábitos, demografia" · "T · tecnológico: uma tecnologia nova muda o produto" · "L · legal: regras do setor, impostos" · "E · ambiental: eficiência energética, transição de energia". Embaixo, um "mapa do setor" da WEG, marcado "[análise]", com uma linha por força e por letra: "clientes: indústrias e concessionárias de energia, muitos · fornecedores: aço e cobre, preço de commodity · entrantes: fábricas, escala e certificações pesam · E ambiental: eficiência energética e transmissão ajudam · P: comércio internacional instável (release 4T25)".

**NARRAÇÃO:**
As cinco forças olham para dentro do setor. Para olhar o ambiente em volta, os analistas usam uma lista de seis letras, o **PESTLE**: político, econômico, social, tecnológico, legal e ambiental.
Para cada letra, a pergunta é a mesma: que mudança, nessa área, mexe na receita, na margem ou no risco deste setor? Uma tarifa de importação nova, por exemplo, é política e pode mudar o preço de um concorrente de fora. Uma regra ambiental pode criar demanda para um produto, ou acabar com outro.
Juntando as duas listas, você monta o **mapa do setor**. Na tela, um mapa curto da WEG, leitura nossa: clientes numerosos, insumos com preço de commodity, entrada cara por causa de fábricas e escala, e a transição de energia como vento a favor. E um risco que a própria empresa citou no relatório: a instabilidade do comércio internacional.
O mapa não dá um número. Ele diz quais premissas da sua planilha merecem mais cuidado.

#### A5 — Do macro à planilha: onde achar, e as crenças erradas

**TELA:** uma tabela de onde achar: "Selic: Banco Central, Copom e SGS (aula 2.2 A5) · IPCA: IBGE e SGS (aula 1.3 A5) · expectativas: Relatório Focus (aula 1.4 A3) · receita da empresa por trimestre: ITR nos dados abertos da CVM (aula 10.6) · receita por mercado e comentário do câmbio: release de resultados, no site de RI". Depois, três frases que ganham ✗: "Selic alta é ruim para toda empresa" → "a WEG, com caixa líquido, até recebe mais juros (§3)". "Real forte é bom para toda empresa brasileira" → "a Exporta perde 8,6% da receita (A2)". "Economia ruim = ação ruim" → "60% da receita da WEG vem de fora (§3)".

**NARRAÇÃO:**
Onde achar. A Selic e o calendário do Copom estão no Banco Central. O IPCA, no IBGE e nas séries do Banco Central. As expectativas do mercado, no Relatório Focus. A receita da empresa, trimestre a trimestre, nos ITRs dos dados abertos da CVM, como na aula dez ponto seis. E a receita por mercado, com o comentário sobre o câmbio, no relatório de resultados que a empresa publica no site de relações com investidores.
Um jeito de pôr na planilha: uma coluna com a receita de cada trimestre, ao lado do IPCA, da Selic e do dólar médio do mesmo período. Você não vai achar uma fórmula, mas vai ver em que época a receita andou junto com quê.
As crenças erradas.
"Selic alta é ruim para toda empresa." Para quem deve muito, é. Para quem tem caixa líquido, como a WEG, o caixa rende mais. O que vale para todas é só a taxa de desconto maior.
"Real forte é bom para toda empresa brasileira." Para quem importa, ajuda. Para quem exporta, a receita em reais encolhe, como na Exporta.
"Economia brasileira ruim, ação ruim." Depende de onde a empresa vende. Sessenta por cento da receita da WEG vêm de fora.

### 7. Com a IA (≈ 1 min 15 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, o mapa de cima para baixo de uma empresa. Depois, as contas de juros e de câmbio e o mapa do setor.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Para a empresa X, diga como a Selic, o IPCA e o dólar afetam a receita, a margem, a dívida e a taxa de desconto. Use só os números que eu colar do relatório de resultados e da DFP, com a data." Marcas: "separou os três caminhos dos juros ✓" · "disse 'Selic alta é ruim para empresas' sem olhar a dívida ✗" · "usou um percentual de receita externa que não estava no texto colado ✗". Lista "confira": "1 · a dívida líquida entrou?" · "2 · receita externa com fonte e data?" · "3 · a frase 'ganha quando… perde quando…' está lá?".

**NARRAÇÃO:**
Cole os números do relatório da empresa e peça a análise de cima para baixo. Exija que ela use só o que você colou, com a data.
Confira três coisas. Ela olhou a dívida líquida antes de dizer que a Selic alta prejudica? A fatia da receita de fora tem fonte, ou foi inventada? E ela terminou com a frase "esta empresa ganha quando… e perde quando…"?

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Uma empresa vende US$ 250 mi por ano lá fora e tem 70% dos custos em reais. Se o dólar médio cair de R$ 5,60 para R$ 5,10, o que acontece com a receita em reais e com a margem?" Confira: "receita externa: R$ 1.400 mi → R$ 1.275 mi (−8,9%) ✓" · "disse que a margem cai na mesma proporção da receita ✗ (cai mais, com custo em reais)". "2 · Monte as cinco forças e o PESTLE do setor desta empresa, citando a fonte de cada afirmação." Confira: "cinco forças com os nomes certos ✓" · "afirmação sem fonte marcada como fato ✗ → marque como análise".

**NARRAÇÃO:**
Dois pedidos.
O primeiro, a conta do câmbio da parte A2. Duzentos e cinquenta milhões de dólares a cinco e sessenta são um bilhão e quatrocentos milhões de reais; a cinco e dez, um bilhão, duzentos e setenta e cinco. Menos oito vírgula nove por cento. O erro típico da IA é dizer que a margem cai na mesma proporção. Com setenta por cento do custo em reais, o custo não cai junto, e a margem cai mais.
O segundo, o mapa do setor. A IA conhece as cinco forças e o PESTLE. O risco está em outro lugar: ela escreve opiniões sobre o setor com tom de fato. Peça a fonte de cada afirmação e marque como análise o que não tiver.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a análise de cima para baixo liga a economia ao setor e o setor à empresa. Juros, inflação e câmbio mexem na receita, na margem, na dívida e na taxa de desconto, e cada empresa sente de um jeito. As cinco forças e o PESTLE dizem quanto o setor consegue lucrar e o que pode mudar.
Na próxima aula, a pergunta passa para a empresa: ela tem uma vantagem que os concorrentes não conseguem copiar?

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Duas empresas: A deve R$ 3 bi a CDI + 1,5% e tem R$ 0,5 bi em caixa; B tem R$ 2 bi em caixa e nenhuma dívida. O CDI sobe 2 pontos. Qual sente mais no resultado financeiro, e quanto, por ano, para A? *(→ A1)*
2. Uma empresa vende US$ 80 milhões por ano lá fora. O dólar médio vai de R$ 5,50 para R$ 6,00. O que acontece com essa receita em reais? Quem perderia com esse mesmo movimento? *(→ A2, A5)*
3. Você analisa uma empresa cujos clientes são três grandes montadoras e cujo insumo principal vem de um único fornecedor. Que duas forças de Porter isso acende, e o que elas fazem com a margem? *(→ A3)*

<details><summary>Respostas</summary>

1. **A**: a dívida líquida é R$ 2,5 bi; com 2 pontos a mais, ≈ **R$ 60 mi** a mais de juros sobre a dívida (3 bi × 2%), menos ≈ R$ 10 mi a mais de rendimento do caixa (0,5 bi × 2%) ≈ R$ 50 mi. B tem caixa líquido: recebe mais juros. (A1)
2. US$ 80 mi × 5,50 = R$ 440 mi → × 6,00 = **R$ 480 mi (+9,1%)**. Perde com o dólar subindo quem importa o que vende ou tem dívida em dólar sem receita em dólar. (A2, A5)
3. **Clientes** fortes (poucos e grandes) e **fornecedor** forte (único, insumo crítico): os dois apertam a margem por lados opostos, um pelo preço de venda, outro pelo custo. (A3)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 25 min, fora do vídeo)

1. Escolha uma companhia aberta (como caso de estudo). Nos dados abertos da CVM, tire a receita líquida de cada trimestre dos últimos dois anos, usando ITR e DFP (→ aula 10.6).
2. Ao lado, ponha a meta Selic, o IPCA de 12 meses (→ aula 2.2 A5, aula 1.3 A5) e, se a empresa vende fora, a receita externa e o comentário de câmbio do relatório de resultados (A5).
3. Escreva a frase "esta empresa ganha quando… e perde quando…" e faça o mapa do setor: uma linha para cada força de Porter e para cada letra do PESTLE, marcando o que é fato (com fonte) e o que é análise sua (A3, A4).

## Frase-resumo

> **Analise de cima para baixo: juros, inflação e câmbio mexem na receita, na margem, na dívida e na taxa de desconto de cada empresa de um jeito; as cinco forças e o PESTLE dizem quanto o setor consegue lucrar e o que pode mudar.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Top-down | análise que começa pela economia, passa pelo setor e chega à empresa |
| Bottom-up | análise que começa pela empresa; complementa o top-down |
| Setor | conjunto de empresas que vendem coisas parecidas para clientes parecidos |
| Câmbio | o preço de uma moeda estrangeira (aqui, o dólar) em reais |
| Real forte (valorizado) | o dólar compra menos reais; a receita em dólar vale menos em reais |
| Repasse de preço | subir o preço de venda quando o custo sobe |
| Taxa de desconto | a taxa que traz o fluxo futuro a valor presente; sobe com os juros |
| Cinco forças de Porter | rivais, clientes, fornecedores, entrantes e substitutos: o que decide o lucro de um setor |
| Entrante | empresa que pode entrar no setor atraída pelo lucro |
| Substituto | outro produto que resolve o mesmo problema e limita o preço |
| PESTLE | lista do ambiente: político, econômico, social, tecnológico, legal e ambiental |
| Mapa do setor | as cinco forças e o PESTLE de um setor numa página, com fato e análise separados |
| Release de resultados | relatório que a empresa publica com os números e o comentário do trimestre |
