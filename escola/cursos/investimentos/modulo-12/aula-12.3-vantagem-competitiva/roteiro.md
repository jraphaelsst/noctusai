# Aula 12.3 — Vantagem competitiva

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 12 · Valuation básico |
| Duração-alvo | ~9,4 min de narração (≈ 1.637 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno explica vantagem competitiva como a capacidade de ganhar, por muitos anos, um retorno sobre o capital (ROIC) acima do custo de capital; calcula o spread ROIC − custo de capital e o valor criado por ano (spread × capital investido); monta a série de ROIC de uma empresa com os dados da CVM e julga se ela se sustenta; reconhece as cinco fontes de fosso (intangíveis, custo de troca, efeito de rede, vantagem de custo, escala eficiente) e as liga às cinco forças; compara ROIC só na mesma definição, com pares e no ciclo; e refuta "crescer sempre cria valor" e "ROIC alto num ano prova um fosso". |
| Pré-requisito | Aula 12.2 (cinco forças, → aula 12.2 A3); aula 12.1 (valor intrínseco, → aula 12.1 A1); aula 10.7 (ROIC, NOPAT e capital investido, → aula 10.7 A3); aula 10.6 (dados abertos); aula 3.10 (régua como custo de oportunidade, → aula 3.10 A4); aula 1.5 (custo de oportunidade, → aula 1.5 A2) |
| Fontes (internas, não narradas) | GRADE 12.3 (TOP 4.2.4 · CNPI · AF4; `09` AF4, `08` §3) · **Morningstar, *Equity Research Methodology*, 23/10/2020**, https://advisor.morningstar.com/Enterprise/VTC/MasterEquityResearchMethodology_Oct2020.pdf (lido 2026-12-15): fosso ("economic moat") como traço estrutural que sustenta "returns on invested capital … above our estimate of a firm's cost of capital"; "narrow moat": retorno acima do custo "more likely than not" por pelo menos 10 anos; "wide moat": alta confiança por 10 anos e "more likely than not" por pelo menos 20; cinco fontes: "intangible assets, switching costs, network effect, cost advantage, and efficient scale" · **Porter, HBR jan/2008** (cinco forças; aula 12.2) · **CVM Dados Abertos**, DFP 2021, 2022, 2023 e 2025 da WEG (CVM 005410), https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/dfp_cia_aberta_2021.zip, …_2022.zip, …_2023.zip, …_2025.zip (lidos 2026-12-15): EBIT, imposto efetivo, empréstimos, PL, caixa e aplicações de 2020 a 2025 → ROIC pelo método da aula 10.7 (NOPAT ÷ capital investido médio): 2021 32,3% · 2022 32,1% · 2023 42,1% · 2024 38,0% · 2025 38,5% **[análise, conta nossa]**; receita 17,47 (2020) → 40,80 (2025) · **WEG, Release 4T25** (25/02/2026), https://api.mziq.com/mzfilemanager/v2/d/50c1bd3e-8ac6-42d9-884f-b9d69f690602/e93d71d4-7174-addd-7179-527d63dc51ce?origin=2 (lido 2026-12-15): ROIC da empresa 32,5% (4T25, 12 meses) e 34,2% (4T24), queda atribuída ao crescimento do "capital empregado" · custo de capital de referência 15% (faixa 13%–18%): caso base do módulo, `05` §2 e aula 12.6, **[análise]** · leitura das fontes de fosso da WEG: **[análise]** · empresas inventadas (Expande, Siderúrgica): **[exemplo]** |
| Caso real | A WEG de 2021 a 2025, pelos arquivos da CVM: ROIC entre 32% e 42% todos os anos (38,5% em 2025, na conta da aula 10.7), enquanto a receita passou de R$ 23,6 bi para R$ 40,8 bi. Contra um custo de capital de referência de 15%, um spread de mais de 20 pontos, que, sobre R$ 17,3 bi de capital, cria cerca de R$ 4 bi de valor por ano. No relatório da própria empresa, o ROIC é outro (32,5%), porque a definição é outra. Caso de estudo, nunca recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita do zero (GRADE: `09` AF4). Não há seção do caderno destinada a esta aula. O custo de capital é apresentado na hora como número de referência (15%); a conta dele (CAPM, beta, WACC) é da aula 12.6. Decisões aplicadas por recomendação (dono avalia): D2, D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 15 s)

