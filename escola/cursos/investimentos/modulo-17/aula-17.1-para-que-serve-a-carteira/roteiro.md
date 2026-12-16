# Aula 17.1 — Para que serve a carteira: renda, proteção e crescimento

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 17 · Estratégias e composição de carteiras |
| Duração-alvo | ~9,9 min de narração (≈ 1.731 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno diferencia as três **finalidades** de uma carteira — **renda** (dinheiro que cai todo mês para gastar), **proteção** (guardar o poder de compra e evitar a perda grande) e **crescimento** (o patrimônio maior, em termos reais, daqui a muitos anos) — pelo **objetivo**, pelo **prazo** e pelo **risco que mais dói**; diz que a **estratégia** é a forma de chegar à finalidade, a **composição** é o que e quanto, a **política** é o documento que registra tudo, e o **estilo** (ex.: "investir em valor") é um jeito de escolher ativos, não uma finalidade; separa as finalidades de uma mesma pessoa; e mede cada finalidade com a sua própria medida de sucesso, sem cair em "a melhor carteira é a que rendeu mais". |
| Pré-requisito | Aula 0.6 (objetivo com o quê, quanto e quando; prazo decide o tipo de investimento → aula 0.6 §2, A3, A4), aula 2.5 (o triângulo liquidez, risco, rentabilidade → aula 2.5 §2), aula 9.1 (política, estratégia, tese e recomendação → aula 9.1 A1); usa a taxa real (→ aula 1.4 §2) e o retorno total de um índice (→ aula 11.7 A3) |
| Fontes (internas, não narradas) | GRADE 17.1 ("diferenciar as três finalidades pelo objetivo, pelo prazo e pelo risco, e dizer que a estratégia é a forma de chegar à finalidade"; C-Pro I 1.9 · C-Pro I 4.7; vem de `00` "Várias estratégias", `07` §1–§2, v0 14.1) · `00-visao.md` ("várias estratégias para o cliente escolher: renda/dividendos (mais volátil, paga mais), proteção de patrimônio (estável, talvez dolarizada), outras depois") · `07-tese-de-investimento.md` §2 (política × estratégia × tese × recomendação; estratégia = "o como, genérico" [análise]) · **CFA Institute, *Elements of an Investment Policy Statement for Individual Investors*, mai/2010**, https://rpc.cfainstitute.org/-/media/documents/article/position-paper/investment-policy-statement-individual-investors.pdf (lido 2026-12-16): seção 3a "Describe the overall investment objective", 3b "State the return, distribution, and risk requirements" · **Carteira histórica do M17** (fev/2025–nov/2026, 22 meses): **B3, COTAHIST** 2025 e 2026, https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2025.ZIP e https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2026.ZIP (lidos 2026-12-16; fechamento do último pregão de cada mês: BOVA11 R$ 123,00 → 175,97; XFIX11 R$ 10,77 → 13,03; IVVB11 R$ 394,15 → 460,85) · **BCB/SGS** 4391 (CDI mensal), 433 (IPCA mensal), 1 (dólar PTAX: R$ 5,8301 em 31/01/2025 → R$ 5,5501 em 30/11/2026), https://api.bcb.gov.br/dados/serie/bcdata.sgs.4391/dados?formato=json&dataInicial=01/01/2025&dataFinal=31/12/2026 · https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json&dataInicial=01/01/2025&dataFinal=31/12/2026 · https://api.bcb.gov.br/dados/serie/bcdata.sgs.1/dados?formato=json&dataInicial=01/01/2025&dataFinal=14/12/2026 (lidos 2026-12-16) · acumulados, retornos reais e piores meses: **[análise]**, conta nossa (retorno de preço; CDI bruto) · investidores Bia, Seu Jorge e Duda: **[exemplo]** · Da prática: **[análise]** |
| Caso real | **Os mesmos 22 meses, cinco resultados** (fev/2025–nov/2026, casos de estudo, não recomendação): CDI +27,6% (real +17,4%), ETF do Ibovespa (BOVA11) +43,1% (real +31,6%, mas com um mês de −10,2% em out/2026), ETF do IFIX (XFIX11) +21,0% (cota), ETF do S&P 500 em reais (IVVB11) +16,9%, dólar −4,8% (real −12,5%). Cada um "ganhou" para uma finalidade e "perdeu" para outra. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-16): primeira versão (era a v0 14.1, "três objetivos"; GRADE: `00`, `07` §1–§2 e "a escrever"). Primeira aula do único módulo que ensina estratégia (GRADE v1). **Promessas cumpridas:** aula 0.1 (estratégia só no M17) → esta aula inteira; aula 9.1 (estratégia e política, "módulo de estratégias") → §2, A2; aula 0.6 (meta → finalidade) → A3; módulo 12 (README: "investir em valor" como estratégia, só menção) → A2 (estilo ≠ finalidade). **Decisões aplicadas por recomendação (dono avalia):** GRADE D6 (Com a IA), D7 (Da prática [análise]), D11 (carteira só no fim); plano do M17: os três investidores do fio condutor e a carteira histórica de 22 meses. A Bia é a mesma do módulo 0 (metas da aula 0.6 A1), agora com a reserva pronta, as metas com data já separadas e R$ 150 mil sem data [exemplo]. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 25 s)

**TELA:** três pessoas lado a lado, cada uma com a mesma pergunta num balão: "qual é a melhor carteira?". Etiquetas: "Bia, 34 · R$ 150 mil", "Seu Jorge, 62 · R$ 900 mil", "Duda, 26 · R$ 1.500 por mês". Rodapé: "pessoas inventadas [exemplo]".

**NARRAÇÃO:**
Três pessoas fazem a mesma pergunta: qual é a melhor carteira?
A pergunta está errada. Antes de "qual", vem "para quê". A Bia quer dinheiro caindo todo mês. O Seu Jorge quer não perder o que juntou a vida inteira. A Duda quer chegar aos cinquenta anos com muito mais do que tem hoje.
Três finalidades, três carteiras diferentes. Este é o último módulo do curso, e ele começa aqui: para que serve uma carteira.

### 2. O conceito: três finalidades, e a estratégia é o caminho (≈ 2 min)

**TELA:** três colunas. "**Renda** · objetivo: dinheiro todo mês para gastar · prazo: começa agora e não tem fim marcado · o que mais dói: a renda cair". "**Proteção** · objetivo: guardar o poder de compra · prazo: qualquer um · o que mais dói: a perda grande, que não volta". "**Crescimento** · objetivo: patrimônio maior, descontada a inflação, daqui a muitos anos · prazo: longo · o que mais dói: perder a chance de crescer". Embaixo, uma seta: "finalidade (para quê) → estratégia (o como) → composição (o que e quanto)".

**NARRAÇÃO:**
Uma **carteira** é o conjunto dos seus investimentos, visto como uma coisa só. E toda carteira existe para alguma coisa. Essa coisa é a **finalidade**. Há três grandes.
A primeira é a **renda**: dinheiro que cai todo mês, ou todo trimestre, para você gastar. O prazo começa agora e não tem fim marcado. E o que mais dói não é o preço cair: é a renda cair.
A segunda é a **proteção**: guardar o poder de compra do que você já juntou. O que mais dói é a perda grande, aquela que não volta.
A terceira é o **crescimento**: ter, daqui a muitos anos, um patrimônio bem maior, descontada a inflação. O prazo é longo. Você aceita ver o valor subir e descer no caminho; o que dói é perder a chance de crescer.
Repare que cada finalidade se define por três coisas que você já conhece: o objetivo, o prazo, da aula zero seis, e o risco, do triângulo da aula dois cinco.
E a **estratégia**? É a forma de chegar à finalidade. "Renda mensal com fundos imobiliários" é uma estratégia para a finalidade renda. "Parte do dinheiro em dólar" é uma estratégia para a proteção. A estratégia escolhe o tipo de ativo; a **composição** diz o que entra e quanto de cada um. A finalidade vem antes de tudo.

### 3. Exemplo real: os mesmos 22 meses, cinco resultados (≈ 1 min 45 s)

**TELA:** uma tabela "31/01/2025 → 30/11/2026 · 22 meses". Colunas: "acumulado", "descontada a inflação (IPCA 8,75%)", "pior mês". Linhas: "CDI · +27,6% · +17,4% · +0,96%". "BOVA11 (ETF do Ibovespa) · +43,1% · +31,6% · −10,2% (out/2026)". "XFIX11 (ETF do IFIX) · +21,0% · +11,3% · −2,6% (out/2026)". "IVVB11 (ETF do S&P 500, em reais) · +16,9% · +7,5% · −8,7% (mar/2025)". "Dólar (PTAX) · −4,8% · −12,5% · −5,0% (jan/2026)". Rodapé: "B3, COTAHIST; BCB/SGS 4391, 433 e 1 · retorno de preço da cota; CDI bruto, antes do IR · conta nossa [análise] · casos de estudo, não recomendação".