**TELA:** um castelo cercado por um fosso de água. Do lado de fora, concorrentes com escadas. A pergunta: "por que ninguém copiou a WEG ainda?".

**NARRAÇÃO:**
Uma empresa que ganha muito dinheiro atrai concorrentes. Eles copiam o produto, baixam o preço, e o lucro alto some. Na maioria das vezes, é isso que acontece. Mas algumas empresas continuam ganhando muito por décadas. O que elas têm? Esta aula ensina a medir e a procurar.

### 2. O conceito: ganhar mais que o custo do dinheiro, por muito tempo (≈ 1 min)

**TELA:** duas barras. "ROIC: quanto o negócio rende sobre o capital investido (aula 10.7)". "Custo de capital: quanto os donos do dinheiro exigem (régua + prêmio pelo risco)". O espaço entre as duas, em verde: "spread = vantagem". Embaixo, uma linha do tempo: "por 1 ano = sorte ou ciclo · por 10–20 anos = fosso". Rodapé: "custo de capital de referência: 15% (a conta é da aula 12.6)".

**NARRAÇÃO:**
Você já sabe calcular o **ROIC**, da aula dez ponto sete: quanto o negócio rende sobre o dinheiro que está trabalhando nele.
Agora, o outro lado. Esse dinheiro tem dono, e o dono exige um retorno. Pelo menos o que ganharia na régua, a renda fixa sem risco, mais um prêmio por aceitar o risco do negócio. É o **custo de capital**. Na aula doze ponto seis você vai calcular esse número. Por ora, use uma referência: algo como quinze por cento ao ano, em reais.
Se o ROIC fica acima do custo de capital, a empresa cria valor: cada real investido rende mais do que o dono exigia. Se fica abaixo, destrói valor, mesmo dando lucro.
A **vantagem competitiva** é a capacidade de manter o ROIC acima do custo de capital por muitos anos, mesmo com concorrentes tentando copiar. O que protege essa vantagem tem um nome emprestado dos castelos: o **fosso**.
O ponto central é o tempo. Um ano bom pode ser sorte ou um bom momento do setor. Dez anos seguidos já são um sinal de fosso.

### 3. Exemplo real: a WEG, cinco anos de ROIC (≈ 55 s)

**TELA:** um gráfico de barras, marcado "caso de estudo": "ROIC da WEG (conta da aula 10.7, DFP da CVM): 2021 32% · 2022 32% · 2023 42% · 2024 38% · 2025 38,5%". Uma linha horizontal em 15%: "custo de capital de referência". Ao lado: "receita: R$ 23,6 bi (2021) → R$ 40,8 bi (2025)". Um cartão: "spread 2025 ≈ 38,5% − 15% = 23,5 pontos × capital médio R$ 17,3 bi ≈ R$ 4,1 bi de valor criado no ano [análise]". Rodapé: "CVM, DFP 2021–2025".

**NARRAÇÃO:**
A WEG, pelos arquivos da CVM. Fazendo a conta da aula dez ponto sete ano a ano, o ROIC ficou entre trinta e dois e quarenta e dois por cento, de dois mil e vinte e um a dois mil e vinte e cinco. Em dois mil e vinte e cinco, trinta e oito e meio.
No mesmo período, a receita passou de vinte e três vírgula seis bilhões para quarenta vírgula oito. A empresa cresceu muito e não perdeu retorno no caminho.
Agora o spread. Trinta e oito e meio menos quinze dá vinte e três e meio pontos. Sobre o capital médio de dezessete vírgula três bilhões, são cerca de quatro bilhões de reais por ano acima do que os donos do dinheiro exigiam. É isso que a análise chama de criar valor.
Cinco anos é pouco para dizer que o fosso é largo. Mas é um retorno que a maioria das empresas não consegue manter nem por dois.