**NARRAÇÃO:**
Vamos olhar um período real: do fim de janeiro de 2025 ao fim de novembro de 2026, vinte e dois meses.
O CDI, a taxa de referência da renda fixa, acumulou vinte e sete vírgula seis por cento, antes do imposto. O ETF do Ibovespa, um fundo que copia o índice das ações, subiu quarenta e três. O ETF do índice de fundos imobiliários subiu vinte e um. O ETF que copia as ações americanas, cotado em reais, subiu dezessete. E o dólar caiu quase cinco por cento.
Descontada a inflação, com a conta da aula um quatro, o Ibovespa ganhou trinta e um e meio por cento de poder de compra; o dólar perdeu doze e meio.
Qual foi o melhor? Para a Duda, que busca crescimento e tem trinta anos pela frente, o Ibovespa foi o melhor desses meses. Mas ele teve um mês de menos dez por cento, em outubro de 2026. Para o Seu Jorge, que não quer sustos, esse mês conta muito.
E a parte em dólar? Nesses meses, ela perdeu. Mas ela não estava lá para ganhar: estava para proteger contra uma queda do real. Seguro que não foi usado não é seguro ruim.
E a Bia? Para ela, o número que importa nem está nesta tabela: é quanto caiu na conta, mês a mês. Vinte e dois meses é pouco tempo, e nenhum desses resultados se repete por obrigação. A lição é outra: "melhor" só existe depois de dizer para quê.

### 4. O que você abre mão (≈ 30 s)

**TELA:** um triângulo com os três cantos "renda", "proteção", "crescimento" e um ponto no meio. Três setas mostram o ponto puxado para um canto e se afastando dos outros dois.

**NARRAÇÃO:**
O que você abre mão. As três finalidades brigam, como o triângulo da aula dois cinco. Renda alta hoje costuma vir de ativos que distribuem quase tudo, e crescem pouco. Proteção custa retorno: o seguro tem preço. E crescimento pede aceitar quedas no caminho. Escolher uma finalidade é aceitar ir pior nas outras, de propósito.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "antes de escolher qualquer ativo, escreva a finalidade numa frase, com número e data".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: antes de olhar qualquer ativo, escreva a finalidade numa frase, com número e data. "Mil reais por mês, isentos, até 2030." Quem não escreve acaba escolhendo pelo que rendeu mais no ano passado.

### 6. Aprofundando (≈ 5 min 30 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · as três finalidades pelo objetivo, pelo prazo e pelo risco", "A2 · finalidade, estratégia, composição e política", "A3 · uma pessoa, várias finalidades", "A4 · cada finalidade com a sua medida de sucesso", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: três finalidades, e a estratégia como caminho. Agora, cinco partes: as finalidades em detalhe, os nomes que o módulo vai usar, uma pessoa com várias finalidades, como medir cada uma, e as crenças erradas.

#### A1 — As três finalidades pelo objetivo, pelo prazo e pelo risco

**TELA:** uma tabela de três linhas e quatro colunas. Colunas: "objetivo em número", "prazo", "o risco que mais dói", "o que costuma servir (só o tipo)". "Renda · R$ por mês (ex.: R$ 1.000, isentos) · começa já; sem fim · corte da renda; inflação comendo a renda · ativos que distribuem (FII, ações pagadoras, títulos com cupom)". "Proteção · manter o poder de compra do patrimônio (em reais e, às vezes, em dólar) · qualquer um · a perda grande e permanente · renda fixa atrelada à inflação, parte em moeda forte, menos concentração". "Crescimento · patrimônio real no fim do prazo (ex.: R$ X de hoje em 2056) · longo (mais de 5 anos, aula 0.6) · ficar para trás da régua · ativos que reinvestem o lucro (ações), reinvestir tudo". Rodapé: "CFA IPS (2010), 3a e 3b: objetivo, e exigências de retorno, distribuição e risco · tipos, não nomes".

**NARRAÇÃO:**
Cada finalidade, com as três perguntas.
**Renda.** O objetivo se escreve em reais por mês. O prazo começa já e não tem data de fim. O risco que mais dói é a renda cair, ou a inflação ir comendo a renda aos poucos. O que costuma servir são ativos que distribuem: fundos imobiliários, ações que pagam dividendos, títulos que pagam juros periódicos.
**Proteção.** O objetivo é manter o poder de compra do que já existe, às vezes também em dólar. O prazo pode ser qualquer um. O risco que mais dói é a perda grande e permanente. O que costuma servir é renda fixa atrelada à inflação, uma parte em moeda forte, e nada concentrado.
**Crescimento.** O objetivo é um patrimônio real no fim de um prazo longo. O risco que mais dói é ficar para trás. Servem ativos que reinvestem o lucro, como ações, e a regra de reinvestir tudo o que entra.
O instituto que forma os analistas CFA, no guia de política de investimento para pessoas físicas, pede exatamente isso: o objetivo geral, e as exigências de retorno, de **distribuição**, que é a renda, e de risco. Repare: a tabela fala em tipos de ativo, nunca em nomes.

#### A2 — Finalidade, estratégia, composição e política: os nomes

**TELA:** uma escada de cinco degraus, de cima para baixo. "Finalidade · para quê · ex.: renda". "Estratégia · o como, genérico · ex.: renda mensal com FII". "Composição · o que entra e quanto · ex.: 70% FII, 30% renda fixa". "Política de investimento · o documento que registra tudo isso, com limites e regras". "Tese · o porquê de cada ativo (módulo 9) e, no fim deste módulo, da carteira inteira". Ao lado, separado: "Estilo · um jeito de escolher ativos · ex.: 'investir em valor', 'dividendos' · não é finalidade". Rodapé: "aula 9.1 A1; `07` §2".

**NARRAÇÃO:**
O módulo usa cinco nomes, e você já viu três deles na aula nove um.
A **finalidade** é o para quê. A **estratégia** é o como, genérico: "renda mensal com fundos imobiliários". A **composição** é o que entra e quanto: setenta por cento em fundos, trinta em renda fixa, por exemplo. A **política de investimento** é o documento que registra tudo isso, com limites e regras; ela fecha o módulo. E a **tese** é o porquê de cada ativo, como no módulo nove; perto do fim deste módulo, ela vale para a carteira inteira.
Um sexto nome confunde muita gente: o **estilo**. "Investir em valor", que é comprar o que parece barato perto do valor estimado, como no módulo doze, ou "investir em dividendos" são jeitos de escolher ativos. Eles não dizem para quê. Um investidor em valor pode buscar crescimento; outro, renda. O estilo vem depois da finalidade.

#### A3 — Uma pessoa, várias finalidades

**TELA:** a lista de metas da Bia, na versão deste módulo [exemplo]: a mesma lista da aula 0.6, agora com a reserva pronta, o dinheiro das metas com data já separado e R$ 150 mil sem data juntados: "reserva de emergência · pronta · não é finalidade da carteira: é a condição para ter uma (aula 0.4)". "Entrada do apartamento · dez/2031 · meta com data → proteção do valor até a data". "Renda de R$ 1.000 por mês, isenta · a partir de agora · renda". "Renda extra na aposentadoria · 2051 · até lá, crescimento; depois, renda". Cada meta ganha um pote separado, com a etiqueta da finalidade.

**NARRAÇÃO:**
Quase ninguém tem uma finalidade só. Lembra das metas da Bia, na aula zero seis? Neste módulo, imagine a Bia com a reserva pronta, o dinheiro das metas com data já separado, e mais cento e cinquenta mil reais juntados, sem data. Os valores são de exemplo.
A reserva de emergência não é uma finalidade da carteira. Ela é a condição para ter uma carteira, como a aula zero quatro mostrou.
A entrada do apartamento, em 2031, é uma meta com data. Para ela, a finalidade é proteção: o dinheiro precisa estar lá, inteiro, na data.
A renda de mil reais por mês é a finalidade renda.
E a renda extra da aposentadoria, por volta de 2051, é crescimento até lá: o pote precisa crescer antes de virar renda.
Cada meta pede um pote, com a sua finalidade e a sua régua. Misturar os potes é o erro mais comum: usar o dinheiro da entrada do apartamento para "render mais" em renda variável. A próxima aula mostra como o seu perfil limita esses potes, e a aula seguinte, como empilhá-los em camadas.