### 4. O que você abre mão (≈ 20 s)

**TELA:** um fosso que vai secando, com a legenda "tecnologia nova · concorrente de fora · regra nova". Um aviso: "fosso é julgamento; o número mostra o passado".

**NARRAÇÃO:**
O que você abre mão: o ROIC é um número do passado, e o fosso é um julgamento sobre o futuro. Nenhuma planilha prova que a vantagem vai durar. Uma tecnologia nova, um concorrente estrangeiro ou uma regra nova podem secar um fosso que parecia fundo. A aula ensina a fazer perguntas melhores, não a ter certeza.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "pergunte primeiro quanto tempo, depois quanto".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: diante de um ROIC alto, pergunte primeiro por quanto tempo ele já dura e o que o protege. Só depois se impressione com o tamanho. Um retorno de vinte por cento por quinze anos vale mais que um de cinquenta por dois.

### 6. Aprofundando (≈ 5 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · o spread que cria valor", "A2 · a série de ROIC", "A3 · as fontes do fosso", "A4 · pares, ciclo e definição", "A5 · crescer que destrói valor, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: vantagem é ROIC acima do custo de capital, por muito tempo. Agora, cinco partes: a conta do valor criado, como montar a série de ROIC, de onde vem o fosso, como comparar sem se enganar, e quando crescer destrói valor.

#### A1 — ROIC × custo de capital: o spread que cria valor

**TELA:** a conta, em três linhas. "Valor criado no ano = (ROIC − custo de capital) × capital investido". "WEG 2025 [análise]: (38,5% − 15%) × R$ 17,3 bi ≈ R$ 4,1 bi". "Com custo de 13%: 25,5 pontos → R$ 4,4 bi · com 18%: 20,5 pontos → R$ 3,5 bi". Um cartão: "custo de capital = régua (aula 3.10 A4) + prêmio pelo risco; a conta completa é da aula 12.6".

**NARRAÇÃO:**
A conta do valor criado é simples. Pegue o spread, o ROIC menos o custo de capital, e multiplique pelo capital investido.
Na WEG de dois mil e vinte e cinco: trinta e oito e meio menos quinze, vezes dezessete vírgula três bilhões. Uns quatro vírgula um bilhões de reais.
E se o custo de capital não for quinze? Com treze, o valor criado sobe para quatro vírgula quatro bilhões. Com dezoito, cai para três e meio. O sinal não muda, porque o spread é muito grande. Numa empresa com ROIC de dezessete, a escolha do custo de capital mudaria tudo: com treze, ela cria valor; com dezoito, destrói.
De onde vem o custo de capital? É a ideia da régua como custo de oportunidade, da aula três ponto dez: o que você ganharia sem risco, mais um prêmio por aceitar o risco. A aula doze ponto seis faz essa conta com dados do Brasil.

#### A2 — A série de ROIC da WEG

**TELA:** uma tabela, marcada "[análise] · DFP da CVM, método da aula 10.7": colunas "ano · NOPAT · capital investido no fim · ROIC (capital médio)". "2020 · 2,46 · 9,13 · — " · "2021 · 3,51 · 12,58 · 32,3%" · "2022 · 4,22 · 13,73 · 32,1%" · "2023 · 5,75 · 13,61 · 42,1%" · "2024 · 6,14 · 18,72 · 38,0%" · "2025 · 6,65 · 15,86 · 38,5%". Um roteiro em três passos: "1 · baixe a DFP de cada ano nos dados abertos (aula 10.6) · 2 · NOPAT = EBIT × (1 − imposto efetivo) · 3 · capital = dívida + PL − caixa e aplicações; ROIC sobre a média do início e do fim do ano". Rodapé: "a DFP traz o ano e o anterior: três arquivos cobrem seis anos".