#### A4 — Cada finalidade com a sua medida de sucesso

**TELA:** três painéis, cada um com a sua medida e um número da carteira histórica. "Renda → quanto caiu por mês, descontada a inflação, e quantos meses ficaram abaixo do alvo". "Proteção → o pior mês e a maior queda a partir do topo; retorno real ≥ 0, em reais e, se for o caso, em dólar · ex.: dólar −12,5% real em 22 meses; CDI nenhum mês negativo". "Crescimento → patrimônio real no fim, comparado com a régua de longo prazo (Tesouro IPCA+, aula 3.10) · ex.: BOVA11 +31,6% real; CDI +17,4% real". Um alerta: "22 meses ≠ 'longo prazo'". Rodapé: "conta nossa [análise]; o módulo volta à medição com o benchmark".

**NARRAÇÃO:**
Se as finalidades são diferentes, o placar também é.
Para a **renda**, a medida é quanto caiu na conta por mês, descontada a inflação, e quantos meses ficaram abaixo do alvo. O preço da cota entra pouco nessa conta.
Para a **proteção**, a medida é o pior momento: o pior mês e a maior queda a partir do topo. E se o poder de compra ficou de pé. Nos vinte e dois meses, o CDI não teve nenhum mês negativo; o dólar perdeu doze e meio por cento de poder de compra, porque o real se fortaleceu. Para quem queria proteção contra uma queda do real, isso foi o custo do seguro, não um fracasso.
Para o **crescimento**, a medida é o patrimônio real no fim do prazo, comparado com a régua de longo prazo da aula três dez, o Tesouro atrelado à inflação. O Ibovespa ganhou trinta e um e meio por cento real; o CDI, dezessete.
Um cuidado: vinte e dois meses não são longo prazo. A medida certa, num prazo curto, pode dar a resposta errada. O módulo volta a isso quando escolher com o que comparar a carteira.

#### A5 — As crenças erradas

**TELA:** quatro frases que ganham ✗. "'A melhor carteira é a que mais rendeu'". "'Renda e crescimento são a mesma coisa'". "'Proteger é não correr risco nenhum'". "'Estratégia é escolher os ativos certos'". Ao lado de cada uma, o número que a derruba: "BOVA11 +43% com um mês de −10%"; "FII distribui 95% do resultado (aula 6.6 A1)"; "CDI: risco de inflação (aula 2.6 A4); dólar −12,5% real"; "a finalidade vem antes".

**NARRAÇÃO:**
Quatro crenças erradas.
"A melhor carteira é a que mais rendeu." Rendeu mais para quem? O Ibovespa ganhou quarenta e três por cento, com um mês de menos dez. Para o Seu Jorge, esse mês pode ter sido o pior do ano.
"Renda e crescimento são a mesma coisa." Não são. Um fundo imobiliário distribui pelo menos noventa e cinco por cento do que ganha, como você viu na aula seis seis. Isso é ótimo para a renda, e deixa pouco dentro do fundo para crescer. Quem quer crescimento com esses ativos precisa reinvestir.
"Proteger é não correr risco nenhum." Toda escolha tem algum risco. O CDI tem o risco da inflação, da aula dois seis. O dólar tem o risco do real se fortalecer, como nesses meses. Proteção é escolher de qual risco se proteger.
"Estratégia é escolher os ativos certos." Ativo certo para quê? Sem a finalidade escrita, "certo" vira "o que subiu".

### 7. Com a IA (≈ 1 min 20 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, classificar finalidades. Depois, montar o placar de cada uma.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Tenho três metas: [entrada do apartamento em 2031; R$ 1.000 por mês a partir de agora; renda extra na aposentadoria, por volta de 2051]. Classifique cada uma em renda, proteção ou crescimento, dizendo o objetivo, o prazo e o risco que mais dói. Não cite nenhum ativo pelo nome". Confira: "uma finalidade por meta, com os três campos ✓"; "pôs a reserva de emergência como finalidade ✗ (é condição, A3)"; "sugeriu 'o fundo X' ✗ (pedido violado; e não é recomendação)".

**NARRAÇÃO:**
Dê à IA as suas metas e peça a classificação com os três campos: objetivo, prazo e risco que mais dói. Proíba nomes de ativos. Dois erros típicos: tratar a reserva de emergência como uma finalidade, e escorregar para "compre o fundo tal". Quem decide é você.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "[anexo: tabela de 22 meses desta aula] Para cada finalidade (renda, proteção, crescimento), diga qual medida de sucesso usar e calcule-a com a tabela. Desconte a inflação com a fórmula de Fisher". Confira: "real = (1 + nominal) ÷ (1 + IPCA) − 1 ✓"; "subtraiu a inflação ✗ (aula 1.4 §2)"; "julgou a renda pela variação do preço da cota ✗ (A4)"; "concluiu 'o melhor investimento é o BOVA11' ✗ (A5)".

**NARRAÇÃO:**
No aprofundamento, dê a tabela e peça a medida de cada finalidade, com a inflação descontada pela divisão da aula um quatro. Três erros para pegar: subtrair a inflação em vez de dividir, julgar a renda pelo preço da cota, e terminar com "o melhor investimento é tal". Essa frase, você já sabe, só existe depois do "para quê".

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: o perfil do investidor (suitability)".

**NARRAÇÃO:**
Resumindo: toda carteira serve a uma finalidade — renda, proteção ou crescimento —, definida pelo objetivo, pelo prazo e pelo risco que mais dói; a estratégia é o caminho, e cada finalidade tem o seu placar.
Na próxima aula: o perfil do investidor, e por que a lei manda conhecê-lo antes de qualquer recomendação.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Uma pessoa de 58 anos quer "pagar a faculdade da filha em 2029 e, depois disso, ter uma renda extra". Quantas finalidades há aí, e quais? *(→ §2, A1, A3)*
2. Num ano, um ativo rendeu 25% e o outro 9%, com inflação de 5%. O primeiro teve dois meses de −8%. Qual foi "melhor" para quem busca proteção? E para crescimento? *(→ §3, A4)*
3. Um amigo diz: "minha estratégia é investir em valor". Ele disse a finalidade da carteira dele? *(→ A2)*

<details><summary>Respostas</summary>

1. Duas: a faculdade em 2029 é uma meta com data, de **proteção** (o dinheiro precisa estar inteiro na data); a renda extra depois é **renda**. Cada uma com o seu pote e a sua medida. (§2, A1, A3)
2. Depende da medida de cada finalidade. Para proteção, pesam o pior mês (−8%, duas vezes) e o poder de compra; o de 9% (real ≈ 3,8%) pode ser melhor se não teve mês negativo. Para crescimento, o de 25% (real ≈ 19%) ganhou nesse ano, mas um ano só não é longo prazo. (§3, A4)
3. Não. Investir em valor é **estilo**, um jeito de escolher ativos; não diz se o objetivo é renda, proteção ou crescimento. (A2)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 30 min, fora do vídeo) — o exercício do módulo, parte 1

1. Pegue a lista das suas metas (exercício da aula 0.6) e separe a reserva de emergência: ela é condição, não finalidade (A3).
2. Para cada meta que sobrou, escreva numa linha: finalidade (renda, proteção ou crescimento), objetivo em número, prazo e o risco que mais dói (A1).
3. Para cada finalidade, escreva a medida de sucesso que você vai usar (A4).
4. Guarde: este é o começo da sua política de investimento, que fecha o módulo. Seus números ficam com você, fora de qualquer documento compartilhado.

## Frase-resumo

> **Toda carteira serve a uma finalidade — renda, proteção ou crescimento —, definida pelo objetivo, pelo prazo e pelo risco que mais dói. A estratégia é o caminho até ela, e cada finalidade tem o seu próprio placar.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Carteira | o conjunto dos seus investimentos, visto como uma coisa só |
| Finalidade | para que a carteira (ou um pote dela) existe: renda, proteção ou crescimento |
| Renda | finalidade de receber dinheiro periódico para gastar; o risco que mais dói é a renda cair |
| Proteção | finalidade de guardar o poder de compra e evitar a perda grande e permanente |
| Crescimento | finalidade de ter um patrimônio real maior no fim de um prazo longo |
| Estratégia | o como, genérico, de chegar à finalidade (ex.: renda mensal com FII) |
| Composição | o que entra na carteira e quanto de cada coisa |
| Estilo | um jeito de escolher ativos (ex.: investir em valor); não diz a finalidade |
| Medida de sucesso | o placar de cada finalidade: renda real por mês, pior momento, patrimônio real contra a régua |