**NARRAÇÃO:**
Um ROIC sozinho diz pouco. O que mostra o fosso é a série.
Para montar, use a receita da aula dez ponto sete, ano a ano. Baixe a DFP de cada ano nos dados abertos da CVM. Cada arquivo traz o ano e o anterior, então três arquivos cobrem seis anos.
De cada ano, tire o resultado antes do financeiro e o imposto efetivo para chegar ao NOPAT. E tire a dívida, o patrimônio e o caixa para chegar ao capital investido. Divida o NOPAT pela média do capital do começo e do fim do ano.
Na WEG, o NOPAT foi de dois vírgula quatro para seis vírgula sete bilhões em cinco anos, e o capital investido, de nove para dezesseis. Os dois cresceram quase juntos, e por isso o ROIC ficou alto o tempo todo.
Repare em dois mil e vinte e três: quarenta e dois por cento, com um imposto efetivo baixo naquele ano. Um pico isolado pede para olhar o que o causou antes de usá-lo como regra.

#### A3 — De onde vem o fosso

**TELA:** cinco cartões, cada um com a força de Porter que ele enfraquece (aula 12.2 A3). "Ativos intangíveis: marca, patente, licença → entrantes e rivais". "Custo de troca: trocar de fornecedor custa caro ou é arriscado → clientes". "Efeito de rede: cada usuário novo torna o produto melhor para os outros → entrantes". "Vantagem de custo: produzir mais barato que os rivais → rivais e substitutos". "Escala eficiente: um mercado que só comporta poucos → entrantes". Rodapé: "Morningstar, Equity Research Methodology (2020): as cinco fontes; 'narrow moat' ≥ 10 anos, 'wide moat' provável ≥ 20 anos". Embaixo, a WEG, marcada "[análise], hipóteses a testar": "custo de troca (motor que não pode parar a fábrica)? · vantagem de custo e escala (produção própria em vários países)? · marca?".

**NARRAÇÃO:**
De onde vem o fosso? A Morningstar, uma casa de análise americana, usa uma lista de cinco fontes. Cada uma enfraquece alguma das forças de Porter da aula anterior.
**Ativos intangíveis**: uma marca que faz o cliente pagar mais, uma patente, uma licença do governo.
**Custo de troca**: quando trocar de fornecedor sai caro ou arriscado, o cliente fica, mesmo pagando um pouco mais.
**Efeito de rede**: quando cada usuário novo deixa o produto melhor para os outros, como numa bolsa de valores ou num aplicativo de pagamentos.
**Vantagem de custo**: produzir mais barato que todo mundo, por processo, localização ou acesso a insumo.
E **escala eficiente**: um mercado pequeno demais para muitos competidores, onde quem chega primeiro ocupa o espaço.
A mesma metodologia separa o fosso estreito, que deve durar pelo menos dez anos, do largo, que provavelmente dura vinte.
E a WEG? Aqui é hipótese nossa, para testar: o custo de troca de quem não pode ver a fábrica parada por um motor ruim, a escala de produzir em vários países, a marca. Hipótese de fosso se confirma no número: margem e ROIC que se mantêm quando o setor aperta.

#### A4 — Comparar com pares, com o ciclo e com a definição

**TELA:** três armadilhas. "1 · Definição: o ROIC da WEG no release do 4T25 é 32,5%; na conta da aula 10.7, 38,5% → o denominador é outro ('capital empregado'); compare só números da mesma conta". "2 · Ciclo: Siderúrgica S.A. [exemplo]: ROIC 25% no pico do preço do aço, 3% no fundo → média do ciclo ≈ 14%". "3 · Pares: mesma conta para 2–3 empresas do mesmo setor, nos mesmos anos". Rodapé: "WEG, release 4T25: ROIC 34,2% → 32,5%, pelo capital empregado maior".

**NARRAÇÃO:**
Três cuidados antes de comparar.
O primeiro é a **definição**. No relatório do quarto trimestre, a própria WEG divulga um ROIC de trinta e dois e meio por cento. Na nossa conta, trinta e oito e meio. Ninguém errou: a empresa usa outro denominador, o capital empregado, com outras contas dentro. Compare só números feitos do mesmo jeito. O relatório também mostra a tendência: o ROIC da empresa caiu de trinta e quatro vírgula dois para trinta e dois e meio, porque ela investiu muito em fábricas.
O segundo é o **ciclo**. Uma siderúrgica inventada tem ROIC de vinte e cinco por cento no pico do preço do aço e de três no fundo. Olhar só o pico faz parecer um fosso. Use a média de um ciclo inteiro.
O terceiro são os **pares**. O ROIC de uma empresa ganha sentido ao lado do de duas ou três empresas do mesmo setor, nos mesmos anos, calculado do mesmo jeito. Se todas têm ROIC alto, o mérito pode ser do setor, não da empresa.

#### A5 — Quando crescer destrói valor, e as crenças erradas

**TELA:** a Expande S.A. [exemplo]: "investe R$ 100 mi novos · ROIC desse investimento: 10% · custo de capital: 15% → ganha R$ 10 mi, os donos exigiam R$ 15 mi → destrói R$ 5 mi por ano". Embaixo, três frases que ganham ✗: "Crescer sempre cria valor" → "só com ROIC acima do custo (Expande)". "ROIC alto este ano prova um fosso" → "série e ciclo (A2, A4)". "Empresa com fosso é sempre um bom investimento" → "depende do preço pago (aula 12.1)".

**NARRAÇÃO:**
Crescer é bom? Depende do retorno do crescimento. A Expande, uma empresa inventada, investe cem milhões numa fábrica nova que vai render dez por cento ao ano. O lucro sobe dez milhões, e a manchete comemora. Mas os donos do dinheiro exigiam quinze: o crescimento destrói cinco milhões de valor por ano.
Por isso, um aviso que volta no fluxo de caixa descontado: crescimento só vale algo quando o ROIC do dinheiro novo passa do custo de capital.
As crenças erradas.
"Crescer sempre cria valor." Não: a Expande cresce e destrói.
"Um ROIC alto este ano prova que existe um fosso." Um ano não prova nada. Olhe a série e o ciclo.
"Empresa com fosso é sempre bom investimento." Uma empresa ótima comprada por um preço que já embute tudo isso pode render pouco. Valor e preço são coisas diferentes, como na primeira aula do módulo.

### 7. Com a IA (≈ 1 min 10 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, a explicação de vantagem competitiva e a conta do spread. Depois, a série de ROIC e as hipóteses de fosso.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Explique vantagem competitiva usando ROIC e custo de capital. Depois: uma empresa tem ROIC de 22%, custo de capital de 14% e capital investido de R$ 5 bi. Quanto valor cria por ano?" Confira: "(22% − 14%) × 5 bi = R$ 400 mi ✓" · "usou ROE no lugar de ROIC ✗" · "disse que lucro positivo = cria valor ✗". Lista "confira": "1 · fala em tempo (anos seguidos)? · 2 · o custo de capital tem a régua dentro? · 3 · ROIC e capital da mesma conta?".

**NARRAÇÃO:**
Peça a explicação e uma conta. ROIC de vinte e dois, custo de catorze, cinco bilhões de capital: oito pontos de spread, quatrocentos milhões por ano.
Confira três coisas. A IA fala em tempo, em anos seguidos, ou só no número de um ano? Ela trocou ROIC por ROE? E ela disse, em algum momento, que lucro positivo basta para criar valor? Não basta.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Com estas linhas das DFPs de 2022 a 2025 que eu colei, calcule o ROIC de cada ano pelo método NOPAT ÷ capital investido médio." Confira: "usou a média do capital ✓" · "misturou o ROIC do release da empresa com a conta dela ✗" · "usou alíquota de 34% em vez do imposto efetivo, sem dizer ✗". "2 · Quais as fontes de fosso desta empresa? Para cada uma, que número da DFP confirmaria?" Confira: "cinco fontes com nomes certos ✓" · "afirmou um fosso sem número que o teste ✗ → peça o teste".

**NARRAÇÃO:**
Dois pedidos.
O primeiro, a série de ROIC da parte A2, com as linhas que você colou da CVM. Os erros típicos: usar o capital do fim do ano em vez da média, trocar o imposto efetivo por uma alíquota cheia sem avisar, e misturar a conta dela com o ROIC que a empresa divulga, que tem outra definição.
O segundo, as fontes de fosso da parte A3. A IA vai listar fossos com facilidade, e com muita confiança. Peça, para cada um, o número que o confirmaria: margem estável quando o setor aperta, ROIC acima do custo por muitos anos. Fosso sem número é só uma história.

### 8. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: vantagem competitiva é manter o ROIC acima do custo de capital por muitos anos. O spread vezes o capital é o valor criado. O fosso vem de intangíveis, custo de troca, rede, custo ou escala, e se confirma na série, no ciclo e ao lado dos pares.
Na próxima aula, o outro lado da conta: quanto o mercado cobra por tudo isso. Os múltiplos.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Duas empresas: A tem ROIC de 19% e B de 26%. O custo de capital das duas é 16%. A tem R$ 10 bi de capital investido; B, R$ 2 bi. Qual cria mais valor por ano, em reais? *(→ A1)*
2. Uma empresa vai investir R$ 300 milhões numa expansão que deve render 11% ao ano, com custo de capital de 14%. O lucro vai subir. Você comemora? Por quê? *(→ A5)*
3. Uma empresa teve ROIC de 35% no último ano; nos quatro anteriores, 6%, 8%, 30% e 5%. O setor é de commodities. Isso mostra um fosso? O que você olha? *(→ A2, A4)*

<details><summary>Respostas</summary>

1. A: (19% − 16%) × 10 bi = **R$ 300 mi**; B: (26% − 16%) × 2 bi = **R$ 200 mi**. A cria mais em reais, mesmo com o ROIC menor; B tem o spread maior. (A1)
2. **Não**: 11% < 14%; ganha R$ 33 mi por ano, os donos exigiam R$ 42 mi → destrói ≈ R$ 9 mi por ano, mesmo com lucro maior. (A5)
3. **Não mostra**: o padrão sobe e desce com o ciclo; olhe a média do ciclo (≈ 17%), compare com pares na mesma conta e veja o que causou os anos de pico. (A2, A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 30 min, fora do vídeo)

1. Escolha uma companhia aberta (como caso de estudo) e baixe três DFPs nos dados abertos da CVM, cobrindo seis anos (→ aula 10.6; A2).
2. Monte a série de ROIC com o método da aula 10.7 (NOPAT ÷ capital investido médio) e ponha ao lado a linha de 15% de custo de capital de referência. Calcule o valor criado no último ano (A1).
3. Faça a mesma conta para uma ou duas empresas do mesmo setor, nos mesmos anos (A4), e escreva duas hipóteses de fosso, cada uma com o número que a confirmaria (A3).

## Frase-resumo

> **Vantagem competitiva é manter o ROIC acima do custo de capital por muitos anos; o fosso que a protege vem de intangíveis, custo de troca, rede, custo ou escala, e só se confirma na série, no ciclo e ao lado dos pares.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Vantagem competitiva | capacidade de ganhar, por muitos anos, um retorno acima do custo de capital |
| Custo de capital | o retorno que os donos do dinheiro exigem: régua + prêmio pelo risco (calculado na aula 12.6) |
| Spread de retorno | ROIC menos custo de capital |
| Valor criado no ano | spread × capital investido |
| Fosso (moat) | o que protege a vantagem da cópia dos concorrentes |
| Fosso estreito × largo | pela Morningstar: retorno acima do custo provável por 10 anos × por 20 anos |
| Ativos intangíveis | marca, patente, licença: valem e não se tocam |
| Custo de troca | o custo ou o risco de o cliente trocar de fornecedor |
| Efeito de rede | cada usuário novo torna o produto mais útil para os outros |
| Vantagem de custo | produzir mais barato que os rivais |
| Escala eficiente | mercado que só comporta poucos competidores |
| Série de ROIC | o ROIC calculado ano a ano, do mesmo jeito |
| Média do ciclo | o retorno médio de um ciclo inteiro do setor, do pico ao fundo |
| Capital empregado | denominador que a empresa usa no próprio ROIC; pode diferir do capital investido da aula 10.7 |
